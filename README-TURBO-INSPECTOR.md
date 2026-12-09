# AuraShield High-Speed Intelligent Inspector

Version: 1.0.3
Base: AuraShield DevSphere QA Toolkit branch
Safety: read-only by default; no project code execution, network calls, deployments, or source edits.

## Upgrade features
- Parallel file inspection using a bounded thread pool.
- Universal source/configuration discovery for common languages and frameworks.
- Platform marker detection for Android, iOS, Web, Windows, macOS, Linux, Docker, GitHub Actions, and GitLab CI.
- High-confidence credential-pattern warnings; matched values are never printed.
- Explicit coverage for .env variants, common package credential files, SSH private-key filenames, and PEM/key/P12/PFX files.
- Optional incremental cache with SHA-256 content verification and explicit JSON report.
- Local Python AST, JSON, and XML parsing; Android manifest and iOS plist root-element checks.
- Advisory Android/Gradle checks for cleartext traffic, debuggable manifests, dynamic dependency versions, and insecure HTTP Maven repositories.
- JavaScript `.js`, `.mjs`, and `.cjs` syntax checks through `node --check` when Node.js is available; the source is not executed.
- Symlink exclusion, generated/vendor directory exclusion, and configurable maximum file size.
- Structured counts, cache hits, worker count, elapsed time, and limitations.

## Run
Requires Python 3.10+ and the standard library.

    python -m unittest discover -s tests -v
    python -m py_compile tools/devsphere_qa/turbo_inspector.py tests/test_turbo_inspector.py
    python tools/devsphere_qa/turbo_inspector.py --root .

Optional outputs:

    python tools/devsphere_qa/turbo_inspector.py --root . --workers 8 --cache /tmp/aurashield-cache.json --report /tmp/aurashield-report.json

Cache is opt-in and verifies file contents with SHA-256 before reusing findings. For a full uncached scan, omit `--cache`. Cache/report writes occur only to explicitly supplied paths.

## Scope and limitations
This is a universal static source/configuration inspector, not a universal build farm. It does not execute code, install dependencies, query live vulnerability feeds, call GitHub/GitLab APIs, run Docker, or certify actual platform builds. Python AST, JSON, and XML syntax are parsed locally without executing project code. JavaScript `.js`/`.mjs`/`.cjs` files are parsed with Node.js when installed, using `--check` only. Android/Gradle security checks are heuristic warnings, not Gradle compiler validation. TypeScript/JSX, YAML, Swift, and Kotlin are not compiler-validated. Real platform builds require their SDKs and compatible hosts; native iOS builds require macOS/Xcode.

A clean result means no configured static findings were detected in scanned files. It is not proof that a project is bug-free or secure.
