"""Author-facing Fanqie/Qimao hot board. Platform HTTP stays mocked."""

from __future__ import annotations

import base64
import json
import os
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from itsdangerous import TimestampSigner
from sqlalchemy.orm import Session

import local_web_portal.app.hot_board as hot_board
from local_web_portal.app.db import auth_engine
from local_web_portal.app.main import app
from local_web_portal.app.models import Base, User


def _sign_session(payload: dict) -> str:
    signer = TimestampSigner(os.environ["APP_SESSION_SECRET"])
    data = base64.b64encode(json.dumps(payload).encode("utf-8"))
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


def _board(**overrides):
    board = {
        "platform": "fanqie",
        "platform_name": "番茄小说",
        "list_id": "read",
        "list_name": "阅读榜",
        "channel_id": "male",
        "channel_name": "男频",
        "category_id": "1141",
        "category_name": "西方奇幻",
        "metric_label": "在读",
        "source_url": "https://fanqienovel.com/rank/1_2_1141",
        "error": "",
        "channels": [
            {"id": "male", "name": "男频"},
            {"id": "female", "name": "女频"},
        ],
        "lists": [
            {"id": "read", "name": "阅读榜"},
            {"id": "new", "name": "新书榜"},
        ],
        "categories": [{"id": "1141", "name": "西方奇幻", "channel_id": "male"}],
        "periods": [],
        "books": [{
            "rank": 1,
            "book_id": "7654593151348247614",
            "title": "西幻夹具书",
            "author": "夹具作者",
            "category": "西方奇幻",
            "summary": "公开简介只在夹具里。",
            "status_text": "连载中",
            "status_raw": "1",
            "word_count": 980411,
            "word_count_text": "98.0万字",
            "read_count": 649197,
            "metric_label": "在读",
            "rank_change": 2,
            "last_chapter_title": "第455章 流火公会",
            "source_url": "https://fanqienovel.com/page/7654593151348247614",
        }],
    }
    board.update(overrides)
    return board


def test_hot_board_page_shows_platform_fields_without_invented_metrics(authed, monkeypatch):
    calls = []

    def fake(**kwargs):
        calls.append(kwargs)
        return _board()

    monkeypatch.setattr(hot_board, "load_hot_board", fake)
    page = authed.get("/console/hot-board")
    assert page.status_code == 200
    text = page.text
    assert "西幻夹具书" in text
    assert "夹具作者" in text
    assert "649197" in text
    assert "在读" in text
    assert "98.0万字" in text
    assert "连载中" in text
    assert "does not calculate a hit rate" in text
    assert "17K is not on this board" in text
    assert "Avg. subscriptions" not in text
    assert "Evaluator" not in text
    assert "Judge" not in text
    assert "17k.com" not in text
    assert calls == [{
        "platform": "fanqie",
        "channel": "male",
        "list_id": None,
        "category_id": None,
        "period": "date",
        "limit": 10,
    }]


def test_hot_board_query_selects_qimao_heat_and_can_show_subscription_when_present(authed, monkeypatch):
    def fake(**kwargs):
        assert kwargs["platform"] == "qimao"
        assert kwargs["list_id"] == "hot"
        assert kwargs["channel"] == "female"
        assert kwargs["period"] == "month"
        return _board(
            platform="qimao",
            platform_name="七猫小说",
            list_id="hot",
            list_name="大热榜",
            channel_id="female",
            channel_name="女生",
            period_id="month",
            period_name="月榜",
            metric_label="热度",
            category_name="",
            categories=[],
            periods=[{"id": "date", "name": "日榜"}, {"id": "month", "name": "月榜"}],
            source_url="https://www.qimao.com/paihang/girl/hot/month/",
            books=[{
                "rank": 1,
                "title": "七猫夹具书",
                "author": "七猫作者",
                "category": "现代言情",
                "heat_text": "12.5万",
                "metric_label": "热度",
                "word_count_text": "20.1万字",
                "status_text": "连载中",
                "source_url": "https://www.qimao.com/shuku/9/",
                "average_subscription": "88",
            }],
        )

    monkeypatch.setattr(hot_board, "load_hot_board", fake)
    page = authed.get("/console/hot-board?platform=qimao&channel=female&list=hot&period=month")
    assert page.status_code == 200
    text = page.text
    assert "七猫夹具书" in text
    assert "12.5万" in text
    assert "热度" in text
    assert "Avg. subscriptions" in text
    assert ">88<" in text
    assert "17k.com" not in text


def test_hot_board_error_does_not_invent_rows(authed, monkeypatch):
    def fake(**_kwargs):
        return _board(books=[], error="番茄榜单没有这个频道", list_name="", category_name="")

    monkeypatch.setattr(hot_board, "load_hot_board", fake)
    page = authed.get("/console/hot-board")
    assert page.status_code == 200
    assert "番茄榜单没有这个频道" in page.text
    assert "西幻夹具书" not in page.text


def test_hot_board_requires_login(client):
    page = client.get("/console/hot-board", follow_redirects=False)
    assert page.status_code == 303
    assert page.headers["location"].endswith("/login")
