#!/usr/bin/env python3
"""Safe multi-platform project scaffolding and build verification."""
import argparse, json, platform, shutil, subprocess, sys
from pathlib import Path

STARTERS = {
 "ios-swiftui": {"README.md":"SwiftUI starter. Native iOS build requires macOS and Xcode.\n","Sources/App.swift":"import SwiftUI\n@main struct AuraShieldApp: App { var body: some Scene { WindowGroup { ContentView() } } }\n","Sources/ContentView.swift":"import SwiftUI\nstruct ContentView: View { var body: some View { VStack { Image(systemName: \"shield\"); Text(\"AuraShield\") }.padding() } }\n","project.yml":"name: AuraShieldApp\noptions:\n  bundleIdPrefix: com.aurashield\n  deploymentTarget:\n    iOS: \"16.0\"\ntargets:\n  AuraShieldApp:\n    type: application\n    platform: iOS\n    sources: [Sources]\n"},
 "python-cli": {"README.md":"Python starter. Run python -m app and python -m unittest discover -s tests -v.\n","app/__init__.py":"","app/__main__.py":"def main():\n    print(\"AuraShield Linux-ready Python app\")\nif __name__ == \"__main__\": main()\n","tests/test_app.py":"import unittest\nclass StarterTest(unittest.TestCase):\n    def test_ok(self): self.assertTrue(True)\n"},
 "cpp-cmake": {"README.md":"Build with cmake -S . -B build && cmake --build build.\n","CMakeLists.txt":"cmake_minimum_required(VERSION 3.16)\nproject(aurashield LANGUAGES CXX)\nset(CMAKE_CXX_STANDARD 17)\nadd_executable(aurashield src/main.cpp)\n","src/main.cpp":"#include <iostream>\nint main(){ std::cout << \"AuraShield\\n\"; return 0; }\n"},
 "rust-cli": {"README.md":"Build: cargo build; test: cargo test.\n","Cargo.toml":"[package]\nname=\"aurashield\"\nversion=\"0.1.0\"\nedition=\"2021\"\n","src/main.rs":"fn main(){ println!(\"AuraShield\"); }\n"},
 "go-cli": {"README.md":"Build: go build ./...; test: go test ./...\n","go.mod":"module aurashield\n\ngo 1.21\n","main.go":"package main\nimport \"fmt\"\nfunc main(){ fmt.Println(\"AuraShield\") }\n"},
 "shell": {"README.md":"Syntax check with bash -n scripts/main.sh.\n","scripts/main.sh":"#!/usr/bin/env bash\nset -euo pipefail\nprintf \"%s\\n\" \"AuraShield Linux tool\"\n"}
}

def environment():
    names = ["swift", "xcodebuild", "cmake", "c++", "cargo", "rustc", "go", "bash", "shellcheck", "xcodegen"]
    tools = {n: shutil.which(n) is not None for n in names}
    return {"os": platform.system(), "architecture": platform.machine(), "python": platform.python_version(), "tools": tools, "ios_build_capable": platform.system() == "Darwin" and tools["xcodebuild"]}

def scaffold(template, destination):
    root = Path(destination).expanduser()
    if root.exists() and (not root.is_dir() or any(root.iterdir())):
        raise FileExistsError("Destination is not empty; refusing to overwrite: " + str(root))
    root.mkdir(parents=True, exist_ok=True)
    made = []
    for name, body in STARTERS[template].items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists(): raise FileExistsError(str(target))
        target.write_text(body, encoding='utf-8')
        made.append(name)
    return {"template": template, "destination": str(root.resolve()), "created_files": made, "overwrites": 0}

def run(label, args, cwd):
    if not shutil.which(args[0]): return {'step': label, 'status': 'BLOCKED', 'reason': args[0] + ' is not installed'}
    try:
        p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=900, check=False)
        return {'step': label, 'status': 'PASS' if p.returncode == 0 else 'FAIL', 'returncode': p.returncode, 'stdout': p.stdout[-4000:], 'stderr': p.stderr[-4000:], 'command': args}
    except subprocess.TimeoutExpired: return {'step': label, 'status': 'FAIL', 'reason': 'Timed out'}

def verify(project, build=False, test=False, scheme=None):
    root = Path(project).expanduser().resolve()
    if not root.is_dir(): raise FileNotFoundError(str(root))
    manifests = {"swift": any(root.rglob("*.swift")) or any(root.glob("*.xcodeproj")) or any(root.glob("*.xcworkspace")), "python": (root / "pyproject.toml").exists() or (root / "app").is_dir(), "cpp": (root / "CMakeLists.txt").exists(), "rust": (root / "Cargo.toml").exists(), "go": (root / "go.mod").exists(), "shell": any(root.rglob("*.sh"))}
    kinds = [k for k,v in manifests.items() if v]
    if not kinds: return {"project": str(root), "overall": "BLOCKED", "blockers": ["No supported project detected"], "steps": []}
    kind = kinds[0]; steps=[]; env=environment()
    if kind == 'swift':
        if not env['ios_build_capable']: steps.append({'step':'iOS toolchain','status':'BLOCKED','reason':'Native iOS build/test requires macOS with Xcode'})
        else:
            xproj=next(root.glob('*.xcworkspace'), None) or next(root.glob('*.xcodeproj'), None)
            if xproj: steps.append(run('Xcode project listing',['xcodebuild','-list','-project',str(xproj)] if xproj.suffix=='.xcodeproj' else ['xcodebuild','-list','-workspace',str(xproj)],root))
            else: steps.append({'step':'Xcode project','status':'BLOCKED','reason':'Generate an Xcode project from project.yml with XcodeGen first'})
            if (build or test) and scheme:
                action='test' if test else 'build'; steps.append(run('iOS '+action,['xcodebuild',action,'-scheme',scheme,'-destination','generic/platform=iOS Simulator','CODE_SIGNING_ALLOWED=NO'],root))
            elif build or test: steps.append({'step':'iOS build/test','status':'BLOCKED','reason':'Pass --scheme'})
    elif kind == 'python':
        if build: steps.append(run('Python compile',[sys.executable,'-m','compileall','-q','.'],root))
        if test: steps.append(run('Python tests',[sys.executable,'-m','unittest','discover','-s','tests','-v'],root))
    elif kind == 'cpp':
        if build:
            steps.append(run('CMake configure',['cmake','-S','.','-B','build'],root))
            if steps[-1]['status']=='PASS': steps.append(run('CMake build',['cmake','--build','build','--parallel'],root))
        if test: steps.append(run('CTest',['ctest','--test-dir','build','--output-on-failure'],root))
    elif kind == 'rust':
        if build: steps.append(run('Cargo build',['cargo','build'],root))
        if test: steps.append(run('Cargo tests',['cargo','test'],root))
    elif kind == 'go':
        if build: steps.append(run('Go build',['go','build','./...'],root))
        if test: steps.append(run('Go tests',['go','test','./...'],root))
    elif kind == 'shell':
        for f in sorted(root.rglob('*.sh')):
            steps.append(run('Bash syntax '+str(f.relative_to(root)),['bash','-n',str(f)],root))
            if shutil.which('shellcheck'): steps.append(run('ShellCheck '+str(f.relative_to(root)),['shellcheck',str(f)],root))
    states=[s['status'] for s in steps]
    overall='FAIL' if 'FAIL' in states else ('BLOCKED' if 'BLOCKED' in states else ('PASS' if states else 'NOT_RUN'))
    return {"tool":"AuraShield Multi-Platform Coding & Build Engine","version":"1.0.0","project":str(root),"detected":kinds,"environment":env,"steps":steps,"overall":overall,"auto_fix":False,"deployment":False,"read_only_verification":True}

def main():
    ap=argparse.ArgumentParser(description='Safe multi-platform scaffolding and build verification')
    sub=ap.add_subparsers(dest='action',required=True)
    sub.add_parser('env')
    s=sub.add_parser('scaffold'); s.add_argument('--template',choices=sorted(STARTERS),required=True); s.add_argument('--destination',required=True)
    v=sub.add_parser('verify'); v.add_argument('--project',required=True); v.add_argument('--build',action='store_true'); v.add_argument('--test',action='store_true'); v.add_argument('--scheme')
    a=ap.parse_args()
    try:
        if a.action=='env': report={'environment':environment()}
        elif a.action=='scaffold': report=scaffold(a.template,a.destination)
        else: report=verify(a.project,a.build,a.test,a.scheme)
        print(json.dumps(report,indent=2)); return 1 if report.get('overall')=='FAIL' else 0
    except (OSError,ValueError) as e:
        print(json.dumps({'overall':'ERROR','error':str(e)},indent=2)); return 2

if __name__=='__main__': raise SystemExit(main())