"""Cut the arguments listed on beliefs into the batch files a helping-arguments run reads.

A necessary helping argument is what has to be true before an argument, if true, bears on the page it is listed on
(CLAUDE.md, An argument lists the helping arguments it needs). A row here is one argument listed on one belief: the
same claim listed on two beliefs is two rows, because what the step needs depends on where it leads. A batch keeps a
belief whole, so a reader sees every argument on it and can give two of them the same helping argument in the same words.

The order is the order to work in: beliefs with an argument whose Linkage reads below 0.70 come first, then the
complete beliefs, then the drafts.

usage: python3 batches.py OUTDIR [--content DIR] [--size 30] [--pages key,key,...]
  only arguments nobody has judged: judged.json records each with the words it was judged in, and one whose words, or whose
  belief's words, have changed since is handed out again. An argument that already lists a helping argument is not handed out.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import render_site as RS

JUDGED = os.path.join(HERE, 'judged.json')
LOW = 0.70


def judged(path=JUDGED):
    if not os.path.exists(path): return {}
    with open(path, encoding='utf-8') as fh: return json.load(fh)


def ledger_key(belief, claim): return f'{belief}|{claim}'


def settled(ledger, belief, claim, belief_text, text):
    d = ledger.get(ledger_key(belief, claim))
    return bool(d) and (d['belief'], d['was']) == (belief_text, text)


def beliefs(c, ledger, only=None):
    """One entry for each belief with an argument still to be judged, in the order to work in."""
    out = []
    for b in c.beliefs:
        key, spec = c.key[b], c.specs[b]
        if only and key not in only: continue
        rows, low = [], False
        for side in ('agree', 'disagree'):
            for d in spec['args'][side]:
                if not RS.is_page(d.get('id')): continue
                link = d.get('link') if RS.is_page(d.get('link')) else None
                there = [c.rowtext(h) for h in c.helping(link)] if link else []
                said = {'id': c.key[d['id']], 'side': side, 'text': c.standalone(d['id'])}
                if there or settled(ledger, key, said['id'], c.standalone(b), said['text']):
                    rows.append({**said, 'done': True, 'helping_already_listed': there}); continue
                low = low or (link is not None and c.link_shown(link) < LOW)
                own = c.specs[d['id']]['args']
                rows.append({**said, 'on_its_own_page': [f'{s}: {c.rowtext(x)}' for s in ('agree', 'disagree') for x in own[s]],
                             'on_its_linkage_page': [f'{s}: {c.rowtext(x)}' for s in ('agree', 'disagree')
                                                     for x in (c.specs[link]['args'][s] if link else [])]})
        if not any('done' not in r for r in rows): continue
        out.append({'belief': key, 'text': c.standalone(b), 'order': (not low, not c.complete(b)),
                    'assumptions': [c.rowtext(x) for col in ('assume_accept', 'assume_reject') for x in spec.get(col, []) if RS.has(x)],
                    'arguments': rows})
    return sorted(out, key=lambda g: g['order'])


def cut(gs, size):
    batches, cur, n = [], [], 0
    for g in gs:
        k = sum('done' not in r for r in g['arguments'])
        if cur and n + k > size: batches.append(cur); cur, n = [], 0
        cur.append(g); n += k
    if cur: batches.append(cur)
    return batches


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith('-'): sys.exit(__doc__[__doc__.index('usage:'):].rstrip())
    opt = lambda name, default: a[a.index(name) + 1] if name in a else default
    c = RS.Corpus(opt('--content', os.path.join(os.path.dirname(HERE), 'content')), 'helping')
    gs = beliefs(c, judged(), set(opt('--pages', '').split(',')) - {''})
    os.makedirs(a[0], exist_ok=True)
    batches = cut(gs, int(opt('--size', 30)))
    for n, b in enumerate(batches):
        with open(os.path.join(a[0], 'h%03d.json' % n), 'w', encoding='utf-8') as fh:
            json.dump([{k: v for k, v in g.items() if k != 'order'} for g in b], fh, indent=1, ensure_ascii=False)
    print(f'{sum("done" not in r for g in gs for r in g["arguments"])} arguments on {len(gs)} beliefs in {len(batches)} batches -> {a[0]}')


if __name__ == '__main__':
    main()
