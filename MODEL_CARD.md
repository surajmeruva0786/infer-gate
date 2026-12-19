# InferGate router · development evaluation

**19 December 2026** — Linear routers were fitted and evaluated in memory. No deployment threshold, exported checkpoint or held-out metrics exist yet.

## Intended use

Select between local Qwen2.5 Instruct 0.5B and 1.5B Q4_K_M for short English multiple-choice science questions. The [candidate results](BENCHMARKS.md) apply to the pinned llama.cpp configuration and constrained letter decoding. They do not establish performance on free-form chat, other runtimes or unseen questions.

## Data and target

Use the corrected run beginning with `81dcb792` only. Exclude pilot repeats, incomplete pairs and the original unconstrained run. Preserve both-correct and both-wrong ties. For each complete pair subtract small-model correctness from large-model correctness. The pilot produced 7 losses, 131 ties and 62 wins. These are training observations. The equal Easy and Challenge sampling differs from the full development distribution. Benchmark questions may have appeared in model pretraining.

## Planned evaluation

Compare TF-IDF, frozen MiniLM linear and 385 → 64 → 3 neural models with simple baselines. Rank escalation by predicted win probability minus loss probability. Select on validation under at most 50% large calls including bypasses. Freeze before accessing test outcomes. Apply [section 6 of the plan](PLAN.md#6-benchmark-contract) before recommending automatic routing. The CPU encoder timing is a feasibility probe only.

See [data attribution and limitations](BENCHMARKS.md). Review redistribution rights before sharing derived artifacts.

## 19 December · development baselines

Training included 158 losses, 2,252 ties and 934 wins. Validation included 42 losses, 596 ties and 229 wins. The MiniLM plus length classifier predicted tie as its most likely class on 819 of 867 validation items. Its routing score still distinguishes items by the difference between win and loss probabilities. That score estimates the benefit of escalation, not the probability that an answer is correct.

The data audit and linear fits are complete. See the [validation comparison](BENCHMARKS.md#day-2--development-results--19-december-2026). Frozen MiniLM with log length ranked best among the linear models at 433 large calls. The gap to always-large remains substantial. The 385-input neural network, threshold selection, export and held-out checks remain pending. No candidate has been selected for deployment.
