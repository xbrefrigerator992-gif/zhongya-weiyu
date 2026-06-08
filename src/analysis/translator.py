import hashlib
import json
import logging
import re
from pathlib import Path
from typing import Optional

from src.config import BAIDU_APP_ID, BAIDU_API_KEY, DEEPL_API_KEY, OUTPUT_DIR

logger = logging.getLogger("translator")


class Translator:
    def __init__(self, engine: str = "mock"):
        self.engine = engine
        self._cache_dir = OUTPUT_DIR / "translations"
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        self._cache_file = self._cache_dir / "cache.json"
        self._cache: dict[str, str] = {}
        self._load_cache()

    def _load_cache(self):
        if self._cache_file.exists():
            try:
                with open(self._cache_file, encoding="utf-8") as f:
                    self._cache = json.load(f)
            except Exception:
                self._cache = {}

    def _save_cache(self):
        with open(self._cache_file, "w", encoding="utf-8") as f:
            json.dump(self._cache, f, ensure_ascii=False, indent=2)

    def _cache_key(self, text: str) -> str:
        return hashlib.md5(text.encode()).hexdigest()

    async def translate(self, text: str, target_lang: str = "zh") -> str:
        if not text or len(text.strip()) < 2:
            return text

        key = self._cache_key(text)
        if key in self._cache:
            return self._cache[key]

        result = await self._do_translate(text, target_lang)
        self._cache[key] = result
        self._save_cache()
        return result

    async def _do_translate(self, text: str, target_lang: str) -> str:
        if self.engine == "baidu" and BAIDU_APP_ID and BAIDU_API_KEY:
            return await self._baidu_translate(text, target_lang)
        elif self.engine == "deepl" and DEEPL_API_KEY:
            return await self._deepl_translate(text, target_lang)
        else:
            return self._mock_translate(text)

    async def _baidu_translate(self, text: str, target_lang: str) -> str:
        import httpx
        import random

        salt = random.randint(32768, 65536)
        sign_str = BAIDU_APP_ID + text + str(salt) + BAIDU_API_KEY
        sign = hashlib.md5(sign_str.encode()).hexdigest()

        async with httpx.AsyncClient() as client:
            resp = await client.get("https://fanyi-api.baidu.com/api/trans/vip/translate", params={
                "q": text,
                "from": "ru",
                "to": target_lang,
                "appid": BAIDU_APP_ID,
                "salt": salt,
                "sign": sign,
            })
            data = resp.json()
            if "trans_result" in data:
                return "\n".join(item["dst"] for item in data["trans_result"])
            logger.warning(f"Baidu translate error: {data}")
            return text

    async def _deepl_translate(self, text: str, target_lang: str) -> str:
        import httpx

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "https://api-free.deepl.com/v2/translate",
                data={
                    "auth_key": DEEPL_API_KEY,
                    "text": text,
                    "source_lang": "RU",
                    "target_lang": "ZH",
                },
            )
            data = resp.json()
            if "translations" in data:
                return data["translations"][0]["text"]
            logger.warning(f"DeepL error: {data}")
            return text

    def _mock_translate(self, text: str) -> str:
        base = "[俄→中] " + text[:100]
        if len(text) > 100:
            base += "..."
        return base

    async def translate_batch(self, texts: list[str]) -> list[str]:
        results = []
        for text in texts:
            translated = await self.translate(text)
            results.append(translated)
        return results
