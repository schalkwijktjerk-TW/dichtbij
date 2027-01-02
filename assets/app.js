{
// ---------- instellingen ----------
const RADIUS_KM = 10, MAX_KM = 30, FAR_KM = 30, PAGE = 60;
const CITIES = {ams: {lat: 52.3702, lon: 4.8952, name: 'Amsterdam'}, amv: {lat: 52.3027, lon: 4.8587, name: 'Amstelveen'}, aal: {lat: 52.2630, lon: 4.7620, name: 'Aalsmeer'}};
const AMS = {type: 'city', ...CITIES.ams};
const WHEN = [{id:'today', label:'Vandaag'}, {id:'tomorrow', label:'Morgen'}, {id:'weekend', label:'Dit weekend'},
  {id:'2w', label:'Komende 2 weken', short:'2 weken'}, {id:'all', label:'Alle data'}];
const AUD = [{id:'', label:'Iedereen'}, {id:'kids', label:'Kinderen en gezin', short:'Kinderen'}, {id:'night', label:'Uitgaan 18+', short:'18+'}];
// Soorten: many = in een zin ("Geen markten vandaag"), one = bij een evenement.
const CATS = [
  {id:'muziek',   label:'Muziek',            one:'Muziek',          many:'muziek',            c:'#7b2ff7', ic:'music'},
  {id:'theater',  label:'Theater',           one:'Theater',         many:'theater',           c:'#c2187a', ic:'stage'},
  {id:'film',     label:'Film',              one:'Film',            many:'films',             c:'#334155', ic:'film'},
  {id:'expo',     label:'Tentoonstellingen', one:'Tentoonstelling', many:'tentoonstellingen', c:'#0a5cff', ic:'expo'},
  {id:'tour',     label:'Wandelingen en tours', one:'Tour',         many:'wandelingen en tours', c:'#0094a0', ic:'tour'},
  {id:'markt',    label:'Markten',           one:'Markt',           many:'markten',           c:'#f06a00', ic:'market'},
  {id:'festival', label:'Festivals',         one:'Festival',        many:'festivals',         c:'#e6261f', ic:'fest'},
  {id:'uitgaan',  label:'Uitgaan',           one:'Uitgaan',         many:'uitgaansavonden',   c:'#b57a00', ic:'music'}
];
const OTHER = {id:'overig', one:'', c:'#6b7280', ic:'cal'};
const CAT = Object.fromEntries([...CATS, OTHER].map(c => [c.id, c]));

// ---------- hulpmiddelen ----------
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const safeUrl = u => u && /^https:\/\//i.test(u) ? esc(u) : '';
const store = {
  get(k, d){ try { const v = localStorage.getItem('dichtbij.'+k); return v === null ? d : JSON.parse(v); } catch { return d; } },
  set(k, v){ try { localStorage.setItem('dichtbij.'+k, JSON.stringify(v)); } catch {} }
};
const isWide = () => innerWidth >= 900;

// ---------- taal ----------
// Nederlands als de telefoon Nederlands kent, anders de eerste taal van de telefoon die we hebben, anders Engels.
// Te wisselen met de taalknop naast de plaats. Andere talen dan Nederlands en Engels vallen terug op Engels.
let lang = store.get('lang', null);
if (!DICT[lang]){
  const prefs = navigator.languages || [navigator.language || 'nl'];
  lang = prefs.some(l => /^nl/i.test(l)) ? 'nl' : prefs.map(l => l.slice(0, 2).toLowerCase()).find(l => DICT[l]) || 'en';
}
const t = (k, ...a) => { const v = DICT[lang][k] ?? DICT.en[k] ?? DICT.nl[k]; return typeof v === 'function' ? v(...a) : v; };
const LOC = () => DICT[lang].locale;
function applyLabels(){
  const W = {today: ['today'], tomorrow: ['tomorrow'], weekend: ['weekend'], '2w': ['twoWeeks', 'twoWeeksShort'], all: ['allDates']};
  for (const w of WHEN){ w.label = t(W[w.id][0]); if (W[w.id][1]) w.short = t(W[w.id][1]); }
  const A = {'': ['everyone'], kids: ['kids', 'kidsShort'], night: ['night', 'nightShort']};
  for (const a of AUD){ a.label = t(A[a.id][0]); if (A[a.id][1]) a.short = t(A[a.id][1]); }
  for (const c of CATS) [c.label, c.one, c.many] = DICT[lang].cats[c.id];
}
applyLabels();
function applyStatic(){
  document.documentElement.lang = lang;
  for (const el of document.querySelectorAll('[data-i18n]')) el.textContent = t(el.dataset.i18n);
  for (const el of document.querySelectorAll('[data-i18n-ph]')) el.placeholder = t(el.dataset.i18nPh);
  for (const el of document.querySelectorAll('[data-i18n-aria]')) el.setAttribute('aria-label', t(el.dataset.i18nAria));
  for (const b of document.querySelectorAll('[data-lang]')) b.setAttribute('aria-pressed', b.dataset.lang === lang);
}
const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;
function toast(msg, ms = 3000){
  const t = $('toast'); t.textContent = msg; t.style.display = 'block';
  clearTimeout(toast.h); toast.h = setTimeout(() => t.style.display = 'none', ms);
}
const ICON = {
  heart: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 20s-7-4.4-9-9a5 5 0 0 1 9-3 5 5 0 0 1 9 3c-2 4.6-9 9-9 9z"/></svg>',
  close: '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6"><path d="M15 5l-7 7 7 7"/></svg>',
  clock: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
  pin: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/></svg>',
  tag: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="7.5" r="1.5"/></svg>',
  route: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 19c4 0 4-14 9-14h5M15 1l4 4-4 4"/></svg>',
  share: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 3v13M7 8l5-5 5 5M5 14v6h14v-6"/></svg>',
  map: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2z"/></svg>',
  filter: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><path d="M3 6h18M7 12h10M10 18h4"/></svg>',
  cal: '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/></svg>',
  cat: '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="7.5" r="1.5"/></svg>',
  people: '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><circle cx="9" cy="8" r="3.5"/><path d="M2 20c0-3.5 3-6 7-6s7 2.5 7 6M16 4a3.5 3.5 0 0 1 0 7M18 14c2.4.6 4 2.9 4 6"/></svg>',
  caret: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>',
  x: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>',
  check: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" aria-hidden="true"><path d="m5 12 5 5 9-10"/></svg>',
  target: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2.5" fill="currentColor"/><path d="M12 1v4M12 19v4M1 12h4M19 12h4"/></svg>',
  city: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 21V9l8-6 8 6v12M9 21v-6h6v6"/></svg>',
  search: '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
};

// ---------- tijd ----------
const dayKey = d => d.getFullYear() + '-' + d.getMonth() + '-' + d.getDate();
const bootDay = dayKey(new Date());
// Wie de app opent, begint bij vandaag (wens van de oprichters, januari 2027). Wis filters gaat hier ook naar terug.
const defaultWhen = () => 'today';
// Eigen data uit de kalender: {from, to} als 'jjjj-mm-dd'; één dag heeft from gelijk aan to.
let dates = null;
const isoDay = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const fromIso = s => new Date(s + 'T00:00:00');
function range(w){
  const now = new Date(), d0 = new Date(now); d0.setHours(0, 0, 0, 0);
  const day = (n, h = 0) => { const d = new Date(d0); d.setDate(d.getDate() + n); d.setHours(h); return d; };
  if (w === 'today') return [now, day(1)];
  if (w === 'date' && dates){ const a = fromIso(dates.from), b = fromIso(dates.to); b.setDate(b.getDate() + 1); return [a < now ? now : a, b]; }
  if (w === 'tomorrow') return [day(1), day(2)];
  if (w === '2w') return [now, day(14)];
  if (w === 'weekend'){
    const wd = now.getDay(), toFri = wd === 0 ? -2 : wd === 6 ? -1 : 5 - wd, fri = day(toFri, 17);
    return [toFri <= 0 ? now : fri, day(toFri + 3)];
  }
  return [now, new Date(8.64e15)];
}
const evStart = e => e._s ||= new Date(e.start);
const evEnd = e => e._e ||= e.end ? new Date(e.end) : new Date(evStart(e).getTime() + (e.allDay ? 864e5 : 3 * 36e5));
const isLong = e => evEnd(e) - evStart(e) > 2 * 864e5;
// Een feest dat 's nachts doorloopt hoort bij de avond waarop het begint, niet bij de dag erna.
function inRange(e, [a, b]){
  if (evStart(e) >= b || evEnd(e) <= a) return false;
  return evStart(e) >= a || isLong(e) || a <= new Date() || evEnd(e) - a > 6 * 36e5;
}
const begun = e => !isLong(e) && !e.allDay && evStart(e) < new Date();
// Bij een concert, voorstelling, film of tour kun je na het begin niet meer aansluiten; bij een markt of festival wel.
const missed = e => begun(e) && ['muziek', 'theater', 'film', 'tour'].includes(catOf(e)) &&
  (moreShows(e) ? evEnd(e) - new Date() < 2 * 36e5 : new Date() - evStart(e) > 15 * 6e4 && evEnd(e) - evStart(e) < 6 * 36e5);
// Een middag- en avondvoorstelling staan in de agenda als één blok, bijvoorbeeld 15:00 tot 22:45.
const moreShows = e => catOf(e) === 'theater' && !e.allDay && evEnd(e) - evStart(e) > 5 * 36e5 && evEnd(e) - evStart(e) < 18 * 36e5;
// Een datumopmaak maken is duur; per taal en soort één keer maken scheelt veel tijd bij elke klik.
const FMT = {};
const fmt = (k, o) => FMT[LOC() + k] ||= new Intl.DateTimeFormat(LOC(), o);
const clock = d => fmt('t', {hour:'2-digit', minute:'2-digit'}).format(d);
const dayShort = d => fmt('ds', {day:'numeric', month:'short'}).format(d);
const dayWd = d => fmt('dw', {weekday:'short', day:'numeric', month:'short'}).format(d);
function timeOf(e){
  if (e.allDay) return t('allDay');
  if (moreShows(e) && !missed(e)) return t('fromMore', clock(evStart(e)));
  if (missed(e)) return t('started', clock(evStart(e)));
  // Een nacht die tot in de ochtend duurt krijgt een tijd, iets dat morgen nog loopt een dag.
  if (begun(e)) return !e.end ? t('nowOn') : dayKey(evEnd(e)) === dayKey(new Date()) || evEnd(e) - new Date() < 12 * 36e5 ? t('nowUntil', clock(evEnd(e))) : t('nowThrough', dayWd(evEnd(e)));
  const now = new Date(), ts = [...new Set((byKey.get(keyOf(e)) || [e]).filter(x => evStart(x) > now).map(x => clock(evStart(x))))];
  return ts.length > 3 ? ts.slice(0, 3).join(', ') + t('andLater') : ts.join(', ').replace(/, ([^,]*)$/, t('and') + '$1');
}
function fmtWhen(e, withDay = true){
  if (isLong(e)){
    const soon = evEnd(e) - new Date() < 8 * 864e5;
    return evStart(e) < new Date() ? (soon ? t('stillThrough', dayWd(evEnd(e))) : t('through', dayShort(evEnd(e)))) : t('range', dayShort(evStart(e)), dayShort(evEnd(e)));
  }
  return withDay && !begun(e) ? dayWd(evStart(e)) + ', ' + timeOf(e).toLowerCase() : timeOf(e);
}
function dayLabel(d){
  const now = new Date(); now.setHours(0, 0, 0, 0);
  const diff = Math.round((new Date(d.getFullYear(), d.getMonth(), d.getDate()) - now) / 864e5);
  const s = fmt('dl', {weekday:'long', day:'numeric', month:'long'}).format(d);
  return diff <= 0 ? t('todayComma') + s : diff === 1 ? t('tomorrowComma') + s : s.charAt(0).toUpperCase() + s.slice(1);
}
const fmtPrice = p => p === 0 ? t('free') : p ? t('fromPrice', p.toFixed(2).replace('.', DICT[lang].decimal)) : '';
const byTime = (a, b) => isLong(a) - isLong(b) || missed(a) - missed(b) || evStart(a) - evStart(b);

// ---------- soort en doelgroep ----------
const KIND_CAT = {Concert:'muziek', Muziek:'muziek', Clubnacht:'uitgaan', Nachtleven:'uitgaan', Expositie:'expo', Kunst:'expo',
  Voorstelling:'theater', Theater:'theater', Festival:'festival', Tour:'tour', Film:'film', Markt:'markt'};
// Terugval voor evenementen zonder cat in events.json.
const catOf = e => e._c ||= CAT[e.cat] ? e.cat : KIND_CAT[e.kind] || (/\b\w*markt\b/i.test(e.title) ? 'markt' : /wandeling|rondleiding/i.test(e.title) ? 'tour' : 'overig');
const kindOf = e => CAT[catOf(e)].one || e.kind || '';
function audienceOf(e){
  if (e._a) return e._a;
  const t = e.title, k = e.kind || '';
  const plus = t.match(/\((\d{1,2})\s?\+\)|\b(\d{1,2})\+/), span = t.match(/(\d{1,2})\s?(?:t\/m|-|tot)\s?(\d{1,2})\s?jaar/i);
  const age = plus ? +(plus[1] || plus[2]) : span ? +span[1] : null;
  let a = 'all';
  if (/kinder|kids|famil|jeugd|peuter|kleuter|kleintjes|poppen|sinterklaas|baby/i.test(t) || (age !== null && age <= 12)) a = 'kids';
  else if (catOf(e) === 'uitgaan' || /nachtleven|clubnacht/i.test(k) || /\/nachtleven\//.test(e.url || '') ||
           /\b(club|clubnacht|techno|house|rave|party|dj|nye|new year'?s eve|nachtmis)\b|18\+/i.test(t) || (age !== null && age >= 18)) a = 'night';
  return e._a = a;
}

// ---------- sleutels: bewaren en delen ----------
// Eén sleutel per evenement per dag. Doorlopende items houden alleen de URL: hun begindatum kan per nacht verschuiven.
const oldKey = e => e.url || e.title + '|' + e.start;
const keyOf = e => e._k ||= !e.url || isLong(e) ? oldKey(e) : e.url + '|' + e.start.slice(0, 10);
// Korte, vaste code voor deellinks: .../dichtbij/#e/<code>
function hash(s){
  let h = 2166136261;
  for (let i = 0; i < s.length; i++){ h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  return (h >>> 0).toString(36);
}
const shortId = e => hash(keyOf(e));
const shareUrl = e => location.origin + location.pathname + '#e/' + shortId(e);
const upcoming = list => { const now = new Date(); return list.filter(e => evEnd(e) > now).sort(byTime); };
// Oude links en oude bewaarde items kennen alleen de URL: die gaan naar de eerstvolgende datum.
const eventByCode = code => upcoming(agenda.events.filter(e => shortId(e) === code))[0] || upcoming(agenda.events.filter(e => hash(oldKey(e)) === code))[0];
function migrateSaved(){
  let changed = false;
  for (const k of [...saved]){
    if (byKey.has(k)) continue;
    const e = upcoming(agenda.events.filter(x => oldKey(x) === k))[0];
    if (e){ saved.delete(k); saved.add(keyOf(e)); changed = true; }
  }
  if (changed) store.set('saved', [...saved]);
}
const savedEvents = () => uniq(upcoming(agenda.events.filter(e => saved.has(keyOf(e)))));

// ---------- toestand ----------
let tab = 'feed';
// Periode en soort gelden voor vandaag: morgen begin je weer met een passende periode en alle soorten.
const kept = store.get('keuze', null), keptOk = kept && kept.day === bootDay;
let when = keptOk && WHEN.some(w => w.id === kept.when) ? kept.when : defaultWhen();
if (keptOk && kept.when === 'date' && kept.dates?.to >= isoDay(new Date())){ when = 'date'; dates = kept.dates; }
let cat = keptOk && CATS.some(c => c.id === kept.cat) ? kept.cat : 'all';
let aud = store.get('aud2', ''); if (!AUD.some(a => a.id === aud)) aud = '';
let sort = store.get('sort', 'time') === 'pop' ? 'pop' : 'time';
const savedRaw = store.get('saved', []);
let saved = new Set(Array.isArray(savedRaw) ? savedRaw : []);
let agenda = {events: []}, loadState = 'loading';
let byKey = new Map();            // sleutel -> alle tijden op die dag
let films = new Map();            // film en dag -> voorstellingen in alle bioscopen
let titleDays = new Map();        // titel -> dagen waarop die in de agenda staat
let query = null;                 // {q, evs}
let me = null, meMarker = null;
let feedLimit = PAGE, longAll = false, openDays = new Set();
let mapGroups = [];               // groepen op de kaart
let selected = null;              // gekozen groep op de kaart
let slides = [];                  // wat er in de kaartrij staat

// ---------- afstand ----------
function km(a, b){ return Math.hypot((a.lon - b.lon) * 111.32 * Math.cos(b.lat * Math.PI / 180), (a.lat - b.lat) * 110.57); }
const fmtDist = d => d < 1 ? Math.round(d * 100) * 10 + ' m' : d.toFixed(1).replace('.', DICT[lang].decimal) + ' km';
// De agenda beslaat nu alleen Amsterdam en omgeving: wie verder weg is, krijgt Amsterdam te zien.
// Wie ver van elke agenda is, krijgt de dichtstbijzijnde plaats met evenementen. Voor het laden is dat alleen Amsterdam.
const agendaPlaces = () => loadState === 'ok' ? PLACES.filter(p => placeCount(p) >= MIN_EVENTS) : [AMS];
const nearestAgenda = p => agendaPlaces().reduce((b, q) => km(p, q) < km(p, b) ? q : b, AMS);
const isFar = p => km(p, nearestAgenda(p)) > FAR_KM;
const farFrom = p => ({...nearestAgenda(p), type: 'city', auto: true, far: true});
const lastLoc = store.get('loc', null);
let where = !lastLoc || typeof lastLoc.lat !== 'number' || typeof lastLoc.lon !== 'number' ? {...AMS, auto: true}
  : isFar(lastLoc) ? farFrom(lastLoc) : {type: 'me', lat: lastLoc.lat, lon: lastLoc.lon, name: t('aroundMe')};
// Deelt iemand de locatie, dan zijn alle afstanden vanaf daar; anders vanaf de gekozen plaats.
const fromMe = () => !!me || where.type === 'me';
const origin = () => me || where;
const startName = () => where.type === 'city' ? t('centre') : where.name;
const distOf = e => fmtDist(km(e, origin()));
function areaAround(lat, lon, r){
  const dLat = r / 110.57, dLon = r / (111.32 * Math.cos(lat * Math.PI / 180));
  return [[lon - dLon, lat - dLat], [lon + dLon, lat + dLat]];
}

// ---------- welke evenementen ----------
const normTxt = s => String(s || '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
function uniq(list){ const seen = new Set(); return list.filter(e => !seen.has(keyOf(e)) && seen.add(keyOf(e))); }
// Een film draait per dag in meerdere bioscopen: in lijsten is dat één regel, op de kaart en in het detail elke bioscoop.
const filmKey = e => e._f ||= normTxt(e.title) + '|' + e.start.slice(0, 10);
function bundle(list){ const seen = new Set(); return list.filter(e => catOf(e) !== 'film' || (!seen.has(filmKey(e)) && seen.add(filmKey(e)))); }
const cinemas = e => catOf(e) !== 'film' ? [e] : uniq(upcoming(films.get(filmKey(e)) || [e])).filter(x => x === e || !missed(x));
const daysOf = e => titleDays.get(normTxt(e.title))?.size || 1;
const OFTEN = 5;                  // staat op zoveel dagen in de agenda: vaste markt, lange reeks
function filtered(f = {when, cat, aud}){
  const r = range(f.when);
  return uniq(agenda.events.filter(e => inRange(e, r) && (f.cat === 'all' || catOf(e) === f.cat) && (!f.aud || audienceOf(e) === f.aud)).sort(byTime));
}
// 10 km, en ruimer als er weinig te doen is.
function radiusFor(c, list){
  const ds = [...new Map(list.map(e => [e.lat.toFixed(4) + ',' + e.lon.toFixed(4), km(e, c)])).values()].sort((a, b) => a - b);
  return ds.length < 8 ? MAX_KM : Math.min(MAX_KM, Math.max(RADIUS_KM, ds[7] * 1.1));
}
function nearby(f, c = where){
  const list = filtered(f), r = radiusFor(c, list);
  return {list: bundle(list.filter(e => km(e, c) <= r)), r};
}
function groups(list){
  const by = new Map();
  for (const e of list){
    const k = e.lat.toFixed(4) + ',' + e.lon.toFixed(4);
    if (!by.has(k)) by.set(k, {id: 'e-' + k, lat: e.lat, lon: e.lon, evs: []});
    by.get(k).evs.push(e);
  }
  return [...by.values()];
}

// ---------- populair en bijzonder ----------
const popOf = e => typeof e.pop === 'number' ? e.pop : 25 + (e.img ? 10 : 0) + (e.soldOut ? 20 : 0) + (catOf(e) === 'festival' ? 10 : 0);
// Populariteit, met aftrek voor afstand: ver weg moet iets echt de moeite zijn.
const score = e => popOf(e) - Math.min(20, km(e, where) * 1.5);
const byScore = (a, b) => missed(a) - missed(b) || score(b) - score(a) || byTime(a, b);
const evenId = e => e.url || normTxt(e.title);
// Kies steeds de beste, met aftrek als dezelfde zaal of soort al geweest is, en elk evenement maar één keer.
function mix(list, n, points){
  const pool = list.map(e => [e, points(e)]).sort((a, b) => b[1] - a[1]), out = [], ids = new Set(), titles = new Set(), venues = {}, cats = {};
  while (out.length < n){
    let best = null, bs = -Infinity;
    for (const [e, p] of pool){
      if (p <= bs) break;
      if (ids.has(evenId(e)) || titles.has(normTxt(e.title))) continue;
      const last = out[out.length - 1], v = venueOf(e), c = catOf(e);
      const s = p - 25 * (venues[v] || 0) - 6 * (cats[c] || 0) - (last && cat === 'all' && catOf(last) === c ? 15 : 0) - (last && venueOf(last) === v ? 60 : 0);
      if (s > bs){ bs = s; best = e; }
    }
    if (!best) break;
    out.push(best); ids.add(evenId(best)); titles.add(normTxt(best.title));
    venues[venueOf(best)] = (venues[venueOf(best)] || 0) + 1; cats[catOf(best)] = (cats[catOf(best)] || 0) + 1;
  }
  return out;
}
const venueOf = e => e.lat.toFixed(3) + ',' + e.lon.toFixed(3);
// Iets van één dag gaat voor iets dat ook volgende week nog kan.
const popular = list => mix(list.filter(e => !missed(e) && !e.soldOut), 10, e => score(e) - (isLong(e) ? 12 : 0));
function small(list, skip){
  const no = new Set(skip.map(evenId)), pops = list.map(popOf).sort((a, b) => a - b), mid = pops[Math.floor(pops.length / 2)];
  return mix(list.filter(e => !isLong(e) && !missed(e) && !e.soldOut && !no.has(evenId(e)) && popOf(e) <= mid && (e.desc || e.d) && daysOf(e) < OFTEN), 10,
    e => (e.img ? 20 : 0) + (e.src !== 'iamsterdam' ? 12 : 0) + (e.price === 0 ? 8 : 0) - Math.min(20, km(e, where) * 2));
}

// ---------- iconen ----------
const IC = {
  music: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
  stage: '<path d="M4 4h16v6a8 8 0 0 1-16 0z"/><path d="M9 9h.01M15 9h.01M9 13c1.5 1 4.5 1 6 0"/>',
  expo: '<path d="M3 21h18M5 21V11M9.5 21V11M14.5 21V11M19 21V11M2.5 11h19L12 3.5z"/>',
  fest: '<path d="M5 21V4h12l-2.5 4L17 12H5"/>',
  tour: '<path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
  film: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 5v14M17 5v14M3 12h18"/>',
  market: '<path d="M3 9l2-5h14l2 5M4 9v11h16V9M3 9h18"/>',
  talk: '<path d="M21 12a8 8 0 0 1-12 7l-5 1 1-4a8 8 0 1 1 16-4z"/>',
  cal: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>'
};
const svgIc = (name, size) => `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${IC[name]}</svg>`;

// ---------- kaarten en rijen ----------
function photo(e, cls, extra = ''){
  const c = CAT[catOf(e)];
  return `<span class="${cls}" style="--c:${c.c}">${svgIc(c.ic, cls === 'hero' ? 64 : cls === 'th' ? 28 : 44)}${safeUrl(e.img)
    ? `<img src="${safeUrl(e.img)}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">` : ''}${extra}</span>`;
}
const saveBtn = (e, cls) => `<button class="${cls}" type="button" data-save="${esc(keyOf(e))}" aria-pressed="${saved.has(keyOf(e))}" aria-label="${esc(t('saveX', e.title))}">${ICON.heart}</button>`;
const tagsOf = e => [kindOf(e), e.soldOut ? t('soldOut') : fmtPrice(e.price)].filter(Boolean);
// Tekst voor in een lijst; solo = deze ene bioscoop, anders de film in alle bioscopen van die dag.
function info(e, withDay, solo){
  const n = solo ? 1 : cinemas(e).length;
  if (n < 2) return {when: fmtWhen(e, withDay), place: e.place || '', meta: [...tagsOf(e), distOf(e)], dist: distOf(e)};
  const from = begun(e) ? t('nowAndLater') : t('fromTime', clock(evStart(e)));
  return {when: withDay && !begun(e) ? dayWd(evStart(e)) + ', ' + from : cap(from), place: t('inCinemas', n), meta: [kindOf(e)], dist: ''};
}
const oneDay = () => when === 'today' || when === 'tomorrow' || (when === 'date' && dates.from === dates.to);
function bigCard(e){
  const i = info(e, !oneDay());
  return `<div class="big"><button class="big" type="button" data-ev="${e._i}">${photo(e, 'ph', `<span class="when">${esc(i.when)}</span>`)}
    <b>${esc(e.title)}</b><small>${esc([i.place, i.dist].filter(Boolean).join(' · '))}</small><small>${esc((i.dist ? tagsOf(e) : i.meta).join(' · '))}</small></button>${saveBtn(e, 'heart')}</div>`;
}
function smallCard(e, cls = ''){
  const i = info(e, !oneDay());
  return `<button class="pcard ${cls}" type="button" data-ev="${e._i}">${photo(e, 'pt')}
    <b>${esc(e.title)}</b><small class="t">${esc(i.when)}</small><small>${esc(i.place || kindOf(e))}</small></button>`;
}
function rowCard(e, withDay = true, solo = false){
  const i = info(e, withDay, solo);
  return `<li class="item"><button class="row" type="button" data-ev="${e._i}">${photo(e, 'th')}
    <span class="tx"><b>${esc(e.title)}</b><small class="t"><strong>${esc(i.when)}</strong>${i.place ? ' · ' + esc(i.place) : ''}</small><small>${esc(i.meta.join(' · '))}</small></span></button>
    ${saveBtn(e, 'save')}</li>`;
}
// Bioscoopkeuze in het detail van een film.
const cinemaRow = e => `<li class="item"><button class="row slim" type="button" data-ev="${e._i}"><span class="tx"><b>${esc(e.place)}</b>
  <small class="t"><strong>${esc(timeOf(e))}</strong></small><small>${esc([e.soldOut ? t('soldOut') : fmtPrice(e.price), distOf(e)].filter(Boolean).join(' · '))}</small></span></button>${saveBtn(e, 'save')}</li>`;
const rows = (list, withDay, solo) => `<ul class="rows">${list.map(e => rowCard(e, withDay, solo)).join('')}</ul>`;
const head = (title, right = '') => `<div class="sh"><h2>${esc(title)}</h2>${right}</div>`;

// ---------- Ontdekken ----------
const foot = () => (installEvt ? `<button class="more" type="button" data-install>${t('install')}</button>` : '') +
  `<div class="foot">${agenda.names ? t('sources') + esc(agenda.names + (agenda.gen ? t('updated', dayShort(agenda.gen)) : '')) + '. ' : ''}${t('mapCredit')}</div>`;
// Eigen data: "op za 10 jan" of "10 jan t/m 14 jan"; in de knop zonder "op".
function dateText(inButton){
  if (!dates) return '';
  const a = fromIso(dates.from), b = fromIso(dates.to);
  if (dates.from === dates.to) return inButton ? dayWd(a) : t('dateOnTxt', dayWd(a));
  return t('range', dayShort(a), dayShort(b));
}
const PERIOD = new Proxy({}, {get: (_, k) => k === 'date' ? dateText() : DICT[lang].period[k] ?? DICT.en.period[k]});
const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
const whereTxt = () => where.type === 'me' ? t('aroundYou') : t('inPlace', where.name);
const sortBtns = timeLabel => `<div class="sort" role="group" aria-label="${t('order')}">${[['time', timeLabel], ['pop', t('popular')]]
  .map(([id, l]) => `<button type="button" data-sort="${id}" aria-pressed="${sort === id}"><span>${l}</span></button>`).join('')}</div>`;

// Uitwegen als er niets of weinig is: een ruimere periode, iedereen, of Amsterdam.
function waysOut(have){
  const out = [], add = (attr, label, n) => { if (n > have) out.push(`<button type="button" ${attr}>${esc(label)} (${n})</button>`); };
  const wider = WHEN.filter(w => w.id !== when && (w.id !== 'today' || when === 'tomorrow'))
    .map(w => ({w, n: nearby({when: w.id, cat, aud}).list.length})).filter(x => x.n > have);
  const first = wider.find(x => x.n >= 3) || wider[0];
  if (first) add(`data-when="${first.w.id}"`, first.w.label, first.n);
  if (aud) add('data-aud=""', t('forEveryone'), nearby({when, cat, aud: ''}).list.length);
  if (km(where, AMS) > 3) add('data-goams', t('inAmsterdam'), nearby({when, cat, aud}, AMS).list.length);
  if (cat !== 'all' && !have) add('data-type="all"', t('allTypes', PERIOD[when]), nearby({when, cat: 'all', aud}).list.length);
  return out.slice(0, 3).join('');
}
function emptyHtml(){
  if (loadState === 'loading') return `<div class="empty">${t('loading')}</div>`;
  if (loadState === 'error') return `<div class="empty"><b>${t('loadFail')}</b>${t('loadFailHelp')}<br><button type="button" data-retry>${t('retry')}</button></div>`;
  const what = cat === 'all' ? t('events') : CAT[cat].many, who = aud ? (aud === 'kids' ? t('forKids') : t('for18')) : '', ways = waysOut(0);
  return `<div class="empty"><b>${esc(t('none', what + who, when === 'all' ? t('found') : PERIOD[when]))}</b>${ways ? t('thisExists') + '<br>' + ways : t('tryOther')}</div>`;
}
function agendaHtml(short, after){
  const multi = !oneDay(), limit = cat === 'film' ? Infinity : multi ? 8 : 12, a = range(when)[0], days = new Map();
  for (const e of short){
    const d = evStart(e) < a ? a : evStart(e), k = dayKey(d);
    if (!days.has(k)) days.set(k, {d, evs: []});
    days.get(k).evs.push(e);
  }
  let html = head(multi ? t('agendaPerDay') : t('agendaFor', PERIOD[when]), sortBtns(t('time'))), shown = 0, i = 0;
  const had = new Set();
  for (const [k, {d, evs}] of [...days].sort((x, y) => x[1].d - y[1].d)){
    if (shown >= feedLimit){ html += `<button class="more" type="button" data-more>${t('moreDays')}</button>`; break; }
    // Op een drukke dag eerst de sterkste (elke titel één keer), ook als ze op tijd staan; de rest zit achter een knop.
    // Wat op een eerdere dag al stond zakt, en een vaste markt of lange reeks komt niet elke dag opnieuw.
    const again = e => cat !== 'film' && had.has(normTxt(e.title)), points = e => score(e) - (missed(e) ? 100 : 0) - (again(e) ? 25 : 0);
    const fresh = evs.filter(e => !again(e) || daysOf(e) < OFTEN);
    const top = openDays.has(k) || limit === Infinity ? evs : fresh.length <= limit + 2 ? fresh : mix(fresh, limit, points);
    const order = sort === 'pop' ? (x, y) => points(y) - points(x) || byTime(x, y) : byTime;
    for (const e of top) had.add(normTxt(e.title));
    html += `<section>${multi ? `<h3>${esc(dayLabel(d))}</h3>` : ''}${rows(top.slice().sort(order), false)}${
      top.length < evs.length ? `<button class="more" type="button" data-day="${k}">${esc(t('showAllOn', evs.length, fmt('w', {weekday: 'long'}).format(d)))}</button>` : ''}</section>`;
    shown += Math.max(3, top.length);
    if (!i++) html += after;
  }
  return html + (i ? '' : after);
}
function longHtml(long, title, sub, withSort){
  const n = longAll ? long.length : withSort ? 20 : 6;
  const list = !withSort && !longAll ? mix(long, n, score) : long.slice().sort(withSort && sort === 'time' ? (a, b) => evEnd(a) - evEnd(b) : byScore);
  return head(title, withSort ? sortBtns(t('endingSoon')) : '') + (sub ? `<p class="sub">${sub}</p>` : '') + rows(list.slice(0, n)) +
    (long.length > n ? `<button class="more" type="button" data-longall>${t('showAll', long.length)}</button>` : '');
}
function renderFeed(){
  if (query) return renderSearch();
  const {list, r} = loadState === 'ok' ? nearby() : {list: []};
  const short = list.filter(e => !isLong(e)), long = list.filter(isLong), expo = long.filter(e => catOf(e) === 'expo'), other = long.filter(e => catOf(e) !== 'expo');
  const title = cat === 'all' ? t('title', cap(PERIOD[when]), whereTxt()) : t('catTitle', CAT[cat].label, PERIOD[when]);
  const facts = [t('within', plural(list.length, ...t('event')), Math.round(r), where.type === 'me' ? '' : startName()),
    aud && AUD.find(a => a.id === aud).label.toLowerCase()].filter(Boolean).join(' · ');
  let html = `<div class="intro"><h1>${esc(title)}</h1>${where.far ? `<p>${esc(t('farNote', where.name))}</p>` : ''}${list.length ? `<p>${esc(facts)}</p>` : ''}${askLocation(t('askLoc'))}</div>`;
  if (list.length) $('status').textContent = title + ': ' + facts;
  if (!list.length){ $('feed').innerHTML = html + emptyHtml() + foot(); return; }

  // Ook binnen een soort: bij weinig evenementen een kortere rij.
  const pop = list.length >= (cat === 'all' ? 8 : 4) ? popular(list) : [];
  if (pop.length >= (cat === 'all' ? 4 : 3)) html += head(t('popularIn', PERIOD[when])) + `<div class="hrow feat">${pop.map(bigCard).join('')}</div>`;
  if (cat === 'all'){
    const expoHtml = expo.length ? head(t('exhibitions'), `<button class="all" type="button" data-type="expo">${t('allN', expo.length)}</button>`) +
      `<div class="hrow">${mix(expo, 12, score).map(e => smallCard(e)).join('')}</div>` : '';
    const sm = small(short.filter(e => catOf(e) !== 'film'), pop), smallHtml = sm.length >= 3 ? head(t('smallSpecial')) + `<div class="hrow">${sm.map(e => smallCard(e, 'low')).join('')}</div>` : '';
    // Films die vaker draaien krijgen een eigen rij, anders overspoelen ze de agenda.
    const film = short.filter(e => catOf(e) === 'film'), titles = new Set(film.map(e => normTxt(e.title))).size, rest = short.filter(e => catOf(e) !== 'film' || daysOf(e) < 3);
    const filmHtml = film.length ? head(t('inCinema'), `<button class="all" type="button" data-type="film">${t('allFilms', titles)}</button>`) +
      `<div class="hrow">${mix(film.filter(e => !missed(e)), 12, score).map(e => smallCard(e)).join('')}</div>` : '';
    // Na vijf uur zijn de meeste musea dicht: dan komt de avond eerst.
    const evening = when === 'today' && new Date().getHours() >= 17;
    html += (evening ? '' : expoHtml) + (rest.length ? agendaHtml(rest, smallHtml + filmHtml + (evening ? expoHtml : '')) : filmHtml + (evening ? expoHtml : ''));
    if (other.length) html += longHtml(other, t('runsLonger'), t('notDaily'));
  } else {
    const longFirst = long.length >= short.length;
    const l = long.length ? longHtml(long, cat === 'expo' ? t('overview') : t('runsLonger'), t('notDaily'), longFirst) : '';
    const s = short.length ? agendaHtml(short, '') : '';
    html += longFirst ? l + s : s + l;
  }
  if (list.length < 5){ const w = waysOut(list.length); if (w) html += `<div class="empty">${t('seeMore')}<br>${w}</div>`; }
  $('feed').innerHTML = html + foot();
}
function renderSearch(){
  const list = bundle(query.evs), txt = t('resultsAll', plural(list.length, ...t('result')));
  $('status').textContent = txt;
  $('feed').innerHTML = `<div class="intro"><h1>"${esc(query.q)}"</h1><p>${txt}</p></div>` +
    (list.length ? rows(list.slice(0, feedLimit)) + (list.length > feedLimit ? `<button class="more" type="button" data-more>${t('loadMore')}</button>` : '')
      : `<div class="empty"><b>${t('nothingFound')}</b>${t('tryWord')}<br><button type="button" data-clearq>${t('backOverview')}</button></div>`) + foot();
}
function renderSaved(){
  const list = savedEvents();
  $('feed').innerHTML = `<div class="intro"><h1>${t('saved')}</h1>${list.length ? `<p>${plural(list.length, ...t('event'))}</p>` : ''}</div>` +
    (list.length ? rows(list, true, true) : loadState !== 'ok' ? emptyHtml()
      : `<div class="empty"><b>${t('nothingSaved')}</b>${t('savedHelp')}</div>`) + foot();
}

// ---------- kaart ----------
const map = new maplibregl.Map({container: 'map', style: 'https://tiles.openfreemap.org/styles/liberty', center: [where.lon, where.lat], zoom: 12,
  attributionControl: {compact: true}, fadeDuration: 0});

// Breedte van de lijst op de computer: sleep de rand tussen lijst en kaart, dubbelklik zet hem terug.
(() => {
  const bar = $('resizer'), root = document.documentElement;
  const grens = w => Math.round(Math.min(Math.max(w, 360), Math.min(900, innerWidth - 360)));
  const zet = w => { root.style.setProperty('--side', grens(w) + 'px'); map.resize(); };
  const opgeslagen = +store.get('side');
  if (opgeslagen) zet(opgeslagen);
  bar.addEventListener('pointerdown', e => {
    if (!isWide()) return;
    e.preventDefault();
    bar.setPointerCapture(e.pointerId);
    document.body.classList.add('resizing');
    const beweeg = ev => zet(ev.clientX);
    const los = () => {
      document.body.classList.remove('resizing');
      bar.removeEventListener('pointermove', beweeg);
      store.set('side', parseInt(getComputedStyle(root).getPropertyValue('--side')));
    };
    bar.addEventListener('pointermove', beweeg);
    bar.addEventListener('pointerup', los, {once: true});
    bar.addEventListener('pointercancel', los, {once: true});
  });
  bar.addEventListener('dblclick', () => { root.style.removeProperty('--side'); store.set('side', ''); map.resize(); });
  bar.addEventListener('keydown', e => {
    const stap = {ArrowLeft: -40, ArrowRight: 40}[e.key];
    if (!stap) return;
    e.preventDefault();
    zet($('feed').offsetWidth + stap);
    store.set('side', $('feed').offsetWidth);
  });
  addEventListener('resize', () => { if (store.get('side')) zet(+store.get('side')); if (mapStale && mapVisible()) updateMap(); });
})();
map.addControl(new maplibregl.NavigationControl({showCompass: false}), 'top-right');
// De kaartvermelding staat ingeklapt achter het i-knopje (ook onderaan de lijst genoemd); MapLibre klapt hem anders bij het openen uit.
const foldCredit = () => document.querySelectorAll('.maplibregl-ctrl-attrib.maplibregl-compact').forEach(el => {
  el.classList.remove('maplibregl-compact-show'); el.removeAttribute('open');
});
map.once('load', foldCredit); map.once('idle', foldCredit);
map.addControl({
  onAdd(){
    const box = document.createElement('div');
    box.className = 'maplibregl-ctrl maplibregl-ctrl-group';
    box.innerHTML = '<button type="button" class="findme" data-i18n-aria="toMyLoc" aria-label="' + t('toMyLoc') + '"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#111" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r="7"/><path d="M12 1v4M12 19v4M1 12h4M19 12h4"/></svg></button>' +
      '<button type="button" class="overview" data-i18n-aria="resetView" aria-label="' + t('resetView') + '"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#111" stroke-width="2" aria-hidden="true"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg></button>';
    box.querySelector('.findme').addEventListener('click', goToMe);
    box.querySelector('.overview').addEventListener('click', resetView);
    return box;
  },
  onRemove(){}
}, 'top-right');
// Terug naar het overzicht van de gekozen plaats, bijvoorbeeld na te ver in- of uitzoomen.
function resetView(){ markSelected(null); fitWhere(true); }
$('maphint').addEventListener('click', e => { if (e.target.closest('[data-reset]')) resetView(); if (e.target.closest('[data-pickhere]')) pickHere(); });
// Een kneepgebaar hoort bij de kaart, niet bij de pagina: anders zoomt op een iPhone de hele app in en raak je de knoppen kwijt.
for (const ev of ['gesturestart', 'gesturechange', 'gestureend']) document.addEventListener(ev, e => e.preventDefault(), {passive: false});
function mapPadding(){
  const top = $('top').offsetHeight + 10;
  if (isWide()) return {top: 30, left: 30, right: 30, bottom: 150};
  return {top, left: 24, right: 24, bottom: 200};
}
let mapFitFor = null;   // voor welke plaats de kaart het laatst is ingezoomd
function fitWhere(animate){
  // De kaart begint dichtbij het centrum van de gekozen plaats, tenzij er weinig te zien is.
  const {r} = nearby();
  mapFitFor = where;
  map.fitBounds(areaAround(where.lat, where.lon, r > RADIUS_KM ? r : 2), {padding: mapPadding(), duration: animate ? 800 : 0, maxZoom: 15});
}
// Eén soort op een plek: het icoon van die soort; meer soorten op één plek: een rode kalender.
const groupCat = g => g.evs.every(e => catOf(e) === catOf(g.evs[0])) ? catOf(g.evs[0]) : 'mix';
function fc(list){
  return {type:'FeatureCollection', features: list.map(g => ({type:'Feature', geometry:{type:'Point', coordinates:[g.lon, g.lat]},
    properties:{id: g.id, ic: 'ic-' + groupCat(g), n: g.evs.length}}))};
}
// Kaartstippen als rondje in de kleur van de soort met een wit icoon, getekend uit dezelfde iconen als in de lijst.
function markerImages(){
  const kinds = [...CATS, OTHER, {id: 'mix', c: '#e6261f', ic: 'cal'}];
  return Promise.all(kinds.map(k => new Promise(done => {
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><circle cx="32" cy="32" r="27" fill="${k.c}" stroke="#fff" stroke-width="5"/>` +
      `<g transform="translate(18 18) scale(1.1667)" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">${IC[k.ic]}</g></svg>`;
    const img = new Image(64, 64);
    img.onload = () => { if (!map.hasImage('ic-' + k.id)) map.addImage('ic-' + k.id, img, {pixelRatio: 2}); done(); };
    img.onerror = () => done();
    img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
  })));
}
// Op de telefoon ligt de kaart onder de lijst: alleen bijwerken als hij in beeld is (scheelt rekenwerk per klik).
const mapVisible = () => tab === 'map' || isWide();
let mapStale = false;
function updateMap(){
  if (!mapVisible()){ mapStale = true; return; }
  mapStale = false;
  mapGroups = groups(query ? query.evs : filtered());
  map.getSource('pois')?.setData(fc(mapGroups));
  markSelected(selected && mapGroups.find(g => g.id === selected.id) || null);
}
const ringOn = id => { if (map.getLayer('sel')) map.setFilter('sel', ['all', ['!', ['has', 'point_count']], ['==', ['get', 'id'], id]]); };
function markSelected(g){ selected = g; ringOn(g ? g.id : ''); }
map.on('style.load', () => {
  // Winkels en horeca uit de basiskaart leiden af van de evenementen.
  for (const l of map.getStyle().layers) if (/^poi_/.test(l.id) && l.id !== 'poi_transit') map.setLayoutProperty(l.id, 'visibility', 'none');
  // Kleinere clusters die eerder uiteenvallen: zo kom je makkelijker bij één evenement.
  map.addSource('pois', {type: 'geojson', data: fc([]), cluster: true, clusterRadius: 34, clusterMaxZoom: 14,
    clusterProperties: {total: ['+', ['get', 'n']]}});
  map.addLayer({id:'clusters', type:'circle', source:'pois', filter:['has','point_count'],
    paint:{'circle-color':'#e6261f','circle-opacity':.92,'circle-stroke-color':'#fff','circle-stroke-width':2.5,
      'circle-radius':['step',['get','total'],15,20,19,100,24]}});
  map.addLayer({id:'cluster-n', type:'symbol', source:'pois', filter:['has','point_count'],
    layout:{'text-field':['to-string',['get','total']],'text-font':['Noto Sans Bold'],'text-size':13}, paint:{'text-color':'#fff'}});
  map.addLayer({id:'sel', type:'circle', source:'pois', filter:['==',['get','id'],''],
    paint:{'circle-radius':26,'circle-color':'#e6261f','circle-opacity':.18,'circle-stroke-color':'#e6261f','circle-stroke-width':2}});
  markerImages().then(() => {
    map.addLayer({id:'pts', type:'symbol', source:'pois', filter:['!',['has','point_count']],
      layout:{'icon-image':['get','ic'],'icon-size':['interpolate',['linear'],['zoom'],11,.75,16,1.05],'icon-allow-overlap':true,'icon-ignore-placement':true}});
    // Meer evenementen op één plek: een klein rood getal rechtsboven het icoon.
    map.addLayer({id:'pts-n', type:'symbol', source:'pois', filter:['all',['!',['has','point_count']],['>',['get','n'],1]],
      layout:{'text-field':['to-string',['get','n']],'text-font':['Noto Sans Bold'],'text-size':11,'text-offset':[1.05,-1.05],'text-allow-overlap':true,'text-ignore-placement':true},
      paint:{'text-color':'#fff','text-halo-color':'#e6261f','text-halo-width':3}});
    updateMap();
  });
  updateMap();
});
map.on('click', e => {
  if (!map.getLayer('pts')) return;
  // Ruim vlak rond de vinger, zodat kleine stippen goed te raken zijn.
  const {x, y} = e.point, hits = map.queryRenderedFeatures([[x - 14, y - 14], [x + 14, y + 14]], {layers: ['pts', 'clusters']});
  const px = f => { const p = map.project(f.geometry.coordinates); return Math.hypot(p.x - x, p.y - y); };
  const f = hits.sort((a, b) => px(a) - px(b))[0];
  if (!f){ if (selected){ markSelected(null); renderCarousel(true); } return; }
  if (f.properties.cluster_id != null){
    map.getSource('pois').getClusterExpansionZoom(f.properties.cluster_id)
      .then(z => map.easeTo({center: f.geometry.coordinates, zoom: Math.min(z + .5, 17), padding: mapPadding()}));
    return;
  }
  const g = mapGroups.find(v => v.id === f.properties.id);
  if (g){ markSelected(g); renderCarousel(true); }
});
['clusters','pts'].forEach(l => {
  map.on('mouseenter', l, () => map.getCanvas().style.cursor = 'pointer');
  map.on('mouseleave', l, () => map.getCanvas().style.cursor = '');
});
map.on('moveend', () => { if (!selected) renderCarousel(false); });

// rij kaarten onderin de kaart: het populairste in beeld eerst
function renderCarousel(scrollStart){
  if (!(tab === 'map' || isWide())) return;
  if (selected) slides = selected.evs.slice(0, 40);
  else {
    const b = map.getBounds();
    slides = mapGroups.filter(g => b.contains([g.lon, g.lat])).flatMap(g => g.evs).sort(query ? byTime : byScore).slice(0, 40);
  }
  const hint = $('maphint');
  if (picking){
    hint.hidden = false;
    hint.innerHTML = esc(t('pickHint')) + `<button type="button" data-pickhere>${t('lookHere')}</button>`;
    $('carousel').innerHTML = '';
    return;
  }
  hint.hidden = slides.length > 0 || loadState !== 'ok';
  const lost = map.getZoom() < 9 || mapGroups.length;   // kaart verschoven of te ver uitgezoomd: bied de weg terug aan
  hint.innerHTML = esc(map.getZoom() < 9 ? t('zoomIn') : mapGroups.length ? t('nothingHere') : query ? t('nothingFound') : t('nothingPeriod')) +
    (lost ? `<button type="button" data-reset>${t('resetView')}</button>` : '');
  $('carousel').innerHTML = slides.map((e, i) => `<button class="slide" type="button" data-slide="${i}" data-ev="${e._i}">${photo(e, 'th')}<span><b>${esc(e.title)}</b>
    <small>${esc(fmtWhen(e))}<br>${esc([e.place, distOf(e)].filter(Boolean).join(' · '))}</small></span></button>`).join('');
  if (scrollStart) $('carousel').scrollLeft = 0;
}
{
  let t;
  $('carousel').addEventListener('scroll', () => {
    clearTimeout(t);
    t = setTimeout(() => {
      if (selected) return;
      const box = $('carousel').getBoundingClientRect(), mid = box.left + box.width / 2;
      let best = null, bd = 1e9;
      for (const el of $('carousel').children){
        const r = el.getBoundingClientRect(), d = Math.abs(r.left + r.width / 2 - mid);
        if (d < bd){ bd = d; best = el; }
      }
      for (const el of $('carousel').children) el.classList.toggle('on', el === best);
      const e = best && slides[+best.dataset.slide], g = e && mapGroups.find(x => x.evs.includes(e));
      ringOn(g ? g.id : '');
    }, 120);
  }, {passive: true});
}

// ---------- detail als volledig scherm ----------
let detailOpen = false, opener = null;
function openDetail(html, code){
  $('detail').innerHTML = `<button class="close" type="button" data-close aria-label="${t('close')}">${ICON.close}</button>` + html;
  $('detail').scrollTop = 0;
  $('detail').classList.add('open');
  const url = location.pathname + '#e/' + code;
  if (!detailOpen){ opener = document.activeElement; history.pushState({detail: 1}, '', url); detailOpen = true; }
  else history.replaceState({detail: 1}, '', url);
  $('detail').querySelector('.close').focus({preventScroll: true});
}
function closeDetail(){ if (detailOpen) history.back(); }
function openFromHash(){
  const m = location.hash.match(/^#e\/([a-z0-9]+)$/);
  if (!m || detailOpen || loadState !== 'ok') return;
  history.replaceState(null, '', location.pathname);
  const e = eventByCode(m[1]);
  if (e) showEvent(e);
  else toast(t('gone'), 4000);
}
addEventListener('hashchange', openFromHash);
addEventListener('popstate', () => {
  if (!detailOpen) return;
  detailOpen = false; $('detail').classList.remove('open');
  if (tab === 'saved') renderSaved();
  if (opener?.isConnected) opener.focus({preventScroll: true});
});
// De knoppen naar buiten: liefst de kaartverkoop of website van het evenement zelf, de agenda waar we het vonden als bron.
const AGENDAS = [[/\/\/www\.iamsterdam\.com\//, 'I amsterdam'], [/\/\/www\.visitamstelveen\.nl\//, 'Visit Amstelveen'],
  [/overheid\.nl|officielebekendmakingen\.nl/, 'municipal']];
const webUrl = u => u && /^https?:\/\//i.test(u) ? esc(u) : '';
function outLinks(e){
  const tickets = webUrl(e.tickets), site = webUrl(e.web), source = safeUrl(e.url);
  let agenda = AGENDAS.find(([re]) => re.test(e.url || ''))?.[1];
  if (agenda === 'municipal') agenda = t('municipal');
  const links = [];
  if (tickets) links.push([tickets, t('tickets')]);
  if (site && site !== tickets) links.push([site, t('website')]);
  if (!links.length && source) links.push([source, t('moreInfo')]);
  // De agenda is alleen bronvermelding: een klein regeltje, geen knop, anders lijkt het een sponsor.
  return {buttons: links.map(([url, label], i) => `<a${i ? '' : ' class="main"'} href="${url}" target="_blank" rel="noopener">${label}</a>`).join(''),
    source: agenda && source ? `<p class="src">${t('source')}<a href="${source}" target="_blank" rel="noopener">${agenda}</a></p>` : ''};
}
let shownEvent = null;
function showEvent(e){
  shownEvent = e;
  if (!agenda.details) loadDetails();
  const k = keyOf(e), route = `https://www.google.com/maps/dir/?api=1&destination=${e.lat},${e.lon}`;
  const many = (byKey.get(k) || []).length > 1;
  const endT = !isLong(e) && !begun(e) && !many && !moreShows(e) && e.end && !e.allDay ? t('until', clock(evEnd(e))) : '';
  const same = x => evenId(x) === evenId(e) || (normTxt(x.title) === normTxt(e.title) && (x.place === e.place || catOf(e) === 'film'));
  const ahead = uniq(upcoming(agenda.events)).filter(x => keyOf(x) !== k);
  const here = cinemas(e), film = catOf(e) === 'film';
  const dates = bundle(ahead.filter(x => same(x) && !(film && filmKey(x) === filmKey(e)))).slice(0, 12);
  const ids = new Set(), more = ahead.filter(x => !same(x) && venueOf(x) === venueOf(e) && !ids.has(evenId(x)) && ids.add(evenId(x))).slice(0, 12);
  const out = outLinks(e);
  openDetail(`${photo(e, 'hero')}<div class="dbody">
    ${kindOf(e) ? `<span class="kind">${esc(kindOf(e))}</span>` : ''}
    <h1>${esc(e.title)}</h1>
    <div class="facts">
      <div>${ICON.clock}<span>${esc(fmtWhen(e) + endT)}${isLong(e) ? t('checkSite') : ''}</span></div>
      <div>${ICON.pin}<span>${esc(e.place || '')}${e.city && e.city !== 'Amsterdam' ? ', ' + esc(e.city) : ''} · ${distOf(e)}${fromMe() ? t('fromYou') : esc(t('fromPlace', startName()))}${askLocation(t('useMyLoc'))}</span></div>
      ${e.price != null || e.soldOut ? `<div>${ICON.tag}<span>${esc([fmtPrice(e.price), e.soldOut ? t('soldOut') : ''].filter(Boolean).join(' · '))}</span></div>` : ''}
    </div>
    ${e.desc ? `<p>${esc(e.desc)}</p>` : ''}
    <div class="acts">
      ${out.buttons}
      <button type="button" data-save="${esc(k)}" data-text aria-pressed="${saved.has(k)}">${ICON.heart} ${saved.has(k) ? t('saved') : t('save')}</button>
      <a href="${route}" target="_blank" rel="noopener">${ICON.route} ${t('route')}</a>
      <button type="button" data-onmap="${e._i}">${ICON.map} ${t('onMap')}</button>
      <button type="button" data-share="${e._i}">${ICON.share} ${t('share')}</button>
    </div>
    ${here.length > 1 ? `<h2>${esc(t('pickCinema', dayWd(evStart(e))))}</h2><ul class="rows">${here.map(cinemaRow).join('')}</ul>` : ''}
    ${dates.length ? `<h2>${t('otherDates')}</h2>${rows(dates)}` : ''}
    ${more.length ? `<h2>${esc(t('alsoAt', e.place || t('thisPlace')))}</h2>${rows(more, true, true)}` : ''}
    ${out.source}
  </div>`, shortId(e));
}

// ---------- tabbladen ----------
function setTab(t){
  tab = t;
  document.body.dataset.tab = t;
  for (const b of $('tabs').querySelectorAll('button')) b.dataset.tab === t ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current');
  $('feed').scrollTop = 0;
  if (picking && t !== 'map' && !isWide()){ picking = false; document.body.classList.remove('picking'); }
  // Naar de kaart: gecentreerd op de gekozen plaats, tenzij de kaart daar al staat.
  if (t === 'map'){ map.resize(); if (mapFitFor !== where && !selected) fitWhere(false); }
  render();
}
function savedLabel(){ const n = savedEvents().length; $('savedlabel').textContent = n ? t('savedN', n) : t('saved'); }
function render(){
  savedLabel(); drawChips();
  if (tab === 'saved') renderSaved(); else renderFeed();
  updateMap();
  renderCarousel(true);
}
function keepScroll(fn){ const y = $('feed').scrollTop; fn(); $('feed').scrollTop = y; }
$('tabs').addEventListener('click', e => { const b = e.target.closest('button'); if (b) setTab(b.dataset.tab); });

// ---------- keuzes: filterbalk met menu's (Wanneer, Categorie, Voor wie) ----------
// Werking naar voorbeeld van ticketapps: één balk met keuzemenu's, links "Wis filters" zodra er iets anders dan de start gekozen is.
const filtersOn = () => when !== defaultWhen() || cat !== 'all' || !!aud;
function drawChips(){
  const wl = when === 'date' ? dateText(true) : WHEN.find(w => w.id === when).label;
  const a = AUD.find(v => v.id === aud);
  const btn = (id, icon, label, on) => `<button type="button" class="fb${on ? ' on' : ''}" data-menu="${id}" aria-haspopup="menu" aria-expanded="${menuId === id}">${icon}<span>${esc(label)}</span>${ICON.caret}</button>`;
  setHtml('bar', (filtersOn() ? `<button type="button" class="fb clear" data-clearfilters>${ICON.x}<span>${t('clearFilters')}</span></button>` : '') +
    btn('when', ICON.cal, wl, when !== defaultWhen()) +
    btn('cat', ICON.cat, cat === 'all' ? t('category') : CAT[cat].label, cat !== 'all') +
    btn('aud', ICON.people, aud ? a.short || a.label : t('forWhom'), !!aud));
  $('langcode').textContent = lang.toUpperCase();
}
// Alleen opnieuw tekenen als er iets veranderd is: dat scheelt rekenwerk en houdt de focus en scrollpositie.
function setHtml(id, html){ const el = $(id); if (el._html !== html){ el.innerHTML = html; el._html = html; } }
function choose(c){
  if (c.when) when = c.when;
  if (c.dates){ dates = c.dates; when = 'date'; }
  if (c.cat) cat = c.cat;
  if (c.aud !== undefined){ aud = c.aud; store.set('aud2', aud); }
  store.set('keuze', {day: dayKey(new Date()), when, cat, dates: when === 'date' ? dates : null});
  clearQuery(); feedLimit = PAGE; longAll = false; openDays.clear(); markSelected(null);
  if (tab === 'saved') setTab('feed'); else { $('feed').scrollTop = 0; render(); }
  $('bar').scrollLeft = 0;   // Wis filters staat links: laat die zien
}
function onChoice(t){
  const w = t.closest('[data-when]'), c = t.closest('[data-type]'), a = t.closest('[data-aud]');
  if (w) choose({when: w.dataset.when}); else if (c) choose({cat: c.dataset.type}); else if (a) choose({aud: a.dataset.aud});
  return !!(w || c || a);
}
// De gekozen plaats blijft staan bij Wis filters.
const clearFilters = () => choose({when: defaultWhen(), cat: 'all', aud: ''});

// ---------- keuzemenu's ----------
let menuId = null, menuAnchor = null;
const mItem = (attr, label, on, icon = '', extra = '') =>
  `<button type="button" role="menuitemradio" aria-checked="${!!on}" ${attr}><span class="ck">${on ? ICON.check : ''}</span>${icon}<span class="ml">${esc(label)}</span>${extra}</button>`;
const mSep = '<hr>';
// Plaatsen voor het plaatsmenu: de tien grootste steden en de plaatsen rond Amsterdam. Alleen plaatsen met evenementen staan in het menu.
const PLACES = [['Amsterdam', 52.3702, 4.8952], ['Rotterdam', 51.9225, 4.4792], ['Den Haag', 52.0705, 4.3007], ['Utrecht', 52.0907, 5.1214],
  ['Eindhoven', 51.4416, 5.4697], ['Groningen', 53.2194, 6.5665], ['Tilburg', 51.5555, 5.0913], ['Almere', 52.3508, 5.2647], ['Breda', 51.5719, 4.7683],
  ['Nijmegen', 51.8126, 5.8372], ['Amstelveen', 52.3027, 4.8587], ['Diemen', 52.339, 4.959], ['Haarlem', 52.3874, 4.6462], ['Zaandam', 52.442, 4.8292],
  ['Hilversum', 52.2292, 5.1669], ['Laren', 52.256, 5.227], ['Bussum', 52.274, 5.162], ['Naarden', 52.296, 5.162], ['Muiden', 52.33, 5.069],
  ['Weesp', 52.307, 5.042], ['Aalsmeer', 52.263, 4.762], ['Uithoorn', 52.238, 4.826], ['Hoofddorp', 52.303, 4.689], ['Purmerend', 52.505, 4.959]]
  .map(([name, lat, lon]) => ({type: 'city', name, lat, lon}));
let placeN = null;   // evenementen binnen 4 km per plaats, na het laden van de agenda
function placeCount(p){
  if (!placeN){
    placeN = {};
    const now = new Date();
    for (const q of PLACES) placeN[q.name] = agenda.events.filter(e => evEnd(e) > now && km(e, q) <= 4).length;
  }
  return placeN[p.name] || 0;
}
const MIN_EVENTS = 3;
function placeItems(list){
  return list.map(p => placeCount(p) >= MIN_EVENTS
    ? mItem(`data-city="${esc(p.name)}"`, p.name, where.type === 'city' && where.name === p.name, ICON.city)
    : `<button type="button" role="menuitem" aria-disabled="true" disabled><span class="ck"></span>${ICON.city}<span class="ml">${esc(p.name)}</span><small>${t('noAgendaYet')}</small></button>`).join('');
}
function menuHtml(id){
  if (id === 'when') return WHEN.map(w => mItem(`data-when="${w.id}"`, w.label, when === w.id)).join('') + mSep +
    mItem('data-pickdate', when === 'date' ? dateText(true) : t('pickDate'), when === 'date', ICON.cal);
  if (id === 'cat') return mItem('data-type="all"', t('all'), cat === 'all') +
    CATS.map(c => mItem(`data-type="${c.id}"`, c.label, cat === c.id, `<i class="dot" style="--c:${c.c}">${svgIc(c.ic, 14)}</i>`)).join('');
  if (id === 'aud') return AUD.map(a => mItem(`data-aud="${a.id}"`, a.label, aud === a.id)).join('');
  if (id === 'lang') return LANGS.map(([k, name]) => mItem(`data-lang="${k}"`, name, lang === k)).join('');
  if (id === 'loc') return mItem('data-loc="me"', t('myLoc'), where.type === 'me', ICON.target) + mItem('data-pickmap', t('pickOnMap'), false, ICON.map) + mSep +
    `<div id="cityres">${placeItems(PLACES.filter(p => placeCount(p) >= MIN_EVENTS))}</div>` + mSep +
    `<form id="cityform" role="search">${ICON.search}<input id="cityq" type="search" placeholder="${esc(t('searchCities'))}" aria-label="${esc(t('searchCities'))}" autocomplete="off" enterkeyhint="search"></form>`;
  return '';
}
function openMenu(id, anchor){
  if (menuId === id){ closeMenu(true); return; }
  closeMenu(false);
  menuId = id; menuAnchor = anchor;
  const m = $('menu');
  m.innerHTML = menuHtml(id);
  m.hidden = false;
  anchor.setAttribute('aria-expanded', 'true');
  placeMenu();
  (m.querySelector('[aria-checked=true]') || m.querySelector('button:not([disabled]),input'))?.focus({preventScroll: true});
}
function placeMenu(){
  if (!menuId) return;
  const m = $('menu'), r = menuAnchor.getBoundingClientRect(), w = Math.min(320, innerWidth - 16);
  m.style.width = '';
  const mw = Math.min(Math.max(m.offsetWidth, 220), w);
  m.style.width = mw + 'px';
  m.style.left = Math.max(8, Math.min(r.left, innerWidth - mw - 8)) + 'px';
  m.style.top = r.bottom + 6 + 'px';
  m.style.maxHeight = Math.max(160, innerHeight - r.bottom - 16) + 'px';
}
function closeMenu(focusBack){
  if (!menuId) return;
  const a = menuAnchor;
  $('menu').hidden = true; $('menu').innerHTML = '';
  menuId = null; menuAnchor = null;
  if (a?.isConnected){ a.setAttribute('aria-expanded', 'false'); if (focusBack) a.focus({preventScroll: true}); }
}
document.addEventListener('click', e => {
  const b = e.target.closest('[data-menu]');
  if (b){ openMenu(b.dataset.menu, b); return; }
  if (e.target.closest('[data-clearfilters]')){ closeMenu(false); clearFilters(); return; }
  if (menuId && !e.target.closest('#menu')) closeMenu(false);
});
$('menu').addEventListener('click', e => {
  const tg = e.target;
  if (tg.closest('[data-when],[data-type],[data-aud]')){ const id = menuId; closeMenu(false); onChoice(tg); focusBar(id); return; }
  if (tg.closest('[data-pickdate]')){ closeMenu(false); openDateSheet(); return; }
  const loc = tg.closest('[data-loc]'), city = tg.closest('[data-city]');
  if (loc){ closeMenu(true); if (tab === 'saved') setTab('feed'); locate(true); return; }
  if (city){ closeMenu(true); if (tab === 'saved') setTab('feed'); setWhere({...PLACES.find(p => p.name === city.dataset.city)}); return; }
  if (tg.closest('[data-pickmap]')){ closeMenu(false); startPick(); return; }
  if (tg.closest('[data-lang]')) closeMenu(true);   // de taal zelf wisselt in setLang
});
$('menu').addEventListener('input', e => {
  if (e.target.id !== 'cityq') return;
  const q = normTxt(e.target.value.trim());
  $('cityres').innerHTML = placeItems(q ? PLACES.filter(p => normTxt(p.name).includes(q)) : PLACES.filter(p => placeCount(p) >= MIN_EVENTS));
});
// Een plaats die niet in de lijst staat: zoeken via OpenStreetMap.
$('menu').addEventListener('submit', async e => {
  e.preventDefault();
  const q = $('cityq').value.trim(); if (!q) return;
  const hit = PLACES.find(p => normTxt(p.name) === normTxt(q) && placeCount(p) >= MIN_EVENTS);
  if (hit){ closeMenu(true); setWhere({...hit}); return; }
  try {
    const r = await fetch(`https://nominatim.openstreetmap.org/search?format=json&limit=1&accept-language=${DICT[lang].nominatim}&q=${encodeURIComponent(q)}`);
    const [res] = await r.json();
    if (!res){ toast(t('notFound', q)); return; }
    closeMenu(true);
    if (tab === 'saved') setTab('feed');
    setWhere({type: 'place', lat: +res.lat, lon: +res.lon, name: (res.display_name || q).split(',')[0]});
  } catch { toast(t('searchFail')); }
});
function focusBar(id){ $('bar').querySelector(`[data-menu="${id}"]`)?.focus({preventScroll: true}); }
$('menu').addEventListener('keydown', e => {
  if (!['ArrowDown', 'ArrowUp'].includes(e.key) || e.target.id === 'cityq' && e.key === 'ArrowUp') return;
  const items = [...$('menu').querySelectorAll('button:not([disabled]),input')], i = items.indexOf(document.activeElement);
  items[(i + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length]?.focus();
  e.preventDefault();
});
addEventListener('resize', placeMenu);
$('feed').addEventListener('scroll', () => closeMenu(false), {passive: true});

// ---------- kalender: één dag of van t/m ----------
let dateMode = 'one';
function setDateMode(m){
  dateMode = m;
  for (const b of $('dmode').querySelectorAll('button')) b.setAttribute('aria-pressed', b.dataset.dmode === m);
  $('dtobox').hidden = m !== 'range';
  $('dfromlbl').textContent = m === 'range' ? t('dateFrom') : t('dateOn');
}
function openDateSheet(){
  const today = isoDay(new Date()), last = agenda.events.reduce((mx, e) => e.start > mx ? e.start : mx, today).slice(0, 10);
  for (const id of ['dfrom', 'dto']){ $(id).min = today; $(id).max = last; }
  $('dfrom').value = dates?.from >= today ? dates.from : today;
  $('dto').value = dates?.to >= today ? dates.to : $('dfrom').value;
  setDateMode(dates && dates.from !== dates.to ? 'range' : 'one');
  openSheet('datesheet');
}
$('dmode').addEventListener('click', e => { const b = e.target.closest('[data-dmode]'); if (b) setDateMode(b.dataset.dmode); });
$('dfrom').addEventListener('change', () => { if ($('dto').value < $('dfrom').value) $('dto').value = $('dfrom').value; });
$('dgo').addEventListener('click', () => {
  const from = $('dfrom').value; if (!from) return;
  const to = dateMode === 'range' && $('dto').value > from ? $('dto').value : from;
  closeSheet($('datesheet'));
  choose({dates: {from, to}});
  focusBar('when');
});

function openSheet(id){ $(id).classList.add('open'); $(id).opener = document.activeElement?.id; $(id).querySelector('button').focus(); }
function closeSheet(s){ s.classList.remove('open'); if (s.opener) $(s.opener)?.focus({preventScroll: true}); }
document.querySelectorAll('.sheet').forEach(s => s.addEventListener('click', e => { if (e.target === s) closeSheet(s); }));
addEventListener('keydown', e => {
  if (e.key !== 'Escape') return;
  if (menuId) return closeMenu(true);
  const s = document.querySelector('.sheet.open');
  if (s) closeSheet(s); else if (picking) stopPick(); else closeDetail();
});
new ResizeObserver(() => document.documentElement.style.setProperty('--top', $('top').offsetHeight + 'px')).observe($('top'));

// ---------- klikken in lijst, kaartrij en detail ----------
async function onClick(ev){
  const t = ev.target;
  if (t.closest('[data-close]')) return closeDetail();
  if (onChoice(t)) return;
  const sv = t.closest('[data-save]');
  if (sv){
    const k = sv.dataset.save, on = !saved.has(k);
    on ? saved.add(k) : saved.delete(k);
    store.set('saved', [...saved]);
    document.querySelectorAll(`[data-save="${CSS.escape(k)}"]`).forEach(b => {
      b.setAttribute('aria-pressed', on);
      if ('text' in b.dataset) b.innerHTML = `${ICON.heart} ${on ? t('saved') : t('save')}`;
    });
    savedLabel();
    if (tab === 'saved' && !detailOpen) keepScroll(renderSaved);
    return;
  }
  const om = t.closest('[data-onmap]');
  if (om){
    const e = agenda.events[+om.dataset.onmap];
    closeDetail();
    if (!isWide()) setTab('map');
    // Valt het evenement buiten de gekozen periode of soort, toon het dan toch.
    markSelected(mapGroups.find(g => g.evs.some(x => keyOf(x) === keyOf(e))) || {id: '', lat: e.lat, lon: e.lon, evs: [e]});
    map.easeTo({center: [e.lon, e.lat], zoom: Math.max(map.getZoom(), 15), padding: mapPadding(), duration: 600});
    renderCarousel(true);
    return;
  }
  const sh = t.closest('[data-share]');
  if (sh){
    const e = agenda.events[+sh.dataset.share], url = shareUrl(e);
    try {
      if (navigator.share) await navigator.share({title: e.title, text: `${e.title}, ${fmtWhen(e)}${e.place ? t('at', e.place) : ''}`, url});
      else { await navigator.clipboard.writeText(url); toast(t('copied')); }
    } catch {}
    return;
  }
  const so = t.closest('[data-sort]'), day = t.closest('[data-day]');
  if (so){ sort = so.dataset.sort; store.set('sort', sort); keepScroll(renderFeed); $('feed').querySelector(`[data-sort=${sort}]`)?.focus({preventScroll: true}); return; }
  if (day){ openDays.add(day.dataset.day); keepScroll(renderFeed); return; }
  if (t.closest('[data-longall]')){ longAll = true; keepScroll(renderFeed); return; }
  if (t.closest('[data-more]')){ feedLimit += PAGE; keepScroll(renderFeed); return; }
  if (t.closest('[data-goams]')) return setWhere(AMS);
  if (t.closest('[data-retry]')) return loadAgenda();
  if (t.closest('[data-clearq]')){ clearQuery(); render(); return; }
  const c = t.closest('[data-ev]');
  if (c) showEvent(agenda.events[+c.dataset.ev]);
}
$('detail').addEventListener('click', e => {
  if (!e.target.closest('[data-locate]')) return;
  const open = shownEvent;
  locate(true, () => open && showEvent(open));
});
$('feed').addEventListener('click', e => { if (e.target.closest('[data-locate]')) locate(true); });
['feed', 'carousel', 'detail'].forEach(id => $(id).addEventListener('click', onClick));

// ---------- locatie ----------
// Knop om de locatie te delen; verdwijnt zodra die bekend is. De locatie blijft in de browser.
const askLocation = label => me || !navigator.geolocation ? '' : `<button class="ask" type="button" data-locate>${ICON.pin} ${label}</button>`;
// Op de kaart: naar je eigen plek, ook als je buiten de stad bent.
function goToMe(){
  locate(true, () => map.easeTo({center: [me.lon, me.lat], zoom: Math.max(map.getZoom(), 14), padding: mapPadding(), duration: 700}));
}
function setMe(lat, lon){
  me = {lat, lon};
  store.set('loc', {lat: +lat.toFixed(3), lon: +lon.toFixed(3)});
  if (!meMarker){ const el = document.createElement('div'); el.className = 'me'; meMarker = new maplibregl.Marker({element: el}); }
  meMarker.setLngLat([lon, lat]).addTo(map);
}
function setWhere(w){
  where = w;
  $('locname').textContent = w.name;
  clearQuery();
  feedLimit = PAGE; openDays.clear(); markSelected(null); $('feed').scrollTop = 0;
  fitWhere(true);
  render();
}
function locate(manual, then){
  if (!navigator.geolocation){ noLoc(manual); return; }
  navigator.geolocation.getCurrentPosition(pos => {
    const {latitude: lat, longitude: lon} = pos.coords;
    setMe(lat, lon);
    if (!manual && where.type !== 'me' && !where.auto){ keepScroll(render); return; }
    const next = isFar(me) ? farFrom(me) : {type: 'me', lat, lon, name: t('aroundMe')};
    // Is iemand al aan het zoeken of scrollen, onderbreek dat dan niet.
    if (!manual && (query || detailOpen || selected || tab !== 'feed' || $('feed').scrollTop > 40)){ where = next; $('locname').textContent = next.name; return; }
    setWhere(next);
    then?.();
  }, () => noLoc(manual), {enableHighAccuracy: false, maximumAge: 5 * 60 * 1000, timeout: 8000});
}
function noLoc(manual){ if (manual) toast(t('noLoc')); }
// Kiezen op de kaart: verschuif de kaart en tik op "Hier kijken".
let picking = false;
function startPick(){
  picking = true; markSelected(null);
  document.body.classList.add('picking');
  if (!isWide()) setTab('map'); else renderCarousel(true);
}
function stopPick(){ picking = false; document.body.classList.remove('picking'); renderCarousel(true); }
function pickHere(){
  const c = map.getCenter(), spot = {lat: c.lat, lon: c.lng};
  const near = PLACES.filter(p => placeCount(p) >= MIN_EVENTS).sort((a, b) => km(spot, a) - km(spot, b))[0];
  stopPick();
  setWhere(near && km(spot, near) < 1.5 ? {...near} : {type: 'place', ...spot, name: t('mapSpot')});
  if (!isWide()) setTab('feed');
}

// ---------- zoeken in evenementen ----------
function clearQuery(){ query = null; $('q').value = ''; $('clear').style.display = 'none'; }
function findEvents(q){
  const words = normTxt(q).split(/\s+/).filter(Boolean);
  return uniq(upcoming(agenda.events.filter(e => { const t = normTxt([e.title, e.place, e.kind, kindOf(e)].join(' ')); return words.every(w => t.includes(w)); })));
}
$('search').addEventListener('submit', e => {
  e.preventDefault();
  const q = $('q').value.trim(); $('q').blur();
  if (!q){ query = null; render(); return; }
  query = {q, evs: findEvents(q)};
  markSelected(null); feedLimit = PAGE; $('feed').scrollTop = 0;
  if (tab === 'saved') setTab('feed'); else render();
  if (query.evs.length){
    const lons = query.evs.map(x => x.lon), lats = query.evs.map(x => x.lat);
    map.fitBounds([[Math.min(...lons), Math.min(...lats)], [Math.max(...lons), Math.max(...lats)]], {padding: mapPadding(), duration: 700, maxZoom: 15});
  }
  if (query.evs.length === 1) showEvent(query.evs[0]);
});
const endSearch = () => { const had = query; clearQuery(); if (had){ render(); fitWhere(true); } };
$('q').addEventListener('input', () => { $('clear').style.display = $('q').value ? 'grid' : 'none'; if (!$('q').value) endSearch(); });
$('clear').addEventListener('click', () => { endSearch(); $('q').focus(); });

// ---------- als app installeren ----------
let installEvt = null;
addEventListener('beforeinstallprompt', e => { e.preventDefault(); installEvt = e; if (tab !== 'map') keepScroll(render); });
addEventListener('appinstalled', () => { installEvt = null; toast(t('installed')); });
$('feed').addEventListener('click', async e => {
  if (!e.target.closest('[data-install]') || !installEvt) return;
  installEvt.prompt();
  try { await installEvt.userChoice; } catch {}
  installEvt = null; keepScroll(render);
});
if ('serviceWorker' in navigator){
  addEventListener('load', () => navigator.serviceWorker.register('sw.js').catch(() => {}));
  // Staat er een nieuwe versie van de app klaar, dan één keer herladen: zo zie je die meteen en niet pas de keer erna.
  const hadSW = !!navigator.serviceWorker.controller;
  let herladen = false;
  navigator.serviceWorker.addEventListener('controllerchange', () => { if (hadSW && !herladen && !detailOpen){ herladen = true; location.reload(); } });
}

// ---------- taal wisselen ----------
function setLang(l){
  if (l === lang) return;
  lang = l; store.set('lang', l);
  applyLabels(); applyStatic();
  if (where.type === 'me') where = {...where, name: t('aroundMe')};
  $('locname').textContent = where.name;
  closeMenu(false);
  keepScroll(render);
  if (detailOpen && shownEvent) showEvent(shownEvent);
}
document.addEventListener('click', e => { const b = e.target.closest('[data-lang]'); if (b) setLang(b.dataset.lang); });

// ---------- start ----------
async function loadAgenda(quiet = false){
  if (!quiet){ loadState = 'loading'; render(); }
  try {
    const r = await fetch('events.json'), d = await r.json();
    if (!r.ok || !Array.isArray(d.events)) throw new Error('Geen agenda');
    d.events.forEach((e, i) => { e._di = i; });   // plek in details.json
    d.events = d.events.filter(e => e.title && typeof e.lat === 'number' && typeof e.lon === 'number' && !isNaN(evStart(e)));
    agenda = d; placeN = null; byKey = new Map(); films = new Map(); titleDays = new Map();
    const put = (m, k, e) => m.has(k) ? m.get(k).push(e) : m.set(k, [e]);
    d.events.forEach((e, i) => { 
      e._i = i; put(byKey, keyOf(e), e);
      if (catOf(e) === 'film') put(films, filmKey(e), e);
      const t = normTxt(e.title); if (!titleDays.has(t)) titleDays.set(t, new Set());
      titleDays.get(t).add(e.start.slice(0, 10));
    });
    borrowFilm(d.events);
    agenda.names = (d.sources || []).filter(v => d.events.some(e => e.src === v.id)).map(v => v.name).join(', ');
    agenda.gen = d.generated ? new Date(d.generated) : null;
    agenda.details = d.split ? null : true;   // op de site staan beschrijving en links in details.json
    loadState = 'ok';
    migrateSaved();
    if (where.far && lastLoc){ const p = me || lastLoc; where = isFar(p) ? farFrom(p) : {type: 'me', lat: p.lat, lon: p.lon, name: t('aroundMe')}; $('locname').textContent = where.name; }
    if (quiet) return keepScroll(render);
    fitWhere(false);
  } catch { if (quiet) return; loadState = 'error'; }
  render();
  openFromHash();
  if (agendaNieuw){ agendaNieuw = false; loadAgenda(true); }
  setTimeout(loadDetails, 0);
}
// Niet elke bioscoop levert beeld en tekst: leen die van dezelfde film elders.
function borrowFilm(evs){
  const best = {}, cine = evs.filter(e => catOf(e) === 'film');
  for (const e of cine){ const b = best[normTxt(e.title)] ||= {}; b.img ||= e.img; b.desc ||= e.desc; }
  for (const e of cine){ e.img ||= best[normTxt(e.title)].img; e.desc ||= best[normTxt(e.title)].desc; }
}
// Beschrijving en links staan apart (details.json): de lijst staat er zo sneller, de details komen op de achtergrond.
function loadDetails(){
  if (loadState !== 'ok' || agenda.details) return Promise.resolve();
  const a = agenda, gen = a.generated;
  const get = url => fetch(url).then(r => r.ok ? r.json() : Promise.reject(new Error('details')));
  return a.details ||= get('details.json')
    .then(x => x.generated === gen ? x : get('details.json?v=' + encodeURIComponent(gen)))
    .then(x => {
      if (x.generated !== gen) throw new Error('details');
      for (const e of a.events){
        const rij = x.d[e._di] || [];
        x.fields.forEach((k, j) => { if (rij[j]) e[k] = rij[j]; });
      }
      borrowFilm(a.events);
      a.details = true;
      if (a === agenda && detailOpen && shownEvent){ const y = $('detail').scrollTop; showEvent(shownEvent); $('detail').scrollTop = y; }
    })
    .catch(() => { a.details = null; });
}
let agendaNieuw = false;
// De service worker opent de bewaarde agenda direct; staat er online een nieuwere, dan laden we die stil in.
navigator.serviceWorker?.addEventListener('message', e => {
  if (e.data?.type !== 'agenda') return;
  if (loadState === 'ok') loadAgenda(true); else agendaNieuw = true;
});
// De app blijft op een telefoon soms dagen open: op een nieuwe dag opnieuw beginnen met een verse agenda.
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible' && !detailOpen && dayKey(new Date()) !== bootDay) location.reload();
});
applyStatic();
$('locname').textContent = where.name;
loadAgenda();
locate(false);
}
