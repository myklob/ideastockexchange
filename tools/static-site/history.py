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
                    shows only on an older day waits for Sunday or Monday, when every day is worked out again whatever the
                    last says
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
    python3 history.py --lines             is every line of the tables of wars and bets one the site can read (ledger.py)

The record sits behind the same wall as marks.csv and wars.csv: Scores are read to write it, and no scorer reads it
(test_history.py). It is not what a bet or a war is held to: those keep the number written down for them. The job that
keeps it also writes down what a change in the rule did (recount.py), so that it can be left out of what they compare. To a
belief it is read from the last day recorded, which the record has by the old rule and the run has just counted by the new.
To the page of a war still running or a pool still open it is read at the moment the change was put there (Chain): the tables
as the pages last showed them before it, counted by the code before it and by its own."""
import argparse, bisect, collections, csv, datetime, io, itertools, json, math, os, re, subprocess, sys, tarfile, tempfile, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from market import shown        # a Score at the two decimals a page shows, one rule for a bet, a war and this record
import recount as RECOUNT

CONTENT = os.path.join(HERE, 'content')
FILE, DAYS = 'history.csv', 'history_days.csv'
COUNTED_FROM = 'Counted-from'                # what names, in a commit of the record, the version it was worked out from
PULLED = re.compile(r"Merge (?:branch '|remote-tracking branch '[^/']+/)(?:master|main)'")      # what git calls a merge that brings the default branch in
COLS, DAY_COLS = ('day', 'page', 'score', 'moved'), ('day', 'commit', 'entries')
AT = 'tools/static-site/'                    # where the tables sit in the repository
TABLES = (AT + 'content/pages.csv', AT + 'content/edges.csv')
WORKBOOK = AT + 'ISE_Data_Entry.xlsx'        # what the first days were kept in, before the tables were files
CODE = (f':(glob){AT}*.py', f':(exclude,glob){AT}test_*.py', AT + 'wording.csv')   # the code a Score is counted by, with the one table that is part of it (similarity.KEPT)
BESIDE = (f':(glob){AT}*', CODE[1], f':(exclude){WORKBOOK}')           # that code with every file that sits beside it
NAMED = 3                                    # how many entries a line names before the rest become one sum
TRIES = 12                                   # how many versions of the tables are tried, each way, for one that two versions of the code can count
LONG = 1800                                  # the seconds one count of the tables may take before the run is stopped (it takes about ten)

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
# one version the default branch has held: its name, the UTC day it was put there, and whether it changed the tables and the code
At = collections.namedtuple('At', 'commit day tables code')
# what a version's own code is asked for its Scores with, in a process that has that code and no other to import. Only the code and
# the tables are ever the reason they cannot be had: a machine out of room ends the process with no answer, which stops the run
ASK = '''import json, os, sys
sys.path.insert(0, os.getcwd())
try:
    import history
    got = (history.posted(sys.argv[1], json.loads(sys.argv[3])) if len(sys.argv) > 3 else
           history.scores(sys.argv[1]) if hasattr(history, 'scores') else         # the versions of 26 and 27 December 2026 had measure() alone
           {page: history.shown(s.score) for page, s in history.measure(sys.argv[1]).pages.items()})
except Exception as e:
    if isinstance(e, MemoryError) or isinstance(e, OSError) and not isinstance(e, FileNotFoundError): raise
    got = f'{type(e).__name__}: {e}'
with open(sys.argv[2], 'w', encoding='utf-8') as fh: json.dump(got, fh)
'''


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


def scores(content):
    """{page: its Score, at the two decimals a page shows} for every belief and claim page of one version of the tables. Every later
    version of the site asks this of every earlier one that a war of ideas or a bet has lived through (Repo.count), so its name, what it
    is given and what it gives back stay as they are."""
    import render_site as RS
    c = RS.Corpus(content, 'history')
    return {c.key[p]: shown(RS.score_value(c, p)) for p in c.specs if c.kind(p) in ('belief', 'claim')}


def posted(content, pools):
    """For each of `pools`, as [the page it is on, how many entries the tables held as it opened, the day it opened], the accounts that have added
    anything to the page or to a page beneath it since, in one version of the tables. It is asked of the version a pool's last day ended with
    (Repo.posted), so like scores() it keeps its name, what it is given and what it gives back."""
    import render_site as RS
    c = RS.Corpus(content, 'history')
    return [sorted(RS.posted_since(c, *p)) for p in pools]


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
    """The versions of the site a repository holds. `ref` is where the default branch stands in it."""

    def __init__(self, root, ref='HEAD'):
        self.root, self.ref, self.held, self.counted, self.has = root, ref, (None, []), {}, {}

    def git(self, *args, raw=False):
        r = subprocess.run(['git', '-C', self.root, *args], capture_output=True)
        if r.returncode: raise RuntimeError(f'git {" ".join(args[:3])} failed: {r.stderr.decode("utf-8", "replace").strip()}')
        return r.stdout if raw else r.stdout.decode('utf-8').strip()

    def own(self, tip):
        """The versions the default branch itself has held up to `tip`, the last first, as {version: when it was made}, and {a merge: what the branch held
        before it} for every merge made the other way round. What the branch held before a merge is its first parent, unless its own words say that
        the default branch is what came in (PULLED): somebody who has committed in a clone, pulls and pushes makes it the second."""
        made, own, turned = {}, {}, {}
        for said in self.git('log', '--format=%H %ct %P%x09%s', tip).split('\n'):
            of, _, subject = said.partition('\t'); commit, at, *parents = of.split(); made[commit] = int(at), parents, subject
        while tip:
            own[tip], parents, subject = made[tip]
            if len(parents) > 1 and PULLED.match(subject): turned[tip] = parents[1]
            tip = turned.get(tip) or next(iter(parents), '')
        return own, turned

    def line(self):
        """Every version the default branch has held, as At, the first first. Only the branch's own line of commits is read, so work
        counts from the day it was merged and not from the day it was written."""
        tip = self.git('rev-parse', self.ref)
        if self.held[0] == tip: return self.held[1]
        if self.git('rev-parse', '--is-shallow-repository') == 'true':
            raise RuntimeError('This copy of the repository holds only its latest versions, so past days cannot be worked out '
                               'from it. Fetch the whole history first (git fetch --unshallow --filter=blob:none).')
        own, turned = self.own(tip)
        def changed(*paths):
            """The versions that changed any of `paths` from what the branch held before them."""
            said = set(self.git('log', '--first-parent', '--format=%H', tip, *turned.values(), '--', *paths).split())
            return said - set(turned) | {commit for commit, before in turned.items() if self.git('diff', '--name-only', before, commit, '--', *paths)}
        tables, book, code = changed(*TABLES), changed(WORKBOOK), changed(*CODE)
        put, now = [], time.time(); after = now
        for commit, at in own.items():
            # nothing was put there in the future: a version dated so came from a wrong clock, and counts from the one after it
            after = at if at <= now else after; put.append((commit, after))
        out, day, filed = [], '', False
        for commit, at in reversed(put):
            # a version dated before the one it follows was put there after it, so it counts from that one's day
            day = max(day, datetime.datetime.fromtimestamp(at, datetime.timezone.utc).date().isoformat())
            filed = filed or commit in tables
            out.append(At(commit, day, commit in (tables if filed else book), commit in code))
        self.held = tip, out
        return out

    def versions(self, before):
        """[(day, [commit, ...])]: every UTC day before `before` on which the tables were changed, the oldest first, with
        the versions of that day, the last first."""
        days = {}
        for v in self.line():
            if v.tables and v.day < before: days.setdefault(v.day, []).insert(0, v.commit)
        return list(days.items())

    def runs(self):
        """[(what a run of the job put on the branch, the version it was working from)] for every run that wrote the record, the last first. The code
        of that version is the rule the run counted by, and its wars and bets are the ones it had in hand. A run names it in what it
        writes, because a push that loses a race goes on top of whatever got there first. What anybody else has written into those files
        since says nothing of it."""
        place = {v.commit: i for i, v in enumerate(self.line())}
        said = self.git('log', '--full-history', f'--grep=^{COUNTED_FROM}: ', '--format=%H%n%B%x00', self.ref, '--', *(AT + 'content/' + f for f in (FILE, DAYS, RECOUNT.FILE)))
        ran = [(run.split()[0], name) for run in said.split('\0') for name in re.findall(rf'(?m)^{COUNTED_FROM}: ([0-9a-f]+)$', run)]
        return sorted((r for r in ran if all(commit in place for commit in r)), key=lambda r: -place[r[0]])

    def code_changed(self):
        """Whether the site's code has changed since the record was last counted, so the rule may have."""
        ran = self.runs()
        return not ran or any(v.code for v in itertools.takewhile(lambda v: v.commit != ran[0][1], reversed(self.line())))

    def holds(self, commit):
        """Whether the repository has a version of that name."""
        return subprocess.run(['git', '-C', self.root, 'cat-file', '-e', f'{commit}^{{commit}}'], capture_output=True).returncode == 0

    def pages(self, commit):
        """The keys of the beliefs and claims the tables have at `commit`: the pages that lead with a Score."""
        if commit not in self.has:
            rows = csv.DictReader(io.StringIO(self.git('show', f'{commit}:{TABLES[0]}', raw=True).decode('utf-8', 'replace')))
            self.has[commit] = {d.get('key') for d in rows if (d.get('kind') or 'claim') in ('belief', 'claim')}
        return self.has[commit]

    def beside(self, commit, names, into):
        """Those of `names` that stood in the content folder at `commit`, written under `into`."""
        for p in self.git('ls-tree', '--name-only', commit, '--', *(AT + 'content/' + n for n in names)).split():
            with open(os.path.join(into, os.path.basename(p)), 'wb') as fh: fh.write(self.git('show', f'{commit}:{p}', raw=True))

    def unpack(self, commit, into, *paths):
        with tarfile.open(fileobj=io.BytesIO(self.git('archive', commit, *paths, raw=True))) as t: t.extractall(into, filter='data')

    def tables(self, commit, into):
        """The tables as they stood at `commit`, written under `into`. Returns what render_site.Corpus reads them from."""
        where = AT + 'content' if self.git('ls-tree', commit, '--', *TABLES) else WORKBOOK
        self.unpack(commit, into, where)
        return os.path.join(into, *where.split('/'))

    def count(self, code, tables):
        """scores() of the tables at one version by the code of another, or in words why that code cannot count them."""
        if (code, tables) not in self.counted:
            with tempfile.TemporaryDirectory(prefix='history-') as d:
                self.counted[code, tables] = self.ask(code, self.tables(tables, os.path.join(d, 'tables')), d)
        return self.counted[code, tables]

    def posted(self, code, tables, pools):
        """posted() of the tables at one version by the code of another, or in words why that code cannot say."""
        with tempfile.TemporaryDirectory(prefix='history-') as d: return self.ask(code, self.tables(tables, os.path.join(d, 'tables')), d, pools)

    def ask(self, code, content, into, pools=None):
        """scores() of tables that lie in a folder, or posted() where `pools` are given, by the code of a version, which is written under `into` and
        run in a process of its own."""
        at, said = os.path.join(into, 'code'), os.path.join(into, 'said.json'); self.unpack(code, at, *BESIDE)
        r = subprocess.run([sys.executable, '-B', '-c', ASK, content, said, *([] if pools is None else [json.dumps(pools)])], cwd=os.path.join(at, *AT.strip('/').split('/')),
                           env={k: v for k, v in os.environ.items() if not k.startswith('PYTHON')}, capture_output=True, text=True, timeout=LONG)
        if r.returncode or not os.path.exists(said): raise RuntimeError(f'The code at {code} ended without saying how it counts the tables: {r.stderr.strip()[-600:] or "it gave no reason"}')
        with open(said, encoding='utf-8') as fh: return json.load(fh)


class Unreadable(Exception):
    """No version there was by the end of a day can be counted by its own code."""


class Untold(Exception):
    """What a change in the code did to a Score cannot be told."""


def last(places, i):
    """The last of `places`, which are in order, that is not after `i`, or the first version of all."""
    n = bisect.bisect_right(places, i)
    return places[n - 1] if n else 0


class Chain:
    """The default branch as one version after another, each by its place, with the code and the tables that stood there. It says which
    version the pages showed at any time, and what a change in the code did to every Score at the moment it was put there: the tables as
    the pages last showed them before it, counted by the code before it and by its own. A version whose own code cannot count its own tables is
    never published, and the pages go on showing the one before it. Nothing here goes by what stood after `upto`, the last place that has
    a part in what is asked: the newest for a war still running, and for one that is over the version its page showed when its last day ended."""

    def __init__(self, repo):
        self.repo, self.line, self.told = repo, repo.line(), {}
        self.place = {v.commit: i for i, v in enumerate(self.line)}
        self.codes, self.tables = [i for i, v in enumerate(self.line) if v.code], [i for i, v in enumerate(self.line) if v.tables]

    def name(self, i, k):
        """The version of the code that stood at place `i` and the version of the tables that stood at place `k`."""
        return self.line[last(self.codes, i)].commit, self.line[last(self.tables, k)].commit

    def counts(self, i, k):
        """The Scores by the code that stood at place `i`, of the tables that stood at place `k`, or in words why it cannot count them."""
        return self.repo.count(*self.name(i, k))

    def has(self, page, i):
        """Whether the tables that stood at place `i` have a page of that name that leads with a Score."""
        return page in self.repo.pages(self.name(i, i)[1])

    def ahead(self, changes):
        """Counts side by side what the changes at these places will ask for when nothing is wrong with them."""
        from concurrent.futures import ThreadPoolExecutor
        jobs = dict.fromkeys(self.name(*j) for i in changes for j in ((i - 1, i - 1), (i, i - 1), (i, i)))
        with ThreadPoolExecutor(max_workers=os.cpu_count() or 1) as pool: list(pool.map(lambda job: self.repo.count(*job), jobs))

    def by(self, day):
        """The place of the last version put there by the end of `day`, or of the newest where no day is named. It is -1 where there is none."""
        return sum(not day or v.day <= day for v in self.line) - 1

    def published(self, i):
        """The place of the version the pages showed while the one at place `i` was the last there was."""
        why, first = 'the repository holds none', max((p[0] for p in (self.codes, self.tables) if p), default=0)
        while i >= first:
            got = self.counts(i, i)
            if not isinstance(got, str): return i
            why, i = got, max(last(self.codes, i), last(self.tables, i)) - 1
        raise Unreadable(why)

    def until(self, i, upto):
        """The place of the last version that had the code put there at place `i`."""
        return min(upto, next((k for k in self.codes if k > i), len(self.line)) - 1)

    def under(self, i, upto):
        """The places at which the code put there at place `i` stood beside other tables, the first first."""
        return [i] + [k for k in self.tables if i < k <= self.until(i, upto)]

    def first(self, i, upto):
        """The place of the first version the pages showed by the code put there at place `i`, or None where it could count none of the tables it
        stood beside, so that no page ever showed a Score of its."""
        return next((k for k in self.under(i, upto) if not isinstance(self.counts(i, k), str)), None)

    def did(self, i, upto):
        """What the change in the code at place `i` did, as (the place of the code before it, the place of the tables both counted,
        {page: its Score by the one}, {page: its Score by the other}). None for code no page ever showed a Score of: what it changed is met with
        the change after it."""
        which = i, self.until(i, upto)
        if which not in self.told: self.told[which] = self._did(*which)
        return self.told[which]

    def _did(self, i, upto):
        if self.first(i, upto) is None:
            if i == self.codes[-1]: raise Untold(f'the newest code ({self.line[i].commit}) cannot count the tables it stands beside: {self.counts(i, i)}')
            return None
        try: old = last(self.codes, self.published(i - 1))
        except Unreadable as why: raise Untold(f'no code before {self.line[i].commit} can count the tables it stood beside: {why}')
        for k in self.around(i, upto):
            was, now = self.counts(old, k), self.counts(i, k)
            if not isinstance(was, str) and not isinstance(now, str): return old, k, was, now
        raise Untold(f'no tables can be counted both by the code at {self.line[i].commit} and by the code before it')

    def around(self, i, upto):
        """The places of the tables a change in the code at place `i` is counted on, in the order they are tried. What was filed counts by the code
        a page first showed it by, so the tables are the ones the pages last showed by the code before the change: the ones that stood just before
        it, unless that code could not count those. Where the new code cannot count them, they are the first the pages showed by the new one, which
        leaves what was filed with the change to the code before it. Where neither will do, the nearest that both codes can count are taken, from
        before the change and then from after it."""
        shown, first = self.published(i - 1), self.first(i, upto)
        yield shown
        yield first
        yield from itertools.islice((k for k in reversed(self.tables) if k < i and k != last(self.tables, shown)), TRIES)
        yield from itertools.islice((k for k in self.under(i, upto) if k > first), TRIES)

    def did_to(self, page, i, since, upto):
        """The same for one page, as (the place of the tables, its Score before, its Score after), or None. A page that was gone when the
        change came is read on the tables of the last version shown that had it, from the one at `since` on, which did."""
        got = self.did(i, upto)
        if got is None: return None
        old, k, was, now = got
        if page in was and page in now: return k, was[page], now[page]
        for k in itertools.chain((self.shown_with(page, since, i - 1),), self.around(i, upto)):
            if not self.has(page, k): continue
            was, now = self.counts(old, k), self.counts(i, k)
            if not isinstance(was, str) and not isinstance(now, str): return k, was[page], now[page]
        raise Untold(f'no tables that have the page {page} can be counted both by the code at {self.line[i].commit} and by the code before it')

    def shown_with(self, page, since, i):
        """The place of the last version the pages showed, up to the one at `i`, that has a page the one at `since` has."""
        i = self.published(i)
        while i > since and not self.has(page, i):
            k = self.last_with(page, since, i)
            i = self.published(min(i, next((j for j in self.tables if j > k), i)) - 1)          # the last version those tables stood in
        return i

    def last_with(self, page, since, i):
        """The place of the last tables up to `i` that have a page the ones at `since` have. They are looked at from `i` back, one by one
        at first (TRIES) and then each step twice as long as the one before, because a page may have been gone for hundreds of versions.
        One that had come back for a few of them, long before `i`, can be stepped over."""
        at = [since] + [k for k in self.tables if since < k <= i]; low, high, looked = len(at) - 1, len(at), 0
        has = lambda n: self.has(page, at[n])
        while low and not has(low): low, high, looked = max(0, low - max(1, 2 ** (looked - TRIES))), low, looked + 1
        while high - low > 1:
            mid = (low + high) // 2
            if has(mid): low = mid
            else: high = mid
        return at[low]


def ended_with(repo, day):
    """The version the pages showed at the end of `day`, as (the version of its code, the version of its tables): the last that stood by then and
    whose own code can count its own tables. Neither what was filed nor what was changed in the code since has a part in what is read from it."""
    chain = Chain(repo); i = chain.by(day); k = chain.published(i)
    if k != i: print(f'::warning::The last tables of {day} cannot be counted by the code that stood there ({chain.counts(i, i)}), so the Scores of that day are the ones the pages went on showing ({chain.line[k].commit})')
    return chain.name(k, k)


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


class Stopped(RuntimeError):
    """The job cannot tell a change in the rule from something filed, or cannot read a day. Nothing is written, so the next run
    meets the same tables, and nothing is settled until somebody has put it right."""


class BothWays:
    """The recorded days as the record has them and as the rule in force counts them: `at` is {page: (day, version, its Score by
    the record, its Score by the rule in force, its kind)}, on the newest recorded day both have it on. Only a day read from the
    version the record was read from is taken, so the tables are the same and the rule is not. `lost` says why the others cannot be."""

    def __init__(self, pages, held): self.pages, self.days, self.at, self.taken, self.lost = pages, [d[:2] for d in held], {}, set(), {}

    def take(self, day, commit, state):
        if (day, commit) not in self.days: return
        self.taken.add((day, commit))
        for page, s in state.items():
            was = ([0.0] + [l.score for l in self.pages.get(page, ()) if l.day <= day])[-1]
            if was is not None and (page not in self.at or self.at[page][0] < day): self.at[page] = (day, commit, was, shown(s.score), s.kind)

    def wanted(self):
        """The next recorded day to count again, as (day, version), or None when what is taken says all it can: the last of all, the last that
        each page gone since was there on, and where one of those is lost the newest before it that is not."""
        went = {ls[-1].day for ls in self.pages.values() if ls[-1].score is None}
        for n in range(len(self.days), 0, -1):
            if n < len(self.days) and self.days[n][0] not in went: continue
            for which in reversed(self.days[:n]):
                if which in self.taken: break
                if which not in self.lost: return which


def to_meet(content, repo, chain, today):
    """[(recount.Running, whether its last day is over, the place it goes on from, the places of the changes in the code after that)] for every war
    still running and every pool still open that has any. A run that wrote the record counted the wars and bets of the version it was working
    from past every change up to it, except one whose line could not be read. So each goes on from the last run that did count it, or from
    the version it began from. That is None where its line names no version, or one the default branch has never held. No change after its last day is one
    it meets. While its page is not there a change that cannot be told holds nobody up (left_out), because there is no Score to hold against the one it
    began at. So once the page is back it goes on from the last run that counted it with the page there."""
    import market as MK, wars as WARS
    ran, held, out = [chain.place[at] for _, at in repo.runs()], {}, []
    def counted(t, i):
        if i not in held:
            with tempfile.TemporaryDirectory(prefix='history-') as d:
                repo.beside(chain.line[i].commit, (WARS.FILE, os.path.basename(MK.path_of(d))), d)
                held[i] = {t.which for t in RECOUNT.running(WARS.read(d), MK.read(d), {})}
        return t.which in held[i]
    for t in RECOUNT.running(WARS.read(content), MK.read(content), MK.read_marks(content)):
        began, over = chain.place.get(t.commit), bool(t.ends) and t.ends < max(today, chain.line[-1].day)
        gone = not over and not chain.has(t.page, len(chain.line) - 1)
        since = next((i for i in ran if (began is None or i > began) and counted(t, i) and (gone or chain.has(t.page, i))), began)
        met = [i for i in chain.codes if since is not None and i > since and not (t.ends and chain.line[i].day > t.ends)]
        if met or since is None and not gone: out.append((t, over, since, met))
    return out


def unread(content, *of):
    """Where the tables that wars and bets are kept in hold a line nobody can read (ledger.py), as 'marks.csv, line 7'. `of` names the ones
    to look at, all four when none is named."""
    import ledger as LEDGER, market as MK, wars as WARS
    tables = ((WARS.path(content), WARS._wars()), (MK.path_of(content), MK._stake), (MK.marks_path(content), MK._mark), (RECOUNT.path(content), RECOUNT._row))
    return [f'{os.path.basename(p)}, line {n}' for p, reads in tables if not of or os.path.basename(p) in of for n, _, r in LEDGER.lines(p, reads) if r is None]


def left_out(content, repo, today):
    """{a war or a pool, as recount.py names it: [recount.Recount, ...]}: what each change in the code that one still running has not been counted
    past did to its page's Score (Chain.did). A change after which its page shows the same is there too, and is not written down. One that is over meets
    the changes up to the version its page showed at the end of its last day. Where a change cannot be told the job stops (Stopped): passed over,
    it would decide who is ahead or who is paid. It decides nothing while the page is gone, and is asked about again once the page is back (to_meet). A line of
    recounts.csv that somebody has written tells it."""
    chain, lost, say, runs, told = Chain(repo), [], [], [], RECOUNT.read(content)
    name = lambda t: ' '.join(filter(None, t.which[:3]))
    for t, over, since, met in to_meet(content, repo, chain, today):
        if since is None: lost.append(f'{name(t)} (' + (f'the default branch has held no version named {t.commit})' if t.commit else 'its line names no version of the tables)')); continue
        upto = chain.by(t.ends)
        if over:
            try: upto = chain.published(upto)
            except Unreadable as why: print(f'::warning::Nothing by the last day of {name(t)} can be counted by its own code, so no Score can be written down for it and it has met no change ({why})'); continue
            met = [i for i in met if i <= upto]
        gone = not chain.has(t.page, upto)
        if met and not (over and gone): runs.append((t, chain.place.get(t.commit, since), upto, met, gone))
    out = {}
    chain.ahead(dict.fromkeys(i for *_, met, _ in runs for i in met))
    for t, since, upto, met, gone in runs:
        for i in met:
            try: got = chain.did_to(t.page, i, since, upto)
            except Untold as why:
                if gone or any(r.code == chain.line[i].commit for r in told.get(t.which, ())): continue
                lost.append(f'{name(t)} ({why})')
                if chain.first(i, upto) is not None: say.append(','.join((*t.which, chain.line[i].commit, chain.line[i].day, '', 'BEFORE', 'AFTER')))
                continue
            if got: out.setdefault(t.which, []).append(RECOUNT.Recount(chain.line[i].commit, chain.line[i].day, chain.name(i, got[0])[1], *got[1:]))
    if lost: raise Stopped('What a change in how Scores are counted did cannot be told for ' + ', '.join(lost) + '. The record is left as it is, and nothing is settled until it can be told.'
                           + (f' Where it never will be, a line in {RECOUNT.FILE} tells it, with the Score before the change in place of BEFORE and the Score after it in place of AFTER, or the same number in both to leave nothing out: ' + ' and '.join(say) if say else ''))
    return out


def waiting_for_a_change(content, repo, today):
    """The wars and the pools on a Score that have met a change recounts.csv does not hold yet, as {(page, last day)}, or in words why that cannot be
    told. The Score one ends at is written down once, so it waits until what the change did has been (marks.py)."""
    table = RECOUNT.read(content); after = {which: list(rows) for which, rows in table.items()}
    try: met = left_out(content, repo, today)
    except Stopped as why: return str(why)
    import market as MK, wars as WARS
    for which, rows in met.items():
        for r in rows:
            if r.was != r.now: RECOUNT.met(after, which, r)
    behind = {which for which in met if after.get(which) != table.get(which)}
    return {(t.page, t.ends) for t in RECOUNT.running(WARS.read(content), MK.read(content), {}) if t.which in behind and t.ends}


def taken_up(content, repo):
    """(read(), read_days() and recount.read()) as a run goes on from them, which is as the last run of the job left them, whatever anybody has done to the
    files since. They are the job's alone, and somebody can take back what it wrote or lose some of it in a merge. No war, no bet and no belief is
    asked about a change twice, so what was lost would count for good. Of recounts.csv, a row the last run left is taken as the file has it now, when
    it is still there, and so is a row a person has added. What a run left is read by the code of a later day, so a column can be added to the
    three files and none renamed."""
    now, ran = RECOUNT.read(content), repo.runs()
    if not ran: return read(content), read_days(content), now
    with tempfile.TemporaryDirectory(prefix='history-') as d:
        repo.beside(ran[0][0], (FILE, DAYS, RECOUNT.FILE), d); pages, days, left = read(d), read_days(d), RECOUNT.read(d)
    here = {(which, r.code): r for which, rows in now.items() for r in rows}
    table = {which: [here.pop((which, r.code), r) for r in rows] for which, rows in left.items()}
    for (which, _), r in here.items():
        if not r.tables: RECOUNT.met(table, which, r)
    return pages, days, table


def recounted(content, repo, table, both, today, by=None):
    """recounts.csv as this run leaves it (recount.py), from the `table` it goes on from (taken_up): how far the change in the rule that this run met
    moved each belief, as `both` has it (BothWays.at, empty when the last day recorded reads as the record has it), by the code of the version `by`, and
    what every change in the code did to the wars still running and the pools still open. A line about a war
    or a pool that names a version the default branch has not held was worked out on another branch. The change is met again under the name
    it has here, so that line would leave it out twice, and goes."""
    import market as MK, wars as WARS
    line, had = repo.line(), RECOUNT.read(content); held = {v.commit for v in line}
    upto = next((i for i, v in enumerate(line) if v.commit == by), len(line) - 1)
    code = next((v for v in reversed(line[:upto + 1]) if v.code), line[upto]); named = lambda which: ' '.join(filter(None, which[:3]))
    for which, rows in table.items():
        if any(r not in had.get(which, ()) for r in rows): print(f'::warning::{RECOUNT.FILE} had lost what the job wrote of {named(which)}, and it is put back')
    for page, (_, tables, was, now, kind) in both.items():
        if kind == 'belief' and was != now: RECOUNT.met(table, RECOUNT.belief(page), RECOUNT.Recount(code.commit, code.day, tables, was, now))
    for t in RECOUNT.running(WARS.read(content), MK.read(content), MK.read_marks(content)):
        rows = table.get(t.which, [])
        if any(r.code not in held for r in rows):
            print(f'::warning::{RECOUNT.FILE} has a line of {named(t.which)} for a version the default branch has not held, and it goes'); table[t.which] = [r for r in rows if r.code in held]
    for which, rows in left_out(content, repo, today).items():
        for r in rows: RECOUNT.met(table, which, r)
    return table


def every_day_again(today, pushed=False):
    """Whether tonight's run works every day out again whatever the last day says, as it does on a Sunday and on a Monday: a change in the
    rule that moves no Score on the last day recorded can still move one on a day before it. On two nights, because a run that a change to
    the code started can take the place of one that is waiting to begin. Such a run (`pushed`) leaves it to the night's, because no war and
    no bet waits for it."""
    return not pushed and datetime.date.fromisoformat(today).weekday() in (6, 0)


def update(content, repo, today, every=False, by=None):
    """Bring the record up to date with every day before `today`, and write down what a change in the rule did (recount.py). `by` is the
    version whose code this is, the newest when none is named. Returns what was done, as the days added, whether what was already there was written out again and whether a change was written
    down, or None when there was nothing to do.

    A day none of whose versions can be read by the code in force now is said and left out: its changes fall on the next
    day that can be read. It is tried again whenever every day is."""
    lost = unread(content, 'marks.csv', RECOUNT.FILE)
    if lost: raise Stopped(f'What wars and bets have met cannot be read ({"; ".join(lost)}), so the record is left as it is until that is put right.')
    versions = repo.versions(today)
    pages, held, table = taken_up(content, repo); had = read_days(content)
    touched = (pages, held) != (read(content), had)
    if touched: print(f'::warning::{FILE} or {DAYS} is not as the last run left it, so every day is worked out again')
    lines = [(l.day, p, l.score, l.moved) for p, ls in pages.items() for l in ls]
    last = {p: ls[-1].score for p, ls in pages.items()}
    a, days, again, both = {}, list(held), every or touched or not held or off_the_branch(held, versions), BothWays(pages, held)
    if not again:
        got = next(states(repo, [v for v in versions if v[0] == held[-1][0]]))
        again = isinstance(got, str) or (got[0], got[1].entries) != held[-1][1:] or not agrees(got[1].pages, last)
        if not again: a = got[1].pages
    if again: a, lines, last, days = {}, [], {}, []
    new = [v for v in versions if not days or v[0] > days[-1][0]]
    for (day, commits), got in zip(new, states(repo, new)):
        if isinstance(got, str):
            print(f'::warning::The tables of {day} cannot be read by the code in force now, so that day is left out ({got})')
            both.lost.update(((day, commit), got) for commit in commits); continue
        commit, b = got
        if commit != commits[0]: print(f'::warning::The last tables of {day} cannot be read by the code in force now, so that day is worked out from the ones before them ({commit})')
        if again: both.take(day, commit, b.pages)
        lines += lines_of(day, a, b.pages, last); a = b.pages; days.append((day, commit, b.entries))
    if not days: raise Stopped('No day could be worked out, so the record is left as it is.')
    while again and (which := both.wanted()):               # its day was worked out from another version this time
        got = _measure((repo.root, repo.ref, which[1:])) if repo.holds(which[1]) else 'the repository has no version of that name'
        if isinstance(got, str): both.lost[which] = got
        else: both.take(*which, got[1].pages)
    if again and held and both.days[-1] in both.lost:
        why = both.lost[both.days[-1]]
        if not both.at and any(repo.holds(commit) for _, commit in both.days):
            raise Stopped(f'None of the days recorded can be counted by the code in force now ({why}), so what it changed cannot be told from what was filed. The record is left as it is.')
        print(f'::warning::The last day recorded cannot be counted again, so what a change in the rule did is read from the newest day before it that can be ({why})')
    table = recounted(content, repo, table, both.at, today, by)
    texts = lambda: [open_text(os.path.join(content, f)) or '' for f in (FILE, DAYS)]
    before, met = texts(), RECOUNT.read(content); write(content, lines, days); RECOUNT.write(content, table); after = texts()
    recounts = RECOUNT.read(content) != met
    if before == after and not recounts: return None
    # a day added goes under the ones already there, so whatever else has changed was written out again
    return dict(days=[d[0] for d in days if d not in had], again=not all(b.startswith(a) for a, b in zip(before, after)), recounts=recounts)


def open_text(path):
    if not os.path.exists(path): return None
    with open(path, encoding='utf-8', newline='') as fh: return fh.read()


def record(content=CONTENT, repo=None, today=None, run=None, root=None, pushed=False):
    """update(), then put what it wrote on the default branch, with the version it was worked out from (Repo.runs), and
    start the publish. `pushed` says a change to the code started this run and not the clock."""
    import intake as IN
    root = root or IN.ROOT
    repo, today = repo or Repo(root), today or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    git = IN.Git(run or IN.subprocess_runner, root); at = git.version()
    again = lambda: update(content, repo, today, every_day_again(today, pushed), at)
    done = again()
    if done is None: return None
    git.identity()
    added = ', '.join(done['days'][:3]) + (f' and {len(done["days"]) - 3} more days' if len(done['days']) > 3 else '')
    said = ('Write every day of the Score history out again' if done['again'] else f'Add {added} to the Score history' if added else
            'Write down what a change in how Scores are counted did') + (f'\n\n{COUNTED_FROM}: {at}' if at else '')
    git.push_master([os.path.join(content, f) for f in (FILE, DAYS, RECOUNT.FILE)], said, again)
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--waiting', action='store_true', help='print how many days are to be added, and one more when the days already there have to be worked out again or a change in the rule left out of a war or a bet, and stop')
    ap.add_argument('--lines', action='store_true', help='name every line of the tables of wars and bets that cannot be read, end in an error when there is one, and stop')
    ap.add_argument('--record', action='store_true', help='bring the record up to date, commit and push')
    ap.add_argument('--write', action='store_true', help='bring the record up to date (history.csv, history_days.csv and recounts.csv) and stop')
    ap.add_argument('--all', action='store_true', help='with --write: work every day out again')
    ap.add_argument('--pushed', action='store_true', help='with --waiting or --record: a change to the code started this run, so a Sunday\'s round is left to the night')
    ap.add_argument('--content', default=CONTENT, help='the content folder (default: this repository\'s)')
    ap.add_argument('--repo', default=os.path.dirname(os.path.dirname(HERE)), help='the repository to read past versions from (default: this one)')
    ap.add_argument('--ref', default='HEAD', help='where the default branch stands in it (default: HEAD)')
    ap.add_argument('--today', help='the day to stop before, YYYY-MM-DD (default: today, UTC)')
    a = ap.parse_args(argv)
    if a.lines:
        lost = unread(a.content)
        if lost: print(f'::error::Not a line the site could have written, so it counts for nothing: {"; ".join(lost)}. A day is written 2026-12-31, and a number stands alone.')
        return 1 if lost else 0
    repo, today = Repo(a.repo, a.ref), a.today or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    if not (a.record or a.write):
        (pages, days, table), versions = taken_up(a.content, repo), repo.versions(today)
        lost = (pages, days, table) != (read(a.content), read_days(a.content), RECOUNT.read(a.content))
        # a day left out is not tried every night, and one that gained a version after it was recorded is
        new = [v for v in versions if not days or v[0] >= days[-1][0] and (v[0], v[1][0]) != days[-1][:2]]
        print(len(new) + off_the_branch(days, versions) + bool(lost or every_day_again(today, a.pushed) or repo.code_changed() or to_meet(a.content, repo, Chain(repo), today)))
        return 0
    try: done = record(a.content, repo, today, pushed=a.pushed) if a.record else update(a.content, repo, today, a.all)
    except Stopped as why: print(f'::error::{why}'); return 1
    print('nothing to add' if done is None else ('written out again; ' if done['again'] else '') + f'added {", ".join(done["days"]) or "no day"}'
          + ('; wrote down what a change in the rule did' if done['recounts'] else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
