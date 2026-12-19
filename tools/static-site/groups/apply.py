"""File what was found about each group of people (found/<key>.json) into the tables.

Only what a second reader confirmed or corrected from its source is filed; a finding it could not support or reach
is left out and reported. For each group:

  groups.csv   one row: its name, the other names people use, who it is, its size with the source (only when the
               size was confirmed), how it is organised, who speaks for it, and how well the record speaks for it.
  pages.csv    for each need: the need (an interest page, whose truth is its Validity), the claim that ties the need
               to the group (a claim page, whose truth is Drives), each confirmed finding under the tie (a claim page
               that says what kind of source it rests on, so it starts where that kind of source puts it), each
               confirmed reason to doubt the tie, and the second reader's objection to it.
  edges.csv    the findings and objections as rows on the tie's page, and the group's own rows (group_need,
               group_story, group_premise, group_conclusion, group_record, group_split, group_gap), which no scorer
               reads. New rows go at the end, because factcheck/judged.json names rows by position.

A finding is filed under its tie only when the second reader found the tie shown or weak: findings that do not bear
on the tie would raise Drives for a reason that is not one. Every sentence that becomes a page is held to
standalone.py, and one that fails is held back and listed, with whatever rested on it. A group already in groups.csv
is left as it is: the tables only grow, and nothing argued is deleted.

usage: python3 apply.py --today YYYY-MM-DD [--only key,key] [--content DIR] [--found DIR] [--waves DIR] [--report FILE] [--dry]
then:  python3 tools/static-site/sync_content.py --to-workbook, then --check
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import ise_tables as IT
import intake as K
import evidence as E
import standalone as S
from factcheck.apply import clean, host, etype_of, BANNED

CONFLICTS = ['abortion and reproductive rights', 'immigration', 'taxes and the size of government', 'health care',
             'housing and zoning', 'transportation (cars, transit, streets)', 'climate and energy', 'guns',
             'religion in public life and religious liberty', 'LGBTQ rights and gender', 'race, policing and criminal justice',
             'education and schools', 'technology, AI and platform regulation', 'trade, jobs and wages',
             'Social Security, Medicare and the national debt', 'election rules and democracy reform',
             'Israel, Gaza and the Middle East', "Ukraine, China and America's role abroad", 'free speech and the press',
             'family policy (child care, parental leave, the child tax credit)', 'wealth, inequality and antitrust']
RUNGS = ('physiological', 'safety', 'belonging', 'esteem', 'self-actualization', 'below-floor')
GOOD = ('confirmed', 'corrected')


def tier(kind, finding, url):
    """The kind of source a finding rests on, as evidence.py names it. A poll's published figure is the pollster's
    data, so a finding that carries one is statistics; a stated platform is a claim by the group's own organisation."""
    k = str(kind or '').strip().lower().replace(' ', '_').replace('-', '_')
    if k == 'survey': return 'statistics' if re.search(r'\d', finding or '') else 'survey'
    if k == 'platform': return 'expert_claim'
    return k if k in E.ESIW else etype_of(url)


def cap(s):
    s = clean(s)
    return s[:1].upper() + s[1:] if s else s


def conflict(name):
    n = clean(name).lower().rstrip('.')
    for c in CONFLICTS:
        if n == c.lower() or (n and c.lower().startswith(n)) or (n and n.startswith(c.lower().split(' (')[0])): return cap(c)
    return cap(name)


def cell(v): return K._cell(clean(v))


def extra(d): return IT.fmt_extra({k: cell(v) for k, v in d.items() if str(v or '').strip()})


def source_of(ev, corrected_host=False):
    """The source in words: who published it, what it is called and the year, or the address's host when the second
    reader found the finding somewhere other than where the researcher said."""
    if corrected_host: return host(ev.get('url') or '')
    pub, title, year = clean(ev.get('publisher')), clean(ev.get('source_title')), clean(ev.get('year'))
    words = ', '.join(x for x in (pub, title) if x) or host(ev.get('url') or '')
    return f'{words} ({year})' if year and year not in words else words


def judged(verdicts, iid, ev):
    """The item as the second reader left it, or None when it was not confirmed. A correction replaces the words,
    the readings, the address and the quotation with what the source says."""
    v = verdicts.get(iid)
    if not v or v.get('verdict') not in GOOD or not ev: return None
    out = dict(ev)
    out['_moved'] = False
    if v['verdict'] == 'corrected':
        if not clean(v.get('finding')): return None
        old = host(out.get('url') or '')
        for f in ('finding', 'group_reading', 'comparison_reading', 'url', 'quote', 'kind'):
            if clean(v.get(f)): out[f] = v[f]
        out['_moved'] = host(out.get('url') or '') != old
    if not str(out.get('url') or '').startswith('http'): return None
    out['_verdict'] = v['verdict']
    return out


def bad_words(text):
    """Why a sentence cannot be a page of its own, or None."""
    if not text: return 'empty'
    if BANNED.search(text): return 'an engine word'
    return S.why(text)


class Filer:
    def __init__(self, tables, today):
        self.t, self.today = tables, today
        self.pages, self.edges, self.groups = [], [], []
        self.report = {}
        self.text_key = {clean(p.get('text')): p['key'] for p in tables.pages if p.get('text')}

    def page(self, text, kind='claim', **fields):
        """The page for a sentence: an existing page with the same words and kind, or a new one."""
        text = clean(text)
        same = self.text_key.get(text)
        if same and (self.t.by_key.get(same) or {}).get('kind', 'claim') == kind: return same, False
        key = self.t.new_key(text)
        pg = {'key': key, 'kind': kind, 'text': text}
        pg.update({k: clean(v) if isinstance(v, str) else v for k, v in fields.items() if v not in (None, '')})
        self.pages.append(pg); self.t.by_key[key] = pg; self.text_key[text] = key
        return key, True

    def row(self, **r):
        self.edges.append({k: v for k, v in r.items() if v not in (None, '')})

    def finding(self, tie, ev, side, rep):
        """A confirmed finding filed on the tie's page, for it (agree) or against it (disagree)."""
        text = cap(ev.get('finding'))
        why = bad_words(text)
        if why: rep['held'].append({'what': 'finding', 'text': text, 'why': why}); return False
        key, _ = self.page(text, parent=tie, etype=tier(ev.get('kind'), text, ev.get('url')))
        if any(e.get('page') == tie and e.get('claim') == key for e in self.edges): return True
        self.row(page=tie, section='evidence', side=side, claim=key, source=source_of(ev, ev.get('_moved')),
                 extra=extra({'url': ev.get('url'), 'checked': self.today}))
        return True

    def group(self, g, found):
        key, r, vs = g['key'], found['research'], found.get('verdicts') or {}
        rep = self.report.setdefault(key, {'needs': 0, 'findings': 0, 'held': [], 'dropped': [], 'not_shown': [], 'rows': 0})
        verdicts = {v['id']: v for v in vs.get('items', []) if v.get('id')}
        ties = {t['need']: t for t in vs.get('ties', []) if isinstance(t.get('need'), int)}
        name = g['name']
        also = []
        for a in [x.strip() for x in str(g.get('aka') or '').split(',')] + list(r.get('aka') or []):
            a = clean(a)
            if a and a.lower() != name.lower() and a.lower() not in (x.lower() for x in also): also.append(a)
        row = {'key': key, 'name': name, 'also': '; '.join(also), 'definition': clean(r.get('definition')),
               'compare': clean(r.get('comparison') or g.get('comparison')), 'organised': clean(r.get('organised')),
               'speaks_for': clean(r.get('speaks_for')), 'record': clean(r.get('record_note'))}
        size = judged(verdicts, 'size', r.get('size_evidence'))
        if size:
            row.update(size=clean(r.get('size')) if size['_verdict'] == 'confirmed' else cap(size['finding']),
                       size_source=source_of(size, size['_moved']), size_url=size['url'])
        self.groups.append({k: v for k, v in row.items() if v})

        filed = {}
        for i, n in enumerate(r.get('needs') or []):
            need, tie_text = cap(n.get('need')), cap(n.get('tie_claim'))
            why = bad_words(need) or bad_words(tie_text)
            if why: rep['held'].append({'what': 'need', 'text': need, 'tie': tie_text, 'why': why}); continue
            evid = [e for e in (judged(verdicts, f'n{i}.e{j}', ev) for j, ev in enumerate(n.get('evidence') or [])) if e]
            if not evid: rep['dropped'].append({'what': 'need', 'text': need, 'why': 'no finding confirmed'}); continue
            verdict = (ties.get(i) or {}).get('tie') or 'weak'
            nk, _ = self.page(need, 'interest', value=cap(n.get('value')), measured_by=cap(n.get('measured_by')))
            tk, _ = self.page(tie_text)
            filed[i] = nk
            if verdict == 'not_shown':
                rep['not_shown'].append(tie_text)
            else:
                rep['findings'] += sum(self.finding(tk, ev, 'agree', rep) for ev in evid)
            for j, a in enumerate(n.get('against') or []):
                ev = judged(verdicts, f'n{i}.a{j}', {'finding': a.get('point'), 'url': a.get('url'), 'quote': a.get('quote'),
                                                     'source_title': a.get('source_title')})
                if ev: self.finding(tk, ev, 'disagree', rep)
            obj = cap((ties.get(i) or {}).get('objection'))
            if obj:
                ow = bad_words(obj)
                if ow: rep['held'].append({'what': 'objection', 'text': obj, 'why': ow})
                else:
                    url = str((ties.get(i) or {}).get('objection_url') or '').strip()
                    ok = url.startswith('http')
                    ck, _ = self.page(obj, parent=tk, etype=etype_of(url) if ok else None)
                    self.row(page=tk, section='argument', side='disagree', claim=ck, source=host(url) if ok else None,
                             extra=extra({'url': url if ok else '', 'checked': self.today if ok else ''}))
            x = {'rung': n.get('rung') if n.get('rung') in RUNGS else '', 'shared': 'yes' if n.get('shared_with_most') else '',
                 'confirm': cap(n.get('would_confirm')) if n.get('status') == 'likely' else '',
                 'why': cap(n.get('reasoning')) if n.get('status') == 'likely' else ''}
            both = next((e for e in evid if clean(e.get('group_reading')) and clean(e.get('comparison_reading'))), None)
            if both:
                cg = clean(both.get('comparison_group'))
                x.update(reading=f"{clean(both['group_reading'])} against {clean(both['comparison_reading'])}" + (f' ({cg})' if cg else ''),
                         reading_source=source_of(both, both['_moved']))
            prev = clean(n.get('prevalence'))
            at = next((e for e in evid if prev and re.sub(r'[^\d.]', '', prev) and re.sub(r'[^\d.]', '', prev) in re.sub(r'[^\d.%]', ' ', clean(e.get('group_reading')))), None)
            if at and not both: x.update(prevalence=prev, prevalence_source=source_of(at, at['_moved']))
            self.row(page=key, section='group_need', side='likely' if n.get('status') == 'likely' else 'current', claim=nk, drives=tk,
                     category=conflict(n.get('conflict')), text=cap(n.get('scenario')) if n.get('status') == 'likely' else None, extra=extra(x))
            rep['needs'] += 1

        def said(section, items, prefix, words, more=None, side=None):
            for i, it in enumerate(items or []):
                ev = judged(verdicts, f'{prefix}{i}', it.get('evidence'))
                text = cap(it.get(words))
                if not ev or not text: rep['dropped'].append({'what': section, 'text': text, 'why': 'not confirmed'}); continue
                x = {'finding': cap(ev.get('finding')), 'url': ev['url'], 'checked': self.today}
                if more: x.update(more(it, ev))
                self.row(page=key, section=section, side=side(it) if side else None, text=text, source=source_of(ev, ev['_moved']), extra=extra(x))
        said('group_story', r.get('stories'), 's', 'story', lambda it, ev: {'rejected_by': cap(it.get('rejected_by'))})
        said('group_premise', r.get('arguments'), 'a', 'premise', lambda it, ev: {'weighed_less_by': cap(it.get('weighed_less_by'))})

        def reading(it, ev):
            gr, cr, cg = clean(ev.get('group_reading')), clean(ev.get('comparison_reading')), clean(ev.get('comparison_group'))
            return {'reading': f'{gr} against {cr}' + (f' ({cg})' if cg else '')} if gr and cr else {}
        said('group_conclusion', r.get('conclusions'), 'c', 'conclusion', reading, side=lambda it: 'rejects' if it.get('stance') == 'rejects' else 'accepts')

        def fits(it, ev):
            pick = lambda xs: ';'.join(filed[k] for k in (xs or []) if isinstance(k, int) and k in filed)
            return {'fits': pick(it.get('predicts')), 'cuts': pick(it.get('contradicts'))}
        said('group_record', r.get('record'), 'r', 'did', fits)
        said('group_split', r.get('splits'), 'sp', 'split')
        gaps = [cap(x) for x in r.get('not_found') or [] if clean(x)]
        if not size: gaps.append(f'A confirmed count of {name}.')
        for gtext in gaps: self.row(page=key, section='group_gap', text=gtext)
        rep['rows'] = sum(1 for e in self.edges if e.get('page') == key)


def main():
    a = sys.argv[1:]
    get = lambda flag, default=None: a[a.index(flag) + 1] if flag in a else default
    today = get('--today')
    if not today: sys.exit('--today YYYY-MM-DD is required')
    content = get('--content', os.path.join(ROOT, 'content'))
    only = set(filter(None, (get('--only') or '').split(',')))
    waves = {}
    for f in sorted(glob.glob(os.path.join(get('--waves', HERE), 'wave_*.json'))):
        for g in json.load(open(f))['groups']: waves[g['key']] = g
    tables = K.Tables(content)
    have = {g['key'] for g in tables.groups}
    filer = Filer(tables, today)
    for f in sorted(glob.glob(os.path.join(get('--found', os.path.join(HERE, 'found')), '*.json'))):
        found = json.load(open(f))
        key = found['key']
        if only and key not in only: continue
        if key in have: print(f'{key}: already filed, left as it is'); continue
        if not found.get('verdicts'): print(f'{key}: owed a second reader, not filed'); continue
        if key not in waves: print(f'{key}: in no wave file, not filed'); continue
        filer.group(waves[key], found)
        rep = filer.report[key]
        print(f"{key}: {rep['needs']} needs, {rep['findings']} findings, {len(rep['not_shown'])} ties not shown, "
              f"{len(rep['held'])} held, {len(rep['dropped'])} dropped, {rep['rows']} group rows")
    print(f'new pages {len(filer.pages)}, new rows {len(filer.edges)}, new groups {len(filer.groups)}')
    if get('--report'): json.dump(filer.report, open(get('--report'), 'w'), indent=1, ensure_ascii=False)
    if '--dry' in a or not filer.groups: return
    IT.write_csv(tables.pages + filer.pages, tables.edges + filer.edges, content, topics=tables.topics, groups=tables.groups + filer.groups)
    print('now run: python3 tools/static-site/sync_content.py --to-workbook, then --check '
          '(never sync_content.py with no flag: it overwrites the CSVs from the workbook)')


if __name__ == '__main__':
    main()
