#!/usr/bin/env python3
"""Read-only structural and high-confidence secret-pattern audit for AuraShield DevSphere."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REQUIRED_PATHS = (
    "README.md",
    ".circleci/config.yml",
    "apps/android-native/settings.gradle.kts",
    "apps/android-native/app/build.gradle.kts",
    "apps/ios-native/Package.swift",
    "apps/ios-native/AuraShieldDevSphere.xcodeproj/project.pbxproj",
    "apps/web-preview/worker.js",
    "supabase/functions/devsphere-api/index.ts",
    "docs/CI-STATUS.md",
)
SCAN_SUFFIXES = {".py", ".kt", ".kts", ".swift", ".js", ".ts", ".json", ".yml", ".yaml", ".toml", ".properties", ".gradle"}
EXCLUDED_PARTS = {".git", "node_modules", "build", ".gradle", "dist", "vendor"}
SECRET_PATTERNS = (
    ("PRIVATE_KEY_BLOCK", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("GITHUB_TOKEN", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
    ("GITLAB_TOKEN", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}\b")),
    ("OPENAI_SECRET", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{30,}\b")),
    ("SUPABASE_SECRET", re.compile(r"\bsb_secret_[A-Za-z0-9_-]{20,}\b")),
)


def audit(root: Path) -> dict[str, Any]:
    root = root.resolve()
    findings: list[dict[str, Any]] = []
    for rel in REQUIRED_PATHS:
        if not (root / rel).is_file():
            findings.append({"severity": "ERROR", "code": "MISSING_REQUIRED_FILE", "path": rel})

    readme = root / "README.md"
    if readme.is_file():
        content = readme.read_text(encoding="utf-8", errors="replace")
        if "One Platform. Every App. Every Website. Every Idea." not in content:
            findings.append({"severity": "WARN", "code": "PROJECT_TAGLINE_NOT_FOUND", "path": "README.md"})

    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in SCAN_SUFFIXES:
            continue
        rel_parts = path.relative_to(root).parts
        if any(part in EXCLUDED_PARTS for part in rel_parts):
            continue
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            findings.append({"severity": "WARN", "code": "FILE_READ_FAILED", "path": path.relative_to(root).as_posix()})
            continue
        for line_number, line in enumerate(lines, 1):
            for code, pattern in SECRET_PATTERNS:
                if pattern.search(line):
                    findings.append({
                        "severity": "HIGH",
                        "code": code,
                        "path": path.relative_to(root).as_posix(),
                        "line": line_number,
                        "message": "Possible credential pattern detected; value intentionally omitted.",
                    })

    counts = {level: sum(1 for item in findings if item["severity"] == level) for level in ("HIGH", "ERROR", "WARN")}
    return {
        "tool": "AuraShield DevSphere QA Toolkit",
        "version": "0.1.0",
        "mode": "read-only",
        "network_access": False,
        "source_modified": False,
        "summary": counts,
        "status": "FAIL" if counts["HIGH"] or counts["ERROR"] else ("WARN" if counts["WARN"] else "PASS"),
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="Repository root (default: current directory)")
    parser.add_argument("--report", help="Optional JSON report output path")
    args = parser.parse_args()
    result = audit(Path(args.root))
    rendered = json.dumps(result, indent=2, sort_keys=True)
    if args.report:
        report_path = Path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 1 if result["status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
