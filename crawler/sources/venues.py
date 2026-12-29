"""Podia met een eigen agenda."""
import html
import json
import re
import urllib.error
import urllib.parse
from datetime import datetime

from .. import web
from ..pages import cache, detail, sitemap_urls
from ..parsing import clean, image_of, iso, short, yearless

def s_paradiso(v):
    # De homepage toont de eerstvolgende shows; de sitemap begint bij de nieuwst aangekondigde.
    home = web.fetch(v["url"])
    urls = [(urllib.parse.urljoin(v["url"], l), None) for l in re.findall(r'href="(/programma/[\w-]+/\d+)"', home)]
    urls += [(u, lm) for u, lm in sitemap_urls("https://www.paradiso.nl/sitemap.xml", r"/event_\d+\.xml", files=6)
             if "/programma/" in u]
    seen = set()
    out = []
    for u, lm in urls:
        if u in seen:
            continue
        seen.add(u)
        e = detail(u, version=lm or (cache.get(u) or {}).get("v"))
        if e:
            out.append(e)
    return out


def s_occii(v):
    page = web.fetch(v["url"])
    links = dict.fromkeys(re.findall(r'href="(https://occii\.org/events/[^"#?]+)"', page))
    return [e for e in (detail(u) for u in links) if e]


def s_bimhuis(v):
    page = web.fetch(v["url"])
    pat = re.compile(r'<time[^>]*dateTime="(\d{4}-\d{2}-\d{2})"[^>]*>.*?<span>(\d{1,2}:\d{2})</span>.*?'
                     r'<a[^>]*href="([^"]+)"[^>]*>\s*<h3[^>]*>(.*?)</h3>', re.S)
    return [{"title": clean(t), "start": iso(datetime.fromisoformat(f"{d}T{h.zfill(5)}")), "url": urllib.parse.urljoin(v["url"], u),
             "kind": "Concert"} for d, h, u, t in pat.findall(page)]


def s_debalie(v):
    out = []
    for pg in (1, 2, 3):
        try:
            items = json.loads(web.fetch(f"https://debalie.nl/wp-json/wp/v2/vo-programme?per_page=100&page={pg}"))
        except urllib.error.HTTPError as e:
            if e.code == 400:  # voorbij de laatste pagina
                break
            raise
        for it in items:
            vo = it.get("vo") or {}
            d = (vo.get("date_raw") or "")[:10]
            if d:
                t = (vo.get("time_raw") or "00:00")[:5]
                out.append({"title": clean(it["title"]["rendered"]), "start": iso(datetime.fromisoformat(f"{d}T{t}")),
                            "url": it.get("link")})
        if len(items) < 100:
            break
    return out


def s_tolhuistuin(v):
    page = web.fetch(v["url"])
    m = re.search(r":all-items='(\[.*?\])'", page, re.S)
    out = []
    for it in json.loads(html.unescape(m.group(1))):
        start = datetime.strptime(it["eventStartDate"], "%Y/%m/%d %H:%M:%S")
        end = datetime.strptime(it["eventEndDate"], "%Y/%m/%d %H:%M:%S") if it.get("eventEndDate") else None
        out.append({"title": clean(it["title"]), "start": iso(start), "end": iso(end) if end else None,
                    "url": it.get("url"), "price": 0.0 if it.get("freeEvent") else it.get("ticketPrice"),
                    "kind": (it.get("eventType") or {}).get("label"), "soldOut": bool(it.get("soldOut")),
                    "img": image_of((it.get("headerImages") or [{}])[0].get("url")), "desc": short(it.get("description"))})
    return out


def s_anita(v):
    page = web.fetch(v["url"])
    out = []
    for art in re.findall(r"<article\b.*?</article>", page, re.S):
        url = re.search(r'<a href="([^"]+)"[^>]*w-grid-item-anchor', art)
        title = re.search(r"<h2[^>]*post_title[^>]*>(.*?)</h2>", art, re.S)
        day = re.search(r'yearless_date[^"]*"><span[^>]*>(\d{1,2}) (\w+)</span>', art)
        hhmm = re.search(r'agenda_time_start[^"]*"><span[^>]*>(\d{1,2}:\d{2})</span>', art)
        if url and title and day:
            out.append({"title": clean(title.group(1)), "url": url.group(1), "allDay": not hhmm,
                        "start": iso(yearless(day.group(1), day.group(2), hhmm.group(1) if hhmm else None))})
    return out


def s_pllek(v):
    page = web.fetch(v["url"])
    out = []
    anchors = list(re.finditer(r'<a href="(https://pllek\.nl/[^"]+)" aria-label="([^"]+)"', page))
    for i, a in enumerate(anchors):
        chunk = page[a.end(): anchors[i + 1].start() if i + 1 < len(anchors) else a.end() + 8000]
        d = re.search(r">\s*(?:ma|di|wo|do|vr|za|zo)\s+(\d{1,2})\s+([a-z]{3})\s*<", chunk, re.I)
        t = re.search(r">\s*(\d{1,2}:\d{2})\s*<", chunk)
        if d:
            out.append({"title": clean(a.group(2)), "url": a.group(1), "allDay": not t,
                        "start": iso(yearless(d.group(1), d.group(2), t.group(1) if t else None))})
    return out
