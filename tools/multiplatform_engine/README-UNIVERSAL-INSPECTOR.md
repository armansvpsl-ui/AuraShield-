# AuraShield Universal Build & Quality Inspector

Version 0.1.0 — read-only baseline.

## Run
\`\`\`bash
python tools/multiplatform_engine/universal_inspector.py --project . 
python tools/multiplatform_engine/universal_inspector.py --project . --json audit-report.json
python -m unittest tests.test_universal_inspector -v
\`\`\`

## Included in this baseline
- Detects common manifests for Python, Node.js, C/C++, Java/Kotlin, Rust, Go, Flutter, PHP, .NET, Swift/iOS and Ruby.
- Detects GitHub Actions, GitLab CI, Dockerfile and Compose presence.
- Checks local toolchain availability and reports host/Android/iOS readiness separately.
- Scans source/config files for selected secret and unsafe-configuration patterns without printing matched secret values.
- Reports dependency lockfiles and actionable recommendations.
- Emits machine-readable JSON.

## Safety and limits
Read-only: no builds, tests, package installs, network calls, CI dispatches, deployment, or source edits.
This is a static baseline, not a full SAST/SCA engine. CI file presence does not mean a remote pipeline passed. iOS builds need macOS/Xcode; Android builds need Android SDK and a configured Gradle toolchain. Auto-repair remains a separate opt-in utility and does not fix logical bugs.
