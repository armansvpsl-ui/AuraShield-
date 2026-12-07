# AuraShield DevSphere QA Toolkit

Read-only starter validation toolkit for the AuraShield DevSphere repository. It checks required project files, confirms the project tagline, and scans selected source/configuration files for a small set of high-confidence credential patterns. Reports omit matched credential values.

## Safety contract

- Read-only: never writes to, formats, deletes, or overwrites project source files.
- No network requests, external APIs, deployments, or automatic repairs.
- No secrets are printed; findings contain only rule, path, and line number.
- It does not replace SonarQube, platform-native tests, dependency scanners, or manual review.
- Pattern scanning is intentionally narrow and can produce false positives or miss secrets. Treat it as an early warning only.

## Run locally

Requires Python 3.10+ and uses only the Python standard library.

    python -m unittest discover -s tests -v
    python tools/devsphere_qa/audit.py --root . --report reports/devsphere-qa-report.json

Exit codes: 0 for PASS/WARN, 1 for FAIL. The JSON report is written only to the path explicitly supplied with --report.

## GitLab CI

The root .gitlab-ci.yml runs unit tests and the read-only audit in a Python container, then publishes the JSON report as a short-lived CI artifact. A GitLab runner must be available; no deployment job is defined.

## GitHub Actions verification

The GitHub workflow runs the toolkit's four unit tests and Python syntax compilation. The GitHub repository used for this cross-check contains only the QA toolkit and test harness, not the private/full DevSphere source tree. A green GitHub run verifies the toolkit tests and workflow execution; it does not certify Android/iOS builds, Supabase runtime, or the full DevSphere application.

## Scope against DevSphere

The checks cover the expected top-level README, CircleCI configuration, Android Gradle project, iOS Swift package/Xcode project, web Worker, Supabase Edge Function, and CI status document. They do not claim the Android APK, iOS build, UI tests, Supabase runtime, or CircleCI artifacts are verified.
