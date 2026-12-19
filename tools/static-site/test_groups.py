"""Tests for the pages of groups of people with a stake (render_site.render_group, render_groups, render_conflicts).

A group is not a claim: it has no truth score, nothing on its page is typed as a number, and no scorer reads its rows.
What carries a number is what a need points at: Validity is the need's interest page, Drives the truth score of the
claim that the need moves this group more than other people. These check that on a corpus small enough to work out by
hand, then that the build writes the pages, links them and checks their links, and that every export carries them.
"""
import json, os, re, shutil, sqlite3, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ise_tables as IT


def text(h):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h))


GROUP = dict(key='cyclists', name='Denver cyclists', also='bike commuters; people who ride to work',
             compare='Denver adults who do not ride', size='About 2 percent of Denver commuters in 2023',
             size_source='Census Bureau, American Community Survey, 2023', size_url='https://data.census.gov/',
             organised='Through advocacy groups and neighborhood rides.', speaks_for='Local advocacy groups.',
             record='The only survey is a small city poll, so the needs rest mostly on what the group did.')


def tables(with_group=True):
    pages = [dict(key='b', kind='belief', text='Denver should build protected bike lanes on every arterial street.', topic='t'),
             dict(key='r', kind='claim', text='Protected lanes cut cyclist deaths.', parent='b'),
             dict(key='n1', kind='interest', text='Denver cyclists need streets where a driver cannot hit them.', value='Safety'),
             dict(key='n2', kind='interest', text='Denver cyclists need secure places to lock a bike.', value='Security'),
             dict(key='n3', kind='interest', text='Denver cyclists need a city budget that holds.', value='Thrift'),
             dict(key='n4', kind='interest', text='Denver cyclists need lanes kept clear of snow.', value='Safety'),
             dict(key='t1', kind='claim', text='A larger share of Denver cyclists than of other Denver adults rank traffic safety first.', parent='n1'),
             dict(key='f1', kind='claim', text='In a 2023 city poll, 61 percent of cyclists ranked traffic safety first, against 30 percent of other adults.',
                  parent='t1', etype='statistics'),
             dict(key='f2', kind='claim', text='In 2022, 70 percent of Denver cyclists who answered a city poll named lane design as the cause of crashes.',
                  parent='t1', etype='statistics'),
             dict(key='t2', kind='claim', text='Denver cyclists report bike theft more often than other Denver adults report any theft.', parent='n2'),
             dict(key='o1', kind='claim', text='A city poll of 300 riders is too small to separate Denver cyclists from other adults.', parent='t1')]
    edges = [dict(page='b', section='argument', side='agree', claim='r'),
             dict(page='b', section='interest', side='agree', claim='n1')]
    edges += [dict(page='t1', section='evidence', side='agree', claim='f1', source='City of Denver, 2023', extra='url: https://example.org/poll | checked: 2026-12-19'),
              dict(page='t1', section='evidence', side='agree', claim='f2', source='City of Denver, 2022'),
              dict(page='t1', section='argument', side='disagree', claim='o1')]
    groups = []
    if with_group:
        groups = [GROUP]
        edges += [dict(page='cyclists', section='group_need', side='current', claim='n1', drives='t1', category='transportation (cars, transit, streets)',
                       extra='rung: safety | prevalence: 61% | prevalence_source: City of Denver poll, 2023 | reading: 61% of cyclists, 30% of other adults | reading_source: City of Denver, 2023'),
                  dict(page='cyclists', section='group_need', side='current', claim='n2', drives='t2', category='crime and policing', extra='rung: safety'),
                  dict(page='cyclists', section='group_need', side='current', claim='n3', category='taxes and the size of government', extra='rung: esteem | shared: yes'),
                  dict(page='cyclists', section='group_need', side='likely', claim='n4', category='transportation (cars, transit, streets)',
                       text='If the city cuts its snow budget, riders lose the lanes from December to March.',
                       extra='rung: safety | confirm: Riders testify at the budget hearing on snow removal.'),
                  dict(page='cyclists', section='group_story', text='Many Denver cyclists hold that the streets were built for cars and nobody else.',
                       source='Bike advocacy group, 2024', extra='finding: The group says so on its own page. | rejected_by: Most drivers | url: https://example.org/story'),
                  dict(page='cyclists', section='group_premise', text='Crash counts outweigh anecdotes about traffic.', extra='weighed_less_by: Drivers'),
                  dict(page='cyclists', section='group_conclusion', side='accepts', text='Protected lanes make streets safer for everyone.', extra='reading: 80% of cyclists, 40% of other adults'),
                  dict(page='cyclists', section='group_conclusion', side='rejects', text='Bike lanes slow emergency vehicles.'),
                  dict(page='cyclists', section='group_record', text='Riders filled the 2023 council hearing on the Broadway lanes.', extra='fits: n1 | cuts: n3'),
                  dict(page='cyclists', section='group_split', text='Commuters and weekend riders want different routes.'),
                  dict(page='cyclists', section='group_gap', text='No count of cyclists by income could be found.')]
    return pages, edges, groups


def write(d, with_group=True):
    p, e, g = tables(with_group)
    IT.write_csv(p, e, d, topics=[dict(key='t', name='Cities')], groups=g)
    return d


class TheTables(unittest.TestCase):
    def test_group_rows_reach_no_scorer(self):
        """A group row names pages, and that must change no number on any of them: the scorer never sees the rows."""
        import render_site as RS
        a, b = tempfile.mkdtemp(), tempfile.mkdtemp()
        try:
            ca, cb = RS.Corpus(write(a, True), 'x'), RS.Corpus(write(b, False), 'x')
            self.assertEqual(sorted(ca.specs), sorted(cb.specs))
            for pid in ca.specs:
                self.assertAlmostEqual(ca.truth(pid), cb.truth(pid), places=12)
                self.assertAlmostEqual(ca.stats(pid).get('score', 0.0), cb.stats(pid).get('score', 0.0), places=12)
                self.assertAlmostEqual(ca.conf.of(pid), cb.conf.of(pid), places=12)
            self.assertEqual(len(ca.group_rows['cyclists']), 11)
            self.assertEqual(cb.groups, {})
        finally:
            shutil.rmtree(a); shutil.rmtree(b)

    def test_the_groups_table_round_trips_through_csv_and_the_workbook(self):
        d = tempfile.mkdtemp()
        try:
            write(d)
            self.assertEqual(IT.read_groups(d), [{k: v for k, v in GROUP.items() if v}])
            p, e = IT.read_csv(d)
            x = os.path.join(d, 'w.xlsx')
            IT.write_entry(p, e, x, topics=IT.read_topics(d), groups=IT.read_groups(d))
            self.assertEqual(IT.read_groups(x), IT.read_groups(d))
            self.assertEqual(IT.read_entry(x)[1], e)
        finally:
            shutil.rmtree(d)

    def test_a_corpus_with_no_groups_writes_no_groups_table(self):
        d = tempfile.mkdtemp()
        try:
            write(d, with_group=False)
            self.assertFalse(os.path.exists(os.path.join(d, 'groups.csv')))
            self.assertEqual(IT.read_groups(d), [])
        finally:
            shutil.rmtree(d)

    def test_group_sections_are_their_own(self):
        """A group section shares no name with a page's sections or a topic's, so neither reader takes a group row."""
        self.assertFalse(set(IT.GROUP_SECTIONS) & (set(IT.SECTIONS) | set(IT.SPLIT) | set(IT.TOPIC_SECTIONS)))


class ThePages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.RS = RS
        cls.src = write(tempfile.mkdtemp(prefix='groups-src-'))
        cls.out = tempfile.mkdtemp(prefix='groups-out-')
        cls.c, cls.broken = RS.build(cls.src, os.path.join(cls.out, 's'))
        cls.site = os.path.join(cls.out, 's')
        with open(os.path.join(cls.site, 'g', 'cyclists.html'), encoding='utf-8') as fh: cls.page = fh.read()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.src); shutil.rmtree(cls.out)

    def read(self, name):
        with open(os.path.join(self.site, name), encoding='utf-8') as fh: return fh.read()

    def test_the_build_writes_every_group_page_and_breaks_no_link(self):
        self.assertEqual(self.broken, [])
        self.assertEqual(os.listdir(os.path.join(self.site, 'g')), ['cyclists.html'])
        for f in ('groups.html', 'conflicts.html'): self.assertTrue(os.path.exists(os.path.join(self.site, f)), f)

    def test_the_link_check_reads_the_group_pages(self):
        """A dead link on a group page fails the build like one anywhere else."""
        real = self.RS.render_group
        out = tempfile.mkdtemp(prefix='groups-dead-')
        try:
            self.RS.render_group = lambda c, k, t: real(c, k, t).replace('</main>', '<a href="../nowhere.html">x</a></main>')
            _, broken = self.RS.build(self.src, os.path.join(out, 's'))
        finally:
            self.RS.render_group = real; shutil.rmtree(out)
        self.assertIn(('../g/cyclists.html', '../nowhere.html'), broken)

    def test_drives_is_the_truth_of_the_tie_and_validity_the_interest_page(self):
        c = self.c
        needs = {c.key[n['pid']]: n for n in self.RS.group_needs(c, 'cyclists')}
        self.assertEqual(set(needs), {'n1', 'n2', 'n3', 'n4'})
        n1 = needs['n1']
        self.assertAlmostEqual(n1['drives'], c.truth(c.tabs['t1']))
        self.assertAlmostEqual(n1['validity'], c.truth(c.tabs['n1']))
        self.assertAlmostEqual(n1['score'], n1['validity'] * n1['drives'])
        # two sourced findings stand behind t1, so its tie reads above the starting point; nothing stands behind t2's
        self.assertGreater(n1['drives'], 0.5)
        self.assertAlmostEqual(needs['n2']['drives'], 0.5)
        # a need with no page arguing its tie reads the labelled starting point
        self.assertIsNone(needs['n3']['tie'])
        self.assertAlmostEqual(needs['n3']['drives'], 0.5)

    def test_the_needs_are_ranked_by_interest_score_then_by_rung(self):
        rows = re.findall(r'<tr data-score="([\d.]+)" data-drives="[\d.]+" data-validity="[\d.]+" data-rung="(\d)"', self.page)
        self.assertGreater(len(rows), 1)
        scores = [float(s) for s, _ in rows]
        # each table is ranked on its own; the first table is the distinctive current needs
        first = self.page.split('id="needs"')[1].split('</table>')[0]
        keys = re.findall(r'<td class="t"><a href="../p/([^"]+)\.html"', first)
        self.assertEqual(keys, ['n1', 'n2'])
        self.assertTrue(all(scores))

    def test_each_need_carries_validity_drives_and_interest_score(self):
        first = self.page.split('id="needs"')[1].split('</table>')[0]
        cells = re.findall(r'<td class="t">(.*?)</td>', first)
        self.assertEqual(len(cells), 2)
        for cell in cells:
            self.assertEqual(re.findall(r'<span class="w">(?:<abbr title="[^"]*">)?([^<]+)', cell), ['Validity', 'Drives', 'Interest score'])
        self.assertIn('Share of the group (typed): 61% (City of Denver poll, 2023)', text(cells[0]))
        self.assertIn('Measured (typed): 61% of cyclists, 30% of other adults (City of Denver, 2023)', text(cells[0]))
        self.assertIn('Tied to this group by:', text(cells[0]))
        self.assertIn('href="../p/t1.html"', cells[0])

    def test_likely_needs_carry_their_scenario_and_common_ground_is_apart(self):
        likely = self.page.split('id="likely"')[1].split('</section>')[0]
        self.assertIn('Scenario: If the city cuts its snow budget', text(likely))
        self.assertIn('What would show it: Riders testify', text(likely))
        common = self.page.split('id="common"')[1].split('</section>')[0]
        self.assertIn('href="../p/n3.html"', common)
        self.assertNotIn('href="../p/n3.html"', self.page.split('id="needs"')[1].split('</section>')[0])

    def test_the_page_has_every_part_and_each_heading_links_its_part_of_the_guide(self):
        guide = self.read('reading.html')
        ids = set(re.findall(r'id="([^"]+)"', guide))
        for part, title in self.RS.GROUP_PARTS:
            self.assertIn(f'id="{part}"', self.page, part)
            self.assertIn(f'href="../reading.html#group-{part}"', self.page, part)
            self.assertIn(f'group-{part}', ids, part)

    def test_conclusions_accepted_sit_left_and_rejected_right(self):
        sides = self.page.split('id="conclusions"')[1].split('</section>')[0]
        left, right = sides.split('<div class="side disagree">')
        self.assertIn('Protected lanes make streets safer', left)
        self.assertIn('Bike lanes slow emergency vehicles', right)

    def test_the_record_names_the_needs_it_fits_and_cuts_against(self):
        rec = text(self.page.split('id="record"')[1].split('</section>')[0])
        self.assertIn('Fits: Denver cyclists need streets where a driver cannot hit them', rec)
        self.assertIn('Cuts against: Denver cyclists need a city budget that holds', rec)

    def test_every_typed_line_shows_its_source(self):
        story = self.page.split('id="stories"')[1].split('</section>')[0]
        self.assertIn('Bike advocacy group, 2024', story)
        self.assertIn('href="https://example.org/story"', story)

    def test_the_ranking_buttons_are_drawn_by_the_script_and_not_the_page(self):
        """With scripts off there is no dead button, and the table is already ranked."""
        body = re.sub(r'<script>.*?</script>', '', self.page, flags=re.S)
        self.assertNotIn('<button', body)
        self.assertIn('data-rank', body)
        self.assertIn("table[data-rank]", self.page)

    def test_the_trail_and_the_heading(self):
        self.assertIn('<p class="crumb"><em><a href="../index.html">Home</a> › <a href="../groups.html">Groups</a></em></p>', self.page)
        self.assertIn('<p class="kind">Group</p><h1>Denver cyclists</h1>', self.page)
        self.assertIn('Also called bike commuters; people who ride to work. Compared with Denver adults who do not ride.', text(self.page))

    def test_the_interest_page_names_the_groups_that_hold_it(self):
        self.assertRegex(self.read('p/n1.html'), r'Held by</td><td class="t"><a href="../g/cyclists.html">Denver cyclists</a>')

    def test_the_interests_list_files_a_groups_needs_under_its_name_and_links_its_page(self):
        stake = self.read('interests.html')
        self.assertRegex(stake, r'<h2 id="g-denver-cyclists"><span>Denver cyclists</span><a class="wiki" href="g/cyclists.html">')

    def test_the_lists_of_groups_and_conflicts(self):
        groups = self.read('groups.html')
        self.assertIn('<a href="g/cyclists.html">Denver cyclists</a>', groups)
        conflicts = self.read('conflicts.html')
        self.assertIn('id="c-transportation-cars-transit-streets"', conflicts)
        self.assertIn('href="../conflicts.html#c-transportation-cars-transit-streets"', self.page)
        self.assertIn('href="groups.html"', self.read('about.html'))
        self.assertIn('id="groups"', self.read('lists.html'))
        self.assertIn('id="conflicts"', self.read('lists.html'))

    def test_every_export_carries_the_groups(self):
        j = json.load(open(os.path.join(self.site, 'data', 'ise.json'), encoding='utf-8'))
        self.assertEqual([g['key'] for g in j['stake_groups']], ['cyclists'])
        self.assertEqual(len(j['stake_group_rows']), 11)
        need = next(r for r in j['stake_group_rows'] if r['section'] == 'group_need' and r['claim_id'] == self.c.tabs['n1'])
        self.assertEqual(need['drives_id'], self.c.tabs['t1'])
        self.assertEqual(need['attrs']['rung'], 'safety')
        con = sqlite3.connect(os.path.join(self.site, 'data', 'ise.sqlite'))
        try:
            self.assertEqual(con.execute('SELECT COUNT(*) FROM stake_group_row').fetchone()[0], 11)
            self.assertEqual(con.execute('SELECT name FROM stake_group').fetchone()[0], 'Denver cyclists')
        finally:
            con.close()
        xml = open(os.path.join(self.site, 'data', 'ise.xml'), encoding='utf-8').read()
        self.assertEqual(xml.count('<stake_group_row '), 11)

    def test_no_reader_meets_an_engine_word(self):
        for name in ('g/cyclists.html', 'groups.html', 'conflicts.html'):
            body = text(re.sub(r'<script>.*?</script>', '', self.read(name), flags=re.S)).lower()
            for w in ('corpus', 'rows', ' row ', 'readout', '\u2014'):
                self.assertNotIn(w, body, (name, w))


class TheLiveTables(unittest.TestCase):
    """What the published tables hold, whatever it is: every need a group names is an interest page, every tie a page,
    every group key unique against the pages and topics."""

    @classmethod
    def setUpClass(cls):
        here = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'content')
        cls.pages, cls.edges = IT.read_csv(here)
        cls.groups, cls.topics = IT.read_groups(here), IT.read_topics(here)

    def test_every_group_row_names_a_group_and_every_need_an_interest(self):
        kind = {p['key']: p['kind'] for p in self.pages}
        keys = {g['key'] for g in self.groups}
        self.assertFalse(keys & set(kind), 'a group key is also a page key')
        self.assertFalse(keys & {t['key'] for t in self.topics}, 'a group key is also a topic key')
        rows = [e for e in self.edges if e.get('section') in IT.GROUP_SECTIONS]
        for e in rows:
            self.assertIn(e['page'], keys, e)
            if e['section'] == 'group_need':
                self.assertEqual(kind.get(e.get('claim')), 'interest', e)
                if e.get('drives'): self.assertEqual(kind.get(e['drives']), 'claim', e)
                self.assertIn(e.get('side'), ('current', 'likely'), e)
            if e['section'] == 'group_conclusion': self.assertIn(e.get('side'), ('accepts', 'rejects'), e)
        self.assertEqual(bool(rows), bool(self.groups))


if __name__ == '__main__':
    unittest.main()
