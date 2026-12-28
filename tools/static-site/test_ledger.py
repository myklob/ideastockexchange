"""The tables of wars and bets, whose lines the site writes and a person can edit (ledger.py). A line nobody can read counts for nothing, and it is
somebody's bet or war all the same: once the next bet was placed, the line of an earlier one that a spreadsheet had written its own way was gone."""
import ast, contextlib, csv, io, os, re, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import history as H
import ledger as L
import market as MK
import recount as RC
import wars as W

A, B, V = 'a' * 40, 'b' * 40, 'c' * 40


def bets(*who): return [dict(key='b', login=l, kind=MK.ON_SCORE, side='agree', amount=5.0, price=None, issue=str(n), date='2026-09-02', due='2026-10-31', line=0.5, rows=3, commit=V) for n, l in enumerate(who, 1)]
def a_war(n, before=()): return W.record(list(before), n, 'b', '2026-09-02', '2026-10-31', 0.5, 3, 'ann', n, V)


# each table: its file, what writes it with two rows, what writes it with a third beside whatever stands there, how a spreadsheet leaves the
# first of the rows, and what it reads as
TABLES = {
    'stakes.csv': (lambda d: MK.write(d, bets('ann', 'bob')), lambda d: MK.write(d, [r for r in MK.read(d) if r['login'] != 'cat'] + bets('ann', 'bob', 'cat')[2:]), ('2026-10-31', '10/31/2026'),
                   lambda d: [r['login'] for r in MK.read(d)], ['bob', 'cat']),
    'marks.csv': (lambda d: MK.write_marks(d, {('a', '2026-09-30'): 0.5, ('b', '2026-10-31'): 1.25}, {}), lambda d: MK.write_marks(d, {**MK.read_marks(d), ('c', '2026-11-30'): 2.0}, {}), ('2026-09-30', '30.9.2026'),
                  lambda d: [k for k, _ in MK.read_marks(d)], ['b', 'c']),
    'wars.csv': (lambda d: W.write(d, a_war(2, a_war(1))), lambda d: W.write(d, a_war(3, [w for w in W.read(d) if w['war'] != '3'])), ('0.5', '0,5 points'), lambda d: sorted(r['war'] for r in W.read(d)), ['2', '3']),
    'recounts.csv': (lambda d: RC.write(d, {RC.war(1): [RC.Recount(A, '2026-09-03', V, 1.0, 1.5)], RC.war(2): [RC.Recount(A, '2026-09-03', V, 1.0, 1.5)]}),
                     lambda d: RC.write(d, {**RC.read(d), RC.war(3): [RC.Recount(B, '2026-09-04', V, 1.0, 1.5)]}), ('2026-09-03', '09/03/26'), lambda d: [k[1] for k in RC.read(d)], ['2', '3']),
}


class TestALineNobodyCanRead(unittest.TestCase):

    def setUp(self):
        d = tempfile.TemporaryDirectory(prefix='ledger-'); self.addCleanup(d.cleanup); self.d = d.name

    def text(self, name): return H.open_text(os.path.join(self.d, name))

    def edited(self, name):
        """The table with its first row as a spreadsheet leaves it. Returns that line."""
        first, _, (was, now), *_ = TABLES[name]; first(self.d); head, line, *rest = self.text(name).split('\n')
        self.assertIn(was, line); line = line.replace(was, now if ',' not in now else f'"{now}"')
        with open(os.path.join(self.d, name), 'w', encoding='utf-8', newline='') as fh: fh.write('\n'.join([head, line, *rest]))
        return line

    def test_it_counts_for_nothing_is_named_and_stands_there_as_it_was_when_the_table_is_written_again(self):
        for name, (_, add, _, reads, left) in TABLES.items():
            with self.subTest(name):
                line = self.edited(name); self.assertEqual(H.unread(self.d), [f'{name}, line 2']); self.assertEqual(reads(self.d), left[:1])
                for again in range(2): add(self.d); self.assertEqual(sorted(reads(self.d)), left); self.assertEqual(self.text(name).count(line + '\n'), 1, 'the line is lost, or is there twice'); self.assertEqual(self.text(name).count('\n'), 4)
                self.assertEqual(H.unread(self.d), [f'{name}, line 4']); os.remove(os.path.join(self.d, name))

    def test_one_cell_the_site_would_not_have_written_so_makes_the_whole_line_one(self):
        """Read as empty, such a cell was gone once the next bet or war was written down. A war whose version was typed a letter short had
        met no change from then on, and nothing said so."""
        name_of_none = ('HEAD', V[:39], V.upper(), '--output=x'); day = ('9/2/2026', '2026-9-2', 'soon')
        for name, column, wrong in (('stakes.csv', 'commit', name_of_none), ('stakes.csv', 'opened', day), ('stakes.csv', 'date', day), ('stakes.csv', 'due', day), ('stakes.csv', 'rows', ('3.0', '\u00b3', '')), ('stakes.csv', 'line', ('high', '')),
                                    ('stakes.csv', 'issue', ('11a', '1.0')), ('stakes.csv', 'price', ('0.5',)), ('stakes.csv', 'kind', ('bet',)), ('wars.csv', 'issue', ('soon', '1.0')),
                                    ('wars.csv', 'commit', name_of_none), ('wars.csv', 'entries', ('3.0', 'three', '\u00b3')), ('wars.csv', 'started', day), ('wars.csv', 'ends', day), ('marks.csv', 'due', day), ('marks.csv', 'score', ('high',))):
            for said in wrong:
                with self.subTest(f'{name} {column} {said}'):
                    TABLES[name][0](self.d); path = os.path.join(self.d, name)
                    with open(path, encoding='utf-8', newline='') as fh: head, first, *rest = csv.reader(fh)
                    self.assertNotEqual(first[head.index(column)], said); first[head.index(column)] = said
                    with open(path, 'w', encoding='utf-8', newline='') as fh: csv.writer(fh, lineterminator='\n').writerows([head, first, *rest])
                    self.assertEqual((H.unread(self.d), len(TABLES[name][3](self.d))), ([f'{name}, line 2'], 1)); os.remove(path)

    def test_the_check_on_a_pull_request_names_every_one_and_passes_where_there_is_none(self):
        def check():
            with contextlib.redirect_stdout(io.StringIO()) as said: code = H.main(['--lines', '--content', self.d])
            return code, said.getvalue()
        for first, *_ in TABLES.values(): first(self.d)
        self.assertEqual(check(), (0, ''))
        for name in TABLES: self.edited(name)
        code, said = check(); self.assertEqual(code, 1); self.assertIn('wars.csv, line 2; stakes.csv, line 2; marks.csv, line 2; recounts.csv, line 2', said)
        self.assertEqual(H.unread(self.d, 'marks.csv', RC.FILE), ['marks.csv, line 2', 'recounts.csv, line 2'])
        with open(os.path.join(HERE, '..', '..', '.github', 'workflows', 'check.yml'), encoding='utf-8') as fh: self.assertRegex(fh.read(), r'\n +run: python3 tools/static-site/history\.py --lines\n')

    def test_a_table_is_cut_into_the_lines_it_has_whatever_wrote_it(self):
        path = os.path.join(self.d, 'any.csv'); reads = lambda row: row['b'] if row['b'] != 'no' else None
        for text, lines, kept in (('a,b\n1,no\n2,x\n', [(2, '1,no\n', None), (3, '2,x\n', 'x')], '1,no\n'), ('a,b\r\n1,x\r\n2,no\r\n', [(2, '1,x\r\n', 'x'), (3, '2,no\r\n', None)], '2,no\r\n'),
                                  ('a,b\n"1\nand, more",no\n2,x', [(3, '"1\nand, more",no\n', None), (4, '2,x', 'x')], '"1\nand, more",no\n'), ('a,b\n1,no', [(2, '1,no', None)], '1,no\n'),
                                  ('a,b\n\n1,no\n', [(3, '\n1,no\n', None)], '\n1,no\n'), ('a,b\n', [], ''), ('', [], '')):
            with open(path, 'w', encoding='utf-8', newline='') as fh: fh.write(text)
            self.assertEqual((L.lines(path, reads), L.unread(path, reads), L.read(path, reads)), (lines, kept, [r for _, _, r in lines if r is not None]), text)
        os.remove(path); self.assertEqual((L.lines(path, reads), L.unread(path, reads), L.read(path, reads)), ([], '', []))

    def test_the_module_knows_no_table_and_no_rule(self):
        with open(os.path.join(HERE, 'ledger.py'), encoding='utf-8') as fh: tree = ast.parse(fh.read())
        self.assertEqual({a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}, {'csv', 'os', 're'}); self.assertFalse([n for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)])
        said = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]; self.assertFalse([s for s in said if '.csv' in s and '\n' not in s], 'it names a table')


if __name__ == '__main__':
    unittest.main()
