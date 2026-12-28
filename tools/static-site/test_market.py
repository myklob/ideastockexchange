"""Tests for market.py, the stake form in intake.py, and the investing and betting pages.

The one rule that matters is the firewall: scores go to the market and nothing comes back. Everything else here
is arithmetic a reader could do on the back of an envelope, and the tests do it that way: a handful of stakes,
worked out by hand, held against what the ledger adds up and what the pages print.
"""
import json, os, re, shutil, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ise_tables as IT
import market as M
import intake as K
from test_views import corpus, text
from test_intake import Runner, event, small_corpus

HERE = os.path.dirname(os.path.abspath(__file__))
SENT = '2026-09-09'
STAKE = '### Page\n\n{page}\n\n### Kind\n\n{kind}\n\n### Side\n\n{side}\n\n### Amount\n\n{amount}'


def stake(page='a', kind='invest', side='for', amount='100', **kw):
    kw.setdefault('title', f'Invest for: {page}')
    ev = event(STAKE.format(page=page, kind=kind, side=side, amount=amount), 'stake', **kw)
    ev['issue']['created_at'] = SENT + 'T10:00:00Z'        # a bet on a Score is taken from the 1st to the 15th
    return ev


def row(key, login, kind, side, amount, price=None, issue=1):
    return dict(key=key, login=login, kind=kind, side=side, amount=float(amount), price=price, issue=str(issue), date='2026-10-01')


def srow(key, login, side, amount, issue, due='2027-01-31', line=2.16, rows=100, date='2026-12-05'):
    """A bet on a Score, as the ledger reads one back: its pool's day, the Score the pool opened at, and how many
    entries the tables held when it opened."""
    return dict(key=key, login=login, kind=M.ON_SCORE, side=side, amount=float(amount), price=None, issue=str(issue), date=date,
                due=due, line=line, rows=rows)


class TestThePriceIsTheScore(unittest.TestCase):

    def test_a_share_for_and_a_share_against_always_cost_one_dollar_together(self):
        for t in (0.05, 0.37, 0.5, 0.62, 0.95):
            self.assertAlmostEqual(M.price(t, 'agree'), t)
            self.assertAlmostEqual(M.price(t, 'agree') + M.price(t, 'disagree'), 1.0)

    def test_a_holding_is_worth_its_shares_at_todays_price(self):
        # 100 bought for at 0.50 is 200 shares; at 0.62 they are worth 124. 50 against at 0.50 is 100 shares, worth 38.
        b = M.Book([row('a', 'u1', 'invest', 'agree', 100, 0.5, 1), row('a', 'u2', 'invest', 'disagree', 50, 0.5, 2)], lambda k: 0.62)
        x = b.invested('a')
        self.assertEqual((x['agree'], x['disagree'], x['people']), (100.0, 50.0, 2))
        self.assertAlmostEqual(x['worth_agree'], 124.0); self.assertAlmostEqual(x['worth_disagree'], 38.0)
        self.assertAlmostEqual(b.accounts['u1']['net'], M.START + 24.0)
        self.assertAlmostEqual(b.accounts['u2']['net'], M.START - 12.0)
        self.assertAlmostEqual(b.cash('u1'), M.START - 100.0)

    def test_buying_both_sides_gains_nothing_wherever_the_score_goes(self):
        for now in (0.1, 0.5, 0.9):
            b = M.Book([row('a', 'u', 'invest', 'agree', 60, 0.6, 1), row('a', 'u', 'invest', 'disagree', 40, 0.4, 2)], lambda k: now)
            self.assertAlmostEqual(b.accounts['u']['holdings_worth'], 100.0)

    def test_money_does_not_move_the_price(self):
        """The price is a function of the score and of nothing in the ledger."""
        self.assertEqual(M.price.__code__.co_varnames[:M.price.__code__.co_argcount], ('truth', 'side'))

    def test_a_holding_on_a_page_that_is_gone_is_kept_at_what_was_paid(self):
        b = M.Book([row('gone', 'u', 'invest', 'agree', 80, 0.4)], lambda k: None)
        self.assertAlmostEqual(b.invested('gone')['worth_agree'], 80.0)
        self.assertAlmostEqual(b.accounts['u']['net'], M.START)

    def test_an_account_that_never_staked_has_everything_it_started_with(self):
        self.assertEqual(M.Book([], lambda k: 0.5).cash('nobody'), M.START)


class TestSharesCanBeSoldBack(unittest.TestCase):
    """100 play dollars buys 200 shares at 0.50. The score moves to 0.62, so they are worth 124."""
    BUY = row('a', 'u', 'invest', 'agree', 100, 0.5, 1)

    def test_selling_everything_returns_the_days_worth_and_closes_the_holding(self):
        b = M.Book([self.BUY, row('a', 'u', 'sell', 'agree', 124, 0.62, 2)], lambda k: 0.62)
        a = b.accounts['u']
        self.assertAlmostEqual(a['realized'], 24.0); self.assertAlmostEqual(a['cash'], M.START + 24.0); self.assertAlmostEqual(a['net'], M.START + 24.0)
        self.assertEqual(b.invested('a')['people'], 0, 'a holding sold in full is still counted as held')
        self.assertEqual(b.held('u', 'a', 'agree'), dict(shares=0.0, cost=0.0))

    def test_selling_part_takes_the_same_part_of_what_the_holding_cost(self):
        b = M.Book([self.BUY, row('a', 'u', 'sell', 'agree', 62, 0.62, 2)], lambda k: 0.62)
        a = b.accounts['u']
        self.assertAlmostEqual(a['realized'], 12.0, msg='half the shares cost 50 and sold for 62')
        self.assertAlmostEqual(a['cash'], M.START - 100 + 62)
        x = b.invested('a')
        self.assertAlmostEqual(x['agree'], 50.0); self.assertAlmostEqual(x['worth_agree'], 62.0)
        self.assertAlmostEqual(b.held('u', 'a', 'agree')['shares'], 100.0)
        self.assertAlmostEqual(a['net'], M.START + 24.0, msg='selling at today\'s price changes what an account holds, not what it is worth')

    def test_a_sale_never_pays_for_more_than_is_held(self):
        b = M.Book([self.BUY, row('a', 'u', 'sell', 'agree', 5000, 0.62, 2)], lambda k: 0.62)
        self.assertAlmostEqual(b.accounts['u']['sold'], 124.0)
        nothing = M.Book([row('a', 'u', 'sell', 'agree', 5000, 0.62, 2)], lambda k: 0.62)
        self.assertAlmostEqual(nothing.cash('u'), M.START, msg='a sale of shares nobody bought paid out')

    def test_a_sale_sells_only_what_was_bought_before_it_whatever_order_the_rows_are_in(self):
        early_sale = [row('a', 'u', 'sell', 'agree', 124, 0.62, 1), row('a', 'u', 'invest', 'agree', 100, 0.5, 2)]
        b = M.Book(early_sale, lambda k: 0.62)
        self.assertAlmostEqual(b.accounts['u']['sold'], 0.0)
        self.assertAlmostEqual(b.held('u', 'a', 'agree')['shares'], 200.0)
        shuffled = M.Book([row('a', 'u', 'sell', 'agree', 124, 0.62, 2), self.BUY], lambda k: 0.62)
        self.assertAlmostEqual(shuffled.accounts['u']['sold'], 124.0, msg='the ledger is read in the order the issues were opened, not the order of its rows')

    def test_a_sale_of_all_leaves_no_fraction_of_a_cent_behind(self):
        buy = row('a', 'u', 'invest', 'agree', 100, 0.3, 1)                 # 333.33 shares
        b = M.Book([buy, row('a', 'u', 'sell', 'agree', round(100 / 0.3 * 0.41, 2), 0.41, 2)], lambda k: 0.41)
        self.assertEqual(b.invested('a')['people'], 0)
        self.assertEqual(b.accounts['u']['holdings_cost'], 0.0)

    def test_the_two_sides_of_a_page_are_two_holdings(self):
        rows = [self.BUY, row('a', 'u', 'invest', 'disagree', 50, 0.5, 2), row('a', 'u', 'sell', 'disagree', 38, 0.38, 3)]
        b = M.Book(rows, lambda k: 0.62)
        self.assertAlmostEqual(b.held('u', 'a', 'agree')['shares'], 200.0)
        self.assertEqual(b.held('u', 'a', 'disagree')['shares'], 0.0)
        self.assertAlmostEqual(b.accounts['u']['realized'], -12.0)


class TestABetIsAPool(unittest.TestCase):
    ROWS = [row('p', 'u1', 'bet', 'agree', 30, None, 1), row('p', 'u2', 'bet', 'disagree', 60, None, 2), row('p', 'u3', 'bet', 'agree', 10, None, 3)]

    def test_an_open_pool_holds_the_stakes_and_says_what_the_money_says(self):
        b = M.Book(self.ROWS, lambda k: 0.5)
        p = b.pool('p')
        self.assertEqual((p['agree'], p['disagree'], p['total'], p['people'], p['settled']), (40.0, 60.0, 100.0, 3, None))
        self.assertAlmostEqual(p['share'], 0.4)
        self.assertAlmostEqual(b.cash('u1'), M.START - 30); self.assertAlmostEqual(b.accounts['u1']['net'], M.START)
        self.assertAlmostEqual(M.payout_per_dollar(p, 'agree'), 2.5)

    def test_the_whole_pool_goes_to_the_side_that_was_right_in_proportion(self):
        b = M.Book(self.ROWS, lambda k: 0.5, lambda k: 'agree')
        # 100 in the pool, 40 on the right side: 30 takes 75 and 10 takes 25
        self.assertAlmostEqual(b.accounts['u1']['cash'], M.START + 45); self.assertAlmostEqual(b.accounts['u3']['cash'], M.START + 15)
        self.assertAlmostEqual(b.accounts['u2']['cash'], M.START - 60)
        self.assertAlmostEqual(sum(a['net'] for a in b.accounts.values()), 3 * M.START, msg='a pool pays out exactly what was put in')

    def test_if_nobody_backed_the_right_side_every_stake_is_returned(self):
        b = M.Book([row('p', 'u1', 'bet', 'agree', 30, None, 1)], lambda k: 0.5, lambda k: 'disagree')
        self.assertAlmostEqual(b.accounts['u1']['cash'], M.START)
        self.assertEqual(b.accounts['u1']['lost'], 0.0)

    def test_an_empty_pool_prints_no_odds(self):
        b = M.Book([], lambda k: 0.5)
        self.assertIsNone(b.pool('p')['share'])
        self.assertIsNone(M.payout_per_dollar(b.pool('p'), 'agree'))


class TestABetOnAScoreIsAPool(unittest.TestCase):
    """Will a page's Score end the month higher than it began it? Every bet placed on one page in one month is one pool.
    The whole pool goes to the side that was right, in proportion; a Score that shows the same number, a page that is
    gone, or nobody having backed the right side returns every stake. Whoever posts can win: the owner, December 2026,
    "Posters can win. That is the whole point."""
    DUE = '2027-01-31'
    ROWS = [srow('a', 'u1', 'agree', 30, 1), srow('a', 'u2', 'disagree', 70, 2), srow('a', 'U3', 'agree', 10, 3)]

    def book(self, mark=None):
        return M.Book(self.ROWS, lambda k: 0.5, None, lambda key, due: mark)

    def cash(self, b): return {k: round(b.cash(k) - M.START, 6) for k in ('u1', 'u2', 'U3')}

    def test_an_open_pool_holds_the_stakes_and_names_the_score_to_beat(self):
        b = self.book(); p = b.line('a', self.DUE)
        self.assertEqual((p['line'], p['agree'], p['disagree'], p['total'], p['people'], p['settled'], p['mark']), (2.16, 40.0, 70.0, 110.0, 3, None, None))
        self.assertAlmostEqual(p['share'], 40 / 110)
        self.assertEqual(self.cash(b), {'u1': -30.0, 'u2': -70.0, 'U3': -10.0})
        self.assertAlmostEqual(b.accounts['u1']['net'], M.START, msg='money in an open pool is still the account\'s')
        self.assertIsNone(b.line('a', '2027-02-28'), 'a pool nobody has bet in is reported as one')
        self.assertEqual(b.totals()['on_scores'], 110.0); self.assertEqual(b.totals()['lines'], 1)
        self.assertEqual(b.pool('a')['total'], 0.0, 'a bet on a Score was added to the pool on a prediction')

    def test_the_side_that_was_right_shares_the_money_on_the_other_side(self):
        b = self.book(2.41)
        # 70 was on lower: 30 takes three quarters of it and 10 takes a quarter
        self.assertEqual(self.cash(b), {'u1': 52.5, 'u2': -70.0, 'U3': 17.5})
        self.assertEqual(b.line('a', self.DUE)['settled'], 'agree')
        self.assertAlmostEqual(sum(a['net'] for a in b.accounts.values()), 3 * M.START, msg='a pool pays out exactly what was put in')
        b = self.book(2.00)
        self.assertEqual(self.cash(b), {'u1': -30.0, 'u2': 40.0, 'U3': -10.0})
        self.assertEqual(b.line('a', self.DUE)['settled'], 'disagree')

    def test_a_score_is_compared_at_the_two_decimals_a_page_shows(self):
        for mark in (2.16, 2.164, 2.156):
            b = self.book(mark)
            self.assertEqual(self.cash(b), {'u1': 0.0, 'u2': 0.0, 'U3': 0.0}, f'{mark} shows as 2.16, so nothing moved that a reader could see')
            self.assertEqual(b.line('a', self.DUE)['settled'], 'returned')
            self.assertEqual(b.accounts['u2']['lost'], 0.0)
        self.assertEqual(self.book(2.166).line('a', self.DUE)['settled'], 'agree', '2.166 shows as 2.17, which is higher')
        self.assertEqual(self.book(2.154).line('a', self.DUE)['settled'], 'disagree', '2.154 shows as 2.15, which is lower')

    def test_a_page_that_is_gone_on_the_day_returns_every_stake(self):
        b = self.book(M.GONE)
        self.assertEqual(self.cash(b), {'u1': 0.0, 'u2': 0.0, 'U3': 0.0})
        self.assertEqual(b.line('a', self.DUE)['settled'], 'returned')

    def test_a_winning_dollar_is_paid_the_pool_over_what_was_on_its_side(self):
        """With H on higher and W on lower a dollar on higher pays (H + W) / H, so somebody who thinks the chance of a rise is
        q expects q / p - 1 on it, p being the pool's own forecast H / (H + W)."""
        b = self.book(2.41); p = b.line('a', self.DUE); H, W = p['agree'], p['disagree']
        self.assertAlmostEqual(p['paid_out']['u1'], 30 * (H + W) / H); self.assertAlmostEqual(p['paid_out']['U3'], 10 * (H + W) / H)
        self.assertAlmostEqual(sum(p['paid_out'].values()), H + W, msg='the whole pool is paid, and nothing else')
        share = H / (H + W)
        for q in (0.2, share, 0.9):
            expected = q * (H + W) / H - 1
            self.assertAlmostEqual(expected, q / share - 1)
            self.assertEqual(expected > 1e-12, q > share, 'a bet pays only for being more right than the pool')

    def test_whoever_posts_can_win(self):
        """Nothing in a pool asks who added what to the page: an account that bet and then argued is paid like any other."""
        import inspect
        self.assertNotIn('posted', inspect.signature(M.Book.__init__).parameters)
        self.assertNotIn('barred', self.book(2.41).line('a', self.DUE))
        self.assertNotIn('posted', M.MARK_COLS)
        self.assertFalse(hasattr(M, 'read_posted'))

    def test_an_entry_counts_a_seventh_for_each_day_it_has_stood(self):
        day = '2027-01-31'
        for added, share in (('2027-01-31', 1 / 7), ('2027-01-30', 2 / 7), ('2027-01-26', 6 / 7), ('2027-01-25', 1.0), ('2026-06-01', 1.0),
                             ('', 1.0), (None, 1.0), ('2027-02-01', 0.0), ('2027-02-20', 0.0)):
            self.assertAlmostEqual(M.stood(added, day), share, msg=str(added))
        self.assertAlmostEqual(M.standing_on(day)('2027-01-29'), 3 / 7)
        self.assertEqual(M.FULL, 7)

    def test_a_month_begins_with_what_was_filed_before_the_first(self):
        f = M.filed_before('2027-01-01')
        self.assertEqual([f(x) for x in ('2026-12-31', '2027-01-01', '2027-01-09', '', None)], [1.0, 0.0, 0.0, 1.0, 1.0])
        self.assertEqual(M.first_of('2027-01-19').isoformat(), '2027-01-01')

    def test_bets_are_taken_from_the_first_to_the_fifteenth(self):
        self.assertEqual([M.takes_bets(f'2027-01-{d:02d}') for d in (1, 15, 16, 31)], [True, True, False, False])
        self.assertEqual(M.opens_next('2027-01-16').isoformat(), '2027-02-01'); self.assertEqual(M.opens_next('2026-12-31').isoformat(), '2027-01-01')

    def test_real_money_waits_for_a_page_that_is_steady(self):
        R = M.READY
        self.assertEqual(M.ready(R['people'], R['share'], R['entries'], R['pools']), (True, []))
        for short in ((R['people'] - 1, 0.1, 500, 9), (99, R['share'] + 0.01, 500, 9), (99, 0.1, R['entries'] - 1, 9), (99, 0.1, 500, R['pools'] - 1)):
            met, why = M.ready(*short); self.assertFalse(met); self.assertEqual(len(why), 1)
        self.assertEqual(len(M.ready(1, 1.0, 3, 0)[1]), 4)

    def test_the_first_bet_fixes_the_question_whatever_a_later_row_says(self):
        late = srow('a', 'u2', 'disagree', 70, 9, line=9.99, rows=555, date='2026-12-20')
        first = srow('a', 'u1', 'agree', 30, 5, line=2.16, rows=100, date='2026-12-05')
        p = M.Book([late, first], lambda k: 0.5).line('a', self.DUE)
        self.assertEqual((p['line'], p['opened_at'], p['opened']), (2.16, 100, '2026-12-05'))

    def test_a_pool_opened_on_the_day_its_first_bet_was_placed_whichever_form_is_the_older(self):
        """Form 5 was put right and taken a day after form 9 had opened the pool. The forms are read in the order they were
        sent in, and the day the later one was taken is not the day the pool opened."""
        opener = srow('a', 'u2', 'disagree', 70, 9, date='2026-12-04'); opener['opened'] = '2026-12-04'
        joined = srow('a', 'u1', 'agree', 30, 5, date='2026-12-05'); joined['opened'] = '2026-12-04'
        for rows in ([opener, joined], [joined, opener]): self.assertEqual(M.Book(rows, lambda k: 0.5).line('a', self.DUE)['opened'], '2026-12-04')
        with tempfile.TemporaryDirectory() as d:
            M.write(d, [opener, joined]); self.assertEqual([r['opened'] for r in M.read(d)], ['2026-12-04'] * 2)
            M.write(d, [dict(joined, opened=None)]); self.assertEqual(M.read(d)[0]['opened'], '2026-12-05', 'a row that does not say when its pool opened opened it')

    def test_a_change_in_how_scores_are_counted_moves_the_number_to_beat(self):
        """The rule put the Score up by a quarter of a point while the pool was open. Held to 2.16 a Score of 2.40 would pay the
        side that said higher for something nobody filed."""
        rows = [dict(r, commit='c' * 40) for r in self.ROWS]
        book = lambda mark: M.Book(rows, lambda k: 0.5, None, lambda key, due: mark,
                                   lambda key, due, commit: 0.25 if (key, due, commit) == ('a', self.DUE, 'c' * 40) else 9.0)
        for mark, settled in ((2.40, 'disagree'), (2.41, 'returned'), (2.42, 'agree')):
            p = book(mark).line('a', self.DUE)
            self.assertEqual((p['line'], p['line_now'], p['left_out'], p['settled']), (2.16, 2.41, 0.25, settled), mark)
        self.assertEqual(self.book(2.40).line('a', self.DUE)['line_now'], 2.16)

    def test_two_months_on_one_page_are_two_pools(self):
        rows = self.ROWS + [srow('a', 'u1', 'disagree', 20, 4, due='2027-02-28', line=2.40, date='2027-01-03')]
        b = M.Book(rows, lambda k: 0.5, None, lambda key, due: {self.DUE: 2.41}.get(due))
        self.assertEqual(b.line('a', self.DUE)['settled'], 'agree'); self.assertIsNone(b.line('a', '2027-02-28')['settled'])
        self.assertEqual([p['due'] for p in b.lines_on('a')], ['2027-02-28', self.DUE], 'open pools come first, then the settled ones')
        self.assertEqual(b.lines_on('b'), [])

    def test_a_months_bets_settle_on_the_last_day_of_that_month(self):
        import datetime
        for placed, due in (('2026-12-22', '2026-12-31'), ('2026-12-01', '2026-12-31'), ('2026-12-31', '2026-12-31'), ('2026-11-30', '2026-11-30'),
                            ('2026-02-03', '2026-02-28'), ('2028-02-15', '2028-02-29'), ('2026-10-09', '2026-10-31')):
            self.assertEqual(M.due_of(placed).isoformat(), due)
        self.assertEqual(M.due_of(datetime.date(2027, 1, 2)), datetime.date(2027, 1, 31))

    def test_a_pool_waits_for_its_score_until_its_day_is_over(self):
        self.assertEqual(M.due_unmarked(self.ROWS, {}, '2027-01-31'), [], 'the Score for a day is not taken on that day')
        self.assertEqual(M.due_unmarked(self.ROWS, {}, '2027-02-01'), [('a', self.DUE)])
        self.assertEqual(M.due_unmarked(self.ROWS, {('a', self.DUE): 2.41}, '2027-02-01'), [], 'a pool with its Score written down is asked for again')
        self.assertEqual(M.due_unmarked([row('p', 'u1', 'bet', 'agree', 30)], {}, '2030-01-01'), [], 'a bet on a prediction waits for no Score')


class TestTheLedgerIsOneTable(unittest.TestCase):

    def setUp(self): self.d = tempfile.mkdtemp(prefix='ledger-')
    def tearDown(self): shutil.rmtree(self.d, ignore_errors=True)

    def test_a_folder_with_no_ledger_reads_as_no_stakes(self):
        self.assertEqual(M.read(self.d), []); self.assertEqual(M.read('/nowhere/at/all'), [])

    def test_what_is_written_reads_back(self):
        rows = M.record(M.record([], 'a', 'u1', 'invest', 'agree', 100, 0.5, 7, '2026-10-01'), 'p', 'u2', 'bet', 'disagree', 12.5, None, 8, '2026-10-02')
        M.write(self.d, rows)
        got = M.read(self.d)
        self.assertEqual([(r['key'], r['login'], r['kind'], r['side'], r['amount'], r['price'], r['issue']) for r in got],
                         [('a', 'u1', 'invest', 'agree', 100.0, 0.5, '7'), ('p', 'u2', 'bet', 'disagree', 12.5, None, '8')])
        with open(M.path_of(self.d)) as fh: self.assertEqual(fh.readline().strip(), ','.join(M.STAKE_COLS))

    def test_an_issue_edited_and_sent_again_replaces_its_own_stake(self):
        rows = M.record([], 'a', 'u1', 'invest', 'agree', 100, 0.5, 7, '2026-10-01')
        rows = M.record(rows, 'a', 'u1', 'invest', 'agree', 40, 0.5, 7, '2026-10-02')
        rows = M.record(rows, 'a', 'u1', 'invest', 'agree', 5, 0.5, 9, '2026-10-03')
        self.assertEqual(sorted(r['amount'] for r in rows), [5.0, 40.0], 'one issue is one stake; two issues are two')

    def test_a_bet_on_a_score_reads_back_with_its_day_its_line_and_its_count(self):
        rows = M.record([], 'a', 'u1', M.ON_SCORE, 'agree', 25, None, 7, '2026-12-05', '2027-01-31', 2.164999, 100)
        rows = M.record(rows, 'a', 'u2', 'invest', 'agree', 10, 0.5, 8, '2026-12-05')
        M.write(self.d, rows)
        got = {r['login']: r for r in M.read(self.d)}
        self.assertEqual((got['u1']['kind'], got['u1']['due'], got['u1']['rows'], got['u1']['price']), (M.ON_SCORE, '2027-01-31', 100, None))
        self.assertAlmostEqual(got['u1']['line'], 2.164999, places=6)
        self.assertEqual((got['u2']['due'], got['u2']['line'], got['u2']['rows']), (None, None, None), 'an investment carries a pool\'s day')
        # a bet on a Score with no day, no line or no count names no pool, so it is not counted
        with open(M.path_of(self.d), 'a', encoding='utf-8') as fh:
            fh.write('a,u3,score,agree,25,,9,2026-12-05,,2.16,100\n'
                     'a,u4,score,agree,25,,10,2026-12-05,2027-01-31,,100\n'
                     'a,u5,score,agree,25,,11,2026-12-05,2027-01-31,2.16,\n')
        self.assertEqual(sorted(r['login'] for r in M.read(self.d)), ['u1', 'u2'])

    def test_a_bet_on_a_score_keeps_the_version_its_line_was_counted_from(self):
        rows = []
        for n, (kind, commit) in enumerate(((M.ON_SCORE, 'c' * 40), (M.ON_SCORE, None), ('invest', 'c' * 40)), 1):
            rows = M.record(rows, 'a', f'u{n}', kind, 'agree', 5, 0.5, n, '2026-12-05', '2027-01-31', 2.16, 100, commit)
        M.write(self.d, rows)
        self.assertEqual({r['login']: r['commit'] for r in M.read(self.d)}, {'u1': 'c' * 40, 'u2': None, 'u3': None})

    def test_a_ledger_written_before_bets_on_a_score_still_reads(self):
        with open(M.path_of(self.d), 'w', encoding='utf-8') as fh:
            fh.write('key,login,kind,side,amount,price,issue,date\na,u1,invest,agree,100,0.500000,11,2026-10-01\np,u2,bet,disagree,50,,12,2026-10-01\n')
        got = M.read(self.d)
        self.assertEqual([(r['login'], r['kind'], r['amount']) for r in got], [('u1', 'invest', 100.0), ('u2', 'bet', 50.0)])
        M.write(self.d, got)
        self.assertEqual(M.read(self.d), got, 'writing the ledger out again changed what it reads as')

    def test_the_record_of_scores_reads_back_and_keeps_the_day_each_was_taken(self):
        self.assertEqual(M.read_marks(self.d), {})
        M.write_marks(self.d, {('a', '2027-01-31'): 2.41, ('b', '2027-01-31'): M.GONE}, {('a', '2027-01-31'): '2027-02-01', ('b', '2027-01-31'): '2027-02-01'})
        self.assertEqual(M.read_marks(self.d), {('a', '2027-01-31'): 2.41, ('b', '2027-01-31'): M.GONE})
        marks = M.read_marks(self.d); marks[('c', '2027-02-28')] = -0.25
        M.write_marks(self.d, marks, {('c', '2027-02-28'): '2027-03-01', ('a', '2027-01-31'): '2027-03-01'})
        with open(M.marks_path(self.d), encoding='utf-8') as fh: text_ = fh.read()
        self.assertEqual(text_.splitlines(), ['key,due,score,taken', 'a,2027-01-31,2.410000,2027-02-01', 'b,2027-01-31,,2027-02-01', 'c,2027-02-28,-0.250000,2027-03-01'])

    def test_a_record_written_when_it_named_who_had_posted_still_reads(self):
        with open(M.marks_path(self.d), 'w', encoding='utf-8') as fh: fh.write('key,due,score,taken,posted\na,2027-01-31,2.410000,2027-02-01,ann zoe\n')
        self.assertEqual(M.read_marks(self.d), {('a', '2027-01-31'): 2.41})

    def test_a_row_intake_could_not_have_written_is_not_counted(self):
        with open(M.path_of(self.d), 'w') as fh:
            fh.write(','.join(M.STAKE_COLS) + '\n'
                     'a,u1,invest,agree,100,0.5,1,2026-10-01\n'      # good
                     'a,u1,invest,agree,-5,0.5,2,2026-10-01\n'       # a negative amount
                     'a,u1,invest,agree,10,,3,2026-10-01\n'          # an investment with no price
                     'a,u1,sell,agree,10,,8,2026-10-01\n'            # a sale with no price
                     'a,u1,invest,agree,10,1.5,4,2026-10-01\n'       # a price a truth score cannot be
                     'a,u1,loan,agree,10,0.5,5,2026-10-01\n'         # a kind the ledger does not have
                     'a,,bet,agree,10,,6,2026-10-01\n'               # nobody's
                     'p,u2,bet,maybe,10,,7,2026-10-01\n')
        self.assertEqual([r['issue'] for r in M.read(self.d)], ['1'])


def with_outcome(d):
    """corpus() plus two sourced findings posted as reports that the prediction came true (a finding without that tag is
    evidence about whether it will happen, and settles nothing), and a second prediction nobody has settled."""
    pages, edges = IT.read_csv(d)[:2]
    topics = IT.read_topics(d)
    pages += [dict(key='o1', kind='claim', text='The 2031 heat map shows planted blocks cooler.', parent='p1', etype='statistics', erq='3', erp='100'),
              dict(key='o2', kind='claim', text='The parks department reports the same drop.', parent='p1', etype='record', erq='2', erp='100'),
              dict(key='p2', kind='claim', text='Paved blocks will read hotter by 2040.', parent='a')]
    edges += [dict(page='p1', section='evidence', side='agree', claim='o1', source='City heat map, 2031', extra='tag: test.came-true'),
              dict(page='p1', section='evidence', side='agree', claim='o2', source='Parks report, 2031', extra='tag: test.came-true'),
              dict(page='a', section='prediction', side='agree', claim='p2', deadline='By December 31, 2040; the city heat map')]
    IT.write_csv(pages, edges, d, topics=topics)
    return d


LEDGER = (','.join(M.STAKE_COLS) + '\n'
          'a,u1,invest,agree,100,0.500000,11,2026-10-01\n'
          'a,u2,invest,disagree,50,0.500000,12,2026-10-01\n'
          'r1,u2,invest,agree,19,0.950000,13,2026-10-02\n'
          'p1,u1,bet,agree,30,,14,2026-10-02\n'
          'p1,u2,bet,disagree,70,,15,2026-10-02\n'
          'p2,u2,bet,agree,20,,16,2026-10-03\n'
          'merged-away,u3,invest,agree,10,0.500000,17,2026-10-03\n')


class TestMoneyNeverReachesAScore(unittest.TestCase):
    """The same tables built with a ledger and without one publish the same numbers. This is the firewall."""

    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.RS = RS
        cls.with_, cls.without = with_outcome(corpus()), with_outcome(corpus())
        with open(M.path_of(cls.with_), 'w') as fh: fh.write(LEDGER)
        cls.out_w, cls.out_n = tempfile.mkdtemp(prefix='mk-w-'), tempfile.mkdtemp(prefix='mk-n-')
        cls.cw, cls.broken_w = RS.build(cls.with_, cls.out_w)
        cls.cn, cls.broken_n = RS.build(cls.without, cls.out_n)

    @classmethod
    def tearDownClass(cls):
        for d in ('with_', 'without', 'out_w', 'out_n'): shutil.rmtree(getattr(cls, d, ''), ignore_errors=True)

    def page(self, out, name):
        with open(os.path.join(out, name), encoding='utf-8') as fh: return fh.read()

    def test_no_stake_moves_any_score(self):
        self.assertEqual(len(self.cw.stakes), 7); self.assertEqual(self.cn.stakes, [])
        for pid in self.cw.specs:
            self.assertEqual(self.cw.truth(pid), self.cn.truth(pid), f'{self.cw.key[pid]}: money moved the truth score')
            self.assertEqual(self.cw.conf.of(pid), self.cn.conf.of(pid))
            self.assertEqual(self.cw.rank.of(pid), self.cn.rank.of(pid))

    def test_every_published_number_is_the_same_with_and_without_the_ledger(self):
        idx = []
        for o in (self.out_w, self.out_n):
            with open(os.path.join(o, 'data', 'pages_index.json')) as fh: idx.append({r['key']: (r['truth'], r['confidence']) for r in json.load(fh)['pages']})
        self.assertEqual(idx[0], idx[1])
        for key in ('a', 'r1', 'p1'):
            both = []
            for o in (self.out_w, self.out_n):
                with open(os.path.join(o, 'p', key + '.json'), encoding='utf-8') as fh: both.append(json.load(fh))
            self.assertEqual(both[0], both[1], f'{key}.json differs once money is in the ledger')

    def test_no_scorer_reads_the_ledger(self):
        """The modules that compute a score never import the market and never name its table, in either direction
        the way the app's firewall test scans its own source."""
        for name in ('score_reference', 'evidence', 'confidence', 'tally', 'sensitivity', 'reasonrank', 'similarity', 'integrity',
                     'conformance', 'views', 'predictions', 'ise_tables'):
            with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: src = fh.read()
            self.assertNotRegex(src, r'\bimport market\b|\bfrom market\b|stakes\.csv|\.stakes\b', f'{name}.py reads the play-money ledger')
            self.assertNotRegex(src, r'\bimport marks\b|\bfrom marks\b|marks\.csv|\.marks\b', f'{name}.py reads the Scores recorded for bets')
        with open(os.path.join(HERE, 'market.py'), encoding='utf-8') as fh: src = fh.read()
        self.assertNotRegex(src, r'^\s*(?:import|from)\s+(?:score_reference|render_site|ise_tables|confidence|evidence)\b', 'market.py should read no tables: it is handed the scores')
        self.assertNotRegex(src, r'(?m)^\s*(?:import|from)\s+(?:score_reference|render_site|ise_tables|confidence|evidence|tally)\b', 'market.py should read no tables: it is handed the scores')

    def test_the_prediction_in_the_fixture_did_come_true(self):
        import predictions as PR
        got = {self.cw.key[r['page']]: r['outcome'] for r in PR.tracker(self.cw)['resolved']}
        self.assertEqual(got, {'p1': 'came true'}, 'the fixture no longer settles its prediction, so the payout below tests nothing')

    def test_the_investing_page_prints_the_price_and_the_money_each_way(self):
        h = self.page(self.out_w, 'invest.html')
        t = self.cw.truth(self.cw.tabs['a'])
        row_ = re.search(r'<tr><td class="rk">1</td><td class="t"><a href="p/a\.html">.*?</tr>', h, re.S)
        self.assertIsNotNone(row_, 'the belief with money in it does not lead the list')
        cells = re.findall(r'<td[^>]*>([^<]*)</td>', row_.group(0))
        worth = 100 / 0.5 * t + 50 / 0.5 * (1 - t)
        self.assertEqual(cells[-5:], [f'{t:.2f}', f'{1 - t:.2f}', '100', '50', self.RS.play(worth)])
        self.assertIn('by 2 accounts', row_.group(0))
        self.assertRegex(h, r'<section id="claims">.*Trees cool the streets beneath them\..*</section>')
        self.assertIn('This page is not in this build of the site, so its holdings are counted at what was paid.', h)
        self.assertIn('template=stake.yml', h); self.assertIn('kind=invest', h); self.assertIn('side=against', h)
        self.assertEqual(row_.group(0).count('kind=sell'), 2, 'both sides of this belief are held, so both can be sold back')
        other = re.search(r'<a href="p/b\.html">.*?</tr>', h, re.S).group(0)
        self.assertIn('kind=invest', other); self.assertNotIn('kind=sell', other, 'a belief nobody holds offers shares to sell')

    MONEY = ('Invested for', 'Invested against', 'Worth today')

    def test_with_no_money_the_page_shows_todays_price_and_no_columns_of_money(self):
        """Three columns that would read nothing on every row are not drawn, and no sentence says nobody has invested
        (the owner, December 2026: hide what has nothing). The price is there either way."""
        h = self.page(self.out_n, 'invest.html')
        self.assertNotIn('Nobody has invested yet', h)
        self.assertNotIn('<section id="accounts">', h)
        for column in self.MONEY: self.assertNotIn(column, h, f'the page explains {column}, a column it does not have')
        t = self.cn.truth(self.cn.tabs['a'])
        self.assertIn(f'<td class="sc">{t:.2f}</td><td>{1 - t:.2f}</td></tr>', h)
        for col in self.MONEY: self.assertNotRegex(h, r'<th\b[^>]*>' + col + '</th>')
        hw = self.page(self.out_w, 'invest.html')
        for col in self.MONEY: self.assertRegex(hw, r'<th\b[^>]*>' + col + '</th>', 'with money in, the page has lost a column of it')

    def test_the_betting_page_pays_out_a_settled_pool_and_leaves_an_open_one_open(self):
        h = self.page(self.out_w, 'bets.html')
        settled = re.search(r'<section id="settled">.*?</section>', h, re.S).group(0)
        self.assertIn('Planted blocks will read cooler within five years.', settled)
        self.assertIn('Paid out: 100 to the side that said it would happen.', settled)
        open_ = re.search(r'<section id="later">.*?</section>', h, re.S).group(0)
        self.assertIn('Paved blocks will read hotter by 2040.', open_)
        self.assertRegex(open_, r'<td>20</td><td>0</td><td class="sc">100%</td>')
        self.assertIn('kind=bet', open_)
        self.assertNotIn('kind=bet', settled, 'a settled pool still offers a bet')

    POOL = ('On it happening', 'On it not happening', 'The pool says')

    def test_with_no_bets_the_page_lists_the_predictions_and_no_columns_of_money(self):
        h = self.page(self.out_n, 'bets.html')
        self.assertNotIn('Nobody has bet yet', h)
        self.assertNotRegex(h, r'<td class="sc">\d+%</td>')
        self.assertIn('Planted blocks will read cooler within five years.', h); self.assertIn('kind=bet', h)
        for col in self.POOL: self.assertNotRegex(h, r'<th\b[^>]*>' + col + '</th>')
        hw = self.page(self.out_w, 'bets.html')
        for col in self.POOL: self.assertRegex(hw, r'<th\b[^>]*>' + col + '</th>', 'with money in, the page has lost a column of it')
        # nobody in this fixture has bet on a Score, so the list has no part for those pools and no link to one
        for o in (self.out_w, self.out_n):
            self.assertNotIn('id="scores"', self.page(o, 'bets.html')); self.assertNotIn('id="scored"', self.page(o, 'bets.html'))
            self.assertNotIn('On a Score', text(self.page(o, 'bets.html')).split('About this list')[0])

    def test_the_accounts_add_up(self):
        book = self.RS.book_of(self.cw)
        t = self.cw.truth(self.cw.tabs['a'])
        u1 = book.accounts['u1']
        # 100 into shares, 30 into a pool of 100 that paid the whole pool to the 30 on the right side
        self.assertAlmostEqual(u1['cash'], M.START - 100 + 70)
        self.assertAlmostEqual(u1['net'], M.START - 100 + 70 + 200 * t)
        self.assertAlmostEqual(book.accounts['u2']['lost'], 70.0)
        self.assertAlmostEqual(book.accounts['u2']['at_stake'], 20.0)
        h = self.page(self.out_w, 'invest.html')
        self.assertIn('<section id="accounts">', h)
        for login in ('u1', 'u2', 'u3'): self.assertIn(f'@{login}', h)

    def test_the_accounts_are_published_as_data_in_the_order_the_page_prints_them(self):
        with open(os.path.join(self.out_w, 'data', 'accounts.json'), encoding='utf-8') as fh: got = json.load(fh)
        book = self.RS.book_of(self.cw)
        self.assertEqual(got['start'], M.START)
        self.assertEqual([a['login'] for a in got['accounts']], [l for l, _ in sorted(book.accounts.items(), key=lambda kv: (-kv[1]['net'], kv[0]))])
        u1 = next(a for a in got['accounts'] if a['login'] == 'u1')
        self.assertAlmostEqual(u1['net'], book.accounts['u1']['net'], places=5)
        self.assertAlmostEqual(u1['cash'], book.accounts['u1']['cash'], places=5)
        t = self.cw.truth(self.cw.tabs['a'])
        held = {(x['login'], x['key'], x['side']): x for x in got['holdings']}
        self.assertAlmostEqual(held[('u1', 'a', 'agree')]['shares'], 200.0, places=5)
        self.assertAlmostEqual(held[('u1', 'a', 'agree')]['worth'], 200 * t, places=5)
        self.assertAlmostEqual(held[('u3', 'merged-away', 'agree')]['worth'], 10.0, places=5)
        self.assertTrue(got['holdings'], 'the fixture holds shares, so an empty list means nothing was checked')

    def test_with_no_ledger_the_accounts_file_is_published_empty(self):
        with open(os.path.join(self.out_n, 'data', 'accounts.json'), encoding='utf-8') as fh: got = json.load(fh)
        self.assertEqual((got['accounts'], got['holdings'], got['start']), ([], [], M.START))

    def test_a_belief_page_quotes_its_price_and_takes_a_stake_after_its_arguments(self):
        h = self.page(self.out_w, 'p/a.html'); t = text(h)
        self.assertIn('Shares in this belief', t)
        self.assertIn('Invested so far: 100 for and 50 against', t)
        self.assertGreater(t.find('Shares in this belief'), t.find('Reasons to agree'))
        self.assertIn('id="shares"', h)
        self.assertIn('Play money, which moves no score', t)

    def test_the_ledger_is_published_as_it_was_read(self):
        got = M.read(os.path.join(self.out_w, 'data'))
        self.assertEqual(len(got), 7)
        self.assertEqual(M.read(os.path.join(self.out_n, 'data')), [])
        self.assertTrue(os.path.exists(os.path.join(self.out_n, 'data', 'stakes.csv')), 'an empty ledger is still published, with its header')
        self.assertEqual(self.broken_w, []); self.assertEqual(self.broken_n, [])


def built_on(day, content, out):
    """A build that counts `day` as today, whatever day the tests run on: what a page says about a month's bets depends on
    the day of the month, and a test that read the clock would hold for half of every month."""
    import render_site as RS
    real = RS.provenance
    with mock.patch.object(RS, 'provenance', lambda *a: dict(real(*a), date=day)): return RS.build(content, out)


def with_a_late_reason(d):
    """corpus() plus a reason u3 added to belief b on 2027-01-05, so b began January without it."""
    pages, edges = IT.read_csv(d)[:2]
    topics = IT.read_topics(d)
    n = len(edges)
    pages += [dict(key='s2', kind='claim', text='Pavement floods in heavy rain.', parent='b')]
    edges += [dict(page='b', section='argument', side='disagree', claim='s2', extra='added_by: u3 | added: 2027-01-05')]
    IT.write_csv(pages, edges, d, topics=topics)
    return d, n


class TestABetOnAScoreIsOnThePages(unittest.TestCase):
    """Built as of 10 January 2027, with four pools: January's on belief a, December's on a whose day has passed with no
    Score recorded, an older one on a the same, and one on belief b that settled higher, in which u3 was right, had
    added a reason to b, and is paid like anyone else. A third build, as of 20 January, is the month after bets close."""
    DAY, LATE, DUE, PAST = '2027-01-10', '2027-01-20', '2027-01-31', '2026-12-31'

    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.RS = RS
        cls.month, cls.due, cls.closed = 'January 2027', cls.DUE, cls.PAST
        (cls.with_, n), (cls.without, _) = with_a_late_reason(corpus()), with_a_late_reason(corpus())
        with open(M.path_of(cls.with_), 'w') as fh:
            fh.write(','.join(M.STAKE_COLS) + '\n'
                     f'a,u1,score,agree,30,,21,2027-01-03,{cls.DUE},0.100000,{n + 1}\n'
                     f'a,u2,score,disagree,70,,22,2027-01-04,{cls.DUE},0.100000,{n + 1}\n'
                     f'a,u1,score,agree,15,,23,2026-12-02,{cls.PAST},0.200000,{n + 1}\n'
                     f'a,u2,score,agree,20,,27,2026-10-05,2026-10-31,0.300000,{n + 1}\n'
                     f'b,u1,score,agree,30,,24,2026-11-01,2026-11-30,0.250000,{n}\n'
                     f'b,u2,score,disagree,70,,25,2026-11-02,2026-11-30,0.250000,{n}\n'
                     f'b,U3,score,agree,10,,26,2026-11-03,2026-11-30,0.250000,{n}\n')
        M.write_marks(cls.with_, {('b', '2026-11-30'): 0.75}, {('b', '2026-11-30'): '2026-12-01'})
        cls.out_w, cls.out_n, cls.out_c = (tempfile.mkdtemp(prefix=f'mk-s{x}-') for x in 'wnc')
        cls.cw, cls.broken_w = built_on(cls.DAY, cls.with_, cls.out_w)
        cls.cn, cls.broken_n = built_on(cls.DAY, cls.without, cls.out_n)
        cls.cc, cls.broken_c = built_on(cls.LATE, cls.with_, cls.out_c)

    @classmethod
    def tearDownClass(cls):
        for d in ('with_', 'without', 'out_w', 'out_n', 'out_c'): shutil.rmtree(getattr(cls, d, ''), ignore_errors=True)

    def page(self, out, name):
        with open(os.path.join(out, name), encoding='utf-8') as fh: return fh.read()

    def line(self, out, key):
        t = re.sub(r'\s+', ' ', text(self.page(out, f'p/{key}.html')))
        i = t.find('Bets on this Score'); self.assertGreater(i, -1, f'{key} has no line for bets on its Score')
        return re.sub(r' ([.,:?])', r'\1', t[i:t.find('The rules', i)])

    def test_the_fixture_is_the_four_pools_it_says(self):
        self.assertEqual((self.broken_w, self.broken_n, self.broken_c), ([], [], []))
        self.assertEqual(self.RS.PRED.today_of(self.cw).isoformat(), self.DAY); self.assertEqual(self.RS.PRED.today_of(self.cc).isoformat(), self.LATE)
        self.assertEqual(len(self.RS.book_of(self.cw).lines_on()), 4)

    def test_no_bet_and_no_recorded_score_moves_any_number(self):
        self.assertEqual(len(self.cw.stakes), 7); self.assertEqual(self.cn.stakes, [])
        self.assertEqual(self.cw.marks, {('b', '2026-11-30'): 0.75}); self.assertEqual(self.cn.marks, {})
        for pid in self.cw.specs:
            key = self.cw.key[pid]
            self.assertEqual(self.cw.truth(pid), self.cn.truth(pid), f'{key}: a bet moved the truth score')
            if self.cw.kind(pid) in ('belief', 'claim'):
                self.assertEqual(self.cw.score(pid), self.cn.score(pid), f'{key}: a bet moved the Score it is a bet on')
            self.assertEqual(self.cw.conf.of(pid), self.cn.conf.of(pid)); self.assertEqual(self.cw.rank.of(pid), self.cn.rank.of(pid))
        self.assertTrue(any(abs(self.cw.score(self.cw.tabs[k])) > 0.01 for k in ('a', 'b')), 'every Score here is 0, so the comparison above shows nothing')
        for key in ('a', 'b', 'r1'):
            both = []
            for o in (self.out_w, self.out_n):
                with open(os.path.join(o, 'p', key + '.json'), encoding='utf-8') as fh: both.append(json.load(fh))
            self.assertEqual(both[0], both[1], f'{key}.json differs once a Score is bet on')

    def test_a_page_names_the_month_its_days_and_the_score_it_began_at(self):
        """A page is read long after it is built, so the line names the month, the last day bets are taken and the day they
        settle; it never says today or next month."""
        t = self.line(self.out_w, 'a')
        self.assertIn('Bets for January 2027: will this Score end the month higher or lower than +0.10, where it began? Bet higher · lower. '
                      'Bets are taken to January 15 and settle on 2027-01-31. In the pool: 30 on higher and 70 on lower.', t)
        self.assertIn('Waiting to be paid: higher than +0.20 on 2026-12-31, with 15 on higher and 0 on lower.', t)
        self.assertIn('Waiting to be paid: higher than +0.30 on 2026-10-31, with 20 on higher and 0 on lower.', t)
        for word in ('today', 'next month', 'tomorrow'): self.assertNotIn(word, t)
        h = self.page(self.out_w, 'p/a.html')
        for side in ('higher', 'lower'):
            self.assertRegex(h, r'<a href="[^"]*template=stake\.yml[^"]*page=a&amp;kind=score&amp;side=' + side + r'"[^>]*>' + side + '</a>')
        self.assertIn('href="../method.html#score-bets"', h)
        self.assertIn('id="score-bets"', self.page(self.out_w, 'method.html'))

    def test_a_page_nobody_has_bet_on_shows_where_its_score_began_the_month(self):
        """b began January without the reason u3 filed against it on the 5th, so the number to beat is not the Score the page
        shows now, and it is the number the first bet would record."""
        RS, c = self.RS, self.cw
        began = RS.opening_scores(c)
        self.assertEqual(began['b'], RS.opening_of(self.with_, '2027-01-01', 'b'))
        self.assertNotEqual(began['b'], M.shown(RS.score_value(c, c.tabs['b'])), 'the reason filed in January moved nothing, so this shows nothing')
        self.assertEqual(began['a'], M.shown(RS.score_value(c, c.tabs['a'])), 'nothing was filed on a in January')
        t = self.line(self.out_w, 'b')
        self.assertIn(f'Bets for January 2027: will this Score end the month higher or lower than {RS.sf(began["b"])}, where it began? Bet higher · lower. '
                      'Bets are taken to January 15 and settle on 2027-01-31.', t)
        self.assertNotIn('In the pool', t); self.assertNotIn('Waiting to be paid', t, 'a settled pool is still listed as open')
        # a page that is not a belief or a claim takes no bet on its Score
        self.assertNotIn('Bets on this Score', self.page(self.out_w, 'p/i1.html'))

    def test_after_the_fifteenth_a_page_takes_no_bet_and_says_when_the_next_open(self):
        t = self.line(self.out_c, 'a')
        self.assertIn('Bets for January 2027 closed on January 15 and settle on 2027-01-31: higher or lower than +0.10, where this Score began the month. '
                      'The next bets open on February 1. In the pool: 30 on higher and 70 on lower.', t)
        i = self.page(self.out_c, 'p/a.html'); at = i.find('Bets on this Score')
        self.assertNotIn('kind=score', i[at:i.find('The rules', at)], 'a page still takes a bet after the 15th')
        self.assertIn('Closed to new bets since January 15.', text(self.page(self.out_c, 'bets.html')))
        self.assertNotIn('kind=score', self.page(self.out_c, 'bets.html'))

    def test_the_betting_list_shows_every_pool_on_a_score(self):
        h = self.page(self.out_w, 'bets.html')
        open_ = re.search(r'<section id="scores">.*?</section>', h, re.S)
        self.assertIsNotNone(open_, 'the betting list has no part for open pools on a Score')
        rows = re.findall(r'<tr><td class="t">.*?</tr>', open_.group(0), re.S)
        self.assertEqual(len(rows), 3)
        by_due = {re.search(r'</td><td>(\d{4}-\d\d-\d\d)</td>', r).group(1): r for r in rows}
        self.assertEqual(list(by_due), sorted(by_due), 'open pools are not soonest first')
        now = by_due[self.due]
        self.assertIn('Bets are taken to January 15:', text(now)); self.assertEqual(now.count('kind=score'), 2)
        self.assertRegex(now, r'<td>\+0\.10</td><td>' + re.escape(self.RS.sf(self.cw.score(self.cw.tabs['a']))) + r'</td><td>30</td><td>70</td><td class="sc">30% higher</td>')
        for past in (self.closed, '2026-10-31'):
            self.assertIn('Its day has passed.', text(by_due[past])); self.assertNotIn('kind=score', by_due[past])
        done = re.search(r'<section id="scored">.*?</section>', h, re.S)
        self.assertIsNotNone(done, 'the betting list has no part for settled pools on a Score')
        row_ = re.findall(r'<tr><td class="t">.*?</tr>', done.group(0), re.S)
        self.assertEqual(len(row_), 1)
        self.assertRegex(row_[0], r'<td>2026-11-30</td><td>\+0\.25</td><td>\+0\.75</td><td>40</td><td>70</td><td class="sc">higher</td>')
        self.assertIn('Paid out: 110 to the side that said higher.', text(row_[0]))
        self.assertNotIn('no winnings', text(h), 'an account that posted is still kept from winning')
        self.assertNotIn('kind=score', row_[0], 'a settled pool still takes a bet')
        # the parts are linked from the line over the list, and are absent where nobody has bet on a Score
        self.assertRegex(h, r'<a href="[^"]*#scores">On a Score</a>')
        hn = self.page(self.out_n, 'bets.html')
        self.assertNotIn('id="scores"', hn); self.assertNotIn('id="scored"', hn)

    def test_the_accounts_add_up_and_whoever_posted_is_paid(self):
        book = self.RS.book_of(self.cw)
        # the settled pool held 40 on higher and 70 on lower, and ended higher: a dollar on higher is paid 110 / 40
        # u1: 30 and 15 still in open pools, and 30 of the 40 that was right
        self.assertAlmostEqual(book.cash('u1'), M.START - 45 + 52.5); self.assertAlmostEqual(book.accounts['u1']['net'], M.START + 52.5)
        # u2: 70 and 20 still in open pools, 70 lost
        self.assertAlmostEqual(book.cash('u2'), M.START - 90 - 70); self.assertAlmostEqual(book.accounts['u2']['net'], M.START - 70)
        # u3 was right and has added a reason to b: paid like anyone else
        self.assertAlmostEqual(book.cash('U3'), M.START + 17.5)
        self.assertAlmostEqual(sum(a['net'] for a in book.accounts.values()), 3 * M.START, msg='the pools paid out more or less than was put in')

    def test_the_record_of_scores_is_published_beside_the_ledger(self):
        self.assertEqual(M.read_marks(os.path.join(self.out_w, 'data')), {('b', '2026-11-30'): 0.75})
        self.assertEqual(len(M.read(os.path.join(self.out_w, 'data'))), 7)
        self.assertFalse(os.path.exists(os.path.join(self.out_n, 'data', 'marks.csv')), 'a record of Scores is published where none was taken')


class TestTheScoreAPoolIsPaidOn(unittest.TestCase):
    """The Score written down for the last day of a month counts each entry by the days it has stood, wherever beneath the
    page it was filed: under a reason, or as an objection on a linkage page. The Score a page shows never does."""

    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.RS, cls.d = RS, corpus()
        pages, edges = IT.read_csv(cls.d)[:2]; topics = IT.read_topics(cls.d)
        cls.base = cls.score()
        pages += [dict(key='lk1', kind='linkage', parent='a', x='r1', y='a', type='Argument', direction='Supports'),
                  dict(key='o1', kind='claim', text='Cool streets were never the aim of planting.', parent='lk1'),
                  dict(key='q1', kind='claim', text='Tree roots break water mains.', parent='r2')]
        for e in edges:
            if (e.get('page'), e.get('claim')) == ('a', 'r1'): e['link'] = 'lk1'
        edges += [dict(page='lk1', section='argument', side='disagree', claim='o1', extra='added_by: z | added: 2027-01-28'),
                  dict(page='r2', section='argument', side='agree', claim='q1', extra='added_by: z | added: 2027-01-28')]
        IT.write_csv(pages, edges, cls.d, topics=topics)

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.d, ignore_errors=True)

    @classmethod
    def score(cls, stands=None):
        c = cls.RS.Corpus(cls.d, 'x'); c.stands = stands
        return cls.RS.score_value(c, c.tabs['a'])

    def test_what_was_filed_in_the_last_week_counts_for_part_and_the_month_began_without_it(self):
        now = self.score()
        self.assertLess(now, self.base - 0.05, 'the two entries filed on the 28th move nothing, so this shows nothing')
        self.assertAlmostEqual(self.score(M.filed_before('2027-01-01')), self.base, places=9, msg='the month began with something filed on the 28th in its Score')
        paid_on = self.score(M.standing_on('2027-01-31'))
        self.assertGreater(paid_on, now + 0.01); self.assertLess(paid_on, self.base - 0.01)
        days = [self.score(M.standing_on(f'2027-01-{d}')) for d in (27, 28, 29, 30, 31)] + [self.score(M.standing_on(f'2027-02-0{d}')) for d in (1, 2, 3, 4)]
        self.assertAlmostEqual(days[0], self.base, places=9); self.assertEqual(days, sorted(days, reverse=True), 'an entry counts for less on a later day')
        self.assertAlmostEqual(days[-2], now, places=9, msg='on its seventh day an entry counts in full'); self.assertAlmostEqual(days[-1], now, places=9)

    def test_the_score_a_page_shows_counts_every_entry_in_full(self):
        self.assertIsNone(self.RS.Corpus.stands)
        self.assertAlmostEqual(self.score(M.standing_on('2030-01-01')), self.score(), places=12)


def told(scores):
    """What marks.py asks for a page's Score on a day, answered from a table that holds one number a page."""
    return lambda key, due: scores.get(key)


class TestTheScoreOnTheDayIsWrittenDownOnce(unittest.TestCase):
    """marks.py: the day after a pool's day, the page's Score goes into content/marks.csv, and it is never rewritten."""

    def setUp(self):
        import datetime, marks
        self.MARKS, self.day = marks, datetime.date
        self.d = tempfile.mkdtemp(prefix='marks-')
        M.write(self.d, [srow('a', 'u1', 'agree', 30, 1), srow('a', 'u2', 'disagree', 70, 2), srow('b', 'u1', 'agree', 5, 3),
                         srow('c', 'u1', 'agree', 5, 4, due='2027-02-28', date='2027-01-02')])

    def tearDown(self): shutil.rmtree(self.d, ignore_errors=True)

    def test_nothing_is_taken_before_a_pools_day_is_over(self):
        self.assertEqual(self.MARKS.waiting(self.d, self.day(2027, 1, 31)), [])
        self.assertEqual(self.MARKS.take(self.d, self.day(2027, 1, 31), told({'a': 2.41})), [])
        self.assertFalse(os.path.exists(M.marks_path(self.d)), 'a record was started with nothing to record')

    def test_a_score_is_written_once_and_a_page_that_is_gone_is_recorded_as_gone(self):
        self.assertEqual(self.MARKS.waiting(self.d, self.day(2027, 2, 1)), [('a', '2027-01-31'), ('b', '2027-01-31')])
        new = self.MARKS.take(self.d, self.day(2027, 2, 1), told({'a': 2.41}))
        self.assertEqual(new, [('a', '2027-01-31', 2.41), ('b', '2027-01-31', M.GONE)])
        self.assertEqual(M.read_marks(self.d), {('a', '2027-01-31'): 2.41, ('b', '2027-01-31'): M.GONE})
        # the Score moves afterwards and the job runs again: nothing is rewritten, and nothing is waiting
        self.assertEqual(self.MARKS.take(self.d, self.day(2027, 2, 2), told({'a': 9.0, 'b': 1.0})), [])
        self.assertEqual(M.read_marks(self.d), {('a', '2027-01-31'): 2.41, ('b', '2027-01-31'): M.GONE})
        # the next month's pool is taken when its own day is over, and the first rows keep the day they were taken
        self.assertEqual(self.MARKS.take(self.d, self.day(2027, 3, 1), told({'c': -0.5})), [('c', '2027-02-28', -0.5)])
        with open(M.marks_path(self.d), encoding='utf-8') as fh: lines = fh.read().splitlines()
        self.assertEqual(lines, ['key,due,score,taken', 'a,2027-01-31,2.410000,2027-02-01', 'b,2027-01-31,,2027-02-01', 'c,2027-02-28,-0.500000,2027-03-01'])
        # and the pools are paid from the record: a's 70 on lower goes to the 30 on higher, b's stake comes back
        marks = M.read_marks(self.d)
        book = M.Book(M.read(self.d), lambda k: 0.5, None, lambda key, due: marks.get((key, due)))
        # u1: 30 won the 70 on lower; 5 came back from the page that was gone; and 5 came back from c, which ended lower
        # with nobody on lower to pay
        self.assertAlmostEqual(book.cash('u1'), M.START + 70)
        self.assertAlmostEqual(book.cash('u2'), M.START - 70)
        self.assertEqual(book.line('c', '2027-02-28')['settled'], 'returned')

    def test_recording_commits_only_the_record_and_starts_the_publish(self):
        r = Runner()
        new = self.MARKS.record(self.d, self.day(2027, 2, 1), run=r, root=self.d, score_of=told({'a': 2.41}))
        self.assertEqual([k for k, _, _ in new], ['a', 'b'])
        added = [x for a in r.ran('git', 'add') for x in a[2:] if x != '--']
        self.assertEqual(added, [M.marks_path(self.d)], 'the job committed something other than the record of Scores')
        self.assertTrue(r.ran('git', 'push')); self.assertTrue(r.ran('gh', 'workflow', 'run', 'pages.yml'), 'the publish was not started, so the pool would not show as paid')
        again = Runner()
        self.assertEqual(self.MARKS.record(self.d, self.day(2027, 2, 1), run=again, root=self.d, score_of=told({'a': 9.0})), [])
        self.assertEqual(again.log, [], 'with nothing waiting the job still ran a command')

    def test_the_count_is_read_from_the_ledger_alone(self):
        """The daily job's first step runs before anything is installed and stops there on a day with nothing waiting,
        so counting must need nothing but the two small files."""
        import contextlib, io
        out = io.StringIO()
        with contextlib.redirect_stdout(out): self.assertEqual(self.MARKS.main(['--due', '--content', self.d, '--today', '2027-02-01']), 0)
        self.assertEqual(out.getvalue().strip(), '2')
        with open(os.path.join(HERE, 'marks.py'), encoding='utf-8') as fh: src = fh.read()
        self.assertNotRegex(src, r'(?m)^(?:import|from)\s+(?:render_site|intake|openpyxl|ise_tables)\b', 'marks.py loads the tables before it knows anything is waiting')
        with open(os.path.join(HERE, '..', '..', '.github', 'workflows', 'marks.yml'), encoding='utf-8') as fh: wf = fh.read()
        self.assertRegex(wf, r"cron: '\d+ \d+ \* \* \*'", 'the job does not run every day')
        for need in ('contents: write', 'actions: write', 'marks.py --due', 'marks.py --record'): self.assertIn(need, wf)
        self.assertLess(wf.find('marks.py --due'), wf.find('pip install'), 'the tables are installed for before the job knows anything is waiting')

    def test_the_score_taken_is_the_one_the_page_leads_with(self):
        import subprocess
        import render_site as RS
        from test_history import counted_here
        counted_here(self); content, root = small_corpus(), tempfile.mkdtemp(prefix='marks-repo-')
        try:
            at = os.path.join(root, 'tools', 'static-site', 'content')
            shutil.copytree(content, at)
            for args in (['init', '-q', '-b', 'master'], ['add', '-A'],
                         ['-c', 'user.name=Test', '-c', 'user.email=test@example.com', 'commit', '-q', '-m', 'tables']):
                subprocess.run(['git', '-C', root, *args], check=True, capture_output=True,
                               env=dict(os.environ, GIT_COMMITTER_DATE='2026-11-01 08:00 +0000', GIT_AUTHOR_DATE='2026-11-01 08:00 +0000'))
            score_of = self.MARKS.asked(root, self.day(2026, 12, 1))
            c = RS.Corpus(content, 'x')
            for key in ('a', 'b', 'r1'):
                self.assertEqual(RS.sf(score_of(key, '2026-11-30')), RS.score_text(c, c.tabs[key]), f'{key}: the Score written down is not the number its page leads with')
            self.assertIsNone(score_of('no-such-page', '2026-11-30')); self.assertIsNone(score_of('i1', '2026-11-30'), 'an interest page was given a Score to bet on')
        finally:
            for d in (content, root): shutil.rmtree(d, ignore_errors=True)

class TestTheStakeForm(unittest.TestCase):

    def setUp(self):
        self.content = small_corpus()
        self.root = tempfile.mkdtemp(prefix='stake-root-')

    def tearDown(self):
        for d in (self.content, self.root): shutil.rmtree(d, ignore_errors=True)

    def run_(self, ev, **kw):
        r = Runner(**kw)
        return K.process(ev, content=self.content, run=r, root=self.root), r

    def comment(self, r):
        return next(a[a.index('--body') + 1] for a in r.ran('gh', 'issue', 'comment'))

    def test_the_form_parses_by_its_label_and_by_its_heading(self):
        sub = K.submission(stake(amount='250')['issue'])
        self.assertEqual((sub['form'], sub['fields']), ('stake', {'page': 'a', 'kind': 'invest', 'side': 'for', 'amount': '250'}))
        ev = stake(); ev['issue']['labels'] = []
        self.assertEqual(K.submission(ev['issue'])['form'], 'stake')

    def test_the_issue_form_declares_the_fields_and_values_the_pages_send(self):
        import render_site as RS
        from urllib.parse import urlparse, parse_qs
        with open(os.path.join(HERE, '..', '..', '.github', 'ISSUE_TEMPLATE', 'stake.yml')) as fh: yml = fh.read()
        self.assertEqual(set(re.findall(r'^\s+label: (.+)$', yml, re.M)), set(K.FIELDS['stake']))
        self.assertEqual(set(re.findall(r'^\s+id: (.+)$', yml, re.M)), set(K.FIELDS['stake'].values()))
        self.assertIn('labels: [stake]', yml)
        options = set(re.findall(r'^\s+- (\S+)$', yml, re.M))
        for kind in M.KINDS:
            for side in M.SIDES:
                q = parse_qs(urlparse(RS.stake_url('some-key', kind, side)).query)
                self.assertEqual((q['template'], q['labels'], q['page']), (['stake.yml'], ['stake'], ['some-key']))
                self.assertIn(q['kind'][0], options); self.assertIn(q['side'][0], options)
                self.assertEqual(K.STAKE_SIDE[q['side'][0]], side, 'the form\'s word for a side does not map back to the ledger\'s')
        with open(os.path.join(HERE, '..', '..', '.github', 'workflows', 'intake.yml')) as fh: wf = fh.read()
        self.assertIn("'stake'", wf); self.assertIn('### Amount', wf); self.assertIn('gh label create stake', wf)

    def test_an_investment_is_recorded_at_the_truth_score_pushed_and_the_issue_closed(self):
        done, r = self.run_(stake(amount='200', number=21, login='ann'))
        self.assertEqual((done['did'], done['key'], done['kind'], done['side'], done['amount']), ('stake', 'a', 'invest', 'agree', 200.0))
        got = M.read(self.content)
        self.assertEqual(len(got), 1)
        self.assertEqual((got[0]['key'], got[0]['login'], got[0]['kind'], got[0]['side'], got[0]['amount'], got[0]['issue']), ('a', 'ann', 'invest', 'agree', 200.0, '21'))
        self.assertAlmostEqual(got[0]['price'], done['price']); self.assertAlmostEqual(done['price'], 0.5)
        self.assertTrue(r.ran('git', 'push'), 'the stake was not pushed')
        self.assertTrue(any('stakes.csv' in ' '.join(a) for a in r.ran('git', 'add')))
        self.assertFalse(any('pages.csv' in ' '.join(a) or 'edges.csv' in ' '.join(a) for a in r.ran('git', 'add')), 'a stake touched the tables a score is computed from')
        said = self.comment(r)
        self.assertIn('200.00 play dollars for', said); self.assertIn('at 0.50 a share, which buys 400.00 shares', said)
        self.assertIn('9,800.00 play dollars left', said); self.assertIn('no score reads it', said)
        self.assertTrue(r.ran('gh', 'issue', 'close'))

    def test_a_share_against_costs_the_rest_of_the_dollar(self):
        done, _ = self.run_(stake(side='against', amount='10'))
        self.assertEqual(done['side'], 'disagree'); self.assertAlmostEqual(done['price'], 0.5)

    def test_a_stake_adds_no_row_a_score_is_computed_from(self):
        def tables():
            out = {}
            for f in ('pages.csv', 'edges.csv', 'topics.csv'):
                with open(os.path.join(self.content, f), encoding='utf-8') as fh: out[f] = fh.read()
            return out
        before = tables()
        self.run_(stake(amount='200')); self.run_(stake(page='p1', kind='bet', amount='5', number=8))
        self.assertEqual(before, tables())

    def test_a_bet_goes_only_on_a_prediction(self):
        done, r = self.run_(stake(page='r1', kind='bet', amount='5'))
        self.assertEqual((done['did'], done['why']), ('nothing', 'not a prediction'))
        self.assertIn('invest in it instead', self.comment(r))
        self.assertEqual(M.read(self.content), [])
        done, r = self.run_(stake(page='p1', kind='bet', side='against', amount='5', number=9))
        self.assertEqual((done['did'], done['kind'], done['side'], done['price']), ('stake', 'bet', 'disagree', None))
        self.assertIn('does not happen', self.comment(r))
        self.assertEqual([(x['key'], x['kind'], x['price']) for x in M.read(self.content)], [('p1', 'bet', None)])

    def test_a_bet_on_a_score_opens_a_pool_at_the_score_the_page_has(self):
        import render_site as RS
        c = RS.Corpus(self.content, 'x'); score, n = c.score(c.tabs['a']), len(c.rows[1])
        done, r = self.run_(stake(kind='score', side='higher', amount='25', number=31, login='ann', title='Bet the Score ends higher: a'))
        self.assertEqual((done['did'], done['kind'], done['side'], done['amount'], done['price']), ('stake', 'score', 'agree', 25.0, None))
        got = M.read(self.content)
        self.assertEqual(len(got), 1)
        # the form was sent on 2026-09-09, so the pool is September's and settles on its last day
        self.assertEqual((got[0]['key'], got[0]['login'], got[0]['kind'], got[0]['side'], got[0]['due'], got[0]['rows']), ('a', 'ann', 'score', 'agree', '2026-09-30', n))
        self.assertAlmostEqual(got[0]['line'], score, places=6)
        said = self.comment(r)
        self.assertIn('25.00 play dollars that the Score of', said); self.assertIn(f'will be higher than {score:+.2f} on 2026-09-30', said)
        self.assertIn(f'{score:+.2f} is where the Score began the month', said); self.assertIn('written down once 2026-09-30 is over', said)
        self.assertIn('a seventh for every day it has stood', said); self.assertIn('You can win by arguing', said)
        self.assertIn(f'If the Score is exactly {score:+.2f}, every stake is returned.', said)
        self.assertIn('9,975.00 play dollars left', said); self.assertIn('no score reads it', said)
        self.assertTrue(r.ran('git', 'push')); self.assertTrue(r.ran('gh', 'issue', 'close'))
        self.assertTrue(all('stakes.csv' in ' '.join(a) for a in r.ran('git', 'add')), 'a bet on a Score touched something other than the ledger')

    def add_reason(self, key, words, who, day):
        pages, edges = IT.read_csv(self.content)[:2]
        topics = IT.read_topics(self.content)
        pages += [dict(key=key, kind='claim', text=words, parent='a')]
        edges += [dict(page='a', section='argument', side='agree', claim=key, extra=f'added_by: {who} | added: {day}')]
        IT.write_csv(pages, edges, self.content, topics=topics)

    def test_a_later_bet_joins_the_pool_at_its_line_and_whoever_posted_can_bet(self):
        self.run_(stake(kind='score', side='higher', amount='25', number=31, login='ann'))
        first = M.read(self.content)[0]
        # a reason is added to the page by cat, the day after the pool opened, and the Score moves
        self.add_reason('z9', 'Trees shade the bus stops.', 'cat', '2026-09-10')
        import render_site as RS
        c = RS.Corpus(self.content, 'x')
        self.assertNotAlmostEqual(c.score(c.tabs['a']), first['line'], places=3, msg='the Score did not move, so the copy below proves nothing')
        done, r = self.run_(stake(kind='score', side='lower', amount='40', number=32, login='bob'))
        self.assertEqual((done['did'], done['side']), ('stake', 'disagree'))
        second = next(x for x in M.read(self.content) if x['login'] == 'bob')
        self.assertEqual((second['due'], second['line'], second['rows']), (first['due'], first['line'], first['rows']), 'a later bet did not take the question its pool opened with')
        self.assertIn(f'will be lower than {first["line"]:+.2f} on 2026-09-30', self.comment(r))
        # cat has added to the page since the pool opened, and bets like anyone else: whoever posts can win
        done, r = self.run_(stake(kind='score', side='higher', amount='40', number=33, login='Cat'))
        self.assertEqual(done['did'], 'stake'); self.assertNotIn('cannot win', self.comment(r))
        self.assertEqual(sorted(x['login'] for x in M.read(self.content)), ['Cat', 'ann', 'bob'])

    def test_the_first_bet_of_a_month_records_the_score_the_month_began_at(self):
        """A reason filed on the 3rd is in the Score the page shows on the 9th and not in the one it began September at. The
        number to beat is the second, so it is the same whichever day of the month the first bet arrives."""
        import render_site as RS
        before = RS.Corpus(self.content, 'x'); began = M.shown(before.score(before.tabs['a']))
        self.add_reason('z8', 'Trees slow storm water.', 'dan', '2026-09-03')
        now = RS.Corpus(self.content, 'x')
        self.assertNotEqual(M.shown(now.score(now.tabs['a'])), began, 'the reason moved nothing, so this shows nothing')
        done, r = self.run_(stake(kind='score', side='higher', amount='25', number=61, login='dan'))
        self.assertEqual(done['did'], 'stake', 'an account was refused for having added a reason')
        self.assertAlmostEqual(M.read(self.content)[0]['line'], began, places=6)
        self.assertIn(f'will be higher than {began:+.2f} on 2026-09-30', self.comment(r))

    def test_a_bet_is_refused_after_the_fifteenth_and_told_when_the_next_open(self):
        for day, taken in (('2026-09-01', True), ('2026-09-15', True), ('2026-09-16', False), ('2026-09-30', False)):
            ev = stake(kind='score', side='higher', amount='5', number=70 + int(day[-2:])); ev['issue']['created_at'] = day + 'T10:00:00Z'
            done, r = self.run_(ev)
            self.assertEqual(done['did'] == 'stake', taken, day)
        self.assertEqual(done['why'], 'bets closed')
        said = self.comment(r)
        self.assertIn('Bets on a Score are taken from the 1st to the 15th of a month', said); self.assertIn('The next bets open on 2026-10-01', said)
        self.assertIn('Nothing was recorded', said)
        self.assertEqual(len(M.read(self.content)), 2)

    def test_a_bet_on_a_score_goes_on_a_belief_or_a_claim_and_comes_out_of_the_same_money(self):
        done, r = self.run_(stake(page='i1', kind='score', side='higher', amount='5'))
        self.assertEqual((done['did'], done['why']), ('nothing', 'not a claim'))
        self.assertIn('A bet on a Score goes on a belief or a claim', self.comment(r))
        self.assertEqual(self.run_(stake(page='r1', kind='score', side='lower', amount='5', number=40))[0]['did'], 'stake', 'a claim page takes no bet on its Score')
        self.run_(stake(amount='9990', number=41))
        done, r = self.run_(stake(kind='score', side='higher', amount='10', number=42))
        self.assertEqual((done['did'], done['why']), ('nothing', 'not enough left'))

    def test_shares_are_sold_back_at_todays_price_and_the_money_can_be_staked_again(self):
        self.run_(stake(amount='200', number=1))
        done, r = self.run_(stake(kind='sell', amount='50', number=2, title='Sell shares for: a'))
        self.assertEqual((done['did'], done['kind'], done['side'], done['amount']), ('stake', 'sell', 'agree', 50.0))
        said = self.comment(r)
        self.assertIn('Sold: 50.00 play dollars of your shares for', said); self.assertIn('They cost you 50.00, so you made 0.00', said)
        self.assertIn('9,850.00 play dollars to stake', said)
        done, r = self.run_(stake(kind='sell', amount='all', number=3))
        self.assertEqual(done['amount'], 150.0)
        self.assertIn('10,000.00 play dollars to stake', self.comment(r))
        book = M.Book(M.read(self.content), lambda k: 0.5)
        self.assertEqual(book.invested('a')['people'], 0)
        self.assertEqual([x['kind'] for x in sorted(M.read(self.content), key=lambda x: int(x['issue']))], ['invest', 'sell', 'sell'])
        self.assertTrue(all(x['price'] == 0.5 for x in M.read(self.content)))

    def test_nothing_is_sold_that_is_not_held(self):
        done, r = self.run_(stake(kind='sell', amount='all'))
        self.assertEqual((done['did'], done['why']), ('nothing', 'nothing held'))
        self.run_(stake(amount='100', number=1))
        done, r = self.run_(stake(kind='sell', side='against', amount='all', number=2))
        self.assertEqual(done['why'], 'nothing held', 'shares for a claim were sold as shares against it')
        done, r = self.run_(stake(kind='sell', amount='500', number=3))
        self.assertEqual(done['why'], 'more than held')
        self.assertIn('are worth 100.00', self.comment(r)); self.assertIn('Type all', self.comment(r))
        done, r = self.run_(stake(kind='sell', amount='all', number=4, login='bob'))
        self.assertEqual(done['why'], 'nothing held', 'one account sold another account\'s shares')
        self.assertEqual([x['kind'] for x in M.read(self.content)], ['invest'])

    def test_shares_are_bought_in_a_claim_and_not_in_an_interest(self):
        done, _ = self.run_(stake(page='i1'))
        self.assertEqual((done['did'], done['why']), ('nothing', 'not a claim'))

    def test_an_account_cannot_stake_more_than_it_has_left(self):
        done, r = self.run_(stake(amount='9000', number=1))
        self.assertEqual(done['did'], 'stake')
        done, r = self.run_(stake(amount='2000', number=2))
        self.assertEqual((done['did'], done['why']), ('nothing', 'not enough left'))
        self.assertIn('1,000.00 left', self.comment(r))
        self.assertEqual(len(M.read(self.content)), 1)
        self.assertEqual(self.run_(stake(amount='2000', number=3, login='bob'))[0]['did'], 'stake', 'one account\'s spending limited another\'s')

    def test_a_stake_is_corrected_on_the_day_it_is_made_and_stands_after_that(self):
        """An edit sent on a later day would price shares again at that day's price, move a bet into another month's
        pool, or take a bet back out of a pool once it was clear which way it was going. So it changes nothing."""
        def later(ev, day='2026-10-05'):
            ev['issue']['updated_at'] = day + 'T09:00:00Z'
            return ev
        self.run_(stake(amount='100', number=50))
        self.run_(stake(page='p1', kind='bet', amount='20', number=51))
        self.run_(stake(kind='score', side='higher', amount='30', number=52))
        before = M.read(self.content)
        self.assertEqual(len(before), 3)
        for ev in (later(stake(amount='500', number=50)),                                  # more shares, at a later day's price
                   later(stake(page='b', amount='20', number=51)),                         # a bet turned into shares somewhere else
                   later(stake(kind='score', side='lower', amount='30', number=52)),       # the other side, a week on
                   later(stake(kind='score', side='lower', amount='30', number=52), '2026-11-02'),   # or the next month's pool
                   later(stake(page='nope', number=52))):                                  # whatever the edit says
            done, r = self.run_(ev)
            self.assertEqual((done['did'], done['why']), ('nothing', 'stake stands'))
            said = self.comment(r)
            self.assertIn('already recorded a stake on 2026-09-09', said); self.assertIn('after that it stands', said)
            self.assertNotIn('submit it again', said, 'the reply tells the sender to send again a form that will be refused again')
            self.assertFalse(r.ran('git', 'push'))
            self.assertEqual(M.read(self.content), before, 'an edit on a later day changed the ledger')
        # the same day, an edit is a correction: the bet changes side and stays in the pool it opened
        done, _ = self.run_(stake(kind='score', side='lower', amount='35', number=52))
        self.assertEqual((done['did'], done['side'], done['amount']), ('stake', 'disagree', 35.0))
        mine = [x for x in M.read(self.content) if x['issue'] == '52']
        self.assertEqual([(x['side'], x['amount'], x['due']) for x in mine], [('disagree', 35.0, '2026-09-30')])
        self.assertEqual(len(M.read(self.content)), 3)

    def test_an_edited_issue_replaces_its_stake_and_is_checked_against_what_it_frees(self):
        self.run_(stake(amount='9000', number=4))
        done, _ = self.run_(stake(amount='9500', number=4))
        self.assertEqual(done['did'], 'stake', 'the edit was refused for money its own first version had spent')
        self.assertEqual([r['amount'] for r in M.read(self.content)], [9500.0])

    def test_the_sender_is_told_how_a_stake_is_corrected_and_that_it_stands_where_the_correction_cannot_be_taken(self):
        for n, ev in enumerate((stake(amount='100', number=61), stake(kind='sell', amount='30', number=62), stake(page='p1', kind='bet', amount='5', number=63), stake(kind='score', side='higher', amount='25', number=64))):
            self.assertIn('edit this issue before the day ends in UTC', self.comment(self.run_(ev)[1])); before = M.read(self.content); self.assertEqual(len(before), n + 1)
            ev['issue'].update(state='closed', body=re.sub(r'(?s)(### Amount\n\n).*', r'\1lots', ev['issue']['body'])); done, r = self.run_(ev)
            self.assertEqual((done['did'], done['why'], M.read(self.content)), ('nothing', 'bad amount', before)); self.assertIn('the stake this form recorded before still counts', self.comment(r))

    def test_what_cannot_be_taken_is_answered_and_closed_not_failed(self):
        for kw, why in ((dict(page='nope'), 'unknown page'), (dict(kind='loan'), 'unknown kind'), (dict(side='maybe'), 'unknown side'),
                        (dict(amount='lots'), 'bad amount'), (dict(amount='0'), 'bad amount'), (dict(amount='-5'), 'bad amount')):
            done, r = self.run_(stake(**kw))
            self.assertEqual((done['did'], done['why']), ('nothing', why))
            self.assertIn('Nothing was recorded', self.comment(r))
            self.assertTrue(any('not planned' in a for a in r.ran('gh', 'issue', 'close')))
            self.assertFalse(r.ran('git', 'push'))
        self.assertEqual(M.read(self.content), [])

    def grow(self):
        """A finding with a named source and a reason are filed on a, so its truth and its Score are others from here on."""
        pages, edges = IT.read_csv(self.content)[:2]; topics = IT.read_topics(self.content); was = self.of_a()
        pages += [dict(key='z7', kind='claim', text='Planted blocks measured two degrees cooler.', parent='a', etype='statistics', erq='1', erp='90'), dict(key='z9', kind='claim', text='Trees shade the bus stops.', parent='a')]
        edges += [dict(page='a', section='evidence', side='agree', claim='z7', source='City survey, 2025'), dict(page='a', section='argument', side='agree', claim='z9')]
        IT.write_csv(pages, edges, self.content, topics=topics)
        self.assertTrue(all(M.shown(x) != M.shown(y) for x, y in zip(was, self.of_a())), 'the page reads as it did, so the test shows nothing')

    def of_a(self):
        import render_site as RS
        c = RS.Corpus(self.content, 'x'); return c.truth(c.tabs['a']), c.score(c.tabs['a'])

    def test_a_form_read_again_later_leaves_what_it_recorded(self):
        """The run that recorded it ended in an error afterwards and was started again, maybe days later. The shares took that day's price, and a pool
        opened again at that day's Score, so a bet was held to another number than the one its sender had been told."""
        forms = [stake(amount='100', number=61), stake(kind='score', side='higher', amount='25', number=62), stake(page='p1', kind='bet', side='against', amount='5', number=63), stake(kind='sell', amount='30', number=64)]
        for ev in forms: self.assertEqual(self.run_(ev)[0]['did'], 'stake')
        before = M.read(self.content); self.grow()
        for day in ('2026-09-09', '2026-10-08'):
            with mock.patch.object(K, 'today', lambda: day):
                for ev, what in zip(forms, ('100.00 play dollars for [Cities should plant more trees.]', '25.00 play dollars that the Score of [Cities should plant more trees.]', '5.00 play dollars that [Planted blocks will read cooler within five years.]', '30.00 play dollars of your shares for [Cities')):
                    done, r = self.run_(ev); self.assertEqual((done['did'], done['why']), ('nothing', 'already recorded'))
                    self.assertIn(f'Recorded on 2026-09-09, and it stands as it was recorded then: {what}', self.comment(r)); self.assertTrue(r.ran('gh', 'issue', 'close')); self.assertFalse(r.ran('git', 'push'))
        self.assertEqual(M.read(self.content), before, 'read again, a form moved what it had recorded')
        self.assertIn('will be higher on 2026-09-30 than the number its page gives for that day', self.comment(self.run_(forms[1])[1]))

    def test_a_sale_of_all_is_read_again_on_its_own_day_and_stands_after_it(self):
        """What all comes to is not in the form. On the day of the sale it can still be a correction of an amount, and after that day the form was read before."""
        self.run_(stake(amount='100', number=61)); self.run_(stake(kind='sell', amount='40', number=62)); every = stake(kind='sell', amount='all', number=62)
        with mock.patch.object(K, 'today', lambda: '2026-09-09'): self.assertEqual((self.run_(every)[0]['did'], [x['amount'] for x in M.read(self.content)]), ('stake', [100.0, 100.0]))
        before = M.read(self.content); self.grow()
        with mock.patch.object(K, 'today', lambda: '2026-10-08'): done, r = self.run_(every)
        self.assertEqual((done['did'], done['why'], M.read(self.content)), ('nothing', 'already recorded', before)); self.assertIn('100.00 play dollars of your shares for', self.comment(r))

    def test_two_first_bets_at_once_are_in_one_pool_with_one_number(self):
        """Both runs read the tables while the page had no pool. The second to land wrote a number and a version of its own into the pool the first
        had opened, and told its sender a number the pool did not go by."""
        ann = dict(srow('a', 'ann', 'agree', 25, 31, due='2026-09-30', line=-3.21, rows=2, date='2026-09-09'), commit='a' * 40, opened='2026-09-08'); test = self
        class Landed(Runner):
            def __call__(self, args, cwd=None):
                if args[:3] == ['git', 'reset', '--hard']: M.write(test.content, [ann])          # what the branch holds by now
                return super().__call__(args, cwd)
        r = Landed(fail={('git', 'push'): 1, ('git', 'pull'): 1}, say={('git', 'rev-parse', 'HEAD'): 'b' * 40})
        done = K.process(stake(kind='score', side='lower', amount='40', number=32, login='bob'), content=self.content, run=r, root=self.root)
        self.assertEqual((done['did'], len(r.ran('git', 'push')), len(r.ran('git', 'reset', '--hard'))), ('stake', 2, 1))
        self.assertEqual([(x['login'], x['side'], x['line'], x['rows'], x['commit'], x['opened']) for x in M.read(self.content)], [(who, side, -3.21, 2, 'a' * 40, '2026-09-08') for who, side in (('ann', 'agree'), ('bob', 'disagree'))])
        self.assertIn('will be lower than -3.21 on 2026-09-30', self.comment(r))

    def test_a_push_rejected_once_is_rebased_and_lands(self):
        done, r = self.run_(stake(amount='10'), fail={('git', 'push'): 1})
        self.assertEqual(done['did'], 'stake')
        self.assertEqual(len(r.ran('git', 'push')), 2)
        self.assertEqual(len(M.read(self.content)), 1)


if __name__ == '__main__':
    unittest.main()
