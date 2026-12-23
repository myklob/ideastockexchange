"""Advertising beside the page (the owner, December 2026: "I want to make money with adds on the side of the page",
and "having add sense or other advertising on the side of the page").

An advertiser buys space beside a page and nothing else. No scorer imports this module or reads its file
(test_ads.py), an ad is never inside a table or between two reasons, and every ad is under the word Advertisement.

What runs is `ads.csv` beside this module, one line per thing to run, and nothing is shown while it holds no line:

    kind      id                      slot         text, link, by
    adsense   ca-pub-0000000000000000 (optional)   the owner's Google AdSense publisher id, and one ad unit's id
    sponsor                                        an advertiser's own words, where they lead, and who paid

With the publisher id alone every page loads Google's script, which is what Google checks before it approves a site,
and which lets the account's own settings place ads at the sides of the page (Auto ads, the side rail format). With
a unit's id as well, every page carries that one unit: beside the page where the screen has room for it without
narrowing the page (1400 pixels and up, so the two sides of an argument still sit next to each other), and at the foot
of the page below that. A sponsor line is an advertiser dealt with directly, for a site no network has approved yet:
plain words and one link, marked as paid for. Sponsors take turns by page, so one build is the same every time.

The build writes every page first and `place` adds the advertising afterwards, to every page alike, so with no line
in the file the site is byte for byte what it was. `ads.txt`, the file an ad network reads to see who may sell a
site's space, is written with the site; a network reads it at the top of a domain, so it counts only once the site
is served from a domain of its own."""
import csv, html, os, re, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, 'ads.csv')
COLS = ('kind', 'id', 'slot', 'text', 'link', 'by')
KINDS = ('adsense', 'sponsor')
LABEL = 'Advertisement'
CLIENT = re.compile(r'^ca-pub-\d{16}$')
SLOT = re.compile(r'^\d{6,12}$')
TEXT_MAX = 140
# Google's own line for a publisher's ads.txt; the last field is Google's certification id, the same for everyone.
GOOGLE_TXT = 'google.com, {pub}, DIRECT, f08c47fec0942fa0'
SCRIPT = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js'
# The rail needs this much screen: the page's own 1180 pixels, the rail and the space between them.
RAIL_AT, RAIL, WIDE_AT, WIDE = 1400, 160, 1560, 300

CSS = (
    '.ad{max-width:1180px;margin:0 auto 40px;padding-inline:20px;box-sizing:border-box}'
    '.ad .adl{margin:0 0 4px;font:500 11px/1.3 var(--sans);letter-spacing:.04em;text-transform:uppercase;color:var(--mute)}'
    '.ad .adl a{color:inherit}'
    '.ad .sp{display:block;border:1px solid var(--line);border-radius:4px;padding:10px 12px;background:var(--paper);'
    'color:var(--ink);font:400 14px/1.4 var(--sans);text-decoration:none}.ad .sp:hover{border-color:var(--navy)}'
    '.ad .sp small{display:block;margin-top:6px;color:var(--mute);font-size:12px}'
    f'@media screen and (min-width:{RAIL_AT}px){{body.ads{{position:relative;--rail:{RAIL}px;'
    '--edge:calc((100% - 1180px - var(--rail) - 20px) / 2)}'
    'body.ads>main{margin-left:var(--edge);margin-right:0}'
    'body.ads>.ad{position:absolute;top:20px;left:calc(var(--edge) + 1200px);width:var(--rail);max-width:none;margin:0;padding:0}}'
    f'@media screen and (min-width:{WIDE_AT}px){{body.ads{{--rail:{WIDE}px}}}}'
    '@media print{.ad{display:none}}'
)


def fault(row):
    """What is wrong with one line of the file, or '' when it can run."""
    kind = (row.get('kind') or '').strip()
    if kind not in KINDS: return f'kind {kind!r} is not one of {KINDS}'
    if kind == 'adsense':
        if not CLIENT.match((row.get('id') or '').strip()): return 'an AdSense publisher id reads ca-pub- and sixteen digits'
        slot = (row.get('slot') or '').strip()
        if slot and not SLOT.match(slot): return 'an ad unit id is digits only'
        return ''
    text, link, by = ((row.get(k) or '').strip() for k in ('text', 'link', 'by'))
    if not text or not by: return 'a sponsor line needs its words and who paid for it'
    if len(text) > TEXT_MAX: return f'a sponsor line runs to {TEXT_MAX} characters at most'
    if not re.match(r'^https://[^\s"<>]+$', link): return 'a sponsor link is an https address'
    return ''


def read(path=None):
    """The advertising to run: {'client', 'slot', 'sponsors'}, each empty when the file has no line for it. A line that
    cannot run stops the build, because a wrong publisher id pays somebody else or nobody."""
    path = path or FILE
    out = {'client': '', 'slot': '', 'sponsors': []}
    if not os.path.exists(path): return out
    with open(path, newline='', encoding='utf-8') as fh: rows = list(csv.DictReader(fh))
    for i, r in enumerate(rows, 2):
        if tuple(r) != COLS: raise ValueError(f'ads.csv has columns {tuple(r)}, not {COLS}')
        why = fault(r)
        if why: raise ValueError(f'ads.csv line {i}: {why}')
        if r['kind'] == 'adsense':
            if out['client']: raise ValueError(f'ads.csv line {i}: a second AdSense line; a site has one publisher id')
            out['client'], out['slot'] = r['id'].strip(), (r['slot'] or '').strip()
        else:
            out['sponsors'].append({k: r[k].strip() for k in ('text', 'link', 'by')})
    return out


def on(cfg):
    return bool(cfg['client'] or cfg['sponsors'])


def shows(cfg):
    """Whether a page carries an advertisement of its own (a publisher id alone loads the script and draws nothing)."""
    return bool((cfg['client'] and cfg['slot']) or cfg['sponsors'])


def head(cfg):
    """What a page's head gains: Google's script and the tag Google reads to check who owns the site."""
    if not cfg['client']: return ''
    return (f'<meta name="google-adsense-account" content="{cfg["client"]}">'
            f'<script async src="{SCRIPT}?client={cfg["client"]}" crossorigin="anonymous"></script>')


def unit(cfg, name, up=''):
    """The one advertisement a page carries, under its label: the AdSense unit when there is one, else the sponsor
    whose turn it is on this page. '' when nothing is to be drawn."""
    if not shows(cfg): return ''
    label = f'<p class="adl">{LABEL} &middot; <a href="{up}privacy.html#ads">why this is here</a></p>'
    if cfg['client'] and cfg['slot']:
        body = (f'<ins class="adsbygoogle" style="display:block" data-ad-client="{cfg["client"]}" data-ad-slot="{cfg["slot"]}" '
                'data-ad-format="auto" data-full-width-responsive="true"></ins>'
                '<script>(adsbygoogle=window.adsbygoogle||[]).push({});</script>')
    else:
        s = cfg['sponsors'][zlib.crc32(name.encode('utf-8')) % len(cfg['sponsors'])]
        body = (f'<a class="sp" href="{html.escape(s["link"], quote=True)}" rel="sponsored nofollow noopener">{html.escape(s["text"])}'
                f'<small>Paid for by {html.escape(s["by"])}</small></a>')
    return f'<aside class="ad" aria-label="{LABEL}">{label}{body}</aside>'


def dress(page, cfg, name, up=''):
    """One finished page with the advertising added: the script in its head, and its one advertisement after its
    content. A page that is not a whole page (no closing main) and a page already dressed come back as they are."""
    if not on(cfg) or '</main>' not in page or 'class="ad"' in page or SCRIPT in page: return page
    h = head(cfg)
    if h: page = page.replace('</head>', h + '</head>', 1)
    u = unit(cfg, name, up)
    if u:
        page = page.replace('<body>', '<body class="ads">', 1)
        at = page.rindex('</main>') + len('</main>')
        page = page[:at] + u + page[at:]
    return page


def place(outdir, cfg):
    """Dress every page of a built site, and write its ads.txt. Returns the number of pages changed."""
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
