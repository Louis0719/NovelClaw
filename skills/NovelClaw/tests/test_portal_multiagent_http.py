"""Behavioral checks for the portal and MultiAgent services.

Those apps share the import names `local_web_portal`, `config`, and `agents`
with NovelClaw, so each check runs in a fresh interpreter.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

CHECKS = Path(__file__).resolve().parent / "service_checks"


def _run(script: str) -> None:
    completed = subprocess.run(
        [sys.executable, str(CHECKS / script)],
        cwd=CHECKS,
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise AssertionError(
            f"{script} failed with exit {completed.returncode}\n"
            f"--- stdout ---\n{completed.stdout}\n--- stderr ---\n{completed.stderr}"
        )


def test_auth_portal_selects_a_workspace_and_blocks_open_redirects():
    _run("auth_portal_behavior.py")


def test_multiagent_routes_language_and_encrypts_provider_keys():
    _run("multiagent_behavior.py")
