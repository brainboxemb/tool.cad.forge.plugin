# Change 0002 — Embedded Forge runtime and native CAD integration

Status: approved by user 2026-12-02; implementation authorized. Scope: steps 0005–0008. SolidCraft remains 0.50.0 / WIT 0.2.0, RustPython 0.5.0. Preserve the qualified minimal command and fixed-source interpreter packages as regression baselines.

## Goal and constraints

Execute a real, pinned Forge model inside a single self-contained WASM plugin, compile it to the same IR as the normal Forge frontend, then produce native CAD geometry/history through the official WIT command interface. Use real Forge modules, not a second implementation of its geometry or parameter semantics. No external runtime, network, OS filesystem, subprocess, WASI, native launcher or unapproved host changes. Build-time CPython is allowed for dependency inspection and independent reference generation. This batch is controlled, trusted, bundled model fixtures only; arbitrary source input and production security are not approved.

Initial candidate pin: brainboxemb/lib.py.cad.forge.DEV@9dfb710c2251570782ffa4e395df41f726a9ceab, step0030. At this revision step0033 is a candidate and its README cites accepted S30. Step0030 pyproject requires Python >=3.12 and declares no third-party runtime packages. Its runtime.yml pins SolidCraft 0.50.0. Verify the step's acceptance record and exact tree before importing, keep a manifest of source blobs, checksums and licensing. If unavailable, report rather than silently choose another snapshot. No automatic follow of dev HEAD.

## 0005 — Embedded standard-library and import qualification

Inventory import graph of the selected Forge frontend, IR, model loader and backend. Separate pure-Python modules from builtin/native dependencies and OS-only CLI/transport/logging modules. Freeze only the closure required by the approved cases rather than assume that the full CPython stdlib fits. Pin library source and licenses to matching interpreter release. Test representative imports (e.g. ast/compile, dataclasses, enum, typing, collections, math, json, contextlib, contextvars, pathlib/logging as actually required), class decorators, type annotations, AST transformation and serialization. Test known unsupported file/process/network/entropy operations fail without hidden host access. Record component bytes, host check, case durations, memory/fuel limits and actual usage only if measurable. Measure symbol stripping/size alternatives if needed without losing diagnostic capability.

Acceptance: fixed fixtures pass in real Linux host under ordinary limits; explicit import/feature matrix and reproducible lock; identify unsupported requirements with evidence. 16 MiB command-component ceiling is a hard budget (qualified probe already ~9.73 MiB). No claiming full stdlib compatibility. Retain the successful fixed-source baseline. If closure cannot fit or an essential operation requires a different host capability, stop at architectural decision.

## 0006 — Python-to-WIT bridge

Expose a minimal RustPython native module to controlled Python (proposed private module `_forge_host`, not a public Forge modeling API). Its call accepts a native command name and JSON arguments and returns a structured native reply or typed exception. Use the existing WIT commands interface and explicit manifest allowlist; no broad dispatcher bypass. Keep host-issued IDs, argument validation, failure details and transaction semantics. Test Python invoking native solid.box(60,40,10), structured response read back, volume 24000 mm³, one body, invalid/disallowed commands and an exception after an edit with verified rollback. Include logging and cancellation/resource-bound diagnostics where exposed by existing WIT. Read-only and edit entries must be declared correctly.

Acceptance: real native geometry from Python (not Rust-only proxy fixture), no skipped required tests, denied command does not mutate document, post-edit failure rolls back. No CAD kernel or Forge API duplication. No arbitrary scripts.

## 0007 — Pin Forge and compare real IR

Embed the selected Forge Python package and controlled model fixtures via the import mechanism proved in step 0005. Preserve source/step/commit identity in runtime metadata. Generate independent expected IR via the unchanged pinned Forge under CPython outside the plugin; compare normalized semantic IR, parameter names/units/expressions and diagnostics, ignoring only explicitly documented nondeterministic metadata. Avoid circular expected generation. Start with Box, sketch/extrude plate with hole, and parameterized box. Match existing model-loader AST preprocessing: plain exec is not equivalent to automatic parameter binding.

Known source constraints: `model_parser.parse_model(path)` reads bytes via Path; `model_loader.load_source(path)` preprocesses AST, binds declarations and execs; `Forge.load_model(path)` collects roots and diagnostics. Do not replace these with a hand-written interpreter or monkeypatch broad OS modules. First inspect whether the existing interfaces can be called from memory; if a narrow source-text/loader seam or transport-neutral import is needed in Forge itself, document a separate upstream change with tests and obtain explicit approval before editing that repository. Do not silently patch vendored modeling behavior. Likewise, `uuid4` in the backend may require an explicit non-security execution-ID seam, not fake cryptographic randomness.

Acceptance: real Forge modules execute with fixed models in WASM; actual canonical IR equivalence and typed errors against independently generated CPython references. If required upstream change is not approved, mark blocked and retain verified prefix.

## 0008 — Native Forge backend through plugin

Use existing Forge translators, typed commands and backend identity resolution. Study `SolidCraftBackend`, `SolidCraftSession` and `Connector`: current default native connector launches CLI MCP via subprocess, tempfile, threads and JSON-RPC. Use an in-process plugin adapter at a narrow, documented boundary (session or connector, choose based on actual contract); map only needed native operations/replies from real WIT, not simulated CAD or fake success. No subprocess, no duplicated lowering, no guessing backend body names. Explicitly document any unsupported native operations or needed upstream changes and approval boundary.

Test original pinned examples: primitive box; sketch/extrude plate with hole; parameterized box with native editable values; component_context (Bracket contains box and cylinder, separate box at root). Compare independent normal Forge native execution vs plugin for IR, actual command sequence, native bodies, volume, bounding box, component/occurrence structure and supported parameter/history fields. Use existing fixture expected values and actual native response/measurement. Test failure and rollback; isolate design edits from user documents. Final qualification runs exact same WASM hash on Linux, Windows and macOS. No GUI/editor, release or arbitrary model source in this batch.

## CI and build controls

Keep root build.yml as single build orchestration source. Add scoped case sets/profiles for imports, bridge, Forge IR and native verification, using one Linux job and reusing build products within that job. Run controller unit tests first; generate independent expected results once per pinned snapshot; only run selected cases plus regression gates required by changed shared code. Full matrix once per meaningful qualification boundary, not per fixture. Use existing official host CLI, no Docker or host build. Share verified artifacts with source fingerprint and SHA-256. Improve cache based on measured 101 s cold vs 26.61 s warm compiler time and ~36 s cache upload: separate stable tool/download caches, avoid duplicated registry/target saves, prefer exact dependency keys plus safe fallback and bounded save policy. Keep exact case counts, failure journals, version pins, resource and timing reports. Retain basic command plugin gate. Recheck direct CLI discovery/run as supported. Do not reduce required verification or silently skip a platform for speed.

## Risks, approval and out of scope

- VM has no OS entropy; compile-time aHash keys and fixed Python hash seed are only proven for controlled fixtures. No arbitrary source without a separate security decision. Do not fake random data or remove host sandbox limits.
- Full standard library may exceed component size or depend on unsupported OS capabilities; incremental closure, diagnostics and measured blockers first.
- Forge loader and backend were designed for filesystem and CLI; use narrow shared interfaces, no forked CAD semantics. Any actual upstream Forge API/code change requires its own approved change document, and any change of host/interpreter version or host capability requires approval.
- Approval covers four steps, routine fixes and described CI; proceed autonomously inside that boundary. Stop for genuine blocker or architectural change, preserve verified work. Step 0009/0010, public release and user-source execution are not included.
