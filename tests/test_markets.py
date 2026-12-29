"""Tests: markten."""
from datetime import date, datetime, timedelta

from crawler import config, parsing
from crawler.sources import markets
from tests.helpers import VENUES, Basis


class Markten(Basis):
    def ij(self, datum, uren="09:00 - 16:30"):
        blok = f'<li class="date"><span>{datum}</span></li> <li class="time"><span>{uren}</span></li>'
        return [(e["start"], e["end"]) for e in self.draai("ijhallen", {VENUES["ijhallen"]["url"]: blok})]

    def test_ijhallen(self):
        self.assertEqual(self.ij("9 en 10 januari 2027"), [("2027-01-09T09:00+01:00", "2027-01-09T16:30+01:00"), ("2027-01-10T09:00+01:00", "2027-01-10T16:30+01:00")])
        self.assertEqual([s[:10] for s, _ in self.ij("31 juli en 1 augustus 2027")], ["2027-07-31", "2027-08-01"])
        self.assertEqual(self.ij("3 en 4 april 2027")[0][0], "2027-04-03T09:00+02:00")
        for fout in ("9 t/m 10 januari 2027", "9 en 17 januari 2027"):
            with self.assertRaises(RuntimeError):
                self.ij(fout)
        self.leeg_is_fout("ijhallen")

    def kaart(self, slug, naam, dag, maand, adres="Museumplein, Amsterdam"):
        return (f'<a class="event-card" data-location="m" href="https://www.sundaymarket.nl/markt/{slug}/"><div class="event-day-big">{dag}</div> <div>{maand}</div>'
                f'<div class="event-name">{naam}</div><div class="event-venue">{adres}</div></a>')

    def test_sundaymarket_datum_van_de_pagina_telt(self):
        url = VENUES["sundaymarket"]["url"]
        agenda = self.kaart("museum-market-2027-01-17", "Museum Market", 10, "Jan") + self.kaart("k", "De Koepel", 14, "Feb", "2031 WL Haarlem")
        p = "<p>Datum</p><p>Zondag 10 januari 2027</p><p>Tijd</p><p>10:00 &#8211; 18:00. Let op!</p><p>Gratis toegang</p>"
        out = self.draai("sundaymarket", {url: agenda, "https://www.sundaymarket.nl/markt/museum-market-2027-01-17/": p})
        self.assertEqual([(e["title"], e["start"], e["end"][11:16], e["place"], e["price"]) for e in out],
                         [("Museum Market", "2027-01-10T10:00+01:00", "18:00", "Museumplein", 0.0)])
        with self.assertRaises(RuntimeError):  # pagina zonder tijd
            self.draai("sundaymarket", {url: agenda, "https://www.sundaymarket.nl/markt/museum-market-2027-01-17/": "<p>Binnenkort</p>"})
        self.leeg_is_fout("sundaymarket")

    def test_puremarkt(self):
        def regel(dag, d, m, plek="Amstelpark"):
            return f'<p>{dag} {d} {m} 11-18 uur <a href="https://puremarkt.nl/locaties/x/">{plek}</a></p>'
        kop = '<h2 class="a"><strong>voorlopige agenda 2027*</strong></h2>'
        url = VENUES["puremarkt"]["url"]
        out = self.draai("puremarkt", {url: kop + regel("Paas Zondag", 28, "maart") + regel("Zondag", 11, "april", "Elders")})
        self.assertEqual([(e["start"], e["end"][11:16], e["place"]) for e in out], [("2027-03-28T11:00+02:00", "18:00", "Amstelpark")])
        self.assertIn("Voorlopige", out[0]["desc"])
        with self.assertRaises(RuntimeError):  # 29 maart 2027 is een maandag
            self.draai("puremarkt", {url: kop + regel("Zondag", 29, "maart")})
        self.leeg_is_fout("puremarkt")

    def test_feestdagen(self):
        self.assertEqual([markets.pasen(j) for j in (2024, 2025, 2026, 2027)], [date(2024, 3, 31), date(2025, 4, 20), date(2026, 4, 5), date(2027, 3, 28)])
        f = markets.feestdagen(2027)
        self.assertEqual((f["hemelvaartsdag"], f["tweede pinksterdag"], f["koningsdag"]), (date(2027, 5, 6), date(2027, 5, 17), date(2027, 4, 27)))
        self.assertEqual(markets.feestdagen(2025)["koningsdag"], date(2025, 4, 26))  # 27 april was een zondag

    def test_vaste_markten(self):
        out = self.draai("vastemarkten", {})
        dagen = {(e["title"], e["start"][:10]) for e in out}
        self.assertIn(("Albert Cuypmarkt", "2026-12-31"), dagen)
        self.assertFalse([d for d in dagen if d[1] == "2027-01-01"], "geen markt op nieuwjaarsdag")
        self.assertIn(("Boekenmarkt op het Spui", "2027-01-08"), dagen)
        self.assertFalse([d for d in dagen if date.fromisoformat(d[1]).weekday() == 6], "geen vaste markt op zondag")
        zomer = self.draai("vastemarkten", {}, datetime(2027, 6, 1, 8, tzinfo=config.AMS))
        self.assertIn("2027-06-01T09:30+02:00", [e["start"] for e in zomer])

    def test_vaste_markten_verouderd_is_fout(self):
        with self.assertRaises(RuntimeError):
            self.draai("vastemarkten", {}, self.moment + timedelta(days=VENUES["vastemarkten"]["max_leeftijd"] + 1))

    def test_elke_markt_heeft_bron_en_controledatum(self):
        for m in VENUES["vastemarkten"]["markten"]:
            self.assertTrue(m["bron"].startswith("https://") and date.fromisoformat(m["gecontroleerd"]) and set(m["dagen"]) <= set(parsing.DAGNAMEN), m["naam"])
