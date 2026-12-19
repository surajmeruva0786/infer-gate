# InferGate

Read [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) before planning or changing the project. It contains the original project brief, hardware and budget constraints, and development instructions.

Follow sections 29 and 30 for collaboration and documentation.

Section 32 planning is complete. Read [PLAN.md](PLAN.md) for the approved scope and Windows handoff. The plan supersedes the original brief where they differ. Read [ROADMAP.md](ROADMAP.md) for the 17–26 December 2026 schedule. The release candidate is due 26 December at 10 PM IST.

Check Git status and the handoff log before continuing. Resume at the first unfinished checkpoint. Update the daily checklist and handoff log with verified results, blockers and next steps after each session.

Days 1 and 2 passed. Start Day 3 with [verified development features](DEVELOPMENT.md#day-2-reproduction) and the three-seed neural comparison. Use only the corrected configuration beginning with `81dcb792`. Preserve the per-question letter grammar in automatic serving. Keep test outcomes locked until policy freeze. See [architecture](ARCHITECTURE.md), [benchmark evidence](BENCHMARKS.md) and [model status](MODEL_CARD.md).

Reuse the existing cache after checking its digest and row keys. Derive split membership from item IDs. Validation rows precede training rows. Day 2 saved aggregate metrics and timings only for the linear models. Refit any finalist before exporting it and verify that a fresh process reproduces the selected decisions.
