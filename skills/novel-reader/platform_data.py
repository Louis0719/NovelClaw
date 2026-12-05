#!/usr/bin/env python3
"""番茄小说 / 七猫平台数据适配。

拉取公开的书籍资料和章节目录，归一化成同一条记录，并可以写成 JSON。
锁定章节只保留目录项，不请求正文。正文只在公开页面里已经是可读文字时返回。

这里不计算命中率，也不做榜单看板。
"""

import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

PLATFORM_FANQIE = "fanqie"
PLATFORM_QIMAO = "qimao"
PLATFORM_NAMES = {
    PLATFORM_FANQIE: "番茄小说",
    PLATFORM_QIMAO: "七猫小说",
}

RECORD_TYPE = "novel-reader.platform-book"
RECORD_VERSION = 1

_ID = re.compile(r"^\d{1,24}$")
_FANQIE_PAGE = re.compile(r"fanqienovel\.com/page/(\d+)", re.I)
_FANQIE_READER = re.compile(r"fanqienovel\.com/reader/(\d+)", re.I)
_QIMAO_BOOK = re.compile(r"qimao\.com/shuku/(\d+)(?:-(\d+))?", re.I)
_DIGITS = re.compile(r"\d+")

MAX_CATALOG_CHARS = 5_000_000
MAX_CHAPTER_CHARS = 1_000_000

_CONTENT_MARKERS = (
    "muye-reader-content",
    "reader-content",
    "chapter-content",
    "read-content",
    "chapter-detail",
    "article",
)
_CHROME_LINES = {
    "上一章",
    "下一章",
    "返回目录",
    "加入书架",
    "目录",
    "章节目录",
    "免费阅读",
    "订阅",
    "打赏",
}


class PlatformDataError(Exception):
    """平台数据无法解析，或请求被拒绝。"""


class UrllibPlatformClient:
    """标准库 HTTP。不保存 Cookie，也不附带登录态。"""

    def __init__(self, timeout=20):
        self.timeout = timeout

    def get(self, url: str) -> str:
        request = Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; NovelClaw/novel-reader)",
                "Accept": "application/json,text/html;q=0.9,*/*;q=0.8",
            },
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw = response.read(MAX_CATALOG_CHARS + 1)
                charset = response.headers.get_content_charset() or "utf-8"
        except HTTPError as exc:
            raise PlatformDataError(f"平台返回 HTTP {exc.code}: {url}") from exc
        except URLError as exc:
            raise PlatformDataError(f"请求失败: {url}") from exc
        if len(raw) > MAX_CATALOG_CHARS:
            raise PlatformDataError(f"平台响应超过读取上限: {url}")
        return raw.decode(charset, errors="replace")


def detect_platform(text: str) -> str | None:
    """从 URL 主机名判断平台。普通书名不会被当成平台。"""
    lowered = (text or "").lower()
    if "fanqienovel.com" in lowered or "fqnovel.com" in lowered:
        return PLATFORM_FANQIE
    if "qimao.com" in lowered:
        return PLATFORM_QIMAO
    if "17k.com" in lowered:
        return "17k"
    return None


def parse_reference(text: str, default_platform: str | None = None) -> dict:
    """从书籍 ID 或平台 URL 取出 platform / book_id / chapter_id。"""
    raw = (text or "").strip()
    fanqie_page = _FANQIE_PAGE.search(raw)
    if fanqie_page:
        return {
            "platform": PLATFORM_FANQIE,
            "book_id": fanqie_page.group(1),
            "chapter_id": None,
        }
    fanqie_reader = _FANQIE_READER.search(raw)
    if fanqie_reader:
        return {
            "platform": PLATFORM_FANQIE,
            "book_id": None,
            "chapter_id": fanqie_reader.group(1),
        }
    qimao = _QIMAO_BOOK.search(raw)
    if qimao:
        return {
            "platform": PLATFORM_QIMAO,
            "book_id": qimao.group(1),
            "chapter_id": qimao.group(2),
        }
    if raw.isdigit() and default_platform in (PLATFORM_FANQIE, PLATFORM_QIMAO, "17k"):
        return {"platform": default_platform, "book_id": raw, "chapter_id": None}
    return {"platform": default_platform, "book_id": raw or None, "chapter_id": None}


def fetch_book(platform: str, book_or_url: str, http=None) -> dict:
    """拉取一本书的公开资料和目录，返回归一化记录。"""
    platform = _require_platform(platform)
    ref = parse_reference(book_or_url, default_platform=platform)
    if ref["platform"] not in (None, platform):
        raise PlatformDataError("链接所属平台和 --site 不一致")
    book_id = ref["book_id"]
    if platform == PLATFORM_FANQIE and not book_id and ref["chapter_id"]:
        raise PlatformDataError("番茄目录需要书籍 ID（页面链接 /page/<id>），读者链接只有章节 ID")
    book_id = _require_id(book_id, "书籍 ID")
    if platform == PLATFORM_FANQIE:
        return _fetch_fanqie_book(book_id, _client(http))
    return _fetch_qimao_book(book_id, _client(http))


def fetch_chapter(platform: str, book_id: str | None, chapter_id: str | None, http=None, book=None) -> dict:
    """读取一章。锁定章节不请求正文。"""
    platform = _require_platform(platform)
    chapter_id = _require_id(chapter_id, "章节 ID")
    if book_id:
        book_id = _require_id(book_id, "书籍 ID")
    client = _client(http)
    chapter = _find_chapter(book, chapter_id) if book else None
    if chapter is None and book_id:
        catalog = fetch_book(platform, book_id, http=client)
        chapter = _find_chapter(catalog, chapter_id)
        if book is None:
            book = catalog
    title = (chapter or {}).get("title") or ""
    locked = bool((chapter or {}).get("locked"))
    url = _chapter_url(platform, book_id, chapter_id)
    base = {
        "url": url,
        "platform": platform,
        "book_id": book_id or "",
        "chapter_id": chapter_id,
        "title": title,
        "locked": locked,
    }
    if locked:
        return {
            **base,
            "selector": "locked",
            "paragraphs": [],
            "raw_len": 0,
            "para_count": 0,
            "content_status": "locked",
        }
    if platform == PLATFORM_QIMAO and not book_id:
        raise PlatformDataError("七猫章节需要书籍 ID")
    html = _get(client, url)
    if len(html) > MAX_CHAPTER_CHARS:
        raise PlatformDataError(f"章节页面超过读取上限: {url}")
    paragraphs, selector, raw_len = paragraphs_from_html(html)
    status = "ok" if paragraphs else "unavailable"
    return {
        **base,
        "selector": selector or "platform-html",
        "paragraphs": paragraphs,
        "raw_len": raw_len,
        "para_count": len(paragraphs),
        "content_status": status,
    }


def read_platform_url(url: str, http=None) -> dict:
    """按番茄或七猫章节 URL 读取一章。"""
    ref = parse_reference(url)
    if ref["platform"] not in (PLATFORM_FANQIE, PLATFORM_QIMAO):
        raise PlatformDataError("不是番茄或七猫链接")
    if not ref["chapter_id"]:
        raise PlatformDataError("链接里没有章节 ID")
    return fetch_chapter(ref["platform"], ref["book_id"], ref["chapter_id"], http=http)


def store_book(book: dict, directory: str) -> Path:
    """把归一化后的书籍资料和目录写成 JSON。不写章节正文。"""
    platform = book.get("platform")
    if platform not in (PLATFORM_FANQIE, PLATFORM_QIMAO):
        raise PlatformDataError("只能保存番茄或七猫的平台数据")
    book_id = _require_id(book.get("book_id"), "书籍 ID")
    path = Path(directory) / platform / f"{book_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "record_type": book.get("record_type") or RECORD_TYPE,
        "record_version": book.get("record_version") or RECORD_VERSION,
        "platform": platform,
        "platform_name": book.get("platform_name") or PLATFORM_NAMES[platform],
        "book_id": book_id,
        "title": book.get("title") or "",
        "author": book.get("author") or "",
        "category": book.get("category") or "",
        "summary": book.get("summary") or "",
        "word_count": book.get("word_count"),
        "word_count_text": book.get("word_count_text") or "",
        "status_raw": book.get("status_raw") or "",
        "cover_url": book.get("cover_url") or "",
        "source_url": book.get("source_url") or "",
        "chapters": [_stored_chapter(chapter) for chapter in book.get("chapters") or []],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def paragraphs_from_html(html: str) -> tuple[list[str], str, int]:
    """从公开章节 HTML 里取出可读段落。没有可读正文时返回空列表。"""
    parser = _MarkupParser()
    parser.feed(html or "")
    parser.close()
    best_marker = ""
    best_text = ""
    for marker in _CONTENT_MARKERS:
        text = parser.raw_text_for(marker)
        if len(text) > len(best_text):
            best_marker = marker
            best_text = text
    paragraphs = []
    for line in best_text.splitlines():
        line = line.strip()
        if len(line) < 10:
            continue
        if line in _CHROME_LINES:
            continue
        paragraphs.append(line)
    return paragraphs, best_marker, len(best_text)


def _fetch_fanqie_book(book_id: str, http) -> dict:
    page_url = f"https://fanqienovel.com/page/{book_id}"
    try:
        page_html = _get(http, page_url)
    except PlatformDataError:
        page_html = ""
    state = extract_initial_state(page_html)
    page = state.get("page") if isinstance(state.get("page"), dict) else {}
    meta = _meta_from_fanqie(page, book_id)
    chapters = _chapters_from_fanqie(page.get("chapterListWithVolume"), book_id)
    if not chapters:
        directory_url = f"https://fanqienovel.com/api/reader/directory/detail?bookId={book_id}"
        payload = _load_json(_get(http, directory_url), directory_url)
        _reject_error_code(payload, directory_url)
        data = payload.get("data") if isinstance(payload, dict) else None
        if isinstance(data, dict):
            chapters = _chapters_from_fanqie(data.get("chapterListWithVolume"), book_id)
            info = data.get("book_info") if isinstance(data.get("book_info"), dict) else {}
            if not info:
                info = data
            meta = _merge_meta(meta, _meta_from_fanqie(info, book_id))
    if not chapters:
        raise PlatformDataError("未找到番茄目录")
    meta["chapters"] = chapters
    return meta


def _fetch_qimao_book(book_id: str, http) -> dict:
    page_url = f"https://www.qimao.com/shuku/{book_id}/"
    html = _get(http, page_url)
    meta = _meta_from_qimao_html(html, book_id)
    list_url = f"https://www.qimao.com/api/book/chapter-list?book_id={book_id}"
    payload = _load_json(_get(http, list_url), list_url)
    _reject_error_code(payload, list_url)
    chapters = _chapters_from_qimao(payload, book_id)
    if not chapters:
        raise PlatformDataError("未找到七猫目录")
    meta["chapters"] = chapters
    return meta


def _meta_from_fanqie(raw: dict, book_id: str) -> dict:
    book = _blank_book(PLATFORM_FANQIE, book_id)
    if not isinstance(raw, dict):
        return book
    book["title"] = _text(_first(raw, "bookName", "book_name", "original_book_name"))
    book["author"] = _text(_first(raw, "author", "authorName", "author_name"))
    book["category"] = _short_text(_first(raw, "category", "pure_category_tags"), limit=80)
    book["summary"] = _short_text(_first(raw, "abstract", "description", "book_abstract"), limit=2000)
    status = _first(raw, "creationStatus", "creation_status", "status")
    book["status_raw"] = "" if status in ("", None) else str(status)
    word_text = _first(raw, "wordNumber", "word_number", "word_count")
    book["word_count_text"] = "" if word_text in ("", None) else str(word_text)
    book["word_count"] = _parse_word_count(book["word_count_text"])
    cover = _first(raw, "thumbUri", "thumb_url", "cover_url")
    book["cover_url"] = cover if isinstance(cover, str) and cover.startswith("http") else ""
    return book


def _meta_from_qimao_html(html: str, book_id: str) -> dict:
    book = _blank_book(PLATFORM_QIMAO, book_id)
    parser = _MarkupParser()
    parser.feed(html or "")
    parser.close()
    title = parser.first_token_text("txt") or parser.title_text()
    if not title:
        page_title = parser.document_title()
        title = page_title.split("_")[0].split("-")[0].strip()
        for suffix in ("七猫中文网", "七猫免费小说", "七猫"):
            title = title.replace(suffix, "").strip()
    book["title"] = title
    book["author"] = parser.first_token_text("sub-title") or parser.first_token_text("author")
    book["category"] = parser.text_for("tags-wrap")
    summary = parser.text_for("book-introduction-item")
    book["summary"] = summary or _text(parser.og.get("og:description") or parser.og.get("description"))
    status = parser.text_for("qm-tag")
    book["status_raw"] = status
    words = parser.text_for("statistics-wrap")
    book["word_count_text"] = words
    book["word_count"] = _parse_word_count(words)
    cover = parser.og.get("og:image") or ""
    if not cover:
        for classes, src in parser.images:
            if "wrap-pic" in classes:
                cover = src
                break
    book["cover_url"] = cover if cover.startswith("http") else ""
    return book


def _chapters_from_fanqie(node, book_id: str) -> list:
    items = []
    if isinstance(node, list):
        for volume in node:
            if isinstance(volume, list):
                items.extend(chapter for chapter in volume if isinstance(chapter, dict))
            elif isinstance(volume, dict):
                inner = volume.get("chapterList") or volume.get("chapter_list") or []
                volume_name = volume.get("volume_name") or volume.get("volumeName") or ""
                if isinstance(inner, list):
                    for chapter in inner:
                        if isinstance(chapter, dict):
                            copied = dict(chapter)
                            if volume_name and not copied.get("volume_name"):
                                copied["volume_name"] = volume_name
                            items.append(copied)
    chapters = []
    for item in items:
        chapter_id = _first(item, "itemId", "item_id", "id")
        if not _ID.match(str(chapter_id or "")):
            continue
        volume = _text(_first(item, "volume_name", "volumeName"))
        chapters.append({
            "num": len(chapters) + 1,
            "title": _text(_first(item, "title")),
            "bid": book_id,
            "cid": str(chapter_id),
            "url": f"https://fanqienovel.com/reader/{chapter_id}",
            "locked": _fanqie_locked(item),
            "volume": volume,
        })
    return chapters


def _chapters_from_qimao(payload: dict, book_id: str) -> list:
    data = payload.get("data") if isinstance(payload, dict) else None
    raw_list = []
    if isinstance(data, dict):
        for key in ("chapters", "chapter_list", "list"):
            if isinstance(data.get(key), list):
                raw_list = data[key]
                break
    elif isinstance(data, list):
        raw_list = data
    elif isinstance(payload, dict) and isinstance(payload.get("chapters"), list):
        raw_list = payload["chapters"]
    chapters = []
    for item in raw_list:
        if not isinstance(item, dict):
            continue
        chapter_id = _first(item, "id", "chapter_id", "chapterId")
        if not _ID.match(str(chapter_id or "")):
            continue
        chapters.append({
            "num": len(chapters) + 1,
            "title": _text(_first(item, "title", "chapter_title")),
            "bid": book_id,
            "cid": str(chapter_id),
            "url": f"https://www.qimao.com/shuku/{book_id}-{chapter_id}/",
            "locked": _qimao_locked(item),
            "volume": _text(_first(item, "volume_name", "volumeName")),
        })
    return chapters


def _fanqie_locked(item: dict) -> bool:
    if item.get("isChapterLock") in (True, 1, "1", "true", "True"):
        return True
    if item.get("is_chapter_lock") in (True, 1, "1", "true", "True"):
        return True
    if item.get("needPay") in (1, "1", True):
        return True
    if item.get("need_pay") in (1, "1", True):
        return True
    return False


def _qimao_locked(item: dict) -> bool:
    return str(item.get("is_vip", item.get("isVip", "0"))).lower() in {"1", "true"}


def _blank_book(platform: str, book_id: str) -> dict:
    if platform == PLATFORM_FANQIE:
        source_url = f"https://fanqienovel.com/page/{book_id}"
    else:
        source_url = f"https://www.qimao.com/shuku/{book_id}/"
    return {
        "record_type": RECORD_TYPE,
        "record_version": RECORD_VERSION,
        "platform": platform,
        "platform_name": PLATFORM_NAMES[platform],
        "book_id": book_id,
        "title": "",
        "author": "",
        "category": "",
        "summary": "",
        "word_count": None,
        "word_count_text": "",
        "status_raw": "",
        "cover_url": "",
        "source_url": source_url,
        "chapters": [],
    }


def _merge_meta(primary: dict, extra: dict) -> dict:
    merged = dict(primary)
    for key in (
        "title",
        "author",
        "category",
        "summary",
        "word_count_text",
        "status_raw",
        "cover_url",
    ):
        if not merged.get(key) and extra.get(key):
            merged[key] = extra[key]
    if merged.get("word_count") is None and extra.get("word_count") is not None:
        merged["word_count"] = extra["word_count"]
    return merged


def _stored_chapter(chapter: dict) -> dict:
    return {
        "num": chapter.get("num"),
        "title": chapter.get("title") or "",
        "bid": chapter.get("bid") or "",
        "cid": chapter.get("cid") or "",
        "url": chapter.get("url") or "",
        "locked": bool(chapter.get("locked")),
        "volume": chapter.get("volume") or "",
    }


def _find_chapter(book: dict | None, chapter_id: str) -> dict | None:
    if not book:
        return None
    for chapter in book.get("chapters") or []:
        if str(chapter.get("cid")) == str(chapter_id):
            return chapter
    return None


def _chapter_url(platform: str, book_id: str | None, chapter_id: str) -> str:
    if platform == PLATFORM_FANQIE:
        return f"https://fanqienovel.com/reader/{chapter_id}"
    return f"https://www.qimao.com/shuku/{book_id}-{chapter_id}/"


def extract_initial_state(html: str) -> dict:
    marker = "window.__INITIAL_STATE__"
    start_at = (html or "").find(marker)
    if start_at < 0:
        return {}
    brace = html.find("{", start_at)
    if brace < 0:
        return {}
    try:
        value, _ = json.JSONDecoder().raw_decode(html[brace:])
    except json.JSONDecodeError:
        return {}
    return value if isinstance(value, dict) else {}


def _load_json(text: str, url: str) -> dict:
    try:
        value = json.loads(text)
    except json.JSONDecodeError as exc:
        raise PlatformDataError(f"平台返回的不是 JSON: {url}") from exc
    if not isinstance(value, dict):
        raise PlatformDataError(f"平台返回的不是对象: {url}")
    return value


def _reject_error_code(payload: dict, url: str) -> None:
    code = payload.get("code", 0)
    if code in (0, "0", 200, "200", None):
        return
    message = payload.get("message") or payload.get("msg") or "平台返回错误"
    raise PlatformDataError(f"{message}: {url}")


def _client(http):
    return http or UrllibPlatformClient()


def _get(http, url: str) -> str:
    try:
        text = http.get(url)
    except PlatformDataError:
        raise
    except Exception as exc:
        raise PlatformDataError(f"请求失败: {url}") from exc
    if not isinstance(text, str):
        raise PlatformDataError(f"请求失败: {url}")
    if len(text) > MAX_CATALOG_CHARS:
        raise PlatformDataError(f"平台响应超过读取上限: {url}")
    return text


def _require_platform(platform: str) -> str:
    if platform == PLATFORM_FANQIE or platform == "番茄" or platform == "番茄小说":
        return PLATFORM_FANQIE
    if platform == PLATFORM_QIMAO or platform == "七猫" or platform == "七猫小说":
        return PLATFORM_QIMAO
    raise PlatformDataError("平台数据目前只支持番茄（fanqie）和七猫（qimao）")


def _require_id(value, label: str) -> str:
    text = str(value or "").strip()
    if not _ID.match(text):
        raise PlatformDataError(f"无法解析{label}")
    return text


def _first(raw: dict, *keys):
    for key in keys:
        value = raw.get(key)
        if value not in (None, ""):
            return value
    return ""


def _text(value) -> str:
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def _short_text(value, limit: int) -> str:
    text = _text(value)
    if not text or text[0] in "[{":
        return ""
    return text[:limit]


def _parse_word_count(value) -> int | None:
    if value is None:
        return None
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    match = _DIGITS.search(str(value))
    if not match:
        return None
    return int(match.group(0))


_VOID_TAGS = {"meta", "img", "br", "link", "input", "hr", "source"}


class _MarkupParser(HTMLParser):
    """按 class 收集文本。只用于公开页面的资料和章节容器。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self._stack = []
        self._events = []
        self._in_title = False
        self._title_parts = []
        self.og = {}
        self.images = []

    def handle_starttag(self, tag, attrs):
        attr = {key: value or "" for key, value in attrs}
        classes = attr.get("class", "")
        if tag == "meta":
            key = attr.get("property") or attr.get("name")
            if key:
                self.og[key] = attr.get("content", "")
        if tag == "img" and attr.get("src"):
            self.images.append((" ".join(self._stack) + " " + classes, attr["src"]))
        if tag in _VOID_TAGS:
            if tag == "br":
                self._events.append((tuple(self._stack), "\n"))
            return
        self._stack.append(classes)
        if tag == "title":
            self._in_title = True
        if tag == "p":
            self._events.append((tuple(self._stack), "\n"))

    def handle_endtag(self, tag):
        if tag in _VOID_TAGS:
            return
        if tag == "title":
            self._in_title = False
        if self._stack:
            self._stack.pop()
        if tag in {"p", "div", "li"}:
            self._events.append((tuple(self._stack), "\n"))

    def handle_data(self, data):
        if self._in_title:
            self._title_parts.append(data)
        self._events.append((tuple(self._stack), data))

    def document_title(self) -> str:
        return _text("".join(self._title_parts))

    def title_text(self) -> str:
        return self._joined(lambda chain: _chain_has_token(chain, "title") and not _chain_has_token(chain, "sub-title"))

    def first_token_text(self, token: str) -> str:
        return self._joined(lambda chain: _chain_has_token(chain, token))

    def text_for(self, marker: str) -> str:
        return _text(self.raw_text_for(marker))

    def raw_text_for(self, marker: str) -> str:
        parts = [
            data
            for chain, data in self._events
            if any(marker in classes for classes in chain)
        ]
        return "".join(parts)

    def _joined(self, predicate) -> str:
        parts = [data for chain, data in self._events if predicate(chain)]
        return _text("".join(parts))


def _chain_has_token(chain, token: str) -> bool:
    for classes in chain:
        if token in classes.split():
            return True
    return False
