# InferGate roadmap

## v0.2.0 · Local frontend and operations

**Status:** Milestone 1 completed with a local fixture. Milestone 2 is next. Estimates are active engineering hours for one developer and exclude elapsed pilot feedback. The release date is open.

### What remains after v0.1.0

| Area | Released baseline | v0.2.0 decision |
|---|---|---|
| Developer onboarding | Windows and CPU Compose quick starts, curl and OpenAI Python examples | Rehearse the tagged install in one real study app or a small internal fixture if consent is unavailable. Capture setup friction and fix the reproducible issues. |
| Reliability | Per-key quota, admission limits, redacted logs and bounded same-model fallback | Add actionable backend status and a small local aggregate report. Keep the existing deadline, eligibility and retry rules. |
| Routing | On 3,537 held-out items, frozen auto scored 72.75% versus 73.03% for longest-first at identical large-call share and 84.45% for always-large. Auto averaged 10.51 ms slower than direct constrained always-large. | Keep manual selection as the recommendation and frozen auto as opt-in. Research stays outside the release gate. |
| Performance | Live and controlled benchmarks exist. Day 8 native timing lacked process memory and thermal samples. | Repeat comparable baseline and candidate runs, report gateway overhead and capture available host resource signals. Document gaps. |
| Product scope | Two local runtimes on one host. Users currently interact through API clients or examples. | Ship a small browser playground for explicit model selection and local chat. Use pilot feedback to decide what belongs in later dashboard work. |

### Milestones in execution order

| Milestone | Estimate | Work | Exit evidence |
|---|---:|---|---|
| 1. Rehearse one integration | 4–6 h | Start from the v0.1.0 tag. Exercise one study-app request flow with an existing OpenAI-compatible client and explicit model aliases. Record setup time, successful requests and failure reasons. Add a runnable integration example and address reproducible onboarding problems. Use a local fixture until the app owner consents to a live pilot. | Fresh Windows and amd64 CPU Compose quick starts work. The example verifies authenticated requests, model discovery, and understandable handling of an unavailable backend. The handoff distinguishes fixture runs from consented app traffic. |
| 2. Explain backend and request health | 6–9 h | Add process-local backend status with last check time and redacted failure category. Expose a minimal authenticated read-only summary of statuses and request counts, errors, fallback and latency. Document that process restarts reset operational counters. | Tests cover healthy, degraded and unavailable backends, auth, counter updates, restart behavior and redaction. A controlled outage still respects existing fallback limits and preserves pinned manual selection without opt-in. |
| 3. Build the local playground | 6–10 h | Serve a small frontend from the local gateway on the same origin. Show available manual models, a chat composer and transcript, the model that answered, and backend health. Explain auth failures, rate limits, timeouts and unavailability. Keep the bearer token and conversation in browser memory for the session. | A user can open the page, enter a token, choose a model and complete a chat on Windows and CPU Compose. Browser smoke tests cover auth, loading, error recovery and keyboard use. Client storage inspection shows the page leaves no token or transcript in persistent browser storage. |
| 4. Compare performance and qualify the release | 5–8 h | Run v0.1.0 and the candidate on the same host and settings with paired live requests, controlled load and fault injection. Review API compatibility, quotas, privacy, packaging, docs and archive contents. Record usage feedback when available. | All hosted CI jobs pass on the candidate. Windows and CPU Compose API and browser smoke tests pass. Publishable aggregate results include sample sizes, p50/p95, throughput, failures and fallback counts. Investigate repeatable regressions in correctness, retries or latency before signing off. Record the tested commit and known limitations. |

**Optional after milestone 2.** Prototype bounded exact-response caching only if the pilot shows repeated eligible requests. Start disabled and restrict it to explicitly opted-in deterministic manual requests. Bind keys to the authenticated client, effective deployment, request and generation settings. Set a TTL and capacity. Verify client and model isolation, expiry, concurrency and error exclusion. Publish paired hit/miss timing and skip shipping if the benefit is unclear or retention cannot be explained.

**Frontend boundaries.** Start with manual model selection and one chat workspace. The experimental quiz API remains available for reproducible research. Defer persistent chat history, advanced analytics, cloud adapters, streaming, semantic caching, distributed storage and multi-tenant credentials. A new routing experiment needs a separately versioned model pair or broader data, an audited fresh holdout and criteria fixed before scoring. Compare against the same-share simple rule and always-large with paired accuracy and latency. Preserve the v0.1.0 checkpoint and report as reference artifacts.

Keep the existing text API compatible. Budget 21–33 active hours for the core plan. Collect consent before live app use or external feedback. Keep prompts, answers, weights, raw logs and derived checkpoints local. Release packaging includes Apache 2.0 source, documentation and aggregate reports. Publication and external outreach require separate authorization.

### Milestone 1 rehearsal record

- [x] Start from the released v0.1.0 source at `fb6eaf1` in a fresh local checkout.
- [x] Run the authenticated study chat and exercise a selected-model outage on Windows and Linux amd64 CPU Compose.
- [x] Add a runnable [OpenAI client example](examples/study_app.py), tests for history and explicit model selection, and [reproduction instructions](DEVELOPMENT.md#study-app-integration-rehearsal).
- [x] Document what the browser needs for authentication, model discovery, backend status and recovery. [Frontend brief](FRONTEND_BRIEF.md)
- [x] Run the local pytest suite, Ruff lint and format checks, lock check and Git whitespace check.

This rehearsal uses synthetic study questions against the released local gateway. No live pilot traffic was collected. The Windows install used a new virtual environment and cached packages, model weights and runtime archives. The Linux amd64 Compose build reused cached layers. The timings describe this host and exclude fresh downloads.

| Setup step | Observed elapsed time |
|---|---:|
| Local release checkout | 3.2 s |
| Locked Windows dependency install | 15.3 s |
| Cached Windows asset verification | 82.4 s |
| Windows launcher through process and gateway health | 14.3 s |
| CPU Compose build | 10.4 s |
| CPU Compose startup to both models healthy and gateway ready | 122.8 s |

Each platform returned HTTP 401 to an invalid token, listed both manual aliases after authentication and returned four successful chat completions. The small model served two turns including a follow-up with prior history. The large model served an independent request before the outage and another after explicit selection. With the small backend stopped, discovery still listed both aliases, overall readiness stayed HTTP 200, and the pinned small request returned HTTP 503 with no fallback. The initial Windows quick-start smoke reported an upstream generation timeout (HTTP 504) during overlapping verification workloads. The Windows study fixture and the original quick-start smoke both passed when rerun in isolation. These observations cover setup and API behavior. The fixture does not score answer quality or compare platform performance.

Local checks passed with 33 pytest cases. The suite reported one Starlette deprecation warning from existing TestClient usage. Next, expose authenticated per-backend status and aggregate request metrics so the browser can distinguish configured aliases from available backends.

## v0.1.0 · Historical 10-day delivery schedule

**Deadline: Saturday, 26 December 2026, 10 PM IST.** Day 1 is Thursday, 17 December. This schedule assumes ten consecutive calendar days, including weekends and 25 December. Each daily checkpoint is due by 10 PM IST. Start times are flexible.

**Budget:** 42 active hours for one developer, including two hours reserved for fixes on Day 10. Downloads, data collection and benchmark runs take additional machine time. Estimate them from the pilot and start long jobs before ending each session. Follow [PLAN.md](PLAN.md) for exact experimental and API requirements.

**Finish line:** A fresh checkout can run a self-hosted v0.1 release candidate with an authenticated gateway, a reproducible trained router for short English science quizzes, manual chat, two tested local backends and an honest benchmark report. Public launch and external adoption are separate milestones.

## Daily checklist

Tick a day only after verifying its exit check. If blocked, record the blocker and continue independent work. Add one row to the handoff log per session with the commit or artifact path, actual hours, tests run and next action.

### Day 1 · Thu 17 Dec · 5 hours

- **1h** Inspect the Windows PC, GPU driver, memory and storage. Verify available tools. Set up a Python environment, lockfile, ignore rules and an external data directory.
- **2h** Verify ARC and model revisions, licenses and checksums. Load both Qwen files in llama.cpp. Build a resumable collector and test option mapping, scoring and restart behavior.
- **2h** Run the 200-question training pilot, repeat 20 pairs and record timings, memory, parse failures and directional wins. Apply the pilot criteria in PLAN.md section 3.
- [x] **Exit:** [Windows setup](DEVELOPMENT.md) and [pilot results](BENCHMARKS.md) verified. Corrected pilot passed. Training and validation collection started.

### Day 2 · Fri 18 Dec · 4 hours

Start with the [read-only collection check](DEVELOPMENT.md#checking-development-collection). Verify the corrected run only. The repeat rows are excluded from the expected 3,344 training and 867 validation pairs.

- **1.5h** Verify paired outcomes and missing records. Audit split overlap and near-duplicates, save the split manifest and exclude test labels from development.
- **1h** Cache frozen embeddings, measure truncation and encoding time, and test transformation parity.
- **1.5h** Run constant, random, length, TF-IDF and MiniLM linear baselines plus the oracle on development data.
- [x] **Exit verified 19 December:** [Development counts, validation baselines and routing overhead](BENCHMARKS.md#day-2--development-results--19-december-2026) reproduced without test outcomes.

### Day 3 · Sat 19 Dec · 4 hours

**Carryover from Day 2** — [Verify the saved cache](DEVELOPMENT.md#reuse-the-completed-run) before fitting. Use seeds 17, 29 and 43. Compare embeddings alone and with standardized log length. Longest-first is the leading simple comparator. Record the selected comparator and actual threshold decisions in the freeze manifest.

- **2h** Train the three-class MLP across the planned seeds, compare length features, save curves and inspect failures.
- **1h** Choose the model, threshold and simple comparator on validation. Check feasibility of the 50% large-call budget.
- **1h** Export the bundle, verify reload parity and freeze the evaluation manifest. Start held-out generation only after the freeze.
- [x] **Exit verified 20 December:** A fresh process reproduced all 867 decisions. The [model card](MODEL_CARD.md) records the selected logistic policy and limitations. The [freeze digest](DEVELOPMENT.md#day-3-training-and-freeze) is recorded. Held-out collection started.

### Day 4 · Sun 20 Dec · 4 hours

- **1h** Implement FastAPI lifecycle, health, readiness, model registry and strict request validation.
- **2h** Add authentication and the llama.cpp adapter. Connect manual chat and automatic quiz routing to the same feature code used offline.
- **1h** Exercise the API with real requests and tests for unsupported inputs, missing artifacts and ineligible models.
- [x] **Exit verified 22 December:** Authenticated manual and automatic completions returned actual model IDs. Invalid input, missing artifacts and unavailable models passed automated checks.

### Day 5 · Mon 21 Dec · 4 hours

- **2h** Run the frozen held-out evaluation. Calculate matched-share comparisons, paired confidence intervals, accuracy loss, coverage and error slices.
- **1h** Save non-sensitive results, plots and limitations in BENCHMARKS.md. Keep the threshold fixed even if results disappoint.
- **1h** Demonstrate the full request path and compare online decisions with offline replay. Document the flow in ARCHITECTURE.md.
- [x] **Exit verified 22 December:** The held-out report reproduced byte for byte and eight gateway decisions matched offline replay. The learned route missed the accuracy gate. Manual selection is recommended and formal latency measurement remains scheduled.

### Day 6 · Tue 22 Dec · 4 hours

- **1.5h** Import the pinned files into Ollama and implement native request and response handling.
- **1h** Compare 50 training items per model across both runtimes. Record any differences.
- **1.5h** Enforce the overall deadline, classify errors and implement one eligible opt-in fallback. Test refusal, permanent failure and ambiguous timeouts.
- [x] **Exit verified 24 December:** Both adapters passed live manual chat. Stopping llama.cpp returned 503 by default and 200 with the same-model opt-in. The Ollama comparison covered 50 training prompts per model.

### Day 7 · Wed 23 Dec · 4 hours

- **1.5h** Finish size limits, per-key quotas, concurrency controls, redacted JSON logs and safe error handling.
- **1.5h** Test authentication, privacy, model eligibility, retries, cancellation and client compatibility. Add curl and OpenAI Python examples.
- **1h** Configure CI for lint, tests, tiny training smoke, artifact parity and dependency audit. Prepare benchmark commands and trial-run each workload.
- [x] **Implementation verified 24 December:** Local checks and client examples passed without cloud keys. Trial timing, load and fault injection passed. Full live timing launched with full synthetic load and recovery queued behind it. The all-extras advisory gate has an open optional-dependency finding.

### Day 8 · Thu 24 Dec · 5 hours

- **2h** Verify the section 6 benchmark matrix, repeat failed measurements and separate real inference from synthetic load. Record hardware, sample sizes, p50/p95/p99 where applicable, throughput and recovery.
- **1h** Apply the release decision rule, compare end-to-end time with always-large and finish the model card and report.
- **2h** Build the non-root gateway image, mount artifacts read-only, add the CPU Compose path and CI image build. Start a clean build.
- [x] **Exit verified 27 December:** Full benchmark review favors manual selection. Non-root images built and the documented CPU Compose stack passed authenticated requests, grammar, outage and read-only checks.

### Day 9 · Fri 25 Dec · 4 hours

- **2h** Install from a clean checkout. Exercise the Windows host and CPU container paths, model setup, readiness, authenticated calls and failure handling.
- **1h** Fix installation or release blockers and repeat failed checks. Verify that secrets, weights, raw data and private request content are excluded from release artifacts.
- **1h** Finish README, setup, architecture, attribution, security guidance, known limitations and changelog.
- [x] **Exit verified 27 December:** Fresh Windows and CPU Compose rehearsals passed with both manual-only and frozen policy setups. The source archive and image passed private-artifact checks. Final release verification and distribution review remain pending.

### Day 10 · Sat 26 Dec · 4 hours

- **2h reserved** Fix outstanding blockers and rerun affected tests. If unused, repeat the clean-install rehearsal.
- **1h** Run final lint, tests, training smoke, image and API checks. Verify the checkpoint checksum, report links and examples.
- **1h** Review PLAN.md section 8 and PROJECT_CONTEXT.md sections 22 and 24. Record the candidate commit, evidence and limitations in the handoff log. Prepare local release notes.
- [x] **Release completed 31 December, after the 26 December deadline.** All four hosted CI jobs passed on the tagged source commit. The owner approved Apache 2.0 and publication of source, documentation and aggregate benchmarks. See [v0.1.0](https://github.com/surajmeruva0786/infer-gate/releases/tag/v0.1.0).

**Decision recorded 27 December:** Local engineering checks passed. The formal candidate remains on hold pending hosted CI on the final commit, estimated at 10–20 minutes after submission, and owner review of the code license and derived-policy distribution terms. The distribution review timing depends on owner approval. See [local release notes](RELEASE_NOTES.md).

**Update verified 31 December:** All four hosted jobs passed for `eaaa047`. Owner approval of the license, derived-policy distribution scope and publication remains pending. See [final CI run](https://github.com/surajmeruva0786/infer-gate/actions/runs/52091523858).

## If the schedule slips

- **Pilot fails:** Allow one documented formatting or measurement correction. If it still fails, stop full collection and review the model pair with the owner. Continue independent API, adapter, testing and packaging work. Never substitute mock results for the trained router.
- **Collection runs long:** Resume from checkpoints and move Day 4 API work forward. Keep the dependency order of data audit, training, policy freeze and held-out evaluation. Use the two-hour reserve for overruns.
- **Learned routing underperforms:** Keep it opt-in and experimental, recommend manual selection and report the outcome. A negative result can still meet the engineering milestone.
- **Time is short:** Defer dashboard, caching, cloud integration, a dedicated SDK, streaming, public demo and launch. Preserve the tests, paired evaluation and both real adapters.

## Handoff log

| Date | Verified work or blocker | Active hours | Evidence | Next action |
|---|---|---:|---|---|
| 17 Dec | Planning complete, implementation pending | — | [Technical plan](PLAN.md) | Check Windows hardware and start Day 1 |
| 17 Dec | Day 1 passed after one letter-grammar correction. 200 pairs, 20 repeats, 69 disagreements. Four tests and Ruff passed. Development collection running, test generation locked. | ~0.16 h elapsed (21:50–21:59 IST) | [Pilot](BENCHMARKS.md), F:\infergate-data\development.log, 81dcb792*.sqlite | Verify all 4,211 development pairs and audit exclusions on Day 2. Resume with collect.py --dev if interrupted. |
| 17 Dec | Documentation checkpoint at 22:02 IST. Corrected database had 200 training and 668 validation pairs complete, zero recorded missing calls. Collection in progress. Rechecked both pilot reports, manifest hashes, four tests and Ruff. | ~0.03 h elapsed | Implementation `1fa15e1`, [architecture](ARCHITECTURE.md), [model card](MODEL_CARD.md), [changelog](CHANGELOG.md) | Check current counts before resuming. Audit the 35 exact and 4 near exclusions. Keep test outcomes locked. |
| 19 Dec | Day 2 complete late. All 4,211 pairs verified, no missing calls. Audited 39 exclusions. Cached embeddings and repeated linear comparisons. Seven tests and Ruff passed. Best linear ranking trails always-large by 8.19 points. Day 3 overdue. | ~0.08 h elapsed | [Results](BENCHMARKS.md), F:\infergate-data\day2.json and day2-timing.npz | Train three MLP seeds, compare length variants and freeze the validation policy before test generation. Deadline unchanged. |
| 19 Dec | Documentation handoff verified at 23:06 IST. Cache digest matched day2.json. Checked 4,211 × 384 vectors, three timing arrays of 200 samples each and local documentation links. | ~0.02 h elapsed | [Cache check](DEVELOPMENT.md#reuse-the-completed-run) and [model card](MODEL_CARD.md) | Reuse the cache for Day 3. No policy has been frozen. |
| 20 Dec | Day 3 complete. Six neural runs and three linear refits. Selected MiniLM plus length logistic with 656/867 correct and 418 large calls. Fresh-process parity passed. Nine tests and Ruff passed. Held-out generation started after freeze. | ~0.09 h elapsed | [Day 3 results](BENCHMARKS.md#day-3--policy-selection--20-december-2026) and F:\infergate-data\day3 | Integrate the frozen policy on Day 4. Verify held-out completion before Day 5 evaluation. |
| 22 Dec | Day 4 complete. Held-out database integrity passed with 3,537 pairs and no missing calls. Live authenticated manual and automatic calls passed with actual model IDs. Twelve tests and Ruff passed. | ~0.08 h elapsed | [Gateway smoke](BENCHMARKS.md#day-4--held-out-collection-and-live-gateway-smoke--22-december-2026) and [setup](DEVELOPMENT.md#day-4-windows-gateway) | Run Day 5 paired analysis against the frozen comparator. |
| 22 Dec | Day 5 complete. Both policies used 1,689 large calls. Frozen 72.75%, longest-first 73.03%. Paired gain CI spans zero. Accuracy gate failed. Aggregate report reproduced, eight live decisions matched, 14 tests and Ruff passed. | ~0.07 h elapsed | [Held-out results](BENCHMARKS.md#day-5--frozen-held-out-evaluation--22-december-2026) and [accuracy plot](benchmarks/held-out-accuracy.svg) | Day 6 Ollama integration and bounded fallback. |
| 24 Dec | Day 6 complete. Verified 630 imported tensors, four live aliases, 100 paired training prompts and controlled opt-in recovery. Twenty-three tests and Ruff passed. | ~0.17 h elapsed | [Ollama results](BENCHMARKS.md#day-6--ollama-comparison-and-live-fallback--24-december-2026) and `day6-runtime-report.json` | Day 7 quotas, structured logs, CI and benchmark preparation. |
| 24 Dec | Day 7 implementation complete. 28 tests, Ruff, both client examples, 18 synthetic load trial cells, six fault trials and four live timing modes passed. Runtime audit clean. All-extras audit flags Pillow 13.0.0 and skips the CPU Torch wheel. | ~0.12 h elapsed | [Day 7 trials](BENCHMARKS.md#day-7--benchmark-trials--24-december-2026) and `artifacts/day8-live.log` | Check full reports, finish formal measurements and containerize on Day 8. Review optional-dependency audit before release. |
| 27 Dec | Day 8 verified. Full bench review found auto 10.51 ms slower than direct constrained always-large. Controlled load had 54,000 successful requests and refusal recovered 100/100 with a viable alternate. Both images built and the CPU stack passed. The 26 December deadline passed with release verification still pending. | ~0.13 h elapsed | [Full results](BENCHMARKS.md#day-8--full-timing-load-and-recovery), [CPU Compose](DEVELOPMENT.md#day-8-cpu-compose-on-linux-amd64) and `artifacts/day8-compose.log` | Day 9 fresh-checkout rehearsal, then Day 10 release verification. |
| 27 Dec | Day 9 verified. Clean checkout at `e60e829` passed both original install paths. Repeated after adding manual-only boot, pinning renderer line endings and replacing the affected plotting dependency. Both modes passed on Windows and Compose. 29 tests and Ruff passed. Source archive, image and serving stage membership checked. | ~0.15 h elapsed | [Quick start](README.md), [rehearsal notes](DEVELOPMENT.md#day-9-fresh-checkout-and-release-checks) and local logs under `artifacts/day9-fixed/artifacts` | Day 10 final checks, release notes and candidate record. Resolve license and derived-checkpoint distribution before external publication. |
| 27 Dec | Day 10 local verification passed. Baseline `0d89fa19a41b18ec4fd34a15c9496312c2aedab0` passed all four hosted jobs. The local candidate fixes Ollama cold loading and owned-worker shutdown. 31 tests, frozen parity, Windows, live fallback, CPU Compose and archive checks passed. Formal release remains on hold. | ~0.16 h elapsed | [Release notes](RELEASE_NOTES.md), [baseline CI](https://github.com/surajmeruva0786/infer-gate/actions/runs/52090404873), local evidence under `artifacts/day10-candidate/artifacts` | Submit the final candidate to hosted CI after authorization. Resolve code licensing and derived-policy distribution before publication. |
| 31 Dec | Final Day 10 commit `eaaa047` passed the hosted Windows, Ubuntu, container and dependency-audit jobs. | <0.05 h | [Final hosted checks](https://github.com/surajmeruva0786/infer-gate/actions/runs/52091523858) | Confirm the code license and release contents, then obtain publication approval. |
| 31 Dec | Published v0.1.0 from `fb6eaf1` after all four hosted jobs passed. Verified the source archive excludes the private checkpoint, model weights, datasets and logs. | ~0.10 h elapsed | [Release](https://github.com/surajmeruva0786/infer-gate/releases/tag/v0.1.0) and [hosted CI](https://github.com/surajmeruva0786/infer-gate/actions/runs/52960527692) | Use the Windows or CPU Compose quick start. Regenerate the experimental route locally when needed. |
| 31 Dec | Reviewed the published baseline and planned the local frontend, operational features and release gates for v0.2.0. | ~0.05 h elapsed | [Milestones](#milestones-in-execution-order) and [v0.1.0 benchmark evidence](BENCHMARKS.md) | Rehearse one study-app integration and use the observed friction to guide the browser playground. |
| 2 Jan 2027 | Rehearsed the synthetic study flow and controlled small-backend outage against the v0.1.0 tag on Windows and CPU Compose. | Timed setup stages in the rehearsal record | [Rehearsal results](#milestone-1-rehearsal-record), [frontend requirements](FRONTEND_BRIEF.md) and 33 passing tests | Implement authenticated backend and request health. Live study-app traffic awaits owner consent. |
