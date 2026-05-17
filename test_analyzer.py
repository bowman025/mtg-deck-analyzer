import unittest

from analyzer import (
    count_cards,
    mana_curve,
    average_cmc,
    color_breakdown,
    type_breakdown,
    format_legality,
    price_summary,
    analyze,
)


def make_card(
    name="Test Card",
    qty=1,
    cmc=2.0,
    colors=None,
    type_line="Instant",
    legalities=None,
    prices=None,
):
    return {
        "name": name,
        "qty": qty,
        "cmc": cmc,
        "colors": colors if colors is not None else [],
        "type_line": type_line,
        "legalities": legalities or {"modern": "legal", "standard": "not_legal"},
        "prices": prices or {"usd": "1.00", "eur": "0.90"},
    }


def make_land(name="Forest", qty=1):
    return make_card(
        name=name,
        qty=qty,
        cmc=0.0,
        colors=[],
        type_line="Basic Land — Forest",
        prices={"usd": None, "eur": None},
    )


class TestCountCards(unittest.TestCase):

    def test_single_card(self):
        self.assertEqual(count_cards([make_card(qty=1)]), 1)

    def test_multiple_quantities(self):
        cards = [make_card(qty=4), make_card(qty=3), make_card(qty=2)]
        self.assertEqual(count_cards(cards), 9)

    def test_empty_deck(self):
        self.assertEqual(count_cards([]), 0)


class TestManaCurve(unittest.TestCase):

    def test_buckets_always_present(self):
        result = mana_curve([])
        for key in [0, 1, 2, 3, 4, 5, "6+"]:
            self.assertIn(key, result)

    def test_correct_bucket_assignment(self):
        cards = [
            make_card(cmc=1.0, qty=4),
            make_card(cmc=2.0, qty=3),
            make_card(cmc=3.0, qty=2),
        ]
        curve = mana_curve(cards)
        self.assertEqual(curve[1], 4)
        self.assertEqual(curve[2], 3)
        self.assertEqual(curve[3], 2)

    def test_high_cmc_goes_to_6plus(self):
        cards = [make_card(cmc=7.0, qty=2), make_card(cmc=6.0, qty=1)]
        curve = mana_curve(cards)
        self.assertEqual(curve["6+"], 3)

    def test_lands_excluded(self):
        cards = [make_land(qty=10), make_card(cmc=1.0, qty=4)]
        curve = mana_curve(cards)
        self.assertEqual(sum(curve.values()), 4)

    def test_weighted_by_qty(self):
        cards = [make_card(cmc=2.0, qty=4)]
        curve = mana_curve(cards)
        self.assertEqual(curve[2], 4)


class TestAverageCmc(unittest.TestCase):

    def test_basic_average(self):
        cards = [make_card(cmc=1.0, qty=1), make_card(cmc=3.0, qty=1)]
        self.assertEqual(average_cmc(cards), 2.0)

    def test_weighted_by_qty(self):
        cards = [make_card(cmc=1.0, qty=4), make_card(cmc=5.0, qty=1)]
        self.assertEqual(average_cmc(cards), 1.8)

    def test_lands_excluded(self):
        cards = [make_card(cmc=3.0, qty=1), make_land(qty=10)]
        self.assertEqual(average_cmc(cards), 3.0)

    def test_empty_returns_zero(self):
        self.assertEqual(average_cmc([]), 0.0)

    def test_only_lands_returns_zero(self):
        self.assertEqual(average_cmc([make_land(qty=20)]), 0.0)

    def test_result_is_rounded(self):
        cards = [make_card(cmc=1.0, qty=1), make_card(cmc=0.0, qty=2)]
        result = average_cmc(cards)
        self.assertEqual(result, round(result, 2))


class TestColorBreakdown(unittest.TestCase):

    def test_single_color(self):
        cards = [make_card(colors=["R"], qty=4)]
        result = color_breakdown(cards)
        self.assertEqual(result["R"], 4)

    def test_multicolor(self):
        cards = [make_card(colors=["R", "G"], qty=2)]
        result = color_breakdown(cards)
        self.assertEqual(result["Multicolor"], 2)

    def test_colorless(self):
        cards = [make_card(colors=[], type_line="Artifact", qty=3)]
        result = color_breakdown(cards)
        self.assertEqual(result["Colorless"], 3)

    def test_lands_counted_separately(self):
        cards = [make_land(qty=10)]
        result = color_breakdown(cards)
        self.assertEqual(result["Land"], 10)

    def test_all_keys_present(self):
        result = color_breakdown([])
        for key in ["W", "U", "B", "R", "G", "Multicolor", "Colorless", "Land"]:
            self.assertIn(key, result)

    def test_mixed_colors(self):
        cards = [
            make_card(colors=["W"], qty=2),
            make_card(colors=["U"], qty=3),
            make_card(colors=["W", "U"], qty=1),
        ]
        result = color_breakdown(cards)
        self.assertEqual(result["W"], 2)
        self.assertEqual(result["U"], 3)
        self.assertEqual(result["Multicolor"], 1)


class TestTypeBreakdown(unittest.TestCase):

    def test_basic_types(self):
        cards = [
            make_card(type_line="Creature — Elf", qty=4),
            make_card(type_line="Instant", qty=3),
            make_card(type_line="Sorcery", qty=2),
        ]
        result = type_breakdown(cards)
        self.assertEqual(result["Creature"], 4)
        self.assertEqual(result["Instant"], 3)
        self.assertEqual(result["Sorcery"], 2)

    def test_land_type(self):
        cards = [make_land(qty=10)]
        result = type_breakdown(cards)
        self.assertEqual(result["Land"], 10)

    def test_all_keys_present(self):
        result = type_breakdown([])
        for key in ["Land", "Creature", "Instant", "Sorcery",
                    "Enchantment", "Artifact", "Planeswalker", "Other"]:
            self.assertIn(key, result)

    def test_artifact_creature(self):
        cards = [make_card(type_line="Artifact Creature — Golem", qty=2)]
        result = type_breakdown(cards)
        self.assertEqual(result["Creature"], 2)
        self.assertEqual(result["Artifact"], 0)

    def test_weighted_by_qty(self):
        cards = [make_card(type_line="Instant", qty=4)]
        result = type_breakdown(cards)
        self.assertEqual(result["Instant"], 4)


class TestFormatLegality(unittest.TestCase):

    def test_all_legal(self):
        cards = [
            make_card(legalities={"modern": "legal"}),
            make_card(legalities={"modern": "legal"}),
        ]
        result = format_legality(cards, "modern")
        self.assertTrue(result["legal"])
        self.assertEqual(result["illegal_cards"], [])

    def test_some_illegal(self):
        cards = [
            make_card(name="Legal Card", legalities={"modern": "legal"}),
            make_card(name="Banned Card", legalities={"modern": "banned"}),
        ]
        result = format_legality(cards, "modern")
        self.assertFalse(result["legal"])
        self.assertEqual(len(result["illegal_cards"]), 1)
        self.assertEqual(result["illegal_cards"][0]["name"], "Banned Card")

    def test_restricted_counts_as_legal(self):
        cards = [make_card(legalities={"vintage": "restricted"})]
        result = format_legality(cards, "vintage")
        self.assertTrue(result["legal"])

    def test_format_key_in_result(self):
        result = format_legality([], "pioneer")
        self.assertEqual(result["format"], "pioneer")

    def test_unknown_format_marks_illegal(self):
        cards = [make_card(legalities={})]
        result = format_legality(cards, "nonexistent_format")
        self.assertFalse(result["legal"])


class TestPriceSummary(unittest.TestCase):

    def test_basic_total(self):
        cards = [make_card(qty=4, prices={"usd": "1.00", "eur": "0.90"})]
        result = price_summary(cards)
        self.assertAlmostEqual(result["usd"], 4.0)
        self.assertAlmostEqual(result["eur"], 3.6)

    def test_missing_prices_counted(self):
        cards = [
            make_card(prices={"usd": "1.00", "eur": "0.90"}),
            make_card(prices={"usd": None, "eur": None}),
        ]
        result = price_summary(cards)
        self.assertEqual(result["missing"], 1)

    def test_empty_deck(self):
        result = price_summary([])
        self.assertEqual(result["usd"], 0.0)
        self.assertEqual(result["eur"], 0.0)
        self.assertEqual(result["missing"], 0)

    def test_result_is_rounded(self):
        cards = [make_card(qty=1, prices={"usd": "0.333", "eur": "0.333"})]
        result = price_summary(cards)
        self.assertEqual(result["usd"], round(result["usd"], 2))
        self.assertEqual(result["eur"], round(result["eur"], 2))

    def test_mixed_missing_and_present(self):
        cards = [
            make_card(qty=2, prices={"usd": "5.00", "eur": None}),
            make_card(qty=1, prices={"usd": None, "eur": "3.00"}),
        ]
        result = price_summary(cards)
        self.assertAlmostEqual(result["usd"], 10.0)
        self.assertAlmostEqual(result["eur"], 3.0)
        self.assertEqual(result["missing"], 0)


class TestAnalyze(unittest.TestCase):

    def setUp(self):
        self.cards = [
            make_card(name="Lightning Bolt", qty=4, cmc=1.0,
                      colors=["R"], type_line="Instant",
                      legalities={"modern": "legal"},
                      prices={"usd": "0.50", "eur": "0.40"}),
            make_land(name="Forest", qty=10),
        ]

    def test_returns_all_keys(self):
        result = analyze(self.cards)
        for key in ["total_cards", "mana_curve", "average_cmc",
                    "colors", "types", "prices", "legality"]:
            self.assertIn(key, result)

    def test_legality_none_when_no_format(self):
        result = analyze(self.cards)
        self.assertIsNone(result["legality"])

    def test_legality_present_when_format_given(self):
        result = analyze(self.cards, fmt="modern")
        self.assertIsNotNone(result["legality"])
        self.assertEqual(result["legality"]["format"], "modern")

    def test_total_cards_correct(self):
        result = analyze(self.cards)
        self.assertEqual(result["total_cards"], 14)  # 4 + 10


if __name__ == "__main__":
    unittest.main(verbosity=2)
