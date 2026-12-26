"""What every belief's Score was, day by day, so a page can show whether its Score has settled.

The owner's rule (December 2026) opens "Consensus is achieved when belief scores stabilize", and an early note of his
says to track how an idea stands over time, much as a stock is. A build knows only the Score as it stands, so this
keeps the past ones, in content/scores.csv: a line for a belief on the first day it was there and on each day its Score,
at the two decimals its page shows, was no longer the one on its last line. A Score holds from its line to the next one.

    python3 score_history.py --record              add today's lines, commit, push to the default branch
    python3 score_history.py --record --dry-run    print every git command instead of running it
    python3 score_history.py --recount             write the file again from the repository's own history

--recount takes the tables as they stood at the end of each past day and counts each belief's Score by the rule the
site runs now. That is how the file began, and it is what to run after a change to how a Score is counted: otherwise
every Score would seem to move on the day the rule did, when no reader had changed anything. It needs the whole
history of the repository (git fetch --unshallow).

The record measures and is never measured by: consensus.py and the pages read it and no scorer does
(test_consensus.py)."""
import argparse, csv, datetime, io, math, os, subprocess, sys, tarfile, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

CONTENT = os.path.join(HERE, 'content')
NAME = 'scores.csv'
FIELDS = ('day', 'page', 'score')
GONE = 'gone'


def path(content):
    return os.path.join(content, NAME)


def read(content, strict=False):
    """page key -> [(day, Score or GONE)], oldest first; nothing for a folder with no record yet. A line that cannot be
    read is passed over, because a build should not stop on a hand edit; strict stops on it, so that the daily job never
    writes a damaged file back without its lines."""
    out = {}
    if not (content and os.path.exists(path(content))): return out
    with open(path(content), encoding='utf-8-sig', newline='') as fh:
        for r in csv.DictReader(fh):
            try:
                day, page, score = (str(r.get(k) or '').strip() for k in FIELDS)
                v = GONE if score == GONE else float(score)
                if not page or (v != GONE and not math.isfinite(v)): raise ValueError('no page, or no number')
                out.setdefault(page, []).append((datetime.date.fromisoformat(day).isoformat(), v))
            except ValueError as err:
                if strict: raise ValueError(f'{NAME} has a line that cannot be read ({dict(r)}): {err}')
    for line in out.values(): line.sort(key=lambda dv: dv[0])
    return out


def write(content, record):
    rows = sorted((day, page, v) for page, line in record.items() for day, v in line)
    with open(path(content), 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n'); w.writerow(FIELDS)
        for day, page, v in rows: w.writerow((day, page, v if v == GONE else f'{v:.2f}'))


def add(record, day, now):
    """Put one day's Scores ({page key: Score as shown}) into the record, in place. Returns the pages that moved. A
    second count on the same day replaces the first, and a page that is no longer there is closed with GONE."""
    moved = []
    for page in sorted(set(now) | set(record)):
        line = record.setdefault(page, [])
        if line and line[-1][0] > day: raise ValueError(f'{page} already has a Score for {line[-1][0]}, after {day}')
        before = list(line)
        if line and line[-1][0] == day: line.pop()
        v = now.get(page, GONE)
        if not line and v == GONE:
            del record[page]
        elif not line or line[-1][1] != v: line.append((day, v))
        if line != before: moved.append(page)
    return moved


def scores(content):
    """Every belief's Score as its page shows it, counted from the tables in a folder."""
    import market as MK
    import render_site as RS
    c = RS.Corpus(content, 'history')
    return {c.key[p]: MK.shown(RS.score_value(c, p)) for p in c.beliefs}


def window(line, now, today, days):
    """The Score over the last `days` days as [(day, Score)], from the record's lines for one belief and the Score the
    page has now. The first point is what the Score was as the window opened, or the first one recorded in it. A belief
    that went and came back starts from its return."""
    today = datetime.date.fromisoformat(str(today))
    opens = (today - datetime.timedelta(days=days)).isoformat()
    kept = []
    for day, v in line or ():
        if day > today.isoformat(): continue
        if v == GONE: kept = []
        elif day <= opens: kept = [(opens, v)]
        else: kept.append((day, v))
    if not kept or kept[-1][1] != now:
        if kept and kept[-1][0] == today.isoformat(): kept.pop()
        kept.append((today.isoformat(), now))
    return kept


def record_today(content=CONTENT, today=None, run=None, root=None, count=scores):
    """Add today's lines and put them on the default branch. Returns the pages whose Score moved."""
    import intake as IN
    day = (today or datetime.datetime.now(datetime.timezone.utc).date()).isoformat()
    def take():
        rec = read(content, strict=True)
        moved = add(rec, day, count(content))
        if moved: write(content, rec)
        return moved
    moved = take()
    if not moved: return []
    git = IN.Git(run or IN.subprocess_runner, root or IN.ROOT)
    git.identity()
    git.push_master([path(content)], f'Record the Scores that moved by {day}', take)
    return moved


def days(root=ROOT, folder='tools/static-site/content'):
    """The last state of the tables on each past day (UTC) of the default history, as [(day, commit)], oldest first."""
    log = subprocess.run(['git', '-C', root, 'log', '--first-parent', '--date=format-local:%Y-%m-%d', '--format=%cd %H', '--', folder],
                         capture_output=True, text=True, check=True, env=dict(os.environ, TZ='UTC')).stdout.split('\n')
    last = {}
    for ln in log:
        if ln.strip():
            day, rev = ln.split()
            last.setdefault(day, rev)
    return sorted(last.items())


def recount(content=CONTENT, root=ROOT, folder='tools/static-site/content', count=scores, say=print):
    """Write the record again from the repository's history, by the rule the site runs now. A line for a day no commit
    accounts for cannot arise: the tables change only by a commit."""
    shallow = subprocess.run(['git', '-C', root, 'rev-parse', '--is-shallow-repository'], capture_output=True, text=True, check=True)
    if shallow.stdout.strip() != 'false':
        raise SystemExit('This copy of the repository holds only its latest commits, so the past cannot be counted from it. '
                         'Run git fetch --unshallow first. Nothing was written.')
    record = {}
    for day, rev in days(root, folder):
        with tempfile.TemporaryDirectory(prefix='ise-history-') as tmp:
            tar = subprocess.run(['git', '-C', root, 'archive', rev, folder], capture_output=True, check=True).stdout
            with tarfile.open(fileobj=io.BytesIO(tar)) as t: t.extractall(tmp, filter='data')
            now = count(os.path.join(tmp, folder))
        say(f'{day}  {rev[:9]}  {len(now)} beliefs, {len(add(record, day, now))} moved')
    write(content, record)
    return record


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument('--record', action='store_true', help='add today\'s lines, commit and push')
    what.add_argument('--recount', action='store_true', help='write the file again from the repository\'s history')
    ap.add_argument('--dry-run', action='store_true', help='with --record: print every git command instead of running it')
    a = ap.parse_args(argv)
    if a.recount:
        recount()
        return 0
    import intake as IN
    print(f'{len(record_today(run=IN.dry_runner if a.dry_run else IN.subprocess_runner))} Scores moved')
    return 0


if __name__ == '__main__':
    sys.exit(main())
