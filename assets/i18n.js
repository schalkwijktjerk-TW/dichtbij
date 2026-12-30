// Teksten van de app in het Nederlands en Engels. Titels en beschrijvingen van evenementen komen uit de bronnen en worden niet vertaald.
// Een functie krijgt de waarden die in de zin moeten; zie het gebruik in app.js via t('sleutel', ...).
const DICT = {
  nl: {
    locale: 'nl-NL', decimal: ',', nominatim: 'nl',
    // vaste teksten in index.html
    mapLabel: 'Kaart', resizeList: 'Breedte van de lijst aanpassen (dubbelklik: standaard)', chooseLoc: 'Locatie kiezen', searchPh: 'Zoek evenement', searchLabel: 'Zoek een evenement', clearSearch: 'Zoekopdracht wissen',
    whenLabel: 'Wanneer', typeLabel: 'Soort', mapRow: 'Evenementen op de kaart', mainMenu: 'Hoofdmenu', tabFeed: 'Ontdekken', tabMap: 'Kaart', tabSaved: 'Bewaard',
    details: 'Details', locTitle: 'Waar wil je kijken?', myLoc: 'Mijn locatie', otherPlace: 'Andere plaats of adres', choose: 'Kies', forWhomQ: 'Voor wie?', language: 'Taal',
    // periode, doelgroep, soorten
    today: 'Vandaag', tomorrow: 'Morgen', weekend: 'Dit weekend', twoWeeks: 'Komende 2 weken', twoWeeksShort: '2 weken', allDates: 'Alle data',
    everyone: 'Iedereen', kids: 'Kinderen en gezin', kidsShort: 'Kinderen', night: 'Uitgaan 18+', nightShort: '18+',
    period: {today: 'vandaag', tomorrow: 'morgen', weekend: 'dit weekend', '2w': 'komende 2 weken', all: 'binnenkort'},
    cats: {
      muziek: ['Muziek', 'Muziek', 'muziek'], theater: ['Theater', 'Theater', 'theater'], film: ['Film', 'Film', 'films'],
      expo: ['Tentoonstellingen', 'Tentoonstelling', 'tentoonstellingen'], tour: ['Wandelingen en tours', 'Tour', 'wandelingen en tours'],
      markt: ['Markten', 'Markt', 'markten'], festival: ['Festivals', 'Festival', 'festivals'], uitgaan: ['Uitgaan', 'Uitgaan', 'uitgaansavonden']
    },
    all: 'Alles', forWhom: 'Voor wie',
    // tijden
    allDay: 'Hele dag', fromMore: t => `Vanaf ${t}, meer tijden`, started: t => `Al begonnen (${t})`, nowOn: 'Nu bezig', nowUntil: t => `Nu, tot ${t}`,
    nowThrough: d => `Nu, t/m ${d}`, andLater: ' en later', and: ' en ', stillThrough: d => `Nog t/m ${d}`, through: d => `t/m ${d}`, range: (a, b) => `${a} t/m ${b}`,
    todayComma: 'Vandaag, ', tomorrowComma: 'Morgen, ', until: t => ` tot ${t}`, nowAndLater: 'Nu en later', fromTime: t => `vanaf ${t}`,
    // prijs en plaats
    free: 'Gratis', fromPrice: p => `vanaf € ${p}`, soldOut: 'Uitverkocht', inCinemas: n => `Draait in ${n} bioscopen`,
    aroundMe: 'Rond mij', aroundYou: 'rond jou', inPlace: p => `in ${p}`, centre: 'het centrum', farNote: 'Je bent verder weg, daarom zie je Amsterdam.',
    event: ['evenement', 'evenementen'], result: ['resultaat', 'resultaten'],
    within: (n, r, from) => `${n} binnen ${r} km${from ? ' van ' + from : ''}`, fromYou: ' van jou', fromPlace: p => ` vanaf ${p}`,
    // Ontdekken
    install: 'Installeer Dichtbij als app', sources: 'Bronnen: ', updated: d => `; bijgewerkt ${d}`, mapCredit: 'Kaart: OpenFreeMap, © OpenStreetMap-bijdragers.',
    order: 'Volgorde', popular: 'Populair', time: 'Tijd', endingSoon: 'Bijna voorbij',
    forEveryone: 'Voor iedereen', inAmsterdam: 'In Amsterdam', allTypes: p => `Alle soorten ${p}`,
    loading: 'Agenda laden...', loadFail: 'De agenda laden lukte niet', loadFailHelp: 'Controleer je verbinding en probeer het opnieuw.', retry: 'Opnieuw proberen',
    events: 'evenementen', forKids: ' voor kinderen', for18: ' voor 18+', none: (what, period) => `Geen ${what} ${period}`, found: 'gevonden',
    thisExists: 'Dit is er wel:', tryOther: 'Probeer een andere plaats of soort.',
    agendaPerDay: 'Agenda per dag', agendaFor: p => `Agenda ${p}`, moreDays: 'Meer dagen laden', showAllOn: (n, wd) => `Toon alle ${n} op ${wd}`, showAll: n => `Toon alle ${n}`,
    title: (period, where) => `${period} ${where}`, catTitle: (cat, period) => `${cat} ${period}`, askLoc: 'Deel je locatie en zie de afstand',
    popularIn: p => `Populair ${p}`, exhibitions: 'Tentoonstellingen', allN: n => `Alle ${n}`, smallSpecial: 'Klein en bijzonder', inCinema: 'In de bioscoop', allFilms: n => `Alle ${n} films`,
    runsLonger: 'Loopt langer door', notDaily: 'Niet altijd elke dag: kijk vooraf op de site.', overview: 'Overzicht', seeMore: 'Meer zien?',
    resultsAll: s => `${s} in alle data`, loadMore: 'Meer laden', nothingFound: 'Niets gevonden', tryWord: 'Probeer een ander woord, of zoek op zaal.', backOverview: 'Terug naar het overzicht',
    saved: 'Bewaard', savedN: n => `Bewaard (${n})`, nothingSaved: 'Nog niets bewaard', savedHelp: 'Tik op het hartje bij een evenement om het hier terug te vinden.',
    // kaart
    toMyLoc: 'Naar mijn locatie', resetView: 'Terug naar overzicht', zoomIn: 'Zoom in om evenementen te zien', nothingHere: 'Hier is niets, verschuif de kaart', nothingPeriod: 'Niets in deze periode, kies een andere',
    // detail
    close: 'Sluiten', gone: 'Dit evenement is voorbij of staat niet meer in de agenda', municipal: 'het gemeentebesluit',
    tickets: 'Tickets', website: 'Website', moreInfo: 'Meer info en tickets', source: 'Bron: ', checkSite: '. Kijk op de site voor de dagen en tijden.', useMyLoc: 'Gebruik mijn locatie',
    save: 'Bewaar', saveX: x => `Bewaar ${x}`, route: 'Route', onMap: 'Op de kaart', share: 'Delen', pickCinema: d => `Kies je bioscoop, ${d}`, otherDates: 'Andere data en tijden',
    alsoAt: p => `Ook bij ${p}`, thisPlace: 'deze plek', at: p => ` bij ${p}`, copied: 'Link gekopieerd',
    noLoc: 'Locatie niet beschikbaar. Sta locatie toe in je browser of kies een plaats.', notFound: q => `"${q}" niet gevonden`, searchFail: 'Zoeken lukte niet.',
    installed: 'Dichtbij staat op je beginscherm'
  },
  en: {
    locale: 'en-GB', decimal: '.', nominatim: 'en',
    mapLabel: 'Map', resizeList: 'Resize the list (double-click: default)', chooseLoc: 'Choose location', searchPh: 'Search events', searchLabel: 'Search for an event', clearSearch: 'Clear search',
    whenLabel: 'When', typeLabel: 'Type', mapRow: 'Events on the map', mainMenu: 'Main menu', tabFeed: 'Discover', tabMap: 'Map', tabSaved: 'Saved',
    details: 'Details', locTitle: 'Where do you want to look?', myLoc: 'My location', otherPlace: 'Other place or address', choose: 'Go', forWhomQ: 'For whom?', language: 'Language',
    today: 'Today', tomorrow: 'Tomorrow', weekend: 'This weekend', twoWeeks: 'Next 2 weeks', twoWeeksShort: '2 weeks', allDates: 'All dates',
    everyone: 'Everyone', kids: 'Kids and family', kidsShort: 'Kids', night: 'Nightlife 18+', nightShort: '18+',
    period: {today: 'today', tomorrow: 'tomorrow', weekend: 'this weekend', '2w': 'in the next 2 weeks', all: 'coming up'},
    cats: {
      muziek: ['Music', 'Music', 'music'], theater: ['Theatre', 'Theatre', 'theatre'], film: ['Film', 'Film', 'films'],
      expo: ['Exhibitions', 'Exhibition', 'exhibitions'], tour: ['Walks and tours', 'Tour', 'walks and tours'],
      markt: ['Markets', 'Market', 'markets'], festival: ['Festivals', 'Festival', 'festivals'], uitgaan: ['Nightlife', 'Nightlife', 'nights out']
    },
    all: 'All', forWhom: 'For whom',
    allDay: 'All day', fromMore: t => `From ${t}, more times`, started: t => `Already started (${t})`, nowOn: 'On now', nowUntil: t => `Now, until ${t}`,
    nowThrough: d => `Now, until ${d}`, andLater: ' and later', and: ' and ', stillThrough: d => `Until ${d}`, through: d => `until ${d}`, range: (a, b) => `${a} to ${b}`,
    todayComma: 'Today, ', tomorrowComma: 'Tomorrow, ', until: t => ` until ${t}`, nowAndLater: 'Now and later', fromTime: t => `from ${t}`,
    free: 'Free', fromPrice: p => `from €${p}`, soldOut: 'Sold out', inCinemas: n => `Showing in ${n} cinemas`,
    aroundMe: 'Near me', aroundYou: 'near you', inPlace: p => `in ${p}`, centre: 'the centre', farNote: 'You are further away, so you see Amsterdam.',
    event: ['event', 'events'], result: ['result', 'results'],
    within: (n, r, from) => `${n} within ${r} km${from ? ' of ' + from : ''}`, fromYou: ' from you', fromPlace: p => ` from ${p}`,
    install: 'Install Dichtbij as an app', sources: 'Sources: ', updated: d => `; updated ${d}`, mapCredit: 'Map: OpenFreeMap, © OpenStreetMap contributors.',
    order: 'Order', popular: 'Popular', time: 'Time', endingSoon: 'Ending soon',
    forEveryone: 'For everyone', inAmsterdam: 'In Amsterdam', allTypes: p => `All types ${p}`,
    loading: 'Loading the agenda...', loadFail: 'Could not load the agenda', loadFailHelp: 'Check your connection and try again.', retry: 'Try again',
    events: 'events', forKids: ' for kids', for18: ' for 18+', none: (what, period) => `No ${what} ${period}`, found: 'found',
    thisExists: 'There is this:', tryOther: 'Try another place or type.',
    agendaPerDay: 'Agenda by day', agendaFor: p => `Agenda ${p}`, moreDays: 'Load more days', showAllOn: (n, wd) => `Show all ${n} on ${wd}`, showAll: n => `Show all ${n}`,
    title: (period, where) => `${period} ${where}`, catTitle: (cat, period) => `${cat} ${period}`, askLoc: 'Share your location to see the distance',
    popularIn: p => `Popular ${p}`, exhibitions: 'Exhibitions', allN: n => `All ${n}`, smallSpecial: 'Small and special', inCinema: 'In cinemas', allFilms: n => `All ${n} films`,
    runsLonger: 'Running for longer', notDaily: 'Not always every day: check the website first.', overview: 'Overview', seeMore: 'See more?',
    resultsAll: s => `${s} on all dates`, loadMore: 'Load more', nothingFound: 'Nothing found', tryWord: 'Try another word, or search for a venue.', backOverview: 'Back to the overview',
    saved: 'Saved', savedN: n => `Saved (${n})`, nothingSaved: 'Nothing saved yet', savedHelp: 'Tap the heart on an event to find it here later.',
    toMyLoc: 'To my location', resetView: 'Back to overview', zoomIn: 'Zoom in to see events', nothingHere: 'Nothing here, move the map', nothingPeriod: 'Nothing in this period, choose another',
    close: 'Close', gone: 'This event is over or no longer in the agenda', municipal: 'the municipal decision',
    tickets: 'Tickets', website: 'Website', moreInfo: 'More info and tickets', source: 'Source: ', checkSite: '. Check the website for days and times.', useMyLoc: 'Use my location',
    save: 'Save', saveX: x => `Save ${x}`, route: 'Directions', onMap: 'On the map', share: 'Share', pickCinema: d => `Choose your cinema, ${d}`, otherDates: 'Other dates and times',
    alsoAt: p => `Also at ${p}`, thisPlace: 'this place', at: p => ` at ${p}`, copied: 'Link copied',
    noLoc: 'Location not available. Allow location in your browser or choose a place.', notFound: q => `"${q}" not found`, searchFail: 'Search failed.',
    installed: 'Dichtbij is on your home screen'
  }
};
