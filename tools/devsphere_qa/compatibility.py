"""Compatibility bridge: run the legacy DevSphere structure audit beside Turbo Inspector."""
from __future__ import annotations
from pathlib import Path
from typing import Any

from tools.devsphere_qa.audit import audit as legacy_audit
from tools.devsphere_qa.turbo_inspector import inspect as turbo_inspect


def inspect_with_legacy_profile(root: Path, workers: int | None = None) -> dict[str, Any]:
    """Run both inspectors read-only and return separate, attributable results."""
    root = root.resolve()
    legacy = legacy_audit(root)
    turbo = turbo_inspect(root, workers=workers)
    statuses = {legacy["status"], turbo["status"]}
    combined_status = "FAIL" if "FAIL" in statuses else ("WARN" if "WARN" in statuses else "PASS")
    return {
        "tool": "AuraShield Inspector Compatibility Bridge",
        "mode": "read-only",
        "source_modified": False,
        "status": combined_status,
        "legacy_devsphere_audit": legacy,
        "high_speed_inspector": turbo,
        "notes": [
            "Legacy audit checks expected AuraShield DevSphere project structure and tagline.",
            "Turbo Inspector scans supported source/configuration files and platform markers.",
            "Results remain separate so one tool's coverage is not mistaken for the other's.",
            "Neither result certifies native platform builds or runtime behavior."
        ]
    }
