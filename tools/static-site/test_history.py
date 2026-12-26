"""The record of every page's Score day by day (history.py): worked out from the versions a repository holds, split into
what moved it, and shown on the page, in its data file and in the file a game reads. The repositories here are made up,
a few pages each, with commits dated by the test."""
import ast, collections, contextlib, datetime, io, json, os, re, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import history as H
import ise_tables as IT
import market as MK
import render_site as RS

TOPICS = [dict(key='t', name='Cities', parent='', definition='', scope='', axis='cities should plant trees')]
WORDS = dict(b='Cities should plant more trees.', n='Cities should pave their parks.', r1='Trees cool the streets beneath them.',
             r2='Trees cost money to water and prune.', r3='A shaded street sells more coffee.', r4='Falling limbs hurt people every winter.',
             e1='Shaded streets measured four degrees cooler than bare ones in 2020.', p1='Planted blocks will read cooler by 2031.',
             x1='Leaves return water to the air, which takes heat out of it.', x2='A dark leaf warms in the sun like any dark surface.',
             lk='Cooling a street is a reason to plant more trees in a city.', o1='A cooler street can be had without a single tree.',
             w1='The 2031 survey found planted blocks three degrees cooler.')


class Repository:
    """A repository of the site's tables, whose commits carry the dates a test gives them."""

    def __init__(self):
        self.root = tempfile.mkdtemp(prefix='history-test-')
        self.content = os.path.join(self.root, 'tools', 'static-site', 'content')
        os.makedirs(self.content)
        self.git('init', '-q', '-b', 'master'); self.git('config', 'user.email', 'test@example.com'); self.git('config', 'user.name', 'Test')

    def git(self, *args, at=None):
        env = dict(os.environ, **({'GIT_COMMITTER_DATE': at, 'GIT_AUTHOR_DATE': at} if at else {}))
        r = subprocess.run(['git', '-C', self.root, *args], capture_output=True, text=True, env=env)
        if r.returncode: raise AssertionError(f'git {args}: {r.stderr}')
        return r.stdout.strip()

    def commit(self, at, rows, kinds=(), **sources):
        """The tables on a day: `rows` as (page, section, side, claim) or with a fifth item of more columns, and the pages
        are whatever they name. `kinds` makes a page a belief, and a keyword gives a page its etype."""
        keys = list(dict.fromkeys(['b'] + [k for r in rows for k in (r[0], r[3]) if k] + [r[4]['link'] for r in rows if len(r) > 4 and r[4].get('link')]))
        pages = [dict(key=k, kind='linkage' if k == 'lk' else 'belief' if k == 'b' or k in kinds else 'claim', text=WORDS[k],
                      topic='t' if k == 'b' or k in kinds else '', parent='' if k == 'b' or k in kinds else 'b',
                      **(dict(etype=sources[k]) if k in sources else {})) for k in keys]
        edges = [dict(page=r[0], section=r[1], side=r[2], **({'claim': r[3]} if r[3] else {}), **(r[4] if len(r) > 4 else {})) for r in rows]
        IT.write_csv(pages, edges, self.content, topics=TOPICS)
        self.git('add', '-A'); self.git('commit', '-q', '--allow-empty', '-m', 'tables', at=at + ' +0000')
        return self.git('rev-parse', 'HEAD')

    def repo(self): return H.Repo(self.root)
    def close(self): shutil.rmtree(self.root, ignore_errors=True)


FOR, AGAINST = ('b', 'argument', 'agree', 'r1'), ('b', 'argument', 'disagree', 'r2')
FOUND = ('b', 'evidence', 'agree', 'e1', dict(source='City survey, 2020'))
BENEATH, ANSWER = ('r1', 'argument', 'agree', 'x1'), ('r1', 'argument', 'disagree', 'x2')
LINKED = ('b', 'argument', 'agree', 'r1', dict(link='lk'))
OBJECTION = ('lk', 'argument', 'disagree', 'o1')
PREDICTED = ('b', 'prediction', 'agree', 'p1', dict(deadline='2026-10-01; the city heat survey'))
HAPPENED = ('p1', 'evidence', 'agree', 'w1', dict(source='City heat survey, 2031', extra='tag: test.came-true'))


def a_season(r):
    """Seven days of a belief: filed, argued, moved, a day with nothing, a claim taken off, and a result."""
    r.commit('2026-09-01 09:00', [FOR])
    r.commit('2026-09-01 22:00', [FOR, AGAINST])                                            # the day ends with one each way
    r.commit('2026-09-03 08:00', [FOR, AGAINST, FOUND], e1='rct')
    r.commit('2026-09-05 08:00', [FOR, AGAINST, FOUND, BENEATH], e1='rct')
    r.commit('2026-09-06 08:00', [LINKED, AGAINST, FOUND, BENEATH, OBJECTION], e1='rct')
    r.commit('2026-09-08 08:00', [LINKED, FOUND, BENEATH, OBJECTION, PREDICTED], e1='rct')
    r.commit('2026-10-02 08:00', [LINKED, FOUND, BENEATH, OBJECTION, PREDICTED, HAPPENED], e1='rct', w1='record')


class TestTheRecordIsWorkedOutFromTheRepository(unittest.TestCase):

    def setUp(self):
        self.r = Repository(); self.out = tempfile.mkdtemp(prefix='history-out-')

    def tearDown(self): self.r.close(); shutil.rmtree(self.out, ignore_errors=True)

    def update(self, today, out=None, every=False):
        return H.update(out or self.out, self.r.repo(), today, every)

    def shown_on(self, day):
        """The Scores the pages of a day show, straight from its tables."""
        with tempfile.TemporaryDirectory() as d:
            c = RS.Corpus(self.r.repo().tables([v for v in self.r.repo().versions('2027-01-01') if v[0] <= day][-1][1], d), 'x')
            return {c.key[p]: RS.sf(RS.score_value(c, p)) for p in c.specs if c.kind(p) in ('belief', 'claim')}

    def test_every_day_holds_the_score_its_pages_showed_and_the_parts_add_up(self):
        a_season(self.r)
        done = self.update('2026-10-03')
        self.assertEqual(done['days'], ['2026-09-01', '2026-09-03', '2026-09-05', '2026-09-06', '2026-09-08', '2026-10-02'])
        rec = H.read(self.out)
        for day in done['days']:
            for key, score in self.shown_on(day).items():
                self.assertEqual(RS.sf(H.on(rec.get(key, []), day) or 0.0), score, f'{key} on {day}')
        said = 0
        for key, lines in rec.items():
            held = 0.0
            for l in lines:
                if l.moved:
                    said += 1
                    self.assertAlmostEqual(sum(m.amount for m in l.moved), l.change, places=9, msg=f'{key} on {l.day}: the parts do not add up to the change')
                    self.assertAlmostEqual(held + l.change, l.score, places=9, msg=f'{key} on {l.day}')
                held = l.score or 0.0
        self.assertGreater(said, 5, 'hardly a line says what moved a Score, so the sums above prove little')

    def test_each_line_says_what_moved_the_score_that_day(self):
        a_season(self.r); self.update('2026-10-03')
        b = {l.day: l for l in H.read(self.out)['b']}
        self.assertEqual((b['2026-09-01'].score, b['2026-09-01'].moved), (0.0, []), 'a belief is recorded from its first day even at +0.00')
        filed = b['2026-09-03'].moved
        self.assertEqual([(m.what, m.entry, m.side) for m in filed], [('added', 'e1', 'for')])
        argued = b['2026-09-05'].moved
        self.assertEqual([(m.what, m.entry, m.side, m.was) for m in argued], [('argument_score', 'r1', 'for', 0.0)], 'a reason filed beneath r1 raises r1')
        self.assertGreater(argued[0].now, 0)
        linked = b['2026-09-06'].moved
        self.assertEqual([(m.what, m.entry, m.was, m.now) for m in linked], [('linkage', 'r1', 1.0, 0.5)], 'one unanswered objection halves a linkage')
        self.assertLess(linked[0].amount, 0)
        gone = {m.what: m for m in b['2026-09-08'].moved}
        self.assertEqual((gone['removed'].entry, gone['removed'].side), ('r2', 'against')); self.assertGreater(gone['removed'].amount, 0, 'a reason against it taken off raises the Score')
        self.assertEqual((gone['added'].entry, gone['added'].side), ('p1', 'for'))
        self.assertEqual([(m.what, m.entry, m.side) for m in b['2026-10-02'].moved], [('result', 'p1', None)], 'a recorded result is one part, the prediction\'s own line with it')

    def test_a_result_that_settles_less_than_it_did_is_said_so(self):
        r = self.r
        with_link = PREDICTED[:4] + (dict(PREDICTED[4], link='lk'),)
        r.commit('2026-10-01 08:00', [FOR, FOUND, with_link], e1='rct')
        r.commit('2026-10-02 08:00', [FOR, FOUND, with_link, HAPPENED], e1='rct', w1='record')
        r.commit('2026-10-03 08:00', [FOR, FOUND, with_link, HAPPENED, OBJECTION], e1='rct', w1='record')
        self.update('2026-10-04')
        b = {l.day: l for l in H.read(self.out)['b']}
        self.assertEqual([m.what for m in b['2026-10-02'].moved], ['result']); self.assertGreater(b['2026-10-02'].change, 0)
        self.assertEqual([(m.what, m.entry) for m in b['2026-10-03'].moved], [('result_changed', 'p1')])
        self.assertLess(b['2026-10-03'].change, 0, 'an objection to the prediction\'s bearing takes back part of what its result settled')

    def test_a_day_at_a_time_and_all_at_once_give_the_same_files(self):
        a_season(self.r)
        for n in range(1, 34): self.update((datetime.date(2026, 9, 1) + datetime.timedelta(days=n)).isoformat())
        once = tempfile.mkdtemp(prefix='history-once-')
        try:
            self.update('2026-10-04', once)
            for f in (H.FILE, H.DAYS):
                self.assertEqual(H.open_text(os.path.join(self.out, f)), H.open_text(os.path.join(once, f)), f)
        finally: shutil.rmtree(once, ignore_errors=True)
        self.assertIsNone(self.update('2026-10-04'), 'a second run found something to add')

    def test_the_day_that_is_not_over_is_left_out(self):
        self.r.commit('2026-09-01 09:00', [FOR]); self.r.commit('2026-09-02 09:00', [FOR, AGAINST])
        self.assertEqual(self.update('2026-09-02')['days'], ['2026-09-01'])
        self.assertEqual(H.on(H.read(self.out)['b'], '2026-09-02'), H.on(H.read(self.out)['b'], '2026-09-01'))
        self.assertEqual(self.update('2026-09-03')['days'], ['2026-09-02'])

    def test_a_day_is_the_utc_day_and_a_version_dated_before_the_one_it_follows_counts_after_it(self):
        self.r.git('commit', '-q', '--allow-empty', '-m', 'before any table', at='2026-08-01 09:00 +0000')
        first = self.r.commit('2026-09-02 01:00', [FOR])
        r = self.r.repo()
        self.assertEqual(r.versions('2026-09-03'), [('2026-09-02', first)])
        # written at 23:30 in a zone an hour behind: past midnight in UTC, so the day after
        IT.write_csv([dict(key='b', kind='belief', text=WORDS['b'], topic='t')], [], self.r.content, topics=TOPICS)
        self.r.git('add', '-A'); self.r.git('commit', '-q', '-m', 'late', at='2026-09-04 23:30 -0100')
        late = self.r.git('rev-parse', 'HEAD')
        self.assertEqual(r.versions('2026-10-01'), [('2026-09-02', first), ('2026-09-05', late)])
        old = self.r.commit('2026-09-03 08:00', [FOR, AGAINST])
        self.assertEqual(r.versions('2026-10-01'), [('2026-09-02', first), ('2026-09-05', old)], 'a version put on the branch after another cannot belong to an earlier day')

    def test_work_counts_from_the_day_it_was_merged(self):
        first = self.r.commit('2026-09-01 08:00', [FOR])
        self.r.git('checkout', '-q', '-b', 'side'); self.r.commit('2026-09-02 08:00', [FOR, AGAINST])
        self.r.git('checkout', '-q', 'master'); self.r.git('merge', '-q', '--no-ff', '-m', 'merge', 'side', at='2026-09-04 08:00 +0000')
        merged = self.r.git('rev-parse', 'HEAD')
        self.assertEqual(self.r.repo().versions('2026-10-01'), [('2026-09-01', first), ('2026-09-04', merged)])

    def test_a_copy_that_holds_only_the_latest_versions_is_refused(self):
        self.r.commit('2026-09-01 08:00', [FOR]); self.r.commit('2026-09-02 08:00', [FOR, AGAINST])
        d = tempfile.mkdtemp(prefix='history-shallow-')
        try:
            subprocess.run(['git', 'clone', '-q', '--depth', '1', 'file://' + self.r.root, d], check=True, capture_output=True)
            with self.assertRaisesRegex(RuntimeError, 'only its latest versions'): H.Repo(d).versions('2026-10-01')
        finally: shutil.rmtree(d, ignore_errors=True)

    def test_a_page_that_goes_and_comes_back(self):
        r, two = self.r, ('n', 'argument', 'agree', 'r3')
        r.commit('2026-09-01 08:00', [FOR, two], kinds=('n',)); r.commit('2026-09-02 08:00', [FOR])
        r.commit('2026-09-04 08:00', [FOR, two, ('n', 'argument', 'agree', 'r4')], kinds=('n',))
        self.update('2026-10-01')
        lines = H.read(self.out)['n']
        self.assertEqual([(l.day, l.score is None, l.change, l.moved) for l in lines],
                         [('2026-09-01', False, None, []), ('2026-09-02', True, None, []), ('2026-09-04', False, None, [])])
        self.assertIsNone(H.on(lines, '2026-09-03')); self.assertEqual(H.on(lines, '2026-09-09'), lines[-1].score)
        self.assertFalse(H.moved(lines), 'a page that came back has not had its Score moved by anything filed')

    def test_a_claim_is_recorded_once_its_score_leaves_zero_and_the_line_says_what_moved_it(self):
        self.r.commit('2026-09-01 08:00', [FOR, AGAINST]); self.r.commit('2026-09-02 08:00', [FOR, AGAINST, BENEATH])
        self.update('2026-10-01'); rec = H.read(self.out)
        self.assertNotIn('r2', rec, 'a claim that has always stood at +0.00 has a line')
        self.assertEqual([(l.day, l.score, l.change) for l in rec['r1']], [('2026-09-02', rec['r1'][0].score, rec['r1'][0].score)])
        self.assertEqual([(m.what, m.entry) for m in rec['r1'][0].moved], [('added', 'x1')]); self.assertTrue(H.moved(rec['r1']))
        self.assertEqual(H.levels(rec['r1']), [('2026-09-01', 0.0), ('2026-09-02', rec['r1'][0].score)])

    def test_when_the_rule_changes_every_day_is_worked_out_again(self):
        """A line that moved because the counting changed would read as somebody arguing the page down."""
        a_season(self.r); self.update('2026-10-03')
        real = [H.open_text(os.path.join(self.out, f)) for f in (H.FILE, H.DAYS)]
        # a record made under another rule: every Score a third of a point higher
        lines = [(l.day, k, None if l.score is None else l.score + 0.33, l.moved) for k, ls in H.read(self.out).items() for l in ls]
        H.write(self.out, lines, H.read_days(self.out))
        self.r.commit('2026-10-03 08:00', [LINKED, FOUND, BENEATH, OBJECTION, PREDICTED, HAPPENED, AGAINST], e1='rct', w1='record')
        done = self.update('2026-10-04')
        self.assertEqual((done['days'], done['again']), (['2026-10-03'], True))
        text = H.open_text(os.path.join(self.out, H.FILE))
        self.assertEqual([l for l in text.split('\n') if not l.startswith('2026-10-03')], real[0].split('\n'), 'a day before the change still carries the old rule\'s Score')

    def test_a_day_the_code_cannot_read_is_said_and_left_out(self):
        self.r.commit('2026-09-01 08:00', [FOR])
        good = H.open_text(os.path.join(self.r.content, 'pages.csv'))
        with open(os.path.join(self.r.content, 'pages.csv'), 'w', encoding='utf-8') as fh: fh.write('nothing,a,table\nhas,these,columns\n')
        self.r.git('commit', '-q', '-am', 'broken', at='2026-09-02 08:00 +0000')
        with open(os.path.join(self.r.content, 'pages.csv'), 'w', encoding='utf-8') as fh: fh.write(good)
        self.r.commit('2026-09-03 08:00', [FOR, FOUND], e1='rct')
        said = io.StringIO()
        with contextlib.redirect_stdout(said): done = self.update('2026-10-01')
        self.assertEqual(done['days'], ['2026-09-01', '2026-09-03'])
        self.assertRegex(said.getvalue(), r'^::warning::The tables of 2026-09-02 cannot be read')
        self.assertEqual([(m.what, m.entry) for m in H.read(self.out)['b'][-1].moved], [('added', 'e1')], 'the change falls on the next day that can be read')
        self.assertIsNone(self.update('2026-10-01'), 'a day left out is tried again every night')

    def test_when_no_day_can_be_read_the_record_stays_as_it_is(self):
        self.r.commit('2026-09-01 08:00', [FOR]); self.update('2026-10-01')
        before = H.open_text(os.path.join(self.out, H.FILE)); real = H.measure
        def broken(content): raise ValueError('no such column')
        H.measure = broken
        try:
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(RuntimeError, 'left as it is'): self.update('2026-10-01')
        finally: H.measure = real
        self.assertEqual(H.open_text(os.path.join(self.out, H.FILE)), before)

    def test_what_is_waiting_is_counted_from_the_repository_alone(self):
        a_season(self.r)
        def waiting(today, *more):
            out = io.StringIO()
            with contextlib.redirect_stdout(out): self.assertEqual(H.main(['--waiting', '--content', self.r.content, '--repo', self.r.root, '--today', today]), 0)
            return int(out.getvalue())
        self.assertGreater(waiting('2026-10-03'), 0)
        self.update('2026-10-03', self.r.content); self.r.git('add', '-A'); self.r.git('commit', '-q', '-m', 'record', at='2026-10-03 06:00 +0000')
        self.assertEqual(waiting('2026-10-04'), 0, 'a night with nothing new installs and loads the tables')
        # the site's code changed, so the rule may have: one day is worked out to see
        with open(os.path.join(self.r.root, 'tools', 'static-site', 'tally.py'), 'w', encoding='utf-8') as fh: fh.write('WEIGHT = 2\n')
        self.r.git('add', '-A'); self.r.git('commit', '-q', '-m', 'rule', at='2026-10-03 07:00 +0000')
        self.assertEqual(waiting('2026-10-04'), 1)
        with open(os.path.join(HERE, 'history.py'), encoding='utf-8') as fh: src = fh.read()
        self.assertNotRegex(src, r'(?m)^(?:import|from)\s+(?:render_site|intake|openpyxl|ise_tables)\b', 'history.py loads the tables before it knows anything is waiting')

    def test_the_job_commits_only_the_record_and_starts_the_publish(self):
        a_season(self.r); log = []
        def run(args, cwd=None): log.append(list(args)); return 0, ''
        done = H.record(self.r.content, self.r.repo(), '2026-10-03', run=run, root=self.r.root)
        self.assertEqual(len(done['days']), 6)
        self.assertEqual([x for a in log if a[:2] == ['git', 'add'] for x in a[2:] if x != '--'], [os.path.join(self.r.content, f) for f in (H.FILE, H.DAYS)])
        self.assertEqual([a[3] for a in log if a[:2] == ['git', 'commit']], ['Add 2026-09-01, 2026-09-03, 2026-09-05 and 3 more days to the Score history'])
        self.assertIn(['gh', 'workflow', 'run', 'pages.yml', '--ref', 'master'], log)
        again = len(log)
        self.assertIsNone(H.record(self.r.content, self.r.repo(), '2026-10-03', run=run, root=self.r.root))
        self.assertEqual(len(log), again, 'with nothing to add the job still ran a command')


class TestALineSaysWhatDidMost(unittest.TestCase):

    def state(self, *entries, open=1.0, tilt=0.0, by=None):
        """A page whose entries are (key, side, truth, argument score, linkage)."""
        lines = {(k, side, ''): ((t + a) * l, t, a, l, 1.0, 1.0, 0.0) for k, side, t, a, l in entries}
        s = H.State('belief', 0.0, open, tilt, by, lines)
        return s._replace(score=sum(H.worth(k[1], e, s) for k, e in lines.items()))

    def told(self, a, b): return H.told(a, b, H.shown(a.score), H.shown(b.score))

    def test_the_parts_that_moved_it_the_way_it_went_come_first(self):
        """Named by size alone, a day a Score rose once listed three entries that had pushed it down."""
        a = self.state()
        b = self.state(*[(f'n{i}', 'against', 0.5, 0.4, 1.0) for i in range(3)], *[(f'y{i}', 'for', 0.5, 0.1, 1.0) for i in range(6)])
        m = self.told(a, b)
        self.assertGreater(b.score, a.score)
        self.assertEqual([(x.side, x.amount) for x in m[:3]], [('for', 0.6), ('for', 0.6), ('against', -0.9)])
        self.assertEqual((m[3].what, m[3].others), ('others', 6)); self.assertAlmostEqual(sum(x.amount for x in m), H.shown(b.score))

    def test_four_parts_are_all_named_and_none_is_called_an_other(self):
        b = self.state(*[(f'y{i}', 'for', 0.5, i / 10, 1.0) for i in range(4)])
        m = self.told(self.state(), b)
        self.assertEqual([x.entry for x in m], ['y3', 'y2', 'y1', 'y0'])

    def test_a_claim_moved_to_the_other_side_is_taken_off_one_and_filed_on_the_other(self):
        m = self.told(self.state(('k', 'for', 0.5, 0.0, 1.0)), self.state(('k', 'against', 0.5, 0.0, 1.0)))
        self.assertEqual(sorted((x.what, x.side, x.amount) for x in m), [('added', 'against', -0.5), ('removed', 'for', -0.5)])

    def test_amounts_are_whole_hundredths_that_add_up(self):
        for amounts, total in (([0.333, 0.333, 0.334], 100), ([0.005, 0.005], 1), ([-0.004, 0.009], 1), ([2.4999], 250), ([-0.335, -0.335], -67), ([0.001] * 7, 1)):
            got = H.hundredths(amounts, total)
            self.assertEqual(sum(got), total, amounts)
            for g, x in zip(got, amounts): self.assertLessEqual(abs(g - 100 * x), 1.0 + 1e-9, amounts)

    def test_the_factor_named_is_the_one_that_did_most(self):
        a, b = (0.5, 0.5, 0.0, 1.0, 1.0, 1.0, 0.0), (0.7, 0.6, 0.8, 0.5, 1.0, 1.0, 0.0)
        self.assertEqual(H.factor(a, b), ('argument_score', 0.0, 0.8), 'it rose, and the linkage pulled the other way')
        self.assertEqual(H.factor(b, a), ('argument_score', 0.8, 0.0))
        self.assertEqual(H.factor((0.5, 0.5, 0.0, 1.0, 1.0, 1.0, 0.0), (0.95, 0.5, 0.0, 1.0, 1.0, 1.0, 0.9)), ('strength', 0.0, 0.9))

    def test_a_cell_reads_back_as_it_was_written(self):
        ps = [H.Part(0.42, 'argument_score', 'a-key', 'for', 0.25, 1.65), H.Part(-0.5, 'added', None, 'against'), H.Part(-6.67, 'result', 'p'),
              H.Part(0.02, 'others', others=9)]
        self.assertEqual(H.cell(ps), '+0.42 argument_score for a-key 0.25 1.65; -0.50 added against -; -6.67 result - p; +0.02 others 9')
        self.assertEqual(H.parts(H.cell(ps)), ps); self.assertEqual(H.parts(''), [])


class TestThePageShowsHowItsScoreMoved(unittest.TestCase):
    """The section, the drawing, the page's data file and the files a game reads, on the made-up season."""

    @classmethod
    def setUpClass(cls):
        cls.r = Repository(); a_season(cls.r)
        H.update(cls.r.content, cls.r.repo(), '2026-10-05')
        cls.out = tempfile.mkdtemp(prefix='history-site-')
        with contextlib.redirect_stdout(io.StringIO()): RS.build(cls.r.content, cls.out)
        cls.rec = H.read(cls.r.content)

    @classmethod
    def tearDownClass(cls): cls.r.close(); shutil.rmtree(cls.out, ignore_errors=True)

    def read(self, *path):
        with open(os.path.join(self.out, *path), encoding='utf-8') as fh: return fh.read()

    def section(self, key):
        m = re.search(r'<section\b[^>]*id="history".*?</section>', self.read('p', key + '.html'), re.S)
        return m.group(0) if m else None

    def test_the_table_has_a_line_for_each_day_latest_first(self):
        s = self.section('b'); lines = self.rec['b']
        self.assertIn('<h2', s); self.assertRegex(s, r'<h2[^>]*><span>Score History</span>')
        self.assertEqual(re.findall(r'<th\b[^>]*>([^<]*)</th>', s), ['When', 'Score', 'Change', 'What moved it'])
        rows = re.findall(r'<tr\b[^>]*><td>(\d{4}-\d\d-\d\d)</td><td class="sc">([^<]*)</td><td>([^<]*)</td><td class="u">(.*?)</td></tr>', s, re.S)
        self.assertEqual([(d, sc, ch) for d, sc, ch, _ in rows], [(l.day, RS.sf(l.score), RS.sf(l.change)) for l in reversed(lines)])
        self.assertEqual(rows[-1][3], 'First recorded')
        self.assertRegex(s, r'Latest 5 of \d+ shown\. Show all')
        words = re.sub(r'<[^>]+>', ' ', s)
        for said in ('filed for it', 'for it: Linkage 1.00 to 0.50', 'was against it, no longer listed', 'what happened was recorded', 'for it: Argument score 0.00 to'):
            self.assertIn(said, words)
        self.assertIn(f'<a href="r1.html">{WORDS["r1"][:-1]}</a>', s)

    def test_the_caption_is_one_short_line_that_links_the_guide(self):
        s = self.section('b')
        self.assertIn('Recorded through 2026-10-02, in UTC days.', s); self.assertIn('href="../reading.html#history"', s)
        self.assertIn('id="history"', self.read('reading.html'))
        self.assertIn('<a href="#history">Score History</a>', self.read('p', 'b.html'), 'the panel the Score opens does not lead to its record')

    def test_the_drawing_says_in_words_what_it_draws_and_keeps_zero_in_sight(self):
        s = self.section('b'); lines = self.rec['b']; vals = [l.score for l in lines]
        self.assertIn(f'aria-label="Score by day: 0 on 2026-09-01, {vals[-1]:+.2f} on 2026-10-02; highest {max(vals):+.2f}, lowest 0"', s)
        path = re.search(r'<path d="M0 [^"]*H100"/>', s); self.assertIsNotNone(path)
        self.assertEqual(path.group(0).count('V'), len(lines) - 1)
        self.assertRegex(s, r'<path class="z" d="M0 100H100"/>', 'a Score that has never been below zero stands on the line at 0')
        self.assertIn('<p><span>2026-09-01</span><span>2026-10-02</span></p>', s)

    def test_a_page_whose_score_never_moved_has_no_part_for_it(self):
        self.assertIsNone(self.section('x1')); self.assertNotIn('#history', self.read('p', 'x1.html'))
        self.assertIsNotNone(self.section('r1'))
        self.assertNotIn('id="history"', self.read('p', 'lk.html'), 'only a belief or claim page has a Score that ranges')

    def test_the_part_sits_after_where_the_page_is_used(self):
        h = self.read('p', 'r1.html')
        self.assertLess(h.index('Where This Page Is Used'), h.index('id="history"'))

    def test_the_pages_data_and_the_games_file_carry_the_record(self):
        d = json.loads(self.read('p', 'b.json'))['score_history']
        self.assertEqual([(x['day'], x['score'], x['change']) for x in d], [(l.day, l.score, l.change) for l in self.rec['b']])
        self.assertEqual(d[3]['moved'], [{'amount': d[3]['change'], 'what': 'linkage', 'entry': 'r1', 'side': 'for', 'from': 1.0, 'to': 0.5}])
        self.assertEqual(json.loads(self.read('p', 'x1.json'))['score_history'], [])
        self.assertNotIn('score_history', json.loads(self.read('p', 'lk.json')))
        g = json.loads(self.read('api', 'v1', 'history.json'))
        self.assertEqual((g['first_day'], g['last_day']), ('2026-09-01', '2026-10-02'))
        self.assertEqual({b['key']: [(x['day'], x['score']) for x in b['scores']] for b in g['beliefs']}, {'b': [(l.day, l.score) for l in self.rec['b']]})
        now = {b['key']: b['score'] for b in json.loads(self.read('api', 'v1', 'beliefs.json'))['beliefs']}
        self.assertEqual(now['b'], g['beliefs'][0]['scores'][-1]['score'], 'the last Score recorded is not the one the site shows for the same tables')
        for f in (H.FILE, H.DAYS): self.assertEqual(self.read('data', f), H.open_text(os.path.join(self.r.content, f)))

    def test_no_number_on_a_page_changes_when_the_record_is_there(self):
        """The record is shown and never scored: the same tables without it build the same pages, the part itself aside."""
        bare, out = tempfile.mkdtemp(prefix='history-bare-'), tempfile.mkdtemp(prefix='history-bare-site-')
        try:
            shutil.copytree(self.r.content, bare, dirs_exist_ok=True)
            for f in (H.FILE, H.DAYS): os.remove(os.path.join(bare, f))
            with contextlib.redirect_stdout(io.StringIO()): RS.build(bare, out)
            seen = 0
            for name in sorted(os.listdir(os.path.join(self.out, 'p'))):
                if not name.endswith('.json'): continue
                with open(os.path.join(out, 'p', name), encoding='utf-8') as fh: a = json.load(fh)
                b = json.loads(self.read('p', name))
                for d in (a, b): d.pop('score_history', None); d.pop('cite', None)
                self.assertEqual(a, b, name); seen += 1
            self.assertGreater(seen, 6)
            with open(os.path.join(out, 'p', 'b.html'), encoding='utf-8') as fh: self.assertNotIn('id="history"', fh.read())
            with open(os.path.join(out, 'api', 'v1', 'history.json'), encoding='utf-8') as fh: g = json.load(fh)
            self.assertEqual((g['first_day'], g['last_day'], g['beliefs'][0]['scores']), (None, None, []))
        finally:
            for d in (bare, out): shutil.rmtree(d, ignore_errors=True)


class TestTheScoreABetIsHeldToComesFromItsOwnDay(unittest.TestCase):
    """marks.py reads the tables as they stood at the end of the day, so a job that runs hours late writes the same number."""

    def setUp(self):
        import marks
        self.MARKS, self.r = marks, Repository()

    def tearDown(self): self.r.close()

    def test_what_is_filed_after_the_day_is_over_is_not_in_it(self):
        said = []
        for at, rows in (('2026-09-01 08:00', [FOR]), ('2026-09-30 23:50', [FOR, AGAINST, FOUND]),
                         ('2026-10-01 01:00', [FOR, AGAINST, FOUND, ('b', 'argument', 'agree', 'r3')])):
            self.r.commit(at, rows, e1='rct')
            c = RS.Corpus(self.r.content, 'x'); said.append(RS.score_value(c, c.tabs['b']))
        self.assertEqual(len(set(said)), 3, 'the three versions have to read differently for this to show anything')
        score_of = self.MARKS.scores(self.r.root)
        self.assertEqual(score_of('b', '2026-09-30'), said[1], 'a reason filed an hour after the day ended is in the Score written down for it')
        self.assertEqual(score_of('b', '2026-10-01'), said[2])
        self.assertEqual(score_of('b', '2026-09-15'), said[0], 'a day nothing was filed on holds the Score of the day before')
        self.assertIsNone(score_of('no-such-page', '2026-09-30')); self.assertIsNone(score_of('r3', '2026-09-30'), 'a page filed later was not there that day')

    def test_a_page_with_no_score_of_this_kind_is_recorded_as_gone(self):
        self.r.commit('2026-09-01 08:00', [LINKED, OBJECTION])
        score_of = self.MARKS.scores(self.r.root)
        self.assertIsNone(score_of('lk', '2026-09-01')); self.assertEqual(score_of('r1', '2026-09-01'), 0.0)

    def test_the_number_written_down_is_the_one_the_page_showed(self):
        """-0.325 kept to six places reads -0.33 where the page had shown -0.32, and a hundredth can decide a bet."""
        d = tempfile.mkdtemp(prefix='marks-')
        try:
            MK.write(d, [dict(key='a', login='u1', kind='score', side='agree', amount=5.0, price=None, issue=1, date='2026-09-02', due='2026-10-31', line=0.0, rows=3)])
            for v in (-0.32499999999999996, 0.42500000000000004, 2.0549999):
                if os.path.exists(MK.marks_path(d)): os.remove(MK.marks_path(d))
                self.MARKS.take(d, datetime.date(2026, 11, 1), lambda key, due: v)
                self.assertEqual(f'{MK.read_marks(d)[("a", "2026-10-31")]:+.2f}', RS.sf(v))
        finally: shutil.rmtree(d, ignore_errors=True)


class TestTheRecordOnTheSite(unittest.TestCase):
    """The record as it is checked in. It is worked out at night from what was merged, so nothing here compares it with
    the tables as they stand: a pull request that moves a Score, or changes the rule, must not have to touch it."""

    @classmethod
    def setUpClass(cls): cls.content = os.path.join(HERE, 'content'); cls.rec, cls.days = H.read(cls.content), H.read_days(cls.content)

    def test_it_goes_back_to_the_first_day_of_the_tables(self):
        self.assertEqual(self.days[0][0], '2026-09-19'); self.assertGreaterEqual(len(self.days), 20)
        names, held = [d[0] for d in self.days], [d[2] for d in self.days]
        self.assertEqual(names, sorted(set(names)))
        for _, commit, _ in self.days: self.assertRegex(commit, r'^[0-9a-f]{40}$')
        # entries are only ever appended, so a day never holds fewer than the day before it
        self.assertEqual(held, sorted(held)); self.assertGreater(held[0], 0)

    def test_every_line_holds_together(self):
        names, seen = {d[0] for d in self.days}, 0
        for key, lines in self.rec.items():
            self.assertEqual([l.day for l in lines], sorted({l.day for l in lines}), key)
            held = 0.0
            for l in lines:
                self.assertIn(l.day, names, key)
                if l.moved:
                    seen += 1
                    self.assertAlmostEqual(sum(m.amount for m in l.moved), l.change, places=6, msg=f'{key} on {l.day}')
                    self.assertAlmostEqual(held + l.change, l.score, places=6, msg=f'{key} on {l.day}')
                    self.assertLessEqual(len(l.moved), H.NAMED + 1, f'{key} on {l.day} names more entries than fit')
                    for m in l.moved: self.assertIn(m.what, {*H.FACTORS, 'added', 'removed', 'result', 'result_changed', 'others'})
                held = l.score or 0.0
        self.assertGreater(seen, 1000)

    def test_no_score_reads_it(self):
        for name in ('score_reference', 'evidence', 'confidence', 'tally', 'sensitivity', 'reasonrank', 'similarity', 'integrity', 'conformance',
                     'views', 'predictions', 'ise_tables', 'outcome', 'score_rules', 'engagement', 'market', 'exchanges', 'claim_types',
                     'standalone', 'fallacy', 'publish', 'personal', 'wars', 'site_api'):
            with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: src = fh.read()
            used = {a.name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom)}
            self.assertNotIn('history', used, f'{name}.py imports the record of past Scores')
            self.assertNotRegex(src, r'history(?:_days)?\.csv|\.history\b', f'{name}.py reads the record of past Scores')

    def test_the_nightly_job_has_every_version_to_read_and_counts_before_it_installs(self):
        with open(os.path.join(HERE, '..', '..', '.github', 'workflows', 'marks.yml'), encoding='utf-8') as fh: wf = fh.read()
        for need in ('fetch-depth: 0', 'filter: blob:none', 'history.py --waiting', 'history.py --record', 'contents: write', 'actions: write'): self.assertIn(need, wf)
        self.assertLess(wf.index('history.py --waiting'), wf.index('pip install')); self.assertLess(wf.index('pip install'), wf.index('history.py --record'))


if __name__ == '__main__':
    unittest.main()
