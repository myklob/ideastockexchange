"""Forecasting: a reader's own forecasts of the site's dated predictions, scored once each is settled (forecast.html).

The owner, January 2027: "I would like to set up a page to help facilitate Superforecasting as described in The Art and
Science of Prediction (2015)", and then that the site has to "engage people in predictions that are actually happening".
The site already holds dated predictions, each with a page of reasons and findings and a form that records what
happened (predictions.py). What it lacked is the book's habit: say how likely, as a number, change it as evidence comes
in, and keep score. So the page lists the predictions still open, takes a whole percent for each, keeps every change
with its day, and once the site records what happened gives each forecast its Brier score and groups the forecasts by
how sure they were.

forecast.js does all of it in the reader's browser, from data/forecasts.json, which as_json writes. A forecast is kept
in that browser and sent nowhere, so it is combined with nobody else's; no score on the site reads one, and this module
imports nothing of the site's (test_forecasting.py).

The page says what it does and never that forecasting here is a good idea. Whether it is one is argued as a belief under
the foundations topic (CASE), for and against, like every other reason for the site's design.

TITLE, PAGE   the page
DATA          the file forecast.js reads, under the site
VERSION       of that file's shape
CASE          the belief that argues whether the site should be used this way
BOOK          the book, as the page names it
WORDING       where the book's own ten steps can be read
PRACTICE      a tournament that takes forecasts from anyone and scores them against other people's
STEPS         the book's ten steps, reworded, each with what on this site does that step: (step, here, [(address,
              the heading of what it opens)]). An address that starts '#' is a part of the page itself
BANDS         how the record groups forecasts by how sure they were: (from, below, name), in percent
"""
TITLE = 'Forecasting'
PAGE = 'forecast.html'
DATA = 'data/forecasts.json'
VERSION = 1
CASE = 'idea-stock-exchange-used-forecast'
BOOK = 'Superforecasting: The Art and Science of Prediction, by Philip Tetlock and Dan Gardner (2015)'
WORDING = 'https://goodjudgment.com/philip-tetlocks-10-commandments-of-superforecasting/'
PRACTICE = ('https://www.gjopen.com/', 'Good Judgment Open')

STEPS = [
    ('Pick questions where the work pays off',
     'The predictions that fall due soonest are listed first, each with the source it will be checked against.',
     [('predictions.html', 'Predictions')]),
    ('Break the question into parts',
     'A prediction has a page of its own, where each reason it will happen and each reason it will not is a claim with a page of its own.',
     [('reading.html#reasons', 'Argument Trees')]),
    ('Start from how often such things happen, then look at this case',
     'Findings with their sources are listed apart from reasons, and the predictions already settled show how earlier ones came out.',
     [('reading.html#evidence', 'Evidence Ledger'), ('predictions.html', 'Predictions')]),
    ('Change the forecast as evidence comes in, a little at a time',
     'Every change to a forecast is kept with its day, and a page shows each day its Score moved and what moved it.',
     [('moved.html', 'Scores that moved most')]),
    ('Look for the forces that pull each way',
     'Everything for a claim is on the left of its page and everything against it on the right.',
     [('clash.html', 'Claims and objections that clash')]),
    ('Say how sure, as exactly as the question allows',
     'A forecast here is a whole percent from 1 to 99.',
     [('#open', 'Open predictions')]),
    ('Be neither too sure nor too cautious',
     'The record groups forecasts by how sure they were and shows how many in each group came true.',
     [('#record', 'My record')]),
    ('Find what went wrong, without hindsight',
     'A settled forecast is shown as it stood before the result was recorded, with its score beside what happened.',
     [('#record', 'My record')]),
    ('Work with other people',
     'A reason, a finding or an objection added to a prediction&rsquo;s page is there for the next forecaster to read and to answer.',
     [('reading.html#take-part', 'Taking part')]),
    ('Keep practising',
     'Forecasts made here are scored against what happened and against nobody else&rsquo;s. A public tournament scores them against other people&rsquo;s.',
     [PRACTICE]),
]

BANDS = [(0, 20, 'Under 20%'), (20, 40, '20% to 39%'), (40, 60, '40% to 59%'), (60, 80, '60% to 79%'), (80, 101, '80% and over')]

CAME_TRUE, DID_NOT = 'came true', 'did not'


def brier(percent, happened):
    """The Brier score as the book gives it, for a question with two answers: the squared distance between the forecast
    and what happened, added over both answers. 0 is a perfect forecast, 0.5 is what 50 percent scores whatever happens,
    and 2 is the worst. forecast.js holds the same rule and the tests hold the two to each other."""
    p = percent / 100.0
    return 2 * (p - (1.0 if happened else 0.0)) ** 2


def as_json(rows, today, rev=None):
    """What forecast.js reads. `rows` is every dated prediction the tracker knows, each a dict with key, text, belief,
    belief_text, side ('true': it follows if the belief is true), due (a date), how (the words of its deadline), outcome
    ('came true', 'did not', anything else or None) and recorded (the day its result was filed, or None). A prediction
    listed under two beliefs is given once, under the first. One whose record is still unclear stays closed and unscored."""
    seen, out = set(), []
    for r in rows:
        if r['key'] in seen or r.get('due') is None: continue
        seen.add(r['key'])
        settled = r.get('outcome') in (CAME_TRUE, DID_NOT)
        state = 'settled' if settled else 'waiting' if (r.get('outcome') or r['due'] < today) else 'open'
        d = dict(key=r['key'], text=r['text'], belief=r['belief'], belief_text=r['belief_text'], side=r['side'],
                 due=r['due'].isoformat(), how=r.get('how') or '', state=state)
        if settled: d['happened'] = r['outcome'] == CAME_TRUE
        if r.get('recorded'): d['recorded'] = r['recorded']
        out.append(d)
    order = {'open': 0, 'waiting': 1, 'settled': 2}
    out.sort(key=lambda d: (order[d['state']], d['due'], d['text']))
    done = [d for d in out if d['state'] == 'settled']
    return dict(version=VERSION, as_of=today.isoformat(), built_from=rev,
                bands=[dict(low=a, high=b, name=n) for a, b, n in BANDS],
                settled=dict(count=len(done), came_true=sum(1 for d in done if d['happened'])),
                predictions=out)
