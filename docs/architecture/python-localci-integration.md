# Python LocalCI integration baseline

## Source of truth

The Android/Termux-friendly integrated Inspector release is the Python standard-library package delivered as `AuraShield_Inspector_LocalCI_Integrated_v0.2.1_2026-12-09.zip`.

It contains:
- Offline, read-only parallel source inspection and platform marker detection.
- Credential-pattern detection with matched values omitted from findings.
- Symlink-safe scanning and explicit scan-limit reporting.
- Persistent append-only JSONL Test & Project Evidence Library with SHA-256 log and record-chain verification.
- Dependency-aware local job scheduling with bounded parallelism and explicit execution approval.
- Disposable-copy execution: approved commands run in a temporary project copy, not the original source directory.

## v0.2.1 verification

- 14/14 Python unit tests passed.
- Python byte-compilation passed.
- Synthetic Android project static-inspection CLI smoke test passed.
- LocalCI CLI smoke test passed with explicit approval.
- Evidence chain and log verification passed.
- Original source tree hash remained unchanged after a job that created a file in its disposable workspace.
- ZIP integrity check passed.

## Honest limitations

This is a local developer runner, not a hostile-code sandbox. Jobs still run with the Android user's OS permissions and can access other files available to that user. The disposable copy protects the original project from ordinary job writes; it does not provide OS-level isolation.

Not yet verified: actual Termux phone runtime, Android Gradle/SDK build, iOS/Xcode build, real Docker daemon, VM isolation, full AuraShield DevSphere scan, production deployment, or automatic repair.

## Relationship to the JavaScript backend prototype

The `src/execution` JavaScript modules on this branch are an experimental backend-manager/evidence contract. They are not a replacement for the integrated Python v0.2.1 package. Do not mark the overall Inspector complete until these paths are reconciled and the integrated release is exercised on the target Android/Termux environment.
