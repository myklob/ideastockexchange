"""Whether a belief has reached consensus: its Score has settled, and enough different people have tested it.

The owner's definition (December 2026): "Consensus is achieved when belief scores stabilize with a sufficient number and
diversity of people verifying the validity of data and the soundness of arguments supporting the likelihood of
cause-and-effect relationships. Consensus is improved with linkage scores and the quality and quantity of independent,
blind scientific studies."

So a belief has reached consensus when it passes every one of five tests, one for each part of the first sentence:

    settled     the Score has stayed within SWING of everything filed for DAYS days (history.py keeps the past)
    people      at least PEOPLE accounts have filed a reason, finding or prediction on the page or beneath it
    diversity   no one account filed more than SHARE of those entries
    sources     at least SOURCES of the findings beneath it carry the day their source was checked
    reasons     at least REASONS of the reasons listed on it have something filed on their own page

and two figures from the second sentence stand beside them with no bar, because they strengthen a consensus and do not
make one: how many linkages are argued, and how many independent studies are cited, with how many were blind.

A Score that nobody has questioned does not move either, which is why a steady Score is one test of five. It says how
many people have worked on the question and never what any of them concluded: agreement is not counted, votes are not
counted, and a belief can reach consensus with a Score far below zero. The five bars are this site's judgment, published
on the method page. No scorer reads any of it (test_consensus.py)."""
import datetime, re

DAYS = 90
SWING = 0.10
PEOPLE = 5
SHARE = 0.50
SOURCES = 0.90
REASONS = 0.75

STUDIES = ('rct', 'meta', 'observational')
# the `blind` detail on a finding's listing: whether the people in the study, or the people judging the result, knew
# who was in which group. A study whose paper does not say carries 'not reported', and one nobody has looked up nothing.
BLIND = {'double': 'double blind', 'single': 'single blind', 'open': 'not blind', 'not reported': 'the paper does not say whether it was blind'}
NOBODY = 'anonymous'
# the kinds of entry that test a claim. A definition, a value, a film or a law listed on a page tests nothing, so whoever
# files one is not counted among the people who tested the belief
ENTRIES = ('argument', 'evidence', 'prediction')

# test -> (its name on the page, what it asks)
TESTS = {
    'settled': ('Days the Score has been steady', 'How long the Score has stayed within a tenth of everything filed for and against'),
    'people': ('People who have tested it', 'Accounts that have filed a reason, a finding or a prediction on this page or a page beneath it'),
    'diversity': ('Largest share filed by one person', 'The part of those entries that the busiest account added'),
    'sources': ('Sources checked', 'Findings here and beneath whose listing carries the day the source was checked'),
    'reasons': ('Reasons tested', 'Reasons listed here that have a reason or a finding filed on their own page'),
}


def steady_since(line, now, today, band):
    """The first day of the longest run, ending today, over which the Score moved by no more than `band`. line is the
    belief's lines in the record, [(day, Score, or None when the page was gone)] as history.levels gives them, and now the Score its page has."""
    since, lo, hi = str(today), now, now
    for day, v in reversed([dv for dv in line or () if dv[0] <= str(today)]):
        if v is None: break
        lo, hi = min(lo, v), max(hi, v)
        if hi - lo > band + 1e-9: break
        since = day
    return since


def blind_as(typed):
    """A typed Blind cell as one of the four values BLIND holds, or None: 'Double-blind' is double, 'not blind' open."""
    t = re.sub(r'[\s_-]+', ' ', str(typed or '')).strip().lower()
    if t in ('not blind', 'not blinded', 'unblinded', 'no', 'open label'): return 'open'
    t = re.sub(r' ?blind(ed)?$', '', t)
    return t if t in BLIND else None


def dated(typed):
    """Whether a Checked cell holds a day. Words in it ("not yet") say nothing was checked."""
    try: datetime.date.fromisoformat(str(typed or '').strip())
    except ValueError: return False
    return True


_IDS = (('doi', r'\b(10\.\d{4,9}/[^\s"<>?&#,;)\]]+)'), ('pmc', r'\bPMC(\d{5,})'), ('arxiv', r'\b(?:arxiv[^\d]{0,20}|abs/|pdf/|html/)(\d{4}\.\d{4,5})'),
        ('nber', r'(?:nber[^|]*?\bw|nber working paper (?:no\. ?|w)?)(\d{4,5})\b'))


def names(url, source):
    """Every name a study goes by in one finding's address and citation: its DOI, PMC, arXiv or NBER number, the
    address and the citation's words. Two findings that share any one of them cite the same study."""
    out = set()
    for text in (str(url or ''), str(source or '')):
        for kind, pattern in _IDS:
            for m in re.finditer(pattern, text, re.I): out.add(f'{kind}:{m.group(1).lower().rstrip(".")}')
    for u in re.findall(r'https?://\S+', str(url or '')): out.add(re.sub(r'^https?://(www\.)?', '', u.strip(',;').lower()).rstrip('/'))
    if source: out.add(' '.join(re.findall(r'\w+', str(source).lower())))
    return out


def studies(findings):
    """The distinct studies among findings, [(the names the study goes by, etype, replications, blind)] in: how many
    there are, how many independent results they stand for, how many are randomized trials and how many were blind. A
    study two findings cite counts once, and one with a replication count typed counts as that many results. A working
    paper and the journal article it became are two where neither citation names the other."""
    seen = []
    for by, etype, erq, blind in findings:
        if etype not in STUDIES: continue
        one = dict(by=set(by), n=max(erq, 1), rct=etype == 'rct', blind=blind in ('single', 'double'))
        for was in [s for s in seen if s['by'] & one['by']]:
            seen.remove(was)
            one = dict(by=one['by'] | was['by'], n=max(one['n'], was['n']), rct=one['rct'] or was['rct'], blind=one['blind'] or was['blind'])
        seen.append(one)
    return dict(studies=len(seen), results=int(sum(s['n'] for s in seen)), trials=sum(s['rct'] for s in seen), blind=sum(s['blind'] for s in seen))


def measure(line, now, gross, today, filed, findings, reasons_tested, reasons, links_argued, links):
    """The five tests and the two strengths for one belief, from plain values.

    filed      {account: how many reasons, findings and predictions it added on the page or beneath it}
    findings   [(the names its study goes by, etype, replications, blind, whether the source was read)] for every finding there"""
    since = steady_since(line, now, today, SWING * gross)
    days = (datetime.date.fromisoformat(str(today)) - datetime.date.fromisoformat(since)).days
    total = sum(filed.values())
    top = max(filed.values()) / total if total else None
    read = sum(1 for f in findings if f[4])
    part = lambda n, of: n / of if of else None
    tests = {
        'settled': dict(value=days, need=DAYS, met=bool(gross) and days >= DAYS, since=since, band=SWING * gross),
        'people': dict(value=len(filed), need=PEOPLE, met=len(filed) >= PEOPLE),
        'diversity': dict(value=top, need=SHARE, met=top is not None and top <= SHARE),
        'sources': dict(value=part(read, len(findings)), need=SOURCES, met=bool(findings) and read >= SOURCES * len(findings), n=read, of=len(findings)),
        'reasons': dict(value=part(reasons_tested, reasons), need=REASONS, met=bool(reasons) and reasons_tested >= REASONS * reasons, n=reasons_tested, of=reasons),
    }
    met = sum(t['met'] for t in tests.values())
    return dict(reached=met == len(tests), met=met, tests=tests, filed=total, links=dict(n=links_argued, of=links), studies=studies([f[:4] for f in findings]))
