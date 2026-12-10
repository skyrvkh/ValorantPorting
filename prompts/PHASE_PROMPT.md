# Reusable phase prompt

Use this to run a single phase from `plan.md` without skipping ahead. Replace `<PHASE>` with e.g. `Phase 1`.

```text
Read F:\ValorantPorting\plan.md and the generic goal in prompts/GOAL_PROMPT.md. Execute only <PHASE> from start to end: restate its goal and acceptance criteria, inspect the relevant code/assets, implement it in small buildable commits, run the phase tests, and record measured results. Tejo + Primordium Vandal is only the first fixture; apply the solution generically to agents, guns, skins, chromas, levels and views. Do not start the next phase. CUE4Parse is read-only. If a phase acceptance check fails, stop and report the exact failure and options instead of claiming success. Update relevant docs and ask before destructive changes.
```

## Rules

- One phase per run.
- Every commit should build.
- Tejo/Primordium is a test case, not a hardcoded special case.
- Numeric checks plus visual reference checks.
- No CUE4Parse source changes.
- Stop at the phase boundary and report.
