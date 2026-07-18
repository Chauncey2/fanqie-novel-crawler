import argparse
from pathlib import Path

from fanqie_crawler.crawler import FanqieCrawler
from fanqie_crawler.export import append_books_csv, load_existing_book_ids, write_books_csv


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Crawl Fanqie Novel library metadata.")
    parser.add_argument("--start-page", type=int, default=1, help="First library page to crawl.")
    parser.add_argument("--end-page", type=int, default=1, help="Last library page to crawl.")
    parser.add_argument("--sort", default="hottes", help="Library sort parameter.")
    parser.add_argument("--output", type=Path, default=Path("data/books.csv"), help="CSV output path.")
    parser.add_argument("--delay", type=float, default=1.5, help="Delay between page actions in seconds.")
    parser.add_argument("--retries", type=int, default=2, help="Detail page retry count.")
    parser.add_argument("--detail-timeout", type=int, default=30000, help="Detail page navigation timeout in milliseconds.")
    parser.add_argument("--selector-timeout", type=int, default=15000, help="Detail selector wait timeout in milliseconds.")
    parser.add_argument("--cooldown-every-pages", type=int, default=0, help="Sleep after this many completed list pages. 0 disables page cooldown.")
    parser.add_argument("--cooldown-seconds", type=float, default=0, help="Page cooldown duration in seconds.")
    parser.add_argument("--failure-cooldown-seconds", type=float, default=0, help="Sleep after each failed detail attempt.")
    parser.add_argument("--expected-books-per-page", type=int, default=0, help="Warn when a list page returns fewer book links. 0 disables the check.")
    parser.add_argument("--headless", dest="headless", action="store_true", default=True)
    parser.add_argument("--no-headless", dest="headless", action="store_false")
    parser.add_argument("--resume", dest="resume", action="store_true", default=True, help="Resume from existing output CSV.")
    parser.add_argument("--no-resume", dest="resume", action="store_false", help="Overwrite output CSV and crawl from scratch.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    crawler = FanqieCrawler(
        sort=args.sort,
        delay=args.delay,
        retries=args.retries,
        headless=args.headless,
        detail_timeout=args.detail_timeout,
        selector_timeout=args.selector_timeout,
        cooldown_every_pages=args.cooldown_every_pages,
        cooldown_seconds=args.cooldown_seconds,
        failure_cooldown_seconds=args.failure_cooldown_seconds,
        expected_books_per_page=args.expected_books_per_page,
    )
    existing_book_ids = load_existing_book_ids(args.output) if args.resume else set()
    if args.resume and existing_book_ids:
        print(f"[resume] loaded {len(existing_book_ids)} existing book ids from {args.output}")
    if not args.resume:
        write_books_csv([], args.output)

    records = crawler.crawl(
        args.start_page,
        args.end_page,
        skip_book_ids=existing_book_ids,
        on_record=lambda record: append_books_csv([record], args.output),
    )
    print(f"Wrote {len(records)} new records to {args.output}")
