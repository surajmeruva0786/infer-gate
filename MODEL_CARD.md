# InferGate router · pre-training record

**17 December 2026** — Candidate models passed a feasibility pilot. No learned router, deployment threshold, trained checkpoint or held-out metrics exist yet.

## Intended use

Select between local Qwen2.5 Instruct 0.5B and 1.5B Q4_K_M for short English multiple-choice science questions. The [candidate results](BENCHMARKS.md) apply to the pinned llama.cpp configuration and constrained letter decoding. They do not establish performance on free-form chat, other runtimes or unseen questions.

## Data and target

Use the corrected run beginning with `81dcb792` only. Exclude pilot repeats, incomplete pairs and the original unconstrained run. Preserve both-correct and both-wrong ties. For each complete pair subtract small-model correctness from large-model correctness. The pilot produced 7 losses, 131 ties and 62 wins. These are training observations. The equal Easy and Challenge sampling differs from the full development distribution. Benchmark questions may have appeared in model pretraining.

## Planned evaluation

Compare TF-IDF, frozen MiniLM linear and 385 → 64 → 3 neural models with simple baselines. Rank escalation by predicted win probability minus loss probability. Select on validation under at most 50% large calls including bypasses. Freeze before accessing test outcomes. Apply [section 6 of the plan](PLAN.md#6-benchmark-contract) before recommending automatic routing. The CPU encoder timing is a feasibility probe only.

See [data attribution and limitations](BENCHMARKS.md). Review redistribution rights before sharing derived artifacts.
