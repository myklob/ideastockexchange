#!/usr/bin/env python3
"""Every belief and claim page as ISE Belief Page XML v0.1.

    python3 belief_xml.py [content-dir] [--out DIR]

One document per page (src/core/schemas/ise-belief-page.schema.xsd). Claims are written too, because every
reason on a belief is a claim with a page of its own, and a `page` link has to land somewhere (Rule 5). The
tables stay the source: this reads them and writes XML, and nothing reads the XML back into a score.

No score is written. The site computes every number on read from `page` and `edge`, so a score frozen into
a file would only go stale; `score`, `linkage` and `importance` stay blank, as the schema asks.

Every section a belief or claim page carries has a home in the schema. A row in a section added later
would be counted in the report as dropped, and a test fails on that, so the schema has to follow.
"""
import os
import re
import sys
from collections import Counter, defaultdict
from xml.sax.saxutils import escape, quoteattr

import ise_tables as IT

KINDS = ('belief', 'claim')

# The site's evidence types (evidence.ESIW) onto the schema's four tiers, by the schema's own definitions:
# T1 peer-reviewed or official data, T2 expert analysis and institutional work, T3 journalism and surveys,
# T4 opinion and anecdote. A row whose page names no type gets a blank tier, never a guessed one.
TIER = {
    'statistics': 'T1', 'record': 'T1', 'rct': 'T1', 'meta': 'T1', 'observational': 'T1',
    'historical': 'T2', 'expert_data': 'T2',
    'news': 'T3', 'survey': 'T3',
    'expert_claim': 'T4', 'anecdote': 'T4', 'logic': 'T4', 'analogy': 'T4', 'norm': 'T4',
    'intuition': 'T4', 'eyewitness': 'T4', 'visual': 'T4', 'artifact': 'T4',
}

CARRIED = {'argument', 'evidence', 'value', 'interest', 'shared_interest', 'motive', 'assumption', 'criterion',
           'cba', 'compromise', 'obstacle', 'alternative', 'bias', 'upstream', 'downstream', 'similar', 'definition',
           'short_term', 'long_term', 'category', 'component', 'falsify', 'prediction', 'dispute', 'law', 'media',
           'person'}
STANCE = {'agree': 'supports', 'disagree': 'weakens'}


def page_id(key):
    return f'bel-{key}'


def _a(pairs):
    return ''.join(f' {k}={quoteattr(str(v), {chr(10): "&#10;"})}' for k, v in pairs)


def _el(tag, pairs, depth, kids=()):
    pad = '  ' * depth
    if not kids:
        return f'{pad}<{tag}{_a(pairs)} />'
    return '\n'.join([f'{pad}<{tag}{_a(pairs)}>', *kids, f'{pad}</{tag}>'])


def _text_el(tag, text, depth):
    pad = '  ' * depth
    return f'{pad}<{tag}>{escape(text)}</{tag}>' if text else f'{pad}<{tag} />'


def _num(v):
    try:
        return int(str(v).strip())
    except ValueError:
        return None


def topic_names(topics):
    """topic key -> (category, subcategory): the topic's root ancestor, and the topic itself under it."""
    by = {t['key']: t for t in topics}

    def root(k, seen=()):
        t = by.get(k)
        if not t or t.get('parent') not in by or k in seen: return k
        return root(t['parent'], seen + (k,))

    out = {}
    for k, t in by.items():
        r = root(k)
        out[k] = (by[r]['name'], t['name']) if r != k else (t['name'], '')
    return out


class Converter:
    def __init__(self, pages, edges, topics=()):
        self.pages = {p['key']: p for p in pages}
        self.rows = defaultdict(list)
        for e in edges:
            self.rows[e.get('page')].append(e)
        self.topics = topic_names(topics)
        self.dropped = Counter()

    def text(self, row):
        p = self.pages.get(row.get('claim'))
        return (p.get('text') if p else None) or row.get('text', '')

    def keys(self):
        return sorted(k for k, p in self.pages.items() if p.get('kind') in KINDS)

    def render(self, key):
        p = self.pages[key]
        pid = page_id(key)
        rows = self.rows.get(key, [])
        by = defaultdict(list)
        for r in rows:
            if r.get('section') in CARRIED:
                by[(r['section'], r.get('side', ''))].append(r)
            else:
                self.dropped[r.get('section', '')] += 1
        n = Counter()
        by_section = defaultdict(list)
        for r in rows:
            by_section[r.get('section', '')].append(r)

        def nid(prefix, letter=''):
            n[(prefix, letter)] += 1
            width = 2 if letter else 3
            return f'{prefix}-{key}-{letter}{n[(prefix, letter)]:0{width}d}'

        def reasons(side, prefix, tag):
            out = []
            for r in by[('argument', side)]:
                claim = r.get('claim')
                out.append(_el(tag, [('id', nid(prefix)), ('label', self.text(r)),
                                     ('page', page_id(claim) if claim in self.pages else ''),
                                     ('score', ''), ('linkage', ''), ('importance', '')], 3))
            return out

        def labelled(section, side, tag, prefix, letter=''):
            return [_el(tag, [('id', nid(prefix, letter)), ('label', self.text(r))], 3)
                    for r in by[(section, side)] if self.text(r)]

        def claim_rows(section, tag, prefix, depth):
            out = []
            for r in by_section[section]:
                pairs = [('id', nid(prefix)), ('label', self.text(r)),
                         ('page', page_id(r['claim']) if r.get('claim') in self.pages else ''),
                         ('stance', STANCE.get(r.get('side', ''), ''))]
                if r.get('deadline'): pairs.append(('deadline', r['deadline']))
                kind = IT.parse_extra(r.get('extra')).get('type')
                if kind: pairs.append(('type', kind))
                out.append(_el(tag, pairs, depth))
            return out

        components = []
        for r in by_section['component']:
            x = IT.parse_extra(r.get('extra'))
            components.append(_el('component', [
                ('id', nid('comp')), ('label', self.text(r)),
                ('page', page_id(r['claim']) if r.get('claim') in self.pages else ''),
                ('type', x.get('type', '')), ('stated', x.get('stated', '')), ('load-bearing', x.get('lb', '')),
                ('assumes', x.get('assumes', ''))], 2))

        disputes = [_el('dispute', [('id', nid('disp')), ('type', r.get('text', '')),
                                    ('what', IT.parse_extra(r.get('extra')).get('what', ''))], 2)
                    for r in by_section['dispute'] if r.get('text')]

        def related(section, side, stance):
            return [_el('related-belief', [('ref', page_id(r['claim'])), ('stance', stance)], 3)
                    for r in by[(section, side)] if r.get('claim') in self.pages]

        evidence = []
        for side, stance in (('agree', 'supports'), ('disagree', 'weakens')):
            for r in by[('evidence', side)]:
                etype = (self.pages.get(r.get('claim')) or {}).get('etype', '')
                evidence.append(_el('evidence', [
                    ('id', nid('ev')), ('tier', TIER.get(etype, '')), ('source', r.get('source', '')),
                    ('stance', stance), ('bears-on', pid), ('linkage', ''), ('format', etype),
                    ('description', self.text(r))], 2))

        values = []
        for r in by[('value', '')]:
            x = IT.parse_extra(r.get('extra'))
            if not x.get('value'):
                continue
            s, o = _num(x.get('srank', '')), _num(x.get('orank', ''))
            values.append(_el('value', [
                ('id', nid('val')), ('label', x['value']), ('supporter-rank', '' if s is None else s),
                ('opponent-rank', '' if o is None else o), ('gap', '' if None in (s, o) else abs(s - o)),
                ('self-reported-pct', ''), ('confidence', ''), ('source', '')], 3))

        interests = []
        for side, who in (('agree', 'supporters'), ('disagree', 'opponents')):
            for r in by[('interest', side)]:
                interests.append(_el('interest', [
                    ('id', nid('int')), ('label', self.text(r)), ('side', who), ('supporter-rank', ''),
                    ('opponent-rank', ''), ('gap', ''), ('self-reported-pct', ''), ('confidence', ''),
                    ('source', '')], 3))

        def motive(side):
            xs = [IT.parse_extra(r.get('extra')) for r in by[('motive', side)]]
            return ('; '.join(x['advertised'] for x in xs if x.get('advertised')),
                    '; '.join(x['actual'] for x in xs if x.get('actual')))
        (sup_adv, sup_act), (opp_adv, opp_act) = motive('agree'), motive('disagree')

        criteria = []
        for r in by[('criterion', '')]:
            x = IT.parse_extra(r.get('extra'))
            bounds = '; '.join(f'{w} if: {x[k]}' for k, w in (('strengthen', 'strengthens'), ('weaken', 'weakens')) if x.get(k))
            criteria.append(_el('criterion', [('id', nid('crit')), ('label', self.text(r)),
                                              ('current-status', x.get('latest', '')), ('threshold', bounds)], 2))

        definitions = []
        for r in by[('definition', '')]:
            x = IT.parse_extra(r.get('extra'))
            if x.get('term'):
                definitions.append(_el('definition', [('term', x['term']), ('value', x.get('definition', ''))], 2))

        alternatives = [_el('alternative', [('id', nid('res', 'b')), ('label', self.text(r)), ('side', who)], 3)
                        for side, who in (('agree', 'supporters'), ('disagree', 'opponents')) for r in by[('alternative', side)] if self.text(r)]

        category, subcategory = self.topics.get(p.get('topic', ''), ('', ''))
        body = [
            _el('argument-trees', [], 1, [
                _el('reasons-to-agree', [], 2, reasons('agree', 'rta', 'reason-to-agree')),
                _el('reasons-to-disagree', [], 2, reasons('disagree', 'rtd', 'reason-to-disagree')),
            ]),
            _el('evidence-ledger', [], 1, evidence),
            _el('values-analysis', [], 1, [
                _el('value-rankings', [], 2, values),
                _el('shared-values', [], 2),
                _el('advertised-vs-actual', [], 2, [
                    _el('supporters', [], 3, [_text_el('advertised', sup_adv, 4), _text_el('actual', sup_act, 4)]),
                    _el('opponents', [], 3, [_text_el('advertised', opp_adv, 4), _text_el('actual', opp_act, 4)]),
                ]),
            ]),
            _el('interests-analysis', [], 1, [
                _el('interest-rankings', [], 2, interests),
                _el('shared-interests', [], 2, [_el('shared', [('label', self.text(r))], 3)
                                                 for r in by[('shared_interest', '')] if self.text(r)]),
                _el('conflicting-interests', [], 2),
                _el('interest-value-linkage', [], 2),
            ]),
            _el('assumptions', [], 1, [
                _el('to-accept', [], 2, labelled('assumption', 'agree', 'assumption', 'asm', 'a')),
                _el('to-reject', [], 2, labelled('assumption', 'disagree', 'assumption', 'asm', 'r')),
            ]),
            _el('objective-criteria', [], 1, criteria),
            _el('cost-benefit', [], 1, [
                _el('benefits', [], 2, labelled('cba', 'agree', 'benefit', 'cba-b')),
                _el('costs', [], 2, labelled('cba', 'disagree', 'cost', 'cba-c')),
                _el('short-term', [], 2, claim_rows('short_term', 'effect', 'eff', 3)),
                _el('long-term', [], 2, claim_rows('long_term', 'effect', 'eff', 3)),
                _el('units', [], 2, [_el('unit', [('label', r['text'])], 3) for r in by_section['category'] if r.get('text')]),
            ]),
            _el('resolution', [], 1, [
                _el('compromises', [], 2, labelled('compromise', '', 'compromise', 'res')),
                _el('obstacles', [], 2, labelled('obstacle', 'agree', 'obstacle', 'res', 'o')
                    + labelled('obstacle', 'disagree', 'obstacle', 'res', 'o')),
            ] + ([_el('best-alternatives', [], 2, alternatives)] if alternatives else [])),
            _el('biases', [], 1, [
                _el('affecting-supporters', [], 2, labelled('bias', 'agree', 'bias', 'bias', 's')),
                _el('affecting-opponents', [], 2, labelled('bias', 'disagree', 'bias', 'bias', 'o')),
            ]),
            _el('belief-mapping', [], 1, [
                _el('upstream', [], 2, related('upstream', 'agree', 'support') + related('upstream', 'disagree', 'oppose')),
                _el('downstream', [], 2, related('downstream', 'agree', 'support') + related('downstream', 'disagree', 'oppose')),
                _el('similar', [], 2, related('similar', 'extreme', 'more-extreme') + related('similar', 'moderate', 'more-moderate')),
            ]),
            _el('definitions', [], 1, definitions),
            _el('components', [], 1, components),
            _el('falsifiability', [], 1, claim_rows('falsify', 'test', 'fals', 2)),
            _el('testable-predictions', [], 1, claim_rows('prediction', 'prediction', 'pred', 2)),
            _el('disputes', [], 1, disputes),
            _el('legal-framework', [], 1, claim_rows('law', 'law', 'law', 2)),
            _el('media-resources', [], 1, claim_rows('media', 'media', 'med', 2)),
            _el('people', [], 1, claim_rows('person', 'person', 'per', 2)),
        ]
        root = [('id', pid), ('statement', p.get('text', '')), ('topic-category', category),
                ('topic-subcategory', subcategory), ('score', '')]
        return '<?xml version="1.0" encoding="UTF-8"?>\n' + _el('belief', root, 0, body) + '\n'


def export(pages, edges, topics, outdir):
    """Write <outdir>/bel-<key>.xml for every belief and claim page. Returns what was written and dropped."""
    conv = Converter(pages, edges, topics)
    os.makedirs(outdir, exist_ok=True)
    keys = conv.keys()
    for key in keys:
        with open(os.path.join(outdir, page_id(key) + '.xml'), 'w', encoding='utf-8') as fh:
            fh.write(conv.render(key))
    kinds = Counter(conv.pages[k]['kind'] for k in keys)
    return {'pages': len(keys), 'beliefs': kinds['belief'], 'claims': kinds['claim'], 'dropped': dict(conv.dropped)}


def main(argv):
    here = os.path.dirname(os.path.abspath(__file__))
    out_at = argv.index('--out') + 1 if '--out' in argv else None
    out = argv[out_at] if out_at else os.path.join(here, 'xml-pages')
    args = [a for i, a in enumerate(argv) if not a.startswith('--') and i != out_at]
    content = args[0] if args else os.path.join(here, 'content')
    pages, edges = IT.read_source(content)
    report = export(pages, edges, IT.read_topics(content), out)
    print(f"Wrote {report['pages']} pages ({report['beliefs']} beliefs, {report['claims']} claims) to {out}")
    if report['dropped']:
        print('Rows in sections the schema has no place for (not written):')
        for section, count in sorted(report['dropped'].items(), key=lambda kv: -kv[1]):
            print(f'  {section:<14}{count}')


if __name__ == '__main__':
    main(sys.argv[1:])
