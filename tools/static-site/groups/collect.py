"""What the research runs found about each group, rebuilt from the journals that research.js runs leave.

A run that dies on a usage limit loses only the agents in flight: each finished agent's answer is in its run's
journal.jsonl. This reads those journals (in the order given, a later answer replacing an earlier one) and writes one
file per group, found/<key>.json, holding the researcher's answer and the second reader's verdicts on it. A group
whose second reader never answered is written with "verdicts": null, and apply.py files nothing from it: nothing a
researcher wrote is published until a second reader has opened its source.

usage: python3 collect.py JOURNALDIR [JOURNALDIR ...]
  prints, for each group, how far it got, and the keys still owed a researcher or a second reader
"""
import json, os, sys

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


def collect(dirs, out=FOUND):
    got = journals(dirs)
    os.makedirs(out, exist_ok=True)
    state = {}
    for lab, res in sorted(got.items()):
        stage, _, key = lab.partition(':')
        if stage not in ('research', 'verify') or not key: continue
        fn = os.path.join(out, key + '.json')
        rec = json.load(open(fn, encoding='utf-8')) if os.path.exists(fn) else {'key': key, 'research': None, 'verdicts': None}
        if stage == 'research' and rec.get('research') != res:
            # a new answer from a researcher is not what the old second reader read
            rec['research'] = res
            if 'verify:' + key not in got: rec['verdicts'] = None
        if stage == 'verify': rec['verdicts'] = res
        with open(fn, 'w', encoding='utf-8') as fh:
            json.dump(rec, fh, indent=1, ensure_ascii=False); fh.write('\n')
        state[key] = rec
    return state


def owed(keys, out=FOUND):
    """(keys owed a researcher, keys owed a second reader) among the keys given."""
    need_r, need_v = [], []
    for k in keys:
        fn = os.path.join(out, k + '.json')
        rec = json.load(open(fn, encoding='utf-8')) if os.path.exists(fn) else {}
        if not rec.get('research'): need_r.append(k)
        elif not rec.get('verdicts'): need_v.append(k)
    return need_r, need_v


if __name__ == '__main__':
    dirs = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not dirs: sys.exit(__doc__)
    for key, rec in sorted(collect(dirs).items()):
        r, v = rec.get('research') or {}, rec.get('verdicts')
        bad = sum(1 for it in (v or {}).get('items', []) if it.get('verdict') != 'confirmed')
        print(f"{key}: {len(r.get('needs') or [])} needs, " + (f"{len(v.get('items') or [])} sources read back, {bad} not confirmed as written" if v else 'no second reader yet'))
    waves = [json.load(open(os.path.join(HERE, f), encoding='utf-8')) for f in sorted(os.listdir(HERE)) if f.startswith('wave_') and f.endswith('.json')]
    need_r, need_v = owed([g['key'] for w in waves for g in w['groups']])
    print('owed a researcher:', ', '.join(need_r) or 'none')
    print('owed a second reader:', ', '.join(need_v) or 'none')
