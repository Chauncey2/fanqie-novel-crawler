import time
from dataclasses import replace
from typing import List

from fanqie_crawler.models import BookRecord
from fanqie_crawler.parsing import parse_book_list_from_html, parse_detail_intro_from_html


BASE_URL = "https://fanqienovel.com"


class FanqieCrawler:
    def __init__(
        self,
        sort: str = "hottes",
        delay: float = 1.5,
        retries: int = 2,
        headless: bool = True,
    ) -> None:
        self.sort = sort
        self.delay = delay
        self.retries = retries
        self.headless = headless

    def crawl(self, start_page: int, end_page: int) -> List[BookRecord]:
        sync_playwright, playwright_timeout_error = _load_playwright()

        if start_page < 1:
            raise ValueError("start_page must be >= 1")
        if end_page < start_page:
            raise ValueError("end_page must be >= start_page")

        records: List[BookRecord] = []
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
                    list_url = self._list_url(page_number)
                    print(f"[list] {list_url}")
                    page.goto(list_url, wait_until="networkidle", timeout=30000)
                    self._polite_sleep()
                    page_records = parse_book_list_from_html(page.content(), BASE_URL)

                    for record in page_records:
                        if record.url in seen_urls:
                            continue
                        intro = self._fetch_intro(page, record.url, playwright_timeout_error)
                        records.append(replace(record, intro=intro))
                        seen_urls.add(record.url)
            finally:
                browser.close()

        return records

    def _list_url(self, page_number: int) -> str:
        return f"{BASE_URL}/library/all/page_{page_number}?sort={self.sort}"

    def _fetch_intro(self, page, url: str, timeout_error) -> str:
        last_error = None
        for attempt in range(self.retries + 1):
            try:
                print(f"[detail] {url}")
                page.goto(url, wait_until="networkidle", timeout=30000)
                self._polite_sleep()
                return parse_detail_intro_from_html(page.content())
            except timeout_error as exc:
                last_error = exc
                print(f"[warn] detail timeout, attempt={attempt + 1}, url={url}")
        print(f"[warn] skip intro after retries, url={url}, error={last_error}")
        return ""

    def _polite_sleep(self) -> None:
        if self.delay > 0:
            time.sleep(self.delay)


def _load_playwright():
    try:
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        from playwright.sync_api import sync_playwright
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Playwright is not installed. Run: pip install -r requirements.txt "
            "&& python -m playwright install chromium"
        ) from exc
    return sync_playwright, PlaywrightTimeoutError
