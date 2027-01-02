"""Grote zalen die we rechtstreeks uitlezen in plaats van via de Uitagenda van I amsterdam.

Alleen feiten (titel, datum, tijd, prijs, link) van de eigen site van de zaal, met robots.txt en DichtbijBot.
"""
import html
import re
import urllib.parse
from datetime import datetime, timedelta

from .. import web
from ..pages import detail, per_pagina
from ..parsing import AMS, clean, fout, image_of, is_event, iso, jsonld, nu, price_of, short, sold_out, wall


def _iso(s):
    """ISO-tijd van een site naar Amsterdamse tijd. Zonder tijdzone is het Amsterdamse kloktijd; Z is echte UTC."""
    s = s.strip().replace("Z", "+00:00")
    s = re.sub(r"\.\d+", "", s)
    return iso(datetime.fromisoformat(s))


def _meta(page, prop):
    m = re.search(rf'<meta (?:property|name)="og:{prop}" content="([^"]*)"', page)
    return clean(m.group(1)) if m else ""


# schema.org-soort van een evenement naar de soort die categories.py kent.
LD_KIND = {"MusicEvent": "Concert", "TheaterEvent": "Voorstelling", "ComedyEvent": "Voorstelling", "DanceEvent": "Voorstelling",
           "ScreeningEvent": "Film", "ExhibitionEvent": "Expositie", "Festival": "Festival"}


def ld_alle(page, url, stad=None, klok=False):
    """Alle schema.org-evenementen op een pagina (een voorstelling met meer speeldata).
    klok: de tijd staat er als UTC maar is Amsterdamse kloktijd (zoals bij I amsterdam)."""
    tijd = wall if klok else _iso
    out = []
    for e in (o for o in jsonld(page) if is_event(o)):
        if not e.get("startDate"):
            continue
        loc = e.get("location") or {}
        loc = loc[0] if isinstance(loc, list) and loc else loc
        loc = loc if isinstance(loc, dict) else {}
        addr = loc.get("address") or {}
        plaats = addr.get("addressLocality", "") if isinstance(addr, dict) else str(addr)
        if stad and plaats and stad.lower() not in plaats.lower():
            continue  # op tournee
        soort = e.get("@type")
        soort = next((LD_KIND[x] for x in (soort if isinstance(soort, list) else [soort]) if x in LD_KIND), None)
        out.append({"title": clean(html.unescape(e.get("name") or "")), "start": tijd(e["startDate"]),
                    "end": tijd(e["endDate"]) if e.get("endDate") else None, "url": url, "kind": soort,
                    "price": price_of(e.get("offers")), "soldOut": sold_out(e.get("offers")),
                    "img": image_of(e.get("image")) or image_of(_meta(page, "image")),
                    "desc": short(e.get("description") or _meta(page, "description"))})
    return out


def _sitemap(url, match):
    xml = web.fetch(url)
    return list(dict.fromkeys(u for u in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml) if re.search(match, u)))


def _met_plek(es, v):
    return [dict(e, place=v["name"]) for e in es]


def s_concertgebouw(v):
    # De agenda staat op volgorde van datum, 20 per pagina; 60 dagen vooruit past ruim in 15 pagina's.
    urls = []
    for n in range(1, 16):
        page = web.fetch(f"{v['url']}?page={n}")
        nieuw = [urllib.parse.urljoin(v["url"], u) for u in dict.fromkeys(re.findall(r'href="(/concerten/\d+-[^"#?]+)"', page))]
        nieuw = [u for u in nieuw if u not in urls]
        if not nieuw:
            break
        urls += nieuw
    if not urls:
        fout(v, "geen concerten in de agenda")
    # Een concertzaal: "Master of Film Music" is een concert, geen film.
    return [dict(e, cat="muziek") for e in _met_plek([e for e in (detail(u) for u in urls) if e], v)]


def s_ita(v):
    urls = _sitemap("https://ita.nl/sitemap.xml", r"/nl/voorstellingen/[^/]+$")
    if not urls:
        fout(v, "geen voorstellingen in de sitemap")
    out = []
    for u in urls:
        out += per_pagina(u, lambda page, url: ld_alle(page, url, stad="Amsterdam"))
    return out


def lees_delamar(page, url):
    titel = _meta(page, "title") or clean((re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S) or [None, ""])[1])
    img, desc = image_of(_meta(page, "image")), short(_meta(page, "description"))
    out, gezien = [], set()
    delen = re.split(r'class="production__date js-production-date[^"]*"\s+data-date="(\d{4}-\d{2}-\d{2})">', page)
    for d, rest in zip(delen[1::2], delen[2::2]):
        rest = rest[:1500]
        t = re.search(r"</strong>\s*(\d{1,2}[:.]\d{2})", rest)
        if (d, t and t.group(1)) in gezien:  # dezelfde speeldatum staat er voor mobiel en computer
            continue
        gezien.add((d, t and t.group(1)))
        prijs = re.search(r"&#x20AC;\s*([\d.]+,\d{2})", rest)
        kaart = re.search(r'href="(https://tickets\.delamar\.nl/[^"]+)"', rest)
        start = datetime.fromisoformat(f"{d}T{t.group(1).replace('.', ':').zfill(5)}" if t else d).replace(tzinfo=AMS)
        out.append({"title": titel, "start": iso(start), "allDay": not t, "url": url, "img": img, "desc": desc,
                    "price": float(prijs.group(1).replace(".", "").replace(",", ".")) if prijs else None,
                    "tickets": kaart.group(1) if kaart else None, "soldOut": "itverkocht" in rest})
    return out


def s_delamar(v):
    urls = _sitemap("https://delamar.nl/sitemap.xml", r"delamar\.nl/voorstellingen/[^/]+/$")
    if not urls:
        fout(v, "geen voorstellingen in de sitemap")
    out = []
    for u in urls:
        out += per_pagina(u, lees_delamar)
    return _met_plek(out, v)


def s_meervaart(v):
    urls = _sitemap("https://meervaart.nl/sitemap.xml", r"meervaart\.nl/agenda/[^/]+$")
    if not urls:
        fout(v, "geen voorstellingen in de sitemap")
    out = []
    for u in urls:
        out += per_pagina(u, ld_alle)
    return _met_plek(out, v)


def _links(v):
    """Evenementpagina's van een podium: uit de agendapagina, of (met "sitemap") uit de nieuwste sitemapbestanden."""
    if v.get("sitemap"):
        subs = [u for u in re.findall(r"<loc>\s*([^<\s]+)", web.fetch(v["sitemap"])) if re.search(v.get("files", "."), u)]
        grens = (nu() - timedelta(days=120)).date().isoformat()
        items = []
        for sm in subs[-v.get("nfiles", 2):]:
            for blok in re.findall(r"<url>(.*?)</url>", web.fetch(sm), re.S):
                loc = re.search(r"<loc>\s*([^<\s]+)", blok)
                lm = re.search(r"<lastmod>([^<]+)", blok)
                if loc and re.search(v["match"], loc.group(1)) and (lm.group(1) if lm else "9") >= grens:
                    items.append((lm.group(1) if lm else "", loc.group(1)))
        return [u for _, u in sorted(items, reverse=True)]
    urls = []
    for page in v.get("pages") or [v["url"]]:
        urls += [urllib.parse.urljoin(page, u) for u in re.findall(r'href="([^"#]+)"', web.fetch(page))]
    return [u for u in dict.fromkeys(urls) if re.search(v["match"], u)]


def s_ldlijst(v):
    """Algemeen: een podium waarvan elke evenementpagina schema.org-gegevens heeft. In sources.json: match (welke links),
    eventueel sitemap en files, max (aantal pagina's), klok (tijd als UTC maar eigenlijk kloktijd), city en kind."""
    urls = _links(v)[:v.get("max", 150)]
    if not urls:
        fout(v, "geen evenementen in de agenda")
    out = []
    for u in urls:
        out += per_pagina(u, lambda page, url: ld_alle(page, url, klok=v.get("klok", False)))
    return [dict(e, place=v["name"], city=v.get("city"), kind=e.get("kind") or v.get("kind")) for e in out]
