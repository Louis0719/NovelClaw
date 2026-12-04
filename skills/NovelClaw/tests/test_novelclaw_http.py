"""HTTP behavior for the NovelClaw writing console and agent API.

The app stays in WEB_MODELLESS_MODE, so these tests never start a generation
worker. Session auth uses the same signed cookie the portal would send.
"""
from __future__ import annotations

import base64
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote_plus

import pytest
from fastapi.testclient import TestClient
from itsdangerous import TimestampSigner
from sqlalchemy import select
from sqlalchemy.orm import Session

from local_web_portal.app.db import SessionLocal, auth_engine
from local_web_portal.app.main import _memory_index_candidates, app
from local_web_portal.app.models import ApiCredential, Base, GenerationJob, IdeaCopilotSession, User
from local_web_portal.app.security import decrypt_api_key
from local_web_portal.app.settings import RUNS_DIR


def _sign_session(payload: dict) -> str:
    signer = TimestampSigner(os.environ["APP_SESSION_SECRET"])
    data = base64.b64encode(json.dumps(payload).encode("utf-8"))
    return signer.sign(data).decode("utf-8")


def _agent_headers() -> dict:
    return {"X-API-Key": os.environ["APP_AGENT_API_KEY"]}


def _ensure_auth_user() -> None:
    Base.metadata.create_all(bind=auth_engine)
    with Session(auth_engine) as db:
        if db.get(User, 42) is None:
            db.add(User(
                id=42,
                email="reader@example.com",
                password_hash="preview-mode",
                created_at=datetime.now(timezone.utc),
            ))
            db.commit()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def authed(client):
    _ensure_auth_user()
    client.cookies.set("session", _sign_session({"uid": 42}))
    home = client.get("/dashboard")
    assert home.status_code == 200, home.text
    return client


def test_health_and_anonymous_entry_stay_on_the_portal(client):
    health = client.get("/healthz")
    assert health.status_code == 200
    assert health.json() == {"ok": True}

    root = client.get("/", follow_redirects=False)
    assert root.status_code == 303
    assert root.headers["location"].endswith("/select-mode")

    login = client.get("/login", follow_redirects=False)
    assert login.status_code == 303
    assert login.headers["location"].endswith("/select-mode")
    portal = client.get("/select-mode", follow_redirects=False)
    assert portal.status_code == 303
    assert portal.headers["location"].endswith(":8010/select-mode")

    dashboard = client.get("/dashboard", follow_redirects=False)
    assert dashboard.status_code == 303
    assert dashboard.headers["location"].endswith("/login")


def test_agent_api_rejects_missing_and_wrong_keys_and_can_be_disabled(client):
    from local_web_portal.app.settings import settings

    missing = client.get("/api/v1/health")
    assert missing.status_code == 401
    wrong = client.get("/api/v1/health", headers={"X-API-Key": "not-the-key"})
    assert wrong.status_code == 401

    original = settings.agent_api_key
    object.__setattr__(settings, "agent_api_key", "")
    try:
        disabled = client.get("/api/v1/health")
    finally:
        object.__setattr__(settings, "agent_api_key", original)
    assert disabled.status_code == 503
    assert "disabled" in disabled.json()["detail"].lower()


def test_agent_api_stores_a_provider_key_and_a_queued_story_without_starting_it(client):
    headers = _agent_headers()
    health = client.get("/api/v1/health", headers=headers)
    assert health.json()["ok"] is True
    assert health.json()["modelless_mode"] is True

    invalid = client.post("/api/v1/providers", headers=headers, json={"slug": "x", "base_url": "http://127.0.0.1:9/v1", "model": "stub"})
    assert invalid.status_code == 400
    incomplete = client.post("/api/v1/providers", headers=headers, json={"slug": "local-lab", "base_url": "http://127.0.0.1:9/v1"})
    assert incomplete.status_code == 400

    saved = client.post(
        "/api/v1/providers",
        headers=headers,
        json={
            "slug": "local-lab",
            "label": "Local Lab",
            "base_url": "http://127.0.0.1:9/v1",
            "model": "stub-model",
            "wire_api": "chat",
            "api_key": "sk-test-secret-value",
        },
    )
    assert saved.status_code == 200
    providers = client.get("/api/v1/providers", headers=headers).json()["providers"]
    lab = next(item for item in providers if item["slug"] == "local-lab")
    assert lab["has_api_key"] is True
    assert lab["model"] == "stub-model"
    assert "sk-test-secret-value" not in json.dumps(lab)
    assert lab["key_hint"].startswith("sk-t")

    with SessionLocal() as db:
        cred = db.execute(select(ApiCredential).where(ApiCredential.provider == "local-lab")).scalar_one()
        assert decrypt_api_key(cred.encrypted_key) == "sk-test-secret-value"

    missing_premise = client.post("/api/v1/stories", headers=headers, json={"title": "no premise"})
    assert missing_premise.status_code == 400

    created = client.post(
        "/api/v1/stories",
        headers=headers,
        json={
            "premise": "A lockkeeper guards a gate that opens only in rain.",
            "title": "Dry Bell",
            "genre": "fantasy",
            "start": False,
        },
    )
    assert created.status_code == 201
    story = created.json()
    assert story["status"] == "queued"
    assert "Dry Bell" in story["premise"]
    assert "fantasy" in story["premise"]
    assert story["run_id"] == ""

    fetched = client.get(f"/api/v1/stories/{story['story_id']}", headers=headers)
    assert fetched.json()["story_id"] == story["story_id"]

    blocked = client.post(f"/api/v1/stories/{story['story_id']}/start", headers=headers)
    assert blocked.status_code == 409
    assert "WEB_MODELLESS_MODE" in blocked.json()["detail"]

    run_id = "pytest-agent-story"
    chapter_dir = RUNS_DIR / run_id / "chapters"
    chapter_dir.mkdir(parents=True)
    (chapter_dir / "chapter_01_iter_01_final.txt").write_text("The gate stayed shut.\n", encoding="utf-8")
    with SessionLocal() as db:
        job = db.get(GenerationJob, story["story_id"])
        job.run_id = run_id
        db.commit()

    chapters = client.get(f"/api/v1/stories/{story['story_id']}/chapters", headers=headers)
    assert chapters.json()["chapter_count"] == 1
    assert "gate stayed shut" in chapters.json()["chapters"][0]["content"]
    exported = client.get(f"/api/v1/stories/{story['story_id']}/export", headers=headers)
    assert exported.status_code == 200
    assert "gate stayed shut" in exported.text

    canceled = client.post(f"/api/v1/stories/{story['story_id']}/cancel", headers=headers)
    assert canceled.json()["canceled"] is True
    assert canceled.json()["story"]["status"] == "canceled"
    again = client.post(f"/api/v1/stories/{story['story_id']}/cancel", headers=headers)
    assert again.json()["canceled"] is False


def test_console_session_syncs_portal_user_and_routes_the_workspace(authed):
    with SessionLocal() as db:
        shadow = db.get(User, 42)
        assert shadow is not None
        assert shadow.email == "reader@example.com"

    assert "Mission control" in authed.get("/dashboard").text
    assert "New conversation" in authed.get("/console/chat").text

    tasks = authed.get("/console/tasks", follow_redirects=False)
    assert tasks.status_code == 303
    assert "Claw runs are now shown directly" in unquote_plus(tasks.headers["location"])

    workspace = authed.get("/console/workspace", follow_redirects=False)
    assert "/console/manuscript" in workspace.headers["location"]
    read_page = authed.get("/console/manuscript/read")
    assert read_page.status_code == 200
    assert "Plot beats" in read_page.text

    memory = authed.get("/console/memory", follow_redirects=True)
    assert memory.status_code == 200
    assert "Story Premise" in memory.text

    skills = authed.get("/console/skills")
    assert "plot_strategy" in skills.text
    assert "Each capability directly controls the OpenClaw tool list." in skills.text

    blocked = authed.post("/capabilities/draft_chapter/toggle", data={"enabled": "0"}, follow_redirects=False)
    assert blocked.status_code == 303
    assert "cannot be disabled" in unquote_plus(blocked.headers["location"])

    toggled = authed.post("/capabilities/plot_strategy/toggle", data={"enabled": "0"}, follow_redirects=True)
    assert toggled.status_code == 200
    assert "Plot Strategy disabled" in unquote_plus(str(toggled.url))
    assert 'action="/capabilities/plot_strategy/toggle"' in toggled.text or "plot_strategy" in toggled.text
    enable_button = toggled.text.split("plot_strategy", 1)[1][:800]
    assert "Enable" in enable_button

    rejected = authed.post(
        "/idea-copilot/start",
        data={"idea": "A rainy gate.", "provider": "deepseek"},
        headers={"x-requested-with": "fetch"},
    )
    assert rejected.status_code == 409
    assert rejected.json()["ok"] is False
    with SessionLocal() as db:
        assert db.query(IdeaCopilotSession).count() == 0

    language = authed.post(
        "/ui-language",
        data={"lang": "zh", "next": "https://evil.example/phish"},
        follow_redirects=False,
    )
    assert language.status_code == 303
    assert "evil.example" not in language.headers["location"]
    assert language.headers["location"].endswith("/console/chat")
    assert "任务台" in authed.get("/console/chat").text


def test_memory_bank_and_chapter_edits_are_scoped_to_the_signed_in_user(authed):
    run_id = "pytest-harbor-memory"
    other_run = "pytest-other-memory"
    index_path = Path(_memory_index_candidates(run_id)[0])
    try:
        with SessionLocal() as db:
            owner = db.get(User, 42)
            assert owner is not None
            if db.get(User, 99) is None:
                db.add(User(
                    id=99,
                    email="other@example.com",
                    password_hash="x",
                    created_at=datetime.now(timezone.utc),
                ))
            db.add(GenerationJob(
                user_id=42,
                provider="deepseek",
                idea="harbor",
                status="succeeded",
                run_id=run_id,
            ))
            db.add(GenerationJob(
                user_id=99,
                provider="deepseek",
                idea="elsewhere",
                status="succeeded",
                run_id=other_run,
            ))
            db.commit()

        missing = authed.get(f"/api/runs/{other_run}/memory-banks")
        assert missing.status_code == 404
        empty = authed.post(
            f"/api/runs/{run_id}/memory-banks/story_premise/entries",
            json={"content": "   "},
        )
        assert empty.status_code == 400
        unknown = authed.post(
            f"/api/runs/{run_id}/memory-banks/not-a-bank/entries",
            json={"content": "nope"},
        )
        assert unknown.status_code == 404

        created = authed.post(
            f"/api/runs/{run_id}/memory-banks/story_premise/entries",
            json={"content": "The gate opens only in rain.", "topic": "harbor", "chapter": 1},
        )
        assert created.status_code == 200
        entry = created.json()["entry"]
        assert entry["content"] == "The gate opens only in rain."
        assert entry["metadata"]["manual_edit"] is True
        assert index_path.is_file()

        listed = authed.get(f"/api/runs/{run_id}/memory-banks").json()
        premise = next(group for group in listed["groups"] if group["slug"] == "premise")
        bank = next(item for item in premise["banks"] if item["slug"] == "story_premise")
        assert any(item["content"] == "The gate opens only in rain." for item in bank["entries"])

        updated = authed.post(
            f"/api/runs/{run_id}/memory-banks/story_premise/entries/{entry['id']}",
            json={"content": "The gate opens only in rain, never in fog."},
        )
        assert updated.json()["entry"]["content"].endswith("never in fog.")
        saved = json.loads(index_path.read_text(encoding="utf-8"))
        assert saved["claw"]["story_premise"][-1]["content"].endswith("never in fog.")

        chapter_dir = RUNS_DIR / run_id / "chapters"
        chapter_dir.mkdir(parents=True)
        chapter_path = chapter_dir / "chapter_01_iter_01_final.txt"
        chapter_path.write_text("old chapter\n", encoding="utf-8")
        edited = authed.post(
            f"/api/runs/{run_id}/chapters/1/content",
            json={"content": "The lockkeeper counted another dry day."},
        )
        assert edited.status_code == 200
        assert edited.json()["chapter"]["chapter"] == 1
        assert chapter_path.read_text(encoding="utf-8").startswith("The lockkeeper counted")
        blank = authed.post(f"/api/runs/{run_id}/chapters/1/content", json={"content": "  "})
        assert blank.status_code == 400
    finally:
        shutil.rmtree(index_path.parent, ignore_errors=True)
