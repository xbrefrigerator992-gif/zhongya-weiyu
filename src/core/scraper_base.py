import json
import time
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional

import httpx

from src.config import REQUEST_TIMEOUT, MAX_RETRIES, PROXY

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("scraper")


@dataclass
class Product:
    platform: str
    category: str
    name: str
    price_kzt: float
    rating: Optional[float] = None
    review_count: Optional[int] = None
    url: str = ""
    product_id: str = ""
    seller: str = ""
    brand: str = ""
    specs: dict = field(default_factory=dict)
    image_url: str = ""
    scraped_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class Review:
    platform: str
    product_id: str
    text: str
    rating: Optional[float] = None
    author: str = ""
    date: str = ""
    scraped_at: str = field(default_factory=lambda: datetime.now().isoformat())


class ScraperBase(ABC):
    def __init__(self, platform_name: str, base_url: str, rate_limit: float = 2.0):
        self.platform_name = platform_name
        self.base_url = base_url
        self.rate_limit = rate_limit
        self._last_request_time = 0.0
        self._client: Optional[httpx.AsyncClient] = None
        self._session_cookies: dict = {}
        self._auth_headers: dict = {}

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                cookies=self._session_cookies,
                headers={
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                                  "Chrome/125.0.0.0 Safari/537.36",
                    **self._auth_headers,
                },
                proxy=PROXY,
                timeout=REQUEST_TIMEOUT,
                follow_redirects=True,
            )
        return self._client

    def set_cookies(self, cookies: dict):
        self._session_cookies.update(cookies)
        if self._client:
            self._client.cookies.update(cookies)

    def set_auth_header(self, key: str, value: str):
        self._auth_headers[key] = value

    async def _rate_limited_request(self, method: str, url: str, **kwargs) -> httpx.Response:
        elapsed = time.time() - self._last_request_time
        if elapsed < self.rate_limit:
            await self._async_sleep(self.rate_limit - elapsed)

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                response = await self.client.request(method, url, **kwargs)
                self._last_request_time = time.time()
                if response.status_code == 429:
                    wait = int(response.headers.get("Retry-After", 60))
                    logger.warning(f"429 rate limited, waiting {wait}s")
                    await self._async_sleep(wait)
                    continue
                if 400 <= response.status_code < 500:
                    return response
                response.raise_for_status()
                return response
            except (httpx.HTTPStatusError, httpx.RequestError) as e:
                if attempt == MAX_RETRIES:
                    raise
                logger.warning(f"Attempt {attempt}/{MAX_RETRIES} failed: {e}, retrying...")
                await self._async_sleep(5 * attempt)

        raise RuntimeError(f"Failed after {MAX_RETRIES} retries: {url}")

    async def _async_sleep(self, seconds: float):
        import asyncio
        await asyncio.sleep(seconds)

    async def get_json(self, url: str, **kwargs) -> dict:
        resp = await self._rate_limited_request("GET", url, **kwargs)
        if resp.status_code >= 400:
            resp.raise_for_status()
        return resp.json()

    async def get_text(self, url: str, **kwargs) -> str:
        resp = await self._rate_limited_request("GET", url, **kwargs)
        if resp.status_code >= 400:
            resp.raise_for_status()
        return resp.text

    def save_products(self, products: list[Product], category: str):
        path = Path(f"data/{self.platform_name}/{category}_products.jsonl")
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            for p in products:
                f.write(json.dumps(asdict(p), ensure_ascii=False) + "\n")
        logger.info(f"Saved {len(products)} products to {path}")

    def save_reviews(self, reviews: list[Review], product_id: str):
        path = Path(f"data/{self.platform_name}/reviews/{product_id}.jsonl")
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            for r in reviews:
                f.write(json.dumps(asdict(r), ensure_ascii=False) + "\n")
        logger.info(f"Saved {len(reviews)} reviews for product {product_id}")

    @abstractmethod
    async def search_products(self, keyword: str, category: str, max_pages: int = 5) -> list[Product]:
        ...

    @abstractmethod
    async def get_reviews(self, product_id: str, max_pages: int = 3) -> list[Review]:
        ...

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None
