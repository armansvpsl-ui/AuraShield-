import tempfile
import unittest
from pathlib import Path

from tools.devsphere_qa.mcp_server import _safe_project_path


class InspectorMCPPathSafetyTests(unittest.TestCase):
    def test_accepts_workspace_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(_safe_project_path(root, "."), root.resolve())

    def test_accepts_nested_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            nested = root / "src"
            nested.mkdir()
            self.assertEqual(_safe_project_path(root, "src"), nested.resolve())

    def test_rejects_parent_traversal(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                _safe_project_path(temp, "../")

    def test_rejects_absolute_path(self):
        with tempfile.TemporaryDirectory() as temp, tempfile.TemporaryDirectory() as outside:
            with self.assertRaises(ValueError):
                _safe_project_path(temp, outside)

    def test_rejects_symlink_directory(self):
        with tempfile.TemporaryDirectory() as temp, tempfile.TemporaryDirectory() as outside:
            root = Path(temp)
            try:
                (root / "external").symlink_to(Path(outside), target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("Symlinks unavailable on this platform")
            with self.assertRaises(ValueError):
                _safe_project_path(root, "external")


if __name__ == "__main__":
    unittest.main(verbosity=2)
