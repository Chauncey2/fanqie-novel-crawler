from dataclasses import dataclass, field
from typing import List


@dataclass
class BookLink:
    book_id: str
    url: str
    rank_in_page: int


@dataclass
class BookRecord:
    book_id: str = ""
    title: str = ""
    author: str = ""
    intro: str = ""
    word_count: str = ""
    tags: List[str] = field(default_factory=list)
    status: str = ""
    url: str = ""
    cover_url: str = ""
    author_avatar_url: str = ""
    author_desc: str = ""
    latest_chapter: str = ""
    latest_update_time: str = ""
    chapter_count: str = ""
    source_page: int = 0
    rank_in_page: int = 0
    source_sort: str = ""
    crawled_at: str = ""
    detail_status: str = "ok"
