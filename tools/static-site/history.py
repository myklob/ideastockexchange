"""The Score every belief and claim page had at the end of each day, and what moved it.

A Score is free to range like a price, and it moves whenever something is filed on a page or beneath it. A build shows
only the Score of its own day, so a page could not say how it had moved, and a game could not start from the Score of
a past day. This module keeps the record: content/history.csv has a line for each day on which a page's Score came out
different from the day before, back to the day the tables were first published, and content/history_days.csv names the
version of the tables each day was worked out from, with how many entries they held.

    a day           is a UTC day, and its tables are the last version the default branch held before the day ended.
                    The repository keeps every version, so nothing is measured on the day: a day is worked out
                    afterwards from its own tables, and a night the job misses is filled in exactly by the next one.
                    Tables that cannot be read are never published, and the pages go on showing the version before
                    them, so that is the version the day is worked out from
    the rule        is the one in force now, for every day. The rule changes, and a line that moved because the
                    counting changed would read as somebody arguing the page down. So each run first works out the
                    last recorded day again, and where any Score differs every day is worked out again. A change that
                    shows only on an older day waits for Sunday, when every day is worked out again whatever the last says
    a line          is the Score at the two decimals a page shows, and it holds until the page's next line. A belief
                    gets its first line on the first day it is in the tables, a claim on the first day its Score is
                    not +0.00, and a page that is gone gets a line with no Score
    what moved it   a Score is a sum over the entries listed on the page, so a change splits exactly into the
                    entries that were added, removed, or came to weigh more or less. Up to four are named, each
                    with every figure on its line that changed; where more than four did it, three are named and the
                    rest are one sum, so the amounts add up to the change. A recorded result is one part of its own: what it did to
                    everything filed on the page

    python3 history.py --waiting           is there anything to do, read from the repository alone (no tables loaded)
    python3 history.py --record            bring the record up to date, commit, push, start the publish
    python3 history.py --write             bring it up to date here and stop (history.csv, history_days.csv and recounts.csv)
    python3 history.py --write --all       work every day out again

The record sits behind the same wall as marks.csv and wars.csv: Scores are read to write it, and no scorer reads it
(test_history.py). It is not what a bet or a war is held to: those keep the number written down for them. But the run that
finds the rule has changed is the one place that has the same tables counted both ways, so it also writes down how far the
change moved each belief, and the page of each war still running and each pool still open (recount.py), which is then left
out of what they compare."""
import argparse, collections, csv, datetime, io, math, os, re, subprocess, sys, tarfile, tempfile, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from market import shown        # a Score at the two decimals a page shows, one rule for a bet, a war and this record
import recount as RECOUNT

CONTENT = os.path.join(HERE, 'content')
FILE, DAYS = 'history.csv', 'history_days.csv'
COUNTED_FROM = 'Counted-from'                # what names, in a commit of the record, the version it was worked out from
COLS, DAY_COLS = ('day', 'page', 'score', 'moved'), ('day', 'commit', 'entries')
AT = 'tools/static-site/'                    # where the tables sit in the repository
TABLES = (AT + 'content/pages.csv', AT + 'content/edges.csv')
WORKBOOK = AT + 'ISE_Data_Entry.xlsx'        # what the first days were kept in, before the tables were files
NAMED = 3                                    # how many entries a line names before the rest become one sum
LOOK_BACK = 3                                # how many days of versions are tried for a day whose own cannot be read

# the factors on an entry's line, by the name entries_json gives each, and the word the page has for it
FACTORS = {'truth': 'Truth', 'argument_score': 'Argument score', 'linkage': 'Linkage', 'importance': 'Importance',
           'uniqueness': 'Uniqueness', 'strength': 'Strength'}
SIGN = {'for': 1, 'against': -1}

# one page in one version of the tables: its Score; what a recorded result does to it (outcome.py), as the share of the
# page still open and the side the settled share went to, signed; the prediction the page names for it; and its entries, as
# {(page, side, place): Entry}. An entry with a page of its own is known by that page and its place is None here. One
# without is known by its place, so one that is reworded is still the same entry
State = collections.namedtuple('State', 'kind score open tilt settled_by entries')
# what an entry weighs, the figures on its line in the order of FACTORS, and where it stands in the page's own list
Entry = collections.namedtuple('Entry', 'weight figures place')
# one version of the tables: {page: State}, and how many entries the tables held. Entries are only ever appended, so the count
# says later which of them were there (a war of ideas lists what was added while it ran)
Version = collections.namedtuple('Version', 'pages entries')
# one part of a change: the amount; what happened to the entry (added, removed, changed; result for what a recorded result
# did to the whole page); the entry's page (None for one with no page); its side; and each figure that changed, as (name, its
# value then, its value now). A part named others is the sum over `others` entries
Part = collections.namedtuple('Part', 'amount what entry side figures others', defaults=(None, None, (), 0))
Line = collections.namedtuple('Line', 'day score change moved')


# ------------------------------------------------------------------------------------------------ one version of the tables
def measure(content):
    """One version of the tables, with a State for every belief and claim page. The entries are the ones the page's own file
    lists (render_site.entries_json), so the record splits a Score the way the page does."""
    import outcome as OUTCOME, render_site as RS
    c = RS.Corpus(content, 'history')
    out = {}
    for pid in c.specs:
        kind = c.kind(pid)
        if kind not in ('belief', 'claim'): continue
        s = c.stats(pid); oc = s['outcome']
        entries, filed = {}, collections.Counter()
        for e in RS.entries_json(c, pid):
            place = e['section'], filed[e['section'], e['side']]
            filed[e['section'], e['side']] += 1
            if e['counted']:
                entries[e['page'], e['side'], None if e['page'] else place] = Entry(e['total_score'], tuple(e.get(f, 0.0) for f in FACTORS), place)
        state = State(kind, s['score'], 1.0, 0.0, None, entries)
        if oc and oc['up'] + oc['down'] > 0:
            lead, _ = OUTCOME.lead(c, oc, 'toward' if oc['up'] > 0 else 'against')      # the one the Score's own working names
            state = state._replace(open=oc['rest'], tilt=oc['up'] - oc['down'], settled_by=c.key[lead['page']])
        left = s['score'] - sum(worth(k[1], e, state) for k, e in entries.items())
        if abs(left) > 1e-4: raise ValueError(f'{c.key[pid]}: its Score is not the sum of its entries, by {left:+.6f}')
        out[c.key[pid]] = state
    return Version(out, len(c.rows[1]))


def worth(side, entry, state):
    """What an entry adds to its page's Score: its weight, signed by its side, for the share of the page a recorded result
    leaves open, and its weight again to the side the result came out on for the share it settles."""
    return SIGN[side] * entry.weight * state.open + state.tilt * abs(entry.weight)


def figures(was, now):
    """The figures on an entry's line that read differently now, in the order the line has them, so what it weighed then
    and what it weighs now can both be multiplied out."""
    return tuple((name, a, b) for name, a, b in zip(FACTORS, was.figures, now.figures) if f'{a:.2f}' != f'{b:.2f}')


def beside(a, b):
    """Every entry of either State as (the key it goes by, its line then, its line now), None where it was not listed. An
    entry that had no page of its own and was given one since is the same entry: the one that stands in its place now."""
    came = {key: e for key, e in b.entries.items() if key not in a.entries}
    standing, out = {(key[1], e.place): key for key, e in came.items()}, []
    for key, was in a.entries.items():
        now = b.entries.get(key)
        if now is None and key[0] is None:
            key = standing.get((key[1], was.place), key)
            now = came.pop(key, None)
        out.append((key, was, now))
    return out + [(key, None, now) for key, now in came.items()]


def moves(a, b):
    """What took a page from one State to the next, as Parts that add up to the change exactly, the heaviest first. The
    entries are weighed as the result recorded before left them, and a result recorded or changed since is one part:
    what it did to everything now filed, with what the record did to the line of the prediction it is filed on."""
    out, result = [], 0.0
    settled, by = (a.open, a.tilt) != (b.open, b.tilt), b.settled_by or a.settled_by
    for (page, side, _), was, now in beside(a, b):
        d = (worth(side, now, a) if now else 0.0) - (worth(side, was, a) if was else 0.0)
        if settled and page == by: result += d
        elif not (was and now): out.append(Part(d, 'added' if now else 'removed', page, side))
        elif d: out.append(Part(d, 'changed', page, side, figures(was, now)))
    if settled:
        result += sum(worth(key[1], e, b) - worth(key[1], e, a) for key, e in b.entries.items())
        side = 'for' if (b.tilt or a.tilt) > 0 else 'against'
        # how much of the question the result settles, counted toward the side it came out on
        out.append(Part(result, 'result', by, side, (('settled', SIGN[side] * a.tilt + 0.0, SIGN[side] * b.tilt + 0.0),)))
    return sorted(out, key=lambda m: (-abs(m.amount), m.what, m.entry or '', m.side))


def hundredths(amounts, total):
    """The amounts as whole hundredths that add up to `total` of them: each rounded down, and the ones still missing given
    to the amounts that lost most. Rounded one by one they could miss the change printed beside them by a hundredth."""
    low = [math.floor(x * 100) for x in amounts]
    order = sorted(range(len(amounts)), key=lambda i: low[i] - amounts[i] * 100)
    short = total - sum(low)
    for n in range(abs(short)):
        i = order[n % len(order)] if short > 0 else order[-1 - n % len(order)]
        low[i] += 1 if short > 0 else -1
    return low


def told(a, b, was, now):
    """What moved a page's Score from `was` to `now`, both as shown. The parts that moved it the way it went come first, the
    heaviest first, then the ones that pushed the other way. Where there are more than fit, the heaviest push the other way
    keeps a place, and the rest are one sum: naming the heaviest three alone once named three entries that pushed a Score
    down on a day it rose."""
    ms, way = moves(a, b), 1 if now > was else -1
    if not ms: return [Part(shown(now - was), 'others')]     # nothing changed but the last place of a sum
    parts = [m._replace(amount=n / 100) for m, n in zip(ms, hundredths([m.amount for m in ms], round((now - was) * 100))) if n]
    parts.sort(key=lambda m: -abs(m.amount))
    along, across = [m for m in parts if m.amount * way > 0], [m for m in parts if m.amount * way < 0]
    if len(parts) <= NAMED + 1: return along + across
    n = min(len(along), NAMED - 1 if across else NAMED)
    k = min(len(across), NAMED - n)
    rest = along[n:] + across[k:]
    return along[:n] + across[:k] + [Part(shown(sum(m.amount for m in rest)), 'others', others=len(rest))]


# ------------------------------------------------------------------------------------------------ the two files
def cell(parts):
    """A line's `moved` cell: one part after another, each its amount, what happened, the side, the entry, and each figure
    that changed with its two values. A dash stands for an entry with no page of its own."""
    out = []
    for m in parts:
        words = [f'{m.amount:+.2f}', m.what]
        if m.what == 'others': words.append(str(m.others))
        else: words += [m.side, urllib.parse.quote(m.entry, safe='') if m.entry else '-', *(w for name, a, b in m.figures for w in (name, f'{a:.2f}', f'{b:.2f}'))]
        out.append(' '.join(words))
    return '; '.join(out)


def parts(text):
    """The Parts a `moved` cell holds."""
    out = []
    for p in filter(None, (x.strip() for x in (text or '').split(';'))):
        amount, what, *w = p.split()
        if what == 'others': out.append(Part(float(amount), what, others=int(w[0]))); continue
        out.append(Part(float(amount), what, None if w[1] == '-' else urllib.parse.unquote(w[1]), w[0],
                        tuple((w[i], float(w[i + 1]), float(w[i + 2])) for i in range(2, len(w), 3))))
    return out


def _rows(content, name):
    path = os.path.join(content, name) if content else ''
    if not os.path.exists(path): return []
    with open(path, newline='', encoding='utf-8') as fh: return list(csv.DictReader(fh))


def read(content):
    """{page: [Line, ...]}, the oldest first. A Line's change is None on the day a page was first recorded, and its Score
    is None on a day the page was gone."""
    out = {}
    for d in _rows(content, FILE):
        lines = out.setdefault(d['page'], [])
        score = None if d['score'] == '' else float(d['score'])
        moved = parts(d['moved'])
        before = lines[-1].score if lines else 0.0
        lines.append(Line(d['day'], score, shown(score - before) if moved else None, moved))
    return out


def read_days(content):
    """[(day, the version of the tables it was worked out from, how many entries they held)], the oldest first."""
    return [(d['day'], d['commit'], int(d.get('entries') or 0)) for d in _rows(content, DAYS)]


def entries_at(days, day):
    """How many entries the tables held at the end of `day`, or None while the record has not reached it."""
    held = [d for d in days if d[0] <= day]
    return held[-1][2] if held and days[-1][0] >= day else None


def write(content, lines, days):
    """`lines` as (day, page, Score or None, Parts)."""
    with open(os.path.join(content, FILE), 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n'); w.writerow(COLS)
        for day, page, score, moved in sorted(lines, key=lambda l: l[:2]):
            w.writerow([day, page, '' if score is None else f'{score:.2f}', cell(moved)])
    with open(os.path.join(content, DAYS), 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n'); w.writerow(DAY_COLS); w.writerows(days)


# ------------------------------------------------------------------------------------------------ reading a page's record
def moved(lines):
    """Whether a page's Score has changed since it was first recorded, which is when its page shows the record."""
    return any(l.change is not None for l in lines)


def levels(lines):
    """[(day, Score)] to draw: every recorded Score, and before a claim's first line the +0.00 it had held until then."""
    out = [(l.day, l.score) for l in lines]
    if lines and lines[0].change is not None:
        out.insert(0, ((datetime.date.fromisoformat(lines[0].day) - datetime.timedelta(days=1)).isoformat(), 0.0))
    return out


def on(lines, day):
    """The Score a page had at the end of `day`, or None when it had no line by then or was gone."""
    held = [l for l in lines if l.day <= day]
    return held[-1].score if held else None


def window(days, length):
    """The last day recorded and the day `length` days before it, the earlier first."""
    end = datetime.date.fromisoformat(days[-1][0])
    return (end - datetime.timedelta(days=length)).isoformat(), end.isoformat()


def between(lines, start, end):
    """How far a page's Score moved from the end of one day to the end of another: (the day it is measured from, its Score
    then, its Score on the later day), or None when it has no Score on the later day. A page first recorded after `start`
    is measured from the first Score recorded for it; a claim has no line until its Score leaves zero, so where its first
    line is a change it held +0.00 until then."""
    now = on(lines, end)
    if now is None: return None
    then = on(lines, start)
    if then is not None: return start, then, now
    first = next(l for l in lines if l.day > start and l.score is not None)
    return (start, 0.0, now) if first is lines[0] and first.change is not None else (first.day, first.score, now)


def as_json(lines):
    """A page's record as data, the oldest day first. `change` is null on the day a page was first recorded, and `score` on
    a day the page was gone."""
    def part(m):
        if m.what == 'others': return dict(amount=m.amount, what=m.what, entries=m.others)
        out = dict(amount=m.amount, what=m.what, entry=m.entry, side=m.side)
        if m.figures: out['figures'] = {name: {'from': was, 'to': now} for name, was, now in m.figures}
        return out
    return [dict(day=l.day, score=l.score, change=l.change, moved=[part(m) for m in l.moved]) for l in lines]


def chart(lines, through):
    """The record as a drawing: steps, because a Score holds until its page's next line, over a line at 0, because a Score is
    more filed for than against above it and the other way below it. The highest and the lowest are named on the left, the last
    on the right and the first and last day underneath; the table under it carries every number, and page.js reads the day under
    the pointer from that table. The words are the page's own text and not part of the drawing, so they keep their size on a
    phone."""
    points, day = levels(lines), lambda d: datetime.date.fromisoformat(d).toordinal()
    first, last = points[0][0], max(through, points[-1][0])
    held = [v for _, v in points if v is not None]
    top, low = max(0.0, *held), min(0.0, *held)
    x = lambda d: f'{100 * (day(d) - day(first)) / (day(last) - day(first)):.4g}'
    y = lambda v: f'{100 * (top - v) / (top - low):.4g}'
    path, on_ = '', False
    for d, v in points:
        if v is None: path += f'H{x(d)}'; on_ = False
        else: path += (f'H{x(d)}V{y(v)}' if on_ else f'M{x(d)} {y(v)}'); on_ = True
    if on_: path += 'H100'
    said = lambda v: '0' if v == 0 else f'{v:+.2f}'
    marks = [(top, y(top)), (low, y(low))] + ([(0.0, y(0.0))] if 18 <= float(y(0.0)) <= 82 else [])
    end = points[-1][1]
    label = f'Score by day: {said(points[0][1])} on {first}, ' + (f'{said(end)} on {last}' if end is not None else f'gone on {points[-1][0]}')
    return (f'<div class="hc"><div class="hy">' + ''.join(f'<span style="top:{at}%">{said(v)}</span>' for v, at in marks) + '</div>'
            f'<div class="hp" role="img" aria-label="{label}; highest {said(max(held))}, lowest {said(min(held))}">'
            f'<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path class="z" d="M0 {y(0.0)}H100"/><path d="{path}"/></svg>'
            + (f'<i style="top:{y(end)}%"></i>' if end is not None else '') + '</div><div class="hy">'
            + (f'<span style="top:{y(end)}%">{said(end)}</span>' if end is not None else '')
            + f'</div><p><span>{first}</span><span>{last}</span></p></div>')


# ------------------------------------------------------------------------------------------------ the versions in the repository
class Repo:
    """The versions of the tables a repository holds. `ref` is where the default branch stands in it."""

    def __init__(self, root, ref='HEAD'):
        self.root, self.ref = root, ref

    def git(self, *args, raw=False):
        r = subprocess.run(['git', '-C', self.root, *args], capture_output=True)
        if r.returncode: raise RuntimeError(f'git {" ".join(args[:3])} failed: {r.stderr.decode("utf-8", "replace").strip()}')
        return r.stdout if raw else r.stdout.decode('utf-8').strip()

    def versions(self, before):
        """[(day, [commit, ...])]: every UTC day before `before` on which the tables were changed, the oldest first, with
        the versions of that day, the last first. Only the default branch's own line of commits is read, so work is
        counted from the day it was merged and not from the day it was written."""
        if self.git('rev-parse', '--is-shallow-repository') == 'true':
            raise RuntimeError('This copy of the repository holds only its latest versions, so past days cannot be worked out '
                               'from it. Fetch the whole history first (git fetch --unshallow --filter=blob:none).')
        def changed(*paths): return set(self.git('log', '--first-parent', '--format=%H', self.ref, '--', *paths).split())
        tables, book, filed, day, days = changed(*TABLES), changed(WORKBOOK), False, '', {}
        now = after = time.time(); put = {}
        for line in self.git('log', '--first-parent', '--format=%H %ct', self.ref).split('\n'):      # the last first
            commit, at = line.split()
            # nothing was put there in the future: a version dated so came from a wrong clock, and counts from the one after it
            put[commit] = after = int(at) if int(at) <= now else after
        for commit in reversed(put):
            # a version dated before the one it follows was put there after it, so it counts from that one's day
            day = max(day, datetime.datetime.fromtimestamp(put[commit], datetime.timezone.utc).date().isoformat())
            filed = filed or commit in tables
            if commit in (tables if filed else book): days.setdefault(day, []).insert(0, commit)
        return [(d, commits) for d, commits in days.items() if d < before]

    def holds(self, commit):
        """Whether the repository has a version of that name."""
        return subprocess.run(['git', '-C', self.root, 'cat-file', '-e', f'{commit}^{{commit}}'], capture_output=True).returncode == 0

    def counted_from(self):
        """The version the run that last wrote the record was working from, or '' when none has: its code is the rule the record was
        counted by, and its wars and bets are the ones that run had in hand. The run names it in what it writes, because a push that
        loses a race goes on top of whatever got there first. Without a name it is the version that holds what was written."""
        said = self.git('log', '-1', '--format=%H%n%B', self.ref, '--', *(AT + 'content/' + f for f in (FILE, DAYS, RECOUNT.FILE)))
        named = re.search(rf'(?m)^{COUNTED_FROM}: ([0-9a-f]{{40}}|[0-9a-f]{{64}})$', said)
        return named.group(1) if named and self.holds(named.group(1)) else said.split('\n')[0]

    def beside(self, commit, names, into):
        """Those of `names` that stood in the content folder at `commit`, written under `into`."""
        for p in self.git('ls-tree', '--name-only', commit, '--', *(AT + 'content/' + n for n in names)).split():
            with open(os.path.join(into, os.path.basename(p)), 'wb') as fh: fh.write(self.git('show', f'{commit}:{p}', raw=True))

    def tables(self, commit, into):
        """The tables as they stood at `commit`, written under `into`. Returns what render_site.Corpus reads them from."""
        folder = bool(self.git('ls-tree', commit, '--', *TABLES))
        with tarfile.open(fileobj=io.BytesIO(self.git('archive', commit, AT + 'content' if folder else WORKBOOK, raw=True))) as t:
            t.extractall(into, filter='data')
        return os.path.join(into, *(AT + 'content' if folder else WORKBOOK).split('/'))

    def code_changed(self, since=None, by=None):
        """Whether any of the site's code but its tests has changed since the version `since`, or since the one the record was last
        counted from, so the rule may have. `by` is the version to compare it with, the newest when none is given."""
        at = since or self.counted_from()
        return not at or bool(self.git('diff', '--name-only', at, by or self.ref, '--', AT + '*.py', f':(exclude){AT}test_*.py'))


class Unreadable(Exception):
    """No version of the tables around a day can be read by the code in force now."""


def at_end_of(repo, day):
    """{page: State} at the end of `day`, from the last version of the tables the default branch held by then that can be
    read. A day whose own versions cannot be is worked out from the day before it, as its pages were."""
    held = repo.versions((datetime.date.fromisoformat(day) + datetime.timedelta(days=1)).isoformat())
    if not held: raise RuntimeError(f'The repository holds no tables from {day} or before.')
    for on_, commits in reversed(held[-LOOK_BACK:]):
        got = _measure((repo.root, repo.ref, commits))
        if not isinstance(got, str): return got[1].pages
        print(f'::warning::The tables of {on_} cannot be read by the code in force now ({got})')
    raise Unreadable(f'no tables from {day} or the days before it can be read')


def _measure(job):
    """One day, in a process of its own: the last of its versions that can be read, as (commit, its Version), or in words
    why the last of them cannot be. Only the tables are ever the reason: a version git cannot hand over, or a machine out of
    room, stops the run, and the next night's tries again. A day left out for that would be left out for good."""
    root, ref, commits = job
    said = None
    for commit in commits:
        with tempfile.TemporaryDirectory(prefix='history-') as d:
            content = Repo(root, ref).tables(commit, d)
            try: return commit, measure(content)
            except Exception as e:
                if isinstance(e, MemoryError) or (isinstance(e, OSError) and not isinstance(e, FileNotFoundError)): raise
                said = said or f'{type(e).__name__}: {e}'
    return said


def states(repo, versions):
    """Each day measured, in order. Days are worked out side by side, one to a processor, and only a few are held at a
    time, however many there are."""
    from concurrent.futures import ProcessPoolExecutor
    jobs, n = [(repo.root, repo.ref, commits) for _, commits in versions], os.cpu_count() or 1
    if len(jobs) < 2 or n < 2: yield from map(_measure, jobs); return
    with ProcessPoolExecutor(max_workers=min(len(jobs), n)) as pool:
        ahead = collections.deque()
        for job in jobs:
            ahead.append(pool.submit(_measure, job))
            if len(ahead) > n: yield ahead.popleft().result()
        while ahead: yield ahead.popleft().result()


# ------------------------------------------------------------------------------------------------ the record
def lines_of(day, a, b, last):
    """The lines a day adds: `a` the version before it ({} on the first day), `b` its own, and `last` {page: the Score on its
    last line, None once gone}, which is brought up to date in place."""
    out = []
    for page in sorted(set(b) | {p for p, v in last.items() if v is not None}):
        q = b.get(page)
        if q is None: line = (None, [])
        else:
            now, was = shown(q.score), last.get(page) or 0.0
            if page not in a: line = (now, []) if q.kind == 'belief' or now or page in last else None
            elif now != was: line = (now, told(a[page], q, was, now))
            else: line = (now, []) if q.kind == 'belief' and page not in last else None
        if line: out.append((day, page, *line)); last[page] = line[0]
    return out


def agrees(state, last):
    """Whether the record says of its last day what the rule in force now says of it."""
    return (all(shown(q.score) == (last.get(p) or 0.0) and not (p in last and last[p] is None) for p, q in state.items())
            and all(p in state for p, v in last.items() if v is not None))


def off_the_branch(held, versions):
    """Whether a recorded day was worked out from a version the default branch does not have on that day."""
    has = dict(versions)
    return any(commit not in has.get(day, ()) for day, commit, _ in held)


def up_to_date(content, repo):
    """Whether the last day recorded reads the same by the rule in force now. While it does not, the rule has changed and no
    war or pool has been counted on past the change yet, so nothing may be settled by it (marks.py)."""
    held = read_days(content)
    if not held: return True
    got = _measure((repo.root, repo.ref, held[-1][1:2]))
    return not isinstance(got, str) and agrees(got[1].pages, {p: ls[-1].score for p, ls in read(content).items()})


def running(content, repo):
    """The wars still running and the pools still open, each as recount.Running, in the two ways a change in the rule is left out
    of them (recount.py): those that had begun by the last recorded day and that the run which last wrote the record had in hand,
    which go on from what is recorded; and each other one that is older than the site's code, by the tables it began from. One
    that run had in hand and whose day is not recorded yet has met all there is until the code changes again. Beside each of the
    second kind is whether the record can speak for it should those tables not be readable: it can for one that run had in hand,
    and for one that began by the same code as the record was last counted by."""
    import market as MK, wars as WARS
    held, at, changed, begun, since, older, table = read_days(content), repo.counted_from(), repo.code_changed(), [], [], {}, RECOUNT.read(content)
    with tempfile.TemporaryDirectory(prefix='history-') as d:
        if at: repo.beside(at, (WARS.FILE, os.path.basename(MK.path_of(d))), d)
        in_hand = {t.which for t in RECOUNT.running(WARS.read(d), MK.read(d), {})}
    for t in RECOUNT.running(WARS.read(content), MK.read(content), MK.read_marks(content)):
        if held and t.began <= held[-1][0] and (t.which in in_hand or not t.commit): begun.append(t); continue
        if t.which in in_hand and not changed: continue
        if t.commit and t.commit not in older: older[t.commit] = not repo.holds(t.commit) or repo.code_changed(t.commit)
        # one with a line whose code is again what it was when it began has nothing left to leave out
        if older.get(t.commit) or t.which in table: since.append((t, t.which in in_hand or repo.holds(t.commit) and not repo.code_changed(t.commit, at)))
    return begun, since


class Stopped(RuntimeError):
    """The job cannot tell a change in the rule from something filed, or cannot read a day. Nothing is written, so the next run
    meets the same tables, and nothing is settled until somebody has put it right."""


class BothWays:
    """The recorded days as the record has them and as the rule in force counts them: `at` is {page: (day, version, its Score by
    the record, its Score by the rule in force, its kind)}, on the newest recorded day both have it on. The days are taken in
    order, and only the ones read from the version the record was read from, so the tables are the same and the rule is not."""

    def __init__(self, lines, held):
        self.recorded, self.at, self.taken = {d[:2] for d in held}, {}, set()
        self.lines, self.score = collections.deque(sorted((l[:3] for l in lines), key=lambda l: l[:2])), {}

    def take(self, day, commit, state):
        if (day, commit) not in self.recorded: return
        self.taken.add((day, commit))
        while self.lines and self.lines[0][0] <= day:
            _, page, score = self.lines.popleft(); self.score[page] = score
        for page, s in state.items():
            was = self.score.get(page, 0.0)
            if was is not None: self.at[page] = (day, commit, was, shown(s.score), s.kind)


def counted_again(repo, commit):
    """Every page of one version of the tables by the rule in force, or in words why it cannot be had."""
    if not repo.holds(commit): return 'the repository has no version of that name'
    got = _measure((repo.root, repo.ref, (commit,)))
    return got if isinstance(got, str) else got[1].pages


def recounted(content, repo, both, today):
    """recounts.csv as this run leaves it (recount.py): how far the change in the rule that this run met moved each belief, and
    the page of each war still running and each pool still open. `both` is BothWays.at, empty when the last day recorded reads
    as the record has it. A war or a pool goes on from the record when it had begun by the day its page was counted both ways
    on, and otherwise is counted on the tables it began from. Where the code in force cannot count those, the record speaks for it
    if it can. One that nothing tells it for stops the job (Stopped): written down as if it had met nothing, it would be settled
    with the change still in it. One whose row names no version goes on as it is."""
    table, (begun, since), own, lost = RECOUNT.read(content), running(content, repo), {}, []
    by_the_record = lambda which, page: RECOUNT.met(table, which, *both[page][:4], today)
    for page, (*_, kind) in both.items():
        if kind == 'belief': by_the_record(RECOUNT.belief(page), page)
    changed = any(was != now for _, _, was, now, _ in both.values())
    for t in begun:
        if t.page in both and both[t.page][0] >= t.began: by_the_record(t.which, t.page)
        elif changed: since.append((t, True))
    for t, told in since: own.setdefault(t.commit, []).append((t, told))
    for commit, things in own.items():
        pages = counted_again(repo, commit)
        for t, told in things:
            name = ' '.join(filter(None, t.which[:3]))
            if not isinstance(pages, str):
                if t.page in pages: RECOUNT.whole(table, t.which, t.began, commit, t.start, shown(pages[t.page].score), today)
            elif told and not changed: continue         # every recorded day reads as it did, so the record says nothing has moved
            elif told and t.page in both or not commit:
                print(f'::warning::The tables {name} began from cannot be counted again, so what a change in the rule did to it is read from the record ({commit or "no version is named"}: {pages})')
                if t.page in both: by_the_record(t.which, t.page)
            else: lost.append(f'{name} ({commit}: {pages})')
    if lost: raise Stopped('What a change in the rule did cannot be told for ' + ', '.join(lost) + ', because the tables it began from cannot be counted by the code in force now and the record cannot say it either. The record is left as it is, and nothing is settled until it can be told.')
    return table


def every_day_again(today, pushed=False):
    """Whether tonight's run works every day out again whatever the last day says, as it does on a Sunday: a change in the
    rule that moves no Score on the last day recorded can still move one on a day before it. A run a change to the code
    started leaves that to the night's, because no war and no bet waits for it."""
    return not pushed and datetime.date.fromisoformat(today).weekday() == 6


def update(content, repo, today, every=False):
    """Bring the record up to date with every day before `today`, and write down what a change in the rule did (recount.py).
    Returns what was done, as the days added, whether what was already there was written out again and whether a change was written
    down, or None when there was nothing to do.

    A day none of whose versions can be read by the code in force now is said and left out: its changes fall on the next
    day that can be read. It is tried again whenever every day is."""
    versions = repo.versions(today)
    held, pages = read_days(content), read(content)
    lines = [(l.day, p, l.score, l.moved) for p, ls in pages.items() for l in ls]
    last = {p: ls[-1].score for p, ls in pages.items()}
    a, days, again, both = {}, list(held), every or not held or off_the_branch(held, versions), BothWays(lines, held)
    if not again:
        got = next(states(repo, [v for v in versions if v[0] == held[-1][0]]))
        again = isinstance(got, str) or (got[0], got[1].entries) != held[-1][1:] or not agrees(got[1].pages, last)
        if not again: a = got[1].pages
    if again: a, lines, last, days = {}, [], {}, []
    new = [v for v in versions if not days or v[0] > days[-1][0]]
    for (day, commits), got in zip(new, states(repo, new)):
        if isinstance(got, str): print(f'::warning::The tables of {day} cannot be read by the code in force now, so that day is left out ({got})'); continue
        commit, b = got
        if commit != commits[0]: print(f'::warning::The last tables of {day} cannot be read by the code in force now, so that day is worked out from the ones before them ({commit})')
        if again: both.take(day, commit, b.pages)
        lines += lines_of(day, a, b.pages, last); a = b.pages; days.append((day, commit, b.entries))
    if not days: raise Stopped('No day could be worked out, so the record is left as it is.')
    if again and held and held[-1][:2] not in both.taken:       # its day was worked out from another version, or not at all
        got = counted_again(repo, held[-1][1])
        if not isinstance(got, str): both.take(*held[-1][:2], got)
        elif not both.at and any(repo.holds(commit) for _, commit, _ in held):
            raise Stopped(f'None of the days recorded can be counted by the code in force now ({got}), so what it changed cannot be told from what was filed. The record is left as it is.')
        else: print(f'::warning::The last day recorded cannot be counted again, so what a change in the rule did is read from the newest day before it that can be ({got})')
    table = recounted(content, repo, both.at, today)
    texts = lambda: [open_text(os.path.join(content, f)) or '' for f in (FILE, DAYS)]
    before, met = texts(), RECOUNT.read(content); write(content, lines, days); RECOUNT.write(content, table); after = texts()
    recounts = RECOUNT.read(content) != met
    if before == after and not recounts: return None
    # a day added goes under the ones already there, so whatever else has changed was written out again
    return dict(days=[d[0] for d in days if d not in held], again=not all(b.startswith(a) for a, b in zip(before, after)), recounts=recounts)


def open_text(path):
    if not os.path.exists(path): return None
    with open(path, encoding='utf-8', newline='') as fh: return fh.read()


def record(content=CONTENT, repo=None, today=None, run=None, root=None, pushed=False):
    """update(), then put what it wrote on the default branch, with the version it was worked out from (Repo.counted_from), and
    start the publish. `pushed` says a change to the code started this run and not the clock."""
    import intake as IN
    root = root or IN.ROOT
    repo, today = repo or Repo(root), today or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    every = every_day_again(today, pushed)
    done = update(content, repo, today, every)
    if done is None: return None
    git = IN.Git(run or IN.subprocess_runner, root); at = git.version()
    git.identity()
    added = ', '.join(done['days'][:3]) + (f' and {len(done["days"]) - 3} more days' if len(done['days']) > 3 else '')
    said = ('Write every day of the Score history out again' if done['again'] else f'Add {added} to the Score history' if added else
            'Write down what a change in how Scores are counted did') + (f'\n\n{COUNTED_FROM}: {at}' if at else '')
    git.push_master([os.path.join(content, f) for f in (FILE, DAYS, RECOUNT.FILE)], said, lambda: update(content, repo, today, every))
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--waiting', action='store_true', help='print how many days are to be added, and one more when the days already there have to be worked out again or a change in the rule left out of a war or a bet, and stop')
    ap.add_argument('--record', action='store_true', help='bring the record up to date, commit and push')
    ap.add_argument('--write', action='store_true', help='bring the record up to date (history.csv, history_days.csv and recounts.csv) and stop')
    ap.add_argument('--all', action='store_true', help='with --write: work every day out again')
    ap.add_argument('--pushed', action='store_true', help='with --waiting or --record: a change to the code started this run, so a Sunday\'s round is left to the night')
    ap.add_argument('--content', default=CONTENT, help='the content folder (default: this repository\'s)')
    ap.add_argument('--repo', default=os.path.dirname(os.path.dirname(HERE)), help='the repository to read past versions from (default: this one)')
    ap.add_argument('--ref', default='HEAD', help='where the default branch stands in it (default: HEAD)')
    ap.add_argument('--today', help='the day to stop before, YYYY-MM-DD (default: today, UTC)')
    a = ap.parse_args(argv)
    repo, today = Repo(a.repo, a.ref), a.today or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    if not (a.record or a.write):
        days, versions = read_days(a.content), repo.versions(today)
        # a day left out is not tried every night, and one that gained a version after it was recorded is
        new = [v for v in versions if not days or v[0] >= days[-1][0] and (v[0], v[1][0]) != days[-1][:2]]
        print(len(new) + off_the_branch(days, versions) + bool(every_day_again(today, a.pushed) or repo.code_changed() or running(a.content, repo)[1]))
        return 0
    try: done = record(a.content, repo, today, pushed=a.pushed) if a.record else update(a.content, repo, today, a.all)
    except Stopped as why: print(f'::error::{why}'); return 1
    print('nothing to add' if done is None else ('written out again; ' if done['again'] else '') + f'added {", ".join(done["days"]) or "no day"}'
          + ('; wrote down what a change in the rule did' if done['recounts'] else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
