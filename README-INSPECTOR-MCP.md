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

Run from the repository root.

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

The last report is held in memory and is lost when the process restarts. The MCP adapter reports the same Inspector engine version and exposes its parser limitations.

## Verification

The dedicated workflow performs:
1. MCP SDK installation.
2. MCP adapter path-safety tests.
3. In-memory official MCP client handshake and tool discovery.
4. Capability tool invocation.
5. End-to-end scan and report retrieval against a temporary workspace, including a source-read-only assertion.
6. Existing Turbo Inspector unit tests.
7. Python compilation.

These tests do not certify remote deployment, native platform builds, or the Inspector's
full security coverage. The Inspector currently parses Python AST, JSON, and XML (including Android manifest and iOS plist root checks) without executing project code. It also emits advisory warnings for risky Android/Gradle settings. JavaScript `.js`/`.mjs`/`.cjs` files are parsed with Node.js `--check` when available; the code is not executed. TypeScript/JSX, YAML, Gradle, Swift, and Kotlin syntax are not compiler-validated; Android/Gradle checks are heuristics only. Credential-pattern checks are heuristic and may miss secrets or report false positives.

## ChatGPT connection status

This repository contains the server implementation only. ChatGPT connection requires
an account and client surface that support custom MCP servers, plus a reachable,
authenticated HTTPS endpoint for remote use. This project intentionally does not deploy
a public endpoint or create paid cloud resources. Local STDIO is not a remote endpoint.
