# AGENTS.md — Automated Setup & Reproduction Guide for Coding Agents

This repository is structured so coding agents (Codex, Claude Code, Antigravity, etc.) can inspect, verify, and reproduce all symbolic and neuro-symbolic experiments with minimal guidance.

## Quick Verification (No API Key Required)

1. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
2. **Verify Java 17+ runtime and download Tai-e v0.5.4**:
   ```bash
   java -version
   bash baseline/taie/download_taie.sh
   ```
3. **Reproduce Tai-e Baseline (`cs:2-obj`) and verify F1 = 0.6076 (TP=24, FP=7, FN=24, TN=41)**:
   ```bash
   bash baseline/taie/run_taie.sh
   python3 baseline/taie/parse_taie.py
   ```
4. **Reproduce Tai-e Evolved (Stage 1 of Hybrid Co-Evolution) and verify F1 = 0.8235 (TP=35, FP=2, FN=13, TN=46)**:
   ```bash
   bash baseline/taie/run_taie.sh baseline/taie/taint-config-evolved.yml baseline/taie/tai-e-output-evolved
   python3 baseline/taie/parse_taie.py \
     baseline/taie/tai-e-output-evolved \
     result/taie_evolved_raw.json \
     "Tai-e (Evolved)"
   ```
5. **Regenerate all 3 publication figures from `result/*.json`**:
   ```bash
   python3 scripts/make_figures.py
   ```
6. **Verify Python indexer & symbolic tools offline**:
   ```bash
   python3 -c "from src.indexer import JavaIndexer; idx = JavaIndexer('benchmark/sanitized_src'); print('Indexed classes:', len(idx.classes))"
   ```

## Running LLM-Backed Experiments (Requires API Key)

1. Copy `.env.example` to `.env` and populate `OPENAI_API_KEY`, `OPENAI_BASE_URL`, and `EVOTAINT_MODEL` (never commit `.env`).
2. **Single-unit smoke test** (1 unit, stateless):
   ```bash
   python3 - <<'PY'
   import json
   from pathlib import Path
   from src.agent import analyze_unit
   from src.harness import HarnessState
   from src.indexer import JavaIndexer
   from src.llm_client import LLMClient

   units = json.loads(Path("benchmark/ground_truth.json").read_text())
   idx = JavaIndexer(Path("benchmark/sanitized_src"))
   state = HarnessState(memory_dir=None, enable_mem_read=False, enable_mem_write=False, enable_skill_read=False, enable_skill_write=False)
   res = analyze_unit(units[0], idx, state, LLMClient())
   print(res["unit_id"], "pred=", res["predicted_vulnerable"], "gt=", res["is_vulnerable"], "steps=", res["steps"])
   PY
   ```
3. **Full end-to-end suite** (resumes from `result/logs/*_ckpt.jsonl` if present; move `result/logs/` aside to run completely fresh):
   ```bash
   python3 run_experiments.py
   ```

## Key Source Modules

- `src/indexer.py`: Brace-balanced Java AST/method/field indexer and library specification registry.
- `src/tools.py`: Three deterministic symbolic tools (`inspect_method` with 3-key $\mathcal{M}$ cache interception, `resolve_target`, `inspect_field_access`).
- `src/harness.py`: Context assembly, trajectory compaction, progressive skill loading, and JSON persistence for $\mathcal{M}$ and $\mathcal{S}$.
- `src/agent.py`: Single-loop structured ReAct loop ($\le 10$ steps) and evidence-gated self-evolution updates.
- `src/hybrid_exporter.py`: Translates evolved $\mathcal{M}$ into `baseline/taie/taint-config-evolved.yml` and runs 1-step $\mathcal{S}$-guided false-positive filtering on Tai-e candidate flows.
