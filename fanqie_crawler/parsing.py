import re
from html import unescape
from html.parser import HTMLParser
from typing import Dict, List, Optional
from urllib.parse import urljoin

from fanqie_crawler.models import BookLink, BookRecord


STATUS_WORDS = ("连载中", "已完结", "完结", "断更")
FIELD_LABEL_RE = re.compile(r"^(作者|字数|状态)[:：]\s*")
WORD_COUNT_RE = re.compile(r"\d+(?:\.\d+)?\s*[万千]?\s*字")
BOOK_ID_RE = re.compile(r"/page/(\d+)")
CHAPTER_COUNT_RE = re.compile(r"\d+\s*章")


def parse_book_links_from_html(html: str, base_url: str) -> List[BookLink]:
    parser = _FanqieHTMLParser()
    parser.feed(html)
    links: List[BookLink] = []
    seen_urls = set()

    for anchor in parser.anchors:
        href = str(anchor["href"])
        book_id = extract_book_id(href)
        if not book_id:
            continue
        url = urljoin(base_url, f"/page/{book_id}")
        if url in seen_urls:
            continue
        links.append(BookLink(book_id=book_id, url=url, rank_in_page=len(links) + 1))
        seen_urls.add(url)

    return links


def parse_book_list_from_html(html: str, base_url: str) -> List[BookRecord]:
    parser = _FanqieHTMLParser()
    parser.feed(html)
    records: List[BookRecord] = []
    seen_urls = set()

    for anchor in parser.anchors:
        href = anchor["href"]
        if "/page/" not in href:
            continue
        url = urljoin(base_url, href)
        if url in seen_urls:
            continue

        text_items = _dedupe_text_items(anchor["texts"])
        title = _pick_title(text_items)
        if not title:
            continue

        author = _pick_author(text_items)
        word_count = _pick_word_count(text_items)
        status = _pick_status(text_items)
        tags = _pick_tags(text_items, title, author, word_count, status)

        records.append(
            BookRecord(
                title=title,
                author=author,
                intro="",
                word_count=word_count,
                tags=tags,
                status=status,
                url=url,
            )
        )
        seen_urls.add(url)

    return records


def parse_detail_intro_from_html(html: str) -> str:
    parser = _FanqieHTMLParser()
    parser.feed(html)

    if parser.meta_description:
        return _clean_text(parser.meta_description)

    intro_text = _clean_text(" ".join(parser.intro_texts))
    if intro_text:
        return intro_text

    text = _clean_text(" ".join(parser.page_texts))
    marker_candidates = ("简介", "作品简介", "内容简介")
    for marker in marker_candidates:
        if marker in text:
            return _clean_text(text.split(marker, 1)[1])

    return ""


def build_record_from_detail_snapshot(
    snapshot: Dict[str, object],
    source_page: int,
    rank_in_page: int,
    source_sort: str,
    crawled_at: str,
) -> BookRecord:
    labels = [_clean_text(str(item)) for item in snapshot.get("labels", []) if _clean_text(str(item))]
    status = labels[0] if labels else ""
    tags = labels[1:] if len(labels) > 1 else []
    word_count = _join_word_count(
        str(snapshot.get("word_number") or ""),
        str(snapshot.get("word_unit") or ""),
    )

    latest_chapter = _clean_latest_chapter(str(snapshot.get("latest_chapter") or ""))
    chapter_count = _pick_chapter_count(str(snapshot.get("chapter_count") or ""))
    url = str(snapshot.get("url") or "")

    return BookRecord(
        book_id=str(snapshot.get("book_id") or extract_book_id(url)),
        title=_clean_text(str(snapshot.get("title") or "")),
        author=_clean_text(str(snapshot.get("author") or "")),
        intro=_clean_text(str(snapshot.get("intro") or "")),
        word_count=word_count,
        tags=tags,
        status=status,
        url=url,
        cover_url=str(snapshot.get("cover_url") or ""),
        author_avatar_url=str(snapshot.get("author_avatar_url") or ""),
        author_desc=_clean_text(str(snapshot.get("author_desc") or "")),
        latest_chapter=latest_chapter,
        latest_update_time=_clean_text(str(snapshot.get("latest_update_time") or "")),
        chapter_count=chapter_count,
        source_page=source_page,
        rank_in_page=rank_in_page,
        source_sort=source_sort,
        crawled_at=crawled_at,
        detail_status=str(snapshot.get("detail_status") or "ok"),
    )


def extract_book_id(value: str) -> str:
    match = BOOK_ID_RE.search(value)
    return match.group(1) if match else ""


class _FanqieHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.anchors: List[Dict[str, object]] = []
        self.page_texts: List[str] = []
        self.intro_texts: List[str] = []
        self.meta_description: Optional[str] = None
        self._anchor_stack: List[Dict[str, object]] = []
        self._intro_depth = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        attr_map = {key: value or "" for key, value in attrs}
        if tag == "meta" and attr_map.get("name") == "description":
            self.meta_description = attr_map.get("content", "")

        if tag == "a" and attr_map.get("href"):
            self._anchor_stack.append({"href": attr_map["href"], "texts": []})

        classes = attr_map.get("class", "")
        node_id = attr_map.get("id", "")
        marker = f"{classes} {node_id}".lower()
        if any(token in marker for token in ("intro", "abstract", "description")):
            self._intro_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._anchor_stack:
            self.anchors.append(self._anchor_stack.pop())
        if self._intro_depth > 0 and tag in {"div", "p", "section"}:
            self._intro_depth -= 1

    def handle_data(self, data: str) -> None:
        text = _clean_text(unescape(data))
        if not text:
            return
        self.page_texts.append(text)
        if self._anchor_stack:
            self._anchor_stack[-1]["texts"].append(text)
        if self._intro_depth > 0:
            self.intro_texts.append(text)


def _dedupe_text_items(raw_items: List[str]) -> List[str]:
    items = []
    for text in raw_items:
        cleaned = _clean_text(text)
        if cleaned and cleaned not in items:
            items.append(cleaned)
    return items


def _clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _join_word_count(number: str, unit: str) -> str:
    number = _clean_text(number)
    unit = _clean_text(unit)
    if not number:
        return ""
    if unit:
        return f"{number}{unit}"
    if WORD_COUNT_RE.search(number):
        return number.replace(" ", "")
    return number


def _clean_latest_chapter(value: str) -> str:
    return re.sub(r"^最近更新[:：]\s*", "", _clean_text(value))


def _pick_chapter_count(value: str) -> str:
    match = CHAPTER_COUNT_RE.search(value)
    return match.group(0).replace(" ", "") if match else _clean_text(value)


def _strip_field_label(value: str) -> str:
    return FIELD_LABEL_RE.sub("", value).strip()


def _pick_title(items: List[str]) -> str:
    for item in items:
        if not _is_metadata_text(item):
            return _strip_field_label(item)
    return ""


def _pick_author(items: List[str]) -> str:
    for item in items:
        if item.startswith(("作者：", "作者:")):
            return _strip_field_label(item)
    return ""


def _pick_word_count(items: List[str]) -> str:
    for item in items:
        match = WORD_COUNT_RE.search(item)
        if match:
            return match.group(0).replace(" ", "")
    return ""


def _pick_status(items: List[str]) -> str:
    for item in items:
        for status in STATUS_WORDS:
            if status in item:
                return status
    return ""


def _pick_tags(
    items: List[str],
    title: str,
    author: str,
    word_count: str,
    status: str,
) -> List[str]:
    excluded = {title, author, word_count, status}
    tags: List[str] = []
    for item in items:
        normalized = _strip_field_label(item)
        if not normalized or normalized in excluded:
            continue
        if _is_metadata_text(item):
            continue
        if len(normalized) <= 12 and normalized not in tags:
            tags.append(normalized)
    return tags


def _is_metadata_text(item: str) -> bool:
    if item.startswith(("作者：", "作者:")):
        return True
    if WORD_COUNT_RE.search(item):
        return True
    if any(status in item for status in STATUS_WORDS):
        return True
    return False
