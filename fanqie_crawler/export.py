import csv
from pathlib import Path
from typing import Iterable, Set

from fanqie_crawler.models import BookRecord


CSV_COLUMNS = (
    "book_id",
    "书名",
    "作者",
    "简介",
    "字数",
    "标签",
    "状态",
    "链接",
    "封面图",
    "作者头像",
    "作者简介",
    "最近更新章节",
    "最近更新时间",
    "章节数",
    "来源页码",
    "页内排名",
    "排序方式",
    "抓取时间",
    "详情状态",
)


def write_books_csv(records: Iterable[BookRecord], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for record in records:
            writer.writerow(_record_to_row(record))


def append_books_csv(records: Iterable[BookRecord], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    should_write_header = not output_path.exists() or output_path.stat().st_size == 0
    with output_path.open("a", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        if should_write_header:
            writer.writeheader()
        for record in records:
            writer.writerow(_record_to_row(record))


def load_existing_book_ids(output_path: Path, include_failed: bool = False) -> Set[str]:
    if not output_path.exists():
        return set()

    with output_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return {
            (row.get("book_id") or "").strip()
            for row in reader
            if (row.get("book_id") or "").strip()
            and (include_failed or (row.get("详情状态") or "") == "ok")
        }


def _record_to_row(record: BookRecord):
    return {
        "book_id": record.book_id,
        "书名": record.title,
        "作者": record.author,
        "简介": record.intro,
        "字数": record.word_count,
        "标签": ";".join(record.tags),
        "状态": record.status,
        "链接": record.url,
        "封面图": record.cover_url,
        "作者头像": record.author_avatar_url,
        "作者简介": record.author_desc,
        "最近更新章节": record.latest_chapter,
        "最近更新时间": record.latest_update_time,
        "章节数": record.chapter_count,
        "来源页码": record.source_page,
        "页内排名": record.rank_in_page,
        "排序方式": record.source_sort,
        "抓取时间": record.crawled_at,
        "详情状态": record.detail_status,
    }
