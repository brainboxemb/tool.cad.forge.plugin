import unittest
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from buildctl.runtime_sources import git_blob, prepare_fixture_cases, apply_portable_patches


class RuntimeSourceTests(unittest.TestCase):
    def test_git_blob_identity(self):
        self.assertEqual(git_blob(b""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
        self.assertEqual(git_blob(b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")

    def test_fixture_reference_stays_outside_guest(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            model = root / "fixtures" / "example_box" / "model.py"
            model.parent.mkdir(parents=True)
            model.write_bytes(b"length = 10\n")
            references = root / "reference-ir"
            references.mkdir()
            (references / "example_box.json").write_text('{"independent": 42}')
            target = root / "guest"
            target.mkdir()
            cases = root / "cases"
            prepare_fixture_cases(root / "fixtures", references, target, cases)
            guest = (target / "_forge_fixture_sources.py").read_text()
            namespace = {}
            exec(guest, namespace)
            self.assertEqual(namespace["SOURCES"], {"ir-example-box": b"length = 10\n"})
            self.assertNotIn("independent", guest)
            case = json.loads((cases / "ir-example-box.json").read_text())
            self.assertEqual(case["expect"]["reply"]["result"]["ir"], {"independent": 42})
            self.assertEqual(case["expect"]["reply"]["result"]["canonical_ir"], '{"independent":42}')

    def test_bundled_fixture_calls_public_source_api(self):
        import sys
        from types import ModuleType, SimpleNamespace
        from unittest.mock import patch
        from probe.src.fixture_probe import compile_fixture

        fixtures = ModuleType("_forge_fixture_sources")
        fixtures.SOURCES = {"ir-example-box": b"length = 10\n"}
        module = ModuleType("forge.forge")
        calls = []

        class FakeForge:
            def load_model(self, source, *, filename):
                calls.append((source, filename))
                return SimpleNamespace(to_dict=lambda: {"test": True})

        module.Forge = FakeForge
        with patch.dict(sys.modules, {"_forge_fixture_sources": fixtures, "forge.forge": module}):
            self.assertEqual(compile_fixture("ir-example-box"), '{"test":true}')
        self.assertEqual(calls, [(b"length = 10\n", "<bundled:ir-example-box>")])

    def test_exact_patches_reject_wrong_original(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            module = root / "module.py"
            module.write_bytes(b"value = 1\n")
            patch = root / "patch.json"
            patch.write_text(json.dumps([{"path": "module.py", "blob": git_blob(module.read_bytes()),
                                          "edits": [{"old": "value = 1", "new": "value = 2"}]}]))
            apply_portable_patches(root, patch, root / "evidence.json")
            self.assertEqual(module.read_bytes(), b"value = 2\n")
            with self.assertRaisesRegex(ValueError, "patch source mismatch"):
                apply_portable_patches(root, patch, root / "evidence.json")
