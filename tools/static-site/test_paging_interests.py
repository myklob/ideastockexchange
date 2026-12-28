"""Who has a stake is shown a hundred interests at a time, and Next reaches every one (render_interests, stake_pages).

Built on the small tables test_views uses, with interests added so there are more than twelve groups, groups that
run past the end of a file, and supporters and opponents as such, and with LIST_PER set to 2 so the cut happens
on a handful of interests.
"""
import html as htmlmod, os, re, shutil, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ise_tables as IT
from test_paging import follow
from test_views import corpus

# (key, the belief it is listed on, side, sentence, the value it serves)
MORE = [('i3', 'a', 'agree', 'Residents of the hottest blocks need shade at bus stops.', ''),
        ('i4', 'b', 'agree', 'Local communities need parks they can use.', ''),
        ('w1', 'a', 'disagree', 'Park workers need safe equipment.', 'Safety'),
        ('w2', 'b', 'agree', 'City workers need predictable schedules.', ''),
        ('o1', 'a', 'agree', 'Parents need shaded playgrounds.', ''),
        ('o2', 'b', 'disagree', 'Students need quiet places to study.', ''),
        ('o3', 'a', 'agree', 'Teachers need cool classrooms.', 'Learning'),
        ('o4', 'b', 'agree', 'Farmers need their water rights kept.', ''),
        ('o5', 'a', 'disagree', 'Voters need a say in park plans.', ''),
        ('o6', 'b', 'disagree', 'Families need places to gather.', ''),
        ('o7', 'a', 'agree', 'Fans need parking near the stadium.', ''),
        ('o8', 'b', 'disagree', 'Coaches need playing fields.', ''),
        ('o9', 'a', 'agree', 'Patients need cleaner air.', ''),
        ('o10', 'b', 'agree', 'Immigrants need welcoming public spaces.', ''),
        ('o11', 'a', 'disagree', 'Homeowners need steady property values.', ''),
        ('s1x', 'a', 'agree', 'Supporters need proof the trees survive.', ''),
        ('s2x', 'a', 'agree', 'Supporters need a planting schedule.', ''),
        ('s3x', 'b', 'disagree', 'Supporters need volunteers to water.', ''),
        ('s4x', 'a', 'disagree', 'Opponents need the upkeep counted.', '')]


def stake_corpus():
    """test_views.corpus() with the interests above added to its two beliefs."""
    d = corpus()
    pages, edges = IT.read_csv(d)
    topics = IT.read_topics(d)
    for key, b, side, text, value in MORE:
        pages.append(dict(key=key, kind='interest', text=text, parent=b, value=value))
        edges.append(dict(page=b, section='interest', side=side, claim=key))
    IT.write_csv(pages, edges, d, topics=topics)
    return d


def interests_on(h):
    """The interests one file of the list holds, as the hrefs of their pages, in order."""
    return re.findall(r'<tr><td class="t"><a href="p/([^"]+)"', h)


def visible(h):
    h = re.sub(r'<script>.*?</script>', ' ', h, flags=re.S)
    return re.sub(r'\s+', ' ', htmlmod.unescape(re.sub(r'<[^>]+>', ' ', h)))


class Built(unittest.TestCase):
    PER = 2

    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.RS, was = RS, RS.LIST_PER
        RS.LIST_PER = cls.PER
        try:
            cls.src, cls.out = stake_corpus(), tempfile.mkdtemp(prefix='paging-interests-')
            cls.c, cls.broken = RS.build(cls.src, cls.out)
            cls.pages, cls.where = RS.stake_pages(cls.c)
            cls.named, cls.generic = RS.stake_groups(cls.c)
        finally:
            RS.LIST_PER = was
        cls.files = follow(cls.out, 'interests.html')
        cls.on = dict(cls.files)

    @classmethod
    def tearDownClass(cls):
        for d in (cls.src, cls.out): shutil.rmtree(d, ignore_errors=True)

    def page(self, name):
        with open(os.path.join(self.out, name), encoding='utf-8') as fh: return fh.read()


class TestWhoHasAStakeIsCut(Built):

    def test_no_file_holds_more_than_per_and_next_reaches_every_interest_once(self):
        self.assertGreater(len(self.files), 5, 'the small tables were not cut, so nothing here is tested')
        seen = []
        for name, h in self.files:
            mine = interests_on(h)
            self.assertLessEqual(len(mine), self.PER, f'{name} holds more interests than a file of the list may')
            self.assertTrue(mine, f'{name} holds no interest')
            seen += mine
        ints = [self.c.href(p) for p in self.c.specs if self.c.kind(p) == 'interest']
        self.assertEqual(len(ints), 21)
        self.assertEqual(sorted(seen), sorted(ints), 'Next from the opening file does not reach every interest exactly once')
        written = sorted(f for f in os.listdir(self.out) if re.fullmatch(r'interests(-\d+)?\.html', f))
        self.assertEqual(written, sorted(self.on), 'a file of the list is written that Next never reaches')
        self.assertEqual(self.broken, [])

    def test_the_order_is_the_group_ranking_and_next_carries_it_on(self):
        want = [self.c.href(p) for g, ps in self.named + self.generic for p in sorted(ps, key=lambda q: (-self.c.truth(q), q))]
        self.assertEqual([p for _, h in self.files for p in interests_on(h)], want)

    def test_previous_leads_back_to_the_file_before(self):
        names = [n for n, _ in self.files]
        self.assertNotIn('rel="prev"', self.files[0][1])
        for before, (name, h) in zip(names, self.files[1:]):
            self.assertEqual(re.findall(r'<a rel="prev" href="([^"]+)"', h), [before, before], f'{name}: Previous does not lead back above and below the list')
        self.assertNotIn('rel="next"', self.files[-1][1])

    def test_every_file_has_a_pager_above_and_under_its_list(self):
        for name, h in self.files:
            navs = [m.start() for m in re.finditer(r'<nav class="pager"', h)]
            self.assertEqual(len(navs), 2, name)
            tables = [m.start() for m in re.finditer(r'<table\b[^>]*class="scored"', h)]
            self.assertTrue(tables, name)
            self.assertLess(navs[0], tables[0], f'{name}: the first pager is not above the list')
            self.assertGreater(navs[1], tables[-1], f'{name}: the second pager is not under the list')
            self.assertIn('aria-label="Pages of this list, at its foot"', h[navs[1]:])
        first = self.files[0][1]
        self.assertIn(f'<b>Interests 1 to 2</b> of 21, by group, those with a stake in the most beliefs first', first)

    def test_a_group_opens_on_one_file_and_carries_on_under_its_own_name(self):
        """Each group's heading and anchor are on the file its first interest is on; every later file that holds more
        of its interests heads them with its name, continued, and no anchor, so a link to the group lands where it opens."""
        cut = {'named': 0, 'generic': 0}
        for g, ps in self.named + self.generic:
            anchor = self.RS.group_anchor(g)
            holding = [n for n, h in self.files if any(f'href="p/{self.c.href(p)}"' in h for p in ps)]
            with_id = [n for n, h in self.files if f'id="{anchor}"' in h]
            self.assertEqual(with_id, [holding[0]], f'{g}: its anchor is not on exactly the file it opens on')
            self.assertEqual(self.where[g], holding[0])
            tag = 'h3' if self.RS.GENERIC.match(g) else 'h2'
            for n in holding[1:]:
                self.assertRegex(self.on[n], rf'<{tag}><span>{re.escape(htmlmod.escape(g, False))}, continued</span>' if tag == 'h2'
                                 else rf'<h3>{re.escape(htmlmod.escape(g, False))}, continued</h3>', f'{g} carries on in {n} without its name')
                cut['generic' if tag == 'h3' else 'named'] += 1
        self.assertGreater(cut['named'], 0, 'no named group runs past the end of a file, so the continued heading was not checked')
        self.assertGreater(cut['generic'], 0, 'no supporters or opponents run past the end of a file')
        sides = [n for n, h in self.files if 'Supporters and opponents, as such' in h]
        self.assertGreater(len(sides), 1, 'the supporters and opponents fit on one file, so their section was not seen cut')
        self.assertIn('<h2 id="g-sides"><span>Supporters and opponents, as such</span></h2>', self.on[sides[0]])
        for n in sides[1:]:
            self.assertIn('<h2><span>Supporters and opponents, as such, continued</span></h2>', self.on[n])
            self.assertNotIn('id="g-sides"', self.on[n])

    def test_the_names_a_group_is_filed_under_are_said_where_it_opens(self):
        g = 'Residents and local communities'
        self.assertIn(g, dict(self.named))
        opens = self.on[self.where[g]]
        i = opens.find(f'id="{self.RS.group_anchor(g)}"')
        self.assertIn('Named in these interests as: Local communities; Residents; Residents of the hottest blocks.', opens[i:opens.find('</section>', i)])

    def test_every_link_into_a_part_of_the_list_lands_on_the_file_that_holds_it(self):
        checked = {}
        for root, _, fs in os.walk(self.out):
            for f in fs:
                if not f.endswith('.html'): continue
                path = os.path.join(root, f)
                with open(path, encoding='utf-8') as fh: h = fh.read()
                rel = os.path.relpath(path, self.out)
                for href in re.findall(r'href="([^"]*#[^"]+)"', h):
                    where, _, part = href.partition('#')
                    target = os.path.normpath(os.path.join(os.path.dirname(rel), where)) if where else rel
                    if not re.fullmatch(r'interests(-\d+)?\.html', target): continue
                    self.assertIn(f'id="{part}"', self.page(target), f'{rel} links {href}, which is not on {target}')
                    if part.startswith('g-') and part != 'g-sides':
                        g = next(g for g, _ in self.named + self.generic if self.RS.group_anchor(g) == part)
                        self.assertEqual(target, self.where[g], f'{rel} links {g} on a file it does not open on')
                    checked[rel] = checked.get(rel, 0) + 1
        for page in ('index.html', 'motives.html', 'interests.html'):
            self.assertGreater(checked.get(page, 0), 0, f'{page} links no part of the list, so nothing from it was checked')
        later = [n for n in self.on if n != 'interests.html']
        self.assertGreater(sum(checked.get(n, 0) for n in later), 0, 'no later file links a group, so its links were not checked')
        motives = self.page('motives.html')
        self.assertRegex(motives, r'href="interests-\d+\.html#g-', 'no link from the motives page reaches a later file, so the cut was not followed there')

    def test_the_index_of_every_group_is_on_the_file_the_list_opens_on(self):
        self.assertGreater(len(self.named), 12, 'twelve groups or fewer, so there is no index to check')
        home = self.on['interests.html']
        toc = re.search(r'<section id="groups">.*?</section>', home, re.S)
        self.assertTrue(toc, 'the opening file has no index of every group')
        links = re.findall(r'<li><a href="([^"]+)">([^<]+)</a></li>', toc.group(0))
        self.assertEqual([htmlmod.unescape(t) for _, t in links], sorted((g for g, _ in self.named), key=str.lower))
        for href, t in links:
            g = htmlmod.unescape(t)
            self.assertEqual(href, ('' if self.where[g] == 'interests.html' else self.where[g]) + '#' + self.RS.group_anchor(g))
        self.assertTrue(any(h.startswith('interests-') for h, _ in links), 'every group opens on the first file, so no link in the index was seen to reach a later one')
        self.assertIn('<a href="#groups">every group, A to Z', home)
        for name, h in self.files[1:]:
            self.assertNotIn('id="groups"', h, f'{name} repeats the index')
            self.assertIn('<a href="interests.html#groups">every group, A to Z', h, f'{name} does not lead to the index of every group')

    def test_each_file_stands_on_its_own(self):
        for i, (name, h) in enumerate(self.files):
            self.assertIn('<h1>Who has a stake' + (f': Interests, page {i + 1}' if i else '') + '</h1>', h, name)
            self.assertIn('<p class="deck">The people with something at stake in the beliefs here', h, name)
            self.assertIn('<p class="facts">The groups with a stake in the most beliefs: <a href="', h, name)
            self.assertIn('<section class="about" id="about">', h, name)
            self.assertIn('Contribute: an interest is added', h, name)
            self.assertIn('>Built from ', h, name)
            if i:
                self.assertIn(f'<title>Who has a stake: Interests, page {i + 1}</title>', h)
                self.assertIn(f'<a href="interests.html">Who has a stake</a></em></p>', h, f'{name}: the trail does not end where the list opens')
        self.assertIn('<title>Who has a stake</title>', self.files[0][1])

    def test_each_file_opens_with_its_title_and_the_lines_under_it(self):
        """test_views.TestAPageShowsFirstAndExplainsAtItsFoot, held on every file: the pager is part of the list, so
        nothing but the lines under the title sits between the title and the list."""
        for name, h in self.files:
            i = h.index('</h1>') + 5
            top = h[i:min(x for x in (h.find('<section', i), h.find('<table', i), h.find('<div', i), h.find('<ul', i)) if x >= 0)]
            rest = re.sub(r'<p class="(?:deck|facts)"[^>]*>.*?</p>', '', top, flags=re.S)
            self.assertEqual(visible(rest).strip(), '', f'{name} has more than the lines under its title above its list')
            self.assertLess(h.find('<nav class="pager"'), h.find('<section'), f'{name}: the pager is not the first thing the list shows')

    def test_a_column_every_interest_on_a_table_leaves_empty_is_not_shown(self):
        valued = 0
        for name, h in self.files:
            for t in re.findall(r'<table\b[^>]*class="scored"[^>]*>.*?</table>', h, re.S):
                if not re.search(r'<th\b[^>]*>Value it serves</th>', t): continue
                valued += 1
                self.assertTrue(any(x.strip() for x in re.findall(r'</a></td><td class="u">([^<]*)</td><td>', t)), f'{name}: a Value it serves column with every cell empty')
        self.assertGreater(valued, 0, 'no table shows a Value it serves column, so the check above never ran')

    def test_the_words_are_plain(self):
        for name, h in self.files:
            t = visible(h)
            for w in (r'\brows?\b', r'\bprint(ed|s)?\b', r'\bcorpus\b', '—'):
                self.assertNotRegex(t, w, f'{name}: a reader meets {w}')


class TestAGroupIsNamedInFull(unittest.TestCase):
    """An interest is filed under the people it is about. Sixteen of them were filed under half a phrase ("Moviegoers who",
    "Residents of districts whose economies"), because the name was cut at the first word that said what somebody wants, inside
    the words that say which people (December 2026)."""

    def name(self, text):
        import render_site as RS
        return RS.who_wants(text)

    def test_the_name_ends_at_what_the_group_wants_and_not_inside_it(self):
        for text, name in (('Moviegoers who want new stories want studios to take risks.', 'Moviegoers who want new stories'),
                           ('Residents of districts whose economies depend on federal bases want them kept open.', 'Residents of districts whose economies depend on federal bases'),
                           ('Car makers that rely on imported chips want supply that does not stop.', 'Car makers that rely on imported chips'),
                           ('Renters and owners who benefit from a flood wall, and people who need it, want it repaired.', 'Renters and owners who benefit from a flood wall, and people who need it'),
                           ('Families who no longer need daycare want a refund.', 'Families who no longer need daycare'),
                           ('Buyers who do not want a car want buses.', 'Buyers who do not want a car'),
                           ('Voters who would benefit most want a ballot by mail.', 'Voters who would benefit most'),
                           ('Towns whose only employer depends on coal want new jobs first.', 'Towns whose only employer depends on coal'),
                           ('Parents want shaded playgrounds.', 'Parents'), ('Every city benefits from shade.', 'Every city'), ('Parents need schools that want them.', 'Parents'),
                           ('Parents whose children walk to school want crossings.', 'Parents whose children walk to school'),
                           ('Residents whose homes flood want a wall.', 'Residents whose homes flood'),
                           ('Employers who say they need workers actually want visas.', 'Employers who say they need workers')):
            self.assertEqual(self.name(text), name)

    def test_a_need_or_a_benefit_that_is_a_thing_is_part_of_the_name(self):
        """Need and benefits are things as often as verbs, and the first one in a sentence was taken for the verb."""
        for text, name in (('Families whose need is greatest want help first.', 'Families whose need is greatest'),
                           ('Families in need want food assistance that lasts.', 'Families in need'),
                           ('Families in need need food assistance that lasts.', 'Families in need'),
                           ('Veterans whose benefits were denied want an appeal they can win.', 'Veterans whose benefits were denied'),
                           ('Workers who lost benefits want them back.', 'Workers who lost benefits'), ('Workers who lost benefits need them back.', 'Workers who lost benefits'),
                           ('Parents of special needs children want teachers trained for them.', 'Parents of special needs children'),
                           ('People who rely on it want it repaired.', 'People who rely on it'),
                           ('Buyers who don\u2019t want a car want buses.', 'Buyers who don\u2019t want a car'),
                           ('Moviegoers who want new stories need studios to take risks.', 'Moviegoers who want new stories'),
                           ('Parents need the schools they want to stay open.', 'Parents'), ('Parents need what children want.', 'Parents'),
                           ('Patients want needs assessed quickly.', 'Patients'), ('Cities and counties need and want more money.', 'Cities and counties'),
                           ('A sentence about something else.', '')):
            self.assertEqual(self.name(text), name, text)

    def test_no_group_on_the_live_site_is_named_by_half_a_phrase(self):
        import render_site as RS
        here = os.path.dirname(os.path.abspath(__file__)); n = 0
        for p in IT.read_csv(os.path.join(here, 'content'))[0]:
            who = RS.who_wants(p.get('text') or '') if p.get('kind') == 'interest' else ''
            n += bool(who)
            self.assertNotRegex(who, r'(?i)\b(?:who|whom|whose|that|which|and|or|of|the|who still)$', p['key'])
        self.assertGreater(n, 100, 'too few interests were read for this to have checked anything')


class TestAShortListIsOneFile(Built):
    """A list that fits on one file looks as it always did: no pager, no file after it, and every link to it plain."""
    PER = 1000

    def test_one_file_with_every_interest_and_no_pager(self):
        self.assertEqual([n for n, _ in self.files], ['interests.html'])
        self.assertFalse([f for f in os.listdir(self.out) if re.fullmatch(r'interests-.+\.html', f)])
        h = self.files[0][1]
        self.assertNotIn('<nav class="pager"', h)
        self.assertNotIn('continued', h)
        self.assertEqual(sorted(interests_on(h)), sorted(self.c.href(p) for p in self.c.specs if self.c.kind(p) == 'interest'))
        self.assertIn('<h2 id="g-sides">', h)
        self.assertIn('<section id="groups">', h)
        self.assertNotRegex(h, r'href="interests\.html#', 'the page links its own groups by file name')
        for page in ('index.html', 'motives.html'):
            self.assertNotRegex(self.page(page), r'href="interests-', f'{page} links a file of the list that is not written')
            self.assertRegex(self.page(page), r'href="interests\.html#g-')
        self.assertEqual(self.broken, [])


if __name__ == '__main__':
    unittest.main()
