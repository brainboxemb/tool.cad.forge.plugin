# Handoff

Approved by user on 2026-12-01: steps 0001–0004; SolidCraft 0.50.0. No new approval is needed for routine work in this batch.

## Verified baseline

- Draft [PR #1](https://github.com/brainboxemb/tool.cad.forge.plugin/pull/1) into dev, issue/0001-plugin-bootstrap at b8be8bc8583b56def7e8ce90e667af245f56d14d. Baseline command plugin, controller, build.yml and real host tests implemented. No merge or release yet.
- [Linux cold run 46739755471](https://github.com/brainboxemb/tool.cad.forge.plugin/actions/runs/46739755471) passed: 3 controller unit tests; plugin check OK; native cases version, box, invalid and rollback all passed (0 failures/skips). The box is verified at 24000 mm³, one body; the failed edit leaves zero bodies. Case durations 53, 99, 58, 66 ms. Cold end-to-end about 50 s: Rust install 9.4 s, Cargo 16 s, SolidCraft download/extract about 6 s, actual native tests about 0.3 s.
- [Qualification run 46740309018](https://github.com/brainboxemb/tool.cad.forge.plugin/actions/runs/46740309018): Linux and Windows jobs completed successfully. 6 controller tests on Linux, 4 real host tests on each, 0 skipped. Package SHA-256 identical: 839d5a363593f5ea85856b9dcfa861e42efcdbfb62e50c2bfe638255b13de2de. macOS was queued at last inspection. The qualification run built WASM once, then reused it on Windows without rebuilding. No macOS claim yet.
- The second Linux run had another cache miss despite same key; ~12.3 s Cargo, ~24 s cache upload, ~58 s job overall. Caching entire Rust toolchain may be counterproductive: evaluate archive-only / Cargo registry+target cache separately, avoid cold PR merge-ref cache churn and benchmark before claiming improvement. Keep one Linux job for ordinary work. Host itself is extremely fast; no Docker or host compilation needed.
- The pinned CLI assets are from official 0.50.0 release metadata with SHA-256; WIT blob is vendored with upstream MIT/Apache licenses. Rust 1.99.1, wit-bindgen 0.63.0, wasm-tools 1.263.0.
- The manifest exposes version and box. Embedded runtime not part of baseline.

## Step 0004 active

- Draft [PR #2](https://github.com/brainboxemb/tool.cad.forge.plugin/pull/2), issue/0004-python-probe at a905e64666120a0cbb4b7a6644107f4cb557d4e4, stacked on #1. Separate crate, fixed Python source (arithmetic/functions/lists/dicts/caught and uncaught exceptions), command-only manifest and explicit python-probe build profile.
- [Run 46741267182](https://github.com/brainboxemb/tool.cad.forge.plugin/actions/runs/46741267182): exact upstream getrandom fix compiled a 3,698,197-byte component, passed plugin check and contained only the official types import; both execution cases trapped in startup. Measured compile 110.804 s, download/extract host 4.532 s, test cases 192/57 ms. No Python execution yet.
- [Diagnostic run 46742188972](https://github.com/brainboxemb/tool.cad.forge.plugin/actions/runs/46742188972): built 4,268,636 bytes with function names; both cases trapped. Backtrace explicitly shows aHash get_fixed_seeds -> TypeZoo -> Context genesis. Dependency graph confirms ahash 0.8.15 default runtime-rng, and the source requires getrandom entropy. Original lock SHA-256 6fc69c113854906587aa9363ab1ea21acfb1491a35e7316ab40b787b393faadd; artifact downloaded and inspected. New commit prepares checksum-pinned aHash 0.8.15 with only default feature switched to upstream compile-time-rng; tests verify the manifest change and resolved feature selection. No fake runtime entropy or increased host ceilings. This is a fixed-source experiment, not suitable for arbitrary code without security review. Compile-time randomness may vary artifact bytes across builds. Retry triggered; outcome not yet known.
- Added separate probe Cargo cache with save even on failure; first cache saved during diagnostic run. Need measure actual restore/compile time before claiming improvement.
- Candidate rustpython-vm 0.5.0 (published exact version, MSRV 1.93), compiler feature only, no default features or host/JS/WASI access. Explicit getrandom unsupported backend (returns error), fixed hash seed for controlled source only. No arbitrary user code and no security claim. First run resolves a separate exploratory lockfile and retains it in build/python-probe; review and commit lock for reproducible follow-up. No interpreter success asserted.
- Host limits: command component <=16 MiB, default memory <=128 MiB and fuel <=100 billion, stack <=1 MiB. No bypass or silent host limits change. Time/entropy/stack/import behavior remains uncertain. Moving RustPython main 0.6.1 requires Rust 1.100.0; do not silently change toolchain. Full stdlib and Forge integration out of scope.

## Resume in this order

1. Inspect macOS qualification and complete run #46740309018. Compare actual hash and case counts. If passed, squash #1 into dev (ready then merge); if failed, batch relevant fixes. Ensure docs-only commits on main stay separate. Do not mark qualified until all hosts pass.
2. Inspect the latest PR #2 run after the aHash feature experiment. Confirm feature graph, host checks, exact startup outcome, and commit reviewed resolved lock; investigate any next trap with named backtrace. Keep dependency patches experimental and do not claim arbitrary code safety. Keep the baseline independent and continue the approved spike only as justified by evidence. Rebase or reconcile stacked PR #2 with dev after #1 merges. No production runtime release.
3. Improve cache strategy based on measurements; record exact qualification evidence and time breakdown. No new per-step approval until step 0004 ends or a material architectural change is needed.

No background agent is assumed. The GitHub CI runs are independent of this chat.
