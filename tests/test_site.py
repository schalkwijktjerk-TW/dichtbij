"""Tests: de sitebestanden (kleine agenda en details apart)."""
import unittest

from crawler import site


class Site(unittest.TestCase):
    def test_splitsen(self):
        d = {"generated": "2026-12-30T05:00+01:00", "status": {"x": 1}, "sources": [],
             "events": [{"title": "A", "desc": "Tekst", "web": "https://a", "tickets": "", "img": "https://i"},
                        {"title": "B", "tickets": "https://t"}, {"title": "C"}]}
        agenda, details = site.splits(d)
        self.assertTrue(agenda["split"])
        self.assertEqual(agenda["events"], [{"title": "A", "img": "https://i", "d": 1}, {"title": "B"}, {"title": "C"}])
        self.assertEqual(details["d"], [["Tekst", "https://a"], ["", "", "https://t"], []])
        self.assertEqual(details["generated"], d["generated"])
        self.assertEqual(details["fields"], ["desc", "web", "tickets"])
        self.assertEqual(len(d["events"][0]), 5)  # het origineel blijft heel


if __name__ == "__main__":
    unittest.main()
