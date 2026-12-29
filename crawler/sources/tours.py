"""Stadswandelingen en rondleidingen."""
import re
import sys
import urllib.parse

from .. import web
from ..parsing import clean, fout, short, wall

def s_hetschip(src):
    """Museum Het Schip: categoriepagina's Wandelingen en Rondleidingen, met begin- en eindtijd in meta-velden."""
    out, blokken = {}, 0
    for pagina in src["paginas"]:
        for blok in re.findall(r'<li class="rs_event_detail"(.*?)</li>', web.haal(pagina), re.S):
            blokken += 1
            link = re.search(r'class="rsepro-title-block">\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', blok, re.S)
            data = dict((k, v) for v, k in re.findall(r'<meta content="([^"]+)" itemprop="(startDate|endDate)"', blok))
            plek = clean((re.search(r'itemprop="location".*?itemprop="name">(.*?)</span>', blok, re.S) or [0, ""])[1])
            if not (link and data.get("startDate") and plek):
                continue
            if plek not in src["plekken"]:
                print(f"    Het Schip: onbekende locatie {plek!r} overgeslagen, voeg coordinaten toe", file=sys.stderr)
                continue
            img = re.search(r'<img src="(https://[^"]+)"', blok)
            desc = re.search(r'rsepro-small-description-block">(.*?)</div>', blok, re.S)
            url = urllib.parse.urljoin(src["url"], link.group(1))
            out[url] = {"title": clean(link.group(2)), "start": wall(data["startDate"]),
                        "end": wall(data["endDate"]) if data.get("endDate") else None, "url": url, "kind": "Tour", "cat": "tour",
                        "img": img.group(1) if img else "", "desc": short(desc.group(1)) if desc else "", "price": None,
                        "soldOut": bool(re.search(r"uitverkocht|volgeboekt", blok, re.I)), "allDay": False, "city": "Amsterdam",
                        "place": plek, "lat": src["plekken"][plek][0], "lon": src["plekken"][plek][1]}
    if not out or len(out) < 0.4 * blokken:  # een wandeling kan in beide categorieen staan
        fout(src, f"{len(out)} van {blokken} activiteiten leesbaar")
    return list(out.values())
