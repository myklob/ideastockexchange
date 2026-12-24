"""Advertising beside the page (ads.py): what runs is one file, nothing is shown while that file is empty, a page
carries one advertisement after its content and never inside it, and no score reads any of it."""
import ast, csv, glob, os, re, shutil, subprocess, sys, tempfile, unittest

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


def write_file(rows, head=ADS.COLS, encoding='utf-8'):
    d = tempfile.mkdtemp(prefix='ise-ads-'); path = os.path.join(d, 'ads.csv')
    with open(path, 'w', newline='', encoding=encoding) as fh:
        w = csv.writer(fh); w.writerow(head); w.writerows(rows)
    return d, path


def imports(path):
    """Every module a file imports, by its first name, read from the file's syntax and not from its text."""
    with open(path, encoding='utf-8') as fh: tree = ast.parse(fh.read())
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import): out.update(a.name.split('.')[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module: out.add(node.module.split('.')[0])
    return out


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
        d, path = write_file([['adsense', CLIENT, '1234567890', '', '', '']])
        try: self.assertEqual(ADS.read(path), {'client': CLIENT, 'slot': '1234567890', 'sponsors': []})
        finally: shutil.rmtree(d)
        d, path = write_file([['sponsor', '', '', 'Debate night', 'https://example.org/x', 'Example Library'],
                              ['sponsor', '', '', 'A second line', 'https://example.org/y', 'Somebody Else']])
        try:
            self.assertEqual(ADS.read(path)['sponsors'], [{'text': 'Debate night', 'link': 'https://example.org/x', 'by': 'Example Library'},
                                                          {'text': 'A second line', 'link': 'https://example.org/y', 'by': 'Somebody Else'}])
        finally: shutil.rmtree(d)

    def test_a_line_is_read_as_a_spreadsheet_saves_it(self):
        """The owner does not program, so the file will be opened in a spreadsheet: it comes back with a mark in front
        of the first column's name, and a cell can gain a space or a capital. A kind typed with a space after it was
        once read as a sponsor with no words, and every page drew an empty box that linked nowhere."""
        want = {'client': CLIENT, 'slot': '1234567890', 'sponsors': []}
        for row in (['adsense ', CLIENT, '1234567890', '', '', ''], [' AdSense', ' ' + CLIENT + ' ', ' 1234567890 ', '', '', '']):
            for enc in ('utf-8', 'utf-8-sig'):
                d, path = write_file([row, ['', '', '', '', '', '']], encoding=enc)
                try: self.assertEqual(ADS.read(path), want, (row, enc))
                finally: shutil.rmtree(d)
        d, path = write_file([['Sponsor ', '', '', ' Debate night ', ' https://example.org/x ', ' Example Library ']], encoding='utf-8-sig')
        try: self.assertEqual(ADS.read(path)['sponsors'], [{'text': 'Debate night', 'link': 'https://example.org/x', 'by': 'Example Library'}])
        finally: shutil.rmtree(d)

    def test_a_file_that_is_not_laid_out_as_the_file_is_stops_the_build(self):
        for head, rows in ((('kind', 'id', 'slot', 'text', 'link'), []),                       # a column short, and no line yet
                           (('id', 'kind', 'slot', 'text', 'link', 'by'), [['adsense', CLIENT, '', '', '', '']]),
                           (ADS.COLS, [['adsense', CLIENT]]),                                    # a line cut short
                           (ADS.COLS, [['sponsor', '', '', 'Words', 'https://example.org', 'Someone', 'extra']])):
            d, path = write_file(rows, head)
            try:
                with self.assertRaises(ValueError, msg=(head, rows)): ADS.read(path)
            finally: shutil.rmtree(d)

    def test_an_ad_unit_and_a_sponsor_cannot_both_be_filed(self):
        """A page shows one advertisement and the ad unit takes it, so a sponsor filed beside one would have paid for
        space no page ever gave. The publisher id alone, which draws nothing, can stand beside a sponsor."""
        sponsor = ['sponsor', '', '', 'Debate night', 'https://example.org/x', 'Example Library']
        d, path = write_file([['adsense', CLIENT, '1234567890', '', '', ''], sponsor])
        try:
            with self.assertRaises(ValueError): ADS.read(path)
        finally: shutil.rmtree(d)
        d, path = write_file([['adsense', CLIENT, '', '', '', ''], sponsor])
        try:
            cfg = ADS.read(path)
            self.assertEqual((cfg['client'], cfg['slot'], len(cfg['sponsors'])), (CLIENT, '', 1))
            self.assertIn('class="sp"', ADS.unit(cfg, 'index.html')); self.assertIn(ADS.SCRIPT, ADS.head(cfg))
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
            self.assertIn('<body class="ads">', out)
            self.assertEqual(out[out.index('<main'):out.index('</main>')], PAGE[PAGE.index('<main'):PAGE.index('</main>')], 'the content was touched')
            self.assertEqual(out.replace(aside + '</aside>', '').replace(ADS.foot('../'), '').replace(ADS.head(cfg), '').replace('<body class="ads">', '<body>'), PAGE,
                             'dressing a page changed something besides adding the advertising')

    def test_the_label_is_plain_words_and_googles_own_where_the_unit_is_googles(self):
        """Google's rule for its ads: "Publishers may only label Google ads with either 'Advertisements' or 'Sponsored
        Links'", and its guidance warns against a site's own links beside one. The label once read Advertisement with a
        link to the privacy page next to it."""
        for cfg, label in ((ADSENSE, 'Advertisements'), (SPONSOR, 'Advertisement')):
            aside = ADS.unit(cfg, 'p/some-claim.html', '../')
            self.assertEqual(re.findall(r'<p class="adl">(.*?)</p>', aside), [label])
        self.assertNotIn('<a ', ADS.unit(ADSENSE, 'index.html'), 'a link of the site\'s own sits inside the advertisement beside Google\'s unit')
        self.assertEqual(len(re.findall(r'<a ', ADS.unit(SPONSOR, 'index.html'))), 1, 'a sponsor\'s line holds a link besides the sponsor\'s own')

    def test_every_page_gains_the_way_to_the_privacy_page_at_its_foot_and_outside_the_advertisement(self):
        for cfg in (ADSENSE, SPONSOR, VERIFY):
            out = ADS.dress(PAGE, cfg, 'p/some-claim.html', '../')
            self.assertEqual(out.count(f'<footer class="adf"><a href="../privacy.html">{ADS.PRIVACY}</a></footer>'), 1)
            self.assertGreater(out.index('<footer class="adf"'), out.index('</main>'))
            if '<aside' in out: self.assertGreater(out.index('<footer class="adf"'), out.index('</aside>'))
            self.assertNotIn('<footer', ADS.dress(PAGE, cfg, 'privacy.html'), 'the privacy page links itself')
        import render_site as RS
        self.assertEqual(RS.PRIVACY_TITLE, ADS.PRIVACY, 'the link at the foot does not say the heading of the page it opens')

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
            self.assertEqual(set(links[0][1].split()), {'sponsored', 'nofollow', 'noopener'})
            self.assertIn('Paid for by ', aside)
            self.assertNotIn('<b>', aside, 'a sponsor\'s words reached the page as markup')
            self.assertNotIn('<script', aside)
            seen.add(links[0][0])
            self.assertEqual(out, ADS.dress(PAGE, SPONSOR, name), 'the same page drew a different sponsor on a second build')
        self.assertEqual(len(seen), 2, 'the sponsors do not take turns across pages')

    def test_a_page_draws_the_same_sponsor_at_every_build(self):
        """Python's own hash of a name changes from one run to the next, so a rotation built on it would hand each page
        a different sponsor at every build, and no sponsor could be told which pages it is on."""
        code = ('import sys; sys.path.insert(0, sys.argv[1]); import ads, re\n'
                'cfg = {"client": "", "slot": "", "sponsors": [{"text": str(i), "link": "https://example.org/%d" % i, "by": "x"} for i in range(5)]}\n'
                'print(" ".join(re.search(r"example.org/(\\d)", ads.unit(cfg, "p/%d.html" % n)).group(1) for n in range(40)))')
        runs = {subprocess.run([sys.executable, '-c', code, HERE], capture_output=True, text=True, check=True,
                               env=dict(os.environ, PYTHONHASHSEED=seed)).stdout for seed in ('1', '2', '3')}
        self.assertEqual(len(runs), 1, 'the sponsor a page draws depends on the run')
        self.assertGreater(len(set(runs.pop().split())), 1)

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
            # a page's printout and its export are not pages, whatever they hold
            for rel in ('p/a.json', 'p/a.txt'):
                with open(os.path.join(d, rel), 'w', encoding='utf-8') as fh: fh.write(PAGE)
            self.assertEqual(ADS.place(d, OFF), 0)
            self.assertFalse(os.path.exists(os.path.join(d, 'ads.txt')))
            with open(os.path.join(d, 'index.html'), encoding='utf-8') as fh: self.assertEqual(fh.read(), PAGE)
            self.assertEqual(ADS.place(d, ADSENSE), 3)
            with open(os.path.join(d, 'p', 'a.html'), encoding='utf-8') as fh: page = fh.read()
            self.assertIn('href="../privacy.html"', page)
            with open(os.path.join(d, 'index.html'), encoding='utf-8') as fh: self.assertIn('href="privacy.html"', fh.read())
            for rel in ('p/a.json', 'p/a.txt'):
                with open(os.path.join(d, rel), encoding='utf-8') as fh: self.assertEqual(fh.read(), PAGE, f'{rel} is not a page and was dressed')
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
        # the two widths are the only places the layout changes, each rail's width is set at its own, and the rail
        # starts where the page ends: a later rule, a wider rail on the smaller screen or a nearer left edge would each
        # put the advertisement over the page
        self.assertEqual(re.findall(r'min-width:(\d+)px', ADS.CSS), [str(ADS.RAIL_AT), str(ADS.WIDE_AT)])
        narrow = ADS.CSS[ADS.CSS.index(f'min-width:{ADS.RAIL_AT}px'):ADS.CSS.index(f'min-width:{ADS.WIDE_AT}px')]
        wide = ADS.CSS[ADS.CSS.index(f'min-width:{ADS.WIDE_AT}px'):ADS.CSS.index('@media print')]
        self.assertEqual(re.findall(r'--rail:(\d+)px', ADS.CSS), [str(ADS.RAIL), str(ADS.WIDE)])
        self.assertIn(f'--rail:{ADS.RAIL}px', narrow); self.assertIn(f'--rail:{ADS.WIDE}px', wide)
        self.assertIn(f'--edge:calc((100% - {width}px - var(--rail) - 20px) / 2)', narrow)
        self.assertEqual(re.findall(r'(?<![-\w])left:([^;}]+)', ADS.CSS), [f'calc(var(--edge) + {width + 20}px)'])
        self.assertIn('width:var(--rail)', narrow)

    def test_the_page_keeps_its_width_beside_the_rail(self):
        for rule in re.findall(r'[^{}]*main[^{}]*\{([^}]*)\}', ADS.CSS):
            self.assertNotRegex(rule, r'(?<![-\w])(?:max-)?width\s*:', 'the page is narrowed to make room for the advertisement')

    def test_the_advertisement_does_not_follow_the_reader_down_the_page(self):
        self.assertNotRegex(ADS.CSS, r'position\s*:\s*(?:sticky|fixed)')
        self.assertEqual(re.findall(r'position:(\w+)', ADS.CSS), ['relative', 'absolute'])

    def test_a_sponsors_long_word_cannot_push_the_rail_off_the_screen(self):
        self.assertRegex(ADS.CSS, r'\.ad \.sp\{[^}]*overflow-wrap:anywhere')

    def test_a_unit_google_found_no_ad_for_takes_its_label_with_it(self):
        self.assertIn('.ad:has(ins.adsbygoogle[data-ad-status="unfilled"]){display:none}', ADS.CSS)

    def test_the_label_waits_for_an_ad_and_the_unit_is_never_hidden_while_it_waits(self):
        """A browser that blocks Google's script leaves the unit empty for good, so the label shows only over a unit
        Google has marked filled. The unit itself stays displayed, because Google requests no ad for a hidden one."""
        self.assertIn('.ad:has(ins.adsbygoogle:not([data-ad-status="filled"])) .adl{visibility:hidden}', ADS.CSS)
        hidden = re.findall(r'([^{}]+)\{[^{}]*display:none[^{}]*\}', ADS.CSS)
        self.assertEqual(sorted(hidden), sorted(['.ad:has(ins.adsbygoogle[data-ad-status="unfilled"])', '.ad,.adf']),
                         'something else takes the advertisement off the page')
        sponsor = ADS.unit(SPONSOR, 'p/x.html', '../')
        self.assertNotIn('adsbygoogle', sponsor, 'a sponsor line would wait for a mark only Google sets')

    def test_nothing_is_printed_on_paper(self):
        self.assertRegex(ADS.CSS, r'@media print\{\.ad,\.adf\{display:none\}\}')


class TestNoScoreReadsTheAdvertising(unittest.TestCase):
    """The owner's earlier writing argued against ranking for revenue ("Can't buy rankings (no ad revenue motive)"), so
    the wall between the advertising and the scores is held from both sides, and by what each file imports and opens,
    not by a search for one way of spelling an import."""
    # the site builder places the advertising on finished pages, and this file tests it; nothing else may know of it
    MAY_IMPORT = {'render_site.py', 'test_ads.py'}

    def test_nothing_but_the_page_builder_imports_the_advertising(self):
        files = [f for f in glob.glob(os.path.join(HERE, '**', '*.py'), recursive=True) if os.path.basename(f) != 'ads.py']
        self.assertGreater(len(files), 40, 'the modules were not found, so nothing was checked')
        for name in ('score_reference.py', 'tally.py', 'outcome.py', 'evidence.py', 'confidence.py', 'engagement.py', 'ise_tables.py', 'market.py'):
            self.assertIn(os.path.join(HERE, name), files)
        for f in files:
            rel = os.path.relpath(f, HERE)
            with open(f, encoding='utf-8') as fh: src = fh.read()
            if rel in self.MAY_IMPORT: continue
            self.assertNotIn('ads', imports(f), f'{rel} imports the advertising')
            self.assertNotRegex(src, r'ads\.csv|\bADS\.', f'{rel} reads the advertising')

    def test_the_module_imports_nothing_of_the_sites_and_opens_no_table(self):
        own = {os.path.splitext(os.path.basename(f))[0] for f in glob.glob(os.path.join(HERE, '*.py'))}
        path = os.path.join(HERE, 'ads.py')
        self.assertEqual(imports(path), {'csv', 'html', 'os', 're', 'zlib'}, 'ads.py imports something new: if it is a module of the site, the wall is down')
        self.assertFalse(imports(path) & own)
        with open(path, encoding='utf-8') as fh: tree = ast.parse(fh.read())
        named = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        files = {m for text in named for m in re.findall(r'[\w./-]+\.(?:csv|xlsx|json|sqlite|db)\b', text)}
        self.assertEqual(files, {'ads.csv'}, 'ads.py names a file besides its own')
        self.assertNotRegex(' '.join(named), r'\bcontent/', 'ads.py names the folder the tables are in')

    def test_the_page_builder_hands_the_advertising_no_score(self):
        """Every call the builder makes into ads.py, by its arguments: the file's own settings, a page's finished HTML,
        its file name, the folder the site was written to. A score, a table or a page's record passed in would be the
        way a number could reach an advertisement."""
        with open(os.path.join(HERE, 'render_site.py'), encoding='utf-8') as fh: tree = ast.parse(fh.read())
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and isinstance(n.func.value, ast.Name) and n.func.value.id == 'ADS']
        seen = sorted({(n.func.attr, ast.unparse(n.args[0]) if n.args else '') for n in calls})
        self.assertEqual(seen, [('on', 'ads_of(c)'), ('place', 'outdir'), ('read', '')],
                         'the page builder calls the advertising in a new way: check what it hands over')


if __name__ == '__main__':
    unittest.main()
