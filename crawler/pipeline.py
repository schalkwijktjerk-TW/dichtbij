"""Alle bronnen ophalen, samenvoegen en events.json schrijven."""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta

from . import config
from . import sources as parsers
from .categories import cat_of
from .config import AMS, DAYS_AHEAD
from .dedupe import ontdubbel, zelfde_naam
from .pages import budget, cache
from .parsing import norm
from .popularity import geef_scores

INTERN = {"sched", "dates", "tags", "reeks", "bronnen", "cancelled", "pop_vast"}


def resultaat_of_fout(src, got, previous):
    """0 evenementen van een bron die er eerder wel had, is bijna zeker een kapotte parser of een blokkade."""
    was = previous.get("status", {}).get(src["id"])
    had = any(e.get("src") == src["id"] for e in previous.get("events", []))
    if not got and (had or str(was or 0) != "0"):
        raise RuntimeError("0 evenementen, terwijl deze bron er eerder wel had")
    return got


def vorige_van(src, previous):
    """Vorige evenementen van een bron die nu faalt, met behoud van hun score."""
    return [dict(e, pop_vast=e.get("pop")) for e in previous.get("events", []) if e.get("src") == src["id"]]


def verwerk(sources, ruw, now):
    """Van ruwe evenementen per bron naar de lijst voor events.json. Geen netwerk. Geeft ook de verwijderde dubbele."""
    horizon = now + timedelta(days=DAYS_AHEAD)
    # Coordinaten van bekende plekken, voor podia die ook elders programmeren (Paradiso in de Tolhuistuin).
    plekken = {norm(s["name"]): (s["lat"], s["lon"]) for s in sources if s.get("lat")}
    namen = {norm(s["name"]): s["name"] for s in sources if s.get("lat")}
    for got in ruw.values():
        for e in got:
            if e.get("place") and e.get("lat") and e.get("lon"):
                plekken.setdefault(norm(e["place"]), (e["lat"], e["lon"]))
                namen.setdefault(norm(e["place"]), e["place"])

    def zoek_plek(naam):
        if norm(naam) in plekken:
            return plekken[norm(naam)]
        return next((plekken[n] for n in sorted(namen) if zelfde_naam(naam, namen[n])), None)

    events = []
    for src in sorted(sources, key=lambda s: s.get("aggregator", False)):
        # Eenmalige evenementen voor reeksen: bij een dubbele blijft zo de preciezere titel over.
        for e in sorted(ruw.get(src["id"], []), key=lambda e: (e.get("reeks") or 1) > 1):
            e = dict(e, src=src["id"])
            if not src.get("aggregator"):
                e["place"] = e.get("place") or src["name"]
                if not (e.get("lat") and e.get("lon")):
                    e["lat"], e["lon"] = zoek_plek(e["place"]) or (src["lat"], src["lon"])
            if e.get("cancelled") or not (e.get("title") and e.get("lat") and e.get("lon")):
                continue
            start = datetime.fromisoformat(e["start"])
            end = datetime.fromisoformat(e["end"]) if e.get("end") else None
            if (end or start + timedelta(hours=24 if e.get("allDay") else 3)) < now or start > horizon:
                continue
            e["cat"] = e.get("cat") or cat_of(e)
            events.append(e)
    # Podia gaan voor de Uitagenda.
    events, weg = ontdubbel(events)
    geef_scores(events, now)
    events = [{k: v for k, v in e.items() if v not in (None, False, "") and k not in INTERN} for e in events]
    events.sort(key=lambda e: e["start"])
    return events, weg


def schrijf_json(path, data):
    """Atomair schrijven: een lezer ziet het oude of het nieuwe bestand, nooit een half."""
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(path + ".tmp", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-details", type=int, default=2500, help="maximaal aantal detailpagina's per run")
    ap.add_argument("--only", help="alleen deze bron-id's, komma-gescheiden")
    args = ap.parse_args()
    budget["details"] = args.max_details

    sources = [s for s in json.load(open(os.path.join(config.DATA, "sources.json"), encoding="utf-8")) if not s.get("disabled")]
    if args.only:
        sources = [s for s in sources if s["id"] in args.only.split(",")]
    out_path = os.path.join(config.ROOT, "events.json")
    cache_path = os.path.join(config.DATA, "cache.json")
    try:
        cache.update(json.load(open(cache_path, encoding="utf-8")))
    except (OSError, ValueError):
        pass
    try:
        previous = json.load(open(out_path, encoding="utf-8"))
    except (OSError, ValueError):
        previous = {"events": []}

    now = datetime.now(AMS)
    ruw, status = {}, {}
    for src in sources:
        try:
            ruw[src["id"]] = resultaat_of_fout(src, parsers.SOURCES[src["parser"]](src), previous)
            status[src["id"]] = len(ruw[src["id"]])
        except Exception as ex:
            # Bij een fout houden we de vorige evenementen van deze bron, zodat de kaart niet leeg raakt.
            ruw[src["id"]] = vorige_van(src, previous)
            status[src["id"]] = f"fout: {type(ex).__name__}: {ex}"[:200]
        print(f"{src['name']}: {status[src['id']]}", file=sys.stderr)

    if args.only:  # bronnen die niet draaiden: vorige gegevens houden
        sources = [s for s in json.load(open(os.path.join(config.DATA, "sources.json"), encoding="utf-8")) if not s.get("disabled")]
        for src in sources:
            if src["id"] not in ruw:
                ruw[src["id"]] = vorige_van(src, previous)
                status[src["id"]] = previous.get("status", {}).get(src["id"], 0)
    events, weg = verwerk(sources, ruw, now)
    schrijf_json(out_path, {"generated": now.isoformat(timespec="minutes"), "status": status,
                            "sources": [{"id": s["id"], "name": s["name"], "url": s["url"]} for s in sources],
                            "events": events})
    # Cache: alleen pagina's die we het afgelopen half jaar zagen.
    cutoff = time.time() - 180 * 86400
    schrijf_json(cache_path, {u: c for u, c in cache.items() if c.get("t", 0) > cutoff})
    print(f"{len(events)} evenementen geschreven, {len(weg)} dubbele samengevoegd, nog {budget['details']} detailpagina's over in het budget", file=sys.stderr)
