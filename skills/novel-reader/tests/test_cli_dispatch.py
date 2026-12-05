"""命令分发保持 17K 原路径，番茄/七猫走平台数据。"""

import json
from pathlib import Path

import novel_reader
from platform_data import PLATFORM_FANQIE, PLATFORM_QIMAO


def _chapter_result(**overrides):
    result = {
        "url": "https://fanqienovel.com/reader/501",
        "selector": "article",
        "paragraphs": ["这是一段足够长的夹具段落。"],
        "raw_len": 14,
        "para_count": 1,
        "content_status": "ok",
    }
    result.update(overrides)
    return result


def test_sites_list_includes_fanqie_and_qimao_and_still_dispatches(monkeypatch):
    names = [name for name, _url in novel_reader.SITE_PROBES]
    assert "番茄小说" in names
    assert "七猫小说网" in names
    assert "17K小说网" in names
    called = {}

    async def fake_sites(_args):
        called["ok"] = True

    monkeypatch.setattr(novel_reader, "cmd_sites", fake_sites)
    novel_reader.main(["sites"])
    assert called["ok"] is True


def test_toc_fanqie_uses_platform_data(monkeypatch, capsys):
    def fake(platform, target, http=None):
        assert platform == "fanqie"
        assert target == "88"
        return {
            "platform_name": "番茄小说",
            "title": "夹具书",
            "author": "夹具作者",
            "category": "都市",
            "word_count_text": "12000",
            "source_url": "https://fanqienovel.com/page/88",
            "chapters": [{
                "num": 1,
                "title": "第1章 起步",
                "cid": "501",
            }],
        }

    async def boom(_bid):
        raise AssertionError("番茄目录不应走 17K")

    monkeypatch.setattr(novel_reader, "fetch_book", fake)
    monkeypatch.setattr(novel_reader, "get_toc_17k", boom)
    novel_reader.main(["toc", "88", "--site", "fanqie"])
    out = capsys.readouterr().out
    assert "夹具书" in out
    assert "501" in out


def test_toc_17k_does_not_call_platform_fetch(monkeypatch, capsys):
    def boom(*_args, **_kwargs):
        raise AssertionError("17K 目录不应走番茄/七猫适配器")

    async def fake_toc(bid):
        assert bid == "3631088"
        return [{
            "num": 1,
            "title": "第一章 开端很长的标题",
            "bid": bid,
            "cid": "99",
            "url": "https://www.17k.com/chapter/3631088/99.html",
        }]

    monkeypatch.setattr(novel_reader, "fetch_book", boom)
    monkeypatch.setattr(novel_reader, "get_toc_17k", fake_toc)
    novel_reader.main(["toc", "3631088"])
    out = capsys.readouterr().out
    assert "99" in out
    assert "第一章" in out


def test_make_chapter_url_keeps_17k_and_adds_platforms():
    assert novel_reader.make_chapter_url("17k", "3631088", "49406153") == (
        "https://www.17k.com/chapter/3631088/49406153.html"
    )
    assert novel_reader.make_chapter_url("unknown", "1", "2") == (
        "https://www.17k.com/chapter/1/2.html"
    )
    assert novel_reader.make_chapter_url(PLATFORM_FANQIE, "88", "501") == (
        "https://fanqienovel.com/reader/501"
    )
    assert novel_reader.make_chapter_url(PLATFORM_QIMAO, "1699328", "101") == (
        "https://www.qimao.com/shuku/1699328-101/"
    )


def test_fetch_stores_normalized_record(monkeypatch, tmp_path, capsys):
    book = {
        "record_type": "novel-reader.platform-book",
        "record_version": 1,
        "platform": "qimao",
        "platform_name": "七猫小说",
        "book_id": "1699328",
        "title": "测书名",
        "author": "测作者",
        "category": "都市",
        "summary": "简介",
        "word_count": 10,
        "word_count_text": "10字",
        "status_raw": "连载中",
        "cover_url": "",
        "source_url": "https://www.qimao.com/shuku/1699328/",
        "chapters": [{
            "num": 1,
            "title": "第一章 城门",
            "bid": "1699328",
            "cid": "101",
            "url": "https://www.qimao.com/shuku/1699328-101/",
            "locked": False,
            "volume": "",
            "paragraphs": ["这段正文不应该出现在保存的目录里。"],
        }],
    }

    def fake_fetch(platform, target, http=None):
        assert platform == "qimao"
        assert target.endswith("/shuku/1699328/")
        assert http is None
        return book

    monkeypatch.setattr(novel_reader, "fetch_book", fake_fetch)
    novel_reader.main([
        "fetch",
        "https://www.qimao.com/shuku/1699328/",
        "--store",
        str(tmp_path),
    ])
    saved = json.loads((tmp_path / "qimao" / "1699328.json").read_text(encoding="utf-8"))
    out = capsys.readouterr().out
    assert saved["title"] == "测书名"
    assert "paragraphs" not in json.dumps(saved, ensure_ascii=False)
    assert "测书名" in out
    assert "命中率" not in out


def test_fetch_bare_id_without_site_does_not_guess(monkeypatch, capsys):
    def boom(*_args, **_kwargs):
        raise AssertionError("没有平台时不应请求")

    monkeypatch.setattr(novel_reader, "fetch_book", boom)
    novel_reader.main(["fetch", "123"])
    assert "fetch 只拉取" in capsys.readouterr().out


def test_read_url_dispatches_fanqie_without_browser(monkeypatch, capsys):
    def fake(url, http=None):
        assert url == "https://fanqienovel.com/reader/501"
        return _chapter_result(content_status="locked", paragraphs=[], raw_len=0, para_count=0, selector="locked")

    async def boom(_url):
        raise AssertionError("浏览器读取不应接手番茄链接")

    monkeypatch.setattr(novel_reader, "read_platform_url", fake)
    monkeypatch.setattr(novel_reader, "read_url", boom)
    novel_reader.main(["url", "https://fanqienovel.com/reader/501"])
    assert "未请求正文" in capsys.readouterr().out


def test_read_17k_url_still_uses_browser_reader(monkeypatch, capsys):
    async def fake_read(url):
        assert "17k.com" in url
        return _chapter_result(url=url, selector=".content")

    def boom(*_args, **_kwargs):
        raise AssertionError("17K 链接不应走平台数据适配器")

    monkeypatch.setattr(novel_reader, "read_url", fake_read)
    monkeypatch.setattr(novel_reader, "read_platform_url", boom)
    novel_reader.main(["url", "https://www.17k.com/chapter/3631088/49406154.html"])
    assert ".content" in capsys.readouterr().out


def test_rank_command_uses_hot_board_and_not_the_17k_reader(monkeypatch, capsys):
    def fake(platform, channel="male", list_id=None, category_id=None, period="date", limit=10, http=None):
        assert platform == "qimao"
        assert channel == "male"
        assert list_id == "hot"
        assert http is None
        return {
            "platform_name": "七猫小说",
            "channel_name": "男生",
            "list_name": "大热榜",
            "period_name": "日榜",
            "metric_label": "热度",
            "source_url": "https://www.qimao.com/paihang/boy/hot/date/",
            "books": [{
                "rank": 1,
                "title": "夹具热书",
                "author": "夹具作者",
                "heat_text": "3.2万",
            }],
        }

    async def boom(*_args, **_kwargs):
        raise AssertionError("爆款榜不应打开 17K 浏览器")

    monkeypatch.setattr(novel_reader, "fetch_hot_board", fake)
    monkeypatch.setattr(novel_reader, "read_url", boom)
    novel_reader.main(["rank", "--site", "qimao", "--list", "hot", "--channel", "male"])
    out = capsys.readouterr().out
    assert "夹具热书" in out
    assert "3.2万" in out
    assert "命中率" not in out
    assert "17K" not in out


def test_plugin_sources_match_skill_copy():
    skill = Path(__file__).resolve().parents[1]
    plugin = skill.parents[1] / "codex-marketplace/plugins/novel-reader/skills/novel-reader"
    for name in ("novel_reader.py", "platform_data.py"):
        assert (skill / name).read_bytes() == (plugin / name).read_bytes()
