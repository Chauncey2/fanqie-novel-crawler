import csv
from pathlib import Path
from typing import Iterable

from fanqie_crawler.models import BookRecord


CSV_COLUMNS = ("书名", "作者", "简介", "字数", "标签", "状态", "链接")


def write_books_csv(records: Iterable[BookRecord], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for record in records:
            writer.writerow(
                {
                    "书名": record.title,
                    "作者": record.author,
                    "简介": record.intro,
                    "字数": record.word_count,
                    "标签": ";".join(record.tags),
                    "状态": record.status,
                    "链接": record.url,
                }
            )

