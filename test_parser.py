import os
import tempfile
import unittest

from parser import parse_line, parse_decklist, load_file, DecklistParseError


class TestParseLine(unittest.TestCase):
    def test_number_space_name(self):
        result = parse_line("4 Lightning Bolt")
        self.assertEqual(result, {"name": "Lightning Bolt", "qty": 4})

    def test_number_lowercase_x_name(self):
        result = parse_line("4x Lightning Bolt")
        self.assertEqual(result, {"name": "Lightning Bolt", "qty": 4})

    def test_number_uppercase_x_name(self):
        result = parse_line("4X Lightning Bolt")
        self.assertEqual(result, {"name": "Lightning Bolt", "qty": 4})

    def test_name_lowercase_x_number(self):
        result = parse_line("Lightning Bolt x4")
        self.assertEqual(result, {"name": "Lightning Bolt", "qty": 4})

    def test_name_uppercase_x_number(self):
        result = parse_line("Lightning Bolt X4")
        self.assertEqual(result, {"name": "Lightning Bolt", "qty": 4})

    def test_name_only_multiword(self):
        result = parse_line("Llanowar Elves")
        self.assertEqual(result, {"name": "Llanowar Elves", "qty": 1})

    def test_qty_one(self):
        result = parse_line("1 Black Lotus")
        self.assertEqual(result, {"name": "Black Lotus", "qty": 1})

    def test_large_quantity(self):
        result = parse_line("99 Relentless Rats")
        self.assertEqual(result, {"name": "Relentless Rats", "qty": 99})

    def test_multiword_card_name(self):
        result = parse_line("2 Steel Leaf Champion")
        self.assertEqual(result, {"name": "Steel Leaf Champion", "qty": 2})

    def test_name_with_apostrophe(self):
        result = parse_line("2 Tormod's Crypt")
        self.assertEqual(result, {"name": "Tormod's Crypt", "qty": 2})

    def test_name_with_comma(self):
        result = parse_line("1 Yargle, Glutton of Urborg")
        self.assertEqual(result, {"name": "Yargle, Glutton of Urborg", "qty": 1})

    def test_blank_line(self):
        self.assertIsNone(parse_line(""))

    def test_comment_line(self):
        self.assertIsNone(parse_line("// this is a comment"))

    def test_comment_line_no_space(self):
        self.assertIsNone(parse_line("//comment"))

    def test_single_word_section_header(self):
        for header in ["Sideboard", "Creatures", "Lands", "Commander", "Spells"]:
            with self.subTest(header=header):
                self.assertIsNone(parse_line(header))

    def test_returns_dict(self):
        result = parse_line("4 Lightning Bolt")
        self.assertIsInstance(result, dict)

    def test_qty_is_int(self):
        result = parse_line("4 Lightning Bolt")
        self.assertIsInstance(result["qty"], int)

    def test_name_is_string(self):
        result = parse_line("4 Lightning Bolt")
        self.assertIsInstance(result["name"], str)

    def test_name_is_stripped(self):
        result = parse_line("4  Lightning Bolt")
        self.assertEqual(result["name"], "Lightning Bolt")


class TestLoadFile(unittest.TestCase):

    def _write_temp(self, contents: str) -> str:
        f = tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        )
        f.write(contents)
        f.close()
        return f.name

    def tearDown(self):
        for attr in ("temp_path",):
            path = getattr(self, attr, None)
            if path and os.path.exists(path):
                os.unlink(path)

    def test_reads_lines(self):
        self.temp_path = self._write_temp("4 Lightning Bolt\n2 Forest\n")
        lines = load_file(self.temp_path)
        self.assertEqual(lines, ["4 Lightning Bolt", "2 Forest"])

    def test_strips_whitespace(self):
        self.temp_path = self._write_temp("  4 Lightning Bolt  \n")
        lines = load_file(self.temp_path)
        self.assertEqual(lines[0], "4 Lightning Bolt")

    def test_file_not_found(self):
        from parser import DecklistParseError
        with self.assertRaises(DecklistParseError):
            load_file("nonexistent_file_xyz.txt")

    def test_returns_list(self):
        self.temp_path = self._write_temp("4 Lightning Bolt\n")
        result = load_file(self.temp_path)
        self.assertIsInstance(result, list)


class TestParseDecklist(unittest.TestCase):
    def _write_temp(self, contents: str) -> str:
        f = tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        )
        f.write(contents)
        f.close()
        return f.name

    def tearDown(self):
        if hasattr(self, "temp_path") and os.path.exists(self.temp_path):
            os.unlink(self.temp_path)

    def test_basic_decklist(self):
        self.temp_path = self._write_temp(
            "4 Lightning Bolt\n3x Llanowar Elves\n"
        )
        result = parse_decklist(self.temp_path)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0], {"name": "Lightning Bolt", "qty": 4})
        self.assertEqual(result[1], {"name": "Llanowar Elves", "qty": 3})

    def test_skips_comments_and_blanks(self):
        self.temp_path = self._write_temp(
            "// comment\n\n4 Lightning Bolt\n"
        )
        result = parse_decklist(self.temp_path)
        self.assertEqual(len(result), 1)

    def test_skips_section_headers(self):
        self.temp_path = self._write_temp(
            "Creatures\n4 Llanowar Elves\nLands\n10 Forest\n"
        )
        result = parse_decklist(self.temp_path)
        self.assertEqual(len(result), 2)

    def test_mixed_formats(self):
        self.temp_path = self._write_temp(
            "4 Lightning Bolt\n3x Elvish Mystic\n2X Forest\nGoblin Guide x1\n"
        )
        result = parse_decklist(self.temp_path)
        self.assertEqual(len(result), 4)
        self.assertEqual(result[3], {"name": "Goblin Guide", "qty": 1})

    def test_empty_file(self):
        self.temp_path = self._write_temp("")
        result = parse_decklist(self.temp_path)
        self.assertEqual(result, [])

    def test_file_not_found_raises(self):
        with self.assertRaises(DecklistParseError):
            parse_decklist("nonexistent_file_xyz.txt")

    def test_returns_list_of_dicts(self):
        self.temp_path = self._write_temp("4 Lightning Bolt\n")
        result = parse_decklist(self.temp_path)
        self.assertIsInstance(result, list)
        self.assertIsInstance(result[0], dict)
        self.assertIn("name", result[0])
        self.assertIn("qty", result[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
