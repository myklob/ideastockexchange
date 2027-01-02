"""Tests for wars.py and site_api.py, the form that starts a war of ideas, and what the pages and files show of one.

Three rules matter here. Both sides of a war start level and only what the Score has done since counts, so every test
of a strength reads it back from the two Scores. Everything goes one way: no score reads a war, and a war moves no
number on any page. And what api.html says the files hold is what they hold, field for field, because a game is
written against that page and never against this repository.
"""
import ast, csv, datetime, json, os, re, shutil, sys, tempfile, time, types, unittest
from unittest import mock
from urllib.parse import urlparse, parse_qs
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wars as W
import site_api as API
import market as MK
import marks as MARKS
import recount as RC
import intake as K
from test_history import Repository
from test_views import corpus, text
from test_intake import Runner, event, small_corpus
from test_paging import follow

HERE = os.path.dirname(os.path.abspath(__file__))
WAR = '### Page\n\n{page}\n\n### Ends on\n\n{ends}'
NONE = '_No response_'


def start(page='a', ends=NONE, **kw):
    kw.setdefault('title', f'Start a war of ideas: {page}')
    return event(WAR.format(page=page, ends=ends), 'war', **kw)


def names(fields):
    return {n for n, _ in fields}


class TestBothSidesStartLevelAndFollowTheScore(unittest.TestCase):

    def test_a_war_that_has_not_moved_leaves_both_sides_where_they_started(self):
        for score in (0, 2.16, -23.55, 32.91, 0.004, -0.004):
            self.assertEqual(W.strength(score, score), {'change': 0.0, 'for': W.BASE, 'against': W.BASE}, score)

    def test_a_side_gains_for_every_hundredth_the_score_moves_its_way_and_the_other_loses_the_same(self):
        seen = 0
        for start_ in (-3.2, -0.01, 0, 0.5, 2.164, 17.0):
            for moved in (-250, -37, -1, 1, 26, 99, 100, 431):
                s = W.strength(start_, round(start_, 2) + moved / 100)
                gained = moved * W.PER_POINT // 100
                self.assertEqual(moved * W.PER_POINT % 100, 0, 'the numbers of the rule no longer give a whole strength')
                self.assertEqual(s['change'], moved / 100, (start_, moved))
                self.assertEqual((s['for'], s['against']), (W.BASE + gained, W.BASE - gained), (start_, moved))
                self.assertEqual(s['for'] + s['against'], 2 * W.BASE, 'what one side gains the other loses, until a side reaches the floor')
                seen += 1
        self.assertEqual(seen, 48)

    def test_the_side_for_a_belief_rises_when_its_score_does(self):
        up, down = W.strength(1.0, 1.5), W.strength(1.0, 0.5)
        self.assertGreater(up['for'], W.BASE); self.assertLess(up['against'], W.BASE)
        self.assertLess(down['for'], W.BASE); self.assertGreater(down['against'], W.BASE)
        self.assertEqual((up['for'], up['against']), (down['against'], down['for']), 'the two sides are mirror images')

    def test_no_side_goes_below_the_floor(self):
        far = W.BASE / W.PER_POINT + 5
        lost, won = W.strength(0, -far), W.strength(0, far)
        self.assertEqual(lost['for'], W.FLOOR); self.assertGreater(lost['against'], 2 * W.BASE)
        self.assertEqual(won['against'], W.FLOOR); self.assertGreater(won['for'], 2 * W.BASE)

    def test_a_strength_is_a_whole_number(self):
        for a, b in ((0.123456, 0.987654), (-1.999, 2.001), (5, 5.005), (3.14159, 2.71828)):
            s = W.strength(a, b)
            self.assertIsInstance(s['for'], int); self.assertIsInstance(s['against'], int)

    def test_a_move_nobody_can_see_on_the_page_is_no_move(self):
        """A Score is compared at the two decimals a page shows, which is how a bet on a Score compares it too."""
        self.assertEqual(W.strength(-0.004, 0.004)['change'], 0.0)
        self.assertEqual(str(W.strength(-0.004, 0.004)['change']), '0.0', 'no change reads as minus nothing')
        self.assertEqual(W.strength(1.004, 1.006)['change'], 0.01)
        for a, b in ((2.164, 2.416), (-0.37, 0.38), (10.005, 9.995), (0.125, 0.135)):
            self.assertEqual(W.strength(a, b)['change'], round(MK.shown(b) - MK.shown(a), 2), (a, b))

    def test_what_a_change_in_how_scores_are_counted_did_is_left_out(self):
        self.assertEqual(W.strength(1.0, 3.5, 2.0), W.strength(1.0, 1.5)); self.assertEqual(W.strength(1.0, 3.5, 2.5), {'change': 0.0, 'for': W.BASE, 'against': W.BASE})
        self.assertEqual(W.strength(0.0, 0.0, -0.30000000000000004)['change'], 0.3, 'nothing is left over from adding hundredths up')

    def test_a_war_with_a_score_missing_has_no_strength(self):
        self.assertIsNone(W.strength(1.0, None)); self.assertIsNone(W.strength(None, 1.0))


class TestTheTableOfWars(unittest.TestCase):

    def setUp(self): self.d = tempfile.mkdtemp(prefix='wars-')
    def tearDown(self): shutil.rmtree(self.d, ignore_errors=True)

    def test_no_table_is_no_wars(self):
        self.assertEqual(W.read(self.d), []); self.assertEqual(W.read(os.path.join(self.d, 'nowhere')), []); self.assertEqual(W.read(''), [])

    def test_a_war_reads_back_as_it_was_recorded(self):
        rows = W.record([], 41, 'a', '2026-12-22', '', 2.156686, 17257, 'ann', 41, 'c' * 40)
        rows = W.record(rows, 42, 'b', '2026-12-23', '2027-03-31', -0.25, None, '', '')
        W.write(self.d, rows)
        self.assertEqual(W.read(self.d), [
            {'war': '41', 'page': 'a', 'started': '2026-12-22', 'ends': '', 'start': 2.156686, 'entries': 17257, 'added_by': 'ann', 'issue': '41', 'commit': 'c' * 40},
            {'war': '42', 'page': 'b', 'started': '2026-12-23', 'ends': '2027-03-31', 'start': -0.25, 'entries': None, 'added_by': '', 'issue': '', 'commit': ''}])
        with open(W.path(self.d), newline='', encoding='utf-8') as fh: self.assertEqual(next(csv.reader(fh)), W.COLS)
        W.write(self.d, W.read(self.d))
        self.assertEqual(len(W.read(self.d)), 2, 'what was read can be written and read again')

    def test_a_row_the_form_could_not_have_written_is_left_out(self):
        good = dict(war='7', page='a', started='2026-12-22', ends='', start='1.5', entries='10', added_by='ann', issue='7')
        bad = [dict(good, war='8', page=''), dict(good, war='9', started='soon'), dict(good, war='10', start='high'),
               dict(good, war='11', start='nan'), dict(good, war='12', ends='2026-12-22'), dict(good, war='13', ends='2026-12-01'),
               dict(good, war='14', ends='never'), dict(good, war='../x'), dict(good, war=''), dict(good, war='A War'),
               dict(good, start='9.9')]                                       # the number 7 a second time
        with open(W.path(self.d), 'w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, fieldnames=W.COLS); w.writeheader(); w.writerows([good] + bad)
        got = W.read(self.d)
        self.assertEqual([(r['war'], r['start']) for r in got], [('7', 1.5)])

    def test_nothing_but_the_name_of_a_version_or_nothing_stands_where_one_does(self):
        """What stands there is handed to git, so nothing but a version's own name may."""
        for said, read in (('c' * 40, ['c' * 40]), ('0' * 64, ['0' * 64]), ('', ['']), ('HEAD', []), ('c' * 39, []), ('C' * 40, []), ('--output=x', [])):
            W.write(self.d, W.record([], 1, 'a', '2026-12-22', '', 1, 5, 'ann', 1, said))
            self.assertEqual([r['commit'] for r in W.read(self.d)], read, said); os.remove(W.path(self.d))

    def test_the_same_war_and_an_accounts_wars_that_day_are_found(self):
        rows = W.record([], 1, 'a', '2026-12-22', '', 1, 5, 'Ann')
        rows = W.record(rows, 2, 'a', '2026-12-22', '2027-01-31', 1, 5, 'ann')
        rows = W.record(rows, 3, 'b', '2026-12-22', '', 1, 5, 'bob')
        self.assertEqual(W.same(rows, 'a', '2026-12-22', None)['war'], '1')
        self.assertEqual(W.same(rows, 'a', '2026-12-22', '2027-01-31')['war'], '2')
        self.assertIsNone(W.same(rows, 'a', '2026-12-23', None)); self.assertIsNone(W.same(rows, 'a', '2026-12-22', '2027-02-01'))
        self.assertIsNone(W.same(rows, 'c', '2026-12-22', None))
        self.assertEqual(W.started_by(rows, 'ann', '2026-12-22'), 2, 'an account is the same account in any letter case')
        self.assertEqual(W.started_by(rows, 'bob', '2026-12-22'), 1); self.assertEqual(W.started_by(rows, 'ann', '2026-12-23'), 0)


class TestAWarRunsUntilItsLastDayIsWrittenDown(unittest.TestCase):

    def war(self, ends='', start_=1.0):
        return W.record([], 5, 'a', '2026-12-01', ends, start_, 10, 'ann')[0]

    def read(self, row, today, now=2.0, marks=None):
        marks = marks or {}
        return W.reading(row, today, lambda k: now, lambda k, d: marks.get((k, d)))

    def test_a_war_with_no_last_day_runs_on_at_the_pages_score(self):
        w = self.read(self.war(), '2099-01-01', now=1.37)
        self.assertEqual((w['state'], w['score'], w['change']), (W.RUNNING, 1.37, 0.37))
        self.assertEqual(w['strength'], {'for': W.BASE + 37, 'against': W.BASE - 37})
        self.assertFalse(W.over(self.war(), '2099-01-01'))

    def test_a_war_runs_through_its_last_day(self):
        row = self.war('2026-12-31')
        for today in ('2026-12-02', '2026-12-30', '2026-12-31'):
            self.assertFalse(W.over(row, today), today)
            self.assertEqual(self.read(row, today, marks={('a', '2026-12-31'): 9.0})['state'], W.RUNNING, 'a Score written early ends nothing')
        self.assertTrue(W.over(row, '2027-01-01'))

    def test_a_war_whose_last_day_is_over_reads_the_score_written_down_for_it_whatever_the_page_says_later(self):
        row = self.war('2026-12-31')
        w = self.read(row, '2027-03-01', now=50.0, marks={('a', '2026-12-31'): 1.25})
        self.assertEqual((w['state'], w['score'], w['change']), (W.ENDED, 1.25, 0.25))
        self.assertEqual(w['strength'], {'for': W.BASE + 25, 'against': W.BASE - 25})

    def test_until_that_score_is_written_down_the_war_reads_the_page(self):
        w = self.read(self.war('2026-12-31'), '2027-01-01', now=1.5)
        self.assertEqual((w['state'], w['score']), (W.RUNNING, 1.5))

    def test_a_page_that_was_gone_on_the_last_day_leaves_the_war_with_no_numbers(self):
        w = self.read(self.war('2026-12-31'), '2027-01-02', marks={('a', '2026-12-31'): MK.GONE})
        self.assertEqual((w['state'], w['score'], w['change'], w['strength']), (W.ENDED, None, None, None))
        w = self.read(self.war(), '2027-01-02', now=None)
        self.assertEqual((w['state'], w['score'], w['strength']), (W.RUNNING, None, None))

    def test_only_a_last_day_that_is_over_and_unrecorded_waits_for_its_score(self):
        rows = W.record([], 1, 'a', '2026-11-01', '2026-11-30', 1, 5, 'ann')
        rows = W.record(rows, 2, 'b', '2026-11-01', '2026-11-15', 1, 5, 'ann')
        rows = W.record(rows, 3, 'a', '2026-11-02', '2026-11-30', 1, 5, 'bob')     # the same page and day as war 1
        rows = W.record(rows, 4, 'c', '2026-11-01', '2026-12-31', 1, 5, 'ann')     # not over
        rows = W.record(rows, 5, 'd', '2026-11-01', '', 1, 5, 'ann')               # no last day
        rows = W.record(rows, 6, 'e', '2026-11-01', '2026-11-20', 1, 5, 'ann')     # already written down
        marks = {('e', '2026-11-20'): 0.5}
        self.assertEqual(W.due_unmarked(rows, marks, '2026-12-10'), [('b', '2026-11-15'), ('a', '2026-11-30')])
        self.assertEqual(W.due_unmarked(rows, marks, '2026-11-30'), [('b', '2026-11-15')])
        self.assertEqual(W.due_unmarked(rows, marks, '2026-11-15'), [])

    def test_running_wars_come_first_and_the_score_that_moved_furthest_leads(self):
        def w(war, state, change, started='2026-12-01'):
            return {'war': war, 'state': state, 'change': change, 'started': started}
        got = W.ranked([w('1', W.ENDED, 9.0), w('2', W.RUNNING, 0.1), w('3', W.RUNNING, -0.5), w('4', W.RUNNING, 0.1, '2026-12-09'),
                        w('5', W.ENDED, None), w('6', W.RUNNING, 0.0), w('7', W.ENDED, -9.5)])
        self.assertEqual([x['war'] for x in got], ['3', '4', '2', '6', '7', '1', '5'])


class TestABuildIsDatedByTheDayAWarEndsOn(unittest.TestCase):
    """A war's last day and a pool's month are UTC days. Git's short date is the day where the committer was, and GitHub dates a merge by the clock of
    whoever made it: a page built from one made late on an evening in California read a war that had ended as still running, and offered bets in the
    pool of the month before."""

    def test_a_merge_made_in_the_evening_west_of_utc_is_a_version_of_the_next_day(self):
        import render_site as RS, predictions as PRED
        r = Repository(); self.addCleanup(r.close); r.git('commit', '-q', '--allow-empty', '-m', 'merged', at='2026-12-31T22:30:00-07:00')
        self.assertEqual(r.git('log', '-1', '--format=%cs'), '2026-12-31', 'git gives the UTC day, so this test shows nothing')
        with mock.patch.object(RS, '__file__', os.path.join(r.root, 'tools', 'static-site', 'render_site.py')): c = types.SimpleNamespace(prov=RS.provenance())
        self.assertEqual((c.prov['date'], c.prov['time']), ('2027-01-01', '2027-01-01T05:30Z'))
        self.assertTrue(W.over(W.record([], 1, 'a', '2026-12-01', '2026-12-31', 1.0, 10, 'ann')[0], PRED.today_of(c)))
        self.assertEqual(RS.bet_month(c), ('January 2027', '2027-01-31'))

    def test_a_copy_that_is_no_checkout_goes_by_the_utc_day_as_well(self):
        import predictions as PRED
        utc = lambda: datetime.datetime.now(datetime.timezone.utc).date(); days = set(); zone = os.environ.get('TZ')
        def put(name):
            if name is None: os.environ.pop('TZ', None)
            else: os.environ['TZ'] = name
            time.tzset()
        try:
            for name in ('Etc/GMT+12', 'Etc/GMT-14'):             # at any hour, one of the two has another day than UTC
                put(name); days.add(datetime.date.today()); before = utc()
                self.assertIn(PRED.today_of(types.SimpleNamespace(prov={'date': ''})), (before, utc()), name); self.assertIn(K.today(), (str(before), str(utc())), name)
        finally: put(zone)
        self.assertGreater(len(days), 1)


class TestTheDailyJobWritesDownAWarsLastDay(unittest.TestCase):

    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='wars-marks-')
        rows = W.record([], 1, 'a', '2026-11-01', '2026-11-30', 1.0, 5, 'ann')
        rows = W.record(rows, 2, 'b', '2026-11-01', '2099-12-31', 1.0, 5, 'ann')
        rows = W.record(rows, 3, 'gone', '2026-11-01', '2026-11-20', 1.0, 5, 'ann')
        W.write(self.d, rows)

    def tearDown(self): shutil.rmtree(self.d, ignore_errors=True)

    def test_a_war_past_its_last_day_waits_and_one_still_running_does_not(self):
        import datetime
        self.assertEqual(MARKS.waiting(self.d, datetime.date(2026, 12, 1)), [('gone', '2026-11-20'), ('a', '2026-11-30')])
        self.assertEqual(MARKS.waiting(self.d, datetime.date(2026, 11, 30)), [('gone', '2026-11-20')])
        self.assertEqual(MARKS.waiting(self.d, datetime.date(2026, 11, 20)), [])

    def test_the_score_is_written_once_and_the_war_reads_it_from_then_on(self):
        import datetime
        day = datetime.date(2026, 12, 1)
        new = MARKS.take(self.d, day, lambda k, due: {'a': 1.42, 'b': 7.0}.get(k))
        self.assertEqual(new, [('gone', '2026-11-20', MK.GONE), ('a', '2026-11-30', 1.42)])
        marks = MK.read_marks(self.d)
        self.assertEqual(marks, {('a', '2026-11-30'): 1.42, ('gone', '2026-11-20'): MK.GONE})
        # a later run, with the page's Score somewhere else, writes nothing and changes nothing
        self.assertEqual(MARKS.take(self.d, datetime.date(2026, 12, 9), lambda k, due: 99.0), [])
        self.assertEqual(MK.read_marks(self.d), marks)
        by = {r['war']: W.reading(r, day, lambda k: 99.0, lambda k, d: marks.get((k, d))) for r in W.read(self.d)}
        self.assertEqual((by['1']['state'], by['1']['score'], by['1']['strength']), (W.ENDED, 1.42, {'for': W.BASE + 42, 'against': W.BASE - 42}))
        self.assertEqual((by['2']['state'], by['2']['score']), (W.RUNNING, 99.0))
        self.assertEqual((by['3']['state'], by['3']['strength']), (W.ENDED, None))

    def test_the_workflow_that_runs_the_job_counts_wars_before_it_installs_anything(self):
        with open(os.path.join(HERE, '..', '..', '.github', 'workflows', 'marks.yml'), encoding='utf-8') as fh: wf = fh.read()
        self.assertIn('marks.py --due', wf); self.assertIn('marks.py --record', wf)
        self.assertLess(wf.index('marks.py --due'), wf.index('pip install'), 'the count of what is waiting comes before anything is installed')


class TestNoScoreReadsAWar(unittest.TestCase):

    SCORERS = ('score_reference', 'evidence', 'confidence', 'tally', 'sensitivity', 'reasonrank', 'similarity', 'integrity', 'conformance',
               'views', 'predictions', 'ise_tables', 'outcome', 'score_rules', 'engagement', 'market', 'exchanges', 'claim_types',
               'standalone', 'fallacy', 'publish')

    def test_no_scorer_reads_the_wars_or_the_files_a_game_reads(self):
        for name in self.SCORERS:
            with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: src = fh.read()
            self.assertNotRegex(src, r'\bimport wars\b|\bfrom wars\b|\bwars as\b|wars\.csv|\bsite_api\b|\.wars\b|player_strength|Player strength',
                                f'{name}.py reads the wars of ideas')

    def test_the_rule_and_the_files_score_nothing_and_fetch_nothing(self):
        for name, may in (('wars', {'csv', 'datetime', 'os', 're', 'ledger'}), ('ledger', {'csv', 'os', 're'}), ('site_api', {'wars'})):
            with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: src = fh.read()
            got = set()
            for node in ast.walk(ast.parse(src)):
                if isinstance(node, ast.Import): got |= {a.name.split('.')[0] for a in node.names}
                elif isinstance(node, ast.ImportFrom): got.add((node.module or '').split('.')[0])
            self.assertEqual(got, may, f'{name}.py is handed every Score it uses and imports no module that works one out')
            self.assertNotRegex(src, r'urlopen|requests\.|http\.client|socket', f'{name}.py fetches nothing')

    def test_the_daily_job_reads_wars_only_for_the_days_to_write_down(self):
        with open(os.path.join(HERE, 'marks.py'), encoding='utf-8') as fh: src = fh.read()
        self.assertEqual(re.findall(r'WARS\.(\w+)', src), ['due_unmarked', 'read'])


class TestTheFormThatStartsAWar(unittest.TestCase):

    def setUp(self):
        self.content = small_corpus()
        self.root = tempfile.mkdtemp(prefix='war-root-')

    def tearDown(self):
        for d in (self.content, self.root): shutil.rmtree(d, ignore_errors=True)

    def run_(self, ev, **kw):
        r = Runner(**kw)
        return K.process(ev, content=self.content, run=r, root=self.root), r

    def comment(self, r):
        return next(a[a.index('--body') + 1] for a in r.ran('gh', 'issue', 'comment'))

    def score(self, key):
        """The Score the page leads with, and how many entries the tables hold. The page's truth score is another
        number here, so a war that started from it would show."""
        import render_site as RS
        c = RS.Corpus(self.content, 'war')
        score = RS.score_value(c, c.tabs[key])
        self.assertNotEqual(round(score, 2), round(c.truth(c.tabs[key]), 2), f'{key}: its Score and its truth score read the same here')
        return score, len(c.rows[1])

    def test_the_form_parses_by_its_label_and_by_its_heading(self):
        sub = K.submission(start(ends='2027-01-31')['issue'])
        self.assertEqual((sub['form'], sub['fields']), ('war', {'page': 'a', 'ends': '2027-01-31'}))
        ev = start(); ev['issue']['labels'] = []
        sub = K.submission(ev['issue'])
        self.assertEqual((sub['form'], sub['fields'].get('page'), sub['fields'].get('ends') or ''), ('war', 'a', ''))

    def test_the_issue_form_declares_the_fields_the_page_sends(self):
        import render_site as RS
        with open(os.path.join(HERE, '..', '..', '.github', 'ISSUE_TEMPLATE', 'war.yml'), encoding='utf-8') as fh: yml = fh.read()
        self.assertEqual(set(re.findall(r'^\s+label: (.+)$', yml, re.M)), set(K.FIELDS['war']))
        self.assertEqual(set(re.findall(r'^\s+id: (.+)$', yml, re.M)), set(K.FIELDS['war'].values()))
        self.assertIn('labels: [war]', yml)
        self.assertIn(f'{W.BASE:,}', yml, 'the form states the strength both sides start with as the rule has it')
        q = parse_qs(urlparse(RS.war_url('a', 'Cities should plant more trees.')).query)
        self.assertEqual((q['template'], q['labels'], q['page']), (['war.yml'], ['war'], ['a']))
        q = parse_qs(urlparse(API.start_a_war(RS.NEW_ISSUE, 'a')).query)
        self.assertEqual((q['template'], q['labels'], q['page']), (['war.yml'], ['war'], ['a']))
        with open(os.path.join(HERE, '..', '..', '.github', 'workflows', 'intake.yml'), encoding='utf-8') as fh: wf = fh.read()
        self.assertIn("'war'", wf); self.assertIn('### Ends on', wf); self.assertIn('gh label create war', wf)

    def test_a_war_starts_at_the_score_the_page_has_that_day_and_goes_straight_in(self):
        score, entries = self.score('b')
        done, r = self.run_(start(page='b', number=41, login='ann'), say={('git', 'rev-parse', 'HEAD'): 'c' * 40 + '\n'})
        self.assertEqual((done['did'], done['war'], done['key'], done['ends']), ('war', '41', 'b', ''))
        self.assertEqual(done['start'], score)
        self.assertEqual(W.read(self.content), [{'war': '41', 'page': 'b', 'started': '2026-09-29', 'ends': '', 'start': round(score, 6),
                                                 'entries': entries, 'added_by': 'ann', 'issue': '41', 'commit': 'c' * 40}])
        added = [a for add in r.ran('git', 'add') for a in add[2:] if not a.startswith('-')]
        self.assertEqual(added, [W.path(self.content)], 'the commit holds the table of wars and nothing a score reads')
        self.assertEqual(r.ran('git', 'push')[0], ['git', 'push', 'origin', 'HEAD:master'])
        self.assertFalse(r.ran('gh', 'pr', 'create'), 'nothing typed reaches a page, so a war needs no review')
        self.assertFalse([a for a in r.log if any('sync_content' in x for x in a)], 'the workbook has no sheet of wars to bring into step')
        said = self.comment(r)
        for part in (f'war of ideas 41', f'Its Score today is {score:+.2f},', f'{W.BASE:,}', K.SITE + 'w/41.html', K.SITE + 'api/v1/wars/41.json',
                     K.SITE + 'api.html', 'It has no last day', 'No score reads a war'):
            self.assertIn(part, said)
        self.assertTrue(r.ran('gh', 'issue', 'close'))

    def test_a_starting_score_that_rounds_to_zero_is_written_one_way(self):
        """A page shows a Score of -0.003 as +0.00, so the reply to the form and the note on its commit do too: a war
        said to start from "-0.00" would name a number no page shows."""
        import render_site as RS
        from unittest import mock
        with mock.patch.object(RS, 'score_value', return_value=-0.003):
            done, r = self.run_(start(page='b', number=44))
        self.assertEqual((done['did'], done['start']), ('war', 0.0))
        said = self.comment(r)
        message = next(a[a.index('-m') + 1] for a in r.ran('git', 'commit'))
        for text in (said, message):
            self.assertIn('+0.00', text)
            self.assertNotIn('-0.00', text)
        self.assertEqual(W.strength(W.read(self.content)[0]['start'], 0.0), {'change': 0.0, 'for': W.BASE, 'against': W.BASE})

    def test_a_war_can_have_a_last_day_and_be_over_a_claim(self):
        done, r = self.run_(start(page='r1', ends='2026-12-31', number=42))
        self.assertEqual((done['did'], done['key'], done['ends']), ('war', 'r1', '2026-12-31'))
        self.assertEqual(W.read(self.content)[0]['ends'], '2026-12-31')
        self.assertIn('It runs to the end of 2026-12-31', self.comment(r))

    def test_the_address_of_a_page_is_taken_for_its_key(self):
        for typed in (K.SITE + 'p/a.html', K.SITE + 'p/a.html#take-part', K.SITE + 'p/a.json', '  a  '):
            self.assertEqual(K.key_typed(typed), 'a', typed)
        for typed in ('https://example.org/p/a.html', K.SITE + 'p/a/b.html', K.SITE + 'w/a.html', K.SITE + 'p/a.html more'):
            self.assertEqual(K.key_typed(typed), typed.strip(), 'anything else is no page')
        done, _ = self.run_(start(page=K.SITE + 'p/b.html', number=43))
        self.assertEqual((done['did'], done['key']), ('war', 'b'))

    def test_what_cannot_start_a_war_is_answered_and_nothing_is_written(self):
        for ev, code, says in ((start(page='nope'), 'unknown page', 'no page with the key'),
                               (start(page='i1'), 'not a claim', 'a belief or a claim'),
                               (start(ends='next week'), 'bad end day', 'YYYY-MM-DD'),
                               (start(ends='12/31/2026'), 'bad end day', 'YYYY-MM-DD'),
                               (start(ends='2026-13-45'), 'bad end day', 'YYYY-MM-DD'),
                               (start(ends='2026-09-29'), 'end day passed', 'after the day the war starts'),
                               (start(ends='2026-01-01'), 'end day passed', 'after the day the war starts')):
            done, r = self.run_(ev)
            self.assertEqual((done['did'], done['why']), ('nothing', code))
            self.assertIn(says, self.comment(r)); self.assertIn('No war was started', self.comment(r))
            self.assertTrue(r.ran('gh', 'issue', 'close')); self.assertFalse(r.ran('git', 'commit')); self.assertFalse(r.ran('git', 'push'))
            self.assertFalse(os.path.exists(W.path(self.content)))

    def test_typed_words_reach_a_reply_only_as_code(self):
        done, r = self.run_(start(page='x` @someone Fixes #12 ' + 'y' * 200))
        self.assertEqual(done['why'], 'unknown page')
        said = self.comment(r)
        shown = re.search(r'`([^`]*)`', said).group(1)
        self.assertIn('@someone', shown, 'what was typed is quoted back inside code marks, where it notifies nobody and closes nothing')
        self.assertNotIn('@someone', said.replace('`' + shown + '`', '')); self.assertLessEqual(len(shown), 60)

    def test_a_second_war_over_the_same_page_the_same_day_is_the_first_one(self):
        self.run_(start(number=44, login='ann'))
        done, r = self.run_(start(number=45, login='bob'))
        self.assertEqual((done['did'], done['why'], done['war']), ('nothing', 'already running', '44'))
        self.assertIn(K.SITE + 'w/44.html', self.comment(r)); self.assertFalse(r.ran('git', 'push'))
        self.assertEqual([x['war'] for x in W.read(self.content)], ['44'])
        # another last day is another war
        done, _ = self.run_(start(number=46, login='bob', ends='2027-06-30'))
        self.assertEqual(done['did'], 'war')
        self.assertEqual([x['war'] for x in W.read(self.content)], ['44', '46'])

    def test_an_edited_form_does_not_move_the_starting_line(self):
        self.run_(start(number=47))
        was = W.read(self.content)
        # the tables change, and the form is sent again under the same number, as an edit sends it
        rows = W.read(self.content); rows[0]['start'] = rows[0]['start'] + 0.0
        ev = start(page='b', ends='2027-01-01', number=47)
        done, r = self.run_(ev)
        self.assertEqual((done['did'], done['why'], done['war']), ('nothing', 'already started', '47'))
        self.assertEqual(W.read(self.content), was, 'the war stands as it was started')
        self.assertIn('stands as it was started', self.comment(r)); self.assertFalse(r.ran('git', 'push'))

    def test_one_account_starts_only_so_many_wars_in_a_day(self):
        pages = ['a', 'b', 'r1', 'r2', 'e1']
        self.assertGreater(len(pages), W.A_DAY)
        for i, key in enumerate(pages[:W.A_DAY]):
            done, _ = self.run_(start(page=key, number=50 + i, login='ann'))
            self.assertEqual(done['did'], 'war', key)
        done, r = self.run_(start(page=pages[W.A_DAY], number=60, login='Ann'))
        self.assertEqual((done['did'], done['why']), ('nothing', 'too many'))
        self.assertIn('the most one account can start in a day', self.comment(r))
        self.assertEqual(len(W.read(self.content)), W.A_DAY)
        done, _ = self.run_(start(page=pages[W.A_DAY], number=61, login='bob'))
        self.assertEqual(done['did'], 'war', 'another account is not held to the first one\'s count')


class TestThePagesAndTheFilesShowAWar(unittest.TestCase):
    """One set of tables built twice, with wars and with none. The wars: three running over belief a that have moved
    different ways (11, 12 and 15, the last far enough to put a side on the floor), one over belief b that ended at a
    Score written down for its last day (13), one over a claim that has not moved (14), one whose page was gone on its
    last day (16) and one past its last day with no Score written down yet (19)."""

    @classmethod
    def setUpClass(cls):
        import history as HISTORY, render_site as RS
        cls.RS = RS
        cls.with_, cls.without = corpus(), corpus()
        c0 = RS.Corpus(cls.with_, 'wars')
        cls.sa, cls.sb, cls.sr = (RS.score_value(c0, c0.tabs[k]) for k in ('a', 'b', 'r1'))
        n = len(c0.rows[1])
        rows = W.record([], 11, 'a', '2020-01-01', '', cls.sa - 0.25, n, 'ann', 11)
        rows = W.record(rows, 12, 'a', '2020-02-02', '2099-12-31', cls.sa + 0.5, n, 'bob', 12)
        rows = W.record(rows, 13, 'b', '2020-03-03', '2020-06-30', 0.10, n, 'ann', 13)
        rows = W.record(rows, 14, 'r1', '2020-04-04', '', cls.sr, n, '', 14)
        rows = W.record(rows, 15, 'a', '2020-05-05', '', cls.sa + 20, n, 'ann', 15)
        rows = W.record(rows, 16, 'a', '2020-06-06', '2020-07-07', 1.0, n, 'ann', 16)
        rows = W.record(rows, 19, 'a', '2020-08-08', '2020-09-09', cls.sa - 0.10, n, 'ann', 19)
        W.write(cls.with_, rows)
        MK.write_marks(cls.with_, {('b', '2020-06-30'): 1.47, ('a', '2020-07-07'): MK.GONE},
                       {('b', '2020-06-30'): '2020-07-01', ('a', '2020-07-07'): '2020-07-08'})
        # a character reads the record of a belief's Score, which holds belief a here, and belief a has met a change in the rule
        for d in (cls.with_, cls.without):
            HISTORY.write(d, [('2020-01-01', 'a', 2.5, [])], [('2020-01-01', '0' * 40, n)])
            RC.write(d, {RC.belief('a'): [RC.Recount('a' * 40, '2020-01-01', '0' * 40, 1.0, 1.75)]})
        cls.out_w, cls.out_n, cls.out_2 = (tempfile.mkdtemp(prefix=p) for p in ('wars-w-', 'wars-n-', 'wars-2-'))
        cls.cw, cls.broken_w = RS.build(cls.with_, cls.out_w)
        cls.cn, cls.broken_n = RS.build(cls.without, cls.out_n)
        cls.shown = ['15', '12', '11', '19', '14', '13', '16']          # the order the list gives them

    @classmethod
    def tearDownClass(cls):
        for d in ('with_', 'without', 'out_w', 'out_n', 'out_2'): shutil.rmtree(getattr(cls, d, ''), ignore_errors=True)

    def page(self, out, name):
        with open(os.path.join(out, name), encoding='utf-8') as fh: return fh.read()

    def data(self, out, name):
        with open(os.path.join(out, API.DIR, name), encoding='utf-8') as fh: return json.load(fh)

    def numbers(self, out, name):
        """The lines among a page's numbers, as {name: the line's html}."""
        m = re.search(r'<dl\b[^>]*class="readout"[^>]*>(.*?)</dl>', self.page(out, name), re.S)
        self.assertIsNotNone(m, f'{name} has no numbers')
        return dict(re.findall(r'<dt>(.*?)</dt><dd>(.*?)</dd>', m.group(1), re.S))

    def files(self, out):
        return sorted(os.path.relpath(os.path.join(d, f), out) for d, _, fs in os.walk(out) for f in fs)

    def test_both_builds_are_whole(self):
        self.assertEqual((self.broken_w, self.broken_n), ([], []))
        self.assertEqual(len(self.cw.wars), 7); self.assertEqual(self.cn.wars, [])
        self.assertEqual([w['war'] for w in self.RS.wars_of(self.cw)], self.shown)
        self.assertNotEqual(MK.shown(self.sb), 1.47, 'the ended war would read the same from the page as from the Score written down')

    def test_no_war_moves_any_number(self):
        moved = 0
        for pid in self.cw.specs:
            key = self.cw.key[pid]
            self.assertEqual(self.cw.truth(pid), self.cn.truth(pid), f'{key}: a war moved the truth score')
            if self.cw.kind(pid) in ('belief', 'claim'):
                self.assertEqual(self.cw.score(pid), self.cn.score(pid), f'{key}: a war moved the Score')
                moved += abs(self.cw.score(pid)) > 0.01
            self.assertEqual(self.cw.conf.of(pid), self.cn.conf.of(pid)); self.assertEqual(self.cw.rank.of(pid), self.cn.rank.of(pid))
        self.assertTrue(moved, 'every Score here is 0, so the comparison above shows nothing')
        for key in ('r2', 'e1', 'k1', 'i1'):
            self.assertEqual(self.page(self.out_w, f'p/{key}.html'), self.page(self.out_n, f'p/{key}.html'), f'{key} has no war over it')
            self.assertEqual(self.page(self.out_w, f'p/{key}.json'), self.page(self.out_n, f'p/{key}.json'))
        self.assertEqual(self.page(self.out_w, 'p/a.json'), self.page(self.out_n, 'p/a.json'), 'a war is not part of what is worked out for a page')

    def test_every_belief_and_claim_page_can_start_a_war_and_no_other_page_can(self):
        seen = 0
        for pid in self.cn.specs:
            key, kind = self.cn.key[pid], self.cn.kind(pid)
            html_ = self.page(self.out_n, f'p/{key}.html')
            if kind not in ('belief', 'claim'):
                self.assertNotIn('War of ideas', html_, f'{key} is a page of kind {kind}'); continue
            line = self.numbers(self.out_n, f'p/{key}.html').get('War of ideas')
            self.assertIsNotNone(line, f'{key} has no line for a war of ideas')
            m = re.search(r'<a href="([^"]+)"[^>]*>Start a war of ideas</a>', line)
            q = parse_qs(urlparse(m.group(1).replace('&amp;', '&')).query)
            self.assertEqual(q, {'template': ['war.yml'], 'page': [key]})
            self.assertIn('href="../method.html#wars"', line)
            self.assertNotIn('../w/', line, 'a page with no war over it names none')
            seen += 1
        self.assertGreater(seen, 10)

    def test_a_page_names_the_wars_over_it_with_both_sides_strength(self):
        line = self.numbers(self.out_w, 'p/b.html')['War of ideas']
        self.assertIn('<a href="../w/13.html">War 13</a>, started 2020-03-03, ended 2020-06-30: Player strength '
                      f'{W.BASE + 137:,} for and {W.BASE - 137:,} against', line)
        self.assertIn('>Start another</a>', line); self.assertNotIn('wars.html', line)
        line = self.numbers(self.out_w, 'p/r1.html')['War of ideas']
        self.assertIn(f'War 14</a>, started 2020-04-04: Player strength {W.BASE:,} for and {W.BASE:,} against', line)
        # belief a has more wars than a page names: the first of the list's order, then the list
        line = self.numbers(self.out_w, 'p/a.html')['War of ideas']
        named = re.findall(r'href="\.\./w/(\d+)\.html"', line)
        self.assertEqual(named, [w for w in self.shown if w in ('11', '12', '15', '16', '19')][:self.RS.WAR_SHOWN])
        self.assertIn(f'<a href="../wars.html">{self.RS.WARS_TITLE}</a>', line)
        self.assertIn(f'ends 2099-12-31: Player strength {W.BASE - 50:,} for and {W.BASE + 50:,} against', line)

    def test_a_wars_page_shows_the_two_scores_and_what_they_come_to(self):
        sf = self.RS.sf
        want = {'11': ('Score', sf(self.sa - 0.25), sf(self.sa), '+0.25', f'{W.BASE + 25:,} for and {W.BASE - 25:,} against'),
                '12': ('Score', sf(self.sa + 0.5), sf(self.sa), '-0.50', f'{W.BASE - 50:,} for and {W.BASE + 50:,} against'),
                '13': ('Score at the end', '+0.10', '+1.47', '+1.37', f'{W.BASE + 137:,} for and {W.BASE - 137:,} against'),
                '14': ('Score', sf(self.sr), sf(self.sr), '+0.00', f'{W.BASE:,} for and {W.BASE:,} against'),
                '15': ('Score', sf(self.sa + 20), sf(self.sa), '-20.00', f'{W.FLOOR:,} for and {W.BASE + 2000:,} against'),
                '19': ('Score', sf(self.sa - 0.10), sf(self.sa), '+0.10', f'{W.BASE + 10:,} for and {W.BASE - 10:,} against')}
        for war, (second, at_start, score, change, strength) in want.items():
            got = self.numbers(self.out_w, f'w/{war}.html')
            self.assertEqual(list(got), ['Score at the start', second, 'Change', 'Player strength'], war)
            self.assertEqual((got['Score at the start'], got[second], got['Change'], got['Player strength']), (at_start, score, change, strength), war)
        # a war whose page was gone on its last day has a start and nothing to compare it with
        self.assertEqual(self.numbers(self.out_w, 'w/16.html'), {'Score at the start': '+1.00'})
        self.assertIn('>The page this war is over had no Score on the last day of the war, so there is nothing to compare.</p>', self.page(self.out_w, 'w/16.html'))

    def test_a_wars_page_is_the_same_template_for_every_war(self):
        def shape(war):
            h = self.page(self.out_w, f'w/{war}.html')
            h = h[h.index('<main'):]
            return re.sub(r'>[^<]+<', '><', re.sub(r'="[^"]*"', '=""', h))
        self.assertEqual(shape('11'), shape('14'), 'two running wars with no last day differ only in their words and numbers')
        self.assertEqual(shape('12'), shape('19'))
        for war in self.shown:
            h = self.page(self.out_w, f'w/{war}.html'); key = next(w['page'] for w in self.cw.wars if w['war'] == war)
            self.assertRegex(h, rf'<p class="kind"><a href="\.\./{self.RS.GUIDE.PAGE}#war-page">War of ideas</a></p>')
            self.assertRegex(h, rf'<h1><a href="\.\./p/{key}\.html">[^<]+</a></h1>')
            self.assertRegex(h, rf'<p class="meta">War {war} · Started 20\d\d-\d\d-\d\d')
            self.assertIn(f'href="../{API.DIR}wars/{war}.json">This war as data</a>', h)
            self.assertIn(f'href="../p/{key}.html#take-part">Add to this {"claim" if key == "r1" else "belief"}</a>', h)
            self.assertIn('href="../api.html">API</a>', h); self.assertIn('href="../method.html#wars">The rules</a>', h)
            self.assertNotRegex(text(h), r'\b(today|now|currently)\b', 'a page is read long after it is built')
        self.assertIn('· Ended 2020-06-30</p>', self.page(self.out_w, 'w/13.html'))
        self.assertIn('· Ends 2099-12-31</p>', self.page(self.out_w, 'w/12.html'))
        self.assertIn('· Ends 2020-09-09</p>', self.page(self.out_w, 'w/19.html'), 'a war is not called ended until the Score for its last day is written down')
        self.assertIn(f'id="take-part"', self.page(self.out_w, 'p/a.html')); self.assertIn('id="take-part"', self.page(self.out_w, 'p/r1.html'))
        self.assertIn('id="war-page"', self.page(self.out_w, self.RS.GUIDE.PAGE)); self.assertIn('id="wars"', self.page(self.out_w, 'method.html'))

    def test_every_war_has_a_page_and_a_file_and_an_interest_page_names_none(self):
        self.assertEqual(sorted(os.listdir(os.path.join(self.out_w, 'w'))), sorted(f'{w}.html' for w in self.shown))
        self.assertEqual(sorted(os.listdir(os.path.join(self.out_w, API.DIR, 'wars'))), sorted(f'{w}.json' for w in self.shown))
        self.assertNotIn('War of ideas', self.page(self.out_w, 'p/i1.html'))

    def test_the_list_gives_running_wars_first_and_the_score_that_moved_furthest_first(self):
        files = follow(self.out_w, 'wars.html')
        h = ''.join(html_ for _, html_ in files)
        self.assertEqual(re.findall(r'href="w/(\d+)\.html"', h), self.shown)
        self.assertRegex(files[0][1], rf'<h1[^>]*>{self.RS.WARS_TITLE}</h1>')
        run, end = h.index('id="running"'), h.index('id="ended"')
        self.assertLess(run, h.index('w/15.html')); self.assertLess(h.index('w/14.html'), end); self.assertLess(end, h.index('w/13.html'))
        heads = [re.findall(r'<th\b[^>]*>(.*?)</th>', t) for t in re.findall(r'<table\b[^>]*class="scored[^"]*"[^>]*>.*?</thead>', h, re.S)]
        self.assertEqual(heads, [['#', 'Belief or claim', 'Score at the start', 'Score', 'Change', 'Player strength'],
                                 ['#', 'Belief or claim', 'Score at the start', 'Score at the end', 'Change', 'Player strength']])
        row = re.search(r'<tr><td class="rk"[^>]*>1</td>.*?</tr>', h[end:], re.S).group(0)
        self.assertIn('<a href="p/b.html">Cities should pave their parks.</a>', row)
        self.assertEqual(re.findall(r'<td[^>]*>([^<]*)</td>', row)[-4:], ['+0.10', '+1.47', '+1.37', f'{W.BASE + 137:,} for and {W.BASE - 137:,} against'])
        # what the list means comes after its last table, and links the longer account
        self.assertLess(h.rindex('</table>'), h.index('lists.html#wars'))
        self.assertIn('id="wars"', self.page(self.out_w, 'lists.html'))
        self.assertRegex(self.page(self.out_w, 'lists.html'), r'id="wars">.*?<a class="wiki" href="wars\.html">Open the list')
        self.assertIn('href="wars.html"', self.page(self.out_w, 'about.html'))

    def test_with_no_war_there_is_no_list_and_nothing_links_one(self):
        self.assertFalse(os.path.exists(os.path.join(self.out_n, 'wars.html'))); self.assertFalse(os.path.isdir(os.path.join(self.out_n, 'w')))
        self.assertFalse(os.path.exists(os.path.join(self.out_n, 'data', W.FILE)))
        seen = 0
        for name in self.files(self.out_n):
            if not name.endswith('.html'): continue
            self.assertNotRegex(self.page(self.out_n, name), r'href="(?:\.\./)?(?:wars(?:-\d+)?\.html|w/)', f'{name} links a list or a war that is not there')
            seen += 1
        self.assertGreater(seen, 30)
        self.assertEqual(self.data(self.out_n, 'wars.json')['wars'], [], 'a game still finds the list, with nothing in it')
        self.assertTrue(os.path.exists(os.path.join(self.out_n, 'api.html')))
        self.assertTrue(os.path.exists(os.path.join(self.out_w, 'data', W.FILE)), 'the table of wars is published beside the other tables')

    def test_the_files_hold_exactly_the_fields_the_api_page_says_they_hold(self):
        every, with_war = names(API.EVERY_FILE), names(API.WITH_A_WAR)
        for out in (self.out_w, self.out_n):
            self.assertEqual(set(self.data(out, 'index.json')), every | names(API.INDEX_FIELDS))
            b = self.data(out, 'beliefs.json')
            self.assertEqual(set(b), every | {'beliefs'})
            self.assertEqual(len(b['beliefs']), len(self.cw.beliefs))
            for x in b['beliefs']: self.assertEqual(set(x), names(API.BELIEF_FIELDS), x['key'])
            past = self.data(out, 'history.json')
            self.assertEqual(set(past), every | names(API.WITH_THE_HISTORY) | {'beliefs'})
            self.assertEqual([x['key'] for x in past['beliefs']], [x['key'] for x in b['beliefs']])
            for x in past['beliefs']: self.assertEqual(set(x), names(API.HISTORY_FIELDS), x['key'])
            ws = self.data(out, 'wars.json')
            self.assertEqual(set(ws), every | with_war | {'wars'})
            for x in ws['wars']: self.assertEqual(set(x), names(API.WAR_FIELDS), x['war'])
        ws = self.data(self.out_w, 'wars.json')['wars']
        self.assertEqual([x['war'] for x in ws], self.shown)
        for x in ws:
            one = self.data(self.out_w, f'wars/{x["war"]}.json')
            self.assertEqual(set(one), every | with_war | names(API.WAR_FIELDS + API.ITS_OWN_FILE))
            self.assertEqual({k: one[k] for k in x}, x, 'a war is the same in its own file as in the list')
            self.assertEqual(one['added'], [], 'nothing was filed after these wars began')
            self.assertEqual(set(x['belief']), {'key', 'statement', 'kind', 'page', 'data'})
        got = {a for a, _ in API.ADDRESSES}
        under = {os.path.relpath(f, API.DIR) for f in self.files(self.out_w) if f.startswith(API.DIR)}
        self.assertEqual({re.sub(r'^wars/[^/]+\.json$', 'wars/{war}.json', f) for f in under}, got, 'an address the page lists is not written, or a file is written that it does not list')

    def test_the_api_page_lists_every_address_and_every_field(self):
        h = self.page(self.out_w, 'api.html')
        self.assertRegex(h, r'<h1[^>]*>API</h1>')
        for a, _ in API.ADDRESSES: self.assertIn(f'<code>{self.RS.PUBLIC}{API.DIR}{a}</code>', h)
        for part, fields in (('war', API.WAR_FIELDS + API.ITS_OWN_FILE), ('beliefs', API.BELIEF_FIELDS), ('history', API.HISTORY_FIELDS), ('index', API.INDEX_FIELDS)):
            sec = re.search(rf'<section\b[^>]*id="{part}".*?</section>', h, re.S).group(0)
            self.assertEqual(re.findall(r'<td class="t"[^>]*><code>([^<]+)</code></td>', sec), [n for n, _ in fields], part)
        for n, _ in API.EVERY_FILE + API.WITH_A_WAR + API.WITH_THE_HISTORY: self.assertIn(f'<code>{n}</code>', h)
        for v in (f'{W.BASE:,}', str(W.PER_POINT), 'never below ' + str(W.FLOOR)): self.assertIn(v, h)
        self.assertIn('href="method.html#wars"', h); self.assertIn('href="wars.html"', h)
        self.assertNotIn('href="wars.html"', self.page(self.out_n, 'api.html'))

    def test_the_sample_for_a_character_with_several_abilities_runs_on_the_files_the_build_wrote(self):
        """The owner's goal is a character whose strength, speed and recovery each follow a belief of its own. The page's
        Python is run as it stands, its addresses answered from the build, and has to give what wars.strength gives."""
        import html as H, io, urllib.request
        from unittest import mock
        h = self.page(self.out_w, 'api.html')
        sec = re.search(r'<section\b[^>]*id="character".*?</section>', h, re.S).group(0)
        samples = [H.unescape(x) for x in re.findall(r'<pre class="brief"><code>(.*?)</code></pre>', sec, re.S)]
        self.assertEqual(len(samples), 2)
        listed = {b['key']: b['steady_score'] for b in self.data(self.out_w, 'history.json')['beliefs']}
        key, score = 'a', listed['a']
        self.assertEqual((score, listed['b']), (1.75, None), 'the last Score recorded for a, less the 0.75 a change in the rule put it up by, and b, which nothing is recorded for')
        py = samples[1].replace("('KEY1', 'for', 0.00)", repr((key, 'for', round(score - 1.23, 2)))).replace("('KEY2', 'against', 0.00)", repr((key, 'against', round(score - 1.23, 2))))
        self.assertEqual(py.count(f'({key!r}, '), 2, 'the sample no longer holds the places a key goes')
        asked = []
        def run(sample):
            got = {}; asked.clear()
            with mock.patch.object(urllib.request, 'urlopen', answer): exec(compile(sample, 'the sample on api.html', 'exec'), got)
            return got['character']
        def answer(url):
            self.assertTrue(url.startswith(self.RS.PUBLIC), url); asked.append(url)
            with open(os.path.join(self.out_w, url[len(self.RS.PUBLIC):]), 'rb') as fh: return io.BytesIO(fh.read())
        want = W.strength(round(score - 1.23, 2), score)
        self.assertEqual(run(py), {'strength': want['for'], 'speed': want['against'], 'recovery': None}, 'KEY3 is no belief, so recovery is None')
        self.assertEqual(run(py.replace('KEY3', 'b')), run(py), 'an ability whose belief has nothing recorded yet has a number')
        self.assertEqual((want['for'], want['against']), (W.BASE + 123, W.BASE - 123))
        self.assertEqual(len(asked), 2)
        self.assertIn('href="api.html"', self.page(self.out_w, 'about.html')); self.assertIn('href="api.html"', self.page(self.out_w, 'method.html'))
        self.assertEqual(self.data(self.out_w, 'index.json')['strength_rule'], W.rule_json())
        self.assertEqual(self.data(self.out_w, 'wars.json')['strength_rule'], W.rule_json())

    def test_the_samples_in_javascript_and_the_ones_that_read_a_war_run_as_they_stand_too(self):
        """Somebody copies these into a game. Each is run with its web addresses answered from the files the build wrote."""
        import html as H, io, shutil, subprocess, urllib.request
        from unittest import mock
        h = self.page(self.out_w, 'api.html')
        def samples(part):
            sec = re.search(rf'<section\b[^>]*id="{part}".*?</section>', h, re.S).group(0)
            return [H.unescape(x) for x in re.findall(r'<pre class="brief"><code>(.*?)</code></pre>', sec, re.S)]
        (war_js, war_py), (character_js, character_py) = samples('reading'), samples('character')
        def in_python(sample, name):
            got = {}
            def answer(url):
                with open(os.path.join(self.out_w, url[len(self.RS.PUBLIC):]), 'rb') as fh: return io.BytesIO(fh.read())
            with mock.patch.object(urllib.request, 'urlopen', answer): exec(compile(sample, 'a sample on api.html', 'exec'), got)
            return got[name]
        def in_javascript(sample, name):
            with tempfile.TemporaryDirectory(prefix='sample-') as d:
                run = os.path.join(d, 'sample.mjs')
                with open(run, 'w', encoding='utf-8') as fh:
                    fh.write("import {readFileSync} from 'node:fs';\n"
                             f"globalThis.fetch = async url => ({{json: async () => JSON.parse(readFileSync({json.dumps(self.out_w + os.sep)} + url.slice({len(self.RS.PUBLIC)}), 'utf8'))}});\n"
                             f"{sample}\nconsole.log(JSON.stringify({name}));\n")
                r = subprocess.run(['node', run], capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, r.stderr); return json.loads(r.stdout)
        def filled(sample, was, now):
            self.assertIn(was, sample, 'the sample no longer holds the place something goes'); return sample.replace(was, now)
        strengths = {w: (self.data(self.out_w, f'wars/{w}.json')['player_strength'] or {}).get('for') for w in self.shown}
        self.assertIn(None, strengths.values(), 'no war here is without numbers'); self.assertGreater(len(set(strengths.values())), 2)
        self.assertEqual({w: in_python(filled(war_py, 'WAR.json', f'{w}.json'), 'mine') for w in self.shown}, strengths)
        if not shutil.which('node'): self.skipTest('node is not on PATH')
        self.assertEqual({w: in_javascript(filled(war_js, 'WAR.json', f'{w}.json'), 'mine') for w in self.shown}, strengths)
        # 'b' is a belief the record holds nothing for yet, and KEY3 is no belief at all
        for score, second in ((0.52, 'b'), (3.0, 'a'), (-20.0, 'a')):
            put = lambda s, one, two: filled(filled(s, one[0], one[1]), two[0], two[1])
            js = put(character_js, ("['KEY1', 'for', 0.00]", f"['a', 'for', {score}]"), ("['KEY2', 'against', 0.00]", f"['{second}', 'against', {score}]"))
            py = put(character_py, ("('KEY1', 'for', 0.00)", f"('a', 'for', {score})"), ("('KEY2', 'against', 0.00)", f"('{second}', 'against', {score})"))
            got = in_javascript(js, 'character'); self.assertEqual(got, in_python(py, 'character'))
            self.assertEqual((got['strength'], got['recovery']), (W.strength(score, 1.75)['for'], None))

    def test_a_wars_numbers_are_the_same_in_its_file_as_on_its_page(self):
        sf = self.RS.sf
        for war in self.shown:
            j, got = self.data(self.out_w, f'wars/{war}.json'), self.numbers(self.out_w, f'w/{war}.html')
            self.assertEqual(got['Score at the start'], sf(j['score_at_start']), war)
            if j['score'] is None:
                self.assertEqual((j['change'], j['player_strength'], j['state']), (None, None, W.ENDED)); continue
            second = 'Score at the end' if j['state'] == W.ENDED else 'Score'
            self.assertEqual((got[second], got['Change']), (sf(j['score']), sf(j['change'])), war)
            self.assertEqual(got['Player strength'], f'{j["player_strength"]["for"]:,} for and {j["player_strength"]["against"]:,} against', war)
            self.assertEqual(j['change'], round(j['score'] - j['score_at_start'], 2), war)
            self.assertEqual(W.strength(j['score_at_start'], j['score']), dict(j['player_strength'], change=j['change']),
                             'a game that applies the rule to the two Scores in the file gets the strength in the file')
        j = self.data(self.out_w, 'wars/13.json')
        self.assertEqual((j['state'], j['started'], j['ends'], j['started_by'], j['score']), (W.ENDED, '2020-03-03', '2020-06-30', 'ann', 1.47))
        j = self.data(self.out_w, 'wars/14.json')
        self.assertEqual((j['state'], j['ends'], j['started_by'], j['belief']['kind'], j['belief']['key']), (W.RUNNING, None, None, 'claim', 'r1'))
        self.assertEqual(self.data(self.out_w, 'wars/19.json')['state'], W.RUNNING)

    def test_every_belief_is_in_the_files_with_the_score_its_page_leads_with(self):
        got = {x['key']: x for x in self.data(self.out_w, 'beliefs.json')['beliefs']}
        self.assertEqual(set(got), {self.cw.key[b] for b in self.cw.beliefs})
        for b in self.cw.beliefs:
            key = self.cw.key[b]; x = got[key]
            self.assertEqual(x['score'], MK.shown(self.RS.score_value(self.cw, b)), key)
            with open(os.path.join(self.out_w, 'p', f'{key}.json'), encoding='utf-8') as fh: page = json.load(fh)
            self.assertEqual(x['score'], page['score']['shown'], 'the Score in the list is the Score in the page\'s own file')
            self.assertAlmostEqual(page['score']['shown'], page['score']['value'], delta=0.005000001)
            self.assertEqual((x['statement'], x['complete']), (self.cw.standalone(b), bool(self.cw.complete(b))))
            self.assertIn(self.RS.sf(x['score']), self.page(self.out_w, f'p/{key}.html'))
            q = parse_qs(urlparse(x['start_a_war']).query)
            self.assertEqual((q['template'], q['page']), (['war.yml'], [key]))
        self.assertEqual(self.data(self.out_w, 'beliefs.json'), self.data(self.out_n, 'beliefs.json'), 'a war changes nothing in the list of beliefs')

    def test_every_address_a_file_gives_is_a_file_of_the_site(self):
        def addresses(v):
            if isinstance(v, dict):
                for x in v.values(): yield from addresses(x)
            elif isinstance(v, list):
                for x in v: yield from addresses(x)
            elif isinstance(v, str) and v.startswith('http'): yield v
        seen = 0
        for name in [f for f in self.files(self.out_w) if f.startswith(API.DIR)]:
            with open(os.path.join(self.out_w, name), encoding='utf-8') as fh: j = json.load(fh)
            for a in addresses(j):
                if a.startswith(self.RS.NEW_ISSUE): continue
                self.assertTrue(a.startswith(self.RS.PUBLIC), f'{name} gives an address off the site: {a}')
                rel = a[len(self.RS.PUBLIC):]
                if '{' in rel:
                    self.assertIn(rel, ('p/{key}.json', API.DIR + 'wars/{war}.json'), name); continue
                self.assertTrue(rel == '' or os.path.exists(os.path.join(self.out_w, rel)), f'{name} gives {a}, which the build did not write')
                seen += 1
        self.assertGreater(seen, 40)

    def test_the_pages_of_a_war_speak_as_plainly_as_every_other_page(self):
        """The test of plain words reads a fixed list of pages built from the live tables, which hold no war. So the
        war pages, their list and the API page are held here to the same words, and to the two a reader never meets."""
        import test_render as TR
        speak = TR.TestThePagesSpeakPlainly
        pages = [f for f in self.files(self.out_w) if f.startswith('w/') or f in ('wars.html', 'api.html')]
        self.assertEqual(len(pages), len(self.shown) + 2)
        for name in pages:
            seen = speak._visible(self.page(self.out_w, name)).lower()
            for word in speak.BANNED + ('row', 'rows', 'prints', 'printed'):
                self.assertNotRegex(seen, rf'\b{word}\b', f'{name} says {word!r}')
            self.assertNotIn('\u2014', seen, f'{name} has a long dash')
        self.assertRegex(speak._visible('<p>a row of the corpus</p>').lower(), r'\brow\b')

    def test_two_builds_write_the_same_files(self):
        self.RS.build(self.with_, self.out_2)
        seen = 0
        for name in self.files(self.out_w):
            if not (name.startswith(('w/', 'api/')) or name in ('wars.html', 'api.html')): continue
            self.assertEqual(self.page(self.out_w, name), self.page(self.out_2, name), name); seen += 1
        self.assertEqual(seen, 2 * len(self.shown) + 2 + len([a for a, _ in API.ADDRESSES if '{' not in a]))

    def test_the_method_and_the_guide_state_the_rule_as_the_code_has_it(self):
        m, g = text(self.page(self.out_w, 'method.html')), text(self.page(self.out_w, self.RS.GUIDE.PAGE))
        for v in (f'Player strength of {W.BASE:,}', f'gains {W.PER_POINT} for every point', f'neither goes below {W.FLOOR}', f'start {W.A_DAY} wars a day'):
            self.assertIn(v, m)
        self.assertIn(f'Both sides start with {W.BASE:,}', g)
        self.assertIn('no score reads a war', m)


class TestAWarOutlivesItsPage(unittest.TestCase):
    """A page can be folded into the one that says the same words (content/moved.csv), and an address a game reads must go on answering.
    War 1 is over a page folded into belief a, 2 over one that is gone and named nowhere, 3 the same but over, with the Score of its last
    day written down before the page went, 4 over belief b, which is a draft, 5 over the claim r1 and 6 over an interest, which no form can start.
    7 and 8 are over the folded page and have ended, 7 before it was folded and 8 after, and 9 is over r1, which had no Score on its last day."""

    @classmethod
    def setUpClass(cls):
        import ise_tables as IT, render_site as RS
        cls.RS, src = RS, corpus(); cls.addClassCleanup(shutil.rmtree, src, True); pages, edges = IT.read_csv(src)[:2]
        # belief a is given the one part it lacks, so the build that leaves drafts out has a belief to publish
        IT.write_csv(pages + [dict(key='y1', kind='claim', text='Summer street temperature is a fair yardstick for tree planting.', parent='a')],
                     edges + [dict(page='a', section='criterion', claim='y1')], src, topics=IT.read_topics(src))
        with open(os.path.join(src, 'moved.csv'), 'w', encoding='utf-8') as fh: fh.write('key,to\nold-a,older-a\nolder-a,a\n')
        rows = []
        for n, (page, ends) in enumerate((('old-a', ''), ('gone', ''), ('gone', '2020-06-30'), ('b', ''), ('r1', ''), ('i1', ''), ('old-a', '2020-06-30'), ('old-a', '2020-07-31'), ('r1', '2020-07-31')), 1): rows = W.record(rows, n, page, f'2020-01-0{n}', ends, 1.0, 3, 'ann', n)
        W.write(src, rows); MK.write_marks(src, {('gone', '2020-06-30'): 1.47, ('old-a', '2020-06-30'): 0.6, ('old-a', '2020-07-31'): MK.GONE, ('r1', '2020-07-31'): MK.GONE}, {}); RC.write(src, {RC.war(w): [RC.Recount('a' * 40, '2020-02-01', '0' * 40, 1.0, 1.25)] for w in (1, 3)})
        cls.built = {}
        for gate in (False, True):
            out = tempfile.mkdtemp(prefix='wars-gone-'); cls.addClassCleanup(shutil.rmtree, out, True); cls.built[gate] = (out, *RS.build(src, out, gate=gate))

    def page(self, war, gate=False):
        with open(os.path.join(self.built[gate][0], 'w', f'{war}.html'), encoding='utf-8') as fh: return fh.read()

    def data(self, war, gate=False):
        with open(os.path.join(self.built[gate][0], API.DIR, 'wars', f'{war}.json'), encoding='utf-8') as fh: return json.load(fh)

    def test_each_goes_on_having_its_page_and_its_file_and_only_a_drafts_war_is_left_out_with_the_draft(self):
        for gate, wars in ((False, '123456789'), (True, '12356789')):
            out, c, broken = self.built[gate]; self.assertEqual(broken, [])
            self.assertEqual(sorted(os.listdir(os.path.join(out, 'w'))), [f'{w}.html' for w in wars])
            self.assertEqual(sorted(os.listdir(os.path.join(out, API.DIR, 'wars'))), [f'{w}.json' for w in wars])
            with open(os.path.join(out, API.DIR, 'wars.json'), encoding='utf-8') as fh: self.assertEqual(sorted(w['war'] for w in json.load(fh)['wars']), list(wars))
            with open(os.path.join(out, 'wars.html'), encoding='utf-8') as fh: self.assertEqual(sorted(re.findall(r'href="w/(\d+)\.html"', fh.read())), list(wars))

    def test_a_running_war_has_no_numbers_once_its_page_is_gone_and_names_the_page_that_says_the_same_now(self):
        said = 'which has a Score of its own, so there is nothing to compare.</p>'
        for war, title, why in (('1', '<h1><a href="../p/a.html">Cities should plant more trees.</a></h1>', f'>The page this war began on is now the one above, {said}'),
                                ('2', '<h1>gone</h1>', '>The page this war began on is gone, so there is nothing to compare.</p>'), ('6', '<h1>i1</h1>', '>The page this war began on is gone, so there is nothing to compare.</p>')):
            h = self.page(war); self.assertIn(title, h); self.assertIn(why, h); self.assertEqual(re.findall(r'<dt>(.*?)</dt>', h), ['Score at the start'], war)
            self.assertNotIn('take-part', h); self.assertNotIn('Added Since the War Began', h); self.assertIn('This war as data', h)
            j = self.data(war); self.assertEqual((j['state'], j['score_at_start'], j['score'], j['change'], j['player_strength'], j['added']), ('running', 1.0, None, None, None, []))
        self.assertEqual(self.data('1')['belief'], dict(key='old-a', statement='Cities should plant more trees.', kind='belief', page=self.RS.PUBLIC + 'p/a.html', data=self.RS.PUBLIC + 'p/a.json'))
        self.assertEqual(self.data('2')['belief'], dict(key='gone', statement=None, kind=None, page=None, data=None))
        self.assertEqual(self.data('5')['belief']['key'], 'r1'); self.assertIsNotNone(self.data('5')['score']); self.assertIn('take-part', self.page('5'))

    def test_one_that_was_over_before_its_page_went_keeps_every_number(self):
        h, j = self.page('3'), self.data('3'); self.assertNotIn('nothing to compare', h); self.assertIn('>The page this war began on is gone. The Scores here are the ones it had before.</p>', h)
        self.assertEqual(re.findall(r'<dt>(.*?)</dt><dd>(.*?)</dd>', h), [('Score at the start', '+1.00'), ('Score at the end', '+1.47'), ('Rule change', '+0.25, left out of Change'),
                                                                        ('Change', '+0.22'), ('Player strength', f'{W.BASE + 22:,} for and {W.BASE - 22:,} against')])
        self.assertEqual((j['state'], j['score'], j['change'], j['rule_changes']), ('ended', 1.47, 0.22, [{'day': '2020-02-01', 'from': 1.0, 'to': 1.25}]))

    def test_one_that_ended_says_whose_scores_it_shows_under_the_title_of_another_page(self):
        """It stood under the new page's title with the old page's Scores and no word of it, beside a link to a page with other numbers."""
        title = '<h1><a href="../p/a.html">Cities should plant more trees.</a></h1>'
        for war, score, said in (('7', 0.6, 'The page this war began on is now the one above. The Scores here are the ones it had before.'),
                                 ('8', None, 'The page this war began on is now the one above and had no Score on the last day of the war, so there is nothing to compare.')):
            h, j = self.page(war), self.data(war); self.assertIn(title, h); self.assertIn(f'<p class="facts">{said}</p>', h); self.assertNotIn('take-part', h); self.assertEqual((j['state'], j['score'], j['belief']['key']), ('ended', score, 'old-a'))
        h = self.page('9'); self.assertIn('<p class="facts">The page this war is over had no Score on the last day of the war, so there is nothing to compare.</p>', h); self.assertIn('take-part', h); self.assertNotIn('nothing to compare', self.page('5'))
        with open(os.path.join(self.built[False][0], 'wars.html'), encoding='utf-8') as fh: rows = {re.search(r'w/(\d+)\.html', r).group(1): r for r in re.findall(r'<tr><td class="rk">.*?</tr>', fh.read(), re.S)}
        self.assertEqual((len(rows), {w for w, r in rows.items() if ' · Began on a page that is now this one</div>' in r}), (9, set('178')))

    def test_the_links_of_a_wars_page_are_checked_with_every_other_pages(self):
        import render_site as RS
        real = RS.render_war; RS.render_war = lambda c, w, title: real(c, w, title).replace('</main>', '<a href="../p/never-written.html">x</a></main>')
        out = tempfile.mkdtemp(prefix='wars-gone-'); self.addCleanup(shutil.rmtree, out, True); src = corpus(); self.addCleanup(shutil.rmtree, src, True)
        try: W.write(src, W.record([], 1, 'a', '2020-01-01', '', 1.0, 3, 'ann', 1)); broken = RS.build(src, out)[1]
        finally: RS.render_war = real
        self.assertEqual(broken, [('../w/1.html', '../p/never-written.html')])


class TestWhatWasAddedWhileAWarRan(unittest.TestCase):
    """Belief a with a reason each way, a linkage page, an importance page for each reason and an interest both of those list, and then
    fifteen entries filed after a war over it began: on the belief, on its reasons, on the page behind a reason's linkage, on the one
    behind its importance, on an interest, on the interest both sides serve, on the page behind how far that interest bears on a reason,
    and four a war does not list (another belief's, a cost, a criterion, and a reason beneath the cost)."""
    WORDS = dict(n1='Trees lower the summer peak load.', n2='Shade cools only the ground it falls on.', n3='City crews already water the medians.',
                 n4='Thermometers under trees read four degrees lower.', n5='What a tree costs does not say whether to plant it.',
                 n6='Paved parks flood in heavy rain.', n7='Street heat kills people every summer.', n8='The upkeep is paid for by lower cooling bills.',
                 n9='Residents ask for cooler streets at every council meeting.', c9='The hottest block on the July map.', k9='Each tree costs the city two hundred dollars.',
                 k8='The city pays two hundred dollars a tree.', m1='Voters ask every candidate about the street trees.',
                 m2='The budget hearing drew no one who spoke of shade.', m3='The city charter names street comfort as a duty.')
    FILED = [('a', 'argument', 'agree', 'n1', 'added_by: ann | added: 2026-01-05'), ('r1', 'argument', 'disagree', 'n2', 'added_by: bob | added: 2026-01-06'),
             ('r2', 'argument', 'disagree', 'n3', ''), ('r1', 'evidence', 'agree', 'n4', 'added_by: ann | added: 2026-01-07'),
             ('lk', 'argument', 'disagree', 'n5', 'added_by: cat | added: 2026-01-08'), ('b', 'argument', 'disagree', 'n6', 'added_by: bob | added: 2026-01-08'),
             ('im', 'interest_listing', '', 'i1', 'added_by: ann | added: 2026-01-09'), ('i1', 'argument', 'agree', 'n9', 'added_by: ann | added: 2026-01-09'),
             ('a', 'cba', 'disagree', 'k9', ''), ('a', 'criterion', '', 'c9', ''), ('k9', 'argument', 'agree', 'k8', ''),
             ('a', 'prediction', 'disagree', 'n7', 'added_by: bob | added: 2026-02-01'), ('n1', 'argument', 'disagree', 'n8', 'added_by: bob | added: 2026-02-02'),
             ('i2', 'argument', 'agree', 'm1', 'added_by: cat | added: 2026-02-02'), ('br', 'argument', 'disagree', 'm2', 'added_by: bob | added: 2026-02-02')]
    FOR = {('a', 'n1', 'reason'), ('r2', 'n3', 'reason'), ('r1', 'n4', 'finding'), ('lk', 'n5', 'reason'), ('im', 'i1', 'interest'), ('i1', 'n9', 'reason')}
    AGAINST = {('r1', 'n2', 'reason'), ('a', 'n7', 'prediction'), ('n1', 'n8', 'reason'), ('br', 'm2', 'reason')}
    BOTH = {('i2', 'm1', 'reason')}

    @classmethod
    def setUpClass(cls):
        import history as HISTORY, render_site as RS
        cls.RS, cls.H = RS, HISTORY
        cls.d = corpus()
        pages, edges = RS.IT.read_csv(cls.d)[:2]
        pages += [dict(key='lk', kind='linkage', parent='a', x='r2', y='a', type='Argument', direction='Weakens'),
                  dict(key='im', kind='importance', parent='a', x='r1', y='a', rowkind='reason'),
                  dict(key='ix', kind='importance', parent='a', x='r2', y='a', rowkind='reason'),
                  dict(key='br', kind='linkage', parent='im', x='i2', y='r1', type='Interest', direction='Strengthens'),
                  dict(key='i2', kind='interest', parent='a', text='Residents want streets they can walk in the summer.', x='i2')]
        pages += [dict(key=k, kind='claim', text=t, parent='a', **(dict(etype='rct', erq='2', erp='100') if k in ('n4', 'm2', 'm3') else {})) for k, t in cls.WORDS.items()]
        for e in edges:
            if (e['page'], e.get('claim')) == ('a', 'r1'): e['imp'] = 'im'
            if (e['page'], e.get('claim')) == ('a', 'r2'): e.update(link='lk', imp='ix')
        edges += [dict(page='im', section='interest_listing', side='', claim='i2', bearing='br'), dict(page='ix', section='interest_listing', side='', claim='i2'),
                  dict(page='i2', section='argument', side='agree', claim='m3')]
        cls.began = len(edges)
        edges += [dict(page=p, section=s, side=side, claim=k, extra=x) for p, s, side, k, x in cls.FILED]
        RS.IT.write_csv(pages, edges, cls.d, topics=[dict(key='t', name='Cities')])
        n = cls.began
        # 21 runs on; 22 ended on January 7; 23 ended on January 8, which the record has not reached; 24 began after everything was filed
        rows = W.record([], 21, 'a', '2026-01-04', '', 1.0, n, 'ann', 21)
        rows = W.record(rows, 22, 'a', '2026-01-04', '2026-01-07', 1.0, n, 'ann', 22)
        rows = W.record(rows, 23, 'a', '2026-01-04', '2026-01-08', 1.0, n, 'bob', 23)
        rows = W.record(rows, 24, 'a', '2026-02-03', '', 1.0, len(edges), 'ann', 24)
        rows = W.record(rows, 25, 'r1', '2026-01-04', '', 1.0, n, 'bob', 25)
        rows = W.record(rows, 26, 'a', '2026-01-04', '', 1.0, None, 'ann', 26)
        W.write(cls.d, rows)
        MK.write_marks(cls.d, {('a', '2026-01-07'): 1.5, ('a', '2026-01-08'): 1.6}, {('a', '2026-01-07'): '2026-01-08', ('a', '2026-01-08'): '2026-01-09'})
        HISTORY.write(cls.d, [], [('2026-01-04', '0' * 40, n), ('2026-01-07', '1' * 40, n + 3)])
        cls.out = tempfile.mkdtemp(prefix='wars-added-')
        cls.c, cls.broken = RS.build(cls.d, cls.out)

    @classmethod
    def tearDownClass(cls):
        for d in ('d', 'out'): shutil.rmtree(getattr(cls, d, ''), ignore_errors=True)

    def page(self, war):
        with open(os.path.join(self.out, 'w', f'{war}.html'), encoding='utf-8') as fh: return fh.read()

    def data(self, war):
        with open(os.path.join(self.out, API.DIR, 'wars', f'{war}.json'), encoding='utf-8') as fh: return json.load(fh)

    def listed(self, war, side):
        return {(x['listed_on'], x['key'], x['kind']) for x in self.data(war)['added'] if x['side'] == side}

    def test_each_entry_stands_on_the_side_of_the_war_it_was_filed_for(self):
        self.assertEqual(self.broken, [])
        self.assertEqual(self.listed(21, 'for'), self.FOR)
        self.assertEqual(self.listed(21, 'against'), self.AGAINST)
        self.assertEqual(self.listed(21, 'both'), self.BOTH, 'an interest that a reason for and a reason against both serve pushes both ways')
        # the same entries, over the reason they were filed beneath: only what is beneath that reason is the war's
        self.assertEqual(self.listed(25, 'for'), {('r1', 'n4', 'finding')})
        self.assertEqual(self.listed(25, 'against'), {('r1', 'n2', 'reason')})

    def test_the_sides_are_the_way_each_entry_moves_the_score(self):
        """The side a war gives an entry is worked out from the sides on the way up. Taking the entry off the tables and
        reading the belief's Score again says the same without asking how, for every entry on one side that moves it at all."""
        RS = self.RS
        pages, edges = RS.IT.read_csv(self.d)[:2]
        full, moved = RS.score_value(self.c, self.c.tabs['a']), []
        for x in self.data(21)['added']:
            at = next(i for i, e in enumerate(edges) if i >= self.began and (e['page'], e.get('claim')) == (x['listed_on'], x['key']))
            d = tempfile.mkdtemp(prefix='wars-less-'); self.addCleanup(shutil.rmtree, d, ignore_errors=True)
            RS.IT.write_csv(pages, edges[:at] + edges[at + 1:], d, topics=[dict(key='t', name='Cities')])
            c = RS.Corpus(d, 'less'); gone = full - RS.score_value(c, c.tabs['a'])
            if abs(gone) < 1e-9 or x['side'] == 'both': continue
            self.assertEqual('for' if gone > 0 else 'against', x['side'], (x['listed_on'], x['key'], gone)); moved.append(x['key'])
        self.assertGreaterEqual(len(moved), 7); self.assertIn('m2', moved, 'an objection to how far an interest bears on a reason moved nothing here, so its side was not checked')

    def test_what_was_filed_on_the_belief_itself_comes_first_and_the_heaviest_first_at_each_step(self):
        got = {s: [(x['listed_on'], x['key'], x['total_score']) for x in self.data(21)['added'] if x['side'] == s] for s in ('for', 'against')}
        steps = {'a': 0, 'r1': 1, 'r2': 1, 'lk': 1, 'im': 1, 'n1': 1, 'i1': 2, 'i2': 2, 'br': 2}
        for side, rows in got.items():
            self.assertEqual([steps[on] for on, _, _ in rows], sorted(steps[on] for on, _, _ in rows), side)
            for step in set(steps[on] for on, _, _ in rows):
                at = [v for on, _, v in rows if steps[on] == step and v is not None]
                self.assertEqual(at, sorted(at, reverse=True), (side, step))
        self.assertEqual([k for _, k, _ in got['for']][:2], ['n1', 'n4'], 'a lighter reason on the belief comes before a heavier finding beneath it')
        self.assertGreater(got['for'][1][2], got['for'][0][2])

    def test_the_page_lists_what_its_file_does_with_the_number_each_page_shows(self):
        import html as HT
        h = re.search(r'<section\b[^>]*id="added".*?</section>', self.page(21), re.S).group(0)
        left, right = re.search(r'<div class="side agree">(.*?)</div><div class="side disagree">(.*)</div></div>', h, re.S).groups()
        seen = 0
        for side, part in (('for', left), ('against', right)):
            rows = re.findall(r'<tr\b[^>]*><td class="rk"[^>]*>\d+</td><td class="t"[^>]*>(.*?)</td><td class="sc"[^>]*>(.*?)</td></tr>', part, re.S)
            want = [x for x in self.data(21)['added'] if x['side'] in (side, 'both')]
            self.assertEqual(len(rows), len(want), side)
            for (cell, total), x in zip(rows, want):
                self.assertIn(f'<a href="../p/{x["key"]}.html">{HT.escape(x["statement"])}</a>', cell)
                v = x['total_score']
                # a page that counts a reason once it is argued signs the number itself, and an interest listed for its importance has none
                self.assertEqual(total, '' if v is None else f'{v:+.2f}' if x['listed_on'] in ('i1', 'i2', 'br') else f'{v:.2f}', x['key'])
                self.assertEqual(f'<a href="../p/{x["listed_on"]}.html">' in cell, x['listed_on'] != 'a', x['key'])
                self.assertEqual(re.findall(r'href="\.\./u/([^"]+)\.html"', cell), [x['added_by']] if x['added_by'] else [], x['key'])
                self.assertIn(x['added'] or '', cell)
                seen += 1
        self.assertEqual(seen, len(self.FOR) + len(self.AGAINST) + 2 * len(self.BOTH))
        # the number is the one at the end of the entry's line on the page it is listed on
        n1 = next(x for x in self.data(21)['added'] if x['key'] == 'n1')
        with open(os.path.join(self.out, 'p', 'a.json'), encoding='utf-8') as fh: entries = {e['page']: e for e in json.load(fh)['entries']}
        self.assertEqual(f'{n1["total_score"]:.2f}', f'{entries["n1"]["total_score"]:.2f}')
        self.assertGreater(n1['total_score'], 0)

    def test_a_war_that_is_over_lists_nothing_filed_after_its_last_day(self):
        # the record says how many entries there were when January 7 ended: the first three and no more
        self.assertEqual({k for x in ('for', 'against') for _, k, _ in self.listed(22, x)}, {'n1', 'n2', 'n3'})
        # it has not reached January 8, so there the day each entry carries decides, and one that carries none is listed
        self.assertEqual({k for x in ('for', 'against') for _, k, _ in self.listed(23, x)}, {'n1', 'n2', 'n3', 'n4', 'n5'})
        self.assertEqual(self.H.entries_at(self.c.history_days, '2026-01-06'), self.began)
        self.assertIsNone(self.H.entries_at(self.c.history_days, '2026-01-08'))
        self.assertIsNone(self.H.entries_at(self.c.history_days, '2026-01-01'))

    def test_a_long_war_lists_the_heaviest_on_its_page_and_every_one_in_its_file(self):
        """A belief can have hundreds of entries filed beneath it in a week, and a page that held them all would grow with the site."""
        from unittest import mock
        RS = self.RS
        w = next(w for w in RS.wars_of(self.c) if w['war'] == '21')
        with mock.patch.object(RS, 'WAR_ADDED', 5), mock.patch.object(RS, 'added_since', lambda c, w, real=RS.added_since: [x for x in real(c, w) for _ in range(3)]):
            h = RS.collapse_tables(RS.blurbs_below(RS.ths(RS.render_war(self.c, w, 'title'))), n=2)
        for side, n in (('agree', len(self.FOR | self.BOTH)), ('disagree', len(self.AGAINST | self.BOTH))):
            part = re.search(rf'<div class="side {side}">.*?</table>.*?</label>', h, re.S).group(0)
            self.assertEqual(len(re.findall(r'<td class="rk"', part)), 5)
            self.assertIn(f'Top 2 of {3 * n} shown. Show 5<', part)
        rest = '<p class="more"><a href="../api/v1/wars/21.json">All of them in this war as data &rarr;</a></p>'
        self.assertIn(rest, h); self.assertNotIn(rest, self.page(21), 'nothing is left out of this one')
        self.assertIn('Top 5 of 7 shown. Show all<', self.page(21))

    def test_a_war_with_nothing_added_shows_no_such_part(self):
        for war in (24, 26):
            self.assertEqual(self.data(war)['added'], [], war)
            self.assertNotIn('id="added"', self.page(war)); self.assertNotIn('Added Since', self.page(war))

    def test_the_api_page_names_everything_an_entry_holds(self):
        said = dict(API.ITS_OWN_FILE)['added']
        for x in self.data(21)['added']:
            self.assertEqual(set(x), {'key', 'statement', 'kind', 'side', 'listed_on', 'total_score', 'added_by', 'added'})
        for k in x: self.assertIn(k, said)
        with open(os.path.join(self.out, API.DIR, 'wars.json'), encoding='utf-8') as fh:
            for w in json.load(fh)['wars']: self.assertNotIn('added', w)


class TestAWarLooksUnderEveryPageItsScoreRestsOn(unittest.TestCase):
    """What a war lists as added is what was filed on the pages its Score is worked out from. The scorer walks those pages itself
    (Model._reads), so a new way for one page to rest on another cannot be left out of a war without this failing. One had been: the
    page that argues how far an interest bears on a reason."""

    def test_on_every_belief_the_pages_are_the_scorers_own(self):
        import collections, render_site as RS
        c, seen = RS.Corpus(os.path.join(HERE, 'content'), 'live'), set()
        for b in c.beliefs:
            # a belief's own premises can hold down its truth, which its own Score does not read
            own = collections.Counter(c.model._reads(b)) - collections.Counter(
                e['claim_id'] for e in c.model.rows(b, 'component') if str(e.get('attrs', {}).get('lb', '')).upper() == 'Y')
            want, todo = {b}, list(own)
            while todo:
                p = todo.pop()
                if p in want: continue
                # a Score also reads what a linkage needs to be true, which no truth score does (tally.held), and from the day they
                # count the reasons on an importance page (tally.FROM_THE_DAY)
                want.add(p); todo += list(c.model._reads(p)) + [q for h in c.helping(p) for q in (h.get('id'), h.get('link')) if RS.is_page(q)]
                if c.kind(p) == 'importance' and c.from_the_day(p):
                    todo += [d[x] for side in c.specs[p]['args'].values() for d in side for x in ('id', 'link', 'imp', 'uniq') if RS.is_page(d.get(x))]
            got = RS.rests_on(c, c.key[b])
            self.assertEqual({c.tabs[k] for k in got}, want, c.key[b])
            seen |= {e['section'] for k in got for _, e, *_ in RS.read_by_a_score(c).get(k, ())}
        self.assertEqual(seen, {'argument', 'evidence', 'prediction', 'interest_listing', 'component', 'assumption'})

    def test_a_premise_a_reason_cannot_stand_without_is_looked_under_and_not_listed(self):
        import render_site as RS
        d = corpus(); self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        pages, edges = RS.IT.read_csv(d)[:2]; n = len(edges)
        pages += [dict(key=k, kind='claim', text=f'Claim {k} stands by itself.', parent='a') for k in ('pr', 'ob', 'own', 'under')]
        edges += [dict(page='r1', section='component', side='', claim='pr', extra='lb: Y'), dict(page='pr', section='argument', side='disagree', claim='ob'),
                  dict(page='a', section='component', side='', claim='own', extra='lb: Y'), dict(page='own', section='argument', side='agree', claim='under')]
        RS.IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Cities')])
        c = RS.Corpus(d, 'premise'); got = RS.rests_on(c, 'a')
        self.assertEqual(got['pr'], (2, {1})); self.assertNotIn('own', got, "a belief's own premise moves its truth and not its Score")
        war = dict(page='a', entries=n, state=W.RUNNING, ends='')
        self.assertEqual([(c.key[x['on']], x['side']) for x in RS.added_since(c, war)], [('pr', 'against')])

    def test_what_is_filed_on_a_helping_argument_is_listed_for_the_side_it_helps(self):
        """An objection to what a reason to agree needs is against the belief, and a reason that it is not needed is for it."""
        import render_site as RS
        d = corpus(); self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        pages, edges = RS.IT.read_csv(d)[:2]; before = RS.Corpus(d, 'before')
        reason = next(e for e in edges if e['page'] == 'a' and e['section'] == 'argument' and e['side'] == 'agree' and e.get('claim'))
        self.assertFalse(reason.get('link'))
        claim = lambda k: dict(key=k, kind='claim', text=f'Claim {k} stands by itself.', parent='a')
        link = lambda k, x, y: dict(key=k, kind='linkage', parent='a', x=x, y=y, type='Argument', direction='Supports')
        reason['link'] = 'ln'
        pages += [claim('hp'), claim('ob'), claim('un'), link('ln', reason['claim'], 'a'), link('lh', 'hp', 'ln')]
        edges += [dict(page='ln', section='assumption', side='agree', claim='hp', link='lh')]
        n = len(edges)
        edges += [dict(page='hp', section='argument', side='disagree', claim='ob')]
        def read():
            RS.IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Cities')])
            c = RS.Corpus(d, 'helping'); war = dict(page='a', entries=n, state=W.RUNNING, ends='')
            return c.score(c.tabs['a']), sorted((c.key[x['on']], x['side']) for x in RS.added_since(c, war))
        start = before.score(before.tabs['a'])
        held, listed = read()
        self.assertLess(held, start); self.assertEqual(listed, [('hp', 'against')])
        edges += [dict(page='lh', section='argument', side='disagree', claim='un')]
        loosened, listed = read()
        self.assertGreater(loosened, held); self.assertEqual(listed, [('hp', 'against'), ('lh', 'for')])


if __name__ == '__main__':
    unittest.main()
