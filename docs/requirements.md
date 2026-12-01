# Requirements

- R1: one installable plugin ZIP for supported desktop hosts; no separate Python, Forge, Conda or launcher.
- R2: Python and Forge run inside the SolidCraft WASM sandbox, offline. This is a feasibility target, not a proven capability.
- R3: command-first interface shared by desktop, headless CLI and MCP where supported; no duplicated CAD implementation.
- R4: produce native SolidCraft geometry and eventually history/parameters/components, using Forge DEV as a pinned external dependency.
- R5: independently reproducible local and CI build controlled by build.yml; named actions and profiles, fail-fast, inspectable diagnostics, no duplicated setup/builds.
- R6: verify the same WASM bytes on Linux, Windows and macOS before claiming qualification. No system Python at plugin runtime; build-time tools are separate.
- R7: explicit permission and resource bounds; failures must not leave partial CAD edits; never auto-run untrusted model code.
- R8: incremental change-driven development in approved batches; preserve Forge DEV independence, no upstream edits without approval.
- R9: pin toolchain, SolidCraft release/WIT, interpreter and Forge commit; record versions, hashes, licenses and timing.
- R10: if embedded Python is infeasible, document measured blockers and alternatives; no silent fallback to a native launcher.
