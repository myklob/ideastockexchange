"""What nobody has filed is not shown, and nothing says that it is missing (the owner, December 2026, of a line that read
"Evidence Ledger: no findings cited yet": "Don't do this. Just hide fields that don't have findings yet.").

This file holds the rule itself on small tables and small sites, where every case can be built. test_render.py's
TestNothingIsShownWhereNothingIsFiled reads the blanks on every page of the published tables."""
import html as htmlmod, os, random, re, shutil, subprocess, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evidence as EV
import ise_tables as IT


def words(cell): return re.sub(r'\s+', ' ', htmlmod.unescape(re.sub(r'<[^>]+>', ' ', cell))).strip()


def cells(markup, tag='t[dh]'):
    """Every row's cells, as (words, attributes), hidden ones included."""
    return [[(words(b), a) for _, a, b in re.findall(rf'<({tag})\b([^>]*)>(.*?)</\1>', r, re.S)]
            for r in re.findall(r'<tr\b[^>]*>.*?</tr>', markup, re.S)]


def seen(markup): return [[w for w, a in r if 'hidden' not in a] for r in cells(markup)]


def table(head, *rows, attrs=''):
    """A table from lists of cells; a cell is its words, or (words, attributes)."""
    def row(r, tag):
        return '<tr>' + ''.join(f'<{tag}{" " + c[1] if isinstance(c, tuple) else ""}>{c[0] if isinstance(c, tuple) else c}</{tag}>' for c in r) + '</tr>'
    heads = head if head and isinstance(head[0], list) else [head]
    return f'<table{" " + attrs if attrs else ""}><thead>{"".join(row(h, "th") for h in heads)}</thead><tbody>{"".join(row(r, "td") for r in rows)}</tbody></table>'


class AColumnWithNothingInIt(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        try: import render_site as RS
        except ImportError as e: raise unittest.SkipTest(str(e))
        cls.RS = RS

    def filled(self, markup): return self.RS.filled(markup)

    def test_it_is_taken_out_with_its_heading(self):
        got = self.filled(table(['Criterion', 'Truth', 'Latest reading'], ['Bids', '0.50', ''], ['Votes', '0.40', ' ']))
        self.assertEqual(seen(got), [['Criterion', 'Truth'], ['Bids', '0.50'], ['Votes', '0.40']])
        self.assertNotIn('Latest reading', got)

    def test_it_comes_back_with_the_first_line_that_has_something_in_it(self):
        rows = [['Bids', '0.50', ''], ['Votes', '0.40', '31%'], ['Polls', '0.30', '']]
        got = self.filled(table(['Criterion', 'Truth', 'Latest reading'], *rows))
        self.assertEqual(seen(got), [['Criterion', 'Truth', 'Latest reading']] + rows, 'a cell with nothing in it stays blank and says nothing')

    def test_a_cell_of_markup_and_spaces_is_as_empty_as_a_bare_one(self):
        for nothing in ('', ' ', '&nbsp;', '\n', '<br>', '<span class="u"></span>', '<span> </span>&nbsp;<br>', '<a href="x.html"></a>'):
            got = self.filled(table(['Claim', 'Range'], ['Bids', nothing], ['Votes', nothing]))
            self.assertEqual(seen(got), [['Claim'], ['Bids'], ['Votes']], repr(nothing))

    def test_a_cell_that_holds_a_picture_or_a_control_is_not_empty(self):
        for something in ('<img src="a.png">', '<svg><path d="M0 0"/></svg>', '<input type="checkbox">', '<button class="b"></button>', '<select></select>', '0', '-'):
            before = table(['Claim', 'Mark'], ['Bids', something], ['Votes', ''])
            self.assertEqual(self.filled(before), before, something)

    def test_words_that_only_say_the_numbers_do_not_add_are_no_number(self):
        self.assertTrue(self.RS.NO_NUMBER)
        for said in self.RS.NO_NUMBER:
            only = self.filled(table(['Category', 'Net'], ['Money', self.RS.MIXED], ['Health', '']))
            self.assertEqual(seen(only), [['Category'], ['Money'], ['Health']])
            beside = self.filled(table(['Category', 'Net'], ['Money', self.RS.MIXED], ['Health', '+4']))
            self.assertEqual(seen(beside), [['Category', 'Net'], ['Money', said], ['Health', '+4']])

    def test_a_heading_over_several_columns_narrows_with_them(self):
        head = [[('#', 'rowspan="2"'), ('Claim', 'rowspan="2"'), ('Truth', 'colspan="3"'), ('Engagement', 'rowspan="2"')], ['Total', 'Logical validity', 'Verification']]
        got = self.filled(table(head, ['1', 'Bids', '0.50', '0.50', '', '4'], ['2', 'Votes', '0.40', '', '', '2']))
        self.assertEqual(seen(got), [['#', 'Claim', 'Truth', 'Engagement'], ['Total', 'Logical validity'], ['1', 'Bids', '0.50', '0.50', '4'], ['2', 'Votes', '0.40', '', '2']])
        self.assertIn('<th colspan="2">Truth</th>', got)
        none = self.filled(table(head, ['1', 'Bids', '', '', '', '4'], ['2', 'Votes', '', '', '', '2']))
        self.assertEqual(seen(none), [['#', 'Claim', 'Engagement'], [], ['1', 'Bids', '4'], ['2', 'Votes', '2']], 'a heading over nothing is still there')

    def test_a_line_across_the_columns_narrows_with_them(self):
        got = self.filled(table(['Rung', 'Pro', 'Anti'], ['Most General', 'Rain helps', ''], [('branches', 'colspan="3" class="branch"')], ['Specific', 'Rice needs rain', '']))
        self.assertEqual(seen(got), [['Rung', 'Pro'], ['Most General', 'Rain helps'], ['branches'], ['Specific', 'Rice needs rain']])
        self.assertIn('<td colspan="2" class="branch">branches</td>', got)

    def test_words_across_columns_that_hold_nothing_else_are_never_lost(self):
        before = table(['Claim', 'Low', 'High', 'Truth'], ['Bids', '', '', '0.50'], ['Votes', ('nobody agrees on a figure', 'colspan="2"'), '0.40'])
        self.assertEqual(self.filled(before), before)
        beside = self.filled(table(['Claim', 'Low', 'High', 'Truth'], ['Bids', '3', '', '0.50'], ['Votes', ('nobody agrees on a figure', 'colspan="2"'), '0.40']))
        self.assertEqual(seen(beside), [['Claim', 'Low', 'Truth'], ['Bids', '3', '0.50'], ['Votes', 'nobody agrees on a figure', '0.40']])

    def test_a_cell_that_runs_down_counts_on_each_line_it_covers(self):
        rows = [[('Money', 'rowspan="2"'), 'Bids', ''], ['Fees', ''], ['Health', 'Beds', '']]
        got = self.filled(table(['Category', 'Item', 'Range'], *rows))
        self.assertEqual(seen(got), [['Category', 'Item'], ['Money', 'Bids'], ['Fees'], ['Health', 'Beds']], 'the wrong column went on the line the cell above runs into')
        kept = self.filled(table(['Category', 'Item', 'Range'], *(rows[:1] + [['Fees', '3 to 5']] + rows[2:])))
        self.assertEqual(seen(kept)[2], ['Fees', '3 to 5'])
        after = self.filled(table(['Category', 'Item', 'Range'], [('Money', 'rowspan="2"'), 'Bids', ''], ['Fees', ''], ['Health', '', '4'], ['Votes', 'Polls', '']))
        self.assertEqual(seen(after)[3:], [['Health', '', '4'], ['Votes', 'Polls', '']], 'a cell that has ended is still counted on the lines below it')
        self.assertEqual(seen(self.filled(table(['Category', 'Item', 'Range'], [('', 'rowspan="2"'), 'Bids', '1'], ['Fees', '2'], ['', 'Beds', '3'], ['', 'Polls', '4']))),
                         [['Item', 'Range'], ['Bids', '1'], ['Fees', '2'], ['Beds', '3'], ['Polls', '4']])

    def test_a_column_with_no_heading_is_left_alone(self):
        before = table(['Claim', ''], ['Bids', ''], ['Votes', ''])
        self.assertEqual(self.filled(before), before, 'nothing is named there, so nothing is named with nothing under it')

    def test_a_table_is_never_left_with_no_column(self):
        before = table(['Claim', 'Truth'], ['', ''], ['', ''])
        self.assertEqual(self.filled(before), before)

    def test_a_table_with_nothing_blank_or_no_heading_comes_back_as_it_was(self):
        for before in (table(['Claim', 'Truth'], ['Bids', '0.50']), '<table class="check"><tbody><tr><td>Verdict</td><td></td></tr></tbody></table>',
                       '<p>no table</p>', table(['Claim'], ['Bids'])):
            self.assertEqual(self.filled(before), before)

    def test_each_table_on_a_page_is_read_by_itself(self):
        a, b = table(['Claim', 'Range'], ['Bids', '']), table(['Claim', 'Range'], ['Votes', '3 to 5'])
        got = self.filled(f'<p>before</p>{a}<h2>between</h2>{b}<p>after</p>')
        self.assertEqual(got, f'<p>before</p>{table(["Claim"], ["Bids"])}<h2>between</h2>{b}<p>after</p>')

    def test_widths_typed_for_every_column_go_only_when_a_column_does(self):
        w = lambda label, n: (label, f'style="width:{n}%"')
        full = table([w('Position', 20), w('Claim', 50), w('Media', 30)], ['0%', 'Rain helps', 'A book'])
        self.assertEqual(self.filled(full), full)
        got = self.filled(table([w('Position', 20), w('Claim', 50), w('Media', 30)], ['0%', 'Rain helps', '']))
        self.assertEqual(seen(got), [['Position', 'Claim'], ['0%', 'Rain helps']])
        self.assertNotIn('width', got, 'the columns left keep widths that no longer add up')

    def test_the_scores_lists_hide_the_cells_and_keep_them(self):
        """The search box puts lines of the other lists into the one on the page, so every line keeps every cell."""
        head = [[('#', 'rowspan="2"'), ('Page', 'rowspan="2"'), ('Truth', 'colspan="2" style="width:20%"'), ('Importance', 'rowspan="2"')], ['Total', 'Verification']]
        rows = [['1', 'Bids', '0.50', '', ''], ['2', 'Votes', '0.40', '', '']]
        got = self.filled(table(head, *rows, attrs='class="plain all" id="all"'))
        self.assertEqual(seen(got), [['#', 'Page', 'Truth'], ['Total'], ['1', 'Bids', '0.50'], ['2', 'Votes', '0.40']])
        self.assertEqual([[w for w, _ in r] for r in cells(got)], [['#', 'Page', 'Truth', 'Importance'], ['Total', 'Verification']] + rows, 'a cell was taken out of a Scores list')
        self.assertIn('width:20%', got)

    def test_any_table_loses_its_empty_columns_and_no_word(self):
        """Tables made up at random, with cells that run across and down. What each should come to is worked out from how it
        was made and not from its markup: a column goes when something stands in it alone on some line and every such
        cell is empty, unless words that run across it run across nothing but such columns."""
        rnd, changed, spans, kept = random.Random(20261228), 0, 0, 0
        for n in range(1500):
            width, total = rnd.randint(1, 6), rnd.randint(1, 5)
            empty = {k for k in range(width) if rnd.random() < .35}
            rows, down, count = [], {}, 0
            for y in range(total):
                line, at, carried = [], 0, set(down)
                down = {k: left - 1 for k, left in down.items() if left > 1}
                while at < width:
                    if at in carried: at += 1; continue
                    wide = 1
                    while at + wide < width and at + wide not in carried and rnd.random() < .12: wide += 1
                    deep = rnd.randint(2, total - y) if total - y > 1 and rnd.random() < .1 else 1
                    cols, count = set(range(at, at + wide)), count + 1
                    line.append(('' if cols <= empty or rnd.random() < .2 else f'w{count}', cols, deep))
                    down.update({k: deep - 1 for k in cols if deep > 1}); at += wide
                rows.append(line)
            every = [cell for line in rows for cell in line]
            alone = lambda k: [said for said, cols, _ in every if cols == {k}]
            bare = {k for k in range(width) if alone(k) and not any(alone(k))}
            held = {k for said, cols, _ in every if said and cols <= bare for k in cols}
            gone = bare - held if len(bare - held) < width else set()
            attr = lambda cols, deep: ' '.join(x for x in (f'colspan="{len(cols)}"' if len(cols) > 1 else '', f'rowspan="{deep}"' if deep > 1 else '') if x)
            hides = rnd.random() < .3
            got = self.filled(table([f'H{k}' for k in range(width)], *[[(said, attr(cols, deep)) for said, cols, deep in line] for line in rows], attrs='id="all"' if hides else ''))
            shown = [[(w, int(m.group(1)) if (m := re.search(r'colspan="(\d+)"', a)) else 1) for w, a in r if 'hidden' not in a] for r in cells(got)]
            self.assertEqual(shown, [[(f'H{k}', 1) for k in range(width) if k not in gone]] + [[(said, len(cols - gone)) for said, cols, _ in line if cols - gone] for line in rows], got)
            self.assertEqual([w for r in shown[1:] for w, _ in r if w], [said for said, _, _ in every if said], got)
            self.assertEqual(sum(map(len, cells(got))), width + len(every) if hides else sum(map(len, shown)), got)
            changed += bool(gone); spans += any(len(cols) > 1 or deep > 1 for _, cols, deep in every); kept += bool(bare & held)
        self.assertGreater(changed, 300, 'hardly any table lost a column')
        self.assertGreater(spans, 300, 'hardly any cell ran across or down')
        self.assertGreater(kept, 10, 'words hardly ever ran across columns that held nothing else')

    def test_every_page_is_finished_by_the_same_step(self):
        """A writer that hands its page to the older steps itself would draw its blank columns again."""
        with open(self.RS.__file__, encoding='utf-8') as fh: src = fh.read()
        self.assertEqual(self.RS.finish(table(['Claim', 'Range'], ['Bids', ''])), '<table><thead><tr><th scope="col">Claim</th></tr></thead><tbody><tr><td>Bids</td></tr></tbody></table>')
        once = re.findall(r'(?<!def )\bblurbs_below\(', src)
        self.assertEqual(len(once), 1, 'a page is finished somewhere without its empty columns being taken out')


class TheSearchBoxChoosesTheColumnsAgain(unittest.TestCase):
    """A search on a Scores list puts lines from several lists under one heading, and they hide different columns."""

    RUN = r"""
const fs = require('fs'), src = fs.readFileSync(process.argv[2], 'utf8'), job = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const cell = c => ({textContent: c[0], hidden: !!c[1], rowSpan: c[2] || 1, colSpan: c[3] || 1});
const t = {tHead: {rows: job.head.map(r => ({cells: r.map(cell)}))}};
const rows = job.rows.map(r => ({cells: r.map(cell)}));
new Function('t', 'rows', src + '\nfit(rows);')(t, rows);
const shown = r => r.cells.filter(c => !c.hidden).map(c => c.colSpan > 1 ? [c.textContent, c.colSpan] : c.textContent);
console.log(JSON.stringify({head: t.tHead.rows.map(shown), rows: rows.map(shown)}));
"""

    @classmethod
    def setUpClass(cls):
        if not shutil.which('node'): raise unittest.SkipTest('node is not on PATH')
        try: import render_site as RS
        except ImportError as e: raise unittest.SkipTest(str(e))
        script = RS.find_script()
        src = re.search(r'function tidy\(s\)\{.*?\}\n', script).group(0) + re.search(r'function fit\(rows\)\{.*?\n(?=function keep)', script, re.S).group(0)
        cls.dir = tempfile.mkdtemp()
        cls.js, cls.run_js = os.path.join(cls.dir, 'fit.js'), os.path.join(cls.dir, 'run.js')
        with open(cls.js, 'w', encoding='utf-8') as fh: fh.write(src)
        with open(cls.run_js, 'w', encoding='utf-8') as fh: fh.write(cls.RUN)

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.dir, ignore_errors=True)

    HEAD = [[['#', 0, 2], ['Page', 0, 2], ['Score', 1, 2], ['Truth', 0, 1, 2], ['Importance', 0, 2]], [['Total', 0], ['Logical validity', 0], ['Verification', 1]]]

    def fit(self, *rows):
        import json
        job = os.path.join(self.dir, 'job.json')
        with open(job, 'w', encoding='utf-8') as fh: json.dump({'head': self.HEAD, 'rows': [[c if isinstance(c, list) else [c, 0] for c in r] for r in rows]}, fh)
        r = subprocess.run(['node', self.run_js, self.js, job], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_a_column_the_lines_fill_is_shown_and_one_they_leave_blank_is_hidden(self):
        got = self.fit(['1', 'Bids', ['+2.50', 1], '0.50', '0.50', ['', 1], ''], ['2', 'A book', ['', 1], '0.40', '', ['', 1], ''])
        self.assertEqual(got, {'head': [['#', 'Page', 'Score', ['Truth', 2]], ['Total', 'Logical validity']],
                               'rows': [['1', 'Bids', '+2.50', '0.50', '0.50'], ['2', 'A book', '', '0.40', '']]})

    def test_the_group_heading_widens_narrows_and_goes_with_its_columns(self):
        every = self.fit(['1', 'Bids', ['', 1], '0.50', '0.50', ['0.30', 1], '0.90'])
        self.assertEqual(every['head'], [['#', 'Page', ['Truth', 3], 'Importance'], ['Total', 'Logical validity', 'Verification']])
        none = self.fit(['1', 'Bids', ['+1.00', 1], '', '', ['', 1], '0.90'])
        self.assertEqual(none, {'head': [['#', 'Page', 'Score', 'Importance'], []], 'rows': [['1', 'Bids', '+1.00', '0.90']]})

    def test_no_line_changes_nothing(self):
        self.assertEqual(self.fit()['head'], [['#', 'Page', ['Truth', 2], 'Importance'], ['Total', 'Logical validity']])



def everything():
    """A small site with an entry in every section of the tables, on both sides where a section has two, so that leaving some
    of it out makes any page somebody could have half filled in."""
    pages, edges = [], []
    def page(key, kind, text='', **more): pages.append(dict(key=key, kind=kind, text=text, **more)); return key
    def entry(at, section, side='', claim='', **more): edges.append(dict(page=at, section=section, side=side, **({'claim': claim} if claim else {}), **more))
    n = iter(range(1, 999))
    def claim(at, text, **more): return page(f'c{next(n)}', 'claim', text, parent=at, **more)
    def both(at, section, *pairs, **more):
        """One claim on each side, each with a page."""
        for side, text in zip(('agree', 'disagree'), pairs): entry(at, section, side, claim(at, text), **more)
    page('b', 'belief', 'The city should plant street trees.', topic='t', positivity=80, strength='Strong', form='If shade cools streets, plant trees; shade cools streets; plant trees.')
    page('b2', 'belief', 'The city should pave fewer lots.', topic='t2', positivity=-20, strength='Modest')
    page('b3', 'belief', 'Every street in the city must be shaded.', topic='t', parent='b', positivity=95, strength='Total')
    page('r1', 'claim', 'Shade cools a street.', parent='b', etype='statistics', erq='4', erp='90', standalone='Tree shade cools a city street.')
    page('r2', 'claim', 'Bare streets hold the heat of the day.', parent='b'); page('x1', 'claim', 'Roots lift sidewalks.', parent='b')
    page('i1', 'interest', 'Renters want a cooler street.', parent='b', y='b', value='Health', measured_by='Calls for heat illness', if_true='Fewer calls', if_false='The same calls', latest='120 calls (City, 2025)')
    page('i2', 'interest', 'Owners want level sidewalks.', parent='b', y='b', value='Thrift', measured_by='Repair claims', if_true='Fewer claims', if_false='The same claims')
    page('w1', 'media', 'A Pattern of Shade', parent='b', y='b', type='Book', where_found='https://example.org/shade', bridge='Its survey is of streets like these.')
    page('w2', 'media', 'The Paved City', parent='b', y='b', type='Documentary', where_found='https://example.org/paved')
    page('l1', 'linkage', x='r1', y='b', type='Argument', direction='supports', parent='b', bridge='Cooler streets are what the planting is for.')
    page('m1', 'importance', x='r1', y='b', rowkind='reason to agree', parent='b', bridge='Heat is what residents call about.')
    page('q1', 'uniqueness', x='r2', y='r1', parent='b', bridge='Both speak of heat on the same street.')
    page('v1', 'equivalence', x='b3', y='b', parent='b', bridge='One asks for some trees and one for all.')
    page('d1', 'driver', x='i1', y='b', direction='supporters', parent='b', bridge='Renters fill the hearings on shade.')
    entry('b', 'argument', 'agree', 'r1', link='l1', imp='m1', uniq='q1', source='City survey, 2024', extra='url: https://example.org/s | checked: 2026-12-01 | added_by: ann | added: 2026-12-01')
    entry('b', 'argument', 'agree', 'r2'); entry('b', 'argument', 'disagree', 'x1'); entry('b', 'argument', 'disagree', text='Watering costs money.')
    both('b', 'evidence', 'Shaded blocks read two degrees cooler in July.', 'Repair claims rose where maples stood.', source='City survey, 2025', extra='url: https://example.org/e | checked: 2026-12-02 | blind: single')
    both('b', 'prediction', 'Planted blocks will read cooler by 2030.', 'Repair claims will double by 2030.', deadline='2030-12-31', extra='url: https://example.org/p | checked: 2026-12-03')
    both('b', 'falsify', 'No cooling on any planted block would count against this.', 'Level walks on every planted block would count for this.')
    both('b', 'assumption', 'The city can keep a tree alive.', 'The city has no water to spare.')
    for side, cost, size in (('agree', 'Cooling bills would fall.', 9000), ('disagree', 'Crews would repair walks.', 4000)):
        entry('b', 'cba', side, claim('b', cost), category='dollars a year', magnitude=size, mag_low=size // 2, mag_high=size * 2, who='i1' if side == 'agree' else 'i2')
        entry('b', 'cba', side, claim('b', 'A second case: ' + cost.lower()), category='hours a year', magnitude=size // 10)
    entry('b', 'category', text='dollars a year')
    entry('b', 'short_term', '', claim('b', 'Saplings give little shade at first.')); entry('b', 'long_term', '', claim('b', 'Grown trees shade the whole walk.'))
    entry('b', 'component', '', 'r1', extra='type: Empirical | stated: Y | lb: Y | assumes: The trees live'); entry('b', 'component', '', claim('b', 'Cooler is better.'), extra='type: Value | stated: N | lb: N')
    entry('b', 'interest', 'agree', 'i1', drives='d1', extra='prevalence: 62% | prevalence_source: City poll, 2024'); entry('b', 'interest', 'disagree', 'i2')
    entry('b', 'shared_interest', text='Everybody wants a walk a wheelchair can use.', extra='direction: both'); entry('b', 'compromise', text='Plant on the wide streets first.', extra='premise: Wide streets have room | difficult: Narrow streets wait')
    for section, one, two in (('obstacle', 'Supporters read cost as an excuse.', 'Opponents read shade as a luxury.'), ('alternative', 'Plant on private lots.', 'Keep the budget as it is.'), ('bias', 'Loving trees hides the bill.', 'One bad root is remembered.')):
        entry('b', section, 'agree', text=one); entry('b', section, 'disagree', text=two)
    entry('b', 'motive', 'agree', extra='advertised: Cooler streets | actual: Higher house prices | evidence: Listings that show the trees'); entry('b', 'motive', 'disagree', extra='advertised: Lower taxes | actual: Less street work')
    entry('b', 'media', 'agree', 'w1', extra='type: Book | url: https://example.org/shade | checked: 2026-12-04'); entry('b', 'media', 'disagree', 'w2')
    entry('b', 'law', 'agree', text='The city code asks for one tree a lot.', source='City code 12', extra='url: https://example.org/code'); entry('b', 'law', 'disagree', text='State law bars roots under a main.', source='State code 9')
    both('b', 'upstream', 'Cities should cool their streets.', 'Cities should cut their budgets.'); both('b', 'downstream', 'The city should plant oaks on Main Street.', 'The city should cut the oaks on Main Street.')
    entry('b', 'similar', 'extreme', 'b3', equiv='v1'); entry('b', 'similar', 'moderate', claim('b', 'The city could plant a few trees.'))
    entry('b', 'person', 'agree', text='Ada Moss backed the tree tax.', source='Council minutes, 2020'); entry('b', 'person', 'disagree', text='Bo Reed voted against it.'); entry('b', 'person', 'agree', text='An orator called for trees along the walls.', extra='earliest: about 350 BC')
    entry('b', 'value', extra='value: Health | srank: 1 | orank: 3 | why: Opponents weigh cost first. | shift: A costed heat study'); entry('b', 'value', extra='value: Thrift | srank: 2 | orank: 1')
    entry('b', 'definition', extra='term: Street tree | definition: A tree between the curb and the walk.')
    for what in ('Empirical', 'Definitional', 'Values'): entry('b', 'dispute', text=what, extra=f'what: Whether the {what.lower()} part is settled | move: A summer of readings')
    entry('b', 'criterion', '', claim('b', 'July street temperature is a fair yardstick.'), extra='method: Sensors | validity: High | reliability: Med | linkage: High | importance: Med | strengthen: 2 degrees cooler | weaken: No change | latest: 1.8 degrees (City, 2025)')
    entry('b', 'criterion', '', claim('b', 'Repair claims are a fair yardstick.'))
    both('b2', 'argument', 'Paved lots flood the street.', 'Cars need somewhere to stand.'); entry('b2', 'evidence', 'agree', claim('b2', 'Runoff doubled in the 2019 storm.'), source='City engineer, 2020')
    entry('b2', 'cba', 'agree', claim('b2', 'Fewer basements would flood.')); entry('b3', 'argument', 'agree', claim('b3', 'Some streets are too narrow for a tree.'))
    # the pages behind a listing, each argued
    both('l1', 'argument', 'Planting is argued for on heat.', 'Heat is not why the council voted.', extra='tag: link.irrelevant'); entry('l1', 'argument', 'disagree', text='The two streets are not alike.', pattern='different subject')
    entry('l1', 'assumption', 'agree', claim('l1', 'The trees planted will give shade.'))
    entry('m1', 'interest_listing', '', 'i1', bearing=page('l2', 'linkage', x='r1', y='i1', type='Interest', direction='supports', parent='i1'))
    both('i1', 'argument', 'Heat sends renters to hospital.', 'Renters can buy a fan.'); entry('i1', 'argument', 'agree', text='Anyone would want this.', pattern='universal')
    for special in ('q1', 'v1', 'd1', 'w1'): both(special, 'argument', f'One reason on {special}.', f'Another reason on {special}.')
    entry('w1', 'impact', 'agree', text='Three councils cite it.', pattern='reach'); entry('w1', 'impact', 'disagree', text='It is out of print.', pattern='reach')
    both('r1', 'argument', 'Shade blocks the sun.', 'Shade traps the heat at night.'); entry('r1', 'evidence', 'agree', claim('r1', 'A thermometer under a tree read 27.'), source='School project, 2023')
    # a topic, one beneath it, and one nobody is for or against
    for band in ('-100', '-50', '0', '+50', '+100'): entry('t', 'direction', category=band, text=f'A view at {band}.', extra=f'argument: Why {band} is held.')
    for band in ('Modest', 'Moderate', 'Strong', 'Total'): entry('t', 'strength', 'agree', category=band, text=f'{band} wording for trees.'); entry('t', 'strength', 'disagree', category=band, text=f'{band} wording against trees.')
    entry('t', 'rung', 'agree', category='general', text='Cities should be livable.'); entry('t', 'rung', 'disagree', category='political', text='Cities spend too much.'); entry('t', 'rung', 'agree', category='topic', text='Trees belong on streets.')
    entry('t', 'rung', 'agree', category='A', text='Shade is a service.', extra='branch: Shade'); entry('t', 'rung', 'agree', 'b', category='A.1'); entry('t', 'rung', 'disagree', category='B.1', text='Skip the narrow streets.')
    for band in ('oppose', 'skeptical', 'mixed', 'supportive', 'support'): entry('t', 'stack', category=band, extra=f'worldview: World {band} | political: State {band} | causal: Cause {band} | specific: Fact {band}' + (f' | action: Act {band}' if band in ('oppose', 'support') else ''))
    entry('t', 'stack', category='split', text='Who should pay for shade.')
    entry('t', 'topic_values', 'agree', extra='advertised: Health; Beauty | critics: Vanity'); entry('t', 'topic_values', 'disagree', extra='advertised: Thrift | critics: Spite; Habit')
    for level in '1234':
        for side in ('agree', 'disagree'): entry('t', 'engagement', side, category=level, text=f'Level {level}, {side}.', extra=f'example: A neighbor at {level}')
    for what in ('shared', 'conflict', 'compromise'): entry('t', 'common', category=what, text=f'What is {what}.')
    entry('t', 'criteria', text='Canopy over the street', extra='reading: 14% (City, 2024) | validity: High | reliability: Med | linkage: High | importance: Med | why: It is what shade is'); entry('t', 'criteria', '', claim('b', 'Canopy cover is a fair yardstick.'))
    entry('t', 'topic_media', '', 'w1', extra='medium: Book | tone: Academic | positivity: +60 | strength: 50 | escalation: 2 | insight: It counts the trees'); entry('t', 'topic_media', '', 'w2', extra='medium: Film')
    for what, name in (('parent', 'Cities'), ('child', 'Oaks'), ('sibling', 'Parks'), ('opposing', 'Parking')): entry('t', 'related', category=what, text=name)
    # a group of people with a stake
    entry('g', 'group_need', 'current', 'i1', drives=claim('i1', 'More renters than owners name heat first.'), category='housing', extra='rung: safety | prevalence: 61% | prevalence_source: City poll, 2023 | reading: 61% of renters, 30% of owners | reading_source: City poll, 2023')
    entry('g', 'group_need', 'current', 'i2', category='taxes'); entry('g', 'group_need', 'likely', page('i3', 'interest', 'Renters want a tree that lives.', value='Security'), text='If the water bill doubles, trees die.', category='housing', extra='rung: safety | confirm: Renters testify | why: They pay the bill')
    entry('g', 'group_story', text='The city planted where the owners live.', source='Tenants union, 2024', extra='finding: It says so on its page. | rejected_by: Owners | url: https://example.org/g'); entry('g', 'group_story', text='Rent rises when a tree goes in.', extra='misfit: One tenant said it')
    entry('g', 'group_premise', text='A thermometer counts for more than a brochure.', source='City poll, 2023', extra='finding: 70% said so. | weighed_less_by: Owners'); entry('g', 'group_split', text='Old and new tenants want different trees.', source='City poll, 2023')
    entry('g', 'group_conclusion', 'accepts', 'b', text='The city should plant street trees.', extra='reading: 80% of renters, 40% of owners | finding: A 2023 poll.'); entry('g', 'group_conclusion', 'rejects', text='Trees are a luxury.', source='City poll, 2023')
    entry('g', 'group_record', text='Tenants filled the hearing.', source='Minutes, 2024', extra='fits: i1 | cuts: i2'); entry('g', 'group_gap', text='No survey splits renters by age.')
    topics = [dict(key='t', name='Street trees', definition='Trees between the curb and the walk.', scope='Planting and care.', axis='more trees', dewey='635.9'),
              dict(key='t2', name='Paving', parent='t', axis='less paving'), dict(key='t3', name='History of streets', definition='How streets came to be.')]
    groups = [dict(key='g', name='Renters in the city', also='tenants', compare='People who own their home', size='About half of the city', size_source='Census, 2023', size_url='https://example.org/census', heading='Where people live')]
    return pages, edges, topics, groups


def left_out(rnd):
    """That site with some of its entries, and some of the cells of what is left, taken out at random: (tables, how much)."""
    pages, edges, topics, groups = everything()
    entries, cells = rnd.choice((0, .3, .6, .9)), rnd.choice((0, .3, .6, .9))
    edges = [e for e in edges if rnd.random() >= entries]
    for e in edges:
        named = e.get('claim') or e.get('text')
        for k in ('source', 'link', 'imp', 'uniq', 'drives', 'equiv', 'who', 'bearing', 'magnitude', 'mag_low', 'mag_high', 'deadline', 'pattern', *(['category'] if e['section'] == 'cba' else [])):
            if e.get(k) and rnd.random() < cells: e[k] = ''
        x = IT.parse_extra(e.get('extra')); kept = {k: v for k, v in x.items() if rnd.random() >= cells or not named and k in ('value', 'term', 'advertised', 'branch')}
        e['extra'] = ' | '.join(f'{k}: {v}' for k, v in (kept if named or kept else x).items())
    for p in pages:
        for k in ('standalone', 'value', 'measured_by', 'where_found', 'etype', 'erq', 'erp', 'if_true', 'if_false', 'latest', 'bridge', 'positivity', 'strength', 'form'):
            if p.get(k) and rnd.random() < cells: p[k] = ''
    for t in topics + groups:
        for k in t:
            if k not in ('key', 'name', 'parent') and rnd.random() < cells: t[k] = ''
    return (pages, edges, topics, groups), f'with {entries:.0%} of the entries and {cells:.0%} of the cells left out'


class TheSmallSiteWhole(unittest.TestCase):
    """The site with an entry in every section, built once and read the way a visitor would: what each page says about itself is
    true of that page. Its few sentences are typed here, so every other word on it is the site's own."""

    @classmethod
    def setUpClass(cls):
        import contextlib, io
        try: import render_site as RS
        except ImportError as e: raise unittest.SkipTest(str(e))
        cls.RS, src, cls.out = RS, tempfile.mkdtemp(), tempfile.mkdtemp()
        pages, edges, topics, groups = everything(); IT.write_csv(pages, edges, src, topics=topics, groups=groups)
        try:
            with contextlib.redirect_stdout(io.StringIO()): cls.c, cls.broken = RS.build(src, cls.out)
        finally: shutil.rmtree(src, ignore_errors=True)
        cls.html = {}
        for folder, _, names in os.walk(cls.out):
            if os.path.relpath(folder, cls.out) == 'data': continue
            for fn in names:
                if fn.endswith('.html'):
                    at = os.path.join(folder, fn)
                    with open(at, encoding='utf-8') as fh: cls.html[os.path.relpath(at, cls.out).replace(os.sep, '/')] = fh.read()

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.out, ignore_errors=True)

    def test_no_page_calls_an_interest_a_need(self):
        """The owner, December 2026: "Just because a group is motivated by specific interests doesn't mean they are 'needs'."
        Every interest page went on asking whether "this need is real and legitimate" after that was reported as done."""
        a_need = re.compile(r"(?i)\b(?:this|the|an?|same|(?:most )?valid|worthy|real|each|every|their|its|shared|whose) needs?\b(?= (?:is|are|be|should|that|nobody|honou?red|at|both|somebody|with|really)\b|[,.;:?!)]|$)"
                            r'|\bneeds? with a subject\b|\bwho needs? what\b|\bholds? the need\b')
        for said in ('Reasons to agree that this need is real', 'how legitimate the need is', 'a worthy need nobody is moved by', 'the most valid need at stake', 'the same need honored', 'who needs what',
                     'A need both sides have', 'Who holds the need'):
            self.assertRegex(said, a_need)
        for said in ('an account it needs', 'what a draft still needs', 'which needs a free account', 'the weakest one it needs is argued down'): self.assertNotRegex(said, a_need)
        found = [(at, m.group(0)) for at, h in sorted(self.html.items())
                 for m in a_need.finditer(words(re.sub(r'<script\b.*?</script>', ' ', h, flags=re.S)).replace('does not make it a need', ''))]
        self.assertEqual(found, []); self.assertGreater(len(self.html), 100)
        self.assertIn('Reasons to agree that this interest is real and legitimate', words(self.html['p/i1.html']))

    def test_the_panel_the_score_opens_speaks_of_costs_only_where_there_are_some(self):
        """757 pages said there that no cost or benefit was listed yet, or that none was priced (December 2026)."""
        panel = lambda key: re.search(r'<div\b[^>]*\bpopover\b[^>]*\bclass="[^"]*pop[^"]*"[^>]*>.*?</div>', self.html[f'p/{key}.html'], re.S)
        line = lambda key: next((words(p) for p in re.findall(r'<p\b[^>]*>.*?</p>', self.html[f'p/{key}.html'], re.S) if 'Whether acting on it is worth what it costs' in words(p)), '')
        self.assertIn('they make no single net' if self.c.stats(self.c.tabs['b'])['mixed'] else 'net', line('b'))
        self.assertRegex(line('b2'), r'across everyone with a stake \( ?Cost-Benefit Analysis ?\)\.$', 'the one benefit there has no price, so nothing is said of a net')
        for key in ('b3', 'r1'): self.assertEqual(line(key), '', f'{key} has no cost or benefit')

    def test_a_topic_explains_importance_only_where_it_shows_the_figure(self):
        figure, note = re.compile(r'<div class="metrics">.*?\bImportance\b.*?</div>', re.S), 'The highest importance among the beliefs here'
        shows = {k: (bool(figure.search(h)), note in words(h)) for k, h in self.html.items() if k.startswith('t/')}
        self.assertEqual(shows, {'t/t.html': (True, True), 't/t2.html': (False, False), 't/t3.html': (False, False)})


class WhateverIsLeftOut(unittest.TestCase):
    """Any part of a site can be missing: most pages hold a few entries, and most entries a few of their cells. So a site with an
    entry in every section is built whole and then again with entries and cells left out at random, and every page of every one
    is read for a blank. The first runs of this (December 2026) found five blanks no page of the published site showed yet, a
    link to a heading no list had, and a value with no name that stopped the build."""

    @classmethod
    def setUpClass(cls):
        try: import render_site as RS
        except ImportError as e: raise unittest.SkipTest(str(e))
        import test_render
        cls.RS, cls.read, cls.says = RS, test_render.TestNothingIsShownWhereNothingIsFiled, test_render.TestTheRenderedSite.SAYS_EMPTY

    def faults(self, pages, edges, topics, groups):
        """(how many pages were read, what is wrong on them) for one site."""
        import contextlib, io
        src, out, wrong, n = tempfile.mkdtemp(), tempfile.mkdtemp(), [], 0
        try:
            IT.write_csv(pages, edges, src, topics=topics, groups=groups)
            with contextlib.redirect_stdout(io.StringIO()): _, broken = self.RS.build(src, out)
            wrong += [('a dead link', *b) for b in broken]
            for folder, _, names in os.walk(out):
                if os.path.relpath(folder, out) == 'data': continue
                for fn in names:
                    if not fn.endswith('.html'): continue
                    with open(os.path.join(folder, fn), encoding='utf-8') as fh: h = fh.read()
                    at = os.path.relpath(os.path.join(folder, fn), out); n += 1
                    for t in re.findall(r'<table\b.*?</table>', h, re.S):
                        wrong += [('a column with nothing in it', at, k) for k in self.read.empty_columns(t)]
                        if self.read.LABELLED.search(t): wrong += [('a line with nothing after its label', at, k) for k in self.read.bare_lines(t)]
                    wrong += [('a label with nothing after it', at, k) for k in self.read.bare_labels(h)]
                    if os.sep in at:
                        wrong += [('a table with no line in it', at, '')] * bool(re.search(r'<tbody>\s*</tbody>', h)) + [('words that only say something is missing', at, k) for k in self.says if k in h]
        finally:
            shutil.rmtree(src, ignore_errors=True); shutil.rmtree(out, ignore_errors=True)
        return n, wrong

    def test_the_site_has_an_entry_in_every_section_and_a_page_of_every_kind(self):
        pages, edges, topics, groups = everything()
        have = {(e['section'], e.get('side') or None) for e in edges}
        for section, sides in {**IT.SECTIONS, **{k: v['belief'] for k, v in IT.SPLIT.items()}}.items():
            for side in sides:
                if section == 'related': continue  # a retired section no page of the published site fills
                self.assertIn((section, side), have, f'{section} {side or ""}: nothing is filed in it')
        for section in (*IT.TOPIC_SECTIONS, *IT.GROUP_SECTIONS): self.assertIn(section, {s for s, _ in have})
        self.assertEqual({p['kind'] for p in pages}, {'belief', 'claim', *IT.SPECIAL})
        n, wrong = self.faults(pages, edges, topics, groups)
        self.assertEqual(wrong, []); self.assertGreater(n, len(pages))

    def test_a_topic_lists_what_the_two_sides_weigh_differently_and_not_the_word_for_it(self):
        """Nine topic pages listed the bare word Values under Real Value Conflicts (December 2026), the kind of the dispute and
        not what its own entry on the belief's page says it is about."""
        d = tempfile.mkdtemp()
        try:
            pages, edges, topics, groups = everything(); IT.write_csv(pages, edges, d, topics=topics, groups=groups)
            c = self.RS.Corpus(d, 'x'); c.prov = {'rev': None, 'date': None, 'dirty': False}
            h = self.RS.finish(self.RS.render_topic(c, 't', 'x'))
        finally: shutil.rmtree(d, ignore_errors=True)
        at = h.index('Real Value Conflicts'); said = words(h[at:h.index('</table>', at)])
        self.assertIn('1. What is conflict. 2. Whether the values part is settled', said)
        self.assertNotIn('empirical', said); self.assertNotRegex(said, r'\d\. Values\b')

    def test_no_page_shows_a_blank_whatever_is_left_out(self):
        rnd, read = random.Random(36), 0
        for turn in range(24):
            site, what = left_out(rnd)
            n, wrong = self.faults(*site); read += n
            self.assertEqual(wrong, [], f'site {turn}, {what}')
        self.assertGreater(read, 24 * len(site[0]))


class APhoneNamesEachCell(unittest.TestCase):
    """page.js run in node over one table: a phone lays a table out one cell to a line, each with its column's heading in front."""
    PAGE = r"""
var fs = require('fs'), job = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
function th(parts) {
  var n = parts.map(function (p) { return {nodeName: p[0], textContent: p[1]}; });
  n.forEach(function (x, i) { x.nextSibling = n[i + 1] || null; });
  return {firstChild: n[0] || null, textContent: parts.map(function (p) { return p[1]; }).join('')};
}
function td(c) { return {className: c[0], at: c[1], hasAttribute: function (n) { return n in this.at; }, setAttribute: function (n, v) { this.at[n] = v; }}; }
var heads = job.heads.map(th), row = {children: job.cells.map(td)};
var table = {querySelectorAll: function (sel) { return sel === 'thead th' ? heads : [row]; }};
global.document = {querySelectorAll: function (sel) { return sel === 'table' ? [table] : []; }};
eval(fs.readFileSync(process.argv[2], 'utf8'));
process.stdout.write(JSON.stringify(row.children.map(function (c) { return c.at['data-l'] || null; })));
"""

    def test_a_cell_is_named_by_the_first_line_of_its_heading(self):
        """Under it stood "REAL VALUE CONFLICTSTRADE-OFFS NO EVIDENCE SETTLES", the heading and its explanation in one word, on
        the topic pages (December 2026)."""
        if not shutil.which('node'): self.skipTest('node is not on PATH')
        import json
        job = dict(heads=[[['#text', 'Real Value Conflicts'], ['BR', ''], ['SPAN', 'Trade-offs no evidence settles']], [['A', 'Logical validity'], ['#text', ' '], ['SMALL', 'argument-based']],
                          [['#text', 'Reason']], [['#text', ' Truth ']], []],
                   cells=[['u', {}], ['', {}], ['t', {}], ['sc', {'data-l': 'Truth, total'}], ['', {}]])
        with tempfile.TemporaryDirectory() as d:
            for name, text in (('run.js', self.PAGE), ('job.json', json.dumps(job))):
                with open(os.path.join(d, name), 'w', encoding='utf-8') as fh: fh.write(text)
            here = os.path.dirname(os.path.abspath(__file__))
            r = subprocess.run(['node', os.path.join(d, 'run.js'), os.path.join(here, 'page.js'), os.path.join(d, 'job.json')], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), ['Real Value Conflicts', 'Logical validity argument-based', None, 'Truth, total', None])


class ALineNamesNothingItHasNoValueFor(unittest.TestCase):
    """A cost nobody has priced, a check nothing answers, a list of beliefs with only this one in it."""

    @classmethod
    def setUpClass(cls):
        try: import render_site as RS
        except ImportError as e: raise unittest.SkipTest(str(e))
        cls.RS = RS
        pages = [dict(key='b', kind='belief', text='The city should plant street trees.', topic='t', positivity=80, strength='Strong'),
                 dict(key='b2', kind='belief', text='The city should pave fewer lots.', topic='t'),
                 dict(key='b3', kind='belief', text='The city should fund a tree nursery.', topic='t'),
                 dict(key='alone', kind='belief', text='A river needs a name.', topic='u'),
                 dict(key='r', kind='claim', text='Shade cools a street.', parent='b'),
                 dict(key='s', kind='claim', text='Paved lots flood.', parent='b2'),
                 dict(key='n1', kind='claim', text='A nursery grows saplings for less than a store asks.', parent='b3'),
                 dict(key='n2', kind='claim', text='Local seed takes to local soil.', parent='b3'),
                 dict(key='k1', kind='claim', text='July street temperature is a fair yardstick.', parent='b'),
                 dict(key='k2', kind='claim', text='Saplings sold each spring is a fair yardstick.', parent='b3'),
                 dict(key='g', kind='claim', text='Air conditioning bills would fall.', parent='b'),
                 dict(key='g2', kind='claim', text='Street trees would raise nearby home values.', parent='b'),
                 dict(key='g3', kind='claim', text='More people would walk to shops.', parent='b'),
                 dict(key='x', kind='claim', text='Roots would lift some sidewalks.', parent='b'),
                 dict(key='x2', kind='claim', text='Crews would spend hours pruning.', parent='b'),
                 dict(key='g4', kind='claim', text='A paved lot costs less to keep.', parent='b2'),
                 dict(key='i0', kind='interest', text='Renters want a cooler street.', value='Health'),
                 dict(key='i1', kind='interest', text='Owners want a dry basement.', if_true='Fewer calls', if_false='The same calls'),
                 dict(key='i2', kind='interest', text='Walkers want shade.', if_true='Fewer calls', if_false='Fewer calls', latest='120 calls (City, 2025)'),
                 dict(key='l0', kind='linkage', text='', x='r', y='b', type='Argument', direction='supports', parent='b'),
                 dict(key='l1', kind='linkage', text='', x='g', y='b', type='Argument', direction='supports', parent='b', bridge='A lower bill is a gain the city can count.')]
        edges = [dict(page='b', section='argument', side='agree', claim='r', link='l0'),
                 dict(page='b2', section='argument', side='agree', claim='s'),
                 dict(page='b3', section='argument', side='agree', claim='n1'), dict(page='b3', section='argument', side='agree', claim='n2'),
                 dict(page='b', section='criterion', claim='k1', extra='validity: High'), dict(page='b3', section='criterion', claim='k2', extra='method: Receipts'),
                 dict(page='b', section='cba', side='agree', claim='g', category='dollars a year', magnitude=1000, mag_low=500, mag_high=2000, link='l1'),
                 dict(page='b', section='cba', side='agree', claim='g3', category='walkers a day'),
                 dict(page='b', section='cba', side='agree', claim='g2', category='dollars a year', magnitude=9000),
                 dict(page='b', section='cba', side='disagree', claim='x', category='sidewalk slabs'),
                 dict(page='b', section='cba', side='disagree', claim='x2', magnitude=70000, who='i0'),
                 dict(page='b2', section='cba', side='agree', claim='g4', magnitude=300, who='i0')]
        cls.d = tempfile.mkdtemp()
        IT.write_csv(pages, edges, cls.d, topics=[dict(key='t', name='Trees', axis='more trees'), dict(key='u', name='Rivers', axis='')])
        cls.c = RS.Corpus(cls.d, 'x'); cls.c.prov = {'rev': None, 'date': None, 'dirty': False}

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.d, ignore_errors=True)

    def page(self, key):
        pid = self.c.tabs[key]
        return self.RS.finish((self.RS.render_belief if self.c.kind(pid) in ('belief', 'claim') else self.RS.render_special)(self.c, pid))

    def part(self, h, heading, end='</section>'):
        i = h.index(heading)
        return h[i:h.index(end, i)]

    def lines(self, h):
        part = self.part(h, 'Cost-Benefit Analysis')
        rows = [r for r in re.findall(r'<td class="t">(.*?)</td>', part, re.S) if 'class="fx"' in r]
        return {words(re.search(r'<a [^>]*>(.*?)</a>', r, re.S).group(1)): words(re.search(r'<div class="fx">(.*?)</div>', r, re.S).group(1)) for r in rows}

    def test_a_cost_shows_the_figures_somebody_typed_and_what_they_come_to(self):
        got = self.lines(self.page('b'))
        self.assertRegex(got['Street trees would raise nearby home values.'], r'^Estimate 9,000 Likelihood 0\.50 Expected value 4,500$')
        self.assertRegex(got['Air conditioning bills would fall.'], r'^Estimate 1,000 Range 500 to 2,000 Likelihood 0\.50 Expected value 500 \(250 to 1,000\)$')
        self.assertEqual(got['More people would walk to shops.'], 'Likelihood 0.50')
        self.assertEqual(got['Roots would lift some sidewalks.'], 'Likelihood 0.50')
        self.assertEqual(got['Crews would spend hours pruning.'], 'Estimate 70,000 Likelihood 0.50', 'a number of nobody knows what has an expected value')
        self.assertEqual(list(got)[:3], ['Street trees would raise nearby home values.', 'Air conditioning bills would fall.', 'More people would walk to shops.'],
                         'a benefit nobody has priced has nothing to rank by, so it comes last')

    def test_an_estimate_with_no_unit_is_priced_nowhere(self):
        """The form tells whoever files one that it cannot be priced until the unit is typed. The page priced it all the same
        and added it to figures in dollars, over a line that read "Measured in:" with nothing after it."""
        s = self.c.stats(self.c.tabs['b'])
        self.assertEqual((s['costev'], s['ev_range']['priced'], s['mixed'], s['netev']), (0, 2, False, 5000.0))
        self.assertNotIn('Net expected value', words(self.page('b2')), 'one figure in no unit makes a net')
        self.assertNotIn('Who gains, who pays', self.page('b2'))
        costs = ''.join(self.RS.render_costs(self.c, 'x').values())
        self.assertNotIn('Net is in: <', costs); self.assertIn('Net is in: dollars a year', costs)
        import integrity as IG
        said = {title: text for _, title, text in IG.Integrity(self.c).of(self.c.tabs['b'])}
        self.assertIn('1 of 2 priced costs and benefits', said['Costs and benefits given as single figures'])
        import views as VW
        self.assertEqual([VW.priced(r) for r in ({'magnitude': 5.0, 'category': 'hours'}, {'magnitude': 5.0, 'category': ' '}, {'magnitude': 5.0}, {'category': 'hours'})],
                         [True, False, False, False])

    def test_the_caption_speaks_of_estimates_only_where_there_is_one(self):
        part = self.part(self.page('b'), 'Cost-Benefit Analysis')
        self.assertIn('Expected value = estimate x Likelihood', words(part))
        self.assertIn('expected values add only within one unit', words(part))
        pages, edges = IT.read_csv(self.d)
        for e in edges:
            for k in ('magnitude', 'mag_low', 'mag_high'): e.pop(k, None)
        with tempfile.TemporaryDirectory() as d:
            IT.write_csv(pages, edges, d, topics=IT.read_topics(self.d))
            c = self.RS.Corpus(d, 'x'); c.prov = self.c.prov
            bare = words(self.part(self.RS.finish(self.RS.render_belief(c, c.tabs['b'])), 'Cost-Benefit Analysis'))
        self.assertNotRegex(bare, r'(?i)expected value|estimate|unpriced|priced')
        self.assertIn('Likelihood is the truth score of each one\u2019s own page.', bare)

    def checks(self, key):
        h = self.page(key)
        if 'Check table' not in words(h): return None, ''
        part = self.part(h, 'Check table')
        return [r[1][0] for r in cells(part, 'td')], words(part)

    def test_a_check_nothing_answers_is_not_on_the_table(self):
        labels, said = self.checks('l0')
        self.assertEqual([x.split(' (')[0].split(',')[0] for x in labels], ['Exact wording of Y', 'Exact wording of X', 'Computed linkage score', 'Flag if below 0.7'])
        self.assertNotIn('typed', said, 'the line under the table names a typed answer that is not there')
        labels, said = self.checks('l1')
        self.assertIn('How X bears on Y, in one sentence', labels)
        self.assertIn('Only the one-sentence bridge is typed.', said)
        with_a_row = self.part(self.page('l1'), 'Check table')
        self.assertEqual([r[0][0] for r in cells(with_a_row, 'td')], ['1', '2', '3', '4', '5'], 'the checks are not numbered one after another')

    def test_an_interest_with_no_reading_typed_has_no_check_table(self):
        self.assertEqual(self.checks('i0'), (None, ''))
        labels, said = self.checks('i1')
        self.assertEqual(labels, ['If the belief is true, the measure should show', 'If the belief is false, the measure should show',
                                  'Basic test: do the two sides expect different readings?', 'Computed validity'])
        self.assertIn('Yes: the readings differ', said); self.assertIn('Only the expected readings are typed.', said)
        labels, said = self.checks('i2')
        self.assertIn('Latest reading (with source)', labels)
        self.assertIn('No: both sides expect the same reading', said); self.assertIn('Only the expected readings and the latest reading are typed.', said)

    def test_every_row_of_every_check_table_has_an_answer(self):
        seen_ = 0
        for key in ('l0', 'l1', 'i1', 'i2'):
            for row in cells(self.part(self.page(key), 'Check table'), 'td'):
                seen_ += 1
                self.assertTrue(row[-1][0], f'{key}: "{row[1][0]}" has nothing after it')
        self.assertGreater(seen_, 12)

    def test_related_beliefs_stand_by_score_with_this_one_in_its_place(self):
        listed = lambda key: [words(x) for x in re.findall(r'<li\b[^>]*>(.*?)</li>', re.search(r'<ol class="sibs">(.*?)</ol>', self.part(self.page(key), 'Related Beliefs'), re.S).group(1), re.S)]
        c = self.c; order = self.RS.by_score(c, c.topic_beliefs('t'))
        self.assertEqual(len(order), 3)
        self.assertNotEqual(order, list(c.topic_beliefs('t')), 'the Scores stand in the order the beliefs were filed, so no order was checked')
        self.assertEqual([c.key[b] for b in order], ['b3', 'b', 'b2'])
        for b in order:
            got = listed(c.key[b])
            self.assertEqual([x.split('.')[0] + '.' for x in got], [c.standalone(x) for x in order])
            for x, line in zip(order, got):
                self.assertTrue(line.endswith(self.RS.score_text(c, x)), line)
                self.assertEqual('(this page)' in line, x == b, line)

    def test_the_line_over_the_criteria_speaks_of_typed_labels_only_where_one_is_typed(self):
        labelled, bare = (words(self.part(self.page(k), '<span>Objective Criteria</span>')) for k in ('b', 'b3'))
        self.assertIn('are typed by the author, not computed', labelled); self.assertIn('Validity', labelled)
        self.assertNotRegex(bare, r'typed|Validity|Reliability|Linkage|Importance|Latest reading')
        self.assertIn('How it is measured: Receipts', bare)

    def test_the_scoring_engine_names_only_what_somebody_typed(self):
        """One list was written for every page of a kind, so thousands of claims named value rankings nobody had typed."""
        line = lambda key: (re.findall(r'because an author typed it: (.*?)\.</', self.page(key), re.S) or [''])[0]
        self.assertEqual({k: words(line(k)) for k in ('r', 'b', 'b2', 'b3', 'alone', 'i0', 'i1', 'i2', 'l0', 'l1')}, {
            'r': '', 'alone': '', 'b3': '', 'b2': 'the cost and benefit estimates', 'i0': 'the value it serves', 'i1': 'the expected readings',
            'b': 'the position on the topic axis; the four labels on each objective criterion; the cost and benefit estimates and their ranges',
            'i2': 'the expected readings; the latest reading', 'l0': 'the kind of thing it connects; the direction it pushes',
            'l1': 'the kind of thing it connects; the direction it pushes; the one-sentence bridge'})
        self.assertNotIn('because an author typed it', self.page('r'))

    def test_an_interest_page_defines_only_what_it_has(self):
        defs = lambda key: words(self.part(self.page(key), '<ul class="defs">', '</ul>'))
        for key, readings in (('i0', False), ('i1', True), ('i2', True)):
            self.assertIn('Validity', defs(key)); self.assertNotIn('Measured by:', defs(key), key)
            self.assertEqual('The readings in the check table' in defs(key), readings, key)

    def test_a_belief_alone_under_its_topic_lists_no_related_beliefs(self):
        part = self.part(self.page('alone'), 'Related Beliefs')
        self.assertNotIn('<ol', part); self.assertNotIn('(this page)', part)
        self.assertIn('add-belief', part, 'the way to add the first one went with the list')


class WhatAPageRestsOn(unittest.TestCase):
    def test_a_line_that_cites_a_finding_names_the_kind_of_source_and_any_replications(self):
        one = EV.rests({'etype': 'observational', 'erq': '2', 'erp': '100'})
        self.assertIn('2 independent replications, 100% consistent', one)
        self.assertIn('1 independent replication, 100% consistent', EV.rests({'etype': 'observational', 'erq': '1', 'erp': '100'}))
        bare = EV.rests({'etype': 'observational'})
        self.assertNotRegex(bare, r'(?i)replication|no independent', 'nothing recorded is said to be missing')
        self.assertTrue(bare); self.assertTrue(one.startswith(bare), (bare, one))
        self.assertIn(bare, EV.label({'etype': 'observational'}))


if __name__ == '__main__': unittest.main()
