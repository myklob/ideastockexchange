"""A change in how Scores are counted is left out of a war of ideas, a bet on a Score and a game character (recount.py).

What is held here is one rule, looked at from every moment such a change can come: before it and after it, a war reads the
same Change, a pool is as far from the number it has to beat, and a belief's steady_score is what it was. From then on what
is filed counts as the new rule counts it. The repositories are made up, a few pages each, with commits dated by the test,
and a change in the rule multiplies every Score by a number."""
import ast, contextlib, datetime, io, json, os, re, shutil, sys, tempfile, unittest
from unittest import mock
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import history as H
import market as MK
import marks as MARKS
import recount as RC
import site_api as API
import wars as W
from test_history import Repository, FOR, AGAINST, FOUND, BENEATH
from test_intake import Runner, small_corpus
from test_market import stake
from test_views import corpus, text

BELIEF_B, POOL_B = (RC.BELIEF, 'b', ''), (RC.POOL, 'b', '2026-10-31')
MORE, MORE_BENEATH = ('b', 'argument', 'agree', 'r3'), ('r1', 'argument', 'agree', 'g1')


class TestTheTable(unittest.TestCase):

    def setUp(self): self.d = tempfile.mkdtemp(prefix='recount-')
    def tearDown(self): shutil.rmtree(self.d, ignore_errors=True)

    def text(self):
        with open(RC.path(self.d), encoding='utf-8') as fh: return fh.read()

    def test_no_table_is_no_change(self):
        self.assertEqual((RC.read(self.d), RC.read(os.path.join(self.d, 'nowhere')), RC.read('')), ({}, {}, {}))
        RC.write(self.d, {}); self.assertEqual(self.text(), ','.join(RC.COLS) + '\n', 'the table holds its heading until a change is met')
        self.assertEqual(RC.read(self.d), {})

    def test_what_is_written_reads_back_and_a_change_that_moved_nothing_is_not_written(self):
        table = {BELIEF_B: [RC.Recount('2026-09-03', 'c' * 40, 1.0, 1.5, '2026-09-04'), RC.Recount('2026-09-08', 'd' * 40, 2.0, 1.25, '2026-09-09')],
                 (RC.WAR, '7', ''): [RC.Recount('2026-09-03', 'c' * 40, -0.25, -0.5, '2026-09-04')], POOL_B: [RC.Recount('2026-09-03', 'c' * 40, 1.0, 1.5, '2026-09-04')]}
        RC.write(self.d, table); self.assertEqual(RC.read(self.d), table)
        RC.write(self.d, {**table, (RC.WAR, '8', ''): [RC.Recount('2026-09-03', 'c' * 40, 0.4, 0.4, '2026-09-04')]})
        self.assertEqual(RC.read(self.d), table); self.assertEqual(len(self.text().splitlines()), 5)

    def test_a_line_the_job_could_not_have_written_is_left_out(self):
        good = ['war,7,,2026-09-03,,1.00,1.50,2026-09-04', 'pool,b,2026-10-31,2026-09-03,,1.00,1.50,2026-09-04', 'belief,b,,2026-09-03,,1.00,1.50,2026-09-04']
        bad = ['claim,r1,,2026-09-03,,1.00,1.50,2026-09-04', 'war,,,2026-09-03,,1.00,1.50,2026-09-04', 'war,7,,soon,,1.00,1.50,2026-09-04',
               'war,7,,2026-09-03,,,1.50,2026-09-04', 'war,7,,2026-09-03,,1.00,nan,2026-09-04', 'war,7,2026-10-31,2026-09-03,,1.00,1.50,2026-09-04',
               'pool,b,,2026-09-03,,1.00,1.50,2026-09-04', 'pool,b,later,2026-09-03,,1.00,1.50,2026-09-04']
        with open(RC.path(self.d), 'w', encoding='utf-8') as fh: fh.write('\n'.join([','.join(RC.COLS)] + good + bad) + '\n')
        got = RC.read(self.d)
        self.assertEqual(set(got), {(RC.WAR, '7', ''), POOL_B, BELIEF_B}); self.assertEqual([len(rows) for rows in got.values()], [1, 1, 1])

    def test_a_second_change_on_the_same_tables_moves_the_end_of_the_line_and_not_its_start(self):
        table = {}
        RC.met(table, BELIEF_B, '2026-09-03', 'c' * 40, 1.0, 1.5, '2026-09-04')
        RC.met(table, BELIEF_B, '2026-09-03', 'c' * 40, 1.5, 1.5, '2026-09-05')
        self.assertEqual(table[BELIEF_B], [RC.Recount('2026-09-03', 'c' * 40, 1.0, 1.5, '2026-09-04')], 'a run that found nothing new changed the line')
        RC.met(table, BELIEF_B, '2026-09-03', 'c' * 40, 1.5, 0.75, '2026-09-06')
        self.assertEqual(table[BELIEF_B], [RC.Recount('2026-09-03', 'c' * 40, 1.0, 0.75, '2026-09-06')])
        RC.met(table, BELIEF_B, '2026-09-08', 'd' * 40, 2.0, 2.1, '2026-09-09')
        self.assertEqual([(r.day, r.was, r.now) for r in table[BELIEF_B]], [('2026-09-03', 1.0, 0.75), ('2026-09-08', 2.0, 2.1)])
        self.assertEqual(RC.left_out(table[BELIEF_B]), -0.15, 'two changes met on two versions are left out together, at two decimals')
        self.assertEqual(RC.left_out(()), 0.0)
        self.assertEqual(RC.as_json(table[BELIEF_B])[1], {'found': '2026-09-09', 'counted_on': '2026-09-08', 'from': 2.0, 'to': 2.1})

    def test_a_war_or_a_pool_runs_until_its_score_is_written_down(self):
        wars = W.record([], 1, 'b', '2026-09-02', '', 0.5, 3, 'ann', 1, 'c' * 40)
        wars = W.record(wars, 2, 'b', '2026-09-02', '2026-09-10', 0.5, 3, 'ann', 2)
        bets = MK.record([], 'b', 'bob', MK.ON_SCORE, 'agree', 5, None, 12, '2026-09-05', '2026-10-31', 9.0, 9, 'd' * 40)
        bets = MK.record(bets, 'b', 'ann', MK.ON_SCORE, 'agree', 5, None, 11, '2026-09-04', '2026-10-31', 0.75, 4, 'e' * 40)
        bets = MK.record(bets, 'b', 'ann', 'invest', 'agree', 5, 0.5, 13, '2026-09-04')
        on = {t.which: t for t in RC.running(wars, bets, {})}
        self.assertEqual(set(on), {(RC.WAR, '1', ''), (RC.WAR, '2', ''), POOL_B})
        self.assertEqual(on[RC.WAR, '1', ''], RC.Running((RC.WAR, '1', ''), 'b', '2026-09-02', 0.5, 'c' * 40)); self.assertEqual(on[RC.WAR, '2', ''].commit, '')
        self.assertEqual(on[POOL_B], RC.Running(POOL_B, 'b', '2026-09-04', 0.75, 'e' * 40), 'a pool is the bet that opened it, whatever order the ledger is in')
        self.assertEqual({t.which for t in RC.running(wars, bets, {('b', '2026-09-10'): 1.0})}, {(RC.WAR, '1', ''), POOL_B})
        self.assertEqual({t.which for t in RC.running(wars, bets, {('b', '2026-10-31'): MK.GONE})}, {(RC.WAR, '1', ''), (RC.WAR, '2', '')})


class TheJob(unittest.TestCase):
    """A repository of made-up tables, a rule for a Score a test can change, and the nightly job run over both."""

    def setUp(self):
        self.r = Repository(); self.addCleanup(self.r.close); self.times = 1.0; self.content = self.r.content
        real = H.measure
        def measure(content):
            v, t = real(content), self.times
            return v._replace(pages={p: s._replace(score=s.score * t, entries={k: e._replace(weight=e.weight * t) for k, e in s.entries.items()}) for p, s in v.pages.items()})
        for name, what in (('measure', measure), ('states', lambda repo, versions: iter([H._measure((repo.root, repo.ref, commits)) for _, commits in versions]))):
            p = mock.patch.object(H, name, what); p.start(); self.addCleanup(p.stop)

    def head(self): return self.r.git('rev-parse', 'HEAD')

    def score(self, page='b', commit=None):
        """The Score a page shows on a version of the tables, by the rule in force."""
        with tempfile.TemporaryDirectory() as d: return MK.shown(H.measure(self.r.repo().tables(commit or self.head(), d)).pages[page].score)

    def rule(self, at, times):
        self.times = times
        with open(os.path.join(self.r.root, 'tools', 'static-site', 'tally.py'), 'w', encoding='utf-8') as fh: fh.write(f'TIMES = {times}\n')
        return self.r.put(at, 'rule')

    def begin(self, what, at, ends='', page='b', commit=True):
        """A war (its number) or a pool ('pool'), with the Score it begins at read from the tables as they stand. Returns what
        puts it into the repository, which happens a little later than the form was read."""
        version, start, day = self.head() if commit else '', self.score(page), at[:10]
        def land(at=at):
            if what == 'pool': MK.write(self.content, MK.record(MK.read(self.content), page, 'ann', MK.ON_SCORE, 'agree', 5, None, 900 + len(MK.read(self.content)), day, ends, start, 3, version))
            else: W.write(self.content, W.record(W.read(self.content), what, page, day, ends or None, start, 3, 'ann', what, version))
            return self.r.put(at, 'begun')
        return land

    def night(self, today, at='06:12', settle=True):
        """The nightly job, and what it did and said: the record first, then the Scores bets and wars are held to."""
        with contextlib.redirect_stdout(io.StringIO()) as said:
            done = H.update(self.content, self.r.repo(), today); self.r.put(f'{today} {at}', 'record')
            if settle: MARKS.take(self.content, datetime.date.fromisoformat(today), MARKS.scores(self.r.root)); self.r.put(f'{today} {at}', 'marks')
        self.said = said.getvalue()
        return done

    def table(self): return RC.read(self.content)

    def change(self, war, today='2026-12-01'):
        """What a war's page shows as its Change."""
        table, marks = self.table(), MK.read_marks(self.content)
        row = next(w for w in W.read(self.content) if w['war'] == str(war))
        return W.reading(row, today, self.score, lambda p, d: marks.get((p, d)), lambda n: table.get((RC.WAR, n, ''), ()))['change']

    def pool(self, due='2026-10-31', page='b'):
        table, marks = self.table(), MK.read_marks(self.content)
        return MK.Book(MK.read(self.content), lambda k: 0.5, None, lambda k, d: marks.get((k, d)), None,
                       lambda k, d: RC.left_out(table.get((RC.POOL, k, d), ()))).line(page, due)

    def ahead(self, due='2026-10-31', page='b'):
        """How far a page's Score stands above the number its pool has to beat."""
        return MK.shown(self.score(page) - self.pool(due, page)['line_now'])

    def steady(self, page='b'):
        """steady_score as history.json gives it (render_site.steady_score)."""
        return MK.shown(H.read(self.content)[page][-1].score - RC.left_out(self.table().get((RC.BELIEF, page, ''), ())))


class TestAChangeDecidesNothing(TheJob):

    def begun(self):
        """A belief with a record, and a war over it, a war over one of its reasons and a pool, all begun before the last day
        recorded and moved since by what was filed."""
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')
        self.begin(1, '2026-09-02 08:00')(); self.begin(2, '2026-09-02 08:10', page='r1')(); self.begin('pool', '2026-09-02 08:20', '2026-10-31')()
        self.r.commit('2026-09-02 20:00', [FOR, FOUND, BENEATH, MORE], e1='rct'); self.night('2026-09-03')
        self.r.commit('2026-09-03 08:00', [FOR, FOUND, BENEATH, MORE, MORE_BENEATH], e1='rct')

    def test_until_the_rule_changes_the_table_holds_its_heading_only(self):
        self.begun()
        self.assertEqual(self.table(), {}); self.assertTrue(os.path.exists(RC.path(self.content)))
        self.rule('2026-09-03 09:00', 1.0)              # the code is changed and no Score is
        self.assertIsNone(self.night('2026-09-03', '09:05')); self.assertEqual(self.table(), {})

    def test_a_war_a_bet_and_a_belief_read_the_same_after_a_change_as_before_it(self):
        self.begun(); recorded = H.read_days(self.content)[-1]
        shown = lambda: (self.change(1), self.change(2), self.ahead(), self.steady())
        before, was = shown(), (self.score('b', recorded[1]), self.score('r1', recorded[1]))
        self.assertTrue(all(before[:1] + before[2:]), 'nothing had moved, so a jump would have nothing to hide in')
        now = self.score()
        self.rule('2026-09-03 09:00', 1.7); self.assertNotEqual(self.score(), now)
        self.assertNotEqual(shown()[0], before[0], 'the rule moved no Score here, so this test shows nothing')
        done = self.night('2026-09-03', '09:05')
        # what was filed since the last recorded day is counted by the rule in force, and nothing else has changed
        since = lambda page, times: MK.shown(self.score(page) - self.score(page, recorded[1]))
        self.assertEqual(shown()[3], before[3], 'the number a game keeps jumped with the rule')
        self.assertEqual((done['days'], done['again'], done['recounts']), ([], True, True))
        table = self.table()
        self.assertEqual(set(table), {BELIEF_B, (RC.WAR, '1', ''), (RC.WAR, '2', ''), POOL_B}, 'a claim nobody is at war over or has bet on takes a line')
        self.assertEqual({(r.day, r.commit, r.found) for rows in table.values() for r in rows}, {(recorded[0], recorded[1], '2026-09-03')})
        self.assertEqual([[(r.was, r.now) for r in table[k]] for k in (BELIEF_B, (RC.WAR, '1', ''), (RC.WAR, '2', ''), POOL_B)],
                         [[(was[0], self.score('b', recorded[1]))]] * 2 + [[(was[1], self.score('r1', recorded[1]))]] + [[(was[0], self.score('b', recorded[1]))]])
        # each reads what it had moved by the end of that day, by the old rule, and what has moved it since, by the new one
        starts = {w['war']: w['start'] for w in W.read(self.content)}
        self.assertEqual(self.change(1), MK.shown(was[0] - starts['1'] + since('b', 1.7)))
        self.assertEqual(self.change(2), MK.shown(was[1] - starts['2'] + since('r1', 1.7)))
        self.assertEqual(self.ahead(), self.change(1)); self.assertNotEqual(self.pool()['line_now'], self.pool()['line'])
        text = H.open_text(RC.path(self.content))
        self.assertIsNone(self.night('2026-09-03', '10:05')); self.assertEqual(H.open_text(RC.path(self.content)), text, 'the same night run twice leaves the change out twice')

    def test_what_is_filed_after_the_change_counts_as_the_new_rule_counts_it(self):
        self.begun(); self.rule('2026-09-03 09:00', 1.7); self.night('2026-09-03', '09:05')
        before, score = (self.change(1), self.ahead()), self.score()
        self.r.commit('2026-09-03 12:00', [FOR, FOUND, BENEATH, MORE], e1='rct'); moved = MK.shown(self.score() - score)
        self.assertNotEqual(moved, 0.0)
        self.assertEqual((self.change(1), self.ahead()), tuple(MK.shown(v + moved) for v in before))
        steady = self.steady(); self.night('2026-09-04')
        self.assertEqual(self.steady(), MK.shown(steady + self.score() - score + (score - self.score('b', self.table()[BELIEF_B][0].commit))))

    def test_a_second_change_is_left_out_as_well_whether_a_day_was_added_between_or_not(self):
        self.begun(); self.night('2026-09-04'); settled = lambda: (self.change(1), self.change(2), self.ahead(), self.steady())
        before = settled()
        for n, (at, times) in enumerate((('2026-09-04 09:00', 1.7), ('2026-09-04 11:00', 0.4)), 1):
            self.rule(at, times); self.night('2026-09-04', at[11:14] + '30'); self.assertEqual(settled(), before, f'change {n}')
        self.assertEqual([len(rows) for rows in self.table().values()], [1] * 4, 'two changes met on the same tables are one line')
        self.r.commit('2026-09-05 08:00', [FOR, AGAINST, FOUND, BENEATH, MORE, MORE_BENEATH], e1='rct'); self.night('2026-09-06')
        before = settled(); self.rule('2026-09-06 09:00', 2.3); self.night('2026-09-06', '09:05')
        self.assertEqual(settled(), before)
        self.assertEqual([len(rows) for rows in self.table().values()], [2] * 4)

    def test_a_change_that_is_undone_leaves_nothing_behind(self):
        self.begun(); self.night('2026-09-04'); before = self.change(1), self.ahead(), self.steady()
        self.rule('2026-09-04 09:00', 1.7); self.night('2026-09-04', '09:05'); self.assertTrue(self.table())
        self.rule('2026-09-04 10:00', 1.0); self.night('2026-09-04', '10:05')
        self.assertEqual((self.change(1), self.ahead(), self.steady()), before); self.assertEqual(self.table(), {})


class TestWhatBeganSinceTheLastRecordedDay(TheJob):
    """The record ends with yesterday, so a war or a pool begun today has no Score of its page in it. Its own tables, whose
    version it carries, are counted again."""

    def setUp(self):
        super().setUp()
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')

    def test_it_is_counted_on_the_tables_it_began_from(self):
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct')
        version, start = self.head(), self.score(); self.begin(1, '2026-09-02 09:00')(); self.begin('pool', '2026-09-02 09:10', '2026-10-31')()
        self.r.commit('2026-09-02 10:00', [FOR, FOUND, BENEATH, MORE], e1='rct')
        self.rule('2026-09-02 11:00', 1.7); self.night('2026-09-02', '11:05')
        for which in ((RC.WAR, '1', ''), POOL_B):
            self.assertEqual([(r.day, r.commit, r.was, r.now) for r in self.table()[which]][0][:1] + (version,) * (which[0] == RC.WAR), ('2026-09-02',) + (version,) * (which[0] == RC.WAR))
            self.assertEqual([(r.was, r.now) for r in self.table()[which]], [(start, self.score('b', version))], 'it was held to a day on which it had not begun')
        # both rose by what was filed since, as the new rule counts it
        self.assertEqual((self.change(1), self.ahead()), (MK.shown(self.score() - self.score('b', version)),) * 2)
        self.assertNotEqual(self.change(1), 0.0)
        # the next night adds the day, and a change after that is met on the tables of that day
        before = self.change(1), self.ahead(); self.night('2026-09-03'); self.assertEqual((self.change(1), self.ahead()), before)
        self.rule('2026-09-03 09:00', 0.4); self.night('2026-09-03', '09:05')
        self.assertEqual((self.change(1), self.ahead()), before); self.assertEqual([r.day for r in self.table()[RC.WAR, '1', '']], ['2026-09-02', '2026-09-02'])

    def test_one_that_landed_after_the_night_that_recorded_its_day_is_too(self):
        """A form read a minute before midnight is written into the repository after it, when the job may have recorded the
        day already. Its day being recorded does not say the job has seen it."""
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct'); version, start = self.head(), self.score()
        land = self.begin(1, '2026-09-02 23:59'); bet = self.begin('pool', '2026-09-02 23:59', '2026-10-31')
        self.rule('2026-09-03 00:10', 1.7); self.night('2026-09-03', '00:20'); self.assertEqual(H.read_days(self.content)[-1][0], '2026-09-02')
        land('2026-09-03 00:25'); bet('2026-09-03 00:26')
        self.assertNotEqual(self.change(1), 0.0, 'the war began by the old rule and is read by the new one, so it has to jump until the job runs')
        self.night('2026-09-04')
        self.assertEqual((self.change(1), self.ahead()), (0.0, 0.0), 'nothing was filed, and a side is ahead')
        self.assertEqual([(r.day, r.was, r.now) for r in self.table()[RC.WAR, '1', '']], [('2026-09-02', start, self.score('b', version))])
        self.rule('2026-09-04 09:00', 0.4); self.night('2026-09-04', '09:05'); self.assertEqual((self.change(1), self.ahead()), (0.0, 0.0))

    def test_a_night_with_such_a_one_waiting_is_not_a_night_with_nothing_to_do(self):
        def waiting():
            with contextlib.redirect_stdout(io.StringIO()) as said: H.main(['--waiting', '--content', self.content, '--repo', self.r.root, '--today', '2026-09-03'])
            return int(said.getvalue())
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct'); land = self.begin(1, '2026-09-02 23:59')
        self.rule('2026-09-03 00:10', 1.7); self.night('2026-09-03', '00:20'); self.assertEqual(waiting(), 0)
        land('2026-09-03 00:25'); self.assertEqual(waiting(), 1, 'a war that began before the change and landed after the job waits for somebody to file something')
        self.night('2026-09-03', '00:40'); self.assertEqual(waiting(), 0)
        self.begin(2, '2026-09-03 08:00')(); self.assertEqual(waiting(), 0, 'a war begun by the rule in force is taken for something to count')

    def test_one_that_carries_no_version_goes_on_from_the_record(self):
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct'); self.begin(1, '2026-09-02 09:00', commit=False)()
        self.rule('2026-09-02 11:00', 1.7); self.night('2026-09-02', '11:05'); self.assertNotIn((RC.WAR, '1', ''), self.table())
        self.night('2026-09-03'); before = self.change(1); self.rule('2026-09-03 09:00', 0.4); self.night('2026-09-03', '09:05')
        self.assertEqual(self.change(1), before)
        # nor does one that landed after its day was recorded have tables of its own to be counted on
        self.r.commit('2026-09-03 10:00', [FOR, FOUND, BENEATH, MORE], e1='rct'); land = self.begin(2, '2026-09-03 23:59', commit=False)
        self.night('2026-09-04', '00:20'); land('2026-09-04 00:25'); before = self.change(2); self.rule('2026-09-04 09:00', 1.3); self.night('2026-09-04', '09:05')
        self.assertEqual(self.change(2), before)

    def test_a_version_that_cannot_be_counted_is_said_and_holds_up_nothing_else(self):
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct')
        self.begin(1, '2026-09-02 09:00')()
        rows = W.record(W.read(self.content), 2, 'b', '2026-09-02', None, 0.5, 3, 'ann', 2, '0' * 40)
        W.write(self.content, W.record(rows, 3, 'b', '2026-09-02', None, 0.5, 3, 'ann', 3, self.r.broken('2026-09-02 09:30'))); self.r.put('2026-09-02 09:40', 'begun')
        self.rule('2026-09-02 11:00', 1.7); self.night('2026-09-02', '11:05')
        self.assertEqual({k for k in self.table() if k[0] == RC.WAR}, {(RC.WAR, '1', '')})
        for part in ('0' * 40 + ' cannot be counted again, so a change in the rule is not left out of war 2 (the repository has no version of that name)', 'left out of war 3 ('):
            self.assertIn(part, self.said)
        self.assertEqual(self.said.count('::warning::'), 2)


class TestWhatIsOver(TheJob):

    def test_no_later_change_touches_a_war_or_a_pool_that_is_over(self):
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')
        self.begin(1, '2026-09-02 08:00', '2026-09-03')(); self.begin('pool', '2026-09-02 08:10', '2026-09-03')(); self.begin(2, '2026-09-02 08:20')()
        self.r.commit('2026-09-03 08:00', [FOR, FOUND, BENEATH], e1='rct')
        self.rule('2026-09-03 09:00', 1.7); self.night('2026-09-03', '09:05'); self.night('2026-09-04')
        self.assertEqual(set(MK.read_marks(self.content)), {('b', '2026-09-03')})
        ended = self.change(1), self.pool('2026-09-03'), self.table()[RC.WAR, '1', ''], self.table()[RC.POOL, 'b', '2026-09-03']
        self.assertEqual(ended[1]['settled'], 'agree'); self.assertEqual(ended[0], MK.shown(ended[1]['mark'] - ended[1]['line_now']))
        self.rule('2026-09-04 09:00', 0.4); self.night('2026-09-04', '09:05')
        self.assertEqual((self.change(1), self.pool('2026-09-03'), self.table()[RC.WAR, '1', ''], self.table()[RC.POOL, 'b', '2026-09-03']), ended)
        self.assertEqual(len(self.table()[RC.WAR, '2', '']), 2, 'the war still running met no second change, so this test shows nothing')

    def test_no_score_is_written_down_until_the_change_has_been(self):
        """A Score is written down once. Taken by the new rule before the job knows what the rule did, it would decide a bet
        by the change, and nothing could put it right."""
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')
        self.begin(1, '2026-09-02 08:00', '2026-09-03')(); self.begin(2, '2026-09-02 08:10', '2026-09-03', page='r1')()
        self.night('2026-09-03'); self.rule('2026-09-03 23:00', 1.7); both = [('b', '2026-09-03'), ('r1', '2026-09-03')]
        def settle():
            with contextlib.redirect_stdout(io.StringIO()) as said: return MARKS.take(self.content, datetime.date(2026, 9, 4), MARKS.scores(self.r.root)), said.getvalue()
        got, said = settle()
        self.assertEqual((got, MK.read_marks(self.content)), ([], {})); self.assertIn('How Scores are counted has changed since the record of them was last written', said)
        self.assertEqual(said.count('::warning::'), 1, 'one reason is given once'); self.assertEqual(MARKS.waiting(self.content, datetime.date(2026, 9, 4)), both)
        self.night('2026-09-04', settle=False)
        self.assertEqual(settle(), ([(k, d, self.score(k)) for k, d in both], '')); self.assertEqual((self.change(1), self.change(2)), (0.0, 0.0), 'nothing was filed, and the rule decided a war')

    def test_a_last_day_nobody_can_read_does_not_say_the_rule_is_the_same(self):
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')
        self.assertTrue(H.up_to_date(self.content, self.r.repo()))
        with mock.patch.object(H, '_measure', return_value='KeyError: claim'): self.assertFalse(H.up_to_date(self.content, self.r.repo()))
        with tempfile.TemporaryDirectory() as d: self.assertTrue(H.up_to_date(d, self.r.repo()), 'with no day recorded there is none to be behind')

    def test_a_belief_that_is_gone_or_new_takes_the_line_it_should(self):
        self.r.commit('2026-09-01 09:00', [FOR, FOUND, ('n', 'argument', 'agree', 'r4')], kinds=('n',), e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')
        self.r.commit('2026-09-02 09:00', [FOR, FOUND, ('g1', 'argument', 'agree', 'x2')], kinds=('g1',), e1='rct'); self.night('2026-09-03')
        self.assertIsNone(H.read(self.content)['n'][-1].score, 'the belief that was taken off is not recorded as gone')
        self.rule('2026-09-03 09:00', 1.7); self.night('2026-09-03', '09:05')
        self.assertEqual({k[1] for k in self.table()}, {'b', 'g1'}, 'a belief that is gone met the change, or one filed on the last day did not')


class TestTheJobPutsItOnTheSite(TheJob):

    def test_the_table_is_committed_with_the_record_and_said_to_be_when_it_is_all_there_is(self):
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')
        log = []
        def record(today):
            log.clear()
            with contextlib.redirect_stdout(io.StringIO()):
                done = H.record(self.content, self.r.repo(), today, run=lambda args, cwd=None: (log.append(list(args)), (0, ''))[1], root=self.r.root)
            return done, [a[3] for a in log if a[:2] == ['git', 'commit']]
        # a war that landed after the job had met the change: no day is added and no line of the record moves
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct'); land = self.begin(1, '2026-09-02 23:59'); self.rule('2026-09-03 00:10', 1.7); self.night('2026-09-03', '00:20')
        land('2026-09-03 00:25')
        self.assertEqual(record('2026-09-03'), (dict(days=[], again=False, recounts=True), ['Write down what a change in how Scores are counted did']))
        self.assertIn([RC.path(self.content)], [a[-1:] for a in log if a[:2] == ['git', 'add']]); self.assertIn(['gh', 'workflow', 'run', 'pages.yml', '--ref', 'master'], log)
        self.r.put('2026-09-03 06:00', 'record'); self.assertEqual(record('2026-09-03'), (None, []))

    def test_the_job_runs_when_the_rule_may_have_changed_and_settles_nothing_before_the_record_is_right(self):
        with open(os.path.join(HERE, '..', '..', '.github', 'workflows', 'marks.yml'), encoding='utf-8') as fh: wf = fh.read()
        when, steps = wf[wf.index('\non:'):wf.index('\npermissions:')], wf[wf.index('    steps:'):]
        self.assertRegex(when, r"push:\n\s+branches: \[master\]\n\s+paths:\n\s+- 'tools/static-site/\*\.py'\n\s+- '!tools/static-site/test_\*\.py'\n")
        self.assertIn('cron:', when); self.assertIn('workflow_dispatch:', when)
        self.assertLess(steps.index('history.py --record'), steps.index('marks.py --record'))
        self.assertNotRegex(steps, r'always\(\)|cancelled\(\)|failure\(\)|continue-on-error', 'a Score is written down though the record could not be brought up to date')
        self.assertIn('group: marks', wf); self.assertIn('cancel-in-progress: false', wf)


class TestThePagesLeaveItOut(unittest.TestCase):
    """The same tables built with and without what a change in the rule did. Wars: 31, which has met two changes; 32, over at
    a Score its day had; 33, which has met none. Pools: one on b settled the other way than it would have been had the change
    counted, one on r1 that ends exactly at the line the change moved, and one on a still open. Beliefs: a has a record and has met
    a change, b has a record and has met none, and n was taken off the tables and filed again, so its record says gone."""

    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.RS = RS
        cls.with_, cls.without = corpus(), corpus()
        pages, edges = RS.IT.read_csv(cls.with_)[:2]
        pages.append(dict(key='n', kind='belief', text='Cities should bury their power lines.', topic='t'))
        c0 = RS.Corpus(cls.with_, 'x'); cls.sa = MK.shown(RS.score_value(c0, c0.tabs['a'])); n = len(edges)
        line = lambda day, was, now: RC.Recount(day, 'c' * 40, was, now, '2020-05-01')
        wars = W.record([], 31, 'a', '2020-01-01', '', cls.sa - 1.75, n, 'ann', 31)
        wars = W.record(wars, 32, 'b', '2020-01-01', '2020-06-30', 0.10, n, 'ann', 32)
        wars = W.record(wars, 33, 'r1', '2020-01-01', '', 0.0, n, 'ann', 33)
        bets = lambda key, due, line, *who: [dict(key=key, login=l, kind=MK.ON_SCORE, side=s, amount=a, price=None, issue=str(i), date='2020-01-02', due=due, line=line, rows=n, commit=None)
                                             for i, (l, s, a) in enumerate(who, 40 if key == 'b' else 50 if key == 'r1' else 60)]
        cls.table = {(RC.WAR, '31', ''): [line('2020-02-01', 1.00, 3.50), line('2020-03-01', 3.00, 2.50)], (RC.WAR, '32', ''): [line('2020-02-01', 0.50, -0.13)],
                     (RC.POOL, 'b', '2020-06-30'): [line('2020-02-01', 0.25, 1.75)], (RC.POOL, 'r1', '2020-06-30'): [line('2020-02-01', 0.25, 0.75)],
                     (RC.POOL, 'a', '2099-12-31'): [line('2020-02-01', 2.00, 1.40)], (RC.BELIEF, 'a', ''): [line('2020-02-01', 1.00, 1.75)]}
        record = [('2020-02-01', 'a', 1.75, []), ('2020-03-01', 'a', 2.0, [H.Part(0.25, 'added', 'r1', 'for')]), ('2020-02-01', 'b', -0.4, []), ('2020-02-01', 'n', 0.5, []), ('2020-03-01', 'n', None, [])]
        for d in (cls.with_, cls.without):
            RS.IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Cities')])
            W.write(d, wars); H.write(d, record, [('2020-02-01', 'c' * 40, n), ('2020-03-01', 'd' * 40, n)])
            MK.write(d, bets('b', '2020-06-30', 0.25, ('u1', 'agree', 30.0), ('u2', 'disagree', 70.0)) + bets('r1', '2020-06-30', 0.25, ('u1', 'agree', 5.0), ('u2', 'disagree', 5.0))
                     + bets('a', '2099-12-31', 2.0, ('u1', 'agree', 8.0)))
            MK.write_marks(d, {('b', '2020-06-30'): 1.47, ('r1', '2020-06-30'): 0.75}, {('b', '2020-06-30'): '2020-07-01', ('r1', '2020-06-30'): '2020-07-01'})
        RC.write(cls.with_, cls.table)
        cls.out_w, cls.out_n = tempfile.mkdtemp(prefix='recount-w-'), tempfile.mkdtemp(prefix='recount-n-')
        cls.cw, cls.broken_w = RS.build(cls.with_, cls.out_w); cls.cn, cls.broken_n = RS.build(cls.without, cls.out_n)

    @classmethod
    def tearDownClass(cls):
        for d in ('with_', 'without', 'out_w', 'out_n'): shutil.rmtree(getattr(cls, d, ''), ignore_errors=True)

    def page(self, name, out=None):
        with open(os.path.join(out or self.out_w, name), encoding='utf-8') as fh: return fh.read()

    def data(self, name, out=None): return json.loads(self.page(API.DIR + name, out))

    def numbers(self, name):
        m = re.search(r'<dl\b[^>]*class="readout"[^>]*>(.*?)</dl>', self.page(name), re.S); self.assertIsNotNone(m, name)
        return dict(re.findall(r'<dt>(.*?)</dt><dd>(.*?)</dd>', m.group(1), re.S))

    def test_no_number_of_a_page_moves(self):
        self.assertEqual((self.broken_w, self.broken_n), ([], []))
        self.assertEqual((self.cw.recounts, self.cn.recounts), (self.table, {}))
        for pid in self.cw.specs:
            self.assertEqual(self.cw.truth(pid), self.cn.truth(pid), self.cw.key[pid])
            if self.cw.kind(pid) in ('belief', 'claim'): self.assertEqual(self.cw.score(pid), self.cn.score(pid), self.cw.key[pid])
        self.assertEqual(self.page('p/a.json'), self.page('p/a.json', self.out_n)); self.assertEqual(self.data('beliefs.json'), self.data('beliefs.json', self.out_n))

    def test_a_wars_page_shows_the_change_in_the_rule_and_leaves_it_out(self):
        got = self.numbers('w/31.html')
        self.assertEqual(list(got), ['Score at the start', 'Score', 'Rule change', 'Change', 'Player strength'])
        self.assertEqual((got['Rule change'], got['Change'], got['Player strength']),
                         ('+2.00, left out of Change', '-0.25', f'{W.BASE - 25:,} for and {W.BASE + 25:,} against'), 'the Score is 1.75 above its start, and the rule put it up by 2.00')
        got = self.numbers('w/32.html')
        self.assertEqual((got['Score at the end'], got['Rule change'], got['Change']), ('+1.47', '-0.63, left out of Change', '+2.00'))
        self.assertNotIn('Rule change', self.page('w/33.html'), 'a war that has met no change says something about one')
        self.assertNotIn('Rule change', self.page('w/31.html', self.out_n))

    def test_the_list_of_wars_says_so_under_the_war(self):
        h = self.page('wars.html')
        under = {n: text(s) for n, s in re.findall(r'<div class="src"><a href="w/(\d+)\.html">War \d+</a>(.*?)</div>', h, re.S)}
        self.assertEqual(set(under), {'31', '32', '33'})
        self.assertIn('Rule change +2.00, left out of Change', under['31']); self.assertNotIn('Rule change', under['33'])
        self.assertRegex(h, r'<td>-0\.25</td><td class="sc">' + f'{W.BASE - 25:,} for')

    def test_a_program_that_applies_the_rule_to_the_file_gets_the_strength_in_it(self):
        rule = W.rule_json(); self.assertIn('rule_changes', rule['formula'])
        for war in ('31', '32', '33'):
            j = self.data(f'wars/{war}.json')
            self.assertEqual(j['rule_changes'], RC.as_json(self.table.get((RC.WAR, war, ''), ())))
            change = round(j['score'] - j['score_at_start'] - sum(c['to'] - c['from'] for c in j['rule_changes']), 2)
            self.assertEqual(j['change'], change, war)
            gained = round(rule['per_point'] * change)
            self.assertEqual(j['player_strength'], {'for': max(rule['floor'], rule['base'] + gained), 'against': max(rule['floor'], rule['base'] - gained)})
        self.assertEqual([len(self.data(f'wars/{w}.json')['rule_changes']) for w in ('31', '32', '33')], [2, 1, 0])

    def test_a_pool_is_held_to_the_line_the_change_moved(self):
        book = self.RS.book_of(self.cw); p, before = book.line('b', '2020-06-30'), self.RS.book_of(self.cn).line('b', '2020-06-30')
        self.assertEqual((p['line'], p['line_now'], p['mark'], p['settled'], before['settled']), (0.25, 1.75, 1.47, 'disagree', 'agree'))
        self.assertAlmostEqual(book.accounts['u2']['won'], 30.0); self.assertEqual(book.line('r1', '2020-06-30')['settled'], 'returned')
        done = re.search(r'<section id="scored">.*?</section>', self.page('bets.html'), re.S).group(0)
        rows = {re.search(r'href="p/([a-z0-9]+)\.html"', r).group(1): r for r in re.findall(r'<tr><td class="t">.*?</tr>', done, re.S)}
        self.assertEqual(set(rows), {'b', 'r1'})
        self.assertIn('A rule change moved the question to +1.75. Paid out: 100 to the side that said lower.', text(rows['b']))
        self.assertRegex(rows['b'], r'<td>\+0\.25</td><td>\+1\.47</td>')
        self.assertIn('A rule change moved the question to +0.75. The Score was exactly that, so every stake was returned.', text(rows['r1']))
        self.assertNotIn('rule change', text(self.page('bets.html', self.out_n)).lower())

    def test_an_open_pool_names_the_number_it_has_to_beat_now_and_the_one_it_opened_at(self):
        self.assertIn('higher than +1.40 (+2.00 before a rule change) on 2099-12-31', text(self.page('p/a.html')))
        self.assertIn('higher than +2.00 on 2099-12-31', text(self.page('p/a.html', self.out_n)))
        open_ = re.search(r'<section id="scores">.*?</section>', self.page('bets.html'), re.S).group(0)
        self.assertIn('A rule change moved the question to +1.40.', text(open_)); self.assertRegex(open_, r'<td>2099-12-31</td><td>\+2\.00</td>')

    def test_a_game_reads_a_score_no_change_has_moved(self):
        got = {b['key']: b for b in self.data('history.json')['beliefs']}
        self.assertEqual({k: got[k]['steady_score'] for k in ('a', 'b', 'n')}, {'a': 1.25, 'b': -0.4, 'n': None}, 'the last Score recorded, less the 0.75 the rule put a up by')
        self.assertEqual({b['key']: b['steady_score'] for b in self.data('history.json', self.out_n)['beliefs']}['a'], 2.0)
        self.assertEqual(got['a']['scores'][-1], {'day': '2020-03-01', 'score': 2.0}, 'the record itself is counted by the rule in force and is left as it is')

    def test_every_change_is_published_and_the_method_page_says_how_it_is_found(self):
        self.assertEqual(RC.read(os.path.join(self.out_w, 'data')), self.table)
        self.assertEqual(self.page('data/recounts.csv', self.out_n), ','.join(RC.COLS) + '\n', 'the method page links a file that is not there until a change is met')
        m = self.page('method.html')
        self.assertIn('id="recounts"', m); self.assertGreaterEqual(m.count('href="data/recounts.csv"'), 1); self.assertIn('href="#recounts"', m)
        for name in ('api.html', self.RS.GUIDE.PAGE): self.assertIn('method.html#recounts', self.page(name), name)

    def test_the_pages_that_say_so_speak_as_plainly_as_the_rest(self):
        import test_render as TR
        speak = TR.TestThePagesSpeakPlainly
        for name in ('w/31.html', 'w/32.html', 'wars.html', 'bets.html', 'p/a.html', 'api.html'):
            seen = speak._visible(self.page(name)).lower()
            for word in speak.BANNED + ('row', 'rows', 'recount', 'recounts'):
                if word in ('recount', 'recounts') and name == 'api.html': continue
                self.assertNotRegex(seen, rf'\b{word}\b', f'{name} says {word!r}')
            self.assertNotIn('\u2014', seen, name)


class TestABetPlacedAfterAChange(unittest.TestCase):

    def setUp(self):
        self.content, self.root = small_corpus(), tempfile.mkdtemp(prefix='recount-root-')
        self.addCleanup(shutil.rmtree, self.content, ignore_errors=True); self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)

    def bet(self, number, login, side, version):
        import intake as K
        r = Runner(say={('git', 'rev-parse', 'HEAD'): version + '\n'})
        done = K.process(stake(kind='score', side=side, amount='25', number=number, login=login), content=self.content, run=r, root=self.root)
        return done, next(a[a.index('--body') + 1] for a in r.ran('gh', 'issue', 'comment')), next(a[a.index('-m') + 1] for a in r.ran('git', 'commit'))

    def test_the_first_bet_writes_down_the_tables_its_line_was_counted_from_and_the_next_copies_them(self):
        self.bet(31, 'ann', 'higher', 'c' * 40); self.bet(32, 'bob', 'lower', 'd' * 40)
        self.assertEqual([(b['login'], b['commit']) for b in MK.read(self.content)], [('ann', 'c' * 40), ('bob', 'c' * 40)])

    def test_the_answer_names_the_number_the_pool_has_to_beat_now(self):
        done, said, _ = self.bet(31, 'ann', 'higher', 'c' * 40); line = MK.read(self.content)[0]['line']
        self.assertIn(f'will be higher than {line:+.2f} on 2026-10-31', said)
        RC.write(self.content, {(RC.POOL, 'a', '2026-10-31'): [RC.Recount('2026-09-29', 'c' * 40, line, line + 1.5, '2026-09-30')]})
        done, said, message = self.bet(32, 'bob', 'lower', 'd' * 40)
        self.assertEqual(done['did'], 'stake')
        self.assertIn(f'will be lower than {line + 1.5:+.2f} on 2026-10-31', said); self.assertIn(f'If the Score reads {line + 1.5:+.2f} that day', said)
        self.assertIn(f'ends lower than {line + 1.5:+.2f} on 2026-10-31', message)
        self.assertEqual({b['line'] for b in MK.read(self.content)}, {line}, 'the ledger keeps the line the pool opened at, and what moved it stands in its own table')


class TestNoScoreReadsIt(unittest.TestCase):

    def test_no_scorer_imports_the_module_or_names_its_table(self):
        for name in ('score_reference', 'evidence', 'confidence', 'tally', 'sensitivity', 'reasonrank', 'similarity', 'integrity', 'conformance', 'views', 'predictions',
                     'ise_tables', 'outcome', 'score_rules', 'engagement', 'exchanges', 'claim_types', 'standalone', 'fallacy', 'publish', 'personal', 'market', 'wars', 'site_api'):
            with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: tree = ast.parse(fh.read())
            used = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
            self.assertNotIn('recount', used, f'{name}.py imports what a change in the rule did')
            said = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and '\n' not in n.value]
            self.assertFalse([s for s in said if RC.FILE in s], f'{name}.py names the table')

    def test_the_module_reads_nothing_but_the_ledger_beside_it(self):
        with open(os.path.join(HERE, 'recount.py'), encoding='utf-8') as fh: tree = ast.parse(fh.read())
        used = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertEqual(used, {'collections', 'csv', 'os', 'market'})


if __name__ == '__main__':
    unittest.main()
