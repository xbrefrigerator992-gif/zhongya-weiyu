import csv
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Iterator

from src.config import KZT_TO_CNY, KZT_TO_USD, DATA_DIR

logger = logging.getLogger("pipeline")


def load_products(platform: str, category: str = None) -> Iterator[dict]:
    pattern = f"{category}_products.jsonl" if category else "*_products.jsonl"
    for path in Path(f"data/{platform}").glob(pattern):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    yield json.loads(line)


def load_reviews(platform: str, product_id: str = None) -> Iterator[dict]:
    reviews_dir = Path(f"data/{platform}/reviews")
    if not reviews_dir.exists():
        return
    paths = [reviews_dir / f"{product_id}.jsonl"] if product_id else reviews_dir.glob("*.jsonl")
    for path in paths:
        if not path.exists():
            continue
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    yield json.loads(line)


def convert_price_kzt(price_kzt: float) -> dict:
    return {
        "price_kzt": round(price_kzt, 2),
        "price_cny": round(price_kzt * KZT_TO_CNY, 2),
        "price_usd": round(price_kzt * KZT_TO_USD, 2),
    }


def export_to_csv(data: list[dict], filepath: str, fieldnames: list[str] = None):
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not data:
        logger.warning(f"No data to export to {filepath}")
        return
    fieldnames = fieldnames or list(data[0].keys())
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)
    logger.info(f"Exported {len(data)} rows to {filepath}")


def export_all_to_csv():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = DATA_DIR / "exports"
    out.mkdir(parents=True, exist_ok=True)

    for platform in ["kaspi", "ozon", "wildberries"]:
        products = list(load_products(platform))
        if products:
            export_to_csv(products, str(out / f"{platform}_products_{ts}.csv"))

        reviews = list(load_reviews(platform))
        if reviews:
            export_to_csv(reviews, str(out / f"{platform}_reviews_{ts}.csv"))

    logger.info(f"All exports saved to {out}")
