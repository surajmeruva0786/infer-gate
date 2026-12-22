# InferGate router · development evaluation

**22 December 2026** — The frozen policy is integrated in the Windows gateway. Held-out collection is complete and analysis is pending.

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

## 20 December · frozen policy

MiniLM with standardized log wordpiece length and multinomial logistic regression won validation. It selected 418 of 867 large calls and correctly answered 656 questions. It escalates at a gain score of 0.22416305865632222 or higher, with a forced large route above 256 wordpieces. The observed share is measured on validation and can drift with prompt mix. The fixed-seed neural checkpoint is available locally for both input widths. See [Day 3 comparison](BENCHMARKS.md#day-3--policy-selection--20-december-2026). Longest-first is the frozen simple comparator. Held-out and live latency evidence are pending.

## 22 December · gateway integration

The gateway applies the frozen policy to a single quiz message and uses the canonical letter grammar and eight-token limit. The response includes the actual served model and a routing reason. When only one backend is eligible, the gateway reports the forced choice. Manual text chat uses the explicit model alias. Live smoke matched the standalone policy for one automatic quiz. Held-out collection is complete and paired metrics are pending.
