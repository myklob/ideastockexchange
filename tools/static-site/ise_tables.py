"""The content of the workbook as two flat tables, and back again.

Why this exists: writing belief pages as nested Python literals means every fact costs punctuation, and adding a
page in the middle means renumbering. These two tables are the authoring surface instead. Every page is one row
in `pages`, every row of every table on every page is one row in `edges`, and pages refer to each other by a
short key rather than a tab number, so nothing has to be renumbered and nothing has to be formatted.

    pages   key kind text standalone topic parent x y type direction rowkind value measured_by where_found
            if_true if_false latest bridge bottom_line positivity strength form tab
    edges   page section side claim text source link imp uniq drives equiv who bearing pattern category
            magnitude deadline extra
    topics  key name parent definition scope

`topics` is the third table and the smallest: one row per topic page, which is the home a belief is filed
under. A belief names its topic in the `topic` column; every page beneath the belief inherits it. The table is
optional on both surfaces, so a workbook or a content folder without it still reads.

`proposals` (key login date issue) is not one of them: it records who proposed a belief, lives only in the content
folder, and scores nothing (see PROPOSAL_COLS).

`extra` carries the long tail as "name: value | name: value" so the sheet stays narrow: the component flags,
a motive's actual driver, a compromise's premise, a value ranking, a definition.

specs_to_tables() turns the Python spec dicts into these tables; tables_to_specs() turns them back. The two are
inverses, which build_from_entry.py checks on every run: load the tables, score them, and compare with the model.
"""
import re

# (page kind, section, side) -> where the row lives in a spec dict. A tuple means a nested key.
SECTIONS = {
    'argument': {'agree': ('args', 'agree'), 'disagree': ('args', 'disagree')},
    'impact': {'agree': ('iargs', 'agree'), 'disagree': ('iargs', 'disagree')},
    'evidence': {'agree': ('evid', 'for'), 'disagree': ('evid', 'against')},
    'prediction': {'agree': 'pred_true', 'disagree': 'pred_false'},
    'cba': {'agree': 'benefits', 'disagree': 'costs'},
    'short_term': {None: 'short'}, 'long_term': {None: 'long'},
    'component': {None: 'components'},
    'interest': {'agree': 'int_sup', 'disagree': 'int_opp'},
    'interest_listing': {None: 'interests'},
    'shared_interest': {None: 'shared'}, 'compromise': {None: 'compromise'},
    'motive': {'agree': 'motives_sup', 'disagree': 'motives_opp'},
    'obstacle': {'agree': 'obst_sup', 'disagree': 'obst_opp'},
    'alternative': {'agree': 'alt_sup', 'disagree': 'alt_opp'},
    'media': {'agree': 'media_for', 'disagree': 'media_against'},
    'law': {'agree': 'law_for', 'disagree': 'law_against'},
    'upstream': {'agree': 'up_for', 'disagree': 'up_against'},
    'downstream': {'agree': 'down_for', 'disagree': 'down_against'},
    'similar': {'extreme': 'similar_extreme', 'moderate': 'similar_moderate'},
    'person': {'agree': 'people_for', 'disagree': 'people_against'},
    'related': {'x': 'other_x', 'y': 'other_y'},
    'value': {None: 'values'}, 'definition': {None: 'definitions'},
    'dispute': {None: 'disputes'}, 'category': {None: 'catnet'},
    'criterion': {None: 'criteria'},
    'falsify': {'agree': 'falsify_for', 'disagree': 'falsify_against'},
}
# assumptions and biases sit under different keys on a belief page and on a specialized page
SPLIT = {'assumption': {'belief': {'agree': 'assume_accept', 'disagree': 'assume_reject'},
                        'other': {'agree': 'assume_hold', 'disagree': 'assume_fail'}},
         'bias': {'belief': {'agree': 'bias_sup', 'disagree': 'bias_opp'},
                  'other': {'agree': 'bias_up', 'disagree': 'bias_down'}}}
SPECIAL = ('linkage', 'importance', 'interest', 'uniqueness', 'equivalence', 'driver', 'media')
# The sections each kind of page shows. An entry filed in any other section of a page is on no page of the site, so
# neither a form nor a Reason Outline files one there (holds); an entry already in the tables is read as it stands.
# test_filled files an entry in every section of every kind of page and holds this list to what the pages show.
_ARGUED = ('argument', 'assumption', 'bias')
HOLDS = {**{k: _ARGUED for k in SPECIAL},
         **{k: tuple(s for s in (*SECTIONS, *SPLIT) if s not in ('impact', 'related', 'category')) for k in ('belief', 'claim')},
         'importance': _ARGUED + ('interest_listing',),
         'media': _ARGUED + ('criterion', 'evidence', 'impact', 'interest', 'prediction')}

def holds(kind, section):
    """Whether a page of this kind has a part that shows an entry of this section."""
    return section in HOLDS.get(kind, ())

def no_part(kind, thing, section):
    """What to tell somebody who files an entry on a kind of page that has no part for it: that, and where it goes."""
    if kind == 'subject':
        return (f'a topic nobody is for or against, so its page has no scale and no part for {thing}. It goes on the page of the belief '
                'it is about, or on a topic people take a side on.')
    page = 'the page of a work' if kind == 'media' else f'{"an" if kind[0] in "aei" else "a"} {kind} page'
    return f'{page}, which has no part for {thing}. ' + {
        'impact': 'It goes on the page of the work it is about.',
        'interest_listing': 'It goes on the page of the belief it is at stake in, or on an importance page.',
        'related': 'Where This Page Is Used lists those pages already, with nothing filed.',
        'category': 'The page reads its units from its costs and benefits.'}.get(
        section, 'It goes on the page of the belief or claim it is about, which can be one of the reasons listed there.')
# A topic's cells are rows too, in `edges` with `page` set to the topic's key. The section names are distinct
# from every page section so a row's home can be told from its section alone; `category` carries the band,
# rung or level the cell sits in; `side` is agree (for the topic) or disagree (against it) where a cell has a
# side; `claim` points at a page when the cell is one, and `text` is the cell when it is not.
TOPIC_SECTIONS = {
    'direction':    'category = -100, -50, 0, +50 or +100; side unused',
    'strength':     'category = Modest, Moderate, Strong or Total; side = agree (pro) or disagree (anti)',
    'rung':         'category = general, political or topic for the rungs above the branches, or a branch letter (A, B) for a subcategory with extra "branch: name", or A.1 for a specific leaf; side = agree or disagree',
    'stack':        'category = oppose, skeptical, mixed, supportive or support; extra = "worldview: ... | political: ... | causal: ... | specific: ... | action: ..."; or category = split with text = the one assumption the sides differ on',
    'topic_values': 'side = agree or disagree; extra = "advertised: a; b | critics: c; d"',
    'engagement':   'category = 1, 2, 3 or 4; side = agree or disagree; text = what it looks like; extra = "example: label"',
    'common':       'category = shared, conflict or compromise; text or claim',
    'criteria':     'text = criterion; claim = its page if one exists; extra = "reading: ... | validity: High | reliability: Med | linkage: High | importance: Med"',
    'topic_media':  'claim = the media page; extra = "medium: Book | tone: Academic | positivity: +60 | strength: 50 | insight: ..."',
    'related':      'category = parent, child, sibling or opposing; text = the topic name, or a topic key once that topic has a page (the first parent comes from the topics table, any further one is a parent row)',
}
# a topic people take a side on shows every cell; one nobody is for or against (no axis typed) has no scale to place any on
HOLDS.update(topic=tuple(TOPIC_SECTIONS), subject=('topic_media', 'related'))

def topic_kind(row):
    """Which of the two a topic is, for `holds`: 'topic' where its axis says what a position means, else 'subject'."""
    return 'topic' if (row.get('axis') or '').strip() else 'subject'

# what a person must accept to hold a position on a topic, from the most general to the most specific
STACK_STEPS = ('worldview', 'political', 'causal', 'specific', 'action')

def no_place(kind, section, col, paged=False, category=''):
    """Where a detail goes that no page shows on an entry like this one, or '' where its page shows it. A Reason Outline names the
    detail for the entries that do show it, so a post can give it to one that does not; it is then read, answered and not filed."""
    if (section, kind, col) == ('criterion', 'media', 'category'):
        return '' if str(category or '').strip().lower() in ('entertaining', 'most entertaining') else 'the one category of a yardstick is Entertaining, and any other yardstick goes by its own words'
    if col == 'category' and kind not in ('topic', 'subject') and section != 'cba':
        return 'a category is the unit of a cost or benefit, or where an entry stands on a topic page'
    if col == 'category' and section in ('criteria', 'topic_values', 'topic_media'):
        return 'a category is where an entry stands on the page, and this part has no places'
    if col == 'text' and paged and section != 'stack':
        return "an entry that has a page shows the page's own words"
    if (section, col) == ('argument', 'pattern') and kind in ('belief', 'claim'):
        return 'a flaw in a reason is posted from the Respond link beside it'
    if section == 'interest' and col in ('value', 'measured'):
        return {'value': 'what an interest appeals to is typed on its own page, as Appeals to:', 'measured': 'how an interest is measured is typed on its own page, as Measured by:'}[col]
    if section == 'interest' and col.startswith('prevalence') and kind == 'media':
        return 'how many people share an interest is shown where a belief lists it'
    if (section, col) == ('media', 'type'): return "what kind of work it is is typed on the work's own page, as Type:"
    if (section, col) == ('rung', 'branch') and not re.match(r'[A-Z](?:\.|$)', str(category or '')):
        return 'only a lettered branch has a name'
    if section == 'stack' and col in STACK_STEPS and category == 'split':
        return 'the core split is one sentence, and the steps from worldview to action belong to a position'
    if (section, col) == ('direction', 'argument') and paged:
        return "the belief has a page, which lists its reasons by their scores, so it is posted there as a reason"
    return ''

PAGE_COLS = ['key', 'tab', 'kind', 'text', 'standalone', 'topic', 'parent', 'x', 'y', 'type', 'direction', 'rowkind', 'value',
             'measured_by', 'where_found', 'etype', 'erq', 'erp', 'if_true', 'if_false', 'latest', 'bridge',
             'bottom_line', 'hook', 'question', 'ask', 'positivity', 'strength', 'form']
TOPIC_COLS = ['key', 'name', 'parent', 'definition', 'scope', 'axis', 'dewey']
# The fourth table: one row per group of people with a stake. A group is not a claim, so it is not a page: it
# gets no truth score and no place on the Scores list. Its cells are rows of `edges` whose page is the group's key
# and whose section is one of these, exactly as a topic's are, and the scorer never sees them (tables_to_specs skips
# them). What is scored is what a row points at: an interest has a page of its own, and the claim that it moves
# this group more than it moves other people is a claim page argued like any other. Any row but an interest or a gap can
# carry extra: misfit, the reason two page readers gave for finding it filed under the wrong heading; the row stays.
GROUP_SECTIONS = {
 'group_need':       'An interest the group is tied to. claim = the interest page. drives = the claim page that argues the tie. side = current or likely. category = the conflict it is most at stake in. text = for a likely interest, the scenario it depends on. extra: rung, prevalence, prevalence_source, compare, confirm, shared.',
 'group_story':      'An account of what went wrong or how the world works that the group widely tells. text = the story. source. extra: finding (what shows the group holds it), rejected_by.',
 'group_premise':    'A kind of argument that carries more weight with the group than with others. text. source. extra: finding, weighed_less_by.',
 'group_conclusion': 'A conclusion most of the group accepts and most of the comparison group does not (side = accepts), or the reverse (side = rejects). text; claim = the belief page when the site has one. source. extra: finding, reading, compare.',
 'group_record':     'Something the group did. text = what it did. source. extra: fits (keys of the interests that predict it), cuts (keys of the interests that predict the opposite).',
 'group_split':      'A division inside the group. text. source. extra: finding.',
 'group_gap':        'Something that was looked for and could not be sourced. text.',
}
GROUP_COLS = ['key', 'name', 'also', 'definition', 'compare', 'size', 'size_source', 'size_url', 'organised', 'speaks_for', 'record', 'heading']
GROUP_SIDES = ['current', 'likely', 'accepts', 'rejects']
EDGE_COLS = ['page', 'section', 'side', 'claim', 'text', 'source', 'link', 'imp', 'uniq', 'drives', 'equiv',
             'who', 'bearing', 'pattern', 'category', 'magnitude', 'mag_low', 'mag_high', 'deadline', 'extra']
# spec field <-> pages column, for the fields that live on a page rather than on a row
PAGE_FIELDS = [('etype', 'etype'), ('erq', 'erq'), ('erp', 'erp'), ('topic', 'topic'), ('supports', 'parent'), ('x', 'x'), ('y', 'y'), ('typ', 'type'),
               ('direction', 'direction'), ('rowkind', 'rowkind'), ('value', 'value'), ('measured', 'measured_by'),
               ('where', 'where_found'), ('if_true', 'if_true'), ('if_false', 'if_false'), ('latest', 'latest'),
               ('bridge', 'bridge'), ('bottom_line', 'bottom_line'), ('standalone', 'standalone'), ('positivity', 'positivity'),
               ('strength', 'strength'), ('form', 'form'), ('hook', 'hook'), ('question', 'question'), ('ask', 'ask')]
REFS = [('claim', 'id'), ('link', 'link'), ('imp', 'imp'), ('uniq', 'uniq'), ('drives', 'drives'),
        ('equiv', 'equiv'), ('who', 'who'), ('bearing', 'addresses')]
PLAIN = [('text', 'text'), ('source', 'source'), ('pattern', 'pattern'), ('category', 'category'),
         ('magnitude', 'magnitude'), ('mag_low', 'mag_low'), ('mag_high', 'mag_high'), ('deadline', 'deadline')]
# everything else a row can carry, by section, written into and read out of the `extra` column
EXTRA = {'evidence': ['blind'], 'component': ['type', 'stated', 'lb', 'assumes'], 'motive': ['advertised', 'actual', 'evidence'],
         'compromise': ['premise', 'difficult'], 'shared_interest': ['direction'],
         'value': ['value', 'srank', 'orank', 'why', 'shift'], 'definition': ['term', 'definition'],
         'dispute': ['what', 'move'], 'interest': ['value', 'measured', 'prevalence', 'prevalence_source'], 'media': ['type'],
         'criterion': ['method', 'validity', 'reliability', 'linkage', 'importance', 'strengthen', 'weaken', 'latest']}
# what any row can carry about where it came from, in the same cell: the address its source can be read at, the
# day that was checked, the login that added the row and the day it was added (intake writes all four)
PROVENANCE = ['url', 'checked', 'added_by', 'added']
# what kind of post a row is, by its id in vocab.py ("link.irrelevant", "fallacy.straw-man"); never scored
TAGS = ['tag']

# what is never inside an address: a space, an angle bracket, a double quote straight or curly, a code mark
NEVER_IN_ADDRESS = '\\s<>"\u201c\u201d\u201e\u00ab\u00bb`'
# how the name of a site ends when it is typed with neither https:// nor www. ("example.org"), so that a person (J.D.Vance), a place
# (St.Louis) and a file (slides.pptx) are words: the endings in common use, then each country's but al, md, py and sh (et.al, notes.md)
SITE_ENDINGS = set('com org net edu gov mil int info biz name pro mobi app dev io ai blog news site online tech xyz wiki law press report media live world today '
                   'cern google youtube realtor vision basketball museum foundation institute university academy science health network agency church charity ngo ong eco africa nyc '
                   'ac ad ae af ag am ao aq ar as at au aw ax az ba bb bd be bf bg bh bi bj bm bn bo br bs bt bw by bz ca cc cd cf cg ch ci ck cl cm cn co cr cu cv cw cx '
                   'cy cz de dj dk dm do dz ec ee eg er es et eu fi fj fk fm fo fr ga gd ge gf gg gh gi gl gm gn gp gq gr gs gt gu gw gy hk hm hn hr ht hu id ie il im in iq '
                   'ir is it je jm jo jp ke kg kh ki km kn kp kr kw ky kz la lb lc li lk lr ls lt lu lv ly ma mc me mg mh mk ml mm mn mo mp mq mr ms mt mu mv mw mx my mz na '
                   'nc ne nf ng ni nl no np nr nu nz om pa pe pf pg ph pk pl pm pn pr ps pt pw qa re ro rs ru rw sa sb sc sd se sg si sk sl sm sn so sr ss st sv sx sy sz tc '
                   'td tf tg th tj tk tl tm tn to tr tt tv tw tz ua ug uk us uy uz va vc ve vg vi vn vu wf ws ye yt za zm zw'.split())
_IN = f'[^{NEVER_IN_ADDRESS}]'
# an address goes on past a comma unless another begins there (one typed whole, a DOI or the name of a site) or a place in what it
# opens does (",page 4"), and ends where a link written as [words](address) turns from one to the other
_NEXT = r'https?://|www\.|(?:pages?|pp?|tables?|figures?|chapters?|sections?)\.? \d'
_ON = rf'(?![,;]{{1,3}}(?:{_NEXT}|(?:doi:)?10\.\d{{4,9}}/|(?:[a-z0-9-]+\.)+(?:{"|".join(sorted(SITE_ENDINGS))})(?![\w.-]))|\]\()'
# past its question mark a comma stands between two answers (q=amazon.com,ebay.com), and only one typed whole begins another
_ASKED = rf'(?![,;]{{1,3}}(?:{_NEXT})|\]\()'
# a DOI given out before 2000 can hold angle brackets: 10.1002/(SICI)1097-0258(19980815/30)17:15/16<1661::AID-SIM968>3.0.CO;2-2
_DOI = rf'10\.\d{{4,9}}/(?:{_ON}(?:{_IN}|<{_IN}+>(?={_IN})))+'
# the name of a site, which holds no comma, and what may follow it
_PLACE = rf'[\w-]+(?:\.[\w-]+)+(?::\d+)?(?:(?=[/?#])(?:{_ON}(?!\?){_IN})*(?:\?(?:{_ASKED}{_IN})*)?)?'
_WHOLE = rf'https?://(?:(?:dx\.)?doi\.org/{_DOI}|{_PLACE})'
WHOLE_ADDRESS = re.compile(_WHOLE, re.I)
_IN_WORDS = re.compile(rf'{_WHOLE}|(?<![\w.@/-])(?=www\.){_PLACE}', re.I)
_TYPED = re.compile(rf'(?:doi:)?{_DOI}|{_PLACE}|(?:{_ON}{_IN})+', re.I)
_SHORT = re.compile(rf'(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+([a-z]{{2,24}})(?::\d+)?([/?#]{_IN}*)?', re.I)
_EMPTY = re.compile(r'\(\s*\)|\[\s*\]|<\s*>|"\s{4,}"|\'\s{4,}\'|`\s{4,}`|(?<!\*)\*+\s{4,}\*+|(?<!_)_+\s{4,}_+|\u2018\s{4,}\u2019|[\u201c\u201e]\s{4,}[\u201c\u201d]|\u00ab\s{4,}\u00bb|(?<=\s{4})(?:[?:\u2026]|\.{3,})')
_FILE = {'pdf', 'html', 'htm', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'csv', 'txt', 'png', 'jpg', 'jpeg', 'gif', 'json', 'xml', 'php'}

def _trimmed(url, before='', said=False):
    """An address without what it was typed in: a list's comma, a closing quote, or a bracket that was opened before it. A full
    stop or an exclamation mark stays, because an address can end in one (Martin_Luther_King_Jr., Jeopardy!), but a DOI ends in
    no full stop, and in a sentence (`said`) either is the sentence's own. An apostrophe, a star or an underscore stays unless
    the same mark stands right before the address (the words `before` it)."""
    around = ''.join(q for q in "'*_" if q in re.search(r'[^\w\s]*_*$', before[-9:]).group())
    ends = '.!' if said else '.' if re.search(r'(?:^|[/:])10\.\d{4,9}/', url) else ''
    end, n = len(url), {c: url.count(c) for c in '()[]{}'}
    def off(k):
        nonlocal end
        for c in url[end - k:end]:
            if c in n: n[c] -= 1
        end -= k
    loose = lambda last: any(last == b and n[a] < n[b] for a, b in ('()', '[]', '{}'))
    while end:
        was, dots = end, 0
        while dots < end and url[end - 1 - dots] == '.': dots += 1
        if dots >= 3: off(dots)
        elif dots < 2 and url[max(0, end - 1 - dots):end - dots] in tuple(',;:?\u2019\u2026'): off(1 + dots)
        elif url[end - 1] in ends: off(1)
        if end and (url[end - 1] in around or end > 1 and url[end - 1] == '.' and url[end - 2] in around): off(1)
        if end and (loose(url[end - 1]) or end > 1 and url[end - 1] == '.' and loose(url[end - 2])): off(1)
        if end == was: break
    return url[:end]

def addresses_in(text):
    """Each web address among somebody's words, one typed whole or one that starts with www.: where it starts, and the address
    without the marks it stands in or the punctuation of the sentence around it."""
    return [(m.start(), _trimmed(m.group(), text[max(0, m.start() - 9):m.start()], said=True)) for m in _IN_WORDS.finditer(text)]

def web_addresses(typed):
    """What somebody typed where a web address goes, read as ([each address, whole], what else was typed there). An address
    is taken out of the brackets it stands in, and one typed without https:// is given it: one that starts with www., one
    with a path, a DOI, or a name that is all there is and ends as the names of sites do."""
    typed, found = ' '.join(str(typed or '').split()), []
    def whole(m):
        url = _trimmed(m.group(), typed[max(0, m.start() - 9):m.start()])
        found.append((m.start(), re.sub(r'^https?', lambda s: s.group().lower(), url, flags=re.I)))
        return ' ' * len(url) + m.group()[len(url):]
    rest = WHOLE_ADDRESS.sub(whole, typed)
    alone = rest.strip(' <>"\'()[]{}.,;*\u2018\u2019\u201c\u201d\u201e\u00ab\u00bb`')
    def short(m):
        word = m.group().lstrip("'\u2018*_([{.,;"); word = _trimmed(word, m.group()[:len(m.group()) - len(word)])
        if word == alone + '.': word = alone
        doi = re.fullmatch(rf'(?:doi:)?({_DOI})', word, re.I)
        # a comma can stand in a path and never in the name of a site, which ends in a letter
        if not doi: word = re.match(r'[^,;/?#]+(?=[,;])|.*', word).group()
        if not doi and not re.search(r'[/?#]', word): word = re.sub(r'\W+$', '', word)
        name = _SHORT.fullmatch(word); end = name.group(1).lower() if name else ''
        if doi: found.append((m.start(), 'https://doi.org/' + doi.group(1)))
        elif name and (word.lower().startswith('www.') or ((name.group(2) or '').startswith('/') and end not in _FILE) or (end in SITE_ENDINGS and (word == alone or name.group(2)))): found.append((m.start(), 'https://' + word))
        else: return m.group()
        return m.group().replace(word, ' ' * len(word), 1)
    beside = _TYPED.sub(short, rest)
    if found:
        # what an address was typed in, and the word that led to it, say nothing once it is a link. Only the place of one
        # taken out is four spaces wide, so a mark around anybody's words is left where it is
        for _ in range(3): beside = _EMPTY.sub(lambda m: ' ' * len(m.group()), beside)
        beside = re.sub(r'(?:^|(?<=[\s([]))(?:see|source|at|from|via|doi|url):?(?=\s{4})', ' ', beside, flags=re.I)
        # and of two marks with nothing left between them, one: "City survey, https://..., page 4"
        beside = re.sub(r'\(\s{4,}[,;:.]*\s*', '(', re.sub(r'[,;:](?=\s{4,}[,;:.)])|\.(?=\s{4,}\.)', ' ', beside))
        beside = re.sub(r'[\[\]]', '', beside)
        beside = re.sub(r'\s+(?=[,;.)])', '', ' '.join(beside.split())).strip(' ,;.')
        beside = re.sub(r'^\(([^()]*)\)$', r'\1', beside).strip(' ,;.')
        if re.fullmatch(r'(?:(?:see|source|at|from|via|link|doi|url|here|and|or|also)\b[\s:,;.]*)*', beside, re.I): beside = ''
        name = _SHORT.fullmatch(beside)
        if name and name.group(1).lower() in SITE_ENDINGS: found.append((len(typed), 'https://' + beside)); beside = ''
    else: beside = '' if re.fullmatch(r'(?:none|n/?a|no|unknown|not online|no (?:web )?(?:address|link|url|site))\.?', typed, re.I) else typed.strip(' ,;')
    return list(dict.fromkeys(url for _, url in sorted(found))), beside if re.search(r'\w', beside) else ''

def tidy_address(typed):
    """A typed web address as the tables keep it: each address whole, then what else was typed there."""
    found, beside = web_addresses(typed)
    return ' '.join(found + [beside] * bool(beside))
STOP = {'the', 'a', 'an', 'of', 'to', 'in', 'on', 'and', 'or', 'that', 'is', 'are', 'be', 'would', 'should',
        'for', 'from', 'it', 'they', 'their', 'not', 'by', 'with', 'as', 'at', 'this'}

def slug(text, n=4):
    words = [w for w in re.sub(r'[^a-z0-9 ]', ' ', (text or '').lower()).split() if w and w not in STOP]
    return '-'.join(words[:n]) or 'page'

def is_page(v): return isinstance(v, int) and not isinstance(v, bool) and v >= 1

def _free_ids(used):
    """Ids for pages that have not been given one. Unbounded: this was a range stopping at 10,000, which made a
    corpus of more than ten thousand pages fail with a bare StopIteration from inside a dict comprehension."""
    import itertools
    return (i for i in itertools.count(1) if i not in used)

def _section_key(kind, section, side):
    if section in SPLIT:
        return SPLIT[section]['belief' if kind in ('belief', 'claim') else 'other'][side]
    return SECTIONS[section][side]

# ------------------------------------------------------------------ specs -> tables
def specs_to_tables(specs, beliefs=None):
    beliefs = beliefs or {1}
    kind_of = {pid: (sp.get('kind') or ('belief' if pid in beliefs else 'claim')) for pid, sp in specs.items()}
    # one readable key per page: from its own text, or from the pages a formula-built page connects
    keys, seen = {}, {}
    def claim_text(pid):
        sp = specs[pid]
        return sp.get('claim') if kind_of[pid] in ('interest', 'media') else sp.get('belief')
    for pid in sorted(specs):
        k = kind_of[pid]
        if claim_text(pid): base = slug(claim_text(pid))
        else:
            sp = specs[pid]
            x, y = sp.get('x'), sp.get('y') or sp.get('z')
            tag = {'linkage': (sp.get('typ') or 'link').lower()[:4], 'importance': 'imp', 'uniqueness': 'uniq',
                   'equivalence': 'equiv', 'driver': 'drives'}.get(k, k[:4])
            base = f"{tag}-{slug(claim_text(x), 3) if is_page(x) and claim_text(x) else x}-{slug(claim_text(y), 2) if is_page(y) and claim_text(y) else y}"
        seen[base] = seen.get(base, 0) + 1
        keys[pid] = base if seen[base] == 1 else f'{base}-{seen[base]}'
    K = lambda v: keys[v] if is_page(v) else None

    pages, edges = [], []
    for pid in sorted(specs):
        sp = specs[pid]; kind = kind_of[pid]
        row = {'key': keys[pid], 'tab': pid, 'kind': kind, 'text': claim_text(pid)}
        for field, col in PAGE_FIELDS:
            if col is None: continue
            v = sp.get(field) if field != 'z' else None
            if field in ('x', 'y') and v is None: v = sp.get('z') if field == 'y' else None
            if v in (None, '', []): continue
            row[col] = K(v) if col in ('parent', 'x', 'y') else v
        pages.append(row)
        for section, sides in list(SECTIONS.items()) + [(s, SPLIT[s]['belief' if kind in ('belief', 'claim') else 'other']) for s in SPLIT]:
            for side in sides:
                key = _section_key(kind, section, side)
                items = sp.get(key[0], {}).get(key[1], []) if isinstance(key, tuple) else sp.get(key)
                if not items: continue
                if section == 'dispute':
                    for d in items:
                        edges.append({'page': keys[pid], 'section': section, 'side': None, 'text': d.get('kind'), 'source': d.get('source'),
                                      'extra': fmt_extra({k2: v2 for k2, v2 in d.items() if v2 and k2 not in ('kind', 'source')})})
                    continue
                if section == 'category':
                    for t in items:
                        if t: edges.append({'page': keys[pid], 'section': section, 'side': None, 'text': t})
                    continue
                for d in items:
                    if not isinstance(d, dict): continue
                    e = {'page': keys[pid], 'section': section, 'side': side}
                    for col, field in REFS:
                        v = d.get(field)
                        if is_page(v): e[col] = keys[v]
                    for col, field in PLAIN:
                        v = d.get(field)
                        if v in (None, ''): continue
                        if col == 'text' and e.get('claim'):
                            # the row's own page carries the claim; anything the row adds on top of it (a citation,
                            # a producer and year) is a source, which is a separate field rather than part of the claim
                            page_text = claim_text(d.get('id')) or ''
                            rest = str(v)[len(page_text):].strip() if str(v).startswith(page_text) else None
                            if rest: e['source'] = rest
                            elif rest is None and str(v).strip() != page_text.strip(): e['text'] = v
                            continue
                        e[col] = v
                    ex = {f: d[f] for f in EXTRA.get(section, []) if d.get(f) not in (None, '')}
                    if section == 'interest' and is_page(d.get('id')): ex = {f: v for f, v in ex.items() if f not in ('value', 'measured')}
                    ex.update({f: d[f] for f in PROVENANCE + TAGS if d.get(f) not in (None, '')})
                    if ex: e['extra'] = fmt_extra(ex)
                    if any(e.get(c) not in (None, '') for c in EDGE_COLS[3:]): edges.append(e)
    return pages, edges

def fmt_extra(d):
    # a bar is what parts one detail from the next, so one inside a detail is kept as a slash
    return ' | '.join(f'{k}: {str(v).replace("|", "/")}' for k, v in d.items())
def parse_extra(s):
    out = {}
    for part in str(s or '').split('|'):
        if ':' in part:
            k, v = part.split(':', 1); out[k.strip()] = v.strip()
    return out

# ------------------------------------------------------------------ tables -> specs
# the cells of a topic page that stand in one of two columns, for the topic or against it
TOPIC_SIDED = ('strength', 'rung', 'topic_values', 'engagement')

def topic_rows(edges, topic_keys):
    """The rows that belong to topic pages, keyed by topic, in sheet order. One with no side where the page has a column
    for each would be on neither, so it stops the read, as a page's entry with no side does."""
    out = {k: [] for k in topic_keys}
    for n, e in enumerate(edges, 2):
        if e.get('page') not in out or e.get('section') not in TOPIC_SECTIONS: continue
        if e['section'] in TOPIC_SIDED and e.get('side') not in ('agree', 'disagree'):
            raise ValueError(f'edges, line {n}: the {e["section"]} cell on topic {e["page"]!r} has no side, and it stands for the topic (agree) or against it (disagree)')
        out[e['page']].append(e)
    return out


def group_rows(edges, group_keys):
    """The rows that belong to group pages, keyed by group, in sheet order."""
    out = {k: [] for k in group_keys}
    for e in edges:
        if e.get('page') in out and e.get('section') in GROUP_SECTIONS: out[e['page']].append(e)
    return out


def tables_to_specs(pages, edges):
    """Rebuild the spec dicts the workbook builder consumes. Tab numbers come from the `tab` column when it is
    filled and are assigned in row order otherwise, so an author only ever types keys.

    A row in a topic section whose page is not a page is a topic row (see TOPIC_SECTIONS) and is left for
    topic_rows(); a row in a group section is a group row (GROUP_SECTIONS), left for group_rows(). Any other row
    naming an unknown page is still an error, because that is a typo."""
    used = {int(p['tab']) for p in pages if str(p.get('tab') or '').strip().isdigit()}
    nxt = _free_ids(used)
    tabs = {}
    for p in pages:
        t = str(p.get('tab') or '').strip()
        tabs[p['key']] = int(t) if t.isdigit() else next(nxt)
    T = lambda k: tabs.get(k) if k else None
    specs, beliefs = {}, set()
    for p in pages:
        pid = tabs[p['key']]; kind = p['kind']
        sp = {'topic': p.get('topic'), 'used_in': []}
        if kind in ('belief', 'claim'):
            sp['belief'] = p.get('text')
            if kind == 'belief': beliefs.add(pid)
        else:
            sp['kind'] = kind
            if kind in ('interest', 'media'): sp['claim'] = p.get('text')
        for field, col in PAGE_FIELDS:
            if col is None: continue
            v = p.get(col)
            if v in (None, ''): continue
            if col in ('erq', 'erp'):
                try: v = float(v)
                except (TypeError, ValueError): pass
                else: v = int(v) if v == int(v) else v
            sp[field] = T(v) if col in ('parent', 'x', 'y') else v
        if kind == 'uniqueness' and 'y' in sp: sp['z'] = sp.pop('y')
        sp.setdefault('args', {'agree': [], 'disagree': []})
        sp.setdefault('evid', {'for': [], 'against': []})
        sp.setdefault('pred_true', []); sp.setdefault('pred_false', [])
        if sp.get('supports'): sp['used_in'] = [{'tab': sp['supports'], 'side': 'Agree'}]
        specs[pid] = sp
    for e in edges:
        if e['page'] not in tabs and (e.get('section') in TOPIC_SECTIONS or e.get('section') in GROUP_SECTIONS): continue
        pid = tabs[e['page']]; sp = specs[pid]; kind = sp.get('kind') or ('belief' if pid in beliefs else 'claim')
        section, side = e['section'], (e.get('side') or None)
        if section == 'dispute':
            # a list and not a dict by kind: two factual disputes on one page are two points, and a dict kept the second
            sp.setdefault('disputes', []).append({'kind': e.get('text') or '', **parse_extra(e.get('extra')), **({'source': e['source']} if e.get('source') else {})})
            continue
        if section == 'category':
            sp.setdefault('catnet', []).append(e['text']); continue
        key = _section_key(kind, section, side)
        d = {}
        for col, field in REFS:
            if e.get(col): d[field] = T(e[col])
        for col, field in PLAIN:
            if e.get(col) not in (None, ''): d[field] = e[col]
        d.update(parse_extra(e.get('extra')))
        for f in ('magnitude', 'mag_low', 'mag_high'):
            if f in d:
                try: d[f] = float(d[f])
                except (TypeError, ValueError): pass
        for f in ('srank', 'orank'):
            if f in d:
                try: d[f] = int(d[f])
                except (TypeError, ValueError): pass
        if isinstance(key, tuple): sp.setdefault(key[0], {}).setdefault(key[1], []).append(d)
        else: sp.setdefault(key, []).append(d)
    return specs, beliefs


# ------------------------------------------------------------------ the data-entry workbook
# Two sheets of rows and nothing else: no merged cells, no formulas, no styling to maintain. This is where content
# is typed or pasted; the formatted workbook, the SQL, the JSON and the XML are all generated from it.
HELP = {
 'key': 'Short name for this page. Other rows point at it by this name, so tab numbers never have to be typed.',
 'tab': 'Tab number in the built workbook. Leave blank and one is assigned.',
 'kind': 'belief, claim, linkage, importance, interest, uniqueness, equivalence, driver or media.',
 'text': 'The claim as a complete sentence that stands on its own. It names what it is about and never says "these rules", "it" or "the belief" for something only the page it sits under names, because a claim is read on its own page and can be a row on several. Blank for the kinds whose question is written by formula.',
 'standalone': 'A longer wording of the same claim for the heading of its own page, when the whole context will not fit a table row. Held to the same rule as text. Usually blank, because text already stands alone.',
 'parent': 'The page this one is used on.',
 'x': 'For a formula-built page: the row it is about.', 'y': 'For a formula-built page: the page that row is under.',
 'type': 'linkage: Argument, Evidence, Prediction, Interest or Media. media: Book, Study, Article, Report, Film, Song, Poem, Scripture, Image, Website, Podcast, Video.',
 'direction': 'linkage: Supports or Weakens. driver: Support or Opposition.',
 'rowkind': 'importance: what kind of row this page scores.',
 'value': 'interest: the value it appeals to.', 'measured_by': 'interest: what a reading of it looks like.',
 'where_found': 'media: where to find the work.',
 'etype': 'What this claim rests on, if it is an observed finding: statistics, record, rct, meta, observational, '
          'historical, expert_data, expert_claim, anecdote, logic, analogy, norm, intuition, news, survey, '
          'eyewitness, visual, artifact. Blank means nothing observed, and the claim starts at a coin flip. '
          'Classify what the sentence asserts, not the instrument: "58 percent told a pollster X" is statistics; '
          '"Americans believe X" is survey.',
 'erq': 'Independent replications of this finding. Blank counts as one, the finding itself.',
 'erp': 'Percent of those replications that agreed. Blank counts as 100. At 50 the claim starts at a coin flip '
        'whatever its source type, because a contested literature has established nothing.', 'if_true': 'interest: what the measure shows if the belief is true.',
 'if_false': 'interest: what it shows if the belief is false.', 'latest': 'interest: the latest reading, with source.',
 'bridge': 'The one-sentence answer in the check table.', 'bottom_line': 'Retired: left empty. No page carries a sentence written for it.',
 'positivity': 'belief: -100 to +100 on the topic page.', 'form': 'belief: the logical form of the claim.',
 'hook': 'Retired: left empty.', 'question': 'Retired: left empty.', 'ask': 'Retired: left empty.',
 'topic': 'belief: the key of the topic page this belief is filed under (a row in the topics sheet). Pages beneath the belief inherit it.',
 'strength': 'belief: how absolute the claim is, as a label. Modest (hedged), Moderate (definite but bounded), Strong (near-universal) or Total (no exceptions). Typed, never scored: it places the belief on the topic page and nothing reads it as a number.',
 'name': 'topic: the name a reader sees. A noun phrase, not a claim: "Public office and private gain", not "Public office should not be usable for private gain".',
 'definition': 'topic: one sentence naming what the topic covers, written so a reader can tell whether a given belief belongs here. group: retired, left empty.',
 'scope': 'topic: what sits inside this page and what belongs to a neighbouring topic with its own page.',
 'axis': 'topic: what a positive position means on this topic and what a negative one means, so a reader can place a belief on Continuum 1 without guessing. Blank means the site says only Oppose and Support.',
 'also': 'group: the other names people use for the group, separated by semicolons.',
 'compare': 'group: who the group is compared with when an interest is called distinctive ("U.S. adults").',
 'size': 'group: how many people, in words, with the year.', 'size_source': 'group: who counted, and when.',
 'size_url': 'group: where that count can be read.',
 'organised': 'group: retired, left empty.', 'speaks_for': 'group: retired, left empty.', 'record': 'group: retired, left empty.',
 'heading': 'group: the heading the Interests list files this group\'s interests under, when it differs from the name.',
 'page': 'The page this row sits on (its key). A topic\'s cells name the topic\'s key and a group\'s cells the group\'s.',
 'section': 'Which table on that page: argument, evidence, prediction, cba, component, interest, media, law, and so on.',
 'side': 'agree or disagree (extreme or moderate for similar beliefs; x or y for related linkages).',
 'claim': 'The page that argues this row. Its text is what the row displays.',
 'source': 'Producer, year, where to find it. Kept separate from the claim.',
 'link': 'Linkage page. Blank means the row is presumed relevant.',
 'imp': 'Importance page. Blank means the neutral start.', 'uniq': 'Uniqueness page. Blank means presumed distinct.',
 'drives': 'interest rows: the driver page.', 'equiv': 'similar rows: the equivalence page.',
 'who': 'cost and benefit rows: the interest that gains or pays.',
 'bearing': 'interest listings: the bearing page, if someone has argued the row does not really speak to it.',
 'pattern': 'The shape of the reason on a specialized page.', 'category': 'cost and benefit rows: the units.',
 'magnitude': 'cost and benefit rows: the central estimate, in those units. The one typed number in the system.',
 'mag_low': 'cost and benefit rows: the low end of the estimate, in the same units. Blank means nobody has '
            'stated a range, which the page reports as a deficiency rather than treating the central estimate '
            'as exact.',
 'mag_high': 'cost and benefit rows: the high end of the estimate, in the same units.',
 'deadline': 'prediction rows: when and how it gets settled.',
 'extra': 'Anything else the row carries, as "name: value | name: value". Any row may carry url (where its source '
          'can be read), checked (the day that was checked), added_by (who added the row) and added (the day it was added).',
}
LISTS = {'etype': sorted(__import__('evidence').ESIW), 'kind': ['belief', 'claim', 'linkage', 'importance', 'interest', 'uniqueness', 'equivalence', 'driver', 'media'],
         'section': sorted(set(SECTIONS) | set(SPLIT) | set(TOPIC_SECTIONS) | set(GROUP_SECTIONS)), 'side': ['agree', 'disagree', 'extreme', 'moderate', 'x', 'y'] + GROUP_SIDES,
         'type': ['Argument', 'Evidence', 'Prediction', 'Interest', 'Media', 'Book', 'Study', 'Article', 'Report', 'Film', 'Song', 'Poem', 'Scripture', 'Image', 'Website', 'Podcast', 'Video'],
         'direction': ['Supports', 'Weakens', 'Support', 'Opposition'],
         'strength': ['Modest', 'Moderate', 'Strong', 'Total']}

def write_entry(pages, edges, path, topics=None, groups=None):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.comments import Comment
    wb = Workbook(); wb.remove(wb.active)
    WIDE = {'text': 90, 'standalone': 90, 'key': 30, 'mag_low': 16, 'mag_high': 16, 'page': 30, 'claim': 30, 'bottom_line': 60, 'bridge': 60, 'extra': 60,
            'measured_by': 50, 'if_true': 40, 'if_false': 40, 'latest': 50, 'form': 60, 'where_found': 40,
            'category': 40, 'deadline': 40, 'source': 50, 'parent': 26, 'x': 26, 'y': 26, 'link': 26, 'imp': 26,
            'uniq': 26, 'drives': 26, 'equiv': 26, 'who': 26, 'bearing': 26, 'pattern': 22, 'rowkind': 26}
    sheets = [('pages', PAGE_COLS, _live('pages', pages)), ('edges', EDGE_COLS, _live('edges', edges))]
    if topics is not None: sheets.append(('topics', TOPIC_COLS, topics))
    if groups is not None: sheets.append(('groups', GROUP_COLS, _live('groups', groups)))
    for name, cols, rows in sheets:
        ws = wb.create_sheet(name)
        for i, c in enumerate(cols, 1):
            cell = ws.cell(row=1, column=i, value=c)
            cell.font = Font(bold=True, size=10, color='FFFFFF'); cell.fill = PatternFill('solid', fgColor='1F3864')
            cell.alignment = Alignment(vertical='center')
            if HELP.get(c):
                cm = Comment(HELP[c], 'ISE'); cm.width = 320; cm.height = 90; cell.comment = cm
            ws.column_dimensions[cell.column_letter].width = WIDE.get(c, 14)
            if c in LISTS:
                dv = DataValidation(type='list', formula1='"%s"' % ','.join(LISTS[c]), allow_blank=True)
                ws.add_data_validation(dv); dv.add(f'{cell.column_letter}2:{cell.column_letter}5000')
        for r, row in enumerate(rows, 2):
            for i, c in enumerate(cols, 1):
                v = row.get(c)
                if v not in (None, ''):
                    cell = ws.cell(row=r, column=i, value=v)
                    # openpyxl files a string that starts with "=" as a formula, which reads back as nothing
                    # and would run in the maintainer's spreadsheet; a submitted claim is text whatever it starts with
                    if isinstance(v, str) and v.startswith('='): cell.data_type = 's'
                    cell.alignment = Alignment(vertical='top', wrap_text=c in WIDE)
        ws.freeze_panes = 'B2'
        ws.auto_filter.ref = f'A1:{ws.cell(row=1, column=len(cols)).column_letter}{max(2, len(rows) + 1)}'
    ws = wb.create_sheet('how to use')
    for i, line in enumerate([
        'This workbook is the content. The belief pages, the scores and the database export are all generated from it.',
        '',
        'Three sheets. One row in "pages" per page. One row in "edges" per row of every table on every page.',
        'One row in "topics" per topic page; a belief names its topic in the "topic" column of "pages".',
        'One row in "groups" per group of people with a stake; a group\'s interests and record are rows of "edges" that name its key.',
        'Pages point at each other by key, never by tab number, so nothing has to be renumbered when content is added.',
        '',
        'To add a reason to a belief: add a row to "pages" (kind = claim, key, text), then a row to "edges" with',
        'page = the belief\'s key, section = argument, side = agree or disagree, claim = the new key.',
        'To argue that reason\'s relevance: add a linkage page (kind = linkage, x = the reason, y = the belief,',
        'type = Argument, direction = Supports) and put its key in the reason\'s row under "link".',
        '',
        'Nothing here is a score. Every number in the built workbook is computed from these two sheets.',
        'The only typed number in the system is "magnitude" on a cost or benefit row.',
        '',
        'Build: python3 build_example.py ISE_Data_Entry.xlsx',
    ], 1):
        ws.cell(row=i, column=1, value=line).font = Font(size=11, bold=i in (1, 3, 11))
    ws.column_dimensions['A'].width = 120
    wb._sheets = [wb['how to use'], wb['pages'], wb['edges']] + ([wb['topics']] if topics is not None else []) + ([wb['groups']] if groups is not None else [])
    wb.save(path)
    return path

# ------------------------------------------------------------------ the same two tables as text
# The workbook is a good place to type and a bad place to review. A change to a claim shows up in git as
# "Bin 98313 -> 98414 bytes", which is not a record of anything: five sentences of a policy argument were
# rewritten in this repository and the only trace was a byte count. An institution cannot review that, and a
# tool meant for one has to be reviewable. The same two tables are therefore also kept as CSV, which diffs line
# by line, so a change to an argument reads as a change to an argument.
CSV_NUMERIC = ('tab', 'positivity', 'erq', 'erp', 'magnitude', 'mag_low', 'mag_high')
CSV_NAMES = {'pages': PAGE_COLS, 'edges': EDGE_COLS, 'topics': TOPIC_COLS, 'groups': GROUP_COLS}
# Cells that held a paragraph written for one page: a belief's hook, question, ask and bottom line, and a group's
# account of who it is, how it is organised, who speaks for it and how well the record speaks for it. No page carries
# one any more (the owner, December 2026: "I don't want essays written for each page... a simple template and form that
# all similar pages share with no differences between any page except what rises to the top of a specific page based on
# score results... remember never to put them back"). The columns stay, so a workbook or a file written before still
# reads, and they are empty: nothing read from either surface or written to it carries one, whoever typed it and by
# whatever route. What they held, by the day it was taken out, is kept in _archive/removed-page-commentary/.
RETIRED = {'pages': ('bottom_line', 'hook', 'question', 'ask'), 'groups': ('definition', 'organised', 'speaks_for', 'record')}
# A detail of a row that was of the same kind: the sentence of commentary on the labels of a topic's criterion, which one
# topic of the site had and no page showed. A reason for a criterion is argued on the criterion's own page. The other is a
# rating of how far a work goes, 1 to 6, from the media table of an older template: no page has a column for it.
RETIRED_DETAILS = {'criteria': ('why',), 'topic_media': ('escalation',)}


def _live(name, rows):
    if name == 'edges':
        def row(r):
            gone = RETIRED_DETAILS.get(r.get('section'), ())
            ex = parse_extra(r.get('extra')) if gone else {}
            return {**r, 'extra': fmt_extra({k: v for k, v in ex.items() if k not in gone})} if any(k in ex for k in gone) else r
        return [row(r) for r in rows]
    gone = RETIRED.get(name)
    return [{k: v for k, v in r.items() if k not in gone} for r in rows] if gone else rows


def _filled(v):
    """Whether a cell holds anything: one of spaces only looks empty in a spreadsheet, and is read as empty."""
    return v is not None and str(v).strip() != ''


def _as_csv(col, v):
    """A cell of the workbook as the same cell of a CSV is read. A spreadsheet keeps 31 typed where words go as a number and a day
    as a date, and a page that looks for an address in it, or drops its closing full stop, stops the build."""
    if col in CSV_NUMERIC or isinstance(v, str): return v
    return str(v)[:-9] if str(v).endswith(' 00:00:00') else str(v)


def _csvnum(v):
    """A number from a spreadsheet comes back typed; the same number from a CSV comes back as text. Coerce the
    columns that are numbers so the two sources produce identical rows, and leave anything unparseable alone
    rather than silently dropping what somebody typed.

    "Unparseable" includes what float() will happily parse and int() will not. `inf` and `nan` are valid to
    float and raise from int, outside the guard, so one cell reading `inf` took down the whole read with a
    traceback naming neither the file nor the row nor the column. A magnitude of infinity is not a number this
    tool can price anyway, so it is left as the text somebody typed and the checks report it as unpriced."""
    import math
    t = str(v).strip()
    if not t: return None
    try: f = float(t)
    except (ValueError, OverflowError): return v
    if not math.isfinite(f): return v
    try: return int(f) if f == int(f) else f
    except (ValueError, OverflowError): return v


def write_csv(pages, edges, outdir, topics=None, groups=None):
    import csv, os
    os.makedirs(outdir, exist_ok=True)
    tables = [('pages', pages), ('edges', edges)]
    if topics is not None: tables.append(('topics', topics))
    # a surface with no group writes no groups table, so a corpus that never had one reads back as it was
    if groups: tables.append(('groups', groups))
    for name, rows in tables:
        cols = CSV_NAMES[name]
        with open(os.path.join(outdir, name + '.csv'), 'w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction='ignore', lineterminator='\n')
            w.writeheader()
            for r in _live(name, rows):
                w.writerow({c: ('' if r.get(c) in (None, '') else r[c]) for c in cols})
    return outdir


def _joined(fh):
    """The file's lines, refused when a merge of two versions of the table was left half done: the marks git writes
    between the versions read as rows, so the tables would load, and be written out again, wrong."""
    for n, line in enumerate(fh, 1):
        if line.startswith(('<<<<<<< ', '>>>>>>> ')):
            raise ValueError(f'{fh.name}, line {n}: a merge was left half done here. Join the two versions of the table first.')
        yield line


def read_csv(indir):
    import csv, os
    out = []
    for name in ('pages', 'edges'):
        with open(os.path.join(indir, name + '.csv'), newline='', encoding='utf-8') as fh:
            rows = []
            for d in csv.DictReader(_joined(fh)):
                row = {}
                for k, v in d.items():
                    if not k or not _filled(v): continue
                    row[k] = _csvnum(v) if k in CSV_NUMERIC else v
                if row: rows.append(row)
        out.append(_live(name, rows))
    return out[0], out[1]


def read_source(path):
    """Either surface: the workbook people type into, or the CSVs people review. Same two tables."""
    import os
    return read_csv(path) if os.path.isdir(path) else read_entry(path)


def _read_table(path, name):
    import csv, os
    if os.path.isdir(path):
        fn = os.path.join(path, name + '.csv')
        if not os.path.exists(fn): return []
        with open(fn, newline='', encoding='utf-8') as fh:
            rows = [{k: v for k, v in d.items() if k and _filled(v)} for d in csv.DictReader(_joined(fh))]
            return _live(name, [r for r in rows if r])
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True)
    if name not in wb.sheetnames: return []
    ws = wb[name]; head = [c.value for c in ws[1]]
    rows = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        d = {h: _as_csv(h, v) for h, v in zip(head, r) if h and _filled(v)}
        if d: rows.append(d)
    return _live(name, rows)


def read_topics(path):
    """The third table from either surface, or [] when the surface has none. Separate from read_source so the
    many callers that want the two scored tables do not all have to learn about a third that scores nothing."""
    return _read_table(path, 'topics')


def read_moved(content):
    """{key: key} for each page folded into the page that says the same words (content/moved.csv, written by
    atomic/apply.py), each followed to the page that stands today. The build leaves a page at the old address that
    leads on, and no new page takes the old key."""
    import csv, os
    path = os.path.join(content or '', 'moved.csv')
    if not content or not os.path.exists(path): return {}
    with open(path, encoding='utf-8', newline='') as fh: to = {r['key']: r['to'] for r in csv.DictReader(fh)}
    def last(k):
        seen = set()
        while k in to and k not in seen: seen.add(k); k = to[k]
        return k
    return {k: last(k) for k in to}


def read_groups(path):
    """The fourth table, one row per group of people with a stake, from either surface; [] when there is none."""
    return _read_table(path, 'groups')


def read_users(path):
    """The people who take part, from content/users.csv (one row per GitHub login: name, role, a few sentences,
    and maintainer Y for whoever maintains the site) and content/user_links.csv (where to reach each one, grouped
    the way their own contact page groups them). Both are optional and neither is read by any scorer: who wrote a
    row never changes what it is worth. Returns (users, links), each a list of dicts, [] when absent."""
    import csv, os
    out = []
    for name in ('users.csv', 'user_links.csv'):
        fn = os.path.join(path, name) if os.path.isdir(path) else ''
        if not fn or not os.path.exists(fn): out.append([]); continue
        with open(fn, newline='', encoding='utf-8') as fh:
            out.append([{k: (v or '').strip() for k, v in d.items() if k} for d in csv.DictReader(fh) if any((v or '').strip() for v in d.values())])
    return tuple(out)


# Who proposed a belief and when. Every other page a submission adds is pointed at by a row, and the row's extra
# cell says who added it (PROVENANCE); a proposed belief is pointed at by nothing, so it has this table instead.
# It sits beside votes.csv, outside the two scored tables and outside the workbook, so no scorer can read it.
PROPOSAL_COLS = ['key', 'login', 'date', 'issue']


def read_proposals(path):
    """content/proposals.csv as a list of dicts, one per belief somebody proposed through the site; [] when the
    folder has none. A row with no key or no login says nothing and is left out."""
    import csv, os
    fn = os.path.join(path, 'proposals.csv') if os.path.isdir(path) else ''
    if not fn or not os.path.exists(fn): return []
    with open(fn, newline='', encoding='utf-8') as fh:
        rows = [{c: (d.get(c) or '').strip() for c in PROPOSAL_COLS} for d in csv.DictReader(fh)]
    return [r for r in rows if r['key'] and r['login']]


def write_proposals(rows, outdir):
    """One row per belief, sorted by key, so two pull requests that each propose a belief rarely touch the same
    line. Returns the file written."""
    import csv, os
    fn = os.path.join(outdir, 'proposals.csv')
    with open(fn, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=PROPOSAL_COLS, lineterminator='\n')
        w.writeheader()
        for r in sorted({r['key']: r for r in rows}.values(), key=lambda r: r['key']):
            w.writerow({c: r.get(c, '') for c in PROPOSAL_COLS})
    return fn


def read_entry(path):
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True)
    out = []
    for name, cols in (('pages', PAGE_COLS), ('edges', EDGE_COLS)):
        ws = wb[name]
        head = [c.value for c in ws[1]]
        rows = []
        for r in ws.iter_rows(min_row=2, values_only=True):
            d = {h: _as_csv(h, v) for h, v in zip(head, r) if h and _filled(v)}
            if d: rows.append(d)
        out.append(_live(name, rows))
    return out[0], out[1]

def entry_keys(pages):
    """key -> tab, assigned exactly as tables_to_specs assigns them, so a renderer can address pages by key."""
    used = {int(p['tab']) for p in pages if str(p.get('tab') or '').strip().isdigit()}
    nxt = _free_ids(used)
    out = {}
    for p in pages:
        t = str(p.get('tab') or '').strip()
        out[p['key']] = int(t) if t.isdigit() else next(nxt)
    return out
