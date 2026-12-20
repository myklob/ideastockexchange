"""What the research runs found about each group, rebuilt from the journals that research.js runs leave.

A run that dies on a usage limit loses only the agents in flight: each finished agent's answer is in its run's
journal.jsonl. This reads those journals (in the order given, a later answer replacing an earlier one) and writes one
file per group, found/<key>.json, holding the researcher's answer and the second reader's verdicts on it. A group
whose second reader never answered is written with "verdicts": null, and apply.py files nothing from it: nothing a
researcher wrote is published until a second reader has opened its source.

The second reading runs in three parts (research.js): a, the size and the first half of the needs; b, the second
half; c, everything else. Each part's verdicts are kept under "parts", and "verdicts" is their union, written only
once every part that has something to read is in.

usage: python3 collect.py JOURNALDIR [JOURNALDIR ...]
  prints, for each group, how far it got, and the keys still owed a researcher or a second reader (with the parts)
       python3 collect.py --checks key,key
  writes checks/<key>-<part>.json for each part a group is owed and prints the groups to pass to research.js
       python3 collect.py --audit-inputs key,key
  writes checks/audit-<key>.json, what the three tie readers of audit.js are given, and prints the run's arguments
       python3 collect.py --audit JOURNALDIR [JOURNALDIR ...]
  keeps three readers' verdicts on whether each tie bears on its need in audit.json, which apply.py reads

Before a new group is filed, its page is read as a visitor reads it (a trial filing built into a scratch copy of the
site), and its wording is corrected where the page misleads:
       python3 collect.py --page-text SITEDIR key,key
  writes checks/page/<key>.txt, the text of SITEDIR/g/<key>.html, and prints review.js's arguments
       python3 collect.py --review JOURNALDIR [JOURNALDIR ...]
  writes checks/faults/<key>.json, the faults review.js's second reader found real, and prints edit.js's arguments
       python3 collect.py --held REPORT [FAULTSDIR]
  adds the sentences a filing held back (apply.py's --report) to the faults, so the editor rewords them too
       python3 collect.py --edits [--round N] JOURNALDIR [JOURNALDIR ...]
  writes edits/<key>.json, the rewrites edit.js's third reader let stand (in its corrected words where it gave them),
  which apply.py applies before it files the group. A second review of the page as edited gets a second round, edited
  from the research with the first round applied (apply.apply_edits): --round 2 keeps it after the first in that file
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FOUND = os.path.join(HERE, 'found')


def journals(dirs):
    """label -> the last answer under that label, in journal order across the runs given."""
    got = {}
    for d in dirs:
        p = os.path.join(d, 'journal.jsonl')
        if not os.path.exists(p): continue
        label_of = {}
        with open(p, encoding='utf-8') as fh:
            for line in fh:
                try: x = json.loads(line)
                except ValueError: continue
                if x.get('type') == 'started': label_of[x['key']] = x.get('label')
                if x.get('type') == 'result' and isinstance(x.get('result'), dict):
                    lab = x.get('label') or label_of.get(x.get('key'))
                    if lab: got[lab] = x['result']
    return got


def flatten(r):
    """Every sourced item in a researcher's answer, with the ids research.js gives them."""
    out = []
    def push(i, what, e):
        if e and e.get('url'):
            out.append({'id': i, 'what': what, 'finding': e.get('finding'), 'group_reading': e.get('group_reading') or '',
                        'comparison_reading': e.get('comparison_reading') or '', 'comparison_group': e.get('comparison_group') or '',
                        'kind': e.get('kind'), 'url': e['url'], 'quote': e.get('quote'), 'year': e.get('year')})
    push('size', f"size of the group: {r.get('size')}", r.get('size_evidence'))
    for i, n in enumerate(r.get('needs') or []):
        for j, e in enumerate(n.get('evidence') or []): push(f'n{i}.e{j}', f'evidence for need {i}', e)
        for j, a in enumerate(n.get('against') or []):
            if a.get('url'): out.append({'id': f'n{i}.a{j}', 'what': f'reason to doubt need {i}', 'finding': a.get('point'), 'url': a['url'], 'quote': a.get('quote') or ''})
    for sec, pre, what in (('stories', 's', lambda x: f"story: {x.get('story')}"), ('arguments', 'a', lambda x: f"premise: {x.get('premise')}"),
                           ('conclusions', 'c', lambda x: f"conclusion ({x.get('stance')}): {x.get('conclusion')}"),
                           ('record', 'r', lambda x: f"record: {x.get('did')}"), ('splits', 'sp', lambda x: f"split: {x.get('split')}")):
        for i, x in enumerate(r.get(sec) or []): push(f'{pre}{i}', what(x), x.get('evidence'))
    return out


def part_of(r, p):
    """The items and needs one part of the second reading checks (research.js partOf)."""
    h = (len(r.get('needs') or []) + 1) // 2
    num = lambda i: int(i[1:i.index('.')]) if re.match(r'^n\d+\.', i) else None
    ok = {'a': lambda i: i == 'size' or (num(i) is not None and num(i) < h),
          'b': lambda i: num(i) is not None and num(i) >= h,
          'c': lambda i: num(i) is None and i != 'size'}[p]
    want = {'a': lambda i: i < h, 'b': lambda i: i >= h, 'c': lambda i: False}[p]
    needs = [{'need': i, 'sentence': n.get('need'), 'tie_claim': n.get('tie_claim'), 'status': n.get('status'),
              'shared_with_most': bool(n.get('shared_with_most')), 'evidence': [e.get('finding') for e in n.get('evidence') or []]}
             for i, n in enumerate(r.get('needs') or []) if want(i)]
    return {'items': [x for x in flatten(r) if ok(x['id'])], 'needs': needs}


def write_checks(keys, out=FOUND, to=os.path.join(HERE, 'checks')):
    """One file per part a group is still owed, checks/<key>-<part>.json, for research.js to hand a second reader
    by name rather than carrying the whole answer through the run's arguments. Returns the run's groups."""
    os.makedirs(to, exist_ok=True)
    _, need_v = owed(keys, out)
    run = []
    for k, ps in need_v.items():
        rec = json.load(open(os.path.join(out, k + '.json'), encoding='utf-8'))
        for p in ps:
            with open(os.path.join(to, f'{k}-{p}.json'), 'w', encoding='utf-8') as fh:
                json.dump(part_of(rec['research'], p), fh, indent=1, ensure_ascii=False)
        run.append({'key': k, 'name': rec['research'].get('name') or k, 'file': True, 'parts': ps})
    return run


def parts_needed(r):
    """The parts of the second reading a researcher's answer has something for, cut as research.js cuts them."""
    n = len(r.get('needs') or [])
    h = (n + 1) // 2
    said = any((it.get('evidence') or {}).get('url') for sec in ('stories', 'arguments', 'conclusions', 'record', 'splits') for it in r.get(sec) or [])
    return [p for p, has in (('a', h > 0 or bool((r.get('size_evidence') or {}).get('url'))), ('b', n - h > 0), ('c', said)) if has]


def merge(rec):
    """Write the union of the parts as the verdicts once every part needed is in."""
    parts = rec.get('parts') or {}
    if rec.get('research') and parts and all(p in parts for p in parts_needed(rec['research'])):
        rec['verdicts'] = {'items': [i for p in sorted(parts) for i in parts[p].get('items') or []],
                           'ties': [t for p in sorted(parts) for t in parts[p].get('ties') or []]}
    return rec


def collect(dirs, out=FOUND):
    got = journals(dirs)
    os.makedirs(out, exist_ok=True)
    state = {}
    # a researcher's answer first, so a second reading from the same runs is kept with it
    for lab, res in sorted(got.items(), key=lambda kv: (not kv[0].startswith('research:'), kv[0])):
        stage, _, rest = lab.partition(':')
        key, _, part = rest.partition(':')
        if stage not in ('research', 'verify') or not key: continue
        fn = os.path.join(out, key + '.json')
        rec = state.get(key) or (json.load(open(fn, encoding='utf-8')) if os.path.exists(fn) else {'key': key, 'research': None, 'verdicts': None})
        if stage == 'research' and rec.get('research') != res:
            # a new answer from a researcher is not what the old second reader read
            rec['research'] = res
            rec['verdicts'], rec['parts'] = None, {}
        if stage == 'verify' and part: rec.setdefault('parts', {})[part] = res
        elif stage == 'verify': rec['verdicts'] = res
        state[key] = merge(rec)
    for key, rec in state.items():
        with open(os.path.join(out, key + '.json'), 'w', encoding='utf-8') as fh:
            json.dump(rec, fh, indent=1, ensure_ascii=False); fh.write('\n')
    return state


def owed(keys, out=FOUND):
    """(keys owed a researcher, {key: parts of the second reading it is still owed}) among the keys given."""
    need_r, need_v = [], {}
    for k in keys:
        fn = os.path.join(out, k + '.json')
        rec = json.load(open(fn, encoding='utf-8')) if os.path.exists(fn) else {}
        if not rec.get('research'): need_r.append(k)
        elif not rec.get('verdicts'):
            need_v[k] = [p for p in parts_needed(rec['research']) if p not in (rec.get('parts') or {})]
    return need_r, need_v


def waves():
    """key -> the group as research.js was given it, from every wave_*.json."""
    return {g['key']: g for f in sorted(os.listdir(HERE)) if f.startswith('wave_') and f.endswith('.json')
            for g in json.load(open(os.path.join(HERE, f), encoding='utf-8'))['groups']}


def audit_inputs(keys, out=os.path.join(HERE, 'checks')):
    """Write checks/audit-<key>.json: what audit.js's readers see of each need. That is its sentence, whether it is
    current or likely and under what scenario, whether it is shared with most people, its tie, how the second reader
    found the tie, and the findings the second reader confirmed (a corrected one in its corrected words). Returns
    the batches to pass to audit.js, two groups to a batch."""
    os.makedirs(out, exist_ok=True)
    given = waves()
    for key in keys:
        rec = json.load(open(os.path.join(FOUND, key + '.json'), encoding='utf-8'))
        r, v = rec['research'], rec.get('verdicts') or {}
        by = {it['id']: it for it in v.get('items') or []}
        ties = {t.get('need'): t.get('tie') for t in v.get('ties') or []}
        needs = []
        for i, n in enumerate(r.get('needs') or []):
            got = []
            for j, e in enumerate(n.get('evidence') or []):
                it = by.get('n%d.e%d' % (i, j)) or {}
                if it.get('verdict') == 'confirmed': got.append(e.get('finding'))
                elif it.get('verdict') == 'corrected' and it.get('finding'): got.append(it['finding'])
            needs.append({'need_id': i, 'need': n.get('need'), 'status': n.get('status'), 'scenario': n.get('scenario') or '',
                          'shared_with_most': bool(n.get('shared_with_most')), 'tie_claim': n.get('tie_claim'),
                          'second_reader': ties.get(i), 'confirmed_findings': got})
        g = given.get(key, {})
        doc = {'group': g.get('name') or r.get('name'), 'key': key, 'comparison_group': g.get('comparison') or r.get('comparison'), 'needs': needs}
        with open(os.path.join(out, 'audit-%s.json' % key), 'w', encoding='utf-8') as fh: json.dump(doc, fh, indent=1, ensure_ascii=False)
    return [keys[i:i + 2] for i in range(0, len(keys), 2)]


def tie_audit(dirs, out=os.path.join(HERE, 'audit.json')):
    """Three readers' judgement of every tie (agents labelled audit:r<reader>:b<batch>), kept in audit.json beside what
    it already holds: a tie at least two readers found unfit is marked unfit, under the fault most of them named, and
    every reader's verdict and reason is kept so the decision can be traced."""
    kept = json.load(open(out, encoding='utf-8')) if os.path.exists(out) else {}
    votes = {}
    for lab, res in journals(dirs).items():
        m = re.match(r'audit:r(\d+):b\d+$', lab or '')
        if not m: continue
        for v in res.get('verdicts') or []:
            votes.setdefault(v['key'], {}).setdefault(str(v['need_id']), {})[int(m.group(1))] = (v['fault'], v.get('why') or '')
    for key, needs in votes.items():
        for i, by in needs.items():
            fs = [by[r][0] for r in sorted(by)]
            bad = [f for f in fs if f != 'none']
            unfit = len(bad) >= 2
            now = {'unfit': unfit, 'fault': max(bad, key=lambda f: (bad.count(f), -bad.index(f))) if unfit else 'none',
                   'votes': fs, 'why': [by[r][1] for r in sorted(by)]}
            # a tie judged again (a page review found a fault the first readers had no word for) keeps what the first
            # readers said beside what the new ones say
            was = kept.get(key, {}).get(i)
            if was and (was.get('votes'), was.get('why')) != (fs, now['why']): now['earlier'] = {k: v for k, v in was.items() if k != 'earlier'}
            elif was and was.get('earlier'): now['earlier'] = was['earlier']
            kept.setdefault(key, {})[i] = now
    with open(out, 'w', encoding='utf-8') as fh: json.dump(kept, fh, indent=1, ensure_ascii=False, sort_keys=True)
    return kept


class PageText(__import__('html.parser').parser.HTMLParser):
    """A page's words as a reader meets them: headings marked with #, table cells parted by " | ", scripts left out."""
    BLOCK = {'p', 'div', 'li', 'tr', 'section', 'table', 'br', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'header', 'footer', 'nav', 'dt', 'dd', 'details', 'summary'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'template'): self.skip += 1
        elif tag in self.BLOCK: self.out.append('\n' + ('#' * int(tag[1]) + ' ' if re.fullmatch(r'h[1-6]', tag) else ''))
        elif tag in ('td', 'th'): self.out.append(' | ')

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'template'): self.skip -= 1
        elif tag in self.BLOCK: self.out.append('\n')

    def handle_data(self, data):
        if not self.skip: self.out.append(re.sub(r'\s+', ' ', data))

    def text(self):
        lines = [re.sub(r'^\s*\|\s*', '', l).strip() for l in ''.join(self.out).split('\n')]
        return re.sub(r'\n{3,}', '\n\n', '\n'.join(lines)).strip() + '\n'


def page_text(site, keys, out=os.path.join(HERE, 'checks', 'page')):
    """Write checks/page/<key>.txt from a built site's group page. Returns review.js's arguments."""
    os.makedirs(out, exist_ok=True)
    for key in keys:
        p = PageText(); p.feed(open(os.path.join(site, 'g', key + '.html'), encoding='utf-8').read())
        with open(os.path.join(out, key + '.txt'), 'w', encoding='utf-8') as fh: fh.write(p.text())
    return {'keys': keys, 'dir': out, 'found': FOUND}


def review_faults(dirs, out=os.path.join(HERE, 'checks', 'faults')):
    """Write checks/faults/<key>.json from review.js's journals (a reader labelled review:<key>, a second reader
    labelled verify:<key>): every fault the second reader found real, numbered as the first reader listed it, with
    the second reader's kind, fix and reason. Returns edit.js's arguments."""
    got, keys = journals(dirs), []
    for lab, res in got.items():
        if not (lab or '').startswith('review:'): continue
        key = lab.split(':', 1)[1]
        verdicts = {v['n']: v for v in (got.get('verify:' + key) or {}).get('verdicts') or []}
        faults = [{'fault_id': i, 'kind': verdicts[i]['kind'], 'section': f.get('section'), 'quote': f.get('quote'), 'fault': f.get('fault'),
                   'why': f.get('why'), 'fix': verdicts[i].get('fix') or f.get('fix'), 'second_reader': verdicts[i].get('reason')}
                  for i, f in enumerate(res.get('faults') or []) if verdicts.get(i, {}).get('real') == 'real']
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, key + '.json'), 'w', encoding='utf-8') as fh: json.dump({'key': key, 'faults': faults}, fh, indent=1, ensure_ascii=False)
        keys.append(key)
    return {'keys': sorted(keys), 'in_dir': out, 'found': FOUND, 'pages': os.path.join(os.path.dirname(out), 'page')}


HELD = 'Held back from the page'


def held_faults(report, out=os.path.join(HERE, 'checks', 'faults')):
    """Add to checks/faults/<key>.json, as faults for edit.js, every sentence a filing held back (apply.py's report:
    one that points at something it does not name, or speaks in the first person). A held sentence is not on the page,
    so no reviewer can see it, and what it says (often the one objection under a tie) is lost until it is reworded.
    Running it again replaces the held faults it added before. Returns {key: how many}."""
    with open(report, encoding='utf-8') as fh: rep = json.load(fh)
    done = {}
    for key, r in rep.items():
        held = (r or {}).get('held') or []
        path = os.path.join(out, key + '.json')
        rec = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {'key': key, 'faults': []}
        faults = [f for f in rec['faults'] if f.get('section') != HELD]
        n = max([f['fault_id'] for f in faults] or [-1]) + 1
        for i, h in enumerate(held):
            faults.append({'fault_id': n + i, 'kind': 'content', 'section': HELD, 'quote': h.get('text'),
                           'fault': f'This {h.get("what") or "sentence"} is held back from the page: {h.get("why")}',
                           'why': 'A held sentence is not shown at all, so the finding or objection it carries is missing from the page.',
                           'fix': 'Reword it where it is in the research so it names what it points at (the need, measure or group) and '
                                  'does not speak in the first person, keeping every figure, date and source as they are.',
                           'second_reader': 'found by the filing, not by a reader'})
        if not faults: continue
        os.makedirs(out, exist_ok=True)
        with open(path, 'w', encoding='utf-8') as fh: json.dump({'key': key, 'faults': faults}, fh, indent=1, ensure_ascii=False)
        done[key] = len(held)
    return done


def kept_edits(dirs, out=os.path.join(HERE, 'edits'), rnd=1):
    """Write edits/<key>.json from edit.js's journals (an editor labelled edit:<key>, a checker labelled check:<key>):
    the edits the checker let stand, in its corrected words where it gave them, then the ones it turned down and the
    faults the editor could not fix, so each decision can be traced. Returns {key: (kept, turned down)}.
    A later round (rnd 2, 3, ...) was edited from the research with the earlier rounds applied, so its words are only
    there after them: it is kept after the earlier rounds' edits in the same file, never in their place, and running a
    round again replaces only that round."""
    got, done = journals(dirs), {}
    for lab, res in got.items():
        if not (lab or '').startswith('edit:'): continue
        key = lab.split(':', 1)[1]
        checks = {c['n']: c for c in (got.get('check:' + key) or {}).get('checks') or []}
        kept, turned = [], []
        for i, e in enumerate(res.get('edits') or []):
            c = checks.get(i)
            if c and c.get('ok'):
                kept.append(dict(e, to=c['to'] if str(c.get('to') or '').strip() and e.get('action') == 'reword' else e.get('to'), check=c.get('reason'), round=rnd))
            else: turned.append(dict(e, check=(c or {}).get('reason') or 'no checker read it', round=rnd))
        unfixed = [dict(u, round=rnd) for u in res.get('unfixed') or []]
        path = os.path.join(out, key + '.json')
        was = {}
        if os.path.exists(path):
            with open(path, encoding='utf-8') as fh: was = json.load(fh)
        if rnd > 1:
            before = lambda xs: [x for x in xs or [] if (x.get('round') or 1) < rnd]
            kept, turned, unfixed = before(was.get('edits')) + kept, before(was.get('turned_down')) + turned, before(was.get('unfixed')) + unfixed
        os.makedirs(out, exist_ok=True)
        # a group filed before its page was read says so, and keeps saying so through every round (apply.restate_edits)
        after = {'filed_after_round': was['filed_after_round']} if 'filed_after_round' in was else {}
        with open(path, 'w', encoding='utf-8') as fh:
            json.dump({'key': key, 'edits': kept, 'turned_down': turned, 'unfixed': unfixed, **after}, fh, indent=1, ensure_ascii=False)
        done[key] = (sum(1 for x in kept if (x.get('round') or 1) == rnd), len([x for x in turned if (x.get('round') or 1) == rnd]))
    return done


if __name__ == '__main__':
    if '--page-text' in sys.argv:
        i = sys.argv.index('--page-text')
        print(json.dumps(page_text(sys.argv[i + 1], sys.argv[i + 2].split(',')))); sys.exit(0)
    if '--review' in sys.argv:
        print(json.dumps(review_faults([a for a in sys.argv[1:] if not a.startswith('--')]))); sys.exit(0)
    if '--held' in sys.argv:
        # python3 collect.py --held REPORT [FAULTSDIR]: the sentences a filing held back become faults for edit.js
        i = sys.argv.index('--held')
        print(json.dumps(held_faults(sys.argv[i + 1], *sys.argv[i + 2:i + 3]))); sys.exit(0)
    if '--edits' in sys.argv:
        # python3 collect.py --edits [--round N] JOURNALDIR ...: round 2 on is kept after the rounds before it
        rnd = int(sys.argv[sys.argv.index('--round') + 1]) if '--round' in sys.argv else 1
        dirs = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith('--') and sys.argv[i - 1] != '--round']
        for key, (k, t) in sorted(kept_edits(dirs, rnd=rnd).items()):
            print(f'{key}: {k} edits kept, {t} turned down')
        sys.exit(0)
    if '--audit' in sys.argv:
        # python3 collect.py --audit JOURNALDIR ...: keep the readers' verdicts on every tie in audit.json
        for key, needs in sorted(tie_audit([a for a in sys.argv[1:] if not a.startswith('--')]).items()):
            bad = ['%d (%s)' % (i, needs[str(i)]['fault']) for i in sorted(int(i) for i, v in needs.items() if v['unfit'])]
            print(f"{key}: {len(needs)} ties judged, unfit: {', '.join(bad) or 'none'}")
        sys.exit(0)
    if '--audit-inputs' in sys.argv:
        # python3 collect.py --audit-inputs key,key: write what the tie readers see and print audit.js's arguments
        keys = sys.argv[sys.argv.index('--audit-inputs') + 1].split(',')
        print(json.dumps({'dir': HERE, 'batches': audit_inputs(keys)})); sys.exit(0)
    if '--checks' in sys.argv:
        # python3 collect.py --checks key,key: write the second readers' files and print the run's groups as JSON
        keys = sys.argv[sys.argv.index('--checks') + 1].split(',')
        print(json.dumps(write_checks(keys))); sys.exit(0)
    dirs = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not dirs: sys.exit(__doc__)
    for key, rec in sorted(collect(dirs).items()):
        r, v = rec.get('research') or {}, rec.get('verdicts')
        bad = sum(1 for it in (v or {}).get('items', []) if it.get('verdict') != 'confirmed')
        print(f"{key}: {len(r.get('needs') or [])} needs, " + (f"{len(v.get('items') or [])} sources read back, {bad} not confirmed as written" if v else 'no second reader yet'))
    need_r, need_v = owed(list(waves()))
    print('owed a researcher:', ', '.join(need_r) or 'none')
    print('owed a second reader:', ', '.join(f"{k} ({', '.join(ps)})" for k, ps in need_v.items()) or 'none')
