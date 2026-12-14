"""File fact-check verdicts in the tables, never editing or deleting a word that is already published.

  ok          the row's extra cell gains the source's url (when it had none, or as 'read:' when the checker read another)
              and 'checked: <date>'. A finding (evidence, person, law) is what its source reports, so its claim page, if
              it says nothing yet about what it rests on, gains the etype of the source the checker read, and starts
              where that kind of source puts it (evidence.py) instead of at the coin flip. Only etype is written: one
              source read is one finding, so ERQ and ERP stay blank and read as one replication, fully consistent.
              A reason (argument, cba, prediction) is a checked fact and an inference drawn from it, and the source
              vouches only for the fact. The checker's 'fact' (the row's words with the inference taken out) is filed
              as its own claim page, holding the source's etype, as a finding to agree on the reason's page; the reason
              is still scored as a reason. A fact equal to the reason's words grounds the reason itself. A row that is
              words only has no page to hold either.
  wrong       the correction (which survived a refute check) becomes a claim page filed as a reason to disagree on the
              row's own claim page, tagged challenge.misquoted (a finding, work, person or law) or truth.premise-false;
              a row that is words only is first given a page holding a copy of its words. The correction's etype is set
              from where its source was read, so it weighs what its source weighs: a study, an official record, the press.
  disputed, unverifiable, opinion   nothing changes; unverifiable rows are listed in the report for the owner

factcheck/judged.json records every row's verdict (and, for one left unverifiable, why), under the row's name
(batches.row_key), never its index. It is read first and written after, so applying the same verdicts twice, or in rounds as a run comes back, never files a correction twice, and
batches.py does not hand a judged row out again.

A verdict's source_kind, when it names an evidence tier (evidence.ESIW), is the tier; otherwise the tier is read from
the source's host (etype_of), which cannot tell a study posted on a university site from a press release.

usage: python3 apply.py BATCHDIR verdicts.json --today YYYY-MM-DD [--content DIR] [--ledger judged.json] [--report FILE] [--dry]
       python3 apply.py --stamped [--rows 0,5,54] [--beliefs key,...] [--tier ROW=etype ...] [--content DIR] [--dry]
       python3 apply.py --split factcheck/split.json [--beliefs key,...] [--claims key,...] [--report FILE] [--content DIR] [--dry]
  --stamped grounds findings an earlier run already confirmed: a 'checked' date and a source address on the row and no
  correction tag. --split does the same for confirmed reasons from split.json, the record of the fact pulled out of
  each one (one entry per reason page: its words when read, 'whole', 'fact' or 'none', the fact, and an optional etype
  where the source's host misnames it); an entry whose reason has been reworded since is left for a new read.
"""
import json, os, re, sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ise_tables as IT
import intake as K
import evidence as E
import standalone as S
from factcheck.batches import row_key

FINDING = ('evidence', 'media', 'person', 'law')
REASON = ('argument', 'cba', 'prediction')
STUDY = re.compile(r'(doi\.org$|pubmed|ncbi\.nlm\.nih\.gov$|nature\.com$|sciencedirect\.com$|springer\.com$|wiley\.com$|jstor\.org$|'
                   r'nber\.org$|arxiv\.org$|ssrn\.com$|tandfonline\.com$|plos\.org$|science\.org$|thelancet\.com$|nejm\.org$|bmj\.com$|'
                   r'jamanetwork\.com$|academic\.oup\.com$|cambridge\.org$)')
RECORD = re.compile(r'(\.gov(\.[a-z]{2})?$|\.mil$|\.gc\.ca$|\.gov\.uk$|europa\.eu$|courtlistener\.com$|legislature|\.leg\.|un\.org$|who\.int$|'
                    r'oecd\.org$|imf\.org$|worldbank\.org$|law\.cornell\.edu$)')
BANNED = re.compile(r'\b(corpus|readout|provenance|conformance|epistemic|damped|residual|heuristic|semantic)(s|es)?\b', re.I)


def clean(s):
    s = re.sub(r'\s*\u2014\s*', ', ', str(s or '').strip())  # an em dash becomes a comma
    s = re.sub(r'(?<=\d)–(?=\d)', '-', s).replace('–', '-')
    return re.sub(r'\s+', ' ', s)


def host(url):
    h = (urlparse(url).hostname or '').lower()
    return h[4:] if h.startswith('www.') else h


def etype_of(url):
    # a journal article on a .gov host (PubMed, PMC) is a study, not an official record, so studies are matched first
    h = host(url)
    return 'observational' if STUDY.search(h) else 'record' if RECORD.search(h) else 'news'


def tier(v, url):
    k = str((v or {}).get('source_kind') or '').strip().lower().replace(' ', '_').replace('-', '_')
    return k if k in E.ESIW else etype_of(url)


def ground(page, etype):
    """Start a confirmed claim from its source, unless its page already says what it rests on."""
    if not page or page.get('kind', 'claim') != 'claim' or etype not in E.ESIW: return False
    if any(str(page.get(f) or '').strip() for f in E.FIELDS): return False
    page['etype'] = etype
    return True


def fact_ok(fact, text):
    """Why a fact pulled out of a reason cannot be filed, or None."""
    if not fact or fact == clean(text): return 'no narrower fact'
    if BANNED.search(fact) or '\u2014' in fact: return 'an engine word or a dash'
    return S.why(fact) and 'points outside itself'


def split(tables, claim, kind, fact, url, etype, source, checked):
    """File the fact a confirmed reason rests on. kind 'whole' (the reason states only checked facts) grounds the
    reason's own page; kind 'fact' files the fact as its own claim page, holding the source's etype, as a finding to
    agree on the reason's page, so the source's strength reaches the fact and the inference is still scored as a
    reason. Returns (what was done or why not, new page, new row)."""
    page = tables.by_key.get(claim or '')
    if not page or page.get('kind', 'claim') != 'claim': return 'no claim page', None, None
    if kind == 'whole': return ('grounded' if ground(page, etype) else 'already rests on something'), None, None
    if kind != 'fact': return 'no separable fact', None, None
    fact = clean(fact)
    bad = fact_ok(fact, page.get('text'))
    if bad: return bad, None, None
    for e in tables.edges:
        if e.get('page') == claim and e.get('section') == 'evidence' and clean(tables.by_key.get(e.get('claim') or '', {}).get('text')) == fact:
            return 'already split', None, None
    row = {'page': claim, 'section': 'evidence', 'side': 'agree', 'claim': None, 'source': source or host(url),
           'extra': IT.fmt_extra({'url': K._cell(url), 'checked': checked})}
    same = next((p for p in tables.by_key.values() if p.get('kind', 'claim') == 'claim' and clean(p.get('text')) == fact), None)
    if same:  # one claim, one page: the same fact pulled out of two reasons is filed on both
        ground(same, etype); row['claim'] = same['key']
        return 'split onto an existing page', None, row
    key = tables.new_key(fact)
    pg = {'key': key, 'kind': 'claim', 'text': fact, 'parent': claim, 'etype': etype}
    tables.by_key[key] = pg
    row['claim'] = key
    return 'split', pg, row


def stamped(tables, ids=None, beliefs=None, tiers=None):
    """Ground the claim pages of rows a past run confirmed. Returns what was set, one entry per page grounded."""
    out = []
    for i, e in enumerate(tables.edges):
        if ids is not None and i not in ids: continue
        x = IT.parse_extra(e.get('extra'))
        url = x.get('read') or x.get('url') or ''
        if not x.get('checked') or x.get('tag') or not url.startswith('http') or e.get('section') not in FINDING: continue
        if beliefs and tables.root(e.get('page', '')) not in beliefs: continue
        t = (tiers or {}).get(i) or etype_of(url)
        if ground(tables.by_key.get(e.get('claim') or ''), t):
            out.append({'id': i, 'claim': e['claim'], 'etype': t, 'source': url})
    return out


def apply(tables, rows, verdicts, today, applied=frozenset()):
    """(new pages, new edges, report, row names filed); changes the extra cell of confirmed rows in tables.edges in place.
    report['rows'] maps each verdict's id to the name of the row it was judged on, as the row reads once filed."""
    edges = tables.edges
    at = {row_key(e): n for n, e in enumerate(edges)}
    new_pages, new_edges, filed = [], [], set()
    report = {'ok': 0, 'wrong': [], 'unverifiable': [], 'disputed': 0, 'opinion': 0, 'skipped': [], 'grounded': [], 'rows': {}}
    for v in sorted(verdicts, key=lambda x: x['id']):
        r = rows.get(v['id'])
        name = (r or {}).get('row')
        i = at.get(name, -1) if name else v['id']
        if (name or (0 <= i < len(edges) and row_key(edges[i]))) in applied: continue
        e = edges[i] if 0 <= i < len(edges) else None
        if not r or not e or (r.get('claim') or '') != (e.get('claim') or '') or r['section'] != e.get('section'):
            report['skipped'].append({'id': i, 'why': 'the row moved since the batch was written'}); continue
        verdict = v['verdict']
        report['rows'][v['id']] = row_key(e)
        if verdict in ('opinion', 'disputed'): report[verdict] += 1; continue
        if verdict == 'unverifiable':
            report['unverifiable'].append({'id': i, 'page': e['page'], 'text': r['text'], 'why': v.get('why', '')}); continue
        url = (v.get('source_url') or '').strip()
        if verdict == 'ok':
            x = IT.parse_extra(e.get('extra'))
            if url.startswith('http'):
                if not x.get('url'): x['url'] = K._cell(url)
                elif x['url'] != K._cell(url): x['read'] = K._cell(url)
            x['checked'] = today
            e['extra'] = IT.fmt_extra(x)
            if url.startswith('http') and e['section'] in FINDING and ground(tables.by_key.get(e.get('claim') or ''), tier(v, url)):
                report['grounded'].append({'id': i, 'claim': e['claim'], 'etype': tier(v, url), 'source': url})
            elif url.startswith('http') and e['section'] in REASON and v.get('fact'):
                page = tables.by_key.get(e.get('claim') or '') or {}
                kind = 'whole' if clean(v['fact']) == clean(page.get('text')) else 'fact'
                done, pg, row = split(tables, e.get('claim'), kind, v['fact'], url, tier(v, url), e.get('source'), today)
                if pg: new_pages.append(pg)
                if row: new_edges.append(row)
                if done.startswith('split') or done == 'grounded':
                    report['grounded'].append({'id': i, 'claim': row['claim'] if row else e['claim'], 'etype': tier(v, url), 'source': url})
            report['ok'] += 1; filed.add(row_key(e)); continue
        if verdict != 'wrong': continue
        correct = clean(v.get('correct'))
        if not correct or not url.startswith('http') or BANNED.search(correct):
            report['skipped'].append({'id': i, 'why': 'a correction without words, without a source address, or with an engine word'}); continue
        claim = e.get('claim')
        if not claim:
            claim = tables.new_key(r['text'])
            pg = {'key': claim, 'kind': 'claim', 'text': clean(r['text']), 'parent': e['page']}
            new_pages.append(pg); tables.by_key[claim] = pg
            e['claim'] = claim
        key = tables.new_key(correct)
        pg = {'key': key, 'kind': 'claim', 'text': correct, 'parent': claim, 'etype': tier(v, url)}
        new_pages.append(pg); tables.by_key[key] = pg
        tag = 'challenge.misquoted' if e['section'] in FINDING else 'truth.premise-false'
        new_edges.append({'page': claim, 'section': 'argument', 'side': 'disagree', 'claim': key, 'source': host(url),
                          'extra': IT.fmt_extra({'url': K._cell(url), 'checked': today, 'tag': tag})})
        report['wrong'].append({'id': i, 'claim': claim, 'was': r['text'], 'correction': correct, 'source': url, 'etype': pg['etype']})
        report['rows'][v['id']] = row_key(e)
        filed.add(row_key(e))
    return new_pages, new_edges, report, filed


def write_ledger(record, path):
    with open(path, 'w') as fh:  # one row per line, sorted by name, so a diff of the record reads row by row
        fh.write('{\n' + ',\n'.join(f'{json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}' for k, v in sorted(record.items())) + '\n}\n')


def main_stamped(a):
    get = lambda flag, default=None: a[a.index(flag) + 1] if flag in a else default
    content = get('--content', os.path.join(os.path.dirname(HERE), 'content'))
    ids = {int(n) for n in get('--rows').split(',')} if get('--rows') else None
    beliefs = set(get('--beliefs').split(',')) if get('--beliefs') else None
    tiers = {}
    for k, flag in enumerate(a):
        if flag == '--tier':
            n, t = a[k + 1].split('=')
            if t not in E.ESIW: sys.exit(f'{t} is not an evidence tier: {", ".join(E.ESIW)}')
            tiers[int(n)] = t
    tables = K.Tables(content)
    got = stamped(tables, ids, beliefs, tiers)
    for g in got: print(f"row {g['id']}: {g['claim']} -> {g['etype']} ({g['source']})")
    print(f'{len(got)} claim pages grounded')
    if '--dry' in a or not got: return
    IT.write_csv(tables.pages, tables.edges, content, topics=tables.topics)
    print('now run: python3 tools/static-site/sync_content.py --to-workbook')


def split_all(tables, items, tiers=None):
    """Run split() over a record of facts pulled out of confirmed reasons (factcheck/split.json): one entry per reason
    page, {claim, was, kind, fact, etype?}. An entry is skipped when the reason has been reworded since ('was' no
    longer matches) or no confirmed row with a source points at it. Returns (new pages, new rows, report)."""
    rows = {}
    for e in tables.edges:
        x = IT.parse_extra(e.get('extra'))
        url = x.get('read') or x.get('url') or ''
        if e.get('section') in REASON and x.get('checked') and not x.get('tag') and url.startswith('http'):
            rows.setdefault(e.get('claim'), (e, url, x['checked']))
    pages, new, report = [], [], {}
    for it in items:
        page = tables.by_key.get(it['claim']) or {}
        if clean(page.get('text')) != clean(it.get('was')): done = 'reworded since'
        elif it['claim'] not in rows: done = 'no confirmed row with a source'
        else:
            e, url, checked = rows[it['claim']]
            t = (tiers or {}).get(it['claim']) or it.get('etype') or etype_of(url)
            done, pg, row = split(tables, it['claim'], it['kind'], it.get('fact'), url, t, e.get('source'), checked)
            if pg: pages.append(pg)
            if row: new.append(row)
        report.setdefault(done, []).append(it['claim'])
    return pages, new, report


def main_split(a):
    get = lambda flag, default=None: a[a.index(flag) + 1] if flag in a else default
    content = get('--content', os.path.join(os.path.dirname(HERE), 'content'))
    items = json.load(open(get('--split')))
    if get('--beliefs') or get('--claims'):
        tables = K.Tables(content)
        keep = set((get('--claims') or '').split(',')) - {''}
        roots = set((get('--beliefs') or '').split(',')) - {''}
        items = [it for it in items if it['claim'] in keep or (roots and tables.root(it['claim']) in roots)]
    tables = K.Tables(content)
    pages, rows, report = split_all(tables, items)
    for done, keys in sorted(report.items()): print(f'{done}: {len(keys)}')
    if get('--report'): json.dump(report, open(get('--report'), 'w'), indent=1, ensure_ascii=False)
    if '--dry' in a or not (pages or report.get('grounded')): return
    IT.write_csv(tables.pages + pages, tables.edges + rows, content, topics=tables.topics)
    print('now run: python3 tools/static-site/sync_content.py --to-workbook')


def main():
    a = sys.argv[1:]
    if '--stamped' in a: return main_stamped(a)
    if '--split' in a: return main_split(a)
    bdir, vfile = a[0], a[1]
    get = lambda flag, default=None: a[a.index(flag) + 1] if flag in a else default
    today = get('--today')
    if not today: sys.exit('--today YYYY-MM-DD is required')
    content = get('--content', os.path.join(os.path.dirname(HERE), 'content'))
    ledger = get('--ledger', os.path.join(HERE, 'judged.json'))
    record = {}
    if os.path.exists(ledger):
        with open(ledger) as fh: record = json.load(fh)
    applied = {k for k, x in record.items() if x.get('v') in ('ok', 'wrong')}
    rows = {}
    for f in sorted(os.listdir(bdir)):
        if re.match(r'batch_\d{3}\.json$', f):
            for r in json.load(open(os.path.join(bdir, f))): rows[r['id']] = r
    tables = K.Tables(content)
    new_pages, new_edges, report, filed = apply(tables, rows, json.load(open(vfile)), today, applied)
    print(f"ok {report['ok']} ({len(report['grounded'])} claim pages grounded), corrections {len(report['wrong'])}, disputed {report['disputed']}, unverifiable {len(report['unverifiable'])}, "
          f"opinion {report['opinion']}, skipped {len(report['skipped'])}; new pages {len(new_pages)}, new rows {len(new_edges)}")
    if get('--report'): json.dump(report, open(get('--report'), 'w'), indent=1, ensure_ascii=False)
    if '--dry' in a: return
    IT.write_csv(tables.pages + new_pages, tables.edges + new_edges, content, topics=tables.topics)
    for v in json.load(open(vfile)):
        name = report['rows'].get(v['id'])
        if not name or name in applied: continue  # the row moved, or was filed in an earlier round
        x = {'v': v['verdict'], 'date': today}
        if v['verdict'] in ('unverifiable', 'disputed') and v.get('why'): x['why'] = clean(v['why'])[:400]
        if v['verdict'] in ('ok', 'wrong') and name not in filed: continue  # no source
        url = str(v.get('source_url') or '').strip()
        if v['verdict'] in ('ok', 'wrong') and url.startswith('http'): x.update(read=url, etype=tier(v, url))
        record[name] = x
    write_ledger(record, ledger)
    print('now run: python3 tools/static-site/sync_content.py --to-workbook   (never sync_content.py with another flag: '
          'with none it overwrites the CSVs from the workbook)')


if __name__ == '__main__':
    main()
