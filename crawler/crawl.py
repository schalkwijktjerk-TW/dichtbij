"""Haalt evenementen op uit de I amsterdam Uitagenda en de agenda's van podia, en schrijft events.json.

Alleen standaardbibliotheek. Draait elke nacht via GitHub Actions.
Gebruik: python crawler/crawl.py [--max-details N]

Detailpagina's worden onthouden in crawler/cache.json, zodat een nachtelijke run
alleen nieuwe of verouderde pagina's opnieuw ophaalt.
"""
import argparse
import html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

AMS = ZoneInfo("Europe/Amsterdam")
UA = "DichtbijBot/0.2 (+https://github.com/schalkwijktjerk-TW/dichtbij)"
DAYS_AHEAD = 60          # alleen evenementen die binnen zoveel dagen beginnen
DELAY = 1.0              # seconden tussen verzoeken naar dezelfde site
CACHE_DAYS = 7           # detailpagina na zoveel dagen opnieuw ophalen
MONTHS = {"jan": 1, "feb": 2, "mrt": 3, "maa": 3, "mar": 3, "apr": 4, "mei": 5, "may": 5, "jun": 6,
          "jul": 7, "aug": 8, "sep": 9, "okt": 10, "oct": 10, "nov": 11, "dec": 12}
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

_robots, _last = {}, {}
cache = {}
budget = {"details": 600}


# ---------- ophalen ----------

def allowed(url):
    p = urllib.parse.urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            rp.parse(fetch(base + "/robots.txt", check=False).splitlines())
        except Exception:
            rp.parse([])
        _robots[base] = rp
    return _robots[base].can_fetch(UA, url)


def fetch(url, check=True):
    if check and not allowed(url):
        raise PermissionError(f"robots.txt verbiedt {url}")
    host = urllib.parse.urlparse(url).netloc
    wait = DELAY - (time.time() - _last.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    err = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "nl"})
            with urllib.request.urlopen(req, timeout=30) as r:
                _last[host] = time.time()
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            _last[host] = time.time()
            if e.code == 404 and not check:
                return ""
            if e.code < 500 and e.code != 429:
                raise
            err = e
        except Exception as e:  # netwerkfout: opnieuw proberen
            err = e
        time.sleep(3 * (attempt + 1))
    raise err


# ---------- hulpfuncties ----------

def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def iso(dt):
    """datetime naar ISO in Amsterdamse tijd; zonder tijdzone geldt Amsterdamse tijd."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=AMS)
    return dt.astimezone(AMS).isoformat(timespec="minutes")


def wall(s):
    """Tijdstip waarvan de tijdzone niet klopt (Amsterdamse tijd met +00:00): neem de kloktijd over."""
    return iso(datetime.fromisoformat(s[:19]))


def yearless(day, mon, hhmm=None):
    """'28 Dec' zonder jaartal: kies het jaar waarin die datum niet ver in het verleden ligt."""
    m = MONTHS[mon.lower()[:3]]
    today = date.today()
    d = date(today.year, m, int(day))
    if d < today - timedelta(days=60):
        d = d.replace(year=today.year + 1)
    h, mi = (int(x) for x in hhmm.split(":")) if hhmm else (0, 0)
    return datetime(d.year, d.month, d.day, h, mi, tzinfo=AMS)


def jsonld(page):
    """Alle schema.org-objecten uit de JSON-LD van een pagina."""
    out = []
    for m in re.finditer(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', page, re.S | re.I):
        try:
            data = json.loads(m.group(1).strip())
        except ValueError:
            continue
        stack = [data]
        while stack:
            x = stack.pop()
            if isinstance(x, list):
                stack += x
            elif isinstance(x, dict):
                out.append(x)
                stack += [v for k, v in x.items() if k != "location" and isinstance(v, (list, dict))]
    return out


def is_event(x):
    t = x.get("@type")
    t = t if isinstance(t, list) else [t]
    return any(isinstance(i, str) and i.endswith("Event") for i in t)


def price_of(offers):
    offers = offers if isinstance(offers, list) else [offers] if offers else []
    prices = []
    for o in offers:
        try:
            prices.append(float(str(o.get("price")).replace(",", ".")))
        except (ValueError, AttributeError):
            pass
    return min(prices) if prices else None


def image_of(img):
    img = img[0] if isinstance(img, list) and img else img
    if isinstance(img, dict):
        img = img.get("url")
    return img if isinstance(img, str) and img.startswith("https://") else ""


def short(s, n=200):
    s = clean(s)
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "..."


def sold_out(offers):
    offers = offers if isinstance(offers, list) else [offers] if offers else []
    return any("SoldOut" in str((o or {}).get("availability", "")) for o in offers if isinstance(o, dict))


def place_of(e):
    loc = e.get("location") or {}
    loc = loc[0] if isinstance(loc, list) and loc else loc
    if not isinstance(loc, dict):
        return {}
    geo = loc.get("geo") or {}
    addr = loc.get("address") or {}
    out = {"place": clean(loc.get("name"))}
    try:
        out["lat"], out["lon"] = round(float(geo["latitude"]), 5), round(float(geo["longitude"]), 5)
    except (KeyError, TypeError, ValueError):
        pass
    if isinstance(addr, dict) and addr.get("addressLocality"):
        out["city"] = clean(addr["addressLocality"])
    return out


def detail(url, version=None, wall_clock=False, kind=None):
    """Event van één detailpagina, via de cache. version (bijv. lastmod) forceert opnieuw ophalen bij wijziging."""
    now = time.time()
    c = cache.get(url)
    # Oudere cache-items zonder foto-veld worden één keer opnieuw opgehaald.
    fresh = c and c.get("v") == version and now - c.get("t", 0) < CACHE_DAYS * 86400 and (c.get("e") is None or "img" in c["e"])
    if fresh:
        return c.get("e")
    if budget["details"] <= 0:
        return c.get("e") if c else None
    budget["details"] -= 1
    try:
        objs = jsonld(fetch(url))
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
        break
    cache[url] = {"t": now, "v": version, "e": ev}
    return ev


def sitemap_urls(index_url, pattern, files=3):
    """URL's met lastmod uit de eerste sitemapbestanden die bij pattern horen."""
    idx = fetch(index_url)
    subs = [u for u in re.findall(r"<loc>([^<]+)</loc>", idx) if re.search(pattern, u)][:files]
    out = []
    for s in subs or [index_url]:
        xml = fetch(s) if subs else idx
        for block in re.findall(r"<url>(.*?)</url>", xml, re.S):
            loc = re.search(r"<loc>([^<]+)</loc>", block)
            lm = re.search(r"<lastmod>([^<]+)</lastmod>", block)
            if loc:
                out.append((loc.group(1).strip(), lm.group(1).strip() if lm else None))
    return out


# ---------- bronnen ----------

IAMS_KIND = {"concerten-en-muziek": "Concert", "voorstellingen": "Voorstelling", "tentoonstellingen": "Expositie",
             "festivals": "Festival", "film": "Film", "markten": "Markt", "evenementen": "Evenement",
             "kinderen": "Kinderen", "sport": "Sport", "tours": "Tour", "lezingen-en-debatten": "Lezing",
             "attracties-en-bezienswaardigheden": "Activiteit", "eten-en-drinken": "Eten en drinken",
             "nachtleven": "Nachtleven", "workshops": "Workshop"}


def s_iamsterdam(src):
    """I amsterdam Uitagenda: alle overzichtspagina's (robots.txt staat ?page= toe), dan detailpagina's."""
    base = "https://www.iamsterdam.com"
    first = fetch(src["url"])
    last = max([int(n) for n in re.findall(r"[?&]page=(\d+)", first)] or [1])
    links = []
    for pg in range(1, min(last, src.get("max_pages", 400)) + 1):
        page = first if pg == 1 else fetch(f"{src['url']}?page={pg}")
        for l in re.findall(r'href="(/uit/agenda/[^"?#]+)"', page):
            if l.count("/") >= 5:
                links.append(l)
    links = list(dict.fromkeys(links))
    print(f"    {len(links)} items in de Uitagenda", file=sys.stderr)
    out = []
    for l in links:
        parts = l.split("/")
        kind = IAMS_KIND.get(parts[4] if len(parts) > 4 and parts[4] in IAMS_KIND else parts[3])
        e = detail(base + l, wall_clock=True, kind=kind)  # tijden staan als +00:00 maar zijn Amsterdamse tijd
        if e:
            out.append(e)
    return out


def s_paradiso(v):
    # De homepage toont de eerstvolgende shows; de sitemap begint bij de nieuwst aangekondigde.
    home = fetch(v["url"])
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
    page = fetch(v["url"])
    links = dict.fromkeys(re.findall(r'href="(https://occii\.org/events/[^"#?]+)"', page))
    return [e for e in (detail(u) for u in links) if e]


def s_melkweg(v):
    page = fetch(v["url"])
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
    if not m:
        title = re.search(r"<title[^>]*>(.*?)</title>", page, re.S)
        raise RuntimeError(f"geen agenda-data in de pagina ({len(page)} tekens, titel: {clean(title.group(1)) if title else '?'}): "
                           + clean(page[:200]))
    data = json.loads(m.group(1))
    out = []

    def walk(x):
        if isinstance(x, dict):
            if "startDate" in x and "name" in x and "url" in x:
                if not (x.get("isCancelled") or x.get("isPrivateEvent")):
                    out.append({"title": clean(x["name"]), "start": iso(datetime.fromisoformat(x.get("startTime") or x["startDate"])),
                                "end": iso(datetime.fromisoformat(x["endDate"])) if x.get("endDate") else None,
                                "url": urllib.parse.urljoin(v["url"], x["url"]), "kind": x.get("profile"),
                                "soldOut": bool(x.get("isSoldOut")),
                                "img": image_of(((x.get("media") or {}).get("featuredImage") or [{}])[0].get("filename"))})
                return
            for val in x.values():
                walk(val)
        elif isinstance(x, list):
            for val in x:
                walk(val)
    walk(data)
    return out


def s_bimhuis(v):
    page = fetch(v["url"])
    pat = re.compile(r'<time[^>]*dateTime="(\d{4}-\d{2}-\d{2})"[^>]*>.*?<span>(\d{1,2}:\d{2})</span>.*?'
                     r'<a[^>]*href="([^"]+)"[^>]*>\s*<h3[^>]*>(.*?)</h3>', re.S)
    return [{"title": clean(t), "start": iso(datetime.fromisoformat(f"{d}T{h.zfill(5)}")), "url": urllib.parse.urljoin(v["url"], u),
             "kind": "Concert"} for d, h, u, t in pat.findall(page)]


def s_debalie(v):
    out = []
    for pg in (1, 2, 3):
        try:
            items = json.loads(fetch(f"https://debalie.nl/wp-json/wp/v2/vo-programme?per_page=100&page={pg}"))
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
    page = fetch(v["url"])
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
    page = fetch(v["url"])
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
    page = fetch(v["url"])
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


def expand_schedule(e):
    """Visit Amstelveen: startDate/endDate zijn de publicatieperiode, de echte speeldata staan in eventSchedule."""
    base = {k: v for k, v in e.items() if k != "sched"}
    occ = []
    for st, _en in e.get("sched") or []:
        try:
            d = datetime.fromisoformat(st[:19])
        except ValueError:
            continue
        occ.append((d, len(st) > 10 and st[11:16] != "00:00"))
    if not occ:
        s, en = datetime.fromisoformat(e["start"]), datetime.fromisoformat(e["end"]) if e.get("end") else None
        return [base] if en is None or en - s <= timedelta(days=2) else []
    occ.sort()
    if len(occ) > 8:  # bijvoorbeeld een expositie die elke dag open is: één doorlopend item
        return [dict(base, start=iso(occ[0][0]), end=iso(occ[-1][0].replace(hour=23, minute=59)), allDay=True)]
    return [dict(base, start=iso(d), end=None, allDay=not timed) for d, timed in occ]


def s_visitamstelveen(src):
    """Officiële uitagenda van Amstelveen: event-sitemap, dan detailpagina's met JSON-LD."""
    pages = re.findall(r"<loc>([^<]+)</loc>", fetch("https://www.visitamstelveen.nl/nl/sitemap/event.xml"))
    out = []
    for pg in pages:
        for block in re.findall(r"<url>(.*?)</url>", fetch(pg), re.S):
            loc = re.search(r"<loc>([^<]+)</loc>", block)
            lm = re.search(r"<lastmod>([^<]+)</lastmod>", block)
            if not loc:
                continue
            e = detail(loc.group(1).strip(), version=lm.group(1) if lm else None)
            if e:
                out += expand_schedule(e)
    return out


SOURCES = {k[2:]: f for k, f in globals().items() if k.startswith("s_")}


# ---------- samenvoegen ----------

def norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "", s)[:40]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-details", type=int, default=2500, help="maximaal aantal detailpagina's per run")
    ap.add_argument("--only", help="alleen deze bron-id's, komma-gescheiden")
    args = ap.parse_args()
    budget["details"] = args.max_details

    sources = [s for s in json.load(open(os.path.join(HERE, "venues.json"), encoding="utf-8")) if not s.get("disabled")]
    if args.only:
        sources = [s for s in sources if s["id"] in args.only.split(",")]
    out_path = os.path.join(ROOT, "events.json")
    cache_path = os.path.join(HERE, "cache.json")
    try:
        cache.update(json.load(open(cache_path, encoding="utf-8")))
    except (OSError, ValueError):
        pass
    try:
        previous = json.load(open(out_path, encoding="utf-8"))
    except (OSError, ValueError):
        previous = {"events": []}

    now = datetime.now(AMS)
    horizon = now + timedelta(days=DAYS_AHEAD)
    events, status, seen = [], {}, {}
    # Podia eerst: hun gegevens zijn het preciest. Daarna de Uitagenda, zonder dubbele.
    for src in sorted(sources, key=lambda s: s.get("aggregator", False)):
        try:
            got = SOURCES[src["parser"]](src)
            status[src["id"]] = len(got)
        except Exception as ex:
            # Bij een fout houden we de vorige evenementen van deze bron, zodat de kaart niet leeg raakt.
            got = [e for e in previous.get("events", []) if e.get("src") == src["id"]]
            status[src["id"]] = f"fout: {type(ex).__name__}: {ex}"[:200]
        kept = 0
        for e in got:
            e = dict(e)
            if not src.get("aggregator"):
                e.setdefault("place", src["name"])
                e.setdefault("lat", src["lat"])
                e.setdefault("lon", src["lon"])
            if not (e.get("title") and e.get("lat") and e.get("lon")):
                continue
            start = datetime.fromisoformat(e["start"])
            end = datetime.fromisoformat(e["end"]) if e.get("end") else None
            if (end or start + timedelta(hours=24 if e.get("allDay") else 3)) < now or start > horizon:
                continue
            key = (norm(e["title"]), e["start"][:10])
            if key in seen:
                continue
            seen[key] = True
            e["src"] = src["id"]
            events.append({k: v for k, v in e.items() if v not in (None, False, "") and k != "sched"})
            kept += 1
        print(f"{src['name']}: {status[src['id']]} (bewaard: {kept})", file=sys.stderr)

    if args.only:  # bronnen die niet draaiden: vorige gegevens houden
        ran = {s["id"] for s in sources}
        events += [e for e in previous.get("events", []) if e.get("src") not in ran]
        status.update({k: v for k, v in previous.get("status", {}).items() if k not in ran})
        sources = [s for s in json.load(open(os.path.join(HERE, "venues.json"), encoding="utf-8")) if not s.get("disabled")]
        events = [e for e in events if e.get("src") in {x["id"] for x in sources}]
        status = {k: v for k, v in status.items() if k in {x["id"] for x in sources}}
    # Laatste ontdubbeling over alle bronnen: podia gaan voor de Uitagenda.
    agg = {s["id"] for s in sources if s.get("aggregator")}
    events.sort(key=lambda e: e.get("src") in agg)
    uniq, keys = [], set()
    for e in events:
        k = (norm(e["title"]), e["start"][:10])
        if k not in keys:
            keys.add(k)
            uniq.append(e)
    events = uniq
    events.sort(key=lambda e: e["start"])
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"generated": now.isoformat(timespec="minutes"), "status": status,
                   "sources": [{"id": s["id"], "name": s["name"], "url": s["url"]} for s in sources],
                   "events": events}, f, ensure_ascii=False, separators=(",", ":"))
    # Cache: alleen pagina's die we het afgelopen half jaar zagen.
    cutoff = time.time() - 180 * 86400
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump({u: c for u, c in cache.items() if c.get("t", 0) > cutoff}, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(events)} evenementen geschreven, nog {budget['details']} detailpagina's over in het budget", file=sys.stderr)


if __name__ == "__main__":
    main()
