"""Gedeelde hulpmiddelen voor de tests. Geen enkele test gebruikt het netwerk."""
import json
import os
import unittest
from datetime import datetime, timedelta
from unittest import mock

from crawler import config, parsing, sources, web


NU = datetime.now(config.AMS).replace(hour=9, minute=0, second=0, microsecond=0)


CATS = {"muziek", "theater", "film", "expo", "tour", "markt", "festival", "uitgaan", "overig"}


BRONNEN = [{"id": "iamsterdam", "name": "I amsterdam", "url": "", "aggregator": True},
           {"id": "visitamstelveen", "name": "Visit Amstelveen", "url": "", "aggregator": True},
           {"id": "paradiso", "name": "Paradiso", "url": "", "lat": 52.36225, "lon": 4.88385}]


def dag(n, uur="20:00"):
    return (NU + timedelta(days=n)).strftime("%Y-%m-%d") + "T" + uur


def ev(title, start=None, **kw):
    e = {"title": title, "start": parsing.wall(start or dag(5)), "end": None, "url": "https://x/" + title, "kind": None,
         "place": "Paradiso", "lat": 52.36225, "lon": 4.88385, "src": "iamsterdam", "img": "https://x/a.jpg", "desc": "Tekst"}
    e.update(kw)
    if e["end"] and len(e["end"]) == 16:
        e["end"] = parsing.wall(e["end"])
    return e


VENUES = {s["id"]: s for s in json.load(open(os.path.join(config.DATA, "sources.json"), encoding="utf-8"))}


VELDEN = {"title", "start", "end", "url", "kind", "img", "desc", "price", "soldOut", "allDay", "city", "cat"}


class Basis(unittest.TestCase):
    """Vaste klok (29 december 2026, 12:00) en pagina's uit een dict in plaats van het web."""
    moment = datetime(2026, 12, 29, 12, 0, tzinfo=config.AMS)

    def draai(self, bron, paginas, moment=None):
        def nep(url):
            if url not in paginas:
                raise AssertionError(f"onverwacht verzoek {url}")
            return paginas[url]
        with mock.patch.object(parsing, "nu", lambda: moment or self.moment), mock.patch.object(web, "haal", nep):
            return sources.SOURCES[VENUES[bron]["parser"]](VENUES[bron])

    def leeg_is_fout(self, bron, url=None):
        with self.assertRaises(RuntimeError):
            self.draai(bron, {url or VENUES[bron]["url"]: "<html><body>Onderhoud</body></html>"})
