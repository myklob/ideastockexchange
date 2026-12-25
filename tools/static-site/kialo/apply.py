"""File the second reader's decisions on a person's Kialo claims in the tables, one debate at a time.

A debate is filed whole, as one strict Reason Outline through the same filer a contributor's outline goes through
(outline_file.file), so every sentence meets the duplicate check, the loop check and the house rules that a typed
post meets, and a debate with a line that stops files nothing:

  thesis    a Belief under the topic topics.json names for the debate
  core      the claim itself: a reason for (Pro) or against (Con) the claim it answered on Kialo
  because   reasons to agree, on the core's own page
  siblings  reasons beside the core, on the same side of the same claim
  address   the source the author linked, kept on the row
  drop      a claim that argued nothing: recorded in judged.json with why, filed nowhere

A sentence that says what a page already on the site says names that page and adds no second one (the filer's match).
A match is not recorded as a vote: the author wrote these on another site and cast no vote here.

Every page a debate makes, and every page a sentence of it matched, is linked to the Kialo claim it came from in
content/elsewhere.csv ('from' for a page made here, 'same' for a page that was already on the site). A claim Kialo
shows in a second place is filed there too, once both ends have pages; one that would make a circular argument is
left out and listed.

A debate is held, and nothing of it filed, when a batch of it has no decisions yet, when check.py finds a fault in a
decision, when a claim's words have changed since its batch was cut, or when the filer stops on a line. Held debates
are listed with why. judged.json records every claim filed with the words it was judged in and the page it became, so
filing the same decisions twice adds nothing.

A claim that is not filed yet in a debate filed earlier (one a person held back and has since let through, or one
written on Kialo afterwards) is filed alone, under the page the claim it answers has, and waits when that claim was
dropped and has no page. The claims filed earlier are not read again, so they need no batch and no decision.

THE REPLIES. The person's claims that answer somebody else's claim are filed second, once the debate's own chains
have pages, each under a restatement of the claim it answers:

  restatement   somebody else's claim in new words (restated.json): a reason for or against the claim it answered,
                linked 'same' to that person's claim on Kialo, never 'from', because the words were written here
  reply         the person's own claim, edited like any other of his, as a reason for or against the restatement

A reply is filed as soon as everything above it has a page, and waits otherwise: for a restatement still to be
written or held for a person to read, for its own batch's decisions, or because the claim above it was dropped or
has been restated again since the reply was edited. What waits is listed with why and is filed by a later run. The
replies of a debate are one outline too: a line that stops files none of them, and the debate's own chains stay.
A restatement is filed only together with a reply beneath it, so somebody else's claim never stands on a page with
nothing of the person's under it. Once filed, its page keeps its words: a restatement written again afterwards is
not taken, because a second page would be made and nothing is deleted.

usage: python3 kialo/apply.py DECISIONS BATCHES [--content DIR] [--date YYYY-MM-DD] [--login NAME] [--report FILE] [--dry] [ID ...]
       python3 kialo/apply.py --restated DECISIONS BATCHES [--date YYYY-MM-DD] [--report FILE] [--dry]
  DECISIONS holds <debate>-<n>.json and <debate>-r<n>.json as the second reader wrote them; BATCHES the batch files
  they were made from. --restated takes the second reader's others-<n>.json into restated.json: only the new words
  and a mark of the words they restate. A claim already restated for the words it has now keeps that restatement,
  and one held for a person takes a restatement when one is written.

  What a reader noted about somebody else's claim, or about a reply to one, may quote that claim, and so may a
  fault the checker prints. All of it is printed and written to the report, and none of it is kept: the report, and
  any DECISIONS or BATCHES folder that holds restatements or replies, must be outside this repository.
"""
import datetime, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
sys.path.insert(0, SITE)
sys.path.insert(0, HERE)
import intake as K
import outline_read as R
import outline_file as F
import ise_tables as IT
import elsewhere as E
import batches as B
import check as C
import read as KR

TOPICS = os.path.join(HERE, 'topics.json')
LISTS = ('because', 'siblings')


def name_of(ident, part=''): return 'kialo-' + re.sub(r'[^0-9a-z]+', '-', str(ident).lower()).strip('-') + (f'-{part}' if part else '')


def sentence(s):
    s = re.sub(r'\s+', ' ', str(s or '').strip())
    return s + '.' if s and s[-1] not in '.?!"”\')' else s


def _number(path, lead=''):
    """The number at the end of a batch file's name (<debate>-<n>.json, or <debate>-r<n>.json with lead 'r'), or None."""
    m = re.search(r'-%s(\d+)\.json$' % lead, os.path.basename(path))
    return int(m.group(1)) if m else None


def decisions_of(debate, batch_dir, decision_dir, filed=()):
    """({claim id: decision}, [why the debate is held]) from every batch cut from the debate. A claim in `filed`
    has its page already and needs no decision."""
    files = sorted((f for f in glob.glob(os.path.join(batch_dir, f'{debate["id"]}-*.json')) if _number(f) is not None), key=_number)
    if not files: return {}, ['no batch was cut from it']
    words = {c['id']: c['text'] for c in debate['claims'] if c['id'] not in filed}
    got, held = {}, []
    for f in files:
        with open(f, encoding='utf-8') as fh: batch = json.load(fh)
        d = os.path.join(decision_dir, os.path.basename(f))
        if not os.path.exists(d):
            held.append(f'{os.path.basename(f)}: no decisions yet')
            continue
        with open(d, encoding='utf-8') as fh: dec = json.load(fh)
        held += [f'{os.path.basename(f)}: {x}' for x in C.check(batch, dec)]
        for r in batch['rows']:
            if r['id'] not in filed and words.get(r['id']) != r['text']: held.append(f'{r["id"]}: its words changed after the batch was cut')
        for x in dec.get('rows', dec) if isinstance(dec, dict) else dec: got[x.get('id')] = x
    for ident in words:
        if ident not in got and not any(ident in h for h in held): held.append(f'{ident}: in no batch')
    return got, held


def outline_of(debate, got, topic, filed=None):
    """(the debate as a strict outline, {local name: (claim id, part)}, the ids written or dropped, [what waits])
    from the decisions. `filed` is {claim id: page} for the claims of the debate filed by an earlier run, '' for one
    that was dropped: none of them is written again, and a claim not filed yet goes under the page of the claim it
    answers."""
    filed = filed or {}
    kids, names, seen, waits = {}, {}, set(), []
    for c in debate['claims']: kids.setdefault(c['parent'], []).append(c)
    lines = ['===', 'mode: strict', '===']

    def put(pad, sign, name, words, ident, part):
        names[name] = (ident, part)
        lines.append(f'{pad}{sign}[{name}]: {KR._escape(sentence(words))}')

    def walk(parent, depth):
        pad = '  ' * depth
        for c in kids.get(parent, []):
            if c['id'] in filed: continue
            d = got[c['id']]
            seen.add(c['id'])
            if d['verdict'] == 'drop': continue
            core = c['text'] if d['verdict'] == 'keep' else d['core']
            if c['side'] == 'thesis':
                names[name_of(c['id'])] = (c['id'], '')
                lines.append(f'Belief: [{name_of(c["id"])}]: {KR._escape(sentence(core))}')
                if topic: lines.append(f'  Topic: {topic}')
                inner, sign = 1, ''
            else:
                sign = '+ ' if c['side'] == 'pro' else '- '
                put(pad, sign, name_of(c['id']), core, c['id'], '')
                inner = depth + 1
            deep = '  ' * inner
            if d.get('address') and c['side'] != 'thesis': lines.append(f'{deep}Address: {d["address"]}')
            if d['verdict'] == 'rewrite':
                for i, s in enumerate(d.get('because') or [], 1): put(deep, '+ ', name_of(c['id'], f'b{i}'), s, c['id'], f'b{i}')
            walk(c['id'], inner)
            if d['verdict'] == 'rewrite' and c['side'] != 'thesis':
                for i, s in enumerate(d.get('siblings') or [], 1): put(pad, sign, name_of(c['id'], f's{i}'), s, c['id'], f's{i}')

    walk(None, 0)
    for c in debate['claims']:
        todo = [k['id'] for k in kids.get(c['id'], []) if k['id'] not in filed]
        if c['id'] not in filed or not todo: continue
        if not filed[c['id']]:
            waits += [f'{i}: the claim it answers was dropped and has no page' for i in todo]
            continue
        lines.append(f'Page: [{filed[c["id"]]}]')
        walk(c['id'], 1)
    return '\n'.join(lines) + '\n', names, seen, waits


def file_outline(text, names, tables, login, date):
    """File an outline. Returns (the filer's answer, [the listings left out and why]).

    A person who made a point twice in a debate may have split it two ways: A because B in one place, B because A in the
    other. Both pages stand, and the reason that would close the circle is left out where it is listed the second time.
    Only a reason split off another claim is left out so; a claim of its own that closes a circle still stops the filing."""
    lines, left = text.split('\n'), []
    while True:
        filed = F.file(R.read('\n'.join(lines)), tables, matcher=K.Matcher(tables.content), login=login, date=date)
        # every line of a circle is stopped, so the split-off reasons among them go one at a time, the last first
        for n in sorted({m.line for m in filed.stops if m.code == 'E-LOOP'}, reverse=True):
            m = re.match(r'\s*[+-] \[([^\]]+)\]: (.*)', lines[n - 1])
            if not m or not names[m.group(1)][1]: continue
            ident, part = names.pop(m.group(1))
            left.append(f'{ident} {part} left out where it would argue in a circle: {m.group(2)}')
            del lines[n - 1]
            break
        else: return filed, left


def file_debate(debate, got, topic, tables, login, date, earlier=None):
    """File one debate, or what is not filed yet of one filed earlier (`earlier`, as outline_of takes it). Returns
    (filed or None, names, the ids written or dropped, what waits, the filer's answer): None when the filer stopped
    and nothing was added, or when there was nothing to write."""
    text, names, seen, waits = outline_of(debate, got, topic, earlier)
    if not seen: return None, names, seen, waits, None
    filed, left = file_outline(text, names, tables, login, date)
    return (filed if filed.filed else None), names, seen, waits + left, filed


def restatements(decision_dir, batch_dir, done, date):
    """Take the second reader's restatements into `done`. Returns (taken, held for a person, [what was said])."""
    took = held = kept = 0
    said = []
    files = sorted((f for f in glob.glob(os.path.join(batch_dir, 'others-*.json')) if _number(f) is not None), key=_number)
    for f in files:
        name = os.path.basename(f)
        with open(f, encoding='utf-8') as fh: batch = json.load(fh)
        d = os.path.join(decision_dir, name)
        if not os.path.exists(d):
            said.append(f'{name}: no restatements yet')
            continue
        with open(d, encoding='utf-8') as fh: dec = json.load(fh)
        faults = C.check(batch, dec)
        said += [f'{name}: {x}' for x in faults]
        faulty = {x.split(':', 1)[0] for x in faults}
        rows = {r['id']: r for r in batch['rows']}
        for x in dec.get('rows', dec) if isinstance(dec, dict) else dec:
            r = rows.get(x.get('id'))
            if not r or x['id'] in faulty: continue
            entry = {'of': KR.mark(r['text']), 'debate': r['debate'], 'written': date, 'second_reader': True}
            have = done.get(x['id']) or {}
            if have.get('of') == entry['of'] and have.get('words'):
                kept += 1               # restated already for these words; a page may stand on it
                continue
            if x['verdict'] == 'hold':
                if have.get('of') == entry['of'] and have.get('hold'): continue
                entry['hold'] = True; held += 1
                said.append(f'{name}: {x["id"]} held for a person to read: {x.get("note", "")}')
            else:
                entry['words'] = sentence(x['words']); took += 1
            done[x['id']] = entry
    if kept: said.append(f'{kept} already restated for the words they have now, left as they are')
    return took, held, said


def reply_decisions(debate, batch_dir, decision_dir):
    """({reply id: (decision, the row it was decided from)}, [why a batch of replies waits])."""
    files = sorted((f for f in glob.glob(os.path.join(batch_dir, f'{debate["id"]}-r*.json')) if _number(f, 'r') is not None),
                   key=lambda f: _number(f, 'r'))
    got, waits = {}, []
    for f in files:
        name = os.path.basename(f)
        with open(f, encoding='utf-8') as fh: batch = json.load(fh)
        d = os.path.join(decision_dir, name)
        if not os.path.exists(d):
            waits.append(f'{name}: no decisions yet')
            continue
        with open(d, encoding='utf-8') as fh: dec = json.load(fh)
        faults = C.check(batch, dec)
        if faults:
            waits += [f'{name}: {x}' for x in faults]
            continue
        rows = {r['id']: r for r in batch['rows']}
        for x in dec.get('rows', dec) if isinstance(dec, dict) else dec: got[x['id']] = (x, rows[x['id']])
    return got, waits


def reply_outline(debate, got, done, ledger):
    """(the replies still to file as a strict outline or '', {local name: (claim id, part)}, [what waits and why]).

    Each block opens with the page of a claim that already has one and holds, nested, the restatements and replies
    under it that have none yet. A claim is left out, with everything under it, when it is not ready, and a
    restatement is left out when no reply under it is written."""
    t = B.Tree(debate)
    lines, names, waits = ['===', 'mode: strict', '==='], {}, []

    def key(i): return (ledger.get(i) or {}).get('key', '')

    def said(i): return B.said(done, t.other[i], ledger)

    def settled(i):
        """Filed (or dropped) by an earlier run, for the words it has now."""
        e = ledger.get(i)
        if not e: return False
        if i in t.other: return e.get('of') == t.other[i]['mark'] and bool(e.get('key'))
        return e.get('words') == t.reply[i]['text']

    def put(pad, sign, name, words, ident, part):
        names[name] = (ident, part)
        lines.append(f'{pad}{sign}[{name}]: {KR._escape(sentence(words))}')

    def under(i, depth):
        """Write a claim and what is ready beneath it. Returns how many lines of the person's own it wrote."""
        pad = '  ' * depth
        todo = [k for k in t.kids.get(i, []) if not settled(k)]
        if i in t.other:
            words = said(i)
            if not words:
                held = (done.get(i) or {}).get('hold') and (done.get(i) or {}).get('of') == t.other[i]['mark']
                waits.append(f'{i}: ' + ('held for a person to read' if held else 'no restatement yet'))
                return 0
            at, had = len(lines), set(names)
            put(pad, '+ ' if t.other[i]['side'] == 'pro' else '- ', name_of(i), words, i, '')
            wrote = sum([under(k, depth + 1) for k in todo])
            if not wrote:           # nothing of the person's is ready under it, so it is not filed yet
                del lines[at:]
                for n in set(names) - had: del names[n]
            return wrote
        u = t.reply[i]
        if i not in got:
            waits.append(f'{i}: no decision yet')
            return 0
        d, row = got[i]
        if row['text'] != u['text']:
            waits.append(f'{i}: its words changed after the batch was cut')
            return 0
        above = t.parent(i)
        shown = said(above) if above in t.other else t.reply[above]['text']
        if row.get('answers') != shown:
            waits.append(f'{i}: the claim it answers was restated again after the reply was edited')
            return 0
        if d['verdict'] == 'drop': return 0
        sign = '+ ' if u['side'] == 'pro' else '- '
        put(pad, sign, name_of(i), u['text'] if d['verdict'] == 'keep' else d['core'], i, '')
        wrote = 1
        deep = '  ' * (depth + 1)
        if d.get('address'): lines.append(f'{deep}Address: {d["address"]}')
        if d['verdict'] == 'rewrite':
            for n, s in enumerate(d.get('because') or [], 1): put(deep, '+ ', name_of(i, f'b{n}'), s, i, f'b{n}')
        wrote += sum([under(k, depth + 1) for k in todo])
        if d['verdict'] == 'rewrite':
            for n, s in enumerate(d.get('siblings') or [], 1): put(pad, sign, name_of(i, f's{n}'), s, i, f's{n}')
        return wrote

    for parent in list(t.kept) + list(t.other) + list(t.reply):
        todo = [k for k in t.kids.get(parent, []) if not settled(k)]
        if not todo: continue
        if parent not in t.kept and not settled(parent): continue       # reached from the claim above it
        if not key(parent):
            if (ledger.get(parent) or {}).get('verdict') == 'drop':
                waits += [f'{k}: answers {parent}, which was dropped as arguing nothing' for k in todo]
            continue
        at = len(lines)
        lines.append(f'Page: [{key(parent)}]')
        for k in todo: under(k, 1)
        if len(lines) == at + 1: lines.pop()
    return ('\n'.join(lines) + '\n' if len(lines) > 3 else ''), names, waits


def file_replies(debate, got, done, ledger, tables, links, login, date):
    """File the replies of one debate that are ready. Returns (what was said, links, whether the ledger changed);
    the ledger is updated in place. The tables are changed only when the whole outline filed."""
    t = B.Tree(debate)

    def entry(cid, d, mine):
        # what the reader wrote in `dropped` and `note` is not kept: it had somebody else's claim in front of it
        return {'words': t.reply[cid]['text'], 'verdict': d['verdict'], 'key': mine.get('', ''),
                'parts': {k: v for k, v in mine.items() if k}, 'filed': date, 'second_reader': True, 'under': t.parent(cid)}

    # a reply that argues nothing is recorded whether or not anything else files, so that it is not handed out again
    drops = []
    for cid, (d, row) in got.items():
        if cid not in t.reply or d['verdict'] != 'drop' or row['text'] != t.reply[cid]['text']: continue
        if (ledger.get(cid) or {}).get('words') == t.reply[cid]['text']: continue
        ledger[cid] = entry(cid, d, {})
        drops.append(f'{cid} dropped as arguing nothing: {d.get("dropped", "")}')
    dropped = f'{len(drops)} dropped' + ''.join(f'\n    {x}' for x in drops[:40])

    text, names, waits = reply_outline(debate, got, done, ledger)
    waiting = f'{len(waits)} replies or restatements wait' + ''.join(f'\n    {w}' for w in waits[:40]) if waits else ''
    rest = ''.join(f'\n  {x}' for x in (dropped if drops else '', waiting) if x)
    if not text: return (f'no replies ready{rest}' if rest else ''), links, bool(drops)
    before = {p['key'] for p in tables.pages}
    filed, left = file_outline(text, names, tables, login, date)
    rest += ''.join(f'\n  {x}' for x in left)
    waiting = '\n  '.join([x for x in [waiting] + left if x])
    if not filed.filed:
        return f'replies STOPPED ({len(filed.stops)})' + ''.join(f'\n    {m.text}' for m in filed.stops[:40]) + rest, links, bool(drops)
    made = same = restated = met = 0
    parts = {}
    for name, (cid, part) in names.items():
        page = filed.local.get(name)
        if not page: continue
        if cid in t.other:
            restated += 1; met += page in before
            links = E.record(links, page, 'kialo', t.other[cid]['address'], 'same', date, login)
            ledger[cid] = {'of': t.other[cid]['mark'], 'restated': B.said(done, t.other[cid], ledger), 'key': page, 'filed': date}
            continue
        how = 'same' if page in before else 'from'
        made += how == 'from'; same += how == 'same'
        links = E.record(links, page, 'kialo', t.reply[cid]['address'], how, date, login)
        parts.setdefault(cid, {})[part] = page
    for cid, mine in parts.items(): ledger[cid] = entry(cid, got[cid][0], mine)
    return (f'replies filed: {restated} restatements' + (f' ({met} said what a page already on the site says)' if met else '')
            + f', {made} pages made from replies, {same} already on the site, {len(drops)} dropped' + ''.join(f'\n    {x}' for x in drops[:40]) + (f'\n  {waiting}' if waiting else '')), links, True


def to_beliefs(debate, keys, topic, tables):
    """A debate's main claim is a belief under the debate's topic, also when its words were filed first as a reason in
    another debate: that page becomes a belief, keeps its address and stays listed where it is. Returns those pages."""
    made = []
    for c in debate['claims']:
        page = tables.by_key.get(keys.get(c['id'])) if c['side'] == 'thesis' else None
        if not page or page.get('kind') != 'claim': continue
        page.update(kind='belief', topic=topic)
        page.pop('parent', None)
        made.append(page)
    return made


def second_places(debate, keys, tables, login, date):
    """File each claim under the second claim Kialo shows it under. Returns (placed, [left out and why])."""
    placed, left = 0, []
    for a in debate.get('also', []):
        child, parent = keys.get(a['id']), keys.get(a['parent'])
        if not child or not parent or child == parent:
            left.append(f'{a["id"]} under {a["parent"]}: one end has no page')
            continue
        section = 'pro' if a['side'] == 'pro' else 'con'
        if tables.on_page(parent, child): continue
        post = R.read(f'===\nmode: strict\n===\nPage: [{parent}]\n  {"+" if section == "pro" else "-"} [{child}]\n')
        filed = F.file(post, tables, login=login, date=date)
        if filed.filed: placed += 1
        else: left.append(f'{a["id"]} under {a["parent"]}: ' + '; '.join(m.text for m in filed.stops)[:300])
    return placed, left


def main(argv):
    flags = {a for a in argv if a.startswith('--')}
    def opt(name, default):
        return argv[argv.index(name) + 1] if name in argv else default
    content = opt('--content', os.path.join(SITE, 'content'))
    date = opt('--date', datetime.date.today().isoformat())
    login, report = opt('--login', 'myklob'), opt('--report', '')
    taken = {opt(n, None) for n in ('--content', '--date', '--login', '--report')}
    args = [a for a in argv if not a.startswith('--') and a not in taken]
    if len(args) < 2: sys.exit(__doc__)
    decision_dir, batch_dir, want = args[0], args[1], set(args[2:])
    # a fault or a note may quote a claim somebody else wrote, and so do the batches and decisions those come from
    if report and not B.outside(os.path.dirname(os.path.abspath(report))):
        sys.exit(f'{report} is inside the repository; the report may quote other people\'s words and is written outside it')
    for folder in (decision_dir, batch_dir):
        theirs = glob.glob(os.path.join(folder, 'others-*.json')) + glob.glob(os.path.join(folder, '*-r[0-9]*.json'))
        if theirs and not B.outside(folder):
            sys.exit(f'{folder} is inside the repository; restatements and replies are read from a folder outside it')
    done = B.restated()

    def tell(lines):
        out = '\n'.join(lines) or 'nothing to file'
        if report:
            with open(report, 'w', encoding='utf-8') as fh: fh.write(out + '\n')
        print(out)

    if '--restated' in flags:
        took, held, said = restatements(decision_dir, batch_dir, done, date)
        if '--dry' not in flags:
            with open(B.RESTATED, 'w', encoding='utf-8') as fh:
                json.dump(done, fh, indent=0, ensure_ascii=False, sort_keys=True)
                fh.write('\n')
        return tell(said + [f'{took} restatements taken, {held} held for a person to read'])

    with open(TOPICS, encoding='utf-8') as fh: topics = json.load(fh)
    ledger = B.judged()
    tables = K.Tables(content)
    links = E.read(content)
    said = []

    def save():
        if '--dry' in flags: return
        tables.write()
        E.write(content, links)
        with open(B.LEDGER, 'w', encoding='utf-8') as fh: json.dump(ledger, fh, indent=0, ensure_ascii=False, sort_keys=True)

    for debate in B.debates():
        ident = str(debate['id'])
        if want and ident not in want: continue
        earlier = {c['id']: ledger[c['id']].get('key', '') for c in debate['claims']
                   if (ledger.get(c['id']) or {}).get('words') == c['text']}
        aside = len(debate.get('held', []))
        if aside: said.append(f'{ident}: {aside} claims are held for a person to check against a source and are not brought in yet')
        if len(earlier) < len(debate['claims']):
            got, held = decisions_of(debate, batch_dir, decision_dir, earlier)
            topic = topics.get(ident, '')
            if not topic: held.append('topics.json names no topic for it')
            elif not tables.is_topic(topic): held.append(f'its topic {topic} is not in the topics table')
            if held:
                said.append(f'{ident} HELD ({len(held)}): {debate["title"]}\n' + '\n'.join(f'    {h}' for h in held[:40]))
                continue
            before = {p['key'] for p in tables.pages}
            filed, names, seen, waits, last = file_debate(debate, got, topic, tables, login, date, earlier)
            if filed is None:
                if last is None: said.append(f'{ident} nothing ready: {debate["title"]}' + ''.join(f'\n    {w}' for w in waits[:40]))
                else: said.append(f'{ident} STOPPED ({len(last.stops)}): {debate["title"]}\n' + '\n'.join(f'    {m.text}' for m in last.stops[:40]))
                continue
            by = {c['id']: c for c in debate['claims']}
            keys, made, same = dict(earlier), 0, 0
            for name, (cid, part) in names.items():
                key = filed.local.get(name)
                if not key: continue
                if not part: keys[cid] = key
                how = 'same' if key in before else 'from'
                made += how == 'from'; same += how == 'same'
                links = E.record(links, key, 'kialo', by[cid]['address'], how, date, login)
            placed, left = second_places(debate, keys, tables, login, date)
            new_beliefs = [p for p in filed.pages if p.get('kind') == 'belief'] + to_beliefs(debate, keys, topic, tables)
            if new_beliefs and '--dry' not in flags:
                K.record_proposals(content, new_beliefs, {'login': login, 'date': date, 'number': ''})
            for c in debate['claims']:
                if c['id'] not in seen: continue
                d = got[c['id']]
                parts = {part: filed.local[name] for name, (cid, part) in names.items() if cid == c['id'] and part and name in filed.local}
                ledger[c['id']] = {'words': c['text'], 'verdict': d['verdict'], 'key': keys.get(c['id'], ''), 'parts': parts,
                                   'dropped': d.get('dropped', ''), 'note': d.get('note', ''), 'filed': date, 'second_reader': True}
            dropped = sum(1 for i in seen if got[i]['verdict'] == 'drop')
            said.append(f'{ident} filed: {len(seen)} claims' + (' under the claims filed earlier' if earlier else '')
                        + f', {made} pages made, {same} already on the site, {dropped} dropped, '
                        f'{placed} second places' + (f', {len(left)} second places left out' if left else '') + f': {debate["title"]}'
                        + ''.join(f'\n    {x}' for x in left + waits))
            save()
        lost = (debate.get('left_out') or {}).get('under_other_thesis')
        if lost: said.append(f'{ident}: {lost} claims answer a thesis somebody else wrote and are not brought in')
        if debate.get('under_others'):
            got, waits = reply_decisions(debate, batch_dir, decision_dir)
            told, links, changed = file_replies(debate, got, done, ledger, tables, links, login, date)
            if told or waits:
                said.append(f'{ident} {told or "no replies ready"}: {debate["title"]}' + ''.join(f'\n    {w}' for w in waits[:40]))
            if changed: save()
    tell(said)


if __name__ == '__main__': main(sys.argv[1:])
