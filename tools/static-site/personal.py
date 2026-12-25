"""What a reader's own conclusions are worked out from: one file per belief, read by personal.js in the reader's browser.

The owner's request (December 2026): let people "enter their own positions on arguments and prioritize their values",
work out "which conclusions follow from their beliefs and values, explain why, and identify disagreements or
inconsistencies", and keep "objective argument assessments separate from individual user opinions".

Two halves. This module reads scores the site has already worked out and writes them down, a belief to a file
(mine/<key>.json). personal.js does the arithmetic, in the browser, on that file and the reader's answers. The answers
live in the reader's own browser and are sent nowhere, so there is nothing here for a score to read: the firewall is
that no answer ever reaches the tables. test_personal.py also checks that no scoring module imports this one.

A file holds:

    nodes      the belief and every claim beneath it, each with its rows. A row carries the listed claim's Truth, the
               four factors its line shows and their product (`force`), so a Score is
                   sum over rows of side x (Truth + Argument score) x force
               and with no answers given personal.js gets the page's own Score to the last decimal kept here
    outcomes   the belief's costs and benefits: the likelihood (the Truth of the row's page), the Validity of the
               interest it serves, and which value on the list below that interest's own label falls under
    from       beliefs that lead to this one, and
    leads      the conclusions this one leads to: each listing of one belief on another's General to Specific Belief
               Mapping, with the linkage of that connection. No Score reads those listings, so a belief counts toward
               a conclusion here only once the reader has said how far they hold it

Nothing in this module is a score. The numbers personal.js works out are defined in docs/PERSONAL_CONCLUSIONS.md and on
the method page (#personal).
"""
import hashlib, re

import tally as TALLY
from score_reference import CONSTS

UNARG, DEFIMP = CONSTS['UNARG'], CONSTS['DEFIMP']

VERSION = 1            # of the file's shape and of a reader's saved answers; personal.js refuses a later one
RULE = 'personal-1'    # of the arithmetic; a change to any formula in personal.js takes a new name
DIR = 'mine'
PAGE = 'mine.html'
TITLE = 'My conclusions'

# The values a reader can weigh. The first seven are the owner's list; the rest were added because the tables' own
# labels called for them. Each is (key, name, what a label has to say to be filed here, competing accounts of what the
# value means). An interest page names its value in the author's words, over three hundred of them, so a label is
# filed by the first rule below that matches it, and one that matches none is filed under Anything else, never guessed.
# The meanings are claims people argue like any other: each links its own page once somebody has proposed it.
VALUES = [
    ('fairness', 'Fairness', 'fair- unfair just justice equity merit deserv- earned|due process|reward for work',
     ('Fairness means applying the same rules to everyone, whatever result follows.',
      'Fairness means rewarding people in proportion to what they contribute.',
      'Fairness means giving the most help to the people who start with the least.')),
    ('freedom', 'Freedom', 'free- liberty liberties autonomy choice privacy independence self-determination expression '
                           'conscience rights discretion|limited government|local control|self-government|open markets|secure property',
     ('Freedom means being left alone by government.',
      'Freedom means having the means to act on the choices a person makes.')),
    ('security', 'Security', 'security secure safety safe defense self-defense deterr- peace order survival stability protection '
                             'self-protection|national strength|preventing atrocities',
     ('Security means protection from violence and foreign threats.',
      'Security means protection from losing a job, a home or health care.')),
    ('prosperity', 'Economic prosperity', 'prosper- econom- growth afford- livelihood job jobs pay work opportunity cost costs '
                                          'competition efficien- capital market- financial fiscal retirement innovation abundance housing '
                                          'solvency mobility|value for money|purchasing power|public goods|keeping what they earn',
     ('Economic prosperity means growth of the whole economy.',
      'Economic prosperity means what a typical household can afford.')),
    ('equality', 'Equality', 'equal equality inclusion access citizenship dignity respect|human rights',
     ('Equality means equal treatment under the law.',
      'Equality means equal chances at the start of life.',
      'Equality means smaller gaps in income and wealth.')),
    ('responsibility', 'Individual responsibility', 'responsib- self-reliance self-sufficiency thrift prudence temperance perseverance '
                                                    'discipline|promise keeping|keeping promises',
     ('Individual responsibility means that people bear the costs of their own choices.',
      'Individual responsibility means that people take care of those who depend on them.')),
    ('environment', 'Environmental protection', 'environment- planet nature conservation climate stewardship|care for creation|outdoor tradition',
     ('Environmental protection means preserving nature for its own sake.',
      'Environmental protection means keeping air, water and climate safe for people.')),
    ('health', 'Health and life', 'health life wellbeing well-being suffering',
     ('Protecting life means preventing the most deaths.',
      'Protecting life means never taking an innocent life, whatever the total.')),
    ('government', 'Honest and accountable government', 'accountab- representation transparency democra- governance corruption voice '
                                                        'voter voters election elections|rule of law|checks and balances|rule-based order|legal certainty',
     ('Accountable government means that voters can remove officials.',
      'Accountable government means that independent bodies can overrule officials.')),
    ('community', 'Family, faith and community', 'family families community belonging solidarity loyalty faith religious tradition- heritage '
                                                 'cohesion unity neighborliness home parental children child compassion continuity|national identity|care for the poor|welcoming the stranger|mutual aid',
     ('Community means loyalty to the people nearest to a person.',
      'Community means obligations to strangers as well as neighbors.')),
    ('truth', 'Truth and knowledge', 'truth accuracy knowledge learning education- educational honesty integrity clarity inquiry|reliable information|scientific progress',
     ('Respect for truth means saying what the evidence shows, whatever harm follows.',
      'Respect for truth means weighing the harm a true statement can do.')),
    ('achievement', 'Achievement and enjoyment', 'excellence achievement enjoyment creativity pride recognition craftsmanship variety '
                                                 'inspiration status prestige legacy winning exploration progress',
     ('Achievement means the best work, however few people make it.',
      'Achievement means the enjoyment a work gives to the most people.')),
]
OTHER = ('other', 'Anything else')
# The order the rules run in, most telling word first ("None (a positioning move, not a value)" names none of them): "Economic fairness" is about fairness, "Job security" and
# "Retirement security" are about a livelihood, and "Religious freedom" is about freedom.
FIRST = [('other', re.compile(r'^none\b', re.I)),
         ('prosperity', re.compile(r'\b(?:economic|job|jobs|retirement|financial|food|earned) security\b|\baccess to (?:capital|talent)\b', re.I)),
         ('security', re.compile(r'\bnational survival\b', re.I)),
         ('health', re.compile(r'\bhealth\b|\b(?:access to|continuity of|dignity in) care\b|\bcare for mothers\b|^survival$', re.I)), ('community', re.compile(r'\b(?:family|parental)\b', re.I)),
         ('freedom', re.compile(r'\b(?:religious|economic|professional) (?:freedom|liberty)\b', re.I))]
ORDER = ('fairness', 'equality', 'environment', 'responsibility', 'government', 'freedom', 'health', 'prosperity', 'security', 'truth',
         'community', 'achievement')


def rule_words(words):
    """A rule's words as a reader would list them: single words, then phrases, a prefix shown with its hyphen."""
    return words.split('|')[0].split() + words.split('|')[1:]


def _matcher(words):
    parts = [re.escape(w[:-1]) + r'\w*' if w.endswith('-') else re.escape(w) for w in rule_words(words)]
    return re.compile(r'(?<![\w-])(?:' + '|'.join(parts) + r')(?![\w-])', re.I)


_RULES = FIRST + [(k, _matcher(next(v[2] for v in VALUES if v[0] == k))) for k in ORDER]
NAME = dict([(v[0], v[1]) for v in VALUES] + [OTHER])


def value_of(label):
    """The value an interest's own label is filed under. None when the interest names no value at all, which is not
    the same as naming one this list does not have."""
    t = (label or '').strip()
    if not t: return None
    return next((k for k, rx in _RULES if rx.search(t)), OTHER[0])


# ------------------------------------------------------------------------------------------------ one belief's file
SECTIONS = (('agree', 'reason', 1), ('disagree', 'reason', -1), ('for', 'finding', 1), ('against', 'finding', -1),
            ('pt', 'prediction', 1), ('pf', 'prediction', -1))
CONNECTIONS = (('down_for', 1, True), ('down_against', -1, True), ('up_for', 1, False), ('up_against', -1, False))
r9 = lambda v: round(float(v), 9) + 0.0


def _is(v): return isinstance(v, int) and not isinstance(v, bool) and v >= 1


def filed(sp):
    """A page's scored rows by the names Corpus.stats gives them."""
    return {'agree': sp['args']['agree'], 'disagree': sp['args']['disagree'], 'for': sp['evid']['for'], 'against': sp['evid']['against'],
            'pt': sp.get('pred_true', []), 'pf': sp.get('pred_false', [])}


def loose_key(parent, text):
    """The name a reader's answer is kept under for a reason with no page of its own: the page it is listed on and its
    words, so the answer holds while the words do and is let go when they change."""
    return f'{parent}#{hashlib.sha1(text.strip().encode("utf-8")).hexdigest()[:10]}'


def node(c, pid):
    """One claim: its words, its own reading on the site, and the rows filed on it."""
    s, sp, key = c.stats(pid), c.specs[pid], c.key[pid]
    fw = s['factor_weights']
    rows = []
    for sec, what, side in SECTIONS:
        for d, r in zip(filed(sp)[sec], s['rows'][sec]):
            if not r['counted']: continue          # a claim listed twice on a side counts once, as it does in the Score
            strength = TALLY.finding_strength(c.specs.get(d.get('id'))) if what == 'finding' else 0.0
            own = _is(d.get('id')) and c.kind(d['id']) in ('belief', 'claim')
            text = c.rowtext(d)
            row = {'claim': c.key[d['id']] if _is(d.get('id')) else loose_key(key, text), 'side': side, 'what': what,
                   'truth': r9(TALLY.weighted_truth(r, fw)), 'linkage': r9(r['link']), 'importance': r9(r['imp']), 'uniqueness': r9(r['uniq']),
                   'strength': r9(strength),
                   'force': r9(r['link'] ** fw['linkage'] * r['imp'] ** fw['importance'] * r['uniq'] ** fw['uniqueness'] * (1.0 + strength))}
            if not own: row['text'] = text         # no page to look the words up on
            if str(d.get('source') or '').strip(): row['source'] = str(d['source']).strip()
            rows.append(row)
    oc = s.get('outcome')
    out = {'text': c.standalone(pid), 'kind': c.kind(pid), 'truth': r9(s['truth']), 'score': r9(s['score']), 'rows': rows}
    if c.kind(pid) in ('belief', 'claim'):
        out['validity'], out['verification'] = r9(s['validity']), r9(s['verification'])
    if oc and oc['up'] + oc['down'] > 0:           # what a recorded outcome settled, which the Score counts first
        out['rest'], out['settled'] = r9(oc['rest']), r9(oc['up'] - oc['down'])
    v = getattr(c, 'votes', {}).get(key)
    if v: out['votes'] = [v['agree'], v['disagree']]
    return out


def beneath(c, pid):
    """The page and every claim beneath it that a Score reads, each once, the page first."""
    seen, stack = [], [pid]
    while stack:
        p = stack.pop(0)
        if p in seen or c.kind(p) not in ('belief', 'claim'): continue
        seen.append(p)
        stack += [d['id'] for ds in filed(c.specs[p]).values() for d in ds if _is(d.get('id')) and d['id'] in c.specs]
    return seen


def connections(c):
    """Every connection from one belief to a conclusion, read off both ends: (belief, conclusion) -> its side and its
    linkage page. A pair written down on both pages is one connection, and the end that names a linkage page is the one
    kept. A claim already listed among a conclusion's reasons is not a second connection to it."""
    if getattr(c, '_connections', None) is not None: return c._connections
    out = {}
    for pid in sorted(c.beliefs):
        for part, side, down in CONNECTIONS:
            for d in c.specs[pid].get(part, []):
                q = d.get('id')
                if not _is(q) or q not in c.beliefs or q == pid: continue
                pair = (pid, q) if down else (q, pid)
                listed = {x.get('id') for ds in filed(c.specs[pair[1]]).values() for x in ds}
                if pair[0] in listed: continue
                link = d.get('link') if _is(d.get('link')) else None
                if pair not in out or (link and not out[pair][1]): out[pair] = (side, link)
    c._connections = out
    return out


def _connection(c, other, side, link):
    f = c.link_shown(link)
    return {'claim': c.key[other], 'text': c.standalone(other), 'side': side, 'linkage': r9(f),
            'linkage_page': c.key[link] if link else None, 'importance': r9(DEFIMP), 'force': r9(f * DEFIMP)}


def outcomes(c, pid):
    """The belief's costs and benefits. What each is counted in rides along to be shown and is never added up, because
    the rows are in units that do not convert into each other (views.py)."""
    s, sp, out = c.stats(pid), c.specs[pid], []
    for side, rows in ((1, s['cba']['ben']), (-1, s['cba']['cos'])):
        for d, t, *_ in rows:
            who = d.get('who') if _is(d.get('who')) and d['who'] in c.specs else None
            label = (c.specs[who].get('value') or '').strip() if who else ''
            text = c.rowtext(d)
            out.append({'claim': c.key[d['id']] if _is(d.get('id')) else loose_key(c.key[pid], text), 'text': text, 'side': side, 'truth': r9(t),
                        'interest': None if not who else {'page': c.key[who], 'text': c.standalone(who)},
                        'validity': r9(c.truth(who)) if who else r9(UNARG), 'value': value_of(label), 'label': label,
                        'size': ' '.join(x for x in (_figure(d.get('magnitude')), (d.get('category') or '').strip()) if x)})
    return out


def _figure(v):
    return f'{v:,.10g}' if isinstance(v, (int, float)) and not isinstance(v, bool) else ''


def belief_file(c, pid, rev=None):
    """Everything personal.js needs to work out one conclusion."""
    con = connections(c)
    before = [(a, s, l) for (a, b), (s, l) in sorted(con.items()) if b == pid]
    after = [(b, s, l) for (a, b), (s, l) in sorted(con.items()) if a == pid]
    pages = list(dict.fromkeys(beneath(c, pid) + [p for a, _, _ in before for p in beneath(c, a)]))
    return {'version': VERSION, 'rule': RULE, 'built_from': rev, 'conclusion': c.key[pid], 'score': r9(c.score(pid)),
            'nodes': {c.key[p]: node(c, p) for p in pages},
            'outcomes': outcomes(c, pid),
            'from': [_connection(c, a, s, l) for a, s, l in before],
            'leads': [_connection(c, b, s, l) for b, s, l in after],
            'on': {k: v for k, v in ((c.key[p], elsewhere(c, p, pid)) for p in pages) if v}}


def elsewhere(c, page, pid):
    """The other beliefs a claim also counts toward, so one answer can be followed to every conclusion it reaches."""
    if getattr(c, '_mine_on', None) is None:
        on, con = {}, connections(c)
        for b in sorted(c.beliefs):
            for p in dict.fromkeys(beneath(c, b) + [a for a, q in con if q == b]): on.setdefault(p, []).append(b)
        c._mine_on = on
    return [c.key[b] for b in c._mine_on.get(page, []) if b != pid]


def index(c, rev=None):
    """Every belief a reader can open, for the box that finds one: its key, its words, and its Score as its page shows it."""
    return {'version': VERSION, 'rule': RULE, 'built_from': rev,
            'values': [{'key': v[0], 'name': v[1]} for v in VALUES] + [{'key': OTHER[0], 'name': OTHER[1]}],
            'beliefs': [{'key': c.key[b], 'text': c.standalone(b), 'score': r9(c.score(b))} for b in sorted(c.beliefs)]}
