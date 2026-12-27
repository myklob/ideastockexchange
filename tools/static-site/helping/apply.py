"""File the helping arguments a run settled on, each as an assumption row, side agree, on its argument's linkage page.

  the page     a helping argument is a claim with a page of its own. One that says word for word what a claim on the site
               already says is that claim, so two arguments that need the same thing list the same page
  the linkage  an argument with no linkage page is given an empty one, which starts where the argument already read
  the score    listing one moves no Score: a linkage is held by a helping argument only once somebody argues against it
               there (tally.held). Nothing is filed for or against one here, so what it is worth is left to readers

A decision is held, and nothing filed for it, when a sentence in it fails the stand-alone rule (standalone.py), runs past
WORDS words, carries a number the batch did not show, joins two claims with because, so or a semicolon, or repeats the argument or
the belief; when the argument's or the belief's words have changed since the batch was cut; when the argument is no longer
listed there; or when the claim it names rests, at any depth, on the page that would list it, which would argue in a circle.
Held decisions are listed in the report and not recorded, so the next run hands them out again. New rows are appended, never
inserted, because an entry's place says when it arrived.

judged.json records every argument judged, by belief and argument, with the words it was judged in, the pages it was given, and
why where it needs none. It is read first and written after, so filing the same decisions twice adds nothing.

usage: python3 apply.py BATCHDIR JOURNAL [JOURNAL ...] [--content DIR] [--ledger judged.json] [--edits FILE] [--report FILE] [--dry]
  JOURNAL is a Workflow run's journal.jsonl; only a second reader's decisions are filed. --edits FILE is {sentence: new words}
  for sentences reworded by hand after the run; an empty string drops one.
"""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import ise_tables as IT
import intake as K
import integrity as I
import standalone as STANDALONE
from helping import batches as B

WORDS = 32
NUMBER = re.compile(r'\d+(?:[.,]\d+)*')


def decisions(journals):
    """{(belief, argument): row} from the second readers of each run, a later run's in place of an earlier one's."""
    out = {}
    for path in journals:
        with open(path, encoding='utf-8') as fh:
            for line in fh:
                j = json.loads(line)
                r = j.get('result') if j.get('type') == 'result' else None
                for row in (r.get('rows') or []) if isinstance(r, dict) else []:
                    if 'note' in row: out[row['belief'], row['id']] = row
    return out


def handed_out(folder):
    """{(belief, argument): (the belief's words, the argument's entry, everything the batch showed of the belief)}"""
    out = {}
    for path in sorted(glob.glob(os.path.join(folder, 'h*.json'))):
        with open(path, encoding='utf-8') as fh:
            for g in json.load(fh):
                shown = json.dumps(g, ensure_ascii=False)
                for r in g['arguments']:
                    if 'done' not in r: out[g['belief'], r['id']] = (g['text'], r, shown)
    return out


def fault(text, belief, argument, shown):
    """What is wrong with a sentence, or None."""
    plain = lambda s: re.sub(r'\W+', ' ', s.lower()).strip()
    if STANDALONE.pointers(text): return 'does not stand alone: ' + ', '.join(STANDALONE.pointers(text))
    if not re.match(r'[A-Z0-9"“\'‘]', text) or not text.endswith(('.', '."', '.”')): return 'is not a sentence'
    if re.search(r'[—–;]|\bbecause\b|, so (?!that\b)', text): return 'joins two claims or carries a dash'
    if len(text.split()) > WORDS: return f'has {len(text.split())} words'
    if plain(text) in (plain(belief), plain(argument)): return 'repeats the argument or the belief'
    new = [n for n in NUMBER.findall(text) if n not in shown]
    if new: return 'carries a number the page does not: ' + ', '.join(new)


def reads(pages, edges):
    """{page: the pages a Score of it reads}, as integrity.cycles_in_tables walks them."""
    kinds, out = {p['key']: p.get('kind') for p in pages if p.get('key')}, {}
    for e in edges:
        needs = I.helping_argument(kinds.get(e.get('page')), e)
        if needs or e.get('section') in ('argument', 'evidence', 'prediction', 'component', 'interest_listing'):
            for k in (e.get('claim'), e.get('link')):
                if k: out.setdefault(e['page'], set()).add(k)
    return out


def rests_on(graph, start, target):
    seen, todo = {start}, [start]
    while todo:
        at = todo.pop()
        if at == target: return True
        for k in graph.get(at, ()):
            if k not in seen: seen.add(k); todo.append(k)
    return False


def file(tables, decided, batches, ledger, edits=None):
    """File every decision. Returns (keys of new claim pages, keys reused, linkage pages opened, held as [(where, sentence, why)])."""
    edits, by = edits or {}, tables.by_key
    have = {(p.get('text') or '').lower(): p['key'] for p in tables.pages if p.get('kind') in ('claim', 'belief')}
    row = {(e.get('page'), e.get('claim')): e for e in tables.edges if e.get('section') == 'argument' and e.get('claim')}
    graph = reads(tables.pages, tables.edges)
    new, reused, opened, held = [], [], [], []
    for (belief, claim), d in decided.items():
        where = B.ledger_key(belief, claim)
        if (belief, claim) not in batches: held.append((where, '', 'was not handed out')); continue
        belief_text, entry, shown = batches[belief, claim]
        if B.settled(ledger, belief, claim, belief_text, entry['text']): continue
        e = row.get((belief, claim))
        if e is None: held.append((where, '', 'is no longer listed there')); continue
        now = lambda k: by[k].get('standalone') or by[k]['text']
        if (now(belief), now(claim)) != (belief_text, entry['text']): held.append((where, '', 'has changed since the batch was cut')); continue
        texts = [t for t in (edits.get(h['text'].strip(), h['text'].strip()) for h in d['helping']) if t]
        # the words of a claim that already has a page were settled there
        bad = [(where, t, why) for t in texts if t.lower() not in have or t.lower() in (belief_text.lower(), entry['text'].lower()) for why in [fault(t, belief_text, entry['text'], shown)] if why]
        for t in texts:
            k = have.get(t.lower())
            if k and not any(t == x[1] for x in bad) and any(rests_on(graph, k, at) for at in (belief, claim, e.get('link')) if at): bad.append((where, t, 'would argue in a circle'))
        if bad: held += bad; continue
        keys = []
        for t in dict.fromkeys(texts):
            if not e.get('link'):
                k, page = K.factor_page(tables, 'link', e)
                tables.add([page], []); e['link'] = k; opened.append(k); graph.setdefault(belief, set()).add(k)
            f = dict(page=e['link'], section='assumption', side='agree', text=t, source='')
            key, pages = have.get(t.lower()), []
            if key: reused.append(key)
            else:
                key = tables.new_key(t); pages = [K.new_page(f, tables, key)]; have[t.lower()] = key; new.append(key)
            if not any(x.get('page') == e['link'] and x.get('section') == 'assumption' and x.get('claim') == key for x in tables.edges[-4:]):
                tables.add(pages, [K.page_row(f, tables, claim=key)])
            graph.setdefault(e['link'], set()).add(key); keys.append(key)
        ledger[where] = {'belief': belief_text, 'was': entry['text'], 'needs': keys, **({} if keys else {'why_none': d.get('why_none', '')})}
    return new, reused, opened, held


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0].startswith('-'): sys.exit(__doc__[__doc__.index('usage:'):].rstrip())
    opt = lambda name, default=None: a[a.index(name) + 1] if name in a else default
    given = {i + 1 for i, x in enumerate(a) if x.startswith('--') and x != '--dry'}
    journals = [x for i, x in enumerate(a[1:], 1) if not x.startswith('--') and i not in given]
    path, edits = opt('--ledger', B.JUDGED), {}
    if opt('--edits'):
        with open(opt('--edits'), encoding='utf-8') as fh: edits = json.load(fh)
    tables, ledger = K.Tables(opt('--content', os.path.join(os.path.dirname(HERE), 'content'))), B.judged(path)
    before = len(ledger)
    new, reused, opened, held = file(tables, decisions(journals), handed_out(a[0]), ledger, edits)
    loops = I.cycles_in_tables(tables.pages, tables.edges)
    if loops: sys.exit(f'nothing written: the tables would argue in a circle: {loops[0]}')
    if '--dry' not in a:
        tables.write()
        with open(path, 'w', encoding='utf-8') as fh: json.dump(dict(sorted(ledger.items())), fh, indent=0, ensure_ascii=False); fh.write('\n')
    if opt('--report'):
        with open(opt('--report'), 'w', encoding='utf-8') as fh: json.dump({'new': new, 'reused': reused, 'opened': opened, 'held': held}, fh, indent=1, ensure_ascii=False)
    print(f'{len(ledger) - before} arguments judged; {len(new)} new claim pages, {len(reused)} pages listed again, {len(opened)} linkage pages opened, {len(held)} held')
    for h in held: print('  held:', *h, sep=' | ')


if __name__ == '__main__':
    main()
