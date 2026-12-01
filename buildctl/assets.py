"""Download pinned tools into a local cache."""
import hashlib
import shutil
import stat
import tarfile
import time
import urllib.request
import zipfile


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def acquire(asset, cache, executable, timings=None):
    start = time.monotonic()
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / asset["name"]
    hit = archive.exists() and digest(archive) == asset["sha256"]
    if not hit:
        archive.unlink(missing_ok=True)
        temporary = archive.with_suffix(archive.suffix + ".part")
        try:
            with urllib.request.urlopen(asset["url"], timeout=120) as source, temporary.open("wb") as target:
                shutil.copyfileobj(source, target)
            if digest(temporary) != asset["sha256"]:
                raise ValueError(f"checksum mismatch: {asset['name']}")
            temporary.replace(archive)
        finally:
            temporary.unlink(missing_ok=True)
    if timings is not None:
        timings.append({"name": "download", "asset": asset["name"], "cache_hit": hit,
                        "seconds": round(time.monotonic() - start, 3)})
    start = time.monotonic()
    # Extract the pinned archive on each run; cache only verified downloads.
    root = cache / asset["sha256"]
    if root.exists():
        shutil.rmtree(root)
    root.mkdir()
    if archive.name.endswith(".zip"):
        with zipfile.ZipFile(archive) as package:
            for member in package.infolist():
                destination = (root / member.filename).resolve()
                if not destination.is_relative_to(root.resolve()) or stat.S_ISLNK(member.external_attr >> 16):
                    raise ValueError("unsafe ZIP member")
            package.extractall(root)
    else:
        with tarfile.open(archive) as package:
            package.extractall(root, filter="data")
    matches = [path for path in root.rglob(executable) if path.is_file()]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one {executable}, found {matches}")
    matches[0].chmod(matches[0].stat().st_mode | stat.S_IXUSR)
    if timings is not None:
        timings.append({"name": "extract", "asset": asset["name"],
                        "seconds": round(time.monotonic() - start, 3)})
    return matches[0]
