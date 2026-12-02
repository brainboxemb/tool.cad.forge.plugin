"""Validate and resolve the action graph."""
import re

import yaml


def load_config(path):
    with path.open(encoding="utf-8") as stream:
        config = yaml.safe_load(stream)
    if not isinstance(config, dict) or config.get("schema") != 1:
        raise ValueError("unsupported build schema")
    actions = config["actions"]
    if set(actions) != {"validate", "build", "componentize", "package", "host-check", "host-test", "python-probe", "python-probe-host", "runtime-probe", "runtime-bridge", "runtime-native", "runtime-native-host"}:
        raise ValueError("unknown or missing action")
    resolve(actions, list(actions))
    for profile in config["profiles"].values():
        resolve(actions, profile["actions"])
        names = config["cases"][profile["cases"]]
        if not names or len(set(names)) != len(names):
            raise ValueError("empty or duplicate case selection")
        if any(not re.fullmatch(r"[a-z0-9-]+", name) for name in names):
            raise ValueError("invalid case name")
    toolchain = config["toolchain"]
    for asset in [toolchain["wasm_tools_linux"], *toolchain["host"].values()]:
        if not re.fullmatch(r"[0-9a-f]{64}", asset["sha256"]):
            raise ValueError("missing asset checksum")
        if not asset["url"].startswith("https://github.com/"):
            raise ValueError("unexpected tool origin")
    return config


def resolve(actions, selected):
    ordered = []
    active = set()

    def visit(name):
        if name not in actions:
            raise ValueError(f"unknown action: {name}")
        if name in active:
            raise ValueError(f"action cycle: {name}")
        if name in ordered:
            return
        active.add(name)
        for dependency in actions[name]["needs"]:
            visit(dependency)
        active.remove(name)
        ordered.append(name)

    for name in selected:
        visit(name)
    return ordered
