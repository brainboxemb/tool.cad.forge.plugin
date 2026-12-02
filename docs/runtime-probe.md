# Steps 0005–0007: first runtime/bridge probe

`python -m buildctl --profile runtime-probe` runs the existing native command baseline and one feature-gated extended interpreter in the same Linux job. It uses the qualified interpreter and dependency lock; no additional Rust dependencies in this first experiment.

Build-time source inventory: 58 selected Python stdlib files from RustPython 0.5.0 commit 5a4a7e9b4ee23a34b88fad00bf9b189088842458; 88 unchanged Forge step0030 source modules from 9dfb710c2251570782ffa4e395df41f726a9ceab. Each raw source is checked against the exact Git blob identity and recorded with SHA-256; build-time CPython scans actual Forge imports. The source manifest is pinned. These are exploratory private/build artifacts; before distribution inventory upstream licenses, including CPython-derived stdlib and Forge license/permission (no license file identified in Forge snapshot). No automatic upgrade.

Real host cases deliberately require the target imports to succeed; initial failures are expected to identify missing builtins/OS-dependent imports, not to be hidden as passing tests. No fake stdlib/OS modules, no arbitrary Python code. The WIT bridge forwards actual host response and errors; the manifest allows only solid.box. Tests cover volume 24000 mm³, one body, invalid dimensions, denied command and rollback after native edit. The bridge and import cases share one build; separate case results allow progress even if imports fail. Original fixed-source probe remains available separately.

This is not yet a full Forge IR test. The next step is to close actual imports and compare the unmodified model loader against independent CPython expected IR. Source text adapter may be possible at the existing path duck-type boundary, but real filesystem calls and exception diagnostics need evidence; no upstream edits without approval. Full native backend needs a separate in-process transport adapter, not duplicate geometry logic.

No host ceiling or security change. Record actual size, timings and test outcomes before qualification.
