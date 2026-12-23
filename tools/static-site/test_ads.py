"""Advertising beside the page (ads.py): what runs is one file, nothing is shown while that file is empty, a page
carries one advertisement after its content and never inside it, and no score reads any of it."""
import csv, os, re, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ads as ADS

CLIENT = 'ca-pub-1234567890123456'
ADSENSE = {'client': CLIENT, 'slot': '1234567890', 'sponsors': []}
VERIFY = {'client': CLIENT, 'slot': '', 'sponsors': []}
SPONSOR = {'client': '', 'slot': '', 'sponsors': [{'text': 'Debate night at the library, Thursdays', 'link': 'https://example.org/debate', 'by': 'Example Library'},
                                                 {'text': 'A second sponsor <b>&</b> co', 'link': 'https://example.org/two?a=1&b=2', 'by': 'Two & Co'}]}
OFF = {'client': '', 'slot': '', 'sponsors': []}
PAGE = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>T</title></head><body><a class="skip" href="#main">Skip</a>'
        '<main id="main"><h1>T</h1><table class="scored"><tbody><tr><td>a reason</td></tr></tbody></table></main><script>1</script></body></html>')


def write_file(rows):
    d = tempfile.mkdtemp(prefix='ise-ads-'); path = os.path.join(d, 'ads.csv')
    with open(path, 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh); w.writerow(ADS.COLS); w.writerows(rows)
    return d, path


class TestTheFile(unittest.TestCase):
    def test_the_file_checked_in_can_be_read(self):
        cfg = ADS.read()
        self.assertEqual(set(cfg), {'client', 'slot', 'sponsors'})
        with open(ADS.FILE, newline='', encoding='utf-8') as fh:
            self.assertEqual(tuple(next(csv.reader(fh))), ADS.COLS)

    def test_no_file_and_an_empty_file_run_nothing(self):
        d, path = write_file([])
        try:
            for p in (path, os.path.join(d, 'absent.csv')):
                cfg = ADS.read(p)
                self.assertFalse(ADS.on(cfg)); self.assertFalse(ADS.shows(cfg))
                self.assertEqual(ADS.head(cfg), ''); self.assertEqual(ADS.unit(cfg, 'index.html'), ''); self.assertEqual(ADS.ads_txt(cfg), '')
        finally: shutil.rmtree(d)

    def test_a_line_is_read_as_typed(self):
        d, path = write_file([['adsense', CLIENT, '1234567890', '', '', ''],
                              ['sponsor', '', '', 'Debate night', 'https://example.org/x', 'Example Library']])
        try:
            cfg = ADS.read(path)
            self.assertEqual((cfg['client'], cfg['slot']), (CLIENT, '1234567890'))
            self.assertEqual(cfg['sponsors'], [{'text': 'Debate night', 'link': 'https://example.org/x', 'by': 'Example Library'}])
        finally: shutil.rmtree(d)

    def test_a_line_that_cannot_run_stops_the_build(self):
        bad = [['adsense', 'pub-1234567890123456', '', '', '', ''],          # not the id AdSense gives
               ['adsense', 'ca-pub-123', '', '', '', ''],
               ['adsense', CLIENT, 'slot-one', '', '', ''],
               ['banner', '', '', 'x', 'https://example.org', 'y'],           # not a kind
               ['sponsor', '', '', '', 'https://example.org', 'Someone'],     # no words
               ['sponsor', '', '', 'Words', 'https://example.org', ''],       # nobody named as paying
               ['sponsor', '', '', 'Words', 'http://example.org', 'Someone'], # not https
               ['sponsor', '', '', 'Words', 'javascript:alert(1)', 'Someone'],
               ['sponsor', '', '', 'Words', 'https://example.org/"><script>', 'Someone'],
               ['sponsor', '', '', 'w' * (ADS.TEXT_MAX + 1), 'https://example.org', 'Someone']]
        for row in bad:
            d, path = write_file([row])
            try:
                with self.assertRaises(ValueError, msg=row): ADS.read(path)
            finally: shutil.rmtree(d)
        d, path = write_file([['adsense', CLIENT, '', '', '', ''], ['adsense', CLIENT, '', '', '', '']])
        try:
            with self.assertRaises(ValueError): ADS.read(path)
        finally: shutil.rmtree(d)


class TestAPageCarriesOneAdvertisementAfterItsContent(unittest.TestCase):
    def test_nothing_to_run_leaves_a_page_as_it_was(self):
        self.assertEqual(ADS.dress(PAGE, OFF, 'index.html'), PAGE)

    def test_the_publisher_id_alone_loads_the_script_and_draws_nothing(self):
        out = ADS.dress(PAGE, VERIFY, 'index.html')
        self.assertIn(f'<meta name="google-adsense-account" content="{CLIENT}">', out)
        self.assertIn(f'{ADS.SCRIPT}?client={CLIENT}', out)
        self.assertLess(out.index(ADS.SCRIPT), out.index('</head>'))
        self.assertNotIn('<aside', out); self.assertNotIn('class="ads"', out)

    def test_one_advertisement_after_the_content_under_its_label(self):
        for cfg in (ADSENSE, SPONSOR):
            out = ADS.dress(PAGE, cfg, 'p/some-claim.html', '../')
            self.assertEqual(out.count('<aside class="ad"'), 1)
            self.assertGreater(out.index('<aside class="ad"'), out.index('</main>'), 'the advertisement is inside the content')
            inside = out[out.index('<main'):out.index('</main>')]
            self.assertNotIn('adsbygoogle', inside); self.assertNotIn('class="sp"', inside)
            aside = out[out.index('<aside'):out.index('</aside>')]
            self.assertIn(f'aria-label="{ADS.LABEL}"', aside)
            self.assertRegex(aside, r'<p class="adl">Advertisement\b')
            self.assertIn('href="../privacy.html#ads"', aside)
            self.assertIn('<body class="ads">', out)
            self.assertEqual(out.replace(aside + '</aside>', '').replace(ADS.head(cfg), '').replace('<body class="ads">', '<body>'), PAGE,
                             'dressing a page changed something besides adding the advertising')

    def test_the_adsense_unit_names_the_publisher_and_the_unit(self):
        out = ADS.dress(PAGE, ADSENSE, 'index.html')
        self.assertIn(f'data-ad-client="{CLIENT}"', out); self.assertIn('data-ad-slot="1234567890"', out)
        self.assertEqual(out.count('adsbygoogle.js'), 1)

    def test_a_sponsor_is_plain_words_one_marked_link_and_who_paid(self):
        seen = set()
        for name in ('index.html', 'p/a.html', 'p/b.html', 'p/c.html', 't/x.html', 'all.html', 'best.html', 'p/d.html'):
            out = ADS.dress(PAGE, SPONSOR, name)
            aside = out[out.index('<aside'):out.index('</aside>')]
            links = re.findall(r'<a class="sp" href="([^"]+)" rel="([^"]+)"', aside)
            self.assertEqual(len(links), 1)
            self.assertIn('sponsored', links[0][1]); self.assertIn('nofollow', links[0][1])
            self.assertIn('Paid for by ', aside)
            self.assertNotIn('<b>', aside, 'a sponsor\'s words reached the page as markup')
            self.assertNotIn('<script', aside)
            seen.add(links[0][0])
            self.assertEqual(out, ADS.dress(PAGE, SPONSOR, name), 'the same page drew a different sponsor on a second build')
        self.assertEqual(len(seen), 2, 'the sponsors do not take turns across pages')

    def test_a_page_is_dressed_once_and_a_fragment_never(self):
        for cfg in (ADSENSE, SPONSOR, VERIFY):
            once = ADS.dress(PAGE, cfg, 'index.html')
            self.assertEqual(ADS.dress(once, cfg, 'index.html'), once)
        frag = '<form id="f"><input name="x"></form>'
        self.assertEqual(ADS.dress(frag, ADSENSE, 'data/forms.html', '../'), frag)

    def test_place_dresses_every_page_of_a_site_and_writes_ads_txt(self):
        d = tempfile.mkdtemp(prefix='ise-ads-site-')
        try:
            os.makedirs(os.path.join(d, 'p')); os.makedirs(os.path.join(d, 'data'))
            for rel in ('index.html', 'p/a.html', 'p/b.html'):
                with open(os.path.join(d, rel), 'w', encoding='utf-8') as fh: fh.write(PAGE)
            with open(os.path.join(d, 'data', 'forms.html'), 'w', encoding='utf-8') as fh: fh.write('<form></form>')
            with open(os.path.join(d, 'p', 'a.json'), 'w', encoding='utf-8') as fh: fh.write('{}')
            self.assertEqual(ADS.place(d, OFF), 0)
            self.assertFalse(os.path.exists(os.path.join(d, 'ads.txt')))
            with open(os.path.join(d, 'index.html'), encoding='utf-8') as fh: self.assertEqual(fh.read(), PAGE)
            self.assertEqual(ADS.place(d, ADSENSE), 3)
            with open(os.path.join(d, 'p', 'a.html'), encoding='utf-8') as fh: page = fh.read()
            self.assertIn('href="../privacy.html#ads"', page)
            with open(os.path.join(d, 'index.html'), encoding='utf-8') as fh: self.assertIn('href="privacy.html#ads"', fh.read())
            with open(os.path.join(d, 'data', 'forms.html'), encoding='utf-8') as fh: self.assertEqual(fh.read(), '<form></form>')
            with open(os.path.join(d, 'ads.txt'), encoding='utf-8') as fh:
                self.assertEqual(fh.read(), 'google.com, pub-1234567890123456, DIRECT, f08c47fec0942fa0\n')
            self.assertEqual(ADS.place(d, ADSENSE), 0, 'a second pass dressed a page again')
        finally: shutil.rmtree(d)


class TestTheRailNeverNarrowsThePage(unittest.TestCase):
    """Everything for a claim sits on the left and everything against it on the right, which takes the page's full
    width. The advertisement goes beside the page only where the screen holds both."""

    def test_the_rail_starts_where_the_page_and_the_rail_both_fit(self):
        import render_site as RS
        m = re.search(r'(?m)^main\{max-width:(\d+)px', RS.CSS)
        self.assertTrue(m, 'the page no longer states its width where the rail reads it')
        width = int(m.group(1))
        self.assertIn(f'{width}px', ADS.CSS)
        self.assertGreaterEqual(ADS.RAIL_AT, width + ADS.RAIL + 20 + 20, 'the narrow rail starts on a screen too small for the page beside it')
        self.assertGreaterEqual(ADS.WIDE_AT, width + ADS.WIDE + 20 + 20, 'the wide rail starts on a screen too small for the page beside it')
        self.assertIn(f'@media screen and (min-width:{ADS.RAIL_AT}px)', ADS.CSS)
        before = ADS.CSS[:ADS.CSS.index('@media')]
        self.assertNotIn('position:absolute', before, 'below the rail\'s width the advertisement is not in the flow at the foot of the page')

    def test_nothing_is_printed_on_paper(self):
        self.assertRegex(ADS.CSS, r'@media print\{\.ad\{display:none\}\}')


class TestNoScoreReadsTheAdvertising(unittest.TestCase):
    SCORERS = ('score_reference.py', 'tally.py', 'outcome.py', 'evidence.py', 'confidence.py', 'sensitivity.py', 'reasonrank.py',
               'similarity.py', 'integrity.py', 'engagement.py', 'score_rules.py', 'views.py', 'market.py', 'wars.py', 'ise_tables.py')

    def test_no_scorer_reads_the_advertising(self):
        for name in self.SCORERS:
            with open(os.path.join(HERE, name), encoding='utf-8') as fh: src = fh.read()
            self.assertNotRegex(src, r'\bimport ads\b|\bfrom ads\b|ads\.csv|\bADS\.', f'{name} reads the advertising')

    def test_the_module_reads_no_table_and_no_score(self):
        with open(os.path.join(HERE, 'ads.py'), encoding='utf-8') as fh: src = fh.read()
        for word in ('import render_site', 'import tally', 'score_reference', 'pages.csv', 'edges.csv', 'votes.csv', 'stakes.csv'):
            self.assertNotIn(word, src)


if __name__ == '__main__':
    unittest.main()
