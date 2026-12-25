# Dichtbij

Kaart met wereldbol: je ziet je eigen locatie en als je inzoomt evenementen, restaurants, musea en bezienswaardigheden in de buurt.

Live: https://schalkwijktjerk-tw.github.io/dichtbij/

## Bronnen

- **Evenementen:** de I amsterdam Uitagenda plus agenda's van podia, elke nacht opgehaald door `crawler/crawl.py` en opgeslagen in `events.json`. Dubbele evenementen worden samengevoegd.
- **Plekken:** OpenStreetMap via de Overpass API (geen beoordelingen).
- **Extra evenementen (optioneel):** Ticketmaster Discovery API, met je eigen gratis key die je in de app plakt.
- **Kaart:** OpenFreeMap met MapLibre GL JS.

## Hoe het werkt

1. `crawler/venues.json` bevat de podia met coördinaten en welke uitleesregel (parser) bij elke site hoort.
2. GitHub Actions (`.github/workflows/site.yml`) draait elke nacht de crawler, slaat `events.json` op en publiceert de site op GitHub Pages.
3. De app (`index.html`) laadt `events.json` en toont per podium de evenementen op de kaart.

De crawler respecteert robots.txt, wacht 1 seconde tussen verzoeken per site en houdt bij een fout de vorige gegevens van die bron. `crawler/cache.json` onthoudt detailpagina's een week, zodat een nachtelijke run alleen nieuwe pagina's ophaalt.

Zie `CLAUDE.md` voor de achtergrond en gemaakte keuzes.

## Podium toevoegen

1. Voeg een regel toe aan `crawler/venues.json`.
2. Gebruikt de site schema.org-evenementen op de detailpagina's, dan kan een parser zoals `p_occii` met `from_detail_pages` volstaan. Anders schrijf je een eigen `p_<naam>` functie in `crawler/crawl.py`.
3. Test lokaal: `python crawler/crawl.py`.
