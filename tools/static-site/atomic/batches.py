"""Cut the reasons on every page into the batch files a splitting run reads.

A row is one reason (section argument) on any page, except a correction a fact-check filed and a reason whose page
says what it rests on, which keep the words that were checked. A reason with a page of its own is named by its key; one that is
words only is named row:<its index in edges.csv>; when a folded finding's row is taken out, the last row fills its place
and its record is renamed with it (apply.py). A batch keeps a page's reasons together, so an editor reads one argument
at a time, with what that page already holds: the findings in its Evidence Ledger, the reasons listed there that are not
handed out (other_rows, so a part split off does not repeat one), and for each reason the rows on its own page and the
other places it is listed.

usage: python3 batches.py OUTDIR [--content DIR] [--all] [--pages key,key,...] [--size 40]
  by default only reasons not yet judged: judged.json records each one with the words it was judged in, and a reason
  whose words have changed since is handed out again; --all takes every reason. A reason brought in from Kialo was
  split into single claims and read a second time on its way in (kialo/judged.json), so it counts as judged
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ise_tables as IT
import intake as K
import evidence as E

JUDGED = os.path.join(HERE, 'judged.json')
QUESTION = {'linkage': 'Linkage question: does "{x}" bear on "{y}"?',
            'driver': 'Driver question: does the interest "{x}" drive the position on "{y}"?',
            'equivalence': 'Equivalence question: do "{x}" and "{y}" say the same thing?',
            'uniqueness': 'Uniqueness question: does "{x}" make a point that "{y}" does not?',
            'importance': 'Importance question: how much does "{x}" matter to "{y}"?'}


def judged(path=JUDGED):
    if not os.path.exists(path): return {}
    with open(path, encoding='utf-8') as fh: return json.load(fh)


def brought_in(path=os.path.join(os.path.dirname(HERE), 'kialo', 'judged.json')):
    """The keys of the pages the Kialo import made or met, each one already a single claim a second reader passed."""
    if not os.path.exists(path): return set()
    with open(path, encoding='utf-8') as fh: rows = json.load(fh).values()
    return {k for r in rows for k in [r.get('key'), *(r.get('parts') or {}).values()] if k}


def ledger_key(page, rid): return f'{page}|{rid}'


def settled(ledger, page, rid, text):
    """Was this reason judged in the words it has now (kept as it was, or rewritten to them)?"""
    d = ledger.get(ledger_key(page, rid))
    return bool(d) and text in (d.get('was'), d.get('core'))


def correction(e):
    """Is this row a correction a fact-check filed (factcheck/apply.py tags it and names no contributor)? Its words
    were checked against its source as they stand, so it is not handed out to be reworded."""
    x = IT.parse_extra(e.get('extra'))
    return bool(x.get('tag')) and not x.get('added_by')


def grounded(page):
    """Does this page say what it rests on (evidence.FIELDS)? A fact-check gives a reason that states only facts its
    source's strength, for the sentence as it reads, so it is not handed out to be reworded."""
    return any(str((page or {}).get(f) or '').strip() for f in E.FIELDS)


def groups(tables, pages=None, everything=False, ledger=None, single=()):
    by, edges, ledger = tables.by_key, tables.edges, ledger or {}
    topics = {t['key']: t for t in tables.topics}
    def text(k): return (by.get(k) or {}).get('text') or k
    def describe(k):
        if k not in by: return f'Topic page: {(topics.get(k) or {}).get("name", k)}'
        p = by[k]
        if p.get('kind') in QUESTION: return QUESTION[p['kind']].format(x=text(p.get('x')), y=text(p.get('y')))
        return text(k)
    uses, on = {}, {}
    for e in edges:
        if e.get('claim'): uses.setdefault(e['claim'], []).append(e)
        on.setdefault(e.get('page'), []).append(e)
    out, settled_rows = {}, {}
    for i, e in enumerate(edges):
        pk = e.get('page')
        if e.get('section') != 'argument' or (pages and pk not in pages): continue
        k = e.get('claim')
        listed = {'side': e.get('side', ''), 'text': text(k) if k else e.get('text') or ''}
        if k and (by.get(k) or {}).get('kind') != 'claim':
            settled_rows.setdefault(pk, []).append(listed); continue
        rid, words = (k, text(k)) if k else (f'row:{i}', e.get('text') or '')
        if not words.strip(): continue
        if correction(e) or grounded(by.get(k)) or (not everything and (k in single or settled(ledger, pk, rid, words))):
            settled_rows.setdefault(pk, []).append(listed); continue
        row = {'id': rid, 'edge': i, 'side': e.get('side', ''), 'text': words, 'has_page': bool(k)}
        if k:
            row['own_page_rows'] = [{'section': x['section'], 'side': x.get('side', ''), 'text': text(x['claim']) if x.get('claim') else x.get('text', '')}
                                    for x in on.get(k, [])]
            row['also_used'] = [{'page': u['page'], 'page_text': describe(u['page'])[:160], 'section': u['section'], 'side': u.get('side', '')}
                                for u in uses[k] if not (u['page'] == pk and u['section'] == 'argument')]
            row['cites_url'] = bool(IT.parse_extra(e.get('extra')).get('url'))
            row['linkage_page'] = e.get('link') or ''
        g = out.setdefault(pk, {'parent': pk, 'parent_kind': (by.get(pk) or {}).get('kind', 'topic'), 'parent_text': describe(pk),
                                'parent_findings': [text(x['claim']) if x.get('claim') else x.get('text', '')
                                                    for x in on.get(pk, []) if x['section'] == 'evidence'], 'rows': []})
        g['rows'].append(row)
    for pk, g in out.items(): g['other_rows'] = settled_rows.get(pk, [])
    return list(out.values())


def cut(gs, size):
    """Batches of about `size` reasons, never splitting a page."""
    batches, cur, n = [], [], 0
    for g in gs:
        if cur and n + len(g['rows']) > size: batches.append(cur); cur, n = [], 0
        cur.append(g); n += len(g['rows'])
    if cur: batches.append(cur)
    return batches


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith('-'): sys.exit(__doc__[__doc__.index('usage:'):].rstrip())
    out = a[0]
    content = a[a.index('--content') + 1] if '--content' in a else os.path.join(os.path.dirname(HERE), 'content')
    size = int(a[a.index('--size') + 1]) if '--size' in a else 40
    pages = set(a[a.index('--pages') + 1].split(',')) if '--pages' in a else None
    gs = groups(K.Tables(content), pages, everything='--all' in a, ledger=judged(), single=brought_in())
    batches = cut(gs, size)
    os.makedirs(out, exist_ok=True)
    for n, b in enumerate(batches):
        with open(os.path.join(out, 'b%03d.json' % n), 'w', encoding='utf-8') as fh:
            json.dump({'batch': n, 'pages': b}, fh, indent=1, ensure_ascii=False)
    print(f'{sum(len(g["rows"]) for g in gs)} reasons on {len(gs)} pages in {len(batches)} batches -> {out}')


if __name__ == '__main__':
    main()
