# Dichtbij

Wat is er vandaag of dit weekend te doen in Amsterdam? Concerten, theater, film, tentoonstellingen, tours, markten en festivals, op een lijst en een kaart.

Live: https://schalkwijktjerk-tw.github.io/dichtbij/

## Opbouw

```
index.html            de app (statisch, zonder build-stap)
assets/               styles.css en app.js
sw.js, manifest.webmanifest, icons/   installeerbaar als app
events.json           de agenda, gemaakt door de crawler
crawler/              haalt de agenda op (Python, alleen de standaardbibliotheek)
  sources/            een module per soort bron
  data/               bronnenlijst, bekendheidstabel en cache van detailpagina's
  pipeline.py         samenvoegen en events.json schrijven
  categories.py, popularity.py, dedupe.py
tests/                tests zonder netwerk
.github/workflows/    elke nacht ophalen, testen en publiceren
```

## Lokaal draaien

```sh
python -m http.server                    # de app op http://localhost:8000
python -m unittest discover -s tests -t .  # tests
python -m crawler                        # hele agenda ophalen
python -m crawler --only lab111,bimhuis  # alleen deze bronnen
```

Python 3.12 of nieuwer.

## Publiceren

Elke push naar `main` draait de tests en publiceert de site op GitHub Pages. Elke nacht haalt dezelfde workflow eerst de agenda opnieuw op.

## Bron toevoegen

1. Schrijf een functie `s_<naam>(bron)` in de passende module in `crawler/sources/`. Geeft de site niets of een andere opmaak, laat de functie dan een fout geven en geen lege lijst.
2. Voeg een regel toe aan `crawler/data/sources.json` met `"parser": "<naam>"`.
3. Voeg een test toe in `tests/` en controleer met `python -m crawler --only <id>`.

Controleer vooraf robots.txt en de voorwaarden van de site. Gebruik alleen openbare pagina's, sitemaps, feeds en open koppelingen.

## Gegevens

Kaart: OpenFreeMap en OpenStreetMap, met MapLibre GL JS. De evenementen komen van de bronnen die onderaan in de app staan. Bij elk evenement staat een link naar de oorspronkelijke pagina.
