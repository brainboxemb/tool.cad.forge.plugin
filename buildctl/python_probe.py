"""Isolated experimental interpreter build; no effect on the command-only package."""
import base64
import gzip
import json
import os
import shutil
import subprocess
import time

from buildctl.assets import acquire, digest
from buildctl.probe_sources import prepare_ahash


def execute(build):
    root = build.root
    stage = build.output / "python-probe"
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir()
    prepare_ahash(build.probe_config["ahash_source"], build.cache)
    manifest = root / "probe/Cargo.toml"
    lock = root / "probe/Cargo.lock"
    env = os.environ.copy()
    # Do not fake random bytes. This backend returns unsupported; if the VM
    # actually needs entropy, the probe must report a failure.
    env["CARGO_TARGET_WASM32_UNKNOWN_UNKNOWN_RUSTFLAGS"] = '--cfg getrandom_backend="unsupported"'
    if not lock.exists():
        _run(build, "resolve-probe-lock", "cargo", "generate-lockfile", "--manifest-path", manifest, env=env)
    shutil.copyfile(lock, stage / "Cargo.lock")
    # Cargo.lock is public dependency metadata, never credentials. Keep a log
    # representation for reviewing it without privileged artifact extraction.
    print("PROBE_LOCK_SHA256=" + digest(lock), flush=True)
    encoded = base64.b64encode(gzip.compress(lock.read_bytes(), mtime=0)).decode("ascii")
    for index in range(0, len(encoded), 120):
        print("PROBE_LOCK_CHUNK=" + encoded[index:index + 120], flush=True)
    with (stage / "dependency-features.txt").open("w", encoding="utf-8") as stream:
        subprocess.run(["cargo", "tree", "--locked", "--manifest-path", str(manifest),
                        "--target", build.config["target"], "-e", "features"],
                       cwd=root, stdout=stream, check=True, timeout=120, env=env)
    features = (stage / "dependency-features.txt").read_text(encoding="utf-8")
    if 'ahash feature "runtime-rng"' in features or 'ahash feature "compile-time-rng"' not in features:
        raise ValueError("unexpected aHash RNG feature resolution")
    _run(build, "compile-probe", "cargo", "build", "--locked", "--release",
         "--target", build.config["target"], "--manifest-path", manifest, env=env)
    source = root / "probe/target" / build.config["target"] / "release/forge_python_probe.wasm"
    package = stage / "package"
    package.mkdir()
    module = package / "forge-python-probe.wasm"
    tool = acquire(build.config["wasm_tools_linux"], build.cache, "wasm-tools", build.timings)
    _run(build, "componentize-probe", tool, "component", "new", source, "-o", module)
    _run(build, "validate-probe", tool, "validate", module)
    print("Probe component bytes:", module.stat().st_size, "SHA-256:", digest(module), flush=True)
    (stage / "component.json").write_text(json.dumps({"bytes": module.stat().st_size,
        "sha256": digest(module), "lock_sha256": digest(lock)}, indent=2), encoding="utf-8")
    imports = subprocess.check_output([str(tool), "component", "wit", str(module)], text=True)
    (stage / "component.wit").write_text(imports, encoding="utf-8")
    if "wasi:" in imports or "__wbindgen" in imports:
        raise ValueError("unexpected WASI/JS host imports")
    shutil.copyfile(root / "probe/package/plugin.json", package / "plugin.json")
    tests = package / "tests"
    tests.mkdir()
    for name in build.probe_config["cases"]:
        shutil.copyfile(root / "probe/cases" / f"{name}.json", tests / f"{name}.json")
    host = build._host()
    _run(build, "check-probe", host, "plugin", "check", package, "--json")
    command = [str(host), "plugin", "test", str(package), "--json", "--require-cases",
               "--out", str(stage / "host-results")]
    print("+", command, flush=True)
    result = subprocess.run(command, cwd=root, text=True, stdout=subprocess.PIPE, timeout=1800)
    (stage / "host-test.json").write_text(result.stdout, encoding="utf-8")
    print(result.stdout, flush=True)
    for journal in sorted((stage / "host-results").glob("*.log")):
        print(f"--- {journal.name} ---", flush=True)
        print(journal.read_text(encoding="utf-8", errors="replace"), flush=True)
    result.check_returncode()
    report = json.loads(result.stdout)
    expected = dict.fromkeys(build.probe_config["cases"], "passed")
    if {case["name"]: case["status"] for case in report["cases"]} != expected:
        raise ValueError("probe cases missing or failed")


def _run(build, name, *args, env=None):
    command = [str(arg) for arg in args]
    print("+", command, flush=True)
    start = time.monotonic()
    try:
        subprocess.run(command, cwd=build.root, check=True, timeout=1800, env=env)
    finally:
        build.timings.append({"name": name, "seconds": round(time.monotonic() - start, 3)})
