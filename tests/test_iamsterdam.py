"""Tests: de I amsterdam Uitagenda."""
import json
import unittest

from crawler.sources import amstelveen, iamsterdam
from tests.helpers import dag, ev


class Speeldata(unittest.TestCase):
    URL = "https://www.iamsterdam.com/uit/agenda/voorstellingen/theater-en-podiumkunsten/eigen"

    def pagina(self, dates, **extra):
        eigen = {"slug": self.URL.split(".com/")[1], "eventDates": dates, "freeTags": [{"body": "musical"}], "soldOut": False, **extra}
        ander = {"slug": "uit/agenda/anders", "eventDates": [{"from": dag(3) + ":00+00:00", "until": dag(3, "22:00") + ":00+00:00"}]}
        data = 'a:["$",null,{"type":"Event","Event":' + json.dumps(ander) + '}]\nb:[{"type":"Event","Event":' + json.dumps(eigen) \
               + ',"similarEvents":[' + json.dumps(ander) + "]}]"
        # Net als op de echte pagina valt de JSON halverwege in twee stukken uiteen.
        half = len(data) * 2 // 3
        return "".join(f"<script>self.__next_f.push([1,{json.dumps(d)}])</script>" for d in (data[:half], data[half:]))

    def blok(self, n, van="20:00", tot="22:00"):
        return {"from": dag(n, van) + ":00+00:00", "until": dag(n, tot) + ":00+00:00"}

    def test_alleen_eigen_data_en_een_per_dag(self):
        x = iamsterdam.uitagenda_extra(self.pagina([self.blok(9), self.blok(2, "19:00", "21:00"), self.blok(2, "14:00", "16:00"),
                                               self.blok(400)]), self.URL)
        self.assertEqual(x["dates"], [[dag(2, "14:00"), dag(2, "21:00")], [dag(9), dag(9, "22:00")]])
        self.assertEqual(x["tags"], ["musical"])

    def test_website_en_kaartverkoop(self):
        urls = [{}, {"type": "SocialMedia", "url": "https://facebook.com/x"}, {"type": "Website", "url": "https://eigen.nl/"},
                {"type": "Booking", "url": "https://eigen.nl/tickets"}, {"type": "Website", "url": "https://tweede.nl/"}]
        x = iamsterdam.uitagenda_extra(self.pagina(None, urls=urls), self.URL)
        self.assertEqual((x["web"], x["tickets"]), ("https://eigen.nl/", "https://eigen.nl/tickets"))
        leeg = iamsterdam.uitagenda_extra("<html></html>", self.URL)
        self.assertEqual((leeg["web"], leeg["tickets"]), ("", ""))
        self.assertTrue(iamsterdam.verouderd({"e": ev("X")}))
        self.assertFalse(iamsterdam.verouderd({"e": ev("X", web="")}))
        self.assertFalse(iamsterdam.verouderd({"e": None}))

    def test_afgelast_en_geen_lijst(self):
        self.assertTrue(iamsterdam.uitagenda_extra(self.pagina(None, cancelled=True), self.URL)["cancelled"])
        self.assertIsNone(iamsterdam.uitagenda_extra(self.pagina(None), self.URL)["dates"])
        self.assertIsNone(iamsterdam.uitagenda_extra("<html></html>", self.URL)["dates"])

    def reeks(self, kind, dagen):
        return iamsterdam.expand_dates(ev("X", dag(-20), end=dag(200), kind=kind, dates=[[dag(n), dag(n, "22:00")] for n in dagen]))

    def test_splitsen_of_doorlopend(self):
        los = self.reeks("Voorstelling", [1, 2, 30])
        self.assertEqual([e["start"][:16] for e in los], [dag(1), dag(2), dag(30)])
        self.assertTrue(los[0]["end"].startswith(dag(1, "22:00")))
        self.assertIn(los[0]["start"][-6:], ("+01:00", "+02:00"))  # Amsterdamse kloktijd
        self.assertEqual(len(self.reeks("Tour", range(0, 40))), 1)
        self.assertEqual(len(self.reeks("Tour", range(0, 40, 7))), 6)
        self.assertEqual(len(self.reeks("Expositie", [1, 9, 20])), 1)
        self.assertEqual(self.reeks("Voorstelling", []), [])

    def test_schedule_visit_amstelveen_blijft_werken(self):
        e = ev("Fjord", dag(-10), end=dag(40), sched=[[dag(1) + ":00", ""], [dag(3, "15:30") + ":00", ""]])
        self.assertEqual([x["start"][:16] for x in amstelveen.expand_schedule(e)], [dag(1), dag(3, "15:30")])
        e["sched"] = [[dag(n) + ":00", ""] for n in range(12)]
        self.assertEqual(len(amstelveen.expand_schedule(e)), 1)

    def test_alleen_meerdaagse_cache_items_verversen(self):
        lang = {"e": ev("X", dag(-2), end=dag(9), kind="Voorstelling")}
        self.assertTrue(iamsterdam.mist_speeldata(lang))
        self.assertFalse(iamsterdam.mist_speeldata({"e": dict(lang["e"], dates=None)}))
        self.assertFalse(iamsterdam.mist_speeldata({"e": dict(lang["e"], kind="Expositie")}))
        self.assertFalse(iamsterdam.mist_speeldata({"e": ev("X", dag(1), end=dag(1, "23:00"), kind="Concert")}))
        self.assertFalse(iamsterdam.mist_speeldata({"e": ev("X", dag(-9), end=dag(-2), kind="Concert")}))
        self.assertFalse(iamsterdam.mist_speeldata({"e": None}))

    def test_paden(self):
        self.assertFalse(iamsterdam.is_evenementpad("/uit/agenda/eten-en-drinken/restaurants/x"))
        self.assertFalse(iamsterdam.is_evenementpad("/uit/agenda/attracties-en-bezienswaardigheden/parken-en-natuurgebieden/x"))
        self.assertTrue(iamsterdam.is_evenementpad("/uit/agenda/winkelen/markten/x"))
        self.assertTrue(iamsterdam.is_evenementpad("/uit/agenda/attracties-en-bezienswaardigheden/tours/x"))
