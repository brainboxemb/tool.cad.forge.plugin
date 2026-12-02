import unittest

from buildctl.plan import resolve


class PlanTests(unittest.TestCase):
    def test_dependency_deduplication(self):
        graph = {"a": {"needs": []}, "b": {"needs": ["a"]}, "c": {"needs": ["a", "b"]}}
        self.assertEqual(resolve(graph, ["c", "b"]), ["a", "b", "c"])

    def test_cycle(self):
        with self.assertRaisesRegex(ValueError, "cycle"):
            resolve({"a": {"needs": ["b"]}, "b": {"needs": ["a"]}}, ["a"])

    def test_unknown(self):
        with self.assertRaisesRegex(ValueError, "unknown"):
            resolve({"a": {"needs": ["x"]}}, ["a"])

    def test_empty_selection(self):
        self.assertEqual(resolve({"a": {"needs": []}}, []), [])

    def test_real_config(self):
        from pathlib import Path
        from buildctl.plan import load_config
        config = load_config(Path("build.yml"))
        self.assertEqual(config["cases"]["all"], ["version", "box", "invalid", "rollback"])
        self.assertEqual(resolve(config["actions"], ["host-test"]),
                         ["validate", "build", "componentize", "package", "host-check", "host-test"])

    def test_native_runtime_host_profile_does_not_build(self):
        from pathlib import Path
        from buildctl.plan import load_config
        config = load_config(Path("build.yml"))
        self.assertEqual(resolve(config["actions"], config["profiles"]["runtime-native-host"]["actions"]),
                         ["validate", "runtime-native-host"])
        self.assertEqual(config["profiles"]["runtime-qualify"]["platforms"], ["linux", "windows", "macos"])
