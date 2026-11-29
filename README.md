# EvoTaint: Self-Evolving Neuro-Symbolic Taint Analysis and Bidirectional Co-Evolution with Tai-e

**EvoTaint** is a self-evolving neuro-symbolic static taint analyzer wrapped in a deterministic harness $\mathcal{H} = \langle \mathcal{C}, \mathcal{T}, \mathcal{M}, \mathcal{S} \rangle$, evaluated against **Tai-e (v0.5.4, 2-object-sensitive pointer analysis)** on a balanced, strictly anonymized 96-unit subset of the **NIST Juliet Test Suite for Java v1.3**.

Beyond standalone neuro-symbolic analysis, EvoTaint includes a bidirectional **Hybrid Co-Evolution** pipeline that exports learned declarative method summaries ($\mathcal{M}$) into Tai-e YAML taint specifications and applies evolved procedural pruning skills ($\mathcal{S}$) as a lightweight post-filter on Tai-e's warnings.

## Repository Structure

```text
EvoTaint/
├── README.md                          # Project overview, setup, and reproduction instructions
├── AGENTS.md                          # Agent-ready instructions for Codex / Claude Code / Antigravity
├── requirements.txt                   # Python dependencies
├── .env.example                       # Environment template for LLM API credentials
├── run_experiments.py                 # End-to-end runner for all configurations and analyses
├── scripts/
│   └── make_figures.py                # Generates publication vector figures
├── src/                               # Original EvoTaint implementation
│   ├── llm_client.py                  # OpenAI-compatible Chat Completions client with JSON repair
│   ├── indexer.py                     # Brace-balanced Java AST/method/field indexer + library API registry
│   ├── tools.py                       # 3 symbolic query tools with 3-key memory cache interception
│   ├── harness.py                     # Context manager (C), trajectory compaction, skill loading, M & S stores
│   ├── agent.py                       # Bounded ReAct loop (<=10 steps) + evidence-gated self-evolution engine
│   └── hybrid_exporter.py             # Bidirectional exporter (M -> Tai-e YAML) + S-guided warning filter
├── baseline/taie/                     # Symbolic baseline (Tai-e v0.5.4)
│   ├── download_taie.sh               # Downloads & SHA-256 verifies official tai-e-all-0.5.4.jar
│   ├── taint-config-base.yml          # Baseline Tai-e taint specification
│   ├── taint-config-evolved.yml       # Auto-synthesized evolved Tai-e specification from M
│   ├── run_taie.sh                    # Portable Tai-e execution script
│   └── parse_taie.py                  # Parses Tai-e taint flows into sink-level JSON metrics
├── benchmark/                         # Strictly anonymized 96-unit NIST Juliet Java v1.3 subset
│   ├── prepare_juliet.py              # Downloads Juliet v1.3, strips comments, anonymizes & compiles (Java 8)
│   ├── sanitized_src/                 # Anonymized Java source suite + BenchMocks + BenchDriverMain
│   ├── ground_truth.json              # 96-unit sink-level ground truth
│   ├── symbol_map.json                # Bijective mapping to original Juliet v1.3 classes
│   ├── lib/                           # Compile-time servlet/commons/javamail JAR dependencies
│   └── build/juliet-subset.jar        # Pre-compiled Java 8 bytecode JAR
└── memory/                            # Evolved declarative memory M and pruning skills S
    ├── method_summaries.json          # Final V3-Online declarative memory (72 summaries)
    ├── pruning_skills.json            # Final V3-Online procedural pruning skills (5 skills)
    └── runs/                          # Per-run memory snapshots (v2/, v3_online/, v3_warmup/)
```

## External Baseline & Benchmark References

- **Tai-e (v0.5.4)**: Pascal Lab, Nanjing University — <https://github.com/pascal-lab/Tai-e>
- **NIST Juliet Test Suite for Java v1.3**: NIST SAMATE SARD — <https://samate.nist.gov/SARD/test-suites/111>

## Prerequisites

- **Python 3.10+**
- **JDK 17+** (`java`, `javac`, `jar` available via `JAVA_HOME` or `PATH`)
- An **OpenAI-compatible Chat Completions API** key (only required if re-running LLM experiments)

Install Python dependencies:

```bash
pip install -r requirements.txt
```

Download the Tai-e v0.5.4 release JAR (verified via SHA-256):

```bash
bash baseline/taie/download_taie.sh
```

Configure API credentials (only for LLM runs):

```bash
cp .env.example .env
# Edit .env to set OPENAI_API_KEY, OPENAI_BASE_URL, and EVOTAINT_MODEL
```

## Reproduction Guide

### 1. Run Symbolic Baseline (Tai-e)

`run_taie.sh` will automatically invoke `download_taie.sh` if `baseline/taie/tai-e-all.jar` is not yet present:

```bash
# Baseline configuration (taint-config-base.yml)
bash baseline/taie/run_taie.sh
python3 baseline/taie/parse_taie.py

# Evolved configuration (taint-config-evolved.yml, Stage 1 of Hybrid Co-Evolution)
bash baseline/taie/run_taie.sh baseline/taie/taint-config-evolved.yml baseline/taie/tai-e-output-evolved
python3 baseline/taie/parse_taie.py \
  baseline/taie/tai-e-output-evolved \
  result/taie_evolved_raw.json \
  "Tai-e (Evolved)"
```

### 2. Rebuild Anonymized Juliet Benchmark from Scratch (Optional)

To re-extract, strip comments, bijectively anonymize, and recompile `benchmark/build/juliet-subset.jar` directly from NIST SARD:

```bash
python3 benchmark/prepare_juliet.py
```

*(If you already downloaded `2017-10-01-juliet-test-suite-for-java-v1-3.zip`, set `JULIET_ZIP=/path/to/juliet.zip`.)*

### 3. Run Full EvoTaint + Hybrid Co-Evolution Experiments

```bash
python3 run_experiments.py
```

### 4. Regenerate Figures

```bash
python3 scripts/make_figures.py
```

## License

This project is released under the [MIT License](LICENSE). Third-party artifacts (`Tai-e` and `NIST Juliet Test Suite for Java v1.3`) remain subject to their respective upstream licenses.
