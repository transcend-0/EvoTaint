# EvoTaint vs. Tai-e Experimental Summary (Juliet Test Suite for Java v1.3)

## 1. Overall Effectiveness Comparison

| Configuration | Total | TP | FP | FN | TN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Tai-e (Baseline) | 96 | 24 | 7 | 24 | 41 | 0.7742 | 0.5000 | 0.6076 |
| V1: Base-ReAct | 96 | 48 | 11 | 0 | 37 | 0.8136 | 1.0000 | 0.8972 |
| V2: EvoTaint-Mem | 96 | 47 | 4 | 1 | 44 | 0.9216 | 0.9792 | 0.9495 |
| V3: EvoTaint-Full (Online) | 96 | 46 | 7 | 2 | 41 | 0.8679 | 0.9583 | 0.9109 |
| V3: EvoTaint-Full (Held-out 80) | 80 | 39 | 11 | 1 | 29 | 0.7800 | 0.9750 | 0.8667 |
| Hybrid Co-Evolved (Tai-e + EvoTaint) | 96 | 35 | 0 | 13 | 48 | 1.0000 | 0.7292 | 0.8434 |

## 2. Category Breakdown (F1 / FP across 8 Flow-Variant Families)

| Category | Tai-e (Baseline) (F1/FP) | V1: Base-ReAct (F1/FP) | V2: EvoTaint-Mem (F1/FP) | V3: EvoTaint-Full (Online) (F1/FP) | V3: EvoTaint-Full (Held-out 80) (F1/FP) | Hybrid Co-Evolved (Tai-e + EvoTaint) (F1/FP) |
|---|---:|---:|---:|---:|---:|---:|
| branch_predicate | 0.727 / 1 | 1.000 / 0 | 1.000 / 0 | 0.923 / 1 | 0.833 / 2 | 0.909 / 0 |
| correlated_flag | 0.727 / 1 | 0.857 / 2 | 1.000 / 0 | 0.857 / 2 | 0.833 / 2 | 0.909 / 0 |
| deep_call_chain | 0.727 / 1 | 0.857 / 2 | 0.923 / 1 | 0.923 / 1 | 0.727 / 2 | 0.909 / 0 |
| field_and_alias | 0.667 / 2 | 0.923 / 1 | 1.000 / 0 | 0.923 / 1 | 1.000 / 0 | 0.909 / 0 |
| arrays | 0.727 / 1 | 0.800 / 3 | 1.000 / 0 | 0.923 / 1 | 0.909 / 1 | 0.909 / 0 |
| collections | 0.000 / 0 | 0.923 / 1 | 0.923 / 1 | 1.000 / 0 | 0.909 / 1 | 0.909 / 0 |
| serialization | 0.000 / 0 | 0.857 / 2 | 0.923 / 1 | 1.000 / 0 | 0.833 / 2 | 0.000 / 0 |
| polymorphism | 0.727 / 1 | 1.000 / 0 | 0.833 / 1 | 0.727 / 1 | 0.909 / 1 | 0.909 / 0 |

## 3. Efficiency & Token Consumption (V1 vs. V2 vs. V3)

| Configuration | Units | Avg Steps | Source Expansions | Cache Hits | Prompt Tokens | Completion (Reasoning) Tokens | Total Tokens | Total Serial Time (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| V1: Base-ReAct | 96 | 4.65 | 336 | 0 | 529,157 | 124,104 (26,061) | 653,261 | 7387.5 |
| V2: EvoTaint-Mem | 96 | 4.81 | 234 | 114 | 666,326 | 152,330 (33,548) | 818,656 | 8722.3 |
| V3: EvoTaint-Full (Online) | 96 | 4.71 | 229 | 110 | 654,997 | 151,285 (34,148) | 806,282 | 9106.5 |
| V3: EvoTaint-Full (Held-out 80) | 80 | 4.53 | 178 | 90 | 442,667 | 100,369 (22,766) | 543,036 | 2691.5 |
| Hybrid Co-Evolved (Tai-e + EvoTaint) | 96 | 0.39 | 0 | 0 | 38,169 | 5,508 (2,118) | 43,677 | 215.3 |
