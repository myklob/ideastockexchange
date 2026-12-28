"""Tests for the page of the site's goals (goals.py, shown as goals.html).

The owner, December 2026, set nine goals that "could be developed independently but eventually work together as parts of
the larger Collaborative Reasoning Tech project". The page is what somebody needs to pick up one part: each goal in the
owner's words, whether it is built, where it is, what a program reads, the code, what it depends on and what is left.
"""
import ast, csv, html, os, re, shutil, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ise_tables as IT
import render_site as RS
import goals as G
import issues as ISSUES
from test_engagement import tables

ROOT = os.path.dirname(os.path.dirname(HERE))
TEXT = re.compile(r'<[^>]+>')
def plain(s): return re.sub(r'\s+', ' ', html.unescape(TEXT.sub(' ', s))).strip()


class TheContent(unittest.TestCase):
    def test_the_owners_nine_goals_are_all_here_in_his_order(self):
        said = ('Automating conflict resolution', 'Automating cost-benefit analysis', 'Starting a political party', 'A video game where your character',
                'Integrating with Kalshi and Polymarket', 'PageRank-style scoring algorithm', 'Grouping arguments that express the same basic idea',
                'logical validity from empirical verification', 'If X were true, would it strengthen or weaken Y?')
        self.assertEqual(len(G.GOALS), len(said))
        for g, words in zip(G.GOALS, said): self.assertIn(words, plain(g['goal']), g['key'])

    def test_every_goal_says_what_is_built_and_is_tied_to_the_others_by_name(self):
        self.assertEqual(len(set(G.KEYS)), len(G.KEYS)); self.assertEqual(len(set(G.NAME.values())), len(G.KEYS))
        for g in G.GOALS:
            self.assertIn(g['standing'], (G.BUILT, G.PART, G.NOT), g['key'])
            self.assertTrue(g['built'].endswith('.') and g['where'] and g['reads'], g['key'])
            self.assertNotIn(g['key'], g['uses'], 'a goal depends on itself')
            for k in g['uses']: self.assertIn(k, G.KEYS, g['key'])
            if g['standing'] != G.NOT: self.assertTrue(g['code'], f'{g["key"]} is built and names no code')
            for p in g['code']: self.assertTrue(os.path.exists(os.path.join(ROOT, p)), f'{g["key"]}: {p} is not in the repository')

    def test_a_goal_that_is_not_finished_has_a_task_and_its_task_names_it(self):
        named = {k for r in RS.read_tasks() for k in r['goals']}
        for g in G.GOALS:
            if g['standing'] != G.BUILT: self.assertIn(g['key'], named, f'{g["name"]} is not finished and no task says what is left')
        for words, keys in G.LEFT:
            self.assertTrue(keys.split() and set(keys.split()) <= set(G.KEYS), f'{words!r} is tied to {keys!r}, which is not a goal')
        self.assertEqual(len({w for w, _ in G.LEFT}), len(G.LEFT), 'a task is tied twice')

    def test_a_task_taken_off_the_list_stops_nothing(self):
        was = G.LEFT
        try:
            G.LEFT = [('Build a thing nobody listed', 'game'), ('Argue a thing', 'linkage conflict')]
            self.assertEqual(G.of('Argue a thing here.'), ['conflict', 'linkage']); self.assertEqual(G.of('Another task.'), [])
        finally: G.LEFT = was

    def test_it_states_facts_in_plain_words(self):
        for g in G.GOALS:
            said = ' '.join([plain(g['built']), g['name']] + [plain(x[1]) for x in g['where'] + g['reads']])
            self.assertNotRegex(said, r'[\u2013\u2014]', g['key'])
            self.assertNotRegex(said.lower(), r'\b(rows?|corpus|readout|provenance|epistemic|heuristic|semantic|superior|unlike any|best|better)\b', g['key'])
            self.assertNotRegex(plain(g['built']), r'\b\d[\d,]{2,}\b', f'{g["key"]} holds a count that goes stale')

    def test_no_scorer_reads_the_goals(self):
        """The page describes the scores and none of them reads it."""
        read = 0
        for name in ('score_reference', 'evidence', 'confidence', 'tally', 'sensitivity', 'reasonrank', 'similarity', 'integrity', 'outcome'):
            with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: tree = ast.parse(fh.read())
            got = {a.name.split('.')[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
            got |= {(n.module or '').split('.')[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
            self.assertNotIn('goals', got, name); read += 1
        self.assertEqual(read, 9)


class ThePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = tempfile.mkdtemp(prefix='goals-src-')
        pages, edges = tables()
        IT.write_csv(pages, edges, cls.src, topics=[])
        with open(ISSUES.path(cls.src), 'w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, ISSUES.COLS); w.writeheader()
            w.writerow(dict(issue='City trees', page=next(p['key'] for p in pages if p['kind'] == 'belief'), since='2026-12-01', exchange='polymarket',
                            address='https://polymarket.com/event/trees', title='More trees?', closes='2031-01-01', volume='2500000', read='2026-12-02'))
        cls.out = tempfile.mkdtemp(prefix='goals-out-')
        cls.site = os.path.join(cls.out, 's')
        cls.c, cls.broken = RS.build(cls.src, cls.site)
        cls.page, cls.tasks, cls.about, cls.home = (cls.read(n) for n in (G.PAGE, 'tasks.html', 'about.html', 'index.html'))

    @classmethod
    def read(cls, name):
        with open(os.path.join(cls.site, name), encoding='utf-8') as fh: return fh.read()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.src); shutil.rmtree(cls.out)

    def _section(self, ident):
        m = re.search(rf'<section\b[^>]*id="{ident}"[^>]*>(.*?)</section>', self.page, re.S)
        self.assertIsNotNone(m, ident)
        return m.group(1)

    def test_the_list_gives_each_goal_its_words_its_standing_and_its_part_of_the_page(self):
        body = self._section('goals')
        rows = re.findall(r'<tr\b[^>]*>(.*?)</tr>', body[body.index('<tbody'):], re.S)
        self.assertEqual(len(rows), len(G.GOALS)); self.assertGreater(len(rows), 0)
        for row, g in zip(rows, G.GOALS):
            for cell in (g['name'], g['goal'], g['standing']): self.assertIn(plain(cell), plain(row))
            self.assertRegex(row, rf'<a\b[^>]*href="#{g["key"]}"')
            self.assertIn(plain(g['built']), plain(self._section(g['key'])))

    def test_what_is_left_of_a_goal_is_the_task_lists_own_words(self):
        shown = 0
        for r in RS.read_tasks():
            for k in G.KEYS:
                (self.assertIn if k in r['goals'] else self.assertNotIn)(r['task'], plain(self._section(k)))
            shown += len(r['goals'])
            self.assertNotIn(r['start'][:60], html.unescape(self.page), 'where a session starts is shown to the visitor')
        self.assertGreater(shown, len(G.GOALS))
        self.assertRegex(self.tasks, rf'<a\b[^>]*href="{G.PAGE}#linkage"[^>]*>{re.escape(G.NAME["linkage"])}</a>')

    def test_every_file_it_names_was_written(self):
        checked = 0
        key = self.c.key[sorted(self.c.beliefs)[0]]
        for g in G.GOALS:
            for address, holds in g['reads']:
                self.assertIn(f'<code>{html.escape(address)}</code>', self._section(g['key']))
                for part in [address] + re.findall(r'\b(?:data|api/v1)/[\w.-]+\.\w+', holds):
                    if part == 'data/markets.csv' and not self.c.markets: continue
                    self.assertTrue(os.path.exists(os.path.join(self.site, part.replace('{key}', key))), f'{part} is named and was not written')
                    checked += 1
        self.assertGreater(checked, len(G.GOALS))

    def test_a_link_says_the_heading_of_what_it_opens(self):
        """The method page heads two of its rules with a bold run-in and not a heading, so its links are held only to exist."""
        opened = 0
        for g in G.GOALS:
            for address, words in g['where']:
                if address.startswith('{'): continue
                where, _, part = address.partition('#')
                target = self.read(where)
                if part: self.assertRegex(target, rf'(?<![\w-])id="{re.escape(part)}"', address)
                heads = [plain(h) for h in re.findall(r'<h[1-4]\b[^>]*>(.*?)</h[1-4]>', target, re.S)]
                if address == 'method.html#wars': continue
                self.assertIn(plain(words), heads, address); opened += 1
        self.assertGreater(opened, 2 * len(G.GOALS))

    def test_it_is_headed_as_every_link_to_it_reads_and_no_link_on_it_is_dead(self):
        self.assertIn(f'<h1>{G.TITLE}</h1>', self.page); self.assertIn(f'<title>{G.TITLE}</title>', self.page)
        for name, page in (('about.html', self.about), ('index.html', self.home), ('tasks.html', self.tasks), ('builders.html', self.read('builders.html'))):
            self.assertRegex(page, rf'<a\b[^>]*href="{re.escape(G.PAGE)}"[^>]*>{G.TITLE}\b', name)
        self.assertFalse(self.broken, self.broken[:5])

    def test_a_line_with_nothing_in_it_is_left_off(self):
        self.assertNotRegex(self.page, r'<div class="src">\s*</div>')
        self.assertNotIn('Where it is argued</strong>', self._section('markets'), 'an empty line is announced')

    def test_the_page_shows_first_and_explains_at_its_foot(self):
        first, foot = self.page.index('<table'), self.page.index('id="about"')
        self.assertLess(first, foot)
        self.assertNotRegex(self.page[:first], r'<p\b(?![^>]*class="(deck|kind|crumb)")[^>]*>', 'a paragraph before the first table')


if __name__ == '__main__': unittest.main()
