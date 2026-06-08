import logging
import re
from collections import Counter
from typing import Optional

logger = logging.getLogger("sentiment")


POSITIVE_PATTERNS_CN = [
    "质量好", "不错", "满意", "推荐", "好评", "喜欢",
    "很好", "非常好", "值得", "漂亮", "好看", "实用",
    "耐用", "实惠", "性价比", "完美", "优质",
]

NEGATIVE_PATTERNS_CN = [
    "差", "问题", "退款", "退货", "坏了", "破损",
    "漏水", "生锈", "尺寸不对", "安装不了", "不符",
    "失望", "不好", "太差", "垃圾", "退换", "瑕疵",
    "掉漆", "划痕", "零件", "缺", "骗", "假",
]


def analyze_sentiment_simple(text_cn: str) -> str:
    if any(p in text_cn for p in POSITIVE_PATTERNS_CN):
        return "正面"
    if any(p in text_cn for p in NEGATIVE_PATTERNS_CN):
        return "负面"
    return "中性"


def extract_keywords(text_cn: str) -> list[str]:
    """Simple keyword extraction based on Chinese patterns"""
    keywords = set()

    # Price related
    if any(w in text_cn for w in ["价格", "价钱", "便宜", "贵", "性价比"]):
        keywords.add("价格")

    # Quality
    if any(w in text_cn for w in ["质量", "品质", "做工"]):
        keywords.add("质量")

    # Size
    if any(w in text_cn for w in ["尺寸", "大小", "大", "小"]):
        keywords.add("尺寸")

    # Installation
    if any(w in text_cn for w in ["安装", "装", "拆"]):
        keywords.add("安装")

    # Appearance
    if any(w in text_cn for w in ["外观", "颜值", "好看", "漂亮", "设计"]):
        keywords.add("外观")

    # Material
    if any(w in text_cn for w in ["材质", "材料", "锈钢", "塑料", "金属"]):
        keywords.add("材质")

    # Delivery
    if any(w in text_cn for w in ["快递", "物流", "送货", "发货", "包装"]):
        keywords.add("物流")

    # Service
    if any(w in text_cn for w in ["服务", "客服", "售后"]):
        keywords.add("服务")

    # Function
    if any(w in text_cn for w in ["功能", "好用", "实用", "方便"]):
        keywords.add("功能性")

    # Damage
    if any(w in text_cn for w in ["破损", "坏了", "漏水", "生锈", "掉漆"]):
        keywords.add("破损")

    return list(keywords)


def categorize_complaints(text_cn: str) -> list[str]:
    complaints = []

    patterns = {
        "漏水": ["漏水", "渗水", "滴水"],
        "生锈": ["生锈", "锈"],
        "尺寸不符": ["尺寸不对", "尺寸不符", "太大", "太小"],
        "安装困难": ["安装不了", "装不上", "不好装"],
        "质量问题": ["质量差", "质量不好", "次品"],
        "破损": ["破损", "碎了", "裂了", "断了"],
        "外观不符": ["色差", "不一样", "货不对板"],
        "配件问题": ["缺配件", "少零件", "缺螺丝"],
        "售后差": ["不退款", "不给退", "客服差"],
    }

    for category, keywords in patterns.items():
        if any(kw in text_cn for kw in keywords):
            complaints.append(category)

    return complaints


def summarize_sentiments(reviews: list[dict]) -> dict:
    if not reviews:
        return {}

    sentiments = Counter()
    categories = Counter()
    complaints = Counter()

    for review in reviews:
        text = review.get("text_cn", review.get("text", ""))
        sentiment = analyze_sentiment_simple(text)
        sentiments[sentiment] += 1

        for kw in extract_keywords(text):
            categories[kw] += 1

        for c in categorize_complaints(text):
            complaints[c] += 1

    total = len(reviews)
    return {
        "total_reviews": total,
        "sentiment_distribution": {
            "正面": sentiments.get("正面", 0),
            "中性": sentiments.get("中性", 0),
            "负面": sentiments.get("负面", 0),
            "正面率": round(sentiments.get("正面", 0) / total * 100, 1) if total else 0,
        },
        "top_keywords": [{"word": k, "count": v} for k, v in categories.most_common(15)],
        "top_complaints": [{"issue": k, "count": v} for k, v in complaints.most_common(10)],
    }
