"""Tests for unexamined.py (a Score with a limit on what unexamined reasons can add), the list of beliefs argued on one side
only, the list of open questions and the table of which numbers are shares."""
import ast, csv, os, re, shutil, sys, tempfile, unittest
from unittest import mock
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unexamined as U
import ise_tables as IT
import render_site as RS


def score(filed, page='b', limit=True): return U.scores(lambda p: filed.get(p, []), limit)(page)


class TheRule(unittest.TestCase):
    def bare(self, n, side=1): return [(f'{side}{i}', side, None, 0.5, 0.5, True) for i in range(n)]

    def test_bare_reasons_never_come_to_one_together_and_more_never_count_for_less(self):
        got = [score({'b': self.bare(n)}) for n in (0, 1, 5, 50, 5000)]
        self.assertEqual(got, sorted(got)); self.assertEqual(got[0], 0.0); self.assertAlmostEqual(got[1], 0.2)
        self.assertLess(got[-1], 1.0); self.assertGreater(got[-1], 0.99)

    def test_without_the_limit_they_add_up(self): self.assertAlmostEqual(score({'b': self.bare(6)}, limit=False), 1.5)

    def test_the_two_sides_are_limited_alike(self): self.assertAlmostEqual(score({'b': self.bare(9) + self.bare(9, -1)}), 0.0)

    def test_an_examined_entry_counts_in_full_and_brings_what_is_beneath_it(self):
        filed = {'b': [('r', 1, 'r', 0.5, 0.5, False)], 'r': [('f', 1, None, 0.9, 2.0, False)]}
        self.assertAlmostEqual(score(filed), (0.5 + 1.8) * 0.5)

    def test_an_entry_filed_twice_on_a_side_counts_once_at_its_heaviest(self):
        self.assertAlmostEqual(score({'b': [('r', 1, None, 0.5, 0.5, False), ('r', 1, None, 0.5, 1.0, False)]}), 0.5)


class OnTheLiveTables(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.c = RS.Corpus(os.path.join(HERE, 'content'), 'live')

    def test_without_the_limit_it_is_the_score_before_any_outcome(self):
        apart = [abs(self.c.limited(b, False) - self.c.stats(b)['tally']['net']) for b in self.c.beliefs]
        self.assertGreater(len(apart), 300); self.assertLess(max(apart), 1e-6)

    def test_no_score_moves_when_it_is_worked_out(self):
        fresh = RS.Corpus(os.path.join(HERE, 'content'), 'live')
        want = {b: fresh.score(b) for b in fresh.beliefs}
        self.c.limit_moves()
        self.assertEqual({b: self.c.score(b) for b in self.c.beliefs}, want)

    def test_the_one_sided_list_holds_those_beliefs_and_no_other_furthest_from_zero_first(self):
        rows = RS.onesided_rows(self.c); listed = {b: empty for b, empty, _ in rows}
        for b in self.c.beliefs:
            r = self.c.stats(b)['rows']
            n_for, n_against = (sum(len(r[k]) for k in ks) for ks in (('agree', 'for', 'pt'), ('disagree', 'against', 'pf')))
            self.assertEqual(listed.get(b), 'disagree' if n_for and not n_against else 'agree' if n_against and not n_for else None)
        size = [round(abs(self.c.score(b)), 2) for b, _, _ in rows]
        self.assertEqual(size, sorted(size, reverse=True))


class NoScorerReadsIt(unittest.TestCase):
    def imports(self, name):
        with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: tree = ast.parse(fh.read())
        out = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import): out |= {a.name.split('.')[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom): out.add((n.module or '').split('.')[0])
        return out

    def test_it_imports_nothing(self): self.assertEqual(self.imports('unexamined'), set())

    def test_no_scorer_imports_it(self):
        for name in ('score_reference', 'evidence', 'confidence', 'tally', 'sensitivity', 'reasonrank', 'similarity', 'integrity', 'conformance',
                     'views', 'predictions', 'ise_tables', 'outcome', 'score_rules', 'engagement', 'market', 'marks', 'wars', 'site_api', 'history'):
            self.assertNotIn('unexamined', self.imports(name), name)
            with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: self.assertNotRegex(fh.read(), r'\.limited\(', name)


class TheQuestions(unittest.TestCase):
    def test_every_question_is_in_plain_words(self):
        rows = RS.read_questions()
        self.assertGreater(len(rows), 5); self.assertEqual(len({r['question'] for r in rows}), len(rows))
        for r in rows:
            said = ' '.join(r.values())
            self.assertNotRegex(said, r'[\u2013\u2014]|\w+\.(py|js|csv|md)\b|\w+_\w+', r['question'])
            self.assertNotRegex(said.lower(), r'\b(rows?|corpus|readout|epistemic|heuristic)\b', r['question'])

    def test_a_line_that_asks_nothing_or_has_an_empty_cell_stops_the_build(self):
        d = tempfile.mkdtemp(prefix='questions-')
        try:
            for bad in (dict(question='Tell us.'), dict(known='')):
                row = dict(question='What is it?', why='It matters.', known='Nothing.', choices='One or two.'); row.update(bad)
                path = os.path.join(d, 'q.csv')
                with open(path, 'w', newline='', encoding='utf-8') as fh:
                    w = csv.DictWriter(fh, RS.QUESTION_COLS); w.writeheader(); w.writerow(row)
                with self.assertRaises(ValueError): RS.read_questions(path)
        finally: shutil.rmtree(d)


class ThePages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src, cls.out = tempfile.mkdtemp(prefix='unex-'), tempfile.mkdtemp(prefix='unex-out-')
        belief = lambda k, t: dict(key=k, kind='belief', text=t, topic='t')
        claim = lambda k, t, p: dict(key=k, kind='claim', text=t, parent=p)
        pages = [belief('one', 'Cities should plant more trees.'), belief('both', 'Cities should bury their power lines.'), belief('none', 'Cities should close their airports.'),
                 claim('r', 'Trees cool the streets beneath them.', 'one'), claim('s', 'Buried lines survive storms.', 'both'), claim('x', 'Buried lines cost more to repair.', 'both')]
        edges = [dict(page='one', section='argument', side='agree', claim='r'), dict(page='both', section='argument', side='agree', claim='s'),
                 dict(page='both', section='argument', side='disagree', claim='x')]
        IT.write_csv(pages, edges, cls.src, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='')])
        cls.c, cls.broken = RS.build(cls.src, cls.out)

    @classmethod
    def tearDownClass(cls):
        for d in (cls.src, cls.out): shutil.rmtree(d, ignore_errors=True)

    def read(self, name):
        with open(os.path.join(self.out, name), encoding='utf-8') as fh: return fh.read()

    def test_the_list_names_the_belief_its_empty_side_and_both_ways_to_act(self):
        h = self.read('onesided.html'); rows = re.findall(r'<tr><td class="rk">.*?</tr>', h, re.S)
        self.assertEqual(self.broken, []); self.assertEqual(len(rows), 1)
        self.assertIn('Nothing is filed against it.', rows[0]); self.assertIn('p/one.html#add-argument-disagree', rows[0])
        self.assertRegex(rows[0], r'side=disagree[^>]*>Buy shares against<|>Buy shares against<')

    def test_the_bet_toward_the_empty_side_is_offered_only_while_bets_are_taken(self):
        for taken in (True, False):
            with mock.patch.object(RS.MARKET, 'takes_bets', lambda d: taken): page = RS.render_onesided(self.c, 't')['onesided.html']
            self.assertEqual('Bet the Score ends the month lower</a>' in page, taken)

    def test_a_site_with_none_draws_no_table(self):
        with mock.patch.object(RS, 'onesided_rows', lambda c: []): page = RS.render_onesided(self.c, 't')['onesided.html']
        self.assertNotIn('<table', page)

    def test_each_question_has_a_link_that_opens_a_form_headed_with_it(self):
        h = self.read('questions.html')
        self.assertEqual(h.count('>Answer this question</a>'), len(RS.read_questions()))
        self.assertIn('issues/new?title=Answer%3A%20', h)
        self.assertIn('href="questions.html"', self.read('about.html'))

    def test_the_method_page_says_which_numbers_are_shares_and_which_have_no_ceiling(self):
        m = re.search(r'<section\b[^>]*id="kinds-of-number".*?</section>', self.read('method.html'), re.S).group(0)
        for name in ('Score, of a belief or claim', 'Truth', 'Linkage', 'Importance', 'Uniqueness', 'Evidence strength', 'Price of a share'): self.assertIn(name, m)
        self.assertNotIn('&amp;rsquo;', m); self.assertIn('id="unexamined"', self.read('method.html'))


if __name__ == '__main__': unittest.main()
