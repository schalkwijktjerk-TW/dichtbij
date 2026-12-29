"""Tests: samenvoegen en de hele run."""
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

from crawler import config, pipeline, popularity
from tests.helpers import NU, CATS, BRONNEN, ev


class Uitvoer(unittest.TestCase):
    def test_contract(self):
        out, _ = pipeline.verwerk(BRONNEN, {"iamsterdam": [ev("A", kind="Concert", tags=["x"], dates=None), ev("B", cancelled=True)],
                                         "paradiso": [ev("C", place="Tolhuistuin", lat=None, lon=None, src="paradiso")],
                                         "visitamstelveen": [ev("D", place="Tolhuistuin", lat=52.3845, lon=4.9035)]}, NU)
        self.assertEqual({e["title"] for e in out}, {"A", "C", "D"})
        for e in out:
            self.assertIn(e["cat"], CATS)
            self.assertFalse(pipeline.INTERN & set(e))
        c = next(e for e in out if e["title"] == "C")
        self.assertEqual((c["lat"], c["lon"]), (52.3845, 4.9035))  # niet op de speld van Paradiso

    def test_nul_resultaten_is_fout(self):
        src = BRONNEN[2]
        vorige = {"status": {"paradiso": 600}, "events": [dict(ev("A", src="paradiso"), pop=61)]}
        for prev in (vorige, {"status": {"paradiso": 600}, "events": []}, {"status": {"paradiso": "fout: x"}, "events": []}):
            with self.assertRaises(RuntimeError):
                pipeline.resultaat_of_fout(src, [], prev)
        self.assertEqual(pipeline.resultaat_of_fout(src, [], {"status": {}, "events": []}), [])
        self.assertEqual(pipeline.resultaat_of_fout(src, [], {"status": {"paradiso": 0}, "events": []}), [])
        out, _ = pipeline.verwerk(BRONNEN, {"paradiso": pipeline.vorige_van(src, vorige)}, NU)
        self.assertEqual([(e["title"], e["pop"]) for e in out], [("A", 61)])

    def test_main_houdt_vorige_en_zet_fout(self):
        """De hele run met nepbronnen: een lege bron en een kapotte bron houden hun evenementen."""
        with tempfile.TemporaryDirectory() as root:
            data = os.path.join(root, "data")
            os.mkdir(data)
            bron = [{"id": i, "name": i, "url": "", "parser": i, "lat": 52.3, "lon": 4.8} for i in ("leeg", "stuk", "goed")]
            pipeline.schrijf_json(os.path.join(data, "sources.json"), bron)
            popularity.bekend()  # tabel laden voordat DATA verandert
            pipeline.schrijf_json(os.path.join(root, "events.json"),
                               {"status": {"leeg": 4, "stuk": 2}, "events": [ev("L", src="leeg", pop=40), ev("S", src="stuk", pop=41)]})

            def kapot(_):
                raise ValueError("kapot")
            devnull = io.StringIO()
            nep = {"leeg": lambda _: [], "stuk": kapot, "goed": lambda _: [ev("G")]}
            with mock.patch.multiple(config, DATA=data, ROOT=root), mock.patch.object(pipeline.parsers, "SOURCES", nep), mock.patch.object(sys, "argv", ["crawler"]), \
                    mock.patch.object(sys, "stderr", devnull):
                pipeline.main()
            with open(os.path.join(root, "events.json")) as f:
                d = json.load(f)
            self.assertEqual({e["title"] for e in d["events"]}, {"L", "S", "G"})
            self.assertTrue(d["status"]["leeg"].startswith("fout") and d["status"]["stuk"].startswith("fout"))
            self.assertEqual(d["status"]["goed"], 1)
