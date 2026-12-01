# Architecture

## Target

GUI / CLI / MCP -> plugin entry -> embedded Python + Forge DEV -> Forge IR/backend -> WIT command bridge -> native SolidCraft engine.

The guest is one WebAssembly component, targeting wasm32-unknown-unknown, not WASI. A command-first design is the initial scope; a panel is optional later. No new CAD kernel, host process, or guest network. The host declares command permissions and owns transactions. Python source and standard library need an explicit embedded import mechanism; no assumption that a normal OS filesystem exists.

The first candidate is RustPython; compare alternatives only if evidence shows the candidate fails. Check exact crate/feature compatibility with the Rust target, imports, stdlib, host ceilings and licensing. Interpreter size/startup/fuel/memory are unknown. Do not change host defaults or require grants above normal ceilings without documenting and approving the tradeoff.

## Baseline

Proposed SolidCraft v0.50.0 (matches Forge ecosystem); its tagged WIT declares craft:plugin@0.2.0 and commands@0.2. The tag and WIT were inspected. Pin exact source/checksum and release CLI asset during implementation. Do not use moving main WIT. The public guide documents plugin check/test, command entries and transactional rollback; confirm exact CLI options against the pinned binary.

References:
- https://docs.solidcraft.io/dev/plugins.html
- https://github.com/tangency-labs/solidcraft/blob/v0.50.0/crates/craft-plugin/wit/plugin.wit
- https://github.com/tangency-labs/solidcraft/blob/v0.50.0/docs/plugins.md
- https://github.com/tangency-labs/solidcraft/releases/tag/v0.50.0

## Build controller (proposed)

Root build.yml is data, not arbitrary shell code; controller validates schema, resolves action dependencies, rejects unknown actions/cycles, and invokes bounded subprocesses with argument arrays. Build-time Python is allowed; plugin runtime Python is embedded. CLI and workflow invoke the same controller. Cache keys cover lockfiles, Rust target/toolchain and pinned tools. Test profiles do not silently select fewer required cases. Exact schema and file layout are covered in the first change proposal.
