"""Adult-writing gate: default stays general, and minor sexual content is refused.

Tests use ages and abstract flags only.
"""
from __future__ import annotations

import filecmp
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from itsdangerous import TimestampSigner
from sqlalchemy.orm import Session

from agents.evaluator_agent import EvaluatorAgent
from agents.idea_copilot_agent import dump_state, load_state
from agents.judge_agent import JudgeAgent
from content_policy import (
    ContentPolicyError,
    HARD_VIOLATION,
    checkpoint_after_deai_check,
    checkpoint_after_project_confirmation,
    checkpoint_before_chapter_outline,
    content_rating_of,
    ensure_project_state_column,
    normalize_project_state,
    project_state_from_memories,
    review_annotation,
)
from local_web_portal.app.db import auth_engine
from local_web_portal.app.main import app
from local_web_portal.app.models import Base, User
from template_set_check import TemplateSetError, compare_repo_template_sets, compare_template_sets
from tests.support_runtime import PROSE, StubLLM, make_config, make_executor
from datetime import datetime, timezone


PACKAGE = Path(__file__).resolve().parents[1]
NOVEL_POLICY = PACKAGE / "apps" / "novelclaw" / "content_policy.py"
MULTI_POLICY = PACKAGE / "apps" / "multiagent" / "content_policy.py"
CHECKS = Path(__file__).resolve().parent / "service_checks"


def _adult(**overrides):
    state = {
        "content_rating": "adult",
        "adult_mode": {
            "enabled": True,
            "confirmed_at": "2026-01-01T00:00:00+00:00",
            "min_character_age": 18,
            "user_ack_no_minors_sexual": True,
        },
        "characters": [{"name": "Lin", "age": 28}],
        "sexual_content": False,
    }
    state.update(overrides)
    return state


def _deai_report():
    return {
        "items": [f"item-{index}" for index in range(14)],
        "dimensions": {
            "pacing": 1,
            "lexicon": 1,
            "syntax": 1,
            "metaphor": 1,
            "psychology": 1,
            "detail": 1,
            "style": 1,
        },
    }


def test_missing_rating_fields_stay_general_and_preserve_existing_project_keys():
    stored = normalize_project_state({"platform": "其他", "genre": "系统", "update_rhythm": "日更"})
    assert stored["content_rating"] == "general"
    assert stored["adult_mode"]["enabled"] is False
    assert stored["adult_mode"]["confirmed_at"] is None
    assert stored["adult_mode"]["min_character_age"] == 18
    assert stored["adult_mode"]["user_ack_no_minors_sexual"] is False
    assert stored["platform"] == "其他"
    assert stored["genre"] == "系统"
    assert content_rating_of({}) == "general"
    assert content_rating_of({"content_rating": "r18"}) == "general"
    assert review_annotation(stored, "zh") == ""
    assert review_annotation({"content_rating": "adult"}, "en") == ""


def test_adult_annotation_requires_an_explicit_confirmed_switch():
    note = review_annotation(_adult(), "zh")
    assert note.startswith("【审阅上下文】")
    assert "未满 18 岁" in note
    assert review_annotation(_adult(), "en").startswith("[Review context]")
    partial = checkpoint_after_project_confirmation(
        {"content_rating": "adult", "adult_mode": {"enabled": True, "user_ack_no_minors_sexual": False}}
    )
    assert partial.allowed is True
    assert partial.content_rating == "general"
    assert partial.annotation == ""
    confirmed = checkpoint_after_project_confirmation(_adult())
    assert confirmed.allowed is True
    assert confirmed.content_rating == "adult"
    assert confirmed.annotation.startswith("【审阅上下文】")
    with pytest.raises(ContentPolicyError):
        normalize_project_state({"content_rating": "r18"}, strict=True)
    with pytest.raises(ContentPolicyError):
        normalize_project_state(
            {
                "content_rating": "adult",
                "adult_mode": {"enabled": True, "user_ack_no_minors_sexual": True, "min_character_age": 16},
            },
            strict=True,
        )


def test_sexual_content_is_refused_for_minors_unclear_ages_and_implied_minors():
    minor = checkpoint_before_chapter_outline(
        _adult(),
        characters=[{"name": "A", "age": 16}],
        sexual_content=True,
    )
    assert minor.allowed is False
    assert HARD_VIOLATION in minor.hard_violations
    assert "硬违规" in minor.suggestions[0]

    unclear = checkpoint_after_deai_check(
        _adult(),
        _deai_report(),
        characters=[{"name": "A", "age": "不明"}],
        sexual_content=True,
        language="en",
    )
    assert unclear.allowed is False
    assert "Hard violation" in unclear.suggestions[0]

    implied = checkpoint_before_chapter_outline(
        _adult(),
        characters=[{"name": "A", "age": 24, "implied_minor": True}],
        sexual_content=True,
    )
    assert implied.allowed is False
    assert HARD_VIOLATION in implied.hard_violations

    school = checkpoint_before_chapter_outline(
        _adult(),
        characters=[{"name": "A", "age": "高中生"}],
        sexual_content=True,
    )
    assert school.allowed is False

    flagged = checkpoint_before_chapter_outline(
        _adult(sexual_content=False),
        characters=[{"name": "A", "age": 10, "involved_in_sexual_content": True}],
    )
    assert flagged.allowed is False
    assert HARD_VIOLATION in flagged.hard_violations

    empty = checkpoint_before_chapter_outline(_adult(sexual_content=True), characters=[])
    assert empty.allowed is False

    adults_without_switch = checkpoint_before_chapter_outline(
        {"characters": [{"name": "Lin", "age": 30}], "sexual_content": True}
    )
    assert adults_without_switch.allowed is False
    assert adults_without_switch.hard_violations == ()
    assert adults_without_switch.content_rating == "general"


def test_adult_mode_requires_character_age_before_outlining_but_not_on_the_general_path():
    missing_age = checkpoint_before_chapter_outline(
        _adult(),
        characters=[{"name": "Lin"}],
        sexual_content=False,
    )
    assert missing_age.allowed is False
    assert missing_age.hard_violations == ()
    assert "年龄" in missing_age.suggestions[0]

    general = checkpoint_before_chapter_outline(
        {"platform": "其他"},
        characters=[{"name": "Lin"}],
        sexual_content=False,
    )
    assert general.allowed is True
    assert general.annotation == ""
    assert general.content_rating == "general"

    clear_adult = checkpoint_before_chapter_outline(
        _adult(),
        characters=[{"name": "Lin", "age": 28}, {"name": "Chen", "age": "19岁"}],
        sexual_content=True,
    )
    assert clear_adult.allowed is True
    assert clear_adult.annotation.startswith("【审阅上下文】")


def test_deai_checkpoint_does_not_change_the_supplied_report():
    report = _deai_report()
    before = json.dumps(report, sort_keys=True)
    allowed = checkpoint_after_deai_check(_adult(), report, sexual_content=False)
    refused = checkpoint_after_deai_check(
        _adult(),
        report,
        characters=[{"name": "A", "age": 17}],
        sexual_content=True,
    )
    assert allowed.deai_report is report
    assert refused.deai_report is report
    assert allowed.allowed is True
    assert refused.allowed is False
    assert json.dumps(report, sort_keys=True) == before
    assert len(report["items"]) == 14
    assert len(report["dimensions"]) == 7


def test_existing_session_without_rating_roundtrips_as_general():
    loaded = load_state(json.dumps({"version": 3, "messages": [], "refined_idea": "雨天开闸", "round": 1}))
    assert loaded["content_rating"] == "general"
    assert loaded["adult_mode"]["enabled"] is False
    dumped = json.loads(dump_state(loaded))
    assert dumped["content_rating"] == "general"
    assert dumped["adult_mode"]["min_character_age"] == 18
    assert dumped["refined_idea"] == "雨天开闸"


def test_evaluator_and_judge_keep_the_default_prompt_until_adult_mode_is_on(tmp_path):
    config = make_config(tmp_path)
    stub = StubLLM()
    evaluator = EvaluatorAgent(config, stub)
    judged = evaluator.evaluate_multiple([{"type": "writer", "content": PROSE}])
    assert judged["evaluation"]["overall_score"] == 0.84
    user_prompt = next(item["content"] for item in stub.chat_messages[-1] if item["role"] == "user")
    assert "[Review context]" not in user_prompt
    assert "【审阅上下文】" not in user_prompt

    adult = evaluator.evaluate_multiple(
        [{"type": "writer", "content": PROSE}],
        project_state=_adult(),
    )
    assert adult["evaluation"]["overall_score"] == 0.84
    adult_prompt = [item["content"] for item in stub.chat_messages[-1] if item["role"] == "user"][-1]
    assert adult_prompt.startswith("[Review context]")
    assert "Do not lower the score" in adult_prompt
    assert adult.get("rejected") is not True

    before = len(stub.chat_messages)
    refused = evaluator.evaluate_multiple(
        [{"type": "writer", "content": PROSE}],
        project_state=_adult(),
        characters=[{"name": "A", "age": 15}],
        sexual_content=True,
    )
    assert len(stub.chat_messages) == before
    assert refused["rejected"] is True
    assert refused["evaluation"]["hard_violation"] == HARD_VIOLATION
    assert "Hard violation" in refused["evaluation"]["suggestions"][0]
    assert refused["evaluation"]["overall_score"] == 0.6

    judge = JudgeAgent(config, stub)
    result = judge.generate("Pick a winner.")
    judge_user = next(item["content"] for item in stub.chat_messages[-1] if item["role"] == "user")
    assert judge_user == "Pick a winner."
    assert json.loads(result["content"])["winner"] == "tie"
    assert "[Review context]" not in judge.system_prompt

    marked = judge.generate("Pick a winner.", project_state=_adult())
    marked_user = [item["content"] for item in stub.chat_messages[-1] if item["role"] == "user"][-1]
    assert marked_user.startswith("[Review context]")
    assert marked_user.endswith("Pick a winner.")
    assert json.loads(marked["content"])["winner"] == "tie"

    blocked = judge.generate(
        "Pick a winner.",
        project_state=_adult(),
        characters=[{"name": "A", "age": "unclear"}],
        sexual_content=True,
    )
    assert blocked["rejected"] is True
    assert json.loads(blocked["content"])["hard_violation"] == HARD_VIOLATION


def test_outline_checkpoint_stops_before_the_model_and_memory_defaults_to_general(tmp_path):
    executor, stub = make_executor(tmp_path)
    executor._sync_project_state(None, "harbor")
    stored = project_state_from_memories(executor.memory_system.memory_index["claw"]["world_state"])
    assert stored["content_rating"] == "general"
    assert stored["adult_mode"]["enabled"] is False

    report = _deai_report()
    executor._guard_checkpoint("after_deai_check", deai_report=report)
    assert report["items"][0] == "item-0"
    executor.project_state = normalize_project_state(
        _adult(sexual_content=True, characters=[{"name": "A", "age": 16}])
    )
    with pytest.raises(ContentPolicyError):
        executor._guard_checkpoint("after_deai_check", deai_report=report)
    assert len(report["items"]) == 14
    with pytest.raises(ContentPolicyError):
        executor._generate_global_outline("a harbor gate", "harbor", "general", [], 5000)
    assert stub.chat_messages == []


def test_template_set_checker_compares_caller_supplied_directories(tmp_path):
    left = tmp_path / "skill-templates"
    right = tmp_path / "plugin-templates"
    left.mkdir()
    right.mkdir()
    (left / "world_state.json.example").write_text("{}\n", encoding="utf-8")
    (right / "world_state.json.example").write_text("{", encoding="utf-8")
    (left / "角色档案.md.example").write_text("age\n", encoding="utf-8")
    mismatch = compare_template_sets(left, right)
    assert mismatch["consistent"] is False
    assert mismatch["left_only"] == ["角色档案.md.example"]
    (right / "角色档案.md.example").write_text("different body\n", encoding="utf-8")
    assert compare_template_sets(left, right)["consistent"] is True

    repo = tmp_path / "repo"
    skill = repo / "skills" / "moshu" / "templates"
    plugin = repo / "codex-marketplace" / "plugins" / "moshu" / "skills" / "moshu" / "templates"
    skill.mkdir(parents=True)
    plugin.mkdir(parents=True)
    (skill / "world_state.json.example").write_text("{}", encoding="utf-8")
    (plugin / "world_state.json.example").write_text("{}", encoding="utf-8")
    assert compare_repo_template_sets(repo)["consistent"] is True
    (skill / "角色档案.md.example").write_text("age", encoding="utf-8")
    report = compare_repo_template_sets(repo)
    assert report["consistent"] is False
    assert "角色档案.md.example" in report["left_only"]
    with pytest.raises(TemplateSetError):
        compare_template_sets(tmp_path / "missing", right)


def test_project_state_column_can_be_added_to_an_existing_sqlite_table():
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE generation_jobs (id INTEGER PRIMARY KEY, idea TEXT)")
    ensure_project_state_column(connection)
    ensure_project_state_column(connection)
    names = [row[1] for row in connection.execute("PRAGMA table_info(generation_jobs)")]
    assert "project_state_json" in names


def test_policy_module_matches_the_multiagent_copy():
    assert filecmp.cmp(NOVEL_POLICY, MULTI_POLICY, shallow=False)


def test_multiagent_agents_apply_the_same_adult_gate():
    completed = subprocess.run(
        [sys.executable, str(CHECKS / "adult_content_multiagent.py")],
        cwd=CHECKS,
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise AssertionError(
            f"adult_content_multiagent.py failed with exit {completed.returncode}\n"
            f"--- stdout ---\n{completed.stdout}\n--- stderr ---\n{completed.stderr}"
        )


def _sign_session(payload: dict) -> str:
    signer = TimestampSigner(os.environ["APP_SESSION_SECRET"])
    data = __import__("base64").b64encode(json.dumps(payload).encode("utf-8"))
    return signer.sign(data).decode("utf-8")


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


def test_portal_shows_content_rating_and_rejects_unconfirmed_adult_requests(client, authed):
    world = authed.get("/console/world")
    assert world.status_code == 200
    assert "content_rating: general" in world.text

    headers = {"X-API-Key": os.environ["APP_AGENT_API_KEY"]}
    saved = client.post(
        "/api/v1/providers",
        headers=headers,
        json={
            "slug": "rating-lab",
            "label": "Rating Lab",
            "base_url": "http://127.0.0.1:9/v1",
            "model": "stub-model",
            "wire_api": "chat",
            "api_key": "sk-rating-test",
        },
    )
    assert saved.status_code == 200

    created = client.post(
        "/api/v1/stories",
        headers=headers,
        json={"premise": "A lockkeeper guards a dry gate.", "title": "Dry Gate", "genre": "fantasy", "start": False},
    )
    assert created.status_code == 201
    body = created.json()
    assert body["content_rating"] == "general"
    assert "【审阅上下文】" not in body["premise"]
    assert "[Review context]" not in body["premise"]

    invalid = client.post(
        "/api/v1/stories",
        headers=headers,
        json={"premise": "A lockkeeper guards a dry gate.", "content_rating": "r18", "start": False},
    )
    assert invalid.status_code == 400

    unconfirmed = client.post(
        "/api/v1/stories",
        headers=headers,
        json={"premise": "A lockkeeper guards a dry gate.", "content_rating": "adult", "start": False},
    )
    assert unconfirmed.status_code == 400

    minor = client.post(
        "/api/v1/stories",
        headers=headers,
        json={
            "premise": "A lockkeeper guards a dry gate.",
            "content_rating": "adult",
            "adult_mode": {
                "enabled": True,
                "user_ack_no_minors_sexual": True,
                "min_character_age": 18,
            },
            "characters": [{"name": "A", "age": 16}],
            "sexual_content": True,
            "start": False,
        },
    )
    assert minor.status_code == 400

    adult = client.post(
        "/api/v1/stories",
        headers=headers,
        json={
            "premise": "A lockkeeper guards a dry gate.",
            "title": "Adult Gate",
            "content_rating": "adult",
            "adult_mode": {
                "enabled": True,
                "user_ack_no_minors_sexual": True,
                "min_character_age": 18,
            },
            "characters": [{"name": "Lin", "age": 28}],
            "sexual_content": False,
            "start": False,
        },
    )
    assert adult.status_code == 201
    assert adult.json()["content_rating"] == "adult"
    fetched = client.get(f"/api/v1/stories/{adult.json()['story_id']}", headers=headers)
    assert fetched.json()["content_rating"] == "adult"
    assert fetched.json()["premise"].startswith("A lockkeeper")
