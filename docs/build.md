# Build and test

Install build-time Python 3.12, Rust via rustup and the pinned dependencies (none are runtime requirements for the plugin). On Linux x86_64, run:

```sh
python -m pip install -r requirements-build.txt
python -m unittest discover -s tests
python -m buildctl --profile full --dry-run
python -m buildctl --profile full
```

The controller downloads checksum-pinned upstream binaries. On other platforms use an explicitly configured matching WASM_TOOLS for local compilation, or reuse the Linux package with its artifact.json and identical checkout. CI qualification reuses the Linux package. The build outputs are not yet qualified. Timing breakdown and interpreter spike are follow-up work within approved batch.

Before the workflow exists on main, prefix a PR title with [qualify] and synchronize the branch to explicitly opt in to the qualification matrix. All platforms use the exact same archive and fingerprint, with LF line endings enforced.

First cold Linux run: 46739755471 passed; Rust install ~9.4 s, Cargo ~16 s, SolidCraft download/extract ~6 s, four native host cases ~0.3 s (99, 58, 66, 53 ms), end-to-end ~50 s including queue and cache upload. Cache size ~280 MB; evaluate whether its restore/save cost is justified. No host compilation or container startup. These figures are from the job log, not a warm baseline.
