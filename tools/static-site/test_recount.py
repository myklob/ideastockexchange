"""A change in how Scores are counted is left out of a war of ideas, a bet on a Score and a game character (recount.py).

What is held here is one rule, looked at from every moment such a change can come: before it and after it, a war reads the
same Change, a pool is as far from the number it has to beat, and a belief's steady_score is what it was. From then on what
is filed counts as the new rule counts it. The repositories are made up, a few pages each, with commits dated by the test,
and a change in the rule multiplies every Score by a number."""
import ast, contextlib, datetime, io, json, os, re, shutil, subprocess, sys, tempfile, types, unittest
from unittest import mock
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import history as H
import intake as K
import market as MK
import marks as MARKS
import recount as RC
import site_api as API
import wars as W
from test_history import Repository, FOR, AGAINST, FOUND, BENEATH
from test_intake import Runner, small_corpus
from test_market import stake
from test_views import corpus, text
from test_wars import start as war_form

BELIEF_B, POOL_B = RC.belief('b'), RC.pool('b', '2026-10-31', 'e' * 40)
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
                 RC.war(7): [RC.Recount('2026-09-03', 'c' * 40, -0.25, -0.5, '2026-09-04')], POOL_B: [RC.Recount('2026-09-03', 'c' * 40, 1.0, 1.5, '2026-09-04')]}
        RC.write(self.d, table); self.assertEqual(RC.read(self.d), table)
        RC.write(self.d, {**table, RC.war(8): [RC.Recount('2026-09-03', 'c' * 40, 0.4, 0.4, '2026-09-04')]})
        self.assertEqual(RC.read(self.d), table); self.assertEqual(len(self.text().splitlines()), 5)

    def test_a_line_the_job_could_not_have_written_is_left_out(self):
        v = 'e' * 40
        good = ['war,7,,,2026-09-03,,1.00,1.50,2026-09-04', f'pool,b,2026-10-31,{v},2026-09-03,,1.00,1.50,2026-09-04', 'belief,b,,,2026-09-03,,1.00,1.50,2026-09-04']
        bad = ['claim,r1,,,2026-09-03,,1.00,1.50,2026-09-04', 'war,,,,2026-09-03,,1.00,1.50,2026-09-04', 'war,7,,,soon,,1.00,1.50,2026-09-04',
               'war,7,,,2026-09-03,,,1.50,2026-09-04', 'war,7,,,2026-09-03,,1.00,nan,2026-09-04', 'war,7,2026-10-31,,2026-09-03,,1.00,1.50,2026-09-04',
               f'war,7,,{v},2026-09-03,,1.00,1.50,2026-09-04', 'pool,b,,,2026-09-03,,1.00,1.50,2026-09-04', 'pool,b,later,,2026-09-03,,1.00,1.50,2026-09-04']
        with open(RC.path(self.d), 'w', encoding='utf-8') as fh: fh.write('\n'.join([','.join(RC.COLS)] + good + bad) + '\n')
        got = RC.read(self.d)
        self.assertEqual(set(got), {RC.war(7), POOL_B, BELIEF_B}); self.assertEqual([len(rows) for rows in got.values()], [1, 1, 1])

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
        # one met on tables it was counted on before, but not since the change after that one, is a line of its own
        RC.met(table, BELIEF_B, '2026-09-03', 'c' * 40, 0.9, 1.4, '2026-09-10')
        self.assertEqual([(r.was, r.now) for r in table[BELIEF_B]], [(1.0, 0.75), (2.0, 2.1), (0.9, 1.4)]); self.assertEqual(RC.left_out(table[BELIEF_B]), 0.35)

    def test_one_counted_on_its_own_tables_has_that_line_alone(self):
        table = {}
        RC.met(table, RC.war(7), '2026-09-05', 'd' * 40, 1.0, 1.5, '2026-09-06')
        RC.whole(table, RC.war(7), '2026-09-02', 'c' * 40, 0.5, 0.9, '2026-09-07'); self.assertEqual(table[RC.war(7)], [RC.Recount('2026-09-02', 'c' * 40, 0.5, 0.9, '2026-09-07')])
        RC.whole(table, RC.war(7), '2026-09-02', 'c' * 40, 0.5, 0.9, '2026-09-08'); self.assertEqual(table[RC.war(7)][0].found, '2026-09-07', 'a run that found nothing new changed the line')
        RC.whole(table, RC.war(7), '2026-09-02', 'c' * 40, 0.5, 0.2, '2026-09-09'); self.assertEqual(table[RC.war(7)], [RC.Recount('2026-09-02', 'c' * 40, 0.5, 0.2, '2026-09-09')])

    def test_a_war_or_a_pool_runs_until_its_score_is_written_down(self):
        wars = W.record([], 1, 'b', '2026-09-02', '', 0.5, 3, 'ann', 1, 'c' * 40)
        wars = W.record(wars, 2, 'b', '2026-09-02', '2026-09-10', 0.5, 3, 'ann', 2)
        bets = MK.record([], 'b', 'bob', MK.ON_SCORE, 'agree', 5, None, 12, '2026-09-05', '2026-10-31', 9.0, 9, 'd' * 40)
        bets = MK.record(bets, 'b', 'ann', MK.ON_SCORE, 'agree', 5, None, 11, '2026-09-04', '2026-10-31', 0.75, 4, 'e' * 40)
        bets = MK.record(bets, 'b', 'ann', 'invest', 'agree', 5, 0.5, 13, '2026-09-04')
        on = {t.which: t for t in RC.running(wars, bets, {})}
        self.assertEqual(set(on), {RC.war(1), RC.war(2), POOL_B})
        self.assertEqual(on[RC.war(1)], RC.Running(RC.war(1), 'b', '2026-09-02', 0.5, 'c' * 40)); self.assertEqual(on[RC.war(2)].commit, '')
        self.assertEqual(on[POOL_B], RC.Running(POOL_B, 'b', '2026-09-04', 0.75, 'e' * 40), 'a pool is the bet that opened it, whatever order the ledger is in')
        self.assertEqual({t.which for t in RC.running(wars, bets, {('b', '2026-09-10'): 1.0})}, {RC.war(1), POOL_B})
        self.assertEqual({t.which for t in RC.running(wars, bets, {('b', '2026-10-31'): MK.GONE})}, {RC.war(1), RC.war(2)})


class TheJob(unittest.TestCase):
    """A repository of made-up tables, a rule for a Score a test can change, and the nightly job run over both."""

    def setUp(self):
        self.r = Repository(); self.addCleanup(self.r.close); self.times, self.refused = 1.0, ''; self.content = self.r.content
        real = H.measure
        def measure(content):
            v, t = real(content), self.times
            if self.refused in v.pages: raise KeyError('claim')
            return v._replace(pages={p: s._replace(score=s.score * t, entries={k: e._replace(weight=e.weight * t) for k, e in s.entries.items()}) for p, s in v.pages.items()})
        for name, what in (('measure', measure), ('states', lambda repo, versions: iter([H._measure((repo.root, repo.ref, commits)) for _, commits in versions]))):
            p = mock.patch.object(H, name, what); p.start(); self.addCleanup(p.stop)

    def head(self): return self.r.git('rev-parse', 'HEAD')

    def score(self, page='b', commit=None):
        """The Score a page shows on a version of the tables, by the rule in force."""
        with tempfile.TemporaryDirectory() as d: return MK.shown(H.measure(self.r.repo().tables(commit or self.head(), d)).pages[page].score)

    def rule(self, at, times, refused=''):
        """The site's code changes: every Score is multiplied by `times`, and tables that hold the page `refused` cannot be read."""
        self.times, self.refused = times, refused
        with open(os.path.join(self.r.root, 'tools', 'static-site', 'tally.py'), 'w', encoding='utf-8') as fh: fh.write(f'TIMES = {times}\n')
        return self.r.put(at, 'rule')

    def begin(self, what, at, ends='', page='b', commit=True, issue=None):
        """A war (its number) or a pool ('pool') whose form was sent at `at`, with the Score it begins at read from the tables as
        they stand. Returns what puts it into the repository, which happens a little later than the form was read."""
        version, start, day = self.head() if commit else '', self.score(page), K.Git(K.subprocess_runner, self.r.root).day(at[:10])
        def land(at=at):
            if what == 'pool': MK.write(self.content, MK.record(MK.read(self.content), page, 'ann', MK.ON_SCORE, 'agree', 5, None, issue or 900 + len(MK.read(self.content)), day, ends, start, 3, version))
            else: W.write(self.content, W.record(W.read(self.content), what, page, day, ends or None, start, 3, 'ann', what, version))
            return self.r.put(at, 'begun')
        return land

    def join(self, at, issue, page='b', due='2026-10-31'):
        """A second bet in an open pool, which copies what the pool opened at."""
        p = self.pool(due, page)
        MK.write(self.content, MK.record(MK.read(self.content), page, 'bob', MK.ON_SCORE, 'disagree', 5, None, issue, at[:10], due, p['line'], p['opened_at'], p['commit'], p['opened']))
        return self.r.put(at, 'joined')

    def waiting(self, today, *more):
        with contextlib.redirect_stdout(io.StringIO()) as said: H.main(['--waiting', '--content', self.content, '--repo', self.r.root, '--today', today, *more])
        return int(said.getvalue())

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
        return W.reading(row, today, self.score, lambda p, d: marks.get((p, d)), lambda n: table.get(RC.war(n), ()))['change']

    def pool(self, due='2026-10-31', page='b'):
        table, marks = self.table(), MK.read_marks(self.content)
        return MK.Book(MK.read(self.content), lambda k: 0.5, None, lambda k, d: marks.get((k, d)), None,
                       lambda k, d, v: RC.left_out(table.get(RC.pool(k, d, v), ()))).line(page, due)

    def pool_b(self, due='2026-10-31'): return RC.pool('b', due, self.pool(due)['commit'])

    def ahead(self, due='2026-10-31', page='b'):
        """How far a page's Score stands above the number its pool has to beat."""
        return MK.shown(self.score(page) - self.pool(due, page)['line_now'])

    def steady(self, page='b'):
        """steady_score as history.json gives it (render_site.steady_score)."""
        return MK.shown(H.read(self.content)[page][-1].score - RC.left_out(self.table().get(RC.belief(page), ())))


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
        self.assertEqual(set(table), {BELIEF_B, RC.war(1), RC.war(2), self.pool_b()}, 'a claim nobody is at war over or has bet on takes a line')
        self.assertEqual({(r.day, r.commit, r.found) for rows in table.values() for r in rows}, {(recorded[0], recorded[1], '2026-09-03')})
        self.assertEqual([[(r.was, r.now) for r in table[k]] for k in (BELIEF_B, RC.war(1), RC.war(2), self.pool_b())],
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
        for which in (RC.war(1), self.pool_b()):
            self.assertEqual([(r.day, r.commit, r.was, r.now) for r in self.table()[which]][0][:1] + (version,) * (which[0] == RC.WAR), ('2026-09-02',) + (version,) * (which[0] == RC.WAR))
            self.assertEqual([(r.was, r.now) for r in self.table()[which]], [(start, self.score('b', version))], 'it was held to a day on which it had not begun')
        # both rose by what was filed since, as the new rule counts it
        self.assertEqual((self.change(1), self.ahead()), (MK.shown(self.score() - self.score('b', version)),) * 2)
        self.assertNotEqual(self.change(1), 0.0)
        # the next night adds the day, and a change after that is met on the tables of that day
        before = self.change(1), self.ahead(); self.night('2026-09-03'); self.assertEqual((self.change(1), self.ahead()), before)
        self.rule('2026-09-03 09:00', 0.4); self.night('2026-09-03', '09:05')
        self.assertEqual((self.change(1), self.ahead()), before); self.assertEqual([r.day for r in self.table()[RC.war(1)]], ['2026-09-02', '2026-09-02'])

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
        self.assertEqual([(r.day, r.was, r.now) for r in self.table()[RC.war(1)]], [('2026-09-02', start, self.score('b', version))])
        self.rule('2026-09-04 09:00', 0.4); self.night('2026-09-04', '09:05'); self.assertEqual((self.change(1), self.ahead()), (0.0, 0.0))

    def test_a_night_with_such_a_one_waiting_is_not_a_night_with_nothing_to_do(self):
        waiting = lambda: self.waiting('2026-09-03')
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct'); land = self.begin(1, '2026-09-02 23:59')
        self.rule('2026-09-03 00:10', 1.7); self.night('2026-09-03', '00:20'); self.assertEqual(waiting(), 0)
        land('2026-09-03 00:25'); self.assertEqual(waiting(), 1, 'a war that began before the change and landed after the job waits for somebody to file something')
        self.night('2026-09-03', '00:40'); self.assertEqual(waiting(), 0)
        self.begin(2, '2026-09-03 08:00')(); self.assertEqual(waiting(), 0, 'a war begun by the rule in force is taken for something to count')

    def test_one_that_carries_no_version_goes_on_from_the_record(self):
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct'); self.begin(1, '2026-09-02 09:00', commit=False)()
        self.rule('2026-09-02 11:00', 1.7); self.night('2026-09-02', '11:05'); self.assertNotIn(RC.war(1), self.table())
        self.night('2026-09-03'); before = self.change(1); self.rule('2026-09-03 09:00', 0.4); self.night('2026-09-03', '09:05')
        self.assertEqual(self.change(1), before)
        # nor does one that landed after its day was recorded have tables of its own to be counted on
        self.r.commit('2026-09-03 10:00', [FOR, FOUND, BENEATH, MORE], e1='rct'); land = self.begin(2, '2026-09-03 23:59', commit=False)
        self.night('2026-09-04', '00:20'); land('2026-09-04 00:25'); before = self.change(2); self.rule('2026-09-04 09:00', 1.3); self.night('2026-09-04', '09:05')
        self.assertEqual(self.change(2), before)

    def test_one_whose_own_tables_cannot_be_counted_is_read_from_the_record_and_said(self):
        recorded = H.read_days(self.content)[-1]; self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct')
        self.begin(1, '2026-09-02 09:00')(); was = self.score('b', recorded[1])
        W.write(self.content, W.record(W.read(self.content), 2, 'b', '2026-09-02', None, 0.5, 3, 'ann', 2, self.r.broken('2026-09-02 09:30'))); self.r.put('2026-09-02 09:40', 'begun')
        self.rule('2026-09-02 11:00', 1.7); self.night('2026-09-02', '11:05')
        self.assertEqual([(r.was, r.now) for r in self.table()[RC.war(2)]], [(was, self.score('b', recorded[1]))])
        self.assertNotEqual(self.table()[RC.war(1)], self.table()[RC.war(2)], 'both are read from the record, so this test shows nothing')
        self.assertIn('The tables war 2 began from cannot be counted again', self.said); self.assertEqual(self.said.count('::warning::'), 1)

    def test_the_record_is_not_asked_about_a_change_it_was_counted_after(self):
        """Read before a change and landed after the job had met it. The code of the change after that cannot read the tables the two
        began from, and the record says what the second change did and nothing of the first, which would stay in both."""
        rows = [FOR, FOUND, BENEATH]; self.r.commit('2026-09-02 08:00', rows + [('n', 'argument', 'agree', 'r4')], kinds=('n',), e1='rct')
        lands = self.begin(1, '2026-09-02 08:10'), self.begin('pool', '2026-09-02 08:20', '2026-10-31'); self.r.commit('2026-09-02 09:00', rows, e1='rct')
        self.rule('2026-09-02 10:00', 1.7); self.night('2026-09-02', '10:05'); [land(f'2026-09-02 10:1{i}') for i, land in enumerate(lands)]
        self.rule('2026-09-02 11:00', 0.4, refused='n')
        with self.assertRaisesRegex(H.Stopped, r'cannot be told for war 1 \([0-9a-f]{40}: KeyError.*, pool b 2026-10-31 \('): self.night('2026-09-02', '11:05')
        self.rule('2026-09-02 12:00', 0.4); self.night('2026-09-02', '12:05'); self.assertEqual((self.change(1), self.ahead()), (0.0, 0.0), 'nothing was filed, and a side is ahead')

    def test_code_that_moves_no_score_stops_nothing_though_it_cannot_read_the_tables_a_war_began_from(self):
        rows = [FOR, FOUND, BENEATH]; self.r.commit('2026-09-02 08:00', rows + [('n', 'argument', 'agree', 'r4')], kinds=('n',), e1='rct')
        self.begin(1, '2026-09-02 08:10')(); self.begin('pool', '2026-09-02 08:20', '2026-10-31')(); self.r.commit('2026-09-02 09:00', rows, e1='rct')
        self.rule('2026-09-02 11:00', 1, refused='n'); self.assertGreater(self.waiting('2026-09-02'), 0, 'the job does not look, so this test shows nothing')
        self.assertIsNone(self.night('2026-09-02', '11:05')); self.assertEqual((self.table(), self.change(1), self.ahead()), ({}, 0.0, 0.0))

    def test_a_change_put_back_leaves_nothing_behind(self):
        """The code is again what it was when both began, to the letter, so nothing in it says that it has changed since. What was
        written down for the change that came between has to go, or it would decide both."""
        for i, recorded in enumerate((False, True)):
            war, due, day = 1 + i, f'2026-1{i}-30', f'2026-09-0{2 + 2 * i}'
            self.r.commit(f'{day} 07:00', [FOR, FOUND, BENEATH] + [MORE] * i, e1='rct'); self.begin(war, f'{day} 08:00')(); self.begin('pool', f'{day} 08:10', due)()
            if recorded: day = f'2026-09-0{3 + 2 * i}'; self.night(day, '06:12')
            self.rule(f'{day} 09:00', 1.7); self.night(day, '09:05'); self.assertTrue({RC.war(war), self.pool_b(due)} <= set(self.table()))
            self.rule(f'{day} 10:00', 1.0); self.assertNotEqual((self.change(war), self.ahead(due)), (0.0, 0.0), 'the rule moved no Score, so this test shows nothing')
            self.night(day, '10:05'); self.assertEqual((self.change(war), self.ahead(due), self.table()), (0.0, 0.0, {}), f'day recorded: {recorded}')

    def test_one_sent_before_midnight_and_read_after_it_begins_on_the_day_of_the_tables_it_was_read_from(self):
        """The night's record of the day before was counted from other tables, so held to them what was filed after midnight would be
        counted by one rule at the start and by another now."""
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct'); self.r.commit('2026-09-03 00:01', [FOR, FOUND, BENEATH, MORE], e1='rct')
        self.begin(1, '2026-09-02 23:59')('2026-09-03 00:03'); self.begin('pool', '2026-09-02 23:59', '2026-10-31')('2026-09-03 00:04')
        self.assertEqual((W.read(self.content)[0]['started'], self.pool()['opened']), ('2026-09-03',) * 2)
        self.night('2026-09-03'); self.assertEqual(H.read_days(self.content)[-1][0], '2026-09-02')
        self.rule('2026-09-03 09:00', 1.7); self.night('2026-09-03', '09:05'); self.assertEqual((self.change(1), self.ahead()), (0.0, 0.0), 'nothing was filed, and a side is ahead')
        self.night('2026-09-04'); self.rule('2026-09-04 09:00', 0.4); self.night('2026-09-04', '09:05'); self.assertEqual((self.change(1), self.ahead()), (0.0, 0.0))

    def test_one_that_no_tables_tell_it_for_stops_the_job_until_somebody_has_put_it_right(self):
        """A war over a claim filed the same day, begun from tables the new code cannot read: no day in the record has the claim.
        Passed over, it would be settled with the change in it once the day it began on had been recorded."""
        self.r.commit('2026-09-02 08:00', [FOR, BENEATH, MORE, ('n', 'argument', 'agree', 'r4')], kinds=('n',)); self.begin(1, '2026-09-02 08:10', '2026-09-03', page='r3')()
        self.r.commit('2026-09-02 09:00', [FOR, BENEATH, MORE, ('r3', 'argument', 'agree', 'x1')]); self.begin('pool', '2026-09-02 09:10', '2026-09-03', page='r3')(); self.begin(3, '2026-09-02 09:20')()
        self.rule('2026-09-02 11:00', 1.7, refused='n'); files = lambda: [H.open_text(os.path.join(self.content, f)) for f in (H.FILE, H.DAYS, RC.FILE)]; before = files()
        for today in ('2026-09-02', '2026-09-03', '2026-09-04', '2026-09-05'):
            with contextlib.redirect_stdout(io.StringIO()) as said: code = H.main(['--write', '--content', self.content, '--repo', self.r.root, '--today', today])
            self.assertEqual((code, files()), (1, before), f'on {today} the job ends as if nothing were wrong, or has written something')
            self.assertRegex(said.getvalue(), r'^::error::What a change in the rule did cannot be told for war 1 \([0-9a-f]{40}: KeyError'); self.assertNotIn('pool', said.getvalue())
            self.assertGreater(self.waiting(today), 0, f'on {today} the next run finds nothing to do')
            with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(MARKS.take(self.content, datetime.date.fromisoformat(today), MARKS.scores(self.r.root)), [], 'a side was paid')
        # the code is put right, and every one of them is what was filed while it ran
        self.rule('2026-09-05 09:00', 1.7); self.night('2026-09-05', '09:05'); self.assertEqual(set(MK.read_marks(self.content)), {('r3', '2026-09-03')})
        filed = MK.shown(self.score('r3') - self.score('r3', W.read(self.content)[0]['commit'])); self.assertNotEqual(filed, 0.0)
        self.assertEqual((self.change(1), self.pool('2026-09-03', 'r3')['settled'], self.change(3)), (filed, 'returned', 0.0))

    def test_a_version_typed_by_hand_that_is_in_no_history_stops_it_too_and_an_empty_one_lets_it_go_on(self):
        with_version = lambda version: W.write(self.content, W.record([], 1, 'b', '2026-09-02', None, 0.5, 3, 'ann', 1, version))
        with_version('0' * 40); self.r.put('2026-09-02 09:00', 'begun')
        for night in ('the first', 'the second'):
            with contextlib.redirect_stdout(io.StringIO()) as said: code = H.main(['--write', '--content', self.content, '--repo', self.r.root, '--today', '2026-09-02'])
            self.assertEqual((code, said.getvalue().count('::error::')), (1, 1), night); self.assertIn('the repository has no version of that name', said.getvalue())
        self.assertEqual(self.waiting('2026-09-02'), 1)
        with_version(''); self.r.put('2026-09-02 10:00', 'put right'); self.assertEqual(self.waiting('2026-09-02'), 0); self.assertIsNone(self.night('2026-09-02', '10:05'))
        # nor does the record speak for it once a change has moved the Score of its page
        with_version('0' * 40); self.r.put('2026-09-02 10:10', 'begun'); self.rule('2026-09-02 11:00', 1.7)
        with self.assertRaisesRegex(H.Stopped, 'war 1 '): self.night('2026-09-02', '11:05')


class TestAPoolIsTheOneItsFirstBetOpened(TheJob):

    def setUp(self):
        super().setUp()
        self.r.commit('2026-09-01 09:00', [FOR, FOUND, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')

    def test_one_opened_again_by_an_edited_bet_has_met_nothing_the_one_before_it_met(self):
        self.begin('pool', '2026-09-02 08:00', '2026-10-31', issue=31)(); first = self.pool()
        self.rule('2026-09-02 09:00', 1.7); self.night('2026-09-02', '09:05'); self.assertEqual(self.ahead(), 0.0); self.assertNotEqual(self.pool()['line_now'], first['line'])
        self.begin('pool', '2026-09-02 12:00', '2026-10-31', issue=31)(); again = self.pool()
        self.assertNotEqual(again['line'], first['line'], 'the pool did not open again at another Score, so this test shows nothing')
        for night in ('', '2026-09-03', '2026-09-04'):
            if night: self.night(night)
            self.assertEqual((self.pool()['line_now'], self.ahead()), (again['line'], 0.0), night or 'at once')
        self.rule('2026-09-04 09:00', 0.4); self.night('2026-09-04', '09:05'); self.assertEqual(self.ahead(), 0.0)

    def test_an_older_form_that_joins_on_a_later_day_makes_no_change_count_twice(self):
        self.begin('pool', '2026-09-02 08:00', '2026-10-31', issue=906)(); self.night('2026-09-03')
        self.rule('2026-09-03 09:00', 1.7); self.night('2026-09-03', '09:05'); rows = self.table()[self.pool_b()]; self.assertEqual((self.ahead(), len(rows)), (0.0, 1))
        self.join('2026-09-03 12:00', 905); self.assertEqual(self.pool()['people'], 2)
        for night in ('2026-09-03', '2026-09-04'):
            self.night(night, '13:00'); self.assertEqual((self.ahead(), self.table()[self.pool_b()]), (0.0, rows), night)


class TestWhatIsOver(TheJob):

    def test_no_later_change_touches_a_war_or_a_pool_that_is_over(self):
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')
        self.begin(1, '2026-09-02 08:00', '2026-09-03')(); self.begin('pool', '2026-09-02 08:10', '2026-09-03')(); self.begin(2, '2026-09-02 08:20')()
        self.r.commit('2026-09-03 08:00', [FOR, FOUND, BENEATH], e1='rct')
        self.rule('2026-09-03 09:00', 1.7); self.night('2026-09-03', '09:05'); self.night('2026-09-04')
        self.assertEqual(set(MK.read_marks(self.content)), {('b', '2026-09-03')})
        ended = self.change(1), self.pool('2026-09-03'), self.table()[RC.war(1)], self.table()[self.pool_b('2026-09-03')]
        self.assertEqual(ended[1]['settled'], 'agree'); self.assertEqual(ended[0], MK.shown(ended[1]['mark'] - ended[1]['line_now']))
        self.rule('2026-09-04 09:00', 0.4); self.night('2026-09-04', '09:05')
        self.assertEqual((self.change(1), self.pool('2026-09-03'), self.table()[RC.war(1)], self.table()[self.pool_b('2026-09-03')]), ended)
        self.assertEqual(len(self.table()[RC.war(2)]), 2, 'the war still running met no second change, so this test shows nothing')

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
        self.assertEqual({k[1]: [r.day for r in rows] for k, rows in self.table().items()}, {'b': ['2026-09-02'], 'g1': ['2026-09-02'], 'n': ['2026-09-01']},
                         'a belief that is gone is counted on the last day it was there, and one filed on the last day on that day')

    def test_a_page_that_goes_and_comes_back_has_met_the_change_that_came_in_between(self):
        rows = [FOR, FOUND, BENEATH, ('n', 'argument', 'agree', 'r4')]; without = [('b', 'evidence', 'agree', 'e1', dict(source='City survey, 2020'))]
        self.r.commit('2026-09-01 09:00', rows, kinds=('n',), e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')
        self.begin(1, '2026-09-02 08:00', page='r1')(); self.begin('pool', '2026-09-02 08:10', '2026-10-31', page='r1')()
        self.r.commit('2026-09-02 20:00', rows + [MORE_BENEATH], kinds=('n',), e1='rct'); self.night('2026-09-03')
        shown = lambda: (self.change(1), self.ahead(page='r1'), self.steady('n')); before = shown(); self.assertTrue(all(before))
        self.r.commit('2026-09-03 08:00', without, e1='rct'); self.night('2026-09-04')
        self.assertEqual((H.read(self.content)['r1'][-1].score, H.read(self.content)['n'][-1].score), (None, None), 'neither page is recorded as gone')
        self.rule('2026-09-04 09:00', 1.7); self.night('2026-09-04', '09:05')
        self.r.commit('2026-09-04 20:00', rows + [MORE_BENEATH], kinds=('n',), e1='rct'); self.night('2026-09-05')
        self.assertEqual(shown(), before, 'the tables are what they were, and a side is ahead by the rule')
        self.assertEqual({k[0]: [r.day for r in v] for k, v in self.table().items() if k[1] != 'b'}, {'belief': ['2026-09-02'], 'war': ['2026-09-02'], 'pool': ['2026-09-02']})

    def test_a_page_the_record_has_as_gone_has_no_score_to_hold_the_new_one_against(self):
        """The old rule had the page as gone and the new one finds it in the same tables: the last day both have it on says."""
        held = [('2026-09-01', 'c1', 1), ('2026-09-02', 'c2', 1)]; both = H.BothWays([('2026-09-01', 'a', 0.5, ''), ('2026-09-02', 'a', None, '')], held)
        for day, version, _ in held: both.take(day, version, {'a': types.SimpleNamespace(score=0.9, kind='belief')})
        self.assertEqual(both.at, {'a': ('2026-09-01', 'c1', 0.5, 0.9, 'belief')})

    def test_a_day_the_new_code_reads_from_later_tables_is_counted_on_the_ones_it_was_recorded_from(self):
        """The old code could not read the last tables of a day, so the day was recorded from the ones before them, and the new
        code reads the last. What was filed between the two is no part of the change."""
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0, refused='n'); self.night('2026-09-02')
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct'); recorded, was = self.head(), self.score(); self.begin(1, '2026-09-02 08:10')()
        self.r.commit('2026-09-02 20:00', [FOR, FOUND, BENEATH, MORE, ('n', 'argument', 'agree', 'r4')], kinds=('n',), e1='rct'); self.night('2026-09-03')
        self.assertEqual(H.read_days(self.content)[-1][:2], ('2026-09-02', recorded)); self.rule('2026-09-03 09:00', 1.7); self.night('2026-09-03', '09:05')
        self.assertNotEqual(H.read_days(self.content)[-1][:2], ('2026-09-02', recorded), 'the day still reads from the same tables, so this test shows nothing')
        for which in (BELIEF_B, RC.war(1)):
            self.assertEqual([(r.day, r.commit, r.was, r.now) for r in self.table()[which]], [('2026-09-02', recorded, was, self.score('b', recorded))])

    def test_where_the_last_day_cannot_be_read_the_newest_day_before_it_says_what_the_rule_did(self):
        """The new code cannot read the tables the last recorded day was worked out from. Dropped, the change would decide both."""
        rows = [FOR, FOUND, BENEATH]; n = ('n', 'argument', 'agree', 'r4')
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')
        self.r.commit('2026-09-02 07:00', rows, e1='rct'); self.begin(1, '2026-09-02 08:00', '2026-09-04')(); self.begin('pool', '2026-09-02 08:10', '2026-09-04')()
        self.r.commit('2026-09-03 08:00', rows + [n], kinds=('n',), e1='rct'); self.night('2026-09-04')
        self.begin(2, '2026-09-04 07:00')()             # begun since, from tables the new code can read no better
        self.rule('2026-09-04 09:00', 1.7, refused='n'); self.r.commit('2026-09-04 09:30', rows, e1='rct')
        self.assertNotEqual(self.change(1, '2026-09-04'), 0.0); self.night('2026-09-04', '10:05')
        self.assertEqual([[r.day for r in self.table()[k]] for k in (BELIEF_B, RC.war(1), self.pool_b('2026-09-04'), RC.war(2))], [['2026-09-02']] * 4)
        self.assertIn('what a change in the rule did is read from the newest day before it that can be', self.said); self.assertIn('The tables war 2 began from cannot be counted again', self.said)
        self.assertEqual((self.change(1, '2026-09-04'), self.ahead('2026-09-04'), self.change(2, '2026-09-04')), (0.0, 0.0, 0.0))
        self.night('2026-09-05'); self.assertEqual((self.change(1), self.pool('2026-09-04')['settled']), (0.0, 'returned'), 'nothing was filed, and the rule paid a side')

    def test_one_that_had_not_begun_by_that_day_is_counted_on_its_own_tables(self):
        rows = [FOR, FOUND, BENEATH]; n = ('n', 'argument', 'agree', 'r4')
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')
        self.r.commit('2026-09-02 08:00', rows, e1='rct'); version = self.head(); self.begin(1, '2026-09-02 09:00')()
        self.r.commit('2026-09-02 20:00', rows + [n], kinds=('n',), e1='rct'); self.night('2026-09-03')
        self.rule('2026-09-03 09:00', 1.7, refused='n'); self.r.commit('2026-09-03 09:30', rows, e1='rct'); self.night('2026-09-03', '10:05')
        self.assertEqual([(r.day, r.commit) for r in self.table()[RC.war(1)]], [('2026-09-02', version)], 'it was held to a day on which it had not begun')
        self.assertEqual([r.day for r in self.table()[BELIEF_B]], ['2026-09-01']); self.assertEqual(self.change(1), 0.0)

    def test_where_no_recorded_day_can_be_read_the_job_stops_and_nothing_is_settled(self):
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')
        self.begin(1, '2026-09-02 08:00', '2026-09-03')(); before = [H.open_text(os.path.join(self.content, f)) for f in (H.FILE, H.DAYS, RC.FILE)]
        self.rule('2026-09-02 09:00', 1.7, refused='r2'); self.r.commit('2026-09-02 09:30', [FOR, BENEATH], e1='rct')
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(RuntimeError, 'None of the days recorded can be counted.*The record is left as it is'): H.update(self.content, self.r.repo(), '2026-09-04')
        self.assertEqual([H.open_text(os.path.join(self.content, f)) for f in (H.FILE, H.DAYS, RC.FILE)], before)
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(MARKS.take(self.content, datetime.date(2026, 9, 4), MARKS.scores(self.r.root)), [])
        # the code is put right, and the change is left out then
        self.rule('2026-09-04 09:00', 1.7); self.night('2026-09-04', '09:05'); self.assertTrue(self.table()[RC.war(1)]); self.assertEqual(set(MK.read_marks(self.content)), {('b', '2026-09-03')})


class TestSomethingLandsWhileTheJobIsAtWork(TheJob):
    """The job reads everything, works for a minute and pushes. What got to the default branch in that minute is beneath the
    record once the push has gone again on top of it, and the run has seen none of it. Real clones of a real repository."""

    def setUp(self):
        super().setUp()
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')
        self.folder = tempfile.mkdtemp(prefix='recount-clones-'); self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.origin, self.other = os.path.join(self.folder, 'origin.git'), os.path.join(self.folder, 'other')
        self.r.git('clone', '-q', '--bare', self.r.root, self.origin); self.r.git('remote', 'add', 'origin', self.origin); self.r.git('clone', '-q', self.origin, self.other)

    def push(self, at, name, text):
        """Somebody else's commit reaches the default branch: `text` is the whole file, or what to add under it."""
        git = lambda *args: subprocess.run(['git', '-C', self.other, *args], check=True, capture_output=True, text=True,
                                           env=dict(os.environ, GIT_COMMITTER_DATE=f'{at} +0000', GIT_AUTHOR_DATE=f'{at} +0000'))
        git('pull', '-q'); path = os.path.join(self.other, 'tools', 'static-site', name); under = text.startswith('+') and os.path.exists(path)
        with open(path, 'a' if under else 'w', encoding='utf-8') as fh: fh.write(text[text.startswith('+'):])
        git('add', '-A'); git('-c', 'user.name=Other', '-c', 'user.email=other@example.com', 'commit', '-q', '-m', 'landed'); git('push', '-q', 'origin', 'HEAD:master')

    def job(self, today, at, meanwhile=None, **kw):
        """The job as the workflow runs it. `meanwhile` happens after it has read everything and before its first push."""
        self.log = []
        def run(args, cwd=None):
            self.log.append(list(args))
            if args[0] == 'gh': return 0, ''
            if args[:2] == ['git', 'push'] and meanwhile and sum(a[:2] == ['git', 'push'] for a in self.log) == 1: meanwhile()
            p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, env=dict(os.environ, GIT_COMMITTER_DATE=f'{today} {at}:00 +0000', GIT_AUTHOR_DATE=f'{today} {at}:00 +0000'))
            return p.returncode, p.stdout + p.stderr
        with contextlib.redirect_stdout(io.StringIO()) as said: done = H.record(self.content, self.r.repo(), today, run=run, root=self.r.root, **kw)
        self.said = said.getvalue()
        return done

    def pushes(self): return sum(a[:2] == ['git', 'push'] for a in self.log)

    def test_a_change_in_the_rule_that_lands_then_is_met_by_the_next_run(self):
        self.begin(1, '2026-09-02 08:00')(); self.begin('pool', '2026-09-02 08:10', '2026-10-31')(); self.r.commit('2026-09-02 20:00', [FOR, FOUND, BENEATH], e1='rct')
        self.r.git('push', '-q', 'origin', 'HEAD:master'); read = self.head(); before = self.change(1), self.ahead(); self.assertTrue(all(before))
        self.job('2026-09-03', '06:12', lambda: self.push('2026-09-03 06:13', 'tally.py', 'TIMES = 1.7\n')); self.times = 1.7
        self.assertEqual(self.pushes(), 2, 'the push lost no race, so this test shows nothing'); self.assertEqual(self.r.git('rev-parse', 'HEAD'), self.r.git('rev-parse', 'origin/master'))
        self.assertEqual(H.read_days(self.content)[-1][0], '2026-09-02'); self.assertNotEqual((self.change(1), self.ahead()), before)
        self.assertEqual(self.r.repo().counted_from(), read, 'the record names a version whose code it was not counted by')
        self.assertGreater(self.waiting('2026-09-03'), 0, 'the next run finds nothing to do, and the rule goes on standing in the war')
        self.job('2026-09-03', '06:20'); self.assertEqual((self.change(1), self.ahead()), before); self.assertEqual(self.waiting('2026-09-03'), 0)

    def test_a_war_that_lands_then_is_not_taken_for_one_the_run_had_in_hand(self):
        """Its form was read before the rule changed, and it reached the branch after the job had met the change."""
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct'); version, start = self.head(), self.score(); self.rule('2026-09-03 00:10', 1.7); self.r.git('push', '-q', 'origin', 'HEAD:master')
        with tempfile.TemporaryDirectory() as d:
            W.write(d, W.record([], 1, 'b', '2026-09-02', None, start, 3, 'ann', 1, version)); wars = H.open_text(os.path.join(d, W.FILE))
        self.job('2026-09-03', '00:20', lambda: self.push('2026-09-03 00:21', 'content/' + W.FILE, wars))
        self.assertEqual((self.pushes(), [w['war'] for w in W.read(self.content)], self.table().get(RC.war(1))), (2, ['1'], None)); self.assertNotEqual(self.change(1), 0.0)
        self.assertEqual(self.waiting('2026-09-03'), 1, 'the next run takes the war for one the last had in hand')
        self.job('2026-09-03', '00:30'); self.assertEqual(self.change(1), 0.0, 'nothing was filed, and a side is ahead')
        self.assertEqual([(r.commit, r.was, r.now) for r in self.table()[RC.war(1)]], [(version, start, self.score('b', version))])
        self.job('2026-09-04', '06:12'); self.times = 0.4; self.push('2026-09-04 09:00', 'tally.py', 'TIMES = 0.4\n'); self.r.git('pull', '-q', '--rebase', 'origin', 'master'); self.job('2026-09-04', '09:05')
        self.assertEqual(self.change(1), 0.0)

    def test_a_record_worked_out_again_on_top_of_what_landed_still_names_the_version_the_run_began_with(self):
        """The rebase cannot finish, so the day is worked out again on the tables that are there now, by the code the run was started
        with. A name that is too old costs a second look, and one that is too new hides a change."""
        self.begin(1, '2026-09-02 08:00')(); self.r.commit('2026-09-02 20:00', [FOR, FOUND, BENEATH], e1='rct'); self.r.git('push', '-q', 'origin', 'HEAD:master'); read = self.head(); before = self.change(1)
        def meanwhile():
            self.push('2026-09-03 06:13', 'tally.py', 'TIMES = 1.7\n'); self.push('2026-09-03 06:14', 'content/' + H.DAYS, '+2026-09-02,' + 'f' * 40 + ',9\n')
        self.job('2026-09-03', '06:12', meanwhile); self.times = 1.7
        self.assertIn(['git', 'rebase', '--abort'], self.log); self.assertEqual(H.read_days(self.content)[-1][:2], ('2026-09-02', read)); self.assertEqual(self.r.repo().counted_from(), read)
        self.assertGreater(self.waiting('2026-09-03'), 0); self.job('2026-09-03', '06:20'); self.assertEqual(self.change(1), before)

    def test_a_job_that_has_to_stop_pushes_nothing_and_starts_no_publish(self):
        W.write(self.content, W.record([], 1, 'r4', '2026-09-02', None, 0.5, 3, 'ann', 1, '0' * 40)); self.r.put('2026-09-02 09:00', 'begun')
        with self.assertRaises(H.Stopped): self.job('2026-09-02', '06:12')
        self.assertEqual(self.log, [])

    def test_a_name_the_repository_does_not_hold_is_not_gone_by(self):
        at = f'{H.COUNTED_FROM}: '
        for said, named in ((at + 'c' * 40, None), ('Add a day', None), (at + self.head(), self.head()), (f'Add a day about {at}{self.head()}', None)):
            with open(os.path.join(self.content, H.DAYS), 'a', encoding='utf-8') as fh: fh.write('\n')
            made = self.r.put('2026-09-02 07:00', 'Add 2026-09-01 to the Score history\n\n' + said); self.assertEqual(self.r.repo().counted_from(), named or made, said)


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
        self.assertIn("PUSHED: ${{ github.event_name == 'push' && '--pushed' || '' }}\n", wf)
        for command in ('--waiting', '--record'): self.assertIn(f'history.py {command} $PUSHED', steps, 'every push of code on a Sunday works every day out again')
        self.assertIn('group: marks', wf); self.assertIn('cancel-in-progress: false', wf)

    def test_a_run_a_push_started_leaves_sundays_round_to_the_night(self):
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct'); self.night('2026-09-03')
        path = os.path.join(self.content, H.FILE); wrong = H.open_text(path).replace('2026-09-01,b,0.12', '2026-09-01,b,0.19'); self.assertNotEqual(wrong, H.open_text(path))
        with open(path, 'w', encoding='utf-8') as fh: fh.write(wrong)                                  # what only a Sunday finds
        self.r.put('2026-09-03 07:00', 'record'); sunday = '2026-09-06'; self.assertEqual((self.waiting(sunday), self.waiting(sunday, '--pushed'), self.waiting('2026-09-07')), (1, 0, 0))
        record = lambda **kw: H.record(self.content, self.r.repo(), sunday, run=lambda args, cwd=None: (0, ''), root=self.r.root, **kw)
        self.assertIsNone(record(pushed=True)); self.assertEqual(H.open_text(path), wrong); self.assertEqual(record()['again'], True); self.assertNotEqual(H.open_text(path), wrong)
        # a push that changed the rule is another matter on any day
        self.r.put('2026-09-03 07:10', 'record'); self.rule('2026-09-06 08:00', 1.7); self.assertEqual(self.waiting(sunday, '--pushed'), 1); self.assertEqual(record(pushed=True)['recounts'], True)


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
        cls.table = {RC.war(31): [line('2020-02-01', 1.00, 3.50), line('2020-03-01', 3.00, 2.50)], RC.war(32): [line('2020-02-01', 0.50, -0.13)],
                     RC.pool('b', '2020-06-30', None): [line('2020-02-01', 0.25, 1.75)], RC.pool('r1', '2020-06-30', None): [line('2020-02-01', 0.25, 0.75)],
                     RC.pool('a', '2099-12-31', None): [line('2020-02-01', 2.00, 1.40)], RC.belief('a'): [line('2020-02-01', 1.00, 1.75)]}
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
        self.assertEqual(self.RS.rule_change(dict(left_out=0.0, recounts=self.table[RC.war(31)])), '', 'two changes that undo each other are shown as one of nothing')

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
            self.assertEqual(j['rule_changes'], RC.as_json(self.table.get(RC.war(war), ())))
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
        self.assertIn('A change in how Scores are counted moved the number to beat to +1.75. Paid out: 100 to the side that said lower.', text(rows['b']))
        self.assertRegex(rows['b'], r'<td>\+0\.25</td><td>\+1\.47</td>')
        self.assertIn('A change in how Scores are counted moved the number to beat to +0.75. The Score was exactly that, so every stake was returned.', text(rows['r1']))
        self.assertNotIn('counted moved the number', text(self.page('bets.html', self.out_n)), 'a pool that has met no change says it has')

    def test_an_open_pool_names_the_number_it_has_to_beat_now_and_the_one_it_opened_at(self):
        self.assertIn('higher than +1.40 (+2.00 before a change in how Scores are counted) on 2099-12-31', text(self.page('p/a.html')))
        self.assertIn('higher than +2.00 on 2099-12-31', text(self.page('p/a.html', self.out_n)))
        open_ = re.search(r'<section id="scores">.*?</section>', self.page('bets.html'), re.S).group(0)
        self.assertIn('A change in how Scores are counted moved the number to beat to +1.40.', text(open_)); self.assertRegex(open_, r'<td>2099-12-31</td><td>\+2\.00</td>')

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

    def test_a_bet_put_right_the_same_day_opens_its_pool_again_and_leaves_what_the_first_had_met(self):
        self.bet(31, 'ann', 'higher', 'c' * 40); line = MK.read(self.content)[0]['line']
        RC.write(self.content, {RC.pool('a', '2026-10-31', 'c' * 40): [RC.Recount('2026-09-29', 'c' * 40, line, line + 1.5, '2026-09-29')]})
        _, said, message = self.bet(31, 'ann', 'lower', 'd' * 40)
        self.assertIn(f'will be lower than {line:+.2f} on 2026-10-31', said); self.assertIn(f'ends lower than {line:+.2f} on 2026-10-31', message)
        self.assertEqual([(b['commit'], b['line']) for b in MK.read(self.content)], [('d' * 40, line)])

    def test_an_older_form_taken_a_day_later_joins_the_pool_as_it_opened(self):
        def on(day, **kw):
            import intake as K
            form = stake(kind='score', **kw); form['issue'].update(created_at='2026-09-28T09:00:00Z', updated_at=f'{day}T10:00:00Z')
            return K.process(form, content=self.content, run=Runner(say={('git', 'rev-parse', 'HEAD'): ('c' if day == '2026-09-28' else 'd') * 40 + '\n'}), root=self.root)
        self.assertEqual(on('2026-09-28', number=31, login='ann', side='higher', amount='lots')['why'], 'bad amount')
        self.assertEqual(on('2026-09-28', number=32, login='bob', side='lower')['did'], 'stake'); self.assertEqual(on('2026-09-29', number=31, login='ann', side='higher')['did'], 'stake')
        bets = MK.read(self.content); self.assertEqual([(b['login'], b['date'], b['opened'], b['commit']) for b in bets], [('ann', '2026-09-29', '2026-09-28', 'c' * 40), ('bob', '2026-09-28', '2026-09-28', 'c' * 40)])
        self.assertEqual([t.began for t in RC.running([], bets, {})], ['2026-09-28'])

    def test_the_answer_names_the_number_the_pool_has_to_beat_now(self):
        done, said, _ = self.bet(31, 'ann', 'higher', 'c' * 40); line = MK.read(self.content)[0]['line']
        self.assertIn(f'will be higher than {line:+.2f} on 2026-10-31', said)
        RC.write(self.content, {RC.pool('a', '2026-10-31', 'c' * 40): [RC.Recount('2026-09-29', 'c' * 40, line, line + 1.5, '2026-09-30')]})
        done, said, message = self.bet(32, 'bob', 'lower', 'd' * 40)
        self.assertEqual(done['did'], 'stake')
        self.assertIn(f'will be lower than {line + 1.5:+.2f} on 2026-10-31', said); self.assertIn(f'That number is {line + 1.5:+.2f}, and a change in how Scores are counted moves it', said)
        self.assertIn(f'ends lower than {line + 1.5:+.2f} on 2026-10-31', message)
        self.assertEqual({b['line'] for b in MK.read(self.content)}, {line}, 'the ledger keeps the line the pool opened at, and what moved it stands in its own table')


class TestTheDayAFormIsReadOn(unittest.TestCase):
    """A form is dated by when it was sent, and the Score a war or a pool begins at comes from the tables as they stand when it is
    read: minutes later as a rule, and days later where a run failed and was started again. The later of the two days is the one
    the Score belongs to."""

    def read(self, form, there, content=None):
        content, root = content or small_corpus(), tempfile.mkdtemp(prefix='recount-root-')
        for d in (content, root): self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        put = f'{datetime.datetime.fromisoformat(there + ":00+00:00").timestamp():.0f}\n' if there else 'fatal: not a git repository'
        run = Runner(say={('git', 'rev-parse', 'HEAD'): 'c' * 40 + '\n', ('git', 'log', '-1', '--format=%ct'): put})
        done = K.process(form, content=content, run=run, root=root)
        return done, content, ' '.join(a[a.index('--body') + 1] for a in run.ran('gh', 'issue', 'comment'))

    def test_a_pool_opens_on_the_later_of_the_two(self):
        for there, opened, due in (('2026-09-20 08:00', '2026-09-29', '2026-10-31'), ('2026-09-29 23:59', '2026-09-29', '2026-10-31'), ('', '2026-09-29', '2026-10-31'),
                                   ('2026-09-30 00:01', '2026-09-30', '2026-10-31'), ('2026-10-01 00:01', '2026-10-01', '2026-10-31'), ('2026-10-31 08:00', '2026-10-31', '2026-11-30')):
            _, content, _ = self.read(stake(kind='score', side='higher', amount='25'), there); b = MK.read(content)[0]
            self.assertEqual((b['opened'], b['date'], b['due']), (opened, '2026-09-29', due), f'the form was sent on 2026-09-29 and the tables were put there {there or "nobody knows when"}')

    def test_a_war_starts_on_the_later_of_the_two_and_not_after_its_last_day(self):
        for there, started in (('2026-09-20 08:00', '2026-09-29'), ('2026-09-30 00:01', '2026-09-30')):
            _, content, _ = self.read(war_form(ends='2026-10-05'), there); self.assertEqual([(w['started'], w['ends']) for w in W.read(content)], [(started, '2026-10-05')])
        for there in ('2026-10-05 00:01', '2026-10-06 08:00'):
            done, content, said = self.read(war_form(ends='2026-10-05'), there); self.assertEqual((done['why'], W.read(content)), ('end day passed', []))
            self.assertIn(f'2026-10-05 is not after {there[:10]}', said)

    def test_two_of_one_day_are_one_war_and_the_limit_for_a_day_holds_whichever_day_they_were_sent_on(self):
        there = '2026-09-30 00:01'; done, content, _ = self.read(war_form(number=1), there); self.assertEqual(done['did'], 'war')
        self.assertEqual(self.read(war_form(number=2), there, content)[0]['why'], 'already running')
        for n in range(1, W.A_DAY): self.assertEqual(self.read(war_form(number=2 + n, ends=f'2026-10-0{n}'), there, content)[0]['did'], 'war')
        self.assertEqual(self.read(war_form(number=9, ends='2026-10-09'), there, content)[0]['why'], 'too many')

    def test_a_version_dated_by_a_clock_that_was_wrong_starts_nothing_in_the_future(self):
        with mock.patch.object(K, 'today', return_value='2026-10-02'):
            _, content, _ = self.read(war_form(), '2031-01-01 08:00'); self.assertEqual(W.read(content)[0]['started'], '2026-10-02')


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
