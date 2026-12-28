"""What a change in how Scores are counted did to a belief, and to a war of ideas or a pool on a Score open when it came.

A war (wars.py) and a pool (market.py) hold a page's Score against the one it had as they began, and so does a game that
gives a character a belief of its own (site_api.py). How a Score is counted is changed now and then, and one change can
move every Score, so a side would gain or lose with nobody having filed anything. Counting both ends again by the new
rule does not mend it, because how far apart they are changes too: one belief went down by 12.89 over 33 days as counted
before a change of December 2026 and by 5.97 as counted after it. A stock market index such as the S&P 500 meets the same trouble
when one company in it is replaced by another. It prices the old list and the new on the same day and moves its base by the
difference, so it reads the same just before the change as just after it. The same is done here: the same tables are counted
both ways, and the difference is left out. The job that keeps the record of past Scores does it (history.py), whenever the
site's code has changed.

    a war or a pool   is counted at the moment the change was put there. The repository holds every version of the tables and of the
                      code, so the tables as the pages last showed them before the change are counted by the code before it and by
                      the code after it. What was filed stays as it was counted when a page first showed it, and the change by
                      itself moves nothing
    a belief          is counted on the last day recorded: the Score the record has for it by the old rule, and the one the same
                      tables give it by the new. Changes made between two runs of the job are one line, under the newest of them
    left out          of a war's Change, and so of each side's Player strength. A pool's line moves by it. For a game it is left
                      out of the Score a belief's record ends at, which the game's file gives as steady_score
    over              a war or a pool meets no change made after its last day. The Score it ends at is the one its page had then, by
                      the code of that day (marks.py)

content/recounts.csv has a row for each change that moved the Score of one of them, and only its heading until one does:

    of        belief, war or pool
    key       the belief's page, the war's number, or the page the pool is on
    due       the day the pool settles; empty for the others
    began     the version of the tables the pool was opened from; empty for the others. The only bet in a pool can be edited
              on the day it was placed, which opens the pool again at the Score of that moment, and what the pool before it
              had met is not the new one's
    code      the version that changed how Scores are counted, by its name in the repository; for a belief the newest the run had
    day       the day it was put there
    tables    the version of the tables both Scores were counted from, so anybody can count them again; empty in a row a person wrote
    was       the page's Score on them as it was counted before the change
    now       its Score on them as it is counted since

A change that is taken back is a change of its own, and with nothing filed in between the two rows undo each other. Where the job cannot tell what
a change did (history.left_out), a person can, with a row of their own: the job never writes over one, and the same number twice leaves nothing
out. A row that was there when the job last wrote and has been lost since is put back (history.taken_up). So a wrong one is never taken out: its two
numbers are put right and its `tables` is emptied, which makes it a person's. The table sits behind the same wall as
marks.csv: Scores are read to write it, and no scorer reads it (test_recount.py)."""
import collections, csv, os

import ledger as LEDGER
import market as MK

FILE = 'recounts.csv'
COLS = ('of', 'key', 'due', 'began', 'code', 'day', 'tables', 'was', 'now')
BELIEF, WAR, POOL = 'belief', 'war', 'pool'

# one row, as whatever it is about reads it
Recount = collections.namedtuple('Recount', 'code day tables was now')
# a war or a pool whose Score has not been written down: which one, as war() or pool() names it, the page it is on, the version of
# the tables the Score it began at was read from ('' when nobody wrote it down), and its last day ('' for a war with none)
Running = collections.namedtuple('Running', 'which page commit ends')


def belief(key): return BELIEF, key, '', ''


def war(number): return WAR, str(number), '', ''


def pool(key, due, commit):
    """The pool on a page that settles on a day, opened from a version of the tables."""
    return POOL, key, str(due), commit or ''


def path(content):
    return os.path.join(content, FILE)


def _row(d):
    r = {c: (d.get(c) or '').strip() for c in COLS}
    was, now, day, due = MK._num(r['was']), MK._num(r['now']), MK._day(r['day']), MK._day(r['due'])
    if r['of'] not in (BELIEF, WAR, POOL) or not r['key'] or not r['code'] or None in (was, now, day) or (r['of'] == POOL) != (due is not None) or r['began'] and r['of'] != POOL: return None
    return (r['of'], r['key'], r['due'], r['began']), Recount(r['code'], r['day'], r['tables'], MK.shown(was), MK.shown(now))


def read(content):
    """{a belief(), a war() or a pool(): [Recount, ...]}, in the order the changes were made. A line that could not have been written
    here is left out (ledger.py), and one that stands there twice counts once."""
    out = {}
    for which, row in LEDGER.read(path(content), _row) if content else (): met(out, which, row)
    return out


def write(content, table):
    kept = LEDGER.unread(path(content), _row)
    with open(path(content), 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n'); w.writerow(COLS)
        w.writerows((*which, r.code, r.day, r.tables, f'{r.was:.2f}', f'{r.now:.2f}') for which, rows in table.items() for r in rows if r.was != r.now or not r.tables)
        fh.write(kept)


def met(table, which, row):
    """The table takes in what one change did to a belief, a war or a pool, among the others by its day, or in place of what it had of the same change
    unless a person wrote that."""
    rows = table.setdefault(which, [])
    at = next((i for i, r in enumerate(rows) if r.code == row.code), None)
    if at is None: rows.append(row); rows.sort(key=lambda r: r.day)
    elif rows[at].tables or not row.tables: rows[at] = row


def left_out(rows):
    """How far the changes a belief, a war or a pool has met moved its page's Score, all together."""
    return MK.shown(sum(MK.shown(r.now) - MK.shown(r.was) for r in rows))


def as_json(rows):
    """The same rows as a war's file lists them."""
    return [{'day': r.day, 'from': r.was, 'to': r.now} for r in rows]


def running(wars, stakes, marks):
    """Every war and every pool whose Score has yet to be written down, as wars.read, market.read and market.read_marks give them."""
    return ([Running(war(w['war']), w['page'], w.get('commit') or '', w['ends']) for w in wars if not (w['ends'] and (w['page'], w['ends']) in marks)]
            + [Running(pool(key, due, r.get('commit')), key, r.get('commit') or '', due) for (key, due), r in MK.opened_by(stakes).items() if (key, due) not in marks])
