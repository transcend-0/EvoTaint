#!/usr/bin/env python3
"""Generate publication-quality vector PDF figures for writing/fig/."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "result"
FIG = RES / "plot"
FIG.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif", "Times New Roman", "Times"],
    "font.size": 9.5,
    "axes.titlesize": 10.2,
    "axes.labelsize": 9.5,
    "xtick.labelsize": 8.6,
    "ytick.labelsize": 8.6,
    "legend.fontsize": 8.5,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

CATEGORIES = [
    ("branch_predicate", "Branch\nPred. (11)"),
    ("correlated_flag", "Corr.\nFlag (22)"),
    ("deep_call_chain", "Call\nChain (54)"),
    ("field_and_alias", "Field &\nAlias (67/68)"),
    ("arrays", "Arrays\n(66)"),
    ("collections", "Collections\n(74)"),
    ("serialization", "Serial.\n(75)"),
    ("polymorphism", "Polymorph.\n(81)"),
]

# Restrained academic palette: cool slate-navy progression (Tai-e -> V1 -> V2 -> V3)
# plus a single muted terracotta accent for Hybrid Co-Evolution.
PALETTE = {
    "Tai-e Baseline": "#DCE3EA",
    "V1: Base-ReAct": "#8CA9C5",
    "V2: EvoTaint-Mem": "#4676A6",
    "V3: EvoTaint-Full (Online)": "#1C3557",
    "Hybrid Co-Evolution": "#B85C4B",
}

EDGE_PALETTE = {
    "Tai-e Baseline": "#64748B",
    "V1: Base-ReAct": "#587490",
    "V2: EvoTaint-Mem": "#2B4D70",
    "V3: EvoTaint-Full (Online)": "#0F2038",
    "Hybrid Co-Evolution": "#7E3A2D",
}


def compute_f1_fp(recs: list[dict]) -> tuple[float, int]:
    tp = sum(1 for r in recs if r["is_vulnerable"] and r["predicted_vulnerable"])
    fp = sum(1 for r in recs if not r["is_vulnerable"] and r["predicted_vulnerable"])
    fn = sum(1 for r in recs if r["is_vulnerable"] and not r["predicted_vulnerable"])
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) else 0.0
    return f1, fp


def make_architecture_figure() -> None:
    fig, ax = plt.subplots(figsize=(11.0, 4.75))
    ax.set_xlim(0, 11.0)
    ax.set_ylim(0, 4.75)
    ax.axis("off")

    def box(x, y, w, h, title, body, fc, ec, title_c="#1E293B", lw=1.2, fs_t=10.6, fs_b=9.1):
        p = FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.05,rounding_size=0.09",
            facecolor=fc, edgecolor=ec, linewidth=lw, zorder=2
        )
        ax.add_patch(p)
        if body:
            n_title_lines = title.count("\n") + 1
            top_pad = 0.12 if n_title_lines > 1 else 0.15
            body_offset = 0.56 if n_title_lines > 1 else 0.40
            ax.text(x + w / 2, y + h - top_pad, title, ha="center", va="top",
                    fontsize=fs_t, fontweight="bold", color=title_c, linespacing=1.10, zorder=3)
            ax.text(x + w / 2, y + (h - body_offset) / 2, body, ha="center", va="center",
                    fontsize=fs_b, color="#334155", linespacing=1.24, zorder=3)
        else:
            ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                    fontsize=fs_t, fontweight="bold", color=title_c, zorder=3)

    def arrow(x1, y1, x2, y2, label="", rad=0.0, color="#334155", ls="-", lx=0.0, ly=0.0, fs=8.4, bg="#F8FAFC"):
        a = FancyArrowPatch(
            (x1, y1), (x2, y2),
            connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-|>,head_length=5.0,head_width=2.9",
            color=color, linewidth=1.25, linestyle=ls, zorder=4
        )
        ax.add_patch(a)
        if label:
            mx = (x1 + x2) / 2 + lx
            my = (y1 + y2) / 2 + ly
            ax.text(mx, my, label, ha="center", va="center", fontsize=fs, color=color,
                    bbox=dict(boxstyle="round,pad=0.10", facecolor=bg, edgecolor="none", alpha=0.92),
                    zorder=5)

    # Outer containers
    p_left = FancyBboxPatch((0.08, 0.12), 6.94, 4.50, boxstyle="round,pad=0.04,rounding_size=0.11",
                            facecolor="#F8FAFC", edgecolor="#4676A6", linewidth=1.2, linestyle="--", zorder=1)
    ax.add_patch(p_left)
    ax.text(0.24, 4.50,
            r"Phase A: Self-Evolving Harness ($\mathcal{H}=\langle\mathcal{C},\mathcal{T},\mathcal{M},\mathcal{S}\rangle$)",
            ha="left", va="top", fontsize=10.8, fontweight="bold", color="#1C3557", zorder=3)

    p_right = FancyBboxPatch((7.26, 0.12), 3.66, 4.50, boxstyle="round,pad=0.04,rounding_size=0.11",
                             facecolor="#FCF8F7", edgecolor="#B85C4B", linewidth=1.2, linestyle="--", zorder=1)
    ax.add_patch(p_right)
    ax.text(7.42, 4.50, "Phase B: Hybrid Co-Evolution",
            ha="left", va="top", fontsize=10.8, fontweight="bold", color="#7E3A2D", zorder=3)

    # Phase A top row (y=2.84..4.18, h=1.34)
    box(0.22, 2.84, 1.66, 1.34, "Anonymized\nJuliet Java",
        "96 entry units\n6 CWEs x 8 Flows\nIndexed AST",
        "#EDF1F5", "#64748B", title_c="#1E293B")

    box(2.24, 2.84, 2.02, 1.34, "Context Manager (C)",
        "Entry + Field Slice\nHistory Folding\nSkill Loading",
        "#EDF3F9", "#4676A6", title_c="#1C3557")

    box(4.82, 2.84, 2.04, 1.34, "ReAct Agent (LLM)",
        "gpt-6-luna (<=10)\nJSON Verdict +\nEvolution Update",
        "#DCE7F3", "#1C3557", title_c="#0F2038", lw=1.45)

    # Phase A bottom row (y=0.28..1.84, h=1.56)
    box(0.22, 0.28, 2.04, 1.56, "Symbolic Tools (T)",
        "1. inspect_method\n2. resolve_target\n3. inspect_field_access\n(cached queries)",
        "#FFFFFF", "#587490", title_c="#1E293B")

    box(2.74, 0.28, 1.92, 1.56, "Method Memory (M)",
        "Method Summaries\nSig + Leaf Hash\nPROPAGATOR /\nSANITIZER (72)",
        "#E8F0F8", "#4676A6", title_c="#1C3557")

    box(4.96, 0.28, 1.90, 1.56, "Pruning Skills (S)",
        "Regex Triggers\nVerification Steps\nEvidence-Gated\n(top-8 skills)",
        "#E3EAF3", "#1C3557", title_c="#0F2038")

    # Phase B column (x=7.46..10.74, w=3.28)
    box(7.46, 3.00, 3.28, 1.18, "Hybrid Rule Exporter",
        "M -> Tai-e YAML Rules\n+Map / replaceAll / split\n+URLEncoder / escapeXml",
        "#FAF1EF", "#B85C4B", title_c="#7E3A2D")

    box(7.46, 1.64, 3.28, 1.02, "Tai-e Engine (2-obj)",
        "Application mode (6.11s)\n37 alarms (TP 24->35, FP 7->2)",
        "#EDF1F5", "#64748B", title_c="#1E293B")

    box(7.46, 0.28, 3.28, 1.02, "Skill-Guided FP Filter",
        "1-step S check (43.7K tok)\nTP=35, FP=0, Prec=1.00, F1=0.843",
        "#F5E6E3", "#9C4A3B", title_c="#6B2F24", lw=1.40)

    # Arrows inside Phase A (snapped cleanly to outer box edges with pad=0.05)
    arrow(1.93, 3.51, 2.19, 3.51)
    arrow(4.31, 3.68, 4.77, 3.68, label="prompt", ly=0.20, fs=8.0)
    arrow(4.77, 3.34, 4.31, 3.34, label="action", ly=-0.21, fs=8.0)
    arrow(1.05, 2.79, 1.05, 1.89, label="AST index", lx=-0.46, ly=0.02)
    arrow(2.22, 2.79, 1.78, 1.89, label="tool call", lx=0.42, ly=-0.04, rad=0.10)
    arrow(2.31, 1.16, 2.69, 1.16, label="cache", ly=0.21, color="#2B4D70", fs=8.0)
    arrow(2.69, 0.90, 2.31, 0.90, color="#2B4D70")
    arrow(5.45, 2.79, 3.75, 1.89, label="update M", lx=0.40, ly=0.18, color="#2B4D70")
    arrow(5.96, 2.79, 5.96, 1.89, label="evidence gate", lx=0.58, ly=0.18, color="#8F4234")
    arrow(5.12, 1.89, 3.45, 2.79, label="load S", lx=-0.52, ly=-0.16, color="#8F4234", ls="--")

    # Cross-phase arrows (Phase A -> Phase B) routed cleanly through corridor
    ax.plot([4.50, 4.50, 7.14, 7.14], [1.89, 2.14, 2.14, 3.59], color="#2B4D70", lw=1.25, zorder=4)
    arrow(7.12, 3.59, 7.41, 3.59, color="#2B4D70", bg="white")
    ax.text(6.54, 2.28, "export M", ha="center", va="center", fontsize=8.4, color="#2B4D70",
            bbox=dict(boxstyle="round,pad=0.08", facecolor="#F8FAFC", edgecolor="none", alpha=0.92), zorder=5)
    arrow(6.91, 0.78, 7.41, 0.78, label="export S", ly=0.22, color="#8F4234", fs=8.0, bg="white")

    # Vertical arrows inside Phase B
    arrow(9.10, 2.95, 9.10, 2.71, bg="#FCF8F7")
    arrow(9.10, 1.59, 9.10, 1.35, bg="#FCF8F7")

    plt.tight_layout(pad=0.2)
    fig.savefig(FIG / "architecture.pdf", bbox_inches="tight")
    fig.savefig(FIG / "architecture.png", dpi=240, bbox_inches="tight")
    plt.close(fig)


def make_category_f1_figure() -> None:
    files = {
        "Tai-e Baseline": RES / "taie_baseline.json",
        "V1: Base-ReAct": RES / "v1_base_react.json",
        "V2: EvoTaint-Mem": RES / "v2_evotaint_mem.json",
        "V3: EvoTaint-Full (Online)": RES / "v3_online.json",
        "Hybrid Co-Evolution": RES / "hybrid_coevolved.json",
    }
    data = {k: json.loads(v.read_text(encoding="utf-8"))["records"] for k, v in files.items()}
    names = list(files.keys())

    # Dedicated 8-category breakdown (no duplicate Overall panel, which appears in Table 1)
    fig, (ax_f1, ax_fp) = plt.subplots(
        2, 1, figsize=(10.2, 4.45), sharex=True,
        gridspec_kw={"height_ratios": [1.32, 0.90], "hspace": 0.14},
    )

    x_labels = [lbl for _, lbl in CATEGORIES]
    x = list(range(len(x_labels)))
    width = 0.148

    for xi in x:
        if xi % 2 == 1:
            ax_f1.axvspan(xi - 0.48, xi + 0.48, facecolor="#F8FAFC", edgecolor="none", zorder=0)
            ax_fp.axvspan(xi - 0.48, xi + 0.48, facecolor="#F8FAFC", edgecolor="none", zorder=0)

    for i, cname in enumerate(names):
        recs = data[cname]
        f1s, fps = [], []
        for cat_key, _ in CATEGORIES:
            f1, fp = compute_f1_fp([r for r in recs if r["category"] == cat_key])
            f1s.append(f1)
            fps.append(fp)

        offsets = [xi + (i - len(names) / 2 + 0.5) * width for xi in x]
        bars_f1 = ax_f1.bar(
            offsets, f1s, width=width, label=cname,
            color=PALETTE[cname], edgecolor=EDGE_PALETTE[cname], linewidth=0.6, zorder=3,
        )
        bars_fp = ax_fp.bar(
            offsets, fps, width=width,
            color=PALETTE[cname], edgecolor=EDGE_PALETTE[cname], linewidth=0.6, zorder=3,
        )
        for b in (*bars_f1, *bars_fp):
            if b.get_height() == 0:
                b.set_linewidth(0.0)

        for xo, fv in zip(offsets, f1s):
            if fv == 0.0:
                ax_f1.text(xo, 0.022, "0", ha="center", va="bottom",
                           fontsize=7.2, color="#64748B", zorder=4)

    ax_f1.set_ylabel("F1-Score", color="#1E293B")
    ax_f1.set_ylim(0, 1.12)
    ax_f1.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_f1.set_xlim(-0.52, len(CATEGORIES) - 0.48)
    ax_f1.grid(axis="y", linestyle="--", color="#CBD5E1", linewidth=0.6, alpha=0.8, zorder=1)
    ax_f1.tick_params(axis="x", labelbottom=False, length=0)

    ax_fp.set_ylabel("False Positives (FP)", color="#1E293B")
    ax_fp.set_ylim(0, 3.6)
    ax_fp.set_yticks([0, 1, 2, 3])
    ax_fp.set_xticks(x)
    ax_fp.set_xticklabels(x_labels, color="#1E293B")
    ax_fp.grid(axis="y", linestyle="--", color="#CBD5E1", linewidth=0.6, alpha=0.8, zorder=1)

    for ax in (ax_f1, ax_fp):
        ax.spines["left"].set_color("#475569")
        ax.spines["bottom"].set_color("#475569")
        ax.tick_params(colors="#334155")

    handles, labels = ax_f1.get_legend_handles_labels()
    fig.legend(
        handles, labels, ncol=5, loc="upper center",
        bbox_to_anchor=(0.5, 1.01), frameon=False,
        columnspacing=1.25, handletextpad=0.45, handlelength=1.4,
    )

    fig.subplots_adjust(top=0.90, bottom=0.12, left=0.07, right=0.985)
    fig.savefig(FIG / "category_f1_comparison.pdf", bbox_inches="tight")
    fig.savefig(FIG / "category_f1_comparison.png", dpi=240, bbox_inches="tight")
    plt.close(fig)


def make_evolution_trajectory_figure() -> None:
    v1 = json.loads((RES / "v1_base_react.json").read_text(encoding="utf-8"))["records"]
    v2 = json.loads((RES / "v2_evotaint_mem.json").read_text(encoding="utf-8"))["records"]
    v3 = json.loads((RES / "v3_online.json").read_text(encoding="utf-8"))["records"]
    hyb = json.loads((RES / "hybrid_coevolved.json").read_text(encoding="utf-8"))["records"]

    xs = list(range(1, len(v3) + 1))

    def cumsum(recs, fn):
        out, s = [], 0.0
        for r in recs:
            s += fn(r)
            out.append(s)
        return out

    exp_v1 = cumsum(v1, lambda r: r["inspect_expansions"])
    exp_v2 = cumsum(v2, lambda r: r["inspect_expansions"])
    exp_v3 = cumsum(v3, lambda r: r["inspect_expansions"])
    hit_v3 = cumsum(v3, lambda r: r["cache_hits"])

    tok_v1 = cumsum(v1, lambda r: r["total_tokens"] / 1000.0)
    tok_v2 = cumsum(v2, lambda r: r["total_tokens"] / 1000.0)
    tok_v3 = cumsum(v3, lambda r: r["total_tokens"] / 1000.0)
    tok_hyb = cumsum(hyb, lambda r: r["total_tokens"] / 1000.0)

    fp_v1 = cumsum(v1, lambda r: int((not r["is_vulnerable"]) and r["predicted_vulnerable"]))
    fp_v2 = cumsum(v2, lambda r: int((not r["is_vulnerable"]) and r["predicted_vulnerable"]))
    fp_v3 = cumsum(v3, lambda r: int((not r["is_vulnerable"]) and r["predicted_vulnerable"]))
    fp_hyb = cumsum(hyb, lambda r: int((not r["is_vulnerable"]) and r["predicted_vulnerable"]))

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(11.4, 3.35))

    # Panel (a): Source expansions & cache hits
    ax1.plot(xs, exp_v1, label="V1 Expansions (336)", color=PALETTE["V1: Base-ReAct"], lw=2.0)
    ax1.plot(xs, exp_v2, label="V2 Expansions (234)", color=PALETTE["V2: EvoTaint-Mem"], lw=2.0)
    ax1.plot(xs, exp_v3, label="V3 Expansions (229)", color=PALETTE["V3: EvoTaint-Full (Online)"], lw=2.0)
    ax1.plot(xs, hit_v3, label="V3 Cache Hits (110)", color=PALETTE["V3: EvoTaint-Full (Online)"], lw=1.4, ls="--", alpha=0.8)
    ax1.annotate("-31.8%", xy=(96, 229), xytext=(63, 272),
                 arrowprops=dict(arrowstyle="->", color="#1E293B", lw=0.95), fontsize=8.0, fontweight="bold", color="#1E293B")
    ax1.set_title("(a) Source Expansions vs. Cache Hits", color="#1E293B")
    ax1.set_xlabel("Stream Unit Index (1..96)")
    ax1.set_ylabel("Cumulative Count")
    ax1.grid(True, linestyle="--", color="#CBD5E1", linewidth=0.6, alpha=0.8)
    ax1.legend(loc="upper left", frameon=True, framealpha=0.92, edgecolor="#E2E8F0", fontsize=7.4)

    # Panel (b): Cumulative token cost
    ax2.plot(xs, tok_v1, label="V1: Base-ReAct (653K)", color=PALETTE["V1: Base-ReAct"], lw=2.0)
    ax2.plot(xs, tok_v2, label="V2: EvoTaint-Mem (819K)", color=PALETTE["V2: EvoTaint-Mem"], lw=2.0)
    ax2.plot(xs, tok_v3, label="V3: EvoTaint-Full (806K)", color=PALETTE["V3: EvoTaint-Full (Online)"], lw=2.0)
    ax2.plot(xs, tok_hyb, label="Hybrid Co-Evolution (44K)", color=PALETTE["Hybrid Co-Evolution"], lw=2.1, ls="-.")
    ax2.annotate("Prompt\noverhead\n(+23% tok)", xy=(76, 655), xytext=(60, 700),
                 arrowprops=dict(arrowstyle="->", color="#2B4D70", lw=0.95), fontsize=7.2, color="#2B4D70")
    ax2.annotate("18.5x cheaper\nthan V3", xy=(85, 42), xytext=(44, 150),
                 arrowprops=dict(arrowstyle="->", color="#7E3A2D", lw=0.95), fontsize=7.5, fontweight="bold", color="#7E3A2D")
    ax2.set_title("(b) Cumulative Token Consumption", color="#1E293B")
    ax2.set_xlabel("Stream Unit Index (1..96)")
    ax2.set_ylabel("Cumulative Tokens (K)")
    ax2.grid(True, linestyle="--", color="#CBD5E1", linewidth=0.6, alpha=0.8)
    ax2.legend(loc="upper left", frameon=True, framealpha=0.92, edgecolor="#E2E8F0", fontsize=7.0)

    # Panel (c): Cumulative False Positives
    ax3.plot(xs, fp_v1, label="V1: Base-ReAct (11)", color=PALETTE["V1: Base-ReAct"], lw=2.0)
    ax3.plot(xs, fp_v2, label="V2: EvoTaint-Mem (4)", color=PALETTE["V2: EvoTaint-Mem"], lw=2.0)
    ax3.plot(xs, fp_v3, label="V3: EvoTaint-Full (7)", color=PALETTE["V3: EvoTaint-Full (Online)"], lw=2.0)
    ax3.plot(xs, fp_hyb, label="Hybrid Co-Evolution (0)", color=PALETTE["Hybrid Co-Evolution"], lw=2.1, ls="-.")
    ax3.annotate("IO.writeLine\npoisoning (6/7 FPs)", xy=(37, 5.0), xytext=(44, 2.7),
                 arrowprops=dict(arrowstyle="->", color="#1C3557", lw=0.95), fontsize=7.4, color="#1C3557")
    ax3.set_title("(c) Cumulative False Positives", color="#1E293B")
    ax3.set_xlabel("Stream Unit Index (1..96)")
    ax3.set_ylabel("Cumulative FP Count")
    ax3.set_ylim(-0.5, 12.2)
    ax3.grid(True, linestyle="--", color="#CBD5E1", linewidth=0.6, alpha=0.8)
    ax3.legend(loc="upper left", frameon=True, framealpha=0.92, edgecolor="#E2E8F0", fontsize=7.3)

    for ax in (ax1, ax2, ax3):
        ax.set_xlim(1, 96)
        ax.set_xticks([1, 24, 48, 72, 96])
        ax.spines["left"].set_color("#475569")
        ax.spines["bottom"].set_color("#475569")
        ax.tick_params(colors="#334155")

    plt.tight_layout(w_pad=1.1)
    fig.savefig(FIG / "evolution_trajectory.pdf", bbox_inches="tight")
    fig.savefig(FIG / "evolution_trajectory.png", dpi=240, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    make_architecture_figure()
    make_category_f1_figure()
    make_evolution_trajectory_figure()
    print("Generated all 3 publication figures in", FIG)
