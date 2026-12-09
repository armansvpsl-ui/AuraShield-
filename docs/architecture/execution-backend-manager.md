# AuraShield Inspector — Execution Backend Architecture

Status: architecture specification (not runtime implementation)
Date: 2026-12-09
Branch: feature/native-execution-backend

## Decision

The Inspector MUST NOT require Docker for its core operation. A Native Local Execution Engine is the default backend. Docker is an optional adapter used only when a test explicitly requires container semantics. GitHub and GitLab are optional source/status integrations, never execution prerequisites.

## Execution modes

1. **Native Local** — source inventory, safe static checks, language-aware syntax checks where a trusted runtime is installed, unit-test orchestration for explicitly approved project test commands, report generation, and evidence persistence.
2. **Docker** — image build/pull, container execution, Compose and container-specific integration tests. Capability is unavailable unless a reachable Docker daemon and policy-compliant runtime are verified.
3. **Other isolated backends** — future adapters (for example, disposable VM/microVM or supported sandbox workers). They must implement the same backend contract and pass isolation conformance tests before being enabled.

## Backend selection contract

The Backend Manager receives a declared task profile, project trust level, required capabilities, resource limits, and approval state. It probes installed capabilities without executing project code, then selects the least-privileged backend satisfying the task.

- Prefer Native Local for checks that do not need OS/container isolation.
- Select Docker only for tasks that require container behavior and only after daemon, image digest, network policy, mount policy, user identity, and resource limits are verified.
- Never silently downgrade a container-required task to Native Local and report it as equivalent.
- If no backend satisfies the task, return BLOCKED with missing capabilities and a safe next step.
- A backend failure must not be converted into PASS.

## Common adapter interface

Each backend adapter exposes:
- `id`, `version`, `capabilities()`, `preflight(taskProfile)`
- `execute(task, immutableWorkspace, policy)`
- `cancel(executionId)`
- `collectArtifacts(executionId)`
- `cleanup(executionId)`

Every response includes execution ID, backend identity/version, start/end timestamps, task ID, project/version/commit identity (when available), exit status, resource usage, artifact references, and structured diagnostics.

## Safety requirements

- Default to read-only source access; no source overwrite or deployment.
- Do not execute generated or untrusted code unless the user explicitly approves a task and a suitable isolation boundary is available.
- Native Local is not a security sandbox. Untrusted build scripts must be blocked or moved to a disposable isolated backend.
- Reject symlinks, path traversal, unsupported filesystem objects, and workspace escape.
- Use immutable, project-scoped workspaces and bounded CPU, memory, time, output, and disk limits.
- Network access is denied by default; any exception must be task-scoped and explicit.
- Secrets are never copied into test workspaces or logs.
- Docker privileged mode is prohibited for untrusted workloads. Docker is not VM-grade isolation.
- Preserve the original source and create a checkpoint before any approved repair.

## Evidence Library (core subsystem)

Persist append-only evidence records for:
- project and version identity; source commit/hash and inventory digest
- task/test definition, selected backend and capability probe
- approvals and policy decisions
- environment/runtime/backend versions
- timestamps, command identity (not secret values), exit status and resource usage
- stdout/stderr references, structured failures, artifacts and checksums
- repair proposal/change-set identity, reviewer approval, retest and regression results
- final state: PASS, FAIL, BLOCKED, CANCELLED, or NOT_RUN

Evidence records are immutable. Corrections are new linked events, never silent edits. Store secrets neither in evidence nor logs. Evidence storage must support export, integrity verification, retention policy, and recovery from a backup.

## Result semantics

- **PASS**: the requested check actually ran and met its declared acceptance criteria.
- **FAIL**: the check ran and did not meet criteria.
- **BLOCKED**: required runtime, backend, permission, approval, or dependency was unavailable.
- **NOT_RUN**: no execution was attempted.
- **CANCELLED**: execution was stopped before completion.

A shim/mock test validates adapter logic only; it is never evidence of a real Docker daemon or container run.

## Delivery sequence

1. Define typed task profiles, capability registry, result schema, and adapter contract.
2. Implement capability probing and deterministic backend selection.
3. Implement Native Local read-only checks and evidence writer.
4. Add Docker adapter behind explicit capability and policy gates.
5. Add backend contract tests using fakes; label them as simulated.
6. Run native integration tests in an available trusted environment.
7. Run real Docker end-to-end tests only on an approved host with a reachable daemon.
8. Add disposable VM/microVM adapter only after isolation and cleanup conformance tests.

## Acceptance gates

- Core static inspection/reporting works with Docker absent.
- Docker-required task is BLOCKED, not falsely passed, when Docker is absent.
- A fake Docker adapter cannot produce a real-container verification status.
- Evidence records are append-only and checksum-verifiable.
- Backend selection is deterministic and least-privilege.
- No paid server, hosted CI quota, deployment, destructive change, or source overwrite is required for the native test suite.

## Current implementation status

This document records the approved architecture. It does not claim that the Native Local Engine, Backend Manager, Docker adapter, or Evidence Library has been implemented or runtime-tested. Existing Inspector source archives and tests must be reconciled against this contract before implementation changes are committed.
