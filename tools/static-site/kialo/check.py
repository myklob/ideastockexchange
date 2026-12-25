"""What a word list can check of an editor's decisions before any of them is filed.

A decision turns one Kialo claim into single sentences: `core`, the claim itself; `because`, reasons for it that
the same paragraph gave; `siblings`, separate claims that answer the same claim on the same side. Each sentence is
read here on its own, the way its page will show it, and a decision with a fault is not filed.

A restatement (a batch of kind 'others') is checked the same way and for one thing more: it is somebody else's
claim said in new words. So it may not be that person's sentence, hold a run of RUN of its words in a row (fewer
for a short claim, the whole of one of four words or fewer), or keep more than KEPT of the two sentences' words in
the same order; and it may not hold such a run from any other sentence of somebody else's that its writer was
shown (the claims above it that are not the account's, and the other claims of its batch). A reply to somebody
else's claim is held to the same against that claim's own words, except where the reply's own text has them. A
name is nobody's wording, so a run made only of a name ("the Universal Declaration of Human Rights") is free.

A word list sees copying, not meaning: these rules stop a sentence that is still its author's with a few words
changed, and whether a restatement says what the claim said, no more and no less, is the second reader's to judge.

    python3 kialo/check.py BATCH.json DECISIONS.json      prints every fault, or 'clean', and exits 1 on a fault

DECISIONS.json is {"rows": [...]} or the list itself. A row left out of it is a fault: every claim in the batch
gets a decision.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import standalone as STANDALONE

LISTS = ('because', 'siblings')
MOST = 45                       # words in one sentence; a claim is a sentence, not a paragraph
RUN = 6                         # words in a row that a restatement may not share with the claim it restates
KEPT = 0.65                     # the share of two sentences' words that may match in the same order
LONG = 7                        # words from which KEPT is asked; a shorter claim is nearly all names and terms
JOINS = frozenset('of the and for in on to de la del van von s'.split())      # small words inside a name
_WORD = re.compile(r'[^\W_]+')
NUMBER = re.compile(r'\d+(?:[.,]\d+)*')
LABEL = re.compile(r'^[A-Za-z][\w \'’/&-]{0,40}:\s')
ENDS = ('.', '?', '!', '"', '”', "'", ')')
SPLIT = re.compile(r'(?<=[.!?])\s+(?=[A-Z])')
ABBREV = re.compile(r'\b(?:U\.S|U\.K|U\.N|E\.U|e\.g|i\.e|vs|etc|Mr|Mrs|Ms|Dr|St|No|Jr|Sr|Inc|Co)\.$')


def norm(s): return re.sub(r'[^a-z0-9]+', ' ', str(s or '').lower()).strip()


def sentences(s):
    """How many sentences a line holds, not counting a stop after an abbreviation."""
    parts, n = SPLIT.split(str(s or '').strip()), 0
    for i, p in enumerate(parts):
        if i < len(parts) - 1 and ABBREV.search(p): continue
        n += 1
    return n


def faults_of(sentence, allowed_numbers, what):
    out = []
    s = str(sentence or '').strip()
    if not s: return [f'{what} is empty']
    found = STANDALONE.pointers(s)
    if found: out.append(f'{what} points outside itself ({", ".join(found)}): {s}')
    if '—' in s or '–' in s or ' - ' in s: out.append(f'{what} has a dash used as punctuation: {s}')
    if not s.endswith(ENDS): out.append(f'{what} does not end as a sentence: {s}')
    if s.rstrip('"”\')').endswith('?'): out.append(f'{what} is a question, not a claim: {s}')
    if LABEL.match(s): out.append(f'{what} opens with a heading and a colon: {s}')
    if len(s.split()) > MOST: out.append(f'{what} runs to {len(s.split())} words (at most {MOST}): {s}')
    if sentences(s) > 1: out.append(f'{what} is more than one sentence: {s}')
    if re.search(r'https?://|\]\(', s): out.append(f'{what} holds a web address or link markup: {s}')
    extra = [n for n in NUMBER.findall(s) if n.rstrip('.,') not in allowed_numbers]
    if extra: out.append(f'{what} has a number the original does not ({", ".join(extra)}): {s}')
    return out


def tokens(s):
    """A sentence as its words, lower case, in any script."""
    return [w.lower() for w in _WORD.findall(str(s or ''))]


def _grams(words, n): return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)} if n else set()


def named(text):
    """For each word of a sentence, whether it is part of a name: a capitalised word that does not merely open a
    sentence, and up to two small words between two of those ("Freedom in the World"). A sentence with more
    than three words in four capitalised has no names here, or a headline would be free to copy."""
    found = list(_WORD.finditer(str(text or '')))
    words = [m.group() for m in found]
    cap = [w[0].isupper() for w in words]
    if not words or sum(cap) * 4 > len(words) * 3: return [False] * len(words)
    opens = [i == 0 or bool(re.search(r'[.!?:;]', text[found[i - 1].end():m.start()])) for i, m in enumerate(found)]
    name = [cap[i] and (not opens[i] or (i + 1 < len(words) and cap[i + 1] and not opens[i + 1])) for i in range(len(words))]
    out = list(name)
    for i, w in enumerate(words):
        if name[i] or w.lower() not in JOINS: continue
        before = next((j for j in range(i - 1, max(i - 3, -1), -1) if name[j] or words[j].lower() not in JOINS), None)
        after = next((j for j in range(i + 1, min(i + 3, len(words))) if name[j] or words[j].lower() not in JOINS), None)
        out[i] = before is not None and after is not None and name[before] and name[after]
    return out


def _guarded(theirs, n):
    """The runs of n words of a sentence somebody else wrote that are that person's wording: all but those made
    only of a name."""
    words, name = tokens(theirs), named(theirs)
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1) if not all(name[i:i + n])} if n else set()


def shared_run(a, b):
    """The longest run of words, in a row, that two sentences share."""
    a, b = tokens(a), tokens(b)
    best, row = 0, [0] * (len(b) + 1)
    for x in a:
        new = [0] * (len(b) + 1)
        for j, y in enumerate(b, 1):
            if x == y:
                new[j] = row[j - 1] + 1
                if new[j] > best: best = new[j]
        row = new
    return best


def in_order(a, b):
    """How many words two sentences share in the same order, with other words between them or not."""
    a, b = tokens(a), tokens(b)
    row = [0] * (len(b) + 1)
    for x in a:
        new = [0]
        for j, y in enumerate(b, 1): new.append(row[j - 1] + 1 if x == y else max(row[j], new[j - 1]))
        row = new
    return row[-1]


def run_limit(theirs):
    """How many of a claim's words in a row are too many: RUN, one fewer than the claim for a short one, and the
    whole of a claim of four words or fewer."""
    n = len(tokens(theirs))
    return n if n < 5 else min(RUN, n - 1)


def lifted(theirs, new, own=()):
    """How many words in a row `new` takes from `theirs`, a sentence somebody else wrote, where that is too many,
    or 0. Words that a text in `own` holds in the same run are the writer's to use."""
    limit = run_limit(theirs)
    free = set().union(*[_grams(tokens(o), limit) for o in own]) if own else set()
    taken = (_grams(tokens(new), limit) & _guarded(theirs, limit)) - free
    if not taken: return 0
    return limit if own else max(limit, shared_run(theirs, new))


def kept(theirs, new):
    """The share of the two sentences' words that match in the same order: 1 for a copy, near 0 for new words."""
    a, b = tokens(theirs), tokens(new)
    return 2 * in_order(theirs, new) / (len(a) + len(b)) if a and b else 0.0


def borrowed(original, restated):
    """Why the restatement is still the original author's wording, or ''."""
    o, w = tokens(original), tokens(restated)
    if not o: return 'restates a claim with no words to check it against, which is held for a person to read'
    if o == w: return 'is the original word for word'
    n = lifted(original, restated)
    if n: return f'repeats {n} of the original\'s words in a row (fewer than {run_limit(original)} allowed)'
    if len(o) >= LONG and kept(original, restated) > KEPT:
        return (f'keeps {in_order(original, restated)} of the original\'s {len(o)} words in the same order, '
                'which is the original with a few words changed')
    return ''


def check_restated(batch, decisions):
    rows = {r['id']: r for r in batch['rows']}
    got = decisions.get('rows', decisions) if isinstance(decisions, dict) else decisions
    by, out = {}, []
    for d in got:
        if d.get('id') in by: out.append(f'{d.get("id")}: decided twice')
        by[d.get('id')] = d
    for ident in rows:
        if ident not in by: out.append(f'{ident}: no decision')
    for ident, d in by.items():
        if ident not in rows:
            out.append(f'{ident}: not a claim in this batch')
            continue
        r = rows[ident]
        if d.get('verdict') not in ('restate', 'hold'):
            out.append(f'{ident}: verdict must be restate or hold')
            continue
        if d['verdict'] == 'hold':
            if not str(d.get('note') or '').strip(): out.append(f'{ident}: a hold says why, in note')
            continue
        source = ' '.join([r['text'], r.get('answers', ''), r.get('title', '')] + list(r.get('above', [])))
        allowed = {n.rstrip('.,') for n in NUMBER.findall(source)}
        out += [f'{ident}: {f}' for f in faults_of(d.get('words'), allowed, 'restatement')]
        why = borrowed(r['text'], d.get('words'))
        if why:
            out.append(f'{ident}: restatement {why}: {d.get("words")}')
            continue
        # the writer was shown other sentences of other people's: the claims above this one, and the batch's other claims
        shown = list(r.get('theirs', [])) + [x['text'] for i, x in rows.items() if i != ident]
        n = max([lifted(t, d.get('words')) for t in shown] or [0])
        if n: out.append(f'{ident}: restatement repeats {n} words in a row of another claim somebody else wrote: {d.get("words")}')
    return out


def check(batch, decisions):
    if batch.get('kind') == 'others': return check_restated(batch, decisions)
    rows = {r['id']: r for r in batch['rows']}
    got = decisions.get('rows', decisions) if isinstance(decisions, dict) else decisions
    by, out = {}, []
    for d in got:
        if d.get('id') in by: out.append(f'{d.get("id")}: decided twice')
        by[d.get('id')] = d
    for ident in rows:
        if ident not in by: out.append(f'{ident}: no decision')
    for ident, d in by.items():
        if ident not in rows:
            out.append(f'{ident}: not a claim in this batch')
            continue
        r = rows[ident]
        if d.get('verdict') not in ('keep', 'rewrite', 'drop'):
            out.append(f'{ident}: verdict must be keep, rewrite or drop')
            continue
        if d['verdict'] == 'drop':
            if not str(d.get('dropped') or '').strip(): out.append(f'{ident}: a drop says why, in dropped')
            if r['side'] == 'thesis': out.append(f'{ident}: a thesis is never dropped')
            if r.get('answered_by'): out.append(f'{ident}: {r["answered_by"]} claims answer it, so it is rewritten, never dropped')
            continue
        source = ' '.join([r['text'], r.get('answers', ''), r.get('answers_was', ''), batch.get('title', '')] + list(r.get('above', [])))
        allowed = {n.rstrip('.,') for n in NUMBER.findall(source)}
        core = d.get('core') if d['verdict'] == 'rewrite' else r['text']
        if d['verdict'] == 'keep' and str(d.get('core') or '').strip() and norm(d['core']) != norm(r['text']):
            out.append(f'{ident}: a keep files the text as it stands, so its core is empty; a new core is a rewrite')
        out += [f'{ident}: {f}' for f in faults_of(core, allowed, 'core')]
        seen = {norm(core)}
        for name in LISTS:
            for s in d.get(name) or []:
                out += [f'{ident}: {f}' for f in faults_of(s, allowed, name[:-1] if name == 'siblings' else name)]
                if norm(s) in seen: out.append(f'{ident}: says the same thing twice: {s}')
                seen.add(norm(s))
        if r['side'] == 'thesis' and d.get('siblings'): out.append(f'{ident}: a thesis has no siblings; file the rest under because')
        if r.get('answers_was'):
            # the claim a reply answers is somebody else's; a sentence may hold its words only where the reply's own text does
            was, own = r['answers_was'], [r['text']]
            for s in [core] + [x for name in LISTS for x in d.get(name) or []]:
                n = lifted(was, s, own)
                if n:
                    out.append(f'{ident}: takes {n} or more words in a row from the claim it answers, which somebody else wrote: {s}')
                elif len(tokens(was)) >= LONG and kept(was, s) > KEPT and kept(was, r['text']) <= KEPT:
                    out.append(f'{ident}: is the claim it answers, which somebody else wrote, with a few words changed: {s}')
        a = str(d.get('address') or '').strip()
        if a and a not in r.get('addresses', []): out.append(f'{ident}: address is not one the original linked: {a}')
    return out


if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    with open(sys.argv[1], encoding='utf-8') as fh: batch = json.load(fh)
    with open(sys.argv[2], encoding='utf-8') as fh: decisions = json.load(fh)
    found = check(batch, decisions)
    print('\n'.join(found) if found else 'clean')
    sys.exit(1 if found else 0)
