"""Tests: filmtheaters."""
import html
import json
from datetime import datetime

from crawler import config
from crawler.sources import cinemas
from tests.helpers import VENUES, VELDEN, Basis


class Film(Basis):
    def show(self, titel, start, **kw):
        return {"title": titel, "start": datetime.fromisoformat(start), "url": "https://x/" + titel, **kw}

    def test_een_item_per_film_per_dag(self):
        out = cinemas.per_dag([self.show("Naza", "2026-12-30T21:00+01:00"), self.show("Naza", "2026-12-30T15:00+01:00"),
                         self.show("Naza", "2026-12-31T15:00+01:00")], self.moment)
        self.assertEqual([e["start"] for e in out], ["2026-12-30T15:00+01:00", "2026-12-31T15:00+01:00"])
        self.assertTrue(VELDEN <= set(out[0]))

    def test_vandaag_de_eerste_nog_komende(self):
        out = cinemas.per_dag([self.show("Naza", "2026-12-29T10:00+01:00"), self.show("Naza", "2026-12-29T19:00+01:00")], self.moment)
        self.assertEqual([e["start"][11:16] for e in out], ["19:00"])

    def test_uitverkocht_alleen_als_alles_vol_is(self):
        a, b = self.show("Naza", "2026-12-30T15:00+01:00", vol=True), self.show("Naza", "2026-12-30T21:00+01:00")
        self.assertEqual([(e["start"][11:16], e["soldOut"]) for e in cinemas.per_dag([a, b], self.moment)], [("21:00", False)])
        self.assertEqual([(e["start"][11:16], e["soldOut"]) for e in cinemas.per_dag([a], self.moment)], [("15:00", True)])

    def test_niet_verder_dan_twee_weken(self):
        self.assertEqual(cinemas.per_dag([self.show("Naza", "2027-01-20T15:00+01:00")], self.moment), [])

    def test_kriterion(self):
        ld = {"@type": "ScreeningEvent", "name": "Mouse  - Filmvoorstelling", "startDate": "2026-12-29T21:40:00+01:00",
              "endDate": "2026-12-29T23:40:00+01:00", "offers": {"url": "https://tickets/1", "availability": "https://schema.org/InStock"}}
        weg = dict(ld, name="Weg - Filmvoorstelling", eventStatus="https://schema.org/EventCancelled")
        page = f'<script type="application/ld+json">{json.dumps([ld, weg])}</script>'
        out = self.draai("kriterion", {VENUES["kriterion"]["url"]: page})
        self.assertEqual([(e["title"], e["start"], e["url"]) for e in out], [("Mouse", "2026-12-29T21:40+01:00", "https://tickets/1")])
        self.leeg_is_fout("kriterion")

    LAB = ('<table><tr class="day0"><td colspan="4"><h4 class="agenda-day" data-day="0">Wo 30 Dec 2026 </h4></td></tr>'
           '<tr class="day0"><td>10:00</td><td><a href="https://www.lab111.nl/movie/lotr/">The Lord &amp; Co</a></td><td>SOLD OUT</td></tr>'
           '<tr class="day0"><td><a href="https://tickets/2">21:15</a></td><td><a href="https://www.lab111.nl/movie/b/">B</a></td></tr>'
           '<tr class="day1"><td colspan="4"><h4 class="agenda-day" data-day="1">Do 31 Dec 2026</h4></td></tr>'
           '<tr class="day1"><td><a href="https://tickets/3">12:00</a></td><td><a href="https://www.lab111.nl/movie/b/">B</a></td></tr></table>')

    def test_lab111(self):
        url = VENUES["lab111"]["url"]
        out = self.draai("lab111", {url: self.LAB})
        self.assertEqual([(e["title"], e["start"][:16], e["soldOut"]) for e in out],
                         [("The Lord & Co", "2026-12-30T10:00", True), ("B", "2026-12-30T21:15", False), ("B", "2026-12-31T12:00", False)])
        self.leeg_is_fout("lab111")
        with self.assertRaises(RuntimeError):  # tijden onleesbaar geworden
            self.draai("lab111", {url: self.LAB.replace("21:15", "avond").replace("12:00", "middag")})

    def test_uitkijk(self):
        a = '<a class="x" href="/film/persona-1966" data-film="p" data-date="30-12-26-21:00"><time datetime="2026-12-30T20:00:00.000Z">21:00</time> <span class="y">Persona (1966)</span></a>'
        url = VENUES["uitkijk"]["url"]
        e = self.draai("uitkijk", {url: a})[0]
        self.assertEqual((e["title"], e["start"], e["url"]), ("Persona (1966)", "2026-12-30T21:00+01:00", "https://uitkijk.nl/film/persona-1966"))
        self.leeg_is_fout("uitkijk")
        with self.assertRaises(RuntimeError):  # een deel onleesbaar
            self.draai("uitkijk", {url: a + '<a data-date="vandaag">?</a>'})

    def cinecenter(self, *starts, bezet=3):
        film = {"title": [0, "Fjord "], "slug": [0, "fjord"], "thumbnail": [0, "https://img/f.jpg"], "shortDescription": [0, {"nl-NL": [0, "<p>Een gezin</p>"]}],
                "screenings": [1, [[0, {"startAtUtc": [3, s], "endsAtUtc": [3, s.replace(":00:00", ":59:00")], "hallCapacity": [0, 76],
                                        "numberOfBookedSeats": [0, bezet]}] for s in starts]]}
        props = html.escape(json.dumps({"productions": [1, [[0, film]]]}))
        return {VENUES["cinecenter"]["url"]: f'<astro-island uid="1" props="{props}" ssr></astro-island>'}

    def test_cinecenter_utc_in_winter_en_zomer(self):
        e = self.draai("cinecenter", self.cinecenter("2026-12-30T10:00:00.000Z"))[0]
        self.assertEqual((e["title"], e["start"], e["url"], e["desc"]), ("Fjord", "2026-12-30T11:00+01:00", "https://cinecenter.nl/films/fjord", "Een gezin"))
        out = self.draai("cinecenter", self.cinecenter("2027-03-27T19:00:00.000Z", "2027-03-28T18:00:00.000Z"), datetime(2027, 3, 26, tzinfo=config.AMS))
        self.assertEqual([e["start"] for e in out], ["2027-03-27T20:00+01:00", "2027-03-28T20:00+02:00"])
        self.assertTrue(self.draai("cinecenter", self.cinecenter("2026-12-30T10:00:00.000Z", bezet=76))[0]["soldOut"])
        self.leeg_is_fout("cinecenter")
