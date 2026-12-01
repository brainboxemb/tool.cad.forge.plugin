# Handoff

Approved by user on 2026-12-01: steps 0001–0004; SolidCraft 0.50.0. No new approval is needed for routine work in this batch.

## Active work

- dev exists at the approved documentation baseline; main retains plan/approval/handoff.
- Draft PR [#1](https://github.com/brainboxemb/tool.cad.forge.plugin/pull/1) into dev, branch issue/0001-plugin-bootstrap, head e4d1a9d851142106c662be6ef16c97a872da541f. The first implementation covers the command-only Rust guest, pinned WIT and Cargo.lock, build.yml, modular buildctl, package fingerprint and ZIP, four host cases and initial CI workflow.
- [Linux run 46739755471](https://github.com/brainboxemb/tool.cad.forge.plugin/actions/runs/46739755471) was in progress at last inspection. Checkout, Python setup and cache step succeeded. Controller and real host checks are not yet confirmed. No merge or release.
- The pinned CLI assets are taken from official SolidCraft 0.50.0 release metadata, Linux x86_64 tarball, Windows x64 portable ZIP, macOS universal CLI ZIP, with SHA-256. WIT is vendored with upstream MIT/Apache licenses and checked by Git blob hash. Rust 1.99.1 follows the host tag; wit-bindgen 0.63.0 matches its example; wasm-tools 1.263.0 prebuilt Linux release is checksum pinned.
- The manifest exposes version and box. Cases: version, 60x40x10 box volume 24000, invalid length and rollback after deliberate failed edit. Expected values are not measured results.
- Python build tooling is not the embedded runtime; version entry reports python=false.

## Resume in this order

1. Inspect Linux CI #46739755471, diagnose actual logs, batch fixes rather than cancelling in-progress work for small edits. Verify actual binary paths, version checks, test counts and rollback. Ensure cross-platform checkout uses LF (.gitattributes) before qualification; test stale artifact rejection and action selection. Add detailed timing and archive/log reporting; check that case selection never masks missing required entries.
2. Finish qualification profile: same artifact hash on Linux, Windows and macOS, with actual evidence. Workflow dispatch currently requires the workflow to exist on default branch; use an explicitly scoped qualification path after initial Linux success. No platform is qualified yet.
3. Step 0004 research: RustPython published candidate rustpython-vm 0.5.0 (https://docs.rs/crate/rustpython-vm/0.5.0/source/Cargo.toml). Try minimal compiler feature, no defaults, no wasmbind/host_env. Upstream moving main is 0.6.1 and declares Rust 1.100.0; do not silently use moving main or change toolchain. Isolate spike with separate lock and explicit profile; measure WASM size/imports, host fuel/memory/deadline. Check entropy/time/stdio and stdlib assumptions on bare wasm32-unknown-unknown; do not add WASI/JS imports or raise host limits silently. The interpreter is not implemented or tested yet.
4. Record run IDs, timings, tests and qualification; merge only validated work in accordance with AGENTS.md. Keep the approved boundary at step 0004.

No background agent is assumed. The GitHub CI run is real and independent of this chat.
