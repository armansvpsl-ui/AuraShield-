import tempfile
import unittest
from pathlib import Path

from tools.devsphere_qa.audit import audit


class AuditTests(unittest.TestCase):
    def make_repo(self, root: Path) -> None:
        for rel in (
            "README.md", ".circleci/config.yml",
            "apps/android-native/settings.gradle.kts",
            "apps/android-native/app/build.gradle.kts",
            "apps/ios-native/Package.swift",
            "apps/ios-native/AuraShieldDevSphere.xcodeproj/project.pbxproj",
            "apps/web-preview/worker.js",
            "supabase/functions/devsphere-api/index.ts",
            "docs/CI-STATUS.md",
        ):
            target = root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("One Platform. Every App. Every Website. Every Idea.\n", encoding="utf-8")

    def test_complete_repository_passes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_repo(root)
            result = audit(root)
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(result["summary"]["ERROR"], 0)

    def test_missing_required_file_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_repo(root)
            (root / "apps/web-preview/worker.js").unlink()
            result = audit(root)
            self.assertEqual(result["status"], "FAIL")
            self.assertIn("MISSING_REQUIRED_FILE", {x["code"] for x in result["findings"]})

    def test_high_confidence_token_pattern_is_reported_without_value(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_repo(root)
            secret = "ghp_" + "A" * 36
            (root / "sample.py").write_text("TOKEN = '" + secret + "'\n", encoding="utf-8")
            result = audit(root)
            self.assertEqual(result["status"], "FAIL")
            finding = next(x for x in result["findings"] if x["code"] == "GITHUB_TOKEN")
            self.assertEqual(finding["path"], "sample.py")
            self.assertNotIn(secret, str(result))

    def test_source_tree_is_not_modified(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_repo(root)
            before = (root / "README.md").read_bytes()
            audit(root)
            self.assertEqual((root / "README.md").read_bytes(), before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
