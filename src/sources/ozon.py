import logging

from src.core.scraper_base import ScraperBase, Product, Review

logger = logging.getLogger("ozon")


class OzonScraper(ScraperBase):
    def __init__(self, **kwargs):
        super().__init__(
            platform_name="ozon",
            base_url=kwargs.get("base_url", "https://ozon.kz"),
            rate_limit=kwargs.get("rate_limit", 3.0),
        )

    async def search_products(self, keyword: str, category: str = "", max_pages: int = 3) -> list[Product]:
        logger.info(f"Ozon search: {keyword} (not yet implemented)")
        return []

    async def get_reviews(self, product_id: str, max_pages: int = 3) -> list[Review]:
        logger.info(f"Ozon reviews: {product_id} (not yet implemented)")
        return []
