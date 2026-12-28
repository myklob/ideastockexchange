"""A list is shown a hundred at a time, and Next reaches every item (render_site.chain, pager, list_head).

These build the small set of tables test_views uses, with LIST_PER set to 2 so every cut happens on a handful of rows.
Each list page that is cut has its own module beside this one, test_paging_<list>.py, built the same way.
"""
import os, re, shutil, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_views import corpus


def follow(folder, first):
    """Every file of a cut list as (name, html), in order, read as a reader without scripts reads it: from its first
    file, following Next until a file has none."""
    out, name = [], first
    while name and name not in [n for n, _ in out]:
        with open(os.path.join(folder, name), encoding='utf-8') as fh: h = fh.read()
        out.append((name, h))
        m = re.search(r'<a rel="next" href="([^"]+)"', h)
        name = m.group(1) if m else None
    return out


class Small(unittest.TestCase):
    """The small tables built with a list cut every PER items."""
    PER = 2

    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.RS, cls.was = RS, RS.LIST_PER
        RS.LIST_PER = cls.PER
        try:
            cls.src, cls.out = corpus(), tempfile.mkdtemp(prefix='paging-out-')
            cls.c, cls.broken = RS.build(cls.src, cls.out)
        finally:
            RS.LIST_PER = cls.was

    @classmethod
    def tearDownClass(cls):
        for d in (cls.src, cls.out): shutil.rmtree(d, ignore_errors=True)

    def page(self, name):
        with open(os.path.join(self.out, name), encoding='utf-8') as fh: return fh.read()


class TestChain(unittest.TestCase):

    def setUp(self):
        import render_site as RS
        self.RS = RS

    def test_a_list_is_cut_every_per_items_and_each_group_opens_on_a_file_of_its_own(self):
        pages = self.RS.chain([{'stem': 'x', 'name': 'Exes', 'rows': list(range(5)), 'order': 'biggest first', 'tag': 1},
                               {'stem': 'x-why', 'name': 'Whys', 'rows': []},
                               {'stem': 'x-y', 'name': 'Wyes', 'rows': ['a']}], per=2)
        self.assertEqual([p['file'] for p in pages], ['x.html', 'x-2.html', 'x-3.html', 'x-y.html'], 'an empty group wrote a file')
        self.assertEqual([p['rows'] for p in pages], [[0, 1], [2, 3], [4], ['a']])
        self.assertEqual([(p['n'], p['of'], p['first'], p['total']) for p in pages], [(1, 3, 1, 5), (2, 3, 3, 5), (3, 3, 5, 5), (1, 1, 1, 1)])
        self.assertEqual(pages[0]['tag'], 1, 'a key the caller gave a group is not carried onto its files')
        self.assertEqual([p['group'] for p in pages], [0, 0, 0, 2])

    def test_per_is_read_when_a_list_is_cut(self):
        was = self.RS.LIST_PER
        try:
            self.RS.LIST_PER = 3
            self.assertEqual(len(self.RS.chain([{'stem': 'x', 'name': 'X', 'rows': range(7)}])), 3)
        finally:
            self.RS.LIST_PER = was

    def test_the_pager_says_where_a_reader_is_and_leads_on_through_every_group(self):
        pages = self.RS.chain([{'stem': 'x', 'name': 'Exes', 'rows': list(range(5)), 'order': 'biggest first'},
                               {'stem': 'x-y', 'name': 'Wyes', 'rows': ['a']}], per=2)
        first, mid, last_x, y = (self.RS.pager(pages, i) for i in range(4))
        self.assertIn('<b>Exes 1 to 2</b> of 5, biggest first', first)
        self.assertNotIn('rel="prev"', first, 'the first file leads back to something')
        self.assertIn('<a rel="next" href="x-2.html">Next &rarr;</a>', first)
        self.assertIn('<a rel="prev" href="x.html">&larr; Previous</a>', mid)
        self.assertIn('<strong aria-current="page">2</strong>', mid)
        self.assertIn('<a rel="next" href="x-y.html">Next: Wyes &rarr;</a>', last_x, 'Next does not run on into the next group by its name')
        self.assertIn('<a rel="prev" href="x-3.html">&larr; Exes</a>', y)
        self.assertNotIn('rel="next"', y)
        self.assertEqual(self.RS.pager(self.RS.chain([{'stem': 'x', 'name': 'X', 'rows': [1]}]), 0), '',
                         'a list that fits on one file is given a pager with nowhere to go')

    def test_the_numbers_skip_the_far_pages_of_a_long_list(self):
        pages = self.RS.chain([{'stem': 'x', 'name': 'X', 'rows': range(40)}], per=2)
        h = self.RS.pager(pages, 9)
        shown = [int(n) for n in re.findall(r'>(\d+)</(?:a|strong)>', h)]
        self.assertEqual(shown, [1, 8, 9, 10, 11, 12, 20])
        self.assertEqual(h.count('&hellip;'), 2)

    def test_a_later_file_names_its_part_and_leads_back_to_where_the_list_opens(self):
        pages = self.RS.chain([{'stem': 'bets', 'name': 'Predictions', 'rows': range(5)}], per=2)
        self.assertIn('<title>Betting</title>', self.RS.list_head(pages, 0, 'Betting', 'Betting'))
        later = self.RS.list_head(pages, 2, 'Betting', 'Betting')
        self.assertIn('<title>Betting: Predictions, page 3</title>', later)
        # the trail stops at the page above, which for a later file is where the list opens
        self.assertIn('<a href="bets.html">Betting</a></em></p>', later)
        self.assertNotIn('<strong>', later)
        self.assertEqual(self.RS.list_title(pages, 2, 'Betting'), 'Betting: Predictions, page 3')
        self.assertEqual(self.RS.list_title(pages, 0, 'Betting'), 'Betting')
        self.assertIn('<h1>Betting: Predictions, page 3</h1>', self.RS.list_h1(pages, 2, 'Betting'))

    def test_a_later_file_of_a_view_is_still_that_view(self):
        nav = self.RS.view_nav('bets-2.html')
        self.assertIn('<a href="bets.html" class="on">Betting</a>', nav)
        self.assertNotIn('<strong>', nav)
        part = self.RS.view_nav('motives-3.html')
        self.assertIn('<a href="resolve.html" class="on">Conflict resolution</a>', part)
        self.assertIn('<a href="motives.html" class="on">Interests</a>', part, 'a later file of a part of a view loses the line of parts')


class TestOneWorkIsNamedInTheSingular(unittest.TestCase):
    def test_a_kind_of_work_has_a_word_for_one_of_it(self):
        """The list of images said "every images and cartoon, with its reading, is in the list by title" (December 2026)."""
        import render_site as RS
        got = {RS.plural_kind(h): RS.one_of(RS.plural_kind(h)) for _, h in RS.KINDS_OF_WORK}
        odd = {'images and cartoons': 'image or cartoon', 'studies': 'study'}
        for many, one in got.items(): self.assertEqual(one, odd.get(many, many[:-1]))
        for many in odd: self.assertIn(many, got)
        self.assertEqual(got['books'], 'book')


class TestTheScoresListOnASmallSite(Small):

    def test_next_reaches_every_page_once_and_no_file_holds_more_than_per(self):
        files = follow(self.out, 'all.html')
        self.assertGreater(len(files), 3, 'the small tables were not cut, so nothing here is tested')
        seen = []
        for name, h in files:
            rows = re.findall(r'<tr><td class="u"[^>]*>[^<]*</td><td class="t"><a href="p/([^"]+)"', h)
            self.assertLessEqual(len(rows), self.PER, f'{name} holds more than a file of the list may')
            seen += rows
        self.assertEqual(sorted(seen), sorted(self.c.href(p) for p in self.c.specs))
        self.assertEqual(self.broken, [])

    def test_every_file_has_a_pager_above_and_under_its_list(self):
        for name, h in follow(self.out, 'all.html'):
            self.assertEqual(len(re.findall(r'<nav class="pager"', h)), 2, name)


if __name__ == '__main__':
    unittest.main()
