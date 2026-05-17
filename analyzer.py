def _is_land(card: dict) -> bool:
    return "Land" in card.get("type_line", "")


def _expand(cards: list[dict]) -> list[dict]:
    expanded = []
    for card in cards:
        expanded.extend([card] * card.get("qty", 1))
    return expanded


def count_cards(cards: list[dict]) -> int:
    """Total number of cards in the deck (sum of all quantities)."""
    return sum(card.get("qty", 1) for card in cards)


def mana_curve(cards: list[dict]) -> dict:
    buckets = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0, 5: 0, "6+": 0}
    for card in _expand(cards):
        if _is_land(card):
            continue
        cmc = int(card.get("cmc", 0))
        key = cmc if cmc <= 5 else "6+"
        buckets[key] += 1
    return buckets


def average_cmc(cards: list[dict]) -> float:
    non_lands = [c for c in _expand(cards) if not _is_land(c)]
    if not non_lands:
        return 0.0
    total = sum(card.get("cmc", 0) for card in non_lands)
    return round(total / len(non_lands), 2)


def color_breakdown(cards: list[dict]) -> dict:
    breakdown = {"W": 0, "U": 0, "B": 0, "R": 0, "G": 0,
                 "Multicolor": 0, "Colorless": 0, "Land": 0}

    for card in _expand(cards):
        if _is_land(card):
            breakdown["Land"] += 1
            continue
        colors = card.get("colors", [])
        if len(colors) > 1:
            breakdown["Multicolor"] += 1
        elif len(colors) == 1:
            breakdown[colors[0]] += 1
        else:
            breakdown["Colorless"] += 1

    return breakdown


def type_breakdown(cards: list[dict]) -> dict:
    types = ["Land", "Creature", "Instant", "Sorcery",
             "Enchantment", "Artifact", "Planeswalker"]
    breakdown = {t: 0 for t in types}
    breakdown["Other"] = 0

    for card in _expand(cards):
        type_line = card.get("type_line", "")
        matched = False
        for t in types:
            if t in type_line:
                breakdown[t] += 1
                matched = True
                break
        if not matched:
            breakdown["Other"] += 1

    return breakdown


def format_legality(cards: list[dict], fmt: str) -> dict:
    illegal = []
    for card in cards:
        legalities = card.get("legalities", {})
        status = legalities.get(fmt, "unknown")
        if status not in ("legal", "restricted"):
            illegal.append({"name": card["name"], "status": status})

    return {
        "format": fmt,
        "legal": len(illegal) == 0,
        "illegal_cards": illegal,
    }


def price_summary(cards: list[dict]) -> dict:
    total_usd = 0.0
    total_eur = 0.0
    missing = 0

    for card in cards:
        prices = card.get("prices", {})
        qty = card.get("qty", 1)

        usd = prices.get("usd")
        eur = prices.get("eur")

        if usd is None and eur is None:
            missing += 1
            continue

        if usd is not None:
            total_usd += float(usd) * qty
        if eur is not None:
            total_eur += float(eur) * qty

    return {
        "usd": round(total_usd, 2),
        "eur": round(total_eur, 2),
        "missing": missing,
    }


def analyze(cards: list[dict], fmt: str | None = None) -> dict:
    return {
        "total_cards": count_cards(cards),
        "mana_curve": mana_curve(cards),
        "average_cmc": average_cmc(cards),
        "colors": color_breakdown(cards),
        "types": type_breakdown(cards),
        "prices": price_summary(cards),
        "legality": format_legality(cards, fmt) if fmt else None,
    }


if __name__ == "__main__":
    import sys
    import json
    from parser import parse_decklist
    from scryfall import fetch_cards

    fmt = sys.argv[1] if len(sys.argv) > 1 else None
    deck = parse_decklist("sample_deck.txt")
    cards = fetch_cards(deck)
    summary = analyze(cards, fmt)
    print(json.dumps(summary, indent=2))
