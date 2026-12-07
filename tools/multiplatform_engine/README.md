# AuraShield Multi-Platform Coding & Build Engine

Version 1.0.0. Python standard library only.

## Supported project starters
- ios-swiftui: SwiftUI starter sources and XcodeGen project.yml
- python-cli, cpp-cmake, rust-cli, go-cli, shell: Linux-oriented starters

## Commands
```bash
python tools/multiplatform_engine/devsphere_engine.py env
python tools/multiplatform_engine/devsphere_engine.py scaffold --template python-cli --destination ./my-app
python tools/multiplatform_engine/devsphere_engine.py verify --project ./my-app --build --test
```

Replace python-cli with ios-swiftui, cpp-cmake, rust-cli, go-cli, or shell to create another starter.

## Safe automatic repair
The separate Safe Auto Repair Engine previews conservative fixes by default:
```bash
python tools/multiplatform_engine/auto_repair.py --project ./my-app
```
To apply the listed mechanical fixes, explicitly add `--apply`; backups are created first. Add `--test` to run Python unit tests after applying. See [README-AUTO-REPAIR.md](README-AUTO-REPAIR.md) for exact scope and limitations.

## iOS requirements
Native iOS build/test requires macOS and Xcode. The SwiftUI starter includes project.yml; create an Xcode project using XcodeGen on macOS, then run verify with --build or --test and --scheme NAME. No signing, publishing or deployment is performed.

## Safety
- Scaffolding refuses non-empty destinations; no source file is overwritten.
- Build/test commands run only when explicitly requested.
- Automatic repair is preview-only by default and applies only conservative formatting fixes with backups after explicit --apply.
- Logical bugs, failing tests, compiler errors, dependency problems and security findings are not guessed at or auto-fixed.
- No dependency installation, arbitrary shell execution, signing, publishing, deployment or CI dispatch.
- Build tools may create normal build/cache output folders.
- Linux build checks require the relevant compiler/runtime to be installed.
- Reports include toolchain availability, step status and bounded error output.

## Tests
```bash
python -m unittest discover -s tests -v
```
