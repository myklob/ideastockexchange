"""Tests for the Engagement score (engagement.py): how much is filed beneath a page, which decides what the home
page may show and nothing else.

Worked out by hand on a corpus of a few pages, then checked on a build: the home page lists no page under the bar,
each page shows its own Engagement score, and no module that computes a score reads it.
"""
import os, re, shutil, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import engagement as EN
import ise_tables as IT


def tables():
    """One belief with four reasons. The first reason has three entries beneath it, one of them argued a level down;
    the others have none."""
    pages = [dict(key='b', kind='belief', text='Denver should build protected bike lanes on every arterial street.'),
             dict(key='r1', kind='claim', text='Protected bike lanes cut the number of cyclists killed on Denver streets.', parent='b'),
             dict(key='r2', kind='claim', text='Protected bike lanes take street parking away from Denver shops.', parent='b'),
             dict(key='r3', kind='claim', text='Protected bike lanes slow emergency vehicles on Denver arterial streets.', parent='b'),
             dict(key='r4', kind='claim', text='Denver drivers pay for streets through fuel taxes that cyclists do not pay.', parent='b'),
             dict(key='a', kind='claim', text='Cities that separated bike lanes from traffic recorded fewer cyclist deaths afterward.', parent='r1'),
             dict(key='d', kind='claim', text='Cyclist deaths fell in cities that built no protected lanes over the same years.', parent='r1'),
             dict(key='f', kind='claim', text='A 2019 study of 13 large U.S. cities found fewer road deaths where protected lanes were built.',
                  parent='r1', etype='observational'),
             dict(key='g', kind='claim', text='The 13 cities in the 2019 study differ from Denver in weather and street width.', parent='a')]
    edges = [dict(page='b', section='argument', side='agree', claim='r1'), dict(page='b', section='argument', side='disagree', claim='r2'),
             dict(page='b', section='argument', side='disagree', claim='r3'), dict(page='b', section='argument', side='disagree', claim='r4'),
             dict(page='r1', section='argument', side='agree', claim='a'), dict(page='r1', section='argument', side='disagree', claim='d'),
             dict(page='r1', section='evidence', side='agree', claim='f', source='Marshall and Ferenchak, 2019'),
             dict(page='a', section='argument', side='disagree', claim='g')]
    return pages, edges


class TheCount(unittest.TestCase):
    def test_every_entry_beneath_a_page_counts_once(self):
        own = {1: 2, 2: 3, 3: 1}
        reads = {1: {2, 3}, 2: {3}}
        self.assertEqual(EN.beneath(1, own, reads), 6, 'a page two pages read is counted once')
        self.assertEqual(EN.beneath(2, own, reads), 4)
        self.assertEqual(EN.beneath(3, own, reads), 1)
        self.assertEqual(EN.beneath(9, own, reads), 0, 'a page with nothing filed on it or beneath it')

    def test_a_circle_of_pages_ends(self):
        self.assertEqual(EN.beneath(1, {1: 1, 2: 1}, {1: {2}, 2: {1}}), 2)

    def test_the_bar_is_the_top_share_and_never_under_the_floor(self):
        self.assertEqual(EN.bar([0] * 90 + [1] * 10), EN.HOME_FLOOR, 'where the top quarter has nothing, the floor is the bar')
        self.assertEqual(EN.bar([10, 20, 30, 40, 50, 60, 70, 80]), 70, 'the second of eight is the last of the top quarter')
        self.assertEqual(EN.bar([]), EN.HOME_FLOOR)

    def test_no_scorer_reads_it(self):
        """Engagement measures attention. A module that computes a score never imports it or names it."""
        for name in ('score_reference', 'evidence', 'confidence', 'tally', 'sensitivity', 'reasonrank', 'similarity', 'integrity',
                     'conformance', 'views', 'predictions', 'outcome', 'market', 'score_rules', 'ise_tables'):
            with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: src = fh.read()
            self.assertNotRegex(src, r'\bimport engagement\b|\bfrom engagement\b|\.engaged\b', f'{name}.py reads the Engagement score')
        with open(os.path.join(HERE, 'engagement.py'), encoding='utf-8') as fh: src = fh.read()
        self.assertNotRegex(src, r'^\s*(?:import|from)\s+(?:score_reference|tally|confidence|evidence|reasonrank)\b',
                            'engagement.py counts entries and reads no score')


class ThePages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.RS = RS
        cls.src = tempfile.mkdtemp(prefix='engage-src-')
        pages, edges = tables()
        IT.write_csv(pages, edges, cls.src, topics=[])
        cls.out = tempfile.mkdtemp(prefix='engage-out-')
        cls.site = os.path.join(cls.out, 's')
        cls.c, cls.broken = RS.build(cls.src, cls.site)
        cls.pid = {k: p for p, k in cls.c.key.items()}
        with open(os.path.join(cls.site, 'index.html'), encoding='utf-8') as fh: cls.home = fh.read()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.src); shutil.rmtree(cls.out)

    def test_the_score_is_what_is_filed_on_the_page_and_beneath_it(self):
        of = lambda k: self.c.engaged.of(self.pid[k])
        self.assertEqual(of('b'), 8); self.assertEqual(of('r1'), 4); self.assertEqual(of('a'), 1)
        for k in ('r2', 'r3', 'r4', 'd', 'f', 'g'): self.assertEqual(of(k), 0, k)

    def test_a_vote_on_the_page_adds_one(self):
        key = 'r2'; before = self.c.engaged.of(self.pid[key])
        old = self.c.votes
        try:
            self.c.votes = dict(old); self.c.votes[key] = {'agree': 2, 'disagree': 1}
            self.assertEqual(self.c.engaged.of(self.pid[key]), before + 3)
        finally: self.c.votes = old

    def test_the_home_page_lists_no_page_under_the_bar(self):
        cards = re.findall(r'<section class="card[^"]*"[^>]*>.*?</section>', self.home, re.S)
        self.assertTrue(cards)
        listed = set()
        for card in cards:
            if re.search(r'<h2[^>]*>.*?(Search|Topics|Lists of every belief|Groups|Conflicts|Who has a stake)', card, re.S): continue
            listed |= set(re.findall(r'href="p/([^"#]+)\.html"', card))
        self.assertIn('b', listed, 'the belief with eight entries beneath it clears the bar')
        self.assertIn('r1', listed, 'the reason with four entries beneath it clears the bar')
        for key in sorted(listed):
            self.assertTrue(self.c.engaged.home(self.pid[key]), f'{key} is on the home page with an Engagement score of '
                            f'{self.c.engaged.of(self.pid[key])}, under the bar')
        for key in ('r2', 'r3', 'r4'):
            self.assertNotIn(key, listed, f'{key} has nothing filed beneath it and is on the home page')

    def test_the_home_page_says_what_the_bar_is(self):
        self.assertRegex(self.home, r'<a href="lists\.html#engagement">Engagement</a> score')
        with open(os.path.join(self.site, 'lists.html'), encoding='utf-8') as fh: lists = fh.read()
        self.assertRegex(lists, r'<section id="engagement">')
        self.assertIn('Visits are not counted', lists)

    def test_each_page_shows_its_own_engagement_score(self):
        with open(os.path.join(self.site, 'p', 'r1.html'), encoding='utf-8') as fh: page = fh.read()
        m = re.search(r'<dt>Engagement</dt><dd>(.*?)</dd>', page, re.S)
        self.assertTrue(m, 'no Engagement line among the numbers')
        self.assertRegex(m.group(1), r'^4: 4 entries filed on this page and beneath it')

    def test_the_build_breaks_no_link(self):
        self.assertEqual(self.broken, [])


if __name__ == '__main__':
    unittest.main()
