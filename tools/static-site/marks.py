"""The Score a page had on the day a bet on it settles or a war of ideas over it ends, written down the day after.

A bet on a Score (market.py) asks whether a page's Score will be higher on a set day than it was when the pool
opened, and a war of ideas with an end day (wars.py) stops at the Score its page had on that day. A build cannot
answer either afterwards: a Score moves whenever a reason is posted, so the Score "on the day" is gone by the next
build unless something wrote it down. This is the one job that does. Once a day it finds every pool and every war
whose day is over and has no Score recorded, counts each page's Score from the tables as they stand, and adds a row to
content/marks.csv. A page that is gone that day is recorded with no Score, which returns every stake and leaves a war
with no numbers.

    python3 marks.py --due                 how many are waiting, read from the ledger and the wars alone (no tables loaded)
    python3 marks.py --record              write them down, commit, push to the default branch, start the publish
    python3 marks.py --record --dry-run    print every git and gh command instead of running it

marks.csv sits beside stakes.csv and behind the same wall: scores are read to write it, and no scorer reads it
(test_market.py scans the scoring modules for both). A row is written once and never rewritten, so a pool is paid
from the Score recorded for its day whatever the page says later."""
import argparse, datetime, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import market as MK
import wars as WARS

CONTENT = os.path.join(HERE, 'content')


def today_utc():
    return datetime.datetime.now(datetime.timezone.utc).date()


def waiting(content, today, marks=None):
    """The pools and the wars whose day is over and whose Score nobody has written down, as [(page key, the day)],
    oldest first. A pool and a war that settle on one page on one day share the one row."""
    marks = MK.read_marks(content) if marks is None else marks
    both = set(MK.due_unmarked(MK.read(content), marks, today)) | set(WARS.due_unmarked(WARS.read(content), marks, today))
    return sorted(both, key=lambda kd: (kd[1], kd[0]))


def take(content, today, score_of):
    """Write down the Score for every pool and war that is waiting. score_of(key) is the page's Score now, or None
    when the page is not there or is not a belief or claim. Returns what was written, as [(key, the day, the Score or
    GONE)]."""
    marks, new = MK.read_marks(content), []
    for key, due in waiting(content, today, marks):
        v = score_of(key)
        marks[(key, due)] = MK.GONE if v is None else float(v)
        new.append((key, due, marks[(key, due)]))
    if new: MK.write_marks(content, marks, {(k, d): today.isoformat() for k, d, _ in new})
    return new


def scores(content):
    """key -> the Score its page leads with, read from the tables as they stand; None for a key with no belief or
    claim page. The tables are loaded on the first call, which takes a while, so --due never gets here."""
    import render_site as RS
    c = RS.Corpus(content, 'marks')
    def score_of(key):
        pid = c.tabs.get(key)
        return RS.score_value(c, pid) if pid is not None and c.kind(pid) in ('belief', 'claim') else None
    return score_of


def record(content=CONTENT, today=None, run=None, root=None, score_of=None):
    """Write down what is waiting and put it on the default branch. Returns what was written."""
    import intake as IN
    today = today or today_utc()
    if not waiting(content, today): return []
    score_of = score_of or scores(content)
    new = take(content, today, score_of)
    if not new: return []
    git = IN.Git(run or IN.subprocess_runner, root or IN.ROOT)
    git.identity()
    # a push that loses a race is redone on top of what is there: the rows already written are kept, and take() adds
    # only what is still missing
    git.push_master([MK.marks_path(content)], 'Record the Score for ' + ', '.join(f'{k} on {d}' for k, d, _ in new[:3])
                    + (f' and {len(new) - 3} more' if len(new) > 3 else ''), lambda: take(content, today, score_of))
    return new


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--due', action='store_true', help='print how many pools and wars are waiting for their Score, and stop')
    ap.add_argument('--record', action='store_true', help='write the Scores down, commit and push')
    ap.add_argument('--dry-run', action='store_true', help='with --record: print every git and gh command instead of running it')
    ap.add_argument('--content', default=CONTENT, help='the content folder (default: this repository\'s)')
    ap.add_argument('--today', help='the date to count from, YYYY-MM-DD (default: today, UTC)')
    a = ap.parse_args(argv)
    today = datetime.date.fromisoformat(a.today) if a.today else today_utc()
    if a.due or not a.record:
        print(len(waiting(a.content, today)))
        return 0
    import intake as IN
    for key, due, v in record(a.content, today, IN.dry_runner if a.dry_run else IN.subprocess_runner):
        print(f'{key}\t{due}\t{"gone" if v == MK.GONE else format(v, "+.2f")}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
