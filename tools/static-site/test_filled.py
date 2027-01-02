"""What nobody has filed is not shown, and nothing says that it is missing (the owner, December 2026, of a line that read
"Evidence Ledger: no findings cited yet": "Don't do this. Just hide fields that don't have findings yet.").

This file holds the rule itself on small tables and small sites, where every case can be built. test_render.py's
TestNothingIsShownWhereNothingIsFiled reads the blanks on every page of the published tables."""
import html as htmlmod, os, random, re, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evidence as EV
import ise_tables as IT
import tally as TALLY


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
        # and every page of a site goes through it, whatever kind of page it is
        import contextlib, io
        pages, edges, topics, groups = everything(); d, out, real = tempfile.mkdtemp(), tempfile.mkdtemp(), self.RS.finish
        try:
            IT.write_csv(pages, edges, d, topics=topics, groups=groups)
            self.RS.finish = lambda h: real(h) + '<!-- finished -->'
            with contextlib.redirect_stdout(io.StringIO()): self.RS.build(d, out)
            missed, n = [], 0
            for folder, _, names in os.walk(out):
                for fn in sorted(names):
                    at = os.path.relpath(os.path.join(folder, fn), out)
                    if not fn.endswith('.html') or at == os.path.join('data', 'forms.html'): continue
                    n += 1
                    with open(os.path.join(out, at), encoding='utf-8') as fh:
                        if fh.read().count('<!-- finished -->') != 1: missed.append(at)
        finally:
            self.RS.finish = real
            for x in (d, out): shutil.rmtree(x, ignore_errors=True)
        self.assertEqual(missed, []); self.assertGreater(n, 100)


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
        cls.RS = RS; script = RS.find_script()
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

    def test_the_lines_the_box_brings_in_choose_the_columns(self):
        with open(self.js, encoding='utf-8') as fh: src = fh.read()
        put = re.search(r'function put\(rows\)\{.*?\}\n', self.RS.find_script()).group(0)
        run = ('const calls=[],put_=[];const f={appendChild:r=>put_.push(r)};const document={createDocumentFragment:()=>f};'
               'const body={firstChild:null,appendChild:()=>calls.push("shown")};\n' + put.replace('fit(rows)', 'fitted(rows)') + 'function fitted(rows){calls.push("columns for "+rows.length)}\n'
               'put(["a","b"]);console.log(JSON.stringify([put_,calls]));')
        r = subprocess.run(['node', '-e', run], capture_output=True, text=True, timeout=60)
        self.assertEqual((r.stdout.strip(), r.stderr), ('[["a","b"],["shown","columns for 2"]]', ''))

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
    for band in ('oppose', 'skeptical', 'mixed', 'supportive', 'support'): entry('t', 'stack', category=band, extra=f'worldview: World {band} | political: State {band} | causal: Cause {band} | specific: Fact {band} | action: Act {band}')
    entry('t', 'stack', category='split', text='Who should pay for shade.')
    entry('t', 'topic_values', 'agree', extra='advertised: Health; Beauty | critics: Vanity'); entry('t', 'topic_values', 'disagree', extra='advertised: Thrift | critics: Spite; Habit')
    for level in '1234':
        for side in ('agree', 'disagree'): entry('t', 'engagement', side, category=level, text=f'Level {level}, {side}.', extra=f'example: A neighbor at {level}')
    for what in ('shared', 'conflict', 'compromise'): entry('t', 'common', category=what, text=f'What is {what}.')
    entry('t', 'criteria', text='Canopy over the street', extra='reading: 14% (City, 2024) | validity: High | reliability: Med | linkage: High | importance: Med'); entry('t', 'criteria', '', claim('b', 'Canopy cover is a fair yardstick.'))
    entry('t', 'topic_media', '', 'w1', extra='medium: Book | tone: Academic | positivity: +60 | strength: 50 | insight: It counts the trees'); entry('t', 'topic_media', '', 'w2', extra='medium: Film')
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
    # each posted by somebody else, but a group's entries and the name of a unit, which no form files
    for n, e in enumerate(edges):
        if e['page'] != 'g' and e['section'] != 'category': e['extra'] = ' | '.join(filter(None, (e.get('extra'), f'added_by: reader-{n} | added: 2026-12-{1 + n % 28:02d}')))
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


# cells a page shows another way (a key by the name of what it is the key of, a kind by its heading) or keeps for a list, and one
# the owner had taken off a group's page: what nobody found about it
SHOWN_ANOTHER_WAY = {('argument', 'tag'), ('category', 'text'), ('component', 'lb'), ('dispute', 'text'), ('group_gap', 'text'), ('group_record', 'cuts'),
                     ('group_record', 'fits'), ('related', 'category'), ('rung', 'category')}


def filed_and_not_shown(site, tables):
    """Every cell of every entry in these tables whose words are not on the page the entry is filed on: (page, section, cell, words)."""
    pages, edges = IT.read_csv(tables); topics = IT.read_topics(tables); text = {p['key']: p.get('text') or '' for p in pages}
    at = {**{k: 'p' for k in text}, **{t['key']: 't' for t in topics}}; sided = {t['key'] for t in topics if (t.get('axis') or '').strip()}
    plain = lambda s: re.sub(r'[^a-z0-9%$]+', ' ', htmlmod.unescape(s).lower()).strip()
    read, lost = {}, []
    for e in edges:
        page, section = e['page'], e['section']; folder = at.get(page, 'g')
        if folder == 't' and page not in sided and section not in ('related', 'topic_media'): continue  # a subject nobody is for or against has no scale
        if page not in read:
            with open(os.path.join(site, folder, page + '.html'), encoding='utf-8') as fh: h = re.sub(r'<script\b.*?</script>', ' ', fh.read(), flags=re.S)
            read[page] = (f' {plain(re.sub(r"<[^>]+>", " ", h))} ', {htmlmod.unescape(x) for x in re.findall(r'href="([^"]+)"', h)})
        shown, links = read[page]
        x = IT.parse_extra(e.get('extra'))
        for k, v in {'claim': text.get(e.get('claim')), 'who': text.get(e.get('who')), **{k: e.get(k) for k in ('text', 'source', 'pattern', 'category', 'deadline')}, **x}.items():
            if not v or (section, k) in SHOWN_ANOTHER_WAY: continue
            # a share of people, or a reading, is shown with where it is from or not at all
            if section in ('interest', 'group_need') and re.match('prevalence|reading', k) and not (x.get(k.split('_')[0]) and x.get(k.split('_')[0] + '_source')): continue
            parts = v.split(';') if section == 'topic_values' else [v]
            if not (v in links if k == 'url' else all(f' {plain(part)} ' in shown for part in parts)): lost.append((page, section, k, v))
    return lost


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

    def test_a_figure_stands_beside_the_claim_it_is_about(self):
        """On 2,703 belief and claim pages and 21 topic pages a claim's figure came after its source and whoever added it, on a
        line of its own (December 2026), so "Added by a contributor on a day" seemed to have a Total score of 0.25."""
        below = {at: re.sub(r'<[^>]+>', ' ', h[max(0, m.start() - 160):m.end() + 60]) for at, h in self.html.items() for m in re.finditer(r'</div>\s*<span class="tn"', h)}
        self.assertEqual(below, {})
        for at in ('p/b.html', 'p/r1.html', 't/t.html'): self.assertRegex(self.html[at], r'</a>\s*<span class="tn"[^>]*>[^<]+</span><div class="src', at)

    def test_the_panel_the_score_opens_speaks_of_costs_only_where_there_are_some(self):
        """757 pages said there that no cost or benefit was listed yet, or that none was priced (December 2026)."""
        line = lambda key: next((words(p) for p in re.findall(r'<p\b[^>]*>.*?</p>', self.html[f'p/{key}.html'], re.S) if 'Whether acting on it is worth what it costs' in words(p)), '')
        for key, why in (('b', 'the costs and benefits there are in several units'), ('b2', 'the one benefit there has no price')):
            self.assertRegex(line(key), r'across everyone with a stake \( ?Cost-Benefit Analysis ?\)\.$', f'{why}, so nothing is said of a net')

    def test_a_topic_explains_importance_only_where_it_shows_the_figure(self):
        box = lambda h: re.search(r'(?:<div class="metrics">(.*?)</div>|$)', h, re.S).group(1) or ''
        shows = {k: ('Importance' in words(box(h)), 'The highest importance among the beliefs here' in words(h)) for k, h in self.html.items() if k.startswith('t/')}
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
            wrong += [('words filed on a page it does not show', *x) for x in filed_and_not_shown(out, src)]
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
        self.assertRegex(said, r'1\. What is conflict\. Added by @reader-\d+ on [\d-]+ 2\. Whether the values part is settled')
        self.assertNotIn('empirical', said); self.assertNotRegex(said, r'\d\. Values\b')

    def test_no_page_shows_a_blank_or_hides_what_is_filed_whatever_is_left_out(self):
        """A second dispute of one kind and a reason a criterion mattered were filed on eight pages that did not show them (December 2026)."""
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
                 dict(key='i3', kind='interest', text='Drivers want a clear road.', if_true='Shorter trips'),
                 dict(key='m0', kind='importance', text='', x='r', y='b', rowkind='reason to agree', parent='b'),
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

    def test_a_cost_nobody_priced_is_named_by_its_likelihood_and_nets_nothing(self):
        RS = self.RS
        self.assertEqual(RS.predicted({'ev': None, 'likelihood': .5, 'unit': 'dollars'}), 'likelihood 0.50')
        self.assertNotIn('class="r"', RS.figure_line('Likelihood 0.50')); self.assertIn('<span class="r">Total 2</span>', RS.figure_line('', 'Total 2'))
        h = next(iter(RS.render_costs(self.c, 'x').values())); lines = [r for r in seen(h) if 'The city should pave fewer lots.' in ' '.join(r)]
        self.assertTrue(lines)
        for line in lines:
            self.assertNotRegex(' '.join(line), r'[+\u2212-]?0\.00', 'a belief nobody priced has a net of nothing')

    def test_an_estimate_with_no_unit_is_priced_nowhere(self):
        """The form tells whoever files one that it cannot be priced until the unit is typed. The page priced it all the same
        and added it to figures in dollars, over a line that read "Measured in:" with nothing after it."""
        s = self.c.stats(self.c.tabs['b'])
        self.assertEqual((s['benev'], s['costev'], s['ev_range']['priced'], s['mixed'], s['netev']), (5000.0, 0, 2, False, None))
        self.assertNotIn('Net expected value', words(self.page('b2')), 'one figure in no unit makes a net')
        self.assertNotIn('Who gains, who pays', self.page('b2'))
        import integrity as IG
        said = {title: text for _, title, text in IG.Integrity(self.c).of(self.c.tabs['b'])}
        self.assertIn('1 of 2 priced costs and benefits', said['Costs and benefits given as single figures'])
        import views as VW
        self.assertEqual([VW.priced(r) for r in ({'magnitude': 5.0, 'category': 'hours'}, {'magnitude': 5.0, 'category': ' '}, {'magnitude': 5.0}, {'category': 'hours'})],
                         [True, False, False, False])

    def test_the_caption_speaks_of_estimates_only_where_there_is_one(self):
        part = self.part(self.page('b'), 'Cost-Benefit Analysis')
        self.assertIn('Expected value = estimate x Likelihood', words(part))
        self.assertIn('expected values cover what has an estimate and add only within one unit', words(part))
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
        self.assertNotIn('Typed by an author', said, 'the line under the table names a typed answer that is not there')
        labels, said = self.checks('l1')
        self.assertIn('How X bears on Y, in one sentence', labels)
        self.assertTrue(said.endswith('Typed by an author: how X bears on Y, in one sentence.'), said)
        self.assertEqual(self.checks('m0')[0], ['The reason to agree, read from its page', 'The belief, read from its page'], 'an importance page with no interest answers for one')
        with_a_row = self.part(self.page('l1'), 'Check table')
        self.assertEqual([r[0][0] for r in cells(with_a_row, 'td')], ['1', '2', '3', '4', '5'], 'the checks are not numbered one after another')

    def test_an_interest_with_no_reading_typed_has_no_check_table(self):
        self.assertEqual(self.checks('i0'), (None, ''))
        labels, said = self.checks('i1')
        self.assertEqual(labels, ['If the belief is true, the measure should show', 'If the belief is false, the measure should show',
                                  'Basic test: do the two sides expect different readings?', 'Computed validity'])
        self.assertIn('Yes: the readings differ', said); self.assertTrue(said.endswith('Typed by an author: the expected readings.'), said)
        labels, said = self.checks('i3')
        self.assertEqual(labels, ['If the belief is true, the measure should show', 'Computed validity'], 'one reading typed cannot say whether the two sides differ')
        self.assertTrue(said.endswith('Typed by an author: the expected reading.'), said)
        labels, said = self.checks('i2')
        self.assertIn('Latest reading (with source)', labels)
        self.assertIn('No: both sides expect the same reading', said); self.assertTrue(said.endswith('Typed by an author: the expected readings and the latest reading.'), said)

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
        for line in listed('b'):
            self.assertIn(' draft ', line, 'a draft is listed with no mark')
        for b in order:
            got = listed(c.key[b])
            self.assertEqual([x.split('.')[0] + '.' for x in got], [c.standalone(x) for x in order])
            for x, line in zip(order, got):
                self.assertTrue(line.endswith(self.RS.score_text(c, x)), line)
                self.assertEqual('(this page)' in line, x == b, line)

    def test_the_line_over_the_criteria_speaks_of_typed_labels_only_where_one_is_typed(self):
        labelled, bare = (words(self.part(self.page(k), '<span>Objective Criteria</span>')) for k in ('b', 'b3'))
        self.assertIn('Validity is typed by the author, not computed, and no score reads it; Validity typed Low marks a criterion as failing.', labelled)
        self.assertNotRegex(labelled, r'Reliability|Linkage|Importance', 'the caption names a label nobody typed')
        self.assertNotRegex(bare, r'typed|Validity|Reliability|Linkage|Importance|Latest reading')
        self.assertIn('How it is measured: Receipts', bare)

    def test_the_scoring_engine_names_only_what_somebody_typed(self):
        """One list was written for every page of a kind, so thousands of claims named value rankings nobody had typed. It also
        said the engine reads them, over parts that say no score reads them."""
        line = lambda key: (re.findall(r'Typed by an author, not computed: (.*?)\.</', self.page(key), re.S) or [''])[0]
        self.assertEqual({k: words(line(k)) for k in ('r', 'b', 'b2', 'b3', 'alone', 'i0', 'i1', 'i2', 'l0', 'l1')}, {
            'r': '', 'alone': '', 'b3': '', 'b2': 'the cost and benefit estimates', 'i0': 'the value it serves', 'i1': 'the expected readings',
            'b': 'the position on the topic axis; the Validity label on each objective criterion; the cost and benefit estimates, some with a range',
            'i2': 'the expected readings; the latest reading', 'l0': 'the kind of thing it connects; the direction it pushes',
            'l1': 'the kind of thing it connects; the direction it pushes; how X bears on Y, in one sentence'})
        self.assertNotIn('Typed by an author', self.page('r'))

    def test_a_sentence_an_author_typed_goes_by_the_name_of_its_line(self):
        """Sixty-five pages said "Only the one-sentence bridge is typed" over a table with no line of that name."""
        for kind, name in self.RS.BRIDGE.items():
            self.assertIn((name, ('bridge',)), self.RS.TYPED_INPUTS[kind])
            self.assertEqual(self.RS.bridge_label(kind).lower(), name.lower())
        self.assertIn(self.RS.bridge_label('linkage'), self.checks('l1')[0])

    def test_costs_with_no_unit_are_in_no_category(self):
        """Seven beliefs whose costs name no unit had a table of totals with one line, Other: "Counted in a unit the word list
        does not recognise"."""
        import views as VW
        self.assertEqual([VW.category_of(u) for u in ('', '  ', None)], ['', '', ''])
        self.assertEqual((VW.category_of('zorkmids'), VW.category_of('dollars a year')), (VW.OTHER, 'Money'))
        self.assertNotIn('Totals for each category', self.page('b2'))
        self.assertNotIn(VW.CATEGORY_MEANING[VW.OTHER], words(self.page('b2')))
        part = self.part(self.page('b'), 'Totals for each category')
        self.assertTrue(words(part).split('Money')[1].startswith(' Dollars'), words(part)[:200])
        self.assertIn('one with no unit is in no category', words(part))
        counted = [[w for w, _ in r] for r in cells(re.search(r'<tbody>(.*?)</tbody>', part, re.S).group(1), 'td')]
        self.assertEqual(sum(int(r[1]) + int(r[2]) for r in counted), 4, 'the four with a unit are not the four counted')
        costs = ''.join(self.RS.render_costs(self.c, 'x').values())
        self.assertIn('Every cost and benefit on the site with a unit, counted by category.', costs)
        line = re.search(r'Most likely benefit: [^\n]*?A paved lot costs less to keep\.?</a>(.*?)</div>', costs, re.S).group(1)
        self.assertEqual(words(line), '\u00b7 likelihood 0.50', 'a cost in no unit is given a category')

    def test_an_interest_page_has_a_check_table_only_where_a_reading_is_typed(self):
        for key, readings in (('i0', False), ('i1', True), ('i2', True)):
            self.assertEqual('Check table' in words(self.page(key)), readings, key)

    def test_two_beliefs_under_one_topic_list_each_other(self):
        c = self.c; two = [c.tabs['b'], c.tabs['b2']]; was = c.topic_beliefs
        c.topic_beliefs = lambda t: list(two) if t == 't' else was(t)
        try: h = self.page('b')
        finally: del c.topic_beliefs
        self.assertEqual(re.findall(r'<li\b', self.part(h, '<span>Related Beliefs</span>')), ['<li'] * 2)
        self.assertIn('The city should pave fewer lots.', self.part(h, '<span>Related Beliefs</span>'))

    def test_a_belief_alone_under_its_topic_lists_no_related_beliefs(self):
        part = self.part(self.page('alone'), 'Related Beliefs')
        self.assertNotIn('<ol', part); self.assertNotIn('(this page)', part)
        self.assertIn('add-belief', part, 'the way to add the first one went with the list')


class OneBelief:
    """Small sites of one belief, b, each with the few entries a test is about."""

    @classmethod
    def setUpClass(cls):
        try: import render_site as RS
        except ImportError as e: raise unittest.SkipTest(str(e))
        cls.RS = RS
        cls.made = []

    @classmethod
    def tearDownClass(cls):
        for d in cls.made: shutil.rmtree(d, ignore_errors=True)

    def site(self, edges, pages=(), topics=()):
        """A site of one belief, b, with these entries and pages beside it."""
        d = tempfile.mkdtemp(prefix='filled-one-'); self.made.append(d)
        IT.write_csv([*([] if any(p['key'] == 'b' for p in pages) else [dict(key='b', kind='belief', text='The city should plant street trees.', topic='t')]), *pages],
                     [dict({'page': 'b'}, **e) for e in edges], d, topics=[*topics, *([] if any(t['key'] == 't' for t in topics) else [dict(key='t', name='Trees', axis='')])])
        c = self.RS.Corpus(d, 'x'); c.prov = {'rev': None, 'date': None, 'dirty': False}
        return c

    def belief(self, c, key='b'): return self.RS.finish(self.RS.render_belief(c, c.tabs[key]))
    def topic(self, c, key='t'): return self.RS.finish(self.RS.render_topic(c, key, 'x'))


class WhatIsFiledIsShown(OneBelief, unittest.TestCase):
    """The other half of the rule: a part nothing is filed in is not on the page, and the first entry filed in any part puts
    it there. Two readers of the change (December 2026) found entries it did not hold for, on small sites like these."""

    def test_one_entry_in_any_part_of_a_belief_is_on_its_page(self):
        """A compromise or a short-term effect filed first was on no page but a list, and the belief's own page went on
        offering to add the first one."""
        said = 'Fund saplings from the parking levy.'
        for section, side, more in (('compromise', '', {}), ('shared_interest', '', {}), ('alternative', 'agree', {}), ('obstacle', 'disagree', {}), ('bias', 'agree', {}),
                                    ('motive', 'agree', {'extra': 'actual: Votes'}), ('short_term', '', {}), ('long_term', '', {}), ('interest', 'agree', {}), ('cba', 'disagree', {})):
            with self.subTest(section):
                c = self.site([dict(section=section, side=side, claim='e', **more)], [dict(key='e', kind='interest' if section == 'interest' else 'claim', text=said)])
                h = self.belief(c)
                self.assertIn(said, h[:h.index('id="contribute"')], f'an entry filed as {section} is not on its page')
                self.assertRegex(h, rf'value="{section}"[^>]*>Add '); self.assertNotRegex(h, rf'value="{section}"[^>]*>Add the first', 'the page offers to add the first of what it has')
                self.assertEqual(('Interests and Motivations' in h, 'Potential Benefits' in h or 'Potential Costs' in h), (section == 'interest', section == 'cba'))
                self.assertNotIn('Totals for each category', h)
                self.assertEqual(self.RS.at_interests(c, c.tabs['b']).endswith('#interests'), ' id="interests"' in h)

    def test_the_panel_of_a_policy_speaks_of_costs_once_one_is_filed(self):
        said, shade = 'Whether acting on it is worth what it costs', dict(key='e', kind='claim', text='Shade cools a street.')
        for section, there in (('argument', False), ('cba', True)):
            self.assertEqual(said in words(self.belief(self.site([dict(section=section, side='agree', claim='e')], [shade]))), there, section)

    def test_a_label_on_one_criterion_of_two_is_still_said_to_be_typed(self):
        c = self.site([dict(section='criterion', claim='e', extra='validity: High'), dict(section='criterion', claim='f')],
                      [dict(key='e', kind='claim', text='Street temperature in July is a fair measure.'), dict(key='f', kind='claim', text='Trees alive after five years is a fair measure.')])
        self.assertIn('Validity is typed by the author, not computed, and no score reads it; Validity typed Low marks a criterion as failing.', words(self.belief(c)))

    def test_a_topic_page_names_only_the_scale_somebody_placed_a_belief_on(self):
        tree = dict(key='t', name='Trees', axis='more trees')
        for section, category, named, other in (('direction', '+100', 'Direction (which way it points', 'Claim Strength (how strongly'), ('strength', 'Strong', 'Claim Strength (how strongly it is worded', 'Direction (which way')):
            c = self.site([dict(page='t', section=section, category=category, side='agree', text='Plant every street.')], topics=[tree])
            note = words(self.topic(c)).split('What an author typed')[1].split('What this page does')[0]
            self.assertIn('where a belief sits under ' + named, note); self.assertNotIn(other, note)

    def test_the_note_on_categories_is_on_every_file_of_the_list_that_has_the_column(self):
        """The totals stand on the file the list opens on, whose own beliefs may have no category."""
        from unittest import mock
        c = self.site([dict(section='cba', side='agree', claim='e'), dict(section='cba', side='disagree', claim='f'), dict(page='b2', section='cba', side='agree', claim='g', category='zorkmids')],
                      [dict(key='b', kind='belief', text='The city should plant street trees.', topic='t'), dict(key='b2', kind='belief', text='The city should plant hedges.', topic='t'),
                       *(dict(key=k, kind='claim', text=x) for k, x in (('e', 'Bills would fall.'), ('f', 'Crews would prune.'), ('g', 'Birds would nest.')))])
        with mock.patch.object(self.RS, 'LIST_PER', 1): files = [self.RS.finish(h) for h in self.RS.render_costs(c, 'x').values()]
        self.assertEqual(len(files), 2)
        column = [bool(re.search(r'<th\b[^>]*>(?:Category|Categories)</th>', h)) for h in files]
        alone = '<th' in files[0] and not re.search(r'<th\b[^>]*>Categories</th>', files[0])
        self.assertTrue(alone and all(column), 'the file the list opens on no longer shows the totals over beliefs with no category')
        for h in files: self.assertIn('is filed under a category by the unit it is counted in', words(h))
        self.assertIn('1 of the 1 is counted in a unit the word list does not recognise and sits under Other.', words(files[0]), 'a cost with no unit is counted among those that have one')

    def test_a_value_ranked_by_one_side_is_not_said_to_be_ranked_by_two(self):
        for extra, line in (('value: Shade | srank: 1 | orank: 3', 'The two rank columns are typed by the author.'), ('value: Shade | orank: 1', 'The ranks are typed by the author.'), ('value: Shade', None)):
            c = self.site([dict(section='value', extra=extra)])
            got = self.belief(c)
            self.assertIn('Core Values Conflict', got)
            self.assertEqual([x for x in ('The two rank columns are typed by the author.', 'The ranks are typed by the author.') if x in got], [line] if line else [])

    def test_one_end_of_a_range_is_on_the_line_it_sets(self):
        """The band beside an expected value was worked out from a low end the page showed nowhere."""
        for typed, want in (({'mag_low': 60}, 'Estimate 100 Low end 60.00 Likelihood 0.50 Expected value 50.00 (30.00 to 50.00)'),
                            ({'mag_high': 180}, 'Estimate 100 High end 180 Likelihood 0.50 Expected value 50.00 (50.00 to 90.00)'),
                            ({'mag_low': 60, 'mag_high': 180}, 'Estimate 100 Range 60.00 to 180 Likelihood 0.50 Expected value 50.00 (30.00 to 90.00)'),
                            ({}, 'Estimate 100 Likelihood 0.50 Expected value 50.00')):
            c = self.site([dict(section='cba', side='agree', claim='e', category='dollars', magnitude=100, **typed)], [dict(key='e', kind='claim', text='Bills would fall.')])
            h = self.belief(c)
            self.assertEqual(words(re.search(r'<div class="fx">(.*?)</div>', h[h.index('Potential Benefits'):], re.S).group(1)), want)
            self.assertIn('the author types each estimate in its own units' + (', with a range where one is stated;' if typed else ';'), h, typed)

    def test_who_gains_in_two_units_still_gains(self):
        """The owners of three teams gained in dollars and in viewers and paid in one unit, and under Who gains, who pays the page
        showed only what they pay."""
        claims = [dict(key=k, kind='claim', text=t) for k, t in (('g1', 'Bills would fall.'), ('g2', 'More people would walk.'), ('p1', 'Crews would prune.'))]
        c = self.site([dict(section='interest', side='agree', claim='i'),
                       dict(section='cba', side='agree', claim='g1', category='dollars', magnitude=100, who='i'), dict(section='cba', side='agree', claim='g2', category='walkers', magnitude=10, who='i'),
                       dict(section='cba', side='disagree', claim='p1', category='dollars', magnitude=20, who='i')], [*claims, dict(key='i', kind='interest', text='Shopkeepers want a busy street.')])
        h = self.belief(c); table = re.search(r'Who gains, who pays.*?(<table.*?</table>)', h, re.S).group(1)
        (head, line) = (seen(part)[0] for part in table.split('</thead>'))
        self.assertEqual(head, ['Interest', 'Benefits, expected value', 'Costs, expected value'], 'a net that cannot be worked out has a column')
        self.assertEqual(line[1:], ['in 2 units', '10.00'])

    def test_a_topic_page_keeps_what_was_typed_when_a_scale_has_nothing_on_it(self):
        """The line that says which side is Pro stood in the table of positions and went with it, while the scales under it kept
        their Pro and Anti columns; a core split typed alone was on no page."""
        tree = dict(key='t', name='Trees', axis='more trees')
        c = self.site([dict(page='t', section='strength', side='agree', category='Strong', text='Every street needs shade.')], [dict(key='u', kind='belief', text='A river needs a name.', topic='t2')],
                      [tree, dict(key='t2', name='Rivers', axis='')])
        c.specs[c.tabs['b']]['topic'] = None
        for b in c.beliefs: c.specs[b].pop('positivity', None)
        page = self.topic(c)
        self.assertNotIn('id="direction"', page, 'a scale with nothing on it keeps its heading')
        self.assertIn('<strong>Positive means:</strong> more trees', page)
        self.assertEqual(page.count('Positive means:'), 1)
        split = self.topic(self.site([dict(page='t', section='stack', category='split', text='Whether shade is a public good.')], topics=[tree]))
        part = split[split.index('Assumption Stack'):]
        self.assertIn('Whether shade is a public good.', part[:part.index('<h2')])
        self.assertNotIn('Continuum 3 sorts beliefs by altitude', split, 'the caption describes a list that is not there')

    def test_a_topic_page_says_only_what_it_holds(self):
        """Six topics opened with "0 findings listed, 0 with a source type named", and the closing words of others named an
        Evidence Ledger, a list of works and labels that were not on the page."""
        tree = dict(key='t', name='Trees', axis='more trees')
        bare = self.topic(self.site([dict(page='t', section='common', category='conflict', text='Shade against views'), dict(page='t', section='criteria', text='July street temperature')], topics=[tree]))
        for gone in ('Evidence Depth', 'findings listed', 'the labels on each criterion', 'the Evidence Ledger', 'Best Media', 'What both sides want', 'compromises people have proposed',
                     'Criteria Score', 'Its author also labels it', 'Advertised values each side claims'):
            self.assertNotIn(gone, bare)
        self.assertIn('Where the two sides differ on values that no evidence settles.', bare)
        self.assertIn('Controversy', bare); self.assertIn('1 belief and 0 pages beneath it.', bare)
        full = self.topic(self.site([dict(page='t', section='common', category=k, text=x) for k, x in (('shared', 'Cooler streets'), ('conflict', 'Shade against views'), ('compromise', 'Shorter trees'))]
                                    + [dict(page='t', section='criteria', claim='k', extra='validity: High | linkage: High'), dict(page='t', section='topic_values', side='agree', extra='advertised: Health | critics: Votes'),
                                       dict(section='evidence', side='agree', claim='f'), dict(section='media', side='agree', claim='w')],
                                    [dict(key='k', kind='claim', text='July street temperature is a fair yardstick.'), dict(key='f', kind='claim', text='A 2024 count found shaded streets cooler.', etype='observational'),
                                     dict(key='w', kind='media', text='Trees, a book', type='Book')], topics=[tree]))
        for there in ('1 finding listed', '1 with a source type named', 'the labels on each criterion', 'the Evidence Ledger and Best Media are read from the belief pages beneath this topic, so a finding or a work is added',
                      'What both sides want, where the two sides differ on values that no evidence settles, and the compromises people have proposed.', 'as its Criteria Score',
                      'Advertised values each side claims, and the motivation critics attribute.'):
            self.assertIn(there, words(full))
        self.assertRegex(words(full), r'Its author also labels it by Validity \(does it capture what we claim\?\) and Linkage \(how directly it connects to the claim\): typed')
        self.assertNotIn('Reliability</strong> (', full)

    def test_a_topics_metrics_count_what_is_sourced_and_what_is_argued_both_ways(self):
        pages = [dict(key='b2', kind='belief', text='Every street should have a bench.', topic='t'), dict(key='r', kind='claim', text='Shade cools a street.'),
                 dict(key='s', kind='claim', text='Trees drop leaves.'), dict(key='f', kind='claim', text='A 2024 count found shaded streets cooler.', etype='observational'),
                 dict(key='g', kind='claim', text='Neighbors say the shade helps.')]
        said = words(self.topic(self.site([*(dict(page=p, section='argument', side=side, claim=k) for p, side, k in (('b', 'agree', 'r'), ('b', 'disagree', 's'), ('b2', 'agree', 'r'))),
                                           *(dict(section='evidence', side='agree', claim=k) for k in ('f', 'g'))], pages, [dict(key='t', name='Trees', axis='more trees')])))
        self.assertRegex(said, r'2 findings listed ?, 1 with a source type named'); self.assertIn('(1 of 2 have reasons listed on both sides)', said)

    def test_a_work_with_one_belief_is_not_said_to_tie(self):
        """367 work pages said "Every one reads the same" under one belief, beside a caption that said how they are ranked."""
        works = lambda n: self.site([dict(page=f'b{i}' if i else 'b', section='media', side='agree' if i != 2 else 'disagree', claim='w') for i in range(n)],
                                    [dict(key='w', kind='media', text='Trees, a book', type='Book'), *(dict(key=f'b{i}', kind='belief', text=f'Street {i} should have trees.', topic='t') for i in range(1, n))])
        got = {}
        for n in (1, 2):
            c = works(n); h = self.RS.finish(self.RS.render_media(c, c.tabs['w']))
            got[n] = ('Every one reads the same' in h, 'Ranked by carried truth' in h)
        self.assertEqual(got, {1: (False, False), 2: (True, False)})
        c = self.site([dict(section='media', side='agree', claim='w'), dict(page='b1', section='media', side='agree', claim='w'), dict(page='b1', section='evidence', side='agree', claim='f')],
                      [dict(key='w', kind='media', text='Trees, a book', type='Book'), dict(key='b1', kind='belief', text='A shaded street is cooler.', topic='t'),
                       dict(key='f', kind='claim', text='A 2024 count found shaded streets cooler.', parent='b1', etype='observational', erq='4', erp='100')])
        h = self.RS.finish(self.RS.render_media(c, c.tabs['w']))
        self.assertEqual(('Every one reads the same' in h, 'Ranked by carried truth' in h), (False, True), 'two beliefs that read differently are not ranked')

    def test_the_beliefs_a_work_carries_go_by_carried_truth_times_linkage(self):
        """The guide said the belief the work bears on most comes first, which is the largest linkage alone."""
        found = lambda k, at, **more: dict(key=k, kind='claim', text=f'A count of {k} found shaded streets cooler.', parent=at, etype='observational', **more)
        for shaded, half in (('agree', 'agree'), ('disagree', 'agree'), ('agree', 'disagree')):
            c = self.site([dict(section='media', side=shaded, claim='w', link='l'), dict(section='evidence', side='agree', claim='f'), dict(section='evidence', side='agree', claim='g'),
                           dict(page='b1', section='media', side=half, claim='w'), dict(page='b1', section='evidence', side='agree', claim='h')],
                          [dict(key='w', kind='media', text='Trees, a book', type='Book'), dict(key='b1', kind='belief', text='A shaded street is quieter.', topic='t'), dict(key='l', kind='linkage', x='w', y='b', parent='b', etype='observational', erq='4', erp='70'),
                           found('f', 'b', erq='4', erp='100'), found('g', 'b', erq='4', erp='100'), found('h', 'b1', erq='1', erp='60')])
            h = self.RS.finish(self.RS.render_media(c, c.tabs['w'])); part = h[h.index('Beliefs This Work Carries'):]; rows = [r for r in cells(part[:part.index('</table>')], 'td') if len(r) == 6]
            self.assertEqual([r[0][0] for r in rows], ['1', '2']); one, two = ([float(r[i][0]) for i in (3, 5)] for r in rows)
            self.assertTrue(rows[0][1][0].startswith('The city should plant'), 'the larger product is not first'); self.assertLess(one[0], two[0], 'the fixture has the largest linkage first already'); self.assertGreater(abs(one[1]), abs(two[1]))
        # and with a linkage argued down far enough the belief that reads further from the middle comes second
        c = self.site([dict(section='media', side='agree', claim='w', link='l'), dict(section='evidence', side='agree', claim='f'), dict(page='b1', section='media', side='agree', claim='w'), dict(page='b1', section='evidence', side='agree', claim='h')],
                      [dict(key='w', kind='media', text='Trees, a book', type='Book'), dict(key='b1', kind='belief', text='A shaded street is quieter.', topic='t'), dict(key='l', kind='linkage', x='w', y='b', parent='b', etype='observational', erq='4', erp='2'),
                       found('f', 'b', erq='4', erp='100'), found('h', 'b1', erq='2', erp='90')])
        h = self.RS.finish(self.RS.render_media(c, c.tabs['w'])); part = h[h.index('Beliefs This Work Carries'):]; rows = [r for r in cells(part[:part.index('</table>')], 'td') if len(r) == 6]
        one, two = ([float(r[i][0]) for i in (3, 5)] for r in rows); self.assertTrue(rows[0][1][0].startswith('A shaded street'), 'the larger carried truth is first, whatever its linkage')
        self.assertLess(abs(one[1]), abs(two[1]), 'the fixture has the largest carried truth first already'); self.assertGreater(abs(one[0] * one[1]), abs(two[0] * two[1]))


class WhatAFormTakesIsShown(unittest.TestCase):
    """Every Add link on a page of every kind, pressed, with every box its form shows filled in, and filed the way the intake
    workflow files a post. The first run (December 2026) found that whoever added an interest, a value, a dispute, a definition
    or anything on a topic page was not named beside it, that a source given for an interest reached nobody but the
    maintainer, and that the day a book's prediction was due was asked for and shown nowhere. The boxes for a source are
    filled in for every table, because GitHub's own form, which a reader without scripts gets, has them for every table."""

    @staticmethod
    def site():
        """A page of every kind with nothing on it but what it takes to be there."""
        page = lambda key, kind, text='', parent='b', **more: dict(key=key, kind=kind, text=text, parent=parent, **more)
        pages = [dict(key='b', kind='belief', text='The city should plant street trees.', topic='t'), page('r', 'claim', 'Shade cools a street.'), page('q', 'claim', 'Leaves clog drains.'),
                 page('l', 'linkage', type='Argument', direction='Supports', x='r', y='b'), page('m', 'importance', rowkind='reason to agree', x='r', y='b'), page('u', 'uniqueness', x='r', y='q'),
                 page('e', 'equivalence', x='r', y='q'), page('i', 'interest', 'Renters want a cooler street.'), page('d', 'driver', x='i', y='b'), page('w', 'media', 'The Shade Report', type='Report')]
        edges = [dict(page='b', section='argument', side='agree', claim='r', link='l', imp='m', uniq='u'), dict(page='b', section='argument', side='disagree', claim='q'),
                 dict(page='b', section='interest', side='agree', claim='i', drives='d'), dict(page='b', section='media', side='agree', claim='w'), dict(page='b', section='similar', side='moderate', claim='q', equiv='e')]
        return pages, edges, [dict(key='t', name='Trees', axis='more trees'), dict(key='s', name='The history of streets', axis='')]

    def built(self, pages, edges, topics):
        """Every page of the site these tables make: {file: its markup}."""
        import contextlib, io
        src, out, got = tempfile.mkdtemp(), tempfile.mkdtemp(), {}
        try:
            IT.write_csv(pages, edges, src, topics=topics)
            with contextlib.redirect_stdout(io.StringIO()): _, broken = self.RS.build(src, out)
            self.assertEqual(broken, [])
            for folder in ('p', 't'):
                for fn in sorted(os.listdir(os.path.join(out, folder))):
                    if not fn.endswith('.html'): continue
                    with open(os.path.join(out, folder, fn), encoding='utf-8') as fh: got[f'{folder}/{fn}'] = fh.read()
        finally: shutil.rmtree(src, ignore_errors=True); shutil.rmtree(out, ignore_errors=True)
        return got

    def said(self, html):
        """The words of each page, its scripts and markup out."""
        return {at: re.sub(r'\s+', ' ', htmlmod.unescape(re.sub(r'<[^>]+>', '', re.sub(r'<script\b.*?</script>', '', h, flags=re.S)))) for at, h in html.items()}

    def test_every_answer_to_an_argument_is_on_the_page_it_is_filed_on(self):
        """The Respond link beside an argument, a finding, a prediction, a work and a helping argument: every kind of post its page
        offers, on both sides where it takes either, lands on a page that shows its words, its source and who added it."""
        try: import render_site as RS
        except ImportError as e: raise unittest.SkipTest(str(e))
        import intake as IN, vocab as V
        type(self).RS = RS; kinds = {asked: ids for _, asked, ids in V.GROUPS}
        pages, edges, topics, _ = everything()
        linked = sorted({m.groups() for h in self.built(pages, edges, topics).values() for m in re.finditer(r'respond\.html\?page=([^&"]+)&amp;row=([^&"]+)&amp;as=(\w+)', h)})
        first = {noun: (page, row) for page, row, noun in reversed(linked)}
        self.assertEqual(set(first), {w for asks in RS.RESPOND for w in asks[0].split()})
        d, typed = tempfile.mkdtemp(), []
        try:
            IT.write_csv(pages, edges, d, topics=topics); tables = IN.Tables(d)
            for noun, (page, row) in sorted(first.items()):
                offered = [k for who, _, asked, _, _ in RS.RESPOND if noun in who.split() for k in kinds[asked]]
                if noun in ('argument', 'work'): offered += [k for family, _, ids in V.GROUPS if family == 'fallacy' for k in ids]
                self.assertGreater(len(offered), 4, noun)
                for k in offered:
                    for side in (IN.SIDES if V.BY_ID[k]['side'] == 'either' else (V.BY_ID[k]['side'] or 'agree',)):
                        n = len(typed); f = dict(dict.fromkeys(IN.FIELDS['contribution'].values(), ''), page=page, row=row, tag=k, side=side, text=f'Reader {n} says bridge {n} is blue.',
                                                 source=f'Gazette, volume {n}', url=f'https://example.org/{n}', date='2026-12-20')
                        sub = {'form': 'contribution', 'fields': f, 'number': n, 'login': f'reader-{n}', 'date': '2026-12-28', 'title': ''}
                        IN.aim(sub, tables); tables.add(*IN.rows_for(sub, tables)[:2])
                        typed.append((noun, k, f'p/{f["page"]}.html', f['url'], (f['text'].rstrip('.'), f['source'], f'@reader-{n} on 2026-12-28')))
        finally: shutil.rmtree(d, ignore_errors=True)
        after = self.built(tables.pages, tables.edges, topics); said = self.said(after)
        self.assertEqual([(noun, k, at, v) for noun, k, at, _, want in typed for v in want if v not in said[at]], [])
        self.assertEqual([(noun, k, at, url) for noun, k, at, url, _ in typed if f'href="{url}"' not in after[at]], [])

    def test_every_box_of_every_form_is_on_the_page_it_was_posted_from(self):
        try: import render_site as RS
        except ImportError as e: raise unittest.SkipTest(str(e))
        import intake as IN, json
        type(self).RS = RS
        pages, edges, topics = self.site(); d = tempfile.mkdtemp()
        try: IT.write_csv(pages, edges, d, topics=topics); tables = IN.Tables(d)
        finally: shutil.rmtree(d, ignore_errors=True)
        posts, typed = [], []
        for at, h in self.built(pages, edges, topics).items():
            forms = {m.group(1): dict(re.findall(r'name="(\w+)" value="([^"]*)"', m.group(2))) for m in re.finditer(r'<form id="(\w+)"[^>]*>(.*?)</form>', h, re.S)}
            for b in re.findall(r'<button class="addlink"[^>]*>', h):
                a, o = dict(re.findall(r'(\w+)="([^"]*)"', b)), re.search(r"data-o='([^']*)'", b)
                section, on = a['value'], forms[a['form']]; F = dict(RS.FORMS[section], **json.loads(htmlmod.unescape(o.group(1)) if o else '{}'))
                for category in IN.CATEGORIES.get(section) or (('general', 'political', 'topic', 'A', 'B.1') if section == 'rung' else ('',)):
                    n = len(posts); f = dict.fromkeys(IN.FIELDS['contribution'].values(), '')
                    f.update(page=on['page'], section=section, side=on['side'], text=f'Reader {n} says bridge {n} is blue.', category=category)
                    want = {'the claim': f['text'].rstrip('.'), 'who added it': f'@reader-{n} on 2026-12-28'}
                    want[F['source'] or 'the source'] = f['source'] = f'Gazette, volume {n}'
                    f['url'] = f'https://example.org/{n}'; f['date'] = f'2026-11-{1 + n % 28:02d}'; want['the day it was checked'] = f'checked {f["date"]}'
                    if F['reading']: want['the latest reading'] = f['reading'] = f'{n} bushels last spring'
                    if F['est']:
                        f.update(magnitude=str(5000 + n), mag_low=str(4000 + n), mag_high=str(6000 + n), units=f'crates of paint {n}', who='Renters want a cooler street.')
                        want.update({'the estimate': f'{5000 + n:,}', 'the low end': f'{4000 + n:,}', 'the high end': f'{6000 + n:,}', 'the units': f['units'], 'who gains or pays': f['who'].rstrip('.')})
                    p, e, _ = IN.rows_for({'form': 'contribution', 'fields': f, 'number': n, 'login': f'reader-{n}', 'date': '2026-12-28', 'title': ''}, tables)
                    posts.append((p, e)); typed.append((at, section, f['url'], want))
        after = self.built(pages + [x for p, _ in posts for x in p], edges + [x for _, e in posts for x in e], topics); said = self.said(after)
        lost = [(at, section, box, v) for at, section, _, want in typed for box, v in want.items() if v not in said[at]]
        lost += [(at, section, 'the address', url) for at, section, url, _ in typed if f'href="{url}"' not in after[at]]
        # a work's own page opens the address it was posted with
        for (p, _), (_, _, url, _) in zip(posts, typed):
            lost += [(x['key'], 'where to find it', url) for x in p if x['kind'] == 'media' and f'Where to find it: Gazette, volume {url.split("/")[-1]}, <a href="{url}"' not in after[f'p/{x["key"]}.html']]
        self.assertEqual(lost, [])
        self.assertEqual({s for _, s, _, _ in typed}, set(RS.FORMS) - {'belief'}, 'a form no page of this small site has a link to')
        self.assertEqual({s for _, s, _, want in typed if 'the latest reading' in want}, {'criterion'})


class WhatStandsWhere(OneBelief, unittest.TestCase):
    """What a page draws and where, held after a reader broke the code on purpose, one line at a time (December 2026), and no
    test noticed: the two sides of a scale turned round, an arrow drawn from nothing, a premise that reads truer listed under
    one that does not."""
    TREE = dict(key='t', name='Trees', axis='more trees')

    def part(self, h, anchor):
        i = h.index(f'id="{anchor}"') if f'id="{anchor}"' in h else h.index(anchor)
        return h[i:h.find('<h2', i)]

    def lines(self, h, anchor): return [r for r in cells(self.part(h, anchor), 'td') if r]

    def at(self, c, **where):
        """Give beliefs a position, as their pages' own cells do."""
        for key, x in where.items(): c.specs[c.tabs[key]]['positivity'] = x
        return c

    def test_general_to_specific_has_for_on_the_left_and_an_arrow_only_between_two_things(self):
        def rungs(*typed):
            h = self.topic(self.site([dict(page='t', section='rung', side=s, category=at, text=x) for s, at, x in typed], topics=[self.TREE]))
            return [[w for w, _ in line] for line in self.lines(h, 'specificity')]
        self.assertEqual(rungs(('disagree', 'general', 'Cities spend too much.'), ('agree', 'general', 'Cities should be livable.'), ('agree', 'A.1', 'Plant oaks.')),
                         [['Most General (Worldview)', 'Cities should be livable.', 'Cities spend too much.'], ['branches into subcategories \u2193'],
                          ['\u251c\u2500 Subcategory A'], ['\u2514\u2500 Specific', 'Plant oaks.', '']])
        self.assertEqual(rungs(('agree', 'A.1', 'Plant oaks.')), [['\u251c\u2500 Subcategory A'], ['\u2514\u2500 Specific', 'Plant oaks.']])

    def test_a_claim_filed_twice_in_one_branch_is_listed_once(self):
        """The branch on officials' stock holdings listed one reason against a ban on its first line and again on its fifth (December 2026)."""
        pages = [dict(key='o', kind='claim', text='Oaks live longest.'), dict(key='q', kind='claim', text='Roots lift pavement.')]
        at = lambda side, where, key: dict(page='t', section='rung', side=side, category=where, claim=key)
        def branch(*typed): return [[w for w, _ in line] for line in self.lines(self.topic(self.site(list(typed), pages, [self.TREE])), 'specificity')]
        oaks, roots = 'Oaks live longest. +0.00', 'Roots lift pavement. +0.00'
        self.assertEqual(branch(at('agree', 'A.1', 'o'), at('disagree', 'A.1', 'q'), at('agree', 'A.2', 'b'), at('disagree', 'A.2', 'q'), at('disagree', 'A.3', 'q')),
                         [['\u251c\u2500 Subcategory A'], ['\u2514\u2500 Specific', oaks, roots], ['\u2514\u2500 Specific', 'The city should plant street trees. draft +0.00', '']])
        self.assertEqual(branch(at('agree', 'A', 'o'), at('agree', 'A.1', 'o'), at('disagree', 'A.2', 'o'), at('agree', 'B.1', 'o')),
                         [['\u251c\u2500 Subcategory A', oaks, ''], ['\u2514\u2500 Specific', '', oaks], ['\u251c\u2500 Subcategory B'], ['\u2514\u2500 Specific', oaks, '']],
                         'another side or another branch is another place')

    def test_like_reasons_are_said_to_share_one_reasons_worth_only_where_a_score_shares_it(self):
        """A study's page said so of three pairs that each counted in full (December 2026)."""
        pages = [dict(key='x', kind='claim', text='Street trees cool the pavement in summer.'), dict(key='y', kind='claim', text='Street trees cool pavement in the summer.'),
                 dict(key='w', kind='media', text='The Shade Report', format='Report'), dict(key='l', kind='linkage', text='Shade is why trees matter.')]
        for page, shares in (('b', True), ('l', True), ('w', False)):
            twice = [dict(page=page, section='argument', side='agree', claim=k) for k in ('x', 'y')]
            c = self.site([*twice, dict(section='media', side='agree', claim='w'), dict(section='argument', side='agree', claim='o', link='l')], [*pages, dict(key='o', kind='claim', text='Oaks live longest.')])
            pid = c.tabs[page]; said = ' '.join(x[2] for x in c.integ.of(pid))
            self.assertIn('One pair of reasons here reads alike', said, page)
            self.assertEqual('share one reason\u2019s worth' in said, shares, page)
            self.assertEqual([r['uniq'] for r in c.stats(pid)['rows']['agree'] if r['uniq'] != 1], [0.5, 0.5] if shares else [], page)
        # five beliefs said it of a reason and a finding, which each count in full
        c = self.site([dict(section=s, side='agree', claim=k) for s, k in (('argument', 'x'), ('evidence', 'y'))], pages)
        said = ' '.join(x[2] for x in c.integ.of(c.tabs['b']))
        self.assertIn('One pair of entries here reads alike', said); self.assertNotIn('worth', said)
        self.assertEqual([c.stats(c.tabs['b'])['rows'][k][0]['uniq'] for k in ('agree', 'for')], [1, 1])

    def test_beliefs_under_a_root_nobody_has_placed_have_no_arrow_above_them(self):
        pages = [dict(key='k', kind='belief', text='The city should plant oaks.', topic='t', parent='b')]
        self.assertNotIn('branches into', self.topic(self.at(self.site([], pages, [self.TREE]), k=60)))
        self.assertIn('branches into the specific beliefs beneath', self.topic(self.at(self.site([], pages, [self.TREE]), k=60, b=80)))

    def test_load_bearing_parts_go_by_truth(self):
        pages = [dict(key='p1', kind='claim', text='Cooler is better.'), dict(key='p2', kind='claim', text='Shade cools a street.', etype='statistics', erq='4', erp='90')]
        for placed, name in (({'b': 80}, 'Load-bearing parts of the beliefs here'), ({}, 'Load-bearing parts of beliefs with no position typed yet')):
            h = self.topic(self.at(self.site([dict(section='component', claim=k, extra='lb: Y') for k in ('p1', 'p2')], pages, [self.TREE]), **placed))
            said = words(self.part(h, 'Assumption Stack'))
            self.assertRegex(said, name + r'.*Shade cools a street\. ?0\.\d\d ?; ?Cooler is better\. ?0\.50')

    def test_a_rank_with_no_value_named_is_no_value(self):
        h = self.topic(self.at(self.site([dict(section='value', extra='srank: 1 | why: It is what they say.')], topics=[self.TREE]), b=80))
        self.assertNotIn('Core Values Conflict', h[:h.index('id="about"')])
        h = self.topic(self.at(self.site([dict(section='value', extra='value: Health | srank: 1')], topics=[self.TREE]), b=80))
        self.assertEqual([[w for w, _ in x] for x in self.lines(h, 'Core Values Conflict')], [['Advertised: 1. Health']])

    def test_the_ledger_names_a_kind_of_source_only_where_one_is_typed(self):
        pages = [dict(key='f', kind='claim', text='A 2024 count found shaded streets cooler.', etype='observational'), dict(key='f2', kind='claim', text='Neighbors say the shade helps.')]
        c = self.site([dict(section='evidence', side='agree', claim=k) for k in ('f', 'f2')], pages, [self.TREE])
        got = {line[0][0]: line[1][0] for line in self.lines(self.topic(self.at(c, b=80)), 'The Evidence Ledger')}
        self.assertRegex(got['A 2024 count found shaded streets cooler.'], r'^0\.\d\d \([A-Z][^()]+\) Total score ')
        self.assertRegex(got['Neighbors say the shade helps.'], r'^0\.50 Total score ')
        page = self.belief(c)
        rests = {words(x[0]): words(x[1]) for x in re.findall(r'<td class="t"><a [^>]*>(.*?)</a>(.*?)</td>', page[page.index('Evidence Ledger'):], re.S)}
        self.assertIn('Rests on: ' + EV.rests({'etype': 'observational'}), rests['A 2024 count found shaded streets cooler.'])
        self.assertNotIn('replication', rests['A 2024 count found shaded streets cooler.'])
        self.assertNotIn('Rests on', rests['Neighbors say the shade helps.'])

    def test_children_are_explained_only_where_there_are_some(self):
        said, typed = 'column is where a full subcategory', [dict(page='t', section='common', category='shared', text='Cooler streets')]
        up, below = dict(key='up', name='Cities', axis=''), dict(key='oak', name='Oaks', parent='t', axis='')
        self.assertNotIn(said, self.topic(self.site(typed, topics=[up, dict(self.TREE, parent='up')])))
        branch = dict(page='t', section='rung', side='agree', category='A', text='Shade is a service.')
        self.assertIn(said + ' from Continuum 3 goes once', words(self.topic(self.site([*typed, branch], topics=[self.TREE, below]))))
        self.assertIn(said + ' goes once', words(self.topic(self.site(typed, topics=[self.TREE, below]))), 'the caption names a scale this page does not have')

    def test_the_words_for_the_three_scales_open_the_part_of_this_page_where_it_has_one(self):
        h = self.topic(self.at(self.site([dict(page='t', section='strength', side='agree', category='Strong', text='Every street needs shade.')], topics=[self.TREE]), b=80))
        self.assertIn('id="direction"', h); self.assertIn('id="claim-strength"', h); self.assertIn('id="specificity"', h)
        about = h[h.index('id="about"'):]
        self.assertEqual(re.findall(r'<a href="([^"]+)">(?:Direction|Claim Strength|Specificity)</a>', about)[:3], ['#direction', '#claim-strength', '#specificity'])
        c = self.site([dict(page='t', section='common', category='shared', text='Cooler streets')], [dict(key='o', kind='belief', text='A river needs a name.', topic='t2')], [self.TREE, dict(key='t2', name='Rivers', axis='')])
        c.specs[c.tabs['b']]['topic'] = None
        away = self.topic(c)
        self.assertNotIn('id="direction"', away)
        self.assertEqual(re.findall(r'<a href="([^"]+)">(?:Direction|Claim Strength|Specificity)</a>', away[away.index('id="about"'):])[:3],
                         ['../grouping.html#direction', '../grouping.html#strength', '../grouping.html#specificity'])

    def test_a_directory_marks_its_drafts(self):
        h = self.topic(self.site([]))
        self.assertIn('Beliefs filed beneath this topic', h)
        self.assertRegex(words(self.part(h, 'Beliefs filed beneath this topic')), r'The city should plant street trees\. draft 0\.50 ')

    def test_the_line_under_the_logical_form_names_a_weakest_part_only_where_there_is_one(self):
        said = lambda c: words(re.search(r'<p class="tot">([^<]*validity as argued.*?)</p>', self.belief(c), re.S).group(1))
        pages = [dict(key='p', kind='claim', text='Shade cools a street.'), dict(key='p2', kind='claim', text='Shade lowers a bill.', etype='statistics', erq='4', erp='90')]
        self.assertRegex(said(self.site([dict(section='component', claim='p', extra='lb: Y')], pages)), r'^Logical validity as argued 0\.50, as counted 0\.50')
        self.assertRegex(said(self.site([dict(section='component', claim='p2', extra='lb: Y')], pages)), r'^Weakest load-bearing component 0\.\d\d \u00b7 logical validity as argued')


class WhichPartsAPageShows(OneBelief, unittest.TestCase):
    """An entry filed on a kind of page with no part for it is on no page of the site. The Reason Outline filed findings and
    costs on linkage pages, and the form took ten answers to "How much does it matter here?" that no page showed (December
    2026). ise_tables.HOLDS is the one list of what each kind of page has a part for, and what a page draws is held to it."""
    KINDS = ('belief', 'claim', *IT.SPECIAL)
    SAID = 'Quokkas repaint seven bridges.'

    def carrying(self, kind, section, side):
        """A site whose page f, of this kind, has one entry filed in it, with the sentence SAID."""
        pages = [dict(key='r', kind='claim', text='Shade cools a street.', parent='b'), dict(key='q', kind='claim', text='Leaves clog drains.', parent='b'),
                 dict(key='i', kind='interest', text='Owners want a dry basement.', parent='b')]
        f = dict(key='f', kind=kind, parent='b')
        if kind in ('belief', 'claim'): f.update(text='The city should pave lots.', **(dict(topic='t', parent='') if kind == 'belief' else {}))
        elif kind == 'interest': f.update(text='Renters want a cooler street.')
        elif kind == 'media': f.update(text='A study of trees', type='Study')
        else: f.update(x='i' if kind == 'driver' else 'r', y='b' if kind in ('linkage', 'importance', 'driver') else 'q')
        e = dict(page='f', section=section, **(dict(side=side) if side else {}))
        if section == 'value': e['extra'] = f'value: {self.SAID}'
        elif section == 'definition': e['extra'] = f'term: Tree | definition: {self.SAID}'
        elif section == 'dispute': e.update(text='Empirical', extra=f'what: {self.SAID}')
        elif section == 'category': e['text'] = self.SAID
        else:
            e['claim'] = 'n'
            pages.append(dict(key='n', kind={'interest': 'interest', 'interest_listing': 'interest', 'media': 'media'}.get(section, 'claim'), text=self.SAID))
        return self.site([dict(section='argument', side='agree', claim='r'), dict(section='argument', side='disagree', claim='q'), e], [*pages, f])

    def parts(self, c, key='f'):
        """The words of a page's own parts: not the figures beside its title, the working of its numbers or the checks at its
        foot, which can name a claim that stands in no part of the page."""
        pid = c.tabs[key]
        h = self.RS.finish((self.RS.render_belief if c.kind(pid) in ('belief', 'claim') else self.RS.render_media if c.kind(pid) == 'media' else self.RS.render_special)(c, pid))
        h = h[:h.index('id="contribute"')]
        return ' '.join(words(x) for x in re.findall(r'<section\b.*?</section>', h, re.S) if not re.search(r'id="(?:numbers|engine|checks|sensitivity|needs|movers)"', x[:200]))

    def test_every_kind_of_page_shows_what_the_list_says_it_shows_and_nothing_else(self):
        sides, wrong, n = {**IT.SECTIONS, **{k: v['other'] for k, v in IT.SPLIT.items()}}, [], 0
        for kind in self.KINDS:
            for section, both in sides.items():
                for side in both:
                    said = self.SAID in self.parts(self.carrying(kind, section, side)); n += 1
                    if said != IT.holds(kind, section): wrong.append(f'{kind}: {section} {side or ""} is {"" if said else "not "}on the page')
        self.assertEqual(wrong, []); self.assertGreater(n, 300)
        self.assertEqual(set(IT.HOLDS), {*self.KINDS, 'topic', 'subject'}, 'a kind of page with no line in the list')

    def test_a_topic_shows_its_scales_only_where_people_take_a_side_on_it(self):
        """Entries for a scale were taken for a topic with none, and stood on no page: 86 of the 109 topics have none."""
        import intake as IN, outline_read as OR, outline_file as OF
        for axis, kind in (('more trees', 'topic'), ('', 'subject')):
            topics = [dict(key='t', name='Trees', axis=axis), dict(key='t2', name='Paving', axis='')]
            pages = [dict(key='b2', kind='belief', text='The city should pave less.', topic='t2'), dict(key='w', kind='media', text='A Book of Streets', parent='b2')]
            for section in IT.TOPIC_SECTIONS:
                with self.subTest(section, kind=kind):
                    said = 'A Book of Streets' if section == 'topic_media' else 'Paving' if section == 'related' else self.SAID
                    category = (IN.CATEGORIES.get(section) or [{'rung': 'general'}.get(section, '')])[0]
                    fields = dict.fromkeys(IN.FIELDS['contribution'].values(), '') | dict(page='t', section=section, side='agree', text=said, category=category)
                    made = {'claim': 'w'} if section == 'topic_media' else {'extra': 'advertised: ' + said} if section == 'topic_values' else {'text': 't2' if section == 'related' else said}
                    c = self.site([dict(page='t', section=section, side='' if section in IN.NO_SIDE else 'agree', category=category, **made)], pages, topics)
                    h = self.topic(c); shown = said in words(h[h.index('</h1>'):])
                    self.assertEqual((shown, IT.topic_kind(topics[0])), (IT.holds(kind, section), kind))
                    if section == 'topic_media': continue   # a form cannot post one, and an outline names the work by its page
                    c = self.site([], pages, topics); tables = IN.Tables(self.made[-1])
                    try: IN.check_contribution(dict(fields), tables); refused = []
                    except IN.IntakeError as no: refused = [str(no)]
                    line = f"In {section}{'' if section in IN.NO_SIDE else ' agree'}{f' ({category})' if category else ''}: {said}"
                    post = OF.file(OR.read(f'Page: [t]\n\n{line}\n', None), tables, IN.Matcher(self.made[-1]), login='ann', date='2026-12-28', issue=1)
                    refused += [s.text for s in post.stops]
                    self.assertEqual([('It goes on the page of the belief it is about, or on a topic people take a side on.' in told) for told in refused], [] if shown else [True, True], refused)

    def test_a_refusal_names_the_page_and_where_the_entry_goes(self):
        for kind in self.KINDS:
            for section in ('evidence', 'impact', 'interest_listing', 'category', 'related'):
                said = IT.no_part(kind, 'a thing like this', section)
                self.assertRegex(said, r'^(?:an? \w+ page|the page of a work), which has no part for a thing like this\. (?:It goes on the page|The page reads|Where This Page Is Used)')
                self.assertNotRegex(said, r'\ba (?:importance|interest|equivalence)\b|\ban (?:belief|claim|linkage|driver|uniqueness)\b')

    def test_a_work_filed_on_any_kind_of_page_leaves_the_site_whole(self):
        """One work filed on an importance page, with a reason on the other side, stopped the whole site from being built."""
        import contextlib, io
        n = 0
        for kind in self.KINDS:
            self.carrying(kind, 'media', 'agree'); pages, edges = IT.read_csv(self.made[-1])
            edges += [dict(page='f', section='argument', side='agree', text='A first reason.'), dict(page='f', section='argument', side='disagree', text='A reason on the other side.')]
            src, out = tempfile.mkdtemp(prefix='filled-one-'), tempfile.mkdtemp(prefix='filled-one-'); self.made += [src, out]
            IT.write_csv(pages, edges, src, topics=[dict(key='t', name='Trees', axis='')])
            with contextlib.redirect_stdout(io.StringIO()): _, broken = self.RS.build(src, out)
            self.assertEqual(broken, [], kind); n += 1
        self.assertEqual(n, 9)

    @mock.patch.object(TALLY, 'FROM_THE_DAY', ('linkage',))
    def test_reasons_that_something_matters_are_on_the_page_that_argues_it_and_move_nothing(self):
        """Every answer to "How much does it matter here?" was filed on the importance page and shown nowhere."""
        import vocab as V
        pages = [dict(key='r', kind='claim', text='Shade cools a street.', parent='b'), dict(key='m', kind='importance', x='r', y='b', parent='b'),
                 dict(key='i', kind='interest', text='Renters want a cooler street.', parent='b')]
        edges = [dict(section='argument', side='agree', claim='r', imp='m'), dict(page='m', section='interest_listing', claim='i')]
        before = self.site(edges, pages)
        kinds = [k for k in V.BY_ID.values() if k['target'] == 'imp' and k['section'] == 'argument' and k['side'] in ('agree', 'disagree')]
        self.assertEqual({k['side'] for k in kinds}, {'agree', 'disagree'}); self.assertGreater(len(kinds), 5)
        said = [(k['side'], f'Answer {i} to that question.') for i, k in enumerate(kinds)]
        after = self.site([*edges, *(dict(page='m', section='argument', side=side, text=t) for side, t in said)], pages)
        h = self.RS.finish(self.RS.render_special(after, after.tabs['m']))
        part = h[h.index(self.RS.MATTERS_TITLE):]; part = part[:part.index('</section>')]
        for_, against = part[part.index('Reasons it matters more'):part.index('Reasons it matters less')], part[part.index('Reasons it matters less'):]
        for side, t in said: self.assertIn(t, words(for_ if side == 'agree' else against))
        self.assertIn('No score reads these yet: Importance is the largest Effective above.', words(part))
        self.assertNotIn(self.RS.MATTERS_TITLE + '<', self.RS.finish(self.RS.render_special(before, before.tabs['m'])).split('id="contribute"')[0].replace('</span>', '<'))
        for c in (before, after): c.shown = (c.truth(c.tabs['m']), c.truth(c.tabs['b']), c.score(c.tabs['b']), c.stats(c.tabs['b'])['rows']['agree'][0]['imp'])
        self.assertEqual(before.shown, after.shown)

    def test_an_interest_with_no_side_is_on_the_page_it_is_at_stake_in(self):
        for key in ('b', 'c'):
            c = self.site([dict(page=key, section='interest_listing', claim='i')], [dict(key='c', kind='claim', text='Shade cools a street.', parent='b'), dict(key='i', kind='interest', text='Renters want a cooler street.')])
            h = self.belief(c, key); part = h[h.index(self.RS.NO_SIDE_YET):]
            self.assertIn('Renters want a cooler street.', words(part[:part.index('</table>')]))
            self.assertIn('>Validity</th>', part[:part.index('</table>')])
            self.assertNotIn('Potential', h[h.index('id="interests"'):h.index(self.RS.NO_SIDE_YET)])


class WhatTwoReadersFound(OneBelief, unittest.TestCase):
    """Faults two readers of the finished change found on the pages, each checked by a second reader (December 28, 2026)."""

    def test_two_disputes_of_one_kind_are_both_on_every_page_that_lists_them(self):
        """Three published beliefs filed two factual disputes and showed the second alone."""
        said = [('Empirical', 'Whether shade cools a street at night.'), ('Empirical', 'Whether oaks outlive maples.'), ('Values', 'Whether shade is worth a view.'),
                ('Values', 'Whether quiet is worth a tax.'), ('', 'Who prunes the trees.'), ('', 'Who waters them.')]
        edges = [dict(section='dispute', **(dict(text=kind) if kind else {}), extra=f'what: {what} | move: A summer of readings') for kind, what in said]
        # a finding on each side, equally strong, so that the kind leading here is worked out and is factual
        found = [dict(key=k, kind='claim', text=t, etype='observational', erq='4', erp='100') for k, t in (('f1', 'A 2024 count found shaded streets cooler.'), ('f2', 'A 2025 count found no street cooler.'))]
        cited = [dict(section='evidence', side='agree', claim='f1'), dict(section='evidence', side='disagree', claim='f2')]
        c = self.site([*edges, *cited], [dict(key='b', kind='belief', text='The city should plant street trees.', topic='t', positivity=80), *found], topics=[dict(key='t', name='Trees', axis='more trees')])
        self.assertEqual([(d.get('kind') or '', d['what']) for d in c.specs[c.tabs['b']]['disputes']], said)
        self.assertEqual(c.stats(c.tabs['b'])['dispute'], 'Factual dispute')
        h = self.belief(c); page = [r for r in seen(h) if any(what in ' '.join(r) for _, what in said)]
        self.assertEqual([next(what for _, what in said if what in ' '.join(r)) for r in page], [what for _, what in said])
        self.assertEqual([r[0] for r in page], ['Factual dispute leading here'] * 2 + ['Values conflict'] * 2 + ['Open question'] * 2)
        topic = words(self.topic(c)); factors = words(''.join(self.RS.finish(x) for x in self.RS.render_factors(c, 'x').values()))
        for kind, what in said:
            self.assertEqual(what in topic, kind == 'Values', f'the topic page lists value conflicts: {what}')
            self.assertEqual(f'What is disputed: {what}' in factors, kind == 'Empirical', f'the factors list says what the kind leading here is about: {what}')
        # and back into the tables, each as it was typed
        back = IT.specs_to_tables(c.specs)[1]
        self.assertEqual([((e.get('text') or ''), IT.parse_extra(e['extra'])['what']) for e in back if e['section'] == 'dispute'], said)

    def test_a_box_stuffed_with_marks_is_read_at_once(self):
        """A post can hold 65,536 characters. An address with 6,000 commas after it once took five seconds to read and 60,000 many minutes."""
        import time
        for name, mark in (('commas', ','), ('question marks', '?'), ('brackets', ')'), ('dots', 'a.'), ('semicolons and dots', ';.'), ('angle brackets', '<a>'), ('comma words', ',a.b'), ('turned brackets', ']('),
                           ('stars', '*'), ('underscores', '_'), ('apostrophes', "'"), ('closings', ')!'), ('commas and DOIs', ',10.1000/1'), ('openings', '('), ('letters', 'a')):
            for start in ('https://example.org/a', 'https://example.org/a ', '10.1000/182', ''):
                typed = start + mark * (20000 // len(mark))
                for what, read in (('the address box', IT.tidy_address), ('a reading', self.RS.linked)):
                    began = time.perf_counter(); read(typed)
                    self.assertLess(time.perf_counter() - began, 4, f'{name} after {start!r}, in {what}')

    def test_each_address_of_a_source_is_a_link_of_its_own(self):
        """Five links on three pages held two or three addresses run together, and opened nothing."""
        RS = self.RS
        two = 'https://example.org/a https://example.org/b?x=1;y=2; https://web.archive.org/web/2020/https://example.org/c,'
        self.assertEqual(RS.addresses(two), ['https://example.org/a', 'https://example.org/b?x=1;y=2', 'https://web.archive.org/web/2020/https://example.org/c'])
        line = RS.provenance_line({'url': two, 'checked': '2026-12-01'})
        self.assertEqual(re.findall(r'href="([^"]+)"', line), RS.addresses(two))
        self.assertEqual(words(line), 'read the source ; read the second source ; read the third source ; checked 2026-12-01')
        self.assertEqual(words(RS.provenance_line({'url': 'https://example.org/a'})), 'read the source')
        # however it was typed: in brackets, with no https://, as a DOI, or with words beside it
        for typed, links, beside in (
                ('<https://example.org/a>', ['https://example.org/a'], ''), ('(https://example.org/a)', ['https://example.org/a'], ''), ('"https://example.org/a"', ['https://example.org/a'], ''),
                ('[the study](https://example.org/a), page 14', ['https://example.org/a'], 'the study, page 14'), ('www.example.org/a', ['https://www.example.org/a'], ''),
                ('example.org/a, https://example.org/b,https://example.org/c', ['https://example.org/a', 'https://example.org/b', 'https://example.org/c'], ''),
                ('nber.org', ['https://nber.org'], ''), ('doi:10.1000/182', ['https://doi.org/10.1000/182'], ''), ('doi.org/10.1000/182', ['https://doi.org/10.1000/182'], ''),
                ('https://en.wikipedia.org/wiki/Alien_(film)', ['https://en.wikipedia.org/wiki/Alien_(film)'], ''), ('https://example.org/Corp.', ['https://example.org/Corp.'], ''),
                ('\u201chttps://example.org/a\u201d', ['https://example.org/a'], ''), ("'https://example.org/a'", ['https://example.org/a'], ''), ('\u2018example.org/a\u2019', ['https://example.org/a'], ''),
                ('\u00abhttps://example.org/a\u00bb', ['https://example.org/a'], ''), ('`https://example.org/a`', ['https://example.org/a'], ''), ('**https://example.org/a**', ['https://example.org/a'], ''),
                ("'https://example.org/a', page 3", ['https://example.org/a'], 'page 3'), ('_https://example.org/a_', ['https://example.org/a'], ''), ('https://web.archive.org/web/*/example.org/a*', ['https://web.archive.org/web/*/example.org/a*'], ''),
                ('https://example.org/a?', ['https://example.org/a'], ''), ('https://example.org/a:', ['https://example.org/a'], ''), ('https://example.org/a...', ['https://example.org/a'], ''),
                ('https://example.org/a\u2026', ['https://example.org/a'], ''), ('\u201c10.1000/182\u201d', ['https://doi.org/10.1000/182'], ''),
                ('see \u201chttps://example.org/a\u201d and \u2018https://example.org/b\u2019', ['https://example.org/a', 'https://example.org/b'], ''),
                ("the study's page: https://example.org/a", ['https://example.org/a'], "the study's page:"), ('\u201cpage 14\u201d, https://example.org/a', ['https://example.org/a'], '\u201cpage 14\u201d'),
                ('"Trees," \'Street Notes\' (2024), https://example.org/a.', ['https://example.org/a.'], '"Trees," \'Street Notes\' (2024)'), ('(\u201chttps://example.org/a\u201d)?', ['https://example.org/a'], ''),
                ("https://en.wikipedia.org/wiki/Moore's_law", ["https://en.wikipedia.org/wiki/Moore's_law"], ''), ('https://en.wikipedia.org/wiki/Jeopardy!', ['https://en.wikipedia.org/wiki/Jeopardy!'], ''),
                ('page 14', [], 'page 14'), ('at the library', [], 'at the library'), ('report.pdf', [], 'report.pdf'), ('javascript:alert(1)', [], 'javascript:alert(1)'), ('and/or', [], 'and/or'),
                # a person, a place, an abbreviation or a file with a dot in it is no website
                ('J.D.Vance', [], 'J.D.Vance'), ('St.Louis', [], 'St.Louis'), ('U.S.Census', [], 'U.S.Census'), ('Node.js', [], 'Node.js'), ('slides.pptx', [], 'slides.pptx'), ('report.pdf#page=3', [], 'report.pdf#page=3'),
                ('Smith et.al', [], 'Smith et.al'), ('https://example.org/a, vol.II', ['https://example.org/a'], 'vol.II'), ('https://example.org/a J.Smith', ['https://example.org/a'], 'J.Smith'),
                # a comma, a bracket or an older DOI's angle brackets inside an address, and one written as the words of its own link
                ('www.time.com/time/magazine/article/0,9171,993985,00.html', ['https://www.time.com/time/magazine/article/0,9171,993985,00.html'], ''), ('www.example.org, page 4', ['https://www.example.org'], 'page 4'), ('www.example.org,see page 4', ['https://www.example.org'], 'see page 4'),
                ('https://doi.org/10.1002/(SICI)1097-0258(19980815/30)17:15/16<1661::AID-SIM968>3.0.CO;2-2', ['https://doi.org/10.1002/(SICI)1097-0258(19980815/30)17:15/16<1661::AID-SIM968>3.0.CO;2-2'], ''),
                ('10.1002/(SICI)1097-0258(19980815/30)17:15/16<1661::AID-SIM968>3.0.CO;2-2', ['https://doi.org/10.1002/(SICI)1097-0258(19980815/30)17:15/16<1661::AID-SIM968>3.0.CO;2-2'], ''),
                ('<https://doi.org/10.1000/182>', ['https://doi.org/10.1000/182'], ''), ('[https://example.org/a](https://example.org/a)', ['https://example.org/a'], ''), ('example.org/a,example.com/b', ['https://example.org/a', 'https://example.com/b'], ''),
                ("www.example.org'", ['https://www.example.org'], ''), ('bbc.co.uk', ['https://bbc.co.uk'], ''), ('home.cern', ['https://home.cern'], ''),
                # a DOI ends in no full stop, and another begins a second source; past a question mark a comma stands between two answers
                ('N Engl J Med. 2020 Dec 31;383(27):2603-2615. doi: 10.1056/NEJMoa2034577. Epub 2020 Dec 10. PMID: 33301246.', ['https://doi.org/10.1056/NEJMoa2034577'], 'N Engl J Med. 2020 Dec 31;383(27):2603-2615. Epub 2020 Dec 10. PMID: 33301246'),
                ('https://doi.org/10.1086/660696.', ['https://doi.org/10.1086/660696'], ''), ('10.1086/660696. Accessed 2026-12-01.', ['https://doi.org/10.1086/660696'], 'Accessed 2026-12-01'),
                ('https://www.nejm.org/doi/full/10.1056/NEJMoa2034577.', ['https://www.nejm.org/doi/full/10.1056/NEJMoa2034577'], ''),
                ('10.1016/j.jpubeco.2004.07.012,10.1257/aer.20160001', ['https://doi.org/10.1016/j.jpubeco.2004.07.012', 'https://doi.org/10.1257/aer.20160001'], ''), ('page 4,10.1000/182', ['https://doi.org/10.1000/182'], 'page 4'),
                ('doi:10.1000/182;doi:10.1000/183', ['https://doi.org/10.1000/182', 'https://doi.org/10.1000/183'], ''), ('https://example.org/a,example.com/b', ['https://example.org/a', 'https://example.com/b'], ''),
                ('https://trends.google.com/trends/explore?date=all&q=amazon.com,ebay.com', ['https://trends.google.com/trends/explore?date=all&q=amazon.com,ebay.com'], ''),
                ('trends.google.com/trends/explore?q=kialo.com,debatemap.app&hl=en,https://example.org/a', ['https://trends.google.com/trends/explore?q=kialo.com,debatemap.app&hl=en', 'https://example.org/a'], ''),
                ('https://example.org/a?x=1,2,https://example.org/b?y=3;www.example.org/c', ['https://example.org/a?x=1,2', 'https://example.org/b?y=3', 'https://www.example.org/c'], ''),
                # the name of a site holds no comma and ends in no full stop, and nothing is left of the word that led to an address
                ('https://www.example.org,see page 4', ['https://www.example.org'], 'see page 4'), ('https://example.org.', ['https://example.org'], ''), ('https://example.org:8080/a', ['https://example.org:8080/a'], ''),
                ('City survey, https://example.org/a, page 4', ['https://example.org/a'], 'City survey, page 4'), ('City survey (see https://example.org/a, page 4)', ['https://example.org/a'], 'City survey (page 4)'),
                ('See https://example.org/a, page 4', ['https://example.org/a'], 'page 4'), ('John.Smith@example.org', [], 'John.Smith@example.org'),
                # a page or a table named straight after a comma is where to look, and other words there are the address's own
                ('https://example.org/a,page 4', ['https://example.org/a'], 'page 4'), ('https://example.org/a,page/4', ['https://example.org/a,page/4'], ''), ('https://example.org/a,tables-2024', ['https://example.org/a,tables-2024'], ''), ('https://example.org/a?x=1,pp. 4-6', ['https://example.org/a?x=1'], 'pp. 4-6'), ('10.1000/182,table 2', ['https://doi.org/10.1000/182'], 'table 2'),
                ('https://example.org/a,b/section.4', ['https://example.org/a,b/section.4'], ''), ('https://example.org/a,12', ['https://example.org/a,12'], ''),
                ('**https://example.org/a**.', ['https://example.org/a'], ''), ('(**https://example.org/a**).', ['https://example.org/a'], '')):
            with self.subTest(typed):
                self.assertEqual(IT.web_addresses(typed), (links, beside)); kept = IT.tidy_address(typed)
                self.assertEqual((IT.tidy_address(kept), IT.web_addresses(kept)[0]), (kept, links), 'what the tables keep reads as something else')
                line = RS.provenance_line({'url': typed})
                self.assertEqual([htmlmod.unescape(u) for u in re.findall(r'href="([^"]+)"', line)], links); self.assertIn(beside.lower(), words(line).lower())
        for nothing in ('none', 'N/A', 'unknown', 'Not online.', 'no address', '-', ''): self.assertEqual(RS.provenance_line({'url': nothing}), '', nothing)
        # and no address typed in the tables is one a browser cannot open
        n = 0
        for e in IT.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'content'))[1]:
            typed = IT.parse_extra(e.get('extra')).get('url')
            for u in RS.addresses(typed):
                n += 1
                self.assertRegex(u, r'^https?://[^/\s"<>]+\.[^\s"<>]+$')
        self.assertGreater(n, 1000)

    def test_a_comment_on_a_topics_criterion_is_neither_kept_nor_read(self):
        """Five criteria carried a sentence no page showed: commentary, which no page carries. It goes in no table."""
        self.assertEqual(IT.RETIRED_DETAILS, {'criteria': ('why',), 'topic_media': ('escalation',)})
        d = tempfile.mkdtemp(prefix='filled-one-'); self.made.append(d)
        IT.write_csv([dict(key='b', kind='belief', text='The city should plant street trees.', topic='t')],
                     [dict(page='t', section='criteria', text='Canopy', extra='reading: 14% | why: It is what shade is | validity: High'), dict(page='b', section='value', extra='value: Health | why: Opponents weigh cost first.')],
                     d, topics=[dict(key='t', name='Trees', axis='')])
        with open(os.path.join(d, 'edges.csv'), encoding='utf-8', newline='') as fh: raw = fh.read()
        self.assertIn('reading: 14% | validity: High', raw); self.assertNotIn('It is what shade is', raw)
        self.assertIn('why: Opponents weigh cost first.', raw, 'the reason a value is ranked, which the page shows, went with it')
        with open(os.path.join(d, 'edges.csv'), 'w', encoding='utf-8', newline='') as fh: fh.write(raw.replace('reading: 14% |', 'reading: 14% | why: Typed by hand |'))
        self.assertEqual([IT.parse_extra(e['extra']) for e in IT.read_csv(d)[1] if e['section'] == 'criteria'], [{'reading': '14%', 'validity': 'High'}])

    def test_a_list_by_title_promises_a_ranking_only_where_there_is_one(self):
        """The lists of songs, poems, images, videos and websites said the ten highest came first under each yardstick, and
        ranked nothing, because their works read the same."""
        RS = self.RS
        works = [dict(key='s1', kind='media', text='A Song of Shade', type='Song'), dict(key='k1', kind='media', text='A Book of Shade', type='Book'), dict(key='k2', kind='media', text='A Book of Sun', type='Book'),
                 dict(key='f', kind='claim', text='A 2024 count found shaded streets cooler.', etype='observational', erq='4', erp='100'), dict(key='b1', kind='belief', text='A shaded street is cooler.', topic='t')]
        n = 0
        for apart in (False, True):
            c = self.site([dict(section='media', side='agree', claim='s1'), dict(section='media', side='agree', claim='k1'), dict(page='b1', section='media', side='agree', claim='k2'),
                           *([dict(page='b1', section='evidence', side='agree', claim='f')] if apart else [])], works)
            files = {f: words(RS.finish(h)) for f, h in RS.render_media_index(c, 'x').items()}
            for f, said in files.items():
                if f == 'media.html': continue
                self.assertEqual('ranks them by each yardstick that tells them apart' in said, apart and 'book' in f, f'{f}, {"apart" if apart else "alike"}'); n += 1

    def test_what_a_page_needs_is_said_to_go_where_the_page_has_a_place(self):
        """2,074 claim pages sent a finding to an Evidence Ledger they do not have, and 138 belief pages to one they do not show."""
        RS = self.RS; r = dict(key='r', kind='claim', text='Shade cools a street.', parent='b'); f = dict(key='f', kind='claim', text='A 2024 count found shaded streets cooler.', etype='observational')
        r2 = dict(key='r2', kind='claim', text='Trees raise home prices.', parent='b'); sub_ = dict(key='s', kind='claim', text='Leaves block the sun.', parent='r')
        reasons = [dict(section='argument', side='agree', claim='r'), dict(section='argument', side='agree', claim='r2')]
        for name, extra, key, place in (('nothing cited', [], 'b', RS.ADD_PARTS), ('one cited here', [dict(section='evidence', side='agree', claim='f')], 'b', 'Evidence Ledger'),
                                        ('one cited under a reason', [dict(page='r2', section='evidence', side='agree', claim='f')], 'b', 'Evidence Ledger'),
                                        ('a claim page', [dict(page='r', section='argument', side='agree', claim='s')], 'r', RS.VERIFIED_ASKS)):
            h = self.belief(self.site([*reasons, *extra], [r, r2, f, sub_]), key)
            part = h[h.index('What this page needs right now'):]; part = part[:part.index('</section>')]
            self.assertIn(words(place), words(part), name)
            heads = {words(x) for x in re.findall(r'<h[1-6]\b[^>]*>(.*?)</h[1-6]>', h, re.S)}
            self.assertTrue(any(x.startswith(words(place)) for x in heads), f'{name}: {place} is no heading of the page')

    def test_what_would_move_a_page_most_never_reads_the_same_both_ways(self):
        """1,572 pages named a claim as what would move them most and gave one number for both ways it could come out."""
        lines = {}
        r, s, f = (dict(key='r', kind='claim', text='Shade cools a street.', parent='b'), dict(key='s', kind='claim', text='Leaves block the sun.', parent='r', etype='statistics', erq='4', erp='90'),
                   dict(key='f', kind='claim', text='A 2024 count found shaded streets cooler.', etype='observational', erq='4', erp='100'))
        for name, edges in (('bare', [dict(section='argument', side='agree', claim='r')]), ('cited', [dict(section='argument', side='agree', claim='r'), dict(page='r', section='argument', side='agree', claim='s')]),
                            ('found', [dict(section='evidence', side='agree', claim='f')])):
            said = words(self.belief(self.site(edges, [r, s, f])))
            m = re.search(r'What would move this most (Settling .*?: (?:by up to [\d.]+, once the work behind it is done|([\d.]+) if false, ([\d.]+) if true))', said)
            self.assertTrue(m, f'{name}: {said[:300]}'); lines[name] = m.group(1)
            if m.group(2): self.assertNotEqual(m.group(2), m.group(3), m.group(1))
        self.assertRegex(lines['bare'], r'by up to 0\.\d\d, once the work behind it is done$')
        self.assertTrue(any(' if false, ' in x for x in lines.values()), lines)

    def test_costs_nobody_priced_go_by_their_likelihood_after_those_with_an_estimate(self):
        """Twenty sides of seventeen pages listed what nobody had priced in the order it was filed, beside the one number each line shows."""
        pages = [dict(key='g1', kind='claim', text='Bills would fall.'), dict(key='g2', kind='claim', text='More people would walk.', etype='statistics', erq='4', erp='100'), dict(key='g3', kind='claim', text='Homes would sell for more.')]
        c = self.site([dict(section='cba', side='agree', claim='g1'), dict(section='cba', side='agree', claim='g2'), dict(section='cba', side='agree', claim='g3', category='dollars', magnitude=1)], pages)
        h = self.belief(c); part = h[h.index('Potential Benefits'):]
        self.assertGreater(c.truth(c.tabs['g2']), 0.6)
        self.assertEqual([words(x) for x in re.findall(r'<a href="g\d\.html"[^>]*>([^<]+)</a>', part[:part.index('</table>')])], ['Homes would sell for more.', 'More people would walk.', 'Bills would fall.'])

    def test_the_lists_say_nothing_of_what_no_line_on_them_has(self):
        """The conflict list read "0 and 0" for 82 beliefs with no interest filed, and the investing list explained a column it did not draw."""
        RS = self.RS
        i, j, k = (dict(key=x, kind='interest', text=f'{who} want shade.') for x, who in (('i', 'Renters'), ('j', 'Owners'), ('k', 'Walkers')))
        two = dict(key='b2', kind='belief', text='The city should pave fewer lots.', topic='t'); m = dict(key='m', kind='claim', text='Plant where the city already waters.')
        c = self.site([dict(section='interest', side='agree', claim='i'), dict(section='interest', side='agree', claim='k'), dict(page='b2', section='dispute', text='Values', extra='what: Whether shade is worth a view.'),
                       dict(page='b2', section='compromise', claim='m'), dict(section='shared_interest', claim='j')], [i, j, k, two, m])
        said = lambda page: words(''.join(RS.finish(x) for x in page.values()))
        resolve = [r for x in RS.render_resolve(c, 'x').values() for r in seen(RS.finish(x)) if r and r[0].isdigit()]
        self.assertEqual({r[1].split('.')[0]: r[2] for r in resolve}, {'The city should plant street trees': '2 and 0', 'The city should pave fewer lots': ''})
        gain = [r for x in RS.render_gain(c, 'x').values() for r in seen(RS.finish(x)) if r and r[0].isdigit()]
        self.assertTrue(gain); self.assertNotIn('0', [w for r in gain for w in r[1:]])
        self.assertNotIn('Worth today', said(RS.render_invest(c, 'x')))

    def test_a_caption_names_a_strength_only_over_a_finding(self):
        """2,416 claim pages explained a Strength that no line on them showed."""
        r, f, s = dict(key='r', kind='claim', text='Shade cools a street.', parent='b'), dict(key='f', kind='claim', text='A 2024 count found shaded streets cooler.', etype='observational'), dict(key='s', kind='claim', text='Leaves block the sun.', parent='r')
        for cited in (False, True):
            c = self.site([dict(section='argument', side='agree', claim='r'), dict(page='r', section='argument', side='agree', claim='s'), *([dict(page='r', section='evidence', side='agree', claim='f')] if cited else [])], [r, f, s])
            h = self.belief(c, 'r'); part = h[h.index('id="true"') if 'id="true"' in h else h.index('Is it true?'):]
            self.assertEqual('x Strength' in words(part[:part.index('</section>')]), cited)

    def test_a_scale_is_named_only_where_the_page_has_it(self):
        """A topic page's captions pointed at Continuum 3, at a scale above and at a typed position that were not on it."""
        tree = dict(key='t', name='Trees', axis='more trees'); child = dict(key='oak', name='Oaks', parent='t', axis='')
        def page(*edges, placed=None, topics=(tree,)):
            c = self.site([dict(page='t', **e) for e in edges], [dict(key='u', kind='belief', text='A river needs a name.', topic='t2')], [*topics, dict(key='t2', name='Rivers', axis='')])
            if placed is None: c.specs[c.tabs['b']]['topic'] = None
            else: c.specs[c.tabs['b']]['positivity'] = placed
            return self.topic(c)
        stack = dict(section='stack', category='support', extra='worldview: Streets are for people'); level = dict(section='engagement', side='agree', category='1', text='Waters a tree.')
        rung = dict(section='rung', side='agree', category='general', text='Cities should be livable.')
        for edges, has in (((stack,), False), ((level,), False), ((stack, level), False), ((stack, rung), True), ((level, rung), True)):
            h = page(*edges)
            self.assertEqual('id="specificity"' in h, has)
            if not has: self.assertNotIn('Continuum 3', h)
        self.assertNotRegex(words(page(level)), r'(?i)the (?:three )?(?:scales?|continuums?) above')
        self.assertNotRegex(words(page(dict(section='common', category='shared', text='Cooler streets'), topics=(tree, child))), 'Continuum 3')

    def test_an_entry_somebody_typed_oddly_still_shows(self):
        """Six kinds of entry no published page has yet, each filed alone, left a heading with nothing under it or were not shown."""
        tree = dict(key='t', name='Trees', axis='more trees')
        h = self.belief(self.site([dict(section='interest', side='agree', text='Renters want a cooler street.'), dict(section='interest', side='agree', claim='i')], [dict(key='i', kind='interest', text='Owners want a dry basement.')]))
        part = words(h[h.index('id="interests"'):])
        self.assertLess(part.index('Owners want a dry basement.'), part.index('Renters want a cooler street.'), 'an interest in words alone goes after those with a page')
        h = words(self.belief(self.site([dict(section='motive', side='agree', extra='advertised: Cooler streets | evidence: Listings that show the trees')])))
        self.assertIn('Listings that show the trees', h)
        h = words(self.belief(self.site([dict(section='compromise', extra='premise: Wide streets have room')])))
        self.assertIn('Wide streets have room', h)
        for band in ('oppose', 'skeptical', 'mixed', 'supportive', 'support'):
            h = words(self.topic(self.site([dict(page='t', section='stack', category=band, extra=f'action: Act on {band}')], topics=[tree])))
            self.assertIn(f'Act on {band}', h)
        d = tempfile.mkdtemp(prefix='filled-one-'); self.made.append(d)
        IT.write_csv([dict(key='b', kind='belief', text='Trees.', topic='t')], [dict(page='b', section='argument', side='agree', text='Shade.', source='   ')], d, topics=[dict(key='t', name='Trees', axis=' ')])
        self.assertNotIn('source', {k for e in IT.read_csv(d)[1] for k, v in e.items() if v}); self.assertFalse((IT.read_topics(d)[0].get('axis') or '').strip())

    def test_a_cell_of_a_scale_with_no_side_stops_the_build_and_says_which(self):
        for section in IT.TOPIC_SIDED:
            with self.assertRaisesRegex(ValueError, rf"edges, line 3: the {section} cell on topic 't' has no side"):
                self.site([dict(section='argument', side='agree', text='Shade.'), dict(page='t', section=section, category='general', text='Cities should be livable.')])

    def test_the_people_an_interest_belongs_to_are_named_in_full(self):
        """Lists named groups by half a phrase: "Moviegoers who", "Some employers who say they"."""
        for text, who in (('People in need want food.', 'People in need'), ('Farmers do not want tariffs.', 'Farmers'), ('Workers who say they want raises want bargaining.', 'Workers who say they want raises'),
                          ('Some employers who say they need workers to fill a talent shortage actually want lower wages.', 'Some employers who say they need workers to fill a talent shortage'),
                          ('Renters want a cooler street.', 'Renters'), ('Moviegoers who want new stories want fewer sequels.', 'Moviegoers who want new stories'), ('Families whose children need a visa want a faster office.', 'Families whose children need a visa')):
            c = self.site([], [dict(key='i', kind='interest', text=text)])
            self.assertEqual(self.RS.group_of(c, c.tabs['i']), who)


class WhatAThirdReadFound(OneBelief, unittest.TestCase):
    """Two more readers of the change (December 2026), one of the code and one of the built pages, found sentences that were not true
    of the page they stood on, and details that were typed and shown nowhere. One test for each, on the smallest site it shows on."""

    def part(self, h, anchor):
        i = h.index(f'id="{anchor}"'); return h[i:h.index('</section>', i)]

    def test_the_lines_under_the_findings_are_about_the_findings_the_reader_sees(self):
        """88 pages with no finding of their own gave the ones filed under their reasons a weight of 0 and 0, and said each was classified."""
        reason, own = dict(key='r', kind='claim', text='Shade cools a street.', parent='b'), dict(key='f', kind='claim', text='A 2023 survey found cooler blocks.', parent='r', etype='statistics', erq=2, erp=90)
        filed = dict(section='evidence', side='agree', claim='f')
        under = [dict(section='argument', side='agree', claim='r'), dict(filed, page='r')]
        ledger = lambda edges, pages: words(self.part(self.belief(self.site(edges, pages)), 'evidence'))
        there = 'Each finding here is filed under a reason and counts on that reason’s page.'
        said = ledger(under, [reason, own]); self.assertIn('A 2023 survey found cooler blocks.', said); self.assertIn(there, said)
        self.assertNotRegex(said, 'weigh |Verification Score|source type')
        two = dict(own, key='g', text='The city counted fewer hot days.', etype='')
        both = ledger([*under, dict(filed, claim='g')], [reason, own, two])
        self.assertRegex(both, r'Findings filed on this belief weigh \d\.\d\d for and 0\.00 against; one filed under a reason counts on that reason’s page')
        self.assertIn('The finding filed on this belief has no source type named yet', both); self.assertNotIn(there, both)
        alone = ledger([filed], [dict(own, parent='b')])
        self.assertIn('The finding here has a source type and a replication count.', alone); self.assertNotIn('under a reason', alone)
        # and in words that fit how many there are
        found = lambda *typed: ledger([dict(filed, claim=f'f{i}') for i in range(len(typed))], [dict(key=f'f{i}', kind='claim', parent='b', text=f'Survey number {i} counted {i + 3} blocks.', **t) for i, t in enumerate(typed)])
        known, bare = dict(etype='statistics', erq=2, erp=90), dict(etype='', erq='')
        for typed, line in (((bare,), 'The finding here has no source type named yet and no replication count recorded, so it counts as one study.'),
                            ((known, bare, dict(known, erq='')), '1 of the 3 findings here has no source type named yet; 2 of the 3 findings here have no replication count recorded, so each counts as one study.'),
                            ((known, dict(known, erq='')), '1 of the 2 findings here has no replication count recorded, so it counts as one study.'),
                            ((known, known), 'Every finding here has a source type and a replication count.')):
            with self.subTest(line): self.assertIn(f'read by no score ( how ). {line}', found(*typed))

    def test_the_caption_on_components_is_there_where_a_component_is_listed(self):
        said, claim = 'weakest load-bearing component', dict(key='x', kind='claim', text='Trees survive on streets.')
        for section, side, there in (('component', '', True), ('assumption', 'agree', False)):
            part = self.belief(self.site([dict(section=section, side=side, claim='x')], [claim])); self.assertEqual((said in part, 'Trees survive on streets.' in part), (there, True), section)

    def test_a_logical_form_typed_alone_is_on_the_page(self):
        c = self.site([], [dict(key='b', kind='belief', text='The city should plant street trees.', topic='t', form='(Shade cools) AND (cool is wanted)')])
        self.assertIn('Logical form (Shade cools) AND (cool is wanted)', words(self.belief(c)))

    def test_a_belief_placed_on_a_topic_stands_where_it_was_placed_with_what_was_typed(self):
        """An entry that placed a belief lost its source and its sender where the belief had a position of its own, and a belief an entry
        had placed was still said to be placed nowhere."""
        axis, entry = [dict(key='t', name='Trees', axis='more trees')], dict(page='t', section='direction', claim='b2', category='+50', source='Council minutes, 2024',
                                                                            extra='argument: Shade is a service. | url: https://example.org/m | added_by: ann | added: 2026-12-01')
        strong = dict(page='t', section='strength', side='agree', claim='b2', category='Strong')
        lines = lambda c: [r for r in cells(self.topic(c), 'td') if any('pave less' in w for w, _ in r)]
        for typed in ('', 40):
            with self.subTest(position=typed):
                c = self.site([entry, strong], [dict(key='b2', kind='belief', text='The city should pave less.', topic='t', positivity=typed)], axis); h = self.topic(c)
                (where, claim, why, *_), *rest = [[w for w, _ in r] for r in lines(c)]
                self.assertEqual((where, why), ('+50% (Supportive)', 'Shade is a service.')); self.assertTrue(claim.startswith('The city should pave less.')); self.assertRegex(claim, 'Council minutes, 2024 read the source ; added by @ann on 2026-12-01$')
                self.assertIn('href="https://example.org/m"', h)
                self.assertEqual([r[0].split(' (')[0] for r in rest], ['Strong', 'Most General'], 'it is listed anywhere else but at its strength and among the general ones')
                self.assertIn('No position typed yet, so in neither column: The city should plant street trees. draft .', words(h)); self.assertIn('Not labelled yet', words(h), 'the belief nobody has placed is said to be placed')
        self.assertIn('No position typed yet, so in neither column: The city should plant street trees.', words(self.topic(self.site([strong], [
            dict(key='b2', kind='belief', text='The city should pave less.', topic='t', positivity=40), dict(key='b', kind='belief', text='The city should plant street trees.', topic='t', strength='Strong')], axis))))

    def test_a_yardstick_is_said_to_be_read_where_somebody_has_read_it(self):
        """One proposed with no reading was called read for one work, and given a list with nothing beside the work."""
        works = [dict(key=k, kind='media', text=t, type='Book') for k, t in (('w', 'A Book of Streets'), ('v', 'Another Book'))]
        cites = [dict(section='media', side='agree', claim=k) for k in 'wv']; proposed = lambda at, **more: dict(page=at, section='criterion', text='Copies sold', extra=IT.fmt_extra(dict(method='Publisher count', **more)))
        for edges, n in (([proposed('w')], 0), ([proposed('w', latest='4000'), proposed('v')], 1), ([proposed('w', latest='4000'), proposed('v', latest='90')], 2)):
            with self.subTest(read=n):
                c = self.site([*cites, *edges], works); files = self.RS.render_media_index(c, 'x'); home = words(self.RS.finish(files['media.html']))
                line = next(r for r in cells(self.RS.finish(files['media.html']), 'td') if r and r[0][0].startswith('Copies sold'))
                self.assertEqual([w for w, _ in line][1:], [f'{n} read' if n else '']); self.assertEqual(f'So far: read for {n} work{"" if n == 1 else "s"}.' in home, bool(n))
                after = words(self.RS.finish(files['media.html']).split('What best can mean')[1].split('</section>', 1)[1])
                self.assertEqual(['Copies sold' in after, '4000' in after, ' 90 ' in after], [n > 0, n > 0, n > 1])

    def test_the_source_of_a_dispute_is_on_its_page_and_in_the_tables(self):
        c = self.site([dict(section='dispute', text='Empirical', source='City forester, 2024', extra='what: How many trees live | move: A count')])
        self.assertIn('City forester, 2024', words(self.belief(c)))
        back = [e for e in IT.specs_to_tables(c.specs)[1] if e['section'] == 'dispute']; self.assertEqual([(e['source'], IT.parse_extra(e['extra'])) for e in back], [('City forester, 2024', {'what': 'How many trees live', 'move': 'A count'})])

    def test_a_contributors_page_holds_the_words_of_whatever_they_added(self):
        """Values, definitions and disputes keep their words in another cell, and their lines named the page and no more."""
        pages, edges, topics, groups = everything(); d = tempfile.mkdtemp(prefix='filled-one-'); self.made.append(d)
        for e in edges:
            if e['page'] == 'g': e['extra'] = ' | '.join(filter(None, (e.get('extra'), 'added_by: reader-g | added: 2026-12-02')))
        IT.write_csv(pages, edges, d, topics=topics, groups=groups); c = self.RS.Corpus(d, 'x'); c.prov = {'rev': None, 'date': None, 'dirty': False}
        self.RS.load_people(c, d); text, n = {p['key']: p.get('standalone') or p.get('text') for p in pages}, 0
        for login, added in c.added.items():
            rows = [words(r) for r in self.RS.user_lists(c, login)[1]['rows']]; self.assertEqual(len(rows), len(added))
            for e, _ in added:
                want = (text.get(e.get('claim')) or (e.get('text') if e['section'] != 'dispute' else '') or next(iter(v for k, v in IT.parse_extra(e['extra']).items() if k in ('value', 'term', 'what', 'advertised', 'direction', 'worldview')), ''))
                self.assertTrue(want, e); self.assertTrue(any(want in r for r in rows), (e, rows)); n += 1
            self.assertEqual([r for r in rows if re.search(r'\bGroup (?:need|story|record|split|premise|conclusion)\b', r)], [])
        self.assertGreater(n, 120)

    def test_an_importance_page_names_the_largest_effective_over_a_table_that_shows_one(self):
        base = [dict(section='argument', side='agree', claim='r', imp='m')]; pages = [dict(key='r', kind='claim', text='Shade cools a street.', parent='b'), dict(key='m', kind='importance', x='r', y='b', parent='b'),
                                                                                  dict(key='i', kind='interest', text='Renters want a cooler street.', parent='b')]
        why, stake = dict(page='m', section='argument', side='agree', text='Heat kills.'), dict(page='m', section='interest_listing', claim='i')
        for extra, there in (([why], False), ([why, stake], True)):
            c = self.site([*base, *extra], pages); h = self.RS.finish(self.RS.render_special(c, c.tabs['m'])); h = words(h[:h.index('id="contribute"')])
            self.assertEqual(('largest Effective' in h, 'Heat kills.' in h, (self.RS.MATTERS_COUNT if 'importance' in TALLY.FROM_THE_DAY else 'No score reads these yet') in h), (there, True, True))

    def test_an_interest_at_stake_filed_in_words_is_on_the_page(self):
        pages = [dict(key='r', kind='claim', text='Shade cools a street.', parent='b'), dict(key='m', kind='importance', x='r', y='b', parent='b'), dict(key='i', kind='interest', text='Renters want a cooler street.', parent='b')]
        words_only = dict(page='m', section='interest_listing', text='Grocers want shade on the walk.', source='Market survey, 2024', extra='added_by: ann | added: 2026-12-01')
        for more in ([], [dict(page='m', section='interest_listing', claim='i')]):
            c = self.site([dict(section='argument', side='agree', claim='r', imp='m'), words_only, *more], pages); h = self.RS.finish(self.RS.render_special(c, c.tabs['m']))
            rows = [[w for w, _ in r] for r in cells(h[:h.index('id="contribute"')], 'td')]; at = next(i for i, r in enumerate(rows) if any('Grocers want shade' in w for w in r))
            self.assertIn('Grocers want shade on the walk. Market survey, 2024 Added by @ann on 2026-12-01', ' '.join(rows[at])); self.assertEqual(any('Renters want' in w for r in rows[:at] for w in r), bool(more), 'it stands above one that has figures')

    def test_who_gains_is_read_from_a_belief_only_where_one_lists_somebody(self):
        work, cite = [dict(key='w', kind='media', text='A Book of Streets', type='Book'), dict(key='i', kind='interest', text='Grocers want shade on the walk.'), dict(key='j', kind='interest', text='Renters want a cooler street.')], dict(section='media', side='agree', claim='w')
        here, there = dict(page='w', section='interest', side='agree', claim='i'), dict(section='interest', side='agree', claim='j')
        for extra, read in (([here], False), ([there], True), ([here, there], True)):
            c = self.site([cite, *extra], work); h = words(self.RS.finish(self.RS.render_media(c, c.tabs['w'])))
            self.assertEqual((read, True), ('Read from each belief’s own page' in h or "Read from each belief's own page" in h, 'Listing them is not an accusation.' in h))

    def test_a_belief_with_one_entry_is_on_the_lists_of_conflicts_its_columns_speak_of(self):
        """One motive put a belief on the list of factors with nothing beside its name, and the list of conflicts said nothing had been started."""
        for section, side, more, factors in (('motive', 'agree', dict(extra='actual: Votes'), False), ('interest', 'agree', {}, False), ('obstacle', 'agree', {}, True), ('bias', 'disagree', {}, True),
                                             ('alternative', 'agree', {}, False), ('compromise', '', {}, False), ('criterion', '', {}, True), ('value', '', dict(extra='value: Health'), False), ('dispute', '', dict(text='Empirical', extra='what: How many live'), True)):
            with self.subTest(section, side=side):
                paged = {} if section in ('dispute', 'value') else {'claim': 'e'}
                c = self.site([dict(dict(section=section, side=side, **paged), **more)], [dict(key='e', kind='interest' if section == 'interest' else 'claim', text='Grocers want shade on the walk.')])
                h = words(''.join(self.RS.finish(x) for x in self.RS.render_resolve(c, 'x').values())); f = words(''.join(self.RS.finish(x) for x in self.RS.render_factors(c, 'x').values()))
                self.assertNotRegex(h, 'No belief has been read|no part is started yet'); self.assertIn('Every belief with a part started', h)
                self.assertEqual('with none of these filled in yet' in f, not factors); self.assertEqual('What is disputed: How many live' in f, section == 'dispute')

    def test_an_outline_files_the_category_of_a_yardstick_the_best_works_page_reads(self):
        for typed, read in (('entertaining', True), ('Most entertaining', True), ('funniest', False)):
            with self.subTest(typed):
                c = self.site([dict(page='w', section='criterion', text='Copies sold in a year.', category=typed)], [dict(key='w', kind='media', text='A book about shade.', type='Book')])
                self.assertEqual('entertaining' in self.RS.work_criteria(c), read); self.assertEqual(IT.no_place('media', 'criterion', 'category', category=typed) == '', read)

    def test_entries_in_one_cell_are_apart_and_open_no_blank_line(self):
        S = self.RS.stacked; said = '<div class="src">City, 2024</div>'
        self.assertEqual(S(['a', 'b' + said, 'c', '']), 'a<br>b' + said + 'c'); self.assertEqual(S([]), '')
        axis = [dict(key='t', name='Trees', axis='more trees')]; entry = lambda s, n, **more: dict(page='t', section=s, text=f'Entry {n} of {s}.', source=f'Paper {n} of {s}', **more)
        edges = [entry(s, n, **more) for s, more in (('strength', dict(side='agree', category='Strong')), ('rung', dict(side='agree', category='general')), ('engagement', dict(side='agree', category='2')), ('stack', dict(category='support')),
                                                     ('common', dict(category='shared')), ('common', dict(category='compromise')), ('related', dict(category='sibling')), ('topic_values', dict(side='agree', extra='advertised: Health'))) for n in (1, 2)]
        h = self.topic(self.site(edges, (), axis)); said = words(h)
        for e in edges: self.assertIn(e['source'], said)
        self.assertNotRegex(h, r'</div>\s*<br', 'an entry that ends in a line of its own is followed by a blank one')

    def test_a_group_page_says_what_its_interests_and_its_ties_each_take(self):
        """Every group page said an interest page takes findings, which it refuses, and eight named a half of the conclusions they do not
        have. The line under a heading is the same on every group page, so it has to be true of a page with one half as well."""
        pages, edges, topics, groups = everything()
        halves = {'accepts': 'More of the group accepts than rejects', 'rejects': 'More of the group rejects than accepts'}
        for keep in (('accepts', 'rejects'), ('accepts',), ('rejects',)):
            d = tempfile.mkdtemp(prefix='filled-one-'); self.made.append(d)
            IT.write_csv(pages, [e for e in edges if e['section'] != 'group_conclusion' or e['side'] in keep], d, topics=topics, groups=groups)
            c = self.RS.Corpus(d, 'x'); c.prov = {'rev': None, 'date': None, 'dirty': False}; h = words(self.RS.finish(self.RS.render_group(c, 'g', 'x')))
            part = h[h.index('Conclusions Others Do Not Share'):]; self.assertIn('Conclusions where this group leans one way and the comparison group the other.', part)
            for side, head in halves.items(): self.assertEqual(head in part, side in keep, f'{head}: {keep}')
            self.assertNotRegex(part.replace(halves['accepts'], '').replace(halves['rejects'], ''), 'accepts than rejects|rejects than accepts', 'a line speaks of a half the page may not have')
            foot = h[h.rindex('motivates this group'):]; self.assertIn('the page of the claim that ties it to them, which takes reasons and findings', foot)
            self.assertEqual((IT.holds('interest', 'evidence'), IT.holds('claim', 'evidence')), (False, True), 'the page says which of the two takes findings')
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ise_tables.py'), encoding='utf-8') as fh: self.assertNotIn("a group's needs", fh.read())

    def test_every_detail_an_outline_can_give_is_on_the_page_or_the_reply_says_where_it_goes(self):
        """A reader of the outline form (December 2026) gave an entry every detail it takes, on every kind of page, and found a dozen that
        were answered Filed and shown nowhere. So this does the same: each is on the page, or the sender is told."""
        import itertools, random, intake as IN, outline_names as N, outline_read as OR, outline_file as OF
        pages, edges, topics, groups = everything(); src = tempfile.mkdtemp(prefix='filled-one-'); self.made.append(src)
        IT.write_csv(pages, edges, src, topics=topics, groups=groups); tables, m, base = IN.Tables(src), IN.Matcher(src), len(edges)
        fields = {}
        for f in N.FIELDS.values(): fields.setdefault((f.store, f.col, f.sections if f.store != 'page' else f.kinds), f)
        made = [a + b + c for c in ('', 'o', 'a', 'i', 'u', 'e', 'y') for a in ('amb', 'birch', 'ced', 'delt', 'emb', 'fjord', 'gust', 'haz', 'iv', 'joll', 'kiosk', 'lem', 'mapl', 'nyl', 'oc', 'pearl', 'quilt', 'rav', 'sabl', 'tulip', 'umbr', 'velv', 'waln', 'xen', 'yod', 'zebr')
                for b in ('ade', 'ick', 'oon', 'ump', 'ist', 'erd', 'olt', 'ask', 'und', 'eek', 'ark', 'ink', 'ope', 'urn', 'ail', 'orb', 'est', 'ing', 'ull', 'ate', 'old', 'arp', 'emp', 'irk', 'ost', 'ute', 'aze', 'eld', 'ish', 'oak', 'usk', 'alm', 'eft', 'imp')]
        random.Random(5).shuffle(made); word = iter(made); refs = itertools.cycle([p['key'] for p in pages if p['kind'] == 'claim'])
        at = dict(belief='b3', claim='x1', linkage='l2', interest='i3', importance='m1', uniqueness='q1', equivalence='v1', driver='d1', media='w2', topic='t', subject='t3')
        self.assertEqual(set(at), set(IT.HOLDS))
        # what these cells can hold; every other takes any words
        typed = dict(blind='double', magnitude='731', category='reams of paper', mag_low='612', mag_high='843', who='[i1]', lb='Y', srank='3', orank='5', checked='2026-11-02')
        skipped = {'tag', 'added_by', 'added'}
        filed, faults = [], []
        for kind, key in at.items():
            topic = kind in ('topic', 'subject')
            for section in IT.HOLDS[kind]:
                for side, category, paged in itertools.product(N.sides(section, topic), (IN.CATEGORIES.get(section, ('',)) + (() if section != 'rung' else ('general', 'C', 'D.1'))) if topic else ('',), (True, False)):
                    if section == 'rung' and not category or section == 'topic_media' and not paged or section in ('topic_values', 'stack') and paged or not topic and not paged and section not in N.HOLDS_PAGES: continue
                    body = f'[{"w1" if section == "topic_media" else "t2" if section == "related" else next(refs)}]' if topic and paged else f'{next(word).capitalize()} {next(word)} {next(word)} {next(word)}.'
                    given, had = [], set()
                    for f in fields.values():
                        if f.store not in ('edge', 'extra') or f.use != 'set' or f.col in skipped or (f.store, f.col) in had or not N.fits_field(f, section=section): continue
                        # a topic cell's category is where it stands, and only a line with a page can have words beside the page's
                        if f.col == 'category' and topic or f.col == 'text' and (not paged or section in N.WORDS_ONLY): continue
                        had.add((f.store, f.col)); given.append((f, f'https://example.org/{next(word)}' if f.col == 'url' else typed.get(f.col) or f'{next(word)} {next(word)}'))
                    text = f'Page: [{key}]\n\n{N.in_label(section, side, category)}: {body}\n' + ''.join(f'    {f.name}: {v}\n' for f, v in given) + ('' if topic or paged else '    Own page: no\n')
                    n = len(tables.edges); post = OF.file(OR.read(text, None), tables, m, login='ann', date='2026-11-03', issue=len(filed))
                    if len(tables.edges) == n and not post.corrections: faults.append((kind, section, side, category, [s.text for s in post.stops])); continue
                    if len(tables.edges) > n: filed.append((kind, key, section, body, given, ' '.join(str(x) for v in post.notes.values() for x in v)))
        self.assertEqual(faults, []); self.assertGreater(len(filed), 300)
        out = tempfile.mkdtemp(prefix='filled-one-'); self.made.append(out); IT.write_csv(tables.pages, tables.edges, out, topics=topics, groups=groups)
        c = self.RS.Corpus(out, 'x'); c.prov = {'rev': None, 'date': None, 'dirty': False}; c.drafts = getattr(c, 'drafts', set())
        plain = lambda s: re.sub(r'[^a-z0-9%$]+', ' ', htmlmod.unescape(s).lower()).strip(); read, lost, told, n = {}, [], 0, 0
        for kind, key, section, body, given, notes in filed:
            if key not in read:
                pid = c.tabs.get(key); h = self.RS.finish(self.RS.render_topic(c, key, 'x') if pid is None else self.RS.render_belief(c, pid) if kind in ('belief', 'claim') else self.RS.render_media(c, pid) if kind == 'media' else self.RS.render_special(c, pid))
                read[key] = (f' {plain(re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", " ", h, flags=re.S)))} ', {htmlmod.unescape(x) for x in re.findall(r'href="([^"]+)"', h)})
            shown, links = read[key]
            if not body.startswith('[') and f' {plain(body)} ' not in shown: lost.append((kind, section, 'its words'))
            for f, v in given:
                n += 1
                if v in links if f.col == 'url' else f.col == 'who' or f' {plain(v)} ' in shown: continue
                if f'{f.name} is n' in notes: told += 1
                else: lost.append((kind, section, f.name))
        self.assertEqual(lost, []); self.assertGreater(n, 1200); self.assertGreater(told, 15)


class WhatAFourthReadFound(OneBelief, unittest.TestCase):
    """The last reader of the built pages (December 2026) put odd entries on small sites and read what each page then said of them."""

    AT_STAKE = [dict(key='r', kind='claim', text='Shade cools a street.', parent='b'), dict(key='m', kind='importance', x='r', y='b', parent='b'), dict(key='i', kind='interest', text='Renters want a cooler street.', parent='b')]

    def test_an_importance_page_counts_every_interest_it_lists(self):
        """One filed in words was in the table, over a line that said no interest was listed and a count of 0."""
        in_words, paged = dict(page='m', section='interest_listing', text='Grocers want shade on the walk.'), dict(page='m', section='interest_listing', claim='i')
        why = dict(page='m', section='argument', side='agree', text='Heat kills.')
        for extra, n, starts, said in (([], 0, True, ''), ([in_words], 1, True, ''), ([paged], 1, False, '1 interest listed. The most valid'), ([in_words, paged], 2, False, '2 interests listed, 1 with a page of its own. The most valid')):
            with self.subTest(listed=n, starts=starts):
                c = self.site([dict(section='argument', side='agree', claim='r', imp='m'), why, *extra], self.AT_STAKE); h = self.RS.finish(self.RS.render_special(c, c.tabs['m']))
                line = {words(k): words(v) for k, v in re.findall(r'<td class="t">(Interests listed|At least one interest)</td><td class="sc">(.*?)</td>', h)}
                self.assertEqual(line, {'Interests listed': str(n), 'At least one interest': 'yes' if n else 'no'})
                h = words(h); self.assertEqual(f'Interests listed {n} of 5' in h, n > 0); self.assertNotIn('No interest is listed', h)
                self.assertEqual((starts if 'importance' in TALLY.FROM_THE_DAY else 'until an interest with a page of its own is listed' in h, 'No interest with a page of its own is listed yet' in h, 'The most valid at stake is' in h), (starts, starts, not starts)); self.assertIn(said, h)

    def test_the_lists_of_conflicts_count_an_interest_filed_in_words_or_on_no_side(self):
        paged = [dict(key='i', kind='interest', text='Renters want a cooler street.', parent='b')]
        by_words, by_page = dict(section='interest', side='agree', text='Grocers want shade on the walk.'), dict(section='interest', side='agree', claim='i')
        neither = dict(section='interest_listing', claim='i')
        for entries, cell, mapped in (([by_words], '1 and 0', False), ([by_page], '1 and 0', True), ([neither], '1 with no side yet', False), ([by_words, neither], '1 and 0, 1 with no side yet', False),
                                      ([by_page, dict(by_words, side='disagree')], '1 and 1', True)):
            with self.subTest(cell, mapped=mapped):
                c = self.site([*entries, dict(section='obstacle', side='agree', text='No crews.')], paged); resolve = self.RS.finish(''.join(self.RS.render_resolve(c, 'x').values()))
                self.assertIn(cell, [w for row in cells(resolve, 'td') for w, _ in row])
                h = words(''.join(self.RS.finish(x) for x in self.RS.render_motives(c, 'x').values()))
                self.assertEqual('No belief has an interest with a page of its own on either side yet.' in h, not mapped); self.assertNotIn('nobody has mapped', h)
                self.assertEqual('where neither side has an interest with a page of its own yet' in h, not mapped)

    def readings(self, *typed, text='Share of readers who finish it'):
        works = [dict(key=f'w{i}', kind='media', text=f'Book {i} of Streets', type='Book') for i, _ in enumerate(typed)]
        return self.site([*(dict(section='media', side='agree', claim=w['key']) for w in works),
                          *(dict(page=f'w{i}', section='criterion', text=t if isinstance(t, str) else t[0], extra=IT.fmt_extra(dict(latest=x))) for i, (t, x) in enumerate((v if isinstance(v, tuple) else (text, v)) for v in typed))], works)

    def test_readings_are_put_in_order_only_where_they_are_figures_of_one_kind(self):
        """A year in the source was read as the reading, 3 of 5 clubs came below 40 of 100 readers, and a share below a count of laughs."""
        for typed, order in ((('40% (Library count, 2024)', '81% (Library count, 2023)'), [1, 0]), (('81 percent, Library count', '9%'), [0, 1]), (('1,200 copies', '900 copies (Press, 2024)'), [0, 1]),
                             (('40%', 'Library count 2024: 81%'), None), (('Fewer than half (Library count, 2024)', '81%'), None), (('3 of 5 clubs', '40 of 100 readers'), None), (('2024, 81%', '2023, 90%'), None),
                             ((('How many laughs an hour, as a measure of how entertaining it is', '4 laughs an hour'), ('Share who finish it, as a measure of how entertaining it is', '81%')), None),
                             ((('Audience score, as a measure of how entertaining it is', '40%'), ('Share who finish it, as a measure of how entertaining it is', '81%')), None),
                             # one award and three awards are counted in one unit
                             (('1 award, the publisher, 2026', '3 awards, the publisher, 2026'), [1, 0]), (('4 stars', '1 star'), [0, 1]), (('1 story', '12 stories'), [1, 0]), (('1 copy sold', '3,000 copies sold'), [1, 0]),
                             (('1 day', '40 days'), [1, 0]), (('1 person cried', '40 people cried'), [1, 0]), (('1 movie', '3 movies'), [1, 0]), (('3 awards', '40 readers'), None), (('5 m', '40 ms'), None),
                             # and a day, a place on a list or the year a survey was made in is no reading
                             (('12 Dec 2026, 7.9 of 10 on IMDb', '3 Dec 2026, 8.4 of 10 on IMDb'), None), (('12/12/2026: 81%', '3/12/2026: 90%'), None), (('2026-12-12, 81%', '2026-12-12, 90%'), None), (('2026-12, 81%', '2026-12, 90%'), None), (('12.12.2026, 81%', '3.12.2026, 90%'), None),
                             (('24th of 100, AFI list', '25th of 100, AFI list'), None), (('2024 survey: 81%', '2023 survey: 90%'), None), (('2024 poll of 900 readers, 81%', '2023 poll of 40 readers, 90%'), None), (('1998 readers, counted 12 Dec 2026', '2024 readers, counted 3 Dec 2026'), [1, 0]), (('$1998 from 30 donors', '$2024 from 30 donors'), [1, 0]), (('81%: City library survey', '90%: City library survey'), [1, 0]),
                             (('2024 readers', '1998 readers'), [0, 1]), (('3 novels', '1 novel'), [0, 1]), (('81/100', '90/100'), [1, 0])):
            with self.subTest(typed):
                c = self.readings(*typed); rows = next(rows for _, rows in self.RS.work_criteria(c).values() if rows); self.assertEqual(len(rows), 2); h = self.RS.typed_table(c, rows)
                self.assertEqual('class="rk"' in h, order is not None); self.assertEqual('Listed by title, because these are not all figures on one yardstick in one unit.' in words(h), order is None)
                self.assertEqual([int(k) for k in re.findall(r'>Book (\d) of Streets', h)], order or [0, 1])

    def test_every_typed_reading_of_a_work_is_under_its_title_on_the_full_list(self):
        c = self.readings('81% (Library count)', ''); h = ''.join(self.RS.finish(x) for x in self.RS.render_media_index(c, 'x').values()); lines = [[w for w, _ in r] for r in cells(h, 'td')]
        full = [r for r in lines if len(r) > 3 and 'of Streets' in ' '.join(r[:2])]; self.assertEqual(len(full), 2)
        self.assertEqual([('Share of readers who finish it: 81% (Library count)' in ' '.join(r)) for r in sorted(full)], [True, False]); self.assertEqual('by title, with every reading' in words(h), True)

    def test_an_outline_that_gives_the_source_of_a_share_and_no_share_is_told(self):
        import intake as IN, outline_read as OR, outline_file as OF
        self.site([dict(section='argument', side='agree', claim='r')], [dict(key='r', kind='claim', text='Shade cools a street.', parent='b')]); src = self.made[-1]
        for typed, said in (('Prevalence source: City poll, 2024', True), ('Prevalence: 40% of renters\n    Prevalence source: City poll, 2024', False)):
            post = OF.file(OR.read(f'Page: [b]\n\nIn interest agree: Renters want a cooler street.\n    {typed}\n', None), IN.Tables(src), IN.Matcher(src), login='ann', date='2026-11-03', issue=1)
            self.assertEqual(post.stops, []); self.assertEqual('Prevalence source: is shown only beside the share it is for' in ' '.join(str(x) for v in post.notes.values() for x in v), said)

    def test_a_box_an_entry_has_no_place_for_is_named_to_the_sender(self):
        """GitHub's own form shows every box for every kind of entry, and what was typed in one the entry had no place for was lost without a word."""
        import intake as IN
        typed = dict(category='Moderate', magnitude='40', mag_low='30', mag_high='50', units='dollars a tree', who='Renters', reading='31% (city survey, 2024)')
        names = dict(category='Category', magnitude='Estimate', mag_low='Low end', mag_high='High end', units='Units', who='Who gains or pays', reading='Latest reading')
        self.site([dict(section='argument', side='agree', claim='r')], [dict(key='r', kind='claim', text='Shade cools a street.', parent='b')], [dict(key='t', name='Trees', axis='more trees')]); tables = IN.Tables(self.made[-1])
        blank = {fid: '' for fid in IN.FIELDS['contribution'].values()}
        for page, section, takes in (('b', 'argument', ()), ('b', 'evidence', ()), ('b', 'cba', ('magnitude', 'mag_low', 'mag_high', 'units')), ('b', 'criterion', ('reading',)), ('b', 'definition', ()),
                                     ('t', 'strength', ('category',)), ('t', 'criteria', ('reading',)), ('t', 'topic_values', ())):
            with self.subTest(section):
                f = dict(blank, page=page, section=section, side='agree', text='A new sentence about shade on the walk.', source='City survey', **typed)
                _, edges, notes = IN.rows_for(dict(form='contribution', fields=f, login='ann', date='2026-12-01', number=7), tables); said = ' '.join(n for n in notes if n.startswith(IN.LEFT_OUT)); kept = ' '.join(str(v) for v in edges[-1].values())
                for fid, name in names.items():
                    self.assertEqual(f'{name} ("{typed[fid]}")' in said, fid not in takes, fid); self.assertEqual(fid in takes, typed[fid] in kept, fid)
                if section == 'criteria': self.assertEqual(IT.parse_extra(edges[-1]['extra'])['reading'], '31% (city survey, 2024), City survey')
                bare = dict(f, **{k: '' for k in typed if k not in takes}); self.assertFalse(any(n.startswith(IN.LEFT_OUT) for n in IN.rows_for(dict(form='contribution', fields=bare, login='ann', date='2026-12-01', number=8), tables)[2]))


class WhatAFilingReaderFound(OneBelief, unittest.TestCase):
    """The reader of what people file (December 2026) posted odd words into every box and read what each page kept of them."""

    def test_a_bar_typed_in_a_detail_cuts_nothing_off(self):
        """The details of an entry are kept in one cell with a bar between them, so everything after a bar somebody typed was lost."""
        typed = {'method': 'By the block | by the street', 'latest': '31 C | City survey, 2026'}; kept = IT.parse_extra(IT.fmt_extra(typed))
        self.assertEqual(kept, {k: v.replace('|', '/') for k, v in typed.items()}); self.assertEqual(IT.parse_extra(IT.fmt_extra(kept)), kept)
        import intake as IN
        self.site([dict(section='argument', side='agree', text='Shade cools a street.')]); tables, bar, blank = IN.Tables(self.made[-1]), 0, {fid: '' for fid in IN.FIELDS['contribution'].values()}
        for section in ('criterion', 'shared_interest', 'compromise', 'motive', 'value', 'definition', 'dispute'):
            f = dict(blank, page='b', section=section, side='agree', text='A new sentence | about shade.', source='The first half | the second half', reading='31 C | City survey' if section == 'criterion' else '')
            _, edges, _ = IN.rows_for(dict(form='contribution', fields=f, login='ann', date='2026-12-01', number=7), tables); held = IT.parse_extra(edges[-1]['extra']).values()
            self.assertIn('The first half / the second half', held, section); bar += 1
            if f['reading']: self.assertIn('31 C / City survey', held)
        self.assertEqual(bar, 7)

    def test_an_address_in_a_reading_or_in_how_it_is_measured_opens(self):
        """The forms ask for a reading and its source in one box, and an address typed there was plain text."""
        at = 'https://example.org/heat/2026?street=1&side=2'; found = 0
        reading, method = f'31 C, {at}.', f'By the block ({at})'
        c = self.site([dict(section='criterion', text='Street temperature at noon.', extra=IT.fmt_extra(dict(method=method, latest=reading))), dict(section='media', side='agree', claim='w'),
                       dict(page='w', section='criterion', text='Share of readers who finish it', extra=IT.fmt_extra(dict(method=method, latest=reading))), dict(section='interest', side='agree', claim='i'),
                       dict(page='t', section='criteria', text='Shade over the walk at noon.', extra=IT.fmt_extra(dict(reading=reading)))],
                      [dict(key='w', kind='media', text='Book of Streets', type='Book'), dict(key='i', kind='interest', text='Renters want a cooler street.', latest=reading)], topics=[dict(key='t', name='Trees', axis='more trees')])
        pages = {'belief': self.belief(c), 'work': self.RS.finish(self.RS.render_special(c, c.tabs['w'])), 'interest': self.RS.finish(self.RS.render_special(c, c.tabs['i'])), 'topic': self.topic(c),
                 'list': ''.join(self.RS.finish(x) for x in self.RS.render_media_index(c, 'x').values())}
        for name, h in pages.items():
            with self.subTest(name):
                shown = [htmlmod.unescape(u) for u in re.findall(r'<a href="([^"]+)" rel="nofollow noopener">[^<]*</a>', h)]; self.assertEqual(set(shown) & {at}, {at})
                self.assertGreaterEqual(shown.count(at), {'belief': 2, 'work': 2, 'interest': 1, 'topic': 1, 'list': 2}[name]); found += shown.count(at)
                self.assertNotIn(at, re.sub(r'<a [^>]*>[^<]*</a>|<[^>]*>', ' ', htmlmod.unescape(h)), 'an address is there as plain words')
        self.assertGreaterEqual(found, 8)


class WhatTheLastReadFound(OneBelief, unittest.TestCase):
    """The last reader of the code (December 2026) typed what people paste: citations, addresses in quotation marks, a number in the workbook."""

    LINKS = staticmethod(lambda h: [htmlmod.unescape(u) for u in re.findall(r'<a href="([^"]+)" rel="nofollow noopener"', h)])

    def test_an_address_among_somebodys_words_is_a_link_without_the_marks_around_it(self):
        """31 C ('https://example.org/heat') was a link that ended in the quotation mark, which opens nothing."""
        n = 0
        for typed, links in (("31 C ('https://example.org/heat')", ['https://example.org/heat']), ('31 C (**https://example.org/heat**)', ['https://example.org/heat']), ('31 C, www.example.org/heat.', ['https://www.example.org/heat']),
                             ('It is on https://en.wikipedia.org/wiki/Alien_(film)!', ['https://en.wikipedia.org/wiki/Alien_(film)']), ('(see https://example.org/a!)', ['https://example.org/a']),
                             ('https://example.org/a[1], then https://example.org/b;', ['https://example.org/a[1]', 'https://example.org/b']), ('english.www.gov.cn', []), ('81% of 3.5 million', [])):
            h = self.RS.linked(typed); n += len(links)
            self.assertEqual(self.LINKS(h), links, typed); self.assertEqual(htmlmod.unescape(re.sub(r'<[^>]+>', '', h)), typed, 'the words changed')
        self.assertGreater(n, 5)

    def test_an_address_typed_in_a_source_or_a_measure_is_a_link_wherever_it_shows(self):
        a = 'https://example.org/heat-poll'; long = 'https://example.org/' + 'a' * 150
        c = self.site([dict(section='argument', side='agree', claim='r', imp='m', source=f'City survey, 2024, {a}'), dict(section='interest', side='agree', claim='i'), dict(page='m', section='interest_listing', claim='i')],
                      [dict(key='r', kind='claim', text='Shade cools a street.', parent='b'), dict(key='m', kind='importance', x='r', y='b', parent='b'),
                       dict(key='i', kind='interest', text='Renters want a cooler street.', parent='b', measured_by=f'The yearly heat poll, at {a}')])
        for name, h, before in (('the belief', self.belief(c), 'Measured by: The yearly heat poll, at'), ('its source', self.belief(c), 'City survey, 2024,'), ('the interest', self.RS.finish(self.RS.render_special(c, c.tabs['i'])), 'The yearly heat poll, at'),
                                ('the importance page', self.RS.finish(self.RS.render_special(c, c.tabs['m'])), 'Measured by: The yearly heat poll, at')):
            self.assertRegex(h, re.escape(before) + rf' <a href="{re.escape(a)}" rel="nofollow noopener">', name)
        self.assertIn(f'<a href="{long}"', self.RS.source_line(dict(source=f'Tenants union, {long}'), {}))

    def test_a_number_or_a_day_typed_in_the_workbook_reads_as_in_the_tables(self):
        """31 typed as an interest's latest reading is a number to a spreadsheet, and it stopped the whole build with an error that named no page."""
        import datetime
        from openpyxl import load_workbook
        d = tempfile.mkdtemp(prefix='filled-one-'); self.made.append(d); x = os.path.join(d, 'wb.xlsx'); figures = set(IT.CSV_NUMERIC); n = 0
        page, edge = {k: 'a' for k in IT.PAGE_COLS if k not in figures}, {k: 'a' for k in IT.EDGE_COLS if k not in figures and k != 'section'}
        IT.write_entry([dict(page, key='i', kind='interest')], [dict(edge, page='i', section='argument')], x, topics=[{k: 'a' for k in IT.TOPIC_COLS}], groups=[{k: 'a' for k in IT.GROUP_COLS}])
        for typed, kept in ((31, '31'), (0.81, '0.81'), (datetime.datetime(2026, 12, 31), '2026-12-31'), (datetime.datetime(2026, 12, 31, 8, 30), '2026-12-31 08:30:00')):
            wb = load_workbook(x)
            for name in ('pages', 'edges', 'topics', 'groups'):
                for cell, head in zip(wb[name][2], wb[name][1]):
                    if cell.value == 'a': cell.value = typed
            wb.save(os.path.join(d, 'typed.xlsx')); path = os.path.join(d, 'typed.xlsx')
            for row in (*IT.read_entry(path)[0], *IT.read_entry(path)[1], *IT.read_topics(path), *IT.read_groups(path)):
                for k, v in row.items():
                    if v in ('i', 'interest', 'argument'): continue
                    self.assertEqual(v, kept, k); n += 1
        self.assertGreater(n, 150)
        # and the page is drawn
        c = self.site([dict(section='interest', side='agree', claim='i')], [dict(key='i', kind='interest', text='Renters want a cooler street.', parent='b', if_true='30', if_false='34', latest='31', measured_by='1')])
        self.assertIn('Latest reading (with source) 31', words(self.RS.finish(self.RS.render_special(c, c.tabs['i']))))

    def test_a_belief_with_only_an_interest_on_no_side_has_a_part_started(self):
        """The list of conflicts takes a belief at its first entry, whatever side that is on, and the one with more parts started comes first."""
        neither = dict(section='interest_listing', claim='i'); paged = [dict(key='i', kind='interest', text='Renters want a cooler street.', parent='b'), dict(key='b1', kind='belief', text='A shaded street is cooler.', topic='t')]
        listed = lambda *entries: re.findall(r'<td class="rk">\d+</td><td class="t"><a href="p/([\w-]+)\.html', self.RS.finish(''.join(self.RS.render_resolve(self.site(entries, paged), 'x').values())))
        crews = lambda page: dict(page=page, section='obstacle', side='agree', text='No crews.')
        self.assertEqual([listed(), listed(neither), listed(crews('b1')), listed(crews('b'), crews('b1')), listed(neither, crews('b'), crews('b1'))], [[], ['b'], ['b1'], ['b1', 'b'], ['b', 'b1']])


class ACountOfNothingIsNotOnItsLine(OneBelief, unittest.TestCase):
    """12,731 pages said "Engagement 0: 0 entries filed on this page and beneath it", 668 Scores opened their working with "0 independent
    reasons for and 0 against", and the list that compares the two counts said "findings weigh 0.00 for and 0.00 against" under 212
    beliefs with no finding (December 2026)."""

    def test_a_line_counts_only_the_kinds_of_entry_a_page_has(self):
        paged = [dict(key='r', kind='claim', text='Shade cools a street.', parent='b'), dict(key='f', kind='claim', text='A 2023 survey found cooler blocks.', parent='b', etype='statistics', erq=2, erp=90)]
        reason, found, guess = dict(section='argument', side='agree', claim='r'), dict(section='evidence', side='agree', claim='f'), dict(section='prediction', side='agree', text='Summers will be cooler.')
        for entries, reasons, findings in (((reason,), '1 independent reason for and 0 against', False), ((found,), '', True), ((reason, found), '1 independent reason for and 0 against', True), ((guess,), '', False),
                                           ((reason, dict(reason, side='disagree', claim='', text='Leaves block drains.')), '1 independent reason for and 1 against', False)):
            with self.subTest(entries):
                c = self.site(entries, paged); h = self.belief(c)
                working = words(re.search(r'<p><span class="lab">Score</span>(.*?)</p>', h, re.S).group(1))
                self.assertTrue(working.startswith((reasons + '. ' if reasons else '') + 'Everything for weighs '), working)
                line = re.search(r'<tr><td class="rk">1</td>.*?</tr>', self.RS.finish(''.join(self.RS.render_compare(c, 'x').values())), re.S).group(0)
                under = words(line).split('street trees.')[1]
                self.assertEqual((reasons in under, 'independent' in under, 'findings weigh' in under), (True, bool(reasons), findings), under)
                self.assertEqual('<div class="src">' in line, bool(reasons or findings), 'a line with nothing on it')

    def test_engagement_is_among_the_numbers_once_something_is_filed_or_somebody_votes(self):
        line = lambda h: [words(m) for m in re.findall(r'<dt>Engagement</dt><dd>(.*?)</dd>', h, re.S)]
        c = self.site([]); self.assertEqual(line(self.belief(c)), [])
        c.votes = {'b': dict(agree=1, disagree=1)}; self.assertRegex(line(self.belief(c))[0], r'^2: 2 votes\. ')
        c = self.site([dict(section='argument', side='agree', text='Shade cools a street.')]); self.assertRegex(line(self.belief(c))[0], r'^1: 1 entry filed on this page and beneath it\. ')
        c.votes = {'b': dict(agree=1, disagree=0)}; self.assertRegex(line(self.belief(c))[0], r'^2: 1 entry filed on this page and beneath it and 1 vote\. ')


class ASideNobodyPricedIsNotWorthNothing(OneBelief, unittest.TestCase):
    """A net needs an estimate on both sides, in the same unit. A side nobody had priced read 0.00, and the net beside it was the
    other side's estimate less nothing: all 11 nets the site gave for a whole belief in December 2026 were made that way."""

    KINDS = (('dollars', 100), ('euros', 100), ('dollars', None), (None, 100))

    def priced(self, gains, pays, who=()):
        """A belief with these benefits and costs, each a unit and a size and, where one is given, whose it is and its range."""
        edges = [dict(section='cba', side=side, text=f'{side} number {i}.', **{k: v for k, v in dict(zip(('category', 'magnitude', 'who', 'mag_low', 'mag_high'), entry)).items() if v is not None})
                 for side, entries in (('agree', gains), ('disagree', pays)) for i, entry in enumerate(entries)]
        return self.site(edges + [dict(section='interest', side='agree', claim=k) for k in who], [dict(key=k, kind='interest', text=f'Group {k} wants shade.') for k in who])

    def raw(self, c, heading):
        """The lines of the table under a heading as the page builder writes them, its empty columns still there."""
        h = self.RS.render_belief(c, c.tabs['b'])
        found = re.search(rf'{heading}[^<]*</h3>(<table.*?</table>)', h, re.S)
        return [[w for w, _ in r] for r in cells(found.group(1), 'td') if r] if found else None

    def net_line(self, c):
        found = re.search(r'<dt>Net expected value</dt><dd>(.*?)</dd>', self.belief(c), re.S)
        return words(found.group(1)) if found else None

    def test_every_mix_of_priced_and_unpriced_entries(self):
        """The totals and nets of every page with up to two entries a side, against the rule worked out here from what was typed."""
        RS = self.RS; seen_ = dict(net=0, mixed=0, one_side=0, none=0)
        sides = [()] + [(a,) for a in self.KINDS] + [(a, b) for i, a in enumerate(self.KINDS) for b in self.KINDS[i:]]
        worth = lambda rows: [(u, size * .5) for u, size in rows if u and size is not None]
        total = lambda rows: RS.money(sum(v for _, v in worth(rows))) if worth(rows) else ''
        def net(ben, cos): return sum(v for _, v in worth(ben)) - sum(v for _, v in worth(cos)) if worth(ben) and worth(cos) else None
        for ben in sides:
            for cos in sides:
                c = self.priced(ben, cos); s = c.stats(c.tabs['b'])
                units = sorted({u for u, _ in worth(ben) + worth(cos)}); of = lambda rows, u: [r for r in rows if r[0] == u]
                single = net(ben, cos) if len(units) == 1 else None
                case = f'benefits {ben}, costs {cos}'
                self.assertEqual(s['netev'], single, case)
                self.assertEqual(s['bcr'], sum(v for _, v in worth(ben)) / sum(v for _, v in worth(cos)) if single is not None and worth(cos) else None, case)
                both = {u: net(of(ben, u), of(cos, u)) for u in dict.fromkeys(u for u, _ in ben + cos) if u and net(of(ben, u), of(cos, u)) is not None}
                self.assertEqual(self.raw(c, 'Net by unit'), [[u, total(of(ben, u)), total(of(cos, u)), RS.smoney(both[u])] for u in both] or None, case)
                held = [[r for r in rows if r[0]] for rows in (ben, cos)]          # an entry with no unit is in no category
                want = ['mixed units' if len(units) > 1 and there else said for there, said in (
                    (worth(held[0]), total(held[0])), (worth(held[1]), total(held[1])), (net(*held) is not None, '' if net(*held) is None else RS.smoney(net(*held))))]
                self.assertEqual([line[1:] for line in self.raw(c, 'Totals for each category') or []], [[str(len(held[0])), str(len(held[1])), *want]] if held[0] or held[1] else [], case)
                line = self.net_line(c)
                self.assertEqual(line is None, not both, case)
                if line and single is not None: self.assertTrue(line.startswith(RS.sf(single)), f'{case}: {line}')
                listed = next(iter(RS.render_costs(c, 'x').values()))
                self.assertEqual('Net is in: ' in listed, single is not None, case)
                seen_['none' if not units else 'mixed' if len(units) > 1 else 'net' if single is not None else 'one_side'] += 1
        self.assertEqual(sum(seen_.values()), len(sides) ** 2); self.assertGreater(min(seen_.values()), 20, seen_)

    def test_an_interest_has_a_net_only_where_it_both_gains_and_pays_something_priced(self):
        """Owners gained a priced amount and paid something nobody had priced, and the page gave them the whole amount as their net."""
        c = self.priced([('dollars', 100, 'i'), ('dollars', 60, 'j')], [('dollars', None, 'i')], who=('i', 'j'))
        self.assertEqual({r[0].split(' Measured')[0]: r[1:] for r in self.raw(c, 'Who gains, who pays')},
                         {'Group i wants shade.': ['50.00', '', ''], 'Group j wants shade.': ['30.00', '', '']})
        c = self.priced([('dollars', None, 'i')], [('dollars', 40, 'i'), ('dollars', None, 'i')], who=('i',))
        self.assertEqual([r[1:] for r in self.raw(c, 'Who gains, who pays')], [['', '20.00', '']])
        c = self.priced([('dollars', 100, 'i'), ('hours', 8, 'j')], [('dollars', 40, 'i'), ('dollars', 10, 'j')], who=('i', 'j'))
        self.assertEqual([r[1:] for r in self.raw(c, 'Who gains, who pays')], [['50.00', '20.00', '+30.00'], ['4.00', '5.00', 'mixed units']])

    def test_a_net_says_what_it_leaves_out(self):
        both = [('dollars', 100), ('dollars', None), ('walkers', None)], [('dollars', 40)]
        c = self.priced(*both)
        self.assertEqual(self.net_line(c), '+30.00, benefit to cost 2.50 \u00b7 leaves out 2 with no estimate \u00b7 2 of the 2 priced costs and benefits have no range')
        self.assertIn('Net is in: dollars \u00b7 leaves out 2 with no estimate', words(next(iter(self.RS.render_costs(c, 'x').values()))))
        self.assertIn('expected values cover what has an estimate and add only within one unit', words(self.belief(c)))
        whole = self.priced([('dollars', 100)], [('dollars', 40)])
        self.assertNotRegex(words(self.belief(whole)), 'leaves out|cover what has an estimate')
        self.assertNotIn('leaves out', next(iter(self.RS.render_costs(whole, 'x').values())))
        two = self.priced([('dollars', 100), ('hours', 7)], [('dollars', 40), ('hours', None)])
        self.assertEqual(self.net_line(two).split(' \u00b7 ')[:2], ['mixed units, no single net: dollars +30.00', 'leaves out 1 with no estimate'])
        for costs in ((), [('dollars', None), ('hours', None)]):
            self.assertIsNone(self.net_line(self.priced([('dollars', 100), ('hours', 7)], costs)), 'a line names a net no unit has')

    def test_a_net_says_apart_what_has_no_estimate_and_what_has_no_unit(self):
        """An estimate whose unit nobody typed was said to be no estimate, beside the figure itself."""
        for pays, said in (([('Dollars', 40)], ''), ([('Dollars', 40), ('', 500)], ' · leaves out 1 with no unit'), ([('Dollars', 40), ('Dollars', None)], ' · leaves out 1 with no estimate'),
                           ([('Dollars', 40), ('', 500), ('Dollars', None)], ' · leaves out 1 with no estimate and 1 with no unit')):
            net = self.net_line(self.priced([('Dollars', 100)], pays)); self.assertTrue(net.startswith('+30.00'), net); self.assertEqual(''.join(re.findall(' · leaves out[^·]*', net)).rstrip(), said)

    def test_the_list_of_costs_says_why_a_belief_has_no_net_only_beside_one_that_has(self):
        second = dict(key='b2', kind='belief', text='The city should pave fewer lots.', topic='t')
        def nets(*entries):
            c = self.site([dict(page=page, section='cba', side=side, text=f'{page} {side}.', category=unit, magnitude=size) for page, side, unit, size in entries], [second])
            h = self.RS.finish(next(iter(self.RS.render_costs(c, 'x').values()))); head, *lines = seen(h[h.index('id="beliefs"'):])
            return head[-1], [line[-1] for line in lines if line[0].isdigit()]
        apart = [('b2', 'agree', 'dollars', 100), ('b2', 'disagree', 'euros', 40)]
        self.assertEqual(nets(('b', 'agree', 'dollars', 100), ('b', 'disagree', 'dollars', 40), *apart), ('Net', ['mixed units', '+30.00']))
        self.assertEqual(nets(*apart)[0], 'Categories', 'a column that says of every belief that it has no net')
        one_side = [('b2', 'agree', 'dollars', 100), ('b2', 'agree', 'euros', 40)]
        self.assertEqual(nets(('b', 'agree', 'dollars', 100), ('b', 'disagree', 'dollars', 40), *one_side), ('Net', ['', '+30.00']), 'units are not why a belief priced on one side has no net')

    def test_the_band_takes_every_benefit_low_and_every_cost_high(self):
        c = self.priced([('dollars', 100, None, 60, 180)], [('dollars', 40, None, 10, 90)])
        self.assertEqual(self.net_line(c), '+30.00, between -15.00 and +85.00 taking every benefit low and every cost high, benefit to cost 2.50 \u00b7 Every priced cost and benefit states a range')
        s = c.stats(c.tabs['b']); self.assertLess(s['netev_low'], s['netev']); self.assertLess(s['netev'], s['netev_high'])


class ANoteGoesWithItsColumn(unittest.TestCase):
    """A long list is cut into files, and each file ended in the same notes. The second costs file explained a predicted value
    that no line on it had, and the last factors file four columns it did not draw (December 2026)."""

    @classmethod
    def setUpClass(cls):
        try: import render_site as RS
        except ImportError as e: raise unittest.SkipTest(str(e))
        cls.RS = RS
        said = lambda key, text, **more: dict(key=key, kind='claim', text=text, **more)
        pages = [*(dict(key=k, kind='belief', text=t, topic='t') for k, t in (('b1', 'The city should plant street trees.'), ('b2', 'The city should pave fewer lots.'), ('b3', 'The city should fund a tree nursery.'))),
                 said('g1', 'Bills would fall.'), said('g2', 'More people would walk.'), said('g3', 'Saplings would cost less.'), said('c1', 'Crews would spend hours pruning.'), said('x1', 'Shade cools a street for everybody.'), said('x2', 'Everybody wants dry basements.'),
                 said('m1', 'Plant where the city already waters.'), said('a1', 'Residents can plant their own yards.'), said('o1', 'The budget is spent.'), said('k1', 'July street temperature is a fair yardstick.'), said('f1', 'A 2024 count found nursery saplings lived longer.', etype='observational'),
                 dict(key='i1', kind='interest', text='Renters want a cooler street.', value='Health'), dict(key='i2', kind='interest', text='Owners want a dry basement.')]
        edges = [dict(page='b1', section='cba', side='agree', claim='g1', category='dollars a year', magnitude=1000), dict(page='b1', section='cba', side='disagree', claim='c1', category='dollars a year', magnitude=200),
                 dict(page='b2', section='cba', side='agree', claim='g2', category='walkers a day'),
                 dict(page='b3', section='cba', side='agree', claim='g3', magnitude=5),
                 dict(page='b1', section='shared_interest', claim='x1'), dict(page='b1', section='compromise', claim='m1'), dict(page='b1', section='alternative', side='agree', claim='a1'),
                 dict(page='b2', section='shared_interest', claim='x2'),
                 dict(page='b1', section='value', extra='value: Thrift | srank: 3 | orank: 1'), dict(page='b1', section='obstacle', side='agree', claim='o1'), dict(page='b1', section='criterion', claim='k1'),
                 dict(page='b2', section='bias', side='agree', text='Status quo bias'), dict(page='b3', section='dispute', text='Empirical', extra='what: How hot a street gets.'),
                 dict(page='b3', section='evidence', side='agree', claim='f1'),
                 dict(page='b1', section='interest', side='agree', claim='i1')]
        cls.d = tempfile.mkdtemp(prefix='filled-notes-')
        IT.write_csv(pages, edges, cls.d, topics=[dict(key='t', name='Trees', axis='')])
        cls.c = RS.Corpus(cls.d, 'x'); cls.c.prov = {'rev': None, 'date': None, 'dirty': False}

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.d, ignore_errors=True)

    # what a note is called, and the column or the line of the list it is about
    ABOUT = {'costs': {'Category': r'<th\b[^>]*>Categor(?:y|ies)<', 'Predicted value': r' \u00b7 predicted [\d\-]', 'What adds, and what does not': r'<th\b[^>]*>Net<'},
             'gain': {'The number beside a compromise': r'"src">Best compromise: ', 'Best alternative': r'"src">Best alternative of ', 'Ease of resolution': r'<th\b[^>]*>Ease of resolution<'},
             'factors': {n: rf'<th\b[^>]*>{n}<' for n in ('Kind of dispute', 'Value gap', 'Objective criteria', 'Obstacles', 'Biases')},
             'interests': {'Listed on, and Beliefs': r'<th\b[^>]*>Beliefs<'}}

    def files(self, name):
        was = self.RS.LIST_PER
        try:
            self.RS.LIST_PER = 1
            return {f: self.RS.finish(h) for f, h in getattr(self.RS, 'render_' + name)(self.c, 'x').items()}
        finally: self.RS.LIST_PER = was

    def test_a_note_is_on_the_files_that_show_what_it_is_about_and_no_other(self):
        for name, about in self.ABOUT.items():
            shown = {n: set() for n in about}
            files = self.files(name)
            for f, h in files.items():
                at = h.index('<section class="about" id="about">')
                notes = [words(x) for x in re.findall(r'<h3>(.*?)</h3>', h[at:], re.S)]
                self.assertEqual(len(notes), len(set(notes)), f'{f} has a note twice')
                for n, pattern in about.items():
                    there = bool(re.search(pattern, h[:at]))
                    self.assertEqual(n in notes, there, f'{f}: {"nothing it shows is" if n in notes else "something it shows is not"} explained by the note "{n}"')
                    shown[n].add(there)
                if name == 'interests': self.assertTrue(('Listed on' in notes) != ('Listed on, and Beliefs' in notes), f'{f}: {notes}')
            for n, there in shown.items(): self.assertEqual(there, {True, False}, f'{name}: no file with, or none without, what the note "{n}" is about')

    def test_the_line_over_the_costs_names_what_its_own_table_shows(self):
        said = {re.search(r'(The city should .*?)\.', words(h[h.index('id="beliefs"'):])).group(1): words(re.search(r'<p class="blurb">(The beliefs with the most.*?)</p>', h, re.S).group(1)) for h in self.files('costs').values()}
        ends = {k: v.split('its most likely cost')[1] for k, v in said.items()}
        self.assertEqual(ends, {'The city should plant street trees': ', with the category and predicted value of each. Net is shown once each side has an estimate and every estimate is in one unit.',
                                'The city should pave fewer lots': ', with the category of each.', 'The city should fund a tree nursery': '.'})


class WhatAPageRestsOn(unittest.TestCase):
    def test_a_line_that_cites_a_finding_names_the_kind_of_source_and_any_replications(self):
        one = EV.rests({'etype': 'observational', 'erq': '2', 'erp': '100'})
        self.assertIn('2 independent replications, 100% consistent', one)
        self.assertIn('1 independent replication, 100% consistent', EV.rests({'etype': 'observational', 'erq': '1', 'erp': '100'}))
        bare = EV.rests({'etype': 'observational'})
        self.assertNotRegex(bare, r'(?i)replication|no independent', 'nothing recorded is said to be missing')
        self.assertTrue(bare); self.assertTrue(one.startswith(bare), (bare, one))
        self.assertIn(bare, EV.label({'etype': 'observational'}))
        self.assertIn(', no independent replication recorded, ', EV.label({'etype': 'observational'}), "a page's own account of its source says when nobody has recorded a replication")
        self.assertIn('2 independent replications', EV.label({'etype': 'observational', 'erq': '2', 'erp': '100'})); self.assertNotIn('no independent', EV.label({'etype': 'observational', 'erq': '2', 'erp': '100'}))


if __name__ == '__main__': unittest.main()
