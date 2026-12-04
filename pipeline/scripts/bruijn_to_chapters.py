"""Turn parsed Bruijn homeward voyages into period 'chapters' of aggregated routes."""
import json, os, re, statistics
from collections import defaultdict
import fitz
R = json.load(open('pipeline/basedata/bruijn_voyages.json'))
doc = fitz.open("Dutch-Asiatic Shipping in the 17th and 18th Centuries, Vol. III - Homeward-Bound Voyages from Asia and the Cape to the Netherlands (1597-1795).pdf")
label = lambda pdf: doc[pdf - 1].get_label() or f"PDF {pdf}"
BID = 'bruijn_dutch_asiatic_v3'
OUT = f'pipeline/extract/{BID}'; os.makedirs(OUT, exist_ok=True)

def norm_dep(s):
    t = re.sub(r'[^a-z]', '', s.lower())
    for k, v in (('bat', 'batavia'), ('aatavia', 'batavia'), ('jacatra', 'jacatra'), ('cey', 'ceylon'), ('ceylo', 'ceylon'),
                 ('china', 'china'), ('cbina', 'china'), ('bengal', 'bengal'), ('bantam', 'bantam'), ('thecape', 'cape'),
                 ('surat', 'surat'), ('coromandel', 'coromandel'), ('bali', 'bali'), ('mauritius', 'mauritius'),
                 ('gamron', 'gamron'), ('atjeh', 'aceh'), ('masulipatnam', 'masulipatnam'), ('mocha', 'mocha'),
                 ('djaratan', 'djaratan'), ('madagascar', 'madagascar'), ('negombo', 'ceylon'), ('cochin', 'cochin'),
                 ('pulicat', 'coromandel'), ('chitta', 'bengal'), ('tuticorin', 'tuticorin')):
        if t.startswith(k): return v
    return None
def norm_arr(s):
    t = re.sub(r'[^a-z]', '', s.lower())
    if not t: return None
    if t.startswith(('texel', 'vlie', 'amelander', 'terschelling', 'eems', 'patria')): return 'north_holland'
    if t.startswith(('ramm', 'wiel', 'zeel', 'vliss', 'veere', 'middel')): return 'zeeland'
    if t.startswith(('goe', 'maas', 'rotter')): return 'maas'
    return 'other'

PLACES = {
 'batavia': ('batavia', 'Batavia', 'port', -6.13, 106.81, 'Jakarta, Indonesia', 'VOC headquarters in Asia; most return fleets were assembled and dispatched from the roads of Batavia.'),
 'jacatra': ('batavia', 'Jacatra / Batavia', 'port', -6.13, 106.81, 'Jakarta, Indonesia', 'Jacatra, renamed Batavia in 1619.'),
 'bantam': ('banten', 'Bantam', 'port', -6.03, 106.16, 'Banten, West Java', 'Pepper port where the early Dutch fleets loaded before Batavia was founded.'),
 'ceylon': ('galle', 'Galle (Ceylon)', 'port', 6.03, 80.22, 'Sri Lanka', 'Ships listed as leaving "Ceylon" mostly sailed from the Bay of Galle, carrying cinnamon.'),
 'china': ('guangzhou', 'Canton (Whampoa)', 'port', 23.10, 113.43, 'Guangzhou, China', 'Ships listed as leaving "China" sailed from the Whampoa roads below Canton (tea, porcelain, silk).'),
 'bengal': ('hughli', 'Hughli (Bengal)', 'port', 22.90, 88.39, 'Chinsurah, West Bengal, India', 'Ships listed as leaving "Bengal" sailed from the Ganges anchorage near the VOC factory at Hughli (textiles, silk, saltpetre).'),
 'surat': ('surat', 'Surat', 'port', 21.17, 72.83, 'Gujarat, India', 'VOC factory in Gujarat.'),
 'coromandel': ('pulicat', 'Coromandel (Pulicat / Negapatnam)', 'port', 13.42, 80.32, 'Tamil Nadu, India', 'VOC Coromandel establishments (textiles).'),
 'masulipatnam': ('masulipatnam', 'Masulipatnam', 'port', 16.17, 81.13, 'Andhra Pradesh, India', ''),
 'bali': ('bali', 'Bali', 'island', -8.65, 115.2, 'Bali, Indonesia', ''),
 'mauritius': ('mauritius', 'Mauritius', 'island', -20.2, 57.5, 'Mauritius', ''),
 'gamron': ('gamron', 'Gamron (Bandar Abbas)', 'port', 27.18, 56.27, 'Iran', 'VOC factory in Persia.'),
 'aceh': ('aceh', 'Atjeh (Aceh)', 'port', 5.55, 95.32, 'Sumatra', 'Pepper port.'),
 'mocha': ('mocha', 'Mocha', 'port', 13.32, 43.25, 'Yemen', 'Coffee port.'),
 'djaratan': ('gresik', 'Djaratan (Gresik)', 'port', -7.16, 112.65, 'East Java', ''),
 'madagascar': ('madagascar', 'Madagascar', 'island', -19.0, 46.7, 'Madagascar', ''),
 'cochin': ('cochin', 'Cochin', 'port', 9.96, 76.24, 'Kerala, India', 'VOC Malabar headquarters (pepper) after 1663.'),
 'tuticorin': ('tuticorin', 'Tuticorin', 'port', 8.8, 78.15, 'Tamil Nadu, India', ''),
 'cape': ('cape_town', 'Cape of Good Hope (Table Bay)', 'port', -33.92, 18.42, 'Cape Town, South Africa', 'VOC refreshment station from 1652; homeward fleets usually called to take on water and provisions.'),
}
ARR = {
 'north_holland': ('texel', 'Texel roads (Amsterdam, Hoorn, Enkhuizen chambers)', 'port', 53.05, 4.80, 'Netherlands', 'Ships for the Amsterdam, Hoorn and Enkhuizen chambers came in through Texel roads (sometimes the Vlie).'),
 'zeeland': ('rammekens', 'Rammekens / Wielingen (Zeeland chamber)', 'port', 51.45, 3.65, 'Zeeland, Netherlands', 'Ships for the Zeeland chamber arrived at the roads of Rammekens or the Wielingen.'),
 'maas': ('goeree', 'Goeree (Delft and Rotterdam chambers)', 'port', 51.82, 3.92, 'South Holland, Netherlands', 'Ships for the Delft and Rotterdam chambers arrived at Goeree or in the Maas.'),
}
ST_HELENA = ('st_helena', 'St Helena', 'island', -15.95, -5.70, 'South Atlantic', 'Homeward ships ran up the south-east trades past St Helena and Ascension.')
QUOTE = {
 'batavia': ("As for leaving Batavia, departure from the roads of the town was decisive, and not, as is frequently described in the Company papers, the reaching of the 'open sea' after passing the Sunda Strait.", 'p.IX'),
 'ceylon': ("Ceylon is mentioned in the columns, but it can be assumed that most ships left from the Bay of Galle, at the southern point of the island.", 'p.IX'),
 'china': ("China is given for ships which left from Canton, and the date refers to departure from the roads at Whampoa.", 'p.IX'),
 'bengal': ("Bengal is given for ships which left from the anchorage in the Ganges close to the VOC-establishment at Hughly.", 'p.IX'),
}
ARR_QUOTE = ("Amsterdam, Hoorn and Enkhuizen ships generally left from Texel roads, Zeeland ships from the Wielingen or the roads of Rammekens, and Rotterdam and Delft ships from Goeree.", 'p.IX')
CAPE_QUOTE = ("When a ship sailed past the Cape, this is denoted by 'no call'.", 'p.IX')
PERIODS = [(y0, y1, f'Homeward voyages departing {y0}–{y1}') for y0, y1 in
           ((1597, 1619), (1620, 1649), (1650, 1679), (1680, 1709), (1710, 1739), (1740, 1769), (1770, 1795))]

def months(a, b):
    from datetime import date
    try:
        da, db = date.fromisoformat(a), date.fromisoformat(b)
        m = (db - da).days / 30.44
        return m if 2 < m < 30 else None
    except Exception:
        return None

MONTHS = 'January February March April May June July August September October November December'.split()
def season(share):
    ms = [int(v['dep_date'][5:7]) for v in share if v['dep_date']]
    if not ms: return ''
    from collections import Counter
    top = [MONTHS[m - 1] for m, _ in Counter(ms).most_common(3)]
    return 'Most departures in ' + ', '.join(top) + f' (n={len(ms)} dated departures)'

manifest = []
for i, (y0, y1, title) in enumerate(PERIODS, 1):
    stem = f'ch{i:02d}'
    manifest.append({'stem': stem, 'label': f'{y0}–{y1}', 'number': None, 'title': title, 'pdf': [0, 0], 'note': ''})
    rs = [r for r in R if not r['not_used'] and r['dep_year'] and y0 <= r['dep_year'] <= y1]
    groups = defaultdict(list)
    for r in rs:
        d = norm_dep(r['dep_place']);
        if not d: continue
        groups[(d, norm_arr(r['arr_place']))].append(r)
    # merge non-arrivals into the dominant arrival group of the same departure for counting
    by_dep = defaultdict(list)
    for (d, a), v in groups.items(): by_dep[d].extend(v)
    places, routes = {}, []
    def addp(t, role=''):
        k, n, ty, la, lo, mod, note = t
        places.setdefault(k, {'key': k, 'name': n, 'historical_names': [], 'modern_location': mod, 'type': ty, 'lat': la, 'lon': lo,
                              'coord_confidence': 'approximate', 'role': role or note, 'spices': [], 'pages': [], 'quote': {'text': '', 'page': ''}})
        return k
    cape = addp(('cape_of_good_hope', 'Cape of Good Hope', 'cape', -35.2, 19.5, '', 'Rounding point of the homeward route.'))
    sth = addp(ST_HELENA)
    for d, vs in sorted(by_dep.items(), key=lambda kv: -len(kv[1])):
        arrived = [v for v in vs if norm_arr(v['arr_place']) in ARR]
        lost = len(vs) - len(arrived)
        by_arr = defaultdict(list)
        for v in arrived: by_arr[norm_arr(v['arr_place'])].append(v)
        if not by_arr: by_arr['north_holland'] = []
        for a, av in sorted(by_arr.items(), key=lambda kv: -len(kv[1])):
            share = av if av else vs
            n_total = len(av) + (lost if a == max(by_arr, key=lambda k: len(by_arr[k])) else 0)
            if len(av) < 2 and len(vs) < 2:
                continue
            dk = addp(PLACES[d]); ak = addp(ARR[a])
            calls = [v for v in share if v['cape'] == 'call']; nocall = [v for v in share if v['cape'] == 'no call']
            pas = [m for m in (months(v['dep_date'], v['arr_date']) for v in av) if m]
            tons = [v['tons'] for v in share if v['tons'] and v['tons'] > 30]
            wps = [dk]
            if d in ('batavia', 'jacatra', 'bantam', 'djaratan', 'bali'): wps.append('sunda_strait')
            if d != 'cape': wps.append(cape)
            wps += [sth, ak]
            legs = [{'from': x, 'to': y, 'mode': 'sea_open', 'note': ''} for x, y in zip(wps, wps[1:])]
            pdfs = sorted({v['pdf'] for v in share})
            ships = sorted({v['ship'].title() for v in share})[:8]
            yrs = sorted(v['dep_year'] for v in share)
            dep_name = PLACES[d][1]; arr_name = ARR[a][1].split(' (')[0]
            note_lost = f" {lost} further ship(s) that left {dep_name} in this period have no recorded arrival in the Netherlands (lost, captured, wrecked or diverted)." if lost and a == max(by_arr, key=lambda k: len(by_arr[k])) else ''
            q = [{'text': QUOTE[d][0], 'page': QUOTE[d][1]}] if d in QUOTE else []
            q.append({'text': ARR_QUOTE[0], 'page': ARR_QUOTE[1]})
            routes.append({
                'key': f'{stem}_{d}_{a}', 'name': f'{dep_name} → {arr_name}: {len(av)} homeward voyage{"s" if len(av) != 1 else ""}',
                'route_kind': 'trade', 'waypoints': wps, 'legs': legs,
                'commodities': {'spices': [], 'other': []}, 'carriers': ['VOC (Dutch East India Company)'] if y0 >= 1602 else ['Voorcompagnieën (pre-VOC Dutch companies)'],
                'vessels': ['retourschip (East Indiaman)'] + (['median recorded tonnage %d t' % statistics.median(tons)] if tons else []),
                'seasonality': season(share),
                'duration': (f"median passage {statistics.median(pas):.1f} months (n={len(pas)})" if pas else ''),
                'method': f"Company return ships sailing in fleets. Cape call recorded for {len(calls)} of {len(share)} voyages" + (f", 'no call' for {len(nocall)}" if nocall else '') + '.',
                'period_label': f'{min(yrs)}–{max(yrs)}', 'period_start': min(yrs), 'period_end': max(yrs),
                'summary': f"{len(av)} homeward voyages from {dep_name} reached {ARR[a][1]} between {min(yrs)} and {max(yrs)}." + note_lost + (f" Ships include {', '.join(ships)}." if ships else '') + ' Counts are compiled from the voyage tables (voyage nos. %s–%s).' % (share[0]['no'], share[-1]['no']),
                'evidence': 'explicit', 'pages': [f"p.{label(pdfs[0])}–{label(pdfs[-1])}"] if pdfs else [],
                'quotes': q,
            })
    total = len(rs); arrived_all = sum(1 for r in rs if norm_arr(r['arr_place']) in ARR)
    deps = defaultdict(int)
    for r in rs:
        d = norm_dep(r['dep_place']); deps[PLACES[d][1] if d else 'unknown'] += 1
    top = ', '.join(f'{k} {v}' for k, v in sorted(deps.items(), key=lambda kv: -kv[1])[:6])
    chap = {'number': None, 'label': f'{y0}–{y1}', 'title': title,
            'pdf_pages': [min((r['pdf'] for r in rs), default=0), max((r['pdf'] for r in rs), default=0)],
            'printed_pages': f"{label(min(r['pdf'] for r in rs))}–{label(max(r['pdf'] for r in rs))}" if rs else '',
            'summary': f"The voyage tables list {total} homeward voyages departing between {y0} and {y1}; {arrived_all} have a recorded arrival in the Netherlands. Departures by establishment: {top}. Each route on the map aggregates the voyages from one Asian establishment (or the Cape) to one group of Dutch roadsteads, by way of the Cape of Good Hope and the South Atlantic (St Helena), as the homeward route ran. Figures are compiled automatically from the tables, so treat small counts with care.",
            'period_label': f'{y0}–{y1}', 'period_start': y0, 'period_end': y1}
    json.dump({'book_id': BID, 'chapter': chap, 'places': list(places.values()), 'routes': routes},
              open(f'{OUT}/{stem}.json', 'w'), ensure_ascii=False, indent=1)
    print(stem, title, len(rs), 'voyages', len(routes), 'routes')
json.dump(manifest, open(f'pipeline/chapters/{BID}.json', 'w'), ensure_ascii=False, indent=1)
