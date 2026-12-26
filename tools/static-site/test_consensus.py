"""Tests for consensus (consensus.py) and the record of past Scores it reads (score_history.py)."""
import ast, datetime, glob, json, os, re, shutil, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import consensus as CN
import score_history as SH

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
        self.assertEqual(CN.steady_since([('2026-09-01', 4.0), ('2026-10-01', 'gone'), ('2026-11-01', 4.0)], 4.0, TODAY, 1.0), '2026-11-01')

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


class TheRecord(unittest.TestCase):
    def test_a_line_is_added_only_when_the_score_moves(self):
        rec = {}
        self.assertEqual(SH.add(rec, '2026-01-01', {'a': 1.0, 'b': 2.0}), ['a', 'b'])
        self.assertEqual(SH.add(rec, '2026-01-02', {'a': 1.0, 'b': 2.5}), ['b'])
        self.assertEqual(SH.add(rec, '2026-01-03', {'b': 2.5}), ['a'])
        self.assertEqual(rec, {'a': [('2026-01-01', 1.0), ('2026-01-03', SH.GONE)], 'b': [('2026-01-01', 2.0), ('2026-01-02', 2.5)]})
        self.assertEqual(SH.add(rec, '2026-01-04', {'b': 2.5}), [], 'a page that is gone is closed once')

    def test_a_second_count_on_one_day_replaces_the_first(self):
        rec = {'a': [('2026-01-01', 1.0), ('2026-01-02', 3.0)]}
        SH.add(rec, '2026-01-02', {'a': 1.0})
        self.assertEqual(rec, {'a': [('2026-01-01', 1.0)]})
        with self.assertRaises(ValueError): SH.add(rec, '2025-12-31', {'a': 2.0})

    def test_it_reads_back_what_it_wrote(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(SH.read(d), {})
            rec = {'a': [('2026-01-01', -1.25), ('2026-01-03', SH.GONE)]}
            SH.write(d, rec)
            self.assertEqual(SH.read(d), rec)

    def test_a_line_nobody_can_read_stops_the_daily_job_and_not_a_build(self):
        with tempfile.TemporaryDirectory() as d:
            with open(SH.path(d), 'w', encoding='utf-8') as fh: fh.write('day,page,score\n9/20/2026,a,1\n2026-01-01,a,\n2026-01-01\n2026-01-01,a,nan\n2026-01-02,a,1.50\n')
            self.assertEqual(SH.read(d), {'a': [('2026-01-02', 1.5)]})
            with self.assertRaises(ValueError): SH.read(d, strict=True)

    def test_a_shallow_copy_cannot_overwrite_the_record(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            git = lambda at, *a: subprocess.run(['git', '-C', at, '-c', 'user.name=t', '-c', 'user.email=t@example.org', '-c', 'commit.gpgsign=false', *a], check=True, capture_output=True)
            full, part = os.path.join(d, 'full'), os.path.join(d, 'part'); os.makedirs(os.path.join(full, 'c'))
            git(d, 'init', '-q', full)
            for n in '12':
                with open(os.path.join(full, 'c', 'f'), 'w') as fh: fh.write(n)
                git(full, 'add', '.'); git(full, 'commit', '-qm', n)
            git(d, 'clone', '-q', '--depth', '1', 'file://' + full, part)
            SH.write(part, {'a': [('2026-01-01', 1.0)]})
            with self.assertRaises(SystemExit): SH.recount(part, part, 'c', lambda _: {'a': 2.0}, lambda _: None)
            self.assertEqual(SH.read(part), {'a': [('2026-01-01', 1.0)]})
            SH.recount(full, full, 'c', lambda _: {'a': 2.0}, lambda _: None)
            self.assertEqual([v for _, v in SH.read(full)['a']], [2.0])

    def test_the_line_drawn_ends_at_the_score_the_page_shows(self):
        line = [('2026-01-01', 1.0), ('2026-12-01', 2.0)]
        self.assertEqual(SH.window(line, 2.5, TODAY, 90), [('2026-09-27', 1.0), ('2026-12-01', 2.0), (TODAY, 2.5)])
        self.assertEqual(SH.window(line, 2.0, TODAY, 90), [('2026-09-27', 1.0), ('2026-12-01', 2.0)])
        self.assertEqual(SH.window([], 2.0, TODAY, 90), [(TODAY, 2.0)])

    def test_the_daily_job_writes_and_pushes_only_when_something_moved(self):
        import intake as IN
        calls = []
        def run(args, **kw):
            calls.append(list(args)); return IN.dry_runner(args, **kw)
        with tempfile.TemporaryDirectory() as d:
            day = datetime.date(2026, 12, 26)
            self.assertEqual(SH.record_today(d, day, run, d, lambda _: {'a': 1.0}), ['a'])
            self.assertTrue(any('push' in a for a in calls), calls)
            calls.clear()
            self.assertEqual(SH.record_today(d, day + datetime.timedelta(days=1), run, d, lambda _: {'a': 1.0}), [])
            self.assertEqual(calls, [])

    def test_the_live_record_holds_a_line_for_each_belief_and_only_moves(self):
        rec = SH.read(os.path.join(HERE, 'content'))
        self.assertGreater(len(rec), 300)
        for page, line in rec.items():
            self.assertEqual([d for d, _ in line], sorted({d for d, _ in line}), page)
            self.assertTrue(all(a[1] != b[1] for a, b in zip(line, line[1:])), page)


class TheFirewall(unittest.TestCase):
    def test_no_scorer_reads_either(self):
        for name in ('score_reference', 'evidence', 'confidence', 'tally', 'sensitivity', 'reasonrank', 'similarity', 'integrity', 'conformance',
                     'views', 'outcome', 'market', 'score_rules', 'ise_tables', 'engagement', 'personal', 'wars', 'marks'):
            with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: src = fh.read()
            got = {a.name.split('.')[0] for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import) for a in n.names}
            got |= {(n.module or '').split('.')[0] for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom)}
            self.assertFalse(got & {'consensus', 'score_history'}, name)
            self.assertNotIn('scores.csv', src, name)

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
        SH.write(cls.src, {'b': [('2026-01-05', 1.0), ('2026-02-01', -2.0)]})
        cls.site = os.path.join(cls.out, 's')
        cls.c, cls.broken = RS.build(cls.src, cls.site)
        with open(os.path.join(cls.site, 'p', 'b.html'), encoding='utf-8') as fh: cls.page = fh.read()
        with open(os.path.join(cls.site, 'p', 'r1.html'), encoding='utf-8') as fh: cls.claim = fh.read()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.src); shutil.rmtree(cls.out)

    def test_a_belief_page_shows_the_five_tests_and_the_score_over_time(self):
        self.assertFalse(self.broken)
        part = self.page.split('id="consensus"')[1].split('</section>')[0]
        for name, _ in CN.TESTS.values(): self.assertIn(name, part)
        self.assertIn('Not reached', part)
        self.assertIn('Independent studies cited: 1 (1 blind)', part)
        self.assertIn('<svg', part)
        self.assertIn('2026-02-01: ', part)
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

    def test_the_record_is_published(self):
        self.assertTrue(os.path.exists(os.path.join(self.site, 'data', 'scores.csv')))


if __name__ == '__main__': unittest.main()
