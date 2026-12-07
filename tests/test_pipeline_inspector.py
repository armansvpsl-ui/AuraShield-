import unittest
from unittest.mock import patch

from tools.pipeline_inspector.pipeline_inspector import inspect_pipeline


class PipelineInspectorTests(unittest.TestCase):
    @patch("tools.pipeline_inspector.pipeline_inspector.get_json")
    def test_failed_run_reports_failed_job(self, mock_get_json):
        mock_get_json.side_effect = [
            {"workflow_runs": [{
                "id": 42, "name": "CI", "head_branch": "qa",
                "status": "completed", "conclusion": "failure",
                "html_url": "https://github.com/example/repo/actions/runs/42",
            }]},
            {"jobs": [{
                "name": "unit-tests", "conclusion": "failure",
                "html_url": "https://github.com/example/repo/actions/runs/42/job/7",
            }]},
        ]
        report = inspect_pipeline("example/repo", branch="qa")
        self.assertEqual(report["overall"], "FAIL")
        self.assertEqual(report["runs"][0]["failed_jobs"][0]["name"], "unit-tests")
        self.assertTrue(report["read_only"])

    @patch("tools.pipeline_inspector.pipeline_inspector.get_json")
    def test_successful_run_passes(self, mock_get_json):
        mock_get_json.side_effect = [
            {"workflow_runs": [{
                "id": 8, "status": "completed", "conclusion": "success",
                "head_branch": "main",
            }]},
            {"jobs": [{"name": "tests", "conclusion": "success"}]},
        ]
        report = inspect_pipeline("example/repo")
        self.assertEqual(report["overall"], "PASS")

    @patch("tools.pipeline_inspector.pipeline_inspector.get_json")
    def test_empty_runs_report_no_runs(self, mock_get_json):
        mock_get_json.return_value = {"workflow_runs": []}
        report = inspect_pipeline("example/repo")
        self.assertEqual(report["overall"], "NO_RUNS")
        self.assertEqual(report["runs_checked"], 0)

    def test_invalid_repository_is_rejected(self):
        with self.assertRaises(ValueError):
            inspect_pipeline("not-a-repository")


if __name__ == "__main__":
    unittest.main()
