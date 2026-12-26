"""What stands at the top of the published site, one folder above the pages.

The build writes every page into beliefs/. A reader who types the bare address, without that folder, gets whatever is
written here: the site's own home page, and a page for an address that holds nothing. The publish workflow runs

    python3 tools/static-site/front.py _site

on the folder it publishes, after the build. The site's address is read from what the build wrote (api/v1/index.json),
so this file never has to be told where the site is. It imports no module of the site's."""
import html, json, os, sys

FOLDER = 'beliefs/'
STYLE = ('<style>body{font:18px/1.5 "IBM Plex Sans",system-ui,sans-serif;color:#1a1f2c;max-width:640px;margin:12vh auto;'
         'padding:0 20px}h1{font-size:28px;margin:0 0 12px}a{color:#2a5cad}</style>')


def home(page, at):
    """The home page as it stands one folder above the rest. Its links and its scripts read every address from the
    folder the site is in, and a link to a part of the page itself is told which page that is."""
    if '<head>' not in page or '<base ' in page: raise SystemExit('front.py: the home page is not one of this build\'s')
    page = page.replace('<head>', f'<head><base href="{FOLDER}"><link rel="canonical" href="{html.escape(at)}">', 1)
    return page.replace('href="#', 'href="../#')


def missing(at):
    """What GitHub shows for an address that holds nothing. It is shown at any depth, so every link is a whole address."""
    at = html.escape(at)
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>Page not found</title>{STYLE}</head><body><main><h1>Page not found</h1><p><a href="{at}">Home</a> &middot; '
            f'<a href="{at}all.html">Beliefs</a> &middot; <a href="{at}topics.html">Topics</a></p></main></body></html>\n')


def top(folder):
    """Write both and return their names."""
    built = os.path.join(folder, FOLDER)
    with open(os.path.join(built, 'api', 'v1', 'index.json'), encoding='utf-8') as fh: at = json.load(fh)['site']
    if not (at.startswith('https://') and at.endswith('/' + FOLDER)): raise SystemExit(f'front.py: the build gives no address for the site: {at!r}')
    with open(os.path.join(built, 'index.html'), encoding='utf-8') as fh: files = {'index.html': home(fh.read(), at)}
    files['404.html'] = missing(at)
    for name, text in files.items():
        with open(os.path.join(folder, name), 'w', encoding='utf-8') as fh: fh.write(text)
    return sorted(files)


def main(argv):
    if len(argv) != 2: sys.exit('usage: python3 front.py <the folder the site is published from>')
    print('at the top of the site:', ', '.join(top(argv[1])))


if __name__ == '__main__': main(sys.argv)
