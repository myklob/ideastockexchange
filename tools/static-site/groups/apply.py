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
is left as it is: the tables only grow, and nothing argued is deleted. The one exception is a group filed before its
page was read: its edits file says after which round it was filed, and the rounds written later are put into its
published sentences where they stand (restate_edits), each page keeping its address and each row its place.

Before a group is filed, the wording edits in edits/<key>.json that a third reader let stand are applied to a copy of
what was found (apply_edits); found/<key>.json itself is never changed, so the research stays as it was written.

usage: python3 apply.py --today YYYY-MM-DD [--only key,key] [--content DIR] [--found DIR] [--waves DIR] [--audit FILE] [--edits DIR] [--report FILE] [--dry]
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
# A need is common ground only when its tie says so: the tie is the claim Drives scores, so a tie that claims a gap
# ("a larger share of ...") files the need with the group's distinctive needs, whatever the researcher flagged.
SAME = re.compile(r"\b(?:about|roughly|nearly|almost) (?:the same|as (?:many|much|likely|often))\b|\bequally\b|\bsimilar (?:shares?|rates?)\b|"
                  r"\bas (?:many|much|likely|often) as\b|\bno (?:more|less) (?:likely )?than\b|\bthe same (?:rate|share|level|proportion)\b", re.I)
# A tie can be true and still not bear on its need (who favors the group, an age profile for a pension need). Three
# readers judged every tie for that (audit.json). A tie at least two of them found unfit is filed all the same, since
# nothing filed is ever taken down, but its row is marked with the fault and a reader's reason, and the group page
# shows its Drives and Interest score as not shown and lists the need last.
FAULTS = ('backwards', 'against', 'elsewhere', 'internal', 'no_comparison', 'institutional', 'circular')


# the readers' instructions give "an age profile offered for a pension need" as an example of a tie about something
# else, and a reader sometimes repeats it; on the page that reads as if the group's need were a pension
ECHO = re.compile(r'pension need|age-for-pension', re.I)
ECHO_CLAUSE = re.compile(r',? (?:which is |much )?like (?:offering )?an age profile (?:offered )?for a pension need')


def first_why(v):
    """The reason unfit_mark gave until December 2026: the first reader's who named the fault."""
    return next((w for f, w in zip(v.get('votes') or [], v.get('why') or []) if f == v.get('fault') and clean(w)), '')


def unfit_mark(v):
    """The marks an audited tie leaves on its need's row: the fault most readers named and a reason given for it, the
    first that does not repeat the readers' own instructions, or else the first with that example taken out."""
    if not v or not v.get('unfit') or v.get('fault') not in FAULTS: return {}
    whys = [w for f, w in zip(v.get('votes') or [], v.get('why') or []) if f == v['fault'] and clean(w)]
    why = next((w for w in whys if not ECHO.search(w)), ECHO_CLAUSE.sub('', whys[0]) if whys else '')
    return {'unfit': v['fault'], 'unfit_why': cap(why)}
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
    s = impersonal(clean(s))
    return s[:1].upper() + s[1:] if s else s


# Who rejects a story and who weighs an argument less are asked of every entry, and a researcher who found nobody says so.
# An answer every part of which says only that is no answer: none is filed, and the page has no such line (the owner,
# December 2026: "Just hide fields that don't have findings yet."). One that names somebody or gives a figure is filed whole,
# and one that is not filed is listed in the report, so a true answer cannot go missing without a word.
ASKERS = (r"(?:(?:(?:the|this|that|a) )?(?:[\w.'’&-]+ ){0,6}(?:sources?|questions?|surveys?|polls?|stud(?:y|ies)|reports?)(?: read(?: here)?| opened)?"
          r'|Pew|Gallup|KFF|PRRI|YouGov|Cato|AP-NORC)')
NOT_FOUND = re.compile(r'^(?!no labels\b)(?:no|not|none|nobody)\b.*\b(?:found|shown|documented|known|measured|asked|read|published|opened|reported|on (?:the )?record)\b'
                       rf'|^{ASKERS}\b[^,;]*\b(?:no figure|not asked|(?:did|do|does) not (?:ask|say|show|report))\b'
                       rf'|^{ASKERS} asked only [^,;]*, so no\b[^,;]*$'
                       r'|^(?:no (?:group|one)|nobody|none|n/?a|(?:it is )?(?:unknown|unclear|not (?:known|clear|stated|given)))(?: who\b[^,;]*)?$', re.I)
# a figure, or a word that turns the sentence to somebody after all: a part with either one says more than that nobody was found
SAYS_MORE = re.compile(r'\d\s*(?:%|percent\b|per cent\b)|\b(?:\d+|one|two|three|four) (?:in|of|out of) (?:every )?(?:\d|two\b|three\b|four\b|five\b|ten\b)'
                       r'|\b(?:but|except|though|although|while|whereas|however|besides|other than|apart from)\b', re.I)


def answered(s):
    s = cap(s)
    parts = [p.strip().rstrip('.') for p in re.split(r'[;:]\s+|\.\s+(?=[A-Z])', s) if p.strip()]
    return '' if parts and all(NOT_FOUND.search(p) and not SAYS_MORE.search(p) for p in parts) else s


def conflict(name):
    n = clean(name).lower().rstrip('.')
    for c in CONFLICTS:
        if n == c.lower() or (n and c.lower().startswith(n)) or (n and n.startswith(c.lower().split(' (')[0])): return cap(c)
    return cap(name)


def cell(v): return K._cell(clean(v))


def extra(d): return IT.fmt_extra({k: cell(v) for k, v in d.items() if str(v or '').strip()})


def more_than(short, how):
    """What the researcher's account of the comparison adds to the line under the title, as whole sentences: its
    first sentence is left out when it only names the group the title line names (readers found it repeated there,
    as a fragment, on every page), and a first sentence that names more is made a sentence of its own."""
    if not how or how == short: return ''
    # a sentence ends at a full stop after a small letter, a figure or a name in capitals ("LGBTQ."), never inside
    # "U.S."
    m = re.match(r'(.*?(?:[a-z0-9)%]|[A-Z]{2,})\.)\s+(?=[A-Z])', how)
    first, rest = (m.group(1), how[m.end():]) if m else (how, '')
    hedge = {'where', 'source', 'sources', 'allows', 'allow', 'it', 'them', 'gives', 'give', 'reports', 'splits', 'split', 'otherwise'}
    words = lambda t: set(re.findall(r"[a-z0-9]+", (t or '').lower())) - FILLER - hedge
    w = words(re.sub(r'(?i)^compared with\s+', '', first))
    if w and len(w & words(short)) >= 0.6 * len(w): first = ''
    elif not first.lower().startswith(('the comparison', 'figures', 'where', 'most', 'each', 'every')):
        first = re.sub(r'(?i)^compared with\s+', '', first)
        # a common noun that opened the researcher's sentence is not capitalised in the middle of this one, and a
        # fragment ends as a sentence
        from render_site import lower_lead
        first = 'Figures on this page compare the group with ' + lower_lead(first)
        if not first.endswith(('.', '?', '!')): first += '.'
    return ' '.join(x for x in (first, rest) if x)


def source_of(ev, corrected_host=False):
    """The source in words: who published it, what it is called and the year, or the address's host when the second
    reader found the finding somewhere other than where the researcher said."""
    if corrected_host: return host(ev.get('url') or '')
    pub, title, year = clean(ev.get('publisher')), clean(ev.get('source_title')), clean(ev.get('year'))
    words = ', '.join(x for x in (pub, title) if x) or host(ev.get('url') or '')
    # a year the researcher could not find is said plainly, not as a note about the field
    if re.fullmatch(r'(?i)(?:not stated|n\.?\s?d\.?|unknown|no date|undated)', year or ''): year = 'undated'
    return f'{words} ({year})' if year and year not in words else words


def judged(verdicts, iid, ev):
    """The item as the second reader left it, or None when it was not confirmed. A correction replaces the words,
    the readings, the address and the quotation with what the source says."""
    v = verdicts.get(iid)
    if not v or v.get('verdict') not in GOOD or not ev or ev.get('_drop'): return None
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


# the researcher's notes on the record are written in the first person; a page is not
IMPERSONAL = [(r"\bI (?:found|opened) no ((?:[\w'-]+ ){0,3}?[\w'-]+?)(?=(?: that| which| on| for| about| in| to| from| with| of| \w+ing)\b|[,.;:)]|$)", r'no \1 was found'), (r'\breached us through (\w+)', r'is known only through \1'),
              (r'\b(\w+) I (?:opened|checked|consulted)\b', r'\1 consulted'), (r'\bI read the ([^.]*?) only through\b', r'the \1 was read only through')]


FIRST_PERSON = re.compile(r"\b(?:I|I'm|I've|we|We|our|Our|me|my)\b|(?<!\.)\bus\b")


QUOTED = re.compile(r"""(?:(?<=\s)|^)['"“‘][^'"”’]+['"”’](?=[\s,.;:!?)]|$)""")


def speaks(text):
    """Whether a sentence speaks in the first person: words inside quotation marks are someone quoted, and a web
    address is not a sentence."""
    return bool(FIRST_PERSON.search(QUOTED.sub(' ', re.sub(r'https?://\S+', ' ', text or ''))))


def impersonal(text):
    """A researcher's note in the first person ("no source I opened", "I found no survey") put impersonally, with a
    capital where the rewording opens a sentence."""
    for a, b in IMPERSONAL:
        text = re.sub(a, lambda m, t=text, b=b: (lambda o: o[:1].upper() + o[1:] if t[:m.start()].rstrip()[-1:] in ('', '.', '!', '?') else o)(m.expand(b)), text)
    return text


THAN = re.compile(r"\b(?:than|as) (?:of |among |do |for |in )?(.+?)(?= (?:say|says|said|do|does|did|are|is|were|was|have|has|had|"
                  r"name|named|rank|ranked|report|reported|back|backed|support|supported|favor|favored|oppose|opposed|agree|"
                  r"agreed|live|lived|vote|voted|give|gave|feel|felt|worry|want|wanted|see|saw|call|called|approve|approved|"
                  r"own|use|used|attend|identify|hold|held|choose|chose|ride|walk|commute|rent|work|pay|expect|think|believe|"
                  r"view|rate|rated|cite|cited|prefer|preferred|consider|describe|list|listed|value|trust|fear|lack|face)\b|[,.;:]|$)")


def name_words(s): return set(re.findall(r"[\w'.]+", (s or '').lower().replace('-', '')))


def measured_by_tie(tie, cands):
    """Of the confirmed findings with a figure for the group and one for its comparison, the one whose comparison
    group is the one the tie names ("than of parents 50 and older"), so the Measured line and the tie under it compare
    the group with the same people; the first, where the tie names none or none matches better."""
    if not cands: return None
    m = THAN.search(tie or '')
    y = name_words(m.group(1)) if m else set()
    def near(e):
        x = name_words(e.get('comparison_group'))
        return len(x & y) / len(x | y) if x and y else 0
    best = max(cands, key=near)
    return best if near(best) > near(cands[0]) else cands[0]


FILLER = {'the', 'of', 'in', 'on', 'at', 'to', 'for', 'and', 'or', 'a', 'an', 'who', 'with', 'all', 'other'}


def read_as_first(gr, cr, cg):
    """How readings were written until December 2026, kept so a reading filed that way can be told from one a person
    has edited since (restate_reading)."""
    who = re.sub(r'\s*\([^)]*\)', '', cg or '').strip(' ,;')
    words = name_words(who) - FILLER
    named = not words or all(p.strip().lower() in cr.lower() for p in re.split(r';|,| and | or ', who) if p.strip()) \
        or len(words & name_words(cr)) >= 0.6 * len(words)
    if named: return f'{gr} against {cr}'
    flat = lambda t: re.sub(r' ?[(]([^)]*)[)]', r', \1', t)
    return f'{gr} against {flat(cr)} ({flat(cg)})'


ABOUT = r'(?:(?:about|around|nearly|roughly|almost|approximately|over|under|just|only|more than|less than|fewer than|at least) )?'
FIGURE = re.compile(rf'^{ABOUT}[$]?\d', re.I)
SHARE = re.compile(rf'^{ABOUT}\d[\d,.]*(%| percent| in \d+| out of \d+)$', re.I)
FRACTION = re.compile(rf'^{ABOUT}(?:half|(?:a|one|two)[- ]thirds?|(?:a|one|three)[- ]quarters?|(?:a|one|two|three|four)[- ]fifths?)$', re.I)
SHARE_NOTE = re.compile(rf'^({ABOUT}\d[\d,.]*(?:%| percent))( \([^()]*\))$', re.I)
# a word that names who is counted, not what they answered, so two readings ending in it share no answer
WHO_WORDS = {'adults', 'people', 'voters', 'workers', 'members', 'owners', 'parents', 'women', 'men', 'households',
             'residents', 'children', 'americans', 'citizens', 'immigrants', 'renters', 'homeowners', 'veterans', 'teens',
             'students', 'employees', 'families', 'respondents', 'population', 'public', 'in', 'out', 'of', 'percent'}


def shared_answer(gr, cr):
    """The words two readings end in alike when they are the answer both figures count ("favor a ban", "very
    important"), with what is left of each; None where they share no answer, or where a reading gives more than one
    figure ("51% cost too many jobs, 46% worth the cost"), whose last answer is not what its first figure counts. The
    comparison's side must be a bare share once the answer is taken off, so a unit ("$30.2 million") or a second
    population ("62% of rail riders") is never read as an answer."""
    g, c = gr.split(), cr.split()
    n = 0
    while n < min(len(g), len(c)) - 1 and g[-1 - n].lower().strip(',.') == c[-1 - n].lower().strip(',.'): n += 1
    if not n: return None
    said = g[len(g) - n:]
    mine, theirs = ' '.join(g[:len(g) - n]).rstrip(' ,'), ' '.join(c[:len(c) - n]).rstrip(' ,')
    first = said[0]
    if (not re.search(r'[A-Za-z]', ' '.join(said)) or first[:1].isupper() or first[:1].isdigit()
            or first.lower().strip(',.') in WHO_WORDS or not (FIGURE.match(mine) and SHARE.match(theirs))
            or re.search(r'[;,]', mine + theirs)):
        return None
    return ' '.join(said), mine, theirs


def read_as(gr, cr, cg, note_first=False):
    """A typed reading: the group's figure against the comparison's, naming the comparison group only where the
    figure does not already name most of it. Where both figures end in the same answer ("43% of gun owners favor a
    ban", "77% favor a ban") the answer is said once, first; a bare share is a share of the comparison group ("against
    49% of U.S. adults", "against about 8 in 10 U.S. adults"). A sample size or a note in brackets is not who the
    comparison is, so it does not count toward the name; it stays as a caveat, and brackets are never set inside
    brackets. A comparison figure with a note of its own names its group inside the one bracket, before the note
    ("84% approve (U.S. adults; non-MAGA Republicans 75%)"): put after the note, the name read as the note's group.
    note_first gives the form filed until then (restate_reading)."""
    from render_site import lower_lead
    who = re.sub(r'\s*\([^)]*\)', '', cg or '').strip(' ,;')
    flat = lambda t: re.sub(r' ?[(]([^)]*)[)]', r', \1', t)
    words = name_words(who) - FILLER
    # a word of the name counts as said where the figure has it or a longer form of it ("nonunion", "nonunionized")
    said_in = lambda w, ws: any(x == w or (min(len(x), len(w)) >= 4 and (x.startswith(w) or w.startswith(x))) for x in ws)
    named = lambda t: not words or all(p.strip().lower() in t.lower() for p in re.split(r';|,| and | or ', who) if p.strip()) \
        or sum(said_in(w, name_words(t)) for w in words) >= 0.6 * len(words)

    def theirs(t):
        m = SHARE.match(t)
        if m: return f'{t} {"of " if m.group(1) in ("%", " percent") else ""}{lower_lead(flat(cg))}'
        # a share with a note in brackets ("86% (67% same, 19% more)", "about 40% (16 points lower)") names whose
        # share it is before the note, as the group's figure keeps its own note in brackets
        b = SHARE_NOTE.match(t)
        if b and not named(t): return f'{b.group(1)} of {lower_lead(flat(cg))}{b.group(2)}'
        # a share in words ("about two-thirds") is a share of the comparison group, as a share in figures is
        if FRACTION.match(t): return f'{t} of {lower_lead(flat(cg))}'
        if named(t): return t
        n = re.match(r'^([^()]*?) \(([^()]*)\)$', t)
        if n and not note_first: return f'{n.group(1)} ({lower_lead(flat(cg))}; {n.group(2)})'
        return f'{flat(t)} ({lower_lead(flat(cg))})'
    both = shared_answer(gr, cr) if who else None
    if both:
        said, mine, other = both
        return f'{said[:1].upper()}{said[1:]}: {lower_lead(mine)} against {lower_lead(theirs(other))}'
    return f'{gr} against {theirs(cr)}'


def alike(a, b):
    """Whether two names for a group mostly repeat each other: most of their words are shared ("MAGA supporters" and
    "MAGA movement supporters"), or one is the other with a word or two added ("transit-dependent riders in Denver").
    Hyphens are ignored, so "child-free" and "childfree" are one word."""
    x, y = (set(re.findall(r"[\w'.]+", s.lower().replace('-', ''))) for s in (a, b))
    if not (x and y): return False
    small, big = sorted((x, y), key=len)
    return len(x & y) / len(x | y) >= 0.6 or (len(small) >= 2 and small <= big and len(big - small) <= 2)


# A reader went over each new group's page before it was filed (review.js), a second reader kept the faults that
# were real, an editor rewrote the research's words to fix them and a third reader tried to break each rewrite
# (edit.js). The rewrites that survived are edits/<key>.json, applied to a copy of the research before it is filed.
# An edit names where it applies and the words it found there; one whose words are no longer there is refused, so
# an edit can never land on a sentence it was not written for. A drop marks an entry and never removes it, because
# the second reader's verdicts and the tie audit name entries by their place in the list; a whole need is never
# dropped. A group already filed takes no edits: what is published is argued, not rewritten.
STEP = re.compile(r'([A-Za-z_]+)|\[(\d+)\]')
MAIN = ('need', 'tie_claim', 'story', 'premise', 'conclusion', 'did', 'split', 'point', 'finding')


def same_words(a, b): return ' '.join(str(a or '').split()) == ' '.join(str(b or '').split())


def apply_edits(found, edits):
    """A copy of the group's file with the edits applied, the edits applied and the ones refused with the reason."""
    out = json.loads(json.dumps(found))
    done, refused = [], []
    for ed in edits or []:
        path, action, frm = str(ed.get('path') or ''), ed.get('action'), ed.get('from')
        steps = [int(i) if i else k for k, i in STEP.findall(path)]
        no = lambda why: refused.append(dict(ed, refused=why))
        if not steps or steps[0] not in ('research', 'verdicts') or ''.join(f'[{s}]' if isinstance(s, int) else f'.{s}' for s in steps).lstrip('.') != path:
            no('no such place'); continue
        if steps[0] == 'verdicts':
            # the second reader's own sentences (a corrected item, an objection to a tie) can be reworded; a confirmed
            # item shows the researcher's words, which are edited in the research
            items = (out.get('verdicts') or {}).get('items') or []
            item = items[steps[2]] if len(steps) == 4 and steps[1] == 'items' and isinstance(steps[2], int) and steps[2] < len(items) else None
            own = (item or {}).get('verdict') == 'corrected' or (len(steps) == 4 and steps[1] == 'ties' and steps[3] == 'objection')
            if action != 'reword' or not own:
                no("a confirmed item shows the researcher's words, and a verdict is never dropped: edit the research"); continue
        at, ok = out, True
        for s in steps[:-1]:
            nxt = at[s] if isinstance(s, int) and isinstance(at, list) and s < len(at) else at.get(s) if isinstance(s, str) and isinstance(at, dict) else None
            if nxt is None: ok = False; break
            at = nxt
        last = steps[-1]
        if not ok or (isinstance(last, int) and not (isinstance(at, list) and last < len(at))) or (isinstance(last, str) and not (isinstance(at, dict) and last in at)):
            no('no such place'); continue
        cur = at[last]
        if action == 'reword' and isinstance(cur, dict):
            # an entry named whole stands for its sentence, as a drop's does, when exactly one of its sentences is the words
            hit = [k for k in MAIN if isinstance(cur.get(k), str) and same_words(cur.get(k), frm)]
            if len(hit) == 1: at, last, cur = cur, hit[0], cur[hit[0]]
        if action == 'reword':
            if not isinstance(cur, str): no('only a sentence can be reworded'); continue
            if not same_words(cur, frm): no('the words are no longer there'); continue
            if not clean(ed.get('to')): no('a reword with no new words'); continue
            at[last] = ed['to']
        elif action == 'drop':
            if steps[:2] == ['research', 'needs'] and len(steps) == 3: no('a whole need is never dropped'); continue
            if isinstance(cur, dict):
                if not any(same_words(cur.get(k), frm) for k in MAIN if isinstance(cur.get(k), str)): no('the words are no longer there'); continue
                cur['_drop'] = clean(ed.get('why')) or 'dropped in review'
            elif isinstance(cur, str):
                if not same_words(cur, frm): no('the words are no longer there'); continue
                at[last] = ''
            else: no('nothing there to drop'); continue
        elif action == 'unlink':
            # a record entry's Fits and Cuts against lines are need numbers, not words: one that is wrong is taken off
            # the line and the entry kept, where a drop would lose a true record of what the group did
            if not (len(steps) == 4 and steps[:2] == ['research', 'record'] and steps[3] in ('predicts', 'contradicts') and isinstance(cur, list)):
                no('only a need number on a record entry can be unlinked'); continue
            k = int(str(frm).strip()) if str(frm).strip().isdigit() else None
            if k not in cur: no('that need is not on the line'); continue
            cur.remove(k)
        else: no('no such action'); continue
        done.append(ed)
    return out, done, refused


def after_need(text):
    """What an interest asks for: the words after its first "want" or "wants" (or "need", the verb the first groups
    were researched in, which their keys still carry)."""
    m = re.search(r'\b(?:wants?|needs?)\b\s*(.*)', text)
    return m.group(1) if m else text


def bad_words(text):
    """Why a sentence cannot be a page of its own, or None."""
    if not text: return 'empty'
    if BANNED.search(text): return 'an engine word'
    if speaks(text): return 'it speaks in the first person, and a claim is read where nobody is speaking'
    return S.why(text)


class Filer:
    def __init__(self, tables, today, lenient=False):
        """lenient holds nothing back, for a trial filing that only has to say what each sentence would be."""
        self.t, self.today, self.lenient = tables, today, lenient
        self.pages, self.edges, self.groups = [], [], []
        self.asked = []
        self.report = {}
        self.text_key = {clean(p.get('text')): p['key'] for p in tables.pages if p.get('text')}

    def bad(self, text): return None if self.lenient else bad_words(text)

    def page(self, text, kind='claim', key_text=None, **fields):
        """The page for a sentence: an existing page with the same words and kind, or a new one, whose address is made
        from key_text where one is given (a need's address leads with the group's stem, not its full name)."""
        text = clean(text)
        wrote = {'text': text, **{k: clean(v) if isinstance(v, str) else v for k, v in fields.items() if v not in (None, '')}}
        same = self.text_key.get(text)
        if same and (self.t.by_key.get(same) or {}).get('kind', 'claim') == kind:
            self.asked.append((same, wrote)); return same, False
        key = self.t.new_key(key_text or text)
        pg = {'key': key, 'kind': kind, **wrote}
        self.pages.append(pg); self.t.by_key[key] = pg; self.text_key[text] = key
        self.asked.append((key, wrote))
        return key, True

    def row(self, **r):
        self.edges.append({k: v for k, v in r.items() if v not in (None, '')})

    def finding(self, tie, ev, side, rep):
        """A confirmed finding filed on the tie's page, for it (agree) or against it (disagree)."""
        text = cap(ev.get('finding'))
        why = self.bad(text)
        if why: rep['held'].append({'what': 'finding', 'text': text, 'why': why}); return False
        key, _ = self.page(text, parent=tie, etype=tier(ev.get('kind'), text, ev.get('url')))
        if any(e.get('page') == tie and e.get('claim') == key for e in self.edges): return True
        self.row(page=tie, section='evidence', side=side, claim=key, source=source_of(ev, ev.get('_moved')),
                 extra=extra({'url': ev.get('url'), 'checked': self.today}))
        return True

    def group(self, g, found, audit=None):
        key, r, vs = g['key'], found['research'], found.get('verdicts') or {}
        audit = audit or {}
        rep = self.report.setdefault(key, {'needs': 0, 'findings': 0, 'held': [], 'dropped': [], 'not_shown': [], 'not_common': [], 'unfit': [], 'rows': 0})
        verdicts = {v['id']: v for v in vs.get('items', []) if v.get('id')}
        ties = {t['need']: t for t in vs.get('ties', []) if isinstance(t.get('need'), int)}
        name, stem = g['name'], g.get('stem') or key
        # the other names are the wave file's list (the owner's word among them), then up to three the researcher
        # found; a note about a name is never a name
        also, seen = [], [name]
        for a in list(g.get('also') or []) + [x for x in (r.get('aka') or []) if not re.search(r'\bowner\b|\bmust not\b', str(x))][:3]:
            a = clean(a)
            if a and not any(alike(a, b) for b in seen): also.append(a); seen.append(a)
        # the line under the title names the comparison group; the researcher's account of which figures compare
        # with whom goes with the note on how well the record speaks for the group
        short = clean(g.get('compare') or g.get('comparison') or r.get('comparison'))
        # no paragraph written for the group is filed (ise_tables.RETIRED): its page is its scored entries
        row = {'key': key, 'name': name, 'also': '; '.join(also), 'compare': short}
        size = judged(verdicts, 'size', r.get('size_evidence'))
        if size:
            row.update(size=clean(r.get('size')) if size['_verdict'] == 'confirmed' else cap(size['finding']),
                       size_source=source_of(size, size['_moved']), size_url=size['url'])
        self.groups.append({k: v for k, v in row.items() if v})
        rep['first_person'] = [f for f, v in row.items() if not f.endswith('url') and speaks(v)]

        filed = {}
        for i, n in enumerate(r.get('needs') or []):
            need, tie_text = cap(n.get('need')), cap(n.get('tie_claim'))
            mark = unfit_mark(audit.get(str(i)))
            if mark: rep['unfit'].append({'need': need, 'tie': tie_text, 'fault': mark['unfit']})
            why = self.bad(need) or self.bad(tie_text)
            if why: rep['held'].append({'what': 'need', 'text': need, 'tie': tie_text, 'why': why}); continue
            for ev in [x for x in (n.get('evidence') or []) + (n.get('against') or []) if x.get('_drop')]:
                rep['dropped'].append({'what': 'finding', 'text': cap(ev.get('finding') or ev.get('point')), 'why': ev['_drop']})
            evid = [e for e in (judged(verdicts, f'n{i}.e{j}', ev) for j, ev in enumerate(n.get('evidence') or [])) if e]
            if not evid: rep['dropped'].append({'what': 'need', 'text': need, 'why': 'no finding confirmed'}); continue
            verdict = (ties.get(i) or {}).get('tie') or 'weak'
            nk, _ = self.page(need, 'interest', key_text=f'{stem} need {after_need(need)}', value=cap(n.get('value')), measured_by=cap(n.get('measured_by')))
            tk, _ = self.page(tie_text, key_text=f'{stem} tie {after_need(need)}')
            filed[i] = nk
            if verdict == 'not_shown':
                rep['not_shown'].append(tie_text)
            else:
                rep['findings'] += sum(self.finding(tk, ev, 'agree', rep) for ev in evid)
            for j, a in enumerate(n.get('against') or []):
                if a.get('_drop'): continue
                ev = judged(verdicts, f'n{i}.a{j}', {'finding': a.get('point'), 'url': a.get('url'), 'quote': a.get('quote'),
                                                     'source_title': a.get('source_title')})
                if ev: self.finding(tk, ev, 'disagree', rep)
            obj = cap((ties.get(i) or {}).get('objection'))
            if obj:
                ow = self.bad(obj)
                if ow: rep['held'].append({'what': 'objection', 'text': obj, 'why': ow})
                else:
                    url = str((ties.get(i) or {}).get('objection_url') or '').strip()
                    ok = url.startswith('http')
                    ck, _ = self.page(obj, parent=tk, etype=etype_of(url) if ok else None)
                    self.row(page=tk, section='argument', side='disagree', claim=ck, source=host(url) if ok else None,
                             extra=extra({'url': url if ok else '', 'checked': self.today if ok else ''}))
            shared = bool(n.get('shared_with_most')) and bool(SAME.search(tie_text))
            if n.get('shared_with_most') and not shared: rep['not_common'].append(tie_text)
            x = dict(mark, rung=n.get('rung') if n.get('rung') in RUNGS else '', shared='yes' if shared else '')
            x.update({
                 'confirm': cap(n.get('would_confirm')) if n.get('status') == 'likely' else '',
                 'why': cap(n.get('reasoning')) if n.get('status') == 'likely' else ''})
            both = measured_by_tie(tie_text, [e for e in evid if clean(e.get('group_reading')) and clean(e.get('comparison_reading'))])
            if both:
                cg = clean(both.get('comparison_group'))
                x.update(reading=read_as(clean(both['group_reading']), clean(both['comparison_reading']), cg),
                         reading_source=source_of(both, both['_moved']), reading_question=question_of(both))
            prev = clean(n.get('prevalence'))
            at = next((e for e in evid if prev and re.sub(r'[^\d.]', '', prev) and re.sub(r'[^\d.]', '', prev) in re.sub(r'[^\d.%]', ' ', clean(e.get('group_reading')))), None)
            if at and not both: x.update(prevalence=prev, prevalence_source=source_of(at, at['_moved']), prevalence_question=question_of(at))
            self.row(page=key, section='group_need', side='likely' if n.get('status') == 'likely' else 'current', claim=nk, drives=tk,
                     category=conflict(n.get('conflict')), text=cap(n.get('scenario')) if n.get('status') == 'likely' else None, extra=extra(x))
            rep['needs'] += 1

        def said(section, items, prefix, words, more=None, side=None):
            for i, it in enumerate(items or []):
                text = cap(it.get(words))
                if it.get('_drop'): rep['dropped'].append({'what': section, 'text': text, 'why': it['_drop']}); continue
                ev = judged(verdicts, f'{prefix}{i}', it.get('evidence'))
                if not ev or not text: rep['dropped'].append({'what': section, 'text': text, 'why': 'not confirmed'}); continue
                if not self.lenient and speaks(text): rep['held'].append({'what': section, 'text': text, 'why': bad_words(text)}); continue
                x = {'finding': cap(ev.get('finding')), 'url': ev['url'], 'checked': self.today}
                if more: x.update(more(it, ev))
                self.row(page=key, section=section, side=side(it) if side else None, text=text, source=source_of(ev, ev['_moved']), extra=extra(x))

        def who(field):
            def ask(it, ev):
                got = answered(it.get(field))
                if not got and clean(it.get(field)): rep['dropped'].append({'what': field, 'text': cap(it[field]), 'why': 'an answer that names nobody'})
                return {field: got}
            return ask
        said('group_story', r.get('stories'), 's', 'story', who('rejected_by'))
        said('group_premise', r.get('arguments'), 'a', 'premise', who('weighed_less_by'))

        def reading(it, ev):
            gr, cr, cg = clean(ev.get('group_reading')), clean(ev.get('comparison_reading')), clean(ev.get('comparison_group'))
            return {'reading': read_as(gr, cr, cg), 'reading_question': question_of(ev)} if gr and cr else {}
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
        mine = [e for e in self.edges if e.get('page') == key]
        # a survey's question is the source's own words, shown in quotation marks, so it may say I or our
        said_by_page = lambda e: ' '.join([e.get('text') or ''] + [v for k, v in IT.parse_extra(e.get('extra')).items() if not k.endswith('_question')])
        rep['first_person'] += sorted({e['section'] for e in mine if speaks(said_by_page(e))})


def mark_misfits(edges, key, entries):
    """Mark the entries two page readers found filed under the wrong heading (misfit.json: a story the group is not
    shown to tell, a division that is about people outside the group). The entry keeps its place in the tables, since
    nothing filed is taken down; the group page lists it last under its heading with the reason. `entries` are
    {section, opens, why}: the row is the one in that section whose words open that way. Returns how many rows changed."""
    n = 0
    for m in entries:
        for e in edges:
            if e.get('page') == key and e.get('section') == m['section'] and clean(e.get('text')).startswith(m['opens']):
                x = IT.parse_extra(e.get('extra'))
                if clean(x.get('misfit')).replace('%7C', '|') != clean(m['why']):
                    x['misfit'] = cell(m['why']); e['extra'] = IT.fmt_extra(x); n += 1
    return n


def mark_filed(tables, key, found, audit):
    """Mark the rows of a group filed before its ties were audited: the need's row takes the same marks a new filing
    gives it, and nothing else on the row or anywhere else changes. Returns how many rows were marked."""
    text_of = {p['key']: clean(p.get('text')) for p in tables.pages}
    needs = (found.get('research') or {}).get('needs') or []
    n = 0
    for i, v in audit.items():
        mark = unfit_mark(v)
        if not mark or not i.isdigit() or int(i) >= len(needs): continue
        want = cap(needs[int(i)].get('need'))
        for e in tables.edges:
            if e.get('page') == key and e.get('section') == 'group_need' and text_of.get(e.get('claim')) == want:
                x = IT.parse_extra(e.get('extra'))
                if x.get('unfit'):
                    # a reason marked by the earlier rule, word for word, takes the reason the rule gives now
                    if clean(x.get('unfit_why')).replace('%7C', '|') == cap(first_why(v)) != mark['unfit_why']:
                        x['unfit_why'] = cell(mark['unfit_why']); e['extra'] = IT.fmt_extra(x); n += 1
                    continue
                x.update({k: cell(v) for k, v in mark.items()})
                e['extra'] = IT.fmt_extra(x); n += 1
    return n


def question_of(ev):
    """What a figure answers, as the source words it, without a researcher's note on the table it came from."""
    return re.sub(r'\s*\((?:columns?|rows?|table|crosstabs?)\b[^)]*\)', '', clean(ev.get('question'))).strip()


def filed_findings(tables, key, found):
    """Each need and conclusion filed for a group, with the confirmed findings of the research it was filed from."""
    r, vs = found.get('research') or {}, found.get('verdicts') or {}
    verdicts = {v['id']: v for v in vs.get('items', []) if v.get('id')}
    text_of = {p['key']: clean(p.get('text')) for p in tables.pages}
    cands = {}
    for i, nd in enumerate(r.get('needs') or []):
        cands[('group_need', cap(nd.get('need')))] = [e for e in (judged(verdicts, f'n{i}.e{j}', ev) for j, ev in enumerate(nd.get('evidence') or [])) if e]
    for i, it in enumerate(r.get('conclusions') or []):
        ev = judged(verdicts, f'c{i}', it.get('evidence'))
        if ev: cands[('group_conclusion', cap(it.get('conclusion')))] = [ev]
    for e in tables.edges:
        if e.get('page') != key or e.get('section') not in ('group_need', 'group_conclusion'): continue
        evs = cands.get((e['section'], text_of.get(e.get('claim')) if e['section'] == 'group_need' else clean(e.get('text'))))
        if evs: yield e, evs


def restate_reading(tables, key, found):
    """Restate the typed figures of a group filed before a reading said a shared answer once and a bare share as a
    share of its comparison group, or before a comparison figure with a note named its group ahead of the note. Only a
    reading that is word for word what an earlier form (read_as_first, read_as with note_first) wrote from one of the
    row's findings is restated, so a reading anyone has edited since is left alone. Returns how many rows changed."""
    n = 0
    for e, evs in filed_findings(tables, key, found):
        x = IT.parse_extra(e.get('extra'))
        t = clean(x.get('reading')).replace('%7C', '|')
        if not t: continue
        for ev in evs:
            gr, cr, cg = clean(ev.get('group_reading')), clean(ev.get('comparison_reading')), clean(ev.get('comparison_group'))
            if not (gr and cr) or t not in (read_as_first(gr, cr, cg), read_as(gr, cr, cg, note_first=True)): continue
            new = read_as(gr, cr, cg)
            if new != t:
                x['reading'] = cell(new); e['extra'] = IT.fmt_extra(x); n += 1
            break
    return n


def ask_filed(tables, key, found):
    """Give the typed figures of a group filed before its readings carried their question the question each answers,
    from the finding whose two figures the reading shows (or, for a share of the group, whose figure it shows). Only
    that one field is added; a row that already has it, or whose figure no confirmed finding gives, is left alone.
    Returns how many rows took a question."""
    n = 0
    for e, evs in filed_findings(tables, key, found):
        x = IT.parse_extra(e.get('extra'))
        got = False
        for col, ask, shows in (('reading', 'reading_question', lambda ev, t: clean(ev.get('group_reading')) in t and clean(ev.get('comparison_reading')) in t),
                                ('prevalence', 'prevalence_question', lambda ev, t: re.sub(r'[^\d.]', '', t) and re.sub(r'[^\d.]', '', t) in re.sub(r'[^\d.%]', ' ', clean(ev.get('group_reading'))))):
            t = clean(x.get(col)).replace('%7C', '|')
            if not t or x.get(ask): continue
            # of two findings whose figures the row shows, the one whose words it shows more of is the one it came from
            ev = max((ev for ev in evs if clean(ev.get('group_reading')) and shows(ev, t)), default=None,
                     key=lambda ev: len(clean(ev.get('group_reading'))) + len(clean(ev.get('comparison_reading'))))
            if ev and question_of(ev): x[ask] = cell(question_of(ev)); got = True
        if got: e['extra'] = IT.fmt_extra(x); n += 1
    return n


# Seven groups were filed (2026-12-19) before a reader went over any group page. Their edits are written later and
# marked so: the edits file says after which round the group was filed ("filed_after_round"), and a later round is
# put into the published sentences where they stand. Nothing published is taken down and no row moves, because the
# fact-check record names rows by their place, so a drop is refused and every page keeps its address. The filer is
# run twice in trial, on the research as filed and as edited, holding nothing back so that both trials file the same
# entries in the same order; each sentence and figure that differs between them is restated, and only where the
# published words are still word for word what the first trial writes, so nothing a person has changed since is lost.
PAGE_FIELDS = ('text', 'value', 'measured_by', 'etype', 'parent')
FIGURES = re.compile(r'\d[\d,.]*%?')
ROW_FIELDS = ('side', 'text', 'source', 'category')
KEY_FIELDS = ('page', 'claim', 'drives')


def trial(content, wave, found, audit, today):
    f = Filer(K.Tables(content), today, lenient=True)
    f.group(wave, found, audit)
    return f


def restate_edits(tables, content, key, wave, found, edits, filed_after, audit, today):
    """Restate a filed group's published sentences with the rounds of edits written after it was filed. Returns
    (sentences and figures changed, edits applied, edits refused, what could not be restated and why)."""
    later = [e for e in edits or [] if (e.get('round') or 1) > filed_after]
    was = apply_edits(found, [e for e in edits if (e.get('round') or 1) <= filed_after])[0]
    refused = [dict(e, refused='a group already filed keeps every entry, so a drop is not applied: reword it instead')
               for e in later if e.get('action') == 'drop']
    now, done, no = apply_edits(was, [e for e in later if e.get('action') != 'drop'])
    refused += no
    old, new = trial(content, wave, was, audit, today), trial(content, wave, now, audit, today)
    if len(old.asked) != len(new.asked) or len(old.edges) != len(new.edges) or len(old.groups) != len(new.groups):
        return 0, [], refused + [dict(e, refused='the edits would file the group in another shape') for e in done], []
    by = tables.by_key
    # a page is the published one either trial names: the first before it is restated, the second after (a rerun)
    pub = {}
    for (ok, _), (nk, _) in zip(old.asked, new.asked):
        k = ok if ok in by else nk if nk in by else None
        if k: pub.setdefault(ok, k); pub.setdefault(nk, k)
    mapped = lambda v: ';'.join(pub.get(x, x) for x in str(v).split(';')) if v else v

    def as_published(e):
        e = {f: (mapped(v) if f in KEY_FIELDS else v) for f, v in e.items()}
        x = IT.parse_extra(e.get('extra'))
        for k in ('fits', 'cuts'):
            if x.get(k): x[k] = mapped(x[k])
        return e, x
    ident = lambda e: (e.get('page'), e.get('section'), e.get('claim') or '', '' if e.get('claim') else clean(e.get('text')))
    index = {}
    for e in tables.edges: index.setdefault(ident(e), []).append(e)
    pairs = [(as_published(o), as_published(n)) for o, n in zip(old.edges, new.edges)]
    hits = [index.get(ident(o)) or index.get(ident(n)) or [] for (o, _), (n, _) in pairs]
    mine = {id(h[0]) for h in hits if len(h) == 1}
    elsewhere = {e.get(f) for e in tables.edges if id(e) not in mine for f in KEY_FIELDS if e.get(f)}
    changed, blocked = 0, []

    def put(cell, field, ov, nv, what):
        nonlocal changed
        ov, nv, now_ = ov or '', nv or '', cell.get(field) or ''
        if ov == nv or now_ == nv: return False
        if now_ != ov: blocked.append({'what': what, 'field': field, 'want': nv, 'why': 'the published words are not what the filing wrote'}); return False
        if nv: cell[field] = nv
        else: cell.pop(field, None)
        changed += 1
        return True

    for (ok, ow), (nk, nw) in zip(old.asked, new.asked):
        ok = pub.get(ok)
        p = by.get(ok)
        if p is None:
            if ow != nw: blocked.append({'what': ow.get('text'), 'field': 'text', 'want': nw.get('text'), 'why': 'no such page is published'})
            continue
        ow, nw = dict(ow, parent=mapped(ow.get('parent'))), dict(nw, parent=mapped(nw.get('parent')))
        for f in PAGE_FIELDS:
            if (ow.get(f) or '') == (nw.get(f) or ''): continue
            if f == 'text':
                if ok in elsewhere and (p.get('text') or '') != (nw.get('text') or ''):
                    blocked.append({'what': ow.get('text'), 'field': f, 'want': nw.get(f), 'why': 'another page lists it too'}); continue
                why = bad_words(nw.get(f))
                if why: blocked.append({'what': ow.get('text'), 'field': f, 'want': nw.get(f), 'why': why}); continue
            put(p, f, ow.get(f), nw.get(f), ow.get('text'))
    for ((o, ox), (n, nx)), h in zip(pairs, hits):
        if all((o.get(f) or '') == (n.get(f) or '') for f in ROW_FIELDS + KEY_FIELDS) and ox == nx and not (
                len(h) == 1 and ox.get('reading') and IT.parse_extra(h[0].get('extra')).get('reading') not in (None, ox['reading'])): continue
        if len(h) != 1:
            blocked.append({'what': o.get('text') or o.get('claim'), 'field': o.get('section'), 'want': n.get('text') or n.get('claim'),
                            'why': 'no one published row is the one the filing wrote'}); continue
        a = h[0]
        ax = IT.parse_extra(a.get('extra'))
        # a reading the filer wrote in an older form from the same research, with the same figures in the same order,
        # takes the form the filer writes now before any edit is put into it
        if ax.get('reading') and ox.get('reading') and ax['reading'] not in (ox['reading'], nx.get('reading')) \
                and FIGURES.findall(ax['reading']) == FIGURES.findall(ox['reading']):
            ax['reading'] = ox['reading']; a['extra'] = IT.fmt_extra(ax); changed += 1
        for f in ROW_FIELDS + KEY_FIELDS:
            if f == 'text' and (o.get(f) or '') != (n.get(f) or ''):
                why = bad_words(n.get(f)) if n.get('section') != 'group_gap' else None
                if why: blocked.append({'what': o.get(f), 'field': f, 'want': n.get(f), 'why': why}); continue
            put(a, f, o.get(f), n.get(f), o.get('text') or o.get('claim'))
        if any([put(ax, k, ox.get(k), nx.get(k), o.get('text') or o.get('claim')) for k in sorted(set(ox) | set(nx))]):
            a['extra'] = IT.fmt_extra(ax)
    g = next((g for g in tables.groups if g.get('key') == key), None)
    if g and old.groups and new.groups:
        for f in sorted(set(old.groups[0]) | set(new.groups[0])): put(g, f, old.groups[0].get(f), new.groups[0].get(f), key)
    return changed, done, refused, blocked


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
    audits = json.load(open(get('--audit', os.path.join(HERE, 'audit.json')))) if os.path.exists(get('--audit', os.path.join(HERE, 'audit.json'))) else {}
    misfits = json.load(open(get('--misfit', os.path.join(HERE, 'misfit.json')))) if os.path.exists(get('--misfit', os.path.join(HERE, 'misfit.json'))) else {}
    tables = K.Tables(content)
    have = {g['key'] for g in tables.groups}
    filer = Filer(tables, today)
    changed = False
    for f in sorted(glob.glob(os.path.join(get('--found', os.path.join(HERE, 'found')), '*.json'))):
        found = json.load(open(f))
        key = found['key']
        if only and key not in only: continue
        ef = os.path.join(get('--edits', os.path.join(HERE, 'edits')), key + '.json')
        if key in have:
            # a filed group's own rows take no edits, unless they were written after it was filed (restate_edits), but
            # what is read from its research to mark them is read as edited, so a question an editor dropped is not put back
            ed = json.load(open(ef)) if os.path.exists(ef) else {}
            edits, after = ed.get('edits') or [], ed.get('filed_after_round')
            said = ''
            if after is not None:
                audit = {i: v for i, v in (audits.get(key) or {}).items() if v.get('unfit')}
                n, done, refused, blocked = restate_edits(tables, content, key, waves[key], found, edits, after, audit, today)
                filer.report[key] = {'restated': n, 'edits': len(done), 'edits_refused': refused, 'not_restated': blocked}
                if n or done or refused or blocked:
                    said = (f'; {len(done)} later edits, and readings in an older form, restate {n} published sentences and figures'
                            + (f', {len(refused)} refused' if refused else '') + (f', {len(blocked)} not restated' if blocked else '') + ' (see the report)')
                changed |= bool(n)
                edits = [e for e in edits if (e.get('round') or 1) <= after or e.get('action') != 'drop']
            found = apply_edits(found, edits)[0]
            marked = mark_filed(tables, key, found, {i: v for i, v in (audits.get(key) or {}).items() if v.get('unfit')})
            asked = ask_filed(tables, key, found)
            reread = restate_reading(tables, key, found)
            print(f'{key}: already filed' + (said or ', left as it is') + (f'; {marked} unfit ties marked on its rows' if marked else '')
                  + (f'; {asked} typed figures given the question they answer' if asked else '')
                  + (f'; {reread} typed figures restated' if reread else '')); changed |= bool(marked or asked or reread)
            continue
        if not found.get('verdicts'): print(f'{key}: owed a second reader, not filed'); continue
        if key not in waves: print(f'{key}: in no wave file, not filed'); continue
        found, done, refused = apply_edits(found, json.load(open(ef)).get('edits') if os.path.exists(ef) else [])
        filer.group(waves[key], found, {i: v for i, v in (audits.get(key) or {}).items() if v.get('unfit')})
        rep = filer.report[key]
        rep.update(edits=len(done), edits_refused=refused)
        if done or refused: print(f'{key}: {len(done)} wording edits applied' + (f', {len(refused)} refused (see the report)' if refused else ''))
        print(f"{key}: {rep['needs']} needs, {rep['findings']} findings, {len(rep['not_shown'])} ties not shown, "
              f"{len(rep['held'])} held, {len(rep['dropped'])} dropped, {len(rep['not_common'])} flagged common whose tie claims a gap, {len(rep['unfit'])} unfit ties, {rep['rows']} group rows")
        if rep.get('first_person'): print(f"  {key}: first person left in {', '.join(rep['first_person'])}; reword it in IMPERSONAL")
    for key, entries in sorted(misfits.items()):
        if only and key not in only: continue
        n = mark_misfits(tables.edges + filer.edges, key, entries)
        if n: print(f'{key}: {n} entries marked as filed under a heading they may not belong under'); changed = True
    print(f'new pages {len(filer.pages)}, new rows {len(filer.edges)}, new groups {len(filer.groups)}')
    if get('--report'): json.dump(filer.report, open(get('--report'), 'w'), indent=1, ensure_ascii=False)
    if '--dry' in a or not (filer.groups or changed): return
    IT.write_csv(tables.pages + filer.pages, tables.edges + filer.edges, content, topics=tables.topics, groups=tables.groups + filer.groups)
    print('now run: python3 tools/static-site/sync_content.py --to-workbook, then --check '
          '(never sync_content.py with no flag: it overwrites the CSVs from the workbook)')


if __name__ == '__main__':
    main()
