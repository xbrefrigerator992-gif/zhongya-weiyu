import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"

KZT_TO_CNY = 0.016
KZT_TO_USD = 0.0022

PLATFORMS = {
    "kaspi": {
        "name": "Kaspi.kz",
        "base_url": "https://kaspi.kz",
        "shop_url": "https://kaspi.kz/shop",
        "search_url": "https://kaspi.kz/shop/search/",
        "categories": {
            "Тумбы под раковину": "/shop/c/bathroom/all",
            "Шкафы в ванную": "/shop/c/bathroom/all",
            "Раковины": "/shop/c/construction%20and%20repair",
            "Смесители": "/shop/c/construction%20and%20repair",
            "Комплекты для ванной": "/shop/c/bathroom/all",
        },
        "rate_limit": 2.0,
    },
    "ozon": {
        "name": "Ozon.kz",
        "base_url": "https://ozon.kz",
        "rate_limit": 3.0,
    },
    "wildberries": {
        "name": "Wildberries",
        "base_url": "https://www.wildberries.kz",
        "rate_limit": 3.0,
    },
}

SEARCH_KEYWORDS = {
    "mirror_cabinet": [
        "зеркальный шкаф для ванной",
        "шкаф зеркало ванная",
        "зеркало с шкафчиком в ванную",
    ],
    "washbasin": [
        "раковина для ванной",
        "умывальник",
        "раковина накладная",
    ],
    "faucet": [
        "смеситель для раковины",
        "смеситель для ванной",
        "смеситель для душа",
    ],
    "cabinet": [
        "тумба под раковину",
        "шкаф для ванной комнаты",
        "мебель для ванной",
    ],
    "bathroom_set": [
        "комплект для ванной",
        "гарнитур для ванной",
        "набор мебели для ванной",
    ],
}

CATEGORY_MAP = {
    "Тумбы под раковину": "浴室柜",
    "Шкафы в ванную": "镜柜",
    "Раковины": "洗手盆",
    "Смесители": "水龙头",
    "Комплекты для ванной": "浴室套装",
}

HS_CODES = {
    "ceramic_sinks": "6910.10",
    "stainless_steel_sinks": "7324.90",
    "faucets": "8481.90",
    "brass_fittings": "7418.20",
    "plastic_sanitary": "3922.10",
}

PROXY = None
TRANSLATOR_API = "baidu"
BAIDU_APP_ID = os.getenv("BAIDU_TRANSLATE_APP_ID", "")
BAIDU_API_KEY = os.getenv("BAIDU_TRANSLATE_API_KEY", "")
DEEPL_API_KEY = os.getenv("DEEPL_API_KEY", "")

MAX_PRODUCTS_PER_CATEGORY = 60
MAX_REVIEWS_PER_PRODUCT = 20
REQUEST_TIMEOUT = 30
MAX_RETRIES = 3
