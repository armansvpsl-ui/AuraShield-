import tempfile
import unittest
from pathlib import Path
from tools.multiplatform_engine.auto_repair import propose_repair, repair


class AutoRepairTests(unittest.TestCase):
    def test_trailing_whitespace_and_final_newline(self):
        path = Path("sample.py")
        fixed, rules = propose_repair(path, b"print('ok')  ")
        self.assertEqual(fixed, b"print('ok')\n")
        self.assertIn("remove-trailing-whitespace", rules)
        self.assertIn("ensure-final-newline", rules)

    def test_valid_json_formatting_only(self):
        fixed, rules = propose_repair(Path("data.json"), b'{"a":1}')
        self.assertEqual(fixed, b'{\n  "a": 1\n}\n')
        self.assertIn("format-valid-json", rules)

    def test_invalid_json_is_not_rewritten(self):
        raw = b'{"a":'
        fixed, _ = propose_repair(Path("data.json"), raw)
        self.assertEqual(fixed, raw + b"\\n")

    def test_preview_does_not_change_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "app.py"
            p.write_bytes(b"print('ok')  ")
            report = repair(d)
            self.assertEqual(report["mode"], "PREVIEW")
            self.assertEqual(p.read_bytes(), b"print('ok')  ")

    def test_apply_creates_backup_and_changes_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "app.py"
            p.write_bytes(b"print('ok')  ")
            report = repair(d, apply=True)
            self.assertEqual(report["changes"][0]["status"], "APPLIED")
            self.assertEqual(p.read_bytes(), b"print('ok')\n")
            self.assertEqual((Path(d) / ".aurashield-repair-backups" / "app.py.bak").read_bytes(),
                             b"print('ok')  ")

    def test_existing_backup_prevents_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "app.py"
            p.write_bytes(b"print('ok')  ")
            backup = Path(d) / ".aurashield-repair-backups" / "app.py.bak"
            backup.parent.mkdir()
            backup.write_text("keep")
            report = repair(d, apply=True)
            self.assertEqual(report["changes"][0]["status"], "SKIPPED")
            self.assertEqual(backup.read_text(), "keep")
            self.assertEqual(p.read_bytes(), b"print('ok')  ")


if __name__ == "__main__":
    unittest.main()
