"""Haalt de agenda's van podia op en schrijft events.json voor de app.

Alleen standaardbibliotheek. Draait elke nacht via GitHub Actions.
Gebruik: python crawler/crawl.py [uitvoerbestand]
"""
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

AMS = ZoneInfo("Europe/Amsterdam")
UA = "DichtbijBot/0.1 (+https://github.com/schalkwijktjerk-TW/dichtbij)"
DAYS_AHEAD = 90
DELAY = 1.0  # seconden tussen verzoeken naar dezelfde site
MONTHS = {"jan": 1, "feb": 2, "mrt": 3, "maa": 3, "mar": 3, "apr": 4, "mei": 5, "may": 5, "jun": 6,
          "jul": 7, "aug": 8, "sep": 9, "okt": 10, "oct": 10, "nov": 11, "dec": 12}

_robots = {}
_last = {}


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
            if e.code == 404 and not check:
                return ""
            if e.code < 500:
                raise
            err = e
        except Exception as e:  # netwerkfout, opnieuw proberen
            err = e
        time.sleep(2 * (attempt + 1))
    raise err


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def local(dt):
    """datetime (met of zonder tijdzone) naar ISO in Amsterdamse tijd."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=AMS)
    return dt.astimezone(AMS).isoformat(timespec="minutes")


def yearless(day, mon, hhmm=None):
    """'28 Dec' zonder jaartal: kies het eerstvolgende jaar waarin die datum niet ver in het verleden ligt."""
    m = MONTHS[mon.lower()[:3]]
    today = date.today()
    d = date(today.year, m, int(day))
    if d < today - timedelta(days=60):
        d = d.replace(year=today.year + 1)
    h, mi = (int(x) for x in hhmm.split(":")) if hhmm else (0, 0)
    return datetime(d.year, d.month, d.day, h, mi, tzinfo=AMS)


def jsonld_events(page):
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
                t = x.get("@type")
                t = t if isinstance(t, list) else [t]
                if any(isinstance(i, str) and i.endswith("Event") for i in t):
                    out.append(x)
                stack += [v for v in x.values() if isinstance(v, (list, dict))]
    return out


def price_of(offers):
    offers = offers if isinstance(offers, list) else [offers] if offers else []
    prices = []
    for o in offers:
        try:
            prices.append(float(str(o.get("price")).replace(",", ".")))
        except (ValueError, AttributeError):
            pass
    return min(prices) if prices else None


def from_detail_pages(links, limit=80):
    """Leest schema.org Event-gegevens van de detailpagina van elk evenement."""
    out = []
    for url in list(dict.fromkeys(links))[:limit]:
        try:
            evs = jsonld_events(fetch(url))
        except Exception as e:
            print(f"    overgeslagen {url}: {e}", file=sys.stderr)
            continue
        for e in evs[:1]:
            if not e.get("startDate"):
                continue
            out.append({"title": clean(e.get("name")), "start": local(datetime.fromisoformat(e["startDate"])),
                        "end": local(datetime.fromisoformat(e["endDate"])) if e.get("endDate") else None,
                        "url": url, "price": price_of(e.get("offers"))})
    return out


# ---------- parsers per podium ----------

def p_paradiso(v):
    page = fetch(v["url"])
    links = [urllib.parse.urljoin(v["url"], l) for l in re.findall(r'href="(/programma/[\w-]+/\d+)"', page)]
    return from_detail_pages(links)


def p_occii(v):
    page = fetch(v["url"])
    links = re.findall(r'href="(https://occii\.org/events/[^"#?]+)"', page)
    return from_detail_pages(links)


def p_melkweg(v):
    page = fetch(v["url"])
    data = json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S).group(1))
    out = []

    def walk(x):
        if isinstance(x, dict):
            if "startDate" in x and "name" in x and "url" in x:
                if x.get("isCancelled") or x.get("isPrivateEvent"):
                    return
                start = datetime.fromisoformat(x.get("startTime") or x["startDate"])
                end = datetime.fromisoformat(x["endDate"]) if x.get("endDate") else None
                out.append({"title": clean(x["name"]), "start": local(start), "end": local(end) if end else None,
                            "url": urllib.parse.urljoin(v["url"], x["url"]), "kind": x.get("profile"),
                            "soldOut": bool(x.get("isSoldOut"))})
                return
            for val in x.values():
                walk(val)
        elif isinstance(x, list):
            for val in x:
                walk(val)
    walk(data)
    return out


def p_bimhuis(v):
    page = fetch(v["url"])
    out = []
    pat = re.compile(r'<time[^>]*dateTime="(\d{4}-\d{2}-\d{2})"[^>]*>.*?<span>(\d{1,2}:\d{2})</span>.*?'
                     r'<a[^>]*href="([^"]+)"[^>]*>\s*<h3[^>]*>(.*?)</h3>', re.S)
    for d, t, url, title in pat.findall(page):
        out.append({"title": clean(title), "start": local(datetime.fromisoformat(f"{d}T{t.zfill(5)}")),
                    "url": urllib.parse.urljoin(v["url"], url)})
    return out


def p_debalie(v):
    out = []
    for pg in (1, 2, 3):
        api = f"https://debalie.nl/wp-json/wp/v2/vo-programme?per_page=100&page={pg}"
        try:
            items = json.loads(fetch(api))
        except urllib.error.HTTPError as e:
            if e.code == 400:  # voorbij de laatste pagina
                break
            raise
        for it in items:
            vo = it.get("vo") or {}
            d = (vo.get("date_raw") or "")[:10]
            if not d:
                continue
            t = (vo.get("time_raw") or "00:00")[:5]
            # De tijden zijn Amsterdamse tijd, ook al staat er +00:00 bij.
            out.append({"title": clean(it["title"]["rendered"]), "start": local(datetime.fromisoformat(f"{d}T{t}")),
                        "url": it.get("link")})
        if len(items) < 100:
            break
    return out


def p_tolhuistuin(v):
    page = fetch(v["url"])
    m = re.search(r":all-items='(\[.*?\])'", page, re.S)
    out = []
    for it in json.loads(html.unescape(m.group(1))):
        start = datetime.strptime(it["eventStartDate"], "%Y/%m/%d %H:%M:%S")
        end = datetime.strptime(it["eventEndDate"], "%Y/%m/%d %H:%M:%S") if it.get("eventEndDate") else None
        out.append({"title": clean(it["title"]), "start": local(start), "end": local(end) if end else None,
                    "url": it.get("url"), "price": 0.0 if it.get("freeEvent") else it.get("ticketPrice"),
                    "kind": (it.get("eventType") or {}).get("label"), "soldOut": bool(it.get("soldOut"))})
    return out


def p_anita(v):
    page = fetch(v["url"])
    out = []
    for art in re.findall(r"<article\b.*?</article>", page, re.S):
        url = re.search(r'<a href="([^"]+)"[^>]*w-grid-item-anchor', art)
        title = re.search(r"<h2[^>]*post_title[^>]*>(.*?)</h2>", art, re.S)
        day = re.search(r'yearless_date[^"]*"><span[^>]*>(\d{1,2}) (\w+)</span>', art)
        hhmm = re.search(r'agenda_time_start[^"]*"><span[^>]*>(\d{1,2}:\d{2})</span>', art)
        if not (url and title and day):
            continue
        out.append({"title": clean(title.group(1)),
                    "start": local(yearless(day.group(1), day.group(2), hhmm.group(1) if hhmm else None)),
                    "allDay": not hhmm, "url": url.group(1)})
    return out


def p_pllek(v):
    page = fetch(v["url"])
    out = []
    anchors = list(re.finditer(r'<a href="(https://pllek\.nl/[^"]+)" aria-label="([^"]+)"', page))
    for i, a in enumerate(anchors):
        chunk = page[a.end(): anchors[i + 1].start() if i + 1 < len(anchors) else a.end() + 8000]
        d = re.search(r">\s*(?:ma|di|wo|do|vr|za|zo)\s+(\d{1,2})\s+([a-z]{3})\s*<", chunk, re.I)
        t = re.search(r">\s*(\d{1,2}:\d{2})\s*<", chunk)
        if not d:
            continue
        out.append({"title": clean(a.group(2)), "start": local(yearless(d.group(1), d.group(2), t.group(1) if t else None)),
                    "allDay": not t, "url": a.group(1)})
    return out


PARSERS = {k[2:]: f for k, f in globals().items() if k.startswith("p_")}


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "..", "events.json")
    venues = json.load(open(os.path.join(here, "venues.json"), encoding="utf-8"))
    try:
        previous = json.load(open(out_path, encoding="utf-8"))
    except (OSError, ValueError):
        previous = {"events": []}

    now = datetime.now(AMS)
    horizon = now + timedelta(days=DAYS_AHEAD)
    events, status = [], {}
    for v in venues:
        try:
            got = PARSERS[v["parser"]](v)
            status[v["id"]] = len(got)
        except Exception as e:
            # Bij een fout houden we de vorige evenementen van dit podium, zodat de kaart niet leeg raakt.
            got = [e2 for e2 in previous.get("events", []) if e2.get("venue") == v["id"]]
            status[v["id"]] = f"fout: {type(e).__name__}: {e}"[:200]
        seen = set()
        for e in got:
            start = datetime.fromisoformat(e["start"])
            end = datetime.fromisoformat(e["end"]) if e.get("end") else None
            if (end or start + timedelta(hours=24 if e.get("allDay") else 3)) < now or start > horizon or not e.get("title"):
                continue
            key = (e["title"].lower(), e["start"])
            if key in seen:
                continue
            seen.add(key)
            e["venue"] = v["id"]
            events.append({k: val for k, val in e.items() if val not in (None, False, "")})
        print(f"{v['name']}: {status[v['id']]}", file=sys.stderr)

    events.sort(key=lambda e: e["start"])
    result = {
        "generated": now.isoformat(timespec="minutes"),
        "status": status,
        "venues": [{k: v[k] for k in ("id", "name", "lat", "lon", "url")} for v in venues],
        "events": events,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(f"{len(events)} evenementen geschreven naar {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
