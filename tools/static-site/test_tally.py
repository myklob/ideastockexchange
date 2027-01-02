"""The owner's starting rule (tally.py): count every reason until it is argued down, weigh pro against con, and let
evidence outweigh any argument with no ceiling. Shown beside the truth score; nothing else reads it."""
import re, os, shutil, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ise_tables as IT
import render_site as RS
import tally as T


def corpus(pages, edges):
    d = tempfile.mkdtemp(prefix='tally-')
    IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='cities should plant trees')])
    c = RS.Corpus(d, 'x'); c.prov = {'rev': None, 'date': None, 'dirty': False}
    shutil.rmtree(d, ignore_errors=True)
    return c


def word(i):
    """A made-up word for each number, so that no two reasons here read as one said twice (similarity.MERGE)."""
    return ''.join('bdfgklmnprst'[i // 12 ** n % 12] + 'aeiou'[(i + n) % 5] for n in range(3))


def belief(*rows, extra_pages=()):
    pages = [dict(key='b', kind='belief', text='Cities should plant more trees.', topic='t')] + list(extra_pages)
    edges = []
    for i, (section, side) in enumerate(rows):
        k = f'r{i}'
        pages.append(dict(key=k, kind='claim', text=f'The {word(i)} {word(i + 200)} {word(i + 400)} is one reason to plant a tree.', parent='b'))
        edges.append(dict(page='b', section=section, side=side, claim=k))
    return pages, edges


# the kinds of page that count every reason filed on them from the day it is posted, until 1 February 2027 and from then
BEFORE, LATER = ('linkage',), ('linkage', 'importance', 'uniqueness')


def counting(kinds):
    """The site with these kinds of page counting every reason filed on them (tally.FROM_THE_DAY)."""
    return mock.patch.object(T, 'FROM_THE_DAY', kinds)


class TestCountingEveryReason(unittest.TestCase):

    def stats(self, pages, edges):
        c = corpus(pages, edges)
        return c, c.stats(c.tabs['b'])

    def test_an_unargued_reason_counts_from_the_moment_it_is_posted(self):
        """Under the truth score it is worth exactly 0; under this rule it moves the page part of the way."""
        c, s = self.stats(*belief(('argument', 'agree')))
        self.assertAlmostEqual(c.truth(c.tabs['b']), 0.5)
        self.assertEqual(s['tally']['reasons_for'], 1.0)
        self.assertGreater(s['tally']['share'], 0.5)
        self.assertLess(s['tally']['share'], 0.9, 'one unanswered reason must not read as near certainty')

    def test_more_independent_reasons_weigh_more(self):
        _, one = self.stats(*belief(('argument', 'agree')))
        _, three = self.stats(*belief(('argument', 'agree'), ('argument', 'agree'), ('argument', 'agree')))
        self.assertGreater(three['tally']['share'], one['tally']['share'])
        self.assertEqual(three['tally']['reasons_for'], 3.0)

    def test_equal_reasons_on_both_sides_balance(self):
        _, s = self.stats(*belief(('argument', 'agree'), ('argument', 'disagree')))
        self.assertAlmostEqual(s['tally']['share'], 0.5)

    def test_a_reason_shown_to_repeat_another_adds_nothing(self):
        """Independence comes from the uniqueness page: argued below 1, the duplicate counts for less. An empty
        uniqueness page starts at DEFUNIQ (1), so it is the objection argued there that lowers it."""
        pages, edges = belief(('argument', 'agree'), ('argument', 'agree'))
        pages.append(dict(key='u', kind='uniqueness', text='The second reason makes a different point from the first.', parent='b'))
        pages.append(dict(key='u1', kind='claim', text='Both reasons are the same claim about shade, worded twice.', parent='u'))
        pages.append(dict(key='e1', kind='claim', text='A survey found residents read the two statements as one claim.', parent='u1',
                          etype='survey', erq='5', erp='100'))
        edges.append(dict(page='u', section='argument', side='disagree', claim='u1'))
        edges.append(dict(page='u1', section='evidence', side='agree', claim='e1'))
        edges[1]['uniq'] = 'u'
        c, s = self.stats(pages, edges)
        u = RS.score_value(c, c.tabs['u'])
        self.assertLess(u, 1.0); self.assertLess(c.truth(c.tabs['u']), 1.0)
        self.assertAlmostEqual(s['tally']['reasons_for'], 1.0 + u)

    def test_evidence_outweighs_argument_with_no_ceiling(self):
        """A finding weighs (1 + ESIW x ERQ x ERP/100) times a reason, so replication keeps adding weight."""
        def with_finding(erq):
            pages, edges = belief(('argument', 'disagree'), ('evidence', 'agree'))
            pages[2].update(etype='meta', erq=str(erq), erp='100')
            return self.stats(pages, edges)[1]['tally']
        few, many = with_finding(2), with_finding(200)
        self.assertGreater(few['share'], 0.5)
        self.assertGreater(many['findings_for'], 50 * few['findings_for'] / 3)
        self.assertGreater(many['share'], few['share'])

    def test_it_moves_no_other_number(self):
        """Shown beside the truth score and read by nothing: the truth and belief scores are the argued rule's."""
        pages, edges = belief(('argument', 'agree'), ('argument', 'agree'), ('evidence', 'agree'))
        c, s = self.stats(pages, edges)
        b = c.tabs['b']
        self.assertAlmostEqual(c.truth(b), c.model.evaluate(b)['truth'])
        self.assertEqual(s['belief'], c.model.evaluate(b)['belief'])

    def test_nothing_listed_gives_no_share(self):
        _, s = self.stats([dict(key='b', kind='belief', text='Cities should plant more trees.', topic='t')], [])
        self.assertIsNone(s['tally']['share'])

    def test_weight_is_the_four_factors(self):
        r = dict(truth=0.8, link=0.5, imp=0.5, uniq=1.0)
        self.assertAlmostEqual(T.weight(r), 0.2)
        self.assertAlmostEqual(T.weight(r, strength=9.0), 2.0)

    def test_a_claim_listed_twice_on_a_side_counts_once_where_it_weighs_most(self):
        """The truth score counts a claim page once per side, and so does this rule, at its heaviest. Each listing
        prints its own weight on the page, so the one not counted is marked and the side still adds up."""
        pages = [dict(key='b', kind='belief', text='Cities should plant more trees.', topic='t'),
                 dict(key='r', kind='claim', text='Street trees cut summer surface temperatures in cities.', parent='b',
                      etype='observational', erq='3', erp='100'),
                 dict(key='q', kind='claim', text='Shaded streets are used more by people walking.', parent='b')]
        edges = [dict(page='b', section='argument', side='agree', claim='r'),
                 dict(page='b', section='evidence', side='agree', claim='r'),
                 dict(page='b', section='argument', side='agree', claim='q')]
        c, s = self.stats(pages, edges)
        (reason, other), (finding,) = s['rows']['agree'], s['rows']['for']
        self.assertGreater(finding['weight'], reason['weight'], 'the finding was meant to be the heavier listing')
        self.assertEqual((reason['counted'], finding['counted'], other['counted']), (False, True, True))
        self.assertAlmostEqual(other['weight'] + finding['weight'], s['tally']['weight_for'])
        self.assertEqual(s['tally']['reasons_for'], 1.0, 'the reason not counted still counted as an independent reason')



class TestTheComparisonPage(unittest.TestCase):
    def test_beliefs_are_listed_widest_gap_first(self):
        pages = [dict(key='b', kind='belief', text='Cities should plant more trees.', topic='t'),
                 dict(key='c', kind='belief', text='Cities should pave their parks.', topic='t')]
        edges = []
        for k, n in (('b', 3), ('c', 1)):
            for i in range(n):
                pages.append(dict(key=f'{k}{i}', kind='claim', text=f'The {word(i)} {word(i + 200)} {word(i + 400)} is one reason to plant a tree.', parent=k))
                edges.append(dict(page=k, section='argument', side='agree', claim=f'{k}{i}'))
        c = corpus(pages, edges)
        rows = RS.rule_gaps(c)
        self.assertEqual([c.key[r[0]] for r in rows], ['b', 'c'])
        self.assertGreater(rows[0][3], rows[1][3])
        files = RS.render_compare(c, 'x')
        self.assertEqual(list(files), ['compare.html'], 'two beliefs do not fill a file of the list')
        h = files['compare.html']
        self.assertGreater(h.find(c.href(c.tabs['b'])), 0)
        self.assertLess(h.find(c.href(c.tabs['b'])), h.find(c.href(c.tabs['c'])))


class TestTheScoreIsASignedSum(unittest.TestCase):
    """The Score of a belief is everything for less everything against, free to range and not a share (the owner,
    December 2026), and an argument brings its own Score to the page that lists it."""

    def score_line(self, h):
        i = h.find('<dt>Score</dt>')
        self.assertGreater(i, 0, 'the readout does not lead with the Score')
        return h[i:h.find('</dd>', i)]

    def test_more_against_than_for_at_equal_quality_is_below_zero(self):
        """Five reasons for and six against, none argued: the owner's own test of the rule."""
        c = corpus(*belief(*[('argument', 'agree')] * 5, *[('argument', 'disagree')] * 6))
        b = c.tabs['b']
        self.assertAlmostEqual(c.score(b), 5 * 0.25 - 6 * 0.25)
        self.assertLess(RS.score_value(c, b), 0)
        self.assertIn('Score <b>-0.25</b>', RS.render_belief(c, b))

    def test_the_working_is_a_difference_and_names_no_share(self):
        c = corpus(*belief(('argument', 'agree')))
        line = self.score_line(RS.render_belief(c, c.tabs['b']))
        self.assertIn('+0.25 (0.25 for, 0.00 against), by', line)
        self.assertNotIn('÷', line); self.assertNotIn('%', line)

    def test_it_has_no_ceiling(self):
        c = corpus(*belief(*[('argument', 'agree')] * 40))
        self.assertAlmostEqual(c.score(c.tabs['b']), 10.0)

    def test_an_argument_brings_its_own_score_and_its_linkage_scales_what_it_adds(self):
        """A reason with reasons of its own scores more than one with none, and what it adds to the belief is its
        Truth plus that Score, times its factors on the belief's page."""
        pages, edges = belief(('argument', 'agree'), ('argument', 'agree'))
        pages[2]['text'] = 'Tree roots crack sidewalks and raise repair bills for the city.'
        for i, t in enumerate(('Canopy shades the pavement in July.', 'Leaves take up storm water after heavy rain.',
                               'Birds nest in mature street trees.', 'Shoppers stay longer on shaded streets.')):
            pages.append(dict(key=f's{i}', kind='claim', text=t, parent='r0'))
            edges.append(dict(page='r0', section='argument', side='agree', claim=f's{i}'))
        c = corpus(pages, edges); b = c.tabs['b']
        self.assertAlmostEqual(c.score(c.tabs['r0']), 1.0)
        self.assertAlmostEqual(c.score(c.tabs['r1']), 0.0)
        deep, bare = c.stats(b)['rows']['agree']
        self.assertAlmostEqual(deep['below'], 1.0)
        self.assertAlmostEqual(deep['weight'], (deep['truth'] + 1.0) * deep['link'] * deep['imp'] * deep['uniq'])
        self.assertAlmostEqual(bare['weight'], 0.25)
        self.assertAlmostEqual(c.score(b), deep['weight'] + bare['weight'])

    def test_a_reason_argued_below_zero_counts_against_the_side_it_was_filed_on(self):
        pages, edges = belief(('argument', 'agree'))
        for i in range(4):
            pages.append(dict(key=f's{i}', kind='claim', text=f'A {word(i + 20)} {word(i + 220)} {word(i + 420)} stands in the way of a tree.', parent='r0'))
            edges.append(dict(page='r0', section='argument', side='disagree', claim=f's{i}'))
        c = corpus(pages, edges)
        self.assertLess(c.score(c.tabs['r0']), 0)
        self.assertLess(c.score(c.tabs['b']), 0)

    def test_the_truth_score_does_not_read_it(self):
        c = corpus(*belief(*[('argument', 'agree')] * 5))
        self.assertAlmostEqual(c.truth(c.tabs['b']), 0.5)


class TestEachFactorHasItsOwnWeight(unittest.TestCase):
    """Logical validity, verification, linkage, importance and uniqueness each have a weight, looked up by the kind of
    question (the owner, December 2026). Every one is 1 today, and 1 changes nothing."""

    ROW = dict(truth=0.8, below=0.0, link=0.5, imp=0.5, uniq=1.0, parts=(0.6, 1.0, 0.9, 2.0))

    def test_every_kind_of_question_has_all_five_and_all_are_neutral_today(self):
        import claim_types as CT
        for kind in list(CT.CLAIMS) + [None]:
            self.assertEqual(T.factor_weights(kind), {f: 1.0 for f in T.FACTORS}, kind)
        self.assertEqual(set(T.FACTORS), {'validity', 'verification', 'linkage', 'importance', 'uniqueness'})

    def test_neutral_weights_leave_a_row_as_it_was(self):
        self.assertEqual(T.weight(self.ROW, 0.0, T.factor_weights('causal')), T.weight(self.ROW))
        self.assertAlmostEqual(T.weighted_truth(self.ROW, dict(T.NEUTRAL, validity=1.0000001)), (0.6 + 2 * 0.9) / 3, places=5)

    def test_each_weight_moves_the_row_and_only_through_its_own_factor(self):
        base = T.weight(self.ROW)
        for f, expect in (('linkage', 0.8 * 0.25 * 0.5), ('importance', 0.8 * 0.5 * 0.25), ('uniqueness', base)):
            self.assertAlmostEqual(T.weight(self.ROW, 0.0, dict(T.NEUTRAL, **{f: 2.0})), expect, msg=f)
        self.assertLess(T.weight(self.ROW, 0.0, dict(T.NEUTRAL, validity=3.0)), T.weight(self.ROW, 0.0, dict(T.NEUTRAL, verification=3.0)))
        self.assertAlmostEqual(T.weight(self.ROW, 0.0, dict(T.NEUTRAL, linkage=0.0)), 0.8 * 0.5, msg='a weight of 0 takes the factor out')

    def test_a_weight_set_for_one_kind_of_question_moves_only_pages_of_that_kind(self):
        pages, edges = belief(('argument', 'agree'), ('argument', 'disagree'), ('argument', 'disagree'))
        before = corpus(pages, edges); b = before.tabs['b']; kind = RS.claim_kind(before, b)[0]
        other = next(k for k in ('value', 'legal') if k != kind)
        try:
            T.BY_KIND[other] = {'importance': 2.0}
            self.assertAlmostEqual(corpus(pages, edges).score(b), before.score(b))
            T.BY_KIND[kind] = {'importance': 2.0}
            self.assertAlmostEqual(corpus(pages, edges).score(b), before.score(b) / 2)
        finally: T.BY_KIND.clear()


class TestTheSamePointSaidTwiceCountsOnce(unittest.TestCase):
    """Uniqueness is automatic until somebody argues it (the owner, December 2026): the same thing said two ways lets
    each reason add half its score, three ways a third."""

    SAME = ['Street trees lower summer temperatures on the pavement beneath them.',
            'Street trees lower the summer temperatures on the pavement beneath them.',
            'Street trees lower summer temperatures on pavement beneath them.']

    def build(self, texts, side='agree'):
        pages, edges = belief(*[('argument', side)] * len(texts))
        for i, t in enumerate(texts): pages[1 + i]['text'] = t
        c = corpus(pages, edges)
        return c, c.stats(c.tabs['b'])

    def test_two_ways_count_half_each_and_three_a_third(self):
        for n in (2, 3):
            c, s = self.build(self.SAME[:n])
            for r in s['rows']['agree']:
                self.assertAlmostEqual(r['uniq'], 1 / n); self.assertEqual(r['said'], n)
            self.assertAlmostEqual(c.score(c.tabs['b']), 0.25, msg='however many ways it is said, the point counts once')

    def test_reasons_that_differ_each_count_in_full(self):
        c, s = self.build([self.SAME[0], 'Tree roots crack sidewalks and raise repair bills for the city.'])
        for r in s['rows']['agree']:
            self.assertAlmostEqual(r['uniq'], 1.0); self.assertNotIn('said', r)
        self.assertAlmostEqual(c.score(c.tabs['b']), 0.5)

    def test_the_page_says_why_and_the_truth_score_is_untouched(self):
        c, s = self.build(self.SAME[:2])
        h = RS.render_belief(c, c.tabs['b'])
        self.assertIn(f'Worded nearly the same as 1 other argument on this side, so each counts 1/2 until {RS.new_point_said()}', h)
        self.assertAlmostEqual(c.truth(c.tabs['b']), 0.5)


class TestSimilarArgumentsAreGroupedAndTheBetterOneIsNamed(unittest.TestCase):
    """The owner, December 2026, of two pages that argue nearly the same thing: "We can have separate arguments, but we
    should group similar arguments and link to 'more important' or 'better questions' or 'better arguments.'" Which is
    better is read from the Total scores on the page and never typed."""

    SAME = TestTheSamePointSaidTwiceCountsOnce.SAME
    ALIKE = r'<div class="src alike"><span class="vl"><abbr[^>]*>([^<]*)</abbr></span>(.*?)</div>'

    def build(self, texts, stronger=None, filed=None):
        """A belief with these reasons to agree. `stronger` gives that reason a reason of its own, so it weighs more;
        `filed` (a, b) opens a uniqueness page on reason a that names reason b."""
        pages, edges = belief(*[('argument', 'agree')] * len(texts))
        for i, t in enumerate(texts): pages[1 + i]['text'] = t
        if stronger is not None:
            pages.append(dict(key='w', kind='claim', text='Thermal cameras measured cooler pavement under canopy in forty cities.', parent=f'r{stronger}'))
            edges.append(dict(page=f'r{stronger}', section='argument', side='agree', claim='w'))
        if filed:
            a, b = filed
            pages.append(dict(key='u', kind='uniqueness', text='', parent='b', x=f'r{a}', y=f'r{b}'))
            edges[a]['uniq'] = 'u'
        return corpus(pages, edges)

    def lines(self, c, key='b'):
        """Each grouping line on a page, as (its label, the pages it links in order)."""
        return [(label, re.findall(r'<a href="([^"]*)\.html"', rest)) for label, rest in re.findall(self.ALIKE, RS.render_belief(c, c.tabs[key]), re.S)]

    def test_arguments_that_say_one_thing_are_named_under_each_other(self):
        c = self.build(self.SAME[:2] + ['Tree roots crack sidewalks and raise repair bills for the city.'])
        self.assertEqual(sorted(self.lines(c)), [('Similar arguments:', ['r0']), ('Similar arguments:', ['r1'])],
                         'the two that read alike name each other, the third is in no group, and a tie makes neither the better one')

    def test_the_one_with_the_higher_total_score_is_named_as_the_better_argument(self):
        c = self.build(self.SAME[:2], stronger=1)
        self.assertEqual(sorted(self.lines(c)), [('Better arguments:', ['r1']), ('Similar arguments:', ['r0'])],
                         'under the weaker one the stronger is the better argument; under the stronger one the other is only similar')
        page = RS.render_belief(c, c.tabs['b'])
        self.assertRegex(page, r'<abbr[^>]*>Total score</abbr> <span class="n">0\.\d\d</span>', 'each one named is followed by its Total score here')

    def test_two_that_somebody_filed_as_overlapping_are_grouped_whatever_their_wording(self):
        apart = [self.SAME[0], 'Shade from street trees keeps pavement cooler in July.']
        self.assertEqual(self.lines(self.build(apart)), [], 'their wording alone does not group them')
        self.assertEqual(sorted(self.lines(self.build(apart, filed=(1, 0)))), [('Similar arguments:', ['r0']), ('Similar arguments:', ['r1'])])

    def test_an_arguments_own_page_links_the_better_arguments_where_it_is_listed(self):
        c = self.build([self.SAME[0], 'Tree roots crack sidewalks and raise repair bills for the city.', 'Street trees raise the price of nearby homes.'], stronger=1)
        self.assertEqual(self.lines(c, 'r0'), [('Better arguments:', ['r1'])], 'only the argument that outweighs it there is named')
        self.assertEqual(self.lines(c, 'r1'), [], 'the strongest argument on the page has none better')
        for code in ('Sa', 'Ba', 'Bt'): self.assertIn(code, RS.tips())

    def test_naming_a_group_changes_what_no_argument_counts_for(self):
        apart = [self.SAME[0], 'Shade from street trees keeps pavement cooler in July.']
        plain, filed = self.build(apart), self.build(apart, filed=(1, 0))
        rows = filed.stats(filed.tabs['b'])['rows']['agree']
        self.assertEqual([r.get('same') for r in rows], [[1], [0]])
        self.assertEqual([r['weight'] for r in rows], [r['weight'] for r in plain.stats(plain.tabs['b'])['rows']['agree']])
        self.assertEqual(filed.score(filed.tabs['b']), plain.score(plain.tabs['b']))


class TestAReasonOnAnImportancePage(unittest.TestCase):
    """The respond page posts a reason that an argument matters more or less where it is listed, and intake files it on
    the argument's importance page, which shows it under Reasons It Matters More or Less. The first two on the site were
    the owner's (December 2026: "It doesn't matter if it would reduce the use of public office for private gain"). Under
    the rule in force until 1 February 2027 no score read them; from then each counts from the day it is posted. Both are
    held here, each with its switch (tally.FROM_THE_DAY) set for the test."""

    MORE, LESS = 'Cooler pavement decides whether people walk in July.', 'Cooler pavement is a side issue beside the cost of planting.'

    def build(self, more=1, less=1, interest=None, kinds=LATER, listed='argument', section='argument'):
        """A belief with one reason (or one finding, or one work) that has an importance page."""
        pages, edges = belief((listed, 'agree'))
        pages.append(dict(key='i', kind='importance', text='', parent='b', x='r0', y='b', rowkind='reason to agree'))
        edges[0]['imp'] = 'i'
        if interest:
            pages += [dict(key='n', kind='interest', text='City residents want relief from summer heat.', parent='b', etype='statistics', erq='1', erp='100')]
            edges.append(dict(page='i', section='interest_listing', claim='n'))
        for n, side, text, key in ((more, 'agree', self.MORE, 'm'), (less, 'disagree', self.LESS, 'n_')):
            for k in range(n):
                pages.append(dict(key=f'{key}{k}', kind='claim', text=text if k == 0 else f'The {word(k + 900)} {word(k + 950)} decides how much this matters.', parent='i'))
                edges.append(dict(page='i', section='argument', side=side, claim=f'{key}{k}'))
        with counting(kinds): c = corpus(pages, edges); [c.stats(p) for p in c.specs]
        return c

    def imp(self, c): return c.stats(c.tabs['b'])['rows']['agree'][0]['imp']

    def test_each_reason_is_under_its_side_and_the_page_says_whether_a_score_reads_it(self):
        for kinds, said in ((BEFORE, 'No score reads these yet'), (LATER, RS.MATTERS_COUNT)):
            with counting(kinds):
                c = self.build(kinds=kinds); h = RS.render_special(c, c.tabs['i'])
            part = h[h.index(f'<span>{RS.MATTERS_TITLE}</span>'):]; part = part[:part.index('</section>')]
            more, less = part.index('Reasons it matters more'), part.index('Reasons it matters less')
            self.assertLess(more, part.index(self.MORE)); self.assertLess(part.index(self.MORE), less); self.assertLess(less, part.index(self.LESS))
            self.assertIn(said, part)

    def test_until_they_count_no_number_reads_them_and_a_war_does_not_list_them(self):
        with counting(BEFORE):
            with_, without = self.build(kinds=BEFORE), self.build(0, 0, kinds=BEFORE)
            for c in (with_, without): self.assertEqual(self.imp(c), RS.DEFIMP)
            self.assertEqual(with_.score(with_.tabs['b']), without.score(without.tabs['b']))
            self.assertEqual(set(RS.rests_on(with_, 'b')), set(RS.rests_on(without, 'b')), 'a reason no Score reads is not what a Score rests on')

    def test_from_the_day_they_count_each_moves_the_importance_and_a_war_lists_it(self):
        with counting(LATER):
            for more, less, want in ((0, 0, 0.5), (1, 0, 0.75), (0, 1, 0.25), (1, 1, 0.5), (2, 0, 5 / 6), (0, 2, 1 / 6)):
                c = self.build(more, less); r = c.stats(c.tabs['b'])['rows']['agree'][0]
                self.assertAlmostEqual(self.imp(c), want, msg=f'{more} more, {less} less')
                self.assertAlmostEqual(c.score(c.tabs['b']), 0.5 * want, msg='the reason weighs its truth times its importance')
                self.assertAlmostEqual(RS.score_value(c, c.tabs['i']), want, msg='the importance page heads with the number the reason reads')
                self.assertAlmostEqual(r['imp'], RS.score_value(c, c.tabs['i']))
            listed = set(RS.rests_on(self.build(1, 1), 'b'))
            self.assertLessEqual({'m0', 'n_0'}, listed, 'a war leaves out a reason its Score reads')

    def test_it_starts_where_the_most_valid_interest_puts_it(self):
        with counting(LATER):
            c = self.build(0, 0, interest=True); start = c.truth(c.tabs['i']); self.assertGreater(start, 0.55)
            self.assertAlmostEqual(self.imp(c), start)
            self.assertAlmostEqual(self.imp(self.build(0, 1, interest=True)), start / 2)
            self.assertAlmostEqual(self.imp(self.build(1, 0, interest=True)), (1 + start) / 2)

    def test_no_truth_score_moves(self):
        plain, argued = self.build(0, 0), self.build(0, 2)
        for key in ('b', 'i', 'r0'): self.assertEqual(plain.truth(plain.tabs[key]), argued.truth(argued.tabs[key]), key)
        row = lambda c: c.stats(c.tabs['b'])['rows']['agree'][0]
        self.assertEqual(row(plain)['score'], row(argued)['score'], 'what the reason adds to the truth score')

    def test_a_works_importance_keeps_the_interests_alone(self):
        """It is multiplied into no Score: the media truth score reads the page's truth, so its heading shows that."""
        with counting(LATER):
            c = self.build(0, 1, listed='media'); i = c.tabs['i']
            self.assertFalse(c.from_the_day(i)); self.assertEqual(RS.rule_of(c, i)['id'], 'importance')
            self.assertEqual(RS.score_value(c, i), c.truth(i)); self.assertIn('No score reads these yet', RS.render_special(c, i))
            c = self.build(0, 1); self.assertEqual(RS.rule_of(c, c.tabs['i'])['id'], 'weighed')

    def test_the_page_works_its_number_out(self):
        with counting(LATER):
            c = self.build(0, 1); page = RS.render_special(c, c.tabs['i'])
            self.assertEqual(RS.score_text(c, c.tabs['i']), '25%')
            self.assertIn('Weight for 0.00 · weight against 0.25 · being listed 0.25 · start 0.50 · importance score 0.25', page)
            self.assertIn('No interest with a page of its own is listed yet, so it starts at 50%. 0 reasons filed for it and 1 against.', page)
            self.assertIn('(0.00 + 0.25 × 0.50) ÷ (0.00 + 0.25 + 0.25) = 25%', page)
            self.assertIn('Truth score&apos;s reading</span> 0.50', page)
            staked = self.build(0, 1, interest=True)
            self.assertRegex(RS.render_special(staked, staked.tabs['i']), r'The most valid at stake is <a [^>]*>City residents want relief from summer heat</a>: validity [\d.]+ × linkage 1\.00 = \d+%\. That is where it starts\. 0 reasons filed for it and 1 against\.')
            engine = RS.engine_table(RS.Html(c), c, c.tabs['i'])
            self.assertRegex(engine, r'<td\b[^>]*>Importance score</td><td\b[^>]*>0\.25</td>')
            j = RS.page_json(c, c.tabs['i'])
            self.assertAlmostEqual(j['counting_every_reason']['importance'], 0.25); self.assertEqual(j['score']['rule'], 'weighed')


class TestAUniquenessCountsEveryReasonFiledOnIt(unittest.TestCase):
    """Whether two reasons make one point has no finding to settle it, so a page that waits for an argument read 1.00 with
    "this repeats that" filed on it. From 1 February 2027 each reason counts from the day it is posted (tally.FROM_THE_DAY)."""

    APART = ['Street trees lower summer temperatures on the pavement beneath them.', 'Shade from planted streets keeps a sidewalk cooler in July.']
    ALIKE = ['Street trees lower summer temperatures on the pavement beneath them.', 'Street trees lower the summer temperatures on the pavement beneath them.']
    REPEATS, NEW = 'Both reasons measure the same cooler sidewalk.', 'One reason is about walking and the other about heat stored overnight.'

    def build(self, texts, repeats=0, new=0, page=True, kinds=LATER):
        """Two reasons to agree, the second with a uniqueness page that compares it with the first."""
        pages, edges = belief(('argument', 'agree'), ('argument', 'agree'))
        for i, t in enumerate(texts): pages[1 + i]['text'] = t
        if page:
            pages.append(dict(key='u', kind='uniqueness', text='', parent='b', x='r1', y='r0')); edges[1]['uniq'] = 'u'
            for n, side, text in ((repeats, 'disagree', self.REPEATS), (new, 'agree', self.NEW)):
                if n: pages.append(dict(key=f'u{side}', kind='claim', text=text, parent='u')); edges.append(dict(page='u', section='argument', side=side, claim=f'u{side}'))
        with counting(kinds): c = corpus(pages, edges); [c.stats(p) for p in c.specs]
        return c

    def uniq(self, c): return [r['uniq'] for r in c.stats(c.tabs['b'])['rows']['agree']]

    def test_one_reason_that_it_repeats_another_halves_it(self):
        with counting(LATER):
            for repeats, new, want in ((0, 0, 1), (1, 0, 0.5), (0, 1, 1), (1, 1, 2 / 3)):
                c = self.build(self.APART, repeats, new)
                self.assertEqual([round(u, 9) for u in self.uniq(c)], [1, round(want, 9)])
                self.assertAlmostEqual(RS.score_value(c, c.tabs['u']), want, msg='the page heads with the number the reason reads')
                self.assertAlmostEqual(c.score(c.tabs['b']), 0.25 * (1 + want))

    def test_until_it_counts_a_reason_nobody_has_argued_moves_nothing(self):
        with counting(BEFORE):
            c = self.build(self.APART, 1, kinds=BEFORE)
            self.assertEqual(self.uniq(c), [1, 1]); self.assertEqual(RS.rule_of(c, c.tabs['u'])['id'], 'argued')

    def test_no_truth_score_moves(self):
        plain, argued = self.build(self.APART), self.build(self.APART, 1)
        for key in ('b', 'u', 'r1'): self.assertEqual(plain.truth(plain.tabs[key]), argued.truth(argued.tabs[key]), key)

    def test_reasons_worded_alike_share_the_worth_of_one_whatever_is_opened(self):
        """Opening an empty page on one of them, or filing on it that it repeats the other, must never raise what the two add
        together: until somebody files that it is a new point, the two are still one point."""
        with counting(LATER):
            shared = self.build(self.ALIKE, page=False); self.assertEqual(self.uniq(shared), [0.5, 0.5])
            for repeats in (0, 1):
                c = self.build(self.ALIKE, repeats)
                self.assertLessEqual(c.score(c.tabs['b']), shared.score(shared.tabs['b']) + 1e-12, f'{repeats} filed')
                self.assertAlmostEqual(RS.score_value(c, c.tabs['u']), self.uniq(c)[1], msg='one number on the page and on the line')
            c = self.build(self.ALIKE, new=1)
            self.assertEqual(self.uniq(c), [1, 1], 'somebody has filed that it is a new point, and nobody has answered')
            self.assertAlmostEqual(RS.score_value(c, c.tabs['u']), 1)

    def test_the_page_works_its_number_out_and_names_it_once(self):
        with counting(LATER):
            c = self.build(self.APART, 1); u = c.tabs['u']; page = RS.render_special(c, u)
            self.assertIn('Weight for 0.00 · weight against 0.25 · being listed 0.25 · uniqueness score 0.50', page)
            self.assertIn('(0.00 + 0.25 × 1.00) ÷ (0.00 + 0.25 + 0.25) = 50%', page)
            self.assertRegex(RS.render_belief(c, c.tabs['b']), r'<a class="fa" href="u\.html"><span class="w"><abbr[^>]*>Uniqueness</abbr></span> [^\n]{0,40}?0\.50')
            j = RS.page_json(c, u); self.assertAlmostEqual(j['counting_every_reason']['uniqueness'], 0.5); self.assertEqual(j['score']['rule'], 'uniqueness')
            c = self.build(self.ALIKE); engine = RS.engine_table(RS.Html(c), c, c.tabs['u'])
            self.assertRegex(engine, r'Reasons worded alike that share the worth of one</td><td\b[^>]*>2</td>')


class TestALinkageCountsEveryReasonFiledOnIt(unittest.TestCase):
    """The owner's direction (December 2026), of a reason to disagree that answered a softer claim than the one it was
    filed under: the two "are talking past each other and have different subjects", so "the linkage score would be
    low (not 100%)". An objection to a link is a point of logic with no finding to cite, so the rule that waits for an
    argument could never lower a linkage for it. In a Score a linkage counts every reason filed on its linkage page."""

    OBJECTIONS = ('Tree roots cracking sidewalks is a different subject from planting more trees.',
                  'Planting more trees is not the same claim as planting trees beside every sidewalk.')

    def build(self, against=0, agree=0, typ='Argument'):
        pages, edges = belief(('argument', 'disagree'), ('argument', 'agree'))
        pages[1]['text'] = 'Tree roots crack sidewalks and raise repair bills for the city.'
        pages.append(dict(key='l', kind='linkage', text='', parent='b', x='r0', y='b', type=typ, direction='Weakens'))
        edges[0]['link'] = 'l'
        for i in range(against):
            pages.append(dict(key=f'o{i}', kind='claim', text=self.OBJECTIONS[i], parent='l'))
            edges.append(dict(page='l', section='argument', side='disagree', claim=f'o{i}'))
        for i in range(agree):
            pages.append(dict(key=f'f{i}', kind='claim', text='Sidewalk repair is a cost of every street tree a city plants.', parent='l'))
            edges.append(dict(page='l', section='argument', side='agree', claim=f'f{i}'))
        return corpus(pages, edges)

    def link(self, c): return c.stats(c.tabs['b'])['rows']['disagree'][0]

    def test_a_linkage_nobody_has_questioned_reads_where_it_starts(self):
        c = self.build()
        self.assertAlmostEqual(self.link(c)['link'], 1.0)
        self.assertAlmostEqual(c.score(c.tabs['l']), 1.0)
        self.assertAlmostEqual(c.score(c.tabs['b']), 0.0, msg='one unargued reason each way, both in full')

    def test_one_unanswered_objection_halves_it_and_a_second_takes_it_to_a_third(self):
        for n, want in ((1, 1 / 2), (2, 1 / 3)):
            c = self.build(against=n)
            self.assertAlmostEqual(self.link(c)['link'], want)
            self.assertAlmostEqual(self.link(c)['weight'], 0.25 * want, msg='the reason weighs that much less on the belief')
            self.assertAlmostEqual(c.score(c.tabs['b']), 0.25 - 0.25 * want)

    def test_a_reason_filed_for_the_link_raises_it_again(self):
        self.assertAlmostEqual(self.link(self.build(against=1, agree=1))['link'], 2 / 3)
        self.assertGreater(self.link(self.build(against=1, agree=1))['link'], self.link(self.build(against=1))['link'])

    def test_no_truth_score_moves(self):
        """What a page passes up is its truth score, and an objection nobody has argued still moves none."""
        plain, argued = self.build(), self.build(against=2)
        for key in ('b', 'l', 'r0'):
            self.assertAlmostEqual(plain.truth(plain.tabs[key]), argued.truth(argued.tabs[key]), places=12, msg=key)
        self.assertAlmostEqual(self.link(argued)['link_argued'], 1.0, msg='the truth score keeps the linkage it read before')
        self.assertAlmostEqual(self.link(argued)['score'], self.link(plain)['score'], places=12)

    def test_the_linkage_page_and_the_row_it_is_listed_on_show_one_number(self):
        c = self.build(against=2)
        self.assertEqual(RS.score_text(c, c.tabs['l']), '33%')
        row = RS.render_belief(c, c.tabs['b'])
        self.assertRegex(row, r'<a class="fa" href="l\.html"><span class="w"><abbr[^>]*>Linkage</abbr></span> [^\n]{0,40}?0\.33')
        page = RS.render_special(c, c.tabs['l'])
        self.assertIn('Weight for 0.00 · weight against 0.50 · being listed 0.25 · linkage score 0.33', page)
        self.assertIn('(0.00 + 0.25 × 1.00) ÷ (0.00 + 0.50 + 0.25) = 33%', page, msg='the Score opens its own working')
        self.assertIn('Truth score&apos;s reading</span> 1.00', page)
        engine = RS.engine_table(RS.Html(c), c, c.tabs['l'])
        self.assertRegex(engine, r'<td\b[^>]*>Linkage score</td><td\b[^>]*>0\.33</td>', msg='one number, one name, in the engine table too')
        self.assertRegex(engine, r'<td\b[^>]*>Truth score&#x27;s reading</td><td\b[^>]*>1\.00</td>')
        self.assertNotRegex(engine, r'<td\b[^>]*>Linkage score</td><td\b[^>]*>1\.00</td>')

    def test_the_weights_under_the_reasons_add_up_to_the_linkage(self):
        c = self.build(against=2, agree=1); s = c.stats(c.tabs['l'])
        f = sum(r['weight'] for r in s['rows']['agree'] if r['counted']); a = sum(r['weight'] for r in s['rows']['disagree'] if r['counted'])
        self.assertAlmostEqual((f + RS.LISTING) / (f + a + RS.LISTING), s['score'])
        self.assertAlmostEqual(s['score'], s['counted']['value'])

    def test_a_reason_argued_below_zero_counts_for_the_other_side(self):
        rows = {'agree': [dict(truth=0.5, link=1.0, imp=0.5, uniq=1.0, below=-2.5)], 'disagree': []}
        ids = {'agree': [{}], 'disagree': []}
        got = T.linkage(rows, {}, ids, 1.0, 0.25)
        self.assertAlmostEqual(got['weight_for'], 0.0); self.assertAlmostEqual(got['weight_against'], 1.0)
        self.assertAlmostEqual(got['value'], 0.25 / 1.25)

    def test_a_works_linkage_and_a_linkage_to_an_interest_keep_the_rule_that_waits_for_an_argument(self):
        """Neither is multiplied into a Score: the media truth score and the importance rule read the page's truth, so
        its heading has to show that number."""
        for typ in ('Media', 'Interest'):
            c = self.build(against=2, typ=typ); l = c.tabs['l']
            self.assertFalse(c.link_counts(l))
            self.assertEqual(RS.rule_of(c, l)['id'], 'argued')
            self.assertAlmostEqual(RS.score_value(c, l), c.truth(l))
        c = self.build(against=2)
        self.assertEqual(RS.rule_of(c, c.tabs['l'])['id'], 'linkage')


class TestAnArgumentListsTheHelpingArgumentsItNeeds(unittest.TestCase):
    """The owner, December 2026: "Arguments with lower linkage scores that need connecting arguments should list
    necessary assumptions", of a reason that "needs helper arguments to have a strong linkage score"."""

    HELPERS = ('Sidewalk repair is part of what planting a tree costs a city.',
               'A cost to the city counts in deciding whether the city should do something.')

    def build(self, helpers=1, against=0, linkage_against=0, deep=False, unneeded=False, second=False):
        """A belief whose reason to disagree has a linkage page with this many helping arguments, the first of them with
        `against` objections on its own page. With `deep`, the objection is itself linked by a page that needs one."""
        pages, edges = belief(('argument', 'disagree'), ('argument', 'agree'))
        pages.append(dict(key='l', kind='linkage', text='', parent='b', x='r0', y='b', type='Argument', direction='Weakens'))
        edges[0]['link'] = 'l'
        for i in range(helpers):
            pages.append(dict(key=f'h{i}', kind='claim', text=self.HELPERS[i], parent='l'))
            edges.append(dict(page='l', section='assumption', side='agree', claim=f'h{i}'))
        for i, text in enumerate(('Insurers pay for sidewalk damage in most cities.', 'Property owners pay for repairs in several states.')[:against]):
            pages.append(dict(key=f'o{i}', kind='claim', text=text, parent='h0'))
            edges.append(dict(page='h0', section='argument', side='disagree', claim=f'o{i}'))
        for i in range(linkage_against):
            pages.append(dict(key='q', kind='claim', text='Repair bills are a different subject from planting.', parent='l'))
            edges.append(dict(page='l', section='argument', side='disagree', claim='q'))
        if unneeded:
            pages += [dict(key='n', kind='linkage', text='', parent='b', x='h0', y='l', type='Argument', direction='Supports'),
                      dict(key='nn', kind='claim', text='Cracked sidewalks count against planting whoever pays to mend them.', parent='n')]
            next(e for e in edges if e['page'] == 'l' and e['claim'] == 'h0')['link'] = 'n'
            edges.append(dict(page='n', section='argument', side='disagree', claim='nn'))
        if second:
            pages.append(dict(key='s', kind='claim', text='A city should weigh only health in deciding what to plant.', parent='h1'))
            edges.append(dict(page='h1', section='argument', side='disagree', claim='s'))
        if deep:
            pages += [dict(key='l2', kind='linkage', text='', parent='h0', x='o0', y='h0', type='Argument', direction='Weakens'),
                      dict(key='d', kind='claim', text='A bill an insurer pays is no cost to the city.', parent='l2'),
                      dict(key='dd', kind='claim', text='Premiums rise after every claim a city files.', parent='d')]
            next(e for e in edges if e['page'] == 'h0' and e['claim'] == 'o0')['link'] = 'l2'
            edges += [dict(page='l2', section='assumption', side='agree', claim='d'), dict(page='d', section='argument', side='disagree', claim='dd')]
        return corpus(pages, edges)

    def link(self, c): return c.stats(c.tabs['b'])['rows']['disagree'][0]['link']

    def test_listing_one_moves_no_number(self):
        none, some = self.build(helpers=0), self.build(helpers=2)
        self.assertAlmostEqual(self.link(some), 1.0)
        for key in ('b', 'l', 'r0'):
            self.assertAlmostEqual(none.score(none.tabs[key]), some.score(some.tabs[key]), msg=key)
            self.assertAlmostEqual(none.truth(none.tabs[key]), some.truth(some.tabs[key]), msg=key)

    def test_one_unanswered_objection_to_it_halves_the_linkage(self):
        for n, want in ((1, 1 / 2), (2, 1 / 3)):
            c = self.build(helpers=2, against=n)
            self.assertAlmostEqual(self.link(c), want)
            self.assertAlmostEqual(c.score(c.tabs['b']), 0.25 - 0.25 * want)

    def test_the_linkage_is_the_lower_of_its_own_count_and_the_weakest_and_never_their_product(self):
        self.assertAlmostEqual(self.link(self.build(against=1, linkage_against=1)), 1 / 2)
        self.assertAlmostEqual(self.link(self.build(against=2, linkage_against=1)), 1 / 3)
        self.assertAlmostEqual(self.link(self.build(against=0, linkage_against=1)), 1 / 2)

    def test_showing_that_the_step_does_not_need_it_loosens_the_hold(self):
        """Without this anyone could sink an argument by naming a false claim it never needed."""
        c = self.build(against=1, unneeded=True)
        self.assertAlmostEqual(self.link(c), 1 - 0.5 * 0.5)
        page = RS.render_special(c, c.tabs['l'])
        self.assertIn('as=helping" rel="nofollow">Respond to this helping argument</a>', page)
        self.assertRegex(page, r'<a class="nd" href="\.\./p/n\.html"><abbr[^>]*>Linkage</abbr> <span class="n">0\.50</span></a>')

    def test_each_one_shows_how_far_the_argument_needs_it_wherever_it_is_listed(self):
        """The owner, December 2026, of a claim listed as necessary that the argument did not need: "You would need linkage
        scores for these 'necessary' arguments". Each has one, and it was shown only on a page a reader never lands on."""
        needed = r'<a class="nd" href="([^"]*)"[^>]*><abbr[^>]*>Linkage</abbr> <span class="n[^"]*">([0-9.]+)</span></a>'
        c = self.build(helpers=2, against=1)
        line = re.search(r'<div class="src needs">.*?</div>', RS.render_belief(c, c.tabs['b']), re.S).group(0)
        self.assertEqual(re.findall(needed, line), [('../respond.html?page=l&amp;row=h0&amp;as=helping', '1.00'),
                                                     ('../respond.html?page=l&amp;row=h1&amp;as=helping', '1.00')],
                         'nobody has argued either, so each reads 1.00 and opens where a reason that it is not needed is posted')
        c = self.build(helpers=2, against=1, unneeded=True)
        for page in (RS.render_belief(c, c.tabs['b']), RS.render_special(c, c.tabs['l'])):
            self.assertIn(('../p/n.html', '0.50'), re.findall(needed, page), 'once argued, the number is that page\'s and opens it')
        self.assertIn('(holds Linkage to 0.75)', RS.render_belief(c, c.tabs['b']))
        for code in ('Hl', 'Hn'): self.assertIn(code, RS.tips())

    def test_every_one_that_ties_for_weakest_says_it_holds_the_linkage(self):
        c = self.build(helpers=2, against=1, second=True)
        self.assertEqual(RS.render_belief(c, c.tabs['b']).count('(holds Linkage to 0.50)'), 2)

    def test_its_own_page_does_not_say_nothing_depends_on_it(self):
        c = self.build(against=1)
        for key, words in (('h0', '· a necessary helping argument, which a Score reads'), ('o0', '· beneath a necessary helping argument, which a Score reads')):
            self.assertIn(words, RS.rank_note(c, c.tabs[key]))
        self.assertNotIn('helping argument', RS.rank_note(c, c.tabs['r0']))

    def test_a_helping_argument_can_need_one_further_down(self):
        shallow, deep = self.build(against=1), self.build(against=1, deep=True)
        self.assertAlmostEqual(self.link(shallow), 1 / 2)
        self.assertAlmostEqual(self.link(deep), 0.25 / (0.25 + 0.25 / 2), msg='the objection counts half once what it needs is questioned')

    def test_no_truth_score_reads_one(self):
        plain, argued = self.build(helpers=0), self.build(helpers=2, against=2)
        for key in ('b', 'l', 'r0'):
            self.assertAlmostEqual(plain.truth(plain.tabs[key]), argued.truth(argued.tabs[key]), places=12, msg=key)

    def test_the_line_stands_between_the_thumbs_and_the_respond_link(self):
        c = self.build(helpers=2, against=1)
        page = RS.render_belief(c, c.tabs['b'])
        cell = next(x for x in re.findall(r'<td class="t">.*?</td>', page, re.S) if 'href="r0.html"' in x)
        at = [cell.index(x) for x in ('Linkage:', 'Necessary helping arguments:', self.HELPERS[0], self.HELPERS[1], 'Respond to this argument')]
        self.assertEqual(at, sorted(at), 'the weakest first, after the thumbs and before the link')
        self.assertRegex(cell, r'href="\.\./p/h0\.html">[^<]*</a> <a class="nd"[^>]*>.*?</a> \(holds Linkage to 0\.50\)')
        self.assertEqual(cell.count('holds Linkage to'), 1)
        other = next(x for x in re.findall(r'<td class="t">.*?</td>', page, re.S) if 'href="r1.html"' in x)
        self.assertNotIn('Necessary helping', other, 'a reason that lists none shows no line')

    def test_the_linkage_page_lists_them_and_shows_the_same_number(self):
        c = self.build(helpers=2, against=1)
        self.assertEqual(RS.score_text(c, c.tabs['l']), '50%')
        page = RS.render_special(c, c.tabs['l'])
        self.assertIn('id="helping"', page)
        self.assertIn('Linkage from the arguments above 1.00 · held to 0.50 by the weakest helping argument.', page)
        self.assertRegex(RS.engine_table(RS.Html(c), c, c.tabs['l']), r'<td\b[^>]*>Linkage score</td><td\b[^>]*>0\.50</td>')
        empty = self.build(helpers=0)
        page = RS.render_special(empty, empty.tabs['l'])
        self.assertNotIn('id="helping"', page, 'an empty part is not shown')
        self.assertIn('Add a necessary helping argument', page)

if __name__ == '__main__':
    unittest.main()
