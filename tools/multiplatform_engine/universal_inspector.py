#!/usr/bin/env python3
"""Read-only, standard-library project/CI/container/security inspector.

No builds, installs, network calls, deployments, or file modifications are performed.
"""
from __future__ import annotations
import argparse
import json
import os
import platform
import re
import shutil
from pathlib import Path

SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", "build", "dist"}
MANIFESTS = {
    "pyproject.toml": "Python", "requirements.txt": "Python", "Pipfile": "Python",
    "package.json": "Node.js", "pnpm-lock.yaml": "Node.js", "yarn.lock": "Node.js",
    "package-lock.json": "Node.js", "Cargo.toml": "Rust", "go.mod": "Go",
    "CMakeLists.txt": "C/C++", "Makefile": "C/C++/Make", "pom.xml": "Java",
    "build.gradle": "Java/Kotlin/Gradle", "build.gradle.kts": "Kotlin/Gradle",
    "pubspec.yaml": "Flutter/Dart", "composer.json": "PHP",
    "*.csproj": ".NET/C#", "*.sln": ".NET/C#", "Package.swift": "Swift",
    "*.xcodeproj": "iOS/Xcode", "Gemfile": "Ruby",
}
SECRET_PATTERNS = [
    ("possible-private-key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("possible-cloud-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("hardcoded-token-assignment", re.compile(r"(?i)\b(api[_-]?key|access[_-]?token|client[_-]?secret)\s*[:=]\s*['\"][^'\"]{12,}['\"]")),
]
RISK_PATTERNS = [
    ("disabled-tls-verification", re.compile(r"(?i)(verify\s*=\s*False|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*['\"]0['\"])")),
    ("shell-download-pipe", re.compile(r"(?i)(curl|wget)[^\\n|]*\|\s*(sh|bash)")),
    ("permissive-world-write", re.compile(r"(?i)chmod\s+(?:-R\s+)?777\b")),
]

def _walk(root: Path):
    for base, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not (Path(base) / d).is_symlink()]
        for name in files:
            p = Path(base) / name
            if not p.is_symlink():
                yield p

def inspect_project(project: str | Path) -> dict:
    root = Path(project).expanduser().resolve()
    if not root.is_dir():
        raise NotADirectoryError(str(root))
    files = list(_walk(root))
    rels = {p.relative_to(root).as_posix() for p in files}
    technologies = sorted({tech for name, tech in MANIFESTS.items()
                           for rel in rels if (Path(rel).name == name or
                           (name.startswith("*.") and Path(rel).match(name)))})
    ci = {
        "github_actions": any(x.startswith(".github/workflows/") and x.endswith((".yml", ".yaml")) for x in rels),
        "gitlab_ci": ".gitlab-ci.yml" in rels,
        "dockerfile": any(Path(x).name.lower() == "dockerfile" for x in rels),
        "compose": any(Path(x).name in {"compose.yaml", "compose.yml", "docker-compose.yml", "docker-compose.yaml"} for x in rels),
    }
    tool_names = ["python3", "python", "git", "docker", "podman", "node", "npm", "pnpm",
                  "java", "gradle", "mvn", "go", "cargo", "rustc", "cmake", "clang",
                  "swift", "xcodebuild", "flutter", "dotnet"]
    tools = {name: shutil.which(name) is not None for name in tool_names}
    host = platform.system().lower()
    targets = {
        "Linux": {"status": "READY" if host == "linux" else "REMOTE_OR_OTHER_HOST", "native_build": host == "linux"},
        "Windows": {"status": "READY" if host == "windows" else "REMOTE_OR_OTHER_HOST", "native_build": host == "windows"},
        "macOS": {"status": "READY" if host == "darwin" else "REMOTE_OR_OTHER_HOST", "native_build": host == "darwin"},
        "Android": {"status": "READY" if tools["java"] and tools["gradle"] else "TOOLCHAIN_MISSING", "native_build": tools["java"] and tools["gradle"]},
        "iOS": {"status": "READY" if host == "darwin" and tools["xcodebuild"] else "REQUIRES_MACOS_XCODE", "native_build": host == "darwin" and tools["xcodebuild"]},
    }
    findings = []
    for p in files:
        if p.suffix.lower() not in {".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".kt", ".swift",
                                    ".go", ".rs", ".php", ".cs", ".sh", ".yml", ".yaml", ".json", ".env", ".txt"}:
            continue
        try:
            if p.stat().st_size > 1024 * 1024:
                continue
            content = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        rel = p.relative_to(root).as_posix()
        for rule, pattern in SECRET_PATTERNS:
            for match in pattern.finditer(content):
                line = content.count("\n", 0, match.start()) + 1
                findings.append({"severity": "HIGH", "rule": rule, "file": rel, "line": line,
                                 "message": "Potential secret in source; verify and rotate if genuine."})
        for rule, pattern in RISK_PATTERNS:
            for match in pattern.finditer(content):
                line = content.count("\n", 0, match.start()) + 1
                findings.append({"severity": "MEDIUM", "rule": rule, "file": rel, "line": line,
                                 "message": "Review potentially unsafe configuration or command."})
    locks = sorted(x for x in rels if Path(x).name in {
        "poetry.lock", "Pipfile.lock", "package-lock.json", "pnpm-lock.yaml", "yarn.lock",
        "Cargo.lock", "go.sum", "composer.lock", "Gemfile.lock"})
    recommendations = []
    if not technologies:
        recommendations.append("No supported project manifest detected; add the appropriate build manifest.")
    if not ci["github_actions"] and not ci["gitlab_ci"]:
        recommendations.append("No GitHub Actions or GitLab CI configuration detected.")
    if not ci["dockerfile"] and not ci["compose"]:
        recommendations.append("No Dockerfile or Compose configuration detected.")
    if not locks and any(t in technologies for t in ("Python", "Node.js", "Rust", "Go", "PHP")):
        recommendations.append("No recognized dependency lockfile detected; consider pinning dependencies.")
    return {
        "tool": "AuraShield Universal Build & Quality Inspector",
        "version": "0.1.0",
        "mode": "READ_ONLY",
        "project": str(root),
        "host": {"os": platform.system(), "release": platform.release(), "python": platform.python_version()},
        "detected_technologies": technologies,
        "ci_and_container": ci,
        "toolchain_available": tools,
        "target_readiness": targets,
        "dependency_lockfiles": locks,
        "security_findings": findings,
        "recommendations": recommendations,
        "limitations": [
            "This version performs static, read-only inspection; it does not execute builds or tests.",
            "Presence of a CI file is not proof that its remote pipeline passes.",
            "Secret-pattern matches can be false positives; no credential values are copied into this report.",
            "iOS native builds require macOS and Xcode; Android builds require a configured Android/Gradle toolchain.",
            "Automatic code changes, deployments, dependency installation, and network access are disabled."
        ]
    }

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=".", help="Project directory to inspect")
    parser.add_argument("--json", dest="json_path", help="Write JSON report to this path")
    args = parser.parse_args(argv)
    report = inspect_project(args.project)
    rendered = json.dumps(report, indent=2)
    if args.json_path:
        Path(args.json_path).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
