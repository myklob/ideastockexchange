"""Tests for next_rule.py: the change to how Scores are counted that is proposed for next month, tried beside the rule in force.

The builds here run on a proposal made up for the test, so that what they check does not change with what is proposed."""
import ast, datetime, glob, os, re, shutil, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import claim_types as CT
import ise_tables as IT
import market as M
import next_rule as N
import tally
from test_views import corpus, text
from test_market import built_on

HERE = os.path.dirname(os.path.abspath(__file__))
# importance counts twice over in every kind of question: a number already in the code, changed
MADE_UP = dict(month='2027-02', module='tally', name='BY_KIND', value={k['id']: {'importance': 2.0} for k in CT.KINDS},
               says='Importance counts twice over in every kind of question.', argued='a')


class TestTheMonth(unittest.TestCase):
    def test_a_proposal_is_shown_from_the_fifteenth_of_the_month_before(self):
        for day, shown in (('2027-01-01', False), ('2027-01-14', False), ('2027-01-15', True), ('2027-01-31', True), ('2027-02-01', False), ('2026-12-20', False)):
            self.assertEqual(bool(N.shown(day, [MADE_UP])), shown, day)
        self.assertEqual(N.shown(datetime.date(2027, 1, 20), []), [])
        self.assertEqual(N.month_after('2026-12-28'), '2027-01')

    def test_it_is_not_changed_after_the_twenty_fifth(self):
        self.assertEqual([N.locked(f'2027-01-{d}') for d in (15, 25, 26, 31)], [False, False, True, True])
        self.assertLess(M.LAST_BET, N.LOCK); self.assertEqual(N.BETA, M.LAST_BET, 'the proposal goes up the day bets close')

    def test_nothing_is_proposed_that_cannot_be_tried(self):
        self.assertIsNone(N.fault(MADE_UP))
        for bad in (dict(MADE_UP, month='February'), dict(MADE_UP, module='no_such_module'), dict(MADE_UP, name='NO_SUCH_NUMBER'),
                    dict(MADE_UP, says='It does one thing. And then another.'), {k: v for k, v in MADE_UP.items() if k != 'argued'}):
            self.assertIsInstance(N.fault(bad), str, str(bad)[:60])
        problems = [N.fault(p) for p in N.PROPOSED]
        self.assertEqual(problems, [None] * len(N.PROPOSED))
        pages = {p['key'] for p in IT.read_csv(os.path.join(HERE, 'content'))[0]}
        for p in N.PROPOSED: self.assertIn(p['argued'], pages, 'a proposal names a page where it is argued, and there is none')

    def test_a_trial_puts_every_number_back(self):
        before = tally.BY_KIND
        with N.trial([MADE_UP]): self.assertEqual(tally.BY_KIND, MADE_UP['value'])
        self.assertIs(tally.BY_KIND, before)
        with self.assertRaises(RuntimeError):
            with N.trial([MADE_UP]): raise RuntimeError('a build that fails inside a trial')
        self.assertIs(tally.BY_KIND, before, 'a build that failed left the proposed number in force')

    def test_no_scorer_imports_it(self):
        users = set()
        for f in glob.glob(os.path.join(HERE, '*.py')):
            if os.path.basename(f).startswith('test_'): continue
            with open(f, encoding='utf-8') as fh: tree = ast.parse(fh.read())
            names = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
            if 'next_rule' in names: users.add(os.path.basename(f))
        self.assertEqual(users, {'render_site.py', 'method.py'})


class TestAScoreUnderTheProposal(unittest.TestCase):
    """Three builds of one small site: on the 20th with the made-up proposal, on the 10th with it, and on the 20th with none."""

    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.RS, cls.d = RS, corpus()
        cls.outs = [tempfile.mkdtemp(prefix=f'next-{x}-') for x in 'abc']
        with mock.patch.object(N, 'PROPOSED', [MADE_UP]):
            cls.late, _ = built_on('2027-01-20', cls.d, cls.outs[0])
            cls.early, _ = built_on('2027-01-10', cls.d, cls.outs[1])
        with mock.patch.object(N, 'PROPOSED', []): cls.none, _ = built_on('2027-01-20', cls.d, cls.outs[2])

    @classmethod
    def tearDownClass(cls):
        for d in [cls.d] + cls.outs: shutil.rmtree(d, ignore_errors=True)

    def line(self, out, key='a'):
        with open(os.path.join(out, 'p', key + '.html'), encoding='utf-8') as fh: t = re.sub(r'\s+', ' ', text(fh.read()))
        i = t.find('Bets on this Score'); return t[i:t.find('The rules', i)]

    def test_from_the_fifteenth_a_page_shows_what_its_score_would_be(self):
        RS, c = self.RS, self.late
        beta, now = RS.beta_scores(c)['a'], M.shown(RS.score_value(c, c.tabs['a']))
        self.assertNotEqual(beta, now, 'the made-up proposal moves nothing, so this shows nothing')
        self.assertIn(f'Under the rule proposed for February this Score would be {RS.sf(beta)}', self.line(self.outs[0]))
        with N.trial([MADE_UP]): tried = RS.Corpus(self.d, 'x'); want = M.shown(RS.score_value(tried, tried.tabs['a']))
        self.assertEqual(beta, want)
        with open(os.path.join(self.outs[0], 'method.html'), encoding='utf-8') as fh: self.assertIn('Proposed for February 2027: Importance counts twice over in every kind of question.', text(fh.read()))

    def test_the_proposal_moves_no_number_a_page_has(self):
        for pid in self.late.specs:
            self.assertEqual(self.late.truth(pid), self.none.truth(pid))
            if self.late.kind(pid) in ('belief', 'claim'): self.assertEqual(self.late.score(pid), self.none.score(pid), 'a proposal for next month changed this month\'s Score')
        self.assertEqual(tally.BY_KIND, {}, 'the proposal was left in force after the build')

    def test_before_the_fifteenth_and_with_nothing_proposed_a_page_shows_none(self):
        for c, out in ((self.early, self.outs[1]), (self.none, self.outs[2])):
            self.assertEqual(self.RS.beta_scores(c), {}); self.assertNotIn('Under the rule proposed', self.line(out))


if __name__ == '__main__':
    unittest.main()
