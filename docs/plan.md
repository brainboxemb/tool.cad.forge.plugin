# Development plan

Status: batch 01 qualified and merged into dev on 2026-12-02; batch 02 approved 2026-12-02; implementation started.

| Step | Scope | Status |
| --- | --- | --- |
| 0000 | Repository, requirements, architecture and agent process | Complete |
| 0001 | Build controller + minimal WASM command plugin | Qualified; PR #1 merged |
| 0002 | Command interface + real CLI tests, negative paths | Qualified; PR #1 merged |
| 0003 | Cross-platform qualification and CI timing | Linux/Windows/macOS passed, same artifact; PR #1 merged |
| 0004 | Embedded RustPython feasibility probe | Linux/Windows/macOS passed, including frozen import; PR #2 merged |
| 0005 | Embedded stdlib/imports and Forge dependency inventory | Approved in change 0002 |
| 0006 | Python-to-WIT command bridge | Approved in change 0002 |
| 0007 | Forge DEV pinned integration and IR equivalence | Approved in change 0002 |
| 0008 | Native model and component verification | Approved in change 0002 |
| 0009 | Runtime limits, packaging and release qualification | Planned |
| 0010 | GUI workbench and safe rebuild workflow | Planned |

- [Change 0001](changes/0001-plugin-bootstrap-and-python-probe.md): approved on 2026-12-01; experimental feasibility gates passed. No release.
- [Change 0002](changes/0002-forge-runtime-and-native-integration.md): approved by user on 2026-12-02; approval authorizes steps 0005–0008, routine fixes and the described CI gates. No silent upstream Forge modifications, runtime security changes or dependency upgrades.
- Main is the source of truth for plan/approval/handoff; qualified code is currently on dev. Any promotion to main is a merge commit after a successful gate.
