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
