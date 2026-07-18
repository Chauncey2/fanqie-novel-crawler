import argparse
from pathlib import Path

from fanqie_crawler.crawler import FanqieCrawler
from fanqie_crawler.export import write_books_csv


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Crawl Fanqie Novel library metadata.")
    parser.add_argument("--start-page", type=int, default=1, help="First library page to crawl.")
    parser.add_argument("--end-page", type=int, default=1, help="Last library page to crawl.")
    parser.add_argument("--sort", default="hottes", help="Library sort parameter.")
    parser.add_argument("--output", type=Path, default=Path("data/books.csv"), help="CSV output path.")
    parser.add_argument("--delay", type=float, default=1.5, help="Delay between page actions in seconds.")
    parser.add_argument("--retries", type=int, default=2, help="Detail page retry count.")
    parser.add_argument("--headless", dest="headless", action="store_true", default=True)
    parser.add_argument("--no-headless", dest="headless", action="store_false")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    crawler = FanqieCrawler(
        sort=args.sort,
        delay=args.delay,
        retries=args.retries,
        headless=args.headless,
    )
    records = crawler.crawl(args.start_page, args.end_page)
    write_books_csv(records, args.output)
    print(f"Wrote {len(records)} records to {args.output}")

