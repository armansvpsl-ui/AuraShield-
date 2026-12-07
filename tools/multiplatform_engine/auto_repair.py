#!/usr/bin/env python3
"""Opt-in, conservative source hygiene repairs with backups and re-validation."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

TEXT_SUFFIXES = {".py", ".json", ".yml", ".yaml", ".md", ".toml", ".txt",
                 ".sh", ".go", ".rs", ".cpp", ".h", ".hpp", ".swift", ".cmake"}
MAX_FILE_BYTES = 1024 * 1024


def propose_repair(path, raw):
    """Return repaired bytes and rule names; never guess at program logic."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw, []
    rules = []
    lines = text.splitlines(keepends=True)
    cleaned = []
    for line in lines:
        body = line.rstrip("\r\n")
        ending = line[len(body):]
        trimmed = body.rstrip(" \t")
        if trimmed != body:
            rules.append("remove-trailing-whitespace")
        cleaned.append(trimmed + ending)
    result = "".join(cleaned)
    if result and not result.endswith("\n"):
        result += "\n"
        rules.append("ensure-final-newline")
    if path.suffix.lower() == ".json":
        try:
            parsed = json.loads(result)
            formatted = json.dumps(parsed, ensure_ascii=False, indent=2) + "\n"
            if formatted != result:
                rules.append("format-valid-json")
            result = formatted
        except (json.JSONDecodeError, ValueError):
            pass
    return result.encode("utf-8"), sorted(set(rules))


def scan(project):
    root = Path(project).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise NotADirectoryError(str(root))
    candidates = []
    for current, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if d != ".git" and not (Path(current) / d).is_symlink()
                   and not d.startswith(".aurashield-repair-backups")]
        for name in files:
            path = Path(current) / name
            if path.is_symlink() or path.suffix.lower() not in TEXT_SUFFIXES:
                continue
            try:
                if path.stat().st_size > MAX_FILE_BYTES:
                    continue
                raw = path.read_bytes()
            except OSError:
                continue
            repaired, rules = propose_repair(path, raw)
            if rules and repaired != raw:
                candidates.append({"path": str(path.relative_to(root)), "rules": rules,
                                   "before_sha256": hashlib.sha256(raw).hexdigest(),
                                   "after_sha256": hashlib.sha256(repaired).hexdigest(),
                                   "_before": raw, "_after": repaired})
    return root, candidates


def repair(project, apply=False, backup_dir=None, run_tests=False):
    root, candidates = scan(project)
    report = {"tool": "AuraShield Safe Auto Repair Engine", "version": "1.0.0",
              "project": str(root), "mode": "APPLY" if apply else "PREVIEW",
              "files_detected": len(candidates), "changes": [], "validation": [],
              "logic_errors_auto_fixed": 0}
    backup_root = Path(backup_dir).expanduser() if backup_dir else root / ".aurashield-repair-backups"
    if apply and candidates:
        backup_root.mkdir(parents=True, exist_ok=True)
        if backup_root.is_symlink():
            raise ValueError("Backup directory must not be a symlink")
    for item in candidates:
        rel = Path(item["path"])
        target = root / rel
        entry = {k: v for k, v in item.items() if not k.startswith("_")}
        entry["status"] = "PREVIEW"
        if apply:
            if target.is_symlink() or not target.is_file():
                entry["status"] = "SKIPPED"
                entry["reason"] = "Target changed or became a symlink"
            else:
                current = target.read_bytes()
                if hashlib.sha256(current).hexdigest() != item["before_sha256"]:
                    entry["status"] = "SKIPPED"
                    entry["reason"] = "File changed after scan"
                else:
                    backup = backup_root / (str(rel) + ".bak")
                    backup.parent.mkdir(parents=True, exist_ok=True)
                    if backup.exists() or backup.is_symlink():
                        entry["status"] = "SKIPPED"
                        entry["reason"] = "Backup already exists; refusing overwrite"
                    else:
                        backup.write_bytes(current)
                        fd, temp_name = tempfile.mkstemp(prefix=".aurashield-repair-", dir=str(target.parent))
                        try:
                            with os.fdopen(fd, "wb") as stream:
                                stream.write(item["_after"])
                            os.replace(temp_name, target)
                        finally:
                            if os.path.exists(temp_name):
                                os.unlink(temp_name)
                        entry["status"] = "APPLIED"
                        entry["backup"] = str(backup.relative_to(root)) if backup.is_relative_to(root) else str(backup)
        report["changes"].append(entry)
    if apply:
        py_files = list(root.rglob("*.py"))
        if py_files:
            p = subprocess.run([sys.executable, "-m", "compileall", "-q", "."],
                               cwd=root, capture_output=True, text=True, timeout=120)
            report["validation"].append({"check": "python-compile", "status": "PASS" if p.returncode == 0 else "FAIL",
                                         "returncode": p.returncode, "stderr": p.stderr[-3000:]})
        if run_tests:
            p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
                               cwd=root, capture_output=True, text=True, timeout=600)
            report["validation"].append({"check": "python-unittest", "status": "PASS" if p.returncode == 0 else "FAIL",
                                         "returncode": p.returncode, "stdout": p.stdout[-3000:],
                                         "stderr": p.stderr[-3000:]})
    report["summary"] = ("NO_SAFE_CHANGES_FOUND" if not candidates else
                         ("APPLIED" if apply else "PREVIEW_ONLY"))
    report["limitations"] = [
        "Only trailing whitespace, final newline, and formatting of already-valid JSON are repaired.",
        "Logical bugs, failing assertions, dependency errors, compiler errors, and security findings are reported, not guessed at or auto-fixed.",
        "Applying changes requires --apply; backups are created first and existing backups are never overwritten.",
        "Python unit tests run only when --test is explicitly supplied."
    ]
    return report


def main():
    parser = argparse.ArgumentParser(description="Preview or apply conservative, backed-up source repairs")
    parser.add_argument("--project", required=True)
    parser.add_argument("--apply", action="store_true", help="Apply safe mechanical repairs; default is preview")
    parser.add_argument("--backup-dir")
    parser.add_argument("--test", action="store_true", help="Run Python unit tests after applying repairs")
    args = parser.parse_args()
    try:
        report = repair(args.project, args.apply, args.backup_dir, args.test)
        print(json.dumps(report, indent=2))
        return 1 if any(x.get("status") == "FAIL" for x in report["validation"]) else 0
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"summary": "ERROR", "error": str(exc)}, indent=2))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
