# Step 0004 — isolated interpreter experiment

RustPython VM 0.5.0 is a published version with MSRV 1.93 (upstream tag 0.5.0); pin exact direct version, compiler only, no default features, no JavaScript, host environment, threading or stdlib. The first run resolves a separate exploratory lockfile and retains it even on failure. Commit and review that lock before claiming a reproducible probe. The baseline plugin and package remain independent.

```sh
python -m buildctl --profile python-probe
```

The probe runs only fixed Python source (arithmetic, functions, lists, dictionaries and caught/uncaught exceptions). No arbitrary user code. The fixed hash seed is solely for this controlled experiment. getrandom's unsupported backend must fail rather than pretend to provide entropy. Do not ship this configuration for arbitrary code. If runtime entropy, OS time, WASI, browser imports, >16 MiB component, 128 MiB memory or 1 MiB stack block execution, record exact failure; do not silently bypass host restrictions.

The host tests use the unmodified SolidCraft 0.50.0 CLI and default ceilings. Measure component size, lock hash, compilation, import contract and native test duration. Embedded imports and Forge are not included yet.

References: https://github.com/RustPython/RustPython/tree/0.5.0 ; https://docs.rs/crate/rustpython-vm/0.5.0/source/Cargo.toml ; https://docs.rs/crate/getrandom/0.3.4/source/README.md .

## First real build and follow-up

Run 46740743994: compiler failed in getrandom 0.4.3 with E0599, missing WEB_CRYPTO when overriding the transitive wasm_js backend. No component or Python execution yet. Upstream fix #876 (967752d9889ce890c7ac2c8d304d1748d7911d11) explicitly fixes backend override errors; same getrandom package version. Apply that exact source revision in the isolated probe only; retain unsupported entropy backend. No new JS/WASI imports, no host ceiling changes. Capture dependency feature tree and lock for review. https://github.com/rust-random/getrandom/pull/876

## Host startup trap (46741267182)

The upstream getrandom fix allowed a complete bare-WASM build and successful real SolidCraft plugin check. Component size 3,698,197 bytes (about 3.53 MiB), SHA-256 3d7167dfd1517946eca251350444769d93410c4b3dc553615d80123c924979e0, well below the 16 MiB command limit. No forbidden host import reported. Cargo cold build 110 seconds. Both Python tests trapped extremely early (2940/3015 fuel); not a fuel ceiling issue. No Python statement execution demonstrated.

Next experiment: add guest panic logging via the official WIT log interface, stage markers, preserve WASM names, print host journals on failure; disable site/bytecode/external-library initialization for the fixed-source probe. Retain generated dependency lock and its hash, add a separate probe cache with explicit save even on failure. No change to host limits or fake entropy. The command baseline is untouched.

## Identified root cause (46742188972)

The named Wasm backtrace confirms `ahash::random_state::get_fixed_seeds` panics during RustPython TypeZoo/Context initialization. The dependency graph enables aHash 0.8.15 default runtime-rng, which calls getrandom and expects operating system entropy. The actual component still passed host check; with name section it is 4,268,636 bytes. Both cases failed before Python execution.

For this fixed-source experiment only, use the upstream aHash compile-time-rng feature instead of runtime-rng (documented alternative when host entropy is unavailable). Download the exact crate archive with the checksum from the previous Cargo.lock; patch only the default feature list after validating it; assert the resolved feature graph; leave getrandom unsupported. This does not pretend to provide runtime entropy or loosen the sandbox. Compile-time random keys can change the binary between cold builds; compare the exact built artifact across hosts, not hashes of independently rebuilt components. Before arbitrary model execution, require a security review of hash/entropy strategy, resource bounds, and standard library behavior. No production runtime decision yet.

## First successful native execution — 46742977704

Both fixed-source cases passed, 0 failed/skipped. Interpreter initialization, compile, execute and completion verified through real host logs. Component 10,199,255 bytes, SHA-256 356b61bc325ad8bbc5248689c56686ef2f2c093f57ed714b134a35de304ea9f6; official WIT types and log imports only. Compile 100.958 s, full probe action 110.705 s; native cases 515/97 ms. This proves controlled Python execution, not arbitrary source safety or Forge compatibility. The aHash compile-time RNG patch is experimental and may make cold builds byte-different.

The exact successful dependency lock (62,036 bytes, 253 packages, SHA-256 4f903754b4c4134e5376ca6f45a11a274d7a35df9dd854b02c3ed63221a2e31f) is committed after reviewing resolved sources and package versions. Subsequent builds require --locked. Added a fixed pure-Python module frozen into the interpreter with a standard import and a result read from Python globals. Qualification uses the exact Linux component and validates hash, source fingerprint, manifest and cases before host testing, not independent rebuilds. No system Python is used by the guest; CI controller uses build-time Python. Full stdlib and external user source remain out of scope.
