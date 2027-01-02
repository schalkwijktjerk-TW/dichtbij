# Dichtbij: projectcontext

Lees dit eerst. Dit bestand vat samen wat er besloten en gebouwd is, zodat elke sessie verder kan waar de vorige stopte.

## Het concept

Je bent in Amsterdam en denkt: wat is er dit weekend of vandaag te doen? Dichtbij zet alle tijdgebonden dingen op een lijst en een kaart: evenementen (groot en klein), concerten, theater, film, tentoonstellingen, stadswandelingen, markten en festivals.

Uitgangspunten:
- Alleen dingen om te doen. Restaurants, cafés en parken zijn bewust uit de app: daarin onderscheiden we ons niet.
- Populaire evenementen drijven boven, maar kleine lokale evenementen blijven goed vindbaar: die zijn het onderscheidende deel.
- Eerst één stad (Amsterdam) echt compleet, dan pas uitbreiden.

## Hoe het nu werkt

### App (`index.html`, `assets/`)
- Statisch, zonder build-stap. MapLibre GL JS 5.24.0 met OpenFreeMap-tegels. Alle gedrag staat in `assets/app.js`, de stijl in `assets/styles.css`.
- Onderbalk met Ontdekken, Kaart en Bewaard. Vanaf 900px lijst links en kaart rechts; de lijst is standaard 36% van het scherm (420 tot 640px) en met de muis breder of smaller te slepen aan de rand (`#resizer`, onthouden als `side`, dubbelklik zet terug).
- Bovenaan: plaatsknop (`#loc`), taalknop (`#langbtn`) en zoeken. Daaronder één filterbalk (`#bar`) met keuzemenu's Wanneer, Categorie en Voor wie (werking naar voorbeeld van ticketapps, eigen uiterlijk). Links verschijnt "Wis filters" zodra er iets anders dan de start gekozen is; dat zet terug naar vandaag, alles, iedereen en laat de plaats staan. Menu's: één `#menu`-element, `openMenu(id, knop)`, inhoud uit `menuHtml()`.
- Start: vandaag, alle soorten, iedereen; zonder gedeelde locatie Amsterdam centrum (vragenlijst januari 2027). Keuzes van dezelfde dag blijven bewaard (`keuze`).
- Wanneer: Vandaag, Morgen, Dit weekend, 2 weken, Alle data, en "Kies een datum": een kalender (`#datesheet`) voor één dag of van t/m (`when = 'date'`, `dates = {from, to}`).
- Plaatsmenu: Mijn locatie, Kies op de kaart (vizier en "Hier kijken"), de plaatsen uit `PLACES` met minstens 3 evenementen binnen 4 km, en zoeken. Grote steden zonder evenementen tonen "Nog geen agenda"; een onbekende plaats zoekt via OpenStreetMap.
- Volgorde onder Alles: Populair, Tentoonstellingen, agenda per dag (op tijd of populariteit), Klein en bijzonder, In de bioscoop, doorlopend.
- Dezelfde film op een dag is één regel met de bioscopen in het detail.
- Deellinks `#e/<code>`: hash van URL en datum; oude links blijven werken.
- Knoppen in het detail (`outLinks()`): eerst kaartverkoop (`tickets`) en eigen website (`web`) van het evenement, de agenda waar we het vonden alleen als klein bronregeltje (geen knop, dat lijkt op sponsoring). `url` blijft de sleutel voor delen en ontdubbelen.
- Talen: Nederlands en Engels volledig; Duits, Frans, Spaans, Italiaans, Portugees, Pools, Turks en Chinees voor knoppen en menu's (`MORE` in `assets/i18n.js`), de rest valt terug op Engels. Alle teksten lopen via `t('sleutel', ...)`; vaste teksten in `index.html` hebben `data-i18n`, `data-i18n-ph` of `data-i18n-aria`. Taal volgt de telefoon (Nederlands als die ergens `nl` noemt, anders de eerste taal die we hebben, anders Engels), te wisselen met de taalknop; keuze in localStorage (`lang`). Titels en beschrijvingen van evenementen worden niet vertaald. Nieuwe tekst: minstens in Nederlands en Engels, en in de andere talen als het een knop of menu is.
- PWA: `manifest.webmanifest`, `sw.js` (verhoog `VERSION` bij wijzigingen aan de app).
- Snelheid: de service worker geeft eerst de bewaarde versie (app en agenda) en haalt ondertussen de nieuwste op. Is `events.json` veranderd (ETag), dan stuurt hij een bericht en laadt de app de agenda stil opnieuw in (`loadAgenda(true)`), met behoud van de scrollpositie. Een nieuwe app-versie installeert zich op de achtergrond en de pagina herlaadt dan één keer. `index.html` laadt `events.json` vooraf (preload) en het lettertype zonder te blokkeren. Datumopmaak gaat via vaste `Intl.DateTimeFormat`-objecten (`fmt()`), knoppenbalken worden alleen opnieuw getekend als ze veranderen (`setHtml()`).
- Online staat een kleine agenda: bij het publiceren splitst `python -m crawler.site _site` het volledige `events.json` in `events.json` zonder `desc`, `web` en `tickets` (met `split: true` en `d: 1` als er een beschrijving is) en `details.json` (per evenement op dezelfde plek, met `generated` als controle). De app haalt `details.json` op de achtergrond op (`loadDetails()`) en vult een open detail daarna aan. In de repository en lokaal blijft `events.json` volledig; de app werkt met beide.
- Op de telefoon ligt de kaart onder de lijst: `updateMap()` doet pas iets als de kaart in beeld komt (`mapVisible()`).
- Wie ver van elke agenda is (meer dan 30 km), krijgt de dichtstbijzijnde plaats met evenementen (`nearestAgenda()`). Een nieuwe app-versie herlaadt de pagina één keer (`controllerchange`), zodat je hem meteen ziet.
- Kaart: elke plek is een rondje in de kleur van de soort met het icoon uit de lijst (`markerImages()`, laag `pts`); meer soorten op één plek is een rode kalender, een getal rechtsboven telt de evenementen. Clusters vallen vanaf zoom 14 uiteen. Naar de kaart gaan centreert op de gekozen plaats als die veranderd is. Je eigen locatie is een blauwe stip als je die deelt.
- In het detail staat de bron klein onderaan. "Populair" staat ook binnen een soort (vanaf 4 evenementen).

### Crawler (`crawler/`, draaien met `python -m crawler`)
- Alleen de Python-standaardbibliotheek. Bronnen staan in `crawler/data/sources.json`, parsers per soort in `crawler/sources/`.
- `events.json`: per evenement onder meer `cat` (muziek, theater, film, expo, tour, markt, festival, uitgaan, overig) en `pop` (0 t/m 100).
- `pop` is een schatting uit controleerbare signalen (`popularity.py`) en een handmatige tabel (`data/popularity.json`). Nieuwe grote evenementen daar toevoegen. Geen bezoekerscijfers.
- Grote zalen lezen we rechtstreeks (`crawler/sources/zalen.py`): Concertgebouw, Stadsschouwburg (ITA), DeLaMar en Meervaart. Buiten Amsterdam (januari 2027, start voor de tien grootste steden): Paard (Den Haag), 013 (Tilburg), SPOT (Groningen), Doornroosje (Nijmegen) en Effenaar (Eindhoven), via de algemene parser `ldlijst` (agendapagina of nieuwste sitemap, schema.org per evenementpagina; instellingen `match`, `sitemap`, `files`, `max`, `klok`, `city`, `kind` in `sources.json`). Bewust niet via stadsagenda's zoals Uit in Utrecht: dat zou de afhankelijkheid van I amsterdam per stad herhalen. Bij dubbele evenementen wint de zaal, zodat we steeds minder van I amsterdam afhangen. Doel: zoveel mogelijk evenementen bij de bron halen, zodat I amsterdam uiteindelijk uit kan.
- Hoofdbron is nog de I amsterdam Uitagenda (robots.txt staat `?page=` toe). Tijden staan als `+00:00` maar zijn Amsterdamse kloktijd; `wall()` corrigeert dat. Losse speeldata komen uit de ingebedde JSON van de detailpagina.
- Visit Amstelveen: `startDate`/`endDate` zijn de publicatieperiode; de echte data staan in `eventSchedule`.
- Film: hooguit één item per film per bioscoop per dag, 14 dagen vooruit.
- Vaste markten staan in `sources.json` met bron-URL en controledatum; na 200 dagen geeft de bron bewust een fout. Op feestdagen vallen ze weg.
- Een bron die faalt of ineens niets vindt, houdt zijn vorige evenementen. De run wordt rood (job `alert`) en GitHub mailt de eigenaar. Handmatig per bron: Actions, Run workflow.
- Respecteert robots.txt (ook Crawl-delay bij de filmtheaters en markten), minstens 1 seconde per site, User-Agent `DichtbijBot`.

### Publiceren
`.github/workflows/site.yml` draait bij elke push de tests en publiceert alleen de sitebestanden. Elke nacht haalt hij eerst de agenda op en commit `events.json` en `crawler/data/cache.json`. Het opslaan gebeurt altijd bovenop de nieuwste `main`, zodat ook een herhaalde run (Re-run) of een push tijdens de run niet meer botst.

Lokaal: `python -m http.server` voor de app (niet via file://), `python -m unittest discover -s tests -t .` voor de tests.

## Bewuste keuzes

- Samenwerken: het werk van beide oprichters is uitgangspunt. Niets van elkaar verwijderen of terugdraaien zonder overleg; bouw voort op de laatste versie (eerst `git pull`).
- De app is meertalig met automatische taalkeuze op basis van de telefoon. Nederlands en Engels altijd volledig; nieuwe teksten minstens in die twee talen toevoegen in `assets/i18n.js`.

- Geen interne API's van sites gebruiken (bijvoorbeeld de GraphQL-koppeling van Paradiso met ingebouwde token). Alleen publieke pagina's, sitemaps en open koppelingen.
- Sites die automatische bezoekers blokkeren (Bitterzoet) laten we weg tot er toestemming is.
- Eye Filmmuseum ontbreekt: films met tientallen voorstellingen vragen een andere aanpak.
- Eventbrite en Facebook-evenementen zijn niet meer via een API op te halen; niet scrapen.
- Claude laten uitlezen (LLM-extractie) is uitgesteld tot er meer dan zo'n 20 losse podia zijn; dan wordt onderhoud van losse parsers duurder dan de API.
- De FilmHallen en The Movies staan niet aan: hun robots.txt weert AI-bots. Eerst om toestemming vragen.
- Melkweg heeft geen eigen parser: melkweg.nl geeft GitHub een lege pagina. Hun evenementen komen via I amsterdam.
- Aalsmeer: geen bruikbare openbare agenda gevonden. Visit Aalsmeer om een feed vragen.
- Theater Bellevue, Frascati, Muziekgebouw aan 't IJ, De Kleine Komedie, Bijlmer Parktheater en Singer Laren weigeren automatische bezoekers (403): eerst toestemming vragen.
- Nationale Opera & Ballet weert ClaudeBot in robots.txt: net als bij De FilmHallen eerst toestemming vragen.
- Carré en Vorstin laden hun speeldata pas in de browser (geen speeldata in de pagina). Niet via hun interne koppeling; eerst om een feed vragen.
- Kriterion staat uit: de site weigert DichtbijBot sinds 30 december 2026 (403). De parser blijft staan; aanzetten zodra Kriterion toestemming geeft. Tot dan komen hun films via I amsterdam.
- Andere steden, nog zonder bron: De Doelen, Ahoy, Amare, Zuiderstrandtheater, Chassé, Parktheater Eindhoven en Stadsschouwburg Nijmegen weigeren automatische bezoekers (403). EKKO en Corrosia weren AI-bots in robots.txt. TivoliVredenburg, WORM, Luxor, Mezz en Theater Kikker tonen de speeldata niet als schema.org; daarvoor is maatwerk nodig. Rotterdam, Utrecht, Almere en Breda hebben daardoor nog geen agenda.
- Spant! staat niet aan: de pagina's tonen ook speeldata van andere voorstellingen, zodat tijden niet goed te koppelen zijn.



## Open punten

- Toestemming of een feed vragen bij I amsterdam (de grootste bron), Eye Filmmuseum, De FilmHallen en The Movies.
- Privacyverklaring en contactadres voor verwijderverzoeken toevoegen.
- Weinig stadswandelingen; markten hebben geen foto.
- Doorlopende items staan elke dag in de app, ook als ze die dag dicht zijn.
- Coördinaten van podia zijn handmatig en kunnen ongeveer 100 m afwijken.
- Een eigen naam en merkcheck: "Dichtbij" is een werknaam.

## Schrijfstijl

Communicatie en teksten in het Nederlands. Gebruik geen lange gedachtestreep (em dash) in tekst of code.
