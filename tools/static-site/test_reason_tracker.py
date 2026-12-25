"""Tests for reason_tracker.py: another site's published rule, run over these tables and read by nothing here.

The worked cases are arithmetic on the rule as that site's page describes it; none of its code or of its own examples is
copied.
"""
import ast, os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import reason_tracker as T
from test_tally import corpus
import render_site as RS


def score(listed, on_link=None, page='c'):
    return T.scores(lambda p: listed.get(p, []), lambda l: (on_link or {}).get(l, []))(page)


class TheRule(unittest.TestCase):
    def test_a_claim_with_nothing_filed_scores_one(self):
        self.assertEqual(score({}), 1.0)

    def test_reasons_are_averaged_and_not_added(self):
        self.assertEqual(score({'c': [('a', 1, None)]}), 1.0)
        self.assertEqual(score({'c': [(x, 1, None) for x in 'abdefg']}), 1.0, 'six reasons for read what one does')
        self.assertAlmostEqual(score({'c': [('a', 1, None), ('b', 1, None), ('d', -1, None)]}), 1 / 3)
        self.assertEqual(score({'c': [('a', 1, None), ('b', -1, None)]}), 0.0)

    def test_a_reason_weighs_the_size_of_its_own_score(self):
        # a: two for and one against, 1/3; b: nothing filed, 1. (1/3 x 1/3 - 1 x 1) / (1/3 + 1)
        listed = {'c': [('a', 1, None), ('b', -1, None)], 'a': [('x', 1, None), ('y', 1, None), ('z', -1, None)]}
        self.assertAlmostEqual(score(listed), (1 / 9 - 1) / (4 / 3))

    def test_a_reason_argued_below_zero_counts_for_the_other_side(self):
        listed = {'c': [('a', -1, None)], 'a': [('x', -1, None)]}
        self.assertEqual((score(listed, page='a'), score(listed)), (-1.0, 1.0))

    def test_an_objection_to_the_link_halves_a_reasons_weight_and_a_reason_for_it_doubles_it(self):
        listed = {'c': [('a', 1, 'l'), ('b', -1, None)]}
        self.assertAlmostEqual(score(listed, {'l': [('o', -1)]}), (0.5 - 1) / 1.5)
        self.assertAlmostEqual(score(listed, {'l': [('o', 1)]}), (2 - 1) / 3)
        self.assertAlmostEqual(score(listed, {'l': [('o', 1), ('p', -1)]}), 0.0)

    def test_the_two_cases_the_description_leaves_open(self):
        flat = {'c': [('a', 1, None)], 'a': [('x', 1, None), ('y', -1, None)]}
        self.assertEqual(score(flat), 0.0, 'a claim whose only reason weighs nothing')
        ring = {'c': [('a', 1, None)], 'a': [('c', -1, None)]}
        self.assertEqual(score(ring), -1.0, 'the claim met again beneath itself counts as one with nothing filed')

    def test_every_score_lies_between_minus_one_and_one(self):
        import random
        rnd, seen = random.Random(3), set()
        for _ in range(200):
            listed = {str(i): [(str(rnd.randrange(i + 1, 12)), rnd.choice((1, -1)), rnd.choice((None, 'l'))) for _ in range(rnd.randrange(4))] for i in range(11)}
            v = score(listed, {'l': [(str(rnd.randrange(12, 15)), rnd.choice((1, -1))) for _ in range(rnd.randrange(3))]}, '0')
            self.assertTrue(-1 - 1e-9 <= v <= 1 + 1e-9, v); seen.add(round(v, 3))
        self.assertGreater(len(seen), 20)


class ItReadsWhatThePageLists(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pages = [dict(key='b', kind='belief', text='Cities should plant more trees.', topic='t'), dict(key='l', kind='linkage', text='', x='b', y='r'),
                 dict(key='i', kind='interest', text='Residents want shade.'), dict(key='q', kind='belief', text='Cities should pave their parks.', topic='t')]
        pages += [dict(key=k, kind='claim', text=t, parent='b') for k, t in (('r', 'Trees cool the streets beneath them.'), ('f', 'A survey found shaded blocks cooler.'),
                  ('p', 'Planted blocks will read cooler by 2031.'), ('n', 'Tree roots crack the pavement.'), ('o', 'Cooling a street is not the aim of a city budget.'))]
        edges = [dict(page='b', section='argument', side='agree', claim='r', link='l'), dict(page='b', section='argument', side='disagree', claim='n'),
                 dict(page='b', section='evidence', side='agree', claim='f'), dict(page='b', section='prediction', side='agree', claim='p'),
                 dict(page='l', section='argument', side='disagree', claim='o'), dict(page='b', section='interest', side='agree', claim='i')]
        cls.c = corpus(pages, edges); cls.b = cls.c.tabs['b']

    def test_reasons_findings_and_predictions_count_and_an_interest_does_not(self):
        # for: the reason, its link objected to (0.5), the finding and the prediction (1 each); against: one (1)
        self.assertAlmostEqual(self.c.tracker(self.b), (0.5 + 1 + 1 - 1) / 3.5)

    def test_the_comparison_shows_it_and_the_method_page_counts_it(self):
        import method as M
        h = RS.render_compare(self.c, 'x')['compare.html']
        row = next(r for r in re.findall(r'<tr>.*?</tr>', h, re.S) if self.c.href(self.b) in r)
        self.assertIn(f'<td>{RS.sf(self.c.tracker(self.b))}</td></tr>', row)
        head = re.findall(r'<th\b[^>]*>(.*?)</th>', h)
        self.assertEqual(head[-1], 'Reason Tracker'); self.assertEqual(len(head), len(re.findall(r'<td\b', row)))
        self.assertEqual(self.c.tracker_agrees(), (1, 1, 0), 'a belief with nothing listed is not compared')
        with open(M.__file__, encoding='utf-8') as fh: self.assertIn('id="reason-tracker"', fh.read())

    def test_no_number_of_this_sites_moves_when_it_is_read(self):
        claims = [p for p in self.c.specs if self.c.kind(p) in ('belief', 'claim')]
        before = [(self.c.score(p), self.c.truth(p)) for p in claims]
        for p in self.c.specs: self.c.tracker(p)
        self.assertEqual([(self.c.score(p), self.c.truth(p)) for p in claims], before)
        self.assertGreater(len(before), 5)


class NoScorerReadsIt(unittest.TestCase):
    def imports(self, name):
        with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: tree = ast.parse(fh.read())
        out = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import): out |= {a.name.split('.')[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom): out.add((n.module or '').split('.')[0])
        return out

    def test_it_imports_nothing(self): self.assertEqual(self.imports('reason_tracker'), set())

    def test_no_scorer_imports_it_or_calls_what_reads_it(self):
        for name in ('score_reference', 'evidence', 'confidence', 'tally', 'sensitivity', 'reasonrank', 'similarity', 'integrity',
                     'conformance', 'views', 'predictions', 'ise_tables', 'outcome', 'score_rules', 'engagement', 'market', 'marks', 'wars', 'site_api'):
            self.assertNotIn('reason_tracker', self.imports(name), f'{name}.py reads another site\'s rule')
            with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: self.assertNotIn('.tracker(c', fh.read().replace('predictions.tracker(c', ''))


if __name__ == '__main__': unittest.main()
