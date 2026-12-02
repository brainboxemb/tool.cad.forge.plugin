# Change 0001 — Plugin bootstrap and embedded Python probe

Status: approved by user on 2026-12-01; core feasibility qualification passed on 2026-12-02 and both PRs merged into dev. Scope: steps 0001–0004.

## 0001 — Build controller and minimal plugin
Implement a minimal Rust command component with one read-only entry (version/runtime metadata). Pin Rust, wasm-tools, wit-bindgen, WIT and CLI release. Use Cargo.lock, no WASI. Add a standalone modular Python build controller and root build.yml with validated versioned schema. It supports explicit actions/profiles, dry-run, dependency expansion, fail-fast, structured timing and artifact hashes. Build locally and on the same CI entrypoint.

Proposed interface:
```sh
python -m buildctl --config build.yml --profile fast
python -m buildctl --config build.yml --action host-test
python -m buildctl --config build.yml --profile qualify --dry-run
```

Illustrative configuration (final schema may be refined within this scope):
```yaml
schema: 1
toolchain:
  solidcraft: "0.50.0"
  target: wasm32-unknown-unknown
  # rust, wasm-tools and exact WIT/CLI hashes must be filled with verified pins
actions:
  validate: {needs: []}
  build: {needs: [validate]}
  componentize: {needs: [build]}
  package: {needs: [componentize]}
  host-check: {needs: [package]}
  host-test: {needs: [host-check]}
profiles:
  fast: {actions: [host-test], cases: smoke}
  full: {actions: [host-test], cases: all}
  qualify: {actions: [host-test], cases: all, platforms: [linux, windows, macos]}
```

Controller must select cases explicitly, stage only selected cases for the host, ensure required cases cannot pass by skipping, and permit verified artifact reuse without recompiling. A dry-run does not download tools. CI may schedule OS jobs, but does not duplicate action logic. Configuration rejects missing pins in executable profiles.

Acceptance: controller unit tests (action resolution/dedup, cycle/unknown handling, profile selection, failure and stale-artifact handling); valid package builds; real pinned CLI plugin check succeeds; version entry returns expected metadata. Record exact commands and duration.

## 0002 — Commands and real host tests
Add native box edit entry and read-only version/diagnostic entry; names are proposed forge-dev.version and forge-dev.box. Use the exact host command allowlist and native typed host errors; no external process. Test positive reply, body count 1, volume 24000 mm³ for a 60×40×10 mm box, invalid input and a deliberately failed edit after a successful command (transaction rollback verified, not just error). Exercise plugin test and, where supported, explicit plugin.run/tools discovery. No Python implementation in this step.

Acceptance: real headless tests execute with nonzero required cases and no unexpected skips; negative paths and rollback demonstrably work. No GUI dependency.

## 0003 — CI qualification
One Ubuntu job for normal PR gate (docs-only changes can avoid CAD builds without hiding a required status). Workflow dispatch selects profile; no overlapping push/PR builds of same commit. Cache verified CLI/tool downloads and Cargo inputs/target using OS/toolchain/lockfile keys. Use official prebuilt host CLI; don't build SolidCraft itself. One job builds component and archives it; optional full matrix downloads that exact artifact and verifies the hash before testing with matching native CLI on Linux, Windows and macOS. No recompile per OS or per case. Test package staged with test fixtures; release ZIP excludes tests if required by host format.

Acceptance: ordinary Linux gate and explicit cross-platform qualification of the same component, with per-stage and queue timings, artifact hash, cache outcome, test results retained even on failure. If runner/asset unavailable, report platform unqualified, not passed. Establish cold/warm timing baseline; optimize biggest measured bottleneck. Release not in scope.

## 0004 — Embedded Python probe
Try RustPython with minimal feature set inside same WASM target. Isolate spike from minimal plugin so failure does not invalidate working baseline. Expose read-only Python probe entry that runs fixed arithmetic, function, list/dict, exception examples. Return structured output and errors; no arbitrary user-source execution yet. Check imports (no WASI), module size, initialization, wall time and success under ordinary host fuel/memory/deadline limits. Test import of a small embedded pure-Python module if feasible. No Forge integration or full stdlib claim yet.

Acceptance: real SolidCraft plugin check and test on Linux, then explicit matrix qualification if feasible. Record dependency versions, licenses, exact feature set, measured size and host limits, and failure evidence. If infeasible, keep minimal plugin green and present alternatives with data; do not silently switch to a native runtime. A partial or failed probe is a documented outcome, not a successful Python implementation.

## Out of scope
Full Forge import, bridge, GUI/editor, external launcher, runtime network, release, broad host changes. No modifications to Forge DEV in this batch.

## Approval boundary
One explicit approval authorizes these four steps, routine fixes and the defined CI runs. No new approval for each ordinary test or commit. Stop for architectural changes or genuine blockers; update main plan/handoff with evidence.

## Qualification record — 2026-12-02

- PR #1 squash merge e05e97e8a8eea7cae7b3b601a33a0bca775ab43f. Run [46740309018](https://github.com/brainboxemb/tool.cad.forge.plugin/actions/runs/46740309018), including targeted retry of cancelled macOS job, passed 4/4 cases on each of Linux, Windows and macOS. Identical ZIP SHA-256 839d5a363593f5ea85856b9dcfa861e42efcdbfb62e50c2bfe638255b13de2de.
- PR #2 squash merge 1640db66faa69cb79d975f2edccc8c68eb69ff44. Run [46828163493](https://github.com/brainboxemb/tool.cad.forge.plugin/actions/runs/46828163493), Linux 8 controller tests and 3/3 native cases; Windows and macOS each 3/3 native cases; 0 skipped or failed. Fixed arithmetic, functions, collections, caught/uncaught exceptions and standard import of frozen module, returning actual result "2400".
- Exact component 10,201,464 bytes (9.73 MiB) across all three hosts; SHA-256 71eefdcd95a489451623a649e7b5c85b9b706aad955468c4370d3b2b85c9fc85. Under the 16 MiB command-component ceiling. All tests passed with requested 128 MiB memory, 100 billion fuel, 1 MiB stack, 5 s deadline; actual peak memory and fuel per successful case were not measured.
- Successful frozen-import timings: Linux 98 ms, macOS 166 ms, Windows 151 ms. Cold compile 100.958 s (earlier successful probe); subsequent warm compile 26.61 s, dependency-cache restore about 6.7 s, Linux job 104 s overall (cache uploads ~36 s). Still optimize cache overhead, avoid unnecessary saves. No duplicated native host compilation.
- The lockfile from the successful run is committed; source registry and exact getrandom revision checked, and subsequent locked build passed. aHash compile-time RNG patch and deterministic Python hash seed are experimental and unsuitable as a production security claim. No arbitrary Python source, full stdlib, Forge integration or user-facing release. Direct plugin discovery/install/run integration, detailed queue/memory/fuel telemetry and docs-only CI bypass remain follow-up improvements; the native plugin.test gates are proven.
