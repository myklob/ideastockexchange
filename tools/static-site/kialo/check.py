"""What a word list can check of an editor's decisions before any of them is filed.

A decision turns one Kialo claim into single sentences: `core`, the claim itself; `because`, reasons for it that
the same paragraph gave; `siblings`, separate claims that answer the same claim on the same side. Each sentence is
read here on its own, the way its page will show it, and a decision with a fault is not filed.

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


def check(batch, decisions):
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
        source = ' '.join([r['text'], r.get('answers', ''), batch.get('title', '')] + list(r.get('above', [])))
        allowed = {n.rstrip('.,') for n in NUMBER.findall(source)}
        core = d.get('core') if d['verdict'] == 'rewrite' else (d.get('core') or r['text'])
        out += [f'{ident}: {f}' for f in faults_of(core, allowed, 'core')]
        seen = {norm(core)}
        for name in LISTS:
            for s in d.get(name) or []:
                out += [f'{ident}: {f}' for f in faults_of(s, allowed, name[:-1] if name == 'siblings' else name)]
                if norm(s) in seen: out.append(f'{ident}: says the same thing twice: {s}')
                seen.add(norm(s))
        if r['side'] == 'thesis' and d.get('siblings'): out.append(f'{ident}: a thesis has no siblings; file the rest under because')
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
