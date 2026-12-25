"""Cut the Kialo claims not yet judged into batches for the editors.

A batch is one debate, or a part of a long one, in the order Kialo shows it, with what an editor needs to read a
claim: the debate's title, the claim it answers and the theses above it. There are three kinds:

  <debate>-<n>.json           the account's claims whose every claim above them is the account's too (kialo.js)
  others-<n>.json             somebody else's claims that the account answered, to be restated in new words
                              (restate.js), each with its debate's title and the account's replies beneath it;
                              a batch may run over several debates, because most debates hold only a few
  <debate>-r<n>.json          the account's replies to somebody else (kialo.js), each under the restatement of the
                              claim it answers, with that claim's own words beside it for the editor to read

The last two read what Kialo sent (fetch.py --raw), because a restatement cannot be written, or a reply to it edited,
without reading the claim. Those batches hold other people's words, so OUT must be outside this repository; a folder
inside it is refused. Only the restatement, written here in new words, is kept (restated.json).

A claim already in judged.json with the words it has now is not handed out again, nor is a claim of somebody else's
that restated.json already holds for the words it has now, so a rerun cuts only what is left. A reply waits until
every claim of somebody else's between it and the account's own claims has a restatement; --replies says how many
are waiting. A claim of the account's that held.json names, and every claim under it, is set aside until a person
has checked it against a source and taken its line out of that file: it is handed to no editor and filed nowhere,
and the claim it sits under still counts as answered. A rerun numbers its batches from 1 again, so the batches of the same kind that an earlier run left in
OUT are taken away first (for --others all of them, otherwise those of each debate cut): a batch left behind would
be read again beside its old decisions.

    python3 kialo/batches.py OUT [--size 30] [ID ...]                writes OUT/<debate>-<n>.json and prints their paths
    python3 kialo/batches.py OUT --others RAW [--size 20] [ID ...]   writes OUT/others-<n>.json
    python3 kialo/batches.py OUT --replies RAW [--size 30] [ID ...]  writes OUT/<debate>-r<n>.json
"""
import glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from kialo import read as KR

REPO = os.path.realpath(os.path.join(HERE, '..', '..', '..'))
DEBATES = os.path.join(HERE, 'debates')
LEDGER = os.path.join(HERE, 'judged.json')
RESTATED = os.path.join(HERE, 'restated.json')
HELD = os.path.join(HERE, 'held.json')
SIZE, SIZE_OTHERS = 30, 20


def _json(path):
    if not os.path.exists(path): return {}
    with open(path, encoding='utf-8') as fh: return json.load(fh)


def held(path=None):
    """{claim id: {why, held}}: the account's claims a person has still to check before they are brought in."""
    return _json(path or HELD)


def set_aside(debate, hold):
    """The debate without the claims of the account's that `hold` names and without anything under them. What was
    taken out of the account's own chains is listed in `held` by id and the claim it sat under, and nothing else."""
    above = {c['id']: c['parent'] for c in debate['claims']}
    above.update({u['id']: u['answers'] for u in debate.get('under_others', [])})
    off = {i for i in above if i in hold}
    if not off: return debate
    above.update({o['id']: o['parent'] for o in debate.get('others', [])})
    more = off
    while more:
        more = {i for i, p in above.items() if p in off} - off
        off |= more
    out = dict(debate)
    out['held'] = [{'id': c['id'], 'parent': c['parent']} for c in debate['claims'] if c['id'] in off]
    out['held'] += [{'id': u['id'], 'parent': u['answers']} for u in debate.get('under_others', []) if u['id'] in off]
    out['claims'] = [c for c in debate['claims'] if c['id'] not in off]
    out['also'] = [a for a in debate.get('also', []) if a['id'] not in off and a['parent'] not in off]
    out['under_others'] = [u for u in debate.get('under_others', []) if u['id'] not in off]
    out['others'] = [o for o in debate.get('others', []) if o['id'] not in off]
    return out


def debates(folder=None, hold=None):
    """Every debate file in the order of its number, the claims held for a person to check set aside."""
    hold = held() if hold is None else hold
    out = []
    for f in sorted(glob.glob(os.path.join(folder or DEBATES, '*.json')), key=lambda p: int(os.path.basename(p)[:-5])):
        with open(f, encoding='utf-8') as fh: out.append(set_aside(json.load(fh), hold))
    return out


def judged(path=None): return _json(path or LEDGER)


def restated(path=None): return _json(path or RESTATED)


def outside(folder):
    """The folder as a full path, or None when it is inside this repository."""
    full = os.path.realpath(folder)
    return None if (full + os.sep).startswith(REPO + os.sep) else full


def their_words(raw_dir, debate):
    """{claim id: words} for every claim Kialo sent for the debate, markup taken out, or None with no copy kept."""
    path = os.path.join(raw_dir, f'{debate["id"]}.json')
    if not os.path.exists(path): return None
    with open(path, encoding='utf-8') as fh: raw = json.load(fh)
    return {c['id']: KR.clean(c.get('text'))[0] for c in raw.get('graph', {}).get('claims', [])}


class Tree:
    """A debate with the claims of other people the account answered put back in their places.

    Three kinds of claim: 'kept' (the account's, every claim above it the account's), 'other' (somebody else's, held
    here by id and mark only) and 'reply' (the account's, under somebody else's). parent() climbs through all three."""

    def __init__(self, debate):
        self.debate = debate
        self.kept = {c['id']: c for c in debate['claims']}
        self.other = {o['id']: o for o in debate.get('others', [])}
        self.reply = {u['id']: u for u in debate.get('under_others', [])}
        self.kids = {}
        for o in debate.get('others', []): self.kids.setdefault(o['parent'], []).append(o['id'])
        for u in debate.get('under_others', []): self.kids.setdefault(u['answers'], []).append(u['id'])

    def kind(self, ident):
        return 'kept' if ident in self.kept else 'other' if ident in self.other else 'reply' if ident in self.reply else None

    def parent(self, ident):
        if ident in self.kept: return self.kept[ident]['parent']
        if ident in self.other: return self.other[ident]['parent']
        if ident in self.reply: return self.reply[ident]['answers']
        return None

    def above(self, ident):
        """The ids above a claim, the thesis first."""
        path, seen = [], {ident}
        at = self.parent(ident)
        while at is not None and at not in seen and self.kind(at):
            seen.add(at); path.append(at)
            at = self.parent(at)
        return path[::-1]

    def answered_by(self, ident):
        """How many claims are filed under this one once everything is brought in, so that it is never dropped."""
        n = len(self.kids.get(ident, [])) + sum(1 for h in self.debate.get('held', []) if h['parent'] == ident)
        if ident in self.kept:
            n += sum(1 for c in self.debate['claims'] + self.debate.get('also', []) if c.get('parent') == ident)
        return n


def rows_of(debate):
    """Every kept claim of a debate as an editor reads it."""
    t = Tree(debate)
    out = []
    for c in debate['claims']:
        path = [t.kept[i]['text'] for i in t.above(c['id'])]
        out.append({'id': c['id'], 'side': c['side'], 'text': c['text'], 'addresses': c.get('addresses', []),
                    'answers': path[-1] if path else '', 'above': path[:-1], 'answered_by': t.answered_by(c['id'])})
    return out


def cut(debate, ledger, size=SIZE):
    rows = [r for r in rows_of(debate) if (ledger.get(r['id']) or {}).get('words') != r['text']]
    return [dict(head(debate), rows=rows[i:i + size]) for i in range(0, len(rows), size)]


def head(debate, kind=''):
    out = {'debate': str(debate['id']), 'title': debate['title'], 'address': debate['address']}
    if kind: out['kind'] = kind
    return out


def moved(debate, theirs):
    """Claims of somebody else's whose words in the kept copy are not the words the debate's file was read from."""
    return [o['id'] for o in debate.get('others', []) if KR.mark(theirs.get(o['id'], '')) != o['mark']]


def others_rows(debate, theirs, done):
    """Somebody else's claims still to restate, each with the claim it answers and the account's replies under it.
    Every `text`, and an `answers` or `above` that is somebody else's, is that person's own words; `theirs` lists
    those of `answers` and `above`, so that the checker can hold a restatement to new words against each."""
    t = Tree(debate)

    def read(ident): return theirs[ident] if ident in t.other else (t.kept.get(ident) or t.reply[ident])['text']

    out = []
    for o in debate.get('others', []):
        if (done.get(o['id']) or {}).get('of') == o['mark']: continue
        ids = t.above(o['id'])
        path = [read(i) for i in ids]
        out.append({'id': o['id'], 'debate': str(debate['id']), 'title': debate['title'], 'side': o['side'],
                    'text': theirs[o['id']], 'answers': path[-1] if path else '', 'above': path[:-1],
                    'theirs': [theirs[i] for i in ids if i in t.other],
                    'replies': [{'side': t.reply[k]['side'], 'text': t.reply[k]['text']}
                                for k in t.kids.get(o['id'], []) if k in t.reply]})
    return out


def cut_others(rows, size=SIZE_OTHERS):
    """Batches of somebody else's claims from any number of debates, a debate's claims kept together and in order."""
    return [{'kind': 'others', 'rows': rows[i:i + size]} for i in range(0, len(rows), size)]


def said(done, other, ledger=None):
    """The restatement of somebody else's claim, or '' while there is none for the words the claim has now. Once a
    restatement is filed its page keeps its words, so the ledger's copy stands whatever restated.json says since."""
    e = (ledger or {}).get(other['id']) or {}
    if e.get('key') and e.get('of') == other['mark'] and e.get('restated'): return e['restated']
    r = done.get(other['id']) or {}
    return r.get('words', '') if r.get('of') == other['mark'] and not r.get('hold') else ''


def reply_rows(debate, theirs, done, ledger=None):
    """(the account's replies as an editor reads them, the ids of replies still waiting for a restatement).
    `answers` and `above` are what this site will show: the account's own words, and for somebody else's claim the
    restatement. `answers_was` is that person's own words, for the editor to read and for nothing else."""
    t = Tree(debate)

    def shown(ident):
        return said(done, t.other[ident], ledger) if ident in t.other else (t.kept.get(ident) or t.reply[ident])['text']

    out, waiting = [], []
    for u in debate.get('under_others', []):
        path = t.above(u['id'])
        if any(i in t.other and not said(done, t.other[i], ledger) for i in path) or not path:
            waiting.append(u['id'])
            continue
        words = [shown(i) for i in path]
        row = {'id': u['id'], 'side': u['side'], 'text': u['text'], 'addresses': u.get('addresses', []),
               'answers': words[-1], 'above': words[:-1], 'answered_by': t.answered_by(u['id'])}
        if path[-1] in t.other: row['answers_was'] = theirs[path[-1]]
        out.append(row)
    return out, waiting


def cut_replies(debate, theirs, done, ledger, size=SIZE):
    rows, waiting = reply_rows(debate, theirs, done, ledger)
    rows = [r for r in rows if (ledger.get(r['id']) or {}).get('words') != r['text']]
    return [dict(head(debate, 'replies'), rows=rows[i:i + size]) for i in range(0, len(rows), size)], waiting


def main(argv):
    def opt(name):
        return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else None
    raw = opt('--others') or opt('--replies')
    size = opt('--size')
    args = [a for a in argv if not a.startswith('--') and a not in (raw, size)]
    if not args: sys.exit(__doc__)
    out, want = args[0], set(args[1:])
    others, replies = '--others' in argv, '--replies' in argv
    if (others or replies) and not raw: sys.exit(__doc__)
    if raw and not outside(out):
        sys.exit(f'{out} is inside the repository; these batches hold other people\'s words and are written outside it')
    os.makedirs(out, exist_ok=True)
    ledger, done = judged(), restated()
    waiting, to_restate, written, stale = 0, [], [], []
    if others: stale += glob.glob(os.path.join(out, 'others-*.json'))
    for d in debates():
        if want and str(d['id']) not in want: continue
        if not others: stale += glob.glob(os.path.join(out, f'{d["id"]}-{"r" if replies else ""}[0-9]*.json'))
        if not raw: batches, name = cut(d, ledger, int(size or SIZE)), '{id}-{n}.json'
        else:
            if not d.get('others'): continue
            theirs = their_words(raw, d)
            if theirs is None:
                print(f'{d["id"]}: no copy of what Kialo sent is in {raw}; fetch it again with --raw', file=sys.stderr)
                continue
            gone = moved(d, theirs)
            if gone:
                print(f'{d["id"]}: the copy in {raw} is not the one its file was read from ({", ".join(gone[:5])}); '
                      'fetch it again with --raw', file=sys.stderr)
                continue
            if others:
                to_restate += others_rows(d, theirs, done)
                continue
            batches, wait = cut_replies(d, theirs, done, ledger, int(size or SIZE))
            waiting += len(wait); name = '{id}-r{n}.json'
        written += [(name.format(id=d['id'], n=n), b) for n, b in enumerate(batches, 1)]
    if others: written = [(f'others-{n}.json', b) for n, b in enumerate(cut_others(to_restate, int(size or SIZE_OTHERS)), 1)]
    for path in stale: os.remove(path)
    for name, batch in written:
        path = os.path.join(out, name)
        with open(path, 'w', encoding='utf-8') as fh: json.dump(batch, fh, indent=1, ensure_ascii=False)
        print(path)
    if replies and waiting: print(f'{waiting} replies wait for a restatement of the claim they answer', file=sys.stderr)

if __name__ == '__main__': main(sys.argv[1:])
