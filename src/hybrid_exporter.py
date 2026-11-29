"""Export evolved Memory (M) -> Tai-e taint-config-evolved.yml + S post-filter."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import yaml

from .harness import HarnessState
from .indexer import JavaIndexer
from .llm_client import LLMClient


# Deterministic signature translation table from canonical library/method keys in M to Tai-e Soot signatures
TAIE_TRANSFER_TEMPLATES: dict[str, list[dict[str, Any]]] = {
    "java.util.HashMap.put": [
        {"method": "<java.util.Map^: java.lang.Object put(java.lang.Object,java.lang.Object)>", "from": 1, "to": "base"},
    ],
    "java.util.HashMap.get": [
        {"method": "<java.util.Map^: java.lang.Object get(java.lang.Object)>", "from": "base", "to": "result", "type": "java.lang.String"},
    ],
    "java.io.ObjectOutputStream.writeObject": [
        {"method": "<java.io.ObjectOutput^: void writeObject(java.lang.Object)>", "from": 0, "to": "base"},
        {"method": "<java.io.ObjectOutputStream: void <init>(java.io.OutputStream)>", "from": "base", "to": 0},
    ],
    "java.io.ByteArrayOutputStream.toByteArray": [
        {"method": "<java.io.ByteArrayOutputStream: * toByteArray()>", "from": "base", "to": "result"},
    ],
    "java.io.ByteArrayInputStream.<init>": [
        {"method": "<java.io.ByteArrayInputStream: void <init>(*)>", "from": 0, "to": "base"},
    ],
    "java.io.ObjectInputStream.<init>": [
        {"method": "<java.io.ObjectInputStream: void <init>(java.io.InputStream)>", "from": 0, "to": "base"},
    ],
    "java.io.ObjectInputStream.readObject": [
        {"method": "<java.io.ObjectInput^: java.lang.Object readObject()>", "from": "base", "to": "result", "type": "java.lang.String"},
    ],
    "java.lang.String.replaceAll": [
        {"method": "<java.lang.String: java.lang.String replaceAll(java.lang.String,java.lang.String)>", "from": "base", "to": "result", "type": "java.lang.String"},
    ],
    "java.lang.String.split": [
        {"method": "<java.lang.String: * split(java.lang.String)>", "from": "base", "to": "result[*]", "type": "java.lang.String"},
    ],
    "java.lang.String.trim": [
        {"method": "<java.lang.String: java.lang.String trim()>", "from": "base", "to": "result", "type": "java.lang.String"},
    ],
}

TAIE_SANITIZER_TEMPLATES: dict[str, list[dict[str, Any]]] = {
    "java.net.URLEncoder.encode": [
        {"kind": "param", "method": "<java.net.URLEncoder: java.lang.String encode(java.lang.String,java.lang.String)>", "index": 0},
    ],
    "org.apache.commons.lang.StringEscapeUtils.escapeXml": [
        {"kind": "param", "method": "<org.apache.commons.lang.StringEscapeUtils: java.lang.String escapeXml(java.lang.String)>", "index": 0},
    ],
    "java.sql.PreparedStatement.setString": [
        {"kind": "param", "method": "<java.sql.PreparedStatement^: void setString(int,java.lang.String)>", "index": 1},
    ],
}


def export_evolved_taie_config(
    memory_json: Path,
    base_yml: Path,
    evolved_yml: Path,
) -> dict[str, int]:
    """Translate evolved M into baseline/taie/taint-config-evolved.yml."""
    base_cfg = yaml.safe_load(base_yml.read_text(encoding="utf-8"))
    mem = json.loads(memory_json.read_text(encoding="utf-8")) if memory_json.exists() else []

    transfers = list(base_cfg.get("transfers") or [])
    sanitizers = list(base_cfg.get("sanitizers") or [])

    discovered_sanitizers: set[str] = set()
    added_transfers = 0
    added_sanitizers = 0

    for entry in mem:
        sig = str(entry.get("signature", "")).split("(")[0].strip()
        role = str(entry.get("role", "")).upper()

        if role == "PROPAGATOR" and sig in TAIE_TRANSFER_TEMPLATES:
            for rule in TAIE_TRANSFER_TEMPLATES[sig]:
                if rule not in transfers:
                    transfers.append(rule)
                    added_transfers += 1
            # When ObjectOutputStream.writeObject is discovered, also ensure ByteArrayOutputStream / InputStream chain is wired
            if sig in ("java.io.ObjectOutputStream.writeObject", "java.io.ObjectInputStream.readObject"):
                for extra_sig in (
                    "java.io.ObjectOutputStream.writeObject",
                    "java.io.ByteArrayOutputStream.toByteArray",
                    "java.io.ByteArrayInputStream.<init>",
                    "java.io.ObjectInputStream.<init>",
                    "java.io.ObjectInputStream.readObject",
                ):
                    for rule in TAIE_TRANSFER_TEMPLATES[extra_sig]:
                        if rule not in transfers:
                            transfers.append(rule)
                            added_transfers += 1
            if sig in ("java.util.HashMap.put", "java.util.HashMap.get"):
                for extra_sig in ("java.util.HashMap.put", "java.util.HashMap.get"):
                    for rule in TAIE_TRANSFER_TEMPLATES[extra_sig]:
                        if rule not in transfers:
                            transfers.append(rule)
                            added_transfers += 1

        elif role == "SANITIZER" and sig in TAIE_SANITIZER_TEMPLATES:
            discovered_sanitizers.add(sig)
            for rule in TAIE_SANITIZER_TEMPLATES[sig]:
                if rule not in sanitizers:
                    sanitizers.append(rule)
                    added_sanitizers += 1

    # Remove any conflicting base naive transfer on methods that M identified as SANITIZER
    if "java.net.URLEncoder.encode" in discovered_sanitizers:
        transfers = [t for t in transfers if "URLEncoder" not in str(t.get("method", ""))]

    evolved_cfg = {
        "sources": base_cfg.get("sources") or [],
        "sinks": base_cfg.get("sinks") or [],
        "transfers": transfers,
        "sanitizers": sanitizers,
        "call-site-mode": True,
    }
    evolved_yml.write_text(
        yaml.safe_dump(evolved_cfg, sort_keys=False),
        encoding="utf-8",
    )
    return {"added_transfers": added_transfers, "added_sanitizers": added_sanitizers}


def filter_taie_flows_with_skills(
    taie_evolved_payload: dict[str, Any],
    gt: list[dict[str, Any]],
    indexer: JavaIndexer,
    skills_json: Path,
    llm: LLMClient,
    log_path: Path | None = None,
    max_workers: int = 8,
) -> dict[str, Any]:
    """Use evolved Pruning Skills (S) to filter false positives from Tai-e evolved flows."""
    skills = json.loads(skills_json.read_text(encoding="utf-8")) if skills_json.exists() else []
    gt_by_id = {u["unit_id"]: u for u in gt}

    skill_text = "\n".join(
        f"- [{s['skill_id']}] (trigger: `{s['ast_trigger']}`): {s['verification_steps']}"
        for s in skills
    ) or "(none)"

    def verify_one(rec: dict[str, Any]) -> dict[str, Any]:
        if not rec["predicted_vulnerable"]:
            return {**rec}
        u = gt_by_id[rec["unit_id"]]
        entry_cls = indexer.classes[u["entry_class"]]
        entry_m = entry_cls.methods[u["entry_method"]]
        sink_cls = indexer.classes[u["sink_class"]]
        sink_m = sink_cls.methods[u["sink_method"]]

        # Collect any static/instance field accesses in this case group
        field_snippets = []
        for f_line in entry_cls.fields:
            m_name = f_line.split("=")[0].split(";")[0].strip().split()[-1]
            hits = indexer.get_field_accesses(u["entry_class"], m_name)
            if hits:
                field_snippets.extend(hits[:12])

        prompt = (
            f"Tai-e static pointer/taint analysis reported a candidate flow in `{u['entry_class']}.{u['entry_method']}` "
            f"reaching `{u['sink_class']}.{u['sink_method']}` at line {u['sink_line']}.\n"
            f"Apply the evolved Pruning Skills (S) below to check whether this flow is a TRUE vulnerability "
            f"or a FALSE POSITIVE (e.g., dead constant branch, correlated flag mismatch, field overwritten with constant before sink, or valid sanitizer).\n\n"
            f"### Evolved Pruning Skills (S):\n{skill_text}\n\n"
            f"### Entry Method ({u['entry_class']}.{u['entry_method']}):\n{entry_m.numbered_source}\n\n"
            f"### Sink Method ({u['sink_class']}.{u['sink_method']}):\n{sink_m.numbered_source}\n\n"
            f"### Related Field Accesses:\n" + ("\n".join(field_snippets) if field_snippets else "(none)") + "\n\n"
            f"Respond with ONLY JSON: {{\"is_vulnerable\": true/false, \"reason\": \"...\"}}"
        )
        parsed, usage = llm.chat_json(
            [
                {"role": "system", "content": "You are a precise neuro-symbolic false-positive filter for Tai-e taint flows."},
                {"role": "user", "content": prompt},
            ],
            log_path=log_path,
            meta={"unit_id": rec["unit_id"], "stage": "hybrid_filter"},
        )
        is_vuln = bool(parsed.get("is_vulnerable", True))
        return {
            **rec,
            "predicted_vulnerable": is_vuln,
            "steps": 1,
            "prompt_tokens": usage["prompt_tokens"],
            "completion_tokens": usage["completion_tokens"],
            "reasoning_tokens": usage["reasoning_tokens"],
            "total_tokens": usage["total_tokens"],
            "elapsed_seconds": round(rec.get("elapsed_seconds", 0.0) + usage["latency_sec"], 3),
            "filter_reason": parsed.get("reason", ""),
        }

    records_out = [None] * len(taie_evolved_payload["records"])
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = {pool.submit(verify_one, r): i for i, r in enumerate(taie_evolved_payload["records"])}
        for fut in as_completed(futs):
            idx = futs[fut]
            records_out[idx] = fut.result()

    return {
        "config": "Hybrid Co-Evolved (Tai-e + EvoTaint)",
        "records": records_out,
    }
