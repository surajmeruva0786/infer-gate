# InferGate

Read [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) before planning or changing the project. It contains the original project brief, hardware and budget constraints, and development instructions.

Follow sections 29 and 30 for collaboration and documentation.

Read [ROADMAP.md](ROADMAP.md) for the active v0.2.0 milestones. [PLAN.md](PLAN.md) and the historical v0.1.0 roadmap record the approved experiment, Windows handoff and 26 December 2026 deadline for the shipped release.

Check Git status and the handoff log before continuing. Resume at the first unfinished checkpoint. Update the daily checklist and handoff log with verified results, blockers and next steps after each session.

After each day of implementation, run the relevant checks, commit the verified project changes and handoff, and push to the current branch's GitHub remote. Confirm the push and report any checks that failed or remain pending. Keep credentials, model weights, datasets, derived checkpoints and private runtime artifacts out of Git.

v0.1.0 is published at source commit `fb6eaf1`. The Apache 2.0 source release includes docs and aggregate benchmark reports. Keep the derived checkpoint local and use the documented regeneration path. Recommend manual selection and preserve the frozen quiz grammar. See [v0.1.0](https://github.com/surajmeruva0786/infer-gate/releases/tag/v0.1.0) and [regeneration guide](DEVELOPMENT.md#regenerate-the-routing-policy).

Use the [study-app rehearsal record](ROADMAP.md#milestone-1-rehearsal-record) and [frontend brief](FRONTEND_BRIEF.md) when implementing backend and request health. The fixture uses synthetic questions. Obtain owner consent before sending live study-app traffic.
