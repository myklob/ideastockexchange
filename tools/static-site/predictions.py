"""Predictions and how they turned out: the site's track record against the world.

A belief page states what should be observed if the belief is true and what if it is false, each with a deadline and
a way of checking. Until now nothing read the deadlines. This file does: it reads the date out of each deadline, sorts
every prediction into overdue, coming due, resolved and later, and gives each one a form to record what happened.

Recording an outcome uses the machinery the site already has. A prediction is a claim with its own page; what
happened is a finding posted on that page as a report that it came true or did not (outcome.records), with its source,
and the finding moves the prediction's truth score by the ordinary rules. Any other finding there is evidence about
whether it will happen, and does not make the prediction settled. "Came true" means what is recorded weighs SETTLED_AT
or more toward it happened (outcome.settled: the strongest record that it happened less the strongest that it did
not), and "did not" means it weighs that much toward it did not. Nothing here is typed in as a verdict, and a
resolved prediction reaches the belief above it through the same row it always sat on.

Until December 2026 the two words were read from the page's truth score (0.55 or more, 0.45 or less), which also
counts every forecast filed before the event. A prediction with one sourced forecast for it and a certified result
against it then read "recorded, still unclear" at a truth of 0.50, under a line saying the record weighed 0.90 toward
it did not, and a page whose forecasts had lifted it past 0.55 would have read "came true" on a report that it did
not. What happened is read from the reports of what happened.

"Today" is the date of the revision the site was built from, not the clock, so a build can be reproduced exactly.
"""
import datetime as _dt
import re

import outcome as OUTCOME

MONTHS = {m: i for i, m in enumerate(('january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september',
                                      'october', 'november', 'december'), 1)}
SOON = 90          # days ahead that count as coming due
LONG_AGO = _dt.date.min   # where a prediction with no day stands in a list with the latest day first
SETTLED_AT = 0.50  # what is recorded weighs this much or more toward it happened: came true; toward it did not: did not
_FULL = re.compile(r'\b(' + '|'.join(MONTHS) + r')\.?\s+(\d{1,2}),?\s+(20\d\d)\b', re.I)
_DAY_FIRST = re.compile(r'\b(\d{1,2})\s+(' + '|'.join(MONTHS) + r')\.?,?\s+(20\d\d)\b', re.I)
_ISO = re.compile(r'\b(20\d\d)-(\d\d)-(\d\d)\b')
_MONTH = re.compile(r'\b(' + '|'.join(MONTHS) + r')\.?\s+(20\d\d)\b', re.I)
_YEAR = re.compile(r'\b(20\d\d)\b')
_QUARTER = re.compile(r'\b(?:Q([1-4])|(first|second|third|fourth) quarter of)\s*(20\d\d)\b', re.I)


def _last_day(y, m):
    return (_dt.date(y + (m == 12), m % 12 + 1, 1) - _dt.timedelta(days=1))


_NOW = re.compile(r'\b(?:now|already|currently|today)\b', re.I)
NOW = 'now'
_END = re.compile(r'\b(?:end|close) of (20\d\d)\b', re.I)
_PAREN = re.compile(r'\([^()]*\)')
_CUE = re.compile(r'\b(?:as (?:of|at)|checked|after)\b', re.I)   # the next date says when it was written or when a window opens
_BREAK = re.compile(r'[,;()]|\.\s')
_BY = re.compile(r'\s+by\s+(?:the\s+)?(?:mid-|early\s+|late\s+)?', re.I)   # "checked by June 2027": the date is the deadline
# a date these words lead straight into is where a window opens ("since January 2025", "from the 2030 season")
_OPENS = re.compile(r'\b(?:after|since|from|following)\s+(?:the\s+)?$', re.I)


def due_date(deadline):
    """The latest date a deadline allows, read from its words: a full date as written (December 31, 2027, 31 December
    2027 or 2027-12-31), a month or quarter to its last day, "the end of" a year or a bare year to 31 December. Deadlines are written "By <when>; checked against <how>",
    so the date is read from the clause before the first semicolon, and only from the whole text when that clause
    names none. Within the clause a day, month, quarter or "end of" a year is read before a bare year, and of those
    the first mentioned wins.

    A date in parentheses, or the date that follows "as of", "as at", "checked" or "after", usually says when the
    words were written, when a source was looked at or when a window opens, not when the prediction falls due. It is
    passed over when the rest of the clause names a later year, so "The 2034 final (dates not yet set as of October
    2026)" falls due in 2034 and "published after October 24, 2026, and no later than December 31, 2027" on the
    second date. When the rest of the clause names no later year it is read like any other date, so "After the
    awards in 2030" and "The final (July 21, 2030)" keep the dates they state. "Checked by June 2027" names a
    deadline, not a source, so its date is never passed over.

    A date that "after", "since", "from" or "following" leads straight into is where a window opens. When the first
    clause names no other, the deadline is looked for past the semicolon before that date is settled for, so "Since
    January 2025 the count has been published monthly; by June 2027" falls due in June 2027.

    A clause that says the prediction can be checked now returns NOW, which the tracker reads as the build date.
    None when the text names no year."""
    whole = deadline or ''
    head = whole.split(';')[0]
    found = _first(head, closing=True)
    if found: return found
    if _NOW.search(head): return NOW      # "reviewable now": checkable today, whatever year its source carries
    return _first(whole, closing=True) or _first(head) or _first(whole)


_FILLER = {'by', 'the', 'end', 'close', 'of', 'before', 'on', 'or', 'no', 'later', 'than'}


def said_once(deadline, due):
    """A deadline's words for a row whose Due column already gives its date: a first clause that says only "By <that
    date>" is dropped, so the date is stated once, and the rest ("checked against ...") is kept. Any other first clause
    is kept whole, because it says something the date does not ("by the 2028 election")."""
    head, sep, rest = (deadline or '').partition(';')
    if not (due and sep and rest.strip()) or due_date(head) != due: return deadline
    left = head
    for rx in (_END, _QUARTER, _FULL, _DAY_FIRST, _ISO, _MONTH, _YEAR): left = rx.sub(' ', left)
    if set(re.findall(r'[a-z]+', left.lower())) - _FILLER: return deadline
    rest = rest.strip()
    return rest[:1].upper() + rest[1:]


def _first(t, closing=False):
    """The date a text falls due on, by the rules due_date states. With `closing`, a date that only opens a window
    is not a candidate, and None is returned when the text names no other."""
    exact = [(m.start(), m.end(), _dt.date(int(m.group(1)), 12, 31)) for m in _END.finditer(t)]
    taken = []
    for rx, ymd in ((_FULL, lambda m: (m.group(3), MONTHS[m.group(1).lower()], m.group(2))),
                    (_DAY_FIRST, lambda m: (m.group(3), MONTHS[m.group(2).lower()], m.group(1))),
                    (_ISO, lambda m: (m.group(1), m.group(2), m.group(3)))):
        for m in rx.finditer(t):
            if any(a <= m.start() < b for a, b in taken): continue
            try: exact.append((m.start(), m.end(), _dt.date(*map(int, ymd(m)))))
            except ValueError: continue
            taken.append(m.span())
    inside = lambda s, spans: any(a <= s < b for a, b in spans)
    for m in _MONTH.finditer(t):
        if not any(a <= m.start() < b or a < m.end() <= b for a, b in taken): exact.append((m.start(), m.end(), _last_day(int(m.group(2)), MONTHS[m.group(1).lower()])))
    for m in _QUARTER.finditer(t):
        q = int(m.group(1)) if m.group(1) else ('first', 'second', 'third', 'fourth').index(m.group(2).lower()) + 1
        exact.append((m.start(), m.end(), _last_day(int(m.group(3)), q * 3)))
    spans = [d[:2] for d in exact]
    years = [(m.start(), m.end(), _dt.date(int(m.group(1)), 12, 31)) for m in _YEAR.finditer(t) if not inside(m.start(), spans)]
    if closing:
        opens = lambda d: bool(_OPENS.search(t[:d[0]]))
        exact, years = [d for d in exact if not opens(d)], [d for d in years if not opens(d)]
    asides = [m.span() for m in _PAREN.finditer(t)]
    for m in _CUE.finditer(t):
        nxt = min((d for d in exact + years if d[0] >= m.end()), default=None)
        if nxt and not _BREAK.search(t, m.end(), nxt[0]) and not _BY.fullmatch(t, m.end(), nxt[0]): asides.append((m.start(), nxt[1]))
    aside = lambda d: inside(d[0], asides)
    named = [d[2].year for d in exact + years if not aside(d)]
    for group in (exact, years):
        left = [(d[0], d[2]) for d in group if not (aside(d) and any(y > d[2].year for y in named))]
        if left: return min(left)[1]
    return None


def today_of(c):
    """The build revision's date, or the clock's when the copy is not a git checkout. Both are UTC days, as every day on the site is."""
    d = ((getattr(c, 'prov', None) or {}).get('date') or '')[:10]
    try: return _dt.date.fromisoformat(d)
    except ValueError: return _dt.datetime.now(_dt.timezone.utc).date()


def tracker(c, today=None):
    """Every dated or undated prediction on a belief, sorted. Returns a dict of lists of rows, each row a dict with
    the prediction page, the belief, the side ('true' follows if the belief is true, 'false' if it is false), the
    deadline text, its due date, whether an outcome is recorded, the outcome, and the prediction's own row on the belief."""
    today = today or today_of(c)
    out = {'overdue': [], 'soon': [], 'resolved': [], 'later': [], 'undated': []}
    for b in c.beliefs:
        sp = c.specs[b]
        for side, key in (('true', 'pred_true'), ('false', 'pred_false')):
            for d in sp.get(key, []):
                pid = d.get('id')
                if pid not in c.specs: continue
                st = OUTCOME.settled(c, pid)   # the reports of what happened, not any finding on the page
                recorded = st is not None
                t = c.truth(pid)
                outcome = None
                if recorded:
                    net = round(st['net'], 9)
                    outcome = 'came true' if net >= SETTLED_AT else ('did not' if net <= -SETTLED_AT else 'recorded, still unclear')
                due = due_date(d.get('deadline'))
                if due == NOW: due = today
                row = dict(page=pid, belief=b, side=side, deadline=d.get('deadline') or '', due=due, recorded=recorded, outcome=outcome, truth=t, row=d)
                if recorded: out['resolved'].append(row)
                elif due is None: out['undated'].append(row)
                elif due < today: out['overdue'].append(row)
                elif (due - today).days <= SOON: out['soon'].append(row)
                else: out['later'].append(row)
    for k in ('overdue', 'soon', 'later'): out[k].sort(key=lambda r: (r['due'], c.standalone(r['page'])))
    out['resolved'].sort(key=lambda r: (-round(r['truth'], 2), c.standalone(r['page'])))   # by the number the lists show beside each
    return out


def record(row):
    """What a recorded outcome says about the belief above: a prediction that follows if the belief is true and came
    true supports it; one that follows if it is false and came true undercuts it."""
    if row['outcome'] not in ('came true', 'did not'): return 'unclear'
    happened = row['outcome'] == 'came true'
    return 'supports the belief' if happened == (row['side'] == 'true') else 'undercuts the belief'
