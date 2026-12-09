# AuraShield DevSphere QA Toolkit

Read-only starter validation toolkit for the AuraShield DevSphere repository. It checks required project files, confirms the project tagline, and scans selected source/configuration files for a small set of high-confidence credential patterns. Reports omit matched credential values.

## Safety contract

- Read-only: never writes to, formats, deletes, or overwrites project source files.
- No network requests, external APIs, deployments, or automatic repairs.
- No secrets are printed; findings contain only rule, path, and line number.
- It does not replace SonarQube, platform-native tests, dependency scanners, or manual review.
- Pattern scanning is intentionally narrow and can produce false positives or miss secrets. Treat it as an early warning only.

## Run locally

Requires Python 3.10+ and uses only the Python standard library. Python AST, JSON, and XML checks are local parsing only; they do not execute project code.

    python -m unittest discover -s tests -v
    python tools/devsphere_qa/audit.py --root . --report reports/devsphere-qa-report.json

Exit codes: 0 for PASS/WARN, 1 for FAIL. The JSON report is written only to the path explicitly supplied with --report.

## GitLab CI

The root .gitlab-ci.yml runs unit tests and the read-only audit in a Python container, then publishes the JSON report as a short-lived CI artifact. A GitLab runner must be available; no deployment job is defined.

## GitHub Actions verification

The GitHub workflow is manual-dispatch only so source commits do not launch intermediate CI runs. The final run executes the toolkit unit and safety tests, Python compilation, and a read-only scan of this GitHub QA repository. The private GitLab source scan is a separate opt-in input and requires the `GITLAB_READ_TOKEN` secret. The GitHub repository used for this cross-check contains only the QA toolkit and test harness, not the private/full DevSphere source tree. A green GitHub run verifies the toolkit tests and workflow execution; it does not certify Android/iOS builds, Supabase runtime, or the full DevSphere application.

## Scope against DevSphere

The Turbo Inspector performs read-only, parallel file inspection; scans selected credential patterns while omitting matched values; parses Python source with the AST; parses JSON and XML; and checks the expected root element in Android `AndroidManifest.xml` and iOS `Info.plist`. It also reports platform markers as heuristics. JavaScript/TypeScript, YAML, Gradle, Swift, Kotlin, and other language syntax are not compiler-validated. It does not build APK/IPA files, execute application code, run platform UI tests, validate Supabase runtime, or certify production security. The cache is metadata-based (file size and modification time); use a fresh scan without `--cache` for final verification.
