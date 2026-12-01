# Development plan

Status: repository bootstrap / batch 01 approved 2026-12-01.

| Step | Scope | Status |
| --- | --- | --- |
| 0000 | Repository, requirements, architecture and agent process | Documentation recorded |
| 0001 | Build controller + minimal WASM command plugin | Linux verified; final PR #1 gate pending |
| 0002 | Command interface + real CLI tests, negative paths | Linux and Windows native cases passed; PR #1 pending |
| 0003 | Cross-platform qualification and CI timing | Linux and Windows same artifact passed; macOS pending |
| 0004 | Embedded RustPython feasibility probe | Isolated PR #2: WASM builds and host check passes; startup entropy trap diagnosed; targeted experiment pending |
| 0005 | Embedded stdlib/imports and Forge dependency inventory | Planned |
| 0006 | Python-to-WIT command bridge | Planned |
| 0007 | Forge DEV pinned integration and IR equivalence | Planned |
| 0008 | Native model and component verification | Planned |
| 0009 | Runtime limits, packaging and release qualification | Planned |
| 0010 | GUI workbench and safe rebuild workflow | Planned |

First batch: [change 0001](changes/0001-plugin-bootstrap-and-python-probe.md). Approval of this batch allows autonomous implementation, testing and routine fixes of steps 0001–0004 without further per-step approval. A materially different architecture, dependency upgrade or scope change requires new approval. Keep main plan and handoff current after qualification.
