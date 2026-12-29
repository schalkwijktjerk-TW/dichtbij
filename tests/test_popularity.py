"""Tests: de score pop."""
import unittest

from crawler import pipeline
from crawler.sources import iamsterdam
from tests.helpers import NU, BRONNEN, dag, ev


class Score(unittest.TestCase):
    def scores(self, *events):
        out, _ = pipeline.verwerk(BRONNEN, {"iamsterdam": list(events)}, NU)
        return {e["title"]: e["pop"] for e in out}

    def test_volgorde_en_bereik(self):
        s = self.scores(ev("Amsterdam Light Festival", kind="Festival", place="Diverse Locaties", end=dag(30)),
                        ev("Band A", kind="Concert", soldOut=True), ev("Band B", kind="Concert"),
                        ev("Buurtconcert", kind="Concert", place="Buurthuis", lat=52.3, lon=4.8),
                        ev("Workshop zeep", kind="Tour", place="Winkel", lat=52.31, lon=4.8, img="", desc=""))
        self.assertGreater(s["Amsterdam Light Festival"], s["Band A"])
        self.assertGreater(s["Band A"], s["Band B"])
        self.assertGreater(s["Band B"], s["Buurtconcert"])
        self.assertGreater(s["Buurtconcert"], 20)
        self.assertGreater(s["Workshop zeep"], 0)
        self.assertTrue(all(isinstance(v, int) and 0 <= v <= 100 for v in s.values()))

    def test_een_zaal_vult_de_top_niet(self):
        s = self.scores(*[ev(f"Band {x}", dag(5 + i % 2), kind="Concert") for i, x in enumerate("ABCDEFG")])
        self.assertGreaterEqual(max(s.values()) - min(s.values()), 12)

    def test_speeldagen_krijgen_dezelfde_score(self):
        e = ev("Musical", dag(0), end=dag(20), kind="Voorstelling", dates=[[dag(n), dag(n, "22:00")] for n in (1, 2, 3)])
        out, _ = pipeline.verwerk(BRONNEN, {"iamsterdam": iamsterdam.expand_dates(e)}, NU)
        self.assertEqual((len(out), len({x["pop"] for x in out})), (3, 1))

    def test_deterministisch(self):
        L = [ev(f"Band {x}", kind="Concert") for x in "ABCDEF"]
        self.assertEqual(self.scores(*L), self.scores(*reversed(L)))
