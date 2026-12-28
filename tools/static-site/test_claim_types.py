"""Kinds of claim (claim_types.py): what each kind has to show, how a page's kind is read, and the rule that no score
reads it. The templates under templates/ are written from the same lists, so they are checked here too."""
import json, os, re, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ise_tables as IT
import render_site as RS
import claim_types as CT
import vocab as V

CONTENT = os.path.join(HERE, 'content')


def corpus(rows):
    """A belief with a causal component, a typed one and a reason, so a page of each way of reading is in the tables."""
    pages = [dict(key='b', kind='belief', text='Planting street trees would lower summer temperatures on city blocks.', topic='t'),
             dict(key='c', kind='claim', text='Shade from a mature tree keeps the pavement under it cooler.', parent='b'),
             dict(key='n', kind='claim', text='Cities should plant trees on every block.', parent='b'),
             dict(key='r', kind='claim', text=rows, parent='b')]
    edges = [dict(page='b', section='component', claim='c', extra='type: Causal | lb: Y'),
             dict(page='b', section='component', claim='n', extra='type: Normative | lb: N'),
             dict(page='b', section='argument', side='agree', claim='r')]
    d = tempfile.mkdtemp(prefix='kinds-')
    IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='cities should plant trees')])
    c = RS.Corpus(d, 'x'); c.prov = {'rev': None, 'date': None, 'dirty': False}
    shutil.rmtree(d, ignore_errors=True)
    return c


class TestTheKinds(unittest.TestCase):

    def test_every_question_names_a_kind_a_place_and_a_post_that_exist(self):
        for k in CT.KINDS:
            ids = [q.id for q in CT.questions(k['id'])]
            self.assertEqual(len(ids), len(set(ids)), f'{k["id"]}: two questions share an id')
            for q in CT.questions(k['id']):
                where = f'{k["id"]}.{q.id}'
                self.assertTrue(q.kind in CT.BY_ID or (q.kind == '' and q.files == 'deadline'), f'{where}: no kind {q.kind!r}')
                self.assertIn(q.files, CT.WHERE, f'{where}: filed nowhere')
                if q.post: self.assertIn(q.post, V.BY_ID, f'{where}: {q.post} is not a kind of post')
                self.assertTrue(q.ask.endswith('?') and q.why, f'{where}: a question with no reason it is asked')

    def test_every_scheme_named_is_a_published_scheme(self):
        for k in CT.KINDS:
            for s in k['schemes']: self.assertIn('scheme.' + s, V.BY_ID, f'{k["id"]}: scheme.{s}')

    def test_every_chain_of_questions_ends_at_something_observed_or_something_needed(self):
        """An argument about argument never touches the world: every kind's questions have to reach an empirical claim,
        and every claim's have to reach an interest too, since whether it matters is asked of every claim."""
        for k in CT.KINDS:
            self.assertTrue(CT.reaches(k['id'], 'empirical'), f'{k["id"]} never reaches anything observed')
        for kid in CT.CLAIMS:
            self.assertTrue(CT.reaches(kid, 'interest'), f'{kid} never reaches anything anyone needs')

    def test_whether_a_cause_is_real_is_never_answered_by_whether_its_effect_is_good(self):
        """The owner's question: "x causes y" can be true or not, and separately good or not, and important for given
        things or not. So no question that moves the truth of a claim about the world is answered by a value, a policy,
        an interest or an importance page; those questions sit in the second table, which moves nothing here."""
        for kid in ('empirical', 'causal', 'predictive', 'comparative'):
            bad = [q.id for q in CT.BY_ID[kid]['truth'] if q.kind in ('value', 'policy', 'interest', 'importance')]
            self.assertEqual(bad, [], f'{kid}: a truth question answered by goodness or importance')
        beyond = {q.kind for q in CT.BY_ID['causal']['beyond']}
        self.assertTrue({'value', 'interest', 'policy'} <= beyond, 'the causal template no longer asks whether the effect is good, '
                        'whom it serves, and whether to act')

    def test_every_kind_names_a_template_and_every_template_is_written(self):
        files = CT.template_files()
        for kid in CT.GENERATED:
            self.assertIn(CT.BY_ID[kid]['template'], files)
        for name in ('linkage-evaluation-template.html', 'interest-validity-debate-template.html'):
            self.assertTrue(os.path.exists(os.path.join(CT.TEMPLATES, name)), f'{name}: a kind points at a template that is gone')


class TestReadingAPagesKind(unittest.TestCase):
    CASES = [
        ('Barring members of Congress and the president from owning or trading individual stocks would reduce the use of '
         'public office for private gain.', 'causal'),
        ('Public office should not be usable for private gain.', 'value'),
        ('Senior executive branch officials and their spouses should be barred from holding individual stocks.', 'policy'),
        ('Any registered voter should be able to vote by mail without giving a reason.', 'policy'),
        ('Speaker Nancy Pelosi said in December 2021 that members of Congress should be able to participate in the free-market economy.',
         'empirical'),
        ('Elon Musk said Starship Flight 15 would be the last flight before SpaceX tries to catch an upper stage.', 'empirical'),
        ('Apple will sell a pair of smart glasses before the end of 2027.', 'predictive'),
        ('U.S. inflation, measured by the consumer price index, will be back under 2.5 percent for all of 2027.', 'predictive'),
        ('The criminal conflict-of-interest statute does not apply to the president.', 'legal'),
        ('CODA counts as a film released first on a streaming service.', 'definitional'),
        ('A hot dog is a sandwich.', 'definitional'),
        ('The Beatles are overrated.', 'value'),
        ('Routine cancer screening of healthy adults generally does more harm than good.', 'value'),
        ('Lionel Messi is a better soccer player than Cristiano Ronaldo.', 'comparative'),
        ('78 members of the 117th Congress violated the STOCK Act disclosure deadlines.', 'empirical'),
        ('Every federal ethics statute rests on the principle that public office should not be usable for private gain.', 'empirical'),
        ("Colorado's legislature grew less bipartisan, so breaking up one-party dominance should restore cross-party lawmaking.", 'causal'),
    ]

    def test_each_kind_is_read_from_wording_that_says_it(self):
        bad = [(t[:60], CT.read(t)[0], want) for t, want in self.CASES if CT.read(t)[0] != want]
        self.assertEqual(bad, [])

    def test_the_reader_says_which_words_decided(self):
        self.assertEqual(CT.read(self.CASES[0][0]), ('causal', 'wording', 'would reduce'))
        self.assertEqual(CT.read('Simple life exists on many planets in our galaxy.'), ('empirical', 'default', ''))

    def test_a_quotation_or_a_named_principle_does_not_decide(self):
        self.assertEqual(CT.read('A sign at the door read "Members should be barred from trading" for a week.')[0], 'empirical')
        self.assertNotEqual(CT.read(self.CASES[-2][0])[0], 'value')

    def test_a_type_typed_on_a_component_row_wins_and_normative_is_narrowed_by_wording(self):
        self.assertEqual(CT.read('Public office should not be usable for private gain.', [('component', 'Causal')]),
                         ('causal', 'typed', 'Causal'))
        k, how, words = CT.read('Members should be barred from trading.', [('component', 'Normative')])
        self.assertEqual((k, how), ('policy', 'typed'))
        self.assertIn('should be barred', words)

    def test_how_a_row_uses_a_page_wins_over_its_wording(self):
        self.assertEqual(CT.read('Officials should be barred from trading.', [('evidence', '')]), ('empirical', 'used', 'a finding'))
        self.assertEqual(CT.read('Trust in Congress is higher five years on.', [('prediction', '')])[0], 'predictive')

    def test_every_rule_compiles_and_says_what_it_is(self):
        self.assertEqual(len(CT.COMPILED), len(CT.RULES))
        for kind, means, sample, pats in CT.RULES:
            self.assertIn(kind, CT.CLAIMS)
            self.assertTrue(means and sample and pats)


class TestOnTheSite(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.c = corpus('Shade keeps pavement up to 20 degrees cooler, according to a 2019 survey of city blocks.')

    def test_every_claim_page_names_its_kind_and_how_it_was_read(self):
        got = {}
        for key in ('b', 'c', 'n', 'r'):
            h = RS.render_belief(self.c, self.c.tabs[key])
            m = re.search(r'Kind of claim: <a href="\.\./types\.html#(\w+)">[^<]+</a>(?= ·|</p>)', h)
            self.assertIsNotNone(m, f'{key}: no kind line on the page')
            panel = h[h.find('id="score-how"'):]
            read = re.search(r'How the kind was read: ([^<]+)\.</p>', panel)
            self.assertIsNotNone(read, f'{key}: the Score panel does not say how the kind was read')
            got[key] = (m.group(1), read.group(1).strip())
        self.assertEqual(got['b'][0], 'causal')
        self.assertEqual(got['c'], ('causal', 'typed where a belief lists it as a premise (Causal)'))
        self.assertEqual(got['n'][0], 'policy')
        self.assertTrue(got['n'][1].startswith('typed where a belief lists it as a premise (Normative, read as policy'))
        self.assertEqual(got['r'][0], 'empirical')

    def test_the_kinds_page_has_a_section_for_every_kind_the_kind_lines_link_to(self):
        h = RS.render_types(self.c, 'x')
        for k in CT.KINDS: self.assertRegex(h, rf'<section id="{k["id"]}">', f'no section for {k["id"]}')
        for anchor in ('row', 'reading', 'programs'): self.assertIn(f'id="{anchor}"', h)
        rows = re.findall(r'<table\b[^>]*class="vocab types"', h)
        self.assertGreaterEqual(len(rows), len(CT.KINDS), 'a kind with no table of questions')

    def test_the_page_data_carries_the_kind(self):
        j = RS.page_json(self.c, self.c.tabs['b'])
        self.assertEqual(j['claim_kind'], {'kind': 'causal', 'read': 'wording', 'from': 'would lower'})
        json.dumps(CT.as_json('x'))

    def test_the_kind_moves_no_score(self):
        """No module that computes a number imports the kinds or asks a page's kind. One number may depend on the kind
        by the owner's direction (December 2026): the weight of each factor of a reason in a Score, which the page
        builder looks up by kind and hands to tally.py. Every such weight is 1 until one is tuned, so today the kind
        still moves nothing."""
        for name in ('score_reference', 'evidence', 'confidence', 'tally', 'outcome', 'sensitivity', 'reasonrank', 'similarity',
                     'integrity', 'conformance', 'views', 'predictions', 'publish', 'market', 'ise_tables'):
            with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: src = fh.read()
            self.assertNotRegex(src, r'\bclaim_types\b|\bclaim_kind\b', f'{name}.py reads the kind of a claim')
        with open(os.path.join(HERE, 'claim_types.py'), encoding='utf-8') as fh: src = fh.read()
        self.assertNotRegex(src, r'^\s*(?:import|from)\s+(?:score_reference|evidence|confidence|tally)\b', 'claim_types.py reads a scorer')
        import tally as T
        self.assertEqual(T.BY_KIND, {}, 'a factor weight has been tuned for a kind of question: say so here and on the method page')


class TestTheWorkedExample(unittest.TestCase):
    """The stock-ban page, its rows sorted by hand under the causal questions. The tables only grow, so this checks that
    every row the example names is still a row of that page, never that every row of the page is named."""

    @classmethod
    def setUpClass(cls):
        cls.c = RS.Corpus(CONTENT, 'x'); cls.c.prov = {'rev': None, 'date': None, 'dirty': False}

    def test_every_row_the_example_names_is_a_row_of_the_page(self):
        ex = CT.EXAMPLE
        pid = self.c.tabs[ex['page']]
        rows = {self.c.key[q] for q in self.c.reads.get(pid, set()) if q in self.c.key}
        named = ([r for rs in ex['answers'].values() for r in rs] + [e[0] for e in ex['elsewhere']] + [ex['split'][0]]
                 + [r for _, rs in ex['beside'] for r in rs] + [r for r, _, _ in ex['on_linkage'].values()])
        self.assertGreater(len(named), 40)
        self.assertEqual([r for r in named if r not in rows], [])
        qids = {q.id for q in CT.questions(ex['kind'])}
        self.assertTrue(set(ex['answers']) <= qids and set(ex['open']) <= qids and set(ex['on_linkage']) <= qids)
        self.assertFalse(set(ex['open']) & set(ex['on_linkage']), 'a question cannot be both open and asked')

    def test_a_question_asked_on_a_linkage_page_is_asked_there(self):
        """The example says some questions have been asked on a row's linkage page. That page has to be the row's linkage page
        on the example page, and a row on it has to carry the post of a question a linkage page asks."""
        c, ex = self.c, CT.EXAMPLE
        asked = {q.post for q in CT.questions('linkage') if q.post}; self.assertGreater(len(asked), 3)
        page = c.tabs[ex['page']]
        for qid, (row, linkage, _) in ex['on_linkage'].items():
            uses = [e for e in c.norm_edges if e['page_id'] == page and e.get('claim_id') == c.tabs[row]]
            self.assertTrue(uses, f'{qid}: {row} is not a row of the page')
            self.assertEqual({e.get('link_id') for e in uses}, {c.tabs[linkage]}, f'{qid}: {linkage} is not the linkage page of {row}')
            tagged = [e for e in c.norm_edges if e['page_id'] == c.tabs[linkage] and (e.get('attrs') or {}).get('tag') in asked]
            self.assertTrue(tagged, f'{qid}: nothing on {linkage} answers a question a linkage page asks')

    def test_a_misfiled_row_is_argued_down_here_and_filed_where_its_question_is_asked(self):
        """Each row the example calls misfiled stays on the page with a linkage page of its own, and is also a row of a
        page of the kind its question belongs to, in the section that kind's template files that question in."""
        c, ex = self.c, CT.EXAMPLE
        where = {'cba': ('cba', 'disagree'), 'disagree': ('argument', 'disagree'), 'agree': ('argument', 'agree')}
        page = c.tabs[ex['page']]
        for row, belongs, qid, _, (_, there) in ex['elsewhere']:
            here = [e for e in c.norm_edges if e['page_id'] == page and e.get('claim_id') == c.tabs[row]]
            self.assertTrue(here and all(e.get('link_id') in c.specs for e in here), f'{row}: no linkage page on the example page')
            self.assertEqual(RS.claim_kind(c, c.tabs[there])[0], belongs, f'{there} does not read as {belongs}')
            section, side = where[next(q.files for q in CT.BY_ID[belongs]['truth'] if q.id == qid)]
            filed = [e for e in c.norm_edges if e['page_id'] == c.tabs[there] and e.get('claim_id') == c.tabs[row]
                     and e['section'] == section and e.get('side') == side]
            self.assertTrue(filed, f'{row}: not filed as {section} {side} on {there}')

    def test_the_example_reads_as_sentences(self):
        """A linked row's words carry no closing period, so the sentence around the link supplies it: on the published
        page and in the template alike, no doubled period, no period before a colon, no row run into the next sentence."""
        ex = CT.EXAMPLE
        template = CT.template_files(CT.table_texts())[CT.BY_ID[ex['kind']]['template']]
        for name, h in (('types.html', RS.render_types(self.c, 'x')), ('the causal template', template)):
            i = h.index('Rows that answer a question this kind does not ask')
            part = h[h.rindex('<table', 0, i):h.index('Rows beside the questions', i)]
            self.assertNotRegex(re.sub(r'<[^>]+>', '', part), r'\.\s*[.:]', name)
            for r in [e[0] for e in ex['elsewhere']] + [ex['split'][0]]:
                self.assertRegex(part, rf'p/{re.escape(r)}\.html">[^<]*[^.<]</a>\. [A-Z]', f'{name}: {r}')

    def test_the_example_page_reads_as_the_kind_it_illustrates(self):
        self.assertEqual(RS.claim_kind(self.c, self.c.tabs[CT.EXAMPLE['page']])[0], CT.EXAMPLE['kind'])

    def test_every_kind_names_an_example_page_that_exists(self):
        for k in CT.KINDS:
            if k['example']: self.assertIn(k['example'], self.c.tabs, f'{k["id"]}: example {k["example"]} is not a page')


class TestTheTemplates(unittest.TestCase):

    def test_the_templates_are_what_the_module_writes(self):
        self.assertEqual(CT.write(check=True), [], 'run: python3 tools/static-site/claim_types.py --write')

    def test_no_template_carries_an_em_dash(self):
        for name, text in CT.template_files().items():
            self.assertNotIn('—', text, name)
            self.assertNotIn('href="#"', text, name)


if __name__ == '__main__':
    unittest.main()
