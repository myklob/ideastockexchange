"""Check that every relative link on the published front page reaches a file in the published site.

The renderer counts broken links inside beliefs/ and the build stops on any. The front page is the site's home page,
written one folder up after that count (tools/static-site/address.py), so its links are read from a different place:
one that no longer reached a file would be on the first page a visitor sees, and the site would still publish.

    python3 tools/check_front_page.py _site      exits non-zero, naming each broken link, if any href or src fails

A link resolves when the file it names exists under the site folder (a folder resolves to its index.html), and,
when it carries a #fragment, when that file has an element with that id or name; a bare #fragment is looked up on
the front page itself. A front page that names a <base> has every link read from there, as a browser reads it.
Links with a scheme (https:, mailto:) or a host are not this check's business."""
import os, sys
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids, self.base = [], set(), ''

    def handle_starttag(self, tag, attrs):
        if tag == 'base':
            self.base = self.base or (dict(attrs).get('href') or '')
            return
        for k, v in attrs:
            if k in ('href', 'src') and v is not None: self.links.append(v.strip())
            if k in ('id', 'name') and v: self.ids.add(v)


def parse(path):
    p = Links()
    with open(path, encoding='utf-8') as fh: p.feed(fh.read())
    return p


def broken(site, page='index.html'):
    """[(link, why)] for every relative href or src on `page` that does not reach a file in `site`."""
    here = os.path.join(site, page)
    out, ids = [], {}
    front = parse(here)
    for link in front.links:
        u = urlsplit(link)
        if u.scheme or u.netloc or not link: continue
        # with a <base>, a link of a bare #fragment is a link into the page the base names
        target = os.path.normpath(os.path.join(os.path.dirname(here), front.base, unquote(u.path))) if u.path or front.base else here
        if not (os.path.abspath(target) + os.sep).startswith(os.path.abspath(site) + os.sep): out.append((link, 'points outside the site')); continue
        if os.path.isdir(target): target = os.path.join(target, 'index.html')
        if not os.path.isfile(target): out.append((link, 'no such file in the site')); continue
        if u.fragment and target.endswith('.html'):
            if target not in ids: ids[target] = parse(target).ids
            if unquote(u.fragment) not in ids[target]: out.append((link, f'no id "{u.fragment}" on that page'))
    return out


def main(argv):
    site = argv[1] if len(argv) > 1 else '_site'
    bad = broken(site)
    for link, why in bad: print(f'::error::front page link {link!r}: {why}')
    print(f'front page broken links: {len(bad)}')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
