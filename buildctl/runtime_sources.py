"""Prepare pinned Python modules and independent native CPython IR references."""
import ast
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request

import yaml


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def prepare(build, stage, *, portable=False):
    root = build.root
    manifest = json.loads((root / build.runtime_config["sources"]).read_text(encoding="utf-8"))
    target = root / "probe/src/runtime_lib"
    if target.exists():
        shutil.rmtree(target)
    target.mkdir()
    cache = build.cache / "python-sources"
    cache.mkdir(parents=True, exist_ok=True)
    records = [(group, row, target)
               for group in ("stdlib", "forge") for row in manifest[group]["files"]]
    fixtures = stage / "fixtures"
    records.extend(("forge", row, fixtures) for row in manifest["forge"]["fixtures"])

    def fetch(item):
        group, row, destination = item
        data = _source_bytes(manifest[group], row, cache)
        dest = destination / row["target"]
        if not dest.resolve().is_relative_to(destination.resolve()):
            raise ValueError("invalid source destination")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        imports = []
        if group == "forge" and dest.suffix == ".py":
            for node in ast.walk(ast.parse(data, filename=row["path"])):
                if isinstance(node, ast.Import):
                    imports.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom):
                    imports.append("." * node.level + (node.module or ""))
        return {"group": group, "path": row["path"], "blob": row["blob"],
                "sha256": hashlib.sha256(data).hexdigest(), "imports": sorted(set(imports))}

    with ThreadPoolExecutor(max_workers=8) as pool:
        inventory = list(pool.map(fetch, records))
    (stage / "source-inventory.json").write_text(json.dumps(inventory, indent=2), encoding="utf-8")
    imports = sorted({name for row in inventory if row["group"] == "forge"
                      for name in row["imports"] if not name.startswith(("forge", "."))})
    print("Forge import inventory:", ", ".join(imports), flush=True)
    print(f"Frozen source inventory: {len(manifest['stdlib']['files'])} stdlib files; "
          f"{len(manifest['forge']['files'])} Forge files", flush=True)
    # Do NOT expose the guest stdlib as PYTHONPATH in the independent CPython
    # run. Copy only the original Forge source into an isolated reference root.
    reference_root = stage / "reference-source"
    shutil.copytree(target / "forge", reference_root / "forge")
    _references(reference_root, fixtures, stage / "reference-ir")
    shutil.rmtree(reference_root)
    if portable:
        apply_portable_patches(target, root / "patches/rustpython/portable.json", stage / "stdlib-patches.json")
        apply_portable_patches(target, root / "patches/forge/portable.json", stage / "forge-patches.json")
        compiler = root / "patches/forge/model_compiler.py"
        shutil.copyfile(compiler, target / "forge/model_compiler.py")
        (stage / "forge-compiler.json").write_text(json.dumps({"sha256": hashlib.sha256(compiler.read_bytes()).hexdigest()}, indent=2), encoding="utf-8")
        _verify_portable_forge(target, fixtures, stage / "reference-ir", stage / "portable-reference")
    prepare_fixture_cases(fixtures, stage / "reference-ir", target, stage / "generated-cases")
    if portable:
        shutil.copyfile(root / "probe/src/fixture_probe.py", target / "_forge_fixture_probe.py")


def apply_portable_patches(target, patch_file, evidence):
    """Apply explicit exact-text edits to previously verified source blobs."""
    records = []
    for row in json.loads(patch_file.read_text(encoding="utf-8")):
        path = target / row["path"]
        if not path.resolve().is_relative_to(target.resolve()):
            raise ValueError("invalid patch destination")
        original = path.read_bytes()
        if git_blob(original) != row["blob"]:
            raise ValueError(f"patch source mismatch: {path.name}")
        source = original.decode("utf-8")
        for edit in row["edits"]:
            if source.count(edit["old"]) != 1:
                raise ValueError(f"ambiguous patch: {path.name}")
            source = source.replace(edit["old"], edit["new"], 1)
        ast.parse(source, filename=row["path"])
        data = source.encode("utf-8")
        path.write_bytes(data)
        records.append({"path": row["path"], "original_blob": row["blob"],
                        "patched_sha256": hashlib.sha256(data).hexdigest(),
                        "edits": len(row["edits"])})
    evidence.write_text(json.dumps(records, indent=2), encoding="utf-8")


def prepare_fixture_cases(fixtures, references, target, cases):
    """Freeze original source bytes; keep expected IR outside the guest."""
    cases.mkdir()
    sources = {}
    for model in sorted(fixtures.glob("*/model.py")):
        name = "ir-" + model.parent.name.replace("_", "-")
        sources[name] = model.read_bytes()
        expected = json.loads((references / f"{model.parent.name}.json").read_text(encoding="utf-8"))
        # SolidCraft reply objects use subset matching. Compare the canonical
        # string too: extra keys or differing values must fail the exact gate.
        canonical = json.dumps(expected, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        case = {"entry": "runtime-import", "params": {"mode": name},
                "expect": {"reply": {"result": {"module": name, "ir": expected,
                                               "canonical_ir": canonical}}}}
        (cases / f"{name}.json").write_text(json.dumps(case, indent=2), encoding="utf-8")
    (target / "_forge_fixture_sources.py").write_text("SOURCES = " + repr(sources) + "\n", encoding="utf-8")


def _verify_portable_forge(target, fixtures, references, work):
    """Check both patched file and memory paths with unmodified CPython."""
    work.mkdir()
    shutil.copytree(target / "forge", work / "forge")
    runner = (
        "import sys, json; from pathlib import Path; "
        "sys.path.insert(0, sys.argv[1]); "
        "from forge.forge import Forge; "
        "from forge.model_compiler import compile_model_source; "
        "path=Path(sys.argv[2]); f=Forge(); "
        "file_ir=f.load_model(path).to_dict(); f.close(); "
        "memory_ir=compile_model_source(path.read_bytes(), '<bundled>').to_dict(); "
        "print(json.dumps([file_ir, memory_ir]))"
    )
    for model in sorted(fixtures.glob("*/model.py")):
        result = subprocess.run([sys.executable, "-I", "-c", runner, str(work), str(model)],
                                check=True, capture_output=True, text=True, timeout=60)
        actual = json.loads(result.stdout)
        expected = json.loads((references / f"{model.parent.name}.json").read_text(encoding="utf-8"))
        if actual != [expected, expected]:
            raise ValueError(f"portable Forge IR differs: {model.parent.name}")
        print(f"Portable Forge file and memory references match: {model.parent.name}", flush=True)
    shutil.rmtree(work)


def _source_bytes(source, row, cache):
    cached = cache / row["blob"]
    if cached.exists():
        data = cached.read_bytes()
        if len(data) == row["bytes"] and git_blob(data) == row["blob"]:
            return data
    url = f"https://raw.githubusercontent.com/{source['repo']}/{source['commit']}/{row['path']}"
    with urllib.request.urlopen(url, timeout=60) as response:
        data = response.read(row["bytes"] + 1)
    if len(data) != row["bytes"] or git_blob(data) != row["blob"]:
        raise ValueError(f"source mismatch: {url}")
    # Atomic publication even when multiple source paths share a blob.
    with tempfile.NamedTemporaryFile(dir=cache, delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(data)
    try:
        temporary.replace(cached)
    finally:
        temporary.unlink(missing_ok=True)
    return data


def _references(source, fixtures, output):
    output.mkdir()
    runner = (
        "import sys, json; from pathlib import Path; "
        "sys.path.insert(0, sys.argv[1]); "
        "from forge.forge import Forge; "
        "f=Forge(); ir=f.load_model(Path(sys.argv[2])); "
        "print(json.dumps(ir.to_dict())); f.close()"
    )
    for model in sorted(fixtures.glob("*/model.py")):
        result = subprocess.run([sys.executable, "-I", "-c", runner, str(source), str(model)],
                                check=True, capture_output=True, text=True, timeout=60)
        actual = json.loads(result.stdout)
        expected = yaml.safe_load(model.with_name("expected-ir.yml").read_text(encoding="utf-8"))
        # Preserve both original expected and independent output, and report
        # exact mismatch rather than silently normalizing semantic fields.
        (output / f"{model.parent.name}.json").write_text(json.dumps(actual, indent=2), encoding="utf-8")
        if actual != expected:
            raise ValueError(f"CPython IR differs from pinned expected: {model.parent.name}")
        print(f"CPython reference matches pinned expected: {model.parent.name}", flush=True)
