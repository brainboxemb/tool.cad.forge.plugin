import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from buildctl.assets import digest
from buildctl.controller import Build
from buildctl.plan import load_config


class ReuseTests(unittest.TestCase):
    def test_reject_modified_artifact_and_source(self):
        config = load_config(Path("build.yml"))
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in ("build.yml", "rust-toolchain.toml", "plugin/Cargo.toml",
                         "plugin/Cargo.lock"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(name)
            build = Build(root, config, [], True)
            build.archive.write_bytes(b"package")
            build.evidence.write_text(json.dumps({"source": build._fingerprint(),
                                                  "sha256": digest(build.archive)}))
            build._verify_package()
            build.archive.write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError, "stale"):
                build._verify_package()
            build.archive.write_bytes(b"package")
            (root / "plugin/Cargo.toml").write_text("changed")
            with self.assertRaisesRegex(ValueError, "stale"):
                build._verify_package()
