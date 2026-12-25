"""Tests for the list of similar efforts and inspirations (similar.csv, shown as similar.html).

The owner, December 2026: "Can you create a public page of all the similar efforts and inspirations including the book
David's Sling", then six addresses of videos and one event, some of them his own earlier attempts ("These are all
sort of cringe but need to be listed"), and: "Can you make sure you link to all of those?" A podcast episode on Spotify
followed ("Also make sure you link to this page"), listed without the tracking part of its address, and one more
video ("aLSO MAKE SURE you link to this video"), then six more addresses ("Make sure to add a link to similar efforts
such as"), two of them people's own pages, and two more from introductions he pasted. The file is the list; the
page shows every line of it under the part it belongs to, and every name is a link that leaves the site.
"""
import csv, html, os, re, shutil, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ise_tables as IT
import render_site as RS
from test_engagement import tables

ASKED_FOR = (
    'https://www.youtube.com/watch?v=T8XgPDs_pHc',
    'https://www.youtube.com/watch?v=VoCJSCOZVL8&t=6s',
    'https://www.youtube.com/watch?v=byQElrst13Y',
    'https://www.youtube.com/watch?v=jWGSkyZFtlI',
    'https://www.youtube.com/watch?v=VoCJSCOZVL8&list=PLKZK6FOGmF4eKkqYP9B4jthLqcIcaTG3n',
    'https://www.linkedin.com/events/6976043663038541824/',
    'https://open.spotify.com/episode/1NnHpWEV0J3YSc5Dj56bOO',
    'https://www.youtube.com/watch?v=2kerHdPSZ88',
    'https://reasontracker.com/',
    'https://bentleydavis.com/',
    'https://github.com/debate-map/app',
    'https://ameliorate.app/',
    'https://stjohns.academia.edu/StephenLlano',
    'https://github.com/canonical-debate-lab/paper/blob/master/README.mediawiki',
    'https://www.visionaryvocabularies.com/',
    'https://lokitalk.com/',
)


class TheFile(unittest.TestCase):
    def setUp(self): self.rows = RS.read_similar()

    def test_everything_the_owner_asked_for_is_listed(self):
        listed = {r['address'] for r in self.rows}
        for a in ASKED_FOR: self.assertIn(a, listed)
        self.assertTrue(any(r['name'] == "David's Sling" and r['by'] == 'Marc Stiegler' for r in self.rows))

    def test_every_line_can_be_shown(self):
        self.assertTrue(self.rows, 'the list is empty or missing')
        parts = {k for k, _ in RS.SIMILAR_PARTS}
        for r in self.rows:
            self.assertIn(r['part'], parts)
            self.assertTrue(r['name']); self.assertTrue(r['address'].startswith('https://'), r['address'])
            self.assertNotRegex(' '.join(r.values()), r'[\u2013\u2014]', 'a dash')
            self.assertLessEqual(len(r['what']), 220, r['name'])
        self.assertEqual(len({r['address'] for r in self.rows}), len(self.rows), 'an address is listed twice')

    def test_a_line_that_cannot_be_shown_is_refused(self):
        d = tempfile.mkdtemp(prefix='similar-')
        try:
            good = dict(part='effort', name='A tool', by='', year='2020', address='https://example.org/tool', what='One sentence.')
            for bad in (dict(part='friends'), dict(name=''), dict(address='http://example.org/'), dict(address='javascript:alert(1)'),
                        dict(address='https://example.org/a b'), dict(year='last year'), dict(what='Two sentences. Here is the second.'),
                        dict(what='No full stop'), dict(what='A long dash \u2014 here.')):
                p = os.path.join(d, 's.csv')
                with open(p, 'w', newline='', encoding='utf-8') as fh:
                    w = csv.DictWriter(fh, RS.SIMILAR_COLS); w.writeheader(); w.writerow(dict(good, **bad))
                with self.assertRaises(ValueError, msg=str(bad)): RS.read_similar(p)
            p = os.path.join(d, 's.csv')
            with open(p, 'w', newline='', encoding='utf-8') as fh:
                w = csv.DictWriter(fh, RS.SIMILAR_COLS); w.writeheader(); w.writerow(good); w.writerow(good)
            with self.assertRaises(ValueError): RS.read_similar(p)
            with open(p, 'w', newline='', encoding='utf-8') as fh:
                w = csv.DictWriter(fh, RS.SIMILAR_COLS); w.writeheader(); w.writerow(good)
            self.assertEqual(len(RS.read_similar(p)), 1)
        finally: shutil.rmtree(d)


class ThePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = tempfile.mkdtemp(prefix='similar-src-')
        pages, edges = tables()
        IT.write_csv(pages, edges, cls.src, topics=[])
        cls.out = tempfile.mkdtemp(prefix='similar-out-')
        cls.site = os.path.join(cls.out, 's')
        cls.c, cls.broken = RS.build(cls.src, cls.site)
        def read(name):
            with open(os.path.join(cls.site, name), encoding='utf-8') as fh: return fh.read()
        cls.page, cls.about, cls.home = read('similar.html'), read('about.html'), read('index.html')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.src); shutil.rmtree(cls.out)

    def test_a_part_with_no_line_is_not_shown(self):
        rows, read = RS.read_similar(), RS.read_similar
        gone = RS.SIMILAR_PARTS[-1][0]; kept = [r for r in rows if r['part'] != gone]
        self.assertLess(len(kept), len(rows), 'the part to leave out has no line, so nothing is tested')
        RS.read_similar = lambda *a: kept
        try: page = RS.render_similar(self.c, RS.SIMILAR_TITLE)
        finally: RS.read_similar = read
        shown = re.findall(r'<section\b[^>]*id="([a-z]+)"', page)
        self.assertNotIn(gone, shown)
        for part in {r['part'] for r in kept}: self.assertIn(part, shown)

    def test_every_line_is_on_the_page_under_its_part_as_a_link_that_leaves_the_site(self):
        rows = RS.read_similar()
        found = 0
        for part, head in RS.SIMILAR_PARTS:
            mine = [r for r in rows if r['part'] == part]
            m = re.search(rf'<section\b[^>]*id="{part}"[^>]*>(.*?)</section>', self.page, re.S)
            if not mine: continue
            self.assertIsNotNone(m, head)
            self.assertIn(html.escape(head), m.group(1))
            links = re.findall(r'<a\b[^>]*href="([^"]+)"[^>]*target="_blank"[^>]*>(.*?)</a>', m.group(1), re.S)
            self.assertEqual([(html.unescape(h), html.unescape(t)) for h, t in links], [(r['address'], r['name']) for r in mine])
            text = html.unescape(re.sub(r'<[^>]+>', ' ', m.group(1)))
            for r in mine:
                for cell in ('what', 'by', 'year'):
                    if r[cell]: self.assertIn(r[cell], text)
                found += 1
            self.assertNotRegex(m.group(1), r'<td\b[^>]*>\s*</td>', 'a cell with nothing in it')
        self.assertEqual(found, len(rows)); self.assertGreater(found, 0)
        for a in ASKED_FOR: self.assertIn(html.escape(a), self.page)

    def test_it_is_headed_as_every_link_to_it_reads(self):
        t = RS.SIMILAR_TITLE
        self.assertIn(f'<h1>{t}</h1>', self.page); self.assertIn(f'<title>{t}</title>', self.page)
        for name, page in (('about.html', self.about), ('index.html', self.home)):
            self.assertRegex(page, rf'<a\b[^>]*href="similar\.html"[^>]*>{re.escape(t)}</a>', name)

    def test_the_page_shows_first_and_explains_at_its_foot(self):
        first, foot = self.page.index('<table'), self.page.index('id="about"')
        self.assertLess(first, foot)
        self.assertNotRegex(self.page[:first], r'<p\b(?![^>]*class="(deck|kind|crumb)")[^>]*>', 'a paragraph before the list')
        self.assertFalse(self.broken, self.broken[:5])


if __name__ == '__main__': unittest.main()
