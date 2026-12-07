#!/usr/bin/env python3
"""Read-only GitHub Actions pipeline inspector (Python standard library only)."""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

API_ROOT = "https://api.github.com"


class GitHubAPIError(RuntimeError):
    pass


def get_json(url: str, token: str | None = None) -> dict[str, Any]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "AuraShield-DevSphere-Pipeline-Inspector",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise GitHubAPIError(f"GitHub API returned HTTP {exc.code}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise GitHubAPIError(f"Could not reach GitHub API: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise GitHubAPIError("GitHub API returned invalid JSON") from exc
    if not isinstance(payload, dict):
        raise GitHubAPIError("Unexpected GitHub API response shape")
    return payload


def inspect_pipeline(
    repo: str,
    branch: str | None = None,
    workflow: str | None = None,
    limit: int = 10,
    token: str | None = None,
) -> dict[str, Any]:
    if "/" not in repo or repo.startswith("/") or repo.endswith("/"):
        raise ValueError("Repository must be in owner/name format")
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")

    query: dict[str, str] = {"per_page": str(limit)}
    if branch:
        query["branch"] = branch
    if workflow:
        # Workflow ID or filename can be used as a path segment.
        workflow_path = urllib.parse.quote(workflow, safe="")
        runs_url = f"{API_ROOT}/repos/{repo}/actions/workflows/{workflow_path}/runs"
    else:
        runs_url = f"{API_ROOT}/repos/{repo}/actions/runs"
    runs_url += "?" + urllib.parse.urlencode(query)
    payload = get_json(runs_url, token)
    runs = payload.get("workflow_runs", [])
    if not isinstance(runs, list):
        raise GitHubAPIError("Workflow runs field was not a list")

    inspected = []
    for run in runs:
        if not isinstance(run, dict):
            continue
        run_id = run.get("id")
        jobs: list[dict[str, Any]] = []
        if run_id is not None:
            jobs_payload = get_json(
                f"{API_ROOT}/repos/{repo}/actions/runs/{run_id}/jobs?per_page=100",
                token,
            )
            raw_jobs = jobs_payload.get("jobs", [])
            if isinstance(raw_jobs, list):
                jobs = [job for job in raw_jobs if isinstance(job, dict)]
        failed_jobs = [
            {
                "name": job.get("name"),
                "conclusion": job.get("conclusion"),
                "html_url": job.get("html_url"),
            }
            for job in jobs
            if job.get("conclusion") in {"failure", "timed_out", "action_required"}
        ]
        inspected.append({
            "id": run_id,
            "name": run.get("name"),
            "workflow": run.get("path"),
            "branch": run.get("head_branch"),
            "event": run.get("event"),
            "status": run.get("status"),
            "conclusion": run.get("conclusion"),
            "created_at": run.get("created_at"),
            "updated_at": run.get("updated_at"),
            "html_url": run.get("html_url"),
            "jobs_total": len(jobs),
            "failed_jobs": failed_jobs,
        })

    if not inspected:
        overall = "NO_RUNS"
    elif any(run["status"] == "in_progress" or run["status"] == "queued" for run in inspected):
        overall = "IN_PROGRESS"
    elif any(run["conclusion"] in {"failure", "timed_out", "action_required"} for run in inspected):
        overall = "FAIL"
    elif all(run["conclusion"] == "success" for run in inspected):
        overall = "PASS"
    else:
        overall = "MIXED"

    return {
        "tool": "AuraShield DevSphere Pipeline Inspector",
        "repository": repo,
        "branch_filter": branch,
        "workflow_filter": workflow,
        "overall": overall,
        "runs_checked": len(inspected),
        "runs": inspected,
        "read_only": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect GitHub Actions pipeline runs (read-only).")
    parser.add_argument("--repo", required=True, help="GitHub repository in owner/name format")
    parser.add_argument("--branch", help="Optional branch filter")
    parser.add_argument("--workflow", help="Optional workflow filename or ID")
    parser.add_argument("--limit", type=int, default=10, help="Number of recent runs to inspect (1-100)")
    args = parser.parse_args()
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    try:
        report = inspect_pipeline(args.repo, args.branch, args.workflow, args.limit, token)
    except (GitHubAPIError, ValueError) as exc:
        print(json.dumps({"overall": "ERROR", "error": str(exc)}, indent=2))
        return 2
    print(json.dumps(report, indent=2))
    if report["overall"] == "FAIL":
        return 1
    if report["overall"] == "NO_RUNS":
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
