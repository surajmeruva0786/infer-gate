# InferGate

Read [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) before planning or changing the project. It contains the original project brief, hardware and budget constraints, and development instructions.

Follow sections 29 and 30 for collaboration and documentation.

Section 32 planning is complete. Read [PLAN.md](PLAN.md) for the approved scope and Windows handoff. The plan supersedes the original brief where they differ. Read [ROADMAP.md](ROADMAP.md) for the 17–26 December 2026 schedule. The release candidate is due 26 December at 10 PM IST.

Check Git status and the handoff log before continuing. Resume at the first unfinished checkpoint. Update the daily checklist and handoff log with verified results, blockers and next steps after each session.

Days 1–3 passed. Start Day 4 with the [verified policy bundle](DEVELOPMENT.md#day-3-training-and-freeze). Integrate the frozen MiniLM plus length logistic policy and preserve the per-question letter grammar from configuration `81dcb792`. Use the frozen longest-first comparator for the held-out analysis. Check the separate held-out database before resuming collection. Keep the frozen threshold fixed. See [architecture](ARCHITECTURE.md), [benchmark evidence](BENCHMARKS.md) and [model status](MODEL_CARD.md).
