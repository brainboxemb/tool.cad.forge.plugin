import unittest

from buildctl.runtime_sources import git_blob


class RuntimeSourceTests(unittest.TestCase):
    def test_git_blob_identity(self):
        self.assertEqual(git_blob(b""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
        self.assertEqual(git_blob(b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")
