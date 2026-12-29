"""Dezelfde evenementen uit verschillende bronnen samenvoegen."""
import math
import re
from datetime import datetime

from .parsing import meerdaags, norm, plain

ALGEMEEN = set("de het een en the a an and in op van voor met bij of te to at with live concert amsterdam tour show festival avond "
               "oud nieuw nieuwjaar new year years eve nye party feest rondleiding workshop presents presenteert special album release try-out feat ft nl eng".split())


def woorden(title):
    return set(re.findall(r"[a-z0-9]+", plain(title).replace("'", "")))


def hoofdact(title):
    """Eerste naam op de affiche: 'Holly Humberstone + Liang Lawrence' wordt hollyhumberstone."""
    return norm(re.split(r"\s[+|\u2022/]\s|\s(?:w/|ft\.?|feat\.?|support:)\s|\s-\s|\s\u2013\s|: ", title)[0])


def afstand_km(a, b):
    dy = (a["lat"] - b["lat"]) * 111.2
    dx = (a["lon"] - b["lon"]) * 111.2 * math.cos(math.radians(a["lat"]))
    return math.hypot(dx, dy)


def zelfde_naam(a, b):
    """Zelfde plek onder een langere naam: 'P60' en 'Poppodium P60', 'Cinetol' en 'Stichting ... Cinetol'."""
    a, b = (" " + " ".join(re.findall(r"[a-z0-9]+", plain(x))) + " " for x in (a, b))
    return bool(a.strip() and b.strip()) and (a in b or b in a)


def zelfde(a, b):
    """Is dit hetzelfde evenement op dezelfde dag? Bij twijfel nee."""
    ta, tb = norm(a["title"]), norm(b["title"])
    la, lb = meerdaags(a), meerdaags(b)
    if la != lb:
        return False
    if la:
        if a["start"][:10] > b["end"][:10] or b["start"][:10] > a["end"][:10]:
            return False
    elif a["start"][:10] != b["start"][:10]:
        return False
    zelfde_plek = zelfde_naam(a.get("place"), b.get("place"))
    if "film" in (a.get("cat"), b.get("cat")) and not zelfde_plek:
        return False  # dezelfde film in twee bioscopen, ook als die vlak bij elkaar liggen
    d = afstand_km(a, b)
    if ta == tb:
        # Een film draait op een avond in meer bioscopen; iets anders met dezelfde lange titel in de buurt is hetzelfde.
        return zelfde_plek or d < 0.6 or (a["src"] != b["src"] and len(ta) >= 10 and d < 3 and "film" not in (a.get("cat"), b.get("cat")))
    if not (zelfde_plek or d < 0.25):
        return False
    wa, wb = woorden(a["title"]), woorden(b["title"])
    ca, cb = {w for w in wa if w.isdigit()}, {w for w in wb if w.isdigit()}
    if ca and cb and ca != cb:  # deel 3 is niet deel 4
        return False
    if a.get("allDay") or b.get("allDay") or la:
        gap = 0
    else:
        gap = abs(datetime.fromisoformat(a["start"]) - datetime.fromisoformat(b["start"])).total_seconds() / 60
    ka, kb = ({w for w in ws if w not in ALGEMEEN and not w.isdigit()} for ws in (wa, wb))
    if not ka or not kb:
        return False
    if a["src"] == b["src"]:  # binnen een bron alleen bij dezelfde plek en minuut, met alle woorden van de kortste titel
        return zelfde_plek and a["start"] == b["start"] and min(len(ka), len(kb)) >= 2 and (ka <= kb or kb <= ka)
    ha, hb = hoofdact(a["title"]), hoofdact(b["title"])
    if gap <= 210 and (ha == tb or hb == ta) and len(min(ta, tb, key=len)) >= 4:  # de een noemt alleen de hoofdact
        return True
    klein, groot = sorted((ka, kb), key=len)
    if a.get("cat") == b.get("cat") == "theater" and zelfde_plek and klein <= groot and len(klein) >= 2:
        return True  # middag- en avondvoorstelling van hetzelfde stuk
    if gap > 120:
        return False
    samen = len(klein & groot)
    if klein <= groot:
        return len(klein) >= 2 or len(next(iter(klein))) >= 5
    return samen >= 3 and samen / len(klein) >= 0.75


def ontdubbel(events):
    """events staan op volgorde van voorrang (podia eerst). Een dubbele verdwijnt, maar vult ontbrekende velden aan
    en telt mee als extra bron voor de score."""
    per_dag, lang, uniq, weg = {}, [], [], []
    for e in events:
        e["bronnen"] = {e["src"]}
        groep = lang if meerdaags(e) else per_dag.setdefault(e["start"][:10], [])
        kand = [u for u in groep if zelfde(u, e)]
        if not kand:
            groep.append(e)
            uniq.append(e)
            continue
        u = max(kand, key=lambda u: (norm(u["title"]) == norm(e["title"]), len(woorden(u["title"]) & woorden(e["title"]))))
        weg.append((dict(u), e))
        if u["start"][11:16] == "00:00" and not meerdaags(u) and e["start"][11:16] != "00:00":  # de ander weet de begintijd wel
            u["start"], u["end"], u["allDay"] = e["start"], e.get("end"), e.get("allDay")
        u["bronnen"] |= e["bronnen"]
        for k in ("img", "desc", "price"):
            if u.get(k) in (None, "") and e.get(k) not in (None, ""):
                u[k] = e[k]
        if re.search(r"iamsterdam\.com|visitamstelveen\.nl", u.get("url") or ""):  # een podium linkt al naar zichzelf
            for k in ("web", "tickets"):
                if not u.get(k) and e.get(k):
                    u[k] = e[k]
        if u.get("cat") == "overig":  # een podium zonder soort: de categorie van de andere bron is dan beter
            u["cat"] = e.get("cat", "overig")
        u["soldOut"] = bool(u.get("soldOut") or e.get("soldOut"))
        u["tags"] = list(dict.fromkeys((u.get("tags") or []) + (e.get("tags") or [])))
    return uniq, weg
