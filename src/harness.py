"""Context Manager (C), Declarative Memory (M), and Pruning Skills (S) for EvoTaint."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .indexer import JavaIndexer


MAX_PRUNING_SKILLS = 8


class HarnessState:
    """Manages M (method_summaries.json) and S (pruning_skills.json) with thread-safe-friendly persistence."""

    def __init__(
        self,
        memory_dir: Path | None = None,
        enable_mem_read: bool = False,
        enable_mem_write: bool = False,
        enable_skill_read: bool = False,
        enable_skill_write: bool = False,
    ):
        self.memory_dir = memory_dir
        self.enable_mem_read = enable_mem_read
        self.enable_mem_write = enable_mem_write
        self.enable_skill_read = enable_skill_read
        self.enable_skill_write = enable_skill_write

        self.method_summaries: list[dict[str, Any]] = []
        self.pruning_skills: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        if not self.memory_dir:
            return
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        m_path = self.memory_dir / "method_summaries.json"
        s_path = self.memory_dir / "pruning_skills.json"
        if self.enable_mem_read and m_path.exists():
            self.method_summaries = json.loads(m_path.read_text(encoding="utf-8"))
        if self.enable_skill_read and s_path.exists():
            self.pruning_skills = json.loads(s_path.read_text(encoding="utf-8"))

    def save_memory(self) -> None:
        if not self.memory_dir or not self.enable_mem_write:
            return
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        (self.memory_dir / "method_summaries.json").write_text(
            json.dumps(self.method_summaries, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def save_skills(self) -> None:
        if not self.memory_dir or not self.enable_skill_write:
            return
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        (self.memory_dir / "pruning_skills.json").write_text(
            json.dumps(self.pruning_skills, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    @staticmethod
    def _norm_sig(sig: str) -> str:
        return sig.strip().split("(")[0].strip()

    def lookup_memory(
        self,
        class_name: str,
        method_name: str,
        lib_key: str | None,
        leaf_body_hash: str | None,
    ) -> dict[str, Any] | None:
        if not self.enable_mem_read or not self.method_summaries:
            return None
        simple = class_name.split(".")[-1]
        cand_keys = {
            f"{class_name}.{method_name}",
            f"{simple}.{method_name}",
        }
        if lib_key:
            cand_keys.add(lib_key)
        for entry in self.method_summaries:
            esig = self._norm_sig(entry.get("signature", ""))
            if esig in cand_keys:
                return entry
            if leaf_body_hash and entry.get("leaf_body_hash") == leaf_body_hash:
                return entry
        return None

    def merge_method_summaries(self, new_items: list[dict[str, Any]], indexer: JavaIndexer) -> int:
        if not self.enable_mem_write or not new_items:
            return 0
        added = 0
        existing_by_sig = {self._norm_sig(x["signature"]): x for x in self.method_summaries if "signature" in x}
        for item in new_items:
            if not isinstance(item, dict):
                continue
            sig = str(item.get("signature", "")).strip()
            role = str(item.get("role", "")).strip().upper()
            rule = str(item.get("transfer_rule", "none")).strip()
            if not sig or role not in {"PROPAGATOR", "SANITIZER", "SAFE_HELPER", "REFLECTIVE_TARGET"}:
                continue

            # Canonicalize library signature if applicable
            norm = self._norm_sig(sig)
            parts = norm.split(".")
            leaf_hash = None
            if len(parts) >= 2:
                cls_part = ".".join(parts[:-1])
                meth_part = parts[-1]
                lib_key = indexer.resolve_lib_key(cls_part, meth_part)
                if lib_key:
                    sig = lib_key
                    norm = lib_key
                else:
                    m_rec = indexer.get_method(cls_part, meth_part)
                    if m_rec and m_rec.leaf_body_hash:
                        leaf_hash = m_rec.leaf_body_hash

            record = {
                "signature": sig,
                "role": role,
                "transfer_rule": rule,
            }
            if item.get("resolved_callee"):
                record["resolved_callee"] = str(item["resolved_callee"])
            if item.get("internal_sinks"):
                record["internal_sinks"] = item["internal_sinks"]
            if leaf_hash:
                record["leaf_body_hash"] = leaf_hash

            if norm in existing_by_sig:
                # Preserve hit_count and update semantics
                hit_count = existing_by_sig[norm].get("hit_count", 0)
                existing_by_sig[norm].update(record)
                existing_by_sig[norm]["hit_count"] = hit_count
            else:
                record["hit_count"] = 0
                self.method_summaries.append(record)
                existing_by_sig[norm] = record
                added += 1

        if added > 0:
            self.save_memory()
        return added

    def merge_pruning_skill(self, skill: dict[str, Any] | None) -> bool:
        if not self.enable_skill_write or not isinstance(skill, dict):
            return False
        skill_id = str(skill.get("skill_id", "")).strip().upper()
        trigger = str(skill.get("ast_trigger", "")).strip()
        steps = str(skill.get("verification_steps", "")).strip()
        if not skill_id or not trigger or not steps:
            return False
        # Reject overly trivial triggers
        if trigger in {".*", ".+", "\\w+", "[a-z]+", "if"} or len(trigger) < 3:
            return False
        try:
            re.compile(trigger)
        except re.error:
            return False

        for existing in self.pruning_skills:
            if existing["skill_id"] == skill_id:
                existing["ast_trigger"] = trigger
                existing["verification_steps"] = steps
                self.save_skills()
                return False

        self.pruning_skills.append({
            "skill_id": skill_id,
            "ast_trigger": trigger,
            "verification_steps": steps,
            "trigger_count": 0,
        })
        # Cap at MAX_PRUNING_SKILLS keeping highest trigger_count + newest
        if len(self.pruning_skills) > MAX_PRUNING_SKILLS:
            self.pruning_skills = (
                sorted(self.pruning_skills[:-1], key=lambda x: x.get("trigger_count", 0), reverse=True)[: MAX_PRUNING_SKILLS - 1]
                + [self.pruning_skills[-1]]
            )
        self.save_skills()
        return True

    def match_skills(self, visible_code: str, record_triggers: bool = True) -> list[dict[str, Any]]:
        if not self.enable_skill_read or not self.pruning_skills:
            return []
        matched = []
        for sk in self.pruning_skills:
            try:
                if re.search(sk["ast_trigger"], visible_code):
                    matched.append(sk)
                    if record_triggers:
                        sk["trigger_count"] = sk.get("trigger_count", 0) + 1
            except re.error:
                continue
        if matched and record_triggers:
            self.save_skills()
        return matched


def build_system_prompt(matched_skills: list[dict[str, Any]], allow_evolution: bool) -> str:
    base_rules = """You are EvoTaint, a neuro-symbolic Java taint analyzer.
Your job is to determine whether an untrusted taint Source flows into a security-sensitive Sink in the given entry method (including across helper methods, fields, arrays, collections, serialization, or polymorphic dispatch).

### Pre-verified Base Rules (No need to query these):
- Sources: HttpServletRequest.getParameter*, getQueryString, getCookies, getHeader*; HttpSession.getAttribute; Properties.getProperty.
- Sinks: Statement.execute/executeQuery/executeUpdate/addBatch(String); Connection.prepareStatement(String); Runtime.exec; PrintWriter.println/write; FileInputStream.<init>; HttpServletResponse.sendRedirect/addCookie/addHeader/setHeader; XPath.evaluate.
- Base Propagators: String.concat, StringBuilder/StringBuffer append & toString, new File(String), new Cookie(name, val).

### Mandatory Tool Usage:
- For ANY other helper method, static predicate (e.g. IO.staticReturnsTrue/False), collection (HashMap.put/get), serialization (ObjectOutputStream/ObjectInputStream), string transformation (replaceAll/split), sanitizer (URLEncoder.encode, StringEscapeUtils.escapeXml, PreparedStatement.setString), or polymorphic class (action), you SHOULD call `inspect_method`, `resolve_target`, or `inspect_field_access` to verify its exact semantics before concluding.
- Do NOT guess the taint or sanitization semantics of any non-base method (e.g. `IO.*`, `HashMap.*`, `ObjectOutputStream.*`, `ObjectInputStream.*`, `URLEncoder.*`, `StringEscapeUtils.*`, `String.replaceAll`, `String.split`, `PreparedStatement.*`, or `Case_*` helpers): call `inspect_method`, `resolve_target`, or `inspect_field_access` first to inspect its specification or source. Without verified blocking evidence, conservatively assume taint propagates.

### Tools Available:
1. `inspect_method(class_name, method_name)`: Returns numbered Java source (or cached summary if in Memory M).
2. `resolve_target(expr_or_type)`: Resolves abstract/interface/factory targets.
3. `inspect_field_access(class_name, field_name)`: Returns all read/write lines for a field across the case group.

### Required Output Format:
Respond with ONLY a single valid JSON object (no markdown fences):
{
  "thought": "step-by-step taint & control-flow reasoning",
  "tainted_vars": ["list of currently tainted variables/fields/containers"],
  "action_type": "CALL_TOOL or FINISH",
  "tool_call": {"name": "inspect_method|resolve_target|inspect_field_access", "args": {}},
  "verdict": {
    "findings": [
      {"class_name": "SinkClass", "sink_line": 45, "is_vulnerable": true, "explanation": "reason"}
    ]
  },
  "evolution_update": {
    "new_method_summaries": [],
    "new_pruning_skill": null
  }
}
"""
    if allow_evolution:
        base_rules += """
### Self-Evolution Instructions (when action_type == "FINISH"):
1. `new_method_summaries`: For any helper/library/polymorphic method you inspected in this episode, add:
   `{"signature": "ClassName.methodName", "role": "PROPAGATOR|SANITIZER|SAFE_HELPER|REFLECTIVE_TARGET", "transfer_rule": "arg0 -> return | arg0 -> base | base -> return | arg0 -> field | none"}`
2. `new_pruning_skill`: ONLY if a taint Source exists AND you found deterministic Blocking Evidence making `is_vulnerable: false` (e.g., dead constant branch, correlated boolean flag = false, static field overwritten with constant, valid sanitizer, or PreparedStatement parameterization), propose one generalizable skill:
   `{"skill_id": "UPPER_SNAKE_CASE", "ast_trigger": "valid Python regex", "verification_steps": "concise symbolic check"}`
   Otherwise set `"new_pruning_skill": null`.
"""
    if matched_skills:
        skill_block = "\n### Dynamically Loaded Pruning Skills (S):\n" + "\n".join(
            f"- [{s['skill_id']}] (trigger: `{s['ast_trigger']}`): {s['verification_steps']}"
            for s in matched_skills
        )
        base_rules += skill_block

    return base_rules
