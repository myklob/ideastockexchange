"""File the decisions of a splitting run in the tables. A compound reason becomes atomic claims, and every part of it
that argued something is filed where that kind of thing is argued; nothing argued is deleted.

  core      replaces the reason's sentence. The reason keeps its page, its key, its side and everything filed on it,
            so every link to it still lands, and it reads the new words everywhere it is listed.
  because   each becomes a reason to agree on the reason's own page
  bridge    becomes the one sentence on the reason's linkage page that says how it bears on the page it is listed on;
            the linkage page is opened empty if the reason had none, and an empty one starts where the reason already
            read, so opening it moves no score. If that page already has its sentence, the bridge is filed there as a
            reason to agree.
  siblings  each becomes a new reason beside the first, on the same page and side
  findings  each becomes a finding in the Evidence Ledger of the reason's own page
  dropped   a detail that claimed nothing: kept in judged.json with why, filed nowhere

A part split off a sentence that cited a source keeps that source, and not the date a fact-check stamped on the
sentence: the part's own words were never checked, and a row that says it was is not handed out to be. New rows
are appended, never inserted, because other records name a row by where it sits in edges.csv. A reason that is words
only is given a page when something needs one to sit on: filed beside the reason instead, a half that only backs it up
would count one point twice in a sum of reasons.

A core that says word for word what a finding on the reason's own page says is one claim on two pages: a fact-check had
filed the bare fact a compound reason rests on under it, and the reason now states only that fact. The reason takes the
finding's source and strength, as a reason that states only checked facts always has, and the finding's page, which holds
nothing of its own, is folded into it: moved.csv sends its address on, factcheck/split.json says the reason is the whole
fact, and its place in edges.csv goes to the last row, because a reason that is words only is named by where it sits.

A decision is held, and its reason left exactly as it was, when any sentence in it fails the stand-alone rule
(standalone.py), carries a number the reason and its page did not, or repeats another part; when the reason's words
have changed since its batch was cut; when it is listed on a page that argues a number and the decision has a bridge,
because such a reason has no linkage page; when it is a correction
a fact-check filed, whose words were checked against its source as they stand; or when its page says what it rests
on (an evidence type), because that strength was given to the sentence as it reads and a rewrite could leave it on
an inference the source never stated; or when its core is word for word another page that cannot be folded into it. Held decisions are listed in the report
and not recorded.

judged.json records every reason judged, with the words it was judged in. It is read first and written after, so
filing the same decisions twice adds nothing; a second reader's decision replaces one a first reader made alone. A heading somebody typed for a reason's page because its words did not
stand alone (`standalone`) repeats the compound sentence, and the core stands alone or is held, so the heading is
taken off and its words are kept there.

usage: python3 apply.py BATCHDIR [JOURNAL ...] [--decisions FILE] [--content DIR] [--ledger judged.json] [--first-pass]
                       [--split factcheck/split.json] [--report FILE] [--dry]
  JOURNAL is a Workflow run's journal.jsonl. A batch is filed from its second reader's decisions; --first-pass also
  files a batch only the first editor finished. --decisions FILE is {batch name: [decisions]} from a second reading
  made some other way, and files exactly the reasons it lists; with --first-pass they are recorded as one reader's.
"""
import csv, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ise_tables as IT
import intake as K
import evidence as E
import standalone as STANDALONE
from atomic import batches as B

SPLIT = os.path.join(os.path.dirname(HERE), 'factcheck', 'split.json')
LISTS = ('because', 'siblings', 'findings')
SOURCE = ('url',)
NUMBER = re.compile(r'\d+(?:[.,]\d+)*')


def clean(s):
    s = re.sub(r'\s*—\s*', ', ', str(s or '').strip())
    s = re.sub(r'\s+', ' ', s.replace('–', '-'))
    return s + '.' if s and s[-1] not in '.?!"”\')' else s


def norm(s): return re.sub(r'[^a-z0-9]+', ' ', (s or '').lower()).strip()


def numbers(s): return {n.rstrip('.,') for n in NUMBER.findall(s or '')}


def tidy(d):
    out = {'verdict': d.get('verdict'), 'core': clean(d.get('core')), 'bridge': clean(d.get('bridge')),
           'dropped': str(d.get('dropped') or '').strip(), 'problem': str(d.get('problem') or '').strip()}
    for name in LISTS: out[name] = [clean(t) for t in d.get(name) or [] if str(t).strip()]
    return out


def faults(d, was, around, known=()):
    """Why a rewrite cannot be filed as written, as a list of plain sentences; empty when it can. A part that says word
    for word what a page (`known`) already says lists that page and writes nothing, so its words are not checked again."""
    out = []
    if not d['core']: return ['it has no core claim']
    said = [('core', d['core'])] + [(n, t) for n in LISTS for t in d[n]] + ([('bridge', d['bridge'])] if d['bridge'] else [])
    allowed = numbers(was) | numbers(around)
    for name, t in said:
        if name in LISTS and norm(t) in known: continue
        found = STANDALONE.pointers(t)
        if found: out.append(f'{name} points at something it does not name ({", ".join(found)}): {t}')
        extra = numbers(t) - allowed
        if extra: out.append(f'{name} has a number the reason did not ({", ".join(sorted(extra))}): {t}')
    claims = [norm(t) for n, t in said if n != 'bridge']
    if len(set(claims)) < len(claims): out.append('two of its parts say the same thing')
    return out


def read_journals(paths):
    """Every agent's returned rows, in the order the journals hold them."""
    out = []
    for path in paths:
        with open(path, encoding='utf-8') as fh:
            for line in fh:
                try: j = json.loads(line)
                except ValueError: continue
                r = j.get('result') if j.get('type') == 'result' else None
                if isinstance(r, dict) and isinstance(r.get('rows'), list) and r['rows']: out.append(r['rows'])
    return out


def decisions(results, batch, first_pass=False):
    """The decisions for one batch, and whether a second reader made them: its last result that covers the batch's
    reasons, a second reader's if there is one. A result is this batch's when most of its ids are the batch's."""
    ids = [r['id'] for g in batch['pages'] for r in g['rows']]
    mine = [rows for rows in results
            if len({r.get('id') for r in rows} & set(ids)) >= 0.8 * max(len(ids), len(rows))]
    second = [rows for rows in mine if all('changed' in r for r in rows)]
    if second: return second[-1], True
    if mine and first_pass: return mine[-1], False
    return None, False


class Filer:
    def __init__(self, tables, ledger):
        self.t, self.ledger = tables, ledger
        self.by_text = {}
        for p in tables.pages:
            if p.get('kind') in ('claim', 'belief') and p.get('text'): self.by_text.setdefault(norm(p['text']), p['key'])
        self.count = dict(kept=0, rewritten=0, because=0, siblings=0, findings=0, bridges=0, folded=0, opened=0, held=0, already=0)
        self.held, self.dropped, self.moved, self.free = [], [], {}, []

    def part(self, page, rid, text, second):
        """A reason split off is one claim the same reader or readers already judged, so it is not handed out to be read again."""
        self.ledger[B.ledger_key(page, rid)] = {'verdict': 'part', 'was': text, 'second_reader': second}

    def add(self, page, section, side, text, src, second=False):
        """One new row on `page` saying `text`: on the page that already says exactly that if there is one."""
        t = self.t
        same = self.by_text.get(norm(text))
        if same == page or (same and any(e.get('page') == page and e.get('claim') == same and e.get('section') in ('argument', 'evidence')
                                         for e in t.edges)): return None
        f = {'page': page, 'section': section, 'side': side, 'text': text, 'source': ''}
        if same: key, pages = same, []
        else:
            key = t.new_key(text); pages = [K.new_page(f, t, key)]
            self.by_text[norm(text)] = key
        e = K.page_row(f, t, claim=key)
        if src: e['extra'] = IT.fmt_extra(src)
        t.add(pages, [e])
        if section == 'argument': self.part(page, key, text, second)
        return key

    def bridge(self, e, sentence, second=False):
        t = self.t
        lk = e.get('link')
        if not lk:
            lk, page = K.factor_page(t, 'link', e)
            page['bridge'] = sentence
            t.add([page], []); e['link'] = lk
        elif not (t.by_key.get(lk) or {}).get('bridge'):
            t.by_key[lk]['bridge'] = sentence
        elif not any(x.get('page') == lk and norm(x.get('text')) == norm(sentence) for x in t.edges):
            t.add([], [{'page': lk, 'section': 'argument', 'side': 'agree', 'text': sentence}])
            self.part(lk, f'row:{len(t.edges) - 1}', sentence, second)

    def open(self, e, page):
        """A reason that was words only gets a page of its own, so that what supports it has somewhere to be filed."""
        t = self.t; f = {'page': page, 'section': 'argument', 'side': e.get('side', ''), 'text': e.pop('text'), 'source': ''}
        k = t.new_key(f['text'])
        t.add([K.new_page(f, t, k)], [])
        e['claim'] = k; self.count['opened'] += 1
        return k

    def spare(self, f, k):
        """Where in edges.csv page f is listed, when it can be folded into reason k: a finding for k, listed nowhere
        else, with nothing filed on it and nothing else in the tables naming it. None when it cannot."""
        t, page = self.t, self.t.by_key[f]
        at = [i for i, e in enumerate(t.edges) if f in e.values()]
        if len(at) != 1: return None
        e = t.edges[at[0]]
        if (e.get('page'), e.get('section'), e.get('side'), e.get('claim')) != (k, 'evidence', 'agree', f): return None
        if any(e.get(c) for c in ('link', 'imp', 'uniq', 'drives')): return None
        if any(v for c, v in page.items() if c not in ('key', 'kind', 'text', 'parent', 'tab', *E.FIELDS)): return None
        if any(f in p.values() for p in t.pages if p is not page): return None
        for path in glob.glob(os.path.join(t.content, '*.csv')):
            if os.path.basename(path) in ('pages.csv', 'edges.csv', 'moved.csv'): continue
            with open(path, encoding='utf-8', newline='') as fh:
                if any(f in row for row in csv.reader(fh)): return None
        return at[0]

    def fold(self, f, k, e, at):
        """One claim, one page: reason k says exactly what finding f says, so k takes f's source and strength."""
        t, page = self.t, self.t.by_key[f]
        for c in E.FIELDS:
            if page.get(c): t.by_key[k][c] = page[c]
        x, found = IT.parse_extra(e.get('extra')), IT.parse_extra(t.edges[at].get('extra'))
        if not (x.get('url') and x.get('checked')): e['extra'] = IT.fmt_extra(dict(x, **{c: found[c] for c in ('url', 'checked') if found.get(c)}))
        if t.edges[at].get('source') and not e.get('source'): e['source'] = t.edges[at]['source']
        t.pages.remove(page); del t.by_key[f]
        t.edges[at] = {}
        self.free.append(at); self.moved[f] = k; self.count['folded'] += 1

    def settle(self):
        """Fill each place a folded finding left with the last row, so no other row changes place. A row that is words
        only is named by its place, so a judged one that is moved takes its record with it."""
        t = self.t
        for i in sorted(self.free, reverse=True):
            e = t.edges.pop()
            if i == len(t.edges): continue
            t.edges[i] = e
            was, now = (B.ledger_key(e.get('page'), f'row:{n}') for n in (len(t.edges), i))
            if not e.get('claim') and was in self.ledger: self.ledger[now] = self.ledger.pop(was)
        self.free = []

    def hold(self, page, rid, why):
        self.count['held'] += 1
        self.held.append((page, rid, why))

    def file(self, group, row, d, second):
        t, page, rid = self.t, group['parent'], row['id']
        key = B.ledger_key(page, rid)
        old = self.ledger.get(key) or {}
        if old.get('was') == row['text'] and (old.get('second_reader') or not second):
            self.count['already'] += 1; return
        e = t.edges[row['edge']] if row['edge'] < len(t.edges) else {}
        k = e.get('claim') or ''
        now = (t.by_key.get(k) or {}).get('text') if k else e.get('text')
        if e.get('page') != page or e.get('section') != 'argument' or (k or f'row:{row["edge"]}') != rid or now != row['text']:
            return self.hold(page, rid, 'its words or its place have changed since the batch was cut')
        d = tidy(d)
        if d['verdict'] != 'rewrite' or d['core'] == row['text']:
            self.ledger[key] = {'verdict': 'keep', 'was': row['text'], 'second_reader': second}
            self.count['kept'] += 1; return
        wrong = faults(d, row['text'], group.get('parent_text', ''), self.by_text)
        if d['bridge'] and (t.by_key.get(page) or {}).get('kind') in B.QUESTION:
            wrong.append('it is listed on a page that argues a number, whose reasons have no linkage page')
        if k and t.by_key[k].get('kind') != 'claim': wrong.append('its page is not a claim page')
        if B.correction(e):
            wrong.append('it is a correction a fact-check filed, in words that were checked against its source')
        if k and B.grounded(t.by_key[k]):
            wrong.append('its page says what it rests on, a strength given to the sentence as it reads')
        if page not in t.by_key and (d['bridge'] or d['siblings']):
            wrong.append('it is listed on a topic page, which takes no linkage page and no reason of its own')
        needs = not k and (d['because'] or d['bridge'] or d['findings'])
        twin = self.by_text.get(norm(d['core'])) if k or needs else None
        at = self.spare(twin, k) if k and twin and twin != k else None
        if twin and twin != k and at is None: wrong.append(f'another page already says exactly that ({twin})')
        if wrong: return self.hold(page, rid, '; '.join(wrong))
        src = {n: v for n, v in IT.parse_extra(e.get('extra')).items() if n in SOURCE}
        if needs:
            k = self.open(e, page); self.ledger.pop(key, None); key = B.ledger_key(page, k)
        if k:
            if self.by_text.get(norm(row['text'])) == k: del self.by_text[norm(row['text'])]
            t.by_key[k]['text'] = d['core']
            alone = t.by_key[k].pop('standalone', '')
            if at is not None: self.fold(twin, k, e, at)
            self.by_text[norm(d['core'])] = k
            for s in d['because']: self.count['because'] += bool(self.add(k, 'argument', 'agree', s, src, second))
            for s in d['findings']: self.count['findings'] += bool(self.add(k, 'evidence', 'agree', s, src))
            for s in d['siblings']: self.count['siblings'] += bool(self.add(page, 'argument', e.get('side') or 'agree', s, src, second))
            if d['bridge']: self.bridge(e, d['bridge'], second); self.count['bridges'] += 1
        else:
            alone, e['text'] = '', d['core']
            for s in d['siblings']:
                t.add([], [{'page': page, 'section': 'argument', 'side': e.get('side', ''), 'text': s}])
                self.part(page, f'row:{len(t.edges) - 1}', s, second)
                self.count['siblings'] += 1
        if d['dropped']: self.dropped.append((page, rid, d['dropped']))
        self.ledger[key] = dict({'verdict': 'rewrite', 'was': row['text'], 'second_reader': second},
                                **{n: d[n] for n in ('core', *LISTS, 'bridge', 'dropped', 'problem') if d[n]},
                                **({'folded': twin} if at is not None else {}), **({'standalone': alone} if alone else {}))
        self.count['rewritten'] += 1

    def batch(self, batch, rows, second):
        waiting = {}
        for g in batch['pages']:
            for r in g['rows']: waiting.setdefault(r['id'], []).append((g, r))
        for d in rows:
            # a claim listed on two pages of one batch is judged once for each; a decision that names its page goes there
            mine = waiting.get(d.get('id')) or []
            at = next((i for i, (g, _) in enumerate(mine) if g['parent'] == d.get('page')), 0)
            if mine: self.file(*mine.pop(at), d, second)

    def report(self):
        c = self.count
        out = [f'{c["rewritten"]} reasons rewritten as one claim each, {c["kept"]} kept as they were, {c["held"]} held, '
               f'{c["already"]} filed before.',
               f'Filed from them: {c["because"]} reasons on the rewritten reasons\' own pages, {c["siblings"]} new reasons beside them, '
               f'{c["findings"]} findings, {c["bridges"]} sentences on linkage pages.']
        if c['folded']: out.append(f'{c["folded"]} findings that said word for word what the reason above them now says were folded into it.')
        if self.dropped:
            out.append('\nDetails dropped because they claimed nothing that bears on anything:')
            out += [f'  {page} | {rid}: {what}' for page, rid, what in self.dropped]
        if self.held:
            out.append('\nHeld, and left exactly as they were:')
            out += [f'  {page} | {rid}: {why}' for page, rid, why in self.held]
        return '\n'.join(out)


def write_moved(path, moved):
    """Add the pages folded away to moved.csv, each with the page its address now leads to."""
    rows = {}
    if os.path.exists(path):
        with open(path, encoding='utf-8', newline='') as fh: rows = {r['key']: r['to'] for r in csv.DictReader(fh)}
    rows.update(moved)
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n'); w.writerow(('key', 'to'))
        w.writerows(sorted(rows.items()))


def whole(path, moved, by_key):
    """Say in the fact-check's own record that each reason a finding was folded into is now the fact itself."""
    if not moved or not os.path.exists(path): return
    with open(path, encoding='utf-8') as fh: items = json.load(fh)
    into = set(moved.values())
    for x in items:
        if x.get('claim') in into and x.get('kind') == 'fact': x.update(kind='whole', was=by_key[x['claim']]['text'], fact='')
    with open(path, 'w', encoding='utf-8') as fh: fh.write('[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False) for x in items) + '\n]\n')


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    def opt(name, default=None):
        if name not in a: return default
        i = a.index(name); v = a[i + 1]; del a[i:i + 2]; return v
    content = opt('--content', os.path.join(os.path.dirname(HERE), 'content'))
    ledger_path, report_path, given, split_path = opt('--ledger', B.JUDGED), opt('--report'), opt('--decisions'), opt('--split', SPLIT)
    first, dry = '--first-pass' in a, '--dry' in a
    a = [x for x in a if not x.startswith('--')]
    batch_dir, journals = a[0], a[1:]
    tables, ledger = K.Tables(content), B.judged(ledger_path)
    filer, results, unread, read = Filer(tables, ledger), read_journals(journals), [], {}
    if given:
        with open(given, encoding='utf-8') as fh: read = json.load(fh)
    for name in sorted(os.listdir(batch_dir)):
        if not name.endswith('.json'): continue
        with open(os.path.join(batch_dir, name), encoding='utf-8') as fh: batch = json.load(fh)
        rows, second = (read[name[:-5]], not first) if name[:-5] in read else decisions(results, batch, first)
        if rows is None: unread.append(name[:-5]); continue
        filer.batch(batch, rows, second)
    text = filer.report() + (f'\n\n{len(unread)} batches have no decision to file yet.' if unread else '')
    filer.settle()
    if not dry:
        tables.write()
        if filer.moved:
            write_moved(os.path.join(content, 'moved.csv'), filer.moved)
            whole(split_path, filer.moved, tables.by_key)
        with open(ledger_path, 'w', encoding='utf-8') as fh: json.dump(ledger, fh, indent=1, ensure_ascii=False, sort_keys=True); fh.write('\n')
    if report_path:
        with open(report_path, 'w', encoding='utf-8') as fh: fh.write(text + '\n')
    print(text)
    return filer


if __name__ == '__main__':
    main()
