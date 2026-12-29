"""Tekst, datums en schema.org-gegevens lezen."""
import html
import json
import re
import unicodedata
from datetime import date, datetime, timedelta

from .config import AMS

MONTHS = {"jan": 1, "feb": 2, "mrt": 3, "maa": 3, "mar": 3, "apr": 4, "mei": 5, "may": 5, "jun": 6,
          "jul": 7, "aug": 8, "sep": 9, "okt": 10, "oct": 10, "nov": 11, "dec": 12}


MAANDEN = {m: i for i, m in enumerate(("januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus",
                                       "september", "oktober", "november", "december"), 1)}


DAGNAMEN = ("maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag")


def nu():
    return datetime.now(AMS)


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "", s)[:40]


def plain(s):
    """Kleine letters zonder accenten."""
    s = unicodedata.normalize("NFKD", (s or "").lower().replace("\u2019", "'"))
    return "".join(c for c in s if not unicodedata.combining(c))


def heeft(pattern, s):
    return re.search(pattern, s) is not None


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


def tijd(d, hhmm):
    h, m = hhmm.replace(".", ":").split(":")
    return datetime(d.year, d.month, d.day, int(h), int(m), tzinfo=AMS)


def nl_datum(s):
    """'3 januari 2027' naar date."""
    m = re.search(r"(\d{1,2})\s+([a-z]+)\s+(\d{4})", s.lower())
    if not m or m.group(2) not in MAANDEN:
        raise ValueError(f"geen datum in {s!r}")
    return date(int(m.group(3)), MAANDEN[m.group(2)], int(m.group(1)))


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


def meerdaags(e):
    """Loopt de opgegeven periode langer dan een avond of nacht?"""
    if not (e.get("start") and e.get("end")):
        return False
    return datetime.fromisoformat(e["end"]) - datetime.fromisoformat(e["start"]) > timedelta(hours=12)


def fout(src, wat):
    raise RuntimeError(f"{src['name']}: {wat}; opmaak veranderd?")


def weblink(u):
    """Een link naar een gewone website (http of https), anders een lege tekst."""
    u = (u or "").strip() if isinstance(u, str) else ""
    return u if re.match(r"https?://[^\s\"'<>]+$", u) else ""
