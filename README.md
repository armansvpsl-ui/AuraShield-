# AuraShield DevSphere QA Toolkit — GitHub verification harness

This repository branch contains the read-only QA toolkit and its unit tests for isolated GitHub Actions verification.

It does **not** contain the AuraShield DevSphere application source. The full application remains in its GitLab project.

Run:
- `python -m unittest discover -s tests -v`
- `python -m py_compile tools/devsphere_qa/audit.py tests/test_audit.py`

See [README-QA-TOOLKIT.md](README-QA-TOOLKIT.md) for scope and safety limitations.
