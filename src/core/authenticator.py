import json
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger("authenticator")


class Authenticator:
    def __init__(self):
        self._tokens: dict[str, dict] = {}
        self._cookies: dict[str, dict] = {}
        self._storage_path = Path("data/auth")

    def set_web_session(self, platform: str, cookies: dict):
        self._cookies[platform] = cookies
        logger.info(f"Web session set for {platform} ({len(cookies)} cookies)")

    def set_app_token(self, platform: str, token: str, headers: Optional[dict] = None):
        self._tokens[platform] = {
            "token": token,
            "headers": headers or {},
        }
        logger.info(f"App token set for {platform}")

    def get_web_cookies(self, platform: str) -> dict:
        return self._cookies.get(platform, {})

    def get_app_headers(self, platform: str) -> dict:
        entry = self._tokens.get(platform)
        if not entry:
            return {}
        return {
            "Authorization": f"Bearer {entry['token']}",
            **entry.get("headers", {}),
        }

    def save(self):
        self._storage_path.mkdir(parents=True, exist_ok=True)
        with open(self._storage_path / "auth.json", "w") as f:
            json.dump({
                "cookies": {k: list(v.items()) for k, v in self._cookies.items()},
                "tokens": self._tokens,
            }, f, indent=2)

    def load(self):
        path = self._storage_path / "auth.json"
        if not path.exists():
            logger.info("No saved auth data found")
            return
        with open(path) as f:
            data = json.load(f)
        self._cookies = {k: dict(v) for k, v in data.get("cookies", {}).items()}
        self._tokens = data.get("tokens", {})
        logger.info(f"Loaded auth data for platforms: {list(self._cookies.keys()) + list(self._tokens.keys())}")

    def has_session(self, platform: str) -> bool:
        return platform in self._cookies or platform in self._tokens
