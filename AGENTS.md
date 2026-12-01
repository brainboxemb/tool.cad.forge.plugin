# Agent instructions

## Workflow and autonomy
- Read main:docs/plan.md, docs/handoff.md and the applicable change document first.
- Work in batches of approximately 3–4 substantive steps. Describe requirements, design, scope, risks, acceptance tests and CI strategy before implementation; obtain explicit user approval for the batch.
- Once approved, implement all approved steps autonomously. Do not pause after every step, PR, CI run or routine reversible implementation decision. Fix failures, run appropriate gates and progress to the next approved step. Give concise progress updates when useful, not requests for permission.
- Stop only at the approval boundary, material architectural/API/security change, genuine blocker, or when tools/time prevent further work. Record exact remaining work and evidence. Never claim unrun tests passed. No background work is implied.
- main and dev are permanent lanes; issue/* branches target dev with squash merges; dev -> main uses a merge commit after qualification. Main is the source of truth for plan/approval/handoff; keep design and status records traceable. Never silently widen scope or change a pinned dependency.
- Use Markdown docs, no SCons. Public functions/classes precede private helpers (Stepdown Rule); keep build logic in modules and test independently. Prefer clear Google-style Python and idiomatic Rust.

## Build and CI
- One root build.yml describes the pinned toolchain, inputs, named actions, profiles and selected cases; a standalone build controller executes the same actions locally and in GitHub Actions. Build logic must not be duplicated in workflow YAML.
- Use dependency-aware actions: validate, build, componentize, package, host-check, host-test and qualification. Do not run actions not selected or required. A test-only run may reuse an explicitly verified matching artifact; never test stale WASM.
- Group related approved changes into substantive commits/PRs; avoid micro-PRs and one runner per test case. Use Linux as the fast lane, one runner per ordinary gate. Reuse build products within the job and cache pinned tools/Cargo dependencies/targets safely; no repeated image pull or tool install per case.
- Do not trigger duplicate push and PR builds. Cancel superseded PR runs. Full cross-platform matrix is an explicit qualification/release gate, not the default for every edit; build WASM once, share exact same hash across OS jobs.
- Measure queue, setup, download, cache hit, compile, componentize and test times separately; retain logs and JSON results even on failure. Improve based on evidence, not guesses. Record tool versions and artifact SHA-256. Avoid weakening tests to reduce time.
- Use official, versioned SolidCraft assets and matching WIT; verify checksums. No building the whole SolidCraft application by default. No runtime external Python or network.

## Acceptance
- Unit tests for pure logic, then real SolidCraft CLI tests for the actual packaged component, including negative cases. GUI uses the same command implementation, not separate logic.
- Respect sandbox, explicit command allowlist, limits and grants. No WASI imports, external processes, or hidden bypass. Treat imported Python as executable code; no automatic execution on opening untrusted source.
- Do not call a proof of concept successful until its required checks ran on the real host. Report measured results, exceptions and blockers.
