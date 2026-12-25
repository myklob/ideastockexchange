"""A Kialo debate, read into the one shape the rest of this folder works from.

Kialo holds a debate as a tree: one or more theses, and under each claim the claims for it (Pro) and against it
(Con), to any depth. That is this site's shape too (a belief, and under each claim the reasons to agree and to
disagree), so a Kialo debate can be brought here claim for claim. Two things differ. A Kialo claim may run to a
paragraph, where a claim here is one sentence that stands on its own (Rule 3, standalone.py); and a Kialo Con says
only that it is against the claim above it, where this site asks whether it is against the claim's truth or against
its bearing on the page. So a debate is read here word for word, and the words are made into single claims by an
editor and a second reader afterwards (kialo.js), with the original kept beside every claim it became.

Two sources are read:

    from_graph(discussion, graph, participants, account)
        what Kialo's own page loads for a public debate: the debate's details, its claims and where each sits, and
        who took part. `account` is a Kialo account id; only that account's claims are kept, and only those whose
        every claim above them, up to the thesis, is that account's too, because a reply cannot be shown without the
        claim it answers and that claim is somebody else's writing. A claim Kialo shows in two places is kept
        wherever one of them has only the account's claims above it. The rest of the account's claims are listed
        under 'under_others' with their words and the id of the claim they answer, and every claim of somebody
        else's that stands between one of those and a kept claim is listed under 'others' by where it sits: its
        id, the claim it answers, its side, its address and a mark of its words (mark()). Nothing anybody else
        wrote is kept, so a reply is brought in under a restatement of the claim it answers, written afterwards
        (restate.js) and kept in restated.json. That holds for a debate's title too: a debate somebody else
        started is kept with no title, and every address in it is made from ids alone. A claim of the account's
        under a thesis somebody else wrote is not brought in, and is counted under left_out.

    from_export(text)
        the text file Kialo's Export button writes ("1. thesis", "1.1. Pro: ...", "1.1.1. Con: ..."). Whoever exports
        a debate is taken to have the right to post it; every claim in the file is kept.

Both give a debate as a dict:

    id, title ('' for a debate somebody else started), address, created (YYYY-MM-DD or ''), tags,
    source ('graph' or 'export')
    claims      [{id, text, addresses, parent, side, created, address}] in the order Kialo shows them, each parent
                before its children. side is 'thesis', 'pro' or 'con'; parent is None for a thesis. text has Kialo's
                markup taken out; addresses are the web addresses the claim linked, in order.
    also        [{id, parent, side}] for a claim Kialo shows in a second place (its 'link' feature): the claim is
                in `claims` once, and this says where else it is listed
    under_others, left_out   (from_graph only) the account's claims that answer somebody else's, and counts of
                what was not kept and why
    others      (from_graph only) [{id, parent, side, address, mark}] for each claim of somebody else's that one
                of under_others hangs from, each parent before its children; parent is a kept claim, one of
                under_others or another of these

    python3 kialo/read.py export FILE.txt            prints the debate as a Reason Outline, word for word
    python3 kialo/read.py graph RAW.json ACCOUNT     prints the debate as JSON
"""
import datetime, hashlib, json, re, sys

SITE = 'https://www.kialo.com/'
PRO, CON, THESIS = 'pro', 'con', 'thesis'
_SIDE = {1: PRO, -1: CON, 0: THESIS}

_LINK = re.compile(r'\[((?:[^\]\\]|\\.)*)\]\((https?://[^)\s]+)\)')
_BARE = re.compile(r'(?<![(\[])\bhttps?://[^\s)\]]+')
_ESCAPE = re.compile(r'\\([()\[\]*_.#>+!~`|{}<-])')
_EMPH = re.compile(r'(\*\*|__)(.+?)\1|(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])')


def clean(text):
    """A Kialo claim's words with its markup taken out, and the web addresses it linked, in order. A link keeps its
    words and gives up its address; a bare address is taken out of the words; a backslash Kialo put before a
    bracket or an asterisk is dropped; a line break becomes a space."""
    text = str(text or '')
    found = []

    def link(m):
        found.append(m.group(2).rstrip('.,;'))
        return m.group(1)

    text = _LINK.sub(link, text)

    def bare(m):
        found.append(m.group(0).rstrip('.,;'))
        return ''

    text = _BARE.sub(bare, text)
    text = _EMPH.sub(lambda m: m.group(2) or m.group(3), text)
    text = _ESCAPE.sub(r'\1', text)
    text = re.sub(r'\s+', ' ', text).strip()
    text = re.sub(r'\s+([.,;:!?])', r'\1', text)
    seen = []
    for a in found:
        if a not in seen: seen.append(a)
    return text, seen


def slug(text, words=8):
    w = re.findall(r'[a-z0-9]+', str(text or '').lower())[:words]
    return '-'.join(w) or 'claim'


def address(ident, text=''):
    """The address of a debate or of one claim in it. Kialo sends any address that ends in the id to the page."""
    return f'{SITE}{slug(text)}-{ident}'


def mark(words):
    """What stands in for a claim's words where the words themselves may not be kept: the same for the same words,
    different once they change, and nothing a reader can turn back into them."""
    return hashlib.sha256(re.sub(r'\s+', ' ', str(words or '')).strip().encode('utf-8')).hexdigest()[:16]


def _day(ms):
    if not ms: return ''
    return datetime.datetime.fromtimestamp(int(ms) / 1000, datetime.timezone.utc).strftime('%Y-%m-%d')


def from_graph(discussion, graph, participants=None, account=None):
    info = discussion.get('discussion', discussion)
    did = info['id']
    people = list((participants or {}).get('participants', [])) + list(discussion.get('discussionIdentityInfos', []))
    mine = {p['id'] for p in people if account and p.get('accountId') == account}
    claims = {c['id']: c for c in graph.get('claims', [])}
    live, counts = [], {'archived': 0, 'suggestions': 0, 'others': 0, 'under_other_thesis': 0}
    for l in graph.get('locations', []):
        if l.get('isSuggestion'): counts['suggestions'] += 1
        elif l.get('isNonSuggestionArchived') or l.get('isArchived'): counts['archived'] += 1
        else: live.append(l)
    kids = {}
    for l in live: kids.setdefault(l.get('parentId'), []).append(l)

    def by(cid): return account is None or claims.get(cid, {}).get('authorIdentityId') in mine

    # the title of a debate somebody else started is that person's writing, so nothing is made from it
    own_title = account is None or info.get('authorIdentityId') in mine
    title = clean(info.get('title'))[0] if own_title else ''

    def shown(parent):
        # Kialo lists the claims for a claim before the claims against it, each in the order it was added
        for l in sorted(kids.get(parent, []), key=lambda l: (-(l.get('relation') or 0), l.get('created') or 0)):
            cid = l['targetId']; c = claims.get(cid) or {}
            side = _SIDE.get(l.get('relation'))
            yield cid, c, (side if c.get('text') else None)     # no side: the empty root above the theses

    out, also, under, placed, walked, met = [], [], [], set(), set(), set()
    theirs = {}             # somebody else's claim, by id, where it was first met

    def keep(parent, kept_parent):
        """The account's claims with only its own claims above them. This goes first, so that a claim shown in two
        places is kept where it can be, whichever place Kialo lists first."""
        for cid, c, side in shown(parent):
            if side is None:
                keep(cid, None)
                continue
            if not by(cid): continue
            if cid in placed:
                also.append({'id': cid, 'parent': kept_parent, 'side': side})
                continue
            placed.add(cid)
            words, links = clean(c['text'])
            out.append({'id': cid, 'text': words, 'addresses': links, 'parent': kept_parent, 'side': side,
                        'created': _day(c.get('created')), 'address': address(cid, words)})
            keep(cid, cid)

    def rest(parent, chain_ok, lost):
        """Everything else: other people's claims by where they sit, and the account's claims beneath them."""
        for cid, c, side in shown(parent):
            if side is None:
                rest(cid, True, False)
                continue
            if not by(cid):
                met.add(cid)
                if side == THESIS or lost:      # a thesis somebody else wrote is not brought in, nor what is under it
                    rest(cid, False, True)
                    continue
                # the address is made from a title the account wrote or from the id alone, never from words somebody else wrote
                theirs.setdefault(cid, {'id': cid, 'parent': parent, 'side': side,
                                        'address': address(cid, title), 'mark': mark(clean(c['text'])[0])})
                rest(cid, False, False)
                continue
            if chain_ok:
                if cid not in walked:           # a kept claim shown in a second place is walked once
                    walked.add(cid)
                    rest(cid, True, False)
                continue
            if cid in placed: continue          # kept above, or already listed where it was first met
            placed.add(cid)
            if lost:
                counts['under_other_thesis'] += 1
            else:
                words, links = clean(c['text'])
                under.append({'id': cid, 'text': words, 'addresses': links, 'answers': parent, 'side': side,
                              'created': _day(c.get('created')), 'address': address(cid, words)})
            rest(cid, False, lost)

    keep(None, None)
    rest(None, True, False)
    counts['others'], counts['under_others'] = len(met), len(under)
    needed = set()
    for u in under:
        at = u['answers']
        while at in theirs and at not in needed:
            needed.add(at)
            at = theirs[at]['parent']
    return {'id': did, 'title': title, 'address': address(did, title if own_title else 'debate'),
            'created': _day(info.get('created')), 'tags': list(info.get('tags') or []), 'source': 'graph',
            'claims': out, 'also': also, 'under_others': under, 'others': [o for i, o in theirs.items() if i in needed],
            'left_out': counts}


# Kialo's text export: a numbered line for every claim, "1." the thesis (or, with several theses, the debate's
# name, and "1.1." onward the theses), "Pro:" or "Con:" after the number of every other claim. A claim shown in a
# second place is written "-> See 1.2.3."; a claim's text may run over several lines until the next numbered line.
_NUMBERED = re.compile(r'^\s*((?:\d+\.)+)\s*(?:(Pro|Con)\s*:\s*)?(.*)$', re.I)
_SEE = re.compile(r'^->\s*See\s+((?:\d+\.)+)\s*$', re.I)
_TITLE = re.compile(r'^\s*Discussion\s+(?:Title|Name)\s*:\s*(.*)$', re.I)


def from_export(text):
    title, rows, cur = '', [], None
    for raw in str(text or '').replace('\r\n', '\n').replace('\r', '\n').split('\n'):
        t = _TITLE.match(raw)
        if t and not rows:
            title = t.group(1).strip()
            continue
        m = _NUMBERED.match(raw)
        if m and (m.group(2) or not rows or re.match(r'^\s*(?:\d+\.)+\s', raw)):
            cur = {'num': m.group(1), 'label': (m.group(2) or '').lower(), 'text': m.group(3).strip()}
            rows.append(cur)
        elif cur is not None and raw.strip():
            cur['text'] += ' ' + raw.strip()
    by_num = {r['num']: r for r in rows}
    # with several theses the first line names the debate and the theses are the unlabelled lines one level down
    tops = [r for r in rows if not r['label']]
    theses = [r for r in tops if r['num'].count('.') == 2] or [r for r in tops if r['num'].count('.') == 1]
    thesis_nums = {r['num'] for r in theses}
    if not title and rows and rows[0]['num'] not in thesis_nums: title = clean(rows[0]['text'])[0]
    out, also, seen = [], [], {}

    def parent_num(num): return '.'.join(num.rstrip('.').split('.')[:-1]) + '.'

    for r in rows:
        num = r['num']
        if num in thesis_nums: side, parent = THESIS, None
        elif r['label'] in ('pro', 'con'): side, parent = r['label'], parent_num(num)
        else: continue
        if parent is not None and parent not in seen: continue        # an answer to a line this file does not hold
        see = _SEE.match(r['text'])
        if see:
            target = seen.get(see.group(1))
            if target: also.append({'id': target, 'parent': seen[parent], 'side': side})
            continue
        words, links = clean(r['text'])
        if not words: continue
        seen[num] = num
        out.append({'id': num, 'text': words, 'addresses': links, 'parent': seen.get(parent) if parent else None,
                    'side': side, 'created': '', 'address': ''})
    if not title and out: title = out[0]['text']
    return {'id': '', 'title': title, 'address': '', 'created': '', 'tags': [], 'source': 'export',
            'claims': out, 'also': also}


def _escape(words):
    """Words as a strict Reason Outline takes them: a word and a colon at the start would read as a label, and a
    bracket at the start as a key, so each is written with a backslash before it."""
    words = re.sub(r'\s*[—–]\s*', ', ', words)
    if re.match(r'^[A-Za-z][\w \'’/&-]{0,40}:', words) or words[:1] in '[+-<_@/=':
        return '\\' + words
    return words


def outline(debate, topic=''):
    """The debate as a Reason Outline, word for word: each thesis a Belief, each Pro a + and each Con a - under the
    claim it answers. A claim Kialo shows in two places is written once and named in the other. The words are the
    author's, so a line may still be a paragraph; the outline form says what it makes of each line."""
    kids, names = {}, {}
    for c in debate['claims']: kids.setdefault(c['parent'], []).append(('new', c))
    for a in debate.get('also', []): kids.setdefault(a['parent'], []).append(('named', a))
    for n, c in enumerate(debate['claims'], 1): names[c['id']] = f'k{n}'
    lines = ['===', 'mode: loose', '===']

    def walk(parent, depth):
        for how, c in kids.get(parent, []):
            sign = '+ ' if c['side'] == PRO else '- '
            pad = '  ' * depth
            if how == 'named':
                lines.append(f'{pad}{sign}[{names[c["id"]]}]')
                continue
            if c['side'] == THESIS:
                lines.append(f'Belief: [{names[c["id"]]}]: {_escape(c["text"])}')
                if topic: lines.append(f'  Topic: {topic}')
                walk(c['id'], 1)
            else:
                lines.append(f'{pad}{sign}[{names[c["id"]]}]: {_escape(c["text"])}')
                if c.get('addresses'): lines.append(f'{pad}  Address: {c["addresses"][0]}')
                walk(c['id'], depth + 1)

    walk(None, 0)
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    if len(sys.argv) >= 3 and sys.argv[1] == 'export':
        with open(sys.argv[2], encoding='utf-8') as fh: sys.stdout.write(outline(from_export(fh.read())))
    elif len(sys.argv) >= 3 and sys.argv[1] == 'graph':
        with open(sys.argv[2], encoding='utf-8') as fh: raw = json.load(fh)
        json.dump(from_graph(raw['discussion'], raw['graph'], raw.get('participants'), sys.argv[3] if len(sys.argv) > 3 else None),
                  sys.stdout, indent=1, ensure_ascii=False)
    else:
        sys.exit(__doc__)
