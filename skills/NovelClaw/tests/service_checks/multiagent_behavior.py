"""Run the MultiAgent service in-process. Invoked as a subprocess so its
top-level package names do not collide with NovelClaw."""
from __future__ import annotations

import base64
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[2] / "apps" / "multiagent"
sys.path.insert(0, str(APP_ROOT))

ISOLATION = Path(tempfile.mkdtemp(prefix="multiagent-pytest-"))
os.environ["APP_DATABASE_URL"] = f"sqlite:///{(ISOLATION / 'multiagent.db').as_posix()}"
os.environ["APP_RUNS_DIR"] = str(ISOLATION / "runs")
os.environ["APP_SESSION_SECRET"] = "multiagent-behavioral-test-secret"
os.environ["APP_ENCRYPTION_KEY"] = base64.urlsafe_b64encode(b"abcdef0123456789abcdef0123456789").decode()
os.environ["APP_SESSION_COOKIE_NAME"] = "session"
os.environ["WEB_UI_LANGUAGE"] = "en"
os.environ["VECTOR_DB_PATH"] = str(ISOLATION / "vector_db")
os.environ["MEMORY_ONLY_MODE"] = "1"
os.environ["ENABLE_RAG"] = "0"
os.environ["DISABLE_EMBEDDING_DOWNLOADS"] = "1"
os.environ["LLM_API_KEY"] = ""
os.environ["DEEPSEEK_API_KEY"] = ""
os.environ["OPENAI_API_KEY"] = ""
os.environ["CODEX_API_KEY"] = ""

from fastapi.testclient import TestClient  # noqa: E402
from itsdangerous import TimestampSigner  # noqa: E402
from sqlalchemy import select  # noqa: E402

from local_web_portal.app.db import SessionLocal  # noqa: E402
from local_web_portal.app.i18n import normalize_locale, translate  # noqa: E402
from local_web_portal.app.main import app  # noqa: E402
from local_web_portal.app.models import ApiCredential, User  # noqa: E402
from local_web_portal.app.security import decrypt_api_key  # noqa: E402


def _sign_session(payload: dict) -> str:
    signer = TimestampSigner(os.environ["APP_SESSION_SECRET"])
    data = base64.b64encode(json.dumps(payload).encode("utf-8"))
    return signer.sign(data).decode("utf-8")


def main() -> None:
    assert normalize_locale("zh-Hans") == "zh-CN"
    assert normalize_locale("en-GB") == "en"
    assert normalize_locale("fr") == "en"
    assert translate("common.logout", "en") == "Logout"
    assert translate("common.logout", "zh-CN") == "退出登录"
    assert translate("missing.key", "en") == "missing.key"

    with TestClient(app) as client:
        health = client.get("/healthz")
        assert health.status_code == 200, health.text
        assert health.json() == {"ok": True}

        root = client.get("/", follow_redirects=False)
        assert root.status_code == 303
        assert root.headers["location"].endswith("/select-mode")
        portal = client.get("/select-mode", follow_redirects=False)
        assert portal.status_code == 303
        assert portal.headers["location"].endswith(":8010/select-mode")

        dashboard = client.get("/dashboard", follow_redirects=False)
        assert dashboard.status_code == 303
        assert dashboard.headers["location"].endswith("/login")
        login = client.get("/login", follow_redirects=False)
        assert login.status_code == 303
        assert login.headers["location"].endswith("/select-mode")

        external = client.post(
            "/language",
            data={"locale": "zh-CN", "next": "https://evil.example/phish"},
            follow_redirects=False,
        )
        assert external.status_code == 303
        assert "evil.example" not in external.headers["location"]
        relative = client.post(
            "/language",
            data={"locale": "zh-CN", "next": "/providers"},
            follow_redirects=False,
        )
        assert relative.headers["location"].endswith("/providers")

        with SessionLocal() as db:
            db.add(User(
                email="writer@example.com",
                password_hash="not-used",
                created_at=datetime.now(timezone.utc),
            ))
            db.commit()
            user_id = db.execute(select(User).where(User.email == "writer@example.com")).scalar_one().id

        client.cookies.set("session", _sign_session({"uid": user_id}))
        page = client.get("/dashboard")
        assert page.status_code == 200, page.text

        hidden = client.post(
            "/api-keys",
            data={"provider": "deepseek", "api_key": "sk-multiagent-test", "next": "/providers"},
            follow_redirects=False,
        )
        assert hidden.status_code == 303
        assert "unsupported" in hidden.headers["location"]

        os.environ["WEB_BUILTIN_PROVIDERS"] = "deepseek,openai,codex"
        short = client.post(
            "/api-keys",
            data={"provider": "deepseek", "api_key": "too-short", "next": "/providers"},
            follow_redirects=False,
        )
        assert short.status_code == 303, short.text
        assert "key_short" in short.headers["location"], short.headers["location"]
        unknown = client.post(
            "/api-keys",
            data={"provider": "not-a-provider", "api_key": "123456789012", "next": "/providers"},
            follow_redirects=False,
        )
        assert "unsupported" in unknown.headers["location"]

        saved = client.post(
            "/api-keys",
            data={"provider": "deepseek", "api_key": "sk-multiagent-test", "next": "/providers"},
            follow_redirects=False,
        )
        assert saved.status_code == 303
        assert "key_saved" in saved.headers["location"]
        with SessionLocal() as db:
            cred = db.execute(select(ApiCredential).where(ApiCredential.provider == "deepseek")).scalar_one()
            assert decrypt_api_key(cred.encrypted_key) == "sk-multiagent-test"
            assert cred.key_hint.startswith("sk-m")
            assert "sk-multiagent-test" not in cred.key_hint


if __name__ == "__main__":
    main()
