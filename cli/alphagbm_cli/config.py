"""Configuration management — API key and base URL stored in ~/.alphagbm/config.json"""

import json
import os
from pathlib import Path

CONFIG_DIR = Path.home() / ".alphagbm"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULTS = {
    "api_key": "",
    "base_url": "https://www.alphagbm.com",
}

# Origins that older releases persisted into config.json and that no longer serve
# the API (Zeabur deployment removed, every path answers 404).
RETIRED_BASE_URLS = frozenset({
    "https://alphagbm.zeabur.app",
    "https://alphagbm-staging.zeabur.app",
})


def _ensure_dir():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)


def normalize_base_url(url) -> str:
    """Point retired hosts, the bare domain and unusable values at the live origin."""
    if not isinstance(url, str):
        return DEFAULTS["base_url"]
    url = url.strip().rstrip("/")
    if not url:
        return DEFAULTS["base_url"]
    if url in RETIRED_BASE_URLS:
        return DEFAULTS["base_url"]
    if url == "https://alphagbm.com":
        # The bare domain answers 307 to www and requests are not redirected.
        return DEFAULTS["base_url"]
    return url


def load_config() -> dict:
    """Load config from file, falling back to env vars then defaults."""
    cfg = dict(DEFAULTS)

    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE) as f:
                cfg.update(json.load(f))
        except (json.JSONDecodeError, IOError):
            pass

    # `config set-key` persisted whatever base_url was current at the time, so
    # installs upgraded from an old release still carry the dead origin on disk.
    # Rewrite the file *before* env overrides are applied, otherwise the rewrite
    # would copy a key supplied through the environment onto disk.
    normalized = normalize_base_url(cfg.get("base_url", ""))
    if normalized != cfg.get("base_url"):
        cfg["base_url"] = normalized
        try:
            save_config(cfg)
        except OSError:
            pass

    # Env vars override file
    if os.environ.get("ALPHAGBM_API_KEY"):
        cfg["api_key"] = os.environ["ALPHAGBM_API_KEY"]
    if os.environ.get("ALPHAGBM_BASE_URL"):
        cfg["base_url"] = normalize_base_url(os.environ["ALPHAGBM_BASE_URL"])

    return cfg


def save_config(cfg: dict):
    """Persist config to disk."""
    _ensure_dir()
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)


def get_api_key() -> str:
    return load_config()["api_key"]


def get_base_url() -> str:
    return load_config()["base_url"]
