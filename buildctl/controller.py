"""Execute build actions locally or in a CI runner."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import time
import zipfile

from buildctl.assets import acquire, digest
from buildctl.plan import load_config, resolve


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path("build.yml"))
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--profile", choices=["fast", "full", "qualify", "python-probe", "python-qualify", "python-probe-host", "runtime-probe", "runtime-bridge", "runtime-native", "runtime-qualify", "runtime-native-host"], default="full")
    group.add_argument("--action", action="append")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--reuse", action="store_true", help="verify and reuse the existing package")
    args = parser.parse_args()
    root = args.config.resolve().parent
    config = load_config(args.config)
    profile = config["profiles"][args.profile]
    actions = resolve(config["actions"], args.action or profile["actions"])
    if args.reuse and (args.profile.startswith("python-") or args.profile.startswith("runtime-")):
        parser.error("--reuse is unavailable for the experimental interpreter")
    if args.reuse and args.action and any(name not in ("validate", "host-check", "host-test") for name in args.action):
        parser.error("--reuse is only valid for host verification")
    if args.reuse:
        actions = [name for name in actions if name in ("validate", "host-check", "host-test")]
    cases = config["cases"][profile["cases"]]
    print(json.dumps({"actions": actions, "cases": cases, "reuse": args.reuse}), flush=True)
    if args.dry_run:
        return 0
    return Build(root, config, cases, args.reuse, args.config.resolve()).run(actions)


class Build:
    def __init__(self, root, config, cases, reuse, config_path=None):
        self.root = root
        self.config_path = config_path or root / "build.yml"
        self.timings = []
        self.config = config["toolchain"]
        self.probe_config = config.get("python_probe")
        self.runtime_config = config.get("runtime_probe")
        self.cases = cases
        self.reuse = reuse
        self.output = root / "build"
        self.output.mkdir(exist_ok=True)
        self.cache = root / ".cache"
        self.archive = self.output / "forge-dev.zip"
        self.component = self.output / "forge-dev.wasm"
        self.evidence = self.output / "artifact.json"
        self.cli = None

    def run(self, actions):
        report = {"platform": platform.platform(), "actions": [], "timings": self.timings, "result": "failed"}
        try:
            for name in actions:
                start = time.monotonic()
                result = {"name": name, "result": "failed"}
                report["actions"].append(result)
                try:
                    getattr(self, name.replace("-", "_"))()
                    result["result"] = "passed"
                finally:
                    result["seconds"] = round(time.monotonic() - start, 3)
            report["result"] = "passed"
            return 0
        except Exception as error:
            report["error"] = str(error)
            print(str(error), flush=True)
            return 1
        finally:
            if self.archive.is_file():
                report["package_sha256"] = digest(self.archive)
                report["package_bytes"] = self.archive.stat().st_size
                print("package SHA-256:", report["package_sha256"], flush=True)
            (self.output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    def validate(self):
        wit = (self.root / "plugin/wit/plugin.wit").read_bytes()
        blob = hashlib.sha1(f"blob {len(wit)}\0".encode() + wit).hexdigest()
        if blob != self.config["wit_blob"]:
            raise ValueError("WIT differs from the pinned SolidCraft blob")
        for case in self.cases:
            if not (self.root / "plugin/cases" / f"{case}.json").is_file():
                raise ValueError(f"missing case: {case}")
        if self.reuse:
            self._verify_package()

    def build(self):
        self._command("cargo", "build", "--locked", "--release", "--target",
                      self.config["target"], "--manifest-path", "plugin/Cargo.toml")

    def componentize(self):
        executable = os.environ.get("WASM_TOOLS")
        if executable is None:
            if platform.system() != "Linux":
                raise ValueError("set WASM_TOOLS to the pinned binary for local non-Linux builds")
            executable = acquire(self.config["wasm_tools_linux"], self.cache, "wasm-tools", self.timings)
        version = subprocess.check_output([str(executable), "--version"], text=True).strip()
        if self.config["wasm_tools"] not in version:
            raise ValueError(f"unexpected wasm-tools version: {version}")
        module = self.root / "plugin/target" / self.config["target"] / "release/forge_dev_plugin.wasm"
        self._command(executable, "component", "new", module, "-o", self.component)
        self._command(executable, "validate", self.component)

    def package(self):
        with zipfile.ZipFile(self.archive, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name, path in [("plugin.json", self.root / "plugin/package/plugin.json"),
                               ("forge-dev.wasm", self.component)]:
                archive.writestr(zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)), path.read_bytes(),
                                 compress_type=zipfile.ZIP_DEFLATED)
        self.evidence.write_text(json.dumps({"source": self._fingerprint(),
                                            "sha256": digest(self.archive)}, indent=2), encoding="utf-8")

    def host_check(self):
        self._verify_package()
        self._command(self._host(), "plugin", "check", self.archive, "--json")

    def host_test(self):
        self._verify_package()
        stage = self.output / "test-package"
        if stage.exists():
            shutil.rmtree(stage)
        stage.mkdir()
        with zipfile.ZipFile(self.archive) as archive:
            for name in ("plugin.json", "forge-dev.wasm"):
                (stage / name).write_bytes(archive.read(name))
        tests = stage / "tests"
        tests.mkdir()
        for case in self.cases:
            shutil.copyfile(self.root / "plugin/cases" / f"{case}.json", tests / f"{case}.json")
        output = self.output / "host-test.json"
        if output.exists():
            output.unlink()
        command = [str(self._host()), "plugin", "test", str(stage), "--json",
                   "--require-cases", "--out", str(self.output / "host-results")]
        print("+", command, flush=True)
        result = subprocess.run(command, cwd=self.root, text=True, stdout=subprocess.PIPE,
                                timeout=1800, check=False)
        output.write_text(result.stdout, encoding="utf-8")
        print(result.stdout, flush=True)
        result.check_returncode()
        report = json.loads(result.stdout)
        observed = {case["name"]: case["status"] for case in report["cases"]}
        if observed != dict.fromkeys(self.cases, "passed"):
            raise ValueError(f"case results do not match selection: {observed}")
        if report["passed"] != len(self.cases) or report["failed"] or report["skipped"]:
            raise ValueError("unexpected host test counts")

    def python_probe(self):
        from buildctl.python_probe import execute
        execute(self)

    def runtime_probe(self):
        from buildctl.python_probe import execute
        execute(self, runtime=True)

    def runtime_bridge(self):
        from buildctl.python_probe import execute
        execute(self, runtime=True, bridge_only=True)

    def runtime_native(self):
        from buildctl.python_probe import execute
        execute(self, runtime=True, native=True)

    def runtime_native_host(self):
        from buildctl.python_probe import verify_host
        verify_host(self, runtime=True, native=True)

    def python_probe_host(self):
        from buildctl.python_probe import verify_host
        verify_host(self)

    def _fingerprint(self):
        paths = [self.config_path, self.root / "rust-toolchain.toml"]
        for directory in ("plugin/src", "plugin/wit", "plugin/package", "buildctl"):
            paths.extend(p for p in (self.root / directory).rglob("*") if p.is_file()
                         and "__pycache__" not in p.parts)
        paths += [self.root / "plugin/Cargo.toml", self.root / "plugin/Cargo.lock"]
        entries = [(p.relative_to(self.root).as_posix(), digest(p)) for p in sorted(paths)]
        return hashlib.sha256(json.dumps(entries).encode()).hexdigest()

    def _verify_package(self):
        evidence = json.loads(self.evidence.read_text(encoding="utf-8"))
        if evidence != {"source": self._fingerprint(), "sha256": digest(self.archive)}:
            raise ValueError("stale or modified package")

    def _host(self):
        if self.cli is None:
            system = {"Linux": "linux", "Windows": "windows", "Darwin": "macos"}[platform.system()]
            name = "solidcraft-cli.exe" if system == "windows" else "solidcraft-cli"
            self.cli = acquire(self.config["host"][system], self.cache, name, self.timings)
        return self.cli

    def _command(self, *args):
        command = [str(arg) for arg in args]
        print("+", command, flush=True)
        subprocess.run(command, cwd=self.root, check=True, timeout=1800)
