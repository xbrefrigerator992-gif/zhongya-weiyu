import re
from typing import Optional


def extract_price_kzt(text: str) -> Optional[float]:
    text = re.sub(r"\s+", "", text)
    match = re.search(r"(\d+[.,]?\d*)\s*(₸|тенге|тг)", text)
    if match:
        return float(match.group(1).replace(",", "."))
    return None


def extract_rating(text: str) -> Optional[float]:
    match = re.search(r"(\d[.,]\d)", text)
    if match:
        return float(match.group(1).replace(",", "."))
    return None


def extract_review_count(text: str) -> Optional[int]:
    match = re.search(r"(\d+)\s*(отзыв|отзыва|отзывов)", text)
    if match:
        return int(match.group(1))
    return None


def clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def safe_get(d: dict, *keys, default=""):
    for key in keys:
        if isinstance(d, dict):
            d = d.get(key)
        else:
            return default
    return d if d is not None else default
