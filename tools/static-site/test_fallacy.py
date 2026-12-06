"""Possible fallacies (fallacy.py): flagged by wording, argued on the flagged claim's page, never moving a score."""
import os, re, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ise_tables as IT
import render_site as RS
import fallacy as F


def corpus(reason):
    pages = [dict(key='b', kind='belief', text='Cities should plant more trees.', topic='t'),
             dict(key='r', kind='claim', text=reason, parent='b'),
             dict(key='o', kind='claim', text='Trees cost money to water and prune every year.', parent='b')]
    edges = [dict(page='b', section='argument', side='agree', claim='r'), dict(page='b', section='argument', side='disagree', claim='o')]
    d = tempfile.mkdtemp(prefix='fallacy-')
    IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='cities should plant trees')])
    c = RS.Corpus(d, 'x'); c.prov = {'rev': None, 'date': None, 'dirty': False}
    shutil.rmtree(d, ignore_errors=True)
    return c


def accused(tag='fallacy.authority'):
    """A reason with an appeal-to-authority accusation filed on its linkage page, a claim on another belief that reads
    the same, and one that reads alike and says the opposite. No live claim has an accusation filed yet, so the carry
    is exercised here."""
    pages = [dict(key='b', kind='belief', text='Cities should plant more trees.', topic='t'),
             dict(key='r', kind='claim', text='Street trees lower summer temperatures in dense city neighborhoods.', parent='b'),
             dict(key='lk', kind='linkage', parent='b', x='r', y='b', type='Argument', direction='Supports'),
             dict(key='acc', kind='claim', text='Leading planners endorse street trees, which says nothing about the temperature evidence.', parent='lk'),
             dict(key='b2', kind='belief', text='Towns should require shade trees on new streets.', topic='t'),
             dict(key='r2', kind='claim', text='Street trees lower summer temperatures in crowded city neighborhoods.', parent='b2'),
             dict(key='r3', kind='claim', text='Street trees do not lower summer temperatures in dense city neighborhoods.', parent='b2'),
             dict(key='o', kind='claim', text='Watering young saplings costs a town money every dry summer.', parent='b2',
                  etype='statistics', erq=3, erp=100)]
    edges = [dict(page='b', section='argument', side='agree', claim='r', link='lk'),
             dict(page='lk', section='argument', side='disagree', claim='acc', extra=f'tag: {tag}' if tag else ''),
             dict(page='b2', section='argument', side='agree', claim='r2'),
             dict(page='b2', section='argument', side='disagree', claim='r3'),
             dict(page='b2', section='argument', side='disagree', claim='o')]
    d = tempfile.mkdtemp(prefix='fallacy-')
    IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='cities should plant trees')])
    c = RS.Corpus(d, 'x'); c.prov = {'rev': None, 'date': None, 'dirty': False}
    shutil.rmtree(d, ignore_errors=True)
    return c


class TestPossibleFallacies(unittest.TestCase):

    def test_a_named_phrase_raises_its_flag_and_says_which_words(self):
        got = F.flags('Everyone knows shade cools a street in summer.')
        self.assertEqual([(n, w) for n, _, w in got], [('Appeal to popularity', 'Everyone knows')])

    def test_plain_wording_raises_nothing(self):
        self.assertEqual(F.flags('Street trees lower summer surface temperatures by several degrees.'), [])

    def test_the_page_shows_the_flag_with_forms_to_argue_it(self):
        c = corpus('Everyone knows shade cools a street in summer.')
        h = RS.render_belief(c, c.tabs['b'])
        self.assertIn('Appeal to popularity?', h)
        self.assertIn('Everyone knows', h)
        self.assertIn('Reason%20to%20disagree%3A%20it%20is%20appeal%20to%20popularity', h)
        self.assertIn('Reason%20to%20agree%3A%20it%20is%20not%20appeal%20to%20popularity', h)
        self.assertIn('page=r', h)

    def test_a_flag_moves_no_score(self):
        flagged = corpus('Everyone knows shade cools a street in summer.')
        plain = corpus('Shade cools a street in summer, by several degrees.')
        for c in (flagged, plain):
            b = c.tabs['b']
            self.assertAlmostEqual(c.truth(b), 0.5)
        self.assertEqual(flagged.stats(flagged.tabs['b'])['tally']['share'], plain.stats(plain.tabs['b'])['tally']['share'])
        self.assertTrue(F.page_flags(flagged, flagged.tabs['b']))
        self.assertFalse(F.page_flags(plain, plain.tabs['b']))

    def test_a_filed_accusation_is_asked_on_a_claim_that_reads_the_same(self):
        c = accused()
        self.assertEqual(list(F.accusations(c)), [c.tabs['r']])
        h = RS.render_belief(c, c.tabs['r2'])
        self.assertRegex(h, r'<th\b[^>]*>Reason or claim</th>')
        row = re.search(r'<tr><td class="t">This claim<br>.*?</tr>', h, re.S)
        self.assertIsNotNone(row, 'the carried accusation is not in the Possible fallacy table')
        row = row.group(0)
        self.assertIn('Appeal to authority?', row)
        self.assertRegex(row, r'reads the same as <a href="[^"]*r\.html">')
        self.assertIn('Reason%20to%20disagree%3A%20it%20is%20appeal%20to%20authority', row)
        self.assertIn('Reason%20to%20agree%3A%20it%20is%20not%20appeal%20to%20authority', row)
        self.assertIn('page=r2', row)
        self.assertEqual(RS.page_json(c, c.tabs['r2'])['carried_fallacies'], [{'reads_like': 'r', 'filed_on': 'lk', 'fallacy': 'Appeal to authority'}])

    def test_it_is_not_carried_to_a_claim_that_says_the_opposite_or_to_an_unrelated_one(self):
        c = accused()
        for key in ('r3', 'o', 'b2'):
            self.assertEqual(F.carried(c, c.tabs[key]), [], key)
            self.assertNotIn('This claim<br>', RS.render_belief(c, c.tabs[key]), key)

    def test_a_carried_accusation_moves_no_score(self):
        """Every page scores the same with the carry-over as without it: the accusation's tag is the only difference
        between the two corpora, and no scorer reads a tag."""
        withc, without = accused(), accused(tag='')
        self.assertTrue(F.carried(withc, withc.tabs['r2']))
        self.assertFalse(F.carried(without, without.tabs['r2']))
        for c in (withc, without):
            for pid in c.specs:
                RS.render_belief(c, pid) if c.kind(pid) in ('belief', 'claim') else RS.render_special(c, pid)
        self.assertEqual(sorted(withc.key.values()), sorted(without.key.values()))
        n = 0
        for key, pid in withc.tabs.items():
            qid = without.tabs[key]
            a, b = withc.stats(pid), without.stats(qid)
            self.assertAlmostEqual(withc.truth(pid), without.truth(qid), places=12, msg=key)
            self.assertAlmostEqual(withc.conf.of(pid), without.conf.of(qid), places=12, msg=key)
            self.assertAlmostEqual(withc.rank.of(pid), without.rank.of(qid), places=12, msg=key)
            for f in ('truth', 'raw', 'pro', 'con', 'pos', 'neg', 'belief'):
                if a.get(f) is not None or b.get(f) is not None: self.assertAlmostEqual(a.get(f), b.get(f), places=12, msg=(key, f))
            self.assertEqual(a.get('tally'), b.get('tally'), key)
            n += 1
        self.assertEqual(n, len(withc.specs))
        self.assertNotAlmostEqual(withc.truth(withc.tabs['b2']), 0.5, places=3)

    def test_every_pattern_compiles_and_is_listed_with_what_it_is(self):
        self.assertEqual(len(F.COMPILED), len(F.PATTERNS))
        for name, what, pats in F.PATTERNS:
            self.assertTrue(name and what and pats)


if __name__ == '__main__':
    unittest.main()
