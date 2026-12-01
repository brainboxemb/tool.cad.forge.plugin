# Build and test

Install build-time Python 3.12, Rust via rustup and the pinned dependencies (none are runtime requirements for the plugin). On Linux x86_64, run:

```sh
python -m pip install -r requirements-build.txt
python -m unittest discover -s tests
python -m buildctl --profile full --dry-run
python -m buildctl --profile full
```

The controller downloads checksum-pinned upstream binaries. On other platforms use an explicitly configured matching WASM_TOOLS for local compilation, or reuse the Linux package with its artifact.json and identical checkout. CI qualification reuses the Linux package. The build outputs are not yet qualified. Timing breakdown and interpreter spike are follow-up work within approved batch.
