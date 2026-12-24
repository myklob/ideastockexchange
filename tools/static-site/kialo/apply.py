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

usage: python3 kialo/apply.py DECISIONS BATCHES [--content DIR] [--date YYYY-MM-DD] [--login NAME] [--report FILE] [--dry] [ID ...]
  DECISIONS holds <debate>-<n>.json as the second reader wrote them; BATCHES the batch files they were made from.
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


def decisions_of(debate, batch_dir, decision_dir):
    """({claim id: decision}, [why the debate is held]) from every batch cut from the debate."""
    files = sorted(glob.glob(os.path.join(batch_dir, f'{debate["id"]}-*.json')), key=lambda p: int(p.rsplit('-', 1)[1][:-5]))
    if not files: return {}, ['no batch was cut from it']
    words = {c['id']: c['text'] for c in debate['claims']}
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
            if words.get(r['id']) != r['text']: held.append(f'{r["id"]}: its words changed after the batch was cut')
        for x in dec.get('rows', dec) if isinstance(dec, dict) else dec: got[x.get('id')] = x
    for ident in words:
        if ident not in got and not any(ident in h for h in held): held.append(f'{ident}: in no batch')
    return got, held


def outline_of(debate, got, topic):
    """(the debate as a strict outline, {local name: (claim id, part)}) from the decisions."""
    kids, names = {}, {}
    for c in debate['claims']: kids.setdefault(c['parent'], []).append(c)
    lines = ['===', 'mode: strict', '===']

    def put(pad, sign, name, words, ident, part):
        names[name] = (ident, part)
        lines.append(f'{pad}{sign}[{name}]: {KR._escape(sentence(words))}')

    def walk(parent, depth):
        pad = '  ' * depth
        for c in kids.get(parent, []):
            d = got[c['id']]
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
    return '\n'.join(lines) + '\n', names


def file_debate(debate, got, topic, tables, login, date):
    """File one debate. Returns (filed or None, names, text): None when the filer stopped and nothing was added."""
    text, names = outline_of(debate, got, topic)
    filed = F.file(R.read(text), tables, matcher=K.Matcher(tables.content), login=login, date=date)
    return (filed if filed.filed else None), names, text, filed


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
    with open(TOPICS, encoding='utf-8') as fh: topics = json.load(fh)
    ledger = B.judged()
    tables = K.Tables(content)
    links = E.read(content)
    said = []
    for debate in B.debates():
        ident = str(debate['id'])
        if want and ident not in want: continue
        if all((ledger.get(c['id']) or {}).get('words') == c['text'] for c in debate['claims']): continue
        got, held = decisions_of(debate, batch_dir, decision_dir)
        topic = topics.get(ident, '')
        if not topic: held.append('topics.json names no topic for it')
        elif not tables.is_topic(topic): held.append(f'its topic {topic} is not in the topics table')
        if held:
            said.append(f'{ident} HELD ({len(held)}): {debate["title"]}\n' + '\n'.join(f'    {h}' for h in held[:40]))
            continue
        before = {p['key'] for p in tables.pages}
        filed, names, text, last = file_debate(debate, got, topic, tables, login, date)
        if filed is None:
            said.append(f'{ident} STOPPED ({len(last.stops)}): {debate["title"]}\n' + '\n'.join(f'    {m.text}' for m in last.stops[:40]))
            continue
        by = {c['id']: c for c in debate['claims']}
        keys, made, same = {}, 0, 0
        for name, (cid, part) in names.items():
            key = filed.local.get(name)
            if not key: continue
            if not part: keys[cid] = key
            how = 'same' if key in before else 'from'
            made += how == 'from'; same += how == 'same'
            links = E.record(links, key, 'kialo', by[cid]['address'], how, date, login)
        placed, left = second_places(debate, keys, tables, login, date)
        new_beliefs = [p for p in filed.pages if p.get('kind') == 'belief']
        if new_beliefs and '--dry' not in flags:
            K.record_proposals(content, new_beliefs, {'login': login, 'date': date, 'number': ''})
        for c in debate['claims']:
            d = got[c['id']]
            parts = {part: filed.local[name] for name, (cid, part) in names.items() if cid == c['id'] and part and name in filed.local}
            ledger[c['id']] = {'words': c['text'], 'verdict': d['verdict'], 'key': keys.get(c['id'], ''), 'parts': parts,
                               'dropped': d.get('dropped', ''), 'note': d.get('note', ''), 'filed': date, 'second_reader': True}
        dropped = sum(1 for c in debate['claims'] if got[c['id']]['verdict'] == 'drop')
        said.append(f'{ident} filed: {len(debate["claims"])} claims, {made} pages made, {same} already on the site, {dropped} dropped, '
                    f'{placed} second places' + (f', {len(left)} second places left out' if left else '') + f': {debate["title"]}'
                    + ''.join(f'\n    {x}' for x in left))
        if '--dry' not in flags:
            tables.write()
            E.write(content, links)
            with open(B.LEDGER, 'w', encoding='utf-8') as fh: json.dump(ledger, fh, indent=0, ensure_ascii=False, sort_keys=True)
    out = '\n'.join(said) or 'nothing to file'
    if report:
        with open(report, 'w', encoding='utf-8') as fh: fh.write(out + '\n')
    print(out)


if __name__ == '__main__': main(sys.argv[1:])
