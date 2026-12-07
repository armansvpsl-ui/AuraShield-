"""Synthetic load tests for Turbo Inspector; no project source is modified."""
import tempfile
import unittest
from pathlib import Path

from tools.devsphere_qa.turbo_inspector import inspect


class TurboInspectorStressTests(unittest.TestCase):
    def test_parallel_workers_scan_large_synthetic_tree_read_only(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            expected = {}
            for index in range(300):
                folder = root / f"module_{index % 12:02d}"
                folder.mkdir(exist_ok=True)
                path = folder / f"source_{index:03d}.py"
                payload = (
                    f'"""Synthetic module {index}."""\n'
                    f"VALUE_{index} = {index}\n"
                    "def calculate(value):\n"
                    "    return value * 2\n"
                )
                path.write_text(payload, encoding="utf-8")
                expected[path.relative_to(root).as_posix()] = payload.encode("utf-8")

            for workers in (1, 4, 8):
                with self.subTest(workers=workers):
                    result = inspect(root, workers=workers)
                    summary = result["summary"]
                    self.assertEqual(result["status"], "PASS")
                    self.assertEqual(summary["files_discovered"], 300)
                    self.assertEqual(summary["files_scanned"], 300)
                    self.assertEqual(summary["files_from_cache"], 0)
                    self.assertEqual(summary["workers"], workers)
                    self.assertEqual(result["findings"], [])

            actual = {
                path.relative_to(root).as_posix(): path.read_bytes()
                for path in root.rglob("*.py")
            }
            self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main(verbosity=2)
