# GitHub → GitLab DevSphere inspection workflow

This workflow uses GitHub Actions as the free-first QA execution host while the GitLab CI quota is unavailable.

## What it does

1. Runs the Inspector/MCP unit and safety tests on pushes to this integration branch.
2. On manual dispatch, downloads the selected GitLab repository ref using a read-only GitLab token.
3. Safely extracts regular files only (archive links/devices and path traversal are rejected).
4. Runs the existing read-only High-Speed Intelligent Inspector against the GitLab source.
5. Uploads `devsphere-inspector-report.json` as a 14-day artifact.

The Inspector does not execute DevSphere code, run app builds, call production APIs, modify source files, deploy, or auto-fix. It performs static file/configuration inspection and heuristic credential-pattern checks only.

## One-time setup

In GitLab, create a project access token with only `read_api` and `read_repository` scopes. Do not use an Owner/Admin token and do not paste the token into chat or source files.

In GitHub repository Settings → Secrets and variables → Actions, add:

- Name: `GITLAB_READ_TOKEN`
- Value: the GitLab read-only project access token

The workflow defaults to GitLab project ID `89631903` and branch `main`. Use the GitHub Actions tab → AuraShield DevSphere Continuous QA → Run workflow to select another GitLab branch/ref.

## Result interpretation

- Inspector unit/safety tests: validate the QA tool itself.
- GitLab source scan: static inspection of the selected DevSphere source tree.
- Neither result proves runtime authentication, cross-tenant isolation, web reachability, APK/iOS artifact validity, or production readiness. Those require separate integration/device/build tests.

No GitLab CI runner, paid cloud runner, deployment, merge, or production change is used.
