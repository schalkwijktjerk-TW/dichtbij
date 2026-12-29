"""Filmtheaters. Hooguit een item per film per bioscoop per dag, met de eerste nog komende voorstelling
die niet is uitverkocht."""
import html
import json
import re
import urllib.parse
from datetime import date, datetime, timedelta

from .. import parsing, web
from ..config import AMS
from ..parsing import MONTHS, clean, fout, image_of, iso, jsonld, norm, short, sold_out, tijd

FILM_DAGEN = 14          # films hooguit zoveel dagen vooruit


def per_dag(shows, moment=None):
    """Van losse voorstellingen naar één item per film per dag.

    shows: dicts met title, start (datetime met tijdzone), url en eventueel end, vol, img, desc, price."""
    moment = moment or parsing.nu()
    grens = moment + timedelta(days=FILM_DAGEN)
    groepen = {}
    for s in shows:
        if moment <= s["start"] <= grens:
            groepen.setdefault((norm(s["title"]), s["start"].astimezone(AMS).date()), []).append(s)
    out = []
    for groep in groepen.values():
        groep.sort(key=lambda s: s["start"])
        s = next((x for x in groep if not x.get("vol")), groep[0])
        out.append({"title": s["title"], "start": iso(s["start"]), "end": iso(s["end"]) if s.get("end") else None,
                    "url": s["url"], "kind": "Film", "cat": "film", "img": s.get("img") or "", "desc": s.get("desc") or "",
                    "price": s.get("price"), "soldOut": bool(s.get("vol")), "allDay": False, "city": "Amsterdam"})
    return sorted(out, key=lambda e: e["start"])


def astro(x):
    """Astro zet gegevens in de pagina als [soort, waarde]; soort 1 is een lijst, soort 3 een datum."""
    if isinstance(x, list) and len(x) == 2 and isinstance(x[0], int):
        return [astro(v) for v in x[1]] if x[0] == 1 else astro(x[1])
    if isinstance(x, dict):
        return {k: astro(v) for k, v in x.items()}
    return x


def s_kriterion(src):
    """Kriterion: alle voorstellingen staan als ScreeningEvent in de JSON-LD van de homepage."""
    shows = []
    for x in jsonld(web.haal(src["url"])):
        if x.get("@type") != "ScreeningEvent" or "Cancelled" in str(x.get("eventStatus")):
            continue
        offer = x.get("offers") or {}
        titel = re.sub(r"\s*-\s*Filmvoorstelling$", "", clean(x.get("name")))
        shows.append({"title": titel, "start": datetime.fromisoformat(x["startDate"]),
                      "end": datetime.fromisoformat(x["endDate"]) if x.get("endDate") else None,
                      "url": offer.get("url") or src["url"], "vol": sold_out(offer)})
    if not shows:
        fout(src, "geen ScreeningEvent gevonden")
    return per_dag(shows)


def s_lab111(src):
    """LAB111: een tabel met per dag een kopregel ('Di 29 Dec 2026') en daaronder de voorstellingen."""
    shows, dag, rijen = [], None, 0
    for rij in re.findall(r'<tr class="day\d+">(.*?)</tr>', web.haal(src["url"]), re.S):
        kop = re.search(r'class="agenda-day"[^>]*>(.*?)</h4>', rij, re.S)
        if kop:
            m = re.search(r"(\d{1,2})\s+([A-Za-z]{3})\w*\s+(\d{4})", clean(kop.group(1)))
            if not m:
                fout(src, f"onleesbare dag {clean(kop.group(1))!r}")
            dag = date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)))
            continue
        rijen += 1
        uur = re.search(r"<td>\s*(?:<a[^>]*>)?\s*(\d{1,2}:\d{2})\s*<", rij)
        film = re.search(r'<a href="(https://www\.lab111\.nl/movie/[^"]+)"[^>]*>(.*?)</a>', rij, re.S)
        if dag and uur and film:
            shows.append({"title": clean(film.group(2)), "url": film.group(1), "start": tijd(dag, uur.group(1)),
                          "vol": "sold out" in rij.lower()})
    if not shows or len(shows) < 0.8 * rijen:
        fout(src, f"{len(shows)} van {rijen} rijen leesbaar")
    return per_dag(shows)


def s_uitkijk(src):
    """De Uitkijk: links met data-date="29-12-26-12:00" (Amsterdamse kloktijd) en de titel in een span."""
    page = web.haal(src["url"])
    shows = []
    for m in re.finditer(r'<a [^>]*href="(/film/[^"]+)"[^>]*data-date="(\d\d)-(\d\d)-(\d\d)-(\d\d:\d\d)"[^>]*>(.*?)</a>', page, re.S):
        titel = re.search(r"<span[^>]*>(.*?)</span>", m.group(6), re.S)
        if titel:
            dag = date(2000 + int(m.group(4)), int(m.group(3)), int(m.group(2)))
            shows.append({"title": clean(titel.group(1)), "url": urllib.parse.urljoin(src["url"], m.group(1)),
                          "start": tijd(dag, m.group(5)), "vol": "uitverkocht" in m.group(6).lower()})
    aantal = page.count('data-date="')
    if not shows or len(shows) < aantal:
        fout(src, f"{len(shows)} van {aantal} voorstellingen leesbaar")
    return per_dag(shows)


def s_cinecenter(src):
    """Cinecenter: het hele programma staat als JSON in de props van een astro-island in de pagina."""
    shows = []
    for m in re.finditer(r'<astro-island[^>]*\sprops="([^"]*)"', web.haal(src["url"])):
        data = {k: astro(v) for k, v in json.loads(html.unescape(m.group(1))).items()}
        for p in data.get("productions") or []:
            desc = p.get("shortDescription") or p.get("description") or {}
            for s in p.get("screenings") or []:
                zaal, bezet = s.get("hallCapacity"), s.get("numberOfBookedSeats")
                shows.append({"title": clean(p["title"]), "url": urllib.parse.urljoin(src["url"], "/films/" + p["slug"]),
                              "start": datetime.fromisoformat(s["startAtUtc"]), "end": datetime.fromisoformat(s["endsAtUtc"]),
                              "vol": bool(zaal and bezet is not None and bezet >= zaal), "img": image_of(p.get("thumbnail")),
                              "desc": short(desc.get("nl-NL") if isinstance(desc, dict) else desc)})
    if not shows:
        fout(src, "geen voorstellingen in de paginagegevens")
    return per_dag(shows)
