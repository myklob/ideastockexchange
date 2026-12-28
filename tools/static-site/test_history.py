"""The record of every page's Score day by day (history.py): worked out from the versions a repository holds, split into
what moved it, and shown on the page, in its data file and in the file a game reads. The repositories here are made up,
a few pages each, with commits dated by the test."""
import ast, collections, contextlib, datetime, io, json, os, re, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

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
             w1='The 2031 survey found planted blocks three degrees cooler.', p2='Paved blocks will read hotter by 2031.',
             w2='A local paper reported paved blocks two degrees hotter in 2031.', g1='Trees raise the price of the houses near them.')


# No commit a test makes is signed: on a machine that signs every commit, signing took most of the time these tests need.
_N = int(os.environ.get('GIT_CONFIG_COUNT') or 0)
os.environ.update({'GIT_CONFIG_COUNT': str(_N + 1), f'GIT_CONFIG_KEY_{_N}': 'commit.gpgsign', f'GIT_CONFIG_VALUE_{_N}': 'false'})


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
        return self.put(at)

    def put(self, at, message='tables'):
        self.git('add', '-A'); self.git('commit', '-q', '--allow-empty', '-m', message, at=at + ' +0000')
        return self.git('rev-parse', 'HEAD')

    def broken(self, at):
        """A version whose tables nobody can read, with the tables on disk put back afterwards."""
        path = os.path.join(self.content, 'pages.csv')
        with open(path, encoding='utf-8') as fh: good = fh.read()
        with open(path, 'w', encoding='utf-8') as fh: fh.write(f'nothing,a,table\nhas,these,columns\n{at},,\n')
        made = self.put(at, 'broken')
        with open(path, 'w', encoding='utf-8') as fh: fh.write(good)
        return made

    def repo(self): return H.Repo(self.root)
    def close(self): shutil.rmtree(self.root, ignore_errors=True)


def counted_here(case):
    """The job asks the code of a version for its Scores, and the repositories made up here hold none: for the length of a test the tables
    are counted by the code the tests stand beside. test_recount.TestTheCodeOfAVersion has the real thing."""
    def ask(repo, code, content, into, pools=None):
        try: return H.scores(content) if pools is None else H.posted(content, pools)
        except Exception as e: return f'{type(e).__name__}: {e}'
    p = mock.patch.object(H.Repo, 'ask', ask); p.start(); case.addCleanup(p.stop)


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
            c = RS.Corpus(self.r.repo().tables([v for v in self.r.repo().versions('2027-01-01') if v[0] <= day][-1][1][0], d), 'x')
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
        self.assertEqual([(m.what, m.entry, m.side, m.figures) for m in argued], [('changed', 'r1', 'for', (('argument_score', 0.0, 0.25),))], 'a reason filed beneath r1 raises r1')
        linked = b['2026-09-06'].moved
        self.assertEqual([(m.what, m.entry, m.figures) for m in linked], [('changed', 'r1', (('linkage', 1.0, 0.5),))], 'one unanswered objection halves a linkage')
        self.assertLess(linked[0].amount, 0)
        gone = {m.what: m for m in b['2026-09-08'].moved}
        self.assertEqual((gone['removed'].entry, gone['removed'].side), ('r2', 'against')); self.assertGreater(gone['removed'].amount, 0, 'a reason against it taken off raises the Score')
        self.assertEqual((gone['added'].entry, gone['added'].side), ('p1', 'for'))
        self.assertEqual([(m.what, m.entry, m.side, m.figures) for m in b['2026-10-02'].moved], [('result', 'p1', 'for', (('settled', 0.0, 0.9),))],
                         'a recorded result is one part, the prediction\'s own line with it')

    def test_a_result_that_settles_less_than_it_did_is_said_so(self):
        r = self.r
        with_link = PREDICTED[:4] + (dict(PREDICTED[4], link='lk'),)
        r.commit('2026-10-01 08:00', [FOR, FOUND, with_link], e1='rct')
        r.commit('2026-10-02 08:00', [FOR, FOUND, with_link, HAPPENED], e1='rct', w1='record')
        r.commit('2026-10-03 08:00', [FOR, FOUND, with_link, HAPPENED, OBJECTION], e1='rct', w1='record')
        self.update('2026-10-04')
        b = {l.day: l for l in H.read(self.out)['b']}
        self.assertEqual([(m.what, m.figures) for m in b['2026-10-02'].moved], [('result', (('settled', 0.0, 0.9),))]); self.assertGreater(b['2026-10-02'].change, 0)
        self.assertEqual([(m.what, m.entry, m.figures) for m in b['2026-10-03'].moved], [('result', 'p1', (('settled', 0.9, 0.45),))])
        self.assertLess(b['2026-10-03'].change, 0, 'an objection to the prediction\'s bearing takes back part of what its result settled')

    def test_the_result_named_is_the_one_the_scores_own_working_names(self):
        """Two predictions of one belief came true, one by an official record and one by a news report. The page's Score names
        the one that settles most, and so does its history."""
        second = ('b', 'prediction', 'agree', 'p2', dict(deadline='2026-10-01; the city heat survey'))
        report = ('p2', 'evidence', 'agree', 'w2', dict(source='The Leaf, 2031', extra='tag: test.came-true'))
        for strong, weak, sources in (('p1', 'p2', dict(w1='record', w2='news')), ('p2', 'p1', dict(w1='news', w2='record'))):
            self.r.commit('2026-10-01 08:00', [FOR, PREDICTED, second]); self.r.commit('2026-10-02 08:00', [FOR, PREDICTED, second, HAPPENED, report], **sources)
            with tempfile.TemporaryDirectory() as out:
                H.update(out, self.r.repo(), '2026-10-05')
                (part,) = [m for m in H.read(out)['b'][-1].moved if m.what == 'result']
            c = RS.Corpus(self.r.content, 'x'); oc = c.stats(c.tabs['b'])['outcome']
            settles = {c.key[r['page']]: r['settles'] for r in oc['rows']}
            self.assertGreater(settles[strong], settles[weak]); self.assertGreater(settles[weak], 0)
            self.assertEqual(part.entry, strong)
            self.assertIn(WORDS[strong][:-1], RS.outcome_step(RS.Html(c), c, c.tabs['b']))
            self.r.close(); self.r = Repository()

    def test_an_entry_with_no_page_of_its_own_is_followed_when_it_is_reworded_and_when_it_is_given_a_page(self):
        """Sixty lines once said an entry was no longer listed and another was filed, where one had been reworded or given a page."""
        def said(words, **more): return ('b', 'argument', 'agree', None, dict(text=words, **more))
        self.r.commit('2026-09-01 08:00', [FOR, said('Trees are nice.'), said('Trees hum in the wind.'), AGAINST])
        self.r.commit('2026-09-02 08:00', [FOR, said('Trees make a street pleasant to walk down.'), said('Trees hum in the wind.'), AGAINST])
        self.r.commit('2026-09-03 08:00', [FOR, ('b', 'argument', 'agree', 'g1'), said('Trees hum in the wind.'), AGAINST])
        self.r.commit('2026-09-04 08:00', [FOR, ('b', 'argument', 'agree', 'g1'), ('b', 'argument', 'agree', 'r3'), AGAINST, ('r3', 'argument', 'agree', 'x1')])
        self.r.commit('2026-09-05 08:00', [FOR, ('b', 'argument', 'agree', 'g1'), AGAINST])
        self.update('2026-10-01')
        self.assertEqual([(l.day, [(m.what, m.entry, m.figures) for m in l.moved]) for l in H.read(self.out)['b']],
                         [('2026-09-01', []), ('2026-09-04', [('changed', 'r3', (('argument_score', 0.0, 0.25),))]), ('2026-09-05', [('removed', 'r3', ())])],
                         'rewording an entry, or giving it a page, moves no Score, so it has no line; what moved it since is said of its page')

    def test_two_entries_that_read_alike_are_two_entries(self):
        """Two findings filed with only a source once kept a whole day from being read."""
        def survey(year): return ('b', 'evidence', 'agree', None, dict(source=f'City survey, {year}'))
        same = ('b', 'argument', 'disagree', None, dict(text='Trees cost money.'))
        self.r.commit('2026-09-01 08:00', [FOR, survey(2019), same, same]); self.r.commit('2026-09-02 08:00', [FOR, survey(2019), same, same, survey(2020), survey(2021)])
        self.assertEqual(self.update('2026-10-01')['days'], ['2026-09-01', '2026-09-02'])
        self.assertEqual([(m.what, m.entry, m.side) for m in H.read(self.out)['b'][-1].moved], [('added', None, 'for')] * 2)
        # one more reason on their side leaves every finding in its place among the findings
        self.r.commit('2026-09-03 08:00', [FOR, BENEATH, survey(2019), same, same, survey(2020), survey(2021), ('b', 'argument', 'agree', 'g1')]); self.update('2026-10-02')
        self.assertEqual([(m.what, m.entry) for m in H.read(self.out)['b'][-1].moved], [('added', 'g1'), ('changed', 'r1')])

    def test_a_claim_listed_twice_on_a_side_counts_once(self):
        # as a finding, which weighs more for its strength, and as a prediction, which is read after it
        found, forecast = ('b', 'evidence', 'agree', 'r1', dict(source='City survey, 2020')), ('b', 'prediction', 'agree', 'r1', dict(deadline='2030-01-01'))
        self.r.commit('2026-09-01 08:00', [AGAINST], r1='rct'); self.r.commit('2026-09-02 08:00', [AGAINST, found, forecast], r1='rct')
        self.r.commit('2026-09-03 08:00', [AGAINST, found], r1='rct')
        self.assertEqual(self.update('2026-10-01')['days'], ['2026-09-01', '2026-09-02', '2026-09-03'])
        self.assertEqual([(l.day, [(m.what, m.entry) for m in l.moved]) for l in H.read(self.out)['b']], [('2026-09-01', []), ('2026-09-02', [('added', 'r1')])])
        c = RS.Corpus(self.r.content, 'x'); self.assertGreater(RS.entries_json(c, c.tabs['b'])[1]['strength'], 0, 'both listings weigh the same, so this shows nothing')
        # a second listing changed to another claim leaves the entry after it in its place
        said = ('b', 'argument', 'agree', None, dict(text='Trees hum in the wind.'))
        self.r.commit('2026-09-04 08:00', [AGAINST, found, FOR, FOR, said], r1='rct'); self.r.commit('2026-09-05 08:00', [AGAINST, found, FOR, ('b', 'argument', 'agree', 'r3'), said], r1='rct')
        self.update('2026-10-02')
        self.assertEqual([(m.what, m.entry) for m in H.read(self.out)['b'][-1].moved], [('added', 'r3')])

    def test_entries_that_do_not_add_up_to_the_score_are_refused(self):
        """A new kind of entry, or a new factor on a line, has to reach the page's own list, or a line would explain a change wrongly."""
        self.r.commit('2026-09-01 08:00', [FOR, AGAINST, FOUND], e1='rct')
        real = RS.entries_json
        RS.entries_json = lambda c, pid: real(c, pid)[1:]
        try:
            with self.assertRaisesRegex(ValueError, r'^b: its Score is not the sum of its entries, by \+0\.250000'): H.measure(self.r.content)
        finally: RS.entries_json = real
        self.assertEqual(len(H.measure(self.r.content).pages['b'].entries), 3)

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

    def test_a_line_changes_only_when_the_number_on_the_page_does(self):
        state = lambda v: {'k': H.State('belief', v, 1.0, 0.0, None, {('e', 'for', None): H.Entry(v, (v, 0.0, 1.0, 1.0, 1.0, 0.0), ('reasons', 0))})}
        last = {'k': 1.0}
        self.assertEqual(H.lines_of('d2', state(1.0), state(1.004), last), [], 'a Score that moved by less than the page shows has a line')
        self.assertEqual([(l[2], sum(m.amount for m in l[3])) for l in H.lines_of('d3', state(1.004), state(1.006), last)], [(1.01, 0.01)])

    def test_the_day_that_is_not_over_is_left_out(self):
        self.r.commit('2026-09-01 09:00', [FOR]); self.r.commit('2026-09-02 09:00', [FOR, AGAINST])
        self.assertEqual(self.update('2026-09-02')['days'], ['2026-09-01'])
        self.assertEqual(H.on(H.read(self.out)['b'], '2026-09-02'), H.on(H.read(self.out)['b'], '2026-09-01'))
        self.assertEqual(self.update('2026-09-03')['days'], ['2026-09-02'])

    def test_a_day_is_the_utc_day_and_a_version_dated_before_the_one_it_follows_counts_after_it(self):
        self.r.git('commit', '-q', '--allow-empty', '-m', 'before any table', at='2026-08-01 09:00 +0000')
        first = self.r.commit('2026-09-02 01:00', [FOR])
        r = self.r.repo()
        self.assertEqual(r.versions('2026-09-03'), [('2026-09-02', [first])])
        # written at 23:30 in a zone an hour behind: past midnight in UTC, so the day after
        IT.write_csv([dict(key='b', kind='belief', text=WORDS['b'], topic='t')], [], self.r.content, topics=TOPICS)
        self.r.git('add', '-A'); self.r.git('commit', '-q', '-m', 'late', at='2026-09-04 23:30 -0100')
        late = self.r.git('rev-parse', 'HEAD')
        self.assertEqual(r.versions('2026-10-01'), [('2026-09-02', [first]), ('2026-09-05', [late])])
        old = self.r.commit('2026-09-03 08:00', [FOR, AGAINST])
        self.assertEqual(r.versions('2026-10-01'), [('2026-09-02', [first]), ('2026-09-05', [old, late])], 'a version put on the branch after another cannot belong to an earlier day')

    def test_work_counts_from_the_day_it_was_merged(self):
        first = self.r.commit('2026-09-01 08:00', [FOR])
        self.r.git('checkout', '-q', '-b', 'side'); self.r.commit('2026-09-02 08:00', [FOR, AGAINST])
        self.r.git('checkout', '-q', 'master'); self.r.git('merge', '-q', '--no-ff', '-m', 'merge', 'side', at='2026-09-04 08:00 +0000')
        merged = self.r.git('rev-parse', 'HEAD')
        self.assertEqual(self.r.repo().versions('2026-10-01'), [('2026-09-01', [first]), ('2026-09-04', [merged])])

    def test_the_day_is_the_one_a_version_was_put_on_the_branch_and_not_the_one_it_was_written(self):
        IT.write_csv([dict(key='b', kind='belief', text=WORDS['b'], topic='t')], [], self.r.content, topics=TOPICS)
        self.r.git('add', '-A')
        env = dict(os.environ, GIT_AUTHOR_DATE='2026-09-01 08:00 +0000', GIT_COMMITTER_DATE='2026-09-03 08:00 +0000')
        subprocess.run(['git', '-C', self.r.root, 'commit', '-q', '-m', 'written on the 1st'], check=True, env=env)
        self.assertEqual([day for day, _ in self.r.repo().versions('2026-10-01')], ['2026-09-03'])

    def test_a_version_dated_in_the_future_counts_from_the_one_after_it(self):
        """A machine with a wrong clock put it there. Counted from its own date it would hold back every version after it until that
        day came, and a bet or a war would settle for good on the tables from before it."""
        counted_here(self); first = self.r.commit('2026-09-01 08:00', [FOR]); wrong = self.r.commit('2099-06-01 08:00', [FOR, AGAINST])
        self.assertEqual(self.r.repo().versions('2026-10-01'), [('2026-09-01', [first])], 'nothing has followed it, so it counts from today')
        right = self.r.commit('2026-09-10 08:00', [FOR, AGAINST, FOUND], e1='rct')
        self.assertEqual(self.r.repo().versions('2026-10-01'), [('2026-09-01', [first]), ('2026-09-10', [right, wrong])])
        self.assertEqual(self.r.repo().count(*H.ended_with(self.r.repo(), '2026-09-30'))['b'], H.shown(H.measure(self.r.content).pages['b'].score))

    def test_a_day_on_which_only_entries_changed_is_a_day(self):
        self.r.commit('2026-09-01 08:00', [FOR, BENEATH]); pages = H.open_text(os.path.join(self.r.content, 'pages.csv'))
        self.r.commit('2026-09-02 08:00', [FOR, BENEATH, ('b', 'argument', 'agree', 'x1')])
        self.assertEqual(H.open_text(os.path.join(self.r.content, 'pages.csv')), pages, 'a page was added too, so this shows nothing')
        self.assertEqual(self.update('2026-10-01')['days'], ['2026-09-01', '2026-09-02'])

    def test_the_first_days_are_read_from_the_workbook_and_the_later_ones_never(self):
        """The tables were a workbook for two months before they were files, and the workbook has been kept in step since."""
        def workbook():
            tables = [(IT.PAGE_COLS, 'pages'), (IT.EDGE_COLS, 'edges'), (IT.TOPIC_COLS, 'topics')]
            wb = openpyxl.Workbook(); wb.remove(wb.active)
            for cols, name in tables:
                ws = wb.create_sheet(name); ws.append(list(cols))
                with open(os.path.join(self.r.content, name + '.csv'), newline='', encoding='utf-8') as fh:
                    for row in csv.DictReader(fh): ws.append([row.get(k) or None for k in cols])
            wb.save(os.path.join(self.r.root, *H.WORKBOOK.split('/')))
        import csv, openpyxl
        # the tables once, for a workbook that holds them and the Score they come to; then a repository that begins with it alone
        self.r.commit('2026-09-09 08:00', [FOR, FOUND], e1='rct'); workbook(); shown = self.shown_on('2026-09-09')
        with open(os.path.join(self.r.root, *H.WORKBOOK.split('/')), 'rb') as fh: book = fh.read()
        self.r.close(); self.r = Repository(); shutil.rmtree(self.r.content)
        def save(data):
            with open(os.path.join(self.r.root, *H.WORKBOOK.split('/')), 'wb') as fh: fh.write(data)
        save(book); first = self.r.put('2026-09-01 08:00')
        os.makedirs(self.r.content); again = self.r.commit('2026-09-03 08:00', [FOR, FOUND, AGAINST], e1='rct')
        save(book + b'saved again'); self.r.put('2026-09-05 08:00')
        self.assertEqual(self.r.repo().versions('2026-10-01'), [('2026-09-01', [first]), ('2026-09-03', [again])], 'a workbook saved again after the tables were files is no new version of them')
        self.update('2026-10-01'); rec = H.read(self.out)
        self.assertEqual(RS.sf(H.on(rec['b'], '2026-09-02')), shown['b']); self.assertNotEqual(shown['b'], '+0.00')
        self.assertEqual([m.entry for m in rec['b'][-1].moved], ['r2'])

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

    def test_a_claim_that_comes_back_at_nothing_and_one_that_becomes_a_belief_each_get_a_line(self):
        r, held = self.r, [FOR, AGAINST, BENEATH]
        r.commit('2026-09-01 08:00', held); r.commit('2026-09-02 08:00', [AGAINST]); r.commit('2026-09-03 08:00', [FOR, AGAINST])
        r.commit('2026-09-04 08:00', [FOR, AGAINST], kinds=('r2',))
        self.update('2026-10-01'); rec = H.read(self.out)
        self.assertEqual([(l.day, l.score) for l in rec['r1']], [('2026-09-01', 0.25), ('2026-09-02', None), ('2026-09-03', 0.0)], 'a claim back on the site at +0.00 still reads as gone')
        self.assertEqual([(l.day, l.score, l.moved) for l in rec['r2']], [('2026-09-04', 0.0, [])], 'a claim that became a belief has no first line')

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

    def test_the_record_agrees_with_the_rule_only_when_every_page_is_the_same(self):
        S_ = lambda v, kind='claim': H.State(kind, v, 1.0, 0.0, None, {})
        self.assertTrue(H.agrees({'a': S_(0.4), 'b': S_(0.0)}, {'a': 0.4}), 'a claim at +0.00 has no line, and that is no difference')
        self.assertTrue(H.agrees({'a': S_(0.4)}, {'a': 0.4, 'gone': None}))
        self.assertFalse(H.agrees({'a': S_(0.41)}, {'a': 0.4}))
        self.assertFalse(H.agrees({}, {'a': 0.4}), 'a page the record has and the tables no longer do went unnoticed')
        self.assertFalse(H.agrees({'a': S_(0.0)}, {'a': None}), 'a page the record has as gone and the tables have at +0.00 went unnoticed')

    def test_a_day_read_from_a_version_the_branch_no_longer_holds_is_worked_out_again(self):
        a_season(self.r); self.update('2026-10-03')
        real = [H.open_text(os.path.join(self.out, f)) for f in (H.FILE, H.DAYS)]
        lines = [(l.day, k, l.score, l.moved) for k, ls in H.read(self.out).items() for l in ls]
        for n, commit, entries in ((1, '0' * 40, 0), (-1, None, 1)):      # another version, and another count of what the last one held
            days = H.read_days(self.out); day, was, held = days[n]; days[n] = (day, commit or was, held + entries)
            H.write(self.out, lines, days)
            self.assertEqual(self.waiting('2026-10-04', self.out), 1 if commit else 0)
            self.assertEqual(self.update('2026-10-04')['again'], True)
            self.assertEqual([H.open_text(os.path.join(self.out, f)) for f in (H.FILE, H.DAYS)], real)

    def test_a_version_put_on_the_branch_after_its_day_was_recorded_is_read(self):
        """A commit made at 23:59 and pushed a minute later belongs to the day that was over."""
        self.r.commit('2026-09-01 08:00', [FOR]); self.r.commit('2026-09-02 08:00', [FOR, AGAINST]); self.update('2026-09-03')
        late = self.r.commit('2026-09-02 23:59', [FOR, AGAINST, FOUND], e1='rct')
        self.assertEqual(self.waiting('2026-09-03', self.out), 1); self.assertEqual(self.update('2026-09-03')['again'], True)
        self.assertEqual(H.read_days(self.out)[-1][:2], ('2026-09-02', late)); self.assertEqual(len(H.read(self.out)['b'][-1].moved), 2)
        self.assertEqual(self.waiting('2026-09-03', self.out), 0)
        # one that moved no Score and added nothing is still the day's last, or the job would find it waiting every night
        last = self.r.commit('2026-09-02 23:59', [FOR, AGAINST, FOUND], e1='rct', kinds=('r2',))
        self.assertEqual(self.waiting('2026-09-03', self.out), 1); self.update('2026-09-03')
        self.assertEqual((H.read_days(self.out)[-1][1], self.waiting('2026-09-03', self.out)), (last, 0))

    def test_a_version_that_cannot_be_fetched_stops_the_run_and_leaves_no_day_out(self):
        """The job reads past days over the network. Once, a day whose download failed was left out as if its tables could not be
        read, and a day left out in the middle is not tried again."""
        a_season(self.r); self.update('2026-10-03')
        before = [H.open_text(os.path.join(self.out, f)) for f in (H.FILE, H.DAYS)]
        real, missing = H.Repo.tables, H.read_days(self.out)[2][1]
        def tables(repo, commit, into):
            if commit == missing: raise RuntimeError('git archive failed: could not fetch from the promisor remote')
            return real(repo, commit, into)
        H.Repo.tables = tables
        try:
            with self.assertRaisesRegex(RuntimeError, 'could not fetch'): self.update('2026-10-03', every=True)
        finally: H.Repo.tables = real
        self.assertEqual([H.open_text(os.path.join(self.out, f)) for f in (H.FILE, H.DAYS)], before)
        for fault in (MemoryError(), OSError(28, 'No space left on device')):
            real = H.measure
            def out_of_room(content): raise fault
            H.measure = out_of_room
            try:
                with self.assertRaises(type(fault)): self.update('2026-10-03', every=True)
            finally: H.measure = real
        self.assertEqual([H.open_text(os.path.join(self.out, f)) for f in (H.FILE, H.DAYS)], before)

    def test_a_version_with_a_table_missing_is_one_that_cannot_be_read(self):
        path = os.path.join(self.r.content, 'edges.csv')
        self.r.commit('2026-09-01 08:00', [FOR]); os.remove(path); self.r.put('2026-09-02 08:00'); self.r.commit('2026-09-03 08:00', [FOR, AGAINST])
        with contextlib.redirect_stdout(io.StringIO()) as said: self.assertEqual(self.update('2026-10-01')['days'], ['2026-09-01', '2026-09-03'])
        self.assertIn('::warning::The tables of 2026-09-02 cannot be read', said.getvalue())

    def test_a_day_whose_last_tables_cannot_be_read_is_worked_out_from_the_ones_before_them(self):
        """Tables that cannot be read are never published, so that evening the pages went on showing the version before."""
        self.r.commit('2026-09-01 08:00', [FOR]); good = self.r.commit('2026-09-02 08:00', [FOR, FOUND], e1='rct')
        self.r.broken('2026-09-02 09:00'); self.r.broken('2026-09-02 10:00'); self.r.commit('2026-09-03 08:00', [FOR, FOUND, AGAINST], e1='rct')
        said = io.StringIO()
        with contextlib.redirect_stdout(said): self.assertEqual(self.update('2026-09-03')['days'], ['2026-09-01', '2026-09-02'])
        self.assertIn(f'::warning::The last tables of 2026-09-02 cannot be read by the code in force now, so that day is worked out from the ones before them ({good})', said.getvalue())
        self.assertEqual(H.read_days(self.out)[-1][:2], ('2026-09-02', good)); self.assertEqual([m.entry for m in H.read(self.out)['b'][-1].moved], ['e1'])
        with contextlib.redirect_stdout(io.StringIO()): done = self.update('2026-09-04')
        self.assertEqual((done['days'], done['again']), (['2026-09-03'], False), 'a day read from an earlier version of its own has every day worked out again')

    def waiting(self, today, content, *more):
        out = io.StringIO()
        with contextlib.redirect_stdout(out): self.assertEqual(H.main(['--waiting', '--content', content, '--repo', self.r.root, '--today', today, *more]), 0)
        # no commit here holds the record, so the code always counts as changed since it was written: one more than is waiting
        return int(out.getvalue()) - 1

    def test_the_command_reads_the_branch_it_is_given_and_works_every_day_out_when_told(self):
        def run(*args):
            out = io.StringIO()
            with contextlib.redirect_stdout(out): self.assertEqual(H.main([*args, '--content', self.out, '--repo', self.r.root, '--today', '2026-10-01']), 0)
            return out.getvalue().strip()
        self.r.commit('2026-09-01 08:00', [FOR]); self.r.git('checkout', '-q', '-b', 'side'); self.r.commit('2026-09-02 08:00', [FOR, AGAINST]); self.r.git('checkout', '-q', 'master')
        self.assertEqual(run('--write'), 'added 2026-09-01'); self.assertEqual(run('--write'), 'nothing to add')
        self.assertEqual(run('--write', '--ref', 'side'), 'added 2026-09-02'); self.assertEqual(self.waiting('2026-10-01', self.out, '--ref', 'side'), 0)
        # a line nobody would notice was wrong until every day is worked out again
        path = os.path.join(self.out, H.FILE); text = H.open_text(path)
        with open(path, 'w', encoding='utf-8') as fh: fh.write(text.replace('2026-09-01,b,0.25', '2026-09-01,b,0.75'))
        self.assertNotEqual(H.open_text(path), text); self.assertEqual(run('--write', '--ref', 'side'), 'nothing to add')
        self.assertEqual(run('--write', '--all', '--ref', 'side'), 'written out again; added no day'); self.assertEqual(H.open_text(path), text)

    def test_a_day_the_code_cannot_read_is_said_and_left_out(self):
        self.r.commit('2026-09-01 08:00', [FOR]); self.r.broken('2026-09-02 08:00')
        self.r.commit('2026-09-03 08:00', [FOR, FOUND], e1='rct')
        said = io.StringIO()
        with contextlib.redirect_stdout(said): done = self.update('2026-10-01')
        self.assertEqual(done['days'], ['2026-09-01', '2026-09-03'])
        self.assertRegex(said.getvalue(), r'^::warning::The tables of 2026-09-02 cannot be read')
        self.assertEqual([(m.what, m.entry) for m in H.read(self.out)['b'][-1].moved], [('added', 'e1')], 'the change falls on the next day that can be read')
        self.assertIsNone(self.update('2026-10-01')); self.assertEqual(self.waiting('2026-10-01', self.out), 0, 'a day left out is tried again every night')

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
        self.update('2026-10-03', self.r.content); self.r.put('2026-10-03 06:00', f'record\n\n{H.COUNTED_FROM}: ' + self.r.git('rev-parse', 'HEAD'))
        self.assertEqual(waiting('2026-10-06'), 0, 'a night with nothing new installs and loads the tables')
        for day in ('2026-10-04', '2026-10-05'): self.assertEqual(waiting(day), 1, 'a Sunday and a Monday work every day out again')
        # the site's code changed, so the rule may have: one day is worked out to see. A test is no rule
        for name, found in (('test_tally.py', 0), ('wording.csv', 1), ('tally.py', 1)):
            with open(os.path.join(self.r.root, 'tools', 'static-site', name), 'w', encoding='utf-8') as fh: fh.write('WEIGHT = 2\n')
            self.r.git('add', '-A'); self.r.git('commit', '-q', '-m', 'rule', at='2026-10-03 07:00 +0000')
            self.assertEqual(waiting('2026-10-06'), found, name)
        self.assertEqual(waiting('2026-10-04'), 1)
        with open(os.path.join(HERE, 'history.py'), encoding='utf-8') as fh: src = fh.read()
        self.assertNotRegex(src, r'(?m)^(?:import|from)\s+(?:render_site|intake|openpyxl|ise_tables)\b', 'history.py loads the tables before it knows anything is waiting')

    def test_the_job_commits_only_the_record_and_starts_the_publish(self):
        a_season(self.r); log = []
        def run(args, cwd=None): log.append(list(args)); return 0, ''
        done = H.record(self.r.content, self.r.repo(), '2026-10-03', run=run, root=self.r.root)
        self.assertEqual(len(done['days']), 6)
        self.assertEqual([x for a in log if a[:2] == ['git', 'add'] for x in a[2:] if x != '--'], [os.path.join(self.r.content, f) for f in (H.FILE, H.DAYS, H.RECOUNT.FILE)])
        self.assertEqual([a[3] for a in log if a[:2] == ['git', 'commit']], ['Add 2026-09-01, 2026-09-03, 2026-09-05 and 3 more days to the Score history'])
        self.assertIn(['gh', 'workflow', 'run', 'pages.yml', '--ref', 'master'], log)
        again = len(log)
        self.assertIsNone(H.record(self.r.content, self.r.repo(), '2026-10-03', run=run, root=self.r.root))
        self.assertEqual(log[again:], [['git', 'rev-parse', 'HEAD']], 'with nothing to add the job did more than ask which version it has')

    def test_a_sunday_finds_what_the_last_day_does_not_show(self):
        """A change in the rule that moves no Score on the last day recorded can still move one on a day before it."""
        a_season(self.r); log = []; path = os.path.join(self.r.content, H.FILE)
        def record(today): return H.record(self.r.content, self.r.repo(), today, run=lambda args, cwd=None: (log.append(list(args)), (0, ''))[1], root=self.r.root)
        def save_as(text):
            with open(path, 'w', encoding='utf-8', newline='') as fh: fh.write(text)
        record('2026-10-03'); text = H.open_text(path); wrong = text.replace('2026-09-01,b,0.00', '2026-09-01,b,0.07'); self.assertNotEqual(wrong, text)
        save_as(wrong); self.assertIsNone(record('2026-10-06')); self.assertEqual(H.open_text(path), wrong)
        self.assertEqual(record('2026-10-04'), dict(days=[], again=True, recounts=False)); self.assertEqual(H.open_text(path), text)
        self.assertIsNone(record('2026-10-04'), 'a Sunday that finds nothing wrong writes nothing')
        # and a file a program saved its own way is put back on any night
        save_as(text.replace('\n', '\r\n')); self.assertEqual(record('2026-10-06'), dict(days=[], again=True, recounts=False)); self.assertEqual(H.open_text(path), text)
        self.assertEqual([a[3] for a in log if a[:2] == ['git', 'commit']][1:], ['Write every day of the Score history out again'] * 2)

    def test_a_push_that_loses_its_race_is_worked_out_again_on_top_of_what_got_there_first(self):
        a_season(self.r); log = []
        def run(args, cwd=None):
            log.append(' '.join(args[:3]))
            if args[:2] == ['git', 'push']: return (1 if log.count('git push origin') == 1 else 0), ''
            if args[:3] == ['git', 'pull', '--rebase']: return 1, 'conflict'
            if args[:3] == ['git', 'reset', '--hard']:
                for f in (H.FILE, H.DAYS): os.remove(os.path.join(self.r.content, f))
            return 0, ''
        H.record(self.r.content, self.r.repo(), '2026-10-03', run=run, root=self.r.root)
        self.assertEqual((log.count('git push origin'), log.count('git commit -m')), (2, 2))
        self.assertEqual(len(H.read_days(self.r.content)), 6, 'what was pushed the second time holds no record')

    def test_a_sundays_round_that_loses_its_race_is_still_a_sundays(self):
        a_season(self.r); self.update('2026-10-03', self.r.content); path = os.path.join(self.r.content, H.FILE); log = []
        text = H.open_text(path); wrong = text.replace('2026-09-01,b,0.00', '2026-09-01,b,0.07'); self.assertNotEqual(wrong, text)
        def hold_the_wrong_line():
            with open(path, 'w', encoding='utf-8') as fh: fh.write(wrong)
        def run(args, cwd=None):
            log.append(' '.join(args[:3]))
            if args[:2] == ['git', 'push']: return (1 if log.count('git push origin') == 1 else 0), ''
            if args[:3] == ['git', 'pull', '--rebase']: return 1, 'conflict'
            if args[:3] == ['git', 'reset', '--hard']: hold_the_wrong_line()
            return 0, ''
        hold_the_wrong_line(); H.record(self.r.content, self.r.repo(), '2026-10-04', run=run, root=self.r.root)
        self.assertIn('git reset --hard', log); self.assertEqual(H.open_text(path), text)


class TestALineSaysWhatDidMost(unittest.TestCase):

    def state(self, *entries, open=1.0, tilt=0.0, by=None):
        """A page whose entries are (key, side, truth, argument score, linkage)."""
        lines = {(k, side, None): H.Entry((t + a) * l, (t, a, l, 1.0, 1.0, 0.0), ('reasons', i)) for i, (k, side, t, a, l) in enumerate(entries)}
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

    def test_a_recorded_result_is_weighed_apart_from_what_was_filed_with_it(self):
        """The day a prediction's result is recorded a reason against is filed too. The reason weighs what it would have weighed
        without the result, and the result is what it did to everything filed, the prediction's own line with it."""
        a = self.state(('r', 'for', 0.5, 0.0, 1.0), ('p', 'for', 0.5, 0.0, 1.0))
        b = self.state(('r', 'for', 0.5, 0.0, 1.0), ('p', 'for', 0.5, 0.3, 1.0), ('n', 'against', 0.5, -0.1, 1.0), open=0.1, tilt=0.9, by='p')
        (first, second) = H.moves(a, b)
        self.assertEqual((first.what, first.entry, first.side, first.figures), ('result', 'p', 'for', (('settled', 0.0, 0.9),)))
        self.assertAlmostEqual(first.amount, 0.3 + 0.4 * 0.9 * 2, places=12, msg='the prediction\'s own line, and the reason against turned round for the share the result settles')
        self.assertEqual((second.what, second.entry, second.side), ('added', 'n', 'against')); self.assertAlmostEqual(second.amount, -0.4, places=12)
        self.assertAlmostEqual(first.amount + second.amount, b.score - a.score, places=12)

    def test_a_result_that_turns_round_or_is_taken_off_is_said_of_its_prediction(self):
        entries = (('r', 'for', 0.5, 0.0, 1.0), ('p', 'for', 0.5, 0.3, 1.0))
        up, down, none = self.state(*entries, open=0.1, tilt=0.9, by='p'), self.state(*entries, open=0.1, tilt=-0.9, by='p'), self.state(*entries)
        (turned,), (off,) = H.moves(up, down), H.moves(down, none)
        self.assertEqual((turned.what, turned.entry, turned.side, turned.figures), ('result', 'p', 'against', (('settled', -0.9, 0.9),)))
        self.assertAlmostEqual(turned.amount, down.score - up.score, places=12); self.assertLess(turned.amount, -2)
        self.assertEqual((off.what, off.entry, off.side, off.figures), ('result', 'p', 'against', (('settled', 0.9, 0.0),))); self.assertGreater(off.amount, 0)

    def test_a_reason_that_has_lost_its_own_argument_still_counts_toward_what_a_result_settles(self):
        """Its weight is below zero, and a result settles a share of how much was filed, whichever way each entry pushes."""
        lost = H.Entry(-0.4, (0.5, -0.9, 1.0, 1.0, 1.0, 0.0), ('reasons', 0))
        self.assertAlmostEqual(H.worth('for', lost, H.State('belief', 0.0, 0.1, 0.9, 'p', {})), -0.4 * 0.1 + 0.4 * 0.9, places=12)
        self.assertAlmostEqual(H.worth('against', lost, H.State('belief', 0.0, 0.1, -0.9, 'p', {})), 0.4 * 0.1 - 0.4 * 0.9, places=12)

    def test_amounts_are_whole_hundredths_that_add_up(self):
        for amounts, total, want in (([0.333, 0.333, 0.334], 100, [33, 33, 34]), ([0.005, 0.005], 1, [1, 0]), ([-0.004, 0.009], 1, [0, 1]), ([2.4999], 250, [250]),
                                     ([-0.335, -0.335], -67, [-33, -34]), ([0.001] * 3, 1, [1, 0, 0]), ([0.129, 0.121], 25, [13, 12]), ([0.121, 0.129], 25, [12, 13]), ([0.5, 0.509], 99, [49, 50])):
            got = H.hundredths(amounts, total)
            self.assertEqual(sum(got), total, amounts)
            self.assertEqual(got, want, f'{amounts} as {total} hundredths')

    def test_an_entry_that_moved_the_score_by_nothing_a_page_shows_is_not_named(self):
        a = self.state(('k', 'for', 0.5, 0.0, 1.0)); b = self.state(('k', 'for', 0.5, 0.001, 1.0), ('n', 'for', 0.5, 0.0, 1.0))
        self.assertEqual([(m.what, m.entry, m.amount) for m in self.told(a, b)], [('added', 'n', 0.5)])
        more = [(f'n{i}', 'for', 0.5, 0.0, 1.0) for i in range(4)]
        b = self.state(('k', 'for', 0.5, 0.001, 1.0), *more)
        self.assertEqual([m.entry for m in self.told(a, b)], ['n0', 'n1', 'n2', 'n3'], 'an entry that moved it by nothing took the place of one that did')

    def test_every_figure_that_changed_is_named(self):
        """One figure alone once stood beside an amount it did not account for: a finding given its source gains Truth and Strength together."""
        line = lambda *f: H.Entry((f[0] + f[1]) * f[2] * f[3] * f[4] * (1 + f[5]), f, ('evidence', 0))
        a, b = line(0.5, 0.0, 1.0, 0.5, 1.0, 0.0), line(0.95, 0.0, 1.0, 0.5, 1.0, 0.9)
        self.assertEqual(H.figures(a, b), (('truth', 0.5, 0.95), ('strength', 0.0, 0.9)))
        every = line(0.6, 0.25, 0.5, 0.75, 0.5, 0.1)
        self.assertEqual(H.figures(line(0.5, 0.0, 1.0, 0.5, 1.0, 0.0), every),
                         (('truth', 0.5, 0.6), ('argument_score', 0.0, 0.25), ('linkage', 1.0, 0.5), ('importance', 0.5, 0.75), ('uniqueness', 1.0, 0.5), ('strength', 0.0, 0.1)))
        self.assertEqual(H.figures(a, line(0.501, 0.0, 1.0, 0.5, 1.0, 0.0)), (), 'a figure that reads the same is said to have changed')

    def test_an_entry_is_followed_by_its_page_and_one_without_a_page_by_its_place(self):
        E = lambda n, w=0.5: H.Entry(w, (w, 0.0, 1.0, 1.0, 1.0, 0.0), ('reasons', n))
        S_ = lambda e: H.State('belief', 0.0, 1.0, 0.0, None, e)
        was = {('a', 'for', None): E(0), (None, 'for', ('reasons', 1)): E(1), (None, 'for', ('reasons', 2)): E(2), (None, 'against', ('reasons', 0)): E(0)}
        now = {('a', 'for', None): E(0), ('b', 'for', None): E(1, 0.7), (None, 'for', ('reasons', 2)): E(2, 0.6), ('c', 'for', None): E(3)}
        self.assertEqual([(key[0], None if x is None else x.place[1], None if y is None else y.weight) for key, x, y in H.beside(S_(was), S_(now))],
                         [('a', 0, 0.5), ('b', 1, 0.7), (None, 2, 0.6), (None, 0, None), ('c', None, 0.5)])
        # what stands in the place of an entry that had a page is another entry
        self.assertEqual([(k[0], y is None) for k, x, y in H.beside(S_({('a', 'for', None): E(0)}), S_({('b', 'for', None): E(0)}))], [('a', True), ('b', False)])

    def test_a_cell_reads_back_as_it_was_written(self):
        ps = [H.Part(0.42, 'changed', 'a-key', 'for', (('truth', 0.5, 0.95), ('strength', 0.0, 0.9))), H.Part(-0.5, 'added', None, 'against'),
              H.Part(-6.67, 'result', 'p', 'against', (('settled', 0.0, 0.9),)), H.Part(0.02, 'others', others=9)]
        self.assertEqual(H.cell(ps), '+0.42 changed for a-key truth 0.50 0.95 strength 0.00 0.90; -0.50 added against -; '
                                     '-6.67 result against p settled 0.00 0.90; +0.02 others 9')
        self.assertEqual(H.parts(H.cell(ps)), ps); self.assertEqual(H.parts(''), [])
        for key in ('two words', 'a;b', 'caf\u00e9', 'a/b', 'a%20b', "it's", 'A_1.x'):
            self.assertEqual(H.parts(H.cell([H.Part(0.5, 'added', key, 'for'), H.Part(0.1, 'added', 'k', 'for')])), [H.Part(0.5, 'added', key, 'for'), H.Part(0.1, 'added', 'k', 'for')], key)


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
        for said in ('filed for it', 'for it: Linkage 1.00 to 0.50', 'was against it, no longer listed', 'what is recorded there settles 0.90 of the question for it',
                     'for it: Argument score 0.00 to 0.25'):
            self.assertIn(said, words)
        self.assertIn(f'<a href="r1.html">{WORDS["r1"][:-1]}</a>', s)

    def test_each_thing_that_can_happen_to_an_entry_has_its_words(self):
        P = lambda what, side='for', figures=(): RS.history_said(H.Part(0.1, what, 'k', side, figures))
        self.assertEqual(P('changed', 'against', (('truth', 0.5, 0.95), ('strength', 0.0, 0.9))), 'against it: Truth 0.50 to 0.95, Strength 0.00 to 0.90')
        self.assertEqual(P('changed'), 'for it, by less than the figures on its line show')
        self.assertEqual(P('result', 'against', (('settled', 0.9, 0.45),)), 'what is recorded there settles 0.45 of the question against it, and had settled 0.90')
        self.assertEqual(P('result', 'for', (('settled', -0.3, 0.6),)), 'what is recorded there settles 0.60 of the question for it, and had settled 0.30 against it')
        self.assertEqual(P('result', 'for', (('settled', 0.9, 0.0),)), 'what is recorded there no longer settles any of the question, and had settled 0.90 for it')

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
        self.assertEqual(d[3]['moved'], [{'amount': d[3]['change'], 'what': 'changed', 'entry': 'r1', 'side': 'for', 'figures': {'linkage': {'from': 1.0, 'to': 0.5}}}])
        self.assertEqual(d[1]['moved'], [{'amount': d[1]['change'], 'what': 'added', 'entry': 'e1', 'side': 'for'}])
        self.assertEqual({**d[-1]['moved'][0], 'amount': 0}, {'amount': 0, 'what': 'result', 'entry': 'p1', 'side': 'for', 'figures': {'settled': {'from': 0.0, 'to': 0.9}}})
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
                for d in (a, b):
                    d.pop('score_history', None); d.pop('cite', None)
                    # how long the Score has been steady is a test of consensus, read from the record and by no score
                    if 'consensus' in d: del d['consensus']['tests']['settled'], d['consensus']['passed'], d['consensus']['reached']
                self.assertEqual(a, b, name); seen += 1
            self.assertGreater(seen, 6)
            with open(os.path.join(out, 'p', 'b.html'), encoding='utf-8') as fh: self.assertNotIn('id="history"', fh.read())
            with open(os.path.join(out, 'api', 'v1', 'history.json'), encoding='utf-8') as fh: g = json.load(fh)
            self.assertEqual((g['first_day'], g['last_day'], g['beliefs'][0]['scores']), (None, None, []))
        finally:
            for d in (bare, out): shutil.rmtree(d, ignore_errors=True)

    def test_the_dot_stands_on_the_end_of_the_line(self):
        """The rule that a size holds its border, right for everything else on the site, once put the dot two pixels off."""
        rule = re.search(r'\.hp i\{([^}]*)\}', RS.CSS).group(1)
        def px(what): return int(re.search(rf'(?:^|;){what}:(-?\d+)px', rule).group(1))
        self.assertIn('box-sizing:content-box', rule, 'the ring is not outside the dot, so the dot is smaller than its place allows for')
        self.assertEqual(-2 * px('margin'), px('width') + 2 * px('border')); self.assertEqual(px('width'), px('height'))


class TestTheDrawingAnswersAPointer(unittest.TestCase):
    """page.js run in node over the least a page has to be: a drawing, its two days and the table beneath it."""
    PAGE = r"""
var fs = require('fs'), job = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
function El() { this.kids = []; this.style = {}; this.on = {}; this.textContent = ''; this.className = ''; }
El.prototype.appendChild = function (k) { this.kids.push(k); return k; };
El.prototype.removeChild = function (k) { this.kids.splice(this.kids.indexOf(k), 1); };
El.prototype.addEventListener = function (n, f) { this.on[n] = f; };
El.prototype.getBoundingClientRect = function () { return {left: 100, width: 200}; };
Object.defineProperty(El.prototype, 'firstChild', {get: function () { return this.kids[0]; }});
var words = function (list) { return list.map(function (t) { return {textContent: t}; }); }, plot = new El(), box = new El();
plot.parentNode = box; box.parentNode = new El();
box.querySelectorAll = function () { return words(job.days); };
box.parentNode.querySelectorAll = function () { return job.lines.map(function (l) { return {children: words(l)}; }); };
global.document = {createElement: function () { return new El(); }, querySelectorAll: function (sel) { return sel === '.hp' ? [plot] : []; }};
eval(fs.readFileSync(process.argv[2], 'utf8'));
process.stdout.write(JSON.stringify(job.events.map(function (e) {
  plot.on[e[0]]({clientX: e[1], pointerType: e[2]});
  var u = plot.kids[0]; return u ? [u.kids[0].textContent, u.style.left, u.className] : null;
})));
"""

    def said(self, *events, lines=(('2026-09-25', '+0.75'), ('2026-09-22', ''), ('2026-09-19', '-0.25')), days=('2026-09-19', '2026-09-29')):
        if not shutil.which('node'): self.skipTest('node is not on PATH')
        with tempfile.TemporaryDirectory() as d:
            for name, text in (('run.js', self.PAGE), ('job.json', json.dumps(dict(days=days, lines=lines, events=events)))):
                with open(os.path.join(d, name), 'w', encoding='utf-8') as fh: fh.write(text)
            r = subprocess.run(['node', os.path.join(d, 'run.js'), os.path.join(HERE, 'page.js'), os.path.join(d, 'job.json')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_the_day_under_the_pointer_and_the_score_held_then(self):
        got = self.said(*[('pointermove', x, 'mouse') for x in (100, 140, 160, 200, 220, 300, 20, 999)])
        self.assertEqual([g[0] for g in got], ['-0.25 on 2026-09-19', '-0.25 on 2026-09-21', 'not on the site on 2026-09-22', 'not on the site on 2026-09-24',
                                               '+0.75 on 2026-09-25', '+0.75 on 2026-09-29', '-0.25 on 2026-09-19', '+0.75 on 2026-09-29'])
        self.assertEqual([g[1:] for g in got[1:5]], [['20%', ''], ['30%', ''], ['50%', ''], ['60%', 'end']], 'the reading stands somewhere else, or runs off the right edge')
        self.assertEqual(self.said(('pointermove', 100, 'mouse'), lines=(('2026-09-25', '+0.75'),))[0][0], '+0.00 on 2026-09-19', 'a claim stood at +0.00 before its first line')

    def test_a_mouse_that_leaves_takes_the_reading_with_it_and_a_finger_that_is_lifted_does_not(self):
        """On a phone a finger that is lifted has left the drawing, and the reading a tap brought up was gone at once."""
        self.assertEqual(self.said(('pointermove', 300, 'mouse'), ('pointerleave', 300, 'mouse'))[1], None)
        tap = self.said(('pointerdown', 300, 'touch'), ('pointerleave', 300, 'touch'), ('pointerdown', 100, 'touch'))
        self.assertEqual([t and t[0] for t in tap], ['+0.75 on 2026-09-29', '+0.75 on 2026-09-29', '-0.25 on 2026-09-19'])


class TestTheListOfScoresThatMovedMost(unittest.TestCase):
    """moved.html: the beliefs by how far their Score went over the 30 days to the last day recorded, from a made-up record.
    Nothing is filed on these beliefs, so every Score the list shows can only have come from the record."""

    WORDS = {'a': 'Cities should plant more trees.', 'b': 'Cities should pave their parks.', 'c': 'Cities should run their own buses.',
             'd': 'Cities should light every path.', 'e': 'Cities should bury their power lines.', 'f': 'Cities should ban leaf blowers.',
             'g': 'Cities should keep their libraries open on Sundays.'}
    # the last day recorded is 2026-02-28, so the earlier day is 2026-01-29
    RECORD = {'a': [('2026-01-01', 1.0), ('2026-02-20', 0.5)], 'b': [('2026-01-01', 1.0), ('2026-02-20', 4.0), ('2026-02-21', 1.0)],
              'c': [('2026-02-15', 2.0), ('2026-02-20', 5.25)], 'd': [('2026-01-01', 0.0), ('2026-01-29', 1.0), ('2026-02-28', -7.0)],
              'e': [('2026-02-25', 1.0)], 'f': [('2026-01-30', 0.25), ('2026-02-01', 0.75)], 'g': [('2026-01-01', 1.0), ('2026-01-29', 3.0)]}
    DAYS = [('2026-01-01', 'x', 0), ('2026-02-28', 'y', 0)]

    @classmethod
    def site(cls, record=True, per=None):
        content, out = tempfile.mkdtemp(prefix='moved-'), tempfile.mkdtemp(prefix='moved-site-')
        cls.made += [content, out]
        IT.write_csv([dict(key=k, kind='belief', text=t, topic='t') for k, t in cls.WORDS.items()], [], content, topics=TOPICS)
        if record:
            lines = []
            for k, held in cls.RECORD.items():
                for (day, score), before in zip(held, [None] + [s for _, s in held]):
                    lines.append((day, k, score, () if before is None else (H.Part(round(score - before, 2), 'others', others=1),)))
            H.write(content, lines, cls.DAYS)
        real = RS.LIST_PER
        RS.LIST_PER = per or real
        try:
            with contextlib.redirect_stdout(io.StringIO()): cls.c, broken = RS.build(content, out)
        finally: RS.LIST_PER = real
        if broken: raise AssertionError(broken)
        return out

    @classmethod
    def setUpClass(cls): cls.made = []; cls.out = cls.site()

    @classmethod
    def tearDownClass(cls):
        for d in cls.made: shutil.rmtree(d, ignore_errors=True)

    def read(self, name, out=None):
        with open(os.path.join(out or self.out, name), encoding='utf-8') as fh: return fh.read()

    def rows(self, h):
        """Each line as (its place, the belief's key, what stands under its words, its three figures, what the change opens)."""
        return [(int(n), key, re.sub(r'<[^>]+>', '', under), (then, now, change), at) for n, key, under, then, now, at, change in re.findall(
            r'<tr><td class="rk">(\d+)</td><td class="t"><a href="p/(\w)\.html">[^<]*</a>(?: <span class="dm"[^>]*>draft</span>)?(.*?)</td><td>([^<]*)</td>'
            r'<td>([^<]*)</td><td class="sc"><a href="([^"]*)">([^<]*)</a></td></tr>', h)]

    def test_the_furthest_comes_first_whichever_way_it_went(self):
        """b came back to where it was and g last moved on the earlier day itself, so neither is listed; e has not moved since
        it was first recorded. A tie, a and f, is settled by how much rests on each and then by key."""
        got = self.rows(self.read('moved.html'))
        self.assertEqual([(n, k) for n, k, *_ in got], [(1, 'd'), (2, 'c'), (3, 'a'), (4, 'f')])
        self.assertEqual([figures for *_, figures, _ in got],
                         [('+1.00', '-7.00', '-8.00'), ('', '+5.25', '+3.25'), ('+1.00', '+0.50', '-0.50'), ('', '+0.75', '+0.50')])
        self.assertEqual([under for _, _, under, *_ in got], ['', 'First recorded 2026-02-15, at +2.00', '', 'First recorded 2026-01-30, at +0.25'])
        self.assertEqual(re.findall(r'<th\b[^>]*>([^<]*)</th>', self.read('moved.html')),
                         ['#', 'Belief', 'Score, 2026-01-29', 'Score, 2026-02-28', 'Change'])

    def test_a_change_opens_the_history_that_explains_it(self):
        for _, key, _, _, at in self.rows(self.read('moved.html')):
            self.assertEqual(at, f'p/{key}.html#history')
            self.assertIn('id="history"', self.read(at.split('#')[0]))

    def test_a_belief_with_no_history_to_open_shows_its_change_and_links_nothing(self):
        """One that was off the site and came back reads differently with no change on record."""
        real = RS.score_history
        RS.score_history = lambda c, pid: []
        try: self.assertEqual(RS.moved_change(self.c, next(iter(self.c.beliefs)), -0.5), '-0.50')
        finally: RS.score_history = real

    def test_a_long_list_is_cut_and_its_places_run_on(self):
        out = self.site(per=3)
        self.assertEqual([(n, k) for n, k, *_ in self.rows(self.read('moved.html', out))], [(1, 'd'), (2, 'c'), (3, 'a')])
        second = self.read('moved-2.html', out)
        self.assertEqual(re.findall(r'<td class="rk">(\d+)</td><td class="t"><a href="p/(\w)\.html">', second), [('4', 'f')])
        # f was not on the site on the earlier day, and nothing else on this file was either, so the file has no column for it
        self.assertEqual(re.findall(r'<th\b[^>]*>([^<]*)</th>', second), ['#', 'Belief', 'Score, 2026-02-28', 'Change'])
        self.assertRegex(second, r'at \+0\.25</div></td><td>\+0\.75</td><td class="sc"><a href="p/f\.html#history">\+0\.50</a></td></tr>')
        self.assertIn('<a rel="next" href="moved-2.html">', self.read('moved.html', out))

    def test_with_no_record_the_page_says_so_and_the_home_page_has_no_card(self):
        out = self.site(record=False)
        self.assertIn('No Score has moved yet.', self.read('moved.html', out))
        self.assertEqual(self.rows(self.read('moved.html', out)), [])
        self.assertNotIn(RS.MOVED_TITLE, self.read('index.html', out))

    def test_the_days_a_score_is_compared_between(self):
        self.assertEqual(H.window(self.DAYS, 30), ('2026-01-29', '2026-02-28'))
        self.assertEqual(H.window([('2026-12-01', 'x', 0), ('2027-01-15', 'y', 0)], 30), ('2026-12-16', '2027-01-15'))
        L = lambda day, score, change=None: H.Line(day, score, change, ())
        held = [L('2026-01-01', 1.0), L('2026-01-29', 2.0, 1.0), L('2026-02-28', 5.0, 3.0), L('2026-03-01', 9.0, 4.0)]
        self.assertEqual(H.between(held, '2026-01-29', '2026-02-28'), ('2026-01-29', 2.0, 5.0), 'a Score counts from the end of its day')
        self.assertEqual(H.between(held, '2026-01-28', '2026-02-27'), ('2026-01-28', 1.0, 2.0))
        self.assertEqual(H.between(held, '2025-12-01', '2026-02-28'), ('2026-01-01', 1.0, 5.0), 'measured from its first Score')
        self.assertIsNone(H.between(held, '2025-12-01', '2025-12-31'), 'it was not on the site on either day')
        gone = [L('2026-01-01', 1.0), L('2026-02-01', None), L('2026-02-10', 4.0)]
        self.assertIsNone(H.between(gone, '2026-01-15', '2026-02-05'), 'it was off the site on the later day')
        self.assertEqual(H.between(gone, '2026-02-05', '2026-02-28'), ('2026-02-10', 4.0, 4.0), 'it was off the site on the earlier day')
        # a claim gets its first line on the day its Score leaves zero, which is where it had stood until then
        self.assertEqual(H.between([L('2026-02-10', 0.25, 0.25)], '2026-01-15', '2026-02-28'), ('2026-01-15', 0.0, 0.25))


class TestTheScoreABetIsHeldToComesFromItsOwnDay(unittest.TestCase):
    """marks.py reads the tables as they stood at the end of the day, so a job that runs hours late writes the same number."""

    def setUp(self):
        import marks
        self.MARKS, self.r = marks, Repository(); self.addCleanup(self.r.close); counted_here(self)

    def scores(self, today='2026-10-10'): return self.MARKS.asked(self.r.root, datetime.date.fromisoformat(today))[0]

    def test_what_is_filed_after_the_day_is_over_is_not_in_it(self):
        said = []
        for at, rows in (('2026-09-01 08:00', [FOR]), ('2026-09-30 23:50', [FOR, AGAINST, FOUND]),
                         ('2026-10-01 01:00', [FOR, AGAINST, FOUND, ('b', 'argument', 'agree', 'r3')])):
            self.r.commit(at, rows, e1='rct')
            c = RS.Corpus(self.r.content, 'x'); said.append(H.shown(RS.score_value(c, c.tabs['b'])))
        self.assertEqual(len(set(said)), 3, 'the three versions have to read differently for this to show anything')
        score_of = self.scores()
        self.assertEqual(score_of('b', '2026-09-30'), said[1], 'a reason filed an hour after the day ended is in the Score written down for it')
        self.assertEqual(score_of('b', '2026-10-01'), said[2])
        self.assertEqual(score_of('b', '2026-09-15'), said[0], 'a day nothing was filed on holds the Score of the day before')
        self.assertIsNone(score_of('no-such-page', '2026-09-30')); self.assertIsNone(score_of('r3', '2026-09-30'), 'a page filed later was not there that day')

    def test_a_page_with_no_score_of_this_kind_is_recorded_as_gone(self):
        self.r.commit('2026-09-01 08:00', [LINKED, OBJECTION])
        score_of = self.scores()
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


    def waits(self, d, *pools):
        began = self.r.git('rev-parse', 'HEAD')
        MK.write(d, [dict(key=k, login='u1', kind='score', side='agree', amount=5.0, price=None, issue=n, date='2026-09-02', due=due, line=0.0, rows=3, commit=began) for n, (k, due) in enumerate(pools, 1)])

    def test_a_day_whose_tables_cannot_be_read_is_worked_out_from_the_ones_the_pages_still_showed(self):
        r = self.r
        r.commit('2026-09-28 08:00', [FOR]); r.commit('2026-09-30 08:00', [FOR, AGAINST, FOUND], e1='rct'); c = RS.Corpus(r.content, 'x'); shown = H.shown(RS.score_value(c, c.tabs['b']))
        r.broken('2026-09-30 20:00'); r.broken('2026-10-02 08:00')
        score_of = self.scores()
        with contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(score_of('b', '2026-09-30'), shown, 'the last version of the day cannot be read, so the one before it is the day\'s')
            self.assertEqual(score_of('b', '2026-10-02'), shown, 'none of the day\'s own versions can be read, so the day before\'s is what the pages showed')
        self.assertIn('::warning::The last tables of 2026-10-02 cannot be counted by the code that stood there (', said.getvalue())

    def test_a_day_nothing_can_be_read_for_holds_up_its_own_bets_and_no_others(self):
        """One such day once stopped every bet and every war after it from settling, for good."""
        r = self.r; r.commit('2026-08-20 08:00', [FOR]); r.git('update-ref', '-d', 'HEAD')          # the tables are on the disk, and in no version
        r.broken('2026-08-31 08:00'); r.broken('2026-09-02 08:00'); r.commit('2026-09-10 08:00', [FOR, FOUND], e1='rct')
        self.waits(r.content, ('b', '2026-09-05'), ('b', '2026-09-20'))
        def record():
            with contextlib.redirect_stdout(io.StringIO()) as said:
                code = self.MARKS.main(['--record', '--dry-run', '--content', r.content, '--today', '2026-10-01'])
            return code, said.getvalue()
        here = self.MARKS.asked
        self.MARKS.asked = lambda root, today=None: here(r.root, today)
        try:
            code, said = record()
            self.assertEqual(list(MK.read_marks(r.content)), [('b', '2026-09-20')])
            self.assertEqual(code, 1, 'the job ends as if all were well, so nobody looks'); self.assertIn('::error::No Score could be written down for b on 2026-09-05', said)
            self.assertEqual(self.MARKS.waiting(r.content, datetime.date(2026, 10, 1)), [('b', '2026-09-05')], 'it is asked again the next night')
            self.waits(r.content, ('b', '2026-09-20')); self.assertEqual(record()[0], 0)
        finally: self.MARKS.asked = here

    def test_a_version_that_cannot_be_fetched_stops_the_job_before_anything_is_written(self):
        """A Score is written down once and never again, so a download that failed must not decide which tables it is read from."""
        self.r.commit('2026-09-01 08:00', [FOR]); self.r.commit('2026-09-02 08:00', [FOR, FOUND], e1='rct'); self.waits(self.r.content, ('b', '2026-09-02'))
        real = H.Repo.tables
        def tables(repo, commit, into): raise RuntimeError('git archive failed: could not fetch from the promisor remote')
        H.Repo.tables = tables
        try:
            with self.assertRaisesRegex(RuntimeError, 'could not fetch'): self.MARKS.take(self.r.content, datetime.date(2026, 10, 1), self.scores('2026-10-01'))
        finally: H.Repo.tables = real
        self.assertEqual(MK.read_marks(self.r.content), {})

    def settled(self, today, bets, kinds=(), **typed):
        """The job's step on `today`, and who is paid what by the pools `bets` are in, as (the day's Score, {login: won or lost})."""
        MK.write(self.r.content, bets); day = datetime.date.fromisoformat(today)
        with contextlib.redirect_stdout(io.StringIO()) as said: self.MARKS.take(self.r.content, day, *self.MARKS.asked(self.r.root, day))
        self.said = said.getvalue(); marks, posted = MK.read_marks(self.r.content), MK.read_posted(self.r.content)
        book = MK.Book(bets, lambda k: 0.5, None, lambda k, d: marks.get((k, d)), lambda k, d: posted.get((k, d), ()))
        return marks, posted, {l: round(a['won'] - a['lost'], 2) for l, a in book.accounts.items()}

    def test_who_had_posted_is_read_off_the_tables_of_the_pools_last_day_and_never_again(self):
        """Who had added to the page was once read off the newest tables at every build: a winner who posted a year later lost what had been
        won, and one who had been barred was paid once the page was folded into another."""
        r = self.r; by = lambda who, day: dict(extra=f'added_by: {who} | added: {day}'); bet = lambda who, n, side, page='b': dict(key=page, login=who, kind=MK.ON_SCORE, side=side, amount=10.0, price=None, issue=n, date='2026-09-02', due='2026-10-31', line=-9.0, rows=2, commit=began)
        early = ('b', 'argument', 'agree', 'r3', by('dan', '2026-09-01')); cat, ann = (*FOUND[:4], {**FOUND[4], **by('Cat', '2026-10-20')}), ('r1', 'argument', 'agree', 'g1', by('ann', '2026-11-01'))
        began = r.commit('2026-09-01 08:00', [FOR, early]); r.commit('2026-10-20 08:00', [FOR, early, cat, BENEATH], e1='rct'); r.commit('2026-11-01 00:30', [FOR, early, cat, BENEATH, ann], e1='rct')
        bets = [bet('ann', 1, 'agree'), bet('cat', 2, 'agree'), bet('dan', 3, 'agree'), bet('eve', 4, 'disagree'), bet('eve', 5, 'agree', 'r1'), bet('cat', 6, 'disagree', 'r1')]
        want = {'ann': 5.0, 'cat': -10.0, 'dan': 5.0, 'eve': 0.0}
        marks, posted, paid = self.settled('2026-11-01', bets)
        self.assertEqual((set(marks), posted, paid), ({('b', '2026-10-31'), ('r1', '2026-10-31')}, {('b', '2026-10-31'): ('cat',)}, want))
        # the page goes, and everybody who won posts: nobody is paid anything else
        r.commit('2026-11-05 08:00', [('r1', 'argument', 'agree', 'g1', by('dan', '2026-11-05'))]); self.assertEqual(self.settled('2026-11-06', bets), (marks, posted, want))

    def test_each_pool_on_a_page_bars_who_had_posted_since_it_opened_itself(self):
        """One account adds a reason between the openings of two pools on one page. Asked with the count the later one opened at, the
        earlier one would pay it."""
        by = dict(extra='added_by: cat | added: 2026-09-10'); began = self.r.commit('2026-09-01 08:00', [FOR]); self.r.commit('2026-09-10 08:00', [FOR, ('b', 'argument', 'agree', 'r3', by)])
        bet = lambda who, n, side, date, due, rows: dict(key='b', login=who, kind=MK.ON_SCORE, side=side, amount=10.0, price=None, issue=n, date=date, due=due, line=-9.0, rows=rows, commit=began)
        bets = [bet(who, n + k, side, *when) for n, when in ((1, ('2026-09-02', '2026-10-31', 1)), (3, ('2026-10-02', '2026-11-30', 2))) for k, (who, side) in enumerate((('cat', 'agree'), ('eve', 'disagree')))]
        self.assertEqual(self.settled('2026-11-01', bets)[1], {('b', '2026-10-31'): ('cat',)}); self.assertEqual(self.settled('2026-12-01', bets)[1], {('b', '2026-10-31'): ('cat',)}, 'an entry the second pool opened with bars somebody')

    def test_a_day_whose_code_cannot_say_who_had_posted_goes_on_waiting(self):
        self.r.commit('2026-09-01 08:00', [FOR]); self.waits(self.r.content, ('b', '2026-10-31')); bets, here = MK.read(self.r.content), H.posted
        def no(content, pools): raise KeyError('added_by')
        with mock.patch.object(H, 'posted', no): self.assertEqual(self.settled('2026-11-01', bets)[:2], ({}, {}))
        self.assertIn('::warning::Who had added to the pages bet on by the end of 2026-10-31 cannot be told (KeyError: ', self.said)
        with mock.patch.object(H, 'posted', here): self.assertEqual(set(self.settled('2026-11-01', bets)[0]), {('b', '2026-10-31')})
        # a page that is gone pays every stake back whoever posted, so nobody needs to be told of
        bets += [{**bets[0], 'key': 'x9'}]
        with mock.patch.object(H, 'posted', no): self.assertEqual(self.settled('2026-11-01', bets)[0]['x9', '2026-10-31'], MK.GONE)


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
                    for m in l.moved:
                        self.assertIn(m.what, {'changed', 'added', 'removed', 'result', 'others'})
                        self.assertEqual([f[0] for f in m.figures if f[0] not in H.FACTORS], ['settled'] if m.what == 'result' else [], f'{key} on {l.day}')
                        self.assertEqual(bool(m.figures), m.what in ('changed', 'result'), f'{key} on {l.day}: an entry that changed names no figure')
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
        self.assertIn('ref: ${{ github.event.repository.default_branch }}', wf, 'started by hand on a branch, the job would push that branch to the default one')
        self.assertLess(wf.index('history.py --waiting'), wf.index('pip install')); self.assertLess(wf.index('pip install'), wf.index('history.py --record'))


if __name__ == '__main__':
    unittest.main()
