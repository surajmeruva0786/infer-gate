# InferGate router · development evaluation

**22 December 2026** — The frozen policy is integrated in the Windows gateway, and held-out evaluation is complete. The learned route missed the release accuracy gate.

## Intended use

Select between local Qwen2.5 Instruct 0.5B and 1.5B Q4_K_M for short English multiple-choice science questions. The [candidate results](BENCHMARKS.md) apply to the pinned llama.cpp configuration and constrained letter decoding. They do not establish performance on free-form chat, other runtimes or unseen questions.

## Data and target

Use the corrected run beginning with `81dcb792` only. Exclude pilot repeats, incomplete pairs and the original unconstrained run. Preserve both-correct and both-wrong ties. For each complete pair subtract small-model correctness from large-model correctness. The pilot produced 7 losses, 131 ties and 62 wins. These are training observations. The equal Easy and Challenge sampling differs from the full development distribution. Benchmark questions may have appeared in model pretraining.

## Planned evaluation

Compare TF-IDF, frozen MiniLM linear and 385 → 64 → 3 neural models with simple baselines. Rank escalation by predicted win probability minus loss probability. Select on validation under at most 50% large calls including bypasses. Freeze before accessing test outcomes. Recommend automatic routing only when the paired 95% interval establishes a gain over longest-first at matched share, its upper bound on loss versus always-large is at most two points, and mean end-to-end latency improves. The CPU encoder timing is a feasibility probe only. See [held-out benchmark](BENCHMARKS.md#day-5--frozen-held-out-evaluation--22-december-2026).

See [data attribution and limitations](BENCHMARKS.md). Review redistribution rights before sharing derived artifacts.

## 19 December · development baselines

Training included 158 losses, 2,252 ties and 934 wins. Validation included 42 losses, 596 ties and 229 wins. The MiniLM plus length classifier predicted tie as its most likely class on 819 of 867 validation items. Its routing score still distinguishes items by the difference between win and loss probabilities. That score estimates the benefit of escalation, not the probability that an answer is correct.

The data audit and linear fits are complete. See the [validation comparison](BENCHMARKS.md#day-2--development-results--19-december-2026). Frozen MiniLM with log length ranked best among the linear models at 433 large calls. The gap to always-large remains substantial. The 385-input neural network, threshold selection, export and held-out checks remain pending. No candidate has been selected for deployment.

## 20 December · frozen policy

MiniLM with standardized log wordpiece length and multinomial logistic regression won validation. It selected 418 of 867 large calls and correctly answered 656 questions. It escalates at a gain score of 0.22416305865632222 or higher, with a forced large route above 256 wordpieces. The observed share is measured on validation and can drift with prompt mix. The fixed-seed neural checkpoint is available locally for both input widths. See [Day 3 comparison](BENCHMARKS.md#day-3--policy-selection--20-december-2026). Longest-first is the frozen simple comparator. Held-out and live latency evidence are pending.

## 22 December · gateway integration

The gateway applies the frozen policy to a single quiz message and uses the canonical letter grammar and eight-token limit. The response includes the actual served model and a routing reason. When only one backend is eligible, the gateway reports the forced choice. Manual text chat uses the explicit model alias. Live smoke matched the standalone policy for one automatic quiz. Held-out collection is complete and paired metrics are pending.

## 22 December · held-out findings

On 3,537 paired ARC questions the frozen router scored 72.75%, versus 73.03% for longest-first at the same 1,689 large calls. The paired gain was −0.28 percentage points (95% CI −1.58 to +1.02). Always-large scored 84.45%. The loss was 11.70 points (95% CI 10.46 to 12.92), beyond the two-point tolerance. Recommend manual model selection and retain the learned route as experimental opt-in. The formal latency study remains scheduled. See [held-out benchmark](BENCHMARKS.md#day-5--frozen-held-out-evaluation--22-december-2026).

## 24 December · backend eligibility

The frozen policy and held-out results apply to llama.cpp with per-question letter grammar. Ollama uses the same verified source tensors and is eligible for explicit manual chat and same-model fallback after a pre-send connection failure. The runtimes differ in generated outputs on training fixtures. Ollama remains outside automatic quiz routing and the canonical accuracy report.

## Day 7 · operational telemetry

Automatic requests log the frozen policy version and expected-gain score when scoring occurs. The score estimates incremental correctness under the learned model. It is not a correctness probability. Request logs omit question and completion text. Day 7 trial timings validate the benchmark runners. Formal timing remains a separate release measurement.

## Day 8 · release recommendation after timing

Manual selection is recommended. The learned route remains available as an experimental option. The frozen policy missed both held-out accuracy criteria. It also averaged 10.51 ms slower than direct constrained always-large in the native timing sample, with a paired 95% interval of +5.02 to +15.70 ms. The CPU Compose smoke verifies deployment behavior. It is outside the native timing comparison. See [full benchmark results](BENCHMARKS.md#day-8--full-timing-load-and-recovery).

## Day 9 distribution boundary

The clean-install path supports explicit model selection with the verified upstream GGUFs alone. Experimental routing requires the frozen private bundle or a local regeneration. The serving stage verifies and copies only its six required files. Redistribution of the derived checkpoint and per-item data stays subject to review. The accuracy values and freeze recorded above are unchanged by the packaging fixes.

## Day 10 verification

The model and encoder checksums match the frozen artifacts. A fresh process reproduced all 867 validation decisions. The native Ollama timeout adjustment affects the alternate manual backend. The frozen routing threshold, candidate pair, per-question grammar and held-out recommendation are unchanged. See [local release notes](RELEASE_NOTES.md).
