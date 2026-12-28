"""Turn a GitHub issue into rows in the tables, a vote, or nothing, and say which on the issue.

    python3 intake.py --event "$GITHUB_EVENT_PATH"            what the intake workflow runs
    python3 intake.py --event event.json --dry-run            print every gh and git command instead of running it

There is no backend. A reader on a belief page fills in a form, the form opens a prefilled GitHub issue, and
this runs on the issue. Every form of the site's in .github/ISSUE_TEMPLATE arrives here: a contribution to an existing
page or to a cell of a topic page, a proposed belief, a vote, a play-money stake, a market on Kalshi or Polymarket, a
war of ideas, the same claim on another argument site, and a Reason Outline, which carries any number of rows
at once as plain text (outline_read reads it, outline_file files it; see process_outline). GitHub renders a
submitted form as markdown, one "### Label" heading per field with the value under it ("_No response_" when the
field was left empty), so the first job is to read that back.

The second job is the one the owner asked for: a claim that is already on the site must not be added twice.
The page shows the claims that read alike as the reader types, with a port of the same measure, and stops a post only
where the words are the very ones of a claim it lists; every other call is made here, with the real measure
(similarity.py, over the full tables, drafts included). At or above MERGE, and saying neither the opposite nor another
thing with one word put for another (same_claim), the submission is the existing claim and is counted as the submitter's vote for it; if that claim is not yet a row on the page it was submitted to,
a pull request adds just that row, so the placement the reader proposed is kept. If it is a row there and the form
holds something the row does not (a newer reading, another source), the vote is counted and the issue stays open for
the maintainer, because no post changes a stored row (not_there_yet). A work is matched by its title and never with a
claim, and words for a cell that is only words (CELLS_ONLY) are matched with nothing but the same words in the same part
of that page (there_already). Between FLAG and MERGE the rows
are added and the maintainer is shown the near matches to decide. A vote never moves a score; it is recorded in
content/votes.csv, one row per (page, on, login), latest wins, and the site shows it next to the analysis as what
people think. `on` is empty for a vote on whether a claim is true, and is the page a row sits on for a vote on
whether that row bears on that page, which is a vote on the argument as an argument rather than on its claim.

Every row a submission adds says who added it and when (`added_by`, `added`) and, for a source, where it can be
read and the day it was checked (`url`, `checked`), as named fields in the row's extra cell, so the exports
carry them and the page shows them under the row. A proposed belief is the one page a submission adds that no row
points at, so no row can say who proposed it: content/proposals.csv does (key, login, date, issue), written in the
same pull request as the belief (record_proposals). Like votes.csv it is outside the two scored tables.

Nothing here runs gh or git directly. Every command goes through a runner that a test replaces and that
--dry-run replaces with print, so the whole flow can be exercised without a token or a repository.

Decisions on the outline form, where the spec left a choice:
- A post's votes go straight to the default branch in one commit, as a vote from the vote form does, and its rows go
  in a pull request. A vote needs no review and never moves a score; the spec asks that a post's votes land in one
  commit rather than one push each, which is what this does.
- A post with a stop files nothing and leaves the issue open, because editing the issue is how the sender fixes it;
  the pull request an earlier version of the issue opened is closed, so a version the sender has since changed cannot
  be merged by mistake. A post that adds no rows closes that pull request too.
- A post whose only output is requests or correction requests opens no pull request (there is nothing to commit) and
  leaves the issue open for the maintainer, who reads the requests there. A post that leaves nothing for anyone to do
  is answered and closed.
- The reply goes on the issue and in the pull request inside a ```reasons fence, so GitHub keeps its indentation and
  the reply pasted back into the form is read as a post (the reader reads only inside such a fence). Every stop is
  also listed above it, and a reply too long for GitHub is cut with a note saying so. The list of stops, the requests
  and the sender's note are cut the same way, so no comment or body is ever too long for GitHub to take.
- A vote on a page the post itself adds goes in the pull request, not on the default branch: until it is merged the
  page is not on the site, and a vote left behind by a pull request that is never merged would wait for the next page
  given that key.
- A post whose lines were not read, and that filed, counted and asked for nothing, leaves the issue open, as a post
  with requests does, so the sender can fix them by editing it. A closed issue's reply says to open a new one, since
  editing a closed issue runs nothing.
- A body too long to pass to gh as one argument (Linux takes at most 131,072 bytes, which a reply in another alphabet
  reaches well within GitHub's 65,536 characters) is passed in a file instead.
- A new key is cut to 60 characters at a hyphen (fit_key), the longest a post can name and the longest stored, so a
  belief written as five long hashtags still has a page a post can point back at.
- parse_body reads no heading inside the code block the form puts round the outline box, since the form always
  closes that block before its next heading: a line of the outline that reads '### Source' or '### Note' is part of
  the outline. Once a fence the sender wrote (```reasons) has closed that block early, a form's own heading ends the
  field again, as it does in a block the sender opened in any other box, so a fence left open swallows nothing.
- Typed words that reach the pull request, its title, the commit message or a comment outside a code block (the
  title, the sender's note, the requests and corrections, the stops) have '#12' and '@name' written with the
  full-width number sign and at sign (inert), 'GH-12' with a non-breaking hyphen and an address on github.com with a
  one-dot leader, so a post cannot close or link another issue on merge, or notify anyone; a '[skip ci]' marker and
  its four other spellings take full-width brackets, so merging a post still runs the checks and publishes it. A
  form's title, which is its commit message too, is made inert the same way. The reply itself sits in a code block,
  where GitHub reads neither, fenced with more backticks than any line of it starts with (fenced), so no line the
  sender typed can close the block early; the reply is cut so that it fits with both fences, however long they are.
- A pull request's branch starts at the commit the tables were read from when a vote this run pushed had to be
  rebased onto a newer default branch (Git.branch), so it adds rows and takes out none merged meanwhile. It may then
  need the conflict any two pull requests that add rows at one place need, and says so on GitHub, rather than
  removing a row nobody sees go.
- An edited issue is the post, whichever form it came from. A vote an earlier version of it counted on the default
  branch that this version does not cast is taken back in the same commit as this version's votes, and a version that is
  refused or stops takes back all of them, since nothing in it counts, and closes the pull request the earlier one opened.
  So a line that cast a vote by mistake (a denial read as the claim it denies) can be undone by editing the issue. A step
  of the site's own that fails (StepFailed: a push, a check) is no answer to the sender, and undoes nothing.
"""
import argparse, csv, datetime, json, math, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import ise_tables as IT
from integrity import cycles_in_tables
from similarity import FLAG, MERGE, words, grams, idf, wjaccard, opposite, reverses, substitutes
import vocab as V
import standalone as ST
import address as ADDRESS

CONTENT = os.path.join(HERE, 'content')
WORKBOOK = os.path.join(HERE, 'ISE_Data_Entry.xlsx')
# `on` is last so a votes.csv written before it existed is still the same table with one column fewer
VOTE_COLS = ['key', 'login', 'vote', 'issue', 'date', 'on']
SITE = ADDRESS.SITE
REPO = 'https://github.com/myklob/ideastockexchange'
DEFAULT_BRANCH = 'master'
BOT = ('github-actions[bot]', '41898282+github-actions[bot]@users.noreply.github.com')
# every table a page carries that takes a row from a form, in the page's own order, then the cells of a topic
# page; the shapes are copied from the rows already in content/edges.csv (see rows_for)
PAGE_SECTIONS = ('argument', 'evidence', 'falsify', 'prediction', 'criterion', 'cba', 'short_term', 'long_term', 'component',
                 'assumption', 'interest', 'value', 'shared_interest', 'compromise', 'motive', 'dispute', 'obstacle', 'alternative',
                 'bias', 'media', 'law', 'upstream', 'downstream', 'similar', 'definition', 'person', 'impact', 'interest_listing')
TOPIC_SECTIONS = tuple(k for k in IT.TOPIC_SECTIONS if k != 'topic_media')   # a media cell needs a media page, which a form cannot make
SECTIONS = PAGE_SECTIONS + TOPIC_SECTIONS
SIDES = ('agree', 'disagree')
NO_SIDE = ('criterion', 'component', 'short_term', 'long_term', 'value', 'shared_interest', 'compromise', 'dispute', 'definition',
           'interest_listing', 'direction', 'stack', 'common', 'criteria', 'related')
TEXT_ONLY = ('value', 'dispute', 'definition')          # a row with no page of its own, only words
CELLS_ONLY = TEXT_ONLY + ('topic_values', 'stack')      # with the cells of a topic page that are only words: what is typed is never a claim's page
INTEREST_SECTIONS = ('interest', 'interest_listing')     # rows that point at an interest page
# the fixed categories of a topic cell, where the cell has them; rung is typed and checked by RUNG
CATEGORIES = {'direction': ('-100', '-50', '0', '+50', '+100'), 'strength': ('Modest', 'Moderate', 'Strong', 'Total'),
              'stack': ('oppose', 'skeptical', 'mixed', 'supportive', 'support', 'split'), 'engagement': ('1', '2', '3', '4'),
              'common': ('shared', 'conflict', 'compromise'), 'related': ('parent', 'child', 'sibling', 'opposing')}
RUNG = re.compile(r'^(general|political|topic|[A-Z](\.\d+)?)$')
KEY_WORDS = 5
KEY_ROOM = 60       # the longest key a post can name ([key] or the page's address), and the longest stored
# field label as GitHub renders it -> field id, per form; the labels are the contract in the brief
FIELDS = {
    'contribution': {'Page': 'page', 'Section': 'section', 'Side': 'side', 'The claim': 'text', 'Category': 'category',
                     'Source': 'source', 'URL': 'url', 'Date checked': 'date', 'Estimate': 'magnitude', 'Low end': 'mag_low',
                     'High end': 'mag_high', 'Units': 'units', 'Who gains or pays': 'who', 'Latest reading': 'reading', 'Why it bears on the page': 'why',
                     'Kind of post': 'tag', 'Argument listed on the page': 'row'},
    'belief': {'The belief': 'text', 'Topic': 'topic', 'A reason to agree': 'agree',
               'A reason to disagree': 'disagree', 'Source': 'source'},
    'vote': {'Page': 'page', 'Vote': 'vote', 'On page': 'on', 'Why': 'why'},
    'outline': {'The outline': 'text', 'Note': 'note'},
    'stake': {'Page': 'page', 'Kind': 'kind', 'Side': 'side', 'Amount': 'amount'},
    'market': {'Page': 'page', 'Exchange': 'exchange', 'Market address': 'address', 'Market title': 'title'},
    'war': {'Page': 'page', 'Ends on': 'ends'},
    'elsewhere': {'Page': 'page', 'Other site': 'site', 'Claim address': 'address'},
}
FORMS = tuple(FIELDS)
# a heading a form used to render -> the one it renders now, so an issue filed, or a post copied as text, before the
# rename still reads
RENAMED = {'Row': 'Argument listed on the page', 'Belief listed on the page': 'Argument listed on the page'}
LABELS = {label for form in FIELDS.values() for label in form}
# the boxes a form renders as a code block of its own (render: in the issue template)
RENDERED = {'The outline'}
# the headings a form renders even when left empty; a form read back by its headings alone need not carry them
OPTIONAL = {'Source', 'URL', 'Date checked', 'Category', 'Why it bears on the page', 'Topic', 'A reason to agree',
            'A reason to disagree', 'Why', 'On page', 'Estimate', 'Low end', 'High end', 'Units', 'Who gains or pays',
            'Latest reading', 'Kind of post', 'Argument listed on the page', 'Note', 'Ends on'}
# the estimate a cost or benefit form takes, field id -> edges column; each is copied only when it is a number
ESTIMATE = (('magnitude', 'magnitude'), ('mag_low', 'mag_low'), ('mag_high', 'mag_high'))
# one heading that only that form carries, for an issue whose label did not stick
SIGNATURE = {'contribution': 'The claim', 'belief': 'The belief', 'vote': 'Vote', 'outline': 'The outline', 'stake': 'Amount',
             'market': 'Market address', 'war': 'Ends on', 'elsewhere': 'Claim address'}
TITLE_ROOM = 200    # the longest title of an outside market a page will show
THING = {'argument': 'reason', 'evidence': 'finding', 'prediction': 'prediction', 'criterion': 'criterion',
         'cba': 'cost or benefit', 'interest': 'interest', 'falsify': 'evidence that would move it', 'assumption': 'assumption',
         'component': 'component', 'short_term': 'short-term effect', 'long_term': 'long-term effect', 'value': 'value',
         'shared_interest': 'shared interest', 'compromise': 'compromise', 'motive': 'motive', 'dispute': 'dispute',
         'obstacle': 'obstacle', 'alternative': 'best alternative', 'bias': 'bias', 'media': 'work', 'law': 'law', 'upstream': 'broader belief',
         'downstream': 'narrower belief', 'similar': 'similar belief', 'definition': 'definition', 'person': 'person on the record',
         'impact': 'reason about influence', 'interest_listing': 'interest at stake', 'direction': 'position', 'strength': 'claim strength',
         'rung': 'rung', 'stack': 'assumption behind a position', 'topic_values': 'value', 'engagement': 'engagement',
         'common': 'common ground', 'criteria': 'criterion', 'related': 'related topic'}
PR_SETTING = ('Allow GitHub Actions to create and approve pull requests')

def one_thing(section):
    """One entry of this section in plain words, for a message: a reason, an interest, evidence that would move it."""
    what = THING.get(section, section.replace('_', ' '))
    return what if section in ('falsify', 'common', 'engagement') else ('an ' if what[0] in 'aeiou' else 'a ') + what

NO_MOVE = 'A vote never moves a score; the page shows it next to what the analysis says, as what people think.'
PLAY = 'It is play money and no score reads it: the price of a share is the truth score, and money does not move it.'
SLIP = 'To correct this stake, edit this issue before the day ends in UTC. After that it stands.'
# what the stake form's two dropdowns say, and what the ledger calls it
STAKE_SIDE = {'for': 'agree', 'against': 'disagree', 'agree': 'agree', 'disagree': 'disagree', 'higher': 'agree', 'lower': 'disagree'}


class IntakeError(Exception):
    """Something the workflow should fail on, with the message already fit to print."""


class StepFailed(IntakeError):
    """A step of the site's own that did not work (a git or gh command, a check of the tables), and no fault in what was sent."""


# ------------------------------------------------------------------------------------------- the issue
def parse_body(body):
    """The rendered issue form back into {label: value}. An empty field renders as _No response_. A line inside a
    code block is never a heading, so an outline (which the form renders as one) keeps any line it has that starts
    with ###. In a code block a sender opened, a form's own heading still ends the field, so a fence left open does
    not swallow the rest of the form; in the block the form itself puts round a box it renders (RENDERED), only the
    closing fence does, since the form always closes it before the next heading."""
    out, label, lines, fence, own = {}, None, [], False, False
    def close():
        if label is not None:
            v = '\n'.join(lines).strip()
            out[label] = '' if v == '_No response_' else v
    for line in (body or '').replace('\r\n', '\n').split('\n'):
        m = re.match(r'^###\s+(.+)$', line)
        head = RENAMED.get(m.group(1).strip(), m.group(1).strip()) if m else None
        if m and (not fence or (head in LABELS and not own)):
            close(); label, lines, fence, own = head, [], False, False
            continue
        s = line.strip()
        if fence: fence = not re.fullmatch('`{3,}', s)
        else:
            fence = s.startswith('```')
            own = fence and label in RENDERED and not any(x.strip() for x in lines)
        if not fence: own = False
        if label is not None: lines.append(line)
    close()
    return out


def form_of(labels, parsed):
    """Which form an issue came from: its label when one of ours stuck, otherwise the heading only that form
    carries. None when it is not one of ours, which the workflow filter should already have caught."""
    for name in FORMS:
        if name in labels: return name
    for name, heading in SIGNATURE.items():
        if heading in parsed and all(h in parsed for h in FIELDS[name] if h not in OPTIONAL): return name
    return None


# where a post goes, at the end of the title a phone sends (contribute.js, phoneTitle): GitHub's app keeps the title and
# drops the form's fields
PLACE = re.compile(r'\s*\[(?:belief(?P<topic> (?!\+\])[^\[\]]+?)?|(?P<page>[a-z0-9-]+) (?P<section>[a-z_]+) (?P<side>agree|disagree)(?: =(?P<category>[^\[\]\s]+))?(?: (?P<tag>[a-z]+\.[a-z0-9-]+)(?: (?P<row>[a-z0-9-]+))?)?)(?P<more> \+)?\]\s*$')
NOT_OURS = "did not come from one of the site's forms"
DROPPED = ("GitHub's phone app drops the boxes of a form, so only the claim and where it goes came through. A source or anything "
           'else typed on the site is not here: paste the copied post into the issue to add it')


def from_title(title, form, body):
    """The fields a phone's title holds, for an issue that arrived with none of the form's headings; None when the
    title does not say where the post goes. Anything the sender typed in the empty box is kept as the note beside it."""
    m = PLACE.search(title)
    if form not in ('contribution', 'belief') or not m or bool(m['page']) != (form == 'contribution'): return None
    typed = ' '.join((body or '').split())
    head = title[:m.start()].rstrip()
    # a title that ends in its colon says what the post is, and the claim was typed in the box
    text = typed if head.endswith(':') else head.partition(':')[2].strip() or typed
    if not text: return None
    why = '' if typed == text else typed
    if form == 'belief': return {'text': text, 'topic': (m['topic'] or '').strip(), 'why': why}, bool(m['more'])
    return {'text': text, 'page': m['page'], 'section': m['section'], 'side': m['side'], 'why': why, 'category': m['category'] or '',
            'tag': m['tag'] or '', 'row': m['row'] or ''}, bool(m['more'])


def submission(issue):
    """The issue as the fields the forms define, plus who sent it and when."""
    parsed = parse_body(issue.get('body'))
    labels = {(l.get('name') if isinstance(l, dict) else l) for l in issue.get('labels') or []}
    form = form_of(labels, parsed)
    place = PLACE.search(issue.get('title') or '')
    if form is None and place and not any(h in LABELS for h in parsed): form = 'contribution' if place['page'] else 'belief'
    if form is None: raise IntakeError(f'this issue {NOT_OURS}; nothing to do')
    # a sentence, a source or a figure is one line in the tables however its box was typed; an outline, and a note to the maintainer, are as typed
    fields = {fid: v.strip() if form == 'outline' or fid == 'why' else ' '.join(v.split()) for fid, v in ((fid, parsed.get(label) or '') for label, fid in FIELDS[form].items())}
    title, dropped = issue.get('title') or '', False
    if not any(label in parsed for label in FIELDS[form]):
        held = from_title(title, form, issue.get('body'))
        if held:
            fields.update(held[0])
            dropped = held[1]
    fields.update({fid: key_typed(fields[fid]) for fid in ('page', 'row', 'on') if fid in fields})
    title = PLACE.sub('', title)
    when = (issue.get('updated_at') or issue.get('created_at') or '')[:10]
    return {'form': form, 'fields': fields, 'number': int(issue.get('number') or 0),
            'login': (issue.get('user') or {}).get('login') or 'anonymous',
            'date': when if re.match(r'^\d{4}-\d{2}-\d{2}$', when) else today(),
            'title': title, 'dropped': dropped}


def today(): return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


# ------------------------------------------------------------------------------------------- the tables
class Tables:
    """The tables from a content folder, with what appending a row needs to know: which keys are taken,
    which belief a page sits under, and the topic that belief is filed under."""

    def __init__(self, content, rows=None):
        """rows, when given, is (pages, edges, topics) already read, so a caller that has the tables in hand (the
        site build, which prints every page as an outline) does not read them twice."""
        self.content = content
        self.pages, self.edges, self.topics = rows if rows is not None else (*IT.read_csv(content), IT.read_topics(content))
        self.by_key = {p['key']: p for p in self.pages}
        # a group's key is taken too: a page and a group with one key would make a row's `page` ambiguous
        self.groups = IT.read_groups(content) if content and os.path.exists(content) else []
        self.keys = set(self.by_key) | {t['key'] for t in self.topics} | {g['key'] for g in self.groups} | set(IT.read_moved(content))

    def has(self, key): return key in self.by_key

    def is_topic(self, key): return any(t.get('key') == key for t in self.topics)

    def kind(self, key):
        """The kind of a page as ise_tables.HOLDS names them, which for a topic says whether people take a side on it."""
        topic = next((t for t in self.topics if t.get('key') == key), None)
        return IT.topic_kind(topic) if topic is not None else (self.by_key.get(key) or {}).get('kind') or 'claim'

    def on_page(self, page, claim, section=None):
        """Is this claim already a row on this page (in this section, for a topic cell)?"""
        return any(e.get('page') == page and e.get('claim') == claim and (section is None or e.get('section') == section)
                   for e in self.edges)

    def root(self, key):
        """The belief a page sits under, by following parent upward; the page itself when nothing is above it."""
        seen = set()
        while key in self.by_key and key not in seen:
            seen.add(key)
            up = self.by_key[key].get('parent')
            if not up or up not in self.by_key: return key
            key = up
        return key

    def topic_of(self, key):
        return (self.by_key.get(self.root(key)) or {}).get('topic') or ''

    def topic_key(self, wanted):
        """A topic by key, or by name ignoring case; '' when nothing matches, and the PR says so."""
        w = (wanted or '').strip().lower()
        if not w: return ''
        for t in self.topics:
            if t.get('key', '').lower() == w: return t['key']
        for t in self.topics:
            if (t.get('name') or '').strip().lower() == w: return t['key']
        return ''

    def new_key(self, text):
        """A slug of the first content words, made unique against every key in the tables and every key handed
        out so far in this run: -2, -3 and so on, the same way the workbook builder disambiguates."""
        base = IT.slug(text, KEY_WORDS)
        key, n = fit_key(base), 1
        while key in self.keys:
            n += 1; key = fit_key(base, n)
        self.keys.add(key)
        return key

    def add(self, pages, edges):
        self.pages += pages; self.edges += edges
        for p in pages: self.by_key[p['key']] = p

    def write(self):
        IT.write_csv(self.pages, self.edges, self.content, topics=self.topics)


def fit_key(base, n=1):
    """base, or base-n for n above 1, cut to KEY_ROOM characters at a hyphen where it can be, so five long words (or
    hashtags) still make a key that a post can name and a file system can hold."""
    tail = f'-{n}' if n > 1 else ''
    if len(base) + len(tail) > KEY_ROOM:
        cut = base[:KEY_ROOM - len(tail)]
        if '-' in cut and base[len(cut)] != '-': cut = cut.rsplit('-', 1)[0]
        base = cut.strip('-') or 'page'
    return base + tail


def source_text(f):
    """The source as one line, for the one place that has no structured fields to put the address in: a new
    work's "where to find it" on its own page, as "title, producer, year, URL (checked date)". A row keeps the
    three apart (see provenance)."""
    parts = [x for x in (f.get('source', ''), IT.tidy_address(f.get('url'))) if x]
    out = ', '.join(parts)
    if f.get('date'): out = (out + ' ' if out else '') + f'(checked {f["date"]})'
    return out


def _cell(v):
    """A value written into the extra cell, which separates fields with a bar."""
    return str(v).replace('|', '%7C').strip()


def provenance(sub):
    """Who added a row and when, and where its source can be read and the day it was checked: named fields of the
    row's extra cell, so they ride along in every export and the page can show them under the row."""
    f = sub['fields']
    out = {}
    if IT.tidy_address(f.get('url')): out['url'] = _cell(IT.tidy_address(f['url']))
    if f.get('date'): out['checked'] = _cell(f['date'])
    out['added_by'] = _cell(sub['login'])
    out['added'] = sub['date']
    if f.get('tag'): out['tag'] = _cell(f['tag'])
    return out


def stamp(e, sub):
    """The row with its provenance added to whatever its extra cell already carries."""
    x = IT.parse_extra(e.get('extra'))
    x.update(provenance(sub))
    e['extra'] = IT.fmt_extra(x)
    return e


def record_proposals(content, pages, sub):
    """Who proposed each belief among the pages a submission adds, written to content/proposals.csv. A new belief
    has no row pointing at it for stamp() to mark, and the pages table names no author on purpose (no scorer may
    read one), so without this a belief proposed with no reason attached says nowhere who proposed it. Returns the
    file written, for the commit, or None when the submission proposes no belief."""
    new = [p['key'] for p in pages if p.get('kind') == 'belief']
    if not new: return None
    rows = [r for r in IT.read_proposals(content) if r['key'] not in new]
    rows += [{'key': k, 'login': str(sub['login']).strip(), 'date': sub['date'], 'issue': str(sub['number'])} for k in new]
    return IT.write_proposals(rows, content)


# the boxes GitHub's own form shows for every kind of entry and only some kinds have a place for, with the kinds that do
ONLY_FOR = ((('category',), tuple(CATEGORIES) + ('rung',), 'A category is where an entry stands on a topic page; the category of a cost or benefit is its units.'),
            (('magnitude', 'mag_low', 'mag_high', 'units', 'who'), ('cba',), 'An estimate, its units, and who gains or pays go with a cost or a benefit.'),
            (('reading',), ('criterion', 'criteria'), 'A latest reading goes with a criterion.'))
LEFT_OUT = 'Not filed: '


def boxes(f, ids):
    """The filled-in boxes among these field ids, as the form names them, with what was typed in each, on one line and cut
    where it runs long."""
    names = {fid: name for form in ('contribution', 'belief') for name, fid in FIELDS[form].items()}
    if 'topic' in f: names['why'] = 'What you typed in the empty box'      # a belief's form has no box for it, and GitHub's phone app shows one with no name
    typed = {fid: ' '.join((f.get(fid) or '').split()) for fid in ids}
    return [f'{names[fid]} ("{t if len(t) <= 300 else t[:299].rstrip() + chr(0x2026)}")' for fid, t in typed.items() if t]


def unused_row(f):
    """The box that names a listed argument, where the post is not of a kind that is about one, so nothing reads it."""
    kind = V.BY_ID.get((f.get('tag') or '').strip())
    return ('row',) if kind is None or kind['target'] == 'page' else ()


def left_out(f):
    """One line for the boxes somebody filled in that an entry of this kind has no place for, so that nothing typed is
    lost without a word. The site's own forms show no such box; GitHub's shows every box for every kind."""
    out = [f'{LEFT_OUT}{", ".join(boxes(f, ids))}. {why}' for ids, sections, why in ONLY_FOR if f.get('section') not in sections and boxes(f, ids)]
    return out + [f'{LEFT_OUT}{x}. The Respond link beside an argument fills in that box and the Kind of post that goes with it.' for x in boxes(f, unused_row(f))]


def cells(e):
    """An entry as {the name of a cell: what it holds}: its own columns, and the details kept in the one called extra."""
    return {**{c: e.get(c) for c in IT.EDGE_COLS if c != 'extra' and e.get(c) not in (None, '')},
            **{f'extra {k}': v for k, v in IT.parse_extra(e.get('extra')).items()}}


def cells_typed(f, tables, claim=None):
    """The cells of the entry this form would add, without who sent it and when."""
    e = topic_row(f, claim) if tables.is_topic(f['page']) else page_row(f, tables, claim)
    more = provenance({'fields': f, 'login': '', 'date': ''})
    return {**cells(e), **{f'extra {k}': more[k] for k in ('url', 'checked', 'tag') if k in more}}


# the parts where a cell says whose an entry is, so that the same words can stand there once for each
WHOSE = {**dict.fromkeys(('interest', 'assumption', 'alternative', 'motive', 'obstacle', 'bias', 'topic_values', 'engagement'), 'side'), 'stack': 'category'}


def there_already(f, tables, key=None):
    """The entries of the page that say what the form says: those that list the page `key`, the ones in the part the form is for
    before any other (a topic can list a claim in several), or else those of that part that are only words, and the same ones."""
    on = [e for e in tables.edges if e.get('page') == f['page']]
    part = [e for e in on if e.get('section') == f['section']]
    mine = [e for e in part if e.get('claim') == key] or [e for e in on if e.get('claim') == key and not tables.is_topic(f['page'])] if key else []
    if mine: return mine
    text, new, whose = _fold(f['text']), cells_typed(f, tables), WHOSE.get(f['section'])
    cell = next((c for c, v in new.items() if _fold(v) == text), 'text')
    # the values a side of a topic advertises stand in one cell, "fairness; player safety", and can be typed one or several at a time
    each = lambda v: set(map(_fold, str(v or '').split(';') if f['section'] == 'topic_values' else [v])) - {''}
    typed = each(f['text'])
    return [e for e in part if not e.get('claim') and (have := cells(e)) and typed <= each(have.get(cell)) and (not whose or have.get(whose) == new.get(whose))]


def not_there_yet(f, tables, mine):
    """The filled-in boxes an entry of this kind takes and whose words are not in the cell this form would put them in, on any of
    `mine`, the entries the page already has for the claim: a newer reading, another source, a result reported in the words
    of a forecast."""
    import outline_names as N
    page, section, key = f['page'], f['section'], mine[0].get('claim')
    found = (tables.by_key.get(key) or {}).get('where_found') if section == 'media' else ''      # on the work's own page
    have, typed = [cells(e) for e in mine], cells_typed(f, tables, key)
    addresses = {a for h in have for v in (*h.values(), found) if isinstance(v, str) for a in (*IT.web_addresses(v)[0], *(a for _, a in IT.addresses_in(v)))}
    # the kind a part's own form sends says no more than the part and the side do
    where = ('topic' if tables.is_topic(page) else tables.kind(page), section, f['side'], *((tables.by_key.get(k) or {}).get('type') for k in (page, key)))
    plain = {N.default_kind(*where, from_row=r)[0] for r in (False, True)}
    within = lambda v, words: bool(_fold(v)) and re.search(rf'(?<!\w){re.escape(_fold(v))}(?!\w)', _fold(words)) is not None
    def there(fid):
        v = f[fid]; links, beside = IT.web_addresses(v) if fid == 'url' else ([], '')
        if links and not beside and addresses.issuperset(links) or fid == 'tag' and v in plain or fid in ('source', 'date') and within(v, found): return True
        rest = cells_typed({**f, fid: ''}, tables, key)
        its = {c: x for c, x in typed.items() if rest.get(c) != x}
        if section == 'criteria' and fid in ('source', 'reading'): return any(within(v, h.get('extra reading')) for h in have)
        return bool(its) and any(all(_fold(h.get(c)) == _fold(x) for c, x in its.items()) for h in have)
    other = {fid for ids, sections, _ in ONLY_FOR if section not in sections for fid in ids}.union(('page', 'section', 'side', 'text', 'row'))
    return boxes(f, [fid for fid in FIELDS['contribution'].values() if fid not in other and (f.get(fid) or '').strip() and not there(fid)])


def typed_notes(f, tables):
    """What the pull request says of the boxes that are not on the entry in the words they were typed in."""
    notes = []
    if f['section'] == 'cba':
        cols, said = estimate(f, tables)
        notes += said
        if 'magnitude' in cols: notes.append('The estimate is the submitter\'s, in the units they gave; check it before merging, because it is the one typed number the page multiplies.')
        else: notes.append(NOTES['cba'])
    if f.get('why'): notes.append('Why it bears on the page, in the submitter\'s words: ' + f['why'])
    return notes + left_out(f)


def _fold(v):
    """Typed words as they are compared: in small letters, with straight quotes, one space between them and no full stop at the end."""
    return ' '.join(str(v or '').lower().translate({0x2018: "'", 0x2019: "'", 0x201c: '"', 0x201d: '"'}).split()).strip(' .')


def _number(v):
    try: x = float(str(v).replace(',', '').strip())
    except ValueError: return None
    return x if math.isfinite(x) else None


def estimate(f, tables):
    """A cost or benefit's estimate as the reader typed it: ({column: value}, notes). A number is copied onto the
    row only when it is one; the units become the row's category, the column the page reads them from; who
    gains or pays becomes the row's interest when it names an interest page by key or by its words. A note on
    what was typed and not copied starts with LEFT_OUT, so the sender is told as well as the maintainer."""
    cols, notes, signed = {}, [], {}
    for fid, col in ESTIMATE:
        raw = (f.get(fid) or '').strip()
        if not raw: continue
        x = _number(raw)
        if x is None:
            alone = ' Write the number alone, and what it counts (dollars, for one) in Units.' if _number(re.sub(r'[^\d.,-]', '', raw)) is not None else ''
            notes.append(f'{LEFT_OUT}{boxes(f, (fid,))[0]}. It is not a number.{alone}'); continue
        if x < 0: notes.append(f'{raw} was typed as negative; magnitudes are written positive and the side says whether it is a cost.')
        signed[col], x = x, abs(x)
        cols[col] = int(x) if x == int(x) else x
    ends = [signed[c] for c in ('mag_low', 'mag_high') if c in signed]
    if len(ends) == 2 and min(ends) < 0:
        low, high = sorted((cols.pop('mag_low'), cols.pop('mag_high')))
        if max(ends) <= 0: cols.update(mag_low=low, mag_high=high)      # -500 to -100 is 100 to 500
        else: notes.append(f'{LEFT_OUT}{", ".join(boxes(f, ("mag_low", "mag_high")))}. One end is below zero and the other above it. Both are written positive, and the side says whether it is a cost.')
    lo, hi, mid = cols.get('mag_low'), cols.get('mag_high'), cols.get('magnitude')
    if lo is not None and hi is not None and lo > hi:
        notes.append(f'{LEFT_OUT}{", ".join(boxes(f, ("mag_low", "mag_high")))}. The low end is above the high end.')
        cols.pop('mag_low'); cols.pop('mag_high')
    elif mid is not None and ((lo is not None and mid < lo) or (hi is not None and mid > hi)):
        notes.append('The estimate falls outside the range typed with it; check which is meant before merging.')
    if f.get('units'): cols['category'] = f['units'].strip()
    who = (f.get('who') or '').strip()
    if who:
        hit = next((p['key'] for p in tables.pages if p.get('kind') == 'interest' and (p['key'] == who or _fold(p.get('text')) == _fold(who))), None)
        if hit: cols['who'] = hit
        else: notes.append(f'{LEFT_OUT}{boxes(f, ("who",))[0]}. No interest on the site says exactly that. Add it as an interest on the belief\'s page first, and a cost or benefit can then name it.')
    if cols.get('magnitude') is not None and not f.get('units'):
        notes.append('An estimate was typed with no units, so it cannot be priced until the units are filled in.')
    return cols, notes


# a row's factor page: the edges column that names it and the page kind (factor_page names and fills the page)
FACTOR = {'link': ('link', 'linkage'), 'imp': ('imp', 'importance'), 'uniq': ('uniq', 'uniqueness'), 'equiv': ('equiv', 'equivalence')}
ROW_TYPE = {'argument': 'Argument', 'evidence': 'Evidence', 'prediction': 'Prediction', 'interest': 'Interest', 'media': 'Media'}
# an importance page's rowkind, in the words the stored pages use
ROW_KIND = {('argument', 'agree'): 'reason to agree', ('argument', 'disagree'): 'reason to disagree',
            ('evidence', 'agree'): 'supporting finding', ('evidence', 'disagree'): 'weakening finding',
            ('prediction', 'agree'): 'prediction if the belief is true', ('prediction', 'disagree'): 'prediction if the belief is false',
            ('media', 'agree'): 'work', ('media', 'disagree'): 'work'}


def factor_page(tables, cell, e, other=None):
    """A new, empty factor page for the row e, with the key and the cells the stored pages of that kind have:
    <type>-<x>-<y> keys (argu-, evid-, pred-, inte-, medi-, imp-, uniq-, equiv-, drives-), the nearest belief above
    as parent. The forms and Reason Outline both open pages here, so a page reads the same whichever way it came.
    Returns (key, page); the key is reserved in tables.keys."""
    by = tables.by_key
    def words(k, n):
        # from the key, which is the claim's first words as first written: a claim's factor pages keep their names
        # when its sentence is improved. A key too short to name anything (r1) falls back on the sentence.
        own = IT.slug((k or '').replace('-', ' '), n)
        text = (by.get(k) or {}).get('text')
        return own if len(own.split('-')) >= n or not text else IT.slug(text, n)
    def belief_above(k):
        seen = set()
        while k in by and k not in seen:
            seen.add(k)
            if by[k].get('kind') == 'belief': return k
            up = by[k].get('parent')
            if not up or up not in by: break
            k = up
        return tables.root(k)
    P, C, section, side = e.get('page'), e.get('claim'), e.get('section'), e.get('side') or ''
    B = belief_above(P)
    if cell == 'link':
        typ = ROW_TYPE.get(section, 'Argument')
        base, page = f'{typ.lower()[:4]}-{words(C, 3)}-{words(P, 2)}', {
            'kind': 'linkage', 'parent': B, 'x': C, 'y': P, 'type': typ, 'direction': 'Weakens' if side == 'disagree' else 'Supports'}
    elif cell == 'bearing':
        X = (by.get(P) or {}).get('x') or P
        base, page = f'inte-{words(X, 3)}-{words(C, 2)}', {'kind': 'linkage', 'parent': B, 'x': X, 'y': C, 'type': 'Interest', 'direction': 'Supports'}
    elif cell == 'imp':
        base, page = f'imp-{words(C, 3)}-{words(P, 2)}', {'kind': 'importance', 'parent': B, 'x': C, 'y': P, 'rowkind': ROW_KIND.get((section, side), 'row')}
    elif cell == 'uniq':
        base, page = f'uniq-{words(C, 3)}-{words(other, 2)}', {'kind': 'uniqueness', 'parent': B, 'x': C, 'y': other}
    elif cell == 'equiv':
        base, page = f'equiv-{words(P, 3)}-{words(C, 2)}', {'kind': 'equivalence', 'parent': B, 'x': P, 'y': C}
    else:
        base, page = f'drives-{words(C, 3)}-{words(P, 2)}', {
            'kind': 'driver', 'parent': B, 'x': C, 'y': P, 'direction': 'Support' if side == 'agree' else 'Opposition'}
    key, n = fit_key(base), 1
    while key in tables.keys: n += 1; key = fit_key(base, n)
    tables.keys.add(key)
    return key, dict({'key': key}, **page)


def aim(sub, tables):
    """Where a post with a Kind of post lands, written back into its fields: the section and side the type files
    under, and the page, which is the one it was posted from, the row's own claim page, or the row's linkage,
    importance, uniqueness or equivalence page, opened here when the row has none yet. An empty factor page reads
    the constant a row with no page reads, so opening one moves no truth or belief score; ReasonRank and the
    sensitivity count, which count the pages a row reads, do move, which is why it is opened only for the post that
    argues on it. Returns notes for the pull request."""
    f = sub['fields']
    tag = (f.get('tag') or '').strip()
    if sub['form'] != 'contribution' or not tag: return []
    if tag not in V.BY_ID:
        raise IntakeError(f'{tag!r} is not a kind of post; the list is at {SITE}vocab.html')
    t = V.BY_ID[tag]
    target, section = t['target'], t['section']
    if not section:
        raise IntakeError(f'a {t["label"].lower()} is not listed on a page; {SITE}vocab.html#{tag} says where it goes')
    f['section'] = section
    if t['side'] in SIDES: f['side'] = t['side']
    if target == 'page': return []
    row, page = (f.get('row') or '').strip(), f['page']
    # a kind filed on a row's own claim page, posted from that claim's own page (its kind's questions offer them there),
    # is about the page itself
    if not row and target == 'claim': return []
    if not row: raise IntakeError(f'a {V.BY_ID[tag]["label"].lower()} is about one argument listed on the page; put that argument\'s key under "Argument listed on the page"')
    on = [e for e in tables.edges if e.get('page') == page and e.get('claim') == row]
    if not on: raise IntakeError(f'`{row}` is not listed on `{page}`')
    if target == 'claim':
        f['page'] = row
        return []
    col, kind = FACTOR[target]
    e = next((x for x in on if x.get('section') in ROW_TYPE or x.get('section') == 'similar'), on[0])
    if e.get(col) and tables.has(e[col]):
        f['page'] = e[col]
        return []
    # a form names no other row, so a uniqueness page opened from one compares the row with the page it sits on
    key, fp = factor_page(tables, target, e, other=page if target == 'uniq' else None)
    tables.add([fp], [])
    for x in on:
        if x.get('section') == e.get('section'): x[col] = key
    f['page'] = key
    if tag == 'link.needs':
        return [f'Opened the {kind} page `{key}` for the row `{row}` on `{page}`, to list what the row needs. If the claim filed there has '
                f'reasons against it already, the linkage reads lower from the day this is merged.']
    return [f'Opened the {kind} page `{key}` for the row `{row}` on `{page}`. It reads {"1.00" if kind in ("linkage", "uniqueness") else "its starting point"} '
            f'until {"a reason is filed" if kind == "linkage" else "something is argued"} on it, the same as before it existed.']


def check_contribution(f, tables):
    """The fields a contribution needs before any row is built; the message names what is wrong."""
    section, side, text, page = f['section'], f['side'], f['text'], f['page']
    if section not in SECTIONS: raise IntakeError(f'section must be one of {", ".join(SECTIONS)}, not {section!r}')
    if not text: raise IntakeError('the claim is empty')
    topic = tables.is_topic(page)
    if not topic and not tables.has(page): raise IntakeError(f'there is no page with the key {page!r}')
    if topic and section not in TOPIC_SECTIONS:
        raise IntakeError(f'{page!r} is a topic, and a topic cell is one of {", ".join(TOPIC_SECTIONS)}, not {section!r}')
    if not topic and section not in PAGE_SECTIONS:
        raise IntakeError(f'{section!r} is a cell of a topic page, and {page!r} is a page, not a topic')
    if not IT.holds(tables.kind(page), section):
        raise IntakeError(f'`{page}` is ' + IT.no_part(tables.kind(page), one_thing(section), section))
    if section not in NO_SIDE and side not in SIDES: raise IntakeError(f'side must be agree or disagree, not {side!r}')
    if section in CATEGORIES and f.get('category') not in CATEGORIES[section]:
        raise IntakeError(f'for {section} the category must be one of {", ".join(CATEGORIES[section])}, not {f.get("category")!r}')
    if section == 'rung' and not RUNG.match(f.get('category') or ''):
        raise IntakeError('for a rung the category is general, a branch letter like A, or a leaf like A.1')
    if section == 'definition' and not f.get('source'): raise IntakeError('a definition needs the term being defined, in the Source field')
    return topic


def topic_row(f, claim=None):
    """A cell of a topic page: an edges row with the topic key as its page, in the shape ise_tables.TOPIC_SECTIONS
    describes. `claim` is the key of a page already on the site when the cell is one; otherwise the words are the
    cell."""
    section, text, source = f['section'], f['text'], f.get('source', '')
    e = {'page': f['page'], 'section': section}
    if section not in NO_SIDE: e['side'] = f['side']
    if f.get('category') and section in ONLY_FOR[0][1]: e['category'] = f['category']
    if section == 'criteria': source = ', '.join(x for x in (f.get('reading', ''), source) if x)
    second = {'engagement': 'example', 'criteria': 'reading'}.get(section)
    if source: e['extra' if second else 'source'] = IT.fmt_extra({second: source}) if second else source
    if section == 'topic_values': e['extra'] = IT.fmt_extra({'advertised': text})
    elif claim: e['claim'] = claim
    else: e['text'] = text
    return e


def page_row(f, tables, claim=None):
    """A row of a page's table, in the shape the rows already in that section have, pointing at `claim` (a page
    key: the new page, or one already on the site) or carrying only words for the text-only sections. Nothing
    typed by the engine: no magnitude, no units, no linkage, importance or uniqueness page, no evidence type,
    no load-bearing flag. Those columns are the maintainer's, and the page reads them as the labelled constants
    until someone argues them."""
    section, side, text, source = f['section'], f['side'], f['text'], f.get('source', '')
    e = {'page': f['page'], 'section': section}
    if section not in NO_SIDE: e['side'] = {'agree': 'extreme', 'disagree': 'moderate'}[side] if section == 'similar' else side
    if claim: e['claim'] = claim
    if section == 'value': e['extra'] = IT.fmt_extra({k: v for k, v in (('value', text), ('why', source)) if v})
    elif section == 'definition': e['extra'] = IT.fmt_extra({'term': source, 'definition': text})
    elif section == 'dispute':
        e['text'] = 'Open question'
        e['extra'] = IT.fmt_extra({k: v for k, v in (('what', text), ('move', source)) if v})
    elif section == 'cba':
        if source: e['source'] = source
        e.update(estimate(f, tables)[0])
    elif section == 'prediction' and source: e['deadline'] = source
    elif section == 'criterion': e['extra'] = IT.fmt_extra({k: v for k, v in (('method', source), ('latest', f.get('reading', ''))) if v})
    elif section == 'shared_interest' and source: e['extra'] = IT.fmt_extra({'direction': source})
    elif section == 'compromise' and source: e['extra'] = IT.fmt_extra({'premise': source})
    elif section == 'motive': e['extra'] = IT.fmt_extra({k: v for k, v in (('advertised', text), ('actual', source)) if v})
    # everywhere else it is the source, as `Source:` is in a Reason Outline, though the site's own form asks for it in some tables alone
    elif source: e['source'] = source
    return e


def new_page(f, tables, key):
    """The page a new row points at: an interest for the interest sections, a work for the media table, and a
    claim for everything else, filed under the page it was added to (an interest under that page's belief)."""
    section, text, page = f['section'], f['text'], f['page']
    if section in INTEREST_SECTIONS: return {'key': key, 'kind': 'interest', 'text': text, 'parent': tables.root(page)}
    if section == 'media':
        row = {'key': key, 'kind': 'media', 'text': text, 'parent': page}
        if source_text(f): row['where_found'] = source_text(f)
        return row
    row = {'key': key, 'kind': 'claim', 'text': text, 'parent': page}
    if section == 'argument' and tables.topic_of(page): row['topic'] = tables.topic_of(page)
    return row


NOTES = {
    'evidence': 'The finding has no evidence type yet, so it starts at a coin flip until one is filled in.',
    'cba': 'No estimate was typed, so the row is unpriced until somebody states one with its units and range.',
    'component': 'Type, whether it is stated, and whether it is load-bearing are left for the maintainer to mark.',
    'dispute': 'The kind of dispute (Empirical, Definitional, Causal, Values) is left for the maintainer; it is filed as an open question.',
    'media': 'The kind of work (Book, Study, Report, Article, Film, Song, Poem) is left for the maintainer to type on the new page.',
    'similar': 'No equivalence page yet: until somebody argues how alike the two are, the entry has a link to post whether it is the same claim.',
    'upstream': 'Filed as a claim under this page; a broader belief that already has a page should point at that page instead.',
    'downstream': 'Filed as a claim under this page; a narrower belief that already has a page should point at that page instead.',
    'value': 'Neither side\'s ranking is filled in; both are typed by a person.',
    'motive': 'The advertised reason is the row; what the record suggests sits beside it as typed.',
}


def rows_for(sub, tables, matcher=None):
    """The rows a submission adds, in the shape the existing rows of that section have, and the notes the PR
    should carry. A contribution to a page adds one page and one row (the text-only sections add a row alone);
    a contribution to a topic cell adds one row with the topic as its page. A reason typed with a proposed belief that is a
    claim the site has (matcher) is listed by the page it has."""
    f, form = sub['fields'], sub['form']
    pages, edges, notes = [], [], []
    if form == 'contribution':
        section, text = f['section'], f['text']
        if check_contribution(f, tables):
            edges.append(stamp(topic_row(f), sub))
            notes.append('Typed as words in the cell; it becomes a page once a belief is filed for it.')
        elif section in TEXT_ONLY:
            edges.append(stamp(page_row(f, tables), sub))
        else:
            key = tables.new_key(text)
            pages.append(new_page(f, tables, key))
            edges.append(stamp(page_row(f, tables, key), sub))
        if section in NOTES and section != 'cba': notes.append(NOTES[section])
        notes += typed_notes(f, tables)
    elif form == 'belief':
        text = f['text']
        if not text: raise IntakeError('the belief is empty')
        key = tables.new_key(text)
        row = {'key': key, 'kind': 'belief', 'text': text}
        if f.get('why'): notes.append('Typed with it, in the submitter\'s words: ' + f['why'])
        topic = tables.topic_key(f['topic'])
        if topic: row['topic'] = topic
        elif f['topic']: notes.append(f'No topic matches {f["topic"]!r} by key or name, so the topic is left empty.')
        else: notes.append('No topic was given, so the topic is left empty.')
        notes.append('Strength and positivity are left empty; both are typed by a person, never scored.')
        notes.append('Who proposed the belief, and when, is one new line in content/proposals.csv: no row points at a new belief to carry it.')
        pages.append(row)
        listed = {_fold(text): 'It is the belief itself'}
        for side in SIDES:
            reason = f[side]
            if not reason: continue
            known = same_claim(reason, matcher.nearest(reason, kinds=('belief', 'claim'))) if matcher else None
            rk = known['key'] if known else None
            twice = listed.get(_fold(reason)) or listed.get(rk)
            if twice:
                notes.append(f'{LEFT_OUT}{boxes(f, (side,))[0]}. {twice}, and a page lists a claim once.')
                continue
            if known: notes.append(f'{ALREADY}the reason to {side} is the claim [{known["text"]}]({page_link(rk)}), so the belief lists that page and no second one is added.')
            else:
                rk = tables.new_key(reason)
                r = {'key': rk, 'kind': 'claim', 'text': reason, 'parent': key}
                if topic: r['topic'] = topic
                pages.append(r)
            listed[_fold(reason)] = listed[rk] = f'It is the reason to {side} as well'
            edges.append(stamp({'page': key, 'section': 'argument', 'side': side, 'claim': rk}, sub))
        if f['source']: notes.append('Source given: ' + f['source'])
    else:
        raise IntakeError('a vote adds no rows')
    if not (form == 'contribution' and edges and edges[0]['page'] not in tables.by_key): notes += wording_notes(pages, edges)
    return pages, edges, notes


WORDING = 'Wording: '
ALREADY = 'Already on the site: '

def wording_notes(pages, edges):
    """One note for each claim just typed that points outside itself (standalone.py). The post is still filed: the
    note says which words to replace, and the build's own check holds the pull request until they are."""
    typed = [p['text'] for p in pages if p.get('text')]
    typed += [e['text'] for e in edges if e.get('text') and not e.get('claim') and e.get('section') in TEXT_ONLY and e.get('section') not in ST.LABELS]
    out = []
    for text in typed:
        said = ST.why(text)
        if said: out.append(f'{WORDING}in "{text}", {said} The build does not pass until the sentence names it; edit the wording in this pull request.')
    return out


def same_claim(text, near):
    """The claim on the site that these words are, among the ones they read nearest to, or None: it reads alike and says the same,
    not a denial of it, not turned round, not with one word swapped ('expand' for 'reduce')."""
    hit = near[0] if near else None
    if not hit or hit['score'] < MERGE or reverses(text, hit['text']) or substitutes(text, hit['text']): return None
    return hit


def circle(tables, pages=(), edges=()):
    """Refuses entries that would make an argument rest on itself, which no score could then be worked out for."""
    loops = cycles_in_tables([*tables.pages, *pages], [*tables.edges, *edges])
    if not loops: return
    said = ' -> '.join(loops[0])
    if cycles_in_tables(tables.pages, tables.edges): raise StepFailed('the tables already make a circular argument: ' + said)
    raise IntakeError('adding these rows would make a circular argument: ' + said)


def listed_as(e):
    """What an entry is on its page, in plain words: a reason to agree, a cost, a weaker version."""
    section, side = e.get('section'), e.get('side') or ''
    own = {'argument': ('a reason to agree', 'a reason to disagree'), 'cba': ('a benefit', 'a cost')}.get(section)
    if section == 'similar': return 'a stronger version' if side == 'extreme' else 'a weaker version'
    if side not in SIDES: return one_thing(section)
    return own[side == 'disagree'] if own else f'{one_thing(section)} on the side {"for" if side == "agree" else "against"} it'


def place_existing(sub, tables, hit):
    """When what was typed is a claim already on the site: the row that would put that claim where the reader
    filed it, or None when it is already there, the form was a proposed belief, or the match is the wrong kind
    of page for the section (an interest is not a reason)."""
    if sub['form'] != 'contribution': return None
    f = sub['fields']; section, page = f['section'], f['page']
    topic = check_contribution(f, tables)
    want = 'interest' if section in INTEREST_SECTIONS else ('media' if section == 'media' else 'claim')
    have = 'claim' if hit['kind'] in ('belief', 'claim') else hit['kind']
    if want != have or hit['key'] == page: return None
    if tables.on_page(page, hit['key'], section if topic else None): return None
    return stamp(topic_row(f, claim=hit['key']) if topic else page_row(f, tables, claim=hit['key']), sub)


# ------------------------------------------------------------------------------------------- votes
def read_votes(path):
    if not os.path.exists(path): return []
    with open(path, newline='', encoding='utf-8') as fh:
        return [{c: (d.get(c) or '').strip() for c in VOTE_COLS} for d in csv.DictReader(fh) if d.get('key')]


def write_votes(path, rows):
    with open(path, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=VOTE_COLS, lineterminator='\n')
        w.writeheader()
        for r in sorted(rows, key=lambda r: (r['key'], r.get('on', ''), r['login'])): w.writerow({c: r.get(c, '') for c in VOTE_COLS})


def record_vote(rows, key, login, vote, issue, date, on=''):
    """One row per (key, on, login), latest wins: the new row replaces whatever that login said before about the
    same question. A vote on whether a claim is true and a vote on whether it bears on one page are different
    questions, so neither replaces the other."""
    kept = [r for r in rows if not (r['key'] == key and r['login'] == login and r.get('on', '') == on)]
    kept.append({'key': key, 'login': login, 'vote': vote, 'issue': str(issue), 'date': date, 'on': on})
    return kept


class Ballot:
    """What one version of an issue does to content/votes.csv. An edited issue is the post, so a vote an earlier version of it
    counted is taken back (`back`) unless this version casts it too (`keep`, as (key, on))."""

    def __init__(self, path, sub, keep=()):
        self.path, self.sub, self.keep = path, sub, set(keep)
        self.back = [(r['key'], r.get('on', '')) for r in read_votes(path) if self.gone(r)]

    def gone(self, r):
        return r.get('issue') == str(self.sub['number']) and r['login'] == self.sub['login'] and (r['key'], r.get('on', '')) not in self.keep

    def write(self, votes=()):
        rows = [r for r in read_votes(self.path) if not self.gone(r)]
        for v in votes: rows = record_vote(rows, v['key'], v['login'], v['vote'], v['issue'], v['date'], v.get('on', ''))
        write_votes(self.path, rows)

    def said(self):
        """The sentence that tells the sender so, or ''."""
        many = len(self.back) > 1
        return (f'Taken back: {len(self.back)} vote{"s" if many else ""} an earlier version of this issue counted, which this '
                f'version does not cast.') if self.back else ''


# ------------------------------------------------------------------------------------------- duplicates
class Matcher:
    """The real measure over exactly the claims the page sees. A submitted text is scored against every claim
    the way Similarity.between scores two pages, with the word and 4-gram weights built over the same list
    the page loads from claims_index.json (beliefs, claims and interests, drafts included). The site's own
    Similarity weights over a different list, and a weight that differs by a hair is enough to put a claim on
    opposite sides of FLAG here and on the page, so that the reader and the maintainer are shown different claims. A
    section matches only the kinds its rows point at (`kinds`), as the page does."""

    def __init__(self, content):
        import render_site
        self.c = render_site.Corpus(content, 'intake')
        self.claims = render_site.claims_index(self.c, content)['claims']
        self._w = [words(x['text']) for x in self.claims]
        g = [grams(x['text']) for x in self.claims]
        self.widf = idf(self._w)
        self.gidf = idf([list(d) for d in g])
        self._gv = [self.vector(d) for d in g]
        # where each 4-gram and each word is, so a text is scored only against the claims that could reach FLAG
        self._gpost, self._wpost = {}, {}
        for i, v in enumerate(self._gv):
            for t, x in v.items(): self._gpost.setdefault(t, []).append((i, x))
        for i, ws in enumerate(self._w):
            for t in set(ws): self._wpost.setdefault(t, []).append(i)
        self._gmax = {t: max(x for _, x in p) for t, p in self._gpost.items()}
        self._wsum = [sum(self.widf.get(t, 0.0) for t in set(ws)) for ws in self._w]

    def vector(self, g):
        v = {t: n * self.gidf.get(t, 0.0) for t, n in g.items()}
        norm = math.sqrt(sum(x * x for x in v.values()))
        return {t: x / norm for t, x in v.items() if x} if norm else {}

    # how much of a text's 4-gram weight is bounded rather than summed: under 0.9, so a claim that shares no word
    # with the text and none of its other 4-grams reads at most half of it, below FLAG
    BOUNDED = 0.6

    def nearest(self, text, k=5, kinds=None):
        """The claims a text reads at least FLAG alike to, best first: the score of each is computed exactly as
        before, for every claim an upper bound of its score cannot rule out. Scoring every claim in turn took a
        tenth of a second a line, so a long post took minutes. The 4-grams found in the most claims are bounded by
        their largest weight in any claim rather than summed, the rest are summed over the claims that hold them,
        and the word overlap is counted over the claims that share a word; a claim whose bound is under FLAG
        cannot reach it, and a claim neither count touches reads under half of BOUNDED."""
        w, gv = words(text), self.vector(grams(text))
        bounded, u = set(), 0.0
        for t in sorted(gv, key=lambda t: (-len(self._gpost.get(t, ())), t)):
            b = gv[t] * self._gmax.get(t, 0.0)
            if u + b > self.BOUNDED: break
            bounded.add(t); u += b
        part = {}
        for t, v in gv.items():
            if t in bounded: continue
            for i, x in self._gpost.get(t, ()): part[i] = part.get(i, 0.0) + v * x
        ws = set(w)
        wq, shared = sum(self.widf.get(t, 0.0) for t in ws), {}
        for t in ws:
            f = self.widf.get(t, 0.0)
            for i in self._wpost.get(t, ()): shared[i] = shared.get(i, 0.0) + f
        out = []
        for i in set(part) | set(shared):
            x = self.claims[i]
            if kinds and x['kind'] not in kinds: continue
            it = shared.get(i, 0.0)
            un = wq + self._wsum[i] - it
            if 0.5 * (it / un if un > 0 else 0.0) + 0.5 * (part.get(i, 0.0) + u) < FLAG - 1e-9: continue
            gc = sum(v * self._gv[i].get(t, 0.0) for t, v in gv.items())
            sc = 0.5 * wjaccard(w, self._w[i], self.widf) + 0.5 * gc
            if sc >= FLAG: out.append({'key': x['key'], 'kind': x['kind'], 'text': x['text'], 'score': sc, 'opposite': opposite(text, x['text'])})
        out.sort(key=lambda r: (-r['score'], r['key']))
        return out[:k]


# ------------------------------------------------------------------------------------------- the runner
def subprocess_runner(args, cwd=None):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr)


def dry_runner(args, cwd=None):
    print('would run: ' + ' '.join(_q(a) for a in args))
    return 0, ''


def _q(a):
    a = str(a)
    return a if re.match(r'^[\w./:=@#-]+$', a) else "'" + a.replace("'", "'\\''") + "'"


class Git:
    """The gh and git calls, each one line, so process() below reads as the flow and nothing else."""

    def __init__(self, run, root, repo=REPO, branch=DEFAULT_BRANCH):
        self.run, self.root, self.repo, self.base = run, root, repo, branch
        self.log = []
        # the commit the tables were read from, and whether a vote's push was rebased onto a newer default branch,
        # which brings that branch's rows into the working tree; the tables read before it would write them out again
        self.start, self.rebased = None, False

    def __call__(self, *args, ok=True):
        code, out = self.run(list(args), cwd=self.root)
        self.log.append((list(args), code, out))
        if ok and code != 0: raise StepFailed(f'{" ".join(args[:3])} failed:\n{out.strip()}')
        return code, out

    def identity(self):
        self('git', 'config', 'user.name', BOT[0]); self('git', 'config', 'user.email', BOT[1])

    def commit(self, paths, message):
        self('git', 'add', '--', *paths); self('git', 'commit', '-m', message)

    def commit_if_new(self, paths, message):
        """Commits what changed in these files; False where nothing did, which is no fault of anybody's."""
        self('git', 'add', '--', *paths)
        if self('git', 'commit', '-m', message, ok=False)[0] == 0: return True
        if self('git', 'diff', '--cached', '--quiet', ok=False)[0] != 0: raise StepFailed(f'what this run had to write to {self.base} could not be committed')
        return False

    def push_master(self, paths, message, reapply, tries=3):
        """Straight to the default branch, and again after a rebase when something else got there first, until
        it lands or the tries run out. Where that changed one of these files too, the vote is applied again on top of
        what is there, whether git could join the two or not: what a run writes is worked out from the whole file, and latest wins
        makes it the same answer. A form corrected on the day it was sent casts the very vote it cast before, and then there is
        nothing to push. A push made with the workflow's own
        token starts no push-triggered run, so the publish workflow is started by hand once the vote is in."""
        if self.start is None: self.start = self.version()
        if not self.commit_if_new(paths, message): return
        for n in range(tries):
            code, _ = self('git', 'push', 'origin', f'HEAD:{self.base}', ok=n == tries - 1)
            if code == 0: break
            self.rebased = True
            code, _ = self('git', 'pull', '--rebase', 'origin', self.base, ok=False)
            if code != 0: self('git', 'rebase', '--abort', ok=False)
            if code != 0 or self('git', 'diff', '--quiet', self.start, f'origin/{self.base}', '--', *paths, ok=False)[0] != 0:
                self('git', 'reset', '--hard', f'origin/{self.base}')
                reapply()
                if not self.commit_if_new(paths, message): break       # what landed is the very thing this run was about to write
        code, out = self('gh', 'workflow', 'run', 'pages.yml', '--ref', self.base, ok=False)
        if code != 0:
            print(f'::warning::The vote is on {self.base} but the publish workflow could not be started, so the site '
                  f'shows it after the next push. The intake workflow needs "actions: write" for this.\n{out.strip()}')

    def version(self):
        """The version of the tables this run read, by its name in the repository, or '' where there is none to name."""
        code, out = self('git', 'rev-parse', 'HEAD', ok=False)
        return out.strip() if code == 0 and re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', out.strip()) else ''

    def day(self, sent):
        """The day a Score read from these tables belongs to: the day the form was sent, or the day the tables were put there where
        that is later. A form sent just before midnight is read after it, and a run that failed can be started again days later."""
        code, out = self('git', 'log', '-1', '--format=%ct', ok=False)
        if code or not out.strip().isdigit(): return sent
        there = datetime.datetime.fromtimestamp(int(out), datetime.timezone.utc).date().isoformat()
        return max(sent, min(there, today()))           # nothing was put there after today: a later date is a wrong clock's

    def with_body(self, args, body, ok=True):
        """A gh call that takes a body: as an argument when it is short enough to be one, and from a file when not."""
        if len(body.encode('utf-8')) <= ARG_ROOM: return self(*args, '--body', body, ok=ok)
        d = tempfile.mkdtemp(prefix='intake-body-')
        try:
            path = os.path.join(d, 'body.md')
            with open(path, 'w', encoding='utf-8') as fh: fh.write(body)
            return self(*args, '--body-file', path, ok=ok)
        finally: shutil.rmtree(d, ignore_errors=True)

    def body(self, n):
        """What the form says now. A run that is started again is given the form as it was when that run first began."""
        return self('gh', 'api', f'repos/{{owner}}/{{repo}}/issues/{n}', '--jq', '.body')[1]

    def comment(self, n, body): self.with_body(('gh', 'issue', 'comment', str(n)), body)
    def label(self, n, name): self('gh', 'issue', 'edit', str(n), '--add-label', name, ok=False)
    def close(self, n, reason='completed'): self('gh', 'issue', 'close', str(n), '--reason', reason)

    def branch(self, n):
        """One branch per issue, rebuilt from the default branch on every run so an edited issue replaces
        what its first version added. When a vote this run pushed was rebased onto rows merged meanwhile, it starts
        at the commit the tables were read from instead: the tables written on the branch do not hold those rows,
        and the pull request would take them out. It then adds rows to what it was read from, as every pull request
        does that waits for review while others are merged."""
        self('git', 'checkout', '-B', f'contrib/issue-{n}', *([self.start] if self.rebased and self.start else []))

    def has_branch(self, n):
        code, _ = self('git', 'ls-remote', '--exit-code', '--heads', 'origin', f'contrib/issue-{n}', ok=False)
        return code == 0

    def close_pr(self, n, why):
        """The pull request an earlier version of this issue opened, closed with the reason, branch and all."""
        self('gh', 'pr', 'close', f'contrib/issue-{n}', '--comment', why, '--delete-branch', ok=False)

    def open_pr(self, n, title, body):
        """(url, existed): the pull request for this issue. When one is already open from an earlier version
        of the issue, its title and body are brought up to date instead of a second one being opened."""
        head = f'contrib/issue-{n}'
        self('git', 'push', '--force', 'origin', f'HEAD:refs/heads/{head}')
        code, out = self.with_body(('gh', 'pr', 'create', '--base', self.base, '--head', head, '--title', title), body, ok=False)
        listing = f'{self.repo}/pulls?q=head:{head}'
        # the address is the one line gh prints on stdout; what it says on stderr comes after it
        low = out.lower()
        if code == 0: return next((l for l in out.split() if l.startswith('http')), listing), False
        if 'already exists' in low:
            self.with_body(('gh', 'pr', 'edit', head, '--title', title), body, ok=False)
            return next((l for l in out.split() if l.startswith('http')), listing), True
        if 'not permitted' in low or 'not allowed' in low or 'permission' in low:
            print(f'::error::GitHub Actions is not allowed to open pull requests in this repository. Open Settings, '
                  f'Actions, General, Workflow permissions, tick "{PR_SETTING}", save, and re-run this workflow '
                  f'(or edit the issue). The branch {head} is pushed; the pull request is not open.')
            raise StepFailed(f'pull request refused by the repository setting "{PR_SETTING}"')
        raise StepFailed(f'gh pr create failed:\n{out.strip()}')


# ------------------------------------------------------------------------------------------- an outline
# GitHub refuses a comment or a pull request body past 65,536 characters; this leaves room for the lines around it
GITHUB_ROOM = 65536
REPLY_ROOM = 60000
ARG_ROOM = 100000   # bytes in one argument to gh; Linux refuses more than 131,072
_FENCE_OPEN = re.compile(r'^\s*```([\w+.-]*)\s*$')


def outline_text(value):
    """The outline as the sender typed it. The form renders its box as a code block, which comes off here; a fence
    the sender wrote themselves (```reasons or ```argdown) is the language's own and is left for the reader."""
    lines = (value or '').replace('\r\n', '\n').split('\n')
    m = _FENCE_OPEN.match(lines[0]) if lines else None
    if m and len(lines) > 1 and lines[-1].strip() == '```' and m.group(1).lower() not in ('reasons', 'argdown'):
        lines = lines[1:-1]
    return '\n'.join(lines)


def fenced(reply, room=None):
    """The reply as a ```reasons block: GitHub shows its indentation, and pasted back into the form it is a post. The
    fence is longer than any run of backticks a line of the reply starts with, so no line the sender typed can close
    it and let the rest be read as Markdown (an @name that notifies, a #12 that links). With room, the reply is cut
    (cut) so that it and both fences fit in room characters: a line of many backticks makes a fence as long, twice."""
    budget = room
    while True:
        body = reply if room is None else cut(reply, budget)
        runs = [len(m.group(1)) for m in re.finditer(r'^[ \t]*(`{3,})', body, re.M)]
        fence = '`' * max([3] + [r + 1 for r in runs])
        out = f'{fence}reasons\n' + body.rstrip('\n') + f'\n{fence}'
        if room is None or len(out) <= room or budget <= 0: return out
        budget -= len(out) - room


def cut(reply, room=REPLY_ROOM):
    """The reply, or as many of its first lines as fit, with a last note saying where it was cut."""
    if len(reply) <= room: return reply
    keep, used = [], 0
    for line in reply.split('\n'):
        if used + len(line) + 1 > room - 200: break
        keep.append(line); used += len(line) + 1
    return '\n'.join(keep + ['// the reply is cut here, because GitHub takes at most 65,536 characters; the lines '
                             'above it are complete, and the pull request carries every row'])


def _outline_title(sub, post, filed, tables):
    """The issue's title, or, when it is only the form's prefix, the page the outline starts on."""
    title = sub['title'].strip()
    if title and not title.endswith(':'): return title
    key = filed.keys.get(post.blocks[0].line_no) if post.blocks else None
    words = (tables.by_key.get(key) or {}).get('text') or next((t.get('name') for t in tables.topics if t.get('key') == key), '') or key or ''
    return f'Reason Outline: {words[:60]}' if words else 'Reason Outline'


# the markers in a commit message that make GitHub Actions skip the push and pull request runs
_SKIP_CI = re.compile(r'\[(\s*(?:skip ci|ci skip|no ci|skip actions|actions skip)\s*)\]', re.I)


def inert(text):
    """Typed words that land outside a code block, in a pull request, a commit message or a comment, with GitHub's
    references made plain: '#12' and '@name' are written with the full-width number sign and at sign, which read the
    same and neither link, notify anyone, nor let a closing word ('Fixes #12') close another issue on merge. 'GH-12'
    takes a non-breaking hyphen and an address on github.com a one-dot leader for its dot, since GitHub reads either
    as an issue too, and a '[skip ci]' marker (or [ci skip], [no ci], [skip actions], [actions skip]) takes
    full-width brackets, so a merged post's commit still runs the checks and the publish workflow."""
    t = re.sub(r'@(?=[A-Za-z0-9])', '\uff20', re.sub(r'#(?=\d)', '\uff03', str(text or '')))
    t = re.sub(r'\b(gh)-(?=\d)', '\\1\u2011', t, flags=re.I)
    t = re.sub(r'\bgithub\.com\b', lambda m: m.group().replace('.', '\u2024'), t, flags=re.I)
    return _SKIP_CI.sub('\uff3b\\1\uff3d', t)


def bound(lines, room):
    """As many of the lines as fit in room characters, and a last line saying how many more there were."""
    out, used = [], 0
    for i, line in enumerate(lines):
        if used + len(line) + 1 > room:
            out.append(f'- and {len(lines) - i} more, each marked at its line in the reply'); break
        out.append(line); used += len(line) + 1
    return out


def process_outline(sub, tables, git, matcher, content, workbook):
    """One outline in: read, filed against the tables (outline_file), and answered with the reply, which prints the
    post back with what became of each line. With a stop nothing is filed and the reply lists every stop. Otherwise
    the votes go to the default branch in one commit (a vote on a page the post adds goes with its rows), the rows to a
    pull request whose body is the reply, and the reply is commented on the issue: every new key, every match and every
    near match."""
    import outline_read as R, outline_file as F
    n, login, f = sub['number'], sub['login'], sub['fields']
    text = outline_text(f['text'])
    if not text.strip(): raise IntakeError('the outline is empty')
    post = R.read(text)
    filed = F.file(post, tables, matcher=matcher, login=login, date=sub['date'], issue=n)
    reply = F.reply(post, filed)
    def said(lead, closing=False):
        top = '\n'.join(lead + ['', 'What the site read, printed back (' + ('open a new issue to send it again' if closing else
                                                                         'edit this issue to send it again') + '):', ''])
        return top + '\n' + fenced(reply, min(REPLY_ROOM, GITHUB_ROOM - len(top) - 400))
    votes_path = os.path.join(content, 'votes.csv')
    # an edited issue is the post: a vote an earlier version of it counted that this version does not cast is taken
    # back, and a post that stops casts none (H)
    ballot = Ballot(votes_path, sub, () if filed.stops else {(v['key'], v.get('on', '')) for v in filed.votes})
    back, recorded, took = ballot.back, ballot.write, ballot.said()
    if filed.stops:
        earlier = git.has_branch(n)
        if earlier:
            git.close_pr(n, f'#{n} was edited and now has a line that stops it, so nothing from it is filed and this pull request '
                            f'is closed. Once every stop is fixed, a new one opens.')
        if back:
            git.identity()
            apply = lambda: recorded([])
            apply()
            git.push_master([votes_path], f'Take back {len(back)} vote{"s" if len(back) > 1 else ""} from #{n}, which was edited and now stops', apply)
        many = len(filed.stops) > 1
        lead = [f'Nothing was filed: the outline has {len(filed.stops)} stop{"s" if many else ""}, listed here with '
                f'{"their lines" if many else "its line"}. Edit this issue to fix {"each one" if many else "it"} and save; the outline '
                f'is read again, and nothing is filed until no line stops.']
        if earlier: lead.append('The pull request an earlier version of this issue opened is closed, so it cannot be merged by mistake.')
        if took: lead.append(took)
        lead += [''] + bound([f'- {inert(m.text)}' for m in filed.stops], 20000)
        git.comment(n, said(lead))
        return {'did': 'stops', 'stops': [m.text for m in filed.stops], 'reply': reply, 'filed': filed}
    rows, asks = bool(filed.pages or filed.edges or filed.changed), filed.requests + filed.corrections
    if rows and (loops := cycles_in_tables(tables.pages, tables.edges)):
        raise StepFailed('the tables already make a circular argument: ' + ' -> '.join(loops[0]))
    added = {p['key'] for p in filed.pages}
    now = [v for v in filed.votes if v['key'] not in added and (v.get('on') or '') not in added]
    later = [v for v in filed.votes if v not in now]
    git.identity()
    if now or back:
        apply = lambda: recorded(now)
        apply()
        many = len(now) > 1
        what = ' and '.join(([f'record {len(now)} vote{"s" if many else ""}'] if now else []) +
                            ([f'take back {len(back)} vote{"s" if len(back) > 1 else ""}'] if back else []))
        git.push_master([votes_path], f'{what[0].upper() + what[1:]} from #{n}, a Reason Outline by {login}', apply)
    url, existed, closed = None, False, False
    if rows:
        git.branch(n)
        tables.write()
        if later: recorded(later)
        proposed = record_proposals(content, filed.pages, sub)
        git('python3', os.path.join(HERE, 'sync_content.py'), '--to-workbook')
        git('python3', os.path.join(HERE, 'sync_content.py'), '--check')
        git('python3', os.path.join(HERE, 'integrity.py'), content)
        title = inert(_outline_title(sub, post, filed, tables))
        head = [f'From #{n}, a Reason Outline submitted by @{login}.', '']
        tail = []
        if now: tail += ['', f'Its {len(now)} vote{"s are" if len(now) > 1 else " is"} already recorded on {git.base}: a vote needs no '
                             f'review and never moves a score.']
        if later: tail += ['', f'{len(later)} vote{"s are" if len(later) > 1 else " is"} on pages this pull request adds, so '
                               f'{"they are" if len(later) > 1 else "it is"} in it, and count{"" if len(later) > 1 else "s"} once it is merged.']
        if proposed: tail += ['', 'Who proposed each new belief, and when, is in content/proposals.csv: no row points at a new belief to carry it.']
        if filed.requests: tail += ['', 'Requests, which add no row:'] + bound([f'- line {r["line"]}: {inert(r["text"])}' for r in filed.requests], 12000)
        if filed.corrections:
            tail += ['', 'Correction requests (nothing stored was changed):'] + bound([f'- line {r["line"]}: {inert(r["text"])}' for r in filed.corrections], 12000)
        if f.get('note'):
            note = f['note'] if len(f['note']) <= 6000 else f['note'][:6000] + ' [the note is cut here; the issue has all of it]'
            tail += ['', 'Note from the sender: ' + inert(note)]
        tail += ['', f'Closes #{n}']
        room = GITHUB_ROOM - len('\n'.join(head + tail)) - 400
        body = head + [fenced(reply, min(REPLY_ROOM, room))] + tail
        paths = [os.path.join(content, x) for x in ('pages.csv', 'edges.csv', 'topics.csv') if os.path.exists(os.path.join(content, x))] + [workbook]
        if later: paths.append(votes_path)
        if proposed: paths.append(proposed)
        git.commit(paths, f'{title}\n\nFrom #{n} by @{login}.')
        url, existed = git.open_pr(n, title, '\n'.join(body))
    elif git.has_branch(n):
        git.close_pr(n, f'#{n} was edited and now adds no rows, so this pull request is closed.')
        closed = True
    unread = len(filed.unread)
    lead = []
    if existed: lead.append(f'Updated: the pull request now carries the rows as you edited them: {url}.')
    elif url: lead.append(f'Thank you. A pull request now carries your rows: {url}. The maintainer merges it and the site rebuilds. Until '
                          f'then, edit this issue rather than opening a new one, because its new keys are not on the site yet.')
    if now:
        lead.append(f'Counted: {len(now)} vote{"s" if len(now) > 1 else ""}, from the Vote: lines and from typed words that '
                    f'are a claim already on the site. Latest vote per person counts. {NO_MOVE}')
    if later: lead.append(f'{len(later)} vote{"s" if len(later) > 1 else ""} on pages the pull request adds count{"" if len(later) > 1 else "s"} '
                          f'once it is merged.')
    if took: lead.append(took)
    if closed: lead.append('The pull request an earlier version of this issue opened is closed, because the outline now adds no rows.')
    # lines that were not read keep the issue open when nothing else came of the post, so the sender can fix them
    closing = not url and not asks and not (unread and not filed.votes)
    if unread:
        them = 'them' if unread > 1 else 'it'
        lead.append(f'{unread} line{"s" if unread > 1 else ""} of the outline {"were" if unread > 1 else "was"} not read, marked // not read '
                    f'in the reply. A line is read when it starts with Belief:, Page:, + or -, a label or a detail name. If '
                    f'{"they were" if unread > 1 else "it was"} meant as part of the outline, ' +
                    (f'open a new issue with {them} fixed.' if closing else f'edit this issue to fix {them}; the outline is read again.'))
    if asks and not url: lead.append('Nothing was added to the tables. The requests in the reply are left on this issue for the maintainer, '
                                     'so it stays open.')
    if not (url or filed.votes or asks or unread): lead.append('Nothing new: every line is already on the site, so nothing was added.')
    git.comment(n, said(lead, closing))
    if closing: git.close(n, 'completed' if filed.votes else 'not planned')
    did = 'pr' if url else ('vote' if filed.votes else ('request' if asks else 'nothing'))
    return {'did': did, 'url': url, 'pages': filed.pages, 'edges': filed.edges, 'votes': filed.votes, 'reply': reply, 'filed': filed}


# ------------------------------------------------------------------------------------------- the flow
def page_link(key, site=SITE): return f'{site}p/{key}.html'


# ------------------------------------------------------------------------------------------- play money
def process_stake(sub, tables, git, matcher, content):
    """A stake form in, and a row in content/stakes.csv out: play money put on a page, as shares in a claim, as a
    bet on a prediction or as a bet on which way a Score moves, or shares sold back (market.py). The price of a share
    is the page's truth score in the tables as they stand, so it is computed here and written beside the amount, and
    the Score a pool on a Score opens at is written the same way; nothing a scorer reads is touched. A stake that cannot
    be taken (no such page, a bet on something that is not a prediction, more than the account has left) is
    answered in a comment and the issue closed, because it is the sender's to correct and not a fault to fail on."""
    import market as MK, predictions as PR, recount as RC, render_site as RS
    f, n, login = sub['fields'], sub['number'], sub['login']
    key, kind = f['page'], f['kind'].strip().lower()
    side = STAKE_SIDE.get(f['side'].strip().lower())
    everything = kind == 'sell' and f['amount'].strip().lower() in ('all', 'everything')
    amount = None if everything else MK._num(f['amount'])
    if amount is not None: amount = round(amount, 2)
    name = f'[{(tables.by_key.get(key) or {}).get("text") or key}]({page_link(key)})'
    words, way, outcome = ('for', 'higher', 'happens') if side == 'agree' else ('against', 'lower', 'does not happen')

    def refuse(why, code, again=True):
        kept = 'Nothing was changed, so the stake this form recorded before still counts.' if earlier else 'Nothing was recorded.'
        git.comment(n, f'{why} {kept}' + (' Correct the form and submit it again.' if again else ''))
        git.close(n, 'not planned')
        return {'did': 'nothing', 'why': code}

    # A form that is edited and sent again replaces the stake it made, which is how a typo is put right, and only on the
    # day the stake was made. After that the stake stands: an edit would otherwise price shares again at a later day's
    # price, or take a bet back out of a pool once it was clear which way the pool was going.
    earlier = next((r for r in MK.read(content) if str(r.get('issue') or '') == str(n)), None)
    if earlier and earlier.get('date') != sub['date']:
        return refuse(f'This form already recorded a stake on {earlier.get("date") or "an earlier day"}. A stake can be corrected on the day '
                      f'it is made, and after that it stands. To stake again, use the link on the page, which opens a new form.',
                      'stake stands', again=False)
    # A form that says what is recorded of it already was read before, by a run that failed afterwards and has been started again,
    # maybe days later. Written down again, its stake would take that day's price, or open its pool at that day's Score.
    if earlier and (earlier['key'], earlier['kind'], earlier['side']) == (key, kind, side) and (
            today() > earlier['date'] if everything else amount is not None and abs(amount - earlier['amount']) <= MK.DUST):
        what = {'invest': f'play dollars {words} {name}, at {earlier["price"] or 0:.2f} a share', 'bet': f'play dollars that {name} {outcome}',
                'sell': f'play dollars of your shares {words} {name}, sold at {earlier["price"] or 0:.2f} a share',
                MK.ON_SCORE: f'play dollars that the Score of {name} will be {way} on {earlier["due"]} than the number its page gives for that day'}[kind]
        git.comment(n, f'Recorded on {earlier["date"]}, and it stands as it was recorded then: {earlier["amount"]:,.2f} {what}. {PLAY}')
        git.close(n)
        return {'did': 'nothing', 'why': 'already recorded'}

    # what the sender typed is read back short and as code, so a field stuffed with markup says nothing in the reply
    said = quoted
    if not tables.has(key): return refuse(f'There is no page with the key {said(key)}.', 'unknown page')
    if kind not in MK.KINDS: return refuse(f'Kind must be invest, sell, bet or score, not {said(f["kind"])}.', 'unknown kind')
    if side is None: return refuse(f'Side must be for or against, or higher or lower for a bet on a Score, not {said(f["side"])}.', 'unknown side')
    if not everything and (amount is None or amount < (0.01 if kind == 'sell' else MK.MIN_STAKE)):
        least = 'or the word all' if kind == 'sell' else f'at least {MK.MIN_STAKE:g}'
        return refuse(f'The amount must be a number of play dollars, {least}; {said(f["amount"])} is not.', 'bad amount')
    c = (matcher or Matcher(content)).c
    pid = c.tabs[key]
    settled = {}
    tracked = PR.tracker(c)
    for r in tracked['resolved']:
        if r['outcome'] in ('came true', 'did not'): settled[c.key[r['page']]] = 'agree' if r['outcome'] == 'came true' else 'disagree'
    if kind in MK.PRICED:
        if c.kind(pid) not in ('belief', 'claim'):
            return refuse(f'Shares can be bought in a belief or a claim, and {name} is neither.', 'not a claim')
    elif kind == MK.ON_SCORE:
        if c.kind(pid) not in ('belief', 'claim'):
            return refuse(f'A bet on a Score goes on a belief or a claim, and {name} is neither.', 'not a claim')
    else:
        predictions = {c.key[r['page']] for rows in tracked.values() for r in rows}
        if key not in predictions:
            return refuse(f'A bet goes on a dated prediction, and {name} is not listed as one on any belief. To take a position on it '
                          f'with no end date, invest in it instead.', 'not a prediction')
        if key in settled:
            return refuse(f'{name} has already been settled, so its pool is closed.', 'already settled')
    truth_of = lambda k: c.truth(c.tabs[k]) if k in c.tabs else None
    path = MK.path_of(content)
    def book_of(rows):
        marks, recounts = MK.read_marks(content), RC.read(content)
        return MK.Book(rows, truth_of, settled.get, lambda k, d: marks.get((k, d)),
                       lambda k, d, v: RC.left_out(recounts.get(RC.pool(k, d, v), ())))
    # what the account can still stake, not counting this issue's own earlier stake when the form was edited and sent again
    def before(): return [r for r in MK.read(content) if str(r.get('issue') or '') != str(n)]
    book = book_of(before())
    cash = book.cash(login)
    price = MK.price(c.truth(pid), side) if kind in MK.PRICED else None
    due = line = opened_at = version = opened = asks = None
    if kind == MK.ON_SCORE:
        # every bet placed on one page in one month is one pool: it settles on the last day of that month, and its question
        # is the Score the month began at, everything filed before the 1st, which the first bet records and later bets copy
        # A form counts by the day it was sent. A run that failed and was started again days later still takes it, into the pool of the month
        # it was sent in, whose question does not depend on the day it is read; once that month is over the pool is too.
        day = git.day(sub['date'])
        due = MK.due_of(sub['date']).isoformat()
        if not MK.takes_bets(sub['date']) or day > due:
            return refuse(f'Bets on a Score are taken from the 1st to the {MK.LAST_BET}th of a month, and this one was sent on {sub["date"]}. The next '
                          f'bets open on {MK.opens_next(day).isoformat()}, on whether the Score ends that month higher or lower than it begins it.',
                          'bets closed', again=False)
        pool = book.line(key, due)
        line, opened_at, opened, version = ((pool['line'], pool['opened_at'], pool['opened'], pool['commit']) if pool else
                                            (RS.opening_of(content, MK.first_of(sub['date']), key), len(c.rows[1]), day, git.version()))
        asks = pool['line_now'] if pool else line        # a change in how Scores are counted moves a pool's line with it
    if kind == 'sell':
        held = book.held(login, key, side)
        worth = held['shares'] * price
        if worth < 0.01:
            return refuse(f'This account holds no shares {words} {name}, so there is nothing to sell.', 'nothing held')
        if everything: amount = round(worth, 2)
        elif amount > worth + MK.DUST:
            return refuse(f'That is {amount:,.2f} play dollars and the shares this account holds {words} {name} are worth {worth:,.2f} '
                          f'at today\'s price. Type all to sell every one of them.', 'more than held')
        amount = min(amount, round(worth, 2)) or 0.01
        paid = held['cost'] * min(1.0, amount / worth)
    elif amount > cash + 1e-9:
        return refuse(f'That is {amount:,.2f} play dollars and this account has {cash:,.2f} left of the {MK.START:,.0f} it started with.', 'not enough left')

    def apply():
        rows = before(); first = MK.opened_by(rows).get((key, due)) if kind == MK.ON_SCORE else None
        # somebody else's bet can have opened the pool since this run read the tables, and then it is that pool this one joins
        at = (first['line'], first['rows'], first['commit'], first['opened']) if first else (line, opened_at, version, opened)
        MK.write(content, MK.record(rows, key, login, kind, side, amount, price, n, sub['date'], due, *at))
    apply()
    git.identity()
    left = cash + amount if kind == 'sell' else cash - amount
    if kind == 'sell':
        gain = amount - paid
        git.push_master([path], f'Record a stake from #{n}: {login} sells {amount:g} of {words} {key}', apply)
        git.comment(n, f'Sold: {amount:,.2f} play dollars of your shares {words} {name}, at {price:.2f} a share. They cost you {paid:,.2f}, '
                       f'so you {"made" if gain >= 0 else "lost"} {abs(gain):,.2f}. You have {left:,.2f} play dollars to stake. {SLIP} {PLAY}')
    elif kind == MK.ON_SCORE:
        git.push_master([path], f'Record a stake from #{n}: {login} bets {amount:g} that the Score of {key} ends {way} than {asks:+.2f} on {due}', apply)
        pool = book_of(MK.read(content)).line(key, due); asks = pool['line_now']         # as the ledger has it now that the bet is in it
        began = (f'{asks:+.2f} is where the Score began the month, as a change in how Scores are counted since then has moved it' if pool['left_out'] else
                 f'{asks:+.2f} is where the Score began the month')
        git.comment(n, f'Recorded: {amount:,.2f} play dollars that the Score of {name} will be {way} than {asks:+.2f} on {due}. '
                       f'{began}. The Score is written down once {due} is over, with each reason, finding or '
                       f'prediction counted a seventh for every day it has stood and in full from the seventh, and the whole pool then goes to the '
                       f'side that was right, in proportion to what each person put in. If the Score is exactly {asks:+.2f}, every stake is returned. '
                       f'You can win by arguing: add the reasons and findings for your side, and answer the other side\'s, on the page or beneath '
                       f'it: {page_link(key)}#take-part. You have {left:,.2f} play dollars left. {SLIP} It is play money and no score reads it.')
    elif kind == 'invest':
        git.push_master([path], f'Record a stake from #{n}: {login} invests {amount:g} {words} {key}', apply)
        git.comment(n, f'Recorded: {amount:,.2f} play dollars {words} {name}, at {price:.2f} a share, which buys {amount / price:,.2f} shares. '
                       f'They are worth more when the truth score moves your way. A better reason or a finding, on the page or beneath it, is what you can '
                       f'do about that: {page_link(key)}#take-part. A change in how truth scores are counted can move it too. You have {left:,.2f} play dollars left. {SLIP} {PLAY}')
    else:
        git.push_master([path], f'Record a stake from #{n}: {login} bets {amount:g} that {key} {outcome}', apply)
        git.comment(n, f'Recorded: {amount:,.2f} play dollars that {name} {outcome}. It settles once what is recorded on the '
                       f'prediction\'s page weighs {PR.SETTLED_AT:.2f} or more one way. '
                       f'The whole pool then goes to the side that was right, in proportion to what each person put in. You have {left:,.2f} play dollars left. {SLIP} {PLAY}')
    git.close(n)
    return {'did': 'stake', 'key': key, 'kind': kind, 'side': side, 'amount': amount, 'price': price}


def process_market(sub, tables, git, content):
    """A market on Kalshi or Polymarket linked to a page: one row of content/markets.csv, through a pull request, so
    somebody reads the market before the page shows it (exchanges.py). The address has to be on the exchange's own
    site, and what follows its path is dropped; nothing a scorer reads is touched. A link that cannot be taken (no
    such page, an address somewhere else, no title) is answered in a comment and the issue closed, because it is the
    sender's to correct and not a fault to fail on."""
    import exchanges as EX
    f, n, login = sub['fields'], sub['number'], sub['login']
    key, exchange = key_typed(f['page']), f['exchange'].strip().lower()
    said = quoted

    def withdraw():
        # an edited form is the request: the pull request its earlier version opened carries a link it no longer asks for
        if git.has_branch(n): git.close_pr(n, f'#{n} was edited and no longer asks for this link, so this pull request is closed.')

    def refuse(why, code, again=True):
        withdraw()
        git.comment(n, f'{why} Nothing was linked.' + (' Correct the form and submit it again.' if again else ''))
        git.close(n, 'not planned')
        return {'did': 'nothing', 'why': code}

    if not tables.has(key):
        return refuse(f'There is no page with the key {said(key)}. Check the address of the page.', 'unknown page')
    if tables.by_key[key].get('kind') not in ('belief', 'claim'):
        return refuse('A market is linked to a belief, a claim or a prediction, and that page is none of them.', 'not a claim')
    if exchange not in EX.EXCHANGES:
        return refuse('The exchange has to be Kalshi or Polymarket.', 'unknown exchange')
    address, title = EX.clean(f['address']), ' '.join(f['title'].split())
    why = EX.fault(exchange, address)
    if why:
        return refuse(f'That address cannot be linked: {why}. Paste the address of the market\'s own page on '
                      f'{EX.EXCHANGES[exchange]["hosts"][0]}.', 'bad address')
    if not title or len(title) > TITLE_ROOM:
        return refuse(f'Give the market\'s title as the exchange words it, in {TITLE_ROOM} characters or fewer.', 'no title')
    rows = EX.read(content)
    name, page = EX.EXCHANGES[exchange]['name'], tables.by_key[key].get('text') or key
    if any(r['page'] == key and r['address'] == address and r['title'] == title for r in rows):
        withdraw()
        git.comment(n, f'That market is already linked to [{page}]({page_link(key)}), so there is nothing to add.')
        git.close(n)
        return {'did': 'nothing', 'why': 'already linked'}
    git.identity()
    git.branch(n)
    EX.write(content, EX.record(rows, key, exchange, address, title, sub['date'], login, n))
    head = inert(f'Link a market on {name}: {page[:60]}')
    git.commit([EX.path(content)], f'{head}\n\nFrom #{n} by @{login}.')
    body = [f'From #{n}, submitted by @{login}.', '', f'Links a market on {name} to `{key}` ({page_link(key)}):', '',
            f'- Market title, as typed: {inert(title)}', f'- Address: {address}', '',
            'Before merging, open the address and check that the market exists and that its outcome, by its own rules, '
            'would settle what the page asks one way or the other. No score reads this table.', '', f'Closes #{n}']
    url, existed = git.open_pr(n, head, '\n'.join(body))
    git.comment(n, (f'Updated: the pull request now carries the link as you edited it: {url}.' if existed else
                    f'Thank you. A pull request now links that market on {name} to [{page}]({page_link(key)}): {url}. Once somebody has '
                    f'checked that the market\'s outcome would settle what the page asks and merged it, the page shows it under {name}. '
                    f'A market\'s price is the exchange\'s, and no score reads it.'))
    return {'did': 'pr', 'kind': 'market', 'key': key, 'exchange': exchange, 'address': address, 'title': title, 'url': url}


def process_elsewhere(sub, tables, git, content):
    """The same claim on another argument site linked to a page: one row of content/elsewhere.csv with how = same, through
    a pull request, so somebody reads the claim there before the page names it (elsewhere.py). The address has to be on
    that site's own hosts, and what follows its path is dropped; nothing a scorer reads is touched. What cannot be
    linked is answered in a comment and the issue closed, because it is the sender's to correct."""
    import elsewhere as EL
    f, n, login = sub['fields'], sub['number'], sub['login']
    key = key_typed(f['page'])
    said = quoted
    site = next((k for k, x in EL.SITES.items() if x['name'].lower() == f['site'].strip().lower()), None)

    def withdraw():
        # an edited form is the request: the pull request its earlier version opened carries a link it no longer asks for
        if git.has_branch(n): git.close_pr(n, f'#{n} was edited and no longer asks for this link, so this pull request is closed.')

    def refuse(why, code):
        withdraw()
        git.comment(n, f'{why} Nothing was linked. Correct the form and submit it again.')
        git.close(n, 'not planned')
        return {'did': 'nothing', 'why': code}

    if not tables.has(key):
        return refuse(f'There is no page with the key {said(key)}. Check the address of the page.', 'unknown page')
    if tables.by_key[key].get('kind') not in ('belief', 'claim'):
        return refuse('The same claim on another site is linked to a belief or a claim, and that page is neither.', 'not a claim')
    if not site:
        return refuse(f'The other site has to be one of {", ".join(sorted(x["name"] for x in EL.SITES.values()))}.', 'unknown site')
    name, address = EL.SITES[site]['name'], EL.clean(f['address'])
    why = EL.fault(site, address)
    if why:
        return refuse(f'That address cannot be linked: {why}. Paste the address of the claim\'s own page on {EL.SITES[site]["hosts"][0]}.', 'bad address')
    rows, page = EL.read(content), tables.by_key[key].get('text') or key
    if any(r['page'] == key and r['site'] == site and EL.same_claim(site, r['address'], address) for r in rows):
        withdraw()
        git.comment(n, f'[{page}]({page_link(key)}) already names that page on {name}, so there is nothing to add.')
        git.close(n)
        return {'did': 'nothing', 'why': 'already linked'}
    git.identity()
    git.branch(n)
    EL.write(content, EL.record(rows, key, site, address, 'same', sub['date'], login))
    head = inert(f'Link the same claim on {name}: {page[:60]}')
    git.commit([EL.path(content)], f'{head}\n\nFrom #{n} by @{login}.')
    body = [f'From #{n}, submitted by @{login}.', '', f'Says that a page on {name} makes the same claim as `{key}` ({page_link(key)}):', '',
            f'- The claim here: {inert(page)}', f'- Address there: {address}', '',
            'Before merging, open the address and check that somebody who agrees with one of the two sentences would have to agree with '
            'the other. A claim on the same subject that says more, or less, is a different claim. No score reads this table.', '', f'Closes #{n}']
    url, existed = git.open_pr(n, head, '\n'.join(body))
    git.comment(n, (f'Updated: the pull request now carries the link as you edited it: {url}.' if existed else
                    f'Thank you. A pull request now links that page on {name} to [{page}]({page_link(key)}): {url}. Once somebody has read '
                    f'the claim there and merged it, the page says it is also argued on {name}. Nothing on {name} is copied or scored.'))
    return {'did': 'pr', 'kind': 'elsewhere', 'key': key, 'site': site, 'address': address, 'url': url}


def key_typed(v):
    """A page's key from what was typed for it: the key itself, or the address of the page or topic on the site, whole or only
    its file, with or without a part after #, and with or without marks around it. Any other words are handed back as typed, and are
    then no page."""
    typed = (v or '').strip(); v = typed.strip('<>`"\'\u201c\u201d')
    m = re.fullmatch(r'(?:' + ADDRESS.PAGE + r'[pt]/([^/?#\s.]+)(?:\.(?:html|json|txt))?|(?:(?:\.\./)?[pt]/)?([^/?#\s.]+)\.html)(?:[?#]\S*)?', v)
    if m: return m.group(1) or m.group(2)
    return typed if re.search(r'\s', v) else v


def quoted(v, room=60):
    """What somebody typed for a page, as a reply shows it back: on one line, cut where it runs long, in a piece of code it cannot end."""
    return '`' + re.sub(r'[`\s]+', ' ', v)[:room] + '`'


def process_war(sub, tables, git, matcher, content):
    """A war form in, and a row in content/wars.csv out: a war of ideas over one belief or claim (wars.py), started at
    the Score the page has in the tables as they stand, which is computed here and written beside the day. Nothing a
    scorer reads is touched. It goes straight to the default branch, as a stake does, because nothing typed reaches a
    page: a war is a page, a day and an optional last day. A war that cannot be started (no such page, a page with no
    Score of this kind, a last day that is not a later day) is answered in a comment and the issue closed."""
    import market as MK, wars as WARS, render_site as RS
    f, n, login = sub['fields'], sub['number'], sub['login']
    key, typed_end = key_typed(f['page']), (f.get('ends') or '').strip()

    def refuse(why, code, again=True):
        git.comment(n, f'{why} No war was started.' + (' Correct the form and submit it again.' if again else ''))
        git.close(n, 'not planned')
        return {'did': 'nothing', 'why': code}

    def links(war):
        return (f'The war\'s page: {SITE}w/{war}.html. For a game or a program: {SITE}api/v1/wars/{war}.json, which '
                f'{SITE}api.html explains.')

    said = quoted
    rows = WARS.read(content)
    mine = next((r for r in rows if r['war'] == str(n)), None)
    if mine:
        # a war stands as it was started: an edit would move its starting line to a later day's Score
        git.comment(n, f'This form already started war of ideas {n} on {mine["started"]}, and a war stands as it was started. '
                       f'{links(n)} To start another, use the link on a page, which opens a new form.')
        git.close(n)
        return {'did': 'nothing', 'why': 'already started', 'war': str(n)}
    if not tables.has(key): return refuse(f'There is no page with the key {said(key)}.', 'unknown page')
    ends, day = None, git.day(sub['date'])
    if typed_end:
        ends = WARS._day(typed_end) if re.fullmatch(r'\d{4}-\d{2}-\d{2}', typed_end) else None
        if ends is None: return refuse(f'The last day must be a date written as YYYY-MM-DD, and {said(typed_end)} is not one.', 'bad end day')
        if ends.isoformat() <= day:
            return refuse(f'The last day must be after the day the war starts, and {ends.isoformat()} is not after {day}.', 'end day passed')
    c = matcher.c if matcher is not None else RS.Corpus(content, 'intake')
    pid = c.tabs[key]
    name = f'[{tables.by_key[key].get("text") or key}]({page_link(key)})'
    if c.kind(pid) not in ('belief', 'claim'):
        return refuse(f'A war of ideas is over a belief or a claim, and {name} is neither.', 'not a claim')
    twin = WARS.same(rows, key, day, ends)
    if twin:
        git.comment(n, f'A war of ideas over {name} with the same last day was already started today, so no second one was: it is war '
                       f'{twin["war"]}. {links(twin["war"])}')
        git.close(n)
        return {'did': 'nothing', 'why': 'already running', 'war': twin['war']}
    if login != 'anonymous' and WARS.started_by(rows, login, day) >= WARS.A_DAY:
        return refuse(f'This account has started {WARS.A_DAY} wars of ideas today, which is the most one account can start in a day.',
                      'too many', again=False)
    start, entries, version = MK.shown(RS.score_value(c, pid)), len(c.rows[1]), git.version()
    path = WARS.path(content)

    def apply():
        WARS.write(content, WARS.record([r for r in WARS.read(content) if r['war'] != str(n)], n, key, day, ends, start, entries, login, n, version))
    apply()
    git.identity()
    git.push_master([path], f'Start a war of ideas from #{n}: {login} over {key}, from a Score of {RS.sf(start)}', apply)
    until = (f'It runs to the end of {ends.isoformat()} and is then fixed at the Score the page had that day.' if ends
             else 'It has no last day.')
    git.comment(n, f'Started: war of ideas {n}, over {name}. Its Score today is {RS.sf(start)}, and that is the starting line. Both sides start '
                   f'with a Player strength of {WARS.BASE:,}. The side for it gains one point for every hundredth of a point the Score '
                   f'rises from there and loses one for every hundredth it falls; the side against it gets the opposite. A change in how Scores '
                   f'are counted is left out. {until} A '
                   f'strength moves only with what is filed on the page or on a page beneath it, such as a reason, a finding or a prediction added: '
                   f'{page_link(key)}#take-part. {links(n)} Both appear once the site has been rebuilt, usually within the hour. No '
                   f'score reads a war.')
    git.close(n)
    return {'did': 'war', 'war': str(n), 'key': key, 'start': start, 'ends': ends.isoformat() if ends else ''}


def process(event, content=CONTENT, run=subprocess_runner, matcher=None, root=ROOT, workbook=WORKBOOK, again=False):
    """One issue in, and out: a vote recorded, a duplicate turned into a vote, rows added and a pull request
    opened, or an outline filed (process_outline). Returns what was done, for the log and for the tests. `again` is a run that
    somebody has started again: it does nothing where the form has been corrected since, because it holds the form from before that."""
    issue = event.get('issue') or {}
    repo = (event.get('repository') or {}).get('html_url') or REPO
    branch = (event.get('repository') or {}).get('default_branch') or DEFAULT_BRANCH
    sub = submission(issue)
    git = Git(run, root, repo, branch)
    tables = Tables(content)
    votes_path = os.path.join(content, 'votes.csv')
    n, login = sub['number'], sub['login']
    if again and parse_body(git.body(n)) != parse_body(issue.get('body')):
        print(f'::notice::#{n} has been corrected since this run first began. The run of the correction reads it, and this one does nothing.')
        return {'did': 'nothing', 'why': 'corrected since'}

    def take_back():
        """The votes an earlier version of this issue counted, taken back where this version casts none; the sentence that says so."""
        ballot = Ballot(votes_path, sub)
        if ballot.back:
            ballot.write()
            git.identity()
            git.push_master([votes_path], f'Take back {len(ballot.back)} vote{"s" if len(ballot.back) > 1 else ""} from #{n}, which was edited', ballot.write)
        return ballot.said()

    def withdraw(now):
        """What an earlier version of this issue asked for goes when this version asks for nothing that can be filed: its pull
        request is closed, so it cannot be merged by mistake, and its votes are taken back. The sentences that say so."""
        earlier = git.has_branch(n)
        if earlier: git.close_pr(n, f'#{n} was edited and now {now}, so this pull request is closed.')
        return ''.join(f' {x}' for x in ('The pull request an earlier version of this issue opened is closed, so it cannot be merged by mistake.' if earlier else '', take_back()) if x)

    try:
        if sub['form'] == 'outline': return process_outline(sub, tables, git, matcher, content, workbook)
        if sub['form'] == 'stake': return process_stake(sub, tables, git, matcher, content)
        if sub['form'] == 'market': return process_market(sub, tables, git, content)
        if sub['form'] == 'war': return process_war(sub, tables, git, matcher, content)
        if sub['form'] == 'elsewhere': return process_elsewhere(sub, tables, git, content)
        return process_form(sub, tables, git, matcher, content, workbook, take_back, withdraw)
    except StepFailed: raise
    except IntakeError as e:
        raise IntakeError(f'{str(e).rstrip(".")}.{withdraw("cannot be filed as it stands")}')


def process_form(sub, tables, git, matcher, content, workbook, take_back, withdraw):
    """A contribution, a proposed belief or a vote: a vote recorded, a claim the site has counted as one, or entries added
    through a pull request. take_back and withdraw undo what an earlier version of the issue did (process)."""
    f, form, n, login = sub['fields'], sub['form'], sub['number'], sub['login']
    votes_path = os.path.join(content, 'votes.csv')

    def vote_for(key, vote, why, on=''):
        ballot = Ballot(votes_path, sub, [(key, on)])
        apply = lambda: ballot.write([dict(key=key, login=login, vote=vote, issue=n, date=sub['date'], on=on)])
        apply()
        git.identity()
        name = lambda k: f'[{tables.by_key[k].get("text") or k}]({page_link(k)})'
        why = ' '.join(x for x in (why, ballot.said(), NO_MOVE) if x)
        if on:
            git.push_master([votes_path], f'Record a vote from #{n}: {login} says {key} {"bears" if vote == "agree" else "does not bear"} on {on}', apply)
            git.comment(n, f'Counted: your vote that {name(key)} {"bears" if vote == "agree" else "does not bear"} on {name(on)}. '
                           f'This is a vote on the argument as an argument, not on whether its claim is true. {why}')
        else:
            git.push_master([votes_path], f'Record a vote from #{n}: {login} {vote}s with {key}', apply)
            git.comment(n, f'Counted: your vote that {name(key)} feels {"true" if vote == "agree" else "false"} to you. {why}')

    if form == 'vote':
        key, vote, on = f['page'], f['vote'], f.get('on', '')
        if vote not in SIDES: raise IntakeError(f'vote must be agree or disagree, not {vote!r}')
        for k in (key, on):
            if k and not tables.has(k):
                git.comment(n, f'There is no page with the key {quoted(k)}, so nothing was counted. Check the address of the page and open a new vote.{withdraw("names no page of the site")}')
                git.close(n, 'not planned')
                return {'did': 'nothing', 'why': 'unknown page'}
        if on and not tables.on_page(on, key):
            git.comment(n, f'`{key}` is not a row on `{on}`, so there is no argument there to vote on, and nothing was counted. '
                           f'To put it there, add it on that page with the form under the table it belongs in.{withdraw("names an argument that is not on the page")}')
            git.close(n, 'not planned')
            return {'did': 'nothing', 'why': 'not a row there'}
        said = f['why']
        why = 'Latest vote per person counts, so voting again replaces this one.'
        if said:
            # the reason is read back, not thrown away: quoted, with the form it would carry weight in
            where = (f'add it as a reason on the page it sits on, where it can carry weight: {page_link(on)}#take-part' if on else
                     f'add it as a reason to {vote} on the page, where it can carry weight: {page_link(key)}#add-argument-{vote}')
            why += (f'\n\nYou wrote: "{inert(said)}"\n\nA vote is a count; a reason is a claim that can be argued and scored. If that is a '
                    f'claim of its own, {where}')
        vote_for(key, vote, why, on)
        git.close(n)
        return {'did': 'vote', 'key': key, 'vote': vote, 'on': on}

    text, section = f['text'], f.get('section')
    if not re.search(r'\w', text): raise IntakeError('the submitted text has no words in it')
    typed = form == 'contribution'
    if typed and not (tables.has(f['page']) or tables.is_topic(f['page'])):
        git.comment(n, f'There is no page with the key {quoted(f["page"])}, so nothing was added. Check the address of the page and submit again.{withdraw("names no page of the site")}')
        git.close(n, 'not planned')
        return {'did': 'nothing', 'why': 'unknown page'}
    aimed = aim(sub, tables)
    section = f.get('section')
    matcher = matcher or Matcher(content)
    if section == 'media':
        # a work is known by its title, and one that reads like a claim is still a work
        near = [dict(p, score=1.0) for p in tables.pages if p.get('kind') == 'media' and _fold(p.get('text')) == _fold(text)][:1]
    else: near = matcher.nearest(text, kinds=(('interest',) if section in INTEREST_SECTIONS else ('belief', 'claim')) if typed else None)
    # what a part holds as words is no claim's page, and a stronger or weaker version of a claim is meant to read alike, so it is a claim
    # the site has only in the very same words
    if section == 'similar': hit = next((r for r in near if _fold(r['text']) == _fold(text)), None)
    else: hit = same_claim(text, near) if section not in CELLS_ONLY else None
    if hit and section == 'similar' and hit['key'] == f['page']:
        raise IntakeError('these are the words of the page itself, and a stronger or weaker version of it says more or less than it does')
    thing = {'media': 'work', 'interest': 'interest'}.get(hit['kind'], 'claim') if hit else 'entry'
    there = there_already(f, tables, hit['key'] if hit else None) if typed else []
    placed = place_existing(sub, tables, hit) if hit else None
    voted = hit is not None and section != 'similar'        # who lists a stronger or weaker version does not say that it is true
    if there or hit and not placed:
        new, rest, other = not_there_yet(f, tables, there) if there else [], left_out(f) if there else [], ''
        if there:
            e, side = there[0], cells_typed(f, tables, there[0].get('claim')).get('side') or ''
            if e.get('section') != section or (e.get('side') or '') != side:
                other = f' as {listed_as(e)}, and a page lists a claim once'
                if e.get('section') == section and section in ROW_TYPE: rest = ['To argue that it belongs on the other side, use the Respond link beside it on that page.', *rest]
        else:
            # a claim that stands there already takes nothing else from the form, so what else was typed is named, with where it goes
            more = boxes(f, [fid for fid in (*FIELDS[form].values(), 'why') if fid not in ('page', 'section', 'side', 'text', 'topic', 'tag', 'row')] + list(unused_row(f)))
            if more: rest = [f'{LEFT_OUT}{", ".join(more)}. What you typed can be added on the page of the {thing}: {page_link(hit["key"])}#take-part.']
            its = tables.topic_of(hit['key'])
            if f.get('topic') and tables.topic_key(f['topic']) != its:
                filed = f'It is filed under [{its}]({SITE}t/{its}.html)' if its else 'It is filed under no topic yet'
                rest.append(f'{LEFT_OUT}{boxes(f, ("topic",))[0]}. {filed}. To ask for another topic, reply here.')
        if sub['dropped']: rest.append(DROPPED + '.')
        if there: said = f'This is already listed on that page{other}, so {"it is counted as your vote to agree with it, and " if voted else ""}nothing was added.'
        else: said = f'This is already on the site, so it is counted as your vote to agree with it (you put it forward as true). Matched at {hit["score"]:.2f}.'
        # with something typed beside it that the entry does not hold, somebody has to read it: a post changes no entry
        if new: said += (f' What you typed beside it is not on the entry yet: {inert(", ".join(new))}. A post changes no entry already there, so this is left on '
                         f'this issue for the maintainer, and the issue stays open.')
        said += ''.join(f' {inert(x)}' for x in rest)
        if voted: vote_for(hit['key'], 'agree', said)
        else: git.comment(n, f'{said} {take_back()}'.strip())
        if git.has_branch(n):
            what = f'matches a{"n" * (thing[0] in "ie")} {thing} already on {"that page" if there else "the site"}'
            git.close_pr(n, f'#{n} was edited and now {what}{f", so it was counted as a vote for that {thing} and" if voted else ", so"} this pull request is closed.')
        open_still = bool(new or sub['dropped'])
        if not open_still:
            git.label(n, 'duplicate')
            git.close(n)
        return {'did': 'request' if open_still else 'duplicate', 'key': hit['key'] if hit else None, 'score': hit['score'] if hit else None, **({'asks': new} if new else {})}
    if placed:
        # on the site, but not on this page: the row the reader proposed is kept, pointing at the existing claim
        pages, edges = [], [placed]
        notes = [f'The {thing} already has a page, so no page is added; this row files it where the submitter put it.'] + typed_notes(f, tables)
    else: pages, edges, notes = rows_for(sub, tables, matcher)
    circle(tables, pages, edges)
    if voted:
        vote_for(hit['key'], 'agree', f'This is already on the site, so it is counted as your vote to agree with it (you put it forward as true). '
                                      f'Matched at {hit["score"]:.2f}.')
        git.label(n, 'duplicate')
    took = '' if voted else take_back()
    notes = aimed + [DROPPED + '.'] * sub['dropped'] + notes
    tables.add(pages, edges)
    git.identity()
    git.branch(n)
    tables.write()
    proposed = record_proposals(content, pages, sub)
    git('python3', os.path.join(HERE, 'sync_content.py'), '--to-workbook')
    git('python3', os.path.join(HERE, 'sync_content.py'), '--check')
    git('python3', os.path.join(HERE, 'integrity.py'), content)
    listing = '\n'.join(f'- `{p["key"]}` ({p["kind"]}): {inert(p["text"])}' for p in pages) or '- none'
    def row_line(e):
        where = f'- {e["page"]} / {e["section"]}' + (f' / {e["side"]}' if e.get('side') else '') + (f' / {e["category"]}' if e.get('category') else '')
        return where + (f' -> `{e["claim"]}`' if e.get('claim') else f': {inert(e.get("text") or e.get("extra"))}')
    body = [f'From #{n}, submitted by @{login}.', '', 'Pages added:', listing, '', 'Rows added:', '\n'.join(row_line(e) for e in edges) or '- none']
    notes = [inert(x) for x in notes]
    if notes: body += ['', 'Notes:'] + [f'- {x}' for x in notes]
    if near and hit is None:
        body += ['', 'Near matches already on the site (read wording, not meaning; decide whether this is one of them):']
        body += [f'- {r["score"]:.2f} [{r["text"]}]({page_link(r["key"])})' for r in near]
    body += ['', f'Closes #{n}']
    # a title that is only the form's prefix ("Reason to agree:") is what a submission with no script arrives with
    title = sub['title'].strip()
    if not title or title.endswith(':'): title = f'{THING.get(section, "belief").capitalize()}: {text[:60]}'
    # the title is the commit message's first line, and on merge the default branch's: no issue reference or CI marker
    title = inert(title)
    paths = [os.path.join(content, f) for f in ('pages.csv', 'edges.csv', 'topics.csv') if os.path.exists(os.path.join(content, f))] + [workbook]
    if proposed: paths.append(proposed)
    git.commit(paths, f'{title}\n\nFrom #{n} by @{login}.')
    url, existed = git.open_pr(n, title, '\n'.join(body))
    if existed:
        comment = [f'Updated: the pull request now carries the rows as you edited them: {url}.']
    elif hit is not None:
        comment = [f'That {thing} is already on the site, so {"your submission counts as a vote for it, and " if voted else ""}a pull request now files it as a row '
                   f'where you put it: {url}. The maintainer merges it and the site rebuilds.{f" {NO_MOVE}" if voted else ""}']
    else:
        comment = [f'Thank you. A pull request now carries your rows: {url}. The maintainer merges it and the site rebuilds.']
    if near and hit is None:
        comment.append('Some claims already on the site read alike; the pull request lists them so the maintainer can decide whether yours is one of them:')
        comment += [f'- {r["score"]:.2f} [{r["text"]}]({page_link(r["key"])})' for r in near]
    comment += [x for x in notes if x.startswith((WORDING, LEFT_OUT, ALREADY, DROPPED))] + [took] * bool(took)
    git.comment(n, '\n'.join(comment))
    return {'did': 'placed' if hit is not None else 'pr', 'key': hit['key'] if hit else None, 'pages': pages, 'edges': edges, 'near': near, 'url': url, 'notes': notes}


NOT_FILED = ('Nothing from this issue was filed: {why}. Edit the issue so it carries the form\'s fields '
             '(the page, the section, the side and the claim) and it is read again, or reply here and the '
             'maintainer files it by hand. Nothing typed here is lost.')


def tell_the_sender(event, error, run):
    """A post the intake cannot read used to fail with only a red workflow run, which the person who sent it
    never sees. Say why on the issue itself. An issue that did not come from a form is not ours to answer,
    and a comment that cannot be posted must not hide the error it was reporting."""
    issue = event.get('issue') or {}
    n = issue.get('number')
    if not n or NOT_OURS in str(error): return False
    repo = (event.get('repository') or {}).get('html_url') or REPO
    why = str(error).rstrip('.')
    if submission(issue)['dropped']: why += '. ' + DROPPED
    try:
        Git(run, ROOT, repo).comment(n, NOT_FILED.format(why=inert(why)))
    except Exception as e:  # noqa: BLE001
        print(f'::warning::could not comment on issue {n}: {e}')
        return False
    return True


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--event', required=True, help='the GitHub event payload (a JSON file)')
    ap.add_argument('--dry-run', action='store_true', help='print every gh and git command instead of running it')
    ap.add_argument('--content', default=CONTENT, help='the content folder (default: this repository\'s)')
    a = ap.parse_args(argv)
    with open(a.event, encoding='utf-8') as fh: event = json.load(fh)
    try:
        done = process(event, content=a.content, run=dry_runner if a.dry_run else subprocess_runner,
                       again=not a.dry_run and os.environ.get('GITHUB_RUN_ATTEMPT', '1') != '1')     # a dry run asks GitHub nothing
    except IntakeError as e:
        if NOT_OURS in str(e):
            print(e)
            return 0
        print(f'::error::{e}')
        tell_the_sender(event, e, dry_runner if a.dry_run else subprocess_runner)
        return 1
    print(json.dumps({k: v for k, v in done.items() if k in ('did', 'key', 'vote', 'on', 'score', 'url', 'why')}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
