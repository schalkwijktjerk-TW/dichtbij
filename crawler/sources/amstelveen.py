"""Visit Amstelveen."""
import re
from datetime import datetime, timedelta

from .. import web
from ..pages import detail
from ..parsing import iso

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
    pages = re.findall(r"<loc>([^<]+)</loc>", web.fetch("https://www.visitamstelveen.nl/nl/sitemap/event.xml"))
    out = []
    for pg in pages:
        for block in re.findall(r"<url>(.*?)</url>", web.fetch(pg), re.S):
            loc = re.search(r"<loc>([^<]+)</loc>", block)
            lm = re.search(r"<lastmod>([^<]+)</lastmod>", block)
            if not loc:
                continue
            e = detail(loc.group(1).strip(), version=lm.group(1) if lm else None)
            if e:
                out += expand_schedule(e)
    return out
