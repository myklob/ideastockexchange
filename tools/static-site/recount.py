"""What a change in how Scores are counted did to a belief, and to a war of ideas or a pool on a Score open when it came.

A war (wars.py) and a pool (market.py) hold a page's Score against the one it had as they began, and so does a game that
gives a character a belief of its own (site_api.py). How a Score is counted is changed now and then, and one change can
move every Score, so a side would gain or lose with nobody having filed anything. Counting both ends again by the new
rule does not mend it, because how far apart they are changes too: one belief went down by 12.89 over 33 days as counted
before a change of December 2026 and by 5.97 as counted after it. A stock market index such as the S&P 500 meets the same trouble
when one company in it is replaced by another. It prices the old list and the new on the same day and moves its base by the
difference, so it reads the same just before the change as just after it. The same is done here: the same tables are counted both ways, and the difference
is left out.

    found        by the job that keeps the record of past Scores (history.py). It works the last recorded day out again
                 whenever the site's code has changed, and where a page's Score on that day's tables comes out different,
                 the change did it and no entry did
    counted on   the tables of that day, for every belief, and for a war or a pool that had begun by then. A page that was
                 gone that day is counted on the last recorded day it was there, and where the code in force cannot read
                 that day's tables, every page is counted on the newest recorded day before it whose tables it can. A war
                 or a pool that had not begun by the day its page is counted on, or that came into the repository after the
                 job last ran, is counted on the tables it began from, and what it was before is its own starting Score
    left out     of a war's Change, and so of each side's Player strength. A pool's line moves by it. For a game it is left
                 out of the Score a belief's record ends at, which the game's file gives as steady_score
    over         once its Score has been written down (marks.csv) a war or a pool is over, and no later change touches it

content/recounts.csv has a row for each version of the tables that one of them was counted on again, and only its heading
until a change is met:

    of        belief, war or pool
    key       the belief's page, the war's number, or the page the pool is on
    due       the day the pool settles; empty for the others
    began     the version of the tables the pool was opened from; empty for the others. The only bet in a pool can be edited
              on the day it was placed, which opens the pool again at the Score of that moment, and what the pool before it
              had met is not the new one's
    day       the day of the tables both Scores were counted from
    commit    those tables, by their name in the repository, so anybody can count them again
    was       the page's Score on them as it was counted before
    now       its Score on them as it is counted since
    found     the day the change was found

A second change met on the same version moves `now` and leaves `was`: the two differences add up to the one between the
first count and the last. A war or a pool counted on the tables it began from has that row alone, because its starting
Score against what they give now holds every change since. The table sits behind the same wall as marks.csv: Scores are read
to write it, and no scorer reads it (test_recount.py)."""
import collections, csv, os

import market as MK

FILE = 'recounts.csv'
COLS = ('of', 'key', 'due', 'began', 'day', 'commit', 'was', 'now', 'found')
BELIEF, WAR, POOL = 'belief', 'war', 'pool'

# one row, as whatever it is about reads it
Recount = collections.namedtuple('Recount', 'day commit was now found')
# a war or a pool whose Score has not been written down: which one, as war() or pool() names it, the page it is on, the day it
# began, the Score it began at, and the version of the tables that Score was counted from ('' when nobody wrote it down)
Running = collections.namedtuple('Running', 'which page began start commit')


def belief(key): return BELIEF, key, '', ''


def war(number): return WAR, str(number), '', ''


def pool(key, due, commit): return POOL, key, str(due), commit or ''


def path(content):
    return os.path.join(content, FILE)


def read(content):
    """{a belief(), a war() or a pool(): [Recount, ...]}, in the order they were found. A row that could not have been written
    here is left out, as the other tables of this kind leave one out."""
    p = path(content) if content and os.path.isdir(content) else None
    if not p or not os.path.exists(p): return {}
    out = {}
    with open(p, newline='', encoding='utf-8') as fh:
        for d in csv.DictReader(fh):
            r = {c: (d.get(c) or '').strip() for c in COLS}
            was, now, day, due = MK._num(r['was']), MK._num(r['now']), MK._day(r['day']), MK._day(r['due'])
            if r['of'] not in (BELIEF, WAR, POOL) or not r['key'] or None in (was, now, day) or (r['of'] == POOL) != (due is not None) or r['began'] and r['of'] != POOL: continue
            out.setdefault((r['of'], r['key'], r['due'], r['began']), []).append(Recount(r['day'], r['commit'], MK.shown(was), MK.shown(now), r['found']))
    return out


def write(content, table):
    with open(path(content), 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n'); w.writerow(COLS)
        w.writerows((*which, r.day, r.commit, f'{r.was:.2f}', f'{r.now:.2f}', r.found) for which, rows in table.items() for r in rows if r.was != r.now)


def met(table, which, day, commit, was, now, found):
    """The table takes in what the tables at `commit` say of a belief, a war or a pool: the Score they gave its page before a
    change, and the one they give it since. A change that goes on from where another left it on the same tables moves that row."""
    if was == now: return
    rows = table.setdefault(which, [])
    at = next((i for i, r in enumerate(rows) if (r.commit, r.now) == (commit, was)), None)
    if at is None: rows.append(Recount(day, commit, was, now, found))
    else: rows[at] = rows[at]._replace(now=now, found=found)


def whole(table, which, day, commit, start, now, found):
    """The table takes in a war or a pool counted on the tables it began from: its starting Score, and the one they give its page now."""
    same = next((r for r in table.get(which, ()) if (r.commit, r.now) == (commit, now)), None)
    table[which] = [Recount(day, commit, start, now, same.found if same else found)]


def left_out(rows):
    """How far the changes a belief, a war or a pool has met moved its page's Score, all together."""
    return MK.shown(sum(MK.shown(r.now) - MK.shown(r.was) for r in rows))


def as_json(rows):
    """The same rows as a war's file lists them."""
    return [{'found': r.found, 'counted_on': r.day, 'from': r.was, 'to': r.now} for r in rows]


def running(wars, stakes, marks):
    """Every war and every pool whose Score has yet to be written down, as wars.read, market.read and market.read_marks give them."""
    return ([Running(war(w['war']), w['page'], w['started'], MK.shown(w['start']), w.get('commit') or '')
             for w in wars if not (w['ends'] and (w['page'], w['ends']) in marks)]
            + [Running(pool(key, due, r.get('commit')), key, r.get('opened') or r['date'], MK.shown(r['line']), r.get('commit') or '')
               for (key, due), r in MK.opened_by(stakes).items() if (key, due) not in marks])
