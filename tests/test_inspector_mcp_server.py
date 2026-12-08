import asyncio
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mcp import Client

from tools.devsphere_qa import mcp_server
from tools.devsphere_qa.turbo_inspector import VERSION as INSPECTOR_VERSION


class InspectorMCPPathSafetyTests(unittest.TestCase):
    def test_accepts_workspace_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(mcp_server._safe_project_path(root, "."), root.resolve())

    def test_accepts_nested_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            nested = root / "src"
            nested.mkdir()
            self.assertEqual(mcp_server._safe_project_path(root, "src"), nested.resolve())

    def test_rejects_parent_traversal(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                mcp_server._safe_project_path(temp, "../")

    def test_rejects_absolute_path(self):
        with tempfile.TemporaryDirectory() as temp, tempfile.TemporaryDirectory() as outside:
            with self.assertRaises(ValueError):
                mcp_server._safe_project_path(temp, outside)

    def test_rejects_symlink_directory(self):
        with tempfile.TemporaryDirectory() as temp, tempfile.TemporaryDirectory() as outside:
            root = Path(temp)
            try:
                (root / "external").symlink_to(Path(outside), target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("Symlinks unavailable on this platform")
            with self.assertRaises(ValueError):
                mcp_server._safe_project_path(root, "external")


class InspectorMCPClientIntegrationTests(unittest.TestCase):
    def test_client_handshake_and_tool_registration(self):
        async def exercise():
            server = mcp_server.build_server()
            async with Client(server) as client:
                result = await client.list_tools()
                names = {tool.name for tool in result.tools}
                self.assertEqual(
                    names,
                    {
                        "inspector_get_capabilities",
                        "inspector_scan_project",
                        "inspector_get_report",
                    },
                )
                capabilities = await client.call_tool("inspector_get_capabilities", {})
                self.assertFalse(capabilities.is_error)
                payload = capabilities.structured_content
                self.assertTrue(payload["read_only"])
                self.assertFalse(payload["executes_project_code"])
                self.assertFalse(payload["modifies_project_files"])
                self.assertEqual(payload["adapter_version"], mcp_server._ADAPTER_VERSION)
                self.assertEqual(payload["inspector_version"], INSPECTOR_VERSION)

        asyncio.run(exercise())

    def test_scan_and_report_round_trip_is_read_only(self):
        async def exercise(workspace: Path):
            source = workspace / "sample.py"
            original = 'print("static inspection only")\n'
            source.write_text(original, encoding="utf-8")
            mcp_server._last_report = None
            with patch.dict(os.environ, {"AURASHIELD_INSPECTOR_ROOT": str(workspace)}):
                server = mcp_server.build_server()
                async with Client(server) as client:
                    scan = await client.call_tool(
                        "inspector_scan_project", {"relative_path": "."}
                    )
                    self.assertFalse(scan.is_error)
                    report = scan.structured_content
                    self.assertEqual(report["root"], ".")
                    self.assertIn("summary", report)
                    self.assertIn("findings", report)

                    latest = await client.call_tool("inspector_get_report", {})
                    self.assertFalse(latest.is_error)
                    latest_payload = latest.structured_content
                    self.assertTrue(latest_payload["available"])
                    self.assertEqual(latest_payload["report"]["root"], ".")
                    self.assertEqual(source.read_text(encoding="utf-8"), original)

        with tempfile.TemporaryDirectory() as temp:
            asyncio.run(exercise(Path(temp)))

    def test_report_is_unavailable_before_first_scan(self):
        async def exercise():
            mcp_server._last_report = None
            server = mcp_server.build_server()
            async with Client(server) as client:
                result = await client.call_tool("inspector_get_report", {})
                self.assertFalse(result.is_error)
                payload = result.structured_content
                self.assertFalse(payload["available"])

        asyncio.run(exercise())


if __name__ == "__main__":
    unittest.main(verbosity=2)
