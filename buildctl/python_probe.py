"""Isolated experimental interpreter build; no effect on the command-only package."""
import hashlib
import json
import os
import shutil
import subprocess
import time
import tomllib

from buildctl.assets import acquire, digest
from buildctl.probe_sources import prepare_ahash


def execute(build, runtime=False, bridge_only=False, native=False):
    root = build.root
    stage = build.output / ("runtime-native" if native else "runtime-bridge" if bridge_only else "runtime-probe" if runtime else "python-probe")
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir()
    prepare_ahash(build.probe_config["ahash_source"], build.cache)
    if runtime:
        from buildctl.runtime_sources import prepare
        prepare(build, stage, portable=native)
    manifest = root / ("runtime-native/Cargo.toml" if native else "probe/Cargo.toml")
    lock = manifest.with_name("Cargo.lock")
    env = os.environ.copy()
    # Do not fake random bytes. This backend returns unsupported; if the VM
    # actually needs entropy, the probe must report a failure.
    env["CARGO_TARGET_WASM32_UNKNOWN_UNKNOWN_RUSTFLAGS"] = '--cfg getrandom_backend="unsupported"'
    if native:
        env["CARGO_TARGET_DIR"] = str(root / "probe/target")
    if not lock.is_file():
        raise ValueError("reviewed probe Cargo.lock required")
    if native:
        validate_native_lock(tomllib.loads(lock.read_text(encoding="utf-8")))
    shutil.copyfile(lock, stage / "Cargo.lock")
    print("Probe lock SHA-256:", digest(lock), flush=True)
    with (stage / "dependency-features.txt").open("w", encoding="utf-8") as stream:
        subprocess.run(["cargo", "tree", "--locked", "--manifest-path", str(manifest),
                        "--target", build.config["target"], "-e", "features"],
                       cwd=root, stdout=stream, check=True, timeout=120, env=env)
    features = (stage / "dependency-features.txt").read_text(encoding="utf-8")
    if 'ahash feature "runtime-rng"' in features or 'ahash feature "compile-time-rng"' not in features:
        raise ValueError("unexpected aHash RNG feature resolution")
    feature_args = ["--features", "native-stdlib" if native else "runtime-probe"] if runtime else []
    _run(build, "compile-probe", "cargo", "build", "--locked", "--release",
         "--target", build.config["target"], "--manifest-path", manifest, *feature_args, env=env)
    source = root / "probe/target" / build.config["target"] / "release/forge_python_probe.wasm"
    package = stage / "package"
    package.mkdir()
    module = package / "forge-python-probe.wasm"
    tool = acquire(build.config["wasm_tools_linux"], build.cache, "wasm-tools", build.timings)
    _run(build, "componentize-probe", tool, "component", "new", source, "-o", module)
    _run(build, "validate-probe", tool, "validate", module)
    print("Probe component bytes:", module.stat().st_size, "SHA-256:", digest(module), flush=True)
    (stage / "component.json").write_text(json.dumps({"bytes": module.stat().st_size,
        "sha256": digest(module), "lock_sha256": digest(lock), "source": _fingerprint(build)}, indent=2), encoding="utf-8")
    imports = subprocess.check_output([str(tool), "component", "wit", str(module)], text=True)
    (stage / "component.wit").write_text(imports, encoding="utf-8")
    if "wasi:" in imports or "__wbindgen" in imports:
        raise ValueError("unexpected WASI/JS host imports")
    # The unmodified SolidCraft host limit is 16 MiB. Preserve named artifact
    # evidence, then strip custom debug/name sections only if required.
    if native and module.stat().st_size > 16 * 1024 * 1024:
        named = stage / "named-component.wasm"
        shutil.copyfile(module, named)
        _run(build, "strip-native-component", tool, "strip", module, "-o", module.with_suffix(".stripped.wasm"))
        module.with_suffix(".stripped.wasm").replace(module)
        _run(build, "validate-stripped-component", tool, "validate", module)
        (stage / "component.json").write_text(json.dumps({"bytes": module.stat().st_size,
            "sha256": digest(module), "lock_sha256": digest(lock), "source": _fingerprint(build)}, indent=2), encoding="utf-8")
        print("Stripped component bytes:", module.stat().st_size, flush=True)
    source_dir = root / ("probe/runtime" if runtime else "probe")
    config = _case_config(build, runtime, bridge_only, native)
    shutil.copyfile(source_dir / "package/plugin.json", package / "plugin.json")
    tests = package / "tests"
    tests.mkdir()
    for name in config["cases"]:
        case = _case_path(root, stage, source_dir, name, runtime)
        shutil.copyfile(case, tests / f"{name}.json")
    verify_host(build, runtime=runtime, bridge_only=bridge_only, native=native)


def verify_host(build, runtime=False, bridge_only=False, native=False):
    root = build.root
    stage = build.output / ("runtime-native" if native else "runtime-bridge" if bridge_only else "runtime-probe" if runtime else "python-probe")
    package = stage / "package"
    module = package / "forge-python-probe.wasm"
    evidence = json.loads((stage / "component.json").read_text(encoding="utf-8"))
    if evidence != {"bytes": module.stat().st_size, "sha256": digest(module),
                    "lock_sha256": digest(root / ("runtime-native/Cargo.lock" if native else "probe/Cargo.lock")), "source": _fingerprint(build)}:
        raise ValueError("stale or modified interpreter artifact")
    source_dir = root / ("probe/runtime" if runtime else "probe")
    config = _case_config(build, runtime, bridge_only, native)
    if (package / "plugin.json").read_bytes() != (source_dir / "package/plugin.json").read_bytes():
        raise ValueError("modified probe manifest")
    tests = package / "tests"
    if {p.name for p in tests.iterdir()} != {f"{name}.json" for name in config["cases"]}:
        raise ValueError("unexpected probe cases")
    for name in config["cases"]:
        case = _case_path(root, stage, source_dir, name, runtime)
        if (tests / f"{name}.json").read_bytes() != case.read_bytes():
            raise ValueError("modified probe case")
    print("Probe component bytes:", evidence["bytes"], "SHA-256:", evidence["sha256"], flush=True)
    host = build._host()
    _run(build, "check-probe", host, "plugin", "check", package, "--json")
    # Never carry Linux result files into another platform's evidence.
    if (stage / "host-results").exists():
        shutil.rmtree(stage / "host-results")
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
    expected = dict.fromkeys(config["cases"], "passed")
    if ({case["name"]: case["status"] for case in report["cases"]} != expected
            or report["passed"] != len(expected) or report["failed"] or report["skipped"]):
        raise ValueError("probe cases missing or failed")


def validate_native_lock(lock):
    """Require the same BigInt ABI as the already qualified VM lock."""
    packages = lock["package"]
    versions = {row["version"] for row in packages if row["name"] == "malachite-bigint"}
    if versions != {"0.9.2"}:
        raise ValueError(f"incompatible native BigInt resolution: {sorted(versions)}")
    pymath = [row for row in packages if row["name"] == "pymath"]
    if len(pymath) != 1 or pymath[0]["version"] != "0.2.0":
        raise ValueError("unexpected native pymath version")


def _case_path(root, stage, source_dir, name, runtime):
    if runtime and name.startswith("ir-"):
        return stage / "generated-cases" / f"{name}.json"
    case = source_dir / "cases" / f"{name}.json"
    if runtime and not case.is_file():
        return root / "probe/cases" / f"{name}.json"
    return case


def _case_config(build, runtime, bridge_only, native):
    if not runtime:
        return build.probe_config
    cases = build.runtime_config["bridge_cases"] if bridge_only else build.runtime_config["cases"]
    # The sandbox test is mandatory only for the native compatibility experiment.
    if not native:
        cases = [name for name in cases if name not in {"sandbox", "memory-io", "memory-diagnostics"} and not name.startswith("ir-") and (not name.startswith("forge-") or name == "forge-import")]
    return {"cases": cases}


def _fingerprint(build):
    root = build.root
    paths = [build.config_path, root / "rust-toolchain.toml", root / "probe/Cargo.toml",
             root / "probe/Cargo.lock", root / "plugin/wit/plugin.wit"]
    for directory in ("probe/src", "probe/package", "probe/cases", "probe/runtime", "runtime-native", "buildctl", "patches"):
        paths.extend(p for p in (root / directory).rglob("*")
                     if p.is_file() and "__pycache__" not in p.parts and "runtime_lib" not in p.parts and "target" not in p.parts)
    entries = sorted((p.relative_to(root).as_posix(), digest(p)) for p in paths)
    return hashlib.sha256(json.dumps(entries).encode()).hexdigest()


def _run(build, name, *args, env=None):
    command = [str(arg) for arg in args]
    print("+", command, flush=True)
    start = time.monotonic()
    try:
        subprocess.run(command, cwd=build.root, check=True, timeout=1800, env=env)
    finally:
        build.timings.append({"name": name, "seconds": round(time.monotonic() - start, 3)})
