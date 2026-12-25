"""Advertising beside the page (ads.py): what runs is one file, nothing is shown while that file is empty, a page
carries one advertisement after its content and never inside it, and no score reads any of it."""
import ast, csv, glob, inspect, os, re, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ads as ADS

CLIENT = 'ca-pub-1234567890123456'
ADSENSE = {'client': CLIENT, 'slot': '1234567890', 'sponsors': [], 'pages': ['p/a.html']}
VERIFY = {'client': CLIENT, 'slot': '', 'sponsors': [], 'pages': []}
# a page named before any publisher id is filed: nothing runs, and nothing may say it does
NAMED = {'client': '', 'slot': '', 'sponsors': [], 'pages': ['p/a.html']}
# the second sponsor's three cells each hold what a page must never take as its own markup
SPONSOR = {'client': '', 'slot': '', 'sponsors': [{'text': 'Debate night at the library, Thursdays', 'link': 'https://example.org/debate', 'by': 'Example Library'},
                                                 {'text': 'A second sponsor <b>&</b> co', 'link': 'https://example.org/two?a=1&b=2',
                                                  'by': 'Two & Co <img src=x onerror=alert(1)>'}], 'pages': []}
BOTH = {'client': CLIENT, 'slot': '1234567890', 'sponsors': SPONSOR['sponsors'][:1], 'pages': ['p/a.html']}
OFF = {'client': '', 'slot': '', 'sponsors': [], 'pages': []}
HEADING = ','.join(ADS.COLS)
PAGE = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>T</title></head><body><a class="skip" href="#main">Skip</a>'
        '<main id="main"><h1>T</h1><table class="scored"><tbody><tr><td>a reason</td></tr></tbody></table></main><script>1</script></body></html>')


def write_file(rows, head=ADS.COLS, encoding='utf-8'):
    d = tempfile.mkdtemp(prefix='ise-ads-'); path = os.path.join(d, 'ads.csv')
    with open(path, 'w', newline='', encoding=encoding) as fh:
        w = csv.writer(fh); w.writerow(head); w.writerows(rows)
    return d, path


def write_raw(raw):
    """A file of exactly these bytes, as a spreadsheet's save leaves it."""
    d = tempfile.mkdtemp(prefix='ise-ads-'); path = os.path.join(d, 'ads.csv')
    with open(path, 'wb') as fh: fh.write(raw)
    return d, path


def tree_of(path):
    with open(path, encoding='utf-8') as fh: return ast.parse(fh.read())


# the calls that import a module by a name handed to them
BY_NAME = ('__import__', 'import_module')

def imports(tree):
    """Every module a file imports, by its first name, read from the file's syntax and not from its text: an import
    statement, and a call that imports by name, read for the name it passes. A call whose name is not a plain string
    cannot be read, so it is reported as '?' and whoever asks can refuse it."""
    if isinstance(tree, str): tree = tree_of(tree)
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import): out.update(a.name.split('.')[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom): out.update([node.module.split('.')[0]] if node.module else [a.name for a in node.names])
        elif isinstance(node, ast.Call):
            f = node.func
            if (f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else '') not in BY_NAME: continue
            arg = node.args[0] if node.args else next((k.value for k in node.keywords if k.arg == 'name'), None)
            out.add(arg.value.split('.')[0] if isinstance(arg, ast.Constant) and isinstance(arg.value, str) else '?')
    return out


# a piece of text that, as a whole, is the advertising module's name, its file's, or the name its settings are kept
# under: the parts a file would join to reach it without ever writing the name out
ITS_NAME = re.compile(r'\s*(?:.*[/\\])?_?ads(?:_of)?(?:\.csv|\.py)?\s*', re.I)

def reaches_for_the_advertising(tree):
    """Every way a file's syntax reaches for the advertising, as words for a failure message: the module's name, the
    page builder's name for it or for its settings, or a string that is one of those names."""
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and n.id in ('ADS', 'ads_of'): out.append(f'the name {n.id} (line {n.lineno})')
        elif isinstance(n, ast.Attribute) and n.attr in ('ADS', '_ads', 'ads_of'): out.append(f'.{n.attr} (line {n.lineno})')
        elif isinstance(n, ast.alias) and {n.name, n.asname} & {'ADS', 'ads_of'}: out.append(f'an import of {n.name}')
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and ITS_NAME.fullmatch(n.value): out.append(f'the string {n.value!r} (line {n.lineno})')
    return out


def uses_of(tree, name):
    """How a file uses one name: the attributes it reads off it, the calls it makes through it with every argument
    of each, and how many times it uses the name any other way (handed on, given another name, looked into)."""
    parent = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
    attrs, calls, other = set(), set(), 0
    for n in ast.walk(tree):
        if not (isinstance(n, ast.Name) and n.id == name): continue
        p = parent.get(n)
        if not (isinstance(p, ast.Attribute) and p.value is n): other += 1; continue
        call = parent.get(p)
        if isinstance(call, ast.Call) and call.func is p:
            calls.add((p.attr, tuple(ast.unparse(a) for a in call.args), tuple(sorted((k.arg or '**', ast.unparse(k.value)) for k in call.keywords))))
        else: attrs.add(p.attr)
    return attrs, calls, other


class TestTheFile(unittest.TestCase):
    def readable(self, path):
        """What a publish needs of the file: that read() takes it. read() refuses a wrong heading itself, so the
        heading is not read here a second time. A second reading, as plain UTF-8, once failed this test on a file the
        build accepted: the owner's first save from a spreadsheet, which puts a mark in front of the first name."""
        cfg = ADS.read(path)
        self.assertEqual(set(cfg), {'client', 'slot', 'sponsors', 'pages'})
        return cfg

    def test_the_file_checked_in_can_be_read(self):
        self.readable(ADS.FILE)

    def test_the_file_can_be_checked_in_as_a_spreadsheet_saves_it(self):
        line = 'sponsor,,,Debate night at the library,https://example.org/debate,Example Library'
        d, path = write_raw(('\ufeff' + HEADING + '\r\n' + line + '\r\n').encode('utf-8'))
        try: self.assertEqual(len(self.readable(path)['sponsors']), 1)
        finally: shutil.rmtree(d)

    def test_no_file_and_an_empty_file_run_nothing(self):
        d, path = write_file([])
        try:
            for p in (path, os.path.join(d, 'absent.csv')):
                cfg = ADS.read(p)
                self.assertFalse(ADS.on(cfg)); self.assertEqual(cfg['pages'], [])
                self.assertEqual(ADS.head(cfg), ''); self.assertEqual(ADS.unit(cfg, 'index.html'), ''); self.assertEqual(ADS.ads_txt(cfg), '')
        finally: shutil.rmtree(d)

    def test_a_line_is_read_as_typed(self):
        d, path = write_file([['adsense', CLIENT, '1234567890', '', '', '']])
        try: self.assertEqual(ADS.read(path), {'client': CLIENT, 'slot': '1234567890', 'sponsors': [], 'pages': []})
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
        want = {'client': CLIENT, 'slot': '1234567890', 'sponsors': [], 'pages': []}
        for row in (['adsense ', CLIENT, '1234567890', '', '', ''], [' AdSense', ' ' + CLIENT + ' ', ' 1234567890 ', '', '', '']):
            for enc in ('utf-8', 'utf-8-sig'):
                d, path = write_file([row, ['', '', '', '', '', '']], encoding=enc)
                try: self.assertEqual(ADS.read(path), want, (row, enc))
                finally: shutil.rmtree(d)
        d, path = write_file([['Sponsor ', '', '', ' Debate night ', ' https://example.org/x ', ' Example Library ']], encoding='utf-8-sig')
        try: self.assertEqual(ADS.read(path)['sponsors'], [{'text': 'Debate night', 'link': 'https://example.org/x', 'by': 'Example Library'}])
        finally: shutil.rmtree(d)

    def test_a_plain_csv_save_from_a_spreadsheet_is_read_with_its_letters_right(self):
        """A spreadsheet's plain CSV save on Windows is not UTF-8. A sponsor called Café once stopped the build with a
        message about a byte at a position, which named neither the file nor anything the owner could do."""
        words = 'Caf\u00e9 night \u2013 Thursdays, it\u2019s free'   # an accent, a dash and a curled apostrophe, as a spreadsheet types them
        want = [{'text': words, 'link': 'https://example.org/x', 'by': 'Bibliothèque'}]
        line = f'sponsor,,,"{words}",https://example.org/x,Bibliothèque'
        for enc in ('cp1252', 'utf-8', 'utf-8-sig'):
            d, path = write_raw((HEADING + '\r\n' + line + '\r\n').encode(enc))
            try: self.assertEqual(ADS.read(path)['sponsors'], want, enc)
            finally: shutil.rmtree(d)

    def test_bytes_that_are_no_text_stop_the_build_and_say_what_to_do(self):
        line = 'sponsor,,,Words,https://example.org,Someone'
        for raw in ((HEADING + '\n').encode() + b'sponsor,,,W\x81rds,https://example.org,Someone\n',   # no letter in either reading
                    ('\ufeff' + HEADING + '\n' + line + '\n').encode('utf-16-le'), ('\ufeff' + HEADING + '\n' + line + '\n').encode('utf-16-be'),
                    # two bytes to a letter with no mark in front: plain letters with an empty byte in each, which read as
                    # UTF-8 without complaint, as column names nobody typed
                    (HEADING + '\n' + line + '\n').encode('utf-16-le'), (HEADING + '\n' + line + '\n').encode('utf-16-be')):
            d, path = write_raw(raw)
            try:
                with self.assertRaises(ValueError) as e: ADS.read(path)
                # the error Python raises on a bad byte is a ValueError too, and says none of this
                self.assertNotIsInstance(e.exception, UnicodeError)
                self.assertIn('ads.csv', str(e.exception)); self.assertIn('CSV UTF-8', str(e.exception))
            finally: shutil.rmtree(d)

    def test_empty_cells_past_the_last_column_are_dropped_and_no_others(self):
        """A spreadsheet writes an empty seventh cell on every line once anything right of the last column has been
        touched. Those are dropped. A line's own empty cells are not: an AdSense line ends in three of them."""
        want = {'client': CLIENT, 'slot': '1234567890', 'sponsors': [], 'pages': []}
        for more in (',', ',,,'):
            d, path = write_raw(f'{HEADING}{more}\nadsense,{CLIENT},1234567890,,,{more}\n{more},,,,,\n'.encode())
            try: self.assertEqual(ADS.read(path), want, more)
            finally: shutil.rmtree(d)
        d, path = write_raw(f'{HEADING}\nadsense,{CLIENT},,,,\n'.encode())
        try: self.assertEqual(ADS.read(path), {'client': CLIENT, 'slot': '', 'sponsors': [], 'pages': []})
        finally: shutil.rmtree(d)
        for bad in (f'{HEADING},\nadsense,{CLIENT},\n',                                       # cut short, under a heading with a spare cell
                    f'{HEADING},\nsponsor,,,Words,https://example.org,Someone,extra\n',      # words in a seventh cell
                    f'{HEADING},note\nadsense,{CLIENT},,,,,\n'):                             # a seventh column with a name
            d, path = write_raw(bad.encode())
            try:
                with self.assertRaises(ValueError, msg=bad): ADS.read(path)
            finally: shutil.rmtree(d)

    def test_a_semicolon_or_tab_separated_save_is_read(self):
        """Where a comma is the decimal mark a spreadsheet separates cells with a semicolon, and its text save uses a
        tab. The file's first line says which, and a comma inside a sponsor's words then needs no quoting."""
        want = [{'text': 'Debate night, Thursdays', 'link': 'https://example.org/x', 'by': 'Example Library'}]
        for sep in (';', '\t'):
            cells = ['sponsor', '', '', 'Debate night, Thursdays', 'https://example.org/x', 'Example Library']
            for tail in ('', sep):
                d, path = write_raw((sep.join(ADS.COLS) + tail + '\r\n' + sep.join(cells) + tail + '\r\n').encode('cp1252'))
                try: self.assertEqual(ADS.read(path)['sponsors'], want, repr(sep + tail))
                finally: shutil.rmtree(d)
            d, path = write_raw((sep.join(ADS.COLS) + '\n' + sep.join(['adsense', CLIENT]) + '\n').encode())
            try:
                with self.assertRaises(ValueError, msg='a line cut short was taken'): ADS.read(path)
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

    def test_a_page_is_named_with_who_read_it_and_when(self):
        """Google allows its ads on drafted text only where a person has checked it, so a page is named with the day it
        was read and who read it, and a name alone stops the build."""
        good = [['adsense', CLIENT, '1234567890', '', '', ''], ['page', 'p/some-belief.html', '', '2026-12-26', '', 'myklob'],
                ['Page', 'g/seniors.html', '', '12/27/2026', '', 'myklob'], ['page', 'p/other-belief.html', '', '12/27/26', '', 'myklob']]   # a day as a spreadsheet rewrites it
        d, path = write_file(good)
        try: self.assertEqual(ADS.read(path)['pages'], ['p/some-belief.html', 'g/seniors.html', 'p/other-belief.html'])
        finally: shutil.rmtree(d)
        for bad in (['page', 'p/a.html', '', '', '', 'myklob'], ['page', 'p/a.html', '', '2026-12-26', '', ''], ['page', 'p/a.html', '', 'last week', '', 'myklob'],
                    ['page', 'p/a.html', '', '2026-13-26', '', 'myklob'], ['page', 'p/a.html', '', '2026-02-30', '', 'myklob'], ['page', 'p/a.html', '', '99/99/2026', '', 'myklob'], ['page', 'p/a', '', '2026-12-26', '', 'myklob'], ['page', '', '', '2026-12-26', '', 'myklob'],
                    ['page', '../p/a.html', '', '2026-12-26', '', 'myklob'], ['page', 'https://example.org/p/a.html', '', '2026-12-26', '', 'myklob']):
            d, path = write_file([bad])
            try:
                with self.assertRaises(ValueError, msg=bad): ADS.read(path)
            finally: shutil.rmtree(d)
        d, path = write_file([good[1], good[1]])
        try:
            with self.assertRaisesRegex(ValueError, 'second time'): ADS.read(path)
        finally: shutil.rmtree(d)
        # the page on what data is collected may load no script that needs consent, and a page of links may hold no ad
        for name in ('privacy.html', 'index.html', 'respond.html', 'all.html', 'topics.html', 't/taxes.html', 'data/forms.html'):
            d, path = write_file([['page', name, '', '2026-12-26', '', 'myklob']])
            try:
                with self.assertRaisesRegex(ValueError, 'may not run', msg=name): ADS.read(path)
            finally: shutil.rmtree(d)
            forced = dict(ADSENSE, pages=[name])
            self.assertNotIn(ADS.SCRIPT, ADS.dress(PAGE, forced, name), f'{name} loads the script when a list made some other way names it')

    def test_the_publisher_id_is_taken_as_google_shows_it(self):
        """AdSense shows the id as pub- and sixteen digits, and its script wants ca- in front. The file once refused
        the id as the owner reads it on Google's own page."""
        for typed in ('pub-1234567890123456', CLIENT):
            d, path = write_file([['adsense', typed, '', '', '', '']])
            try: self.assertEqual(ADS.read(path)['client'], CLIENT)
            finally: shutil.rmtree(d)

    def test_an_ad_unit_and_a_sponsor_can_both_be_filed(self):
        """The unit takes the pages the file names and the sponsor every other, one advertisement to each. While the
        unit was on every page the two could not stand together, because the sponsor would never have been shown."""
        d, path = write_file([['adsense', CLIENT, '1234567890', '', '', ''], ['page', 'p/a.html', '', '2026-12-26', '', 'myklob'],
                              ['sponsor', '', '', 'Debate night', 'https://example.org/x', 'Example Library']])
        try: cfg = ADS.read(path)
        finally: shutil.rmtree(d)
        named, other = ADS.unit(cfg, 'p/a.html'), ADS.unit(cfg, 'p/b.html')
        self.assertIn('data-ad-slot', named); self.assertNotIn('class="sp"', named)
        self.assertIn('class="sp"', other); self.assertNotIn('data-ad-slot', other)

    def test_a_name_saved_in_an_older_letter_set_is_not_published_misspelled(self):
        """An MS-DOS or Macintosh save is bytes that read as other letters, and "Café" would have stood on every page as
        "Caf\u201a" or "Caf\u017d" with nothing said. The marks such a save leaves stop the build; a plain Windows save
        with a dash, curly quotes and accents in it does not."""
        line = 'kind,id,slot,text,link,by\nsponsor,,,{},https://example.org,{}\n'
        for text, by, enc in (('Café night', 'Example Library', 'cp850'), ('Café night', 'Example Library', 'cp437'), ('Café night', 'Example Library', 'mac_roman'),
                              ('Debate night', 'Bibliothèque', 'cp850'), ('Debate night', 'Müller', 'mac_roman'), ('Debate night', 'Los niños', 'cp850'),
                              ('Soirée française', 'Example Library', 'cp850'), ('Debate night', 'François', 'cp437'),
                              ('Debate night', 'Möller', 'cp850'), ('Debate night', 'Raúl', 'cp850'), ('Hôtel de ville', 'Example Library', 'mac_roman')):
            d = tempfile.mkdtemp()
            try:
                path = os.path.join(d, 'ads.csv')
                with open(path, 'wb') as fh: fh.write(line.format(text, by).encode(enc))
                with self.assertRaisesRegex(ValueError, 'CSV UTF-8', msg=f'{text!r} by {by!r} in {enc}'): ADS.read(path)
            finally: shutil.rmtree(d)
        words, by = 'Café night \u2013 Thursdays, it\u2019s \u201cfree\u201d, 50¢', 'Bibliothèque Müller, niños, LE CŒUR, \u00bbDie \u203aZeit\u2039\u00ab, Example Library\u2020'
        d = tempfile.mkdtemp()
        try:
            path = os.path.join(d, 'ads.csv')
            with open(path, 'wb') as fh: fh.write(line.format(f'"{words}"', f'"{by}"').encode('cp1252'))
            self.assertEqual([(s['text'], s['by']) for s in ADS.read(path)['sponsors']], [(words, by)])
        finally: shutil.rmtree(d)

    def test_a_line_that_cannot_run_stops_the_build(self):
        bad = [['adsense', 'ca-pub-123', '', '', '', ''],
               ['adsense', '1234567890123456', '', '', '', ''],               # the digits with nothing in front
               ['adsense', CLIENT, 'slot-one', '', '', ''],
               ['adsense', CLIENT, '123456789', '', '', ''],                  # a zero at the front, dropped by a spreadsheet
               ['adsense', CLIENT, '12345678901', '', '', ''],
               ['banner', '', '', 'x', 'https://example.org', 'y'],           # not a kind
               ['sponsor', '', '', '', 'https://example.org', 'Someone'],     # no words
               ['sponsor', '', '', 'Words', 'https://example.org', ''],       # nobody named as paying
               ['sponsor', '', '', 'Words', 'http://example.org', 'Someone'], # not https
               ['sponsor', '', '', 'Words', 'javascript:alert(1)', 'Someone'],
               ['sponsor', '', '', 'Words', 'https://example.org/"><script>', 'Someone'],
               ['sponsor', '', '', 'w' * (ADS.TEXT_MAX + 1), 'https://example.org', 'Someone'],
               ['sponsor', '', '', 'Words', 'https://example.org', 'w' * (ADS.BY_MAX + 1)],   # who paid, run on past a line
               ['sponsor', '', '', 'Words', 'https://example.org', 'Some\none'],              # a line break in the cell
               ['sponsor', '', '', 'Words', 'https://example.org', 'Some\rone']]
        for row in bad:
            d, path = write_file([row])
            try:
                with self.assertRaises(ValueError, msg=row): ADS.read(path)
            finally: shutil.rmtree(d)
        d, path = write_file([['adsense', CLIENT, '', '', '', ''], ['adsense', CLIENT, '', '', '', '']])
        try:
            with self.assertRaises(ValueError): ADS.read(path)
        finally: shutil.rmtree(d)
        # and the longest of each that may run, does
        d, path = write_file([['sponsor', '', '', 'w' * ADS.TEXT_MAX, 'https://example.org', 'b' * ADS.BY_MAX]])
        try: self.assertEqual(len(ADS.read(path)['sponsors']), 1)
        finally: shutil.rmtree(d)
        self.assertLessEqual(ADS.BY_MAX, ADS.TEXT_MAX, 'who paid may run longer than the advertisement it stands under')


class TestAPageCarriesOneAdvertisementAfterItsContent(unittest.TestCase):
    def test_nothing_to_run_leaves_a_page_as_it_was(self):
        self.assertEqual(ADS.dress(PAGE, OFF, 'index.html'), PAGE)

    def test_googles_script_is_only_on_a_page_the_file_names(self):
        """Once a publisher id was filed the script was to load on every page: the privacy page, where Google forbids
        it, and thousands of pages of drafted text nobody had read. Every page still carries the tag that says whose
        site it is, which loads nothing."""
        tag = f'<meta name="google-adsense-account" content="{CLIENT}">'
        for cfg, name, runs in ((ADSENSE, 'p/a.html', True), (ADSENSE, 'p/b.html', False), (ADSENSE, 'privacy.html', False), (ADSENSE, 'index.html', False),
                                (ADSENSE, 'a.html', False), (VERIFY, 'p/a.html', False), (dict(ADSENSE, slot=''), 'p/a.html', True), (BOTH, 'p/b.html', False)):
            out = ADS.dress(PAGE, cfg, name, '../')
            self.assertIn(tag, out); self.assertLess(out.index(tag), out.index('</head>'))
            self.assertEqual(out.count(f'{ADS.SCRIPT}?client={CLIENT}'), int(runs), (name, cfg['pages']))
            self.assertEqual('adsbygoogle' in out, runs, name)
            if runs: self.assertLess(out.index(ADS.SCRIPT), out.index('</head>'))
            self.assertEqual('<ins ' in out, runs and bool(cfg['slot']), name)
        # nothing is drawn, and nothing narrows the page, where there is neither a unit nor a sponsor
        for cfg, name in ((VERIFY, 'p/a.html'), (dict(ADSENSE, slot=''), 'p/a.html'), (ADSENSE, 'p/b.html')):
            out = ADS.dress(PAGE, cfg, name)
            self.assertNotIn('<aside', out); self.assertNotIn('class="ads"', out)
        # a page named before any publisher id is filed runs nothing
        self.assertEqual(ADS.dress(PAGE, dict(OFF, pages=['p/a.html']), 'p/a.html'), PAGE)

    def test_one_advertisement_after_the_content_under_its_label(self):
        for cfg in (ADSENSE, SPONSOR):
            out = ADS.dress(PAGE, cfg, 'p/a.html', '../')
            self.assertEqual(out.count('<aside class="ad"'), 1)
            self.assertGreater(out.index('<aside class="ad"'), out.index('</main>'), 'the advertisement is inside the content')
            inside = out[out.index('<main'):out.index('</main>')]
            self.assertNotIn('adsbygoogle', inside); self.assertNotIn('class="sp"', inside)
            aside = out[out.index('<aside'):out.index('</aside>')]
            self.assertIn('<body class="ads">', out)
            self.assertEqual(out[out.index('<main'):out.index('</main>')], PAGE[PAGE.index('<main'):PAGE.index('</main>')], 'the content was touched')
            self.assertEqual(out.replace(aside + '</aside>', '').replace(ADS.foot('../'), '').replace(ADS.head(cfg, 'p/a.html'), '').replace('<body class="ads">', '<body>'), PAGE,
                             'dressing a page changed something besides adding the advertising')

    def test_the_label_is_plain_words_and_googles_own_where_the_unit_is_googles(self):
        """Google's rule for its ads: "Publishers may only label Google ads with either 'Advertisements' or 'Sponsored
        Links'", and its guidance warns against a site's own links beside one. The label once read Advertisement with a
        link to the privacy page next to it."""
        for cfg, label in ((ADSENSE, 'Advertisements'), (SPONSOR, 'Advertisement'), (BOTH, 'Advertisements')):
            aside = ADS.unit(cfg, 'p/a.html', '../')
            self.assertEqual(re.findall(r'<p class="adl">(.*?)</p>', aside), [label])
            # what a screen reader says over the advertisement is the label a sighted reader sees over it
            self.assertEqual(re.findall(r'<aside\b[^>]*\baria-label="([^"]*)"', aside), [label])
        self.assertNotIn('<a ', ADS.unit(ADSENSE, 'p/a.html'), 'a link of the site\'s own sits inside the advertisement beside Google\'s unit')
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
        out = ADS.dress(PAGE, ADSENSE, 'p/a.html')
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
            self.assertNotIn('<img', aside, 'who paid reached the page as markup')
            self.assertEqual(re.findall(r'<(\w+)', aside), ['aside', 'p', 'a', 'small'], 'the advertisement holds markup besides its own')
            seen.add(links[0][0])
            self.assertEqual(out, ADS.dress(PAGE, SPONSOR, name), 'the same page drew a different sponsor on a second build')
        self.assertEqual(len(seen), 2, 'the sponsors do not take turns across pages')
        # each cell of the sponsor with markup in it is on a page as the letters typed, so the checks above did not
        # pass on an empty advertisement
        second = next(ADS.unit(SPONSOR, n) for n in ('index.html', 'p/a.html', 'p/b.html', 'p/c.html', 't/x.html') if 'two?' in ADS.unit(SPONSOR, n))
        self.assertIn('>A second sponsor &lt;b&gt;&amp;&lt;/b&gt; co<small>', second)
        self.assertIn('<small>Paid for by Two &amp; Co &lt;img src=x onerror=alert(1)&gt;</small>', second)
        self.assertIn('href="https://example.org/two?a=1&amp;b=2"', second)

    def test_what_a_sponsor_types_in_the_file_reaches_a_page_as_letters(self):
        d, path = write_file([['sponsor', '', '', 'Half <i>price</i> & more', 'https://example.org/x?a=1&b=2', 'A <b>Co</b> & "Sons"']])
        try: aside = ADS.unit(ADS.read(path), 'index.html')
        finally: shutil.rmtree(d)
        self.assertIn('>Half &lt;i&gt;price&lt;/i&gt; &amp; more<small>Paid for by A &lt;b&gt;Co&lt;/b&gt; &amp; &quot;Sons&quot;</small></a>', aside)
        self.assertEqual(re.findall(r'<(\w+)', aside), ['aside', 'p', 'a', 'small'])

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
            for name in ('p/a.html', 'p/b.html', 'privacy.html'):   # the last carries no line at its foot to be known by
                once = ADS.dress(PAGE, cfg, name)
                self.assertNotEqual(once, PAGE); self.assertEqual(ADS.dress(once, cfg, name), once)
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
            with open(os.path.join(d, 'p', 'b.html'), encoding='utf-8') as fh: self.assertNotIn(ADS.SCRIPT, fh.read())
            self.assertIn(ADS.SCRIPT, page)
            # a page named by a name the build did not write, whatever else is filed
            for cfg in (dict(ADSENSE, pages=['p/a.html', 'p/mistyped.html']), dict(OFF, pages=['p/mistyped.html'])):
                with self.assertRaisesRegex(ValueError, 'p/mistyped.html'): ADS.place(d, cfg)
        finally: shutil.rmtree(d)


TOP_PAGE = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Idea Stock Exchange</title><style>body{margin:0}</style></head>'
            '<body><header>How it works</header><main><a href="beliefs/index.html">The beliefs</a></main></body></html>')


class TestTheTopOfTheSitesAddress(unittest.TestCase):
    """An ad network reads ads.txt at the top of a web address and nowhere else, and Google checks the page that
    stands there for its owner tag. The pages are published in a folder (beliefs/) under a top page the build does not
    write, so on an address of the site's own the file would have sat one folder too deep and the top page would not
    have carried the tag. `ads.py top` is run on the published folder, after that page has been copied into it."""

    def site(self):
        d = tempfile.mkdtemp(prefix='ise-ads-top-'); self.addCleanup(shutil.rmtree, d, True)
        os.makedirs(os.path.join(d, 'beliefs'))
        for rel in ('index.html', 'beliefs/index.html'):
            with open(os.path.join(d, rel), 'w', encoding='utf-8') as fh: fh.write(TOP_PAGE if rel == 'index.html' else PAGE)
        return d

    def read(self, d, rel):
        with open(os.path.join(d, rel), encoding='utf-8') as fh: return fh.read()

    def test_a_publisher_id_puts_ads_txt_and_googles_owner_tag_there_and_no_advertisement(self):
        for cfg in (VERIFY, ADSENSE, BOTH):
            d = self.site()
            self.assertEqual(ADS.top(d, cfg), ['ads.txt', 'index.html'])
            self.assertEqual(self.read(d, 'ads.txt'), 'google.com, pub-1234567890123456, DIRECT, f08c47fec0942fa0\n')
            self.assertEqual(self.read(d, 'ads.txt'), ADS.ads_txt(cfg))
            page = self.read(d, 'index.html')
            self.assertIn(f'<meta name="google-adsense-account" content="{CLIENT}">', page)
            self.assertLess(page.index(ADS.OWNER_TAG), page.index('</head>'), 'the tag is not in the head, where Google reads it')
            self.assertNotIn(ADS.SCRIPT, page, 'the script is on a page no line names')
            # the top page has its own styles and none of the site's, so an advertisement there would be unstyled
            for part in ('<aside', 'class="ads"', 'class="adf"', 'adsbygoogle"', 'class="sp"'): self.assertNotIn(part, page)
            self.assertEqual(page.replace(ADS.head(cfg), ''), TOP_PAGE, 'the top page changed in more than its head')
            self.assertEqual(self.read(d, 'beliefs/index.html'), PAGE, 'a page of the built site was touched')
            self.assertEqual(ADS.top(d, cfg), ['ads.txt'], 'a second run added the tag again')
            self.assertEqual(self.read(d, 'index.html'), page)

    def test_with_no_publisher_id_nothing_is_written(self):
        """The publish runs this step every time, so it has to be safe on the file as it ships: no ads.txt to copy,
        and nothing to fail on."""
        for cfg in (OFF, SPONSOR):
            d = self.site()
            self.assertEqual(ADS.top(d, cfg), [])
            self.assertFalse(os.path.exists(os.path.join(d, 'ads.txt')))
            self.assertEqual(self.read(d, 'index.html'), TOP_PAGE)

    def test_a_folder_with_no_top_page_still_gets_ads_txt(self):
        d = tempfile.mkdtemp(prefix='ise-ads-top-'); self.addCleanup(shutil.rmtree, d, True)
        self.assertEqual(ADS.top(d, VERIFY), ['ads.txt'])

    def test_the_command_the_publish_runs_reads_the_file_beside_it(self):
        """Run as the workflow runs it, on a copy of the module beside a file of its own, so the file checked in is
        never the one under test."""
        d = self.site()
        tool = tempfile.mkdtemp(prefix='ise-ads-tool-'); self.addCleanup(shutil.rmtree, tool, True)
        shutil.copy(os.path.join(HERE, 'ads.py'), tool)
        run = lambda *args: subprocess.run([sys.executable, os.path.join(tool, 'ads.py'), *args], capture_output=True, text=True)
        with open(os.path.join(tool, 'ads.csv'), 'w', encoding='utf-8') as fh: fh.write(HEADING + '\n')
        r = run('top', d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(os.path.join(d, 'ads.txt'))); self.assertEqual(self.read(d, 'index.html'), TOP_PAGE)
        with open(os.path.join(tool, 'ads.csv'), 'w', encoding='utf-8') as fh: fh.write(f'{HEADING}\nadsense,{CLIENT},,,,\n')
        r = run('top', d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read(d, 'ads.txt'), 'google.com, pub-1234567890123456, DIRECT, f08c47fec0942fa0\n')
        self.assertIn(f'<meta name="google-adsense-account" content="{CLIENT}">', self.read(d, 'index.html'))
        for args in ((), ('top',), ('place', d), ('top', d, d)):
            self.assertNotEqual(run(*args).returncode, 0, f'{args}: a command that is not the one command was taken')
        with open(os.path.join(tool, 'ads.csv'), 'w', encoding='utf-8') as fh: fh.write(f'{HEADING}\nadsense,ca-pub-12,,,,\n')
        self.assertNotEqual(run('top', d).returncode, 0, 'a publisher id that cannot run did not stop the publish')

    def test_the_publish_workflow_runs_it_on_the_folder_it_publishes(self):
        path = os.path.join(HERE, '..', '..', '.github', 'workflows', 'pages.yml')
        if not os.path.exists(path): self.skipTest('this checkout holds no publish workflow')
        with open(path, encoding='utf-8') as fh: flow = fh.read()
        steps = [flow.find(part) for part in ('render_site.py tools/static-site/ISE_Data_Entry.xlsx _site/beliefs', 'cp index.html _site/index.html',
                                              'python3 tools/static-site/ads.py top _site\n', 'upload-pages-artifact')]
        self.assertNotIn(-1, steps, 'the publish no longer builds into _site/beliefs, copies the top page in, runs ads.py top on _site and uploads it')
        self.assertEqual(steps, sorted(steps), 'ads.py top runs before the top page is in the folder, or after the folder is uploaded')


class TestOnlyTheBuildThatPublishesCarriesAdvertising(unittest.TestCase):
    """The tests that hold the site's own wording read built pages, and a sponsor's sentence on every page would be
    read as the site's: a sponsor line with a dash in it, or the word row, once failed two of them and would have
    stopped a publish over words no rule forbids an advertiser. So a build places advertising only when asked
    (render_site.build's `advertise`), only the command that publishes asks, and no test's build outside this file ever does."""
    WORDS = 'Front row seats at debate night \u2014 Thursdays'

    @classmethod
    def setUpClass(cls):
        import ise_tables as IT, render_site as RS
        cls.RS = RS
        cls.src = tempfile.mkdtemp(prefix='ise-ads-src-')
        pages = [dict(key='a', kind='belief', text='Cities should plant more street trees.', topic='t'),
                 dict(key='r1', kind='claim', text='Trees cool the streets beneath them.', parent='a'),
                 dict(key='r2', kind='claim', text='Trees cost money to water and prune.', parent='a')]
        edges = [dict(page='a', section='argument', side='agree', claim='r1'), dict(page='a', section='argument', side='disagree', claim='r2')]
        IT.write_csv(pages, edges, cls.src, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='')])

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.src, True)

    def built(self, cfg, **how):
        """Every page of a small site built while the advertising file is held to say `cfg`, as {name: html}."""
        out = tempfile.mkdtemp(prefix='ise-ads-out-'); self.addCleanup(shutil.rmtree, out, True)
        site = os.path.join(out, 's')
        real = ADS.read
        ADS.read = lambda path=None: cfg
        try: c, broken = self.RS.build(self.src, site, **how)
        finally: ADS.read = real
        self.assertEqual(broken, [])
        pages = {}
        for folder, _, files in os.walk(site):
            for f in files:
                if not f.endswith('.html'): continue
                with open(os.path.join(folder, f), encoding='utf-8') as fh: pages[os.path.relpath(os.path.join(folder, f), site)] = fh.read()
        return pages, os.path.exists(os.path.join(site, 'ads.txt'))

    def sponsor(self):
        return {'client': '', 'slot': '', 'sponsors': [{'text': self.WORDS, 'link': 'https://example.org/debate', 'by': 'Example Library'}], 'pages': []}

    def test_a_page_that_is_no_belief_claim_or_group_is_refused(self):
        """Every kind of entry has its page under p/, so the shape of a name cannot tell a claim's page from the page
        that argues how much the claim matters. The build knows, and stops before Google's script goes on one."""
        import ise_tables as IT
        src = tempfile.mkdtemp(prefix='ise-ads-src-'); self.addCleanup(shutil.rmtree, src, True)
        pages = [dict(key='a', kind='belief', text='Cities should plant more street trees.', topic='t'),
                 dict(key='r1', kind='claim', text='Trees cool the streets beneath them.', parent='a'),
                 dict(key='imp-r1-a', kind='importance', parent='a', x='r1', y='a', rowkind='reason')]
        IT.write_csv(pages, [dict(page='a', section='argument', side='agree', claim='r1', imp='imp-r1-a')], src,
                     topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='')])
        was, self.src = self.src, src
        try:
            for name in ('p/a.html', 'p/r1.html'):
                pages, _ = self.built({**ADSENSE, 'pages': [name]}, advertise=True)
                self.assertEqual([f for f, h in sorted(pages.items()) if ADS.SCRIPT in h], [name])
            self.assertEqual(ADS.fault({'kind': 'page', 'id': 'p/imp-r1-a.html', 'text': '2026-12-26', 'by': 'A Reader'}), '', 'the name alone gives it away, so this shows nothing')
            with self.assertRaisesRegex(ValueError, 'p/imp-r1-a.html, whose page is of the kind importance'):
                self.built({**ADSENSE, 'pages': ['p/a.html', 'p/imp-r1-a.html']}, advertise=True)
        finally: self.src = was

    def test_a_build_carries_no_advertisement_unless_it_is_asked_to(self):
        for cfg in (self.sponsor(), ADSENSE):
            pages, txt = self.built(cfg)
            self.assertGreater(len(pages), 30, 'the small site was not built, so nothing was checked')
            self.assertFalse(txt, 'a build that was not asked to advertise wrote ads.txt')
            for name, h in pages.items():
                for part in ('<aside class="ad"', '<footer class="adf"', ADS.SCRIPT, 'class="ads"', 'row seats'):
                    self.assertNotIn(part, h, f'{name}: a build that was not asked to advertise carries advertising')

    def test_the_build_asked_to_advertise_dresses_every_page(self):
        pages, _ = self.built(self.sponsor(), advertise=True)
        whole = {n: h for n, h in pages.items() if '</main>' in h}
        self.assertGreater(len(whole), 30)
        for name, h in whole.items():
            self.assertEqual(h.count('<aside class="ad"'), 1, name)
            self.assertIn('Front row seats at debate night \u2014 Thursdays<small>Paid for by Example Library</small>', h, name)
        pages, txt = self.built(ADSENSE, advertise=True)
        self.assertTrue(txt)
        self.assertEqual([n for n, h in pages.items() if 'adsbygoogle' in h], ['p/a.html'], 'Google\'s advertising is not on the one page named, or is on another')
        self.assertIn(f'data-ad-client="{CLIENT}"', pages['p/a.html'])
        self.assertTrue(all(ADS.OWNER_TAG in h for h in pages.values() if '</main>' in h))

    def test_only_the_command_that_publishes_asks(self):
        RS = self.RS
        self.assertIs(inspect.signature(RS.build).parameters['advertise'].default, False, 'a build advertises without being asked, so every test build would')
        tree = tree_of(os.path.join(HERE, 'render_site.py'))
        main = [n for n in tree.body if isinstance(n, ast.If) and ast.unparse(n.test) == "__name__ == '__main__'"]
        self.assertEqual(len(main), 1)
        asks = [ast.unparse(k.value) for n in ast.walk(main[0]) if isinstance(n, ast.Call) and ast.unparse(n.func) == 'build'
                for k in n.keywords if k.arg == 'advertise']
        self.assertEqual(asks, ['True'], 'the command that publishes the site does not ask for the advertising, so none would ever run')
        # and no test asks: a test file that built with advertising on would put a sponsor's words under the word tests
        tests = [f for f in glob.glob(os.path.join(HERE, 'test_*.py')) if os.path.basename(f) != 'test_ads.py']
        self.assertGreater(len(tests), 20)
        for f in tests:
            asked = [n.lineno for n in ast.walk(tree_of(f)) if isinstance(n, ast.Call) and any(k.arg == 'advertise' or k.arg is None for k in n.keywords)
                     and ast.unparse(n.func).split('.')[-1] == 'build']
            self.assertEqual(asked, [], f'{os.path.basename(f)} builds a site with advertising on, or with settings this cannot read')

    def test_the_privacy_page_promises_only_what_the_build_holds(self):
        """Where Google's script runs, and with Auto ads on in the account, Google places advertisements by the
        account's settings, inside a page's content included. The page once promised one
        advertisement to a page and none inside a table whatever was filed, which no build can hold for Google."""
        RS = self.RS
        plain = lambda text: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', text.replace('&rsquo;', "'")))
        for cfg in (OFF, SPONSOR, VERIFY, NAMED):
            notes = dict(RS.ad_notes(cfg)); both = ' '.join(notes.values())
            self.assertTrue(notes['Where it is shown'].startswith('One advertisement to a page: beside the page'))
            self.assertIn('Space beside a page, under a label that says it is advertising', notes['What an advertiser gets'])
            self.assertIn('none sits inside a table or between two reasons', notes['What an advertiser gets'])
            self.assertNotIn('Google', both)
        for cfg, places in ((dict(ADSENSE, slot=''), False), (ADSENSE, True), (BOTH, True)):
            notes = dict(RS.ad_notes(cfg)); both = plain(' '.join(notes.values()))
            self.assertNotIn('none sits inside', both, 'a promise about where Google places its advertisements')
            self.assertNotIn('beside a page', notes['What an advertiser gets'])
            self.assertNotIn('under a label', both, 'a promise about how Google labels what it places')
            self.assertIn("Google's script runs only on pages a person has read, and an entry added since may not have been read yet", both)
            self.assertIn("this site's AdSense settings decide whether Google places advertisements of its own", both)
            self.assertIn('inside the content', both)
            self.assertEqual(notes['Where it is shown'].startswith('This site places at most one advertisement to a page: beside the page'), places)
            self.assertEqual('One advertisement' in both or 'one advertisement' in both, places, 'the id alone draws nothing of the site\'s own')
        for cfg in (OFF, SPONSOR, VERIFY, ADSENSE, BOTH):
            notes = RS.ad_notes(cfg)
            # one template: the same two headings whatever is filed, each a short note
            self.assertEqual([h for h, _ in notes], ['What an advertiser gets', 'Where it is shown'])
            self.assertIn('No advertisement moves a score, the order of a list or what a page says', notes[0][1])
            for _, text in notes: self.assertLessEqual(len(plain(text).split()), 70, text)

    def test_the_pages_say_it_as_the_notes_do(self):
        for cfg in (OFF, self.sponsor(), VERIFY, ADSENSE, NAMED):
            pages, _ = self.built(cfg)
            for head, text in self.RS.ad_notes(cfg):
                self.assertIn(f'<h3>{head}</h3><p>{text}</p>', pages['privacy.html'])
            gets = 'An advertiser buys space on a page and nothing else' if cfg['pages'] and cfg['client'] else 'An advertiser buys space beside a page and nothing else'
            self.assertEqual(gets in pages['about.html'], ADS.on(cfg), 'the answer about advertising is not the one for what is filed')
            self.assertEqual('Does advertising change a score?' in pages['about.html'], ADS.on(cfg))

    def test_the_privacy_page_says_what_google_asks_once_its_advertising_runs(self):
        """Google's publisher policy: a privacy policy must disclose "that third parties may be placing and reading
        cookies on your users' browsers, or using web beacons or IP addresses to collect information as a result of ad
        serving" (support.google.com/publisherpolicies/answer/10437794), with the way out of personalized advertising.
        None of it is said while no page carries Google's advertising, because it would not be true."""
        asked = ('Third-party vendors, including Google, use cookies to serve ads based on', 'third parties may place and read cookies in your browser',
                 'web beacons or your IP address', 'https://www.google.com/policies/privacy/partners/', 'https://business.safety.google/privacy/',
                 'https://www.google.com/settings/ads', 'https://www.aboutads.info/choices/', 'https://support.google.com/adsense/answer/9012903',
                 'account decide how Google asks for your consent', 'keeps some of those under this site&rsquo;s address')
        for cfg, runs in ((OFF, False), (self.sponsor(), False), (VERIFY, False), (NAMED, False), (ADSENSE, True)):
            h = self.built(cfg)[0]['privacy.html']
            for part in asked: self.assertEqual(part in h, runs, (part, cfg['client'], cfg['pages']))
            self.assertEqual('No advertising runs on this site today.' in h, not runs and not cfg['sponsors'])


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
        """Beside the rail the page is moved over and never squeezed. This once looked only for a width in a rule that
        named main, so a right margin of 300 pixels on the page, or padding on the body, narrowed the page with every
        test passing. No browser runs where the site is published, so the rules that place the rail are held to their
        letters, built from the page's own width and the rail's, and nothing outside them may style the page."""
        import render_site as RS
        width = int(re.search(r'(?m)^main\{max-width:(\d+)px', RS.CSS).group(1))
        for rule in re.findall(r'[^{}]*main[^{}]*\{([^}]*)\}', ADS.CSS):
            self.assertNotRegex(rule, r'(?<![-\w])(?:max-)?width\s*:', 'the page is narrowed to make room for the advertisement')
        at = ADS.CSS.index('@media')
        own = re.findall(r'([^{}]+)\{', ADS.CSS[:at])
        self.assertTrue(own)
        for sel in own: self.assertRegex(sel, r'^\.adf?\b', f'{sel!r}: a rule below the rail\'s widths styles something besides the advertisement')
        self.assertEqual(ADS.CSS[at:ADS.CSS.index('@media print')],
                         f'@media screen and (min-width:{ADS.RAIL_AT}px){{body.ads{{position:relative;--rail:{ADS.RAIL}px;'
                         f'--edge:calc((100% - {width}px - var(--rail) - 20px) / 2)}}'
                         'body.ads>main,body.ads>.adf{margin-left:var(--edge);margin-right:0}'
                         f'body.ads>.ad{{position:absolute;top:20px;left:calc(var(--edge) + {width + 20}px);width:var(--rail);max-width:none;margin:0;padding:0}}}}'
                         f'@media screen and (min-width:{ADS.WIDE_AT}px){{body.ads{{--rail:{ADS.WIDE}px}}}}',
                         'the rules that put the rail beside the page changed: measure the page at both widths before changing this')
        # at the foot of a narrower page the advertisement and its line are as wide as the page and no wider
        for sel in ('.ad', '.adf'): self.assertIn(f'{sel}{{max-width:{width}px;margin:0 auto', ADS.CSS)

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
    SCORERS = ('score_reference', 'tally', 'outcome', 'evidence', 'confidence', 'sensitivity', 'reasonrank', 'similarity', 'integrity',
               'engagement', 'ise_tables', 'market', 'views', 'score_rules', 'publish', 'predictions')

    def test_an_import_is_read_however_it_is_spelled(self):
        """The checks below stand on these three readers, so each is tried on what it has to catch. `import ads` was once
        the only spelling looked for, and `__import__('ads')`, which a module in this folder uses for another module,
        went through inside a scorer."""
        for src, want in (('import ads', {'ads'}), ('import os, ads as A', {'os', 'ads'}), ('from ads import read', {'ads'}),
                          ('from . import ads', {'ads'}), ('def f():\n    import ads.x', {'ads'}),
                          ("A = __import__('ads').read()", {'ads'}), ("import importlib\nA = importlib.import_module('ads')", {'importlib', 'ads'}),
                          ("from importlib import import_module as im, import_module\nA = import_module(name='ads')", {'importlib', 'ads'}),
                          ("E = sorted(__import__('evidence').ESIW)", {'evidence'}), ("H = __import__('html.parser').parser", {'html'}),
                          ("n = 'a' + 'ds'\nA = __import__(n)", {'?'}), ("A = __import__('a' + 'ds')", {'?'}), ('A = __import__(*names)', {'?'})):
            self.assertEqual(imports(ast.parse(src)), want, src)
        for src in ("open(os.path.join(d, 'ads' + '.csv'))", "sys.modules['ads']", "getattr(RS, 'ADS')", "c.__dict__['_ads']", "runpy.run_path('../ads.py')",
                    "open(d + '/ads.csv')", "ADS.unit(cfg, name)", "RS.ADS.read()", "RS.ads_of(c)", "c._ads", "from render_site import ADS", "from render_site import ads_of as f",
                    "import render_site\nx = render_site.ADS"):
            self.assertTrue(reaches_for_the_advertising(ast.parse(src)), src)
        for src in ("note = 'Realtor ads that list tree cover'", "x = 'heads'", "N.HEADS.items()", "loads = 1", "import render_site as RS\nRS.build(a, b)"):
            self.assertEqual(reaches_for_the_advertising(ast.parse(src)), [], src)
        tree = ast.parse('import ads as ADS\nT = ADS.PRIVACY\nADS.place(outdir, ads_of(c), c, corpus=c)\nu = ADS\ngetattr(u, "unit")(cfg)\nN.HEADS.items()')
        self.assertEqual(uses_of(tree, 'ADS'), ({'PRIVACY'}, {('place', ('outdir', 'ads_of(c)', 'c'), (('corpus', 'c'),))}, 1))

    def test_nothing_but_the_page_builder_imports_the_advertising(self):
        files = [f for f in glob.glob(os.path.join(HERE, '**', '*.py'), recursive=True) if os.path.basename(f) != 'ads.py']
        self.assertGreater(len(files), 40, 'the modules were not found, so nothing was checked')
        for name in self.SCORERS + ('intake', 'marks', 'wars', 'site_api', 'exchanges'):
            self.assertIn(os.path.join(HERE, name + '.py'), files)
        for f in files:
            rel = os.path.relpath(f, HERE)
            with open(f, encoding='utf-8') as fh: src = fh.read()
            tree = ast.parse(src)
            # a name this file cannot read is refused everywhere, the page builder included: it could be any module
            self.assertNotIn('?', imports(tree), f'{rel} imports a module by a name that is worked out when it runs')
            if rel in self.MAY_IMPORT: continue
            self.assertNotIn('ads', imports(tree), f'{rel} imports the advertising')
            self.assertNotRegex(src, r'ads\.csv|\bADS\.', f'{rel} reads the advertising')
            self.assertEqual(reaches_for_the_advertising(tree), [], f'{rel} reaches for the advertising')

    def test_the_module_imports_nothing_of_the_sites_and_opens_no_table(self):
        own = {os.path.splitext(os.path.basename(f))[0] for f in glob.glob(os.path.join(HERE, '*.py'))}
        path = os.path.join(HERE, 'ads.py')
        self.assertEqual(imports(path), {'csv', 'datetime', 'html', 'io', 'os', 're', 'sys', 'zlib'}, 'ads.py imports something new: if it is a module of the site, the wall is down')
        self.assertFalse(imports(path) & own)
        tree = tree_of(path)
        named = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        files = {m for text in named for m in re.findall(r'[\w./-]+\.(?:csv|xlsx|json|sqlite|db)\b', text)}
        self.assertEqual(files, {'ads.csv'}, 'ads.py names a file besides its own')
        self.assertNotRegex(' '.join(named), r'\bcontent/', 'ads.py names the folder the tables are in')

    def test_at_run_time_no_scorer_loads_the_advertising(self):
        """What the syntax checks cannot see is what a module does when it runs, so each scorer is loaded in a process
        of its own and the modules that came with it are read. A fresh process, because this one has loaded both."""
        code = ('import sys; sys.path.insert(0, sys.argv[1])\n'
                'for m in sys.argv[2:]: __import__(m)\n'
                'print(len(sys.argv[2:]), sorted(m for m in sys.modules if m in ("ads", "render_site")))')
        r = subprocess.run([sys.executable, '-c', code, HERE, *self.SCORERS], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-600:])
        self.assertEqual(r.stdout.strip(), f'{len(self.SCORERS)} []', 'loading the scorers loaded the advertising, or the page builder that places it')

    def test_at_run_time_the_module_loads_nothing_of_the_sites_and_opens_no_file_of_theirs(self):
        """Every public function of ads.py is run in a process of its own, on a site in a folder elsewhere, with Python
        told to report each file opened. The only module of this folder it may load is itself and the only files of
        this folder it may open are its own two, however a name was put together."""
        code = r"""
import os, shutil, sys, tempfile
here = sys.argv[1]; sys.path.insert(0, here)
opened, watching = [], [True]
def hook(event, args):
    if watching[0] and event == 'open' and isinstance(args[0], (str, bytes)): opened.append(os.path.realpath(os.fsdecode(args[0])))
sys.addaudithook(hook)
before = set(sys.modules)
import ads
unit = {'client': 'ca-pub-1234567890123456', 'slot': '1234567890', 'sponsors': [], 'pages': ['p/a.html']}
sponsor = {'client': '', 'slot': '', 'sponsors': [{'text': 'w', 'link': 'https://example.org', 'by': 'b'}], 'pages': []}
page = '<html><head></head><body><main></main></body></html>'
d = tempfile.mkdtemp(prefix='ise-ads-run-')
try:
    os.makedirs(os.path.join(d, 'p'))
    for rel in ('index.html', 'p/a.html'):
        with open(os.path.join(d, rel), 'w') as fh: fh.write(page)
    ads.read(); ads.fault({'kind': 'sponsor'})
    for cfg in (unit, sponsor):
        ads.on(cfg); ads.google_on(cfg, 'p/a.html'); ads.head(cfg, 'p/a.html'); ads.unit(cfg, 'index.html'); ads.foot(); ads.ads_txt(cfg); ads.dress(page, cfg, 'index.html')
        ads.place(d, cfg); ads.top(d, cfg)
finally:
    watching[0] = False
    shutil.rmtree(d)
own = {os.path.splitext(f)[0] for f in os.listdir(here) if f.endswith('.py')}
print(sorted((set(sys.modules) - before) & own))
root = os.path.realpath(here) + os.sep
print(sorted({p[len(root):] for p in opened if p.startswith(root) and '__pycache__' not in p}))
"""
        # run from a folder that is not the site's, so a file named without its folder is not found by luck
        away = tempfile.mkdtemp(prefix='ise-ads-away-')
        try: r = subprocess.run([sys.executable, '-c', code, HERE], capture_output=True, text=True, cwd=away)
        finally: shutil.rmtree(away)
        self.assertEqual(r.returncode, 0, r.stderr[-600:])
        loaded, files = r.stdout.strip().splitlines()
        self.assertEqual(loaded, "['ads']", 'ads.py loaded a module of the site')
        self.assertIn(files, ("['ads.csv']", "['ads.csv', 'ads.py']"), 'ads.py opened a file of the site besides its own')

    def test_the_page_builder_hands_the_advertising_no_score(self):
        """Every use the builder makes of ads.py, read from its syntax: the two words it reads off the module, and each
        call with every argument it passes, which are the file's own settings and the folder the site was written to.
        A score, a table or a page's record passed in, in any position or by any name, would be the way a number could
        reach an advertisement. So would the module under another name, so any other use of its name is refused. This
        once read the first argument of each call and nothing else."""
        tree = tree_of(os.path.join(HERE, 'render_site.py'))
        attrs, calls, other = uses_of(tree, 'ADS')
        self.assertEqual(other, 0, 'the page builder hands the advertising module on, or uses it under another name')
        self.assertEqual(attrs, {'CSS', 'PRIVACY'}, 'the page builder reads something new off the advertising module')
        self.assertEqual(calls, {('on', ('ads_of(c)',), ()), ('place', ('outdir', 'ads_of(c)'), ()), ('read', (), ())},
                         'the page builder calls the advertising in a new way: check what it hands over')
        # one way in: the import at the top, and no other spelling of it
        self.assertEqual([(a.name, a.asname) for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names if a.name.split('.')[0] == 'ads'], [('ads', 'ADS')])
        self.assertEqual([n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and (n.module or '').split('.')[0] == 'ads'], [])
        self.assertNotIn('?', imports(tree))
        by_name = [n.args[0].value for n in ast.walk(tree) if isinstance(n, ast.Call) and n.args and isinstance(n.args[0], ast.Constant)
                   and (n.func.id if isinstance(n.func, ast.Name) else getattr(n.func, 'attr', '')) in BY_NAME]
        self.assertNotIn('ads', by_name, 'the page builder imports the advertising a second way')
        # the settings are kept on the build under one name, which only the function that reads them touches
        kept = lambda n: (isinstance(n, ast.Attribute) and n.attr == '_ads') or (isinstance(n, ast.Constant) and n.value == '_ads')
        keeps = [f.name for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) for n in ast.walk(f) if kept(n)]
        self.assertEqual(set(keeps), {'ads_of'}, 'something besides ads_of reads or sets the advertising settings kept on the build')
        self.assertEqual(sum(1 for n in ast.walk(tree) if kept(n)), len(keeps))
        # and the other way round: the settings are read where the site says what advertising runs (the privacy page and
        # one answer on the about page) and where the finished pages are dressed. A function that works out a score, an
        # order or what a card lists and asked for them would be a number reading the advertising.
        inside = {}
        for f in ast.walk(tree):
            if isinstance(f, (ast.FunctionDef, ast.Lambda)):
                for n in ast.walk(f):
                    if isinstance(n, ast.Name) and n.id == 'ads_of': inside.setdefault(n, getattr(f, 'name', 'a lambda'))
        asks = [n for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == 'ads_of']
        self.assertEqual(len(asks), len(inside), 'the advertising settings are read outside any function')
        self.assertEqual(set(inside.values()), {'faq', 'render_privacy', 'build'}, 'a new part of the page builder reads the advertising settings: check it is no score')
        # the module's name as a string would be a way round all of the above (sys.modules, getattr, a path to its file)
        names = sorted((f.name, n.value) for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) for n in ast.walk(f)
                       if isinstance(n, ast.Constant) and isinstance(n.value, str) and ITS_NAME.fullmatch(n.value))
        self.assertEqual(names, [('ads_of', '_ads'), ('render_privacy', 'ads')], 'the page builder names the advertising module or its file in a string')
        self.assertEqual(len(names), sum(1 for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and ITS_NAME.fullmatch(n.value)))


if __name__ == '__main__':
    unittest.main()
