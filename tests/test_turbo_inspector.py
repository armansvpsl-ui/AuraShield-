import json
import plistlib
import shutil
import tempfile
import unittest
from pathlib import Path
from tools.devsphere_qa.turbo_inspector import inspect

class TurboInspectorTests(unittest.TestCase):
    def make_project(self, root):
        (root / "app").mkdir()
        (root / "app" / "main.py").write_text("print('safe')\n", encoding="utf-8")
        (root / "package.json").write_text('{"name":"demo"}\n', encoding="utf-8")
        (root / "android").mkdir()
        (root / "android" / "build.gradle.kts").write_text("plugins {}\n", encoding="utf-8")

    def test_detects_platform_markers(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); self.make_project(root)
            result = inspect(root, workers=2)
            self.assertIn("Web", result["platforms_detected"])
            self.assertIn("Android", result["platforms_detected"])
            self.assertEqual(result["status"], "PASS")

    def test_parallel_scan_reports_secret_without_value(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); self.make_project(root)
            secret = "ghp_" + "A" * 36
            (root / "app" / "config.py").write_text("TOKEN='" + secret + "'\n", encoding="utf-8")
            result = inspect(root, workers=3)
            self.assertEqual(result["status"], "FAIL")
            self.assertIn("GITHUB_TOKEN", {f["code"] for f in result["findings"]})
            self.assertNotIn(secret, json.dumps(result))

    def test_scans_env_and_credential_files_without_exposing_values(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); self.make_project(root)
            gitlab_secret = "glpat-" + "B" * 24
            github_secret = "ghp_" + "C" * 36
            private_key_header = "-----BEGIN " + "OPENSSH PRIVATE KEY-----"
            private_key = private_key_header + "\nexample-key-material\n"
            (root / ".env.local").write_text("GITLAB_TOKEN=" + gitlab_secret + "\n", encoding="utf-8")
            (root / ".npmrc").write_text("//registry.npmjs.org/:_authToken=" + github_secret + "\n", encoding="utf-8")
            (root / "id_ed25519").write_text(private_key, encoding="utf-8")
            result = inspect(root, workers=3)
            self.assertEqual(result["status"], "FAIL")
            self.assertEqual(
                {(finding["code"], finding["path"]) for finding in result["findings"]},
                {
                    ("GITLAB_TOKEN", ".env.local"),
                    ("GITHUB_TOKEN", ".npmrc"),
                    ("PRIVATE_KEY_BLOCK", "id_ed25519"),
                },
            )
            rendered = json.dumps(result)
            for secret in (gitlab_secret, github_secret, "example-key-material"):
                self.assertNotIn(secret, rendered)

    def test_cache_reuses_unchanged_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); self.make_project(root)
            cache = root.parent / (root.name + "-cache.json")
            first = inspect(root, cache_file=cache)
            second = inspect(root, cache_file=cache)
            self.assertGreater(first["summary"]["files_scanned"], 0)
            self.assertGreater(second["summary"]["files_from_cache"], 0)
            cache.unlink(missing_ok=True)

    def test_cache_rechecks_content_when_size_and_mtime_are_unchanged(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_project(root)
            target = root / "app" / "config.py"
            target.write_text("TOKEN='" + "X" * 40 + "'\n", encoding="utf-8")
            cache = root.parent / (root.name + "-cache.json")
            inspect(root, cache_file=cache)
            original_stat = target.stat()
            secret = "ghp_" + "A" * 36
            target.write_text("TOKEN='" + secret + "'\n", encoding="utf-8")
            import os
            os.utime(target, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))
            result = inspect(root, cache_file=cache)
            self.assertIn("GITHUB_TOKEN", {f["code"] for f in result["findings"]})
            self.assertNotIn(secret, json.dumps(result))
            cache.unlink(missing_ok=True)

    def test_reports_invalid_javascript_syntax_without_execution(self):
        if not shutil.which("node"):
            self.skipTest("Node.js is not installed")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_project(root)
            (root / "app" / "broken.js").write_text("const = ;\n", encoding="utf-8")
            result = inspect(root, workers=2)
            matches = [f for f in result["findings"] if f["code"] == "JAVASCRIPT_SYNTAX_ERROR"]
            self.assertEqual(len(matches), 1)
            self.assertEqual(matches[0]["path"], "app/broken.js")
            self.assertEqual(matches[0]["severity"], "ERROR")

    def test_javascript_parser_does_not_execute_source(self):
        if not shutil.which("node"):
            self.skipTest("Node.js is not installed")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_project(root)
            (root / "app" / "side_effect.js").write_text('throw new Error("must not execute");\n', encoding="utf-8")
            result = inspect(root, workers=2)
            self.assertEqual(result["status"], "PASS")
            self.assertNotIn("JAVASCRIPT_SYNTAX_ERROR", {f["code"] for f in result["findings"]})

    def test_reports_javascript_parser_unavailable_as_warning(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_project(root)
            (root / "app" / "main.js").write_text("const value = 1;\n", encoding="utf-8")
            with patch("tools.devsphere_qa.turbo_inspector.shutil.which", return_value=None):
                result = inspect(root, workers=2)
            self.assertEqual(result["status"], "WARN")
            self.assertIn("JAVASCRIPT_VALIDATION_UNAVAILABLE", {f["code"] for f in result["findings"]})

    def test_reports_python_syntax_errors_without_execution(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_project(root)
            (root / "app" / "broken.py").write_text("def broken(:\n    pass\n", encoding="utf-8")
            result = inspect(root, workers=2)
            matches = [f for f in result["findings"] if f["code"] == "PYTHON_SYNTAX_ERROR"]
            self.assertEqual(len(matches), 1)
            self.assertEqual(matches[0]["path"], "app/broken.py")
            self.assertEqual(matches[0]["severity"], "ERROR")
            self.assertEqual(result["status"], "FAIL")

    def test_reports_invalid_json_configuration(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_project(root)
            (root / "broken.json").write_text('{"name": }', encoding="utf-8")
            result = inspect(root, workers=2)
            matches = [f for f in result["findings"] if f["code"] == "JSON_SYNTAX_ERROR"]
            self.assertEqual(len(matches), 1)
            self.assertEqual(matches[0]["path"], "broken.json")
            self.assertEqual(matches[0]["severity"], "ERROR")

    def test_reports_invalid_android_manifest_xml(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_project(root)
            manifest = root / "android" / "AndroidManifest.xml"
            manifest.write_text("<manifest><application></manifest>", encoding="utf-8")
            result = inspect(root, workers=2)
            matches = [f for f in result["findings"] if f["code"] == "XML_SYNTAX_ERROR"]
            self.assertEqual(len(matches), 1)
            self.assertEqual(matches[0]["path"], "android/AndroidManifest.xml")
            self.assertEqual(matches[0]["severity"], "ERROR")

    def test_flags_risky_android_and_gradle_configuration(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_project(root)
            manifest = root / "android" / "AndroidManifest.xml"
            manifest.write_text(
                '<manifest xmlns:android="http://schemas.android.com/apk/res/android">'
                '<application android:usesCleartextTraffic="true" android:debuggable="true" />'
                '</manifest>',
                encoding="utf-8",
            )
            gradle = root / "android" / "build.gradle.kts"
            gradle.write_text(
                'dependencies { implementation("org.example:sample:1.+") }\n'
                'repositories { maven { url = "http://repo.example.org" } }\n',
                encoding="utf-8",
            )
            result = inspect(root, workers=2)
            codes = {f["code"] for f in result["findings"]}
            self.assertTrue({
                "ANDROID_CLEARTEXT_TRAFFIC_ENABLED",
                "ANDROID_DEBUGGABLE_ENABLED",
                "GRADLE_DYNAMIC_VERSION",
                "GRADLE_INSECURE_REPOSITORY",
            }.issubset(codes))
            self.assertEqual(result["status"], "WARN")

    def test_reports_invalid_android_manifest_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_project(root)
            (root / "android" / "AndroidManifest.xml").write_text("<application />", encoding="utf-8")
            result = inspect(root, workers=2)
            matches = [f for f in result["findings"] if f["code"] == "ANDROID_MANIFEST_ROOT_INVALID"]
            self.assertEqual(len(matches), 1)
            self.assertEqual(matches[0]["severity"], "ERROR")

    def test_reports_invalid_ios_plist_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_project(root)
            (root / "Info.plist").write_text("<dict />", encoding="utf-8")
            result = inspect(root, workers=2)
            matches = [f for f in result["findings"] if f["code"] == "IOS_PLIST_ROOT_INVALID"]
            self.assertEqual(len(matches), 1)
            self.assertEqual(matches[0]["severity"], "ERROR")

    def test_accepts_binary_ios_info_plist(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_project(root)
            (root / "Info.plist").write_bytes(plistlib.dumps({"CFBundleName": "AuraShield"}))
            result = inspect(root, workers=2)
            self.assertNotIn("IOS_PLIST_SYNTAX_ERROR", {f["code"] for f in result["findings"]})
            self.assertNotIn("IOS_PLIST_ROOT_INVALID", {f["code"] for f in result["findings"]})

    def test_reports_malformed_binary_ios_info_plist(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_project(root)
            (root / "Info.plist").write_bytes(b"bplist00invalid")
            result = inspect(root, workers=2)
            matches = [f for f in result["findings"] if f["code"] == "IOS_PLIST_SYNTAX_ERROR"]
            self.assertEqual(len(matches), 1)
            self.assertEqual(matches[0]["severity"], "ERROR")

    def test_source_tree_is_read_only_without_explicit_outputs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); self.make_project(root)
            before = {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            inspect(root)
            after = {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            self.assertEqual(before, after)

    def test_symlink_files_are_skipped(self):
        with tempfile.TemporaryDirectory() as temp, tempfile.TemporaryDirectory() as outside:
            root, external = Path(temp), Path(outside); self.make_project(root)
            secret = external / "secret.py"
            secret.write_text("TOKEN='ghp_" + "A" * 36 + "'\n", encoding="utf-8")
            try:
                (root / "linked.py").symlink_to(secret)
            except (OSError, NotImplementedError):
                self.skipTest("Symlinks unavailable")
            result = inspect(root)
            self.assertNotIn("GITHUB_TOKEN", {f["code"] for f in result["findings"]})


    def test_detects_additional_provider_credentials_without_exposing_values(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_project(root)
            values = {
                "AWS_SECRET_KEY": "A" * 40,
                "SLACK_TOKEN": "xoxb-" + "B" * 24,
                "STRIPE_SECRET": "sk_live_" + "C" * 24,
                "GOOGLE_API_KEY": "AIza" + "D" * 35,
            }
            source = "\n".join(
                [
                    "aws_secret_access_key=" + values["AWS_SECRET_KEY"],
                    "SLACK_TOKEN=" + values["SLACK_TOKEN"],
                    "STRIPE_SECRET=" + values["STRIPE_SECRET"],
                    "GOOGLE_API_KEY=" + values["GOOGLE_API_KEY"],
                ]
            )
            (root / "app" / "provider_config.py").write_text(source + "\n", encoding="utf-8")
            result = inspect(root, workers=2)
            found = {finding["code"] for finding in result["findings"]}
            self.assertTrue(
                {"AWS_SECRET_KEY", "SLACK_TOKEN", "STRIPE_SECRET", "GOOGLE_API_KEY"}.issubset(found)
            )
            rendered = json.dumps(result)
            for value in values.values():
                self.assertNotIn(value, rendered)

if __name__ == "__main__":
    unittest.main(verbosity=2)
