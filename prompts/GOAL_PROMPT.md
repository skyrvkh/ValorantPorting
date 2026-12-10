# Generic goal prompt (1,000 characters)

Use this as the top-level instruction for the in-game accuracy work. It keeps Tejo + Primordium Vandal as the first
fixture only; the implementation must work for the rest of the pak contents.

```text
Read F:\ValorantPorting\plan.md completely. Treat Tejo + Primordium Vandal only as the first fixture; implement the generic agent/weapon pipeline for all agents, guns, skins, chromas and levels in the pak files. Execute Phase 0 through Phase 6 one phase at a time: restate goal/acceptance, implement only that phase in small buildable commits, run its tests, record measured results, and stop to report if acceptance fails or a design decision is needed. Start with Phase 0 (parameterized calibration harness), then Phase 1 (view-aware attachment/camera-space 1P socket), Phase 2 (FP+GN composition and hand alignment), Phase 3 (selected chroma/level), Phase 4 (3P calibration/fallback), Phase 5 (generic fixture matrix), Phase 6 (regressions). CUE4Parse is read-only: no branch/commit or source changes. Use Blender 5.2 and VALORANT 13.11. Verify numerically and visually across the test matrix. Be exact. Don't claim completion without passing tests; update docs and ask before destructive changes.
```
