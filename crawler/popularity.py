"""Schatting van populariteit (pop, 0 t/m 100)."""
import json
import os
import re
from datetime import datetime

from . import config
from .patterns import R_CURSUS, R_LEZING, R_TOUR
from .parsing import heeft, meerdaags, plain

_bekend = {}


def bekend():
    if not _bekend:
        with open(os.path.join(config.DATA, "popularity.json"), encoding="utf-8") as f:
            _bekend.update(json.load(f))
    return _bekend


def niveau(place):
    """(niveau 0 t/m 3, naam) van een locatie volgens data/popularity.json; de langste passende naam wint."""
    p = plain(place)
    hits = [(len(n), int(lv), n) for lv, names in bekend()["locaties"].items() for n in names if re.search(r"\b" + re.escape(n), p)]
    return max(hits)[1:] if hits else (0, p)


def stadsevenement(t):
    """'groot', 'stad' of None, voor een titel zonder hoofdletters en accenten."""
    if heeft(R_CURSUS + "|" + R_TOUR, t):  # de rondvaart langs het festival is niet het festival
        return None
    return next((k for k, namen in bekend()["evenementen"].items() if any(n in t for n in namen)), None)


def ruwe_score(e):
    """Schatting van populariteit, voor de spreiding per locatie. Optelsom van controleerbare signalen:
      24 basis, zodat klein en lokaal nooit onderaan op nul staat
      0/8/16/24 bekendheid van de locatie, of 54/38 voor een groot of stedelijk evenement (beide uit data/popularity.json)
      +5 uitverkocht, +8 door meer dan één bron genoemd, +7 door de redactie in de Uitkrant gezet
      +8 festival, +4 markt of tour, +12/+5 tijdelijke expositie in een museum van niveau 3/2
      +5 eenmalig, +2 korte reeks (tot 8 data)
      +3 foto, +1 beschrijving
      -10 cursus, quiz of rondleiding, -6 lezing of repetitie, -8 vaste collectie"""
    lv, _ = niveau(e.get("place"))
    t, cat, tags = plain(e.get("title")), e["cat"], set(e.get("tags") or [])
    s = 24 + {"groot": 54, "stad": 38}.get(stadsevenement(t), 8 * lv)
    s += 5 * bool(e.get("soldOut")) + 8 * (len(e.get("bronnen") or ()) > 1) + 7 * any(x.startswith("uitkrant") for x in tags)
    s += {"festival": 8, "markt": 4, "tour": 4}.get(cat, 0)
    vast = "permanentexhibition" in tags or heeft(r"collectie", t)
    if cat == "expo":
        museum = heeft(r"museum|h'art|foam|nieuwe kerk|oude kerk|huis marseille|fabrique|allard pierson|singer", plain(e.get("place")))
        s += -8 if vast else {3: 12, 2: 5}.get(lv, 0) if museum else 0
    if not meerdaags(e):
        n = e.get("reeks") or 1
        s += 5 if n == 1 else 2 if n <= 8 else 0
    s += 3 * bool(e.get("img")) + bool(e.get("desc"))
    if heeft(R_CURSUS + r"|rondleiding", t):
        s -= 10
    elif heeft(R_LEZING + r"|repetitie|lunchconcert", t):
        s -= 6
    return s


def geef_scores(events, now):
    """Zet pop (0 t/m 100). Binnen één locatie zakt elk volgend evenement iets, per week en over de hele periode,
    zodat één zaal de top niet vult. Speeldagen van hetzelfde evenement tellen daarbij als één."""
    raw = {id(e): ruwe_score(e) for e in events}
    per_week, totaal = {}, {}
    for e in sorted(events, key=lambda e: (-raw[id(e)], e["start"], e["url"] or "", e["title"])):
        lv, zaal = niveau(e.get("place"))
        s = raw[id(e)]
        if not stadsevenement(plain(e["title"])) and zaal and not zaal.startswith("diverse"):
            week = max(datetime.fromisoformat(e["start"]), now).isocalendar()[:2]
            w, a = per_week.setdefault((zaal, week), []), totaal.setdefault(zaal, [])
            wie = e.get("url") or e["title"]
            for lijst in (w, a):
                if wie not in lijst:
                    lijst.append(wie)
            s -= min(3 * w.index(wie), 12) + min(a.index(wie), 8)
        e["pop"] = e.pop("pop_vast", None) or max(5, min(100, s))
