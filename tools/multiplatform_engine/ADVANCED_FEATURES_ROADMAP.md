# AuraShield Universal Build & Quality Inspector
## Advanced Feature Roadmap

Status: DESIGN / PLANNED. This document records proposed capabilities; it does not claim they are implemented or verified.

## Product goal
A free/open-source-first, local-first toolkit that detects project technologies, audits build and CI environments, runs explicitly requested checks, explains failures, and proposes safe repairs across supported platforms.

## Advanced capability groups

### 1. Project and toolchain intelligence
- Detect languages, frameworks, package managers, build manifests, test frameworks, and CI providers.
- Produce a capability matrix showing READY, PARTIAL, BLOCKED, or NOT DETECTED for each target.
- Explain missing SDKs/runners and distinguish local checks from remote platform builds.
- Never claim an iOS build is possible without macOS and Xcode; never claim Android builds without the required Android toolchain.

### 2. Multi-platform build matrix
Planned adapters: Linux, Windows, macOS, Android, iOS, Python, C/C++, Java/Kotlin, JavaScript/TypeScript, Node.js, React/Next.js, Flutter, React Native, PHP, .NET/C#, Rust, Go, and shell.
- Each adapter must have its own detection, build, test, and fixture tests.
- Unsupported targets must return BLOCKED/NOT_SUPPORTED with a reason, not a false PASS.
- CI matrix generation for GitHub Actions and GitLab CI must be preview-only until explicitly approved.

### 3. CI/CD and runner inspection
- GitHub Actions workflow syntax and job dependency audit.
- GitLab CI YAML, stages, rules, needs, artifacts, and cache audit.
- Docker daemon/CLI, image, container, executor, runner connectivity and resource readiness checks.
- Explain permissions, unpinned actions/images, missing artifacts, unsafe privileged mode, and exposed variables.
- Read-only by default; no pipeline dispatch, runner registration, deployment, or config mutation.

### 4. Security and software supply chain
- Secret-pattern detection with redaction; never print discovered secret values.
- Dependency vulnerability and outdated-package reports using locally available/free advisory data sources where possible.
- SBOM export (CycloneDX or SPDX) when supported tooling is available.
- License inventory and policy warnings.
- Container image and Dockerfile security checks.
- SARIF-compatible findings export.
- Clearly label checks that require network access or external advisory databases.

### 5. Failure intelligence and safe repair
- Parse compiler, test, CI, Docker, and package-manager logs into structured failure records.
- Group repeated failures and identify likely root causes with evidence and confidence.
- Generate proposed patches and explain each change.
- Repair levels: PREVIEW only by default; APPLY requires explicit user approval.
- Create non-overwriting backups and SHA-256 manifests before edits.
- Re-run targeted tests, then regression tests; offer rollback if validation fails.
- Never auto-edit secrets, auth/security policy, infrastructure, lockfiles, migrations, production configs, or broad logical behavior without separate approval.

### 6. Test quality and reliability
- Unit, integration, smoke, and regression test discovery.
- Coverage report ingestion and missing-test suggestions.
- Flaky-test history when CI history is available.
- Test impact selection as an optimization only; full suite remains available.
- No test result may be reported as PASS unless the command actually ran and exited successfully.

### 7. Performance and reproducibility
- Build duration and resource usage summaries when measurable.
- Cache effectiveness and oversized dependency detection.
- Reproducible-build metadata and artifact checksums.
- Compare reports between commits and detect regressions.
- Do not invent performance numbers when telemetry is unavailable.

### 8. Reports, policy gates, and recovery
- Human-readable summary plus JSON report; optional SARIF and SBOM.
- Severity, confidence, evidence, affected files, and remediation guidance for each finding.
- Configurable quality gates: fail on selected critical security/build/test findings.
- Checkpoint manifest with changed paths, file sizes, SHA-256, validation state, blockers, and restore instructions.
- Reports must distinguish PASS, FAIL, BLOCKED, SKIPPED, NOT_RUN, and NOT_SUPPORTED.

### 9. Extensibility and offline-first operation
- Adapter/plugin interface for new languages, frameworks, CI systems, and scanners.
- Tool availability checks before invoking an adapter.
- No paid API or subscription dependency by default.
- Offline/local mode where feasible; network access must be explicit and documented.
- No arbitrary shell command execution from untrusted project files.

## Implementation and acceptance gates
1. Implement one adapter at a time with unit tests and safe fixtures.
2. Add mocked CI/Docker tests before attempting live integrations.
3. Add platform-specific runners only when available; record unavailable targets as BLOCKED.
4. Run the complete test suite after implementation, not merely syntax checks.
5. Verify JSON/SARIF/SBOM output against schemas or validators when available.
6. Keep all changes on a feature branch; do not deploy, publish, or change protected/default branches without explicit approval.

## Current verified scope must be reported separately
The existing starter engine has initial project templates and limited verification paths for Python, CMake/C++, Rust, Go, shell, and an iOS starter that requires macOS/Xcode for native build/test. The existing auto-repair engine is limited to conservative whitespace/final-newline/valid-JSON formatting fixes. The advanced capabilities above are planned until their code, tests, and environment-specific validation are completed.
