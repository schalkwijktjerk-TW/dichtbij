"""Tests: de bronlijst en het ophalen."""
import unittest
from unittest import mock

from crawler import sources, web
from tests.helpers import VENUES


class Bronnen(unittest.TestCase):
    def test_bronregels(self):
        for s in VENUES.values():
            self.assertIn(s["parser"], sources.SOURCES)
            if s.get("aggregator"):  # een agenda voor de hele stad heeft geen eigen plek
                continue
            self.assertTrue(50.7 < s["lat"] < 53.6 and 3.3 < s["lon"] < 7.3, s["id"])  # Nederland

    def test_crawl_delay_wordt_gevolgd(self):
        rp = web.urllib.robotparser.RobotFileParser()
        rp.parse(["User-agent: *", "Crawl-delay: 5"])
        with mock.patch.dict(web._robots, {"https://voorbeeld.nl": rp}), mock.patch.dict(web._last, {"voorbeeld.nl": web.time.time()}), \
                mock.patch.object(web, "fetch", lambda url: "ok"), mock.patch.object(web.time, "sleep") as slaap:
            web.haal("https://voorbeeld.nl/a")
        self.assertGreater(slaap.call_args[0][0], 4)
