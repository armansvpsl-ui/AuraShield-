#!/usr/bin/env python3
"""High-speed, read-only, multi-platform source/configuration inspector."""
from __future__ import annotations
import argparse, ast, hashlib, json, os, plistlib, re, shutil, subprocess, sys, time, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

VERSION = "1.0.3"
EXCLUDED_DIRS = {".git", ".hg", ".svn", ".venv", "venv", "__pycache__", "node_modules", "vendor", "build", "dist", "target", ".gradle", ".idea", ".next", ".turbo", "Pods", "DerivedData", "coverage"}
SOURCE_SUFFIXES = {".py", ".pyi", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".vue", ".svelte", ".html", ".htm", ".css", ".scss", ".sass", ".less", ".java", ".kt", ".kts", ".swift", ".m", ".mm", ".h", ".hpp", ".c", ".cc", ".cpp", ".cs", ".go", ".rs", ".rb", ".php", ".dart", ".scala", ".sh", ".bash", ".zsh", ".ps1", ".sql", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf", ".properties", ".xml", ".plist", ".gradle", ".json", ".tf", ".hcl", ".md"}
SPECIAL_FILES = {"Dockerfile", "Makefile", "Jenkinsfile", ".gitlab-ci.yml", "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "Cargo.lock", "poetry.lock", "Pipfile.lock", "Gemfile.lock", "Podfile.lock"}
SECRET_CONFIG_FILES = {".npmrc", ".pypirc", ".netrc", ".git-credentials", "credentials", "id_rsa", "id_ecdsa", "id_ed25519", "id_ed25519_sk"}
SECRET_FILE_SUFFIXES = {".pem", ".key", ".p12", ".pfx"}
PLATFORM_MARKERS = {
    "Android": ("settings.gradle", "settings.gradle.kts", "AndroidManifest.xml", "build.gradle", "build.gradle.kts"),
    "iOS": ("Package.swift", "Podfile", "project.pbxproj", "Info.plist"),
    "Web": ("package.json", "vite.config.", "next.config.", "angular.json", "nuxt.config."),
    "Windows": (".sln", ".csproj", ".vcxproj", "appxmanifest.xml"),
    "macOS": ("Package.swift", "project.pbxproj", "Info.plist"),
    "Linux": ("Cargo.toml", "go.mod", "meson.build", "CMakeLists.txt", "Makefile"),
    "Docker": ("Dockerfile", "docker-compose.yml", "compose.yml", "compose.yaml"),
    "GitHub Actions": (".github/workflows/",),
    "GitLab CI": (".gitlab-ci.yml",),
}
ANDROID_CONFIG_PATTERNS = (
    ("ANDROID_CLEARTEXT_TRAFFIC_ENABLED", re.compile(r"""\bandroid:usesCleartextTraffic\s*=\s*["']true["']""", re.I)),
    ("ANDROID_DEBUGGABLE_ENABLED", re.compile(r"""\bandroid:debuggable\s*=\s*["']true["']""", re.I)),
    ("GRADLE_DYNAMIC_VERSION", re.compile(r"""\b(?:implementation|api|runtimeOnly|testImplementation)\s*(?:\(\s*)?["'][^"']+:[^"']+:[^"']*\+[^"']*["']""", re.I)),
    ("GRADLE_INSECURE_REPOSITORY", re.compile(r"""\burl\s*(?:=)?\s*["']http://""", re.I)),
)
SECRET_PATTERNS = (
    ("PRIVATE_KEY_BLOCK", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("GITHUB_TOKEN", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
    ("GITLAB_TOKEN", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}\b")),
    ("OPENAI_SECRET", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{30,}\b")),
    ("AWS_ACCESS_KEY", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("AWS_SECRET_KEY", re.compile(r"(?i)aws_secret_access_key\s*[:=]\s*['\"]?[A-Za-z0-9/+=]{40}")),
    ("SLACK_TOKEN", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{20,}\b")),
    ("STRIPE_SECRET", re.compile(r"\bsk_live_[A-Za-z0-9]{20,}\b")),
    ("GOOGLE_API_KEY", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("SUPABASE_SECRET", re.compile(r"\bsb_secret_[A-Za-z0-9_-]{20,}\b")),
)

def _is_inspectable_file(path: Path) -> bool:
    name = path.name
    lower_name = name.lower()
    suffix = path.suffix.lower()
    return (
        name in SPECIAL_FILES
        or lower_name in SECRET_CONFIG_FILES
        or lower_name == ".env"
        or lower_name.startswith(".env.")
        or lower_name.startswith(".envrc")
        or suffix in SOURCE_SUFFIXES
        or suffix in SECRET_FILE_SUFFIXES
    )

def _iter_files(root: Path, max_file_bytes: int, cache_path: Path | None):
    cache_abs = cache_path.resolve() if cache_path else None
    for current, dirs, files in os.walk(root, followlinks=False):
        current_path = Path(current)
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS and not (current_path / d).is_symlink())
        for filename in files:
            path = current_path / filename
            try:
                if path.is_symlink() or not path.is_file():
                    continue
                if cache_abs and path.resolve() == cache_abs:
                    continue
                if not _is_inspectable_file(path):
                    continue
                stat = path.stat()
                if stat.st_size <= max_file_bytes:
                    yield path, stat
            except OSError:
                continue

def _detect_platforms(paths: list[str]) -> list[str]:
    detected = set()
    for rel in paths:
        normalized = rel.replace("\\", "/")
        name = Path(normalized).name
        for platform, markers in PLATFORM_MARKERS.items():
            if any((marker in normalized if marker.endswith("/") else (name == marker or name.endswith(marker) or marker in name)) for marker in markers):
                detected.add(platform)
    return sorted(detected)

def _scan_one(item, root: Path):
    path, stat = item
    rel = path.relative_to(root).as_posix()
    findings = []
    digest = hashlib.sha256()
    try:
        with path.open("rb") as raw:
            data = raw.read()
        digest.update(data)
        text = data.decode("utf-8", errors="replace")
        suffix = path.suffix.lower()
        if suffix in {".js", ".mjs", ".cjs"}:
            node = shutil.which("node")
            if node:
                try:
                    checked = subprocess.run(
                        [node, "--check", str(path)],
                        capture_output=True, text=True, timeout=10, check=False
                    )
                    if checked.returncode:
                        match = re.search(r":(\d+)\s*\n", checked.stderr)
                        findings.append({
                            "severity": "ERROR", "code": "JAVASCRIPT_SYNTAX_ERROR", "path": rel,
                            "line": int(match.group(1)) if match else 1,
                            "message": "Node.js parser rejected JavaScript syntax; source was not executed."
                        })
                except subprocess.TimeoutExpired:
                    findings.append({
                        "severity": "WARN", "code": "JAVASCRIPT_VALIDATION_TIMEOUT", "path": rel,
                        "line": 1, "message": "JavaScript parser exceeded the 10-second limit."
                    })
            else:
                findings.append({
                    "severity": "WARN", "code": "JAVASCRIPT_VALIDATION_UNAVAILABLE", "path": rel,
                    "line": 1, "message": "Node.js is unavailable; JavaScript syntax was not validated."
                })
        elif suffix in {".py", ".pyi"}:
            try:
                ast.parse(text, filename=rel)
            except SyntaxError as exc:
                findings.append({
                    "severity": "ERROR", "code": "PYTHON_SYNTAX_ERROR", "path": rel,
                    "line": exc.lineno or 1,
                    "message": "Python syntax validation failed; source was not executed."
                })
        elif suffix == ".json":
            try:
                json.loads(text)
            except json.JSONDecodeError as exc:
                findings.append({
                    "severity": "ERROR", "code": "JSON_SYNTAX_ERROR", "path": rel,
                    "line": exc.lineno,
                    "message": "JSON parsing failed; configuration was not executed."
                })
        elif suffix == ".plist":
            try:
                if data.startswith(b"bplist00"):
                    plist_value = plistlib.loads(data)
                    if not isinstance(plist_value, dict):
                        findings.append({
                            "severity": "ERROR", "code": "IOS_PLIST_ROOT_INVALID", "path": rel,
                            "line": 1, "message": "iOS Info.plist root value must be a dictionary."
                        })
                else:
                    xml_root = ET.fromstring(text)
                    root_name = xml_root.tag.rsplit("}", 1)[-1] if isinstance(xml_root.tag, str) else ""
                    if path.name == "Info.plist" and root_name != "plist":
                        findings.append({
                            "severity": "ERROR", "code": "IOS_PLIST_ROOT_INVALID", "path": rel,
                            "line": 1, "message": "iOS Info.plist root element must be <plist>."
                        })
            except (ET.ParseError, plistlib.InvalidFileException, ValueError) as exc:
                line = exc.position[0] if isinstance(exc, ET.ParseError) and exc.position else 1
                findings.append({
                    "severity": "ERROR", "code": "IOS_PLIST_SYNTAX_ERROR", "path": rel,
                    "line": line, "message": "Property list parsing failed; configuration was not executed."
                })
        elif suffix == ".xml":
            try:
                xml_root = ET.fromstring(text)
                root_name = xml_root.tag.rsplit("}", 1)[-1] if isinstance(xml_root.tag, str) else ""
                if path.name == "AndroidManifest.xml" and root_name != "manifest":
                    findings.append({
                        "severity": "ERROR", "code": "ANDROID_MANIFEST_ROOT_INVALID", "path": rel,
                        "line": 1, "message": "Android manifest root element must be <manifest>."
                    })
            except ET.ParseError as exc:
                line = exc.position[0] if exc.position else 1
                findings.append({
                    "severity": "ERROR", "code": "XML_SYNTAX_ERROR", "path": rel,
                    "line": line,
                    "message": "XML parsing failed; configuration was not executed."
                })
        for line_number, line in enumerate(text.splitlines(), 1):
            for code, pattern in SECRET_PATTERNS:
                if pattern.search(line):
                    findings.append({"severity": "HIGH", "code": code, "path": rel, "line": line_number, "message": "Possible credential detected; matched value omitted."})
            if path.name == "AndroidManifest.xml":
                for code, pattern in ANDROID_CONFIG_PATTERNS[:2]:
                    if pattern.search(line):
                        findings.append({"severity": "WARN", "code": code, "path": rel, "line": line_number, "message": "Review Android manifest security setting."})
            if suffix in {".gradle", ".kts"}:
                for code, pattern in ANDROID_CONFIG_PATTERNS[2:]:
                    if pattern.search(line):
                        findings.append({"severity": "WARN", "code": code, "path": rel, "line": line_number, "message": "Review Gradle dependency or repository configuration."})
    except OSError:
        findings.append({"severity": "WARN", "code": "FILE_READ_FAILED", "path": rel})
    return rel, digest.hexdigest(), findings, stat.st_size, stat.st_mtime_ns

def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as raw:
        for chunk in iter(lambda: raw.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect(root: Path, workers: int | None = None, cache_file: Path | None = None, max_file_bytes: int = 2 * 1024 * 1024) -> dict[str, Any]:
    started = time.perf_counter()
    root = root.resolve()
    if not root.is_dir():
        raise ValueError(f"Inspection root is not a directory: {root}")
    cache = {}
    if cache_file and cache_file.is_file():
        try:
            loaded = json.loads(cache_file.read_text(encoding="utf-8"))
            if loaded.get("cache_version") == 1:
                cache = loaded.get("files", {})
        except (OSError, ValueError, AttributeError):
            pass
    files = list(_iter_files(root, max_file_bytes, cache_file))
    paths = [p.relative_to(root).as_posix() for p, _ in files]
    worker_count = max(1, min(workers or min(32, (os.cpu_count() or 1) + 4), 64))
    findings, next_cache, jobs = [], {}, []
    cached_count = 0
    for path, stat in files:
        rel = path.relative_to(root).as_posix()
        previous = cache.get(rel)
        try:
            current_digest = _sha256_file(path) if previous and previous.get("digest") else None
        except OSError:
            current_digest = None
        if previous and current_digest and previous.get("digest") == current_digest:
            cached_count += 1
            next_cache[rel] = {"size": stat.st_size, "mtime_ns": stat.st_mtime_ns, "digest": current_digest, "findings": previous.get("findings", [])}
            findings.extend(previous.get("findings", []))
        else:
            jobs.append((path, stat))
    scanned_count = 0
    if jobs:
        with ThreadPoolExecutor(max_workers=worker_count, thread_name_prefix="turbo-inspect") as pool:
            futures = [pool.submit(_scan_one, item, root) for item in jobs]
            for future in as_completed(futures):
                rel, digest, file_findings, size, mtime_ns = future.result()
                next_cache[rel] = {"size": size, "mtime_ns": mtime_ns, "digest": digest, "findings": file_findings}
                findings.extend(file_findings)
                scanned_count += 1
    counts = {level: sum(1 for f in findings if f["severity"] == level) for level in ("HIGH", "ERROR", "WARN")}
    findings.sort(key=lambda f: ({"HIGH": 0, "ERROR": 1, "WARN": 2}.get(f["severity"], 9), f["path"], f.get("line", 0)))
    elapsed = round(time.perf_counter() - started, 4)
    result = {
        "tool": "AuraShield High-Speed Intelligent Inspector", "version": VERSION,
        "mode": "read-only", "network_access": False, "source_modified": False, "root": str(root),
        "platforms_detected": _detect_platforms(paths),
        "summary": {**counts, "files_discovered": len(files), "files_scanned": scanned_count, "files_from_cache": cached_count, "workers": worker_count, "elapsed_seconds": elapsed},
        "status": "FAIL" if counts["HIGH"] or counts["ERROR"] else ("WARN" if counts["WARN"] else "PASS"),
        "limitations": [
            "Static inspection only; project code, builds, scripts, and tests are not executed.",
            "No online vulnerability database or live GitHub/GitLab API is queried.",
            "Platform build validation requires the relevant SDK and compatible host.",
            "Python AST, JSON, and XML syntax are parsed locally; JavaScript is checked with Node.js when available. TypeScript/JSX, YAML, and Gradle syntax are not compiler-validated.",
            "Android manifest and Gradle security checks are advisory heuristics, not a substitute for Android Lint or a Gradle build.",
            "Metadata cache verifies a SHA-256 content digest before reusing findings; run without --cache for a full uncached scan.",
            "Credential-pattern checks are heuristic and may miss secrets or report false positives."
        ],
        "findings": findings
    }
    if cache_file:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps({"cache_version": 1, "files": next_cache}, indent=2) + "\n", encoding="utf-8")
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="Project directory")
    parser.add_argument("--workers", type=int, default=None, help="Parallel file workers; default auto, maximum 64")
    parser.add_argument("--cache", help="Optional cache JSON path")
    parser.add_argument("--max-file-mb", type=int, default=2, help="Skip files larger than this size")
    parser.add_argument("--report", help="Optional JSON report output path")
    args = parser.parse_args()
    try:
        result = inspect(Path(args.root), args.workers, Path(args.cache) if args.cache else None, max(1, args.max_file_mb) * 1024 * 1024)
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "FAIL", "error": str(exc)}, indent=2), file=sys.stderr)
        return 2
    rendered = json.dumps(result, indent=2, sort_keys=True)
    if args.report:
        report = Path(args.report)
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 1 if result["status"] == "FAIL" else 0

if __name__ == "__main__":
    raise SystemExit(main())
