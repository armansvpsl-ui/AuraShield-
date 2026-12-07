# AuraShield DevSphere Pipeline Inspector

A read-only Python utility for inspecting GitHub Actions workflow runs and their jobs.

## Requirements
- Python 3.10+
- No third-party Python packages
- A GitHub token is optional for public repositories. For private repositories, set `GITHUB_TOKEN` (or `GH_TOKEN`) with read access to repository Actions metadata.

## Usage
```bash
python tools/pipeline_inspector/pipeline_inspector.py --repo armansvpsl-ui/AuraShield-
python tools/pipeline_inspector/pipeline_inspector.py --repo armansvpsl-ui/AuraShield- --branch qa-toolkit/pipeline-inspector-v1
python tools/pipeline_inspector/pipeline_inspector.py --repo OWNER/REPO --workflow ci.yml --limit 20
```

The command prints a JSON report. Exit codes: 0 = no detected failure (or currently running), 1 = a failed run is present, 2 = API/input error or no runs found.

## What it checks
- Recent workflow runs, branch, event, status and conclusion
- Jobs belonging to each run
- Failed/timed-out/action-required job names and their GitHub links

## Safety
- GET requests only; no write, dispatch, deployment, rerun, merge, or repair operations.
- Does not print token values.
- Does not download or expose job logs; it links to the run/job pages instead.
- This checks GitHub Actions. It does not directly inspect GitLab CI pipelines.

## Tests
```bash
python -m unittest tests.test_pipeline_inspector -v
```
