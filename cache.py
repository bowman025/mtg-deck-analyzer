import json
import os

CACHE_DIR = "cache"
CACHE_FILE = os.path.join(CACHE_DIR, "cards.json")


def _ensure_cache_dir():
    os.makedirs(CACHE_DIR, exist_ok=True)


def load_cache() -> dict:
    if not os.path.exists(CACHE_FILE):
        return {}
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        print("Warning: cache file could not be read, starting fresh.")
        return {}


def save_cache(cache: dict):
    _ensure_cache_dir()
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2)


def get_cached(name: str, cache: dict) -> dict | None:
    return cache.get(name.lower())


def store_cards(cards: list[dict], cache: dict):
    for card in cards:
        cache[card["name"].lower()] = card


def clear_cache():
    if os.path.exists(CACHE_FILE):
        os.remove(CACHE_FILE)
        print("Cache cleared.")
    else:
        print("No cache file found.")
