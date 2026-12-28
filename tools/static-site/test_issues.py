"""What should happen on the issues the exchanges take the most bets on (issues.py, should.html)."""
import ast, csv, datetime, glob, os, re, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import exchanges as EX
import issues as I
import marks as MARKS
import market as MK
from test_exchanges import corpus, with_predictions, KALSHI, POLY

ROW = dict(issue='City trees', page='a', since='2026-12-01', exchange='polymarket', address=POLY, title='More <b>trees</b> by 2031?',
           closes='2031-01-01', volume='2500000', read='2026-12-02')


def table(folder, *rows):
    with open(I.path(folder), 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, I.COLS); w.writeheader(); w.writerows(rows)
    return folder


class TestTheTable(unittest.TestCase):
    def setUp(self): self.d = tempfile.mkdtemp(prefix='iss-')
    def tearDown(self): shutil.rmtree(self.d)

    def test_no_table_is_no_issues(self): self.assertEqual(I.read(self.d), [])

    def test_the_issue_with_the_most_money_bet_comes_first(self):
        got = I.ranked(I.read(table(self.d, ROW, dict(ROW, issue='Parks', page='b', volume='2000000'),
                                    dict(ROW, issue='Parks', page='b', volume='900000', address=KALSHI, exchange='kalshi'),
                                    dict(ROW, volume=''))))
        self.assertEqual([(x['issue'], x['volume']) for x in got], [('Parks', 2900000), ('City trees', 2500000)])

    def test_a_line_that_could_mislead_stops_the_build(self):
        for bad in (dict(address='https://example.com/event/x'), dict(page=''), dict(closes='soon'), dict(volume='2.5 million')):
            with self.assertRaises(ValueError, msg=str(bad)): I.read(table(self.d, dict(ROW, **bad)))
        with self.assertRaises(ValueError): I.read(table(self.d, ROW, dict(ROW, page='b')))

    def test_a_question_runs_at_least_ninety_days_and_every_day_offered_is_written_down(self):
        for n in range(800):
            t = datetime.date(2026, 1, 1) + datetime.timedelta(days=n)
            d = I.day_for(t)
            self.assertGreaterEqual((d - t).days, I.AHEAD); self.assertIn((d.month, d.day), ((6, 30), (12, 31)))
        rows = I.read(table(self.d, ROW))
        self.assertEqual(I.due_unmarked(rows, {}, '2027-06-30'), [], 'the day itself is not over')
        self.assertEqual(I.due_unmarked(rows, {}, '2028-01-01'), [('a', '2027-06-30'), ('a', '2027-12-31')])
        self.assertEqual(I.due_unmarked(rows, {('a', '2027-06-30'): 1.0}, '2027-07-01'), [])
        self.assertIn(('a', '2027-06-30'), MARKS.waiting(self.d, datetime.date(2027, 7, 1)))

    def test_a_scorer_never_reads_an_issue(self):
        def imports(fn):
            with open(fn, encoding='utf-8') as fh: tree = ast.parse(fh.read())
            return {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertEqual({m for m in imports(os.path.join(HERE, 'issues.py')) if os.path.exists(os.path.join(HERE, f'{m}.py'))}, {'exchanges'})
        users = {os.path.basename(f) for f in glob.glob(os.path.join(HERE, '*.py')) if not os.path.basename(f).startswith('test_') and 'issues' in imports(f)}
        self.assertEqual(users, {'marks.py', 'render_site.py'})


class TestThePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.RS = RS
        cls.with_, cls.without = table(with_predictions(corpus()), ROW), with_predictions(corpus())
        EX.write(cls.with_, EX.record([], 'p1', 'kalshi', KALSHI, 'Will planted blocks read cooler by 2031?', '2026-12-01'))
        cls.out, cls.bare = tempfile.mkdtemp(prefix='iss-w-'), tempfile.mkdtemp(prefix='iss-n-')
        cls.c, cls.broken = RS.build(cls.with_, cls.out)
        cls.n, cls.broken_n = RS.build(cls.without, cls.bare)

    @classmethod
    def tearDownClass(cls):
        for d in ('with_', 'without', 'out', 'bare'): shutil.rmtree(getattr(cls, d, ''), ignore_errors=True)

    def page(self, name, out=None):
        with open(os.path.join(out or self.out, name), encoding='utf-8') as fh: return fh.read()

    def test_no_issue_means_no_page_and_no_dead_link(self):
        self.assertEqual((self.broken, self.broken_n), ([], []))
        self.assertFalse(os.path.exists(os.path.join(self.bare, 'should.html')))

    def test_an_issue_moves_no_number(self):
        for pid in self.c.specs:
            self.assertEqual(self.c.truth(pid), self.n.truth(pid))
            if self.c.kind(pid) in ('belief', 'claim'): self.assertEqual(self.c.score(pid), self.n.score(pid))

    def test_the_page_lists_the_issue_its_market_and_the_score_its_own_page_shows(self):
        h = self.page('should.html')
        row = re.search(r'<tr\b[^>]*id="city-trees".*?</tr>', h, re.S).group(0)
        self.assertIn('href="p/a.html"', row); self.assertIn('$2.5 million', row)
        self.assertIn('More &lt;b&gt;trees&lt;/b&gt; by 2031?', row, 'a market title is text and never markup')
        self.assertIn(self.RS.score_text(self.c, self.c.tabs['a']), row)
        self.assertRegex(h, r'id="prices"'); self.assertIn('href="p/p1.html"', h)
        self.assertIn('the Truth furthest from 0.50 first', h[h.index('id="prices"'):], 'the list of prices does not say how it is ordered')
        self.assertIn('should.html#city-trees', self.page('index.html'))

    def test_the_prices_list_opens_on_the_truth_furthest_from_the_middle(self):
        d = table(with_predictions(corpus()), ROW); self.addCleanup(shutil.rmtree, d, True)
        c = self.RS.Corpus(d, 'x'); c.prov = {'rev': None, 'date': None, 'dirty': False}; c.issues = I.ranked(I.read(d))
        ends = ('b', 'p1', 'a', 'r1'); truths = {k: round(c.truth(c.tabs[k]), 2) for k in ends}
        self.assertGreater(len(set(truths.values())), 2, 'these four pages no longer read differently')
        c.markets = [dict(page=k, exchange='kalshi', address=KALSHI, title='x', checked='2026-12-01') for k in ends]
        prices = self.RS.render_should(c, 'x')['should.html']; prices = prices[prices.index('id="prices"'):]
        shown = [float(x) for x in re.findall(r'<td class="sc">([\d.]+)</td>', prices[:prices.index('</table>')])]
        self.assertEqual(shown, sorted(truths.values(), key=lambda t: -abs(t - 0.5)))

    def test_only_an_issues_page_words_a_question_about_its_score(self):
        box = re.search(r'<section\b[^>]*id="market-question".*?</section>', self.page('p/a.html'), re.S).group(0)
        self.assertIn('be above zero at the end of', box); self.assertIn('anyone can add a reason', box)
        self.assertIn('data/marks.csv', box); self.assertTrue(os.path.exists(os.path.join(self.out, 'data', 'marks.csv')))
        self.assertIn('counted can change too', box, 'nothing leaves a change in how Scores are counted out of this number, so the question says it can come')
        self.assertIn('data/recounts.csv', box); self.assertTrue(os.path.exists(os.path.join(self.out, 'data', 'recounts.csv')))
        self.assertNotIn('be above zero', self.page('p/p1.html')); self.assertNotIn('id="market-question"', self.page('p/b.html'))

    def test_an_issue_with_no_page_stops_the_build(self):
        d = table(with_predictions(corpus()), dict(ROW, page='nobody-wrote-this'))
        out = tempfile.mkdtemp(prefix='iss-x-')
        try:
            with self.assertRaises(ValueError): self.RS.build(d, out)
        finally: shutil.rmtree(d); shutil.rmtree(out, ignore_errors=True)


if __name__ == '__main__': unittest.main()
