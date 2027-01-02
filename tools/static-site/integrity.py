"""Structural checks: the faults in an argument that the shape of the graph can show without reading the prose.

From _archive/wiki-2026-10/dev-docs/Algorithms.md, which specifies fallacy detection by regular expressions over argument text: a
pattern list for ad hominem, straw man, slippery slope and seven others, each deducting from a score.

That is not implemented here and the reason is worth writing down. On this corpus, whose whole subject is
officials acting on financial interests, a pattern matcher looking for "attacking the person instead of the
argument" would fire on the central legitimate argument on every page. A check that deducts points from the
strongest claim in the corpus, silently, with no page to appeal to, is worse than no check. And a score moved by
a regular expression breaks the one rule this site keeps everywhere else: every number is a link to the page
that argues it.

What the two tables CAN show is structural, and a structural fault is not a matter of interpretation. A claim
that is used to support itself is circular whatever words it uses. A conclusion listed among its own necessary
premises is begging the question in the strict sense. A page whose only two rows are the same page twice has
been padded. These fire on the shape of the graph, they are checkable by anyone with the data, and each one
names the rows that caused it.

None of them changes a score. They are a panel on the page saying what to go and look at.

The owner's direction since (October 2026) is that nothing is final: software may flag a possible fallacy as long
as the flag is a claim people argue for and against and moves no score. fallacy.py does that, beside these checks:
it flags by a short published phrase list, says which words set each flag off, and opens forms on the flagged
claim's own page to argue it is or is not the fallacy. The deduction described above is still not done.

Two of them, circular support and assuming its own conclusion, are worse than a note: the scorer refuses a
corpus containing either, because a loop can hold any value at all and stay consistent, so there is no number
to publish. That refusal arrives as an exception in the middle of a build, which is a bad way to learn it. Run
this file on the content first and it says the same thing in one line, before anything is rendered:

    python3 integrity.py content/        exits non-zero and names the loop

The place an entry has in the edges table says when it arrived, because entries are only ever added at the end. A bet on a
Score records how many there were when its pool opened, and a war of ideas reads the place to list what was added while it ran
(render_site.added_since). Three merges in December 2026 put a branch's entries above ones the main branch
already held, which moved up to 12,734 of them, so a pull request is checked against the table it is merged into:

    python3 integrity.py content/ before.csv     also exits non-zero when an entry of before.csv has changed its place or is gone

A finding that says word for word what the reason above it says is folded into that reason (atomic/apply.py), and an entry the
same change adds takes its place. That is not a loss, and a war or a bet running then reads the new entry as there from before.
"""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import views as VW
from similarity import MERGE as SAME_WORDS

SEVERITY = ('serious', 'worth checking', 'a note')
CLASH = 'An objection it may not be able to stand beside'
CLASH_AT = 0.60       # the truth score a claim and the objection each need before the pair is worth a reader's time
# Every check Integrity.of can report, with the shape that sets it off, for the method page. A title reported
# that is not listed here is caught by test_render.
CHECKS = (
    ('serious', 'Circular support', 'Following the reasons beneath a claim leads back to the claim itself.'),
    ('serious', 'Assumes its own conclusion', 'A load-bearing premise rests on the claim, or is argued to be the same claim (equivalence 0.90 or more).'),
    ('worth checking', 'The same page listed more than once', 'Two or more reasons or findings on one page read the same claim page. The scorer counts it once, at its strongest reading.'),
    ('worth checking', 'Entries that may be the same point twice', 'Two reasons, findings or predictions on one page read alike to the duplicate detector and no uniqueness page argues the overlap.'),
    ('worth checking', 'Rests only on authority or experience', 'Every claim beneath the page is classified as an expert claim, expert testimony, an anecdote, a norm or a hunch.'),
    ('worth checking', 'Evidence filed above the premise it bears on', 'The page cites findings and argues higher than it reads, because a load-bearing premise beneath it cites nothing.'),
    ('worth checking', CLASH, 'The claim and a reason or finding filed against it each have a truth score of 0.60 or more, and with the linkage between them the three add up to more than 2.'),
    ('worth checking', 'Costs and benefits given as single figures', 'A priced cost or benefit has no range.'),
    ('a note', 'Nothing stated would show it false', 'A belief lists no testable prediction.'),
    ('a note', 'No criterion that fails', 'The page names objective criteria and none of them fails: none has its validity or linkage typed Low, and none is argued below 0.50.'),
    ('a note', 'Nobody has argued the other side', 'Every reason and finding on the page is on one side.'),
)
AUTHORITY = ('expert_claim', 'expert_data', 'anecdote', 'intuition', 'norm')


def _is(v): return isinstance(v, int) and not isinstance(v, bool) and v >= 1


def failing_criterion(c, d):
    """A criterion that fails: its validity or linkage typed Low, or its own page argued below 0.50. A Low
    reliability does not count: a yardstick two observers read differently can still be the right one."""
    low = any((d.get(k) or '').strip().lower() == 'low' for k in ('validity', 'linkage'))
    return low or (_is(d.get('id')) and c.truth(d['id']) < 0.5)


def criteria_none_fail(c, sp):
    """True when a page names criteria and none of them fails: a rubric with no failing example does not show a
    reader where the line is."""
    crit = [d for d in sp.get('criteria', []) if d.get('text') or _is(d.get('id'))]
    return bool(crit) and not any(failing_criterion(c, d) for d in crit)


def clashes(c, pid):
    """[(the row, its truth, its linkage, the sum)]: the reasons and findings filed against a page that may be unable to
    stand beside it, the largest sum first.

    A claim, an objection to it and "this objection defeats the claim" cannot all three be true. Whatever the chance of
    each, the three chances then add up to 2 at most. The rule is the one Carroll Markets is built on
    (github.com/connormcmk/carroll-markets, docs/mechanism.md, Coherence, read 2026-12-27); no code was taken from it.

    A linkage here says that a reason bears on a claim, which is less than that it defeats it, so a pair over the line is
    a question for a person and not a contradiction shown. That is why CLASH_AT is there as well: a linkage nobody has
    questioned reads 1, so without it every pair a little above 0.50 would be listed. Every number is compared at the
    two decimals a page shows. It moves no score, and no scorer reads it."""
    if c.kind(pid) not in ('belief', 'claim'): return []
    t, sp, out = round(c.truth(pid), 2), c.specs[pid], []
    if t < CLASH_AT: return []
    for d in sp.get('args', {}).get('disagree', []) + sp.get('evid', {}).get('against', []):
        if not _is(d.get('id')) or d['id'] not in c.specs: continue
        a, link = round(c.truth(d['id']), 2), round(c.link_shown(d.get('link')), 2)
        total = round(t + a + link, 2)
        if a >= CLASH_AT and total > 2: out.append((d, a, link, total))
    return sorted(out, key=lambda x: (-x[3], x[0]['id']))


def sccs_of(nodes, succ):
    """Tarjan's strongly connected components, iteratively so a deep corpus cannot exhaust the stack. One
    implementation, used by the panel on the page and by the pre-publish check below, because two answers to
    "does this claim support itself" is one answer too many."""
    idx, low, on, stack, comp, n, cn = {}, {}, set(), [], {}, 0, 0
    for root in nodes:
        if root in idx: continue
        idx[root] = low[root] = n; n += 1
        stack.append(root); on.add(root)
        work = [(root, iter(succ(root)))]
        while work:
            node, it = work[-1]
            nxt = next(it, None)
            if nxt is None:
                work.pop()
                if work: low[work[-1][0]] = min(low[work[-1][0]], low[node])
                if low[node] == idx[node]:
                    while True:
                        w = stack.pop(); on.discard(w); comp[w] = cn
                        if w == node: break
                    cn += 1
                continue
            if nxt not in idx:
                idx[nxt] = low[nxt] = n; n += 1
                stack.append(nxt); on.add(nxt)
                work.append((nxt, iter(succ(nxt))))
            elif nxt in on:
                low[node] = min(low[node], idx[nxt])
    return comp


class Integrity:
    """Built over a render_site.Corpus. Every check is a method returning a list of findings for one page."""

    def __init__(self, corpus):
        self.c = corpus
        self._memo = {}
        self._cycles = None
        self._scc = None

    # ---------------------------------------------------------------- graph helpers
    def claims_of(self, pid):
        """The pages this one reads as claims, which is what an argument actually rests on. Multiplier pages
        are excluded: a linkage page under a claim is not the claim supporting itself."""
        sp = self.c.specs[pid]
        out = []
        for key, side in (('args', 'agree'), ('args', 'disagree'), ('evid', 'for'), ('evid', 'against')):
            out += [d for d in sp.get(key, {}).get(side, [])]
        out += list(sp.get('components', [])) + list(sp.get('pred_true', [])) + list(sp.get('pred_false', []))
        return [d['id'] for d in out if _is(d.get('id')) and d['id'] in self.c.specs]

    def on_a_cycle(self):
        """Every page that supports itself. A page supports itself exactly when it sits in a strongly connected
        component of the claim graph holding more than one page, or points at itself directly, so the answer is
        Tarjan's algorithm and not a depth-first walk marking the path it happened to take.

        The walk it replaces was wrong in a way worth recording, because it looked right and it published. It
        marked `path[path.index(nxt):]` at each back edge, which is *a* cycle and not *the* cycle: a page on
        the loop that some shortcut edge reaches first is finished before the back edge is found, so the later
        tree path skips it, and that page is published with an ordinary score and an ordinary verdict while
        resting on itself. A component is the whole loop by construction, which is what this always claimed."""
        if self._cycles is None:
            comp = self.sccs()
            size = {}
            for k in comp.values(): size[k] = size.get(k, 0) + 1
            bad = {p for p, k in comp.items() if size[k] > 1}
            bad |= {p for p in self.c.specs if p in self.claims_of(p)}
            self._cycles = bad
        return self._cycles

    def sccs(self):
        """Page -> component id. Two pages share a component exactly when each is reachable from the other."""
        if self._scc is None: self._scc = sccs_of(self.c.specs, self.claims_of)
        return self._scc

    def rests_on(self, start, target):
        """Does `target` sit anywhere beneath `start`, asked only where `start` is already a premise of
        `target`? In that shape it is the same question as "are these two in one strongly connected
        component", which Tarjan has answered for the whole corpus at once. The search it replaces stopped
        after four thousand pops and returned False with no signal, so on a large corpus this check quietly
        stopped firing: an answer that gets less true as the corpus grows is not an answer."""
        sc = self.sccs()
        return start in sc and target in sc and sc[start] == sc[target]

    # ---------------------------------------------------------------- the checks
    def of(self, pid):
        if pid in self._memo: return self._memo[pid]
        c = self.c; sp = c.specs[pid]
        out = []

        if pid in self.on_a_cycle():
            out.append(('serious', 'Circular support',
                        'This claim is used, somewhere below itself, to support itself. Follow the reasons down '
                        'and one of them leads back here. A loop can hold any value at all and stay consistent.'))

        lb = [d for d in sp.get('components', []) if str(d.get('lb', '')).upper() == 'Y' and _is(d.get('id'))]
        for d in lb:
            if d['id'] == pid or self.rests_on(d['id'], pid):
                out.append(('serious', 'Assumes its own conclusion',
                            f'A necessary premise here rests on this very claim: {c.brief(d["id"])[0]}'))
            for other, t, _q in c.equivalents.get(pid, []):
                if other == d['id'] and t >= 0.9:
                    out.append(('serious', 'Assumes its own conclusion',
                                'A necessary premise is argued to be the same claim as this page.'))

        rows = []
        for key, side in (('args', 'agree'), ('args', 'disagree'), ('evid', 'for'), ('evid', 'against')):
            rows += [(d, side) for d in sp.get(key, {}).get(side, [])]
        ids = [d['id'] for d, _ in rows if _is(d.get('id'))]
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        for i in dupes:
            out.append(('worth checking', 'The same page listed more than once',
                        f'{ids.count(i)} reasons or findings here read the same page; the scorer counts it once, at its strongest reading: '
                        f'{c.brief(i)[0]}'))

        alike = [r for r in c.sim.by_parent().get(pid, ()) if not r['uniq']]
        if alike:
            # a finding may read like a reason, and only reasons on one side share a point's worth in a Score
            reasons = {d.get('id') for d, side in rows if side in ('agree', 'disagree')}
            what = 'reasons' if all({r['a'], r['b']} <= reasons for r in alike) else 'entries'
            pairs = f'One pair of {what} here reads' if len(alike) == 1 else f'{len(alike)} pairs of {what} here read'
            shared = c.kind(pid) in ('belief', 'claim') or c.link_counts(pid)
            shared = shared and any(r.get('said') for side in ('agree', 'disagree') for r in c.stats(pid)['rows'][side])
            out.append(('worth checking', 'Entries that may be the same point twice',
                        f'{pairs} alike, and no uniqueness page argues the overlap yet. The measure reads wording, not meaning.'
                        + (f' Reasons on one side {SAME_WORDS:.2f} alike or more already share one reason’s worth in the Score.' if shared else '')))

        kids = self.claims_of(pid)
        if kids:
            import evidence as EV
            tiers = [(EV.classify(c.specs[k]).get('key')) for k in kids]
            named = [t for t in tiers if t]
            if named and all(t in AUTHORITY for t in named) and len(named) == len(tiers):
                out.append(('worth checking', 'Rests only on authority or experience',
                            'Every claim beneath this one cites an expert, an anecdote, a norm or a hunch. '
                            'Nothing underneath it is a measurement or a record.'))

        # Evidence filed on a conclusion cannot lift a hold set by a premise. Logical validity is held at the
        # weakest load-bearing component, so a page can cite a shelf of findings and still read lower than its
        # rows argue because a necessary premise beneath it cites nothing. The findings are not wrong; they are filed
        # one level too high. Nothing else on the site can tell the author that, because from the page's own
        # point of view the evidence is doing its job.
        if lb:
            try: st = c.stats(pid)
            except Exception: st = None
            if st and st.get('held'):
                here = len(sp.get('evid', {}).get('for', [])) + len(sp.get('evid', {}).get('against', []))
                capping = [d for d in lb if abs(c.truth(d['id']) - st['weakest']) < 1e-9]
                beneath = sum(self._cited(d['id']) for d in capping)
                if here and not beneath:
                    out.append(('worth checking', 'Evidence filed above the premise it bears on',
                                f'This page cites {here} finding{"s" if here != 1 else ""} and argues to '
                                f'{st["raw"]:.2f}, but it reads {st["truth"]:.2f} because '
                                f'{len(capping)} load-bearing premise{"s" if len(capping) != 1 else ""} beneath it '
                                f'cite{"" if len(capping) != 1 else "s"} nothing. A conclusion cannot be better '
                                f'argued than a premise it needs, so evidence placed here cannot lift that hold. '
                                f'Put each finding on the premise it is a finding about.'))

        against = clashes(c, pid)
        if against:
            d, a, link, total = against[0]
            more = '' if len(against) == 1 else ' It is the strongest of several.'
            out.append(('worth checking', CLASH,
                        f'{c.brief(d["id"])[0]} That is filed against this claim, has a truth score of {a:.2f} beside this claim\u2019s '
                        f'{c.truth(pid):.2f}, and has a linkage of {link:.2f}.{more} If it defeats this claim, the two cannot both be true.'))

        priced = [d for d in sp.get('benefits', []) + sp.get('costs', []) if VW.priced(d)]
        noband = [d for d in priced if not (isinstance(d.get('mag_low'), (int, float)) and isinstance(d.get('mag_high'), (int, float)))]
        if priced and noband:
            out.append(('worth checking', 'Costs and benefits given as single figures',
                        f'{len(noband)} of {len(priced)} priced costs and benefits have no range. A decision '
                        f'cannot be checked against a point estimate: the reader cannot tell whether the answer '
                        f'survives the estimate being wrong, which is usually the whole question.'))

        npred = len(sp.get('pred_true', [])) + len(sp.get('pred_false', []))
        if c.kind(pid) == 'belief' and npred == 0:
            out.append(('a note', 'Nothing stated would show it false',
                        'No testable prediction is listed, so as written there is no observation that would '
                        'count against this belief.'))

        if criteria_none_fail(c, sp):
            out.append(('a note', 'No criterion that fails',
                        'Every objective criterion here is one the belief passes or has not been read against: none '
                        'has its validity or linkage typed Low and none is argued below 0.50. A list of yardsticks '
                        'with no failing example does not show where the line is.'))

        if rows and not any(s in ('disagree', 'against') for _, s in rows):
            out.append(('a note', 'Nobody has argued the other side',
                        'Everything here supports the claim. A page argued on one side is not evidence that the '
                        'other side is weak; it is evidence that nobody has written it yet.'))

        out.sort(key=lambda f: SEVERITY.index(f[0]))
        self._memo[pid] = out
        return out

    def _cited(self, pid, depth=3):
        """How many cited findings sit at or beneath this page. A premise argued by claims that themselves cite
        nothing is still a premise that cites nothing."""
        import evidence as EV
        seen, frontier, n = {pid}, [pid], 0
        for _ in range(depth):
            nxt = []
            for q in frontier:
                sp = self.c.specs[q]
                if EV.prior(sp)['classified']: n += 1
                for d in sp.get('evid', {}).get('for', []) + sp.get('evid', {}).get('against', []):
                    if _is(d.get('id')): n += 1
                for k in self.claims_of(q):
                    if k not in seen: seen.add(k); nxt.append(k)
            frontier = nxt
            if not frontier: break
        return n

    def corpus(self, severity=None):
        """Every finding across every page, worst first."""
        out = []
        for pid in sorted(self.c.specs):
            for sev, title, why in self.of(pid):
                if severity and sev != severity: continue
                out.append({'page': pid, 'severity': sev, 'title': title, 'why': why})
        out.sort(key=lambda f: (SEVERITY.index(f['severity']), f['page']))
        return out

    def counts(self):
        n = {s: 0 for s in SEVERITY}
        for f in self.corpus(): n[f['severity']] += 1
        return n


# ------------------------------------------------------------------------------------------------------------
def helping_argument(kind, e):
    """Whether a row is a necessary helping argument: an assumption filed on a linkage page as one the link needs."""
    return kind == 'linkage' and e.get('section') == 'assumption' and e.get('side') == 'agree'


# the cells of an entry that its page's numbers are worked out from, by kind of page (score_reference.Model._reads), so the
# pages it rests on: the scorer refuses a loop through any of them, a linkage, importance or uniqueness page's included.
# A reason on an importance page is read by a Score alone (tally.FROM_THE_DAY), which would never come out of such a loop
_ARGUED = ('claim', 'link', 'imp', 'uniq')
READ_THROUGH = {'importance': {'interest_listing': ('claim', 'bearing'), 'argument': _ARGUED}, 'media': {'argument': _ARGUED, 'impact': _ARGUED},
                **{k: {'argument': _ARGUED} for k in ('linkage', 'uniqueness', 'equivalence', 'interest', 'driver')}}
READ_ON_A_CLAIM = {'argument': _ARGUED, 'evidence': _ARGUED, 'prediction': _ARGUED, 'component': ('claim',)}


def read_through(kind, e):
    """The keys of the pages that a page of this kind rests on through the entry e. A Score also reads an entry's linkage page,
    and through it the entry's necessary helping arguments and theirs."""
    return [e[c] for c in (('claim', 'link') if helping_argument(kind, e) else READ_THROUGH.get(kind, READ_ON_A_CLAIM).get(e.get('section'), ())) if e.get(c)]


def cycles_in_tables(pages, edges):
    """Loops in the claim graph, found from the two tables alone. The scorer cannot be asked this: it refuses a
    cyclic corpus before it can answer anything, and so does everything built on it. A pre-publish check has to
    work without it.

    One loop is reported per strongly connected component, not one per back edge, so the count is the number of
    tangles a person has to go and fix rather than an artefact of the order the rows happen to be in."""
    claims = {}
    keys = {p['key'] for p in pages if p.get('key')}
    kinds = {p['key']: p.get('kind') for p in pages if p.get('key')}
    for e in edges:
        src = e.get('page')
        if src in keys: claims.setdefault(src, []).extend(k for k in read_through(kinds[src], e) if k in keys)
    comp = sccs_of(sorted(keys), lambda k: claims.get(k, ()))
    members = {}
    for k, c in comp.items(): members.setdefault(c, []).append(k)
    loops = []
    for c, ms in sorted(members.items(), key=lambda kv: sorted(kv[1])[0]):
        inside = set(ms)
        if len(ms) == 1 and ms[0] not in claims.get(ms[0], ()): continue
        loops.append(_a_loop_in(sorted(ms)[0], claims, inside))
    return loops


def _a_loop_in(start, claims, inside):
    """The shortest path from `start` back to itself staying inside its own component, so the message names a
    real loop a person can follow rather than the whole tangle."""
    back = {}
    frontier = [start]
    while frontier:
        nxt = []
        for q in frontier:
            for k in claims.get(q, ()):
                if k not in inside: continue
                if k == start:
                    path = [q]
                    while path[-1] != start: path.append(back[path[-1]])
                    return list(reversed(path)) + [start]
                if k not in back and k != start:
                    back[k] = q; nxt.append(k)
        frontier = nxt
    return [start, start]


def displaced(was, now):
    """[(its place then, its place now)], counted from 1, for every entry of the table `was` that stands somewhere else in
    `now`. An entry edited where it stands has not moved, whatever was changed on it."""
    said = lambda e: (e.get('page') or '', e.get('section') or '', e.get('side') or '', e.get('claim') or e.get('text') or '')
    old, new, at, out = [said(e) for e in was], [said(e) for e in now], {}, []
    for i, e in enumerate(new): at.setdefault(e, []).append(i)
    for i, e in enumerate(old):
        if i < len(new) and new[i] == e: continue
        # the same words may stand twice in the table: only a place they did not have before is a move
        gone_to = [j for j in at.get(e, ()) if j >= len(old) or old[j] != e]
        if gone_to: out.append((i + 1, gone_to[0] + 1))
    return out


def replaced(was, now, says=None, folded=()):
    """The places, counted from 1, at which an entry of the table `was` is gone from `now`: the table ends before them, or an
    entry of another page with other words stands there. `says` is each page's words by its key, so an entry given a page of
    its own still says what it said. An entry reworded where it stands, or put under another page, is still that entry, and so
    is one that was both and keeps half its words. One whose page is in `folded` is not gone either: that page was folded into
    the page that says the same (content/moved.csv), and its place may hold something else."""
    says = says or {}
    def the_same(a, b):
        if (a.get('page') or '') == (b.get('page') or ''): return True
        a, b = ((says.get(e.get('claim') or '') or e.get('claim') or e.get('text') or '').lower() for e in (a, b))
        x, y = (set(re.findall(r"[a-z0-9']{4,}", s)) for s in (a, b))
        return a == b or 2 * len(x & y) >= min(len(x), len(y)) > 0
    return [i + 1 for i, e in enumerate(was) if (e.get('claim') or '') not in folded and (i >= len(now) or not the_same(e, now[i]))]


if __name__ == '__main__':
    import csv
    import ise_tables as _IT
    where = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'content')
    pages, edges = _IT.read_source(where)
    loops = cycles_in_tables(pages, edges)
    if loops:
        print(f'{len(loops)} circular argument(s) in {where}. A loop can hold any value at all and stay '
              f'consistent, so there is no score to publish and the build will refuse:')
        for lp in loops[:10]:
            print('  ' + ' -> '.join(lp))
        sys.exit(1)
    print(f'no circular arguments in {where} ({len(pages)} pages, {len(edges)} rows)')
    if len(sys.argv) > 2:
        def _read(path):      # an empty line a spreadsheet left behind takes up no place, as in ise_tables.read_csv
            with open(path, newline='', encoding='utf-8') as _fh:
                rows = [{k: v for k, v in r.items() if k and v not in (None, '')} for r in csv.DictReader(_IT._joined(_fh))]
            return [r for r in rows if r]
        before, now = _read(sys.argv[2]), _read(os.path.join(where, 'edges.csv'))
        folded = _IT.read_moved(where)
        moved, lost = displaced(before, now), replaced(before, now, {p['key']: p.get('text') for p in pages if p.get('key')}, folded)
        if moved:
            print(f'{len(moved)} entries the edges table already held have changed their place: entry {moved[0][0]} is entry '
                  f'{moved[0][1]} here. An entry\'s place says when it arrived, so keep every entry of the main branch where it '
                  f'stands and put the ones this branch adds after them.')
            sys.exit(1)
        if lost:
            print(f'entry {lost[0]} of those the edges table already held is gone' + (f', and {len(lost) - 1} more' if len(lost) > 1 else '')
                  + '. Nothing filed is ever deleted: put back what stood there, and the entries this branch adds after them.')
            sys.exit(1)
        gone = [i for i, e in enumerate(before) if (e.get('claim') or '') in folded]
        edited = sum(a != b for i, (a, b) in enumerate(zip(before, now)) if i not in set(gone))
        print(f'every one of the {len(before) - len(gone)} entries the edges table already held is where it was'
              + (f', and {edited} of them read differently' if edited else '')
              + (f'; {len(gone)} more folded into the page that says the same' if gone else ''))
