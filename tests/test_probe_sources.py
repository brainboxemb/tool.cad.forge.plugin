import unittest

from buildctl.probe_sources import patch_ahash_manifest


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
