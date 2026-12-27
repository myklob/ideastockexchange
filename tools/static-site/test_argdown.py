"""Tests for the Argdown file of each belief (argdown.py, written as argdown/<key>.argdown).

The Reason Outline is built on Argdown and adds labels Argdown's parser stops at, so a tool that opens
Argdown could not open a printout as a map. These hold the file to Argdown's own rules, to the tables it is made from,
and away from every score. Argdown's own parser is not in this repository: what it does with each awkward sentence
below was seen in @argdown/core 1.7.5 and 2.0.3 on 2026-12-25, and is written here as the text the file has to hold.
"""
import ast, json, os, re, shutil, sys, tempfile, unittest
from unittest import mock
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import argdown as A
import ise_tables as IT
import render_site as RS
from test_score_rules import PAGES, EDGES, TOPIC

T = {'c': 'The object is red.', 'r': 'The object looks red.', 'a': 'A colour meter reads the object as white.',
     'u': 'The object is lit by a red light.', 's': 'Things which look red are normally red.',
     'd': 'The colour meter was checked this morning.', 'l': 'If the object looks red, it is red.', 'k': ''}
LISTED = {'c': [('r', None, 1, 'l'), ('a', None, -1, None), (None, 'A reason with no page of its own.', 1, None)],
          'a': [('d', None, 1, None), ('r', None, -1, None)]}
ON_LINK = {'l': [('u', None, -1), ('s', None, 1)]}


def sample(listed=LISTED, on_link=ON_LINK, **more):
    return A.document('c', lambda p: p, T.get, lambda p: listed.get(p, []), lambda l: on_link.get(l, []), **more)


class TheFile(unittest.TestCase):
    def test_a_made_up_belief_reads_as_it_should(self):
        self.assertEqual(sample(head={'title': 'Is it "red"?'}), '''===
title: "Is it \\"red\\"?"
===

[c]: The object is red.
  + <l>: If the object looks red, it is red.
    + [r]: The object looks red.
    _ [u]: The object is lit by a red light.
    + [s]: Things which look red are normally red.
  - [a]: A colour meter reads the object as white.
    + [d]: The colour meter was checked this morning.
    - [r]
  + A reason with no page of its own.
''')
        self.assertEqual(A.faults(sample(head={'title': 'x'})), [])

    def test_a_link_nobody_has_argued_is_a_plain_sign_and_an_argued_one_an_argument(self):
        rows = A.read(sample(on_link={}))
        self.assertEqual([r for r in rows if r[2] == 'step'], [])
        self.assertIn((1, '+', 'claim', 'r', T['r']), rows)
        rows = A.read(sample({'c': [('a', None, -1, 'k')]}, {'k': [('u', None, -1)]}))
        self.assertEqual(rows[1:], [(1, '-', 'step', 'k', None), (2, '+', 'claim', 'a', T['a']), (2, '_', 'claim', 'u', T['u'])],
                         'a linkage page with no words of its own is named and not given any')

    def test_one_linkage_page_behind_two_listings_is_two_arguments(self):
        doc = sample({'c': [('r', None, 1, 'l'), ('a', None, -1, 'l')]})
        self.assertEqual([r[3] for r in A.read(doc) if r[2] == 'step'], ['l', 'l 2'], 'one title would join the two into one argument for and against')
        self.assertEqual(A.faults(doc), [])

    def test_a_circle_of_pages_ends_and_a_claim_has_its_words_once(self):
        doc = sample({'c': [('r', None, 1, None)], 'r': [('c', None, 1, None), ('a', None, 1, None)], 'a': [('r', None, 1, None)]})
        self.assertEqual([(r[0], r[3], bool(r[4])) for r in A.read(doc)], [(0, 'c', True), (1, 'r', True), (2, 'c', False), (2, 'a', True), (3, 'r', False)])
        self.assertEqual(A.faults(doc), [])

    def test_a_long_chain_of_reasons_is_written_whole(self):
        doc = A.document(0, lambda p: f'p{p}', lambda p: f'Claim {p}.', lambda p: [(p + 1, None, 1, None)] if p < 3000 else [], lambda l: [])
        self.assertEqual(len(A.read(doc)), 3001)

    def test_the_top_of_the_file_cannot_be_closed_early_by_what_it_says(self):
        doc = sample(head={'title': 'a === b', 'source': 'https://example.org/?a=b'})
        top = doc.split('\n')[1:3]
        self.assertEqual(doc.count('==='), 2)
        self.assertEqual([json.loads(x.split(': ', 1)[1]) for x in top], ['a === b', 'https://example.org/?a=b'])


class TheWords(unittest.TestCase):
    CASES = {
        'It costs 5% of x & y: "quoted", it\'s (so) and/or 50/50.': None,      # None: nothing to escape
        'The U.S. Senate met at 9:30: no... yes, e.g. in 1.5.2 or a:b:c.': None,
        '- not a list, 1. not one either': None,
        'N.A.S.A. and D.A.R.E. and the U.S.A.': 'N\\.A.S.A. and D\\.A.R.E. and the U.S.A.',
        'He was #1 at C#, [sic] and <b>.': 'He was \\#1 at C\\#, \\[sic\\] and \\<b\\>.',
        'a_b *c* @d {e: f} \\ g': 'a\\_b \\*c\\* \\@d \\{e: f\\} \\\\ g',
        'See http://x.org and ///.': 'See http:\\//x.org and \\/\\//.',
        'Voted :y: and .n. today.': 'Voted \\:y: and \\.n. today.',
        'It said === twice ===.': 'It said \\=== twice \\===.',
        'Two\n  lines \t and a tab.': 'Two lines and a tab.',
    }

    def test_each_awkward_sentence_is_written_as_argdowns_parser_reads_it_back(self):
        for said, want in self.CASES.items():
            self.assertEqual(A.words(said), want or said)

    def test_the_words_come_back_as_they_were(self):
        for said in list(self.CASES) + [T['c']]: self.assertEqual(A.plain(A.words(said)), ' '.join(said.split()))

    def test_a_piece_with_an_escaped_character_inside_it_is_not_read_as_one_piece(self):
        """Argdown reads .name. whole, backslashes and all, so an escape inside one would be shown to the reader."""
        self.assertEqual(A.words('v.a_b.c'), 'v\\.a\\_b.c')


class WhatIsRefused(unittest.TestCase):
    def test_each_way_a_file_can_say_something_else_is_named(self):
        head = '[c]: Red.\n'
        cases = {'pushed in under nothing': head + '    + [r]: Looks red.\n', 'has no mark': head + '  [r]: Looks red.\n',
                 'a second claim at the top': head + '[r]: Looks red.\n', 'has a mark': '+ [c]: Red.\n',
                 'attacks a step where there is none': head + '  _ [r]: Looks red.\n', 'given its words twice': head + '  + [c]: Red.\n',
                 'named before its words': head + '  + [r]\n', 'is there twice': head + '  + <l>\n  - <l>\n',
                 'a character Argdown would act on': head + '  + He was #1.\n', 'no claim': ''}
        for said, doc in cases.items():
            self.assertIn(said, ' / '.join(A.faults(doc)), doc)
        self.assertEqual(A.faults(head), [])


class NoScoreIsInItAndNoScorerReadsIt(unittest.TestCase):
    def imports(self, name):
        with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: tree = ast.parse(fh.read())
        out = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import): out |= {a.name.split('.')[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom): out.add((n.module or '').split('.')[0])
        return out

    def test_the_module_imports_nothing_of_the_sites(self):
        self.assertEqual(self.imports('argdown'), {'json', 're'})

    def test_no_scorer_imports_it(self):
        for name in ('score_reference', 'evidence', 'confidence', 'tally', 'sensitivity', 'reasonrank', 'similarity', 'integrity',
                     'conformance', 'views', 'predictions', 'ise_tables', 'outcome', 'score_rules', 'engagement', 'market', 'marks', 'aif', 'ameliorate'):
            self.assertNotIn('argdown', self.imports(name), f'{name}.py reads the Argdown file')


# the small site of test_score_rules, with a finding against a claim and a reason that has no page of its own
AGAINST = [dict(key='fa', kind='claim', text='Pavement under old street trees needed repair twice as often in one count.', parent='b', etype='statistics', erq='1', erp='100')]
LISTINGS = [dict(page='b', section='evidence', side='disagree', claim='fa'), dict(page='b', section='argument', side='agree', text='Shade slows the traffic on a street.')]


class TheFilesOnTheSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = tempfile.mkdtemp(prefix='argdown-src-')
        IT.write_csv(PAGES + AGAINST, EDGES + LISTINGS, cls.src, topics=TOPIC)
        cls.out = tempfile.mkdtemp(prefix='argdown-out-')
        cls.site = os.path.join(cls.out, 's')
        cls.c, cls.broken = RS.build(cls.src, cls.site)
        cls.files = {}
        for f in os.listdir(os.path.join(cls.site, 'argdown')):
            with open(os.path.join(cls.site, 'argdown', f), encoding='utf-8') as fh: cls.files[f[:-len('.argdown')]] = fh.read()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.src); shutil.rmtree(cls.out)

    def test_every_belief_has_a_sound_file_and_nothing_else_does(self):
        beliefs = {self.c.key[b] for b in self.c.beliefs if b in self.c.key}
        self.assertEqual(set(self.files), beliefs); self.assertTrue(beliefs)
        for key, doc in self.files.items():
            self.assertEqual(A.faults(doc), [], key)
            self.assertEqual(A.read(doc)[0][3], key)
            self.assertIn('source: ' + json.dumps(RS.PUBLIC + 'p/' + key + '.html'), doc)
        self.assertFalse(self.broken, self.broken[:5])

    def test_the_build_refuses_a_file_that_breaks_a_rule(self):
        with mock.patch.object(RS.ARGDOWN, 'faults', lambda doc: ['a made-up fault']), self.assertRaisesRegex(ValueError, r'argdown/.*a made-up fault'):
            RS.build(self.src, os.path.join(self.out, 'refused'))

    def test_a_file_holds_the_words_of_its_claims_and_no_score(self):
        seen = 0
        for key, doc in self.files.items():
            top = doc.split('===\n')[1]
            self.assertEqual(re.findall(r'^(\w+): ', top, re.M), ['title', 'author', 'source', 'pages', 'about', 'left_out', 'selection'], key)
            for _, _, _, title, said in A.read(doc):
                if said is None: continue
                want = self.c.standalone(self.c.tabs[title]) if title else 'Shade slows the traffic on a street.'
                self.assertEqual(A.plain(said), ' '.join(want.split()), key); seen += 1
        self.assertGreater(seen, 5)

    def test_the_file_holds_what_the_page_lists_as_reasons_and_findings(self):
        with open(os.path.join(self.site, 'p', 'b.json'), encoding='utf-8') as fh: page = json.load(fh)
        want = sorted((e['page'] or e['text'], '+' if e['side'] == 'for' else '-') for e in page['entries'] if e['section'] in ('reasons', 'evidence'))
        self.assertIn(('fa', '-'), want); self.assertIn(('Shade slows the traffic on a street.', '+'), want)
        rows, got = A.read(self.files['b']), []
        for i, (depth, mark, kind, title, said) in enumerate(rows):
            if depth != 1: continue
            got.append(((title or A.plain(said)) if kind == 'claim' else rows[i + 1][3], mark))      # an argued link's reason is the first line under it
        self.assertGreaterEqual(len(want), 3); self.assertEqual(sorted(got), want)

    def test_a_reason_on_a_linkage_page_stands_under_the_argument_and_an_interest_nowhere(self):
        rows = A.read(self.files['b'])
        i = next(i for i, r in enumerate(rows) if r[2] == 'step')
        self.assertEqual((rows[i][3], rows[i + 1][3], rows[i + 2][3]), ('l', 'r', 'lr'))
        self.assertEqual((rows[i + 2][0], rows[i + 2][1]), (2, '+'))
        self.assertNotIn('n', {r[3] for r in rows})

    def test_every_title_is_a_page_the_build_wrote(self):
        seen = 0
        for doc in self.files.values():
            for _, _, kind, title, _ in A.read(doc):
                if title is None: continue
                self.assertTrue(os.path.exists(os.path.join(self.site, 'p', title + '.html')), title); seen += 1
        self.assertGreater(seen, 3)

    def test_a_belief_page_names_its_file_for_a_program_and_no_other_page_does(self):
        link = re.compile(r'<link\b[^>]*href="\.\./argdown/([^"]+)\.argdown"'); seen = 0
        for pid, key in self.c.key.items():
            path = os.path.join(self.site, 'p', key + '.html')
            if not os.path.exists(path): continue
            with open(path, encoding='utf-8') as fh: found = link.findall(fh.read())
            self.assertEqual(found, [key] if self.c.kind(pid) == 'belief' else [], key); seen += 1
        self.assertGreater(seen, 3)


if __name__ == '__main__': unittest.main()
