"""The change to how Scores are counted that is proposed for next month, tried out beside the rule in force.

The owner, December 2026: "we are always going to be planning improvements to better represent the actual value of
arguments and beliefs, and we end all bets by the end of that month", then "we can queue bets for next month with the
tweaked algorithm", and "People would be able to play with next month's algorithm in beta before bets went live". So
how a Score is counted changes on the 1st of a month and at no other time, and the month runs like this (UTC):

    the 1st            the rule for the month is in force, each page's Score as the month began is its line, bets open
    the 1st to 15th    bets on a Score are taken (market.LAST_BET)
    the 15th           bets close. The change proposed for next month is shown beside every Score (BETA)
    the 25th           the proposal can no longer be changed (LOCK), so nobody bets next month on a rule that moved
    the last day       every pool is paid on the Score written down for that day, by the rule of the 1st
    the 1st            the proposal becomes the rule, in the same change that empties PROPOSED

A proposal is a line of PROPOSED: the month it would take effect ('2027-02'), the module and the name of the number it
changes, the value proposed, one sentence saying what it does, and the key of the belief page where it is argued. A
proposal is a number already in the code, so the trial is the real code run with that one number changed (trial), and
what a page shows as its Score under the proposal is what it would show on the 1st. A change that is more than a
number is tried on a branch and described here by its sentence, with nothing shown beside a Score.

No scorer imports this file, and a build with nothing proposed never calls trial()."""
import contextlib, datetime, sys

BETA = 15       # the day of a month from which the proposal for the next one is shown
LOCK = 25       # the day after which it is not changed
COLS = ('month', 'module', 'name', 'value', 'says', 'argued')
PROPOSED = [
    dict(month='2027-02', module='tally', name='FROM_THE_DAY', value=('linkage', 'importance', 'uniqueness'), argued='most-important-change-kialo-make',
         says='A reason that two arguments make the same point, or that one matters more or less, counts from the day it is posted, as a reason about a linkage already does.'),
]


def month_after(today):
    d = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today)[:10])
    return ((d.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)).strftime('%Y-%m')


def shown(today, proposed=None):
    """The proposals a page shows on `today`: those for next month, from the 15th."""
    d = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today)[:10])
    if d.day < BETA: return []
    return [p for p in (PROPOSED if proposed is None else proposed) if p['month'] == month_after(d)]


def locked(today):
    d = today if isinstance(today, datetime.date) else datetime.date.fromisoformat(str(today)[:10])
    return d.day > LOCK


def fault(p):
    """What is wrong with a proposal, in words, or None."""
    if set(p) != set(COLS): return f'a proposal has {sorted(COLS)}, and this one has {sorted(p)}'
    try: datetime.date.fromisoformat(p['month'] + '-01')
    except ValueError: return f'{p["month"]!r} is not a month, written 2027-02'
    m = sys.modules.get(p['module'])
    if m is None: return f'no module {p["module"]} is loaded where the site is built'
    if not hasattr(m, p['name']): return f'{p["module"]} has no {p["name"]}'
    if not str(p['says']).strip() or str(p['says']).strip().count('. ') > 0: return 'what it does is said in one sentence'
    return None


@contextlib.contextmanager
def trial(proposed):
    """The code with every proposed number in place, for as long as the block runs. Whatever is counted inside has to be
    counted from tables read inside, because a Corpus keeps what it has worked out."""
    was = []
    try:
        for p in proposed:
            m = sys.modules[p['module']]         # a module the build has loaded: nothing is imported by a name worked out here
            was.append((m, p['name'], getattr(m, p['name'])))
            setattr(m, p['name'], p['value'])
        yield
    finally:
        for m, name, v in reversed(was): setattr(m, name, v)
