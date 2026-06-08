import logging
from collections import Counter
from statistics import mean, median

from src.core.data_pipeline import load_products, load_reviews

logger = logging.getLogger("market_analysis")


def analyze_price_distribution(products: list[dict]) -> dict:
    if not products:
        return {}

    prices = [p.get("price_kzt", 0) for p in products if p.get("price_kzt", 0) > 0]
    if not prices:
        return {}

    prices.sort()
    n = len(prices)
    return {
        "total_products": n,
        "min_price": min(prices),
        "max_price": max(prices),
        "avg_price": round(mean(prices), 2),
        "median_price": round(median(prices), 2),
        "p25_price": prices[int(n * 0.25)],
        "p75_price": prices[int(n * 0.75)],
        "price_segments": {
            "经济型 (<20000 ₸)": sum(1 for p in prices if p < 20000),
            "中端 (20000-60000 ₸)": sum(1 for p in prices if 20000 <= p <= 60000),
            "高端 (>60000 ₸)": sum(1 for p in prices if p > 60000),
        },
    }


def analyze_rating_distribution(products: list[dict]) -> dict:
    ratings = [p.get("rating", 0) for p in products if p.get("rating")]
    if not ratings:
        return {}
    return {
        "avg_rating": round(mean(ratings), 2),
        "distribution": {
            "5星": sum(1 for r in ratings if r >= 4.5),
            "4星": sum(1 for r in ratings if 3.5 <= r < 4.5),
            "3星": sum(1 for r in ratings if 2.5 <= r < 3.5),
            "低分 (<2.5)": sum(1 for r in ratings if r < 2.5),
        },
    }


def get_top_products(products: list[dict], top_n: int = 20) -> list[dict]:
    sorted_by_rating = sorted(
        [p for p in products if p.get("rating")],
        key=lambda x: (-x["rating"], -(x.get("review_count") or 0)),
    )
    return sorted_by_rating[:top_n]


def analyze_brands(products: list[dict]) -> list[dict]:
    brand_counter = Counter()
    for p in products:
        brand = (p.get("brand") or "").strip()
        if brand and brand.lower() not in ("", "нет", "unknown", "no brand"):
            brand_counter[brand] += 1
    return [
        {"brand": b, "count": c}
        for b, c in brand_counter.most_common(20)
    ]


def generate_category_summary(products: list[dict]) -> dict:
    categories = {}
    for p in products:
        cat = p.get("category", "其他")
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(p)

    summary = {}
    for cat, items in categories.items():
        summary[cat] = {
            "count": len(items),
            "price_analysis": analyze_price_distribution(items),
            "rating_analysis": analyze_rating_distribution(items),
            "top_products": get_top_products(items, 5),
        }
    return summary


def generate_full_analysis(platform: str = "kaspi") -> dict:
    products = list(load_products(platform))
    if not products:
        logger.warning(f"No products found for {platform}")
        return {}

    logger.info(f"Analyzing {len(products)} products from {platform}")

    all_reviews = list(load_reviews(platform))

    return {
        "platform": platform,
        "total_products": len(products),
        "total_reviews": len(all_reviews),
        "category_summary": generate_category_summary(products),
        "overall_prices": analyze_price_distribution(products),
        "overall_ratings": analyze_rating_distribution(products),
        "top_overall": get_top_products(products, 10),
        "brands": analyze_brands(products),
    }
