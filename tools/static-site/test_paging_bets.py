"""The betting list and the predictions list are shown a hundred at a time, and Next reaches every prediction
(render_site.render_bets, render_predictions, flow_parts).

Both lists are read in parts (overdue, coming due, later, no date yet, settled), and the parts flow across the files
in their order: a part cut at the end of one file carries on at the top of the next under its own heading, marked as
continued. These build the small tables test_views uses, with predictions added to every part, and LIST_PER set to 2
so the cuts fall inside and between parts.
"""
import os, re, shutil, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ise_tables as IT
import market as M
import predictions as PRED
from test_paging import follow
from test_views import corpus, text

LEDGER = (','.join(M.STAKE_COLS) + '\n'
          'q7,u1,bet,agree,30,,14,2026-10-02\n'
          'q4,u2,bet,agree,20,,16,2026-10-03\n')


def predictions_corpus():
    """test_views.corpus() with a prediction in every part: two overdue, one checkable now (coming due), three later
    besides the one it has (q4 listed on both beliefs, so the betting list shows it once and the predictions list
    twice), one with no date and one whose outcome is recorded, and a bet on two of them."""
    d = corpus()
    pages, edges = IT.read_csv(d)[:2]
    topics = IT.read_topics(d)
    new = [('q1', 'a', 'agree', 'The city will publish a street heat map.', 'By January 31, 2020; the city heat map'),
           ('q2', 'b', 'agree', 'The parks department will pave two parks.', 'By March 31, 2021; the parks report'),
           ('q3', 'a', 'disagree', 'Watering costs will exceed the tree budget.', 'Checkable now; the city budget'),
           ('q4', 'a', 'agree', 'Tree cover will reach a third of the city.', 'By December 31, 2040; the canopy survey'),
           ('q5', 'b', 'agree', 'Paved parks will hold more summer events.', 'By June 30, 2035; the events calendar'),
           ('q6', 'a', 'agree', 'Heat illness visits will fall on planted blocks.', 'When the next hospital report is out; the hospital report'),
           ('q7', 'a', 'agree', 'The first planted blocks will read cooler.', 'By December 31, 2025; the city heat map')]
    for key, belief, side, words, deadline in new:
        pages.append(dict(key=key, kind='claim', text=words, parent=belief))
        edges.append(dict(page=belief, section='prediction', side=side, claim=key, deadline=deadline))
    edges.append(dict(page='b', section='prediction', side='disagree', claim='q4', deadline='By December 31, 2040; the canopy survey'))
    pages += [dict(key='o1', kind='claim', text='The 2025 heat map shows the first planted blocks cooler.', parent='q7', etype='statistics', erq='3', erp='100'),
              dict(key='o2', kind='claim', text='The parks department reports the same drop in 2025.', parent='q7', etype='record', erq='2', erp='100')]
    edges += [dict(page='q7', section='evidence', side='agree', claim='o1', source='City heat map, 2025', extra='tag: test.came-true'),
              dict(page='q7', section='evidence', side='agree', claim='o2', source='Parks report, 2025', extra='tag: test.came-true')]
    IT.write_csv(pages, edges, d, topics=topics)
    with open(M.path_of(d), 'w') as fh: fh.write(LEDGER)
    return d


ROW = re.compile(r'<tr><td class="t"><a href="p/([^"]+)">.*?On <a href="p/([^"]+)">', re.S)


def readable(h):
    """What a reader sees of a page: its words, without the script."""
    return text(re.sub(r'<script\b.*?</script>', ' ', h, flags=re.S))


class Built(unittest.TestCase):
    PER = 2

    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.RS, cls.was = RS, RS.LIST_PER
        RS.LIST_PER = cls.PER
        try:
            cls.src, cls.out = predictions_corpus(), tempfile.mkdtemp(prefix='paging-bets-')
            cls.c, cls.broken = RS.build(cls.src, cls.out)
        finally:
            RS.LIST_PER = cls.was
        cls.tr = PRED.tracker(cls.c)

    @classmethod
    def tearDownClass(cls):
        for d in (cls.src, cls.out): shutil.rmtree(d, ignore_errors=True)

    def files(self, first):
        return follow(self.out, first)

    def expected(self, first):
        """Every prediction the single page listed, in its order: on the betting list one pool per prediction in each
        part, overdue to settled; on the predictions list every listing, overdue, coming due, settled, later, undated."""
        c = self.c
        if first == 'bets.html':
            out = []
            for k in ('overdue', 'soon', 'later', 'undated', 'resolved'):
                seen = set()
                for r in self.tr[k]:
                    if r['page'] in seen: continue
                    seen.add(r['page']); out.append((c.href(r['page']), c.href(r['belief'])))
            return out
        return [(c.href(r['page']), c.href(r['belief'])) for k in ('overdue', 'soon', 'resolved', 'later', 'undated') for r in self.tr[k]]


class TestBothListsAreCutAndNothingIsDropped(Built):

    def test_the_fixture_has_a_prediction_in_every_part_and_one_listed_twice(self):
        for k in ('overdue', 'soon', 'later', 'undated', 'resolved'):
            self.assertTrue(self.tr[k], f'the fixture has nothing {k}, so the cut is not tested across every part')
        later = [self.c.key[r['page']] for r in self.tr['later']]
        self.assertEqual(later.count('q4'), 2, 'q4 is not listed by both beliefs, so one pool per prediction is not tested')

    def test_next_reaches_every_prediction_once_and_no_file_holds_more_than_per(self):
        for first in ('bets.html', 'predictions.html'):
            files = self.files(first)
            self.assertGreaterEqual(len(files), 4, f'{first} was not cut, so nothing here is tested')
            seen = []
            for name, h in files:
                rows = ROW.findall(h)
                self.assertTrue(rows, f'{name} lists nothing')
                self.assertLessEqual(len(rows), self.PER, f'{name} holds more than a file of the list may')
                seen += rows
            self.assertEqual(seen, self.expected(first), f'following Next from {first} does not list every prediction once, in order')
        self.assertEqual(self.broken, [])

    def test_the_betting_list_shows_one_pool_for_a_prediction_two_beliefs_list(self):
        q4 = self.c.href(self.c.tabs['q4'])
        bets = [p for _, h in self.files('bets.html') for p, _ in ROW.findall(h)]
        preds = [p for _, h in self.files('predictions.html') for p, _ in ROW.findall(h)]
        self.assertEqual((bets.count(q4), preds.count(q4)), (1, 2))

    def test_files_are_named_for_the_list_and_previous_leads_back(self):
        for first, stem in (('bets.html', 'bets'), ('predictions.html', 'predictions')):
            names = [n for n, _ in self.files(first)]
            self.assertEqual(names, [f'{stem}.html'] + [f'{stem}-{i}.html' for i in range(2, len(names) + 1)])
            back, name = [], names[-1]
            while name:
                back.append(name)
                with open(os.path.join(self.out, name), encoding='utf-8') as fh: m = re.search(r'<a rel="prev" href="([^"]+)"', fh.read())
                name = m.group(1) if m else None
            self.assertEqual(back, names[::-1], f'Previous from the last file of {first} does not lead back through every file')

    def test_every_file_has_a_pager_above_and_under_its_list(self):
        for first in ('bets.html', 'predictions.html'):
            for name, h in self.files(first):
                navs = [m.start() for m in re.finditer(r'<nav class="pager"', h)]
                self.assertEqual(len(navs), 2, name)
                self.assertLess(navs[0], h.find('<section'), f'{name}: the first pager is not above the list')
                self.assertLess(navs[0], h.find('<table'), f'{name}: the first pager is not above the list')
                end = h.find('<section class="about"')
                last = max(h.rfind('</table>', 0, end), h.rfind('<p class="empty">', 0, end))
                if 'id="accounts"' in h: last = h.rfind('</table>', 0, h.find('<section id="accounts"'))
                self.assertGreater(navs[1], last, f'{name}: the second pager is not under the list')
                self.assertLess(navs[1], end)
                self.assertIn('aria-label="Pages of this list, at its foot"', h[navs[1]:end])

    def test_a_part_cut_at_the_end_of_a_file_carries_on_under_its_own_heading(self):
        files = dict(self.files('bets.html'))
        starts = [n for n, h in files.items() if '<section id="later">' in h]
        goes_on = [n for n, h in files.items() if '<section><h2><span>Later, continued</span></h2>' in h]
        self.assertEqual(len(starts), 1, 'the part does not start on exactly one file')
        self.assertTrue(goes_on, 'the fixture no longer cuts Later across files, so this tests nothing')
        names = list(files)
        self.assertTrue(all(names.index(n) > names.index(starts[0]) for n in goes_on), 'a part is continued before it starts')
        for n in goes_on: self.assertNotIn('id="later"', files[n], f'{n} carries the id of a part that starts on another file')
        preds = dict(self.files('predictions.html'))
        self.assertTrue(any('Later, continued' in h for h in preds.values()))

    def test_every_part_is_shown_once_with_its_heading_where_it_starts(self):
        for first, keys in (('bets.html', ('overdue', 'soon', 'later', 'undated', 'settled')),
                            ('predictions.html', ('overdue', 'soon', 'resolved', 'later', 'undated'))):
            files = self.files(first)
            order = []
            for name, h in files:
                for k in re.findall(r'<section id="([a-z]+)">', h):
                    if k in keys: order.append(k)
            self.assertEqual(order, list(keys), f'{first}: the parts do not each start once, in order')

    def test_every_link_into_a_part_of_the_list_lands(self):
        for first in ('bets.html', 'predictions.html'):
            files = dict(self.files(first))
            checked = 0
            for name, h in files.items():
                for href in re.findall(r'href="((?:bets|predictions)(?:-\d+)?\.html)?#([a-z]+)"', h):
                    target = href[0] or name
                    if target not in files: continue
                    self.assertIn(f'id="{href[1]}"', files[target], f'{name} links {href[0]}#{href[1]}, which is not on that file')
                    checked += 1
            self.assertGreaterEqual(checked, 5 * len(files), f'{first}: the line of counts does not link every part from every file')

    def test_the_counts_are_the_same_on_every_file(self):
        for first in ('bets.html', 'predictions.html'):
            facts = {readable(re.search(r'<p class="facts">.*?</p>', h, re.S).group(0)) for _, h in self.files(first)}
            self.assertEqual(len(facts), 1, f'{first}: the files of one list give different counts')

    def test_the_accounts_close_the_last_file_of_the_betting_list(self):
        files = self.files('bets.html')
        held = [n for n, h in files if '<section id="accounts">' in h]
        self.assertEqual(held, [files[-1][0]], 'the accounts are not on the last file alone')
        self.assertIn('Paid out: 30 to the side that said it would happen.', files[-1][1])

    def test_a_later_file_names_its_part_and_keeps_the_head_and_foot(self):
        for first, title, crumb in (('bets.html', 'Betting', 'Betting'), ('predictions.html', 'Predictions', 'Predictions')):
            files = self.files(first)
            self.assertIn(f'<title>{title}</title>', files[0][1])
            self.assertIn(f'<h1>{title}</h1>', files[0][1])
            for i, (name, h) in enumerate(files[1:], 2):
                self.assertIn(f'<title>{title}: Predictions, page {i}</title>', h)
                self.assertIn(f'<a href="{first}">{crumb}</a>', h, f'{name} does not lead back to where the list opens')
                # the trail ends at the file the list opens on, so the heading says which part of the list this is
                self.assertIn(f'<h1>{title}: Predictions, page {i}</h1>', h)
                self.assertIn('<p class="deck">', h)
                self.assertIn('<section class="about" id="about">', h, f'{name} lost the notes at the foot')
                self.assertIn('Built from revision', h)
            if first == 'bets.html':
                for name, h in files[1:]:
                    self.assertIn('<a href="bets.html" class="on">Betting</a>', h, f'{name} does not carry the line that joins the views')

    def test_a_file_shows_first_and_explains_at_its_foot(self):
        for first in ('bets.html', 'predictions.html'):
            for name, h in self.files(first):
                i = h.index('</h1>') + 5
                top = h[i:min(x for x in (h.find('<section', i), h.find('<table', i), h.find('<div', i), h.find('<ul', i)) if x >= 0)]
                rest = re.sub(r'<p class="(?:deck|views|facts)"[^>]*>.*?</p>', '', top, flags=re.S)
                self.assertEqual(text(rest).strip(), '', f'{name} has more than a line and its counts above the list')

    def test_the_words_stay_plain(self):
        for first in ('bets.html', 'predictions.html'):
            for name, h in self.files(first):
                words = readable(h)
                self.assertNotRegex(words, r'(?i)\brows?\b|\bprint(?:s|ed)?\b|\bcorpus\b', name)
                self.assertNotIn('—', h, f'{name} uses an em dash')


class TestFlowingParts(unittest.TestCase):

    def setUp(self):
        import render_site as RS
        self.RS, self.was = RS, RS.LIST_PER
        RS.LIST_PER = 2

    def tearDown(self):
        self.RS.LIST_PER = self.was

    def test_parts_flow_in_order_and_an_empty_part_sits_after_the_part_before_it(self):
        pages, where = self.RS.flow_parts('x', 'Exes', '', [('a', [1, 2, 3]), ('b', []), ('c', [4]), ('d', [])])
        self.assertEqual([p['file'] for p in pages], ['x.html', 'x-2.html'])
        self.assertEqual([p['parts'] for p in pages], [[('a', [1, 2], False)], [('a', [3], True), ('b', [], False), ('c', [4], False), ('d', [], False)]])
        self.assertEqual(where, {'a': 'x.html', 'b': 'x-2.html', 'c': 'x-2.html', 'd': 'x-2.html'})

    def test_an_empty_first_part_and_an_empty_list_still_open_on_the_first_file(self):
        pages, where = self.RS.flow_parts('x', 'Exes', '', [('a', []), ('b', [1, 2, 3])])
        self.assertEqual(pages[0]['parts'], [('a', [], False), ('b', [1, 2], False)])
        self.assertEqual(pages[1]['parts'], [('b', [3], True)])
        pages, where = self.RS.flow_parts('x', 'Exes', '', [('a', []), ('b', [])])
        self.assertEqual([(p['file'], p['parts']) for p in pages], [('x.html', [('a', [], False), ('b', [], False)])])
        self.assertEqual(self.RS.pager(pages, 0), '', 'a list with nothing in it is given a pager')


class TestAListThatFitsOneFile(unittest.TestCase):
    """The same tables with the usual hundred to a file: each list is the one page it always was."""

    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.src, cls.out = predictions_corpus(), tempfile.mkdtemp(prefix='paging-bets-one-')
        cls.c, cls.broken = RS.build(cls.src, cls.out)

    @classmethod
    def tearDownClass(cls):
        for d in (cls.src, cls.out): shutil.rmtree(d, ignore_errors=True)

    def test_one_file_with_no_pager_and_every_part_on_it(self):
        self.assertEqual(self.broken, [])
        written = os.listdir(self.out)
        for stem, keys in (('bets', ('overdue', 'soon', 'later', 'undated', 'settled', 'accounts')),
                           ('predictions', ('overdue', 'soon', 'resolved', 'later', 'undated'))):
            self.assertEqual([f for f in written if re.fullmatch(stem + r'-\d+\.html', f)], [], f'{stem}.html was cut though it fits on one file')
            with open(os.path.join(self.out, stem + '.html'), encoding='utf-8') as fh: h = fh.read()
            self.assertNotIn('<nav class="pager"', h)
            self.assertNotIn('continued', h)
            for k in keys: self.assertIn(f'<section id="{k}">', h)
            for k in keys[:5]: self.assertIn(f'href="#{k}"', h, f'{stem}.html: the count of {k} does not link it')


if __name__ == '__main__':
    unittest.main()
