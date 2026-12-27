"""A war of ideas: one belief, the day the war started, and two sides whose strength follows the belief's Score.

The owner's idea, from an early note of his: ideas "compete in a survival of the fittest-tournament", a player goes
"looking for the idea that he thought was the best", and "maybe once a day, your game would download the strengths
for your character from our database". His request (December 2026): "an API that would let people have a 'war of
ideas' that allows them to start from scratch with today's belief score (about god or anything else) and if the
score goes up their game's player's strength score would go up."

So a war is a row of content/wars.csv: a belief or claim page, the day the war started, the Score the page had that
day, and the day it ends when it has one. Both sides start with a Player strength of BASE. The side that fights for
the belief gains PER_POINT for every point the Score has risen since the start and loses it for every point it has
fallen; the side against it gets the mirror image; neither goes below FLOOR. A Score is compared at the two decimals
a page shows (a move nobody could see on the page is no move), so with PER_POINT at 100 a strength moves one point
for every hundredth of a point the Score moves, and is always a whole number. Starting both sides level is the
"from scratch" of the request: a belief that was already well argued gives no head start.

A war that has an end day stops there: once that day is over, the daily job (marks.py) writes down the Score the
page had on it, and the war reads that number from then on, whatever the page says later.

When the way a Score is counted changes, a war goes on from where it stood: how far the change moved the page's Score is
left out of what the war reads (recount.py), so a side gains and loses only by what is filed.

A page can be folded into the one that says the same (content/moved.csv), or taken off. A war over it keeps its own page and its
file, because a game has the address. It has no Score to compare from then on, unless it was over before.

A war is the opposite of a bet on a Score (market.py) in one respect. An account that bets on a Score cannot win by
posting to the page. A war is fought by posting: a side's strength moves only with what is filed on the page or
beneath it (such as a reason, a finding or a prediction added, a source named for one already there, or one taken off), and what
is added is argued down like anything else on the page.

Nothing here is read by any scorer. Scores come in and nothing goes back (test_wars.py scans the scoring modules),
and this module imports none of them: it is handed a page's Score by whoever calls it."""
import csv, datetime, os, re

import ledger as LEDGER

FILE = 'wars.csv'
COLS = ['war', 'page', 'started', 'ends', 'start', 'entries', 'added_by', 'issue', 'commit']
# Measured on the live tables (December 2026): one reason added to a belief moves its Score by about 0.25 to 0.33 and one
# finding by about 0.8, so with these two numbers a reason is worth about 30 of a side's 1,000 and a finding about 80,
# and a side is driven to nothing only by a Score that has moved ten whole points against it. With a base of 100 three
# or four posts did that. Both numbers are a judgment about what makes a game, not something a score depends on.
BASE = 1000        # the Player strength both sides start with
PER_POINT = 100    # Player strength gained or lost for each whole point the Score moves
FLOOR = 0          # no side's Player strength goes below this
STANDS = ('for', 'against')
A_DAY = 3          # the most wars one account can start in a day
RUNNING, ENDED = 'running', 'ended'
ID = re.compile(r'[a-z0-9][a-z0-9-]{0,39}')
COMMIT = re.compile(r'[0-9a-f]{40}|[0-9a-f]{64}')


def path(content):
    return os.path.join(content, FILE)


def _day(v):
    if isinstance(v, datetime.date): return v
    try: return datetime.date.fromisoformat(str(v).strip()[:10])
    except ValueError: return None


def _num(v):
    try: x = float(str(v).strip())
    except (TypeError, ValueError): return None
    return x if x == x and x not in (float('inf'), float('-inf')) else None


def _wars():
    """What reads the lines of the table one after another: a war as a row with numbers for numbers, or None for a line intake could not have
    written (no id, no page, no start day, a start, a count of entries or an issue that is not a number, an end day that is not after the
    start, a version that is not the name of one, an id used before)."""
    seen = set()
    def one(d):
        r = {c: (d.get(c) or '').strip() for c in COLS}
        started, start = _day(r['started']), _num(r['start'])
        ends = _day(r['ends']) if r['ends'] else None
        if not (ID.fullmatch(r['war']) and r['page'] and started and start is not None) or r['war'] in seen: return None
        if r['ends'] and (ends is None or ends <= started): return None
        if any(r[c] and not r[c].isdecimal() for c in ('entries', 'issue')) or r['commit'] and not COMMIT.fullmatch(r['commit']): return None
        seen.add(r['war'])
        r.update(started=started.isoformat(), ends=ends.isoformat() if ends else '', start=start,
                 entries=int(r['entries']) if r['entries'] else None)
        return r
    return one


def read(content):
    """The wars, in the order they were started. A line intake could not have written is left out (ledger.py)."""
    return LEDGER.read(path(content), _wars()) if content else []


def write(content, rows):
    kept = LEDGER.unread(path(content), _wars())
    with open(path(content), 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, lineterminator='\n')
        w.writeheader()
        for r in rows:
            row = {c: ('' if r.get(c) is None else r.get(c)) for c in COLS}
            row['start'] = f'{float(r["start"]):.6f}'
            w.writerow(row)
        fh.write(kept)


def record(rows, war, page, started, ends, start, entries, login, issue='', commit=''):
    """The wars with one more at the end. `start` is the page's Score as the war begins, `entries` how many entries the
    tables held then, which says later what has been added since, and `commit` the version of the tables both were read from."""
    return list(rows) + [{'war': str(war), 'page': page, 'started': _day(started).isoformat(),
                          'ends': _day(ends).isoformat() if ends else '', 'start': float(start),
                          'entries': None if entries is None else int(entries), 'added_by': login or '', 'issue': str(issue or ''),
                          'commit': commit or ''}]


def same(rows, page, started, ends):
    """The war already started on this page on this day with this end day, if there is one: a second one would be the
    same war under another number."""
    started, ends = _day(started).isoformat(), (_day(ends).isoformat() if ends else '')
    return next((r for r in rows if r['page'] == page and r['started'] == started and r['ends'] == ends), None)


def started_by(rows, login, day):
    """How many wars this account started on this day."""
    who, day = (login or '').strip().lower(), _day(day).isoformat()
    return sum(1 for r in rows if r['started'] == day and (r.get('added_by') or '').strip().lower() == who)


def hundredths(score):
    """A Score in hundredths of a point, at the two decimals a page shows."""
    return int(round(float(f'{float(score):.2f}') * 100))


def strength(start, score, left_out=0.0):
    """What a war reads from the Score it started at and the Score it is compared with: how far the Score has moved, less
    `left_out`, which is how far changes in how Scores are counted moved it, and each side's Player strength. None when
    either Score is missing."""
    if start is None or score is None: return None
    moved = hundredths(score) - hundredths(start) - hundredths(left_out)
    gained = int(round(moved * PER_POINT / 100))
    return {'change': moved / 100 + 0.0, 'for': max(FLOOR, BASE + gained), 'against': max(FLOOR, BASE - gained)}


def over(row, today):
    """Has this war's end day passed? A war with no end day never is."""
    return bool(row.get('ends')) and _day(row['ends']) < _day(today)


def due_unmarked(rows, marks, today):
    """The (page, day) pairs of wars whose end day is over and whose Score for that day nobody has written down yet,
    oldest first. `marks` is the record of Scores, {(page, day): Score}, as market.read_marks gives it."""
    return sorted({(r['page'], r['ends']) for r in rows if over(r, today) and (r['page'], r['ends']) not in marks},
                  key=lambda pd: (pd[1], pd[0]))


def reading(row, today, score_of, mark_of, recounts_of=lambda war: ()):
    """One war with its numbers. `score_of(page)` is the page's Score as the tables stand, or None when the page is not
    there or has no Score of that kind; `mark_of(page, day)` is the Score written down for a day that is over, None when
    nothing is written yet, and anything that is not a number when the page was gone that day.

    A war runs until its end day's Score is written down, and reads that Score from then on. In the hours between the
    end of the day and the record being written it still reads the page's Score as it stands.

    `recounts_of(war)` is each change in how Scores are counted that the war has met (recount.Recount): what it moved the
    page's Score by is left out of the war's change."""
    out = dict(row)
    mark = mark_of(row['page'], row['ends']) if over(row, today) else None
    if mark is not None:
        out['state'] = ENDED
        out['score'] = float(mark) if isinstance(mark, (int, float)) and not isinstance(mark, bool) else None
    else:
        out['state'] = RUNNING
        out['score'] = score_of(row['page'])
    out['recounts'] = [r for r in recounts_of(row['war']) if hundredths(r.was) != hundredths(r.now)]
    out['left_out'] = sum(hundredths(r.now) - hundredths(r.was) for r in out['recounts']) / 100
    s = strength(row['start'], out['score'], out['left_out'])
    out['change'] = s['change'] if s else None
    out['strength'] = {k: s[k] for k in STANDS} if s else None
    return out


def ranked(readings):
    """The wars in the order a list shows them: the running ones first, then the ended ones, and within each the wars
    with the largest Change first, up or down, the later started ahead among equals."""
    def key(w):
        moved = abs(hundredths(w['change'])) if w['change'] is not None else -1
        return (w['state'] != RUNNING, -moved, tuple(-x for x in _day(w['started']).timetuple()[:3]), w['war'])
    return sorted(readings, key=key)


def rule_json():
    return {'base': BASE, 'per_point': PER_POINT, 'floor': FLOOR,
            'formula': 'for = base + per_point x change; against = base - per_point x change; neither below floor; '
                       'change = score - score_at_start - (to - from, for each of rule_changes); Scores compared at two decimals'}


def as_json(w, statement, kind, at, site, rule_changes=list):
    """One war as data, for a game or any other program. Addresses are whole, so a program follows them as they are. `at` is the key
    of the page that makes the war's claim today, with its statement and its kind: the war's own, or the one that page has been
    folded into; all three are None when there is neither. `rule_changes` turns the war's recounts into what the file lists."""
    r2 = lambda v: None if v is None else round(float(f'{float(v):.2f}') + 0.0, 2)
    return {
        'war': w['war'], 'state': w['state'], 'started': w['started'], 'ends': w['ends'] or None,
        'belief': {'key': w['page'], 'statement': statement, 'kind': kind,
                   'page': f'{site}p/{at}.html' if at else None, 'data': f'{site}p/{at}.json' if at else None},
        'score_at_start': r2(w['start']), 'score': r2(w['score']), 'change': w['change'], 'rule_changes': rule_changes(w['recounts']),
        'player_strength': w['strength'],
        'started_by': w.get('added_by') or None,
        'page': f'{site}w/{w["war"]}.html', 'data': f'{site}api/v1/wars/{w["war"]}.json',
    }
