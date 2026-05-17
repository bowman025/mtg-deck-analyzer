import unittest
from unittest.mock import patch, MagicMock

import scryfall as scryfall_module
from scryfall import _fetch_batch, _suggest_card_name, fetch_cards


def make_scryfall_card(name="Lightning Bolt", cmc=1.0, colors=None):
    return {
        "name": name,
        "cmc": cmc,
        "colors": colors or ["R"],
        "type_line": "Instant",
        "legalities": {"modern": "legal"},
        "prices": {"usd": "0.50", "eur": "0.40"},
    }


def make_api_response(found=None, not_found=None):
    found = found or []
    not_found = not_found or []
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "data": found,
        "not_found": [{"name": n} for n in not_found],
    }
    return mock_response


class TestFetchBatch(unittest.TestCase):

    @patch("scryfall.requests.post")
    def test_returns_found_cards(self, mock_post):
        card = make_scryfall_card("Lightning Bolt")
        mock_post.return_value = make_api_response(found=[card])

        found, not_found = _fetch_batch(["Lightning Bolt"])

        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["name"], "Lightning Bolt")
        self.assertEqual(not_found, [])

    @patch("scryfall.requests.post")
    def test_returns_not_found_names(self, mock_post):
        mock_post.return_value = make_api_response(not_found=["Fake Card"])

        found, not_found = _fetch_batch(["Fake Card"])

        self.assertEqual(found, [])
        self.assertEqual(not_found, ["Fake Card"])

    @patch("scryfall.requests.post")
    def test_mixed_found_and_not_found(self, mock_post):
        card = make_scryfall_card("Lightning Bolt")
        mock_post.return_value = make_api_response(
            found=[card], not_found=["Fake Card"]
        )

        found, not_found = _fetch_batch(["Lightning Bolt", "Fake Card"])

        self.assertEqual(len(found), 1)
        self.assertEqual(len(not_found), 1)

    @patch("scryfall.requests.post")
    def test_calls_correct_url(self, mock_post):
        mock_post.return_value = make_api_response()
        _fetch_batch(["Lightning Bolt"])

        mock_post.assert_called_once()
        call_args = mock_post.call_args
        self.assertIn("api.scryfall.com/cards/collection", call_args[0][0])

    @patch("scryfall.requests.post")
    def test_sends_correct_identifiers(self, mock_post):
        mock_post.return_value = make_api_response()
        _fetch_batch(["Lightning Bolt", "Forest"])

        payload = mock_post.call_args[1]["json"]
        self.assertEqual(
            payload["identifiers"],
            [{"name": "Lightning Bolt"}, {"name": "Forest"}]
        )

    @patch("scryfall.requests.post")
    def test_raises_on_http_error(self, mock_post):
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = Exception("404 Not Found")
        mock_post.return_value = mock_response

        with self.assertRaises(Exception):
            _fetch_batch(["Lightning Bolt"])


class TestSuggestCardName(unittest.TestCase):

    @patch("scryfall.requests.get")
    def test_returns_top_suggestion(self, mock_get):
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "data": ["Lightning Bolt", "Lightning Strike"]
        }
        mock_get.return_value = mock_response

        result = _suggest_card_name("Lightnin Bolt")
        self.assertEqual(result, "Lightning Bolt")

    @patch("scryfall.requests.get")
    def test_returns_none_when_no_suggestions(self, mock_get):
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {"data": []}
        mock_get.return_value = mock_response

        result = _suggest_card_name("xyzzy not a card")
        self.assertIsNone(result)

    @patch("scryfall.requests.get")
    def test_returns_none_on_request_error(self, mock_get):
        mock_get.side_effect = Exception("Network error")
        result = _suggest_card_name("Lightning Bolt")
        self.assertIsNone(result)

    @patch("scryfall.requests.get")
    def test_passes_query_param(self, mock_get):
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {"data": ["Lightning Bolt"]}
        mock_get.return_value = mock_response

        _suggest_card_name("Lightnin")
        call_kwargs = mock_get.call_args[1]
        self.assertEqual(call_kwargs["params"]["q"], "Lightnin")


class TestFetchCards(unittest.TestCase):

    def _make_deck(self, names_and_qtys):
        return [{"name": name, "qty": qty} for name, qty in names_and_qtys]

    @patch("scryfall.save_cache")
    @patch("scryfall.store_cards")
    @patch("scryfall.get_cached")
    @patch("scryfall.load_cache")
    @patch("scryfall._fetch_batch")
    def test_fetches_uncached_cards(
        self, mock_fetch, mock_load, mock_get_cached, mock_store, mock_save
    ):
        card = make_scryfall_card("Lightning Bolt")
        mock_load.return_value = {}
        mock_get_cached.return_value = None
        mock_fetch.return_value = ([card], [])

        deck = self._make_deck([("Lightning Bolt", 4)])
        result = fetch_cards(deck)

        mock_fetch.assert_called_once()
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "Lightning Bolt")
        self.assertEqual(result[0]["qty"], 4)

    @patch("scryfall.save_cache")
    @patch("scryfall.store_cards")
    @patch("scryfall.get_cached")
    @patch("scryfall.load_cache")
    @patch("scryfall._fetch_batch")
    def test_uses_cache_when_available(
        self, mock_fetch, mock_load, mock_get_cached, mock_store, mock_save
    ):
        card = make_scryfall_card("Lightning Bolt")
        mock_load.return_value = {"lightning bolt": card}
        mock_get_cached.return_value = card

        deck = self._make_deck([("Lightning Bolt", 4)])
        fetch_cards(deck)

        mock_fetch.assert_not_called()

    @patch("scryfall.save_cache")
    @patch("scryfall.store_cards")
    @patch("scryfall.get_cached")
    @patch("scryfall.load_cache")
    @patch("scryfall._fetch_batch")
    def test_attaches_qty_to_fetched_cards(
        self, mock_fetch, mock_load, mock_get_cached, mock_store, mock_save
    ):
        card = make_scryfall_card("Lightning Bolt")
        mock_load.return_value = {}
        mock_get_cached.return_value = None
        mock_fetch.return_value = ([card], [])

        deck = self._make_deck([("Lightning Bolt", 4)])
        result = fetch_cards(deck)

        self.assertEqual(result[0]["qty"], 4)

    @patch("scryfall.save_cache")
    @patch("scryfall.store_cards")
    @patch("scryfall.get_cached")
    @patch("scryfall.load_cache")
    @patch("scryfall._fetch_batch")
    def test_attaches_qty_to_cached_cards(
        self, mock_fetch, mock_load, mock_get_cached, mock_store, mock_save
    ):
        card = make_scryfall_card("Lightning Bolt")
        mock_load.return_value = {"lightning bolt": card}
        mock_get_cached.return_value = card

        deck = self._make_deck([("Lightning Bolt", 3)])
        result = fetch_cards(deck)

        self.assertEqual(result[0]["qty"], 3)

    @patch("scryfall._suggest_card_name")
    @patch("scryfall.save_cache")
    @patch("scryfall.store_cards")
    @patch("scryfall.get_cached")
    @patch("scryfall.load_cache")
    @patch("scryfall._fetch_batch")
    def test_warns_on_not_found(
        self, mock_fetch, mock_load, mock_get_cached,
        mock_store, mock_save, mock_suggest
    ):
        mock_load.return_value = {}
        mock_get_cached.return_value = None
        mock_fetch.return_value = ([], ["Fake Card"])
        mock_suggest.return_value = None

        deck = self._make_deck([("Fake Card", 1)])

        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            fetch_cards(deck)

        output = buf.getvalue()
        self.assertIn("Fake Card", output)
        self.assertIn("not found", output.lower())

    @patch("scryfall.save_cache")
    @patch("scryfall.store_cards")
    @patch("scryfall.get_cached")
    @patch("scryfall.load_cache")
    @patch("scryfall._fetch_batch")
    def test_saves_cache_after_fetch(
        self, mock_fetch, mock_load, mock_get_cached, mock_store, mock_save
    ):
        card = make_scryfall_card("Lightning Bolt")
        mock_load.return_value = {}
        mock_get_cached.return_value = None
        mock_fetch.return_value = ([card], [])

        deck = self._make_deck([("Lightning Bolt", 4)])
        fetch_cards(deck)

        mock_save.assert_called_once()

    @patch("scryfall.save_cache")
    @patch("scryfall.store_cards")
    @patch("scryfall.get_cached")
    @patch("scryfall.load_cache")
    @patch("scryfall._fetch_batch")
    def test_does_not_call_api_when_all_cached(
        self, mock_fetch, mock_load, mock_get_cached, mock_store, mock_save
    ):
        card = make_scryfall_card("Lightning Bolt")
        mock_load.return_value = {"lightning bolt": card}
        mock_get_cached.return_value = card

        deck = self._make_deck([("Lightning Bolt", 4)])
        fetch_cards(deck)

        mock_fetch.assert_not_called()
        mock_save.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
