"""Tests for consensus (consensus.py)."""
import ast, datetime, glob, json, os, re, shutil, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import consensus as CN
import history as HISTORY

TODAY = '2026-12-26'
READ = ({'example.org/a'}, 'rct', 1, 'double', True)


def passing(**change):
    """A belief that passes every test, with one thing changed."""
    d = dict(line=[('2026-09-01', 4.0)], now=4.0, gross=20.0, today=TODAY, filed=dict(a=4, b=3, c=3, d=2, e=2), findings=[READ],
             reasons_tested=3, reasons=4, links_argued=1, links=5)
    d.update(change)
    return CN.measure(**d)


class TheFiveTests(unittest.TestCase):
    def test_a_belief_that_passes_all_five_has_reached_consensus(self):
        m = passing()
        self.assertTrue(m['reached'])
        self.assertEqual(m['met'], 5)

    def test_failing_any_one_of_them_is_not_consensus(self):
        for name, change in (('settled', dict(line=[('2026-12-01', 4.0)])), ('people', dict(filed=dict(a=1, b=1))),
                             ('diversity', dict(filed=dict(a=50, b=1, c=1, d=1, e=1))),
                             ('sources', dict(findings=[READ, READ[:4] + (False,)])), ('reasons', dict(reasons_tested=2))):
            m = passing(**change)
            self.assertFalse(m['reached'], name)
            self.assertEqual([k for k, t in m['tests'].items() if not t['met']], [name])

    def test_a_belief_far_below_zero_can_reach_it(self):
        self.assertTrue(passing(line=[('2026-09-01', -9.0)], now=-9.0)['reached'])

    def test_a_page_with_nothing_filed_passes_nothing_that_reads_steady(self):
        m = passing(gross=0.0, filed={}, findings=[], reasons=0, reasons_tested=0)
        self.assertEqual(m['met'], 0)

    def test_the_run_of_steady_days_stops_at_the_first_day_outside_the_band(self):
        line = [('2026-09-01', 1.0), ('2026-10-01', 3.5), ('2026-11-01', 4.5)]
        self.assertEqual(CN.steady_since(line, 4.0, TODAY, 1.0), '2026-10-01')
        self.assertEqual(CN.steady_since(line, 4.0, TODAY, 0.5), '2026-11-01')
        self.assertEqual(CN.steady_since(line, 9.0, TODAY, 1.0), TODAY)
        self.assertEqual(CN.steady_since([('2026-09-01', 4.0), ('2026-10-01', None), ('2026-11-01', 4.0)], 4.0, TODAY, 1.0), '2026-11-01')

    def test_a_slow_drift_is_not_steady(self):
        """The band is over the whole run, not from one day to the next."""
        line = [(f'2026-{m:02d}-01', float(m)) for m in range(1, 13)]
        self.assertEqual(CN.steady_since(line, 12.0, TODAY, 2.0), '2026-10-01')

    def test_a_study_two_findings_cite_counts_once(self):
        got = CN.studies([({'s1'}, 'rct', 1, 'double'), ({'s1'}, 'rct', 3, None), ({'s2'}, 'meta', 13, 'not reported'), ({'s3'}, 'observational', 1, 'open'),
                          ({'n'}, 'news', 1, None)])
        self.assertEqual(got, dict(studies=3, results=17, trials=1, blind=1))

    def test_one_paper_cited_three_ways_is_one_study(self):
        cite = 'David Figlio and Umut Özek, NBER Working Paper 34388'
        a = CN.names('https://www.nber.org/papers/w34388', cite)
        b = CN.names('https://www.nber.org/system/files/working_papers/w34388/w34388.pdf', 'Figlio, 2025')
        self.assertEqual(CN.studies([(a, 'rct', 1, None), (b, 'rct', 1, None), (CN.names(None, cite), 'rct', 1, None)])['studies'], 1)
        x, y, z = {'p'}, {'q'}, {'p', 'q'}
        self.assertEqual(CN.studies([(x, 'rct', 1, None), (y, 'rct', 1, None), (z, 'rct', 1, None)])['studies'], 1, 'a third citation ties the first two')
        self.assertIn('doi:10.1038/s41586-024-07500-2', CN.names('https://doi.org/10.1038/s41586-024-07500-2', None))
        self.assertIn('arxiv:2510.13939', CN.names('https://arxiv.org/abs/2510.13939', None))
        self.assertIn('pmc:11208135', CN.names('https://pmc.ncbi.nlm.nih.gov/articles/PMC11208135/', None))

    def test_a_typed_cell_is_read_the_way_people_type_it(self):
        for typed, v in (('Double', 'double'), ('double-blind', 'double'), ('Single blinded', 'single'), ('not blind', 'open'),
                         ('Not reported', 'not reported'), ('banana', None), ('', None)):
            self.assertEqual(CN.blind_as(typed), v, typed)
        self.assertTrue(CN.dated('2026-12-01'))
        self.assertFalse(CN.dated('not yet'))
        self.assertFalse(CN.dated(None))


class TheFirewall(unittest.TestCase):
    def test_no_scorer_reads_either(self):
        for name in ('score_reference', 'evidence', 'confidence', 'tally', 'sensitivity', 'reasonrank', 'similarity', 'integrity', 'conformance',
                     'views', 'outcome', 'market', 'score_rules', 'ise_tables', 'engagement', 'personal', 'wars', 'marks'):
            with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: src = fh.read()
            got = {a.name.split('.')[0] for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import) for a in n.names}
            got |= {(n.module or '').split('.')[0] for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom)}
            self.assertNotIn('consensus', got, name)

    def test_the_measure_takes_no_vote(self):
        import inspect
        self.assertNotIn('votes', inspect.signature(CN.measure).parameters)


class ThePages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import render_site as RS
        import ise_tables as IT
        import test_engagement as TE
        cls.RS = RS
        cls.src = tempfile.mkdtemp(prefix='consensus-src-'); cls.out = tempfile.mkdtemp(prefix='consensus-out-')
        pages, edges = TE.tables()
        # a more general belief with a finding of its own, linked above b, and definitions somebody added to b
        pages += [dict(key='up', kind='belief', text='Denver should make every street safe for people who cycle.'),
                  dict(key='h', kind='claim', text='A 2020 count found 40,000 people cycling in Denver each weekday.', parent='up', etype='statistics')]
        edges += [dict(page='b', section='upstream', side='agree', claim='up'), dict(page='up', section='evidence', side='agree', claim='h', source='Denver count, 2020')]
        edges += [dict(page='b', section='definition', extra=f'term: lane {i} | definition: A lane. | added_by: definer-{i}') for i in range(6)]
        for e in edges:
            if e.get('claim') == 'f': e['extra'] = 'url: https://example.org/s | checked: 2026-12-01 | added_by: reader-two | blind: single'
        IT.write_csv(pages, edges, cls.src, topics=[])
        HISTORY.write(cls.src, [('2026-01-05', 'b', 1.0, []), ('2026-02-01', 'b', -2.0, [HISTORY.Part(-3.0, 'others', others=2)])],
                      [('2026-01-05', 'x', 1), ('2026-02-01', 'y', 3)])
        cls.site = os.path.join(cls.out, 's')
        cls.c, cls.broken = RS.build(cls.src, cls.site)
        with open(os.path.join(cls.site, 'p', 'b.html'), encoding='utf-8') as fh: cls.page = fh.read()
        with open(os.path.join(cls.site, 'p', 'r1.html'), encoding='utf-8') as fh: cls.claim = fh.read()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.src); shutil.rmtree(cls.out)

    def test_a_belief_page_shows_the_five_tests_and_opens_the_score_history(self):
        self.assertFalse(self.broken)
        part = self.page.split('id="consensus"')[1].split('</section>')[0]
        for name, _ in CN.TESTS.values(): self.assertIn(name, part)
        self.assertIn('Not reached', part)
        self.assertIn('Independent studies cited: 1 (1 blind)', part)
        self.assertIn('<a href="#history">', part)
        self.assertIn('id="history"', self.page)
        self.assertNotIn('id="consensus"', self.claim, 'a claim page has no such section')

    def test_the_page_and_its_data_file_agree(self):
        with open(os.path.join(self.site, 'p', 'b.json'), encoding='utf-8') as fh: j = json.load(fh)['consensus']
        self.assertEqual(j['tests']['people']['value'], 2, 'the maintainer, and the reader who filed the finding')
        self.assertEqual(j['passed'], sum(t['passed'] for t in j['tests'].values()))
        self.assertIn(f'{j["passed"]} of 5 tests passed', self.page)

    def test_a_belief_is_not_lent_what_is_filed_on_the_one_above_it_nor_its_definitions(self):
        pid = {k: p for p, k in self.c.key.items()}
        m = self.RS.consensus_of(self.c, pid['b'])
        self.assertEqual(m['tests']['sources']['of'], 1, 'the finding on the more general belief is not beneath this one')
        self.assertEqual(m['tests']['people']['value'], 2, 'six people who each added a definition tested nothing')

    def test_the_finding_says_whether_its_study_was_blind(self):
        self.assertIn('single blind', self.claim)


if __name__ == '__main__': unittest.main()
