"""De categorie (cat) van een evenement."""
import re

from .parsing import heeft, plain
from .patterns import R_BIOSCOOP, R_CURSUS, R_EXPO, R_FESTIVAL, R_FILM, R_LEZING, R_MARKT, R_MUZIEK, R_THEATER, R_TOUR, R_UITGAAN
from .popularity import stadsevenement


KIND_CAT = {"Concert": "muziek", "Muziek": "muziek", "Voorstelling": "theater", "Theater": "theater", "Film": "film",
            "Expositie": "expo", "Kunst": "expo", "Markt": "markt", "Nachtleven": "uitgaan", "Clubnacht": "uitgaan"}


def cat_of(e):
    """Categorie uit soort, link, bron, locatie, labels en titel. Zonder duidelijke aanwijzing: overig."""
    t, place = plain(e.get("title")), plain(e.get("place"))
    desc, tags, kind, src = plain(e.get("desc")), set(e.get("tags") or []), e.get("kind"), e.get("src")
    hour = -1 if e.get("allDay") else int(e["start"][11:13])
    if heeft(R_BIOSCOOP, place) and not heeft(R_LEZING, t):
        return "film"
    if tags & {"filmevent", "cinema", "filmfestival"} and kind != "Concert":
        return "film"
    if kind in ("Talk", "Lezing", "Workshop", "Eten en drinken", "Sport"):
        return "film" if heeft(R_FILM, t) or "filmavond" in desc else "overig"
    if kind == "Festival":  # bij I amsterdam het pad festivals/events: van alles door elkaar
        if stadsevenement(t):
            return "markt" if heeft(R_MARKT, t) else "festival"
        for cat, pat in (("overig", R_CURSUS), ("film", R_FILM), ("festival", R_FESTIVAL), ("markt", R_MARKT), ("expo", R_EXPO),
                         ("uitgaan", R_UITGAAN), ("tour", R_TOUR), ("theater", R_THEATER), ("muziek", R_MUZIEK)):
            if heeft(pat, t):
                return cat
        if tags & {"musicfestival", "dancemusicfestival", "theatrefestival", "lgbtfestival", "festivals"}:
            return "festival"
        return "overig"
    if kind == "Tour":  # het pad tours bevat ook workshops en losse activiteiten
        if heeft(R_CURSUS, t):
            return "overig"
        return "tour" if heeft(R_TOUR, t) or heeft(r"wandel(ing)? (mee )?met een gids", desc) or tags & {"guidedtours", "canalcruise", "walking"} else "overig"
    if kind == "Voorstelling":
        if heeft(R_FILM, t):
            return "film"
        if heeft(R_LEZING, t) or heeft(R_CURSUS, t) or {"debate", "reading"} <= tags or heeft(r"pakhuis de zwijger", place):
            return "overig"
        if heeft(r"de balie", place) and "theater" not in t:  # daar staan films en debatten onder voorstellingen
            return "film" if heeft(r"\bfilm\b|documentaire|speelfilm|regisseur", desc) else "overig"
        return "theater"
    if kind in KIND_CAT:
        return KIND_CAT[kind]

    # Geen soort bekend: eerst wat de titel zelf zegt.
    if heeft(R_CURSUS, t):
        return "overig"
    if heeft(R_FILM, t):
        return "film"
    if heeft(R_LEZING, t):
        return "overig"
    if heeft(R_MARKT, t):
        return "markt"
    if (heeft(R_TOUR, t) or heeft(r"^wandel mee", desc)) and src not in ("paradiso", "occii", "anita"):  # bij popzalen is een tour een concertreeks
        return "tour"
    if heeft(R_UITGAAN, t):
        return "uitgaan"
    if src in ("paradiso", "melkweg", "occii"):
        if heeft(r"korendagen", t):
            return "festival"
        if heeft(r"poetry|poezie|backstage &|social club", t):
            return "overig"
        return "uitgaan" if hour >= 22 or 0 <= hour < 5 or heeft(r"clubnacht|club night", desc) else "muziek"
    if src == "bimhuis":
        return "muziek"
    if heeft(R_FESTIVAL, t):
        return "festival"
    if heeft(R_EXPO, t) or heeft(r"^(gratis )?(pop-up )?(tentoonstelling|expositie)|unieke tentoonstelling", desc):
        return "expo"
    if src == "debalie":
        return "theater" if "theater" in t else "overig"
    if heeft(R_MUZIEK, t) or heeft(r"concert in |concert\b", desc[:60]):
        return "muziek"
    if heeft(r"^\S+feest in ", desc):
        return "uitgaan"
    if heeft(R_THEATER, t) or heeft(r"theater|schouwburg", place):
        return "theater"
    if src == "anita":
        return "theater" if "nutty anita" in t else "muziek" if " + " in t else "overig"
    return "muziek" if re.fullmatch(r"(poppodium )?p60", place) else "overig"
