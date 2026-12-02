# Change 0003 — Portable embedded standard-library subset and backend boundary

Status: PROPOSED — not approved or implemented. This is the decision boundary after the approved 0005–0008 experiment. No change to SolidCraft, the runtime's capabilities, Forge DEV or RustPython source is authorized by this document.

## Evidence

- SolidCraft 0.50.0, WIT 0.2.0, RustPython 0.5.0, bare wasm32-unknown-unknown remain pinned.
- Run 46839086512: component 14,231,874 bytes (13.57 MiB); 2,545,342 bytes below the 16 MiB ceiling. Host check passes; 14/25 cases passed, 11 failed, none skipped. Math, contextvars, AST, enum, typing, JSON/Latin-1, all Python-to-WIT bridge/rollback and sandbox cases pass.
- Six unchanged Forge step0030 model references exactly match the pinned expectations in independent CPython. Six actual guest IR cases fail during imports, before model execution.
- RustPython's pinned Lib/os.py needs posix/nt; contextlib imports it eagerly. Lib/io.py imports FileIO, which the VM only exposes with host_env. That feature cannot compile for the current bare target. These failures persist even with the native stdlib crate.
- No package-sidecar resource access is available through the reviewed WIT interface. No additional host grant, dependency version upgrade, fake entropy, arbitrary source, or upstream edit has been made.

## Proposed approach

Keep the single self-contained plugin and the qualified native WIT bridge. Investigate and implement a small, auditable **portable stdlib subset** for the embedded interpreter, not a parallel Python or Forge implementation. Prefer upstream-supported facilities. If unavoidable, maintain exact source-pin patches outside the vendored original: defer OS-only imports, use actual in-memory I/O and pure path operations, and raise a documented unsupported error for filesystem/process/network operations. No module pretending to be posix/nt, no fake FileIO, no synthetic entropy or permissive sandbox. If this requires a broad fork or a different interpreter/host capability, stop and compare alternatives before committing to it.

Test incrementally: contextlib context managers and exception behavior; dataclasses constructor/equality/replace and annotations; pure paths and explicit denied filesystem calls; logging to an in-memory or WIT sink, not the OS; six original Forge models and exact canonical IR compared independently; typed diagnostic errors. Keep the existing 25 cases and negative sandbox gates. Track patch provenance/license, imports, component bytes, fuel/memory observations if available, and case timings. No claim of full CPython compatibility.

A second, separate upstream Forge DEV change may be required: expose a source-bytes/model-loader entry without OS path resolution, isolate optional filesystem logging and CLI transport imports, inject a transport-neutral native command session and a caller-supplied non-security execution ID. Keep the existing public file/CLI API and lowering behavior. The native session should map existing typed command dictionaries to WIT commands.run and consume actual native results; preserve actual feature/body/component identities and transactions. Do not simulate MCP handshakes or fake UUIDs. The upstream change must have its own explicit approval and tests in the Forge repo; no vendored Forge patch under this proposal.

## Acceptance and approval

Approval of this proposal authorizes only the controlled no-host stdlib compatibility investigation/patches and test qualification in the plugin repo. Stop before a broad fork, new host capabilities, interpreter/version changes or upstream Forge edits. Step 0008 can only be qualified once real unchanged/shared Forge lowering executes through WIT and native geometry and history match the independent reference, on the same WASM hash across Linux, Windows and macOS. No user-script execution, GUI, release or change to the 16 MiB ceiling.
