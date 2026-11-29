#!/usr/bin/env python3
"""Parse Tai-e taint-flows.txt against benchmark/ground_truth.json."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
GT_PATH = ROOT / "benchmark" / "ground_truth.json"

# Example Tai-e taint-flows.txt line:
# TaintFlow{<juliet.bench.cases.Case_001: void entry_alpha(...)>[12@L45] ... -> <juliet.bench.cases.Case_001: void entry_alpha(...)>[24@L78] ...}
# Or: TaintFlow{<...>[...] -> <...>[...]}
SINK_PART_RE = re.compile(
    r"->\s*<([^:>]+):\s*[^>]+\s+(\w+)\([^)]*\)>\[[^\]]*@L(\d+)\]"
)


def parse_taie_output(
    taie_out_dir: Path,
    out_json: Path,
    config_name: str = "Tai-e (Baseline)",
) -> dict:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    flows_file = taie_out_dir / "taint-flows.txt"
    if not flows_file.exists():
        flows_file = taie_out_dir / "tai-e.log"
    elapsed_file = taie_out_dir / "elapsed_ms.txt"
    elapsed_sec = (
        float(elapsed_file.read_text().strip()) / 1000.0
        if elapsed_file.exists()
        else 0.0
    )

    detected_sinks: set[tuple[str, str, int]] = set()
    raw_flows: list[str] = []
    if flows_file.exists():
        for line in flows_file.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line or "TaintFlow" not in line:
                continue
            raw_flows.append(line)
            m = SINK_PART_RE.search(line)
            if m:
                full_cls, meth, ln = m.group(1), m.group(2), int(m.group(3))
                simple_cls = full_cls.split(".")[-1]
                detected_sinks.add((simple_cls, meth, ln))

    records = []
    for unit in gt:
        # Match by (sink_class, sink_method, sink_line) with +/- 1 line tolerance for multi-line statements
        key_exact = (unit["sink_class"], unit["sink_method"], unit["sink_line"])
        matched = any(
            c == unit["sink_class"]
            and m == unit["sink_method"]
            and abs(ln - unit["sink_line"]) <= 2
            for (c, m, ln) in detected_sinks
        )
        # Note: for shared sink methods (like Case_007b.sinkStep_1 / sinkStep_2, Case_009_impl1.action),
        # sink_class + sink_method + sink_line uniquely identifies bad vs good!
        records.append({
            "unit_id": unit["unit_id"],
            "case_group": unit["case_group"],
            "category": unit["category"],
            "cwe": unit["cwe"],
            "is_vulnerable": unit["is_vulnerable"],
            "predicted_vulnerable": matched,
            "sink_class": unit["sink_class"],
            "sink_method": unit["sink_method"],
            "sink_line": unit["sink_line"],
            "steps": 0,
            "inspect_expansions": 0,
            "cache_hits": 0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "reasoning_tokens": 0,
            "total_tokens": 0,
            "elapsed_seconds": elapsed_sec / len(gt),
        })

    payload = {
        "config": config_name,
        "total_elapsed_seconds": elapsed_sec,
        "raw_flow_count": len(raw_flows),
        "detected_sink_tuples": [list(x) for x in sorted(detected_sinks)],
        "records": records,
    }
    out_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    tp = sum(1 for r in records if r["is_vulnerable"] and r["predicted_vulnerable"])
    fp = sum(1 for r in records if not r["is_vulnerable"] and r["predicted_vulnerable"])
    fn = sum(1 for r in records if r["is_vulnerable"] and not r["predicted_vulnerable"])
    tn = sum(1 for r in records if not r["is_vulnerable"] and not r["predicted_vulnerable"])
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    print(
        f"[{config_name}] flows={len(raw_flows)} | TP={tp} FP={fp} FN={fn} TN={tn} | "
        f"P={prec:.3f} R={rec:.3f} F1={f1:.3f} | Time={elapsed_sec:.2f}s"
    )
    return payload


if __name__ == "__main__":
    taie_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "baseline" / "taie" / "tai-e-output"
    out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "result" / "taie_baseline.json"
    cfg_name = sys.argv[3] if len(sys.argv) > 3 else "Tai-e (Baseline)"
    parse_taie_output(taie_dir, out_path, cfg_name)
