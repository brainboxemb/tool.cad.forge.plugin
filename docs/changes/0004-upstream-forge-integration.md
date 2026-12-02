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

Run 46865816562 green: 30 host cases passed including the explicit
unsupported standalone import checks, native denial and rollback; 14
controller tests. Component 14,323,719 bytes, sha256
ba72feb1e8d64f973f54c1947ad6243ecbf8b8e55a47d35314a7c26f0c9c8c94.
Now pin exact fully green S39 candidate a4b567d834f04e535af64ff0bab61b311c7afc8e. Extend the already
approved fixed-source native qualification with shared measure(), a
native parameter edit, parameterized sketch extrusion and component
ownership; explicitly allow only the named commands required by these
fixtures. No general dispatcher or arbitrary source access.
