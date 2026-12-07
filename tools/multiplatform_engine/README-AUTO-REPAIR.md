# AuraShield Safe Auto Repair Engine

Version 1.0.0. Python standard library only.

## Use
Preview proposed safe repairs (default; no source changes):
```bash
python tools/multiplatform_engine/auto_repair.py --project ./your-project
```

Apply explicitly, with a backup created before each changed file:
```bash
python tools/multiplatform_engine/auto_repair.py --project ./your-project --apply
```

Apply and then run Python unit tests:
```bash
python tools/multiplatform_engine/auto_repair.py --project ./your-project --apply --test
```

## What it can safely repair
- Trailing spaces and tabs in supported UTF-8 text files.
- Missing final newline.
- Formatting of JSON files only when the existing JSON parses successfully.

It skips symlinks, binary files, files larger than 1 MiB, invalid JSON, and files changed after scanning. Backups are written under `.aurashield-repair-backups/` (or `--backup-dir`) and existing backups are never overwritten. A preview is the default.

## What it does not guess or auto-fix
Logical bugs, failing tests, syntax/compile errors requiring code changes, dependency problems, compiler/toolchain failures, security vulnerabilities, CI configuration, deployment or runtime infrastructure. These are reported for review. It does not call an AI or paid API, execute arbitrary project commands, install packages, or deploy anything.

Python compilation is checked after applying changes when Python files are present. Unit tests run only with `--test`.
