# Change 0003 — Portable embedded standard-library subset and backend boundary

Status: APPROVED 2026-12-02 — user approved local experiments and requested prompt upstream adoption of proven generic Forge changes. Keep upstream Forge and RustPython repositories unchanged during the experiments; coordinate a separate reviewed Forge DEV change once the local memory-based design works. No SolidCraft or host capability change.

## Evidence

- SolidCraft 0.50.0, WIT 0.2.0, RustPython 0.5.0, bare wasm32-unknown-unknown remain pinned.
- Run 46839086512: component 14,231,874 bytes (13.57 MiB); 2,545,342 bytes below the 16 MiB ceiling. Host check passes; 14/25 cases passed, 11 failed, none skipped. Math, contextvars, AST, enum, typing, JSON/Latin-1, all Python-to-WIT bridge/rollback and sandbox cases pass.
- Six unchanged Forge step0030 model references exactly match the pinned expectations in independent CPython. Six actual guest IR cases fail during imports, before model execution.
- RustPython's pinned Lib/os.py needs posix/nt; contextlib imports it eagerly. Lib/io.py imports FileIO, which the VM only exposes with host_env. That feature cannot compile for the current bare target. These failures persist even with the native stdlib crate.
- No package-sidecar resource access is available through the reviewed WIT interface. No additional host grant, dependency version upgrade, fake entropy, arbitrary source, or upstream edit has been made.

## Proposed approach

Keep the single self-contained plugin and the qualified native WIT bridge. Investigate and implement a small, auditable **portable stdlib subset** for the embedded interpreter, not a parallel Python or Forge implementation. Prefer upstream-supported facilities. If unavoidable, maintain exact source-pin patches outside the vendored original: defer OS-only imports, use actual in-memory I/O and pure path operations, and raise a documented unsupported error for filesystem/process/network operations. No module pretending to be posix/nt, no fake FileIO, no synthetic entropy or permissive sandbox. If this requires a broad fork or a different interpreter/host capability, stop and compare alternatives before committing to it.

Test incrementally: contextlib context managers and exception behavior; dataclasses constructor/equality/replace and annotations; pure paths and explicit denied filesystem calls; logging to an in-memory or WIT sink, not the OS; six original Forge models and exact canonical IR compared independently; typed diagnostic errors. Keep the existing 25 cases and negative sandbox gates. Track patch provenance/license, imports, component bytes, fuel/memory observations if available, and case timings. No claim of full CPython compatibility.

A second, separate upstream Forge DEV change may be required: expose a source-bytes/model-loader entry without OS path resolution, isolate optional filesystem logging and CLI transport imports, inject a transport-neutral native command session and a caller-supplied non-security execution ID. Keep the existing public file/CLI API and lowering behavior. The native session should map existing typed command dictionaries to WIT commands.run and consume actual native results; preserve actual feature/body/component identities and transactions. Do not simulate MCP handshakes or fake UUIDs. The upstream change must have its own explicit approval and tests in the Forge repo; local source-pinned Forge portability patches are allowed for proof only, with unchanged CPython references. Transfer verified generic changes promptly to the active Forge DEV track via its change process; then replace local patches with the qualified upstream pin.

## Acceptance and approval

Approval of this proposal authorizes the controlled no-host stdlib and local Forge portability investigation/patches and test qualification in the plugin repo. Stop before a broad fork, new host capabilities, interpreter/version changes or upstream Forge edits. Step 0008 can only be qualified once real unchanged/shared Forge lowering executes through WIT and native geometry and history match the independent reference, on the same WASM hash across Linux, Windows and macOS. No user-script execution, GUI, release or change to the 16 MiB ceiling.

## Persistence contract

SolidCraft owns document Save/Load. Its `storage@0.1` capability persists plugin-owned source bytes (non-cache blobs) and versioned metadata with the native document, including when the plugin is missing. Forge compilation and IR should operate on in-memory sources; standalone file access and document storage are adapters. No automatic execution on document open. A native storage round-trip/rollback probe is needed before claiming persistence works; the existing manifest does not request storage. Keep that as a separate scoped probe.

## Verified memory compiler proof

Run 46840963806: 14,234,660 bytes; 24/26 guest tests passed, zero skipped; exact canonical IR equality for all six pinned S30 fixtures. File and memory CPython paths both match original independent references. Only standalone logging and pathlib imports fail. Upstream Forge DEV issue #174 records the maintainer's prompt-adoption requirement; isolated S36 integration commit 2224be8 is prepared, not yet qualified or merged. No host capabilities or persistence implementation changed. Next work: typed memory diagnostics and native backend adapter; determine the appropriate bounded contract for OS-oriented standalone stdlib modules without weakening acceptance.
