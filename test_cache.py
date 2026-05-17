import json
import os
import tempfile
import unittest
from unittest.mock import patch

import cache as cache_module
from cache import load_cache, save_cache, get_cached, store_cards, clear_cache


class TestLoadCache(unittest.TestCase):

    def test_returns_empty_dict_when_no_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            fake_path = os.path.join(tmpdir, "cards.json")
            with patch.object(cache_module, "CACHE_FILE", fake_path):
                result = load_cache()
                self.assertEqual(result, {})

    def test_loads_existing_cache(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            fake_path = os.path.join(tmpdir, "cards.json")
            data = {"lightning bolt": {"name": "Lightning Bolt", "cmc": 1.0}}
            with open(fake_path, "w") as f:
                json.dump(data, f)
            with patch.object(cache_module, "CACHE_FILE", fake_path):
                result = load_cache()
                self.assertEqual(result, data)

    def test_returns_empty_dict_on_corrupt_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            fake_path = os.path.join(tmpdir, "cards.json")
            with open(fake_path, "w") as f:
                f.write("this is not valid json {{{")
            with patch.object(cache_module, "CACHE_FILE", fake_path):
                result = load_cache()
                self.assertEqual(result, {})

    def test_returns_dict(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            fake_path = os.path.join(tmpdir, "cards.json")
            with patch.object(cache_module, "CACHE_FILE", fake_path):
                result = load_cache()
                self.assertIsInstance(result, dict)


class TestSaveCache(unittest.TestCase):

    def test_writes_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            fake_path = os.path.join(tmpdir, "cards.json")
            with patch.object(cache_module, "CACHE_FILE", fake_path), \
                 patch.object(cache_module, "CACHE_DIR", tmpdir):
                save_cache({"lightning bolt": {"name": "Lightning Bolt"}})
                self.assertTrue(os.path.exists(fake_path))

    def test_written_content_is_valid_json(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            fake_path = os.path.join(tmpdir, "cards.json")
            data = {"llanowar elves": {"name": "Llanowar Elves", "cmc": 1.0}}
            with patch.object(cache_module, "CACHE_FILE", fake_path), \
                 patch.object(cache_module, "CACHE_DIR", tmpdir):
                save_cache(data)
                with open(fake_path) as f:
                    loaded = json.load(f)
                self.assertEqual(loaded, data)

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            fake_path = os.path.join(tmpdir, "cards.json")
            data = {"forest": {"name": "Forest", "cmc": 0.0}}
            with patch.object(cache_module, "CACHE_FILE", fake_path), \
                 patch.object(cache_module, "CACHE_DIR", tmpdir):
                save_cache(data)
                result = load_cache()
                self.assertEqual(result, data)


class TestGetCached(unittest.TestCase):

    def setUp(self):
        self.cache = {
            "lightning bolt": {"name": "Lightning Bolt", "cmc": 1.0},
            "llanowar elves": {"name": "Llanowar Elves", "cmc": 1.0},
        }

    def test_returns_card_when_found(self):
        result = get_cached("Lightning Bolt", self.cache)
        self.assertIsNotNone(result)
        self.assertEqual(result["name"], "Lightning Bolt")

    def test_returns_none_when_not_found(self):
        result = get_cached("Black Lotus", self.cache)
        self.assertIsNone(result)

    def test_case_insensitive_lookup(self):
        self.assertIsNotNone(get_cached("lightning bolt", self.cache))
        self.assertIsNotNone(get_cached("Lightning Bolt", self.cache))
        self.assertIsNotNone(get_cached("LIGHTNING BOLT", self.cache))

    def test_empty_cache_returns_none(self):
        result = get_cached("Lightning Bolt", {})
        self.assertIsNone(result)


class TestStoreCards(unittest.TestCase):

    def test_adds_cards_to_cache(self):
        cache = {}
        cards = [{"name": "Lightning Bolt", "cmc": 1.0}]
        store_cards(cards, cache)
        self.assertIn("lightning bolt", cache)

    def test_uses_lowercase_key(self):
        cache = {}
        store_cards([{"name": "Forest", "cmc": 0.0}], cache)
        self.assertIn("forest", cache)
        self.assertNotIn("Forest", cache)

    def test_stores_full_card_object(self):
        cache = {}
        card = {"name": "Lightning Bolt", "cmc": 1.0, "colors": ["R"]}
        store_cards([card], cache)
        self.assertEqual(cache["lightning bolt"], card)

    def test_multiple_cards(self):
        cache = {}
        cards = [
            {"name": "Lightning Bolt", "cmc": 1.0},
            {"name": "Llanowar Elves", "cmc": 1.0},
            {"name": "Forest", "cmc": 0.0},
        ]
        store_cards(cards, cache)
        self.assertEqual(len(cache), 3)

    def test_does_not_write_to_disk(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            fake_path = os.path.join(tmpdir, "cards.json")
            with patch.object(cache_module, "CACHE_FILE", fake_path):
                cache = {}
                store_cards([{"name": "Lightning Bolt", "cmc": 1.0}], cache)
                self.assertFalse(os.path.exists(fake_path))

    def test_overwrites_existing_entry(self):
        cache = {"lightning bolt": {"name": "Lightning Bolt", "cmc": 1.0}}
        updated = {"name": "Lightning Bolt", "cmc": 1.0, "colors": ["R"]}
        store_cards([updated], cache)
        self.assertEqual(cache["lightning bolt"]["colors"], ["R"])


class TestClearCache(unittest.TestCase):

    def test_deletes_cache_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            fake_path = os.path.join(tmpdir, "cards.json")
            with open(fake_path, "w") as f:
                json.dump({}, f)
            with patch.object(cache_module, "CACHE_FILE", fake_path):
                clear_cache()
                self.assertFalse(os.path.exists(fake_path))

    def test_no_error_when_no_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            fake_path = os.path.join(tmpdir, "nonexistent.json")
            with patch.object(cache_module, "CACHE_FILE", fake_path):
                try:
                    clear_cache()
                except Exception as e:
                    self.fail(f"clear_cache raised unexpectedly: {e}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
