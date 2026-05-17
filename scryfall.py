import time
import requests
from cache import load_cache, save_cache, get_cached, store_cards

SCRYFALL_COLLECTION_URL = "https://api.scryfall.com/cards/collection"
SCRYFALL_AUTOCOMPLETE_URL = "https://api.scryfall.com/cards/autocomplete"
RATE_LIMIT_DELAY = 0.1
BATCH_SIZE = 75


def _fetch_batch(names: list[str]) -> tuple[list[dict], list[str]]:
    identifiers = [{"name": name} for name in names]
    payload = {"identifiers": identifiers}

    response = requests.post(
        SCRYFALL_COLLECTION_URL,
        json=payload,
        headers={"Content-Type": "application/json"}
    )
    response.raise_for_status()
    data = response.json()

    found = data.get("data", [])
    not_found = [card["name"] for card in data.get("not_found", [])]
    return found, not_found


def _suggest_card_name(name: str) -> str | None:
    try:
        time.sleep(RATE_LIMIT_DELAY)
        response = requests.get(
            SCRYFALL_AUTOCOMPLETE_URL,
            params={"q": name}
        )
        response.raise_for_status()
        data = response.json()
        suggestions = data.get("data", [])
        return suggestions[0] if suggestions else None
    except Exception:
        return None


def fetch_cards(deck: list[dict]) -> list[dict]:
    cache = load_cache()
    cached_cards = []
    to_fetch = []

    for entry in deck:
        cached = get_cached(entry["name"], cache)
        if cached:
            cached_cards.append({**cached, "qty": entry["qty"]})
        else:
            to_fetch.append(entry)

    if not to_fetch:
        print(f"All {len(deck)} cards loaded from cache.")
        return cached_cards

    print(f"Fetching {len(to_fetch)} cards from Scryfall "
          f"({len(cached_cards)} loaded from cache)...")

    names_to_fetch = [entry["name"] for entry in to_fetch]
    batches = [
        names_to_fetch[i:i + BATCH_SIZE]
        for i in range(0, len(names_to_fetch), BATCH_SIZE)
    ]

    fetched_cards = []
    all_not_found = []

    for i, batch in enumerate(batches):
        if i > 0:
            time.sleep(RATE_LIMIT_DELAY)

        found, not_found = _fetch_batch(batch)
        fetched_cards.extend(found)
        all_not_found.extend(not_found)

    for name in all_not_found:
        suggestion = _suggest_card_name(name)
        if suggestion:
            print(f"Warning: card not found: '{name}'. Did you mean '{suggestion}'?")
        else:
            print(f"Warning: card not found: '{name}'. Check the spelling.")

    store_cards(fetched_cards, cache)
    save_cache(cache)

    qty_lookup = {entry["name"].lower(): entry["qty"] for entry in to_fetch}

    fetched_with_qty = [
        {**card, "qty": qty_lookup.get(card["name"].lower(), 1)}
        for card in fetched_cards
    ]

    return cached_cards + fetched_with_qty


if __name__ == "__main__":
    from parser import parse_decklist
    deck = parse_decklist("sample_deck.txt")
    cards = fetch_cards(deck)
    for c in cards:
        print(c["name"], c["qty"])
