"""A claim stands on its own (standalone.py): no "these rules", no opening "It", no "the belief" for something only
the page it was written under names. The rule, the tables held to it, the browser's copy of it, and intake's note."""
import json, os, random, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ise_tables as IT
import standalone as S
import intake as K

CONTENT = os.path.join(HERE, 'content')
JS = os.path.join(HERE, 'contribute.js')

POINTS = {
    'Two thirds of households hold the kind of assets these rules restrict.': ['these rules'],
    'It reports trades weeks after they happen.': ['It reports'],
    'They trade more often than other investors.': ['They trade'],
    'Their returns beat the market by six points a year.': ['Their returns'],
    'It would force members to sell family businesses and farms.': ['It would'],
    'Those trades were legal when they were made.': ['Those trades'],
    'A finding that enforcement fell after 2012 would weaken the belief.': ['the belief'],
    'The grants at issue were awarded before the vote.': ['at issue'],
    'A person who holds this belief assumes that officials respond to money.': ['this belief'],
    "Members' spouses are covered, so this is broader than the 2012 law.": ['this is'],
    'Such a ban would cover about 540 people.': ['Such a'],
}
STANDS = [
    'Two thirds of households hold the kind of assets that a ban on officials owning individual stocks restricts.',
    'It is not fair that officials can trade on what they learn in closed hearings.',
    'It takes decades to build a court that the public trusts.',
    'It would be wrong to punish an official for a trade a blind trust made.',
    'War crimes are rarely prosecuted, and these crimes go unpunished when no court has jurisdiction.',
    'The senator called the disclosure rules "these absurd little forms" on the floor.',
    'The report said “this is the weakest enforcement record in the agency’s history” and named no one.',
    "The officials' own filings show the trades.",
    'Those who trade most object most to a stock ban.',
    'College teaches people to write and reason, and those skills hold their value.',
    'More people have left poverty this century than in any century before.',
    'A finding that enforcement fell after 2012 would weaken the belief that the STOCK Act deters insider trading.',
    'Belief in a rule is not evidence for the belief, however widely the rule is held.',
]


class TestTheRule(unittest.TestCase):

    def test_the_sentence_that_started_it_is_caught(self):
        self.assertEqual(S.pointers('Two thirds of households hold the kind of assets these rules restrict.'), ['these rules'])
        self.assertIn('"these rules" points', S.why('Two thirds of households hold the kind of assets these rules restrict.'))

    def test_a_word_that_points_outside_the_claim_is_named(self):
        for text, want in POINTS.items():
            self.assertEqual(S.pointers(text), want, text)

    def test_a_claim_that_names_what_it_is_about_passes(self):
        for text in STANDS:
            self.assertEqual(S.pointers(text), [], text)
            self.assertIsNone(S.why(text))

    def test_a_quotation_is_somebody_elses_wording_and_an_apostrophe_is_not_a_quotation(self):
        self.assertEqual(S.unquoted('He said "these rules fail" twice.').split(), ['He', 'said', S.QUOTED, 'twice.'])
        self.assertIn("officials'", S.unquoted("The officials' filings and the members' trades agree."))
        self.assertEqual(S.pointers("The officials' filings show these trades."), ['these trades'])

    def test_nothing_is_read_from_an_empty_cell(self):
        for empty in (None, '', '   '):
            self.assertEqual(S.pointers(empty), [])


class TestTheTables(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.pages, cls.edges = IT.read_csv(CONTENT)

    def test_no_claim_in_the_tables_points_outside_itself(self):
        read = [p for p in self.pages if p.get('kind') in S.KINDS]
        self.assertGreater(len(read), 5000, 'the check read almost nothing')
        found = S.table_pointers(self.pages)
        by = {p['key']: p for p in self.pages}
        said = '\n'.join(f'  {key} ({col}): {", ".join(words)}: {by[key].get(col)}' for key, col, words in found[:20])
        self.assertEqual(found, [], f'{len(found)} claims point at something they do not name. Say what it is:\n{said}')

    def test_no_row_with_its_own_words_points_outside_itself(self):
        found, read = S.row_pointers(self.pages, self.edges)
        self.assertGreater(read, 0, 'the check read no rows')
        said = '\n'.join(f'  row {i} on {page} ({section}): {", ".join(words)}: {self.edges[i]["text"]}' for i, page, section, words in found[:20])
        self.assertEqual(found, [], f'{len(found)} rows point at something they do not name. Say what it is:\n{said}')

    def test_the_check_reads_a_table_the_way_it_reads_a_sentence(self):
        pages = [dict(key='b', kind='belief', text='Cities should plant more trees.'),
                 dict(key='c', kind='claim', text='These rules cost money.', standalone='They cost money.'),
                 dict(key='m', kind='media', text='This Is Water'),
                 dict(key='l', kind='linkage')]
        self.assertEqual(S.table_pointers(pages), [('c', 'text', ['These rules']), ('c', 'standalone', ['They cost'])])
        edges = [dict(page='b', section='argument', side='agree', claim='c', text='These rules cost money.'),
                 dict(page='b', section='argument', side='agree', text='It shades the street.'),
                 dict(page='b', section='dispute', text='Whether this is a fact or a value'),
                 dict(page='topic-key', section='rung', text='This is a heading on a topic page.')]
        self.assertEqual(S.row_pointers(pages, edges), ([(1, 'b', 'argument', ['It shades'])], 1))


RUNNER = """
var C = require(process.argv[2]), fs = require('fs');
var texts = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
process.stdout.write(JSON.stringify(texts.map(function (t) { return C.pointers(t); })));
"""


class TestTheBrowserCopy(unittest.TestCase):
    """contribute.js carries the same check, so a contributor sees the hint while typing. It has to agree with the
    one the build runs, or the form would pass wording the build then refuses."""

    def test_the_script_names_the_same_words_as_the_build(self):
        if not shutil.which('node'): raise unittest.SkipTest('node is not on PATH')
        pages, edges = IT.read_csv(CONTENT)
        live = sorted(p['text'] for p in pages if p.get('kind') in S.KINDS and p.get('text'))
        texts = list(POINTS) + STANDS + random.Random(7).sample(live, min(600, len(live)))
        # the tables pass the check, so on their own they would only show both copies agreeing on nothing: take the
        # first word off, and turn each claim's first "the" into "these", so both copies have something to find
        texts += [t.split(' ', 1)[1] for t in texts[-300:] if ' ' in t]
        texts += [t.replace(' the ', ' these ', 1) for t in texts[-600:-300]]
        d = tempfile.mkdtemp(prefix='ise-standalone-')
        try:
            runner, inp = os.path.join(d, 'run.js'), os.path.join(d, 'texts.json')
            with open(runner, 'w', encoding='utf-8') as fh: fh.write(RUNNER)
            with open(inp, 'w', encoding='utf-8') as fh: json.dump(texts, fh)
            r = subprocess.run(['node', runner, JS, inp], capture_output=True, text=True, timeout=120)
            if r.returncode: raise AssertionError('node failed: ' + r.stderr)
            got = json.loads(r.stdout)
        finally:
            shutil.rmtree(d, ignore_errors=True)
        want = [S.pointers(t) for t in texts]
        self.assertGreater(sum(1 for w in want if w), 100, 'the comparison had almost nothing to find')
        for t, g, w in zip(texts, got, want):
            self.assertEqual(g, w, t)

    def test_the_form_shows_the_hint_as_the_claim_is_typed(self):
        with open(JS, encoding='utf-8') as fh: src = fh.read()
        self.assertIn('showWording(wording, text.value)', src)
        self.assertIn('pointers: pointers', src)


class TestIntakeSaysSo(unittest.TestCase):
    """A post whose wording points outside itself is still filed, because a contribution counts from the moment it
    is posted. The pull request and the reply say which words to replace."""

    def test_a_typed_claim_that_points_outside_itself_gets_a_note_naming_the_words(self):
        pages = [dict(key='k', kind='claim', text='These rules cost money.')]
        notes = K.wording_notes(pages, [dict(page='b', section='argument', side='agree', claim='k')])
        self.assertEqual(len(notes), 1)
        self.assertTrue(notes[0].startswith(K.WORDING))
        self.assertIn('"These rules" points', notes[0])

    def test_a_claim_that_stands_alone_gets_no_note(self):
        pages = [dict(key='k', kind='claim', text='A ban on officials owning individual stocks costs money to enforce.')]
        self.assertEqual(K.wording_notes(pages, [dict(page='b', section='argument', side='agree', claim='k')]), [])

    def test_a_row_of_words_is_read_as_well_and_a_question_in_dispute_is_not(self):
        self.assertEqual(len(K.wording_notes([], [dict(page='b', section='definition', text='It means a ban on single stocks.')])), 1)
        self.assertEqual(K.wording_notes([], [dict(page='b', section='dispute', text='Whether this is a fact or a value')]), [])

    def test_both_forms_run_the_check(self):
        with open(os.path.join(HERE, 'intake.py'), encoding='utf-8') as fh: src = fh.read()
        self.assertIn('notes += wording_notes(pages, edges)', src)
        self.assertIn('comment += [x for x in notes if x.startswith(WORDING)]', src)
        with open(os.path.join(HERE, 'outline_file.py'), encoding='utf-8') as fh: src = fh.read()
        self.assertIn('ST.why(page.get(', src)

    def test_the_reason_outline_says_so_on_the_line_that_was_typed(self):
        import outline_read as R, outline_file as F
        t = K.Tables(CONTENT)
        belief = next(p['key'] for p in t.pages if p.get('kind') == 'belief')
        post = f'Page: [{belief}]\n  + These zorblat rules cost quixotic money nobody has counted.\n'
        f = F.file(R.read(post), t, K.Matcher(CONTENT), login='someone', date='2026-12-05', issue=1)
        self.assertEqual(len(f.pages), 1, 'the post was not filed')
        said = [x for notes in f.notes.values() for x in notes if x.startswith('wording: ')]
        self.assertEqual(len(said), 1)
        self.assertIn('"These zorblat" points', said[0])


if __name__ == '__main__':
    unittest.main(verbosity=2)
