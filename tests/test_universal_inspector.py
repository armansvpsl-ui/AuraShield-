import tempfile
import unittest
from pathlib import Path
from tools.multiplatform_engine.universal_inspector import inspect_project

class UniversalInspectorTests(unittest.TestCase):
    def test_detects_common_manifests_and_ci(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pyproject.toml").write_text("[project]\nname='demo'\n")
            (root / "package.json").write_text("{}")
            (root / ".gitlab-ci.yml").write_text("stages: [test]\n")
            report = inspect_project(root)
            self.assertIn("Python", report["detected_technologies"])
            self.assertIn("Node.js", report["detected_technologies"])
            self.assertTrue(report["ci_and_container"]["gitlab_ci"])
            self.assertEqual(report["mode"], "READ_ONLY")

    def test_flags_secret_without_exposing_value(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text('API_KEY = "abcdefghijklmnop-secret-value"\n')
            report = inspect_project(root)
            self.assertTrue(any(x["rule"] == "hardcoded-token-assignment" for x in report["security_findings"]))
            self.assertNotIn("abcdefghijklmnop-secret-value", str(report))

    def test_ignores_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outside = root.parent / (root.name + "-outside.py")
            outside.write_text('API_KEY="abcdefghijklmnop-secret-value"')
            try:
                (root / "linked.py").symlink_to(outside)
                report = inspect_project(root)
                self.assertEqual(report["security_findings"], [])
            finally:
                outside.unlink(missing_ok=True)

    def test_missing_directory_fails(self):
        with self.assertRaises(NotADirectoryError):
            inspect_project("/path/that/does/not/exist/aurashield")

if __name__ == "__main__":
    unittest.main()
