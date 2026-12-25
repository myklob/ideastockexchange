"""Advertising beside the page (the owner, December 2026: "I want to make money with adds on the side of the page",
and "having add sense or other advertising on the side of the page").

An advertiser buys space beside a page and nothing else. No scorer imports this module or reads its file
(test_ads.py), an advertisement this module places is never inside a table or between two reasons, and each one is
under a label that says it is advertising: Advertisements over a unit of Google's, the word Google's rules allow
there, and Advertisement over a sponsor's line. The label is plain words. The way to the page that explains the
advertising is a line at the foot of the page, away from the advertisement, because Google's rules warn against a
site's own links beside its ads.

What runs is `ads.csv` beside this module, one line per thing to run, and nothing is shown while it holds no line:

    kind      id                      slot         text, link, by
    adsense   ca-pub-0000000000000000 (optional)   the owner's Google AdSense publisher id, and one ad unit's id; the
                                                   id is taken as Google shows it too, pub- and the digits
    page      p/some-belief.html                   a page Google's advertising may run on: text the day a person read
                                                   it, by who read it
    sponsor                                        an advertiser's own words, where they lead, and who paid

With the publisher id every page carries Google's owner tag, which shows Google whose site it is and places nothing.
**Google's script and its ad unit go only on the pages a `page` line names, and a page is named once a person has read
it.** Google's rules, read 2026-12-25, are why:

- "Don't place ads on automatically generated content without manual review or curation"
  (support.google.com/publisherpolicies/answer/11112688). Most of this site's claims were drafted with AI tools, and
  the About page says so.
- The pages that explain the use of data and cookies may not "host scripts that require user consent, including ad
  tags" (support.google.com/adsense/answer/10961370), and Google allows no ads on a screen used to find the way about.
  So a `page` line names the page of a belief, a claim or a group and nothing else: privacy.html, the home page, every
  list and every topic's directory are refused here (PAGE), and the page of a linkage, an interest, a work or any
  other kind of entry is refused by the build, which knows what kind a page is (render_site.build).
- No advertisement may sit on a claim about an election, a disease or the climate that the record shows to be false, or
  on one that demeans a group (support.google.com/adsense/answer/10502938 and the policies beside it), and no exception
  is stated for a page that lists both sides. Whoever reads a page looks for that too, in the reasons listed on it.

A reading is of the page as it stood that day. Entries filed since have not been read, and the privacy page says so.

The unit sits beside the page where the screen has room for it without narrowing the page (1400 pixels and up, so the
two sides of an argument still sit next to each other), and at the foot of the page below that. A sponsor line is an
advertiser dealt with directly, for a site no network has approved yet: plain words and one link, marked as paid for,
on every page. Sponsors take turns by page, so one build is the same every time.

Google's script is also its Auto ads code, with or without a unit's id. With Auto ads turned on in the AdSense
account, Google places advertisements where the account's settings allow, inside a page's content included, and no
build can hold that to one advertisement beside the page. So the owner leaves only the side rail format on there, and
the privacy page says who places what for as long as a publisher id is filed and a page is named
(render_site.ad_notes).

The build writes every page first and `place` adds the advertising afterwards: the owner tag, the line at the foot and
a sponsor on every page, Google's script and unit on the named ones. With no line in the file the site is byte for
byte what it was. Only the build that publishes does it (render_site.build's
`advertise`): a build made by any test but test_ads.py carries no advertisement, so the tests that hold the site's own
wording never read a sponsor's words as the site's.

`ads.txt`, the file an ad network reads to see who may sell a site's space, is read at the top of a web address and
nowhere else. `place` writes it beside the pages, and the pages are published in a folder (beliefs/), with a copy of the
home page above it (address.py). So the publish workflow also runs `python3 ads.py top <the published folder>`, which writes
ads.txt there and adds Google's owner tag to the head of the top page (`top`). While the site is itself a folder of
somebody else's address neither copy is read; on an address of its own the top one is."""
import csv, datetime, html, io, os, re, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, 'ads.csv')
COLS = ('kind', 'id', 'slot', 'text', 'link', 'by')
KINDS = ('adsense', 'page', 'sponsor')
LABEL = 'Advertisement'
# "Publishers may only label Google ads with either 'Advertisements' or 'Sponsored Links'" (AdSense Program policies,
# ad placement, read 2026-12-23 at support.google.com/adsense/answer/1346295).
GOOGLE_LABEL = 'Advertisements'
PRIVACY = 'Privacy and advertising'
# AdSense shows the id as pub- and sixteen digits; its script wants ca- in front, which `read` adds
CLIENT = re.compile(r'^(?:ca-)?pub-\d{16}$')
SLOT = re.compile(r'^[0-9]{10}$')
# the pages Google's advertising may run on, as the site names their files: a belief's or claim's, and a group's
PAGE = re.compile(r'^[pg]/[^/\\?#\s"<>]+\.html$')
# the day a page was read, as typed (2026-12-26) or as a spreadsheet rewrites it on a save (12/26/2026, 12/26/26)
DAYS = ('%Y-%m-%d', '%m/%d/%Y', '%m/%d/%y')
TEXT_MAX = 140
BY_MAX = 80
# What an accented letter in an MS-DOS or Macintosh save turns into when it is read as Windows-1252: a mark, or a capital
# in the middle of a word, where no word has one ("Café" comes out "Caf\u201a" or "Caf\u017d"). A name in capitals
# (CŒUR), a dagger after a word and a closing quote are written as somebody meant them, so none of those counts.
MISREAD = re.compile('[a-z][\u201a\u201e\u02c6\u2030\u0160\u0152\u017d\u0178\u00a1\u00a2\u00a4]|[A-Z][\u201a\u201e\u02c6\u2030]'
                     '|[A-Za-z][\u2020\u2021\u2039\u201c\u201d\u00a3\u2122][a-z]|[A-Z][\u0160\u0152\u017d\u0178][a-z]')
# what a spreadsheet may put between two cells: a comma, or the semicolon or tab it writes where a comma is the decimal mark
SEPS = (',', ';', '\t')
# Google's own line for a publisher's ads.txt; the last field is Google's certification id, the same for everyone.
GOOGLE_TXT = 'google.com, {pub}, DIRECT, f08c47fec0942fa0'
SCRIPT = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js'
OWNER_TAG = 'google-adsense-account'
# The rail needs this much screen: the page's own 1180 pixels, the rail and the space between them.
RAIL_AT, RAIL, WIDE_AT, WIDE = 1400, 160, 1560, 300

CSS = (
    '.ad{max-width:1180px;margin:0 auto 40px;padding-inline:20px;box-sizing:border-box}'
    '.ad .adl{margin:0 0 4px;font:500 11px/1.3 var(--sans);letter-spacing:.04em;text-transform:uppercase;color:var(--mute)}'
    # a sponsor's words break anywhere, so one long unbroken word cannot push the rail off the screen
    '.ad .sp{display:block;border:1px solid var(--line);border-radius:4px;padding:10px 12px;background:var(--paper);'
    'color:var(--ink);font:400 14px/1.4 var(--sans);text-decoration:none;overflow-wrap:anywhere}.ad .sp:hover{border-color:var(--navy)}'
    '.ad .sp small{display:block;margin-top:6px;color:var(--mute);font-size:12px}'
    # Google marks a unit filled or unfilled once it has answered. One it found no ad for is taken off the page, and
    # the label waits for one it filled, so a reader whose browser blocks the script never sees the word over nothing.
    # The unit itself is never hidden while it waits: Google asks for no ad for a unit that is not displayed.
    '.ad:has(ins.adsbygoogle[data-ad-status="unfilled"]){display:none}'
    '.ad:has(ins.adsbygoogle:not([data-ad-status="filled"])) .adl{visibility:hidden}'
    '.adf{max-width:1180px;margin:0 auto 24px;padding-inline:20px;box-sizing:border-box;font:400 12px/1.4 var(--sans);color:var(--mute)}'
    '.adf a{color:inherit}'
    f'@media screen and (min-width:{RAIL_AT}px){{body.ads{{position:relative;--rail:{RAIL}px;'
    '--edge:calc((100% - 1180px - var(--rail) - 20px) / 2)}'
    'body.ads>main,body.ads>.adf{margin-left:var(--edge);margin-right:0}'
    'body.ads>.ad{position:absolute;top:20px;left:calc(var(--edge) + 1200px);width:var(--rail);max-width:none;margin:0;padding:0}}'
    f'@media screen and (min-width:{WIDE_AT}px){{body.ads{{--rail:{WIDE}px}}}}'
    '@media print{.ad,.adf{display:none}}'
)


def a_day(text):
    """Whether this is a day the calendar has, in one of the ways a spreadsheet writes one (DAYS)."""
    for shape in DAYS:
        try: datetime.datetime.strptime(text, shape); return True
        except ValueError: pass
    return False


def fault(row):
    """What is wrong with one line of the file, or '' when it can run."""
    kind = (row.get('kind') or '').strip()
    if kind not in KINDS: return f'kind {kind!r} is not one of {KINDS}'
    if kind == 'adsense':
        if not CLIENT.match((row.get('id') or '').strip()): return 'an AdSense publisher id is pub- and sixteen digits, with or without ca- in front'
        slot = (row.get('slot') or '').strip()
        if slot and not SLOT.match(slot): return 'an ad unit id is ten digits; a spreadsheet drops a zero at the front, so if it has nine, put the zero back and set that cell to text'
        return ''
    if kind == 'page':
        page, day, who = ((row.get(k) or '').strip() for k in ('id', 'text', 'by'))
        if not PAGE.match(page): return f"Google's advertising may not run on {page!r}: a page line names the page of a belief, a claim or a group by its file, as in p/some-belief.html"
        if not a_day(day): return 'a page line needs the day a person read the page, under text, as in 2026-12-26; if a spreadsheet rewrites it on a save, set that cell to text'
        if not who: return 'a page line needs who read the page, under by'
        return ''
    text, link, by = ((row.get(k) or '').strip() for k in ('text', 'link', 'by'))
    if not text or not by: return 'a sponsor line needs its words and who paid for it'
    if len(text) > TEXT_MAX: return f'a sponsor line runs to {TEXT_MAX} characters at most'
    if len(by) > BY_MAX: return f'who paid for a sponsor line runs to {BY_MAX} characters at most'
    if '\n' in by or '\r' in by: return 'who paid for a sponsor line is one line, with no line break in the cell'
    if not re.match(r'^https://[^\s"<>]+$', link): return 'a sponsor link is an https address'
    return ''


def text_of(path):
    """The file as text. A spreadsheet's "CSV UTF-8" save is UTF-8 with a mark in front of the first cell. Its plain
    "CSV" save on Windows is Windows-1252, so bytes that are not UTF-8 are read as that: a sponsor called Café is
    not a reason to stop a publish. Bytes that are neither stop the build with what to do about it, and so does a
    "Unicode Text" save, which is two bytes to a letter and known by the empty byte in each plain one. An MS-DOS or
    Macintosh save is bytes Windows-1252 can read as other letters, so the text is looked over for the marks those
    leave (MISREAD): a guess would put a sponsor's name on every page misspelled. It misses many such saves,
    because many of the letters land on marks a sentence does use."""
    with open(path, 'rb') as fh: raw = fh.read()
    if b'\x00' in raw:
        raise ValueError('ads.csv was saved as Unicode text (UTF-16), which is not read: save it as "CSV UTF-8"')
    try: return raw.decode('utf-8-sig')
    except UnicodeDecodeError: pass
    try: text = raw.decode('cp1252')
    except UnicodeDecodeError:
        raise ValueError('ads.csv is neither UTF-8 nor Windows-1252 text: save it as "CSV UTF-8"') from None
    if MISREAD.search(text):
        raise ValueError('ads.csv was saved in an older letter set (MS-DOS or Macintosh), so its accented letters would come out wrong: save it as "CSV UTF-8"')
    return text


def cells_of(text):
    """Every line of the file that holds anything, as (its number, its cells). The separator is the one the first
    such line uses (SEPS). Spaces around a cell are dropped, and so are the empty cells a spreadsheet writes past the
    last column once anything to the right of it has been touched. Only those: a line cut short stays short, and a
    seventh cell with words in it stays, so both still stop the build."""
    first = next((ln for ln in text.splitlines() if ln.strip()), '')
    sep = max(SEPS, key=first.count)
    out = []
    for i, cells in enumerate(csv.reader(io.StringIO(text, newline=''), delimiter=sep), 1):
        cells = [x.strip() for x in cells]
        while len(cells) > len(COLS) and not cells[-1]: cells.pop()
        if any(cells): out.append((i, cells))
    return out


def read(path=None):
    """The advertising to run: {'client', 'slot', 'sponsors', 'pages'}, each empty when the file has no line for it. A line that
    cannot run stops the build, because a wrong publisher id pays somebody else or nobody.

    The owner edits the file in a spreadsheet, so it is read as one saves it. Accepted: UTF-8, with or without the
    mark a "CSV UTF-8" save puts in front of the first column's name, and Windows-1252 when the bytes are not UTF-8
    (text_of); cells separated by commas, semicolons or tabs, whichever the first line uses; spaces around a cell; a
    capital letter in the kind; empty cells past the sixth column; and blank lines, which are no line. Not accepted,
    each stopping the build with a message that names ads.csv and, where one line is at fault, the line: other
    column names or another order, a line with fewer than six cells or with words in a seventh, a file saved as
    Unicode text (UTF-16), bytes that are no letter in either reading, and a line fault() finds a fault in."""
    path = path or FILE
    out = {'client': '', 'slot': '', 'sponsors': [], 'pages': []}
    if not os.path.exists(path): return out
    lines = cells_of(text_of(path))
    if not lines: return out
    if tuple(lines[0][1]) != COLS: raise ValueError(f'ads.csv has columns {tuple(lines[0][1])}, not {COLS}')
    for i, cells in lines[1:]:
        if len(cells) != len(COLS):
            raise ValueError(f'ads.csv line {i}: {len(cells)} cells where a line has {len(COLS)} ({", ".join(COLS)})')
        r = dict(zip(COLS, cells)); r['kind'] = r['kind'].lower()
        why = fault(r)
        if why: raise ValueError(f'ads.csv line {i}: {why}')
        if r['kind'] == 'adsense':
            if out['client']: raise ValueError(f'ads.csv line {i}: a second AdSense line; a site has one publisher id')
            out['client'], out['slot'] = 'ca-' + r['id'].removeprefix('ca-'), r['slot']
        elif r['kind'] == 'page':
            if r['id'] in out['pages']: raise ValueError(f'ads.csv line {i}: {r["id"]} is named a second time')
            out['pages'].append(r['id'])
        else:
            out['sponsors'].append({k: r[k] for k in ('text', 'link', 'by')})
    return out


def on(cfg):
    return bool(cfg['client'] or cfg['sponsors'])


def google_on(cfg, name):
    """Whether Google's script, and its unit when one is filed, go on this page: a publisher id is filed and a person
    has read the page and named it."""
    return bool(cfg['client'] and name in cfg['pages'] and PAGE.match(name))


def head(cfg, name=''):
    """What a page's head gains: the tag Google reads to check who owns the site, on every page, and Google's script
    on the pages its advertising may run on."""
    if not cfg['client']: return ''
    return (f'<meta name="{OWNER_TAG}" content="{cfg["client"]}">'
            + (f'<script async src="{SCRIPT}?client={cfg["client"]}" crossorigin="anonymous"></script>' if google_on(cfg, name) else ''))


def unit(cfg, name, up=''):
    """The one advertisement a page carries, under its label: the AdSense unit where Google's advertising may run and
    one is filed, else the sponsor whose turn it is on this page. '' when nothing is to be drawn. The label a screen
    reader speaks is the one shown."""
    if cfg['slot'] and google_on(cfg, name):
        says = GOOGLE_LABEL
        body = (f'<ins class="adsbygoogle" style="display:block" data-ad-client="{cfg["client"]}" data-ad-slot="{cfg["slot"]}" '
                'data-ad-format="auto" data-full-width-responsive="true"></ins>'
                '<script>(adsbygoogle=window.adsbygoogle||[]).push({});</script>')
    elif cfg['sponsors']:
        says = LABEL
        s = cfg['sponsors'][zlib.crc32(name.encode('utf-8')) % len(cfg['sponsors'])]
        body = (f'<a class="sp" href="{html.escape(s["link"], quote=True)}" rel="sponsored nofollow noopener">{html.escape(s["text"])}'
                f'<small>Paid for by {html.escape(s["by"])}</small></a>')
    else: return ''
    return f'<aside class="ad" aria-label="{says}"><p class="adl">{says}</p>{body}</aside>'


def foot(up=''):
    """The line every page gains at its foot once anything runs: the way to the page that says what runs and why."""
    return f'<footer class="adf"><a href="{up}privacy.html">{PRIVACY}</a></footer>'


def dress(page, cfg, name, up=''):
    """One finished page with the advertising added: Google's tag in its head, the script beside it where Google's
    advertising may run, its one advertisement after its content and the line at its foot. Nothing between the page's
    opening and closing main is touched. A page that is not a whole page (no closing main) and a page already dressed
    come back as they are."""
    if not on(cfg) or '</main>' not in page or '<aside class="ad"' in page or '<footer class="adf"' in page or OWNER_TAG in page: return page
    h = head(cfg, name)
    if h: page = page.replace('</head>', h + '</head>', 1)
    u = unit(cfg, name, up)
    if u: page = page.replace('<body>', '<body class="ads">', 1)
    at = page.rindex('</main>') + len('</main>')
    return page[:at] + u + ('' if name == 'privacy.html' else foot(up)) + page[at:]


def place(outdir, cfg):
    """Dress every page of a built site, and write its ads.txt. Returns the number of pages changed. A page the file
    names that the build did not write stops the build: its name was mistyped, or the page has been taken away since."""
    for name in cfg['pages']:
        if not os.path.exists(os.path.join(outdir, *name.split('/'))):
            raise ValueError(f'ads.csv names {name}, which is no page of the site: the name is mistyped, or the page is gone and the line has to come out')
    if not on(cfg): return 0
    n = 0
    for folder, _, files in os.walk(outdir):
        rel = os.path.relpath(folder, outdir)
        up = '' if rel == '.' else '../' * (rel.count(os.sep) + 1)
        for f in sorted(files):
            if not f.endswith('.html'): continue
            path = os.path.join(folder, f)
            with open(path, encoding='utf-8') as fh: page = fh.read()
            done = dress(page, cfg, f if rel == '.' else f'{rel}/{f}', up)
            if done != page:
                with open(path, 'w', encoding='utf-8') as fh: fh.write(done)
                n += 1
    txt = ads_txt(cfg)
    if txt:
        with open(os.path.join(outdir, 'ads.txt'), 'w', encoding='utf-8') as fh: fh.write(txt)
    return n


def ads_txt(cfg):
    """The lines of ads.txt: who may sell this site's advertising space. '' when no network is named."""
    return GOOGLE_TXT.format(pub=cfg['client'][3:]) + '\n' if cfg['client'] else ''


def top(folder, cfg):
    """What the top of the site's address needs when the pages are published in a folder beneath it: ads.txt, which
    a network reads only there, and Google's owner tag in the head of the page that stands there. That page is the
    built home page (address.py), which carries the tag already; a page without one gains the tag and nothing else. Nothing is
    written while no publisher id is filed. Returns the names of the files written."""
    txt = ads_txt(cfg)
    if not txt: return []
    with open(os.path.join(folder, 'ads.txt'), 'w', encoding='utf-8') as fh: fh.write(txt)
    done = ['ads.txt']
    path = os.path.join(folder, 'index.html')
    if os.path.exists(path):
        with open(path, encoding='utf-8') as fh: page = fh.read()
        if OWNER_TAG not in page and '</head>' in page:
            with open(path, 'w', encoding='utf-8') as fh: fh.write(page.replace('</head>', head(cfg) + '</head>', 1))
            done.append('index.html')
    return done


if __name__ == '__main__':
    # the publish workflow runs this on the folder it publishes, after address.py has written the top page
    if len(sys.argv) != 3 or sys.argv[1] != 'top': sys.exit('usage: python3 ads.py top <the folder the site is published from>')
    print('advertising at the top of the site:', ', '.join(top(sys.argv[2], read())) or 'nothing to add, no publisher id is filed')
