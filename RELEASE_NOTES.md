# InferGate v0.1.0 candidate

Local release record · 27 December 2026

The tested baseline commit is `0d89fa19a41b18ec4fd34a15c9496312c2aedab0`. The local candidate adds the Day 10 Ollama cold-start and worker-cleanup fixes, regression tests and documentation. The 26 December milestone passed before final verification.

**Readiness** — Local engineering verification passed. The formal release candidate remains on hold for hosted CI on the final commit and owner approval of the code license and derived-policy distribution scope.

## Included

- An authenticated local OpenAI-compatible chat and model-discovery API, including text validation, quotas, request deadlines and redacted JSON logs.
- Explicit Qwen2.5 0.5B and 1.5B selection through llama.cpp or Ollama. Opt-in manual fallback makes one same-model alternate attempt after a pre-send connection failure.
- A private Linux amd64 CPU Compose stack and a native Windows quick start. Manual-only mode uses the pinned upstream models without a frozen policy bundle. [Quick start](README.md)
- An experimental automatic route with a frozen MiniLM classifier, paired evaluation and benchmark reproduction. The required bundle is available locally and can be regenerated. [Model card](MODEL_CARD.md) · [Benchmarks](BENCHMARKS.md)

## Routing recommendation

Use manual selection. On 3,537 held-out ARC questions the experimental route scored 72.75% versus 73.03% for longest-first at the same 1,689 large calls. Direct always-large scored 84.45%. On the Windows timing sample, automatic routing averaged 10.51 ms slower than direct constrained always-large. The paired 95% interval for the latency difference was +5.02 to +15.70 ms. The automatic route remains available for experiments with the frozen per-question letter grammar. [Held-out and latency results](BENCHMARKS.md)

## Final checks

The final live checks caught a cold Ollama read timeout on the large model. Native Ollama chat now has a 25-second read timeout within the gateway's 30-second total deadline. A read timeout stays non-retryable. The native launcher also stops the worker processes owned by its Ollama server at shutdown.

| Gate | Evidence |
|---|---|
| Clean Windows install and quality checks | Locked dependencies, Ruff lint and format, 31 tests including tiny CPU training, serialized-artifact parity, timeout handling and launcher worker cleanup |
| Hosted CI | Windows, Ubuntu, image and dependency-audit jobs passed for the baseline commit. The local fix still needs a hosted run on the eventual candidate commit. [Checks run](https://github.com/surajmeruva0786/infer-gate/actions/runs/52090404873) |
| Frozen artifact | Freeze SHA-256 `f003859acbccddc91422edec2cecf09498c34a3c19c75e9ef6b41ee3989b20ee`. Classifier, both seed-17 neural checkpoints, encoder, tokenizer and held-out report matched their stored digests. A fresh process reproduced all 867 validation decisions. |
| Dependency advisory coverage | Runtime, covered extras and upstream Torch 2.16.0 checks found no known vulnerabilities. PyPI skipped the CPU-specific Torch wheel. |
| Windows API | Authenticated manual and automatic routes, live route parity, curl and OpenAI client examples |
| Ollama live recovery | All four aliases served. The controlled outage returned 503 without opt-in and 200 with same-model Ollama fallback. The repeated runtime comparison covered 50 training prompts per model. |
| Docker and CPU Compose | Rebuilt the final gateway image. Both frozen and manual-only CPU stacks passed authenticated and outage checks. The final frozen stack passed again after the adapter fix, including the non-root and read-only checks. |
| Source archive | Checked local documentation links, excluded files and credential patterns. Weights, datasets, private artifacts and planning notes are outside the archive. |

## Distribution

External publication remains on hold pending owner approval of the project license and the distribution scope for the derived policy. Keep the serving bundle, upstream weights, datasets, private fixtures and request logs outside the source package. Use the pinned model downloads and documented local generation steps. [Development guide](DEVELOPMENT.md)
