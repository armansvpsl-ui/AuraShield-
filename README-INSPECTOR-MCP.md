# AuraShield Inspector MCP Server

A separate MCP adapter for the existing AuraShield High-Speed Intelligent Inspector.
It does not replace or modify the Inspector engine.

## Safety defaults

- Read-only inspection only.
- Project code, build scripts, and tests are never executed.
- No network calls are made by the Inspector scan.
- No report or cache files are written by the MCP scan tool.
- Only directories beneath `AURASHIELD_INSPECTOR_ROOT` may be selected.
- Absolute paths, parent traversal, and symlink path components are rejected.
- STDIO is the default transport.
- Optional HTTP transport binds to loopback only; public binding is blocked.
- No Auto Fix, write, delete, deployment, or GitHub/GitLab mutation tools exist.

## Requirements

- Python 3.11 or newer.
- Install the official MCP Python SDK:

```bash
python -m pip install -r requirements-mcp.txt
```

## Run locally (STDIO)

Run from the repository root:

Linux/macOS:
```bash
export AURASHIELD_INSPECTOR_ROOT="/absolute/path/to/project"
python -m tools.devsphere_qa.mcp_server
```

PowerShell:
```powershell
$env:AURASHIELD_INSPECTOR_ROOT = "C:\\path\\to\\project"
python -m tools.devsphere_qa.mcp_server
```

STDIO is intended for an MCP host that launches the process locally. Configure that host with:
- command: `python`
- args: `-m`, `tools.devsphere_qa.mcp_server`
- working directory: repository root
- environment: `AURASHIELD_INSPECTOR_ROOT` set to the project directory

## Optional local HTTP mode

```bash
AURASHIELD_INSPECTOR_ROOT="/absolute/path/to/project" \
AURASHIELD_MCP_TRANSPORT=streamable-http \
AURASHIELD_MCP_HOST=127.0.0.1 \
AURASHIELD_MCP_PORT=8765 \
python -m tools.devsphere_qa.mcp_server
```

The local endpoint is `http://127.0.0.1:8765/mcp`.
Do not expose this unauthenticated endpoint publicly. A remote deployment must add
an authenticated gateway and be reviewed separately.

## MCP tools

| Tool | Purpose |
|---|---|
| `inspector_get_capabilities` | Lists supported checks and safety limits. |
| `inspector_scan_project` | Runs the existing Turbo Inspector on a workspace-relative directory. |
| `inspector_get_report` | Returns the latest report held in this server process. |

The last report is held in memory and is lost when the process restarts.

## Tests

```bash
python -m unittest tests.test_inspector_mcp_server -v
python -m unittest tests.test_turbo_inspector -v
```

The MCP adapter tests validate path boundaries and symlink rejection. A passing unit test
run does not certify deployment, remote connectivity, native platform builds, or the
Inspector's full security coverage.

## ChatGPT connection status

This repository contains the server implementation only. ChatGPT connection requires
an account and client surface that support custom MCP servers, plus a reachable,
authenticated HTTPS endpoint for remote use. This project intentionally does not deploy
a public endpoint or create paid cloud resources.
