"""Kalshi and Polymarket: a dated prediction worded as a market question, and the outside markets linked to a page.

Neither exchange lets an outside site open a market. Both take suggestions from anyone and decide for themselves what
to list, and both ask for the same few things. From their own help pages, read on the day in CHECKED:

  Kalshi      "Add a title for the market, make your case for it, and give a settlement source and a close date."
              Sent from kalshi.com on a computer, signed in: More, then Social, then Request market. It goes to
              Kalshi's markets team, and "a market can be listed only if it meets our regulatory requirements and
              listing standards".
  Polymarket  "What is the market title? What is the resolution source? Evidence of demand for trading that market."
              Sent "on Twitter / X by tagging @polymarket".

A dated prediction already holds all of it. Its sentence is the title; the row that makes it holds the day it falls due
and how it is checked; the belief it tests is the case for asking. questions() puts those cells in that order and adds
nothing of its own, so a question is exactly as good as the prediction it is read from: one whose row names a day and
no way of checking has no settlement source, and is left out for want of one.

A Score is offered as a market question on the pages of issues.csv and nowhere else (issues.py), because the owner asked
for it (December 2026: "Kalshi or Polymarket could even bet on the score of what side will have the best score"). The
risk stands and the question says it: a Score counts every reason from the day it is posted, so anyone can move it by
posting. The site's own pools keep an account from winning that way; an outside exchange would need a rule of its own.

content/markets.csv is the other half: an outside market somebody found that asks a page's question, linked beside
it. One row is a page's key, the exchange, the market's address there, the market's own title, the day it was checked,
who linked it and the issue it came from. A row whose address is not on that exchange's own site stops the build, so a
row can never put any other address on a page.

What a market is trading at is shown by the exchange and never copied here. Polymarket makes a card for other
websites (help.polymarket.com, "How To Use Embeds"), one for a single market, and card() says which links have one:
page.js puts a button beside those, and nothing is asked of Polymarket until a reader presses it. No such card of
Kalshi's was found on 2026-12-27, and its developer agreement (section 3, in TERMS) keeps its data for a member's own trading: it may not be stored,
nor shown to anyone else without Kalshi's written authorization. So nothing here reads Kalshi's data, and a Kalshi
link is a link.

Everything here goes one way, as the stakes do: the site's questions go out, and no price, volume or outcome on an
exchange is read by any score. No scorer imports this file or reads that table (test_exchanges.py scans for both).
"""
import csv, os, re
from urllib.parse import quote, urlsplit, urlunsplit

import predictions as PRED

CHECKED = '2026-12-22'
EXCHANGES = {
    'kalshi': {
        'name': 'Kalshi', 'hosts': ('kalshi.com', 'www.kalshi.com'),
        'how': 'https://help.kalshi.com/en/articles/13823833-suggesting-a-new-market',
        'asks': 'a title, the case for it, a settlement source and a close date',
        'sent': 'from kalshi.com on a computer, signed in, under More, then Social, then Request market'},
    'polymarket': {
        'name': 'Polymarket', 'hosts': ('polymarket.com', 'www.polymarket.com'),
        'how': 'https://help.polymarket.com/en/articles/13364541-how-are-markets-created',
        'asks': 'a title, a resolution source and evidence of demand',
        'sent': 'on X, by tagging @polymarket'},
}
POST = 'https://twitter.com/intent/tweet'
CARD = 'https://embed.polymarket.com/market.html?buttons=false&market='   # the price, without the card's own buttons to trade
CARD_HOW = 'https://help.polymarket.com/en/articles/13364174-how-to-use-embeds'
TERMS = 'https://kalshi-public-docs.s3.amazonaws.com/Kalshi-Developer-Agreement.pdf'
COLS = ['page', 'exchange', 'address', 'title', 'checked', 'added_by', 'issue']
Q_COLS = ['page', 'address', 'title', 'case', 'settlement_source', 'close_date', 'tests', 'tests_address', 'follows_if_the_belief_is']
FILE, Q_FILE = 'markets.csv', 'market_questions.csv'
_DAY = re.compile(r'^\d{4}-\d{2}-\d{2}$')
_DATES = (PRED._END, PRED._QUARTER, PRED._FULL, PRED._DAY_FIRST, PRED._ISO, PRED._MONTH, PRED._YEAR)


def path(content): return os.path.join(content, FILE)


def source_of(deadline, due):
    """How a prediction is checked, in the words of the row that makes it, or '' when the row names a day and nothing
    else. A first clause that only repeats the day is dropped (predictions.said_once), since the close date says it."""
    said = PRED.said_once(deadline, due) or ''
    left = said
    for rx in _DATES: left = rx.sub(' ', left)
    if not (set(re.findall(r'[a-z]+', left.lower())) - PRED._FILLER): return ''
    return said.strip()


def questions(c, today=None):
    """Every dated prediction that has not come due and has no outcome recorded, as the cells an exchange asks for.
    One that can be checked now has nothing left to wait for, and one with no way of checking named has no settlement
    source; neither is a question."""
    t = PRED.tracker(c, today)
    out = []
    for r in t['soon'] + t['later']:
        if PRED.due_date(r['deadline']) == PRED.NOW: continue
        source = source_of(r['deadline'], r['due'])
        if not source: continue
        out.append({'pid': r['page'], 'belief': r['belief'], 'side': r['side'], 'title': c.standalone(r['page']),
                    'close': r['due'].isoformat(), 'source': source})
    return out


def case_for(c, q, site):
    return (f'It tests the belief "{c.standalone(q["belief"])}", and follows if that belief is {q["side"]}. '
            f'The reasons on both sides are at {site}p/{c.href(q["belief"])}')


def as_text(c, q, site):
    """The question as plain text to paste into a suggestion, in the order Kalshi's form takes it."""
    return (f'Title: {q["title"]}\n'
            f'The case for it: {case_for(c, q, site)}\n'
            f'Settlement source: {q["source"]}\n'
            f'Close date: {q["close"]}\n'
            f'The prediction, with what is argued for and against it: {site}p/{c.href(q["pid"])}')


def post_url(c, q, site):
    """A post on X that tags Polymarket with the title and the close date, and carries the prediction's address, where
    the settlement source and the case for it are."""
    text = f'@Polymarket market suggestion: {q["title"]} Close date: {q["close"]}. Settlement source and the case for it:'
    return f'{POST}?text={quote(text, safe="")}&url={quote(site + "p/" + c.href(q["pid"]), safe="")}'


def clean(address):
    """An address without what follows the path: an exchange's own tracking and view settings are not the market."""
    try: u = urlsplit((address or '').strip())
    except ValueError: return (address or '').strip()
    return urlunsplit((u.scheme.lower(), u.netloc.lower(), u.path.rstrip('/'), '', ''))


def fault(exchange, address):
    """Why an address cannot be linked as a market on that exchange, or None when it can."""
    x = EXCHANGES.get(exchange)
    if not x: return 'the exchange is not one of ' + ' or '.join(sorted(EXCHANGES))
    a = address or ''
    if not a or re.search(r'[\s"<>\\^`{|}]', a): return 'the address is empty or holds a character an address cannot'
    try: u = urlsplit(a); port = u.port
    except ValueError: return 'the address cannot be read'
    if u.scheme != 'https': return 'the address does not start with https://'
    if u.username or u.password or port: return 'the address carries a login or a port'
    if (u.hostname or '') not in x['hosts']: return f'the address is not on {x["hosts"][0]}'
    if len(u.path.strip('/')) < 3: return f'the address is the front of {x["hosts"][0]}, not a market'
    return None


def read(content):
    """content/markets.csv as a list of rows, [] when there is none. A row that could put an address on a page that is
    not a market on its exchange raises, so the build stops instead of publishing it."""
    fn = path(content)
    if not os.path.exists(fn): return []
    out = []
    with open(fn, newline='', encoding='utf-8') as fh:
        for i, r in enumerate(csv.DictReader(fh), 2):
            r = {k: (r.get(k) or '').strip() for k in COLS}
            why = fault(r['exchange'], r['address'])
            if not why and not r['page']: why = 'no page is named'
            if not why and not r['title']: why = "the market's own title is missing"
            if not why and not _DAY.match(r['checked']): why = 'the day it was checked is not a date'
            if why: raise ValueError(f'{fn} line {i}: {why}')
            out.append(r)
    return out


def write(content, rows):
    with open(path(content), 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, COLS, lineterminator='\n')
        w.writeheader()
        for r in rows: w.writerow({k: r.get(k, '') for k in COLS})


def record(rows, page, exchange, address, title, checked, added_by='', issue=''):
    """The table with one market linked to a page. The same market on the same page is one row: linking it again
    brings its title and the day it was checked up to date."""
    address = clean(address)
    kept = [r for r in rows if not (r['page'] == page and r['address'] == address)]
    return kept + [{'page': page, 'exchange': exchange, 'address': address, 'title': title, 'checked': checked,
                    'added_by': added_by, 'issue': str(issue or '')}]


def card(r):
    """The name Polymarket's own card knows a linked market by, or '' where it has none. An address there is an event,
    or an event and one market in it. The card holds one market, and asked for an event of several it shows the first of
    them (the lowest line of the Fed's rate, one name of many for Speaker), which is not the page's question; so only
    an address that names the market has a card."""
    if r['exchange'] != 'polymarket': return ''
    m = re.fullmatch(r'/event/[^/]+/([a-z0-9][a-z0-9-]*)/?', urlsplit(r['address']).path)
    return m.group(1) if m else ''


def linked(rows):
    """page key -> its linked markets, by exchange and then title."""
    out = {}
    for r in rows: out.setdefault(r['page'], []).append(r)
    for v in out.values(): v.sort(key=lambda r: (EXCHANGES[r['exchange']]['name'], r['title'].lower()))
    return out


def export(data, c, site, rows, today=None):
    """Every question as a file, and the linked markets as they were read."""
    with open(os.path.join(data, Q_FILE), 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, Q_COLS, lineterminator='\n')
        w.writeheader()
        for q in questions(c, today):
            w.writerow({'page': c.key[q['pid']], 'address': f'{site}p/{c.href(q["pid"])}', 'title': q['title'],
                        'case': case_for(c, q, site), 'settlement_source': q['source'], 'close_date': q['close'],
                        'tests': c.key[q['belief']], 'tests_address': f'{site}p/{c.href(q["belief"])}',
                        'follows_if_the_belief_is': q['side']})
    if rows: write(data, rows)
