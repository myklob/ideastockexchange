"""Tests for the structural checks.

A check that never fires is indistinguishable from a check that is broken, and the real corpus is clean of the
serious ones, so each check gets a synthetic case built to trip it and a case built not to.
"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from integrity import CLASH, Integrity, SEVERITY, clashes, cycles_in_tables

ENTRY = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ISE_Data_Entry.xlsx')


class Stub:
    """The least a Corpus has to be for Integrity to run on it."""

    def __init__(self, specs, kinds=None, equivalents=None, pairs=(), truths=None, stats=None):
        self.specs = specs
        self.kinds = kinds or {}
        self.equivalents = equivalents or {}
        self._pairs = list(pairs)
        self._truths = truths or {}
        self._stats = stats or {}
        self.sim = self

    def truth(self, pid): return self._truths.get(pid, 0.5)
    def stats(self, pid): return self._stats.get(pid, {})
    def kind(self, pid): return self.kinds.get(pid, 'claim')
    def brief(self, pid): return (self.specs[pid].get('belief') or f'page {pid}', pid)
    def text(self, pid): return self.brief(pid)[0]
    def link_shown(self, lid): return self._truths.get(lid, 1.0)
    def pairs(self): return self._pairs

    def by_parent(self):
        out = {}
        for r in self._pairs:
            for q in r.get('shared_parent', ()): out.setdefault(q, []).append(r)
        return out


def page(text='a claim', agree=(), disagree=(), components=(), preds=(), etype=None):
    sp = {'belief': text, 'benefits': [], 'costs': [], 'args': {'agree': [{'id': i} for i in agree], 'disagree': [{'id': i} for i in disagree]},
          'evid': {'for': [], 'against': []}, 'pred_true': [{'id': i} for i in preds], 'pred_false': [],
          'components': list(components)}
    if etype: sp['etype'] = etype
    return sp


def titles(findings): return {t for _, t, _ in findings}


class TestEachCheckFires(unittest.TestCase):

    def test_circular_support(self):
        c = Stub({1: page('one', agree=[2]), 2: page('two', agree=[1])})
        self.assertIn('Circular support', titles(Integrity(c).of(1)))

    def test_a_long_loop_is_still_a_loop(self):
        c = Stub({1: page('one', agree=[2]), 2: page('two', agree=[3]), 3: page('three', agree=[4]),
                  4: page('four', agree=[1])})
        self.assertIn('Circular support', titles(Integrity(c).of(1)))

    def _clash(self, claim, objection, link=None, side='disagree', kinds=None):
        c = Stub({1: page('one', **{side: [2]}), 2: page('two')}, truths={1: claim, 2: objection, 3: link}, kinds=kinds)
        if link is not None: c.specs[1]['args'][side][0]['link'] = 3
        return CLASH in titles(Integrity(c).of(1))

    def test_a_claim_and_an_objection_that_both_hold_up_are_flagged(self):
        self.assertTrue(self._clash(0.84, 0.95))
        self.assertTrue(self._clash(0.60, 0.60), 'the bar is reached at the number a page shows')

    def test_a_pair_that_can_both_be_true_is_not_flagged(self):
        self.assertFalse(self._clash(0.59, 0.95), 'the claim is not holding up')
        self.assertFalse(self._clash(0.95, 0.59), 'the objection is not holding up')
        self.assertFalse(self._clash(0.84, 0.95, link=0.2), 'the objection was argued to bear on the claim very little')
        self.assertFalse(self._clash(0.75, 0.75, link=0.5), 'the three come to exactly 2, which can hold')
        self.assertFalse(self._clash(0.84, 0.95, side='agree'), 'a reason for a claim never clashes with it')
        self.assertFalse(self._clash(0.84, 0.95, kinds={1: 'linkage'}), 'only a belief or a claim is compared with what is filed against it')

    def test_a_clash_ranks_by_its_sum_and_names_the_strongest(self):
        c = Stub({1: page('one', disagree=[2, 3]), 2: page('weaker'), 3: page('stronger')}, truths={1: 0.8, 2: 0.7, 3: 0.9})
        self.assertEqual([(d['id'], total) for d, _, _, total in clashes(c, 1)], [(3, 2.7), (2, 2.5)])
        why = [w for _, t, w in Integrity(c).of(1) if t == CLASH]
        self.assertEqual(len(why), 1); self.assertIn('stronger', why[0])

    def test_a_straight_chain_is_not_circular(self):
        c = Stub({1: page('one', agree=[2]), 2: page('two', agree=[3]), 3: page('three')})
        for pid in (1, 2, 3):
            self.assertNotIn('Circular support', titles(Integrity(c).of(pid)))

    def test_a_shared_child_is_not_circular(self):
        """Two reasons that both rest on the same premise form a diamond, not a loop. Getting this wrong would
        flag most of a well-built corpus."""
        c = Stub({1: page('one', agree=[2, 3]), 2: page('two', agree=[4]), 3: page('three', agree=[4]),
                  4: page('four')})
        self.assertNotIn('Circular support', titles(Integrity(c).of(1)))

    def test_every_page_on_the_loop_is_flagged_not_just_the_ones_on_one_path(self):
        """The regression this pins published. A depth-first walk marking `path[path.index(nxt):]` at each back
        edge marks the path it took, not the loop: page 2 here is reached first by the shortcut 1 -> 3, is
        finished before the back edge 3 -> 1 is found, and the later tree path skips it. It then published an
        ordinary truth score and an ordinary verdict on a claim that rests on itself."""
        c = Stub({1: page('one', agree=[3, 2]), 2: page('two', agree=[3]), 3: page('three', agree=[1])})
        g = Integrity(c)
        for pid in (1, 2, 3):
            self.assertIn('Circular support', titles(g.of(pid)), f'page {pid} on the loop was not flagged')

    def test_a_premise_resting_on_its_conclusion_is_found_however_far_down_it_is(self):
        """The search this replaces stopped after four thousand pops and returned False with no signal, so on
        a corpus larger than that the check quietly stopped firing."""
        n = 6000
        specs = {1: page('conclusion', components=[{'id': 2, 'lb': 'Y'}])}
        for i in range(2, n): specs[i] = page(f'step {i}', agree=[i + 1])
        specs[n] = page('back to the top', agree=[1])
        self.assertIn('Assumes its own conclusion', titles(Integrity(Stub(specs)).of(1)))

    def test_assuming_its_own_conclusion(self):
        c = Stub({1: page('one', components=[{'id': 1, 'lb': 'Y'}]), 2: page('two')})
        self.assertIn('Assumes its own conclusion', titles(Integrity(c).of(1)))

    def test_a_premise_that_rests_on_the_conclusion(self):
        c = Stub({1: page('one', components=[{'id': 2, 'lb': 'Y'}]), 2: page('two', agree=[1])})
        self.assertIn('Assumes its own conclusion', titles(Integrity(c).of(1)))

    def test_an_ordinary_load_bearing_premise_is_not_flagged(self):
        c = Stub({1: page('one', components=[{'id': 2, 'lb': 'Y'}]), 2: page('two')})
        self.assertNotIn('Assumes its own conclusion', titles(Integrity(c).of(1)))

    def test_the_same_page_listed_twice(self):
        c = Stub({1: page('one', agree=[2, 2]), 2: page('two')})
        self.assertIn('The same page listed more than once', titles(Integrity(c).of(1)))

    def test_the_same_page_on_both_sides_is_still_double_counting(self):
        c = Stub({1: page('one', agree=[2], disagree=[2]), 2: page('two')})
        self.assertIn('The same page listed more than once', titles(Integrity(c).of(1)))

    def test_two_distinct_rows_are_not_flagged(self):
        c = Stub({1: page('one', agree=[2, 3]), 2: page('two'), 3: page('three')})
        self.assertNotIn('The same page listed more than once', titles(Integrity(c).of(1)))

    def test_resting_only_on_authority(self):
        c = Stub({1: page('one', agree=[2, 3]), 2: page('two', etype='expert_claim'),
                  3: page('three', etype='anecdote')})
        self.assertIn('Rests only on authority or experience', titles(Integrity(c).of(1)))

    def test_one_measurement_is_enough_to_clear_it(self):
        c = Stub({1: page('one', agree=[2, 3]), 2: page('two', etype='expert_claim'),
                  3: page('three', etype='statistics')})
        self.assertNotIn('Rests only on authority or experience', titles(Integrity(c).of(1)))

    def test_an_unclassified_child_does_not_count_as_authority(self):
        """Silence is not a citation. A page with one expert and one unclassified claim beneath it has not been
        shown to rest only on authority."""
        c = Stub({1: page('one', agree=[2, 3]), 2: page('two', etype='expert_claim'), 3: page('three')})
        self.assertNotIn('Rests only on authority or experience', titles(Integrity(c).of(1)))

    def test_evidence_filed_above_the_premise_it_bears_on(self):
        """A page can cite a shelf of findings, argue itself well past the line, and still read 0.50 because a
        premise it needs cites nothing. That is the one failure the page cannot show you on its own."""
        specs = {1: page('conclusion', components=[{'id': 2, 'lb': 'Y'}]),
                 2: page('a necessary premise'), 3: page('a finding', etype='statistics')}
        specs[1]['evid']['for'] = [{'id': 3}]
        c = Stub(specs, truths={1: 0.5, 2: 0.5, 3: 0.95},
                 stats={1: {'raw': 0.61, 'truth': 0.55, 'weakest': 0.5, 'held': True}})
        self.assertIn('Evidence filed above the premise it bears on', titles(Integrity(c).of(1)))

    def test_it_does_not_fire_once_the_premise_cites_something(self):
        specs = {1: page('conclusion', components=[{'id': 2, 'lb': 'Y'}]),
                 2: page('a necessary premise'), 3: page('a finding', etype='statistics')}
        specs[1]['evid']['for'] = [{'id': 3}]
        specs[2]['evid']['for'] = [{'id': 3}]
        c = Stub(specs, truths={1: 0.5, 2: 0.5, 3: 0.95},
                 stats={1: {'raw': 0.61, 'truth': 0.55, 'weakest': 0.5, 'held': True}})
        self.assertNotIn('Evidence filed above the premise it bears on', titles(Integrity(c).of(1)))

    def test_it_does_not_fire_when_no_cap_is_biting(self):
        """Nothing is being held down, so nothing is filed too high."""
        specs = {1: page('conclusion', components=[{'id': 2, 'lb': 'Y'}]),
                 2: page('a necessary premise'), 3: page('a finding', etype='statistics')}
        specs[1]['evid']['for'] = [{'id': 3}]
        c = Stub(specs, truths={1: 0.61, 2: 0.9, 3: 0.95},
                 stats={1: {'raw': 0.61, 'truth': 0.61, 'weakest': 0.9, 'held': False}})
        self.assertNotIn('Evidence filed above the premise it bears on', titles(Integrity(c).of(1)))

    def test_it_does_not_fire_when_the_page_cites_nothing_either(self):
        """Then the advice would be to move evidence that does not exist."""
        specs = {1: page('conclusion', components=[{'id': 2, 'lb': 'Y'}]), 2: page('a necessary premise')}
        c = Stub(specs, truths={1: 0.5, 2: 0.5}, stats={1: {'raw': 0.61, 'truth': 0.55, 'weakest': 0.5, 'held': True}})
        self.assertNotIn('Evidence filed above the premise it bears on', titles(Integrity(c).of(1)))

    def test_a_priced_row_with_no_range_is_noted(self):
        specs = {1: page('conclusion'), 2: page('a cost')}
        specs[1]['benefits'] = [{'id': 2, 'magnitude': 1000.0, 'category': 'dollars'}]
        specs[1]['costs'] = []
        self.assertIn('Costs and benefits given as single figures', titles(Integrity(Stub(specs)).of(1)))
        specs[1]['benefits'] = [{'id': 2, 'magnitude': 1000.0}]
        self.assertNotIn('Costs and benefits given as single figures', titles(Integrity(Stub(specs)).of(1)), 'a number of nothing in particular is not a price')

    def test_a_priced_row_with_a_range_is_not_noted(self):
        specs = {1: page('conclusion'), 2: page('a cost')}
        specs[1]['benefits'] = [{'id': 2, 'category': 'dollars', 'magnitude': 1000.0, 'mag_low': 500.0, 'mag_high': 2000.0}]
        specs[1]['costs'] = []
        c = Stub(specs)
        self.assertNotIn('Costs and benefits given as single figures', titles(Integrity(c).of(1)))

    def test_an_unpriced_row_is_not_noted(self):
        """It has no number at all, so asking for a range around it is asking for nothing."""
        specs = {1: page('conclusion'), 2: page('a cost')}
        specs[1]['benefits'] = [{'id': 2}]
        specs[1]['costs'] = []
        c = Stub(specs)
        self.assertNotIn('Costs and benefits given as single figures', titles(Integrity(c).of(1)))

    def test_a_belief_with_no_prediction_is_noted(self):
        c = Stub({1: page('one', agree=[2]), 2: page('two')}, kinds={1: 'belief'})
        self.assertIn('Nothing stated would show it false', titles(Integrity(c).of(1)))
        c2 = Stub({1: page('one', agree=[2], preds=[2]), 2: page('two')}, kinds={1: 'belief'})
        self.assertNotIn('Nothing stated would show it false', titles(Integrity(c2).of(1)))

    def test_a_one_sided_page_is_noted(self):
        c = Stub({1: page('one', agree=[2, 3]), 2: page('two'), 3: page('three')})
        self.assertIn('Nobody has argued the other side', titles(Integrity(c).of(1)))
        c2 = Stub({1: page('one', agree=[2], disagree=[3]), 2: page('two'), 3: page('three')})
        self.assertNotIn('Nobody has argued the other side', titles(Integrity(c2).of(1)))

    def test_criteria_with_none_that_fails_are_noted(self):
        """Rules doc item 3: every page names at least one criterion that fails. Typed Low on validity or linkage
        counts, and so does a criterion page argued below 0.50; a Low reliability does not."""
        def corpus(criteria, truths=None):
            sp = page('one'); sp['criteria'] = criteria
            return Stub({1: sp, 2: page('a yardstick')}, truths=truths)
        name = 'No criterion that fails'
        self.assertIn(name, titles(Integrity(corpus([{'id': 2}])).of(1)))
        self.assertIn(name, titles(Integrity(corpus([{'id': 2, 'reliability': 'Low'}])).of(1)))
        self.assertNotIn(name, titles(Integrity(corpus([{'id': 2, 'validity': 'Low'}])).of(1)))
        self.assertNotIn(name, titles(Integrity(corpus([{'id': 2, 'linkage': 'low'}])).of(1)))
        self.assertNotIn(name, titles(Integrity(corpus([{'id': 2}], truths={2: 0.3})).of(1)))
        self.assertNotIn(name, titles(Integrity(corpus([])).of(1)), 'a page with no criteria has a different gap')

    def test_findings_are_ordered_worst_first(self):
        c = Stub({1: page('one', agree=[1, 1]), 2: page('two')}, kinds={1: 'belief'})
        sevs = [s for s, _, _ in Integrity(c).of(1)]
        self.assertEqual(sevs, sorted(sevs, key=SEVERITY.index))


class TestOnTheRealCorpus(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if not os.path.exists(ENTRY): raise unittest.SkipTest('no data workbook')
        try:
            import render_site
        except ImportError as e:
            raise unittest.SkipTest(f'openpyxl missing: {e}')
        cls.c = render_site.Corpus(ENTRY, 'test')
        cls.ig = Integrity(cls.c)

    def test_it_terminates_on_every_page(self):
        for pid in self.c.specs: self.ig.of(pid)

    def test_no_serious_fault_in_the_published_corpus(self):
        """Not a property of the checks; a property of the content. If this fails, the content broke, and the
        finding names the page."""
        bad = self.ig.corpus('serious')
        self.assertEqual(bad, [], f'serious structural faults: {[(f["page"], f["title"]) for f in bad]}')

    def test_it_changes_no_score(self):
        before = {p: self.c.truth(p) for p in sorted(self.c.specs)}
        self.ig.corpus()
        for p, v in before.items(): self.assertEqual(self.c.truth(p), v, f'page {p} moved')

    def test_every_finding_names_a_real_page_and_a_known_severity(self):
        for f in self.ig.corpus():
            self.assertIn(f['page'], self.c.specs)
            self.assertIn(f['severity'], SEVERITY)
            self.assertTrue(f['title'] and f['why'])

class TestTheCycleCheckThatRunsBeforeTheBuild(unittest.TestCase):
    """The scorer refuses a cyclic corpus, and so does everything built on it, which means the in-page check
    can never fire on a corpus that publishes. This one reads the two tables directly, which is the only way
    to be told before a build rather than during one."""

    def setUp(self):
        import integrity
        self.ig = integrity

    def test_it_finds_a_two_page_loop(self):
        pages = [{'key': 'a', 'kind': 'belief', 'text': 'A because B'}, {'key': 'b', 'kind': 'claim', 'text': 'B because A'}]
        edges = [{'page': 'a', 'section': 'argument', 'side': 'agree', 'claim': 'b'},
                 {'page': 'b', 'section': 'argument', 'side': 'agree', 'claim': 'a'}]
        self.assertTrue(self.ig.cycles_in_tables(pages, edges))

    def test_it_finds_a_long_loop(self):
        keys = list('abcd')
        pages = [{'key': k, 'kind': 'claim', 'text': k} for k in keys]
        edges = [{'page': k, 'section': 'argument', 'side': 'agree', 'claim': keys[(i + 1) % len(keys)]}
                 for i, k in enumerate(keys)]
        loops = self.ig.cycles_in_tables(pages, edges)
        self.assertTrue(loops)
        self.assertGreaterEqual(len(loops[0]), 4)

    def test_a_diamond_is_not_a_loop(self):
        pages = [{'key': k, 'kind': 'claim', 'text': k} for k in 'abcd']
        edges = [{'page': 'a', 'section': 'argument', 'side': 'agree', 'claim': 'b'},
                 {'page': 'a', 'section': 'argument', 'side': 'agree', 'claim': 'c'},
                 {'page': 'b', 'section': 'argument', 'side': 'agree', 'claim': 'd'},
                 {'page': 'c', 'section': 'argument', 'side': 'agree', 'claim': 'd'}]
        self.assertEqual(self.ig.cycles_in_tables(pages, edges), [])

    def test_it_finds_a_loop_through_a_linkage_page_and_a_helping_argument(self):
        """A Score reads a reason's linkage page, and that page reads the helping arguments filed on it."""
        pages = [{'key': 'a', 'kind': 'belief', 'text': 'A'}, {'key': 'b', 'kind': 'claim', 'text': 'B'},
                 {'key': 'l', 'kind': 'linkage', 'text': ''}]
        listed = {'page': 'a', 'section': 'argument', 'side': 'agree', 'claim': 'b', 'link': 'l'}
        needs = {'page': 'l', 'section': 'assumption', 'side': 'agree', 'claim': 'a'}
        self.assertTrue(self.ig.cycles_in_tables(pages, [listed, needs]))
        self.assertEqual(self.ig.cycles_in_tables(pages, [listed]), [])
        self.assertEqual(self.ig.cycles_in_tables(pages, [listed, dict(needs, side='disagree')]), [], 'no Score reads that side')
        # and the helping argument's own linkage page, which says whether the step needs it
        on = pages + [{'key': 'c', 'kind': 'claim', 'text': 'C'}, {'key': 'n', 'kind': 'linkage', 'text': ''}]
        back = {'page': 'n', 'section': 'argument', 'side': 'disagree', 'claim': 'a'}
        self.assertTrue(self.ig.cycles_in_tables(on, [listed, dict(needs, claim='c', link='n'), back]))
        self.assertEqual(self.ig.cycles_in_tables(on, [listed, dict(needs, claim='c'), back]), [])

    def test_it_finds_every_loop_the_scorer_refuses(self):
        """A belief filed as a reason on the importance or uniqueness page of one of its own reasons passed this check, and the
        whole site then stopped at the build."""
        import tempfile, shutil
        import ise_tables as IT, render_site as RS, score_reference as SR
        base = [dict(key='a', kind='belief', text='The city should plant street trees.'), dict(key='b', kind='claim', text='Shade cools a street.', parent='a'),
                dict(key='l', kind='linkage', x='b', y='a', parent='a'), dict(key='m', kind='importance', x='b', y='a', parent='a'), dict(key='u', kind='uniqueness', x='b', y='a', parent='a'),
                dict(key='i', kind='interest', text='Renters want a cooler street.', parent='a'), dict(key='n', kind='linkage', x='b', y='i', parent='a'),
                dict(key='w', kind='media', text='Trees, a book', type='Book'), dict(key='q', kind='claim', text='The book was read in every city hall.'), dict(key='g', kind='claim', text='The book is well made.')]
        listed = dict(page='a', section='argument', side='agree', claim='b', link='l', imp='m', uniq='u'); at_stake = dict(page='m', section='interest_listing', claim='i', bearing='n')
        influence, quality = (dict(page='w', section=s, side='agree', claim=k) for s, k in (('impact', 'q'), ('argument', 'g')))
        reads = lambda key, section='argument', claim='a': dict(page=key, section=section, side='agree', claim=claim)
        # a reason on an importance page is read by a Score and by no truth score, so the scorer never meets that loop and the check has to
        SCORE = 'a Score alone'
        for back, loop in ((reads('b'), True), (reads('b', 'evidence'), True), (reads('b', 'prediction'), True), (reads('l'), True), (reads('m'), SCORE), (reads('u'), True), (reads('i'), True), (reads('n'), True),
                           (dict(page='b', section='component', claim='a', extra='lb: Y'), True), (reads('i', 'evidence'), False), (reads('b', 'falsify'), False),
                           (reads('q', claim='w'), True), (reads('g', claim='w'), True), (reads('b', claim='w'), False), (reads('a', 'media', claim='w'), False)):
            with self.subTest(back['page'], section=back['section'], claim=back['claim']):
                edges, folder = [listed, at_stake, influence, quality, back], tempfile.mkdtemp()
                try:
                    IT.write_csv(base, edges, folder); refused = False
                    try:
                        c = RS.Corpus(folder, 'x')
                        for pid in c.specs: c.truth(pid)
                    except SR.CircularSupport: refused = True
                finally: shutil.rmtree(folder, ignore_errors=True)
                self.assertEqual(refused, loop is True, 'the scorer'); self.assertEqual(bool(self.ig.cycles_in_tables(base, edges)), bool(loop), 'the check over the tables')

    def test_the_check_follows_what_the_scorer_reads_on_every_published_page(self):
        import ise_tables as IT, render_site as RS
        content = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'content'); pages, edges = IT.read_csv(content); keys, on = {p['key'] for p in pages}, {}
        for e in edges: on.setdefault(e['page'], []).append(e)
        c = RS.Corpus(content, 'x'); model, checked = c.model, 0
        for p in pages:
            # a component is followed whether or not it is typed as load-bearing, and only one that is holds its page down; a helping
            # argument and a reason on an importance page are read by a Score and by no truth score
            follows = {k for e in on.get(p['key'], ()) for k in self.ig.read_through(p['kind'], e) if k in keys}
            spare = {e['claim'] for e in on.get(p['key'], ()) if e['section'] in ('component', 'assumption') and e.get('claim')} | {e['link'] for e in on.get(p['key'], ()) if e['section'] == 'assumption' and e.get('link')}
            if p['kind'] == 'importance': spare |= {e[x] for e in on.get(p['key'], ()) if e['section'] == 'argument' for x in ('claim', 'link', 'imp', 'uniq') if e.get(x)}
            reads = {c.key[k] for k in model._reads(c.tabs[p['key']])}
            self.assertLessEqual(reads, follows, p['key']); self.assertLessEqual(follows - reads, spare, p['key']); checked += bool(reads)
        self.assertGreater(checked, 1000)

    def test_a_row_pointing_at_a_page_that_does_not_exist_is_not_a_loop(self):
        pages = [{'key': 'a', 'kind': 'claim', 'text': 'a'}]
        edges = [{'page': 'a', 'section': 'argument', 'side': 'agree', 'claim': 'nowhere'}]
        self.assertEqual(self.ig.cycles_in_tables(pages, edges), [])

    def test_the_published_corpus_has_none(self):
        import ise_tables as IT
        here = os.path.dirname(os.path.abspath(__file__))
        content = os.path.join(here, 'content')
        if not os.path.isdir(content): self.skipTest('no content')
        loops = self.ig.cycles_in_tables(*IT.read_csv(content))
        self.assertEqual(loops, [], f'circular arguments in the published content: {loops[:3]}')


class TestTheEntriesKeepTheirPlaces(unittest.TestCase):
    """An entry's place in the edges table says when it arrived. A bet on a Score and a war of ideas both count by it, and
    three merges in December 2026 put a branch's entries above ones the main branch already held."""

    @staticmethod
    def table(*names): return [{'page': 'b', 'section': 'argument', 'side': 'agree', 'claim': n} for n in names]

    def moved(self, was, now):
        import integrity
        return integrity.displaced(was, now)

    def test_entries_added_at_the_end_move_nothing(self):
        self.assertEqual(self.moved(self.table('a', 'b'), self.table('a', 'b', 'c', 'd')), [])

    def test_a_branch_put_before_what_was_there_moves_everything_after_it(self):
        self.assertEqual(self.moved(self.table('a', 'b', 'c'), self.table('a', 'new', 'b', 'c')), [(2, 3), (3, 4)])
        self.assertEqual(self.moved(self.table('a', 'b'), self.table('b', 'a')), [(1, 2), (2, 1)])

    def test_an_entry_taken_out_moves_the_ones_after_it(self):
        self.assertEqual(self.moved(self.table('a', 'b', 'c'), self.table('a', 'c')), [(3, 2)])

    def test_an_entry_edited_where_it_stands_has_not_moved(self):
        was = self.table('a', 'b', 'c'); now = self.table('a', 'z', 'c'); now[0]['text'] = 'New words'; now[2]['extra'] = 'added: 2026-12-26'
        self.assertEqual(self.moved(was, now), [])
        said = [{'page': 'b', 'section': 'argument', 'side': 'agree', 'claim': '', 'text': 'Trees are nice.'}]
        self.assertEqual(self.moved(said, self.table('a')), [], 'an entry given a page of its own has not moved')

    def test_the_same_words_standing_twice_are_told_apart_by_their_places(self):
        self.assertEqual(self.moved(self.table('a', 'a', 'b'), self.table('a', 'a', 'b', 'a')), [])
        self.assertEqual(self.moved(self.table('a', 'a', 'b'), self.table('a', 'b', 'a')), [(2, 3), (3, 2)])
        other_side = [dict(self.table('a')[0], side='disagree')]
        self.assertEqual(self.moved(self.table('a') + other_side, other_side + self.table('a')), [(1, 2), (2, 1)])

    def test_an_entry_that_is_gone_is_found_wherever_it_stood(self):
        import integrity
        gone = lambda was, now: integrity.replaced(was, now)
        self.assertEqual(gone(self.table('a', 'b', 'c'), self.table('a')), [2, 3], 'entries cut off the end leave the others where they were')
        other = dict(self.table('z')[0], page='another')
        self.assertEqual(gone(self.table('a', 'b', 'c'), self.table('a') + [other] + self.table('c', 'd')), [2])
        self.assertEqual(gone(self.table('a', 'b'), self.table('a', 'z', 'c')), [], 'an entry reworded where it stands is still there')
        self.assertEqual(gone(self.table('a', 'b'), self.table('a') + [dict(self.table('b')[0], page='another', side='disagree')]), [],
                         'an entry put under another page with its words kept is still there')

    def test_an_entry_refiled_and_changed_in_one_go_is_still_there(self):
        """A reader of the site's own reasons moved an entry to the claim it answers and gave it a page, or a better sentence, in
        one change, and the check called both lost."""
        import integrity
        said = {'page': 'b', 'section': 'argument', 'side': 'agree', 'text': 'A dog left alone all day will bark at every passing van.'}
        gone = lambda now, **k: integrity.replaced([said], [dict(said, page='another', **now)], {'dog-bark': said['text'], 'cat-sleep': 'Cats sleep on warm roofs in summer.'}, **k)
        self.assertEqual(gone(dict(text='', claim='dog-bark')), [], 'an entry given a page of its own says what it said')
        self.assertEqual(gone(dict(text='Every passing van sets off a dog that was left alone.')), [], 'more than half its words are there')
        self.assertEqual(gone(dict(text='', claim='cat-sleep')), [1])
        self.assertEqual(gone(dict(text='A dog is a good friend to a child who has none.')), [1], 'two entries about dogs are two entries')
        self.assertEqual(gone(dict(text='')), [1], 'an entry with no words is nobody\'s')

    def test_an_entry_folded_into_the_page_that_says_the_same_is_not_lost(self):
        import integrity
        was, now = self.table('a', 'b', 'c'), self.table('a') + [dict(self.table('z')[0], page='another')] + self.table('c')
        self.assertEqual(integrity.replaced(was, now), [2])
        self.assertEqual(integrity.replaced(was, now, {}, {'b': 'a'}), [])
        self.assertEqual(integrity.replaced(was, now[:1], {}, {'b': 'a'}), [3], 'only the folded one is let off')

    def test_the_check_on_a_pull_request_says_what_it_found(self):
        """The command .github/workflows/check.yml runs, on two versions of a small table. It once said that every entry was where
        it had been over a table fifty entries shorter."""
        import csv, subprocess, tempfile
        def run(was, now, folded=()):
            with tempfile.TemporaryDirectory(prefix='places-') as d:
                if folded:
                    with open(os.path.join(d, 'moved.csv'), 'w', encoding='utf-8') as fh: fh.write('key,to\n' + ''.join(f'{k},a\n' for k in folded))
                for name, rows in (('before.csv', was), ('edges.csv', now)):
                    with open(os.path.join(d, name), 'w', newline='', encoding='utf-8') as fh:
                        w = csv.DictWriter(fh, ['page', 'section', 'side', 'claim', 'text', 'magnitude']); w.writeheader(); w.writerows(rows)
                with open(os.path.join(d, 'pages.csv'), 'w', encoding='utf-8') as fh: fh.write('key,kind\nb,belief\nanother,belief\n')
                r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'integrity.py'), d, os.path.join(d, 'before.csv')], capture_output=True, text=True)
                return r.returncode, r.stdout.strip().split('\n')[-1]
        was, blank = [dict(x, magnitude='45.0') for x in self.table('a', 'c', 'd')], {}
        self.assertEqual(run(was, was + self.table('e')), (0, 'every one of the 3 entries the edges table already held is where it was'))
        self.assertEqual(run(was, self.table('a', 'z') + was[2:]), (0, 'every one of the 3 entries the edges table already held is where it was, and 2 of them read differently'))
        self.assertEqual(run(was[:1] + [blank] + was[1:], was), (0, 'every one of the 3 entries the edges table already held is where it was'), 'an empty line takes up no place')
        self.assertEqual(run(was, was[:1] + [blank] + was[1:])[0], 0)
        code, said = run(was, was[:1]); self.assertEqual(code, 1); self.assertIn('entry 2 of those the edges table already held is gone, and 1 more.', said)
        code, said = run(was, was[:2] + [dict(was[0], page='another', claim='z')]); self.assertEqual(code, 1); self.assertIn('entry 3 of those the edges table already held is gone.', said)
        in_its_place = was[:1] + [dict(was[0], page='another', claim='z')] + was[2:]
        self.assertEqual(run(was, in_its_place)[0], 1)
        self.assertEqual(run(was, in_its_place, 'c'), (0, 'every one of the 2 entries the edges table already held is where it was; 1 more folded into the page that says the same'))
        code, said = run(was, was[1:]); self.assertEqual(code, 1); self.assertIn('entry 2 is entry 1 here', said)


class TestThePrePublishCheck(unittest.TestCase):
    """`python3 integrity.py content/` has to answer the same question the panel does, without the scorer."""

    @staticmethod
    def _tables(edges, keys):
        return [{'key': k} for k in keys], [{'page': a, 'claim': b, 'section': 'argument'} for a, b in edges]

    def test_one_loop_is_reported_per_tangle_not_per_back_edge(self):
        pages, edges = self._tables([('a', 'c'), ('a', 'b'), ('b', 'c'), ('c', 'a')], 'abc')
        loops = cycles_in_tables(pages, edges)
        self.assertEqual(len(loops), 1)
        self.assertEqual(loops[0][0], loops[0][-1])

    def test_two_separate_tangles_are_two(self):
        pages, edges = self._tables([('a', 'b'), ('b', 'a'), ('c', 'd'), ('d', 'c')], 'abcd')
        self.assertEqual(len(cycles_in_tables(pages, edges)), 2)

    def test_a_page_that_cites_itself_is_a_loop(self):
        pages, edges = self._tables([('a', 'a')], 'a')
        self.assertEqual(len(cycles_in_tables(pages, edges)), 1)

    def test_a_clean_graph_reports_nothing(self):
        pages, edges = self._tables([('a', 'b'), ('a', 'c'), ('b', 'c')], 'abc')
        self.assertEqual(cycles_in_tables(pages, edges), [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
