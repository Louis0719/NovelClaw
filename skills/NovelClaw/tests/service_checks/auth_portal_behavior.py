"""Run the auth portal in-process. Invoked as a subprocess so its package name
does not collide with the NovelClaw or MultiAgent apps."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[2] / "apps" / "auth-portal"
sys.path.insert(0, str(APP_ROOT))

ISOLATION = Path(tempfile.mkdtemp(prefix="auth-portal-pytest-"))
os.environ["APP_DATABASE_URL"] = f"sqlite:///{(ISOLATION / 'auth.db').as_posix()}"
os.environ["APP_SESSION_SECRET"] = "portal-behavioral-test-secret"
os.environ["APP_SESSION_COOKIE_NAME"] = "session"
os.environ["WEB_UI_LANGUAGE"] = "en"
os.environ["APP_MULTIAGENT_URL"] = ""
os.environ["APP_CLAW_URL"] = ""
os.environ["APP_MULTIAGENT_PORT"] = "8011"
os.environ["APP_CLAW_PORT"] = "8012"
os.environ["APP_PREVIEW_USER_EMAIL"] = "preview@novelclaw.local"

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from local_web_portal.app.db import SessionLocal  # noqa: E402
from local_web_portal.app.main import app  # noqa: E402
from local_web_portal.app.models import User  # noqa: E402


def main() -> None:
    with TestClient(app) as client:
        health = client.get("/healthz")
        assert health.status_code == 200, health.text
        assert health.json() == {"ok": True}

        root = client.get("/", follow_redirects=False)
        assert root.status_code == 303
        assert root.headers["location"].endswith("/select-mode")

        for legacy in ("/login", "/register", "/verify-email", "/forgot-password", "/reset-password"):
            response = client.get(legacy, follow_redirects=False)
            assert response.status_code == 303, legacy
            assert response.headers["location"].endswith("/select-mode"), legacy

        page = client.get("/select-mode")
        assert page.status_code == 200
        assert "Start here and choose your novel workspace" in page.text
        assert "Open MultiAgent" in page.text
        assert "Current preview: Not selected" in page.text
        with SessionLocal() as db:
            user = db.execute(select(User).where(User.email == "preview@novelclaw.local")).scalar_one()
            assert user.password_hash == "preview-mode"

        stolen = client.post(
            "/ui-language",
            data={"lang": "zh", "next": "https://evil.example/phish"},
            follow_redirects=False,
        )
        assert stolen.status_code == 303
        assert "evil.example" not in stolen.headers["location"]
        assert stolen.headers["location"].endswith("/select-mode")
        chinese = client.get("/select-mode")
        assert "从这里开始，选择你的小说工作台" in chinese.text

        protocol_relative = client.post(
            "/ui-language",
            data={"lang": "en", "next": "//evil.example"},
            follow_redirects=False,
        )
        assert "evil.example" not in protocol_relative.headers["location"]
        english = client.get("/select-mode")
        assert "Start here and choose your novel workspace" in english.text

        mode_b = client.get("/mode-b", follow_redirects=False)
        assert mode_b.status_code == 303
        assert mode_b.headers["location"].endswith(":8012/dashboard")
        selected = client.get("/select-mode")
        assert "NovelClaw Workspace" in selected.text

        mode_a = client.get("/mode-a", follow_redirects=False)
        assert mode_a.headers["location"].endswith(":8011/dashboard")
        assert "MultiAgent Novel Workspace" in client.get("/select-mode").text

        logged_out = client.post("/logout", follow_redirects=False)
        assert logged_out.status_code == 303
        assert logged_out.headers["location"].endswith("/select-mode")
        after = client.get("/select-mode")
        assert "Not selected" in after.text


if __name__ == "__main__":
    main()
