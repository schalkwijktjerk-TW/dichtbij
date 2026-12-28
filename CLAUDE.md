# Dichtbij: projectcontext

Lees dit eerst. Dit bestand vat samen wat er besloten en gebouwd is, zodat elke sessie verder kan waar de vorige stopte.

## Het concept

Je bent in een stad en wilt weten wat er te doen is. Die informatie zit verspreid over losse platforms (Google Maps voor restaurants, Ticketmaster en Fever voor evenementen, Time Out voor tips). Dichtbij zet alles op één kaart rond je eigen locatie: evenementen (groot en klein, zoals Amsterdam Winterparadijs, markten, exposities, concerten in kleine zalen), restaurants, cafés, musea en parken.

Uitgangspunten:
- De kaart is het startpunt, niet een lijst of zoekbalk.
- Kleine lokale evenementen zijn het onderscheidende deel. Grote concerten vind je overal al.
- Eerst één stad (Amsterdam) echt compleet, dan pas uitbreiden.

## Hoe het nu werkt

- `index.html`: de hele app (MapLibre GL JS 5.24.0, OpenFreeMap-tegels). Geen build-stap.
  - Layout (naar voorbeeld van NN/g-advies, Somo en Airbnb): onderbalk met Ontdekken, Kaart en Bewaard. Ontdekken is een lijst met grote fotokaarten per dag binnen de gekozen straal (5 km, automatisch groter als er weinig is), doorlopende items onderaan. Kaart toont stippen met onderin een rij kaarten om opzij te vegen; tik op een stip toont die plek in de rij. Details openen als volledig scherm; de terugknop van de telefoon sluit ze (history.pushState). Locatieknop bovenaan: Mijn locatie, Amsterdam, Amstelveen, Aalsmeer of een andere plaats. Vanaf 900px: lijst links, kaart rechts.
  - Opent direct op de laatst bekende locatie (localStorage), vraagt meteen de echte locatie en toont 5 km rondom.
  - Evenementen komen uit `events.json`, gegroepeerd per locatie. Filter: vandaag, dit weekend, 2 weken (standaard), alles. Doorlopende items (meer dan 2 dagen) staan onderaan de lijst onder "Doorlopend".
  - Plekken (restaurants, cafés, musea, theater, bezienswaardigheden, parken) komen live uit OpenStreetMap via Overpass. Standaard staan alle soorten aan. Ontdekken toont na de eerste dag een rij "In de buurt" (dichtstbijzijnde binnen 1,5 km, afwisselend per soort); die staan ook direct als kleine stippen op de kaart. Vanaf zoomniveau 13 laadt de kaart alle plekken in beeld, met namen vanaf zoom 15,5. Plekken hebben een eigen kaartlaag onder de evenementen.
  - Ontwerpkeuzes (december 2026, op basis van NN/g: lijsten zijn beter scanbaar dan kaarten; Baymard: filters in een eigen laag met toegepaste filters als chips): Ontdekken heeft bovenaan "Uitgelicht" (grote fotokaarten van de eerste dag, om opzij te vegen) en daarna per dag een compacte lijst met foto, tijd (rood) en plek, soort, prijs en afstand. Doorlopende items ingeklapt tot 6. Eén filterrij: knop "Filters" (paneel met Wanneer: Vandaag, Morgen, Dit weekend, Komende 2 weken, Alle data; Voor wie) plus de gekozen doelgroep als wegklikbare chip, daarna de soorten. Zonder foto een getint vlak met een icoon per soort (`IC`, `KIND_IC`, `PLACE_IC`).
  - Filterrij "Wat": Alles, Evenementen, Restaurants, Cafés en bars, Musea, Activiteiten, Theater en film, Parken. Bij een plek-soort toont Ontdekken een lijst van die plekken binnen 2,5 km en de kaart alleen die plekken; de chips voor periode en doelgroep verdwijnen dan.
  - Zoekveld zoekt eerst in de evenementen (titel, locatie, soort), anders een plaats via Nominatim.
  - Knoppen "Mijn buurt" en "Amsterdam". Zijn er rond de locatie te weinig evenementen, dan zoomt de app verder uit tot de dichtstbijzijnde (max 30 km).
  - Filter "Voor wie" (Iedereen, Kinderen en gezin, Uitgaan 18+) wordt afgeleid uit titel, soort en link in `audienceOf()`: de bronnen hebben geen leeftijdsveld.
  - Ticketmaster is bewust uit de app gehaald.
- Deellinks: `#e/<code>` opent het evenement in Dichtbij (`shortId()` = FNV-hash van de URL van het evenement, base36). Delen gebruikt deze link; een verlopen code geeft een melding. Linkvoorbeeld via og-tags (algemeen, want de hash bereikt de server niet).
- Installeerbaar als app (PWA): `manifest.webmanifest`, iconen in `icons/` (gemaakt van een SVG-pin), `sw.js` (eigen bestanden en agenda eerst via netwerk, bibliotheken en lettertypen uit de cache). Op Android verschijnt onder Ontdekken een knop "Installeer Dichtbij als app"; op iPhone via Delen, Zet op beginscherm.
- `crawler/crawl.py`: haalt evenementen op en schrijft `events.json`. Alleen Python-standaardbibliotheek.
  - Bronnen staan in `crawler/venues.json`. Per bron een `s_<parser>` functie.
  - Hoofdbron: I amsterdam Uitagenda (ongeveer 4.300 items, robots.txt staat `?page=` toe). Detailpagina's hebben schema.org Event met coördinaten. Tijden staan als `+00:00` maar zijn Amsterdamse kloktijd; `wall()` corrigeert dat.
  - Visit Amstelveen (officiële uitagenda Amstelveen): event-sitemap, detailpagina's met JSON-LD. startDate/endDate zijn daar de publicatieperiode; de echte speeldata staan in eventSchedule (`expand_schedule()`), meer dan 8 data wordt één doorlopend item.
  - Aalsmeer: geen bruikbare openbare agenda gevonden (december 2026). Visit Aalsmeer laadt de agenda via een interne zoekdienst met eigen sleutel (niet gebruiken); hun event-sitemap heeft alleen oude items; het domein van het Crown Theater is een reclamesite geworden. Plekken in Aalsmeer komen wel uit OpenStreetMap. Volgende stap: Visit Aalsmeer vragen om een feed of toestemming.
  - Bronnen met `"disabled"` in venues.json worden overgeslagen (met de reden erbij). Melkweg staat uit: GitHub krijgt van melkweg.nl een lege pagina; hun evenementen komen via I amsterdam.
  - Faalt een bron 's nachts, dan wordt de run rood (job `alert`) en mailt GitHub de eigenaar. Handmatig draaien kan per bron: Actions, Run workflow, veld "Alleen deze bronnen".
  - Podia: Paradiso (homepage plus sitemap, detailpagina's met JSON-LD), Melkweg (Next.js-data), Bimhuis (HTML), De Balie (WordPress REST), Tolhuistuin (JSON in de pagina), De Nieuwe Anita (HTML), OCCII (JSON-LD), Pllek (HTML).
  - Podia gaan voor de Uitagenda; dubbele evenementen (zelfde genormaliseerde titel en dag) worden overgeslagen.
  - Per evenement ook `img` (eerste foto), `desc` (korte beschrijving) en `soldOut` uit JSON-LD. Cache-items zonder `img` worden één keer opnieuw opgehaald.
  - `crawler/cache.json` onthoudt detailpagina's 7 dagen, zodat een nachtelijke run alleen nieuwe pagina's ophaalt. Maximaal 2500 detailpagina's per run.
  - Respecteert robots.txt, 1 seconde tussen verzoeken per site, eigen User-Agent `DichtbijBot`.
- `.github/workflows/site.yml`: elke nacht crawler draaien, `events.json` en `cache.json` committen, site publiceren op GitHub Pages (Source moet op "GitHub Actions" staan). Bij een push naar `main` alleen publiceren.

Lokaal testen: `python crawler/crawl.py` (opties: `--only paradiso,melkweg` en `--max-details N`). De app lokaal openen via een webserver (`python -m http.server`), niet via file://, omdat `events.json` met fetch geladen wordt.

## Bewuste keuzes

- Geen interne API's van sites gebruiken (bijvoorbeeld de GraphQL-koppeling van Paradiso met ingebouwde token). Alleen publieke pagina's, sitemaps en open koppelingen.
- Sites die automatische bezoekers blokkeren (Bitterzoet) laten we weg tot er toestemming is.
- Eye Filmmuseum ontbreekt: films met tientallen voorstellingen vragen een andere aanpak.
- Eventbrite en Facebook-evenementen zijn niet meer via een API op te halen; niet scrapen.
- Claude laten uitlezen (LLM-extractie) is uitgesteld tot er meer dan zo'n 20 losse podia zijn; dan wordt onderhoud van losse parsers duurder dan de API.

## Open punten

- Coördinaten van podia in `venues.json` zijn handmatig en kunnen ongeveer 100 m afwijken.
- Meer podia en een tweede stad toevoegen.
- Beoordelingen voor restaurants ontbreken (OpenStreetMap heeft die niet; Google Places is betaald).
- Een eigen naam en merkcheck: "Dichtbij" is een werknaam.

## Schrijfstijl

Communicatie en teksten in het Nederlands. Gebruik geen lange gedachtestreep (em dash) in tekst of code.
