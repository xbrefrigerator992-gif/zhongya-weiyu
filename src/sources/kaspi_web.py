import logging
from datetime import datetime
from typing import Optional

import httpx

from src.core.scraper_base import ScraperBase, Product, Review
from src.config import CATEGORY_MAP

logger = logging.getLogger("kaspi_web")


def _reverse_category_map(russian_cat) -> str:
    if isinstance(russian_cat, list):
        russian_cat = russian_cat[-1] if russian_cat else ""
    russian_cat = str(russian_cat)
    for ru, zh in CATEGORY_MAP.items():
        if ru.lower() in russian_cat.lower() or russian_cat.lower() in ru.lower():
            return zh
    return russian_cat


KASPI_CITY_HEADERS = {
    "x-ks-city": "750000000",
    "Accept": "application/json, text/*",
    "Referer": "https://kaspi.kz/shop/search/",
    "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
}
KASPI_CITY_COOKIES = {"kaspi.storefront.cookie.city": "750000000", "ks.tg": "99", "locale": "ru-RU"}


class KaspiWebScraper(ScraperBase):
    def __init__(self, **kwargs):
        super().__init__(
            platform_name="kaspi",
            base_url=kwargs.get("base_url", "https://kaspi.kz"),
            rate_limit=kwargs.get("rate_limit", 1.5),
        )
        self.set_cookies(KASPI_CITY_COOKIES)

    def _build_client_headers(self) -> dict:
        return {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/125.0.0.0 Safari/537.36",
            **KASPI_CITY_HEADERS,
            **self._auth_headers,
        }

    async def _api_search(
        self, keyword: str, page: int = 0, limit: int = 12
    ) -> dict:
        params = {
            "q": f"{keyword}:availableInZones:Magnum_ZONE1",
            "page": page,
            "limit": limit,
            "all": "false",
            "fl": "true",
            "ui": "d",
            "i": "-1",
            "c": "750000000",
        }
        headers = self._build_client_headers()
        return await self.get_json(
            "/yml/product-view/pl/filters",
            params=params,
            headers=headers,
        )

    def _parse_card(self, card: dict, keyword: str, category: str) -> Product:
        product_id = str(card.get("id", ""))
        name = card.get("title", keyword)
        price_kzt = float(card.get("unitPrice", 0))
        brand = card.get("brand", "") or ""
        rating = card.get("rating")
        if rating is not None:
            rating = float(rating)
        review_count = card.get("reviewsQuantity")
        if review_count is not None:
            review_count = int(review_count)

        images = card.get("previewImages", []) or []
        image_url = ""
        if images:
            img = images[0]
            if isinstance(img, dict):
                image_url = img.get("medium") or img.get("large") or img.get("small", "")
            else:
                image_url = str(img)

        category_ru = card.get("categoryRu", "")
        mapped_category = _reverse_category_map(category_ru) or category

        shop_link = card.get("shopLink", "") or ""
        if shop_link and not shop_link.startswith("http"):
            shop_link = f"{self.base_url}{shop_link}"

        specs = {}
        category_id = card.get("categoryId")
        if category_id:
            specs["categoryId"] = str(category_id)
        weight = card.get("weight")
        if weight:
            specs["weight"] = str(weight)

        return Product(
            platform="kaspi",
            category=mapped_category,
            name=name,
            price_kzt=price_kzt,
            rating=rating,
            review_count=review_count,
            url=shop_link,
            product_id=product_id,
            brand=brand,
            image_url=image_url,
            specs=specs,
        )

    async def search_products(
        self, keyword: str, category: str = "", max_pages: int = 5
    ) -> list[Product]:
        products = []
        page = 0
        while page < max_pages:
            logger.info(
                f"Searching kaspi keyword='{keyword}' page={page}"
            )
            try:
                data = await self._api_search(keyword, page=page)
                cards = (data.get("data") or {}).get("cards") or []
                total = (data.get("data") or {}).get("total", 0)
                logger.info(
                    f"  Page {page}: {len(cards)} cards (total={total})"
                )
                for card in cards:
                    products.append(
                        self._parse_card(card, keyword, category)
                    )
                if len(cards) < 12:
                    break
                page += 1
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 400:
                    logger.info(f"  Page {page}: no more results (400)")
                    break
                logger.warning(f"HTTP error on page {page}: {e}")
                break
            except Exception as e:
                logger.warning(f"Error on page {page}: {e}")
                break

        if products:
            self.save_products(products, category or keyword)
        return products

    async def get_product_detail(self, product_id: str) -> Optional[dict]:
        try:
            data = await self._api_search(product_id, page=0, limit=1)
            cards = (data.get("data") or {}).get("cards") or []
            if cards:
                card = cards[0]
                return self._parse_card(
                    card, card.get("title", ""), card.get("categoryRu", "")
                )
        except Exception as e:
            logger.warning(f"Failed to get detail for {product_id}: {e}")
        return None

    async def get_reviews(
        self, product_id: str, max_pages: int = 3
    ) -> list[Review]:
        logger.warning(
            f"Kaspi reviews API requires deeper investigation; "
            f"falling back to listing API for rating+count"
        )
        detail = await self.get_product_detail(product_id)
        if detail and (detail.rating is not None or detail.review_count):
            logger.info(
                f"Product {product_id}: rating={detail.rating}, "
                f"reviews={detail.review_count}"
            )
        return []

    @staticmethod
    def _extract_product_id(url_or_text: str) -> Optional[str]:
        import re
        match = re.search(r'/p/[^/]+-(\d+)', url_or_text)
        if match:
            return match.group(1)
        match = re.search(r'(\d{5,})', url_or_text)
        if match:
            return match.group(1)
        return None
