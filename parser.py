import re


class DecklistParseError(Exception):
    """Raised when the decklist file can't be read or parsed."""
    pass


def load_file(filepath: str) -> list[str]:
    


def parse_line(line: str) -> dict | None:
    


def parse_decklist(filepath: str) -> list[dict]:
    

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
