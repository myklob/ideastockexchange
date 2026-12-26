"""The Score a page had on the day a bet on it settles or a war of ideas over it ends, written down the day after.

A bet on a Score (market.py) asks whether a page's Score will be higher on a set day than it was when the pool
opened, and a war of ideas with an end day (wars.py) stops at the Score its page had on that day. A build cannot
answer either afterwards: a Score moves whenever a reason is posted, so the Score "on the day" is gone by the next
build unless something wrote it down. This is the one job that does. Once a day it finds every pool and every war
whose day is over and has no Score recorded, counts each page's Score, by the rule in force now, from the tables as they
stood at the end of that day, and adds a row to content/marks.csv. The repository keeps every version of the tables (history.py), so the
number is the day's own however late the job runs: GitHub starts it up to six hours after midnight, and a Score taken
from the tables as they stood by then would hold what was filed in those hours. A page that was gone that day is recorded
with no Score, which returns every stake and leaves a war with no numbers. A day whose tables cannot be read holds up
the pools and wars that settle on it and nothing else: the rest are written down, and the job ends in an error, so
somebody looks.

A Score is written down by the rule in force, and what a change in the rule did to a pool or a war while it ran has to be known
by then (recount.py), so the record of past Scores is brought up to date first: while its last day no longer reads as the
record has it, nothing is written down here and everything goes on waiting.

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
LATER = object()        # the answer for a day no version of the tables can be read for: nothing is written, and it is asked again


def today_utc():
    return datetime.datetime.now(datetime.timezone.utc).date()


def waiting(content, today, marks=None):
    """The pools and the wars whose day is over and whose Score nobody has written down, as [(page key, the day)],
    oldest first. A pool and a war that settle on one page on one day share the one row."""
    marks = MK.read_marks(content) if marks is None else marks
    both = set(MK.due_unmarked(MK.read(content), marks, today)) | set(WARS.due_unmarked(WARS.read(content), marks, today))
    return sorted(both, key=lambda kd: (kd[1], kd[0]))


def take(content, today, score_of):
    """Write down the Score for every pool and war that is waiting, to the two decimals a page shows.
    score_of(key, day) is the page's Score at the end of that day, None when the page was not there or was not a belief
    or claim, or LATER when the day cannot be worked out, which leaves the pool waiting. Returns what was written, as
    [(key, the day, the Score or GONE)]."""
    marks, new = MK.read_marks(content), []
    for key, due in waiting(content, today, marks):
        v = score_of(key, due)
        if v is LATER: continue
        marks[(key, due)] = MK.GONE if v is None else MK.shown(v)
        new.append((key, due, marks[(key, due)]))
    if new: MK.write_marks(content, marks, {(k, d): today.isoformat() for k, d, _ in new})
    return new


def scores(root, ref='HEAD'):
    """(key, day) -> the Score its page led with at the end of that day, read from that day's tables in the repository at
    `root`; None for a key with no belief or claim page then, and LATER for a day whose tables cannot be read. A day's
    tables are loaded the first time they are asked for, which takes a while, so --due never gets here. A version git cannot
    hand over stops the job, because what is written here is never rewritten and the next night's run works the same day
    out just as well."""
    import history as HISTORY
    repo, days, ready = HISTORY.Repo(root, ref), {}, []
    def score_of(key, due):
        if not ready:
            ready.append(HISTORY.up_to_date(os.path.join(root, HISTORY.AT, 'content'), repo))
            if not ready[0]: print('::warning::How Scores are counted has changed since the record of them was last written, so nothing is written down until it has been again (history.py --record)')
        if not ready[0]: return LATER
        if due not in days:
            try: days[due] = HISTORY.at_end_of(repo, due)
            except HISTORY.Unreadable: days[due] = None
        if days[due] is None: return LATER
        page = days[due].get(key)
        return None if page is None else page.score
    return score_of


def record(content=CONTENT, today=None, run=None, root=None, score_of=None):
    """Write down what is waiting and put it on the default branch. Returns what was written."""
    import intake as IN
    today = today or today_utc()
    if not waiting(content, today): return []
    score_of = score_of or scores(root or IN.ROOT)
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
    left = waiting(a.content, today)
    if left: print('::error::No Score could be written down for ' + ', '.join(f'{k} on {d}' for k, d in left))
    return 1 if left else 0


if __name__ == '__main__':
    sys.exit(main())
