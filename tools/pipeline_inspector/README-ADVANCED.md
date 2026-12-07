# AuraShield CI/CD + Docker Runner Inspector

Python 3.11+, standard library only. Read-only audit toolkit.

## Capabilities
- GitHub Actions runs and failed jobs via the existing Pipeline Inspector.
- GitLab pipelines, jobs, failed jobs and project runner metadata.
- Local Docker client/daemon/container-list health and GitLab Runner service status.
- GitLab Runner config.toml audit: executor, image, privileged mode and Docker socket mounts.
- Heuristic CI YAML security checks: pull_request_target, unpinned actions, possible secret logging, privileged containers.
- JSON report by default; optional HTML report.

## Usage
- GitHub: python tools/pipeline_inspector/advanced_inspector.py --github-repo OWNER/REPO
- GitLab: GITLAB_TOKEN=... python tools/pipeline_inspector/advanced_inspector.py --gitlab-project 89631903
- Runner host: python tools/pipeline_inspector/advanced_inspector.py --docker-local --runner-config /etc/gitlab-runner/config.toml
- Combined: GITLAB_TOKEN=... python tools/pipeline_inspector/advanced_inspector.py --github-repo OWNER/REPO --gitlab-project 89631903 --docker-local --runner-config /etc/gitlab-runner/config.toml --ci-config .gitlab-ci.yml --html audit.html

Environment: GITHUB_TOKEN or GH_TOKEN for private GitHub; GITLAB_TOKEN with read_api scope for GitLab. Never commit tokens.

## Safety and limits
- All API calls are GET only. Local allowlisted commands: docker version, docker info, docker ps, gitlab-runner status.
- No job dispatch, container start, image pull/build, runner verify, rerun, deployment, auto-fix, or configuration write.
- Docker health must be checked on the actual runner host. API runner metadata cannot prove Docker executor can execute jobs.
- YAML checks are heuristic, not a complete parser or security certification.
- JSON output defaults to aurashield-cicd-audit.json.
