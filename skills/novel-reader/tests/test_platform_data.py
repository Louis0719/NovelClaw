"""番茄 / 七猫平台数据：HTTP 全部走夹具，不访问外网。"""

import json
from urllib.error import HTTPError

import pytest

import platform_data as pd
from platform_data import (
    PlatformDataError,
    UrllibPlatformClient,
    fetch_book,
    fetch_chapter,
    fetch_hot_board,
    paragraphs_from_html,
    read_platform_url,
    store_book,
)


BOOK_KEYS = {
    "record_type",
    "record_version",
    "platform",
    "platform_name",
    "book_id",
    "title",
    "author",
    "category",
    "summary",
    "word_count",
    "word_count_text",
    "status_raw",
    "cover_url",
    "source_url",
    "chapters",
}
CHAPTER_KEYS = {"num", "title", "bid", "cid", "url", "locked", "volume"}


class MapClient:
    def __init__(self, mapping):
        self.mapping = mapping
        self.calls = []

    def get(self, url: str) -> str:
        self.calls.append(url)
        if url not in self.mapping:
            raise PlatformDataError(f"unexpected url {url}")
        body = self.mapping[url]
        if isinstance(body, Exception):
            raise body
        return body


def _fanqie_page(page: dict) -> str:
    payload = json.dumps({"page": page}, ensure_ascii=False)
    return f"<html><body><script>window.__INITIAL_STATE__ = {payload};</script></body></html>"


def _fanqie_catalog():
    return {
        "bookName": "夹具书",
        "author": "夹具作者",
        "category": "都市",
        "abstract": "夹具简介，不是任何已出版正文。",
        "wordNumber": 12000,
        "creationStatus": 1,
        "readCount": 999,
        "score": "9.9",
        "thumbUri": "https://cdn.example/fq.jpg",
        "chapterListWithVolume": [[
            {
                "itemId": "501",
                "title": "第1章 起步",
                "needPay": 0,
                "isChapterLock": False,
                "volume_name": "第一卷",
            },
            {
                "itemId": "502",
                "title": "第2章 停住",
                "needPay": 0,
                "isChapterLock": True,
                "volume_name": "第一卷",
            },
        ]],
    }


def _qimao_html() -> str:
    return """
    <html><head>
      <title>测书名_测作者_七猫中文网</title>
      <meta property="og:image" content="https://cdn.example/cover.jpg">
    </head><body>
      <div class="title"><span class="txt">测书名</span></div>
      <div class="sub-title"><a href="/author/1">测作者</a></div>
      <div class="tags-wrap"><a>都市</a></div>
      <div class="book-introduction-item">这是一段用来测试的书籍简介，只存在于夹具里。</div>
      <em class="qm-tag">连载中</em>
      <div class="statistics-wrap"><span>123456字</span></div>
      <div class="wrap-pic"><img src="https://cdn.example/cover.jpg"></div>
    </body></html>
    """


def _qimao_list() -> str:
    return json.dumps({
        "code": 0,
        "data": {
            "chapters": [
                {"id": "101", "title": "第一章 城门", "index": 1, "is_vip": "0"},
                {"id": "102", "title": "第二章 夜路", "index": 2, "is_vip": "1"},
            ]
        },
    }, ensure_ascii=False)


def _article(paragraphs) -> str:
    body = "".join(f"<p>{line}</p>" for line in paragraphs)
    return f"<html><body><div class=\"article\">{body}</div></body></html>"


def test_fanqie_page_normalizes_catalog_without_rank_fields():
    page = _fanqie_catalog()
    client = MapClient({
        "https://fanqienovel.com/page/88": _fanqie_page(page),
    })
    book = fetch_book("fanqie", "https://fanqienovel.com/page/88", http=client)
    assert set(book) == BOOK_KEYS
    assert book["platform"] == "fanqie"
    assert book["platform_name"] == "番茄小说"
    assert book["book_id"] == "88"
    assert book["title"] == "夹具书"
    assert book["author"] == "夹具作者"
    assert book["category"] == "都市"
    assert book["word_count"] == 12000
    assert book["status_raw"] == "1"
    assert book["cover_url"] == "https://cdn.example/fq.jpg"
    assert book["source_url"] == "https://fanqienovel.com/page/88"
    assert "read_count" not in book and "score" not in book
    assert [chapter["cid"] for chapter in book["chapters"]] == ["501", "502"]
    assert book["chapters"][0]["url"] == "https://fanqienovel.com/reader/501"
    assert book["chapters"][0]["locked"] is False
    assert book["chapters"][1]["locked"] is True
    assert book["chapters"][0]["volume"] == "第一卷"
    assert set(book["chapters"][0]) == CHAPTER_KEYS
    assert client.calls == ["https://fanqienovel.com/page/88"]


def test_fanqie_directory_fallback_when_page_has_no_chapters():
    directory = {
        "code": 0,
        "data": {
            "book_info": {
                "book_name": "目录里的书",
                "author": "目录作者",
                "word_number": "42",
                "category": "玄幻",
                "read_count": "5",
            },
            "chapterListWithVolume": [
                {
                    "volumeName": "卷二",
                    "chapterList": [
                        {"itemId": "701", "title": "序章", "needPay": 0, "isChapterLock": False},
                    ],
                }
            ],
        },
    }
    client = MapClient({
        "https://fanqienovel.com/page/88": "<html><body>no state</body></html>",
        "https://fanqienovel.com/api/reader/directory/detail?bookId=88": json.dumps(directory),
    })
    book = fetch_book("fanqie", "88", http=client)
    assert book["title"] == "目录里的书"
    assert book["author"] == "目录作者"
    assert book["word_count"] == 42
    assert book["chapters"][0]["cid"] == "701"
    assert book["chapters"][0]["volume"] == "卷二"
    assert book["chapters"][0]["url"] == "https://fanqienovel.com/reader/701"
    assert "read_count" not in book


def test_fanqie_locked_chapter_does_not_request_body():
    client = MapClient({
        "https://fanqienovel.com/page/88": _fanqie_page(_fanqie_catalog()),
    })
    result = fetch_chapter("fanqie", "88", "502", http=client)
    assert result["content_status"] == "locked"
    assert result["paragraphs"] == []
    assert result["locked"] is True
    assert client.calls == ["https://fanqienovel.com/page/88"]


def test_fanqie_unlocked_chapter_uses_readable_html_only():
    client = MapClient({
        "https://fanqienovel.com/page/88": _fanqie_page(_fanqie_catalog()),
        "https://fanqienovel.com/reader/501": (
            "<div class='muye-reader-content'>"
            "<p>清晨的城门口只有风声和远处的更鼓。</p>"
            "<p>上一章</p>"
            "</div>"
        ),
    })
    result = fetch_chapter("fanqie", "88", "501", http=client)
    assert result["content_status"] == "ok"
    assert result["paragraphs"] == ["清晨的城门口只有风声和远处的更鼓。"]
    assert result["selector"] == "muye-reader-content"
    assert "https://fanqienovel.com/reader/501" in client.calls


def test_fanqie_reader_url_does_not_invent_text_from_a_shell():
    client = MapClient({
        "https://fanqienovel.com/reader/501": "<html><body><div class='reader'>abc</div></body></html>",
    })
    result = read_platform_url("https://fanqienovel.com/reader/501", http=client)
    assert result["content_status"] == "unavailable"
    assert result["paragraphs"] == []
    assert client.calls == ["https://fanqienovel.com/reader/501"]


def test_qimao_book_and_catalog_normalize():
    client = MapClient({
        "https://www.qimao.com/shuku/1699328/": _qimao_html(),
        "https://www.qimao.com/api/book/chapter-list?book_id=1699328": _qimao_list(),
    })
    book = fetch_book("qimao", "https://www.qimao.com/shuku/1699328/", http=client)
    assert set(book) == BOOK_KEYS
    assert book["platform_name"] == "七猫小说"
    assert book["title"] == "测书名"
    assert book["author"] == "测作者"
    assert book["category"] == "都市"
    assert book["summary"] == "这是一段用来测试的书籍简介，只存在于夹具里。"
    assert book["status_raw"] == "连载中"
    assert book["word_count"] == 123456
    assert book["word_count_text"] == "123456字"
    assert book["cover_url"] == "https://cdn.example/cover.jpg"
    assert [chapter["cid"] for chapter in book["chapters"]] == ["101", "102"]
    assert book["chapters"][0]["locked"] is False
    assert book["chapters"][1]["locked"] is True
    assert book["chapters"][0]["url"] == "https://www.qimao.com/shuku/1699328-101/"


def test_qimao_vip_chapter_is_not_requested_and_free_chapter_is_cleaned():
    list_url = "https://www.qimao.com/api/book/chapter-list?book_id=1699328"
    page_url = "https://www.qimao.com/shuku/1699328/"
    free_url = "https://www.qimao.com/shuku/1699328-101/"
    client = MapClient({
        page_url: _qimao_html(),
        list_url: _qimao_list(),
        free_url: _article([
            "清晨的城门口只有风声和远处的更鼓。",
            "守门人把灯笼挂回了柱子上。",
        ]),
    })
    locked = fetch_chapter("qimao", "1699328", "102", http=client)
    assert locked["content_status"] == "locked"
    assert free_url not in client.calls
    assert "https://www.qimao.com/shuku/1699328-102/" not in client.calls

    opened = fetch_chapter("qimao", "1699328", "101", http=client)
    assert opened["paragraphs"] == [
        "清晨的城门口只有风声和远处的更鼓。",
        "守门人把灯笼挂回了柱子上。",
    ]
    assert opened["content_status"] == "ok"
    assert client.calls[-1] == free_url


def test_store_writes_catalog_without_chapter_bodies(tmp_path):
    book = fetch_book("fanqie", "88", http=MapClient({
        "https://fanqienovel.com/page/88": _fanqie_page(_fanqie_catalog()),
    }))
    book["chapters"][0]["paragraphs"] = ["不应写入磁盘的正文句子，长度足够被看出来。"]
    path = store_book(book, tmp_path)
    assert path == tmp_path / "fanqie" / "88.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert set(saved) == BOOK_KEYS
    assert "paragraphs" not in json.dumps(saved, ensure_ascii=False)
    assert saved["chapters"][0]["cid"] == "501"
    assert set(saved["chapters"][0]) == CHAPTER_KEYS


def test_site_mismatch_and_bad_ids_raise():
    with pytest.raises(PlatformDataError):
        fetch_book("fanqie", "https://www.qimao.com/shuku/12/", http=MapClient({}))
    with pytest.raises(PlatformDataError):
        fetch_book("qimao", "not-an-id", http=MapClient({}))
    with pytest.raises(PlatformDataError):
        store_book({"platform": "fanqie", "book_id": "../88"}, "/tmp")


def test_directory_error_code_is_surfaced():
    client = MapClient({
        "https://fanqienovel.com/page/88": "<html></html>",
        "https://fanqienovel.com/api/reader/directory/detail?bookId=88": json.dumps(
            {"code": 400, "message": "no book"}
        ),
    })
    with pytest.raises(PlatformDataError, match="no book"):
        fetch_book("fanqie", "88", http=client)


def test_paragraph_cleaner_ignores_short_and_chrome_lines():
    html = "<div class='chapter-content'><p>短</p><p>目录</p><p>这一行是足够长的公开段落。</p></div>"
    paragraphs, selector, _raw = paragraphs_from_html(html)
    assert selector == "chapter-content"
    assert paragraphs == ["这一行是足够长的公开段落。"]


def test_urllib_client_reads_mocked_response_and_maps_http_errors(monkeypatch):
    class Headers:
        def get_content_charset(self):
            return "utf-8"

    class Response:
        def __init__(self, payload: bytes):
            self._payload = payload
            self.headers = Headers()

        def read(self, _limit):
            return self._payload

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

    def fake_urlopen(request, timeout=0):
        assert "fanqienovel.com" in request.full_url
        assert timeout == 20
        return Response("夹具".encode())

    monkeypatch.setattr(pd, "urlopen", fake_urlopen)
    assert UrllibPlatformClient().get("https://fanqienovel.com/page/1") == "夹具"

    def denied(request, timeout=0):
        raise HTTPError(request.full_url, 403, "denied", hdrs=None, fp=None)

    monkeypatch.setattr(pd, "urlopen", denied)
    with pytest.raises(PlatformDataError, match="HTTP 403"):
        UrllibPlatformClient().get("https://fanqienovel.com/page/1")


_FANQIE_CATEGORIES = "https://fanqienovel.com/api/config/list?config_key=serial_rank_category_list_common"
_FANQIE_RANK = (
    "https://fanqienovel.com/api/rank/category/list?app_id=2503&rank_list_type=3"
    "&offset=0&limit=10&category_id=1141&rank_version=&gender=1&rankMold=2"
)
_QIMAO_HOT = "https://www.qimao.com/api/rank/book-list?is_girl=0&rank_type=1&date_type=1&page=1"


def _fanqie_categories():
    return json.dumps({
        "code": 0,
        "data": {"list": [
            {"group": ["male"], "name": "西方奇幻", "id": "1141"},
            {"group": ["female"], "name": "古风世情", "id": "1139"},
        ]},
    })


def _fanqie_rank_payload():
    return json.dumps({
        "code": 0,
        "data": {
            "total_num": 100,
            "book_list": [
                {
                    "bookId": "7654593151348247614",
                    "bookName": "\ue4c2\ue3e9诡异",
                    "author": "\ue521糕",
                    "abstract": "\ue4c2简介",
                    "wordNumber": "980411",
                    "readCount": "0",
                    "read_count": "649197",
                    "creationStatus": "1",
                    "currentPos": 1,
                    "rankPosDiff": 2,
                    "lastChapterTitle": "第455章 流火公会",
                    "lastChapterUpdateTime": "1796399879",
                    "thumbUri": "https://cdn.example/fq-rank.jpg",
                    "category": "",
                    "score": "9.9",
                },
                {
                    "bookId": "88",
                    "bookName": "\ue410明文",
                    "author": "\ue410作者",
                    "abstract": "\ue410简介",
                    "wordNumber": "10",
                    "readCount": "0",
                    "read_count": "3",
                    "creationStatus": "0",
                    "currentPos": 2,
                    "rankPosDiff": 0,
                    "lastChapterTitle": "第2章 停住",
                    "thumbUri": "https://cdn.example/fq-2.jpg",
                },
            ],
        },
    })


def _fanqie_book_page():
    return """
    <html><body>
      <div class="info-name"><h1>西幻夹具书</h1></div>
      <span class="info-label-yellow">连载中</span>
      <span class="info-label-grey">西方奇幻</span>
      <span class="info-label-grey">剑与城</span>
      <div class="info-count-word"><span class="detail">98.0</span><span class="text">万字</span></div>
      <span class="author-name-text">夹具作者</span>
      <div class="page-abstract-content"><p>这是公开书籍页上的简介，只存在于夹具里。</p></div>
    </body></html>
    """


def _qimao_hot_payload():
    return json.dumps({
        "data": {
            "page_data": {"count": "100", "page": "1", "page_size": "20"},
            "table_data": [
                {
                    "book_id": "195958",
                    "title": "盖世夹具",
                    "author": "夹具作者",
                    "book_url": "https://www.qimao.com/shuku/195958/",
                    "category1_name": "都市",
                    "category2_name": "都市高武",
                    "is_over": "0",
                    "words_num": "946.1万字",
                    "intro": "夹具简介，不是已出版正文。",
                    "latest_chapter_title": "第4614章 板板",
                    "update_time": "2026-12-04 21:27:30",
                    "image_link": "https://cdn.example/qm.jpg",
                    "number": "118.8",
                    "unit": "万",
                    "index_change": "-1",
                    "is_continue_top": "1",
                    "status": "1",
                }
            ],
        }
    })


def test_fanqie_hot_board_uses_public_rank_fields_and_plain_book_page():
    client = MapClient({
        _FANQIE_CATEGORIES: _fanqie_categories(),
        _FANQIE_RANK: _fanqie_rank_payload(),
        "https://fanqienovel.com/page/7654593151348247614": _fanqie_book_page(),
    })
    board = fetch_hot_board("fanqie", channel="male", list_id="read", category_id="1141", http=client)
    assert board["platform"] == "fanqie"
    assert board["list_name"] == "阅读榜"
    assert board["channel_name"] == "男频"
    assert board["category_name"] == "西方奇幻"
    assert board["metric_label"] == "在读"
    assert board["source_url"] == "https://fanqienovel.com/rank/1_2_1141"
    assert [book["book_id"] for book in board["books"]] == ["7654593151348247614", "88"]
    first = board["books"][0]
    assert first["title"] == "西幻夹具书"
    assert first["author"] == "夹具作者"
    assert first["summary"] == "这是公开书籍页上的简介，只存在于夹具里。"
    assert first["read_count"] == 649197
    assert first["metric_label"] == "在读"
    assert first["word_count"] == 980411
    assert first["word_count_text"] == "98.0万字"
    assert first["status_text"] == "连载中"
    assert first["status_raw"] == "1"
    assert first["rank_change"] == 2
    assert first["tags"] == ["剑与城"]
    assert first["last_chapter_title"] == "第455章 流火公会"
    assert "readCount" not in first
    assert "score" not in first
    assert "average_subscription" not in first
    second = board["books"][1]
    assert "title" not in second
    assert "author" not in second
    assert second["read_count"] == 3
    assert second["status_text"] == "已完结"
    dumped = json.dumps(board, ensure_ascii=False)
    for banned in ("命中率", "均订", "evaluator", "judge", "17k", "17K"):
        assert banned not in dumped
    assert "https://fanqienovel.com/page/88" in client.calls
    assert all("17k.com" not in url for url in client.calls)


def test_fanqie_plain_rank_text_does_not_fetch_book_pages_and_keeps_default_category():
    payload = json.loads(_fanqie_rank_payload())
    book = payload["data"]["book_list"][0]
    book["bookName"] = "明文夹具书"
    book["author"] = "明文作者"
    book["abstract"] = "明文简介"
    other = payload["data"]["book_list"][1]
    other["bookName"] = "另一本明文"
    other["author"] = "另一作者"
    other["abstract"] = "另一简介"
    client = MapClient({
        _FANQIE_CATEGORIES: _fanqie_categories(),
        _FANQIE_RANK: json.dumps(payload),
    })
    board = fetch_hot_board("fanqie", http=client)
    assert board["category_id"] == "1141"
    assert board["books"][0]["title"] == "明文夹具书"
    assert board["books"][0]["author"] == "明文作者"
    assert client.calls == [_FANQIE_CATEGORIES, _FANQIE_RANK]


def test_qimao_hot_board_keeps_heat_and_omits_missing_subscription():
    client = MapClient({_QIMAO_HOT: _qimao_hot_payload()})
    board = fetch_hot_board("qimao", channel="male", list_id="hot", period="date", limit=10, http=client)
    assert board["list_name"] == "大热榜"
    assert board["period_name"] == "日榜"
    assert board["metric_label"] == "热度"
    assert board["source_url"] == "https://www.qimao.com/paihang/boy/hot/date/"
    book = board["books"][0]
    assert book["rank"] == 1
    assert book["title"] == "盖世夹具"
    assert book["category"] == "都市 · 都市高武"
    assert book["heat_text"] == "118.8万"
    assert book["metric_label"] == "热度"
    assert book["word_count_text"] == "946.1万字"
    assert "word_count" not in book
    assert book["status_text"] == "连载中"
    assert book["continue_top"] is True
    assert book["rank_change"] == -1
    assert "average_subscription" not in book
    assert "status" not in book
    dumped = json.dumps(board, ensure_ascii=False)
    for banned in ("命中率", "均订", "evaluator", "judge", "17k", "17K"):
        assert banned not in dumped
    assert client.calls == [_QIMAO_HOT]


def test_hot_board_rejects_17k_and_unlabeled_qimao_lists():
    with pytest.raises(PlatformDataError, match="17K"):
        fetch_hot_board("17k", http=MapClient({}))
    with pytest.raises(PlatformDataError, match="热度"):
        fetch_hot_board("qimao", list_id="collect", http=MapClient({}))


def test_detect_platform_uses_host_not_a_bare_title():
    assert pd.detect_platform("https://fanqienovel.com/page/1") == "fanqie"
    assert pd.detect_platform("https://www.qimao.com/shuku/1/") == "qimao"
    assert pd.detect_platform("https://www.17k.com/book/1.html") == "17k"
    assert pd.detect_platform("番茄小说新书") is None
