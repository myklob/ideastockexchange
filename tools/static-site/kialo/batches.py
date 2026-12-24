"""Cut the Kialo claims not yet judged into batches for the editors (kialo.js).

A batch is one debate, or a part of a long one, in the order Kialo shows it, with what an editor needs to read a
claim: the debate's title, the claim it answers and the theses above it, word for word. A claim already in
judged.json with the words it has now is not handed out again, so a rerun cuts only what is left.

    python3 kialo/batches.py OUT [--size 30] [ID ...]      writes OUT/<debate>-<n>.json and prints their paths
"""
import glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEBATES = os.path.join(HERE, 'debates')
LEDGER = os.path.join(HERE, 'judged.json')
SIZE = 30


def debates(folder=DEBATES):
    out = []
    for f in sorted(glob.glob(os.path.join(folder, '*.json')), key=lambda p: int(os.path.basename(p)[:-5])):
        with open(f, encoding='utf-8') as fh: out.append(json.load(fh))
    return out


def judged(path=LEDGER):
    if not os.path.exists(path): return {}
    with open(path, encoding='utf-8') as fh: return json.load(fh)


def rows_of(debate):
    """Every kept claim of a debate as an editor reads it."""
    by = {c['id']: c for c in debate['claims']}

    def above(c):
        path, seen = [], set()
        while c.get('parent') and c['parent'] in by and c['parent'] not in seen:
            seen.add(c['parent']); c = by[c['parent']]
            path.append(c['text'])
        return path[::-1]

    answered = {}
    for c in debate['claims'] + debate.get('also', []):
        if c.get('parent'): answered[c['parent']] = answered.get(c['parent'], 0) + 1
    out = []
    for c in debate['claims']:
        path = above(c)
        out.append({'id': c['id'], 'side': c['side'], 'text': c['text'], 'addresses': c.get('addresses', []),
                    'answers': path[-1] if path else '', 'above': path[:-1], 'answered_by': answered.get(c['id'], 0)})
    return out


def cut(debate, ledger, size=SIZE):
    rows = [r for r in rows_of(debate) if (ledger.get(r['id']) or {}).get('words') != r['text']]
    head = {'debate': str(debate['id']), 'title': debate['title'], 'address': debate['address']}
    return [dict(head, rows=rows[i:i + size]) for i in range(0, len(rows), size)]


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args: sys.exit(__doc__)
    out, want = args[0], set(args[1:])
    size = int(sys.argv[sys.argv.index('--size') + 1]) if '--size' in sys.argv else SIZE
    if '--size' in sys.argv: want.discard(str(size))
    os.makedirs(out, exist_ok=True)
    ledger = judged()
    for d in debates():
        if want and str(d['id']) not in want: continue
        for n, batch in enumerate(cut(d, ledger, size), 1):
            path = os.path.join(out, f'{d["id"]}-{n}.json')
            with open(path, 'w', encoding='utf-8') as fh: json.dump(batch, fh, indent=1, ensure_ascii=False)
            print(path)
