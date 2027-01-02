"""Tests: zalen die we rechtstreeks uitlezen. Pagina's zijn ingekorte kopieën van de echte opmaak."""
import json
import unittest

from crawler.sources import zalen


def ld(*events):
    return "".join(f'<script type="application/ld+json">{json.dumps(e)}</script>' for e in events)


class Zalen(unittest.TestCase):
    def test_ita_alle_speeldata_en_geen_tournee(self):
        plek = {"@type": "Place", "name": "Stadsschouwburg Amsterdam", "address": {"addressLocality": "Amsterdam"}}
        elders = {"@type": "Place", "name": "Schouwburg", "address": {"addressLocality": "Utrecht"}}
        page = ld({"@type": "Event", "name": "Prophet Song", "startDate": "2027-04-04T15:30:00", "location": plek,
                   "offers": [{"price": 7.5}]},
                  {"@type": "Event", "name": "Prophet Song", "startDate": "2027-04-03T20:00:00", "location": plek},
                  {"@type": "Event", "name": "Prophet Song", "startDate": "2027-04-10T20:00:00", "location": elders})
        es = zalen.ld_alle(page, "https://ita.nl/nl/voorstellingen/prophet-song", stad="Amsterdam")
        self.assertEqual([e["start"] for e in es], ["2027-04-04T15:30+02:00", "2027-04-03T20:00+02:00"])
        self.assertEqual(es[0]["price"], 7.5)

    def test_utc_wordt_amsterdamse_tijd(self):
        page = ld({"@type": "Event", "name": "Het Meisje", "startDate": "2026-12-30T10:10:00.000000Z"})
        self.assertEqual(zalen.ld_alle(page, "u")[0]["start"], "2026-12-30T11:10+01:00")

    def test_delamar(self):
        blok = ('<div class="production__date js-production-date d-none d-lg-flex" data-date="2027-02-27"><div>'
                '<strong>Za 27 feb</strong> {t}<br />v.a. &#x20AC; 35,00</div>'
                '<a href="https://tickets.delamar.nl/nl/buyingflow/tickets/57434/{n}/" class="button">Koop tickets</a>')
        page = ('<meta property="og:title" content="Titanique" /><meta property="og:image" content="https://delamar.nl/a.jpg" />'
                + blok.format(t="15:00", n=1) + blok.format(t="20:00", n=2) + blok.format(t="20:00", n=2))
        es = zalen.lees_delamar(page, "https://delamar.nl/voorstellingen/titanique/")
        self.assertEqual([(e["title"], e["start"], e["price"]) for e in es],
                         [("Titanique", "2027-02-27T15:00+01:00", 35.0), ("Titanique", "2027-02-27T20:00+01:00", 35.0)])
        self.assertTrue(es[1]["tickets"].endswith("/2/"))

    def test_kloktijd_en_soort(self):
        page = ld({"@type": "MusicEvent", "name": "Music Saves &amp;#038; Ukraine", "startDate": "2027-01-19T20:00:00+00:00"},
                  {"@type": "TheaterEvent", "name": "Buurman", "startDate": "2027-01-02T15:30:00+01:00"})
        es = zalen.ld_alle(page, "u", klok=True)
        self.assertEqual(es[0]["start"], "2027-01-19T20:00+01:00")  # kloktijd, niet 21:00
        self.assertEqual(es[0]["title"], "Music Saves & Ukraine")
        self.assertEqual([e["kind"] for e in es], ["Concert", "Voorstelling"])

    def test_ldlijst_zet_plek_en_stad(self):
        from unittest import mock
        detail = ld({"@type": "MusicEvent", "name": "WENDE", "startDate": "2027-03-05T20:00", "location": {"name": "Grolsch Zaal"}})
        paginas = {"https://p/agenda": '<a href="/event/wende/">x</a><a href="/over/">y</a>', "https://p/event/wende/": detail}
        v = {"id": "p", "name": "Paard", "city": "Den Haag", "url": "https://p/agenda", "match": "/event/[^/]+/$", "kind": "Concert"}
        with mock.patch.object(zalen.web, "fetch", lambda u: paginas[u]), mock.patch.dict(zalen.per_pagina.__globals__["cache"], {}, clear=True):
            es = zalen.s_ldlijst(v)
        self.assertEqual([(e["title"], e["place"], e["city"], e["start"]) for e in es], [("WENDE", "Paard", "Den Haag", "2027-03-05T20:00+01:00")])


if __name__ == "__main__":
    unittest.main()
