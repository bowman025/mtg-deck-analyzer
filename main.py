"""
Usage:
    python main.py <decklist>                        # basic analysis
    python main.py <decklist> --format modern        # include legality check
    python main.py <decklist> --no-price             # skip price data
    python main.py <decklist> --output json          # output as JSON
    python main.py <decklist> --clear-cache          # wipe cache, then analyze
    python main.py --clear-cache                     # wipe cache and exit
"""

import argparse
import sys

from parser import parse_decklist, DecklistParseError
from scryfall import fetch_cards
from analyzer import analyze
from display import print_report, print_json
from cache import clear_cache


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mtg-check",
        description="Analyze a Magic: The Gathering decklist using Scryfall data.",
        epilog="Example: python main.py mydeck.txt --format modern",
    )
    parser.add_argument(
        "decklist",
        nargs="?",
        help="Path to your decklist .txt file",
    )
    parser.add_argument(
        "--format", "-f",
        dest="fmt",
        metavar="FORMAT",
        help="Check legality for a format (e.g. modern, standard, pioneer, commander)",
    )
    parser.add_argument(
        "--no-price",
        action="store_true",
        help="Skip price data in the report",
    )
    parser.add_argument(
        "--output", "-o",
        choices=["text", "json"],
        default="text",
        help="Output format (default: text)",
    )
    parser.add_argument(
        "--clear-cache",
        action="store_true",
        help="Delete the local card cache before running",
    )
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    if args.clear_cache:
        clear_cache()
        if not args.decklist:
            sys.exit(0)

    if not args.decklist:
        parser.print_help()
        sys.exit(1)

    try:
        deck = parse_decklist(args.decklist)
    except DecklistParseError as e:
        print(f"Error: {e}")
        sys.exit(1)

    if not deck:
        print("Error: no cards found in the decklist.")
        sys.exit(1)

    cards = fetch_cards(deck)

    if not cards:
        print("Error: could not retrieve any card data.")
        sys.exit(1)

    summary = analyze(cards, fmt=args.fmt)

    if args.no_price:
        summary["prices"] = None

    if args.output == "json":
        print_json(summary)
    else:
        print_report(summary, filename=args.decklist)


if __name__ == "__main__":
    main()
