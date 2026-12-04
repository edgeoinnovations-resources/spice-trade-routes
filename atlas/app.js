import * as maplibregl from './vendor/maplibre-gl.mjs';
import { parquetReadObjects } from './vendor/hyparquet.mjs';

/* ------------------------------------------------------------------ data */
const DATA = 'data/';
const PALETTE = ['#c0392b', '#1f6f8b', '#d4870f', '#6c3483', '#13866f', '#a04000', '#2e4a7d',
  '#b5367a', '#5d7a12', '#7b4b2a', '#0e7c9e', '#8e2c48', '#3f6d4e', '#9a6b00', '#4b3f8f'];
const MODE_LABEL = { sea_coastal: 'coastal sailing', sea_open: 'open-sea crossing', land: 'overland',
  river: 'river', unknown: 'route not specified', mixed: 'mixed' };
const TYPE_LABEL = { port: 'Port', emporium: 'Emporium', production_region: 'Spice-producing region',
  inland_city: 'Inland city', island: 'Island', region: 'Region', cape: 'Cape', strait: 'Strait' };

/* Spice families: [id, label, colour, matcher]. First match wins; 'other' catches the rest. */
const SPICE_FAMS = [
  ['pepper', 'Pepper', '#c62828', /pepper|cubeb|grains? of paradise|malagueta|maniguette/],
  ['cloves', 'Cloves', '#7a3fb0', /clove/],
  ['nutmeg', 'Nutmeg & mace', '#e8730c', /nutmeg|\bmace\b/],
  ['cinnamon', 'Cinnamon & cassia', '#8b4a1f', /cinnamon|cassia|malabath|canell/],
  ['ginger', 'Ginger, cardamom, turmeric', '#b8930a', /ginger|galang|galing|turmeric|curcuma|cardamom|zedoary|amomum/],
  ['incense', 'Frankincense, myrrh, resins', '#0f8f6f', /frankincense|myrrh|incense|bdellium|storax|benzoin|balsam|mastic|copal|resin|olibanum/],
  ['woods', 'Sandalwood, aloeswood, camphor', '#2468b4', /sandal|aloes?[- ]?wood|\baloes\b|agarwood|eaglewood|camphor|lakawood|gharu/],
  ['aromatics', 'Musk, nard, perfumes', '#d0408f', /nard|costus|musk|ambergris|perfume|aromatic|rose ?water|putchuk|civet/],
  ['other', 'Other & unnamed spices', '#3d4a5c', /./],
];
const FAM = Object.fromEntries(SPICE_FAMS.map(([id, label, color]) => [id, { id, label, color }]));
const famOf = name => SPICE_FAMS.find(f => f[3].test(String(name).toLowerCase()))[0];
const CTX_COLOR = '#8d877a';
/* Eras used for the timeline bands and the badge on each route. */
const ERAS = [
  [-3500, -1200, 'Bronze Age', '#b9a27a'],
  [-1200, -330, 'Iron Age empires', '#a8b07a'],
  [-330, 300, 'Hellenistic & Roman', '#7fae9b'],
  [300, 650, 'Late Antiquity', '#7aa3b8'],
  [650, 1000, 'Early Islamic & Tang', '#8c93c4'],
  [1000, 1250, 'Song, Chola & Fatimid', '#a98ac0'],
  [1250, 1498, 'Mongol to Ming', '#c389a8'],
  [1498, 1600, 'Portuguese century', '#d08b7a'],
  [1600, 1800, 'Company era', '#d3a15f'],
  [1800, 2000, 'Modern', '#a9a39a'],
];
const T_MIN = -3500, T_MAX = 2000;
const eraOf = y => ERAS.find(e => y < e[1]) || ERAS[ERAS.length - 1];

function clean(v) {
  if (typeof v === 'bigint') return Number(v);
  if (Array.isArray(v)) return v.map(clean);
  return v;
}
async function readParquet(path) {
  // Fetch the whole file: some static hosts (GitHub Pages) compress responses, which breaks
  // byte-range reads. Every per-book file is under 1 MB, so a full download is cheap.
  const res = await fetch(DATA + path);
  if (!res.ok) throw new Error(`${path}: HTTP ${res.status}`);
  const file = await res.arrayBuffer();
  const rows = await parquetReadObjects({ file });
  return rows.map(r => {
    const o = {};
    for (const [k, v] of Object.entries(r)) if (k !== 'bbox') o[k] = clean(v);
    return o;
  });
}
const fc = (rows, props = r => r) => ({
  type: 'FeatureCollection',
  features: rows.map(r => { const { geometry, ...p } = r; return { type: 'Feature', geometry, properties: props(p) }; }),
});
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

const state = { books: [], chapters: [], book: null, bookData: null, chapterKey: null, routeKey: null, cache: {},
  spiceMode: 'emph', spiceFam: null, time: null, span: null };

/* ------------------------------------------------------------------ map */
const glyphs = location.href.replace(/[#?].*$/, '').replace(/[^/]*$/, '') + 'fonts/{fontstack}/{range}.pbf';
const map = new maplibregl.Map({
  container: 'map',
  center: [75, 12], zoom: 2.4, minZoom: 1.2, maxZoom: 11,
  attributionControl: { compact: true, customAttribution: 'Basemap: Natural Earth' },
  style: {
    version: 8, glyphs,
    sources: {}, layers: [{ id: 'bg', type: 'background', paint: { 'background-color': '#c9d8d6' } }],
  },
});
map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
map.addControl(new maplibregl.ScaleControl({ maxWidth: 120 }), 'bottom-right');

function graticule() {
  const f = [];
  for (let lon = -180; lon <= 180; lon += 15) f.push([[lon, -80], [lon, 80]]);
  for (let lat = -75; lat <= 75; lat += 15) { const l = []; for (let lon = -180; lon <= 180; lon += 5) l.push([lon, lat]); f.push(l); }
  return { type: 'FeatureCollection', features: f.map(c => ({ type: 'Feature', geometry: { type: 'LineString', coordinates: c }, properties: {} })) };
}

function arrowImage() {
  const s = 24, c = document.createElement('canvas'); c.width = c.height = s;
  const g = c.getContext('2d'); g.fillStyle = '#000';
  g.beginPath(); g.moveTo(4, 5); g.lineTo(20, 12); g.lineTo(4, 19); g.lineTo(9, 12); g.closePath(); g.fill();
  return g.getImageData(0, 0, s, s);
}

const LEG_MODES = [
  ['sea_coastal', null], ['sea_open', [4, 2]], ['land', [1.2, 1.4]], ['river', [0.2, 1.6]], ['unknown', [3, 1, 0.5, 1]],
];

async function initMap() {
  const [land, lakes, rivers] = await Promise.all(
    ['basemap_land', 'basemap_lakes', 'basemap_rivers'].map(n => readParquet(n + '.parquet')));
  map.addSource('land', { type: 'geojson', data: fc(land) });
  map.addSource('lakes', { type: 'geojson', data: fc(lakes) });
  map.addSource('rivers', { type: 'geojson', data: fc(rivers) });
  map.addSource('grat', { type: 'geojson', data: graticule() });
  map.addLayer({ id: 'grat', type: 'line', source: 'grat', paint: { 'line-color': '#aebfbd', 'line-width': 0.6 } });
  map.addLayer({ id: 'land', type: 'fill', source: 'land', paint: { 'fill-color': '#efe6d0' } });
  map.addLayer({ id: 'coast', type: 'line', source: 'land', paint: { 'line-color': '#9a8a6a', 'line-width': 0.7 } });
  map.addLayer({ id: 'lakes', type: 'fill', source: 'lakes', paint: { 'fill-color': '#c9d8d6', 'fill-outline-color': '#9fb3b1' } });
  map.addLayer({ id: 'rivers', type: 'line', source: 'rivers', paint: { 'line-color': '#9fb8c0', 'line-width': ['interpolate', ['linear'], ['zoom'], 2, 0.4, 6, 1.2] } });

  map.addImage('arrow', arrowImage(), { sdf: true });
  const empty = { type: 'FeatureCollection', features: [] };
  map.addSource('legs', { type: 'geojson', data: empty, promoteId: 'fid' });
  map.addSource('places', { type: 'geojson', data: empty });

  const isCtx = ['boolean', ['get', 'ctx'], false];
  map.addLayer({ id: 'legs-glow', type: 'line', source: 'legs', filter: ['==', ['get', 'glow'], true],
    layout: { 'line-join': 'round', 'line-cap': 'round' },
    paint: { 'line-color': ['get', 'color'], 'line-width': 15, 'line-blur': 9,
      'line-opacity': ['case', ['boolean', ['feature-state', 'dim'], false], 0.04, 0.42] } });
  map.addLayer({ id: 'legs-halo', type: 'line', source: 'legs',
    layout: { 'line-join': 'round', 'line-cap': 'round' },
    paint: { 'line-color': '#fffdf7', 'line-width': ['case', ['boolean', ['feature-state', 'hl'], false], 10, isCtx, 0, 6], 'line-opacity': ['case', ['boolean', ['feature-state', 'dim'], false], 0.15, 0.85] } });
  for (const [mode, dash] of LEG_MODES) {
    const paint = {
      'line-color': ['get', 'color'],
      'line-width': ['case', ['boolean', ['feature-state', 'hl'], false], 5.5, isCtx, 1.3, 3.2],
      'line-opacity': ['case', ['boolean', ['feature-state', 'dim'], false], 0.18, isCtx, 0.6, 0.95],
    };
    if (dash) paint['line-dasharray'] = dash;
    map.addLayer({ id: 'legs-' + mode, type: 'line', source: 'legs',
      filter: mode === 'unknown' ? ['!', ['in', ['get', 'mode'], ['literal', ['sea_coastal', 'sea_open', 'land', 'river']]]] : ['==', ['get', 'mode'], mode],
      layout: { 'line-join': 'round', 'line-cap': dash ? 'butt' : 'round' }, paint });
  }
  map.addLayer({ id: 'legs-arrows', type: 'symbol', source: 'legs',
    layout: { 'symbol-placement': 'line', 'symbol-spacing': 140, 'icon-image': 'arrow', 'icon-size': ['case', isCtx, 0.36, 0.55],
      'icon-allow-overlap': true, 'icon-rotation-alignment': 'map' },
    paint: { 'icon-color': ['get', 'color'], 'icon-opacity': ['case', ['boolean', ['feature-state', 'dim'], false], 0.15, isCtx, 0.55, 1] } });

  const typeColor = ['match', ['get', 'type'], 'production_region', '#4f7a28', 'inland_city', '#8a5a2b',
    ['strait', 'cape'], '#ffffff', 'region', '#4f7a28', '#2b2118'];
  map.addLayer({ id: 'places-dot', type: 'circle', source: 'places',
    paint: {
      'circle-radius': ['match', ['get', 'type'], ['strait', 'cape'], 3.5, ['region'], 6, 5],
      'circle-color': typeColor,
      'circle-stroke-color': ['match', ['get', 'type'], ['strait', 'cape'], '#555', '#ffffff'],
      'circle-stroke-width': 1.5,
      'circle-opacity': ['case', ['get', 'on_route'], 1, 0.75],
    } });
  map.addLayer({ id: 'places-label', type: 'symbol', source: 'places',
    layout: {
      'text-field': ['get', 'name'], 'text-font': ['case', ['in', ['get', 'type'], ['literal', ['strait', 'cape']]], ['literal', ['Noto Sans Italic']], ['literal', ['Noto Sans Bold']]],
      'text-size': ['match', ['get', 'type'], ['strait', 'cape'], 10.5, 12], 'text-offset': [0, 0.9], 'text-anchor': 'top',
      'text-max-width': 9, 'text-optional': true,
    },
    paint: { 'text-color': ['match', ['get', 'type'], ['strait', 'cape'], '#4a5a5c', '#2b2118'], 'text-halo-color': '#fffdf7', 'text-halo-width': 1.6 } });

  // interactions
  const legLayers = LEG_MODES.map(([m]) => 'legs-' + m);
  map.on('mousemove', e => {
    const f = map.queryRenderedFeatures(e.point, { layers: [...legLayers, 'places-dot'] });
    map.getCanvas().style.cursor = f.length ? 'pointer' : '';
    const r = f.find(x => x.layer.id.startsWith('legs-'));
    hoverRoute(r ? r.properties.route_key : null);
  });
  map.on('click', e => {
    const f = map.queryRenderedFeatures(e.point, { layers: ['places-dot', ...legLayers] });
    if (!f.length) return;
    const p = f.find(x => x.layer.id === 'places-dot');
    if (p) return showPlacePopup(p);
    selectRoute(f[0].properties.route_key, false);
  });
}

/* ------------------------------------------------------------------ helpers */
const panel = document.getElementById('panel');
const routesOf = ck => state.bookData.routes.filter(r => r.chapter_key === ck);
const bookChapters = id => state.chapters.filter(c => c.book_id === id).sort((a, b) => a.chapter_order - b.chapter_order);
const chapterNo = c => c.label || (c.number != null ? `Chapter ${c.number}` : '');
const fmtYear = y => y == null ? '' : y < 0 ? `${-y} BCE` : `${y} CE`;
const fmtSpan = (a, b) => {
  a = Math.round(a); b = Math.round(b);
  if (a === b) return fmtYear(a);
  if (a < 0 && b < 0) return `${-a}–${-b} BCE`;
  if (a >= 0 && b >= 0) return `${a}–${b} CE`;
  return `${fmtYear(a)} – ${fmtYear(b)}`;
};
const clampT = y => Math.max(T_MIN, Math.min(T_MAX, y));
const rStart = r => r.period_start == null ? null : clampT(r.period_start);
const rEnd = r => r.period_end == null ? rStart(r) : clampT(Math.max(r.period_end, r.period_start ?? r.period_end));
function routeFams(r) {
  if (!r.fams) {
    const all = [...new Set((r.spices || []).map(famOf))];
    r.fams = all.filter(f => f !== 'other').concat(all.includes('other') ? ['other'] : []);
  }
  return r.fams;
}

function setHash() {
  const p = new URLSearchParams();
  if (state.book) p.set('book', state.book.book_id);
  if (state.chapterKey) p.set('ch', state.chapterKey.split(':')[1]);
  if (state.routeKey) p.set('route', state.routeKey.split(':')[1]);
  history.replaceState(null, '', p.toString() ? '#' + p : location.pathname);
}

/* ------------------------------------------------------------------ book list */
function renderBookList() {
  state.book = null; state.chapterKey = null; state.routeKey = null;
  document.getElementById('chapterbar').hidden = true;
  document.getElementById('spicepanel').hidden = true;
  document.getElementById('timeline').hidden = true;
  stopPlay();
  closeDetail(); setMapData([], []); setHash();
  const cards = state.books.map(b => {
    const ready = b.chapters_extracted > 0;
    return `<button class="book-card ${ready ? '' : 'pending'}" data-book="${esc(b.book_id)}">
      <div class="t">${esc(b.title)}</div>
      <div class="a">${esc(b.author)}${b.year ? ' · ' + b.year : ''}</div>
      <div class="meta">${ready
        ? `<span class="badge">${b.chapters_extracted} chapters</span><span class="badge">${b.route_count} routes</span>`
        : '<span class="status">Routes not yet extracted</span>'}</div>
    </button>`;
  }).join('');
  panel.innerHTML = `<div class="section-label">Books · choose one</div>${cards}`;
  panel.querySelectorAll('.book-card').forEach(el => el.addEventListener('click', () => openBook(el.dataset.book)));
  map.flyTo({ center: [75, 12], zoom: 2.4 });
}

/* ------------------------------------------------------------------ book view */
async function openBook(bookId, chapterKey = null, routeKey = null) {
  const b = state.books.find(x => x.book_id === bookId);
  if (!b) return renderBookList();
  state.book = b;
  if (!b.chapters_extracted) {
    panel.innerHTML = `<button class="back">&larr; All books</button>
      <div class="book-head"><h2>${esc(b.title)}</h2><div class="a">${esc(b.author)}</div></div>
      <p class="empty-note" style="margin-top:14px">The routes in this book have not been extracted yet.</p>`;
    panel.querySelector('.back').onclick = renderBookList;
    return;
  }
  if (!state.cache[bookId]) {
    panel.innerHTML = '<p class="empty-note">Loading routes…</p>';
    const [routes, legs, places] = await Promise.all(
      ['routes', 'route_legs', 'places'].map(l => readParquet(`${l}/${bookId}.parquet`).catch(() => [])));
    routes.forEach(r => { r.quotes = JSON.parse(r.quotes_json || '[]'); });
    state.cache[bookId] = { routes, legs, places };
  }
  state.bookData = state.cache[bookId];
  const chs = bookChapters(bookId);
  panel.innerHTML = `<button class="back">&larr; All books</button>
    <div class="book-head"><h2>${esc(b.title)}</h2><div class="a">${esc(b.author)}</div>
    <div class="pub">${esc(b.publisher || '')}${b.year ? ', ' + b.year : ''}</div></div>
    <ul class="chapters">${chs.map(c => `
      <li class="chapter-item" data-ck="${esc(c.chapter_key)}">
        <button class="chapter-btn" aria-expanded="false"><span class="n">${c.number != null && c.number > 0 && c.number < 99 ? c.number : '·'}</span>
          <span class="ct">${esc(c.title || chapterNo(c))}</span>
          <span class="rc">${c.route_count} route${c.route_count === 1 ? '' : 's'}</span>
          <span class="chev" aria-hidden="true"></span></button>
        <div class="chapter-body" hidden></div>
      </li>`).join('')}</ul>`;
  panel.querySelector('.back').onclick = renderBookList;
  panel.querySelectorAll('.chapter-item').forEach(li =>
    li.querySelector('.chapter-btn').addEventListener('click', () => {
      // the chapter on the map: just fold / unfold it; any other chapter: open it
      if (li.dataset.ck !== state.chapterKey) return openChapter(li.dataset.ck);
      const body = li.querySelector('.chapter-body');
      body.hidden = !body.hidden;
      li.querySelector('.chapter-btn').setAttribute('aria-expanded', !body.hidden);
    }));
  const first = chapterKey || (chs.find(c => c.route_count > 0) || chs[0]).chapter_key;
  openChapter(first, routeKey);
}

function openChapter(ck, routeKey = null) {
  state.chapterKey = ck; state.routeKey = null;
  const c = state.chapters.find(x => x.chapter_key === ck);
  const routes = routesOf(ck);
  routes.forEach((r, i) => { r.color = PALETTE[i % PALETTE.length]; });
  panel.querySelectorAll('.chapter-item').forEach(li => {
    const on = li.dataset.ck === ck;
    li.classList.toggle('active', on);
    li.querySelector('.chapter-btn').setAttribute('aria-expanded', on);
    const body = li.querySelector('.chapter-body');
    body.hidden = !on;
    if (!on) { body.innerHTML = ''; return; }
    const period = c.period_label || [fmtYear(c.period_start), fmtYear(c.period_end)].filter(Boolean).join(' – ');
    body.innerHTML = `
      ${period ? `<div class="period">${esc(period)}${/\d/.test(c.printed_pages || '') ? ' · pp. ' + esc(c.printed_pages) : ''}</div>` : ''}
      <p class="summary">${esc(c.summary)}</p>
      ${routes.length ? `<div class="route-toggles">
          <span class="vis-count"></span>
          <button class="tg" data-all="on">All on</button><button class="tg" data-all="off">All off</button>
        </div>
        <p class="toggle-hint">Click a colour square to show just that route. Click more squares to add or remove routes. Spice routes glow in the colour of their spice; other trade is drawn thin and grey.</p>
        <ul class="route-list">${routes.map(r => `
        <li class="route-item" data-rk="${esc(r.route_key)}">
          <button class="sw" style="--c:${r.color}" aria-pressed="true" title="Show / hide this route on the map"></button>
          <div><div class="rn">${esc(r.name)}</div>
          <div class="rw">${esc(r.waypoint_names.join(' → '))}</div>
          <div class="rs">${rStart(r) != null ? `<span class="era" style="--e:${eraOf((rStart(r) + rEnd(r)) / 2)[3]}" title="${esc(eraOf((rStart(r) + rEnd(r)) / 2)[2])}">${esc(fmtSpan(rStart(r), rEnd(r)))}</span>` : ''}${
            (r.spices || []).map(x => `<span class="sp" style="--c:${FAM[famOf(x)].color}">${esc(x)}</span>`).join('')}</div></div>
        </li>`).join('')}</ul>` : '<p class="empty-note">No specific routes are traced in this chapter.</p>'}`;
    body.querySelectorAll('.route-item .sw').forEach(el => el.addEventListener('click', e => {
      e.stopPropagation(); toggleRoute(el.closest('.route-item').dataset.rk);
    }));
    body.querySelectorAll('.tg').forEach(el => el.addEventListener('click', () => setAll(el.dataset.all === 'on')));
    body.querySelectorAll('.route-item').forEach(el => {
      el.addEventListener('click', () => selectRoute(el.dataset.rk, false));
      el.addEventListener('mouseenter', () => hoverRoute(el.dataset.rk));
      el.addEventListener('mouseleave', () => hoverRoute(null));
    });
    li.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  });

  // map data for this chapter only
  const colorOf = Object.fromEntries(routes.map(r => [r.route_key, r.color]));
  const legs = state.bookData.legs.filter(l => l.chapter_key === ck);
  const places = state.bookData.places.filter(p => p.chapter_key === ck);
  state.chLegs = legs.map((l, i) => ({ ...l, fid: i, color: colorOf[l.route_key] || '#555' }));
  state.chPlaces = places;
  state.chRoutes = routes;
  state.visible = new Set(routes.map(r => r.route_key));
  state.spiceFam = null; state.time = null; stopPlay();
  renderSpicePanel(); renderTimeline();
  applyVisibility();
  fitTo(legs.length ? legs : places);

  // chapter bar
  const chs = bookChapters(state.book.book_id);
  const idx = chs.findIndex(x => x.chapter_key === ck);
  const bar = document.getElementById('chapterbar');
  bar.hidden = false;
  document.getElementById('chapterbar-text').innerHTML =
    `<div class="k">${esc(chapterNo(c))} · ${idx + 1} of ${chs.length} · ${routes.length} route${routes.length === 1 ? '' : 's'}</div><div class="v">${esc(c.title)}</div>`;
  const prev = document.getElementById('prevch'), next = document.getElementById('nextch');
  prev.disabled = idx <= 0; next.disabled = idx >= chs.length - 1;
  prev.onclick = () => idx > 0 && openChapter(chs[idx - 1].chapter_key);
  next.onclick = () => idx < chs.length - 1 && openChapter(chs[idx + 1].chapter_key);

  closeDetail();
  if (routeKey) selectRoute(routeKey, true); else setHash();
}

/* ------------------------------------------------------------------ route on/off switches */
const allOn = () => state.visible.size === state.chRoutes.length;
function toggleRoute(rk) {
  if (allOn()) state.visible = new Set([rk]);          // first click isolates the route
  else if (state.visible.has(rk)) state.visible.delete(rk);
  else state.visible.add(rk);
  if (state.routeKey && !state.visible.has(state.routeKey)) { closeDetail(); }
  applyVisibility();
  const shown = state.chRoutes.filter(r => state.visible.has(r.route_key));
  if (shown.length) fitTo(state.chLegs.filter(l => state.visible.has(l.route_key)));
}
function setAll(on) {
  state.visible = new Set(on ? state.chRoutes.map(r => r.route_key) : []);
  if (!on) closeDetail();
  applyVisibility();
  if (on) fitTo(state.chLegs.length ? state.chLegs : state.chPlaces);
}
/* Colour and weight of each route for the current spice mode / spice filter. */
function styleRoutes() {
  const routes = state.chRoutes;
  const anySpice = routes.some(r => routeFams(r).length);
  const mode = anySpice ? state.spiceMode : 'all';
  const fam = state.spiceFam;
  routes.forEach((r, i) => {
    const fams = routeFams(r);
    if (mode === 'all' && !fam) { r.color = PALETTE[i % PALETTE.length]; r.ctx = false; r.glow = false; r.hid = false; return; }
    const focus = fam ? fams.includes(fam) : fams.length > 0;
    r.ctx = !focus; r.glow = focus; r.hid = !focus && mode === 'only';
    r.color = focus ? FAM[fam || fams[0]].color : CTX_COLOR;
  });
}
function inTime(r) {
  if (!state.time || rStart(r) == null) return true;
  return rEnd(r) >= state.time[0] && rStart(r) <= state.time[1];
}
const isShown = r => state.visible.has(r.route_key) && !r.hid && inTime(r);

function applyVisibility() {
  const vis = state.visible;
  styleRoutes();
  const byKey = Object.fromEntries(state.chRoutes.map(r => [r.route_key, r]));
  const shown = state.chRoutes.filter(isShown);
  const shownKeys = new Set(shown.map(r => r.route_key));
  const legs = state.chLegs.filter(l => shownKeys.has(l.route_key))
    .map(l => ({ ...l, color: byKey[l.route_key].color, ctx: byKey[l.route_key].ctx, glow: byKey[l.route_key].glow }))
    .sort((a, b) => (b.ctx ? 1 : 0) - (a.ctx ? 1 : 0));   // grey context first, spice routes on top
  let places = state.chPlaces;
  if (shown.length !== state.chRoutes.length) {
    const keys = new Set(shown.flatMap(r => r.waypoint_keys));
    places = places.filter(p => keys.has(p.place_key));
  }
  setMapData(legs, places);
  if (state.routeKey && shownKeys.has(state.routeKey)) paintRoutes(state.routeKey, true);
  panel.querySelectorAll('.route-item').forEach(el => {
    const r = byKey[el.dataset.rk], on = vis.has(el.dataset.rk);
    el.classList.toggle('off', !on);
    el.classList.toggle('out', on && !shownKeys.has(el.dataset.rk));
    const sw = el.querySelector('.sw');
    sw.setAttribute('aria-pressed', on);
    if (r) sw.style.setProperty('--c', r.color);
  });
  const n = shown.length, t = state.chRoutes.length;
  const cnt = panel.querySelector('.vis-count');
  if (cnt) cnt.textContent = n === t ? `Showing all ${t}` : `Showing ${n} of ${t}`;
  panel.querySelectorAll('.tg').forEach(b => { b.disabled = (b.dataset.all === 'on') ? vis.size === t : vis.size === 0; });
  updateSpicePanel(); updateTimeline();
}

/* ------------------------------------------------------------------ spice panel */
function renderSpicePanel() {
  const el = document.getElementById('spicepanel');
  const routes = state.chRoutes;
  const counts = {};
  routes.forEach(r => routeFams(r).forEach(f => { counts[f] = (counts[f] || 0) + 1; }));
  const nSpice = routes.filter(r => routeFams(r).length).length;
  el.hidden = !routes.length;
  if (!routes.length) return;
  el.innerHTML = `<div class="sp-title">Spice routes <span>${nSpice} of ${routes.length} in this chapter</span></div>
    ${nSpice ? `<div class="seg" role="group" aria-label="Which routes to draw">
      <button data-m="only">Spice only</button><button data-m="emph">Highlight spice</button><button data-m="all">All equal</button></div>
    <ul class="fam-list">${SPICE_FAMS.filter(f => counts[f[0]]).map(([id, label, color]) =>
      `<li><button class="fam" data-f="${id}" style="--c:${color}" aria-pressed="false"><i></i><span>${esc(label)}</span><b>${counts[id]}</b></button></li>`).join('')}</ul>
    <div class="sp-hint">Click a spice to light up only its routes.</div>`
    : '<div class="sp-hint">No spices are named on this chapter\'s routes, so every route is drawn in its own colour.</div>'}`;
  el.querySelectorAll('.seg button').forEach(b => b.addEventListener('click', () => { state.spiceMode = b.dataset.m; applyVisibility(); }));
  el.querySelectorAll('.fam').forEach(b => b.addEventListener('click', () => {
    state.spiceFam = state.spiceFam === b.dataset.f ? null : b.dataset.f; applyVisibility();
  }));
}
function updateSpicePanel() {
  const el = document.getElementById('spicepanel');
  el.querySelectorAll('.seg button').forEach(b => b.setAttribute('aria-pressed', b.dataset.m === state.spiceMode));
  el.querySelectorAll('.fam').forEach(b => {
    b.setAttribute('aria-pressed', b.dataset.f === state.spiceFam);
    b.classList.toggle('faded', !!state.spiceFam && b.dataset.f !== state.spiceFam);
  });
}

/* ------------------------------------------------------------------ timeline */
let playTimer = null;
function stopPlay() {
  if (playTimer) { clearInterval(playTimer); playTimer = null; }
  const b = document.getElementById('tl-play'); if (b) { b.textContent = '▶'; b.setAttribute('aria-label', 'Play through time'); }
}
const tlPct = y => ((y - state.span[0]) / (state.span[1] - state.span[0])) * 100;
function setTime(a, b) {
  const [t0, t1] = state.span;
  a = Math.max(t0, Math.min(a, t1)); b = Math.max(a, Math.min(b, t1));
  state.time = (a <= t0 && b >= t1) ? null : [a, b];
  applyVisibility();
}
function renderTimeline() {
  const el = document.getElementById('timeline');
  const dated = state.chRoutes.filter(r => rStart(r) != null);
  el.hidden = !dated.length;
  if (!dated.length) { state.span = null; return; }
  let t0 = Math.min(...dated.map(rStart)), t1 = Math.max(...dated.map(rEnd));
  if (t1 - t0 < 20) { t0 -= 10; t1 += 10; }
  state.span = [t0, t1];
  const BINS = 64, w = (t1 - t0) / BINS, bins = [];
  for (let i = 0; i < BINS; i++) {
    const a = t0 + i * w, b = a + w;
    const inBin = dated.filter(r => rEnd(r) >= a && rStart(r) <= b);
    bins.push([inBin.filter(r => routeFams(r).length).length, inBin.length]);
  }
  const max = Math.max(1, ...bins.map(b => b[1]));
  const eras = ERAS.filter(e => e[1] > t0 && e[0] < t1);
  let lastTick = -99;
  const ticks = [t0, ...eras.map(e => e[0]).filter(y => y > t0), t1].map(y => {
    const pc = tlPct(y);
    if (y !== t0 && y !== t1 && (pc - lastTick < 9 || pc > 91)) return '';
    lastTick = pc;
    return `<span style="left:${pc}%" class="${y === t0 ? 'first' : y === t1 ? 'last' : ''}">${esc(fmtYear(Math.round(y)))}</span>`;
  }).join('');
  el.innerHTML = `<div class="tl-head">
      <button id="tl-play" aria-label="Play through time">▶</button>
      <div class="tl-label"></div>
      <button id="tl-reset" class="tg">All periods</button></div>
    <div class="tl-body">
      <div class="tl-hist" title="Routes active in each period (dark = spice routes)">${bins.map(([sp, all]) =>
        `<div class="bar"><i style="height:${(all - sp) / max * 100}%"></i><b style="height:${sp / max * 100}%"></b></div>`).join('')}</div>
      <div class="tl-eras">${eras.map(e => {
        const a = Math.max(e[0], t0), b = Math.min(e[1], t1);
        return `<button class="era-seg" data-a="${a}" data-b="${b}" style="left:${tlPct(a)}%;width:${tlPct(b) - tlPct(a)}%;--e:${e[3]}" title="${esc(e[2])} · ${esc(fmtSpan(a, b))}">${esc(e[2])}</button>`;
      }).join('')}</div>
      <div class="tl-shade l"></div><div class="tl-shade r"></div>
      <div class="tl-win"></div>
      <div class="tl-h" data-h="a" role="slider" aria-label="Start of period" tabindex="0"></div>
      <div class="tl-h" data-h="b" role="slider" aria-label="End of period" tabindex="0"></div>
      <div class="tl-ticks">${ticks}</div>
    </div>`;
  const body = el.querySelector('.tl-body');
  const yearAt = e => { const r = body.getBoundingClientRect(); return t0 + Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * (t1 - t0); };
  const drag = (node, fn) => node.addEventListener('pointerdown', e => {
    e.preventDefault(); stopPlay(); node.setPointerCapture(e.pointerId);
    const cur = state.time || [t0, t1], y0 = yearAt(e);
    const move = ev => fn(yearAt(ev), cur, y0);
    const up = () => { node.removeEventListener('pointermove', move); node.removeEventListener('pointerup', up); };
    node.addEventListener('pointermove', move); node.addEventListener('pointerup', up);
  });
  el.querySelectorAll('.tl-h').forEach(h => {
    drag(h, y => { const c = state.time || [t0, t1]; h.dataset.h === 'a' ? setTime(Math.min(y, c[1]), c[1]) : setTime(c[0], Math.max(y, c[0])); });
    h.addEventListener('keydown', e => {
      const d = e.key === 'ArrowLeft' ? -1 : e.key === 'ArrowRight' ? 1 : 0; if (!d) return;
      const c = state.time || [t0, t1], st = d * (t1 - t0) / 100;
      h.dataset.h === 'a' ? setTime(Math.min(c[0] + st, c[1]), c[1]) : setTime(c[0], Math.max(c[1] + st, c[0]));
    });
  });
  drag(el.querySelector('.tl-win'), (y, cur, y0) => {
    let d = y - y0; d = Math.max(t0 - cur[0], Math.min(t1 - cur[1], d)); setTime(cur[0] + d, cur[1] + d);
  });
  el.querySelectorAll('.era-seg').forEach(b => b.addEventListener('click', () => { stopPlay(); setTime(+b.dataset.a, +b.dataset.b); }));
  el.querySelector('#tl-reset').onclick = () => { stopPlay(); setTime(t0, t1); };
  el.querySelector('#tl-play').onclick = () => {
    if (playTimer) return stopPlay();
    const win = Math.max((t1 - t0) / 6, 1), step = (t1 - t0) / 220;
    let a = state.time && state.time[1] < t1 ? state.time[0] : t0;
    setTime(a, a + win);
    const btn = el.querySelector('#tl-play'); btn.textContent = '❚❚'; btn.setAttribute('aria-label', 'Pause');
    playTimer = setInterval(() => {
      a += step;
      if (a + win >= t1) { setTime(t1 - win, t1); return stopPlay(); }
      setTime(a, a + win);
    }, 60);
  };
}
function updateTimeline() {
  const el = document.getElementById('timeline');
  if (!state.span || el.hidden) return;
  const [t0, t1] = state.span, [a, b] = state.time || state.span;
  const pa = tlPct(a), pb = tlPct(b);
  el.querySelector('.tl-shade.l').style.width = pa + '%';
  el.querySelector('.tl-shade.r').style.width = (100 - pb) + '%';
  const win = el.querySelector('.tl-win'); win.style.left = pa + '%'; win.style.width = (pb - pa) + '%';
  el.querySelector('.tl-h[data-h="a"]').style.left = pa + '%';
  el.querySelector('.tl-h[data-h="b"]').style.left = pb + '%';
  const n = state.chRoutes.filter(inTime).length;
  el.querySelector('.tl-label').innerHTML = state.time
    ? `<b>${esc(fmtSpan(a, b))}</b> · ${n} of ${state.chRoutes.length} routes active`
    : `<b>All periods</b> · ${esc(fmtSpan(t0, t1))} · drag the handles, click an era, or press play`;
  el.querySelector('#tl-reset').disabled = !state.time;
  el.querySelectorAll('.era-seg').forEach(s => s.classList.toggle('on', !!state.time && Math.abs(+s.dataset.a - a) < 0.5 && Math.abs(+s.dataset.b - b) < 0.5));
}

let legFeatures = [];
function setMapData(legs, places) {
  legFeatures = legs;
  if (!map.getSource('legs')) return;
  map.getSource('legs').setData(fc(legs, p => ({ fid: p.fid, route_key: p.route_key, mode: p.mode, color: p.color, ctx: !!p.ctx, glow: !!p.glow })));
  map.getSource('places').setData(fc(places, p => ({ ...p, spices: (p.spices || []).join(', '), historical_names: (p.historical_names || []).join(', ') })));
}

function eachCoord(g, fn) {
  if (!g) return;
  if (g.type === 'Point') fn(g.coordinates);
  else if (g.type === 'LineString' || g.type === 'MultiPoint') g.coordinates.forEach(fn);
  else if (g.type === 'MultiLineString') g.coordinates.forEach(l => l.forEach(fn));
}
function fitTo(rows) {
  let b = null;
  rows.forEach(r => eachCoord(r.geometry, ([x, y]) => {
    b = b ? [Math.min(b[0], x), Math.min(b[1], y), Math.max(b[2], x), Math.max(b[3], y)] : [x, y, x, y];
  }));
  if (!b) return;
  const det = !document.getElementById('detail').hidden;
  map.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: { top: 90, bottom: 175, left: 270, right: det ? 440 : 60 }, maxZoom: 6.5, duration: 900 });
}

/* ------------------------------------------------------------------ route highlight */
function paintRoutes(hlKey, dimOthers) {
  legFeatures.forEach(l => {
    const on = l.route_key === hlKey;
    map.setFeatureState({ source: 'legs', id: l.fid }, { hl: on, dim: dimOthers && hlKey && !on });
  });
}
function hoverRoute(rk) {
  if (state.routeKey) return; // a selected route keeps focus
  paintRoutes(rk, !!rk);
  panel.querySelectorAll('.route-item').forEach(el => el.classList.toggle('hl', el.dataset.rk === rk));
}

function selectRoute(rk, fly = true) {
  const r = state.bookData?.routes.find(x => x.route_key === rk);
  if (!r) return;
  if (r.chapter_key !== state.chapterKey) return openChapter(r.chapter_key, rk);
  if (!state.visible.has(rk)) { state.visible.add(rk); applyVisibility(); }
  state.routeKey = rk;
  paintRoutes(rk, true);
  panel.querySelectorAll('.route-item').forEach(el => el.classList.toggle('sel', el.dataset.rk === rk));
  showRouteDetail(r);
  if (fly) fitTo([r]);
  setHash();
}

/* ------------------------------------------------------------------ detail panel */
const detail = document.getElementById('detail');
document.getElementById('detail-close').onclick = () => { closeDetail(); paintRoutes(null, false); setHash(); };
function closeDetail() {
  detail.hidden = true; state.routeKey = null;
  panel.querySelectorAll('.route-item').forEach(el => el.classList.remove('sel'));
}
const chips = (a, cls = '') => a?.length ? `<div class="chips">${a.map(x => `<span class="chip ${cls}">${esc(x)}</span>`).join('')}</div>` : '';

function showRouteDetail(r) {
  const c = state.chapters.find(x => x.chapter_key === r.chapter_key);
  const stops = r.waypoint_names.map((n, i) => {
    const m = r.leg_modes[i];
    return `<span class="stop">${esc(n)}</span>` + (m !== undefined ? ` <span class="arrow">→</span><span class="mode">${esc(MODE_LABEL[m] || m)}</span> <span class="arrow">→</span> ` : '');
  }).join('');
  const period = r.period_label || [fmtYear(r.period_start), fmtYear(r.period_end)].filter(Boolean).join(' – ');
  const rows = [
    ['Period', esc(period)],
    ['Spices', chips(r.spices)],
    ['Other goods', chips(r.other_goods, 'goods')],
    ['Carried by', esc((r.carriers || []).join(', '))],
    ['Vessels / transport', esc((r.vessels || []).join(', '))],
    ['Season / winds', esc(r.seasonality)],
    ['Journey time', esc(r.duration)],
    ['How it worked', esc(r.method)],
  ].filter(([, v]) => v && v.length);
  detail.querySelector('#detail-body').innerHTML = `
    <div class="kind">${esc(r.route_kind || 'trade')} route
      ${r.evidence ? `<span class="ev ${esc(r.evidence)}">${r.evidence === 'explicit' ? 'stated in text' : 'implied by text'}</span>` : ''}</div>
    <h3>${esc(r.name)}</h3>
    <div class="path">${stops}</div>
    <p class="sum">${esc(r.summary)}</p>
    <dl>${rows.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl>
    ${(r.quotes || []).map(q => `<blockquote>“${esc(q.text)}”<cite>${esc(q.page || '')}</cite></blockquote>`).join('')}
    <div class="src">${esc(state.book.author)}, <i>${esc(state.book.title)}</i>, ${esc(chapterNo(c))}${c.title ? ' “' + esc(c.title) + '”' : ''}${r.pages ? ', ' + esc(r.pages) : ''}.</div>`;
  detail.hidden = false;
  detail.scrollTop = 0;
}

function showPlacePopup(f) {
  const p = f.properties;
  const routes = state.bookData.routes.filter(r => r.chapter_key === state.chapterKey && r.waypoint_keys.includes(p.place_key));
  const html = `<div class="pp-name">${esc(p.name)}</div>
    <div class="pp-sub">${esc(TYPE_LABEL[p.type] || p.type)}${p.modern_location ? ' · ' + esc(p.modern_location) : ''}</div>
    ${p.historical_names ? `<div class="pp-sub">Also: ${esc(p.historical_names)}</div>` : ''}
    ${p.role ? `<div class="pp-role">${esc(p.role)}</div>` : ''}
    ${p.spices ? `<div class="pp-sub" style="color:#9c3d12;margin-top:4px">${esc(p.spices)}</div>` : ''}
    ${p.quote_text ? `<blockquote style="font-size:13px;margin-top:6px">“${esc(p.quote_text)}”<cite>${esc(p.quote_page)}</cite></blockquote>` : ''}
    ${p.pages ? `<div class="pp-sub">Pages: ${esc(p.pages)}</div>` : ''}
    ${routes.length ? `<div class="pp-hint">On ${routes.length} route${routes.length > 1 ? 's' : ''} in this chapter: ${routes.map(r => esc(r.name)).join('; ')}</div>` : ''}`;
  new maplibregl.Popup({ maxWidth: '320px' }).setLngLat(f.geometry.coordinates).setHTML(html).addTo(map);
}

/* ------------------------------------------------------------------ boot */
(async function boot() {
  const loading = document.createElement('div'); loading.id = 'loading'; loading.textContent = 'Unrolling the charts…';
  document.getElementById('mapwrap').appendChild(loading);
  await new Promise(r => map.loaded() ? r() : map.once('load', r));
  const [books, chapters] = await Promise.all([readParquet('books.parquet'), readParquet('chapters.parquet'), initMap()]);
  // Sidebar order: earliest publication first (stable sort keeps Beaujard vol. 1 before vol. 2).
  state.books = books.map((b, i) => ({ b, i }))
    .sort((x, y) => (Number(x.b.year) || 9999) - (Number(y.b.year) || 9999) || x.i - y.i)
    .map(x => x.b);
  state.chapters = chapters;
  loading.remove();
  const h = new URLSearchParams(location.hash.slice(1));
  if (h.get('book')) {
    const bid = h.get('book');
    await openBook(bid, h.get('ch') ? `${bid}:${h.get('ch')}` : null, h.get('route') ? `${bid}:${h.get('route')}` : null);
  } else renderBookList();
})().catch(err => {
  console.error(err);
  document.getElementById('panel').innerHTML = `<p class="empty-note">Could not load the atlas data (${esc(err.message)}). Serve this folder over HTTP — see README.</p>`;
});
