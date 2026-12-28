"""Play money on the site: shares in a belief, bets on a prediction, and bets on a Score. Shown, and read by no score.

The site is named after a stock exchange, and until now nothing on it could be bought. This file is the ledger and
its arithmetic. It follows the one absolute rule the market layer in the app already runs under
(docs/MARKET_LAYER_SPEC.md, "The Firewall"): data flows one way. The scorer publishes scores and the market reads
them; nothing here is read by a scorer, so a billion play dollars on a false claim moves its truth score by nothing.
test_market.py holds the site to that the way test_render.py holds it to "a vote never moves a score".

Three different things can be done with play money, and they are kept apart because they are different questions.

INVESTING is buying shares in a claim, with no end date.

    price of a share for       the claim's truth score, in play dollars (0.62 buys one share for 0.62)
    price of a share against   1 - the truth score
    shares bought              amount / price on the day, and the price paid is written in the ledger
    worth today                shares x today's price
    sold back                  any part of a holding, at the day's price; what was paid for the shares sold is the
                               same part of what the holding cost, and the difference is the gain or the loss

    The price is set by the argument and by nothing else. Money does not move it, so nobody can buy a higher
    price with volume, and the only way to make a holding worth more is for the claim's score to move: by a
    better reason, a finding, or a refutation of something already listed. (A change in how truth scores are counted
    can move it too, and nothing leaves that out of a share as it is left out of a bet on a Score.) A share for and a share against
    always cost one play dollar together and are always worth one play dollar together, so holding both gains
    nothing; the gain is in being right about which way the argument will go before it goes there.

BETTING is putting money on whether a dated prediction comes true. It ends.

    the pool                   everything staked on the prediction, on both sides
    settled                    when an outcome is recorded on the prediction's page (predictions.py): it came
                               true, or it did not
    paid out                   the whole pool goes to the side that was right, split in proportion to what each
                               person put in; if nobody backed the side that was right, every stake is returned

    This is a pool, the way a racetrack runs one, because a pool needs nobody to set odds and cannot run out
    of money. The odds are whatever the money says, and they are printed beside what the analysis says so the
    two can be compared, exactly as votes are.

BETTING ON A SCORE is putting money on which way a belief's or a claim's Score will move in one calendar month
(the owner, December 2026: "allowing people to bet on if a score is going to go up or down", and then: "we end all
bets by the end of that month", "people would be betting on whether, given the existing algorithms, page design, and
other factors, the score will go up or not"). Every day here is a UTC day.

    the question               will the page's Score end the month higher than it began it?
    the line                   the Score as the month began: everything filed before the 1st, counted when the pool's
                               first bet is recorded (filed_before), so it is the same number whoever opens the pool
    bets are taken             from the 1st to the 15th (LAST_BET). A bet on the last day would be placed with the answer
                               nearly known, and would take a share from the people who bet before it was
    settles                    on the last day of the month (due_of), so every bet placed on one page in one month
                               is one pool
    the Score on that day      everything filed by the end of the day, each entry counted by how long it has stood:
                               a seventh for each day, in full after seven (stood, FULL). An entry posted on the last day
                               counts a seventh, so the other side has had time to answer whatever the bet is paid on.
                               A recorded outcome of a prediction is not weighed by days: what happened is
                               not an argument waiting for an answer.
                               Recorded the day after in content/marks.csv by marks.py: a build cannot write it
                               down, and by the next build the Score may have moved again
    paid out                   the whole pool goes to the side that was right, in proportion: with H on higher and W on
                               lower, a play dollar on higher pays (H + W) / H. H / (H + W) is the pool's own forecast
                               that the Score rises, p. Somebody who thinks the chance is q expects q / p - 1 on each
                               dollar, so a bet pays only for being more right than the pool. Every stake is returned
                               when the Score is where the line was, to the two decimals a page shows, when nobody
                               backed the right side, or when the page was gone on the day
    the rule for the month     how a Score is counted changes on the 1st and at no other time (next_rule.py holds the
                               change proposed for next month, shown beside every Score from the 15th). Should one
                               change inside a month all the same, it moves the line as far as it moves the Score
                               (recount.py), so a pool is decided by what was filed
    whoever posts can win      the owner, December 2026: "Posters can win. That is the whole point. To motivate people
                               on both sides of the issue to have a reason to punch holes in bad arguments, to do the
                               work of detailed analysis." An account that bets and then files the reason that moves
                               the Score is paid like any other. What keeps a last-minute entry from deciding a pool
                               is the seven days, and what keeps a bad one from deciding it is the other side, which
                               has money on answering it
    play money                 and only play money, until the site is steady enough (READY): the owner, the same day,
                               of real money on a Score, "we only allowed betting on those beliefs that met certain
                               criteria for stability, number of users, number of arguments"

Every GitHub account starts with START play dollars. It is not real money and nothing can be withdrawn. The
ledger is one table, content/stakes.csv, one row per stake, written by intake.py from the stake form and read in
the order the issues were opened, because a sale can only sell what was bought before it:

    key      the page: a belief or claim for an investment or a sale, a prediction's page for a bet
    login    the GitHub account
    kind     invest, sell, bet, or score for a bet on a Score
    side     agree (for) or disagree (against); for a sale, which holding is being sold; for a bet on a Score,
             agree is that the Score ends higher than the line and disagree that it ends lower
    amount   play dollars put in; for a sale, play dollars taken out
    price    for an investment or a sale, what one share cost that day; empty for a bet
    issue    the issue the form opened, so an edited issue replaces its own row and never adds a second
    date     the day it was recorded
    due      for a bet on a Score, the day its pool settles
    line     for a bet on a Score, the Score its pool asks about
    rows     for a bet on a Score, how many rows the edges table held when its pool opened. Rows are only ever
             appended, so whatever sits at or past that count was added after the pool opened
    commit   for a bet on a Score, the version of the tables the line was counted from
    opened   for a bet on a Score, the day its pool's first bet was recorded. Later bets copy it with the three before it

The Scores that settle those bets are a second table, content/marks.csv, one row per pool, written by marks.py:

    key      the page
    due      the day the pool settles
    score    the page's Score as the tables stood when the day was over; empty when the page was gone
    taken    the day it was written down
"""
import csv, datetime, os, re

import ledger as LEDGER

STAKE_COLS = ['key', 'login', 'kind', 'side', 'amount', 'price', 'issue', 'date', 'due', 'line', 'rows', 'commit', 'opened']
MARK_COLS = ['key', 'due', 'score', 'taken']
KINDS = ('invest', 'sell', 'bet', 'score')
PRICED = ('invest', 'sell')   # the kinds that happen at a price, which the ledger keeps beside the amount
ON_SCORE = 'score'            # a bet on which way a Score moves, which carries its pool's day, line and row count
OF_A_POOL = ('due', 'line', 'rows', 'commit', 'opened')      # the cells no other kind has anything in
GONE = 'gone'                 # what a mark reads when the page was not there on the day: every stake goes back
DUST = 0.005                  # less than half a cent of a holding left after a sale is sold with it
SIDES = ('agree', 'disagree')
START = 10000.0       # play dollars every account begins with, the figure the app's play-money accounts use
MIN_STAKE = 1.0       # the smallest stake the form takes
LAST_BET = 15         # the last day of a month a bet on a Score is taken
FULL = 7              # the days an entry has to stand to count in full in the Score a pool is paid on
# What a page has to show before its Score is offered to an exchange that takes real money: the accounts that have filed
# on it or beneath it, the most any one of them may have filed, the entries filed, and the monthly pools on it that have
# been paid in play money. The numbers are this site's judgment, and the method page says so.
READY = dict(people=25, share=0.25, entries=50, pools=3)
COMMIT = re.compile(r'[0-9a-f]{40}|[0-9a-f]{64}')       # a version of the tables, by its name in the repository


def path_of(content):
    return os.path.join(content, 'stakes.csv')


def marks_path(content):
    return os.path.join(content, 'marks.csv')


def _day(v):
    try: return datetime.date.fromisoformat(str(v).strip()[:10])
    except ValueError: return None


def due_of(date):
    """The day a bet on a Score placed on `date` settles: the last day of that month. Every bet of one month is then one
    pool with one line and one day."""
    d = _day(date) if not isinstance(date, datetime.date) else date
    return (d.replace(day=28) + datetime.timedelta(days=4)).replace(day=1) - datetime.timedelta(days=1)


def first_of(date):
    """The first day of the month `date` is in, which is the day its pools open."""
    d = _day(date) if not isinstance(date, datetime.date) else date
    return d.replace(day=1)


def takes_bets(date):
    """Whether a bet on a Score is taken on `date`: from the 1st to the 15th."""
    d = _day(date) if not isinstance(date, datetime.date) else date
    return d.day <= LAST_BET


def opens_next(date):
    """The first day of the month after the one `date` is in."""
    return due_of(date) + datetime.timedelta(days=1)


def stood(added, day):
    """How much of its weight an entry added on `added` counts for in the Score written down for `day`: a seventh for each
    day it has stood, the day it was added and `day` both counted, and all of it from the seventh. An entry with no day
    recorded was there before days were, and counts in full."""
    a, d = _day(added or ''), _day(day) if not isinstance(day, datetime.date) else day
    if a is None: return 1.0
    return min(1.0, max(0, (d - a).days + 1) / FULL)


def standing_on(day):
    """stood() for one day, as a Corpus takes it (render_site.Corpus.stands)."""
    return lambda added: stood(added, day)


def filed_before(day):
    """What a Corpus is given to count only what was filed before `day`: the Score a month began at."""
    d = _day(day) if not isinstance(day, datetime.date) else day
    return lambda added: 0.0 if (_day(added or '') or datetime.date.min) >= d else 1.0


def ready(people, most, entries, pools):
    """Whether a page meets READY, as (met, what is short in words). `most` is the largest share of its entries one account filed."""
    short = []
    if people < READY['people']: short.append(f'{people} of {READY["people"]} accounts filing')
    if most > READY['share']: short.append(f'one account filed {most:.0%}, over {READY["share"]:.0%}')
    if entries < READY['entries']: short.append(f'{entries} of {READY["entries"]} entries')
    if pools < READY['pools']: short.append(f'{pools} of {READY["pools"]} monthly pools paid')
    return not short, short


def shown(score):
    """A Score to the two decimals a page shows, which is what a line is compared at: a move nobody could see on the
    page is no move."""
    return float(f'{float(score):.2f}') + 0.0


def _num(v):
    try: x = float(str(v).replace(',', '').replace('$', '').strip())
    except (TypeError, ValueError): return None
    return x if x == x and x not in (float('inf'), float('-inf')) else None


def _stake(d):
    r = {c: (d.get(c) or '').strip() for c in STAKE_COLS}
    amount, price = _num(r['amount']), _num(r['price'])
    if not (r['key'] and r['login'] and r['kind'] in KINDS and r['side'] in SIDES and amount and amount > 0): return None
    if r['kind'] in PRICED and not (price and 0 < price < 1) or _day(r['date']) is None or r['issue'] and not r['issue'].isdecimal(): return None
    if any(r[c] for c in (() if r['kind'] in PRICED else ('price',)) + (() if r['kind'] == ON_SCORE else OF_A_POOL)): return None
    r['amount'] = amount; r['price'] = price if r['kind'] in PRICED else None
    if r['kind'] == ON_SCORE:
        due, line = _day(r['due']), _num(r['line'])
        if due is None or line is None or not r['rows'].isdecimal() or r['commit'] and not COMMIT.fullmatch(r['commit']) or r['opened'] and _day(r['opened']) is None: return None
        r['due'] = due.isoformat(); r['line'] = line; r['rows'] = int(r['rows'])
        r['commit'] = r['commit'] or None; r['opened'] = r['opened'] or r['date']
    else:
        r['due'] = r['line'] = r['rows'] = r['commit'] = r['opened'] = None
    return r


def read(content):
    """The ledger as rows with numbers for numbers. A row that names no page, no account, a kind or side the
    ledger does not have, or an amount that is not a positive number is left out (ledger.py), and so is one with a
    cell intake would not have written so, a cell its kind has no use for among them."""
    return LEDGER.read(path_of(content), _stake) if content else []


def _mark(d):
    key, due, score = (d.get('key') or '').strip(), _day(d.get('due') or ''), (d.get('score') or '').strip()
    if not key or due is None or score and _num(score) is None: return None
    return (key, due.isoformat()), _num(score) if score else GONE


def read_marks(content):
    """{(key, due): the Score recorded for that day, or GONE}. A row with no page, no day, or a score that is not a
    number is left out."""
    return dict(LEDGER.read(marks_path(content), _mark)) if content else {}


def write_marks(content, marks, taken):
    """`marks` as read_marks gives them, `taken` {(key, due): the day it was written down}. Rows already in the file keep the day
    they have."""
    was, kept = {}, LEDGER.unread(marks_path(content), _mark)
    if os.path.exists(marks_path(content)):
        with open(marks_path(content), newline='', encoding='utf-8') as fh:
            was = {((d.get('key') or '').strip(), (d.get('due') or '').strip()[:10]): (d.get('taken') or '').strip() for d in csv.DictReader(fh)}
    with open(marks_path(content), 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(MARK_COLS)
        for (key, due), v in sorted(marks.items(), key=lambda kv: (kv[0][1], kv[0][0])):
            w.writerow([key, due, '' if v == GONE else f'{float(v):.6f}', was.get((key, due)) or taken.get((key, due), '')])
        fh.write(kept)


def due_unmarked(rows, marks, today):
    """The pools on a Score whose day is over and whose Score nobody has written down yet, oldest first."""
    today = _day(today) if not isinstance(today, datetime.date) else today
    return sorted({(r['key'], r['due']) for r in rows if r['kind'] == ON_SCORE and _day(r['due']) < today and (r['key'], r['due']) not in marks},
                  key=lambda kd: (kd[1], kd[0]))


def in_order(rows):
    """The ledger in the order the issues were opened, whatever order the file has them in."""
    return [r for _, r in sorted(enumerate(rows), key=lambda ir: (_issue_order(ir[1]), ir[0]))]


def opened_by(rows):
    """{(key, due): a bet that says how the pool opened}. Every bet in a pool carries its line, its row count, its version and the
    day it opened, and the first form sent in is the one read, whatever another row says."""
    out = {}
    for r in in_order(rows):
        if r['kind'] == ON_SCORE: out.setdefault((r['key'], r['due']), r)
    return out


def write(content, rows):
    kept = LEDGER.unread(path_of(content), _stake)
    with open(path_of(content), 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=STAKE_COLS, lineterminator='\n')
        w.writeheader()
        for r in sorted(rows, key=lambda r: (r['key'], _issue_order(r), r['login'])):
            row = {c: ('' if r.get(c) is None else r.get(c)) for c in STAKE_COLS}
            row['amount'] = _plain(r['amount']); row['price'] = '' if r.get('price') in (None, '') else f'{float(r["price"]):.6f}'
            row['line'] = '' if r.get('line') in (None, '') else f'{float(r["line"]):.6f}'
            w.writerow(row)
        fh.write(kept)


def _issue_order(r):
    n = str(r.get('issue') or '')
    return (0, int(n)) if n.isdigit() else (1, 0)


def _plain(v):
    v = float(v)
    return str(int(v)) if v == int(v) else f'{v:.2f}'


def record(rows, key, login, kind, side, amount, price, issue, date, due=None, line=None, opened_at=None, commit=None, opened=None):
    """One row per issue: a form that is edited and read again replaces the stake it made the first time, so a
    typo corrected is not a second purchase. Stakes from different issues all stand, because each is a purchase.
    A bet on a Score also carries its pool's day, its line, the row count and the version of the tables it opened at, and the
    day it opened, which is the bet's own when it opens the pool."""
    kept = [r for r in rows if str(r.get('issue') or '') != str(issue)]
    on = kind == ON_SCORE
    kept.append({'key': key, 'login': login, 'kind': kind, 'side': side, 'amount': float(amount),
                 'price': float(price) if kind in PRICED else None, 'issue': str(issue), 'date': date,
                 'due': str(due) if on else None, 'line': float(line) if on else None, 'rows': int(opened_at) if on else None,
                 'commit': commit or None if on else None, 'opened': str(opened or date) if on else None})
    return kept


def _who(login):
    """An account as it is compared: GitHub treats a login as the same whatever its capitals."""
    return str(login or '').strip().lstrip('@').lower()


def price(truth, side='agree'):
    """What one share costs, in play dollars: the truth score for a share for, the rest of the dollar for a share
    against. A truth score is strictly between 0 and 1 (score_reference: the starting vote is always in the
    denominator), so neither price is ever zero."""
    return truth if side == 'agree' else 1.0 - truth


class Book:
    """The ledger added up against today's scores.

    truth_of(key) is the page's truth score now, or None when the page is not in this build (a stake on a page
    that has since been merged away is kept in the ledger and counted at what was paid, never dropped).
    settled_of(key) is 'agree' when a prediction came true, 'disagree' when it did not, and None while no
    outcome is recorded. mark_of(key, due) is the Score recorded for the day a pool on a Score settles (GONE when
    the page was not there), or None while nothing is recorded. left_out_of(key, due, commit) is
    how far changes in how Scores are counted have moved the page's Score since the pool opened from that version (recount.py). All
    four are passed in so this file reads no tables and can be checked on its own."""

    def __init__(self, rows, truth_of, settled_of=None, mark_of=None, left_out_of=None):
        self.rows = list(rows)
        settled_of = settled_of or (lambda key: None)
        mark_of = mark_of or (lambda key, due: None)
        left_out_of = left_out_of or (lambda key, due, commit: 0.0)
        opening = opened_by(self.rows)
        self.holdings = {}      # key -> side -> {'paid', 'shares', 'worth', 'people'}: what is held now, sales taken out
        self.pools = {}         # key -> {'agree', 'disagree', 'people', 'settled', 'paid_out': {login: amount}}
        self.accounts = {}      # login -> what it bought, sold, holds, has at stake, won and lost, its cash and its worth
        self.positions = {}     # (login, key, side) -> {'shares', 'cost'}
        self.lines = {}         # (key, due) -> a pool on a Score: its line, each side, who is in it, how it settled
        # in the order the issues were opened: a sale sells only what was bought before it
        for r in in_order(self.rows):
            a = self.accounts.setdefault(r['login'], dict(bought=0.0, sold=0.0, realized=0.0, holdings_cost=0.0, holdings_worth=0.0,
                                                          at_stake=0.0, won=0.0, lost=0.0, returned=0.0))
            if r['kind'] == 'invest':
                p = self.positions.setdefault((r['login'], r['key'], r['side']), dict(shares=0.0, cost=0.0))
                p['shares'] += r['amount'] / r['price']; p['cost'] += r['amount']; a['bought'] += r['amount']
            elif r['kind'] == 'sell':
                p = self.positions.get((r['login'], r['key'], r['side']))
                if not p or p['shares'] <= 0: continue      # nothing held, so nothing was sold whatever the row says
                proceeds = min(r['amount'], p['shares'] * r['price'])
                shares = proceeds / r['price']
                if (p['shares'] - shares) * r['price'] < DUST: shares = p['shares']
                cost = p['cost'] * shares / p['shares']
                p['shares'] -= shares; p['cost'] -= cost
                a['sold'] += proceeds; a['realized'] += proceeds - cost
            elif r['kind'] == ON_SCORE:
                first = opening[r['key'], r['due']]; left_out = left_out_of(r['key'], r['due'], first.get('commit'))
                p = self.lines.setdefault((r['key'], r['due']), dict(
                    key=r['key'], due=r['due'], line=first['line'], line_now=shown(shown(first['line']) + left_out), left_out=left_out,
                    opened_at=first['rows'], opened=first.get('opened') or first['date'], commit=first.get('commit'), agree=0.0, disagree=0.0,
                    people=set(), settled=None, mark=None, paid_out={}, stakes=[]))
                p[r['side']] += r['amount']; p['people'].add(r['login']); p['stakes'].append(r)
            else:
                p = self.pools.setdefault(r['key'], dict(agree=0.0, disagree=0.0, people=set(), settled=None, paid_out={}, stakes=[]))
                p[r['side']] += r['amount']; p['people'].add(r['login']); p['stakes'].append(r)
        for (login, key, side), p in self.positions.items():
            if p['shares'] <= 0: continue
            t = truth_of(key)
            worth = p['shares'] * price(t, side) if t is not None else p['cost']
            p['worth'] = worth
            h = self.holdings.setdefault(key, {s: dict(paid=0.0, shares=0.0, worth=0.0, people=set()) for s in SIDES})[side]
            h['paid'] += p['cost']; h['shares'] += p['shares']; h['worth'] += worth; h['people'].add(login)
            self.accounts[login]['holdings_cost'] += p['cost']; self.accounts[login]['holdings_worth'] += worth
        for key, p in self.pools.items():
            p['settled'] = settled_of(key)
            total = p['agree'] + p['disagree']
            for r in p['stakes']:
                a = self.accounts[r['login']]
                if p['settled'] is None:
                    a['at_stake'] += r['amount']
                elif p[p['settled']] <= 0:
                    # nobody backed the side that was right, so there is nobody to pay and every stake goes back
                    a['returned'] += r['amount']; p['paid_out'][r['login']] = p['paid_out'].get(r['login'], 0.0) + r['amount']
                elif r['side'] == p['settled']:
                    got = r['amount'] * total / p[p['settled']]
                    a['won'] += got - r['amount']; p['paid_out'][r['login']] = p['paid_out'].get(r['login'], 0.0) + got
                else:
                    a['lost'] += r['amount']
        for (key, due), p in self.lines.items():
            mark = p['mark'] = mark_of(key, due)
            if mark is None: won = None
            elif mark == GONE: won = 'returned'
            else:
                at, line = shown(mark), p['line_now']
                won = 'agree' if at > line else 'disagree' if at < line else 'returned'
            if won in SIDES and p[won] <= 0: won = 'returned'      # nobody backed the side that was right, so there is nobody to pay
            payable = p[won] if won in SIDES else 0.0
            p['settled'] = won
            lost = p['disagree' if won == 'agree' else 'agree'] if won in SIDES else 0.0
            for r in p['stakes']:
                a = self.accounts[r['login']]
                if won is None:
                    a['at_stake'] += r['amount']
                elif won == 'returned':
                    a['returned'] += r['amount']; p['paid_out'][r['login']] = p['paid_out'].get(r['login'], 0.0) + r['amount']
                elif r['side'] == won:
                    got = r['amount'] + r['amount'] * lost / payable
                    a['won'] += got - r['amount']; p['paid_out'][r['login']] = p['paid_out'].get(r['login'], 0.0) + got
                else:
                    a['lost'] += r['amount']
        for a in self.accounts.values():
            a['cash'] = START - a['bought'] + a['sold'] - a['at_stake'] - a['lost'] + a['won']
            a['net'] = a['cash'] + a['holdings_worth'] + a['at_stake']

    def held(self, login, key, side):
        """What one account holds on one side of one page now: its shares and what they cost."""
        p = self.positions.get((login, key, side))
        return dict(shares=p['shares'], cost=p['cost']) if p and p['shares'] > 0 else dict(shares=0.0, cost=0.0)

    def invested(self, key):
        """Money in a page now, for and against (what was sold is out), and what those holdings are worth at
        today's price."""
        h = self.holdings.get(key)
        if not h: return dict(agree=0.0, disagree=0.0, worth_agree=0.0, worth_disagree=0.0, people=0)
        return dict(agree=h['agree']['paid'], disagree=h['disagree']['paid'], worth_agree=h['agree']['worth'],
                    worth_disagree=h['disagree']['worth'], people=len(h['agree']['people'] | h['disagree']['people']))

    def pool(self, key):
        """The money on a prediction: each side, the share of the pool saying it will come true (None while the
        pool is empty, because an empty pool says nothing), and how it settled."""
        p = self.pools.get(key)
        if not p: return dict(agree=0.0, disagree=0.0, total=0.0, share=None, people=0, settled=None)
        total = p['agree'] + p['disagree']
        return dict(agree=p['agree'], disagree=p['disagree'], total=total, share=(p['agree'] / total) if total else None,
                    people=len(p['people']), settled=p['settled'])

    def line(self, key, due):
        """One pool on a Score: the line it opened at, where a change in how Scores are counted has moved it (line_now, which is
        what the Score is held to) and how far (left_out), the money on each side, the share of it saying the Score ends
        higher (None while the pool is empty), the Score recorded for its day and how it settled ('agree' for higher,
        'disagree' for lower, 'returned', or None while open). None when
        nobody has bet on that page for that day."""
        p = self.lines.get((key, str(due)))
        if not p: return None
        total = p['agree'] + p['disagree']
        return dict(key=p['key'], due=p['due'], line=p['line'], line_now=p['line_now'], left_out=p['left_out'], opened_at=p['opened_at'],
                    opened=p['opened'], commit=p['commit'], agree=p['agree'], disagree=p['disagree'], total=total, share=(p['agree'] / total) if total else None, people=len(p['people']),
                    mark=p['mark'], settled=p['settled'], paid_out=dict(p['paid_out']))

    def lines_on(self, key=None):
        """Every pool on a Score, or every one on one page: open ones first by the day they settle, then settled ones,
        the latest first."""
        got = [self.line(k, d) for (k, d) in self.lines if key is None or k == key]
        return (sorted((p for p in got if p['settled'] is None), key=lambda p: (p['due'], p['key']))
                + sorted((p for p in got if p['settled'] is not None), key=lambda p: (p['due'], p['key']), reverse=True))

    def cash(self, login):
        """Play dollars an account can still stake. An account that has never staked has all of START."""
        a = self.accounts.get(login)
        return START if a is None else a['cash']

    def totals(self):
        inv = sum(h[s]['paid'] for h in self.holdings.values() for s in SIDES)
        bet = sum(p['agree'] + p['disagree'] for p in self.pools.values())
        on_scores = sum(p['agree'] + p['disagree'] for p in self.lines.values())
        return dict(invested=inv, bet=bet, on_scores=on_scores, accounts=len(self.accounts), pages=len(self.holdings),
                    pools=len(self.pools), lines=len(self.lines))


def as_json(book, built_from=None, built_on=None):
    """The accounts table on the investing page, as data: every account by what it is worth today, and what each
    one holds. Published as data/accounts.json so a reader that is not a browser (the Android app's leaderboard
    and portfolio) prints the figures this file added up instead of adding them up again."""
    r2 = lambda v: round(v, 6)
    accounts = [dict(login=login, cash=r2(a['cash']), holdings_cost=r2(a['holdings_cost']), holdings_worth=r2(a['holdings_worth']),
                     realized=r2(a['realized']), at_stake=r2(a['at_stake']), won_lost=r2(a['won'] - a['lost']), net=r2(a['net']))
                for login, a in sorted(book.accounts.items(), key=lambda kv: (-kv[1]['net'], kv[0]))]
    holdings = [dict(login=login, key=key, side=side, shares=r2(p['shares']), cost=r2(p['cost']), worth=r2(p['worth']))
                for (login, key, side), p in sorted(book.positions.items()) if p['shares'] > 0]
    return dict(built_from=built_from, built_on=built_on, start=START, accounts=accounts, holdings=holdings)


def payout_per_dollar(pool, side):
    """What one play dollar on a side would pay if the pool settled now with that side right. None when nothing
    is on that side yet, because the first dollar on an empty side would take the whole pool and that is not a
    quotation anybody should read as odds."""
    if not pool or pool[side] <= 0: return None
    return (pool['agree'] + pool['disagree']) / pool[side]
