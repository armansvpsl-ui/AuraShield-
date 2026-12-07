import tempfile, unittest
from pathlib import Path
from tools.pipeline_inspector.advanced_inspector import inspect_runner_config, audit_yaml

class AdvancedInspectorTests(unittest.TestCase):
    def test_detects_privileged_and_socket(self):
        raw='[[runners]]\nname="r"\ntoken="secret-value"\nexecutor="docker"\n[runners.docker]\nimage="python:3.12"\nprivileged=true\nvolumes=["/var/run/docker.sock:/var/run/docker.sock"]\n'
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"config.toml"; p.write_text(raw); result=inspect_runner_config(str(p))
        self.assertEqual(len(result["findings"]),2)
        self.assertNotIn("secret-value",str(result))
    def test_missing_runner_config(self):
        self.assertEqual(inspect_runner_config("/missing/no-config.toml")["status"],"NOT_FOUND")
    def test_yaml_security_heuristics(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"ci.yml"; p.write_text("on: pull_request_target\nprivileged: true\n")
            findings=audit_yaml(str(p))["findings"]
        self.assertEqual(len(findings),2)

if __name__=="__main__": unittest.main()
