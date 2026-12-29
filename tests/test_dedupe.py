"""Tests: dubbele evenementen."""
import unittest

from crawler import dedupe, pipeline
from tests.helpers import NU, BRONNEN, dag, ev


class Ontdubbelen(unittest.TestCase):
    def zelfde(self, a, b, ka=None, kb=None):
        return dedupe.zelfde(ev(a, **{"src": "paradiso", "start": dag(5, "18:30"), **(ka or {})}),
                            ev(b, **{"start": dag(5, "19:30"), **(kb or {})}))

    def test_dubbel(self):
        self.assertTrue(self.zelfde("Holly Humberstone + Liang Lawrence", "Holly Humberstone"))
        self.assertTrue(self.zelfde("Heinoos XXL 'Proosten op het Oosten'", "Heinoos XXL - Proosten op het Oosten"))
        self.assertTrue(self.zelfde("54 Ultra + feel trip", "54 Ultra"))

    def test_middag_en_avond_van_hetzelfde_stuk(self):
        laat = {"start": dag(5, "23:30")}
        self.assertTrue(self.zelfde("Nijntje op de fiets", "Producties - Nijntje op de fiets", {"cat": "theater"}, {"cat": "theater", **laat}))
        self.assertFalse(self.zelfde("Nijntje op de fiets", "Producties - Nijntje op de fiets", {"cat": "muziek"}, {"cat": "muziek", **laat}))

    def test_verschillend(self):
        self.assertFalse(self.zelfde("Holly Humberstone", "Holly Humberstone", kb={"start": dag(6)}))
        self.assertFalse(self.zelfde("Zonneprijs #4", "Zonneprijs #5"))
        self.assertFalse(self.zelfde("Rondleiding", "Rondleiding Jan Kooijman"))
        self.assertFalse(self.zelfde("OUD & NIEUW 2026", "All-inclusive oud en nieuw 2026"))
        self.assertFalse(self.zelfde("Gallowstreet Kids Edition", "Gallowstreet", {"start": dag(5, "14:30")}))
        self.assertFalse(self.zelfde("Jazz Trio Zuid", "Klassiek Trio Noord"))
        ver = {"place": "LAB111", "lat": 52.3650, "lon": 4.8620}
        self.assertFalse(self.zelfde("Amélie", "Amélie", kb=ver))
        dichtbij = {"place": "De FilmHallen", "lat": 52.3668, "lon": 4.8686, "cat": "film"}  # 330 m van LAB111
        lab = {"place": "LAB111", "lat": 52.36367, "lon": 4.86725, "cat": "film"}
        self.assertFalse(self.zelfde("Dune: Part Three", "Dune: Part Three", lab, dichtbij))
        self.assertTrue(self.zelfde("Dune: Part Three", "Dune: Part Three", lab, lab))

    def test_zelfde_bron(self):
        a, b = ev("Techno Tuesday", dag(5, "23:30"), reeks=8), ev("Techno Tuesday: Dexon", dag(5, "23:30"))
        out, weg = pipeline.verwerk(BRONNEN, {"iamsterdam": [a, b]}, NU)
        self.assertEqual(([e["title"] for e in out], len(weg)), (["Techno Tuesday: Dexon"], 1))
        self.assertFalse(dedupe.zelfde(a, ev("Techno Tuesday: Dexon", dag(5, "22:00"))))
        self.assertFalse(dedupe.zelfde(ev("Jump Workshop Winter Dans (4-6 jaar)"), ev("Jump Workshop Winter Dans (7-10 jaar)")))

    def test_plek_en_begintijd(self):
        self.assertTrue(dedupe.zelfde_naam("P60", "Poppodium P60"))
        self.assertFalse(dedupe.zelfde_naam("", "Poppodium P60"))
        a = ev("Eekhoornwandeling", dag(5, "00:00"), src="visitamstelveen", cat="tour", allDay=True)
        uniq, _ = dedupe.ontdubbel([a, ev("Eekhoornwandeling", dag(5, "11:00"), cat="tour", lat=52.37)])
        self.assertEqual((len(uniq), uniq[0]["start"][11:16], uniq[0]["allDay"]), (1, "11:00", None))

    def test_samenvoegen_vult_aan(self):
        a = ev("Gilla Band + Support", src="paradiso", img="", cat="muziek")
        b = ev("Gilla Band", soldOut=True, cat="muziek")
        uniq, weg = dedupe.ontdubbel([a, b])
        self.assertEqual((len(uniq), len(weg)), (1, 1))
        self.assertEqual((uniq[0]["title"], uniq[0]["img"], uniq[0]["soldOut"]), ("Gilla Band + Support", "https://x/a.jpg", True))
        self.assertEqual(uniq[0]["bronnen"], {"paradiso", "iamsterdam"})
