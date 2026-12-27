"""The Score a page had on the day a bet on it settles or a war of ideas over it ends, written down the day after.

A bet on a Score (market.py) asks whether a page's Score will be higher on a set day than it was when the pool
opened, and a war of ideas with an end day (wars.py) stops at the Score its page had on that day. A build cannot
answer either afterwards: a Score moves whenever a reason is posted, so the Score "on the day" is gone by the next
build unless something wrote it down. This is the one job that does. Once a day it finds every pool and every war
whose day is over and has no Score recorded, counts each page's Score from the tables as they stood at the end of that day, by
the code that stood there then, and adds a row to content/marks.csv. The repository keeps every version of both (history.py), so the
number is the day's own however late the job runs: GitHub starts it up to six hours after midnight, and a Score taken
from what stood by then would hold what was filed, and any change in how Scores are counted, in those hours. A page that was gone
that day is recorded with no Score, which returns every stake and leaves a war with no numbers. A day nothing can be counted for
holds up the pools and wars that settle on it and nothing else: the rest are written down, and the job ends in an error, so
somebody looks. It does the same where a line of either table cannot be read (ledger.py).

An account that added anything to a page, or to a page beneath it, while a pool on its Score was open cannot win from it, and who that is
is written beside the Score, by the same tables and the same code. What is filed or folded into another page afterwards changes neither.

What a change in how Scores are counted did to a pool or a war while it ran has to be known before its Score is written down
(recount.py). The job that keeps the record of past Scores finds it and runs first; one that has met a change recounts.csv does
not hold goes on waiting.

    python3 marks.py --due                 how many are waiting, read from the ledger and the wars alone (no tables loaded)
    python3 marks.py --record              write them down, commit, push to the default branch, start the publish
    python3 marks.py --record --dry-run    print every git and gh command instead of running it

marks.csv sits beside stakes.csv and behind the same wall: scores are read to write it, and no scorer reads it
(test_market.py scans the scoring modules for both). A row is written once and never rewritten, so a pool is paid
from the Score recorded for its day whatever the page says later."""
import argparse, datetime, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import issues as ISSUES
import market as MK
import wars as WARS

CONTENT = os.path.join(HERE, 'content')
LATER = object()        # the answer for a day no version of the tables can be read for: nothing is written, and it is asked again


def today_utc():
    return datetime.datetime.now(datetime.timezone.utc).date()


def waiting(content, today, marks=None):
    """The pools, the wars and the questions about a Score (issues.py) whose day is over and whose Score nobody has
    written down, as [(page key, the day)], oldest first. Those that settle on one page on one day share the one row."""
    marks = MK.read_marks(content) if marks is None else marks
    both = set(MK.due_unmarked(MK.read(content), marks, today)) | set(WARS.due_unmarked(WARS.read(content), marks, today))
    both |= set(ISSUES.due_unmarked(ISSUES.read(content), marks, today))
    return sorted(both, key=lambda kd: (kd[1], kd[0]))


def take(content, today, score_of, posted_of=lambda key, due: ()):
    """Write down the Score for every pool and war that is waiting, to the two decimals a page shows.
    score_of(key, day) is the page's Score at the end of that day, None when the page was not there or was not a belief
    or claim, or LATER when the day cannot be worked out, which leaves the pool waiting. posted_of(key, day) is who cannot win from the
    pool that settles on it that day, or LATER. Returns what was written, as [(key, the day, the Score or GONE)]."""
    marks, new, posted = MK.read_marks(content), [], {}
    for key, due in waiting(content, today, marks):
        v = score_of(key, due)
        who = () if v is LATER or v is None else posted_of(key, due)
        if v is LATER or who is LATER: continue
        marks[(key, due)], posted[(key, due)] = MK.GONE if v is None else MK.shown(v), who
        new.append((key, due, marks[(key, due)]))
    if new: MK.write_marks(content, marks, {(k, d): today.isoformat() for k, d, _ in new}, posted)
    return new


def asked(root, today=None, ref='HEAD'):
    """What take() asks of the days that are over, as (score_of, posted_of).

    score_of(key, day) is the Score its page led with at the end of that day, counted from the tables and by the code that stood in the
    repository at `root` then; None for a key with no belief or claim page then, and LATER for a day nothing can be counted for and for a
    pool or a war that has met a change in how Scores are counted that is not written down yet. The versions are
    counted the first time they are asked for, which takes a while, so --due never gets here. A version git cannot
    hand over stops the job, because what is written here is never rewritten and the next night's run works the same day
    out just as well.

    posted_of(key, day) is the accounts that had added anything to the page or to a page beneath it between the opening of the pool that
    settles on it that day and the end of the day, by the same tables and the same code, and nobody where no pool does."""
    import history as HISTORY
    content, repo, days, who, behind = os.path.join(root, HISTORY.AT, 'content'), HISTORY.Repo(root, ref), {}, {}, []
    def score_of(key, due):
        if not behind:
            behind.append(HISTORY.waiting_for_a_change(content, repo, (today or today_utc()).isoformat()))
            if isinstance(behind[0], str): print(f'::warning::{behind[0]}')
            elif behind[0]: print('::warning::How Scores are counted has changed, and what that did is not written down yet, so ' + ', '.join(f'{k} on {d}' for k, d in sorted(behind[0])) + ' goes on waiting (history.py --record)')
        if isinstance(behind[0], str) or (key, due) in behind[0]: return LATER
        if due not in days:
            try: days[due] = HISTORY.ended_with(repo, due)
            except HISTORY.Unreadable as why: print(f'::warning::No version by the end of {due} can be counted by its own code ({why})'); days[due] = None
        return LATER if days[due] is None else repo.count(*days[due]).get(key)
    def posted_of(key, due):
        if due not in who:
            pools = {k: [k, r['rows'], r['opened']] for (k, d), r in MK.opened_by(MK.read(content)).items() if d == due}
            got = repo.posted(*days[due], list(pools.values())) if pools else []
            if isinstance(got, str): print(f'::warning::Who had added to the pages bet on by the end of {due} cannot be told ({got})')
            who[due] = None if isinstance(got, str) else dict(zip(pools, got))
        return LATER if who[due] is None else who[due].get(key, ())
    return score_of, posted_of


def record(content=CONTENT, today=None, run=None, root=None, score_of=None, posted_of=lambda key, due: ()):
    """Write down what is waiting and put it on the default branch. Returns what was written, which is nothing while a line of either
    table it goes by cannot be read: that line may be the Score of a day already written down."""
    import history as HISTORY, intake as IN
    today = today or today_utc()
    if not waiting(content, today) or HISTORY.unread(content, 'marks.csv', 'recounts.csv'): return []
    if not score_of: score_of, posted_of = asked(root or IN.ROOT, today)
    new = take(content, today, score_of, posted_of)
    if not new: return []
    git = IN.Git(run or IN.subprocess_runner, root or IN.ROOT)
    git.identity()
    # a push that loses a race is redone on top of what is there: the rows already written are kept, and take() adds
    # only what is still missing
    git.push_master([MK.marks_path(content)], 'Record the Score for ' + ', '.join(f'{k} on {d}' for k, d, _ in new[:3])
                    + (f' and {len(new) - 3} more' if len(new) > 3 else ''), lambda: take(content, today, score_of, posted_of))
    return new


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--due', action='store_true', help='print how many pools and wars are waiting for their Score, and how many lines of either table nobody can read, and stop')
    ap.add_argument('--record', action='store_true', help='write the Scores down, commit and push')
    ap.add_argument('--dry-run', action='store_true', help='with --record: print every git and gh command instead of running it')
    ap.add_argument('--content', default=CONTENT, help='the content folder (default: this repository\'s)')
    ap.add_argument('--today', help='the date to count from, YYYY-MM-DD (default: today, UTC)')
    a = ap.parse_args(argv)
    today = datetime.date.fromisoformat(a.today) if a.today else today_utc()
    import history as HISTORY
    over = HISTORY.unread(a.content, 'wars.csv', 'stakes.csv')
    if a.due or not a.record:
        print(len(waiting(a.content, today)) + len(over))
        return 0
    import intake as IN
    for key, due, v in record(a.content, today, IN.dry_runner if a.dry_run else IN.subprocess_runner):
        print(f'{key}\t{due}\t{"gone" if v == MK.GONE else format(v, "+.2f")}')
    left, lost = waiting(a.content, today), HISTORY.unread(a.content, 'marks.csv', 'recounts.csv')
    if lost: print('::error::Nothing is written down while a line cannot be read: ' + '; '.join(lost))
    if over: print('::error::A war or a bet counts for nothing until its line has been put right: ' + '; '.join(over))
    if left: print('::error::No Score could be written down for ' + ', '.join(f'{k} on {d}' for k, d in left))
    return 1 if left or lost or over else 0


if __name__ == '__main__':
    sys.exit(main())
