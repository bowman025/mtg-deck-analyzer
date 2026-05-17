COLOR_NAMES = {
    "W": "White",
    "U": "Blue",
    "B": "Black",
    "R": "Red",
    "G": "Green",
    "Multicolor": "Multicolor",
    "Colorless": "Colorless",
    "Land": "Land",
}

BAR_CHAR = "█"
BAR_MAX_WIDTH = 20


def _bar(count: int, max_count: int) -> str:
    if max_count == 0:
        return ""
    filled = round((count / max_count) * BAR_MAX_WIDTH)
    return BAR_CHAR * filled


def _section(title: str):
    print(f"\n  {title}")
    print(f"  {'─' * 36}")


def print_report(summary: dict, filename: str = ""):
    total = summary["total_cards"]
    header = f"  Deck Analysis — {filename}" if filename else "  Deck Analysis"

    print()
    print("  " + "═" * 36)
    print(header)
    print(f"  {total} cards total")
    print("  " + "═" * 36)

    _section("Mana Curve  (non-lands)")
    curve = summary["mana_curve"]
    max_count = max(curve.values()) if curve else 1
    for key in [0, 1, 2, 3, 4, 5, "6+"]:
        count = curve.get(key, curve.get(str(key), 0))
        bar = _bar(count, max_count)
        label = f"{key}cc" if key != "6+" else "6+cc"
        print(f"    {label:<6} {bar:<{BAR_MAX_WIDTH}}  {count}")
    print(f"\n    Avg CMC: {summary['average_cmc']}")

    _section("Colors")
    colors = summary["colors"]
    for code, name in COLOR_NAMES.items():
        count = colors.get(code, 0)
        if count == 0:
            continue
        print(f"    {name:<12} {count}")

    _section("Card Types")
    types = summary["types"]
    for type_name, count in types.items():
        if count == 0:
            continue
        print(f"    {type_name:<14} {count}")

    if summary.get("prices") is not None:
        _section("Estimated Price")
        prices = summary["prices"]
        print(f"    USD  ${prices['usd']:.2f}")
        print(f"    EUR  €{prices['eur']:.2f}")
        if prices["missing"] > 0:
            print(f"    ({prices['missing']} card(s) had no price data)")

    legality = summary.get("legality")
    if legality:
        _section(f"Format Legality — {legality['format'].capitalize()}")
        if legality["legal"]:
            print(f"    ✓ Deck is legal in {legality['format'].capitalize()}")
        else:
            print(f"    ✗ Deck is NOT legal in {legality['format'].capitalize()}")
            for card in legality["illegal_cards"]:
                status = card['status'].replace("_", " ")
                print(f"      - {card['name']} ({status})")

    print()
    print("  " + "═" * 36)
    print()


def print_json(summary: dict):
    import json
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    import sys
    from parser import parse_decklist
    from scryfall import fetch_cards
    from analyzer import analyze

    fmt = sys.argv[1] if len(sys.argv) > 1 else None
    deck = parse_decklist("sample_deck.txt")
    cards = fetch_cards(deck)
    summary = analyze(cards, fmt)
    print_report(summary, filename="sample_deck.txt")
