# Changelog

## Unreleased · v0.2.0

Added a runnable OpenAI-client study fixture for manual discovery, two-turn chat and a selected-backend outage. Documented how to reproduce the rehearsal and translated the observed API behavior into [browser playground requirements](FRONTEND_BRIEF.md).

## v0.1.0 · 31 December 2026

Initial source release under Apache 2.0. Includes the local gateway, Windows and CPU Compose setup, evaluation code, documentation and aggregate benchmark results. Manual model selection is recommended. The experimental policy can be regenerated locally. [Release notes](RELEASE_NOTES.md)

## Unreleased · 17 December 2026

Day 1 implementation in `1fa15e1` established the Windows environment, locked collection and probe dependencies, verified assets, added preliminary split filtering, resumable paired inference and pilot reporting.

The original pilot failed the format threshold. One correction constrained generation to displayed letters. The corrected run passed with 200 complete pairs, 69 disagreements and exact output matches on all 20 repeated pairs for each model. Training and validation collection began. The [benchmark report](BENCHMARKS.md) keeps both runs separate.

Four tests cover choice mapping and parsing, restart behavior, transport failure and constrained requests. Ruff passed. Day 2 starts with [collection verification](DEVELOPMENT.md#checking-development-collection).

## Unreleased · 19 December 2026

Day 2 verified all 4,211 development pairs and audited exclusions. Added frozen embedding caching, training-only length scaling, validation baselines, routing timing and parity checks. Locked scikit-learn in the analysis extra. See [results](BENCHMARKS.md).

Added tests for matched call budgets, tied scores, forced calls, feature scaling, prompt cache keys and long-input bypass. Seven tests passed across both days. The [Windows handoff](DEVELOPMENT.md#reuse-the-completed-run) includes a read-only cache check.

## Unreleased · 20 December 2026

Day 3 added CPU PyTorch training across three seeds, validation threshold selection, JSON policy export and a fresh-process decision check. The frozen policy uses MiniLM plus length logistic regression. Added freeze-gated held-out collection and tests for tied scores, forced calls and gain scoring.

## Unreleased · 22 December 2026

Day 4 added the authenticated FastAPI gateway, llama.cpp adapter, strict text requests, context checks and Windows launcher. Verified manual and automatic requests with the OpenAI Python client and model discovery with curl. The held-out collection check found 3,537 complete pairs. Twelve automated tests passed.

## Unreleased · Day 5 evaluation

Added frozen held-out replay, call-matched longest-first and oracle comparisons, stratified paired intervals, aggregate prediction diagnostics and an accuracy plot. An eight-request live fixture reproduced all offline decisions. The frozen policy finished below longest-first at equal call share and missed the release accuracy tolerance.

## Unreleased · Day 6 Ollama integration

Added native Ollama manual chat for the two imported Qwen models, one opt-in same-model attempt after a pre-send connection failure, and backend identification in completion headers. Verified both runtimes with a 100-prompt paired training comparison and a live llama.cpp outage. Added transport classification tests.

## Unreleased · Day 7 gateway hardening

Added sliding per-key quotas, bounded admission, disconnect handling, redacted JSON logs and client examples. Added Windows and Ubuntu CI checks, CPU training and artifact parity smoke tests, dependency audits, and synthetic and live benchmark runners.

## Unreleased · Day 8 benchmark review and packaging

Reviewed full native latency, synthetic load and recovery logs. Recorded the experimental routing recommendation. Added the non-root gateway and checksummed amd64 CPU backend Dockerfiles, read-only Compose mounts, artifact staging, Compose smoke tests and CI image builds.

## Unreleased · Day 9 installation rehearsal

Added the Windows runtime-only fetch, manual-only launch, clean README, and explicit Compose smoke modes. Pinned the renderer's LF checkout bytes and excluded private planning files from source archives. Serving staging now rejects extra files. Replaced the Matplotlib and Pillow plotting stack with Vega-Lite SVG conversion and added an upstream-version lookup for Torch to CI.

## Unreleased · Day 10 final verification

Extended the Ollama generation read timeout for cold CPU loading under the existing total deadline. The native launcher now stops its Ollama workers when it exits. Added timeout and worker cleanup regressions, corrected the model card's archive link, and completed the Linux Compose quick start. See [local release notes](RELEASE_NOTES.md).
