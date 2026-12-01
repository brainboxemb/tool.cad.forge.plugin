# Development plan

Status: repository bootstrap / batch 01 proposed (not yet approved).

| Step | Scope | Status |
| --- | --- | --- |
| 0000 | Repository, requirements, architecture and agent process | Documentation recorded |
| 0001 | Build controller + minimal WASM command plugin | Awaiting approval |
| 0002 | Command interface + real CLI tests, negative paths | Awaiting approval |
| 0003 | Cross-platform qualification and CI timing | Awaiting approval |
| 0004 | Embedded RustPython feasibility probe | Awaiting approval |
| 0005 | Embedded stdlib/imports and Forge dependency inventory | Planned |
| 0006 | Python-to-WIT command bridge | Planned |
| 0007 | Forge DEV pinned integration and IR equivalence | Planned |
| 0008 | Native model and component verification | Planned |
| 0009 | Runtime limits, packaging and release qualification | Planned |
| 0010 | GUI workbench and safe rebuild workflow | Planned |

First batch: [change 0001](changes/0001-plugin-bootstrap-and-python-probe.md). Approval of this batch allows autonomous implementation, testing and routine fixes of steps 0001–0004 without further per-step approval. A materially different architecture, dependency upgrade or scope change requires new approval. Keep main plan and handoff current after qualification.
