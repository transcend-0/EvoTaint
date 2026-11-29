#!/usr/bin/env python3
"""Run all 5 experimental configurations + generate reports, case studies, and plots."""

from __future__ import annotations

import csv
import json
import shutil
import subprocess
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from baseline.taie.parse_taie import parse_taie_output
from src.agent import analyze_unit
from src.harness import HarnessState
from src.hybrid_exporter import export_evolved_taie_config, filter_taie_flows_with_skills
from src.indexer import JavaIndexer
from src.llm_client import LLMClient

ROOT = Path(__file__).resolve().parent
GT_PATH = ROOT / "benchmark" / "ground_truth.json"
SRC_DIR = ROOT / "benchmark" / "sanitized_src"
RESULT_DIR = ROOT / "result"
PLOT_DIR = RESULT_DIR / "plot"
LOG_DIR = RESULT_DIR / "logs"

CATEGORIES_ORDER = [
    "branch_predicate",
    "correlated_flag",
    "deep_call_chain",
    "field_and_alias",
    "arrays",
    "collections",
    "serialization",
    "polymorphism",
]
CWES_ORDER = ["CWE89", "CWE78", "CWE80", "CWE23", "CWE113", "CWE643"]


def load_jsonl_ckpt(ckpt_path: Path) -> dict[str, dict[str, Any]]:
    done: dict[str, dict[str, Any]] = {}
    if ckpt_path.exists():
        for line in ckpt_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            done[row["unit_id"]] = row
    return done


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fp:
        fp.write(json.dumps(row, ensure_ascii=False) + "\n")


def compute_metrics(records: list[dict[str, Any]]) -> dict[str, Any]:
    tp = sum(1 for r in records if r["is_vulnerable"] and r["predicted_vulnerable"])
    fp = sum(1 for r in records if not r["is_vulnerable"] and r["predicted_vulnerable"])
    fn = sum(1 for r in records if r["is_vulnerable"] and not r["predicted_vulnerable"])
    tn = sum(1 for r in records if not r["is_vulnerable"] and not r["predicted_vulnerable"])
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {
        "total": len(records),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
    }


def run_parallel_units(
    units: list[dict[str, Any]],
    indexer: JavaIndexer,
    state: HarnessState,
    llm: LLMClient,
    ckpt_path: Path,
    log_path: Path,
    max_workers: int = 8,
) -> list[dict[str, Any]]:
    done = load_jsonl_ckpt(ckpt_path)
    todo = [u for u in units if u["unit_id"] not in done]
    print(f"  [{ckpt_path.stem}] total={len(units)}, cached={len(done)}, todo={len(todo)} (parallel={max_workers})")

    if todo:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futs = {
                pool.submit(analyze_unit, u, indexer, state, llm, 10, log_path): u["unit_id"]
                for u in todo
            }
            for fut in as_completed(futs):
                uid = futs[fut]
                res = fut.result()
                done[uid] = res
                append_jsonl(ckpt_path, res)
                print(
                    f"    done {uid}: pred={res['predicted_vulnerable']} gt={res['is_vulnerable']} "
                    f"steps={res['steps']} tok={res['total_tokens']} ({res['elapsed_seconds']}s)",
                    flush=True,
                )

    return [done[u["unit_id"]] for u in units]


def run_sequential_units(
    units: list[dict[str, Any]],
    indexer: JavaIndexer,
    state: HarnessState,
    llm: LLMClient,
    ckpt_path: Path,
    log_path: Path,
) -> list[dict[str, Any]]:
    done = load_jsonl_ckpt(ckpt_path)
    print(f"  [{ckpt_path.stem}] total={len(units)}, cached={len(done)}, todo={len(units)-len(done)} (sequential)")

    for idx, u in enumerate(units, 1):
        uid = u["unit_id"]
        if uid in done:
            continue
        res = analyze_unit(u, indexer, state, llm, 10, log_path)
        done[uid] = res
        append_jsonl(ckpt_path, res)
        print(
            f"    [{idx}/{len(units)}] {uid} ({u['category']}/{u['cwe']}): "
            f"pred={res['predicted_vulnerable']} gt={res['is_vulnerable']} "
            f"steps={res['steps']} hits={res['cache_hits']} tok={res['total_tokens']} "
            f"M={len(state.method_summaries)} S={len(state.pruning_skills)}",
            flush=True,
        )

    return [done[u["unit_id"]] for u in units]


def save_result_json(path: Path, config_name: str, records: list[dict[str, Any]]) -> dict[str, Any]:
    payload = {
        "config": config_name,
        "overall": compute_metrics(records),
        "records": records,
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    m = payload["overall"]
    print(
        f"==> {config_name}: TP={m['tp']} FP={m['fp']} FN={m['fn']} TN={m['tn']} | "
        f"P={m['precision']:.3f} R={m['recall']:.3f} F1={m['f1']:.3f}"
    )
    return payload


def generate_reports_and_plots(
    all_configs: list[tuple[str, dict[str, Any]]],
    gt: list[dict[str, Any]],
    indexer: JavaIndexer,
) -> None:
    PLOT_DIR.mkdir(parents=True, exist_ok=True)
    gt_by_id = {u["unit_id"]: u for u in gt}

    # 1. category_breakdown.csv & cwe_breakdown.csv
    cat_rows = []
    for cat in CATEGORIES_ORDER:
        for cfg_name, payload in all_configs:
            recs = [r for r in payload["records"] if r["category"] == cat]
            m = compute_metrics(recs)
            cat_rows.append({"category": cat, "config": cfg_name, **m})
    for cfg_name, payload in all_configs:
        m = compute_metrics(payload["records"])
        cat_rows.append({"category": "OVERALL", "config": cfg_name, **m})

    with (RESULT_DIR / "category_breakdown.csv").open("w", newline="", encoding="utf-8") as fp:
        w = csv.DictWriter(
            fp,
            fieldnames=["category", "config", "total", "tp", "fp", "fn", "tn", "precision", "recall", "f1"],
        )
        w.writeheader()
        w.writerows(cat_rows)

    cwe_rows = []
    for cwe in CWES_ORDER:
        for cfg_name, payload in all_configs:
            recs = [r for r in payload["records"] if r["cwe"] == cwe]
            m = compute_metrics(recs)
            cwe_rows.append({"cwe": cwe, "config": cfg_name, **m})
    with (RESULT_DIR / "cwe_breakdown.csv").open("w", newline="", encoding="utf-8") as fp:
        w = csv.DictWriter(
            fp,
            fieldnames=["cwe", "config", "total", "tp", "fp", "fn", "tn", "precision", "recall", "f1"],
        )
        w.writeheader()
        w.writerows(cwe_rows)

    # 2. summary_metrics.md
    md_lines = [
        "# EvoTaint vs. Tai-e Experimental Summary (Juliet Test Suite for Java v1.3)",
        "",
        "## 1. Overall Effectiveness Comparison",
        "",
        "| Configuration | Total | TP | FP | FN | TN | Precision | Recall | F1-Score |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for cfg_name, payload in all_configs:
        m = compute_metrics(payload["records"])
        md_lines.append(
            f"| {cfg_name} | {m['total']} | {m['tp']} | {m['fp']} | {m['fn']} | {m['tn']} | "
            f"{m['precision']:.4f} | {m['recall']:.4f} | {m['f1']:.4f} |"
        )

    md_lines += [
        "",
        "## 2. Category Breakdown (F1 / FP across 8 Flow-Variant Families)",
        "",
        "| Category | " + " | ".join(f"{n} (F1/FP)" for n, _ in all_configs) + " |",
        "|---|" + "|".join(["---:"] * len(all_configs)) + "|",
    ]
    for cat in CATEGORIES_ORDER:
        cells = []
        for _, payload in all_configs:
            recs = [r for r in payload["records"] if r["category"] == cat]
            m = compute_metrics(recs)
            cells.append(f"{m['f1']:.3f} / {m['fp']}")
        md_lines.append(f"| {cat} | " + " | ".join(cells) + " |")

    md_lines += [
        "",
        "## 3. Efficiency & Token Consumption (V1 vs. V2 vs. V3)",
        "",
        "| Configuration | Units | Avg Steps | Source Expansions | Cache Hits | Prompt Tokens | Completion (Reasoning) Tokens | Total Tokens | Total Serial Time (s) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for cfg_name, payload in all_configs:
        recs = payload["records"]
        if not any(r.get("steps", 0) > 0 for r in recs):
            continue
        n = len(recs)
        avg_steps = sum(r.get("steps", 0) for r in recs) / n
        expansions = sum(r.get("inspect_expansions", 0) for r in recs)
        hits = sum(r.get("cache_hits", 0) for r in recs)
        ptok = sum(r.get("prompt_tokens", 0) for r in recs)
        ctok = sum(r.get("completion_tokens", 0) for r in recs)
        rtok = sum(r.get("reasoning_tokens", 0) for r in recs)
        ttok = sum(r.get("total_tokens", 0) for r in recs)
        tsec = sum(r.get("elapsed_seconds", 0.0) for r in recs)
        md_lines.append(
            f"| {cfg_name} | {n} | {avg_steps:.2f} | {expansions} | {hits} | {ptok:,} | {ctok:,} ({rtok:,}) | {ttok:,} | {tsec:.1f} |"
        )

    (RESULT_DIR / "summary_metrics.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    # 3. evolved_assets_report.md
    m_path = ROOT / "memory" / "method_summaries.json"
    s_path = ROOT / "memory" / "pruning_skills.json"
    mem_list = json.loads(m_path.read_text(encoding="utf-8")) if m_path.exists() else []
    sk_list = json.loads(s_path.read_text(encoding="utf-8")) if s_path.exists() else []

    asset_lines = [
        "# Evolved Assets Report (`memory/method_summaries.json` & `memory/pruning_skills.json`)",
        "",
        f"## 1. Declarative Method Summaries $\\mathcal{{M}}$ ({len(mem_list)} entries)",
        "",
        "| Signature | Role | Transfer Rule | Cache Hits |",
        "|---|---|---|---:|",
    ]
    for entry in mem_list:
        asset_lines.append(
            f"| `{entry.get('signature','')}` | {entry.get('role','')} | `{entry.get('transfer_rule','')}` | {entry.get('hit_count',0)} |"
        )

    asset_lines += [
        "",
        f"## 2. Procedural Pruning Skills $\\mathcal{{S}}$ ({len(sk_list)} entries, max 8)",
        "",
    ]
    for sk in sk_list:
        asset_lines += [
            f"### `{sk['skill_id']}` (Triggers: {sk.get('trigger_count', 0)})",
            f"- **AST Trigger**: `{sk['ast_trigger']}`",
            f"- **Verification Steps**: {sk['verification_steps']}",
            "",
        ]
    (RESULT_DIR / "evolved_assets_report.md").write_text("\n".join(asset_lines), encoding="utf-8")

    # 4. case_studies.md (4 real cases from logs)
    cfg_map = {n: {r["unit_id"]: r for r in p["records"]} for n, p in all_configs}
    taie_map = cfg_map.get("Tai-e (Baseline)", {})
    v1_map = cfg_map.get("V1: Base-ReAct", {})
    v3_map = cfg_map.get("V3: EvoTaint-Full (Online)", {})
    hyb_map = cfg_map.get("Hybrid Co-Evolved (Tai-e + EvoTaint)", {})

    def pick_unit(pred_fn):
        for u in gt:
            uid = u["unit_id"]
            if pred_fn(u, taie_map.get(uid, {}), v1_map.get(uid, {}), v3_map.get(uid, {}), hyb_map.get(uid, {})):
                return u
        return None

    c1 = pick_unit(lambda u, t, v1, v3, h: u["is_vulnerable"] and not t.get("predicted_vulnerable") and v3.get("predicted_vulnerable"))
    c2 = pick_unit(lambda u, t, v1, v3, h: (not u["is_vulnerable"]) and t.get("predicted_vulnerable") and (not v3.get("predicted_vulnerable")))
    c3 = pick_unit(lambda u, t, v1, v3, h: u["is_vulnerable"] and t.get("predicted_vulnerable") and (not v3.get("predicted_vulnerable")))
    if c3 is None:
        c3 = pick_unit(lambda u, t, v1, v3, h: u["is_vulnerable"] and t.get("predicted_vulnerable") and (not v1.get("predicted_vulnerable")))
    if c3 is None:
        c3 = pick_unit(lambda u, t, v1, v3, h: u["category"] == "field_and_alias" and u["is_vulnerable"])

    c4 = pick_unit(lambda u, t, v1, v3, h: v3.get("predicted_vulnerable") != u["is_vulnerable"])
    if c4 is None:
        c4 = pick_unit(lambda u, t, v1, v3, h: u["cwe"] == "CWE80" and u["is_vulnerable"])

    def format_case(title: str, u: dict[str, Any] | None, note: str) -> list[str]:
        if u is None:
            return [f"## {title}", "", "No matching unit observed.", ""]
        uid = u["unit_id"]
        m_rec = indexer.classes[u["entry_class"]].methods[u["entry_method"]]
        t_r = taie_map.get(uid, {})
        v1_r = v1_map.get(uid, {})
        v3_r = v3_map.get(uid, {})
        h_r = hyb_map.get(uid, {})
        return [
            f"## {title}",
            "",
            f"- **Unit**: `{uid}` (`{u['category']}` / `{u['cwe']}`)",
            f"- **Anonymized Entry**: `{u['entry_class']}.{u['entry_method']}` -> Sink `{u['sink_class']}.{u['sink_method']}` @ L{u['sink_line']}",
            f"- **Original Juliet**: `{u['orig_class']}.{u['orig_method']}` | **Ground Truth**: `is_vulnerable={u['is_vulnerable']}`",
            f"- **Predictions**: Tai-e=`{t_r.get('predicted_vulnerable')}`, V1=`{v1_r.get('predicted_vulnerable')}`, V3=`{v3_r.get('predicted_vulnerable')}`, Hybrid=`{h_r.get('predicted_vulnerable')}`",
            f"- **Analysis**: {note}",
            "",
            "```java",
            "\n".join(m_rec.numbered_source.splitlines()[:28]),
            "```",
            "",
            f"**V3 EvoTaint Reasoning**: {v3_r.get('final_thought', '')}",
            "",
        ]

    cs_lines = ["# EvoTaint Case Studies", ""]
    cs_lines += format_case(
        "Success Case 1: Tai-e Miss Rescued by EvoTaint & Exported to M",
        c1,
        "Tai-e Baseline missed this flow due to unmodeled library/container/serialization propagation, whereas EvoTaint queried the method semantics, traced the taint flow, and persisted the rule into M for Hybrid Tai-e export.",
    )
    cs_lines += format_case(
        "Success Case 2: Tai-e False Positive Pruned via Evolved Skill S",
        c2,
        "Tai-e Baseline raised a false positive (flow-insensitive static field or unmodeled sanitizer), whereas EvoTaint applied evolved pruning verification to block the spurious path.",
    )
    cs_lines += format_case(
        "Case 3: Complex Multi-Hop / Field-Alias Analysis Comparison",
        c3,
        "Compares Tai-e's whole-program pointer/alias graph against standalone ReAct step-by-step tracing.",
    )
    cs_lines += format_case(
        "Case 4: Boundary / Incomplete-Sanitizer & Over-Generalization Analysis",
        c4,
        "Highlights the boundary between incomplete sanitizers (e.g., single-pass replaceAll in CWE80__CWE182) and true sanitizers (URLEncoder.encode / escapeXml), illustrating why Evidence-Gating is required to prevent over-generalization.",
    )
    (RESULT_DIR / "case_studies.md").write_text("\n".join(cs_lines), encoding="utf-8")

    # 5. Plots
    # Plot 1: category_f1_comparison.pdf / .png
    plot_cfgs = [
        ("Tai-e (Baseline)", "#7f8c8d"),
        ("V1: Base-ReAct", "#e67e22"),
        ("V2: EvoTaint-Mem", "#3498db"),
        ("V3: EvoTaint-Full (Online)", "#2ecc71"),
        ("Hybrid Co-Evolved (Tai-e + EvoTaint)", "#9b59b6"),
    ]
    available_plot_cfgs = [(n, c) for n, c in plot_cfgs if any(cn == n for cn, _ in all_configs)]
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 8.5), sharex=True)
    x = list(range(len(CATEGORIES_ORDER)))
    width = 0.15
    for idx, (cname, color) in enumerate(available_plot_cfgs):
        payload = dict(all_configs)[cname]
        f1s = []
        fps = []
        for cat in CATEGORIES_ORDER:
            m = compute_metrics([r for r in payload["records"] if r["category"] == cat])
            f1s.append(m["f1"])
            fps.append(m["fp"])
        offsets = [xi + (idx - len(available_plot_cfgs) / 2 + 0.5) * width for xi in x]
        short_label = cname.split(":")[0] if ":" in cname else cname.split("(")[0].strip()
        ax1.bar(offsets, f1s, width=width, label=short_label, color=color, alpha=0.9)
        ax2.bar(offsets, fps, width=width, label=short_label, color=color, alpha=0.9)

    ax1.set_ylabel("F1-Score")
    ax1.set_ylim(0, 1.08)
    ax1.set_title("Per-Category F1-Score & False Positives on Juliet Java v1.3 (96 Units)")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend(ncol=len(available_plot_cfgs), loc="upper right", fontsize=8)

    ax2.set_ylabel("False Positives (FP)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(CATEGORIES_ORDER, rotation=20, ha="right")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    fig.savefig(PLOT_DIR / "category_f1_comparison.pdf")
    fig.savefig(PLOT_DIR / "category_f1_comparison.png", dpi=200)
    plt.close(fig)

    # Plot 2: evolution_trajectory.pdf / .png
    if "V1: Base-ReAct" in cfg_map and "V3: EvoTaint-Full (Online)" in cfg_map:
        v1_recs = dict(all_configs)["V1: Base-ReAct"]["records"]
        v3_recs = dict(all_configs)["V3: EvoTaint-Full (Online)"]["records"]
        steps_x = list(range(1, len(v3_recs) + 1))

        cum_v1_tok, cum_v3_tok = [], []
        cum_v1_fp, cum_v3_fp = [], []
        s1_t = s3_t = f1_c = f3_c = 0
        for r1, r3 in zip(v1_recs, v3_recs):
            s1_t += r1.get("total_tokens", 0)
            s3_t += r3.get("total_tokens", 0)
            if (not r1["is_vulnerable"]) and r1["predicted_vulnerable"]:
                f1_c += 1
            if (not r3["is_vulnerable"]) and r3["predicted_vulnerable"]:
                f3_c += 1
            cum_v1_tok.append(s1_t / 1000.0)
            cum_v3_tok.append(s3_t / 1000.0)
            cum_v1_fp.append(f1_c)
            cum_v3_fp.append(f3_c)

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8))
        ax1.plot(steps_x, cum_v1_tok, label="V1: Base-ReAct (No Memory)", color="#e67e22", linewidth=2)
        ax1.plot(steps_x, cum_v3_tok, label="V3: EvoTaint-Full (Online)", color="#2ecc71", linewidth=2)
        ax1.set_title("Cumulative Token Consumption Over Stream")
        ax1.set_xlabel("Test Unit Index (1..96)")
        ax1.set_ylabel("Cumulative Tokens (K)")
        ax1.grid(True, linestyle="--", alpha=0.4)
        ax1.legend()

        ax2.plot(steps_x, cum_v1_fp, label="V1: Base-ReAct FP", color="#e67e22", linewidth=2)
        ax2.plot(steps_x, cum_v3_fp, label="V3: EvoTaint-Full FP", color="#2ecc71", linewidth=2)
        ax2.set_title("Cumulative False Positives Over Stream")
        ax2.set_xlabel("Test Unit Index (1..96)")
        ax2.set_ylabel("Cumulative False Positives")
        ax2.grid(True, linestyle="--", alpha=0.4)
        ax2.legend()

        plt.tight_layout()
        fig.savefig(PLOT_DIR / "evolution_trajectory.pdf")
        fig.savefig(PLOT_DIR / "evolution_trajectory.png", dpi=200)
        plt.close(fig)


def main() -> None:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    indexer = JavaIndexer(SRC_DIR)
    llm = LLMClient()

    # Config 1: Tai-e Baseline
    taie_base_json = RESULT_DIR / "taie_baseline.json"
    if not taie_base_json.exists():
        subprocess.run(["bash", str(ROOT / "baseline" / "taie" / "run_taie.sh")], check=True)
        parse_taie_output(ROOT / "baseline" / "taie" / "tai-e-output", taie_base_json, "Tai-e (Baseline)")
    taie_base = json.loads(taie_base_json.read_text(encoding="utf-8"))

    # Config 2: V1 Base-ReAct (frozen empty M, S)
    v1_state = HarnessState(None, False, False, False, False)
    v1_recs = run_parallel_units(
        gt, indexer, v1_state, llm,
        LOG_DIR / "v1_ckpt.jsonl", LOG_DIR / "v1_llm.jsonl", max_workers=8,
    )
    v1_payload = save_result_json(RESULT_DIR / "v1_base_react.json", "V1: Base-ReAct", v1_recs)

    # Config 3 (V2) & Config 4A (V3-Online) run concurrently as independent sequential streams
    v2_mem_dir = ROOT / "memory" / "runs" / "v2"
    v3_mem_dir = ROOT / "memory" / "runs" / "v3_online"
    v2_state = HarnessState(v2_mem_dir, enable_mem_read=True, enable_mem_write=True, enable_skill_read=False, enable_skill_write=False)
    v3_state = HarnessState(v3_mem_dir, enable_mem_read=True, enable_mem_write=True, enable_skill_read=True, enable_skill_write=True)

    with ThreadPoolExecutor(max_workers=2) as pool:
        f_v2 = pool.submit(run_sequential_units, gt, indexer, v2_state, llm, LOG_DIR / "v2_ckpt.jsonl", LOG_DIR / "v2_llm.jsonl")
        f_v3 = pool.submit(run_sequential_units, gt, indexer, v3_state, llm, LOG_DIR / "v3_online_ckpt.jsonl", LOG_DIR / "v3_online_llm.jsonl")
        v2_recs = f_v2.result()
        v3_recs = f_v3.result()

    v2_payload = save_result_json(RESULT_DIR / "v2_evotaint_mem.json", "V2: EvoTaint-Mem", v2_recs)
    v3_payload = save_result_json(RESULT_DIR / "v3_online.json", "V3: EvoTaint-Full (Online)", v3_recs)

    # Copy V3-Online final memory to memory/method_summaries.json & memory/pruning_skills.json
    if (v3_mem_dir / "method_summaries.json").exists():
        shutil.copy2(v3_mem_dir / "method_summaries.json", ROOT / "memory" / "method_summaries.json")
    else:
        (ROOT / "memory" / "method_summaries.json").write_text("[]", encoding="utf-8")
    if (v3_mem_dir / "pruning_skills.json").exists():
        shutil.copy2(v3_mem_dir / "pruning_skills.json", ROOT / "memory" / "pruning_skills.json")
    else:
        (ROOT / "memory" / "pruning_skills.json").write_text("[]", encoding="utf-8")

    # Config 4B: Protocol B (Warm-up 16 units -> Frozen Held-out 80 units)
    by_cat: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for u in gt:
        by_cat[u["category"]].append(u)
    warmup_units, heldout_units = [], []
    for cat_idx, cat in enumerate(CATEGORIES_ORDER):
        cat_units = by_cat[cat]
        # Pick 1 pair (2 units) per category, rotating CWE pair index so all 6 CWEs appear in warm-up
        pair_idx = cat_idx % 6
        start = pair_idx * 2
        warmup_units.extend(cat_units[start : start + 2])
        heldout_units.extend(cat_units[:start] + cat_units[start + 2 :])

    warm_dir = ROOT / "memory" / "runs" / "v3_warmup"
    warm_state = HarnessState(warm_dir, True, True, True, True)
    run_sequential_units(
        warmup_units, indexer, warm_state, llm,
        LOG_DIR / "v3_warmup_ckpt.jsonl", LOG_DIR / "v3_warmup_llm.jsonl",
    )
    # Freeze M and S for Held-out evaluation
    held_state = HarnessState(warm_dir, enable_mem_read=True, enable_mem_write=False, enable_skill_read=True, enable_skill_write=False)
    held_recs = run_parallel_units(
        heldout_units, indexer, held_state, llm,
        LOG_DIR / "v3_heldout_ckpt.jsonl", LOG_DIR / "v3_heldout_llm.jsonl", max_workers=8,
    )
    v3_held_payload = save_result_json(RESULT_DIR / "v3_heldout.json", "V3: EvoTaint-Full (Held-out 80)", held_recs)

    # Config 5: Hybrid Co-Evolved (Tai-e + EvoTaint)
    export_stats = export_evolved_taie_config(
        ROOT / "memory" / "method_summaries.json",
        ROOT / "baseline" / "taie" / "taint-config-base.yml",
        ROOT / "baseline" / "taie" / "taint-config-evolved.yml",
    )
    print("Hybrid export stats:", export_stats)
    taie_evo_dir = ROOT / "baseline" / "taie" / "tai-e-output-evolved"
    subprocess.run(
        [
            "bash",
            str(ROOT / "baseline" / "taie" / "run_taie.sh"),
            str(ROOT / "baseline" / "taie" / "taint-config-evolved.yml"),
            str(taie_evo_dir),
        ],
        check=True,
    )
    taie_evo_payload = parse_taie_output(
        taie_evo_dir,
        RESULT_DIR / "taie_evolved_raw.json",
        "Tai-e (Evolved Config Raw)",
    )
    hyb_payload = filter_taie_flows_with_skills(
        taie_evo_payload,
        gt,
        indexer,
        ROOT / "memory" / "pruning_skills.json",
        llm,
        log_path=LOG_DIR / "hybrid_filter_llm.jsonl",
        max_workers=8,
    )
    hyb_payload = save_result_json(
        RESULT_DIR / "hybrid_coevolved.json",
        "Hybrid Co-Evolved (Tai-e + EvoTaint)",
        hyb_payload["records"],
    )

    all_configs = [
        ("Tai-e (Baseline)", taie_base),
        ("V1: Base-ReAct", v1_payload),
        ("V2: EvoTaint-Mem", v2_payload),
        ("V3: EvoTaint-Full (Online)", v3_payload),
        ("V3: EvoTaint-Full (Held-out 80)", v3_held_payload),
        ("Hybrid Co-Evolved (Tai-e + EvoTaint)", hyb_payload),
    ]
    generate_reports_and_plots(all_configs, gt, indexer)
    print("All experiments, reports, and plots completed!")


if __name__ == "__main__":
    main()
