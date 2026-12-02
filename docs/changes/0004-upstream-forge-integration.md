# Change 0004 — Upstream source-first and embedded Forge integration

Maintainer approved sequence 2026-12-02: complete upstream Forge memory
API and embedded connector on SolidCraft 0.50.0, then upgrade to 0.53
in a separate compatibility milestone (#5). This branch is a host
qualification candidate, not an accepted upstream dependency promotion.

Pin exact Forge DEV S39 candidate af5dfbcbb44db863ef095380f84f07b21706fd31 (#189); S37/S38/S39
are not yet accepted. Re-pin after upstream acceptance. Do not copy or
apply any local Forge compiler patches. Preserve separately pinned
RustPython patches and the prior #4 evidence. Freeze only trusted
bundled fixtures and upstream modules with exact Git blob/size
verification. Compare the public source API to independent CPython
expected IR for the six fixtures. Native host execution uses
EmbeddedConnector(_forge_host.call), shared SolidCraftBackend and the
manifest allowlist (add parameters.add only). Prove actual Box and
parameterized Box geometry, native identity and command history, denied
sphere, rollback, package size and sandbox. Existing standalone
pathlib/logging probes remain in this run as diagnostics; no claim that
they are required for Forge or that they pass. No arbitrary source
execution, permission widening, filesystem fallback or host upgrade.
