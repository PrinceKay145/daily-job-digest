"""Offline regression tests for the digest collection loop."""
import contextlib
import gc
import io
import unittest
import weakref
from unittest.mock import patch

with patch("builtins.open", side_effect=FileNotFoundError):
    import scrape_jobs as digest


class CollectionTest(unittest.TestCase):
    def test_age_gate_only_skips_ineligible_support_matches(self):
        with patch.object(digest, "match_term", wraps=digest.match_term) as match:
            for age in (None, digest.SUPPORT_FRESH_DAYS + 1):
                role = {"title": "Technical Support Engineer", "age_days": age}
                self.assertEqual(digest.classify(role), (None, None))
                self.assertEqual(digest.classify(dict(role, title="ML Engineer"))[0], "ml")
            self.assertEqual(match.call_count, 4)
        role["age_days"] = digest.SUPPORT_FRESH_DAYS
        self.assertEqual(digest.classify(role)[0], "support")

    def test_previous_batch_released_and_last_matching_url_wins(self):
        class Batch(list):
            pass

        batch = Batch([digest.job("one", "ML Engineer", "Example", "https://example.org/1")])
        ref = weakref.ref(batch)
        batches = [batch]
        del batch
        released = []

        def next_source():
            gc.collect()
            released.append(ref() is None)
            return [digest.job("two", "Data Scientist", "Example", "https://example.org/1")]

        with patch.object(digest, "SOURCES", [("one", batches.pop), ("two", next_source)]), \
                contextlib.redirect_stdout(io.StringIO()) as logs:
            jobs = digest.collect()
        self.assertEqual(released, [True])
        self.assertEqual([job["source"] for job in jobs], ["two"])
        self.assertIn("[one] pulled 1, matched 1", logs.getvalue())
