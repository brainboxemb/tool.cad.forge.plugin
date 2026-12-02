import unittest

from buildctl.probe_sources import patch_ahash_manifest
from buildctl.python_probe import validate_native_lock


class ProbeSourceTests(unittest.TestCase):
    def test_patch_only_default_feature(self):
        manifest = '''[package]
name = "ahash"
version = "0.8.15"
[features]
default = [
  "std",
  "runtime-rng",
]
runtime-rng = ["getrandom"]
compile-time-rng = ["const-random"]
'''
        changed = patch_ahash_manifest(manifest)
        self.assertIn('default = ["std", "compile-time-rng"]', changed)
        self.assertIn('runtime-rng = ["getrandom"]', changed)

    def test_unexpected_manifest_rejected(self):
        manifest = '''[package]
name = "ahash"
version = "0.8.15"
[features]
default = ["std"]
'''
        with self.assertRaisesRegex(ValueError, "default features"):
            patch_ahash_manifest(manifest)

    def test_native_bigint_lock_matches_qualified_vm(self):
        lock = {"package": [{"name": "malachite-bigint", "version": "0.9.2"},
                            {"name": "pymath", "version": "0.2.0"}]}
        validate_native_lock(lock)
        lock["package"].append({"name": "malachite-bigint", "version": "0.14.0"})
        with self.assertRaisesRegex(ValueError, "incompatible native BigInt"):
            validate_native_lock(lock)

    def test_native_lock_rejects_unexpected_pymath(self):
        lock = {"package": [{"name": "malachite-bigint", "version": "0.9.2"},
                            {"name": "pymath", "version": "0.3.0"}]}
        with self.assertRaisesRegex(ValueError, "unexpected native pymath"):
            validate_native_lock(lock)
