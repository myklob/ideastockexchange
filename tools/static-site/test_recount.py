"""A change in how Scores are counted is left out of a war of ideas, a bet on a Score and a game character (recount.py).

What is held here is one rule, looked at from every moment such a change can come: before it and after it, a war reads the
same Change, a pool is as far from the number it has to beat, and a belief's steady_score is what it was. What was filed before it
goes on counting as it was counted then, and what is filed after it counts as the new rule counts it. The repositories are made up,
a few pages each, with commits dated by the test, and a change in the rule multiplies every Score by a number. One class at the end
has the site's own code in place of that number (TestTheCodeOfAVersion)."""
import ast, collections, contextlib, datetime, io, itertools, json, os, random, re, shutil, subprocess, sys, tempfile, types, unittest
from unittest import mock
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import history as H
import intake as K
import market as MK
import marks as MARKS
import recount as RC
import similarity as SIM
import site_api as API
import wars as W
from test_history import Repository, WORDS, FOR, AGAINST, FOUND, BENEATH, LINKED, OBJECTION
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
        one, two = ('a' * 40, '2026-09-03', 'c' * 40), ('b' * 40, '2026-09-08', 'd' * 40)
        table = {BELIEF_B: [RC.Recount(*one, 1.0, 1.5), RC.Recount(*two, 2.0, 1.25)], RC.war(7): [RC.Recount(*one, -0.25, -0.5)], POOL_B: [RC.Recount(*one, 1.0, 1.5)]}
        RC.write(self.d, table); self.assertEqual(RC.read(self.d), table)
        RC.write(self.d, {**table, RC.war(8): [RC.Recount(*one, 0.4, 0.4)]})
        self.assertEqual(RC.read(self.d), table); self.assertEqual(len(self.text().splitlines()), 5)

    def test_a_line_the_job_could_not_have_written_is_left_out(self):
        v, w = 'e' * 40, 'a' * 40
        good = [f'war,7,,,{w},2026-09-03,,1.00,1.50', f'pool,b,2026-10-31,{v},{w},2026-09-03,,1.00,1.50', f'belief,b,,,{w},2026-09-03,,1.00,1.50']
        bad = [f'claim,r1,,,{w},2026-09-03,,1.00,1.50', f'war,,,,{w},2026-09-03,,1.00,1.50', f'war,7,,,{w},soon,,1.00,1.50', f'war,7,,,{w},2026-09-03,,,1.50',
               f'war,7,,,{w},2026-09-03,,1.00,nan', f'war,7,2026-10-31,,{w},2026-09-03,,1.00,1.50', f'war,7,,{v},{w},2026-09-03,,1.00,1.50',
               f'pool,b,,,{w},2026-09-03,,1.00,1.50', f'pool,b,later,,{w},2026-09-03,,1.00,1.50', 'war,7,,,,2026-09-03,,1.00,1.50']
        with open(RC.path(self.d), 'w', encoding='utf-8') as fh: fh.write('\n'.join([','.join(RC.COLS)] + good + bad) + '\n')
        got = RC.read(self.d)
        self.assertEqual(set(got), {RC.war(7), POOL_B, BELIEF_B}); self.assertEqual([len(rows) for rows in got.values()], [1, 1, 1])
        self.assertEqual(H.unread(self.d), [f'recounts.csv, line {n}' for n in range(5, 15)])

    def test_a_change_met_a_second_time_takes_the_place_of_what_it_was_the_first(self):
        """The job counts a change again when its push lost a race or it was stopped before it could write, so a change is known by
        the version that made it and is left out once."""
        table = {}; first, second = ('a' * 40, '2026-09-03', 'c' * 40), ('b' * 40, '2026-09-03', 'c' * 40)
        for row in (RC.Recount(*first, 1.0, 1.5), RC.Recount(*second, 1.5, 0.75), RC.Recount(*first, 1.0, 1.4)): RC.met(table, BELIEF_B, row)
        self.assertEqual(table[BELIEF_B], [RC.Recount(*first, 1.0, 1.4), RC.Recount(*second, 1.5, 0.75)])
        self.assertEqual(RC.left_out(table[BELIEF_B]), -0.35, 'two changes are left out together, at two decimals')
        self.assertEqual(RC.left_out(()), 0.0)
        self.assertEqual(RC.as_json(table[BELIEF_B])[1], {'day': '2026-09-03', 'from': 1.5, 'to': 0.75})
        RC.write(self.d, table)
        with open(RC.path(self.d), 'a', encoding='utf-8') as fh: fh.write(self.text().split('\n')[1] + '\n')
        self.assertEqual(RC.read(self.d), table, 'a line that stands in the file twice is left out twice')

    def test_a_line_a_person_wrote_is_taken_among_the_others_by_its_day_and_gives_way_only_to_another_of_theirs(self):
        """A line that names no version of the tables is a person's. A war's file lists its changes the oldest first, wherever in the table a line was added."""
        job = RC.Recount('b' * 40, '2026-09-08', 'd' * 40, 2.0, 1.25); late = RC.Recount('c' * 40, '2026-09-08', 'd' * 40, 1.25, 1.0); told = RC.Recount('a' * 40, '2026-09-03', '', 1.0, 1.5)
        table = {}
        for row in (job, late, told, told._replace(now=1.6), told._replace(tables='d' * 40, now=9.0)): RC.met(table, BELIEF_B, row)
        self.assertEqual(table, {BELIEF_B: [told._replace(now=1.6), job, late]})
        RC.write(self.d, {BELIEF_B: [job, late, told._replace(now=1.6)]}); self.assertEqual(RC.read(self.d), table)
        RC.met(table, BELIEF_B, job._replace(tables='', now=0.0)); self.assertEqual(table[BELIEF_B][1], job._replace(tables='', now=0.0), 'a person cannot put a line of the job right')

    def test_a_war_or_a_pool_runs_until_its_score_is_written_down(self):
        wars = W.record([], 1, 'b', '2026-09-02', '', 0.5, 3, 'ann', 1, 'c' * 40)
        wars = W.record(wars, 2, 'b', '2026-09-02', '2026-09-10', 0.5, 3, 'ann', 2)
        bets = MK.record([], 'b', 'bob', MK.ON_SCORE, 'agree', 5, None, 12, '2026-09-05', '2026-10-31', 9.0, 9, 'd' * 40)
        bets = MK.record(bets, 'b', 'ann', MK.ON_SCORE, 'agree', 5, None, 11, '2026-09-04', '2026-10-31', 0.75, 4, 'e' * 40)
        bets = MK.record(bets, 'b', 'ann', 'invest', 'agree', 5, 0.5, 13, '2026-09-04')
        on = {t.which: t for t in RC.running(wars, bets, {})}
        self.assertEqual(set(on), {RC.war(1), RC.war(2), POOL_B})
        self.assertEqual((on[RC.war(1)], on[RC.war(2)]), (RC.Running(RC.war(1), 'b', 'c' * 40, ''), RC.Running(RC.war(2), 'b', '', '2026-09-10')))
        self.assertEqual(on[POOL_B], RC.Running(POOL_B, 'b', 'e' * 40, '2026-10-31'), 'a pool is the bet that opened it, whatever order the ledger is in')
        self.assertEqual({t.which for t in RC.running(wars, bets, {('b', '2026-09-10'): 1.0})}, {RC.war(1), POOL_B})
        self.assertEqual({t.which for t in RC.running(wars, bets, {('b', '2026-10-31'): MK.GONE})}, {RC.war(1), RC.war(2)})


class TheJob(unittest.TestCase):
    """A repository of made-up tables, a rule for a Score a test can change, and the nightly job run over both. The rule of a version
    is what the repository's tally.py holds in it: every Score is multiplied by TIMES, and tables with the page REFUSED cannot be
    counted. So each version's Scores can be asked of its own code, as the job asks the site's."""

    def setUp(self):
        self.r = Repository(); self.addCleanup(self.r.close); self.times, self.refused = 1.0, ''; self.content, self.asked = self.r.content, []
        real = H.measure
        def by(content, times, refused):
            v = real(content)
            if refused in v.pages: raise KeyError('claim')
            return v._replace(pages={p: s._replace(score=s.score * times, entries={k: e._replace(weight=e.weight * times) for k, e in s.entries.items()}) for p, s in v.pages.items()})
        def ask(repo, code, content, into, day=None):
            self.asked.append(code)
            rule = dict(re.findall(r'(?m)^(TIMES|REFUSED) = (.*)$', subprocess.run(['git', '-C', repo.root, 'show', f'{code}:{H.AT}tally.py'], capture_output=True, text=True).stdout))
            try:
                got = {p: MK.shown(s.score) for p, s in by(content, float(rule.get('TIMES', 1)), rule.get('REFUSED', '')).pages.items()}
                return got          # nothing in these tables is dated, so the Score for a day is the page's own
            except Exception as e: return f'{type(e).__name__}: {e}'
        self.by = by
        for where, name, what in ((H, 'measure', lambda content: by(content, self.times, self.refused)), (H.Repo, 'ask', ask),
                                  (H, 'states', lambda repo, versions: iter([H._measure((repo.root, repo.ref, commits)) for _, commits in versions]))):
            p = mock.patch.object(where, name, what); p.start(); self.addCleanup(p.stop)

    def head(self): return self.r.git('rev-parse', 'HEAD')

    def score(self, page='b', commit=None, times=None):
        """The Score a page shows on a version of the tables, by the rule in force or by another."""
        with tempfile.TemporaryDirectory() as d:
            return MK.shown(self.by(self.r.repo().tables(commit or self.head(), d), self.times if times is None else times, self.refused).pages[page].score)

    def rule(self, at, times, refused='', note=None):
        """The site's code changes: every Score is multiplied by `times`, and tables that hold the page `refused` cannot be read. `note` makes
        two changes that say the same byte for byte the same."""
        self.times, self.refused = times, refused
        with open(os.path.join(self.r.root, 'tools', 'static-site', 'tally.py'), 'w', encoding='utf-8') as fh: fh.write(f'TIMES = {times}\nREFUSED = {refused}\n# {at if note is None else note}\n')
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
        """The nightly job, and what it did and said: the record first, with the version it began with named in it, then the Scores
        bets and wars are held to."""
        began = self.head()
        with contextlib.redirect_stdout(io.StringIO()) as said:
            done = H.update(self.content, self.r.repo(), today, by=began); self.r.put(f'{today} {at}', f'record\n\n{H.COUNTED_FROM}: {began}')
            if settle: self.settle(today); self.r.put(f'{today} {at}', 'marks')
        self.said = said.getvalue()
        return done

    def marks(self, today, *asked):
        """The job that writes the Scores down, as the workflow starts it, and what it said."""
        with contextlib.redirect_stdout(io.StringIO()) as said, mock.patch.object(K, 'ROOT', self.r.root): code = MARKS.main([*asked, '--content', self.content, '--today', today])
        return code, said.getvalue()

    def settle(self, today): return MARKS.take(self.content, datetime.date.fromisoformat(today), MARKS.asked(self.r.root, datetime.date.fromisoformat(today)))

    def stopped(self, today):
        """What the job says as it stops, when it does stop and leaves every file as it was."""
        files = lambda: [H.open_text(os.path.join(self.content, f)) for f in (H.FILE, H.DAYS, RC.FILE)]; before = files()
        with contextlib.redirect_stdout(io.StringIO()) as said: code = H.main(['--write', '--content', self.content, '--repo', self.r.root, '--today', today])
        self.assertEqual((code, files()), (1, before), f'on {today} the job ends as if nothing were wrong, or has written something')
        self.assertEqual(said.getvalue().count('::error::'), 1)
        return said.getvalue()

    def table(self): return RC.read(self.content)

    def change(self, war, today='2026-12-01'):
        """What a war's page shows as its Change."""
        table, marks = self.table(), MK.read_marks(self.content)
        row = next(w for w in W.read(self.content) if w['war'] == str(war))
        return W.reading(row, today, self.score, lambda p, d: marks.get((p, d)), lambda n: table.get(RC.war(n), ()))['change']

    def pool(self, due='2026-10-31', page='b'):
        table, marks = self.table(), MK.read_marks(self.content)
        return MK.Book(MK.read(self.content), lambda k: 0.5, None, lambda k, d: marks.get((k, d)),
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
        recorded and moved since by what was filed, some of it after that day."""
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')
        self.begin(1, '2026-09-02 08:00')(); self.begin(2, '2026-09-02 08:10', page='r1')(); self.begin('pool', '2026-09-02 08:20', '2026-10-31')()
        self.r.commit('2026-09-02 20:00', [FOR, FOUND, BENEATH, MORE], e1='rct'); self.night('2026-09-03')
        self.r.commit('2026-09-03 08:00', [FOR, FOUND, BENEATH, MORE, MORE_BENEATH], e1='rct')

    def shown(self): return self.change(1), self.change(2), self.ahead(), self.steady()

    def test_until_the_rule_changes_the_table_holds_its_heading_only(self):
        self.begun()
        self.assertEqual(self.table(), {}); self.assertTrue(os.path.exists(RC.path(self.content)))
        self.rule('2026-09-03 09:00', 1.0)              # the code is changed and no Score is
        self.assertTrue(self.r.repo().code_changed(), 'the code is what it was, so this test shows nothing')
        self.assertIsNone(self.night('2026-09-03', '09:05')); self.assertEqual(self.table(), {})

    def test_a_war_a_bet_and_a_belief_read_the_same_after_a_change_as_before_it(self):
        self.begun(); recorded, tables = H.read_days(self.content)[-1], self.head()
        before, was = self.shown(), (self.score('b'), self.score('r1'))
        self.assertTrue(all(before), 'nothing had moved, so a jump would have nothing to hide in')
        code = self.rule('2026-09-03 09:00', 1.7); self.assertNotEqual(self.score(), was[0])
        for i in (0, 1, 2): self.assertNotEqual(self.shown()[i], before[i], 'the rule moved no Score here, so this test shows nothing')
        done = self.night('2026-09-03', '09:05')
        self.assertEqual(self.shown(), before, 'a side is where the rule put it')
        self.assertEqual((done['days'], done['again'], done['recounts']), ([], True, True))
        # a war and a pool are counted on the tables as they stood just before the change, and a belief on those of the last day recorded
        table, row = self.table(), lambda page, on: RC.Recount(code, '2026-09-03', on, self.score(page, on, 1.0), self.score(page, on, 1.7))
        self.assertEqual(table, {BELIEF_B: [row('b', recorded[1])], RC.war(1): [row('b', tables)], RC.war(2): [row('r1', tables)], self.pool_b(): [row('b', tables)]},
                         'a claim nobody is at war over or has bet on takes a line, or one is counted on other tables')
        self.assertNotEqual(row('b', recorded[1])[3:], row('b', tables)[3:]); self.assertNotEqual(self.pool()['line_now'], self.pool()['line'])
        text = H.open_text(RC.path(self.content))
        self.assertIsNone(self.night('2026-09-03', '10:05')); self.assertEqual(H.open_text(RC.path(self.content)), text, 'the same night run twice leaves the change out twice')

    def test_what_is_filed_after_the_change_counts_as_the_new_rule_counts_it(self):
        self.begun(); self.rule('2026-09-03 09:00', 1.7); self.night('2026-09-03', '09:05')
        before, score, recorded = (self.change(1), self.ahead()), self.score(), self.table()[BELIEF_B][0].tables
        self.r.commit('2026-09-03 12:00', [FOR, FOUND, BENEATH, MORE], e1='rct'); moved = MK.shown(self.score() - score)
        self.assertNotEqual(moved, 0.0)
        self.assertEqual((self.change(1), self.ahead()), tuple(MK.shown(v + moved) for v in before))
        steady = self.steady(); self.night('2026-09-04')
        self.assertEqual(self.steady(), MK.shown(steady + self.score() - self.score('b', recorded)), 'what was filed since the last recorded day is counted by the rule in force')

    def test_what_was_filed_before_the_change_goes_on_counting_as_it_did(self):
        """A war's Change is the sum of what each filing did, each by the rule in force when it was filed. What was filed on the day of the change
        and before it was once weighed by the new rule, because it was not in the last day recorded."""
        self.r.commit('2026-09-01 09:00', [FOR], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02'); self.begin(1, '2026-09-02 08:00')(); self.begin('pool', '2026-09-02 08:10', '2026-10-31')()
        filed, rows = 0.0, [FOR]
        for n, (more, times) in enumerate(((FOUND, 1.7), (BENEATH, 0.4), (MORE, 2.3), (AGAINST, 1.0)), 2):
            was = self.score(); rows = rows + [more]; self.r.commit(f'2026-09-0{n} 09:00', rows, e1='rct'); self.assertNotEqual(self.score(), was); filed += self.score() - was
            self.rule(f'2026-09-0{n} 10:00', times); self.night(f'2026-09-0{n}', '10:05')
            self.assertEqual((self.change(1), self.ahead()), (MK.shown(filed),) * 2, f'after the change of 2026-09-0{n}')
        self.assertEqual([len(self.table()[k]) for k in (RC.war(1), self.pool_b())], [4, 4])

    def test_every_later_change_is_left_out_as_well_whether_a_day_was_added_between_or_not(self):
        self.begun(); self.night('2026-09-04'); before = self.shown()
        for n, (at, times) in enumerate((('2026-09-04 09:00', 1.7), ('2026-09-04 11:00', 0.4)), 1):
            self.rule(at, times); self.night('2026-09-04', at[11:14] + '30'); self.assertEqual(self.shown(), before, f'change {n}')
        self.r.commit('2026-09-05 08:00', [FOR, AGAINST, FOUND, BENEATH, MORE, MORE_BENEATH], e1='rct'); self.night('2026-09-06')
        before = self.shown(); self.rule('2026-09-06 09:00', 2.3); self.night('2026-09-06', '09:05')
        self.assertEqual(self.shown(), before); self.assertEqual([len(rows) for rows in self.table().values()], [3] * 4)

    def test_two_changes_that_one_run_meets_are_each_left_out(self):
        """GitHub keeps one run waiting and drops the others, so what one meets can hold several changes and what was filed between them."""
        self.begun(); before = self.shown()[:3]; self.rule('2026-09-03 09:00', 1.7); was = self.score(), self.score('r1')
        self.r.commit('2026-09-03 09:30', [FOR, FOUND, BENEATH, MORE], e1='rct'); filed = MK.shown(self.score() - was[0]), MK.shown(self.score('r1') - was[1]); self.assertTrue(all(filed))
        self.rule('2026-09-03 10:00', 0.4); self.night('2026-09-03', '10:05')
        self.assertEqual(self.shown()[:3], (MK.shown(before[0] + filed[0]), MK.shown(before[1] + filed[1]), MK.shown(before[2] + filed[0])))
        self.assertEqual([len(self.table()[k]) for k in (RC.war(1), RC.war(2), self.pool_b())], [2, 2, 2])

    def test_a_change_that_is_undone_leaves_nothing_behind(self):
        self.begun(); self.night('2026-09-04'); before = self.shown()
        self.rule('2026-09-04 09:00', 1.7); self.night('2026-09-04', '09:05'); self.assertTrue(self.table())
        self.rule('2026-09-04 10:00', 1.0); self.night('2026-09-04', '10:05'); self.assertEqual(self.shown(), before)
        self.assertEqual([(len(rows), RC.left_out(rows)) for rows in self.table().values()], [(2, 0.0)] * 4)

    def test_every_day_worked_out_again_loses_nothing_that_was_left_out(self):
        """A Sunday's round works every day out by the rule in force, so its last day reads as the record has it, and that is no
        news of a change: it once stood in place of what the change had done to a belief, and the game that reads it jumped."""
        self.begun(); before = self.shown(); self.rule('2026-09-03 09:00', 1.7); self.night('2026-09-03', '09:05'); self.assertEqual(self.shown(), before); table = self.table()
        with contextlib.redirect_stdout(io.StringIO()): self.assertIsNone(H.update(self.content, self.r.repo(), '2026-09-03', every=True))
        self.assertEqual((self.table(), self.shown()), (table, before))

    def test_a_change_costs_the_same_counts_however_many_wars_there_are(self):
        self.begun(); self.rule('2026-09-03 09:00', 1.7); self.asked.clear(); self.night('2026-09-03', '09:05', settle=False); few = len(self.asked)
        for n in range(3, 9): self.begin(n, f'2026-09-03 09:1{n}')()
        self.rule('2026-09-03 10:00', 0.4); self.asked.clear(); self.night('2026-09-03', '10:05', settle=False)
        self.assertEqual((len(self.asked), few), (2, 2), 'the tables are counted once for each war')
        self.assertEqual([self.change(n) for n in range(3, 9)], [0.0] * 6)


class TestAWarGoesOnFromTheVersionItBeganFrom(TheJob):
    """A war and a pool carry the version of the tables they were read from, so the job knows which changes came after it, whenever
    their forms reached the repository."""

    def setUp(self):
        super().setUp()
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')

    def test_one_begun_on_the_day_of_the_change_is_counted_past_it(self):
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct'); self.begin(1, '2026-09-02 09:00')(); self.begin('pool', '2026-09-02 09:10', '2026-10-31')()
        self.r.commit('2026-09-02 10:00', [FOR, FOUND, BENEATH, MORE], e1='rct'); tables, before = self.head(), (self.change(1), self.ahead()); self.assertTrue(all(before))
        code = self.rule('2026-09-02 11:00', 1.7); self.night('2026-09-02', '11:05')
        for which in (RC.war(1), self.pool_b()): self.assertEqual(self.table()[which], [RC.Recount(code, '2026-09-02', tables, self.score('b', tables, 1.0), self.score('b', tables))])
        self.assertEqual((self.change(1), self.ahead()), before)
        self.night('2026-09-03'); self.assertEqual((self.change(1), self.ahead()), before)
        self.rule('2026-09-03 09:00', 0.4); self.night('2026-09-03', '09:05'); self.assertEqual((self.change(1), self.ahead()), before); self.assertEqual(len(self.table()[RC.war(1)]), 2)

    def test_one_that_landed_after_the_job_had_met_the_change_is_too(self):
        """A form read a minute before midnight is written into the repository after it, when the job may have met a change that came in
        between. The version the form was read from says so."""
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct')
        land, bet = self.begin(1, '2026-09-02 23:59'), self.begin('pool', '2026-09-02 23:59', '2026-10-31')
        self.rule('2026-09-03 00:10', 1.7); self.night('2026-09-03', '00:20'); land('2026-09-03 00:25'); bet('2026-09-03 00:26')
        self.assertNotEqual(self.change(1), 0.0, 'the war began by the old rule and is read by the new one, so it has to jump until the job runs')
        self.night('2026-09-04'); self.assertEqual((self.change(1), self.ahead()), (0.0, 0.0), 'nothing was filed, and a side is ahead')
        self.rule('2026-09-04 09:00', 0.4); self.night('2026-09-04', '09:05'); self.assertEqual((self.change(1), self.ahead()), (0.0, 0.0))

    def test_a_night_with_such_a_one_waiting_is_not_a_night_with_nothing_to_do(self):
        waiting = lambda: self.waiting('2026-09-03')
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct'); land = self.begin(1, '2026-09-02 23:59')
        self.rule('2026-09-03 00:10', 1.7); self.night('2026-09-03', '00:20'); self.assertEqual(waiting(), 0)
        land('2026-09-03 00:25'); self.assertEqual(waiting(), 1, 'a war that began before the change and landed after the job waits for somebody to file something')
        self.night('2026-09-03', '00:40'); self.assertEqual(waiting(), 0)
        self.begin(2, '2026-09-03 08:00')(); self.assertEqual(waiting(), 0, 'a war begun by the rule in force is taken for something to count')

    def test_one_sent_before_midnight_and_read_after_it_begins_on_the_day_of_the_tables_it_was_read_from(self):
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct'); self.r.commit('2026-09-03 00:01', [FOR, FOUND, BENEATH, MORE], e1='rct')
        self.begin(1, '2026-09-02 23:59')('2026-09-03 00:03'); self.begin('pool', '2026-09-02 23:59', '2026-10-31')('2026-09-03 00:04')
        self.assertEqual((W.read(self.content)[0]['started'], self.pool()['opened']), ('2026-09-03',) * 2)
        self.night('2026-09-03'); self.assertEqual(H.read_days(self.content)[-1][0], '2026-09-02')
        for at, times in (('2026-09-03 09:00', 1.7), ('2026-09-04 09:00', 0.4)):
            self.rule(at, times); self.night(at[:10], '09:05'); self.assertEqual((self.change(1), self.ahead()), (0.0, 0.0), 'nothing was filed, and a side is ahead')

    def test_one_that_names_no_version_stops_the_job_until_it_does(self):
        """Nothing says which changes it has met. A pool with its version taken out is another pool, so all that had been left out of it was back in. A war goes by
        its number, and one the job has had in hand goes on from there."""
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct'); began = self.head(); self.begin(1, '2026-09-02 09:00', commit=False)()
        named = lambda version: (W.write(self.content, [dict(w, commit=version or '') for w in W.read(self.content)]), MK.write(self.content, [dict(b, commit=version) for b in MK.read(self.content)]))
        self.rule('2026-09-02 11:00', 1.7); self.assertIn('cannot be told for war 1 (its line names no version of the tables). ', self.stopped('2026-09-02')); self.assertEqual(self.waiting('2026-09-02'), 1)
        named(began); self.r.put('2026-09-02 11:30', 'put right'); self.night('2026-09-02', '11:35'); self.assertEqual((self.change(1), self.waiting('2026-09-02')), (0.0, 0))
        opened = self.head(); self.begin('pool', '2026-09-02 12:00', '2026-10-31')(); self.rule('2026-09-03 09:00', 0.4); self.night('2026-09-03', '09:05'); self.assertEqual((self.change(1), self.ahead()), (0.0, 0.0))
        named(None); self.r.put('2026-09-03 10:00', 'taken out'); self.assertNotEqual(self.ahead(), 0.0)
        self.assertIn('cannot be told for pool b 2026-10-31 (its line names no version of the tables). ', self.stopped('2026-09-03'), 'the war is asked for as well, or the pool goes on')
        named(opened); self.r.put('2026-09-03 11:00', 'put right'); W.write(self.content, [dict(w, commit='') for w in W.read(self.content)]); self.rule('2026-09-03 12:00', 2.3); self.night('2026-09-03', '12:05')
        self.assertEqual((self.change(1), self.ahead(), [len(self.table()[k]) for k in (RC.war(1), self.pool_b())]), (0.0, 0.0, [3, 2]))

    def test_while_the_line_of_one_cannot_be_read_no_score_is_written_down_and_then_it_is_counted_from_its_own_version(self):
        """Another settles by the same Score. Written down in the meantime, that Score ended the war with the change still in it, and named nobody who
        cannot win from the pool."""
        self.begin(1, '2026-09-02 08:00', '2026-09-03')(); self.begin('pool', '2026-09-02 08:10', '2026-09-03')(); self.begin(2, '2026-09-02 08:20', '2026-09-03')(); start = self.score()
        paths = [W.path(self.content), MK.path_of(self.content)]; right = [H.open_text(p) for p in paths]
        def put(at, texts):
            for p, text in zip(paths, texts):
                with open(p, 'w', encoding='utf-8', newline='') as fh: fh.write(text)
            self.r.put(at, 'edited')
        put('2026-09-02 09:00', [t.replace(',2026-09-02,', ',9/2/2026,', 1) for t in right]); named = 'wars.csv, line 2; stakes.csv, line 2'
        self.assertEqual('; '.join(H.unread(self.content)), named); before = self.rule('2026-09-02 12:00', 1.7); self.assertIsNotNone(self.night('2026-09-02', '12:05'), 'the record waits for a line that has no part in it')
        self.assertEqual((self.change(2), {k[:2] for k in self.table()}), (0.0, {('belief', 'b'), RC.war(2)[:2]}))
        self.r.commit('2026-09-03 09:00', [FOR, AGAINST, BENEATH, (*MORE, dict(extra='added_by: ann | added: 2026-08-25'))], e1='rct'); filed = MK.shown(self.score() - self.score('b', before)); self.assertNotEqual(filed, 0.0)
        marks = lambda *asked: self.marks('2026-09-04', *asked)
        self.assertEqual(marks('--due'), (0, '3\n'), 'one Score is waiting and two lines cannot be read'); code, said = marks('--record', '--dry-run')
        self.assertEqual((code, MK.read_marks(self.content)), (1, {})); self.assertIn(f'::error::No Score is written down while a line of these tables cannot be read, and a war or a bet counts for nothing until its line has been put right: {named}\n', said)
        put('2026-09-04 08:00', right); self.assertEqual((self.waiting('2026-09-04') > 0, marks('--due')), (True, (0, '1\n')))
        self.night('2026-09-04', '08:05'); self.assertEqual((self.change(1), self.change(2), self.ahead('2026-09-03')), (filed,) * 3, 'two begun at one Score on one page have come apart')
        self.assertEqual(MK.read_marks(self.content), {('b', '2026-09-03'): self.score()})

    def test_a_line_the_job_wrote_that_nobody_can_read_stops_it_until_it_is_put_right(self):
        """It may be the Score of a day that is over, or a change already left out. Passed over, the one would be worked out again on another
        day's tables and the other taken off twice."""
        self.begin(1, '2026-09-02 08:00', '2026-09-03')(); self.begin(2, '2026-09-02 08:10', '2026-09-04', page='r1')()
        self.rule('2026-09-02 12:00', 1.7); self.night('2026-09-02', '12:05'); self.night('2026-09-04'); held = {('b', '2026-09-03')}; self.assertEqual(set(MK.read_marks(self.content)), held)
        paths = [MK.marks_path(self.content), RC.path(self.content)]; right = [H.open_text(p) for p in paths]
        def put(at, texts):
            for p, text in zip(paths, texts):
                with open(p, 'w', encoding='utf-8', newline='') as fh: fh.write(text)
            self.r.put(at, 'edited')
        for n, name in enumerate(('marks.csv', 'recounts.csv')):
            with self.subTest(name):
                wrong = list(right); wrong[n] = re.sub(r'(?m)(?<=,)2026-09-0(\d)(?=,)', r'9/\1/2026', right[n], count=1); self.assertNotEqual(wrong, right); put(f'2026-09-05 0{n}:00', wrong)
                self.assertIn(f'What wars and bets have met cannot be read ({name}, line 2)', self.stopped('2026-09-05'))
                code, said = self.marks('2026-09-05', '--record', '--dry-run'); self.assertEqual(code, 1); self.assertIn(f'::error::No Score is written down while a line of these tables cannot be read, and a war or a bet counts for nothing until its line has been put right: {name}, line 2\n', said)
                self.assertEqual([H.open_text(p) for p in paths], wrong, 'something was written beside a line nobody can read'); self.assertNotIn('git commit', said)
        put('2026-09-05 02:00', right); self.night('2026-09-05'); self.assertEqual(set(MK.read_marks(self.content)), held | {('r1', '2026-09-04')}); self.assertEqual((self.change(1), self.change(2)), (0.0, 0.0))
        self.assertEqual(self.marks('2026-09-05', '--record', '--dry-run'), (0, '')); put('2026-09-05 08:00', [H.open_text(paths[0]), right[1].replace(',2026-09-02,', ',soon,', 1)])
        code, said = self.marks('2026-09-05', '--record', '--dry-run'); self.assertEqual((code, said.count('::error::')), (1, 1), 'nothing waits, so nobody hears of the line')

    def test_a_version_typed_by_hand_that_is_in_no_history_stops_it(self):
        began = self.head()
        with_version = lambda version: W.write(self.content, W.record([], 1, 'b', '2026-09-02', None, 0.5, 3, 'ann', 1, version))
        with_version('0' * 40); self.r.put('2026-09-02 09:00', 'begun')
        for night in ('the first', 'the second'):
            self.assertIn(f'cannot be told for war 1 (the default branch has held no version named {"0" * 40})', self.stopped('2026-09-02'), night)
            self.assertEqual(self.waiting('2026-09-02'), 1, 'the next run finds nothing to do')
        # one the repository has and the branch never held is no better: a branch somebody worked on, and never merged
        self.r.git('checkout', '-q', '-b', 'side'); side = self.r.put('2026-09-02 09:30', 'aside'); self.r.git('checkout', '-q', 'master'); with_version(side); self.r.put('2026-09-02 09:40', 'begun')
        self.assertIn(f'no version named {side}', self.stopped('2026-09-02'))
        with_version(began); self.r.put('2026-09-02 10:00', 'put right'); self.assertEqual(self.waiting('2026-09-02'), 0); self.assertIsNone(self.night('2026-09-02', '10:05'))


class TestAChangeThatWasMetOnAnotherBranch(TheJob):
    """The line about it names a version the default branch has never held, and the job meets the change again under the name it has there. Both once
    stood in the table, so the change was left out twice and the side it had moved came out behind."""

    def setUp(self):
        super().setUp()
        self.r.commit('2026-09-01 09:00', [FOR, FOUND, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')
        self.begin(1, '2026-09-02 08:00')(); self.begin('pool', '2026-09-02 08:10', '2026-10-31')(); self.night('2026-09-03'); self.steady_was = self.steady()

    def names(self): return [[r.code for r in self.table()[which]] for which in (RC.war(1), self.pool_b())]

    def left_out_once(self, *by):
        self.assertEqual(self.names(), [list(by)] * 2); self.assertEqual((self.change(1), self.ahead(), self.steady()), (0.0, 0.0, self.steady_was), 'nothing was filed, and a side is ahead')

    def test_a_record_brought_up_to_date_by_hand_on_a_branch_that_is_then_merged(self):
        before = self.rule('2026-09-03 08:00', 2.3); self.night('2026-09-03', '08:05'); self.left_out_once(before)
        self.r.git('checkout', '-q', '-b', 'a-rule'); code = self.rule('2026-09-03 10:00', 1.7)
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(H.main(['--write', '--content', self.content, '--repo', self.r.root, '--today', '2026-09-03']), 0)
        self.r.put('2026-09-03 10:05', 'by hand'); self.left_out_once(before, code)
        self.r.git('checkout', '-q', 'master'); self.r.git('merge', '-q', '--no-ff', '-m', 'merged', 'a-rule', at='2026-09-03 11:00 +0000'); merged = self.head()
        self.night('2026-09-03', '11:10'); self.left_out_once(before, merged)
        self.rule('2026-09-03 12:00', 0.4); self.night('2026-09-03', '12:05'); self.assertEqual((self.change(1), self.ahead(), [len(n) for n in self.names()]), (0.0, 0.0, [3, 3]))

    def pulled(self, at, said="Merge branch 'master' of https://github.com/x/y", **more):
        """Somebody has committed in the clone, pulls and pushes: what the default branch held is the merge's second parent. `more` are other files of the commit."""
        held = self.head(); self.r.git('checkout', '-q', 'clone')
        for name, text in {'note.txt': f'a file the site does not read, at {at}\n', **more}.items():
            with open(os.path.join(self.r.root, *name.split('/')), 'w', encoding='utf-8') as fh: fh.write(text)
        self.r.put(at, 'in a clone'); self.r.git('merge', '-q', '--no-ff', '-m', said, 'master', at=f'{at} +0000'); self.r.git('branch', '-f', 'master', 'clone'); self.r.git('checkout', '-q', 'master')
        self.assertEqual(self.r.git('rev-parse', 'HEAD^2'), held, 'the merge was made the right way round, so this test shows nothing')
        return self.head()

    def test_a_merge_made_the_other_way_round(self):
        """Its first parent is a commit no page ever showed. What the branch held before it fell out of the line, with every change met there."""
        self.r.git('branch', 'clone'); code = self.rule('2026-09-03 10:00', 1.7); self.night('2026-09-03', '10:20'); self.left_out_once(code); line = [v.commit for v in self.r.repo().line()]
        merged = self.pulled('2026-09-03 10:31'); self.assertEqual([v.commit for v in self.r.repo().line()], line + [merged]); self.assertEqual((self.r.repo().line()[-1][2:], self.waiting('2026-09-03')), ((False, False), 0), 'nothing the site reads has changed')
        # once more within the same hours, before the job has run again
        self.r.git('branch', '-f', 'clone'); last = self.r.commit('2026-09-03 10:35', [FOR, FOUND, BENEATH, MORE], e1='rct'); again = self.pulled('2026-09-03 10:40', "Merge remote-tracking branch 'origin/master' into clone")
        self.assertEqual([v.commit for v in self.r.repo().line()], line + [merged, last, again]); self.r.commit('2026-09-03 10:45', [FOR, FOUND, BENEATH], e1='rct'); self.night('2026-09-03', '10:50'); self.left_out_once(code)
        # and an ordinary merge is followed as it stands
        self.r.git('checkout', '-q', '-b', 'aside'); self.rule('2026-09-03 11:00', 0.4); self.r.git('checkout', '-q', 'master'); self.r.git('merge', '-q', '--no-ff', '-m', 'Merge pull request #7 from x/aside', 'aside', at='2026-09-03 11:05 +0000')
        put = self.head(); self.night('2026-09-03', '11:10'); self.left_out_once(code, put)

    def test_the_words_git_gives_a_merge(self):
        for said, pulled in (("Merge branch 'master' of https://github.com/x/y", True), ("Merge branch 'main' of /home/x/y", True), ("Merge branch 'master' into claude/a-rule", True), ("Merge remote-tracking branch 'origin/master'", True),
                             ("Merge remote-tracking branch 'origin/master' into claude/a-rule", True), ('Merge pull request #421 from x/master', False), ("Merge branch 'claude/a-rule'", False), ("Merge branch 'a-rule' into master", False),
                             ("Merge remote-tracking branch 'origin/claude/master-list'", False), ("Merge branch 'master-list'", False), ("Merge master, and file the rest after its entries", False)):
            self.assertEqual(bool(H.PULLED.match(said)), pulled, said)

    def test_what_such_a_merge_brings_is_put_there_by_the_merge(self):
        tables, code = (os.path.join('tools', 'static-site', *name) for name in (('content', 'edges.csv'), ('tally.py',)))
        self.r.git('branch', 'clone'); self.r.commit('2026-09-03 09:00', [FOR, FOUND, BENEATH, MORE], e1='rct'); filed = self.change(1), self.ahead(); self.assertTrue(all(filed)); self.steady_was = self.steady(); self.times = 1.7
        merged = self.pulled('2026-09-03 10:31', **{code: 'TIMES = 1.7\nREFUSED = \n'}); put = self.r.repo().line()[-1]; self.assertEqual((put.commit, put.tables, put.code), (merged, False, True))
        self.night('2026-09-03', '10:50'); self.assertEqual((self.names(), self.change(1), self.ahead()), ([[merged]] * 2, *filed))
        self.r.git('branch', '-f', 'clone'); self.night('2026-09-04'); self.r.git('checkout', '-q', 'clone'); more = H.open_text(os.path.join(self.r.root, tables)).replace('b,argument,agree,r3', 'b,argument,disagree,r3'); self.r.git('checkout', '-q', 'master')
        merged = self.pulled('2026-09-04 10:31', **{tables: more}); put = self.r.repo().line()[-1]; self.assertEqual((put.commit, put.tables, put.code), (merged, True, False))

    def test_a_last_day_and_a_war_from_before_such_a_merge(self):
        """Pushed after midnight and before the night's run, the merge took the reason filed on the last day out of the Score a war ends at; and a war begun from what the
        branch had held stopped the job, as one begun nowhere."""
        self.r.git('branch', 'clone'); self.begin(2, '2026-09-03 08:00', '2026-09-04')(); self.r.commit('2026-09-04 09:00', [FOR, FOUND, BENEATH, MORE], e1='rct'); self.begin(3, '2026-09-04 10:00')(); end = self.score()
        self.pulled('2026-09-05 00:05'); self.night('2026-09-05'); self.assertEqual((MK.read_marks(self.content), self.change(3)), ({('b', '2026-09-04'): end}, 0.0)); self.assertNotEqual(self.change(2), 0.0)
        self.rule('2026-09-05 09:00', 1.7); self.night('2026-09-05', '09:05'); self.assertEqual(self.change(3), 0.0)


class TestWhichTablesAChangeIsCountedOn(TheJob):
    """The tables the pages last showed before a change, wherever both the code before it and its own can count them. Code changes together with
    the tables it needs, and some of it cannot read what stood before or never reads anything."""

    ROWS, N = [FOR, FOUND, BENEATH], ('n', 'argument', 'agree', 'r4')

    def setUp(self):
        super().setUp()
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')

    def tables(self, at, more=(), kinds=('n',)): return self.r.commit(at, self.ROWS + list(more), kinds=kinds, e1='rct')

    def rows(self, which=None): return [(r.code, r.tables, r.was, r.now) for r in self.table()[which or RC.war(1)]]

    def test_code_that_cannot_count_the_tables_it_stands_beside_stops_the_job_and_the_change_after_it_says_what_both_did(self):
        """No page ever showed a Score by such code: the build fails, and the pages go on showing the version before it."""
        self.tables('2026-09-02 08:00', [self.N]); tables = self.head(); self.begin(1, '2026-09-02 08:10', '2026-09-04')(); self.begin('pool', '2026-09-02 08:20', '2026-10-31')()
        broken = self.rule('2026-09-02 09:00', 1.7, refused='n'); why = rf'\(the newest code \({broken}\) cannot count the tables it stands beside: KeyError.*\)'
        for today, held_up in (('2026-09-02', rf'war 1 {why}, pool b 2026-10-31 {why}'), ('2026-09-03', rf'war 1 {why}, pool b 2026-10-31 {why}'), ('2026-09-05', rf'pool b 2026-10-31 {why}')):
            self.assertRegex(self.stopped(today), f'did cannot be told for {held_up}')
            self.assertGreater(self.waiting(today), 0, f'on {today} the next run finds nothing to do')
            with contextlib.redirect_stdout(io.StringIO()) as said: self.assertEqual(self.settle(today), [], 'a side was paid')
        self.assertIn('::warning::What a change in how Scores are counted did cannot be told', said.getvalue()); self.assertEqual(MARKS.waiting(self.content, datetime.date(2026, 9, 5)), [('b', '2026-09-04')])
        right = self.rule('2026-09-05 09:00', 0.4); self.night('2026-09-05', '09:05')
        # the war's last day ended while the pages still showed the version before the broken code, so that is the Score it ends at and it has met nothing
        self.assertEqual((self.change(1), MK.read_marks(self.content), RC.war(1) in self.table()), (0.0, {('b', '2026-09-04'): self.score('b', tables, 1.0)}, False))
        self.assertEqual((self.ahead(), self.rows(self.pool_b())), (0.0, [(right, tables, self.score('b', tables, 1.0), self.score('b', tables))]))

    def test_where_no_war_and_no_bet_waits_such_code_stops_nothing(self):
        self.tables('2026-09-02 08:00', [self.N]); self.rule('2026-09-02 09:00', 1.7, refused='n'); self.assertIsNotNone(self.night('2026-09-02', '09:05')); self.assertEqual([k[0] for k in self.table()], ['belief'])

    def test_code_that_cannot_read_the_tables_before_it_is_counted_on_the_ones_it_came_with(self):
        self.tables('2026-09-02 08:00', [self.N]); self.begin(1, '2026-09-02 08:10')(); start = self.score()
        self.times, self.refused = 1.7, 'n'
        with open(os.path.join(self.r.root, 'tools', 'static-site', 'tally.py'), 'w', encoding='utf-8') as fh: fh.write('TIMES = 1.7\nREFUSED = n\n')
        both = self.tables('2026-09-02 09:00', [MORE]); self.night('2026-09-02', '09:05')
        was, now = self.score('b', both, 1.0), self.score('b', both); self.assertNotEqual(was, start)
        self.assertEqual((self.rows(), self.change(1)), ([(both, both, was, now)], MK.shown(was - start)), 'what was filed with the change is counted once, and the change is left out')

    def test_code_that_stood_only_once_the_tables_were_put_right_is_counted_on_those(self):
        self.tables('2026-09-02 08:00', [self.N]); self.begin(1, '2026-09-02 08:10')(); start = self.score()
        code = self.rule('2026-09-02 09:00', 1.7, refused='n'); self.stopped('2026-09-02'); fixed = self.tables('2026-09-02 09:30', [MORE]); self.night('2026-09-02', '09:35')
        self.assertEqual((self.rows(), self.change(1)), ([(code, fixed, self.score('b', fixed, 1.0), self.score('b', fixed))], MK.shown(self.score('b', fixed, 1.0) - start)))
        self.rule('2026-09-02 10:00', 0.4); before = self.change(1); self.night('2026-09-02', '10:05'); self.assertNotEqual(self.change(1), before)
        self.assertEqual(self.change(1), MK.shown(self.score('b', fixed, 1.0) - start), 'the code between the two stood, and is taken for code that never did')

    def test_where_neither_will_do_the_newest_tables_from_before_that_both_can_count_are_taken(self):
        """The new code needs a table the old code cannot read, and cannot read the old one."""
        first = self.head_tables(); G = ('g1', 'argument', 'agree', 'x2')
        self.rule('2026-09-02 07:00', 1.0, refused='g1'); self.tables('2026-09-02 08:00', [self.N]); self.begin(1, '2026-09-02 08:10')(); self.night('2026-09-02', '08:15')
        with open(os.path.join(self.r.root, 'tools', 'static-site', 'tally.py'), 'w', encoding='utf-8') as fh: fh.write('TIMES = 1.7\nREFUSED = n\n')
        self.times, self.refused = 1.7, 'n'; code = self.tables('2026-09-02 09:00', [G], kinds=('g1',)); self.night('2026-09-02', '09:05')
        self.refused = ''; self.assertEqual(self.rows(), [(code, first, self.score('b', first, 1.0), self.score('b', first, 1.7))])

    def head_tables(self): return next(v.commit for v in reversed(self.r.repo().line()) if v.tables)

    def test_code_a_war_was_begun_by_stood_whatever_it_cannot_count_before_and_after(self):
        """The page it cannot read was there when it came and is back when it is changed. In between the site showed its Scores."""
        self.tables('2026-09-02 08:00', [self.N]); self.rule('2026-09-02 09:00', 1.7, refused='n'); self.tables('2026-09-02 10:00'); self.begin(1, '2026-09-02 10:10')()
        self.tables('2026-09-02 11:00', [self.N]); self.rule('2026-09-02 12:00', 0.4); self.night('2026-09-02', '12:05')
        self.assertEqual((len(self.rows()), self.change(1)), (1, 0.0), 'nothing was filed, and what the code before it had done is left out as well')

    def test_code_a_war_ended_by_did_too(self):
        self.tables('2026-09-02 07:00'); self.tables('2026-09-02 08:00', [self.N]); self.begin(1, '2026-09-02 08:10', '2026-09-03')()
        code = self.rule('2026-09-03 09:00', 1.7, refused='n'); self.tables('2026-09-03 10:00'); end = self.score()
        self.tables('2026-09-04 00:05', [self.N]); self.rule('2026-09-04 00:10', 0.4); self.night('2026-09-04')
        self.assertEqual((MK.read_marks(self.content), [r[0] for r in self.rows()], self.change(1)), ({('b', '2026-09-03'): end}, [code], 0.0), 'nothing was filed, and the rule decided a war')

    def gone_and_back(self, begin):
        """A claim that is there again by the code in force, after code that could not count any tables that have it."""
        self.tables('2026-09-02 08:00', [self.N]); begin(); self.tables('2026-09-03 09:00'); self.rule('2026-09-03 10:00', 1.7, refused='n'); self.rule('2026-09-03 11:00', 0.4); self.tables('2026-09-03 12:00', [self.N, ('n', 'argument', 'agree', 'g1')])
        self.assertTrue(self.score('n'))

    def test_one_whose_page_is_gone_holds_nobody_up_and_is_asked_again_once_the_page_is_back(self):
        """A war with no last day over a claim that has been folded into another since. Code that reads none of the tables of that time stopped the
        job every night, for every war and bet there was, over one that has no Score to compare. Passed over, the change was in it for good once its page was back."""
        self.begin(1, '2026-09-02 08:00', page='r1')(); self.begin('pool', '2026-09-02 08:05', '2026-10-31', page='r1')(); self.begin(2, '2026-09-02 08:10', '2026-09-04')(); start, claim = self.score(), self.score('r1')
        self.r.commit('2026-09-02 09:00', [FOUND, MORE], e1='rct'); filed = self.score(); self.assertNotEqual(filed, start); self.night('2026-09-03')
        code = self.rule('2026-09-03 09:00', 1.7, refused='x1'); self.night('2026-09-05'); self.assertNotRegex(self.said, r'\b(war|pool)\b'); self.assertEqual(self.waiting('2026-09-05'), 0, 'every run is told of one it can do nothing about')
        self.assertEqual((MK.read_marks(self.content), self.change(2), self.rows(RC.war(2))[0][0], RC.war(1) in self.table()), ({('b', '2026-09-04'): self.score()}, MK.shown(filed - start), code, False))
        back = self.r.commit('2026-09-05 08:00', [FOR, FOUND, MORE, MORE_BENEATH], e1='rct'); self.assertGreater(self.waiting('2026-09-05'), 0); self.night('2026-09-05', '08:05'); was, now = self.score('r1', back, 1.0), self.score('r1', back)
        self.assertEqual((self.rows(), self.change(1), self.ahead(page='r1')), ([(code, back, was, now)], MK.shown(was - claim), MK.shown(was - claim)), 'what was filed counts, and the change does not')
        self.assertEqual(self.waiting('2026-09-05'), 0)

    def test_a_change_between_the_last_run_that_had_the_page_and_the_page_going_is_met_once_it_is_back(self):
        self.begin(1, '2026-09-02 08:00', page='r1')(); self.begin('pool', '2026-09-02 08:05', '2026-10-31', page='r1')(); self.night('2026-09-02', '08:10'); shown = lambda: (self.change(1), self.ahead(page='r1'))
        first = self.rule('2026-09-02 09:00', 1.7); self.r.commit('2026-09-02 10:00', [FOUND, MORE], e1='rct'); self.night('2026-09-02', '10:05'); told = self.rows(); self.assertEqual([r[0] for r in told], [first], 'what can be told waits for the page')
        second = self.rule('2026-09-02 11:00', 0.4); self.night('2026-09-02', '11:05'); self.assertEqual([r[0] for r in self.rows()], [first, second]); self.assertEqual(self.waiting('2026-09-02'), 0); told = self.rows(); self.r.commit('2026-09-02 12:00', [FOR, AGAINST, BENEATH], e1='rct'); self.assertEqual(shown(), (0.0, 0.0), 'the page is back, and until the next night it shows the changes')
        self.night('2026-09-02', '12:05'); self.assertEqual((shown(), self.rows()), ((0.0, 0.0), told), 'nothing was filed on the page, and the rule decides')

    def test_code_that_can_count_nothing_yet_holds_up_none_whose_page_is_gone(self):
        self.begin(1, '2026-09-02 08:00', page='r1')(); self.begin('pool', '2026-09-02 08:05', '2026-10-31', page='r1')(); self.night('2026-09-02', '08:10')
        self.r.commit('2026-09-02 09:00', [FOUND, self.N], kinds=('n',), e1='rct'); code = self.rule('2026-09-02 10:00', 1.7, refused='n'); self.assertIsNotNone(self.night('2026-09-02', '10:05')); self.assertNotIn(RC.war(1), self.table())
        self.r.commit('2026-09-02 11:00', [FOR, FOUND, BENEATH], e1='rct'); self.night('2026-09-02', '11:05')
        self.assertEqual((self.change(1), self.ahead(page='r1'), [r[0] for r in self.rows()]), (0.0, 0.0, [code]), 'nothing was filed on the page, and the rule decides')

    def test_a_page_that_is_a_belief_or_a_claim_no_more_is_read_on_the_last_tables_that_had_it_as_one(self):
        """Its key is still in the table of pages, so the tables since were taken for ones that have it, and none of them gives it a Score. Once it is a claim again
        it is asked about what came in between."""
        had = self.tables('2026-09-02 08:00', [('b', 'interest', 'agree', 'r4'), ('r4', 'argument', 'agree', 'g1')], kinds=()); self.begin(1, '2026-09-02 08:10', page='r4')()
        path = os.path.join(self.content, 'pages.csv'); before = H.open_text(path); after = before.replace('r4,,claim', 'r4,,interest'); self.assertNotEqual(after, before)
        with open(path, 'w', encoding='utf-8', newline='') as fh: fh.write(after)
        self.r.put('2026-09-02 09:00', 'kind'); self.assertEqual([k in self.r.repo().pages(self.head()) for k in ('r4', 'r1')], [False, True])
        code = self.rule('2026-09-02 10:00', 1.7); self.night('2026-09-03'); self.assertEqual(self.rows(), [(code, had, self.score('r4', had, 1.0), self.score('r4', had))])
        with open(path, 'w', encoding='utf-8', newline='') as fh: fh.write(before)
        self.r.put('2026-09-03 09:00', 'back'); self.assertEqual(self.change(1), 0.0); self.night('2026-09-04'); self.assertEqual((self.rows(), self.change(1)), ([(code, had, self.score('r4', had, 1.0), self.score('r4', had))], 0.0))

    def test_a_page_that_goes_and_comes_back_has_met_the_change_that_came_in_between(self):
        rows = [FOR, FOUND, BENEATH, self.N]; without = [('b', 'evidence', 'agree', 'e1', dict(source='City survey, 2020'))]
        self.r.commit('2026-09-02 07:00', rows, kinds=('n',), e1='rct'); self.night('2026-09-02', '07:05')
        self.begin(1, '2026-09-02 08:00', page='r1')(); self.begin('pool', '2026-09-02 08:10', '2026-10-31', page='r1')()
        had = self.r.commit('2026-09-02 20:00', rows + [MORE_BENEATH], kinds=('n',), e1='rct'); self.night('2026-09-03')
        shown = lambda: (self.change(1), self.ahead(page='r1'), self.steady('n')); before = shown(); self.assertTrue(all(before))
        for k in range(H.TRIES + 1): self.r.commit(f'2026-09-03 08:{k:02d}', without + [AGAINST] * (k % 2), e1='rct')
        self.night('2026-09-04')
        self.assertEqual((H.read(self.content)['r1'][-1].score, H.read(self.content)['n'][-1].score), (None, None), 'neither page is recorded as gone')
        self.rule('2026-09-04 09:00', 1.7); self.night('2026-09-04', '09:05')
        self.r.commit('2026-09-04 20:00', rows + [MORE_BENEATH], kinds=('n',), e1='rct'); self.night('2026-09-05')
        self.assertEqual(shown(), before, 'the tables are what they were, and a side is ahead by the rule')
        self.assertEqual({k[0]: [r.tables for r in v] for k, v in self.table().items() if k[1] != 'b'}, {'belief': [had], 'war': [had], 'pool': [had]}, 'a page that was gone is counted on the last tables that had it')

    def test_a_page_that_no_tables_both_can_count_have_ever_had_stops_the_job_until_somebody_has_told_it(self):
        """A war over a page that has a Score today, and that no tables the code in between could count have ever had. Passed over, it would be settled with
        the change in it. What a person writes stands as they wrote it."""
        self.gone_and_back(lambda: (self.begin(1, '2026-09-02 08:10', '2026-09-03', page='n')(), self.begin('pool', '2026-09-02 08:20', '2026-09-03', page='n')(), self.begin(2, '2026-09-02 08:30')())); end, began = self.score('n'), W.read(self.content)[0]['start']
        for today in ('2026-09-03', '2026-09-04'):
            said = self.stopped(today); self.assertRegex(said, r'cannot be told for war 1 \(no tables that have the page n can be counted both by the code at [0-9a-f]{40} and by the code before it\), war 1 \(.*, pool n 2026-09-03 \(')
        self.assertNotIn('war 2', said); lines = re.search(r'the same number in both to leave nothing out: (.*)\n', said)[1].split(' and '); self.assertEqual([line.split(',')[:3] for line in lines], [['war', '1', '']] * 2 + [['pool', 'n', '2026-09-03']] * 2)
        first, second = (line.split(',')[4] for line in lines[:2]); was = H.open_text(RC.path(self.content))
        with open(RC.path(self.content), 'a', encoding='utf-8') as fh: fh.write('\n'.join(lines) + '\n')
        self.assertEqual(len(H.unread(self.content)), 4, 'added as the error gives it, a line leaves the change in without anybody having decided that')
        with open(RC.path(self.content), 'w', encoding='utf-8') as fh: fh.write(was + '\n'.join(line.replace('BEFORE,AFTER', '0.50,0.75' if second in line else '0.00,0.00') for line in lines) + '\n')
        self.r.put('2026-09-04 08:00', 'told'); self.assertEqual(H.unread(self.content), []); self.assertIsNotNone(self.night('2026-09-04', '09:05')); self.night('2026-09-05')
        self.assertEqual((MK.read_marks(self.content), self.change(1), self.ahead('2026-09-03', 'n')), ({('n', '2026-09-03'): end}, *[MK.shown(end - began - 0.25)] * 2)); self.assertEqual(self.rows(), [(first, '', 0.0, 0.0), (second, '', 0.5, 0.75)])
        row = next(w for w in W.read(self.content) if w['war'] == '1'); table = self.table()
        self.assertEqual([r.code for r in W.reading(row, '2026-12-01', self.score, lambda p, d: end, lambda n: table[RC.war(n)])['recounts']], [second], 'the page of a war lists a change that did nothing')


class TestWhatTheJobWroteIsLost(TheJob):
    """Somebody takes the job's commit back, or loses some of what it wrote in a merge. No war, no bet and no belief is asked about a change twice, so what was
    lost counted for good, and the job had nothing more to do. It goes on from what its last run left, whatever has been done to its files since."""

    def setUp(self):
        super().setUp()
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')
        self.begin(1, '2026-09-02 08:00')(); self.begin('pool', '2026-09-02 08:10', '2026-10-31')(); self.r.commit('2026-09-02 20:00', [FOR, FOUND, BENEATH], e1='rct'); self.night('2026-09-03'); self.before = self.shown(); self.assertTrue(all(self.before))
        self.rule('2026-09-03 09:00', 1.7); self.night('2026-09-03', '09:05'); self.held, self.job = self.table(), self.r.git('log', '-1', '--format=%H', f'--grep=^{H.COUNTED_FROM}: ')
        self.assertEqual((self.shown(), sorted(k[0] for k in self.held)), (self.before, ['belief', 'pool', 'war']))

    def shown(self): return self.change(1), self.ahead(), self.steady()

    def files(self): return [H.open_text(os.path.join(self.content, f)) for f in (H.FILE, H.DAYS, RC.FILE)]

    def comes_back(self, today='2026-09-03', at='10:05'):
        self.assertNotEqual(self.shown(), self.before, 'nothing was lost, so this test shows nothing'); self.assertGreater(self.waiting(today), 0, 'the next run finds nothing to do')
        self.night(today, at); self.assertEqual(self.shown(), self.before); self.assertRegex(self.said, r'::warning::recounts\.csv had lost what the job wrote of war 1, and it is put back\n')
        self.assertEqual(self.waiting(today), 0)

    def test_its_commit_is_taken_back(self):
        left = self.files(); self.r.git('revert', '--no-edit', self.job, at='2026-09-03 10:00 +0000'); self.assertEqual(self.table(), {}); self.comes_back(); self.assertEqual((self.table(), self.files()), (self.held, left))

    def test_and_the_rule_changes_again_before_the_next_run(self):
        """What a belief's next change is measured on is the last day the last run recorded. With one of the files taken back alone, it was an earlier one."""
        self.r.git('revert', '--no-edit', self.job, at='2026-09-03 10:00 +0000'); self.rule('2026-09-03 10:02', 0.4); self.comes_back(); self.assertEqual({k[0]: len(v) for k, v in self.table().items()}, {'belief': 2, 'war': 2, 'pool': 2})
        first = self.r.repo().runs()[-1][0]
        for n, (f, times) in enumerate(((H.FILE, 2.3), (H.DAYS, 3.1), (RC.FILE, 0.7))):
            with open(os.path.join(self.content, f), 'w', encoding='utf-8') as fh: fh.write(self.r.git('show', f'{first}:{H.AT}content/{f}') + '\n')
            self.r.put(f'2026-09-03 11:{n}0', 'taken back'); self.rule(f'2026-09-03 11:{n}2', times); self.night('2026-09-03', f'11:{n}5')
            self.assertEqual((self.shown(), {k[0]: len(v) for k, v in self.table().items()}), (self.before, dict.fromkeys(('belief', 'war', 'pool'), 3 + n)), f)

    def test_whichever_of_its_files_is_taken_back(self):
        """One of the three alone read as a change in the rule, or as a line the record had never had, and the number a game keeps for a belief was wrong from then on."""
        names, left, shown = (H.FILE, H.DAYS, RC.FILE), self.files(), self.shown(); first = self.r.repo().runs()[-1][0]
        before = {f: self.r.git('show', f'{first}:{H.AT}content/{f}') + '\n' for f in (H.FILE, H.DAYS)}
        for n, back in enumerate(b for k in (1, 2, 3) for b in itertools.combinations(names, k)):
            for at in ('taken back', 'gone'):
                for f in back:
                    path = os.path.join(self.content, f); os.remove(path)
                    if at == 'taken back' and f in before:
                        with open(path, 'w', encoding='utf-8') as fh: fh.write(before[f])
                self.r.put(f'2026-09-03 1{n}:00', at); self.assertTrue(all((was != now) == (f in back) for f, was, now in zip(names, left, self.files())), (back, at)); self.assertGreater(self.waiting('2026-09-03'), 0, f'{back} {at}, and the next run finds nothing to do')
                done = self.night('2026-09-03', f'1{n}:05'); self.assertEqual((self.files(), self.shown(), self.waiting('2026-09-03')), (left, shown, 0), (back, at))
                self.assertEqual(done['days'], ['2026-09-01', '2026-09-02'][at == 'taken back':] if H.DAYS in back else [], 'its commit says it added what it did not')
                self.assertEqual('::warning::history.csv or history_days.csv is not as the last run left it' in self.said, back != (RC.FILE,), 'what a person did there is undone without a word')

    def test_two_things_are_lost_before_the_next_run(self):
        """The lines go in a merge, and then a night's work is taken back, which had left them as they were."""
        self.r.commit('2026-09-03 20:00', [FOR, FOUND, BENEATH, MORE], e1='rct'); self.night('2026-09-04'); night, left, shown = self.r.git('log', '-1', '--format=%H', f'--grep=^{H.COUNTED_FROM}: '), self.files(), self.shown(); self.assertNotEqual((night, shown), (self.job, self.before))
        RC.write(self.content, {}); self.r.put('2026-09-04 07:00', 'a merge put right by hand'); self.r.git('revert', '--no-edit', night, at='2026-09-04 08:00 +0000'); self.assertEqual((self.table(), H.read_days(self.content)[-1][0]), ({}, '2026-09-02'))
        self.night('2026-09-05'); self.assertEqual((self.files(), self.shown()), (left, shown))

    def test_a_record_the_last_run_got_wrong_is_not_put_back_over_what_a_person_made_of_it(self):
        """Somebody sees a wrong Score on a day that is past and puts it right by hand. The run works every day out again, and does not take its last word for it."""
        right = self.files(); lines = H.read(self.content); score = lines['b'][0].score
        with open(os.path.join(self.content, H.FILE), 'w', encoding='utf-8') as fh: fh.write(right[0].replace(f'2026-09-01,b,{score:.2f}', f'2026-09-01,b,{score + 1:.2f}'))
        self.assertEqual((H.read(self.content)['b'][0].score, H.read(self.content)['b'][-1].score), (MK.shown(score + 1), lines['b'][-1].score)); self.r.put('2026-09-03 10:00', f'record\n\n{H.COUNTED_FROM}: {self.head()}')
        self.assertEqual(self.waiting('2026-09-03'), 0, 'the next run would have found it by itself, so this test shows nothing')
        with open(os.path.join(self.content, H.FILE), 'w', encoding='utf-8') as fh: fh.write(right[0])
        self.r.put('2026-09-03 10:02', 'put right by hand'); self.assertGreater(self.waiting('2026-09-03'), 0); self.night('2026-09-03', '10:05'); self.assertEqual((self.files(), self.shown()), (right, self.before))
        self.r.commit('2026-09-03 20:00', [FOR, FOUND, BENEATH, MORE], e1='rct'); self.night('2026-09-04'); self.assertEqual((H.read(self.content)['b'][0].score, self.waiting('2026-09-04')), (score, 0))

    def test_a_bet_that_has_been_paid_keeps_its_line_whatever_another_branch_called_the_change(self):
        """The record was brought up to date by hand on the branch the change was made on, and merged with that branch's lines. The change then stood there
        under two names, was left out twice of all that was over, and the money went to the other side."""
        self.begin(2, '2026-09-03 10:00', '2026-09-04')(); self.begin('pool', '2026-09-03 10:10', '2026-09-04')(); self.rule('2026-09-03 11:00', 0.4); self.r.commit('2026-09-03 12:00', [FOR, FOUND, BENEATH, MORE], e1='rct'); self.night('2026-09-05')
        held, files = self.table(), self.files(); over = lambda: (self.change(2), self.pool('2026-09-04')['settled'], self.pool('2026-09-04')['line_now'], self.steady()); was = over()
        self.assertEqual((was[1], sorted(MK.read_marks(self.content))), ('agree', [('b', '2026-09-04')])); self.assertLess(abs(was[0]), abs(RC.left_out(held[RC.war(2)])), 'counted twice, the change would not turn the bet, so this test shows nothing')
        RC.write(self.content, {which: [r._replace(code=r.code[::-1]) for r in rows] for which, rows in held.items()}); self.r.put('2026-09-05 08:00', 'a merge settled with the lines of the branch'); self.assertEqual(over(), was)
        self.assertGreater(self.waiting('2026-09-05'), 0); self.night('2026-09-05', '09:05'); self.assertEqual((over(), self.table(), self.files(), self.waiting('2026-09-05')), (was, held, files, 0))

    def test_a_line_for_a_version_the_branch_never_held_goes_while_its_war_is_running(self):
        """A person can mistype the version. The change is met under its own name, so that line would leave it out twice, and the last run before a Score is written down takes it out."""
        self.begin(2, '2026-09-03 09:30', '2026-09-04')(); self.rule('2026-09-03 09:40', 0.4); self.r.commit('2026-09-03 12:00', [FOR, FOUND, BENEATH, MORE], e1='rct'); self.night('2026-09-04'); held, was = self.table(), self.change(2)
        RC.write(self.content, {which: rows + [r._replace(code=r.code[::-1], tables='') for r in rows] if which[0] == 'war' else rows for which, rows in held.items()}); self.r.put('2026-09-04 08:00', 'by hand'); self.assertNotEqual(self.change(2), was)
        self.assertEqual((MK.read_marks(self.content), MARKS.waiting(self.content, datetime.date(2026, 9, 5))), ({}, [('b', '2026-09-04')]))
        self.night('2026-09-05'); self.assertEqual((self.change(2), self.table(), sorted(MK.read_marks(self.content))), (was, held, [('b', '2026-09-04')]))
        self.assertEqual(self.said.count('::warning::recounts.csv has a line of war'), 2)

    def test_a_line_put_back_stands_where_its_change_was_made(self):
        """A war's file lists its changes the oldest first."""
        self.rule('2026-09-03 10:00', 0.4); self.night('2026-09-03', '10:05'); left, both = self.files(), [r.code for r in self.table()[RC.war(1)]]; self.assertEqual(len(both), 2)
        for n, code in enumerate(both):
            RC.write(self.content, {which: [r for r in rows if r.code != code] for which, rows in self.table().items()}); self.r.put(f'2026-09-03 11:0{n}', 'one of the two'); self.assertEqual(len(self.table()[RC.war(1)]), 1)
            self.night('2026-09-03', f'11:1{n}'); self.assertEqual([r.code for r in self.table()[RC.war(1)]], both); self.assertEqual(self.files(), left)

    def test_only_the_lines_are_lost(self):
        RC.write(self.content, {}); self.r.put('2026-09-03 10:00', 'a merge put right by hand'); self.comes_back(); self.assertEqual(self.table(), self.held)

    def test_a_line_somebody_has_put_other_numbers_in_stands(self):
        table = self.table(); row = table[RC.war(1)][0]; RC.met(table, RC.war(1), row._replace(now=row.now + 1)); RC.write(self.content, table); self.r.put('2026-09-03 10:00', 'by hand'); self.assertEqual(self.waiting('2026-09-03'), 0)
        self.night('2026-09-04'); self.assertEqual(self.table()[RC.war(1)], [row._replace(now=row.now + 1)])

    def test_a_line_a_person_wrote_is_never_written_over(self):
        """A war over a claim that has gone is asked again, once the claim is back, about what changed in between. What the job works out then takes the place of
        its own line and never of a person's, which is one that names no version of the tables."""
        for war, minute in ((2, 10), (3, 15)): self.begin(war, f'2026-09-03 09:{minute}', page='r1')()
        self.night('2026-09-03', '09:20'); self.r.commit('2026-09-03 09:30', [FOUND], e1='rct'); self.rule('2026-09-03 09:40', 0.4); self.night('2026-09-03', '09:45'); table = self.table(); [row] = table[RC.war(2)]; self.assertEqual(table[RC.war(3)], [row])
        table[RC.war(2)], table[RC.war(3)] = [row._replace(tables='', now=row.now + 1)], [row._replace(now=row.now + 1)]; RC.write(self.content, table); self.r.put('2026-09-03 09:50', 'by hand'); self.assertEqual(self.waiting('2026-09-03'), 0)
        self.night('2026-09-04'); self.assertEqual((self.table()[RC.war(2)], self.table()[RC.war(3)]), (table[RC.war(2)], table[RC.war(3)]))
        self.r.commit('2026-09-04 11:00', [FOR, FOUND, BENEATH], e1='rct'); self.night('2026-09-04', '11:05'); self.assertEqual(self.table()[RC.war(2)], table[RC.war(2)]); self.assertEqual(self.table()[RC.war(3)], [row], 'the job was not asked again, so this test shows nothing')

    def test_a_line_a_person_wrote_before_the_job_met_the_change_holds_nothing_up(self):
        """The job works out another number than theirs, and does not wait for a line that says its own."""
        self.begin(2, '2026-09-03 10:00', '2026-09-04')(); self.rule('2026-09-03 11:00', 0.4); code = self.head(); wait = lambda: H.waiting_for_a_change(self.content, self.r.repo(), '2026-09-05'); self.assertEqual(wait(), {('b', '2026-09-04'), ('b', '2026-10-31')})
        theirs = RC.Recount(code, '2026-09-03', '', 1.0, 3.0); table = self.table()
        for which in (RC.war(2), self.pool_b()): RC.met(table, which, theirs)
        RC.write(self.content, table); self.r.put('2026-09-04 08:00', 'by hand'); self.assertEqual(wait(), set()); self.night('2026-09-05')
        self.assertEqual((self.table()[RC.war(2)], self.table()[self.pool_b()][-1], self.change(2), sorted(MK.read_marks(self.content))), ([theirs], theirs, -2.0 + MK.shown(self.score('b') - W.read(self.content)[-1]['start']), [('b', '2026-09-04')]))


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

    def setUp(self):
        super().setUp()
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')

    def test_no_later_change_touches_a_war_or_a_pool_that_is_over(self):
        self.begin(1, '2026-09-02 08:00', '2026-09-03')(); self.begin('pool', '2026-09-02 08:10', '2026-09-03')(); self.begin(2, '2026-09-02 08:20')(); start = self.score()
        self.r.commit('2026-09-03 08:00', [FOR, FOUND, BENEATH], e1='rct'); filed = MK.shown(self.score() - start)
        self.rule('2026-09-03 09:00', 1.7); self.night('2026-09-03', '09:05'); self.night('2026-09-04')
        self.assertEqual(set(MK.read_marks(self.content)), {('b', '2026-09-03')})
        ended = self.change(1), self.pool('2026-09-03'), self.table()[RC.war(1)], self.table()[self.pool_b('2026-09-03')]
        self.assertGreater(filed, 0); self.assertEqual((ended[0], ended[1]['settled'], MK.shown(ended[1]['mark'] - ended[1]['line_now'])), (filed, 'agree', filed))
        self.rule('2026-09-04 09:00', 0.4); self.night('2026-09-04', '09:05')
        self.assertEqual((self.change(1), self.pool('2026-09-03'), self.table()[RC.war(1)], self.table()[self.pool_b('2026-09-03')]), ended)
        self.assertEqual(len(self.table()[RC.war(2)]), 2, 'the war still running met no second change, so this test shows nothing')

    def test_a_change_made_in_the_hours_before_the_job_runs_has_no_part_in_it(self):
        """GitHub starts the job up to six hours after midnight. The Score was once counted by the code that stood when the job ran, so a
        change made in those hours moved the number a bet was paid from, and nothing said so."""
        self.begin(1, '2026-09-02 08:00', '2026-09-03')(); self.begin('pool', '2026-09-02 08:10', '2026-09-03')(); start = self.score()
        self.r.commit('2026-09-03 08:00', [FOR, AGAINST, BENEATH, MORE], e1='rct'); end = self.score(); self.assertLess(0, end - start)
        self.rule('2026-09-04 00:30', -1.7); self.r.commit('2026-09-04 01:00', [FOR, FOUND, BENEATH], e1='rct'); repo = self.r.repo()
        self.assertEqual(H.to_meet(self.content, repo, H.Chain(repo), '2026-09-04'), [], 'one that is over is said to meet a change made after it'); self.night('2026-09-04')
        self.assertEqual((MK.read_marks(self.content), self.change(1), self.pool('2026-09-03')['settled']), ({('b', '2026-09-03'): end}, MK.shown(end - start), 'agree'))
        self.assertEqual([k[0] for k in self.table()], ['belief'], 'a war or a pool that was over met a change made after it')

    def test_the_last_day_is_counted_in_the_order_things_came(self):
        self.begin(1, '2026-09-02 08:00', '2026-09-03')(); self.begin('pool', '2026-09-02 08:10', '2026-09-03')(); at = [self.score()]
        self.r.commit('2026-09-03 08:00', [FOR, FOUND, BENEATH], e1='rct'); at.append(self.score())
        self.rule('2026-09-03 12:00', 1.7); at.append(self.score()); self.r.commit('2026-09-03 20:00', [FOR, FOUND, BENEATH, MORE, MORE_BENEATH], e1='rct'); at.append(self.score())
        self.r.commit('2026-09-04 00:10', [FOR], e1='rct'); self.rule('2026-09-04 00:20', 0.4); self.night('2026-09-04')
        filed = MK.shown(MK.shown(at[1] - at[0]) + MK.shown(at[3] - at[2])); self.assertNotEqual(filed, MK.shown(at[3] - at[0]))
        self.assertEqual((self.change(1), MK.read_marks(self.content)), (filed, {('b', '2026-09-03'): at[3]})); self.assertEqual(MK.shown(at[3] - self.pool('2026-09-03')['line_now']), filed)

    def test_a_day_the_new_code_cannot_read_is_counted_by_the_code_it_had(self):
        rows = [FOR, FOUND, BENEATH, ('n', 'argument', 'agree', 'r4')]; self.begin(1, '2026-09-02 08:00', '2026-09-03')(); start = self.score()
        self.r.commit('2026-09-03 08:00', rows, kinds=('n',), e1='rct'); end = self.score()
        self.r.commit('2026-09-04 00:10', rows[:3] + [MORE], e1='rct'); self.rule('2026-09-04 00:20', 1.7, refused='n'); self.night('2026-09-04')
        self.assertIn('The tables of 2026-09-03 cannot be read by the code in force now', self.said); self.assertEqual((MK.read_marks(self.content), self.change(1)), ({('b', '2026-09-03'): end}, MK.shown(end - start)))

    def test_a_last_day_that_ends_with_versions_nobody_could_publish_is_settled_by_the_one_its_page_showed(self):
        """A page the site cannot read is filed on a war's last day, and versions of the tables and of the code follow it, more than were once
        looked through. The job stopped for that one war every night, with every other war and bet waiting behind it."""
        good, n = [FOR, FOUND, BENEATH], ('n', 'argument', 'agree', 'r4'); self.rule('2026-09-02 07:00', 1.0, refused='n')
        self.begin(1, '2026-09-02 08:00', '2026-09-03')(); self.begin(2, '2026-09-02 08:10', '2026-09-04', page='r1')(); self.begin('pool', '2026-09-02 08:20', '2026-10-31')(); self.night('2026-09-03')
        tables, code = self.head_tables(), self.rule('2026-09-03 07:00', 1.7, refused='n')
        for k in range(H.TRIES + 1): self.r.commit(f'2026-09-03 08:{k:02d}', good + [n] + [MORE] * (k % 2), kinds=('n',), e1='rct')
        for k in range(H.TRIES + 1): self.rule(f'2026-09-03 09:{k:02d}', 2.3, refused='n')
        self.r.commit('2026-09-04 08:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-04 09:00', 0.4, refused='n'); self.night('2026-09-05', '00:27')
        self.assertIn('The last tables of 2026-09-03 cannot be counted by the code that stood there', self.said)
        self.assertEqual(MK.read_marks(self.content), {('b', '2026-09-03'): self.score('b', tables, 1.7), ('r1', '2026-09-04'): self.score('r1')})
        self.assertEqual((self.change(1), self.change(2), self.ahead()), (0.0,) * 3, 'nothing these rest on was filed where a page could show it, and a side is ahead')
        self.assertEqual(self.table()[RC.war(1)], [RC.Recount(code, '2026-09-03', tables, self.score('b', tables, 1.0), self.score('b', tables, 1.7))])

    def test_a_last_day_nothing_can_be_counted_for_holds_up_nobody_else(self):
        """The machine the job runs on has moved to a Python that cannot run the code of that time."""
        self.begin(1, '2026-09-02 08:00', '2026-09-03')(); self.rule('2026-09-03 09:00', 2.3); self.rule('2026-09-04 09:00', 1.7); self.begin(2, '2026-09-04 09:10', '2026-09-05')(); self.begin('pool', '2026-09-04 09:20', '2026-10-31')(); self.rule('2026-09-04 10:00', 0.4)
        ask, line = H.Repo.ask, self.r.repo().line(); old = {v.commit for v in line if v.code and v.day < '2026-09-04'}; self.assertEqual(len(old), 2)
        with mock.patch.object(H.Repo, 'ask', lambda repo, code, *more: 'SyntaxError: invalid syntax' if code in old else ask(repo, code, *more)):
            self.assertIsNotNone(self.night('2026-09-06', '00:27', settle=False), 'the job stopped')
            self.assertIn('::warning::Nothing by the last day of war 1 can be counted by its own code', self.said); self.assertNotIn('war 2', self.said); self.assertNotIn('pool', self.said)
            with contextlib.redirect_stdout(io.StringIO()) as said: got = self.settle('2026-09-06')
        self.assertEqual((got, MARKS.waiting(self.content, datetime.date(2026, 9, 6))), ([('b', '2026-09-05', self.score())], [('b', '2026-09-03')])); self.assertIn('::warning::No version by the end of 2026-09-03 can be counted by its own code (SyntaxError', said.getvalue())
        self.assertEqual((self.change(2), self.ahead(), RC.war(1) in self.table()), (0.0, 0.0, False), 'nothing was filed, and a side is ahead')

    def test_what_is_filed_on_the_day_after_has_no_part_in_what_a_change_did_on_the_last(self):
        """The new code could not count the tables it was put beside, and the ones put right that evening it could. What it did was read from the last
        tables it had stood beside when the job ran, so what somebody filed after midnight decided a war that was over."""
        self.r.commit('2026-09-02 07:00', [FOR, FOUND, ('n', 'argument', 'agree', 'r4')], kinds=('n',), e1='rct'); self.begin(1, '2026-09-02 08:00', '2026-09-03')(); self.begin('pool', '2026-09-02 08:10', '2026-09-03')(); start = self.score(); self.night('2026-09-03')
        code = self.rule('2026-09-03 10:00', 1.7, refused='n'); self.stopped('2026-09-03'); right = self.r.commit('2026-09-03 12:00', [FOR, FOUND, MORE], e1='rct'); was, end = self.score(times=1.0), self.score()
        self.r.commit('2026-09-04 02:00', [FOUND, MORE, ('b', 'argument', 'agree', 'r4'), ('b', 'argument', 'agree', 'x2')], e1='rct'); self.night('2026-09-04', '05:00')
        filed = MK.shown(was - start); self.assertTrue(filed); row = [RC.Recount(code, '2026-09-03', right, was, end)]
        self.assertEqual((self.change(1), MK.shown(MK.read_marks(self.content)['b', '2026-09-03'] - self.pool('2026-09-03')['line_now'])), (filed, filed)); self.assertEqual((self.table()[RC.war(1)], self.table()[self.pool_b('2026-09-03')]), (row, row))

    def test_a_run_in_the_minutes_after_midnight_goes_by_nothing_of_the_new_day(self):
        """A run that starts within ten minutes of midnight works from the day before (marks.yml), and the branch may hold versions of the new one. The
        code of the last evening never stood on that day, and was once counted, for a war of that day, on tables put right after it."""
        self.r.commit('2026-09-02 07:00', [FOR, FOUND, BENEATH], e1='rct'); self.begin(1, '2026-09-02 08:00', '2026-09-03')(); self.begin('pool', '2026-09-02 08:10', '2026-09-03')(); start = self.score(); self.night('2026-09-03')
        self.rule('2026-09-03 20:00', 1.7, refused='x1'); self.r.commit('2026-09-04 00:02', [FOR, FOUND], e1='rct'); self.rule('2026-09-04 00:05', 1.7)
        self.night('2026-09-03', '23:59'); self.assertEqual((MK.read_marks(self.content), set(self.table()) - {BELIEF_B}), ({}, set())); self.night('2026-09-04', '00:40')
        self.assertEqual((MK.read_marks(self.content), self.change(1), self.pool('2026-09-03')['line_now']), ({('b', '2026-09-03'): start}, 0.0, start), 'nothing was filed by the last day, and a side is ahead')

    def test_code_that_could_count_nothing_on_the_last_evening_stops_no_run_once_it_can(self):
        """The tables are put right two minutes after midnight. The war was over by then, whatever day the run works from, and no page showed a Score by
        that code while it ran."""
        good, n = [FOR, FOUND, BENEATH], ('n', 'argument', 'agree', 'r4'); self.r.commit('2026-09-02 07:00', good, e1='rct'); self.begin(1, '2026-09-02 08:00', '2026-09-03')(); start = self.score(); self.night('2026-09-03')
        self.r.commit('2026-09-03 19:00', good + [n], kinds=('n',), e1='rct'); self.rule('2026-09-03 20:00', 1.7, refused='n'); self.stopped('2026-09-03'); self.r.commit('2026-09-04 00:02', good, e1='rct')
        self.assertIsNotNone(self.night('2026-09-03', '23:59')); self.assertNotIn(RC.war(1), self.table()); self.night('2026-09-04', '00:40')
        self.assertEqual((MK.read_marks(self.content), self.change(1)), ({('b', '2026-09-03'): start}, 0.0), 'nothing was filed that it rests on, and a side is ahead')

    def head_tables(self): return next(v.commit for v in reversed(self.r.repo().line()) if v.tables)

    def test_a_change_that_moved_nothing_holds_up_no_score(self):
        """Such a change is not written down, and on a day with nothing filed the record has nothing to add either, so nothing the job writes says
        that the war has met it."""
        self.begin(1, '2026-09-02 08:00', '2026-09-03')(); self.night('2026-09-03'); self.rule('2026-09-03 09:00', 1.0)
        with contextlib.redirect_stdout(io.StringIO()): self.assertIsNone(H.update(self.content, self.r.repo(), '2026-09-04')); got = self.settle('2026-09-04')
        self.assertEqual((got, self.change(1), self.waiting('2026-09-04')), ([('b', '2026-09-03', self.score())], 0.0, 1))

    def test_no_score_is_written_down_until_the_change_has_been(self):
        """A Score is written down once. Taken before the job knows what the rule did, it would decide a bet by the change, and nothing could
        put it right."""
        self.begin(1, '2026-09-02 08:00', '2026-09-03')(); self.begin(2, '2026-09-02 08:10', '2026-09-03', page='r1')()
        self.night('2026-09-03'); self.rule('2026-09-03 23:00', 1.7); self.begin('pool', '2026-09-03 23:30', '2026-10-31')(); both = [('b', '2026-09-03'), ('r1', '2026-09-03')]
        def settle():
            with contextlib.redirect_stdout(io.StringIO()) as said: return self.settle('2026-09-04'), said.getvalue()
        got, said = settle(); self.assertEqual((got, MK.read_marks(self.content)), ([], {}))
        self.assertEqual(said, '::warning::How Scores are counted has changed, and what that did is not written down yet, so b on 2026-09-03, r1 on 2026-09-03 goes on waiting (history.py --record)\n', 'one reason is given once')
        self.assertEqual(MARKS.waiting(self.content, datetime.date(2026, 9, 4)), both); self.night('2026-09-04', settle=False)
        self.assertEqual(settle(), ([(k, d, self.score(k)) for k, d in both], '')); self.assertEqual((self.change(1), self.change(2)), (0.0, 0.0), 'nothing was filed, and the rule decided a war')


class TestTheRecordBesideTheRuleInForce(TheJob):
    """How far a change moved a belief is read from the last day recorded: the record has it by the old rule, and the run has just counted
    it by the new."""

    def day_of(self): return {k[1]: [next(d for d, commit, _ in H.read_days(self.content) if commit == r.tables) for r in rows] for k, rows in self.table().items() if k[0] == RC.BELIEF}

    def test_a_run_that_is_taken_back_with_no_war_and_no_bet_open_is_done_again(self):
        """What a page's Score History showed was the old rule's until something was filed, because nothing in the repository was newer than the run."""
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02'); self.rule('2026-09-02 09:00', 1.7); self.night('2026-09-02', '09:05')
        files = lambda: [H.open_text(os.path.join(self.content, f)) for f in (H.FILE, H.DAYS, RC.FILE)]; left, steady, score = files(), self.steady(), self.score()
        self.r.git('revert', '--no-edit', self.r.repo().runs()[0][0], at='2026-09-02 10:00 +0000'); self.assertNotEqual(H.read(self.content)['b'][-1].score, score, 'the run left nothing to take back, so this test shows nothing')
        self.assertGreater(self.waiting('2026-09-03'), 0); self.night('2026-09-03'); self.assertEqual((files(), self.steady(), H.read(self.content)['b'][-1].score, self.waiting('2026-09-03')), (left, steady, score, 0))

    def test_a_belief_that_is_gone_or_new_takes_the_line_it_should(self):
        self.r.commit('2026-09-01 09:00', [FOR, FOUND, ('n', 'argument', 'agree', 'r4')], kinds=('n',), e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')
        self.r.commit('2026-09-02 09:00', [FOR, FOUND, ('g1', 'argument', 'agree', 'x2')], kinds=('g1',), e1='rct'); self.night('2026-09-03')
        self.assertIsNone(H.read(self.content)['n'][-1].score, 'the belief that was taken off is not recorded as gone')
        code, real, read = self.rule('2026-09-03 09:00', 1.7), H._measure, []
        with mock.patch.object(H, '_measure', lambda asked: read.append(asked[2]) or real(asked)): self.night('2026-09-03', '09:05')
        self.assertEqual(len(read), 1 + 2, 'past the look at the last day that finds the rule changed, a day is counted more than once')
        self.assertEqual(self.day_of(), {'b': ['2026-09-02'], 'g1': ['2026-09-02'], 'n': ['2026-09-01']}, 'a belief that is gone is counted on the last day it was there, and one filed on the last day on that day')
        self.assertEqual({(r.code, r.day) for rows in self.table().values() for r in rows}, {(code, '2026-09-03')}, 'the change is named by the version that made it')

    def test_a_page_the_record_has_as_gone_has_no_score_to_hold_the_new_one_against(self):
        """The old rule had the page as gone and the new one finds it in the same tables: the last day both have it on says."""
        held = [('2026-09-01', 'c1', 1), ('2026-09-02', 'c2', 1)]; both = H.BothWays({'a': [H.Line('2026-09-01', 0.5, None, []), H.Line('2026-09-02', None, None, [])]}, held)
        for day, version, _ in held: both.take(day, version, {'a': types.SimpleNamespace(score=0.9, kind='belief')})
        self.assertEqual(both.at, {'a': ('2026-09-01', 'c1', 0.5, 0.9, 'belief')})

    def test_a_day_the_new_code_reads_from_later_tables_is_counted_on_the_ones_it_was_recorded_from(self):
        """The old code could not read the last tables of a day, so the day was recorded from the ones before them, and the new
        code reads the last. What was filed between the two is no part of the change."""
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0, refused='n'); self.night('2026-09-02')
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct'); recorded, was = self.head(), self.score()
        self.r.commit('2026-09-02 20:00', [FOR, FOUND, BENEATH, MORE, ('n', 'argument', 'agree', 'r4')], kinds=('n',), e1='rct'); self.night('2026-09-03')
        self.assertEqual(H.read_days(self.content)[-1][:2], ('2026-09-02', recorded)); self.rule('2026-09-03 09:00', 1.7); self.night('2026-09-03', '09:05')
        self.assertNotEqual(H.read_days(self.content)[-1][:2], ('2026-09-02', recorded), 'the day still reads from the same tables, so this test shows nothing')
        self.assertEqual([(r.tables, r.was, r.now) for r in self.table()[BELIEF_B]], [(recorded, was, self.score('b', recorded))])
        self.assertEqual({key for of, key, *_ in self.table() if of == RC.BELIEF}, {'b'}, 'a belief only the later tables have was never recorded by the old rule, and is said to have been moved by the new one')

    def test_a_belief_that_is_gone_is_counted_on_the_tables_its_last_day_was_recorded_from(self):
        """The new code reads that day from later tables than the old one could, so nothing it works out again says what it did to the belief."""
        n, more = ('n', 'argument', 'agree', 'r4'), ('n', 'argument', 'agree', 'g1')
        self.r.commit('2026-09-01 09:00', [FOR, FOUND, n], kinds=('n',), e1='rct'); self.rule('2026-09-01 10:00', 1.0, refused='x2'); self.night('2026-09-02')
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, n, more], kinds=('n',), e1='rct'); recorded, was = self.head(), self.score('n')
        self.r.commit('2026-09-02 20:00', [FOR, FOUND, n, ('b', 'argument', 'agree', 'x2')], kinds=('n',), e1='rct'); self.night('2026-09-03')
        self.r.commit('2026-09-03 08:00', [FOR, FOUND], e1='rct'); self.night('2026-09-04')
        self.assertEqual([d[:2] for d in H.read_days(self.content)][1], ('2026-09-02', recorded)); self.assertIsNone(H.read(self.content)['n'][-1].score)
        self.rule('2026-09-04 09:00', 1.7); self.night('2026-09-04', '09:05')
        self.assertNotEqual([d[:2] for d in H.read_days(self.content)][1], ('2026-09-02', recorded), 'the day still reads from the same tables, so this test shows nothing')
        self.assertEqual([(r.tables, r.was, r.now) for r in self.table()[RC.belief('n')]], [(recorded, was, self.score('n', recorded))])
        self.assertEqual([r.tables for r in self.table()[BELIEF_B]], [H.read_days(self.content)[-1][1]], 'one that is still there is no longer counted on the last day')

    def test_where_the_last_day_cannot_be_read_the_newest_day_before_it_says_what_the_rule_did(self):
        rows = [FOR, FOUND, BENEATH]; n = ('n', 'argument', 'agree', 'r4')
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02')
        self.r.commit('2026-09-02 07:00', rows, e1='rct'); self.r.commit('2026-09-03 08:00', rows + [n], kinds=('n',), e1='rct'); self.night('2026-09-04')
        self.rule('2026-09-04 09:00', 1.7, refused='n'); self.r.commit('2026-09-04 09:30', rows, e1='rct'); self.night('2026-09-04', '10:05')
        self.assertEqual(self.day_of(), {'b': ['2026-09-02']}); self.assertIn('what a change in the rule did is read from the newest day before it that can be', self.said)

    def test_the_day_before_one_that_cannot_be_read_is_counted_on_the_tables_it_was_recorded_from_too(self):
        n, g = ('n', 'argument', 'agree', 'r4'), ('g1', 'argument', 'agree', 'x2')
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0, refused='n'); self.night('2026-09-02')
        self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct'); recorded, was = self.head(), self.score()
        self.r.commit('2026-09-02 20:00', [FOR, FOUND, BENEATH, MORE, n], kinds=('n',), e1='rct'); self.night('2026-09-03')
        self.r.commit('2026-09-03 08:00', [FOR, g], kinds=('g1',), e1='rct'); self.night('2026-09-04')
        self.assertEqual([d[:2] for d in H.read_days(self.content)][1], ('2026-09-02', recorded)); self.assertEqual(len(H.read_days(self.content)), 3)
        self.rule('2026-09-04 09:00', 1.7, refused='g1'); self.r.commit('2026-09-04 09:30', [FOR, FOUND], e1='rct'); self.night('2026-09-04', '10:05')
        self.assertEqual([d[0] for d in H.read_days(self.content)], ['2026-09-01', '2026-09-02'], 'the last day can be read after all, so this test shows nothing')
        self.assertNotEqual([d[:2] for d in H.read_days(self.content)][1], ('2026-09-02', recorded), 'the day before still reads from the same tables, so this test shows nothing')
        self.assertEqual([(r.tables, r.was, r.now) for r in self.table()[BELIEF_B]], [(recorded, was, self.score('b', recorded))])

    def test_where_no_recorded_day_can_be_read_the_job_stops_and_nothing_is_settled(self):
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02'); self.begin(1, '2026-09-02 08:00', '2026-09-03')()
        self.rule('2026-09-02 09:00', 1.7, refused='r2'); self.r.commit('2026-09-02 09:30', [FOR, BENEATH], e1='rct')
        self.assertRegex(self.stopped('2026-09-04'), 'None of the days recorded can be counted.*The record is left as it is')
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(self.settle('2026-09-04'), [])
        # the code is put right, and the change is left out then
        self.rule('2026-09-04 09:00', 1.7); self.night('2026-09-04', '09:05'); self.assertTrue(self.table()[RC.war(1)]); self.assertEqual(set(MK.read_marks(self.content)), {('b', '2026-09-03')})

    def test_a_record_that_names_no_version_the_repository_has_is_worked_out_again_and_stops_nothing(self):
        """The repository was written anew, all its commits pressed into one. What the rule did before that nobody can say, and nobody can put it right."""
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.night('2026-09-02'); was = self.score()
        self.r.git('checkout', '-q', '--orphan', 'anew'); anew = self.r.put('2026-09-02 07:00', 'written anew'); self.r.git('branch', '-M', 'master'); self.r.git('reflog', 'expire', '--expire=now', '--all'); self.r.git('gc', '-q', '--prune=now')
        self.assertEqual([self.r.repo().holds(commit) for _, commit, _ in H.read_days(self.content)], [False], 'the repository still has the version the record names, so this test shows nothing')
        self.rule('2026-09-02 08:00', 1.7); self.assertIsNotNone(self.night('2026-09-03')); self.assertIn('The last day recorded cannot be counted again', self.said)
        self.assertEqual(([d[:2] for d in H.read_days(self.content)], self.table(), H.read(self.content)['b'][-1].score), ([('2026-09-02', anew)], {}, self.score())); self.assertNotEqual(self.score(), was)

    def test_every_day_is_worked_out_again_on_a_sunday_and_on_a_monday_and_never_by_a_push(self):
        """GitHub keeps one run waiting to begin and drops the one it takes the place of, so a push that came while Sunday's waited once
        cost the round a week."""
        days = [f'2026-09-0{n}' for n in range(5, 9)]
        self.assertEqual([d for d in days if H.every_day_again(d)], ['2026-09-06', '2026-09-07']); self.assertFalse(any(H.every_day_again(d, True) for d in days))


class Branch:
    """What history.Chain reads of a repository, as a test writes it: one word a version, with a c where it changed the code and a t where it changed
    the tables. `cannot` names (the place of a code, the place of the tables it cannot count), and `without` the places of the tables that
    have no page p."""

    def __init__(self, versions, cannot=(), without=()):
        self.at = [H.At(f'v{i}', '2026-09-01', 't' in v, 'c' in v) for i, v in enumerate(versions.split())]
        self.cannot, self.without, self.asked = {(f'v{c}', f'v{t}') for c, t in cannot}, {f'v{t}' for t in without}, []

    def line(self): return self.at
    def pages(self, commit): return {'q'} if commit in self.without else {'p', 'q'}

    def count(self, code, tables):
        self.asked.append((code, tables))
        return f'{code} cannot count {tables}' if (code, tables) in self.cannot else {p: (code, tables) for p in self.pages(tables)}


class TestOneVersionAfterAnother(unittest.TestCase):
    """Which code and which tables a change is counted by and on, with a branch in place of a repository: ct is a version that changed both, - one
    that changed neither."""

    NOW = 99                                     # a war still running goes by everything there is

    def did(self, versions, i, **kw):
        got = H.Chain(Branch(versions, **kw)).did(i, self.NOW)
        return got and (got[0], got[2]['p'], got[3]['p'])

    def test_a_change_is_counted_on_the_tables_the_pages_last_showed_before_it_by_the_code_before_it_and_by_its_own(self):
        self.assertEqual(self.did('ct t - c t', 3), (0, ('v0', 'v1'), ('v3', 'v1')))
        self.assertEqual(self.did('ct t c - c', 4), (2, ('v2', 'v1'), ('v4', 'v1')), 'the code before a change is the last that stood')
        self.assertEqual(self.did('ct t ct t', 2), (0, ('v0', 'v1'), ('v2', 'v1')), 'the tables that came with a change are not the ones before it')
        # what is filed while the code cannot count it is first shown by the code put there after it, and counts by that one
        self.assertEqual(self.did('ct t t t c', 4, cannot=[(0, 2), (0, 3)]), (0, ('v0', 'v1'), ('v4', 'v1')))
        self.assertEqual(self.did('ct t c t c', 4, cannot=[(2, 1), (2, 3)]), (0, ('v0', 'v1'), ('v4', 'v1')), 'and so is what is filed beside code that never stood')

    def test_where_the_new_code_cannot_count_those_the_first_a_page_showed_by_it_are_taken(self):
        self.assertEqual(self.did('ct t ct t t c', 2, cannot=[(2, 1)]), (0, ('v0', 'v2'), ('v2', 'v2')), 'the ones it came with')
        self.assertEqual(self.did('ct t c t t c', 2, cannot=[(2, 1)]), (0, ('v0', 'v3'), ('v2', 'v3')), 'or the first of a later day')

    def test_where_neither_will_do_the_nearest_that_both_can_count_are_taken(self):
        self.assertEqual(self.did('ct t t ct t', 3, cannot=[(3, 2), (0, 3)]), (0, ('v0', 'v1'), ('v3', 'v1')), 'from before the change')
        self.assertEqual(self.did('ct t c t t t', 2, cannot=[(2, 0), (2, 1), (0, 3)]), (0, ('v0', 'v4'), ('v2', 'v4')), 'and from after it where there are none')
        with self.assertRaisesRegex(H.Untold, 'no tables can be counted both by the code at v2 and by the code before it'): self.did('ct t ct', 2, cannot=[(2, 0), (2, 1), (0, 2)])

    def test_code_that_never_stood_is_met_with_the_change_after_it(self):
        self.assertIsNone(self.did('ct t c c', 2, cannot=[(2, 1)])); self.assertEqual(self.did('ct t c c', 3, cannot=[(2, 1)]), (0, ('v0', 'v1'), ('v3', 'v1')))
        with self.assertRaisesRegex(H.Untold, r'the newest code \(v2\) cannot count the tables it stands beside: v2 cannot count v1'): self.did('ct t c', 2, cannot=[(2, 1)])
        self.assertEqual(self.did('ct t c t c', 4, cannot=[(2, 3)]), (2, ('v2', 'v1'), ('v4', 'v1')), 'code that stood until tables came that it cannot count is taken for code that never did')
        with self.assertRaisesRegex(H.Untold, 'no code before v2 can count the tables it stood beside'): self.did('c t c', 2, cannot=[(0, 0), (0, 1)])
        # code stood for all that neither its first tables nor its last can be counted by it, where any in between can: the pages showed those
        between = dict(cannot=[(1, 1), (1, 3)]); self.assertEqual(self.did('ct ct t t c', 1, **between), (0, ('v0', 'v0'), ('v1', 'v0'))); self.assertEqual(self.did('ct ct t t c', 4, **between)[0], 1)
        self.assertEqual(self.did('ct ct t t c', 4, cannot=[(1, 1), (1, 2), (1, 3)])[0], 0)
        n = 5 * H.TRIES; self.assertEqual(self.did('ct' + ' c' * n, n, cannot=[(k, 0) for k in range(1, n)])[0], 0, 'however many never did')

    def test_what_is_over_goes_by_nothing_that_was_put_there_after_it(self):
        """The new code cannot count the tables it was put beside, and can count the ones that came next. It was once counted on the last it had stood
        beside when the job ran, so what was filed on the day after a war's last day said how far the change had moved its Score."""
        on = lambda upto, *cannot: H.Chain(Branch('ct t c t t t', cannot=[(2, 1), *cannot])).did(2, upto)[1]
        self.assertEqual([on(upto) for upto in (3, 4, 5, self.NOW)], [3] * 4)
        nothing_by_then = (0, 3), (2, 0); self.assertEqual(on(5, *nothing_by_then), 4)
        with self.assertRaisesRegex(H.Untold, 'no tables can be counted both by the code at v2'): on(3, *nothing_by_then)
        # one run asks of the same change for a war that is over and for one that goes on
        chain = H.Chain(Branch('ct t c t c', cannot=[(2, 1)])); got = [chain.did(2, upto) for upto in (2, self.NOW, 2)]
        self.assertEqual([g and g[1] for g in got], [None, 3, None], 'the one is given the answer of the other')

    def test_the_pages_go_on_showing_the_version_before_one_its_own_code_cannot_count(self):
        published = lambda versions, i, **kw: H.Chain(Branch(versions, **kw)).published(i)
        self.assertEqual(published('ct t - c', 2), 2); self.assertEqual(published('ct t - c', 3, cannot=[(3, 1)]), 2); self.assertEqual(published('ct t t - ', 3, cannot=[(0, 2)]), 1)
        self.assertEqual(published('ct t c t', 3, cannot=[(2, 3), (2, 1)]), 1)
        with self.assertRaisesRegex(H.Unreadable, 'v0 cannot count v0'): published('ct', 0, cannot=[(0, 0)])
        # however many there are: twelve merges on top of a broken one once stopped the job for good
        n = 5 * H.TRIES; self.assertEqual(published(' '.join(['ct'] * (n + 1)), n, cannot=[(k, k) for k in range(1, n + 1)]), 0)
        with self.assertRaisesRegex(H.Unreadable, 'the repository holds none'): published('- t c', 1)

    def test_a_page_that_was_gone_is_read_on_the_last_version_shown_that_had_it(self):
        def did_to(versions, i, since=0, **kw): return H.Chain(Branch(versions, **kw)).did_to('p', i, since, self.NOW)
        self.assertEqual(did_to('ct t t t c', 4), (3, ('v0', 'v3'), ('v4', 'v3')))
        for gone, on in (((3,), 2), ((2, 3), 1), ((1, 2, 3), 0)): self.assertEqual(did_to('ct t t t c', 4, without=gone), (on, ('v0', f'v{on}'), ('v4', f'v{on}')), gone)
        self.assertEqual(did_to('ct t t t c', 4, without=[2, 3], cannot=[(4, 1)]), (0, ('v0', 'v0'), ('v4', 'v0')), 'the last that have it and both can count')
        self.assertEqual(did_to('ct t t c t', 3, without=[1, 2], cannot=[(3, 0)]), (4, ('v0', 'v4'), ('v3', 'v4')), 'or the first it is back on')
        with self.assertRaisesRegex(H.Untold, 'no tables that have the page p can be counted both by the code at v4'): did_to('ct t t t c', 4, without=[2, 3], cannot=[(4, 1), (4, 0)])
        # the last tables that had it can be ones no page showed, or ones the code that came after them was the first to show
        self.assertEqual(did_to('ct t t t c', 4, without=[3], cannot=[(0, 2)]), (1, ('v0', 'v1'), ('v4', 'v1')))
        self.assertEqual(did_to('ct t t c t c', 5, without=[4], cannot=[(0, 2)]), (3, ('v3', 'v2'), ('v5', 'v2')))
        self.assertEqual(did_to('ct t t t t t c', 6, without=[1, 3, 5], cannot=[(0, 2), (0, 4)]), (0, ('v0', 'v0'), ('v6', 'v0')), 'it came back twice, and no page showed it')
        with self.assertRaisesRegex(H.Untold, 'no tables that have the page p'): did_to('ct t c', 2, without=[0, 1])

    def test_what_was_filed_counts_by_the_code_a_page_first_showed_it_by(self):
        """Made-up histories, held to that sentence: the Score at the end less the one at the beginning less what every change did is what was filed, added up over
        the versions the pages showed one after another. Some code cannot count some tables, and the page goes and comes back."""
        seen = collections.Counter()
        for seed in range(5000):
            rng = random.Random(seed); n = 14; words = ['ct'] + rng.choices(['c', 't', 'ct', '-'], (3, 6, 1, 1), k=n - 1); some = rng.choice((0, 0.1, 0.25)); goes = rng.choice((0, 0.2))
            cannot = {(c, t) for c in range(n) for t in range(n) if rng.random() < some}; without = {t for t in range(1, n) if rng.random() < goes}
            times, filed = [rng.choice((1, 2, 3, 5)) for _ in range(n)], [rng.randrange(-9, 10) for _ in range(n)]
            b = Branch(' '.join(words), cannot, without); chain = H.Chain(b); at = lambda v: int(v[1:]); score = lambda c, t: times[c] * filed[t]
            can = lambda c, t: (c, t) not in cannot; has = lambda t: t not in without
            here = [(H.last(chain.codes, i), H.last(chain.tables, i)) for i in range(n)]; shown = [i for i in range(n) if can(*here[i])]
            began = next((i for i in shown if has(here[i][1])), None)
            if began is None or began == shown[-1] or not has(here[shown[-1]][1]): continue
            # the rule in words, with no use of the chain: the least and the most that can have been filed, and None where no tables will do
            low = high = 0; (c, t), gone = here[began], []
            for i in shown[shown.index(began) + 1:]:
                c2, t2 = here[i]
                if not has(t2): gone = (gone or [c]) + [c2]; continue
                if gone: ways = [score(k, t2) - score(k, t) for k in gone + [c2]] if all(can(k, t) and can(k, t2) for k in gone + [c2]) else None
                else: ways = next(([score(k, t2) - score(k, t)] for k in (c2, c) if can(k, t) and can(k, t2)), None)
                if ways is None: low = None; break
                low, high, c, t, gone = low + min(ways), high + max(ways), c2, t2, []
            if low is None: seen['no tables will do'] += 1; continue
            did = [chain.did_to('p', i, began, shown[-1]) for i in chain.codes if began < i <= shown[-1]]
            moved = sum(score(at(now[0]), at(now[1])) - score(at(was[0]), at(was[1])) for _, was, now in filter(None, did))
            told = score(*here[shown[-1]]) - score(*here[began]) - moved
            self.assertTrue(low <= told <= high, f'history {seed}: {" ".join(words)}: {told} was filed as the chain has it, and between {low} and {high} as the rule has it')
            seen['one answer' if low == high else 'a range'] += 1
        self.assertGreater(min(seen[k] for k in ('one answer', 'a range', 'no tables will do')), 20, seen)

    def test_a_page_that_goes_more_than_once_is_read_on_the_tables_before_it_went_last(self):
        """Pages go when they are folded into another, and one can be filed again. The first time a page went was once taken for the only one."""
        last = lambda versions, i, without: H.Chain(Branch(versions, without=without)).last_with('p', 0, i)
        for without, on in (((1, 2, 3, 5, 6), 4), ((2, 4, 6), 5), ((1, 2, 5, 6), 4), ((1, 3, 4, 5, 6), 2)): self.assertEqual(last('ct t t t t t t c', 6, without), on, without)
        # one gone for hundreds of versions is found in a few looks, each of which may have to fetch a table of pages
        b = Branch('ct' + ' t' * 400, without=range(8, 401)); looked, pages = [], b.pages; b.pages = lambda commit: looked.append(commit) or pages(commit)
        self.assertEqual(H.Chain(b).last_with('p', 0, 400), 7); self.assertLessEqual(len(looked), 30)

    def test_what_one_change_needs_is_counted_ahead_and_nothing_else(self):
        """The counts are made side by side, so one that is missing here is made on its own and one too many costs as long as any."""
        b = Branch('ct t ct t c t'); chain = H.Chain(b); chain.ahead([2, 4]); ahead = list(b.asked); self.assertEqual(len(ahead), len(set(ahead)))
        for i in (2, 4): chain.did(i, 5)
        self.assertEqual(set(b.asked), set(ahead))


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

    def counted_from(self): return self.r.repo().runs()[0][1]

    def test_a_change_in_the_rule_that_lands_then_is_met_by_the_next_run(self):
        self.begin(1, '2026-09-02 08:00')(); self.begin('pool', '2026-09-02 08:10', '2026-10-31')(); self.r.commit('2026-09-02 20:00', [FOR, FOUND, BENEATH], e1='rct')
        self.r.git('push', '-q', 'origin', 'HEAD:master'); read = self.head(); before = self.change(1), self.ahead(); self.assertTrue(all(before))
        self.job('2026-09-03', '06:12', lambda: self.push('2026-09-03 06:13', 'tally.py', 'TIMES = 1.7\n')); self.times = 1.7
        self.assertEqual(self.pushes(), 2, 'the push lost no race, so this test shows nothing'); self.assertEqual(self.r.git('rev-parse', 'HEAD'), self.r.git('rev-parse', 'origin/master'))
        self.assertEqual(H.read_days(self.content)[-1][0], '2026-09-02'); self.assertNotEqual((self.change(1), self.ahead()), before)
        self.assertEqual(self.counted_from(), read, 'the record names a version whose code it was not counted by')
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
        self.assertEqual([(r.tables, r.was, r.now) for r in self.table()[RC.war(1)]], [(version, start, self.score('b', version))])
        self.job('2026-09-04', '06:12'); self.times = 0.4; self.push('2026-09-04 09:00', 'tally.py', 'TIMES = 0.4\n'); self.r.git('pull', '-q', '--rebase', 'origin', 'master'); self.job('2026-09-04', '09:05')
        self.assertEqual(self.change(1), 0.0)

    def test_lines_somebody_takes_out_then_go_back_in(self):
        """The run changes the other two files alone, so git joins the two without a word, and what stood there afterwards was what the run had left."""
        self.begin(1, '2026-09-02 08:00')(); self.begin('pool', '2026-09-02 08:10', '2026-10-31')(); self.rule('2026-09-02 09:00', 1.7); self.r.git('push', '-q', 'origin', 'HEAD:master')
        self.job('2026-09-02', '09:05'); held = self.table(); self.assertEqual((self.change(1), self.ahead(), sorted(k[0] for k in held)), (0.0, 0.0, ['belief', 'pool', 'war']))
        self.r.commit('2026-09-02 20:00', [FOR, FOUND, BENEATH], e1='rct'); self.r.git('push', '-q', 'origin', 'HEAD:master'); shown = self.change(1), self.ahead(); self.assertTrue(all(shown))
        self.job('2026-09-03', '06:12', lambda: self.push('2026-09-03 06:13', 'content/' + RC.FILE, ','.join(RC.COLS) + '\n'))
        self.assertEqual((self.pushes(), ['git', 'rebase', '--abort'] in self.log), (2, False), 'the push lost no race, or the two could not be joined, so this test shows nothing')
        self.assertEqual((self.table(), (self.change(1), self.ahead()), H.read_days(self.content)[-1][0], self.waiting('2026-09-03')), (held, shown, '2026-09-02', 0))

    def test_somebody_puts_in_by_hand_the_very_thing_the_run_is_about_to_write(self):
        """Nothing is left to commit then, and a run that ended in an error over it would have somebody look for a fault that is not there."""
        self.r.commit('2026-09-02 20:00', [FOR, FOUND, BENEATH], e1='rct'); self.r.git('push', '-q', 'origin', 'HEAD:master'); folder = os.path.join(self.other, 'tools', 'static-site', 'content')
        def by_hand():
            for f in (H.FILE, RC.FILE): shutil.copy(os.path.join(self.content, f), os.path.join(folder, f))
            with open(os.path.join(self.content, H.DAYS), encoding='utf-8') as fh: self.push('2026-09-03 06:13', 'content/' + H.DAYS, fh.read())
        self.job('2026-09-03', '06:12', by_hand); self.assertEqual((self.pushes(), self.log[-1][:3]), (1, ['gh', 'workflow', 'run'])); self.assertIn(['git', 'reset', '--hard', 'origin/master'], self.log)
        self.assertEqual((self.r.git('log', '-1', '--format=%s'), self.r.git('status', '--porcelain'), H.read_days(self.content)[-1][0], H.read(self.content)['b'][-1].score), ('landed', '', '2026-09-02', self.score()))

    def test_a_record_worked_out_again_on_top_of_what_landed_still_names_the_version_the_run_began_with(self):
        """The rebase cannot finish, so the day is worked out again on the tables that are there now, by the code the run was started
        with. A name that is too old costs a second look, and one that is too new hides a change."""
        self.begin(1, '2026-09-02 08:00')(); self.r.commit('2026-09-02 20:00', [FOR, FOUND, BENEATH], e1='rct'); self.r.git('push', '-q', 'origin', 'HEAD:master'); read = self.head(); before = self.change(1)
        def meanwhile():
            self.push('2026-09-03 06:13', 'tally.py', 'TIMES = 1.7\n'); self.push('2026-09-03 06:14', 'content/' + H.DAYS, '+2026-09-02,' + 'f' * 40 + ',9\n')
        self.job('2026-09-03', '06:12', meanwhile); self.times = 1.7
        self.assertIn(['git', 'rebase', '--abort'], self.log); self.assertEqual(H.read_days(self.content)[-1][:2], ('2026-09-02', read)); self.assertEqual(self.counted_from(), read)
        self.assertGreater(self.waiting('2026-09-03'), 0); self.job('2026-09-03', '06:20'); self.assertEqual(self.change(1), before)

    def test_a_belief_moved_by_the_code_the_run_was_started_with_says_so_when_newer_code_lands(self):
        """The line names the change that did it, and the next run writes down what the newer one did beside it."""
        steady = lambda: MK.shown(H.read(self.content)['b'][-1].score - RC.left_out(self.table().get(RC.belief('b'), ()))); before = steady(); code = self.rule('2026-09-02 09:00', 1.7); self.r.git('push', '-q', 'origin', 'HEAD:master')
        def meanwhile(): self.push('2026-09-02 09:06', 'tally.py', 'TIMES = 0.4\n'); self.push('2026-09-02 09:07', 'content/' + H.FILE, '+\n')
        self.job('2026-09-02', '09:05', meanwhile, pushed=True); self.assertIn(['git', 'rebase', '--abort'], self.log); landed = next(v.commit for v in reversed(self.r.repo().line()) if v.code)
        self.assertEqual(([r.code for r in self.table()[RC.belief('b')]], steady()), ([code], before)); self.times = 0.4; self.job('2026-09-02', '09:20', pushed=True)
        self.assertEqual(([r.code for r in self.table()[RC.belief('b')]], steady()), ([code, landed], before), 'nothing was filed, and the number a game keeps has moved')

    def test_a_job_that_has_to_stop_pushes_nothing_and_starts_no_publish(self):
        W.write(self.content, W.record([], 1, 'b', '2026-09-02', None, 0.5, 3, 'ann', 1, '0' * 40)); self.r.put('2026-09-02 09:00', 'begun')
        with self.assertRaises(H.Stopped): self.job('2026-09-02', '06:12')
        self.assertEqual(self.log, [['git', 'rev-parse', 'HEAD']])

    def test_a_name_the_repository_does_not_hold_is_not_gone_by(self):
        """What stands is what the last run wrote. A commit by somebody else that touches the record names nothing, and a name this branch never held,
        or one in the middle of a sentence, is no run's."""
        at, was, head = f'{H.COUNTED_FROM}: ', self.counted_from(), self.head(); self.assertNotIn(was, ('', head))
        for said, named in ((at + 'c' * 40, was), ('Put a line right', was), (at + head, head), (f'Add a day about {at}{was}', head)):
            with open(os.path.join(self.content, H.DAYS), 'a', encoding='utf-8') as fh: fh.write('\n')
            self.r.put('2026-09-02 07:00', 'Add 2026-09-01 to the Score history\n\n' + said); self.assertEqual(self.counted_from(), named, said)
        self.r.put('2026-09-02 08:00', 'Put back what a night did\n\n' + at + was); self.assertEqual(self.counted_from(), head, 'a commit that wrote nothing of the record is taken for a run')


class TestTheCodeOfAVersion(unittest.TestCase):
    """What stands in for the site's code everywhere above is the real thing here: the files of a version are taken out of the repository
    and count its tables in a process of their own. One line of the rule is another number in the older version."""

    @classmethod
    def setUpClass(cls):
        cls.r = Repository(); cls.addClassCleanup(cls.r.close); cls.at = os.path.join(cls.r.root, *H.AT.strip('/').split('/')); r = cls.r
        for f in os.listdir(HERE):
            if os.path.isfile(os.path.join(HERE, f)) and not re.fullmatch(r'test_.*\.py|.*\.xlsx', f): shutil.copy(os.path.join(HERE, f), cls.at)
        here = H.open_text(os.path.join(HERE, 'render_site.py')); older = re.sub(r'(?m)^LISTING = .*$', 'LISTING = 1.0', here); assert older != here
        cls.keep('render_site.py', older); cls.old = r.commit('2026-09-01 09:00', [LINKED, OBJECTION, FOUND], e1='rct')
        cls.tables = [cls.old, r.commit('2026-09-02 09:00', [LINKED, OBJECTION, FOUND, BENEATH, MORE], e1='rct')]
        cls.keep('render_site.py', here); cls.new = r.put('2026-09-02 12:00', 'rule'); cls.repo = r.repo()

    def tearDown(self): self.r.git('reset', '-q', '--hard', self.new); self.r.git('clean', '-fdq')

    @classmethod
    def keep(cls, name, text):
        with open(os.path.join(cls.at, name), 'w', encoding='utf-8', newline='') as fh: fh.write(text)

    def by_the_code_here(self, commit):
        with tempfile.TemporaryDirectory() as d: return H.scores(self.repo.tables(commit, d))

    def test_a_version_counts_by_its_own_code_and_needs_nothing_but_the_files_beside_it(self):
        for commit in self.tables:
            here = self.by_the_code_here(commit); self.assertGreater(len(here), 3); self.assertEqual(self.repo.count(self.new, commit), here)
            with mock.patch.dict(os.environ, PYTHONPATH=HERE): then = self.repo.count(self.old, commit)
            self.assertEqual(set(then), set(here)); self.assertNotEqual(then['b'], here['b'], 'the older version was counted by the code that is running, or the line that was changed counts for nothing')

    def test_the_job_leaves_a_real_change_out_of_a_war_and_a_bet(self):
        content = self.r.content
        start, end, now = (self.repo.count(c, t)['b'] for c, t in ((self.old, self.old), (self.old, self.tables[1]), (self.new, self.tables[1])))
        self.assertEqual(len({start, end, now}), 3)
        W.write(content, W.record([], 1, 'b', '2026-09-01', None, start, 3, 'ann', 1, self.old))
        MK.write(content, MK.record([], 'b', 'ann', MK.ON_SCORE, 'agree', 5, None, 1, '2026-09-01', '2026-10-31', start, 3, self.old))
        with contextlib.redirect_stdout(io.StringIO()): H.update(content, self.r.repo(), '2026-09-03')
        table, row = RC.read(content), RC.Recount(self.new, '2026-09-02', self.tables[1], end, now)
        self.assertEqual({k: v for k, v in table.items() if k[0] != RC.BELIEF}, {RC.war(1): [row], RC.pool('b', '2026-10-31', self.old): [row]})
        self.assertEqual(W.reading(W.read(content)[0], '2026-09-03', self.by_the_code_here(self.tables[1]).get, None, lambda n: table[RC.war(n)])['change'], MK.shown(end - start))

    def test_counting_the_words_again_is_a_change_in_the_code_and_is_left_out_of_a_war(self):
        """How much each word counts for is a table that sits with the code (similarity.KEPT). While the words two reasons share are on nearly
        every page, the two make two points; counted again, they read as one point made twice, and nothing has been filed."""
        r, content = self.r, self.r.content; pair = dict(s1='Street trees lower summer temperatures on hot pavements downtown.', s2='Street trees lower summer temperatures on hot pavements nearby.')
        shared = [f'{kind},{t},900\n' for kind, of in (('word', SIM.words), ('run', SIM.grams)) for t in sorted(set(of(pair['s1'])) & set(of(pair['s2'])))]
        self.keep(SIM.KEPT, 'kind,text,claims\nclaims,2026-09-02,1000\n' + ''.join(shared))
        with mock.patch.dict(WORDS, pair): then = r.commit('2026-09-03 09:00', [('b', 'argument', 'agree', k) for k in pair])
        self.keep(SIM.KEPT, 'kind,text,claims\nclaims,2026-09-04,1000\n'); now = r.put('2026-09-04 09:00', 'words')
        two, one = (self.repo.count(c, then)['b'] for c in (then, now)); self.assertGreater(two, one)
        W.write(content, W.record([], 1, 'b', '2026-09-03', None, two, 3, 'ann', 1, then)); r.put('2026-09-03 10:00', 'war')
        with contextlib.redirect_stdout(io.StringIO()): H.update(content, r.repo(), '2026-09-05')
        self.assertEqual(RC.read(content)[RC.war(1)], [RC.Recount(now, '2026-09-04', then, two, one)])

    def test_code_that_cannot_count_a_table_says_why_and_a_process_that_gives_no_answer_stops_the_run(self):
        r, now = self.r, {f: H.open_text(os.path.join(self.at, f)) for f in ('tally.py', 'history.py')}
        self.assertRegex(self.repo.count(self.new, r.broken('2026-09-02 13:00')), r'^[A-Za-z]+: ')
        def version(name, text): self.keep(name, text); made = r.put('2026-09-02 13:10', 'code'); self.keep(name, now[name]); return made
        self.assertRegex(self.repo.count(version('tally.py', 'def broken(:\n'), self.new), '^SyntaxError: ')
        os.remove(os.path.join(self.at, 'tally.py')); without = r.put('2026-09-02 13:10', 'code'); self.keep('tally.py', now['tally.py'])
        with mock.patch.dict(os.environ, PYTHONPATH=HERE): self.assertRegex(self.repo.count(without, self.new), '^ModuleNotFoundError: ', 'a version that lacks a file is counted with the one of another')
        for text in ('raise MemoryError("no room")\n', 'raise OSError(28, "no space left")\n', 'import os; os._exit(0)\n'):
            with self.assertRaisesRegex(RuntimeError, 'ended without saying how it counts the tables'): self.repo.count(version('tally.py', text), self.new)
        # the versions of 26 and 27 December 2026 had no scores(), and measure() gives the same numbers
        without = now['history.py'].replace('\ndef scores(', '\ndef no_scores('); self.assertNotEqual(without, now['history.py'])
        self.assertEqual(self.repo.count(version('history.py', without), self.tables[1]), self.repo.count(self.new, self.tables[1]))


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
        self.assertRegex(when, r"push:\n\s+branches: \[master\]\n\s+paths:\n\s+- 'tools/static-site/\*\.py'\n\s+- '!tools/static-site/test_\*\.py'\n\s+- 'tools/static-site/wording\.csv'\n")
        self.assertIn('cron:', when); self.assertIn('workflow_dispatch:', when)
        self.assertLess(steps.index('history.py --record'), steps.index('marks.py --record'))
        self.assertNotRegex(steps, r'always\(\)|cancelled\(\)|failure\(\)|continue-on-error', 'a Score is written down though the record could not be brought up to date')
        self.assertIn("PUSHED: ${{ github.event_name == 'push' && '--pushed' || '' }}\n", wf)
        for command in ('--waiting', '--record'): self.assertIn(f'history.py {command} --today "$TODAY" $PUSHED', steps, 'every push of code on a Sunday works every day out again')
        self.assertIn('group: marks', wf); self.assertIn('cancel-in-progress: false', wf)

    def test_one_day_holds_for_the_whole_run_and_is_settled_before_the_branch_is_read(self):
        """A run that began just before midnight once took the day it had begun on for over a minute later, without what had been
        filed in between, and the Score of a day is written down once."""
        with open(os.path.join(HERE, '..', '..', '.github', 'workflows', 'marks.yml'), encoding='utf-8') as fh: steps = fh.read().split('    steps:\n')[1]
        self.assertLess(steps.index('TODAY=$(date -u -d \'10 minutes ago\' +%F)" >> "$GITHUB_ENV"'), steps.index('actions/checkout')); self.assertEqual(steps.count('TODAY='), 1)
        run = re.findall(r'(?:history|marks)\.py --.*', steps); self.assertEqual(len(run), 4); self.assertTrue(all(' --today "$TODAY"' in c for c in run), run)

    def test_a_run_a_push_started_leaves_sundays_round_to_the_night(self):
        self.r.commit('2026-09-01 09:00', [FOR, AGAINST, BENEATH], e1='rct'); self.rule('2026-09-01 10:00', 1.0); self.r.commit('2026-09-02 08:00', [FOR, FOUND, BENEATH], e1='rct'); self.night('2026-09-03')
        path = os.path.join(self.content, H.FILE); wrong = H.open_text(path).replace('2026-09-01,b,0.12', '2026-09-01,b,0.19'); self.assertNotEqual(wrong, H.open_text(path))
        with open(path, 'w', encoding='utf-8') as fh: fh.write(wrong)                                  # what only a Sunday finds
        run = f'record\n\n{H.COUNTED_FROM}: {self.r.repo().runs()[0][1]}'; self.r.put('2026-09-03 07:00', run); sunday = '2026-09-06'; self.assertEqual((self.waiting(sunday), self.waiting(sunday, '--pushed'), self.waiting('2026-09-07'), self.waiting('2026-09-08')), (1, 0, 1, 0))
        record = lambda **kw: H.record(self.content, self.r.repo(), sunday, run=lambda args, cwd=None: (0, ''), root=self.r.root, **kw)
        self.assertIsNone(record(pushed=True)); self.assertEqual(H.open_text(path), wrong); self.assertEqual(record()['again'], True); self.assertNotEqual(H.open_text(path), wrong)
        # a push that changed the rule is another matter on any day
        self.r.put('2026-09-03 07:10', run); self.assertEqual(self.waiting(sunday, '--pushed'), 0); self.rule('2026-09-06 08:00', 1.7); self.assertEqual(self.waiting(sunday, '--pushed'), 1); self.assertEqual(record(pushed=True)['recounts'], True)


class TestThePagesLeaveItOut(unittest.TestCase):
    """The same tables built with and without what a change in the rule did. Wars: 31, which has met two changes; 32, over at
    a Score its day had; 33, which has met none. Pools: one on b settled the other way than it would have been had the change
    counted, one on r1 that ends exactly at the line the change moved, whose bets no longer name the version it opened from, and one on a still open. Beliefs: a has a record and has met
    a change, b has a record and has met none, and n was taken off the tables and filed again, so its record says gone."""

    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.RS = RS
        cls.with_, cls.without = corpus(), corpus()
        pages, edges = RS.IT.read_csv(cls.with_)[:2]
        pages.append(dict(key='n', kind='belief', text='Cities should bury their power lines.', topic='t'))
        c0 = RS.Corpus(cls.with_, 'x'); cls.sa = MK.shown(RS.score_value(c0, c0.tabs['a'])); n = len(edges)
        line = lambda day, was, now: RC.Recount(day.replace('-', '') * 5, day, 'c' * 40, was, now)
        wars = W.record([], 31, 'a', '2020-01-01', '', cls.sa - 1.75, n, 'ann', 31)
        wars = W.record(wars, 32, 'b', '2020-01-01', '2020-06-30', 0.10, n, 'ann', 32)
        wars = W.record(wars, 33, 'r1', '2020-01-01', '', 0.0, n, 'ann', 33)
        bets = lambda key, due, line, *who: [dict(key=key, login=l, kind=MK.ON_SCORE, side=s, amount=a, price=None, issue=str(i), date='2020-01-02', due=due, line=line, rows=n, commit='e' * 40)
                                             for i, (l, s, a) in enumerate(who, 40 if key == 'b' else 50 if key == 'r1' else 60)]
        cls.table = {RC.war(31): [line('2020-02-01', 1.00, 3.50), line('2020-03-01', 3.00, 2.50)], RC.war(32): [line('2020-02-01', 0.50, -0.13)],
                     RC.pool('b', '2020-06-30', 'e' * 40): [line('2020-02-01', 0.25, 1.75)], RC.pool('r1', '2020-06-30', 'e' * 40): [line('2020-02-01', 0.25, 0.75)],
                     RC.pool('a', '2099-12-31', 'e' * 40): [line('2020-02-01', 2.00, 1.40)], RC.belief('a'): [line('2020-02-01', 1.00, 1.75)]}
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
        RC.write(self.content, {RC.pool('a', '2026-09-30', 'c' * 40): [RC.Recount('a' * 40, '2026-09-09', 'c' * 40, line, line + 1.5)]})
        _, said, message = self.bet(31, 'ann', 'lower', 'd' * 40)
        self.assertIn(f'will be lower than {line:+.2f} on 2026-09-30', said); self.assertIn(f'ends lower than {line:+.2f} on 2026-09-30', message)
        self.assertEqual([(b['commit'], b['line']) for b in MK.read(self.content)], [('d' * 40, line)])

    def test_an_older_form_taken_a_day_later_joins_the_pool_as_it_opened(self):
        def on(day, **kw):
            import intake as K
            form = stake(kind='score', **kw); form['issue'].update(created_at='2026-09-08T09:00:00Z', updated_at=f'{day}T10:00:00Z')
            return K.process(form, content=self.content, run=Runner(say={('git', 'rev-parse', 'HEAD'): ('c' if day == '2026-09-08' else 'd') * 40 + '\n'}), root=self.root)
        self.assertEqual(on('2026-09-08', number=31, login='ann', side='higher', amount='lots')['why'], 'bad amount')
        self.assertEqual(on('2026-09-08', number=32, login='bob', side='lower')['did'], 'stake'); self.assertEqual(on('2026-09-09', number=31, login='ann', side='higher')['did'], 'stake')
        bets = MK.read(self.content); self.assertEqual([(b['login'], b['date'], b['opened'], b['commit']) for b in bets], [('ann', '2026-09-09', '2026-09-08', 'c' * 40), ('bob', '2026-09-08', '2026-09-08', 'c' * 40)])
        self.assertEqual([t.commit for t in RC.running([], bets, {})], ['c' * 40])

    def test_the_answer_names_the_number_the_pool_has_to_beat_now(self):
        done, said, _ = self.bet(31, 'ann', 'higher', 'c' * 40); line = MK.read(self.content)[0]['line']
        self.assertIn(f'will be higher than {line:+.2f} on 2026-09-30', said)
        RC.write(self.content, {RC.pool('a', '2026-09-30', 'c' * 40): [RC.Recount('a' * 40, '2026-09-12', 'c' * 40, line, line + 1.5)]})
        for number, login in ((32, 'bob'), (33, 'cat')):
            done, said, message = self.bet(number, login, 'lower', 'd' * 40)
            self.assertEqual(done['did'], 'stake')
            self.assertIn(f'will be lower than {line + 1.5:+.2f} on 2026-09-30', said); self.assertIn(f'{line + 1.5:+.2f} is where the Score began the month, as a change in how Scores are counted since then has moved it', said)
            self.assertIn(f'ends lower than {line + 1.5:+.2f} on 2026-09-30', message)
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

    def test_a_pool_opens_on_the_later_of_the_two_in_the_month_the_form_was_sent(self):
        for there, opened in (('2026-09-05 08:00', '2026-09-09'), ('2026-09-09 23:59', '2026-09-09'), ('', '2026-09-09'),
                              ('2026-09-10 00:01', '2026-09-10'), ('2026-09-20 00:01', '2026-09-20'), ('2026-09-30 23:00', '2026-09-30')):
            _, content, _ = self.read(stake(kind='score', side='higher', amount='25'), there); b = MK.read(content)[0]
            self.assertEqual((b['opened'], b['date'], b['due']), (opened, '2026-09-09', '2026-09-30'), f'the form was sent on 2026-09-09 and the tables were put there {there or "nobody knows when"}')
        # read once its month is over, it is in no pool: that month's is closed, and the next month's was not the one it asked for
        with mock.patch.object(K, 'today', lambda: '2026-10-02'):
            done, content, said = self.read(stake(kind='score', side='higher', amount='25'), '2026-10-01 00:01')
        self.assertEqual((done['did'], done['why'], MK.read(content)), ('nothing', 'bets closed', [])); self.assertIn('The next bets open on', said)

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
        self.assertEqual(used, {'collections', 'csv', 'os', 'ledger', 'market'})


if __name__ == '__main__':
    unittest.main()
