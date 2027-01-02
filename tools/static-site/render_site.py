"""Render the ISE corpus as a static site: one HTML page per claim, scores computed at build time, every number a
link to the page it came from, breadcrumbs derived from parent links, one page per topic, and a home page that is a way in.

    python3 render_site.py ISE_Data_Entry.xlsx site/

Input is the data-entry workbook (two flat sheets). Output is a folder that works from any path: GitHub Pages, a
subfolder of ideastockexchange.org, or a local file. No JavaScript is required to read a page. Nothing typed is a
score: every number here is computed by score_reference.Model from the same tables the workbook is built from.
"""
import collections, html, json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ise_tables import read_source, read_topics, read_groups, tables_to_specs, entry_keys, is_page, topic_rows, group_rows
import ise_tables as IT
from score_reference import Model, normalize
from build_pages import CONSTS, WIKI
from build_subpages import KINDS, EQUIV_BANDS
from confidence import Confidence
import evidence as EV
import tally as TALLY
import outcome as OUTCOME
from sensitivity import Sensitivity, INERT
from reasonrank import ReasonRank, DAMPING as RR_DAMPING
from similarity import Similarity
import similarity as SIM
from integrity import Integrity
import integrity as INTEGRITY
import fallacy as FALLACY
import claim_types as CT
import score_rules as SR
import predictions as PRED
import method
import reading as GUIDE
from engagement import Engagement, HOME_FLOOR
import publish as PUBLISH
import views as VW
import market as MARKET
import next_rule as NEXT
import exchanges as EXCH
import issues as ISSUES
import wars as WARS, site_api as API
import history as HISTORY
import recount as RECOUNT
import ads as ADS
import signin as SIGNIN
import builders as BUILDERS
import goals as GOALS
import aif as AIF
import ameliorate as AMEL
import argdown as ARGDOWN
import reason_tracker as TRACKER
import unexamined as UNEXAMINED
import elsewhere as ELSE
import datetime
import consensus as CONS
import address as ADDRESS
import personal as PERSONAL
import forecasting as FORECAST
from export_db import export as export_db
import belief_xml as BELIEF_XML

def moved_page(c, pid):
    """What stands at the address of a page folded into the page that says the same words: a way on, and nothing else."""
    to = c.href(pid)
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex">'
            f'<meta http-equiv="refresh" content="0; url={to}"><title>Moved: {esc(c.standalone(pid))}</title></head>'
            f'<body><p>This page is now <a href="{to}">{esc(c.standalone(pid))}</a></p></body></html>')

def _write(path, text):
    with open(path, 'w', encoding='utf-8') as fh: fh.write(text)

def has(d):
    """A row exists if it has typed text or points at a page."""
    return bool(d.get('text') or d.get('advertised') or is_page(d.get('id')))

CONST = {k: v for k, _, v, _ in CONSTS}
CONST_MEANING = {k: m for k, _, _, m in CONSTS}
K, UNARG, DEFLINK, DEFIMP, DEFUNIQ = CONST['K'], CONST['UNARG'], CONST['DEFLINK'], CONST['DEFIMP'], CONST['DEFUNIQ']
# What one reason nobody has argued yet weighs in a Score. Listing a reason under a claim counts as one such reason
# that it bears on the claim (tally.linkage).
LISTING = UNARG * DEFLINK * DEFIMP * DEFUNIQ
EQUIV_MERGE = EQUIV_BANDS[0][0]   # the score at which two claims are a merge candidate, and a wording may stand in
# Numbers that exist and do not add. Where nobody has typed a number the cell is blank.
MIXED = '<span class="c" title="What is priced here is in more than one unit, so there is no net">mixed units</span>'
NOT_SHOWN = '<span class="c" title="The claim offered as the tie does not bear on this interest, so nothing measures how much it motivates this group">not shown</span>'
KINDNAME = {'belief': 'Belief', 'claim': 'Claim', 'linkage': 'Linkage', 'importance': 'Importance', 'interest': 'Interest',
            'uniqueness': 'Uniqueness', 'equivalence': 'Equivalence', 'driver': 'Driver', 'media': 'Media'}
# The label over a page's title is a link to the reasons the site has that kind of page (the owner, December 2026:
# "you should be able to click on 'interest' to have an explanation or even see arguments why we need to focus on
# interests instead of positions", on "an 'idea stock exchange foundation' topics page" laid out like any other topic,
# with its beliefs and their scores). FOUNDATION names the topic under Idea Stock Exchange foundations that argues a
# kind of page; a kind with no such topic yet opens the guide's account of the page. The reasons for a design are
# beliefs like any other, so a design that loses its argument shows it in its Score.
FOUNDATIONS = 'idea-stock-exchange-foundations'
FOUNDATION = {'interest': 'interests-not-positions', 'driver': 'interests-not-positions', 'group': 'interests-not-positions',
              'belief': 'one-scored-page-per-belief', 'claim': 'one-scored-page-per-belief'}
KIND_GUIDE = {'belief': '', 'claim': '', 'media': '#work-page', 'group': '#group-page'}


def kind_label(c, kind, name=None, up='../'):
    t = FOUNDATION.get(kind)
    if t and t in c.topics: href = f'{up}t/{c.topic_href(t)}'
    else: href = up + GUIDE.PAGE + KIND_GUIDE.get(kind, f'#{kind}-page')
    return f'<p class="kind"><a href="{href}">{esc(name or KINDNAME[kind])}</a></p>'


# ------------------------------------------------------------------------------------------------ corpus
class Corpus:
    stands = None        # where a Score is taken for a set day: the share of its weight an entry added on a given day counts for (market.py)

    def __init__(self, entry_path, name):
        self.entry_path = entry_path
        pages, edges = read_source(entry_path)
        self.specs, self.beliefs = tables_to_specs(pages, edges)
        # the third table: one row per topic page, the home a belief is filed under
        topics = read_topics(entry_path)
        self.topics = {t['key']: t for t in topics}
        self.rows = (pages, edges, topics)    # the tables as read, which every page's Reason Outline is printed from
        self.topic_rows = topic_rows(edges, self.topics)
        # the fourth table: one row per group of people with a stake, and the rows of edges that name it. Kept off
        # self.rows, which is unpacked as three tables, and never handed to the scorer: a group is not a claim.
        self.groups = {g['key']: g for g in read_groups(entry_path)}
        self.group_rows = group_rows(edges, self.groups)
        self.tabs = entry_keys(pages); self.key = {t: k for k, t in self.tabs.items()}
        self.name = name
        self.model = Model(self.specs, CONST)
        self.conf = Confidence(self)          # how much work stands behind each page
        self.model.conf = self.conf.of        # ... and it gates what that page passes to its parents
        self.sens = Sensitivity(self)         # what-if: which single input, moved, would change the answer
        self.rank = ReasonRank(self)          # how much of the corpus's conclusion-weight flows through a page
        self.sim = Similarity(self)           # which claims say the same thing in different words
        self.integ = Integrity(self)          # faults the shape of the graph can show without reading the prose
        self.norm_pages, self.norm_edges = normalize(self.specs, self.beliefs)
        self.uses = {}          # pid -> [(page_id, section, side)] : every row anywhere that reads this page
        self.reads = {}         # pid -> {page ids this page reads} : the same edges seen from the other end
        for e in self.norm_edges:
            for col in ('claim_id', 'link_id', 'imp_id', 'uniq_id', 'drives_id', 'equiv_id', 'who_id', 'bearing_id'):
                if e.get(col):
                    self.uses.setdefault(e[col], []).append((e['page_id'], e['section'], col))
                    self.reads.setdefault(e['page_id'], set()).add(e[col])
        self._stats = {}
        self._counts, self._from_day = {}, {}   # a page that argues a factor: its reasons counted, and whether they all are
        self.votes = {}         # key -> counts from content/votes.csv, set by build(); shown, never scored
        self.engaged = Engagement(self)       # how much is filed beneath a page: what the home page may show, and no score
        self.stakes = []        # play-money stakes from content/stakes.csv, set by build(); shown, never scored
        self.marks = {}         # the Score recorded for the day a bet on it settles (content/marks.csv); shown, never scored
        self.recounts = {}      # what a change in how Scores are counted did (content/recounts.csv); shown, never scored
        self.history, self.history_days = {}, []    # each page's Score day by day (content/history.csv, history.py); shown, read by consensus.py, never scored
        self.markets = []       # outside markets linked to a page (content/markets.csv, exchanges.py); shown, never scored
        self.elsewhere = []     # the same claim on another argument site (content/elsewhere.csv, elsewhere.py); a link, never scored
        self.relevance = {}     # (key, on) -> counts of votes on whether a claim bears on a page; shown, never scored
        # every equivalence page, seen from both of the pages it connects: pid -> [(other, equivalence truth, equivalence page)]
        self.equivalents = {}
        for q in self.specs:
            if self.kind(q) == 'equivalence':
                x, y = self.specs[q].get('x'), self.specs[q].get('y')
                if is_page(x) and is_page(y) and x in self.specs and y in self.specs:
                    self.equivalents.setdefault(x, []).append((y, self.truth(q), q))
                    self.equivalents.setdefault(y, []).append((x, self.truth(q), q))

    def kind(self, pid):
        sp = self.specs[pid]
        return sp.get('kind') or ('belief' if pid in self.beliefs else 'claim')
    def text(self, pid):
        """The in-context wording: what the claim says in the table of the page it sits under, which may
        lean on that page for half its meaning."""
        sp = self.specs[pid]; k = self.kind(pid)
        if k in ('belief', 'claim'): return sp.get('belief') or ''
        if k in ('interest', 'media'): return sp.get('claim') or ''
        return self.question(pid, plain=True)
    def standalone(self, pid):
        """The wording for anywhere the claim appears without its parent to supply the context: its own
        page's heading, the index, search. Falls back to the in-context wording when none is written,
        because most claims need no context written back in."""
        return (self.specs[pid].get('standalone') or '').strip() or self.text(pid)
    def contextual(self, pid):
        """True when the two wordings differ, so a reader of the short one is missing something."""
        return self.standalone(pid) != self.text(pid)
    def topic_of(self, pid):
        """The topic a page is filed under: its own, or the nearest page above it that names one."""
        seen = set()
        while pid and pid not in seen:
            seen.add(pid)
            t = (self.specs[pid].get('topic') or '').strip()
            if t: return t if t in self.topics else None
            pid = self.specs[pid].get('supports')
        return None
    def topic_pages(self, tkey):
        return sorted(p for p in self.specs if self.topic_of(p) == tkey)
    def topic_beliefs(self, tkey):
        return sorted(b for b in self.beliefs if self.topic_of(b) == tkey)
    def complete(self, pid):
        """A belief with every part of the publish bar filled in. Complete pages come first in every ranking;
        a draft is still published, marked, and says what it still needs."""
        return self.kind(pid) != 'belief' or not PUBLISH.missing(self.specs[pid])
    def tracker(self, pid):
        """What Reason Tracker's published rule (reason_tracker.py) makes of a page, from what each page lists as reasons,
        findings and predictions and what is filed on each listing's linkage page. Shown on compare.html beside this site's
        own numbers and read by none of them."""
        if getattr(self, '_tracker', None) is None:
            page = lambda i: i if is_page(i) and i in self.specs else None
            def listed(p):
                sp = self.specs.get(p) or {}
                rows = [(d, sign) for part, side, sign in AIF_PARTS for d in (sp.get(part) or {}).get(side, [])]
                rows += [(d, sign) for k, sign in (('pred_true', 1), ('pred_false', -1)) for d in sp.get(k, [])]
                return [(page(d.get('id')), sign, page(d.get('link'))) for d, sign in rows]
            self._tracker = TRACKER.scores(listed, lambda l: [(q, sign) for q, sign, _ in listed(l)])
        return self._tracker(pid)
    def tracker_agrees(self):
        """How often that rule and the Score come out on the same side, over the beliefs with anything listed: (beliefs, the
        same side, opposite sides). A number a page would show as 0.00 is on neither side."""
        way = lambda v: 0 if abs(v) < 0.005 else 1 if v > 0 else -1
        both = [(way(self.tracker(b)), way(self.score(b))) for b in self.beliefs if self.stats(b)['tally']['share'] is not None]
        return len(both), sum(1 for a, b in both if a * b > 0), sum(1 for a, b in both if a * b < 0)
    def limited(self, pid, limit=True):
        """A page's Score with a limit on what its unexamined reasons can add (unexamined.py), or, with `limit` False, the
        same count without one, which is the Score before any recorded outcome. Shown on compare.html and the method
        page and read by no number of a page's own."""
        if getattr(self, '_limited', None) is None:
            seen = {}
            def entries(p):
                if p in seen: return seen[p]
                sp, st, out = self.specs[p], self.stats(p)['rows'], []
                for part, specs_, side in (('agree', sp['args']['agree'], 1), ('pt', sp.get('pred_true', []), 1), ('for', sp['evid']['for'], 1),
                                           ('disagree', sp['args']['disagree'], -1), ('pf', sp.get('pred_false', []), -1), ('against', sp['evid']['against'], -1)):
                    finding = part in ('for', 'against')
                    for i, (r, d) in enumerate(zip(st[part], specs_)):
                        q = d['id'] if is_page(d.get('id')) and self.kind(d['id']) in ('belief', 'claim') else None
                        rest = r['link'] * r['imp'] * r['uniq'] * (1.0 + (TALLY.finding_strength(self.specs.get(q)) if finding else 0.0))
                        out.append((q if q is not None else (part, i), side, q, r['truth'], rest, not finding and self.unexamined(q)))
                seen[p] = out
                return out
            self._limited = {True: UNEXAMINED.scores(entries), False: UNEXAMINED.scores(entries, limit=False)}
        return self._limited[limit](pid)
    def unexamined(self, pid):
        """A reason with no source named and nothing filed on its own page."""
        if pid is None: return True
        sp = self.specs[pid]
        return not EV.prior(sp)['classified'] and not any((sp['args']['agree'], sp['args']['disagree'], sp['evid']['for'], sp['evid']['against'],
                                                           sp.get('pred_true'), sp.get('pred_false')))
    def limit_moves(self):
        """What that limit does over the beliefs with anything listed: (beliefs, how many cross to the other side of zero)."""
        way = lambda v: 0 if abs(v) < 0.005 else 1 if v > 0 else -1
        both = [(way(self.limited(b, False)), way(self.limited(b))) for b in self.beliefs if self.stats(b)['tally']['share'] is not None]
        return len(both), sum(1 for a, b in both if a * b < 0)
    def topic_children(self, tkey):
        return sorted((k for k, t in self.topics.items() if (t.get('parent') or '') == tkey), key=lambda k: self.topics[k]['name'])
    def topic_descendants(self, tkey):
        out, stack = [], list(self.topic_children(tkey))
        while stack:
            k = stack.pop(0); out.append(k); stack += self.topic_children(k)
        return out
    def topic_beliefs_deep(self, tkey):
        """Beliefs filed under a topic or anything beneath it: what a directory counts."""
        keys = {tkey, *self.topic_descendants(tkey)}
        return sorted(b for b in self.beliefs if self.topic_of(b) in keys)
    def topic_has_content(self, tkey):
        return bool(self.topic_beliefs(tkey) or self.topic_rows.get(tkey))
    def topic_has_sides(self, tkey):
        # A subject like History or Music has no for and against, so no axis is typed for it and its page is a
        # directory; a topic people take a side on as a whole (Taxes, Immigration) says what positive means.
        return bool((self.topics.get(tkey, {}).get('axis') or '').strip())
    def topic_href(self, tkey): return f'{tkey}.html'
    def truth(self, pid): return self.model.truth(pid)
    def pg(self, v, default): return self.truth(v) if is_page(v) else default
    def href(self, pid): return f'{self.key[pid]}.html'
    def brief(self, pid):
        """The most succinct way of saying the same thing: the shortest wording among this page's own and every
        equivalent whose equivalence page scores at least EQUIV_MERGE. Returns (text, page the wording came from)."""
        best = (self.text(pid), pid)
        for other, t, _ in self.equivalents.get(pid, []):
            if t >= EQUIV_MERGE and len(self.text(other)) < len(best[0]): best = (self.text(other), other)
        return best
    def short(self, pid, n=56, full=False):
        """Only for places that cannot wrap (breadcrumbs, the browser tab): a wording cut if still too long.
        `full` picks the standalone wording, for the places where the parent is not on screen to supply context."""
        t = self.standalone(pid) if full else self.brief(pid)[0]
        if len(t) <= n: return t
        cut = t[:n - 1]
        # at a word, as clip() cuts: "...should be barred from own…" read as a typing mistake
        if ' ' in cut and not t[n - 1].isspace(): cut = cut.rsplit(' ', 1)[0]
        return cut.rstrip(' ,;:') + '…'

    # the formula-built question of a specialized page, exactly as the workbook words it
    def link_to(self, pid):
        """What a listing is filed under, in the words of a linkage question: a belief or a claim is a belief somebody could
        hold, and every other kind of page asks a question of its own."""
        return 'the belief that' if not is_page(pid) or self.kind(pid) in ('belief', 'claim') else 'the case that'

    def question(self, pid, plain=False):
        sp = self.specs[pid]; k = self.kind(pid)
        def q(v): return '“' + strip_period(self.text(v)) + '”' if is_page(v) else '(no page yet)'
        x, y = sp.get('x'), sp.get('y') if k != 'uniqueness' else sp.get('z')
        typ, dr = sp.get('typ') or '', sp.get('direction') or ''
        if k == 'linkage':
            # the owner's own format (December 2026): "If this were true (...) it would necessarily strengthen the belief that: ..."
            p = lambda v: strip_period(self.text(v)) if is_page(v) else 'no page yet'
            a = f'{LINK_IF["work" if typ == "Media" else "prediction" if typ == "Prediction" else "argument"]} ({p(x)}),'
            b = (f'it would matter to the interest: {p(y)}' if typ == 'Interest' else
                 f'it would necessarily {"weaken" if dr == "Weakens" else "strengthen"} {self.link_to(y)}: {p(y)}')
        elif k == 'importance': a, b = f'This {sp.get("rowkind") or "row"}: {q(x)}', f'addresses the most important interest at stake in the belief: {q(y)}'
        elif k == 'uniqueness': a, b = f'The reason: {q(x)}', f'makes a different point from: {q(y)}'
        elif k == 'equivalence': a, b = f'The belief: {q(x)}', f'makes the same claim as: {q(y)}'
        elif k == 'driver': a, b = f'The interest: {q(x)}', f'is what actually drives {"opposition to" if dr == "Opposition" else "support for"} the belief that: {q(y)}'
        else: return self.text(pid)
        return f'{a} {b}' if plain else (a, b)

    # ---- per-row values: sign x (2 x Truth - 1) x Link x Imp x Uniq, each factor from a page or a constant
    def row(self, d, sign=1):
        """One row's factors and its signed contribution, sign x (2 x Truth - 1) x Conf x Link x Imp x Uniq.
        Mirrors score_reference.Model._contrib; the two are checked against each other on every render. What the
        row's claim rests on is carried alongside for display: it is not a factor here, it is what set the
        claim's own truth score on its own page."""
        t, l, i, u = self.pg(d.get('id'), UNARG), self.pg(d.get('link'), DEFLINK), self.pg(d.get('imp'), DEFIMP), self.pg(d.get('uniq'), DEFUNIQ)
        k = self.conf.of(d['id']) if is_page(d.get('id')) else 0.0
        b = EV.prior(self.specs.get(d.get('id')) or {}, K)
        return dict(truth=t, link=l, imp=i, uniq=u, conf=k, basis=b, evs=EV.evs(self.specs.get(d.get('id')) or {}, l),
                    score=sign * (2 * t - 1) * k * l * i * u, sign=sign,
                    stake=k * l * i * u * (1 - abs(2 * t - 1)))

    def score(self, pid):
        """A belief or claim page's Score: the net of everything filed on it, signed and open ended."""
        return self.stats(pid)['score']

    def from_the_day(self, fid):
        """Whether a page that argues a factor of an entry counts every reason filed on it from the day it is posted
        (tally.FROM_THE_DAY). It does where a Score multiplies by it. An importance or uniqueness page has no cell saying
        what kind of entry it is about, as a linkage page does, so the listings that name it say so: a reason, a finding or a
        prediction, on a page that counts every reason itself. A work's importance is read by no Score and keeps its truth."""
        if not is_page(fid) or self.kind(fid) not in TALLY.FROM_THE_DAY: return False
        if self.kind(fid) == 'linkage': return (self.specs[fid].get('typ') or '') not in ('Interest', 'Media')
        if fid not in self._from_day:
            self._from_day[fid] = False         # a loop of pages that argue each other is refused by the pre-publish check
            self._from_day[fid] = all(section in ('argument', 'evidence', 'prediction')
                                      and (self.kind(u) in ('belief', 'claim') or self.from_the_day(u))
                                      for u, section, col in self.uses.get(fid, ()) if col in ('imp_id', 'uniq_id'))
        return self._from_day[fid]

    def factor_shown(self, fid, start):
        """A row's linkage, importance or uniqueness as a Score reads it and a page that counts every reason shows it: the
        Score of the page that argues it where that page counts every reason, else its truth, or the labelled start where
        there is no page."""
        return self.stats(fid)['score'] if self.from_the_day(fid) else self.pg(fid, start)

    def link_counts(self, lid):
        """Whether a linkage page's Score counts every reason filed on it (tally.linkage). It does where the linkage is
        a reason's, a finding's or a prediction's to the claim it is filed under, which is the number a Score
        multiplies by. A work's linkage to a belief and a reason's to an interest are read by the media truth score
        and the importance rule, which count a reason once it is argued; those two keep that rule, so that one number
        has one name on every page."""
        return is_page(lid) and self.kind(lid) == 'linkage' and self.from_the_day(lid)

    def link_shown(self, lid):
        """A row's linkage as a Score reads it (factor_shown)."""
        return self.factor_shown(lid, DEFLINK)

    def helping(self, lid):
        """The necessary helping arguments of the reason a linkage page is about: what has to be true for the reason,
        if true, to bear on the claim it is filed under. None for a linkage no Score multiplies by."""
        if not self.link_counts(lid): return []
        return [d for d in self.specs[lid].get('assume_hold', []) if has(d)]

    def standing(self, d):
        """How far a helping argument has held up on its own page, 1 until somebody questions it there."""
        return (self.stats(d['id']).get('standing', 1.0) if is_page(d.get('id')) else 1.0)

    def limit(self, d):
        """The highest a linkage reads because of one helping argument listed on its page (tally.limit)."""
        return TALLY.limit(self.standing(d), self.link_shown(d.get('link')))

    def helps(self, pid):
        """The linkage pages this page is listed on as a necessary helping argument."""
        return sorted({u for u, section, col in self.uses.get(pid, []) if section == 'assumption' and col == 'claim_id'
                       and any(d.get('id') == pid for d in self.helping(u))})

    def beneath_helping(self, pid):
        """Whether the page is a helping argument or is filed anywhere beneath one, which a Score reads and a truth
        score does not."""
        seen, todo = {pid}, [pid]
        while todo:
            at = todo.pop()
            if self.helps(at): return True
            for u, _, _ in self.uses.get(at, []):
                if u not in seen: seen.add(u); todo.append(u)
        return False

    def _counting(self, ids, rows):
        """What a Score reads on each row that the truth score does not, set on the rows in place: the listed claim's
        own Score, each factor with every reason on the page that argues it counted, and its share of a point said more
        than once."""
        # what each listed claim brings with it: its own Score, the net of everything filed on its own page
        for sec in rows:
            for d, r in zip(ids[sec], rows[sec]):
                if self.stands: r['stood'] = self.stands(str(d.get('added') or ''))
                own = is_page(d.get('id')) and self.kind(d['id']) in ('belief', 'claim')
                r['below'] = self.score(d['id']) if own else 0.0
                if own:
                    m_ = self.model.evaluate(d['id'])
                    r['parts'] = (m_['validity'], m_['w_validity'], m_['verification'], m_['w_verification'])
                # the truth score keeps the linkage page's truth, which r['score'] was worked out from above
                r['link_argued'] = r['link']
                r['link'] = self.link_shown(d.get('link'))
                r['imp'] = self.factor_shown(d.get('imp'), DEFIMP); r['uniq'] = self.factor_shown(d.get('uniq'), DEFUNIQ)
        # Reasons on one side whose wording is near identical share one reason's worth until somebody argues that they
        # are different points. A row with a uniqueness page reads that page, whose own number is held to the same share.
        for sec in ('agree', 'disagree'):
            alike = self._alike(ids[sec])
            for i, group in alike.items():
                if not is_page(ids[sec][i].get('uniq')):
                    rows[sec][i]['said'] = len(group); rows[sec][i]['uniq'] = rows[sec][i]['uniq'] / len(group)
            # which arguments on this side are shown as one group: the ones whose wording put them in one group above,
            # and the two a uniqueness page is about where both are listed, whatever that page has come to say
            same = {i: {j for j in group if j != i} for i, group in alike.items()}
            at = {}
            for j, d in enumerate(ids[sec]):
                if is_page(d.get('id')): at.setdefault(d['id'], j)
            for i, d in enumerate(ids[sec]):
                if not (is_page(d.get('id')) and is_page(d.get('uniq'))): continue
                usp = self.specs[d['uniq']]
                for other in (usp.get('x'), usp.get('z'), usp.get('y')):
                    j = at.get(other) if is_page(other) else None
                    if j is not None and ids[sec][j]['id'] != d['id']:
                        same.setdefault(i, set()).add(j); same.setdefault(j, set()).add(i)
            for i, js in same.items(): rows[sec][i]['same'] = sorted(js)

    def _alike(self, listed):
        """{a reason's place on one side of a page: the places of every reason there worded nearly as it is, its own among
        them}, for the reasons that share one reason's worth.

        Uniqueness is automatic until somebody argues it (the owner, December 2026: say the same thing two ways and each
        can add half its score, three ways a third). Reasons on one side whose wording is near identical
        (similarity.MERGE, the bar for "probably one page") share the worth of one, and one that _told_apart says has been
        argued to be a new point leaves its group. The truth score does not read this: it has its own rule."""
        open_ = [i for i, d in enumerate(listed) if is_page(d.get('id')) and not self._told_apart(d.get('uniq'))
                 and (not self.stands or self.stands(str(d.get('added') or '')) > 0)]
        group = {i: i for i in open_}
        def find(i):
            while group[i] != i: i = group[i]
            return i
        for n_, i in enumerate(open_):
            for j in open_[n_ + 1:]:
                a, b = listed[i]['id'], listed[j]['id']
                if a != b and self.sim.between(a, b) >= SIM.MERGE and not SIM.opposite(self.text(a), self.text(b)):
                    group[find(j)] = find(i)
        groups = {}
        for i in open_: groups.setdefault(find(i), []).append(i)
        return {i: g for g in groups.values() if len(g) > 1 for i in g}

    def _told_apart(self, uid):
        """Whether a uniqueness page takes its reason out of the group its wording puts it in. Where every reason filed there
        counts from the day it is posted, it takes one that the reason is a new point: an empty page has argued nothing,
        and a reason that it repeats another would otherwise have raised what the two add together."""
        if not is_page(uid): return False
        return not self.from_the_day(uid) or self._count(uid)[1]['weight_for'] > 0

    def _worded_alike(self, uid):
        """How many reasons on one side share the wording of the reason a uniqueness page is about, itself included: the
        most on any page that lists it there, and 1 where none does or somebody has argued that it is a new point."""
        n = 1
        for u in sorted({u for u, section, col in self.uses.get(uid, ()) if col == 'uniq_id' and section == 'argument'}):
            for listed in self.specs[u]['args'].values():
                alike = self._alike(listed)
                n = max([n] + [len(alike[i]) for i, d in enumerate(listed) if d.get('uniq') == uid and i in alike])
        return n

    def _count(self, fid):
        """The reasons on a page that argues a factor, with what each weighs, and the number they come to (tally.linkage)
        before anything holds it down: (rows, count)."""
        if fid not in self._counts:
            sp = self.specs[fid]; ids = {'agree': sp['args']['agree'], 'disagree': sp['args']['disagree']}
            rows = {'agree': [self.row(d, 1) for d in ids['agree']], 'disagree': [self.row(d, -1) for d in ids['disagree']]}
            self._counting(ids, rows)
            for sec, ws in TALLY.row_weights(rows, self.specs, ids).items():
                for r, (w, counted) in zip(rows[sec], ws): r['weight'], r['counted'] = w, counted
            # an importance page starts at what its most valid interest gives, which is its truth, and any other where it starts
            start = self.truth(fid) if self.kind(fid) == 'importance' else EV.prior(sp, K)['p0']
            self._counts[fid] = rows, TALLY.linkage(rows, self.specs, ids, start, LISTING)
        return self._counts[fid]

    # ---- everything a belief page's scorecard and engine show, mirroring the workbook's engine cells
    def stats(self, pid):
        # A what-if must never reach the page cache. Sensitivity swaps the model's memo while a pin is live, but
        # this cache sits above it and is never cleared, so a stats() call made under a pin would freeze a
        # hypothetical number into the rendered page. Refuse rather than cache the wrong thing quietly.
        if self.model.pinned_truth or self.model.pinned_conf:
            raise RuntimeError('Corpus.stats called while a sensitivity pin is live; the result would be a what-if')
        if pid in self._stats: return self._stats[pid]
        sp = self.specs[pid]; m = self.model.evaluate(pid); k = self.kind(pid)
        s = dict(m)
        if k in ('belief', 'claim'):
            A, D = sp['args']['agree'], sp['args']['disagree']; EF, EA = sp['evid']['for'], sp['evid']['against']
            PT, PF = sp.get('pred_true', []), sp.get('pred_false', [])
            rows = {'agree': [self.row(d, 1) for d in A], 'disagree': [self.row(d, -1) for d in D],
                    'for': [self.row(d, 1) for d in EF], 'against': [self.row(d, -1) for d in EA],
                    'pt': [self.row(d, 1) for d in PT], 'pf': [self.row(d, -1) for d in PF]}
            s['rows'] = rows
            ids = {'agree': A, 'disagree': D, 'for': EF, 'against': EA, 'pt': PT, 'pf': PF}
            self._counting(ids, rows)
            # the scorer counts a claim page once per page and side, at its strongest reading
            # (score_reference.Model._once); the rows it drops print as +0.00 and say so, so the table still adds up
            best = {}
            for sec, filed, specs_ in (('agree', 'agree', A), ('disagree', 'disagree', D), ('for', 'agree', EF),
                                       ('against', 'disagree', EA), ('pt', 'agree', PT), ('pf', 'disagree', PF)):
                for d, r in zip(specs_, rows[sec]):
                    if not is_page(d.get('id')): continue
                    k = (d['id'], filed)
                    if k not in best: best[k] = r
                    elif abs(r['score']) > abs(best[k]['score']): best[k]['repeat'] = True; best[k] = r
                    else: r['repeat'] = True
            for sec in rows:
                for r in rows[sec]:
                    if r.get('repeat'): r['score'] = 0.0; r['stake'] = 0.0
            s['nagree'], s['ndis'], s['nsupp'], s['nweak'] = len(A), len(D), len(EF), len(EA)
            s['npred'] = len(PT) + len(PF)
            s['share'] = (s['pos'] / (s['pos'] + s['neg'])) if s['pos'] + s['neg'] > 0 else None
            # each factor's weight for this kind of question; every one is 1 until somebody tunes it (tally.BY_KIND)
            fw = s['factor_weights'] = TALLY.factor_weights(claim_kind(self, pid)[0])
            s['tally'] = TALLY.tally(rows, self.specs, ids, EV.prior(sp, K), fw)
            # what each one weighs in the Score, for its own line: the same numbers the share above is summed from
            for sec, ws in TALLY.row_weights(rows, self.specs, ids, fw).items():
                for r, (w, counted) in zip(rows[sec], ws): r['weight'], r['counted'] = w, counted
            # how far the claim has held up where a linkage needs it to be true, every reason counted (tally.held)
            s['standing'] = TALLY.linkage(rows, self.specs, ids, 1.0, LISTING, fw)['value']
            s['outcome'] = OUTCOME.reading(self, pid) if self.kind(pid) == 'belief' else None
            # The Score: everything for less everything against. What a belief predicted and was then observed takes
            # the settled part of everything filed, to the side it came out on, and the net keeps the rest.
            # Kept to nine places, so the last bit of a sum never decides which hundredth a page shows: 81 pages came out
            # on a half hundredth, and read one way on the page and the other once a bet or a war had written it down.
            oc = s['outcome']; t = s['tally']
            s['score'] = round(oc['rest'] * t['net'] + (oc['up'] - oc['down']) * t['gross']
                               if oc and oc['up'] + oc['down'] > 0 else t['net'], 9) + 0.0
            comps = [(c, self.truth(c['id'])) for c in sp.get('components', []) if str(c.get('lb', '')).upper() == 'Y' and is_page(c.get('id')) and self.model.caps(c['id'])]
            s['weakest'] = min((t for _, t in comps), default=None)
            s['weakest_comp'] = min(comps, key=lambda ct: ct[1])[0] if comps else None
            s['held'] = s['validity'] < s['validity_argued']
            s['conj'] = None
            if comps:
                p = 1.0
                for _, t in comps: p *= t
                s['conj'] = p
            allrows = rows['agree'] + rows['disagree'] + rows['for'] + rows['against'] + rows['pt'] + rows['pf']
            rowspecs = A + D + EF + EA + PT + PF
            s['nrows'] = len(allrows)
            s['nolink'] = sum(1 for d in rowspecs if not is_page(d.get('link')))
            s['noimp'] = sum(1 for d in rowspecs if not is_page(d.get('imp')))
            s['nouniq'] = sum(1 for d in rowspecs if not is_page(d.get('uniq')))
            s['evs_for'] = sum(r['evs'] for r in rows['for']); s['evs_against'] = sum(r['evs'] for r in rows['against'])
            s['basis'] = EV.prior(sp, K)
            s['evs'] = s['evs_for'] + s['evs_against']
            esp = [self.specs.get(d.get('id')) or {} for d in EF + EA]
            s['no_source_type'] = sum(1 for x in esp if not EV.prior(x)['classified'])
            s['no_replications'] = sum(1 for x in esp if not str(x.get('erq') or '').strip())
            s['stake'] = sum(r['stake'] for r in rows['pt'] + rows['pf'])
            def pending(d): return not (is_page(d.get('id')) and d['id'] in self.specs and any(OUTCOME.records(self, d['id'])))
            best = max(((r['stake'], i, side) for side, ds in (('pt', PT), ('pf', PF)) for i, (d, r) in enumerate(zip(ds, rows[side]))
                        if pending(d)), default=(0, None, None))
            s['movval'] = best[0]
            s['mover'] = None
            if best[1] is not None and best[0] > 0:
                src = (PT if best[2] == 'pt' else PF)[best[1]]
                s['mover'] = ('If true: ' if best[2] == 'pt' else 'If false: ') + self.rowtext(src)
            diag = [d for d, r in zip(PT + PF, rows['pt'] + rows['pf']) if r['link'] >= 0.5 and d.get('deadline')]
            s['falsif'] = len(diag) / s['npred'] if s['npred'] else None
            s['factual'] = (min(s['supp'], s['weak']) / max(s['supp'], s['weak'])) if max(s['supp'], s['weak']) > 0 else 0.0
            nr = s['nagree'] + s['ndis']
            s['linkshare'] = (sum(1 for r in rows['agree'] + rows['disagree'] if r['link'] < 0.5) / nr) if nr else 0.0
            gaps = [abs(v['srank'] - v['orank']) for v in sp.get('values', []) if isinstance(v.get('srank'), int) and isinstance(v.get('orank'), int)]
            s['valgap'] = sum(gaps) / len(gaps) if gaps else None
            vg = min(1.0, s['valgap'] / 3) if s['valgap'] is not None else 0.0
            f, l = s['factual'], s['linkshare']
            if s['pos'] + s['neg'] == 0: s['dispute'] = ''
            elif f >= l + 0.1 and f >= vg + 0.1: s['dispute'] = 'Factual dispute'
            elif l >= f + 0.1 and l >= vg + 0.1: s['dispute'] = 'Linkage dispute'
            elif vg >= f + 0.1 and vg >= l + 0.1: s['dispute'] = 'Values conflict'
            else: s['dispute'] = 'Mixed dispute'
            cmp_t = [self.pg(c.get('id'), UNARG) for c in sp.get('compromise', []) if has(c)]
            ob_t = [self.pg(o.get('id'), UNARG) for o in sp.get('obst_sup', []) + sp.get('obst_opp', []) if has(o)]
            s['ease'] = (max(cmp_t) * (1 - (sum(ob_t) / len(ob_t) if ob_t else 0.5))) if cmp_t else None
            s['misund'] = (l + (1 if any(d.get('kind') == 'Definitional' and d.get('what') for d in sp.get('disputes', [])) else 0)) / 2
            # cost-benefit
            ben = [(b, self.pg(b.get('id'), UNARG)) for b in sp.get('benefits', []) if has(b)]
            cos = [(c, self.pg(c.get('id'), UNARG)) for c in sp.get('costs', []) if has(c)]
            def num(v): return float(v) if isinstance(v, (int, float)) else None
            # The band is the widest and the narrowest of whatever endpoints the row actually states, the
            # central estimate included. Ordering only the case where both ends are given left a row that
            # states one end free to produce a low above its own high, because the other end fell back to the
            # central estimate afterwards, and a low above a high propagates into a net whose band runs
            # backwards and a sentence reading "the band stays positive" on a net of -20.
            def ev(b, t):
                if not VW.priced(b): return None, None, None
                m = num(b.get('magnitude'))
                ends = [x for x in (m, num(b.get('mag_low')), num(b.get('mag_high'))) if x is not None]
                return m * t, min(ends) * t, max(ends) * t
            s['cba'] = {'ben': [(b, t) + ev(b, t) for b, t in ben], 'cos': [(x, t) + ev(x, t) for x, t in cos]}
            s['benev'] = sum(e for _, _, e, _, _ in s['cba']['ben'] if e is not None)
            s['costev'] = sum(e for _, _, e, _, _ in s['cba']['cos'] if e is not None)
            # The worst case is every benefit at its low end and every cost at its high end. A row with no
            # stated range contributes its central estimate at both ends, and the count of those is reported,
            # because a range built partly from point estimates is narrower than the truth and has to say so.
            # A row counts as stating a range only when it states both ends, which is the same rule the
            # structural check uses: the two disagreed, so one panel said "2 of 2 priced rows state one number
            # and no range" while the readout beside it presented a band as the ends of stated estimates. Both
            # say "have no range", which is true of a row with one end typed as well as of a row with none.
            def side(rows, which):
                return sum((lo if which == 'lo' else hi) for _d, _t, e, lo, hi in rows if e is not None)
            def ranged(d):
                return isinstance(d.get('mag_low'), (int, float)) and isinstance(d.get('mag_high'), (int, float))
            bl, bh = side(s['cba']['ben'], 'lo'), side(s['cba']['ben'], 'hi')
            cl, ch = side(s['cba']['cos'], 'lo'), side(s['cba']['cos'], 'hi')
            pr = [r for r in s['cba']['ben'] + s['cba']['cos'] if r[2] is not None]
            s['ev_range'] = {'ben_low': bl, 'ben_high': bh, 'cost_low': cl, 'cost_high': ch,
                             'listed': len(s['cba']['ben']) + len(s['cba']['cos']),
                             'priced': len(pr), 'no_range': sum(1 for r in pr if not ranged(r[0])),
                             'no_unit': sum(1 for r in s['cba']['ben'] + s['cba']['cos'] if r[2] is None and num(r[0].get('magnitude')) is not None)}
            typed = [x for x in sp.get('catnet', []) if x]
            used = [r[0].get('category') for r in s['cba']['ben'] + s['cba']['cos'] if r[0].get('category')]
            # Only a unit something is actually priced in can make the net unaddable. Counting every unit
            # somebody typed made a page with one priced dollar row report "several units that do not add"
            # and withhold its net entirely.
            priced_cats = {r[0].get('category') for r in s['cba']['ben'] + s['cba']['cos']
                           if r[2] is not None and r[0].get('category')}
            # The typed list sets the order; any unit that appears on a row and not in the list is appended,
            # because a net that silently drops a cost is worse than no net at all.
            cats = typed + [u for u in dict.fromkeys(used) if u not in typed]
            # A unit nobody priced anything in does not make the net unaddable. Counting the typed list made a
            # page with one priced dollar row report "several units that do not add" and withhold its net.
            s['mixed'] = len(priced_cats) > 1
            s['catnet'] = [(c, sum(e for b, _, e, _, _ in s['cba']['ben'] if e is not None and b.get('category') == c),
                            sum(e for x, _, e, _, _ in s['cba']['cos'] if e is not None and x.get('category') == c)) for c in cats]
            within = lambda side, cat: [r for r in s['cba'][side] if r[0].get('category') == cat]
            # A net needs an estimate on both sides: all 11 the site showed for a whole belief in December 2026 were one
            # estimate less nothing, on pages that listed one to six costs and benefits nobody had priced.
            s['unit_nets'] = {cat: b - x for cat, b, x in s['catnet'] if estimated(within('ben', cat)) and estimated(within('cos', cat))}
            none = s['mixed'] or not (estimated(s['cba']['ben']) and estimated(s['cba']['cos']))
            s['netev'] = None if none else s['benev'] - s['costev']
            s['netev_low'] = None if none else bl - ch
            s['netev_high'] = None if none else bh - cl
            s['bcr'] = None if (none or s['costev'] == 0) else s['benev'] / s['costev']
            s['complete'] = s['nagree'] >= 1 and s['ndis'] >= 1
        else:
            A, D = sp['args']['agree'], sp['args']['disagree']
            s['rows'] = {'agree': [self.row(d, 1) for d in A], 'disagree': [self.row(d, -1) for d in D]}
            s['nagree'], s['ndis'] = len(A), len(D)
            s['share'] = (s['pro'] / (s['pro'] + s['con'])) if s['pro'] + s['con'] > 0 else None
            if self.from_the_day(pid):
                # the Score of a factor a Score multiplies by: every reason filed here counts from the day it is posted
                s['rows'], count = self._count(pid)
                s['counted'] = TALLY.held(count, [(d, self.limit(d)) for d in self.helping(pid)])
                alike = self._worded_alike(pid) if k == 'uniqueness' else 1
                if DEFUNIQ / alike < s['counted']['value']: s['counted'].update(value=DEFUNIQ / alike, alike=alike)
                s['score'] = s['counted']['value']
            if k == 'importance':
                items = [(d, self.truth(d['id']), self.pg(d.get('addresses'), DEFLINK)) for d in sp.get('interests', []) if is_page(d.get('id'))]
                s['interests'] = [(d, v, b, v * b) for d, v, b in items]
                s['complete'] = len(items) >= 1
            elif k == 'interest':
                s['complete'] = s['nagree'] >= 1 and s['ndis'] >= 1 and bool(sp.get('if_true')) and bool(sp.get('if_false'))
            elif k == 'media':
                IA, ID_ = sp.get('iargs', {}).get('agree', []), sp.get('iargs', {}).get('disagree', [])
                s['rows']['iagree'] = [self.row(d, 1) for d in IA]; s['rows']['idisagree'] = [self.row(d, -1) for d in ID_]
                ivals = [r['score'] for r in s['rows']['iagree'] + s['rows']['idisagree']]
                s['ipro'], s['icon'] = sum(v for v in ivals if v > 0), -sum(v for v in ivals if v < 0)
                s['niagree'], s['nidis'] = len(IA), len(ID_)
                s['complete'] = s['nagree'] >= 1 and s['ndis'] >= 1
            else:
                s['complete'] = s['nagree'] >= 1 and s['ndis'] >= 1
        # Indexed once when the corpus is loaded. Scanning the whole edge table here, once per page, made
        # publishing quadratic: 2,000 pages spent most of a second on it and 14,000 spent most of a minute.
        s['children'] = sorted(self.reads.get(pid, ()))
        self._stats[pid] = s
        return s

    def rowtext(self, d):
        if is_page(d.get('id')): return self.text(d['id'])
        return d.get('text') or d.get('advertised') or ''
    def crumbs(self, pid):
        chain, seen = [], set()
        p = self.specs[pid].get('supports')
        while is_page(p) and p not in seen and p in self.specs:
            chain.append(p); seen.add(p); p = self.specs[p].get('supports')
        return list(reversed(chain))

def user_slug(login):
    """A GitHub login as a file name: logins are letters, digits and hyphens, and nothing else gets through."""
    return re.sub(r'[^A-Za-z0-9_-]', '', str(login or '').lstrip('@'))

def addresses(cell):
    """Every web address typed in one cell. A finding read in several places holds them one after another, and one link
    to the lot of them opens nothing."""
    return IT.web_addresses(cell)[0]


def stacked(entries):
    """Entries one under another in a cell. One that ends in a line of its own, as its source or who added it, takes no break
    after it: that break would open a blank line."""
    entries = [e for e in entries if e]
    return ''.join(e if e.endswith('</div>') else e + '<br>' for e in entries[:-1]) + ''.join(entries[-1:])

def linked(text):
    """Typed words with each web address among them a link."""
    out, at = '', 0
    for start, url in IT.addresses_in(text):
        to = url if url.lower().startswith('http') else 'https://' + url
        out += esc(text[at:start]) + f'<a href="{esc(to)}" rel="nofollow noopener">{esc(url)}</a>'; at = start + len(url)
    return out + esc(text[at:])


def provenance_line(d, up='../'):
    """Where a row's source can be read and the day that was checked, then who added the row and when: the named
    fields intake writes into a row's extra cell. Nothing when a row carries none, as rows typed before the
    fields existed do."""
    parts = []
    found, beside = IT.web_addresses(d.get('url'))
    for i, url in enumerate(found):
        which = ('', 'second ', 'third ', 'fourth ', 'fifth ')[i] if i < 5 else f'{i + 1}th '
        parts.append(f'<a href="{esc(url)}" rel="nofollow noopener">read the {which}source</a>')
    # words typed where an address goes ("page 14", "City library, second floor") say where in the source, or where it is
    if beside: parts.append(esc(beside) if found else f'where to read it: {esc(beside)}')
    if d.get('checked'): parts.append(f'checked {esc(d["checked"])}')
    if d.get('blind') in CONS.BLIND: parts.append(CONS.BLIND[d['blind']])
    if d.get('added_by'):
        who = str(d['added_by']).lstrip('@'); slug = user_slug(who)
        on = f' on {esc(d["added"])}' if d.get('added') else ''
        # anonymous, or a login with nothing a file name can hold, has no page of its own to link to
        if slug == 'anonymous': parts.append('added anonymously' + on)
        elif slug: parts.append(f'added by <a href="{up}u/{slug}.html">@{esc(who)}</a>' + on)
        else: parts.append(f'added by @{esc(who)}' + on)
    elif d.get('added'): parts.append(f'added {esc(d["added"])}')
    if not parts: return ''
    text = '; '.join(parts)
    return f'<div class="src prov">{text[0].upper() + text[1:]}</div>'


def strip_period(t):
    """A sentence without its closing full stop, which stays only where it ends an abbreviation written with stops
    (U.S., D.C., Ph.D.). An acronym written without them (IVF, NATO) or a web address (LIGA.net) ends a sentence like
    any other word."""
    t = (t or '').strip()
    if t.endswith('.') and not re.search(r'(?:^|[\s(])(?:[A-Za-z][a-z]?\.){2,}$', t): return t[:-1]
    return t

def and_(names, last=' and '):
    """Names as a sentence lists them: 'a', 'a and b', 'a, b and c'. `last` is ', and ' between clauses."""
    names = list(names)
    return (', '.join(names[:-1]) + (last if len(names) > 2 else ' and ') if len(names) > 1 else '') + (names[-1] if names else '')

# ------------------------------------------------------------------------------------------------ html helpers
def esc(s): return html.escape(str(s if s is not None else ''), quote=True)
def ths(markup):
    """Every column header declares its column. A screen reader reading a cell announces its header, and
    without scope it has to guess from the layout.

    The lookahead for a tag boundary is the whole point: without it this matched `<thead>` as well and wrote
    `<th scope="col"ead>`, so every table on the site shipped with its header row loose in an implicit tbody
    and no `<thead>` anywhere. The attribute this adds was present and correct on every header cell, which is
    what the accessibility test looked for, so nothing noticed for as long as it was here."""
    return re.sub(r'<th(?=[\s>])(?![^>]*scope=)', '<th scope="col"', markup)


# What a cell reads where its numbers do not add. A column of nothing but these is a column of nothing.
NO_NUMBER = (re.sub(r'<[^>]+>', '', MIXED),)
_ROW, _CELL = re.compile(r'<tr\b[^>]*>.*?</tr>', re.S), re.compile(r'<(t[dh])\b([^>]*)>(.*?)</\1>', re.S)

def filled(markup):
    """Take out of every table a column that has a heading and nothing under it on any line (the owner, December 2026, of
    a line that read "no findings cited yet": "Just hide fields that don't have findings yet"). Counted then, 404 pages
    drew one: Importance on every list of claims, Bias and Tone on 23 topics, Latest reading on 102 beliefs. A column
    comes back by itself with the first line that has something in it.

    The Scores lists (id="all") keep the cells, hidden, because the search box above one puts lines from the others in
    the same table, and they have to have the same cells for it to choose the columns again (FIND)."""
    def words(cell): return html.unescape(re.sub(r'<[^>]+>', '', cell)).strip()
    def blank(cell): return words(cell) in ('',) + NO_NUMBER and not re.search(r'<(?:img|svg|input|button|select)\b', cell)
    def span(cell, what):
        m = re.search(what + r'="?(\d+)', cell.group(2))
        return int(m.group(1)) if m else 1
    def lay(rows):
        """The cells of each row with the columns each one covers, a cell that runs down into the next rows counted there."""
        out, down = [], {}
        for r in rows:
            new, line, at = {}, [], 0
            for cell in _CELL.finditer(r):
                while at in down: at += 1
                cols = list(range(at, at + span(cell, 'colspan')))
                line.append((cell, cols)); at = cols[-1] + 1
                if span(cell, 'rowspan') > 1: new.update({k: span(cell, 'rowspan') - 1 for k in cols})
            down = {**{k: left - 1 for k, left in down.items() if left > 1}, **new}
            out.append(line)
        return out
    def one(m):
        table = m.group(0); head, end, body = table.partition('</thead>')
        if not end or not (re.search(r'<td\b[^>]*>(?:\s|&nbsp;|<[^>]+>)*</td>', body) or any(w in body for w in NO_NUMBER)): return table
        top, lines = lay(_ROW.findall(head)), lay(_ROW.findall(body))
        width = max((cols[-1] + 1 for line in top + lines for _, cols in line), default=0)
        gone = set()
        for k in range(width):
            under = [cell for line in lines for cell, cols in line if cols == [k]]
            named = any(k in cols and words(cell.group(3)) for line in top for cell, cols in line)
            if named and under and all(blank(cell.group(3)) for cell in under): gone.add(k)
        # words that run across empty columns are something in them, so they keep every column they run across
        gone -= {k for cols in [cols for line in lines for cell, cols in line if gone.issuperset(cols) and not blank(cell.group(3))] for k in cols}
        if not gone or len(gone) == width: return table
        keep = 'id="all"' in head
        # widths typed for a full set of columns would hand what the others had to a column of one word
        if not keep: head = re.sub(r'(<th\b[^>]*) style="width:\d+%"', r'\1', head)
        def redo(part, laid):
            each = iter(laid)
            def row(r):
                text = r.group(0)
                for cell, cols in reversed(next(each)):
                    left = sum(k not in gone for k in cols)
                    if left == len(cols): continue
                    new = (re.sub(r'(colspan="?)\d+', rf'\g<1>{left}', cell.group(0), count=1) if left
                           else cell.group(0).replace(f'<{cell.group(1)}', f'<{cell.group(1)} hidden', 1) if keep else '')
                    text = text[:cell.start()] + new + text[cell.end():]
                return text
            return _ROW.sub(row, part)
        return redo(head, lay(_ROW.findall(head))) + end + redo(body, lines)
    return re.sub(r'<table\b[^>]*>.*?</table>', one, markup, flags=re.S)


def headings(markup):
    """The column headings a reader sees in a piece of a page, once the columns with nothing under them are gone, so a
    note about a column goes with it."""
    return {html.unescape(re.sub(r'<[^>]+>', '', x)).strip() for x in re.findall(r'<th\b[^>]*>(.*?)</th>', filled(markup), re.S)}


def finish(markup):
    """What every page goes through before it is written."""
    return blurbs_below(ths(filled(markup)))


def collapse_tables(markup, n=5):
    """Rule 8: every ranked table shows its top rows and collapses the rest. Rows past the fifth get a class the
    stylesheet hides until a checkbox under the table is ticked; the checkbox is a real form control, so a
    keyboard reaches it and no script is needed. It sits under the table, where the hidden rows would be, and
    not above it: two tables side by side keep their header rows level whichever of them is folded. Print shows
    every row. The all-pages table keeps its own search box instead, and the small check and connection tables
    never reach five rows. The list of what a draft has not filled in is not ranked, so it is never folded: a
    draft that hid its sixth missing part would be hiding work it needs. On a topic page only the tables marked
    ranked fold (the Evidence Ledger, Best Media, Objective Criteria and a directory's beliefs): a fixed-band or
    tree table has no rank to fold by."""
    counter = [0]
    def one(m):
        head, body = m.group(1), m.group(2)
        if 'id="all"' in head or any(w in head for w in ('check', 'conn', 'engine', 'whole', 'todo')): return m.group(0)
        rows = re.findall(r'<tr\b[^>]*>.*?</tr>', body, re.S)
        if len(rows) <= n: return m.group(0)
        counter[0] += 1
        out, seen = body, 0
        for r in rows:
            seen += 1
            if seen <= n: continue
            marked = re.sub(r'^<tr class="([^"]*)"', r'<tr class="\1 xtra"', r) if r.startswith('<tr class=') else r.replace('<tr', '<tr class="xtra"', 1)
            out = out.replace(r, marked, 1)
        i = f'x{counter[0]}'
        # a table that holds only the top of a longer list says how long the list is (data-of), and what ticking the box shows
        of = re.search(r'data-of="(\d+)"', head)
        first = 'Latest' if 'hist"' in head else 'Top'
        toggle = (f'<input type="checkbox" class="xt" id="{i}" aria-controls="t{i}">'
                  f'<label class="xl" for="{i}">{first} {n} of {of.group(1) if of else len(rows)} shown. '
                  f'Show {len(rows) if of else "all"}</label>')
        return head.replace('<table', f'<table id="t{i}"', 1) + out + '</tbody></table>' + toggle
    return re.sub(r'(<table class="(?:scored|plain|tpl ranked)[^"]*"[^>]*>(?:<thead>.*?</thead>)?<tbody>)(.*?)</tbody></table>', one, markup, flags=re.S)


def blurbs_below(markup):
    """Move each section's caption from under its heading to the foot of the section.

    A caption explains how to read a table, which is not what a reader wants before they have seen the table.
    Emitting it in place would mean threading a closing call through every one of the thirty-eight places a
    section ends, so it is written where it is authored and moved here. The move is in the markup, not in CSS,
    so a screen reader hears the same order a sighted reader sees."""
    out, i = [], 0
    while True:
        j = markup.find('<section', i)
        if j < 0:
            out.append(markup[i:]); break
        k = markup.find('</section>', j)
        if k < 0:
            out.append(markup[i:]); break
        body = markup[j:k]
        m = re.search(r'<p class="blurb">.*?</p>', body, re.S)
        if m and body.count('<section', 1) == 0:
            body = body[:m.start()] + body[m.end():] + m.group(0)
        out.append(markup[i:j]); out.append(body)
        i = k
    return ''.join(out)
def f2(v): return '' if v is None else ('0.00' if abs(v) < 0.005 else f'{v:.2f}')
def repeat_note(r):
    """Under a row the scorer does not count because the same claim is listed again on the page."""
    return ('<div class="src">Listed again on this page, so counted once, at its strongest reading.</div>'
            if r.get('repeat') else '')
def sf(v):
    # a value that rounds to zero prints as +0.00 whichever side of zero it came from: zero has one spelling
    return '' if v is None else ('+0.00' if abs(v) < 0.005 else f'{v:+.2f}')
def pct(v): return '' if v is None else f'{round(v * 100):d}%'
def pct1(v): return '' if v is None else f'{v * 100:.1f}%'
def money(v): return '' if v is None else (f'{v:,.0f}' if abs(v) >= 100 else f'{v:,.2f}')
def smoney(v): return '' if v is None else ('+' if v >= 0 else '-') + money(abs(v))
def share_pct(v):
    """A share of the whole site (all shares add up to 1) as a percent, with enough places to tell neighbours apart."""
    return '' if v is None else f'{v * 100:.3f}%'
def times_avg(c, v):
    """A share of the whole site as a multiple of the average page's share, for the home page, where 0.073% means
    nothing to a newcomer and 3.1x (three times what rests on a page picked at random) does. Same order as the share."""
    if v is None: return ''
    m = v * len(c.specs)
    return f'{m:.0f}&times;' if m >= 10 else (f'{m:.1f}&times;' if m >= 1 else f'{m:.2f}&times;')

# EVS is the one figure on a row that is not a factor of its score, so it says what it stands for wherever it is shown.
EVS_TITLE = 'Evidence Verification Score: how strong the evidence is, the wiki measure, read by nothing'
# What a grey number on a row says of itself: what it reads until the page that argues it is opened.
NO_FACTOR_PAGE = 'Nobody has argued this factor, so it reads a labelled constant'
NO_PAGE = {'truth': f'Unargued: no page yet, reads {UNARG}',
           'argument': 'No page of its own yet, so nothing is filed under it',
           'linkage': f'No linkage page yet: presumed relevant, reads {DEFLINK}',
           'importance': f'No importance page yet: the neutral start, reads {DEFIMP}',
           'uniqueness': f'No uniqueness page yet: presumed distinct, reads {DEFUNIQ}'}

class Html:
    def __init__(self, c, prefix='', up=None):
        self.c = c
        self.pid = None   # the page being rendered, for the votes on whether a row bears on it
        self.p = prefix   # '' from inside p/, 'p/' from a page at the site root, '../p/' from inside t/
        self.up = ('../' if prefix == '' else '') if up is None else up   # how this page reaches the site root
    def a(self, pid, text=None, cls=''): return f'<a href="{self.p}{self.c.href(pid)}"{" class=%s" % chr(34) + cls + chr(34) if cls else ""}>{esc(text if text is not None else self.c.text(pid))}</a>'
    def num(self, v, pid, fmt=f2, const_label=None):
        """A number that is a link to the page it came from, or a grey constant when no page argues it yet. A linkage
        page's one sentence, how the listed claim bears on this page, is the hover text of the number that opens it: a
        reason split into single claims keeps its "so" half there, and a reader should not have to leave to see it."""
        if is_page(pid):
            why = self.c.specs[pid].get('bridge') if self.c.kind(pid) == 'linkage' else ''
            return (f'<a class="n" href="{self.p}{self.c.href(pid)}{TRUTH_AT.get(self.c.kind(pid), "")}"'
                    + (f' title="{esc(why)}"' if why else '') + f' aria-label="{fmt(v)}, argued on its own page">{fmt(v)}</a>')
        lab = const_label or NO_FACTOR_PAGE
        said = tip_attr(lab)
        return f'<span class="n c"{said}' + ('' if ' data-t=' in said else f' aria-label="{fmt(v)}. {esc(lab)}"') + f'>{fmt(v)}</span>'
    def rowtext(self, d, figure=''):
        """An entry's words, its `figure` beside them where it has one, then what stands under it."""
        if is_page(d.get('id')): t = self.a(d['id'])
        else: t = f'<span class="typed">{esc(d.get("text") or d.get("advertised") or "")}</span>'
        return t + figure + self.filed(d)
    def filed(self, d):
        """What stands under an entry's words wherever it is drawn: the source given with it, where that can be read, and who
        added the entry and when."""
        return (f'<div class="src">{linked(d["source"])}</div>' if d.get('source') else '') + provenance_line(d, self.up)
    def method(self, target):
        """A site-relative method-page link, resolved from wherever this page sits."""
        return target if target.startswith('http') else self.up + target
    def section(self, title, blurb=None, wiki=None, anchor=None, raw=False):
        w = f'<a class="wiki" href="{self.method(wiki[1])}">{esc(wiki[0])} →</a>' if wiki else ''
        b = (f'<p class="blurb">{blurb if raw else esc(blurb)}</p>') if blurb else ''
        i = f' id="{esc(anchor)}"' if anchor else ''
        return f'<section{i}><h2><span>{esc(title)}</span>{w}</h2>{b}'

# ------------------------------------------------------------------------------------------------ page renderers
def page_script(up=''):
    """What every page loads beside its styles: page.js, which holds what is the same on all of them."""
    return f'<script src="{up}page.js" defer></script>'

def json_ld(c, pid):
    """The page as structured data, in the schema.org words search engines and other programs already read, with
    this site's own terms (LD_CONTEXT) for what schema.org has no word for: each row's section, side, kind of
    post and contribution, and the numbers the page publishes. The same numbers as the page, nothing more. Every '<'
    in it is written as its JSON escape, so no claim's words ('<!--<script>') can change how the browser reads where
    the script element ends and blank the page."""
    import vocab as V
    s = c.stats(pid); sp = c.specs[pid]; url = lambda p: PUBLIC + 'p/' + c.href(p)
    rows = []
    for (sec, side, lst), key in ((('argument', 'agree', sp['args']['agree']), 'agree'), (('argument', 'disagree', sp['args']['disagree']), 'disagree'),
                                  (('evidence', 'agree', sp['evid']['for']), 'for'), (('evidence', 'disagree', sp['evid']['against']), 'against'),
                                  (('prediction', 'agree', sp.get('pred_true', [])), 'pt'), (('prediction', 'disagree', sp.get('pred_false', [])), 'pf')):
        for d, r in zip(lst, s['rows'].get(key, [])):
            if not (is_page(d.get('id')) and d['id'] in c.key): continue
            row = {'@type': 'Row', 'section': sec, 'side': side, 'claim': url(d['id']), 'text': c.standalone(d['id']),
                   'contribution': round(r['score'], 6) + 0.0, 'linkage': round(r['link'], 6), 'importance': round(r['imp'], 6),
                   'uniqueness': round(r['uniq'], 6)}
            if d.get('tag'): row['tag'] = d['tag']
            rows.append(row)
    tk = c.topic_of(pid)
    out = {'@context': LD_CONTEXT, '@type': ['Claim', 'Belief'] if c.kind(pid) == 'belief' else 'Claim', '@id': url(pid),
           'text': c.standalone(pid), 'truthScore': round(s['truth'], 6), 'beliefScore': round(s['belief'], 6) + 0.0,
           'confidence': round(c.conf.of(pid), 6), 'rows': rows}
    if tk: out['topic'] = PUBLIC + 't/' + c.topic_href(tk)
    out.update(ELSE.same_as(elsewhere_of(c, pid)))
    aif = (f'<link rel="alternate" type="application/json" title="Argument map (AIF)" href="../aif/{esc(c.key[pid])}.json">'
           f'<link rel="alternate" type="text/plain" title="Argdown" href="../argdown/{esc(c.key[pid])}.argdown">'
           f'<link rel="alternate" type="application/json" title="Topic file for Ameliorate" href="../ameliorate/{esc(c.key[pid])}.json">'
           if c.kind(pid) == 'belief' else '')
    return ('<link rel="alternate" type="application/json" href="' + esc(c.key[pid]) + '.json">' + aif +
            '<script type="application/ld+json">' + json.dumps(out, ensure_ascii=False).replace('<', '\\u003c') + '</script>')


def head(c, pid, title, ld=''):
    crumbs = c.crumbs(pid)
    parts = ['<a href="../index.html">Home</a>']
    tk = c.topic_of(pid)
    if tk:
        chain, k = [], tk
        while k and k in c.topics and k not in chain:
            chain.insert(0, k); k = c.topics[k].get('parent') or ''
        parts.append('<a href="../topics.html">Topics</a>')
        parts += [f'<a href="../t/{c.topic_href(k)}">{esc(c.topics[k]["name"])}</a>' for k in chain]
    elif c.kind(pid) == 'interest':
        # an interest no belief files under itself is reached from the list that names every interest
        parts.append('<a href="../interests.html">Who has a stake</a>')
    else:
        parts.append('<a href="../method.html">Method</a>')
    parts += [f'<a href="{c.href(p)}" title="{esc(c.text(p))}">{esc(c.short(p, 44))}</a>' for p in crumbs]
    # the trail stops at the page above: the kind and the claim are the two lines right under it
    crumb = '<p class="crumb"><em>' + ' › '.join(parts) + '</em></p>'
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;1,400&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&display=swap"><link rel="stylesheet" href="../ise.css">{page_script('../')}{ld}</head><body><a class="skip" href="#claim">Skip to the claim</a><main id="claim">{crumb}'''

FOOT = '</main></body></html>'

def side_order(side_rows):
    """Rule 8: strongest first on its own side. A row's score is signed for the page above it, so on the
    disagreeing side the strongest row is the most negative one; ranking both sides by the raw score put the
    weakest objection first."""
    return sorted(range(len(side_rows)), key=lambda i: -side_rows[i]['score'] * side_rows[i].get('sign', 1))

def counted_weight(r):
    """What a reason, finding or prediction adds to its side of a Score that counts every reason: its weight, or
    nothing when the same claim is listed again on that side and counts where it weighs most. A page scored by the row
    rule (a linkage, an interest, a work) counts nothing that way, and an entry there adds what its own line shows."""
    if 'counted' not in r: return r['score'] * r.get('sign', 1)
    return r['weight'] if r['counted'] else 0.0

def weight_order(side_rows):
    """Rule 8 for a page whose Score counts every reason: heaviest first on each side, ties in the order filed."""
    return sorted(range(len(side_rows)), key=lambda i: -counted_weight(side_rows[i]))

def truth_order(c, items, blank=False):
    """Rule 8 for a table that shows the Truth of each claim beside it: the highest first at the two decimals shown, ties
    in the order filed. With `blank`, a claim with no page shows no number, and those come last."""
    def key(d): return 1.0 if blank and not is_page(d.get('id')) else -round(c.pg(d.get('id'), UNARG), 2)
    return sorted(items, key=key)

def conf_cell(H, c, d):
    """The confidence of the page a row reads. It is a factor in every score, so it has to be on the row: a
    reader who cannot multiply the row out cannot check it."""
    if not is_page(d.get('id')):
        return '<span class="n c" title="No page, so nothing to have confidence in: it adds 0">0.00</span>'
    return H.num(c.conf.of(d['id']), d['id'])


# The five numbers a row's score is made of, in the order the rule multiplies them, and the letter each shrinks to.
FACTORS = (('T', 'Truth'), ('C', 'Confidence'), ('L', 'Linkage'), ('I', 'Importance'), ('U', 'Uniqueness'))
# The four a reason weighs by when its page counts every reason. Confidence is not one of them: that rule counts a
# reason from the moment it is posted, before anybody has done the work on it.
COUNT_FACTORS = (('T', 'Truth'), ('A', 'Argument score'), ('L', 'Linkage'), ('I', 'Importance'), ('U', 'Uniqueness'))
# What each of those is, as the hover text on its word. Linkage and importance belong to this use of the argument, not
# to the argument: a reader who sees a low one should know it is about this question only (the owner, December 2026).
# The word itself is plain Linkage: it is the argument-to-conclusion linkage by definition, so the hover text says
# which conclusion and the label does not (the owner, December 2026, on "Linkage here").
COUNT_TIPS = {
    'Truth': 'How true the argument has been shown to be, from 0 to 1: its logical validity and its verification, both argued on its own page',
    'Argument score': 'The score of the argument itself: everything filed for it on its own page less everything filed against it',
    'Linkage': 'The argument-to-conclusion linkage: how strongly the argument bears on the belief at the top of this page, from 0 to 1. '
               'The same argument has a separate linkage to every other belief that lists it',
    'Importance': 'How much the argument matters to the belief at the top of this page, from 0 to 1. The same argument has a '
                  'separate importance on every other belief that lists it',
    'Uniqueness': 'How much of the argument is a new point, from 0 to 1. Arguments on one side worded nearly alike share the worth of '
                  'one: two count half each, three a third each. The same point in other words counts in full until somebody argues the overlap',
}
# The result at the end of the line, and what it is the result of.
TOTAL = 'Total score'
TOTAL_TIP = ('(Truth + Argument score) x Linkage x Importance x Uniqueness: what this argument adds to the score of '
             'the belief at the top of this page')
STRENGTH = ('S', 'Strength')
# The same word ends a row's line on every kind of page, so the result reads as the result wherever it is (the owner,
# December 2026). What it is the result of differs by the rule the page is scored by, so each has its own hover text.
ROW_TOTAL_TIP = ('sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness: what this reason adds to its side '
                 'of this page')
WORK_TOTAL_TIP = ('Quality x Linkage x Influence x Importance. A work is shown and not counted, so this ranks the works and '
                  'is no part of the Score')
WORK_LINK_TIP = ('The linkage of the work to the belief at the top of this page: how strongly it bears on it, from 0 to 1, '
                 'argued on its linkage page')
INTEREST_TOTAL_TIP = 'Validity x Drives: how much this interest weighs on its side. It ranks this table and is no part of the Score'
TRUTH_COL_TIP = 'The truth score of the claim listed here, on its own page'

# Where a truth score is argued on the page it belongs to: a claim's in the two parts under Is it true?, a belief's from
# its Argument Trees down.
TRUTH_AT = {'claim': '#true', 'belief': '#reasons'}
# The question a linkage page asks opens on what would have to be so, by what is listed.
LINK_IF = {'argument': 'If this were true', 'finding': 'If this were true', 'prediction': 'If this came true', 'work': 'If this work were right'}
# The page that argues one listing's linkage, importance or uniqueness before anybody has opened one of its own: one
# file for every listing, filled in from its address, as respond.html is (render_listing).
LISTING_PAGE = {'link': 'linkage.html', 'imp': 'importance.html', 'uniq': 'uniqueness.html'}

def listing_href(H, c, what, d, home, side='agree', noun='argument'):
    """Where a click on a row's Linkage, Importance or Uniqueness goes: the page that argues it, or the page that asks
    the question of this one listing (`home` is the page the row is filed on). None for a row with no page of its own."""
    if is_page(d.get(what)): return H.p + c.href(d[what])
    if not (is_page(d.get('id')) and d['id'] in c.key and home in c.key): return None
    # the listing's other questions that have a page of their own are named, so the page this opens can link them
    has = ''.join(f'&amp;{w}={esc(c.key[d[w]])}' for w in LISTING_PAGE if is_page(d.get(w)))
    return (f'{H.up}{LISTING_PAGE[what]}?page={esc(c.key[home])}&amp;row={esc(c.key[d["id"]])}'
            + ('&amp;side=disagree' if side == 'disagree' else '') + (f'&amp;as={noun}' if noun != 'argument' else '') + has)

def fact(word, value, letter=None, tip=None, href=None):
    """One labelled number on the line under a row's text. With a letter, the word gives way to it where two tables
    sit side by side on a screen that can hover, and comes back above the letter while the pointer or the keyboard
    is on the letter or its number. A screen reader is given the word either way.

    The page draws the word itself, from the one copy of it in the row. It was once the letter's `title`, which
    left it to the browser: nothing appears until the pointer has rested still for about a second on a letter seven
    pixels wide, some viewers never show a title at all, and the help cursor that went with it put a question mark
    where the word was promised. With a tip, the word carries what it measures as its hover text, for a word whose
    name does not say; the guide page carries the full account."""
    k = f'<abbr class="k" aria-hidden="true">{esc(letter)}</abbr>' if letter else ''
    w = f'<abbr{tip_attr(tip)}>{esc(word)}</abbr>' if tip else esc(word)
    line = f'{k}<span class="w">{w}</span> {value}'
    # the word and its number are one link, so a click on either opens what argues it
    if href: line = f'<a class="fa" href="{href}">{line}</a>'
    return f'<span class="f">{line}</span>'

def factor_line(H, c, d, r, results, lead='', counting=False, strength='', question=False, home=None, noun='argument'):
    """The numbers a row's score is made of, on one line under its text, and what they come to at the end of it.
    With `counting`, the numbers it weighs by in a Score that counts every reason (a finding's Strength last), so
    the weights printed under a page's reasons add up to the Score on its heading.

    They used to be six columns, which took 330 of the 540 pixels a side gets and left the claim 210: a reason of
    thirty words wrapped to eight lines, and every number cell beside it was one line of figures over seven of
    nothing. On the line, the claim has the width of its side and the row is as tall as what it says."""
    # each number is linked whole, word and figure (hrefs, below), so a figure here is plain where a page argues it
    fig = lambda v, i, why: f2(v) if is_page(i) else H.num(v, None, const_label=why)
    truth = fig(r['truth'], d.get('id'), NO_PAGE['truth'] + ('' if counting else ', which contributes 0'))
    rest = (fig(r['link'], d.get('link'), NO_PAGE['linkage']), fig(r['imp'], d.get('imp'), NO_PAGE['importance']),
            fig(r['uniq'], d.get('uniq'), NO_PAGE['uniqueness']))
    if counting and r.get('said', 1) > 1:
        n = r['said']
        rest = rest[:2] + (f'<span class="n" title="Worded nearly the same as {n - 1} other argument{"" if n == 2 else "s"} on this side, '
                           f'so each counts 1/{n} until {new_point_said()}">{f2(r["uniq"])}</span>',)
    below = (f'<span class="n">{sf(r.get("below", 0.0))}</span>'
             if is_page(d.get('id')) and c.kind(d['id']) in ('belief', 'claim') else
             f'<span class="n c"{tip_attr(NO_PAGE["argument"])}>+0.00</span>')
    names, vals = (COUNT_FACTORS, (truth, below) + rest) if counting else (FACTORS, (truth, conf_cell(H, c, d)) + rest)
    if strength: names, vals = names + (STRENGTH,), vals + (strength,)
    side = 'disagree' if r.get('sign', 1) < 0 else 'agree'
    hrefs = {w: listing_href(H, c, what, d, H.pid if home is None else home, side, noun)
             for w, what in (('Linkage', 'link'), ('Importance', 'imp'), ('Uniqueness', 'uniq'))}
    if is_page(d.get('id')):
        hrefs['Truth'] = H.p + c.href(d['id']) + TRUTH_AT.get(c.kind(d['id']), '')
        if c.kind(d['id']) in ('belief', 'claim'): hrefs['Argument score'] = H.p + c.href(d['id']) + TRUTH_AT[c.kind(d['id'])]
    # on a page that counts every reason the words are always spelled out, each with what it measures as hover text:
    # the initials alone left a reader guessing what S and L were
    tip = (lambda w: on_question(COUNT_TIPS[w]) if question and w in COUNT_TIPS else COUNT_TIPS.get(w))
    facts = (''.join(fact(word, v, None, tip(word), hrefs.get(word)) for (_, word), v in zip(names, vals)) if counting else
             ''.join(fact(word, v, letter, href=hrefs.get(word)) for (letter, word), v in zip(names, vals)))
    return '<div class="fx">' + lead + facts + f'<span class="r">{results}</span></div>'

def score_fact(v, word=TOTAL):
    """What a row comes to on a page the row rule scores: the number its table is ranked by."""
    return fact(word, f'<b class="sc">{sf(v)}</b>', tip=ROW_TOTAL_TIP if word == TOTAL else None)

def on_question(tip):
    """A hover text written for a belief or claim page, reworded for a linkage page, whose heading is a question."""
    return (tip.replace('the score of the belief at the top of this page', 'its side of the question at the top of this page')
            .replace('the belief at the top of this page', 'the question at the top of this page')
            .replace('every other belief that lists it', 'every other page that lists it'))

def weighs_fact(r, question=False):
    """What a reason, finding or prediction weighs in a Score that counts every reason: the number its table is
    ranked by, and the one the Score's own working adds up."""
    return fact(TOTAL, f'<b class="sc">{f2(counted_weight(r))}</b>', tip=on_question(TOTAL_TIP) if question else TOTAL_TIP)

def new_point_said():
    """What lets a reason worded nearly as another count in full."""
    return 'somebody argues on a uniqueness page that it is a new point' if 'uniqueness' in TALLY.FROM_THE_DAY else 'a uniqueness page argues otherwise'

def strength_cell(sp):
    """A finding's Strength, 1 + ESIW x ERQ x ERP/100: how many times what a reason with the same four numbers weighs
    it carries, by the kind of source it rests on, its replications and the share of them that agree."""
    st = TALLY.finding_strength(sp)
    e = EV.classify(sp)
    why = (f'1 + {e["esiw"]:g} for the kind of source x {e["erq"]:g} replication{"" if e["erq"] == 1 else "s"} x {e["erp"]:g}% '
           'agreeing: it weighs this many times what a reason does, with no ceiling' if e['key'] else
           'No kind of source is named yet, so it weighs what a reason does')
    return f'<span class="n{"" if e["key"] else " c"}" title="{esc(why)}">{f2(1 + st)}</span>'

def recount_note(r):
    """Under a reason the Score does not count because the same claim is listed again on its side."""
    return ('<div class="src">Listed again on this page, so counted once, where it weighs most.</div>'
            if not r.get('counted', True) else '')


SIMILAR, BETTER = 'Similar arguments', 'Better arguments'
SIMILAR_TIP = ('Arguments on this side that read nearly like this one, or that a uniqueness page compares with it. Each is followed '
               'by its Total score on this page. Uniqueness says how far two of them make one point')
BETTER_TIP = ('Arguments on this side that read nearly like this one, or that a uniqueness page compares with it, and have a higher '
              'Total score on this page')
BETTER_THERE_TIP = ('The arguments on the same side of that page with a higher Total score there than this one has, the three highest first')
BETTER_SHOWN = 3

def total_after(H, pid, r):
    """A listed argument as a link, followed by its Total score where it is listed."""
    return f'<span>{H.a(pid, H.c.standalone(pid))} <span class="nd"><abbr{tip_attr(TOTAL_TIP)}>{TOTAL}</abbr> <span class="n">{f2(counted_weight(r))}</span></span></span>'

def similar_line(H, c, specs_rows, side_rows, i):
    """Under an argument, the arguments on its side that read nearly like it or that a uniqueness page compares with it,
    the strongest first, and ahead of them the ones with a higher Total score than this one has (the owner, December 2026: "we should group
    similar arguments and link to ... 'better arguments'"). Which is better is read from the scores on the page and
    never typed."""
    js = side_rows[i].get('same') or ()
    if not js: return ''
    shown = lambda j: round(counted_weight(side_rows[j]), 2)
    peers = sorted(js, key=lambda j: (-shown(j), j))
    better = [j for j in peers if shown(j) > shown(i)]
    rest = [j for j in peers if j not in better]
    out = []
    for label, tip, group in ((BETTER, BETTER_TIP, better), (SIMILAR, SIMILAR_TIP, rest)):
        if group:
            out.append(f'<div class="src alike"><span class="vl"><abbr{tip_attr(tip)}>{label}:</abbr></span> '
                       + ' '.join(total_after(H, specs_rows[j]['id'], side_rows[j]) for j in group) + '</div>')
    return ''.join(out)

def better_there(H, c, on, pid):
    """On an argument's own page, for a page that lists it: the arguments on the same side there with a higher Total
    score than this one has there. An argument that reads weak is where a reader most needs the way to a better one."""
    if c.kind(on) not in ('belief', 'claim'): return ''
    s = c.stats(on)
    for sec in ('agree', 'disagree'):
        ds, rs = c.specs[on]['args'][sec], s['rows'][sec]
        mine = [round(counted_weight(r), 2) for d, r in zip(ds, rs) if d.get('id') == pid]
        if not mine: continue
        top = sorted((n for n, (d, r) in enumerate(zip(ds, rs)) if is_page(d.get('id')) and d['id'] != pid and d['id'] in c.key
                      and round(counted_weight(r), 2) > max(mine)), key=lambda n: (-round(counted_weight(rs[n]), 2), n))[:BETTER_SHOWN]
        if top:
            return (f'<div class="src alike"><span class="vl"><abbr{tip_attr(BETTER_THERE_TIP)}>{BETTER}:</abbr></span> '
                    + ' '.join(total_after(H, ds[n]['id'], rs[n]) for n in top) + '</div>')
    return ''


def scored_table(H, c, side_rows, specs_rows, headers, key_label, votes=False, counting=False):
    """One side of a two-sided scored table: rank, then the claim with its five factors and its score on a line
    under it. Sorted by score. With `counting`, the four numbers it weighs by and its weight instead, sorted by
    that. With `votes`, a row that is a page carries its vote links under that line, the way the heading line does."""
    if not specs_rows: return ''
    order = weight_order(side_rows) if counting else side_order(side_rows)
    out = ['<table class="scored flat"><tbody>']
    for rank, i in enumerate(order, 1):
        d, r = specs_rows[i], side_rows[i]
        vl = (row_votes(c, d['id'], d, H.pid, more=similar_line(H, c, specs_rows, side_rows, i) if counting else '')
              if votes and is_page(d.get('id')) else '')
        line = (factor_line(H, c, d, r, weighs_fact(r), counting=True) if counting else
                factor_line(H, c, d, r, score_fact(r['score'])))
        out.append(f'<tr><td class="rk">{rank}</td><td class="t">{H.rowtext(d)}{recount_note(r) if counting else repeat_note(r)}'
                   f'{line}{vl}</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)

def evidence_table(H, c, side_rows, specs_rows, bears=None, votes=False, counting=False):
    """An evidence row scores like any other row. "Starts at" is where the finding's own page begins before
    anyone argues with it, set by what it cites: source type, replications and how many of them agreed. EVS is
    the wiki's own unbounded measure of evidentiary strength: shown on the page for comparison, and read by no score.
    With `counting`, it weighs what a reason does times its Strength, and the table is sorted by that weight."""
    if not specs_rows: return ''
    order = weight_order(side_rows) if counting else side_order(side_rows)
    out = ['<table class="scored flat"><tbody>']
    for rank, i in enumerate(order, 1):
        d, r = specs_rows[i], side_rows[i]
        b = r['basis']; sp = c.specs.get(d.get('id')) or {}
        p0 = f'<span class="n{"" if b["grounded"] else " c"}" title="{esc(EV.label(sp, K))}">{f2(b["p0"])}</span>'
        # a finding filed under one of this page's reasons is a row on that reason's page, so that is the page a
        # vote on whether it bears is about
        tag, home = (bears[i] if bears else None) or (None, H.pid)
        on = f'<div class="src">Bears on: {tag or ("this belief" if c.kind(H.pid) == "belief" else "this claim")}</div>'
        # a finding with no source type says so once, in the totals line under the table, and in the title of its
        # Starts at figure; the same sentence under every row was the loudest thing in a draft's ledger
        rests = f'<div class="src">Rests on: {esc(EV.rests(sp))}</div>' if b['grounded'] else ''
        vl = row_votes(c, d['id'], d, home, H.pid, 'finding') if votes and is_page(d.get('id')) else ''
        evs = f'<span class="f"><abbr{tip_attr(EVS_TITLE)}>EVS</abbr> {f2(r["evs"])}</span>'
        if counting:
            line = factor_line(H, c, d, r, weighs_fact(r) + evs, lead=fact('Starts at', p0), counting=True, strength=strength_cell(sp),
                               home=home, noun='finding')
        else:
            line = factor_line(H, c, d, r, score_fact(r['score']) + evs, lead=fact('Starts at', p0), home=home, noun='finding')
        out.append(f'<tr><td class="rk">{rank}</td><td class="t">{H.rowtext(d)}{rests}{on}{recount_note(r) if counting else repeat_note(r)}{line}{vl}</td></tr>')
    return ''.join(out) + '</tbody></table>'

def ledger_with_reasons(H, c, pid, s):
    """The findings filed on this page, plus those filed under its reasons, each saying which it bears on. A
    finding under a reason reaches this page through that reason's truth score, so its row here shows the
    score it earns on the reason's own page and is marked as counted there. A finding filed in more than one of
    these places is one row that names each of them: a poll listed twice reads as two polls. The row keeps the
    figures of the first place, which is this page wherever the finding is filed here."""
    sp = c.specs[pid]
    here = 'this belief' if c.kind(pid) == 'belief' else 'this claim'
    out = {}
    for side in ('for', 'against'):
        specs, rows = list(sp['evid'][side]), list(s['rows'][side])
        out[side] = (specs, rows, [None] * len(specs), {d['id']: n for n, d in enumerate(specs) if is_page(d.get('id'))})
    for side, lst in (('agree', sp['args']['agree']), ('disagree', sp['args']['disagree'])):
        for d in lst:
            if not is_page(d.get('id')): continue
            rs, rst = c.specs[d['id']], c.stats(d['id'])
            reason = H.a(d['id'], c.short(d['id'], 60))
            tag = reason + ' <span class="tk">counted on that page</span>'
            for sec in ('for', 'against'):
                specs, rows, bears, at = out['for' if (sec == 'for') == (side == 'agree') else 'against']
                for ev, r in zip(rs['evid'][sec], rst['rows'][sec]):
                    n = at.get(ev['id']) if is_page(ev.get('id')) else None
                    if n is None:
                        if is_page(ev.get('id')): at[ev['id']] = len(specs)
                        specs.append(ev); rows.append(r); bears.append((tag, d['id']))
                    else:
                        first, home = bears[n] or (here, pid)
                        bears[n] = (f'{first}, and {reason if home == pid else tag}', home)
    (F, RF, BF, _), (A, RA, BA, _) = out['for'], out['against']
    return F, A, RF, RA, BF, BA

def sensitivity_section(H, c, pid):
    """What the answer rests on: every input beneath the page swept from false to true, one at a time."""
    a = c.sens.of(pid)
    if not a['n']: return ''
    out = [H.section('What Would Change the Answer', 'If false and If true are this page’s truth score with that claim held each way, one claim at a time; Move is the distance between them.',
                     GUIDE.link('change'))]
    # the last column tells the inputs apart, so it is left off where every one of them reads the plain "moves it"
    says = any(r['verdict'] != 'moves it' for r in a['rows'])
    out.append('<table class="scored"><thead><tr><th class="rk">#</th><th>Input</th>'
               + ''.join(f'<th{tip_attr(t)}>{esc(h)}</th>' for h, t in GUIDE.SWEEP_COLUMNS.items() if says or h != 'What it does here')
               + '</tr></thead><tbody>')
    for rank, r in enumerate(a['rows'], 1):
        q = r['page']
        out.append(f'<tr><td class="rk">{rank}</td><td class="t">{H.a(q, c.brief(q)[0])} <span class="tk">{esc(KINDNAME[c.kind(q)])}</span></td>'
                   f'<td>{H.num(r["current"], q)}</td><td>{pct(r["conf"])}</td>'
                   f'<td>{f2(r["lo"])}</td><td>{f2(r["hi"])}</td><td class="sc">{f2(r["swing"])}</td>'
                   f'<td>{f2(r["settled_swing"])}</td>'
                   + (f'<td class="u"{tip_attr(GUIDE.VERDICTS[r["verdict"]])}>{esc(r["verdict"])}</td>' if says else '') + '</tr>')
    out.append('</tbody></table>')
    # What is left is the one thing a table cannot say about itself: that it is not the whole list. A count of
    # the rows not shown is a fact about the table; everything else that stood here was narration about it.
    tail = []
    if len(a['all']) > len(a['rows']):
        tail.append(f'{len(a["all"]) - len(a["rows"])} further inputs, ranked after those shown')
    if a['deeper']:
        tail.append(f'{a["deeper"]} inputs sit deeper than {a["depth"]} levels and were not swept')
    out.append((f'<p class="tot">Not shown: {" · ".join(tail)}</p>' if tail else '') + '</section>')
    return ''.join(out)

def two_sided(H, c, left_title, right_title, left_html, right_html, level=3, opposed=True):
    """Every pair of tables on a page, the first side on the left and the second on the right, so wherever a pair is
    for and against, for is on the left (the owner's direction). They stack only where a screen cannot give each 540
    pixels.

    A side is half the page, so a table in it cannot carry a row of figures beside its sentences: those columns do
    not fit and scroll sideways, which hides a column behind a gesture nobody makes. The tables with a row of figures
    (reasons, findings, predictions, costs and benefits, interests, works) print them on a line under each row's text
    (factor_line, figure_line); a short table keeps one narrow Truth column.

    `level` is the heading level of the two sides: 3 under a section's own heading or an h3 part of it, 5 for a
    pair that sits under an h4, so the sides stay beneath the heading they belong to in the page's outline.
    `opposed` is False for a pair that is not for and against (short and long term, more extreme and more moderate),
    whose headings are grey: green and red say which side a table is on. A side with nothing on it has no heading and
    keeps its place, so the other side stays where a reader looks for it."""
    h = f'h{level}'
    side = lambda cls, title, html: f'<div class="side {cls}">' + (f'<{h}>{esc(title)}</{h}>{html}' if html else '') + '</div>'
    return (f'<div class="sides{"" if opposed else " even"}">' + side('agree', left_title, left_html)
            + side('disagree', right_title, right_html) + '</div>')

def figure_line(lead, result=''):
    """The figures of a row that is not scored by the row rule (a cost or benefit, an interest, a work), on one
    line under its text with what the table is ranked by at the end, laid out as factor_line lays out a reason's. A
    cost nobody has priced has nothing to rank by, and its line ends there."""
    return f'<div class="fx">{lead}' + (f'<span class="r">{result}</span>' if result else '') + '</div>'

def readings(d):
    """The reading a criterion predicts if the claim holds, beside the one it predicts if not: for on the left and
    against on the right, like the tables, and one above the other where the cell is too narrow for both."""
    if not (d.get('strengthen') or d.get('weaken')): return ''
    s = (f'<div class="src side-agree">A reading that would strengthen the belief: {esc(d["strengthen"])}</div>'
         if d.get('strengthen') else '<div></div>')
    w = (f'<div class="src side-disagree">A reading that would weaken it: {esc(d["weaken"])}</div>'
         if d.get('weaken') else '<div></div>')
    return f'<div class="reads">{s}{w}</div>'

def simple_rows(H, c, items, extra=None, votes=False, head='Claim', extra_head='', key=None, under=None, score='Truth', line=None):
    """id | text | truth, with an optional extra column function. With `votes`, a row that is a page carries
    its two vote links under its text. The header row names the columns, which is also what labels each cell
    when a phone lays the table out one cell to a line. The rows rank by the truth beside them, or by `key` where the
    table goes by something else. `line` adds what follows a row's own words and `under` what follows its vote links. `score`
    is the name of the number, which on an interest's page is Validity."""
    items = sorted(items, key=key) if key else truth_order(c, items)
    out = [f'<table class="plain"><thead><tr><th>{esc(head)}</th>' + (f'<th>{esc(extra_head)}</th>' if extra else '')
           + f'<th title="{GUIDE.INTEREST_COLUMNS[score] if score in GUIDE.INTEREST_COLUMNS else TRUTH_COL_TIP}">{score}</th></tr></thead><tbody>']
    for d in items:
        said = extra(d) if extra else ''
        if not (d.get('text') or d.get('id') or d.get('advertised') or said): continue
        t = H.num(c.pg(d.get('id'), UNARG), d.get('id'), const_label='Unargued: no page yet')
        ex = f'<td class="ex">{said}</td>' if extra else ''
        vl = (vote_links(c, d['id']) if votes and is_page(d.get('id')) else '') + (under(d) if under else '')
        out.append(f'<tr><td class="t">{H.rowtext(d)}{line(d) if line else ""}{vl}</td>{ex}<td class="n1">{t}</td></tr>')
    if len(out) == 1: return ''
    out.append('</tbody></table>')
    return ''.join(out)


def year_of(when):
    """The year a typed date starts with, for putting the oldest record first: '1789', 'about 350 BC', 'July 1914'. A
    date with no year in it sorts last."""
    m = re.search(r'\b(\d{1,4})\s*(BCE?)?\b(?!.*\d{3})', when or '')
    return (-int(m.group(1)) if m.group(2) else int(m.group(1))) if m else 9999


VIEWS_HERE = '<!--views-->'
# The line of links under a belief's heading: the owner's own words for the parts of a belief page ("Sections:
# Arguments | Evidence | Values | Interests | Assumptions | Criteria | Cost-Benefit | Resolution | Definitions", his
# template of 2026-03-30), each with the anchor of the part it opens, in the order the parts come down the page. A
# page shows only the parts it has.
BELIEF_PARTS = (('Arguments', 'reasons'), ('Evidence', 'evidence'), ('Criteria', 'criteria'), ('Assumptions', 'assumptions'),
                ('Cost-Benefit', 'costs'), ('Interests', 'interests'), ('Values', 'values'), ('Resolution', 'resolution'),
                ('Definitions', 'definitions'))

# The first section of a belief page, and of a claim page, which asks first whether its claim is true.
REASONS_TITLE = {False: 'Argument Trees', True: 'Is it true?'}
# where each question a kind of claim asks is answered, as the section of the page that holds the answer; a question
# answered in the reasons, or on a row's own linkage, importance or uniqueness page, has none
CT_SECTION = {'evidence': 'Evidence Ledger', 'criterion': 'Objective Criteria', 'prediction': 'Testable Predictions',
              'definition': 'Definitions', 'component': 'Logical Anatomy', 'interests': 'Interests, Not Positions',
              'values': 'Interests, Not Positions', 'obstacle': 'Interests, Not Positions', 'upstream': 'General to Specific',
              'downstream': 'General to Specific', 'cba': 'What Acting On This Would Cost and Gain',
              'timing': 'What Acting On This Would Cost and Gain', 'law': 'Legal Framework'}


# where an answer goes, in a reader's words, for the places claim_types.py names by how the tables store them
KINDQ_WHERE = {'evidence': 'Is it verified? on this page', 'linkage': 'the linkage page of each place this prediction is listed',
               'deadline': 'the deadline beside the prediction, stated once'}


def kind_sections(ck):
    """The sections of the page a claim of kind `ck` is asked to fill, by the questions its kind has to answer."""
    return {CT_SECTION[q.files] for q in ck['truth'] if q.files in CT_SECTION}


def kind_questions(c, pid, ck):
    """The questions a claim of its kind has to answer (claim_types.py), each with where its answer is filed and the post
    that files it from this page: what the claim templates list under "1. Is it true?", on the live page. Why each is asked
    is the same on every claim of the kind, so it is on types.html, which the line under the table opens. One question is
    about a listing and not about the claim, whether a prediction would tell the two sides of a belief apart: it is posted
    from the Respond link beside the listing, and is left off a claim no page lists as a prediction."""
    import vocab as V
    key, rows = c.key[pid], []
    predicted = any(respond_noun(c, u, sec, col, pid) == 'prediction' for u, sec, col in c.uses.get(pid, []))
    for q in ck['truth']:
        t = V.BY_ID.get(q.post) if q.post else None
        if t and t['target'] in ('page', 'claim') and t['section']:
            post = github_link([('template', 'contribute.yml'), ('page', key), ('section', t['section']),
                                ('side', t['side'] if t['side'] in ('agree', 'disagree') else 'agree'), ('tag', t['id'])], t['label'])
        elif t:
            if not predicted: continue
            post = 'the Respond link beside each listing, under Where This Page Is Used'
        else:
            post = ''
        rows.append(f'<tr><td class="t">{esc(q.ask)}</td><td>{KINDQ_WHERE.get(q.files) or CT.WHERE[q.files]}</td><td>{post}</td></tr>')
    name = ck['name'].lower()
    return (f'<h3 class="sub">What {"an" if name[0] in "aeiou" else "a"} {esc(name)} claim has to show</h3>'
            '<table class="plain kindq"><thead><tr><th>Question</th><th>Where the answer goes</th><th>Post one</th></tr></thead>'
            '<tbody>' + ''.join(rows) + '</tbody></table>'
            f'<p class="tot">An answer that counts against the claim is a reason to disagree. <a href="../types.html#{ck["id"]}">Why each is asked</a>.</p>')


# what an author can type about a yardstick, beside how it is measured
RATED = ('validity', 'reliability', 'linkage', 'importance')

def rated_by_hand(crit):
    """Which of a yardstick's ratings somebody typed on these criteria, as the sentence that says no score reads them; '' for none."""
    typed = [k.capitalize() for k in RATED if any((d.get(k) or '').strip() for d in crit)]
    return f'{and_(typed)} {"is" if len(typed) == 1 else "are"} typed by the author, not computed, and no score reads {"it" if len(typed) == 1 else "them"}' if typed else ''


# The two halves of Is it true? on a claim page (the owner, December 2026: a click on a reason's Truth "should" show the
# arguments that it "is or isn't 1) logically valid and 2) verified"). They are the two parts a truth score averages:
# the reasons, and the findings and predictions.
VALID_ASKS, VERIFIED_ASKS = '1. Is it logically valid?', '2. Is it verified?'
PREDICTED_TITLE = 'Testable Predictions'

def half_head(title, anchor, wiki=None):
    w = f'<a class="wiki" href="../{wiki[1]}">{esc(wiki[0])} →</a>' if wiki else ''
    return f'<h3 class="sub" id="{anchor}"><span>{esc(title)}</span>{w}</h3>'

def two_parts_line(c, pid, s):
    """What the two halves come to, under them: each part's score with the weight that stands behind it, then the truth
    score they average to, so a reader who came from a Truth of 0.51 sees where the 0.51 is from."""
    tp = VW.truth_parts(c, pid, K)
    if tp['validity'] is None or tp['verification'] is None: return ''
    return (f'<p class="tot" id="two-parts">Logical validity {f2(tp["validity"])} (weight {f2(tp["w_validity"])}) · verification '
            f'{f2(tp["verification"])} (weight {f2(tp["w_verification"])}) · truth {f2(s["truth"])}, their weighted average '
            '(<a href="../method.html#parts">how</a>)</p>')

def evidence_totals(c, pid, s, counting, bears):
    """The lines under a page's findings. `bears` says of each one shown whether it is filed under a reason too, where it weighs on the
    reason's page. A page may show those alone, and then none of its own totals or counts is about anything the reader sees."""
    weigh = lambda sec: sum(counted_weight(r) for r in s['rows'][sec])
    here = 'on this belief' if c.kind(pid) == 'belief' else 'on this claim'
    n = len(s['rows']['for']) + len(s['rows']['against'])
    if not n: return '<p class="tot">Each finding here is filed under a reason and counts on that reason&rsquo;s page.</p>'
    if counting:
        first = (f'<p class="tot">Findings filed {here} weigh {f2(weigh("for"))} for and '
                 f'{f2(weigh("against"))} against' + ('; one filed under a reason counts on that reason&rsquo;s page' if any(bears) else '') + '</p>')
    else:
        first = f'<p class="tot">Weight for {f2(s["supp"])} · weight against {f2(s["weak"])} · net {sf(s["supp"] - s["weak"])}</p>'
    # where the table also shows findings its reasons bring, the counts say which findings they are about
    where, uncl, norep = f'filed {here}' if any(bears) else 'here', s['no_source_type'], s['no_replications']
    if n == 1:
        lacks = ['no source type named yet'] * uncl + ['no replication count recorded, so it counts as one study'] * norep
        note = f'The finding {where} has {" and ".join(lacks) or "a source type and a replication count"}'
    else:
        lacks = [f'{k} of the {n} findings {where} {"has" if k == 1 else "have"} no {what}' for k, what in (
            (uncl, 'source type named yet'), (norep, f'replication count recorded, so {"it" if norep == 1 else "each"} counts as one study')) if k]
        note = '; '.join(lacks) or f'Every finding {where} has a source type and a replication count'
    return first + (f'<p class="tot">Evidence Verification Score {f2(s["evs"])} · supporting {f2(s["evs_for"])} · weakening {f2(s["evs_against"])}, '
                    f'read by no score (<a href="../method.html#evs">how</a>). {note}.</p>')

def prediction_table(H, c, specs_rows, side_rows, counting):
    if not specs_rows: return ''
    out = ['<table class="scored flat pred"><tbody>']
    if counting:
        order = weight_order(side_rows)
    else:
        order = sorted(side_order(side_rows), key=lambda i: (-side_rows[i]['score'] * side_rows[i].get('sign', 1), -side_rows[i]['stake']))
    for d, r in ((specs_rows[i], side_rows[i]) for i in order):
        dl = f'<div class="src">By when, and how it is checked: {esc(d["deadline"])}</div>' if d.get('deadline') else ''
        dl += stake_line(c, H.pid, d, '')
        if is_page(d.get('id')): dl += market_line(c, d['id'])   # a market on Kalshi or Polymarket that asks it
        vl = row_votes(c, d['id'], d, H.pid, noun='prediction') if is_page(d.get('id')) else ''
        if counting:
            line = factor_line(H, c, d, r, weighs_fact(r), counting=True, noun='prediction')
        else:
            line = factor_line(H, c, d, r, score_fact(r['score'], 'Contribution') + fact('At stake', f2(r['stake'])), noun='prediction')
        out.append(f'<tr><td class="t">{H.rowtext(d)}{dl}{recount_note(r) if counting else repeat_note(r)}{line}{vl}</td></tr>')
    return ''.join(out) + '</tbody></table>'

def prediction_totals(s, counting):
    weigh = lambda sec: sum(counted_weight(r) for r in s['rows'][sec])
    diag = f'{pct(s["falsif"])} of predictions are dated and have a linkage reading of 0.50 or more' if s["falsif"] is not None else 'no predictions'
    if counting:
        return f'<p class="tot">Predictions for weigh {f2(weigh("pt"))} · predictions against weigh {f2(weigh("pf"))} · {diag}.</p>'
    return f'<p class="tot">Prediction contribution {sf(s["pred"])} · points at stake {f2(s["stake"])} · {diag}.</p>'


def render_belief(c, pid):
    H = Html(c); H.pid = pid; sp = c.specs[pid]; s = c.stats(pid); k = c.kind(pid)
    # The lines under the reasons, findings and predictions print the inputs of the rule the heading's Score is
    # counted by, so they add up to that Score; under the truth score's rule every reason nobody had argued read 0
    # beneath a belief whose Score read 56%.
    counting = rule_of(c, pid)['id'] == 'count'
    weigh = lambda sec: sum(counted_weight(r) for r in s['rows'][sec])
    o = [head(c, pid, c.short(pid, 80, full=True), json_ld(c, pid))]
    o.append(f'{kind_label(c, k)}<h1>{esc(c.standalone(pid))} {score_button(c, pid)} {vote_links(c, pid, detail=True)}</h1>')
    tk = c.topic_of(pid)
    # The line under the title is one quiet word at the right on a draft, and nothing on a finished page. How the
    # page is filed is for whoever goes looking, so it closes the page (`filed`): the owner, December 2026, of a line
    # that opened "Dewey 791.4": "it needs to be more in the background, right justified or at the bottom of the page".
    meta, filed = [], []
    if tk and dewey(c.topics[tk]): filed.append(f'Dewey {esc(dewey(c.topics[tk]))}')
    filed.append(kind_line(c, pid))
    if k == 'belief' and not c.complete(pid):
        meta.append('<a href="#filed"><span class="dm">draft</span></a>')
        filed.append('Draft. Still needs: ' + esc(', '.join(PUBLISH.missing(sp))))
    who, when = getattr(c, 'proposer', {}).get(c.key[pid], (None, ''))
    if who and k == 'belief':
        filed.append(f'Proposed by <a href="../u/{user_slug(who)}.html">{esc(person_name(c, who))}</a>' + (f' on {esc(when)}' if when else ''))
    # a subject nobody is for or against has no axis, so a position on it means nothing and is not printed
    if sp.get('positivity') is not None and (not tk or c.topic_has_sides(tk)):
        axis = f'<a href="../t/{c.topic_href(tk)}#direction">the topic axis</a>' if tk else 'the topic axis'
        filed.append('<span title="Typed by the author to place this claim on the topic page&apos;s axis. It is a label, not a '
                    f'score: it places the claim on the topic page, and no score reads it.">Position on {axis} (typed, not scored): {sp["positivity"]:+d} on a '
                    '-100 to +100 scale</span>')
    # a prediction read on its own page still has to say by when; the row that makes it holds that line
    dues = {prediction_deadline(c, u, pid) for u, sec, col in c.uses.get(pid, []) if (sec, col) == ('prediction', 'claim_id')} - {''}
    if meta: o.append('<p class="meta">' + ' · '.join(meta) + '</p>')
    if len(dues) == 1: o.append('<p class="due">By when, and how it is checked: ' + esc(dues.pop()) + '</p>')
    o.append(support_scale(c, pid))
    if c.contextual(pid):
        # the page it is listed on is the trail's last link, just above
        o.append(f'<p class="wording"><span class="lab">As listed</span>: “{esc(strip_period(c.text(pid)))}”</p>')
    if k == 'belief': o.append(VIEWS_HERE)
    # ---- scorecard, before the reasons
    if s['basis']['grounded']:
        read0 = ('What this rests on', esc(EV.label(sp, K)))
    else:
        read0 = None
    cap = ''
    if s['held']:
        tied = [d for d in sp.get('components', []) if str(d.get('lb', '')).upper() == 'Y' and is_page(d.get('id'))
                and c.model.caps(d['id']) and abs(c.truth(d['id']) - s['weakest']) < 1e-9]
        if len(tied) > 1:
            cap = (f' Logical validity argues to {f2(s["validity_argued"])}, held at {f2(s["weakest"])} by {len(tied)} load-bearing components tied '
                   'at that level, any one of which holds it: ' + '; '.join(H.a(d['id'], strip_period(c.brief(d['id'])[0])) for d in tied) + '.')
        else:
            cap = f' Logical validity argues to {f2(s["validity_argued"])}, held at {f2(s["weakest"])} by the weakest load-bearing component: {rowref(H, c, s["weakest_comp"])}.'
    gaps = [(n, lab) for n, lab in ((s['nolink'], 'no linkage page'), (s['noimp'], 'no importance page'), (s['nouniq'], 'no uniqueness page')) if n]
    things = 'reason, finding or prediction' if s['nrows'] == 1 else 'reasons, findings and predictions'
    if not s['nrows']: cov = ''
    elif gaps: cov = f'Of the {s["nrows"]} {things} scored here, ' + ', '.join(f'{n} {"has" if n == 1 else "have"} {lab}' for n, lab in gaps) + '.'
    else: cov = (f'The one {things} scored here has' if s['nrows'] == 1 else f'All {s["nrows"]} {things} scored here have') + ' a linkage, importance and uniqueness page.'
    kids = s['children']
    inc = [p for p in kids if not c.stats(p)['complete']]
    if kids:
        cov += (' ' if cov else '') + f'This page reads {len(kids)} other page{"s" if len(kids) != 1 else ""}.'
        cov += (f' {len(inc)} of them {"is" if len(inc) == 1 else "are"} one-sided or empty.' + one_sided(H, c, inc)) if inc else ' All of them have both sides argued.'
    elif cov:
        cov += ' This page reads no other page, so nothing beneath it can move it.'
    kp = c.conf.parts(pid); kv = kp['confidence']
    weak_first = sorted(kp['components'].items(), key=lambda x: x[1])[:2]
    # a line is in the readout when something stands behind its number: a page nothing is filed on has no agree share,
    # no confidence and no coverage to report, and says none of that (the owner: hide what has nothing in it yet)
    read = []
    if s["share"] is not None: read.append(('Agree share of the truth score’s weight', pct(s["share"]) + ' on the agree side, before the starting point.' + cap))
    elif cap: read.append(('Logical validity', cap.strip()))
    # the Score first, worked through by the rule for this kind of debate, then the truth score, which is what the page
    # passes up, so the two are read side by side and neither is a stranger to the other
    rule = rule_of(c, pid)
    # pro against con beside the net (rules doc 14), the working itself in the Score's popover only
    sides = (f' ({f2(s["tally"]["weight_for"])} for, {f2(s["tally"]["weight_against"])} against)'
             if rule['id'] == 'count' and s['nrows'] and not settled_outcome(s) else '')
    read.insert(0, ('Score', f'{score_text(c, pid)}{sides}, by <a href="../{rule["href"]}">{esc(rule["name"].lower())}</a>.'))
    read.insert(1, ('Truth score', f'{f2(s["truth"])}, what this page passes up to any page that lists it as a reason '
                                   '(<a href="../method.html#compared">how the two compare</a>).'))
    oc = s.get('outcome')
    if oc:
        n = len(oc['rows'])
        recorded = f'{n} prediction{"" if n == 1 else "s"} on this page {"has" if n == 1 else "have"} an outcome recorded'
        compare = '(<a href="../method.html#outcome">how</a>)'
        named = lambda r: H.a(r['page'], strip_period(c.standalone(r['page'])))
        if oc['up'] + oc['down'] == 0:
            why = ('the records for and against cancel' if oc['toward'] > 0 else
                   'a record weighs once its finding names the kind of source it rests on')
            read.append(('Truth score, counting what has happened first',
                         f'{recorded}, but what is recorded weighs nothing yet ({why}), so this reading is the truth score, '
                         f'{f2(s["truth"])}. ' + compare))
        else:
            way = 'toward' if oc['up'] > 0 else 'against'
            r0, ties = OUTCOME.lead(c, oc, way)
            net = oc['up'] + oc['down']
            if oc['toward'] > 0 and oc['against'] > 0:
                r1, _ = OUTCOME.lead(c, oc, 'against' if way == 'toward' else 'toward')
                body = (f'The records point both ways. The strongest {way} this belief weighs {f2(oc[way])} ({named(r0)}) and the '
                        f'strongest the other way weighs {f2(oc["against" if way == "toward" else "toward"])} ({named(r1)}), which '
                        f'leaves {f2(net)} of the question settled {way} it, and the truth score keeps the other {f2(oc["rest"])}.')
            else:
                which = 'The strongest is' if ties == 1 else f'{ties} of them weigh the same; one is'
                body = (f'{which} {named(r0)}: what is recorded there settles {f2(net)} of the question {way} this belief, and the '
                        f'truth score keeps the other {f2(oc["rest"])}.')
            if not r0['argued']:
                body += (' How far that prediction tells the two sides apart has not been argued on its linkage page, so it is '
                         'counted in full.')
            elif not (oc['toward'] > 0 and oc['against'] > 0):
                body += f' What is recorded weighs {f2(record_weight(r0, way))}, and the prediction’s Linkage to this belief is {f2(r0["link"])}.'
            read.append(('Truth score, counting what has happened first', f'{pct(oc["after"])} for. {recorded[0].upper() + recorded[1:]}. {body} {compare}'))
    tp = VW.truth_parts(c, pid, K)
    if tp['argued'] or tp['verified'] or cap: read.append(('The two parts of the truth score',
                 f'Logical validity {grey(tp["validity"], tp["argued"])}, the argument-based score · verification '
                 f'{grey(tp["verification"], tp["verified"])}, the test-based score · total {f2(s["truth"])}, the truth score, '
                 f'their average weighted {part_shares(tp)}'
                 + (' · logical validity is held at the weakest premise the claim depends on' if cap else '')
                 + ' (<a href="../method.html#parts">how</a>)'))
    im = VW.importance(c, pid)
    if im:
        read.append(('Importance', f'{grey(im["value"], im["argued"])}, from the most valid interest at stake: {H.a(im["interest"])} '
                     f'({im["listed"]} listed, <a href="../method.html#importance">how</a>)'))
    if kv > 0 or s['nrows']: read.append(('Confidence', pct(kv) + '. Weakest parts: ' + ' · '.join(f'{k.replace("_"," ")} {pct(v)}' for k, v in weak_first)))
    read.append(('Relied on', rank_note(c, pid)))
    if c.engaged.of(pid): read.append(('Engagement', engagement_note(c, pid)))
    if k == 'belief' and s['nrows']:
        cn = consensus_of(c, pid)
        read.append(('Consensus', f'{"Reached" if cn["reached"] else "Not reached"}, {cn["met"]} of {len(cn["tests"])} <a href="#consensus">tests</a> passed.'))
    for side, lab in (('agree', 'Strongest reason for'), ('disagree', 'Strongest reason against')):
        pairs = list(zip(sp['args'][side], s['rows'][side]))
        if pairs and counting:
            d, r = max(pairs, key=lambda x: counted_weight(x[1]))
            read.append((lab, H.rowtext(d, f' <span class="tn"{tip_attr(TOTAL_TIP)}>{TOTAL} {f2(counted_weight(r))}</span>')))
        elif pairs:
            # the one its side's table puts first (side_order), so a reason argued false, which counts for the other
            # side, is never named the strongest one for its own
            i = side_order(s['rows'][side])[0]
            d, r = sp['args'][side][i], s['rows'][side][i]
            read.append((lab, H.rowtext(d, f' <span class="tn" title="Contribution to this page">{sf(r["score"])}</span>')))
    sw = c.sens.of(pid)
    if sw['rows']:
        r0 = sw['rows'][0]
        # an input nobody has argued moves nothing yet, so its two ends read the same: what it could move is said instead
        low, high, later = f2(r0['lo']), f2(r0['hi']), f2(r0['settled_swing'])
        at = f'{low} if false, {high} if true' if low != high else f'by up to {later}, once the work behind it is done' if later != f2(0) else ''
        if at: read.append(('What would move this most', f'Settling {H.a(r0["page"], c.short(r0["page"], 70))}: {at}'))
    if s["mover"]: read.append(('Prediction with the most at stake', esc(s["mover"]) + f' ({f2(s["movval"])} of the truth score at stake)'))
    if s['unit_nets']:
        rg = s['ev_range']
        note = ''
        if rg['no_range']:
            note = (f' · {rg["no_range"]} of the {rg["priced"]} priced costs and benefits have no range')
        elif rg['priced']:
            note = ' · Every priced cost and benefit states a range'
        if s['mixed']:
            body = 'mixed units, no single net: ' + '; '.join(f'{esc(cat)} {smoney(net)}' for cat, net in s['unit_nets'].items())
        else:
            body = sf(s['netev'])
            if s['netev_low'] is not None and s['netev_high'] > s['netev_low'] + 1e-9:
                body += f', between {sf(s["netev_low"])} and {sf(s["netev_high"])} taking every benefit low and every cost high'
            if s['bcr'] is not None: body += f', benefit to cost {f2(s["bcr"])}'
        read.append(('Net expected value', body + left_out(rg) + note))
    if s['dispute']:
        read.append(('Kind of dispute', f'<a href="../method.html#dispute">{esc(s["dispute"])}</a>'
                     + f' · evidence on both sides {pct(s["factual"])} · linkages argued down {pct(s["linkshare"])}'
                     + (f' · value-ranking gap {f2(s["valgap"])}' if s['valgap'] is not None else '')
                     + (f' · ease of resolution {f2(s["ease"])}' if s['ease'] is not None else '')))
    if read0: read.insert(min(2, len(read)), read0)
    if cov: read.append(('Coverage', cov))
    held = book_of(c).invested(c.key[pid]); px = MARKET.price(s['truth'])
    read.append((f'Shares in this {"belief" if k == "belief" else "claim"}',
                 f'<span id="shares">One share for costs {f2(px)} play dollars and one share against costs {f2(1 - px)}</span>. '
                 + (f'Invested so far: {play(held["agree"])} for and {play(held["disagree"])} against, worth '
                    f'{play(held["worth_agree"] + held["worth_disagree"])} at today&rsquo;s price. ' if held['people'] else '')
                 + f'Buy shares: {stake_links(c, pid, "invest", ("for", "against"), here=True)}.{sell_links(c, pid, held, here=True)} '
                 'Play money, which moves no score. <a href="../invest.html">Investing</a>.'))
    if k == 'belief':
        read.append(('My conclusion', f'<a href="../{PERSONAL.PAGE}?page={esc(c.key[pid])}">Work out my own conclusion</a> from my answers and what I value.'))
    read.append(('Bets on this Score', score_bets(c, pid)))
    read.append(('War of ideas', wars_line(c, pid)))
    read.extend(on_exchanges(c, pid))
    read.extend(on_other_sites(c, pid))

    # No score is announced above the arguments. The truth score sits on the heading line; confidence and the
    # weights appear where they come from: under each table, and in the derivation at the end. A number a
    # reader meets before the reasons for it is a verdict, whatever it is called (Rule 1, no top-of-page summary).
    readout = '<dl class="readout">' + ''.join(f'<dt>{esc(k)}</dt><dd>{v}</dd>' for k, v in read) + '</dl>'
    # A part with nothing filed is not rendered and not announced: an empty template row is not a result, and a reader
    # should meet this page's best work first. Each one's name is kept here only to find the Add links for its first
    # entry, which close the page under ADD_PARTS.
    todo = []
    # A claim page opens on whether its claim is true, with the questions its kind of claim has to answer (claim_types.py),
    # as the claim templates do; a belief page opens on its Argument Trees (the owner, December 2026: a claim page wants
    # an "Is this true?" template of its own, not the whole belief layout).
    claim = k == 'claim'
    ck = CT.BY_ID.get(claim_kind(c, pid)[0]) if claim else None
    noun = 'claim' if claim else 'belief'
    trees = REASONS_TITLE[k == 'claim']
    # ---- arguments
    # the caption is the formula of the lines under the reasons, so it waits for a reason to be listed
    listed = bool(sp['args']['agree'] or sp['args']['disagree'])
    LF, LA, LRF, LRA, LBF, LBA = ledger_with_reasons(H, c, pid, s)
    predicted = bool(sp.get('pred_true') or sp.get('pred_false'))
    if claim:
        # the owner, December 2026: a click on a reason's Truth should show the arguments that it is or is not logically
        # valid and is or is not verified, the two parts its truth score averages, so they open the page together
        o.append(H.section(trees, (f'Total score = {GUIDE.COUNT_RULE}' + (
            ', x Strength for a finding. Starts at is where a finding begins before anyone argues with it.' if LF or LA else '.')) if listed or LF or LA or predicted else None,
            GUIDE.link('reasons'), anchor='true'))
        o.append(half_head(VALID_ASKS, 'reasons'))
    elif counting:
        o.append(H.section(trees, f'Total score = {GUIDE.COUNT_RULE}. Linkage and importance are to this {noun} only.' if listed else None,
                           GUIDE.link('reasons'), anchor='reasons'))
    else:
        o.append(H.section(trees, f'Score = {GUIDE.ROW_RULE}. A reason nobody has argued scores 0.' if listed else None, GUIDE.link('reasons'), anchor='reasons'))
    key = c.key[pid]
    o.append(two_sided(H, c, 'Reasons to agree', 'Reasons to disagree',
                       scored_table(H, c, s['rows']['agree'], sp['args']['agree'], None, 'Argument', votes=True, counting=counting) + add_form(H.up, 'argument', 'agree', key),
                       scored_table(H, c, s['rows']['disagree'], sp['args']['disagree'], None, 'Argument', votes=True, counting=counting) + add_form(H.up, 'argument', 'disagree', key),
                       level=4 if claim else 3))
    # with no reason on either side there is nothing to total, so no line says 0.00 of it
    if not (sp['args']['agree'] or sp['args']['disagree']): pass
    elif counting:
        fw = s['factor_weights']; wn = lambda v: f'{v:g}'
        o.append(f'<p class="tot">Reasons for weigh {f2(weigh("agree"))} · reasons against weigh {f2(weigh("disagree"))}</p>')
        o.append(f'<p class="tot" id="factor-weights">Weights for this kind of question ({esc(SR.debate(claim_kind(c, pid)[0])["name"].lower())}): Truth {wn(fw["validity"])} on its '
                 f'argument-based part and {wn(fw["verification"])} on its test-based part · Linkage {wn(fw["linkage"])} · Importance {wn(fw["importance"])} · '
                 f'Uniqueness {wn(fw["uniqueness"])}.</p>')
    else:
        o.append(f'<p class="tot">Weight for {f2(s["pro"])} · weight against {f2(s["con"])} · net {sf(s["pro"] - s["con"])}</p>')
    if claim:
        # the findings and predictions follow the reasons at once: together they are the answer to Is it true?
        o.append(half_head(VERIFIED_ASKS, 'evidence', GUIDE.link('evidence')))
        o.append(two_sided(H, c, 'Supporting', 'Weakening',
                           evidence_table(H, c, LRF, LF, LBF, votes=True, counting=counting),
                           evidence_table(H, c, LRA, LA, LBA, votes=True, counting=counting), level=4))
        if LF or LA: o.append(evidence_totals(c, pid, s, counting, LBF + LBA))
        o.append(add_form(H.up, 'evidence', 'agree', key))
        if predicted:
            o.append(f'<h4 class="sub" id="predictions">{esc(PREDICTED_TITLE)}</h4>')
            o.append(two_sided(H, c, 'Follows if the claim is true', 'Follows if the claim is false',
                               prediction_table(H, c, sp.get('pred_true', []), s['rows']['pt'], counting),
                               prediction_table(H, c, sp.get('pred_false', []), s['rows']['pf'], counting), level=5))
            o.append(prediction_totals(s, counting))
        o.append(add_form(H.up, 'prediction', 'agree', key))
        o.append(two_parts_line(c, pid, s))
    o.append((kind_questions(c, pid, ck) if ck else '') + '</section>')
    dup = [r for r in c.sim.by_parent().get(pid, ()) if not r['uniq']]
    if dup:
        more = f' and {len(dup) - 4} further pair{"s" if len(dup) - 4 != 1 else ""} on this page' if len(dup) > 4 else ''
        o.append('<p class="pair"><span class="lab">Wording overlap, unargued</span>'
                 + '; '.join(f'{H.a(r["a"], strip_period(c.brief(r["a"])[0]))} against {H.a(r["b"], strip_period(c.brief(r["b"])[0]))} ({f2(r["ces"])} alike)' for r in dup[:4])
                 + more + '</p>')
    # ---- what would change the answer
    sens = sensitivity_section(H, c, pid)
    if sens: o.append(sens)
    else: todo.append('What Would Change the Answer')
    # ---- evidence
    if claim: pass
    elif LF or LA:
      if counting:
        o.append(H.section('Evidence Ledger', f'Total score = {GUIDE.COUNT_RULE} x Strength. Starts at is where a finding begins before anyone argues with it.',
                           GUIDE.link('evidence'), anchor='evidence'))
      else:
        o.append(H.section('Evidence Ledger', 'A finding scores as a reason does. Starts at is where a finding begins before anyone argues with it.',
                           GUIDE.link('evidence'), anchor='evidence'))
      o.append(two_sided(H, c, 'Supporting', 'Weakening',
                         evidence_table(H, c, LRF, LF, LBF, votes=True, counting=counting),
                         evidence_table(H, c, LRA, LA, LBA, votes=True, counting=counting)))
      o.append(evidence_totals(c, pid, s, counting, LBF + LBA)
               + add_form(H.up, 'evidence', 'agree', key) + '</section>')
    else: todo.append('Evidence Ledger')
    # ---- objective criteria: the yardstick named before the reading
    crit = [d for d in sp.get('criteria', []) if has(d)]
    if crit:
      said = rated_by_hand(crit)
      fails = ' or '.join(k.capitalize() for k in ('validity', 'linkage') if any((d.get(k) or '').strip() for d in crit))
      o.append(H.section('Objective Criteria', said + (f'; {fails} typed Low marks a criterion as failing' if fails else '') + '.' if said else None,
                         GUIDE.link('criteria'), anchor='criteria'))
      o.append('<table class="plain"><thead><tr><th>Proposed criterion, and the reading each side predicts</th><th>Truth</th><th>Validity</th><th>Reliability</th><th>Linkage</th><th>Importance</th><th>Latest reading</th></tr></thead><tbody>')
      for d in truth_order(c, crit, blank=True):
        score = H.num(c.truth(d['id']), d['id']) if is_page(d.get('id')) else ''
        low = (d.get('validity') or '').lower() == 'low' or (d.get('linkage') or '').lower() == 'low'
        o.append(f'<tr{" class=lowc" if low else ""}><td class="t">{H.rowtext(d)}' + (f'<div class="src">How it is measured: {linked(d["method"])}</div>' if d.get('method') else '')
                 + (vote_links(c, d['id']) if is_page(d.get('id')) else '')
                 + readings(d) + f'</td><td>{score}</td>'
                 + ''.join(f'<td>{esc(d.get(k) or "")}</td>' for k in RATED)
                 + f'<td class="u">{linked(d.get("latest") or "")}</td></tr>')
      o.append('</tbody></table>' + add_form(H.up, 'criterion', 'agree', key) + '</section>')
    else: todo.append('Objective Criteria')
    # ---- predictions
    # ---- falsifiability: the evidence that would strengthen or weaken, as a bet, before any of it exists
    if sp.get('falsify_for') or sp.get('falsify_against'):
      o.append(H.section('Falsifiability Test', None, GUIDE.link('falsify')))
      o.append(two_sided(H, c, 'Evidence that would strengthen', 'Evidence that would weaken', simple_rows(H, c, sp.get('falsify_for', []), votes=True, head='Result'), simple_rows(H, c, sp.get('falsify_against', []), votes=True, head='Result')))
      o.append(add_form(H.up, 'falsify', 'agree', key) + '</section>')
    else: todo.append('Falsifiability Test')
    if claim: pass
    elif predicted:
      if counting:
        o.append(H.section('Testable Predictions', f'Total score = {GUIDE.COUNT_RULE}. Truth is the prediction’s truth score.'
                           + (' A recorded outcome counts first in the Score.' if k == 'belief' else ''),
                           GUIDE.link('predictions'), anchor='predictions'))
      else:
        o.append(H.section('Testable Predictions', f'At stake = {GUIDE.STAKE_RULE}.', GUIDE.link('predictions'), anchor='predictions'))
      o.append(two_sided(H, c, 'Follows if the belief is true', 'Follows if the belief is false', prediction_table(H, c, sp.get('pred_true', []), s['rows']['pt'], counting), prediction_table(H, c, sp.get('pred_false', []), s['rows']['pf'], counting)))
      o.append(prediction_totals(s, counting) + add_form(H.up, 'prediction', 'agree', key) + '</section>')
    else: todo.append('Testable Predictions')
    # ---- anatomy
    parts = [d for d in sp.get('components', []) if has(d)]
    if parts or sp.get('assume_accept') or sp.get('assume_reject') or sp.get('form'):
      o.append(H.section('Logical Anatomy', 'Logical validity cannot exceed the weakest load-bearing component that has its own page and has been argued or sourced.' if parts else '', GUIDE.link('anatomy')))
      if sp.get('form'): o.append(f'<p class="form"><span class="lab">Logical form</span> {esc(sp["form"])}</p>')
      if parts:
        o.append('<table class="plain"><thead><tr><th>Component claim</th><th>Type</th><th>Stated?</th><th>Load bearing (typed)</th><th>Truth</th><th>What it silently assumes</th></tr></thead><tbody>')
        for d in parts:
          lb = str(d.get('lb', '')).upper() == 'Y'
          o.append(f'<tr{" class=lb" if lb else ""}><td class="t">{H.rowtext(d)}</td><td>{esc(d.get("type") or "")}</td><td>{esc(d.get("stated") or "")}</td><td>{"Yes" if lb else "No"}</td><td>{H.num(c.pg(d.get("id"), UNARG), d.get("id"))}</td><td class="u">{esc(d.get("assumes") or "")}</td></tr>')
        o.append('</tbody></table>')
        weakest = f'Weakest load-bearing component {f2(s["weakest"])} · logical' if s['weakest'] is not None else 'Logical'
        o.append(f'<p class="tot">{weakest} validity as argued {f2(s["validity_argued"])}, as counted {f2(s["validity"])} · truth score {f2(s["truth"])}.</p>')
      if sp.get('assume_accept') or sp.get('assume_reject'):
        o.append('<h3 class="sub" id="assumptions">Foundational Assumptions</h3>' + two_sided(H, c, 'Required to Accept This Belief', 'Required to Reject This Belief', simple_rows(H, c, sp.get('assume_accept', []), votes=True), simple_rows(H, c, sp.get('assume_reject', []), votes=True)))
      o.append(forms_grid(H.up, key, ('component', 'assumption'), first=False) + '</section>')
    else: todo.append('Logical Anatomy')
    # ---- cost-benefit
    def cba_table(items, who_label):
        out = ['<table class="scored flat"><tbody>']
        # Rule 8: ranked by expected value, the highest first; one with no estimate follows those that have one, ranked by
        # the number its line does show, its Likelihood
        for d, t, e, lo, hi in sorted(items, key=lambda x: (x[2] is None, -(x[2] or 0), -round(x[1], 2) if x[2] is None else 0)):
            who = H.a(d['who']) if is_page(d.get('who')) else esc(d.get('who_text') or '')
            typed = lambda *cols: all(isinstance(d.get(k_), (int, float)) for k_ in cols)
            # a figure nobody has typed is not on the line, and neither is what it would have come to
            est = fact('Estimate', f'<span class="n">{money(float(d["magnitude"]))}</span>') if typed('magnitude') else ''
            # one end typed alone sets one end of the band beside the expected value, so the line says which
            rng = (fact('Range', f'<span class="n">{money(float(d["mag_low"]))} to {money(float(d["mag_high"]))}</span>') if typed('mag_low', 'mag_high') else
                   ''.join(fact(end, f'<span class="n">{money(float(d[k_]))}</span>') for k_, end in (('mag_low', 'Low end'), ('mag_high', 'High end')) if typed(k_)))
            evc = '' if e is None else fact('Expected value', f'<b class="sc">{money(e)}</b>' + (
                '' if lo is None or hi is None or hi <= lo + 1e-9 else f' <span class="u">({money(lo)} to {money(hi)})</span>'))
            sub = ((f'<div class="src">Measured in: {esc(d["category"])} · Category: <a href="{H.up}method.html#categories">{esc(VW.category_of(d["category"]))}</a></div>'
                    if d.get('category') else '') + (f'<div class="src">{who_label}: {who}</div>' if who else ''))
            vl = vote_links(c, d['id']) if is_page(d.get('id')) else ''
            line = figure_line(est + rng + fact('Likelihood', H.num(t, d.get('id'))), evc)
            out.append(f'<tr><td class="t">{H.rowtext(d)}{sub}{line}{vl}</td></tr>')
        if not items: return ''
        return ''.join(out) + '</tbody></table>'
    gains = s['cba']['ben'] + s['cba']['cos']
    if gains or sp.get('short') or sp.get('long'):
      priced = [r for r in gains if r[2] is not None]
      ranged = any(isinstance(r[0].get(k_), (int, float)) for r in priced for k_ in ('mag_low', 'mag_high'))
      o.append(H.section('Cost-Benefit Analysis', f'Expected value = estimate x Likelihood; the author types each estimate in its own units{", with a range where one is stated" if ranged else ""}; an estimate with no source is a guess.' if priced else
                         'Likelihood is the truth score of each one’s own page.' if gains else None, GUIDE.link('costs'), anchor='costs'))
      if gains: o.append(two_sided(H, c, 'Potential Benefits', 'Potential Costs', cba_table(s['cba']['ben'], 'Who gains'), cba_table(s['cba']['cos'], 'Who pays')))
      filed_by_unit = [r for r in VW.cba_rows(c, pid) if r['unit']]
      if filed_by_unit:
        o.append('<h3 class="sub">Totals for each category</h3>' + category_table(VW.category_totals(filed_by_unit))
                 + '<p class="tot">Each is filed by the unit it is counted in (<a href="../method.html#categories">the list</a>)'
                 + (f'; expected values {"cover what has an estimate and " if len(priced) < len(gains) else ""}add only within one unit' if priced else '')
                 + ('; one with no unit is in no category' if len(filed_by_unit) < len(gains) else '') + '.</p>')
      # each unit held by one interest alone is a line of Who gains, who pays, unit and all, so it is not said twice
      holders = {(r[0].get('category'), r[0].get('who')) for r in priced}
      listed = {r['id'] for r in sp.get('int_sup', []) + sp.get('int_opp', []) if is_page(r.get('id'))}
      twice = (all(w in listed for _, w in holders) and len({u for u, _ in holders}) == len(holders) == len({w for _, w in holders}))
      if s['unit_nets'] and not twice:
        o.append('<h3 class="sub">Net by unit</h3><table class="plain whole"><thead><tr><th>Units</th><th>Benefits, expected value</th><th>Costs, expected value</th><th>Net</th></tr></thead><tbody>')
        for cat, b, x in s['catnet']:
            if cat in s['unit_nets']: o.append(f'<tr><td class="t">{esc(cat)}</td><td>{money(b)}</td><td>{money(x)}</td><td class="sc">{smoney(s["unit_nets"][cat])}</td></tr>')
        o.append('</tbody></table>')
    # who gains, who pays
      ints = [r['id'] for r in sp.get('int_sup', []) + sp.get('int_opp', []) if is_page(r.get('id'))]
      who_rows = []
      if ints:
        for ip in ints:
            bs = [(b, e) for b, _, e, _, _ in s['cba']['ben'] if b.get('who') == ip and e is not None]
            xs = [(x, e) for x, _, e, _, _ in s['cba']['cos'] if x.get('who') == ip and e is not None]
            units = {b.get('category') for b, _ in bs} | {x.get('category') for x, _ in xs}
            if not bs and not xs: continue
            bsum, xsum = sum(e for _, e in bs), sum(e for _, e in xs)
            one = lambda rows: len({r.get('category') for r, _ in rows}) <= 1
            net = ('' if len(units) != 1 else (sf(bsum - xsum) if abs(bsum - xsum) < 100 else ('+' if bsum - xsum >= 0 else '') + money(bsum - xsum)))
            unit = f'<div class="src">Measured in: {esc(next(iter(units))) if len(units) == 1 else "more than one unit, which do not add"}</div>'
            # who gains or pays in more than one unit still gains or pays, so that cell says so and its column stays
            added = lambda rows, total: money(total) if one(rows) else (
                f'<span class="c" title="These do not add. Each is on a line of its own above.">in {len({r.get("category") for r, _ in rows})} units</span>')
            who_rows.append(f'<tr><td class="t">{H.a(ip)}{unit}</td><td>{added(bs, bsum) if bs else ""}</td><td>{added(xs, xsum) if xs else ""}</td>'
                            + (f'<td class="sc">{net or MIXED}</td>' if bs and xs else '<td></td>') + '</tr>')
      if who_rows:
        o.append('<h3 class="sub">Who gains, who pays (by interest)</h3><table class="plain whole"><thead><tr><th>Interest</th><th>Benefits, expected value</th><th>Costs, expected value</th><th>Net</th></tr></thead><tbody>'
                 + ''.join(who_rows) + '</tbody></table>')
      if sp.get('short') or sp.get('long'):
        o.append('<h3 class="sub">Short vs. Long-Term</h3>' + two_sided(H, c, 'Short-Term (0-2 years)', 'Long-Term (5+ years)', simple_rows(H, c, sp.get('short', []), votes=True), simple_rows(H, c, sp.get('long', []), votes=True), opposed=False))
      o.append(add_form(H.up, 'cba', 'agree', key, first=not gains) + forms_grid(H.up, key, ('short_term', 'long_term'), first=not (sp.get('short') or sp.get('long'))) + '</section>')
    else: todo.append('Cost-Benefit Analysis')
    # ---- interests and conflict
    mark = len(o)
    o.append(H.section('Interests, Not Positions', None, GUIDE.link('interests'), anchor='interests'))
    present = set()
    if sp.get('values'):
        present.add('value')
        o.append('<h3 class="sub" id="values">Core Values Conflict</h3><table class="plain"><thead><tr><th>Value</th><th>Supporters rank</th><th>Opponents rank</th><th>Gap</th><th>Why the rankings differ</th></tr></thead><tbody>')
        gap = lambda v: abs(v['srank'] - v['orank']) if isinstance(v.get('srank'), int) and isinstance(v.get('orank'), int) else ''
        # Rule 8: the widest gap first, and a value with a rank nobody has typed last
        for v in sorted(sp['values'], key=lambda v: 1 if gap(v) == '' else -gap(v)):
            g = gap(v)
            o.append(f'<tr><td class="t">{esc(v.get("value"))}{H.filed(v)}</td><td>{esc(v.get("srank"))}</td><td>{esc(v.get("orank"))}</td><td>{g}</td><td class="u">{esc(v.get("why"))}</td></tr>')
        shifts = [v for v in sp['values'] if (v.get('shift') or '').strip()]
        o.append('</tbody></table>'
                 + ('<p class="tot"><strong>What would shift these rankings?</strong> ' + '; '.join(f'{esc(v.get("value"))}: {esc(v["shift"])}' for v in shifts) + '</p>' if shifts else '')
                 + {0: '', 1: '<p class="tot">The ranks are typed by the author.</p>', 2: '<p class="tot">The two rank columns are typed by the author.</p>'}[
                     sum(any(isinstance(v.get(x), int) for v in sp['values']) for x in ('srank', 'orank'))]
                 + add_form(H.up, 'value', 'agree', key))
    def int_table(items):
        rows, best = [], None
        # typed by a person, so it is shown only with its source (Rule 6)
        share = lambda d: (f'<div class="src">Prevalence (typed): {esc(d["prevalence"])} ({esc(d["prevalence_source"])})</div>'
                           if (d.get('prevalence') or '').strip() and (d.get('prevalence_source') or '').strip() else '')
        for d in items:
            if not is_page(d.get('id')):
                # one filed in words has no page to argue it on, so no figure, and it follows those that have one
                if (d.get('text') or '').strip(): rows.append((-1.0, f'<tr><td class="t">{H.rowtext(d)}{share(d)}</td></tr>'))
                continue
            v, dr = c.truth(d['id']), c.pg(d.get('drives'), UNARG); isp = c.specs[d['id']]
            mb = f'<div class="src">Value it serves: {esc(isp["value"])}</div>' if (isp.get('value') or '').strip() else ''
            if isp.get('measured'): mb += f'<div class="src">Measured by: {linked(isp["measured"])}</div>'
            mb += share(d)
            line = figure_line(fact('Validity', H.num(v, d['id']), tip=GUIDE.INTEREST_COLUMNS['Validity'])
                               + fact('Drives', H.num(dr, d.get('drives'), const_label='No driver page yet, reads 0.5'), tip=GUIDE.INTEREST_COLUMNS['Drives']),
                               fact('Interest score', f'<b class="sc">{f2(v * dr)}</b>', tip=INTEREST_TOTAL_TIP))
            rows.append((v * dr, f'<tr><td class="t">{H.rowtext(d)}{mb}{line}{vote_links(c, d["id"])}</td></tr>'))
            if best is None or v * dr > best[1]: best = (d, v * dr, v, dr)
        # Rule 8: strongest first, so the rows folded past the fifth are the weakest; a tie keeps the order typed
        out = ['<table class="scored flat"><tbody>'] + [r_ for _, r_ in sorted(rows, key=lambda x: -x[0])]
        if not rows: return '', best
        low = low_validity(c, items)
        out.append('</tbody></table>')
        if low: out.append('<p class="tot"><strong>Pretextual or low validity</strong>: ' + ', '.join(H.a(d['id'], strip_period(c.text(d['id']))) for d in low) + '.</p>')
        return ''.join(out), best
    lt, lb = int_table(sp.get('int_sup', [])); rt, rb = int_table(sp.get('int_opp', []))
    if lt or rt:
        present.add('interest')
        o.append('<h3 class="sub">Interests and Motivations</h3>' + two_sided(H, c, 'Supporters', 'Opponents', lt, rt) + add_form(H.up, 'interest', 'agree', key))
    if sp.get('interests'):
        o.append(f'<h3 class="sub">{NO_SIDE_YET}</h3>' + simple_rows(H, c, sp['interests'], votes=True, head='Interest', score='Validity'))
    if sp.get('shared') or (lb and rb): o.append('<h3 class="sub">Shared and Conflicting Interests</h3>')
    if sp.get('shared'):
        present.add('shared_interest')
        o.append(simple_rows(H, c, sp['shared'], extra=lambda d: esc(d.get('direction') or ''), votes=True, head='Shared interest', extra_head='A direction both could take') + add_form(H.up, 'shared_interest', 'agree', key))
    if lb and rb:
        a, b = lb[1], rb[1]
        o.append(f'<p class="pair"><span class="lab">Primary conflict pair (the highest Validity x Drives on each side)</span> {H.a(lb[0]["id"], strip_period(c.text(lb[0]["id"])))} ({f2(lb[2])} x {f2(lb[3])}) against {H.a(rb[0]["id"], strip_period(c.text(rb[0]["id"])))} ({f2(rb[2])} x {f2(rb[3])}). {pct(a / (a + b)) if a + b else ""} of the paired weight sits on the supporting side.</p>')
    if sp.get('motives_sup') or sp.get('motives_opp'):
        present.add('motive')
        def actual(d):
            ev = (d.get('evidence') or '').strip()
            adv = (d.get('advertised') or '').strip()
            shown = c.text(d['id']) if is_page(d.get('id')) else d.get('text') or adv
            said = f'<div><span class="lab">Advertised</span> {esc(adv)}</div>' if adv and adv.split() != shown.split() else ''
            act = f'<span class="lab">Actual</span> {esc(d["actual"])}' if said and d.get('actual') else esc(d.get('actual') or '')
            return said + act + (f'<div class="src">Evidence for divergence: {esc(ev)}</div>' if ev else '')
        def heads(rows):
            both = any(d.get('advertised') and (is_page(d.get('id')) or d.get('text')) for d in rows)
            return {'head': 'Motive' if both else 'Advertised', 'extra_head': 'Advertised and actual' if both else 'Actual'}
        o.append('<h3 class="sub">Advertised vs. Actual Motivations</h3>' + two_sided(H, c, 'Supporters', 'Opponents', simple_rows(H, c, sp.get('motives_sup', []), extra=actual, votes=True, **heads(sp.get('motives_sup', []))), simple_rows(H, c, sp.get('motives_opp', []), extra=actual, votes=True, **heads(sp.get('motives_opp', [])))) + add_form(H.up, 'motive', 'agree', key))
    if sp.get('disputes'):
        present.add('dispute')
        o.append('<h3 class="sub">Dispute types</h3><table class="plain"><thead><tr><th>Type</th><th>What exactly is disputed</th><th>What would move it</th></tr></thead><tbody>')
        for d in sp['disputes']:
            name = dispute_name(d)
            lead = ' <span class="lab">leading here</span>' if name == s['dispute'] else ''
            o.append(f'<tr><td class="t">{esc(name)}{lead}{H.filed(d)}</td><td class="u">{esc(d.get("what") or "")}</td><td class="u">{esc(d.get("move") or "")}</td></tr>')
        marked = any(dispute_name(d) == s['dispute'] for d in sp['disputes'])
        o.append('</tbody></table><p class="tot">'
                 + ('The kind marked leading here is computed from the tables above. ' if marked else
                    ('The kind leading here, computed from the tables above: ' + esc(s['dispute']) + '. ' if s['dispute'] else '')
                    + ('No one kind leads the others by 0.1, so none is marked. ' if s['dispute'] == 'Mixed dispute' else ''))
                 + 'A definitional dispute is not computed.</p>' + add_form(H.up, 'dispute', 'agree', key))
    # the owner's Resolution (his template of 2026-03-30): compromise, obstacles and biases together under one heading,
    # the one the line of links opens, with each part's own heading below it. What each side does with no agreement comes
    # right after the compromises, because a compromise is held against it
    if any(sp.get(k_) for k_ in ('compromise', 'alt_sup', 'alt_opp', 'obst_sup', 'obst_opp', 'bias_sup', 'bias_opp')):
        o.append('<h3 class="sub" id="resolution">Resolution</h3>')
    if sp.get('compromise'):
        present.add('compromise')
        o.append('<h4 class="sub">Best Compromise Solutions</h4>' + simple_rows(H, c, sp['compromise'], extra=lambda d: esc(d.get('premise') or '') + (f'<div><span class="lab nb">Why difficult</span> {esc(d["difficult"])}</div>' if d.get('difficult') else ''), votes=True, head='Compromise', extra_head='What it rests on') + add_form(H.up, 'compromise', 'agree', key))
    if sp.get('alt_sup') or sp.get('alt_opp'):
        present.add('alternative')
        o.append('<h4 class="sub">Best Alternative to a Negotiated Agreement</h4>' + two_sided(H, c, 'Supporters', 'Opponents', simple_rows(H, c, sp.get('alt_sup', []), votes=True), simple_rows(H, c, sp.get('alt_opp', []), votes=True), level=5)
                 + '<p class="tot">What each side would do if nothing is agreed. A compromise holds only if it beats both.</p>' + add_form(H.up, 'alternative', 'agree', key))
    if sp.get('obst_sup') or sp.get('obst_opp'):
        present.add('obstacle')
        o.append('<h4 class="sub">Primary Obstacles to Resolution</h4>' + two_sided(H, c, 'For supporters', 'For opponents', simple_rows(H, c, sp.get('obst_sup', []), votes=True), simple_rows(H, c, sp.get('obst_opp', []), votes=True), level=5) + add_form(H.up, 'obstacle', 'agree', key))
    if sp.get('bias_sup') or sp.get('bias_opp'):
        present.add('bias')
        o.append('<h4 class="sub">Biases</h4>' + two_sided(H, c, 'Affecting Supporters', 'Affecting Opponents', simple_rows(H, c, sp.get('bias_sup', []), votes=True), simple_rows(H, c, sp.get('bias_opp', []), votes=True), level=5) + add_form(H.up, 'bias', 'agree', key))
    missing = [x for x in FORM_SECTIONS['Interests, Not Positions'] if x not in present]
    if missing: o.append('<p class="fine">Not here yet, and each takes a first entry:</p>' + forms_grid(H.up, key, missing))
    o.append('</section>')
    if not has_interests(sp):
        del o[mark:]; todo.append('Interests, Not Positions')
    # ---- media, law, up/down, similar, definitions, people
    def media_table(items, side='agree'):
        rows_ = []
        for d in items:
            mp = d.get('id') if is_page(d.get('id')) and c.kind(d['id']) == 'media' else None
            typ = c.specs[mp].get('typ') if mp else d.get('type')
            bears = c.pg(d.get('link'), DEFLINK); q = c.truth(mp) if mp else UNARG; im = (c.stats(mp)['impact'] if mp else UNARG) or UNARG; imp = c.pg(d.get('imp'), DEFIMP)
            vl = row_votes(c, mp, d, H.pid, noun='work') if mp else ''
            sc = (q if counting else 2 * q - 1) * bears * im * imp
            at = lambda what: listing_href(H, c, what, d, pid, side, 'work')
            bears_f = fact('Linkage', f2(bears) if is_page(d.get('link')) else H.num(bears, None), tip=WORK_LINK_TIP, href=at('link'))
            line = figure_line((fact('Type', esc(typ)) if typ else '') + bears_f + fact('Quality', H.num(q, mp))
                               + fact('Influence', H.num(im, mp)) + fact('Importance', f2(imp) if is_page(d.get('imp')) else H.num(imp, None), href=at('imp')),
                               fact(TOTAL, f'<b class="sc">{f2(sc)}</b>', tip=WORK_TOTAL_TIP) if counting else score_fact(sc))
            rows_.append((sc, f'<tr><td class="t">{H.rowtext(d)}{line}{vl}</td></tr>'))
        if not rows_: return ''
        out = ['<table class="scored flat"><tbody>'] + [r_ for _, r_ in sorted(rows_, key=lambda x: -x[0])]
        return ''.join(out) + '</tbody></table>'
    mark = len(o)
    o.append(H.section('Media Resources', ('Total score = Quality x Linkage x Influence x Importance.' if counting else 'Total score = (2 x Quality - 1) x Linkage x Influence x Importance.')
                       + ' These works are shown, not counted.', GUIDE.link('media')))
    o.append(two_sided(H, c, 'Supporting', 'Weakening', media_table(sp.get('media_for', [])), media_table(sp.get('media_against', []), 'disagree')) + add_form(H.up, 'media', 'agree', key) + '</section>')
    if not (sp.get('media_for') or sp.get('media_against')):
        del o[mark:]; todo.append('Media Resources')
    mark = len(o)
    o.append(H.section('Legal Framework', 'These laws are shown, not counted; a statute filed as a finding counts as a primary official record.', GUIDE.link('law')))
    o.append(two_sided(H, c, 'Supporting Laws', 'Contradicting Laws', simple_rows(H, c, sp.get('law_for', []), votes=True, head='Law or ruling'), simple_rows(H, c, sp.get('law_against', []), votes=True, head='Law or ruling')) + add_form(H.up, 'law', 'agree', key) + '</section>')
    if not (sp.get('law_for') or sp.get('law_against')):
        del o[mark:]; todo.append('Legal Framework')
    mark = len(o)
    o.append(H.section('General to Specific Belief Mapping', None, GUIDE.link('general')))
    def mapped(part):
        # the linkage of one belief to another is shown at both ends where a linkage page argues it, and no Score reads it
        def link(d):
            pair = (pid, d.get('id')) if part.startswith('down') else (d.get('id'), pid)
            return PERSONAL.connections(c).get(pair, (0, None))[1]
        items = sp.get(part, [])
        return simple_rows(H, c, items, votes=True, extra_head='Linkage',
                           extra=(lambda d: H.num(c.link_shown(link(d)), link(d)) if link(d) else '') if any(map(link, items)) else None)
    if sp.get('up_for') or sp.get('up_against'):
        o.append('<h3 class="sub">Upstream (More General)</h3>' + two_sided(H, c, 'Support', 'Oppose', mapped('up_for'), mapped('up_against')))
    if sp.get('down_for') or sp.get('down_against'):
        o.append('<h3 class="sub">Downstream (More Specific)</h3>' + two_sided(H, c, 'Support', 'Oppose', mapped('down_for'), mapped('down_against')))
    o.append(forms_grid(H.up, key, ('upstream', 'downstream'), first=False) + '</section>')
    if not any(sp.get(k) for k in ('up_for', 'up_against', 'down_for', 'down_against')):
        del o[mark:]; todo.append('General to Specific Belief Mapping')
    if sp.get('similar_extreme') or sp.get('similar_moderate'):
        o.append(H.section('Similar Beliefs', 'Equivalence near 1 means a merge candidate, not a new page.', GUIDE.link('similar')))
        def eq(d):
            # Rule 6: with no equivalence page there is no number to show, so the cell holds only the link to the
            # post that would open one, and never the starting constant as if it were a reading
            if is_page(d.get('equiv')): return H.num(c.truth(d['equiv']), d['equiv'])
            argue = (f' <a class="argue" href="../vocab.html?page={esc(key)}&amp;row={esc(c.key[d["id"]])}#uniq" rel="nofollow">'
                     'post whether it is the same claim</a>' if is_page(d.get('id')) and d['id'] in c.key else '')
            return argue
        by_equiv = lambda d: (-c.truth(d['equiv']) if is_page(d.get('equiv')) else 1, -round(c.pg(d.get('id'), UNARG), 2))
        o.append(two_sided(H, c, 'More extreme', 'More moderate', simple_rows(H, c, sp.get('similar_extreme', []), extra=eq, votes=True, head='Wording', extra_head='Equivalence', key=by_equiv), simple_rows(H, c, sp.get('similar_moderate', []), extra=eq, votes=True, head='Wording', extra_head='Equivalence', key=by_equiv), opposed=False) + add_form(H.up, 'similar', 'agree', key) + '</section>')
    else: todo.append('Similar Beliefs')
    o.append(wordings(H, c, pid))
    o.append(used_on(H, c, pid))
    o.append(history_section(H, c, pid))
    if sp.get('definitions'):
        o.append(H.section('Definitions', None, GUIDE.link('definitions'), anchor='definitions'))
        # blank, not 0.50, for a definition no page argues (Rule 6)
        argued = any(is_page(d.get('id')) for d in sp['definitions'])
        dscore = lambda d: f'<td class="n1">{H.num(c.truth(d["id"]), d["id"]) if is_page(d.get("id")) else ""}</td>' if argued else ''
        o.append('<table class="plain"><thead><tr><th>Term</th><th>What it means here</th>' + ('<th>Truth</th>' if argued else '') + '</tr></thead><tbody>' + ''.join(f'<tr><td class="t"><strong>{esc(d.get("term"))}</strong>{H.filed(d)}</td><td class="u">{esc(d.get("definition"))}</td>{dscore(d)}</tr>' for d in truth_order(c, sp['definitions'], blank=True)) + '</tbody></table>' + add_form(H.up, 'definition', 'agree', key) + '</section>')
    else: todo.append('Definitions')
    if sp.get('people_for') or sp.get('people_against'):
        o.append(H.section('People on the Record', 'Who holds a belief never changes its score.', GUIDE.link('people')))
        sides = [sp.get('people_for', []), sp.get('people_against', [])]
        first = [[d for d in s if d.get('earliest')] for s in sides]
        rest = [[d for d in s if not d.get('earliest')] for s in sides]
        if any(first):
            when = dict(votes=True, head='Who, and what they said', extra=lambda d: esc(d['earliest']), extra_head='When', key=lambda d: year_of(d['earliest']))
            o.append('<h3 class="sub">Earliest Found</h3>' + two_sided(H, c, 'Earliest found agreeing', 'Earliest found disagreeing', *(simple_rows(H, c, s, **when) for s in first)))
        if any(rest):
            o.append(two_sided(H, c, 'On record agreeing', 'On record disagreeing', *(simple_rows(H, c, s, votes=True, head='Who, and what they said') for s in rest)))
        o.append(add_form(H.up, 'person', 'agree', key) + '</section>')
    else: todo.append('People on the Record')
    # every empty part keeps its form, so a link to one is never dead and anything can still be started
    forms = [s_ for n in todo for s_ in FORM_SECTIONS.get(n, ())]
    # A part nothing is filed in is not shown and not listed as missing (the owner, December 2026, of a table that
    # read "Evidence Ledger: no findings cited yet": "Don't do this. Just hide fields that don't have findings yet.").
    # What stays is the Add link for its first entry, so anything can still be started.
    o.append(H.section(ADD_PARTS, None, GUIDE.link('todo')))
    if forms: o.append(forms_grid(H.up, key, forms))
    o.append(f'<p class="fine">{elsewhere_link(c, pid)}</p></section>')
    gaps = page_gaps(H, c, pid)
    if gaps:
        o.append(H.section('What this page needs right now', None, GUIDE.link('needs')))
        o.append('<table class="plain"><thead><tr><th class="rk">#</th><th>The gap</th><th>Where it goes</th><th>Who is best placed to fill it</th></tr></thead><tbody>'
                 + ''.join(f'<tr><td class="rk">{i}</td><td class="t">{g}</td><td class="u"><a href="#{anchor}">{esc(w)}</a></td><td class="u">{esc(who)}</td></tr>' for i, (g, w, who, anchor) in enumerate(gaps, 1)) + '</tbody></table></section>')
    if k == 'belief' and s['nrows']: o.append(consensus_section(H, c, pid))
    o.append(H.section('What the numbers are made of', GREY_KEY if '<span class="g"' in readout else None, GUIDE.link('numbers'), anchor='numbers'))
    o.append(readout)
    o.append('</section>')
    if k == 'belief':
        # the owner's own words for the parts of a belief page, from his template of 2026-03-30, each a plain link to
        # that part and only to a part this page has, so no link is dead
        built = ''.join(o)
        here = [(t, a) for t, a in BELIEF_PARTS if f' id="{a}"' in built]
        o[o.index(VIEWS_HERE)] = ('<p class="views">' + ' · '.join(f'<a href="#{a}">{esc(t)}</a>' for t, a in here) + '</p>') if len(here) > 1 else ''
    if k == 'belief': o.append(share_section(c, pid))
    o.append(market_question(H, c, pid))
    o.append(checks_section(H, c, pid))
    # the working of a score nothing stands behind is a table of zeros and starting points, so it waits for a first entry
    o.append(engine_table(H, c, pid))
    o.append(contribute_footer(H, c, take_part(H.up, 'belief' if k == 'belief' else 'claim', key)))
    if k == 'belief' and tk:
        o.append(H.section('Related Beliefs', f'Filed under <a href="../t/{c.topic_href(tk)}">{esc(c.topics[tk]["name"])}</a>.', GUIDE.link('related'), raw=True))
        near = by_score(c, c.topic_beliefs(tk))
        if len(near) > 1:
            o.append('<ol class="sibs">' + ''.join(
                (f'<li class="u">{esc(c.standalone(b))} (this page)' if b == pid else f'<li>{H.a(b, c.standalone(b))}')
                + f'{draft_mark(c, b)} <span class="tn" title="Score">{score_text(c, b)}</span></li>' for b in near) + '</ol>')
        o.append(add_form(H.up, 'belief', topic=tk) + '</section>')
    o.append(filed_line(filed) + help_line(H.up) + credit(c, H.up))
    o.append(score_panel(H, c, pid))
    o.append(contribute_script(H.up, key, o))
    o.append(FOOT)
    return ''.join(o)

PUBLIC = ADDRESS.SITE
# What the names in a page's structured data mean: schema.org's own, then this site's (vocab.CONTEXT, written once to
# data/ise-context.jsonld). A program follows the address, and one that knows only schema.org reads the first.
LD_CONTEXT = [{'@vocab': 'https://schema.org/'}, PUBLIC + 'data/ise-context.jsonld']

def consensus_of(c, pid):
    """The five tests of consensus and its two strengths for a belief page (consensus.py), read from what is filed on
    the page and on every page beneath it. Nothing here goes back into a number."""
    memo = c.__dict__.setdefault('_consensus', {})
    if pid in memo: return memo[pid]
    # only what argues the belief: its reasons, findings and predictions, the page behind each one's linkage, importance
    # and uniqueness, and the same beneath those. A more general belief it links, or a definition, tests nothing here.
    below = c.__dict__.get('_argued_below')
    if below is None:
        below = c._argued_below = {}
        for e in c.norm_edges:
            if e['section'] in CONS.ENTRIES:
                below.setdefault(e['page_id'], set()).update(e[k] for k in ('claim_id', 'link_id', 'imp_id', 'uniq_id') if e.get(k))
    by = c.__dict__.get('_entries_by_page')
    if by is None:
        by = c._entries_by_page = {}
        for e in c.rows[1]:
            if e.get('section') not in CONS.ENTRIES: continue
            x = IT.parse_extra(e.get('extra'))
            by.setdefault(e.get('page'), []).append((e, x, user_slug(x.get('added_by')) or getattr(c, 'maintainer', None) or 'maintainer'))
    seen, todo = {pid}, [pid]
    while todo:
        for r in below.get(todo.pop(), ()):
            if r not in seen: seen.add(r); todo.append(r)
    filed, findings = {}, []
    for p in sorted(seen):
        for e, x, who in by.get(c.key.get(p), ()):
            if who.lower() != CONS.NOBODY: filed[who.lower()] = filed.get(who.lower(), 0) + 1
            if e['section'] == 'evidence':
                own = EV.classify(c.specs.get(c.tabs.get(e.get('claim'))) or {})
                findings.append((CONS.names(x.get('url'), e.get('source')) or {e.get('claim') or e.get('text')}, own['key'], own['erq'],
                                 x.get('blind'), CONS.dated(x.get('checked'))))
    sp, s = c.specs[pid], c.stats(pid)
    reasons = sp['args']['agree'] + sp['args']['disagree']
    listed = reasons + sp['evid']['for'] + sp['evid']['against'] + sp.get('pred_true', []) + sp.get('pred_false', [])
    def argued(p):
        q = c.specs.get(p) if is_page(p) else None
        return bool(q) and any((q.get(a) or {}).get(b) for a, b in (('args', 'agree'), ('args', 'disagree'), ('evid', 'for'), ('evid', 'against')))
    memo[pid] = CONS.measure(HISTORY.levels(c.history.get(c.key[pid]) or []), MARKET.shown(score_value(c, pid)), s['tally']['gross'], PRED.today_of(c), filed, findings,
                             sum(argued(d.get('id')) for d in reasons), len(reasons), sum(argued(d.get('link')) for d in listed), len(listed))
    return memo[pid]


def consensus_section(H, c, pid):
    m = consensus_of(c, pid); T = m['tests']
    of = lambda t: f'{pct(t["value"])} ({t["n"]} of {t["of"]})' if t['of'] else ''
    days = str(T['settled']['value'])
    now = {'settled': f'<a href="#history">{days}</a>' if score_history(c, pid) else days, 'people': str(T['people']['value']),
           'diversity': pct(T['diversity']['value']) if T['diversity']['value'] is not None else '', 'sources': of(T['sources']), 'reasons': of(T['reasons'])}
    need = {'settled': f'{CONS.DAYS} or more', 'people': f'{CONS.PEOPLE} or more', 'diversity': f'{pct(CONS.SHARE)} or less',
            'sources': f'{pct(CONS.SOURCES)} or more', 'reasons': f'{pct(CONS.REASONS)} or more'}
    o = [H.section('Consensus', f'{"Reached" if m["reached"] else "Not reached"}: {m["met"]} of {len(T)} tests passed. Votes are not counted.', GUIDE.link('consensus'), anchor='consensus')]
    o.append('<table class="plain"><thead><tr><th>Test</th><th>Now</th><th>Needed</th><th>Passed</th></tr></thead><tbody>'
             + ''.join(f'<tr><td class="t"><span{tip_attr(CONS.TESTS[k][1])}>{esc(CONS.TESTS[k][0])}</span></td><td>{now[k]}</td><td>{need[k]}</td>'
                       f'<td>{"Yes" if t["met"] else "No"}</td></tr>' for k, t in T.items()) + '</tbody></table>')
    st, more = m['studies'], []
    if m['links']['of']: more.append(f'Linkages argued: {m["links"]["n"]} of {m["links"]["of"]}')
    if st['studies']:
        kinds = [f'{n} {w}' for n, w in ((st['trials'], 'randomized'), (st['blind'], 'blind')) if n]
        more.append(f'Independent studies cited: {st["studies"]}' + (f' ({", ".join(kinds)})' if kinds else ''))
    if more: o.append('<p class="tot">' + ' · '.join(more) + '</p>')
    return ''.join(o) + '</section>'


def share_text(c, pid):
    """A belief page as plain text a reader can paste into a reply anywhere: the claim, its Score, the two strongest
    reasons on each side, and the link. Strongest is the weight under the count-every-reason rule, so a reason counts
    here before anyone has argued it, as it does in that readout."""
    s = c.stats(pid); sp = c.specs[pid]
    lines = [c.standalone(pid), '']
    lines.append(f'Score so far: {score_text(c, pid)}, by {rule_of(c, pid)["name"].lower()}.')
    for side, head in (('agree', 'Strongest reasons for'), ('disagree', 'Strongest reasons against')):
        pairs = sorted(zip(sp['args'][side], s['rows'][side]), key=lambda x: -TALLY.weight(x[1]))[:2]
        if pairs:
            lines += ['', head + ':'] + [f'- {strip_period(c.rowtext(d))}.' for d, _ in pairs]
    lines += ['', 'Every reason, the evidence under each one, and a form to add your own: ' + PUBLIC + 'p/' + c.href(pid)]
    return '\n'.join(lines)


# every part of the Interests section, as the page's own cells: one entry in any of them and the page has the section
INTEREST_PARTS = ('int_sup', 'int_opp', 'interests', 'values', 'shared', 'motives_sup', 'motives_opp', 'disputes', 'compromise', 'alt_sup', 'alt_opp',
                  'obst_sup', 'obst_opp', 'bias_sup', 'bias_opp')

# interests a reader filed as at stake without saying which side holds them (interest.at-stake on vocab.html)
NO_SIDE_YET = 'Interests with No Side Yet'

def has_interests(sp):
    """Whether a belief page carries its Interests section. It once asked for an interest or a value, so a compromise filed
    first was on no page but the list of compromises, and its own page still offered to add the first one."""
    return any(sp.get(x) for x in INTEREST_PARTS)


def contribute_footer(H, c, how=''):
    """The template's closing Contribute block: how to take part (`how`, the page's one paragraph on it), a person to
    reach and the code behind the numbers. The Add links under each table are the way to add a row; this is the way
    to reach the person who merges them."""
    m = getattr(c, 'maintainer', None)
    who = (f'<a href="{H.up}u/{user_slug(m)}.html">{esc(c.users[m].get("name") or "@" + m)}</a>, the maintainer, '
           if m else 'the maintainer ')
    return (H.section('Contribute', None, GUIDE.link('related'), anchor='contribute') + how
            + f'<p class="cap">Contact {who}or <a href="{NEW_ISSUE}" rel="nofollow">open an issue</a> on GitHub for anything an Add link '
            f'does not take. <a href="{REPO}">The code and its documentation are on GitHub</a>.</p></section>')


def share_section(c, pid):
    """Carry the argument to where people are already arguing. Plain text to copy, and share links that need no account
    on this site."""
    url = PUBLIC + 'p/' + c.href(pid)
    text = share_text(c, pid)
    from urllib.parse import quote
    title = strip_period(c.standalone(pid))
    links = [('Facebook', f'https://www.facebook.com/sharer/sharer.php?u={quote(url, safe="")}'),
             ('X', f'https://twitter.com/intent/tweet?text={quote(title, safe="")}&url={quote(url, safe="")}'),
             ('Reddit', f'https://www.reddit.com/submit?url={quote(url, safe="")}&title={quote(title, safe="")}'),
             ('Email', f'mailto:?subject={quote(title, safe="")}&body={quote(text, safe="")}')]
    return (f'<section id="share"><h2><span>Share this argument</span><a class="wiki" href="../{GUIDE.PAGE}#share">{GUIDE.LINK_TEXT} →</a></h2>'
            f'<textarea class="share" readonly rows="{text.count(chr(10)) + 2}" aria-label="The argument as plain text, to copy">{esc(text)}</textarea>'
            '<p class="fine">' + ' · '.join(f'<a href="{esc(h)}" rel="nofollow noopener" target="_blank">{n}</a>' for n, h in links) + '</p></section>')


def checks_section(H, c, pid):
    """What the shape of the argument shows. No finding here moves a score; each one names something to look at."""
    fs = c.integ.of(pid)
    flagged = FALLACY.page_flags(c, pid)
    carried = FALLACY.carried(c, pid)
    if not fs and not flagged and not carried: return ''
    out = [H.section('Structural Checks', 'None of these changes a score.',
                     GUIDE.link('checks'))]
    if fs:
        out.append('<table class="plain"><thead><tr><th>Finding</th><th>How serious</th><th>What it means</th></tr></thead><tbody>')
        for sev, title, why in fs:
            out.append(f'<tr><td class="t"><strong>{esc(title)}</strong></td><td class="u">{esc(sev)}</td><td class="u">{esc(why)}</td></tr>')
        out.append('</tbody></table>')
    def argue_it(key, name, what):
        is_it = f'{NEW_ISSUE}?' + _q([('template', 'contribute.yml'), ('labels', 'contribution'), ('title', f'Reason to disagree: it is {name.lower()}'),
                                       ('page', key), ('section', 'argument'), ('side', 'disagree'), ('text', f'This is {name.lower()}: it {what}, because ')])
        is_not = f'{NEW_ISSUE}?' + _q([('template', 'contribute.yml'), ('labels', 'contribution'), ('title', f'Reason to agree: it is not {name.lower()}'),
                                        ('page', key), ('section', 'argument'), ('side', 'agree'), ('text', f'This is not {name.lower()}, because ')])
        return f'<a href="{esc(is_it)}" rel="nofollow">It is</a> · <a href="{esc(is_not)}" rel="nofollow">It is not</a>'
    if flagged or carried:
        out.append(f'<table class="plain"><thead><tr><th>{"Reason or claim" if carried else "Reason"}</th><th>Possible fallacy</th><th>Argue it</th></tr></thead><tbody>')
        for d, side, fl in flagged:
            key = c.key.get(d['id']) if d.get('id') in c.specs else ''
            for name, what, words in fl:
                argue = argue_it(key, name, what) if key else 'give the reason a page of its own first'
                said_by = f'<span class="u">{"reason to agree" if side == "agree" else "reason to disagree"}; the words “{esc(words)}”</span>'
                out.append(f'<tr><td class="t">{stacked([H.rowtext(d), said_by])}</td>'
                           f'<td class="u"><strong>{esc(name)}?</strong> It {esc(what)}.</td><td class="u">{argue}</td></tr>')
        # an accusation filed against a claim that reads the same as this one, asked here as a question
        for other, on, name, what, alike in carried:
            filed = H.a(on, f'its {KINDNAME[c.kind(on)].lower()} page') if on != other else 'its own page'
            out.append(f'<tr><td class="t">This claim<br><span class="u">reads the same as {H.a(other, c.brief(other)[0])} (wording alike {f2(alike)}), '
                       f'which has an accusation filed against it on {filed}</span></td>'
                       f'<td class="u"><strong>{esc(name)}?</strong> It {esc(what)}.</td><td class="u">{argue_it(c.key[pid], name, what)}</td></tr>')
        out.append('</tbody></table>')
    return ''.join(out) + '</section>'



def cite(c, pid):
    """A form somebody can put in a footnote. A score with no way to cite the exact version it came from is a
    score that cannot be quoted in anything anybody has to stand behind: the numbers here move as the argument
    is worked on, which is the point, and a citation has to name which state of it was read."""
    prov = getattr(c, 'prov', {}) or {}
    rev, date = prov.get('rev'), prov.get('date')
    # No revision means the build cannot be identified: built outside a checkout, from an export, or somewhere
    # without git. Dropping the citation entirely was the wrong answer to that. The numbers are still quotable
    # and the reader still needs them; what they also need is to be told the build has no name, because that is
    # the difference between a number somebody can reproduce and one they have to take on trust.
    which = f'revision {rev}' + (f' of {date}' if date else '') if rev else 'revision unidentified'
    m = getattr(c, 'maintainer', None)
    by = f', maintained by {c.users[m].get("name") or "@" + m}' if m else ''
    ref = (f'{strip_period(c.standalone(pid))}. Idea Stock Exchange{by}, {KINDNAME[c.kind(pid)].lower()} page '
           f'{c.key[pid]}, truth {f2(c.truth(pid))}, confidence {pct(c.conf.of(pid))}, {which}.')
    # on a belief or claim page why the revision matters is on the guide page; a build with none still says so here
    note = ('' if c.kind(pid) in ('belief', 'claim') else
            'The revision is what makes this quotable: these numbers move as the argument is worked on, and '
            'rebuilding that revision reproduces them exactly.') if rev else (
            'This build carries no revision, so the numbers above cannot be tied to a state of the argument '
            'and cannot be reproduced from one. Build from a checkout if you need to cite them.')
    return (f'<p class="cite"><span class="lab">Cite this page</span> {esc(ref)}'
            + (f' <span class="u">{esc(note)}</span>' if note else '') + '</p>')


def engagement_note(c, pid):
    """A page's Engagement score with what it counts, and whether that clears the home page's bar."""
    n, v = c.engaged.entries(pid), c.engaged.votes(pid)
    bar = c.engaged.bar(c.kind(pid))
    parts = [f'{n:,} {"entry" if n == 1 else "entries"} filed on this page and beneath it'] if n else []
    if v: parts.append(f'{v:,} vote{"s" if v != 1 else ""}')
    return (f'{c.engaged.of(pid):,}: ' + ' and '.join(parts) + f'. The home page shows a {KINDNAME[c.kind(pid)].lower()} page at {bar:,} or more '
            '(<a href="../lists.html#engagement">what it counts</a>).')


def engaged(c, rows):
    """The pages of a home page list that clear the bar, in the list's own order."""
    return [p for p in rows if c.engaged.home(p)]


def rank_note(c, pid):
    """How much of the corpus leans on this page: the numbers, and what the method page explains."""
    n = len(c.specs); place = c.rank.place_of(pid); bs = c.rank.beliefs_reached(pid)
    readers = c.rank.readers(pid)
    uses = len({u[0] for u in c.uses.get(pid, [])})
    parts = [f'{share_pct(c.rank.of(pid))} of the site, place {place} of {n}']
    if pid not in c.beliefs and not bs and c.beneath_helping(pid):
        parts.append(('a necessary helping argument' if c.helps(pid) else 'beneath a necessary helping argument')
                     + ', which a Score reads and a truth score does not')
    elif pid not in c.beliefs:
        parts.append(f'beneath {len(bs)} of {len(c.rank.seeds)} beliefs')
        parts.append(f'read by {len(readers)} page{"s" if len(readers) != 1 else ""}')
        if not bs and uses:
            parts.append(f'listed on {uses} page{"s" if uses != 1 else ""}, none of them beneath a belief')
    return ' · '.join(parts)

def one_sided(H, c, inc):
    """The pages a page reads that have reasons one way only or none, one to a line, folded: run together in a sentence,
    105 of them filled two screens. The pages behind a listing's linkage, importance or uniqueness are counted and not
    listed, because each repeats the words of the page being read."""
    factor = {k: [p for p in inc if c.kind(p) == k] for k in ('linkage', 'importance', 'uniqueness', 'driver', 'equivalence')}
    rest = [p for p in inc if c.kind(p) not in factor]
    behind = [f'{len(ps)} {KINDNAME[k].lower()} page{"s" if len(ps) != 1 else ""}' for k, ps in factor.items() if ps]
    said = (f' Not listed: {" and ".join(behind)} among them.' if rest else f' They are {" and ".join(behind)}.') if behind else ''
    if not rest: return said
    items = ''.join(f'<li>{H.a(p, strip_period(c.brief(p)[0]))}</li>' for p in rest)
    return f'{said}<details class="rest"><summary>Show {"the " + str(len(rest)) if len(rest) > 1 else "it"}</summary><ol class="sibs">{items}</ol></details>'


def wordings(H, c, pid):
    """Ways of saying the same thing, ranked by how succinct they are, with the equivalence score that decides whether
    a wording may stand in for this page where space is short."""
    # a more extreme or more moderate belief is under Similar Beliefs, and is not another way of saying this one
    # unless its equivalence has been argued up to the line for standing in
    sp = c.specs[pid]
    other = {d.get('id') for f in ('similar_extreme', 'similar_moderate') for d in sp.get(f, [])}
    eqs = [e for e in c.equivalents.get(pid, []) if e[0] not in other or e[1] >= EQUIV_MERGE]
    if not eqs: return ''
    own = c.text(pid); rows = [(own, pid, None, None)] + [(c.text(o), o, t, q) for o, t, q in eqs]
    rows.sort(key=lambda r: len(r[0]))
    best = c.brief(pid)[1]
    out = []
    for text, o, t, q in rows:
        if q is None: score, verdict = '<span class="c">this page</span>', 'the wording argued on this page'
        else:
            score = H.num(t, q)
            # what is filed, not what it weighs: a reason nobody has argued weighs nothing and is still a reason
            st = c.stats(q)
            argued = st['nagree'] or st['ndis'] or EV.prior(c.specs[q])['classified']
            verdict = 'Not argued yet' if not argued else equiv_verdict(t) + ('; its wording may stand in for this page' if t >= EQUIV_MERGE else '')
        mark = ' <span class="lab">most succinct</span>' if (o == best and o != pid) else ''
        out.append(f'<tr><td class="t">{H.a(o, text)}{mark}</td><td>{len(text)}</td><td>{score}</td><td class="u">{verdict}</td></tr>')
    note = ('No equivalent scores ' + f2(EQUIV_MERGE) + ' yet, so this page\'s own wording is used where space is short. The shortest wording that reaches it takes over.'
            if best == pid else 'The shortest wording whose equivalence scores at least ' + f2(EQUIV_MERGE) + ' stands in for this page in breadcrumbs and index columns.')
    return H.section('Ways of Saying the Same Thing', None, GUIDE.link('wordings')) + '<table class="plain"><thead><tr><th>Wording</th><th>Characters</th><th title="The truth score of the equivalence page that argues whether this wording makes the same claim as this page">Equivalence</th><th>Verdict</th></tr></thead><tbody>' + ''.join(out) + f'</tbody></table><p class="tot">{note}</p></section>'

SECTION_NAME = {'argument': 'reasons', 'evidence': 'evidence', 'prediction': 'predictions', 'cba': 'costs and benefits',
                'short_term': 'short term', 'long_term': 'long term', 'component': 'logical anatomy',
                'assumption': 'assumptions', 'interest': 'interests', 'interest_listing': 'interests listed',
                'shared_interest': 'shared interests', 'compromise': 'compromises', 'motive': 'motivations',
                'alternative': 'best alternatives', 'obstacle': 'obstacles', 'bias': 'cognitive biases', 'media': 'media', 'law': 'legal framework',
                'upstream': 'upstream beliefs', 'downstream': 'downstream beliefs', 'similar': 'similar beliefs',
                'person': 'people on the record', 'value': 'values', 'definition': 'definitions',
                'impact': 'influence arguments', 'related': 'related pages', 'dispute': 'dispute types', 'category': 'units'}
# What a claim is in the table that lists it, for the As column of Where This Page Is Used.
AS_ITEM = {'argument': 'a reason', 'evidence': 'a finding', 'prediction': 'a prediction', 'cba': 'a cost or benefit',
           'component': 'a premise', 'assumption': 'an assumption', 'interest': 'an interest', 'interest_listing': 'an interest at stake', 'media': 'a work'}


def prediction_deadline(c, page_id, pid):
    sp = c.specs.get(page_id) or {}
    return next((d['deadline'] for d in sp.get('pred_true', []) + sp.get('pred_false', []) if d.get('id') == pid and d.get('deadline')), '')


def respond_noun(c, on, section, col, pid):
    """What the Respond link beside a listing of `pid` on the page `on` calls it, or None where that listing has none."""
    if col != 'claim_id' or on not in c.key: return None
    return 'helping argument' if section == 'assumption' and on in c.helps(pid) else RESPOND_NOUN.get(section)


def used_on(H, c, pid):
    us = c.uses.get(pid, [])
    if not us: return ''
    seen, rows = set(), []
    # one deadline is on a line under the heading already (render_belief); only several are told apart here
    dues = {prediction_deadline(c, u, pid) for u, sec, col in us if (sec, col) == ('prediction', 'claim_id')} - {''}
    for page_id, section, col in us:
        if (page_id, section, col) in seen: continue
        seen.add((page_id, section, col))
        role = {'claim_id': AS_ITEM.get(section, 'listed'), 'link_id': f'the linkage of {AS_ITEM.get(section, "a reason")}', 'imp_id': f'the importance of {AS_ITEM.get(section, "a reason")}', 'uniq_id': f'the uniqueness of {AS_ITEM.get(section, "a reason")}', 'drives_id': 'the driver of an interest', 'equiv_id': 'an equivalence', 'who_id': 'who gains or pays', 'bearing_id': 'a bearing'}[col]
        table = SECTION_NAME.get(section, section)
        helps = section == 'assumption' and page_id in c.helps(pid)
        if helps: table, role = HELPING.lower(), 'a helping argument'
        elif section == 'assumption' and col == 'link_id' and c.kind(page_id) == 'linkage': table, role = HELPING.lower(), 'the linkage of a helping argument'
        # a prediction's deadline is typed on the row that makes it, so its own page prints that line too
        due = prediction_deadline(c, page_id, pid) if (section, col) == ('prediction', 'claim_id') and len(dues) > 1 else ''
        dl = f'<div class="src">By when, and how it is checked: {esc(due)}</div>' if due else ''
        # listed as a row, it is asked three more things about that listing alone, on the respond page
        noun = respond_noun(c, page_id, section, col, pid)
        act = respond_link(c, page_id, pid, noun) if noun else ''
        if (section, col) == ('argument', 'claim_id') and page_id in c.key: dl += better_there(H, c, page_id, pid)
        rows.append((f'<tr><td class="t">{H.a(page_id)}{dl}</td><td class="u">{esc(table)}</td><td class="u">{role}</td>'
                    f'<td>{f2(c.truth(page_id))}</td>', act, c.truth(page_id)))
    rows = [(r, act) for r, act, t in sorted(rows, key=lambda x: -round(x[2], 2))]
    asks = any(act for _, act in rows)
    return (H.section('Where This Page Is Used', None, GUIDE.link('used')) + '<table class="plain"><thead><tr><th>Page</th><th>Table</th><th>As</th>'
            '<th title="The truth score of the page in the first column">Truth</th>' + ('<th>Respond</th>' if asks else '') + '</tr></thead><tbody>'
            + ''.join(r + (f'<td class="u">{act}</td>' if asks else '') + '</tr>' for r, act in rows) + '</tbody></table></section>')

def history_said(m):
    """What happened to an entry, on a line of Score History. A result is said in the words of the Score's own working."""
    side = f'{m.side} it'
    if m.what == 'added': return f'filed {side}'
    if m.what == 'removed': return f'was {side}, no longer listed'
    if m.what == 'result':
        (_, was, now), = m.figures
        had = f', and had settled {f2(abs(was))}' if was else ''
        if not now: return f'what is recorded there no longer settles any of the question{had} {side}'
        return f'what is recorded there settles {f2(now)} of the question {side}{had}' + ((' against it' if m.side == 'for' else ' for it') if was < 0 else '')
    return side + (': ' + ', '.join(f'{HISTORY.FACTORS[name]} {f2(was)} to {f2(now)}' for name, was, now in m.figures) if m.figures else
                   ', by less than the figures on its line show')

def score_history(c, pid):
    """The page's record (history.py), or none for a page whose Score has not moved since it was first recorded."""
    lines = c.history.get(c.key[pid]) or []
    return lines if c.history_days and HISTORY.moved(lines) else []

def history_section(H, c, pid):
    """Score History, the section docs/BELIEF_PAGE_RULES.md names: every day on which this page's Score moved, latest
    first, and what moved it. Nothing in it is typed: history.py works each day out from that day's tables."""
    lines = score_history(c, pid)
    if not lines: return ''
    def entry(m):
        """One entry that moved the Score: by how much, which one, and what changed about it."""
        if m.what == 'others': who, what = f'{m.others} other entries' if m.others else 'Rounding', ''
        else:
            who = (H.a(c.tabs[m.entry], strip_period(c.text(c.tabs[m.entry]))) if m.entry in c.tabs else
                   'An entry that is not on the site now' if m.entry else 'An entry with no page of its own')
            what = history_said(m)
        return f'<div class="mv"><b>{sf(m.amount)}</b><div>{who}' + (f'<div class="src">{what}</div>' if what else '') + '</div></div>'
    rows = []
    for i, l in enumerate(lines):
        if l.moved: said = ''.join(map(entry, l.moved))
        else: said = 'Not on the site' if l.score is None else 'On the site again' if i else 'First recorded'
        rows.append(f'<tr><td>{l.day}</td><td class="sc">{sf(l.score)}</td><td>{sf(l.change)}</td><td class="u">{said}</td></tr>')
    through = c.history_days[-1][0]
    return (H.section('Score History', f'The Score at the end of each day it moved, by the rule the Score uses now. Recorded through {through}, in UTC days.',
                      GUIDE.link('history'), anchor='history')
            + HISTORY.chart(lines, through) + '<table class="plain hist"><thead><tr><th>When</th><th>Score</th><th>Change</th><th>What moved it</th></tr></thead><tbody>'
            + ''.join(reversed(rows)) + '</tbody></table></section>')

# what a row is, by the table it sits in, for the link that responds to it
RESPOND_NOUN = {'argument': 'argument', 'evidence': 'finding', 'prediction': 'prediction', 'media': 'work'}

DISPUTE_NAME = {'Empirical': 'Factual dispute', 'Linkage': 'Linkage dispute', 'Values': 'Values conflict',
                'Definitional': 'Definitional dispute'}


def dispute_name(d):
    """What a page calls a filed point of dispute: its kind in the site's own words, or an open question while nobody has
    typed one, which is what the form files."""
    return DISPUTE_NAME.get(d.get('kind'), d.get('kind')) or 'Open question'


# The one sentence an author types on each kind of factor page, as the line of its Check table is named.
BRIDGE = {'linkage': 'how X bears on Y, in one sentence', 'importance': 'who is affected by what it says', 'uniqueness': 'what X says that Z does not',
          'equivalence': 'what separates them', 'driver': 'what would show the position is driven by something else'}
def bridge_label(k): return BRIDGE[k][0].upper() + BRIDGE[k][1:]

# the readings an interest's check table shows
READINGS = (('the expected readings', ('if_true', 'if_false')), ('the latest reading', ('latest',)))
# what an author types on each kind of page behind a row, and the cells that hold it
TYPED_INPUTS = {
    'media': (('the type of work', ('typ',)), ('the line on what it shows', ('bridge',))),
    'interest': (('what the interest is measured by', ('measured',)), ('the value it serves', ('value',)), *READINGS),
    'linkage': (('the kind of thing it connects', ('typ',)), ('the direction it pushes', ('direction',)), (BRIDGE['linkage'], ('bridge',))),
    'importance': (('the kind of entry it weighs', ('rowkind',)), (BRIDGE['importance'], ('bridge',))),
    'driver': (('the side the interest drives', ('direction',)), (BRIDGE['driver'], ('bridge',))),
    'uniqueness': ((BRIDGE['uniqueness'], ('bridge',)),),
    'equivalence': ((BRIDGE['equivalence'], ('bridge',)),),
}

SOURCE_FIGURES = (('source type', 'etype'), ('replications', 'erq'), ('share agreeing', 'erp'))
CRITERION_LABELS = (('Validity', 'validity'), ('Reliability', 'reliability'), ('Linkage', 'linkage'), ('Importance', 'importance'))

def typed_cell(row, x):
    return bool(str('' if row.get(x) is None else row[x]).strip())

def typed_words(sp, words, cells):
    """`words` for what somebody typed in `cells`, in the singular where they are a pair and one is typed; '' for none."""
    n = sum(typed_cell(sp, x) for x in cells)
    return '' if not n else words[:-1] if n < len(cells) else words

def typed_on(rows, cells):
    """The names of the cells every one of these rows has filled, then of those only some of them have."""
    all_, some = [], []
    for name, x in cells:
        n = sum(typed_cell(r, x) for r in rows)
        if n: (all_ if n == len(rows) else some).append(name)
    return all_, some

def typed_inputs(c, pid):
    """What an author typed on this page and nothing computed, each named only where the page has it, only as widely as it is
    typed (each finding, or some of them) and never as something a score reads, because most of it is not; '' where nothing is
    typed. Saying "nothing is typed" was false on every belief page, and one list for every page was false on most: thousands of
    claims named value rankings and cost estimates they do not have."""
    k, sp = c.kind(pid), c.specs[pid]
    if k in ('belief', 'claim'):
        tk = c.topic_of(pid)
        finds = [c.specs[d['id']] for side in ('for', 'against') for d in sp['evid'][side] if is_page(d.get('id')) and d['id'] in c.specs]
        crit, comps = sp.get('criteria', []), sp.get('components', [])
        priced = [d for d in sp.get('benefits', []) + sp.get('costs', []) if typed_cell(d, 'magnitude')]
        ranged = sum(typed_cell(d, 'mag_low') and typed_cell(d, 'mag_high') for d in priced)
        labels = lambda names: 'four labels' if len(names) == len(CRITERION_LABELS) else f'{and_(names)} label{"" if len(names) == 1 else "s"}'
        own, (each, some) = typed_on([sp], SOURCE_FIGURES)[0], typed_on(finds, SOURCE_FIGURES)
        (each_c, some_c), (each_f, some_f) = typed_on(crit, CRITERION_LABELS), typed_on(comps, (('load-bearing flag', 'lb'),))
        ranks = [who for who, x in (('supporters\'', 'srank'), ('opponents\'', 'orank')) if any(typed_cell(v, x) for v in sp.get('values', []))]
        typed = ['the position on the topic axis' if sp.get('positivity') is not None and (not tk or c.topic_has_sides(tk)) else '',
                 own and f'the {and_(own)} for this {k}',
                 each and f'the {and_(each)} for each finding', some and f'the {and_(some)} for some findings',
                 each_c and f'the {labels(each_c)} on each objective criterion', some_c and f'the {labels(some_c)} on some objective criteria',
                 ranks and f'the {and_(ranks)} value rankings',
                 each_f and 'the load-bearing flag on each component', some_f and 'the load-bearing flag on some components',
                 priced and 'the cost and benefit estimates' + ('' if not ranged else ' and their ranges' if ranged == len(priced) else ', some with a range')]
    else:
        typed = [typed_words(sp, words, cells) for words, cells in TYPED_INPUTS[k]]
    typed = [t for t in typed if t]
    return f'Typed by an author, not computed: {"; ".join(typed)}.' if typed else ''

def engine_table(H, c, pid):
    s = c.stats(pid); k = c.kind(pid); sp = c.specs[pid]
    rows = []
    # a line is its name and its value: how each is worked out is the same on every page, so it is written once, in the
    # guide (GUIDE.ENGINE_LINES), and page.js puts it on the name as hover text
    def r(label, val): rows.append(f'<tr><td class="t">{esc(label)}</td><td class="sc">{val}</td></tr>')
    def starts():
        b = EV.prior(sp, K)
        # what a page that names no source rests on is a fact about the page, so it stays beside the number
        r('Starting point', f2(b['p0']) + ('' if b['grounded'] else ', no source named')); r('Weight of the starting point', f2(b['weight']))
    if k in ('belief', 'claim'):
        # a total of what is filed waits for a first entry: with none, eleven lines of zeros say one thing
        filed = s['nrows'] > 0
        if filed:
            r('Reasons, by the truth score\'s rule', sf(s['pro'] - s['con']))
            r('Findings, by the truth score\'s rule', sf(s['supp'] - s['weak']))
            r('Predictions, by the truth score\'s rule', sf(s['pred']))
            r('Belief score', sf(s['belief']))
            r('Positive total', f2(s['pos'])); r('Negative total', f2(s['neg']))
        starts()
        r('Logical validity', f2(s['validity'])); r('Weight of logical validity', f2(s['w_validity']))
        r('Verification', f2(s['verification'])); r('Weight of verification', f2(s['w_verification']))
        r('Truth score, argued', f2(s['raw'])); r('Truth score', f2(s['truth']))
        t = s['tally']
        if filed:
            r('Independent reasons for', f2(t['reasons_for'])); r('Independent reasons against', f2(t['reasons_against']))
            r('Weight for, counting every reason', f2(t['weight_for'])); r('Weight against, counting every reason', f2(t['weight_against']))
        r('Score', sf(s['score']))
        if t['share'] is not None: r('Share for, counting every reason', pct(t['share']))
    else:
        # an interest page's own number is its Validity; Interest score is Validity x Drives, on the belief that lists it
        lab = 'Quality' if k == 'media' else 'Validity' if k == 'interest' else KINDNAME[k]
        filed = s['pro'] + s['con'] > 0 or s.get('nagree', 0) + s.get('ndis', 0) > 0
        if k == 'importance':
            r('Interests listed', str(len(interests_listed(sp))))
            if not c.from_the_day(pid): r('Importance score', f2(s['truth']))
        if c.from_the_day(pid):
            # one number has one name: the linkage score is the one on the heading, and the truth score's reading of the
            # same page is named for what it is
            t = s['counted']
            if filed: r('Weight for', f2(t['weight_for'])); r('Weight against', f2(t['weight_against']))
            r('Being listed', f2(t['listing']))
            if t['helping']: r('Weakest necessary helping argument', f2(min(v for _, v in t['helping'])))
            if t.get('alike'): r('Reasons worded alike that share the worth of one', str(t['alike']))
            r(f'{lab} score', f2(t['value']))
            if k == 'importance': r('Starting point', f2(t['start']))
            else:
                if filed: r('Argued reasons to agree, total', f2(s['pro'])); r('Argued reasons to disagree, total', f2(s['con']))
                starts()
            r('Truth score\'s reading', f2(s['truth']))
        elif k != 'importance':
            if filed: r('Reasons to agree, total', f2(s['pro'])); r('Reasons to disagree, total', f2(s['con']))
            starts(); r('Validity score' if k == 'interest' else f'{lab} score', f2(s['truth']))
        if k == 'media':
            r('Influence score', f2(s['impact']))
            acc = work_accuracy(c, pid)
            if acc is not None: r('Media truth score', sf(acc))
            r('Beliefs citing it', str(len(work_beliefs(c, pid))))
    r('Relied on (ReasonRank)', f'{c.rank.of(pid):.4f}, place {c.rank.place_of(pid):,} of {len(c.specs):,}')
    r('Work value', f'{c.rank.of(pid) * (1 - c.conf.of(pid)):.4f}')
    if k == 'belief': r('Complete', 'yes' if not PUBLISH.missing(sp) else 'no')
    r({'importance': 'At least one interest', 'interest': 'Argued both ways, both readings filled'}.get(k, 'Reasons on both sides'),
      'yes' if (interests_listed(sp) if k == 'importance' else s['complete']) else 'no')
    consts = ', '.join(f'{name} {CONST[k_]:g}' for name, k_ in (('Truth', 'UNARG'), ('Linkage', 'DEFLINK'), ('Importance', 'DEFIMP'), ('Uniqueness', 'DEFUNIQ')))
    typed = typed_inputs(c, pid)
    return (H.section('Scoring Engine', 'Computed at build time.', GUIDE.link('engine'), anchor='engine')
            + '<table class="plain engine"><thead><tr><th>Quantity</th><th>Value</th></tr></thead><tbody>' + ''.join(rows)
            + '</tbody></table>' + (f'<p class="tot">{esc(typed)}</p>' if typed else '') + cite(c, pid)
            + f'<p class="consts">This page&rsquo;s totals as data: <a href="{c.key[pid]}.json">{esc(c.key[pid])}.json</a>. '
              f'A factor nobody has argued reads its <a href="../method.html#constants">starting value</a>: {consts}.</p></section>')

def interests_listed(sp):
    """Every interest an importance page lists, one filed in words alone included. Only one with a page of its own has a Validity
    for the page to read."""
    return [d for d in sp.get('interests', []) if is_page(d.get('id')) or (d.get('text') or '').strip()]

def work_beliefs(c, mp):
    """(belief page, side) for every belief page that cites a work, supports first."""
    out = []
    for u in sorted({u for u, sec, _ in c.uses.get(mp, []) if sec == 'media'}):
        side = 'supports' if any(r.get('id') == mp for r in c.specs[u].get('media_for', [])) else 'weakens'
        out.append((u, side))
    return sorted(out, key=lambda t: (t[1] != 'supports', t[0]))

def equiv_verdict(t):
    """What an equivalence score says to do with the two pages, on the bands the site uses everywhere."""
    return next(words for cut, words in EQUIV_BANDS if t >= cut)


SCORECARD = (('synonym', 0.40), ('overlap', 0.40), ('balance', 0.20))


def scorecard_rule(c, pid):
    """The PBWorks scorecard's equivalence rule, 0.40 x synonym + 0.40 x overlap + 0.20 x balance minus penalties,
    worked out only from inputs the tables hold and printed beside the argued score so the two can be compared on
    real pages. Nothing reads it. Synonym agreement (dictionaries and embedding models), the overlap of subject,
    predicate, context and mechanism, and the non-equivalence penalties have no column in the tables, so they are
    None and the rule gives no number. The network readout below is not used for overlap: it counts the pages the two
    share, which is the scorecard's shared-evidence and network steps, not its overlap of meaning. The balance is the
    page's own agree share of the weight argued on it, None while nothing is argued."""
    s = c.stats(pid)
    argued = s['pro'] + s['con']
    inputs = {'synonym': None, 'overlap': None, 'balance': s['pro'] / argued if argued > 1e-9 else None, 'penalties': None}
    missing = [k for k, v in inputs.items() if v is None]
    value = None if missing else min(1.0, max(0.0, sum(w * inputs[k] for k, w in SCORECARD) - inputs['penalties']))
    return dict(inputs=inputs, missing=missing, value=value)


def scorecard_cell(c, pid):
    """The scorecard rule's reading, for a page whose inputs are typed. A page with none has no such line."""
    return f2(scorecard_rule(c, pid)['value']) + '. Shown for comparison; not used.'


def wording_alike(c, x, y):
    """How alike two wordings read by their spelling, with the flags that catch a near copy that says the
    opposite. The same measure the possible-duplicate list uses; it reads words, not meaning, and moves no score."""
    if x not in c.sim.texts or y not in c.sim.texts: return ''
    tx, ty = c.text(x), c.text(y)
    flags = []
    if SIM.reverses(tx, ty): flags.append('one says the opposite of the other')
    sw = SIM.substitutes(tx, ty)
    if sw: flags.append(f'X says &ldquo;{esc(sw[0])}&rdquo; where Y says &ldquo;{esc(sw[1])}&rdquo;')
    return f2(c.sim.between(x, y)) + ('; ' + '; '.join(flags) if flags else '; no reversed or swapped word found') + ' (moves no score)'


def network_overlap(H, c, x, y):
    """Where the two claims sit among the other pages: who reads each, what each reads, and the findings each
    cites, with how much of each layer the two share. Counted from the tables; it moves no score."""
    if not (is_page(x) and is_page(y)): return ''
    def ev(p): return {d['id'] for side in ('for', 'against') for d in c.specs[p]['evid'][side] if is_page(d.get('id'))}
    def args(p): return {d['id'] for side in ('agree', 'disagree') for d in c.specs[p]['args'][side] if is_page(d.get('id'))}
    layers = [('Pages that read it', lambda p: {u[0] for u in c.uses.get(p, [])}),
              ('Pages it reads', lambda p: set(c.reads.get(p, ()))),
              ('Findings it cites', ev)]
    rows = []
    for name, f in layers:
        a, b = f(x), f(y)
        if a | b: rows.append(f'<tr><td class="t">{name}</td><td>{len(a)}</td><td>{len(b)}</td><td>{pct(len(a & b) / len(a | b))}</td></tr>')
    if not rows: return ''
    ax, ay = args(x) | ev(x), args(y) | ev(y)
    def col(ids): return '<br>'.join(H.a(p) for p in sorted(ids, key=lambda p: c.text(p)))
    return (H.section('Where the Two Sit Among the Other Pages', 'Shown, not counted: none of it moves a score.', GUIDE.link('equivalence-overlap'))
            + '<table class="plain"><thead><tr><th>Layer</th><th>Belief X</th><th>Belief Y</th><th>Shared</th></tr></thead><tbody>' + ''.join(rows) + '</tbody></table>'
            + ('<h3 class="sub">Reasons and findings</h3><table class="plain"><thead><tr><th>Shared</th><th>Only on X</th><th>Only on Y</th></tr></thead><tbody>'
               f'<tr><td class="u">{col(ax & ay)}</td><td class="u">{col(ax - ay)}</td><td class="u">{col(ay - ax)}</td></tr></tbody></table>' if ax | ay else '') + '</section>')


def reasons_n(n): return f'{n} reason{"" if n == 1 else "s"}'

# The one line a special page keeps under its argued table; the rest of its kind's account is on reading.html, which the
# heading links. Equivalence keeps its own line, which is short enough already.
# the reasons on an importance page: whether the row matters more or less than it looks
MATTERS_TITLE = 'Reasons It Matters More or Less'
MATTERS_COUNT = 'Each counts from the day it is posted, beside where the importance starts.'
STARTS_CAP = 'Effective = Validity x Linkage; the reason’s importance starts at the largest Effective.'
SPECIAL_CAP = {
    'linkage': 'Every reason here is about whether X bears on Y, never about whether X or Y is true.',
    'importance': 'Effective = Validity x Linkage; the reason’s importance is the largest Effective.',
    'interest': 'Reasons here are about whether the interest is real and legitimate, never about whether the belief is true and never '
                'about how many people hold it.',
    'uniqueness': 'Reasons here are about what X adds beyond Z, never about whether either is true.',
    'driver': 'Reasons here are about who holds the position and what predicts that they hold it, never about whether the interest '
              'is legitimate.',
}

HELPING_FORM = dict(label='Add a necessary helping argument',
                    hint='What else has to be true for this argument to bear on the claim, as one sentence that stands on its own',
                    sides=('the linkage needs it to be true', 'the linkage fails if it is true'))

def helping_acts(H, c, pid, d):
    """Under a helping argument on the linkage page that lists it: its own Linkage, how far the step needs it, and
    the link that says whether it is true or whether it is needed at all."""
    if not is_page(d.get('id')): return ''
    own = f'<div class="src">{needed_fact(c, pid, d, H.up)}</div>'
    return own + '<div class="acts">' + respond_link(c, pid, d['id'], 'helping argument') + '</div>'


def helping_section(H, c, pid):
    """The necessary helping arguments of the reason this linkage page is about, each a claim with a page of its own,
    or, with none filed, the link that adds the first (an empty part is not shown)."""
    rows, key = c.helping(pid), c.key[pid]
    form = add_form(H.up, 'assumption', 'agree', key, override=HELPING_FORM)
    if not rows: return H.section(ADD_PARTS, None, GUIDE.link('todo')) + form + '</section>'
    t = c.stats(pid)['counted']
    limit = {id(d): v for d, v in t['helping']}
    held = (f'<p class="tot">Linkage from the arguments above {f2(t["unheld"])} · held to {f2(t["value"])} by the weakest helping argument.</p>'
            if t['held_by'] else '')
    return (H.section(HELPING.title(), 'If one of these is false, the argument does not bear on the claim, so the linkage reads no higher '
                                       'than the weakest of them.', GUIDE.link('linkage-page'), anchor='helping')
            + simple_rows(H, c, rows, lambda d: f2(limit[id(d)]), votes=True, head='Helping argument',
                          extra_head='Holds Linkage to', key=lambda d: limit[id(d)], under=lambda d: helping_acts(H, c, pid, d))
            + held + form + '</section>')


def render_special(c, pid):
    H = Html(c); H.pid = pid; sp = c.specs[pid]; s = c.stats(pid); k = c.kind(pid); KD = KINDS[k]
    if k == 'media': return render_media(c, pid)
    o = [head(c, pid, c.short(pid, 80, full=True))]
    o.append(kind_label(c, k))
    if k == 'interest': o.append(f'<h1>{esc(c.standalone(pid))} {score_button(c, pid)} {vote_links(c, pid, detail=True)}</h1>')
    else:
        # a linkage page asks whether a row bears on the page it is filed on, which is the question the yes and no
        # on that row ask; the heading takes the same vote with the same counts rather than a second tally of it
        lx, ly = sp.get('x'), sp.get('y')
        rel = k == 'linkage' and is_page(lx) and is_page(ly) and (sp.get('typ') or '') != 'Interest'
        vl = relevance_links(c, lx, ly, 'Linkage:', detail=True) if rel else vote_links(c, pid, detail=True)
        a, b = c.question(pid)
        qa, qb = esc(a), esc(b)
        if k == 'linkage':
            # the two ends are what the question is about, so each is the way to its own page
            ends = lambda t, v: t.replace(esc(strip_period(c.text(v))), H.a(v, strip_period(c.text(v))), 1) if is_page(v) else t
            qa, qb = ends(qa, sp.get('x')), ends(qb, sp.get('y'))
        o.append(f'<h1 class="q"><span>{qa} </span><span>{qb} {score_button(c, pid)} {vl}</span></h1>')
    fields = []
    for lab, key in (('Type', 'typ'), ('Direction', 'direction'), ('Listed as', 'rowkind'), ('Value', 'value')):
        if (k, key) in (('importance', 'rowkind'), ('driver', 'direction')): continue
        if sp.get(key): fields.append(f'{lab}: {esc(sp[key])}')
    if fields: o.append('<p class="meta">' + ' · '.join(fields) + '</p>')
    key = c.key[pid]
    # connected pages
    x, y = sp.get('x'), (sp.get('y') if k != 'uniqueness' else sp.get('z'))
    # name X and Y for what they are on this page: a finding is not an argument (Rule 4)
    typ, rk = sp.get('typ') or '', (sp.get('rowkind') or '').lower()
    xlabel = {'linkage': {'Evidence': 'Finding X', 'Prediction': 'Prediction X', 'Media': 'Work X', 'Interest': 'Claim X'}.get(typ, 'Argument X'),
              'importance': next((w for t, w in (('finding', 'Finding X'), ('prediction', 'Prediction X'), ('work', 'Work X')) if t in rk), 'Reason X')}.get(k, KD['xlabel'])
    ylabel = ('Interest Y' if (sp.get('typ') or '') == 'Interest' else 'Conclusion Y') if k == 'linkage' else KD['ylabel']
    box = []
    if k == 'interest':
        if (sp.get('measured') or '').strip(): box.append(f'<tr><td class="lab">Measured by</td><td class="t">{linked(sp["measured"])}</td></tr>')
        held = interest_groups(c).get(pid, [])
        if held: box.append('<tr><td class="lab">Held by</td><td class="t">' + '; '.join(f'<a href="../g/{group_href(g)}">{esc(group_name(c, g))}</a>' for g in held) + '</td></tr>')
    elif is_page(x): box.append(f'<tr><td class="lab">{H.a(x, xlabel)}</td><td class="t"><span class="lab">Truth</span> {H.num(c.truth(x), x)}</td></tr>')
    if is_page(y): box.append(f'<tr><td class="lab">{H.a(y, ylabel)}</td><td class="t"><span class="lab">Truth</span> {H.num(c.truth(y), y)}</td></tr>')
    o.append('<section class="card">' + (f'<table class="plain conn"><tbody>{"".join(box)}</tbody></table>' if box else ''))
    # No score is announced above the arguments here either. The truth score is on the heading line, and
    # what it means, with confidence and what it is made of, is in the derivation at the end.
    t = s['truth']; kv = c.conf.of(pid)
    o.append('</section>')
    # the argued table(s)
    # a factor a Score multiplies by counts every reason filed on it, so its reasons show what they weigh in that count
    counting = c.from_the_day(pid); helps = counting and k == 'linkage'
    def pat_table(specs_rows, side_rows, pats):
        order = weight_order(side_rows) if counting else side_order(side_rows)
        out = ['<table class="scored flat"><tbody>']
        for rank, i in enumerate(order, 1):
            d, r = specs_rows[i], side_rows[i]
            pat = f'<span class="patl">{esc(d["pattern"])}</span>' if d.get('pattern') else ''
            vl = row_votes(c, d['id'], d, H.pid) if is_page(d.get('id')) else ''
            out.append(f'<tr><td class="rk">{rank}</td><td class="t">{pat}{H.rowtext(d)}{repeat_note(r)}'
                       + (factor_line(H, c, d, r, weighs_fact(r, question=True), counting=True, question=True) if counting else
                          factor_line(H, c, d, r, score_fact(r["score"]))) + f'{vl}</td></tr>')
        if not specs_rows: return ''
        return ''.join(out) + '</tbody></table>'
    def weights_line():
        """What the reasons on a page that counts every one of them add up to, under the two tables."""
        n = s['counted']
        why = 'a necessary helping argument' if n['held_by'] else 'its wording' if n.get('alike') else ''
        return (f'<p class="tot">Weight for {f2(n["weight_for"])} · weight against {f2(n["weight_against"])} · being listed {f2(n["listing"])} · '
                + (f'start {f2(n["start"])} · ' if k == 'importance' else '') + f'{KD["label"].lower()} score {f2(n["unheld"])}'
                + (f', held to {f2(s["score"])} by {why}' if why else '') + '</p>')
    if k == 'importance':
        o.append(H.section(KD['section'], (STARTS_CAP if counting else SPECIAL_CAP[k]) if s['interests'] else None, GUIDE.link('importance-page')))
        in_words = [d for d in interests_listed(sp) if not is_page(d.get('id'))]
        if s['interests'] or in_words: o.append('<table class="scored"><thead><tr><th class="rk">#</th><th>Interest</th><th>Validity</th><th title="How far the reason speaks to this interest: its linkage to the interest, argued on a linkage page of its own, and 1 until one exists">Linkage</th><th>Effective</th><th>Relative</th><th>Value</th></tr></thead><tbody>')
        tot = sum(e for _, _, _, e in s['interests']) or 1
        for rank, (d, v, b, e) in enumerate(sorted(s['interests'], key=lambda t_: -t_[3]), 1):
            isp = c.specs[d['id']]
            mb = f'<div class="src">Measured by: {linked(isp["measured"])}</div>' if isp.get('measured') else ''
            o.append(f'<tr><td class="rk">{rank}</td><td class="t">{H.rowtext(d)}{mb}{vote_links(c, d["id"])}</td><td>{H.num(v, d["id"])}</td><td>{H.num(b, d.get("addresses"), const_label="No linkage page yet: presumed 1")}</td><td class="sc">{f2(e)}</td><td>{pct(e / tot)}</td><td class="u">{esc(isp.get("value") or "")}</td></tr>')
        # one filed in words has no page to argue it on, so no figure, and it follows those that have one
        o += [f'<tr><td class="rk"></td><td class="t">{H.rowtext(d)}</td>' + '<td></td>' * 5 + '</tr>' for d in in_words]
        o.append(('</tbody></table>' if s['interests'] or in_words else '') + add_form(H.up, 'interest_listing', 'agree', key, first=not (s['interests'] or in_words)) + '</section>')
        # what a reader answers to How much does it matter here? is filed on this page, so it is on this page
        weigh = lambda side, w, first=False: add_form(H.up, 'argument', side, key, first=first, override={'label': f'Add a reason it matters {w}'})
        more, less = sp['args']['agree'], sp['args']['disagree']
        if more or less:
            o.append(H.section(MATTERS_TITLE, MATTERS_COUNT if counting else 'No score reads these yet: Importance is the largest Effective above.' if s['interests'] else
                               'No score reads these yet: Importance keeps its starting value until an interest with a page of its own is listed.', GUIDE.link('importance-page')))
            o.append(two_sided(H, c, 'Reasons it matters more', 'Reasons it matters less', pat_table(more, s['rows']['agree'], ()) + weigh('agree', 'more', not more),
                               pat_table(less, s['rows']['disagree'], ()) + weigh('disagree', 'less', not less)) + (weights_line() if counting else '') + '</section>')
    else:
        o.append(H.section(KD['section'], SPECIAL_CAP.get(k, KD['blurb']), GUIDE.link(f'{k}-page')))
        o.append(two_sided(H, c, KD['agree'], KD['disagree'],
                           pat_table(sp['args']['agree'], s['rows']['agree'], KD['patterns'][0]) + add_form(H.up, 'argument', 'agree', key),
                           pat_table(sp['args']['disagree'], s['rows']['disagree'], KD['patterns'][1]) + add_form(H.up, 'argument', 'disagree', key)))
        tot_name = 'quality score' if k == 'media' else 'validity score' if k == 'interest' else KD['label'].lower() + ' score'
        tot = (weights_line() if counting else
               f'<p class="tot">Total agree {f2(s["pro"])} · total disagree {f2(s["con"])} · {tot_name} {f2(s["truth"])}</p>')
        o.append((tot if sp['args']['agree'] or sp['args']['disagree'] else '') + '</section>')
        if k == 'media':
            o.append(H.section(KD['section2'], KD['blurb2']))
            o.append(two_sided(H, c, KD['agree2'], KD['disagree2'], pat_table(sp.get('iargs', {}).get('agree', []), s['rows']['iagree'], KD['patterns2'][0]), pat_table(sp.get('iargs', {}).get('disagree', []), s['rows']['idisagree'], KD['patterns2'][1])))
            o.append(f'<p class="tot">Total agree {f2(s["ipro"])} · total disagree {f2(s["icon"])} · influence score {f2(s["impact"])}</p>' + add_form(H.up, 'impact', 'agree', key) + '</section>')
    # check table
    checks = []
    if k == 'linkage':
        lk = score_value(c, pid)
        checks = [('Exact wording of Y, read from its page', esc(c.text(y)) if is_page(y) else ''), ('Exact wording of X, read from its page', esc(c.text(x)) if is_page(x) else ''),
                  (bridge_label(k), esc(sp.get('bridge') or '')), ('Computed linkage score', (f'{f2(lk)}, held there by a helping argument; {f2(s["counted"]["unheld"])}' if counting and s['counted']['held_by'] else f2(lk))
                   + f' from {reasons_n(s["nagree"])} to agree and {s["ndis"]} to disagree'),
                  ('Flag if below 0.7 (a working rule of thumb)', ('Flagged: ' + ('argue the helping argument that holds it down, or find' if s['counted']['held_by'] else
                                                                 'answer the reasons to disagree above, or find' if s['counted']['helping'] else
                                                                 'name the helping argument X needs to bear on Y, or find') + ' a better argument for Y.')
                   if helps and lk < 0.7 else 'Flagged: the action is to find better evidence for Y, not to reach with X.' if lk < 0.7 else 'Not flagged')]
    elif k == 'importance':
        top = max(s['interests'], key=lambda t_: t_[3]) if s['interests'] else None
        checks = [(f'The {sp.get("rowkind") or "reason"}, read from its page', esc(c.text(x)) if is_page(x) else ''), ('The belief, read from its page', esc(c.text(y)) if is_page(y) else ''),
                  (bridge_label(k), esc(sp.get('bridge') or '')), ('Most valid interest it really speaks to', (H.a(top[0]['id']) + f' (effective {f2(top[3])})') if top else ''),
                  ('Interests listed', f'{len(interests_listed(sp))} of 5' if interests_listed(sp) else '')]
    elif k == 'interest':
        yes_, no_ = (sp.get('if_true') or '').strip(), (sp.get('if_false') or '').strip()
        test = ('' if not (yes_ and no_) else
                'No: both sides expect the same reading, so this interest is not at stake in the belief.' if yes_ == no_ else
                'Yes: the readings differ, so this interest is at stake in the belief.')
        checks = [('If the belief is true, the measure should show', esc(yes_)), ('If the belief is false, the measure should show', esc(no_)),
                  ('Latest reading (with source)', linked(sp.get('latest') or '')), ('Basic test: do the two sides expect different readings?', test),
                  ('Computed validity', f'{f2(t)} from {reasons_n(s["nagree"])} to agree and {s["ndis"]} to disagree')]
    elif k == 'uniqueness':
        u = score_value(c, pid)
        checks = [('Exact wording of X', esc(c.text(x)) if is_page(x) else ''), ('Exact wording of Z', esc(c.text(y)) if is_page(y) else ''), (bridge_label(k), esc(sp.get('bridge') or '')),
                  ('Computed uniqueness score', f'{f2(u)}: X keeps {pct(u)} of its score on the parent page'), ('Overlap discount applied to X', pct(1 - u))]
    elif k == 'equivalence':
        checks = [('Exact wording of X', esc(c.text(x)) if is_page(x) else ''), ('Exact wording of Y', esc(c.text(y)) if is_page(y) else ''), (bridge_label(k), esc(sp.get('bridge') or '')),
                  ('Computed equivalence score', f2(t)), ('Verdict', equiv_verdict(t)),
                  *([('Scorecard rule, shown for comparison and not used: 0.40 x synonym + 0.40 x overlap + 0.20 x balance, minus penalties', scorecard_cell(c, pid))]
                    if scorecard_rule(c, pid)['value'] is not None else []),
                  ('How alike the two wordings read (spelling, not meaning)', wording_alike(c, x, y)),
                  ('Wording that stands in (' + f2(EQUIV_MERGE) + ' or more)', '<br>'.join(
                      f'{n}: ' + (H.a(c.brief(p)[1], c.brief(p)[0]) if c.brief(p)[1] != p else 'its own wording, as no equivalent scores that high')
                      for n, p in (('X', x), ('Y', y)) if is_page(p)))]
    elif k == 'driver':
        vx = c.truth(x) if is_page(x) else 0
        checks = [('The interest, read from its page', esc(c.text(x)) if is_page(x) else ''), ('Validity: should the interest be honored, argued on its page and never by the power of who holds it', f2(vx)), ('Drives: is this interest really why the side holds this position, settled by what the side does (this page)', f2(t)),
                  (bridge_label(k), esc(sp.get('bridge') or '')), ('Interest score on Y\'s page = Validity x Drives', f2(vx * t))]
    # a check nothing answers is not on the table, and what an author types is named under it only where it is there
    checks = [(lab, val) for lab, val in checks if val]
    typed = [w for w in (typed_words(sp, *x) for x in (READINGS if k == 'interest' else ((BRIDGE[k], ('bridge',)),))) if w]
    if typed or k != 'interest':  # an interest with nothing typed has its validity left, which the line above gives
        said = f' Typed by an author: {" and ".join(typed)}.' if typed else ''
        o.append(H.section('Check table', f'The checks, answered from the pages above.{said}', GUIDE.link(f'{k}-page')))
        o.append('<table class="plain check"><tbody>' + ''.join(f'<tr><td class="rk">{i}</td><td class="lab">{esc(lab)}</td><td class="u">{val}</td></tr>' for i, (lab, val) in enumerate(checks, 1)) + '</tbody></table></section>')
    if helps: o.append(helping_section(H, c, pid))
    hidden = ('assume_fail', 'bias_up', 'bias_down') if helps else ('assume_hold', 'assume_fail', 'bias_up', 'bias_down')
    if any(sp.get(k_) for k_ in hidden):
        o.append(H.section('Hidden assumptions and bias risks', 'Each is a claim with its own page, scored like any other.', GUIDE.link(f'{k}-page')))
        o.append(two_sided(H, c, KD['assume'][0], KD['assume'][1], '' if helps else simple_rows(H, c, sp.get('assume_hold', [])), simple_rows(H, c, sp.get('assume_fail', []))))
        o.append(two_sided(H, c, KD['bias'][0], KD['bias'][1], simple_rows(H, c, sp.get('bias_up', []), votes=True), simple_rows(H, c, sp.get('bias_down', []), votes=True)) + '</section>')
    if k == 'importance' and not (sp['args']['agree'] or sp['args']['disagree']):
        o.append(H.section(ADD_PARTS, None, GUIDE.link('todo')) + '<div class="forms">' + weigh('agree', 'more', True) + weigh('disagree', 'less', True) + '</div></section>')
    elif k == 'equivalence' and not any(sp.get(k_) for k_ in hidden):
        # an empty part is not shown; the forms for its first entries are
        o.append(H.section(ADD_PARTS, None, GUIDE.link('todo')))
        o.append('<div class="forms">' + add_form(H.up, 'assumption', 'agree', key, first=True, override={'sides': tuple(a_.lower() for a_ in KD['assume'])})
                 + add_form(H.up, 'bias', 'agree', key, first=True, override={'sides': tuple(b_.lower() for b_ in KD['bias'])}) + '</div></section>')
    if k == 'equivalence': o.append(network_overlap(H, c, x, y))
    if k == 'uniqueness' and is_page(x): o.append(sayings_section(H, c, x))
    o.append(wordings(H, c, pid))
    o.append(used_on(H, c, pid))
    o.append(checks_section(H, c, pid))
    o.append(engine_table(H, c, pid))
    o.append(H.section('Contribute', None, GUIDE.link('related'), anchor='contribute') + take_part(H.up, KINDNAME[k].lower() + ' page', key)
             + f'<p class="cap">{GIT_NOTE}: this page is <code>{esc(key)}</code> in the pages table and what it lists is in the edges table.</p></section>')
    o.append(help_line(H.up) + credit(c, H.up))
    o.append(score_panel(H, c, pid))
    o.append(contribute_script(H.up, key, o))
    o.append(FOOT)
    return ''.join(o)

# ------------------------------------------------------------------------------------------------ a work's own page
# The persuasion patterns of the media template: fixed definitions, not findings about any work. Naming one is a
# reason like any other, typed in a table on the page with the pattern's name in its pattern column.
PERSUASION = [
    ('Rewarded choice', 'The story rewards a choice whose documented real-world results run the other way, so the audience learns the reward, not the record.',
     'Weak reasoning, a reason against its quality. The record itself is argued on the belief page.'),
    ('Weakest opponent', 'The opposing view gets its least capable advocate, or is voiced only by the villain.',
     'One-sided, a reason against its quality. The strongest case it could have voiced is on the belief’s own page.'),
    ('Incoherent character', 'A character acts against their own established competence or values at the moment the plot needs the claim to land.',
     'Weak reasoning, a reason against its quality. Say which trait the scene contradicts and where it was established.'),
    ('Emotional timing', 'Music, pacing and imagery peak exactly when the claim arrives, so it is felt before it can be examined.',
     'How central the claim is to the work, on the linkage page that says how strongly the work bears on the belief. Not a defect by itself: a true claim can be carried this way too.'),
    ('Selected outcomes', 'The audience sees the cases where the behavior worked, never how often it does.',
     'One-sided, a reason against its quality. How often it works belongs on the belief page as evidence.'),
]

def media_pat_table(H, c, specs_rows, side_rows):
    order = side_order(side_rows)
    out = ['<table class="scored flat"><tbody>']
    for rank, i in enumerate(order, 1):
        d, r = specs_rows[i], side_rows[i]
        pat = f'<span class="patl">{esc(d["pattern"])}</span>' if d.get('pattern') else ''
        vl = row_votes(c, d['id'], d, H.pid) if is_page(d.get('id')) else ''
        out.append(f'<tr><td class="rk">{rank}</td><td class="t">{pat}{H.rowtext(d)}{repeat_note(r)}'
                   f'{factor_line(H, c, d, r, score_fact(r["score"]))}{vl}</td></tr>')
    if not specs_rows: return ''
    return ''.join(out) + '</tbody></table>'

def media_head(c, pid, title):
    """Home, then the shelf of works, then the kind of work: a work is reached from the list of best works, whichever
    belief cited it first. The work's own title is the heading right under the trail."""
    typ = c.specs[pid].get('typ') or ''
    heading = dict(KINDS_OF_WORK).get(typ) or dict(KINDS_OF_WORK)['']
    parts = ['<a href="../index.html">Home</a>', '<a href="../media.html">Best books, studies and reports</a>',
             f'<a href="../media.html#{kind_anchor(typ)}">{esc(heading)}</a>']
    crumb = '<p class="crumb"><em>' + ' › '.join(parts) + '</em></p>'
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{esc(title)}</title>{HEAD_CSS}<link rel="stylesheet" href="../ise.css">{page_script("../")}</head><body><a class="skip" href="#claim">Skip to the work</a><main id="claim">{crumb}')


def render_media(c, pid):
    """A work's own page, in the order of templates/media-analysis-template.html. No score or verdict above the
    arguments: the template's scorecard is the Scoring Engine at the foot of the page. Every table is read from
    rows in the tables, on this page or on the belief pages that cite the work; a part nothing is filed in is not
    shown, and its Add link sits under Add to this page (the owner, December 2026: "Just hide fields that don't have
    findings yet.")."""
    H = Html(c); H.pid = pid; sp = c.specs[pid]; s = c.stats(pid); key = c.key[pid]
    typ = sp.get('typ') or 'Work'
    o = [media_head(c, pid, c.short(pid, 80, full=True))]
    o.append(f'{kind_label(c, "media", typ)}<h1>{esc(c.standalone(pid))} {vote_links(c, pid, detail=True)}</h1>')
    meta = []
    if sp.get('where'): meta.append('Where to find it: ' + linked(sp['where']))
    if meta: o.append('<p class="meta">' + ' · '.join(meta) + '</p>')
    # ---- beliefs this work carries
    cites = work_cites(c, pid)
    spare = []
    rows = []
    for u, side, d in cites:
        cen = c.pg(d.get('link'), DEFLINK); ct = carried_truth(c, u, side)
        rows.append((u, side, d, cen, ct, ct * cen))
    tied = len({round(abs(r[5]), 4) for r in rows}) < 2  # one belief has nothing to be ranked against
    if cites or sp.get('bridge'):
        o.append(H.section('Beliefs This Work Carries', None if tied else 'Ranked by carried truth times linkage, largest either way first.', GUIDE.link('work-carries')))
    if sp.get('bridge'): o.append(f'<p class="cap">What it shows: {esc(strip_period(sp["bridge"]))}.</p>')
    if cites:
        rows.sort(key=lambda r: (-abs(r[5]), r[1] != 'supports', c.standalone(r[0]).lower()))
        ranks = comp_ranks([abs(r[5]) for r in rows])
        rk = '' if tied else '<th class="rk">#</th>'
        o.append(f'<table class="scored"><thead><tr>{rk}<th>Belief the work backs</th><th title="Whether the work supports or weakens the belief: the side of that belief&apos;s page it is listed on">Direction</th><th title="How strongly the work bears on the belief, from 0 to 1, argued on its linkage page">Linkage</th><th title="The belief&apos;s truth score on its own page, from 0 to 1">Truth</th><th>Carried truth</th></tr></thead><tbody>')
        for (u, side, d, cen, ct, w), r in zip(rows, ranks):
            num = '' if tied else f'<td class="rk">{r}</td>'
            o.append(f'<tr>{num}<td class="t">{H.a(u, c.standalone(u))}{relevance_links(c, pid, u, who="this work")}</td>'
                     f'<td class="{"ag" if side == "supports" else "di"}">{side}</td><td>{H.num(cen, d.get("link"))}</td><td>{H.num(c.truth(u), u)}</td><td class="sc">{sf(ct)}</td></tr>')
        o.append('</tbody></table>')
        acc = work_accuracy(c, pid)
        o.append(f'<p class="tot">Media truth score: {sf(acc)}.'
                 + (' Every one reads the same, so they are listed supports first rather than numbered.' if tied and len(rows) > 1 else '') + '</p>')
    if cites or sp.get('bridge'): o.append('</section>')
    # ---- quality and influence
    KD = KINDS['media']
    well, ill = sp['args']['agree'], sp['args']['disagree']
    well_form = add_form(H.up, 'argument', 'agree', key, first=not well, override={'label': 'Add a reason it makes its case well'})
    ill_form = add_form(H.up, 'argument', 'disagree', key, first=not ill, override={'label': 'Add a reason it does not'})
    if well or ill:
        o.append(H.section('Quality Arguments', 'Craft only: reasons here are about the work itself, never about whether the beliefs it backs are true.', GUIDE.link('work-quality')))
        o.append(two_sided(H, c, KD['agree'], KD['disagree'], media_pat_table(H, c, well, s['rows']['agree']) + well_form,
                           media_pat_table(H, c, ill, s['rows']['disagree']) + ill_form))
        o.append(f'<p class="tot">Total agree {f2(s["pro"])} · total disagree {f2(s["con"])} · quality {f2(s["truth"])}</p></section>')
    else: spare += [well_form, ill_form]
    shaped, little = sp.get('iargs', {}).get('agree', []), sp.get('iargs', {}).get('disagree', [])
    shaped_form = add_form(H.up, 'impact', 'agree', key, first=not (shaped or little))
    if shaped or little:
        o.append(H.section('Influence Arguments', 'Reasons here are about effect, never about quality; a bad book can be influential.', GUIDE.link('work-influence')))
        o.append(two_sided(H, c, 'Reasons to agree that the work has shaped what people think, say or do', 'Reasons to disagree',
                           media_pat_table(H, c, shaped, s['rows']['iagree']), media_pat_table(H, c, little, s['rows']['idisagree'])))
        o.append(f'<p class="tot">Total agree {f2(s["ipro"])} · total disagree {f2(s["icon"])} · influence {f2(s["impact"])}</p>')
        o.append(shaped_form + '</section>')
    else: spare.append(shaped_form)
    # ---- the strongest case against what it carries, from each belief's own page
    case = []
    for u, side, d in cites:
        other = 'disagree' if side == 'supports' else 'agree'
        pairs = list(zip(c.specs[u]['args'][other], c.stats(u)['rows'][other]))
        if not pairs: continue
        # the number that reason ends with on the belief's own page, so the two pages never give one reason two scores
        dd, r = max(pairs, key=lambda x: (counted_weight(x[1]), c.rank.of(x[0]['id']) if is_page(x[0].get('id')) else 0))
        case.append((u, side, dd, r))
    case.sort(key=lambda x: -round(counted_weight(x[3]), 2))
    if case:
        o.append(H.section('The Strongest Case Against What It Carries', 'Read from each belief’s own page; whether the work answers it is for a reader to check.', GUIDE.link('work-strongest')))
        o.append('<table class="scored"><thead><tr><th>Strongest reason on the other side</th><th>Against</th><th title="What the reason adds to the Score of that belief, as that belief&apos;s own page shows it">Total score</th></tr></thead><tbody>')
        for u, side, dd, r in case:
            o.append(f'<tr><td class="t">{H.rowtext(dd)}</td><td class="u">{H.a(u, c.short(u, 60))}</td><td class="sc">{f2(counted_weight(r))}</td></tr>')
        o.append('</tbody></table></section>')
    # ---- persuasion patterns
    named = {}
    for d in well + ill + shaped + little:
        for name, *_ in PERSUASION:
            if (d.get('pattern') or '').strip().lower() == name.lower(): named.setdefault(name, []).append(d)
    if named:
        o.append(H.section('Persuasion Patterns', 'Naming a pattern is a reason like any other; there is no automatic penalty for an accusation.', GUIDE.link('work-patterns')))
        o.append('<table class="plain"><thead><tr><th>Pattern</th><th>Where it is argued</th><th>Named on this page</th></tr></thead><tbody>')
        for name, what, where in PERSUASION:
            if name not in named: continue
            here = '; '.join(rowref(H, c, d) for d in named[name])
            o.append(f'<tr><td class="t"><strong>{esc(name)}</strong><div class="src">{esc(what)}</div></td><td class="u">{esc(where)}</td><td class="u">{here}</td></tr>')
        o.append('</tbody></table></section>')
    # ---- who gains
    gains = []
    for u, side, d in cites:
        for i in c.specs[u].get('int_sup' if side == 'supports' else 'int_opp', []):
            if is_page(i.get('id')): gains.append((i['id'], u))
    typed_gain, typed_pay = sp.get('int_sup', []), sp.get('int_opp', [])
    any_gain = bool(gains or typed_gain or typed_pay)
    if any_gain: o.append(H.section('Who Gains if the Audience Believes It', ('Read from each belief’s own page, for the side the work takes. ' if gains else '') + 'Listing them is not an accusation.', GUIDE.link('work-gains')))
    if gains:
        seen, rows = set(), []
        for ip, u in sorted(gains, key=lambda t: (-c.truth(t[0]), c.standalone(t[0]).lower())):
            if (ip, u) in seen: continue
            seen.add((ip, u)); rows.append((ip, u))
        o.append('<table class="scored"><thead><tr><th>Interest</th><th>Belief it is listed on</th><th>Validity</th></tr></thead><tbody>')
        for ip, u in rows:
            o.append(f'<tr><td class="t">{H.a(ip, c.standalone(ip))}</td><td class="u">{H.a(u, c.short(u, 60))}</td><td>{H.num(c.truth(ip), ip)}</td></tr>')
        o.append('</tbody></table>')
    if typed_gain or typed_pay:
        o.append(two_sided(H, c, 'Who gains, named on this page', 'Who pays, named on this page', simple_rows(H, c, typed_gain, votes=True), simple_rows(H, c, typed_pay, votes=True)))
    gain_form = add_form(H.up, 'interest', 'agree', key, first=not any_gain,
                         override={'label': 'Add who gains or pays', 'sides': ('gains if the audience believes it', 'pays if the audience believes it')})
    if any_gain: o.append(gain_form + '</section>')
    else: spare.append(gain_form)
    # ---- is it a great work: evidence and objective criteria
    ev_for, ev_against, crit = sp['evid']['for'], sp['evid']['against'], sp.get('criteria', [])
    ev_form = add_form(H.up, 'evidence', 'agree', key, first=not (ev_for or ev_against),
                       override={'label': 'Add a finding about how good it is', 'sides': ('the work is well made', 'it is not')})
    crit_form = add_form(H.up, 'criterion', 'agree', key, first=not crit, override={'label': 'Add a criterion for a great work'})
    great = bool(ev_for or ev_against or crit)
    if great: o.append(H.section('Is It a Great Work? Evidence and Objective Criteria', 'Shown, not counted: a finding here moves the quality score only through a reason that cites it.', GUIDE.link('work-criteria')))
    if ev_for or ev_against:
        o.append('<h3 class="sub">Evidence</h3>')
        o.append(two_sided(H, c, 'Supporting evidence (the work is well made)', 'Weakening evidence (it is not)', simple_rows(H, c, ev_for, votes=True), simple_rows(H, c, ev_against, votes=True)))
        o.append(ev_form)
    else: spare.append(ev_form)
    if crit:
        o.append(f'<h3 class="sub">Objective criteria for a great {esc(typ.lower())}</h3>')
        o.append('<table class="scored"><thead><tr><th>Criterion</th><th>How it is measured</th>' + ''.join(f'<th>{k.capitalize()}</th>' for k in RATED) + '<th>Latest reading</th></tr></thead><tbody>')
        for d in crit:
            st = ''.join(f'<div class="src">{lab}: {esc(d[k_])}</div>' for lab, k_ in (('Would strengthen', 'strengthen'), ('Would weaken', 'weaken')) if d.get(k_))
            o.append(f'<tr><td class="t">{H.rowtext(d)}{st}</td><td class="u">{linked(d.get("method") or "")}</td>' + ''.join(f'<td>{esc(d.get(k) or "")}</td>' for k in RATED)
                     + f'<td class="u">{linked(d.get("latest") or "")}</td></tr>')
        said = rated_by_hand(crit)
        o.append('</tbody></table><p class="cap">Every yardstick here is also listed on <a href="../media.html#yardsticks">the best works page</a>, with every work that carries a reading for it.'
                 + (f' {said}.' if said else '') + '</p>')
        o.append(crit_form)
    else: spare.append(crit_form)
    if great: o.append('</section>')
    # ---- predictions the work made
    pt, pf = sp.get('pred_true', []), sp.get('pred_false', [])
    pred_form = add_form(H.up, 'prediction', 'agree', key, first=not (pt or pf),
                         override={'label': 'Add a prediction the work made', 'hint': 'What the work said would happen, as one sentence',
                                   'source': 'By when, and how it turned out (optional)', 'sides': ('borne out so far', 'not borne out')})
    if pt or pf:
        o.append(H.section('Predictions the Work Made', 'Shown, not counted: one that failed counts once it is filed as a reason against the quality of the work.', GUIDE.link('work-predictions')))
        due = lambda d: f'<div class="src">By when, and how it turned out: {esc(d["deadline"])}</div>' if d.get('deadline') else ''
        o.append(two_sided(H, c, 'Borne out so far', 'Not borne out', simple_rows(H, c, pt, votes=True, line=due), simple_rows(H, c, pf, votes=True, line=due)))
        o.append(pred_form + '</section>')
    else: spare.append(pred_form)
    # ---- hidden assumptions and bias risks
    ah, af, bu, bd = sp.get('assume_hold', []), sp.get('assume_fail', []), sp.get('bias_up', []), sp.get('bias_down', [])
    assume_form = add_form(H.up, 'assumption', 'agree', key, first=not (ah or af),
                           override={'sides': ('required for the scores to hold', 'required for them to fail')})
    bias_form = add_form(H.up, 'bias', 'agree', key, first=not (bu or bd), override={'sides': ('inflating these scores', 'deflating them')})
    hidden = bool(ah or af or bu or bd)
    if hidden: o.append(H.section('Hidden Assumptions and Bias Risks', 'Each is a claim with its own page, scored like any other.', GUIDE.link('work-assumptions')))
    if ah or af: o.append(two_sided(H, c, KD['assume'][0], KD['assume'][1], simple_rows(H, c, ah), simple_rows(H, c, af)) + assume_form)
    else: spare.append(assume_form)
    if bu or bd: o.append(two_sided(H, c, KD['bias'][0], KD['bias'][1], simple_rows(H, c, bu, votes=True), simple_rows(H, c, bd, votes=True)) + bias_form)
    else: spare.append(bias_form)
    if hidden: o.append('</section>')
    # the Add link of every part this page does not show yet, so anything can still be started
    if spare: o.append(H.section(ADD_PARTS, None, GUIDE.link('todo')) + '<div class="forms">' + ''.join(spare) + '</div></section>')
    # ---- the derivation
    o.append(wordings(H, c, pid))
    o.append(used_on(H, c, pid))
    o.append(checks_section(H, c, pid))
    o.append(engine_table(H, c, pid))
    o.append(H.section('Contribute', None, GUIDE.link('related'), anchor='contribute') + take_part(H.up, 'work page', key)
             + '<p class="cap">The Add links take a reason either way, a finding, a yardstick, a prediction or who gains. '
             f'A belief this work bears on is added from that belief&apos;s page, under Media Resources. {GIT_NOTE}: this page is <code>{esc(key)}</code> in the pages table and what it lists is in the edges table.</p></section>')
    o.append(help_line(H.up) + credit(c, H.up))
    o.append(contribute_script(H.up, key, o))
    o.append(FOOT)
    return ''.join(o)

# ------------------------------------------------------------------------------------------------ site-level pages
HEAD_CSS = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;1,400'
            '&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&display=swap">')

def root_head(title, crumbs, up='', skip='Skip to the content', main_class=''):
    """The head of a page that is not a claim page: the home page, a topic, a list. `crumbs` is a list of
    (label, href) with the last one the page itself, which is not shown: its heading is the line under the trail,
    and the home page, with nothing above it, has no trail."""
    parts = [f'<a href="{h}">{esc(t)}</a>' for t, h in crumbs[:-1]]
    trail = f'<p class="crumb"><em>{" › ".join(parts)}</em></p>' if parts else ''
    cls = f' class="{main_class}"' if main_class else ''
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{esc(title)}</title>{HEAD_CSS}<link rel="stylesheet" href="{up}ise.css">{page_script(up)}</head><body>'
            f'<a class="skip" href="#main">{esc(skip)}</a><main id="main"{cls}>' + trail)

# The owner's own band for an interest that is not legitimate (docs/wiki, Likely Interests: "Invalid, 0-20: domination,
# tribal winning, pretextual claims"). Any reading under 0.50 once earned the label, so one weak objection was enough to
# print "Citizens want government decisions made on the merits" under the word pretextual at 0.49.
LOW_VALIDITY = 0.20

def low_validity(c, items):
    """The interests on one side whose Validity, at the two decimals the page shows, is in the band called invalid."""
    return [d for d in items if is_page(d.get('id')) and round(c.truth(d['id']), 2) <= LOW_VALIDITY]

def claim_kind(c, pid):
    """What kind of claim a page makes (claim_types.py), as (kind, how, words): the Type typed on a component row that
    uses it wins, then what the rows that use it are (a prediction, a finding, a law), then its own wording. The kind
    says which questions the page has to answer and which template it follows; no score reads it."""
    memo = c.__dict__.setdefault('_claim_kinds', {})
    if pid in memo: return memo[pid]
    uses = []
    for page, sec, col in c.uses.get(pid, []):
        if col != 'claim_id': continue
        typ = ''
        if sec == 'component':
            typ = next((str(d.get('type') or '') for d in c.specs.get(page, {}).get('components', []) if d.get('id') == pid), '')
        uses.append((sec, typ))
    memo[pid] = CT.read(c.standalone(pid), uses)
    return memo[pid]

def kind_line(c, pid, up='../'):
    """The item on the filing line naming a page's kind of claim, linked to what that kind has to answer. How the kind was read is
    in the Score panel, beside the kind of debate it sets."""
    kind = claim_kind(c, pid)[0]
    return (f'Kind of claim: <a href="{up}types.html#{kind}">{esc(CT.BY_ID[kind]["name"])}</a>')

# ------------------------------------------------------------------------------------------------ the Score
# One number on every heading, opening the rule for the page's kind of debate (score_rules.py says which).
def debate_of(c, pid):
    """The kind of debate a page holds (score_rules.debate): a belief or claim by its kind of claim, a factor page by its
    own kind. None for a work, whose page leads with no score."""
    k = c.kind(pid)
    if k in ('belief', 'claim'): return SR.debate(claim_kind(c, pid)[0])
    return SR.debate(k) if k in SR.DEBATE_RULE else None

def rule_of(c, pid):
    """The rule a page's Score is counted by (score_rules), None for a work. A kind of debate has one rule, with one
    exception: a page that argues a factor no Score multiplies by (a work's linkage to a belief, a reason's to an
    interest) keeps the rule that counts a reason once it is argued, because that is the number the media truth
    score and the importance rule read from it (Corpus.from_the_day)."""
    d = debate_of(c, pid)
    return None if d is None else SR.rule_for(d['id'], (d['id'],) if c.from_the_day(pid) else ())

def score_value(c, pid):
    """The one number a page leads with, by the rule for its kind of debate; None for a work. On a belief or claim page
    it is the net of everything filed, signed and open ended; on a page that argues a factor it runs from 0 to 1,
    because a factor is something a reason is multiplied by."""
    d = debate_of(c, pid)
    if d is None: return None
    s = c.stats(pid)
    return s['score'] if c.kind(pid) in ('belief', 'claim') or c.from_the_day(pid) else s['truth']

def score_text(c, pid):
    """The Score as the page shows it: a signed number where every reason is counted, a percent on a factor page."""
    d = debate_of(c, pid)
    if d is None: return ''
    v = score_value(c, pid)
    return sf(v) if rule_of(c, pid)['id'] == 'count' else pct(v)

def settled_outcome(s):
    """A belief's recorded outcome (outcome.reading) when it settles any part of the question, else None. What a belief
    predicted and was then observed counts first in its Score, and its reasons count for the part it leaves open."""
    oc = s.get('outcome')
    return oc if oc and oc['up'] + oc['down'] > 0 else None

def record_weight(r, way):
    """What is recorded on a settled prediction's own page weighs, toward the belief or against it, before the
    prediction's Linkage to the belief is counted (r is one row of outcome.reading)."""
    return r['happened'] if (r['side'] > 0) == (way == 'toward') else r['did_not']

def outcome_step(H, c, pid):
    """The Score's working once something the belief predicted has been observed: how much of the question what is
    recorded settles, which way, and the net of the reasons for the rest. '' when nothing recorded settles anything."""
    s = c.stats(pid); oc = settled_outcome(s)
    if not oc: return ''
    t = s['tally']
    way = 'toward' if oc['up'] > 0 else 'against'
    part = oc['up'] + oc['down']
    by = ''
    if oc['toward'] > 0 and oc['against'] > 0:
        what = f'the records of what happened point both ways and leave {f2(part)} of the question settled'
    else:
        r0, _ = OUTCOME.lead(c, oc, way)
        what = f'what is recorded on {H.a(r0["page"], strip_period(c.standalone(r0["page"])))} settles {f2(part)} of the question'
        # a link somebody has questioned: show the two numbers the settled part is the product of
        if r0['argued']: by = f' ({f2(record_weight(r0, way))} on record × Linkage {f2(r0["link"])})'
    return (f' What has happened counts first: {what} {"for" if way == "toward" else "against"} this belief{by}. That part of '
            f'everything filed, {f2(part)} × {f2(t["gross"])}, goes to the side it came out on, and the reasons keep the other '
            f'{f2(oc["rest"])}: {f2(oc["rest"])} × {sf(t["net"])} {"+" if way == "toward" else "−"} {f2(part)} × {f2(t["gross"])} = {sf(s["score"])}.')

def score_button(c, pid):
    """The Score on the heading line: one number, named in one word, that opens the rule behind it."""
    if score_value(c, pid) is None: return ''
    return (f'<button type="button" class="hs" popovertarget="score-how" title="How this score is worked out">'
            f'Score <b>{score_text(c, pid)}</b></button>')

def start_why(sp):
    """Why a page starts where it does, in words: what its score reads before anything is filed on it, and why."""
    b = EV.prior(sp, K)
    if b['factor']:
        return 'because a reason is taken ' + {'linkage': 'to bear on the claim it is filed under until somebody shows it does not',
                                               'uniqueness': 'to be a new point until somebody shows it repeats another'}[sp['kind']]
    if not b['grounded']: return 'a coin flip, because no source is recorded for it'
    return f'because of what it rests on ({esc(b["meaning"][:1].lower() + b["meaning"][1:])})'

def reasons_counted(t):
    """How many independent reasons a tally counts on each side, in words, and nothing where it counts none."""
    nn = lambda v: f'{v:g}' if v == int(v) else f'{v:.2f}'
    if not (t['reasons_for'] or t['reasons_against']): return ''
    return f'{nn(t["reasons_for"])} independent reason{"" if t["reasons_for"] == 1 else "s"} for and {nn(t["reasons_against"])} against'

def worded_alike(n):
    """That a reason is worded nearly as other reasons beside it are, in words."""
    return f'its wording is nearly that of {"another reason" if n == 2 else f"{n - 1} other reasons"} on the same side'

def most_valid(H, c, pid):
    """What an importance page's interests give, worked through, and nothing where none of them has a page of its own."""
    s = c.stats(pid)
    if not s.get('interests'): return ''
    top, v, bears, e = max(s['interests'], key=lambda x: x[3])
    n, k = len(interests_listed(c.specs[pid])), len(s['interests'])
    return (f'{n} interest{"" if n == 1 else "s"} listed{"" if k == n else f", {k} with a page of its own" if k == 1 else f", {k} with pages of their own"}. The most valid at stake is {rowref(H, c, top)}: validity {f2(v)} × linkage '
            f'{f2(bears)} = {pct(e)}.')

def score_here(H, c, pid):
    """The rule worked through with this page's own numbers, so the Score can be checked without the method page."""
    d = debate_of(c, pid); rule = rule_of(c, pid)['id']; s = c.stats(pid); sp = c.specs[pid]
    b = EV.prior(sp, K); w = f2(b['weight']); p0 = f2(b['p0'])
    if rule == 'count':
        t = s['tally']
        if not s['nrows']:
            return f'Nothing is filed for or against it yet, so its Score is {sf(0.0)}.'
        said = reasons_counted(t)
        found = lambda f: f' (findings {f2(f)} of it)' if abs(f) > 0.005 else ''
        return ((said + '. ' if said else '') + f'Everything for weighs {f2(t["weight_for"])}{found(t["findings_for"])}, everything against '
                f'{f2(t["weight_against"])}{found(t["findings_against"])}, each the sum of the Total scores shown under the reasons, '
                f'findings and predictions filed on it: {f2(t["weight_for"])} − {f2(t["weight_against"])} = {sf(t["net"])}.'
                + outcome_step(H, c, pid))
    if c.from_the_day(pid):
        t = s['counted']; held = f'{f2(t["listing"])} × {f2(t["start"])}'
        by = t['held_by']
        hold = (f' It needs a helping argument to be true, {rowref(H, c, by[0])}, and with everything filed on that claim\'s own page '
                f'counted, that holds this linkage to {pct(t["value"])}.' if by else
                f' Nobody has filed a reason here that it is a new point, and {worded_alike(t["alike"])}, so the {t["alike"]} share the worth '
                f'of one reason, which holds this uniqueness to {pct(t["value"])}.' if t.get('alike') else '')
        argued, lead = s['nagree'] + s['ndis'], ''
        if c.kind(pid) == 'importance':
            at_stake = most_valid(H, c, pid)
            if not argued: return (f'{at_stake} Nobody has filed a reason that it matters more or less yet, so its Score is where it starts.' if at_stake else
                                   f'No interest with a page of its own is listed yet, so its Score is where it starts, {pct(t["start"])}.')
            lead = f'{at_stake} That is where it starts. ' if at_stake else f'No interest with a page of its own is listed yet, so it starts at {pct(t["start"])}. '
        if not argued:
            return (f'Nobody has filed a reason for or against it yet, so {"it" if hold else "its Score"} {"starts at" if hold else "is where it starts,"} '
                    f'{pct(t["start"])}: {start_why(sp)}.' + hold)
        return (f'{lead}{reasons_n(s["nagree"])} filed for it and {s["ndis"]} against. Being listed counts as one reason nobody has argued '
                f'yet, {f2(t["listing"])}. Everything for weighs {f2(t["weight_for"])} and everything against '
                f'{f2(t["weight_against"])}, each the sum of the Total scores shown under the reasons: ({f2(t["weight_for"])} + {held}) ÷ '
                f'({f2(t["weight_for"])} + {f2(t["weight_against"])} + {f2(t["listing"])}) = {pct(t["unheld"])}.' + hold)
    if rule == 'importance':
        return most_valid(H, c, pid) or f'No interest with a page of its own is listed yet, so its Score is where it starts, {pct(s["truth"])}.'
    if s['pro'] + s['con'] <= 0:
        return f'Nothing argued here moves it yet, so its Score is where it starts, {pct(b["p0"])}: {start_why(sp)}.'
    return (f'Reasons to agree add {f2(s["pro"])} and reasons to disagree {f2(s["con"])}. It starts at {p0} with weight {w}, '
            f'{start_why(sp)}: ({f2(s["pro"])} + {w} × {p0}) ÷ ({f2(s["pro"])} + {f2(s["con"])} + {w}) = {pct(s["truth"])}.')

def score_panel(H, c, pid):
    """What the Score button opens: the kind of debate, the rule that scores it, this page's numbers in that rule, and,
    where the rule is not the truth score's, the truth score beside it, which is what the page passes up. A popover, so
    it opens with no script; it sits at the foot of the page, so a browser that cannot open it shows it there, after the
    arguments, and nothing is announced above them."""
    d = debate_of(c, pid)
    if d is None: return ''
    up = H.up; rule = rule_of(c, pid); rid = rule['id']; s = c.stats(pid); k = c.kind(pid)
    kind = f'<a href="{up}{d["href"]}">{esc(d["name"])}</a>' if d['href'] else esc(d['name'])
    read = f' How the kind was read: {esc(CT.describe(*claim_kind(c, pid)))}.' if k in ('belief', 'claim') else ''
    o = ['<div class="how" id="score-how" popover aria-labelledby="score-how-title">',
         '<button type="button" class="x" popovertarget="score-how" popovertargetaction="hide" aria-label="Close">×</button>',
         f'<p class="ht" id="score-how-title">How this score is worked out</p>',
         f'<p><span class="lab">Kind of debate</span> {kind}. {esc(d["asks"])}{read}</p>',
         f'<p><span class="lab">What settles it</span> {d["settles"]}</p>',
         f'<p><span class="lab">Rule</span> <a href="{up}{rule["href"]}">{esc(rule["name"])}</a>. {esc(rule["short"])}</p>',
         f'<p class="form">{esc(rule["formula"])}</p>',
         f'<p><span class="lab">Score</span> {score_here(H, c, pid)}</p>']
    if rid == 'count':
        cap = (f' Its logical validity is held down by the weakest premise it needs, {rowref(H, c, s["weakest_comp"])}.'
               if s.get('held') else '')
        o.append(f'<p><span class="lab">Truth score</span> {f2(s["truth"])}. What this page passes up to any page that lists it as a reason. '
                 f'It counts a reason only once an argument or a source stands behind it.{cap} '
                 f'<a href="{up}method.html#compared">How the two compare</a>.</p>')
    if c.from_the_day(pid):
        how = ('It reads the interests listed and no reason that it matters more or less.' if k == 'importance' else
               'It counts a reason filed here only once an argument or a source stands behind it.')
        o.append(f'<p><span class="lab">Truth score&apos;s reading</span> {f2(s["truth"])}. What a truth score multiplies the reason by. '
                 f'{how} <a href="{up}{rule["href"]}">How the two compare</a>.</p>')
    if d['id'] == 'policy' and k in ('belief', 'claim') and (s['cba']['ben'] or s['cba']['cos']):
        net = '' if s['netev'] is None else f': net expected value {sf(s["netev"])}'
        o.append('<p><span class="lab">Costs and benefits</span> Whether acting on it is worth what it costs is weighed apart from '
                 f'the Score, across everyone with a stake{net} (<a href="#costs">Cost-Benefit Analysis</a>).</p>')
    more = '<a href="#numbers">What the numbers are made of</a> · ' if k in ('belief', 'claim') else '<a href="#engine">Scoring Engine</a> · '
    if score_history(c, pid): more = '<a href="#history">Score History</a> · ' + more
    o.append(f'<p class="more">{more}<a href="{up}method.html#score">The Score, and the rule behind it</a></p></div>')
    return ''.join(o)

def rowref(H, c, d):
    """A row named inside a sentence: linked if it has a page, without its final full stop either way."""
    if is_page(d.get('id')): return H.a(d['id'], strip_period(c.text(d['id'])))
    return esc(strip_period(d.get('text') or d.get('advertised') or ''))

def sourced(c, d, above=()):
    """Whether anything filed for a reason names a source, on its own line or anywhere beneath it: a source or address
    filed with it, a strength its page declares, a finding on its page, or the same of a reason listed there, for it or
    against it. A sourced correction counts, because what the reason needs next is an answer to it and not a study."""
    if d.get('source') or d.get('url'): return True
    i = d.get('id')
    if not is_page(i) or i in above: return False
    sp = c.specs[i]
    return bool(sp.get('etype') or sp['evid']['for'] or sp['evid']['against']) or any(
        sourced(c, r, (*above, i)) for side in ('agree', 'disagree') for r in sp['args'][side])

def page_gaps(H, c, pid):
    """What this page needs right now, read off its own tables: the counterargument its strongest reason has not met,
    the reason resting on argument alone, the yardstick nobody has read. Each is (gap, where, who, the id of the form on
    the page it goes in). A gap points at something the page holds: a part nothing is filed in is not listed as
    missing (the owner, December 2026: "Just hide fields that don't have findings yet."), and its Add link is under
    Add to this page."""
    sp, s = c.specs[pid], c.stats(pid)
    out = []
    noun = 'claim' if c.kind(pid) == 'claim' else 'belief'
    ck = CT.BY_ID.get(claim_kind(c, pid)[0]) if noun == 'claim' else None
    # a claim is asked for a yardstick only when its kind's questions ask for one
    yard = ck is None or 'Objective Criteria' in kind_sections(ck)
    A, D = sp['args']['agree'], sp['args']['disagree']
    if len(D) < max(1, len(A)) or len(A) < max(1, len(D)):
        weak, strong, side = ('disagree', 'agree', 'Reasons to disagree') if len(D) <= len(A) else ('agree', 'disagree', 'Reasons to agree')
        pairs = list(zip(sp['args'][strong], s['rows'][strong]))
        top = max(pairs, key=lambda x: abs(x[1]['score']))[0] if pairs else None
        who = f'someone who holds the {noun}' if weak == 'agree' else f'someone who rejects the {noun}'
        if top: out.append((f'A reason to {weak} that answers: “{rowref(H, c, top)}”', f'{REASONS_TITLE[noun == "claim"]}, {side}', who, f'add-argument-{weak}'))
    # the line once read only the findings on the reason's own page, and told the reader of 604 pages that a sourced
    # reason rested on argument alone
    unsourced = [d for d in A + D if is_page(d.get('id')) and not sourced(c, d)]
    if unsourced:
        d = max(unsourced, key=lambda d: c.rank.of(d['id']))
        found = lambda p: any(c.specs[p]['evid'].values())
        ledger = found(pid) or any(found(d['id']) for d in A + D if is_page(d.get('id')))
        out.append((f'A study, record or dataset for “{rowref(H, c, d)}”, which rests on argument alone',
                    VERIFIED_ASKS if noun == 'claim' else 'Evidence Ledger' if ledger else ADD_PARTS, 'anyone with the source', 'add-evidence'))
    # a linkage people have argued down, with nothing listed that the argument needs in order to bear on the page
    loose = [(r['link'], d) for side in ('agree', 'disagree') for d, r in zip(sp['args'][side], s['rows'][side])
             if is_page(d.get('id')) and c.link_counts(d.get('link')) and r['link'] < 0.7 and not c.helping(d['link'])]
    if loose:
        v, d = min(loose, key=lambda x: x[0])
        out.append((f'The helping argument that “{rowref(H, c, d)}” needs in order to bear on this {noun}: its Linkage reads {H.num(v, d["link"])}',
                    'Contribute', 'anyone who makes the argument', 'contribute'))
    crit = sp.get('criteria', []) if yard else []
    unread = [d for d in crit if not (d.get('latest') or '').strip()]
    if unread:
        # no form takes a reading, so the gap goes where anything an Add link does not take goes
        out.append((f'The first sourced reading of “{rowref(H, c, unread[0])}”', 'Contribute', 'anyone with the number', 'contribute'))
    # last, so it never displaces the three above
    if yard and INTEGRITY.criteria_none_fail(c, sp):
        out.append(('A criterion that looks relevant and fails, scored low with its reason', 'Objective Criteria', 'anyone who can name a yardstick the belief does not meet', 'add-criterion'))
    return out[:3]

# No page carries a paragraph written for it (the owner, December 2026: "I don't want essays written for each page. I
# don't want it to be AI summaries. I don't want you to generate paragraphs. I want it to be a simple template and form
# that all similar pages share with no differences between any page except what rises to the top of a specific page
# based on score results. Remove all commentary, intros, outros like this from every page on the site and remember
# never to put them back."). The box of a hook, a question and an ask under a belief's heading, the typed bottom line
# on a scorecard, a check table or a work's page, and the Who They Are and Looked For and Not Found parts of a group
# page were all of that kind and are gone; ise_tables.RETIRED says which cells held them, and the tables carry none.

# ------------------------------------------------------------------------------------------------ taking part
# There is no server. A form on a page is a GET to GitHub's new-issue address, prefilled from the fields the
# issue form declares; contribute.js checks what is typed against every claim in the tables first, so a
# duplicate becomes a vote for the claim already here. A vote is shown and never counted: no scorer reads
# content/votes.csv, so however many people like a claim, none of its scores moves.
REPO = 'https://github.com/myklob/ideastockexchange'
NEW_ISSUE = REPO + '/issues/new'
SIGNUP = 'https://github.com/signup'
VOTE_NOTE = 'A vote says what a person feels is true, not what is true. Votes are shown next to what the analysis says and never move a score.'
VOTE_HOW = 'Thumbs up when a claim feels true to you, thumbs down when it feels false. One click is the whole vote, with no account.'
GIT_NOTE = 'If you would rather use git, everything here is stored in the <a href="%s">repository</a>' % REPO
NEXT_NOTE = ('What happens next: a check runs for a claim already saying the same thing, then your submission either counts '
             'as your vote for that claim or opens a pull request with your post for the maintainer to merge.')
# One entry per section a page can take a row in. label: the form's heading ("%s" takes the side); hint: the
# placeholder in the text box; source: the placeholder of the one-line field under it, or None for no field;
# sides: the two labels of the side switch, or None when the section has no side; cats: fixed categories a
# topic cell is filed in, as (value, label), or a placeholder string for a typed one; url: whether the form
# takes an address and a date that intake folds into the source text.
def _f(label, hint, source=None, sides=None, cats=None, url=False, term=False, est=False, reading=None):
    return {'label': label, 'hint': hint, 'source': source, 'sides': sides, 'cats': cats, 'url': url, 'term': term, 'est': est, 'reading': reading}
FORMS = {
    'argument': _f('Add a reason to %s', 'One complete sentence that could headline a page of its own'),
    'evidence': _f('Add a finding', 'What was found, by whom and when, as one sentence',
                   'Where it can be checked: title, producer, year (optional)', ('supports the claim', 'weakens the claim'), url=True),
    'prediction': _f('Add a prediction', 'What the world should show, as one sentence',
                     'By when, and how it gets settled (optional)', ('follows if the claim is true', 'follows if the claim is false')),
    'criterion': _f('Add a criterion', 'A measurement both sides would accept in advance', 'How it is measured (optional)',
                    reading='The latest reading: the figure first, then its source (optional)'),
    'cba': _f('Add a cost or benefit', 'Who gains or pays what, as one sentence, including effects on people outside the deal (externalities)', 'How the estimate is known: title, producer, year (optional)',
              ('a benefit', 'a cost'), est=True),
    'interest': _f('Add an interest', 'Who wants what, as one sentence', 'Where it is on record (optional)',
                   ('of supporters', 'of opponents')),
    'falsify': _f('Add evidence that would move this', 'What result, from what kind of source, by when, as one sentence',
                  'Where such a result would be published (optional)', ('would strengthen it', 'would weaken it')),
    'assumption': _f('Add an assumption', 'What must be true for a side to be right, as one sentence', None,
                     ('to accept the claim', 'to reject the claim')),
    'component': _f('Add a component claim', 'One part of the claim above, as a claim of its own'),
    'short_term': _f('Add a short-term effect', 'What happens in the first two years, as one sentence: an immediate effect or a transition cost'),
    'long_term': _f('Add a long-term effect', 'What happens five years on, as one sentence: a sustained effect or a structural change'),
    'value': _f('Add a value', 'A value both sides hold but rank differently, in a few words', 'Why the two sides rank it differently (optional)'),
    'shared_interest': _f('Add a shared interest', 'An interest both sides hold, as one sentence', 'A direction both sides could take (optional)'),
    'compromise': _f('Add a compromise', 'A deal both sides could live with, as one sentence', 'What it rests on (optional)'),
    'alternative': _f('Add a best alternative', 'What this side would do if nothing is agreed, as one sentence that names who', None, ('of supporters', 'of opponents')),
    'motive': _f('Add a motive', 'The advertised reason, as one sentence', 'What the record suggests the actual reason is (optional)',
                 ('of supporters', 'of opponents')),
    'dispute': _f('Add a point of dispute', 'What exactly is disputed, as one sentence', 'What would move it (optional)'),
    'obstacle': _f('Add an obstacle', 'What stands in the way of this side changing its mind, as one sentence, such as what stops it acknowledging the other side\'s costs or benefits', None,
                   ('for supporters', 'for opponents')),
    'bias': _f('Add a bias', 'A habit of thought that could be shaping a side, as one sentence, for example confirmation bias, motivated reasoning or availability', None,
               ('affecting supporters', 'affecting opponents')),
    'media': _f('Add a book, study, film, song or other work', 'The work, by title, author and year', 'Where to find it (optional)',
                ('supports the claim', 'weakens the claim'), url=True),
    'law': _f('Add a law or ruling', 'The law or ruling, local, state, federal or international, and what it assumes, as one sentence', 'Where it is on record (optional)',
              ('assumes the claim', 'complicates the claim'), url=True),
    'upstream': _f('Add a broader belief', 'A broader principle this inherits from, as one sentence', None,
                   ('supports the claim', 'opposes the claim')),
    'downstream': _f('Add a narrower belief', 'A narrower belief that inherits from this, as one sentence', None,
                     ('supports the claim', 'opposes the claim')),
    'similar': _f('Add a similar belief', 'Another wording of this claim, as one sentence', None, ('more extreme', 'more moderate')),
    'definition': _f('Add a definition', 'What the term means here, as one sentence', 'The term being defined', term=True),
    'person': _f('Add a person on the record', 'Who, and what they said or did, as one sentence', 'Where it is on record (optional)',
                 ('agreeing', 'disagreeing'), url=True),
    'impact': _f('Add a reason about its influence', 'One complete sentence about whether the work changed what people think, say or do, not how good it is', None,
                 ('it changed what people think or do', 'it changed little')),
    'interest_listing': _f('Add an interest it speaks to', 'Who wants what, as one sentence', 'Where it is on record (optional)'),
    'belief': _f('Propose a belief', 'One complete sentence someone could agree or disagree with'),
    # a topic page's cells
    'direction': _f('Add a belief at a position', 'A belief about this topic, as one sentence', None, None,
                    [('-100', 'Strongly oppose'), ('-50', 'Skeptical'), ('0', 'Neutral or nuanced'), ('+50', 'Supportive'), ('+100', 'Strongly support')]),
    'strength': _f('Add a belief at a strength', 'A belief about this topic, as one sentence', None, ('for the topic', 'against the topic'),
                   [('Modest', 'Modest'), ('Moderate', 'Moderate'), ('Strong', 'Strong'), ('Total', 'Total')]),
    'rung': _f('Add a belief at a rung', 'A belief about this topic, as one sentence', None, ('for the topic', 'against the topic'),
               'general, political, topic, a branch letter like A, or a leaf like A.1'),
    'stack': _f('Add an assumption behind a position', 'What a person must accept to hold the position, as one sentence', None, None,
                [('oppose', 'To strongly oppose'), ('skeptical', 'To be skeptical'), ('mixed', 'Mixed'), ('supportive', 'To be supportive'),
                 ('support', 'To strongly support'), ('split', 'The core split between the sides')]),
    'topic_values': _f('Add a value a side advertises', 'The value, in a few words', None, ('supporting the topic', 'opposing the topic')),
    'engagement': _f('Add what engagement looks like', 'What a person at this level does, as one sentence', 'An example (optional)',
                     ('for the topic', 'against the topic'),
                     [('1', '1. Preference'), ('2', '2. Active advocacy'), ('3', '3. Principled non-compliance'), ('4', '4. Civil disobedience')]),
    'common': _f('Add common ground', 'A shared interest, a real value conflict or a compromise, as one sentence', None, None,
                 [('shared', 'A shared interest'), ('conflict', 'A real value conflict'), ('compromise', 'A compromise candidate')]),
    'criteria': _f('Add a criterion for this topic', 'A measurement both sides would accept in advance', 'The latest reading: the figure first, then its source (optional)'),
    'related': _f('Add a related topic', 'The name of the topic', None, None,
                  [('parent', 'A broader topic'), ('child', 'A sub-issue'), ('sibling', 'A related topic'), ('opposing', 'An opposing view')]),
}
# the sections that render as a belief-page section of this name, for the first-entry forms under ADD_PARTS
ADD_PARTS = 'Add to this page'
FORM_SECTIONS = {'Evidence Ledger': ('evidence',), 'Falsifiability Test': ('falsify',), 'Testable Predictions': ('prediction',),
                 'Objective Criteria': ('criterion',), 'Cost-Benefit Analysis': ('cba', 'short_term', 'long_term'),
                 'Logical Anatomy': ('component', 'assumption'),
                 'Interests, Not Positions': ('interest', 'value', 'shared_interest', 'compromise', 'alternative', 'motive', 'dispute', 'obstacle', 'bias'),
                 'Media Resources': ('media',), 'Legal Framework': ('law',), 'General to Specific Belief Mapping': ('upstream', 'downstream'),
                 'Similar Beliefs': ('similar',), 'Definitions': ('definition',), 'People on the Record': ('person',)}
# the sections whose form takes a reader to a GitHub issue: everything but a vote, and these are the tables a
# belief page carries, in the page's own order
BELIEF_FORMS = ('argument', 'evidence', 'criterion', 'falsify', 'prediction', 'component', 'assumption', 'cba', 'short_term', 'long_term',
                'value', 'interest', 'shared_interest', 'compromise', 'alternative', 'motive', 'dispute', 'obstacle', 'bias', 'media', 'law',
                'upstream', 'downstream', 'similar', 'definition', 'person')


def _q(params):
    from urllib.parse import urlencode, quote
    return urlencode([(k, v) for k, v in params if v], quote_via=quote)


# the prefix of the issue title each form arrives under when no script rebuilt it from the text typed
TITLES = {'argument': {'agree': 'Reason to agree', 'disagree': 'Reason to disagree'}, 'evidence': 'Evidence',
          'prediction': 'Prediction', 'criterion': 'Criterion', 'cba': 'Cost or benefit', 'interest': 'Interest',
          'belief': 'Belief', 'falsify': 'Would move it', 'assumption': 'Assumption', 'component': 'Component',
          'short_term': 'Short-term effect', 'long_term': 'Long-term effect', 'value': 'Value', 'shared_interest': 'Shared interest',
          'compromise': 'Compromise', 'alternative': 'Best alternative', 'motive': 'Motive', 'dispute': 'Dispute', 'obstacle': 'Obstacle', 'bias': 'Bias',
          'media': 'Work', 'law': 'Law', 'upstream': 'Broader belief', 'downstream': 'Narrower belief', 'similar': 'Similar belief',
          'definition': 'Definition', 'person': 'On the record', 'impact': 'Influence', 'interest_listing': 'Interest at stake',
          'direction': 'Position', 'strength': 'Claim strength', 'rung': 'Rung', 'stack': 'Assumption behind a position',
          'topic_values': 'Value', 'engagement': 'Engagement', 'common': 'Common ground', 'criteria': 'Criterion', 'related': 'Related topic'}


def clip(text, n):
    """At most `n` characters, cut at a word."""
    text = ' '.join((text or '').split())
    return text if len(text) <= n else text[:n].rsplit(' ', 1)[0].rstrip(',;:') + '…'


def github_link(query, words, attrs=' rel="nofollow"'):
    """A link on a belief, claim or other page to one of GitHub's filled-in forms: the fields intake reads and nothing
    else. contribute.js adds the title (the claim in words) and the new tab as the link is used, so the claim is not
    written out again inside every address; with scripts off the title is the form's own and every field is filled in."""
    return f'<a href="{esc(NEW_ISSUE + "?" + _q(query))}"{attrs}>{esc(words)}</a>'


def vote_title(key, vote, on=None, text=None, on_text=None):
    """The issue title a vote arrives under: the thumb the reader clicked and the claim in words, so the GitHub
    page says what is being voted on before anything else does. contribute.js writes the same title."""
    up = vote == 'agree'
    if on:
        return (f'{"👍 Strong linkage" if up else "👎 Weak linkage"}: "{clip(text or key, 70)}" '
                f'{"bears" if up else "bears little"} on "{clip(on_text or on, 70)}"')
    return f'{"👍 Feels true" if up else "👎 Feels false"}: {clip(text or key, 120)}'


def vote_url(key, vote, on=None, text=None, on_text=None):
    """A prefilled vote issue. With `on`, the vote is on whether the claim `key` bears on the page `on`, which is a
    vote on the argument as an argument; without it, on whether the claim is true. `text` and `on_text` are the
    two claims in words, for the title. A thumb leaves them out where the page has the words beside it, and contribute.js
    adds the same title as the thumb is used; intake reads only the fields."""
    title = [('labels', 'vote'), ('title', vote_title(key, vote, on, text, on_text))] if text else []
    return f'{NEW_ISSUE}?' + _q([('template', 'vote.yml'), *title, ('page', key), ('vote', vote), ('on', on)])


def votes_search(key):
    """Every vote on a page, as GitHub lists the issues that recorded them."""
    from urllib.parse import quote
    return f'{REPO}/issues?q=' + quote(f'label:vote "{key}"', safe='')


VOTE_GO = 'A vote says what you feel, not what is true.'
# a weak linkage is about this one question: the same argument may bear strongly on another belief
WEAK_TIP = 'This is about that one question; on another belief its linkage is separate.'
# what a page whose links leave for GitHub says once, at its foot, with the links it means in front
GITHUB_FORM = '%s opens a filled-in form on GitHub, which needs a free account.'
# on a link that files something on GitHub from a list: the form opens in a new tab, so the list being read is kept.
# A thumb is not one of these: contribute.js keeps the vote in the reader's browser and leaves the page where it is.
LEAVES = ' target="_blank" rel="nofollow noopener"'


# Reader accounts (signin.py), as this build was told of them. Off unless build() is handed a project, and read by
# nothing that scores a page: it decides whether a page says Sign in, and how a thumb's count is written.
ACCT = dict(SIGNIN.OFF)


def thumb(url, vote, word, tip, count, github=None):
    """One thumb: the icon, the count beside it, and the word a screen reader says in place of the icon. Its hover text
    ends with VOTE_GO, and a weak linkage's with WEAK_TIP before it, which page.js adds because every thumb says the same.
    Where readers have accounts, `github` is how many of the count came through GitHub's form: account.js shows a
    signed-in reader that many and the public votes the accounts hold now, so the count they see is the one they move."""
    g = f' data-g="{github}"' if github else ''
    return (f'<a class="vote {"up" if vote == "agree" else "down"}" title="{esc(f"{tip} ({count} counted so far).")}" '
            f'href="{esc(url)}" rel="nofollow"{g}><span class="sr">{esc(word)}</span><span class="vc">{count}</span></a>')


def github_votes(c, item):
    """The votes on a thumb's item ('key', or 'key on' for a linkage) that came through GitHub's form, where the count
    beside the thumb also holds votes from accounts; None where it holds nothing else."""
    return getattr(c, 'vote_github', {}).get(item, {'agree': 0, 'disagree': 0}) if SIGNIN.on(ACCT) else None


def who_voted(c, item, key):
    """The link to who voted on an item: the site's own list where readers have accounts, GitHub's list of the issues
    that recorded each vote where they do not."""
    if SIGNIN.on(ACCT):
        from urllib.parse import quote
        return f'<a class="vn" href="../{SIGNIN.PAGE}?on={quote(item)}">see who voted</a>'
    return f'<a class="vn" href="{esc(votes_search(key))}" rel="nofollow">see who voted</a>'


def vote_links(c, pid, words=('Feels true', 'Feels false'), lead=None, detail=False,
               tips=('This claim feels true to me', 'This claim feels false to me')):
    """A thumb up and a thumb down for a page, each with its count, zero included. On an argument row a second pair
    asks about the row's importance page, with `lead` saying what the question is. `detail` is for a heading line:
    it adds a link to who voted and, once MIN_VOTERS have, the share that agrees beside the truth score."""
    key = c.key[pid]; n = getattr(c, 'votes', {}).get(key) or {'agree': 0, 'disagree': 0}
    # a claim's words are its page's heading and its line's link; a factor page's question is in two halves on its own
    # heading and nowhere on a line, so a vote on one carries its words
    said = None if c.kind(pid) in ('belief', 'claim', 'interest', 'media') else c.standalone(pid)
    if lead is None and words[0] == 'Feels true': lead = 'Feels true:'
    out = ['<span class="votes">' + (f'<span class="vl">{esc(lead)}</span> ' if lead else '')]
    g = github_votes(c, key)
    for v, w, t in zip(('agree', 'disagree'), words, tips):
        out.append(thumb(vote_url(key, v, text=said), v, w, t, n[v], g and g[v]) + ' ')
    total = n['agree'] + n['disagree']
    if detail and total:
        out.append(who_voted(c, key, key) + ' ')
        # the share and its gap from the analysis wait for MIN_VOTERS, as the ranked list does: one vote is 100%
        if total >= MIN_VOTERS:
            share = n['agree'] / total
            out.append(f'<span class="vn">· {pct(share)} of voters say it feels true vs a truth score of {f2(c.truth(pid))}, gap {sf(share - c.truth(pid))}</span>')
    out.append('</span>')
    return ''.join(out)


def support_scale(c, pid):
    """Where a belief or claim page asks how much the reader supports it, from 1 to 10. A thumb under a reason says what
    feels right or wrong; this is asked only on the page of the claim itself. contribute.js draws the ten buttons,
    because they do nothing without it, and keeps the answer in the reader's browser. No score reads it."""
    return f'<div class="rate" data-rate="{esc(c.key[pid])}" data-noun="{c.kind(pid)}"></div>'


def relevance_links(c, x, y, lead='Linkage:', detail=False, here=None, who='it'):
    """Thumbs up and down on whether the claim `x` is relevant to the page `y`: one vote per person on the pair,
    kept apart from votes on whether `x` is true. The same pair, with the same counts, is on every row that files
    `x` under `y`, on the heading of the linkage page that argues it and on the work's page when `x` is a work.
    The hover text says "this page" only when `y` is the page being read (`here`) and names `y` otherwise: a
    finding in a belief's ledger can be filed under one of its reasons, and a linkage page's heading asks about
    the conclusion it names. `who` is what the hover calls `x`: a work's page passes "this work", because there
    the row's text is the belief and "it" would read as the belief."""
    kx, ky = c.key[x], c.key[y]; n = getattr(c, 'relevance', {}).get((kx, ky)) or {'agree': 0, 'disagree': 0}
    # the title's words are on the page when `y` is the page being read and its heading is the claim itself
    said = () if y == here and c.kind(y) in ('belief', 'claim', 'interest', 'media') else (c.standalone(x), c.standalone(y))
    to = 'this page' if y == here else f'“{clip(strip_period(c.standalone(y)), 70)}”'
    out = ['<span class="votes rel">' + (f'<span class="vl">{esc(lead)}</span> ' if lead else '')]
    g = github_votes(c, f'{kx} {ky}')
    for v, w, t in (('agree', 'strong', f'Strong: {who} bears on {to}'), ('disagree', 'weak', f'Weak: {who} bears little on {to}')):
        out.append(thumb(vote_url(kx, v, ky, *said), v, w, t, n[v], g and g[v]) + ' ')
    if detail and n['agree'] + n['disagree']:
        out.append(who_voted(c, f'{kx} {ky}', kx))
    out.append('</span>')
    return ''.join(out)


def row_votes(c, pid, d, on, here=None, noun='argument', more=''):
    """A row's thumbs: on whether its claim `pid` is true and, under them, on the row as an argument. The first
    pair is labelled when the others follow it, so each pair says which question it answers. `noun` is what the row
    is, for the link that responds to it: an argument, a finding, a prediction or a work."""
    edge = edge_vote_links(c, d, on, on if here is None else here)
    respond = respond_link(c, on, pid, noun) if on is not None and pid != on and pid in c.key else ''
    needs = helping_line(c, d) + more
    return ('<div class="acts">' + vote_links(c, pid, lead='Feels true:' if edge or respond else None) + edge
            + (f'</div>{needs}<div class="acts">' if needs else '') + respond + '</div>')


HELPING = 'Necessary helping arguments'
HELPING_TIP = ('What has to be true before this argument, if true, bears on the claim it is listed under. Each is argued on its own page, '
               'and its Linkage says how far the argument needs it')
NEEDED_TIP = ('How far the argument needs this claim, from 0 to 1. Suppose the argument true and this claim false: if the argument would '
              'still bear on the claim it is listed under, it does not need this one. A reason that says so lowers this number and loosens the hold')

def needed_fact(c, lid, h, up='../'):
    """A helping argument's own Linkage, how far the step needs it, as a link to where that is argued: its linkage page
    once somebody has argued it, and until then the page that takes a reason either way (the owner, December 2026, of a
    claim listed as necessary that the argument did not need: "You would need linkage scores for these 'necessary'
    arguments"). The number was always counted (tally.limit); it was shown only on the linkage page."""
    if not is_page(h.get('id')): return ''
    nl = h.get('link')
    where = (f'{up}p/{c.href(nl)}"' if is_page(nl) else
             f'{up}respond.html?page={esc(c.key[lid])}&amp;row={esc(c.key[h["id"]])}&amp;as=helping" rel="nofollow"')
    return (f'<a class="nd" href="{where}><abbr{tip_attr(NEEDED_TIP)}>Linkage</abbr> '
            f'<span class="n{"" if is_page(nl) else " c"}">{f2(c.link_shown(nl))}</span></a>')


def helping_line(c, d, up='../'):
    """Under an argument, the claims it needs to be true before it bears on the page it is listed on, each linked to
    the page that argues it (the owner, December 2026: "Arguments with lower linkage scores that need connecting
    arguments should list necessary assumptions"). They are filed on the argument's linkage page, because they
    belong to this one step and not to the argument. Each is followed by its own Linkage, how far the argument needs
    it, and each one holding the linkage down says so."""
    lid = d.get('link'); rows = c.helping(lid)
    if not rows: return ''
    t = c.stats(lid)['counted']; by = t['held_by']
    limit = {id(h): v for h, v in t['helping']}
    rows = sorted(rows, key=lambda h: limit[id(h)])
    said = []
    for h in rows:
        words = esc(c.rowtext(h))
        said.append((f'<a href="{up}p/{c.href(h["id"])}">{words}</a> {needed_fact(c, lid, h, up)}' if is_page(h.get('id')) else words)
                    + (f' (holds Linkage to {f2(by[1])})' if by and f2(limit[id(h)]) == f2(by[1]) else ''))
    return (f'<div class="src needs"><span class="vl"><abbr{tip_attr(HELPING_TIP)}>{HELPING}:</abbr></span> '
            + ' '.join(f'<span>{s}</span>' for s in said) + '</div>')


def edge_vote_links(c, d, on=None, here=None):
    """A reader can vote on an argument as an argument, not only on whether its claim is true: strong or weak on
    its linkage to the page it is filed on (`on`), and, when the row has an importance page, high or low on its
    importance, which is a vote on that page. Each lead is the name of the score the vote is about, the word the
    row's own line uses. No vote moves a score."""
    out = []
    if on is not None and is_page(d.get('id')) and d['id'] != on: out.append(relevance_links(c, d['id'], on, here=here))
    if is_page(d.get('imp')): out.append(vote_links(c, d['imp'], ('high', 'low'), 'Importance:',
                                                    tips=('High: it matters to the claim it is listed under',
                                                          'Low: it matters little to the claim it is listed under. This is about that one '
                                                          'question; on another belief its importance is separate')))
    return ''.join(out)


RESPOND_TOKEN = {'helping argument': 'helping'}      # the word in a Respond link's address, where the noun is two


def respond_link(c, on, x, noun='argument', up='../'):
    """The link under a row that opens respond.html for it: the row `x` as listed on the page `on`. It says what it does
    in its own words (the owner, December 2026, could not tell what "argue about this belief" meant or why it led to a
    list of every kind of post), and a row listed on a page is an argument, not a belief."""
    return (f'<a class="argue" href="{up}respond.html?page={esc(c.key[on])}&amp;row={esc(c.key[x])}&amp;as={RESPOND_TOKEN.get(noun, noun)}" rel="nofollow">'
            f'Respond to this {noun}</a>')


# the wording of a form that a link can hand its form: each changes words in a field the section's form already has
SAID = ('hint', 'source', 'sides')


def add_form(up, section, side='agree', page=None, topic=None, first=False, labelled=True, choose=None, choose_label=None, override=None):
    """One form of section E. `up` is how the page reaches the site root ('' at the root, '../' under p/ and
    t/), which is where contribute.js finds data/claims_index.json. A topic page passes its key as `page` and one
    of ise_tables.TOPIC_SECTIONS as `section`; the row then lands in that topic's cell.

    What the page carries is one line, the link that opens the form, and not the form: a form under every table
    was half of all the HTML on the site, every byte of it repeated on every page. The forms are written once, to
    data/forms.html (forms_fragment), and contribute.js builds a link's form from there the first time the link is
    used: the link names the section, its words the form's heading, and data-o any wording `override` changed. The
    link's id is the id the form had, so a link to #add-... still lands.

    It is a button of one of the two small forms at the foot of the page (github_forms), which hold what every link
    on the page has in common: the address of GitHub's own form, the page and the side. So with scripts off, or before
    the forms have arrived, it goes to GitHub's form for the same table with the page, section and side filled in, as
    the address written out on every link did, at a third of the bytes: those addresses were 105 MB of the site.

    Three forms stay whole on the page, a popover behind a button that opens it with no script: the one that
    proposes a belief, which goes to another issue form; a list page's, which passes `choose`, the (key, label)
    pages the row could go on, for the reader to pick one; and one with no visible heading. So does a form whose
    `override` changes more than words (label, hint, source, sides), which a link cannot carry. `override` is for a
    section that reads differently in a different place, as a prediction does on a work's page."""
    base, said = FORMS[section], override or {}
    fid, label, form = _form(up, section, side, page, topic, first, labelled, choose, choose_label, override)
    words = all(k == 'label' or (k in SAID and bool(v) == bool(base[k])) for k, v in said.items())
    if section == 'belief' or choose or not labelled or not page or not words:
        return f'<button type="button" class="addlink" popovertarget="{fid}">{esc(label)}</button>' + form
    o = {k: said[k] for k in SAID if k in said and said[k] != base[k]}
    # single quotes around the JSON, so its own double quotes cost a byte each and not six
    o = (" data-o='" + html.escape(json.dumps(o, separators=(',', ':'), ensure_ascii=False), quote=False).replace("'", '&#39;') + "'") if o else ''
    return f'<button class="addlink" form="{ADD_FORM[side]}" id="{fid}" name="section" value="{section}"{o}>{esc(label)}</button>'


def _form(up, section, side='agree', page=None, topic=None, first=False, labelled=True, choose=None, choose_label=None, override=None):
    """A form's id, its heading and its markup. Without a script the form still works: it is a GET to GitHub's
    new-issue address, which prefills the fields it knows from the query and ignores the rest. The close button is
    the script's, and without it a click outside the form or the Escape key closes it."""
    F = dict(FORMS[section], **(override or {}))
    label, hint, source, sides, cats = F['label'], F['hint'], F['source'], F['sides'], F['cats']
    belief = section == 'belief'
    fid = 'add-' + section + (f'-{side}' if section == 'argument' else '')
    if section == 'argument' and '%s' in label: label = label % side
    if first: label = re.sub(r'^Add an? ', 'Add the first ', label)
    if choose: page = choose[0][0]
    o = [f'<form class="add" id="{fid}" popover method="get" action="{NEW_ISSUE}" target="_blank" rel="noopener" '
         f'data-index="{up}data/claims_index.json" data-page="{esc(page or "")}" data-section="{section}" data-side="{side}" data-repo="{REPO}">']
    # the title is what a submission with no script arrives under; the script rebuilds it with the first words typed
    hidden = [('template', 'belief.yml' if belief else 'contribute.yml'), ('labels', 'belief' if belief else 'contribution'),
              ('title', (TITLES['argument'][side] if section == 'argument' else TITLES[section]) + ': ')]
    if not belief: hidden += ([] if choose else [('page', page or '')]) + [('section', section)]
    if not belief and not sides: hidden.append(('side', side))
    if belief and topic: hidden.append(('topic', topic))
    o += [f'<input type="hidden" name="{k}" value="{esc(v)}">' for k, v in hidden]
    cls = '' if labelled else ' class="vh"'
    o.append(f'<label for="{fid}-text"{cls}>{esc(label)}</label>')
    o.append(f'<textarea id="{fid}-text" name="text" rows="2" required placeholder="{esc(hint)}"></textarea>')
    if choose:
        opts = ''.join(f'<option value="{esc(k)}">{esc(t)}</option>' for k, t in choose)
        o.append(f'<label class="lab" for="{fid}-page">{esc(choose_label or "The page it goes on")}</label>'
                 f'<select id="{fid}-page" name="page" onchange="this.form.setAttribute(\'data-page\',this.value)">{opts}</select>')
    if sides:
        opts = ''.join(f'<option value="{v}"{" selected" if v == side else ""}>{esc(t)}</option>' for v, t in zip(('agree', 'disagree'), sides))
        o.append(f'<label class="lab" for="{fid}-side">Which side</label>'
                 f'<select id="{fid}-side" name="side" onchange="this.form.setAttribute(\'data-side\',this.value)">{opts}</select>')
    if isinstance(cats, list):
        opts = ''.join(f'<option value="{esc(v)}">{esc(t)}</option>' for v, t in cats)
        o.append(f'<label class="lab" for="{fid}-category">Where it goes</label><select id="{fid}-category" name="category">{opts}</select>')
    elif cats:
        o.append(f'<input id="{fid}-category" name="category" required placeholder="{esc(cats)}" aria-label="{esc(cats)}">')
    if source:
        req = ' required' if F['term'] else ''
        o.append(f'<input id="{fid}-source" name="source"{req} placeholder="{esc(source)}" aria-label="{esc(source)}">')
    if F['reading']: o.append(f'<input id="{fid}-reading" name="reading" placeholder="{esc(F["reading"])}" aria-label="{esc(F["reading"])}">')
    if F['est']:
        # the estimate, its range and its units, each optional; intake copies a number onto the row only when it is one
        o.append(f'<input id="{fid}-units" name="units" placeholder="In what units: dollars per year, cases, hours (optional)" '
                 f'aria-label="In what units (optional)">')
        o.append('<span class="est">' + ''.join(
            f'<input id="{fid}-{n}" name="{n}" type="number" step="any" min="0" placeholder="{esc(ph)}" aria-label="{esc(ph)} (optional)">'
            for n, ph in (('magnitude', 'Best estimate'), ('mag_low', 'Low end'), ('mag_high', 'High end'))) + '</span>')
        o.append(f'<input id="{fid}-who" name="who" placeholder="Who gains or pays: an interest, in its own words (optional)" '
                 f'aria-label="Who gains or pays (optional)">')
    if F['url']:
        o.append(f'<input id="{fid}-url" name="url" type="url" placeholder="Its address on the web (optional)" aria-label="Its address on the web (optional)">')
        o.append(f'<label class="lab" for="{fid}-date">Date you checked it (optional)</label><input id="{fid}-date" name="date" type="date">')
    if belief and not topic: o.append(f'<input id="{fid}-topic" name="topic" placeholder="Topic it belongs under (optional)" aria-label="Topic it belongs under (optional)">')
    o.append('<button type="submit">Add it</button>')
    o.append('<p class="dup" aria-live="polite"></p>')
    o.append('<p class="fine">Submitting opens GitHub. As you type, claims already on the site that say the same thing are shown, '
             'and a duplicate becomes a vote for the one already here.</p></form>')
    return fid, label, ''.join(o)


def forms_fragment():
    """data/forms.html: every form an Add link can open, once, for contribute.js to build a link's form from. Each is
    the form as a page used to carry it, with no page named and the site root as where it stands; a reason has one
    for each side, because its heading and its title differ. It is a piece of markup and not a page: nothing links
    it, and no reader opens it."""
    return ''.join(_form('', s, side)[2] for s in FORMS if s != 'belief' for side in (('agree', 'disagree') if s == 'argument' else ('agree',)))


# the form at the foot of a page that a link on each side is a button of
ADD_FORM = {'agree': 'gh', 'disagree': 'gd'}


def github_forms(page, markup=None):
    """The one or two forms the Add links of a page are buttons of (add_form): a GET to GitHub's new-issue address
    with the page and the side in it, and the button pressed adds the section. With the page's `markup`, only the
    forms a button in it names."""
    return ''.join(f'<form id="{fid}" action="{NEW_ISSUE}" target="_blank" rel="noopener">'
                   + ''.join(f'<input type="hidden" name="{k}" value="{esc(v)}">' for k, v in (('template', 'contribute.yml'), ('page', page), ('side', side)))
                   + '</form>' for side, fid in ADD_FORM.items() if markup is None or f' form="{fid}"' in markup)


def forms_grid(up, page, sections, first=True):
    """Several first-row forms side by side, for the parts of a page nobody has filled in yet."""
    return '<div class="forms">' + ''.join(add_form(up, s, 'agree', page, first=first) for s in sections) + '</div>'


def votes_note(up):
    """What the thumbs on a page measure and what they leave alone, said with the rest of how to take part (the owner,
    December 2026, of the line that stood under every heading: "It is weird to say this, and not have it be near the
    discussion of the vote")."""
    return ('<p class="fine" id="votes-note"><strong>Votes</strong> show what is popular, not what is strong, so they never move a score. '
            f'<a href="{up}{GUIDE.PAGE}#votes">What a vote says</a>.</p>')


def take_part(up, page_kind='page', key=None):
    """The one note on a page about taking part, in its Contribute section at the foot (an explanation goes under what
    it explains, and every table already ends with its own Add link): what a form does and the account it needs, with
    a link to the guide page for what happens after the button and the ways in without a form or an account; then what a
    vote measures; then, for a page with a key, the page as a Reason Outline."""
    return (f'<p class="take" id="take-part"><strong>Add to this {esc(page_kind)}.</strong> Each Add link opens a short form that becomes a GitHub '
            f'issue, which needs a free account (<a href="{SIGNUP}" rel="nofollow">sign up</a>). '
            f'<a href="{up}{GUIDE.PAGE}#take-part">What happens next, and other ways to take part</a>.</p>'
            + votes_note(up) + (outline_link(key, up, page_kind == 'belief') if key else ''))


OUTLINE_LINK = 'This page as a Reason Outline'


def outline_form_url(key=None):
    """The outline form on GitHub, its title naming the page the outline is for."""
    from urllib.parse import urlencode
    return NEW_ISSUE + '?' + urlencode({'template': 'outline.yml', 'labels': 'outline', 'title': 'Reason Outline: ' + (key or '')})


def outline_link(key, up, belief=False):
    """The page printed as a Reason Outline (p/<key>.txt or t/<key>.txt beside it), and how to send it back. A belief's
    names its topic file for Ameliorate too, whose way back is on the same guide page."""
    return (f'<p class="fine outline-link"><a href="{esc(key)}.txt">{OUTLINE_LINK}</a>: copy it, add your own lines and post it back with the '
            f'{github_link([("template", "outline.yml")], "outline form")} (<a href="{up}outline.html">how to write one</a>).'
            + (f' <a href="{up}ameliorate/{esc(key)}.json" download>This belief as a topic file for Ameliorate</a>'
               f' (<a href="{up}outline.html#ameliorate">how to bring one back</a>).' if belief else '') + '</p>')


def contribute_script(up, page=None, parts=()):
    """The script behind a page's forms, thumbs and links to GitHub and, for a page with Add links (`page` its key,
    `parts` its markup so far), the forms those links are buttons of."""
    return (github_forms(page, ''.join(parts)) if page else '') + f'<script src="{up}contribute.js" defer{" data-acct" if SIGNIN.on(ACCT) else ""}></script>'


def read_votes(content, detail=False):
    """content/votes.csv as key -> {'agree': n, 'disagree': n}. One row per (key, on, login), latest wins. The
    table is not in the workbook and the engine never reads it; it is shown beside the score and nowhere else.
    A row with `on` set is a vote on whether the claim bears on that page, not on whether it is true, so it is
    counted apart, in (key, on) -> counts. With `detail`: (truth counts, the latest (date, issue) per key, the
    rows themselves for the exports, relevance counts)."""
    import csv
    fn = os.path.join(content, 'votes.csv')
    if not os.path.exists(fn): return ({}, {}, [], {}) if detail else {}
    latest = {}
    with open(fn, newline='', encoding='utf-8') as fh:
        for i, d in enumerate(csv.DictReader(fh)):
            key, who = (d.get('key') or '').strip(), (d.get('login') or '').strip()
            on = (d.get('on') or '').strip()
            vote = (d.get('vote') or '').strip().lower()
            if key and vote in ('agree', 'disagree'):
                latest[(key, on, who)] = max(latest.get((key, on, who), ('', -1, '', '')), ((d.get('date') or '').strip(), i, vote, (d.get('issue') or '').strip()))
    out, when, rows, rel = {}, {}, [], {}
    for (key, on, who), (date, _, vote, issue) in sorted(latest.items()):
        if on: rel.setdefault((key, on), {'agree': 0, 'disagree': 0})[vote] += 1
        else:
            out.setdefault(key, {'agree': 0, 'disagree': 0})[vote] += 1
            when[key] = max(when.get(key, ('', '')), (date, issue))
        rows.append({'key': key, 'on': on, 'login': who, 'vote': vote, 'issue': issue, 'date': date})
    return (out, when, rows, rel) if detail else out


def recently_voted(c):
    """Every published page anyone has voted on, newest vote first: (page, counts, date, issue). Shown as soon
    as one person has voted, where the gap ranking waits for MIN_VOTERS."""
    out = []
    for key, n in getattr(c, 'votes', {}).items():
        if not is_page_key(c, key): continue
        date, issue = getattr(c, 'vote_latest', {}).get(key, ('', ''))
        out.append((c.tabs[key], n, date, issue))
    return sorted(out, key=lambda r: (r[2], int(r[3]) if str(r[3]).isdigit() else -1, c.standalone(r[0])), reverse=True)


MIN_VOTERS = 3

def vote_count_words(n):
    """The votes on a page in words: the share once MIN_VOTERS people have voted, the plain counts before that,
    because one vote is always 100% or 0% and a share of one says nothing about what people think."""
    total = n['agree'] + n['disagree']
    if total >= MIN_VOTERS: return f'{pct(n["agree"] / total)} feel it is true'
    return f'feels true {n["agree"]}, feels false {n["disagree"]}'

def disagreement(c):
    """Pages with votes from at least MIN_VOTERS people, ranked by how far the share of votes to agree sits from
    the truth score: (page, share, gap, votes). One person's vote is shown on the page but ranks nothing. Empty
    when nobody has voted, and then nothing on the site mentions it."""
    out = []
    for key, n in getattr(c, 'votes', {}).items():
        if not is_page_key(c, key): continue
        pid = c.tabs[key]
        if c.kind(pid) not in ('belief', 'claim'): continue
        total = n['agree'] + n['disagree']
        if total < MIN_VOTERS: continue
        share = n['agree'] / total
        out.append((pid, share, share - c.truth(pid), total))
    return sorted(out, key=lambda r: (-abs(r[2]), -r[3], c.standalone(r[0])))


def claims_index(c, entry):
    """Section A: every claim in the full tables, drafts included, so the duplicate check on the page sees a
    claim that exists but is not published yet. Interests are in it too, with their kind, so a reworded need is
    caught by the interest forms; a form matches only the kinds its section takes. Built from the tables, not
    from the published site."""
    pages, edges = read_source(entry)
    specs, beliefs = tables_to_specs(pages, edges)
    key = {t: k for k, t in entry_keys(pages).items()}
    def kind(pid): return specs[pid].get('kind') or ('belief' if pid in beliefs else 'claim')
    def root(pid):
        seen = set()
        while is_page(pid) and pid in specs and pid not in seen:
            seen.add(pid)
            if kind(pid) == 'belief': return key[pid]
            pid = specs[pid].get('supports')
        return None
    out = []
    for pid in sorted(specs):
        k = kind(pid)
        if k not in ('belief', 'claim', 'interest'): continue
        text = (specs[pid].get('belief') or specs[pid].get('claim') or '').strip()
        if not text: continue
        pk = key[pid]; live = is_page_key(c, pk)
        out.append({'key': pk, 'kind': k, 'text': text, 'page': f'p/{pk}.html' if live else None,
                    'belief': root(pid), 'draft': not live})
    return {'built_from': (getattr(c, 'prov', None) or {}).get('rev'), 'count': len(out), 'claims': out}

def strongest_reason(H, c, pid):
    """The argument beneath a belief with the largest Total score either way (the first listed of equals), and that
    Total score as the belief's Score takes it: below zero when the argument is filed against the belief."""
    sp, st = c.specs[pid], c.stats(pid)
    pairs = [(d, r, sign) for side, sign in (('agree', 1), ('disagree', -1)) for d, r in zip(sp['args'][side], st['rows'][side])]
    if not pairs: return ''
    d, r, sign = max(pairs, key=lambda x: abs(counted_weight(x[1])))
    adds = sign * counted_weight(r)
    return H.rowtext(d, f' <span class="tn" title="{TOTAL}: what this argument adds to the belief&rsquo;s Score, below zero when it is filed against the belief">{sf(adds)}</span>'
                     if MARKET.shown(adds) else '')

def sign_pct(v):
    return '' if v is None else f'{v:+d}%'

STRENGTH_BANDS = [('Modest', 'Hedged: some, tends to, in certain cases'),
                  ('Moderate', 'Definite but bounded: clearly, generally'),
                  ('Strong', 'Near-universal: across the board, fundamentally'),
                  ('Total', 'No exceptions: always, never')]

BAND_COLOURS = {'-100': 'b-n100', '-50': 'b-n50', '0': 'b-0', '+50': 'b-p50', '+100': 'b-p100'}
DIRECTION_BANDS = [('-100', 'Strongly Oppose'), ('-50', 'Skeptical'), ('0', 'Neutral/Nuanced'), ('+50', 'Supportive'), ('+100', 'Strongly Support')]
STRENGTH_ROWS = [('Modest', '20%', 'Hedged', 'Narrow. <em>"Some," "tends to," "in certain cases."</em>'),
                 ('Moderate', '50%', 'Standard', 'Definite but bounded. <em>"Clearly," "generally."</em> Where most serious arguments live.'),
                 ('Strong', '80%', 'Broad', 'Near-universal. <em>"Across the board," "fundamentally."</em>'),
                 ('Total', '100%', 'Maximal', 'Total, zero limits. <em>"Always," "never."</em> One counterexample sinks it.')]
STACK_BANDS = [('oppose', '-100% to -50%', 'Strongly Oppose', 'b-n100', ('worldview', 'political', 'causal', 'specific', 'action'),
                ('1. Worldview', '2. Political/philosophical', '3. Causal claim', '4. Topic-specific', '5. Most specific')),
               ('skeptical', '-50% to -20%', 'Skeptical', 'b-n50', ('worldview', 'political', 'causal', 'specific', 'action'),
                ('1. Worldview', '2. Values', '3. Causal beliefs', '4. Topic-specific', '5. Most specific')),
               ('mixed', '-20% to +20%', 'Nuanced/Mixed', 'b-0', ('worldview', 'political', 'causal', 'specific', 'action'),
                ('1. Acknowledges complexity', '2. Both sides have valid points', '3. Context matters', '4. Implementation determines outcome', '5. Most specific')),
               ('supportive', '+20% to +50%', 'Supportive', 'b-p50', ('worldview', 'political', 'causal', 'specific', 'action'),
                ('1. Worldview', '2. Values', '3. Causal beliefs', '4. Topic-specific', '5. Most specific')),
               ('support', '+50% to +100%', 'Strongly Support', 'b-p100', ('worldview', 'political', 'causal', 'specific', 'action'),
                ('1. Worldview', '2. Political/philosophical', '3. Causal claim', '4. Topic-specific', '5. Most specific'))]
# the extra rungs of the General to Specific tree, between Most General and the subcategories, in order
RUNG_STEPS = [('political', 'Political/Ethical Philosophy', 'what follows from the worldview'), ('topic', 'This Topic', 'the position on this topic itself')]
# the one-line "See:" pointers the template prints under four of its tables; every target is a section of this site
SEE = {'direction': ('Full Positivity Framework', 'grouping.html#direction'), 'rung': ('General to Specific Framework', 'grouping.html#specificity'),
       'evidence': ('Evidence Scoring Methodology', 'method.html#starts'), 'media': ('Media Framework', 'method.html#media')}
ENGAGEMENT = [('1', 'Preference', 'Passive lean', 'e-1'), ('2', 'Active Advocacy', 'Engaged participant', 'e-2'),
              ('3', 'Principled Non-Compliance', 'Conscientious objector', 'e-3'), ('4', 'Civil Disobedience', 'Principled lawbreaking', 'e-4')]
# a cell of a topic table nothing is filed in stays blank: the bands of a continuum are the form every topic shares, and
# what a page says is what is filed in them (the owner, December 2026: "Just hide fields that don't have findings yet.")
EMPTY = ''

def _extra(d):
    from ise_tables import parse_extra
    return parse_extra(d.get('extra')) if d.get('extra') else {}

def filed_line(items):
    """How a page is filed, as one quiet line at the foot of the page, where a book prints its catalog entry."""
    return '<p class="filed" id="filed">' + ' · '.join(items) + '</p>'

def dewey(t):
    """A topic's Dewey class as typed, or '' when the column is empty. A whole number read back from the workbook as a
    float prints without its trailing .0."""
    v = (t or {}).get('dewey')
    if v in (None, ''): return ''
    if isinstance(v, float) and v.is_integer(): v = int(v)
    return str(v).strip()


def topic_filed(t): return filed_line([f'Dewey {esc(dewey(t))}']) if dewey(t) else ''


def topic_importance(c, beliefs):
    """The highest importance among these beliefs, each by the rule views.py uses for a belief (the most valid interest
    it lists), as (value, argued, the belief it comes from), or None when none of them lists an interest. Printed on
    the topic page and read by no other number."""
    got = [(VW.importance(c, b), b) for b in beliefs]
    got = [(im, b) for im, b in got if im]
    if not got: return None
    im, b = max(got, key=lambda x: (x[0]['value'], bool(x[0]['argued']), -x[1]))
    return im['value'], bool(im['argued']), b


def render_topic(c, tkey, title):
    """One page per topic, in the layout of templates/topic-template.html, section for section. A cell is
    filled from the topic's own rows where the author typed one, from the belief pages beneath the topic where
    those can supply it, and left honestly empty otherwise. Scores are read, never typed: a cell that is a
    page carries that page's score, and a cell that is only words carries none."""
    H = Html(c, '../p/', up='../'); t = c.topics[tkey]
    beliefs = c.topic_beliefs(tkey); pages = c.topic_pages(tkey)
    rows = c.topic_rows.get(tkey, [])
    def section_rows(name, category=None, side=None):
        return [r for r in rows if r.get('section') == name
                and (category is None or str(r.get('category') or '') == category)
                and (side is None or (r.get('side') or '') == side)]
    def named_page(pid, score=False):
        """A page named in a cell: linked, marked where it is a draft, and with the Score its own page leads with."""
        return H.a(pid, c.standalone(pid)) + draft_mark(c, pid) + (f' <span class="tn" title="Score">{score_text(c, pid)}</span>' if score else '')
    def by(d): return source_line(d, _extra(d))
    def said(d):
        """A page, linked, or typed words. Its Score is in a column of its own (Direction) or beside it (ranked)."""
        return named_page(c.tabs[d['claim']]) if is_page_key(c, d.get('claim')) else esc(d.get('text') or '')
    def cell(d): return said(d) + by(d)
    belief_cell = named_page
    def ranked(typed, bs=()):
        """What one cell of a scale lists, each once: the pages typed there and the beliefs whose own labels put them
        there, by Score, then words with no page, which have no Score to stand by."""
        typed = list(typed)
        named = {c.tabs[d['claim']]: by(d) for d in typed if is_page_key(c, d.get('claim'))}
        return ([named_page(p, True) + named.get(p, '') for p in by_score(c, dict.fromkeys([*named, *bs]))]
                + [cell(d) for d in typed if not is_page_key(c, d.get('claim')) and d.get('text')])
    parent = c.topics.get(t.get('parent') or '')
    crumbs = [('Home', '../index.html'), ('Topics', '../topics.html')]
    if parent and parent.get('key') in c.topics: crumbs.append((parent['name'], c.topic_href(parent['key'])))
    o = [root_head('Topic: ' + t['name'], crumbs + [(t['name'], '')], up='../', main_class='topic')]
    o.append(f'<h1>Topic: {esc(t["name"])}</h1>')
    facts = [f'<strong>{label}:</strong> {esc(typed)}'
             for label, typed in (('Definition', t.get('definition')), ('Scope', t.get('scope'))) if typed]
    if facts: o.append('<p class="meta">' + '<br>'.join(facts) + '</p>')
    kids = c.topic_children(tkey)
    # A section here is a heading and what follows it, not a <section> element, so blurbs_below cannot move its
    # caption. The caption is held while the section shows its table and goes out when the next section opens.
    # A section nothing is filed in is not shown: empty() marks the open one, and when it closes its heading and
    # caption are dropped and its Add link kept for Add to this page, so anything can still be started.
    held, mark, gone, spare = [], [None], [False], []
    def closes():
        if gone[0] and mark[0] is not None:
            spare.extend(x for x in o[mark[0]:] if x.startswith(('<button class="addlink"', '<button type="button" class="addlink"')))
            del o[mark[0]:]; held.clear()
        o.extend(held); held.clear(); mark[0] = None; gone[0] = False
    def opens(h2): closes(); mark[0] = len(o); o.append(h2)
    def empty(): gone[0] = True
    def on_page(anchor):
        """Whether a part of this page is on it so far; one that closes with nothing filed in it is not."""
        return any(f'id="{anchor}"' in x for x in (o[:mark[0]] if gone[0] and mark[0] is not None else o))
    def add_parts():
        closes()
        if spare: o.append(f'<h2 id="add-parts" class="th">{ADD_PARTS}</h2><div class="forms">' + ''.join(spare) + '</div>'); spare.clear()
    def explains(words): held.append(f'<p class="cap below">{words}</p>')
    def see(what):
        """The longer account of a section, linked after its caption at the section's foot."""
        label, target = SEE[what]
        held.append(f'<p class="see">See: <a href="{H.up}{target}">{label}</a></p>')
    # the Sub-topics table is a directory page's; an axis page lists its children in Related Topics at the foot
    if kids and not (c.topic_has_content(tkey) and c.topic_has_sides(tkey)):
        opens('<h2 id="subtopics" class="th">Sub-topics</h2>')
        o.append('<table class="tpl"><thead><tr><th style="width:40%">Topic</th><th style="width:15%">Beliefs beneath</th><th style="width:45%">What it covers</th></tr></thead><tbody>')
        for k in kids:
            n = len(c.topic_beliefs_deep(k))
            o.append(f'<tr><td><a href="{c.topic_href(k)}">{esc(c.topics[k]["name"])}</a></td><td class="num">{n if n else ""}</td><td class="u">{esc(c.topics[k].get("definition") or "")}</td></tr>')
        o.append('</tbody></table>')
    def media_section(bs, if_any=False):
        works = {}
        for b in bs:
            for side, key in (('supports', 'media_for'), ('weakens', 'media_against')):
                for d in c.specs[b].get(key, []):
                    if is_page(d.get('id')) and c.kind(d['id']) == 'media': works.setdefault(d['id'], {'sides': [], 'typed': {}})['sides'].append((b, side))
        for d in section_rows('topic_media'):
            if is_page_key(c, d.get('claim')): works.setdefault(c.tabs[d['claim']], {'sides': [], 'typed': {}}).update(typed=_extra(d), by=by(d))
        if if_any and not works: return works
        opens('<h2 class="th">Best Media and Resources</h2>')
        explains('Every work cited on a belief page in this topic, ranked by its influence, then by its quality; both are argued on the work\'s own page.')
        if works:
            o.append('<table class="tpl ranked"><thead><tr><th style="width:28%">Title</th><th style="width:12%">Medium</th><th style="width:12%">Bias/Tone</th><th style="width:10%">Positivity</th><th style="width:10%">Claim Strength</th><th style="width:10%">Quality</th><th style="width:18%">Key Insight</th></tr></thead><tbody>')
            for mp in sorted(works, key=lambda m: (-round(c.stats(m).get('impact') or 0, 2), -round(c.truth(m), 2))):
                x = works[mp]['typed']; sp = c.specs[mp]
                insight = esc(x.get('insight') or sp.get('bridge') or '')
                o.append(f'<tr><td>{H.a(mp)}{works[mp].get("by", "")}</td><td>{esc(x.get("medium") or sp.get("typ") or "")}</td><td>{esc(x.get("tone", ""))}</td>'
                         f'<td class="num">{esc(x.get("positivity", ""))}</td><td class="num">{esc(x.get("strength", ""))}</td><td class="num">{f2(c.truth(mp))}</td><td class="u">{insight}</td></tr>')
            o.append('</tbody></table>')
        else: empty()
        see('media')
        return works

    def related_section(sides):
        opens('<h2 id="related" class="th">Related Topics</h2>')
        # A related topic with a page is linked; one named in a row but without a page yet is plain text, which is
        # Rule 5: no link to a page that does not exist.
        sibs = [k for k, x in c.topics.items() if k != tkey and (x.get('parent') or '') == (t.get('parent') or '') and (t.get('parent') or '')]
        tl = lambda k: f'<a href="{c.topic_href(k)}">{esc(c.topics[k]["name"])}</a>'
        def named(cat, have, first=None):
            out = dict.fromkeys(([first] if first else []) + [tl(k) for k in have], '')
            for d in section_rows('related', cat):
                at = next((d[k] for k in ('text', 'claim') if d.get(k) in c.topics), None)
                shown = tl(at) if at else said(d)
                out[shown] = out.get(shown) or by(d)
            return stacked(shown + who for shown, who in out.items()) or EMPTY
        # a directory page lists its sub-topics in their own table above, so this cell points there rather than naming them again
        children = named('child', kids) if sides or not kids else named('child', [], '<a href="#subtopics">Sub-topics</a>')
        if sides and children:
            explains(f'The <strong>Children</strong> column is where a full subcategory{" from Continuum 3" if on_page("specificity") else ""} goes once it outgrows a single line and earns its own page.')
        cells = [named('parent', [parent['key']] if parent else []), children, named('sibling', sibs), named('opposing', [])]
        if any(cells):
            o.append('<table class="tpl"><thead><tr><th style="width:25%">Broader (Parents)</th><th style="width:25%">Sub-Issues (Children)</th><th style="width:25%">Related (Siblings)</th><th style="width:25%">Opposing / Critical Views</th></tr></thead><tbody><tr class="u">'
                     + ''.join(f'<td>{x}</td>' for x in cells) + '</tr></tbody></table>')
        else: empty()
        o.append(add_form(H.up, 'related', 'agree', tkey))

    has_content = c.topic_has_content(tkey)
    if not has_content or not c.topic_has_sides(tkey):
        # A directory page. A topic with nothing filed would print twelve empty tables, and a subject nobody is for
        # or against (History, Music) has no Oppose-to-Support scale to place beliefs on. Either way what a reader
        # needs is where the beliefs are, and how to file one; the beliefs and sub-topics take the sides.
        deep = c.topic_beliefs_deep(tkey)
        if deep:
            opens('<h2 class="th">Beliefs filed beneath this topic</h2>')
            under = any(c.topic_of(b) != tkey for b in deep)
            o.append('<table class="tpl ranked"><thead><tr>' + ('<th style="width:12%">Under</th>' if under else '')
                     + f'<th style="width:{70 if under else 82}%">Belief</th><th style="width:9%">Truth</th><th style="width:9%">Score</th></tr></thead><tbody>')
            for b in by_score(c, deep):
                tk = c.topic_of(b)
                o.append('<tr>' + (f'<td class="u"><a href="{c.topic_href(tk)}">{esc(c.topics[tk]["name"])}</a></td>' if under else '')
                         + f'<td>{H.a(b, c.standalone(b))}{draft_mark(c, b)}</td><td class="num">{f2(c.truth(b))}</td><td class="num">{score_text(c, b)}</td></tr>')
            o.append('</tbody></table>')
        else:
            o.append('<p class="cap">No belief is filed here yet' + (', or under anything beneath it' if kids else '') + '.</p>')
        if has_content:
            media_section(deep, if_any=True)
            # why the page has no scale, after what it lists, where the full layout says what the page does
            closes()
            o.append(f'<p class="cap below">{esc(t["name"])} is a subject, not a position: nobody is simply for or against it, so this page '
                     'lists what is filed here rather than placing it on a scale from oppose to support. Each belief listed here takes '
                     'its own side, and so does any sub-topic that has two.</p>')
        related_section(False)
        add_parts()
        opens('<h2 class="th">Contribute</h2>')
        o.append(outline_link(tkey, H.up))
        o.append(add_form(H.up, 'belief', topic=tkey))
        o.append(f'<p class="cap">{GIT_NOTE}: a belief is a line in the pages table with the topic <code>{esc(tkey)}</code>.</p>')
        o.append(topic_filed(t) + stamp(c, H.up)); o.append(contribute_script(H.up, tkey, o)); o.append(FOOT)
        return ''.join(o)
    # ---- topic metrics: the ones that can be computed, each counted from the same rows the tables below show.
    ef, ea = [], []
    for b in beliefs:
        sp_, st_ = c.specs[b], c.stats(b)
        ef += list(zip(sp_['evid']['for'], st_['rows']['for'])); ea += list(zip(sp_['evid']['against'], st_['rows']['against']))
    listed = ef + ea
    typed_src = sum(1 for d, _ in listed if EV.prior(c.specs.get(d.get('id')) or {})['grounded'])
    weighed = [b for b in beliefs if min(c.stats(b)['pos'], c.stats(b)['neg']) > 1e-9]
    both = [b for b in beliefs if c.specs[b]['args']['agree'] and c.specs[b]['args']['disagree']]
    ti = topic_importance(c, beliefs)
    figures = []
    if listed:
        figures.append(f'<a href="../lists.html#topics">Evidence Depth</a>: <strong>{len(listed)} finding{"" if len(listed) == 1 else "s"} listed</strong>'
                       + (f', {typed_src} with a source type named' if typed_src else ''))
    if beliefs:
        figures.append(f'<a href="../lists.html#topics">Controversy</a>: <strong>{round(100 * len(weighed) / len(beliefs))}%</strong> of beliefs with scored '
                       f'weight on both sides ({len(both)} of {len(beliefs)} have reasons listed on both sides)')
    if ti: figures.append(f'<a href="../method.html#importance">Importance</a>: <strong>{grey(ti[0], ti[1])}</strong>, from {H.a(ti[2], c.brief(ti[2])[0])}')
    jump = '<a href="#about">About this page &darr;</a></p>'
    o.append(f'<div class="metrics"><p><strong>Topic Metrics</strong><br>{" | ".join(figures)}</p>'
             f'<p class="fine">{len(beliefs):,} belief{"" if len(beliefs) == 1 else "s"} and {len(pages) - len(beliefs):,} pages beneath '
             f'{"it" if len(beliefs) == 1 else "them"}. {jump}</div>' if beliefs else f'<p class="fine">{jump}')

    # ---- continuum 1: direction
    opens('<h2 id="direction" class="th">Continuum 1: Direction (Oppose &harr; Support)</h2>')
    axis = f'<p class="cap"><strong>Positive means:</strong> {esc(t["axis"].strip())}</p>' if (t.get('axis') or '').strip() else ''
    def top_media(pid):
        """The work cited for or against a page that moved it most, linked; nothing when none is cited."""
        works = [d['id'] for key in ('media_for', 'media_against') for d in c.specs[pid].get(key, [])
                 if is_page(d.get('id')) and c.kind(d['id']) == 'media']
        if not works: return ''
        best = max(works, key=lambda m: abs(c.stats(m).get('impact') or 0))
        return H.a(best)
    def band_of(pos):
        return '+100' if pos >= 75 else '+50' if pos >= 25 else '0' if pos > -25 else '-50' if pos > -75 else '-100'
    # a belief stands at the position typed on its own page, or at the one an entry here gives it
    placed_at = {}
    for d in section_rows('direction'):
        if is_page_key(c, d.get('claim')) and d.get('category') in dict(DIRECTION_BANDS): placed_at.setdefault(c.tabs[d['claim']], int(d['category']))
    def position_of(b):
        p = c.specs[b].get('positivity')
        return placed_at.get(b) if p is None else p
    unlabelled = [b for b in beliefs if position_of(b) is None]
    def leans(b):
        p = position_of(b)
        return None if p is None else ('pro' if p >= 0 else 'anti')
    # One line of the table for each belief, with its own argument, work and Score beside it. A position's beliefs once
    # shared one cell, their arguments another and their Scores a third, so the first claim to wrap onto a second line
    # moved every Score under it beside the wrong belief.
    def placed(position, pid, claim, argument=''):
        return (f'<tr>{position}<td>{claim}</td><td class="u">{(strongest_reason(H, c, pid) if pid else "") or argument}</td>'
                f'<td class="u">{top_media(pid) if pid else ""}</td><td class="num">{score_text(c, pid) if pid else ""}</td></tr>')
    # a position nothing is filed at is left out, as a rung of Continuum 3 is
    lines, scored = [], bool(beliefs)
    for band, label in DIRECTION_BANDS:
        position = f'<td class="band {BAND_COLOURS[band]}"><strong>{band}%</strong><br>({label})</td>'
        paged, words_only = {}, []
        for d in section_rows('direction', band):
            typed = esc(_extra(d).get('argument', ''))
            if is_page_key(c, d.get('claim')): paged.setdefault(c.tabs[d['claim']], (cell(d), typed)); scored = True
            else: words_only.append(placed(position, None, cell(d), typed))
        for b in beliefs:
            if c.specs[b].get('positivity') is not None and band_of(c.specs[b]['positivity']) == band: paged.setdefault(b, (belief_cell(b), ''))
        # words with no page have no Score to rank by, so they come after the beliefs that do
        lines += [placed(position, b, *paged[b]) for b in by_score(c, paged)] + words_only
    # A belief nobody has placed on the axis is not neutral; it is unplaced, and it says so rather than
    # borrowing the 0% row.
    lines += [placed('<td class="band"><strong>Not labelled yet</strong><br>(no position typed)</td>', b, belief_cell(b)) for b in by_score(c, unlabelled)]
    if lines:
        o.append(axis + '<table class="tpl"><thead><tr><th style="width:12%">Position</th><th style="width:45%">Core Belief / Claim</th><th style="width:23%">Top Underlying Argument</th><th style="width:12%">Media</th><th style="width:8%">Score</th></tr></thead><tbody>'
                 + ''.join(lines) + '</tbody></table>')
        explains('Which way the belief runs, from total opposition (-100%) to total support (+100%).'
                 + (' The <strong>Score</strong> column is a separate thing: everything filed for the belief less everything filed against it, not '
                    'which way it points. A claim can sit at +100% and still score badly.' if scored else ''))
    else: empty()
    o.append(add_form(H.up, 'direction', 'agree', tkey)); see('direction')
    # it says which side the Pro column of every scale below is, so it stays on a page with nothing at Direction
    if axis and not lines: closes(); o.append(axis)

    # ---- continuum 2: claim strength
    opens('<h2 id="claim-strength" class="th">Continuum 2: Claim Strength, How Absolute the Claim Is (Modest &harr; Total)</h2>')
    explains('How absolute the claim is, from a hedged "sometimes" to a flat "always," independent of which way it runs and of '
             'whether it is true. Two beliefs match on this axis when they are equally bold.')
    # each band's row holds the words that give it away, so all four are shown as soon as one has something at it
    strengths = [(band, pc, sub, words, [ranked(section_rows('strength', band, side), [b for b in beliefs if (c.specs[b].get('strength') or '') == band and leans(b) == way])
                                         for side, way in (('agree', 'pro'), ('disagree', 'anti'))]) for band, pc, sub, words in STRENGTH_ROWS]
    if any(pro or con for *_, (pro, con) in strengths):
        o.append('<table class="tpl"><thead><tr><th style="width:16%">Claim Strength</th><th style="width:32%">Pro Belief at This Strength</th><th style="width:32%">Anti Belief at This Strength</th><th style="width:20%">Scope &amp; Telltale Words</th></tr></thead><tbody>')
        for band, pc, sub, words, (pro, con) in strengths:
            o.append(f'<tr><td class="band"><strong>{band} ({pc})</strong><br>{sub}</td><td>{stacked(pro)}</td><td>{stacked(con)}</td><td class="u">{words}</td></tr>')
        o.append('</tbody></table>')
        listed_here = {c.tabs[d['claim']] for d in section_rows('strength') if is_page_key(c, d.get('claim'))}
        neither = [b for b in by_score(c, unlabelled) if b not in listed_here]
        if neither:
            o.append('<p class="tot">No position typed yet, so in neither column: '
                     + '; '.join(belief_cell(b) + (f' ({esc(c.specs[b]["strength"])})' if c.specs[b].get('strength') else '') for b in neither) + '.</p>')
    else: empty()
    o.append(add_form(H.up, 'strength', 'agree', tkey))

    # ---- continuum 3: general to specific
    opens('<h2 id="specificity" class="th">Continuum 3: General to Specific, with Branching Subcategories (General &harr; Specific)</h2>')
    explains('The same topic holds claims at every altitude, from a sweeping worldview down to one line-item policy. A general belief '
             '<strong>branches</strong> into subcategories, and each subcategory holds the specific beliefs beneath it. A worldview and the '
             'policy it implies sit on different rungs, so a reader can see which is which; nothing here merges them.')
    rung_rows, tree = section_rows('rung'), []
    def two(lst):
        """The two cells of one rung or branch: the entries typed on it for the topic, and against."""
        return ''.join(f'<td>{stacked(ranked(d for d in lst if d.get("side") == side)) or EMPTY}</td>' for side in ('agree', 'disagree'))
    if rung_rows:
        rungs = (('general', 'Most General', 'Worldview'), *RUNG_STEPS)
        steps = {k: [r for r in rung_rows if str(r.get('category')) == k] for k, _, _ in rungs}
        # a rung nobody has filled is left out rather than drawn empty; the arrow row marks each step down
        above = [f'<tr><td class="band b-gen"><strong>{name}</strong><br>({sub})</td>{two(steps[k])}</tr>' for k, name, sub in rungs if steps[k]]
        tree.append('<tr><td colspan="3" class="branch">&darr;</td></tr>'.join(above))
        branches = sorted({str(r.get('category')).split('.')[0] for r in rung_rows if str(r.get('category')) not in steps})
        if above and branches: tree.append('<tr><td colspan="3" class="branch">branches into subcategories &darr;</td></tr>')
        for br in branches:
            head = [r for r in rung_rows if str(r.get('category')) == br]
            name = next((_extra(r).get('branch') for r in head + [r for r in rung_rows if str(r.get('category')).startswith(br + '.')] if _extra(r).get('branch')), '')
            label, entries = f'<strong>&#9500;&#9472; Subcategory {esc(br)}</strong>' + (f'<br>{esc(name)}' if name else ''), two(head)
            # a branch nothing is filed at is a heading over the beliefs filed beneath it, so it runs across the columns
            tree.append(f'<tr><td class="band b-sub">{label}</td>{entries}</tr>' if re.sub(r'<[^>]+>', '', entries) else f'<tr><td colspan="3" class="band b-sub">{label}</td></tr>')
            leaves = sorted({str(r.get('category')) for r in rung_rows if str(r.get('category')).startswith(br + '.')})
            told = {(r.get('side'), r['claim']) for r in head if r.get('claim')}
            for lf in leaves:
                # a claim filed at two places of one branch is listed at the first
                lr = [r for r in rung_rows if str(r.get('category')) == lf and (r.get('side'), r.get('claim')) not in told]
                told |= {(r.get('side'), r['claim']) for r in lr if r.get('claim')}
                if lr: tree.append(f'<tr><td>&nbsp;&nbsp;&nbsp;&#9492;&#9472; <em>Specific</em></td>{two(lr)}</tr>')
    else:
        bparent = {b: c.specs[b].get('supports') for b in beliefs}
        roots = [b for b in beliefs if bparent[b] not in beliefs]
        # a belief with no position typed is in neither column, so it has no line here (Direction lists it)
        sides = lambda lst: ''.join(f'<td>{stacked(ranked((), [b for b in lst if leans(b) == way]))}</td>' for way in ('pro', 'anti'))
        def below(b):
            for k in by_score(c, [x for x in beliefs if bparent[x] == b]):
                yield k
                yield from below(k)
        under = [k for r in by_score(c, roots) for k in below(r) if leans(k)]
        roots = [b for b in roots if leans(b)]
        if roots: tree.append(f'<tr><td class="band b-gen"><strong>Most General</strong><br>(Worldview)</td>{sides(roots)}</tr>')
        if roots and under: tree.append('<tr><td colspan="3" class="branch">branches into the specific beliefs beneath &darr;</td></tr>')
        tree += [f'<tr><td>&nbsp;&nbsp;&nbsp;&#9492;&#9472; <em>Specific</em></td>{sides([k])}</tr>' for k in under]
    if tree:
        o.append('<table class="tpl"><thead><tr><th style="width:24%">Rung / Branch</th><th style="width:38%">Pro-Topic Belief</th><th style="width:38%">Anti-Topic Belief</th></tr></thead><tbody>'
                 + ''.join(tree) + '</tbody></table>')
    else: empty()
    o.append(add_form(H.up, 'rung', 'agree', tkey)); see('rung')

    # ---- assumption stack
    opens('<h2 class="th">Assumption Stack Behind Each Position</h2>')
    splits = [d for d in section_rows('stack', 'split') if d.get('text')]
    split = '; '.join(esc(d['text']) for d in splits)
    if split: o.append(f'<div class="cap"><strong>Core split:</strong> {split}{"".join(map(by, splits))}</div>')
    lb = [(b, d) for b in beliefs for d in c.specs[b].get('components', []) if str(d.get('lb', '')).upper() == 'Y']
    # each with its truth beside it; its source and who added it are on the belief's own page
    parts_of = lambda ds: '; '.join((H.a(d['id']) + f' <span class="tn" title="Truth score">{f2(c.truth(d["id"]))}</span>') if is_page(d.get('id')) else
                                    f'<span class="typed">{esc(d.get("text"))}</span>' for d in truth_order(c, ds, blank=True))
    stack_rows = []
    for key, rng, label, colour, fields, labels in STACK_BANDS:
        typed = section_rows('stack', key)
        parts = []
        for d in typed:
            x = _extra(d)
            typed_ = [f'<strong>{lab}:</strong> {esc(x[f])}' for f, lab in zip(fields, labels) if x.get(f)] + ([esc(d['text'])] if d.get('text') else [])
            if typed_: parts += typed_[:-1] + [typed_[-1] + by(d)]
        mine = [d for b, d in lb if {'pro': 'support', 'anti': 'oppose'}.get(leans(b)) == key]
        if mine:
            parts.append('<strong>Load-bearing parts of the beliefs here, each with its own page:</strong> ' + parts_of(mine))
        if parts: stack_rows.append(f'<tr><td class="band {colour}"><strong>{rng}</strong><br>({label})</td><td class="u">{stacked(parts)}</td></tr>')
    loose = [d for b, d in lb if leans(b) is None]
    if loose:
        parts = ['<strong>Load-bearing parts of beliefs with no position typed yet:</strong> ' + parts_of(loose)]
        stack_rows.append(f'<tr><td class="band"><strong>Position not labelled yet</strong></td><td class="u">{stacked(parts)}</td></tr>')
    if stack_rows:
        o.append('<table class="tpl"><thead><tr><th style="width:15%">To Hold Position</th><th style="width:85%">You Must Accept These Assumptions (General to Specific)</th></tr></thead><tbody>'
                 + ''.join(stack_rows) + '</tbody></table>')
        explains(('Not a fourth axis. Continuum 3 sorts beliefs by altitude; this takes' if on_page('specificity') else 'This takes')
                 + ' each stance and lists the assumptions a person must '
                 'accept to hold it, which is how a fight at the bottom gets traced to its real root higher up.')
    elif not split: empty()
    o.append(add_form(H.up, 'stack', 'agree', tkey))

    # ---- core values conflict
    opens('<h2 class="th">Core Values Conflict</h2>')
    vcells, claimed, attributed = [], False, False
    for side in ('agree', 'disagree'):
        typed = section_rows('topic_values', side=side)
        adv = [v.strip() for d in typed for v in (_extra(d).get('advertised') or '').split(';') if v.strip()]
        crit = [v.strip() for d in typed for v in (_extra(d).get('critics') or '').split(';') if v.strip()]
        if not adv:
            rk = 'srank' if side == 'agree' else 'orank'
            adv = [v['value'] for b in beliefs for v in sorted(c.specs[b].get('values', []), key=lambda v: v.get(rk) or 99) if v.get(rk) == 1 and v.get('value')]
            adv = list(dict.fromkeys(adv))
        claimed, attributed = claimed or bool(adv), attributed or bool(crit)
        vcells.append((adv or crit, '<td class="u">' + (('<strong>Advertised:</strong><br>' + '<br>'.join(f'{i}. {esc(v)}' for i, v in enumerate(adv, 1))) if adv else EMPTY)
                       + (('<br><br><strong>Critics say the actual motivation is:</strong><br>' + '<br>'.join(f'{i}. {esc(v)}' for i, v in enumerate(crit, 1))) if crit else '') + ''.join(map(by, typed)) + '</td>'))
    if any(f_ for f_, _ in vcells):
        o.append('<table class="tpl"><thead><tr><th style="width:50%">Values Supporting This Topic</th><th style="width:50%">Values Opposing This Topic</th></tr></thead><tbody><tr>'
                 + ''.join(x_ for _, x_ in vcells) + '</tr></tbody></table>')
        explains({(True, True): 'Advertised values each side claims, and the motivation critics attribute.', (True, False): 'Advertised values each side claims.',
                  (False, True): 'The motivation critics attribute to each side.'}[claimed, attributed])
    else: empty()
    o.append(add_form(H.up, 'topic_values', 'agree', tkey))

    # ---- engagement landscape
    opens('<h2 id="engagement" class="th">The Engagement Landscape (Passive &harr; Active)</h2>')
    placed_above = any(map(on_page, ('direction', 'claim-strength', 'specificity')))
    explains(f'<strong>A map of who will act{", not a matching axis" if placed_above else ""}.</strong> It measures how far a person will go to act on a belief, which is '
             f'a fact about the person, not the belief{", so it never feeds the three-part address above" if placed_above else ""}. A casual supporter and someone willing to go '
             'to prison hold the same belief.')
    engaged = bool(section_rows('engagement'))
    if engaged: o.append('<table class="tpl"><thead><tr><th style="width:18%">Engagement Level</th><th style="width:27%">Pro-Topic: What It Looks Like</th><th style="width:27%">Anti-Topic: What It Looks Like</th><th style="width:14%">Pro Example</th><th style="width:14%">Anti Example</th></tr></thead><tbody>')
    else: empty()
    for lvl, name, sub, colour in (ENGAGEMENT if engaged else ()):
        pro = section_rows('engagement', lvl, 'agree'); con = section_rows('engagement', lvl, 'disagree')
        if not pro and not con: continue
        f = lambda lst: stacked(cell(d) for d in lst) or EMPTY
        g = lambda lst: '<br>'.join(esc(_extra(d).get('example', '')) for d in lst if _extra(d).get('example')) or ''
        o.append(f'<tr><td class="band {colour}"><strong>{lvl}. {name}</strong><br>{sub}</td><td>{f(pro)}</td><td>{f(con)}</td><td class="u">{g(pro)}</td><td class="u">{g(con)}</td></tr>')
    o.append(('</tbody></table>' if engaged else '') + add_form(H.up, 'engagement', 'agree', tkey))

    # ---- common ground and compromise
    opens('<h2 class="th">Common Ground and Compromise</h2>')
    shared = [cell(d) for d in section_rows('common', 'shared')] + [H.rowtext(d) for b in beliefs for d in c.specs[b].get('shared', [])]
    # a belief's own entry says what the two sides weigh differently; its kind, Values, says only that they do
    conflict = [cell(d) for d in section_rows('common', 'conflict')] + [esc(x['what']) for b in beliefs for x in c.specs[b].get('disputes', []) if (x.get('kind') or '').lower() == 'values' and x.get('what')]
    comp = [cell(d) for d in section_rows('common', 'compromise')] + [H.rowtext(d) for b in beliefs for d in c.specs[b].get('compromise', [])]
    if shared or conflict or comp:
        o.append('<table class="tpl"><thead><tr><th style="width:33%">Shared Interests<br><span class="sub">Impacts both sides want</span></th>'
                 '<th style="width:33%">Real Value Conflicts<br><span class="sub">Trade-offs no evidence settles</span></th>'
                 '<th style="width:34%">Proposed Compromises<br><span class="sub">Deals someone has put forward</span></th></tr></thead><tbody><tr>')
        for lst in (shared, conflict, comp):
            seen = list(dict.fromkeys(lst))
            o.append('<td class="u">' + (stacked(f'{i}. {v}' for i, v in enumerate(seen, 1)) or EMPTY) + '</td>')
        o.append('</tr></tbody></table>')
        holds = and_([w for w, there in (('what both sides want', shared), ('where the two sides differ on values that no evidence settles', conflict),
                                         ('the compromises people have proposed', comp)) if there], last=', and ')
        explains(holds[0].upper() + holds[1:] + '.' + (' A compromise here is typed by its author; nothing on this site yet tests which disagreements a '
                                                       'small change in likelihood would flip.' if comp else ''))
    else: empty()
    o.append(add_form(H.up, 'common', 'agree', tkey))

    # ---- the evidence ledger, across the topic
    opens('<h2 class="th">The Evidence Ledger</h2>')
    explains('A highlight reel of the highest-impact evidence appearing anywhere under this topic, each side sorted by Total score '
             '(what the finding adds to its belief\'s Score), highest first. Evidence formally attaches to specific beliefs and is '
             'scored on its own page; this is the cross-topic view.')
    for side in (ef, ea): side.sort(key=lambda x: -counted_weight(x[1]))
    def ev_cell(pair):
        if not pair: return '<td></td><td></td>'
        d, r = pair; sp = c.specs.get(d.get('id')) or {}
        kind = f'({esc(EV.label(sp).split(":")[0].split(",")[0])})<br>' if EV.prior(sp)['grounded'] else ''
        return f'<td>{H.rowtext(d)}</td><td class="num"><strong>{f2(r["truth"])}</strong><br><span class="sub">{kind}{TOTAL} {f2(counted_weight(r))}</span></td>'
    if ef or ea:
        o.append('<table class="tpl ranked"><thead><tr><th style="width:40%">Supporting Evidence (Pro)</th><th style="width:10%">Truth</th><th style="width:40%">Weakening Evidence (Con)</th><th style="width:10%">Truth</th></tr></thead><tbody>')
        for i in range(max(len(ef), len(ea))):
            o.append('<tr>' + ev_cell(ef[i] if i < len(ef) else None) + ev_cell(ea[i] if i < len(ea) else None) + '</tr>')
        o.append('</tbody></table>')
    else: empty()
    see('evidence')

    # ---- objective criteria
    opens('<h2 class="th">Best Objective Criteria for This Topic</h2>')
    crit = section_rows('criteria')
    labelled = [said for k, said in (('validity', '<strong>Validity</strong> (does it capture what we claim?)'),
                                     ('reliability', '<strong>Reliability</strong> (do different observers get the same reading?)'),
                                     ('linkage', '<strong>Linkage</strong> (how directly it connects to the claim)'), ('importance', '<strong>Importance</strong>'))
                if any(str(_extra(d).get(k, '')).strip() for d in crit)]
    explains('Agree on the yardstick before measuring. A proposed criterion is a belief'
             + (', and one with its own page shows that page\'s truth as its Criteria Score' if any(is_page_key(c, d.get('claim')) for d in crit) else '') + '.'
             + (f' Its author also labels it by {and_(labelled, last=", and ")}: typed, not scored, and nothing reads them.' if labelled else ''))
    crit.sort(key=lambda d: -(c.truth(c.tabs[d['claim']]) if is_page_key(c, d.get('claim')) else -1))
    if crit: o.append('<table class="tpl ranked"><thead><tr><th style="width:28%">Proposed Criterion</th><th style="width:12%">Criteria Score</th><th style="width:15%">Validity</th><th style="width:15%">Reliability</th><th style="width:15%">Linkage</th><th style="width:15%">Importance</th></tr></thead><tbody>')
    for d in crit:
        x = _extra(d)
        score = f'<strong>{f2(c.truth(c.tabs[d["claim"]]))}</strong>' if is_page_key(c, d.get('claim')) else ''
        o.append(f'<tr><td>{said(d)}' + (f'<br><span class="sub">{linked(x["reading"])}</span>' if x.get('reading') else '') + f'{by(d)}</td><td class="num">{score}</td>'
                 + ''.join(f'<td class="num">{esc(x.get(k, ""))}</td>' for k in ('validity', 'reliability', 'linkage', 'importance')) + '</tr>')
    if crit:
        o.append('</tbody></table><p class="fine">Missing a criterion? Propose one below, with its latest reading if there is one.</p>')
    else: empty()
    o.append(add_form(H.up, 'criteria', 'agree', tkey))

    # ---- best media and resources
    cited = media_section(beliefs)

    # ---- what this page does: after the analysis, as Rule 1 puts any "what this is" text
    closes()
    # the word for a table with nothing on it, which is left off the page, opens the account of that scale
    def scale(anchor, name, account):
        return f'<a href="{"#" + anchor if on_page(anchor) else H.up + "grouping.html#" + account}">{name}</a>'
    o.append('<div class="callout" id="about"><strong>What this page does.</strong> It gives every belief about this topic one fixed address, '
             'so the thousand ways of saying the same thing collapse into a single entry. Then the real reasons to agree or disagree '
             'can be counted and weighed by evidence instead of by how often they get repeated. The address has three parts: '
             f'{scale("direction", "Direction", "direction")} (which way it runs), {scale("claim-strength", "Claim Strength", "strength")} '
             f'(how absolute), and {scale("specificity", "Specificity", "specificity")} (where it sits on the general-to-specific tree). The address '
             'places a claim; it merges nothing by itself. Two claims worded alike are flagged as a <a href="../grouping.html">possible '
             'duplicate</a> for someone to argue. Reasons on one side of a page whose wording is nearly identical share the worth of one in '
             'its Score from the start; a truth score counts each in full until a uniqueness page is argued.</div>')
    # Direction lists a belief nobody has placed too, so it is named here only where somebody has typed a position
    scales = [(name, does) for name, does, typed in (
        ('Direction', 'which way it points', section_rows('direction') or len(unlabelled) < len(beliefs)),
        ('Claim Strength', 'how strongly it is worded', on_page('claim-strength'))) if typed]
    typed_here = ([f'where a belief sits under {and_(n for n, _ in scales)} ({and_(d for _, d in scales)}, not how well it holds up)'] if scales else []) + (
        ['the labels on each criterion'] if labelled else [])
    o.append(notes([
        ('Where the scores come from', 'Every score on this page is read from a belief filed under this topic, or from a page beneath one.'),
        *([('Importance', 'The highest importance among the beliefs here, each the validity of the most valid interest it lists. It is grey while '
                          'nothing behind it is argued. <a href="../method.html#importance">How it is worked out</a>.')] if ti else []),
        *([('What an author typed', 'It is labelled where it appears: ' + and_(typed_here, last=', and ') + '.')] if typed_here else [])]))

    # ---- related topics
    related_section(True)
    add_parts()

    # ---- contribute
    opens('<h2 class="th">Contribute</h2>')
    read_off = [(part, one) for part, one, there in (('the Evidence Ledger', 'a finding', ef or ea), ('Best Media', 'a work', cited)) if there]
    o.append(f'<p class="cap">Every table above that takes entries has an Add link under it that opens a form and adds yours to that table'
             + (f'; {and_(p_ for p_, _ in read_off)} {"are" if len(read_off) > 1 else "is"} read from the belief pages beneath this topic, so {" or ".join(x_ for _, x_ in read_off)} is added on the belief page it bears on' if read_off else '')
             + f'. Submitting opens a prefilled GitHub issue; you need a free account (<a href="{SIGNUP}" rel="nofollow">sign up</a>). {NEXT_NOTE}</p>')
    o.append(outline_link(tkey, H.up))
    o.append(add_form(H.up, 'belief', topic=tkey))
    o.append(f'<p class="cap">{GIT_NOTE}. A belief is a line in the pages table with the topic <code>{esc(tkey)}</code>. A cell on this page is a line in the edges table with page <code>{esc(tkey)}</code> and one of the topic sections.</p>')
    o.append(topic_filed(t) + stamp(c, H.up))
    o.append(contribute_script(H.up, tkey, o))
    o.append(FOOT)
    return ''.join(o)

def is_page_key(c, key):
    return bool(key) and key in c.tabs and c.tabs[key] in c.specs

def render_topics_index(c, title):
    """The list of topics, one card each."""
    o = [root_head('Topics', [('Home', 'index.html'), ('Topics', '')])]
    o.append('<p class="kind">Idea Stock Exchange</p><h1>Topics</h1>')
    o.append(deck('Beliefs filed by subject, like a library shelf.'))
    o.append(directory(c))
    o.append(add_form('', 'belief'))
    o.append(about_list('topics', [
        ('How beliefs are filed', 'Every belief is filed under one topic, and every topic sits in one of these categories.'),
        ('A topic with beliefs', 'Its page shows where each belief sits, what it assumes, what its two sides value, and the evidence beneath all of it.'),
        ('A topic with no belief', 'It is listed so a reader can see where a belief would go.')]))
    o.append(stamp(c) + contribute_script('') + FOOT)
    return ''.join(o)

def directory(c, prefix='t/'):
    """Top-level categories, each with its sub-topics on one line and a count of the beliefs beneath it.
    A category with nothing filed yet is still listed, so a reader can see where a belief would go."""
    tops = sorted((k for k, t in c.topics.items() if not (t.get('parent') or '')), key=lambda k: c.topics[k]['name'])
    out = ['<div class="dir">']
    for k in tops:
        n = len(c.topic_beliefs_deep(k))
        kids = c.topic_children(k)
        line = ', '.join(f'<a href="{prefix}{c.topic_href(x)}">{esc(c.topics[x]["name"])}</a>'
                         + (f' <span class="dn">({len(c.topic_beliefs_deep(x))})</span>' if c.topic_beliefs_deep(x) else '') for x in kids)
        filed_kids = [x for x in kids if c.topic_beliefs_deep(x)]
        same = len(filed_kids) == 1 and len(c.topic_beliefs_deep(filed_kids[0])) == n
        out.append(f'<div class="cat"><a class="cn" href="{prefix}{c.topic_href(k)}">{esc(c.topics[k]["name"])}</a>'
                   + (f' <span class="dn">{n} belief{"s" if n != 1 else ""}</span>' if n and not same else '')
                   + f'<div class="sub">{line or "<span class=%sempty%s>no sub-topics yet</span>" % (chr(34), chr(34))}</div></div>')
    out.append('</div>')
    return ''.join(out)

def topic_cards(c, prefix='t/'):
    order = sorted(c.topics, key=lambda k: (c.topics[k].get('parent') or '', c.topics[k]['name']))
    out = ['<div class="beliefs">']
    for k in order:
        t = c.topics[k]; bs = c.topic_beliefs(k); ps = c.topic_pages(k)
        kids = [x for x, y in c.topics.items() if (y.get('parent') or '') == k]
        n = f'{len(bs)} belief{"s" if len(bs) != 1 else ""}' if bs else (f'{len(kids)} narrower topic{"s" if len(kids) != 1 else ""}' if kids else 'nothing filed yet')
        out.append(f'<a class="bcard" href="{prefix}{c.topic_href(k)}"><div class="bt">{esc(t["name"])}</div>'
                   f'<div class="bn"><span><b>{n}</b></span>' + (f'<span><b>{len(ps)}</b> pages</span>' if ps else '') + '</div>'
                   f'<div class="bb">{esc(t.get("definition") or "")}</div></a>')
    out.append('</div>')
    return ''.join(out)

def see_all(href, n, what):
    """The link to a full ranking. It names what the ranking holds, never how many: a count leading a link or a line
    says nothing a reader came for (the owner, December 2026). `n` is kept so callers read the same."""
    return f'<p class="more"><a href="{href}">All {what} &rarr;</a></p>'

def ranked(c, heading, blurb, rows, extra_head, extra_cell, prefix='p/', more=None, what='Claim', start=1, around=('', '')):
    """A short ranked list. `more` is (href, total, what) for the page that carries the whole ranking. Each row names
    its kind only when the rows are of more than one kind. `start` is the place of the first row, for a file of a cut
    list, and `around` what sits above and under its table there (the pagers)."""
    if not rows: return ''
    o = [H_section_plain(heading, blurb), around[0]]
    o.append(f'<table class="scored"><thead><tr><th class="rk">#</th><th>{esc(what)}</th><th>Truth</th><th>Confidence</th><th>{esc(extra_head)}</th></tr></thead><tbody>')
    mixed = len({c.kind(p) for p in rows}) > 1
    for i, pid in enumerate(rows, start):
        o.append(f'<tr><td class="rk">{i}</td><td class="t"><a href="{prefix}{c.href(pid)}">{esc(c.standalone(pid))}</a>'
                 + (f' <span class="tk">{esc(KINDNAME[c.kind(pid)])}</span>' if mixed else '') + '</td>'
                 f'<td>{f2(c.truth(pid))}</td><td>{pct(c.conf.of(pid))}</td><td class="sc">{extra_cell(pid)}</td></tr>')
    o.append('</tbody></table>' + around[1] + (see_all(*more) if more else '') + '</section>')
    return ''.join(o)

def reasons_beneath(c, pid):
    """How many reasons for and against sit beneath a page, at every level: its own reasons, the reasons under
    those, and so on down, each row counted once. It measures how much has been argued, not how well."""
    seen, n, todo = {pid}, 0, [pid]
    while todo:
        sp = c.specs[todo.pop()]
        for d in sp['args']['agree'] + sp['args']['disagree']:
            n += 1
            q = d.get('id')
            if is_page(q) and q not in seen: seen.add(q); todo.append(q)
    return n

def popular_topics(c, n=8, prefix='t/'):
    """The sub-topics with the most argued beneath them, most first, as one line for the top of the shelf: a way
    to the busiest topics without reading the whole directory. Argued means reasons counted at every level
    beneath the topic's beliefs, the same count Most argued over uses, so it rewards work and not filing."""
    subs = [k for k, t in c.topics.items() if (t.get('parent') or '') and c.topic_beliefs_deep(k)]
    argued = {k: sum(reasons_beneath(c, b) for b in c.topic_beliefs_deep(k)) for k in subs}
    def ancestors(k):
        out = []
        while c.topics.get(k, {}).get('parent'):
            k = c.topics[k]['parent']; out.append(k)
        return out
    top = []
    for k in sorted(subs, key=lambda k: (-argued[k], -len(c.topic_beliefs_deep(k)), c.topics[k]['name'])):
        # a topic and the topic above it count the same beliefs, so the line names only the higher one
        if any(a in top for a in ancestors(k)): continue
        top.append(k)
        if len(top) == n: break
    if not top: return ''
    return (f'<p class="pop"><strong><a href="{prefix[:-2] if prefix.endswith("t/") else ""}lists.html#topics">Most argued</a>:</strong> '
            + ', '.join(f'<a href="{prefix}{c.topic_href(k)}">{esc(c.topics[k]["name"])}</a>' for k in top) + '</p>')

def contested(c):
    """Beliefs with the most reasons for and against beneath them, most first."""
    n = {b: reasons_beneath(c, b) for b in c.beliefs}
    return sorted((b for b in c.beliefs if n[b]), key=lambda b: (-n[b], c.standalone(b))), n

def list_files(c, pages, title, crumb, deck_line, section, about, view=None, crumbs_up=(), first_only='', last_only='', facts='', tab=None):
    """Every file of a list page that is one ranked list (chain) with the page's head above it and its notes at its
    foot, as {file: page}. `section(pg, i)` gives the section holding this file's rows, with the pagers above and
    under its table. `about` is the notes, or a function that gives them from the column headings this file draws, so no
    note is about a column its lines have nothing in. `first_only` sits above the list on the file it opens on and `last_only` under it on the last
    file (a section that does not grow with the site, or the beliefs the list has nothing for yet)."""
    out = {}
    tab = tab or title
    for i, pg in enumerate(pages):
        named = list_title(pages, i, tab)
        o = [list_head(pages, i, tab, crumb)] if not crumbs_up else [
            root_head(named, [('Home', 'index.html')] + list(crumbs_up) + ([(crumb, '')] if named == tab else [(crumb, pages[0]['file']), (named, '')]),
                      main_class='index')]
        o.append(list_h1(pages, i, title if named == tab else tab))
        if view: o.append(view_nav(pg['file']))
        o.append(deck_line)
        if facts: o.append(facts)
        body = section(pg, i)
        if i == 0: o.append(first_only)
        o.append(body)
        if i == len(pages) - 1: o.append(last_only)
        o.append(about(headings((first_only if i == 0 else '') + body), body) if callable(about) else about)
        o.append(stamp(c) + FOOT)
        out[pg['file']] = ''.join(o)
    return out

def render_hardest(c, title):
    """Every belief whose kind of dispute the engine can name, hardest first, and how many it cannot name yet; a hundred
    to a file."""
    rows = hardest(c)
    pages = one_list('hardest', 'Beliefs', 'hardest first', rows)
    about = about_list('hardest', [
        ('Values conflict', 'Supporters and opponents rank the same values in a different order, and no measurement settles it.'),
        ('Mixed dispute', 'No one kind of disagreement leads the other three.'),
        ('Linkage dispute', 'Most of the reasons are argued to be beside the point, so the fight is over whether the facts bear on the belief at all.'),
        ('Factual dispute', 'Both sides have real weight in the evidence, so the fight is over what is true, and a measurement can settle it.'),
        ('Not classified yet', 'The rest of the beliefs need evidence on both sides and a ranking of values before the kind of dispute can be read.')])
    def section(pg, i):
        return ranked(c, 'Ranked by kind of dispute', None, pg['rows'], 'Kind of dispute', lambda p: esc(c.stats(p)['dispute']),
                      what='Belief', start=pg['first'],
                      around=(pager(pages, i), pager(pages, i, 'Pages of this list, at its foot'))) or '<section><p class="empty">No belief is classified yet.</p></section>'
    return list_files(c, pages, 'Hardest to resolve', 'Hardest to resolve',
                      deck('The disagreements no measurement can settle first, the ones a measurement could settle last.'), section, about)

def render_contested(c, title):
    """The beliefs with the most reasons for and against beneath them, most first, a hundred to a file."""
    rows, n = contested(c)
    pages = one_list('contested', 'Beliefs', 'the most reasons first', rows)
    about = about_list('argued', [
        ('How much, not how well', 'This counts how much has been argued. The best argued beliefs are on the <a href="best.html">Highest scoring beliefs</a> list.'),
        ('Reasons', 'Every reason under the belief, then every reason under each of those, and so on down, each counted once.')])
    def section(pg, i):
        return ranked(c, 'Ranked by reasons for and against', None, pg['rows'], 'Reasons', lambda p: str(n[p]),
                      what='Belief', start=pg['first'],
                      around=(pager(pages, i), pager(pages, i, 'Pages of this list, at its foot'))) or '<section><p class="empty">Nothing is argued yet.</p></section>'
    return list_files(c, pages, 'Most argued over', 'Most argued over',
                      deck('The beliefs with the most reasons for and against, counted at every level beneath them.'), section, about)

# The Scores that moved are the Score History (history.py) read across beliefs instead of down one. Both Scores on a line
# come from that record and neither from the build: the record counts every day by one rule, while a Score of today set
# beside a recorded one would move with the rule until the nightly job had worked the past out again. Each column is headed
# by its day, because the page a line opens can have moved since.
MOVED_TITLE = 'Scores that moved most'
MOVED_DAYS = 30

def moved_most(c):
    """[(belief, the day it is measured from, its Score then, its Score on the last day recorded, the change)], for every
    belief whose Score reads differently on the two days, the furthest first whichever way it went. A tie goes to the
    belief more of the site rests on. Made once."""
    if getattr(c, '_moved', None) is None:
        c._moved = []
        if c.history_days:
            start, end = HISTORY.window(c.history_days, MOVED_DAYS)
            for b in c.beliefs:
                m = HISTORY.between(c.history.get(c.key[b]) or [], start, end)
                change = round(m[2] - m[1], 2) if m else 0
                if change: c._moved.append((b, *m, change))
            c._moved.sort(key=lambda x: (-abs(x[4]), -c.rank.of(x[0]), x[0]))
    return c._moved

def moved_change(c, b, change):
    """A belief's change, which opens what moved it: the Score History on the belief's own page. A belief that was off the site
    and is back can read differently with no day to show for it, and then its page has no such part to open."""
    return f'<a href="p/{c.href(b)}#history">{sf(change)}</a>' if score_history(c, b) else sf(change)

def render_moved(c, title):
    """Every belief whose Score has moved over MOVED_DAYS days, the furthest first, a hundred to a file."""
    pages = one_list('moved', 'Beliefs', 'the Score that moved furthest first', moved_most(c))
    about = about_list('moved', [
        ('Change', 'The Score on the later day less the Score on the earlier one. It opens the belief&rsquo;s Score History, which names what moved it.'),
        ('The two days', 'Each Score is the one the belief had as that day ended, in UTC, by the rule the Score uses now. The belief&rsquo;s page can have moved since.'),
        ('First recorded', 'A belief that was not on the site on the earlier day is measured from the first Score recorded for it.'),
        ('Not listed', 'A belief whose Score reads the same on both days.')], [(f'{GUIDE.PAGE}#history', 'Score History')])
    def section(pg, i):
        if not pg['rows']: return '<section><p class="empty">No Score has moved yet.</p></section>'
        start, end = HISTORY.window(c.history_days, MOVED_DAYS)
        o = [H_section_plain('Ranked by how far the Score moved'), pager(pages, i),
             f'<table class="scored"><thead><tr><th class="rk">#</th><th>Belief</th><th>Score, {start}</th><th>Score, {end}</th><th>Change</th></tr></thead><tbody>']
        for n, (b, day, then, now, change) in enumerate(pg['rows'], pg['first']):
            new = f'<div class="src">First recorded {day}, at {sf(then)}</div>' if day != start else ''
            o.append(f'<tr><td class="rk">{n}</td><td class="t"><a href="p/{c.href(b)}">{esc(c.standalone(b))}</a>{draft_mark(c, b)}{new}</td>'
                     f'<td>{"" if new else sf(then)}</td><td>{sf(now)}</td><td class="sc">{moved_change(c, b, change)}</td></tr>')
        return ''.join(o) + '</tbody></table>' + pager(pages, i, 'Pages of this list, at its foot') + '</section>'
    return list_files(c, pages, MOVED_TITLE, MOVED_TITLE,
                      deck(f'Beliefs by how far their Score rose or fell over {MOVED_DAYS} days, the furthest first.'), section, about)

# The pairs integrity.clashes finds, across the site: a claim and an objection to it that both hold up on their own pages.
CLASH_TITLE = 'Claims and objections that clash'

def clash_rows(c):
    """[(claim, the row filed against it, its truth, its linkage, the sum)], the largest sum first, a tie to the claim
    more of the site rests on. Made once."""
    if getattr(c, '_clash', None) is None:
        c._clash = sorted(((p, *x) for p in c.specs for x in INTEGRITY.clashes(c, p)), key=lambda r: (-r[4], -c.rank.of(r[0]), r[0], r[1]['id']))
    return c._clash

def render_clash(c, title):
    """Every pair of a claim and an objection that may not both be true, a hundred to a file."""
    H = Html(c, 'p/', '')
    pages = one_list('clash', 'Pairs', 'the largest sum first', clash_rows(c))
    about = about_list('clash', [
        ('Why a pair is listed', 'If an objection is true and it defeats the claim, the claim is false. So a claim, an objection and a full linkage between them cannot all hold.'),
        ('Sum', 'The two truth scores and the linkage added together. Above 2.00, at least one of the three is too high, if the objection defeats the claim.'),
        ('A question, not a verdict', 'An objection can bear on a claim without defeating it. Then both can be true, and its linkage is what to argue about.'),
        ('How to settle one', 'Post a reason against the claim, against the objection, or against its linkage. The pair leaves the list once the three fit together.'),
        ('Where the rule comes from', f'<a href="https://github.com/connormcmk/carroll-markets"{LEAVES}>Carroll Markets</a>, an open project, is built on the same rule.')])
    def section(pg, i):
        if not pg['rows']: return '<section><p class="empty">No claim clashes with an objection.</p></section>'
        o = [H_section_plain('Ranked by the sum'), pager(pages, i),
             '<table class="scored pair"><thead><tr><th class="rk">#</th><th>Claim</th><th>Truth</th><th>Filed against it</th><th>Truth</th><th>Linkage</th><th>Sum</th></tr></thead><tbody>']
        for n, (p, d, a, link, total) in enumerate(pg['rows'], pg['first']):
            noun = 'finding' if any(d is x for x in c.specs[p]['evid']['against']) else 'argument'
            at = listing_href(H, c, 'link', d, p, 'disagree', noun)
            o.append(f'<tr><td class="rk">{n}</td><td class="t"><a href="p/{c.href(p)}">{esc(c.standalone(p))}</a></td><td>{H.num(c.truth(p), p)}</td>'
                     f'<td class="t"><a href="p/{c.href(d["id"])}">{esc(c.standalone(d["id"]))}</a><div class="acts">{respond_link(c, p, d["id"], noun, "")}</div></td>'
                     f'<td>{H.num(a, d["id"])}</td><td><a class="n" href="{at}">{f2(link)}</a></td><td class="sc">{f2(total)}</td></tr>')
        return ''.join(o) + '</tbody></table>' + pager(pages, i, 'Pages of this list, at its foot') + '</section>'
    return list_files(c, pages, CLASH_TITLE, CLASH_TITLE,
                      deck('Claims that hold up on their own page beside an objection that also holds up on its own.'), section, about)

ONESIDED_TITLE = 'Argued on one side only'

def onesided_rows(c):
    """[(belief, the side with nothing filed on it, how many entries the other side has)]: beliefs with reasons, findings or
    predictions on one side and none on the other, the Score furthest from zero first."""
    out = []
    for b in c.beliefs:
        sp = c.specs[b]
        n_for = len(sp['args']['agree']) + len(sp['evid']['for']) + len(sp.get('pred_true', []))
        n_against = len(sp['args']['disagree']) + len(sp['evid']['against']) + len(sp.get('pred_false', []))
        if (n_for > 0) != (n_against > 0): out.append((b, 'disagree' if n_for else 'agree', n_for + n_against))
    return sorted(out, key=lambda r: (-round(abs(c.score(r[0])), 2), -c.rank.of(r[0]), c.standalone(r[0])))

def render_onesided(c, title):
    """Beliefs nobody has argued the other side of, a hundred to a file: where a missing reason is likeliest to move a Score."""
    open_ = MARKET.takes_bets(PRED.today_of(c))
    pages = one_list('onesided', 'Beliefs', 'the Score furthest from zero first', onesided_rows(c))
    about = about_list('onesided', [
        ('Why they are listed', 'A Score weighs what has been filed. With nothing filed on the other side it says who has turned up, and not that the belief won.'),
        ('How to gain by it', 'Bet that the Score will move toward the empty side, or buy shares on that side, then file the sourced reason or finding that is missing. Whoever argues can win. It is play money.'),
        ('Credit', 'Every reason and finding carries the name of whoever added it, and is counted on their own page.'),
        ('When bets are taken', f'From the 1st to the {MARKET.LAST_BET}th of each month, on where the Score will end that month. The links to bet are shown on those days.')],
        [('invest.html', 'Investing'), ('method.html#score-bets', 'Bets on a Score'), ('contributors.html', 'Contributors')])
    def section(pg, i):
        if not pg['rows']: return '<section><p class="empty">Every belief with anything filed has something on both sides.</p></section>'
        o = [H_section_plain('Ranked by how far the Score is from zero'), pager(pages, i),
             '<table class="scored"><thead><tr><th class="rk">#</th><th>Belief</th><th>Entries filed</th><th>Score</th></tr></thead><tbody>']
        for n, (b, empty, filed) in enumerate(pg['rows'], pg['first']):
            word = 'against' if empty == 'disagree' else 'for'
            bet = ' · ' + stake_link(c, b, MARKET.ON_SCORE, empty, 'Bet the Score ends the month ' + ('lower' if empty == 'disagree' else 'higher')) if open_ else ''
            under = (f'<div class="src">Nothing is filed {word} it. <a href="p/{c.href(b)}#add-argument-{empty}">Add a reason to {empty}</a> · '
                     f'{stake_link(c, b, "invest", empty, "Buy shares " + word)}{bet}</div>')
            o.append(f'<tr><td class="rk">{n}</td><td class="t"><a href="p/{c.href(b)}">{esc(c.standalone(b))}</a>{draft_mark(c, b)}{under}</td>'
                     f'<td>{filed}</td><td class="sc">{sf(c.score(b))}</td></tr>')
        return ''.join(o) + '</tbody></table>' + pager(pages, i, 'Pages of this list, at its foot') + '</section>'
    return list_files(c, pages, ONESIDED_TITLE, ONESIDED_TITLE,
                      deck('Beliefs nobody has argued the other side of yet, so their Scores are likely to be too high or too low.'), section, about)

RELIED_SHOWN = 100

def render_relied(c, title):
    rows = [r['page'] for r in c.rank.top(len(c.specs)) if c.kind(r['page']) != 'belief']
    shown = rows[:RELIED_SHOWN]
    o = [root_head('Most relied on', [('Home', 'index.html'), ('Most relied on', '')], main_class='index')]
    o.append('<p class="kind">Idea Stock Exchange</p><h1>Most relied on</h1>')
    o.append(deck('The reasons, findings and assumptions the most beliefs rest on.'))
    o.append(ranked(c, 'Ranked by how much depends on each', None, shown, 'Relied on', lambda p: share_pct(c.rank.of(p))))
    if len(rows) > len(shown):
        o.append('<p class="cap">Below this line the differences are too small to rank usefully; every claim is on <a href="all.html">Scores</a>.</p>')
    o.append(about_list('relied', [
        ('Relied on', 'The share of the site that rests on the claim, directly or through other claims. Every page has a share, and the shares add up to 100%.'),
        ('Not a count of votes', 'Nobody\'s votes or views are counted. It says how much rests on a claim, not how many people like it.'),
        ('Truth is left out', 'Whether a claim is true is not part of the ranking, so a claim does not drop off the list the moment it is argued false.'),
        ('Why beliefs are not listed', 'Everything starts from the beliefs, so the list is of the claims beneath them.')]))
    o.append(stamp(c) + FOOT)
    return ''.join(o)

def H_section_plain(title, blurb=None, anchor=None):
    i = f' id="{esc(anchor)}"' if anchor else ''
    return f'<section{i}><h2><span>{esc(title)}</span></h2>' + (f'<p class="blurb">{blurb}</p>' if blurb else '')

def by_score(c, pids):
    """Pages in the order of the number each leads with, the highest Score first: the one order for a list of beliefs,
    so a belief stands in the same place among others wherever they are listed. Scores are compared as the page shows
    them, so two that read the same are a tie, and a tie goes to the page more of the site rests on. A complete belief
    comes before a draft, as in every ranking.

    The lists of beliefs once ranked by the net of argued weight, a second number a page shows further down. Where the
    two were compared (December 2026) they pointed opposite ways on 41 of 332 beliefs, and one with a Score of -3.61
    was seventh among the highest."""
    def shown(p):
        d = debate_of(c, p)
        if d is None: return 0.0
        v = score_value(c, p)
        return round(v, 2) if rule_of(c, p)['id'] == 'count' else float(round(v * 100))
    return sorted(pids, key=lambda p: (not c.complete(p), -shown(p), -c.rank.of(p), p))

def best_beliefs(c, limit=None):
    """Every belief, the highest Score first. Only beliefs: a court record at 0.95 is a finding, not a developed
    position, and a list of the highest truth scores on the site was a list of findings."""
    bs = by_score(c, c.beliefs)
    return bs[:limit] if limit else bs

def at_interests(c, pid):
    """A belief's page at its Interests section, or the page itself when it has none yet: a link to a part of a page
    that is not there lands at its top with no word of why."""
    return f'p/{c.href(pid)}' + ('#interests' if has_interests(c.specs[pid]) else '')

def draft_mark(c, pid):
    """A belief that does not meet the publish bar yet carries the word, in lists, next to its title."""
    if c.complete(pid): return ''
    need = PUBLISH.missing(c.specs[pid])
    return f' <span class="dm" title="Still needs: {esc("; ".join(need))}">draft</span>'

def best_table(c, bs, prefix='p/', start=1):
    o = ['<table class="scored"><thead><tr><th class="rk">#</th><th>Belief</th><th>Score</th><th>Reasons counted</th><th>Truth</th><th>Confidence</th><th>Topic</th></tr></thead><tbody>']
    for i, b in enumerate(bs, start):
        st = c.stats(b); tk = c.topic_of(b)
        topic = f'<a href="t/{c.topic_href(tk)}">{esc(c.topics[tk]["name"])}</a>' if tk else ''
        o.append(f'<tr><td class="rk">{i}</td><td class="t"><a href="{prefix}{c.href(b)}">{esc(c.standalone(b))}</a>{draft_mark(c, b)}</td>'
                 f'<td class="sc">{score_text(c, b)}</td><td>{st["nrows"]}</td><td>{f2(st["truth"])}</td><td>{pct(c.conf.of(b))}</td><td class="u">{topic}</td></tr>')
    if not bs: o.append('<tr><td colspan="7" class="empty">No belief has a page yet.</td></tr>')
    o.append('</tbody></table>')
    return ''.join(o)

def render_best(c, title):
    """Every belief, the highest Score first, a hundred to a file."""
    bs = best_beliefs(c)
    pages = one_list('best', 'Beliefs', 'complete beliefs before drafts, highest Score first', bs)
    about = about_list('best', [
        ('Score', 'Everything filed for a belief less everything filed against it, the number its own page leads with. Zero means the two sides balance, or nothing is filed yet. <a href="method.html#score">The rule</a>.'),
        ('Reasons counted', 'How many reasons, findings and predictions are filed on the belief.'),
        ('Truth', 'From 0 to 1. It lies between logical validity and verification, and logical validity reads no higher than the weakest premise the belief depends on.'),
        ('Confidence', 'How much work stands behind the score.'),
        ('Draft', 'A belief still missing part of a complete page. Complete beliefs come first, and the word says what a draft still needs when the pointer is on it.')])
    def section(pg, i):
        return (H_section_plain('Ranked by Score') + pager(pages, i)
                + best_table(c, pg['rows'], start=pg['first']) + pager(pages, i, 'Pages of this list, at its foot') + '</section>')
    return list_files(c, pages, 'Highest scoring beliefs', 'Highest scoring beliefs', deck('Every belief on the site, the highest Score first.'), section, about)

def words(c, pid):
    return len(c.standalone(pid).split())

def short_beliefs(c):
    """The shortest beliefs among the strong ones: the top quarter of the best-beliefs list, counting only those that
    are ahead on their own pages (ahead), shortest wording first and the higher Score first among equals. Short is the
    order; strong is the bar, so a three-word belief nobody has argued for never makes the list, and neither does one
    whose Score of +0.004 its page shows as +0.00."""
    bs = best_beliefs(c)
    strong = [b for b in bs[:max(3, len(bs) // 4)] if ahead(c, b)]
    at = {b: i for i, b in enumerate(strong)}
    return sorted(strong, key=lambda b: (words(c, b), at[b]))

# A list that calls its pages strong shows only pages that are ahead on their own numbers (the owner, December 2026,
# of a reason with a Score of -0.25 listed first under "Short reasons that carry weight": "We can't have stupid
# arguments on the front of the page", and "The wording makes it sound like it is a strong belief"). That list took
# every claim many pages lean on and left out whether the claim held up, so where a claim sat in the tables stood in
# for how well it was argued. Whether an argument is weak is never typed in by anyone: it is read from the argument's
# own page, where a reason against it lowers its Score.
# Each bar is held at the two decimals a page shows, so a reader can check it against the page: a truth score that
# reads 0.50 is at 0.50, and one belief with a Score of +2.25 was once left off a list because its truth score was
# 0.497 behind the 0.50 its page showed.
# Strong takes a source. A truth score that shows 0.50 is what every claim reads until something cited stands beneath it,
# however many bare reasons are listed, and while 0.50 was enough, 3 bare reasons put "We need liberals." first.
def ahead(c, pid):
    """More is filed for a belief or claim than against it, by both numbers its page shows: a Score above zero and a
    truth score above 0.50, which nothing reaches on uncited reasons alone."""
    v = score_value(c, pid)
    return v is not None and MARKET.shown(v) > 0 and MARKET.shown(c.truth(pid)) > 0.5

def behind(c, pid):
    """More is filed against a belief or claim than for it: the Score its page leads with is below zero."""
    v = score_value(c, pid)
    return c.kind(pid) in ('belief', 'claim') and v is not None and MARKET.shown(v) < 0

def argued_down(c, pid):
    """A claim page with more filed against it than for it: a Score below zero. The home page lists none, on any card.
    A belief is not a claim page: one that is behind is left off the cards that call their beliefs strong or highest
    (ahead, behind) and stays on the cards that say how much is argued or what kind of dispute it is, because 28 of
    the 65 beliefs over the engagement bar were behind when this was written and a contested belief is what those
    cards are for. The words at the foot of the home page say so."""
    return c.kind(pid) == 'claim' and behind(c, pid)

def is_reason(c, pid):
    """A claim some page lists as a reason to agree or disagree, beneath a belief."""
    return (c.kind(pid) == 'claim' and bool(c.rank.beliefs_reached(pid))
            and any(sec == 'argument' and col == 'claim_id' for _, sec, col in c.uses.get(pid, ())))

def short_reasons(c):
    """The shortest reasons among the strong ones: reasons beneath a belief that are ahead on their own pages (ahead),
    the top quarter of those by Score, shortest wording first and the higher Score first among equals. Short is the
    order and strength is the bar, as for short_beliefs. How much of the site rests on a reason is not part of the
    bar: a reason can sit under many pages and be losing its own argument. The bar is a Score and not a count: every
    reason whose page shows the Score of the last one in is in, because eight reasons once tied at the cut and the
    alphabet chose the three that made the list."""
    up = sorted((p for p in c.specs if is_reason(c, p) and ahead(c, p)), key=lambda p: (-score_value(c, p), c.standalone(p)))
    cut = max(3, len(up) // 4)
    bar = MARKET.shown(score_value(c, up[cut - 1])) if len(up) >= cut else None
    strong = [p for p in up if MARKET.shown(score_value(c, p)) >= bar] if bar is not None else up
    at = {p: i for i, p in enumerate(strong)}
    return sorted(strong, key=lambda p: (words(c, p), at[p]))

SHORT_SHOWN = 50

def short_table(c, rows, head, value):
    o = [f'<table class="scored"><thead><tr><th class="rk">#</th><th>Claim</th><th>Words</th><th>{esc(head)}</th><th>Truth</th></tr></thead><tbody>']
    for i, p in enumerate(rows, 1):
        o.append(f'<tr><td class="rk">{i}</td><td class="t"><a href="p/{c.href(p)}">{esc(c.standalone(p))}</a>{draft_mark(c, p)}</td>'
                 f'<td>{words(c, p)}</td><td class="sc">{value(p)}</td><td>{f2(c.truth(p))}</td></tr>')
    if not rows: o.append('<tr><td colspan="5" class="empty">Nothing clears the bar yet.</td></tr>')
    return ''.join(o) + '</tbody></table>'

def render_short(c, title):
    o = [root_head('Short and strong', [('Home', 'index.html'), ('Short and strong', '')], main_class='index')]
    o.append('<p class="kind">Idea Stock Exchange</p><h1>Short and strong</h1>')
    o.append(deck('Beliefs and reasons you can read in one breath that hold up on their own pages.', 'About these lists'))
    bs, rs = short_beliefs(c), short_reasons(c)
    o.append(H_section_plain(EXPLAIN_BY['short'][0], anchor='beliefs')
             + short_table(c, bs[:SHORT_SHOWN], 'Score', lambda p: score_text(c, p)) + '</section>')
    o.append(H_section_plain(EXPLAIN_BY['shortreasons'][0], anchor='reasons')
             + short_table(c, rs[:SHORT_SHOWN], 'Score', lambda p: score_text(c, p)) + '</section>')
    o.append(about_foot([
        (EXPLAIN_BY['short'][0], esc(EXPLAIN_BY['short'][1]) + ' <a href="lists.html#short">How they are picked</a>.'),
        (EXPLAIN_BY['shortreasons'][0], esc(EXPLAIN_BY['shortreasons'][1]) + ' <a href="lists.html#shortreasons">How they are picked</a>.'),
        ('The order, and the bar', 'Each list is ordered by how few words the claim takes. Only a claim with more filed for it than against it, '
                                   'with a source somewhere beneath it and in the top quarter for strength, is on it at all.'),
        ('Score', 'Everything filed for a claim less everything filed against it, as its own page counts it. One more good reason '
                  'against a claim lowers its Score, and a claim at zero or below leaves these lists. <a href="method.html#score">The rule</a>.')],
        heading='About these lists'))
    o.append(stamp(c) + FOOT)
    return ''.join(o)

EXPLAIN = [
    ('best', 'Highest scoring beliefs',
     'Beliefs ranked by Score, the number each one\'s own page leads with: everything filed for the belief less everything filed against it.',
     'Every reason, finding and prediction filed on a belief counts from the day it is posted. What it adds is its own truth score plus the Score of its own page, multiplied by its linkage (how strongly it bears on the belief), its importance and its uniqueness. A finding is then multiplied by the strength of its source, with no ceiling, so one review of many studies can outweigh every bare reason on the page. What is filed for the belief is added up, and what is filed against it is taken away. Each of those numbers is argued on a page of its own. Complete beliefs come before drafts. Where two Scores read the same, the belief more of the site rests on comes first.',
     'So the beliefs with the most standing behind them come first, and so that the order here is one a reader can check: the number in the list is the number on the page. A reason that does not hold up lowers this number once somebody argues against it on its own page.',
     'method.html#score'),
    ('short', 'Short and strong beliefs',
     'Beliefs you can read in one breath that are also among the best argued on the site.',
     'Take the top quarter of the best-beliefs list and keep the beliefs whose own page shows a Score above zero and a truth score above 0.50, which takes a source somewhere beneath it. Order those by how many words the belief takes on its own page, fewest first; among beliefs of the same length, the higher Score comes first. Length is the order, strength is the entry bar, so a short belief nobody has argued for never appears, and neither does one with more filed against it than for it.',
     'Because a claim short enough to remember is the one people repeat, and the most useful short claims to repeat are the ones that hold up. It is also the quickest way in for a reader with five minutes.',
     None),
    ('shortreasons', 'Short and strong reasons',
     'Reasons you can read in one breath that hold up on their own pages.',
     'Take every claim that a page beneath a belief lists as a reason to agree or disagree. Keep the ones with more filed for them than against them: a Score above zero and a truth score above 0.50. A claim whose reasons cite nothing reads 0.50, so being here takes a source somewhere beneath it. Of those, keep the top quarter by Score, along with every reason whose page shows the same Score as the last one in. Order them by how many words the claim takes on its own page, fewest first; among claims of the same length, the higher Score comes first. How much of the site rests on a reason is left out of the bar. This list once used that as its bar and left strength out, and it showed a reason with a Score below zero first.',
     'Because a short reason that holds up is the one worth repeating, and a reason that is losing on its own page should never be offered as a strong one. Nobody decides by hand which reasons are weak. A reason is here only while its own page says it is ahead, so the way to take a bad reason off this list is to post a good reason against it.',
     'method.html#score'),
    ('argued', 'Most argued over',
     'Beliefs with the most reasons for and against, counted at every level beneath them.',
     'Every reason under the belief is counted, then every reason under each of those, and so on down, each once. A reason that appears in two places beneath the same belief is counted once.',
     'To show where the debate has actually been worked through in depth, and where it has barely started. It measures how much has been argued, not how well, which is what the Highest scoring beliefs list is for. Hours spent arguing are not recorded anywhere, so they are not counted; the count of reasons is the part that can be checked.',
     None),
    ('moved', 'Scores that moved most',
     'Beliefs by how far their Score rose or fell over 30 days, the furthest first whichever way it went.',
     'The Score of every page is written down for each day it changed. A belief\'s change here is its Score at the end of the last day recorded less its Score at the end of the day 30 days before it, so a belief that rose and fell back again is not on the list. Both Scores are counted by the rule in use now. When that rule changes both are worked out again, and how far apart they are can change, and with it the order. A belief that joined the site within the 30 days is measured from the first Score recorded for it.',
     'Because a Score on the move is an argument somebody is working on, or a prediction that has just been tested. The Score says how a belief stands; this says which way it is going, and the Score History on the belief\'s own page names what did it.',
     None),
    ('hardest', 'Hardest to resolve',
     'Beliefs ordered by the kind of disagreement they are, from the kind no measurement can settle to the kind one measurement could.',
     'Each belief is classified from its own tables. A factual dispute: both sides have real weight in the evidence, so the fight is over what is true. A linkage dispute: most of the reasons are argued to be beside the point, so the fight is over whether the facts bear on the belief at all. A values conflict: supporters and opponents rank the same values in a different order (the gap in their rankings is the largest signal). A mixed dispute: no one of those three leads the others by at least 0.1. The two value-rank columns are typed by the author; they are the only typed input to this classification. The order on the list (values, mixed, linkage, factual) is a judgment about which is hardest to settle, not a computed number.',
     'Because the kind of dispute says what kind of work would move it. A factual dispute needs a measurement both sides accept in advance. A linkage dispute needs an argument about relevance. A values conflict needs a trade both sides can live with, because no new data will change which value somebody ranks first.',
     'method.html#dispute'),
    ('clash', 'Claims and objections that clash',
     'Claims with a high truth score beside a reason or finding filed against them that has a high truth score too.',
     'Take every reason and finding filed against a claim. Keep the pairs where the claim and the objection each have a truth score of 0.60 or more. Add the two truth scores and the linkage between them, and list the pair if they come to more than 2, the largest sum first. A claim, an objection to it and the statement that the objection defeats the claim cannot all be true, so their chances can add up to 2 at most. A linkage nobody has questioned reads 1. The list moves no score.',
     'Because a reader should not meet two well-supported claims that contradict each other with no word about it. Each pair needs a person to say which gives way: the claim, the objection, or the idea that one defeats the other. An objection can be true and leave the claim standing, so being listed is a question and not a fault.',
     'method.html#checks'),
    ('onesided', 'Argued on one side only',
     'Beliefs with something filed for them and nothing against, or something against and nothing for.',
     'Take every belief with at least one reason, finding or prediction on one side and none on the other. Rank them by how far the Score is from zero, whichever way, compared at the two decimals a page shows, a tie going to the belief more of this site rests on. A belief leaves the list the day anything is filed on its empty side.',
     'Because a Score weighs what has been filed, and a belief nobody has argued against can score highly for that reason alone. Each one is an opening: the first good reason on the empty side is likely to move the Score more than one more reason on the full side.',
     None),
    ('engagement', 'Engagement',
     'How much people have put into a page: the number of entries filed on it and on every page beneath it, plus the votes cast on it.',
     'Every entry on the page counts one: a reason, a finding, a prediction, a criterion, a cost or benefit, an interest, and so on. So does every entry on each page beneath it, at every level, with each page counted once. The votes cast on the page are added. A page reaches the home page only when its Engagement score is in the top quarter of pages of its kind and at least ' + str(HOME_FLOOR) + ', so a claim with nothing argued beneath it is never shown there, however many beliefs rest on it. A claim page, such as a reason, a finding or a prediction filed under a belief, is not shown there on any card while its Score is below zero, which means more is filed against it than for it. A belief with a Score below zero is left off the two cards that call their beliefs strong or highest, Short and strong beliefs and Highest scoring beliefs. It can still be listed under Most argued over, Hardest to resolve and the cards that list votes, which say how much has been argued, what kind of dispute it is or how people voted, and not which side is ahead. Visits are not counted: the site is a set of files with no visitor counter, and a count of visits would have to come from a service that records them.',
     'Because the home page should show pages a visitor can get into, not a bare sentence. Engagement measures attention and never worth: a page with a hundred weak reasons beneath it has a high Engagement score and can have a low truth score, and no score reads it.',
     None),
    ('relied', 'Most relied on',
     'The claims the most of this site depends on: the reasons, findings and assumptions that the most beliefs rest on, directly or through other claims.',
     'Picture a reader who starts at a belief, follows one of its reasons to that reason\'s page, then follows one of the reasons there, and so on. Each next step is picked in proportion to how relevant, important and distinct that reason is argued to be. Now and then (' + f'{round((1 - RR_DAMPING) * 100)}' + '% of the time) the reader jumps back to a belief picked at random and starts again. Relied on is the share of that reader\'s time spent on each claim; all the shares add up to 1. The home page shows each share as a multiple of the average page\'s share, so 3x means three times as much of the site rests on the claim as on a page picked at random; the full list shows the share itself. Whether a claim is true is deliberately left out of the ranking, so the full list keeps a claim that is argued false. The home page card of this name is narrower: it takes the first claims of this order that clear the bar described under Engagement on this page, and it leaves out a claim page whose Score is below zero.',
     'Because a claim many beliefs rest on is where one piece of work moves the most: settle it and every belief above it moves. It is also the honest stand-in for "popular". Nobody\'s votes or views are counted here, so this says how much rests on a claim, not how many people like it.',
     'method.html#reasonrank'),
    ('next', 'What to argue next',
     'The claims where one more hour of work would move the most.',
     'Relied on times the share of the work still undone (one minus confidence). A claim everything rests on but nobody has worked on comes first; a claim everything rests on and that is already well argued drops down. The home page shows it on the same scale as Relied on, a multiple of the average page; the full list shows the share.',
     'To point the next contributor at the work that matters, instead of at whatever is most talked about.',
     'method.html#confidence'),
    ('predictions', 'Predictions',
     'Every prediction a belief makes, sorted by when it falls due: overdue first, then the next ninety days, then the rest, with those already settled listed apart.',
     'Each prediction states a deadline in words. The site reads the date out of it (a full date as written, a month or quarter to its last day, a year to 31 December) and compares it with the date of the revision the site was built from. Words in parentheses, and a date that only says when a window opens (after, since, from), are passed over when the deadline names another date. A prediction is settled once a report of what happened is filed on its own page; it came true if what is recorded weighs '
     f'{PRED.SETTLED_AT:.2f} or more toward it happened, and did not if it weighs {PRED.SETTLED_AT:.2f} or more toward it did not. '
     'A forecast filed on the page before the event is not a report of what happened, and does not count as one.',
     'Because a claim that predicts something checkable can be caught out, and catching it out is the best test of whether the arguments behind it were any good. A record of predictions that came true and failed is the closest thing this site has to a track record.',
     ''),
    ('compare', 'Where counting every reason and the truth score disagree',
     'Every belief with a reason listed, ordered by how far apart its two strength numbers are: the truth score and the share for when every reason is counted until it is argued down.',
     'The truth score counts a reason as two times its truth minus one, times its confidence, linkage, importance and uniqueness, so a reason nobody has argued counts zero. The second rule counts a reason as its truth times its linkage, importance and uniqueness, and a finding as that times one plus its uncapped evidence strength, then takes the share for from the same starting point the truth score uses (an even split, unless the page declares what it rests on). The gap is the second number minus the first. The last column is what the simplified form of the rule Reason Tracker publishes makes of the same entries: an average of the reasons, from -1.00 to +1.00, in which a reason argued below 0 counts for the other side.',
     'The second rule leads every belief page as its Score, and the truth score is what a page passes up. The owner asked for that choice to be judged on real cases rather than in the abstract, and the beliefs where the rules disagree most are the cases that test it.',
     'method.html#tally'),
    ('scores', 'Scores',
     'Every belief on the site and everything argued beneath one, each with the Score its page leads with, its truth score, the argument-based score and the test-based score behind that, how much a belief matters, and, under a claim used as a reason, how strongly it bears on each page that uses it. Each kind of page has a list of its own, a hundred to a screen with the highest Score first (books, studies and other works by Truth), and the box above the list searches every one of them.',
     'Score is the number a page leads with; which rule counts it depends on the kind of page. Truth is what a page passes up to the pages that use it as a reason. Logical validity is the argument-based score: the reasons to agree weighed against the reasons to disagree, from an even start. Verification is the test-based score: it starts where the source the claim rests on puts it, and the claim\'s findings and predictions move it from there. Truth is the average of the two, each weighted by how much stands behind it, so it always lies between them and the lists show it last, as the Total. Logical validity reads no higher than the weakest premise the claim depends on. Importance is how valid the most valid interest at stake in a belief is, taken from the interests the belief lists on its own page; it is blank until one is listed. Linkage and importance belong to a use and not to a claim: the same claim can bear strongly on one page and barely on another, so each use has a line of its own under the claim. A grey number is a starting value that nobody has argued or tested yet.',
     'Because one number hides which kind of support a claim has. A claim can be well argued and never tested, or tested and badly argued, and those need different work. And a true claim that does not bear on the belief it is filed under, or does not matter to it, should count for little there however true it is.',
     'method.html#parts'),
    ('costs', 'Costs and benefits',
     'For every belief, what acting on it would most likely gain and cost, the category each falls in, the predicted value of each, and the totals for each category.',
     'Every cost and benefit is a claim with its own page. Its likelihood is that page\'s truth score, and its predicted value is the typed estimate times that likelihood, in its own unit. The most likely benefit and the most likely cost are the ones with the highest likelihood on each side. Each is filed under a category by the unit it is counted in, using a published list of words: a currency is Money, people killed or saved are Lives, a unit that starts with hours or years is Time, and so on; a unit the list does not recognise goes under Other and is never guessed at. Counts always add. Predicted values add only when they share a unit, so a category priced in several units has no total, and the page says so. A net needs an estimate on both sides, because a side nobody has priced is not worth 0.',
     'Whether a claim is true and whether acting on it is worth it are different questions, and a decision needs the second. Sorting by category shows what kind of thing is being traded for what: money for trust, time for lives. Refusing to add dollars to lives keeps the page from showing a single number that looks like an answer and is not one.',
     'method.html#categories'),
    ('invest', 'Investing',
     'What a share in each belief costs today, and how much play money has been put in for and against it.',
     'One share for a belief costs its truth score in play dollars, and one share against costs one minus that. Buying writes the amount and the price paid into a ledger. A holding is worth its shares times today\'s price, so it gains when the truth score moves its way, and any part of it can be sold back at the day\'s price. Money never moves the price: a share for and a share against always cost one play dollar together, so holding both gains nothing. Every account starts with the same amount of play money, and none of it is read by any score.',
     'Because the site is named for an exchange, and an exchange where the price is set by argument rewards the one thing the site needs: finding the reason or the evidence a page has not caught up with, and adding it. Money cannot buy a higher price here, only a position on which way the argument will go.',
     'method.html#market'),
    ('bets', 'Betting',
     'Every prediction a belief makes, the play money on each side of it, and what the analysis says beside what the money says. Bets on whether a page\'s Score will rise or fall are listed after the predictions.',
     'All the money bet on a prediction is one pool. When an outcome is recorded on the prediction\'s page, the whole pool goes to the side that was right, split in proportion to what each person put in; if nobody backed the right side, every stake is returned. The pool says is the share of the money saying it will happen, shown only once the pool holds something. Truth is the prediction\'s truth score, which is what the analysis says. A prediction counts as settled the same way it does on the predictions page: a report of what happened is filed, and what is recorded weighs ' + f'{PRED.SETTLED_AT:.2f}' + ' or more one way. In between, the pool stays open. A bet on a Score is a pool too: every bet placed on one belief or claim in one month asks whether its Score will be higher on the last day of the month after than on the day of the first bet, with any change in how Scores are counted left out, and the money on the side that was wrong is shared among the accounts that were right. An account that adds anything to the page, or to a page beneath it, after the pool opened gets a winning stake back and no winnings.',
     'An investment is a position on an argument and never ends; a bet is a position on the world and does. Keeping them apart keeps what people expect apart from what has been established, and the gap between the two is worth seeing, the way the gap between votes and the analysis is. A bet on a Score says where people expect the argument on a page to go next.',
     'method.html#market'),
    ('resolve', 'Conflict resolution',
     'Each belief read as a disagreement to be settled, in three parts: the interests on each side, what both sides could gain, and the other things that decide whether it can be settled.',
     'The list shows how far each belief has been worked through: how many interests are listed for supporters and for opponents, how many shared interests and compromises are proposed, the kind of dispute its tables show, and how easy a settlement looks. Beliefs with all three parts started come first. Each part has a page of its own.',
     'Because knowing who has the better argument does not end a fight. People stop when their interests are met, so a page that only scores the argument leaves out the part that settles anything.',
     'method.html#dispute'),
    ('motives', 'Interests',
     'For every belief, the people likely to support it, the people likely to oppose it, and the primary interest behind each side\'s position.',
     'Each belief page lists the interests of its supporters and of its opponents, each written as who wants what. The people are read off those sentences and filed by party, the same way the list of who has a stake files them. The primary interest on a side is the one with the highest validity times drives: validity is whether the interest should be honored, argued on its own page, and drives is whether the interest is really why that side holds its position. An interest nobody has argued reads 0.50 on both.',
     'A position is what somebody says they want and an interest is why. Two sides whose positions cannot both be met often have interests that can, and nobody can look for that until the interests are written down next to each other.',
     None),
    ('gain', 'Mutual gain',
     'For every belief, the interests both sides share and the compromises proposed.',
     'Shared interests and compromises are listed on the belief\'s own page. A compromise is a claim with its own page, so the number beside it is that page\'s truth score. Ease of resolution is the best compromise\'s truth score times one minus the average truth score of the obstacles listed, or one minus 0.50 when none is. Beliefs are ordered by ease of resolution, then by how much is listed.',
     'Because the fastest way out of a fight is usually something both sides already want. Listing it beside the fight makes it harder to pretend there is nothing to agree on.',
     'method.html#dispute'),
    ('factors', 'Other factors',
     'For every belief, the kind of dispute it is, how far apart the two sides rank the same values, and how many objective criteria, obstacles and biases are listed.',
     'The kind of dispute is read from the belief\'s own tables, as on the hardest-to-resolve list, and the beliefs are ordered the same way: values conflicts first. The value gap is the average difference between the rank supporters and opponents give each value; the two rank columns are typed by the author. Objective criteria are the yardsticks proposed for settling it, obstacles are what keeps each side from moving, and biases are the habits of thought listed for each side; those three are counts.',
     'Because what would settle a disagreement depends on what kind it is. A factual dispute needs a yardstick both sides accept before the reading is taken. A values conflict needs a trade. Naming the obstacles is the first step to removing them.',
     'method.html#dispute'),
    ('stake', 'Who has a stake',
     'The groups of people with something at stake in the beliefs here (voters, investors, officials, parents, workers), and what each group wants, like "voters want enough information to judge an official".',
     'Every interest on the site is written as a group and what it wants, "<who> want <what>", so the group is read off the sentence and filed under the party it names: the role it leads with (parents, workers, farmers, voters, officials), or for "members of" a group the role named after it, or else the nationality it names (Americans, Ukrainians); a subject that names none of these is a group of its own. Each interest keeps its own wording, so the exact people stay in its sentence. Groups are ranked by how many beliefs list one of their interests, then by how many interests they have; under each group, its interests are ranked by how valid each is argued to be on its own page. Validity asks whether the interest should be honored, and is settled by the mirror test: would the group accept the same interest honored for its opponents, and what happens if everyone pursues it? It is never set by who holds the interest, how many of them there are or how much power they have. On each belief page a second number, Drives, asks whether the interest is really why that side holds its position, settled by the side\'s record rather than its rhetoric (the scoring methodology calls it Linkage Accuracy), and Validity x Drives names the one interest actually driving each side. An interest that is real and does not hold up is scored, not deleted, and the same suspicion is applied to both sides. A group that is only a belief\'s supporters or opponents is a side rather than a party, so it is kept but listed last.',
     'A position is what a side demands; an interest is what it wants out of the demand. A compromise is built out of interests, so knowing who has a stake, what motivates them, and which of those interests hold up is where a way through starts.',
     None),
    ('groups', 'Groups',
     'Each group of people with a stake, such as a faith, a party, an age group or the people of a city, with the interests that motivate it now, the ones it would likely hold if things changed, and the ones it shares with others.',
     'A group is named the way a neutral survey names it. Each interest is written as "<who> want <what>" and has its own page, where its Validity is argued. Beside it sits a claim that the interest motivates this group more than it motivates the group it is compared with, with the findings that show it filed beneath it, each typed by the kind of source it rests on; that claim\'s truth score is the interest\'s Drives. An interest nobody has argued reads 0.50 for Validity, and a tie nothing stands behind reads 0.50 for Drives. Interest score is Validity x Drives, and each group\'s interests are ranked by it; a reader can re-rank them by Drives or by Validity wherever that changes the order. Among interests that tie, the one that serves the more basic core interest comes first (survival before safety, safety before belonging). An interest the group holds about as much as the people it is compared with is a shared interest. The list ranks groups by how many of their interests have a finding behind the tie. Stories, arguments, conclusions, the group\'s record and its divisions are shown with their sources and move no score.',
     'A position is what a side demands; an interest is what it wants out of the demand. Being motivated by an interest does not make it a need: most groups share the same core interests, and what differs is how each wants them met. Knowing which interests really motivate which people, and which hold up, is where a way through a conflict starts. Treating a motive as a claim that needs evidence keeps the page from turning into a list of stereotypes.',
     None),
    ('conflicts', 'Conflicts',
     'Each conflict a group has an interest at stake in (abortion, immigration, housing, election rules and so on), with every group\'s interests there side by side.',
     'Each interest on a group\'s page names the one conflict it is most at stake in. This list gathers them: conflicts with interests from the most groups come first, and within a conflict the interests are ranked by Interest score, Validity x Drives.',
     'Groups mostly share the same core interests. A conflict is where groups distrust or dislike each other enough that the question becomes whose interests get met at whose cost. A compromise is built out of interests, not positions, and seeing every group\'s interests in one conflict shows which are at odds and which two sides share.',
     None),
    ('should', 'What should happen',
     'The issues Kalshi and Polymarket take the most bets on, each with the belief here that argues what should happen, its Score, and the strongest argument on each side.',
     'An issue is a group of markets on one subject. Its dollars are what had been bet on those markets on the day somebody read them, added up, and the issue with the most comes first. The market titles and dollars were typed in from the exchanges on that day; prices are shown by the exchange and never kept here. Under them, every page here whose question a market also asks is listed with its Truth, the furthest from 0.50 first.',
     'A market says what people expect to happen and leaves out whether it would be good. An issue with that much money on it has the attention of a great many people, so it is where an argument about what should happen can reach the most of them.',
     'method.html#exchanges'),
    ('works', 'Best books, studies and reports',
     'Every book, study, report, article and film cited on a belief page, by kind, each kind ranked under every yardstick for best that can be worked out, with each work\'s numbers in a table by title.',
     'A work counts as one of the best on its question until somebody shows otherwise; it moves down only when an argument on its own page moves it, and it is never removed. Best by what is a separate question, so there is no single ranking: each kind of work (books, studies, reports, articles, films) gets a short list under each yardstick that tells its works apart. A yardstick that every work of that kind scores the same on is named and not ranked, because a numbered order among ties would be made up. A yardstick nobody can measure yet (most entertaining, so far) is named and left empty. Works that tie share a rank. The home page card lists works of every kind together, and only works over the Engagement bar. It numbers them under one yardstick: the first of Most influential and Best made under which one of those works has been argued above 0.50, where every work starts, or Most cited here when those works are cited by different numbers of beliefs. While nothing separates the works it lists, the card lists them by title with no number. It never ranks by Most accurate, which reads the beliefs a work is filed under and shows a sound study below zero when it is filed against a belief that reads as true. The card leaves out a work that the arguments on its own page have moved below 0.50, where every work starts, under Most influential or Best made; the full list keeps every work.',
     'Because a work reaches people in a way an argument never does: one film teaches its ethics to more people than every analysis of those ethics put together. The most accurate work on a question, the most influential one and the most entertaining one are often three different works. A reader looking for the best thing to read should be able to see which is which, and argue about which should count.',
     None),
    ('works-accurate', 'Most accurate (a yardstick for best works)',
     'Works ranked by how well what they back holds up: how the beliefs a work is cited for read on their own pages.',
     'Each belief page that cites a work says whether the work supports the belief or weakens it. The belief\'s truth score is moved onto a scale from -1 (argued false) through 0 (balanced, or nobody has argued it) to +1 (argued true). It is turned around when the work argues against the belief, so a work that argues against a belief that is false scores well. The values are averaged, each weighed by how strongly the work bears on that belief (its linkage page, or the labelled constant when nobody has argued that). A belief nobody has argued reads 0, so most works read 0.00 until the beliefs they back are argued.',
     'So that a widely read work carrying a claim that does not hold up is noticed, and so a reader can find the work whose message has survived argument. It is kept apart from how well the work is made, because a beautifully made work can carry a false claim and a dull one a true claim.',
     'method.html#formula'),
    ('works-important', 'Most influential (a yardstick for best works)',
     'Works ranked by influence: whether the work changed what people think, say or do.',
     'Influence is argued on the work\'s own page. Reasons to agree say it has shaped what people think: widely cited, changed minds on record, reached a broad audience, shaped policy. Reasons to disagree say it has not: rarely cited, read only by people who already agreed, small audience, no trace in policy. The influence score comes from those reasons by the same rule as every truth score here, so it starts at 0.50 and stays there until somebody argues it. How many people a work reached is recorded separately and is not this number: a huge audience that already agreed changes little.',
     'Because the works that changed a debate are the ones a reader needs to know, whether or not they were right. A work that changed a lot of minds with a claim that does not hold up is exactly the work worth answering.',
     'method.html#formula'),
    ('works-made', 'Best made (a yardstick for best works)',
     'Works ranked by quality: how well the work makes its case.',
     'Quality is argued on the work\'s own page. Reasons to agree say it is well made: its checkable facts hold up, its reasoning follows, it is clear and well crafted, it is built on primary sources. Reasons to disagree say it is not: errors of fact, weak reasoning, poorly made, one-sided. The quality score comes from those reasons by the same rule as every truth score here, so it starts at 0.50 and stays there until somebody argues it. It says nothing about whether the work\'s message is true; that is Most accurate.',
     'Because craft is real and worth knowing, and because keeping it apart from truth stops a well-made work from borrowing credibility for a claim it carries.',
     'method.html#formula'),
    ('works-entertaining', 'Most entertaining (a yardstick for best works)',
     'Works ranked by a measurement of how well they hold the people they reach, once somebody proposes one.',
     'Nothing on this site computes how entertaining a work is. A reader proposes a way to measure it on a work\'s own page, under Objective Criteria (for example, the share of people who finish it, or audience scores on a named site), with the latest reading and its source. Every work that carries such a reading is listed under this yardstick; the readings are put in order only when every one opens with a figure on the same yardstick in the same unit, and otherwise the works are listed by title. Until somebody proposes a measurement, this yardstick is named and left empty rather than filled with a guess.',
     'Because for a film, a novel or a podcast, holding an audience is much of what best means, and leaving it out would make the lists read as if only accuracy counts.',
     None),
    ('works-cited', 'Most cited here (a yardstick for best works)',
     'Works ranked by how many belief pages on this site cite them.',
     'A count of the belief pages that list the work under Media Resources, on either side. It is a count of where the work is used here, not of how good it is, and a work cited on three pages counts three.',
     'Because a work that bears on several beliefs is a good place to start reading, and because it shows which works the arguments here lean on most.',
     None),
    ('works-proposed', 'Yardsticks readers propose (for best works)',
     'Any other measure of a great work that a reader has proposed on a work\'s page, with the works that carry a reading for it.',
     'A yardstick is filed on a work\'s own page, under Objective Criteria, as a measurement people who disagree would accept in advance, with how it is measured and the latest reading. The same yardstick proposed on two works is one yardstick, because the duplicate check sends the second to the page the first one made. Readings are put in order only when every one opens with a figure in the same unit; otherwise the works are listed by title.',
     'Because which yardstick should count is itself open to argument. A yardstick that cannot tell a great work from a poor one should lose to one that can, and the only way to find out is to let people propose them and read them.',
     None),
    ('votes', 'Votes vs the analysis',
     'Claims people have voted on, ranked by how far the share of votes saying it feels true sits from the truth score.',
     'A vote is one GitHub account saying a claim feels true or feels false, and only that account\'s latest vote counts. A thumb kept only in a reader\'s own browser is not counted. The share of the votes that say it feels true is compared with the claim\'s truth score, and the list is ordered by the size of the gap, widest first. A claim enters the list once three or more people have voted on it; fewer votes are shown on the claim\'s own page but rank nothing.',
     'Because a claim the analysis rates low that many people agree with, or the other way round, is where a reason is missing from the page. Either the people know something the tables do not, or the tables know something the people do not, and the next argument goes there. The votes themselves never move a score, because a claim nobody has argued is worth nothing however many people like it.',
     None),
    ('voted', 'Recently voted',
     'Every page anyone has voted on, the most recently voted first, with the count each way.',
     'A vote is one GitHub account saying a claim feels true or feels false, and only that account\'s latest vote counts. The list orders pages by the date of the newest vote on each, and shows how many votes each way the page has so far. It appears as soon as one person has voted; the Votes vs the analysis list waits for three.',
     'So that a vote is visible the day it is cast, on the home page and not only on the page it was cast on. The votes never move a score; they show where people stand, next to what the analysis says, and a page many people vote on is a page worth arguing.',
     None),
    ('topics', 'Topics',
     'Beliefs filed by subject, like a library shelf.',
     'Each belief is filed under one topic. A topic page places every belief on three scales: which way it points, how strongly it is worded, and how general or specific it is. Its metrics are counted from the same entries its tables show. Evidence Depth is how many findings are listed under the topic\'s beliefs, and how many of those name a source type. Controversy is the share of the topic\'s beliefs with scored weight on both sides; a reason nobody has argued yet carries no weight, so it does not count. The "Most argued" line at the top of the shelf orders topics by the reasons counted beneath their beliefs, at every level, the same count Most argued over uses; a topic and the topic above it are never both listed.',
     'So that two ways of saying the same thing land in the same place, and so a reader can see the whole range of positions on a subject at once.',
     None),
    ('wars', 'Wars of ideas',
     'Every war of ideas: one belief or claim, the Score it had on the day the war started, the Score it is compared with, and each side\'s Player strength.',
     f'A war starts at the Score its page has that day, and both sides start with a Player strength of {WARS.BASE:,}. Change is how far the Score has risen or fallen since, less what any change in how Scores are counted did to it, which is shown as Rule change. The side for the belief gains {WARS.PER_POINT} for every point of a rise and loses {WARS.PER_POINT} for every point of a fall. The side against it gets the opposite. Neither goes below {WARS.FLOOR}. Scores are compared at the two decimals a page shows, so a strength is a whole number. A war with a last day is fixed at the Score the page had on that day. Running wars come first, then ended ones, and within each the war with the largest Change, up or down, comes first.',
     'So that arguing a belief well can be played as a game. A strength moves only with what is filed on the page or beneath it, so a side that wants its strength to rise has to make its case where everyone can answer it. A game or a program reads each war as a file.',
     'method.html#wars'),
]
EXPLAIN_BY = {k: (t, w, h, y, m) for k, t, w, h, y, m in EXPLAIN}

def explain(key, words='What this means'):
    return f'<a class="wiki" href="lists.html#{key}">{esc(words)} &rarr;</a>'

# ------------------------------------------------------------------------------------------------ explanations go at the foot
# The owner's rule (December 2026): a page's title and headings say what each part of it is, the list or table comes
# first, and whatever explains it sits at the foot, short, with a link to the longer account. Nothing wraps in a
# narrow column with the rest of the page blank beside it: short notes sit side by side across the page.
def notes(items):
    """Short explanations side by side, as many to a line as fit, so no line of small text runs the width of the page
    and nothing is left blank beside one. Each item is (heading, html), or (heading, html, id) when a column heading
    links to it. Three to a line where four would leave one alone on the last line."""
    three = ' c3' if (len(items) % 3 == 0 or len(items) == 5) else ''
    def one(h, b, i=''):
        at = f' id="{i}"' if i else ''
        return f'<div class="note"{at}><h3>{esc(h)}</h3><p>{b}</p></div>'
    return f'<div class="notes{three}">' + ''.join(one(*x) for x in items) + '</div>'

def forecast_rows(c):
    """Every dated prediction as forecasting.py wants it: its page, the belief it is listed on, the day it falls due,
    how it is checked, what happened once that is recorded, and the day the record was filed."""
    tr, rows = PRED.tracker(c), []
    for part in ('soon', 'later', 'overdue', 'resolved'):
        for r in tr[part]:
            yes, no = OUTCOME.records(c, r['page']) if r['recorded'] else ([], [])
            days = sorted(str(d.get('added') or d.get('checked') or '')[:10] for d in yes + no)
            rows.append(dict(key=c.key[r['page']], text=c.standalone(r['page']), belief=c.key[r['belief']],
                             belief_text=strip_period(c.short(r['belief'], 90)), side=r['side'], due=r['due'],
                             how=PRED.said_once(r['deadline'], r['due']), outcome=r['outcome'], recorded=next((d for d in days if d), None)))
    return rows

def render_forecast(c, title):
    """Forecasting (forecasting.py): the open predictions with a percent to give each, the forecasts waiting for a result,
    the reader's record, and the book's ten steps beside what on this site does each. forecast.js fills the first three
    from data/forecasts.json and from forecasts that never leave the reader's browser, so nothing here is a table until
    there is something in it."""
    F = FORECAST
    o = [root_head(F.TITLE, [('Home', 'index.html'), (F.TITLE, '')], main_class='index')]
    o.append(f'<h1>{F.TITLE}</h1>' + deck('Say how likely each dated prediction is, change your mind as the arguments come in, and see how close you were.', jump='About this page'))
    o.append('<noscript><p class="take">Keeping a forecast here needs scripts turned on. Every prediction can be read without them, from '
             '<a href="predictions.html">Predictions</a>.</p></noscript>')
    o.append('<div id="forecast-app" hidden><p class="take" id="fc-note" role="status" hidden></p>')
    o.append('<section id="open"><h2><span>Open predictions</span></h2>'
             '<div class="filter"><label for="fc-find">Find a prediction</label><input id="fc-find" type="search" autocomplete="off"></div>'
             '<p class="src"><label><input type="checkbox" id="fc-mine"> Only the ones I have forecast</label></p><div id="fc-open"></div>'
             '<p class="blurb">My forecast is the chance, in percent, that the prediction happens by its day. The soonest first. <span id="fc-base"></span></p></section>')
    o.append('<section id="waiting" hidden><h2><span>Waiting for a result</span></h2><div id="fc-waiting"></div>'
             '<p class="blurb">The day has passed or a result is being weighed, so the forecast can no longer change. '
             '<a href="predictions.html">Record what happened</a>.</p></section>')
    o.append('<section id="record" hidden><h2><span>My record</span></h2><div id="fc-record"></div>'
             '<p class="blurb">A Brier score of 0 is a perfect forecast, 0.5 is what 50% scores whatever happens, and 2 is the worst. The furthest off first.</p></section>')
    o.append('<section id="keep"><h2><span>Keep my forecasts</span></h2><p class="acts"><button type="button" id="fc-save">Save to a file</button> '
             '<label class="file">Open a saved file <input type="file" id="fc-file" accept="application/json,.json"></label> '
             '<button type="button" id="fc-forget">Clear every forecast</button></p></section>')
    o.append('</div>')
    o.append('<section id="steps"><h2><span>The ten steps, and where each is done here</span></h2><table class="scored"><tbody>')
    for i, (step, here, links) in enumerate(F.STEPS, 1):
        go = ' · '.join(f'<a href="{esc(h)}"{LEAVES if h.startswith("https://") else ""}>{esc(t)}</a>' for h, t in links)
        o.append(f'<tr><td class="rk">{i}</td><td class="t"><strong>{esc(step)}</strong><div class="src">{here}</div><div class="src">{go}</div></td></tr>')
    o.append('</tbody></table></section>')
    case = (f'Whether forecasting is a good use of this site is argued, for and against, at <a href="p/{c.href(c.tabs[F.CASE])}">'
            f'{esc(strip_period(c.standalone(c.tabs[F.CASE])))}</a>.' if F.CASE in c.tabs else None)
    o.append(about_foot([
        ('Where the steps come from', f'They follow the ten steps that close {esc(F.BOOK)}, reworded here. '
                                      f'<a href="{esc(F.WORDING)}"{LEAVES}>The book&rsquo;s own wording</a>.'),
        ('How a forecast is scored', 'By the Brier score as the book gives it: the distance between the forecast and what happened, squared, and added over '
                                     'both answers. Saying 90% of something that happens scores 0.02, and of something that does not, 1.62.'),
        ('Which forecast counts', 'The last one made on or before the day the prediction fell due, and before the day its result was recorded here.'),
        ('Where they are kept', 'In this browser, on this device, and nowhere else, so a forecast is combined with nobody else&rsquo;s. Save them to a file to keep them longer or move them.'),
        ('Kept apart', 'A forecast changes no score on this site, and a truth score is not a forecast: it says how the arguments and evidence filed so far weigh, '
                       'not how likely an event is.')] + ([('Why forecast here', case)] if case else []),
        [('predictions.html', 'Predictions'), ('method.html#outcome', 'How a record is weighed'), ('bets.html', 'Betting'), ('privacy.html', PRIVACY_TITLE)], heading='About this page'))
    o.append(stamp(c) + '<script src="forecast.js" defer></script>' + FOOT)
    return ''.join(o)

def goes(links):
    """The ways on from a page's foot, each a link to a longer account."""
    return '<p class="goes">' + ' · '.join(f'<a href="{h}">{esc(t)} &rarr;</a>' for h, t in links) + '</p>'

def about_foot(items, links=(), heading='About this list'):
    """The explanation of a page, at its foot: short notes side by side, then the ways on to the longer accounts."""
    return (f'<section class="about" id="about"><h2><span>{esc(heading)}</span></h2>' + notes(items)
            + (goes(list(links)) if links else '') + '</section>')

def about_list(key, more=(), links=(), heading='About this list'):
    """What a list page says about itself, at its foot: whatever a reader needs to read its columns, and links to the
    longer account on lists.html and to the rule on the method page. What the list shows is the line under its title,
    so it is not said again here."""
    t, w, h, y, m = EXPLAIN_BY[key]
    go = [(f'lists.html#{key}', 'How it is worked out, and why it is tracked')] + ([(m, 'The exact rule, with its numbers')] if m else [])
    return about_foot(list(more), go + list(links), heading)

def deck(text, jump='About this list'):
    """The one line under a list page's title: what the list is, and the way down to the notes at its foot. Everything
    longer than this line goes in those notes."""
    j = f' <a class="jump" href="#about">{esc(jump)} &darr;</a>' if jump else ''
    return f'<p class="deck">{esc(text)}{j}</p>'

# where each explained list is, so its explanation can lead back to it; a ranking shown only on the home page has no entry
LIST_PAGE = {'best': 'best.html', 'short': 'short.html#beliefs', 'shortreasons': 'short.html#reasons', 'argued': 'contested.html', 'moved': 'moved.html', 'clash': 'clash.html', 'onesided': 'onesided.html',
             'hardest': 'hardest.html', 'relied': 'relied.html', 'next': 'next.html', 'predictions': 'predictions.html',
             'compare': 'compare.html', 'scores': 'all.html', 'costs': 'costs.html', 'invest': 'invest.html', 'bets': 'bets.html',
             'resolve': 'resolve.html', 'motives': 'motives.html', 'gain': 'gain.html', 'factors': 'factors.html',
             'stake': 'interests.html', 'works': 'media.html', 'topics': 'topics.html', 'groups': 'groups.html', 'conflicts': 'conflicts.html',
             'wars': 'wars.html', 'should': 'should.html'}
# a list that is written only once it holds something: its explanation links it only then
LIST_IF = {'wars': lambda c: bool(wars_of(c)), 'should': lambda c: bool(getattr(c, 'issues', None))}

def render_lists(c, title):
    """One page that says, for every list and ranking on the site, what it shows, how it is worked out and why it is
    tracked. Every list, card and column heading that ranks something links here. The three answers sit side by
    side, so none of them runs the width of the page."""
    o = [root_head('What the lists mean', [('Home', 'index.html'), ('What the lists mean', '')], main_class='index')]
    o.append('<p class="kind">Idea Stock Exchange</p><h1>What the lists mean</h1>')
    o.append(deck('What each list shows, how it is worked out, and why it is tracked.', None))
    o.append('<ul class="toc">' + ''.join(f'<li><a href="#{k}">{esc(t)}</a></li>' for k, t, *_ in EXPLAIN) + '</ul>')
    for k, t, w, h, y, m in EXPLAIN:
        tech = f' <a href="{m}">The exact rule, with its numbers &rarr;</a>' if m else ''
        there = f'<a class="wiki" href="{LIST_PAGE[k]}">Open the list &rarr;</a>' if k in LIST_PAGE and LIST_IF.get(k, bool)(c) else ''
        o.append(f'<section id="{k}"><h2><span>{esc(t)}</span>{there}</h2><div class="explain"><p><strong>What it shows.</strong> {esc(w)}</p>'
                 f'<p><strong>How it is worked out.</strong> {esc(h)}{tech}</p><p><strong>Why it is tracked.</strong> {esc(y)}</p></div></section>')
    o.append(goes([('method.html', 'Method'), (RANKING_PAGE, RANKING_TITLE)]))
    o.append(stamp(c) + FOOT)
    return ''.join(o)

def card(title, blurb, body, more='', why=None):
    """One way into the site, as a box in the home page's flowing columns. No card spans the page, and every
    card that ranks something links to what its ranking means."""
    link = explain(why) if why else ''
    return f'<section class="card"><h2><span>{esc(title)}</span>{link}</h2>' + (f'<p class="blurb">{blurb}</p>' if blurb else '') + body + more + '</section>'

def mini(c, rows, head, value, why=None, prefix='p/', what='Claim', note=None):
    """A ranked list narrow enough for a card: rank, claim, one number, the number's heading linking to what it
    means. Anything longer than a number goes on a line under the claim, never in the number column, where it
    would squeeze the claim to a word a line."""
    if not rows: return '<p class="empty">Nothing ranks here yet.</p>'
    h = f'<a href="lists.html#{why}">{esc(head)}</a>' if why else esc(head)
    o = [f'<table class="scored mini"><thead><tr><th class="rk">#</th><th>{esc(what)}</th><th>{h}</th></tr></thead><tbody>']
    for i, pid in enumerate(rows, 1):
        under = f'<div class="src">{note(pid)}</div>' if note else ''
        o.append(f'<tr><td class="rk">{i}</td><td class="t"><a href="{prefix}{c.href(pid)}">{esc(c.standalone(pid))}</a>{draft_mark(c, pid)}{under}</td><td class="sc">{value(pid)}</td></tr>')
    return ''.join(o) + '</tbody></table>'

HARDEST = {'Values conflict': 0, 'Mixed dispute': 1, 'Linkage dispute': 2, 'Factual dispute': 3}

def hardest(c):
    """Beliefs ordered by how hard the disagreement is to settle: a values conflict first, because no reading
    settles it; a mixed dispute next; then one over whether the facts bear on the belief; a factual one last,
    because a measurement can. Ties go to the belief with more argued on it."""
    bs = [b for b in c.beliefs if c.stats(b).get('dispute') in HARDEST]
    return sorted(bs, key=lambda b: (HARDEST[c.stats(b)['dispute']], -c.stats(b)['nrows'], c.standalone(b)))

# Beliefs come first among the hits, each hit says what kind of page it is (and that a belief is a draft), and
# a reader without scripts is told where the full list is instead of being left with a box that does nothing.
SEARCH = ("<form class=\"find\" role=\"search\" onsubmit=\"return false\"><label for=\"q\" class=\"vh\">Search</label>"
          "<input id=\"q\" type=\"search\" autocomplete=\"off\" placeholder=\"Type a few words\"></form>"
          "<noscript><p class=\"u\">The search box needs scripts. <a href=\"all.html\">Every page is on the Scores list</a>, "
          "a hundred to a screen, beliefs first and the best scored of each kind first.</p></noscript><p id=\"nhits\" class=\"u\" aria-live=\"polite\"></p><ol id=\"hits\" class=\"hits\"></ol>"
          "<script>(function(){var q=document.getElementById('q'),out=document.getElementById('hits'),n=document.getElementById('nhits'),rows=null,"
          "KIND=" + json.dumps(KINDNAME) + ";"
          "function show(){var w=q.value.toLowerCase().split(/\\s+/).filter(Boolean);out.innerHTML='';n.textContent='';if(!w.length||!rows)return;"
          "var hit=rows.filter(function(r){var t=(r.standalone||r.text||'').toLowerCase();return w.every(function(x){return t.indexOf(x)>=0})});"
          "hit.sort(function(a,b){return (a.kind!=='belief')-(b.kind!=='belief')});"
          "n.textContent=hit.length?(hit.length>8?hit.length+' pages match; the first 8, beliefs first.':''):'No page matches all of those words. If no belief here says it, you can propose one below.';"
          "hit.slice(0,8).forEach(function(r){var li=document.createElement('li'),a=document.createElement('a'),k=document.createElement('span');a.href=r.page;"
          "a.textContent=r.standalone||r.text;k.className='tk';k.textContent=' '+(KIND[r.kind]||r.kind)+(r.draft?', draft':'');"
          "li.appendChild(a);li.appendChild(k);out.appendChild(li)})}"
          "q.addEventListener('input',function(){if(rows)return show();fetch('data/scores_index.json').then(function(x){return x.json()})"
          ".then(function(d){var back={};Object.keys(KIND).forEach(function(k){back[KIND[k]]=k});"
          "rows=d.pages.map(function(r){var k=d.files[r[0]][1];return {page:'p/'+r[2]+'.html',standalone:r[1],kind:back[k]||k,draft:!!r[3]}});show()})})})()</script>")

# CSS columns fill top to bottom and cannot move a card once placed, so a tall card leaves the column beside
# it half empty. This lays the cards out again, each into whichever column is shortest, and leaves the CSS
# columns as they are for a reader without scripts.
MASONRY = ("<script>(function(){var g=document.querySelector('.cards');if(!g)return;var cards=[].slice.call(g.children),cols=[];"
           "function lay(){var n=Math.max(1,Math.floor((g.clientWidth+18)/338));if(n===cols.length)return;cols=[];g.innerHTML='';g.className='cards js';"
           "for(var i=0;i<n;i++){var d=document.createElement('div');d.className='col';g.appendChild(d);cols.push(d)}"
           "if(n===1){cards.forEach(function(c){cols[0].appendChild(c)});return}"
           "cards.forEach(function(c){var s=cols[0];cols.forEach(function(d){if(d.offsetHeight<s.offsetHeight)s=d});s.appendChild(c)})}"
           "lay();window.addEventListener('resize',lay)})()</script>")


def so_far(c):
    """How far along the beliefs are, in a short sentence for the foot of the home page and a full one for the page
    that explains the site. Neither counts them: the owner (December 2026) found lines that count what a site holds
    worthless, so the sentence says what comes first and what a draft is instead."""
    done = [b for b in c.beliefs if c.complete(b)]
    if done and len(done) < len(c.beliefs):
        head = 'Beliefs worked all the way through come first in every list'
        return (head + '; the rest are drafts, each marked.',
                'Beliefs worked all the way through (reasons both ways, evidence, yardsticks, predictions, costs and interests) come '
                'first in every list. The rest are drafts.')
    whole = ('Every belief here is worked all the way through: reasons both ways, evidence, yardsticks, predictions, costs and interests.'
             if done else 'Every belief here is still a draft, each marked and saying what it still needs.')
    return whole, whole


def faq(c):
    """The questions a reader asks, each answered in a sentence or three and linked to the longer account. Every answer
    is a short form of something a list page, lists.html or the method page says at length."""
    bar = ', '.join(n for n, _ in PUBLISH.CORE_BAR)
    return [
        ('What is the Score on each page?',
         'The one number a page leads with. On a belief or a claim it counts every reason from the day it is posted, each weighed by how well '
         'it holds up, and evidence weighs more. Select the Score on any page and it opens the rule, worked through with that page&rsquo;s own numbers. '
         '<a href="method.html#score">The Score, and the rule behind it</a>.'),
        ('How is the truth score different from the Score?',
         'The truth score counts a reason only once something stands behind it, an argument on its page or a source its page names, and it is '
         'the number a page passes up to every page that uses it as a reason. The Score counts a reason from the start. '
         '<a href="compare.html">Where counting every reason and the truth score disagree</a>.'),
        ('What are logical validity and verification?',
         'Logical validity is the argument-based score: the reasons to agree weighed against the reasons to disagree. Verification is the '
         'test-based score: the source a claim rests on, its findings and its predictions. The truth score is their average, each weighted '
         'by how much stands behind it, so it always lies between them. Both are on <a href="all.html">Scores</a>, with the total after them.'),
        ('Why do so many pages read 0.50?',
         'A claim starts at 0.50 when no source is recorded for it and nobody has argued it. It means not settled yet, not half true. '
         '<a href="method.html#starts">Where a page starts</a>.'),
        ('What does a grey number mean?', 'A starting value. Nobody has argued it or tested it yet.'),
        ('How do I read a belief page?',
         'Each heading on a belief page links to the part of the guide about that section, in the order the page shows them. '
         f'<a href="{GUIDE.PAGE}">How to read a belief page</a>.'),
        ('What does &ldquo;draft&rdquo; mean beside a belief?',
         f'The belief is published but does not yet have every part of a complete page: {esc(bar)}. Complete beliefs come first in every '
         'list, and a draft says what it still needs. Nothing is deleted for being unfinished.'),
        ('Do votes change a score?',
         'No. ' + VOTE_NOTE + ' A wide gap between the two shows where a reason is missing from the page.'),
        ('Can I work out what follows from my own beliefs?',
         'Yes. Answer the arguments under a belief, say what you value, and see what they add up to and why. Your answers stay in your own '
         f'browser and change nothing on the site. <a href="{PERSONAL.PAGE}">{PERSONAL.TITLE}</a>.'),
        ('Can I practise forecasting here?',
         'Yes. Say how likely each dated prediction is, change the number as arguments and evidence come in, and see how close you were once '
         f'what happened is recorded. Your forecasts stay in your own browser. <a href="{FORECAST.PAGE}">{FORECAST.TITLE}</a>.'),
        ('Is the money real?',
         'No. It is play money: nothing can be paid in or taken out, and no amount invested or bet moves a score. '
         '<a href="invest.html">Investing</a> · <a href="bets.html">Betting</a>.'),
        ('How do I vote?',
         VOTE_HOW + ' It stays in your browser until you choose to have it counted for everyone, which takes a free GitHub account. '
         '<a href="reading.html#votes">What a vote says</a>.'),
        ('How do I add a reason or a finding?',
         'Every page has a link under each of its tables that opens a form. Submitting opens a filled-in issue on GitHub, so it takes a free account '
         f'(<a href="{SIGNUP}" rel="nofollow">sign up</a>). <a href="vocab.html">What a post can be</a> · <a href="outline.html">Reason Outline</a>.'),
        ('How do I propose a belief that is not here?',
         'With <a href="index.html#add-belief">Propose a belief</a>, on the home page, the <a href="topics.html">topics</a> list and every topic '
         'page. Write one sentence somebody could agree or disagree with. It opens a filled-in issue on GitHub, as a reason does.'),
        ('What if what I post is already here?',
         'A check runs for a claim that already says the same thing. If there is one, your post counts as a vote for it, not as a second copy, '
         'and anything new in it, such as another source, waits for the maintainer to add. '
         '<a href="grouping.html#duplicates">How the check works</a>.'),
        ('What happens to what I post?',
         'A vote sent to GitHub counts at once. A reason, a finding or anything else is checked against the claims already here, then waits until the '
         f'maintainer merges it, and nothing you leave out is deleted. <a href="{GUIDE.PAGE}#take-part">How to take part</a>.'),
        ('I build another tool for mapping arguments. Where do I start?',
         'One page answers the questions builders ask of every tool, lines their terms up with this site&rsquo;s and lists every file a '
         f'program can read. <a href="{BUILDERS.PAGE}">{BUILDERS.TITLE}</a> · <a href="similar.html">{SIMILAR_TITLE}</a>.'),
        ('Who decides what is true?',
         'Nobody types in a verdict. Every number is worked out from the reasons and the evidence on the pages, by rules anyone can read. '
         '<a href="method.html">Method</a>.'),
        ('Who wrote the pages?',
         'Most were drafted with AI tools under the maintainer&rsquo;s direction and checked against the sources they cite.'),
    ] + ([('How do I reach the person who runs this site?',
           f'<a href="u/{user_slug(c.maintainer)}.html">{esc(c.users[c.maintainer].get("name") or c.maintainer)}</a> built the site and maintains it. '
           f'The link opens a page of public accounts to write to. You can also <a href="{NEW_ISSUE}" rel="nofollow">ask on GitHub</a>, where everyone can read the answer.')]
         if getattr(c, 'maintainer', None) else []) + [
        ('Can I check the numbers myself?',
         'Yes. The tables behind every page are free to download, and every page names the revision it was built from. '
         '<a href="method.html#data">The tables behind every page</a>.'),
    ] + ([('Does advertising change a score?',
           f'No. An advertiser buys {ad_space(ads_of(c))} and nothing else: no advertisement moves a score, the order of a list or what a '
           f'page says. <a href="privacy.html">{PRIVACY_TITLE}</a>.')] if ADS.on(ads_of(c)) else [])

def site_map(c):
    """Where everything is: every page at the top level of the site, in the groups a reader would look under."""
    groups = [
        ('Start', [('index.html', 'Home'), ('topics.html', 'Topics'), ('best.html', 'Highest scoring beliefs'),
                   ('short.html', 'Short and strong')]),
        ('Lists of every belief', list(VIEWS) + list(RESOLVE_PARTS)),
        ('More lists', ([('should.html', SHOULD_TITLE)] if getattr(c, 'issues', None) else []) + [('contested.html', 'Most argued over'), ('moved.html', MOVED_TITLE), ('hardest.html', 'Hardest to resolve'), ('clash.html', CLASH_TITLE), ('onesided.html', ONESIDED_TITLE), ('relied.html', 'Most relied on'),
                        ('next.html', 'What to argue next'), ('predictions.html', 'Predictions'),
                        ('compare.html', 'Where counting every reason and the truth score disagree'), ('interests.html', 'Who has a stake'),
                        ('groups.html', 'Groups'), ('conflicts.html', 'Conflicts'),
                        ('media.html', 'Best books, studies and reports')] + ([('wars.html', WARS_TITLE)] if wars_of(c) else [])),
        ('Taking part', [(PERSONAL.PAGE, PERSONAL.TITLE), (FORECAST.PAGE, FORECAST.TITLE)] + ([(SIGNIN.PAGE, SIGNIN.TITLE)] if SIGNIN.on(ACCT) else []) + [('contributors.html', 'Contributors'), ('vocab.html', 'What a post can be'), ('outline.html', 'Reason Outline'),
                         ('types.html', 'What each kind of claim has to show'), (GOALS.PAGE, GOALS.TITLE), ('questions.html', QUESTIONS_TITLE), ('tasks.html', TASKS_TITLE)]),
        ('How it works', [(GUIDE.PAGE, 'How to read a belief page'), ('lists.html', 'What the lists mean'), (RANKING_PAGE, RANKING_TITLE), ('method.html', 'Method'),
                          ('grouping.html', 'How claims are grouped and placed'), ('method.html#data', 'The tables behind every page'),
                          ('api.html', API_TITLE), (BUILDERS.PAGE, BUILDERS.TITLE), ('privacy.html', PRIVACY_TITLE), ('similar.html', SIMILAR_TITLE)]
                         + ([(f't/{c.topic_href(FOUNDATIONS)}', c.topics[FOUNDATIONS]['name'])] if FOUNDATIONS in c.topics else [])),
    ]
    return ''.join(f'<h3>{esc(g)}</h3><ul class="links">' + ''.join(f'<li><a href="{h}">{esc(t)}</a></li>' for h, t in links) + '</ul>'
                   for g, links in groups)

# The standing list of what is left to build (the owner, December 2026: "Lets have a list of 'remaining development
# tasks'", kept where a session with spare capacity can always find work). One file, tasks.csv beside this module, in
# the order the work is planned; its last column says where a session starts and is not shown on the page.
TASKS_TITLE = 'Remaining development tasks'
TASK_COLS = ('task', 'why', 'needs', 'size', 'state', 'start')
TASK_STATES = ('started', 'not started', 'waiting on the owner')
TASK_SIZES = ('small', 'medium', 'large')

def read_tasks(path=None):
    import csv
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tasks.csv')
    if not os.path.exists(path): return []
    with open(path, newline='', encoding='utf-8') as fh: rows = list(csv.DictReader(fh))
    for i, r in enumerate(rows, 2):
        if tuple(r) != TASK_COLS: raise ValueError(f'tasks.csv has columns {tuple(r)}, not {TASK_COLS}')
        if not (r['task'] or '').strip() or not (r['why'] or '').strip(): raise ValueError(f'tasks.csv line {i} has no task or no reason for it')
        if r['state'] not in TASK_STATES: raise ValueError(f'tasks.csv line {i}: state {r["state"]!r} is not one of {TASK_STATES}')
        if r['size'] not in TASK_SIZES: raise ValueError(f'tasks.csv line {i}: size {r["size"]!r} is not one of {TASK_SIZES}')
        r['goals'] = GOALS.of(r['task'])
    return rows

def goal_links(keys, page=''):
    """Goals by name, each a link to its part of the goals page."""
    return ' · '.join(f'<a href="{page}#{k}">{esc(GOALS.NAME[k])}</a>' for k in keys)

def render_tasks(c, title):
    """The list of remaining development tasks, in the order planned: what is to be built, why a visitor would notice,
    what it waits on, how large it is and whether it has been started."""
    o = [root_head(TASKS_TITLE, [('Home', 'index.html'), (TASKS_TITLE, '')], main_class='index')]
    o.append(f'<h1>{TASKS_TITLE}</h1>' + deck('What is left to build on this site, in the order it is planned.'))
    rows = read_tasks()
    o.append('<section><table class="scored"><thead><tr><th class="rk">#</th><th>Task</th><th>Needs</th><th>Size</th><th>State</th></tr></thead><tbody>')
    for i, r in enumerate(rows, 1):
        goal = f'<div class="src">Goal: {goal_links(r["goals"], GOALS.PAGE)}</div>' if r['goals'] else ''
        o.append(f'<tr><td class="rk">{i}</td><td class="t">{esc(r["task"])}<div class="src">{esc(r["why"])}</div>{goal}</td>'
                 f'<td>{esc(r["needs"])}</td><td>{esc(r["size"])}</td><td>{esc(r["state"])}</td></tr>')
    o.append('</tbody></table>' + ('' if rows else '<p class="empty">Nothing is listed.</p>') + '</section>')
    o.append(about_foot([
        ('Task', 'What is to be built, with what a visitor sees today on the line under it, then the goal it serves where it serves one.'),
        ('Needs', 'What the task waits on. A reader run is several readers checking each other across many pages, which uses a large '
                  'share of a week&rsquo;s allowance. The owner&rsquo;s answer is a question only the owner can settle.'),
        ('Size', 'Small is an hour or two of one working session, medium is a whole session and large is several.'),
        ('How the list is kept', 'A session that finishes a task takes it off the list, and a session that finds new work adds it. '
                                 'The list is one file in the site&rsquo;s repository, so every change to it is on record.')],
        [(GOALS.PAGE, GOALS.TITLE), ('questions.html', QUESTIONS_TITLE), ('about.html#map', 'Where everything is'),
         (f'{REPO}/blob/master/tools/static-site/tasks.csv', 'The list as a file, with where each task starts')]))
    o.append(stamp(c, help=False) + FOOT)
    return ''.join(o)


# Questions about how the site should score, for anybody to answer (the owner, December 2026: "make a list of questions for
# someone else about things that need input"). One file, questions.csv beside this module, in the order they are asked.
QUESTIONS_TITLE = 'Open questions'
QUESTION_COLS = ('question', 'why', 'known', 'choices')

def read_questions(path=None):
    """questions.csv as rows. A line with an empty cell, or one that does not ask anything, stops the build."""
    import csv
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'questions.csv')
    if not os.path.exists(path): return []
    with open(path, newline='', encoding='utf-8-sig') as fh: rows = list(csv.DictReader(fh))
    for i, r in enumerate(rows, 2):
        if tuple(r) != QUESTION_COLS: raise ValueError(f'questions.csv has columns {tuple(r)}, not {QUESTION_COLS}')
        if not all((r[k] or '').strip() for k in QUESTION_COLS): raise ValueError(f'questions.csv line {i} has an empty cell')
        if not r['question'].endswith('?'): raise ValueError(f'questions.csv line {i} is not a question')
    return rows

def render_questions(c, title):
    """The questions about scoring that need somebody else's answer: each with why it matters, what is known and the
    answers it could have, and a link that opens a GitHub form headed with the question."""
    o = [root_head(QUESTIONS_TITLE, [('Home', 'index.html'), (QUESTIONS_TITLE, '')], main_class='index')]
    o.append(f'<h1>{QUESTIONS_TITLE}</h1>' + deck('Questions about how beliefs should be scored that need an answer from somebody else.'))
    rows = read_questions()
    o.append('<section><table class="scored"><thead><tr><th class="rk">#</th><th>Question</th></tr></thead><tbody>')
    for i, r in enumerate(rows, 1):
        href = f'{NEW_ISSUE}?' + _q([('title', 'Answer: ' + r['question'])])
        o.append(f'<tr><td class="rk">{i}</td><td class="t">{esc(r["question"])}<div class="src">{esc(r["why"])}</div>'
                 f'<div class="src"><b>What is known:</b> {esc(r["known"])}</div><div class="src"><b>Answers it could have:</b> {esc(r["choices"])}</div>'
                 f'<div class="acts"><a class="argue" href="{esc(href)}"{LEAVES}>Answer this question</a></div></td></tr>')
    o.append('</tbody></table></section>')
    o.append(about_foot([
        ('How an answer is judged', 'The best answer is the rule most likely to show what a belief is really worth, by steps anybody can follow. It weighs the '
                                    'evidence for and against, and the arguments that the evidence is valid, relevant and important. Where no evidence '
                                    'can be had, it weighs the arguments alone.'),
        ('How to answer', 'Each link opens a form on GitHub headed with the question, which needs a free account. Say which answer you would choose and why, '
                          'or give one that is not listed.'),
        ('What happens next', 'A new rule is shown beside the one in use, on every belief, before either is chosen. How Scores are counted changes only on the 1st of a month.')],
        [('method.html#kinds-of-number', 'Which numbers are shares and which have no ceiling'), ('compare.html', 'Where counting every reason and the truth score disagree'),
         (GOALS.PAGE, GOALS.TITLE), ('tasks.html', TASKS_TITLE)]))
    o.append(stamp(c, help=False) + FOOT)
    return ''.join(o)


def builders_href(c, h):
    """An address builders.py names: the repository, the foundations topic, the uses sub-topic and the maintainer's page
    are looked up, and one this build does not have is None, so the link is left off instead of going nowhere."""
    if h == '{repo}': return REPO
    if h == '{foundations}': return f't/{c.topic_href(FOUNDATIONS)}' if FOUNDATIONS in c.topics else None
    if h == '{uses}': return f't/{c.topic_href("uses-idea-stock-exchange")}' if 'uses-idea-stock-exchange' in c.topics else None
    if h == '{maintainer}':
        m = getattr(c, 'maintainer', None)
        return f'u/{user_slug(m)}.html' if m else None
    return h

def render_builders(c, title):
    """For people who build other tools for mapping arguments (builders.py): the questions the Collaborative Reasoning
    Tech community's table of projects asks of every tool, answered for this site; that community's shared terms beside
    this site's names for them; every file a program can read; and the interests that community's members mark their own
    against, each with whether it is built here. Who marked what is theirs and is never shown."""
    B = BUILDERS
    def links(pairs):
        got = [(builders_href(c, h), t) for h, t in pairs]
        return ' · '.join(f'<a href="{esc(h)}"{LEAVES if h.startswith("https://") else ""}>{esc(t)}</a>' for h, t in got if h)
    o = [root_head(B.TITLE, [('Home', 'index.html'), (B.TITLE, '')], main_class='index')]
    o.append(f'<h1>{B.TITLE}</h1>' + deck('What this site shares with other tools for mapping arguments, in the words their builders use.', jump='About this page'))
    o.append('<section id="questions"><h2><span>The questions asked of every tool</span></h2><table class="scored"><tbody>')
    for asked, head, answer, more in B.QUESTIONS:
        go = links(more)
        o.append(f'<tr><td class="t"><strong>{esc(head)}</strong><div class="src">{answer}</div>'
                 + (f'<div class="src">{go}</div>' if go else '') + '</td></tr>')
    o.append('</tbody></table></section>')
    o.append('<section id="terms"><h2><span>Their terms and this site&rsquo;s</span></h2><table class="scored" data-stack="off"><thead><tr>'
             '<th>Their term</th><th>Here</th><th>Same meaning</th></tr></thead><tbody>')
    for theirs, here, same, note, href in B.TERMS:
        o.append(f'<tr><td>{esc(theirs)}</td><td class="t"><a href="{esc(href)}">{here}</a><div class="src">{note}</div></td>'
                 f'<td>{esc(same)}</td></tr>')
    o.append('</tbody></table></section>')
    listed = {r['name']: r['address'] for r in read_similar()}
    o.append('<section id="words"><h2><span>Other tools&rsquo; words and this site&rsquo;s</span></h2><table class="scored" data-stack="off"><thead><tr>'
             '<th>Their word</th><th>Here</th><th>Same meaning</th></tr></thead><tbody>')
    for who, theirs, here, same, note, href in B.WORDS:
        o.append(f'<tr><td>{esc(theirs)}<div class="src"><a href="{esc(listed[who])}"{LEAVES}>{esc(who)}</a></div></td>'
                 f'<td class="t"><a href="{esc(href)}">{here}</a><div class="src">{note}</div></td><td>{esc(same)}</td></tr>')
    o.append('</tbody></table></section>')
    o.append('<section id="projects"><h2><span>Working together</span></h2><table class="scored" data-stack="off"><thead><tr>'
             '<th>Project</th><th>What works today, and what is next</th></tr></thead><tbody>')
    for who, today, left in B.PROJECTS:
        o.append(f'<tr><td><a href="{esc(listed[who])}"{LEAVES}>{esc(who)}</a></td>'
                 f'<td class="t">{today}<div class="src"><span class="lab">Next</span> {left}</div></td></tr>')
    o.append('</tbody></table></section>')
    o.append('<section id="files"><h2><span>What a program can read</span></h2><table class="scored"><tbody>')
    for address, holds in B.FILES:
        o.append(f'<tr><td class="t"><code>{esc(address)}</code><div class="src">{holds}</div></td></tr>')
    o.append('</tbody></table></section>')
    o.append('<section id="interests"><h2><span>Their interests and what is built here</span></h2><table class="scored" data-stack="off"><thead><tr>'
             '<th>Their interest</th><th>Their heading</th><th>Built</th></tr></thead><tbody>')
    for group, theirs, standing, note, href in B.INTERESTS:
        at = builders_href(c, href)
        more = f' <a href="{esc(at)}">{esc(B.NAMES[href.partition("#")[0]])}</a>' if at else ''
        o.append(f'<tr><td class="t"><strong>{esc(theirs)}</strong><div class="src">{note}{more}</div></td><td>{esc(group)}</td>'
                 f'<td>{esc(standing)}</td></tr>')
    o.append('</tbody></table></section>')
    o.append(about_foot([
        ('Where the questions come from', f'The <a href="{esc(B.SOURCE)}"{LEAVES}>{esc(B.SOURCE_NAME)}</a> table kept by the Collaborative '
                                          'Reasoning Tech community asks them of every tool it lists, the terms are the ones that community shares, '
                                          'and the interests are the ones its members mark their own against. '
                                          f'All three were read on {esc(B.READ)}.'),
        ('Where the other words come from', 'Each word was read in the project&rsquo;s own pages, documents or published code on '
                                            f'{esc(B.READ_WORDS)}, and each project may have changed it since.'),
        ('Bringing a debate in', 'A debate from another tool comes in as a Reason Outline: one line a claim, a plus or a minus for the side, '
                                 'pushed in under the claim it answers. Each line is checked against the claims already here.'),
        ('Taking a debate out', 'Every address under What a program can read is a plain file, open to any program on any site. In an address, {key} is '
                                'the last part of a page&rsquo;s address.'),
        ('The same claim on another site', 'A page whose claim also stands on another argument site names the address there among its numbers: '
                                           'Brought in from, where the person who wrote the claim there carried the words over, and Also argued on, '
                                           'where the page there makes the same claim. Link the same claim on another site, under Add to this page on any belief or claim, '
                                           'opens the form that says so, and somebody reads the claim there before the page names it. Nothing on the other site is '
                                           'fetched, shown or scored.', 'elsewhere')],
        [(GOALS.PAGE, GOALS.TITLE), ('outline.html', 'Reason Outline'), ('vocab.html', 'What a post can be'), ('api.html', API_TITLE),
         ('similar.html', SIMILAR_TITLE), ('about.html#map', 'Where everything is')], heading='About this page'))
    o.append(stamp(c, help=False) + FOOT)
    return ''.join(o)


def goals_href(c, h):
    """An address goals.py names, as (address, the words that name it, or None to use goals.py's own). A topic or a belief
    this build does not hold is None, so the link is left off instead of going nowhere."""
    if h.startswith('{topic:'):
        k = h[len('{topic:'):-1]
        return (f't/{c.topic_href(k)}', c.topics[k]['name']) if k in c.topics else None
    if h.startswith('p/'):
        pid = c.tabs.get(h[2:])
        return (f'p/{c.href(pid)}', c.standalone(pid)) if pid is not None and pid in c.specs else None
    return (h, None)

def render_goals(c, title):
    """What the site is being built to do (goals.py): the goals in the owner's words with whether each is built, then
    one part of the page for each goal, saying what is built, where it is on the site, what a program reads to use that
    part alone, the code that holds its rule, where the case for it is argued, which other parts it depends on and what
    is left to build (the lines of tasks.csv that goals.LEFT ties to it). A line with nothing in it is left off."""
    G = GOALS
    def links(pairs):
        got = [(goals_href(c, h), t) for h, t in pairs]
        return ' · '.join(f'<a href="{esc(at[0])}">{esc(at[1] or t)}</a>' for at, t in got if at)
    def code(path):
        kind = 'tree' if path.endswith('/') else 'blob'
        return f'<a href="{REPO}/{kind}/master/{esc(path.rstrip("/"))}"{LEAVES}><code>{esc(path.rstrip("/").rpartition("/")[2])}</code></a>'
    left = {}
    for r in read_tasks():
        for k in r['goals']: left.setdefault(k, []).append(r)
    o = [root_head(G.TITLE, [('Home', 'index.html'), (G.TITLE, '')], main_class='index')]
    o.append(f'<h1>{G.TITLE}</h1>' + deck('The goals the maintainer has set down here so far, and how far along each one is.',
                                          jump='About this page'))
    o.append('<section id="goals"><table class="scored"><thead><tr><th class="rk">#</th><th>Goal</th><th>Built</th></tr></thead><tbody>')
    for i, g in enumerate(G.GOALS, 1):
        o.append(f'<tr><td class="rk">{i}</td><td class="t"><a href="#{g["key"]}">{esc(g["name"])}</a><div class="src">{g["goal"]}</div></td>'
                 f'<td>{esc(g["standing"])}</td></tr>')
    o.append('</tbody></table></section>')
    for g in G.GOALS:
        lines = [
            (f'Built: {g["standing"]}', g['built']),
            ('On the site', links([w for w in g['where'] if w[0] != 'should.html' or getattr(c, 'issues', None)])),
            ('What a program reads', '<br>'.join(f'<code>{esc(a)}</code> {holds}' for a, holds in g['reads'])),
            ('The code', ' · '.join(code(p) for p in g['code'])),
            ('Where it is argued', links((h, '') for h in g['argued'])),
            ('Depends on', goal_links(g['uses'])),
            ('Left to build', '<br>'.join(esc(r['task']) for r in left.get(g['key'], [])))]
        o.append(f'<section id="{g["key"]}"><h2><span>{esc(g["name"])}</span></h2><table class="scored"><tbody>'
                 + ''.join(f'<tr><td class="t"><strong>{esc(label)}</strong><div class="src">{body}</div></td></tr>' for label, body in lines if body)
                 + '</tbody></table></section>')
    o.append(about_foot([
        ('Whose goals these are', 'The maintainer set them in December 2026, and each is given in the maintainer&rsquo;s own words. They are some of the '
                                  'maintainer&rsquo;s goals and not all of them, and more will be added here.'),
        ('Built', 'Yes means the part works on the site today. In part means some of it does, and the line beside it says what does not. '
                  'No means none of it is built. None of the three says whether the goal is a good one: that is argued as beliefs, on the '
                  'pages under Where it is argued.'),
        ('A part on its own', 'Each part hands its numbers on as plain files, open to any program on any site, so a builder can take one '
                              'part and leave the rest. Depends on names the parts it takes its numbers from, or will once it is built. In an '
                              'address, {key} is the last part of a page&rsquo;s address.'),
        ('Working with other tools', f'The parts are meant to work, in time, with the tools other members of the {esc(G.COMMUNITY)} community '
                                     f'build. <a href="{esc(G.CHANNEL)}"{LEAVES}>A channel on the community&rsquo;s Discord</a> opens for a '
                                     f'member who is signed in, and <a href="{esc(G.INVITE)}"{LEAVES}>the invitation</a> is open to anyone.')],
        [(RANKING_PAGE, RANKING_TITLE), ('tasks.html', TASKS_TITLE), (BUILDERS.PAGE, BUILDERS.TITLE), ('api.html', API_TITLE), ('similar.html', SIMILAR_TITLE),
         ('about.html#map', 'Where everything is')], heading='About this page'))
    o.append(stamp(c, help=False) + FOOT)
    return ''.join(o)


# Every algorithm and process by which a better idea ends up higher and a worse one lower (the owner, December 2026: "I
# would like one complete list somewhere of all the the algorithms or processes we use to promote good ideas and punish
# bad ideas"). One file, algorithms.csv beside this module, a line a measure, those not used and why among them. Its
# last column says where in the repository the rule or the design is, for whoever checks the line, and is not shown.
RANKING_TITLE = 'Algorithms that promote good ideas and demote bad ones'
RANKING_PAGE = 'algorithms.html'
RANKING_COLS = ('part', 'name', 'also', 'looks', 'raises', 'lowers', 'used', 'moves', 'note', 'address', 'source')
RANKING_PARTS = (('reasons', 'Reasons and logic'), ('evidence', 'Evidence and tests'), ('bearing', 'Linkage, importance and repetition'),
                 ('premises', 'Assumptions and connected beliefs'), ('stability', 'Stability and confidence'),
                 ('laws', 'Laws, books and other works'), ('interests', 'Interests, costs and benefits'), ('popularity', 'Popularity and attention'),
                 ('effort', 'Contributions and effort'), ('people', 'Who contributed'), ('games', 'Markets and games'),
                 ('checks', 'Checks and corrections'), ('order', 'What is shown first'))
RANKING_USED = {'scores': 'Yes, in scores', 'site': 'Yes, not in scores', 'app': 'In the app only', 'design': 'Not built',
                'replaced': 'Replaced', 'refused': 'No, by choice'}

def read_algorithms(path=None):
    """algorithms.csv as rows, in the file's order. A line that could not be shown as it should be stops the build: a
    part or a state the page does not have, no name, nothing said about what it looks at, neither a rise nor a fall, no
    note on a measure that is not used, or a name listed twice."""
    import csv
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'algorithms.csv')
    if not os.path.exists(path): return []
    with open(path, newline='', encoding='utf-8-sig') as fh: rows = list(csv.DictReader(fh))
    parts, seen = {k for k, _ in RANKING_PARTS}, set()
    for i, r in enumerate(rows, 2):
        if tuple(r) != RANKING_COLS: raise ValueError(f'algorithms.csv has columns {tuple(r)}, not {RANKING_COLS}')
        for k in RANKING_COLS: r[k] = (r[k] or '').strip()
        at = f'algorithms.csv line {i}'
        if r['part'] not in parts: raise ValueError(f'{at}: part {r["part"]!r} is not one of {sorted(parts)}')
        if r['used'] not in RANKING_USED: raise ValueError(f'{at}: used {r["used"]!r} is not one of {sorted(RANKING_USED)}')
        if not r['name'] or not r['looks'] or not r['source']: raise ValueError(f'{at} has no name, nothing it looks at or no source')
        if not (r['raises'] or r['lowers']): raise ValueError(f'{at} says neither what raises an idea nor what lowers it')
        if r['used'] == 'scores' and not r['moves']: raise ValueError(f'{at} is used in scores and names none')
        if r['used'] != 'scores' and r['moves']: raise ValueError(f'{at} names a score and is not used in one')
        if r['used'] not in ('scores', 'site') and not r['note']: raise ValueError(f'{at} is not used on the site and says nothing about why')
        if r['name'].lower() in seen: raise ValueError(f'{at}: {r["name"]!r} is listed twice')
        seen.add(r['name'].lower())
    return rows

def render_algorithms(c, title):
    """Every algorithm and process on one page, in parts: what each looks at, what raises an idea under it and what
    lowers one, the number it moves, and whether it is used on this site today."""
    rows = read_algorithms()
    o = [root_head(RANKING_TITLE, [('Home', 'index.html'), (RANKING_TITLE, '')], main_class='index')]
    o.append(f'<h1>{RANKING_TITLE}</h1>' + deck('What each one looks at, and whether it is used on this site today. Open a line for what raises an idea and what lowers one.',
                                               jump='About this list'))
    listed = [(k, t, [r for r in rows if r['part'] == k]) for k, t in RANKING_PARTS]
    o.append('<ul class="toc">' + ''.join(f'<li><a href="#{k}">{esc(t)}</a></li>' for k, t, rs in listed if rs) + '</ul>')
    for k, t, rs in listed:
        if not rs: continue
        o.append(f'<section id="{k}"><h2><span>{esc(t)}</span></h2><table class="scored" data-stack="off"><thead><tr><th>Algorithm</th><th>Used</th></tr></thead><tbody>')
        for r in rs:
            name = f'<a href="{esc(r["address"])}">{esc(r["name"])}</a>' if r['address'] else esc(r['name'])
            more = [f'<div><span class="lab">{lab}</span> {esc(r[f])}</div>' for f, lab in
                    (('raises', 'Raises an idea'), ('lowers', 'Lowers an idea'), ('moves', 'Changes'), ('also', 'Also called')) if r[f]]
            if r['note']: more.append(f'<div>{esc(r["note"])}</div>')
            o.append(f'<tr><td class="t"><strong>{name}</strong>'
                     f'<details class="how"><summary>{esc(r["looks"])}</summary>{"".join(more)}</details></td><td>{RANKING_USED[r["used"]]}</td></tr>')
        o.append('</tbody></table></section>')
    o.append(about_foot([
        ('Used', 'Yes, in scores means it changes a number an idea is scored by, and opening the line names the number. Yes, not in scores means it '
                 'decides what is shown, in what order, what is let in or what is corrected, and changes no score. In the app only means it runs '
                 'in an app that is not published. Not built means it has only been described. No, by choice means it was turned down.'),
        ('Votes, visits and money', 'A vote says what feels true, and neither a vote nor money moves a score here. Visits and time on a page are not '
                                    'counted at all, because this site is plain files with nothing behind them that records a visitor.'),
        ('Whether a rule is a good one', 'That is not said here. The reasons for and against the way this site scores ideas are argued as beliefs, like any other claim.'),
        ('Something missing', 'A measure that belongs here and is not listed can be added to the file the list is read from.')],
        [('lists.html', 'What the lists mean'), ('method.html', 'Method'), (GOALS.PAGE, GOALS.TITLE), ('tasks.html', TASKS_TITLE)]
        + ([(f't/{c.topic_href(FOUNDATIONS)}', c.topics[FOUNDATIONS]['name'])] if FOUNDATIONS in c.topics else [])
        + [(f'{REPO}/blob/master/tools/static-site/algorithms.csv', 'The list as a file, with where each rule is')]))
    o.append(stamp(c, help=False) + FOOT)
    return ''.join(o)


# Other attempts to map and score arguments, and what this site took its ideas from (the owner, December 2026: "a public
# page of all the similar efforts and inspirations", his own earlier videos among them: "These are all sort of cringe
# but need to be listed"). One file, similar.csv beside this module, a line a listing: which part of the page it sits
# in, its name, who made it, a year, its address and at most one sentence. Being listed says nothing for or against it.
SIMILAR_TITLE = 'Similar efforts and inspirations'
SIMILAR_COLS = ('part', 'name', 'by', 'year', 'address', 'what')
SIMILAR_PARTS = (('inspiration', 'Inspirations'), ('earlier', 'Earlier attempts at the Idea Stock Exchange'),
                 ('talk', 'Talks and interviews'), ('effort', 'Similar efforts'), ('person', 'People'),
                 ('community', 'Communities'))

def read_similar(path=None):
    """similar.csv as rows, in the file's order. A line that could not be shown as it should be stops the build: a part
    the page does not have, no name, an address that is not https, a year that is not one, or more than one sentence."""
    import csv
    from urllib.parse import urlsplit
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'similar.csv')
    if not os.path.exists(path): return []
    with open(path, newline='', encoding='utf-8-sig') as fh: rows = list(csv.DictReader(fh))
    parts, seen = {k for k, _ in SIMILAR_PARTS}, set()
    for i, r in enumerate(rows, 2):
        if tuple(r) != SIMILAR_COLS: raise ValueError(f'similar.csv has columns {tuple(r)}, not {SIMILAR_COLS}')
        for k in SIMILAR_COLS: r[k] = (r[k] or '').strip()
        if r['part'] not in parts: raise ValueError(f'similar.csv line {i}: part {r["part"]!r} is not one of {sorted(parts)}')
        if not r['name']: raise ValueError(f'similar.csv line {i} has no name')
        a = r['address']
        try: u = urlsplit(a)
        except ValueError: u = None
        if not u or u.scheme != 'https' or not u.hostname or re.search(r'[\s"<>\\^`{|}]', a) or u.username or u.password:
            raise ValueError(f'similar.csv line {i}: the address is not a plain https address')
        if a in seen: raise ValueError(f'similar.csv line {i}: the address is listed twice')
        seen.add(a)
        if r['year'] and not re.fullmatch(r'(19|20)\d\d', r['year']): raise ValueError(f'similar.csv line {i}: the year is not a year')
        w = r['what']
        if w and (len(w) > 220 or not w.endswith('.') or re.search(r'[.!?]\s+[A-Z]', w) or re.search(r'[\u2013\u2014]', w)):
            raise ValueError(f'similar.csv line {i}: what it is must be one sentence of at most 220 characters, with no long dash')
    return rows

def render_similar(c, title):
    """Other attempts to map and score arguments, what this site took ideas from, and its own earlier attempts: one
    table for each part of the list that has a line, in the file's order."""
    o = [root_head(SIMILAR_TITLE, [('Home', 'index.html'), (SIMILAR_TITLE, '')], main_class='index')]
    o.append(f'<h1>{SIMILAR_TITLE}</h1>' + deck('Other attempts to map and score arguments, and what this site grew out of.'))
    rows = read_similar()
    for part, head in SIMILAR_PARTS:
        mine = [r for r in rows if r['part'] == part]
        if not mine: continue
        o.append(f'<section id="{part}"><h2><span>{esc(head)}</span></h2><table class="scored"><tbody>')
        for r in mine:
            who = ', '.join(x for x in (r['by'], r['year']) if x)
            under = ' '.join(x for x in (who + '.' if who else '', r['what']) if x)
            o.append(f'<tr><td class="t"><a href="{esc(r["address"])}"{LEAVES}>{esc(r["name"])}</a>'
                     + (f'<div class="src">{esc(under)}</div>' if under else '') + '</td></tr>')
        o.append('</tbody></table></section>')
    o.append(about_foot([
        ('What is listed', 'A project, a book, a talk, a person or a community that tries to map or score arguments, or that this site '
                           'took an idea from. Being listed says nothing for or against it, and every link leaves this site.'),
        ('The line under a name', 'Who made it and the year, where a source gave them, then at most one sentence on what it is, in its '
                                  'makers&rsquo; own words where they are quoted.'),
        ('How the list is kept', 'The list is one file in the site&rsquo;s repository, a line for each listing, so every change to it '
                                 'is on record.')],
        [('about.html#map', 'Where everything is'),
         (f'{REPO}/blob/master/tools/static-site/similar.csv', 'The list as a file')]))
    o.append(stamp(c, help=False) + FOOT)
    return ''.join(o)


def render_about(c, title):
    """The side page every list links to from its foot: what the site is in three short paragraphs, the questions a
    reader asks with short answers, and where everything is. The questions and the map sit side by side."""
    o = [root_head('What this site is', [('Home', 'index.html'), ('What this site is', '')], main_class='index')]
    o.append('<p class="kind">Idea Stock Exchange</p><h1>What this site is</h1>')
    o.append(notes([
        ('One page for each belief', 'Most political fights repeat the same few points forever, and nobody keeps score. Here each belief gets one '
                                     'page, with every reason for it and against it and the evidence under each reason. Saying a thing twice does '
                                     'not count it twice. Only a better argument or better evidence moves a score.'),
        ('How far along it is', so_far(c)[1]),
        ('Open to anyone', 'Anyone can take part, on any page.')]))
    o.append('<div class="two"><section id="faq"><h2><span>Questions and answers</span></h2>'
             + ''.join(f'<div class="qa"><h3>{q}</h3><p>{a}</p></div>' for q, a in faq(c)) + '</section>')
    o.append('<section id="map" class="map"><h2><span>Where everything is</span></h2>' + site_map(c) + '</section></div>')
    o.append(stamp(c, help=False) + FOOT)
    return ''.join(o)


PRIVACY_TITLE = ADS.PRIVACY

def ads_of(c):
    """The advertising this build runs (ads.py), read once. Nothing that scores a page reads it."""
    if '_ads' not in c.__dict__: c._ads = ADS.read()
    return c._ads

def google_pages(cfg):
    """Whether any page carries Google's advertising: a publisher id is filed and at least one page is named."""
    return bool(cfg['client'] and cfg['pages'])

def ad_space(cfg):
    """Where an advertiser's space is, in the site's own words: beside a page while every advertisement is one this
    site places, and on a page once Google's script runs anywhere, because it can then place its own."""
    return 'space on a page' if google_pages(cfg) else 'space beside a page'

def ad_notes(cfg):
    """The two notes on the privacy page that say what an advertiser gets and where advertising is shown. What a
    build can promise depends on who places the advertisement. This site places at most one to a page, after the
    content. Google's script runs only on the pages the file names (ads.google_on), and on those, with Auto ads on in
    the AdSense account, it places advertisements by that account's settings, inside the content included. So once a
    page is named the notes promise only what the build holds, and say who decides the rest."""
    moves = 'No advertisement moves a score, the order of a list or what a page says'
    rule = '<a href="method.html#score">How a score is worked out</a>.'
    own = 'beside the page where the screen is wide enough for both, and at its foot where it is not'
    space = ad_space(cfg)
    space = space[0].upper() + space[1:]
    if not google_pages(cfg):
        return [('What an advertiser gets', f'{space}, under a label that says it is advertising, and nothing else. {moves}, and none sits '
                                            f'inside a table or between two reasons. {rule}'),
                ('Where it is shown', f'One advertisement to a page: {own}.')]
    drawn = f'This site places at most one advertisement to a page: {own}. ' if cfg['slot'] or cfg['sponsors'] else ''
    return [('What an advertiser gets', f'{space} and nothing else. {moves}. {rule}'),
            ('Where it is shown', drawn + 'Google&rsquo;s script runs only on pages a person has read, and an entry added since may not have been read yet. There, '
                                  'this site&rsquo;s AdSense settings decide whether Google places advertisements of its own, which can be inside the content.')]

def render_account(c, title):
    """The page a signed-in reader's account lives on, and where anyone sees who voted in public on a claim or what one
    account made public. It is the same file for every reader: account.js fills it from the account service, so nothing
    of anybody's is written into the site."""
    o = [root_head(SIGNIN.TITLE, [('Home', 'index.html'), (SIGNIN.TITLE, '')], main_class='index')]
    o.append(f'<p class="kind">Idea Stock Exchange</p><h1>{SIGNIN.TITLE}</h1>')
    o.append(deck('Your votes, who sees each one, and everything kept for you.', ''))
    o.append('<div id="account-app" hidden></div>'
             '<noscript><p>An account needs scripts switched on. Without one, every page reads the same.</p></noscript>')
    o.append(about_foot([('What an account is for', 'A thumb or a rating kept in an account can be counted, where one kept in a browser is seen by nobody else. '
                          'You choose, for each one, whether it is public or private.'),
                         ('What a vote does', 'A vote says what you feel, and moves no score. What is popular and what is strong are tracked apart.')],
                        [(f'{GUIDE.PAGE}#votes', 'What a vote says'), ('privacy.html#accounts', 'What an account keeps')], 'About an account'))
    o.append(stamp(c) + FOOT.replace('</main>', f'<script src="{SIGNIN.SCRIPT}" defer></script></main>', 1))
    return ''.join(o)


def render_privacy(c, title):
    """What a visit to the site tells anyone, and how advertising is kept apart from the pages: one template of short
    notes, with the advertising notes saying what runs today and who places it (ad_notes). An ad network asks for
    this page before it approves a site, and once anything runs every page links it from its foot (ads.foot)."""
    cfg = ads_of(c)
    o = [root_head(PRIVACY_TITLE, [('Home', 'index.html'), (PRIVACY_TITLE, '')], main_class='index')]
    o.append(f'<p class="kind">Idea Stock Exchange</p><h1>{PRIVACY_TITLE}</h1>')
    o.append(deck('What a visit to this site tells anyone, and what an advertiser gets.', ''))
    runs = []
    google = []
    if google_pages(cfg):
        runs.append('Google AdSense serves advertising on some pages. Third-party vendors, including Google, use cookies to serve ads based on '
                    'your earlier visits to this site and to other sites. Google&rsquo;s advertising cookies let it and its partners serve ads '
                    'to you based on those visits.')
        # what Google's publisher policy asks a site to disclose, the two links it accepts for how Google uses the data,
        # and the list of other companies it asks a site to link (support.google.com/adsense/answer/1348695)
        google = [('What advertising collects', 'On a page that carries Google&rsquo;s advertising, third parties may place and read cookies in your browser, or '
                   'use web beacons or your IP address to collect information. '
                   '<a href="https://www.google.com/policies/privacy/partners/" rel="nofollow">How Google uses information from sites that use its services</a> · '
                   '<a href="https://business.safety.google/privacy/" rel="nofollow">Google&rsquo;s Business Data Responsibility site</a> · '
                   '<a href="https://support.google.com/adsense/answer/9012903" rel="nofollow">The other companies that may serve or measure these advertisements</a>.'),
                  ('Your choices', 'You can turn personalized advertising off in '
                   '<a href="https://www.google.com/settings/ads" rel="nofollow">Google&rsquo;s Ads Settings</a>, and for other vendors at '
                   '<a href="https://www.aboutads.info/choices/" rel="nofollow">aboutads.info</a>. In the European Economic Area, the United Kingdom and '
                   'Switzerland, the settings of this site&rsquo;s AdSense account decide how Google asks for your consent.')]
    if cfg['sponsors']:
        runs.append(('Some advertising here' if google else 'Advertising here') + ' is sold directly to the advertiser named under each '
                    'advertisement. It is plain words and one link, with no cookie and no tracking from this site.')
    runs = ' '.join(runs) or 'No advertising runs on this site today.'
    acct = SIGNIN.on(ACCT)
    # with accounts the site does keep something, for a reader who signs in and for nobody else
    cookies = 'Google&rsquo;s advertising does, and a browser keeps some of those under this site&rsquo;s address.'
    if acct:
        records = ('Nothing, unless you sign in. The pages are a set of files, and the site '
                   + ('keeps no counter of visits and sets no cookies itself. ' + cookies if google else 'sets no cookies and keeps no counter of visits.'))
    else:
        records = ('Nothing. The site is a set of files, with no accounts of its own, no cookies of its own and no counter of visits.' if not google else
                   'Nothing. The site is a set of files, with no accounts of its own and no counter of visits, and it sets no cookies itself. ' + cookies)
    o.append('<section>' + notes([
        ('What this site records', records + ' A thumb you click, or a number from 1 to 10 you choose, is kept in your own browser&rsquo;s storage and sent nowhere, unless you '
                                   + ('sign in, which keeps it in your account instead.' if acct else 'choose to have it counted on GitHub.')),
        ('My answers', f'What you answer on <a href="{PERSONAL.PAGE}">{PERSONAL.TITLE}</a> is kept by your own browser, on your own device. It is sent '
                       'nowhere and no score reads it. Clear every answer on that page removes it.'),
        ('My forecasts', f'What you forecast on <a href="{FORECAST.PAGE}">{FORECAST.TITLE}</a> is kept the same way: by your own browser, sent nowhere and read by '
                         'no score. Clear every forecast on that page removes it.'),
        ('Who serves the files', 'GitHub Pages serves every page and records each visitor&rsquo;s IP address for security, under '
                                 '<a href="https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement" rel="nofollow">'
                                 'GitHub&rsquo;s privacy statement</a>. The typefaces are loaded from Google Fonts, so a visit asks Google&rsquo;s servers for them.'),
        ('Prices on Polymarket', 'Show its price, beside a linked market, opens a card that comes from Polymarket, which then learns your IP address and '
                                 'may keep data in your browser. Nothing is asked of Polymarket until you press it.'),
        ('Taking part', ('Adding a reason or a bet' if acct else 'Adding a reason or a bet, or having a vote counted for everyone,') + ' opens an issue on GitHub under your GitHub account. What you add is public, with '
                        'your account name on it, and stays in the site&rsquo;s public history.'),
        ('What runs today', runs, 'ads')] + google + ad_notes(cfg) + (SIGNIN.privacy(ACCT) if acct else [])) + '</section>')
    o.append(stamp(c) + FOOT)
    return ''.join(o)


def render_reading(c, title):
    """How to read a belief page (reading.py): every explanation the belief page links to from its section headings."""
    return GUIDE.render(c, root_head, lambda c: stamp(c) + FOOT, MIN_VOTERS, SIGNIN.on(ACCT))


# What the home page leaves out by Score, in the words its foot uses. A belief is named apart from a claim page: the
# line once said only "a claim only while its Score is not below zero" above a card that listed a belief at -0.75,
# and a belief's own page calls it a kind of claim.
HOME_RULE = ('A claim page (such as a reason, a finding or a prediction filed under a belief) is on no card while its Score is below zero. '
             'A belief with a Score below zero is left off Short and strong beliefs and Highest scoring beliefs, and can be on the other cards.')

def home_rows(c, rows, n, bar=None):
    """The pages of a list that a home page card shows: the first n, in the list's own order, that clear the
    engagement bar, are not claims with more filed against them than for them, and pass the card's own bar if it
    has one."""
    return [p for p in engaged(c, rows) if not argued_down(c, p) and (bar is None or bar(c, p))][:n]


def render_index(c, title):
    """The home page: several ways in, each a card in flowing columns so a short card never leaves a gap, and
    none of them the whole page. Every card that ranks something links to what the ranking means; a ranking
    the site cannot compute is left off rather than faked. The cards come first: what the site is takes two sentences
    at the foot, with the rest on about.html."""
    o = [root_head(title, [('Home', '')], main_class='index')]
    ground = [p for p in c.specs if EV.prior(c.specs[p])['grounded']]
    o.append('<h1>Idea Stock Exchange</h1>')
    TOP = 3
    cards = []

    # A page is listed on the home page only when enough has been filed beneath it (the owner, December 2026: "any
    # page on the front page needs to have a high engagement score", of a five-word reason with nothing argued under
    # it that a card had shown because many beliefs rest on it). Each card keeps its own order and takes the first
    # pages of it that clear the bar in engagement.py; a card none of whose pages clears it is left off, and the full
    # list it links stays whole.
    # A claim with more filed against it than for it is on no card, whatever the card ranks by (home_rows).
    def add(rows, make, bar=None):
        rows = home_rows(c, rows, TOP, bar)
        if rows: cards.append(make(rows))

    shorts = short_beliefs(c)
    add(shorts, lambda rows: card('Short and strong beliefs', 'Readable in one breath and among the best argued here. Fewest words first; only beliefs from '
                  'the top quarter of the best-beliefs list, with more filed for them than against them and a source beneath them, qualify.',
                  mini(c, rows, 'Words', lambda p: str(words(c, p)), 'short', what='Belief',
                       note=lambda p: f'Score {score_text(c, p)}, truth score {f2(c.truth(p))}'),
                  see_all('short.html', len(shorts), 'short and strong beliefs'), 'short'))
    shortr = short_reasons(c)
    add(shortr, lambda rows: card('Short and strong reasons', 'Readable in one breath, with more filed for each than against it and a source beneath it. Fewest words first; only '
                      'reasons from the top quarter by Score qualify.',
                      mini(c, rows, 'Words', lambda p: str(words(c, p)), 'shortreasons', what='Reason',
                           note=lambda p: f'Score {score_text(c, p)}, truth score {f2(c.truth(p))}'),
                      see_all('short.html#reasons', len(shortr), 'short and strong reasons'), 'shortreasons'))
    search_at = len(cards)
    # a visitor who searched for a belief and did not find it is the one most likely to propose it, so the form is here
    cards.append(card('Search', '', SEARCH + add_form('', 'belief')))
    # one belief is several questions, and each has a list built for it: the same beliefs every time, different columns.
    # The question beside each link says what the list is, so the card needs no line of its own under its title.
    cards.append(card('Lists of every belief', '',
                      '<ul class="doors">' + ''.join(f'<li><a href="{h}"><strong>{esc(t)}</strong></a> {esc(VIEW_ASKS[h])}</li>' for h, t in VIEWS) + '</ul>'))
    # a group's own page and the conflicts its interests are at stake in were reachable only from the site map, so nobody
    # arriving at the home page found them (the owner, December 2026); they sit in the second row, not at the foot
    if getattr(c, 'issues', None):
        cards.append(card(SHOULD_TITLE, 'Kalshi and Polymarket take bets on what will happen. These pages argue what should, on the issues with the most money bet on them.',
                          should_card(c, len(c.issues)), see_all('should.html', None, 'arguments on both sides'), 'should'))
    if c.groups:
        cards.append(card('Groups', 'The interests that motivate each group of people, the stories it tells and the conclusions others reject. The best documented first.',
                          groups_card(c, TOP), see_all('groups.html', len(c.groups), 'group pages'), 'groups'))
        at_stake = conflicts_card(c, TOP)
        if at_stake:
            cards.append(card('Conflicts', 'Every group&rsquo;s interests in each conflict, side by side, so the interests at odds and the ones two '
                              'sides share can be read together. The conflicts that touch the most groups first.',
                              at_stake, see_all('conflicts.html', None, 'conflicts'), 'conflicts'))
    ranked = best_beliefs(c)
    add(ranked, lambda rows: card('Highest scoring beliefs', 'The highest Score first, and fully worked pages before drafts. The Score is everything filed '
                      'for the belief less everything filed against it, open ended, where 0 means balanced or not yet argued. The truth score under each '
                      'belief is 0 to 1, where 0.50 means the evidence so far has not moved it either way.',
                      mini(c, rows, 'Score', lambda p: score_text(c, p), 'best', what='Belief',
                           note=lambda p: f'truth score {f2(c.truth(p))}'), see_all('best.html', None, 'beliefs, ranked'), 'best'),
        # the card says highest, so a belief that is behind is off it even where too few others clear the engagement bar
        bar=lambda c, p: not behind(c, p))
    went = {b: (then, now, change) for b, _, then, now, change in moved_most(c)}
    if went:
        start, end = HISTORY.window(c.history_days, MOVED_DAYS)
        add(list(went), lambda rows: card(MOVED_TITLE, f'How far each belief&rsquo;s Score rose or fell between {start} and {end}, the furthest first.',
                          mini(c, rows, 'Change', lambda p: moved_change(c, p, went[p][2]), 'moved', what='Belief',
                               note=lambda p: f'Score from {sf(went[p][0])} to {sf(went[p][1])}'), see_all('moved.html', None, 'Scores that moved'), 'moved'))
    con, n = contested(c)
    volume = ''
    if con and ranked.index(con[0]) > 0:
        volume = (f' Counting reasons is not scoring them: the belief with the most reasons here is number {ranked.index(con[0]) + 1} '
                  f'of {len(ranked)} on the best-beliefs list.')
    add(con, lambda rows: card('Most argued over', 'The most reasons for and against, counted at every level beneath the belief.' + volume,
                      mini(c, rows, 'Reasons', lambda p: str(n[p]), 'argued', what='Belief'), see_all('contested.html', len(con), 'beliefs with a reason, by reasons argued'), 'argued'))
    hard = hardest(c)
    add(hard, lambda rows: card('Hardest to resolve', 'A disagreement over values first, because no measurement settles it; a factual one last, because one can.',
                      mini(c, rows, 'Kind of dispute', lambda p: esc(c.stats(p)['dispute']), 'hardest', what='Belief'),
                      f'<p class="more"><a href="hardest.html">{len(hard)} of {len(c.beliefs)} beliefs classified &rarr;</a></p>', 'hardest'))
    voted = disagreement(c)
    if voted:
        gap = {p: (share, g, n) for p, share, g, n in voted}
        add([p for p, *_ in voted], lambda rows: card('Votes vs the analysis', 'The share of votes saying a claim feels true against its truth score, widest gap first. ' + VOTE_NOTE,
                          mini(c, rows, 'Gap', lambda p: sf(gap[p][1]), 'votes', what='Belief or claim',
                               note=lambda p: f'{pct(gap[p][0])} of {gap[p][2]} vote{"" if gap[p][2] == 1 else "s"} say it feels true; truth {f2(c.truth(p))}'), '', 'votes'))
    recent_votes = recently_voted(c)
    if recent_votes:
        by = {p: (n, date) for p, n, date, _ in recent_votes}
        add([p for p, *_ in recent_votes], lambda rows: card('Recently voted', 'Newest vote first. ' + VOTE_NOTE,
                          mini(c, rows, 'Votes', lambda p: str(by[p][0]['agree'] + by[p][0]['disagree']), 'voted', what='Page',
                               note=lambda p: vote_count_words(by[p][0]) + (f', last on {esc(by[p][1])}' if by[p][1] else '')), '', 'voted'))
    relied_all =[r['page'] for r in c.rank.top(len(c.specs)) if c.kind(r['page']) != 'belief']
    add(relied_all, lambda rows: card('Most relied on', 'The claims the most of this site depends on. The nearest thing to "popular" that can be measured here: '
                      'nobody\'s votes or views are counted, so it says how much rests on a claim, not how many people like it. '
                      'Each number compares the claim with the average page: 3&times; means three times as much of the site rests on it.',
                      mini(c, rows, 'Relied on', lambda p: times_avg(c, c.rank.of(p)), 'relied'), see_all('relied.html', None, 'the claims most relied on'), 'relied'))
    queue = c.rank.work_queue(len(c.specs)); work = {r['page']: r['work'] for r in queue}
    add([r['page'] for r in queue], lambda rows: card('What to argue next', 'Where one more hour of work would move the most: how much rests on a claim, as a multiple of the average '
                      'page, times the share of its work still undone.',
                      mini(c, rows, 'Work value', lambda p: times_avg(c, work[p]), 'next'), see_all('next.html', len(c.rank.work_queue(40)), 'claims with the most work value'), 'next'))
    tr = PRED.tracker(c)
    due = tr['overdue'] + tr['soon']
    if due or tr['resolved'] or tr['later']:
        show = due or tr['later']
        add([r['page'] for r in show], lambda rows: card('Predictions', 'What the beliefs here said we would see, and when. Overdue first; recording what happened is one form.',
                          mini(c, rows, 'Due', lambda p: next((r['due'].isoformat() for r in show if r['page'] == p and r['due']), ''), 'predictions'),
                          f'<p class="more"><a href="predictions.html">{len(tr["overdue"])} overdue, {len(tr["soon"])} due soon, {len(tr["resolved"])} settled &rarr;</a></p>', 'predictions'))
    ints = sorted((p for p in c.specs if c.kind(p) == 'interest'), key=lambda q: -c.truth(q))
    named, generic = stake_groups(c)
    cards.append(card('Who has a stake', 'The people with something at stake, ranked by how many beliefs touch them; under each, their best argued interest.',
                      stake_table(c, named, TOP), see_all('interests.html', len(named), 'groups'), 'stake'))
    wkey, shown_works, works = home_works(c, TOP)
    best_until = 'Every work cited here counts as best until an argument on its own page shows otherwise. Best by what is a yardstick, and the yardstick is argued too; '
    tied = bool(wkey) and share_first(c, shown_works, wkey)
    if wkey and not tied:
        wname = MEASURE[wkey][1]
        which = ('how many beliefs cite each work, because none of these works has been argued above the rest on its own page yet' if wkey == 'cited' else
                 f'{esc(wname.lower())}, the first yardstick argued on a work&rsquo;s own page that tells these works apart')
        wblurb = f'{best_until}here, {which}. The full page ranks each kind under every yardstick.'
        wbody = works_table(c, shown_works, wkey, note=lambda p: work_note(c, p))
    else:
        wblurb = best_until + (f'these works share first place under {esc(MEASURE[wkey][1].lower())}, so they are listed by title.' if tied else
                               'none of these works has been argued above the rest on its own page yet, so they are listed by title.')
        if tied: shown_works = sorted(shown_works, key=lambda m: (c.standalone(m).lower(), m))
        wbody = (f'<table class="scored mini"><thead><tr><th>Work</th></tr></thead><tbody>'
                 + ''.join(f'<tr><td class="t"><a href="p/{c.href(p)}">{esc(c.standalone(p))}</a><div class="src">{work_note(c, p)}</div></td></tr>' for p in shown_works)
                 + '</tbody></table>')
    if shown_works: cards.append(card('Best books, studies and reports', wblurb, wbody, see_all('media.html', len(works), 'works, by kind and by yardstick'), 'works'))
    filed = [k for k in c.topics if c.topic_beliefs(k)]
    if len(filed) > 1:
        # second, next to Search: the shelf is the other way in that does not rank, and the tallest card, so
        # placing it early lets the shorter ranked lists settle around it
        cards.insert(search_at + 1, card('Topics', 'Beliefs filed by subject, like a library shelf; the busiest shelves first.', popular_topics(c) + directory(c),
                             '<p class="more"><a href="topics.html">Every topic &rarr;</a></p>', 'topics'))
    o.append('<div class="cards">' + ''.join(cards) + '</div>')
    o.append(MASONRY)
    # The plumbing stays off the cards: a reader comes for the arguments, and the tables and the method are one
    # line at the foot of the page for the reader who wants to check them.
    brief, _ = so_far(c)
    o.append(f'<p class="lede" id="about">Each belief gets one page, with every reason for it and against it and the evidence under each '
             f'reason. Only a better argument or better evidence moves a score. {brief} <a href="about.html">More &rarr;</a></p>')
    o.append('<p class="facts">A page is listed above only when its <a href="lists.html#engagement">Engagement</a> score is in the top '
             f'quarter of pages of its kind and at least {HOME_FLOOR}. {HOME_RULE} Every page is in the full lists. What the site is being built '
             f'to do is in <a href="{GOALS.PAGE}">{GOALS.TITLE}</a>, and what is left to build is in '
             f'<a href="tasks.html">{TASKS_TITLE}</a>.</p>')
    # the reasons for and against the site itself, and what it is for, are beliefs under one topic, scored like the rest
    meta = (f'<a href="t/{c.topic_href(FOUNDATIONS)}">{esc(c.topics[FOUNDATIONS]["name"])}</a> · ' if FOUNDATIONS in c.topics else '')
    o.append(f'<p class="under">{meta}<a href="{PERSONAL.PAGE}">{PERSONAL.TITLE}</a> · <a href="{FORECAST.PAGE}">{FORECAST.TITLE}</a> · <a href="contributors.html">Contributors</a> · <a href="vocab.html">What a post can be</a> · '
             '<a href="outline.html">Reason Outline</a> · <a href="method.html#data">The tables behind every page</a> · '
             f'<a href="{RANKING_PAGE}">{RANKING_TITLE}</a> · <a href="similar.html">{SIMILAR_TITLE}</a> · <a href="{BUILDERS.PAGE}">{BUILDERS.TITLE}</a></p>')
    o.append(stamp(c))
    o.append(contribute_script(''))
    o.append(FOOT)
    return ''.join(o)

# ------------------------------------------------------------------------------------------------ paging
# A list is shown a hundred at a time (the owner, December 2026: "bring in the top pages and have you push next to go
# to the next pages", after the Scores list grew to one 6 MB table a phone took twelve seconds to lay out). A list
# longer than that is cut into files: the first keeps the list's own name, so every link to it still works, and the
# rest follow as name-2.html and on. Previous and Next run through every file, so a reader without scripts still
# reaches every item, and the top of the ranking is always on the first screen. Tests set LIST_PER low to exercise
# the cut on a small set of tables, so it is read when a list is cut and never copied into a default argument.
LIST_PER = 100

def chain(groups, per=None):
    """A list cut into the files it is written to, in reading order. `groups` are the lists that follow one another
    (the kinds of page on the Scores list, or a page's one list), each a dict with `stem` (its first file is
    stem.html, its later files stem-2.html and on, so the address where a list opens never moves as it grows),
    `name` (what it is called where a reader is told which items a file holds), `rows`, and optionally `order` (how
    it is ranked, in words); any other key is copied onto each of its files. An empty group writes no file. Each
    entry: `file`, `group` (the group's place in `groups`), `name`, `order`, `n` (which file of the group) of `of`,
    `first` (the place of its first row in the group), `total` and `rows`."""
    per = per or LIST_PER
    out = []
    for g, grp in enumerate(groups):
        rows = list(grp['rows'])
        if not rows: continue
        cuts = [rows[j:j + per] for j in range(0, len(rows), per)]
        extra = {k: v for k, v in grp.items() if k not in ('stem', 'name', 'order', 'rows')}
        for n, part in enumerate(cuts, 1):
            out.append(dict(extra, file=f'{grp["stem"]}.html' if n == 1 else f'{grp["stem"]}-{n}.html', group=g,
                            name=grp['name'], order=grp.get('order', ''), n=n, of=len(cuts), first=(n - 1) * per + 1,
                            total=len(rows), rows=part))
    return out

def one_list(stem, name, order, rows):
    """A list of its own cut into files (chain), or one empty file under the list's name when it has nothing yet, so
    the page is written either way."""
    return chain([{'stem': stem, 'name': name, 'order': order, 'rows': list(rows)}]) or [
        {'file': f'{stem}.html', 'group': 0, 'name': name, 'order': order, 'n': 1, 'of': 1, 'first': 1, 'total': 0, 'rows': []}]

def pager(pages, i, label='Pages of this list'):
    """Where a reader is on a cut list and the ways on from there: which items this file holds, the files of this group
    by number, and Previous and Next, which run from the end of one group into the next, so Next alone reaches every
    item. A list that fits on one file has nothing to page through and gets no pager. Put one above the list and one
    under it (a second `label`, so the two landmarks have different names), where a reader finishes."""
    if len(pages) < 2: return ''
    pg = pages[i]
    last = pg['first'] + len(pg['rows']) - 1
    at = (f'<span class="at"><b>{esc(pg["name"])} {pg["first"]:,} to {last:,}</b> of {pg["total"]:,}'
          + (f', {esc(pg["order"])}' if pg['order'] else '') + '</span>')
    go = []
    if i:
        prev = pages[i - 1]
        go.append(f'<a rel="prev" href="{prev["file"]}">&larr; ' + ('Previous' if prev['group'] == pg['group'] else esc(prev['name'])) + '</a>')
    if pg['of'] > 1:
        start = i - (pg['n'] - 1)
        near = sorted({1, pg['of']} | {n for n in range(pg['n'] - 2, pg['n'] + 3) if 1 <= n <= pg['of']})
        for a, n in zip([0] + near, near):
            if n - a > 1: go.append('<span class="gap">&hellip;</span>')
            go.append(f'<strong aria-current="page">{n}</strong>' if n == pg['n']
                      else f'<a href="{pages[start + n - 1]["file"]}" aria-label="{esc(pg["name"])}, page {n}">{n}</a>')
    if i + 1 < len(pages):
        nxt = pages[i + 1]
        go.append(f'<a rel="next" href="{nxt["file"]}">' + ('Next' if nxt['group'] == pg['group'] else 'Next: ' + esc(nxt['name'])) + ' &rarr;</a>')
    return f'<nav class="pager" aria-label="{esc(label)}">{at}' + (f'<span class="go">{"".join(go)}</span>' if go else '') + '</nav>'

def list_title(pages, i, title, home=None):
    """What one file of a cut list is called, in its tab and its heading: the file the list opens on is the page it
    always was; a later one says which part of the list it holds (Betting: Predictions, page 3), because its trail ends
    at the file the list opens on and a heading that only repeated the trail would say nothing."""
    home = home or (pages[0]['file'] if pages else None)
    pg = pages[i] if pages else None
    if not pg or pg['file'] == home: return title
    return f'{title}: {pg["name"]}' + (f', page {pg["n"]}' if pg['of'] > 1 else '')

def list_head(pages, i, title, crumb, home=None):
    """The head of one file of a cut list (list_title); a later file's trail leads back to where the list opens."""
    home = home or (pages[0]['file'] if pages else None)
    named = list_title(pages, i, title, home)
    if named == title: return root_head(title, [('Home', 'index.html'), (crumb, '')], main_class='index')
    return root_head(named, [('Home', 'index.html'), (crumb, home), (named, '')], main_class='index')

def list_h1(pages, i, title, home=None):
    """The kind line and heading of one file of a cut list, named as its tab is (list_title)."""
    return f'<p class="kind">Idea Stock Exchange</p><h1>{esc(list_title(pages, i, title, home))}</h1>'

def list_home(here, homes):
    """The file a list opens on, for any file of it: bets-2.html belongs to bets.html, all-claim-3.html to all.html."""
    return next((h for h in homes if here == h or here.startswith(h[:-len('.html')] + '-')), here)

# ------------------------------------------------------------------------------------------------ the views
# The same beliefs, read for a different question each time. Every view is a list page of its own and carries this
# line, so a reader can move between them, and every number on one is a number the belief page prints (views.py).
VIEWS = [('all.html', 'Scores'), ('costs.html', 'Costs and benefits'), ('invest.html', 'Investing'),
         ('bets.html', 'Betting'), ('resolve.html', 'Conflict resolution')]
# the question each view answers: the home page's card asks it and the view's own page repeats it under its title
VIEW_ASKS = {'all.html': 'Is it true, and does that rest on argument or on testing?',
             'costs.html': 'What would acting on it most likely gain and cost?',
             'invest.html': 'What does a share in it cost today, and who has bought?',
             'bets.html': 'Which predictions come due, which Scores are bet on, and what is riding on them?',
             'resolve.html': 'Who wants what, and where could both sides gain?'}
RESOLVE_PARTS = [('motives.html', 'Interests'), ('gain.html', 'Mutual gain'), ('factors.html', 'Other factors')]

def view_nav(here, up=''):
    """The line that joins the views: plain links and no label in front of them. The page a reader is on is named
    and not linked; a part of the conflict view also shows, on a second line, the three parts that view is read in."""
    parts = dict(RESOLVE_PARTS) | {'resolve.html': 'Conflict resolution'}
    # a later file of a view's list (bets-2.html, all-claim.html) is still that view, and its name leads back to where it opens
    home = list_home(here, [h for h, _ in VIEWS] + list(parts))
    top = 'resolve.html' if home in parts else home
    def item(h, t):
        if h == here: return f'<strong>{esc(t)}</strong>'
        return f'<a href="{up}{h}"{" class=%son%s" % (chr(34), chr(34)) if h in (top, home) else ""}>{esc(t)}</a>'
    o = '<p class="views">' + ' · '.join(item(h, t) for h, t in VIEWS) + '</p>'
    if home in parts:
        o += '<p class="views">' + ' · '.join(item(h, t) for h, t in RESOLVE_PARTS) + '</p>'
    return o

GREY_KEY = 'A grey number is a starting point nothing stands behind yet.'

def grey(v, real, fmt=f2):
    """A number with something behind it, or its starting point in grey when nothing stands behind it yet. The key is
    printed once where grey numbers appear, not on each one: a list page carries thousands of them."""
    return fmt(v) if real else f'<span class="g">{fmt(v)}</span>'

def rest_list(c, rest, what, anchor=''):
    """The beliefs a view has nothing for yet, named rather than left off: each is a page waiting for its first
    row, and the link goes to the form that takes it."""
    if not rest: return ''
    items = ''.join(f'<li><a href="p/{c.href(b)}{anchor}">{esc(c.standalone(b))}</a>{draft_mark(c, b)}</li>'
                    for b in sorted(rest, key=lambda b: c.standalone(b).lower()))
    return (f'<details class="rest"><summary>{len(rest)} belief{"s" if len(rest) != 1 else ""} {what}</summary>'
            f'<ol class="sibs">{items}</ol></details>')

def play(v):
    """An amount of play money. Whole numbers print whole; a price keeps its cents."""
    if v is None: return ''
    return f'{v:,.0f}' if abs(v - round(v)) < 0.005 else f'{v:,.2f}'

# The Scores list is a hundred pages to a screen, so the box above it cannot search what is on the screen: it reads
# data/scores_index.json (every page's words and where it sits on the list) the first time a word is typed, finds
# the matches, and fetches only the pages of the list those sit on, so a match is shown exactly as the list shows
# it and nothing is drawn twice. A script writes the box, so a reader without scripts sees the list and its Next
# links and no box that does nothing. It searches the claim's own words, not the lines that say where it is used.
FIND = r"""<script>(function(){
var t=document.getElementById('all');if(!t||!window.fetch||!window.DOMParser)return;
var sec=t.parentNode,body=t.tBodies[0],mine=[].slice.call(body.rows),navs=[].slice.call(sec.querySelectorAll('nav.pager'));
var w=document.createElement('p');w.className='filter';
w.innerHTML='<label for="q">Find a page</label><input id="q" type="search" autocomplete="off" placeholder="type any words from a claim"><label for="qk" hidden>Kind</label><select id="qk" hidden></select><span id="qn" role="status"></span>';
sec.insertBefore(w,sec.firstChild);
var more=document.createElement('p');more.className='filter';more.hidden=true;more.innerHTML='<button type="button">Show @PER@ more</button>';
sec.insertBefore(more,t.nextSibling);
var q=document.getElementById('q'),k=document.getElementById('qk'),kl=k.previousSibling,n=document.getElementById('qn');
var PER=@PER@,idx=null,low=[],at=[],getting=null,got={},seq=0,shown=PER,timer=0,want=null;
got[t.getAttribute('data-file')]=Promise.resolve(mine);
function num(x){return x.toLocaleString('en-US')}
function tidy(s){return s.replace(/\s+/g,' ').trim()}
function kindOf(i){return idx.files[idx.pages[i][0]][1]}
function index(){return getting||(getting=fetch('data/scores_index.json').then(function(r){if(!r.ok)throw new Error(r.status);return r.json()}).then(function(d){
var seen={};d.pages.forEach(function(r){low.push(r[1].toLowerCase());seen[r[0]]=seen[r[0]]===undefined?0:seen[r[0]]+1;at.push(seen[r[0]])});idx=d}))}
function listed(f){var name=idx.files[f][0];return got[name]||(got[name]=fetch(name).then(function(r){if(!r.ok)throw new Error(r.status);return r.text()}).then(function(s){
var x=new DOMParser().parseFromString(s,'text/html').getElementById('all');return x?[].slice.call(x.tBodies[0].rows):[]}))}
function put(rows){while(body.firstChild)body.removeChild(body.firstChild);var f=document.createDocumentFragment();rows.forEach(function(r){f.appendChild(r)});body.appendChild(f);fit(rows)}
/* a column with nothing in it on any line shown is not shown (filled, in the builder); the lines a search brings in come from lists that hide different ones */
function fit(rows){if(!rows.length)return;var top=[].slice.call(t.tHead.rows[0].cells),sub=[].slice.call(t.tHead.rows[1].cells),has=[],at=0;
[].forEach.call(rows[0].cells,function(x,i){has[i]=rows.some(function(r){return r.cells[i]&&tidy(r.cells[i].textContent)})});
rows.forEach(function(r){[].forEach.call(r.cells,function(x,i){x.hidden=!has[i]})});
top.forEach(function(h){if(h.rowSpan>1){h.hidden=!has[at++];return}
var n=0;sub.forEach(function(s){s.hidden=!has[at++];n+=!s.hidden});h.hidden=!n;if(n)h.colSpan=n})}
function keep(words,kind){var u=[];if(words)u.push('q='+encodeURIComponent(words));if(kind)u.push('kind='+encodeURIComponent(kind));
try{history.replaceState(null,'',location.pathname+(u.length?'?'+u.join('&'):''))}catch(e){}}
function option(v,label){var o=document.createElement('option');o.value=v;o.textContent=label;k.appendChild(o)}
function fail(my){return function(){if(my!==seq)return;n.textContent='The search could not load. Every page is still on these lists, @PER@ at a time.'}}
function run(){
var typed=q.value,words=typed.toLowerCase().split(/\s+/).filter(Boolean),my=++seq;
if(!words.length){put(mine);navs.forEach(function(x){x.hidden=false});k.hidden=kl.hidden=more.hidden=true;k.value='';n.textContent='';keep('','');return}
n.textContent='Searching every page…';
index().then(function(){
if(my!==seq)return;
var match=[],per={},i,j,ok;
for(i=0;i<low.length;i++){ok=true;for(j=0;j<words.length;j++)if(low[i].indexOf(words[j])<0){ok=false;break}
if(ok){match.push(i);per[kindOf(i)]=(per[kindOf(i)]||0)+1}}
var kind=want!==null?want:k.value;want=null;if(kind&&!per[kind])kind='';
var hits=kind?match.filter(function(x){return kindOf(x)===kind}):match,take=hits.slice(0,shown),need=[];
k.innerHTML='';option('','every kind ('+num(match.length)+')');
idx.kinds.forEach(function(x){if(per[x[0]])option(x[0],x[1]+' ('+num(per[x[0]])+')')});k.value=kind;k.hidden=kl.hidden=!match.length;
take.forEach(function(x){var f=idx.pages[x][0];if(need.indexOf(f)<0)need.push(f)});
return Promise.all(need.map(listed)).then(function(lists){
if(my!==seq)return;
var out=[];take.forEach(function(x){var r=lists[need.indexOf(idx.pages[x][0])][at[x]],a=r&&r.cells[1]&&r.cells[1].querySelector('a');
if(a&&tidy(a.textContent)===tidy(idx.pages[x][1]))out.push(document.importNode(r,true))});
put(out);navs.forEach(function(x){x.hidden=true});more.hidden=hits.length<=shown;
if(!hits.length)n.innerHTML='No page matches all of those words. <a href="index.html#add-belief">Propose a belief</a>';else n.textContent=hits.length>out.length?num(hits.length)+' pages match. The first '+num(out.length)+' are shown.':hits.length===1?'1 page matches.':num(hits.length)+' pages match.';
keep(tidy(typed),kind)})}).catch(fail(my))}
q.addEventListener('input',function(){shown=PER;clearTimeout(timer);timer=setTimeout(run,160)});
k.addEventListener('change',function(){shown=PER;run()});
more.firstChild.addEventListener('click',function(){shown+=PER;run()});
var asked=/[?&]q=([^&]*)/.exec(location.search),of=/[?&]kind=([^&]*)/.exec(location.search);
if(asked){try{q.value=decodeURIComponent(asked[1].replace(/\+/g,' '));want=of?decodeURIComponent(of[1].replace(/\+/g,' ')):'';run()}catch(e){}}
})();</script>"""

def find_script():
    """The search box above the Scores list, for the list as it is cut now."""
    return FIND.replace('@PER@', str(LIST_PER))

SUPPORTS_SHOWN = 3

def uses_under(c, uses, parent):
    """The lines under a claim on the Scores list: each page that uses it, what it is used as there, and its linkage and
    importance there. Both belong to the use and not to the claim, so they are shown once for each page that uses it."""
    out = []
    for u in uses[:SUPPORTS_SHOWN]:
        out.append(f'<div class="src">Used on <a href="p/{c.href(u["page"])}">{esc(strip_period(c.standalone(u["page"])))}</a> as a {esc(u["role"])} · '
                   f'linkage {grey(u["link"], u["link_page"])} · importance {grey(u["imp"], u["imp_page"])}</div>')
    if len(uses) > SUPPORTS_SHOWN:
        n = len(uses) - SUPPORTS_SHOWN
        out.append(f'<div class="src">and {n} more use{"s" if n != 1 else ""}, listed on its own page</div>')
    if not uses and is_page(parent):
        out.append(f'<div class="src">Filed under <a href="p/{c.href(parent)}">{esc(strip_period(c.standalone(parent)))}</a></div>')
    return ''.join(out)

def part_shares(tp):
    """How the truth score splits between its two parts, in words for the line that gives all three."""
    wa, wv = tp['w_validity'], tp['w_verification']
    if wa + wv <= 0: return 'evenly, with nothing behind either yet'
    return f'{f2(wa)} to {f2(wv)} by what stands behind each'


def part_cell(tp, part, behind):
    """One part of a truth score for the Scores list: the number, grey while nothing stands behind it, and its weight in
    the total on a small line under it, so a reader can see the Total follow from the two parts."""
    if tp[part] is None: return ''
    return f'{grey(tp[part], tp[behind])}<small class="wt">weight {f2(tp["w_" + part])}</small>'


def score_notes():
    """What each column of the Scores list means, one or two sentences each, for the foot of that page: (heading, words,
    id). The longer account is on lists.html and the rules are on the method page."""
    return [
        ('Score', 'The number each page leads with. For a belief or a claim it is what everything filed for it weighs less what '
                  'everything against it weighs, so it is signed and has no ceiling, and 0 means nothing is filed or the sides balance. <a href="method.html#score">Which rule scores which kind of page</a>.', 'n-score'),
        ('Truth', 'What a page passes up to every page that uses it as a reason, from 0 to 1. It counts a reason only once something '
                  'stands behind it, an argument on its page or a source its page names, so 0.50 means nothing has moved it yet. '
                  'Its two parts come first and the Total last. <a href="method.html#formula">The rule</a>.', 'n-truth'),
        ('Logical validity', 'The argument-based score: the reasons to agree weighed against the reasons to disagree. It reads no '
                             'higher than the weakest premise the claim depends on.', 'n-validity'),
        ('Verification', 'The test-based score: the source the claim rests on, its findings and its predictions.', 'n-verification'),
        ('Total', 'The truth score: the average of logical validity and verification, each counted by the weight under it, so it '
                  'always lies between the two. A part with weight 0 moves nothing. A linkage, importance or interest page has '
                  'reasons and no tests, so it shows a Total alone. <a href="method.html#parts">How</a>.', 'n-total'),
        ('Importance', 'How much a belief matters: how valid the most valid interest at stake in it is. Blank until an interest with a page of its own is listed. '
                       '<a href="method.html#importance">How</a>.', 'n-importance'),
        ('Linkage and importance, under a claim', 'A claim used as a reason has a linkage there (how strongly it bears on that page) and an '
                                                  'importance there (how much it matters to it). The same claim can bear strongly on one page '
                                                  'and barely on another, so each use has its own line.', 'n-use'),
        ('A grey number', 'A starting value. Nobody has argued it or tested it yet.', 'n-grey'),
        ('The order', f'Each kind of page has a list of its own, {LIST_PER} to a screen, the highest Score first (books, studies and other works by '
                      'Truth). Where two tie, the page more of the site rests on comes first. A complete belief comes before a draft. The box above the list '
                      'searches every page of every list.', 'n-order'),
    ]

# What each kind of page is called where the Scores list counts it: a list of its own for each, beliefs first.
SCORES_NAMES = {'belief': 'Beliefs', 'claim': 'Claims', 'linkage': 'Linkage pages', 'importance': 'Importance pages', 'interest': 'Interests',
                'uniqueness': 'Uniqueness pages', 'equivalence': 'Equivalence pages', 'driver': 'Drivers', 'media': 'Works'}

def scores_order(c):
    """The Scores list's order: each kind of page in a list of its own, the highest Score first. Scores are compared
    as the page shows them, so two that read the same are a tie, and a tie goes to the page more of the site rests on
    (most of the claims read +0.00, nothing being argued under them yet, and that puts the ones worth arguing first
    among them). A complete belief comes before a draft, as in every ranking (by_score). A work leads with no Score, so
    works are ranked by the truth score the list shows for them."""
    by = {}
    for p in c.specs: by.setdefault(c.kind(p), []).append(p)
    return [(k, by_score(c, by[k]) if k != 'media' else sorted(by[k], key=lambda p: (-round(c.truth(p), 2), -c.rank.of(p), p)))
            for k in KINDNAME if k in by]

def scores_pages(c):
    """The Scores list cut into the files it is written to (chain), a kind of page never sharing a file with another.
    The list opens on all.html with the first kind, and each other kind opens on a file named for it (all-claim.html)."""
    groups = [{'stem': 'all' if i == 0 else f'all-{kind}', 'name': SCORES_NAMES[kind], 'kind': kind, 'rows': pids,
               'order': {'belief': 'complete beliefs before drafts, highest Score first', 'media': 'highest Truth first'}.get(kind, 'highest Score first')}
              for i, (kind, pids) in enumerate(scores_order(c))]
    return chain(groups) or [dict(one_list('all', '', '', [])[0], kind=None)]

def scores_index(c, pages=None):
    """What the box above the Scores list searches: every page's words in the order of the list, each with the file of
    the list it sits on, so a match can be fetched from that file and shown as the list shows it. `kinds` pairs the
    word in the Kind column with the name of that kind's list; `files` is [file, kind]; `pages` is [file number, words,
    key] with a fourth entry, 1, on a draft belief. The home page's search box reads it too, for every page's words and
    address, in place of the data file of every page's numbers, which is ten times the size."""
    pages = pages or scores_pages(c)
    return {'built_from': (getattr(c, 'prov', None) or {}).get('rev'), 'per': LIST_PER,
            'kinds': [[KINDNAME[k], SCORES_NAMES[k]] for k in KINDNAME if any(pg['kind'] == k for pg in pages)],
            'files': [[pg['file'], KINDNAME.get(pg['kind'], '')] for pg in pages],
            'pages': [[i, c.standalone(p), c.key[p]] + ([1] if c.kind(p) == 'belief' and not c.complete(p) else [])
                      for i, pg in enumerate(pages) for p in pg['rows']]}

def scores_kinds(pages, here):
    """The line that joins the lists, one for each kind of page with how many it holds, links and nothing else. The
    kind a reader is on is named and not linked."""
    firsts = [pg for pg in pages if pg['n'] == 1 and pg['kind']]
    if len(firsts) < 2: return ''
    def item(pg):
        label = f'{esc(SCORES_NAMES[pg["kind"]])}&nbsp;{pg["total"]:,}'
        return f'<strong>{label}</strong>' if pg['kind'] == here['kind'] else f'<a href="{pg["file"]}">{label}</a>'
    return '<p class="views">' + ' · '.join(item(pg) for pg in firsts) + '</p>'

def scores_row(c, p, idx):
    """One page on the Scores list. The head has two rows, so each cell names its own column for the phone layout,
    which labels cells by position."""
    s = c.stats(p)
    tp = VW.truth_parts(c, p, K)
    im = VW.importance(c, p) if c.kind(p) in ('belief', 'claim') else None
    under = uses_under(c, VW.supports(c, p, idx, DEFLINK, DEFIMP), c.specs[p].get('supports'))
    return (f'<tr><td class="u" data-l="Kind">{esc(KINDNAME[c.kind(p)])}</td><td class="t"><a href="p/{c.href(p)}">{esc(c.standalone(p))}</a>'
            f'{draft_mark(c, p) if c.kind(p) == "belief" else ""}{under}</td>'
            f'<td class="sc" data-l="Score">{score_text(c, p)}</td>'
            f'<td class="part" data-l="Logical validity">{part_cell(tp, "validity", "argued")}</td>'
            f'<td class="part" data-l="Verification">{part_cell(tp, "verification", "verified")}</td>'
            f'<td class="total" data-l="Truth, total">{f2(s["truth"])}</td>'
            f'<td data-l="Importance">{grey(im["value"], im["argued"]) if im else ""}</td>'
            + (f'<td data-l="Reasons for and against">{s["nagree"]} and {s["ndis"]}</td></tr>' if s['nagree'] + s['ndis']
               else '<td class="u" data-l="Reasons for and against"></td></tr>'))

def render_scores(c, title, pages=None):
    """The Scores list, as {file: page}: every page on the site with the Score it leads with, its truth score, the
    argument-based and test-based parts of that, how much a belief matters, and under a claim its linkage and
    importance on each page that uses it. One table of every page was 6 MB and took a phone twelve seconds to lay
    out, so the list is a hundred to a file with the highest Scores first (scores_pages), and the box above it
    searches all of it (FIND). The table comes first; what each score means is at the foot, short, with links to
    the longer account."""
    idx = VW.supports_index(c)
    pages = pages or scores_pages(c)
    head = ('<thead><tr><th rowspan="2" scope="col">Kind</th><th rowspan="2" scope="col">Claim</th>'
            '<th rowspan="2" scope="col"><a href="#n-score">Score</a></th>'
            '<th colspan="3" scope="colgroup" class="grp"><a href="#n-truth">Truth</a></th>'
            '<th rowspan="2" scope="col"><a href="#n-importance">Importance</a></th>'
            '<th rowspan="2" scope="col">Reasons <small>for and against</small></th></tr>'
            '<tr><th scope="col"><a href="#n-validity">Logical validity</a> <small>argument-based</small></th>'
            '<th scope="col"><a href="#n-verification">Verification</a> <small>test-based</small></th>'
            '<th scope="col" class="total"><a href="#n-total">Total</a></th></tr></thead>')
    about = ('<section class="about" id="about"><h2><span>What each score means</span></h2>' + notes(score_notes())
             + goes([('lists.html#scores', 'Why the scores are kept apart'), ('method.html', 'Method')]) + '</section>')
    out = {}
    for i, pg in enumerate(pages):
        o = [list_head(pages, i, 'Scores', 'Scores', 'all.html'), list_h1(pages, i, 'Scores', 'all.html')]
        o.append(view_nav(pg['file']))
        o.append(deck(VIEW_ASKS['all.html'], 'What each score means'))
        o.append(scores_kinds(pages, pg))
        o.append('<section>' + pager(pages, i)
                 + f'<table class="plain all" id="all" data-file="{pg["file"]}">' + head + '<tbody>')
        o.extend(scores_row(c, p, idx) for p in pg['rows'])
        o.append('</tbody></table>' + pager(pages, i, 'Pages of this list, at its foot') + '</section>')
        o.append(about)
        o.append(stamp(c) + '</main>' + find_script() + '</body></html>')
        out[pg['file']] = ''.join(o)
    return out

def render_all(c, title):
    """The page the Scores list opens on: the first hundred of its first kind of page."""
    return render_scores(c, title)['all.html']

# ------------------------------------------------------------------------------------------------ costs and benefits
def row_link(c, d, prefix='p/'):
    """A row named in a sentence on a list page: linked when it has a page, plain words when it does not."""
    if is_page(d.get('id')): return f'<a href="{prefix}{c.href(d["id"])}">{esc(strip_period(c.text(d["id"])))}</a>'
    return esc(strip_period(d.get('text') or d.get('advertised') or ''))

PREDICTED = 'predicted '

def predicted(r):
    """A cost or benefit's predicted value in words: its estimate times its likelihood, in its own unit. One nobody has
    priced has its likelihood alone."""
    if r['ev'] is None: return f'likelihood {f2(r["likelihood"])}'
    return f'{PREDICTED}{money(r["ev"])} {esc(r["unit"])} (the estimate at likelihood {f2(r["likelihood"])})'

def estimated(rows):
    """Whether a side has an estimate to add up. Without one it has no total and no net beside it, because 0 would say it is worth
    nothing. The rows are those of `stats(b)['cba']`: the entry, its likelihood, its expected value and the ends of its range."""
    return any(r[2] is not None for r in rows)

def left_out(rg):
    """What a net does not cover, said beside it: the costs and benefits nobody has given an estimate, and those whose estimate names no unit."""
    bare = rg['listed'] - rg['priced'] - rg['no_unit']
    said = [f'{n} with no {what}' for n, what in ((bare, 'estimate'), (rg['no_unit'], 'unit')) if n]
    return f' · leaves out {" and ".join(said)}' if said else ''

def one_unit(rows):
    """The unit every priced row shares, or None when they are priced in more than one or not at all."""
    units = {r['unit'] for r in rows if r['ev'] is not None}
    return next(iter(units)) if len(units) == 1 else None

def category_table(totals, by_belief=None):
    """Totals for each category. On a belief page: how many benefits and costs fall in it and, where its priced
    rows share a unit, what they add up to. Across the site (`by_belief`, category -> how many beliefs have a row
    in it) the rows come from hundreds of pages in hundreds of units, so only the counts are printed: a column
    that read "mixed units" on every line would be a column of nothing."""
    if by_belief:
        o = ['<table class="plain"><thead><tr><th>Category</th><th>Benefits</th><th>Costs</th><th>With an estimate</th><th>Beliefs</th></tr></thead><tbody>']
        for t in totals:
            ben, cos = t['benefits'], t['costs']
            o.append(f'<tr><td class="t"><strong>{esc(t["category"])}</strong><div class="src">{esc(VW.CATEGORY_MEANING[t["category"]])}</div></td>'
                     f'<td>{ben["n"]}</td><td>{cos["n"]}</td><td>{ben["priced"] + cos["priced"]}</td><td>{by_belief[t["category"]]}</td></tr>')
        return ''.join(o) + '</tbody></table>'
    o = ['<table class="plain whole"><thead><tr><th>Category</th><th>Benefits</th><th>Costs</th><th>Benefits, expected value</th>'
         '<th>Costs, expected value</th><th>Net</th></tr></thead><tbody>']
    for t in totals:
        ben, cos = t['benefits'], t['costs']
        note = esc(VW.CATEGORY_MEANING[t['category']])
        if len(t['units']) == 1:
            u = t['units'][0]
            b, x = (money(side['by_unit'][u]) if side['priced'] else '' for side in (ben, cos))
            net = smoney(t['net'][1]) if t['net'] else ''
            note += f' Counted in: {esc(u)}.'
        else:
            apart = f'<span class="c" title="Priced in {len(t["units"])} different units, which do not add">mixed units</span>'
            b, x, net = (apart if there else '' for there in (ben['priced'], cos['priced'], ben['priced'] and cos['priced']))
            if t['units']: note += f' Priced in {len(t["units"])} different units, which do not add, so there is no total.'
        total = f'<td class="sc">{net}</td>' if net else '<td></td>'
        o.append(f'<tr><td class="t"><strong>{esc(t["category"])}</strong><div class="src">{note}</div></td><td>{ben["n"]}</td><td>{cos["n"]}</td>'
                 f'<td>{b}</td><td>{x}</td>{total}</tr>')
    return ''.join(o) + '</tbody></table>'

def render_costs(c, title):
    """The cost and benefit view, as {file: page}: for every belief, what acting on it would most likely gain and cost,
    in which categories, and the predicted value of each, a hundred beliefs to a file; and, where the list opens, the
    totals for each category across the site."""
    data = {b: VW.cba_rows(c, b) for b in c.beliefs}
    have = sorted((b for b in c.beliefs if data[b]),
                  key=lambda b: (-sum(1 for r in data[b] if r['ev'] is not None), -len(data[b]), c.standalone(b).lower()))
    rest = [b for b in c.beliefs if not data[b]]
    allrows = [r for b in have for r in data[b] if r['unit']]
    other = sum(1 for r in allrows if r['category'] == VW.OTHER)
    pages = one_list('costs', 'Beliefs', 'the most costs and benefits priced first', have)
    totals = ''
    if allrows:
        nb = {name: len({b for b in have if any(r['category'] == name for r in data[b])}) for name in VW.CATEGORY_NAMES}
        totals = (H_section_plain('Totals for each category', 'Every cost and benefit on the site with a unit, counted by category. '
                                  + (f'{other} of the {len(allrows)} {"is" if other == 1 else "are"} counted in a unit the word list does not recognise and {"sits" if other == 1 else "sit"} under Other. ' if other else '')
                                  + 'These come from many beliefs in many units, so only the counts are added here. Each belief page shows the '
                                  'same categories for its own costs and benefits with the expected values added up, wherever those in a category share a unit.', 'categories')
                  + category_table(VW.category_totals(allrows), nb) + '</section>')
    def section(pg, i):
        o = []
        if pg['rows']:
            o.append('<table class="scored"><thead><tr><th class="rk">#</th><th>Belief</th><th>Benefits</th><th>Costs</th><th>Categories</th><th>Net</th></tr></thead><tbody>')
            for k, b in enumerate(pg['rows'], pg['first']):
                rows = data[b]; s = c.stats(b)
                under = []
                for side, lab in (('benefit', 'Most likely benefit'), ('cost', 'Most likely cost')):
                    r = VW.most_likely(rows, side)
                    if r: under.append(f'<div class="src">{lab}: ' + ' · '.join(x for x in (row_link(c, r["row"]), esc(r["category"]), predicted(r)) if x) + '</div>')
                cats = [n for n in VW.CATEGORY_NAMES if any(r['category'] == n for r in rows)]
                net = MIXED if s['mixed'] and estimated(s['cba']['ben']) and estimated(s['cba']['cos']) else ''
                if s['netev'] is not None:
                    net = smoney(s['netev'])
                    under.append(f'<div class="src">Net is in: {esc(one_unit(rows))}{left_out(s["ev_range"])}</div>')
                o.append(f'<tr><td class="rk">{k}</td><td class="t"><a href="p/{c.href(b)}#costs">{esc(c.standalone(b))}</a>{draft_mark(c, b)}{"".join(under)}</td>'
                         f'<td>{sum(1 for r in rows if r["side"] == "benefit")}</td><td>{sum(1 for r in rows if r["side"] == "cost")}</td>'
                         f'<td class="u">{esc(", ".join(cats))}</td><td class="sc">{net}</td></tr>')
            o.append('</tbody></table>')
        else:
            o.append('<p class="empty">No belief lists a cost or a benefit yet.</p>')
        drawn, table = headings(''.join(o)), ''.join(o)
        shows = [w for w, there in (('category', 'Categories' in drawn), ('predicted value', ' · ' + PREDICTED in table)) if there]
        blurb = ('The beliefs with the most costs and benefits priced come first, because a priced one is one a decision can be checked against. '
                 'Under each belief are its most likely benefit and its most likely cost' + (f', with the {and_(shows)} of each' if shows else '') + '.'
                 + (' Net is shown once each side has an estimate and every estimate is in one unit.' if 'Net' in drawn else ''))
        return (H_section_plain('Every belief with a cost or benefit listed', blurb, 'beliefs') + pager(pages, i) + table
                + pager(pages, i, 'Pages of this list, at its foot')
                + (rest_list(c, rest, 'with no cost or benefit listed yet', '#add-cba') if i == len(pages) - 1 else '') + '</section>')
    def about(drawn, body):
        return about_list('costs', [
            ('Whether a belief is worth acting on', 'Whether a belief is true and whether acting on it is worth it are different questions. This list answers the second.'),
            ('Likelihood', 'Every cost and benefit is a claim with its own page, so how likely it is to happen is that page&rsquo;s truth score.'),
            *([('Predicted value', 'The estimate times that likelihood, in the cost or benefit&rsquo;s own unit.')] if ' · ' + PREDICTED in body else []),
            *([('What adds, and what does not', 'Values are added only when they share a unit. Dollars a year and lives saved do not make a total.')] if 'Net' in drawn else []),
            *([('Category', 'Each cost and benefit is filed under a category by the unit it is counted in.')] if drawn & {'Categories', 'Category'} else [])]) + take_part_foot(
            'a cost or a benefit is added on the page of the belief it follows from, under Cost-Benefit Analysis, '
            'with an estimate, its units and who gains or pays.')
    return list_files(c, pages, 'Costs and benefits', 'Costs and benefits', deck(VIEW_ASKS['costs.html']), section, about, view=True, first_only=totals)

# ------------------------------------------------------------------------------------------------ conflict resolution
def groups_of(c, ids):
    """The people a side's interests belong to, in the order given, each once, under the name Who has a stake files them by."""
    out = []
    for p in ids:
        g = stake_of(c, p)
        if g not in out: out.append(g)
    return out

GROUPS_SHOWN = 3

def side_cell(c, b, ids, lead):
    """One side of a belief in a list: who is likely on it, and the interest leading them."""
    if not lead:
        return f'<td class="u"><a href="p/{c.href(b)}#add-interest">Add an interest</a></td>'
    gs = groups_of(c, [lead['interest']] + [p for p in ids if p != lead['interest']])
    who = '; '.join(f'<a href="{stake_href(c, g)}">{esc(g)}</a>' for g in gs[:GROUPS_SHOWN])
    if len(gs) > GROUPS_SHOWN: who += f' and {len(gs) - GROUPS_SHOWN} more'
    return (f'<td class="u"><strong>{who}</strong><div class="src">Primary interest: <a href="p/{c.href(lead["interest"])}">'
            f'{esc(strip_period(c.standalone(lead["interest"])))}</a> · validity {f2(lead["validity"])} &times; drives '
            f'{grey(lead["drives"], lead["drives_page"])}</div></td>')

def conflict_data(c):
    if not hasattr(c, '_conflict'): c._conflict = {b: VW.conflict(c, b, UNARG) for b in c.beliefs}
    return c._conflict

def render_motives(c, title):
    """The interest view, as {file: page}: every belief with its likely supporters and opponents and the primary
    interest behind each side's position, a hundred beliefs to a file."""
    cf = conflict_data(c)
    def mapped(b): return (cf[b]['sides']['lead_for'] is not None) + (cf[b]['sides']['lead_against'] is not None)
    def top(b): return max([x['score'] for x in (cf[b]['sides']['lead_for'], cf[b]['sides']['lead_against']) if x] or [0.0])
    have = sorted((b for b in c.beliefs if mapped(b)), key=lambda b: (-mapped(b), -top(b), c.standalone(b).lower()))
    rest = [b for b in c.beliefs if not mapped(b)]
    pages = one_list('motives', 'Beliefs', 'both sides mapped first, then the strongest primary interest', have)
    def section(pg, i):
        o = [H_section_plain('Every belief with a side mapped'), pager(pages, i)]
        if pg['rows']:
            o.append('<table class="plain"><thead><tr><th>Belief</th><th>Likely supporters, and their primary interest</th>'
                     '<th>Likely opponents, and their primary interest</th></tr></thead><tbody>')
            for b in pg['rows']:
                sd = cf[b]['sides']
                o.append(f'<tr><td class="t"><a href="{at_interests(c, b)}">{esc(c.standalone(b))}</a>{draft_mark(c, b)}</td>'
                         + side_cell(c, b, sd['supporters'], sd['lead_for']) + side_cell(c, b, sd['opponents'], sd['lead_against']) + '</tr>')
            o.append('</tbody></table>')
        else:
            o.append('<p class="empty">No belief has an interest with a page of its own on either side yet.</p>')
        o.append(pager(pages, i, 'Pages of this list, at its foot'))
        if i == len(pages) - 1: o.append(rest_list(c, rest, 'where neither side has an interest with a page of its own yet', '#add-interest'))
        return ''.join(o) + '</section>'
    about = about_list('motives', [
        ('Position and interest', 'A position is what somebody says they want. An interest is why they want it, and it is where a way through starts.'),
        ('Who is on each side', 'The people are read off the interests listed on the belief&rsquo;s own page.'),
        ('Primary interest', 'The interest on that side with the highest validity times drives.'),
        ('Validity', 'Whether the interest should be honored. It is argued on the interest&rsquo;s own page.'),
        ('Drives', 'Whether the interest is really why that side holds its position.'),
        ('A grey number', 'A starting value. Nobody has argued it yet.')],
        [('interests.html', 'Who has a stake'), ('method.html', 'Method')]) + take_part_foot(
        'an interest is added on the page of the belief it is at stake in, under Interests, Not Positions, written as who wants what.')
    return list_files(c, pages, 'Interests', 'Interests',
                      deck("The people likely on each side of a belief, and the interest behind each side's position."), section, about,
                      view=True, crumbs_up=[('Conflict resolution', 'resolve.html')])

def render_gain(c, title):
    """Mutual gain, as {file: page}: the interests both sides share and the compromises proposed, belief by belief, a
    hundred beliefs to a file."""
    cf = conflict_data(c)
    def n(b): return len(cf[b]['shared']) + len(cf[b]['compromises'])
    have = sorted((b for b in c.beliefs if n(b)),
                  key=lambda b: (-(cf[b]['ease'] or 0.0), -n(b), c.standalone(b).lower()))
    rest = [b for b in c.beliefs if not n(b)]
    pages = one_list('gain', 'Beliefs', 'the easiest to resolve first', have)
    def section(pg, i):
        o = [H_section_plain('Every belief with a shared interest or a compromise'), pager(pages, i)]
        if pg['rows']:
            o.append('<table class="scored"><thead><tr><th class="rk">#</th><th>Belief</th><th>Shared interests</th><th>Compromises</th><th>Ease of resolution</th></tr></thead><tbody>')
            for k, b in enumerate(pg['rows'], pg['first']):
                x = cf[b]; under = []
                for d in x['shared'][:2]:
                    way = f' A direction both could take: {esc(d["direction"])}' if d.get('direction') else ''
                    under.append(f'<div class="src">Shared interest: {row_link(c, d)}.{way}</div>')
                if len(x['shared']) > 2: under.append(f'<div class="src">and {len(x["shared"]) - 2} more shared interest{"s" if len(x["shared"]) - 2 != 1 else ""} on the page</div>')
                if x['best_compromise']:
                    d, t = x['best_compromise']
                    rests = f' Rests on: {esc(d["premise"])}' if d.get('premise') else ''
                    hard = f' Why it is difficult: {esc(d["difficult"])}' if d.get('difficult') else ''
                    under.append(f'<div class="src">Best compromise: {row_link(c, d)} · truth {grey(t, is_page(d.get("id")))}.{rests}{hard}</div>')
                for side, who in (('agree', 'supporters'), ('disagree', 'opponents')):
                    if x['alternatives'][side]:
                        d, t = x['alternatives'][side]
                        under.append(f'<div class="src">Best alternative of {who}: {row_link(c, d)} · truth {grey(t, is_page(d.get("id")))}.</div>')
                o.append(f'<tr><td class="rk">{k}</td><td class="t"><a href="{at_interests(c, b)}">{esc(c.standalone(b))}</a>{draft_mark(c, b)}{"".join(under)}</td>'
                         f'<td>{len(x["shared"]) or ""}</td><td>{len(x["compromises"]) or ""}</td><td class="sc">{f2(x["ease"]) if x["ease"] is not None else ""}</td></tr>')
            o.append('</tbody></table>')
        else:
            o.append('<p class="empty">No belief lists a shared interest or a compromise yet.</p>')
        o.append(pager(pages, i, 'Pages of this list, at its foot'))
        if i == len(pages) - 1: o.append(rest_list(c, rest, 'with no shared interest or compromise proposed yet', '#add-shared_interest'))
        return ''.join(o) + '</section>'
    def about(drawn, body):
        return about_list('gain', [
            ('Why look for it', 'Most fights are argued as if one side has to lose.'),
            *([('The number beside a compromise', 'A compromise is a claim with its own page, so the number is that page&rsquo;s truth score: how well the case that it would work has held up.')]
              if '<div class="src">Best compromise: ' in body else []),
            *([('Best alternative', 'What a side would do if nothing is agreed. A compromise holds only if it beats the best alternative of each side, which is argued on the compromise&rsquo;s own page.')]
              if '<div class="src">Best alternative of ' in body else []),
            *([('Ease of resolution', 'The best compromise&rsquo;s truth score times one minus the average truth score of the obstacles listed, or one minus 0.50 when none is.')]
              if 'Ease of resolution' in drawn else [])]) + take_part_foot(
            'a shared interest or a compromise is added on the belief&rsquo;s page, under Interests, Not Positions.')
    return list_files(c, pages, 'Mutual gain', 'Mutual gain',
                      deck('What the two sides of each belief both want, and the compromises proposed.'), section, about,
                      view=True, crumbs_up=[('Conflict resolution', 'resolve.html')])

def render_factors(c, title):
    """The other things that decide whether a disagreement can be settled, as {file: page}: what kind of dispute it is,
    how far apart the two sides rank the same values, what stands in the way, and whether a yardstick both accept
    exists; a hundred beliefs to a file."""
    cf = conflict_data(c)
    def any_(b):
        """Whether this list has something to show for the belief. It has nothing for a motive, nor for a value nobody has ranked for both sides."""
        x = cf[b]
        return bool(x['dispute'] or x['disputes'] or x['value_gap'] is not None or x['obstacles'] or x['biases'] or x['criteria'])
    order = dict(HARDEST)
    have = sorted((b for b in c.beliefs if any_(b)),
                  key=lambda b: (order.get(cf[b]['dispute'], len(order)), -(cf[b]['value_gap'] or 0.0), c.standalone(b).lower()))
    rest = [b for b in c.beliefs if not any_(b)]
    pages = one_list('factors', 'Beliefs', 'values conflicts first, then the widest value gap', have)
    def section(pg, i):
        o = [H_section_plain('Every belief with one of these filled in'), pager(pages, i)]
        if pg['rows']:
            o.append('<table class="scored"><thead><tr><th class="rk">#</th><th>Belief</th><th>Kind of dispute</th><th>Value gap</th><th>Objective criteria</th>'
                     '<th>Obstacles</th><th>Biases</th></tr></thead><tbody>')
            for k, b in enumerate(pg['rows'], pg['first']):
                x, under = cf[b], ''
                for d in c.specs[b].get('disputes', []):
                    # what the kind leading here is about, and every point typed where no kind can be worked out yet
                    if x['dispute'] and dispute_name(d) != x['dispute']: continue
                    if d.get('what'): under += f'<div class="src">What is disputed: {esc(d["what"])}</div>'
                    if d.get('move'): under += f'<div class="src">What would move it: {esc(d["move"])}</div>'
                kind = f'<a href="lists.html#hardest">{esc(x["dispute"])}</a>' if x['dispute'] else ''
                o.append(f'<tr><td class="rk">{k}</td><td class="t"><a href="{at_interests(c, b)}">{esc(c.standalone(b))}</a>{draft_mark(c, b)}{under}</td>'
                         f'<td class="u">{kind}</td><td>{f2(x["value_gap"]) if x["value_gap"] is not None else ""}</td><td>{x["criteria"] or ""}</td>'
                         f'<td>{x["obstacles"] or ""}</td><td>{x["biases"] or ""}</td></tr>')
            o.append('</tbody></table>')
        else:
            o.append('<p class="empty">No belief has any of these filled in yet.</p>')
        o.append(pager(pages, i, 'Pages of this list, at its foot'))
        if i == len(pages) - 1: o.append(rest_list(c, rest, 'with none of these filled in yet', '#add-value'))
        return ''.join(o) + '</section>'
    columns = [
        ('Kind of dispute', 'It says what kind of work would move the disagreement. A factual dispute needs a measurement both sides accept in advance. '
                            'A values conflict needs a trade, because no new data changes which value somebody ranks first.'),
        ('Value gap', 'How far apart supporters and opponents rank the same values.'),
        ('Objective criteria', 'How many are proposed for the belief: measures both sides could accept before the reading is taken.'),
        ('Obstacles', 'What keeps each side from moving.'),
        ('Biases', 'The habits of thought listed for each side.')]
    about = lambda drawn, body: about_list('factors', [n for n in columns if n[0] in drawn]) + take_part_foot(
        'values, obstacles, biases and the kind of dispute are added on the belief&rsquo;s page, under Interests, Not Positions; '
        'a criterion goes under Objective Criteria.')
    return list_files(c, pages, 'Other factors', 'Other factors',
                      deck('The kind of dispute, how far apart the two sides rank the same values, and what stands in the way.'), section, about,
                      view=True, crumbs_up=[('Conflict resolution', 'resolve.html')])

def render_resolve(c, title):
    """Conflict resolution as one view, as {file: page}: how far each belief has been worked through in its three
    parts, and the way into each part; a hundred beliefs to a file."""
    cf = conflict_data(c)
    def started(b):
        """Interests, mutual gain and the other factors: whether each has its first entry."""
        x = cf[b]
        return (any(x['interests'].values()), bool(x['shared'] or x['compromises'] or any(x['alternatives'].values())),
                bool(x['dispute'] or x['disputes'] or x['values'] or x['obstacles'] or x['biases'] or x['criteria'] or x['motives']))
    have = sorted((b for b in c.beliefs if any(started(b))), key=lambda b: (-sum(started(b)), -(cf[b]['ease'] or 0.0), c.standalone(b).lower()))
    rest = [b for b in c.beliefs if not any(started(b))]
    pages = one_list('resolve', 'Beliefs', 'the most parts started first, then the easiest to resolve', have)
    def section(pg, i):
        o = [H_section_plain('Every belief with a part started'), pager(pages, i)]
        if pg['rows']:
            o.append('<table class="scored"><thead><tr><th class="rk">#</th><th>Belief</th><th>Interests, for and against</th><th>Shared interests</th>'
                     '<th>Compromises</th><th>Kind of dispute</th><th>Ease of resolution</th></tr></thead><tbody>')
            for k, b in enumerate(pg['rows'], pg['first']):
                x = cf[b]; sd = x['sides']
                pair = ''
                if sd['lead_for'] and sd['lead_against']:
                    pair = (f'<div class="src">The disagreement driving it: {esc(strip_period(c.standalone(sd["lead_for"]["interest"])))} '
                            f'<em>against</em> {esc(strip_period(c.standalone(sd["lead_against"]["interest"])))}</div>')
                kind = f'<a href="lists.html#hardest">{esc(x["dispute"])}</a>' if x['dispute'] else ''
                n = x['interests']; ints = [f'{n["agree"]} and {n["disagree"]}'] * bool(n['agree'] or n['disagree']) + [f'{n["no side"]} with no side yet'] * bool(n['no side'])
                o.append(f'<tr><td class="rk">{k}</td><td class="t"><a href="{at_interests(c, b)}">{esc(c.standalone(b))}</a>{draft_mark(c, b)}{pair}</td>'
                         f'<td>{", ".join(ints)}</td><td>{len(x["shared"]) or ""}</td><td>{len(x["compromises"]) or ""}</td>'
                         f'<td class="u">{kind}</td><td class="sc">{f2(x["ease"]) if x["ease"] is not None else ""}</td></tr>')
            o.append('</tbody></table>')
        else:
            o.append('<p class="empty">No belief has been read as a conflict yet.</p>')
        o.append(pager(pages, i, 'Pages of this list, at its foot'))
        if i == len(pages) - 1: o.append(rest_list(c, rest, 'where no part is started yet', '#add-interest'))
        return ''.join(o) + '</section>'
    about = about_list('resolve', [
        ('Why read a belief this way', 'Knowing which side has the better argument does not end a disagreement. People stop fighting when their interests are met.'),
        ('What this cannot do', 'No software settles a conflict. These are the things a person trying to settle one needs in front of them.')]) + take_part_foot(
        'each part is filled in on the belief&rsquo;s own page, under Interests, Not Positions.')
    return list_files(c, pages, 'Conflict resolution', 'Conflict resolution', deck(VIEW_ASKS['resolve.html']), section, about, view=True)

# ------------------------------------------------------------------------------------------------ play money

def stake_query(key, kind, side, text=None):
    """The fields of a prefilled stake issue: play money for or against a page, as an investment or as a bet. `text` is
    the claim in words, for the title, so the GitHub page says what the money is going on; a link on the claim's own
    page leaves it out and contribute.js adds the same title as the link is used. Intake reads only the fields."""
    if kind == MARKET.ON_SCORE:
        what, said = 'Bet the Score ends ' + ('higher' if side == 'agree' else 'lower'), 'higher' if side == 'agree' else 'lower'
    else:
        what = {'invest': 'Invest', 'sell': 'Sell shares', 'bet': 'Bet'}[kind] + (' for' if side == 'agree' else ' against')
        said = 'for' if side == 'agree' else 'against'
    title = [('labels', 'stake'), ('title', f'{what}: {clip(text, 110)}')] if text else []
    return [('template', 'stake.yml'), *title, ('page', key), ('kind', kind), ('side', said)]

def stake_url(key, kind, side, text=None):
    return f'{NEW_ISSUE}?' + _q(stake_query(key, kind, side, text or key))

def stake_link(c, pid, kind, side, words, here=False):
    """One link that puts play money on a page. On the page itself (`here`) it is short; on a list it carries its title."""
    if here: return github_link(stake_query(c.key[pid], kind, side), words)
    return f'<a href="{esc(stake_url(c.key[pid], kind, side, c.standalone(pid)))}"{LEAVES}>{esc(words)}</a>'

def stake_links(c, pid, kind, words, here=False):
    return ' · '.join(stake_link(c, pid, kind, s, w, here) for s, w in zip(('agree', 'disagree'), words))

def sell_links(c, pid, held, here=False):
    """The way back out of a holding, offered only for a side somebody holds."""
    sides = [(s, w) for s, w in (('agree', 'for'), ('disagree', 'against')) if held[s] > 0]
    if not sides: return ''
    return ' Sell shares back: ' + ' · '.join(stake_link(c, pid, 'sell', s, w, here) for s, w in sides) + '.'

def market_link(c, pid):
    """A prefilled issue that links a market on Kalshi or Polymarket to a page; intake checks the address and opens a
    pull request (exchanges.py)."""
    return github_link([('template', 'market.yml'), ('page', c.key[pid])], 'Link a market that asks this')

def questions_of(c):
    """pid -> the prediction as a market question (exchanges.py), made once a build."""
    if getattr(c, '_questions', None) is None: c._questions = {q['pid']: q for q in EXCH.questions(c)}
    return c._questions

def markets_of(c, pid):
    """The outside markets linked to a page."""
    if getattr(c, '_linked', None) is None: c._linked = EXCH.linked(getattr(c, 'markets', []))
    return c._linked.get(c.key.get(pid), [])

def market_names(c, pid):
    """Each exchange with a market linked to this page, as (its name, the links): a market under its own title, as the
    exchange words it, and the day somebody checked that it asks this. page.js fills the span with a button that opens
    Polymarket's own card for the market, so a page read with scripts off shows the link alone."""
    by = {}
    for m in markets_of(c, pid):
        by.setdefault(EXCH.EXCHANGES[m['exchange']]['name'], []).append(
            f'<a href="{esc(m["address"])}"{LEAVES}>{esc(m["title"])}</a>, checked {esc(m["checked"])}'
            + (f'<span data-card="{esc(EXCH.card(m))}"></span>' if EXCH.card(m) else ''))
    return [(name, ' · '.join(links)) for name, links in sorted(by.items())]

def on_exchanges(c, pid):
    """The lines a page's numbers end with when a market is linked to it. A market's price is the exchange's: a page
    holds none, and no score reads anything about it."""
    return [(f'On {name}', links + '. <a href="../method.html#exchanges">The rules</a>.') for name, links in market_names(c, pid)]

def elsewhere_link(c, pid):
    """A prefilled issue saying that another argument site has a page for the same claim; intake checks the address and
    opens a pull request (elsewhere.py)."""
    return github_link([('template', 'elsewhere.yml'), ('page', c.key[pid])], 'Link the same claim on another site')

def elsewhere_of(c, pid):
    """Where a page's claim also stands on another argument site, or where its words were brought in from."""
    if getattr(c, '_elsewhere', None) is None: c._elsewhere = ELSE.linked(getattr(c, 'elsewhere', []))
    return c._elsewhere.get(c.key.get(pid), [])

def on_other_sites(c, pid):
    """The lines a page's numbers end with when its claim is linked on another argument site: the site by name and a
    link to the claim there. Nothing about the claim there is fetched or shown, and no score reads the table."""
    by = {}
    for r in elsewhere_of(c, pid):
        name = ELSE.SITES[r['site']]['name']
        label = f'Brought in from {name}' if r['how'] == 'from' else f'Also argued on {name}'
        by.setdefault(label, []).append(f'<a href="{esc(r["address"])}"{LEAVES}>{esc(ELSE.words(r))}</a>')
    return [(label, ' · '.join(links) + f'. <a href="../{BUILDERS.PAGE}#elsewhere">What this link is</a>.') for label, links in by.items()]

def market_line(c, pid):
    """The same, as one line under a prediction where it is listed."""
    return ''.join(f'<div class="src">On {esc(name)}: {links}</div>' for name, links in market_names(c, pid))

HOLDS = {None: '', 'agree': 'for supporters, ', 'disagree': 'for opponents, ', 'both': 'for both sides, '}

def at_stake(c, belief, d):
    """The interests a prediction bears on, as [(interest, side)]: those listed on the importance page of its row d. The
    side is the side of this belief whose interests list it: agree, disagree, both, or None where neither does. Two people
    who cannot agree on whether a forecast will hold can still agree on what to protect in case it does not."""
    imp = d.get('imp')
    if not is_page(imp) or imp not in c.specs: return []
    sp, out = c.specs.get(belief) or {}, []
    mine = {s: {x.get('id') for x in sp.get(k, [])} for s, k in (('agree', 'int_sup'), ('disagree', 'int_opp'))}
    for x in c.specs[imp].get('interests', []):
        if not is_page(x.get('id')) or any(x['id'] == pid for pid, _ in out): continue
        on = [s for s in mine if x['id'] in mine[s]]
        out.append((x['id'], 'both' if len(on) == 2 else on[0] if on else None))
    return sorted(out, key=lambda i: list(HOLDS).index(i[1]))

def stake_line(c, belief, d, base):
    """The same, as one line under a prediction where it is listed; nothing where its importance page names none. An
    interest neither side lists comes first, before any side is named, so that it cannot be read as either's."""
    said, last = [], None
    for pid, side in at_stake(c, belief, d):
        a = f'<a href="{base}{c.href(pid)}">{esc(strip_period(c.standalone(pid)))}</a>'
        said.append(a if side == last else HOLDS[side] + a); last = side
    return f'<div class="src">{"Interests" if len(said) > 1 else "Interest"} at stake: {"; ".join(said)}</div>' if said else ''

def market_question(H, c, pid):
    """A dated prediction worded as Kalshi and Polymarket ask for a suggested market: the cells its own row holds, as
    text to copy, and the way each exchange takes a suggestion. An exchange that already has a market linked to the
    page is not offered again, and with both linked the part is left off."""
    if any(x['page'] == c.key[pid] for x in getattr(c, 'issues', [])): return score_question(H, c, pid) if ready_of(c, pid)[0] else ''
    q = questions_of(c).get(pid)
    if not q: return ''
    on = {m['exchange'] for m in markets_of(c, pid)}
    ways = []
    if 'kalshi' not in on: ways.append(f'<a href="{esc(EXCH.EXCHANGES["kalshi"]["how"])}"{LEAVES}>How Kalshi takes a suggestion</a>')
    if 'polymarket' not in on: ways.append(f'<a href="{esc(EXCH.post_url(c, q, PUBLIC))}"{LEAVES}>Post it to @Polymarket on X</a>')
    if not ways: return ''
    ways.append(market_link(c, pid))
    text = EXCH.as_text(c, q, PUBLIC)
    return (H.section('Market Question', 'What Kalshi and Polymarket ask of a suggested market. Neither lets a site open one, and each decides what it lists.',
                      GUIDE.link('market-question'), anchor='market-question')
            + f'<textarea class="share" readonly rows="{text.count(chr(10)) + 4}" aria-label="This prediction as a market question, to copy">{esc(text)}</textarea>'
            + '<p class="fine">' + ' · '.join(ways) + '</p></section>')

def score_question(H, c, pid):
    """The same part on the page of an issue the exchanges take bets on: whether its Score will be above zero as next month
    ends (issues.py). It is drawn only once the page is steady enough for real money (ready_of)."""
    address = PUBLIC + 'p/' + c.href(pid)
    q = ISSUES.question(c.standalone(pid), address, ISSUES.day_for(PRED.today_of(c)), PUBLIC)
    text = ISSUES.as_text(q)
    post = EXCH.POST + '?' + _q([('text', f'@Polymarket market suggestion: {q["title"]} Settlement source and the case for it:'), ('url', address)])
    return (H.section('Market Question', "What Kalshi and Polymarket ask of a suggested market, about this page's Score. Each decides what it lists.",
                      GUIDE.link('market-question'), anchor='market-question')
            + f'<textarea class="share" readonly rows="{text.count(chr(10)) + 5}" aria-label="This Score as a market question, to copy">{esc(text)}</textarea>'
            + f'<p class="fine"><a href="{esc(EXCH.EXCHANGES["kalshi"]["how"])}"{LEAVES}>How Kalshi takes a suggestion</a> · '
            + f'<a href="{esc(post)}"{LEAVES}>Post it to @Polymarket on X</a> · <a href="../should.html">{SHOULD_TITLE}</a></p></section>')

def pool_money(p):
    """What a pool on a Score holds, each way."""
    return f'{play(p["agree"])} on higher and {play(p["disagree"])} on lower'

def score_bet_links(c, pid, here=False):
    return stake_links(c, pid, MARKET.ON_SCORE, ('higher', 'lower'), here)

def bet_month(c):
    """The month the build was made in, by name, and the day its bets on a Score settle. A page is read long after it is
    built, so a page never says "today" or "next month" about a pool: it names the month and its days, and stays true
    whenever it is read."""
    today = PRED.today_of(c)
    return today.strftime('%B %Y'), MARKET.due_of(today).isoformat()

def opening_scores(c):
    """{key: the Score each belief and claim began the build's month at}: everything filed before the 1st, counted by this
    build (market.filed_before). It is the line a pool opened this month asks about, so a page can show it before
    anybody has bet. The tables are read a second time for it, and no number of a page's own reads it."""
    if getattr(c, '_opening', None) is None:
        # tables read from a folder that is gone since (a test's) cannot be read again: a page then shows the Score it has
        c._opening = opening_of(c.entry_path, MARKET.first_of(PRED.today_of(c))) if os.path.exists(c.entry_path) else {}
    return c._opening

def began_at(c, key):
    """The Score a page began the build's month at, to show."""
    return opening_scores(c).get(key, MARKET.shown(score_value(c, c.tabs[key])))

def opening_of(content, first, key=None):
    """The Scores the tables at `content` give for what was filed before `first`, or the one page's where `key` is given."""
    o = Corpus(content, 'opening'); o.stands = MARKET.filed_before(first)
    if key is not None: return MARKET.shown(score_value(o, o.tabs[key]))
    return {o.key[p]: MARKET.shown(score_value(o, p)) for p in o.specs if o.kind(p) in ('belief', 'claim')}

def beta_scores(c):
    """{key: the Score each belief and claim would show under the change proposed for next month} (next_rule.py), from the
    15th, and nothing while nothing is proposed. The tables are read again and counted with the proposed numbers in place."""
    if getattr(c, '_beta', None) is None:
        c._beta = {}
        proposed = NEXT.shown(PRED.today_of(c))
        if proposed and os.path.exists(c.entry_path):
            with NEXT.trial(proposed):
                o = Corpus(c.entry_path, 'beta')
                c._beta = {o.key[p]: MARKET.shown(score_value(o, p)) for p in o.specs if o.kind(p) in ('belief', 'claim')}
    return c._beta

def pool_line(p):
    """The Score a pool asks about, and what it was before a change in how Scores are counted moved it (recount.py)."""
    return sf(p['line_now']) + (f' ({sf(p["line"])} before a change in how Scores are counted)' if p['left_out'] else '')

def bet_days(c):
    """The days of the build's month a reader needs for a bet on a Score, in words: the last day bets are taken, and the day
    the next month's pools open."""
    today = PRED.today_of(c)
    return f'{today:%B} {MARKET.LAST_BET}', f'{MARKET.opens_next(today):%B} 1'

def score_bets(c, pid):
    """The line a belief or claim page carries for bets on its Score (market.py): the month's question, with the Score the
    month began at, the two links while bets are taken, the money once somebody has bet, and any earlier pool that has
    yet to be paid."""
    book = book_of(c); key = c.key[pid]; month, due = bet_month(c); last, opens = bet_days(c)
    now = book.line(key, due)
    line = pool_line(now) if now else sf(began_at(c, key))
    if MARKET.takes_bets(PRED.today_of(c)):
        out = (f'Bets for {month}: will this Score end the month higher or lower than {line}, where it began? Bet {score_bet_links(c, pid, here=True)}. '
               f'Bets are taken to {last} and settle on {due}.')
    else:
        out = (f'Bets for {month} closed on {last} and settle on {due}: higher or lower than {line}, where this Score began the month. '
               f'The next bets open on {opens}.')
    if now: out += f' In the pool: {pool_money(now)}.'
    if key in beta_scores(c):
        out += f' Under the rule proposed for {MARKET.opens_next(PRED.today_of(c)):%B} this Score would be {sf(beta_scores(c)[key])}.'
    for p in book.lines_on(key):
        if p['settled'] is None and p['due'] != due:
            out += f' Waiting to be paid: higher than {pool_line(p)} on {p["due"]}, with {pool_money(p)}.'
    return out + ' <a href="../method.html#score-bets">The rules</a>.'

def ready_of(c, pid):
    """Whether a page's Score is steady enough to be offered to an exchange that takes real money (market.READY), as
    (met, what is short). Until it is, bets on it are play money."""
    m = consensus_of(c, pid)
    paid = sum(1 for p in book_of(c).lines_on(c.key[pid]) if p['settled'] in MARKET.SIDES)
    top = m['tests']['diversity']['value']
    return MARKET.ready(m['tests']['people']['value'], 1.0 if top is None else top, m['filed'], paid)

# ------------------------------------------------------------------------------------------------ a war of ideas
# The owner's request (December 2026): "an API that would let people have a 'war of ideas' that allows them to start
# from scratch with today's belief score (about god or anything else) and if the score goes up their game's player's
# strength score would go up." wars.py is the rule and site_api.py the files a game reads; these are the pages. A war's
# page is one template, so nothing on it is written for one war, and no scorer reads a war (test_wars.py).
# A reader's own conclusions (the owner, December 2026: "allows users to enter their own positions on arguments and
# prioritize their values", to work out "which conclusions follow from their beliefs and values"). One page serves every
# belief: personal.js fills it in from mine/<key>.json and from answers that never leave the reader's browser.
MINE_START = 10

def meaning_links(c):
    """What each value can mean, each a claim people argue: linked to its page where the site has one, and to the form
    that proposes it where it does not. The site takes no side between them, and no number reads them."""
    at = {strip_period(c.standalone(p)).lower(): p for p in c.specs if c.kind(p) in ('belief', 'claim')}
    out = []
    for key, name, _, meanings in PERSONAL.VALUES:
        said = []
        for m in meanings:
            pid = at.get(strip_period(m).lower())
            go = (f'<a href="p/{c.href(pid)}">{esc(m)}</a> (Score {score_text(c, pid)})' if pid is not None else
                  f'{esc(m)} <a href="{NEW_ISSUE}?{esc(_q([("template", "belief.yml"), ("labels", "belief"), ("title", f"Belief: {m} [belief]"), ("text", m)]))}"{LEAVES}>Propose it as a belief to argue</a>')
            said.append(f'<li>{go}</li>')
        out.append(f'<details data-value="{key}"><summary>What it can mean</summary><ul class="gaps">{"".join(said)}</ul></details>')
    return ''.join(out)

def render_mine(c, title):
    """My conclusions. The parts are here for every belief alike and are shown once one is chosen; a reader without
    scripts is told what the page needs and where the same arguments can be read."""
    T = PERSONAL.TITLE
    def part(ident, name, body, wants=True, cap=''):
        return (f'<section id="{ident}"{" data-needs=" + chr(34) + "conclusion" + chr(34) + " hidden" if wants else ""}><h2><span>{name}</span></h2>{body}'
                + (f'<p class="blurb">{cap}</p>' if cap else '') + '</section>')
    ready = [b for b in c.beliefs if c.complete(b) and (c.stats(b)['cba']['ben'] or c.stats(b)['cba']['cos'])] or sorted(c.beliefs)
    start = sorted(ready, key=lambda b: (-c.engaged.of(b), c.key[b]))[:MINE_START]
    o = [root_head(T, [('Home', 'index.html'), (T, '')], main_class='index')]
    o.append(f'<h1>{T}</h1>' + deck('Answer the arguments, say what you value, and see what follows.', jump='About this page'))
    o.append('<noscript><p class="take">Working out a conclusion here needs scripts turned on. Every argument can be read without them, from '
             '<a href="all.html">Scores</a>.</p></noscript>')
    o.append('<div id="mine-app" hidden>')
    o.append('<p class="take" id="kept" role="status" hidden></p>')
    o.append('<div class="filter"><label for="find">Find a belief</label><input id="find" type="search" autocomplete="off"></div><div id="found" role="status"></div>')
    o.append(part('result', 'What follows', '<p class="bl" id="conclusion"></p><p class="verdict"><span class="lab">On my answers</span> <strong id="verdict"></strong></p>'
                  '<div class="bar" id="bar" role="img"></div><dl class="readout" id="parts"></dl><p class="src" id="basis"></p>'
                  '<h3 class="sub">My own view of it</h3><div id="own"></div>'
                  '<p class="src"><label><input type="checkbox" id="unanswered"> Count only what I have answered</label></p>',
                  cap='My own view is compared with the result and is never part of it. <a href="method.html#personal">How each number is worked out</a>.'))
    o.append(part('arguments', 'Reasons and evidence', '<div id="tree"></div>'))
    o.append(part('held-part', 'Beliefs that lead here', '<div id="held"></div>', cap='A belief counts here only once I answer it, in proportion to its Linkage to this conclusion.'))
    o.append(part('outcomes-part', 'Costs and benefits', '<div id="outcomes"></div>',
                  cap='Estimates are in units that do not convert into each other, so they are shown and not added. If an outcome does not serve what I mean by a value, I can change what it counts toward.'))
    o.append('<section id="values"><h2><span>What I value</span></h2>'
             '<div class="rankby" role="group" aria-label="How I say it"><label><input type="radio" name="how" value="weights"> Weigh each one</label> '
             '<label><input type="radio" name="how" value="order"> Put them in order</label></div><div id="value-list"></div>'
             '<p class="blurb">My priority is 1 when every value is weighed alike. It weighs costs and benefits and never changes what is true.</p>'
             f'<div id="meanings" hidden>{meaning_links(c)}</div></section>')
    o.append(part('why', 'Why', '<h3 class="sub">What counts most</h3><div id="influences"></div><h3 class="sub">What my values add</h3><div id="by-value"></div>'
                  '<h3 class="sub">What I am unsure of</h3><div id="unsure"></div><h3 class="sub">What would change the verdict</h3><div id="flips"></div>'
                  '<h3 class="sub">Where my answers pull apart</h3><div id="apart"></div>'))
    o.append(part('look', 'What to look into next', '<div id="ask"></div>', cap='First what could change the verdict, then what moves My score most and is least settled.'))
    o.append(part('leads-part', 'Where this belief leads', '<div id="leads"></div>', cap='My own view of this belief adds to each conclusion in proportion to its Linkage there, so one belief can count for a lot in one place and little in another.'))
    o.append(part('compare', 'Where we differ', '<p class="src" id="with"></p><div id="differ"></div><p class="acts"><label class="file">Compare with another person&rsquo;s file '
                  '<input type="file" id="compare-file" accept="application/json,.json"></label><button type="button" id="site-again" hidden>Compare with the site again</button></p>'))
    o.append('<section id="reach-part" hidden><h2><span>Conclusions my answers reach</span></h2><div id="reach"></div></section>')
    o.append('<section id="keep"><h2><span>Keep or share my answers</span></h2><p class="acts"><button type="button" id="save">Save to a file</button> '
             '<label class="file">Open a saved file <input type="file" id="open" accept="application/json,.json"></label> <button type="button" id="forget">Clear every answer</button></p></section>')
    o.append('</div>')
    o.append('<section id="start"><h2><span>Beliefs to start with</span></h2><ol class="sibs">' + ''.join(
        f'<li><a href="{PERSONAL.PAGE}?page={esc(c.key[b])}">{esc(c.standalone(b))}</a></li>' for b in start) + '</ol></section>')
    o.append(about_foot([
        ('My score', 'It adds up as the Score on a belief&rsquo;s page does, with my answers in place of the site&rsquo;s. With no answers, its '
                     'reasons and evidence come to exactly the site&rsquo;s Score.'),
        ('Kept apart', 'My answers never change a score on the site, my values never change what counts as true, and how many people agree '
                       'with something is never counted as a reason for it.'),
        ('Where they are kept', 'In this browser, on this device, and nowhere else. Save them to a file to keep them longer, move them, or let '
                                'somebody compare theirs.'),
        ('A verdict is not an order', 'It says what my answers add up to under a stated rule. If it looks wrong, one of the answers, a weight or a missing '
                                      'argument is worth another look.')],
        [('method.html#personal', 'The rule, with every number'), ('privacy.html', PRIVACY_TITLE), ('reading.html', 'How to read a belief page')], heading='About this page'))
    o.append(stamp(c) + '<script src="personal.js" defer></script>' + FOOT)
    return ''.join(o)


WARS_TITLE = 'Wars of ideas'
API_TITLE = 'API'
WAR_SHOWN = 3     # the wars a belief or claim page names among its numbers before it sends the reader to the list
WAR_ADDED = 50    # the entries a war's page lists on each side; the war's own file holds every one

def war_url(key, text=None):
    """A prefilled issue that starts a war of ideas over a page; intake writes down the Score the page has that day."""
    return f'{NEW_ISSUE}?' + _q([('template', 'war.yml'), ('labels', 'war'), ('title', f'Start a war of ideas: {clip(text or key, 110)}'),
                                 ('page', key)])

def wars_of(c):
    """Every war of ideas, with its numbers (wars.py), in the order the list shows them. Made once. `over` is the belief or claim page it is
    over; once that is gone, the page that says the same today (content/moved.csv), or None. A game has a war's address, so a war whose page
    is gone keeps its own page and file, with no Score to compare unless it ended before. A war over a page this build holds back (a draft,
    in the build that leaves drafts out) is left out with it."""
    if getattr(c, '_wars', None) is None:
        marks, recounts, today = getattr(c, 'marks', {}), getattr(c, 'recounts', {}), PRED.today_of(c)
        def pid_of(key):
            pid = c.tabs.get(key)
            return pid if pid is not None and pid in c.specs and c.kind(pid) in ('belief', 'claim') else None
        def score_of(key):
            pid = pid_of(key)
            return score_value(c, pid) if pid is not None else None
        def over(key):
            pid = pid_of(key)
            return pid if pid is not None else pid_of(getattr(c, 'moved', {}).get(key))
        c._wars = WARS.ranked([dict(WARS.reading(r, today, score_of, lambda k, d: marks.get((k, d)), lambda war: recounts.get(RECOUNT.war(war), ())),
                                    over=over(r['page']), gone=pid_of(r['page']) is None)
                               for r in getattr(c, 'wars', []) if r['page'] not in getattr(c, 'held_back', ())])
    return c._wars

def war_num(v):
    """A Score or a change on a war's page: signed, and blank when there is none (the page was gone on the war's last day)."""
    return sf(v) if v is not None else ''

def strength_words(w):
    """Both sides' Player strength, in words."""
    s = w['strength']
    return f'{s["for"]:,} for and {s["against"]:,} against' if s else ''

def rule_change(w):
    """How far changes in how Scores are counted have moved the Score of a war's page while it ran, which its Change leaves out;
    blank for a war none has moved, and for one with no Change."""
    return f'{sf(w["left_out"])}, left out of Change' if w['left_out'] and w['change'] is not None else ''

def war_note(w):
    """What a war says of its Scores when the page it began on is gone or is another one now, and when there is none to compare with the
    one it started at; blank for any other."""
    went = '' if not w['gone'] else 'The page this war began on is ' + ('gone' if w['over'] is None else 'now the one above')
    if w['score'] is not None: return f'{went}. The Scores here are the ones it had before.' if went else ''
    if w['state'] == WARS.ENDED: return (f'{went} and' if went else 'The page this war is over') + ' had no Score on the last day of the war, so there is nothing to compare.'
    return went + ('' if w['over'] is None else ', which has a Score of its own') + ', so there is nothing to compare.'

def war_dates(w):
    """The day a war started and, when it has a last day, the day it ends or ended."""
    return f'Started {w["started"]}' + (f' · {"Ended" if w["state"] == WARS.ENDED else "Ends"} {w["ends"]}' if w['ends'] else '')

def wars_line(c, pid):
    """What a belief or claim page says of wars of ideas among its numbers: the wars over it, each with both sides'
    Player strength, and the link that starts one. A page with many names the first few and the list."""
    key = c.key[pid]; mine = [w for w in wars_of(c) if w['page'] == key]
    start = github_link([('template', 'war.yml'), ('page', key)], 'Start another' if mine else 'Start a war of ideas')
    rules = '<a href="../method.html#wars">The rules</a>.'
    if not mine:
        return f'{start} over this Score. {rules}'
    def when(w): return f'started {w["started"]}' + (f', {"ended" if w["state"] == WARS.ENDED else "ends"} {w["ends"]}' if w['ends'] else '')
    said = [f'<a href="../w/{esc(w["war"])}.html">War {esc(w["war"])}</a>, {when(w)}'
            + (f': Player strength {strength_words(w)}' if w['strength'] else '') for w in mine[:WAR_SHOWN]]
    more = f' More on <a href="../wars.html">{WARS_TITLE}</a>.' if len(mine) > WAR_SHOWN else ''
    return '. '.join(said) + f'.{more} {start}. {rules}'

WAR_RULE = (f'Player strength = {WARS.BASE:,} + {WARS.PER_POINT} &times; Change for the side for it, and {WARS.BASE:,} &minus; {WARS.PER_POINT} '
            f'&times; Change for the side against it, never below {WARS.FLOOR}.')

# the parts of a page a Score reads: (section, side) of an entry -> (where its line is in Corpus.stats, what it is called, which
# way it pushes the page it is listed on). An interest is listed on an importance page, and raises the importance of a reason.
READ_BY_A_SCORE = {('argument', 'agree'): ('agree', 'reason', 1), ('argument', 'disagree'): ('disagree', 'reason', -1),
                   ('evidence', 'agree'): ('for', 'finding', 1), ('evidence', 'disagree'): ('against', 'finding', -1),
                   ('prediction', 'agree'): ('pt', 'prediction', 1), ('prediction', 'disagree'): ('pf', 'prediction', -1),
                   ('interest_listing', ''): ('interests', 'interest', 1)}
# the pages an entry names that its weight is worked out from: the claim itself, and the pages that argue what it is multiplied by
WEIGHED_BY = ('claim', 'link', 'imp', 'uniq', 'bearing')

def read_by_a_score(c):
    """{page: [(an entry's place in the tables, the entry, its line in Corpus.stats and its place there, what it is called, which way
    it pushes the page)]}, for every entry a Score reads. A premise the page cannot stand without is on no line of a Score, but it can
    hold the page's truth down, so it is here with None for its line, and so is a necessary helping argument, which can hold a linkage
    down. Made once."""
    if getattr(c, '_read', None) is None:
        c._read, n = {}, collections.Counter()
        for i, e in enumerate(c.rows[1]):
            part = READ_BY_A_SCORE.get((e.get('section'), e.get('side') or ''))
            # a reason that something matters more or less is read by a Score where the importance page counts it
            if part and e.get('section') == 'argument' and e['page'] in c.tabs and c.kind(c.tabs[e['page']]) == 'importance' and not c.from_the_day(c.tabs[e['page']]): part = None
            if part:
                line, kind, way = part
                c._read.setdefault(e['page'], []).append((i, e, (line, n[e['page'], line]), kind, way)); n[e['page'], line] += 1
            elif e.get('section') == 'component' and IT.parse_extra(e.get('extra')).get('lb', '').upper() == 'Y':
                c._read.setdefault(e['page'], []).append((i, e, None, 'premise', 1))
            elif (e.get('section'), e.get('side')) == ('assumption', 'agree') and c.link_counts(c.tabs.get(e['page'])):
                c._read.setdefault(e['page'], []).append((i, e, None, 'helping argument', 1))
    return c._read

def rests_on(c, key):
    """{page: (the fewest steps to it from `key`, the ways it pushes that page's Score, 1 for and -1 against)}: every page the Score of
    `key` is worked out from, `key` itself first. A page read by entries on both sides, such as an interest they all serve, pushes both."""
    out, level, steps = {key: (0, {1})}, [(key, 1)], 0
    while level:
        steps, beneath = steps + 1, []
        for page, way in level:
            for _, e, line, part, part_way in read_by_a_score(c).get(page, ()):
                if line is None and page == key: continue      # a premise holds down a page's own truth, which its own Score does not read
                for col in WEIGHED_BY:
                    k = e.get(col)
                    if k not in c.tabs: continue
                    # a reason that a helping argument is needed tightens its hold on the linkage, and one that it is not loosens it
                    to = part_way * way * (-1 if col == 'link' and part == 'helping argument' else 1)
                    ways = out.setdefault(k, (steps, set()))[1]
                    if to not in ways: ways.add(to); beneath.append((k, to))
        level = beneath
    return out

def added_since(c, w):
    """Every entry filed on a war's page, or on a page its Score rests on, while the war ran: what the entry is, the page it is listed
    on, its Total score as that page shows it, and the side of the war it was filed for. A reason against a reason to agree is
    against the belief, and an entry on a page that both sides rest on is on both. What was filed on the war's own page, which is
    what its Score adds up, comes first, then what was filed a step beneath it and so on, the heaviest first at each step.

    The side an entry was filed for is not always the way it moved the Score: a recorded result turns most of what either side
    files to the side it came out on, and an objection to a reason that already counts below 0 helps the side that reason is on.

    An entry is the war's when it is past the count the tables held as the war began, because entries are only ever appended. A
    war that is over stops at the count they held when its last day ended (history.entries_at); until the record has reached
    that day, at the entries dated after it. Nothing is filed on a page that is gone, or beneath it."""
    if w.get('entries') is None or w['page'] not in c.tabs: return []
    over = w['state'] == WARS.ENDED
    end = HISTORY.entries_at(c.history_days, w['ends']) if over else None
    out = []
    for key, (steps, ways) in rests_on(c, w['page']).items():
        pid = c.tabs[key]
        for i, e, line, kind, part_way in read_by_a_score(c).get(key, ()):
            if line is None or i < w['entries'] or (end is not None and i >= end): continue
            d = dict(id=c.tabs.get(e.get('claim')), text=e.get('text'), source=e.get('source'), **IT.parse_extra(e.get('extra')))
            if over and end is None and (d.get('added') or '') > w['ends']: continue
            rows = c.stats(pid)['rows'].get(line[0]); r = rows[line[1]] if rows else None
            counting = r is not None and 'weight' in r
            # a page that counts every reason shows a weight, which its side signs; any other shows it signed already
            total = counted_weight(r) if counting else r['score'] if r is not None else None
            out.append(dict(d=d, on=pid, steps=steps, kind=kind, own='for' if part_way > 0 else 'against',
                            side='both' if len(ways) > 1 else 'for' if part_way in ways else 'against',
                            total=total, shown=f2(total) if counting else sf(total),
                            pull=0.0 if total is None else total if counting else total * part_way))
    return sorted(out, key=lambda x: (x['steps'], x['total'] is None, -x['pull'], c.rowtext(x['d'])))

def render_war(c, w, title):
    """One war of ideas: what it is over, the Score it started at, the Score it is compared with, each side's Player
    strength, and what has been added since it began. Every war's page is this template and differs only in its numbers."""
    pid = w['over']; name = c.standalone(pid) if pid is not None else w['page']; ended = w['state'] == WARS.ENDED
    head = f'<a href="../p/{c.href(pid)}">{esc(name)}</a>' if pid is not None else esc(name)
    o = [root_head(f'War of ideas {w["war"]}: {name}', [('Home', '../index.html'), (WARS_TITLE, '../wars.html'), (f'War {w["war"]}', '')],
                   up='../', main_class='index')]
    o.append(f'{kind_label(c, "war", "War of ideas")}<h1>{head}</h1>')
    o.append(f'<p class="meta">War {esc(w["war"])} · {war_dates(w)}</p>')
    read = [('Score at the start', war_num(w['start'])),
            ('Score at the end' if ended else 'Score', war_num(w['score'])),
            ('Rule change', rule_change(w)),
            ('Change', war_num(w['change'])),
            ('Player strength', strength_words(w))]
    o.append('<dl class="readout">' + ''.join(f'<dt>{esc(k)}</dt><dd>{v}</dd>' for k, v in read if v) + '</dl>'
             + (f'<p class="facts">{war_note(w)}</p>' if war_note(w) else '')
             + f'<p class="blurb">{WAR_RULE} <a href="../method.html#wars">The rules</a>.</p>')
    go, noun = [], 'belief' if pid is not None and c.kind(pid) == 'belief' else 'claim'
    if not w['gone']:
        go.append((f'../p/{c.href(pid)}#take-part', f'Add to this {noun}'))
        if score_history(c, pid): go.append((f'../p/{c.href(pid)}#history', 'Score History'))
    data = f'../{API.DIR}wars/{w["war"]}.json'
    go += [(data, 'This war as data'), ('../api.html', API_TITLE)]
    o.append('<p class="views">' + ' · '.join(f'<a href="{esc(h)}">{esc(t)}</a>' for h, t in go) + '</p>')
    added = added_since(c, w)
    if added:
        H = Html(c, '../p/', '../')
        sides = {s: [x for x in added if x['side'] in (s, 'both')] for s in ('for', 'against')}
        def filed(rows):
            if not rows: return ''
            h = ['<table class="scored"' + (f' data-of="{len(rows)}"' if len(rows) > WAR_ADDED else '')
                 + '><thead><tr><th class="rk">#</th><th>Added</th><th>Total score</th></tr></thead><tbody>']
            for i, x in enumerate(rows[:WAR_ADDED], 1):
                # an entry beneath the belief says which page it was filed on, and as what
                on = '' if x['on'] == pid else f'<div class="src">{x["kind"].capitalize()} {x["own"]}: {H.a(x["on"], strip_period(c.standalone(x["on"])))}</div>'
                h.append(f'<tr><td class="rk">{i}</td><td class="t">{H.rowtext(x["d"])}{on}</td><td class="sc">{x["shown"]}</td></tr>')
            return ''.join(h) + '</tbody></table>'
        cut = (f'<p class="more"><a href="{esc(data)}">All of them in this war as data &rarr;</a></p>'
               if any(len(x) > WAR_ADDED for x in sides.values()) else '')
        o.append(H.section('Added Since the War Began', f'Filed on the {noun}, or on a page beneath it, while the war ran. Total score is what each counts for on the page '
                           'it was filed on.', GUIDE.link('war-page'), anchor='added', raw=True)
                 + two_sided(H, c, f'For the {noun}', f'Against the {noun}', filed(sides['for']), filed(sides['against'])) + cut + '</section>')
    o.append(stamp(c, up='../') + FOOT)
    return ''.join(o)

def render_wars(c, title):
    """Every war of ideas, as {file: page}: the running wars first and then the ended ones, within each the war with
    the largest Change first, up or down, a hundred to a file (flow_parts). No file is written while no war has been started."""
    ws = wars_of(c)
    if not ws: return {}
    listed = [('running', [w for w in ws if w['state'] == WARS.RUNNING]), ('ended', [w for w in ws if w['state'] == WARS.ENDED])]
    pages, where = flow_parts('wars', 'Wars', 'running first, and the largest Change first', listed)
    heads = {'running': 'Running', 'ended': 'Ended'}
    def table(rows, first, ended):
        h = ['<table class="scored"><thead><tr><th class="rk">#</th><th>Belief or claim</th><th>Score at the start</th>'
             f'<th>{"Score at the end" if ended else "Score"}</th><th>Change</th><th>Player strength</th></tr></thead><tbody>']
        for i, w in enumerate(rows, first):
            pid = w['over']; name = f'<a href="p/{c.href(pid)}">{esc(c.standalone(pid))}</a>' if pid is not None else esc(w['page'])
            under = (f'<div class="src"><a href="w/{esc(w["war"])}.html">War {esc(w["war"])}</a> · {war_dates(w)}'
                     + (f' · Rule change {rule_change(w)}' if rule_change(w) else '') + (' · Began on a page that is now this one' if w['gone'] and pid is not None else '') + '</div>')
            h.append(f'<tr><td class="rk">{i}</td><td class="t">{name}{under}</td>'
                     f'<td>{war_num(w["start"])}</td><td>{war_num(w["score"])}</td><td>{war_num(w["change"])}</td>'
                     f'<td class="sc">{strength_words(w)}</td></tr>')
        return ''.join(h) + '</tbody></table>'
    about = about_list('wars', [
        ('Player strength', WAR_RULE + ' A Score is compared at the two decimals a page shows, so a strength is a whole number.'),
        ('Rule change', 'What a change in how Scores are counted did to the Score with nobody having filed anything. Change leaves it out '
                        '(<a href="method.html#recounts">how that is found</a>).'),
        ('How a war is fought', 'A strength moves only with what is filed on the page or on a page beneath it, such as a reason, a finding or a '
                                'prediction added. Each counts from the day it is posted and is argued down like any other.'),
        ('A war with a last day', 'Once that day is over the war is fixed at the Score the page had on it, written down by a job that runs daily.'),
        ('Starting one', GITHUB_FORM % 'The link among the numbers on every belief and claim page'),
        ('For a game', f'Every war is a file a game or any other program can read, and once a day is enough. <a href="api.html">{API_TITLE}</a> lists the addresses.')],
        [('api.html', API_TITLE)])
    out, place = {}, {}
    for i, pg in enumerate(pages):
        here = pg['file']
        o = [list_head(pages, i, WARS_TITLE, WARS_TITLE), list_h1(pages, i, WARS_TITLE)]
        o.append(deck('Each war is over one belief or claim. Both sides start level; one gains as its Score rises, the other as it falls.'))
        if len(where) > 1:
            o.append('<p class="facts">' + ' · '.join(f'<a href="{"" if where[k] == here else where[k]}#{k}">{heads[k]}</a>' for k, _ in listed if k in where) + '</p>')
        o.append('<div>' + pager(pages, i))
        for key, rows, continued in pg['parts']:
            first = place.get(key, 1); place[key] = first + len(rows)
            o.append(f'{part_head(key, heads[key], continued)}{table(rows, first, key == "ended")}</section>')
        o.append(pager(pages, i, 'Pages of this list, at its foot') + '</div>')
        o.append(about)
        o.append(stamp(c) + FOOT)
        out[here] = ''.join(o)
    return out

def steady_score(c, b):
    """The Score a belief's record ends at, less what every change in how Scores are counted has done to it since the record
    began (recount.py), so it moves only with what is filed. None until the belief is recorded."""
    lines = c.history.get(c.key[b]) or []
    if not lines or lines[-1].score is None: return None
    return MARKET.shown(lines[-1].score - RECOUNT.left_out(c.recounts.get(RECOUNT.belief(c.key[b]), ())))

def api_files(c):
    """Every file under api/v1/ (site_api.py), as {path under the site: data}: every belief with its Score, in the
    order the list of beliefs shows them, and every war of ideas."""
    beliefs = [dict(key=c.key[b], statement=c.standalone(b), score=MARKET.shown(score_value(c, b)), truth=round(c.truth(b), 4),
                    topic=(c.topics.get(c.topic_of(b)) or {}).get('name') or None, complete=bool(c.complete(b)),
                    history=[(l.day, l.score) for l in c.history.get(c.key[b], [])], steady=steady_score(c, b))
               for b in best_beliefs(c)]
    wars = [WARS.as_json(w, *((c.standalone(w['over']), c.kind(w['over']), c.key[w['over']]) if w['over'] is not None else (None, None, None)),
                         PUBLIC, RECOUNT.as_json) for w in wars_of(c)]
    added = {w['war']: [dict(key=c.key.get(x['d'].get('id')), statement=c.rowtext(x['d']), kind=x['kind'], side=x['side'], listed_on=c.key[x['on']],
                             total_score=None if x['total'] is None else MARKET.shown(x['total']),
                             added_by=x['d'].get('added_by') or None, added=x['d'].get('added') or None) for x in added_since(c, w)]
             for w in wars_of(c)}
    return API.files(PUBLIC, NEW_ISSUE, c.prov.get('rev') or None, c.prov.get('date') or None, beliefs, wars, [d[0] for d in c.history_days], added)

def render_api(c, title):
    """The reference page for the files a game or program reads (site_api.py): every address, every field, the rule for
    Player strength, how a war is started, and a few lines that read one. It is written from the same lists the files
    are checked against."""
    at = PUBLIC + API.DIR
    def table(rows, first='Field'):
        # a field's name is short and stays on one line; an address is long and may break anywhere
        return (f'<table class="plain{" fields" if first == "Field" else ""}"><thead><tr><th>{first}</th><th>What it holds</th></tr></thead><tbody>'
                + ''.join(f'<tr><td class="t"><code>{esc(a)}</code></td><td class="u">{b}</td></tr>' for a, b in rows) + '</tbody></table>')
    def code(text): return f'<pre class="brief"><code>{esc(text)}</code></pre>'
    o = [root_head(API_TITLE, [('Home', 'index.html'), ('Method', 'method.html'), (API_TITLE, '')], main_class='index')]
    o.append(f'<p class="kind">Idea Stock Exchange</p><h1>{API_TITLE}</h1>')
    o.append(deck('Every belief\'s Score and every war of ideas, as files a game or any other program reads.', 'About these files'))
    parts = [('addresses', 'Addresses'), ('strength', 'Player strength'), ('start', 'Starting a war'), ('war', 'A war of ideas'),
             ('beliefs', 'Every belief'), ('history', 'Score History'), ('index', 'Where everything is'), ('reading', 'Reading a war from a game'),
             ('character', 'A character with several abilities')]
    o.append('<p class="facts">' + ' · '.join(f'<a href="#{a}">{t}</a>' for a, t in parts) + '</p>')
    o.append('<section id="addresses"><h2><span>Addresses</span></h2>'
             + table([(at + a, b) for a, b in API.ADDRESSES] + [(PUBLIC + 'p/{key}.json', 'Everything worked out for one page, a claim as well as a belief. Its Score, at the two decimals its page shows, is at score.shown.')], 'Address')
             + '<p class="blurb">{war} is a war&rsquo;s number and {key} the last part of a page&rsquo;s address. Every file under '
               f'<code>{API.DIR}</code> carries ' + ' and '.join(f'<code>{a}</code>' for a, _ in API.EVERY_FILE)
               + ', the revision and the day its numbers are as of.</p></section>')
    o.append('<section id="strength"><h2><span>Player strength</span></h2>'
             '<p class="form"><span class="lab">Change</span> Score &minus; Score at the start &minus; Rule change</p>'
             f'<p class="form"><span class="lab">For it</span> {WARS.BASE:,} + {WARS.PER_POINT} &times; Change, never below {WARS.FLOOR}</p>'
             f'<p class="form"><span class="lab">Against it</span> {WARS.BASE:,} &minus; {WARS.PER_POINT} &times; Change, never below {WARS.FLOOR}</p>'
             '<p class="blurb">Both Scores are taken at the two decimals a page shows, so a strength is a whole number and moves one point for '
             'every hundredth of a point of Change. Rule change is what a change in how Scores are counted did to the Score, and is 0 until one is met '
             '(<a href="method.html#recounts">how that is found</a>). <a href="method.html#wars">The rules</a>.</p></section>')
    o.append('<section id="start"><h2><span>Starting a war</span></h2><p class="blurb">Every belief and claim page has a link among its numbers that '
             'starts a war of ideas over it. ' + GITHUB_FORM % 'It' + ' The Score the page has that day is written down as the starting '
             f'line, the war gets a number, and its file is at <code>{esc(at)}wars/{{war}}.json</code> from the next build of the site, usually '
             'within the hour. A war may be given a last day. A program that keeps its own starting line needs no war: it keeps a '
             'belief&rsquo;s <code>steady_score</code>, and its Change is <code>steady_score</code> now less the one it kept, with every rule '
             'change already out of it, as in <a href="#character">a character</a>.</p></section>')
    o.append('<section id="war"><h2><span>A war of ideas</span></h2>' + table(API.WAR_FIELDS + API.ITS_OWN_FILE)
             + f'<p class="blurb"><code>{esc(at)}wars.json</code> holds every war in this shape under <code>wars</code>, running wars first. '
               'It and a war&rsquo;s own file also carry <code>strength_rule</code>, the rule as <code>index.json</code> gives it.</p></section>')
    o.append('<section id="beliefs"><h2><span>Every belief</span></h2>' + table(API.BELIEF_FIELDS)
             + f'<p class="blurb">One of these for each belief, under <code>beliefs</code> in <code>{esc(at)}beliefs.json</code>.</p></section>')
    o.append('<section id="history"><h2><span>Score History</span></h2>' + table(API.HISTORY_FIELDS)
             + f'<p class="blurb">One of these for each belief, under <code>beliefs</code> in <code>{esc(at)}history.json</code>. The file also carries '
             + ' and '.join(f'<code>{a}</code>' for a, _ in API.WITH_THE_HISTORY) + ', the first and the last day recorded. Every day is counted by the rule the Score '
               'uses now (<a href="' + GUIDE.PAGE + '#history">how the record is made</a>), so two days read from one copy of the file are counted by one rule. When the '
               'rule changes both are worked out again, and how far apart they are can change with it, so a game keeps <code>steady_score</code>, as '
               'in <a href="#character">the sample below</a>. A claim&rsquo;s record is under <code>score_history</code> in its page&rsquo;s own file, with no <code>steady_score</code>, so a game over a claim starts a war and reads that.</p></section>')
    o.append('<section id="index"><h2><span>Where everything is</span></h2>' + table(API.INDEX_FIELDS) + '</section>')
    js = (f"const war = await (await fetch('{at}wars/WAR.json')).json();\n"
          "const mine = war.player_strength ? war.player_strength.for : null;   // or .against\n"
          "// war.state is 'running' or 'ended'; war.built_on is the day the numbers are as of")
    py = ("import json, urllib.request\n"
          f"war = json.load(urllib.request.urlopen('{at}wars/WAR.json'))\n"
          "mine = war['player_strength']['for'] if war['player_strength'] else None")
    # each sample is under a heading that names it, and the one caption follows them, where blurbs_below would put it anyway
    o.append('<section id="reading"><h2><span>Reading a war from a game</span></h2>'
             '<h3 class="sub">In a browser, or a game engine that runs JavaScript</h3>' + code(js)
             + '<h3 class="sub">In Python</h3>' + code(py)
             + '<p class="blurb">Put the war&rsquo;s number where WAR is. A war&rsquo;s number is on its page and in the reply to the form '
               'that started it.</p></section>')
    # a character needs no war: the game keeps each ability's belief, side and starting number, and the rule is the same one. The
    # number is the one that a change in how Scores are counted does not move, so no such change makes every character jump.
    # test_wars.py runs the Python against the files of a build, so the sample cannot drift from the rule or the fields.
    cjs = ("// kept by the game from the day the character was made: each ability's belief, side, and the belief's steady_score that day\n"
           "const abilities = {strength: ['KEY1', 'for', 0.00], speed: ['KEY2', 'against', 0.00], recovery: ['KEY3', 'for', 0.00]};\n"
           f"const read = async f => (await fetch('{at}' + f)).json();\n"
           "const rule = (await read('index.json')).strength_rule;\n"
           "const scores = Object.fromEntries((await read('history.json')).beliefs.map(b => [b.key, b.steady_score]));\n"
           "const character = {};\n"
           "for (const [name, [key, side, start]] of Object.entries(abilities)) {\n"
           "  if (scores[key] == null) { character[name] = null; continue; }   // the belief is gone, or has no Score recorded yet\n"
           "  const gained = Math.round(rule.per_point * (scores[key] - start));\n"
           "  character[name] = Math.max(rule.floor, rule.base + (side === 'for' ? gained : -gained));\n"
           "}")
    cpy = ("import json, urllib.request\n"
           "# kept by the game from the day the character was made: each ability's belief, side, and the belief's steady_score that day\n"
           "abilities = {'strength': ('KEY1', 'for', 0.00), 'speed': ('KEY2', 'against', 0.00), 'recovery': ('KEY3', 'for', 0.00)}\n"
           f"read = lambda f: json.load(urllib.request.urlopen('{at}' + f))\n"
           "rule = read('index.json')['strength_rule']\n"
           "scores = {b['key']: b['steady_score'] for b in read('history.json')['beliefs']}\n"
           "character = {}\n"
           "for name, (key, side, start) in abilities.items():\n"
           "    if scores.get(key) is None: character[name] = None; continue   # the belief is gone, or has no Score recorded yet\n"
           "    gained = round(rule['per_point'] * (scores[key] - start))\n"
           "    character[name] = max(rule['floor'], rule['base'] + (gained if side == 'for' else -gained))")
    o.append('<section id="character"><h2><span>A character with several abilities</span></h2>'
             '<h3 class="sub">In a browser, or a game engine that runs JavaScript</h3>' + code(cjs)
             + '<h3 class="sub">In Python</h3>' + code(cpy)
             + f'<p class="blurb">Give each ability a belief of its own and a side. Every ability starts at {WARS.BASE:,} on the day the character '
               'is made and moves by the rule for <a href="#strength">Player strength</a>, so a character grows stronger, faster or quicker to '
               'recover as the beliefs behind it are argued up or down. Put each belief&rsquo;s key and its <code>steady_score</code> that day '
               'where KEY1 and 0.00 are. That is its Score at the end of the last day recorded, with what every change in how Scores are counted has '
               'done to it left out, so it can differ from the Score its page shows. It moves once a day at most, and a belief has none until the day after it was filed. The game keeps that list, and nothing about a character is stored here.</p></section>')
    o.append(about_foot([
        ('How often to read', 'The files change when the site is rebuilt, which happens when something is added to it and at most a few '
                              'times an hour. Reading once a day is enough for a game, and once an hour is the most that is useful. For about 20 minutes after a change in how Scores '
                              'are counted is published, a war&rsquo;s numbers can still hold what the change did. The next build leaves it out.'),
        ('What stays the same', 'An address or a field under api/v1/ is never removed or renamed and never changes what it means. A field '
                                'may be added. A change that would break a program goes under api/v2/.'),
        ('Any origin', 'The files are plain JSON served to any site, so a game in a browser reads them directly, with no key and no account.'),
        ('One way only', 'Scores go out to a game. Nothing a game does comes back, and no score reads a war.'),
        ('Everything else', 'The tables every number is worked out from, in several shapes, are listed on the Method page.')],
        [('method.html#wars', 'The rules of a war of ideas')] + ([('wars.html', WARS_TITLE)] if wars_of(c) else []) + [('method.html#data', 'The tables behind every page'),
         (BUILDERS.PAGE, 'Every file a program can read')],
        heading='About these files'))
    o.append(stamp(c) + FOOT)
    return ''.join(o)


def book_of(c):
    """The ledger against this build's scores, made once. A build with no ledger has an empty book."""
    if getattr(c, '_book', None) is None:
        def truth_of(key): return c.truth(c.tabs[key]) if key in c.tabs else None
        settled = {}
        for r in PRED.tracker(c)['resolved']:
            if r['outcome'] in ('came true', 'did not'): settled[c.key[r['page']]] = 'agree' if r['outcome'] == 'came true' else 'disagree'
        marks, recounts = getattr(c, 'marks', {}), getattr(c, 'recounts', {})
        c._book = MARKET.Book(getattr(c, 'stakes', []), truth_of, settled.get, lambda key, due: marks.get((key, due)),
                              lambda key, due, commit: RECOUNT.left_out(recounts.get(RECOUNT.pool(key, due, commit), ())))
    return c._book

def accounts_table(c, book):
    """Who holds what: every account that has put play money anywhere, by what it is worth today."""
    if not book.accounts: return ''
    o = [H_section_plain('Accounts', f'Every account starts with {play(MARKET.START)} play dollars. Holdings are marked at today&rsquo;s price; a bet is counted at '
                         'what was put in until it settles. Made on shares sold is what sales brought in over what those shares cost. Worth today is '
                         'cash plus holdings plus open bets.', 'accounts')]
    o.append('<table class="scored"><thead><tr><th class="rk">#</th><th>Who</th><th>Cash</th><th>In shares, at cost</th><th>Shares, worth today</th>'
             '<th>Made on shares sold</th><th>In open bets</th><th>Won and lost on bets</th><th>Worth today</th></tr></thead><tbody>')
    for i, (login, a) in enumerate(sorted(book.accounts.items(), key=lambda kv: (-kv[1]['net'], kv[0])), 1):
        who = user_slug(login)
        name = f'<a href="u/{who}.html">{esc(person_name(c, who))}</a>' if who in getattr(c, 'people', []) else esc('@' + login)
        o.append(f'<tr><td class="rk">{i}</td><td class="t">{name}</td><td>{play(a["cash"])}</td><td>{play(a["holdings_cost"])}</td>'
                 f'<td>{play(a["holdings_worth"])}</td><td>{smoney(a["realized"])}</td><td>{play(a["at_stake"])}</td><td>{smoney(a["won"] - a["lost"])}</td><td class="sc">{play(a["net"])}</td></tr>')
    return ''.join(o) + '</tbody></table></section>'

def render_invest(c, title):
    """The investing view, as {file: page}: what a share in each belief costs today, and the play money put in for and
    against it, a hundred beliefs to a file; the claims with money in them and the accounts close the last file."""
    book = book_of(c); tot = book.totals()
    def inv(b): return book.invested(c.key[b])
    bs = sorted(c.beliefs, key=lambda b: (-(inv(b)['agree'] + inv(b)['disagree']), -abs(c.truth(b) - 0.5), not c.complete(b), c.standalone(b).lower()))
    # the three columns of money are drawn once somebody has invested, and nothing here speaks of buyers before then
    money = bool(tot['invested'])
    pages = one_list('invest', 'Beliefs', ('the most money in them first, then ' if money else '') + 'the price furthest from an even split' + ('' if money else ' first'), bs)
    def section(pg, i):
        o = [H_section_plain('Every belief, with what a share costs today', (
            'The beliefs with the most money in them come first, then the beliefs whose price has moved furthest from an even split. Worth '
            'today is what the shares bought so far would cost at today&rsquo;s price. ' if money else
            'The beliefs whose price has moved furthest from an even split come first. ')
            + 'Any claim can be invested in, not only a belief: the links are on its own page.', 'beliefs'), pager(pages, i)]
        o.append('<table class="scored"><thead><tr><th class="rk">#</th><th>Belief</th><th>A share for</th><th>A share against</th>'
                 + ('<th>Invested for</th><th>Invested against</th><th>Worth today</th>' if money else '') + '</tr></thead><tbody>')
        for n, b in enumerate(pg['rows'], pg['first']):
            x = inv(b); t = c.truth(b)
            who = f', by {x["people"]} account{"s" if x["people"] != 1 else ""}' if x['people'] else ''
            under = f'<div class="src">Buy shares: {stake_links(c, b, "invest", ("for", "against"))}{who}.{sell_links(c, b, x)}</div>'
            held = (f'<td>{play(x["agree"])}</td><td>{play(x["disagree"])}</td><td>{play(x["worth_agree"] + x["worth_disagree"])}</td>' if x['people']
                    else '<td></td><td></td><td></td>') if money else ''
            o.append(f'<tr><td class="rk">{n}</td><td class="t"><a href="p/{c.href(b)}">{esc(c.standalone(b))}</a>{draft_mark(c, b)}{under}</td>'
                     f'<td class="sc">{f2(MARKET.price(t, "agree"))}</td><td>{f2(MARKET.price(t, "disagree"))}</td>{held}</tr>')
        o.append('</tbody></table>' + pager(pages, i, 'Pages of this list, at its foot') + '</section>')
        return ''.join(o)
    other = sorted((k for k in book.holdings if k not in {c.key[b] for b in c.beliefs}), key=lambda k: -(book.invested(k)['agree'] + book.invested(k)['disagree']))
    tail = []
    if other:
        tail.append(H_section_plain('Claims with money in them', 'Reasons, findings and other claims somebody has invested in, most money first.', 'claims'))
        tail.append('<table class="scored"><thead><tr><th class="rk">#</th><th>Claim</th><th>A share for</th><th>A share against</th><th>Invested for</th>'
                    '<th>Invested against</th><th>Worth today</th></tr></thead><tbody>')
        for i, k in enumerate(other, 1):
            x = book.invested(k)
            if k in c.tabs:
                p = c.tabs[k]; t = c.truth(p)
                name = f'<a href="p/{c.href(p)}">{esc(c.standalone(p))}</a>'; pa, pd = f2(MARKET.price(t, 'agree')), f2(MARKET.price(t, 'disagree'))
            else:
                name = f'{esc(k)}<div class="src">This page is not in this build of the site, so its holdings are counted at what was paid.</div>'; pa = pd = ''
            tail.append(f'<tr><td class="rk">{i}</td><td class="t">{name}</td><td class="sc">{pa}</td><td>{pd}</td><td>{play(x["agree"])}</td>'
                        f'<td>{play(x["disagree"])}</td><td>{play(x["worth_agree"] + x["worth_disagree"])}</td></tr>')
        tail.append('</tbody></table></section>')
    tail.append(accounts_table(c, book))
    about = about_list('invest', [
        ('The price of a share', 'On a stock exchange a share costs what the crowd will pay. Here it costs what the argument is worth: one share <em>for</em> a belief '
                                 'costs its truth score in play dollars, and one share <em>against</em> costs the rest of the dollar.'),
        ('What moves a price', 'Only the truth score moving. Money never moves a price. A truth score moves on a better reason, a finding, or showing that something already listed is false. '
                               'A change in how truth scores are counted can move it too.'),
        ('How to profit', 'Spot an argument the page has not caught up with, add it, and sell when the truth score has moved.'
                          + ('' if tot['invested'] else ' The beliefs still at 0.50 are waiting for an argument that settles something, which is where the first investor has the most to gain.')),
        ('Play money', f'Every account starts with {play(MARKET.START)} play dollars. Nothing can be paid in or taken out, and no amount invested or bet moves a score.'),
        ('Buying and selling', GITHUB_FORM % 'Each for, against and sell link' + ' An account here is that GitHub login.'),
        ('What this is not', 'The price says what the argument on the page is worth, not what people expect. What people expect is on '
                             '<a href="bets.html">Betting</a>, where the money sets the odds.')],
        [('onesided.html', ONESIDED_TITLE)])
    asks = VIEW_ASKS['invest.html'] if money else 'What does a share in it cost today?'
    return list_files(c, pages, 'Investing', 'Investing', deck(asks), section, about, view=True, last_only=''.join(tail))

# The owner, December 2026: Kalshi and Polymarket "just bet on what will happen. I want to have our site argue about what
# SHOULD happen." The issues are ranked by the money bet on them, never by a choice made here (issues.py).
SHOULD_TITLE = 'What should happen'
SHOULD_MEANS = 'what-political-party-do-means'     # the belief that argues what "should" means for a party
SHOULD_BET = 'prediction-markets-let-people-bet'     # and the one that argues whether an exchange should take bets on a Score
MISSED_SHOWN = 20

def dollars(v):
    return '' if not v else f'${v / 1e9:.1f} billion' if v >= 1e9 else f'${v / 1e6:.1f} million' if v >= 1e5 else f'${v:,.0f}'

def strongest_line(c, pid, side):
    """The argument with the largest Total score on one side of a belief, as a link, or '' where the side has none."""
    pairs = list(zip(c.specs[pid]['args'][side], c.stats(pid)['rows'][side]))
    if not pairs: return ''
    d = max(pairs, key=lambda x: TALLY.weight(x[1]))[0]
    words = esc(strip_period(c.rowtext(d)))
    return f'<a href="p/{c.href(d["id"])}">{words}</a>' if is_page(d.get('id')) else words

def issue_market(m, today):
    """One market on an issue: its title there, the dollars bet, and a button for its price while it is open."""
    shut = m['closes'] < today.isoformat()
    money = dollars(m['volume'])
    return (f'<a href="{esc(m["address"])}"{LEAVES}>{esc(m["title"])}</a> ({EXCH.EXCHANGES[m["exchange"]]["name"]}'
            + (f', {money}' if money else '') + (', closed' if shut else '') + ')'
            + (f'<span data-card="{esc(EXCH.card(m))}"></span>' if EXCH.card(m) and not shut else ''))

def render_should(c, title):
    """The issues the exchanges take the most bets on, each with the belief here that argues what should happen; then
    every page a market asks the question of, to set its Truth beside the price; then the predictions that missed."""
    if not c.issues: return {}
    today = PRED.today_of(c)
    o = [root_head(SHOULD_TITLE, [('Home', 'index.html'), (SHOULD_TITLE, '')], main_class='index'), f'<h1>{SHOULD_TITLE}</h1>']
    o.append(deck('Kalshi and Polymarket take bets on what will happen. These pages argue what should.'))
    o.append('<section id="issues"><h2><span>The issues with the most money bet on them</span></h2><table class="scored"><thead><tr><th class="rk">#</th>'
             '<th>What should happen</th><th>Score</th><th>Bet there</th></tr></thead><tbody>')
    for i, x in enumerate(c.issues, 1):
        pid = c.tabs[x['page']]
        under = [f'{esc(x["issue"])}. What will happen: ' + ' · '.join(issue_market(m, today) for m in x['markets'])]
        for side, name in (('agree', 'Strongest argument for'), ('disagree', 'Strongest argument against')):
            best = strongest_line(c, pid, side)
            if best: under.append(f'{name}: {best}')
        now = book_of(c).line(x['page'], bet_month(c)[1])
        began = pool_line(now) if now else sf(began_at(c, x['page']))
        bet = (f'Bet that this Score ends {bet_month(c)[0]} {score_bet_links(c, pid)} than {began}, where it began' if MARKET.takes_bets(today) else
               f'Bets for {bet_month(c)[0]} are closed, and the next open on {bet_days(c)[1]}')
        under.append(bet + (f' · <a href="p/{c.href(pid)}#market-question">Market Question</a>' if ready_of(c, pid)[0] else ''))
        o.append(f'<tr id="{ISSUES.slug(x["issue"])}"><td class="rk">{i}</td><td class="t"><a href="p/{c.href(pid)}">{esc(c.standalone(pid))}</a>'
                 + ''.join(f'<div class="src">{u}</div>' for u in under)
                 + f'</td><td class="sc">{score_text(c, pid)}</td><td>{dollars(x["volume"])}</td></tr>')
    o.append('</tbody></table></section>')
    tr = PRED.tracker(c, today)
    over = {r['page'] for r in tr['resolved']}
    asked = [pid for pid in {c.tabs[m['page']] for m in c.markets if m['page'] in c.tabs} if pid not in over and c.kind(pid) in ('belief', 'claim')]
    asked.sort(key=lambda p: (-abs(round(c.truth(p), 2) - 0.5), c.standalone(p)))
    if asked:
        o.append('<section id="prices"><h2><span>Is the price right?</span></h2><p class="blurb">Set the market&rsquo;s price beside this site&rsquo;s Truth, the Truth furthest from 0.50 first. '
                 'Where the two are far apart, the page takes reasons for a higher or lower one.</p>'
                 '<table class="scored"><thead><tr><th>Question</th><th>Truth</th></tr></thead><tbody>')
        for p in asked:
            o.append(f'<tr><td class="t"><a href="p/{c.href(p)}">{esc(c.standalone(p))}</a>{market_line(c, p)}</td><td class="sc">{f2(c.truth(p))}</td></tr>')
        o.append('</tbody></table></section>')
    missed = sorted((r for r in one_per_prediction(tr['resolved']) if r['outcome'] == 'did not'), key=lambda r: r['due'] or PRED.LONG_AGO, reverse=True)
    if missed:
        o.append('<section id="missed"><h2><span>Predictions that did not come true</span></h2><p class="blurb">The latest due first.</p><table class="scored"><thead><tr><th>Prediction</th><th>Due</th></tr></thead><tbody>')
        for r in missed[:MISSED_SHOWN]:
            follows = 'true' if r['side'] == 'true' else 'false'
            o.append(f'<tr><td class="t"><a href="p/{c.href(r["page"])}">{esc(c.standalone(r["page"]))}</a><div class="src">Expected if '
                     f'<a href="p/{c.href(r["belief"])}">{esc(strip_period(c.short(r["belief"], 90)))}</a> is {follows}.</div></td><td>{r["due"].isoformat() if r["due"] else ""}</td></tr>')
        o.append('</tbody></table></section>')
    means = (f' What it means for a party is <a href="p/{c.href(c.tabs[SHOULD_MEANS])}">argued on a page of its own</a>.' if SHOULD_MEANS in c.tabs else '')
    o.append(about_list('should', [
        ('What “should” means', 'Good for whom, and over how long, is part of every argument here: a page lists the interests, the values, '
                                            'and the short and long term on both sides.' + means),
        ('Truth is not a probability', 'A price is what bettors expect. Truth is how far the evidence filed here supports the claim, and 0.50 means nothing '
                                       'sourced has moved it yet, so a gap is a question to argue and not advice to buy or sell.'),
        ('Betting on the argument', 'The two links under each belief bet play money that its Score will end the month higher or lower than it began it. Bets are taken '
                                    'from the 1st to the 15th and paid on the last day.'),
        ('Play money, for now', 'A bettor who argues can win, which is the reason to bet: it pays both sides to find the holes in the other&rsquo;s case. The pools here are play money, '
                                'and a Score is offered to an exchange only once its page has enough people and arguments to be steady (<a href="method.html#score-bets">the bar</a>).' + (f' Whether exchanges should list such a bet is <a href="p/{c.href(c.tabs[SHOULD_BET])}">argued here too</a>.' if SHOULD_BET in c.tabs else ''))],
        [('invest.html', 'Investing'), ('bets.html', 'Betting'), ('predictions.html', 'Predictions')]))
    o.append(take_part_foot('a reason for or against any of these goes on its own page.'))
    o.append(stamp(c) + FOOT)
    return {'should.html': ''.join(o)}

def should_card(c, n):
    """The home card: the issues with the most money bet on them, each with the belief that argues what should happen."""
    o = ['<table class="scored mini"><thead><tr><th class="rk">#</th><th>Issue</th><th><a href="lists.html#should">Bet there</a></th></tr></thead><tbody>']
    for i, x in enumerate(c.issues[:n], 1):
        o.append(f'<tr><td class="rk">{i}</td><td class="t"><a href="should.html#{ISSUES.slug(x["issue"])}">{esc(x["issue"])}</a></td>'
                 f'<td class="sc">{dollars(x["volume"])}</td></tr>')
    return ''.join(o) + '</tbody></table>'

def render_bets(c, title):
    """The betting view, as {file: page}: every dated prediction, the money on each side of it, and what the analysis
    says, then every pool on a Score. Overdue first, then by the date due, settled last, a hundred to a file
    (flow_parts); the accounts close the last file, where they closed the one page."""
    book = book_of(c); tr = PRED.tracker(c); today = PRED.today_of(c); tot = book.totals()
    month, this_month = bet_month(c)
    parts = (('overdue', 'overdue', 'Overdue', 'The date has passed and nobody has recorded what happened, so these pools cannot be paid out yet. '
              'Recording the outcome settles the bet.'),
             ('soon', 'soon', f'Coming due in the next {PRED.SOON} days', 'The bets closest to being settled.'),
             ('later', 'later', 'Later', 'Due after the next three months, soonest first.'),
             ('undated', 'undated', 'No date yet', 'A prediction with no date can be bet on, but nothing says when it settles.'),
             ('settled', 'resolved', 'Settled', 'An outcome is recorded on the prediction&rsquo;s page. It came true when what is '
              f'recorded weighs {PRED.SETTLED_AT:.2f} or more toward it happened, and did not when it weighs {PRED.SETTLED_AT:.2f} or more toward it did not; '
              'in between the pool stays open. The highest Truth first.'))
    on_scores = (('scores', 'On a Score', 'Will the page&rsquo;s Score end the month higher than it began it? Bets are taken from the 1st to the 15th and paid on the Score written down for the last day. Soonest first.'),
                 ('scored', 'On a Score, settled', 'The Score written down for the last day of the month, beside the Score the month began at.'))
    last_bet, opens = bet_days(c)
    pools = book.lines_on()
    listed = ([(key, one_per_prediction(tr[src])) for key, src, _, _ in parts]
              + [('scores', [p for p in pools if p['settled'] is None]), ('scored', [p for p in pools if p['settled'] is not None])])
    pages, where = flow_parts('bets', 'Bets' if pools else 'Predictions',
                              'overdue first, then coming due, later, no date yet and settled' + (', then bets on a Score' if pools else ''), listed)
    # the three columns of money are drawn once somebody has bet: until then every one of them would read nothing
    money = bool(tot['bet'])
    def score_table(rows, settled=False):
        """Pools on a Score. An open one shows the Score it opened at beside the Score now, and takes a bet while the
        first fifteen days of its month last; a settled one shows the Score recorded for its day and what became of the money."""
        h = ['<table class="scored"><thead><tr><th>Belief or claim</th><th>' + ('Settled' if settled else 'Settles') + '</th><th>Score as the month began</th>'
             '<th>' + ('Score on the day' if settled else 'Score now') + '</th><th>On higher</th><th>On lower</th>'
             '<th>' + ('Outcome' if settled else 'The pool says') + '</th></tr></thead><tbody>']
        for p in rows:
            pid = c.tabs.get(p['key'])
            name = f'<a href="p/{c.href(pid)}">{esc(c.standalone(pid))}</a>' if pid is not None else esc(p['key'])
            ruled = f'A change in how Scores are counted moved the number to beat to {sf(p["line_now"])}. ' if p['left_out'] else ''
            if settled:
                at = '' if p['mark'] == MARKET.GONE else sf(p['mark'])
                if p['settled'] == 'returned':
                    last = 'returned'
                    under = ('The page was gone on the day' if p['mark'] == MARKET.GONE else
                             ('The Score was exactly that' if ruled else 'The Score was where it opened') if MARKET.shown(p['mark']) == p['line_now'] else
                             'Nobody backed the side that was right') + ', so every stake was returned.'
                else:
                    last = 'higher' if p['settled'] == 'agree' else 'lower'
                    under = f'Paid out: {play(p["total"])} to the side that said {last}.'
            else:
                at = sf(score_value(c, pid)) if pid is not None else ''
                last = f'{pct(p["share"])} higher' if p['share'] is not None else ''
                under = (f'Bets are taken to {last_bet}: {score_bet_links(c, pid)}' if p['due'] == this_month and MARKET.takes_bets(today) and pid is not None else
                         f'Closed to new bets since {last_bet}.' if p['due'] == this_month else
                         'Its day has passed. The pool is paid when the Score for that day is written down, by a job that runs daily.')
            h.append(f'<tr><td class="t">{name}<div class="src">{ruled}{under}</div></td><td>{p["due"]}</td><td>{sf(p["line"])}</td><td>{at}</td>'
                     f'<td>{play(p["agree"])}</td><td>{play(p["disagree"])}</td><td class="sc">{last}</td></tr>')
        return ''.join(h) + '</tbody></table>'
    def table(rows, settled=False):
        if not rows: return ''
        h = ['<table class="scored"><thead><tr><th>Prediction</th><th>' + ('Outcome' if settled else 'Due') + '</th><th title="What the analysis says: the prediction&apos;s truth score on its own page">Truth</th>'
             + ('<th>On it happening</th><th>On it not happening</th><th>The pool says</th>' if money else '') + '</tr></thead><tbody>']
        for r in rows:
            p = book.pool(c.key[r['page']])
            follows = 'follows if the belief is true' if r['side'] == 'true' else 'follows if the belief is false'
            words = r['deadline'] if settled else PRED.said_once(r['deadline'], r['due'])
            under = (f'<div class="src">On <a href="p/{c.href(r["belief"])}">{esc(strip_period(c.short(r["belief"], 90)))}</a>; {follows}. '
                     f'{esc(words) if r["deadline"] else ""}</div>' + stake_line(c, r['belief'], r['row'], 'p/'))
            if settled:
                paid = ''
                if p['total']:
                    won = 'agree' if r['outcome'] == 'came true' else ('disagree' if r['outcome'] == 'did not' else None)
                    paid = ('<div class="src">Still unclear, so the pool has not been paid out.</div>' if won is None else
                            (f'<div class="src">Paid out: {play(p["total"])} to the side that said it would{"" if won == "agree" else " not"} happen.</div>'
                             if p[won] > 0 else '<div class="src">Nobody backed the side that was right, so every stake was returned.</div>'))
                first = f'<td class="u">{esc(r["outcome"])}</td>'; under += paid
            else:
                first = f'<td>{r["due"].isoformat() if r["due"] else ""}</td>'
                under += f'<div class="src">Bet that it: {stake_links(c, r["page"], "bet", ("happens", "does not"))}</div>'
            under += market_line(c, r['page'])
            pool = ((f'<td>{play(p["agree"])}</td><td>{play(p["disagree"])}</td><td class="sc">{pct(p["share"])}</td>' if p['share'] is not None
                     else '<td></td><td></td><td class="sc"></td>') if money else '')
            h.append(f'<tr><td class="t"><a href="p/{c.href(r["page"])}">{esc(c.standalone(r["page"]))}</a>{under}</td>{first}'
                     f'<td>{f2(r["truth"])}</td>{pool}</tr>')
        return ''.join(h) + '</tbody></table>'
    about = about_list('bets', [
        ('How a bet differs from an investment', 'An investment in a belief never ends. A bet does: it is settled when what happened is recorded.'),
        ('One pool', 'All the money on a prediction is one pool. When what happened is recorded on the prediction&rsquo;s page, the whole pool goes to the side '
                     'that was right, split in proportion to what each person put in.'),
        ('When nobody was right', 'If nobody backed the right side, every stake is returned.'),
        ('A bet on a Score', 'Every belief and claim page has two links to bet that its Score will end the month higher, or lower, than it began it. Bets are taken from the 1st '
                             'to the 15th, and the whole pool goes to the side that was right on the last day (<a href="method.html#score-bets">the month, day by day</a>).'),
        ('Rule change', 'A change in how Scores are counted moves the number to beat as far as it moved the Score (<a href="method.html#recounts">how that is found</a>).'),
        ('Whoever argues can win', 'A bettor may add reasons and findings to the page and is paid like anyone else. What is added in the last week of a month '
                                   'counts for part of its weight on the last day.'),
        ('The pool and the analysis', 'The pool says what people expect. The truth score says what the analysis has established. They are listed side by side.'),
        ('Play money', f'Every account starts with {play(MARKET.START)} play dollars. No amount invested or bet moves a score.'),
        ('Placing a bet', GITHUB_FORM % 'Each link that places a bet' + ' An account here is that GitHub login.'),
        ('Kalshi and Polymarket', 'A dated prediction&rsquo;s own page words it as a market question, with the close date and settlement source both '
                                  'exchanges ask for, ready to suggest. A market that already asks it is linked under the prediction. '
                                  '<a href="method.html#exchanges">The rules</a>.')],
        [('predictions.html', 'Record what happened'), ('moved.html', MOVED_TITLE)] + ([('should.html', SHOULD_TITLE)] if getattr(c, 'issues', None) else []))
    heads = {key: (head, blurb) for key, _, head, blurb in parts}
    heads.update({key: (head, blurb) for key, head, blurb in on_scores})
    out = {}
    for i, pg in enumerate(pages):
        here = pg['file']
        o = [list_head(pages, i, 'Betting', 'Betting'), list_h1(pages, i, 'Betting')]
        o.append(view_nav(here))
        o.append(deck(VIEW_ASKS['bets.html']))
        o.append('<p class="facts">' + ' · '.join(x for x in (part_links(listed, where, here), f'as of {today.isoformat()}.') if x) + '</p>')
        o.append('<div>' + pager(pages, i))
        for key, rows, continued in pg['parts']:
            head, blurb = heads[key]
            drawn = score_table(rows, settled=key == 'scored') if key in ('scores', 'scored') else table(rows, settled=key == 'settled')
            o.append(f'{part_head(key, head, continued)}<p class="blurb">{blurb}</p>{drawn}</section>')
        o.append(pager(pages, i, 'Pages of this list, at its foot') + '</div>')
        if i == len(pages) - 1: o.append(accounts_table(c, book))
        o.append(about)
        o.append(stamp(c) + FOOT)
        out[here] = ''.join(o)
    return out

def render_next(c, title):
    """Where one more argument would matter most: the pages the most depends on, with the least work behind them."""
    rr = c.rank
    o = [root_head('What to argue next', [('Home', 'index.html'), ('What to argue next', '')], main_class='index')]
    o.append('<p class="kind">Idea Stock Exchange</p><h1>What to argue next</h1>')
    o.append(deck('The claims the most depends on, with the least work behind them.'))
    o.append('<section><h2><span>Ranked by work value</span></h2><table class="scored"><thead><tr><th class="rk">#</th><th>Claim</th><th title="The share of the site that rests on this claim, directly or through other claims">Relied on</th><th>Truth</th><th>Confidence</th><th>Beliefs above it</th><th>Work value</th></tr></thead><tbody>')
    for i, r in enumerate(rr.work_queue(40), 1):
        o.append(f'<tr><td class="rk">{i}</td><td class="t"><a href="p/{c.href(r["page"])}">{esc(c.standalone(r["page"]))}</a> <span class="tk">{esc(KINDNAME[r["kind"]])}</span></td>'
                 f'<td>{share_pct(r["rank"])}</td><td>{f2(c.truth(r["page"]))}</td><td>{pct(r["conf"])}</td><td>{r["beliefs"]}</td><td class="sc">{share_pct(r["work"])}</td></tr>')
    shared = [r for r in rr.top(len(c.specs)) if r['beliefs'] > 1]
    o.append(f'</tbody></table><p class="tot">{len(shared)} claims sit beneath more than one belief, so settling any of those moves all of them.</p></section>')
    o.append(about_list('next', [
        ('Relied on', 'How much of this site rests on the claim.'),
        ('Work value', 'Relied on times the share of the work still undone.'),
        ('Beliefs above it', 'How many beliefs the claim sits beneath.'),
        ('Why beliefs are not listed', f'The {len(rr.seeds):,} beliefs themselves are left out, because &ldquo;argue the conclusion&rdquo; is not a plan.')],
        [('onesided.html', ONESIDED_TITLE), ('clash.html', CLASH_TITLE)]))
    o.append(stamp(c) + FOOT)
    return ''.join(o)

def rule_gaps(c):
    """Beliefs where the two rules for belief strength disagree most: the argued truth score, and the share for when
    every reason counts until it is argued down. Widest gap first."""
    out = []
    for b in c.beliefs:
        t = c.stats(b)['tally']
        if t['share'] is None: continue
        out.append((b, c.truth(b), t['share'], t['share'] - c.truth(b)))
    return sorted(out, key=lambda r: (-abs(r[3]), c.standalone(r[0])))


def render_compare(c, title):
    """The two rules side by side on every belief, so which one should lead can be judged on real pages; a hundred
    beliefs to a file, widest gap first. Reason Tracker's rule stands beside them, as a third way of counting."""
    rows = rule_gaps(c)
    pages = one_list('compare', 'Beliefs', 'widest gap first', rows)
    about = about_list('compare', [
        ('Share for', 'Every reason counted from the moment it is posted, with argument lowering it from there and evidence weighing more, '
                      'as a share of everything filed. The Score each belief page leads with is the same count as a signed sum.'),
        ('Truth score', 'It counts a reason only once something stands behind it, an argument on its page or a source its page names, so a '
                        'reason with neither is worth nothing to it. It is what a page passes up to the pages that list it as a reason, and it '
                        'is shown in the panel the Score opens.'),
        ('Why list the gaps', 'So the choice of which number leads can be checked on real cases. Where the share looks right, the volume of honest reasons '
                              'is telling us something. Where it looks wrong, it is being padded.'),
        ('Reason Tracker', f'What the simplified form of <a href="{TRACKER.RULE}"{LEAVES}>the rule another argument site publishes</a> makes of the same '
                           'entries. It averages the reasons where a Score adds them up, so six unquestioned reasons with none against come to what '
                           'one does. It has no measure of a source, so a finding counts as a reason does.'),
        ('Reading that column', 'It runs from -1.00, against, to +1.00, for. A claim with nothing filed on it scores 1. A reason argued below 0 counts for '
                                'the other side, so a belief with reasons against it can read +1.00. That site&rsquo;s full rule counts such a reason as '
                                'nothing, unless it is marked as one that can flip.'),
        ('Score, limited', 'The Score with the reasons nobody has examined held down: on each side, together, they never come to one full reason. '
                           'It leaves out a recorded outcome, which the Score counts first.')],
        [('method.html#compared', 'How the two compare across the site')]
        + ([('method.html#reason-tracker', "Another site's rule, run over the same entries"), ('method.html#unexamined', 'A limit on unexamined reasons')] if rows else []))
    def section(pg, i):
        o = ['<section><h2><span>Ranked by the gap between the two</span>'
             + '</h2>' + pager(pages, i) + '<table class="scored"><thead><tr><th class="rk">#</th><th>Belief</th><th>Truth score</th><th title="Every reason counted from the moment it is posted, as a share of everything filed">Share for</th>'
             '<th>Gap</th><th title="The average of the same entries by the simplified form of the rule Reason Tracker publishes, from -1.00, against, to +1.00, for">Reason Tracker</th><th title="The number the belief page leads with">Score</th><th title="The Score if the reasons nobody has examined on each side could never add up to more than one full reason">Score, limited</th></tr></thead><tbody>']
        for n, (b, tr, sh, gap) in enumerate(pg['rows'], pg['first']):
            t, found = c.stats(b)['tally'], c.specs[b]['evid']
            under = '; '.join(filter(None, (reasons_counted(t), found['for'] + found['against'] and
                                            f'findings weigh {f2(t["findings_for"])} for and {f2(t["findings_against"])} against')))
            under = f'<div class="src">{under}</div>' if under else ''
            o.append(f'<tr><td class="rk">{n}</td><td class="t"><a href="p/{c.href(b)}">{esc(c.standalone(b))}</a>{draft_mark(c, b)}{under}</td>'
                     f'<td>{f2(tr)}</td><td>{pct(sh)}</td><td class="sc">{sf(gap)}</td><td>{sf(c.tracker(b))}</td><td>{sf(c.score(b))}</td><td>{sf(c.limited(b))}</td></tr>')
        o.append('</tbody></table>' + pager(pages, i, 'Pages of this list, at its foot') + '</section>')
        return ''.join(o)
    return list_files(c, pages, 'Where counting every reason and the truth score disagree', 'Where counting every reason and the truth score disagree',
                      deck("Each belief's share for, counting every reason, beside its truth score, widest gap first."), section, about)

def outcome_urls(c, pid, belief):
    """Two prefilled forms for a prediction listed on a belief: a report that it came true, and one that it did not.
    Each is posted as that kind (vocab test.came-true, test.came-false), which files it on the prediction's own page
    and marks it as a record of what happened, not one more forecast of it."""
    def u(tag, side, lead):
        return f'{NEW_ISSUE}?' + _q([('template', 'contribute.yml'), ('labels', 'contribution'), ('title', 'Evidence: '), ('page', c.key[belief]),
                                     ('tag', tag), ('row', c.key[pid]), ('section', 'evidence'), ('side', side), ('text', lead)])
    return u('test.came-true', 'agree', 'It happened: '), u('test.came-false', 'disagree', 'It did not happen: ')


def flow_parts(stem, name, order, parts):
    """A list read in parts (overdue, coming due, later...) cut into files of LIST_PER items (chain), the parts flowing
    across the files in their order, so the most pressing are on the first screen and Next carries on where the last
    file stopped. `parts` is [(key, items)]. Each file gets `parts`, [(key, items, continued)]: a part cut at the end of
    one file carries on at the top of the next, marked as continued. A part with nothing in it is on no file and has
    no link. Also returns the file each part that holds anything starts on, for links to it."""
    pages = one_list(stem, name, order, [(k, r) for k, rows in parts for r in rows])
    on = [{} for _ in pages]
    for i, pg in enumerate(pages):
        for k, r in pg['rows']: on[i].setdefault(k, []).append(r)
    starts = {}
    for k, _ in parts:
        held = [i for i in range(len(pages)) if k in on[i]]
        if held: starts[k] = held[0]
    for i, pg in enumerate(pages):
        pg['parts'] = [(k, on[i][k], starts[k] < i) for k, _ in parts if k in on[i]]
    return pages, {k: pages[i]['file'] for k, i in starts.items()}

def part_links(listed, where, here):
    """Each part of the prediction list that holds anything, linked to where that part starts: its id alone on the file
    it starts on, else that file and its id, so the line works the same from every file of the list. The links name
    the parts and never how many each holds (the owner, December 2026, of lines that count what a page holds)."""
    words = {'overdue': 'Overdue', 'soon': f'Due in the next {PRED.SOON} days', 'later': 'Later', 'undated': 'No date yet',
             'resolved': 'Settled', 'settled': 'Settled', 'scores': 'On a Score', 'scored': 'On a Score, settled'}
    return ' · '.join(f'<a href="{"" if where[k] == here else where[k]}#{k}">{words[k]}</a>' for k, rows in listed if k in where)

def part_head(key, head, continued):
    """The heading of one part of a cut list on one file. The id is on the file where the part starts, so a link to it
    lands at its top; where it carries on from the file before, the heading says so."""
    return (f'<section><h2><span>{esc(head)}, continued</span></h2>' if continued
            else f'<section id="{key}"><h2><span>{esc(head)}</span></h2>')

def one_per_prediction(rows):
    """One pool per prediction, however many beliefs list it."""
    seen, out = set(), []
    for r in rows:
        if r['page'] in seen: continue
        seen.add(r['page']); out.append(r)
    return out

def render_predictions(c, title):
    """The track record, as {file: page}: every dated prediction, sorted into overdue, coming due, settled, later and
    undated, each with the forms that record what happened. The parts flow across files of a hundred (flow_parts),
    so the overdue ones, the forms most worth filling in, are on the first screen."""
    tr = PRED.tracker(c)
    today = PRED.today_of(c)
    def table(rows, cols):
        if not rows: return ''
        h = ['<table class="scored"><thead><tr><th>Prediction</th>' + ''.join(f'<th>{esc(x)}</th>' for x in cols) + '</tr></thead><tbody>']
        for r in rows:
            follows = 'follows if the belief is true' if r['side'] == 'true' else 'follows if the belief is false'
            words = PRED.said_once(r['deadline'], r['due']) if 'Due' in cols else r['deadline']
            under = (f'<div class="src">On <a href="p/{c.href(r["belief"])}">{esc(strip_period(c.short(r["belief"], 90)))}</a>; {follows}. '
                     f'{esc(words) if r["deadline"] else ""}</div>' + stake_line(c, r['belief'], r['row'], 'p/'))
            st = OUTCOME.settled(c, r['page'])
            if st:
                how = ' (<a href="method.html#outcome">how a record is weighed</a>)'
                if st['net']: under += (f'<div class="src">What is recorded weighs {f2(abs(st["net"]))} toward '
                                        f'{"it happened" if st["net"] > 0 else "it did not"}{how}.</div>')
                elif st['happened']: under += f'<div class="src">The records that it happened and that it did not cancel{how}.</div>'
                else: under += f'<div class="src">What is recorded weighs nothing yet: its finding names no kind of source{how}.</div>'
            cells = []
            for col in cols:
                if col == 'Due': cells.append(f'<td>{r["due"].isoformat() if r["due"] else ""}</td>')
                elif col == 'Outcome': cells.append(f'<td>{esc(r["outcome"])}<div class="src">{esc(PRED.record(r))}</div></td>')
                elif col == 'Truth': cells.append(f'<td>{f2(r["truth"])}</td>')
                elif col == 'Record it':
                    yes, no = outcome_urls(c, r['page'], r['belief'])
                    cells.append(f'<td class="u"><a href="{esc(yes)}"{LEAVES}>It happened</a><br><a href="{esc(no)}"{LEAVES}>It did not</a></td>')
            h.append(f'<tr><td class="t"><a href="p/{c.href(r["page"])}">{esc(c.standalone(r["page"]))}</a>{under}</td>{"".join(cells)}</tr>')
        return ''.join(h) + '</tbody></table>'
    parts = (
        ('overdue', 'Overdue', 'The date has passed and no outcome is recorded yet. These are the most useful forms on the site to fill in.', ('Due', 'Record it')),
        ('soon', f'Coming due in the next {PRED.SOON} days', 'Worth watching now.', ('Due', 'Record it')),
        ('resolved', 'Settled', 'A report of what happened is recorded on the prediction&rsquo;s page. Came true means what is recorded weighs '
         f'{PRED.SETTLED_AT:.2f} or more toward it happened, did not means {PRED.SETTLED_AT:.2f} or more toward it did not. The highest Truth first.', ('Outcome', 'Truth')),
        ('later', 'Later', 'Due after the next three months, soonest first.', ('Due', 'Record it')),
        ('undated', 'No date yet', 'A prediction with no date cannot be held to one. Adding a date is a contribution in itself.', ('Record it',)),
    )
    listed = [(key, tr[key]) for key, _, _, _ in parts]
    pages, where = flow_parts('predictions', 'Predictions', 'overdue first, then coming due, settled, later and no date yet', listed)
    heads = {key: (head, blurb, cols) for key, head, blurb, cols in parts}
    about = about_list('predictions', [
        ('Why keep the dates', 'A belief that names a date can be caught out on it, and this list holds the site to those dates.'),
        ('Recording what happened', 'It takes one form, which files a finding, with its source, on the prediction&rsquo;s own page. '
                                    + GITHUB_FORM % 'Each It happened and It did not link'),
        ('What a record does', 'The finding moves the prediction&rsquo;s truth score, and the belief above it, by the ordinary rules. Nobody types in a verdict.'),
        ('Play money', 'What is riding on each prediction is on <a href="bets.html">Betting</a>.'),
        ('My own forecast', f'Say how likely a prediction is, and see how close you were once it is settled, on <a href="{FORECAST.PAGE}">{FORECAST.TITLE}</a>.')],
        [('method.html#outcome', 'How a record is weighed')])
    out = {}
    for i, pg in enumerate(pages):
        here = pg['file']
        o = [list_head(pages, i, 'Predictions', 'Predictions'), list_h1(pages, i, 'Predictions')]
        o.append(deck('What each belief said we would see, and by when.'))
        o.append('<p class="facts">' + ' · '.join(x for x in (part_links(listed, where, here), f'as of {today.isoformat()}') if x) + '</p>')
        o.append('<div>' + pager(pages, i))
        for key, rows, continued in pg['parts']:
            head, blurb, cols = heads[key]
            o.append(f'{part_head(key, head, continued)}<p class="blurb">{blurb}</p>{table(rows, cols)}</section>')
        o.append(pager(pages, i, 'Pages of this list, at its foot') + '</div>')
        o.append(about)
        o.append(stamp(c) + FOOT)
        out[here] = ''.join(o)
    return out

# An interest reads "<who> want <what>", so the words before its own "want" name the group. A "want" that says which people are
# meant is not it ("Moviegoers who want new stories want ..."), and neither is one inside what they are after ("the schools they
# want"). A sentence with no "want" of its own is read for the older "<who> need <what>", and only then for the other verbs,
# because need and benefits are as often things as verbs: "Families in need", "Workers who lost benefits".
_ADVERB = r"still|also|now|already|actually|really|truly|often|never|no longer|do not|does not|don['\u2019]t|doesn['\u2019]t|would|could|may|might|will"
_BEFORE = rf'(?:\s+(?:{_ADVERB}|most|only|all|both))*'
def _own_verb(verb):
    verb = rf'(?<!\bin )(?<!\bof )(?<!\bthe )(?:{verb})\b'
    said = r'(?:\s+(?:say|think|believe|feel|claim)(?:\s+that)?\s+they)?'
    which = rf'\b(?:(?:who|whom|that|which){said}|whose|they){_BEFORE}\s+{verb}'
    return re.compile(rf"^((?:{which}|whose(?:\s+[\w'\u2019-]+){{1,2}}{_BEFORE}\s+{verb}|(?!{which}).)+?)\s+{verb}(?=\s)", re.I)
OWN_VERBS = [_own_verb(v) for v in ('wants?', 'needs?', 'benefits?|depends?|rely|relies')]
HALF_A_NAME = re.compile(r'\b(?:who|whom|whose|that|which|and|or|but|of|the|an?|in|to|for|with|without)$', re.I)

def who_wants(text):
    """The people an interest's sentence is about, in its own words: "Families in need" of "Families in need want food
    assistance"; '' where the sentence has no verb that says what somebody wants."""
    for own in OWN_VERBS:
        m = own.match(text.strip()); name = m.group(1) if m else ''
        # "Parents most want ..." is about parents, and "Voters who would benefit most want ..." about those who benefit most
        name = re.sub(rf'(?:\s+(?:{_ADVERB}{"" if re.search(r" (?:who|that|which|whose) ", name) else "|most|only|all|both"}))*$', '', name).strip(' ,;')
        if name and not HALF_A_NAME.search(name): return name
    return ''
# a group that is only the belief's own supporters or opponents is a side, not a party with a stake
GENERIC = re.compile(r'^(?:some |many |most |the )?(?:supporters|opponents|proponents|critics|advocates|backers|believers|skeptics|sceptics)(?: of .*)?$', re.I)

# Who has a stake is answered by party: the people an interest belongs to, sorted the way a reader would look for them
# (parents, farmers, workers, voters, Americans, Ukrainians), not one heading per wording of the subject. Each
# interest keeps its own sentence, so "factory workers whose plants compete with imports" is still on the row;
# the heading is only where it is filed. A subject that names none of these is its own heading, as before.
PARTIES = [
    ('Parents', 'parents parent mothers fathers'),
    ('Children and young people', 'children kids girls boys'),
    ('Students', 'students student'),
    ('Teachers and school staff', 'teachers teacher principals educators'),
    ('School operators and administrators', 'operators administrators founders'),
    ('Workers', 'workers worker employees employee staff'),
    ('Farmers and ranchers', 'farmers ranchers'),
    ('Small-business owners', 'small-business'),
    ('Businesses, employers and investors', 'businesses employers firms companies automakers manufacturers industries industry investors executives builders entrepreneurs'),
    ('Taxpayers', 'taxpayers'),
    ('Voters', 'voters constituents'),
    ('Officials and politicians', 'officials officeholders legislators politicians incumbents representatives president lawmakers senators|board members'),
    ('Candidates and parties', 'candidates parties'),
    ('Immigrants', 'immigrants immigrant'),
    ('Families', 'families family households'),
    ('Homeowners and renters', 'homeowners renters homebuyers landholders'),
    ('Residents and local communities', 'residents communities'),
    ('The military and veterans', 'soldiers veterans military troops|service members|armed forces'),
    ('Fans', 'fans holders'),
    ('Players and athletes', 'players athletes rookies stars'),
    ('Coaches', 'coaches'),
    ('Writers, reporters and analysts', 'journalists reporters writers broadcasters sportswriters statisticians historians analysts'),
    ('Researchers, engineers and universities', 'researchers scientists universities laboratories labs engineers'),
    ('Advocates and activists', 'advocates activists ngos dissidents protesters'),
    ('Civilians in and near war zones', 'civilians'),
    ('Governments and agencies', 'governments government agencies authorities nations countries allies diplomats nato establishment'),
    ('Patients and health workers', 'patients doctors|first responders'),
    ('Police, prosecutors and judges', 'police prosecutors judges'),
    ('Religious and ethnic minorities', 'minorities faiths atheists religions'),
    ('Religious believers and clergy', 'clergy churchgoing'),
    ('Political camps', 'isolationists internationalists conservatives libertarians partisans republican republicans democrats'),
    ('Citizens and the public', 'citizens country society generations|the public'),
    ('Americans', 'americans'),
    ('Ukrainians', 'ukrainians'),
    ('Taiwanese', 'taiwanese'),
    ('Israelis', 'israelis'),
    ('Iranians', 'iranians'),
    ('Eastern Europeans', 'estonians latvians lithuanians poles'),
]
# space-separated single words, then any two-word names after a bar
PARTY_WORD = {w: name for name, words in PARTIES
              for w in words.split('|')[0].split() + words.split('|')[1:]}
# Read only when the subject names no role: "American farmers" are filed with farmers, "Americans" with Americans.
NATION_WORD = {'american': 'Americans', 'u.s.': 'Americans', 'ukrainian': 'Ukrainians', 'taiwanese': 'Taiwanese',
               'israeli': 'Israelis', 'iranian': 'Iranians', 'china': 'China', 'chinese': 'China', 'russia': 'Russia',
               'russian': 'Russia', 'japanese': 'Japanese'}
# the words that end a subject's head: "parents OF children", "residents WHO..."
HEAD_ENDS = {'who', 'whose', 'that', 'of', 'in', 'at', 'on', 'from', 'with', 'near', 'under', 'to', 'for', 'whom',
             'where', 'bound', 'facing', 'living', 'chasing', 'focused', 'invested', 'like', 'such', 'including'}

def _party_in(words):
    for i, w in enumerate(words):
        if i + 1 < len(words) and f'{w} {words[i + 1]}' in PARTY_WORD: return PARTY_WORD[f'{w} {words[i + 1]}']
        if w in PARTY_WORD: return PARTY_WORD[w]
    return None

def party_of(group):
    """The party a group of people is filed under: the role its head names, else (for "members of ..." and
    "people who ...") a role named anywhere in it, else a nationality it names, else the group itself."""
    if GENERIC.match(group): return group
    words = re.findall(r"[a-z][a-z.'-]*", group.lower().replace('\u2019', "'"))
    words = [w.strip(".'") if w != 'u.s.' else w for w in words]
    head = []
    for w in words:
        if w in HEAD_ENDS: break
        head.append(w)
    found = _party_in(head)
    if not found and head and head[-1] in ('members', 'people', 'some'): found = _party_in(words)
    if not found: found = next((NATION_WORD[w] for w in words if w in NATION_WORD), None)
    return found or group

def group_of(c, pid):
    """The people an interest belongs to, read off its sentence: an interest here is written "<who> want <what>" (older ones "<who> need <what>"),
    so the words before the verb name the group."""
    t = c.text(pid).strip()
    g = who_wants(t) or ' '.join(t.split()[:3]).strip(' ,;')
    return (g[0].upper() + g[1:]) if g else 'Unnamed'

def stake_beliefs(c, pid):
    """The beliefs an interest is listed on, through the pages that list it."""
    out = set()
    for u, _, _ in c.uses.get(pid, []):
        if c.kind(u) == 'belief': out.add(u)
        elif is_page(c.specs[u].get('supports')) and c.kind(c.specs[u]['supports']) == 'belief': out.add(c.specs[u]['supports'])
    return out

def stake_of(c, p):
    """The people an interest is filed under on Who has a stake. A group's own entries name the interest, which beats reading
    the group off its sentence: "MAGA Republicans" would otherwise be filed under Political camps and "Women without
    children" under Children. Every list that names the people behind an interest asks here, so its link opens a heading
    that is there."""
    tied = next((c.groups[k].get('heading') or c.groups[k].get('name') for k in interest_groups(c).get(p, []) if c.groups[k].get('name')), None)
    return tied or party_of(group_of(c, p))

def stake_groups(c):
    """Who has a stake, as groups of people: each group with its interests, ranked by how many beliefs the group
    has a stake in, then by how many interests it has. Returns (named groups, generic ones): a group that is only
    "supporters" or "opponents" is a side rather than a party, so it is kept but listed last."""
    by = {}
    for p in c.specs:
        if c.kind(p) == 'interest': by.setdefault(stake_of(c, p), []).append(p)
    def key(gp):
        g, ps = gp
        return (-len({b for p in ps for b in stake_beliefs(c, p)}), -len(ps), g.lower())
    named = sorted(((g, ps) for g, ps in by.items() if not GENERIC.match(g)), key=key)
    generic = sorted(((g, ps) for g, ps in by.items() if GENERIC.match(g)), key=key)
    return named, generic

def group_anchor(g): return 'g-' + (IT.slug(g) or 'group')

def stake_pages(c):
    """Who has a stake cut into the files it is written to (chain): every interest in one list, group after group
    in the order of stake_groups and each group's interests by validity, the supporters and opponents last, so a
    group that runs past the end of a file carries on at the top of the next. Returns (files, where), `where`
    being the file each group opens on, which is where its heading and its anchor are."""
    if getattr(c, '_stake_pages', (None,))[0] != LIST_PER:
        named, generic = stake_groups(c)
        items = [(g, p) for g, ps in named + generic for p in sorted(ps, key=lambda q: (-c.truth(q), q))]
        pages = one_list('interests', 'Interests', 'by group, those with a stake in the most beliefs first', items)
        where = {}
        for pg in pages:
            for g, _ in pg['rows']: where.setdefault(g, pg['file'])
        c._stake_pages = (LIST_PER, pages, where)
    return c._stake_pages[1], c._stake_pages[2]

def stake_href(c, g, here=None):
    """The link to a group on Who has a stake: the file its heading is on and its anchor, or only the anchor from
    that same file."""
    f = stake_pages(c)[1].get(g, 'interests.html')
    return ('' if f == here else f) + '#' + group_anchor(g)

def stake_table(c, groups, n, prefix=''):
    """The home card: who, how many beliefs they have a stake in, and their best argued interest under the name."""
    if not groups: return '<p class="empty">No interest has a page yet.</p>'
    o = [f'<table class="scored mini"><thead><tr><th class="rk">#</th><th>Who</th><th><a href="{prefix}lists.html#stake">Beliefs</a></th></tr></thead><tbody>']
    for i, (g, ps) in enumerate(groups[:n], 1):
        top = max(ps, key=lambda p: (c.truth(p), -p))
        bs = {b for p in ps for b in stake_beliefs(c, p)}
        o.append(f'<tr><td class="rk">{i}</td><td class="t"><a href="{prefix}{stake_href(c, g)}">{esc(g)}</a>'
                 f'<div class="src">{esc(strip_period(c.standalone(top)))}</div></td><td class="sc">{len(bs)}</td></tr>')
    return ''.join(o) + '</tbody></table>'

def render_interests(c, title):
    """Who has a stake, as {file: page}: the groups of people, each with its interests, every interest shared by the
    beliefs that list it. One page of every interest grew to 350 KB and 122,000 pixels of phone screen, so the
    interests are a hundred to a file in the order the page always had (stake_pages). A group cut at the end of a
    file carries on at the top of the next under its own name, marked as continued; its heading, anchor and the
    names it is filed under stay on the file it opens on. Every file has the same head and foot, and the index of
    every group, A to Z, is on the file the list opens on."""
    named, generic = stake_groups(c)
    pages, where = stake_pages(c)
    home = pages[0]['file']
    # the heading a group's interests are filed under, to the group's own page
    profile = {(g.get('heading') or g.get('name')): k for k, g in sorted(c.groups.items()) if g.get('name')}
    group = dict(named + generic)
    lead = named[:12]
    held = interest_groups(c)
    def table(o, ps):
        valued = any((c.specs[p].get('value') or '').strip() for p in ps)
        o.append('<table class="scored"><thead><tr><th>Interest</th>' + ('<th>Value it serves</th>' if valued else '')
                 + '<th>Validity</th><th>Listed on</th><th>Beliefs</th></tr></thead><tbody>')
        for p in ps:
            users = {u[0] for u in c.uses.get(p, [])} | {('group', g) for g in held.get(p, [])}; bs = sorted(stake_beliefs(c, p))
            val = f'<td class="u">{esc(c.specs[p].get("value") or "")}</td>' if valued else ''
            o.append(f'<tr><td class="t"><a href="p/{c.href(p)}">{esc(c.standalone(p))}</a></td>{val}'
                     f'<td>{f2(c.truth(p))}</td><td>{len(users)} page{"s" if len(users) != 1 else ""}</td><td class="u">{"; ".join(f"<a href=%sp/%s%s>%s</a>" % (chr(34), c.href(b), chr(34), esc(c.short(b, 44))) for b in bs)}</td></tr>')
        o.append('</tbody></table>')
    about = lambda drawn: about_list('stake', [
        ('Validity', 'Whether the interest should be honored. It is argued on its own page and held up to a mirror: would the group accept the same interest '
                     'honored for its opponents? Who holds it, and how much power they have, never counts.'),
        ('Argued once', 'Every page that lists an interest reads the same validity.'),
        ('A low score stays listed', 'An interest that is real and does not hold up keeps its low score. It is not deleted, whichever side holds it.'),
        ('How a group is named', 'Each interest is filed under the party its subject names (parents, workers, voters, Americans) and keeps its own wording, '
                                 'so the exact people it is about stay in its sentence.'),
        ('Listed on, and Beliefs', 'Listed on counts every page that lists the interest, group pages included. Beliefs names the beliefs those pages belong to, so one belief can '
                                   'list an interest on several of its pages.') if 'Beliefs' in drawn else
        ('Listed on', 'Counts every page that lists the interest, group pages included.'),
        ('Belief by belief', 'The same interests, with who is likely for each belief and who against, are on '
                             'the <a href="motives.html">Interests</a> list.')])
    foot = take_part_foot('an interest is added on the page of the belief it is at stake in, under Interests, Not Positions; a reason that an interest is or is not legitimate goes on the interest\'s own page.')
    out = {}
    for i, pg in enumerate(pages):
        here = pg['file']
        o = [list_head(pages, i, 'Who has a stake', 'Who has a stake', home), list_h1(pages, i, 'Who has a stake', home)]
        o.append(deck('The people with something at stake in the beliefs here, group by group, and what each group wants.'))
        if named:
            more = ((' · <a href="#groups">every group, A to Z &darr;</a>' if here == home
                     else f' · <a href="{home}#groups">every group, A to Z</a>') if len(named) > len(lead) else '')
            o.append('<p class="facts">The groups with a stake in the most beliefs: '
                     + ' · '.join(f'<a href="{stake_href(c, g, here)}">{esc(g)}</a>' for g, _ in lead) + more + '</p>')
        # the pagers sit inside the list's block, so only the lines under the title are above what the page shows
        o.append('<div>' + pager(pages, i))
        runs = []
        for g, p in pg['rows']:
            if runs and runs[-1][0] == g: runs[-1][1].append(p)
            else: runs.append((g, [p]))
        sides = False
        for g, ps in runs:
            opens = where[g] == here
            if GENERIC.match(g):
                if not sides:
                    o.append('<section><h2 id="g-sides"><span>Supporters and opponents, as such</span></h2>'
                             '<p class="blurb">Interests written for a belief\'s own supporters or opponents rather than for a named group of people. They count like any other, and each is a page waiting for a better name: who, exactly, wants this?</p>'
                             if where[generic[0][0]] == here else '<section><h2><span>Supporters and opponents, as such, continued</span></h2>')
                    sides = True
                o.append(f'<h3 id="{group_anchor(g)}">{esc(g)}</h3>' if opens else f'<h3>{esc(g)}, continued</h3>'); table(o, ps)
                continue
            if not opens:
                o.append(f'<section><h2><span>{esc(g)}, continued</span></h2>'); table(o, ps); o.append('</section>')
                continue
            prof = profile.get(g)
            link = f'<a class="wiki" href="g/{group_href(prof)}">Group page &rarr;</a>' if prof else ''
            o.append(f'<section><h2 id="{group_anchor(g)}"><span>{esc(g)}</span>{link}</h2>')
            named_as = sorted({group_of(c, p) for p in group[g]}, key=str.lower)
            if len(named_as) > 1 or (named_as and named_as[0] != g):
                o.append('<p class="blurb">Named in these interests as: ' + '; '.join(esc(n) for n in named_as) + '.</p>')
            table(o, ps); o.append('</section>')
        if sides: o.append('</section>')
        if not named and not generic: o.append('<p class="empty">No interest has a page yet.</p>')
        o.append(pager(pages, i, 'Pages of this list, at its foot') + '</div>')
        if here == home and len(named) > len(lead):
            o.append(f'<section id="groups"><h2><span>Every group, A to Z</span></h2><ul class="toc">'
                     + ''.join(f'<li><a href="{stake_href(c, g, here)}">{esc(g)}</a></li>' for g, _ in sorted(named, key=lambda x: x[0].lower()))
                     + '</ul></section>')
        o.append(about(headings(''.join(o))))
        o.append(foot)
        o.append(stamp(c) + FOOT)
        out[here] = ''.join(o)
    return out

# ------------------------------------------------------------------------------------------------ groups of people
# A group is a row of the fourth table (content/groups.csv) and its cells are rows of edges whose page is its key
# (ise_tables.GROUP_SECTIONS), the way a topic's are. A group is not a claim: it has no truth score and nothing on its
# page is typed as a number. What carries a number is what an interest row points at: Validity is the interest's own
# page, and Drives is the truth score of the claim that the interest motivates this group more than it motivates other
# people, argued on its own page with the findings that show it filed beneath it. Interest score is Validity x Drives,
# as on a belief page. A group page is a template and nothing else (the owner, December 2026: "a simple template and
# form that all similar pages share with no differences between any page except what rises to the top of a specific
# page based on score results"): no paragraph is written for a group, so nothing says who they are, how they are
# organized or who speaks for them, and the rows table keeps the word "need" only in its section names and keys.
RUNGS = ['physiological', 'safety', 'belonging', 'esteem', 'self-actualization', 'below-floor']
RUNG_TIP = ('The core interest underneath, one nearly every group shares: physical survival, safety, belonging, esteem, or '
            'growth and purpose (Maslow&rsquo;s ladder). Where two interests tie, the more basic comes first')
RUNG_NAME = {'physiological': 'Physical survival', 'safety': 'Safety', 'belonging': 'Belonging', 'esteem': 'Esteem',
             'self-actualization': 'Growth and purpose', 'below-floor': 'None; it asks others to lose'}
GROUP_PARTS = [('interests', 'Interests and Motivations'), ('likely', 'Likely Interests, If Things Change'),
               ('shared', 'Shared Interests'), ('conflicts', 'Interests by Conflict'), ('stories', 'Stories They Tell'),
               ('premises', 'Arguments That Carry Weight With Them'), ('conclusions', 'Conclusions Others Do Not Share'),
               ('record', 'What They Did'), ('splits', 'Divisions Inside the Group')]
GROUP_PART = dict(GROUP_PARTS)
def need_mark(n):
    """What an interest's name carries where it is listed away from its own section: that it follows a scenario or is
    shared, and that the tie offered for it does not show it, so it is never read as an established interest."""
    m = ['if things change' if n['side'] == 'likely' else 'shared interest' if n['shared'] else '',
         'its tie does not show it' if n.get('unfit') else '']
    m = [x for x in m if x]
    return f' ({"; ".join(m)})' if m else ''
DRIVES_GROUP_TIP = ('How sure the site is that this interest motivates this group more than it motivates the people it is '
                    'compared with: the truth score of the claim that says so, argued on its own page with the findings beneath it')
DRIVES_SHARED_TIP = ('How sure the site is that this group holds this interest about as much as the people it is compared with '
                     'do: the truth score of the claim that says so, argued on its own page')
VALIDITY_TIP = 'Whether the interest should be honored, argued on its own page. Who holds it, and how many, never counts'
GROUP_TOTAL_TIP = 'Validity x Drives: how much this interest weighs for this group. The interests are ranked by it'
# progressive enhancement: buttons that re-rank a table of interests by any of its three numbers. With scripts off the
# table is already ranked by Interest score, and no button is drawn. A button is drawn only where it would change the
# order (the owner, December 2026: "Nothing seems to change when I click on Interest score or Drives"): while every
# Validity reads the same, ranking by Drives is ranking by Interest score, so neither button is offered and no
# Rank by line is drawn at all.
RANK_JS = ("<script>document.querySelectorAll('table[data-rank]').forEach(function(t){var b=t.tBodies[0];if(!b)return;"
           "var rows=[].slice.call(b.children);"
           "function by(k){return rows.slice().sort(function(a,c){return (+c.dataset[k])-(+a.dataset[k])||(+a.dataset.rung)-(+c.dataset.rung)||(+a.dataset.at)-(+c.dataset.at)})}"
           "function same(x,y){return x.every(function(r,i){return r===y[i]})}"
           "var base=by('score'),keys=[['score','Interest score'],['drives','Drives'],['validity','Validity']].filter(function(k,i){"
           "if(!i)return true;var seen={};rows.forEach(function(r){seen[r.dataset[k[0]]]=1});"
           "return Object.keys(seen).length>1&&!same(by(k[0]),base)});"
           "if(keys.length<2)return;"
           "var p=document.createElement('p');p.className='rankby';p.appendChild(document.createTextNode('Rank by '));"
           "keys.forEach(function(k,i){var x=document.createElement('button');"
           "x.type='button';x.textContent=k[1];x.setAttribute('aria-pressed',i?'false':'true');x.onclick=function(){"
           "by(k[0]).forEach(function(r){b.appendChild(r)});p.querySelectorAll('button').forEach(function(y){y.setAttribute('aria-pressed',y===x?'true':'false')})};"
           "p.appendChild(x)});t.parentNode.insertBefore(p,t)})</script>")


def group_href(key): return f'{key}.html'


def group_extra(e):
    """A group row's named extras, with a bar written as %7C turned back into one."""
    return {k: v.replace('%7C', '|') for k, v in IT.parse_extra(e.get('extra')).items()}


def group_page(c, key):
    """A key in a group row as a page id, or None when the tables have no page by that key."""
    return c.tabs.get(key) if key and key in c.tabs else None


def group_needs(c, gkey):
    """Every interest a group is tied to, as dicts: the interest page, the page that argues the tie, and what the group
    row says about it. One whose interest page is missing is left out, since nothing can be scored for it."""
    out = []
    for i, e in enumerate(c.group_rows.get(gkey, [])):
        if e.get('section') != 'group_need': continue
        pid = group_page(c, e.get('claim'))
        if not pid or c.kind(pid) != 'interest': continue
        tie = group_page(c, e.get('drives'))
        x = group_extra(e)
        # a tie that is true but does not bear on the interest (three readers judged it so, groups/audit.json) measures
        # nothing about the group: Drives and the Interest score are blank, and the interest ranks last
        unfit = (x.get('unfit') or '').strip()
        v = c.truth(pid); d = None if unfit else (c.truth(tie) if tie else UNARG)
        out.append(dict(row=e, at=i, pid=pid, tie=tie, x=x, validity=v, drives=d, score=None if d is None else v * d, unfit=unfit,
                        side=(e.get('side') or 'current'), shared=(x.get('shared') or '').lower() in ('yes', 'true', '1'),
                        conflict=str(e.get('category') or '').strip(), rung=(x.get('rung') or '').strip().lower()))
    return out


def need_order(n):
    """Strongest first: Interest score, then the more basic core interest (survival before esteem), then the order
    the interests were filed in."""
    r = RUNGS.index(n['rung']) if n['rung'] in RUNGS else len(RUNGS)
    return (n['score'] is None, -round(n['score'] or 0, 9), r, n['at'])


def interest_groups(c):
    """interest page id -> the keys of the groups whose rows name it as an interest of theirs, in group order."""
    if getattr(c, '_interest_groups', None) is None:
        m = {}
        for g in sorted(c.groups):
            for n in group_needs(c, g): m.setdefault(n['pid'], [])
            for n in group_needs(c, g):
                if g not in m[n['pid']]: m[n['pid']].append(g)
        c._interest_groups = m
    return c._interest_groups


def group_name(c, gkey): return (c.groups.get(gkey) or {}).get('name') or gkey


def source_line(e, x):
    """Where a typed line on a group page comes from: the source in words, then the address and the day it was
    checked, as every other row on the site shows them."""
    src = f'<div class="src">{linked(e["source"])}</div>' if e.get('source') else ''
    return src + provenance_line(x, '../')


# a common noun that opens a comparison reading or group was capitalised as if it began a sentence; inside the line
# it does not ("against 35% (adults who are not parents)", "against no change"), and a proper name keeps its capital
COMMON_WORDS = (r'All|Adults|People|Women|Men|Parents|Fathers|Mothers|Households|Workers|Voters|Residents|Children|Those|'
                r'Other|Others|Experienced|Registered|Younger|Older|No|About|Around|Nearly|Roughly|Almost|Approximately|'
                r'Over|Under|Just|Only|More|Most|Fewer|Less|Some|Half|One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten|'
                r'Non[\w-]*|Whether|Which|What|How|Share|Shares|Percent|Percentage|Median|Average|Every|Each|Any|'
                r'Homeowners|Renters|Owners|Employees|Teens|Married|Unmarried|Single|Wealthy|Retired|Immigrants|Tenants|'
                r'Buyers|Eligible|Likely|Full-time|Part-time|Favor|Support|Oppose|Approve|Agree|Respondent|Respondents|Religiously|'
                r'Homeowner|Renter')
# words that open a name of an organisation ("Gun Owners of America", "Students for Fair Admissions", "Urban
# Institute", "Veterans Affairs") are left out, so a name keeps its capital
COMMON_OPENER = re.compile(rf'(\(|\bagainst |\bof )({COMMON_WORDS})\b')
COMMON_LEAD = re.compile(rf'^({COMMON_WORDS})\b')


def in_line(t): return COMMON_OPENER.sub(lambda m: m.group(1) + m.group(2)[:1].lower() + m.group(2)[1:], (t or '').strip())


def lower_lead(t):
    """A typed name or measure set inside a sentence ("Compared with workers not in a union", "measure: whether ...")
    starts lower case unless its first word is a name."""
    t = (t or '').strip()
    return COMMON_LEAD.sub(lambda m: m.group(1)[:1].lower() + m.group(1)[1:], t)


def shown_product(*vs):
    """A product worked from its factors as they are shown, to two places with a half rounded up, so two rows that
    show the same factors show the same result."""
    from decimal import Decimal, ROUND_HALF_UP
    p = Decimal(1)
    for v in vs: p *= Decimal(f2(v))
    return str(p.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


def asked(x, col):
    """What a typed figure answers, so a bare share says what it is a share of. A question or statement the source put
    to people is shown in quotation marks; a name for what was measured ("Respondent age", "Favor or oppose a border
    wall") is not the source's words, so it is shown as a measure, without them."""
    q = (x.get(col) or '').strip()
    if not q: return ''
    if re.search(r'[?.]["”’]?$', q): return f', on “{esc(strip_period(q))}”'
    # a name for what was measured that the figure already says in other words ("View on abortion" under "79% viewed
    # abortion as a matter of personal choice") adds nothing
    shown = re.findall(r'[a-z]+', (x.get(col[:-len('_question')]) or '').lower()) if col.endswith('_question') else []
    words = [w for w in re.findall(r'[a-z]+', q.lower()) if len(w) >= 4]
    if shown and words and all(any(len(t) >= 4 and (t.startswith(w) or w.startswith(t)) for t in shown) for w in words):
        return ''
    return f'; measure: {esc(lower_lead(q))}'


def figures(t): return [f.rstrip('.,') for f in re.findall(r'\d[\d,.]*', t or '')]


def need_cell(H, c, n):
    """One interest on a group page: the interest, the conflict it is at stake in, what reads it, then its three numbers."""
    x, e = n['x'], n['row']
    o = [H.a(n['pid'])]
    lines = []
    if n['conflict']: lines.append(f'Conflict: <a href="../{conflict_href(c, n["conflict"])}">{esc(n["conflict"])}</a>')
    if n['side'] == 'likely' and (e.get('text') or '').strip(): lines.append(f'Scenario: {esc(e["text"])}')
    isp = c.specs[n['pid']]
    if (isp.get('value') or '').strip(): lines.append(f'Value it serves: {esc(isp["value"])}')
    # a value that already says the rung ("Belonging", "Physical safety") is not followed by the same word again
    if n['rung'] in RUNG_NAME and not re.search(rf'\b{re.escape(RUNG_NAME[n["rung"]])}\b', isp.get('value') or '', re.I):
        lines.append(f'<abbr title="{RUNG_TIP}">Core interest</abbr>: {esc(RUNG_NAME[n["rung"]])}')
    # typed by a person, so shown only with its source (Rule 6)
    if (x.get('prevalence') or '').strip() and (x.get('prevalence_source') or '').strip():
        lines.append(f'Share of the group (typed): {esc(in_line(x["prevalence"]))}{asked(x, "prevalence_question")} ({esc(x["prevalence_source"])})')
    if (x.get('reading') or '').strip() and (x.get('reading_source') or '').strip():
        lines.append(f'Measured (typed): {esc(in_line(x["reading"]))}{asked(x, "reading_question")} ({esc(x["reading_source"])})')
    # the tie states the measured line as a claim, so it comes straight after it
    if n['tie'] and n['unfit']:
        lines.append(f'Tie offered: {H.a(n["tie"], strip_period(c.text(n["tie"])))}')
        if (x.get('unfit_why') or '').strip(): lines.append(f'Why the tie does not show this interest: {esc(x["unfit_why"])}')
    elif n['tie']: lines.append(f'Tied to this group by: {H.a(n["tie"], strip_period(c.text(n["tie"])))}')
    if n['side'] == 'likely' and (x.get('why') or '').strip(): lines.append(f'Why the interest would follow: {esc(x["why"])}')
    if n['side'] == 'likely' and (x.get('confirm') or '').strip(): lines.append(f'What would show it: {esc(x["confirm"])}')
    beliefs = sorted(stake_beliefs(c, n['pid']), key=lambda b: c.text(b).lower())
    if beliefs: lines.append('Listed on: ' + '; '.join(H.a(b, strip_period(c.text(b))) for b in beliefs))
    o += [f'<div class="src">{l}</div>' for l in lines]
    tie_num = NOT_SHOWN if n['drives'] is None else H.num(n['drives'], n['tie'], const_label='No page argues the tie yet, so it reads 0.5')
    o.append(figure_line(fact('Validity', H.num(n['validity'], n['pid']), tip=VALIDITY_TIP)
                         + fact('Drives', tie_num, tip=DRIVES_SHARED_TIP if n['shared'] else DRIVES_GROUP_TIP),
                         fact('Interest score', NOT_SHOWN if n['score'] is None else f'<b class="sc">{shown_product(n["validity"], n["drives"])}</b>', tip=GROUP_TOTAL_TIP)))
    return ''.join(o)


def need_table(H, c, needs):
    """The interests ranked by Interest score, each carrying its three numbers for the buttons that re-rank them."""
    if not needs: return ''
    o = ['<table class="scored whole needs" data-rank><thead><tr><th>Interest</th></tr></thead><tbody>']
    for n in sorted(needs, key=need_order):
        r = RUNGS.index(n['rung']) if n['rung'] in RUNGS else len(RUNGS)
        sc, dr = (-1 if n['score'] is None else n['score']), (-1 if n['drives'] is None else n['drives'])
        o.append(f'<tr data-score="{sc:.6f}" data-drives="{dr:.6f}" data-validity="{n["validity"]:.6f}" '
                 f'data-rung="{r}" data-at="{n["at"]}"><td class="t">{need_cell(H, c, n)}</td></tr>')
    return ''.join(o) + '</tbody></table>'


def conflict_anchor(name): return 'c-' + (IT.slug(name, 6) or 'conflict')


def against_line(x, col, label):
    """Who rejects a story or weighs an argument less. The label asks the question and does not answer it, because
    the line under it may name a group that mostly rejects the story, one that is split on it, or part of the group
    itself. With nobody named there is no line (groups/apply.py files none)."""
    t = (x.get(col) or '').strip()
    return f'<div class="src">{label}: {esc(t)}</div>' if t else ''


MISFIT_LABEL = 'Why it may not belong under this heading'


def said_table(H, rows, head, extra=None):
    """A table of things a group says or did, each typed with its source: a story, a premise, a division. An entry
    two page readers found filed under the wrong heading (misfit) keeps its place in the tables and is listed last
    here, with the reason."""
    o = [f'<table class="plain whole"><thead><tr><th>{esc(head)}</th></tr></thead><tbody>']
    for e in sorted(rows, key=lambda e: bool((group_extra(e).get('misfit') or '').strip())):
        x = group_extra(e)
        more = ''
        if (x.get('finding') or '').strip(): more += f'<div class="src">What shows it: {esc(x["finding"])}</div>'
        # the source backs what shows it, so it comes straight after it and not after who rejects the line
        more += source_line(e, x)
        if extra: more += extra(e, x)
        if (x.get('misfit') or '').strip(): more += f'<div class="src">{MISFIT_LABEL}: {esc(x["misfit"])}</div>'
        o.append(f'<tr><td class="t"><span class="typed">{esc(e.get("text") or "")}</span>{more}</td></tr>')
    return ''.join(o) + '</tbody></table>'


def render_group(c, gkey, title):
    """One group of people with a stake: the interests that motivate it (now, under named scenarios, and shared with
    the people it is compared with), its interests conflict by conflict beside the other groups with interests there,
    the stories, arguments and conclusions that set it apart, what it did and how it divides. The page is the same
    template for every group: no paragraph is written for one. Every entry carries its source; every number is a page's."""
    g = c.groups[gkey]; name = g.get('name') or gkey
    H = Html(c, '../p/', up='../')
    rows = c.group_rows.get(gkey, [])
    by = {}
    for e in rows: by.setdefault(e.get('section'), []).append(e)
    needs = group_needs(c, gkey)
    now = [n for n in needs if n['side'] != 'likely' and not n['shared']]
    likely = [n for n in needs if n['side'] == 'likely']
    common = [n for n in needs if n['side'] != 'likely' and n['shared']]
    has = {'interests': bool(now), 'likely': bool(likely), 'shared': bool(common), 'conflicts': any(n['conflict'] for n in needs),
           'stories': bool(by.get('group_story')), 'premises': bool(by.get('group_premise')),
           'conclusions': bool(by.get('group_conclusion')), 'record': bool(by.get('group_record')),
           'splits': bool(by.get('group_split'))}
    o = [root_head(name, [('Home', '../index.html'), ('Groups', '../groups.html'), (name, '')], up='../', main_class='group')]
    o.append(f'{kind_label(c, "group", "Group")}<h1>{esc(name)}</h1>')
    meta = []
    if (g.get('also') or '').strip(): meta.append('Also called ' + esc(strip_period(g['also'])))
    if (g.get('compare') or '').strip(): meta.append('Compared with ' + esc(lower_lead(strip_period(g['compare']))))
    # a name that ends in an abbreviation ("the U.S.") already ends the sentence
    if meta: o.append('<p class="meta">' + ' '.join(m if m.endswith('.') else m + '.' for m in meta) + '</p>')
    o.append('<p class="views">' + ' · '.join(f'<a href="#{a}">{esc(t)}</a>' for a, t in GROUP_PARTS if has[a]) + '</p>')

    cap = ('Validity is whether an interest should be honored; Drives, how sure the site is that it motivates this group more than '
           'the people it is compared with; Interest score, the two multiplied.')
    for part, ns, blurb in (('interests', now, cap),
                            ('likely', likely, 'What this group would likely want under a named scenario, read from the interests it holds now.'),
                            ('shared', common, 'Interests this group holds about as much as the people it is compared with: where a compromise can start. Here Drives is how sure the site is of that.')):
        if not ns: continue
        o.append(H.section(GROUP_PART[part], blurb, GUIDE.link('group-' + part), anchor=part))
        o.append(need_table(H, c, ns) + '</section>')

    if has['conflicts']:
        o.append(H.section(GROUP_PART['conflicts'], 'The interests of this group in each conflict, and the other groups with interests in it. Each conflict links to all of them, side by side.', GUIDE.link('group-conflicts'), anchor='conflicts'))
        at = {}
        for n in needs:
            if n['conflict']: at.setdefault(n['conflict'], []).append(n)
        o.append('<table class="plain whole"><thead><tr><th>Conflict</th><th>Interests of this group</th></tr></thead><tbody>')
        for k in sorted(at, key=lambda k: (-len(at[k]), k.lower())):
            others = [x for x in conflict_groups(c).get(k, []) if x != gkey]
            also = ('<div class="src">Other groups with interests in this conflict: '
                    + '; '.join(f'<a href="{group_href(x)}">{esc(group_name(c, x))}</a>' for x in others) + '</div>') if others else ''
            o.append(f'<tr><td class="t"><a href="../{conflict_href(c, k)}">{esc(k)}</a></td><td class="u">'
                     + ''.join(f'<div>{H.a(n["pid"], strip_period(c.text(n["pid"])))}{need_mark(n)}</div>'
                               for n in sorted(at[k], key=need_order)) + also + '</td></tr>')
        o.append('</tbody></table></section>')

    if has['stories']:
        o.append(H.section(GROUP_PART['stories'], 'Accounts of what went wrong, or how the world works, that this group widely tells.', GUIDE.link('group-stories'), anchor='stories'))
        o.append(said_table(H, by['group_story'], 'Story', lambda e, x: against_line(x, 'rejected_by', 'Who rejects it')) + '</section>')
    if has['premises']:
        o.append(H.section(GROUP_PART['premises'], 'Kinds of argument that carry weight with this group, each with who weighs it less where a source shows that.', GUIDE.link('group-premises'), anchor='premises'))
        o.append(said_table(H, by['group_premise'], 'Argument', lambda e, x: against_line(x, 'weighed_less_by', 'Who weighs it less')) + '</section>')
    if has['conclusions']:
        o.append(H.section(GROUP_PART['conclusions'], 'Conclusions where this group leans one way and the comparison group the other.', GUIDE.link('group-conclusions'), anchor='conclusions'))
        def reading(e, x):
            # the finding above a conclusion already sets the group against its comparison; a reading that shares a
            # figure with it is the same measure said twice, and only a reading the finding gives none of adds one
            r = (x.get('reading') or '').strip()
            if not r or set(figures(r)) & set(figures(x.get('finding'))): return ''
            return f'<div class="src">Measured (typed): {esc(in_line(r))}{asked(x, "reading_question")}</div>'
        acc = [e for e in by['group_conclusion'] if (e.get('side') or 'accepts') == 'accepts']
        rej = [e for e in by['group_conclusion'] if e.get('side') == 'rejects']
        o.append(two_sided(H, c, 'More of the group accepts than rejects', 'More of the group rejects than accepts',
                           said_table(H, acc, 'Conclusion', reading) if acc else '',
                           said_table(H, rej, 'Conclusion', reading) if rej else '') + '</section>')
    if has['record']:
        o.append(H.section(GROUP_PART['record'], 'What the group did, beside the interests it fits, and any it cuts against.', GUIDE.link('group-record'), anchor='record'))
        names = {n['row'].get('claim'): n['pid'] for n in needs}
        def fits(e, x):
            out = ''
            for lab, k in (('Fits', 'fits'), ('Cuts against', 'cuts')):
                ps = [names[k2.strip()] for k2 in (x.get(k) or '').split(';') if k2.strip() in names]
                if ps: out += f'<div class="src">{lab}: ' + '; '.join(H.a(p, strip_period(c.text(p))) for p in ps) + '</div>'
            return out
        o.append(said_table(H, by['group_record'], 'What they did', fits) + '</section>')
    if has['splits']:
        o.append(H.section(GROUP_PART['splits'], 'Documented divisions to know before treating the group as one bloc.', GUIDE.link('group-splits'), anchor='splits'))
        o.append(said_table(H, by['group_split'], 'Division') + '</section>')

    o.append('<section id="contribute"><h2><span>Contribute</span></h2>'
             '<p class="take">Each interest is a page of its own, which takes reasons for and against honoring it. Whether it really '
             'motivates this group is argued on the page of the claim that ties it to them, which takes reasons and findings. '
             f'Anything this page is missing (an interest, story, argument, conclusion, action or division) goes in a <a href="{NEW_ISSUE}?template=contribute.yml" rel="nofollow noopener" target="_blank">GitHub issue</a>.</p></section>')
    o.append(stamp(c, '../') + RANK_JS + FOOT)
    return ''.join(o)


def group_rank(c, gkey):
    """How well a group's interests are tied to it: how many have something standing behind the tie, then how many there are."""
    ns = group_needs(c, gkey)
    return (-sum(1 for n in ns if tied(n)), -len(ns), group_name(c, gkey).lower())


def tied(n):
    """Whether something stands behind the claim that an interest motivates its group: a tie that bears on it and has been argued."""
    return bool(n['tie']) and n['drives'] is not None and abs(n['drives'] - UNARG) > 1e-9


def render_groups(c, title):
    """The list of groups, as {file: page}: each group with how many interests are tied to it and the one that weighs most,
    the best documented first, a hundred to a file."""
    keys = sorted(c.groups, key=lambda g: group_rank(c, g))
    pages = one_list('groups', 'Groups', 'the best documented first', keys)
    about = about_list('groups', [
        ('Interests', 'Each interest has its own page, where its validity is argued. Being motivated by an interest does not make it a need.'),
        ('Tied', 'How many of the interests have a finding standing behind the claim that they motivate this group more than other people.'),
        ('The interest that weighs most', 'The interest with the highest Interest score, Validity x Drives.'),
        ('Names', 'A group is named the way a neutral survey names it, with the other names people use on its page.')],
        [('conflicts.html', 'Conflicts')])
    def section(pg, i):
        o = ['<section>', pager(pages, i),
             '<table class="plain"><thead><tr><th>Group</th><th>Interests</th><th>Tied</th></tr></thead><tbody>']
        for g in pg['rows']:
            ns = group_needs(c, g)
            held = sum(1 for n in ns if tied(n))
            top = min(ns, key=need_order) if ns else None
            under = f'<div class="src">{esc(strip_period(c.text(top["pid"])))}</div>' if top else ''
            o.append(f'<tr><td class="t"><a href="g/{group_href(g)}">{esc(group_name(c, g))}</a>{under}</td><td>{len(ns)}</td><td>{held}</td></tr>')
        if not keys: o.append('<tr><td colspan="3" class="empty">No group has a page yet.</td></tr>')
        o.append('</tbody></table>' + pager(pages, i, 'Pages of this list, at its foot') + '</section>')
        return ''.join(o)
    return list_files(c, pages, 'Groups', 'Groups',
                      deck('Groups of people with a stake, each with the interests that motivate it and how sure the site is of each.'), section, about)


def conflict_items(c):
    """Every interest of every group, as (conflict, group key, interest), conflict by conflict (the most groups
    first), and within one the heaviest interest first."""
    by = {}
    for g in c.groups:
        for n in group_needs(c, g):
            if n['conflict']: by.setdefault(n['conflict'], []).append((g, n))
    order = sorted(by, key=lambda k: (-len({g for g, _ in by[k]}), k.lower()))
    return [(k, g, n) for k in order for g, n in sorted(by[k], key=lambda gn: (need_order(gn[1]), group_name(c, gn[0]).lower()))]


def conflict_pages(c):
    """Conflicts cut into the files it is written to (chain), and the file each conflict opens on, which is where its
    heading and its anchor are. Returns (items, files, where)."""
    if getattr(c, '_conflict_pages', (None,))[0] != LIST_PER:
        items = conflict_items(c)
        pages = one_list('conflicts', 'Interests', 'conflict by conflict, the most groups first', items)
        where = {}
        for pg in pages:
            for k, _, _ in pg['rows']: where.setdefault(k, pg['file'])
        c._conflict_pages = (LIST_PER, items, pages, where)
    return c._conflict_pages[1:]

def conflict_groups(c):
    """conflict -> the keys of the groups with an interest filed in it, by name."""
    if getattr(c, '_conflict_groups', None) is None:
        m = {}
        for k, g, _ in conflict_pages(c)[0]:
            if g not in m.setdefault(k, []): m[k].append(g)
        c._conflict_groups = {k: sorted(v, key=lambda g: group_name(c, g).lower()) for k, v in m.items()}
    return c._conflict_groups


def conflict_href(c, k):
    """The link to a conflict: the file of the conflicts list its heading is on, and its anchor."""
    return conflict_pages(c)[2].get(k, 'conflicts.html') + '#' + conflict_anchor(k)


def render_conflicts(c, title):
    """Conflicts, as {file: page}: each conflict a group has an interest at stake in, with every group's interests
    there, so the ones at odds and the ones shared can be read beside each other. A conflict cut at the end of a file
    carries on at the top of the next, marked as continued."""
    items, pages, where = conflict_pages(c)
    H = Html(c, 'p/', up='')
    about = about_list('conflicts', [
        ('Drives', 'How sure the site is that the interest motivates that group more than other people: the truth score of the claim that says so.'),
        ('Validity', 'Whether the interest should be honored, argued on its own page.'),
        ('Interest score', 'Validity x Drives. Each conflict lists its interests by it.'),
        ('Shared interests', 'Groups mostly share the same core interests. An interest two groups both hold is where a compromise between them can start.'),
        ('Conflicting interests', 'Where groups distrust or dislike each other, the question becomes whose interests get met at whose cost.')],
        [('groups.html', 'Groups')])
    def section(pg, i):
        o = ['<div>' + pager(pages, i)]
        runs = []
        for k, g, n in pg['rows']:
            if runs and runs[-1][0] == k: runs[-1][1].append((g, n))
            else: runs.append((k, [(g, n)]))
        for k, gns in runs:
            opens = where[k] == pg['file']
            o.append(f'<section><h2 id="{conflict_anchor(k)}"><span>{esc(k)}</span></h2>' if opens else f'<section><h2><span>{esc(k)}, continued</span></h2>')
            o.append('<table class="plain whole"><thead><tr><th>Group</th><th>Interest</th></tr></thead><tbody>')
            for g, n in gns:
                d = NOT_SHOWN if n['drives'] is None else H.num(n['drives'], n['tie'], const_label='No page argues the tie yet, so it reads 0.5')
                total = NOT_SHOWN if n['score'] is None else f'<b class="sc">{shown_product(n["validity"], n["drives"])}</b>'
                o.append(f'<tr><td class="u"><a href="g/{group_href(g)}">{esc(group_name(c, g))}</a></td><td class="t">{H.a(n["pid"])}{need_mark(n)}'
                         + figure_line(fact('Validity', H.num(n['validity'], n['pid']), tip=VALIDITY_TIP) + fact('Drives', d, tip=DRIVES_GROUP_TIP),
                                       fact('Interest score', total, tip=GROUP_TOTAL_TIP)) + '</td></tr>')
            o.append('</tbody></table></section>')
        if not items: o.append('<p class="empty">No group has an interest filed under a conflict yet.</p>')
        return ''.join(o) + pager(pages, i, 'Pages of this list, at its foot') + '</div>'
    return list_files(c, pages, 'Conflicts', 'Conflicts',
                      deck('Each conflict, with the interests every group has at stake in it.'), section, about)

def groups_card(c, n):
    """The home card for the groups: the best documented first, each with the interest that weighs most under its name
    and how many of its interests have something standing behind the tie, the column the list of groups ranks by."""
    o = ['<table class="scored mini"><thead><tr><th class="rk">#</th><th>Group</th><th><a href="lists.html#groups">Tied</a></th></tr></thead><tbody>']
    for i, g in enumerate(sorted(c.groups, key=lambda g: group_rank(c, g))[:n], 1):
        ns = group_needs(c, g)
        under = f'<div class="src">{esc(strip_period(c.text(min(ns, key=need_order)["pid"])))}</div>' if ns else ''
        o.append(f'<tr><td class="rk">{i}</td><td class="t"><a href="g/{group_href(g)}">{esc(group_name(c, g))}</a>{under}</td>'
                 f'<td class="sc">{sum(1 for x in ns if tied(x))}</td></tr>')
    return ''.join(o) + '</tbody></table>'


def conflicts_card(c, n):
    """The home card for the conflicts: the ones with interests from the most groups first, as the list of conflicts
    orders them, each with the interest that weighs most in it."""
    by = {}
    for k, g, nd in conflict_items(c): by.setdefault(k, []).append((g, nd))
    if not by: return ''
    o = ['<table class="scored mini"><thead><tr><th class="rk">#</th><th>Conflict</th><th><a href="lists.html#conflicts">Groups</a></th></tr></thead><tbody>']
    for i, k in enumerate(list(by)[:n], 1):
        o.append(f'<tr><td class="rk">{i}</td><td class="t"><a href="{conflict_href(c, k)}">{esc(k)}</a>'
                 f'<div class="src">{esc(strip_period(c.text(by[k][0][1]["pid"])))}</div></td><td class="sc">{len({g for g, _ in by[k]})}</td></tr>')
    return ''.join(o) + '</tbody></table>'


KINDS_OF_WORK = [('Book', 'Best books'), ('Study', 'Best studies'), ('Report', 'Best reports'), ('Article', 'Best articles'),
                 ('Film', 'Best films'), ('Song', 'Best songs'), ('Poem', 'Best poems'), ('Scripture', 'Best scriptures'), ('Image', 'Best images and cartoons'), ('Website', 'Best websites'), ('Podcast', 'Best podcasts'), ('Video', 'Best videos'), ('', 'Other works')]
# The yardsticks for "best". Every work is best until shown otherwise, and best by what is itself argued: each
# yardstick is a section of lists.html (id works-<key>) saying what it measures, how and why. `how` is computed
# (read from argued pages), counted, or typed (read from the criterion rows filed on work pages, never made up).
WORK_MEASURES = [
    ('accurate', 'Most accurate', 'Media truth score', 'computed', 'Does what it backs hold up?',
     'the belief pages that cite it, each weighed by how strongly the work bears on it'),
    ('important', 'Most influential', 'Influence', 'computed', 'Did it change what people think, say or do?',
     'the Influence Arguments on its own page'),
    ('made', 'Best made', 'Quality', 'computed', 'How well does it make its case?',
     'the Quality Arguments on its own page'),
    ('entertaining', 'Most entertaining', 'Reading', 'typed', 'Does it hold the people it reaches?',
     'a measurement typed on a work\'s page, under Objective Criteria, with its latest reading'),
    ('cited', 'Most cited here', 'Beliefs', 'counted', 'How many beliefs on this site cite it?',
     'a count of the belief pages that list it under Media Resources'),
]
MEASURE = {m[0]: m for m in WORK_MEASURES}
ENTERTAINING = re.compile(r'\bentertain|\benjoy', re.I)


def kind_anchor(typ):
    known = {k for k, _ in KINDS_OF_WORK}
    return ((typ if typ in known else '') or 'other').lower()

def works_by_kind(c):
    """Every work, by kind, each kind listed by title: a book and a study are not best at the same thing, and
    which yardstick ranks them is a separate question, answered once per yardstick (see kind_section)."""
    works = [p for p in c.specs if c.kind(p) == 'media']
    by = {}
    for mp in works: by.setdefault(c.specs[mp].get('typ') or '', []).append(mp)
    known = {k for k, _ in KINDS_OF_WORK}
    for k in list(by):
        if k not in known: by.setdefault('', []).extend(by.pop(k))
    return [(k, title, sorted(by[k], key=lambda m: (c.standalone(m).lower(), m))) for k, title in KINDS_OF_WORK if by.get(k)]

def work_cites(c, mp):
    """(belief page, side, the row) for every belief page that lists a work, supports first."""
    out = []
    for u, side in work_beliefs(c, mp):
        key = 'media_for' if side == 'supports' else 'media_against'
        for d in c.specs[u].get(key, []):
            if d.get('id') == mp: out.append((u, side, d))
    return out

def carried_truth(c, u, side):
    """How true the claim a work carries reads, from -1 to +1: the belief's own truth when the work supports it,
    the opposite when the work argues against it."""
    t = 2 * c.truth(u) - 1
    return round(t if side == 'supports' else -t, 9) + 0.0

def work_accuracy(c, mp):
    """How the beliefs a work backs read on their own pages, each weighed by its linkage, the linkage page that says how
    strongly the work bears on it (the constant when nobody has argued that). None when no belief cites it."""
    rows = [(carried_truth(c, u, side), c.pg(d.get('link'), DEFLINK)) for u, side, d in work_cites(c, mp)]
    w = sum(b for _, b in rows)
    return (round(sum(t * b for t, b in rows) / w, 9) + 0.0) if rows and w else None

def work_value(c, mp, key):
    if key == 'accurate': return work_accuracy(c, mp)
    if key == 'important': return c.stats(mp).get('impact')
    if key == 'made': return c.truth(mp)
    if key == 'cited': return len(work_beliefs(c, mp))
    return None

_MONTH = r'(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b'
_DAY = re.compile(rf'(?:of )?{_MONTH}|[-/.]\d{{1,2}}[-/.]\d|\.\d')
_DATE = re.compile(rf'\b(?:19|20)\d\d(?:-\d\d?){{0,2}}\b|\b\d{{1,2}}(?:st|nd|rd|th)? (?:of )?{_MONTH}|\b{_MONTH}\.? \d{{1,2}}\b', re.I)

def reading_figure(typed):
    """The figure a typed reading opens with, and what it counts, up to the source that follows it; None where it opens with
    words, a year (2024 with another figure after it is the year of that one: '2024 poll of 900 readers, 81%'), a day (12 Dec) or a
    place on a list (24th). Two readings can be put in order only where they count the same thing: 81% and 40% do, 1 award and
    3 awards do, and 3 of 5 clubs and 40 of 100 readers do not."""
    typed = str(typed or '')
    m = re.match(r'\s*(-?)([$\u00a3\u20ac]?)(\d+(?:,\d{3})*(?:\.\d+)?)(?![\d:])([^(,;:]*)', typed)
    if not m: return None
    unit = ' '.join(m.group(4).casefold().replace('per cent', '%').replace('percent', '%').split())
    if re.fullmatch(r'(?:19|20)\d\d', m.group(3)) and not m.group(2) and (not unit or unit[0] == '-' or re.search(r'\d', _DATE.sub('', typed[m.end(3):]))): return None
    if re.match(r'(?:st|nd|rd|th)\b', unit) or _DAY.match(unit): return None
    # one award and three awards, a story and stories, are counted in one unit; 5 m and 5 ms are not
    unit = re.sub(r'(?<=[a-z]{2})s*(?:ies?|ys?|es?|s)\b', '', unit.replace('people', 'person'))
    return float(m.group(1) + m.group(3).replace(',', '')), m.group(2) + ('%' if unit.startswith('%') else unit)

def yardstick(c, d):
    """What a criterion typed on a work's page measures by, in the words its page shows."""
    return strip_period(c.rowtext(d) if is_page(d.get('id')) else (d.get('text') or '').strip())

def work_criteria(c):
    """Every yardstick typed on a work's page, as an Objective Criteria row: {group: (name, [(work, row)])}. A
    row whose category or wording names entertainment is filed under Most entertaining; any other is a yardstick
    of its own, grouped by the page it points at (the duplicate check sends the same yardstick typed on two works
    to one page) or, failing that, by its words."""
    out = {}
    for mp in c.specs:
        if c.kind(mp) != 'media': continue
        for d in c.specs[mp].get('criteria', []):
            text = yardstick(c, d)
            if not text: continue
            cat = str(d.get('category') or '').strip().lower()
            if cat in ('entertaining', 'most entertaining') or ENTERTAINING.search(text): g, name = 'entertaining', MEASURE['entertaining'][1]
            elif is_page(d.get('id')): g, name = f'p{d["id"]}', text
            else: g, name = 't-' + IT.slug(text, 8), text
            out.setdefault(g, (name, []))[1].append((mp, d))
    return out

def comp_ranks(vals):
    """Competition ranks, highest first: two works with the same value share a rank, so a tie never reads as an
    order."""
    return [1 + sum(1 for w in vals if w > v + 1e-9) for v in vals]

def bears_line(c, mp, prefix='p/', n=44):
    rows = work_beliefs(c, mp)
    return '; '.join(f'{side} <a href="{prefix}{c.href(u)}">{esc(c.short(u, n))}</a>' for u, side in rows)

def work_note(c, mp, prefix='p/'):
    """One line under a work: its kind and the belief it bears on most, so a list of titles says what each is for."""
    rows = work_beliefs(c, mp); kind = c.specs[mp].get('typ') or 'Work'
    if not rows: return esc(kind)
    u, side = rows[0]
    return f'{esc(kind)} · {side} <a href="{prefix}{c.href(u)}">{esc(strip_period(c.short(u, 60)))}</a>' + (f' and {len(rows) - 1} more' if len(rows) > 1 else '')

def measure_cell(key, v):
    if v is None: return ''
    if key == 'cited': return str(v)
    return sf(v) if key == 'accurate' else f2(v)

def works_table(c, ps, key, note=None, prefix='p/', mini_=True, limit=None):
    """A ranked list of works under one yardstick, with competition ranks. The number column links to what the
    yardstick means; anything longer than a number goes under the title. `limit` keeps the highest so many."""
    vals = [work_value(c, mp, key) for mp in ps]
    order = sorted(range(len(ps)), key=lambda i: (-(vals[i] if vals[i] is not None else -9), c.standalone(ps[i]).lower()))[:limit]
    # ranked as printed: two works that read +0.05 share a rank, though one is +0.0512 and the other +0.0487
    ranks = comp_ranks([-9 if vals[i] is None else vals[i] if key == 'cited' else round(vals[i], 2) for i in order])
    _, name, col, *_ = MEASURE[key]
    o = [f'<table class="scored{" mini" if mini_ else ""}"><thead><tr><th class="rk">#</th><th>Work</th><th><a href="lists.html#works-{key}">{esc(col)}</a></th></tr></thead><tbody>']
    for r, i in zip(ranks, order):
        mp = ps[i]
        under = f'<div class="src">{note(mp)}</div>' if note else ''
        o.append(f'<tr><td class="rk">{r}</td><td class="t"><a href="{prefix}{c.href(mp)}">{esc(c.standalone(mp))}</a>{under}</td><td class="sc">{measure_cell(key, vals[i])}</td></tr>')
    return ''.join(o) + '</tbody></table>'

def readings_of(rows):
    """Of the works a yardstick is typed on, those with a reading for it."""
    return [(mp, d) for mp, d in rows if (d.get('latest') or '').strip()]

def typed_table(c, rows, prefix='p/'):
    """The works carrying a typed yardstick, with each reading. Readings are ranked only when every one of them opens
    with a figure, all on one yardstick and in one unit; any others are listed by title, because two sentences cannot be
    put in order without someone arguing which is higher, and neither can a share of readers and a count of laughs."""
    figures = [reading_figure(d.get('latest')) for _, d in rows]
    ranked = bool(rows) and None not in figures and len({unit for _, unit in figures}) == len({yardstick(c, d) for _, d in rows}) == 1
    nums = [f[0] for f in figures] if ranked else []
    idx = sorted(range(len(rows)), key=lambda i: ((-nums[i]) if ranked else 0, c.standalone(rows[i][0]).lower()))
    ranks = comp_ranks([nums[i] for i in idx]) if ranked else None
    o = ['<table class="scored mini"><thead><tr>' + ('<th class="rk">#</th>' if ranked else '') + '<th>Work</th><th>Latest reading</th></tr></thead><tbody>']
    for j, i in enumerate(idx):
        mp, d = rows[i]
        how = f'<div class="src">Measured by: {linked(d["method"])}</div>' if d.get('method') else ''
        reading = linked(d.get('latest') or '')
        o.append('<tr>' + (f'<td class="rk">{ranks[j]}</td>' if ranked else '') + f'<td class="t"><a href="{prefix}{c.href(mp)}">{esc(c.standalone(mp))}</a>{how}</td><td class="u">{reading}</td></tr>')
    note = '' if ranked else '<p class="cap">Listed by title, because these are not all figures on one yardstick in one unit.</p>'
    return ''.join(o) + '</tbody></table>' + note

def plural_kind(heading):
    return heading.replace('Best ', '').replace('Other works', 'works')

def one_of(things):
    """One of a kind of work: 'a study', 'a book', 'an image or cartoon', without the article."""
    return ' or '.join(t[:-3] + 'y' if t.endswith('ies') else t[:-1] for t in things.split(' and '))

YARD_SHOWN = 10

def kind_pages(c, k, heading, ps):
    """The works of one kind by title with every number, cut into files of LIST_PER as the kind grows: media-<kind>.html,
    media-<kind>-2.html and on, reached from the kind's section of the list of works."""
    things = plural_kind(heading)
    pages = chain([{'stem': f'media-{kind_anchor(k)}', 'name': things[0].upper() + things[1:], 'order': 'by title', 'rows': ps}])
    for pg in pages: pg['one'] = one_of(things); pg['anchor'] = kind_anchor(k)
    return pages

def by_title_table(c, ps):
    """Every work given, by title, with all its numbers; under each what it shows, the belief it bears on most, and the
    reading of every yardstick somebody typed on its page."""
    heads = ''.join(f'<th><a href="lists.html#works-{key}">{esc(col)}</a></th>' for key, name, col, how, *_ in WORK_MEASURES if how != 'typed')
    o = [f'<table class="scored whole"><thead><tr><th>Work</th>{heads}</tr></thead><tbody>']
    for mp in ps:
        shows = f'<div class="src">What it shows: {esc(strip_period(c.specs[mp]["bridge"]))}.</div>' if c.specs[mp].get('bridge') else ''
        on = bears_line(c, mp)
        on = f'<div class="src">{on[0].upper() + on[1:]}</div>' if on else ''
        typed = ''.join(f'<div class="src">{esc(yardstick(c, d))}: {linked(d["latest"].strip())}</div>' for d in c.specs[mp].get('criteria', []) if yardstick(c, d) and (d.get('latest') or '').strip())
        cells = ''.join(f'<td>{measure_cell(key, work_value(c, mp, key))}</td>' for key, name, col, how, *_ in WORK_MEASURES if how != 'typed')
        o.append(f'<tr><td class="t"><a href="p/{c.href(mp)}">{esc(c.standalone(mp))}</a>{shows}{on}{typed}</td>{cells}</tr>')
    return ''.join(o) + '</tbody></table>'

def tells_apart(c, ps, key):
    """Whether these works read differently under a yardstick the site works out, so that it can rank them."""
    return len({round(v, 4) for v in (work_value(c, mp, key) for mp in ps) if v is not None}) > 1

def kind_section(c, k, heading, ps, crit, pages):
    """One kind of work: a short ranked list under every yardstick that tells these works apart (the YARD_SHOWN highest,
    folded to its first few), one line naming the yardsticks every work of the kind reads the same on, and the way to every work of the kind by
    title with all its numbers (`pages`, from kind_pages, a hundred to a file). The only work of its kind is listed with its
    numbers, because there is nothing to rank it against and nothing for it to read the same as."""
    things = plural_kind(heading)
    one = one_of(things)
    o = [f'<section><h2 id="{kind_anchor(k)}"><span>{esc(heading)}</span></h2>']
    cards, flat = [], []
    for key, name, col, how, q, src in WORK_MEASURES:
        title = f'<h3><a href="lists.html#works-{key}">{esc(name)}</a></h3>'
        if how == 'typed':
            rows = [(mp, d) for mp, d in readings_of(crit.get(key, ('', []))[1]) if mp in ps]
            if rows: cards.append(f'<div class="yard">{title}{typed_table(c, rows)}</div>')
            continue
        got = [v for v in (work_value(c, mp, key) for mp in ps) if v is not None]
        if tells_apart(c, ps, key):
            top = (f'<p class="cap">The {YARD_SHOWN} highest of {len(ps)}; every {esc(one)}, with its reading, is in <a href="{pages[0]["file"]}">the list by title</a>.</p>'
                   if len(ps) > YARD_SHOWN else '')
            cards.append(f'<div class="yard">{title}{works_table(c, ps, key, limit=YARD_SHOWN)}{top}</div>')
        elif got and len(ps) > 1: flat.append((name, measure_cell(key, got[0])))
    for g, (name, rows) in sorted(crit.items()):
        if g == 'entertaining': continue
        rows = [(mp, d) for mp, d in readings_of(rows) if mp in ps]
        if rows: cards.append(f'<div class="yard"><h3><a href="lists.html#works-proposed">{esc(name)}</a></h3><p class="cap">Proposed on a work&apos;s page as a yardstick for a great {esc(one)}.</p>{typed_table(c, rows)}</div>')
    if cards: o.append('<div class="yards">' + ''.join(cards) + '</div>')
    if len(ps) == 1: o.append(by_title_table(c, ps))
    lines = []
    if flat:
        lines.append(f'Not ranked, because every {esc(one)} reads the same: ' + '; '.join(f'<a href="lists.html#works-{_measure_key(n)}">{esc(n.lower())}</a> (all {v})' for n, v in flat) + '.')
    o += [f'<p class="cap">{x}</p>' for x in lines]
    o.append(see_all(pages[0]['file'], len(ps), f'{esc(things)} by title, with every reading'))
    return ''.join(o) + '</section>'

def kind_files(c, title, pages, about):
    """One kind's list by title, as {file: page}: every work of the kind with all its numbers, a hundred to a file, the
    breadcrumb leading back to the kind's section of the list of works, where the best under each yardstick are."""
    out = {}
    works = [mp for pg in pages for mp in pg['rows']]
    ranks = any(how != 'typed' and tells_apart(c, works, key) for key, _, _, how, *_ in WORK_MEASURES)
    for i, pg in enumerate(pages):
        where = pg['name'] + (f', page {pg["n"]}' if pg['of'] > 1 else '')
        o = [root_head(f'{title}: {where}', [('Home', 'index.html'), (title, f'media.html#{pg["anchor"]}'), (where, '')], main_class='index'),
             f'<p class="kind">Idea Stock Exchange</p><h1>Every {esc(pg["one"])}, by title</h1>',
             deck(f'Each {pg["one"]} cited here with its reading under every yardstick for best'
                  + ('; the list of works ranks them by each yardstick that tells them apart.' if ranks else '.')),
             f'<section><h2><span>{esc(pg["name"])}, by title</span></h2>',
             pager(pages, i), by_title_table(c, pg['rows']), pager(pages, i, 'Pages of this list, at its foot'), '</section>',
             about, stamp(c) + FOOT]
        out[pg['file']] = ''.join(o)
    return out

def _measure_key(name):
    return next(k for k, n, *_ in WORK_MEASURES if n == name)

# The home card says best, so it ranks by a yardstick that reads the work: the arguments on its own page, or how many
# beliefs cite it. Most accurate is not one. It reads the beliefs a work is filed under, turned around when the work
# is filed against one, so about half the works cited show below zero for standing on the side a belief's page reads
# against today. The card ranked by it and listed, under a title that says best, a study at -0.35 with nothing on its
# own page argued against it. A bar on that number would hide sound work for the side it is filed on, so the card
# leaves that yardstick to media.html, which ranks every kind under it and says what its sign means.
OF_THE_WORK = ('important', 'made', 'cited')
# where a work nobody has argued about starts under a yardstick argued on its own page
WORK_START = {'important': 0.5, 'made': 0.5}

def stands_as_best(c, mp):
    """Whether the home card, whose title says best, may list a work: not while the arguments on the work's own page
    have moved it below where every work starts, at the two decimals a page shows, under any yardstick argued there.
    That holds whatever the card ranks by, a list by title included, because the line under the title says a work
    counts as best until an argument on its own page shows otherwise. How few beliefs cite a work holds none back."""
    return all(v is None or MARKET.shown(v) >= start for v, start in ((work_value(c, mp, k), s) for k, s in WORK_START.items()))

def share_first(c, works, key):
    """Whether the works a card would number all read the same under its yardstick, as printed. The yardstick is chosen
    over every work the card can list, so it can put a fourth work below three that tie, and the card would then number
    three works 1, 1, 1: an order of nothing."""
    return len(works) > 1 and len({measure_cell(key, work_value(c, p, key)) for p in works}) == 1

def home_measure(c, works):
    """The first yardstick of the work itself (OF_THE_WORK) that puts one of these works above the rest, for the home
    card; None when none does yet. Under a yardstick argued on a work's own page that takes a work above where every
    work starts, at the two decimals a page shows. With 356 of 361 works at 0.50 and five argued down to 0.49 the
    yardstick told works apart and the card listed three works tied first at 0.50, an order of nothing: the works
    argued down are left off by the card's bar already, so a yardstick that only argues works down ranks no card."""
    for key, name, col, how, *_ in WORK_MEASURES:
        if key not in OF_THE_WORK: continue
        vals = [v for v in (work_value(c, mp, key) for mp in works) if v is not None]
        if len({round(v, 4) for v in vals}) < 2: continue
        if key in WORK_START and not any(MARKET.shown(v) > WORK_START[key] for v in vals): continue
        return key
    return None

def best_works(c, limit, key):
    """Works of any kind in the home card's order: the highest first under the yardstick given, or by title when the
    card has none."""
    works = [p for p in c.specs if c.kind(p) == 'media']
    if key is None: return sorted(works, key=lambda m: (c.standalone(m).lower(), m))[:limit]
    return sorted(works, key=lambda m: (-(work_value(c, m, key) if work_value(c, m, key) is not None else -9), c.standalone(m).lower(), m))[:limit]

def home_works(c, n):
    """The home card: its yardstick, the works it lists and every work in its order. The card lists only works over
    the engagement bar that stand on their own pages, so the yardstick is the first that puts one of those above the
    rest (home_measure). Chosen
    over every work cited, Most cited here told works apart and the card numbered three works that each showed one
    belief. With no such yardstick the works are listed by title and carry no number. The card says best, so a work
    argued down on its own page is left off whichever yardstick the card takes (stands_as_best); media.html keeps it."""
    works = [p for p in c.specs if c.kind(p) == 'media']
    key = home_measure(c, [w for w in engaged(c, works) if stands_as_best(c, w)])
    order = best_works(c, len(works), key)
    return key, home_rows(c, order, n, stands_as_best), order

def render_media_index(c, title):
    """Every work cited anywhere, by kind, each kind ranked under every yardstick for best that the tables can
    answer. Best is the default (a work is on the shelf until shown otherwise), and the yardstick is open: each
    one is explained on lists.html, and a reader can propose another on any work's page."""
    title = 'Best books, studies and reports'
    o = [root_head(title, [('Home', 'index.html'), (title, '')], main_class='index')]
    o.append(f'<p class="kind">Idea Stock Exchange</p><h1>{title}</h1>')
    o.append(deck('Every book, study, report, article and film cited here, by kind, under each yardstick for best.'))
    groups = works_by_kind(c)
    crit = work_criteria(c)
    allw = [mp for _, _, ps in groups for mp in ps]
    kinds = {k: kind_pages(c, k, heading, ps) for k, heading, ps in groups}
    # the yardsticks themselves, before any list ranked by them
    o.append('<section id="yardsticks"><h2><span>What best can mean</span></h2>')
    o.append('<table class="scored whole"><thead><tr><th>Yardstick, and what it is worked out from</th><th>So far</th></tr></thead><tbody>')
    for key, name, col, how, q, src in WORK_MEASURES:
        if how == 'typed':
            n = len({mp for mp, _ in readings_of(crit.get(key, ('', []))[1])})
            now = f'read for {n} work{"s" if n != 1 else ""}' if n else ''
            tag = f'{n} read' if n else ''
        else:
            got = [v for v in (work_value(c, mp, key) for mp in allw) if v is not None]
            spread = len({round(v, 4) for v in got})
            now = (f'tells works apart ({spread} different values)' if spread > 1 else
                   (f'every work reads {measure_cell(key, got[0])} until someone argues one' if got else ''))
            tag = 'ranks works' if spread > 1 else ('all tied' if got else '')
        # a yardstick nothing is read by yet keeps its line, because the line is what says how to give it a reading, and says nothing more
        so_far = f' So far: {esc(now)}.' if now else ''
        o.append(f'<tr><td class="t"><a href="lists.html#works-{key}">{esc(name)}</a>: {esc(q)}<div class="src">Worked out from {esc(src)}.{so_far}</div></td><td>{esc(tag)}</td></tr>')
    for g, (name, rows) in sorted(crit.items()):
        if g == 'entertaining': continue
        n = len({mp for mp, _ in readings_of(rows)})
        so_far = f' So far: read for {n} work{"s" if n != 1 else ""}.' if n else ''
        o.append(f'<tr><td class="t"><a href="lists.html#works-proposed">{esc(name)}</a><div class="src">Proposed by a reader; worked out from the readings typed on each work&apos;s page.{so_far}</div></td><td>{f"{n} read" if n else ""}</td></tr>')
    o.append('</tbody></table>')
    o.append('<p class="cap">Each yardstick links to what it measures, how it is worked out and why it is tracked. '
             'A yardstick is itself a claim: one that cannot tell a great work from a poor one should lose to one that can. '
             '<a href="#propose">Propose another</a>.</p></section>')
    for k, heading, ps in groups:
        o.append(kind_section(c, k, heading, ps, crit, kinds[k]))
    if not groups: o.append('<p class="empty">No work has a page yet.</p>')
    # taking part: a yardstick is filed on a work's page, as one of its Objective Criteria; a work is filed on the
    # page of the belief it bears on, under Media Resources. The two forms pick that page from a list.
    o.append('<section id="propose"><h2><span>Propose a yardstick or a work</span></h2>')
    o.append(f'<p class="take" id="take-part"><strong>Add to this list.</strong> Each link below opens a form; pick the work or the belief from the list in it. Submitting opens a prefilled '
             f'GitHub issue; you need a free account (<a href="{SIGNUP}" rel="nofollow">sign up</a>). {NEXT_NOTE} Without an account, the Copy as text '
             'button in each form puts your submission on the clipboard so you can send it another way.</p>')
    forms = []
    if allw:
        forms.append(add_form('', 'criterion', 'agree', None, choose=[(c.key[mp], c.short(mp, 70)) for mp in sorted(allw, key=lambda m: c.standalone(m).lower())],
                              choose_label='The work to read it on first',
                              override={'label': 'Propose a yardstick for best', 'hint': 'What makes a work best, as a measurement people who disagree would accept in advance',
                                        'reading': 'The latest reading for this work: the figure first, then its source (optional)'}))
    bs = sorted(c.beliefs, key=lambda b: c.standalone(b).lower())
    if bs:
        forms.append(add_form('', 'media', 'agree', None, choose=[(c.key[b], c.short(b, 70)) for b in bs], choose_label='The belief it bears on',
                              override={'label': 'Propose a book, study or film'}))
    o.append('<div class="forms wide">' + ''.join(forms) + '</div></section>')
    about = about_list('works', [
        ('Best until shown otherwise', 'Every work cited on a belief page counts as one of the best on its question. It moves down only when an argument on '
                                       'its own page moves it, and it is never taken off the shelf.'),
        ('Best by what', 'The most accurate work on a question, the most influential one and the most entertaining one are often three different works. '
                         'Which of those should count for most is argued like everything else here.'),
        ('A yardstick with no reading', 'Each kind of work is ranked under every yardstick that tells its works apart. One with no reading is in the table of yardsticks and on no list.')])
    o.append(about)
    o.append(take_part_foot('a book, study or film is added on the page of the belief it bears on, under Media Resources; reasons about how well it is made and whether it changed anything go on the work\'s own page, and so does a yardstick, under Objective Criteria.'))
    o.append(stamp(c) + contribute_script('') + FOOT)
    out = {'media.html': collapse_tables(''.join(o))}
    for pages in kinds.values(): out.update(kind_files(c, title, pages, about))
    return out

CSS = r'''
:root{--ink:#1b2130;--ink2:#4a5468;--mute:#656f81;--ground:#f5f7f9;--paper:#ffffff;--line:#d9dee7;--navy:#1f3864;--navy2:#2f4f86;--head:#f0f3f6;--agree:#e9f7ea;--agree-ink:#2e6f40;--dis:#fbeaea;--dis-ink:#a23b3b;--const:#666f7e;--tile:#eef2f7;--bar:#1f3864;--serif:"Source Serif 4",Georgia,"Times New Roman",serif;--sans:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--ink:#e6e9f0;--ink2:#b6bdcb;--mute:#8792a6;--ground:#12161f;--paper:#1a2030;--line:#2c3446;--navy:#8fb0d9;--navy2:#a9c2e6;--head:#202a3d;--agree:#17301f;--agree-ink:#8fd19b;--dis:#3a2021;--dis-ink:#f0a2a2;--const:#8892a4;--tile:#222b3d;--bar:#2f4f86}}
:root[data-theme="dark"]{--ink:#e6e9f0;--ink2:#b6bdcb;--mute:#8792a6;--ground:#12161f;--paper:#1a2030;--line:#2c3446;--navy:#8fb0d9;--navy2:#a9c2e6;--head:#202a3d;--agree:#17301f;--agree-ink:#8fd19b;--dis:#3a2021;--dis-ink:#f0a2a2;--const:#8892a4;--tile:#222b3d;--bar:#2f4f86}
*{box-sizing:border-box}html{color-scheme:light dark}body{margin:0;background:var(--ground);color:var(--ink);font:15px/1.5 var(--sans)}
main{max-width:1180px;margin:0 auto;padding-block:20px 56px;padding-inline:20px}
a{color:var(--navy);text-decoration:none;border-bottom:1px solid color-mix(in srgb,var(--navy) 35%,transparent)}a:hover{border-bottom-color:var(--navy)}a:focus-visible{outline:2px solid var(--navy2);outline-offset:2px}
abbr[title]{text-decoration:none;cursor:inherit}
td.t>a:first-child,td.t>.patl+a,h1 a,h2 a,h3 a,.views a,.goes a,.links a,.toc a,.sibs a,.dir a,.facts a,.help a,a.argue,a.post,.kindq a{border-bottom-color:transparent}
td.t>a:first-child:hover,td.t>.patl+a:hover,h1 a:hover,h2 a:hover,h3 a:hover,.views a:hover,.goes a:hover,.links a:hover,.toc a:hover,.sibs a:hover,.dir a:hover,.facts a:hover,.help a:hover,a.argue:hover,a.post:hover,.kindq a:hover{border-bottom-color:currentColor}
.crumb{text-align:right;margin:0 0 6px;font-size:13px;color:var(--ink2)}.crumb a{border:none}
.kind{margin:0;font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--mute);font-weight:600}.kind a{color:inherit;border-bottom-color:transparent}.kind a:hover,.kind a:focus-visible{border-bottom-color:currentColor}
h1{font-family:var(--serif);font-weight:600;font-size:clamp(22px,2.6vw,32px);line-height:1.22;margin:4px 0 8px;text-wrap:pretty}
h1.q>span{display:block}h1.q>span+span{padding-left:1.2em}
.hs{display:inline-block;vertical-align:middle;margin-left:.3em;font:500 .6em/1 var(--sans);font-variant-numeric:tabular-nums;color:var(--mute);background:var(--tile);border:1px solid var(--line);border-radius:4px;padding:.3em .45em;cursor:pointer}
.hs.still{cursor:default}.hs.still:hover{color:var(--mute);border-color:var(--line)}main.index h1 .on{font-size:.7em;font-weight:400;color:var(--ink2);margin-top:6px}
.hs b{font-weight:600;color:var(--ink);margin-left:.15em}.hs:hover{color:var(--navy);border-color:var(--navy)}.hs:focus-visible{outline:2px solid var(--navy2);outline-offset:2px}
.how{border:1px solid var(--line);border-radius:6px;background:var(--paper);color:var(--ink);padding:14px 16px;margin:26px 0 0;font-size:13.5px}
.how p{margin:0 0 8px}.how p:last-child{margin:0}.how .ht{font:600 16px/1.3 var(--sans);margin:0 30px 10px 0}.how .form{font-variant-numeric:tabular-nums;color:var(--ink2)}.how .more{text-align:left}.how .x{display:none}
.meta{margin:0 0 14px;color:var(--mute);font-size:12px;text-align:right}main.topic .meta{color:var(--ink2);font-size:13px;text-align:left}.due{margin:0 0 14px;color:var(--ink2);font-size:13px}
.filed{text-wrap:balance;margin:26px 0 0;color:var(--mute);font-size:12px;text-align:right}
main:is(#claim,.topic,.group) :is(.blurb,.tot,.cap.below,.consts,.help){color:var(--mute);font-size:12px;text-align:right;text-wrap:balance;max-width:860px;margin-left:auto}
.meta a:has(.dm){border-bottom:0}.meta .dm{margin-left:0}
section{margin:26px 0 0}section.card{background:var(--paper);border:1px solid var(--line);border-radius:6px;padding:14px 16px}
h2{display:flex;align-items:center;justify-content:space-between;gap:12px;background:var(--bar);color:#fff;font:600 15px/1.3 var(--sans);padding:7px 12px;margin:0 0 8px;border-radius:3px}
h2 .wiki{color:#fff;border-bottom-color:transparent;font-weight:400;font-size:12px;white-space:nowrap}h2 .wiki:hover{border-bottom-color:#fff}
h3{font:600 13px/1.3 var(--sans);margin:0 0 6px;padding:5px 10px;border-radius:3px}h3.sub .wiki{float:right}h3.sub{margin-top:14px;background:var(--head);color:var(--ink2)}h4.sub{font:600 13px/1.3 var(--sans);margin:12px 0 6px;padding:0 10px;color:var(--ink2)}
.side>:is(h4,h5){font:600 13px/1.3 var(--sans);margin:0 0 6px;padding:5px 10px;border-radius:3px}.side.agree>:is(h3,h4,h5){background:var(--agree);color:var(--agree-ink)}.side.disagree>:is(h3,h4,h5){background:var(--dis);color:var(--dis-ink)}.sides.even .side>:is(h3,h4,h5){background:var(--head);color:var(--ink2)}.lab.nb{white-space:nowrap}
.blurb{margin:12px 0 0;color:var(--ink2);font-size:13px}
.sides{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,540px),1fr));gap:16px}.sides>*{min-width:0}.scored tbody td.empty:not(.t):not(.u):not(.pat):not(.dl),.plain td.empty{white-space:normal}@media (max-width:1000px){table.scored td.t{min-width:9em}table.scored td.u:not(.t):not(.rk),table.scored td.dl:not(.t):not(.rk),table.scored td.pat:not(.t):not(.rk){min-width:6em}table.scored thead th:not(:nth-child(2)){white-space:normal}table.plain th,table.plain td,table.scored th,table.scored td{padding-inline:4px}table.plain th,table.scored th{font-size:11px}}@media (max-width:900px){.sides{grid-template-columns:1fr}}
.reads{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:0 16px}
main.topic h1{font-size:clamp(24px,3vw,34px)}main.topic h2.th{display:block;background:none;color:var(--ink);font:700 20px/1.3 var(--sans);padding:0;margin:28px 0 6px;border-bottom:2px solid var(--line)}
.metrics{border:1px solid var(--line);background:var(--tile);padding:10px;text-align:center;font-size:14px}.metrics p{margin:0}.metrics .fine,.fine{font-size:11.5px;color:var(--mute);margin-top:6px}
.callout{border-left:5px solid var(--navy);background:color-mix(in srgb,var(--navy) 6%,var(--paper));padding:10px 14px;margin:15px 0;font-size:13px}
.cap{font-size:13px;color:var(--ink2);margin:0 0 8px}.see{font-size:12px;color:var(--ink2);text-align:right;margin:2px 0 8px}.insight{font-size:13px;background:color-mix(in srgb,var(--navy) 6%,var(--paper));padding:10px;border-left:4px solid var(--navy);margin:0 0 8px}
table.tpl{margin-bottom:2em}table.tpl th{text-transform:none;letter-spacing:0;font-size:12.5px}table.tpl td{border:1px solid var(--line);font-size:13.5px}table.tpl td.band{text-align:center;white-space:nowrap}table.tpl td.num{text-align:center;font-variant-numeric:tabular-nums}
table.tpl td.branch{text-align:center;font-size:12px;color:var(--mute)}table.tpl .sub{font-size:85%;font-weight:normal;color:var(--mute)}
.b-n100{background:#ffcccc;color:#3a1010}.b-n50{background:#ffe6e6;color:#3a1010}.b-0{background:#ffffcc;color:#3a3410}.b-p50{background:#e6ffe6;color:#0f3a14}.b-p100{background:#ccffcc;color:#0f3a14}
.more{margin:6px 0 0;font-size:13px;text-align:right}.more a{border:none;font-weight:600}
.xt{position:absolute;opacity:0;width:1px;height:1px;pointer-events:none}.xl{display:block;font-size:12px;color:var(--navy);cursor:pointer;margin:4px 0 0;font-weight:600}
.xl::before{content:"▸ "}.xt:checked+.xl{color:var(--mute);font-size:0}.xt:checked+.xl::before{content:"▾ All shown. Show fewer";font-size:12px}.xt:focus-visible+.xl{outline:2px solid var(--navy2);outline-offset:2px}
table:has(+.xt:not(:checked)) tr.xtra{display:none}
@supports not selector(:has(*)){.xl,.xt{display:none}}
@media print{tr.xtra{display:table-row!important}.xl,.xt{display:none}}
.dir{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px 28px;margin:14px 0 4px}
.cat .cn{font:600 16px/1.3 var(--serif);border:none}.cat .sub{font-size:13px;color:var(--ink2);margin-top:2px}.cat .sub a{border:none}.dn{font-size:12px;color:var(--mute)}
.sibs{margin:0;padding-left:20px;font-size:14px}.sibs li{margin:4px 0}tr.lowc td{color:var(--ink2)}
.add{display:block;position:static;width:100%;max-width:100%;min-width:0;border:2px solid var(--navy);background:color-mix(in srgb,var(--navy) 6%,var(--paper));color:var(--ink);padding:12px 14px;margin:12px 0 0;font-size:13.5px}
.add label{display:block;font-weight:600;margin:0 0 4px}.add label.lab{margin-top:4px}
.add textarea,.add input:not([type=hidden]),.add select{display:block;width:100%;max-width:100%;min-width:0;font:inherit;padding:7px 9px;margin:0 0 6px;border:1px solid var(--line);border-radius:4px;background:var(--paper);color:var(--ink)}
textarea.share{display:block;width:100%;max-width:100%;box-sizing:border-box;font:inherit;font-size:.92em;padding:8px 10px;border:1px solid var(--line);border-radius:4px;background:var(--paper);color:var(--ink);resize:vertical}
.add textarea{min-height:3.4em;resize:vertical}.add textarea:focus-visible,.add input:focus-visible,.add select:focus-visible{outline:2px solid var(--navy2);outline-offset:1px}
.add button{max-width:100%;font:600 13px/1.3 var(--sans);padding:7px 12px;border:1px solid var(--navy);border-radius:4px;background:var(--navy);color:var(--paper);cursor:pointer}
.add button:hover{background:var(--navy2);border-color:var(--navy2)}.add button:focus-visible{outline:2px solid var(--navy2);outline-offset:2px}
.add .lean{margin:6px 0 0;font-size:13px;color:var(--dis-ink)}.add .lean:empty{display:none}.add .dup{margin:8px 0 0;font-size:13px}.add .dup:empty{display:none}.add .dup ul{margin:4px 0 0;padding-left:18px}.add .dup li{margin:3px 0}
.add .fine{margin:8px 0 0}.add .fine.about{margin:0 0 8px}.add .est{display:flex;gap:6px}.add .est input{min-width:0;flex:1}.side .add{margin-top:10px}
.forms{display:flex;flex-wrap:wrap;gap:0 22px;margin-top:6px}.forms .add{flex:1 1 100%;margin:0}.forms.wide{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:10px;margin-top:12px}
table.engine{width:auto;min-width:min(100%,460px)}.addlink{display:block;width:fit-content;max-width:100%;margin:6px 0 0;padding:5px 0;border:0;background:none;color:var(--navy);font:600 13px/1.3 var(--sans);text-align:left;cursor:pointer}
.addlink::before{content:"+ "}.addlink:hover{text-decoration:underline}.addlink:focus-visible{outline:2px solid var(--navy2);outline-offset:2px}.forms .addlink{margin:0}
button.addlink[popovertarget],.add .x{display:none}
@supports selector(:popover-open){
button.addlink[popovertarget]{display:block}.forms.wide{display:flex;gap:0 22px;margin-top:6px}
.add[popover]:not(:popover-open):not(:target),.add[data-wired]:not(:popover-open){display:none}
.add[popover]:popover-open{position:fixed;inset:max(12px,10vh) 0 auto;margin:0 auto;width:min(560px,calc(100vw - 24px));max-height:calc(100dvh - max(12px,10vh) - 12px);overflow:auto;border:1px solid var(--line);border-radius:8px;background:var(--paper);padding:16px 18px;box-shadow:0 14px 44px rgba(0,0,0,.3)}
.add[popover]:popover-open::backdrop{background:rgba(12,18,32,.5)}
.add[popover]:popover-open>label:not(.lab){font-size:15px;margin:0 30px 8px 0}
.add[popover]:popover-open .x{display:block;position:absolute;top:8px;right:8px;padding:2px 8px;border:0;background:none;color:var(--mute);font:400 22px/1 var(--sans)}
.add[popover]:popover-open .x:hover{background:none;color:var(--ink)}
.how[popover]:not(:popover-open){display:none}
.how[popover]:popover-open{position:fixed;inset:max(12px,10vh) 0 auto;margin:0 auto;width:min(600px,calc(100vw - 24px));max-height:calc(100dvh - max(12px,10vh) - 12px);overflow:auto;border-radius:8px;padding:16px 18px;box-shadow:0 14px 44px rgba(0,0,0,.3)}
.how[popover]:popover-open::backdrop{background:rgba(12,18,32,.5)}
.how[popover]:popover-open .x{display:block;position:absolute;top:8px;right:8px;padding:2px 8px;border:0;background:none;color:var(--mute);font:400 22px/1 var(--sans);cursor:pointer}
.how[popover]:popover-open .x:hover{color:var(--ink)}
}
.yards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:14px;margin:6px 0 12px}.yard{background:var(--paper);border:1px solid var(--line);border-radius:6px;padding:10px 14px;min-width:0}.yard h3{background:var(--head);margin:0 0 4px}.yard h3 a{border:none}.yard .cap{margin:0 0 6px}.cap.below{margin:8px 0 0}.cap.below+.see{margin:2px 0 0}
.take{font-size:13.5px;color:var(--ink2);border-left:3px solid var(--navy);padding:6px 10px;margin:10px 0}
dl.who{display:grid;grid-template-columns:minmax(9em,max-content) 1fr;gap:6px 16px;margin:8px 0 4px;font-size:14px}dl.who dt{font-weight:600;color:var(--ink2)}dl.who dd{margin:0}
@media (max-width:640px){dl.who{grid-template-columns:1fr;gap:2px}dl.who dd{margin-bottom:8px}}
.rankby{margin:6px 0;font:13px/1.4 var(--sans);color:var(--ink2)}.rankby button{background:var(--paper);color:var(--navy);margin:0 0 4px 6px;padding:4px 10px}.rankby button[aria-pressed=true]{background:var(--navy);color:var(--paper)}
ul.gaps{margin:6px 0;padding-left:20px;font-size:14px;color:var(--ink2)}
.needs{margin-top:5px;color:var(--ink2)}.needs .nd{white-space:nowrap;color:var(--mute)}.needs .vl{color:var(--mute)}.alike{margin-top:5px;color:var(--ink2)}.alike .nd{white-space:nowrap;color:var(--mute)}.alike .vl{color:var(--mute)}.alike>span+span+span{display:block;margin-top:2px}.needs>span+span+span{display:block;margin-top:2px}.votes .vl{color:var(--mute);font-weight:400}td .votes+.votes{margin-top:2px}.add button.copy{background:var(--paper);color:var(--navy);margin-left:6px}
.votes{display:inline-block;vertical-align:middle;margin-left:.3em;font:500 .5em/1 var(--sans);white-space:normal}
.votes .vote{display:inline-flex;align-items:center;min-height:24px;box-sizing:border-box;gap:.35em;padding:.3em .6em;margin-right:.2em;border:1px solid var(--line);border-radius:999px;background:var(--paper);color:var(--ink2);font-variant-numeric:tabular-nums}
.votes .vote::before{content:"";width:1.2em;height:1.2em;flex:none;background:currentColor;-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3'/%3E%3C/svg%3E") center/contain no-repeat;mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3'/%3E%3C/svg%3E") center/contain no-repeat}
.votes .vote.down::before{transform:rotate(180deg)}
.votes .vote.up:hover{color:var(--agree-ink);border-color:var(--agree-ink);background:var(--agree)}.votes .vote.down:hover{color:var(--dis-ink);border-color:var(--dis-ink);background:var(--dis)}
.sr{position:absolute;width:1px;height:1px;margin:-1px;padding:0;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
.rate{display:flex;flex-wrap:wrap;align-items:center;gap:4px;margin:6px 0 10px;font-size:13px;color:var(--mute)}.rate:empty{display:none}.rate .q{color:var(--ink2);margin-right:4px}.rate button{min-width:28px;min-height:28px;padding:0 4px;border:1px solid var(--line);border-radius:6px;background:var(--paper);color:var(--ink2);font:600 12px/1 var(--sans);cursor:pointer}.rate button:hover,.rate button[aria-pressed=true]{background:var(--navy);border-color:var(--navy);color:var(--paper)}.votes .vote[aria-pressed=true]{font-weight:700}.votes .vote.up[aria-pressed=true]{color:var(--agree-ink);border-color:var(--agree-ink);background:var(--agree)}.votes .vote.down[aria-pressed=true]{color:var(--dis-ink);border-color:var(--dis-ink);background:var(--dis)}.votes .vn.mine{white-space:normal}.votes .vn{color:var(--mute);font-weight:400;white-space:nowrap}td.day{white-space:nowrap}
td .votes{display:block;margin:4px 0 0;font-size:11px}td .votes .vn{white-space:normal}
td a.argue{display:block;margin:2px 0 0;font:500 11px/1.3 var(--sans);color:var(--mute)}table.vocab code{font-size:11px;color:var(--mute)}td code{overflow-wrap:anywhere}p code{overflow-wrap:anywhere}table.fields td.t code{overflow-wrap:normal;white-space:nowrap}table.grouped td{vertical-align:top}table.grouped td.t{width:26%}table.grouped tr.cont td{border-top:0;padding-top:0}.vk{margin:0 0 10px}.vk:last-child{margin-bottom:0}.vk a.post{font:500 12px var(--sans);margin-left:4px}.vk code{white-space:nowrap}.vk .ex{color:var(--mute);font-style:italic}#jumps span:not([hidden])~span:not([hidden])::before{content:' \00b7  '}table.grouped .vl{font:600 10px/1.4 var(--sans);letter-spacing:.06em;text-transform:uppercase;color:var(--mute);margin:0 0 4px}@media (max-width:640px){table.grouped td[data-l]:empty{display:none}table.grouped td[data-l],table.grouped td.both{flex:1 1 100%}}ul.cq{margin:4px 0 0;padding-left:1.2em;font-size:13px}pre.brief{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px;background:var(--paper);border:1px solid var(--line);padding:10px}pre.outline{white-space:pre;overflow-x:auto;font-size:13px;line-height:1.45;background:var(--paper);border:1px solid var(--line);padding:10px;margin:10px 0}ol.steps{font-size:13.5px;color:var(--ink2);padding-left:1.4em}ol.steps li{margin:3px 0}.outline-link{margin:4px 0 10px}
@media print{.add,.addlink,.rate,.votes,a.argue,.acts,.how{display:none}}
.b-gen{background:#eef3f8;color:#1b2130}.b-sub{background:#f4f9ff;color:#1b2130}.e-1{background:#e8f5e9;color:#0f3a14}.e-2{background:#c8e6c9;color:#0f3a14}.e-3{background:#fff9c4;color:#3a3410}.e-4{background:#ffe082;color:#3a2a10}
table{width:100%;border-collapse:collapse;font-size:13px;background:var(--paper)}th{background:var(--head);color:var(--ink2);font-weight:600;text-align:left;padding:6px 8px;font-size:11px;letter-spacing:.04em;text-transform:uppercase}
td{padding:6px 8px;border-top:1px solid var(--line);vertical-align:top}td.t{font-family:var(--serif);font-size:14.5px;line-height:1.35;overflow-wrap:break-word}td.u{color:var(--ink2);font-size:13px}td a[rel~=noopener]{overflow-wrap:anywhere}
table.scored td.t,table.all td.t{width:100%}table.all td.t{overflow-wrap:anywhere}table.scored td:not(.t):not(.rk),table.scored th:not(:nth-child(2)){width:1%;white-space:nowrap}.scored td.u:not(.t):not(.rk),.scored td.dl:not(.t):not(.rk),.scored td.pat:not(.t):not(.rk){white-space:normal;width:auto;min-width:11em;max-width:18em}.scored td.t{min-width:14em}
td.t .src a{border-bottom-color:color-mix(in srgb,var(--navy) 22%,transparent)}td.t a:hover,td.t a:focus-visible{border-bottom-color:var(--navy)}
.scored td:not(.t):not(.u):not(.pat):not(.dl){text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap;width:3.7em;padding-inline:5px}.scored th{padding-inline:5px}.scored th:first-child,.scored td:first-child{padding-left:8px}.scored td.rk,.plain td.rk{width:1.8em;color:var(--mute);text-align:right;font-variant-numeric:tabular-nums}
td.sc{font-weight:600}.patl{display:block;font:600 10.5px/1.3 var(--sans);letter-spacing:.06em;text-transform:uppercase;color:var(--navy);margin-bottom:2px}td.pat{font-size:11.5px;font-weight:600;color:var(--navy);width:8em}td.dl{font-size:12px;color:var(--ink2)}td.n1{text-align:right;width:4.6em}td.ex{color:var(--ink2);font-size:13px}
.px{margin:0 0 0 8px;padding:2px 0;border:0;background:none;color:var(--navy);font:600 12.5px/1.4 var(--sans);cursor:pointer}.px:hover{color:var(--navy2)}.px:focus-visible{outline:2px solid var(--navy2);outline-offset:2px}iframe.pxc{display:block;width:100%;max-width:400px;height:280px;margin:6px 0;border:0;border-radius:16px;color-scheme:light}@media print{.px,iframe.pxc{display:none}}
.n{font-variant-numeric:tabular-nums}.n.c,.c{color:var(--const);border:none}.typed{color:var(--ink)}.src{font-size:12px;color:var(--mute);font-family:var(--sans);margin-top:2px}
.empty{color:var(--mute);font-style:italic}
.fx{display:flex;flex-wrap:wrap;align-items:baseline;gap:1px 14px;margin:4px 0 0;font:12px/1.5 var(--sans);color:var(--mute);font-variant-numeric:tabular-nums}
.fx .f{white-space:nowrap}.fx .f .n,.fx .f .u{white-space:normal}.fx .k{display:none;cursor:default;font-weight:600}
.fx .n{color:var(--ink2)}.fx .n.c{color:var(--const)}.fx a.n{color:var(--navy);border-bottom-color:color-mix(in srgb,var(--navy) 35%,transparent)}
.fx a.fa{color:var(--navy);border-bottom-color:color-mix(in srgb,var(--navy) 35%,transparent)}.fx a.fa:hover{border-bottom-color:currentColor}
.fx .r{display:flex;gap:0 14px;margin-left:auto}.fx .sc{font-size:13px;font-weight:600;color:var(--ink)}
.sides>.side{container:side/inline-size}.sides+.sides{margin-top:18px}
@media screen and (hover:hover){@container side (max-width:659px){.fx .f{position:relative}.fx .k{display:inline}.fx .k+.w{position:absolute;width:1px;height:1px;margin:-1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;user-select:none}
.fx :is(.f:hover,.f:has(:focus-visible)) .k+.w{bottom:100%;left:50%;transform:translateX(-50%);z-index:3;width:auto;height:auto;margin:0 0 2px;overflow:visible;clip:auto;padding:1px 7px;border:1px solid transparent;border-radius:4px;background:var(--ink);color:var(--paper);font-weight:600;line-height:1.4;pointer-events:none}}}
.acts{display:flex;flex-wrap:wrap;align-items:center;gap:2px 14px;margin:5px 0 0}.acts .votes,.acts .votes+.votes{display:inline-block;margin:0}.acts a.argue{display:inline;margin:0}
.item{border-top:1px solid var(--line);padding:10px 2px;font-size:13.5px}.item .cl{font-family:var(--serif);font-size:14.5px;line-height:1.35;overflow-wrap:anywhere}.item .cl a,.val summary{border-bottom-color:transparent}.item .cl a:hover{border-bottom-color:currentColor}#ask li>a,#differ li>a{border-bottom-color:color-mix(in srgb,var(--navy) 35%,transparent)}
.ans{font-size:13px;display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:8px 0 0}.ans .src{flex-basis:100%;margin:0}.ans input[type=range]{flex:1 1 140px;max-width:260px;min-width:0;min-height:24px;accent-color:var(--navy2)}.ans input.idle{opacity:.45}.ans output{min-width:6.5em}
.ans button,.rankby label,#mine-app .acts button,#mine-app .acts .file{font:600 12.5px/1.3 var(--sans)}.ans button,#mine-app .acts button{padding:6px 10px;min-height:28px;border:1px solid var(--line);border-radius:4px;background:var(--paper);color:var(--navy);cursor:pointer}
.ans button:hover,#mine-app .acts button:hover{border-color:var(--navy)}.ans button[aria-pressed=true]{background:var(--navy);border-color:var(--navy);color:var(--paper)}.ans button:disabled{color:var(--mute);cursor:default}.ans .btns{display:inline-flex;gap:4px}
.ans button:focus-visible,#mine-app .acts button:focus-visible,.ans input:focus-visible,.ans select:focus-visible{outline:2px solid var(--navy2);outline-offset:2px}.ans select{font:inherit;max-width:100%;padding:4px 6px;border:1px solid var(--line);border-radius:4px;background:var(--paper);color:var(--ink)}
.nest{border-left:2px solid var(--line);margin:8px 0 0 4px;padding-left:12px}.item details>summary,.val summary{cursor:pointer;color:var(--navy);font-size:12.5px;font-weight:600;margin-top:8px}
.verdict{font-size:20px;margin:8px 0}.verdict .lab{display:block;margin:0 0 2px}.bar{height:12px;border-radius:6px;margin:0 0 12px;border:1px solid var(--line);background:linear-gradient(90deg,var(--agree-ink) var(--for,50%),var(--dis-ink) var(--for,50%))}
.val{display:grid;grid-template-columns:minmax(12em,1fr) minmax(0,2fr) 9em;align-items:center;gap:2px 14px;border-top:1px solid var(--line);padding:6px 2px;font-size:13.5px}.val .ans{margin:0}.val details{grid-column:1/-1}@media (max-width:640px){.val{grid-template-columns:1fr}}
#mine-app .acts .file input{font:inherit;font-weight:400;max-width:100%}
#forecast-app button,#forecast-app .acts .file{font:600 12.5px/1.3 var(--sans)}#forecast-app button{padding:6px 10px;min-height:28px;border:1px solid var(--line);border-radius:4px;background:var(--paper);color:var(--navy);cursor:pointer}
#forecast-app button:hover{border-color:var(--navy)}#forecast-app button:disabled{color:var(--mute);cursor:default}#forecast-app button:focus-visible,#forecast-app input:focus-visible{outline:2px solid var(--navy2);outline-offset:2px}
#forecast-app input[type=number]{font:inherit;width:4.6em;padding:4px 6px;border:1px solid var(--line);border-radius:4px;background:var(--paper);color:var(--ink)}#forecast-app .acts .file input{font:inherit;font-weight:400;max-width:100%}
.tot{margin:8px 0 0;font-size:13px;color:var(--ink2);font-variant-numeric:tabular-nums}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-bottom:12px}@media (max-width:820px){.tiles{grid-template-columns:1fr 1fr}}
.tile{background:var(--tile);border-radius:5px;padding:10px 12px}.tile .lab{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);font-weight:600}.tile .big{font-size:26px;font-weight:600;font-variant-numeric:tabular-nums;line-height:1.1;margin:2px 0}.tile .sub{font-size:12px;color:var(--ink2)}
dl.readout{margin:0;display:grid;grid-template-columns:max-content 1fr;gap:6px 14px;font-size:13.5px}dl.readout dt{font-weight:600;color:var(--ink2)}dl.readout dd{margin:0}dd.bl{font-family:var(--serif);font-size:14.5px}
.typed-note{color:var(--mute);font-size:12px;font-family:var(--sans)}@media (max-width:600px){dl.readout{grid-template-columns:1fr}}
.lab{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute);font-weight:600;margin-right:6px}
.form,.pair,.ro,.bl{margin:8px 0;font-size:13.5px}p.bl{font-family:var(--serif);font-size:15px}.ro{color:var(--ink2)}
p.wording{margin:0 0 14px;font-size:13px;color:var(--mute);font-family:var(--serif);text-align:right;text-wrap:balance}
.conn td.lab{width:11em;vertical-align:middle}.check td.lab{width:26em;text-transform:none;letter-spacing:0;font-size:13px;color:var(--ink2);font-weight:600}
tr.lb td{background:color-mix(in srgb,var(--head) 60%,transparent)}
.consts{font-size:12px;color:var(--mute);margin:8px 0 0}
.cite{font-size:12.5px;color:var(--ink2);margin:10px 0 0;padding:8px 10px;background:var(--tile);border-radius:4px}
.skip{position:absolute;left:-9999px;top:0;background:var(--paper);color:var(--ink);padding:10px 14px;border:2px solid var(--navy);border-radius:0 0 4px 0;z-index:10}
.skip:focus{left:0}
@media (max-width:640px){table thead{display:none}table tr{display:flex;flex-wrap:wrap;gap:3px 14px;padding:8px 6px;border-top:1px solid var(--line)}table td{border:0;padding:0;width:auto!important;white-space:normal!important;text-align:left!important}td.t,td.u,td.dl,td.ex,td.lab,.check td.lab,.conn td.lab{flex:1 1 100%;width:auto!important}td.t{overflow-wrap:anywhere}td.rk{display:none}td[data-l]::before{content:attr(data-l);display:block;font-size:10px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute);font-weight:600}table.tpl td{border:0}table.tpl td.band{padding:2px 6px}table.tpl td.branch::before{display:none}td.u[data-l]::before,td.dl[data-l]::before,td.ex[data-l]::before{display:inline;margin-right:6px}td:empty{display:none}table.engine td.t{flex:1 1 60%}table.engine td.sc{flex:0 0 auto}table.engine td[data-l]::before{display:none}tr.lb td{background:none}tr.lb{background:color-mix(in srgb,var(--head) 60%,transparent)}}
main.index h1{font-size:clamp(24px,3vw,36px)}.lede{font-size:15px;color:var(--ink2)}
.deck{font:italic 400 17px/1.4 var(--serif);color:var(--ink2);margin:0 0 12px}.deck .jump{font:600 13px/1.4 var(--sans);margin-left:8px;white-space:nowrap}
.facts{font-size:13.5px;color:var(--ink2);margin:0 0 10px}.facts b{color:var(--ink);font-variant-numeric:tabular-nums}
.notes{display:flex;flex-wrap:wrap;gap:12px 28px;margin:10px 0 0}.note{flex:1 1 250px;min-width:0}.notes.c3 .note{flex-basis:300px}
.note h3{background:none;padding:0;margin:0 0 2px;font:600 13px/1.4 var(--sans);color:var(--ink)}.note p{margin:0;font-size:13px;color:var(--ink2)}
.hc{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:4px 8px;margin:18px 0 14px;font:500 12px/1.2 var(--sans);color:var(--ink2);font-variant-numeric:tabular-nums}
.hy{position:relative;width:3.4em}.hy span{position:absolute;right:0;transform:translateY(-50%)}.hy:nth-of-type(3) span{right:auto;left:0;font-weight:700;color:var(--ink)}
.hp{position:relative;height:120px;touch-action:pan-y}.hp svg{display:block;width:100%;height:100%;overflow:visible}.hp path{fill:none;stroke:var(--navy);stroke-width:2;stroke-linejoin:round;vector-effect:non-scaling-stroke}.hp path.z{stroke:var(--line);stroke-width:1}
.hp i{position:absolute;left:100%;box-sizing:content-box;width:8px;height:8px;margin:-6px 0 0 -6px;border:2px solid var(--ground);border-radius:50%;background:var(--navy)}.hc>p{grid-column:2;display:flex;justify-content:space-between;margin:0;color:var(--mute)}
.hp u{position:absolute;top:0;bottom:0;width:1px;background:var(--mute);pointer-events:none}.hp u b{position:absolute;bottom:100%;left:0;padding:2px 6px;border-radius:4px;background:var(--ink);color:var(--paper);font-weight:500;white-space:nowrap}.hp u.end b{left:auto;right:0}
.mv{display:flex;gap:10px}.mv+.mv{margin-top:6px}.mv>b{flex:0 0 3.4em;text-align:right;font:600 13px/1.5 var(--sans);font-variant-numeric:tabular-nums}.hist td{white-space:nowrap}.hist td.u{white-space:normal;width:100%}
.goes{margin:12px 0 0;font-size:13px}.goes a{font-weight:600}h2 .n{font-weight:400;font-size:12px;white-space:nowrap}
.toc{columns:240px;column-gap:28px;margin:0 0 4px;padding-left:18px;font-size:13.5px}.toc li{padding:2px 0;break-inside:avoid}
.help{font-size:13px;margin:14px 0 0}
.explain{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2fr) minmax(0,1fr);gap:8px 28px}.explain p{margin:0;font-size:13.5px;color:var(--ink2)}.explain strong{color:var(--ink)}
.two{display:grid;grid-template-columns:minmax(0,1.8fr) minmax(0,1fr);gap:0 28px;align-items:start}
.qa{margin:0 0 12px}.qa h3{background:none;padding:0;margin:0 0 2px;font:600 15px/1.35 var(--serif);color:var(--ink)}.qa p{margin:0;font-size:14px;color:var(--ink2)}
.map h3{background:var(--head);color:var(--ink2);margin:10px 0 4px}.map h2+h3{margin-top:0}.map .links{margin:0}
@media (max-width:820px){.explain,.two{grid-template-columns:1fr}}
.beliefs{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px;margin:14px 0}
.pop{font-size:13.5px;margin:0 0 10px;padding:8px 10px;background:color-mix(in srgb,var(--navy) 6%,var(--paper));border-left:3px solid var(--navy)}.under{font-size:13px;color:var(--ink2);margin:6px 0 0}.dm{display:inline-block;font:600 10.5px/1.4 var(--sans);letter-spacing:.04em;text-transform:uppercase;color:var(--ink2);border:1px solid var(--line);border-radius:3px;padding:0 5px;vertical-align:middle;margin-left:4px}.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}.cards{column-width:320px;column-gap:18px;margin-top:18px}.cards.js{column-width:auto;display:flex;gap:18px;align-items:flex-start}.cards.js>.col{flex:1 1 0;min-width:0}.card{background:var(--paper);border:1px solid var(--line);border-radius:6px;padding:12px 16px;margin:0 0 18px;break-inside:avoid;display:inline-block;width:100%;box-sizing:border-box}.card h2{margin-top:2px}.card .dir{grid-template-columns:1fr;gap:8px}.mini{font-size:13px}.mini td.t{min-width:0}.mini td.sc{white-space:normal;min-width:4em}.find label{display:block;font-size:13px;color:var(--ink2)}.find input{width:100%;box-sizing:border-box;padding:8px;font:inherit;border:1px solid var(--line);border-radius:4px}.hits{padding-left:20px;font-size:14px}.links{padding-left:18px;font-size:14px}.links li{margin:4px 0}
.bcard{display:block;background:var(--paper);border:1px solid var(--line);border-radius:6px;padding:14px 16px;color:var(--ink)}.bcard:hover{border-color:var(--navy)}
.bcard .bt{font-family:var(--serif);font-size:16px;line-height:1.35;font-weight:600;margin-bottom:8px}.bcard .bn{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:var(--ink2)}.bcard .bn b{font-size:15px;color:var(--ink);font-variant-numeric:tabular-nums}.bcard .bb{margin-top:8px;font-size:13px;color:var(--ink2)}
ul.tree,ul.tree ul{list-style:none;margin:0;padding-left:0}ul.tree ul{padding-left:18px;border-left:1px solid var(--line);margin-left:6px}
ul.tree li{margin:4px 0;font-size:13.5px}ul.tree summary{cursor:pointer;font-weight:600}.tn{color:var(--ink2);font-variant-numeric:tabular-nums;margin-left:6px}.tk{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--mute);margin-left:4px}
.m{font-size:11px;letter-spacing:.04em;text-transform:uppercase;color:var(--mute);border:1px solid var(--line);border-radius:3px;padding:0 5px;margin-left:3px}
[class^="side-"]{font-size:11px;letter-spacing:.04em;text-transform:uppercase;font-weight:600;margin-right:4px}.side-agree,.side-supporting,.side-if{color:var(--agree-ink)}.side-disagree,.side-weakening{color:var(--dis-ink)}.side-interest,.side-reason{color:var(--mute)}
.tablewrap{overflow-x:auto}table.all td.t{font-size:13.5px}
/* two claims on a row, side by side at the same width; on a phone the second says what it is */
table.scored.pair td.t,table.scored.pair th:nth-child(4){width:50%}
@media (max-width:640px){table.pair td.t~td.t::before{content:"Filed against it";display:block;margin-top:4px;font:600 10px/1.4 var(--sans);letter-spacing:.08em;text-transform:uppercase;color:var(--mute)}}
.find{margin:0 0 10px;font-size:13px;color:var(--ink2)}
.views{font-size:13.5px;margin:0 0 8px;padding:7px 10px;background:var(--tile);border-radius:4px;line-height:1.9}.views a.on{font-weight:600}
.g{color:var(--const)}
details.rest{margin:10px 0 0;font-size:13.5px}details.rest>summary{cursor:pointer;font-weight:600;color:var(--navy)}details.rest .sibs{margin-top:6px}
details.how{font-size:13px;margin:1px 0 0;padding:0;border:0;background:none}details.how>summary{cursor:pointer;color:var(--ink2);line-height:1.4}details.how>div{margin:4px 0 0 14px}
.find label{font-weight:600}
.find input{font:inherit;padding:6px 10px;max-width:100%;border:1px solid var(--line);border-radius:4px;background:var(--paper);color:var(--ink)}
.find input:focus-visible,.filter input:focus-visible,.filter select:focus-visible{outline:2px solid var(--navy2);outline-offset:1px}
.filter{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:0 0 10px;font-size:13px;color:var(--ink2)}.filter label{font-weight:600}
.filter input{flex:1 1 240px;max-width:440px;min-width:0;font:inherit;padding:6px 10px;border:1px solid var(--line);border-radius:4px;background:var(--paper);color:var(--ink)}
.filter select{font:inherit;padding:5px 8px;border:1px solid var(--line);border-radius:4px;background:var(--paper);color:var(--ink)}
.filter #qn{margin-left:auto;color:var(--mute);font-variant-numeric:tabular-nums}
.filter button,.bring button{font:600 13px/1.3 var(--sans);padding:7px 12px;border:1px solid var(--navy);border-radius:4px;background:var(--navy);color:var(--paper);cursor:pointer}
[hidden]{display:none!important}
.pager{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:6px 16px;margin:0 0 10px;font-size:13.5px;color:var(--ink2)}
.pager b{color:var(--ink);font-variant-numeric:tabular-nums}.pager .go{display:flex;flex-wrap:wrap;align-items:center;gap:4px}
.pager .go a,.pager .go strong{min-width:2.3em;padding:5px 9px;text-align:center;border:1px solid var(--line);border-radius:4px;font-variant-numeric:tabular-nums;text-decoration:none}
.pager .go a:hover{background:var(--tile)}.pager .go a[rel]{font-weight:600}.pager .go strong{background:var(--navy);border-color:var(--navy);color:var(--paper)}
.pager .go .gap{color:var(--mute);padding:0 2px}table+.pager,section+.pager,.filter+.pager,.tablewrap+.pager{margin:12px 0 0}
@media (max-width:640px){.pager .go a,.pager .go strong{padding:9px 12px}}
table.all th{white-space:nowrap;vertical-align:bottom}table.all thead{position:sticky;top:0;z-index:1}table.all th.grp{text-align:center;border-bottom:1px solid var(--line)}table.all th.total,table.all td.total{font-weight:600}@media (min-width:641px){table.all th.grp,table.all td.sc+td.part{border-left:1px solid var(--line)}table.all th.grp,table.all th.total,table.all td.total{border-right:1px solid var(--line)}}table.all th a{color:inherit}table.all th small,table.all td small.wt{display:block;font-size:11px;font-weight:400;text-transform:none;letter-spacing:0;color:var(--mute)}
table.all td:not(.t):not(.u){white-space:nowrap;font-variant-numeric:tabular-nums}
@media print{.find,.filter{display:none}}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
@media print{
 :root{--ink:#000;--ink2:#222;--mute:#444;--const:#444;--paper:#fff;--ground:#fff;--head:#fff;--tile:#fff;--line:#999;--navy:#000;--agree:#fff;--dis:#fff;--agree-ink:#000;--dis-ink:#000}
 body{background:#fff;font-size:10.5pt}main{max-width:none;padding:0}
 .skip,.crumb,.wiki{display:none}
 .sides{grid-template-columns:1fr;gap:8pt}
 h2{background:none;color:#000;border-bottom:1.5pt solid #000;border-radius:0;padding:2pt 0}
 h3,.side>:is(h4,h5){background:none!important;color:#000;border-bottom:.5pt solid #666;padding:2pt 0}
 section{break-inside:auto;margin-top:12pt}tr,.tile,.bcard{break-inside:avoid}
 h1,h2,h3{break-after:avoid}
 table{font-size:9pt}th{background:none;border-bottom:1pt solid #000}
 .tiles{grid-template-columns:repeat(4,1fr)}
 details{display:block}details>summary{list-style:none}
 a{color:#000;border-bottom:none;text-decoration:underline}
 main::after{content:"Idea Stock Exchange \00b7  SITE_ADDRESS";display:block;margin-top:14pt;padding-top:6pt;border-top:.5pt solid #999;font-size:8.5pt;color:#333}
}
'''.replace('SITE_ADDRESS', ADDRESS.SHORT)

# ------------------------------------------------------------------------------------------------ main
AIF_PARTS = (('args', 'agree', 1), ('args', 'disagree', -1), ('evid', 'for', 1), ('evid', 'against', -1))

def filed_as_argument(c, p):
    """What a page lists as reasons and findings, for the files that hold the argument alone (aif.py, argdown.py): each
    (page or None, words, side, linkage page or None). A listing that points at a page this build does not publish keeps
    its words, as it does on the page."""
    sp = c.specs.get(p) or {}
    for part, side, sign in AIF_PARTS:
        for d in (sp.get(part) or {}).get(side, []):
            page = d['id'] if is_page(d.get('id')) and d['id'] in c.key else None
            words = c.standalone(page) if page is not None else c.rowtext(d)
            if str(words or '').strip():
                yield page, words, sign, (d['link'] if is_page(d.get('link')) and d['link'] in c.specs else None)

def filed_on_link(c, l):
    """What a linkage page lists for and against the step it argues. What the step needs to be true supports the step,
    beside the reasons filed for the link."""
    needs = [(h['id'] if is_page(h.get('id')) and h['id'] in c.key else None, h) for h in c.helping(l)]
    return [(q, w, sign) for q, w, sign, _ in filed_as_argument(c, l)] + [(q, c.standalone(q) if q is not None else c.rowtext(h), 1) for q, h in needs]

def aif_map(c, pid):
    """A belief with everything beneath it as an argument map another tool opens (aif.py): its reasons and findings,
    theirs in turn, and the reasons and necessary helping arguments filed on each listing's linkage page."""
    at = lambda p: PUBLIC + 'p/' + c.href(p)
    return AIF.nodeset(pid, c.standalone, lambda p: list(filed_as_argument(c, p)), lambda l: filed_on_link(c, l), url=at,
                      generator={'name': 'Idea Stock Exchange', 'page': at(pid), 'about': PUBLIC + BUILDERS.PAGE,
                                  'holds': 'reasons and findings, and the reasons and necessary helping arguments filed on each linkage page',
                                  'left_out': AIF.LEFT_OUT})

def argdown_file(c, pid):
    """The same argument in Argdown, the plain-text format (argdown.py)."""
    return ARGDOWN.document(pid, lambda p: c.key[p], c.standalone, lambda p: list(filed_as_argument(c, p)), lambda l: filed_on_link(c, l),
                            head={'title': c.standalone(pid), 'author': 'Idea Stock Exchange', 'source': PUBLIC + 'p/' + c.href(pid),
                                  'pages': PUBLIC + 'p/[title].html', 'about': PUBLIC + BUILDERS.PAGE, 'left_out': ARGDOWN.LEFT_OUT,
              'selection': {'excludeDisconnected': False}})     # else a belief nothing is filed on draws nothing

AMEL_PARTS = (('benefits', 'benefit'), ('costs', 'detriment'), ('obst_sup', 'obstacle'), ('obst_opp', 'obstacle against'), ('compromise', 'mitigation'))

def ameliorate_topic(c, pid):
    """A belief as a topic file Ameliorate opens (ameliorate.py): its costs, benefits, obstacles and compromises, and its
    reasons and findings with theirs in turn. A listing that points at a page this build does not publish keeps its words."""
    def held(d):
        page = d['id'] if is_page(d.get('id')) and d['id'] in c.key else None
        return page, c.standalone(page) if page is not None else c.rowtext(d)
    def filed(p):
        sp = c.specs.get(pid if p is None else p) or {}
        return [held(d) + (sign,) for part, side, sign in AIF_PARTS for d in (sp.get(part) or {}).get(side, []) if str(held(d)[1] or '').strip()]
    sp = c.specs[pid]; at = lambda p: PUBLIC + 'p/' + c.href(pid if p is None else p)
    parts = [(kind,) + held(d) for k, kind in AMEL_PARTS for d in sp.get(k) or [] if str(held(d)[1] or '').strip()]
    return AMEL.topic(c.key[pid], c.standalone(pid), claim_kind(c, pid)[0] == 'policy', filed, parts, url=at,
                      about=f'From the Idea Stock Exchange: {at(None)}. Left out: {AMEL.LEFT_OUT}.')


ENTRY_PARTS = (('agree', 'reasons', 'for'), ('disagree', 'reasons', 'against'), ('for', 'evidence', 'for'),
               ('against', 'evidence', 'against'), ('pt', 'predictions', 'for'), ('pf', 'predictions', 'against'))

def entries_json(c, pid):
    """Each reason, finding and prediction listed on a belief or claim page, named by the listed page's key, with the
    figures on its line. A program that wants a belief's tree with its numbers walks these from file to file: before
    this the page's file named what it lists by a number that changes from build to build, and no file held the
    figures on a line at all. The names are the page's own (Truth, Argument score, Linkage, Importance, Uniqueness,
    Total score); `counted` is false for a claim listed twice on a side, which counts once, at its heaviest."""
    sp, s = c.specs[pid], c.stats(pid)
    filed = {'agree': sp['args']['agree'], 'disagree': sp['args']['disagree'], 'for': sp['evid']['for'], 'against': sp['evid']['against'],
             'pt': sp.get('pred_true', []), 'pf': sp.get('pred_false', [])}
    key = lambda v: c.key.get(v) if is_page(v) else None
    out = []
    for sec, section, side in ENTRY_PARTS:
        for d, r in zip(filed[sec], s['rows'][sec]):
            e = {'page': key(d.get('id')), 'text': c.rowtext(d), 'section': section, 'side': side,
                 'truth': round(float(r['truth']), 6), 'argument_score': round(float(r['below']), 6) + 0.0,
                 'linkage': round(float(r['link']), 6), 'importance': round(float(r['imp']), 6), 'uniqueness': round(float(r['uniq']), 6)}
            if section == 'evidence': e['strength'] = round(TALLY.finding_strength(c.specs.get(d.get('id'))), 6)
            e.update(total_score=round(float(r['weight']), 6) + 0.0, counted=bool(r['counted']),
                     helping_arguments=[key(h.get('id')) for h in c.helping(d.get('link')) if key(h.get('id'))],
                     linkage_page=key(d.get('link')), importance_page=key(d.get('imp')), uniqueness_page=key(d.get('uniq')))
            if section == 'predictions': e['interests_at_stake'] = [{'page': key(i), 'side': {'agree': 'for', 'disagree': 'against'}.get(on, on)} for i, on in at_stake(c, pid, d)]
            out.append(e)
    return out


# The four groups of claims like a claim, most general first: the heading each has on a uniqueness page.
SAYINGS = (('general', 'Upstream (More General)'), ('same', 'The Same Point in Other Words'),
           ('specific', 'Downstream (More Specific)'), ('extreme', 'More Extreme'), ('moderate', 'More Moderate'),
           ('near', 'Close in Wording'))
SAYINGS_SHOWN = 8

def filed_sayings(c):
    """page -> [(group, the other page, how it was filed, the page that argues it or None)], from what people have filed:
    a broader or narrower belief listed on either page, a similar wording listed on either, and an equivalence or
    uniqueness page that names the two. A uniqueness page argues whether two make one point, and so does an equivalence
    page still at its start, so neither puts them in a group (None) and what else is filed, or their wording, does. A
    broader or narrower belief filed on the disagree side is a principle the claim runs against, not a way of saying it, so
    the pair is kept off both pages ('apart'). Made once a build."""
    if getattr(c, '_filed_sayings', None) is None:
        by = {}
        def put(a, group, b, how, argued=None):
            if is_page(a) and is_page(b) and a != b and a in c.key and b in c.key: by.setdefault(a, []).append((group, b, how, argued))
        for e in c.norm_edges:
            a, b, sec = e.get('page_id'), e.get('claim_id'), e.get('section')
            if sec in ('upstream', 'downstream') and e.get('side') == 'disagree': put(a, 'apart', b, 'listed'); put(b, 'apart', a, 'listed')
            elif sec == 'upstream': put(a, 'general', b, 'listed'); put(b, 'specific', a, 'listed')
            elif sec == 'downstream': put(a, 'specific', b, 'listed'); put(b, 'general', a, 'listed')
            elif sec == 'similar' and e.get('side') == 'extreme': put(a, 'extreme', b, 'listed'); put(b, 'moderate', a, 'listed')
            elif sec == 'similar' and e.get('side') == 'moderate': put(a, 'moderate', b, 'listed'); put(b, 'extreme', a, 'listed')
            elif sec == 'similar': put(a, 'same', b, 'listed'); put(b, 'same', a, 'listed')
        for a, others in c.equivalents.items():
            for b, _, q in others: put(a, 'same' if c.truth(q) > 0.5 else None, b, 'equivalence', q)
        for pid, sp in c.specs.items():
            if c.kind(pid) == 'uniqueness':
                x, z = sp.get('x'), sp.get('z') or sp.get('y')
                put(x, None, z, 'uniqueness', pid); put(z, None, x, 'uniqueness', pid)
        c._filed_sayings = by
    return c._filed_sayings.get

def sayings_of(c, pid):
    """Every claim like this one, as {group: [(page, how alike the wordings read or None, how it was placed, the page that
    argues it or None)]}: what people filed first, then what the wording alone shows (similarity.sayings). A claim is in
    one group, the one somebody filed it in when anybody has. Two pages one of which lists the other share a subject, so
    wording alone never shows one as close to the other, and never shows a conclusion as the broader version of what is
    listed under it (a poll about a belief quotes the belief). What a claim restates and adds to stays: the finding under a
    reason is often the reason with less said."""
    out, seen = {g: [] for g, _ in SAYINGS}, {}
    alike = lambda b: round(c.sim.between(pid, b), 6) if pid in c.sim.texts and b in c.sim.texts else None
    # an argued pair says more than a listed one, so it is read first
    filed = sorted(filed_sayings(c)(pid, ()), key=lambda r: r[3] is None)
    worded = c.sim.sayings(pid)
    reads = {b: g for g, rows in worded.items() for b, _ in rows}
    apart = {b for g, b, _, _ in filed if g == 'apart'}
    placed = {b: g for g, b, _, _ in filed if g}
    for group, b, how, argued in filed:
        if b not in seen and b not in apart:
            seen[b] = group or placed.get(b) or reads.get(b, 'near'); out[seen[b]].append((b, alike(b), how, argued))
    on = {u[0] for u in c.uses.get(pid, [])}; under = lambda b: any(u[0] == pid for u in c.uses.get(b, []))
    for group, rows in worded.items():
        for b, sc in rows:
            if b in seen or b in apart or b not in c.key: continue
            if (group in ('near', 'general') and b in on) or (group in ('near', 'specific') and under(b)): continue
            seen[b] = group; out[group].append((b, round(sc, 6), 'wording', None))
    return {g: rows[:SAYINGS_SHOWN] for g, rows in out.items()}

def sayings_json(c, pid):
    return {g: [{'page': c.key[b], 'text': c.standalone(b), 'truth': round(c.truth(b), 6), 'alike': alike, 'placed_by': how,
                 'argued_on': c.key.get(argued) if argued else None} for b, alike, how, argued in rows]
            for g, rows in sayings_of(c, pid).items() if rows}

SAID_HOW = {'listed': 'Listed by a contributor', 'equivalence': 'Argued on an equivalence page', 'uniqueness': 'Argued on a uniqueness page',
            'wording': 'Placed by its wording, not yet argued'}

def sayings_section(H, c, pid):
    """The claims like the reason a uniqueness page is about, on that page: the tables uniqueness.html draws from the
    claim's own file for a listing nobody has argued yet."""
    groups = [(name, sayings_of(c, pid)[g]) for g, name in SAYINGS]
    if not any(rows for _, rows in groups): return ''
    o = [H.section('Claims Like X', 'Alike compares the words of two claims, not their meaning, and moves no score.', GUIDE.link('uniqueness-page'))]
    for name, rows in groups:
        if not rows: continue
        o.append(f'<h3 class="sub">{esc(name)}</h3><table class="plain"><thead><tr><th>Claim</th><th>Alike</th><th title="{TRUTH_COL_TIP}">Truth</th></tr></thead><tbody>')
        for b, alike, how, argued in rows:
            al = f2(alike) if alike is not None else ''
            said = H.a(argued, SAID_HOW[how]) if argued and argued != H.pid else esc('Argued on this page' if argued else SAID_HOW[how])
            o.append(f'<tr><td class="t">{H.a(b)}<div class="src">{said}</div></td><td>{al}</td><td class="n1">{H.num(c.truth(b), b)}</td></tr>')
        o.append('</tbody></table>')
    return ''.join(o) + '</section>'


def page_json(c, pid):
    """Everything the site computed for one page, as data. The whole-corpus export is the two tables and no
    scores; this is the other half, so somebody with a script can read a conclusion and what it rests on without
    parsing HTML or reimplementing the engine."""
    s = c.stats(pid); k = c.kind(pid); b = EV.prior(c.specs[pid], K)
    a = c.sens.of(pid)
    out = {
        'key': c.key[pid], 'id': pid, 'kind': k, 'text': c.text(pid), 'standalone': c.standalone(pid),
        'truth': round(s['truth'], 6), 'confidence': round(c.conf.of(pid), 6),
        'starts_at': round(b['p0'], 6), 'start_weight': round(b['weight'], 6),
        'rests_on': {'etype': c.specs[pid].get('etype'), 'erq': c.specs[pid].get('erq'), 'erp': c.specs[pid].get('erp')},
        'reasonrank': round(c.rank.of(pid), 8), 'reasonrank_place': c.rank.place_of(pid),
        'work_value': round(c.rank.of(pid) * (1 - c.conf.of(pid)), 8),
        'beliefs_beneath': c.rank.beliefs_reached(pid),
        'complete': bool(s['complete']),
        'checks': [{'severity': sev, 'title': t, 'why': w} for sev, t, w in c.integ.of(pid)],
        # Rounded like every other published number. It was the one field passed through raw, so it carried
        # seventeen significant digits of a quantity whose own tolerance is 1e-9, and two honest builds of the
        # same revision on different machines disagreed in the last bit on 133 of 261 pages. A number nobody
        # can reproduce byte for byte is a number somebody has to take on trust.
        'used_on': sorted({u[0] for u in c.uses.get(pid, [])}),
        'listed_on': sorted({c.key[u[0]] for u in c.uses.get(pid, []) if u[0] in c.key}),
        'elsewhere': ELSE.as_json(elsewhere_of(c, pid)),
        'reads': s['children'],
        'url': c.href(pid),
        'cite': (f'{strip_period(c.standalone(pid))}. Idea Stock Exchange, {KINDNAME[c.kind(pid)].lower()} page '
                 f'{c.key[pid]}, truth {f2(c.truth(pid))}, confidence {pct(c.conf.of(pid))}, '
                 f'revision {(getattr(c, "prov", {}) or {}).get("rev", "unknown")}.'),
    }
    if k in ('belief', 'claim'):
        ck, how, words = claim_kind(c, pid)
        out['claim_kind'] = {'kind': ck, 'read': how, 'from': words}
        out['entries'] = entries_json(c, pid)
        out['score_history'] = HISTORY.as_json(c.history.get(c.key[pid], []))
        out['sayings'] = sayings_json(c, pid)
    d = debate_of(c, pid)
    if d is not None:
        rule = rule_of(c, pid)
        out['score'] = {'value': round(score_value(c, pid), 6), 'debate': d['id'], 'rule': rule['id'], 'rule_name': rule['name']}
        # a belief or claim's Score at the two decimals its page shows, which is what a bet and a war of ideas compare:
        # rounding the six decimals above a second time can land a hundredth away
        if k in ('belief', 'claim'): out['score']['shown'] = MARKET.shown(score_value(c, pid))
    if k == 'equivalence':
        x, y = c.specs[pid].get('x'), c.specs[pid].get('y')
        sc = scorecard_rule(c, pid)
        out.update(x=c.key.get(x) if is_page(x) else None, y=c.key.get(y) if is_page(y) else None, verdict=equiv_verdict(s['truth']),
                   scorecard_rule={'value': None if sc['value'] is None else round(sc['value'], 6), 'inputs_not_filled_in': sc['missing'],
                                   'used': False})
    tp = VW.truth_parts(c, pid, K)
    r6 = lambda v: None if v is None else round(v, 6)
    out['truth_parts'] = {'logical_validity': r6(tp['validity']), 'verification': r6(tp['verification']),
                          'weight_of_logical_validity': r6(tp['w_validity']), 'weight_of_verification': r6(tp['w_verification']),
                          'total': round(s['truth'], 6), 'argued': tp['argued'], 'verified': tp['verified']}
    out['share_price'] = {'for': round(MARKET.price(s['truth'], 'agree'), 6), 'against': round(MARKET.price(s['truth'], 'disagree'), 6)}
    if k == 'belief':
        m = consensus_of(c, pid)
        out['consensus'] = {'reached': m['reached'], 'passed': m['met'],
                            'tests': {n: dict(value=r6(t['value']), needed=t['need'], passed=t['met']) for n, t in m['tests'].items()},
                            'linkages_argued': m['links']['n'], 'linkages': m['links']['of'], 'studies': m['studies']}
    if k in ('belief', 'claim'):
        im = VW.importance(c, pid)
        out['importance'] = ({'value': round(im['value'], 6), 'interest': c.key[im['interest']], 'argued': im['argued']} if im else None)
        out.update(argued_truth=round(s['raw'], 6), belief_score=round(s['belief'], 6),
                   weight_for=round(s['pos'], 6), weight_against=round(s['neg'], 6),
                   counting_every_reason={k: (round(v, 6) if v is not None else None) for k, v in s['tally'].items()},
                   counting_what_happened=(None if not s.get('outcome') else dict(
                       {k: round(s['outcome'][k], 6) for k in ('after', 'toward', 'against', 'up', 'down', 'rest')},
                       predictions=[dict(page=c.key[r['page']], follows_if='true' if r['side'] > 0 else 'false', linkage=round(r['link'], 6),
                                         linkage_argued=r['argued'], happened=round(r['happened'], 6), did_not=round(r['did_not'], 6),
                                         settles=round(r['settles'], 6) + 0.0, finding=c.key.get(r['finding']))
                                    for r in s['outcome']['rows']])),
                   possible_fallacies=[{'row': c.key.get(d['id']) if d.get('id') in c.specs else None, 'side': side, 'fallacy': n, 'words': w}
                                       for d, side, fl in FALLACY.page_flags(c, pid) for n, _, w in fl],
                   carried_fallacies=[{'reads_like': c.key[o], 'filed_on': c.key[on], 'fallacy': n} for o, on, n, _, _ in FALLACY.carried(c, pid)],
                   capped_by=[d['id'] for d in c.specs[pid].get('components', [])
                              if str(d.get('lb', '')).upper() == 'Y' and is_page(d.get('id')) and c.model.caps(d['id'])
                              and s['weakest'] is not None and abs(c.truth(d['id']) - s['weakest']) < 1e-9]
                   if s['held'] else [])
    else:
        out.update(weight_for=round(s['pro'], 6), weight_against=round(s['con'], 6))
        if c.from_the_day(pid) and k != 'linkage':
            t = s['counted']
            out['counting_every_reason'] = {
                'weight_for': round(t['weight_for'], 6), 'weight_against': round(t['weight_against'], 6), 'being_listed': round(t['listing'], 6),
                'start': round(t['start'], 6), 'before_wording': round(t['unheld'], 6), k: round(t['value'], 6)}
        elif c.link_counts(pid):
            t = s['counted']
            out['counting_every_reason'] = dict(
                weight_for=round(t['weight_for'], 6), weight_against=round(t['weight_against'], 6), being_listed=round(t['listing'], 6),
                before_helping_arguments=round(t['unheld'], 6), linkage=round(t['value'], 6),
                helping_arguments=[dict(page=c.key.get(d.get('id')), holds_linkage_to=round(v, 6), linkage=round(c.link_shown(d.get('link')), 6),
                                        linkage_page=c.key.get(d.get('link')) if is_page(d.get('link')) else None) for d, v in t['helping']])
        if s.get('impact') is not None: out['impact'] = round(s['impact'], 6)
    if a['n']:
        out['sensitivity'] = {
            'status': a['status'], 'inputs': a['n'], 'inert': len(a['inert']),
            'joint_worst': round(a['joint'], 6),
            'top': [{'page': r['page'], 'key': c.key[r['page']], 'if_false': round(r['lo'], 6),
                     'if_true': round(r['hi'], 6), 'move': round(r['swing'], 6),
                     'move_if_settled': round(r['settled_swing'], 6), 'verdict': r['verdict']}
                    for r in a['rows'][:8]],
        }
    return out


def provenance(path=None):
    """What this build was made from, so a number can be cited. The repository revision and its commit date,
    not the clock: a build has to be reproducible, and "as of today" is not a citation anyone can check."""
    import datetime, subprocess
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    def git(*a):
        try:
            return subprocess.run(['git', '-C', root] + list(a), capture_output=True, text=True, timeout=10).stdout.strip()
        except Exception:
            return ''
    rev, stamp = git('rev-parse', '--short', 'HEAD'), git('log', '-1', '--format=%ct')
    dirty = bool(git('status', '--porcelain', '--untracked-files=no'))
    # Every day on the site is a UTC day. Git's own short date is the day where the committer was, which for a merge made in the evening in
    # the United States is the day before: a war that has ended would run again, and a bet would be offered in last month's pool
    at = datetime.datetime.fromtimestamp(int(stamp), datetime.timezone.utc) if stamp.isdigit() else None
    out = {'rev': rev, 'date': f'{at:%Y-%m-%d}' if at else '', 'dirty': dirty}
    if at: out['time'] = f'{at:%Y-%m-%dT%H:%MZ}'
    return out


def take_part_foot(what):
    """One line at the foot of a list page: where to add to what it lists, and where the rows live."""
    return (f'<p class="consts">Contribute: {what} The forms are on each page, under its tables; submitting opens a prefilled issue on '
            f'<a href="{REPO}">GitHub</a>, and a duplicate becomes a vote for what is already here.</p>')


def load_people(c, content):
    """Who takes part, read from the tables and nothing else: the profiles in users.csv and user_links.csv, every
    belief somebody proposed (proposals.csv), every row a contributor added (its added_by), and every vote cast.
    Nothing here reaches a scorer."""
    users, links = IT.read_users(content) if content and os.path.isdir(content) else ([], [])
    c.users = {user_slug(u['login']): u for u in users if user_slug(u.get('login'))}
    c.user_links = {}
    for l in links: c.user_links.setdefault(user_slug(l.get('login')), []).append(l)
    c.maintainer = next((k for k, u in c.users.items() if u.get('maintainer', '').upper() == 'Y'), None)
    # started: login -> [(belief key, day, the belief's words)], from proposals.csv. proposed: every belief it names
    # anybody for. unclaimed: how many beliefs it names nobody for. All three are counted over the full tables, as
    # the additions are, so the complete-only build credits the same people the full one does; the words are kept
    # because that build shows a draft's words and not its link
    c.added, c.started, c.proposed, c.unclaimed, c.proposer = {}, {}, set(), 0, {}
    # rows that carry no contributor's name: the maintainer entered them. A row or a belief recorded as added by
    # anonymous came from an issue that named nobody, so it is nobody's, not the maintainer's
    c.unsigned = []
    if content and os.path.isdir(content):
        pages, edges = IT.read_csv(content)
        for e in edges:
            x = IT.parse_extra(e.get('extra'))
            who = user_slug(x.get('added_by'))
            if who and who != 'anonymous': c.added.setdefault(who, []).append((e, x.get('added', '')))
            elif not who: c.unsigned.append(e)
        beliefs = {p['key']: p.get('standalone') or p.get('text') or p['key'] for p in pages if p.get('kind') == 'belief'}
        named = {r['key']: r for r in IT.read_proposals(content) if r['key'] in beliefs}
        for key, r in named.items():
            who = user_slug(r['login'])
            if who and who != 'anonymous':
                c.started.setdefault(who, []).append((key, r['date'], beliefs[key])); c.proposer[key] = (who, r['date'])
        c.proposed, c.unclaimed = set(named), len(beliefs) - len(named)
    c.voted = {}
    for v in getattr(c, 'vote_rows', []):
        who = user_slug(v.get('login'))
        if who and who != 'anonymous': c.voted.setdefault(who, []).append(v)
    c.people = sorted(set(c.users) | set(c.added) | set(c.started) | set(c.voted),
                      key=lambda k: (k != c.maintainer, (c.users.get(k, {}).get('name') or k).lower()))


def person_name(c, login):
    return (getattr(c, 'users', {}).get(login, {}).get('name')) or '@' + login


# What somebody added, in the words a reader would use for it. Nobody adds "a row": they add a reason, a finding,
# a cost. The table is only where it is kept, so the pages about people count the things and never the rows.
ADDED_AS = {('argument', 'agree'): 'Reason to agree', ('argument', 'disagree'): 'Reason to disagree',
            ('evidence', 'agree'): 'Finding that supports it', ('evidence', 'disagree'): 'Finding that weakens it',
            ('prediction', 'agree'): 'Prediction, if it is true', ('prediction', 'disagree'): 'Prediction, if it is false',
            ('cba', 'agree'): 'Benefit', ('cba', 'disagree'): 'Cost',
            ('interest', 'agree'): 'Interest of supporters', ('interest', 'disagree'): 'Interest of opponents',
            ('impact', 'agree'): 'Reason it was influential', ('impact', 'disagree'): 'Reason it was not influential',
            ('group_need', 'current'): 'Interest of a group', ('group_need', 'likely'): 'Likely interest of a group',
            ('group_story', ''): 'Story a group tells', ('group_premise', ''): 'Argument that carries weight with a group',
            ('group_conclusion', 'accepts'): 'Conclusion a group accepts', ('group_conclusion', 'rejects'): 'Conclusion a group rejects',
            ('group_record', ''): 'Action of a group', ('group_split', ''): 'Division in a group'}
ADDED_GROUPS = (('Reasons', ('argument', 'impact')), ('Evidence', ('evidence',)))

# the cell that holds the words of an entry kept in its details, where the text cell is empty or names a kind
WORDS_IN = {'value': ('value',), 'definition': ('term', 'definition'), 'dispute': ('what',), 'motive': ('advertised', 'actual'),
            'topic_values': ('advertised', 'critics'), 'stack': ('worldview', 'political', 'causal', 'specific', 'action'), 'shared_interest': ('direction',)}

def entry_words(e):
    """What somebody typed in an entry that lists no page, as the page it is on shows it."""
    x = _extra(e)
    held = [x[k] for k in WORDS_IN.get(e.get('section'), ()) if (x.get(k) or '').strip()]
    if e.get('section') == 'definition': return ': '.join(held)
    if e.get('section') == 'dispute': return held[0] if held else ''
    return (e.get('text') or '').strip() or (held[0] if held else '')

def added_as(e):
    """One added row, named for what it is: a reason to agree, a cost, a definition."""
    section, side = e.get('section') or '', e.get('side') or ''
    if (section, side) in ADDED_AS: return ADDED_AS[(section, side)]
    t = TITLES.get(section)
    return t if isinstance(t, str) else (section.replace('_', ' ').capitalize() or 'Addition')

def belief_above(c, key):
    """The belief a row was added under: the page itself when it is a belief, else the nearest belief above it.
    None for a row on a topic page or on a page that is under no belief."""
    pid, seen = getattr(c, 'tabs', {}).get(key), set()
    while is_page(pid) and pid in c.specs and pid not in seen:
        if c.kind(pid) == 'belief': return pid
        seen.add(pid); pid = c.specs[pid].get('supports')
    return None

def added_counts(c, login):
    """What one person added, counted by what it is: the beliefs they worked on, the beliefs they started, their
    reasons, their findings and everything else. A belief counts as started by whoever proposals.csv names for it.
    The maintainer entered every row that carries no other contributor's name and every belief that table names
    nobody for, so those are counted as theirs, which is what their own page already says; a belief somebody else
    proposed therefore has to be named in the table, or it is counted here as the maintainer's.

    Beliefs is the ones worked on: started, or added to. Added to is only the second, for a sentence about what a
    person added. Started is counted over the full tables, as the additions are."""
    mine = login == getattr(c, 'maintainer', None)
    rows = [e for e, _ in c.added.get(login, [])]
    if mine: rows = rows + list(getattr(c, 'unsigned', []))
    out = {name: sum(1 for e in rows if e.get('section') in secs) for name, secs in ADDED_GROUPS}
    out['Other'] = len(rows) - sum(out.values())
    added_to = {b for b in (belief_above(c, e.get('page')) for e in rows) if b is not None}
    began = {c.tabs[k] for k, _, _ in c.started.get(login, []) if k in c.tabs}
    if mine: began |= {b for b in c.beliefs if c.key[b] not in c.proposed}
    out['Beliefs'], out['Added to'] = len(added_to | began), len(added_to)
    out['Started'] = len(c.started.get(login, [])) + (c.unclaimed if mine else 0)
    return out


def user_lists(c, login):
    """What a contributor started, added and voted on, newest first, as the lists on their page: each with the heading
    it goes under, the stem of its own files when it is too long for that page, its columns and its rows."""
    name, tabs = person_name(c, login), getattr(c, 'tabs', {})
    def to(k): return f'<a href="../p/{c.href(tabs[k])}">{esc(c.standalone(tabs[k]))}</a>'
    began = [f'<tr><td class="t">{to(key) if key in tabs else esc(words)}</td><td class="u day">{esc(when)}</td></tr>'
             for key, when, words in sorted(c.started.get(login, []), key=lambda r: (r[1], r[0]), reverse=True)]
    added = []
    for e, when in sorted(c.added.get(login, []), key=lambda r: r[1], reverse=True):
        pg, claim = e.get('page'), e.get('claim')
        page = to(pg) if pg in tabs else (f'<a href="../t/{c.topic_href(pg)}">{esc(c.topics[pg]["name"])}</a>' if pg in c.topics else esc(pg or ''))
        # the thing itself leads when it is a claim with a page or typed words; the page it went on goes under it
        what = to(claim) if claim in tabs else esc(entry_words(e))
        lead = f'{what}<div class="src">On: {page}</div>' if what else page
        added.append(f'<tr><td class="t">{lead}</td><td class="u">{esc(added_as(e))}</td><td class="u day">{esc(when)}</td></tr>')
    votes = []
    for v in sorted(c.voted.get(login, []), key=lambda v: v.get('date', ''), reverse=True):
        k, on = v.get('key'), v.get('on')
        if on:
            whose = (f'<a href="../p/{c.href(tabs[on])}">“{esc(clip(strip_period(c.standalone(tabs[on])), 70))}”</a>'
                     if on in tabs else f'“{esc(on)}”')
            what = f'{"strong" if v.get("vote") == "agree" else "weak"} linkage to {whose}'
        else: what = esc(v.get('vote', ''))
        votes.append(f'<tr><td class="t">{to(k) if k in tabs else esc(k or "")}</td><td class="u">{what}</td><td class="u day">{esc(v.get("date", ""))}</td></tr>')
    slug = user_slug(login)      # no GitHub login holds two hyphens in a row, so these never meet another person's page
    return [{'head': 'Beliefs started', 'full': f'Every belief {name} started', 'stem': f'{slug}--started', 'cols': ('Belief', 'Proposed'), 'rows': began},
            {'head': f'What {name} added', 'full': f'Everything {name} added', 'stem': f'{slug}--added', 'cols': ('What was added', 'What it is', 'Added'), 'rows': added},
            {'head': 'Votes cast', 'full': f'Every vote {name} cast', 'stem': f'{slug}--votes', 'cols': ('Claim', 'Vote', 'Date'), 'rows': votes}]


USER_SHOWN = 25     # how many of a long list a contributor's page shows before the link to all of it


def user_table(l, rows):
    return ('<table class="plain"><thead><tr>' + ''.join(f'<th>{esc(h)}</th>' for h in l['cols']) + '</tr></thead><tbody>'
            + ''.join(rows) + '</tbody></table>')


def render_user_lists(c, login):
    """{file: page} for each list too long for a contributor's own page (user_lists), a hundred to a file."""
    name, out = person_name(c, login), {}
    for l in user_lists(c, login):
        if len(l['rows']) <= LIST_PER // 3: continue
        pages = one_list(l['stem'], {'started': 'Beliefs', 'added': 'Additions', 'votes': 'Votes'}[l['stem'].rsplit('--', 1)[1]], 'newest first', l['rows'])
        for i, pg in enumerate(pages):
            named = l['full'] + (f', page {pg["n"]}' if pg['n'] > 1 else '')
            trail = [('Home', '../index.html'), ('Contributors', '../contributors.html'), (name, f'{user_slug(login)}.html')]
            if i: trail.append((l['full'], pages[0]['file']))
            out[pg['file']] = ''.join([
                root_head(named, trail + [(named, '')], up='../', main_class='index'),
                f'<p class="kind">{"Maintainer" if login == c.maintainer else "Contributor"}</p><h1>{esc(named)}</h1>',
                '<section>', pager(pages, i), user_table(l, pg['rows']), pager(pages, i, 'Pages of this list, at its foot'), '</section>',
                '<p class="tot">Who added something never changes its score, and a vote never moves one: the site checks both on every build.</p>',
                stamp(c, '../') + FOOT])
    return out


def render_user(c, login, title):
    """A contributor's page: who they are and where to reach them when they have said, then everything they have
    added and every vote they have cast, read off the tables. Every login that appears anywhere gets one. A list too
    long for the page shows its newest and links the whole of it (render_user_lists)."""
    u = c.users.get(login, {}); name = person_name(c, login)
    o = [root_head(name, [('Home', '../index.html'), ('Contributors', '../contributors.html'), (name, '')], up='../', main_class='index')]
    o.append(f'<p class="kind">{"Maintainer" if login == c.maintainer else "Contributor"}</p><h1>{esc(name)}</h1>')
    meta = [esc(u['role'])] if u.get('role') else []
    meta.append(f'<a href="https://github.com/{esc(login)}" rel="nofollow">@{esc(login)} on GitHub</a>')
    o.append('<p class="meta">' + ' · '.join(meta) + '</p>')
    if u.get('about'):
        about = esc(u['about']).replace('Idea Stock Exchange', '<a href="../index.html">Idea Stock Exchange</a>', 1)
        o.append(f'<p class="lede">{about}</p>')
    if login == c.maintainer:
        done = [b for b in c.beliefs if c.complete(b)]
        filed = {c.topic_of(b) for b in c.beliefs if c.topic_of(b)}
        others = sum(len(v) for k, v in c.started.items() if k != login)
        o.append(f'<section><h2><span>What {esc(name)} built</span></h2><p>This site and everything on it: '
                 f'<a href="../best.html">{len(c.beliefs):,} beliefs</a> across <a href="../topics.html">{len(filed)} topics</a>, '
                 f'{len(done):,} of them worked all the way through, and {len(c.specs):,} pages in all, with the rules that score them '
                 f'(<a href="../method.html">Method</a>). Every belief, reason and finding that '
                 f'carries no other contributor&apos;s name was entered by the maintainer'
                 + (f'; <a href="../contributors.html">other contributors</a> started {others:,} of the beliefs' if others else '') + '.</p>'
                 + (f'<p>{esc(u["method"])}</p>' if u.get('method') else '') + '</section>')
    groups = []
    for l in c.user_links.get(login, []):
        g = l.get('group') or 'Where to find me'
        if g not in groups: groups.append(g)
    for g in groups:
        o.append(f'<section><h2><span>{esc(g)}</span></h2><table class="plain"><thead><tr><th>Platform</th><th>Best for</th><th>Link</th></tr></thead><tbody>')
        for l in c.user_links[login]:
            if (l.get('group') or 'Where to find me') != g: continue
            url = l.get('url', '')
            link = f'<a href="{esc(url)}" rel="me noopener">{esc(l.get("label") or url)}</a>' if re.match(r'^https?://', url) else esc(l.get('label', ''))
            o.append(f'<tr><td class="t"><strong>{esc(l.get("platform", ""))}</strong></td><td class="u">{esc(l.get("best_for", ""))}</td><td>{link}</td></tr>')
        o.append('</tbody></table></section>')
    lists = user_lists(c, login)
    for l in lists:
        if not l['rows']: continue
        said = ''
        if l['stem'].endswith('--added') and login != c.maintainer:
            n = added_counts(c, login)
            parts = [f'{n[k]} {w if n[k] != 1 else w1}' for k, w, w1 in (('Reasons', 'reasons', 'reason'), ('Evidence', 'findings', 'finding'), ('Other', 'other additions', 'other addition')) if n[k]]
            said = f'<p class="blurb">{", ".join(parts)}, across {n["Added to"]} belief{"s" if n["Added to"] != 1 else ""}. Newest first.</p>'
        long = len(l['rows']) > LIST_PER // 3
        o.append(f'<section><h2><span>{esc(l["head"])}</span></h2>{said}{user_table(l, l["rows"][:USER_SHOWN] if long else l["rows"])}')
        if long: o.append(f'<p class="more"><a href="{l["stem"]}.html">{esc(l["full"])} &rarr;</a></p>')
        if l['stem'].endswith('--started') and login == c.maintainer and c.unclaimed:
            o.append(f'<p class="tot">These are the beliefs proposed through a form. The {c.unclaimed:,} that name no proposer were '
                     f'entered by the maintainer as well.</p>')
        o.append('</section>')
    if not (any(l['rows'] for l in lists) or login == c.maintainer):
        o.append('<p class="empty">Nothing added or voted on yet.</p>')
    o.append('<p class="tot">Who added something never changes its score, and a vote never moves one: the site checks both on every build.</p>')
    if u.get('closing'): o.append(f'<p class="consts">{esc(u["closing"])}</p>')
    o.append(stamp(c, '../') + FOOT)
    return ''.join(o)


def render_grouping(c, title):
    """How the site decides what counts as the same claim, and how every belief is placed on its topic, with live
    examples read off the tables this build was made from. Every number and example below is computed here, so
    the page cannot describe a rule the code does not run."""
    import similarity as SIM
    o = [root_head('How claims are grouped and placed', [('Home', 'index.html'), ('Method', 'method.html'), ('Grouped and placed', '')], main_class='index')]
    o.append('<p class="kind">Idea Stock Exchange</p><h1>How claims are grouped and placed</h1>')
    o.append('<p class="lede">A debate is won by a loud side when the same point can be counted twice. So the first question this site asks of '
             'anything new is whether it is a claim already here, and the second is where it belongs. This page says exactly how both are '
             'decided, with examples taken from the tables as they stand today. Grouping and placing move no score, except in the two '
             'places marked below.</p>')
    a = lambda pid, n=90: f'<a href="p/{c.href(pid)}">{esc(c.short(pid, n))}</a>'
    pairs = c.sim.pairs()

    # 1. before a claim is added
    o.append('<section id="duplicates"><h2><span>Before a claim is added: is it already here?</span></h2>')
    o.append(f'<p>Every form on the site checks what is typed against every claim in the tables, drafts included, as the reader types, and '
             f'the check runs again when the submission arrives. The measure reads wording, not meaning: half of it is how many of the '
             f'informative words two claims share, and half is how many four-letter runs of their spelling they share, each weighted by how '
             f'rare it is, so a phrase on every page counts for almost nothing. Two claims that read {SIM.FLAG:.2f} alike or more are shown '
             f'as possible matches. A submission that reads {SIM.MERGE:.2f} alike or more is treated as the claim already here: the submitter&apos;s '
             f'agreement is recorded as a vote for it, and if it was offered on a page where that claim is not yet listed, it is listed there, '
             f'pointing at the existing page. Where it is listed there already, anything new in the submission, such as a newer reading or '
             f'another source, waits for the maintainer to add. A vote never moves a score.</p>')
    deny_a, deny_b = 'Officials should trade stocks.', 'Officials should not trade stocks.'
    o.append(f'<p>Some things are never merged. A denial is never the claim it denies, however alike they read: "{deny_a}" and '
             f'"{deny_b}" share every informative word and read {SIM.ces(deny_a, deny_b):.2f} alike, because words like not and no carry '
             f'no weight in the measure, so the site counts the negating words and never merges two claims whose counts disagree. Neither '
             f'is a claim the one it turns round with a single word, as "reaches" does put in the place of "misses". A '
             f'variant filed under Similar Beliefs is meant to read alike, so it is never merged with the belief it varies. A book, a study '
             f'or another work is known by its title and never taken for a claim. And a value, a definition or a point of dispute is words '
             f'on the page it was typed for, whatever claim reads like it, and stands there once.</p>')
    ex = next((r for r in pairs if not r['opposite'] and r['scored_parent']), None)
    if ex:
        on = ex['scored_parent'][0]
        o.append(f'<p class="tot">Example from today&apos;s tables, both on {a(on)}: &ldquo;{a(ex["a"], 400)}&rdquo; and '
                 f'&ldquo;{a(ex["b"], 400)}&rdquo; read {ex["ces"]:.2f} alike, and the duplicate check calls the pair '
                 f'&ldquo;{esc(ex["verdict"])}&rdquo;.</p>')
    o.append('</section>')

    # 2. the same point twice on one page
    flagged = len({q for r in c.sim.unguarded() for q in r['scored_parent']})
    uniq = sorted((p for p in c.specs if c.kind(p) == 'uniqueness'), key=lambda p: c.key[p])
    o.append('<section id="repeats"><h2><span>The same point twice on one page</span></h2>')
    o.append('<p><strong>The same claim listed again</strong> counts once, at its strongest reading, whichever table it sits in. Listing a '
             'claim five times weighs exactly what listing it once does, and the extra copies read +0.00 with a note saying why. '
             '<em>This moves a score.</em></p>')
    o.append(f'<p><strong>A reworded copy</strong> is a different page, so in a truth score it counts in full until somebody argues the overlap. '
             f'In a Score, reasons on one side whose wording is nearly identical share the worth of one from the start. The '
             f'duplicate check flags it on the page ("Entries that may be the same point twice"; {flagged} page{"s" if flagged != 1 else ""} '
             f'carry the flag today), and the way to answer it is a uniqueness page: a claim of its own, "this reason makes a different '
             f'point from that one", argued like any other. '
             + ('In a Score every reason filed there counts from the day it is posted, so one reason nobody has answered that it repeats another halves '
                'it. In a truth score the page&rsquo;s own truth multiplies the reason. ' if 'uniqueness' in TALLY.FROM_THE_DAY else
                'Its truth score multiplies the reason, so one argued to repeat another adds little or nothing. ') + '<em>This moves a score.</em></p>')
    if uniq:
        o.append('<p class="tot">Uniqueness pages today: ' + '; '.join(f'{a(p)} reads {f2(score_value(c, p))}' for p in uniq) + '.</p>')
    o.append('<p>Independent findings that agree are not repeats. A finding replicated by many studies is one page with its replication '
             'count recorded, and replication raises how much the finding weighs, which is the opposite of the uniqueness discount and '
             'meant to be.</p></section>')

    # 3. ways of saying the same thing
    eq = sorted((p for p in c.specs if c.kind(p) == 'equivalence'), key=lambda p: c.key[p])
    o.append('<section id="wordings"><h2><span>Ways of saying the same thing</span></h2>')
    o.append(f'<p>Whether two wordings are one claim is itself a claim, so it gets a page: "this makes the same claim as that", argued for '
             f'and against. Once such a page reads {EQUIV_MERGE:.2f} or more, the shortest wording stands in for the page wherever space '
             f'is short, and the page lists every wording under Ways of Saying the Same Thing. Nothing else changes: an equivalence page '
             f'moves no score.</p>')
    o.append('<p>The verdict an equivalence page names reads its score on four bands: '
             + '; '.join((f'{f2(cut)} or more' if i == 0 else f'{f2(cut)} to {f2(EQUIV_BANDS[i - 1][0])}' if cut else f'below {f2(EQUIV_BANDS[i - 1][0])}')
                         + f', {words[0].lower() + words[1:]}' for i, (cut, words) in enumerate(EQUIV_BANDS))
             + '. Each equivalence page also shows the scorecard rule (0.40 x synonym agreement + 0.40 x overlap + 0.20 x argument balance, '
               'minus penalties) beside its argued score so the two can be compared, once the tables hold its inputs. Nothing reads it.</p>')
    if eq:
        argued = [p for p in eq if abs(c.truth(p) - 0.5) > 0.005]
        o.append(f'<p class="tot">{len(eq)} equivalence page{"s" if len(eq) != 1 else ""} today, '
                 + (f'{len(argued)} argued off the starting point: ' if argued else 'none argued off the starting point yet: ')
                 + '; '.join(f'{a(p, 400)} ({f2(c.truth(p))})' for p in eq[:3]) + '.</p>')
    o.append('</section>')

    # 4. stronger and weaker
    var = next((b for b in best_beliefs(c) if c.specs[b].get('similar_extreme') and c.specs[b].get('similar_moderate')), None)
    o.append('<section id="variants"><h2><span>More extreme and more moderate wordings</span></h2>')
    o.append('<p>A belief and a bolder or more cautious version of it are different claims, and often one is true and the other is not. '
             'Each belief page links its variants under Similar Beliefs, each variant has its own page and its own score, and the '
             'duplicate check leaves them apart.</p>')
    if var:
        ext = [d['id'] for d in c.specs[var]['similar_extreme'] if is_page(d.get('id'))][:1]
        mod = [d['id'] for d in c.specs[var]['similar_moderate'] if is_page(d.get('id'))][:1]
        o.append(f'<p class="tot">Example: {a(var, 140)} ({f2(c.truth(var))})'
                 + (f'; more extreme: {a(ext[0], 140)} ({f2(c.truth(ext[0]))})' if ext else '')
                 + (f'; more moderate: {a(mod[0], 140)} ({f2(c.truth(mod[0]))})' if mod else '') + '.</p>')
    o.append('</section>')

    # 5. topics
    tops = [k for k, t in c.topics.items() if not t.get('parent')]
    sided = [k for k, t in c.topics.items() if (t.get('axis') or '').strip() and c.topic_beliefs(k)]
    plain = [k for k, t in c.topics.items() if not (t.get('axis') or '').strip() and c.topic_beliefs(k)]
    depth = lambda k: 1 if not c.topics[k].get('parent') or c.topics[k]['parent'] not in c.topics else 1 + depth(c.topics[k]['parent'])
    tl = lambda k: f'<a href="t/{c.topic_href(k)}">{esc(c.topics[k]["name"])}</a>'
    o.append('<section id="topics"><h2><span>Topics and sub-topics</span></h2>')
    o.append(f'<p>Every belief is filed under one topic, like a book on a library shelf, and topics nest: {len(tops)} categories, '
             f'{len(c.topics) - len(tops)} topics beneath them, at most {max((depth(k) for k in c.topics), default=0)} levels deep. A topic '
             f'people take sides on as a whole (taxes, immigration, a candidate) says what a positive position means, and its page places '
             f'every belief on the three scales below. A subject nobody is for or against (history, music) says no such thing, and its page '
             f'is a directory of what is filed beneath it. Filing moves no score.</p>')
    if sided and plain:
        o.append(f'<p class="tot">Today {len(sided)} topics with beliefs filed take sides, for example {tl(sided[0])}, and {len(plain)} are '
                 f'subjects, for example {tl(plain[0])}.</p>')
    o.append('</section>')

    # 6-8. the three scales
    show = max(sided, key=lambda k: len(c.topic_beliefs(k)), default=None)
    o.append('<section id="direction"><h2><span>Which way a belief points</span></h2>')
    o.append('<p>On a topic that takes sides, each belief carries a position from -100 to +100, typed by its author, saying which way it points '
             'on that topic&apos;s axis. It is a label, not a score: it says nothing about whether the belief is true, and no number on the '
             'site reads it. The topic page sorts beliefs into five bands, ' + ', '.join(f'{lab} ({pc}%)' for pc, lab in DIRECTION_BANDS)
             + ', and shows the ones something is filed at. A belief with no position typed is listed apart as not labelled yet rather than filed as neutral.</p>')
    if show:
        bs = sorted(c.topic_beliefs(show), key=lambda b: (c.specs[b].get('positivity') is None, -(c.specs[b].get('positivity') or 0)))
        o.append(f'<p class="tot">On {tl(show)} positive means: {esc(c.topics[show]["axis"])}. '
                 + '; '.join(f'{a(b, 70)} ' + (f'{c.specs[b]["positivity"]:+d}' if isinstance(c.specs[b].get("positivity"), int) else 'not labelled')
                             for b in bs[:5]) + '.</p>')
    o.append('</section>')
    counts = {band: sum(1 for b in c.beliefs if c.specs[b].get('strength') == band) for band, *_ in STRENGTH_ROWS}
    o.append('<section id="strength"><h2><span>How strongly it is worded</span></h2>')
    o.append('<p>Separately from which way it points, each belief carries how absolute it is, in four bands with the words that give each away: '
             + '; '.join(f'{band} ({pc}, {re.sub("<[^>]+>", "", words)})' for band, pc, _sub, words in STRENGTH_ROWS)
             + '. Two beliefs can point the same way and differ only in this, which is what Similar Beliefs records. It is typed, and no '
             'number reads it.</p>')
    o.append('<p class="tot">Today: ' + ', '.join(f'{counts[b]} {b}' for b in counts) + f', of {len(c.beliefs)} beliefs.</p></section>')
    o.append('<section id="specificity"><h2><span>General to specific</span></h2>')
    o.append('<p>The same topic holds claims at every altitude, from a worldview down to one line-item policy. A topic page draws them as a '
             'tree: the most general beliefs at the top, branches beneath, specific beliefs at the leaves, from entries typed on the topic or, '
             'where there are none, from which belief sits under which. A worldview and the policy it implies sit on different levels, so a '
             'reader can see which is which. Placement moves no score.</p></section>')

    # 9. what moves a score
    o.append('<section id="moves"><h2><span>What moves a score and what does not</span></h2><table class="plain"><thead><tr><th>Mechanism</th><th>Moves a score?</th><th>How</th></tr></thead><tbody>')
    for m, yes, how in (
            ('The duplicate check', 'No', 'A match becomes a vote, and a vote is shown beside the score, never inside it.'),
            ('The same claim listed again on a page', 'Yes', 'It counts once, at its strongest reading.'),
            ('A reworded copy', 'Only once argued', 'In a truth score it counts in full until a uniqueness page argues the overlap.'),
            ('A uniqueness page', 'Yes', 'Its Score multiplies the reason it is attached to in a Score, and its truth score in a truth score.'
                                         if 'uniqueness' in TALLY.FROM_THE_DAY else 'Its truth score multiplies the reason it is attached to.'),
            ('An equivalence page', 'No', 'At 0.90 or more it decides which wording is shown.'),
            ('How alike two claims read', 'A Score only', 'In a Score, reasons on one side whose wording is nearly identical share the worth of one. '
                                                          'In a truth score it flags pairs for somebody to argue and decides nothing.'),
            ('Topic, position, strength, rung', 'No', 'They place a belief; nothing reads them into a number.')):
        o.append(f'<tr><td class="t">{m}</td><td>{yes}</td><td class="u">{how}</td></tr>')
    o.append('</tbody></table></section>')

    # 10. not built
    o.append('<section id="not-built"><h2><span>Not built yet</span></h2>')
    o.append('<p>Four things the project&apos;s writing describes are not run here, and nothing on the site should be read as if they were. '
             'Two beliefs at the same address on a topic (the same direction band, strength and rung) are not merged or flagged by it; only '
             'their wording is compared. In a truth score, how alike two claims read never sets a uniqueness score by itself; a person has to open the page. '
             'There is no clustering of many restatements into one entry with a summary. And the measure reads spelling, not meaning: two '
             'claims that say the same thing in entirely different words are missed, which is why the uniqueness and equivalence pages exist '
             'for people to argue.</p></section>')
    o.append(stamp(c) + FOOT)
    return ''.join(o)


# Where a kind of post is filed, said from the page it was opened on. A row's own pages are named for what the row is:
# an argument unless the kind says otherwise (a finding, a measure, a prediction, an interest).
VOCAB_OWN = {'evidence.replication': 'the finding', 'test.criterion-invalid': 'the measure', 'test.came-true': 'the prediction',
             'test.came-false': 'the prediction', 'link.diagnostic': 'the prediction', 'link.not-diagnostic': 'the prediction',
             'cba.likely': 'the cost or benefit', 'cba.unlikely': 'the cost or benefit', 'cba.larger': 'the cost or benefit',
             'cba.smaller': 'the cost or benefit', 'interest.valid': 'the interest', 'interest.not-valid': 'the interest',
             'link.interest-bears': 'the interest', 'link.interest-does-not-bear': 'the interest', 'source.misquote': 'the quotation'}
VOCAB_PAGE = {'claim': 'own page', 'link': 'linkage page', 'imp': 'importance page', 'uniq': 'uniqueness page'}
VOCAB_TABLE = {'argument': 'Reasons', 'evidence': 'Evidence', 'prediction': 'Predictions', 'falsify': 'Falsifiability test',
               'criterion': 'Objective criteria', 'cba': 'Costs and benefits', 'short_term': 'Short-term effects',
               'long_term': 'Long-term effects', 'component': 'Components', 'assumption': 'Assumptions', 'interest': 'Interests',
               'interest_listing': 'Interests at stake', 'value': 'Shared values', 'shared_interest': 'Shared interests',
               'compromise': 'Compromises', 'alternative': 'Best alternatives', 'motive': 'Motives', 'dispute': 'Core disputes',
               'obstacle': 'Obstacles', 'bias': 'Biases',
               'media': 'Media', 'law': 'Laws', 'upstream': 'Broader beliefs', 'downstream': 'Narrower beliefs',
               'similar': 'Similar beliefs', 'definition': 'Definitions', 'person': 'People on the record', 'impact': 'Influence'}
VOCAB_SIDE = {'agree': ', for', 'disagree': ', against', 'either': ', for or against', '': ''}
VOCAB_MOVES = {'truth': 'the truth score of the page it is filed on', 'link': 'that linkage page&apos;s score',
               'imp': 'that importance page&apos;s score', 'uniq': 'that uniqueness page&apos;s score', '': 'nothing; it is listed, not scored'}


def vocab_where(t, sided=True):
    """Where a kind of post is filed: the page and the table, and the side when the list it is shown in does not
    already say it (`sided` False)."""
    if t['target'] == 'none': return 'not filed in a table'
    if t['target'] == 'page': page = 'this page'
    elif t['target'] == 'equiv': page = 'the page asking whether two claims are the same'
    else:
        own = VOCAB_OWN.get(t['id']) or ('the finding' if t['family'] == 'challenge' else 'the argument')
        page = f'{own}&apos;s {VOCAB_PAGE[t["target"]]}'
    side = VOCAB_SIDE[t['side']] if (not sided or t['side'] == 'either') else ''
    if t['id'] == 'link.needs': return f'{page}, under {HELPING.title()}'
    return f'{page}, under {VOCAB_TABLE.get(t["section"], t["section"])}{side}'


VOCAB_NONE = {'house.vote': ('the thumbs up and down beside any claim', None), 'house.new-belief': ('the propose-a-belief form', 'belief.yml'),
              'meaning.opposite': ('the propose-a-belief form, then a link to it as a reason against', 'belief.yml')}


def vocab_post_url(t):
    """The GitHub form, opened with the section, side and kind of post filled in; the chooser adds the page and the
    row it was opened from."""
    from urllib.parse import urlencode
    side = t['side'] if t['side'] in ('agree', 'disagree') else 'agree'
    q = {'template': 'contribute.yml', 'labels': 'contribution', 'title': t['label'] + ': ',
         'section': t['section'], 'side': side, 'tag': t['id']}
    return NEW_ISSUE + '?' + urlencode(q)


# How each way of reading a page's kind is said in a count on the kinds page.
HOW_SAID = {'typed': 'typed on a component row that uses them', 'used': 'by how a row uses them', 'wording': 'by their wording',
            'default': 'with nothing in their wording to say otherwise'}

def render_types(c, title):
    """What each kind of claim has to show (claim_types.py): the questions a page of each kind is held to, each answered
    by a claim of a known kind, so the questions recurse until they reach what was observed or an interest people hold; then
    how a page's kind is read, and how many pages here read as each kind and which way. No score reads any of it."""
    kinds, ways = {}, {}
    for pid in c.specs:
        if c.kind(pid) not in ('belief', 'claim'): continue
        kind, how, _ = claim_kind(c, pid)
        kinds.setdefault(kind, []).append(pid)
        ways[(kind, how)] = ways.get((kind, how), 0) + 1
    def link(pid, words=None): return f'<a href="p/{c.href(pid)}">{esc(words or strip_period(c.standalone(pid)))}</a>'
    def by_key(key, words=None): return link(c.tabs[key], words) if key in c.tabs else esc(words or key)
    def kind_a(kid): return f'<a href="#{kid}">{esc(CT.BY_ID[kid]["name"])}</a>'
    def qtable(qs, n0):
        rows = []
        for i, q in enumerate(qs, n0):
            post = f'<br /><a href="vocab.html#{q.post}"><code>{q.post}</code></a>' if q.post else ''
            rows.append(f'<tr><td>{i}</td><td class="t"><strong>{esc(q.ask)}</strong><div class="u">{q.why}</div></td>'
                        f'<td>{esc(q.slot)}</td><td>{kind_a(q.kind) if q.kind else "a date, not a claim"}</td>'
                        f'<td>{CT.WHERE[q.files]}{post}</td></tr>')
        return ('<table class="vocab types"><thead><tr><th>#</th><th>Question, and why it is asked</th><th>The claim that answers it</th>'
                '<th>Its kind</th><th>Filed in</th></tr></thead><tbody>' + ''.join(rows) + '</tbody></table>')
    o = [root_head('What each kind of claim has to show', [('Home', 'index.html'), ('Method', 'method.html'), ('Kinds of claim', '')],
                   main_class='index')]
    o.append('<p class="kind">Idea Stock Exchange</p><h1>What each kind of claim has to show</h1>')
    o.append(deck('Each kind of claim, and the questions a page of that kind has to answer.', 'About the kinds'))
    ex = CT.EXAMPLE; ep = c.tabs.get(ex['page'])
    o.append('<p class="facts">' + ' · '.join(kind_a(k) for k in CT.CLAIMS + CT.FACTORS) + ' · <a href="#three">One claim, three questions</a> · '
             '<a href="#row">Once it is used as a reason</a> · ' + ('<a href="#example">Worked example</a> · ' if ep is not None else '')
             + '<a href="#reading">How a page&apos;s kind is read</a> · <a href="#programs">For programs</a></p>')
    for k in CT.KINDS:
        kid = k['id']
        o.append(f'<section id="{kid}"><h2><span>{esc(k["name"])}: {esc(k["asks"])}</span></h2>')
        moves = '' if kid in CT.CLAIMS else f' Once argued, it moves {CT.MOVES[k["moves"]]}.'
        o.append(f'<p>{k["says"]} Written as: {esc(k["forms"][0])}. What settles it: {k["settles"]} '
                 f'Where its chain ends: {CT.ends_text(k)}.{moves}</p>')
        if kid in CT.CLAIMS:
            pids = kinds.get(kid, [])
            how = ', '.join(f'{ways[(kid, h)]} {HOW_SAID[h]}' for h in ('typed', 'used', 'wording', 'default') if ways.get((kid, h)))
            top = sorted(pids, key=lambda p: (-c.rank.of(p), c.key[p]))[:3]
            o.append(f'<p>{len(pids)} page{"s" if len(pids) != 1 else ""} here read as {k["name"].lower()}'
                     + (f' ({how})' if how else '') + ('. The most relied on: ' + '; '.join(link(p) for p in top) if top else '') + '.</p>')
        else:
            n = sum(1 for p in c.specs if c.kind(p) == kid)
            o.append(f'<p>{n} {k["name"].lower()} page{"s" if n != 1 else ""} here.</p>')
        o.append(qtable(k['truth'], 1) + ('' if kid in CT.CLAIMS else f'<p class="fine">{CT.lead_text(kid)}</p>'))
        if k['beyond']:
            o.append(f'<h3>{esc(k["beyond_title"])}</h3>' + qtable(k['beyond'], len(k['truth']) + 1))
        notes = [f'The template for writing a page of this kind: <a href="{CT.SOURCE}{k["template"]}">{k["template"]}</a>.']
        if k['schemes']:
            notes.append('Its questions include the critical questions of the argumentation schemes '
                         + ', '.join(f'<a href="vocab.html#scheme.{x}">{esc(x.replace("-", " "))}</a>' for x in k['schemes'])
                         + ' (Walton, Reed and Macagno, 2008).')
        if kid == ex['kind'] and ep is not None:
            notes.append('<a href="#example">A published page of this kind, its rows sorted under these questions.</a>')
        o.append('<p class="fine">' + ' '.join(notes) + '</p></section>')
    o.append(f'<section id="three"><h2><span>One claim, three questions</span></h2><p>{CT.THREE}</p></section>')
    o.append('<section id="row"><h2><span>Once it is used as a reason</span></h2><p class="blurb">Every claim can be a row on other pages, '
             'and there it is asked three more things. The answers belong to the use, not to the claim, so they live on the row&apos;s own '
             'pages, and the same claim can weigh a great deal under one belief and nothing under another.</p>' + qtable(CT.AS_A_ROW, 1) + '</section>')
    if ep is not None:
        qs, mis, joined, beside = CT.example_data(by_key)
        o.append(f'<section id="example"><h2><span>Worked example</span></h2><p>{link(ep)}, a causal claim, with its rows '
                 f'sorted under the questions a causal claim has to answer. The sorting was typed by hand on {CT.DATE} to show how the '
                 'questions read a real page; it moves nothing.</p>')
        o.append('<table class="vocab"><thead><tr><th>Question</th><th>Rows on the page that answer it</th></tr></thead><tbody>'
                 + ''.join(f'<tr><td class="t"><strong>{esc(a)}</strong></td><td>{cell}</td></tr>' for a, cell in qs) + '</tbody></table>')
        o.append('<p><strong>Rows that answer a question this kind does not ask.</strong> Each is a question for the row&apos;s linkage '
                 'page, not a verdict:</p><ul>' + ''.join(f'<li>{m}</li>' for m in mis) + '</ul>')
        o.append(f'<p class="fine">{CT.LINKAGE_NOTE}</p>')
        o.append(f'<p><strong>A row that joins two questions.</strong> {joined}</p>')
        o.append(f'<p><strong>Rows beside the questions.</strong> {CT.BESIDE_LEAD}</p><ul>' + ''.join(f'<li>{b}</li>' for b in beside) + '</ul>')
        placed = {r for rs in ex['answers'].values() for r in rs} | {e[0] for e in ex['elsewhere']} | {ex['split'][0]} | {r for _, rs in ex['beside'] for r in rs}
        later = []
        for e in c.norm_edges:
            q = e.get('claim_id')
            if e['page_id'] == ep and q in c.key and c.key[q] not in placed and q not in later: later.append(q)
        if later:
            o.append('<p class="fine">Rows added to the page since the sorting was typed, not yet sorted: ' + '; '.join(link(q) for q in later) + '.</p>')
        o.append('</section>')
    o.append('<section id="reading"><h2><span>How a page&apos;s kind is read</span></h2><p>Each claim page names its kind on '
             'the line at its foot and says how it was read, so a reader can check it.</p>')
    named = ', '.join(t.capitalize() for t, kk in CT.TYPED.items() if kk)
    used = '; '.join(f'{esc(w)} ({esc(CT.BY_ID[kk]["name"].lower())})' for _, kk, w in CT.USED_AS)
    o.append(f'<p><strong>1. The Type typed on a component row that uses the page.</strong> {esc(named)} is the page&apos;s kind as typed; '
             'Normative is narrowed by the wording to policy, definitional or value.</p>')
    o.append(f'<p><strong>2. How a row uses it.</strong> The section a row sits in says what the page is used as: {used}.</p>')
    o.append('<p><strong>3. Its wording.</strong> The first rule below whose words appear in the claim decides. A quotation does not count, '
             'and neither does a principle the claim only names (&ldquo;rests on the principle that office should not be usable for '
             'private gain&rdquo; is a claim about statutes).</p>')
    o.append('<table class="vocab"><thead><tr><th>Kind</th><th>What the words mean</th><th>For example</th></tr></thead><tbody>'
             + ''.join(f'<tr><td>{kind_a(kk)}</td><td>{esc(w)}</td><td>{esc(smp)}</td></tr>' for kk, w, smp, _ in CT.RULES) + '</tbody></table>')
    o.append(f'<p><strong>4. Otherwise</strong> a page is taken to be {esc(CT.BY_ID[CT.DEFAULT]["name"].lower())}: something is or was the '
             'case.</p>')
    tot = {h: sum(n for (kk, hh), n in ways.items() if hh == h) for h in ('typed', 'used', 'wording', 'default')}
    o.append('<p>Read here, page by page: ' + ', '.join(f'{tot[h]} {HOW_SAID[h]}' for h in tot if tot[h]) + '. The wording rules are a '
             'short list of phrases, not a reading of the sentence, so some pages read wrongly. Where one does, type its kind on the '
             'component row that uses it, or reword the claim so it says one thing; a sentence that reads as two kinds is two claims.</p></section>')
    o.append(about_foot([
        ('What a claim’s questions settle', 'A claim&rsquo;s own questions move its truth score and, once argued, the truth score of '
                                            'every page that reads it. An answer against the claim is a reason to disagree, filed where the '
                                            'last column says; one for it is a row on the agree side or a load-bearing component.'),
        ('The second table under a causal or legal claim', 'Its questions move none of the claim&rsquo;s truth score. Each is answered '
                                                           'on another page, which the claim&rsquo;s page links to, so that a cost is '
                                                           'never counted as evidence that a cause does not work, and a doubt about a '
                                                           'cause is never counted as a cost.'),
        ('Each kind fails in its own ways', 'Every claim answers one of a few questions, and each kind of claim fails in its own fixed ways. The '
                                            'questions under a kind are that list of ways, and each is answered by a claim of a known kind, which '
                                            'has questions of its own.'),
        ('Where the questions end', 'Every chain of them ends at something observed or at an interest people hold. A claim about the world whose '
                                    'chain never reaches anything observed keeps a truth score of 0.50, however long the argument above it grows.'),
        ('The kind moves no score', 'A kind says which questions a page is held to. Nothing that works out a number reads it.')],
        [('vocab.html', 'What a post can be'), ('method.html', 'Method')],
        heading='About the kinds'))
    o.append('<section id="programs"><h2><span>For programs</span></h2><p>The same lists as data, with the exact phrase patterns the wording '
             'rules use: <a href="data/claim_types.json">data/claim_types.json</a>. Each page&apos;s own kind, and how it was read, is in '
             'its <code>p/&lt;key&gt;.json</code> as <code>claim_kind</code>.</p></section>')
    o.append(stamp(c) + FOOT)
    return ''.join(o)

def vocab_post(t, word='post one'):
    """The link that posts one of a kind: the GitHub form with the kind filled in, or what a kind that is not a row uses."""
    import vocab as V
    if t['target'] != 'none':
        return f'<a class="post" data-target="{t["target"]}" href="{esc(vocab_post_url(t))}" rel="nofollow" target="_blank">{esc(word)}</a>'
    how, form = VOCAB_NONE.get(t['id'], ('an ordinary issue on the repository', None))
    if form: return f'<a href="{NEW_ISSUE}?template={form}&amp;labels=belief" rel="nofollow">use {esc(how)}</a>'
    return esc('use ' + how) if t['id'] == 'house.vote' else f'<a href="{NEW_ISSUE}" rel="nofollow">use {esc(how)}</a>'


def vocab_files(t, sided):
    return f'Filed on {vocab_where(t, sided)}. Once argued, it moves {VOCAB_MOVES[t["moves"]]}.'


def vocab_kind(t, sided, shared, names=True, anchor=True, example=False):
    """One kind of post: its label, id and post link, its example, its critical questions, where it is filed unless its
    group says it once for all its kinds (`shared`), and its names in the published standards. With `example` the
    example says it is one, for a page about one real argument, where an invented sentence could read as a post, and the
    link that opens the kind's form reads add one, with no id beside it."""
    import vocab as V
    cq = ''
    if t.get('questions'):
        cq = '<ul class="cq">' + ''.join(
            f'<li>{esc(x["q"])} If not, that is <a href="vocab.html#{x["files"]}">{esc(V.BY_ID[x["files"]]["label"].lower())}</a>.</li>'
            for x in t['questions']) + '</ul>'
    std = ' · '.join(x for x in (f'AIF {t["aif"]}-node' if t['aif'] else '', t['attack'] or '',
                                 f'schema.org {t["schema"]}' if t['schema'] else '') if x) if names else ''
    line = '' if shared else f'<div class="src">{vocab_files(t, sided)}</div>'
    at = f' id="{esc(t["id"])}"' if anchor else ''
    # a page about one real argument is for a reader answering it: the kind's id is for an outline, and is on vocab.html
    lead = f'{vocab_post(t, "add one")}' if example else f'<code>{esc(t["id"])}</code> {vocab_post(t)}'
    return (f'<div class="vk"{at}><strong>{esc(t["label"])}</strong> {lead}'
            + (f'<div class="u ex">For example: {esc(t["example"])}</div>' if example else f'<div class="u">{esc(t["example"])}</div>')
            + f'{cq}{line}' + (f'<div class="src">{esc(std)}</div>' if std else '') + '</div>')


def vocab_rows(groups, sided, names=True, anchor=True, question=True, heads=('For', 'Against')):
    """A table body of groups of kinds, one row per group: the question, and its kinds for on the left and against on
    the right when `sided`, one list otherwise. A kind that takes no side (a definition, a measure) spans both columns,
    saying so. Without `question` the rows are the kinds alone, for a page whose heading already asks it and says
    where the answer is filed."""
    import vocab as V
    out = []
    for g in groups:
        gq, ids = g[1], g[2]
        ts = [V.BY_ID[i] for i in ids]
        lines = {vocab_files(t, sided) for t in ts}
        shared = len(lines) == 1 or not question
        k = lambda t: vocab_kind(t, sided, shared, names, anchor, example=not question)
        first = (f'<td class="t"><strong>{esc(gq)}</strong>' + (f'<div class="src">{next(iter(lines))}</div>' if len(lines) == 1 else '')
                 + '</td>') if question else ''
        if not sided:
            out.append(f'<tr>{first}<td>{"".join(k(t) for t in ts)}</td></tr>')
            continue
        left = [t for t in ts if t['side'] == 'agree']; right = [t for t in ts if t['side'] == 'disagree']
        both = [t for t in ts if t['side'] not in ('agree', 'disagree')]
        either = {t['side'] == 'either' for t in both}
        word = 'Either side' if either == {True} else 'Neither side' if either == {False} else 'Either side, or neither'
        rest = f'<td colspan="2" class="both"><div class="vl">{word}</div>{"".join(k(t) for t in both)}</td>'
        if left or right:
            out.append(f'<tr>{first}<td data-l="{esc(heads[0])}">{"".join(k(t) for t in left)}</td>'
                       f'<td data-l="{esc(heads[1])}">{"".join(k(t) for t in right)}</td></tr>')
            if both: out.append(f'<tr class="cont">{"<td></td>" if question else ""}{rest}</tr>')
        else:
            out.append(f'<tr>{first}{rest}</tr>')
    return ''.join(out)


def render_vocab(c, title):
    """Every kind of post, where it is filed and what it can move, with the names the published standards for
    exchanging arguments give the same thing. Kinds that answer the same question are shown together, for on the
    left and against on the right (vocab.GROUPS). Opened with a page and a row (vocab.html?page=KEY&row=KEY), it
    fills both into every "post one" link, so the form opens ready to type; respond.html is the short version of
    this page for one argument."""
    import vocab as V
    o = [root_head('What a post can be', [('Home', 'index.html'), ('Method', 'method.html'), ('What a post can be', '')], main_class='index')]
    o.append('<p class="kind">Idea Stock Exchange</p><h1>What a post can be</h1>')
    o.append(deck('Everything you can post, grouped by the question it answers.', 'About the kinds'))
    o.append('<p class="take" id="row" hidden></p>')
    o.append('<p class="facts">' + ' · '.join(f'<a href="#{f}">{esc(q)}</a>' for f, q, _ in V.FAMILIES) + ' · <a href="#programs">For programs and AI assistants</a></p>')
    for fam, q, about in V.FAMILIES:
        groups = [g for g in V.GROUPS if g[0] == fam]
        kinds = [V.BY_ID[i] for g in groups for i in g[2]]
        sided = any(t['side'] == 'agree' for t in kinds) and any(t['side'] == 'disagree' for t in kinds)
        head = '<th>For</th><th>Against</th>' if sided else '<th>Kinds of post</th>'
        o.append(f'<section id="{fam}"><h2><span>{esc(q)}</span></h2><p class="blurb">{esc(about)}</p>'
                 f'<table class="vocab grouped"><thead><tr><th>Question</th>{head}</tr></thead><tbody>'
                 + vocab_rows(groups, sided) + '</tbody></table></section>')
    o.append(about_foot([
        ('Why a post names its kind', 'Naming the kind is what lets millions of separate posts add up instead of piling up: the site knows '
                                      'where each one goes and which number it can move, and a program anywhere reads it the same way.'),
        ('Claims come in kinds too', 'Whether a cause is real is asked differently from whether a number was counted right or whether a rule '
                                     'is fair. Each kind of claim has its own questions, and a post from this list answers each one.')],
        [('types.html', 'What each kind of claim has to show')], heading='About the kinds'))
    o.append('<section id="programs"><h2><span>For programs and AI assistants</span></h2>')
    o.append('<p>The same list as data: <a href="data/vocab.json">data/vocab.json</a>. Every claim page carries its numbers and entries as '
             'structured data in the page itself, in the schema.org vocabulary search engines read, with the terms schema.org has no word '
             'for defined in <a href="data/ise-context.jsonld">data/ise-context.jsonld</a>; the full numbers for a page are beside it at '
             '<code>p/&lt;key&gt;.json</code>, and the two tables behind everything are on the <a href="method.html#data">method page</a>. '
             f'Each belief with everything beneath it is also an argument map in the Argument Interchange Format, at <code>aif/&lt;key&gt;.json</code>, and in Argdown, at <code>argdown/&lt;key&gt;.argdown</code>; '
             f'every file a program can read is listed on <a href="{BUILDERS.PAGE}#files">{BUILDERS.TITLE}</a>.</p>')
    o.append('<p>The outside names in small type under each kind line this site up with the published standards for exchanging arguments: '
             'the Argument Interchange Format (Chesñevar, Rahwan, Reed and others, 2006), whose I-node is a claim, RA-node a reason for, '
             'CA-node a reason against, PA-node a preference and MA-node a rewording; the three ways ASPIC+ (Prakken, 2010) says an '
             'objection lands, a rebut against the conclusion, an undercut against the step from reason to conclusion (what a linkage page '
             'argues) and an undermine against the reason itself (what its own page argues); and the argumentation schemes and critical '
             'questions of Walton, Reed and Macagno (2008).</p>')
    o.append('<p><strong>Asking an AI to help.</strong> An AI assistant writes posts best as a <a href="outline.html">Reason Outline</a>, '
             'the plain-text form every page also comes in: one line per claim, any number of them in one post. <a href="outline.html#ai">The '
             'brief on that page</a> can be pasted into any assistant with a page&apos;s address, and the outline it returns is posted with one form. '
             'In an outline, any kind below but two is written by its label or by its id and a colon (<code>link.irrelevant:</code>); '
             'the labels are listed on <a href="outline.html#marks">the outline page</a>. The two are lines of their own: a vote is written '
             '<code>Vote:</code> and a new belief <code>Belief:</code>.</p>')
    o.append('<p class="fine">What an assistant drafts goes through the same check as anything a person types: a claim already here becomes '
             'a vote for it, and nothing is published until a person merges it.</p>')
    o.append(f'<p><strong>Run your own.</strong> Everything here is free to copy under the MIT License: fork the <a href="{REPO}">repository</a>, '
             'change the tables, the pages or the scoring rule, and publish your own site on GitHub Pages. Keep the two tables and this list of '
             'kinds of post and your site can read the same arguments as this one, so two rules can be compared on the same pages, which is '
             'the fair test of which one ranks good ideas higher. <a href="data/conformance_expected.json">A small set of pages with the numbers '
             'this site&apos;s rule gives them</a> pins what the rule computes, so a copy can say exactly where its rule differs.</p></section>')
    o.append(VOCAB_JS)
    o.append(contribute_script(''))
    o.append(stamp(c) + FOOT)
    return ''.join(o)


# What a reader can say about one row in its place, by what the row is (respond.html?as=...). Each question is a group
# of kinds from vocab.GROUPS, shown for on the left and against on the right; `lead` is the question as the page asks
# it, and `where` says where the answer is argued. Whether a row is true is argued on its own page, because it does not
# depend on where the row is listed; the other questions are about the row here, on this page, and are argued on the
# row's linkage, importance and uniqueness pages for this page alone.
RESPOND_AS = ('argument', 'finding', 'prediction', 'work', 'helping')
RESPOND = [
    ('argument work helping', 'Is it true?', 'Is a listed argument true?', ('It is true', 'It is false'),
     'Argued on its own page, because whether it is true does not depend on where it is listed.'),
    ('finding', 'Does the finding hold up?', 'Does a finding hold up?', ('It holds up', 'It is weaker than it looks'),
     'Argued on the finding&apos;s own page.'),
    ('finding', 'Has anyone repeated it?', 'Has a finding been repeated?', None, 'Filed on the finding&apos;s own page.'),
    ('prediction', 'Did it come true?', 'Did a prediction come true?', ('It came true', 'It did not'),
     'Filed on the prediction&apos;s own page, with the source that settles it.'),
    ('argument finding work', 'Does it bear on this page&apos;s claim?', 'Does a listed argument bear on the claim?',
     ('It bears on it', 'It does not, or not as filed'),
     'Argued on its linkage page for this page alone: listed on another page, it has a linkage of its own there.'),
    ('helping', 'Is it necessary?', 'Does a listed argument bear on the claim?', ('The argument needs it', 'The argument does not need it'),
     'Argued on its linkage page for this argument alone. Suppose the argument true and the helping argument false: if the argument would '
     'still bear on the claim, it is not necessary, and showing that loosens its hold on the Linkage.'),
    ('argument finding', 'What does it need in order to bear on this page&apos;s claim?', 'What does a listed argument need in order to bear on the claim?',
     None, 'A claim that has to be true before this one bears on the page. It is listed under it, argued on a page of its own, and holds the '
           'Linkage down if it does not hold up.'),
    ('prediction', 'Would it tell the two sides apart?', 'Does a prediction tell the two sides apart?', ('Yes', 'No'),
     'Argued on its linkage page for this page.'),
    ('argument finding prediction work', 'How much does it matter here?', 'Does a listed argument matter more or less than it looks?',
     ('More than it looks', 'Less than it looks'), 'Argued on its importance page for this page.'),
    ('argument finding prediction work', 'Does it repeat another one here?', 'Does a listed argument make a new point?',
     ('It makes a new point', 'It repeats another'), 'Argued on its uniqueness page.'),
]


def render_respond(c, title):
    """The page the "Respond to this argument" link under a row opens (respond.html?page=KEY&row=KEY&as=argument):
    the row's words and the page it is listed on, then the few questions a reader can ask of it, each with a post
    for and a post against, and the named mistakes in reasoning. One page serves every row: its script fills in the
    row and the page, shows the questions for what the row is (an argument, a finding, a prediction or a work), and
    adds the page and the row to every post link, so the form opens ready to type. Without a script it shows the
    questions for an argument, and the form asks for the page and the row."""
    import vocab as V
    by_q = {g[1]: g for g in V.GROUPS}
    o = [root_head('Respond to an argument', [('Home', 'index.html'), ('What a post can be', 'vocab.html'), ('Respond', '')], main_class='index')]
    o.append('<p class="kind">Idea Stock Exchange</p><h1>Respond to this <span class="noun">argument</span></h1>')
    o.append('<p class="take" id="row">Open this page from the &ldquo;Respond&rdquo; link under an argument, a finding, a prediction or '
             'a work, and it names what you are answering and fills it into every form below.</p>')
    o.append('<p class="facts" id="jumps">' + ''.join(
        f'<span data-as="{w}"{"" if "argument" in w.split() else " hidden"}><a href="#q{i}">{q}</a></span>'
        for i, (w, q, *_) in enumerate(RESPOND, 1)) + '<span data-as="argument work"><a href="#mistakes">Is its reasoning flawed?</a></span></p>')
    for i, (w, q, gq, heads, where) in enumerate(RESPOND, 1):
        hide = '' if 'argument' in w.split() else ' hidden'
        sided = heads is not None
        th = f'<th>{esc(heads[0])}</th><th>{esc(heads[1])}</th>' if sided else '<th>Kind of post</th>'
        o.append(f'<section id="q{i}" data-as="{w}"{hide}><h2><span>{q}</span></h2>'
                 f'<table class="vocab grouped"><thead><tr>{th}</tr></thead><tbody>'
                 + vocab_rows([by_q[gq]], sided, names=False, anchor=False, question=False, heads=heads)
                 + f'</tbody></table><p class="fine">{where}</p></section>')
    fams = [g for g in V.GROUPS if g[0] == 'fallacy']
    o.append('<section id="mistakes" data-as="argument work"><h2><span>Is its reasoning flawed?</span></h2>'
             '<table class="vocab"><thead><tr><th>The mistake</th><th>Kinds, each a post</th></tr></thead><tbody>'
             + ''.join(f'<tr><td class="t"><strong>{esc(gq)}</strong></td><td>' + ' · '.join(vocab_post(V.BY_ID[k], V.BY_ID[k]['label']) for k in ids) + '</td></tr>'
                       for _, gq, ids in fams)
             + '</tbody></table><p class="fine">A named mistake is a claim like any other: it moves nothing until it is argued. '
               '<a href="vocab.html#fallacy">What each one means &rarr;</a></p></section>')
    o.append(about_foot([
        ('True, and true here', 'Whether an argument is true is one question, argued on its own page. Whether it bears on this page, how '
                                'much it matters here and whether it repeats another reason are questions about its place on this page, '
                                'and the same argument can be strong under one belief and weak under another.'),
        ('A post is a claim', 'Each post is a claim with a page of its own. It counts once people argue it, like everything else on the '
                              'site, and votes never move a score.'),
        ('Posting', 'Each add one link opens a short form on this page, with what you are answering filled in. As you type, it shows claims '
                    'already on the site that say the same thing. Sending it opens GitHub, which needs a free account; Copy as text gives '
                    'you the same post to send without one.')],
        [('vocab.html', 'Everything you can post'), ('reading.html#take-part', 'How to take part')], heading='About responding'))
    o.append(RESPOND_JS)
    o.append(contribute_script(''))
    o.append(stamp(c) + FOOT)
    return ''.join(o)


# The three questions about one listing of an argument, each with a page that serves every listing nobody has argued yet
# (listing_href). `asks` is the question the page is headed by, in the form its own kind of page asks it; the script
# fills in the two claims. `posts` is the group of kinds of post that answer it, with what each side of the table says.
LISTINGS = {
    'link': dict(name='Linkage', start=DEFLINK, posts='Does a listed argument bear on the claim?', heads=('It would', 'It would not, or not as filed'),
                 title='Would it have to move the belief?',
                 notes=[('Suppose it is true', 'The question takes the argument as true and asks only whether the belief would then have to move. '
                         'Whether it is true is argued on the argument&apos;s own page.'),
                        ('Where the number starts', 'Being listed counts as one reason, not yet argued, that the argument bears on the belief, so a '
                         'linkage nobody has questioned reads 1.00. <span class="of">One unanswered objection halves it, and a reason filed for the link raises it again.</span>'
                         '<span class="of-work" hidden>A reason about a work&apos;s linkage moves it once something stands behind the reason.</span>'),
                        ('Necessary helping arguments', 'A claim that has to be true before the argument bears on the belief is listed under the '
                         'argument with a page of its own. The linkage reads no higher than the weakest of them holds up.'),
                        ('This listing only', 'The same argument has a separate linkage to every other belief that lists it.')]),
    'imp': dict(name='Importance', start=DEFIMP, posts='Does a listed argument matter more or less than it looks?', heads=('More than it looks', 'Less than it looks'),
                title='How much would it matter?',
                notes=[('Suppose it is true and bears', 'The question takes the argument as true and to the point, and asks how much is at stake in it.'),
                       ('Where the number starts', 'An argument reads 0.50 until somebody lists the interests it speaks to. Then its importance '
                        + ('starts at the most valid interest at stake, times how far the argument speaks to it. Every reason that it matters more or '
                           'less counts from the day it is posted: one that nobody has answered takes 0.50 to 0.75 or to 0.25.' if 'importance' in TALLY.FROM_THE_DAY else
                           'is the most valid interest at stake, times how far the argument speaks to it.')),
                       ('This listing only', 'The same argument has a separate importance on every other belief that lists it.')]),
    'uniq': dict(name='Uniqueness', start=DEFUNIQ, posts='Does a listed argument make a new point?', heads=('It makes a new point', 'It repeats another'),
                 title='Is it a new point here?',
                 notes=[('Upstream and downstream', 'A claim is upstream when it says less and so covers more, and downstream when it says the same '
                         'and then something narrower. Claims somebody has filed or argued come first; the rest are placed by their wording.'),
                        ('Alike', 'How much the words of two claims overlap, from 0 to 1. It compares words and not meaning, so it can miss a repeat in '
                         'other words, and it is a list to check. Up to eight claims are shown in each group.'),
                        ('What moves the number', 'Arguments on one side that read nearly alike (0.70 or more) share the worth of one until '
                         + ('somebody argues that one is a new point. Below that, an argument counts in full until somebody argues that it repeats '
                            'another, and one such reason nobody has answered halves it.' if 'uniqueness' in TALLY.FROM_THE_DAY else
                            'a uniqueness page says otherwise. Below that, an argument counts in full until somebody argues that it repeats another.'))]),
}


def render_listing(c, what):
    """linkage.html, importance.html and uniqueness.html, each opened as ?page=KEY&row=KEY[&side=disagree][&as=finding]
    by the number on an argument's line: the question that number answers, about that one listing, with a post for each
    answer. One file serves every listing, because a file for each would be some thirty thousand; a listing somebody has
    argued has a page of its own and its number goes there instead. Without a script it asks the question in general."""
    import vocab as V
    L = LISTINGS[what]; name = L['name']
    group = next(g for g in V.GROUPS if g[1] == L['posts'])
    o = [root_head(f'{name}: {L["title"]}', [('Home', 'index.html'), (name, '')], main_class='index')]
    o.append(f'<p class="kind"><a href="{GUIDE.PAGE}#{dict(link="linkage", imp="importance", uniq="uniqueness")[what]}-page">{name}</a></p>')
    x = '<a class="lx">X</a>'; y = '<a class="ly">Y</a>'
    num = f'<span class="hs still" id="figure">{name} <b>{f2(L["start"])}</b></span>'
    if what == 'link':
        head = (f'<span><span class="if">{LINK_IF["argument"]}</span> ({x}), </span>'
                f'<span>it would necessarily <span class="way">strengthen</span> <span class="to">the belief that</span>: {y} {num}</span>')
    elif what == 'imp':
        head = f'<span><span class="if">{LINK_IF["argument"]}</span> ({x}), </span><span>how much would it matter to <span class="to">the belief that</span>: {y} {num}</span>'
    else:
        head = f'<span>Other ways of saying: {x} {num}</span><span class="on">as listed under <span class="to">the belief that</span>: {y}</span>'
    o.append(f'<h1 class="q">{head}</h1>')
    o.append(f'<p class="take" id="row">Open this page from the {name} figure under an argument, a finding or a prediction, and it names the two claims and '
             'fills them into every form below.</p>')
    o.append('<noscript><p class="take">With scripts off this page cannot name the two claims. The Truth figure beside the one you followed opens the '
             'argument&rsquo;s own page, which works without them.</p></noscript>')
    o.append('<p class="links" id="others" hidden></p>')
    if what == 'uniq':
        for g, gname in SAYINGS:
            o.append(f'<section class="say" id="{g}" hidden><h2><span>{esc(gname)}</span></h2>'
                     '<table class="plain"><thead><tr><th>Claim</th><th>Alike</th>'
                     f'<th title="{TRUTH_COL_TIP}">Truth</th></tr></thead><tbody></tbody></table></section>')
        # filed on the argument's own page, where they serve every listing of it
        o.append('<section id="more-ways" hidden><h2><span>Add Another Way of Saying It</span></h2><div class="forms">'
                 + ''.join(add_form('', s_, 'agree', 'KEY') for s_ in ('upstream', 'similar', 'downstream')) + '</div></section>')
        o.append('<section class="say" id="beside" hidden><h2><span>Listed Beside It on the Same Side</span></h2><table class="plain"><thead><tr><th>Claim</th>'
                 f'<th>Uniqueness</th><th title="{TRUTH_COL_TIP}">Truth</th></tr></thead><tbody></tbody></table></section>')
    o.append(f'<section id="answer"><h2><span>{esc(L["title"])}</span></h2><table class="vocab grouped"><thead><tr><th>{esc(L["heads"][0])}</th><th>{esc(L["heads"][1])}</th></tr></thead><tbody>'
             + vocab_rows([group], True, names=False, anchor=False, question=False, heads=L['heads']) + '</tbody></table></section>')
    if what == 'link':
        needs = next(g for g in V.GROUPS if g[1] == 'What does a listed argument need in order to bear on the claim?')
        o.append('<section id="needs"><h2><span>What does it need in order to bear on the belief?</span></h2><table class="vocab grouped"><tbody>'
                 + vocab_rows([needs], False, names=False, anchor=False, question=False) + '</tbody></table></section>')
    o.append(about_foot(L['notes'], [(f'{GUIDE.PAGE}#{dict(link="linkage", imp="importance", uniq="uniqueness")[what]}-page', 'The longer account'),
                                     ('method.html#formula', 'What the number multiplies')], heading=f'About {name.lower()}'))
    # the forms the Add links are buttons of come first, because the script below puts the claim's key in them
    o.append(contribute_script('', 'KEY', o))
    o.append('<script>' + LISTING_JS.replace('%WHAT%', json.dumps(what)).replace('%HOW%', json.dumps(SAID_HOW)).replace('%IF%', json.dumps(LINK_IF))
             .replace('%FILES%', json.dumps(LISTING_PAGE)).replace('%AT%', json.dumps(TRUTH_AT)) + '</script>')
    o.append(stamp(c) + FOOT)
    return ''.join(o)


# Fills in the page for one listing. Everything it writes is text or an address built from a key, and a key is letters,
# digits and hyphens or it is not used, so nothing in the address can put markup or a script on the page.
LISTING_JS = r"""(function(){
var WHAT=%WHAT%,HOW=%HOW%,IF=%IF%,FILES=%FILES%,AT=%AT%,q=new URLSearchParams(location.search),ok=/^[a-z0-9-]+$/,
pg=q.get('page')||'',row=q.get('row')||'',against=q.get('side')==='disagree',as=q.get('as')||'argument';
if(!ok.test(pg)||!ok.test(row))return;if(!Object.prototype.hasOwnProperty.call(IF,as))as='argument';
function all(s,f){[].forEach.call(document.querySelectorAll(s),f)}
function words(s,t){all(s,function(e){e.textContent=t})}
function strip(t){t=(t||'').trim();return /[^.]\.$/.test(t)&&!/(^|[\s(])([A-Za-z][a-z]?\.){2,}$/.test(t)?t.slice(0,-1):t}
function link(a,k,t,kind){a.href='p/'+k+'.html'+(AT[kind]||'');a.textContent=t}
function two(v){return (Math.abs(v)<0.005?0:v).toFixed(2)}
function get(k){return fetch('p/'+k+'.json').then(function(r){if(!r.ok)throw 0;return r.json()})}
all('a.post',function(a){var u=new URL(a.href);u.searchParams.set('page',pg);
if(a.getAttribute('data-target')!=='page')u.searchParams.set('row',row);a.href=u.toString()});
all('#gh input[name=page],#gd input[name=page]',function(i){i.value=row;i.setAttribute('value',row)});
words('.if',IF[as]);words('.way',against?'weaken':'strengthen');
all('a.lx',function(a){link(a,row,row)});all('a.ly',function(a){link(a,pg,pg)});
var note=document.getElementById('row');note.hidden=true;
if(document.getElementById('more-ways'))document.getElementById('more-ways').hidden=false;
var needs=document.getElementById('needs');if(needs&&(as==='work'||as==='prediction'))needs.hidden=true;
if(as==='work'){all('.of',function(e){e.hidden=true});all('.of-work',function(e){e.hidden=false})}
function fail(t){note.textContent=t;note.hidden=false;['figure','others','more-ways','answer','needs'].forEach(function(i){var e=document.getElementById(i);if(e)e.hidden=true})}
function cell(tr,v,cls){var td=document.createElement('td');if(cls)td.className=cls;if(typeof v==='string')td.textContent=v;else td.appendChild(v);tr.appendChild(td);return td}
function claim(k,t){var a=document.createElement('a');a.href='p/'+k+'.html';a.textContent=t;return a}
function src(td,n){var d=document.createElement('div');d.className='src';if(typeof n==='string')d.textContent=n;else d.appendChild(n);td.appendChild(d)}
Promise.all([get(row),get(pg)]).then(function(m){var X=m[0],Y=m[1],mine,own={},put={},listed=(Y.entries||[]).filter(function(e){return e.page===row});
mine=listed.filter(function(e){return (e.side==='against')===against})[0]||listed[0];
Object.keys(FILES).forEach(function(w){var k=q.get(w)||'';if(ok.test(k))own[w]=k});
if(as!=='work'&&Y.entries&&!mine){words('.if',IF.argument);fail('This claim is not listed on that page now. It may have been moved since the link was made.')}
if(mine&&as!=='work'){against=mine.side==='against';words('.way',against?'weaken':'strengthen');
own={link:mine.linkage_page,imp:mine.importance_page,uniq:mine.uniqueness_page};
var v={link:mine.linkage,imp:mine.importance,uniq:mine.uniqueness}[WHAT];document.querySelector('#figure b').textContent=two(v)}
if(own[WHAT]&&ok.test(own[WHAT])){location.replace('p/'+own[WHAT]+'.html');return}
var plain=Y.kind==='belief'||Y.kind==='claim';words('.to',plain?'the belief that':'the case that');
all('a.lx',function(a){link(a,row,strip(X.standalone||X.text),X.kind)});all('a.ly',function(a){link(a,pg,strip(Y.standalone||Y.text),Y.kind)});
document.title=document.querySelector('.kind').textContent+': '+strip(X.standalone||X.text);
var trail=document.querySelector('.crumb em');if(trail){var up=document.createElement('a');link(up,pg,strip(Y.standalone||Y.text),'');trail.appendChild(document.createTextNode(' › '));trail.appendChild(up)}
var nav=document.getElementById('others'),names=[['Truth',null],['Linkage','link'],['Importance','imp'],['Uniqueness','uniq']];
names.forEach(function(n){if(n[1]===WHAT||(as==='work'&&n[1]==='uniq'))return;var a=document.createElement('a'),o=n[1]&&own[n[1]];
a.textContent=n[0];a.href=!n[1]?'p/'+row+'.html'+(AT[X.kind]||''):o&&ok.test(o)?'p/'+o+'.html':FILES[n[1]]+'?page='+pg+'&row='+row+(against?'&side=disagree':'')+(as!=='argument'?'&as='+as:'');
if(nav.childNodes.length)nav.appendChild(document.createTextNode(' · '));nav.appendChild(a)});nav.hidden=false;
if(!note.hidden){nav.hidden=true;return}if(WHAT!=='uniq')return;
var beside={};(Y.entries||[]).forEach(function(e){if(mine&&e.page&&e.side===mine.side&&e.page!==row)beside[e.page]=e});
Object.keys(X.sayings||{}).forEach(function(g){var s=document.getElementById(g),t=s&&s.querySelector('table'),b=t&&t.querySelector('tbody');if(!b)return;
X.sayings[g].forEach(function(r){if(!ok.test(r.page))return;var tr=document.createElement('tr'),td=cell(tr,claim(r.page,r.text),'t');
if(r.argued_on&&ok.test(r.argued_on))src(td,claim(r.argued_on,HOW[r.placed_by]));else src(td,HOW[r.placed_by]||'');
if(beside[r.page])src(td,'Also listed on this side of the page');
cell(tr,r.alike===null?'':two(r.alike)).setAttribute('data-l','Alike');cell(tr,two(r.truth)).setAttribute('data-l','Truth');b.appendChild(tr);put[r.page]=1});
if(b.children.length)s.hidden=false});
var s=document.getElementById('beside'),b=s.querySelector('tbody'),done={};
(Y.entries||[]).forEach(function(e){if(!beside[e.page]||put[e.page]||done[e.page]||!ok.test(e.page))return;done[e.page]=1;
var tr=document.createElement('tr');cell(tr,claim(e.page,e.text),'t');cell(tr,two(e.uniqueness)).setAttribute('data-l','Uniqueness');
cell(tr,two(e.truth)).setAttribute('data-l','Truth');b.appendChild(tr)});
if(b.children.length)s.hidden=false}).catch(function(){fail('The two claims could not be loaded. Reload the page, or go back to the argument and open the figure again.')})})()"""


# The respond page's script: shows the questions for what the row is, names the row and the page it is listed on, and
# adds both to every post link (the page alone to a post filed on the page itself).
RESPOND_JS = ("<script>(function(){var q=new URLSearchParams(location.search),pg=q.get('page'),row=q.get('row'),as=q.get('as')||'argument';"
              "if(" + json.dumps(list(RESPOND_AS)).replace('"', "'") + ".indexOf(as)<0)as='argument';"
              "[].forEach.call(document.querySelectorAll('[data-as]'),function(e){e.hidden=e.getAttribute('data-as').split(' ').indexOf(as)<0});if(as==='helping')as='helping argument';"
              "[].forEach.call(document.querySelectorAll('.noun'),function(e){e.textContent=as});document.title='Respond to this '+as;"
              "if(!pg)return;"
              "[].forEach.call(document.querySelectorAll('a.post'),function(a){var u=new URL(a.href);u.searchParams.set('page',pg);"
              "if(row&&a.getAttribute('data-target')!=='page')u.searchParams.set('row',row);a.href=u.toString()});"
              "var b=document.getElementById('row');"
              "function say(rt,rh,pt,ph){b.innerHTML='';var s=document.createElement('strong');s.textContent='The '+as+': ';b.appendChild(s);"
              "function put(t,h){if(h){var a=document.createElement('a');a.href=h;a.textContent=t;b.appendChild(a)}else b.appendChild(document.createTextNode(t))}"
              "put(rt,rh);b.appendChild(document.createTextNode(', listed on '));put(pt,ph);b.appendChild(document.createTextNode('.'))}"
              "say(row||'',null,pg,null);"
              "fetch('data/claims_index.json').then(function(r){return r.json()}).then(function(d){var m={};(d.claims||d).forEach(function(x){m[x.key]=x});"
              "var r=m[row],p=m[pg];say(r?'\u201c'+r.text+'\u201d':(row||''),r&&r.page,p?'\u201c'+p.text+'\u201d':pg,p&&p.page)}).catch(function(){})})()</script>")


# The chooser: opened as vocab.html?page=KEY&row=KEY, it names the argument and adds the page and the argument to every
# "post one" link, so the form opens with both filled in, under Argument listed on the page; a reader never has to type
# it. respond.html is the same thing cut to the five questions a reader asks of one argument.
VOCAB_JS = ("<script>(function(){var q=new URLSearchParams(location.search),pg=q.get('page'),row=q.get('row');if(!pg)return;"
            "[].forEach.call(document.querySelectorAll('a.post'),function(a){var u=new URL(a.href);u.searchParams.set('page',pg);"
            "if(row&&a.getAttribute('data-target')!=='page')u.searchParams.set('row',row);a.href=u.toString()});"
            "var b=document.getElementById('row');b.hidden=false;"
            "function say(t){b.innerHTML='';var s=document.createElement('strong');s.textContent=row?'Responding to one argument. ':'Posting to one page. ';"
            "b.appendChild(s);b.appendChild(document.createTextNode(t+' Every \\u201cpost one\\u201d link below opens the form with '+(row?'the page and the argument':'the page')+' filled in.'))}"
            "say(row?'The argument: '+row+', as listed on '+pg+'.':'The page: '+pg+'.');"
            "function name(k){return k?fetch('p/'+encodeURIComponent(k)+'.json').then(function(r){return r.ok?r.json():null}).then(function(d){return d&&(d.standalone||d.text)||''}).catch(function(){return ''}):Promise.resolve('')}"
            "Promise.all([name(pg),name(row)]).then(function(m){if(row&&m[1])say('The argument: \\u201c'+m[1]+'\\u201d, as listed on \\u201c'+(m[0]||pg)+'\\u201d.');else if(m[0])say('The page: \\u201c'+m[0]+'\\u201d.')})})()</script>")


# ------------------------------------------------------------------------------------------------ the Reason Outline page
# The page explains the language to a reader who has never seen it. test_render checks every label, heading and detail
# name it shows against outline_names and reads every example on it back, and where a label files is worked out from
# its kind, so the page cannot teach a name the reader does not know.
# the lede says what an outline is, how one gets in and how to start; everything else is in the sections below it, so
# a newcomer reaches the example first. {form} is the outline form's address
OUTLINE_PARAGRAPH = (
    'A Reason Outline is a plain-text list of reasons for and against a claim, and any page on the site prints in this form. Start '
    'with <code>Page:</code> and the address of the page you are adding to, or <code>Belief:</code> and a new claim in one sentence. Then '
    'write one claim per line, starting it with <code>+</code> for a reason to agree or <code>-</code> for a reason to disagree, and push a '
    'line in two spaces under the line it is about. Send it through the <a href="{form}" rel="nofollow">outline form on GitHub</a>: the '
    'site replies with your post printed back, a pull request holds its rows until the maintainer merges it, and nothing you leave out '
    'is ever deleted.')
OUTLINE_EXAMPLE_PAGE = 'barring-members-congress-president'
OUTLINE_EXAMPLE = (
    'Page: ' + PUBLIC + 'p/barring-members-congress-president.html\n'
    '  + [members-regularly-trade-industries]\n'
    '    - Matters less: Most trades are small next to members\' total wealth.\n'
    '    Does not follow: Holding a stock in an industry is not the same as voting to help it.\n'
    '  + Statistics: Dozens of members of the 117th Congress filed trade reports after the 45-day deadline.\n'
    '    Source: Insider, Conflicted Congress, 2021\n'
    '    Checked: 2026-10-31\n')
# what the filer replied to OUTLINE_EXAMPLE on 2026-10-31 (outline_file.reply); test_render reads it back as a post
OUTLINE_REPLY = (
    '// Filed: 3 new pages and 3 new rows.\n'
    '// Until the pull request is merged, edit the original issue rather than sending this back: its new keys are not on the site yet.\n'
    'Page: [barring-members-congress-president]\n'
    '  + [members-regularly-trade-industries]: Members of Congress regularly trade stocks in the industries their own committees oversee.\n'
    '  // already on the page: nothing added\n'
    '    - Matters less: [most-trades-small-next-members]: Most trades are small next to members\' total wealth.\n'
    '    // new page [most-trades-small-next-members] (claim)\n'
    '    // new row on [imp-members-regularly-trade-barring-members] in Reasons to disagree\n'
    '    - Does not follow: [holding-stock-industry-same-voting]: Holding a stock in an industry is not the same as voting to help it.\n'
    '    // new page [holding-stock-industry-same-voting] (claim)\n'
    '    // new row on [argu-members-regularly-trade-barring-members] in Reasons to disagree\n'
    '  + Statistics: [dozens-members-117th-congress-filed]: Dozens of members of the 117th Congress filed trade reports after the 45-day deadline.\n'
    '  // new page [dozens-members-117th-congress-filed] (claim)\n'
    '  // new row on [barring-members-congress-president] in Evidence, for\n'
    '  // notice: Line 5: the finding has no evidence type yet, so it starts at a coin flip until the maintainer fills one in.\n'
    '    Source: Insider, Conflicted Congress, 2021\n'
    '    Checked: 2026-10-31\n')
OUTLINE_STEPS = [
    ('Page:', 'and the page&apos;s address, pasted from the browser, say which page the lines under it are about.'),
    ('+ [members-regularly-trade-industries]', 'names a reason already on that page by its key, the last part of its address. It is already '
     'there, so it adds nothing; it is there so the next two lines can sit under it.'),
    ('- Matters less:', 'pushed in under that reason, argues that the reason matters less than it looks. It is filed on the reason&apos;s '
     'importance page, which is opened, empty, when the reason has none.'),
    ('Does not follow:', 'argues that the reason does not carry the conclusion, even if it is true. It is filed on the reason&apos;s linkage '
     'page. The label says which side it is on, so it needs no sign.'),
    ('+ Statistics:', 'is a new finding for the page. It gets a page of its own, with a key made from its first words.'),
    ('Source: and Checked:', 'pushed in under the finding, are details of that row.'),
]
# (what you write, what it means, where it files); the structure of a post, before the labels
OUTLINE_MARKS = [
    ('Belief: <one sentence>', 'Starts a block for a new belief, at the left edge. When its words are already a page here, that page is used '
     'instead, and it counts as your vote to agree with it.', 'a new belief page'),
    ('Page: <address>   or   Page: [key]', 'Starts a block for a page already on the site, at the left edge. Paste the address from your browser.',
     'nothing by itself; the lines under it file on that page'),
    ('+', 'For: a reason to agree with the line above. Under a heading, for its question: it bears, it matters more, it is a new point.',
     'the page above it: Reasons, for'),
    ('-', 'Against: a reason to disagree with the line above, or against the heading&apos;s question.', 'the page above it: Reasons, against'),
    ('Agree: / Disagree:', 'The same as + and -, in words. Pro:, Con:, For: and Against: are read the same.', 'the same as + and -'),
    ('Linkage:', 'A heading under a row. The lines under it argue how strongly the row bears on the page it is listed on. Relevance: is read as the same heading.',
     'the row&apos;s linkage page, opened for the first line filed under the heading'),
    ('Importance:', 'A heading under a row. The lines under it argue how much the row matters; At stake: lines name the interests it bears on.',
     'the row&apos;s importance page, opened for the first line filed under the heading'),
    ('Uniqueness vs [other]:', 'A heading under a row. The lines under it argue whether the row makes a new point or repeats [other], another '
     'row on the same page.', 'the row&apos;s uniqueness page against [other]'),
]
# (the labels a row is about, what you write, what it means); where each files is worked out from its kind
OUTLINE_LABELS = [
    (('Does not follow',), 'Does not follow:', 'The row does not carry the conclusion, even if it is true. Bears on it: says it does.'),
    (('Matters more', 'Matters less'), 'Matters more: / Matters less:', 'The row counts for more, or for less, than it looks. Many people:, '
     'Few people:, Lasting: and Easy to undo: say why.'),
    (('At stake',), 'At stake: [interest] or words', 'An interest the row bears on, by the [key] of an interest page or in words, which make a '
     'new interest page. These are what an importance page weighs.'),
    (('Repeats',), 'Repeats [other]:', 'The row makes the same point as [other], another row on the same page, named by its key or by a name '
     'given earlier in the post. Overlaps [other]: says it does in part.'),
    (('Evidence',), 'Evidence:', 'A finding whose kind of source is not named. Its sign, or for or against after the label, gives the side. Finding: is read the same.'),
    (('Statistics', 'Poll'), 'Statistics: / Poll:', 'A finding by the kind of source it rests on; Official record:, Trial:, Expert says: and '
     'Anecdote: are others. The label is kept with the row, and never sets the finding&apos;s evidence type, which only the maintainer fills.'),
    (('Small sample',), 'Small sample:', 'A reason a finding is weaker than it looks; Out of date:, Picked to suit:, Source has a stake: and '
     'Not replicated: are others.'),
    (('Counterexample',), 'Counterexample:', 'A case that a general claim gets wrong.'),
    (('Prediction',), 'Prediction: (with + or -)', 'Something that will happen if the belief is true (+) or false (-). Settled by: under it '
     'says when and how it is settled.'),
    (('Would confirm', 'Would refute'), 'Would confirm: / Would refute:', 'Something that would strongly confirm the belief, or refute it.'),
    (('Measure',), 'Measure:', 'A measure that would settle the question. Method: and Latest reading: (the figure first, then its source) go under it.'),
    (('Benefit', 'Cost'), 'Benefit: / Cost:', 'A benefit or a cost if the belief is true and acted on. Estimate:, Low end:, High end:, Units: '
     'and Who: go under it.'),
    (('Interest',), 'Interest: (with + or -)', 'A group whose interest is served (+) or harmed (-) if the belief is true. New words make an '
     'interest page.'),
    (('Assumption',), 'Assumption: (with + or -)', 'Something a supporter (+) or an opponent (-) takes for granted.'),
    (('Definition of',), 'Definition of <term>:', 'What a word the page turns on means. It is words only, with no page of its own.'),
    (('Stronger version', 'Weaker version'), 'Stronger version: / Weaker version:', 'A stronger or a weaker version of the belief. It is never '
     'merged with a page it reads like, because the two are meant to read alike.'),
    (('Book', 'Study'), 'Book: / Study: / Report:', 'A work as a source. New words make a work page of that type; Where to find it: goes under it.'),
    (('Person', 'Law'), 'Person: / Law:', 'A person on the record, or a law or ruling, that bears on the claim.'),
    (('Straw man',), 'Straw man:', 'A named mistake in the row&apos;s reasoning, one of {fallacies} named mistakes, such as Red herring:, Slippery '
     'slope: or False choice:. It is a claim like any other, and moves nothing until it is argued.'),
    (('From expert opinion',), 'From expert opinion:', 'A reason that follows one of {schemes} named patterns, such as From analogy: or From cause to '
     'effect:, each with the questions that test it.'),
    (('Needs a source', 'Correction'), 'Needs a source: / Correction:', 'A request for a source, or a correction to a figure, a date or a '
     'name, with its source. The maintainer reads it.'),
    (('Duplicate of',), 'Duplicate of [key]:', 'The page above and [key] are the same claim. The maintainer decides.'),
]
# the structure that closes the table
OUTLINE_MARKS_AFTER = [
    ('Vote: agree   or   Vote: disagree', 'A vote on whether the line it is under is true. It is counted and shown, and never moves a score.',
     'the votes, never a row'),
    ('Vote: strong linkage', 'A vote on how strongly the row it is under bears on the page it sits on (Vote: weak linkage, the other way). Vote: bears on it and Vote: does not bear on it are read as the same two votes.',
     'the votes, never a row'),
    ('[name]: words', 'A new page, called name inside this post so later lines can point back at it. The reply gives its real key.',
     'a new page'),
    ('\\', 'At the start of the words: the words after it are only words, so words that begin with a word and a colon are not read as a label.',
     'nothing'),
    ('// a note', 'A whole line for the people reading. It is never stored; the reply prints it back, on the issue and in the pull request.',
     'nothing'),
    ('. + reason   and   .. - reason', 'For a box that strips the spaces at the start of a line: one dot and a space for each step in, then '
     'the sign. Each dot is read as two spaces.', 'nothing; the dots say only how far the line is pushed in'),
]
OUTLINE_WHERE = {'page': 'the page above it', 'claim': 'the row&apos;s own page', 'link': 'the row&apos;s linkage page',
                 'imp': 'the row&apos;s importance page', 'uniq': 'the row&apos;s uniqueness page',
                 'equiv': 'the equivalence page of a stronger or weaker version'}
OUTLINE_SIDE = {'agree': ', for', 'disagree': ', against', 'either': ', for or against by the sign', '': '',
                'extreme': ', stronger', 'moderate': ', weaker', 'xy': ''}
# (detail name, what it holds, an example); the names are checked against outline_names
OUTLINE_DETAILS = [
    ('Source', 'Who produced it, the year, and where to find it.', 'Source: Insider, Conflicted Congress, 2021'),
    ('Address', 'Where the source can be read. In an outline that is not strict, a bare web address in new words moves here by itself.',
     'Address: https://www.example.org/report'),
    ('Checked', 'The day the address was checked, as YYYY-MM-DD.', 'Checked: 2026-10-31'),
    ('Blind', 'On a finding that is a study: double, single, open or not reported.', 'Blind: double'),
    ('Settled by', 'When and how a prediction is settled.', 'Settled by: Annual financial disclosure reports filed in 2032'),
    ('Estimate', 'The central estimate of a cost or benefit, as a number, written positive: the side says whether it is a cost.', 'Estimate: 40000'),
    ('Low end', 'The low end of the estimate; High end: is the high end.', 'Low end: 5000'),
    ('Units', 'What the estimate counts.', 'Units: dollars of tax per affected official'),
    ('Who', 'The interest that gains or pays, by its [key] or its exact words.', 'Who: [officials-families-need-same]'),
    ('Topic', 'Under a Belief: line, the topic the new belief is filed under, by key or by name.', 'Topic: public-office-private-gain'),
    ('Full wording', 'A claim written out in full, where its short form on a row leaves something out. Hook:, Question:, Ask: and Bottom line: are still read and no longer filed: no page carries a sentence written for it.',
     'Full wording: Members of Congress should be barred from owning individual stocks while in office.'),
    ('Term', 'The word a definition defines, when it is not in the label.', 'Term: Individual stock'),
    ('Kind', 'Any kind of post, by its id, whatever the place. For programs.', 'Kind: link.relevant'),
    ('Own page', 'Printed under a row that is only words, with no page of its own. Leave it as it is.', 'Own page: no'),
]
OUTLINE_MAINTAINER = ('Evidence type', 'Replication count', 'Replication agreement', 'Strength', 'Positivity', 'Load-bearing')
OUTLINE_BRIEF = (
    'You are writing a Reason Outline for the Idea Stock Exchange (' + PUBLIC + '). The site reads it '
    'into its two tables and replies with the post printed back. The language is explained at '
    '' + PUBLIC + 'outline.html.\n'
    'The page to add to: [paste its address here]. Read it as an outline at the same address with .txt in place of .html. Add up to five '
    'lines it does not already have, the strongest ones on whichever side is thinner, and argue each side as its best advocate would.\n'
    '1 Start with frontmatter: \'===\', \'reasons: 1\', \'mode: strict\', \'===\'. Strict mode never guesses, so any mistake comes back as a '
    'stop with its line number.\n'
    '2 Write one block per page. Start it at the left edge with \'Page: [key]: <the page\'s exact words>\' for a page on the site, or '
    '\'Belief: <one sentence>\' for a new belief. Every page\'s key and exact words are in '
    '' + PUBLIC + 'data/pages_index.json, and every topic\'s key and name in '
    '' + PUBLIC + 'data/ise.json. Never retype a claim the site has: name it by [key].\n'
    '3 Every claim is one complete, atomic sentence that could headline its own page. Never write a topic fragment (\'long-term cost\'). '
    'Never join two claims with \'and\'; post them as two lines.\n'
    '4 Indent two spaces per step. One physical line per entry. Never wrap a line, and never use tabs, dots or bullets.\n'
    '5 Start each reason with + or -. Add a label only when the line is not a plain reason, using the labels in '
    '' + PUBLIC + 'data/outline-spec.json or the ids in '
    '' + PUBLIC + 'data/vocab.json (\'- Small sample:\', \'+ Statistics:\', \'- link.does-not-follow:\'). '
    'A label only files the line; it never changes a score.\n'
    '6 To argue a row\'s factors, put a heading under the row: \'Linkage:\' (how strongly does it bear?), \'Importance:\' (how much does it matter? list '
    'the interests with \'At stake: [interest-key]\'), \'Uniqueness vs [other-row-key]:\' (is it a repeat?). Then add + and - lines under the '
    'heading. Leave the heading\'s [key] out unless you are copying a printout, and never name another row\'s factor page.\n'
    '7 Use \'[name]: words\' to make a new page that later lines point back at (\'Repeats [name]:\'). Define a name before you use it.\n'
    '8 Put details on their own lines, two spaces under their entry: Source:, Address:, Checked: (YYYY-MM-DD), Settled by: for predictions, '
    'and Estimate:, Low end:, High end:, Units: and Who: for costs and benefits. Never invent a source, a number, a date, a quotation, a '
    'person or an address. If you lack one, leave the line out, and add \'Needs a source: <what is missing>\' under the claim.\n'
    '9 Never write Evidence type:, Replication count:, Replication agreement:, Strength:, Positivity: or Load-bearing:. Only the maintainer '
    'fills these, and a post\'s values are not applied.\n'
    '10 Never use a long dash or a spaced en dash; write a comma, a colon or parentheses. Put a backslash before any words that start with a '
    'word and a colon, a bracket, a sign or a dot.\n'
    '11 Nothing you leave out is deleted, so send only what you add. To change words already on the site, write \'Correction:\' with the source.\n'
    '12 Return only the outline, in one block, so it can be pasted into the outline form as it is. When the site\'s reply is pasted back to '
    'you, fix every stop it lists and write the whole outline again.')


def outline_files_on(names):
    """Where a label's line files, from the kind it names: the page it lands on, seen from the line it is under, the
    table and the side. Labels shown together that share a page and a table differ only in the side their words
    decide; labels that do not are each said in turn."""
    import outline_names as N
    recs = [N.LABELS[N.fold(n)] for n in names]
    if all(r.request for r in recs): return 'no row: a request for the maintainer, in the pull request, or on the issue when the post adds no row'
    places = list(dict.fromkeys((r.target, r.section) for r in recs))
    if len(places) > 1: return '; '.join(outline_files_on((r.name,)) for r in recs)
    sides = list(dict.fromkeys(r.side for r in recs))
    side = OUTLINE_SIDE[sides[0]] if len(sides) == 1 else (', stronger or weaker by the label' if 'extreme' in sides else ', for or against by the label')
    return f'{OUTLINE_WHERE[recs[0].target]}: {VOCAB_TABLE.get(recs[0].section, recs[0].section)}{side}'


def render_outline(c, title):
    """The Reason Outline explained to a reader: what it is, an example and its reply, the marks and labels used most,
    the details, how to name a claim already here, how to post one, how it relates to Argdown, the brief for an AI
    assistant, and what a program needs."""
    import vocab as V
    o = [root_head('Reason Outline', [('Home', 'index.html'), ('What a post can be', 'vocab.html'), ('Reason Outline', '')], main_class='index')]
    o.append('<p class="kind">Idea Stock Exchange</p><h1>Reason Outline</h1>')
    o.append(f'<p class="lede">{OUTLINE_PARAGRAPH.format(form=esc(outline_form_url()))}</p>')
    parts = (('example', 'An example'), ('marks', 'Marks and labels'), ('details', 'Details'), ('naming', 'Naming a claim already here'),
             ('post', 'Posting one'), ('reply', 'The reply'), ('argdown', 'Argdown'), ('ameliorate', 'Ameliorate'), ('ai', 'Asking an AI to write one'),
             ('programs', 'For programs'))
    o.append('<p>' + ' · '.join(f'<a href="#{a}">{esc(t)}</a>' for a, t in parts) + '</p>')
    there = f'<a href="p/{c.href(c.tabs[OUTLINE_EXAMPLE_PAGE])}">a page already on the site</a>' if OUTLINE_EXAMPLE_PAGE in c.tabs else 'a page already on the site'
    o.append(f'<section id="example"><h2><span>An example</span></h2><p>Three lines added to {there}: two under one of its reasons, '
             'and a new finding. What each line does is said under it.</p>')
    o.append(f'<pre class="outline" tabindex="0">{esc(OUTLINE_EXAMPLE)}</pre><ol class="steps">'
             + ''.join(f'<li><code>{esc(w)}</code> {m}</li>' for w, m in OUTLINE_STEPS) + '</ol></section>')
    o.append('<section id="marks"><h2><span>The marks and labels used most</span></h2><p>A line starts with a sign, a label, or '
             'both. The page above a line is the page it is pushed in under: the block&apos;s page for a line one step in, a reason&apos;s own '
             'page for a line under that reason, and the heading&apos;s page for a line under Linkage:, Importance: or Uniqueness vs. Those three '
             'headings take reasons, and Importance: the interests at stake; a finding, a prediction, a work or a cost goes under the reason it backs. A line '
             'pushed in with no sign, label or detail name is read as the rest of the line above it, for a box that breaks long lines; under a '
             'line that ends its sentence, or that names a page and has no words, it stops the post instead, so a reason typed without its + or '
             '- is never joined to the claim above it. A label '
             'only says where the line is filed; it never changes a score. A label is read in any letter case, and every kind on '
             '<a href="vocab.html">what a post can be</a> can be named, by its label or by its id and a colon, but two that '
             'are lines of their own: a vote, written <code>Vote:</code>, and a new belief, written <code>Belief:</code>.</p>')
    rows = list(OUTLINE_MARKS) + [(w, m.format(fallacies=len(V.FALLACIES), schemes=len(V.SCHEMES)), outline_files_on(names))
                                  for names, w, m in OUTLINE_LABELS] + list(OUTLINE_MARKS_AFTER)
    o.append('<table class="plain outline-marks"><thead><tr><th>You write</th><th>It means</th><th>It is filed on</th></tr></thead><tbody>'
             + ''.join(f'<tr><td class="t"><code>{esc(w)}</code></td><td class="u">{m}</td><td class="u">{f}</td></tr>' for w, m, f in rows)
             + '</tbody></table></section>')
    o.append('<section id="details"><h2><span>Details</span></h2><p>A detail goes on a line of its own, pushed in two spaces under '
             'the line it describes, as a name, a colon and its value. A name that is close to one of these and is not one stops the post and '
             'suggests the names it is near.</p>')
    o.append('<table class="plain"><thead><tr><th>Detail</th><th>What it holds</th><th>For example</th></tr></thead><tbody>'
             + ''.join(f'<tr><td class="t"><code>{esc(n)}:</code></td><td class="u">{esc(m)}</td><td class="u"><code>{esc(x)}</code></td></tr>'
                       for n, m, x in OUTLINE_DETAILS) + '</tbody></table>')
    o.append('<p>Never write ' + ', '.join(f'<code>{esc(n)}:</code>' for n in OUTLINE_MAINTAINER[:-1])
             + f' or <code>{esc(OUTLINE_MAINTAINER[-1])}:</code>. Only the maintainer fills these, because they set where a page&apos;s score '
             'starts or what it reads; a post that carries one gets a request, not a change.</p></section>')
    o.append('<section id="naming"><h2><span>Naming a claim already here</span></h2><p>A claim the site already has is named, '
             'not typed again, in one of three ways:</p><ul class="links">'
             '<li><code>[key]</code>: its key in square brackets, the last part of its address before .html, such as '
             '<code>[members-regularly-trade-industries]</code>. Spaces and underscores in the brackets are read as hyphens. Every page&apos;s '
             'key and exact words are in <a href="data/pages_index.json">the list of every page</a> (works and the pages that argue a row '
             'included), and every topic&apos;s key and name are in <a href="data/ise.json">the tables as data</a>.</li>'
             '<li>Its address, pasted from the browser, with or without https:// and www.</li>'
             '<li>A name given to a new line earlier in the same post: <code>[picks]: Senators&apos; stock picks beat the market in the 1990s.</code> '
             'makes a new page, and a later <code>Repeats [picks]:</code> points back at it. The reply says which key the name became.</li></ul>'
             '<p>Words typed after a [key] are compared with the page&apos;s words, and a difference becomes a correction request '
             'for the maintainer, never an edit. A line typed without a key is checked against every claim on the site first: one that says the '
             'same thing names that page and counts as your vote to agree with it, and one that only reads close is listed in the reply as a near '
             'match and gets a page of its own. A [key] written alone that names no page stops the post and lists the nearest keys, so a slip of '
             'the keyboard there never makes a new page. Written with words after it, as in <code>[picks]: words</code>, a name that is no key '
             'makes a new page, and the reply says so when the name is a letter or two from a key on the site.</p></section>')
    o.append(f'<section id="post"><h2><span>Posting one</span></h2><ol class="steps">'
             f'<li>Open the page you are adding to and follow its <em>{OUTLINE_LINK}</em> link, or start a new belief with Belief:.</li>'
             '<li>Copy it and add your lines, each pushed in under the line it is about. You can also send only the Page: line and your own '
             'lines: nothing you leave out is deleted. A printout starts with a few lines between two <code>===</code> lines that say which '
             'page it was printed from, when, and how much of it; leave them as they are, or take them out with the rest of what you do not '
             'send.</li>'
             f'<li>Paste it into the <a href="{esc(outline_form_url())}" rel="nofollow">outline form</a> on GitHub and submit it. You need a free '
             f'account (<a href="{SIGNUP}" rel="nofollow">sign up</a>).</li>'
             '<li>Read the reply, which comes as a comment on your issue a few minutes later. If it lists a stop, edit the issue to fix it and '
             'save, and the outline is read again. Otherwise a pull request carries your rows until the maintainer merges it, and any votes in '
             'it count at once, except a vote on a page the post itself adds, which counts once that page is merged.</li></ol>'
             '<p>An outline can also ride inside other text, such as an email or a document: put it between a line '
             '<code>```reasons</code> and a line <code>```</code>, and only the lines between them are read. Quoted mail (lines starting with '
             '&gt;) and a signature after a line <code>--</code> are left out.</p></section>')
    o.append('<section id="reply"><h2><span>The reply</span></h2><p>The reply prints your post back as it was filed, each new page '
             'under its real key, and under each line a note starting with // that says what became of it. Notes are never read, so the reply is '
             'itself an outline you can edit and send again. Its first line says what was filed, or that nothing was and why: a single stop and '
             'nothing in the post is filed. This is the reply to the example above:</p>')
    o.append(f'<pre class="outline" tabindex="0">{esc(OUTLINE_REPLY)}</pre>')
    notes = ('// new page [key] (claim)', '// new row on [page] in Reasons to agree', '// already on the page: nothing added',
             '// matched [key] (0.89): counted as your vote to agree', '// near: [key] 0.52',
             '// opened [key], the linkage page of this row',
             '// notice: ...', '// stop: ...', '// not read: ...')
    o.append('<p>The notes you will see: ' + ', '.join(f'<code>{esc(x)}</code>' for x in notes) + '. A near match is a claim '
             'that reads close, listed so the maintainer can decide whether yours is the same; a line that is not read is one that was not part '
             'of the outline, such as a greeting.</p></section>')
    o.append('<section id="argdown"><h2><span>Argdown</span></h2><p>Reason Outline is built on <a href="https://argdown.org/">Argdown</a>, '
             'a plain-text language for maps of arguments by Christian Voigt.</p><ul class="links">'
             '<li>+ and - under a line, with indentation, mean what they mean in Argdown: the line pushed in supports, or attacks, the line '
             'above it. Argdown&apos;s spelled-out <code>&lt;+</code>, <code>&lt;-</code> and <code>&lt;_</code> are read the same, and so is its '
             'mention <code>@[name]</code>.</li>'
             '<li><code>[name]: words</code> makes a statement and <code>[name]</code> refers to it, as in Argdown, and <code>===</code> '
             'frontmatter, whole-line // notes and a backslash escape are Argdown&apos;s too. An outline that uses only these is an Argdown '
             'document, and Argdown&apos;s tools draw the same tree. Leave an empty line after the closing <code>===</code>: Argdown '
             'needs one, and here it changes nothing.</li>'
             '<li>What does not carry over: Argdown reads a label, a detail or a heading as part of a statement&apos;s words, and stops at one that '
             'stands in front of a <code>[key]</code>. The first line of every printout is one, so Argdown&apos;s tools do not open a '
             'printout. Argdown&apos;s <code>_</code>, which attacks a step of reasoning, is read here and never '
             'printed, because here it argues the row&apos;s linkage page, which a printout writes as a Linkage: list. Argdown&apos;s braces, '
             '#tags, block comments and argument names are only words here. And where Argdown merges every <code>[same title]</code> into one '
             'statement with several wordings, here a different wording under a key on the site is a correction request.</li>'
             '<li>Each belief is also written in Argdown and nothing else, at <code>argdown/&lt;key&gt;.argdown</code>, with its reasons and '
             'findings and none of an outline&apos;s own labels. Argdown&apos;s tools open that file as it stands.</li></ul></section>')
    o.append('<section id="ameliorate"><h2><span>Ameliorate</span></h2><p>A decision you worked out in <a href="https://ameliorate.app/">Ameliorate</a> '
             'can come in as an outline. There, choose More, Topic, Download, then choose the file here. It is read in your browser and '
             'sent nowhere; you word the lines and post them yourself. Bring only a topic you wrote.</p>'
             '<noscript><p>Reading the file needs scripts turned on.</p></noscript>'
             '<div id="bring" class="bring" hidden><p><label>The downloaded topic <input type="file" accept=".json,application/json"></label></p>'
             '<p role="status"></p>'
             '<div class="after" hidden><textarea class="share" rows="6" spellcheck="true" aria-label="The topic as a Reason Outline, to edit and copy"></textarea>'
             f'<p><button type="button">Copy the outline</button> {github_link([("template", "outline.yml")], "Open the outline form", LEAVES)}</p></div></div>'
             '<ul class="links"><li>A solution becomes a belief. A benefit it causes becomes a benefit and a detriment a cost; an obstacle '
             'stays an obstacle and a mitigation becomes a compromise.</li>'
             '<li>What supports or critiques a box becomes a reason to agree or disagree with that box&apos;s claim. What supports or critiques the '
             'line drawn to a box becomes a reason on its linkage page.</li>'
             '<li>A fact there has no side, so it waits behind two slashes for you to choose one. Notes, and anything a belief page has no '
             'place for, are written the same way and not filed.</li>'
             '<li>Every belief here is also a topic file, linked at the foot of its page. Work on it in Ameliorate and bring it back: only what '
             'you added comes in, each line on the page it was added to, and a claim you reworded comes in as a correction. A box you deleted there '
             'stays here. The last line of a box&apos;s notes ties it to its page, so keep that line.</li></ul></section>')
    o.append('<section id="ai"><h2><span>Asking an AI to write one</span></h2><p>Any AI assistant can write an outline. Paste this '
             'to it with the address of the page you want it to add to, read what it returns, and paste the outline into the outline form. You '
             'are the one posting it, so check each line first.</p>')
    o.append(f'<pre class="brief">{esc(OUTLINE_BRIEF)}</pre>')
    o.append('<p class="fine">What an assistant writes goes through the same checks as anything a person types: a claim already here becomes a '
             'vote for it, and nothing is published until a person merges it.</p></section>')
    o.append('<section id="programs"><h2><span>For programs</span></h2><p>A program writes strict outlines: frontmatter that says '
             '<code>mode: strict</code>, two spaces a step, and every name exact, so a mistake is a stop and never a guess. Every name the '
             'language reads (each label with the kind it names and where it files, the sign words, the headings and the details) is in '
             '<a href="data/outline-spec.json">data/outline-spec.json</a>, and the kinds themselves in <a href="data/vocab.json">data/vocab.json</a>. '
             'A kind can be written by its id and a colon (<code>link.irrelevant:</code>), and a place by <code>In &lt;table&gt; &lt;side&gt;:</code> '
             'with a table&apos;s name from the two tables (<code>In evidence agree:</code>). Every page is printed as an outline at '
             '<code>p/&lt;key&gt;.txt</code>, and every topic at <code>t/&lt;key&gt;.txt</code>; a printout read back matches every one of '
             'its lines to the row it was printed from, so it adds nothing.</p></section>')
    o.append(stamp(c) + '<script src="bring.js" defer></script>' + FOOT)
    return ''.join(o)


def outline_spec(rev=None):
    """The closed lists of the Reason Outline (outline_names) as data, so a program can read and write the language
    without this repository: every label with the kind of post it names and where it files, the sign words, the
    factor headings, the detail names, the votes, and every stop and notice the reader and the filer give."""
    import outline_names as N, outline_read as R, outline_file as F
    return {
        'name': 'Reason Outline', 'version': N.VERSION, 'built_from': rev, 'explained_at': PUBLIC + 'outline.html',
        'how_to_read': {
            'folding': 'A name matches any text that folds to the same string: lower case, apostrophes removed, hyphens and underscores '
                       'read as spaces, every run of spaces one space. A name in brackets is a key: lower case, each run of spaces and '
                       'underscores one hyphen. Names are kept without their colon.',
            'labels': 'id is the kind of post the label names (vocab.json), or null for a label that names only a place; ids is every kind '
                      'it can name (Prediction names one of two by the sign). section and side are where it files: side is agree or '
                      'disagree when the label decides it, extreme or moderate for a stronger or weaker version, xy when its brackets '
                      'decide, either when the sign or a for or against after the label decides, empty for none. target is the page it '
                      'files on, seen from the line it is under: page, the page above; claim, the row\'s own page; link, imp, uniq and '
                      'equiv, the row\'s linkage, importance, uniqueness or equivalence page. takes_ref: it names another row, as in '
                      'Repeats [other]. detail: what its brackets or the words after it hold (term, kind, category, xy). request: it makes '
                      'no row, only a request. topic: a cell of a topic page. canonical: the label a printout writes for its kind. also: other names '
                      'read as the same label.',
            'ids': 'Every kind of post in vocab.json but house.vote and house.new-belief is also a label, written as its id and a colon '
                   '(link.irrelevant:), matched exactly. Those two are lines of their own, written Vote: and Belief:.',
            'places': 'In <section> [<side>] [(<category>)]: names a place, not a kind, with a section from sections and a side from '
                      'side_words. It stores no tag.',
            'headings': 'cell is the row cell the heading\'s page fills (Linkage under an At stake row fills bearing), kind the kind of page '
                        'it opens, target the kinds that file on that page, sections the rows it may sit under.',
            'fields': 'store is edge (an edges column), extra (a name in the row\'s extra cell), row (Own page) or page (a pages column, or a '
                      'topics column on a topic). sections are the rows a row field applies to, kinds the pages a page field applies to. '
                      'use is set (a new line\'s value is stored), request (only the maintainer fills it, so a post\'s value becomes a '
                      'request) or compare (intake writes it; it is compared and never applied). ref: the value names a page, as [key].',
            'codes': 'An E- code is a stop, and one stop files nothing; an N- code is a notice that travels with the rows.',
            'frontmatter': 'Optional lines between two === lines at the top of a post, each name: value. reasons: the version of the '
                           'language, 1. mode: loose or strict. A printout adds from: (the key of the page it was printed from; on that page a '
                           'line edited by a letter or two is still matched to its stored row, as a correction), printed: (the revision\'s time '
                           'in UTC, YYYY-MM-DDTHH:MMZ, left out when the build had no revision), depth: (how many levels below the page were '
                           'printed) and cells: (words, what a person gets, or all). Any other name gets a notice.',
        },
        'signs': {'+': 'agree', '-': 'disagree', '_': 'does not bear on it (read, never printed)', '<+': 'agree', '<-': 'disagree',
                  '<_': 'does not bear on it (read, never printed)'},
        'words': list(N.WORDS),
        'sign_words': [{'name': N.NAMES[f][0], 'side': s} for f, s in N.SIGNWORDS.items()],
        'votes': [{'name': k, 'vote': v.vote, 'on_row': v.on_row} for k, v in N.VOTES.items()],
        'headings': [dict(h._asdict(), sections=list(h.sections), also=[a for a, n in N.HEAD_ALSO.items() if n == h.name])
                     for f, h in N.HEADS.items() if f == N.fold(h.name)],
        'labels': [dict(r._asdict(), ids=list(r.ids), also=[a for a, n in N.LABEL_ALSO.items() if n == r.name]) for f, r in N.LABELS.items() if f == N.fold(r.name)],
        'fields': [dict(f._asdict(), sections=list(f.sections), kinds=list(f.kinds)) for f in N.FIELDS.values()],
        'sections': {'page': list(N.PAGE_SECTIONS), 'topic': list(N.TOPIC_SECTIONS), 'words_only': list(N.WORDS_ONLY)},
        'side_words': list(N.SIDE_WORDS), 'work_types': list(N.WORK_TYPES),
        'frontmatter': list(N.FRONTMATTER), 'modes': list(N.MODES), 'cells': list(N.CELLS),
        'codes': {**R.CODES, **F.CODES},
        'brief': OUTLINE_BRIEF,
    }


def render_contributors(c, title):
    """Everybody who takes part, the maintainer first, each linked to their page, with what they added counted by
    what it is: beliefs worked on, reasons, findings, everything else, and votes; a hundred people to a file."""
    people = list(getattr(c, 'people', []))
    pages = one_list('contributors', 'Contributors', 'the maintainer first', people)
    about = about_foot([
        ('Beliefs worked on', 'How many beliefs a person has started or added to.'),
        ('Beliefs started', 'How many beliefs they proposed.'),
        ('Reasons', 'Arguments for or against a claim.'),
        ('Evidence', 'Findings with a source.'),
        ('Other additions', 'Everything else a page takes, such as predictions, costs and benefits, interests and definitions.'),
        ('No effect on a score', 'Who added something never changes its score. Each person has a page listing what they added.')],
        [('vocab.html', 'What a post can be')])
    def section(pg, i):
        o = ['<section>', pager(pages, i),
             '<table class="plain"><thead><tr><th>Who</th><th>Role</th><th>Beliefs worked on</th><th>Beliefs started</th><th>Reasons</th><th>Evidence</th>'
             '<th>Other additions</th><th>Up votes</th><th>Down votes</th></tr></thead><tbody>']
        for k in pg['rows']:
            vs = [v.get('vote') for v in c.voted.get(k, [])]
            role = 'Maintainer' if k == c.maintainer else (c.users.get(k, {}).get('role') or 'Contributor')
            n = added_counts(c, k)
            o.append(f'<tr><td class="t"><a href="u/{user_slug(k)}.html">{esc(person_name(c, k))}</a></td><td class="u">{esc(role)}</td>'
                     f'<td>{n["Beliefs"]:,}</td><td>{n["Started"]:,}</td><td>{n["Reasons"]:,}</td><td>{n["Evidence"]:,}</td><td>{n["Other"]:,}</td>'
                     f'<td>{vs.count("agree"):,}</td><td>{vs.count("disagree"):,}</td></tr>')
        if not people: o.append('<tr><td colspan="9" class="empty">Nobody yet.</td></tr>')
        o.append('</tbody></table>' + pager(pages, i, 'Pages of this list, at its foot'))
        if getattr(c, 'maintainer', None):
            o.append('<p class="tot">Anything that carries no other contributor&rsquo;s name was entered by the maintainer, so it is counted on their line.</p>')
        return ''.join(o) + '</section>'
    return list_files(c, pages, 'Contributors', 'Contributors',
                      deck('Everyone who has started a belief, added to one or cast a vote here, and whoever maintains the site.'), section, about)

def credit(c, up=''):
    """Who built and maintains the site, linked to their page. Nothing when no maintainer is named."""
    m = getattr(c, 'maintainer', None)
    if not m: return ''
    name = c.users[m].get('name') or '@' + m
    return f'<p class="consts">Built and maintained by <a href="{up}u/{user_slug(m)}.html">{esc(name)}</a>.</p>'

def help_line(up=''):
    """The way to the questions page and the map of the site, at the foot of every page."""
    return (f'<p class="help"><a href="{up}about.html#faq">Questions and answers</a> · '
            f'<a href="{up}about.html#map">Where everything is</a></p>')

def stamp(c, up='', help=True):
    return (help_line(up) if help else '') + _stamp(c) + credit(c, up)

def _stamp(c):
    p = c.prov
    if not p.get('rev'):
        return ('<p class="consts">Built from an unidentified revision: this copy is not a git checkout, so the '
                'build cannot be tied to a state of the content and the numbers on it cannot be reproduced from '
                'one.</p>')
    # A dirty build cannot promise what a clean one can: the revision it names is not what it was built from.
    # the same words as the citation on a belief page ("revision X of DATE"), so one thing has one name
    tail = (' with changes not yet saved to it, so the scores above may differ from what that revision gives.' if p['dirty'] else
            '. Every score above is worked out from the site&rsquo;s tables as they stood in that revision, so anyone who '
            'downloads it gets the same scores.') + (' Anything marked typed was entered by hand, not worked out by the site; a typed '
                                                    'figure comes from the source named beside it.')
    return (f'<p class="consts">Built from revision <code>{esc(p["rev"])}</code>'
            + (f' of {esc(p["date"])}' if p['date'] else '') + tail + '</p>')


# ------------------------------------------------------------------------------------------------ what every page shares
def tips():
    """Every hover text that is word for word the same wherever it appears, by the short code a page names it with. The
    texts were 22 MB of the site, one copy for every number on every row; page.js holds each once."""
    global _TIPS
    if _TIPS is None:
        out = {w[0]: t for w, t in COUNT_TIPS.items()}
        out['R'] = TOTAL_TIP
        # a linkage page asks a question, and its hover texts say so; one that reads the same there keeps its code
        out.update({k + 'q': on_question(t) for k, t in list(out.items()) if on_question(t) != t})
        out.update({'0T': NO_PAGE['truth'], '0Tr': NO_PAGE['truth'] + ', which contributes 0', '0A': NO_PAGE['argument'], '0L': NO_PAGE['linkage'],
                    '0I': NO_PAGE['importance'], '0U': NO_PAGE['uniqueness'], '0F': NO_FACTOR_PAGE, '0C': 'Unargued: no page yet',
                    'E': EVS_TITLE, 'Rr': ROW_TOTAL_TIP, 'Rw': WORK_TOTAL_TIP, 'Lw': WORK_LINK_TIP, 'Ri': INTEREST_TOTAL_TIP,
                    'Rg': GROUP_TOTAL_TIP, 'Vg': VALIDITY_TIP, 'Dg': DRIVES_GROUP_TIP, 'Ds': DRIVES_SHARED_TIP,
                    'Hl': HELPING_TIP, 'Hn': NEEDED_TIP, 'Sa': SIMILAR_TIP, 'Ba': BETTER_TIP, 'Bt': BETTER_THERE_TIP})
        out.update({f'i{i}': t for i, t in enumerate(GUIDE.INTEREST_COLUMNS.values())})
        out.update({f's{i}': t for i, t in enumerate(GUIDE.SWEEP_COLUMNS.values())})
        out.update({f'v{i}': t for i, t in enumerate(GUIDE.VERDICTS.values())})
        out.update({f'c{i}': t for i, (_, t) in enumerate(CONS.TESTS.values())})
        _TIPS = out
    return _TIPS
_TIPS = None

def tip_attr(text):
    """A hover text on an element: its code when every page shares it (page.js puts the words back), and the words
    themselves when it says something of this one place."""
    global _TIP_CODES
    if _TIP_CODES is None: _TIP_CODES = {t: k for k, t in reversed(list(tips().items()))}
    code = _TIP_CODES.get(text)
    return f' data-t="{code}"' if code else f' title="{esc(text)}"'
_TIP_CODES = None

def page_js():
    """page.js with the shared hover texts and the address of Polymarket's card filled in, from the constants the pages
    and the guide are written from."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'page.js'), encoding='utf-8') as fh: js = fh.read()
    shared = dict(tips(), weak=WEAK_TIP, vote=VOTE_GO, engine=GUIDE.ENGINE_LINES)
    hole = '{/*TIPS*/}'
    if js.count(hole) != 1: raise ValueError('page.js has no one place for the shared hover texts')
    if js.count("'/*CARD*/'") != 1: raise ValueError('page.js has no one place for the address of the card')
    js = js.replace("'/*CARD*/'", json.dumps(EXCH.CARD))
    # '<' as its escape, so the file can be written inside a page (make_artifact.py) whatever a text holds
    return js.replace(hole, json.dumps(shared, ensure_ascii=False, indent=1).replace('<', '\\u003c'))


def build(entry, outdir, name='Government ethics', title='Idea Stock Exchange', gate=False, advertise=False, signin=None):
    """Render the site: every belief in the tables, however far along, because an argument somebody started is
    never thrown away. A belief that meets publish.CORE_BAR is complete and comes first in every ranking; the
    rest are drafts, marked as such, each saying what it still needs, and listed in data/drafts.json. With
    gate, only the complete beliefs and the pages beneath them are written (the --complete-only build).

    With advertise, the advertising the owner's file names is added to the finished pages. Only the build that
    publishes asks for it (the command line, below). Every test but test_ads.py builds without it, so a sponsor's words are
    on no page another test reads: the tests that hold the site's own wording would otherwise read an advertiser's sentence as
    the site's and stop a publish over a word no rule forbids an advertiser.

    With signin (signin.py's reading of signin.csv, once it names a project), readers can sign in: pages say so,
    account.js and the account page are written, and the public votes the accounts held at the last nightly count are
    added to the count beside each thumb. Without it the site has no accounts and no page mentions one."""
    global ACCT
    ACCT = dict(signin) if SIGNIN.on(signin) else dict(SIGNIN.OFF)
    source, drafts = (PUBLISH.staged(entry) if gate else (entry, None))
    if drafts is not None and not any(not m for m in drafts.values()):
        raise SystemExit('No belief meets the publish bar (publish.CORE_BAR), so there is nothing to publish. '
                         'The site already live is left as it is; build without --complete-only to see every draft.')
    c = Corpus(source, name)
    if drafts is None: drafts = {c.key[b]: PUBLISH.missing(c.specs[b]) for b in c.beliefs}
    c.drafts = drafts
    c.prov = provenance(entry)
    content = entry if os.path.isdir(entry) else os.path.join(os.path.dirname(os.path.abspath(entry)), 'content')
    c.votes, c.vote_latest, c.vote_rows, c.relevance = read_votes(content, detail=True) if os.path.isdir(content) else ({}, {}, [], {})
    # the public votes readers' accounts held at the last nightly count join the ones recorded through GitHub. A count
    # is all the repository has of them: no name, and no vote its reader keeps private (signin.py)
    if SIGNIN.on(ACCT):
        c.votes, c.relevance, c.vote_latest, c.vote_github = SIGNIN.merged(c.votes, c.relevance, c.vote_latest, SIGNIN.read_counts(content) if os.path.isdir(content) else [], set(c.tabs))
    # play money staked on a page: shown on the investing and betting views, and read by no score (market.py)
    c.stakes = MARKET.read(content)
    c.marks = MARKET.read_marks(content)
    # what a change in how Scores are counted did to a belief, a war or a pool, which a war, a pool and a game leave out (recount.py)
    c.recounts = RECOUNT.read(content)
    # how each belief and claim page's Score has moved: shown on the page and in the files a game reads, and read by no score (history.py)
    c.history, c.history_days = HISTORY.read(content), HISTORY.read_days(content)
    # markets on Kalshi and Polymarket that somebody linked to a page: shown beside it, and read by no score (exchanges.py)
    c.markets = EXCH.read(content)
    # the issues the exchanges take the most bets on, and the page here that argues what should happen; read by no score (issues.py)
    c.issues = ISSUES.ranked(ISSUES.read(content))
    lost = [x['page'] for x in c.issues if x['page'] not in c.tabs]
    if lost: raise ValueError('issues.csv names a page the tables do not have: ' + ', '.join(lost))
    # the same claim on another argument site, or where a page's words were brought in from: a link beside the page's
    # numbers, and read by no score (elsewhere.py)
    c.elsewhere = ELSE.read(content)
    # wars of ideas: a belief, a start day and the Score it had then; shown on their own pages and read by no score (wars.py). One
    # over a page that has been folded into another names that one, and one over a page this build holds back is left out with it
    c.wars, c.moved = WARS.read(content), IT.read_moved(content)
    c.held_back = {d['key'] for d in read_source(entry)[0]} - set(c.tabs) if gate else set()
    load_people(c, content)
    if os.path.isdir(outdir): shutil.rmtree(outdir)
    os.makedirs(os.path.join(outdir, 'p')); os.makedirs(os.path.join(outdir, 'data'))
    index = []
    for pid in c.specs:
        h = collapse_tables(finish(render_belief(c, pid) if c.kind(pid) in ('belief', 'claim') else render_special(c, pid)))
        with open(os.path.join(outdir, 'p', c.href(pid)), 'w') as fh: fh.write(h)
        j = page_json(c, pid)
        j['built_from'] = c.prov.get('rev')
        with open(os.path.join(outdir, 'p', c.key[pid] + '.json'), 'w') as fh:
            json.dump(j, fh, indent=1, ensure_ascii=False)
        index.append({'key': c.key[pid], 'id': pid, 'kind': c.kind(pid), 'text': c.text(pid), 'standalone': c.standalone(pid),
                      'truth': j['truth'], 'confidence': j['confidence'],
                      'page': 'p/' + c.href(pid), 'json': 'p/' + c.key[pid] + '.json'})
        if c.kind(pid) == 'belief' and not c.complete(pid): index[-1]['draft'] = True
    with open(os.path.join(outdir, 'index.html'), 'w') as fh: fh.write(finish(render_index(c, title)))
    # the Scores list is one file for every hundred pages, and the words its search box reads are beside the other data
    scores = scores_pages(c)
    for name, page in render_scores(c, title, scores).items():
        with open(os.path.join(outdir, name), 'w') as fh: fh.write(finish(page))
    with open(os.path.join(outdir, 'data', 'scores_index.json'), 'w', encoding='utf-8') as fh:
        json.dump(scores_index(c, scores), fh, ensure_ascii=False, separators=(',', ':'))
    # a cut list (chain) returns {file: page}, every other list page its one page
    for name, fn in (('costs', render_costs), ('invest', render_invest), ('bets', render_bets), ('should', render_should), ('resolve', render_resolve), ('motives', render_motives), ('gain', render_gain), ('factors', render_factors),
                     ('best', render_best), ('contested', render_contested), ('moved', render_moved), ('relied', render_relied), ('short', render_short), ('hardest', render_hardest), ('clash', render_clash), ('onesided', render_onesided), ('next', render_next), ('predictions', render_predictions), ('compare', render_compare), ('interests', render_interests), ('groups', render_groups), ('conflicts', render_conflicts), ('media', render_media_index), ('topics', render_topics_index), ('lists', render_lists), ('about', render_about), ('reading', render_reading), ('tasks', render_tasks), ('questions', render_questions), ('similar', render_similar), ('builders', render_builders), ('goals', render_goals), ('forecast', render_forecast), ('algorithms', render_algorithms), ('privacy', render_privacy)):
        made = fn(c, title)
        for fname, page in (made.items() if isinstance(made, dict) else [(name + '.html', made)]):
            with open(os.path.join(outdir, fname), 'w') as fh: fh.write(finish(page))
    os.makedirs(os.path.join(outdir, 'u'))
    for login in getattr(c, 'people', []):
        with open(os.path.join(outdir, 'u', user_slug(login) + '.html'), 'w') as fh: fh.write(finish(render_user(c, login, title)))
        for fname, page in render_user_lists(c, login).items():
            with open(os.path.join(outdir, 'u', fname), 'w') as fh: fh.write(finish(page))
    for fname, page in render_contributors(c, title).items():
        with open(os.path.join(outdir, fname), 'w') as fh: fh.write(finish(page))
    with open(os.path.join(outdir, 'grouping.html'), 'w') as fh: fh.write(finish(render_grouping(c, title)))
    with open(os.path.join(outdir, 'vocab.html'), 'w') as fh: fh.write(finish(render_vocab(c, title)))
    with open(os.path.join(outdir, 'respond.html'), 'w') as fh: fh.write(finish(render_respond(c, title)))
    for what in LISTING_PAGE: _write(os.path.join(outdir, LISTING_PAGE[what]), finish(render_listing(c, what)))
    with open(os.path.join(outdir, 'types.html'), 'w') as fh: fh.write(finish(render_types(c, title)))
    with open(os.path.join(outdir, 'outline.html'), 'w') as fh: fh.write(finish(render_outline(c, title)))
    os.makedirs(os.path.join(outdir, 't'))
    for tkey in c.topics:
        with open(os.path.join(outdir, 't', c.topic_href(tkey)), 'w') as fh: fh.write(collapse_tables(finish(render_topic(c, tkey, title))))
    # one page per group of people with a stake; its tables of needs are not folded, because a reader re-ranks them
    os.makedirs(os.path.join(outdir, 'g'))
    for gkey in c.groups:
        _write(os.path.join(outdir, 'g', group_href(gkey)), finish(render_group(c, gkey, title)))
    # every page and topic as a Reason Outline beside its page, printed from the full tables intake files against, so a
    # printout sent back reads to exactly the rows it came from, even from the complete-only build
    import intake as K, outline_print as OP
    tables = K.Tables(entry, rows=c.rows if source == entry else (*read_source(entry), read_topics(entry)))
    # the revision's time in UTC, not the clock, so two builds of the same tables write the same bytes (test_invariants);
    # a build with no revision prints no printed: line rather than the minute it ran
    now = (getattr(c, 'prov', None) or {}).get('time') or ''
    for pid in c.specs: _write(os.path.join(outdir, 'p', c.key[pid] + '.txt'), OP.print_page(tables, c.key[pid], 1, 'words', now))
    for tkey in c.topics: _write(os.path.join(outdir, 't', tkey + '.txt'), OP.print_page(tables, tkey, 1, 'words', now))
    with open(os.path.join(outdir, 'method.html'), 'w') as fh:
        c.steady = any(ready_of(c, p)[0] for p in c.beliefs)
        fh.write(finish(method.render(c, Html(c, 'p/'), esc, f2, pct, CONST, CONST_MEANING, WIKI, page_script(), help_line())))
    _write(os.path.join(outdir, 'ise.css'), CSS + ADS.CSS + (SIGNIN.CSS if SIGNIN.on(ACCT) else ''))
    _write(os.path.join(outdir, 'page.js'), page_js())
    _write(os.path.join(outdir, '.nojekyll'), '')
    # taking part: the duplicate check on the page reads every claim in the FULL tables, drafts included,
    # and the script that runs it is copied beside the pages
    with open(os.path.join(outdir, 'data', 'claims_index.json'), 'w', encoding='utf-8') as fh:
        json.dump(claims_index(c, entry), fh, indent=1, ensure_ascii=False)
    # every form an Add link opens, once: a page carries the link, and the script builds the form from this file
    _write(os.path.join(outdir, 'data', 'forms.html'), forms_fragment())
    import vocab as V
    with open(os.path.join(outdir, 'data', 'vocab.json'), 'w', encoding='utf-8') as fh:
        json.dump(V.as_json(c.prov.get('rev')), fh, indent=1, ensure_ascii=False)
    with open(os.path.join(outdir, 'data', 'claim_types.json'), 'w', encoding='utf-8') as fh:
        json.dump(CT.as_json(c.prov.get('rev')), fh, indent=1, ensure_ascii=False)
    with open(os.path.join(outdir, 'data', 'ise-context.jsonld'), 'w', encoding='utf-8') as fh:
        json.dump({'@context': V.CONTEXT}, fh, indent=1, ensure_ascii=False)
    with open(os.path.join(outdir, 'data', 'outline-spec.json'), 'w', encoding='utf-8') as fh:
        json.dump(outline_spec(c.prov.get('rev')), fh, indent=1, ensure_ascii=False)
    # the play-money ledger as it was read, so the investing and betting pages can be recomputed from it
    MARKET.write(os.path.join(outdir, 'data'), c.stakes)
    # or a table with nothing in it yet, because a question about a Score names it as where it settles (issues.py)
    if os.path.exists(MARKET.marks_path(content)): shutil.copy(MARKET.marks_path(content), MARKET.marks_path(os.path.join(outdir, 'data')))
    elif c.issues: MARKET.write_marks(os.path.join(outdir, 'data'), {}, {})
    # what each change in how Scores are counted did, or a table with nothing in it yet, because the method page links it
    RECOUNT.write(os.path.join(outdir, 'data'), c.recounts)
    shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), SIM.KEPT), os.path.join(outdir, 'data', SIM.KEPT))
    # the record of past Scores, or a table with nothing in it yet, because the guide links it
    HISTORY.write(os.path.join(outdir, 'data'), [], [])
    for f in (HISTORY.FILE, HISTORY.DAYS):
        if os.path.exists(os.path.join(content, f)): shutil.copy(os.path.join(content, f), os.path.join(outdir, 'data', f))
    # every dated prediction worded as a market question, and the outside markets linked to a page, as they were read
    EXCH.export(os.path.join(outdir, 'data'), c, PUBLIC, c.markets)
    if c.issues: ISSUES.export(os.path.join(outdir, 'data'), [r for x in c.issues for r in x['markets']])
    with open(os.path.join(outdir, 'data', 'elsewhere.json'), 'w', encoding='utf-8') as fh:
        json.dump([dict(page=r['page'], **x) for r in c.elsewhere if r['page'] in c.tabs for x in ELSE.as_json([r])],
                  fh, indent=1, ensure_ascii=False)
    # what a reader's own conclusions are worked out from (personal.py), one file a belief; the arithmetic is personal.js,
    # in the reader's browser, and nothing a reader answers comes back
    os.makedirs(os.path.join(outdir, PERSONAL.DIR))
    for name, data in [('index', PERSONAL.index(c, c.prov.get('rev')))] + [(c.key[b], PERSONAL.belief_file(c, b, c.prov.get('rev'))) for b in sorted(c.beliefs)]:
        with open(os.path.join(outdir, PERSONAL.DIR, name + '.json'), 'w', encoding='utf-8') as fh:
            json.dump(data, fh, ensure_ascii=False, separators=(',', ':'))
    _write(os.path.join(outdir, PERSONAL.PAGE), finish(render_mine(c, title)))
    shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'personal.js'), os.path.join(outdir, 'personal.js'))
    # what a reader forecasts from (forecasting.py): every dated prediction and, once recorded, what happened; forecast.js keeps
    # the forecasts in the reader's browser and scores them there, and no score reads one
    with open(os.path.join(outdir, FORECAST.DATA), 'w', encoding='utf-8') as fh:
        json.dump(FORECAST.as_json(forecast_rows(c), PRED.today_of(c), c.prov.get('rev')), fh, ensure_ascii=False, separators=(',', ':'))
    shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'forecast.js'), os.path.join(outdir, 'forecast.js'))
    # reader accounts, only once a project is named: the page, the script a page loads for a reader who signs in, and
    # what that script is told. All of it is public; the project's secret key is never in the repository
    if SIGNIN.on(ACCT):
        _write(os.path.join(outdir, SIGNIN.PAGE), finish(render_account(c, title)))
        shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), SIGNIN.SCRIPT), os.path.join(outdir, SIGNIN.SCRIPT))
        with open(os.path.join(outdir, 'data', SIGNIN.DATA), 'w', encoding='utf-8') as fh:
            json.dump(dict(SIGNIN.for_page(ACCT), github=f'{REPO}/issues?q='), fh, separators=(',', ':'))
    # every war of ideas on a page of its own, the list of them, and the files a game reads (site_api.py)
    if wars_of(c):
        os.makedirs(os.path.join(outdir, 'w'))
        for w in wars_of(c): _write(os.path.join(outdir, 'w', w['war'] + '.html'), collapse_tables(finish(render_war(c, w, title))))
        shutil.copy(WARS.path(content), os.path.join(outdir, 'data', WARS.FILE))
    for fname, page in render_wars(c, title).items(): _write(os.path.join(outdir, fname), finish(page))
    _write(os.path.join(outdir, 'api.html'), finish(render_api(c, title)))
    for rel, data in api_files(c).items():
        os.makedirs(os.path.dirname(os.path.join(outdir, rel)), exist_ok=True)
        with open(os.path.join(outdir, rel), 'w', encoding='utf-8') as fh: json.dump(data, fh, indent=1, ensure_ascii=False)
    with open(os.path.join(outdir, 'data', 'accounts.json'), 'w', encoding='utf-8') as fh:
        json.dump(MARKET.as_json(book_of(c), c.prov.get('rev'), c.prov.get('date')), fh, indent=1, ensure_ascii=False)
    for js in ('contribute.js', 'bring.js'):
        js = os.path.join(os.path.dirname(os.path.abspath(__file__)), js)
        if os.path.exists(js): shutil.copy(js, outdir)
    # the two tables plus constants, in every export shape: JSON, XML, SQL schema and SQL data
    export_db(c.specs, CONST, os.path.join(outdir, 'data'), stem='ise', const_meanings=CONST_MEANING, beliefs=c.beliefs,
              topics=c.topics, topic_rows=c.topic_rows, tabs=c.tabs, votes=c.vote_rows,
              proposals=IT.read_proposals(content) if os.path.isdir(content) else [],
              groups=c.groups, group_rows=c.group_rows)
    # every belief and claim page as ISE Belief Page XML v0.1, one document each, from the tables as read
    BELIEF_XML.export(*c.rows, os.path.join(outdir, 'xml'))
    if drafts is not None:
        with open(os.path.join(outdir, 'data', 'drafts.json'), 'w') as fh:
            json.dump({'bar': [n for n, _ in PUBLISH.CORE_BAR],
                       'drafts': [{'key': k, 'needs': m} for k, m in sorted(drafts.items(), key=lambda kv: (len(kv[1]), kv[0])) if m]},
                      fh, indent=1, ensure_ascii=False)
    with open(os.path.join(outdir, 'data', 'pages_index.json'), 'w') as fh:
        json.dump({'built_from': c.prov.get('rev'), 'built_on': c.prov.get('date'),
                   'count': len(index), 'pages': sorted(index, key=lambda r: r['id'])}, fh, indent=1, ensure_ascii=False)
    # The cross-implementation contract, published rather than only committed. A conformance suite somebody
    # has to clone a repository to run is a suite that gets read about and not run, and the whole point of it
    # is that an implementation in any language can be held to the same rules without asking anyone.
    for name in ('corpus.json', 'expected.json'):
        src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'conformance', name)
        if os.path.exists(src):
            with open(src, encoding='utf-8') as fh: _write(os.path.join(outdir, 'data', 'conformance_' + name), fh.read())
    # each belief with everything beneath it as an argument map other tools open; a map the format's own rules fault
    # is not written, because a reader written to those rules could not load it
    os.makedirs(os.path.join(outdir, 'aif'))
    for pid in sorted(c.beliefs):
        if pid not in c.key: continue
        ns = aif_map(c, pid); wrong = AIF.faults(ns)
        if wrong: raise ValueError(f'aif/{c.key[pid]}.json: ' + '; '.join(wrong[:3]))
        _write(os.path.join(outdir, 'aif', c.key[pid] + '.json'), AIF.dumps(ns))
    # the same argument in Argdown, held to that format's rules the same way
    os.makedirs(os.path.join(outdir, 'argdown'))
    for pid in sorted(c.beliefs):
        if pid not in c.key: continue
        doc = argdown_file(c, pid); wrong = ARGDOWN.faults(doc)
        if wrong: raise ValueError(f'argdown/{c.key[pid]}.argdown: ' + '; '.join(wrong[:3]))
        _write(os.path.join(outdir, 'argdown', c.key[pid] + '.argdown'), doc)
    # and as a topic file for Ameliorate, held to that tool's own limits the same way
    os.makedirs(os.path.join(outdir, 'ameliorate'))
    for pid in sorted(c.beliefs):
        if pid not in c.key: continue
        t = ameliorate_topic(c, pid); wrong = AMEL.faults(t)
        if wrong: raise ValueError(f'ameliorate/{c.key[pid]}.json: ' + '; '.join(wrong[:3]))
        _write(os.path.join(outdir, 'ameliorate', c.key[pid] + '.json'), AMEL.dumps(t))
    # advertising is added to the finished pages, and only when ads.csv names something to run. Google's goes on the
    # pages the file names, which are beliefs, claims and groups: a linkage, interest or work page has an address under
    # p/ as well, and only the tables can tell it from a claim's
    if advertise:
        kinds = {f'p/{c.key[p]}.html': c.kind(p) for p in c.specs if p in c.key}
        for name in ads_of(c)['pages']:
            if kinds.get(name, 'claim') not in ('belief', 'claim'):
                raise ValueError(f"ads.csv names {name}, whose page is of the kind {kinds[name]}: Google's advertising goes only on the page of a belief, a claim or a group")
        ADS.place(outdir, ads_of(c))
    # link check: every internal href resolves to a file that was written, and a link to a part of a page resolves to
    # an id on that page. A link whose part is missing still opens the page, at its top, so nothing else shows it.
    files = set(os.listdir(os.path.join(outdir, 'p')))
    roots = ['../' + f for f in os.listdir(outdir) if f.endswith('.html')]
    tops = ['../t/' + f for f in os.listdir(os.path.join(outdir, 't'))]
    users = ['../u/' + f for f in os.listdir(os.path.join(outdir, 'u'))]
    groups = ['../g/' + f for f in os.listdir(os.path.join(outdir, 'g'))]
    wars = [f'../w/{w["war"]}.html' for w in wars_of(c)]
    broken, ids = [], {}
    def ids_on(path, page=None):
        if path not in ids:
            if page is None:
                with open(path) as fh: page = fh.read()
            ids[path] = {html.unescape(i) for i in re.findall(r'(?<![\w-])id="([^"]+)"', page)}
        return ids[path]
    for fn in list(files) + roots + tops + users + groups + wars:
        path = os.path.normpath(os.path.join(outdir, 'p', fn) if not fn.startswith('../') else os.path.join(outdir, fn[3:]))
        base = 'p' if not fn.startswith('../') else next((d for d in ('t', 'u', 'g', 'w') if fn.startswith(f'../{d}/')), '')
        with open(path) as fh: page = fh.read()
        if path.endswith('.html'): ids_on(path, page)
        for href in set(re.findall(r'href="([^"]+)"', page)):
            if href.startswith(('http', 'mailto:')): continue
            where, _, part = href.partition('#')
            target = os.path.normpath(os.path.join(outdir, base, where.split('?')[0])) if where else path
            if not os.path.exists(target): broken.append((fn, href))
            elif part and target.endswith('.html') and html.unescape(part) not in ids_on(target): broken.append((fn, href))
    # after the check, so a link the site itself still draws to an old address is a fault and not carried
    for key, to in c.moved.items():
        path = os.path.join(outdir, 'p', key + '.html')
        if to in c.tabs and not os.path.exists(path): _write(path, moved_page(c, c.tabs[to]))
    return c, broken

# GitHub Pages publishes a site of at most 1 GB, and says so only in its documentation. Stopping a tenth short leaves
# room to shorten what the pages repeat before the host stops taking them; no entry anyone wrote is ever the thing to cut.
SIZE_LIMIT = 900e6


def site_size(out):
    return sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(out) for f in fs)


def size_fault(size):
    """What stops a publish when the built site is close to the most its host takes, or ''."""
    if size <= SIZE_LIMIT: return ''
    return (f'The site is {size / 1e6:.0f} MB and GitHub Pages publishes at most 1,000. Find what the pages repeat and write it once '
            f'(page.js, reading.py) until it is under {SIZE_LIMIT / 1e6:.0f}. Never remove an entry to make room.')


if __name__ == '__main__':
    HERE = os.path.dirname(os.path.abspath(__file__))
    argv = [a for a in sys.argv[1:] if not a.startswith('--')]
    entry = argv[0] if len(argv) > 0 else os.path.join(HERE, 'ISE_Data_Entry.xlsx')
    out = argv[1] if len(argv) > 1 else os.path.join(HERE, 'site')
    c, broken = build(entry, out, gate='--complete-only' in sys.argv, advertise=True, signin=SIGNIN.read())
    n = len(c.specs); size = site_size(out)
    print(f'{n} pages -> {out}  ({size / 1e6:.1f} MB)  broken internal links: {len(broken)} {broken[:5]}')
    if SIM.outgrown(len(c.sim.texts)): print(SIM.outgrown(len(c.sim.texts)))
    for b in sorted(c.beliefs): print(' ', b, f2(c.truth(b)), c.short(b, 70))
    if size_fault(size): sys.exit(size_fault(size))
