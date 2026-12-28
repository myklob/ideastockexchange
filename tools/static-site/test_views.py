"""Tests for views.py and the list pages built on it: scores, costs and benefits, and conflict resolution.

A view is the same beliefs read for a different question, so the thing to hold it to is that it never says
anything the belief page does not. These check the arithmetic the views share (the two parts of a truth score,
a belief's importance, linkage per use, the categories a cost or benefit is filed under and what is allowed to
add up) on a corpus small enough to work out by hand, and then that the pages print it.
"""
import os, re, shutil, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ise_tables as IT
import views as V


def text(h):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h))


def corpus():
    """Two beliefs. `a` has everything a view reads: a sourced reason, a sourced finding, a prediction with a date,
    costs and benefits in three units, an interest on each side, a shared interest, a compromise, what each side
    would do with no agreement and a ranked value. `b` has one unsourced reason and nothing else, so every view has a belief it has nothing for."""
    pages = [dict(key='a', kind='belief', text='Cities should plant more trees.', topic='t'),
             dict(key='b', kind='belief', text='Cities should pave their parks.', topic='t'),
             dict(key='r1', kind='claim', text='Trees cool the streets beneath them.', parent='a', etype='statistics', erq='3', erp='100'),
             dict(key='r2', kind='claim', text='Trees cost money to water and prune.', parent='a'),
             dict(key='e1', kind='claim', text='Shaded streets measure cooler than bare ones.', parent='a', etype='rct', erq='2', erp='100'),
             dict(key='p1', kind='claim', text='Planted blocks will read cooler within five years.', parent='a'),
             dict(key='k1', kind='claim', text='Cooler streets reduce heat illness.', parent='a'),
             dict(key='k2', kind='claim', text='Shade lowers summer power bills.', parent='a'),
             dict(key='k3', kind='claim', text='Crews must water every tree for three years.', parent='a'),
             dict(key='k4', kind='claim', text='Roots lift pavements.', parent='a'),
             dict(key='i1', kind='interest', text='Residents need cool streets in summer.', parent='a'),
             dict(key='i2', kind='interest', text='Taxpayers need city budgets that hold.', parent='a'),
             dict(key='sh', kind='claim', text='Both sides want streets people can walk in July.', parent='a'),
             dict(key='cp', kind='claim', text='Plant only where the city already waters.', parent='a'),
             dict(key='ba', kind='claim', text='Residents can plant their own yards if the city will not pay.', parent='a'),
             dict(key='bd', kind='claim', text='Taxpayers can vote the tree budget down.', parent='a'),
             dict(key='be', kind='claim', text='Taxpayers can move to a town with lower taxes.', parent='a', etype='statistics', erq='3', erp='0'),
             dict(key='s1', kind='claim', text='Parks cost more to keep than pavement.', parent='b')]
    edges = [dict(page='a', section='argument', side='agree', claim='r1'), dict(page='a', section='argument', side='disagree', claim='r2'),
             dict(page='a', section='evidence', side='agree', claim='e1', source='City survey, 2020'),
             dict(page='a', section='prediction', side='agree', claim='p1', deadline='By December 31, 2031; the city heat map'),
             dict(page='a', section='cba', side='agree', claim='k1', category='heat-related deaths avoided', magnitude='10'),
             dict(page='a', section='cba', side='agree', claim='k2', category='dollars a year', magnitude='4000'),
             dict(page='a', section='cba', side='disagree', claim='k3', category='dollars a year', magnitude='1000'),
             dict(page='a', section='cba', side='disagree', claim='k4', category='cracked slabs', magnitude='30'),
             dict(page='a', section='interest', side='agree', claim='i1'), dict(page='a', section='interest', side='disagree', claim='i2'),
             dict(page='a', section='shared_interest', claim='sh', extra='direction: Start with the hottest blocks.'),
             dict(page='a', section='compromise', claim='cp', extra='premise: Watering is the cost. | difficult: It leaves out the poorest blocks.'),
             dict(page='a', section='value', extra='value: Thrift | srank: 3 | orank: 1 | why: Opponents count the upkeep first.'),
             dict(page='a', section='alternative', side='disagree', claim='be'), dict(page='a', section='alternative', side='disagree', claim='bd'),
             dict(page='a', section='alternative', side='agree', claim='ba'),
             dict(page='b', section='argument', side='agree', claim='s1'),
             # the same reason, used a second time on another belief: its linkage belongs to each use
             dict(page='b', section='argument', side='disagree', claim='r1')]
    d = tempfile.mkdtemp(prefix='views-')
    IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='')])
    return d


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.RS = RS
        cls.src, cls.out = corpus(), tempfile.mkdtemp(prefix='views-out-')
        cls.c, cls.broken = RS.build(cls.src, cls.out)
        cls.a, cls.b = cls.c.tabs['a'], cls.c.tabs['b']

    @classmethod
    def tearDownClass(cls):
        for d in (cls.src, cls.out): shutil.rmtree(d, ignore_errors=True)

    def page(self, name):
        with open(os.path.join(self.out, name), encoding='utf-8') as fh: return fh.read()


class TestATruthScoreHasTwoParts(Site):

    def test_each_part_is_the_truth_rule_on_part_of_the_rows(self):
        """The page names no source, so its one starting point (0.5 with weight k = 1) sits in logical validity and
        verification is the plain share of what was checked."""
        s = self.c.stats(self.a); tp = V.truth_parts(self.c, self.a)
        self.assertGreater(s['pro'], 0, 'the fixture has no reason that carries weight, so nothing here is tested')
        self.assertGreater(s['supp'], 0, 'the fixture has no finding that carries weight')
        seen_for, seen_against = s['pos'] - s['pro'], s['neg'] - s['con']
        self.assertAlmostEqual(tp['validity'], (s['pro'] + 0.5) / (s['pro'] + s['con'] + 1))
        self.assertAlmostEqual(tp['w_validity'], s['pro'] + s['con'] + 1)
        self.assertAlmostEqual(tp['verification'], seen_for / (seen_for + seen_against))
        self.assertAlmostEqual(tp['w_verification'], seen_for + seen_against)
        self.assertTrue(tp['argued'] and tp['verified'])

    def test_the_truth_score_is_the_weighted_average_of_its_two_parts(self):
        """The owner's rule (December 2026): the score is a combination of logical validity and verification, so it
        cannot be lower than both or higher than both, and it follows from the two numbers shown before it."""
        s = self.c.stats(self.a); tp = V.truth_parts(self.c, self.a)
        self.assertNotAlmostEqual(tp['validity'], tp['verification'], msg='the two parts agree, so between them tests nothing')
        lo, hi = sorted((tp['validity'], tp['verification']))
        self.assertLess(lo, s['truth']); self.assertLess(s['truth'], hi)
        wa, wv = tp['w_validity'], tp['w_verification']
        self.assertAlmostEqual(s['truth'], (wa * tp['validity'] + wv * tp['verification']) / (wa + wv))
        self.assertAlmostEqual(s['truth'], (s['pos'] + 0.5) / (s['pos'] + s['neg'] + 1), msg='weighting moved the published number')
        self.assertAlmostEqual(s['pos'], s['pro'] + s['supp'] + max(0.0, s['pred']))

    def test_no_page_reads_outside_its_two_parts(self):
        seen = 0
        for p in self.c.specs:
            tp = V.truth_parts(self.c, p)
            if tp['validity'] is None: continue
            t = self.c.stats(p)['truth']; seen += 1
            parts = [tp[k] for k, w in (('validity', 'w_validity'), ('verification', 'w_verification')) if tp[w] > 0] or [tp['validity'], tp['verification']]
            self.assertGreaterEqual(t, min(parts) - 1e-12, p); self.assertLessEqual(t, max(parts) + 1e-12, p)
        self.assertGreater(seen, 2, 'no belief or claim page was checked')

    def test_a_part_with_nothing_behind_it_is_its_starting_point_and_says_so(self):
        tp = V.truth_parts(self.c, self.c.tabs['s1'])
        self.assertEqual((tp['validity'], tp['verification']), (0.5, 0.5))
        self.assertFalse(tp['argued'] or tp['verified'])

    def test_an_objection_that_holds_up_lowers_logical_validity_and_nothing_else(self):
        tp = V.truth_parts(self.c, self.b)
        self.assertLess(tp['validity'], 0.5, 'a sourced reason to disagree should pull the reasons-only score down')
        self.assertEqual(tp['verification'], 0.5); self.assertFalse(tp['verified'])

    def test_a_page_that_declares_its_source_is_verified_from_where_it_starts(self):
        r1 = self.c.tabs['r1']; tp = V.truth_parts(self.c, r1)
        self.assertTrue(tp['verified'])
        self.assertAlmostEqual(tp['verification'], self.c.truth(r1))
        self.assertGreater(tp['verification'], 0.9)
        self.assertEqual(tp['validity'], 0.5, 'a source is evidence, not argument')

    def test_the_parts_never_reach_the_scorer(self):
        before = {p: self.c.truth(p) for p in self.c.specs}
        for p in self.c.specs: V.truth_parts(self.c, p); V.importance(self.c, p) if self.c.kind(p) in ('belief', 'claim') else None
        self.assertEqual(before, {p: self.c.truth(p) for p in self.c.specs})


class TestImportanceAndLinkage(Site):

    def test_a_belief_reads_the_most_valid_interest_listed_on_it(self):
        im = V.importance(self.c, self.a)
        self.assertEqual(im['listed'], 2)
        self.assertEqual(im['value'], max(self.c.truth(self.c.tabs[k]) for k in ('i1', 'i2')))
        self.assertFalse(im['argued'], 'nothing is argued on either interest, so the number is still its start')

    def test_a_belief_with_no_interest_has_no_importance_rather_than_a_constant(self):
        self.assertIsNone(V.importance(self.c, self.b))

    def test_linkage_belongs_to_each_use_of_a_claim(self):
        idx = V.supports_index(self.c)
        uses = V.supports(self.c, self.c.tabs['r1'], idx)
        self.assertEqual({(u['page'], u['role']) for u in uses}, {(self.a, 'reason to agree'), (self.b, 'reason to disagree')})
        for u in uses:
            self.assertEqual((u['link'], u['imp']), (1, 0.5)); self.assertIsNone(u['link_page']); self.assertIsNone(u['imp_page'])
        self.assertEqual(V.supports(self.c, self.a, idx), [], 'a belief nobody lists as a reason supports nothing')


class TestCostsAndBenefitsAreFiledByUnit(unittest.TestCase):

    def test_what_the_number_counts_comes_before_what_the_row_is_about(self):
        for unit, want in (('dollars a year of youth mental health funding diverted', 'Money'),
                           ('billion euros a year', 'Money'),
                           ('heat-related deaths avoided', 'Lives'),
                           ('hours per official per year of compliance time saved', 'Time'),
                           ('months of household expenses saved', 'Time'),
                           ('wolves killed by people in a year', 'Environment'),
                           ('percentage points of public trust in Congress', 'Trust'),
                           ('percent of potential candidates deterred', 'Freedom'),
                           ('new type 2 diabetes cases avoided per year', 'Health'),
                           ('satellites launched per year', 'Innovation'),
                           ('percentage points of unemployment', 'Money'),
                           ('jobs lost', 'Money'),
                           ('percent reduction in writing cost per book', 'Money'),
                           ('percentage points of probability of a NATO-Russia war', 'Security'),
                           ('square kilometers returned to Ukrainian control', 'Security'),
                           ('percentage-point reduction in votes cast by a member holding stock in the affected industry', 'Government'),
                           ('judges confirmed per year', 'Government'),
                           ('percentile points of test score', 'Education'),
                           ('average national television viewers per WNBA game', 'Culture and sport'),
                           ('Olympic gold medals won per cycle', 'Culture and sport')):
            self.assertEqual(V.category_of(unit), want, unit)

    def test_a_rate_at_the_end_of_a_unit_is_not_time(self):
        self.assertEqual(V.category_of('widgets per year'), 'Other')
        self.assertEqual(V.category_of('years of Senate seniority'), 'Time')

    def test_a_unit_the_list_does_not_know_is_other_and_never_guessed(self):
        for unit in ('cracked slabs', 'screenings', 'diners surprised by a menu category'):
            self.assertEqual(V.category_of(unit), 'Other')
        for unit in ('', '  ', None):
            self.assertEqual(V.category_of(unit), '', 'a cost whose unit nobody typed is filed as if it had one')

    def test_every_rule_names_a_category_that_has_a_meaning(self):
        for name, when, words, where in V.RULES:
            self.assertIn(name, V.CATEGORY_MEANING); self.assertIn(where, ('anywhere', 'start'))
            self.assertTrue(when and V.rule_words(words))
        self.assertEqual(V.CATEGORY_NAMES[-1], V.OTHER)
        self.assertEqual(set(V.CATEGORY_NAMES) - {V.OTHER}, {name for name, *_ in V.RULES}, 'a category is named that no rule can file a row under')

    def test_an_earlier_rule_wins_and_a_word_inside_a_hyphenated_word_is_not_a_match(self):
        self.assertEqual(V.category_of('mid-budget theatrical releases a year'), 'Culture and sport', 'mid-budget is not a budget')
        self.assertEqual(V.category_of('consumer protection rules on game monetization blocked or weakened'), 'Trust')
        self.assertEqual(V.category_of('percentage points of voters reporting they have enough information to judge'), 'Trust')
        self.assertEqual(V.category_of('dollars a year in WNBA media rights and ticket revenue'), 'Money', 'a currency outranks what the row is about')


class TestTotalsAddOnlyWhatShares_A_Unit(Site):

    def test_rows_are_filed_and_priced_in_their_own_unit(self):
        rows = V.cba_rows(self.c, self.a)
        got = {self.c.key[r['row']['id']]: (r['side'], r['category'], r['unit']) for r in rows}
        self.assertEqual(got, {'k1': ('benefit', 'Lives', 'heat-related deaths avoided'), 'k2': ('benefit', 'Money', 'dollars a year'),
                               'k3': ('cost', 'Money', 'dollars a year'), 'k4': ('cost', 'Other', 'cracked slabs')})
        for r in rows: self.assertAlmostEqual(r['ev'], float(r['row']['magnitude']) * r['likelihood'])

    def test_a_category_in_one_unit_has_a_net_and_the_counts_always_add(self):
        tot = {t['category']: t for t in V.category_totals(V.cba_rows(self.c, self.a))}
        self.assertEqual(list(tot), ['Money', 'Lives', 'Other'], 'categories are listed in the published order, empty ones left out')
        m = tot['Money']
        self.assertEqual((m['benefits']['n'], m['costs']['n']), (1, 1))
        self.assertEqual(m['net'][0], 'dollars a year')
        self.assertAlmostEqual(m['net'][1], 4000 * 0.5 - 1000 * 0.5)
        self.assertEqual((tot['Lives']['benefits']['n'], tot['Lives']['costs']['n']), (1, 0))

    def test_a_net_needs_an_estimate_on_both_sides(self):
        row = lambda side, ev: dict(side=side, category='Money', unit='dollars a year', ev=ev, likelihood=0.5)
        for rows, net in (([row('benefit', 10.0)], None), ([row('benefit', 10.0), row('cost', None)], None), ([row('benefit', None), row('cost', 4.0)], None),
                          ([row('benefit', 10.0), row('benefit', None), row('cost', 4.0)], 6.0), ([row('benefit', None)], None)):
            got = V.category_totals(rows)[0]['net']
            self.assertEqual(got and got[1], net, rows)

    def test_two_units_in_one_category_print_no_total(self):
        rows = [dict(side='benefit', category='Money', unit='dollars a year', ev=10.0, likelihood=0.5),
                dict(side='cost', category='Money', unit='euros a year', ev=4.0, likelihood=0.5),
                dict(side='cost', category='Money', unit='euros a year', ev=None, likelihood=0.5)]
        t = V.category_totals(rows)[0]
        self.assertIsNone(t['net'], 'dollars and euros were added together')
        self.assertEqual(t['units'], ['dollars a year', 'euros a year'])
        self.assertEqual((t['costs']['n'], t['costs']['priced']), (2, 1))
        self.assertAlmostEqual(t['costs']['expected'], 1.0)

    def test_the_most_likely_row_is_by_likelihood_and_size_never_breaks_a_tie(self):
        rows = [dict(side='benefit', likelihood=0.5, ev=1e9, unit='x'), dict(side='benefit', likelihood=0.7, ev=None, unit='y'),
                dict(side='benefit', likelihood=0.7, ev=2.0, unit='z'), dict(side='cost', likelihood=0.9, ev=1.0, unit='x')]
        self.assertEqual(V.most_likely(rows, 'benefit')['unit'], 'z', 'the likeliest row with an estimate leads')
        self.assertEqual(V.most_likely(rows, 'cost')['unit'], 'x')
        self.assertIsNone(V.most_likely([], 'benefit'))


class TestTheConflictView(Site):

    def test_each_side_is_led_by_its_highest_validity_times_drives(self):
        sd = V.sides(self.c, self.a)
        self.assertEqual((self.c.key[sd['lead_for']['interest']], self.c.key[sd['lead_against']['interest']]), ('i1', 'i2'))
        self.assertAlmostEqual(sd['lead_for']['score'], sd['lead_for']['validity'] * sd['lead_for']['drives'])
        self.assertAlmostEqual(sd['share'], 0.5)
        self.assertIsNone(sd['lead_for']['drives_page'], 'no driver page exists, so drives reads its labelled constant')

    def test_a_belief_with_nothing_mapped_has_no_sides(self):
        sd = V.sides(self.c, self.b)
        self.assertIsNone(sd['lead_for']); self.assertIsNone(sd['lead_against']); self.assertIsNone(sd['share'])

    def test_a_compromise_is_read_beside_the_best_alternative_of_each_side(self):
        """Of the two things opponents could do with no agreement, the one its own source says does not happen is not their best."""
        best = V.conflict(self.c, self.a)['alternatives']
        self.assertEqual({side: self.c.key[d['id']] for side, (d, t) in best.items()}, {'agree': 'ba', 'disagree': 'bd'})
        self.assertLess(self.c.truth(self.c.tabs['be']), self.c.truth(self.c.tabs['bd']))
        self.assertEqual(V.conflict(self.c, self.b)['alternatives'], {'agree': None, 'disagree': None})

    def test_the_belief_page_shows_them_after_the_compromises_supporters_on_the_left(self):
        head = r'<h4\b[^>]*>Best Alternative to a Negotiated Agreement</h4>'
        h = self.page('p/a.html'); part = h[re.search(head, h).start():]
        self.assertLess(re.search(r'<h4\b[^>]*>Best Compromise Solutions</h4>', h).start(), re.search(head, h).start())
        left, right = part.index('>Supporters</h5>'), part.index('>Opponents</h5>')
        ends = part.index('A compromise holds only if it beats both.')
        self.assertLess(left, right)
        self.assertIn('Residents can plant their own yards', part[left:right])
        self.assertIn('Taxpayers can vote the tree budget down', part[right:ends])
        self.assertNotRegex(self.page('p/b.html'), head, 'a page nobody has listed one on announces the empty part')
        self.assertIn('id="add-alternative"', self.page('p/b.html'), 'a page nobody has listed one on has no way to list the first')

    def test_no_score_reads_them(self):
        """The same tables with the three entries taken off: every Score and truth score is what it was."""
        d = tempfile.mkdtemp(prefix='views-without-')
        try:
            pages, edges = IT.read_csv(self.src)
            IT.write_csv(pages, [e for e in edges if e.get('section') != 'alternative'], d, topics=IT.read_topics(self.src))
            was = self.RS.Corpus(d, 'without'); read = 0
            for key, pid in self.c.tabs.items():
                if self.c.kind(pid) not in ('belief', 'claim'): continue
                self.assertEqual(self.c.score(pid), was.score(was.tabs[key]), key); self.assertEqual(self.c.truth(pid), was.truth(was.tabs[key]), key); read += 1
            self.assertGreater(read, 10)
        finally: shutil.rmtree(d, ignore_errors=True)

    def test_the_three_parts_are_read_off_the_belief_page(self):
        x = V.conflict(self.c, self.a)
        self.assertEqual((len(x['shared']), len(x['compromises']), x['values']), (1, 1, 1))
        self.assertEqual(self.c.key[x['best_compromise'][0]['id']], 'cp')
        self.assertEqual(x['ease'], self.c.stats(self.a)['ease'])
        self.assertEqual(x['value_gap'], 2.0)
        self.assertEqual(x['dispute'], self.c.stats(self.a)['dispute'])


class TestTheListPages(Site):
    VIEWS = ('all', 'costs', 'invest', 'bets', 'resolve', 'motives', 'gain', 'factors')

    def test_every_view_is_built_links_the_others_and_no_link_is_broken(self):
        self.assertEqual(self.broken, [])
        for name in self.VIEWS:
            h = self.page(name + '.html')
            self.assertIn('class="views"', h, f'{name}.html does not carry the line that joins the views')
            for other, _ in self.RS.VIEWS:
                if other != name + '.html': self.assertIn(f'href="{other}"', h, f'{name}.html does not link {other}')
            self.assertIn('method.html', h, f'{name}.html does not link the method')
            self.assertIsNone(re.search(r'<th(?=[\s>])(?![^>]*scope=)[^>]*>', h), f'{name}.html has a header without scope')
            self.assertNotIn('\u2014', h, f'{name}.html uses an em dash')

    def test_the_home_page_and_the_build_carry_what_both_merged_changes_added(self):
        """Two changes to the home page's cards and to the list of pages a build writes were once merged by keeping
        both in full, which left the generator unreadable and the site unpublished. Each added something the other
        did not have: the card that leads to the five views, and the short rankings with the page about the site."""
        h = self.page('index.html')
        doors = re.search(r'<ul\b[^>]*class="doors"[^>]*>.*?</ul>', h, re.S)
        self.assertIsNotNone(doors, 'the home page has lost the card that leads to the five views')
        for name in ('all', 'costs', 'invest', 'bets', 'resolve'): self.assertIn(f'href="{name}.html"', doors.group(0))
        at = [h.find(f'<span>{card}</span>') for card in ('Search', 'Lists of every belief', 'Highest scoring beliefs')]
        self.assertTrue(all(i > 0 for i in at), 'a card is missing from the home page')
        self.assertEqual(at, sorted(at), 'the five views sit after Search and before the best-argued beliefs')
        self.assertNotIn('<span>Best beliefs</span>', h, 'the list was renamed Highest scoring beliefs')
        for name in ('short', 'about') + self.VIEWS:
            self.assertTrue(os.path.exists(os.path.join(self.out, name + '.html')), f'{name}.html was not written')

    def test_the_conflict_view_names_its_three_parts_on_each_of_them(self):
        for name in ('resolve', 'motives', 'gain', 'factors'):
            h = self.page(name + '.html')
            self.assertEqual(len(re.findall(r'<p class="views">', h)), 2, f'{name}.html should carry the lists and, under them, the three parts')
            for other, label in self.RS.RESOLVE_PARTS:
                if other != name + '.html': self.assertRegex(h, rf'<a href="{other}"[^>]*>{label}</a>')

    def test_a_line_of_links_is_links_and_nothing_else(self):
        """The owner's direction, December 2026: "people don't care about the ways, just have boring simple links".
        The line once opened with a label ("The same beliefs, five ways", "This belief, five ways"), and a belief
        page carried it twice, once for the page and once for every belief, the same five words on both."""
        seen = 0
        for name in self.VIEWS + ('p/a', 'p/b'):
            h = self.page(name + '.html')
            lines = re.findall(r'<p class="views">(.*?)</p>', h, re.S)
            if name in self.VIEWS: self.assertTrue(lines, f'{name}.html has no line of links')
            for line in lines:
                seen += 1
                rest = re.sub(r'<a\b[^>]*>.*?</a>|<strong>.*?</strong>', '', line, flags=re.S)
                self.assertEqual(rest.replace('·', '').strip(), '', f'{name}.html puts something besides links in its line of links')
                said = [text(a or b) for a, b in re.findall(r'<a\b[^>]*>(.*?)</a>|<strong>(.*?)</strong>', line, re.S)]
                self.assertEqual(len(said), len(set(said)), f'{name}.html links the same words twice in one line')
        self.assertGreaterEqual(seen, 12)
        for name in self.VIEWS + ('p/a', 'p/b', 'index', 'about'):
            self.assertNotRegex(text(self.page(name + '.html')), r'(?i)\bfive ways\b', f'{name}.html still talks about five ways')

    def test_the_scores_page_gives_each_score_a_column_and_each_use_of_a_claim_a_line(self):
        # the list is a file for each kind of page, a hundred to a file: read all of it, as Next would lead a reader
        files, name = [], 'all.html'
        while name:
            files.append(self.page(name))
            nxt = re.search(r'<a rel="next" href="([^"]+)"', files[-1])
            name = nxt.group(1) if nxt else None
        self.assertGreater(len(files), 1, 'the claims have no list of their own after the beliefs')
        h = files[0]
        table = re.search(r'<table\b[^>]*id="all".*?</table>', h, re.S)
        self.assertIsNotNone(table, 'the Scores page has lost its table')
        heads = [text(x).strip() for x in re.findall(r'<th\b[^>]*>(.*?)</th>', table.group(0), re.S)]
        for head in ('Score', 'Truth', 'Importance'): self.assertIn(head, heads)
        # the owner's words for the two parts of a truth score: one is argument-based, the other test-based
        self.assertIn('Logical validity argument-based', heads)
        self.assertIn('Verification test-based', heads)
        rows = [r for page in files for r in re.findall(r'<tr><td class="u"[^>]*>[^<]*</td><td class="t"><a href="p/[^"]+">(.*?)</a>(.*?)</tr>', page, re.S)]
        self.assertEqual(len(rows), len(self.c.specs), 'the list does not carry every page')
        # each cell names its column for the phone layout, and one no line of its file fills is hidden; the comparisons below
        # are on what the cells hold
        self.assertIn('<td hidden data-l="Importance"></td>', dict(rows)['Parks cost more to keep than pavement.'])
        by = {t: re.sub(r' data-l="[^"]*"', '', re.sub(r'<td hidden\b', '<td', rest)) for t, rest in rows}
        tp = V.truth_parts(self.c, self.a)
        a = by['Cities should plant more trees.']
        self.assertIn(f'<td class="sc">{self.RS.score_text(self.c, self.a)}</td>', a,
                      'the Score in the list is not the one the belief page leads with')
        # the two parts come first, each with its weight, and the truth score after them as the Total they give
        self.assertIn(f'<td class="part">{tp["validity"]:.2f}<small class="wt">weight {tp["w_validity"]:.2f}</small></td>'
                      f'<td class="part">{tp["verification"]:.2f}<small class="wt">weight {tp["w_verification"]:.2f}</small></td>'
                      f'<td class="total">{self.c.stats(self.a)["truth"]:.2f}</td>', a)
        top = re.search(r'<thead>(.*?)</thead>', table.group(0), re.S).group(1).split('</tr>')
        self.assertRegex(top[0], r'<th\b[^>]*colspan="3"[^>]*>.*?Truth', 'Truth is not the heading over its two parts and their total')
        under = [text(x).strip() for x in re.findall(r'<th\b[^>]*>(.*?)</th>', top[1], re.S)]
        self.assertEqual(under, ['Logical validity argument-based', 'Verification test-based', 'Total'])
        self.assertIn('<td><span class="g">0.50</span></td>', a, 'an importance nobody has argued is not marked as a starting value')
        self.assertIn('<td>1 and 1</td>', a, 'the reasons for and against are not counted')
        s1 = by['Parks cost more to keep than pavement.']
        self.assertIn('<td class="part"><span class="g">0.50</span><small class="wt">weight 1.00</small></td>'
                      '<td class="part"><span class="g">0.50</span><small class="wt">weight 0.00</small></td><td class="total">0.50</td><td></td>', s1,
                      'a claim with nothing behind either part, and no interest, shows two starting values and a blank')
        # a claim with no reasons filed has a blank there, never a count and never a word saying there are none
        self.assertIn('<td class="u"></td>', s1, 'a claim with no reasons filed shows something in that cell')
        self.assertNotRegex(s1, r'<td\b[^>]*>(?:none|0 and 0)</td>')
        b = by['Cities should pave their parks.']
        tb = V.truth_parts(self.c, self.b)
        self.assertIn(f'<td class="part">{tb["validity"]:.2f}<small class="wt">weight {tb["w_validity"]:.2f}</small></td>'
                      f'<td class="part"><span class="g">0.50</span><small class="wt">weight 0.00</small></td>'
                      f'<td class="total">{tb["validity"]:.2f}</td><td></td>', b,
                      'a belief argued but never tested shows its validity and a starting value for verification')
        r1 = by['Trees cool the streets beneath them.']
        self.assertEqual(r1.count('linkage <span class="g">1.00</span>'), 2, 'a claim used on two pages shows its linkage to each')
        for page, role in (('a', 'reason to agree'), ('b', 'reason to disagree')):
            self.assertRegex(r1, rf'Used on <a href="p/{page}\.html">[^<]+</a> as a {role}',
                             'a use does not name the page it is on and what the claim is there')

    def test_each_score_heading_leads_to_what_the_score_means(self):
        h = self.page('all.html')
        about = re.search(r'<section class="about" id="about">.*?</section>', h, re.S)
        self.assertIsNotNone(about, 'the Scores page does not say what its scores mean')
        heads = re.search(r'<thead>.*?</thead>', h, re.S).group(0)
        anchors = re.findall(r'<a href="#([^"]+)">', heads)
        self.assertGreaterEqual(len(anchors), 5, 'the column headings no longer lead anywhere')
        for anchor in anchors: self.assertIn(f'id="{anchor}"', about.group(0), f'the heading points at #{anchor}, which is not a note at the foot')
        words = text(about.group(0))
        self.assertIn('The argument-based score', words); self.assertIn('The test-based score', words)

    def test_the_cost_page_names_the_most_likely_rows_their_category_and_their_predicted_value(self):
        t = text(self.page('costs.html'))
        self.assertIn('Most likely benefit: Cooler streets reduce heat illness · Lives · predicted 5.00 heat-related deaths avoided', t)
        self.assertIn('Most likely cost: Crews must water every tree for three years · Money · predicted 500 dollars a year', t)
        self.assertIn('1 belief with no cost or benefit listed yet', t)
        h = self.page('costs.html')
        m = re.search(r'<section id="categories">.*?</section>', h, re.S)
        self.assertIsNotNone(m, 'no totals for each category')
        cats = re.findall(r'<td class="t"><strong>([^<]+)</strong>', m.group(0))
        self.assertEqual(cats, ['Money', 'Lives', 'Other'])
        self.assertNotIn('mixed units', m.group(0), 'the site-wide totals print a column that can only ever say mixed units')
        # priced in three units it has no single net, and a column that could only say so on every line is not drawn
        table = re.search(r'<table\b(?:(?!<table\b).)*?<td class="rk">1</td>.*?</table>', h, re.S).group(0)
        self.assertEqual([text(x).strip() for x in re.findall(r'<th\b[^>]*>(.*?)</th>', table, re.S)], ['#', 'Belief', 'Benefits', 'Costs', 'Categories'])
        self.assertNotIn('mixed units', table); self.assertNotIn('class="sc"', table, 'a belief priced in three units prints a single net')

    def test_the_belief_page_totals_its_own_rows_by_category(self):
        h = self.page('p/a.html')
        m = re.search(r'Totals for each category</h3>(<table\b.*?</table>)', h, re.S)
        self.assertIsNotNone(m)
        self.assertIn('Counted in: dollars a year.', m.group(1))
        self.assertIn('+1,500', m.group(1))
        self.assertIn('Category: <a href="../method.html#categories">Lives</a>', h)
        self.assertIn('<h3 class="sub">Net by unit</h3>', h)

    def test_who_is_for_and_against_names_people_and_the_interest_behind_each_side(self):
        h = self.page('motives.html'); t = text(h)
        self.assertRegex(h, r'<th\b[^>]*>Likely supporters, and their primary interest</th>')
        self.assertRegex(h, r'<th\b[^>]*>Likely opponents, and their primary interest</th>')
        self.assertIn('Residents and local communities', t); self.assertIn('Taxpayers', t)
        self.assertIn('Primary interest: Residents need cool streets in summer', t)
        self.assertIn('Primary interest: Taxpayers need city budgets that hold', t)
        self.assertIn('1 belief where neither side has an interest with a page of its own yet', t)
        self.assertIn('href="p/b.html#add-interest"', h, 'the belief nobody has mapped does not link the form that maps it')

    def test_mutual_gain_and_the_other_factors_print_what_the_page_holds(self):
        g = text(self.page('gain.html'))
        self.assertIn('Shared interest: Both sides want streets people can walk in July', g)
        self.assertIn('A direction both could take: Start with the hottest blocks.', g)
        self.assertIn('Best compromise: Plant only where the city already waters', g)
        self.assertIn('Rests on: Watering is the cost.', g)
        self.assertIn('Best alternative of supporters: Residents can plant their own yards if the city will not pay', g)
        self.assertIn('Best alternative of opponents: Taxpayers can vote the tree budget down', g)
        f = self.page('factors.html')
        self.assertRegex(f, r'<th\b[^>]*>Value gap</th>')
        self.assertIn('<td>2.00</td>', f)

    def test_a_belief_page_links_its_parts_in_the_owners_words(self):
        """The line under a belief's heading names the parts of the page in the owner's words, from his template of
        2026-03-30 ("Sections: Arguments | Evidence | Values | Interests | Assumptions | Criteria | Cost-Benefit |
        Resolution | Definitions"), each a link to that part and only to a part the page has. It once named the five
        lists of every belief instead (Scores, Costs and benefits, Investing, Betting, Conflict resolution), so a word
        on it opened a part headed otherwise, and the owner set those aside: "people don't care about the ways, just
        have boring simple links"."""
        self.assertEqual({t for t, _ in self.RS.BELIEF_PARTS},
                         {'Arguments', 'Evidence', 'Values', 'Interests', 'Assumptions', 'Criteria', 'Cost-Benefit', 'Resolution', 'Definitions'})
        seen = 0
        for key in ('a', 'b'):
            h = self.page(f'p/{key}.html')
            self.assertNotIn('<!--views-->', h)
            lines = re.findall(r'<p class="views">(.*?)</p>', h, re.S)
            self.assertLessEqual(len(lines), 1, f'{key} carries the line more than once')
            have = [(t, a) for t, a in self.RS.BELIEF_PARTS if f' id="{a}"' in h]
            if len(have) < 2:
                self.assertEqual(lines, [], f'{key} has one part and still carries a line to it')
                continue
            seen += 1
            got = [(t, a) for a, t in re.findall(r'<a href="#([^"]+)">(.*?)</a>', lines[0])]
            self.assertEqual(got, have, f'{key} does not link exactly the parts it has, in the order they come')
            self.assertNotIn('href="../', lines[0], f'{key} links the lists of every belief from its line')
        self.assertGreater(seen, 0, 'no belief page in the test corpus has two parts, so the line is untested')

    def test_a_list_links_a_beliefs_interests_only_where_the_page_has_them(self):
        """A belief page leaves its Interests section off until an interest or a value is listed. Sixteen beliefs
        were listed under conflict resolution with a link to that section all the same, so the link opened the top
        of the page and said nothing about why."""
        RS, a, b = self.RS, self.c.href(self.a), self.c.href(self.b)
        self.assertEqual(RS.at_interests(self.c, self.a), f'p/{a}#interests')
        self.assertEqual(RS.at_interests(self.c, self.b), f'p/{b}')
        self.assertRegex(self.page(f'p/{a}'), r'<section\b[^>]*\bid="interests"')
        self.assertNotRegex(self.page(f'p/{b}'), r'\bid="interests"', 'the page with no interest listed now has the section')
        for name in ('factors.html', 'resolve.html'):
            h = self.page(name)
            self.assertIn(f'href="p/{a}#interests"', h, f'{name} does not open the belief at its interests')
            self.assertIn(f'href="p/{b}"', h, f'{name} does not list the belief with no interests, so this checks nothing')
            self.assertNotIn(f'href="p/{b}#interests"', h, f'{name} links a part of a page that is not there')

    def test_the_link_check_reads_the_part_of_the_page_a_link_names(self):
        """The control for the check above: put the dead links back and the build has to name each one. Until it
        read past the '#', the build called every link to a page that exists sound, whatever part it named."""
        RS, real, out = self.RS, self.RS.at_interests, tempfile.mkdtemp(prefix='views-part-')
        RS.at_interests = lambda c, pid: f'p/{c.href(pid)}#interests'
        try: _, broken = RS.build(self.src, out)
        finally:
            RS.at_interests = real; shutil.rmtree(out, ignore_errors=True)
        dead = f'p/{self.c.href(self.b)}#interests'
        self.assertEqual(sorted(broken), [('../factors.html', dead), ('../resolve.html', dead)])

    def test_no_score_is_announced_above_the_arguments(self):
        t = text(self.page('p/a.html'))
        for phrase in ('The two parts of the truth score', 'Shares in this belief', 'Importance'):
            self.assertGreater(t.find(phrase), t.find('Reasons to agree'), f'{phrase!r} is read out before the reasons')

    def test_the_numbers_ride_along_in_the_json_beside_the_page(self):
        import json
        with open(os.path.join(self.out, 'p', 'a.json')) as fh: d = json.load(fh)
        tp = V.truth_parts(self.c, self.a)
        self.assertAlmostEqual(d['truth_parts']['logical_validity'], tp['validity'], places=5)
        self.assertAlmostEqual(d['truth_parts']['verification'], tp['verification'], places=5)
        self.assertEqual(d['importance']['interest'], 'i1')
        self.assertAlmostEqual(d['share_price']['for'] + d['share_price']['against'], 1.0, places=5)
        with open(os.path.join(self.out, 'p', 'b.json')) as fh: self.assertIsNone(json.load(fh)['importance'])

    def test_the_method_page_defines_every_new_number(self):
        h = self.page('method.html'); t = text(h)
        for anchor in ('parts', 'importance', 'categories', 'market'): self.assertIn(f'id="{anchor}"', h)
        for phrase in ('Logical validity', 'Verification', 'Importance of a belief', 'Totals for a category', 'A share for', 'A bet pays'):
            self.assertIn(phrase, t)
        for name, _, words, _ in V.RULES:
            for w in V.rule_words(words): self.assertIn(f'<code>{w}</code>'.replace('&', '&amp;'), h, f'the list does not print {w!r} for {name}')

    def test_every_view_is_explained_on_the_lists_page(self):
        lists = self.page('lists.html')
        for key in ('scores', 'costs', 'invest', 'bets', 'resolve', 'motives', 'gain', 'factors'):
            self.assertIn(f'id="{key}"', lists)
        m = re.search(r'<section id="costs">.*?</section>', lists, re.S).group(0)
        order = [m.find(p) for p in ('What it shows.', 'How it is worked out.', 'Why it is tracked.')]
        self.assertEqual(order, sorted(order), 'what a list shows should be said before how it is worked out')
        self.assertTrue(all(i > 0 for i in order))


class TestAPageShowsFirstAndExplainsAtItsFoot(Site):
    """The owner's rule (December 2026): a page says what it is in a heading and one line, shows what it has, and
    explains itself at the foot, in short notes that link to the longer account. A paragraph of explanation above a
    table is in the way of the table, and one held narrower than the page leaves the right side of the screen blank."""

    LISTS = ('all', 'costs', 'invest', 'bets', 'resolve', 'motives', 'gain', 'factors', 'best', 'contested', 'moved', 'relied', 'short',
             'hardest', 'clash', 'onesided', 'next', 'predictions', 'compare', 'interests', 'media', 'topics', 'contributors', 'groups', 'conflicts')
    REFERENCE = ('lists', 'vocab', 'types')

    def top(self, h):
        """What sits between a page's title and the first thing it shows."""
        i = h.index('</h1>') + 5
        return h[i:min(x for x in (h.find('<section', i), h.find('<table', i), h.find('<div', i), h.find('<ul', i)) if x >= 0)]

    def test_a_page_opens_with_its_title_and_one_line(self):
        for name in self.LISTS + self.REFERENCE:
            h = self.page(name + '.html'); top = self.top(h)
            self.assertNotIn('class="lede"', h, f'{name}.html opens with a paragraph of explanation')
            decks = re.findall(r'<p class="deck">(.*?)</p>', top, re.S)
            self.assertEqual(len(decks), 1, f'{name}.html does not say what it is in one line under its title')
            line = text(re.sub(r'<a class="jump".*?</a>', '', decks[0], flags=re.S)).strip()
            self.assertLessEqual(len(line), 120, f'{name}.html: the line under the title has grown into a paragraph')
            for facts in re.findall(r'<p class="facts">(.*?)</p>', top, re.S):
                self.assertLessEqual(len(text(facts).strip()), 420, f'{name}.html: the counts under the title have grown into a wall')
            rest = re.sub(r'<p class="(?:deck|views|facts|take)"[^>]*>.*?</p>', '', top, flags=re.S)
            self.assertEqual(text(rest).strip(), '', f'{name}.html has more than a line and its counts above what it shows')

    def test_no_page_opens_by_counting_what_it_holds(self):
        """The owner (December 2026): "I hate your intros that count the # of things on a page. Those are stupid." He
        named "The 197 kinds of post the site takes". So the line under a title, the line under that, a section's
        heading bar and a link to a full list say what a list is, never how many things are in it."""
        checked = 0
        for name in self.LISTS + self.REFERENCE + ('index', 'about'):
            h = self.page(name + '.html')
            top = h[h.index('</h1>') + 5:]
            top = top[:top.find('<table')] if '<table' in top else top
            for line in re.findall(r'<p class="(?:deck|facts)"[^>]*>(.*?)</p>', top, re.S):
                checked += 1
                self.assertNotRegex(text(line), r'\b\d[\d,]*\s+(?!days\b)(?:of\s+\d[\d,]*\s+)?[A-Za-z]',
                                    f'{name}.html opens by counting what it holds: {text(line)[:90]!r}')
            for head in re.findall(r'<h2\b[^>]*>(.*?)</h2>', h, re.S):
                self.assertNotRegex(text(head), r'\d[\d,]* of \d[\d,]*', f'{name}.html: a heading counts its table: {text(head)!r}')
            self.assertNotRegex(h, r'>All \d', f'{name}.html: a link to a full list counts it')
        heads = 0
        for name in sorted(n for n in os.listdir(self.out) if n.endswith('.html')):
            for head in re.findall(r'<h[23]\b[^>]*>(.*?)</h[23]>', self.page(name), re.S):
                heads += 1
                self.assertNotRegex(head, r'<span class="n">\d', f'{name}: a heading counts what is under it: {text(head)!r}')
        self.assertGreater(heads, 100, 'too few headings were read for this to have checked anything')
        notes = re.search(r'<div class="notes[^"]*">(.*?)</div>\s*</div>', self.page('about.html'), re.S)
        self.assertNotRegex(text(notes.group(1)) if notes else '', r'\b\d[\d,]* beliefs\b', 'about.html opens by counting the beliefs')
        self.assertGreater(checked, 10, 'too few opening lines were found for this to have checked anything')

    def test_what_a_list_means_is_at_its_foot_in_short_notes_that_link_on(self):
        for name in self.LISTS + ('vocab', 'types'):
            h = self.page(name + '.html')
            about = re.search(r'<section class="about" id="about">(.*?)</section>', h, re.S)
            self.assertIsNotNone(about, f'{name}.html does not explain itself at its foot')
            self.assertIn('href="#about"', self.top(h), f'{name}.html: the line under the title does not lead to the notes at the foot')
            if name in self.LISTS:
                self.assertLess(h.rfind('</table>'), about.start(), f'{name}.html explains itself before it has shown everything')
            notes = re.findall(r'<div class="note"[^>]*>(.*?)</div>', about.group(1), re.S)
            self.assertTrue(notes, f'{name}.html: the foot holds no notes')
            for n in notes:
                self.assertRegex(n, r'^<h3>[^<]+</h3><p>', f'{name}.html: a note has no heading saying what it is about')
                self.assertLessEqual(len(text(n).strip()), 320, f'{name}.html: a note at the foot has grown into an essay: {text(n).strip()[:60]}')
            self.assertIn('<a href="', about.group(1), f'{name}.html: the notes link to no longer account')
        for name in self.LISTS:
            if name in ('contributors',): continue
            self.assertRegex(self.page(name + '.html'), r'href="lists\.html#[a-z-]+"', f'{name}.html does not link what its list means')

    def test_every_page_ends_with_the_way_to_the_questions_and_the_map(self):
        pages = [n + '.html' for n in self.LISTS + self.REFERENCE] + ['index.html', 'method.html', 'grouping.html', 'outline.html', 'p/a.html', 'p/r1.html', 't/t.html']
        for name in pages:
            h = self.page(name); up = '../' if '/' in name else ''
            for part in ('faq', 'map'):
                self.assertIn(f'href="{up}about.html#{part}"', h, f'{name} does not lead to the {part} on the page about the site')
            self.assertGreater(h.rfind(f'href="{up}about.html#faq"'), h.rfind('<h2'), f'{name}: the way to the questions is not at the end of the page')
        about = self.page('about.html')
        faq = re.search(r'<section id="faq">.*?</section>', about, re.S); where = re.search(r'<section id="map"[^>]*>.*?</section>', about, re.S)
        self.assertIsNotNone(faq, 'the page about the site has no questions and answers')
        self.assertIsNotNone(where, 'the page about the site has no map of it')
        asked = re.findall(r'<div class="qa"><h3>([^<]+)</h3><p>', faq.group(0))
        self.assertGreaterEqual(len(asked), 8, 'the questions and answers have thinned out')
        self.assertTrue(all(q.endswith('?') for q in asked), 'an entry under questions and answers is not a question')
        for name in self.LISTS + ('lists', 'method', 'vocab', 'types', 'outline', 'grouping', 'index'):
            self.assertIn(f'href="{name}.html"', where.group(0), f'the map of the site leaves out {name}.html')

    def test_no_explaining_paragraph_is_held_narrower_than_the_page(self):
        """The blank right side came from one rule: the paragraph under a title was capped at 720 pixels on a page 1,140
        wide. Text that explains fills its column, or shares the row with other notes."""
        rules = re.findall(r'([^{}@]+)\{([^{}]*)\}', self.RS.CSS)
        seen = set()
        for selector, body in rules:
            for one in selector.split(','):
                one = one.strip()
                if re.fullmatch(r'\.(lede|deck|facts|blurb|cap|goes|help)', one) or one in ('.note p', '.notes', '.explain', '.qa p'):
                    seen.add(one)
                    self.assertNotRegex(body, r'(?<![-\w])max-width\s*:', f'{one} is held narrower than the page it is on')
        for needed in ('.lede', '.deck', '.blurb'): self.assertIn(needed, seen, f'no rule for {needed} was looked at')


class TestContributorsAreCountedInWordsAReaderUses(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.src, cls.out = corpus(), tempfile.mkdtemp(prefix='views-people-')
        pages, edges = IT.read_csv(cls.src)[:2]
        for e in edges:
            if e.get('claim') in ('r2', 'e1', 'k1'): e['extra'] = IT.fmt_extra(dict(IT.parse_extra(e.get('extra')), added_by='ann', added='2026-10-01'))
        IT.write_csv(pages, edges, cls.src, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='')])
        with open(os.path.join(cls.src, 'users.csv'), 'w') as fh: fh.write('login,name,maintainer,role,about\nzed,Zed Example,Y,Maintainer,Builds things.\n')
        cls.c, cls.broken = RS.build(cls.src, cls.out)
        cls.RS = RS

    @classmethod
    def tearDownClass(cls):
        for d in (cls.src, cls.out): shutil.rmtree(d, ignore_errors=True)

    def page(self, name):
        with open(os.path.join(self.out, name), encoding='utf-8') as fh: return fh.read()

    def test_the_list_counts_beliefs_reasons_and_evidence_not_rows(self):
        h = self.page('contributors.html')
        heads = re.findall(r'<th\b[^>]*>([^<]+)</th>', h)
        self.assertEqual(heads, ['Who', 'Role', 'Beliefs worked on', 'Beliefs started', 'Reasons', 'Evidence', 'Other additions', 'Up votes', 'Down votes'])
        self.assertNotRegex(text(h).lower(), r'\brows?\b', 'the contributors page still talks about rows')
        ann = re.search(r'<tr><td class="t"><a href="u/ann.html">.*?</tr>', h).group(0)
        self.assertEqual(re.findall(r'<td>([\d,]+)</td>', ann), ['1', '0', '1', '1', '1', '0', '0'],
                         'ann added a reason, a finding and a benefit, all to one belief, started none and cast no vote')

    def test_the_maintainer_is_credited_with_what_carries_no_other_name(self):
        n, ann = self.RS.added_counts(self.c, 'zed'), self.RS.added_counts(self.c, 'ann')
        total = len(IT.read_csv(self.src)[1])
        self.assertEqual(sum(n[k] for k in ('Reasons', 'Evidence', 'Other')) + sum(ann[k] for k in ('Reasons', 'Evidence', 'Other')), total)
        self.assertEqual(n['Beliefs'], 2, 'every belief nobody else started is the maintainer\'s')
        self.assertEqual(n['Reasons'], 3)

    def test_a_persons_page_names_each_thing_they_added_for_what_it_is(self):
        h = self.page('u/ann.html'); t = text(h)
        self.assertIn('What @ann added', t)
        for what in ('Reason to disagree', 'Finding that supports it', 'Benefit'): self.assertIn(what, t)
        self.assertIn('1 reason, 1 finding, 1 other addition, across 1 belief', t)
        self.assertIn('Trees cost money to water and prune.', t, 'the thing added should lead, not the page it went on')
        self.assertNotRegex(t.lower(), r'\brows?\b')
        self.assertEqual(self.broken, [])

    # ---------------------------------------------------------------- who started a belief
    def people(self, out):
        """contributors.html as {login: {column heading: cell}}, read by heading so a column added or moved does
        not change what a test below is looking at."""
        with open(os.path.join(out, 'contributors.html'), encoding='utf-8') as fh: h = fh.read()
        heads = [text(x).strip() for x in re.findall(r'<th\b[^>]*>(.*?)</th>', h, re.S)]
        rows = {}
        for tr in re.findall(r'<tr\b[^>]*>(.*?)</tr>', h, re.S):
            who = re.search(r'href="u/([^"]+)\.html"', tr)
            if who: rows[who.group(1)] = dict(zip(heads, [text(x).strip() for x in re.findall(r'<td\b[^>]*>(.*?)</td>', tr, re.S)]))
        return rows

    def built(self, proposals, gate=False, anonymous=()):
        """The class's tables plus a third belief, `c`, with nothing under it (what the belief form files when no
        reason is attached), and the given proposals.csv rows (None for no file): (corpus, broken links, output
        folder, {page key: its published numbers}). `a` is given a yardstick, the one part it lacked, so the
        complete-only build has a belief to publish. Each (page, claim) in `anonymous` names a row stamped as added by
        anonymous, which is how intake records an issue that named nobody."""
        import json
        src, out = tempfile.mkdtemp(prefix='views-started-'), tempfile.mkdtemp(prefix='views-started-out-')
        self.addCleanup(shutil.rmtree, src, True); self.addCleanup(shutil.rmtree, out, True)
        for f in os.listdir(self.src): shutil.copy(os.path.join(self.src, f), src)
        pages, edges = IT.read_csv(src)[:2]
        pages.append(dict(key='c', kind='belief', text='Cities should ban gas leaf blowers.', topic='t'))
        pages.append(dict(key='y1', kind='claim', text='Summer street temperature is a fair yardstick for tree planting.', parent='a'))
        edges.append(dict(page='a', section='criterion', claim='y1'))
        for e in edges:
            if (e.get('page'), e.get('claim')) in anonymous:
                e['extra'] = IT.fmt_extra(dict(IT.parse_extra(e.get('extra')), added_by='anonymous', added='2026-10-04'))
        IT.write_csv(pages, edges, src, topics=IT.read_topics(src))
        if proposals is not None: IT.write_proposals([dict(zip(IT.PROPOSAL_COLS, r)) for r in proposals], src)
        c, broken = self.RS.build(src, out, gate=gate)
        with open(os.path.join(out, 'data', 'pages_index.json'), encoding='utf-8') as fh:
            numbers = {r['key']: (r['truth'], r['confidence']) for r in json.load(fh)['pages']}
        return c, broken, out, numbers

    def test_a_belief_proposed_with_no_reason_attached_counts_for_its_proposer_and_not_for_the_maintainer(self):
        """Nothing points at a new belief, so nothing on it could say who proposed it, and it was counted on the
        maintainer's line with every other belief nobody had added to. proposals.csv names the proposer."""
        c, broken, before, _ = self.built(None)
        self.assertEqual(broken, [])
        t = self.people(before)
        self.assertEqual((t['zed']['Beliefs worked on'], t['zed']['Beliefs started']), ('3', '3'), 'with nobody named, every belief is the maintainer\'s')
        self.assertEqual((t['ann']['Beliefs worked on'], t['ann']['Beliefs started']), ('1', '0'), 'adding to a belief is not starting it')
        self.assertNotIn('bea', t)
        # r1 is a claim and `gone` is no page at all: neither is a belief anybody started
        c, broken, after, _ = self.built([('c', 'bea', '2026-10-02', '31'), ('r1', 'mallory', '2026-10-03', '32'), ('gone', 'mallory', '2026-10-03', '33')])
        self.assertEqual(broken, [], 'a link on a contributor page points at a page that was not written')
        t = self.people(after)
        self.assertEqual((t['bea']['Beliefs worked on'], t['bea']['Beliefs started']), ('1', '1'), 'the proposer is not credited with the belief they proposed')
        self.assertEqual((t['bea']['Reasons'], t['bea']['Evidence'], t['bea']['Other additions']), ('0', '0', '0'))
        self.assertEqual((t['zed']['Beliefs worked on'], t['zed']['Beliefs started']), ('2', '2'), 'a belief somebody else proposed is still counted on the maintainer\'s line')
        self.assertEqual(self.RS.added_counts(c, 'bea'), {'Reasons': 0, 'Evidence': 0, 'Other': 0, 'Beliefs': 1, 'Added to': 0, 'Started': 1})
        self.assertNotIn('mallory', t, 'a proposal for a page that is not a belief made a contributor')
        self.assertFalse(os.path.exists(os.path.join(after, 'u', 'mallory.html')))
        with open(os.path.join(after, 'u', 'bea.html'), encoding='utf-8') as fh: page = fh.read()
        self.assertRegex(page, r'<h2\b[^>]*><span>Beliefs started</span></h2>')
        self.assertIn(f'<a href="../p/{c.href(c.tabs["c"])}">Cities should ban gas leaf blowers.</a>', page)
        self.assertIn('2026-10-02', page)
        self.assertNotIn('Nothing added or voted on yet', page)
        self.assertNotRegex(text(page).lower(), r'\brows?\b')
        with open(os.path.join(after, 'u', 'ann.html'), encoding='utf-8') as fh: self.assertNotIn('Beliefs started', fh.read(), 'a page lists beliefs for somebody who started none')
        with open(os.path.join(after, 'u', 'zed.html'), encoding='utf-8') as fh: self.assertIn('other contributors started 1 of the beliefs', text(fh.read()))
        with open(os.path.join(before, 'u', 'zed.html'), encoding='utf-8') as fh: self.assertNotIn('other contributors started', text(fh.read()))

    def test_starting_a_belief_the_maintainer_then_adds_to_is_still_the_proposers_start(self):
        """`b` has reasons nobody signed, so the maintainer worked on it; bea proposed it, so she started it."""
        t = self.people(self.built([('b', 'bea', '2026-10-02', '31')])[2])
        self.assertEqual((t['bea']['Beliefs worked on'], t['bea']['Beliefs started']), ('1', '1'))
        self.assertEqual((t['zed']['Beliefs worked on'], t['zed']['Beliefs started']), ('3', '2'), 'the maintainer added to all three and started two')

    def test_a_belief_proposed_by_nobody_named_is_credited_to_nobody(self):
        """An issue with no account behind it is recorded as anonymous. The maintainer did not enter that belief,
        so it is not counted as theirs, and nobody gets a page for it."""
        _, broken, out, _ = self.built([('c', 'anonymous', '2026-10-02', '31')])
        self.assertEqual(broken, [])
        t = self.people(out)
        self.assertEqual((t['zed']['Beliefs worked on'], t['zed']['Beliefs started']), ('2', '2'))
        self.assertNotIn('anonymous', t)

    def test_the_complete_only_build_credits_the_same_proposer_and_links_no_draft(self):
        """The gated site leaves a draft belief out. Whoever proposed it is still credited with starting it, and
        their page gives its words and no link, as a row pointing at a draft does there."""
        c, broken, out, _ = self.built([('c', 'bea', '2026-10-02', '31')], gate=True)
        self.assertNotIn('c', c.tabs, 'a belief with nothing under it is meant to be a draft this build leaves out')
        self.assertEqual(broken, [], 'a contributor page links a belief the complete-only build did not write')
        self.assertEqual(self.people(out)['bea']['Beliefs started'], '1')
        with open(os.path.join(out, 'u', 'bea.html'), encoding='utf-8') as fh:
            self.assertRegex(fh.read(), r'<td\b[^>]*>Cities should ban gas leaf blowers\.</td>')

    def test_who_proposed_a_belief_moves_no_published_number(self):
        plain = self.built(None)[3]
        named = self.built([('a', 'bea', '2026-10-02', '31'), ('b', 'a-famous-expert', '2026-10-02', '32'), ('c', 'anonymous', '2026-10-02', '33')])[3]
        self.assertGreater(len(plain), 5)
        self.assertEqual(plain, named, 'naming who proposed a belief moved a published number')

    def test_a_belief_page_says_who_proposed_it(self):
        """The belief's own page names its proposer, linked to their page, and says nothing when the table names
        nobody, names anonymous, or names a page that is not a belief."""
        c, broken, out, _ = self.built([('c', 'bea', '2026-10-02', '31'), ('b', 'anonymous', '2026-10-03', '32'), ('r1', 'mallory', '2026-10-03', '33')])
        self.assertEqual(broken, [], 'the proposer link on a belief page points at a page that was not written')
        def filed(key):
            with open(os.path.join(out, 'p', c.href(c.tabs[key])), encoding='utf-8') as fh: h = fh.read()
            m = re.search(r'<p class="filed"[^>]*>(.*?)</p>', h, re.S)
            self.assertIsNotNone(m, f'{key} has no filing line'); return m.group(1)
        self.assertIn('Proposed by <a href="../u/bea.html">@bea</a> on 2026-10-02', filed('c'))
        for key in ('a', 'b', 'r1'): self.assertNotIn('Proposed by', filed(key), f'{key} names no proposer the site credits')

    def test_a_row_added_by_nobody_named_is_credited_to_nobody(self):
        """A row recorded as added by anonymous came from an issue that named nobody. The maintainer did not enter
        it, so it is not counted on their line, as a belief proposed by anonymous is not, and nobody gets a page."""
        before = self.RS.added_counts(self.built(None)[0], 'zed')
        c, broken, out, _ = self.built(None, anonymous=(('a', 'r1'),))
        self.assertEqual(broken, [])
        after = self.RS.added_counts(c, 'zed')
        self.assertEqual(before['Reasons'] - after['Reasons'], 1, 'a reason added by anonymous is still on the maintainer\'s line')
        self.assertEqual({k: before[k] for k in ('Evidence', 'Other', 'Beliefs')}, {k: after[k] for k in ('Evidence', 'Other', 'Beliefs')})
        self.assertEqual(self.RS.added_counts(c, 'ann')['Reasons'], 1)
        self.assertNotIn('anonymous', self.people(out))
        self.assertFalse(os.path.exists(os.path.join(out, 'u', 'anonymous.html')))
        with open(os.path.join(out, 'p', c.href(c.tabs['a'])), encoding='utf-8') as fh:
            self.assertIn('Added anonymously on 2026-10-04', fh.read(), 'the row does not say it was added anonymously')
        self.assertEqual(self.RS.provenance_line({'added_by': '?!', 'added': '2026-10-04'}), '<div class="src prov">Added by @?! on 2026-10-04</div>',
                         'a login with nothing a file name can hold is linked to a page that cannot exist')

    def test_who_proposed_a_belief_rides_along_in_every_export(self):
        """The JSON, the XML, the SQL and the loaded SQLite database each carry the proposals table as the votes
        table is carried: every row as stored, sorted by key, and an empty table when nothing has been proposed."""
        import json, sqlite3
        _, _, out, _ = self.built([('c', 'bea', '2026-10-02', '31'), ('b', 'anonymous', '2026-10-03', '32')])
        d = os.path.join(out, 'data')
        with open(os.path.join(d, 'ise.json'), encoding='utf-8') as fh: j = json.load(fh)
        self.assertEqual(j['proposals'], [{'key': 'b', 'login': 'anonymous', 'date': '2026-10-03', 'issue': 32},
                                          {'key': 'c', 'login': 'bea', 'date': '2026-10-02', 'issue': 31}])
        con = sqlite3.connect(os.path.join(d, 'ise.sqlite'))
        try: got = con.execute('SELECT key, login, date, issue FROM proposal ORDER BY key').fetchall()
        finally: con.close()
        self.assertEqual(got, [('b', 'anonymous', '2026-10-03', 32), ('c', 'bea', '2026-10-02', 31)])
        with open(os.path.join(d, 'ise.xml'), encoding='utf-8') as fh: xml = fh.read()
        self.assertEqual(xml.count('<proposal '), 2)
        self.assertIn('<proposal key="c" login="bea" date="2026-10-02" issue="31"/>', xml)
        with open(os.path.join(d, 'schema.sql'), encoding='utf-8') as fh: self.assertIn('CREATE TABLE IF NOT EXISTS proposal (', fh.read())
        with open(os.path.join(d, 'ise_data.sql'), encoding='utf-8') as fh:
            self.assertEqual(fh.read().count('INSERT INTO proposal '), 2)
        with open(os.path.join(self.built(None)[2], 'data', 'ise.json'), encoding='utf-8') as fh:
            self.assertEqual(json.load(fh)['proposals'], [])



class TestAClaimAndAnObjectionThatClashAreListed(unittest.TestCase):
    """clash.html: a claim and an objection that both hold up on their own pages, on a site built to hold one such pair
    for certain (a sourced claim and a sourced correction of it) and one pair that is close and does not belong."""

    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.src, cls.out = tempfile.mkdtemp(prefix='views-'), tempfile.mkdtemp(prefix='views-out-')
        claim = lambda key, words, **kw: dict(key=key, kind='claim', text=words, parent='a', **kw)
        pages = [dict(key='a', kind='belief', text='Cities should plant more trees.', topic='t'),
                 claim('r1', 'The 2020 city survey counted 900 street trees.', etype='record', erq='3', erp='100'),
                 claim('x1', 'The 2020 city survey counted 700 street trees.', etype='record', erq='3', erp='100'),
                 claim('r2', 'The city budget names a tree fund.', etype='record', erq='3', erp='100'),
                 claim('x2', 'Few residents have heard of the tree fund.')]
        edges = [dict(page='a', section='argument', side='agree', claim='r1'), dict(page='a', section='argument', side='agree', claim='r2'),
                 dict(page='r1', section='evidence', side='disagree', claim='x1', source='City survey, 2020'),
                 dict(page='r2', section='argument', side='disagree', claim='x2')]
        IT.write_csv(pages, edges, cls.src, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='')])
        cls.c, cls.broken = RS.build(cls.src, cls.out)
        cls.read = lambda self, *p: open(os.path.join(cls.out, *p), encoding='utf-8').read()

    @classmethod
    def tearDownClass(cls):
        for d in (cls.src, cls.out): shutil.rmtree(d, ignore_errors=True)

    def test_the_list_holds_that_pair_and_no_other(self):
        h = self.read('clash.html')
        rows = re.findall(r'<tr><td class="rk">.*?</tr>', h, re.S)
        self.assertEqual(self.broken, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(re.findall(r'<td class="t"[^>]*><a href="p/(\w+)\.html"', rows[0]), ['r1', 'x1'])
        t, a = (round(self.c.truth(self.c.tabs[k]), 2) for k in ('r1', 'x1'))
        self.assertIn(f'<td class="sc">{t + a + 1:.2f}</td>', rows[0])
        self.assertIn('respond.html?page=r1&amp;row=x1&amp;as=finding', rows[0])
        self.assertIn('linkage.html?page=r1&amp;row=x1&amp;side=disagree', rows[0])

    def test_the_claims_own_page_says_so_and_the_other_claims_page_does_not(self):
        from integrity import CLASH
        self.assertIn(CLASH, self.read('p', 'r1.html'))
        self.assertNotIn(CLASH, self.read('p', 'r2.html'))

    def test_a_site_with_no_such_pair_draws_no_table(self):
        import render_site as RS
        found, self.c._clash = self.c._clash, []
        try: page = RS.render_clash(self.c, 'test')['clash.html']
        finally: self.c._clash = found
        self.assertNotIn('<table', page)
        self.assertIn('No claim clashes with an objection.', page)


if __name__ == '__main__':
    unittest.main()
