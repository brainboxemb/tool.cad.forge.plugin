# Forge plugin for SolidCraft

Experimental, self-contained, cross-platform Forge DEV workbench for SolidCraft.

The goal is one installable WebAssembly plugin, including a Python interpreter and Forge, with no system Python, external launcher or network needed at runtime.

Batch 01 proved native command execution, rollback, embedded RustPython 0.5.0 and a frozen pure-Python module import on Linux, Windows and macOS with the same component bytes. This is a fixed-source feasibility experiment, not yet a usable Forge plugin or a production Python runtime.

See [requirements](docs/requirements.md), [architecture](docs/architecture.md), [plan](docs/plan.md), [handoff](docs/handoff.md) and [agent instructions](AGENTS.md). The next batch is approved in [change 0002](docs/changes/0002-forge-runtime-and-native-integration.md); implementation of steps 0005–0008 is authorized.
