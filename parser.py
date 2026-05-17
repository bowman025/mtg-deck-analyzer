import re


class DecklistParseError(Exception):
    """Raised when the decklist file can't be read or parsed."""
    pass


def load_file(filepath: str) -> list[str]:
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return [line.strip() for line in f.readlines()]
    except FileNotFoundError:
        raise DecklistParseError(f"File not found: {filepath}")
    except IOError as e:
        raise DecklistParseError(f"Could not read file: {e}")
    


def parse_line(line: str) -> dict | None:
    if not line or line.startswith("//"):
        return None
 
    m = re.match(r"^(\d+)[xX]?\s+(.+)$", line)
    if m:
        return {"name": m.group(2).strip(), "qty": int(m.group(1))}
 
    m = re.match(r"^(.+?)\s+[xX](\d+)$", line)
    if m:
        return {"name": m.group(1).strip(), "qty": int(m.group(2))}

    if " " in line:
        return {"name": line, "qty": 1}
 
    return None
    


def parse_decklist(filepath: str) -> list[dict]:
    lines = load_file(filepath)
    deck = []
    for line in lines:
        result = parse_line(line)
        if result is not None:
            deck.append(result)
        elif line and not line.startswith("//") and " " in line:
            print(f"Warning: could not parse line, skipping: '{line}'")
    return deck


if __name__ == "__main__":
    import sys
    target = sys.argv[1] if len(sys.argv) > 1 else "sample_deck.txt"
    try:
        deck = parse_decklist(target)
        print(f"Parsed {len(deck)} card entries:\n")
        for entry in deck:
            print(f"  {entry['qty']:>2}x  {entry['name']}")
    except DecklistParseError as e:
        print(f"Error: {e}")
