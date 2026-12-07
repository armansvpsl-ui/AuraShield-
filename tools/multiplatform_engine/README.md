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

## iOS requirements
Native iOS build/test requires macOS and Xcode. The SwiftUI starter includes project.yml; create an Xcode project using XcodeGen on macOS, then run verify with --build or --test and --scheme NAME. No signing, publishing or deployment is performed.

## Safety
- Scaffolding refuses non-empty destinations; no source file is overwritten.
- Build/test commands run only when explicitly requested.
- No automatic repair, dependency installation, arbitrary shell execution, signing, publishing, deployment or CI dispatch.
- Build tools may create normal build/cache output folders.
- Linux build checks require the relevant compiler/runtime to be installed.
- Reports include toolchain availability, step status and bounded error output.

## Tests
```bash
python -m unittest tests.test_multiplatform_engine -v
```