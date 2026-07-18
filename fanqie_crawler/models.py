from dataclasses import dataclass, field
from typing import List


@dataclass
class BookRecord:
    title: str
    author: str
    intro: str
    word_count: str
    tags: List[str] = field(default_factory=list)
    status: str = ""
    url: str = ""

