# AuraShield DevSphere QA Toolkit — GitHub verification harness

This repository branch contains the read-only QA toolkit and its unit tests for isolated GitHub Actions verification.

It does **not** contain the AuraShield DevSphere application source. The full application remains in its GitLab project.

Run:
- `python -m unittest discover -s tests -v`
- `python -m py_compile tools/devsphere_qa/turbo_inspector.py tools/devsphere_qa/mcp_server.py`
- `python tools/devsphere_qa/turbo_inspector.py --root . --workers 8 --max-file-mb 2 --report reports/inspector-report.json`

See [README-QA-TOOLKIT.md](README-QA-TOOLKIT.md) for scope, supported parsers, safety limitations, and the distinction between this toolkit repository and the private DevSphere application source.
