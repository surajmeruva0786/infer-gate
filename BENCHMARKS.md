# Windows feasibility pilot · 17 December 2026

Machine-readable release results are available for [held-out accuracy](benchmarks/held-out-aggregate.json) and [runtime latency, throughput and recovery](benchmarks/runtime-aggregate.json).

Training data only. Seed 17 sampled 100 Easy and 100 Challenge items from [AI2 ARC by Allen Institute for AI](https://huggingface.co/datasets/allenai/ai2_arc/tree/210d026faf9955653af8916fad021475a3f00453), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Changes include stem filtering, positional relabeling and a fixed letter instruction. Keep adapted data under the same terms. No per-item data published. [Asset pins](assets.py) include both Apache-2.0 Qwen2.5 Instruct Q4_K_M files. See [reproduction](DEVELOPMENT.md).

The preliminary split scan uses NFKC, case folding, collapsed whitespace and word trigram Jaccard ≥0.85. Test stems take precedence over validation, then training. Only IDs and stems were read for test. Of 7,787 rows, 39 were excluded across splits. Review near matches and conflicting keys on Day 2. Local split.json SHA-256 is `88b25880c67bbe19d1fa4b4e96281ef3d6359f1ce43ea7a7c3478316bf90f781`.

Xeon W-2133 (6 cores), 15.7 GiB usable RAM, Quadro P1000 4096 MiB, driver 581.80. llama.cpp b13418 CUDA 12.4, one process and one slot per model, 2,048 context, identical embedded chat template, temperature zero, seed 17, max eight tokens. Requests alternate model order per pair after a separate warm-up. Timings cover local HTTP calls including generation. Output hashes check exact repeats. Accuracy excludes repeats and counts malformed completions as incorrect.

## Original run · failed format criterion

Configuration `f6c72872eb9e7aeb0a2d8f2c6b9a6037217c038f18e8573c169adc1eafde95a8`. All 200 pairs completed. Only 150/200 small and 71/200 large outputs parsed, below 95% each. Correct counts were 84 and 58. Small alone won 62, large alone 36, both 22, neither 80. Mean calls took 93.3 and 247.9 ms. Each reproduced 20/20 outputs. The 440 calls took 74.41 seconds summed, zero retries. Peak working sets reached 1,208 and 1,754 MiB.

## Single correction

Restrict greedy decoding to one of the displayed letters through llama.cpp grammar `root ::= [ABCD]` for four choices, adapting to the actual option count. This changes the candidate configuration. Keep the same constraint for collection, evaluation and automatic serving. Preserve the original strict parser and isolate the runs. No reference key enters the grammar.

## Corrected run · pass

Configuration `81dcb7928e622e9a1a7ebe70797729ab834890a17e8653b2d233ae7000f1106a`. All 200 pairs completed (minimum 98%). Both models parsed 200/200 (minimum 95%). There were 69 correctness disagreements (minimum 20). The large model alone answered 62 correctly, small alone 7, both 110 and neither 21. Each model repeated 20/20 exact outputs. All 440 requests together took 59.44 seconds in client calls, with no retries or missing results.

| Qwen | Correct | Mean ms | Median ms | Peak working set MiB |
|---|---:|---:|---:|---:|
| 0.5B | 117/200 (58.5%) | 84.19 | 82.35 | 971 |
| 1.5B | 172/200 (86%) | 191.47 | 189.09 | 1,729 |

A device sample during collection showed 2,311 MiB used across the system and 73% GPU utilization. The warm mean difference was 107.28 ms. A four-thread CPU MiniLM ONNX probe averaged 7.15 ms for tokenization, encoding and normalized pooling over 200 prompts after five warm-ups. This suggests room for routing. It excludes the trained classifier and gateway. The probe overlapped the original pilot. No held-out or end-to-end benefit is established.

## Development collection started

| Split | Original | Exact exclusions | Near exclusions | Retained |
|---|---:|---:|---:|---:|
| Train | 3,370 | 25 | 1 | 3,344 (2,234 Easy, 1,110 Challenge) |
| Validation | 869 | 2 | 0 | 867 (570 Easy, 297 Challenge) |
| Test stems only | 3,548 | 8 | 3 | 3,537 |

Counts come from the preliminary manifest. No invalid development items were flagged. Reusing 200 corrected pairs left 4,011 new pairs at launch. At 0.27566 seconds per pair, that implies about 18.4 minutes of calls excluding startup, storage and retries. Verify actual completion separately. Do not generate test answers before policy freeze.

## Day 2 · development results · 19 December 2026

The corrected database passed SQLite integrity, configuration, renderer, manifest and scoring checks. All 8,422 primary calls parsed and scored correctly against their keys, with zero missing calls. The 40 repeat calls matched and were excluded. Rechecking all 35 exact and four near exclusions reproduced the existing split. Manual review confirmed the four near matches differed by minor wording or notation. Nine excluded rows could be compared with another development row. Seven had different answer texts with different choices. No identical choice list had a conflicting key. Where test was involved only IDs and stems were inspected. No test outcomes were generated or used.

| Split | Pairs | Small correct | Large correct | Loss | Tie | Win |
|---|---:|---:|---:|---:|---:|---:|
| Training | 3,344 | 2,075 | 2,851 | 158 | 2,252 | 934 |
| Validation | 867 | 540 | 727 | 42 | 596 | 229 |

Loss and win refer to switching to large. Always predicting a tie gets 596/867 (68.74%) on the three-class task. The routing comparison below measures quiz accuracy instead.

| Validation policy | Large calls | Correct or expected correct | Accuracy |
|---|---:|---:|---:|
| Always small | 0 | 540 | 62.28% |
| Always large | 867 | 727 | 83.85% |
| Uniform random | 433 | 633.39 | 73.06% |
| Shortest first | 433 | 616.625 | 71.12% |
| Longest first | 433 | 650.5 | 75.03% |
| TF-IDF logistic | 433 | 645 | 74.39% |
| MiniLM logistic | 433 | 653 | 75.32% |
| MiniLM plus length logistic | 433 | 656 | 75.66% |
| Hindsight oracle | 433 | 769 | 88.70% |

These are retrospective rankings with uniform tie breaking in expectation at the cutoff. The oracle alone sees outcomes for ranking. All linear models use multinomial logistic regression (C=1, seed 17) ranked by win probability minus loss probability. TF-IDF uses default word features fit on training only. Length counts MiniLM wordpieces including special tokens. Append standardized natural log length using training statistics only.

The best linear ranking beat longest-first by 0.63 percentage points and trailed always-large by 8.19 points. This exceeds the planned two-point loss tolerance on validation. The oracle shows theoretical headroom. No deployment threshold, held-out conclusion or automatic routing recommendation follows from this comparison.

### Feature and routing time

The [reproduction steps](DEVELOPMENT.md#day-2-reproduction) use the same MiniLM revision as the pilot, `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`. The local `day2.json` records the configuration and cache digests. The arrays in `day2-timing.npz` contain 200 warm measurements in milliseconds for each of `tfidf`, `minilm` and `minilm_length`.

Frozen MiniLM ONNX on four CPU threads averaged 6.28 ms over 4,211 uncached encodings after five warm-ups. Maximum length was 222 of 256 tokens. Zero truncations or bypasses. Cache SHA-256 was `4cb71cdee874281eec349d480f7e0eba9e7596da6f65b006b7173b9e5570aa4e` including timings, which vary on regeneration.

Two runs reproduced the same rankings by correct count. In the second run, fresh single-item features and scores agreed with batch replay within numerical tolerance on 205 validation items. After five warm-ups the first 200 measured items were all Easy, so timings may differ for Challenge. Mean / p95 milliseconds were 1.09 / 1.30 for TF-IDF, 6.24 / 9.00 for MiniLM and 6.22 / 9.00 with length. Both MiniLM paths include the same measured encoding and scaling time plus their own classifier call. These timings exclude gateway and generation. Small timing differences between MiniLM variants are inconclusive.

## Day 3 · policy selection · 20 December 2026

CPU PyTorch trained three seeds for each input width. The same stratified inner split used 2,842 training rows for fitting and 502 for early stopping. The audited development split retains one row per duplicate stem group. AdamW, batch size 64, learning rate 0.001, cross-entropy and patience four on inner loss followed the approved plan. JSON curves include train and inner loss for every epoch. Seed 17 was fixed before fitting for deployment comparison. Seeds 29 and 43 show variation.

| Validation candidate | Correct / 867 | Large calls | Best epoch |
|---|---:|---:|---:|
| TF-IDF logistic | 645 | 433 | |
| MiniLM logistic | 653 | 433 | |
| MiniLM plus length logistic | 656 | 418 | |
| MiniLM MLP, seed 17 | 650 | 432 | 6 |
| MiniLM MLP, seed 29 | 648 | 432 | 9 |
| MiniLM MLP, seed 43 | 643 | 433 | 7 |
| MiniLM plus length MLP, seed 17 | 649 | 421 | 9 |
| MiniLM plus length MLP, seed 29 | 655 | 433 | 9 |
| MiniLM plus length MLP, seed 43 | 649 | 431 | 10 |

Validation chose the best accuracy within 433 calls. For ties within each model, the threshold search preferred fewer calls. It evaluates midpoints between distinct scores so equal scores receive the same decision. The routing time estimates are CPU feature and classifier measurements for tie breaking. No model tied for first. The selected logistic threshold is **0.22416305865632222** with a large-call rate of **48.21%** and **75.66%** accuracy. The validation gap to always-large was 8.19 percentage points. Longest-first was frozen as the simple comparator based on same-budget validation replay against random and shortest-first.

A fresh process re-encoded every validation prompt and reproduced all 867 decisions. The [freeze and reproduction instructions](DEVELOPMENT.md#day-3-training-and-freeze) record the local files and integrity check. The release decision still depends on paired held-out uncertainty and measured end-to-end time.

## Day 4 · held-out collection and live gateway smoke · 22 December 2026

The database associated with freeze `f003859acbcc…` passed SQLite integrity checking. Its IDs matched both expected calls for every retained test question. All 7,074 calls across 3,537 pairs returned status `ok`, with zero missing or unexpected records. This check read identifiers and statuses. Paired scoring, uncertainty estimates and release evaluation are pending.

On the Windows Quadro P1000, the OpenAI Python client with retries disabled returned a manual completion from `qwen2.5-0.5b-instruct` (48 total tokens). An automatic planet question returned `A` from `qwen2.5-1.5b-instruct` (54 total tokens), matching the standalone frozen policy. The automatic response identified its routing reason and request ID. curl returned the authenticated model list. This smoke run verifies connectivity and response structure. The formal time comparison is a separate benchmark.

## Day 5 · frozen held-out evaluation · 22 December 2026

Replayed 3,537 audited ARC pairs collected under configuration `81dcb792…`. All 3,537 pairs scored against the reference keys and fit the encoder. Missing pairs and forced large routes were both zero, so missing-pair sensitivity bounds collapse to the observed results. Freeze SHA-256 is `f003859acbccddc91422edec2cecf09498c34a3c19c75e9ef6b41ee3989b20ee`. Held-out SQLite SHA-256 is `792410d61576d3210101f1a7a0897dddff299412c41040513c87d89a2e228e85`. A second run reproduced the aggregate report SHA-256 `653d9561cbce8061e63ed380cb1685eb71b1e06698252130513504e81b4db110`.

| Policy | Large calls | Pooled | Easy (2,369) | Challenge (1,168) | Macro |
|---|---:|---:|---:|---:|---:|
| Always small | 0 | 59.94% | 67.37% | 44.86% | 56.12% |
| Random expected | 1,689 | 71.64% | 77.87% | 59.01% | 68.44% |
| Frozen policy | 1,689 | 72.75% | 78.60% | 60.87% | 69.74% |
| Longest-first | 1,689 | 73.03% | 78.05% | 62.84% | 70.45% |
| Always large | 3,537 | 84.45% | 89.36% | 74.49% | 81.92% |
| Hindsight oracle | 1,689 | 88.80% | 92.87% | 80.57% | 86.72% |

Longest-first ranks by encoder wordpieces with special tokens. Equal lengths are ordered by SHA-256 of seed 17 and item ID before scoring. The comparator uses the same forced calls and the frozen policy's realized global share of 47.75%. Conditional paired percentile intervals resample the retained question groups within Easy and Challenge 2,000 times with seed 17. They condition on the selected full-sample routes and the outcome-independent tie order.

| Contrast | Difference in percentage points | Paired 95% CI |
|---|---:|---:|
| Frozen minus longest-first | −0.28 | [−1.58, +1.02] |
| Always-large minus frozen | +11.70 | [+10.46, +12.92] |
| Oracle minus frozen | +16.06 | [+14.87, +17.19] |

Both candidates were correct on 1,966 questions. The large model alone was correct on 1,021, the small alone on 154 and neither on 396. The frozen router missed 482 opportunities among 1,848 small calls (26.08%) and escalated on 86 small-only wins among 1,689 large calls (5.09%). The frozen/longest accuracy by wordpiece count was 75.90%/67.32% for 1–64 (2,050 items), 68.47%/81.04% for 65–128 (1,440) and 65.96%/76.60% for 129–256 (47). The last group is small. See [matched-share plot](benchmarks/held-out-accuracy.svg). Ranking curves are retrospective. The marked threshold was frozen on validation.

Prediction metrics were macro F1 0.295, log loss 0.769, multiclass Brier 0.471, win AUROC 0.559 and win average precision 0.329. The aggregate JSON contains the confusion matrix and win reliability bins. These results apply to the fixed ARC distribution, recorded Qwen pair and pinned runtime.

**Accuracy gate failed.** The interval versus longest-first spans zero, and the loss versus always-large exceeds the two-point tolerance. The release plan therefore recommends manual selection and an experimental opt-in learned route. Day 8 still measures end-to-end latency. Eight live gateway requests across Easy, Challenge and both route choices agreed with the offline decisions. This was a parity demonstration outside the formal latency benchmark.

## Day 6 · Ollama comparison and live fallback · 24 December 2026

Ollama 0.32.5 imported both pinned GGUFs. The imported bytes had different file digests after serialization. All 291 small-model tensors and 339 large-model tensors matched the original by name, shape, quantization type and bytes. Ollama ran on CPU beside the CUDA llama.cpp pair.

The comparison used seed 17 to sample 25 Easy and 25 Challenge training prompts per model. Both backends used temperature 0, seed 17, context 2,048 and an eight-token cap. The LF ChatML reference renderer matched llama.cpp's template endpoint on all 50 prompts per model. Ollama used native chat without a grammar. Answer matches compare trimmed text exactly. This is a compatibility check under different decoding constraints.

| Model | Paired prompts | Ollama single valid letters | Exact answer matches | Full usage-count matches |
|---|---:|---:|---:|---:|
| Qwen 0.5B | 50 | 34 | 30 | 34 |
| Qwen 1.5B | 50 | 8 | 8 | 8 |

Live gateway calls returned completions for all four manual aliases. After the launcher stopped its small llama.cpp process, the pinned request returned 503 by default. The same request with fallback opt-in returned 200 from the small Ollama import and identified the switch in its headers. Oversized context returned 400. Automated tests showed that permanent rejection, rate-limit responses and ambiguous read or write failures never trigger a second attempt. The private aggregate report is `INFERGATE_DATA/day3/day6-runtime-report.json`.

## Day 7 · benchmark trials · 24 December 2026

The synthetic in-process trial completed 18 load cells with eight measured requests per cell across 0 and 100 ms delays, direct/manual/auto paths and concurrency 1/4/16. Each of six fault classes ran three requests. Connection refusal recovered three of three with one alternate attempt each. Exhausted alternatives made one alternate attempt each and returned 503. Authentication failure, 429, malformed response and ambiguous read timeout made zero alternate attempts. The synthetic trial used a fixed encoder fixture and checked TCP-free ASGI behavior and instrumentation.

The live trial completed four measured requests per mode on the local pinned runtimes. Median client times were 81.27 ms direct large with grammar, 161.14 ms manual large, 119.67 ms automatic and 682.15 ms manual Ollama. Manual requests use ordinary text generation. Sample size is four per mode and these trial values only validate the runner. Use the full runs for the formal analysis.

## Day 8 · full timing, load and recovery

The full native run completed on 24 December and was reviewed on 27 December. The pinned Windows llama.cpp processes used the Quadro P1000 with the Xeon W-2133 host and 15.7 GiB usable RAM. Ollama 0.32.5 ran on CPU. The sampled 200 held-out items were interleaved across three repeats for direct constrained always-large, gateway manual large and gateway auto. Ollama ran separately. Launcher startup through gateway liveness was 44.09 seconds, including local model import checks. Startup was excluded from request percentiles.

| Live request path | Samples | Mean ms | p50 ms | p95 ms | p99 ms |
|---|---:|---:|---:|---:|---:|
| Direct always-large, letter grammar | 600 | 102.92 | 82.45 | 187.39 | 216.10 |
| Gateway manual large, text | 600 | 157.63 | 151.70 | 261.80 | 322.70 |
| Gateway automatic, letter grammar | 600 | 113.42 | 109.17 | 194.49 | 236.90 |
| Gateway manual Ollama large, text | 200 | 741.66 | 707.76 | 1,000.58 | 1,241.20 |

Automatic selected the large model on 291 of 600 requests (48.50%) and made the same model choice on every repeat for all 200 items. Direct constrained and automatic were correct on 513 and 445 calls respectively. The manual arms use unconstrained text and their exact-letter rates are excluded from the accuracy gate. Per-request gateway spans gave generation p50/p95 of 78.35/164.15 ms for auto, 137.93/249.24 ms for manual llama.cpp and 701.45/993.06 ms for manual Ollama. The automatic encoder and scorer span was 11.69/19.68 ms. The native harness did not archive per-process memory or thermal samples.

The automatic route added **10.51 ms** on average relative to direct constrained always-large. The paired 95% percentile interval was **+5.02 to +15.70 ms**, resampling the 200 questions 2,000 times with all three repeats kept together. The comparison includes the gateway path. Held-out accuracy and live latency both miss the policy recommendation rule. Manual selection remains recommended and the learned route is experimental.

The controlled run completed **54,000 successful requests** across 54 measured cells. Each delay, path and concurrency combination had 1,000 measured requests in each of three runs. The table shows medians of run summaries at 16 clients. The runtime uses in-process ASGI and injected upstream delays. It measures controlled gateway load.

| Target delay | Path | Median run RPS | Median run p50/p95/p99 ms |
|---|---|---:|---:|
| 0 ms | Direct | 5,639.70 | 2.79 / 3.16 / 3.42 |
| 0 ms | Manual | 476.85 | 31.20 / 50.12 / 65.58 |
| 0 ms | Auto | 182.15 | 85.94 / 105.37 / 121.55 |
| 100 ms | Direct | 145.42 | 110.58 / 120.11 / 126.41 |
| 100 ms | Manual | 111.23 | 142.61 / 166.18 / 186.24 |
| 100 ms | Auto | 111.74 | 145.22 / 180.05 / 194.81 |

The highest observed process RSS at these cells was about 202 MiB. Full results include concurrency 1 and 4 plus queue, generation and encoding spans. Recovery tested 100 calls per fault. Refusal with a viable alternate recovered 100/100 (p95 3.19 ms). Exhausted alternatives failed 100/100 with 503 after one alternate each. The 429, 401, malformed response and injected read-timeout cases triggered zero alternate attempts across 400 calls. Their gateway statuses were 429, 502, 502 and 504. The injected timing models error handling and does not measure a real socket read timeout. Live outage evidence is recorded in Day 6.

Run [review_benchmarks.py](review_benchmarks.py) to validate counts and regenerate the summary and input digests in `artifacts/day8-review.json`. The underlying local JSON and logs remain available for detailed analysis.

## Day 9 release rehearsal

Fresh checkout checks exercise setup and deployment. They are outside the formal latency sample. The Day 5 held-out SVG is regenerated from the same aggregate report with Vega-Lite. The change removes Pillow from the locked optional plotting stack and preserves the underlying accuracy metrics and policy. The Day 8 timing results continue to support manual model selection.

## Day 10 final evidence review

The held-out report SHA-256 matched the Day 5 record. The frozen classifier, both seed-17 neural checkpoints, scaler bundle, split and embedding cache matched the freeze record, and a fresh process reproduced all 867 validation decisions. The Ollama cold-start adjustment applies to manual native chat and same-model fallback. It leaves the held-out evaluation and the Day 8 benchmark settings intact.
