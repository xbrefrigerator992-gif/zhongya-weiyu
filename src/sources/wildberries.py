import logging
from typing import Optional

import httpx

from src.core.scraper_base import ScraperBase, Product, Review
from src.config import CATEGORY_MAP

logger = logging.getLogger("wildberries")

WB_DEST = -1257786
WB_SEARCH_URL = "https://search.wb.ru/exactmatch/ru/common/v4/search"


def _reverse_category_map(russian_cat) -> str:
    if isinstance(russian_cat, list):
        russian_cat = russian_cat[-1] if russian_cat else ""
    russian_cat = str(russian_cat)
    for ru, zh in CATEGORY_MAP.items():
        if ru.lower() in russian_cat.lower() or russian_cat.lower() in ru.lower():
            return zh
    return russian_cat


def _build_image_url(product_id: int) -> str:
    vol = product_id // 100000
    part = product_id // 1000
    basket = vol // 100 if vol >= 100 else vol
    return (
        f"https://basket-{basket}.wb.ru/vol{vol}/part{part}/"
        f"{product_id}/images/big/1.jpg"
    )


class WildberriesScraper(ScraperBase):
    def __init__(self, **kwargs):
        super().__init__(
            platform_name="wildberries",
            base_url=kwargs.get("base_url", "https://www.wildberries.kz"),
            rate_limit=kwargs.get("rate_limit", 8.0),
        )

    def _build_headers(self) -> dict:
        return {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/125.0.0.0 Safari/537.36",
        }

    async def _api_search(
        self, keyword: str, page: int = 1, limit: int = 100
    ) -> dict:
        params = {
            "query": keyword,
            "dest": WB_DEST,
            "resultset": "catalog",
            "page": page,
            "limit": limit,
        }
        headers = self._build_headers()
        return await self.get_json(WB_SEARCH_URL, params=params, headers=headers)

    def _parse_product(
        self, item: dict, keyword: str, category: str
    ) -> Product:
        product_id = str(item.get("id", ""))
        name = item.get("name", keyword)

        sizes = item.get("sizes") or []
        price_info = sizes[0].get("price", {}) if sizes else {}
        basic = price_info.get("basic", 0) or 0
        product_price = price_info.get("product", 0) or 0
        price_kzt = float(product_price) / 100.0

        rating = item.get("reviewRating")
        if rating is not None:
            rating = float(rating)
        review_count = item.get("feedbacks", 0) or 0
        brand = item.get("brand", "") or ""
        supplier = item.get("supplier", "") or ""

        pid = item.get("id", 0)
        image_url = _build_image_url(pid) if pid else ""

        return Product(
            platform="wildberries",
            category=category,
            name=name,
            price_kzt=price_kzt,
            rating=rating,
            review_count=int(review_count),
            url=f"https://www.wildberries.kz/catalog/{pid}/detail.aspx",
            product_id=product_id,
            brand=brand,
            seller=supplier,
            image_url=image_url,
        )

    async def search_products(
        self, keyword: str, category: str = "", max_pages: int = 2
    ) -> list[Product]:
        products = []
        page = 1
        while page <= max_pages:
            logger.info(
                f"Searching wildberries keyword='{keyword}' page={page}"
            )
            try:
                data = await self._api_search(keyword, page=page)
                items = data.get("products") or []
                total = data.get("total", 0)
                logger.info(
                    f"  Page {page}: {len(items)} items (total={total})"
                )
                for item in items:
                    products.append(
                        self._parse_product(item, keyword, category)
                    )
                if len(items) < 100:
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

    async def get_product_detail(
        self, product_id: str
    ) -> Optional[Product]:
        try:
            data = await self._api_search(product_id, page=1, limit=1)
            items = data.get("products") or []
            if items:
                return self._parse_product(
                    items[0], items[0].get("name", ""), ""
                )
        except Exception as e:
            logger.warning(
                f"Failed to get detail for {product_id}: {e}"
            )
        return None

    async def get_reviews(
        self, product_id: str, max_pages: int = 3
    ) -> list[Review]:
        logger.warning(
            f"Wildberries reviews API requires browser session; "
            f"falling back to search API for rating+count"
        )
        detail = await self.get_product_detail(product_id)
        if detail and (detail.rating is not None or detail.review_count):
            logger.info(
                f"Product {product_id}: rating={detail.rating}, "
                f"reviews={detail.review_count}"
            )
        return []
