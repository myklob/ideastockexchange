"""The same claim on another argument site: where a page's claim also stands, or where its words were carried over from.

Sites that map arguments each keep their own copy of a claim under their own address, and nothing says that two of
those addresses hold one claim. content/elsewhere.csv says it for this site's pages. One row is a page's key, the
other site, the claim's address there, how the two are related, the day the row was made and who made it:

  same   the page there makes the claim this page makes
  from   this page's words were carried over from the page there, by the person who wrote both (kialo/apply.py); a
         paragraph there may have become several one-sentence pages here, each of which names it

A row whose address is not on that site's own hosts stops the build, so a row can never put any other address on a
page. SITES holds only sites whose front page answered over https on the day in CHECKED; a site is added with a line.

Everything here is a link and nothing else. No vote, score, count or text on the other site is fetched, shown or read
by any score, and no scorer imports this file or reads that table (test_elsewhere.py scans for both).
"""
import csv, os, re
from urllib.parse import urlsplit, urlunsplit

CHECKED = '2026-12-24'
SITES = {
    'kialo': {'name': 'Kialo', 'hosts': ('www.kialo.com', 'kialo.com'), 'home': 'https://www.kialo.com/'},
    'ameliorate': {'name': 'Ameliorate', 'hosts': ('ameliorate.app',), 'home': 'https://ameliorate.app/'},
    'debatemap': {'name': 'Debate Map', 'hosts': ('debatemap.app',), 'home': 'https://debatemap.app/',
                  # the path from the map's top claim to this one: without it the address opens the whole map
                  'claim': re.compile(r's=(?:[\w-]{3}/)*[\w-]{22}')},
    'howdju': {'name': 'Howdju', 'hosts': ('www.howdju.com', 'howdju.com'), 'home': 'https://www.howdju.com/'},
    'lokitalk': {'name': 'LokiTalk', 'hosts': ('lokitalk.com', 'www.lokitalk.com'), 'home': 'https://lokitalk.com/'},
    'wikidata': {'name': 'Wikidata', 'hosts': ('www.wikidata.org',), 'home': 'https://www.wikidata.org/'},
}
HOW = {'same': 'The same claim there', 'from': 'Where its words were carried over from'}
COLS = ['page', 'site', 'address', 'how', 'date', 'added_by']
FILE = 'elsewhere.csv'
_DAY = re.compile(r'^\d{4}-\d{2}-\d{2}$')


def path(content): return os.path.join(content, FILE)


def clean(address):
    """An address without what follows the path: a site's own view settings are not the claim. On a site that names the
    claim there (SITES' `claim`), that one part is kept and the rest goes."""
    try: u = urlsplit((address or '').strip())
    except ValueError: return (address or '').strip()
    names = next((x['claim'] for x in SITES.values() if 'claim' in x and u.netloc.lower() in x['hosts']), None)
    kept = next((q for q in u.query.split('&') if names and names.fullmatch(q)), '')
    return urlunsplit((u.scheme.lower(), u.netloc.lower(), u.path.rstrip('/') or '/', kept, ''))


def fault(site, address):
    """Why an address cannot be linked as a claim on that site, or None when it can."""
    x = SITES.get(site)
    if not x: return 'the site is not one of ' + ', '.join(sorted(SITES))
    a = address or ''
    if not a or re.search(r'[\s"<>\\^`{|}]', a): return 'the address is empty or holds a character an address cannot'
    try: u = urlsplit(a); port = u.port
    except ValueError: return 'the address cannot be read'
    if u.scheme != 'https': return 'the address does not start with https://'
    if u.username or u.password or port: return 'the address carries a login or a port'
    if (u.hostname or '') not in x['hosts']: return f'the address is not on {x["hosts"][0]}'
    if u.path.endswith('.php'): return 'the address names its page after the question mark, and only what stands before that is kept'
    if len(u.path.strip('/')) < 2: return f'the address is the front of {x["hosts"][0]}, not a claim'
    if 'claim' in x and not x['claim'].fullmatch(u.query): return f'the address opens a whole map on {x["hosts"][0]}, not a claim (click the claim there, then copy the address)'
    return None


def same_claim(site, a, b):
    """Whether two addresses on one site open one claim. Kialo opens a claim by the number that ends its address,
    whatever words stand before it. A debate's own number, with no claim's after it, opens its main claim, whose number
    is not known here; both callers ask about one page, so it is taken as the claim of that debate the page names."""
    x, y = (re.search(r'\d+(?:\.\d+)?$', v) for v in (a, b)) if site == 'kialo' else (None, None)
    if not (x and y): return a == b
    x, y = x.group(), y.group()
    return x == y or (('.' in x) != ('.' in y) and x.split('.')[0] == y.split('.')[0])


def read(content):
    """content/elsewhere.csv as a list of rows, [] when there is none. A row that could put an address on a page that
    is not on its site raises, so the build stops instead of publishing it."""
    fn = path(content)
    if not os.path.exists(fn): return []
    out = []
    with open(fn, newline='', encoding='utf-8') as fh:
        for i, r in enumerate(csv.DictReader(fh), 2):
            r = {k: (r.get(k) or '').strip() for k in COLS}
            why = fault(r['site'], r['address'])
            if not why and not r['page']: why = 'no page is named'
            if not why and r['how'] not in HOW: why = 'how is not one of ' + ' or '.join(sorted(HOW))
            if not why and not _DAY.match(r['date']): why = 'the day is not a date'
            if why: raise ValueError(f'{fn} line {i}: {why}')
            out.append(r)
    return out


def write(content, rows):
    with open(path(content), 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, COLS, lineterminator='\n')
        w.writeheader()
        for r in rows: w.writerow({k: r.get(k, '') for k in COLS})


def record(rows, page, site, address, how, date, added_by=''):
    """The table with one more link. A page linked to the same claim twice is one row, the later one."""
    address = clean(address)
    kept = [r for r in rows if not (r['page'] == page and r['site'] == site and same_claim(site, r['address'], address))]
    return kept + [{'page': page, 'site': site, 'address': address, 'how': how, 'date': date, 'added_by': added_by}]


def linked(rows):
    """page key -> its links, a carried-over page's origin first, then by site and address."""
    out = {}
    for r in rows: out.setdefault(r['page'], []).append(r)
    for v in out.values(): v.sort(key=lambda r: (r['how'] != 'from', SITES[r['site']]['name'], r['address']))
    return out


def words(r):
    """What a link to the claim there says. Nothing is fetched, so the claim's wording there is not known: the link says
    the number the other site knows the claim by, which is the end of its address (on Kialo a claim is debate.number
    and a debate's own thesis is the debate's number). Debate Map knows a claim by 22 letters that say nothing to a
    reader, so its link names the map, from the address."""
    last = urlsplit(r['address']).path.rstrip('/').rsplit('/', 1)[-1]
    if r['site'] == 'kialo':
        m = re.search(r'(\d+)(\.\d+)?$', last)
        if m: return ('claim ' if m.group(2) else 'debate ') + m.group(0)
    if r['site'] == 'debatemap': return f'a claim in the map \u201c{last.rsplit(".", 1)[0].replace("-", " ")[:60].strip()}\u201d'
    return last[:40] or SITES[r['site']]['name']


def as_json(rows):
    """A page's links as its own JSON file carries them."""
    return [{'site': r['site'], 'name': SITES[r['site']]['name'], 'address': r['address'], 'how': r['how'], 'date': r['date']}
            for r in rows]


def same_as(rows):
    """The addresses a page's JSON-LD names: sameAs for the same claim, isBasedOn for where its words came from."""
    out = {}
    for r in rows: out.setdefault('sameAs' if r['how'] == 'same' else 'isBasedOn', []).append(r['address'])
    return out
