"""Where the site is published, said once, and what stood at its new address before it.

SITE is the address the site prints: in its exports, its printouts, its issue comments, its templates and its forms.
Everything here that needs the address reads it from this file. The files that cannot import it (README.md, the
templates, the wiki pages, the issue forms, the Android app and one TypeScript module) are PLACES: `retell` rewrites
the address in them, and test_address.py fails while any of them names another one.

The site is moving to ideastockexchange.org, which is the owner's and showed his blog until the move. Every address
in KNOWN is read as this site's wherever a person pastes one, before the move and after it. GitHub sends each old
address to the new one from the moment the new one is saved there (seen on other projects, not in GitHub's documents),
so links people already hold keep working. A program inside a web page of some other site does not: that redirect
carries no permission for another site to read it, so the browser refuses, and the program needs the new address.

TO FINISH THE MOVE, once ideastockexchange.org opens this site with no security warning: set SITE to ORG, then

    python3 tools/static-site/address.py retell           rewrites PLACES, and says how many it changed in each
    python3 tools/static-site/claim_types.py --write      writes its templates from the new SITE
    python3 tools/wiki_templates.py                       copies the templates to the wiki pages

The publish workflow runs one more command, on the folder it publishes:

    python3 tools/static-site/address.py top _site        the pages at the top of the address, above beliefs/

It writes the site's own home page there, so a reader who types the bare address is on the site; a page for an address
that holds nothing; and a small page at the old address of each of the blog's posts and pages that sends its reader to
the blog's new one, because once the name points at GitHub nothing else can. This file imports no module of the site's."""
import glob, html, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

FOLDER = 'beliefs/'
FIRST = 'https://myklob.github.io/ideastockexchange/' + FOLDER      # where the site was first published
ORG = 'https://ideastockexchange.org/' + FOLDER                     # where it is going
SITE = FIRST                                                        # where it is, and the one line that moves it
KNOWN = (FIRST, ORG)

bare = lambda at: at.split('://', 1)[1]
# a page of the site as a person pastes it: either address, with or without https:// and www., in either case. A
# reader adds the rest of the pattern, whose own case is the reader's business
AT = r'(?i:(?:https?://)?(?:www\.)?(?:%s))' % '|'.join(re.escape(bare(k)) for k in KNOWN)
# the same, as something a line of words can start with
STARTS = r'(?:%s)' % '|'.join(re.escape(bare(k)) for k in KNOWN)

# every file that names the address and cannot read it from here
PLACES = ('README.md', 'templates/*.html', 'docs/wiki/*.md', '.github/ISSUE_TEMPLATE/*.yml', 'android/app/build.gradle.kts',
          'android/README.md', 'src/lib/markets/published-corpus.ts', 'tools/static-site/factcheck/factcheck.js',
          'tools/static-site/README.md')

BLOG = 'https://blog.ideastockexchange.org/'
# every post and page the blog's own list of itself gave on 2026-12-25 (ideastockexchange.org/sitemap.xml), and its feed
BLOG_PAGES = (
    '2023/09/10/hello-world/',
    '2024/01/27/the-weaponization-of-biased-arguments-the-core-of-the-manipulation-industrial-complex/',
    '2024/03/16/wikipedia-is-for-information-and-knowledge-this-is-how-we-can-make-a-wikipedia-for-wisdom-applied-knowledge/',
    'about-2/',
    'automated-conflicts-resolution-a-new-approach/',
    'automated-cost-benefit-analysis/',
    'building-the-idea-stock-exchange-a-technical-deep-dive/',
    'congress-should/',
    'congress-should/congress-should-support-democratic-countries-fighting-against-repressive-authoritarian-anti-democratic-'
    'nations-that-are-fighting-against-our-interests-stealing-our-intellectual-property-interferin/',
    'contact/',
    'evidence-scores-essential-for-drawing-sound-conclusions/',
    'examples/',
    'examples/books/',
    'feed/',
    'newsletter-signup-with-video-background/',
    'products/',
    'the-oppenheimer-initiative-a-new-political-party-for-open-dialogue-and-fact-based-choices/',
)

STYLE = ('<style>body{font:18px/1.5 "IBM Plex Sans",system-ui,sans-serif;color:#1a1f2c;max-width:640px;margin:12vh auto;'
         'padding:0 20px}h1{font-size:28px;margin:0 0 12px}a{color:#2a5cad;overflow-wrap:anywhere}</style>')
HEAD = '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'


def forward(path):
    """The page that stands at one old address of the blog. A browser goes straight on, a search engine reads the page
    as moved for good, and a reader whose browser does neither has the link."""
    to = html.escape(BLOG + path)
    return (f'{HEAD}<title>This page has moved</title><link rel="canonical" href="{to}"><meta http-equiv="refresh" content="0; url={to}">'
            f'{STYLE}</head><body><main><h1>This page has moved</h1><p><a href="{to}">{to}</a></p></main></body></html>\n')


def missing():
    """What GitHub shows for an address that holds nothing. It is shown at any depth, so every link is a whole address.
    At the blog's old address a reader who came for one of its pages is offered the same page on the blog, unless the
    address is one of this site's."""
    org = bare(ORG).split('/')[0]
    return (f'{HEAD}<title>Page not found</title>{STYLE}</head><body><main><h1>Page not found</h1>'
            f'<p id="blog" hidden>If it was a page of the blog, it is now at <a href="{BLOG}">{bare(BLOG).rstrip("/")}</a>.</p>'
            f'<p><a href="{SITE}">Home</a> &middot; <a href="{SITE}all.html">Beliefs</a> &middot; <a href="{SITE}topics.html">Topics</a></p></main>'
            f"<script>(function(){{var at=location.pathname,b=document.getElementById('blog'),a=b.getElementsByTagName('a')[0];"
            f"if(location.hostname.replace(/^www\\./,'')!=='{org}'||at.indexOf('/{FOLDER}')===0)return;"
            f"a.href='{BLOG}'+at.replace(/^\\/+/,'')+location.search;a.textContent='{bare(BLOG).rstrip('/')}'+at;b.hidden=false}})()</script></body></html>\n")


def home(page):
    """The site's home page as it stands one folder above the rest. Its links and its scripts read every address from
    the folder the site is in, and a link to a part of the page itself is told which page that is."""
    if '<head>' not in page or '<base ' in page: raise SystemExit('address.py: the home page is not one of this build\'s')
    page = page.replace('<head>', f'<head><base href="{FOLDER}"><link rel="canonical" href="{SITE}">', 1)
    return page.replace('href="#', 'href="../#')


def top(folder):
    """The pages above FOLDER in the published site. Returns the names of the files written. Nothing already there is
    ever replaced but the home page, and an old address of the blog that the site itself uses stops the publish."""
    built = os.path.join(folder, FOLDER, 'index.html')
    with open(built, encoding='utf-8') as fh: files = {'index.html': home(fh.read())}
    files['404.html'] = missing()
    files.update({p + 'index.html': forward(p) for p in BLOG_PAGES})
    for name, text in files.items():
        at = os.path.join(folder, name)
        os.makedirs(os.path.dirname(at), exist_ok=True)
        if name != 'index.html' and os.path.exists(at):
            with open(at, encoding='utf-8') as fh:
                if fh.read() != text: raise SystemExit(f'address.py: the site already has a page at {name}')
        with open(at, 'w', encoding='utf-8') as fh: fh.write(text)
    return sorted(files)


def places(root=ROOT): return sorted(f for p in PLACES for f in glob.glob(os.path.join(root, p)))


def retell(text):
    """`text` with the site's address wherever another of its addresses stood. The name of the first address alone goes
    too once the site has left it; the name of the new one alone never does, because until then it is the blog's."""
    for k in KNOWN:
        if k != SITE: text = text.replace(bare(k), bare(SITE)).replace(bare(k).rstrip('/'), bare(SITE).rstrip('/'))
    return text if SITE == FIRST else text.replace(bare(FIRST).split('/')[0], bare(SITE).split('/')[0])


def main(argv):
    if argv[1:2] == ['top'] and len(argv) == 3:
        print('at the top of the site:', len(top(argv[2])), 'pages')
    elif argv[1:] == ['retell']:
        n = 0
        for f in places():
            with open(f, encoding='utf-8', newline='') as fh: old = fh.read()
            new = retell(old)
            if new == old: continue
            n += 1; print(os.path.relpath(f, ROOT))
            with open(f, 'w', encoding='utf-8', newline='') as fh: fh.write(new)
        print(n, 'files now name', SITE)
    else: sys.exit('usage: python3 address.py top <the folder the site is published from>   or   python3 address.py retell')


if __name__ == '__main__': main(sys.argv)
