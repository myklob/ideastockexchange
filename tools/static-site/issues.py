"""What should happen on the issues Kalshi and Polymarket take the most bets on.

The owner, December 2026: those sites "just bet on what will happen. I want to have our site argue about what SHOULD
happen", with "the 5 main issues on these sites", and "then Kalshi or Polymarket could even bet on the score of what
side will have the best score". content/issues.csv is the list: one line for each market, holding the issue it belongs
to, the page here that argues what should happen, the day the issue was put on the list, the exchange, the market's
address and title there, the day it closes, and how many dollars had been bet on it on the day somebody read it. The
issues are ranked by those dollars added up, so which ones are the main ones is a sum a reader can check and nobody's
choice. No line is ever read by a score, and no price is kept.

An issue's page has a question an exchange could list: will its Score be above zero on the last day of next month
(day_for)? That is which side is ahead when the month ends, on the calendar the site's own play-money pools keep
(market.py). marks.py writes the Score of every listed issue down at the end of every month, the way it does for a bet,
so the question has a settlement source that is never rewritten and each issue has a record of which side led, month by
month. The question is shown only once the page is steady enough for real money (market.READY); until then the bets
are play money. An issue is never taken off the list, or a question offered about it could not be settled.

This file imports nothing that scores, and no scorer imports it (test_issues.py)."""
import csv, datetime, os, re

import exchanges as EXCH

FILE = 'issues.csv'
COLS = ['issue', 'page', 'since', 'exchange', 'address', 'title', 'closes', 'volume', 'read']
_DAY = re.compile(r'^\d{4}-\d{2}-\d{2}$')


def path(content): return os.path.join(content, FILE)


def slug(name): return re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')


def _date(d): return d if isinstance(d, datetime.date) else datetime.date.fromisoformat(d)


def month_end(d):
    """The last day of the month `d` is in."""
    return (_date(d).replace(day=28) + datetime.timedelta(days=4)).replace(day=1) - datetime.timedelta(days=1)


def day_for(today):
    """The day a question about a Score asked on `today` settles: the last day of the month after, so the question is about
    one whole month and an exchange has the rest of this one to list it."""
    return month_end(month_end(today) + datetime.timedelta(days=1))


def read(content):
    """content/issues.csv as its lines, [] when there is none. A line that could put a wrong address on a page, or that
    names no page, raises, so the build stops."""
    fn = path(content)
    if not os.path.exists(fn): return []
    out, pages = [], {}
    with open(fn, newline='', encoding='utf-8') as fh:
        for i, r in enumerate(csv.DictReader(fh), 2):
            r = {k: (r.get(k) or '').strip() for k in COLS}
            why = EXCH.fault(r['exchange'], r['address'])
            if not why and not all(r[k] for k in ('issue', 'page', 'title')): why = 'the issue, the page or the title is missing'
            if not why and not all(_DAY.match(r[k]) for k in ('since', 'closes', 'read')): why = 'a day is not a date'
            if not why and r['volume'] and not r['volume'].isdigit(): why = 'the dollars bet are not a whole number'
            if not why and pages.setdefault(r['issue'], (r['page'], r['since'])) != (r['page'], r['since']):
                why = 'the issue already has another page or another first day'
            if why: raise ValueError(f'{FILE} line {i}: {why}')
            r['volume'] = int(r['volume']) if r['volume'] else None
            out.append(r)
    return out


def ranked(rows):
    """The issues, the most money bet first: {issue, page, since, volume, read, markets}. A market whose dollars nobody
    could read is listed and adds nothing."""
    by = {}
    for r in rows: by.setdefault(r['issue'], []).append(r)
    out = [dict(issue=k, page=v[0]['page'], since=v[0]['since'], volume=sum(r['volume'] or 0 for r in v),
                read=max(r['read'] for r in v), markets=sorted(v, key=lambda r: -(r['volume'] or 0))) for k, v in by.items()]
    return sorted(out, key=lambda x: (-x['volume'], x['issue']))


def due_unmarked(rows, marks, today):
    """The (page, day) pairs of month ends since an issue was listed that are over and whose Score nobody has written down."""
    out, today = set(), _date(today)
    for r in rows:
        d = month_end(r['since'])
        while d < today:
            if (r['page'], d.isoformat()) not in marks: out.add((r['page'], d.isoformat()))
            d = month_end(d + datetime.timedelta(days=1))
    return sorted(out, key=lambda pd: (pd[1], pd[0]))


def question(statement, address, day, site):
    """A Score as the cells an exchange asks for. Above zero is the side with more argued for it than against it."""
    return dict(title=f'Will the Idea Stock Exchange Score of "{statement.rstrip(".")}" be above zero at the end of {_date(day):%B %Y}?',
                case=f'A Score above zero means more has been argued for the belief than against it. The reasons on both sides are at {address}',
                source=f'The Score recorded for {day} (UTC) in {site}data/marks.csv, written once and never changed: everything filed by the end of that day, '
                       'an entry counted a seventh for each day it has stood and in full from the seventh. A Score of 0.00 settles No',
                close=str(day), address=address, changes=f'{site}data/recounts.csv')


def as_text(q):
    return (f'Title: {q["title"]}\nThe case for it: {q["case"]}\nSettlement source: {q["source"]}\nClose date: {q["close"]}\n'
            'To know before listing it: anyone can add a reason to the page, which is how the argument is meant to be won, and each one shows '
            'the account that added it. How a Score is counted changes on the 1st of a month and at no other time, and what a change did '
            f'to this one is in {q["changes"]}')


def export(data, rows):
    with open(os.path.join(data, FILE), 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, COLS, lineterminator='\n')
        w.writeheader(); w.writerows(rows)
