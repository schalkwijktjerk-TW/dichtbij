"""Detailpagina's ophalen, met cache, en sitemaps."""
import re
import sys
import time
from datetime import datetime

from . import web
from .config import CACHE_DAYS
from .parsing import clean, image_of, is_event, iso, jsonld, place_of, price_of, short, sold_out, wall

cache = {}


budget = {"details": 600}


def detail(url, version=None, wall_clock=False, kind=None, extra=None, stale=None):
    """Event van één detailpagina, via de cache. version (bijv. lastmod) forceert opnieuw ophalen bij wijziging.
    extra(page, url) levert extra velden; stale(cache-item) zegt of een item ondanks zijn leeftijd toch opnieuw moet."""
    now = time.time()
    c = cache.get(url)
    # Oudere cache-items zonder foto-veld worden één keer opnieuw opgehaald.
    fresh = c and c.get("v") == version and now - c.get("t", 0) < CACHE_DAYS * 86400 and (c.get("e") is None or "img" in c["e"]) \
        and not (stale and stale(c))
    if fresh:
        return c.get("e")
    if budget["details"] <= 0:
        return c.get("e") if c else None
    budget["details"] -= 1
    try:
        page = web.fetch(url)
        objs = jsonld(page)
    except Exception as ex:
        print(f"    overgeslagen {url}: {ex}", file=sys.stderr)
        return c.get("e") if c else None
    ev = None
    for e in (o for o in objs if is_event(o)):
        if not e.get("startDate"):
            continue
        conv = wall if wall_clock else (lambda s: iso(datetime.fromisoformat(s)))
        ev = {"title": clean(e.get("name")), "start": conv(e["startDate"]),
              "end": conv(e["endDate"]) if e.get("endDate") else None,
              "url": url, "price": price_of(e.get("offers")), "kind": kind,
              "img": image_of(e.get("image")), "desc": short(e.get("description")),
              "soldOut": sold_out(e.get("offers")), **place_of(e)}
        sch = e.get("eventSchedule") or []
        sch = sch if isinstance(sch, list) else [sch]
        sched = [[x.get("startDate", ""), x.get("endDate", "")] for x in sch if isinstance(x, dict) and x.get("startDate")]
        if sched:
            ev["sched"] = sched
        if extra:
            ev.update(extra(page, url))
        break
    cache[url] = {"t": now, "v": version, "e": ev}
    return ev


def per_pagina(url, lees, version=None):
    """Alle evenementen van één pagina met meer speeldata, via de cache. lees(page, url) geeft een lijst."""
    now = time.time()
    c = cache.get(url)
    if c and "es" in c and c.get("v") == version and now - c.get("t", 0) < CACHE_DAYS * 86400:
        return c["es"]
    if budget["details"] <= 0:
        return (c or {}).get("es") or []
    budget["details"] -= 1
    try:
        es = lees(web.fetch(url), url)
    except Exception as ex:
        print(f"    overgeslagen {url}: {ex}", file=sys.stderr)
        return (c or {}).get("es") or []
    cache[url] = {"t": now, "v": version, "es": es}
    return es


def sitemap_urls(index_url, pattern, files=3):
    """URL's met lastmod uit de eerste sitemapbestanden die bij pattern horen."""
    idx = web.fetch(index_url)
    subs = [u for u in re.findall(r"<loc>([^<]+)</loc>", idx) if re.search(pattern, u)][:files]
    out = []
    for s in subs or [index_url]:
        xml = web.fetch(s) if subs else idx
        for block in re.findall(r"<url>(.*?)</url>", xml, re.S):
            loc = re.search(r"<loc>([^<]+)</loc>", block)
            lm = re.search(r"<lastmod>([^<]+)</lastmod>", block)
            if loc:
                out.append((loc.group(1).strip(), lm.group(1).strip() if lm else None))
    return out
