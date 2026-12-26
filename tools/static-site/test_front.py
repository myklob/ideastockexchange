"""The top of the published site (front.py): the home page and the page for an address that holds nothing."""
import ast, json, os, re, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
import check_front_page as CHECK
import front as F

AT = 'https://example.org/somewhere/beliefs/'
HOME = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Idea Stock Exchange</title><link rel="stylesheet" href="ise.css"></head>'
        '<body><a class="skip" href="#main">Skip</a><main id="main"><a href="p/a.html">A</a><a href="lists.html#best">B</a></main>'
        "<script>fetch('data/scores_index.json')</script></body></html>")


def site(test, home=HOME, at=AT):
    d = tempfile.mkdtemp(prefix='ise-front-'); test.addCleanup(shutil.rmtree, d, True)
    for rel, text in (('index.html', home), ('ise.css', ''), ('p/a.html', ''), ('lists.html', '<h2 id="best">Best</h2>'),
                      ('api/v1/index.json', json.dumps({'site': at}))):
        f = os.path.join(d, 'beliefs', rel); os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, 'w', encoding='utf-8') as fh: fh.write(text)
    return d


def read(*parts):
    with open(os.path.join(*parts), encoding='utf-8') as fh: return fh.read()


class TestTheTopOfTheSite(unittest.TestCase):

    def test_the_bare_address_opens_the_home_page_and_its_links_are_read_from_the_sites_folder(self):
        d = site(self); F.top(d)
        page, added = read(d, 'index.html'), f'<base href="beliefs/"><link rel="canonical" href="{AT}">'
        self.assertIn('<head>' + added, page)
        self.assertIn('<a class="skip" href="../#main">', page, 'a link to a part of this page would open the other copy of it')
        self.assertEqual(page.replace(added, '').replace('href="../#', 'href="#'), HOME)
        self.assertEqual(CHECK.broken(d), [])
        self.assertEqual(read(d, 'beliefs/index.html'), HOME, 'the site\'s own copy was touched')

    def test_the_link_check_reads_a_front_page_from_the_folder_its_base_names(self):
        for bad, why in (('p/gone.html', 'no such file in the site'), ('lists.html#gone', 'no id "gone" on that page'),
                         ('../../x.html', 'points outside the site')):
            d = site(self, HOME.replace('p/a.html', bad)); F.top(d)
            self.assertEqual(CHECK.broken(d), [(bad, why)])
        d = site(self, HOME.replace('id="main"', '')); F.top(d)
        self.assertEqual(CHECK.broken(d), [('../#main', 'no id "main" on that page')])

    def test_the_page_for_a_missing_address_links_whole_addresses_because_it_is_shown_at_any_depth(self):
        d = site(self); F.top(d)
        self.assertEqual(re.findall(r'href="([^"]*)"', read(d, '404.html')), [AT, AT + 'all.html', AT + 'topics.html'])

    def test_a_second_run_changes_nothing(self):
        d = site(self); files = F.top(d)
        before = {f: read(d, f) for f in files}
        self.assertEqual(files, ['404.html', 'index.html'])
        self.assertEqual(F.top(d), files)
        self.assertEqual({f: read(d, f) for f in files}, before)

    def test_a_page_that_is_not_the_builds_home_page_or_an_address_that_is_none_stops_it(self):
        for home in ('', '<html><body>nothing</body></html>', HOME.replace('<head>', '<head><base href="x/">')):
            with self.assertRaises(SystemExit): F.top(site(self, home))
        for at in ('', 'http://example.org/beliefs/', 'https://example.org/'):
            with self.assertRaises(SystemExit): F.top(site(self, at=at))

    def test_the_command_the_publish_and_the_check_run(self):
        d = site(self)
        r = subprocess.run([sys.executable, os.path.join(HERE, 'front.py'), d], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stderr, r.stdout), (0, '', 'at the top of the site: 404.html, index.html\n'))
        self.assertNotEqual(subprocess.run([sys.executable, os.path.join(HERE, 'front.py')], capture_output=True).returncode, 0)
        for f in ('pages.yml', 'check.yml'):
            flow = read(ROOT, '.github', 'workflows', f)
            steps = [flow.index(s) for s in ('render_site.py tools/static-site/ISE_Data_Entry.xlsx _site/beliefs', 'front.py _site', 'check_front_page.py _site')]
            self.assertEqual(steps, sorted(steps), f)
        flow = read(ROOT, '.github', 'workflows', 'pages.yml')
        self.assertLess(flow.index('front.py _site'), flow.index('ads.py top _site'), 'the owner tag goes on the page once it is there')

    def test_no_hand_written_page_stands_in_for_it(self):
        self.assertFalse(os.path.exists(os.path.join(ROOT, 'index.html')), 'a page at the root of the repository is published by nothing and checked by nothing')

    def test_the_file_reads_nothing_of_the_sites(self):
        got = {a.name for n in ast.walk(ast.parse(read(HERE, 'front.py'))) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
        self.assertEqual(got, {'html', 'json', 'os', 'sys'})


if __name__ == '__main__': unittest.main()
