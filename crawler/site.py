"""Sitebestanden maken uit events.json: een kleine agenda voor lijst en kaart, en de details apart.

De app laadt eerst events.json (zonder beschrijving en links) en haalt details.json op de achtergrond op.
Gebruik: python -m crawler.site <map>   (schrijft <map>/events.json en <map>/details.json)
"""
import json
import os
import sys

from . import config
from .pipeline import schrijf_json

DETAIL = ("desc", "web", "tickets")


def splits(d):
    """Geeft (kleine agenda, details). Details staan per evenement op dezelfde plek als in de agenda."""
    lijst, det = [], []
    for e in d["events"]:
        klein = {k: v for k, v in e.items() if k not in DETAIL}
        if e.get("desc"):
            klein["d"] = 1  # de app weet zo al dat er een beschrijving is
        lijst.append(klein)
        rij = [e.get(k) or "" for k in DETAIL]
        while rij and not rij[-1]:
            rij.pop()
        det.append(rij)
    agenda = {k: v for k, v in d.items() if k != "events"}
    agenda.update(split=True, events=lijst)
    return agenda, {"generated": d.get("generated"), "fields": list(DETAIL), "d": det}


def main():
    doel = sys.argv[1] if len(sys.argv) > 1 else "_site"
    with open(os.path.join(config.ROOT, "events.json"), encoding="utf-8") as f:
        agenda, details = splits(json.load(f))
    schrijf_json(os.path.join(doel, "events.json"), agenda)
    schrijf_json(os.path.join(doel, "details.json"), details)
    print(f"{len(agenda['events'])} evenementen; agenda {os.path.getsize(os.path.join(doel, 'events.json')) // 1024} kB, "
          f"details {os.path.getsize(os.path.join(doel, 'details.json')) // 1024} kB", file=sys.stderr)


if __name__ == "__main__":
    main()
