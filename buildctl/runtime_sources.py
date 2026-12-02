"""Prepare pinned Python modules for an experimental, offline guest."""
import ast
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import urllib.request


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def prepare(build, stage):
    root = build.root
    manifest = json.loads((root / build.runtime_config["sources"]).read_text(encoding="utf-8"))
    target = root / "probe/src/runtime_lib"
    if target.exists():
        shutil.rmtree(target)
    target.mkdir()
    cache = build.cache / "python-sources"
    cache.mkdir(parents=True, exist_ok=True)
    records = [(group, row) for group in ("stdlib", "forge") for row in manifest[group]["files"]]

    def fetch(item):
        group, row = item
        source = manifest[group]
        dest = target / row["target"]
        if not dest.resolve().is_relative_to(target.resolve()):
            raise ValueError("invalid source destination")
        cached = cache / row["blob"]
        if not cached.exists() or git_blob(cached.read_bytes()) != row["blob"]:
            url = f"https://raw.githubusercontent.com/{source['repo']}/{source['commit']}/{row['path']}"
            with urllib.request.urlopen(url, timeout=60) as response:
                data = response.read(row["bytes"] + 1)
            if len(data) != row["bytes"] or git_blob(data) != row["blob"]:
                raise ValueError(f"source mismatch: {url}")
            cached.write_bytes(data)
        data = cached.read_bytes()
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        # Parse Forge's original code using build-time CPython; stdlib belongs
        # to the interpreter version and can contain newer Python syntax.
        imports = []
        if group == "forge":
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
    print(f"Frozen source inventory: {len(stdlib := manifest['stdlib']['files'])} stdlib files; "
          f"{len(manifest['forge']['files'])} Forge files", flush=True)
