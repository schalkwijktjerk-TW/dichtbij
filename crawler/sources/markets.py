"""Weekmarkten en bijzondere markten."""
import re
import sys
from datetime import date, timedelta

from .. import parsing, web
from ..config import DAYS_AHEAD
from ..parsing import DAGNAMEN, MAANDEN, clean, fout, iso, nl_datum, short, tijd, yearless

MARKT_DAGEN = 14         # vaste markten hooguit zoveel dagen vooruit, anders vullen ze de lijst


def markt(titel, start, url, **kw):
    return {"title": titel, "start": iso(start), "end": None, "url": url, "kind": "Markt", "cat": "markt", "img": "",
            "desc": "", "price": None, "soldOut": False, "allDay": False, "city": "Amsterdam", **kw}


def pasen(jaar):
    """Eerste paasdag (gregoriaanse computus)."""
    a, b, d = jaar % 19, jaar // 100, jaar % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (d // 4) - h - d % 4) % 7
    m = (a + 11 * h + 22 * k) // 451
    return date(jaar, (h + k - 7 * m + 114) // 31, (h + k - 7 * m + 114) % 31 + 1)


def feestdagen(jaar):
    p = pasen(jaar)
    koning = date(jaar, 4, 27)
    return {"nieuwjaarsdag": date(jaar, 1, 1), "goede vrijdag": p - timedelta(days=2), "tweede paasdag": p + timedelta(days=1),
            "koningsdag": koning - timedelta(days=1) if koning.weekday() == 6 else koning, "bevrijdingsdag": date(jaar, 5, 5),
            "hemelvaartsdag": p + timedelta(days=39), "tweede pinksterdag": p + timedelta(days=50),
            "eerste kerstdag": date(jaar, 12, 25), "tweede kerstdag": date(jaar, 12, 26)}


def s_ijhallen(src):
    """IJ-Hallen: eigen lijst met weekenden ('9 en 10 januari 2027', ook '30 en 31 ...' of '31 januari en 1 februari 2027')."""
    out, blokken = [], re.findall(r'<li class="date"><span>(.*?)</span></li>\s*<li class="time"><span>(.*?)</span></li>', web.haal(src["url"]), re.S)
    for datum, uren in blokken:
        m = re.fullmatch(r"(\d{1,2})(?:\s+([a-z]+))?\s+en\s+(\d{1,2}\s+([a-z]+)\s+(\d{4}))", clean(datum).lower())
        u = re.fullmatch(r"(\d\d:\d\d)\s*-\s*(\d\d:\d\d)", clean(uren))
        if not (m and u):
            fout(src, f"onleesbaar: {clean(datum)!r} {clean(uren)!r}")
        laatste = nl_datum(m.group(3))
        eerste = nl_datum(f"{m.group(1)} {m.group(2) or m.group(4)} {m.group(5)}")
        if eerste > laatste:
            eerste = eerste.replace(year=eerste.year - 1)
        if laatste - eerste != timedelta(days=1):
            fout(src, f"geen aansluitend weekend: {clean(datum)!r}")
        for d in (eerste, laatste):
            out.append(markt("IJ-Hallen vlooienmarkt", tijd(d, u.group(1)), src["url"], end=iso(tijd(d, u.group(2)))))
    if not out:
        fout(src, "geen marktdata")
    return out


def s_sundaymarket(src):
    """Sunday Market: de agenda geeft de links, de pagina van elke editie datum, tijd en plek.

    De datum in de link klopt vaak niet (hergebruikte pagina's); alleen de datum op de pagina telt."""
    kaarten = re.findall(r'<a class="event-card"[^>]*href="(https://www\.sundaymarket\.nl/markt/[^"]+)">(.*?)</a>', web.haal(src["url"]), re.S)
    if not kaarten:
        fout(src, "geen edities in de agenda")
    grens, out, mislukt, bekeken = parsing.nu().date() + timedelta(days=DAYS_AHEAD), [], 0, 0
    for url, kaart in kaarten:
        naam = clean((re.search(r'class="event-name">(.*?)</div>', kaart, re.S) or [0, ""])[1])
        adres = clean((re.search(r'class="event-venue">(.*?)</div>', kaart, re.S) or [0, ""])[1])
        if "Amsterdam" not in adres:  # De Koepel is in Haarlem
            continue
        kort = re.search(r'event-day-big">\s*(\d{1,2})\s*</div>\s*<div>\s*(\w{3})', kaart)
        if not kort:
            fout(src, "kaart zonder datum")
        if yearless(kort.group(1), kort.group(2)).date() > grens:
            break  # de agenda staat op datum
        bekeken += 1
        tekst = clean(re.sub(r"<(script|style)\b.*?</\1>", "", web.haal(url), flags=re.S))
        m = re.search(r"Datum\s+\w+\s+(\d{1,2} [a-z]+ \d{4})\s+Tijd\s+(\d{1,2}:\d\d)\s*\W\s*(\d{1,2}:\d\d)", tekst)
        plek = next((p for k, p in src["plekken"].items() if k.lower() in naam.lower()), None)
        if not m or not plek or nl_datum(m.group(1)).day != int(kort.group(1)):
            print(f"    overgeslagen {url}: datum, tijd of plek ({naam}) onduidelijk", file=sys.stderr)
            mislukt += 1
            continue
        d = nl_datum(m.group(1))
        titel = naam if "market" in naam.lower() else f"Sunday Market {naam}"
        out.append(markt(titel, tijd(d, m.group(2)), url, end=iso(tijd(d, m.group(3))), place=plek["place"], lat=plek["lat"], lon=plek["lon"],
                         price=0.0 if "Gratis toegang" in tekst else None))
    if mislukt and mislukt * 2 >= bekeken:
        fout(src, f"{mislukt} van {bekeken} edities onleesbaar")
    return out


def s_puremarkt(src):
    """Pure Markt: jaaragenda in gewone tekst, onder kopjes met het jaartal. Buiten het seizoen ligt alles in de toekomst."""
    tekst = web.haal(src["url"])
    out, jaar, voorlopig = [], None, False
    pat = r"<h2[^>]*>(.*?)</h2>|(?:Paas\s+)?(\w+dag)\s+(\d{1,2})\s+([a-z]+)\s+(\d{1,2})-(\d{1,2})\s+uur\s*<a[^>]*href=\"([^\"]+)\"[^>]*>(.*?)</a>"
    for m in re.finditer(pat, tekst.replace("&nbsp;", " "), re.S | re.I):
        if m.group(1) is not None:
            kop = re.search(r"agenda (\d{4})", clean(m.group(1)).lower())
            if kop:
                jaar, voorlopig = int(kop.group(1)), "voorlopig" in m.group(1).lower()
            continue
        plek = src["plekken"].get(clean(m.group(8)))
        if not jaar or m.group(4).lower() not in MAANDEN:
            fout(src, f"onleesbare regel {clean(m.group(0))!r}")
        if not plek:  # een locatie buiten de regio of een nieuwe locatie: eerst coordinaten toevoegen
            print(f"    Pure Markt: onbekende locatie {clean(m.group(8))!r} overgeslagen", file=sys.stderr)
            continue
        d = date(jaar, MAANDEN[m.group(4).lower()], int(m.group(3)))
        if DAGNAMEN[d.weekday()] != m.group(2).lower():
            fout(src, f"{d} is geen {m.group(2)}")
        out.append(markt(f"Pure Markt {plek['place']}", tijd(d, m.group(5) + ":00"), m.group(7), end=iso(tijd(d, m.group(6) + ":00")),
                         place=plek["place"], lat=plek["lat"], lon=plek["lon"], city=plek.get("city", "Amsterdam"),
                         desc="Voorlopige datum volgens de organisatie; kijk vooraf op de site." if voorlopig else ""))
    if not out:
        fout(src, "geen marktdata")
    return out


def s_vastemarkten(src):
    """Vaste markten uit de lijst in de bronregel, zonder netwerk. Elke regel heeft een bron-URL en controledatum.

    Op alle feestdagen valt een markt weg, ook als maar één bron zegt dat hij niet doorgaat: liever missen dan fout.
    Na src["max_leeftijd"] dagen zonder nieuwe controle geeft de bron een fout, zodat iemand de tijden naloopt."""
    vandaag, out = parsing.nu().date(), []
    for m in src["markten"]:
        if not m.get("bron", "").startswith("https://") or (vandaag - date.fromisoformat(m["gecontroleerd"])).days > src["max_leeftijd"]:
            raise RuntimeError(f"{m['naam']}: tijden opnieuw controleren op {m.get('bron')} (laatst: {m['gecontroleerd']})")
        for i in range(MARKT_DAGEN + 1):
            d = vandaag + timedelta(days=i)
            if DAGNAMEN[d.weekday()] not in m["dagen"] or d in feestdagen(d.year).values() or d.isoformat() in m.get("niet", []):
                continue
            uren = m.get("tijden")
            out.append(markt(m["naam"], tijd(d, uren[0] if uren else "00:00"), m["bron"], end=iso(tijd(d, uren[1])) if uren else None,
                             allDay=not uren, web=m.get("web"), place=m["plek"], lat=m["lat"], lon=m["lon"], desc=short(m.get("desc")), reeks=52 * len(m["dagen"])))
    if not out:
        raise RuntimeError("geen enkele vaste markt in de komende twee weken")
    return out
