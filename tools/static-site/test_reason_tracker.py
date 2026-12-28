"""Tests for reason_tracker.py: another site's published rule, run over these tables and read by nothing here.

The worked cases are arithmetic on the rule as that site's page describes it; none of its code or of its own examples is
copied.
"""
import ast, os, re, sys, unittest
from unittest import mock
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

    def test_a_reason_about_a_link_weighs_the_size_of_its_own_score_and_one_argued_below_zero_changes_sides(self):
        self.assertAlmostEqual(T.relevance([(1, 1 / 3)]), 4 / 3); self.assertAlmostEqual(T.relevance([(-1, 1 / 3)]), 3 / 4)
        self.assertEqual((T.relevance([(-1, -1.0)]), T.relevance([(1, -1.0)]), T.relevance([(1, 0.0)])), (2.0, 0.5, 1.0))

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
                 dict(key='i', kind='interest', text='Residents want shade.'), dict(key='q', kind='belief', text='Cities should pave their parks.', topic='t'),
                 dict(key='v', kind='belief', text='Cities should bury their power lines.', topic='t'), dict(key='w', kind='belief', text='Cities should close their airports.', topic='t')]
        pages += [dict(key=k, kind='claim', text=t, parent='b') for k, t in (('r', 'Trees cool the streets beneath them.'), ('f', 'A survey found shaded blocks cooler.'),
                  ('p', 'Planted blocks will read cooler by 2031.'), ('n', 'Tree roots crack the pavement.'), ('o', 'Cooling a street is not the aim of a city budget.'),
                  ('g', 'Planted blocks will cost more to keep by 2031.'))]
        edges = [dict(page='b', section='argument', side='agree', claim='r', link='l'), dict(page='b', section='argument', side='disagree', claim='n'),
                 dict(page='b', section='evidence', side='agree', claim='f'), dict(page='b', section='prediction', side='agree', claim='p'),
                 dict(page='b', section='prediction', side='disagree', claim='g'), dict(page='b', section='argument', side='agree', text='Shade slows traffic.'),
                 dict(page='v', section='argument', side='agree', claim='r'), dict(page='w', section='argument', side='agree', claim='n'),
                 dict(page='l', section='argument', side='disagree', claim='o'), dict(page='b', section='interest', side='agree', claim='i')]
        cls.tables = pages, edges; cls.c = corpus(pages, edges); cls.b = cls.c.tabs['b']

    def test_reasons_findings_and_predictions_count_and_an_interest_does_not(self):
        # for: the reason, its link objected to (0.5), the reason with no page, the finding and the prediction (1 each);
        # against: one reason and one prediction (1 each)
        self.assertAlmostEqual(self.c.tracker(self.b), (0.5 + 1 + 1 + 1 - 1 - 1) / 5.5)

    def test_the_comparison_shows_it_and_the_method_page_counts_it(self):
        import method as M
        h = RS.render_compare(self.c, 'x')['compare.html']
        row = next(r for r in re.findall(r'<tr>.*?</tr>', h, re.S) if self.c.href(self.b) in r)
        self.assertIn(f'<td>{RS.sf(self.c.tracker(self.b))}</td><td>{RS.sf(self.c.score(self.b))}</td><td>{RS.sf(self.c.limited(self.b))}</td></tr>', row)
        head = re.findall(r'<th\b[^>]*>(.*?)</th>', h)
        self.assertEqual(head[-3:], ['Reason Tracker', 'Score', 'Score, limited']); self.assertEqual(len(head), len(re.findall(r'<td\b', row)))
        self.assertEqual(self.c.tracker_agrees(), (3, 3, 0), 'a belief with nothing listed is not compared')
        with mock.patch.object(self.c, 'tracker_agrees', lambda: (325, 220, 26)):
            page = M.render(self.c, RS.Html(self.c, 'p/'), RS.esc, RS.f2, RS.pct, RS.CONST, RS.CONST_MEANING, RS.WIKI, '')
        said = re.search(r'<p\b[^>]*\bid="reason-tracker"[^>]*>(.*?)</p>', page, re.S)
        self.assertIsNotNone(said, 'the method page does not say how the two compare')
        self.assertEqual(re.findall(r'(\d+) beliefs|as the Score on (\d+)|opposite side on (\d+)', said.group(1)),
                         [('325', '', ''), ('', '220', ''), ('', '', '26')])

    def test_a_number_shown_as_zero_is_on_neither_side_and_only_opposite_signs_are_opposite(self):
        b, v, w = (self.c.tabs[k] for k in 'bvw')
        for x in self.c.beliefs: self.c.stats(x)       # a Score reads the Scores beneath it, so they are worked out first
        for rt, ours, want in (((.5, .5, .5), (2, 2, 2), (3, 3, 0)), ((.5, -.5, -.5), (2, 2, -2), (3, 2, 1)),
                               ((.004, .5, .5), (2, 2, 2), (3, 2, 0)), ((-.004, .5, -.5), (2, -.004, .004), (3, 0, 0)), ((.004, 0, .5), (-.004, 0, 2), (3, 1, 0))):
            with mock.patch.object(self.c, 'tracker', dict(zip((b, v, w), rt)).get), mock.patch.object(self.c, 'score', dict(zip((b, v, w), ours)).get):
                self.assertEqual(self.c.tracker_agrees(), want, (rt, ours))

    def test_no_number_of_this_sites_reads_it(self):
        with mock.patch.object(T, 'scores', lambda *_: lambda page: 7.0):
            other = corpus(*self.tables); self.assertEqual(other.tracker(other.tabs['b']), 7.0)
            got = {other.key[p]: (other.score(p), other.truth(p)) if other.kind(p) in ('belief', 'claim') else other.truth(p) for p in other.specs}
        want = {self.c.key[p]: (self.c.score(p), self.c.truth(p)) if self.c.kind(p) in ('belief', 'claim') else self.c.truth(p) for p in self.c.specs}
        self.assertEqual(got, want); self.assertGreater(len(want), 5)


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
            with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: self.assertNotRegex(fh.read(), r'\.tracker(_agrees)?\(', f'{name}.py calls it')


if __name__ == '__main__': unittest.main()
