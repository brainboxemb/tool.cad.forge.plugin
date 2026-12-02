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

Initial real Linux host run 46864364646: 27/30 passed, six exact IR
comparisons, native box, parameter box and rollback passed with no
local Forge patches. Component 14,322,955 bytes; SHA256
48a4cb15d55d2b398d531581f1dbdba525ce342cb46a10cde35568563ed3b588.
Denial fixture had incorrect Sphere keyword (radius is positional).
Standalone pathlib/logging probes reported "no os specific module found".
These modules are intentionally not required by the approved embedded
path; retain them as explicit negative capability checks, requiring
the actual ImportError reason rather than skipping or claiming working
OS modules. Preserve sandbox checks and real Forge geometry checks.
