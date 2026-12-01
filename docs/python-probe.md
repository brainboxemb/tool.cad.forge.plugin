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
