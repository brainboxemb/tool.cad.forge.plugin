"""Prepare pinned, explicitly modified dependencies for the fixed-source probe."""
import re
import shutil
import tarfile
import tomllib
import urllib.request

from buildctl.assets import digest


def patch_ahash_manifest(source):
    """Select the upstream compile-time RNG feature, not simulated OS entropy."""
    before = tomllib.loads(source)
    if before["package"]["name"] != "ahash" or before["package"]["version"] != "0.8.15":
        raise ValueError("unexpected aHash package")
    if before["features"]["default"] != ["std", "runtime-rng"]:
        raise ValueError("unexpected aHash default features")
    updated, count = re.subn(
        r'(?m)^default\s*=\s*\[[^\]]*\]',
        'default = ["std", "compile-time-rng"]', source, count=1)
    before["features"]["default"] = ["std", "compile-time-rng"]
    if count != 1 or tomllib.loads(updated) != before:
        raise ValueError("aHash patch changed unexpected manifest data")
    return updated


def prepare_ahash(asset, cache):
    """Verify the published crate, extract it, and patch exactly one feature."""
    version = asset["version"]
    if version != "0.8.15":
        raise ValueError("unexpected aHash version")
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / f"ahash-{version}.crate"
    if not archive.exists() or digest(archive) != asset["sha256"]:
        temporary = archive.with_suffix(".part")
        try:
            with urllib.request.urlopen(asset["url"], timeout=120) as source, temporary.open("wb") as target:
                shutil.copyfileobj(source, target)
            if digest(temporary) != asset["sha256"]:
                raise ValueError("aHash source checksum mismatch")
            temporary.replace(archive)
        finally:
            temporary.unlink(missing_ok=True)
    destination = cache / "ahash-probe"
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir()
    with tarfile.open(archive, "r:gz") as source:
        source.extractall(destination, filter="data")
    manifest = destination / f"ahash-{version}" / "Cargo.toml"
    original = manifest.read_text(encoding="utf-8")
    manifest.write_text(patch_ahash_manifest(original), encoding="utf-8")
