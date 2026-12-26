"""Tests for the one list of every algorithm and process that promotes good ideas or demotes bad ones (algorithms.csv,
shown as algorithms.html).

The owner, December 2026: "I would like one complete list somewhere of all the the algorithms or processes we use to
promote good ideas and punish bad ideas. The laws that agree / disagree, argument stability score, popularity, time on
the page, # of contributions, other ways of measuring effort." A measure that is not used is on the list too, and says so.
"""
import ast, csv, html, os, re, shutil, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ise_tables as IT
import render_site as RS
from test_engagement import tables

ROOT = os.path.dirname(os.path.dirname(HERE))
TEXT = re.compile(r'<[^>]+>')
def plain(s): return re.sub(r'\s+', ' ', html.unescape(TEXT.sub(' ', s))).strip()
def sources(r): return [x.strip() for x in r['source'].split(';') if x.strip()]


class TheList(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.rows = RS.read_algorithms()

    def test_everything_the_owner_named_is_on_it(self):
        named = ' | '.join(f'{r["name"]} {r["also"]} {r["looks"]}' for r in self.rows).lower()
        for words in (r'laws? that agree', r'laws? that disagree|contradicting laws', r'stability', r'popular', r'time (spent )?on (the|a) page',
                      r'contributions?', r'effort'):
            self.assertRegex(named, words)
        self.assertEqual({r['part'] for r in self.rows}, {k for k, _ in RS.RANKING_PARTS}, 'a part of the page has nothing in it')

    def test_what_is_used_here_is_shown_by_a_file_of_the_published_site(self):
        """A rule said to run on the site has to name the file of the site that runs it, and every file named has to exist."""
        live = 0
        for r in self.rows:
            for p in sources(r):
                self.assertTrue(os.path.exists(os.path.join(ROOT, p)), f'{r["name"]}: {p} is not in the repository')
            if r['used'] in ('scores', 'site'):
                live += 1
                self.assertTrue([p for p in sources(r) if p.startswith(('tools/static-site/', '.github/workflows/'))], f'{r["name"]} is said to be used and names no file of the site')
            if r['used'] == 'app':
                self.assertTrue([p for p in sources(r) if p.startswith(('src/', 'prisma/'))], f'{r["name"]} is said to run in the app and names no file of it')
        self.assertGreater(live, 40)

    def test_attention_and_money_are_never_said_to_move_a_score(self):
        """Votes, visits, engagement and money move no score here (CLAUDE.md), so no line in those parts may say one does."""
        read = 0
        for r in self.rows:
            if r['part'] in ('popularity', 'people', 'games', 'effort') and r['used'] == 'scores':
                self.assertNotRegex(r['looks'].lower(), r'\b(votes?|visits?|views?|time on|money|bets?|stakes?|reputation)\b', r['name'])
            read += 1
        self.assertGreater(read, 40)

    def test_it_is_written_in_plain_words(self):
        for r in self.rows:
            # the other names are names people used for it elsewhere ("Decision Leverage"), so only their dashes are held
            self.assertNotRegex(r['also'], r'[\u2013\u2014]', r['name'])
            said = ' '.join(r[k] for k in ('name', 'looks', 'raises', 'lowers', 'moves', 'note'))
            self.assertNotRegex(said, r'[\u2013\u2014]', r['name'])
            self.assertNotRegex(said, r'\w+\.(py|ts|tsx|csv|md)\b|\b\w+_\w+\b|[<>{}]', r['name'])
            self.assertNotRegex(said.lower(), r'\b(rows?|corpus|readout|provenance|epistemic|heuristic|semantic|unlike any|leverage[sd]?|utili[sz]e|algorithmic firewall)\b', r['name'])
            for k in ('looks', 'raises', 'lowers', 'note'):
                if r[k]: self.assertTrue(r[k].endswith('.'), f'{r["name"]}: {k} does not end in a full stop')
                self.assertLessEqual(len(r[k].split()), 45, f'{r["name"]}: {k} runs on')

    def test_a_line_that_could_not_be_shown_stops_the_build(self):
        good = dict(self.rows[0])
        bad = [dict(good, part='nowhere'), dict(good, used='maybe'), dict(good, name=''), dict(good, source=''), dict(good, raises='', lowers=''),
               dict(good, used='scores', moves=''), dict(good, used='site', moves='Score'), dict(good, used='design', moves='', note='')]
        d = tempfile.mkdtemp(prefix='algorithms-')
        try:
            path = os.path.join(d, 'a.csv')
            def put(rows):
                with open(path, 'w', newline='', encoding='utf-8') as fh:
                    w = csv.DictWriter(fh, RS.RANKING_COLS); w.writeheader(); w.writerows(rows)
                return path
            self.assertEqual(len(RS.read_algorithms(put([good]))), 1)
            for b in bad:
                with self.assertRaises(ValueError): RS.read_algorithms(put([b]))
            with self.assertRaises(ValueError): RS.read_algorithms(put([good, good]))
        finally: shutil.rmtree(d)

    def test_no_scorer_reads_the_list(self):
        read = 0
        for name in ('score_reference', 'evidence', 'confidence', 'tally', 'sensitivity', 'reasonrank', 'similarity', 'integrity', 'outcome'):
            with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: src = fh.read()
            ast.parse(src)
            self.assertNotIn('algorithms.csv', src, name); read += 1
        self.assertEqual(read, 9)


class ThePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = tempfile.mkdtemp(prefix='algorithms-src-')
        pages, edges = tables()
        IT.write_csv(pages, edges, cls.src, topics=[])
        cls.out = tempfile.mkdtemp(prefix='algorithms-out-')
        cls.site = os.path.join(cls.out, 's')
        cls.c, cls.broken = RS.build(cls.src, cls.site)
        cls.rows, cls.page = RS.read_algorithms(), cls.read(RS.RANKING_PAGE)

    @classmethod
    def read(cls, name):
        with open(os.path.join(cls.site, name), encoding='utf-8') as fh: return fh.read()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.src); shutil.rmtree(cls.out)

    def test_every_measure_is_under_its_part_with_what_it_does_and_whether_it_is_used(self):
        shown = 0
        for k, head in RS.RANKING_PARTS:
            m = re.search(rf'<section\b[^>]*id="{k}"[^>]*>(.*?)</section>', self.page, re.S)
            self.assertIsNotNone(m, k)
            body = m.group(1)
            self.assertIn(head, plain(re.search(r'<h2\b[^>]*>(.*?)</h2>', body, re.S).group(1)))
            got = re.findall(r'<tr\b[^>]*>(.*?)</tr>', body[body.index('<tbody'):], re.S)
            want = [r for r in self.rows if r['part'] == k]
            self.assertEqual(len(got), len(want), k)
            for cell, r in zip(got, want):
                said = plain(cell)
                for words in (r['name'], r['looks'], r['raises'], r['lowers'], r['moves'], r['note'], RS.RANKING_USED[r['used']]):
                    self.assertIn(plain(html.escape(words)), said, r['name'])
                shown += 1
            self.assertRegex(self.page, rf'<ul class="toc">.*?<a\b[^>]*href="#{k}"')
        self.assertEqual(shown, len(self.rows))

    def test_a_measures_link_opens_a_part_of_the_site_that_exists(self):
        opened = 0
        for r in self.rows:
            if not r['address']: continue
            where, _, part = r['address'].partition('#')
            target = self.read(where)
            if part: self.assertRegex(target, rf'(?<![\w-])id="{re.escape(part)}"', r['name'])
            opened += 1
        self.assertGreater(opened, 30)
        self.assertEqual([b for b in self.broken if RS.RANKING_PAGE in str(b)], [])

    def test_the_page_is_reached_from_where_a_reader_would_look(self):
        link = rf'<a\b[^>]*href="{RS.RANKING_PAGE}"[^>]*>{re.escape(RS.RANKING_TITLE)}'
        for name in ('index.html', 'about.html', 'lists.html', 'goals.html', 'method.html'):
            self.assertRegex(self.read(name), link, name)
        self.assertRegex(self.page, rf'<h1\b[^>]*>{re.escape(RS.RANKING_TITLE)}</h1>')


if __name__ == '__main__': unittest.main()
