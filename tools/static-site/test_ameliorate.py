"""Tests for the topic file of each belief (ameliorate.py, written as ameliorate/<key>.json).

The owner, December 2026, of six other projects: "search these projects for ways we could integrate our efforts, merge,
share resources, share code, get our APIs to do stuff together". The file is what Ameliorate's playground opens under
More, Topic, Upload. These hold it to that tool's own limits, to the tables it is made from, and away from every score.
"""
import ast, copy, json, os, re, shutil, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ameliorate as A
import ise_tables as IT
import render_site as RS
from test_score_rules import PAGES, EDGES, TOPIC

LISTED = {None: [('a', 'Speeding cars hit two people on this street last year.', 1), ('b', 'A speed bump slows ambulances as well as cars.', -1)],
          'a': [('c', 'The police log records both collisions.', 1)], 'b': [('d', 'The fire station is across town.', -1)],
          'c': [('a', 'Speeding cars hit two people on this street last year.', 1)]}
LONG = 'The bump is put on the downhill side only, ' + 'and the uphill side is left as it is, ' * 8 + 'so ambulances climb at speed.'
PARTS = [('benefit', None, 'Cars slow down before the corner.'), ('detriment', None, 'Drivers take longer to get home.'),
         ('obstacle', None, 'The street is a bus route.'), ('mitigation', 'm', LONG)]


def sample(action=True, listed=LISTED):
    return A.topic('sample', 'The town should put a speed bump on the hill.', action, lambda p: listed.get(p, []), PARTS,
                   url=lambda p: 'https://example.org/' + (p or 'root'))


def parts(t):
    st = t['diagram']['state']
    return {n['id']: n for n in st['nodes']}, st['edges']


def joins(t):
    by, edges = parts(t)
    return {(by[e['sourceId']]['data']['text'], e['type'], by[e['targetId']]['data']['text']) for e in edges}


class TheFile(unittest.TestCase):
    def test_it_is_sound_and_carries_the_versions_it_was_read_at(self):
        for action in (True, False): self.assertEqual(A.faults(sample(action)), [])
        self.assertEqual({k: v['version'] for k, v in sample().items()}, {'topic': 1, 'diagram': 28, 'views': 3})

    def test_a_belief_that_says_what_to_do_is_a_solution_and_any_other_a_node_named_belief(self):
        for action, kind, named in ((True, 'solution', None), (False, 'custom', 'Belief')):
            n = sample(action)['diagram']['state']['nodes'][0]
            self.assertEqual((n['type'], n['data']['customType']), (kind, named))
        self.assertEqual({e['type'] for e in sample(False)['diagram']['state']['edges']}, {'relatesTo', 'supports', 'critiques'},
                         'a belief about what is so causes nothing')

    def test_costs_benefits_and_reasons_join_the_belief_the_way_that_tool_joins_them(self):
        root = 'The town should put a speed bump on the hill.'; got = joins(sample())
        self.assertIn((root, 'causes', 'Cars slow down before the corner.'), got)
        self.assertIn((root, 'causes', 'Drivers take longer to get home.'), got)
        self.assertIn(('The street is a bus route.', 'impedes', root), got)
        claim = f'"{root}" is an important Solution in this topic'
        self.assertIn((LISTED[None][0][1], 'supports', claim), got)
        self.assertIn((LISTED[None][1][1], 'critiques', claim), got)
        self.assertIn((LISTED['b'][0][1], 'critiques', LISTED[None][1][1]), got)

    def test_a_long_sentence_is_cut_at_a_word_and_stands_whole_in_the_notes_with_its_address(self):
        n = next(n for n in sample()['diagram']['state']['nodes'] if n['type'] == 'mitigation')['data']
        self.assertLessEqual(len(n['text']), A.TEXT); self.assertTrue(n['text'].endswith('...'))
        self.assertTrue(LONG.startswith(n['text'][:-3])); self.assertIn(LONG[len(n['text']) - 3], ' ,', 'cut inside a word')
        self.assertEqual(n['notes'], LONG + '\n\n' + A.signed(LONG, 'https://example.org/m')); self.assertIn(': https://example.org/m (keep this line: ', n['notes'])

    def test_a_circle_of_pages_ends_and_reasons_stop_three_steps_down(self):
        circle = {None: [('a', 'One.', 1)], 'a': [('b', 'Two.', 1)], 'b': [('a', 'One.', 1)]}
        t = sample(listed=circle); self.assertEqual(A.faults(t), [])
        self.assertEqual(sum(n['type'] == 'support' for n in t['diagram']['state']['nodes']), 3)
        deep = {None: [('s1', 'Step 1.', 1)], **{f's{i}': [(f's{i + 1}', f'Step {i + 1}.', 1)] for i in range(1, 9)}}
        said = [n['data']['text'] for n in sample(listed=deep)['diagram']['state']['nodes'] if n['type'] == 'support']
        self.assertEqual(said, ['Step 1.', 'Step 2.', 'Step 3.'])

    def test_the_same_tables_give_the_same_bytes(self):
        self.assertEqual(A.dumps(sample()), A.dumps(sample()))

    def test_both_views_are_there_and_the_first_is_picked(self):
        v = sample()['views']['state']
        self.assertEqual([x['title'] for x in v['views']], [A.COSTS, A.REASONS])
        self.assertEqual(v['selectedViewId'], v['views'][0]['id'])

    def test_each_way_a_file_can_be_refused_is_named(self):
        def broken(change):
            t = copy.deepcopy(sample()); change(t['diagram']['state'], t); return A.faults(t)
        for change in (lambda s, t: s['nodes'][0]['data'].update(text='x' * 201), lambda s, t: s['nodes'][0]['data'].update(text=' '),
                       lambda s, t: s['nodes'][0].update(id='7'), lambda s, t: s['nodes'][1].update(type='premise'),
                       lambda s, t: s['nodes'][1].update(id=s['nodes'][0]['id']), lambda s, t: s['nodes'][1]['data'].update(customType='type 2'),
                       lambda s, t: s['nodes'][1]['data'].update(notes='x' * 10001), lambda s, t: s['edges'][0].update(type='proves'),
                       lambda s, t: s['edges'][0].update(targetId='gone'), lambda s, t: s['edges'][-1]['data'].pop('arguedDiagramPartId'),
                       lambda s, t: s['userScores'].update({'someone': {}}), lambda s, t: t.pop('views')):
            self.assertTrue(broken(change))


class NoScoreIsInItAndNoScorerReadsIt(unittest.TestCase):
    def imports(self, name):
        with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: tree = ast.parse(fh.read())
        out = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import): out |= {a.name.split('.')[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom): out.add((n.module or '').split('.')[0])
        return out

    def test_the_module_imports_nothing_of_the_sites(self):
        self.assertEqual(self.imports('ameliorate'), {'json', 're', 'uuid'})

    def test_no_scorer_imports_it(self):
        for name in ('score_reference', 'evidence', 'confidence', 'tally', 'sensitivity', 'reasonrank', 'similarity', 'integrity',
                     'conformance', 'views', 'predictions', 'ise_tables', 'outcome', 'score_rules', 'engagement', 'market', 'marks', 'aif'):
            self.assertNotIn('ameliorate', self.imports(name), f'{name}.py reads the topic file')


class TheFilesOnTheSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = tempfile.mkdtemp(prefix='amel-src-')
        more = [dict(EDGES[0], page='b', section='cba', side='agree', child='', text='Fewer people are hurt.'),
                dict(EDGES[0], page='b', section='cba', side='disagree', child='', text='The town pays for it.')]
        blank = {k: '' for k in EDGES[0]}
        more = [dict(blank, **{k: r[k] for k in ('page', 'section', 'side', 'child', 'text') if k in r}) for r in more]
        IT.write_csv(PAGES, EDGES + more, cls.src, topics=TOPIC)
        cls.out = tempfile.mkdtemp(prefix='amel-out-')
        cls.site = os.path.join(cls.out, 's')
        cls.c, cls.broken = RS.build(cls.src, cls.site)
        cls.files = {}
        for f in os.listdir(os.path.join(cls.site, 'ameliorate')):
            with open(os.path.join(cls.site, 'ameliorate', f), encoding='utf-8') as fh: cls.files[f[:-5]] = json.load(fh)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.src); shutil.rmtree(cls.out)

    def test_every_belief_has_a_sound_file_and_nothing_else_does(self):
        beliefs = {self.c.key[b] for b in self.c.beliefs if b in self.c.key}
        self.assertEqual(set(self.files), beliefs); self.assertTrue(beliefs)
        for key, t in self.files.items():
            self.assertEqual(A.faults(t), [], key)
            self.assertIn(RS.PUBLIC + 'p/' + key + '.html', t['topic']['state']['topic']['description'])
        self.assertFalse(self.broken, self.broken[:5])

    def test_the_file_holds_what_the_page_lists_on_each_side(self):
        by, edges = parts(self.files['b'])
        claim = next(i for i, n in by.items() if n['type'] == 'rootClaim')
        got = {(by[e['sourceId']]['data']['text'], e['type']) for e in edges if e['targetId'] == claim}
        with open(os.path.join(self.site, 'p', 'b.json'), encoding='utf-8') as fh: page = json.load(fh)
        want = {(A.short(e['text']), 'supports' if e['side'] == 'for' else 'critiques') for e in page['entries'] if e['section'] in ('reasons', 'evidence')}
        self.assertGreaterEqual(len(want), 3); self.assertEqual(got, want)
        kinds = {n['data']['text']: n['type'] for n in by.values()}
        self.assertEqual(kinds.get('Fewer people are hurt.'), 'benefit'); self.assertEqual(kinds.get('The town pays for it.'), 'detriment')

    def test_every_address_in_a_file_is_a_page_the_build_wrote(self):
        seen = 0
        for t in self.files.values():
            for n in t['diagram']['state']['nodes']:
                for at in re.findall(r'https://\S+', n['data']['notes']):
                    if not at.startswith(RS.PUBLIC + 'p/'): continue
                    self.assertTrue(os.path.exists(os.path.join(self.site, 'p', at[len(RS.PUBLIC) + 2:])), at); seen += 1
        self.assertGreater(seen, 3)

    def test_a_belief_page_names_its_file_for_a_program_and_no_other_page_does(self):
        link = re.compile(r'<link\b[^>]*href="\.\./ameliorate/([^"]+)\.json"'); seen = 0
        for pid, key in self.c.key.items():
            path = os.path.join(self.site, 'p', key + '.html')
            if not os.path.exists(path): continue
            with open(path, encoding='utf-8') as fh: found = link.findall(fh.read())
            self.assertEqual(found, [key] if self.c.kind(pid) == 'belief' else [], key); seen += 1
        self.assertGreater(seen, 1)


if __name__ == '__main__': unittest.main()
