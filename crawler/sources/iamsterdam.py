"""I amsterdam Uitagenda."""
import json
import re
import sys
import urllib.parse
from datetime import datetime, timedelta

from .. import web
from ..config import AMS, CACHE_DAYS, DAYS_AHEAD
from ..pages import detail
from ..parsing import meerdaags, wall, weblink

IAMS_KIND = {"concerten-en-muziek": "Concert", "voorstellingen": "Voorstelling", "tentoonstellingen": "Expositie",
             "festivals": "Festival", "film": "Film", "markten": "Markt", "evenementen": "Evenement",
             "kinderen": "Kinderen", "sport": "Sport", "winkelen": "Markt", "tours": "Tour", "lezingen-en-debatten": "Lezing",
             "attracties-en-bezienswaardigheden": "Activiteit", "eten-en-drinken": "Eten en drinken",
             "nachtleven": "Nachtleven", "workshops": "Workshop"}


# Paden in de Uitagenda die geen evenement zijn maar een plek of dienst. Markten en tours blijven.
IAMS_GEEN_EVENEMENT = ("/eten-en-drinken/", "/winkelen/winkels/", "/overnachten/", "/vervoer/", "/musea-en-galeries/",
                       "/attracties-en-bezienswaardigheden/attracties/",
                       "/attracties-en-bezienswaardigheden/bezienswaardigheden/",
                       "/attracties-en-bezienswaardigheden/parken-en-natuurgebieden/")


PODIUM_KIND = {"Concert", "Voorstelling", "Nachtleven"}


def is_evenementpad(path):
    return not any(p in path for p in IAMS_GEEN_EVENEMENT)


def mist_speeldata(c):
    """Cache-item van I amsterdam van voor de speeldata: alleen iets dat nu of binnenkort meerdaags loopt, vernieuwen.
    Exposities blijven altijd één doorlopend item; die wachten op hun gewone verversing."""
    e = c.get("e")
    if not e or "dates" in e or e.get("kind") == "Expositie" or not meerdaags(e):
        return False
    now = datetime.now(AMS)
    return datetime.fromisoformat(e["end"]) >= now and datetime.fromisoformat(e["start"]) <= now + timedelta(days=DAYS_AHEAD)


def verouderd(c):
    """Cache-item dat eerder opnieuw moet: nog zonder websitelink of zonder speeldata."""
    return bool(c.get("e")) and "web" not in c["e"] or mist_speeldata(c)


def uitagenda_extra(page, url):
    """Speeldata, labels en status uit de ingebedde JSON van een I amsterdam-pagina.

    De JSON staat in stukken in self.__next_f.push(). Alleen het object van het evenement zelf telt (zelfde slug);
    gerelateerde evenementen staan er los naast onder similarEvents.
    dates: per dag [eerste begintijd, laatste eindtijd] in Amsterdamse kloktijd, of None als er geen lijst is."""
    out = {"dates": None, "web": "", "tickets": ""}
    parts = []
    for m in re.finditer(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)', page):
        try:
            parts.append(json.loads(m.group(1)))
        except ValueError:
            pass
    data = "".join(parts)
    slug = urllib.parse.unquote(urllib.parse.urlparse(url).path).strip("/")
    for m in re.finditer(r'"Event":(?=\{)', data):
        try:
            ev, _ = json.JSONDecoder().raw_decode(data, m.end())
        except ValueError:
            continue
        if not str(ev.get("slug") or "").strip("/") == slug:
            continue
        if isinstance(ev.get("eventDates"), list):
            lo = datetime.now(AMS).date() - timedelta(days=1)
            hi = lo + timedelta(days=DAYS_AHEAD + CACHE_DAYS + 2)  # genoeg tot de volgende verversing
            days = {}
            for x in ev["eventDates"]:
                a, b = str((x or {}).get("from") or "")[:16], str((x or {}).get("until") or "")[:16]
                try:
                    d = datetime.fromisoformat(a).date()
                except ValueError:
                    continue
                if lo <= d <= hi:
                    old = days.get(a[:10], [a, b])
                    days[a[:10]] = [min(old[0], a), max(old[1], b)]
            out["dates"] = [days[k] for k in sorted(days)]
        for link in ev.get("urls") or []:  # eigen website en kaartverkoop van de organisator; sociale media niet
            veld = {"Website": "web", "Booking": "tickets"}.get((link or {}).get("type"))
            if veld and not out[veld]:
                out[veld] = weblink(link.get("url"))
        out["tags"] = [t["body"] for t in ev.get("freeTags") or [] if isinstance(t, dict) and t.get("body")]
        if ev.get("soldOut"):
            out["soldOut"] = True
        if ev.get("cancelled"):
            out["cancelled"] = True
        break
    return out


def expand_dates(e):
    """I amsterdam: losse evenementen uit de speeldata, hooguit één per dag (van de eerste begintijd tot de laatste eindtijd).

    Exposities, en andere niet-voorstellingen die op minstens de helft van de dagen open zijn, blijven één item.
    Concerten en voorstellingen worden gesplitst, tenzij ze langer dan 30 dagen vrijwel elke dag lopen."""
    base = {k: v for k, v in e.items() if k != "dates"}
    dates = e.get("dates")
    if dates is None or e.get("kind") == "Expositie":
        return [base]
    if not dates:  # wel een lijst, maar niets binnen de periode
        return [] if meerdaags(e) else [base]
    first, last = (datetime.fromisoformat(d[0]).date() for d in (dates[0], dates[-1]))
    density = len(dates) / ((last - first).days + 1)
    if len(dates) > 1 and ((e.get("kind") not in PODIUM_KIND and density >= 0.5) or (len(dates) > 30 and density > 0.9)):
        return [base]
    out = []
    for a, b in dates:
        whole = a[11:16] == "00:00" and b[11:16] in ("", "00:00", "23:59")
        out.append(dict(base, start=wall(a), end=wall(b) if b > a and not whole else None, allDay=whole, reeks=len(dates)))
    return out


def s_iamsterdam(src):
    """I amsterdam Uitagenda: alle overzichtspagina's (robots.txt staat ?page= toe), dan detailpagina's."""
    base = "https://www.iamsterdam.com"
    first = web.fetch(src["url"])
    last = max([int(n) for n in re.findall(r"[?&]page=(\d+)", first)] or [1])
    links = []
    for pg in range(1, min(last, src.get("max_pages", 400)) + 1):
        page = first if pg == 1 else web.fetch(f"{src['url']}?page={pg}")
        for l in re.findall(r'href="(/uit/agenda/[^"?#]+)"', page):
            if l.count("/") >= 5 and is_evenementpad(l):
                links.append(l)
    links = list(dict.fromkeys(links))
    print(f"    {len(links)} items in de Uitagenda", file=sys.stderr)
    out = []
    for l in links:
        parts = l.split("/")
        kind = IAMS_KIND.get(parts[4] if len(parts) > 4 and parts[4] in IAMS_KIND else parts[3])
        # tijden staan als +00:00 maar zijn Amsterdamse tijd
        e = detail(base + l, wall_clock=True, kind=kind, extra=uitagenda_extra, stale=verouderd)
        if e and not e.get("cancelled"):
            out += expand_dates(e)
    return out
