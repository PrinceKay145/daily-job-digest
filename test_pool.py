"""No live HTTP. Each public API should keep one client for its own batch."""
import unittest
from unittest.mock import Mock, patch

with patch("builtins.open", side_effect=FileNotFoundError):
    import scrape_jobs as digest


class TransportTest(unittest.TestCase):
    @patch("requests.get", side_effect=AssertionError("unpooled request"))
    def test_repeated_json_queries(self, get):
        for adapter, count, payload in (
            (digest.src_remotive, 9, {"jobs":[]}),
            (digest.src_remoteok, 10, [{}]),
            (digest.src_himalayas, 4, {"jobs":[{"title":"ML Engineer"}]}),
            (digest.src_greenhouse, len(digest.GREENHOUSE), {"jobs":[]}),
            (digest.src_ashby, len(digest.ASHBY), {"jobs":[]}),
        ):
            with self.subTest(source=adapter.__name__), patch("requests.Session") as factory:
                client = factory.return_value.__enter__.return_value
                client.cookies = {}
                captured = []

                def respond(url, **kwargs):
                    captured.append((url, dict(client.cookies), kwargs["timeout"]))
                    client.cookies["synthetic"] = "from-first-response"
                    result = Mock()
                    result.json.return_value = payload
                    return result

                client.get.side_effect = respond
                rows = adapter()
                factory.assert_called_once_with()
                factory.return_value.__exit__.assert_called_once()
                self.assertEqual(len(captured), count)
                self.assertTrue(all(not cookies and timeout == digest.TIMEOUT
                                    for _, cookies, timeout in captured))
                if adapter is digest.src_himalayas:
                    self.assertEqual(len(rows), 4)
