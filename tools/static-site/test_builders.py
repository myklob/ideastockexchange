"""Tests for the page for people who build other argument tools (builders.py, shown as builders.html).

The owner, December 2026, forwarding a note from a builder in the Collaborative Reasoning Tech community who found the
site "a bit hard to read through": "Can you update the site to explain our overlap to people like Joel?" The page
answers the questions that community's table of projects asks of every tool, lines that community's terms up with this
site's names, and lists every file a program can read. It states facts and links; it never says this site is better.
"""
import html, os, re, shutil, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ise_tables as IT
import render_site as RS
import builders as B
from test_engagement import tables

TEXT = re.compile(r'<[^>]+>')


class TheContent(unittest.TestCase):
    def test_every_question_term_and_file_is_filled_in(self):
        for asked, head, answer, more in B.QUESTIONS:
            for cell in (asked, head, answer): self.assertTrue(cell.strip(), head)
            self.assertTrue(more, f'{head} links no longer account')
        for theirs, here, same, note, href in B.TERMS:
            for cell in (theirs, here, note, href): self.assertTrue(cell.strip(), theirs)
            self.assertIn(same, (B.SAME, B.CLOSE, B.DIFFERS))
        for address, holds in B.FILES:
            self.assertTrue(address.strip() and holds.strip(), address)
        listed = {r['name'] for r in RS.read_similar()}
        for who, theirs, here, same, note, href in B.WORDS:
            for cell in (who, theirs, here, note, href): self.assertTrue(cell.strip(), theirs)
            self.assertIn(same, (B.SAME, B.CLOSE, B.DIFFERS), theirs)
            self.assertTrue(note.endswith('.'), theirs)
            self.assertIn(who, listed, f'{theirs}: {who} is not a name on the list of similar efforts')
        self.assertEqual(len({(w[0], w[1]) for w in B.WORDS}), len(B.WORDS), 'a word is listed twice for one tool')
        self.assertGreater(len({w[0] for w in B.WORDS}), 2, 'the words of fewer than three tools')
        self.assertGreater(len({w[3] for w in B.WORDS}), 2, 'every word has the same standing: nobody looked')
        for who, today, left in B.PROJECTS:
            self.assertIn(who, listed, f'{who} is not a name on the list of similar efforts')
            for cell in (today, left): self.assertTrue(cell.strip().endswith('.'), who)
        self.assertEqual({p[0] for p in B.PROJECTS}, {w[0] for w in B.WORDS}, 'a project has words and no way to work with it, or the reverse')
        self.assertEqual(len({p[0] for p in B.PROJECTS}), len(B.PROJECTS), 'a project is listed twice')
        self.assertEqual(len({q[1] for q in B.QUESTIONS}), len(B.QUESTIONS), 'a question is answered twice')
        self.assertEqual(len({t[0] for t in B.TERMS}), len(B.TERMS), 'a term is listed twice')
        for group, theirs, standing, note, href in B.INTERESTS:
            for cell in (group, theirs, note): self.assertTrue(cell.strip(), theirs)
            self.assertIn(standing, (B.BUILT, B.PART, B.NOT), theirs)
            self.assertTrue(note.endswith('.'), theirs)
            self.assertIn(href.partition('#')[0], B.NAMES, f'{theirs}: the link has no words')
        self.assertEqual(len({i[1] for i in B.INTERESTS}), len(B.INTERESTS), 'an interest is listed twice')
        self.assertGreater(len({i[2] for i in B.INTERESTS}), 2, 'every interest has the same standing: nobody looked')

    def test_it_states_facts_and_never_ranks_this_site_above_another(self):
        said = ' '.join([q[2] for q in B.QUESTIONS] + [t[3] for t in B.TERMS] + [w[4] for w in B.WORDS] + [' '.join(p[1:]) for p in B.PROJECTS] + [f[1] for f in B.FILES]
                        + [i[3] for i in B.INTERESTS])
        said = html.unescape(TEXT.sub(' ', said))
        self.assertNotRegex(said, r'[\u2013\u2014]', 'a dash')
        better = re.findall(r'[^.]*\bbetter\b[^.]*\.', said)
        self.assertTrue(better, 'the Kialo answer should say where better is argued')
        for sentence in better: self.assertRegex(sentence, r'argued', sentence)
        self.assertNotRegex(said.lower(), r'\b(superior|unlike any|the only site|best tool|outperform)', 'a boast')

    def test_no_answer_holds_a_count_of_the_sites_pages(self):
        for name, words in [(q[1], q[2]) for q in B.QUESTIONS] + [(i[1], i[3]) for i in B.INTERESTS]:
            self.assertNotRegex(html.unescape(words), r'\b\d[\d,]{2,}\b', f'{name} holds a number that goes stale')


class ThePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = tempfile.mkdtemp(prefix='builders-src-')
        pages, edges = tables()
        # A linkage page with one objection on it, so some entry on the site names one: without it, the check below that
        # every page an entry names was written had nothing to run on.
        pages += [dict(key='l', kind='linkage', parent='b',
                       text='Fewer cyclists killed on Denver streets is a reason to build protected bike lanes on every arterial street.'),
                  dict(key='lo', kind='claim', parent='l',
                       text='Most cyclists killed in Denver are killed on streets that are not arterial streets.')]
        edges[0]['link'] = 'l'
        edges.append(dict(page='l', section='argument', side='disagree', claim='lo'))
        IT.write_csv(pages, edges, cls.src, topics=[])
        cls.out = tempfile.mkdtemp(prefix='builders-out-')
        cls.site = os.path.join(cls.out, 's')
        cls.c, cls.broken = RS.build(cls.src, cls.site)
        def read(name):
            with open(os.path.join(cls.site, name), encoding='utf-8') as fh: return fh.read()
        cls.page, cls.about, cls.home = read(B.PAGE), read('about.html'), read('index.html')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.src); shutil.rmtree(cls.out)

    def _section(self, ident):
        m = re.search(rf'<section\b[^>]*id="{ident}"[^>]*>(.*?)</section>', self.page, re.S)
        self.assertIsNotNone(m, ident)
        return m.group(1)

    def test_every_question_is_answered_on_the_page_in_the_files_order(self):
        body = self._section('questions')
        heads = [html.unescape(h) for h in re.findall(r'<strong>(.*?)</strong>', body, re.S)]
        self.assertEqual(heads, [html.unescape(q[1]) for q in B.QUESTIONS])
        text = html.unescape(TEXT.sub(' ', body))
        for q in B.QUESTIONS: self.assertIn(html.unescape(TEXT.sub(' ', q[2])), text)

    def test_every_term_is_beside_this_sites_name_for_it(self):
        body = self._section('terms')
        rows = re.findall(r'<tr\b[^>]*>(.*?)</tr>', body[body.index('<tbody'):], re.S)
        self.assertEqual(len(rows), len(B.TERMS)); self.assertGreater(len(rows), 0)
        for row, (theirs, here, same, note, href) in zip(rows, B.TERMS):
            text = html.unescape(TEXT.sub(' ', row))
            for cell in (theirs, here, same, note): self.assertIn(html.unescape(cell), text)
            self.assertRegex(row, rf'<a\b[^>]*href="{re.escape(html.escape(href))}"')

    def test_every_other_tools_word_is_beside_this_sites_name_for_it_under_the_tool_that_uses_it(self):
        """The owner, December 2026, of six other projects: "Track what words I should be using instead". Each word is
        one a named tool uses, the tool's name is a link to it that leaves the site, and the word sits beside this
        site's name for the same thing with whether the two mean the same."""
        body = self._section('words')
        rows = re.findall(r'<tr\b[^>]*>(.*?)</tr>', body[body.index('<tbody'):], re.S)
        self.assertEqual(len(rows), len(B.WORDS)); self.assertGreater(len(rows), 0)
        listed = {r['name']: r['address'] for r in RS.read_similar()}
        for row, (who, theirs, here, same, note, href) in zip(rows, B.WORDS):
            text = html.unescape(TEXT.sub(' ', row))
            for cell in (who, theirs, here, same, note): self.assertIn(html.unescape(TEXT.sub(' ', cell)), text, theirs)
            self.assertRegex(row, rf'<a\b[^>]*href="{re.escape(html.escape(href))}"', theirs)
            out = re.search(r'<a\b[^>]*href="([^"]+)"[^>]*target="_blank"[^>]*>(.*?)</a>', row, re.S)
            self.assertIsNotNone(out, theirs)
            self.assertEqual((html.unescape(out.group(1)), html.unescape(out.group(2))), (listed[who], who))

    def test_each_project_says_what_works_today_and_every_file_it_names_was_written(self):
        """The owner, the same day: "search these projects for ways we could integrate our efforts, merge, share resources".
        A project's name leaves the site for its own address, and a file the table says a project can open is there."""
        body = self._section('projects')
        rows = re.findall(r'<tr\b[^>]*>(.*?)</tr>', body[body.index('<tbody'):], re.S)
        self.assertEqual(len(rows), len(B.PROJECTS)); self.assertGreater(len(rows), 0)
        listed = {r['name']: r['address'] for r in RS.read_similar()}
        key = next(self.c.key[b] for b in sorted(self.c.beliefs) if os.path.exists(os.path.join(self.site, 'p', self.c.key[b] + '.html')))
        named = 0
        for row, (who, today, left) in zip(rows, B.PROJECTS):
            self.assertIn(f'href="{html.escape(listed[who])}"', row, who)
            for cell in (today, left): self.assertIn(cell, row, who)
            for path in re.findall(r'<code>(.*?)</code>', row, re.S):
                self.assertTrue(os.path.exists(os.path.join(self.site, path.replace('{key}', key))), f'{who}: {path} was not written')
                named += 1
        self.assertGreater(named, 0)

    def test_every_interest_is_on_the_page_with_where_the_site_stands_and_a_link_that_says_what_it_opens(self):
        """The community's own list, option by option, each with whether it is built here (Yes, In part or No), one sentence and a link.
        The link's words are the heading of the page it opens, so NAMES cannot drift from the pages."""
        body = self._section('interests')
        rows = re.findall(r'<tr\b[^>]*>(.*?)</tr>', body[body.index('<tbody'):], re.S)
        self.assertEqual(len(rows), len(B.INTERESTS)); self.assertGreater(len(rows), 0)
        opened = 0
        for row, (group, theirs, standing, note, href) in zip(rows, B.INTERESTS):
            text = html.unescape(TEXT.sub(' ', row))
            for cell in (group, theirs, standing, note): self.assertIn(html.unescape(cell), text, theirs)
            link = re.search(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', row, re.S)
            if link is None: continue
            where = link.group(1).partition('#')[0]
            target = self.page if not where else None
            if where and os.path.exists(os.path.join(self.site, where)):
                with open(os.path.join(self.site, where), encoding='utf-8') as fh: target = fh.read()
            self.assertIsNotNone(target, f'{theirs}: {where} was not written')
            heads = [html.unescape(TEXT.sub('', h)).strip() for h in re.findall(r'<h[12]\b[^>]*>(.*?)</h[12]>', target, re.S)]
            says = html.unescape(link.group(2))
            self.assertTrue(any(h == says or h.endswith(': ' + says) for h in heads), f'{theirs}: the link says {says!r}, which heads nothing on {where or B.PAGE}')
            opened += 1
        self.assertGreater(opened, len(rows) // 2)

    def test_what_a_program_can_read_comes_before_the_long_table_of_interests(self):
        """A builder comes for the files. The interests table is the longest on the page, so it goes last."""
        at = [self.page.index(f'id="{i}"') for i in ('questions', 'terms', 'words', 'projects', 'files', 'interests')]
        self.assertEqual(at, sorted(at))

    def test_who_marked_which_interest_is_not_on_the_page(self):
        """The list of interests is that community's; how each member marked it is theirs and is not this site's to show."""
        text = html.unescape(TEXT.sub(' ', self._section('interests')))
        self.assertNotRegex(text, r'\b(Focus|Very interested|Slightly interested|Uninterested|Concerned)\b')
        self.assertNotRegex(text, r'@|\b\d+ of \d+\b')

    def test_every_file_it_names_is_a_file_the_build_wrote(self):
        body = self._section('files')
        named = [html.unescape(a) for a in re.findall(r'<code>(.*?)</code>', body, re.S)]
        self.assertEqual(named, [f[0] for f in B.FILES])
        key = next(self.c.key[b] for b in sorted(self.c.beliefs) if os.path.exists(os.path.join(self.site, 'p', self.c.key[b] + '.html')))
        checked = 0
        for address, holds in B.FILES:
            for part in [address] + re.findall(r'\b(?:data|api/v1)/[\w.-]+\.\w+', html.unescape(holds)):
                path = os.path.join(self.site, part.replace('{key}', key))
                self.assertTrue(os.path.exists(path), f'{part} is named and was not written')
                checked += 1
        self.assertGreaterEqual(checked, len(B.FILES))

    def test_a_pages_file_lists_what_is_filed_on_it_by_address_and_the_figures_add_up(self):
        """What the page tells a program to do: walk a belief's tree from file to file. Each entry names a file that was
        written, and the entries counted on a side add up to what the same file says that side weighs."""
        import json
        walked = entries = named = 0
        for pid, key in self.c.key.items():
            path = os.path.join(self.site, 'p', key + '.json')
            if not os.path.exists(path): continue
            with open(path, encoding='utf-8') as fh: page = json.load(fh)
            for up in page['listed_on']: self.assertTrue(os.path.exists(os.path.join(self.site, 'p', up + '.json')), (key, up))
            if self.c.kind(pid) not in ('belief', 'claim'): continue
            walked += 1
            for e in page['entries']:
                entries += 1
                self.assertIn(e['section'], ('reasons', 'evidence', 'predictions'))
                self.assertIn(e['side'], ('for', 'against'))
                self.assertTrue(e['text'].strip())
                if e['page'] is not None:
                    self.assertTrue(os.path.exists(os.path.join(self.site, 'p', e['page'] + '.json')), (key, e['page']))
                    with open(os.path.join(self.site, 'p', e['page'] + '.json'), encoding='utf-8') as fh: below = json.load(fh)
                    self.assertIn(key, below['listed_on'], f'{e["page"]} does not say {key} lists it')
                for name in ('linkage_page', 'importance_page', 'uniqueness_page'):
                    if e[name] is None: continue
                    named += 1
                    self.assertTrue(os.path.exists(os.path.join(self.site, 'p', e[name] + '.json')), (key, e[name]))
            says = page['counting_every_reason']
            for side, total in (('for', says['weight_for']), ('against', says['weight_against'])):
                got = sum(e['total_score'] for e in page['entries'] if e['side'] == side and e['counted'])
                self.assertAlmostEqual(got, total, places=4, msg=f'{key}: the entries {side} add up to {got}, the page says {total}')
        self.assertGreater(walked, 3); self.assertGreater(entries, 3)
        self.assertGreater(named, 0, 'no entry named a linkage, importance or uniqueness page')

    def test_only_a_belief_or_claims_file_holds_entries(self):
        """A linkage page's reasons are not counted the way a belief's are, so its file does not say they are."""
        import json
        from test_score_rules import PAGES, EDGES, TOPIC
        src, out = tempfile.mkdtemp(prefix='builders-src-'), tempfile.mkdtemp(prefix='builders-out-')
        try:
            IT.write_csv(PAGES, EDGES, src, topics=TOPIC)
            c, _ = RS.build(src, os.path.join(out, 's'))
            seen = set()
            for pid, key in c.key.items():
                path = os.path.join(out, 's', 'p', key + '.json')
                if not os.path.exists(path): continue
                with open(path, encoding='utf-8') as fh: page = json.load(fh)
                counted = c.kind(pid) in ('belief', 'claim'); seen.add(counted)
                self.assertEqual('entries' in page, counted, key)
            self.assertEqual(seen, {True, False}, 'the tables hold no page of the other kind, so nothing was compared')
        finally: shutil.rmtree(src); shutil.rmtree(out)

    def test_it_is_headed_as_every_link_to_it_reads_and_no_link_on_it_is_dead(self):
        t = B.TITLE
        self.assertIn(f'<h1>{t}</h1>', self.page); self.assertIn(f'<title>{t}</title>', self.page)
        for name, page in (('about.html', self.about), ('index.html', self.home)):
            self.assertRegex(page, rf'<a\b[^>]*href="{re.escape(B.PAGE)}"[^>]*>{re.escape(t)}</a>', name)
        self.assertFalse(self.broken, self.broken[:5])

    def test_the_page_shows_first_and_explains_at_its_foot(self):
        first, foot = self.page.index('<table'), self.page.index('id="about"')
        self.assertLess(first, foot)
        self.assertNotRegex(self.page[:first], r'<p\b(?![^>]*class="(deck|kind|crumb)")[^>]*>', 'a paragraph before the first table')


if __name__ == '__main__': unittest.main()
