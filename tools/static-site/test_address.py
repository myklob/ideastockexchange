"""The site's address: said once, read in both its forms, and what stands at the top of it (address.py).

The site is moving from a folder of a shared address to a name of its own. A reader pastes whichever one their browser
shows, a link somebody saved to the blog that stood at that name still has to land somewhere, and a file that names an
address the site has left is a mistake nobody would see until they followed it."""
import ast, contextlib, glob, html, io, json, os, re, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
import address as A
import check_front_page as FRONT
import intake as K
import outline_print as OP
import outline_read as OR
import vocab as V

HOME = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Idea Stock Exchange</title><link rel="stylesheet" href="ise.css"></head>'
        '<body><a class="skip" href="#main">Skip</a><main id="main"><a href="p/a.html">A</a><a href="lists.html#best">B</a></main>'
        "<script>fetch('data/scores_index.json')</script></body></html>")
# the names the published site itself uses at the top of its address
TAKEN = {A.FOLDER.rstrip('/'), 'index.html', '404.html', 'ads.txt', 'robots.txt', 'sitemap.xml', 'CNAME'}


def site(test, home=HOME):
    d = tempfile.mkdtemp(prefix='ise-address-'); test.addCleanup(shutil.rmtree, d, True)
    os.makedirs(os.path.join(d, 'beliefs', 'p'))
    for rel, text in (('index.html', home), ('ise.css', ''), ('p/a.html', ''), ('lists.html', '<h2 id="best">Best</h2>')):
        with open(os.path.join(d, 'beliefs', rel), 'w', encoding='utf-8') as fh: fh.write(text)
    return d


def read(*parts):
    with open(os.path.join(*parts), encoding='utf-8', newline='') as fh: return fh.read()


class TestAPastedAddressIsReadInEitherForm(unittest.TestCase):

    def test_the_address_a_page_had_before_the_move_and_the_one_it_has_after(self):
        for at in A.KNOWN:
            for form in (at, at.replace('https://', 'http://'), at.replace('https://', 'https://www.'), at.replace('https://', 'www.'), A.bare(at),
                         at.upper().replace('/BELIEFS/', '/beliefs/')):
                for tail in ('p/a.html', 'p/a.html#take-part', 'p/a.json', 'p/a.txt?x=1'):
                    self.assertEqual(K.key_typed(form + tail), 'a', form + tail)
                r = OR.read(f'Page: {form}p/a-page-with-words.html\n  + Trees cool the streets beneath them.\n')
                self.assertEqual(r.nodes[0].ref['value'], 'a-page-with-words', form)

    def test_an_address_on_any_other_site_is_no_page(self):
        for typed in ('https://example.org/beliefs/p/a.html', 'https://ideastockexchange.org.example.org/beliefs/p/a.html',
                      'https://example.org/ideastockexchange.org/beliefs/p/a.html', 'https://ideastockexchange.org/p/a.html',
                      'https://ideastockexchange.org/2023/09/10/hello-world/', 'https://blog.ideastockexchange.org/beliefs/p/a.html',
                      'https://myklob.github.io/beliefs/p/a.html', 'https://ideastockexchange.com/beliefs/p/a.html',
                      'https://ideastockexchangexorg/beliefs/p/a.html', 'ftp://ideastockexchange.org/beliefs/p/a.html'):
            self.assertEqual(K.key_typed(typed), typed)
            self.assertIsNone(re.match(OR._SITE, typed), typed)

    def test_a_claim_whose_words_open_with_either_address_is_printed_so_it_reads_back_as_words(self):
        for at in A.KNOWN:
            words = A.bare(at) + 'p/a.html is where the claim stands.'
            self.assertEqual(OP.escape(words), '\\' + words)

    def test_the_home_page_of_each_address_is_a_folder_of_the_same_name(self):
        """A page keeps its place under the folder when the address in front of it changes, which is what lets an old
        link be sent to the new address by its last part alone."""
        for at in A.KNOWN: self.assertTrue(at.startswith('https://') and at.endswith('/' + A.FOLDER), at)
        self.assertIn(A.SITE, A.KNOWN)


class TestTheAddressIsSaidOnce(unittest.TestCase):

    def test_no_module_spells_the_address_out(self):
        looked = 0
        for f in glob.glob(os.path.join(HERE, '*.py')) + glob.glob(os.path.join(HERE, '*.js')) + glob.glob(os.path.join(HERE, '..', '*.py')):
            name = os.path.basename(f)
            if name.startswith('test_') or name == 'address.py': continue
            looked += 1; text = read(f)
            for at in A.KNOWN: self.assertNotIn(A.bare(at), text, f'{name} spells the address out: read it from address.py')
        self.assertGreater(looked, 40)

    def test_every_file_that_cannot_read_it_names_the_present_one(self):
        """The check that finishes a move: the day SITE changes, this fails until `address.py retell` has been run,
        and until that day no file may send a reader to an address the site has not reached."""
        named = 0
        for f in A.places():
            text = read(f); named += A.bare(A.SITE) in text
            self.assertEqual(A.retell(text), text, f'{os.path.relpath(f, A.ROOT)} names another address: run python3 tools/static-site/address.py retell')
            self.assertNotIn('ideastockexchange.org/ideastockexchange', text, 'the folder was left behind when the name changed')
        self.assertGreater(named, 40)
        for p in A.PLACES: self.assertTrue(glob.glob(os.path.join(A.ROOT, p)), f'{p} is listed and names no file')

    def test_retelling_moves_every_form_of_the_old_address_and_nothing_else(self):
        text = (f'[myklob.github.io/ideastockexchange/beliefs]({A.FIRST}) See {A.FIRST}method.html, {A.bare(A.FIRST)}p/a.html and the site at myklob.github.io. The code is at '
                'https://github.com/myklob/ideastockexchange, and https://blog.ideastockexchange.org/ is the blog.\r\n')
        was = A.SITE; self.addCleanup(setattr, A, 'SITE', was)
        A.SITE = A.ORG
        self.assertEqual(A.retell(text), f'[ideastockexchange.org/beliefs]({A.ORG}) See {A.ORG}method.html, {A.bare(A.ORG)}p/a.html and the site at ideastockexchange.org. The code is at '
                                         'https://github.com/myklob/ideastockexchange, and https://blog.ideastockexchange.org/ is the blog.\r\n')
        self.assertEqual(A.retell(A.retell(text)), A.retell(text))
        A.SITE = A.FIRST
        self.assertEqual(A.retell(text), text)
        self.assertEqual(A.retell(f'{A.ORG}p/a.html, not the blog at ideastockexchange.org'), f'{A.FIRST}p/a.html, not the blog at ideastockexchange.org')

    def test_the_command_rewrites_the_files_and_says_which(self):
        d = tempfile.mkdtemp(prefix='ise-address-root-'); self.addCleanup(shutil.rmtree, d, True)
        os.makedirs(os.path.join(d, 'templates'))
        for name, text in (('README.md', f'{A.FIRST}\r\n{A.FIRST}x\n'), ('templates/a.html', 'no address')):
            with open(os.path.join(d, name), 'w', encoding='utf-8', newline='') as fh: fh.write(text)
        for k, v in (('SITE', A.ORG), ('ROOT', d), ('places', lambda root=d: [os.path.join(d, 'README.md'), os.path.join(d, 'templates/a.html')])):
            self.addCleanup(setattr, A, k, getattr(A, k)); setattr(A, k, v)
        said = io.StringIO()
        with contextlib.redirect_stdout(said): A.main(['address.py', 'retell'])
        self.assertEqual(said.getvalue(), f'README.md\n1 files now name {A.ORG}\n')
        self.assertEqual(read(d, 'README.md'), f'{A.ORG}\r\n{A.ORG}x\n', 'the line ends stay as they were')

    def test_a_terms_name_is_not_an_address_that_moves(self):
        """The vocabulary's terms are named by the address they were first published at. A program that stored one
        would no longer know it if the name moved with the site."""
        self.assertEqual(V.CONTEXT['ise'], 'https://myklob.github.io/ideastockexchange/beliefs/vocab.html#')

    def test_the_file_reads_nothing_of_the_sites(self):
        tree = ast.parse(read(HERE, 'address.py'))
        got = {a.name.split('.')[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        got |= {n.module.split('.')[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
        self.assertEqual(got, {'glob', 'html', 'os', 're', 'sys'})


class TestTheTopOfTheAddress(unittest.TestCase):

    def test_the_bare_address_opens_the_home_page_and_its_links_are_read_from_the_sites_folder(self):
        d = site(self); A.top(d)
        page = read(d, 'index.html')
        self.assertIn(f'<head><base href="beliefs/"><link rel="canonical" href="{A.SITE}">', page)
        self.assertIn('<a class="skip" href="../#main">', page, 'a link to a part of this page would open the other copy of it')
        self.assertEqual(page.replace(f'<base href="beliefs/"><link rel="canonical" href="{A.SITE}">', '').replace('href="../#', 'href="#'), HOME)
        self.assertEqual(FRONT.broken(d), [])
        self.assertEqual(read(d, 'beliefs/index.html'), HOME, 'the site\'s own copy was touched')

    def test_the_link_check_reads_a_front_page_from_the_folder_its_base_names(self):
        for bad, why in (('p/gone.html', 'no such file in the site'), ('lists.html#gone', 'no id "gone" on that page'),
                         ('../../x.html', 'points outside the site')):
            d = site(self, HOME.replace('p/a.html', bad)); A.top(d)
            self.assertEqual(FRONT.broken(d), [(bad, why)])
        d = site(self, HOME.replace('id="main"', '')); A.top(d)
        self.assertEqual(FRONT.broken(d), [('../#main', 'no id "main" on that page')])

    def test_a_second_run_changes_nothing(self):
        d = site(self); files = A.top(d)
        before = {f: read(d, f) for f in files}
        self.assertEqual(A.top(d), files)
        self.assertEqual({f: read(d, f) for f in files}, before)

    def test_it_never_writes_over_a_page_of_the_sites(self):
        d = site(self)
        os.makedirs(os.path.join(d, 'contact'))
        with open(os.path.join(d, 'contact', 'index.html'), 'w') as fh: fh.write('a page of the site')
        with self.assertRaises(SystemExit) as stop: A.top(d)
        self.assertIn('contact/index.html', str(stop.exception))
        self.assertEqual(read(d, 'contact', 'index.html'), 'a page of the site')

    def test_a_page_that_is_not_the_builds_home_page_stops_it(self):
        for home in ('', '<html><body>nothing</body></html>', HOME.replace('<head>', '<head><base href="x/">')):
            with self.assertRaises(SystemExit): A.top(site(self, home))

    def test_the_command_the_publish_runs(self):
        d = site(self)
        r = subprocess.run([sys.executable, os.path.join(HERE, 'address.py'), 'top', d], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stderr), (0, ''))
        self.assertEqual(r.stdout, f'at the top of the site: {len(A.BLOG_PAGES) + 2} pages\n')
        for f in ('publish', 'check'):
            flow = read(A.ROOT, '.github', 'workflows', {'publish': 'pages.yml', 'check': 'check.yml'}[f])
            self.assertLess(flow.index('render_site.py tools/static-site/ISE_Data_Entry.xlsx _site/beliefs'), flow.index('address.py top _site'), f)
            self.assertLess(flow.index('address.py top _site'), flow.index('check_front_page.py _site'), f)
        flow = read(A.ROOT, '.github', 'workflows', 'pages.yml')
        self.assertLess(flow.index('address.py top _site'), flow.index('ads.py top _site'), 'the owner tag goes on the page once it is there')
        for bad in (['address.py'], ['address.py', 'top'], ['address.py', 'move'], ['address.py', 'retell', 'x']):
            with self.assertRaises(SystemExit): A.main(bad)


class TestTheBlogsOldAddresses(unittest.TestCase):

    def test_each_one_sends_its_reader_to_the_same_page_on_the_blogs_new_address(self):
        d = site(self); A.top(d)
        self.assertGreater(len(A.BLOG_PAGES), 15)
        for p in A.BLOG_PAGES:
            page = read(d, p, 'index.html'); to = 'https://blog.ideastockexchange.org/' + p
            self.assertIn(f'<meta http-equiv="refresh" content="0; url={to}">', page)
            self.assertIn(f'<link rel="canonical" href="{to}">', page)
            self.assertIn(f'<p><a href="{to}">{to}</a></p>', page)

    def test_none_of_them_is_an_address_the_site_uses(self):
        for p in A.BLOG_PAGES:
            self.assertRegex(p, r'\A(?:[a-z0-9-]+/)+\Z')
            self.assertNotIn(p.split('/')[0], TAKEN)
        self.assertEqual(len(set(A.BLOG_PAGES)), len(A.BLOG_PAGES))

    def test_the_page_for_a_missing_address_links_whole_addresses_because_it_is_shown_at_any_depth(self):
        links = re.findall(r'href="([^"]*)"', A.missing())
        self.assertEqual(links, [A.BLOG, A.SITE, A.SITE + 'all.html', A.SITE + 'topics.html'])

    @unittest.skipUnless(shutil.which('node'), 'node is not installed')
    def test_a_missing_address_offers_the_blog_only_where_the_blog_used_to_be(self):
        script = re.search(r'<script>(.*)</script>', A.missing()).group(1)
        run = ('const a={href:"",textContent:""},b={hidden:true,getElementsByTagName:()=>[a]};'
               'const f=new Function("location","document",process.argv[1]);const out=[];'
               'for(const l of JSON.parse(process.argv[2])){a.href="";a.textContent="";b.hidden=true;f(l,{getElementById:()=>b});out.push([b.hidden,a.href,a.textContent])}'
               'console.log(JSON.stringify(out))')
        at = lambda host, path, q='': {'hostname': host, 'pathname': path, 'search': q}
        places = [at('ideastockexchange.org', '/category/politics/'), at('www.ideastockexchange.org', '/old', '?page=2'), at('ideastockexchange.org', '//example.org/x'),
                  at('ideastockexchange.org', '/beliefs/p/gone.html'), at('myklob.github.io', '/ideastockexchange/gone'), at('ideastockexchange.org.example.org', '/x')]
        r = subprocess.run(['node', '-e', run, script, json.dumps(places)], capture_output=True, text=True)
        self.assertEqual(r.stderr, '')
        blog = 'https://blog.ideastockexchange.org/'
        self.assertEqual(json.loads(r.stdout), [
            [False, blog + 'category/politics/', 'blog.ideastockexchange.org/category/politics/'],
            [False, blog + 'old?page=2', 'blog.ideastockexchange.org/old'],
            [False, blog + 'example.org/x', 'blog.ideastockexchange.org//example.org/x'],
            [True, '', ''], [True, '', ''], [True, '', '']])


if __name__ == '__main__': unittest.main()
