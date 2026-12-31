# InferGate v0.1 | Approved technical plan

Approved 16 December 2026 · Schedule updated 17 December · [Daily checklist](ROADMAP.md)

**Approved scope** — Use Days 1–5 for the local experiment and first integration, then Days 6–10 for reliability, packaging and verification. Build a self-hosted gateway with two real inference backends. Train a router on paired outcomes for **short English multiple-choice science questions**. Keep ordinary text chat available through explicit model selection. Spend no money and require no cloud keys.

The first user is a developer building a quiz or study app who wants to run a small model locally and escalate selectively. The question is whether we can get more answers right than a simple routing rule at the same number of large-model calls, and whether that advantage survives the time spent routing. This is a narrower claim than general chat optimization.

## Windows handoff

**19 December implementation record** — [Day 2](BENCHMARKS.md#day-2--development-results--19-december-2026) completed the development audit and validation rankings. The frozen encoder uses the pinned MiniLM ONNX export on CPU with mean pooling and L2 normalization. Keep this feature path for the neural comparison. Verify parity before switching encoder runtimes. Longest-first led the simple comparators. The 433-call rankings used the whole validation batch, so Day 3 still needs to select and freeze a per-request threshold under section 4. Section 6 release criteria remain unchanged.

**17 December implementation record** — The four setup steps below are complete. [Day 1 results](BENCHMARKS.md) establish the canonical collection settings. The original free-text pilot failed the parse threshold. The one allowed correction restricts greedy generation to a single displayed choice letter using a per-item grammar. Apply this to both candidates in sections 3 and 5, including automatic serving and parity tests. Keep manual chat unrestricted by this grammar. Verify equivalent constraints separately before treating Ollama as eligible for automatic fallback. The acceptance thresholds and release criteria remain unchanged.

The original planning session ended before installation or experiments. Check the [handoff log](ROADMAP.md#handoff-log) for current progress.

1. Check the GPU model, dedicated VRAM, driver, CPU, RAM and available disk space. Verify acceleration separately for llama.cpp and PyTorch. Use CUDA only if supported.
2. Check Python, uv, llama.cpp, Ollama and Docker availability. Record the actual setup and PowerShell instructions in DEVELOPMENT.md as work proceeds.
3. Choose a local data directory on the spacious drive. Keep model weights, datasets, caches, credentials and generated checkpoints out of Git. Set up ignore rules before downloading assets.
4. Follow section 3 for the 200-question training pilot. Record the hardware, timings, accuracy and disagreement counts before deciding whether to start full collection.

## 1. Why this scope

- The Windows PC is the primary machine for development, data collection and benchmarking. The original brief estimates 4 GB VRAM and 16 GB RAM. Verify the actual hardware before choosing an acceleration backend. Keep CPU execution available. The Mac is optional.
- A model name alone cannot identify an experiment. Quantization, chat template, runtime, output limit and decoding can change the winner. Pin the complete configuration. Training the router requires running or replaying both candidates, while serving normally calls one.
- The project brief puts local inference late in the roadmap. Move **two existing local servers** forward because this removes billing, quota and cross-provider label dependencies. This gives two provider adapters on one machine. It does not demonstrate independent cloud availability. Keep cloud integration separate.
- API compatibility, request balancing and retries already exist in [LiteLLM](https://docs.litellm.ai/docs/routing), [OpenRouter](https://openrouter.ai/docs/guides/routing/provider-selection) and [Portkey](https://portkey.ai/docs/product/ai-gateway/fallbacks). [RouteLLM](https://arxiv.org/abs/2406.18665) established preference-based threshold routing. [LLMRouterBench](https://arxiv.org/abs/2601.07206) studies many routing methods. InferGate's contribution will be a reproducible comparison on modest hardware with the same decision policy in evaluation and serving. No novelty claim for the underlying algorithm.
- A single decision cannot simultaneously learn reliability, price, latency and quality from preference labels. Keep availability and capabilities as hard filters. Learn incremental quality. Measure runtime independently. Do not add arbitrary weighted scores, an LLM judge, or a separate routing service.

## 2. Data and candidates

### Selected experiment

Use [AI2 ARC, Easy and Challenge](https://huggingface.co/datasets/allenai/ai2_arc/blob/main/README.md). It supplies questions, labeled choices and reference keys. **We must generate both model answers.** The official counts below are before validation or deduplication.

| Split | Easy | Challenge | Total | Use |
|---|---:|---:|---:|---|
| Train | 2,251 | 1,119 | 3,370 | Pilot, fitting, inner selection |
| Validation | 570 | 299 | 869 | Policy and threshold selection |
| Test | 2,376 | 1,172 | 3,548 | Locked final evaluation |
| Total | 5,197 | 2,590 | 7,787 | Up to 15,574 generation calls |

This yields fewer than 5,000 training prompts. Two answers still count as one training example. Preserve the large test split. The card lists CC BY-SA 4.0. Record attribution, source revision and modifications, follow [ShareAlike conditions](https://creativecommons.org/licenses/by-sa/4.0/) on adapted material, and keep data terms separate from code. Release fetching and scoring scripts plus aggregates by default. Review rights for the derived checkpoint and per-item exports before distribution. Provide reproducible local checkpoint creation even if public redistribution remains unresolved.

Use official Qwen2.5 Instruct **Q4_K_M** files. Both repositories list Apache 2.0. Keep upstream notices and verify digests against the pinned revision before use.

| Role | Official GGUF file | Listed size | SHA-256 observed |
|---|---|---:|---|
| Small | [0.5B](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/blob/main/qwen2.5-0.5b-instruct-q4_k_m.gguf) | 491 MB | `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db` |
| Large | [1.5B](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/blob/main/qwen2.5-1.5b-instruct-q4_k_m.gguf) | 1.12 GB | `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e` |

File sizes exclude runtime buffers and context memory. Same family simplifies comparison. These sizes make local collection plausible, but a meaningful accuracy gap and predictable disagreements remain hypotheses. A larger model can lose on individual items. If the pilot fails, investigate prompt formatting and measurement first. Any change to the pair requires new labels and a new experiment version.

### Other datasets and the cloud alternative

| Source | Useful evidence | Decision |
|---|---|---|
| [xRouteBench](https://huggingface.co/datasets/ulab-ai/xRouteBench) and [paper](https://arxiv.org/pdf/2608.06867) | Generic configuration reports 4,487 train and 3,729 test queries across 18 candidates. Includes both GPT-OSS sizes, performance, tokens and time from Together for this pair. | Best precomputed fit for a future cloud study. No explicit dataset license found on the card. Confirm usage and underlying task rights before downloading. Audit actual paired coverage, scoring and missing runs. Do not pool F1 and exact match as equivalent accuracy. |
| [RouteLLM GPT-4 dataset](https://huggingface.co/datasets/routellm/gpt4_dataset) | Apache-2.0 card, roughly 109k train rows, GPT-4 and Mixtral answers with a 1–5 judge score. | Good historical preference replication. A judge score is not a pair of objective correctness labels. Cannot justify transfer to Qwen. |
| [Arena human preferences](https://huggingface.co/datasets/lmarena-ai/arena-human-preference-55k) | Apache-2.0 card, about 57.5k battles across many model versions, ties and multi-turn items. | Useful for preference research after pair counts, privacy review and conversation grouping. Total battles overstate exact-pair coverage. |
| [RouterBench](https://huggingface.co/datasets/withmartian/routerbench) | Over 30k prompts and 11 models with recorded performance and costs. | Useful replay reference. Historical model mix, uncertain data permissions and stale rates make it a poor live match. |
| [GSM8K](https://huggingface.co/datasets/openai/gsm8k) | MIT card, about 7.47k train math problems. | Future independent arithmetic study. Longer decoding and numeric parsing increase collection time. Both tiny models may fail together. |
| [MMLU](https://huggingface.co/datasets/cais/mmlu) | Broad academic multiple choice, MIT card. | Later domain-shift check on deduplicated, untouched subjects. Never tune on its test labels or describe it as free-form chat. |

**Cloud path after v0.1** — GPT-OSS 20B and 120B are the strongest precomputed candidate pair identified. [Groq's catalog](https://console.groq.com/docs/models) lists input/output dollars per million tokens of 0.17/0.36 and 0.33/0.71 respectively. [Free limits](https://console.groq.com/docs/rate-limits) showed 100 requests per day per model, subject to account limits. Even 4,487 pairs would take at least 45 days at that allowance. [OpenRouter 20B](https://openrouter.ai/openai/gpt-oss-20b:free) and [120B](https://openrouter.ai/openai/gpt-oss-120b:free) have free listings, with [quota limits](https://openrouter.ai/docs/api/reference/limits) and changing upstream availability. [Groq retired the previously popular Llama pair](https://console.groq.com/docs/deprecations). Recheck terms including [Groq's service restrictions](https://console.groq.com/docs/legal/services-agreement), privacy, endpoints, quotas and pricing before integration. No bulk cloud collection in this plan. A Together replay priced at Groq rates is a hypothetical scenario. A new provider needs fresh paired validation before automatic routing.

## 3. Collection protocol and early stop

1. Pin dataset revision, model hashes, runtime build, tokenizer, template, context and seeds. Use a fixed single-user instruction with choices rendered in original order and a request for one letter. Map numeric or nonstandard choice keys to letters by position. Reject malformed keys and report counts. Keep answer keys outside all model inputs.
2. Group normalized question stems across both subsets. Normalize whitespace and Unicode, hash exact matches, review token-shingle Jaccard matches at or above 0.85. Ignore shared instructions when grouping. Keep test groups in test, remove overlapping development rows, then prefer validation to train. Collapse within-split duplicates and flag conflicting keys. Keep a manifest with removal reasons. Never consult test outcomes during development.
3. Use [llama.cpp server](https://github.com/ggml-org/llama.cpp/tree/master/tools/server) for both canonical models, one endpoint per model. Greedy decoding, fixed seed where supported, same verified [chat template](https://huggingface.co/docs/transformers/en/chat_templating), 2,048-token context and eight generated tokens maximum. Record prompt and generation token counts, duration, status, parse result and correctness. Use resumable local records keyed by item, model and configuration hash.
4. First run 200 seeded train items, 100 per subset. Warm each model, alternate order, repeat 20 pairs and measure reproducibility, memory and elapsed time. Score a single valid letter after whitespace and optional terminal punctuation. A malformed completed answer is wrong. A transport failure is missing, retried once offline and reported separately. Never execute generated text.
5. **Proposed pilot criteria** — at least 98% paired completion, at least 95% parseable per model, at least 20 disagreements in correctness, and some measurable reason to use the smaller model after routing overhead. Inspect both directional wins. A negative or negligible large-model advantage triggers a larger train-only check before choosing a reference. These are feasibility screens, not statistical proof. If they fail after one documented correction, bring the evidence back for a scope decision before full collection.
6. Estimate remaining wall time from measured warm seconds per pair. At 0.5, 2 or 5 seconds per pair the full run would take approximately 1.1, 4.3 or 10.8 hours respectively, excluding setup, retries and repeats. These are scenarios. Collect train and validation first. Lock policy before running test. Record actual time and failures.
7. Import the same files into [Ollama](https://docs.ollama.com/import). Compare rendered prompts, settings and answers on 50 training examples per model using its [native chat API](https://docs.ollama.com/api/chat). Document disagreements. Treat this as a second backend with its own behavior. Keep its results out of the canonical accuracy report.

## 4. Learning and policy

For each paired item define **gain = large correctness − small correctness**. Values are +1 when escalation fixes an error, −1 when it breaks an answer and 0 when both have the same correctness. Retain both-correct and both-wrong items. A binary classifier of large-only wins ignores the harm of switching away from a correct small answer.

- Predict probabilities of loss, tie and win. Rank by expected gain, P(win) − P(loss). This directly estimates the value of one large call under a call-share budget. It is neither a confidence in truth nor a time estimate. Score the prompt once before generation.
- Freeze [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2), Apache 2.0, 384 dimensions. Cache normalized embeddings by prompt and encoder revision for offline work. All 7,787 float32 vectors require about 11.4 MiB. Append standardized log token length, fit scaling on train only. Exclude task ID, split, source difficulty, answers, generated tokens and actual response times. Compare embeddings with and without length.
- Count wordpieces with special tokens before encoding. Above 256, bypass learned routing to the large candidate within its context and report coverage and cost. Include bypasses in end-to-end metrics. If frequent, compare [BGE-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5) with 512-token input on development data. No unmeasured claim of encoder superiority.
- Train multinomial logistic regression and a PyTorch 385 → 64 → 3 network with ReLU, dropout 0.2 and cross-entropy. Start AdamW at 0.001, batch 64, 30 epochs maximum, patience four on inner grouped validation loss. Seeds 17, 29 and 43. Keep a fixed deployment seed, report seed spread. No encoder fine-tuning. CPU default, optional accelerator parity check. Test a cheap TF-IDF linear model to see if embeddings earn their latency.
- Compare always small, always large, random at matched large share, length rule with direction chosen on development data, both linear baselines, MLP and a hindsight oracle. The oracle spends on positive gains first and is an upper bound. Benchmark a constant tie predictor for classification. Keep the neural checkpoint and its results even if a linear router wins.
- On validation, maximize accuracy subject to **at most 50% large calls** including bypasses. Break ties by lower measured routing time then simplicity. Freeze the winner and threshold. If forced calls alone exceed the budget, report infeasibility. The threshold controls expected share, with no hard per-window guarantee. A frozen threshold can drift on test. Do not retune.

## 5. Gateway and operational boundaries

One Python 3.11 package and one Uvicorn worker. Use FastAPI, Pydantic v2 strict schemas, HTTPX, PyTorch, Sentence Transformers, NumPy, scikit-learn, PyArrow for offline Parquet, pytest, Ruff, uv lockfile, GitHub Actions and Docker. Install training and benchmark extras separately. Pin tested versions after a clean install on Windows and Linux CPU. The two existing inference runtimes stay outside the gateway. [vLLM](https://docs.vllm.ai/en/latest/serving/online_serving/openai_compatible_server/) is a future serving option if accelerator deployment warrants it.

```text
Client → size limit and authentication → schema and quota → eligible deployments
       → manual selection or prompt encoder and policy → async adapter
       → normalized answer or bounded fallback → redacted event and response
```

- Keep API, policy, providers and shared feature extraction in src/infergate. Separate offline training, benchmarks, tests and examples. Use the same renderer, feature transforms and policy in both paths. Load the encoder, verified checkpoint, scaler, threshold and HTTP pool once via [FastAPI lifespan](https://fastapi.tiangolo.com/advanced/events/). Bound CPU work off the event loop. Reject incompatible artifacts. Do not deserialize arbitrary user checkpoints.
- Public GET /health returns process liveness. GET /ready returns minimal readiness without secrets. Authenticated GET /v1/models lists configured aliases. POST /v1/chat/completions accepts a documented non-streaming text subset. Support model, messages, temperature, max_tokens and stream=false. Return standard choices, finish reason, usage when known, actual served model and a request ID. Reject unsupported fields, tools, images and streaming. Verify curl and the [OpenAI Python client](https://github.com/openai/openai-python) with client retries disabled.
- **Manual** accepts an explicit backend/model alias and valid text history. Never silently switch a pinned model. **infergate/auto** accepts one English quiz item in the documented question-and-choices format. Use the training renderer, fixed greedy settings and eight-token cap. Reject incompatible settings or malformed layouts with helpful errors. Domain eligibility beyond syntax is a documented caller responsibility. General chat needs manual selection. If only one eligible candidate is available, disclose the forced choice. No eligible candidate or missing router returns 503 for auto.
- Registry tracks backend, operator-controlled URL, model digest, settings, capability flags, context, applicable pricing and verification date. Implement llama.cpp OpenAI-style and Ollama native request mapping, response normalization, usage and error translation. Configure both candidates on llama.cpp for the canonical run. Allow explicit manual Ollama use and opt-in same-model failover to the verified Ollama deployment. Never equate runtime parity with identical quality. No automatic cloud transfer.
- Initial limits are configurable. Start with a 64 KiB body cap, one local client key stored as a digest of a high-entropy random token, constant-time comparison, 30 requests/minute per key and two in-flight generations. Validate rendered input plus requested output against model context. Bind locally, disable CORS by default, forbid user-supplied hosts and redirects. Keep provider credentials separate. Test oversized bodies, schema errors, key leakage, concurrency, quotas and downstream errors.
- Use [HTTPX timeouts](https://www.python-httpx.org/advanced/timeouts/) plus a 30-second total deadline including queue time, initially two seconds to connect. At most one alternate attempt on pre-send connection failure or explicit transient rejection known to precede generation. Respect Retry-After and remaining time. No blind retries on read timeout, ambiguous failure, authentication, validation or cancellation. Return normalized 400/401/413/429/502/503/504 errors. Disable nested retry loops.
- Structured JSON logs carry timestamp, request ID, pseudonymous client, mode, model, backend, policy version, gain, reason, timing breakdown, token counts, status and fallback. Omit prompts, answers, headers, exception bodies and secrets, including validation error echoes. Test redaction following [OWASP logging guidance](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html). No database, Redis, cache, user accounts or analytics API needed in v0.1. A basic local rate limit is included for safety. Distributed quotas wait.

## 6. Benchmark contract

**Before evaluating test outcomes**, record split hashes, model/runtime manifests, candidate policies, validation results and the release rule. Choose the stronger of random and length routing on validation as the simple comparator. Compute its matched-share result using only the learned policy's aggregate call count, without using test answers to rank items. No selection based on test results.

| Study | Protocol | Deliverables |
|---|---|---|
| Offline routing | Replay the frozen policy on paired test outcomes. Show pooled and separate Easy/Challenge accuracy, macro average, coverage, four correctness cells, actual large share, regret to oracle and accuracy difference from always large. | Paired 95% bootstrap intervals from 2,000 resamples of question groups, stratified where possible. Include missing-pair counts and sensitivity bounds. |
| Fair comparison | Compare against expected random accuracy at the realized large share and a length ranking at that share, with identical forced calls. Report frozen policies separately from retrospective rankings at 0/25/50/75/100% where feasible. | Accuracy versus share, threshold versus accuracy and share, simple-baseline differences, seed spread and directional error rates. Report small-wrong/large-right among small calls and the reverse among escalations. |
| Prediction | Inspect three-class confusion matrix, macro F1, log loss, multiclass Brier score and reliability by bin. Show win-vs-rest AUROC and precision-recall curves when both classes occur. | Training curves, class imbalance, truncation, error slices by length and task. Avoid treating the gain score as a calibrated probability. |
| Actual local inference | Warm both models. On 200 fixed paired test items, interleave direct calls, manual gateway and automatic policy in randomized order. Repeat three times, record cold startup separately and include routing time. Test Ollama independently. | End-to-end and backend p50/p95, memory, token counts, answer consistency and total wall time. Report any model swaps or thermal effects. Do not infer electricity or monetary savings. |
| Controlled load | Deterministic stub with 0 and 100 ms delays. Direct, gateway manual and auto at concurrency 1, 4 and 16. Warm 50, measure 1,000 requests per cell, three runs. Use a documented benchmark quota and concurrency profile. Separately exercise default limits. | p50/p95/p99, sample size, RPS, RSS, errors, queue time, encoder time and per-request overhead from spans. Avoid subtracting unrelated percentiles. |
| Recovery | Inject 100 cases per failure class including refused connection, 429, 401, malformed response, slow read and exhausted alternatives. Stop a real local server for a controlled recovery check. | Eligible recoveries / eligible injected failures, attempts, deadline breaches and proof of zero unintended retries. Separate mocks, local live runs and any future cloud results. |

**Cost** — Primary budget is the fraction of large calls. Both local models have zero API fees. A separate analysis uses recorded service time plus routing overhead. If the larger model runs faster on some items, retain those observations. For future paid replay compute (input tokens × input rate + billed output tokens × output rate) / 1,000,000 per attempt with dated prices, summing retries. Unknown charges stay unknown. Never report a percentage saving against a zero bill.

**Proposed decision rule** — Recommend learned auto only if the lower paired 95% confidence bound for accuracy gain over the preselected simple comparator at matched share exceeds zero, the upper bound on accuracy loss versus always large is at most two percentage points, and measured end-to-end mean time improves over always large. Report uncertainty in time as well. The two-point tolerance is a proposed product choice. If evidence is weak, retain an experimental opt-in trained route, make manual selection the recommendation and publish the negative or inconclusive result. If logistic regression wins, deploy it. Do not promise a positive result or generalize beyond the test distribution. Recognize possible benchmark exposure in model pretraining.

Save scripts, lockfile, configuration, seeds, hardware, sample sizes, raw non-sensitive timings, aggregate metrics, plots, split manifest, preprocessing and local checkpoint with checksum. Maintain BENCHMARKS.md and MODEL_CARD.md. A clean checkout must reproduce the smoke run and explain full regeneration. Test artifacts on a held-out fixture for offline/online parity.

## 7. Sequence and effort

The [10-day roadmap](ROADMAP.md) is the authoritative schedule. The deadline is **26 December 2026 at 10 PM IST**. Budget 42 active hours within the original 32–46 hour estimate, plus unattended machine time.

| Due in December 2026 | Hours | Required evidence |
|---|---:|---|
| 17–19 | 13 | Windows pilot decision, audited data, baselines, trained checkpoint and frozen policy |
| 20–21 | 8 | Authenticated gateway, first live demo and held-out report |
| 22–24 | 13 | Second adapter, bounded fallback, security tests, systems benchmarks and container build |
| 25–26 | 8 | Clean install, documentation, fixes and final release decision |

If methodology changes after test access, disclose it and obtain a fresh holdout before claiming confirmation. A failed pilot may require a separate research iteration outside this deadline.

## 8. Release, deployment and adoption

**Mandatory v0.1** — All section 22 P0 items, including a real trained route, neural and non-neural comparisons, checkpoint, held-out report, two live-tested local adapters, automatic and manual API paths, authentication, bounded recovery, validation, logs, tests, reproducible setup and documentation. CI runs lint, unit, integration, tiny training smoke, artifact parity, dependency audit and image build without API secrets. Fixture tests are labeled and cannot count as live evidence. Include a local curl example and OpenAI client smoke test. Keep AGENTS.md and the project documents current.

**Deployment** — Start natively on Windows. Package the gateway as a non-root Linux CPU container with mounted read-only artifacts and host-native inference for GPU acceleration where supported. Verify [Docker host connectivity](https://docs.docker.com/desktop/features/networking/networking-how-tos/) without exposing unauthenticated engines publicly. Provide a private Compose network with CPU inference for portable self-hosting. Verify from a fresh checkout. Publish no keys or raw requests. [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) can host static results for a public repository. [Hugging Face Spaces](https://huggingface.co/docs/hub/spaces-overview) currently requires a paid plan to create compute Spaces even with CPU Basic. [Render free services](https://render.com/docs/free) sleep when idle. No public inference hosting or paid dependency is assumed.

**After P0** — First integrate one study application and compare against its existing fixed model with consent. Capture integration time, successful requests and failure reasons separately from test traffic. Seek five feedback sessions before investing in a dashboard. Prioritize exact opt-in caching with tenant-safe keys, health tracking, a read-only report and a separately validated cloud pair. Revisit broad chat only with suitable preference data. No external outreach or publication without authorization.

**Deferred** — Streaming, semantic cache, custom SDK, frontend, PostgreSQL, Redis, multi-tenant credentials, online learning, GPU scheduling and custom inference engines. Proposed code license is Apache 2.0 subject to dependency and distribution review. Exclude the personal project brief and private planning details from any future public distribution unless explicitly cleared.

**Approval covers** the local Qwen/ARC experiment, the ten-day schedule, the conditional release work, and the proposed 50% call budget and two-point tolerance. It does not authorize purchases, public deployment or publishing. If the objective requires general-purpose chat routing or two independent hosted vendors on day one, the dataset, effort and release criteria need to change before implementation.

## Day 3 implementation record · 20 December

The validation winner is frozen MiniLM plus length logistic regression. The neural comparison used the approved three seeds and retained the fixed-seed weights for both widths. The selected threshold achieved 656 correct with 418 large calls on validation. The held-out comparison uses longest-first at the realized share. See the [Day 3 report](BENCHMARKS.md#day-3--policy-selection--20-december-2026).

## Day 4 implementation record · 22 December

The Day 4 gateway uses a fixed Windows loopback registry for the canonical pair. The verified launcher pins the runtime, model files and context while the adapter checks advertised model identity and template. Gateway smoke used the shared renderer, fixed letter grammar and frozen threshold. The remaining release scope includes Ollama, fallback, configurable production limits, structured logs and formal benchmarks.

## Day 5 implementation record · 22 December

The frozen replay and longest-first each used 1,689 large calls among 3,537 complete pairs. Paired held-out accuracy failed the section 6 release gate. Manual selection is the release recommendation and the learned endpoint remains experimental. The end-to-end timing study remains part of the benchmark contract. See [held-out results](BENCHMARKS.md#day-5--frozen-held-out-evaluation--22-december-2026).

## Day 6 implementation record · 24 December

The second adapter uses local Ollama native chat for explicit manual aliases and opt-in same-model fallback. The definite pre-send cases are connection refusal and connect timeout. Downstream HTTP rejections lack proof of non-execution in the verified runtimes, so the gateway surfaces them without another attempt. The automatic quiz path remains on llama.cpp to preserve grammar.

## Day 7 implementation record · 24 December

The local quota is 30 requests per rolling minute for the supported key, with two admitted chat requests per worker. The original deadline spans admission and generation. Logs are emitted from allowlisted fields. Synthetic trials use an in-process ASGI fixture. The full synthetic auto path uses the actual encoder, and the live runner exercises the pinned loopback runtimes. CI covers Windows and Ubuntu quality checks and audits. Container image verification remains under Day 8.

## Day 8 implementation record · 27 December

The benchmark review confirms the accuracy gate failure and an average 10.51 ms latency increase versus direct constrained always-large. Manual selection is the release recommendation. The Linux gateway image includes locked runtime dependencies. CPU Compose uses the official b13418 CPU release archive with a pinned checksum and an internal inference network. The gateway mounts the frozen serving artifacts read-only. CI builds both images and checks artifact-free liveness.

## Day 9 implementation record · 27 December

The default documented quick start supports manual selection using pinned upstream model files. The experimental path requires internally supplied or locally regenerated frozen artifacts. Source exports omit private planning notes and keep data and weights outside the package. The optional plotting path no longer depends on Pillow. Final release checks and the distribution license review remain pending.

## Day 10 implementation record · 27 December

The Day 10 checklist verified the committed baseline and identified a cold-load read timeout in native Ollama chat. The local candidate extends only that read allowance within the original total request deadline. The release record separates baseline hosted CI from the final local retest. The code license, derived-policy distribution scope and publication remain subject to owner approval. See [local release notes](RELEASE_NOTES.md).

## v0.1.0 publication record · 31 December

The owner approved Apache 2.0 for InferGate source and publication of the source, docs and aggregate benchmark reports. The version tag points to `fb6eaf1`, which passed all four hosted checks. Keep the derived routing checkpoint local and use the documented regeneration sequence. See [release](https://github.com/surajmeruva0786/infer-gate/releases/tag/v0.1.0) and [final CI](https://github.com/surajmeruva0786/infer-gate/actions/runs/52960527692).
