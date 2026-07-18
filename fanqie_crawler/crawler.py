import logging
import time
from datetime import datetime, timezone
from typing import Callable, List, Optional, Set

from fanqie_crawler.models import BookRecord
from fanqie_crawler.parsing import build_record_from_detail_snapshot, parse_book_links_from_html


BASE_URL = "https://fanqienovel.com"
LOGGER = logging.getLogger(__name__)


class FanqieCrawler:
    def __init__(
        self,
        sort: str = "hottes",
        delay: float = 1.5,
        retries: int = 2,
        headless: bool = True,
        detail_timeout: int = 30000,
        selector_timeout: int = 15000,
        cooldown_every_pages: int = 0,
        cooldown_seconds: float = 0,
        failure_cooldown_seconds: float = 0,
        expected_books_per_page: int = 0,
    ) -> None:
        self.sort = sort
        self.delay = delay
        self.retries = retries
        self.headless = headless
        self.detail_timeout = detail_timeout
        self.selector_timeout = selector_timeout
        self.cooldown_every_pages = cooldown_every_pages
        self.cooldown_seconds = cooldown_seconds
        self.failure_cooldown_seconds = failure_cooldown_seconds
        self.expected_books_per_page = expected_books_per_page

    def crawl(
        self,
        start_page: int,
        end_page: int,
        skip_book_ids: Optional[Set[str]] = None,
        on_record: Optional[Callable[[BookRecord], None]] = None,
    ) -> List[BookRecord]:
        sync_playwright, recoverable_errors = _load_playwright()

        if start_page < 1:
            raise ValueError("start_page must be >= 1")
        if end_page < start_page:
            raise ValueError("end_page must be >= start_page")

        records: List[BookRecord] = []
        skip_book_ids = skip_book_ids or set()
        seen_urls = set()

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless)
            page = browser.new_page(
                user_agent=(
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/126.0.0.0 Safari/537.36"
                )
            )
            try:
                for page_number in range(start_page, end_page + 1):
                    self._cooldown_between_pages(start_page, page_number)
                    list_url = self._list_url(page_number)
                    print(f"[list] {list_url}")
                    page.goto(list_url, wait_until="domcontentloaded", timeout=30000)
                    page.wait_for_selector('a[href*="/page/"]', timeout=15000)
                    self._polite_sleep()
                    book_links = parse_book_links_from_html(page.content(), BASE_URL)
                    self._warn_if_short_list(page_number, len(book_links))

                    for link in book_links:
                        if link.book_id in skip_book_ids:
                            print(f"[skip] {link.book_id} already exists")
                            continue
                        if link.url in seen_urls:
                            continue
                        record = self._fetch_detail_record(
                            page,
                            link.url,
                            page_number,
                            link.rank_in_page,
                            recoverable_errors,
                        )
                        records.append(record)
                        if on_record:
                            on_record(record)
                        if record.book_id:
                            skip_book_ids.add(record.book_id)
                        seen_urls.add(link.url)
            finally:
                browser.close()

        return records

    def _list_url(self, page_number: int) -> str:
        return f"{BASE_URL}/library/all/page_{page_number}?sort={self.sort}"

    def _fetch_detail_record(
        self,
        page,
        url: str,
        source_page: int,
        rank_in_page: int,
        recoverable_errors,
    ) -> BookRecord:
        last_error = None
        crawled_at = _now_iso()
        for attempt in range(self.retries + 1):
            try:
                print(f"[detail] {url}")
                page.goto(url, wait_until="domcontentloaded", timeout=self.detail_timeout)
                page.wait_for_selector(".info-name h1", timeout=self.selector_timeout)
                self._polite_sleep()
                snapshot = _extract_detail_snapshot(page, url)
                return build_record_from_detail_snapshot(
                    snapshot,
                    source_page=source_page,
                    rank_in_page=rank_in_page,
                    source_sort=self.sort,
                    crawled_at=crawled_at,
                )
            except recoverable_errors as exc:
                last_error = exc
                print(f"[warn] detail error, attempt={attempt + 1}, url={url}, error={exc}")
                self._failure_cooldown()
        print(f"[warn] skip detail after retries, url={url}, error={last_error}")
        return build_record_from_detail_snapshot(
            {
                "url": url,
                "detail_status": f"failed: {last_error}",
            },
            source_page=source_page,
            rank_in_page=rank_in_page,
            source_sort=self.sort,
            crawled_at=crawled_at,
        )

    def _polite_sleep(self) -> None:
        if self.delay > 0:
            time.sleep(self.delay)

    def _cooldown_between_pages(self, start_page: int, page_number: int) -> None:
        if self.cooldown_every_pages <= 0 or self.cooldown_seconds <= 0:
            return
        pages_done = page_number - start_page
        if pages_done > 0 and pages_done % self.cooldown_every_pages == 0:
            print(f"[cooldown] sleep {self.cooldown_seconds}s before page {page_number}")
            time.sleep(self.cooldown_seconds)

    def _failure_cooldown(self) -> None:
        if self.failure_cooldown_seconds > 0:
            print(f"[cooldown] sleep {self.failure_cooldown_seconds}s after detail failure")
            time.sleep(self.failure_cooldown_seconds)

    def _warn_if_short_list(self, page_number: int, link_count: int) -> None:
        if self.expected_books_per_page <= 0:
            return
        if link_count < self.expected_books_per_page:
            message = (
                f"page {page_number} only has {link_count} book links, "
                f"expected {self.expected_books_per_page}; site may have fewer items, "
                "partial rendering, or rate limiting"
            )
            LOGGER.warning(message)
            print(f"[warn] {message}")


def _load_playwright():
    try:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        from playwright.sync_api import sync_playwright
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Playwright is not installed. Run: pip install -r requirements.txt "
            "&& python -m playwright install chromium"
        ) from exc
    return sync_playwright, (PlaywrightTimeoutError, PlaywrightError)


def _extract_detail_snapshot(page, url: str):
    return page.evaluate(
        """(url) => {
            const text = (selector) => {
                const node = document.querySelector(selector);
                return node && node.innerText ? node.innerText.trim() : "";
            };
            const attr = (selector, name) => {
                const node = document.querySelector(selector);
                return node ? (node.getAttribute(name) || "") : "";
            };
            const labels = Array.from(document.querySelectorAll(".info-label span"))
                .map((node) => node.innerText.trim())
                .filter(Boolean);
            return {
                url,
                book_id: (url.match(/\\/page\\/(\\d+)/) || [])[1] || "",
                title: text(".info-name h1") || document.title.split("完整版")[0],
                labels,
                word_number: text(".info-count-word .detail"),
                word_unit: text(".info-count-word .text"),
                latest_chapter: text(".info-last-title"),
                latest_update_time: text(".info-last-time"),
                author: text(".author-name-text"),
                author_desc: text(".author-desc"),
                intro: text(".page-abstract-content"),
                chapter_count: text(".page-directory-header h3"),
                cover_url: attr(".book-cover-img", "src"),
                author_avatar_url: attr(".author-img", "src"),
                detail_status: "ok"
            };
        }""",
        url,
    )


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
