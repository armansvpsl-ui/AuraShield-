"""AuraShield Inspector MCP Server.

Local-first, read-only MCP adapter for the existing Turbo Inspector.
No project code is executed and no source files are modified.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from tools.devsphere_qa.turbo_inspector import VERSION as INSPECTOR_VERSION
from tools.devsphere_qa.turbo_inspector import inspect as turbo_inspect

_SERVER_NAME = "AuraShield High-Speed Intelligent Inspector"
_ADAPTER_VERSION = "1.0.2"
_last_report: dict[str, Any] | None = None


def _safe_project_path(configured_root: str | Path, relative_path: str = ".") -> Path:
    """Resolve a project path strictly beneath the configured workspace root."""
    root = Path(configured_root).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Configured workspace root is not a directory.")

    supplied = Path(relative_path)
    if supplied.is_absolute() or any(part == ".." for part in supplied.parts):
        raise ValueError("Only a relative path inside the configured workspace is allowed.")

    candidate = root
    for part in supplied.parts:
        if part in ("", "."):
            continue
        candidate = candidate / part
        if candidate.is_symlink():
            raise ValueError("Symlink paths are not allowed.")

    resolved = candidate.resolve(strict=True)
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError("Requested path escapes the configured workspace.") from exc

    if not resolved.is_dir():
        raise ValueError("Requested project path is not a directory.")
    return resolved


def _workspace_root() -> Path:
    configured = os.environ.get("AURASHIELD_INSPECTOR_ROOT")
    if not configured:
        raise RuntimeError(
            "Set AURASHIELD_INSPECTOR_ROOT to the local project workspace before starting the server."
        )
    return Path(configured).expanduser().resolve(strict=True)


def build_server():
    """Create the MCP server lazily so safety helpers remain testable without the SDK."""
    try:
        from mcp.server import MCPServer
    except ImportError as exc:
        raise RuntimeError(
            'MCP SDK missing. Install it with: pip install "mcp[cli]>=2,<3"'
        ) from exc

    server = MCPServer(_SERVER_NAME)

    @server.tool()
    def inspector_get_capabilities() -> dict[str, Any]:
        """Return supported inspection capabilities and safety boundaries."""
        return {
            "name": _SERVER_NAME,
            "adapter_version": _ADAPTER_VERSION,
            "inspector_version": INSPECTOR_VERSION,
            "tools": [
                "inspector_scan_project",
                "inspector_get_report",
                "inspector_get_capabilities",
            ],
            "inspection": "static source and configuration inspection",
            "read_only": True,
            "network_access_by_inspector": False,
            "executes_project_code": False,
            "modifies_project_files": False,
            "symlink_paths_rejected": True,
            "workspace_root_env": "AURASHIELD_INSPECTOR_ROOT",
            "limitations": [
                "Does not run project builds, scripts, or unit tests.",
                "Does not replace platform SDK validation or a dedicated SAST product.",
                "The current Turbo Inspector uses heuristic credential-pattern checks.",
                "Python AST, JSON, and XML are parsed locally; JavaScript/TypeScript, YAML, and Gradle are not compiler-validated.",
            ],
        }

    @server.tool()
    def inspector_scan_project(relative_path: str = ".") -> dict[str, Any]:
        """Run the existing read-only Turbo Inspector inside the configured workspace.

        relative_path must be a directory relative to AURASHIELD_INSPECTOR_ROOT.
        No cache or report file is written by this MCP tool.
        """
        global _last_report
        target = _safe_project_path(_workspace_root(), relative_path)
        report = turbo_inspect(target, cache_file=None)
        # Do not expose the host's absolute filesystem path to the model.
        report["root"] = relative_path
        _last_report = report
        return report

    @server.tool()
    def inspector_get_report() -> dict[str, Any]:
        """Return the most recent scan report from this server process."""
        if _last_report is None:
            return {"available": False, "message": "No scan has been run in this server process yet."}
        return {"available": True, "report": _last_report}

    return server


def main() -> None:
    transport = os.environ.get("AURASHIELD_MCP_TRANSPORT", "stdio").strip().lower()
    if transport not in {"stdio", "streamable-http"}:
        raise SystemExit("AURASHIELD_MCP_TRANSPORT must be 'stdio' or 'streamable-http'.")

    server = build_server()
    if transport == "stdio":
        server.run(transport="stdio")
        return

    # HTTP mode is intentionally loopback-only. Do not expose an unauthenticated
    # MCP endpoint to the public internet. Remote deployment needs an auth gateway.
    host = os.environ.get("AURASHIELD_MCP_HOST", "127.0.0.1")
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise SystemExit(
            "Public/non-loopback binding is blocked. Add a separately reviewed authentication gateway first."
        )
    port = int(os.environ.get("AURASHIELD_MCP_PORT", "8765"))
    if not 1 <= port <= 65535:
        raise SystemExit("AURASHIELD_MCP_PORT must be between 1 and 65535.")
    server.run(transport="streamable-http", host=host, port=port)


if __name__ == "__main__":
    main()
