"""Single-loop structured ReAct analyzer (<=10 steps) + Self-Evolution Engine."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from .harness import HarnessState, build_system_prompt
from .indexer import JavaIndexer
from .llm_client import LLMClient
from .tools import SymbolicTools


def analyze_unit(
    unit: dict[str, Any],
    indexer: JavaIndexer,
    state: HarnessState,
    llm: LLMClient,
    max_steps: int = 10,
    log_path: Path | None = None,
) -> dict[str, Any]:
    """Run EvoTaint ReAct loop on a single benchmark entry unit."""
    t_start = time.perf_counter()
    entry_cls = unit["entry_class"]
    entry_meth = unit["entry_method"]

    cls_rec = indexer.classes[entry_cls]
    meth_rec = cls_rec.methods[entry_meth]

    fields_block = "\n".join(cls_rec.fields) if cls_rec.fields else "(none)"
    initial_user = (
        f"Analyze entry method `{entry_cls}.{entry_meth}` for taint vulnerabilities.\n\n"
        f"Class fields in `{entry_cls}`:\n{fields_block}\n\n"
        f"Entry method source ({entry_cls}.{entry_meth}, L{meth_rec.start_line}-L{meth_rec.end_line}):\n"
        f"{meth_rec.numbered_source}\n\n"
        f"Initial Tainted_Vars: []\n"
        f"Respond with JSON only."
    )

    visible_code = meth_rec.raw_source + "\n" + fields_block
    tools = SymbolicTools(indexer, state)

    compacted_history: list[str] = []
    latest_observation: str | None = None
    called_tools_for_mem: list[str] = []

    steps_taken = 0
    inspect_expansions = 0
    cache_hits = 0
    prompt_tokens = 0
    completion_tokens = 0
    reasoning_tokens = 0
    total_tokens = 0

    final_resp: dict[str, Any] = {}
    predicted_vulnerable = False
    matched_skill_ids: list[str] = []
    allow_evo = state.enable_mem_write or state.enable_skill_write

    for step in range(1, max_steps + 1):
        steps_taken = step
        matched_skills = state.match_skills(visible_code, record_triggers=(step == 1))
        for sk in matched_skills:
            if sk["skill_id"] not in matched_skill_ids:
                matched_skill_ids.append(sk["skill_id"])

        sys_prompt = build_system_prompt(matched_skills, allow_evolution=allow_evo)

        # Trajectory Compaction: initial prompt + 1-line compacted steps + latest expanded observation
        user_parts = [initial_user]
        if compacted_history:
            user_parts.append(
                "### Compacted History:\n" + "\n".join(compacted_history)
            )
        if latest_observation is not None:
            user_parts.append(
                f"### Latest Tool Observation (Step {step - 1}):\n{latest_observation}"
            )
        if step == max_steps:
            user_parts.append(
                "NOTE: This is your FINAL allowed step (step 10/10). You MUST set action_type to \"FINISH\" and provide your verdict."
            )

        messages = [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": "\n\n".join(user_parts)},
        ]

        parsed, usage = llm.chat_json(
            messages,
            log_path=log_path,
            meta={"unit_id": unit["unit_id"], "step": step},
        )
        prompt_tokens += usage["prompt_tokens"]
        completion_tokens += usage["completion_tokens"]
        reasoning_tokens += usage["reasoning_tokens"]
        total_tokens += usage["total_tokens"]

        action = str(parsed.get("action_type", "FINISH")).strip().upper()
        if action == "CALL_TOOL" and step < max_steps:
            tc = parsed.get("tool_call") or {}
            t_name = str(tc.get("name", "")).strip()
            t_args = tc.get("args") or {}
            obs, compact_1line, is_hit = tools.call(t_name, t_args)

            if t_name == "inspect_method":
                if is_hit:
                    cache_hits += 1
                else:
                    inspect_expansions += 1
            if t_name in ("inspect_method", "resolve_target"):
                called_tools_for_mem.append(t_name)

            # Append newly seen code to visible_code so progressive skill loading can trigger
            visible_code += "\n" + obs
            tainted_str = ",".join(str(v) for v in (parsed.get("tainted_vars") or [])[:5])
            compacted_history.append(
                f"[Step {step}] {compact_1line} | tainted_vars=[{tainted_str}]"
            )
            latest_observation = obs
            continue

        # FINISH (or forced finish on step == max_steps)
        final_resp = parsed
        verdict = parsed.get("verdict") or {}
        findings = verdict.get("findings") or []
        predicted_vulnerable = any(
            bool(f.get("is_vulnerable")) for f in findings if isinstance(f, dict)
        )
        break

    # Self-Evolution updates on FINISH
    evo = final_resp.get("evolution_update") or {}
    mem_added = 0
    skill_added = False

    if state.enable_mem_write and called_tools_for_mem:
        new_mems = evo.get("new_method_summaries") or []
        mem_added = state.merge_method_summaries(new_mems, indexer)

    if state.enable_skill_write and not predicted_vulnerable:
        # Evidence Gate: check if code/trace mentions a source + blocking evidence
        has_source = any(
            k in visible_code
            for k in ("getParameter", "getQueryString", "getCookies", "getHeader", "getProperty", "getAttribute")
        )
        if has_source:
            skill_added = state.merge_pruning_skill(evo.get("new_pruning_skill"))

    elapsed = time.perf_counter() - t_start
    return {
        "unit_id": unit["unit_id"],
        "case_group": unit["case_group"],
        "category": unit["category"],
        "cwe": unit["cwe"],
        "is_vulnerable": unit["is_vulnerable"],
        "predicted_vulnerable": predicted_vulnerable,
        "sink_class": unit["sink_class"],
        "sink_method": unit["sink_method"],
        "sink_line": unit["sink_line"],
        "steps": steps_taken,
        "inspect_expansions": inspect_expansions,
        "cache_hits": cache_hits,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "reasoning_tokens": reasoning_tokens,
        "total_tokens": total_tokens,
        "elapsed_seconds": round(elapsed, 3),
        "matched_skills": matched_skill_ids,
        "mem_added": mem_added,
        "skill_added": skill_added,
        "final_thought": final_resp.get("thought", ""),
        "findings": (final_resp.get("verdict") or {}).get("findings") or [],
    }
