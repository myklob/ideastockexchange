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
                       extra='rung: safety | prevalence: 61% | prevalence_source: City of Denver poll, 2023 | reading: 61% of cyclists, 30% of other adults | reading_source: City of Denver, 2023 | reading_question: Which worry about city streets comes first?'),
                  dict(page='cyclists', section='group_need', side='current', claim='n2', drives='t2', category='crime and policing', extra='rung: safety'),
                  dict(page='cyclists', section='group_need', side='current', claim='n3', category='taxes and the size of government', extra='rung: esteem | shared: yes'),
                  dict(page='cyclists', section='group_need', side='likely', claim='n4', category='transportation (cars, transit, streets)',
                       text='If the city cuts its snow budget, riders lose the lanes from December to March.',
                       extra='rung: safety | confirm: Riders testify at the budget hearing on snow removal.'),
                  dict(page='cyclists', section='group_story', text='Many Denver cyclists hold that the streets were built for cars and nobody else.',
                       source='Bike advocacy group, 2024', extra='finding: The group says so on its own page. | rejected_by: Most drivers | url: https://example.org/story'),
                  dict(page='cyclists', section='group_premise', text='Crash counts outweigh anecdotes about traffic.', extra='weighed_less_by: Drivers, 40% of whom want the counts first (City of Denver, 2023)'),
                  dict(page='cyclists', section='group_conclusion', side='accepts', text='Protected lanes make streets safer for everyone.', extra='reading: 80% of cyclists, 40% of other adults'),
                  dict(page='cyclists', section='group_conclusion', side='rejects', text='Bike lanes slow emergency vehicles.',
                       extra='reading: 10% against 45%, 30% unsure (other adults) | finding: In 2023, 10% of cyclists and 45% of other adults said lanes slow ambulances.'),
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
            self.assertEqual(IT.read_groups(d), [{k: v for k, v in GROUP.items() if v and k not in IT.RETIRED['groups']}],
                             'a group is read back with its name, other names, comparison and size, and no paragraph written for it')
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
        first = self.page.split('id="interests"')[1].split('</table>')[0]
        keys = re.findall(r'<td class="t"><a href="../p/([^"]+)\.html"', first)
        self.assertEqual(keys, ['n1', 'n2'])
        self.assertTrue(all(scores))

    def test_each_need_carries_validity_drives_and_interest_score(self):
        first = self.page.split('id="interests"')[1].split('</table>')[0]
        cells = re.findall(r'<td class="t">(.*?)</td>', first)
        self.assertEqual(len(cells), 2)
        for cell in cells:
            self.assertEqual(re.findall(r'<span class="w">(?:<abbr\b[^>]*>)?([^<]+)', cell), ['Validity', 'Drives', 'Interest score'])
        self.assertIn('Share of the group (typed): 61% (City of Denver poll, 2023)', text(cells[0]))
        self.assertIn('Measured (typed): 61% of cyclists, 30% of other adults, on “Which worry about city streets comes first?” (City of Denver, 2023)', text(cells[0]))
        self.assertIn('Tied to this group by:', text(cells[0]))
        self.assertIn('href="../p/t1.html"', cells[0])

    def test_likely_needs_carry_their_scenario_and_common_ground_is_apart(self):
        likely = self.page.split('id="likely"')[1].split('</section>')[0]
        self.assertIn('Scenario: If the city cuts its snow budget', text(likely))
        self.assertIn('What would show it: Riders testify', text(likely))
        common = self.page.split('id="shared"')[1].split('</section>')[0]
        self.assertIn('href="../p/n3.html"', common)
        self.assertNotIn('href="../p/n3.html"', self.page.split('id="interests"')[1].split('</section>')[0])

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
        self.assertIn('More of the group accepts than rejects', left, 'a side claims no more than a plurality shows')
        self.assertIn('More of the group rejects than accepts', right)
        self.assertNotIn('Most of the group', sides)

    def test_a_measured_line_says_what_it_answers_and_a_conclusion_repeats_no_figure(self):
        needs = text(self.page.split('id="interests"')[1].split('</section>')[0])
        self.assertIn('Measured (typed): 61% of cyclists, 30% of other adults, on “Which worry about city streets comes first?” (City of Denver, 2023)', needs)
        con = text(self.page.split('id="conclusions"')[1].split('</section>')[0])
        self.assertIn('Measured (typed): 80% of cyclists, 40% of other adults', con, 'a reading the finding does not give is shown')
        self.assertNotIn('10% against 45%', con, 'a reading that shares a figure with the finding above it is left off, even with one more')
        self.assertIn('10% of cyclists and 45% of other adults', con)

    def test_who_rejects_a_story_is_asked_and_not_answered_by_its_label(self):
        said = text(self.page.split('id="stories"')[1].split('id="conclusions"')[0])
        self.assertIn('Who rejects it: Most drivers', said)
        self.assertIn('Who weighs it less: Drivers, 40% of whom want the counts first (City of Denver, 2023)', said)
        self.assertNotIn('Mostly rejected by', said, 'a label that says "mostly" is wrong under a line that names a split or no one')
        row = said[said.index('streets were built for cars'):]
        self.assertLess(row.index('What shows it'), row.index('Bike advocacy group, 2024'))
        self.assertLess(row.index('Bike advocacy group, 2024'), row.index('Who rejects it'), 'the source backs what shows it, so it comes before who rejects the story')

    def test_a_need_says_what_its_kind_is_and_the_captions_name_the_comparison(self):
        needs = self.page.split('id="interests"')[1].split('</section>')[0]
        self.assertRegex(needs, r'<abbr title="[^"]*Maslow[^"]*">Core interest</abbr>: ')
        self.assertIn('more than the people it is compared with', text(needs))
        self.assertIn('Interest score, the two multiplied', text(needs), 'the caption says what the needs are ranked by')
        self.assertNotIn('other people', text(needs))
        self.assertNotIn('Self-actualization', self.page, 'the top rung is named in plain words')
        self.assertEqual(self.RS.RUNG_NAME['self-actualization'], 'Growth and purpose')

    def test_a_value_that_says_the_rung_is_not_followed_by_the_same_word(self):
        cells = [text(x) for x in re.findall(r'<td class="t">(.*?)</td>', self.page, re.S)]
        street = next(t for t in cells if 'cannot hit them' in t)
        self.assertIn('Value it serves: Safety', street)
        self.assertNotIn('Core interest', street, 'the value already says Safety')
        lock = next(t for t in cells if 'lock a bike' in t)
        self.assertRegex(lock, r'Value it serves: Security Core interest ?: Safety', 'a value that says something else keeps the rung')

    def test_the_record_note_does_not_repeat_the_comparison_under_the_title(self):
        from groups import apply as A
        short = 'Denver households with at least one vehicle'
        self.assertEqual(A.more_than(short, 'Denver households with at least one vehicle (Census). Where no source splits them, each finding names its comparison.'),
                         'Where no source splits them, each finding names its comparison.')
        self.assertEqual(A.more_than('U.S. adults, and Republicans', 'Republicans and Republican-leaning independents, and U.S. adults where a source reports only the national figure.'),
                         'Figures on this page compare the group with Republicans and Republican-leaning independents, and U.S. adults where a source reports only the national figure.')
        self.assertEqual(A.more_than('U.S. adults under 65', 'U.S. adults under 65 where a source allows it.'), '',
                         'a first sentence that only names the title line\'s group is left out')
        self.assertEqual(A.more_than(short, short), '')
        self.assertEqual(A.source_of({'publisher': 'Pew', 'source_title': 'A survey', 'year': 'not stated'}), 'Pew, A survey (undated)')

    def test_the_conflicts_table_marks_a_need_that_follows_a_scenario_or_is_shared(self):
        at = text(self.page.split('id="conflicts"')[1].split('</section>')[0])
        self.assertIn('Denver cyclists need lanes kept clear of snow (if things change)', at)
        self.assertIn('Denver cyclists need a city budget that holds (shared interest)', at)
        raw = self.page.split('id="conflicts"')[1].split('</section>')[0]
        self.assertRegex(raw, r'<div><a [^>]*>Denver cyclists need streets where a driver cannot hit them</a></div>',
                         'a current need carries no mark, and each need has a line of its own')
        both = text(self.read('conflicts.html'))
        self.assertIn('Denver cyclists need lanes kept clear of snow. (if things change)', both, 'the list of conflicts marks it too')
        self.assertEqual(self.RS.need_mark({'side': 'current', 'shared': False, 'unfit': 'backwards'}), ' (its tie does not show it)')
        self.assertEqual(self.RS.need_mark({'side': 'likely', 'shared': False, 'unfit': 'elsewhere'}), ' (if things change; its tie does not show it)')

    def test_a_measured_line_reads_as_one_sentence_and_the_tie_follows_it(self):
        RS = self.RS
        self.assertEqual(RS.in_line('35% against 30% (Adults who are not parents)'), '35% against 30% (adults who are not parents)')
        self.assertEqual(RS.in_line('2% against No change (Households without children)'), '2% against no change (households without children)')
        self.assertEqual(RS.in_line('79% (Democrats, used as a proxy) against 68% (U.S. adults)'), '79% (Democrats, used as a proxy) against 68% (U.S. adults)')
        self.assertEqual(RS.in_line('50% against About 11% of Nonunion workers'), '50% against about 11% of nonunion workers')
        self.assertEqual(RS.in_line('40% (Students for Fair Admissions members) of Gun Owners of America'), '40% (Students for Fair Admissions members) of Gun Owners of America',
                         'a name keeps its capital')
        self.assertEqual(RS.asked({'q': 'Whether they voted'}, 'q'), '; measure: whether they voted')
        self.assertEqual(RS.asked({'prevalence': '79% of founders viewed abortion as a matter of personal choice', 'prevalence_question': 'View on abortion'},
                                  'prevalence_question'), '', 'a measure the figure already says in other words is not said again')
        self.assertEqual(RS.asked({'reading': '61% of cyclists', 'reading_question': 'Favor or oppose a border wall'}, 'reading_question'),
                         '; measure: favor or oppose a border wall')
        self.assertEqual(RS.lower_lead('Workers not in a union'), 'workers not in a union')
        self.assertEqual(RS.lower_lead('U.S. adults'), 'U.S. adults')
        self.assertEqual(RS.shown_product(0.5, 0.586), RS.shown_product(0.5, 0.594), 'the same factors shown give the same product')
        self.assertEqual(RS.shown_product(0.5, 0.594), '0.30')
        first = self.page.split('id="interests"')[1].split('</table>')[0]
        cells = [text(x) for x in re.findall(r'<td class="t">(.*?)</td>', first)]
        street = next(t for t in cells if 'cannot hit them' in t)
        self.assertLess(street.index('Measured (typed):'), street.index('Tied to this group by:'))
        lock = next(t for t in cells if 'lock a bike' in t)
        self.assertIn('Tied to this group by:', lock)
        self.assertNotIn('Measured', lock, 'an interest nobody has a figure for names no figure and says nothing about it')
        self.assertIn('Anything this page is missing (an interest, story, argument, conclusion, action or division) goes in a GitHub issue', text(self.page))

    def test_the_build_stamp_says_what_it_promises_in_plain_words(self):
        import types
        said = self.RS._stamp(types.SimpleNamespace(prov={'rev': 'abc1234', 'date': '2026-01-01', 'dirty': False}, specs={'x': {}}))
        self.assertIn('Built from revision <code>abc1234</code> of 2026-01-01', said)
        self.assertIn('Every score above', said, 'a typed figure is not computed, so the stamp promises the scores')
        for word in ('edges', 'fetch', 'committed', ' pages.'): self.assertNotIn(word, said)

    def test_a_name_for_what_was_measured_is_not_shown_as_the_sources_words(self):
        asked = self.RS.asked
        self.assertEqual(asked({'q': 'Which worry comes first?'}, 'q'), ', on “Which worry comes first?”')
        self.assertEqual(asked({'q': 'Free trade agreements are a good thing.'}, 'q'), ', on “Free trade agreements are a good thing”')
        self.assertEqual(asked({'q': 'Respondent age'}, 'q'), '; measure: respondent age', 'a name set inside the line starts lower case')
        self.assertEqual(asked({}, 'q'), '')

    def test_the_duplicate_list_leaves_out_two_cells_of_one_group_that_nothing_weighs_together(self):
        import similarity as SIM
        sim, pid = SIM.Similarity(self.c), {self.c.key[p]: p for p in self.c.specs}
        self.assertTrue(sim.one_groups_cells(pid['n1'], pid['n2']), 'two needs of one group')
        self.assertTrue(sim.one_groups_cells(pid['t1'], pid['t2']), 'the claims tying two needs to the group')
        self.assertTrue(sim.one_groups_cells(pid['f1'], pid['t2']), 'a finding under one tie and another tie')
        self.assertFalse(sim.one_groups_cells(pid['f1'], pid['f2']), 'two findings under one tie are weighed together')
        self.assertFalse(sim.one_groups_cells(pid['n1'], pid['r']), 'a page outside the group')
        sim.pairs()
        self.assertIn('one_group', sim.report())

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

    def test_the_page_carries_no_paragraph_written_for_the_group(self):
        """The fixture's group row is given an account of how it is organised, who speaks for it and how well the record
        speaks for it. None of it reaches the page, the tables or an export: a group page is its scored entries."""
        for words in ('Through advocacy groups and neighborhood rides', 'Local advocacy groups.', 'The only survey is a small city poll',
                      'Who They Are', 'How they are organi', 'Who speaks for them', 'Looked For and Not Found', 'No count of cyclists by income could be found'):
            self.assertNotIn(words, self.page)
            self.assertNotIn(words, self.read('groups.html'))
        self.assertNotIn('id="who"', self.page); self.assertNotIn('id="gaps"', self.page)
        self.assertEqual([p for p, _ in self.RS.GROUP_PARTS][:4], ['interests', 'likely', 'shared', 'conflicts'])

    def test_a_ranking_button_is_offered_only_where_it_would_change_the_order(self):
        """The owner, December 2026: "Nothing seems to change when I click on Interest score or Drives". Every Validity
        read 0.50, so ranking by Drives gave the order already shown. The script now leaves out a button whose values
        are all alike or whose order is the one shown, and draws no Rank by line for fewer than two buttons."""
        js = self.RS.RANK_JS
        self.assertIn('keys.length<2', js)
        self.assertRegex(js, r"Object\.keys\(seen\)\.length>1&&!same\(by\(k\[0\]\),base\)")
        self.assertIn(js, self.page)

    def test_the_trail_and_the_heading(self):
        self.assertIn('<p class="crumb"><em><a href="../index.html">Home</a> › <a href="../groups.html">Groups</a></em></p>', self.page)
        self.assertIn('<p class="kind"><a href="../reading.html#group-page">Group</a></p><h1>Denver cyclists</h1>', self.page)
        self.assertIn('Also called bike commuters; people who ride to work. Compared with Denver adults who do not ride.', text(self.page))

    def test_a_name_ending_in_an_abbreviation_ends_its_sentence_once(self):
        was = self.c.groups['cyclists']
        try:
            self.c.groups['cyclists'] = dict(was, also='riders in the U.S.', compare='Workers in the U.S.')
            meta = text(re.search(r'<p class="meta">.*?</p>', self.RS.render_group(self.c, 'cyclists', 'x')).group(0))
        finally:
            self.c.groups['cyclists'] = was
        self.assertEqual(meta.strip(), 'Also called riders in the U.S. Compared with workers in the U.S.')

    def test_a_need_names_the_beliefs_that_list_it(self):
        row = self.page[self.page.index('href="../p/n1.html"'):]
        row = row[:row.index('</tr>')]
        self.assertIn('Listed on: <a href="../p/b.html">Denver should build protected bike lanes on every arterial street</a>', row)

    def test_the_interest_page_names_the_groups_that_hold_it(self):
        self.assertRegex(self.read('p/n1.html'), r'Held by</td><td class="t"><a href="../g/cyclists.html">Denver cyclists</a>')

    def test_the_interests_list_files_a_groups_needs_under_its_name_and_links_its_page(self):
        stake = self.read('interests.html')
        self.assertRegex(stake, r'<h2 id="g-denver-cyclists"><span>Denver cyclists</span><a class="wiki" href="g/cyclists.html">')

    def test_the_interests_list_counts_the_group_pages_that_hold_an_interest(self):
        """It read 0 pages beside an interest two group pages list."""
        lines = {m.group(1): text(m.group(0)) for m in re.finditer(r'<tr><td class="t"><a href="p/(n\d)\.html">.*?</tr>', self.read('interests.html'), re.S)}
        self.assertIn(' 2 pages ', lines['n1'], 'a belief and a group list it'); self.assertIn(' 1 page', lines['n2'], 'one group lists it and no belief does')
        self.assertNotIn(' 0 pages', self.read('interests.html'))

    def test_the_lists_of_groups_and_conflicts(self):
        groups = self.read('groups.html')
        self.assertIn('<a href="g/cyclists.html">Denver cyclists</a>', groups)
        conflicts = self.read('conflicts.html')
        self.assertIn('id="c-transportation-cars-transit-streets"', conflicts)
        self.assertIn('href="../conflicts.html#c-transportation-cars-transit-streets"', self.page)
        self.assertIn('href="groups.html"', self.read('about.html'))
        self.assertIn('id="groups"', self.read('lists.html'))
        self.assertIn('id="conflicts"', self.read('lists.html'))

    def test_a_conflict_cut_onto_a_later_file_is_linked_there(self):
        was = self.RS.LIST_PER
        try:
            self.RS.LIST_PER = 1
            files = self.RS.render_conflicts(self.c, 'Conflicts')
            self.assertGreater(len(files), 1, 'the list was not cut, so this checks nothing')
            for k in {k for k, _, _ in self.RS.conflict_items(self.c)}:
                f, a = self.RS.conflict_href(self.c, k).split('#')
                self.assertIn(f'id="{a}"', files[f], f'{k} is linked to {f}, where its heading is not')
            self.assertTrue(any(self.RS.conflict_href(self.c, k).startswith('conflicts-') for k, _, _ in self.RS.conflict_items(self.c)))
        finally:
            self.RS.LIST_PER = was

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


class ThePeopleAnInterestIsFiledUnder(unittest.TestCase):
    def test_a_group_that_lists_an_interest_names_it_whatever_its_sentence_opens_with(self):
        """The people were read off the sentence alone, so a Republican group's interest stood under Political camps, and a
        list named people under one heading while the page it links to filed them under another (December 2026)."""
        import render_site as RS
        p, e, g = tables()
        next(x for x in p if x['key'] == 'n2')['text'] = 'Parents without a garage want secure places to lock a bike.'
        e.append(dict(page='b', section='interest', side='agree', claim='n2'))
        with tempfile.TemporaryDirectory() as d:
            content, out = os.path.join(d, 'content'), os.path.join(d, 'site')
            IT.write_csv(p, e, content, topics=[dict(key='t', name='Cities')], groups=g)
            RS.build(content, out)
            with open(os.path.join(out, 'interests.html'), encoding='utf-8') as f: stake = f.read()
            with open(os.path.join(out, 'motives.html'), encoding='utf-8') as f: motives = f.read()
        under = stake[:stake.index('p/n2.html')]
        self.assertEqual(re.findall(r'<h2 id="(g-[^"]+)"', under)[-1], 'g-denver-cyclists')
        self.assertNotIn('g-parents', stake)
        self.assertIn('interests.html#g-denver-cyclists', motives)
        self.assertNotIn('g-parents', motives)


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

    def test_every_answer_to_who_rejects_a_story_or_weighs_an_argument_less_names_somebody(self):
        """What nobody has found is not shown and not announced (the owner, December 2026: "Just hide fields that
        don't have findings yet."), so an answer that only says nobody was found is no answer."""
        from groups import apply as A
        said = [(e['page'], v) for e in self.edges if e.get('section') in ('group_story', 'group_premise')
                for f, v in IT.parse_extra(e.get('extra')).items() if f in ('rejected_by', 'weighed_less_by')]
        self.assertTrue(said, 'no group says who rejects a story or weighs an argument less, so nothing was read')
        self.assertEqual([x for x in said if not A.answered(x[1])], [])



def _ev(finding, url, kind='survey', gr='', cr='', cg=''):
    return dict(kind=kind, finding=finding, group_reading=gr, comparison_reading=cr, comparison_group=cg, question='',
                source_title='City poll', publisher='City of Denver', year='2023', url=url, quote='as the source says it')


FOUND = {'key': 'riders', 'research': {
    'name': 'Riders', 'aka': ['bike riders', 'what the owner of the site called them, which the page must not use', 'Cyclists'], 'definition': 'People in Denver who ride a bicycle to work at least weekly.',
    'size': 'About 9,000 commuters in 2023', 'size_evidence': _ev('About 9,000 Denver workers rode a bicycle to work in 2023.', 'https://data.census.gov/a', 'statistics'),
    'organised': 'Through advocacy groups.', 'speaks_for': 'Local advocacy groups.', 'record_note': 'One small city poll.', 'comparison': 'Denver adults',
    'needs': [
        {'need': 'Denver bike commuters need streets where a driver cannot hit them.', 'rung': 'safety', 'value': 'Safety', 'measured_by': 'Cyclist deaths a year',
         'conflict': 'Transportation (cars, transit, streets)', 'status': 'current', 'tie_claim': 'A larger share of Denver bike commuters than of other Denver adults rank traffic safety first.',
         'shared_with_most': False, 'prevalence': '61%',
         'evidence': [_ev('In a 2023 city poll, 61% of Denver bike commuters ranked traffic safety first, against 30% of other adults.', 'https://denvergov.org/poll', gr='61%', cr='30%', cg='other Denver adults'),
                      _ev('In a 2023 city poll, 55% of Denver bike commuters called crashes their top worry.', 'https://denvergov.org/poll2'),
                      _ev('Every Denver bike commuter wears a helmet.', 'https://example.org/made-up')],
         'against': [{'point': 'The 2023 Denver city poll reached 300 bike commuters, too few to split by neighborhood.', 'source_title': 'City poll', 'url': 'https://denvergov.org/poll', 'quote': '300'}]},
        {'need': 'Denver bike commuters need secure places to lock a bike.', 'rung': 'safety', 'conflict': 'race, policing and criminal justice', 'status': 'current',
         'tie_claim': 'Denver bike commuters report theft more often than other Denver adults.', 'evidence': [_ev('Theft is common.', 'https://example.org/gone')], 'against': []},
        {'need': 'Denver bike commuters need lanes kept clear of snow.', 'rung': 'safety', 'conflict': 'transportation', 'status': 'likely',
         'scenario': 'If Denver cuts its snow budget, the bike lanes stay buried from December to March.', 'reasoning': 'Denver bike commuters already ride in winter.',
         'would_confirm': 'Denver bike commuters testify at the snow budget hearing.',
         'tie_claim': 'If Denver cuts its snow budget, Denver bike commuters would object more than other Denver adults.',
         'evidence': [_ev('In 2023, 40% of Denver bike commuters said they ride through the winter.', 'https://denvergov.org/poll')], 'against': []},
        {'need': 'They need a city that listens.', 'rung': 'esteem', 'conflict': 'election rules', 'status': 'current', 'tie_claim': 'They vote.',
         'evidence': [_ev('In 2023, 80% of Denver bike commuters voted in the city election.', 'https://denvergov.org/poll')], 'against': []},
        {'need': 'Denver bike commuters need a city budget that holds.', 'rung': 'esteem', 'conflict': 'taxes and the size of government', 'status': 'current',
         'shared_with_most': True, 'tie_claim': 'Denver bike commuters and other Denver adults rank a balanced city budget about equally.',
         'evidence': [_ev('In 2023, 50% of Denver bike commuters and 52% of other adults ranked a balanced budget as important.', 'https://denvergov.org/poll')], 'against': []},
        {'need': 'Denver bike commuters need parks near home.', 'rung': 'belonging', 'conflict': 'housing and zoning', 'status': 'current',
         'shared_with_most': True, 'tie_claim': 'A larger share of Denver bike commuters than of other Denver adults visit a park weekly.',
         'evidence': [_ev('In 2023, 70% of Denver bike commuters and 66% of other adults visited a park weekly.', 'https://denvergov.org/poll')], 'against': []},
        {'need': 'Denver bike commuters need bike shops close to home.', 'rung': 'safety', 'conflict': 'transportation', 'status': 'current',
         'tie_claim': 'A larger share of Denver bike shop owners than of other Denver business owners like Denver bike commuters.',
         'evidence': [_ev('In 2023, 90% of Denver bike shop owners said they liked bike commuters.', 'https://denvergov.org/poll')], 'against': []}],
    'stories': [{'story': 'Many Denver bike commuters hold that the streets were built for cars and nobody else.', 'rejected_by': 'Most drivers',
                 'evidence': _ev('A Denver bike advocacy group says the streets were built for cars.', 'https://example.org/story', 'platform')},
                {'story': 'Many Denver bike commuters hold that drivers hate them.', 'evidence': _ev('Drivers hate riders.', 'https://example.org/no')}],
    'arguments': [{'premise': 'Crash counts outweigh anecdotes about traffic.', 'weighed_less_by': 'Drivers', 'evidence': _ev('The group cites crash counts.', 'https://example.org/premise', 'platform')}],
    'conclusions': [{'conclusion': 'Protected lanes make streets safer for everyone.', 'stance': 'accepts',
                     'evidence': _ev('In 2023, 80% of riders and 40% of other adults said lanes make streets safer.', 'https://denvergov.org/poll', gr='80%', cr='40%', cg='other adults')},
                    {'conclusion': 'Bike lanes slow emergency vehicles.', 'stance': 'rejects', 'evidence': _ev('In 2023, 10% of riders said lanes slow ambulances.', 'https://denvergov.org/poll')}],
    'record': [{'did': 'Denver bike commuters filled the 2023 council hearing on the Broadway lanes.', 'predicts': [0, 1], 'contradicts': [4],
                'evidence': _ev('The council minutes list 120 speakers for the Broadway lanes.', 'https://denvergov.org/minutes', 'record')}],
    'splits': [{'split': 'Commuters and weekend riders want different routes.', 'evidence': _ev('Commuters and weekend riders answered differently.', 'https://denvergov.org/poll')}],
    'not_found': ['No count of Denver bike commuters by income.']},
    'verdicts': {'items': [
        {'id': 'size', 'verdict': 'confirmed', 'note': ''},
        {'id': 'n0.e0', 'verdict': 'confirmed', 'note': ''},
        {'id': 'n0.e1', 'verdict': 'corrected', 'note': 'the poll says 52%', 'finding': 'In a 2023 city poll, 52% of Denver bike commuters called crashes their top worry | a bar.',
         'url': 'https://denvergov.org/poll2', 'quote': '52%'},
        {'id': 'n0.e2', 'verdict': 'unsupported', 'note': 'not there'},
        {'id': 'n0.a0', 'verdict': 'confirmed', 'note': ''},
        {'id': 'n1.e0', 'verdict': 'unreachable', 'note': ''},
        {'id': 'n2.e0', 'verdict': 'confirmed', 'note': ''},
        {'id': 'n3.e0', 'verdict': 'confirmed', 'note': ''},
        {'id': 'n4.e0', 'verdict': 'confirmed', 'note': ''},
        {'id': 'n5.e0', 'verdict': 'confirmed', 'note': ''},
        {'id': 'n6.e0', 'verdict': 'confirmed', 'note': ''},
        {'id': 's0', 'verdict': 'confirmed', 'note': ''}, {'id': 's1', 'verdict': 'unsupported', 'note': ''},
        {'id': 'a0', 'verdict': 'confirmed', 'note': ''}, {'id': 'c0', 'verdict': 'confirmed', 'note': ''}, {'id': 'c1', 'verdict': 'confirmed', 'note': ''},
        {'id': 'r0', 'verdict': 'confirmed', 'note': ''}, {'id': 'sp0', 'verdict': 'confirmed', 'note': ''}],
        'ties': [{'need': 0, 'tie': 'shown', 'objection': 'A 2023 Denver city poll of 300 bike commuters cannot show a gap of a few points.', 'objection_url': 'https://denvergov.org/poll'},
                 {'need': 2, 'tie': 'not_shown', 'objection': 'Riding in winter does not show that Denver bike commuters would object to a snow budget cut.'},
                 {'need': 4, 'tie': 'shown', 'objection': 'Denver bike commuters and other Denver adults may read the word budget differently.'}]}}
WAVE = {'key': 'riders', 'name': 'Denver bike commuters', 'aka': 'cyclists, bike people', 'also': ['cyclists', 'bike people'],
        'stem': 'riders', 'comparison': 'Denver adults, and other cities where a source allows it', 'compare': 'Denver adults who do not ride'}


# two of three readers found the bike-shop tie backwards (it is about who likes the riders); one reader's lone
# objection to the parks tie is not enough to set it aside
AUDIT = {'riders': {'6': {'unfit': True, 'fault': 'backwards', 'votes': ['backwards', 'none', 'backwards'],
                          'why': ['The tie is about how bike shop owners view the riders.', 'It fits.', 'Shop owners, not riders.']},
                    '5': {'unfit': False, 'fault': 'none', 'votes': ['elsewhere', 'none', 'none'], 'why': ['Parks are elsewhere.', '', '']}}}


class TheFiler(unittest.TestCase):
    """groups/apply.py files only what a second reader confirmed, ties findings to a need only where the tie was
    shown, holds back sentences that cannot stand alone, and leaves a group already filed as it is."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.content = write(os.path.join(cls.dir, 'content'), with_group=False)
        for sub in ('found', 'waves'): os.makedirs(os.path.join(cls.dir, sub))
        json.dump(FOUND, open(os.path.join(cls.dir, 'found', 'riders.json'), 'w'))
        json.dump({'groups': [WAVE]}, open(os.path.join(cls.dir, 'waves', 'wave_x.json'), 'w'))
        json.dump(AUDIT, open(os.path.join(cls.dir, 'audit.json'), 'w'))
        cls.run_filer()
        cls.pages, cls.edges = IT.read_csv(cls.content)
        cls.groups = IT.read_groups(cls.content)
        cls.by = {p['key']: p for p in cls.pages}
        cls.key = {p['text']: p['key'] for p in cls.pages}

    @classmethod
    def run_filer(cls):
        import subprocess
        here = os.path.dirname(os.path.abspath(__file__))
        out = subprocess.run([sys.executable, os.path.join(here, 'groups', 'apply.py'), '--today', '2026-12-19', '--content', cls.content,
                              '--found', os.path.join(cls.dir, 'found'), '--waves', os.path.join(cls.dir, 'waves'),
                              '--audit', os.path.join(cls.dir, 'audit.json')], capture_output=True, text=True)
        assert out.returncode == 0, out.stderr
        return out.stdout

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.dir, ignore_errors=True)

    def rows(self, section): return [e for e in self.edges if e.get('page') == 'riders' and e.get('section') == section]

    def test_the_group_row_keeps_the_neutral_name_and_every_other_name(self):
        g, = self.groups
        self.assertEqual(g['name'], 'Denver bike commuters')
        self.assertEqual(g['also'], 'cyclists; bike people; bike riders')
        self.assertEqual(g['size'], 'About 9,000 commuters in 2023')
        self.assertEqual(g['size_url'], 'https://data.census.gov/a')

    def test_the_line_under_the_title_names_the_comparison_group_and_the_record_does_not_say_it_again(self):
        g, = self.groups
        self.assertEqual(g['compare'], 'Denver adults who do not ride')
        for col in IT.RETIRED['groups']: self.assertNotIn(col, g, 'the filer wrote a paragraph for the group')

    def test_a_need_whose_tie_two_readers_found_unfit_is_filed_with_the_fault_and_a_reason(self):
        shop = next(e for e in self.rows('group_need') if self.by[e['claim']]['text'] == 'Denver bike commuters need bike shops close to home.')
        x = IT.parse_extra(shop['extra'])
        self.assertEqual(x['unfit'], 'backwards')
        self.assertEqual(x['unfit_why'], 'The tie is about how bike shop owners view the riders.')
        self.assertEqual(self.by[shop['drives']]['text'], 'A larger share of Denver bike shop owners than of other Denver business owners like Denver bike commuters.')
        parks = next(e for e in self.rows('group_need') if self.by[e['claim']]['text'] == 'Denver bike commuters need parks near home.')
        self.assertNotIn('unfit', IT.parse_extra(parks['extra']), 'one reader alone does not set a tie aside')

    def test_a_tie_of_the_same_rate_is_common_ground(self):
        from groups import apply as A
        self.assertTrue(A.SAME.search('MAGA Republicans approve of releasing the files at the same rate as U.S. adults.'))
        self.assertFalse(A.SAME.search('A larger share of MAGA Republicans than of U.S. adults favor tariffs.'))

    def test_an_answer_that_names_nobody_is_no_answer(self):
        from groups import apply as A
        for v in ('', 'No survey was found.', 'Not measured among drivers in any survey found.', 'None documented; no poll was opened.',
                  'No group on the record; the survey did not ask other adults.', 'Not shown: the poll asked only riders, so no comparison is known.',
                  'The source did not ask. No other poll was read.', 'nobody was found who does', 'No group.', 'Nobody.', 'None', 'No one.', 'Unknown.', 'N/A',
                  'Not reported.', 'The sources do not say.', 'It is not known who rejects it.', 'Pew did not ask.', "Pew's January 2025 survey did not ask other adults.",
                  'The Cato 2022 poll does not say.', 'The survey read here asked only riders, so no figure for drivers.'):
            self.assertEqual(A.answered(v), '', v)
        for v in ('Most drivers', 'Drivers, though no survey found measures how many.', 'No group mostly rejects it; 41% of drivers do.',
                  'Drivers; no source found gives a figure.', 'Not all drivers: 30% agree with it.', '44% of riders; the source did not ask drivers.',
                  'Nobody Rides Alone, a drivers\u2019 club', 'Notable drivers and their unions', 'No national survey was found; drivers in both counties said so.',
                  # a remark about a survey beside somebody named, a figure beside a remark, and names that open the way "nobody" does
                  "Most drivers, though Pew's January 2025 survey did not ask riders.", "A minority of drivers, since Pew's January 2025 survey did not ask other adults.",
                  'Drivers, who the survey did not ask.', 'No more than 9% of drivers in the survey read here said they would ride.',
                  'Pew asked only drivers, 26% of whom disagreed, so no figure for other adults is published.', 'No survey, but 44% of drivers were found to disagree.',
                  'One in three drivers; no other figure was found.', 'Nobody but the truckers\u2019 union was found to reject it.', 'No Labels was found to reject it.'):
            self.assertEqual(A.answered(v), v, 'an answer that names somebody or gives a figure is kept whole')
        self.assertEqual(A.answered('most drivers'), 'Most drivers')

    def test_a_filed_story_carries_only_an_answer_that_names_somebody(self):
        from groups import apply as A
        story = lambda who: {'story': 'Many riders hold that the streets were built for cars.', 'rejected_by': who, 'evidence': FOUND['research']['stories'][0]['evidence']}
        found = json.loads(json.dumps(FOUND))
        found['research']['stories'] = [story('Most drivers'), story('No survey was found.'), story('')]
        found['research']['stories'][1]['story'] = 'Many riders hold that the city counts cars and not people.'
        found['research']['stories'][2]['story'] = 'Many riders hold that a painted line protects nobody.'
        found['research']['arguments'][0]['weighed_less_by'] = 'Not measured in any survey found.'
        found['verdicts']['items'] = [dict(v, verdict='confirmed') if v['id'] == 's1' else v for v in found['verdicts']['items']]
        found['verdicts']['items'].append(dict(next(v for v in found['verdicts']['items'] if v['id'] == 's1'), id='s2'))
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        done = A.trial(write(d, with_group=False), WAVE, found, AUDIT.get('riders'), '2026-12-19')
        by = {e['text']: IT.parse_extra(e.get('extra')) for e in done.edges if e['section'] in ('group_story', 'group_premise')}
        self.assertEqual(by['Many riders hold that the streets were built for cars.'].get('rejected_by'), 'Most drivers')
        self.assertNotIn('rejected_by', by['Many riders hold that the city counts cars and not people.'])
        self.assertNotIn('rejected_by', by['Many riders hold that a painted line protects nobody.'], 'nobody was asked, so nothing is filed and the report below has no line for it')
        self.assertNotIn('weighed_less_by', by['Crash counts outweigh anecdotes about traffic.'])
        # what was not filed is said in the report the filer prints, so nobody's answer goes without a word
        left = [d for d in done.report['riders']['dropped'] if d['why'] == 'an answer that names nobody']
        self.assertEqual(sorted((d['what'], d['text']) for d in left), [('rejected_by', 'No survey was found.'), ('weighed_less_by', 'Not measured in any survey found.')])

    def test_a_name_that_repeats_one_already_listed_is_left_out(self):
        from groups import apply as A
        for a, b in (('MAGA supporters', 'MAGA movement supporters'), ('transit-dependent riders', 'transit-dependent riders in Denver'),
                     ('child-free women', 'childfree women')):
            self.assertTrue(A.alike(a, b), (a, b))
        for a, b in (('MAGA', 'MAGA Republicans'), ('Mormons', 'Latter-day Saints'), ('U.S. Muslims', 'Muslims in the United States'),
                     ('Latter-day Saints', 'members of The Church of Jesus Christ of Latter-day Saints')):
            self.assertFalse(A.alike(a, b), (a, b))

    def test_the_measured_line_compares_the_group_with_whom_the_tie_does(self):
        from groups import apply as A
        men, parents = {'comparison_group': 'men 50 and older without children'}, {'comparison_group': 'parents 50 and older'}
        self.assertIs(A.measured_by_tie('A larger share of women 50 and older without children than of parents 50 and older say they worry about care.',
                                        [men, parents]), parents)
        self.assertIs(A.measured_by_tie('A larger share of women 50 and older without children than of men 50 and older without children say so.',
                                        [men, parents]), men)
        self.assertIs(A.measured_by_tie('Women without children mostly live alone.', [men, parents]), men, 'with no comparison named, the first stands')

    def test_a_reading_names_its_comparison_once_and_keeps_its_caveats_without_nesting(self):
        from groups import apply as A
        self.assertEqual(A.read_as('58% of Reform Jews', '37% of U.S. adults; 23% of Orthodox Jews', 'U.S. adults'),
                         '58% of Reform Jews against 37% of U.S. adults; 23% of Orthodox Jews')
        self.assertEqual(A.read_as('80% Democratic', '29% Democratic', 'Orthodox Jewish voters (small sample)'),
                         '80% Democratic against 29% Democratic (Orthodox Jewish voters, small sample)', 'a caveat stays')
        self.assertEqual(A.read_as('84% approve', '84% approve (non-MAGA Republicans 75%)', 'U.S. adults voters in 2025'),
                         '84% approve against 84% approve (U.S. adults voters in 2025; non-MAGA Republicans 75%)',
                         'the comparison is named before its note, so the name is not read as the note\'s group')
        self.assertEqual(A.read_as('84% approve', '84% approve (non-MAGA Republicans 75%)', 'U.S. adults voters in 2025', note_first=True),
                         '84% approve against 84% approve, non-MAGA Republicans 75% (U.S. adults voters in 2025)', 'the form filed before')
        self.assertEqual(A.read_as('8% too much; 74% about right', '53% too much; 32% about right (non-MAGA Republicans: 34% too much)', 'U.S. adults'),
                         '8% too much; 74% about right against 53% too much; 32% about right (U.S. adults; non-MAGA Republicans: 34% too much)')
        self.assertEqual(A.read_as('50%', '39%', 'men 50 and older without children'), '50% against 39% of men 50 and older without children',
                         'a bare share is a share of the comparison group')
        self.assertEqual(A.read_as('About 8 in 10 Asian adults', 'About 8 in 10', 'U.S. adults'), 'About 8 in 10 Asian adults against About 8 in 10 U.S. adults')
        self.assertEqual(A.read_as('$52,000', '$75,000', 'White households (2022)'), '$52,000 against $75,000 (White households, 2022)',
                         'a figure that is not a share is not a share of anyone')
        self.assertEqual(A.read_as('81% (61% same, 20% more)', '86% (67% same, 19% more)', 'U.S. adults'),
                         '81% (61% same, 20% more) against 86% of U.S. adults (67% same, 19% more)',
                         'a share with a note names whose share it is before the note, as the group\'s figure does')
        self.assertEqual(A.read_as('79%', 'about two-thirds', 'U.S.-born adults'), '79% against about two-thirds of U.S.-born adults',
                         'a share in words is a share of the comparison group, as a share in figures is')
        self.assertEqual(A.read_as('$10,400', '$396,200', 'Homeowner families'), '$10,400 against $396,200 (homeowner families)',
                         'a common word in brackets starts lower case')
        self.assertEqual(A.more_than('U.S. adults who are not LGBTQ, or, where a source gives no figure for them, the group named beside each figure', 'Figures on this page compare the group with U.S. adults who are not LGBTQ. '
                                     'Where a source reports only all U.S. adults, the comparison is all U.S. adults.'),
                         'Where a source reports only all U.S. adults, the comparison is all U.S. adults.',
                         'a sentence ending in a name in capitals ends there, and "U.S." ends none')
        self.assertEqual(A.read_as('56%', 'about 40% (16 points lower)', 'Religiously affiliated adults'),
                         '56% against about 40% of religiously affiliated adults (16 points lower)')
        self.assertEqual(A.read_as('284,101 unionized workers on strike', '5,577 nonunionized workers on strike', 'Nonunion workers'),
                         '284,101 unionized workers on strike against 5,577 nonunionized workers on strike',
                         'a figure that names its group in a longer form of the word names it')

    def test_an_answer_both_figures_count_is_said_once(self):
        from groups import apply as A
        self.assertEqual(A.read_as('43% of gun owners favor a ban', '77% favor a ban', 'U.S. adults who do not own a gun'),
                         'Favor a ban: 43% of gun owners against 77% of U.S. adults who do not own a gun')
        self.assertEqual(A.read_as('29% aged 65 or older', '18% aged 65 or older', 'Non-MAGA Republicans'), 'Aged 65 or older: 29% against 18% of non-MAGA Republicans')
        self.assertEqual(A.read_as('85% very important', '81% very important', 'All registered voters'), 'Very important: 85% against 81% of all registered voters')
        for gr, cr in (('30% of Black adults', '20% of White adults'), ('58% of Reform Jews', '37% of U.S. adults; 23% of Orthodox Jews'),
                       ('80% Democratic', '29% Democratic'), ('About 8 in 10', '6 in 10'),
                       ('51% cost too many jobs, 46% worth the cost', '38% cost too many jobs, 60% worth the cost'),
                       ('$246.9 million', '$30.2 million'), ('62% of bus riders', '62% of rail riders'),
                       ('85% of Democrats and Democratic-leaning independents', '60% of Republicans and Republican-leaning independents')):
            self.assertNotIn(':', A.read_as(gr, cr, 'U.S. adults'), 'who is counted, a name or a figure is not an answer both share')
        import render_site as R
        self.assertEqual(R.strip_period('Women need IVF.'), 'Women need IVF')
        self.assertEqual(R.strip_period('Adults born in the U.S.'), 'Adults born in the U.S.')

    def test_a_researcher_writing_in_the_first_person_is_reworded(self):
        from groups import apply as A
        for said, reads in (('No group speaks for them in any source I opened.', 'No group speaks for them in any source consulted.'),
                            ('I read the poll only through a news report.', 'The poll was read only through a news report.'),
                            ('The record is thin because I found no survey.', 'The record is thin because no survey was found.'),
                            ('Two polls are old. I found no newer survey that reports the same segments.',
                             'Two polls are old. No newer survey was found that reports the same segments.'),
                            ('I found no source confirming that the party campaigned.', 'No source was found confirming that the party campaigned.'),
                            ('I opened no source on IVF costs, so it rests on reasons.', 'No source was found on IVF costs, so it rests on reasons.')):
            self.assertEqual(A.cap(said), reads)
            self.assertIsNone(A.bad_words(A.cap(said)))
        self.assertIn('first person', A.bad_words(A.cap('The Democratic Party better fits my politics than the Republican Party does.')),
                      'a claim still in the first person once reworded is held, because nobody is speaking on its page')
        self.assertIsNone(A.bad_words("A Denver council member said the state had 'infringed upon our local control' in the vote."),
                          'words inside quotation marks are someone quoted, not the claim speaking')
        self.assertFalse(A.speaks('url: https://example.org/what-we-do | checked: 2026-12-19'), 'a web address is not a sentence')

    def test_a_need_and_its_tie_have_addresses_a_reader_can_read(self):
        for e in self.rows('group_need'):
            self.assertTrue(e['claim'].startswith('riders-need-'), e['claim'])
            self.assertTrue(e['drives'].startswith('riders-tie-'), e['drives'])

    def test_only_a_need_with_a_confirmed_finding_and_words_that_stand_alone_is_filed(self):
        needs = self.rows('group_need')
        names = [self.by[e['claim']]['text'] for e in needs]
        self.assertEqual(names, ['Denver bike commuters need streets where a driver cannot hit them.',
                                 'Denver bike commuters need lanes kept clear of snow.',
                                 'Denver bike commuters need a city budget that holds.',
                                 'Denver bike commuters need parks near home.',
                                 'Denver bike commuters need bike shops close to home.'])
        self.assertTrue(all(self.by[e['claim']]['kind'] == 'interest' for e in needs))
        self.assertNotIn('They need a city that listens.', self.key)
        self.assertNotIn('Denver bike commuters need secure places to lock a bike.', self.key)

    def test_a_need_row_carries_its_tie_conflict_and_typed_readings(self):
        first, likely, shared, parks, _shop = self.rows('group_need')
        x = IT.parse_extra(first['extra'])
        self.assertEqual(self.by[first['drives']]['text'], 'A larger share of Denver bike commuters than of other Denver adults rank traffic safety first.')
        self.assertEqual(first['category'], 'Transportation (cars, transit, streets)')
        self.assertEqual(x['reading'], '61% against 30% of other Denver adults')
        self.assertEqual(x['reading_source'], 'City of Denver, City poll (2023)')
        self.assertEqual(likely['side'], 'likely')
        self.assertEqual(likely['text'], 'If Denver cuts its snow budget, the bike lanes stay buried from December to March.')
        self.assertEqual(likely['category'], 'Transportation (cars, transit, streets)')
        lx = IT.parse_extra(likely['extra'])
        self.assertEqual(lx['confirm'], 'Denver bike commuters testify at the snow budget hearing.')
        self.assertEqual(lx['why'], 'Denver bike commuters already ride in winter.')
        self.assertEqual(IT.parse_extra(shared['extra'])['shared'], 'yes')
        self.assertNotIn('shared', IT.parse_extra(parks['extra']), 'a need whose tie claims a gap was filed as common ground')

    def test_only_confirmed_findings_go_under_a_tie_and_only_where_the_tie_was_shown(self):
        first, likely = self.rows('group_need')[:2]
        under = [e for e in self.edges if e['page'] == first['drives']]
        agree = [self.by[e['claim']]['text'] for e in under if e['section'] == 'evidence' and e['side'] == 'agree']
        self.assertEqual(agree, ['In a 2023 city poll, 61% of Denver bike commuters ranked traffic safety first, against 30% of other adults.',
                                 'In a 2023 city poll, 52% of Denver bike commuters called crashes their top worry %7C a bar.'.replace('%7C', '|')])
        for e in under:
            if e['section'] == 'evidence' and e['side'] == 'agree':
                self.assertEqual(self.by[e['claim']]['etype'], 'statistics', 'a poll figure the pollster published starts as data')
                self.assertEqual(IT.parse_extra(e['extra'])['checked'], '2026-12-19')
        against = [e for e in under if e['section'] == 'evidence' and e['side'] == 'disagree']
        self.assertEqual(len(against), 1, 'the confirmed reason to doubt the tie is not filed against it')
        obj, = [e for e in under if e['section'] == 'argument']
        self.assertEqual((obj['side'], self.by[obj['claim']]['etype']), ('disagree', 'news'), 'an objection with a source starts from its host')
        self.assertEqual([e['section'] for e in self.edges if e['page'] == likely['drives']], ['argument'],
                         'findings were filed under a tie the second reader found not shown')
        self.assertNotIn('Every Denver bike commuter wears a helmet.', self.key)

    def test_the_said_rows_need_a_confirmed_source(self):
        stories = self.rows('group_story')
        self.assertEqual([e['text'] for e in stories], ['Many Denver bike commuters hold that the streets were built for cars and nobody else.'])
        self.assertEqual(IT.parse_extra(stories[0]['extra'])['url'], 'https://example.org/story')
        self.assertEqual([e['side'] for e in self.rows('group_conclusion')], ['accepts', 'rejects'])
        self.assertEqual(IT.parse_extra(self.rows('group_conclusion')[0]['extra'])['reading'], '80% against 40% of other adults')
        rec, = self.rows('group_record')
        x = IT.parse_extra(rec['extra'])
        first, _, shared = self.rows('group_need')[:3]
        self.assertEqual((x['fits'], x['cuts']), (first['claim'], shared['claim']), 'a need that was not filed is named on the record')
        self.assertEqual([e['text'] for e in self.rows('group_gap')][0], 'No count of Denver bike commuters by income.')
        self.assertEqual(len(self.rows('group_split')), 1)

    def test_every_new_page_stands_alone(self):
        import standalone as S
        for p in self.pages:
            if p['key'] not in ('b', 'r', 'n1', 'n2', 'n3', 'n4', 't1', 'f1', 'f2', 't2', 'o1'):
                self.assertIsNone(S.why(p['text']), p['text'])
                self.assertNotIn('\u2014', p['text'])

    def test_the_page_builds_and_reads_the_numbers_from_the_pages(self):
        import render_site as RS
        c = RS.Corpus(self.content, 'x')
        needs = {c.key[n['pid']]: n for n in RS.group_needs(c, 'riders')}
        first, likely, shared = self.rows('group_need')[:3]
        self.assertGreater(needs[first['claim']]['drives'], 0.55)
        self.assertAlmostEqual(needs[likely['claim']]['drives'], 0.5, places=9)
        c.prov = {}  # set by build(), which this does not run
        h = RS.render_group(c, 'riders', 'x')
        self.assertIn('Why the interest would follow: Denver bike commuters already ride in winter.', text(h))
        self.assertNotIn('Listed on:', text(h), 'a need no belief lists names a belief')
        common = h[h.index('id="shared"'):]
        self.assertIn(RS.tip_attr(RS.DRIVES_SHARED_TIP), common, 'Drives in Common Ground says the need moves the group more than others')
        shop = next(n for n in needs.values() if RS.strip_period(c.text(n['pid'])) == 'Denver bike commuters need bike shops close to home')
        self.assertIsNone(shop['drives']); self.assertIsNone(shop['score'])
        now = h[h.index('id="interests"'):h.index('id="likely"')]
        last = now.rindex('<tr data-score')
        self.assertIn('bike shops close to home', text(now[last:]), 'a need whose tie does not bear on it is listed last')
        self.assertIn('Tie offered:', text(now[last:]))
        self.assertIn('Why the tie does not show this interest: The tie is about how bike shop owners view the riders.', text(now[last:]))
        self.assertEqual(text(now[last:]).count('not shown'), 2, 'Drives and the Interest score both read not shown')
        self.assertIn('data-score="-1.000000"', now[last:])

    def test_marking_a_group_already_filed_changes_only_the_marked_row(self):
        d = tempfile.mkdtemp()
        try:
            content = os.path.join(d, 'content'); shutil.copytree(self.content, content)
            first = self.rows('group_need')[0]
            json.dump({'riders': {'0': {'unfit': True, 'fault': 'elsewhere', 'votes': ['elsewhere'] * 3, 'why': ['Crashes are not streets.'] * 3}}},
                      open(os.path.join(d, 'audit.json'), 'w'))
            import subprocess
            here = os.path.dirname(os.path.abspath(__file__))
            out = subprocess.run([sys.executable, os.path.join(here, 'groups', 'apply.py'), '--today', '2026-12-19', '--content', content,
                                  '--found', os.path.join(self.dir, 'found'), '--waves', os.path.join(self.dir, 'waves'),
                                  '--audit', os.path.join(d, 'audit.json')], capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn('1 unfit ties marked', out.stdout)
            pages, edges = IT.read_csv(content)
            self.assertEqual(len(edges), len(self.edges)); self.assertEqual(len(pages), len(self.pages))
            changed = [(a, b) for a, b in zip(self.edges, edges) if a != b]
            self.assertEqual(len(changed), 1)
            (was, now), = changed
            self.assertEqual(was['claim'], first['claim'])
            self.assertEqual({k: v for k, v in now.items() if k != 'extra'}, {k: v for k, v in was.items() if k != 'extra'})
            self.assertEqual(IT.parse_extra(now['extra'])['unfit'], 'elsewhere')
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_a_group_filed_before_its_figures_carried_their_question_takes_it_and_nothing_else(self):
        d = tempfile.mkdtemp()
        try:
            content = os.path.join(d, 'content'); shutil.copytree(self.content, content)
            found = json.loads(json.dumps(FOUND))
            found['research']['needs'][0]['evidence'][0]['question'] = 'Which worry about city streets comes first?'
            found['research']['conclusions'][0]['evidence']['question'] = 'Do protected lanes make streets safer?'
            os.makedirs(os.path.join(d, 'found')); json.dump(found, open(os.path.join(d, 'found', 'riders.json'), 'w'))
            import subprocess
            here = os.path.dirname(os.path.abspath(__file__))
            out = subprocess.run([sys.executable, os.path.join(here, 'groups', 'apply.py'), '--today', '2026-12-19', '--content', content,
                                  '--found', os.path.join(d, 'found'), '--waves', os.path.join(self.dir, 'waves'),
                                  '--audit', os.path.join(self.dir, 'audit.json')], capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn('2 typed figures given the question they answer', out.stdout)
            pages, edges = IT.read_csv(content)
            changed = [(a, b) for a, b in zip(self.edges, edges) if a != b]
            self.assertEqual((len(edges), len(pages), len(changed)), (len(self.edges), len(self.pages), 2))
            for was, now in changed:
                x, y = IT.parse_extra(was['extra']), IT.parse_extra(now['extra'])
                ask = {k: v for k, v in y.items() if k not in x}
                self.assertEqual({k: v for k, v in y.items() if k in x}, x, 'nothing else on the row moves')
                self.assertEqual(list(ask), ['reading_question'])
            self.assertEqual(sorted(IT.parse_extra(b['extra'])['reading_question'] for _, b in changed),
                             ['Do protected lanes make streets safer?', 'Which worry about city streets comes first?'])
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def refile(self, d, found=None, edits=None):
        import subprocess
        here = os.path.dirname(os.path.abspath(__file__))
        fd = os.path.join(self.dir, 'found')
        if found is not None:
            fd = os.path.join(d, 'found'); os.makedirs(fd); json.dump(found, open(os.path.join(fd, 'riders.json'), 'w'))
        ed = os.path.join(d, 'edits'); os.makedirs(ed, exist_ok=True)
        if edits is not None: json.dump({'edits': edits}, open(os.path.join(ed, 'riders.json'), 'w'))
        out = subprocess.run([sys.executable, os.path.join(here, 'groups', 'apply.py'), '--today', '2026-12-19', '--content', os.path.join(d, 'content'),
                              '--found', fd, '--waves', os.path.join(self.dir, 'waves'), '--edits', ed,
                              '--audit', os.path.join(self.dir, 'audit.json')], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        return out.stdout

    def test_a_reading_filed_the_first_way_is_restated_and_an_edited_one_is_not(self):
        from groups import apply as A
        old = A.read_as_first('61%', '30%', 'other Denver adults')
        self.assertEqual(old, '61% against 30% (other Denver adults)')
        for stored, want in ((old, '61% against 30% of other Denver adults'),
                             ('61% against 30% (other Denver adults, by hand)', '61% against 30% (other Denver adults, by hand)')):
            d = tempfile.mkdtemp()
            try:
                content = os.path.join(d, 'content'); shutil.copytree(self.content, content)
                pages, edges = IT.read_csv(content)
                first = next(e for e in edges if e['page'] == 'riders' and e['section'] == 'group_need')
                x = IT.parse_extra(first['extra']); x['reading'] = stored; first['extra'] = IT.fmt_extra(x)
                IT.write_csv(pages, edges, content)
                out = self.refile(d)
                self.assertEqual(stored != want, '1 typed figures restated' in out, out)
                _, after = IT.read_csv(content)
                got = next(e for e in after if e['page'] == 'riders' and e['section'] == 'group_need')
                self.assertEqual(IT.parse_extra(got['extra'])['reading'], want)
            finally:
                shutil.rmtree(d, ignore_errors=True)

    def test_a_reading_filed_with_its_comparison_named_after_a_note_is_restated(self):
        from groups import apply as A
        found = json.loads(json.dumps(FOUND))
        ev = found['research']['needs'][0]['evidence'][0]; ev['comparison_reading'] = '30 riders (small sample)'
        stored = A.read_as('61%', '30 riders (small sample)', 'other Denver adults', note_first=True)
        self.assertEqual(stored, '61% against 30 riders, small sample (other Denver adults)')
        d = tempfile.mkdtemp()
        try:
            content = os.path.join(d, 'content'); shutil.copytree(self.content, content)
            pages, edges = IT.read_csv(content)
            first = next(e for e in edges if e['page'] == 'riders' and e['section'] == 'group_need')
            x = IT.parse_extra(first['extra']); x['reading'] = stored; first['extra'] = IT.fmt_extra(x)
            IT.write_csv(pages, edges, content)
            self.assertIn('1 typed figures restated', self.refile(d, found))
            got = next(e for e in IT.read_csv(content)[1] if e['page'] == 'riders' and e['section'] == 'group_need')
            self.assertEqual(IT.parse_extra(got['extra'])['reading'], '61% against 30 riders (other Denver adults; small sample)')
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_a_question_an_editor_dropped_is_not_put_back_on_a_group_already_filed(self):
        d = tempfile.mkdtemp()
        try:
            content = os.path.join(d, 'content'); shutil.copytree(self.content, content)
            found = json.loads(json.dumps(FOUND))
            found['research']['needs'][0]['evidence'][0]['question'] = 'Crashes'
            drop = [{'path': 'research.needs[0].evidence[0].question', 'action': 'drop', 'from': 'Crashes', 'to': '', 'why': 'a topic, not a question'}]
            self.assertIn('1 typed figures given the question they answer', self.refile(d, found))
            shutil.rmtree(content); shutil.copytree(self.content, content); shutil.rmtree(os.path.join(d, 'found'))
            out = self.refile(d, found, drop)
            self.assertNotIn('given the question', out)
            self.assertEqual(IT.read_csv(content)[1], self.edges)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_a_group_filed_before_its_page_was_read_takes_later_edits_where_they_stand(self):
        d = tempfile.mkdtemp()
        try:
            content = os.path.join(d, 'content'); shutil.copytree(self.content, content)
            r, v = FOUND['research'], FOUND['verdicts']['items']
            pages, edges = IT.read_csv(content)
            # a person has since changed the published premise, so the edit written for the filed words must not land
            mine = next(e for e in edges if e.get('page') == 'riders' and e.get('section') == 'group_premise')
            mine['text'] = 'Crash counts outweigh stories about traffic.'
            IT.write_csv(pages, edges, content, topics=IT.read_topics(content), groups=IT.read_groups(content))
            pages, edges = IT.read_csv(content)
            later = [
                {'path': 'research.needs[0].tie_claim', 'action': 'reword', 'from': r['needs'][0]['tie_claim'],
                 'to': 'A larger share of Denver bike commuters than of other Denver adults ranked traffic safety first in 2023.', 'round': 1},
                {'path': 'research.splits[0].split', 'action': 'reword', 'from': r['splits'][0]['split'], 'to': 'Commuters and weekend riders want different bike routes.', 'round': 1},
                {'path': 'verdicts.items[2].finding', 'action': 'reword', 'from': v[2]['finding'],
                 'to': 'In a 2023 city poll, 52% of Denver bike commuters called crashes their top worry.', 'round': 1},
                {'path': 'research.record[0].contradicts', 'action': 'unlink', 'from': '4', 'to': '', 'round': 1},
                {'path': 'research.stories[0]', 'action': 'drop', 'from': r['stories'][0]['story'], 'to': '', 'round': 1},
                {'path': 'research.arguments[0].premise', 'action': 'reword', 'from': r['arguments'][0]['premise'], 'to': 'Crash counts outweigh anecdotes.', 'round': 1}]
            ed = os.path.join(d, 'edits'); os.makedirs(ed)
            with open(os.path.join(ed, 'riders.json'), 'w') as fh: json.dump({'key': 'riders', 'edits': later, 'filed_after_round': 0}, fh)
            import subprocess
            here = os.path.dirname(os.path.abspath(__file__))
            run = lambda: subprocess.run([sys.executable, os.path.join(here, 'groups', 'apply.py'), '--today', '2026-12-20', '--content', content,
                                          '--found', os.path.join(self.dir, 'found'), '--waves', os.path.join(self.dir, 'waves'), '--edits', ed,
                                          '--audit', os.path.join(self.dir, 'audit.json'), '--report', os.path.join(d, 'report.json')], capture_output=True, text=True)
            out = run()
            self.assertEqual(out.returncode, 0, out.stderr)
            p2, e2 = IT.read_csv(content)
            text = {p['key']: p['text'] for p in p2}
            self.assertEqual([p['key'] for p in p2], [p['key'] for p in pages], 'every page keeps its address and no page is added')
            self.assertEqual([(e.get('page'), e.get('section'), e.get('claim')) for e in e2], [(e.get('page'), e.get('section'), e.get('claim')) for e in edges],
                             'no row is added, taken down or moved')
            need0 = next(e for e in e2 if e.get('page') == 'riders' and e.get('section') == 'group_need')
            self.assertEqual(text[need0['drives']], 'A larger share of Denver bike commuters than of other Denver adults ranked traffic safety first in 2023.')
            self.assertIn('In a 2023 city poll, 52% of Denver bike commuters called crashes their top worry.', text.values())
            self.assertNotIn(v[2]['finding'], text.values())
            row = lambda s: [e for e in e2 if e.get('page') == 'riders' and e.get('section') == s]
            self.assertEqual([e['text'] for e in row('group_split')], ['Commuters and weekend riders want different bike routes.'])
            self.assertEqual([e['text'] for e in row('group_story')], [r['stories'][0]['story']], 'a drop takes nothing published down')
            self.assertEqual([e['text'] for e in row('group_premise')], ['Crash counts outweigh stories about traffic.'], 'what a person changed is kept')
            rec, = row('group_record')
            self.assertFalse(IT.parse_extra(rec.get('extra')).get('cuts'), 'the wrong link is taken off and the entry kept')
            self.assertTrue(IT.parse_extra(rec.get('extra')).get('fits'))
            with open(os.path.join(d, 'report.json')) as fh: rep = json.load(fh)['riders']
            self.assertEqual([e['action'] for e in rep['edits_refused']], ['drop'])
            self.assertEqual([b['want'] for b in rep['not_restated']], ['Crash counts outweigh anecdotes.'])
            with open(os.path.join(content, 'edges.csv')) as fh: e_once = fh.read()
            with open(os.path.join(content, 'pages.csv')) as fh: p_once = fh.read()
            out = run()
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn('restate 0 published sentences', out.stdout)
            with open(os.path.join(content, 'edges.csv')) as fh: self.assertEqual(fh.read(), e_once, 'filing again changes nothing')
            with open(os.path.join(content, 'pages.csv')) as fh: self.assertEqual(fh.read(), p_once)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_a_reading_in_an_older_form_takes_the_current_one_only_where_its_figures_are_the_same(self):
        d = tempfile.mkdtemp()
        try:
            content = os.path.join(d, 'content'); shutil.copytree(self.content, content)
            pages, edges = IT.read_csv(content)
            need0 = next(e for e in edges if e.get('page') == 'riders' and e.get('section') == 'group_need')
            con0 = next(e for e in edges if e.get('page') == 'riders' and e.get('section') == 'group_conclusion')
            now0, nowc = IT.parse_extra(need0['extra'])['reading'], IT.parse_extra(con0['extra'])['reading']
            for e, older in ((need0, '61% against 30% (other Denver adults)'), (con0, '80% against 41% (other adults)')):
                x = IT.parse_extra(e['extra']); x['reading'] = older; e['extra'] = IT.fmt_extra(x)
            IT.write_csv(pages, edges, content, topics=IT.read_topics(content), groups=IT.read_groups(content))
            ed = os.path.join(d, 'edits'); os.makedirs(ed)
            with open(os.path.join(ed, 'riders.json'), 'w') as fh: json.dump({'key': 'riders', 'edits': [], 'filed_after_round': 0}, fh)
            import subprocess
            here = os.path.dirname(os.path.abspath(__file__))
            out = subprocess.run([sys.executable, os.path.join(here, 'groups', 'apply.py'), '--today', '2026-12-20', '--content', content,
                                  '--found', os.path.join(self.dir, 'found'), '--waves', os.path.join(self.dir, 'waves'), '--edits', ed,
                                  '--audit', os.path.join(self.dir, 'audit.json')], capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            _, e2 = IT.read_csv(content)
            got = lambda s: IT.parse_extra(next(e for e in e2 if e.get('page') == 'riders' and e.get('section') == s)['extra'])['reading']
            self.assertEqual(got('group_need'), now0, 'the same figures in an older form take the form the filer writes now')
            self.assertEqual(got('group_conclusion'), '80% against 41% (other adults)', 'a reading whose figures differ is left as it is')
            self.assertNotEqual(nowc, '80% against 41% (other adults)')
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_a_reading_reworded_after_filing_is_counted_once_and_not_again(self):
        import subprocess
        d = tempfile.mkdtemp()
        try:
            content = os.path.join(d, 'content'); shutil.copytree(self.content, content)
            ed = os.path.join(d, 'edits'); os.makedirs(ed)
            edit = {'path': 'research.needs[0].evidence[0].group_reading', 'action': 'reword', 'from': '61%', 'to': '61% of Denver bike commuters polled',
                    'why': 'names who was polled', 'round': 1}
            with open(os.path.join(ed, 'riders.json'), 'w') as fh: json.dump({'key': 'riders', 'edits': [edit], 'filed_after_round': 0}, fh)
            here = os.path.dirname(os.path.abspath(__file__))
            run = lambda: subprocess.run([sys.executable, os.path.join(here, 'groups', 'apply.py'), '--today', '2026-12-20', '--content', content,
                                          '--found', os.path.join(self.dir, 'found'), '--waves', os.path.join(self.dir, 'waves'), '--edits', ed,
                                          '--audit', os.path.join(self.dir, 'audit.json')], capture_output=True, text=True)
            first = run(); self.assertEqual(first.returncode, 0, first.stderr)
            self.assertNotIn('restate 0 published', first.stdout)
            need0 = next(e for e in IT.read_csv(content)[1] if e.get('page') == 'riders' and e.get('section') == 'group_need')
            self.assertIn('61% of Denver bike commuters polled', IT.parse_extra(need0['extra'])['reading'])
            with open(os.path.join(content, 'edges.csv')) as fh: once = fh.read()
            again = run(); self.assertEqual(again.returncode, 0, again.stderr)
            self.assertIn('restate 0 published sentences', again.stdout, 'a reading already in its new words is not counted as restated again')
            with open(os.path.join(content, 'edges.csv')) as fh: self.assertEqual(fh.read(), once)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_filing_again_changes_nothing(self):
        with open(os.path.join(self.content, 'edges.csv')) as fh: before = fh.read()
        self.assertIn('already filed', self.run_filer())
        with open(os.path.join(self.content, 'edges.csv')) as fh: self.assertEqual(fh.read(), before)


EDITS = [
    {'path': 'research.needs[0].tie_claim', 'action': 'reword', 'from': 'A larger share of Denver bike commuters than of other Denver adults rank traffic safety first.',
     'to': 'A larger share of Denver bike commuters than of other Denver adults ranked traffic safety first in 2023.', 'why': 'the poll is from 2023'},
    {'path': 'research.stories[0]', 'action': 'drop', 'from': 'Many Denver bike commuters hold that the streets were built for cars and nobody else.', 'to': '',
     'why': 'an advocacy group said it, not the riders'},
    {'path': 'research.aka[0]', 'action': 'drop', 'from': 'bike riders', 'to': '', 'why': 'a wider population'},
    {'path': 'research.splits[0]', 'action': 'reword', 'from': 'Commuters and weekend riders want different routes.',
     'to': 'Commuters and weekend riders want different bike routes.', 'why': 'an entry named whole stands for its sentence'},
    {'path': 'research.not_found[0]', 'action': 'drop', 'from': 'No count of Denver bike commuters by income.', 'to': '', 'why': 'said twice'},
    {'path': 'verdicts.items[2].finding', 'action': 'reword', 'from': 'In a 2023 city poll, 52% of Denver bike commuters called crashes their top worry | a bar.',
     'to': 'In a 2023 city poll, 52% of Denver bike commuters called crashes their top worry.', 'why': 'a stray bar'},
    # each of these is refused, and filing goes on without it
    {'path': 'research.needs[1]', 'action': 'drop', 'from': 'Denver bike commuters need secure places to lock a bike.', 'to': '', 'why': 'weak'},
    {'path': 'research.splits[0].split', 'action': 'reword', 'from': 'Commuters and weekend riders want other routes.', 'to': 'Anything.', 'why': 'stale words'},
    {'path': 'research.record[0]', 'action': 'reword', 'from': 'Something the entry never said.', 'to': 'Anything.', 'why': 'no sentence of the entry'},
    {'path': 'verdicts.items[1].finding', 'action': 'reword', 'from': '', 'to': 'Anything.', 'why': 'a confirmed item'},
    {'path': 'research.needs[40].need', 'action': 'reword', 'from': 'x', 'to': 'y', 'why': 'no such need'},
]


class AnEntryUnderTheWrongHeading(unittest.TestCase):
    """Two page readers found entries on the first group pages filed under a heading they do not belong under: a story
    shown only by its tellers' critics, a division that is about people outside the group. Nothing filed is taken
    down, so the entry stays; it is listed last under its heading with the reason (groups/misfit.json)."""

    def test_the_filer_marks_the_entry_and_a_second_run_changes_nothing(self):
        from groups import apply as A
        _, edges, _ = tables()
        entries = [dict(section='group_story', opens='Many Denver cyclists hold that the streets were built for cars',
                        why='Its only source is one advocacy group | not riders.')]
        self.assertEqual(A.mark_misfits(edges, 'cyclists', entries), 1)
        story = next(e for e in edges if e['section'] == 'group_story')
        x = IT.parse_extra(story['extra'])
        self.assertEqual(x['misfit'].replace('%7C', '|'), entries[0]['why'])
        self.assertEqual(x['rejected_by'], 'Most drivers', 'marking an entry lost what was already on it')
        self.assertEqual(A.mark_misfits(edges, 'cyclists', entries), 0, 'a second run marked the same entry again')
        self.assertEqual(A.mark_misfits(edges, 'cyclists', [dict(entries[0], section='group_split')]), 0, 'an entry was matched under another heading')
        self.assertEqual(A.mark_misfits(edges, 'riders', entries), 0, 'an entry was matched on another group')

    def test_the_page_lists_it_last_under_its_heading_with_the_reason(self):
        import render_site as RS
        pages, edges, groups = tables()
        at = next(i for i, e in enumerate(edges) if e['section'] == 'group_story')
        edges.insert(at + 1, dict(page='cyclists', section='group_story', text='Many Denver cyclists hold that winter riding is safe when lanes are plowed.',
                                  source='City of Denver, 2023', extra='finding: Riders said so at a hearing.'))
        edges[at]['extra'] += ' | misfit: Its only source is one advocacy group, which does not show riders widely tell it.'
        src = tempfile.mkdtemp(prefix='groups-misfit-'); out = tempfile.mkdtemp(prefix='groups-misfit-out-')
        try:
            IT.write_csv(pages, edges, src, topics=[dict(key='t', name='Cities')], groups=groups)
            RS.build(src, os.path.join(out, 's'))
            with open(os.path.join(out, 's', 'g', 'cyclists.html'), encoding='utf-8') as fh: page = fh.read()
        finally:
            shutil.rmtree(src); shutil.rmtree(out)
        sec = page[page.index('id="stories"'):]; sec = sec[:sec.index('</section>')]
        rows = re.findall(r'<tr><td class="t">(.*?)</td></tr>', sec, re.S)
        self.assertEqual(len(rows), 2)
        self.assertIn('winter riding', rows[0], 'the entry found under the wrong heading is not listed last')
        self.assertIn('built for cars', rows[1])
        self.assertIn(RS.MISFIT_LABEL + ': Its only source is one advocacy group', text(rows[1]))
        self.assertNotIn(RS.MISFIT_LABEL, rows[0], 'an entry nobody objected to carries the mark')
        self.assertLess(rows[1].index('Who rejects it'), rows[1].index(RS.MISFIT_LABEL), 'the reason comes after everything typed for the entry')

    def test_every_entry_on_record_is_marked_on_exactly_one_published_entry(self):
        from groups import apply as A
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, 'groups', 'misfit.json'), encoding='utf-8') as fh: record = json.load(fh)
        _, edges = IT.read_csv(os.path.join(here, 'content'))
        keys = {g['key'] for g in IT.read_groups(os.path.join(here, 'content'))}
        marked = [e for e in edges if (IT.parse_extra(e.get('extra')).get('misfit') or '').strip()]
        self.assertTrue(record, 'the record of entries under the wrong heading is empty')
        n = 0
        for key, entries in record.items():
            self.assertIn(key, keys, f'{key} is not a group')
            for m in entries:
                self.assertIn(m['section'], IT.GROUP_SECTIONS); self.assertNotIn(m['section'], ('group_need', 'group_gap'))
                hits = [e for e in edges if e['page'] == key and e['section'] == m['section'] and (e.get('text') or '').startswith(m['opens'])]
                self.assertEqual(len(hits), 1, f'{key}: {m["opens"]!r} names {len(hits)} entries')
                self.assertEqual(IT.parse_extra(hits[0]['extra']).get('misfit', '').replace('%7C', '|'), m['why'], f'{key}: {m["opens"]!r} is not marked as the record says')
                self.assertNotIn('\u2014', m['why']); n += 1
        self.assertEqual(len(marked), n, 'an entry is marked that the record does not name')
        self.assertEqual(A.mark_misfits(edges, *next(iter(record.items()))), 0, 'filing the record again changed a published entry')


class TheAudit(unittest.TestCase):
    """groups/collect.py keeps three readers' verdict on each tie in audit.json, and a tie judged again keeps the first."""

    def run_audit(self, d, n, votes):
        run = os.path.join(d, 'run%d' % n); os.makedirs(run)
        with open(os.path.join(run, 'journal.jsonl'), 'w') as fh:
            for r, (fault, why) in enumerate(votes):
                fh.write(json.dumps({'type': 'started', 'key': 'k%d' % r, 'label': 'audit:r%d:b0' % r}) + '\n')
                fh.write(json.dumps({'type': 'result', 'key': 'k%d' % r, 'result': {'verdicts': [{'key': 'riders', 'need_id': 9, 'fault': fault, 'why': why}]}}) + '\n')
        return run

    def test_a_reason_that_repeats_the_readers_instructions_gives_way(self):
        import types
        from groups import apply as A
        echo = 'A share in public jobs is a profile, like an age profile offered for a pension need, and shows nothing.'
        v = {'unfit': True, 'fault': 'elsewhere', 'votes': ['elsewhere', 'elsewhere', 'none'],
             'why': [echo, 'A share in public jobs shows nothing about bargaining.', 'It bears on it.']}
        self.assertEqual(A.unfit_mark(v)['unfit_why'], 'A share in public jobs shows nothing about bargaining.')
        alone = dict(v, why=[echo, echo, ''])
        self.assertEqual(A.unfit_mark(alone)['unfit_why'], 'A share in public jobs is a profile, and shows nothing.',
                         'where every reason repeats the example, the example is taken out')
        tables = types.SimpleNamespace(pages=[{'key': 'n0', 'text': 'Members need bargaining rights.'}], edges=[
            {'page': 'g', 'section': 'group_need', 'claim': 'n0', 'extra': IT.fmt_extra({'unfit': 'elsewhere', 'unfit_why': A.cell(A.cap(echo))})}])
        found = {'research': {'needs': [{'need': 'Members need bargaining rights.'}]}}
        self.assertEqual(A.mark_filed(tables, 'g', found, {'0': v}), 1)
        self.assertEqual(IT.parse_extra(tables.edges[0]['extra'])['unfit_why'], 'A share in public jobs shows nothing about bargaining.')
        self.assertEqual(A.mark_filed(tables, 'g', found, {'0': v}), 0, 'a reason anyone has written since is left alone')

    def test_a_tie_judged_again_keeps_what_the_first_readers_said(self):
        from groups import collect as C
        d = tempfile.mkdtemp()
        try:
            out = os.path.join(d, 'audit.json')
            first = self.run_audit(d, 1, [('none', 'It bears on it.')] * 3)
            C.tie_audit([first], out)
            again = self.run_audit(d, 2, [('circular', 'Picked by the vote.'), ('circular', 'True by definition.'), ('none', 'It bears on it.')])
            got = C.tie_audit([again], out)['riders']['9']
            self.assertEqual((got['unfit'], got['fault'], got['votes']), (True, 'circular', ['circular', 'circular', 'none']))
            self.assertEqual(got['earlier']['votes'], ['none'] * 3)
            self.assertEqual(C.tie_audit([again], out)['riders']['9'], got, 'collecting the same run again changes nothing')
            from groups import apply as A
            self.assertEqual(A.unfit_mark(got), {'unfit': 'circular', 'unfit_why': 'Picked by the vote.'})
        finally:
            shutil.rmtree(d, ignore_errors=True)


class TheEdits(unittest.TestCase):
    """A rewrite a third reader let stand (edits/<key>.json) is applied to a copy of the research before it is filed;
    one whose words are no longer where it says is refused, a whole need is never dropped, and the research file itself
    is never changed."""

    @classmethod
    def setUpClass(cls):
        from groups import apply as A
        cls.A = A
        cls.dir = tempfile.mkdtemp()
        cls.content = write(os.path.join(cls.dir, 'content'), with_group=False)
        for sub in ('found', 'waves', 'edits'): os.makedirs(os.path.join(cls.dir, sub))
        cls.found_file = os.path.join(cls.dir, 'found', 'riders.json')
        json.dump(FOUND, open(cls.found_file, 'w'))
        json.dump({'groups': [WAVE]}, open(os.path.join(cls.dir, 'waves', 'wave_x.json'), 'w'))
        json.dump({'key': 'riders', 'edits': EDITS}, open(os.path.join(cls.dir, 'edits', 'riders.json'), 'w'))
        import subprocess
        here = os.path.dirname(os.path.abspath(__file__))
        cls.out = subprocess.run([sys.executable, os.path.join(here, 'groups', 'apply.py'), '--today', '2026-12-19', '--content', cls.content,
                                  '--found', os.path.join(cls.dir, 'found'), '--waves', os.path.join(cls.dir, 'waves'), '--audit', os.path.join(cls.dir, 'none.json'),
                                  '--edits', os.path.join(cls.dir, 'edits'), '--report', os.path.join(cls.dir, 'report.json')], capture_output=True, text=True)
        assert cls.out.returncode == 0, cls.out.stderr
        cls.pages, cls.edges = IT.read_csv(cls.content)
        cls.groups = IT.read_groups(cls.content)
        cls.text = {p['key']: p['text'] for p in cls.pages}
        cls.report = json.load(open(os.path.join(cls.dir, 'report.json')))['riders']

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.dir, ignore_errors=True)

    def rows(self, section): return [e for e in self.edges if e.get('page') == 'riders' and e.get('section') == section]

    def test_a_reword_is_filed_in_its_new_words(self):
        ties = {self.text[e['drives']] for e in self.rows('group_need')}
        self.assertIn('A larger share of Denver bike commuters than of other Denver adults ranked traffic safety first in 2023.', ties)
        self.assertNotIn('A larger share of Denver bike commuters than of other Denver adults rank traffic safety first.', ties)
        self.assertIn('In a 2023 city poll, 52% of Denver bike commuters called crashes their top worry.', self.text.values())

    def test_a_drop_leaves_the_entry_out_and_says_why(self):
        self.assertEqual(self.rows('group_story'), [], 'the one confirmed story was dropped')
        self.assertIn({'what': 'group_story', 'text': 'Many Denver bike commuters hold that the streets were built for cars and nobody else.',
                       'why': 'an advocacy group said it, not the riders'}, self.report['dropped'])
        self.assertNotIn('No count of Denver bike commuters by income.', [e.get('text') for e in self.rows('group_gap')])
        g, = self.groups
        self.assertEqual(g['also'], 'cyclists; bike people', 'a dropped name is left out and no name the reader never saw takes its place')

    def test_an_edit_that_does_not_fit_is_refused_and_filing_goes_on(self):
        self.assertEqual(self.report['edits'], 6)
        self.assertEqual(sorted(e['refused'] for e in self.report['edits_refused']),
                         sorted(['a whole need is never dropped', 'the words are no longer there', 'no such place', 'only a sentence can be reworded',
                                 "a confirmed item shows the researcher's words, and a verdict is never dropped: edit the research"]))
        self.assertIn('6 wording edits applied, 5 refused', self.out.stdout)
        self.assertEqual([e['text'] for e in self.rows('group_split')], ['Commuters and weekend riders want different bike routes.'],
                         'the edit naming the whole entry lands on its sentence, and the one written for other words is refused')

    def test_a_wrong_link_on_a_record_entry_is_unlinked_and_the_entry_kept(self):
        found = {'research': {'needs': [{'need': 'a'}, {'need': 'b'}],
                              'record': [{'did': 'They struck.', 'predicts': [0], 'contradicts': [1]}]}}
        out, done, refused = self.A.apply_edits(found, [
            {'path': 'research.record[0].contradicts', 'action': 'unlink', 'from': '1', 'to': ''},
            {'path': 'research.record[0].predicts', 'action': 'unlink', 'from': '1', 'to': ''},
            {'path': 'research.needs[0].need', 'action': 'unlink', 'from': '0', 'to': ''}])
        self.assertEqual(out['research']['record'][0], {'did': 'They struck.', 'predicts': [0], 'contradicts': []})
        self.assertEqual(len(done), 1)
        self.assertEqual([r['refused'] for r in refused], ['that need is not on the line', 'only a need number on a record entry can be unlinked'])
        self.assertEqual(found['research']['record'][0]['contradicts'], [1], 'the research itself is never changed')

    def test_the_research_file_is_never_changed(self):
        self.assertEqual(json.load(open(self.found_file)), json.loads(json.dumps(FOUND)))

    def test_edits_apply_in_order_and_to_a_copy(self):
        twice = [dict(EDITS[0]), dict(EDITS[0], **{'from': EDITS[0]['to'], 'to': EDITS[0]['to'].replace('2023', 'the 2023 city poll')})]
        out, done, refused = self.A.apply_edits(FOUND, twice)
        self.assertEqual((len(done), refused), (2, []))
        self.assertTrue(out['research']['needs'][0]['tie_claim'].endswith('in the 2023 city poll.'))
        self.assertEqual(FOUND['research']['needs'][0]['tie_claim'], EDITS[0]['from'])
        _, _, refused = self.A.apply_edits(FOUND, [EDITS[0], EDITS[0]])
        self.assertEqual([r['refused'] for r in refused], ['the words are no longer there'], 'an edit written for words already changed is refused')

    def test_a_second_round_of_edits_is_kept_after_the_first_and_a_rerun_replaces_only_its_own_round(self):
        from groups import collect as C
        def run(d, edits, ok):
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, 'journal.jsonl'), 'w') as fh:
                for i, (lab, res) in enumerate((('edit:riders', {'edits': edits, 'unfixed': [{'fault_id': 9, 'reason': 'no figure'}]}),
                                                ('check:riders', {'checks': [{'n': j, 'ok': o, 'reason': 'r', 'to': ''} for j, o in enumerate(ok)]}))):
                    fh.write(json.dumps({'type': 'started', 'key': str(i), 'label': lab}) + '\n')
                    fh.write(json.dumps({'type': 'result', 'key': str(i), 'result': res}) + '\n')
            return d
        out = os.path.join(self.dir, 'rounds')
        first = run(os.path.join(self.dir, 'r1'), [EDITS[0], EDITS[1]], [True, False])
        second = [dict(EDITS[0], **{'from': EDITS[0]['to'], 'to': EDITS[0]['to'].replace('2023', 'the 2023 city poll')})]
        C.kept_edits([first], out=out)
        C.kept_edits([run(os.path.join(self.dir, 'r2'), second, [True])], out=out, rnd=2)
        C.kept_edits([run(os.path.join(self.dir, 'r2'), second, [True])], out=out, rnd=2)
        got = json.load(open(os.path.join(out, 'riders.json')))
        self.assertEqual([(e['round'], e['to']) for e in got['edits']], [(1, EDITS[0]['to']), (2, second[0]['to'])])
        self.assertEqual([e['round'] for e in got['turned_down']], [1])
        self.assertEqual([u['round'] for u in got['unfixed']], [1, 2])
        done, _, refused = self.A.apply_edits(FOUND, got['edits'])
        self.assertEqual(refused, [], 'the second round reads the words the first round left')
        self.assertTrue(done['research']['needs'][0]['tie_claim'].endswith('in the 2023 city poll.'))
        # a group filed before its page was read says so in its edits file, and every round keeps it saying so
        filed = os.path.join(self.dir, 'filed')
        os.makedirs(filed, exist_ok=True)
        with open(os.path.join(filed, 'riders.json'), 'w') as fh: json.dump({'key': 'riders', 'edits': [], 'filed_after_round': 0}, fh)
        C.kept_edits([first], out=filed)
        C.kept_edits([run(os.path.join(self.dir, 'r2'), second, [True])], out=filed, rnd=2)
        with open(os.path.join(filed, 'riders.json')) as fh: self.assertEqual(json.load(fh).get('filed_after_round'), 0)
        with open(os.path.join(out, 'riders.json')) as fh: self.assertNotIn('filed_after_round', json.load(fh))

    def test_the_second_readers_objection_to_a_tie_can_be_reworded_and_never_dropped(self):
        frm = FOUND['verdicts']['ties'][0]['objection']
        out, done, refused = self.A.apply_edits(FOUND, [
            {'path': 'verdicts.ties[0].objection', 'action': 'reword', 'from': frm, 'to': 'A 2023 Denver city poll of 300 bike commuters cannot show a gap of three points.'},
            {'path': 'verdicts.ties[0].objection', 'action': 'drop', 'from': 'A 2023 Denver city poll of 300 bike commuters cannot show a gap of three points.', 'to': ''},
            {'path': 'verdicts.ties[0].tie', 'action': 'reword', 'from': 'shown', 'to': 'not shown'}])
        self.assertEqual(len(done), 1)
        self.assertTrue(out['verdicts']['ties'][0]['objection'].endswith('three points.'))
        self.assertEqual(out['verdicts']['ties'][0]['tie'], 'shown', 'only the objection is the second reader\'s sentence')
        self.assertEqual(len(refused), 2)

    def test_a_sentence_the_filing_held_back_goes_to_the_editor_once(self):
        from groups import collect as C
        rep, out = os.path.join(self.dir, 'held.json'), os.path.join(self.dir, 'faults')
        json.dump({'riders': {'held': [{'what': 'finding', 'text': 'These riders say so.', 'why': '"These riders" points at something'}]}}, open(rep, 'w'))
        os.makedirs(out, exist_ok=True)
        json.dump({'key': 'riders', 'faults': [{'fault_id': 4, 'section': 'Stories', 'quote': 'x'}]}, open(os.path.join(out, 'riders.json'), 'w'))
        C.held_faults(rep, out); C.held_faults(rep, out)
        fs = json.load(open(os.path.join(out, 'riders.json')))['faults']
        self.assertEqual([(f['fault_id'], f['section'], f['quote']) for f in fs], [(4, 'Stories', 'x'), (5, C.HELD, 'These riders say so.')],
                         'a held sentence is added once after the reviewers\' faults, however often it is run')


if __name__ == '__main__':
    unittest.main()
