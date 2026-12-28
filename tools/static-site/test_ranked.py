"""Every table on a page is in the order of the number it shows: what is alike on two pages is the form, and what differs is
what rises to the top of each on its scores (docs/BELIEF_PAGE_RULES.md, Rule 8).

The site here files the lowest first in every table, so a table left in the order filed comes out upside down. The same
rule is held on the live tables in test_render.py."""
import contextlib, html, io, os, re, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ise_tables as IT

# a claim whose source settles it one way or the other, and one nobody has argued: 0.05, 0.50 and 0.95
LOW, MID, HIGH = dict(etype='statistics', erq='3', erp='0'), {}, dict(etype='statistics', erq='3', erp='100')
# (section, side as filed, the heading of its part, the heading of that side or None)
TABLES = [('falsify', 'agree', 'Falsifiability Test', 'Evidence that would strengthen'), ('falsify', 'disagree', 'Falsifiability Test', 'Evidence that would weaken'),
          ('assumption', 'agree', 'Foundational Assumptions', 'Required to Accept This Belief'), ('assumption', 'disagree', 'Foundational Assumptions', 'Required to Reject This Belief'),
          ('short_term', '', 'Short vs. Long-Term', 'Short-Term (0-2 years)'), ('long_term', '', 'Short vs. Long-Term', 'Long-Term (5+ years)'),
          ('shared_interest', '', 'Shared and Conflicting Interests', None), ('motive', 'agree', 'Advertised vs. Actual Motivations', 'Supporters'),
          ('compromise', '', 'Best Compromise Solutions', None),
          ('alternative', 'agree', 'Best Alternative to a Negotiated Agreement', 'Supporters'), ('alternative', 'disagree', 'Best Alternative to a Negotiated Agreement', 'Opponents'),
          ('obstacle', 'agree', 'Primary Obstacles to Resolution', 'For supporters'), ('obstacle', 'disagree', 'Primary Obstacles to Resolution', 'For opponents'),
          ('bias', 'agree', 'Biases', 'Affecting Supporters'), ('bias', 'disagree', 'Biases', 'Affecting Opponents'),
          ('law', 'agree', 'Legal Framework', 'Supporting Laws'), ('law', 'disagree', 'Legal Framework', 'Contradicting Laws'),
          ('upstream', 'agree', 'Upstream (More General)', 'Support'), ('downstream', 'disagree', 'Downstream (More Specific)', 'Oppose'),
          ('person', 'agree', 'People on the Record', 'On record agreeing'), ('person', 'disagree', 'People on the Record', 'On record disagreeing'),
          ('criterion', '', 'Objective Criteria', None), ('similar', 'extreme', 'Similar Beliefs', 'More extreme')]


def site():
    pages = [dict(key='a', kind='belief', text='Cities should plant more street trees.', topic='t'),
             dict(key='b', kind='belief', text='Cities should widen their sidewalks.', topic='t', **HIGH),
             dict(key='d', kind='belief', text='Cities should pave their parks.', topic='t', **LOW),
             dict(key='r', kind='claim', text='Shade cools the street beneath it.', parent='a'),
             dict(key='rl', kind='linkage', parent='a', x='r', y='a', type='Argument', direction='Supports'),
             dict(key='h1', kind='claim', text='A cooler street is worth having.', parent='rl'),
             dict(key='h2', kind='claim', text='Street trees shade the street.', parent='rl'),
             dict(key='h3', kind='claim', text='Young trees cast little shade.', parent='h2'),
             dict(key='i', kind='interest', text='Residents want cool streets in summer.', parent='a'),
             dict(key='w', kind='media', text='The Shaded Street.', type='Book'), dict(key='w2', kind='media', text='The Wide Street.', type='Book'),
             dict(key='w3', kind='media', text='The Loud Street.', type='Book'),
             *[dict(key=f'q{i}', kind='claim', text=f'The book {what}.', parent=w, **HIGH) for i, (what, w) in enumerate((('misreads its figures', 'w'), ('counts every tree', 'w2'), ('changed the law', 'w3')))],
             dict(key='oa', kind='claim', text='Trees crack pavements.', parent='a', **LOW), dict(key='ob', kind='claim', text='Wide sidewalks narrow the road.', parent='b', **HIGH)]
    # the same reason is listed on the belief that reads lowest first, and on the one that reads highest last
    edges = [dict(page='d', section='argument', side='disagree', claim='r'), dict(page='a', section='argument', side='agree', claim='r', link='rl'),
             dict(page='b', section='argument', side='agree', claim='r'), dict(page='a', section='interest', side='agree', claim='i'),
             dict(page='a', section='cba', side='disagree', claim='oa', category='dollars', magnitude='10'),
             dict(page='rl', section='assumption', side='agree', claim='h1'), dict(page='rl', section='assumption', side='agree', claim='h2'),
             dict(page='h2', section='argument', side='disagree', claim='h3'),
             dict(page='a', section='argument', side='disagree', claim='oa'), dict(page='b', section='argument', side='disagree', claim='ob'),
             dict(page='a', section='media', side='agree', claim='w'), dict(page='b', section='media', side='agree', claim='w'),
             dict(page='a', section='media', side='agree', claim='w2'), dict(page='a', section='media', side='agree', claim='w3'),
             dict(page='w', section='argument', side='disagree', claim='q0'), dict(page='w2', section='argument', side='agree', claim='q1'),
             dict(page='w3', section='impact', side='agree', claim='q2'),
             dict(page='a', section='value', extra='value: Untyped | srank: 1 | why: Nobody has ranked it for the other side.'),
             dict(page='a', section='value', extra='value: Comfort | srank: 1 | orank: 2 | why: Close.'),
             dict(page='a', section='value', extra='value: Thrift | srank: 4 | orank: 1 | why: Far apart.')]
    for n, (sec, side, _, _) in enumerate(TABLES):
        for i, (what, read) in enumerate((('lowest', LOW), ('middling', MID), ('highest', HIGH))):
            pages.append(dict(key=f's{n}-{i}', kind='claim', text=f'Street {n} is the {what} of these.', parent='a', **read))
            edges.append(dict(page='a', section=sec, side=side, claim=f's{n}-{i}', **({'source': 'City record, 2020'} if sec in ('person', 'law') else {}),
                              **({'extra': 'actual: Prices.'} if sec == 'motive' else {})))
    # one criterion and one definition with no page of their own: their cell is blank, so they come last though they were filed first
    edges.insert(0, dict(page='a', section='criterion', text='A yardstick with no page yet.'))
    edges.insert(0, dict(page='a', section='definition', extra='term: Blank | definition: A term no page argues.'))
    for i, (term, read) in enumerate((('Low', LOW), ('High', HIGH))):
        pages.append(dict(key=f'def{i}', kind='claim', text=f'{term} is what this word means.', parent='a', **read))
        edges.append(dict(page='a', section='definition', claim=f'def{i}', extra=f'term: {term} | definition: The meaning of {term.lower()}.'))
    # three tables with an order of their own: a wording argued the same first, the oldest record first, the parts of the logical form as typed
    pages += [dict(key='eq', kind='equivalence', parent='a', x='s22-0', y='a'), dict(key='e1', kind='claim', text='A mayor asked for trees in 1950.', parent='a', **HIGH),
              dict(key='e2', kind='claim', text='A king planted trees in 1650.', parent='a', **LOW), dict(key='c1', kind='claim', text='Streets are too hot.', parent='a', **LOW),
              dict(key='c2', kind='claim', text='Trees cool them.', parent='a', **HIGH)]
    for e in edges:
        if e.get('claim') == 's22-0': e['equiv'] = 'eq'
    edges += [dict(page='a', section='person', side='agree', claim='e1', source='City record', extra='earliest: 1950'),
              dict(page='a', section='person', side='agree', claim='e2', source='Royal record', extra='earliest: 1650'),
              dict(page='a', section='component', claim='c1', extra='type: Empirical | lb: N'), dict(page='a', section='component', claim='c2', extra='type: Causal | lb: N')]
    d = tempfile.mkdtemp(prefix='ranked-')
    IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Streets', parent='', definition='', scope='', axis='')])
    return d


class TestATableIsInTheOrderOfTheNumberItShows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.RS, cls.src, cls.out = RS, site(), tempfile.mkdtemp(prefix='ranked-out-')
        for d in (cls.src, cls.out): cls.addClassCleanup(shutil.rmtree, d, True)
        with contextlib.redirect_stdout(io.StringIO()): cls.c, cls.broken = RS.build(cls.src, cls.out)

    def part(self, page, heading, side=None, folder='p'):
        """The words of the first cell of each line of a table: the first table after `heading`, or after `side` below it."""
        with open(os.path.join(self.out, folder, page + '.html'), encoding='utf-8') as fh: h = fh.read()
        at = lambda words, start: re.compile(r'<h[2-5]\b[^>]*>(?:<span>)?' + re.escape(html.escape(words, quote=False))).search(h, start)
        found = at(heading, 0)
        self.assertIsNotNone(found, f'{page} has no part headed {heading}')
        if side:
            found = at(side, found.end())
            self.assertIsNotNone(found, f'{page}: {heading} has no side headed {side}')
        table = re.compile(r'<table\b.*?</table>', re.S).search(h, found.end()).group(0)
        cells = [re.search(r'<td class="t">(.*?)</td>', line, re.S) or re.search(r'<td>(.*?)</td>', line, re.S) for line in re.findall(r'<tr\b.*?</tr>', table, re.S)]
        return [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', c.group(1)))).strip() for c in cells if c]

    def test_the_site_builds_with_no_broken_link(self):
        self.assertEqual(self.broken, [])

    def test_a_table_that_shows_a_truth_beside_each_claim_puts_the_highest_first(self):
        for n, (sec, side, heading, of) in enumerate(TABLES):
            if sec in ('criterion', 'similar'): continue
            with self.subTest(section=sec, side=side):
                got = self.part('a', heading, of)
                want = [f'Street {n} is the {what} of these.' for what in ('highest', 'middling', 'lowest')]
                self.assertEqual([next((w for w in want if g.startswith(w)), g) for g in got], want)

    def test_a_criterion_or_a_definition_with_no_page_shows_no_number_and_comes_last(self):
        got = self.part('a', 'Objective Criteria')
        self.assertEqual([g.split(' of these')[0] for g in got[:3]], ['Street 21 is the highest', 'Street 21 is the middling', 'Street 21 is the lowest'])
        self.assertTrue(got[3].startswith('A yardstick with no page yet'), got)
        self.assertEqual(self.part('a', 'Definitions'), ['High', 'Low', 'Blank'])

    def test_values_go_by_the_gap_between_the_two_rankings_widest_first(self):
        self.assertEqual(self.part('a', 'Core Values Conflict'), ['Thrift', 'Comfort', 'Untyped'])

    def test_the_pages_that_list_a_claim_go_by_the_truth_beside_them(self):
        got = [g for g in self.part('r', 'Where This Page Is Used') if g.startswith('Cities')]
        self.assertEqual(got, ['Cities should widen their sidewalks.', 'Cities should plant more street trees.', 'Cities should pave their parks.'])

    def test_the_case_against_what_a_work_carries_goes_by_what_each_reason_weighs(self):
        self.assertEqual([g.split('.')[0] for g in self.part('w', 'The Strongest Case Against What It Carries')], ['Wide sidewalks narrow the road', 'Trees crack pavements'])

    def test_a_topics_works_go_by_influence_and_then_by_the_quality_shown(self):
        self.assertEqual(self.part('t', 'Best Media and Resources', folder='t'), ['The Loud Street.', 'The Wide Street.', 'The Shaded Street.'])

    def test_four_keep_an_order_of_their_own(self):
        """A wording with its equivalence argued stands before two that read truer; the oldest record first; the parts of the logical form as typed; and
        on a linkage page the helping argument that limits the linkage."""
        self.assertEqual([g.split(' of these')[0] for g in self.part('a', 'Similar Beliefs', 'More extreme')], ['Street 22 is the lowest', 'Street 22 is the highest', 'Street 22 is the middling'])
        self.assertEqual([g.split('.')[0] for g in self.part('a', 'Earliest Found', 'Earliest found agreeing')], ['A king planted trees in 1650', 'A mayor asked for trees in 1950'])
        self.assertEqual([g.split('.')[0] for g in self.part('a', 'Logical Anatomy')], ['Streets are too hot', 'Trees cool them'])
        self.assertEqual([g.split('.')[0] for g in self.part('rl', self.RS.HELPING.title())], ['Street trees shade the street', 'A cooler street is worth having'])

    def test_a_tie_keeps_the_order_filed_and_goes_by_the_two_decimals_shown(self):
        truth = {'x': 0.501, 'y': 0.504, 'z': 0.62}
        c = type('C', (), {'pg': lambda self, pid, default: truth.get(pid, default)})()
        was = [dict(id='x'), dict(id='y'), dict(text='no page'), dict(id='z')]
        page = self.RS.is_page
        try:
            self.RS.is_page = lambda pid: pid in truth
            self.assertEqual([d.get('id') for d in self.RS.truth_order(c, was)], ['z', 'x', 'y', None])
            self.assertEqual([d.get('id') for d in self.RS.truth_order(c, was[2:3] + was[:2] + was[3:], blank=True)], ['z', 'x', 'y', None])
        finally: self.RS.is_page = page


if __name__ == '__main__': unittest.main()
