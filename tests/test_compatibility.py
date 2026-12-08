import tempfile
import unittest
from pathlib import Path

from tools.devsphere_qa.compatibility import inspect_with_legacy_profile


class CompatibilityBridgeTests(unittest.TestCase):
    def test_combines_legacy_structure_and_turbo_static_scan(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            required = (
                "README.md", ".circleci/config.yml",
                "apps/android-native/settings.gradle.kts",
                "apps/android-native/app/build.gradle.kts",
                "apps/ios-native/Package.swift",
                "apps/ios-native/AuraShieldDevSphere.xcodeproj/project.pbxproj",
                "apps/web-preview/worker.js",
                "supabase/functions/devsphere-api/index.ts",
                "docs/CI-STATUS.md",
            )
            for rel in required:
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("One Platform. Every App. Every Website. Every Idea.\n", encoding="utf-8")
            result = inspect_with_legacy_profile(root, workers=2)
            self.assertEqual(result["legacy_devsphere_audit"]["status"], "PASS")
            self.assertIn("high_speed_inspector", result)
            self.assertFalse(result["source_modified"])

    def test_legacy_missing_file_is_not_hidden_by_turbo_pass(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "README.md").write_text("One Platform. Every App. Every Website. Every Idea.\n", encoding="utf-8")
            result = inspect_with_legacy_profile(root, workers=1)
            self.assertEqual(result["status"], "FAIL")
            self.assertEqual(result["legacy_devsphere_audit"]["status"], "FAIL")


if __name__ == "__main__":
    unittest.main(verbosity=2)
