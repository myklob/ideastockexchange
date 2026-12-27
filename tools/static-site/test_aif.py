"""Tests for the argument map of each belief (aif.py, written as aif/<key>.json).

The owner, December 2026, forwarding a note from a builder in the Collaborative Reasoning Tech community: "strengthen
the weak portions of the site and code to better explain and ensure work with collaborative reasoning". The map is the
JSON that AIFdb stores and the mapping tool OVA opens. These hold it to the format's own rules, to the tables it is
made from, and away from every score.
"""
import ast, json, os, re, shutil, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aif
import ise_tables as IT
import render_site as RS
from test_score_rules import PAGES, EDGES, TOPIC

T = {'c': 'The object is red.', 'r': 'The object looks red.', 'a': 'A colour meter reads the object as white.',
     'u': 'The object is illuminated by a red light.', 's': 'Things which look red are normally red.',
     'd': 'The colour meter was calibrated this morning.'}
LISTED = {'c': [('r', None, 1, 'l'), ('a', None, -1, None), (None, 'A reason with no page of its own.', 1, None)],
          'a': [('d', None, 1, None), ('r', None, -1, None)]}
ON_LINK = {'l': [('u', None, -1), ('s', None, 1)]}


def sample(**more):
    return aif.nodeset('c', T.get, lambda p: LISTED.get(p, []), lambda l: ON_LINK.get(l, []), **more)


def graph(ns):
    by = {n['nodeID']: n for n in ns['nodes']}
    return by, [(e['fromID'], e['toID']) for e in ns['edges']]


class TheMap(unittest.TestCase):
    def setUp(self):
        self.ns = sample()
        self.by, self.edges = graph(self.ns)
        self.at = {n['text']: k for k, n in self.by.items() if n['type'] == 'I'}

    def step(self, frm, kind):
        """The step node a claim's node leads into, of the kind asked for."""
        got = [b for a, b in self.edges if a == self.at[frm] and self.by[b]['type'] == kind]
        self.assertTrue(got, f'{frm!r} leads into no {kind}')
        return got

    def test_it_is_sound_by_the_formats_own_rules(self):
        self.assertEqual(aif.faults(self.ns), [])
        self.assertEqual(list(self.ns), ['nodes', 'edges', 'schemefulfillments', 'participants', 'locutions'])
        self.assertEqual((self.ns['participants'], self.ns['locutions']), ([], []))
        for e in self.ns['edges']: self.assertIsNone(e['formEdgeID'])

    def test_a_reason_for_is_an_inference_and_a_reason_against_a_conflict(self):
        root = self.at[T['c']]
        self.assertIn((self.step(T['r'], 'RA')[0], root), self.edges)
        self.assertIn((self.step(T['a'], 'CA')[0], root), self.edges)
        self.assertIn((self.step('A reason with no page of its own.', 'RA')[0], root), self.edges)

    def test_a_claim_has_one_node_however_many_pages_list_it_and_a_step_for_each_listing(self):
        self.assertEqual(sum(1 for n in self.ns['nodes'] if n['text'] == T['r']), 1)
        self.assertEqual(len(self.step(T['r'], 'RA')), 1, 'listed for the claim once')
        self.assertEqual(len(self.step(T['r'], 'CA')), 1, 'and against the colour meter once: a second step from the same node')

    def test_a_reason_on_a_linkage_page_points_at_the_listing_and_not_at_the_claim(self):
        listing = self.step(T['r'], 'RA')[0]
        self.assertIn((self.step(T['u'], 'CA')[0], listing), self.edges, 'an objection to the link is an undercut of the step')
        self.assertIn((self.step(T['s'], 'RA')[0], listing), self.edges, 'a reason for the link supports the step')
        root = self.at[T['c']]
        for words in (T['u'], T['s']):
            for kind in ('RA', 'CA'):
                for s in [b for a, b in self.edges if a == self.at[words] and self.by[b]['type'] == kind]:
                    self.assertNotIn((s, root), self.edges, f'{words!r} was filed as a reason about the claim itself')

    def test_everything_beneath_a_reason_is_in_the_map(self):
        self.assertIn(T['d'], self.at, 'a reason two levels down was left out')

    def test_every_step_names_its_scheme_by_aifdbs_number(self):
        number = {f['nodeID']: f['schemeID'] for f in self.ns['schemefulfillments']}
        steps = [n for n in self.ns['nodes'] if n['type'] != 'I']
        self.assertTrue(steps)
        for n in steps:
            self.assertEqual((n['text'], number[n['nodeID']]),
                             ('Default Inference', '72') if n['type'] == 'RA' else ('Default Conflict', '71'))

    def test_the_same_tables_give_the_same_bytes(self):
        self.assertEqual(aif.dumps(sample()), aif.dumps(sample()))
        self.assertTrue(aif.dumps(self.ns).endswith('\n'))

    def test_a_page_brings_its_address_and_nothing_else_is_added_to_a_node(self):
        ns = sample(url=lambda p: 'https://example.org/p/' + p + '.html', generator={'name': 'test'})
        for n in ns['nodes']:
            self.assertLessEqual(set(n), {'nodeID', 'text', 'type', 'url'})
            self.assertEqual('url' in n, n['type'] == 'I' and n['text'] != 'A reason with no page of its own.')
        self.assertEqual(ns['generator'], {'name': 'test'})
        self.assertEqual(aif.faults(ns), [])

    def test_a_circle_of_pages_ends(self):
        ring = {'c': [('r', None, 1, None)], 'r': [('c', None, 1, None)]}
        ns = aif.nodeset('c', T.get, lambda p: ring.get(p, []), lambda l: [])
        self.assertEqual(sum(1 for n in ns['nodes'] if n['type'] == 'I'), 2)
        self.assertEqual(aif.faults(ns), [])


class WhatIsRefused(unittest.TestCase):
    def broken(self, change):
        ns = json.loads(aif.dumps(sample()))
        change(ns)
        return ' / '.join(aif.faults(ns))

    def test_a_sound_map_has_no_fault(self):
        self.assertEqual(self.broken(lambda ns: None), '')

    def test_each_way_a_map_can_be_unreadable_is_named(self):
        cases = {
            'is missing': lambda ns: ns.pop('participants'),
            'wrong reader': lambda ns: ns.update(OVA={}),
            'not a string of digits': lambda ns: ns['nodes'][0].update(nodeID='claim-1'),
            'property x': lambda ns: ns['nodes'][0].update(x=10),
            'has type': lambda ns: ns['nodes'][0].update(type='PA'),
            'has no text': lambda ns: ns['nodes'][0].update(text=' '),
            'is there twice': lambda ns: ns['nodes'].append(dict(ns['nodes'][0])),
            'joins two claims': lambda ns: ns['edges'].append({'edgeID': '99', 'fromID': '2', 'toID': '1', 'formEdgeID': None}),
            'not there': lambda ns: ns['edges'].append({'edgeID': '99', 'fromID': '2', 'toID': '999', 'formEdgeID': None}),
            'not one': lambda ns: ns['edges'].append({'edgeID': '99', 'fromID': '3', 'toID': '2', 'formEdgeID': None}),
            'exactly one claim': lambda ns: ns['edges'].append({'edgeID': '99', 'fromID': '1', 'toID': '3', 'formEdgeID': None}),
            'names no scheme': lambda ns: ns['schemefulfillments'].pop(),
            'an empty map': lambda ns: (ns['nodes'].clear(), ns['edges'].clear(), ns['schemefulfillments'].clear()),
        }
        ns = sample()
        self.assertEqual((ns['nodes'][0]['type'], ns['nodes'][1]['type'], ns['nodes'][2]['type']), ('I', 'I', 'RA'),
                         'the cases above name nodes 1, 2 and 3 by what they are')
        for said, change in cases.items():
            self.assertIn(said, self.broken(change), said)


class NoScoreIsInIt(unittest.TestCase):
    def imports(self, name):
        with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: tree = ast.parse(fh.read())
        out = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import): out |= {a.name.split('.')[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom): out.add((n.module or '').split('.')[0])
        return out

    def test_the_module_imports_nothing_of_the_sites(self):
        self.assertEqual(self.imports('aif'), {'json'})

    def test_no_scorer_imports_it(self):
        for name in ('score_reference', 'evidence', 'confidence', 'tally', 'sensitivity', 'reasonrank', 'similarity', 'integrity',
                     'conformance', 'views', 'predictions', 'ise_tables', 'outcome', 'score_rules', 'engagement', 'market', 'marks'):
            self.assertNotIn('aif', self.imports(name), f'{name}.py reads the argument map')

    def test_no_number_is_in_the_graph(self):
        for n in sample(url=lambda p: 'https://example.org/' + p)['nodes']:
            for v in n.values(): self.assertIsInstance(v, str)


class TheFilesOnTheSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = tempfile.mkdtemp(prefix='aif-src-')
        IT.write_csv(PAGES, EDGES, cls.src, topics=TOPIC)
        cls.out = tempfile.mkdtemp(prefix='aif-out-')
        cls.site = os.path.join(cls.out, 's')
        cls.c, cls.broken = RS.build(cls.src, cls.site)
        cls.maps = {}
        for f in os.listdir(os.path.join(cls.site, 'aif')):
            with open(os.path.join(cls.site, 'aif', f), encoding='utf-8') as fh: cls.maps[f[:-5]] = json.load(fh)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.src); shutil.rmtree(cls.out)

    def test_every_belief_has_a_sound_map_and_nothing_else_does(self):
        beliefs = {self.c.key[b] for b in self.c.beliefs if b in self.c.key}
        self.assertEqual(set(self.maps), beliefs)
        self.assertTrue(beliefs)
        for key, ns in self.maps.items():
            self.assertEqual(aif.faults(ns), [], key)
            self.assertEqual(ns['nodes'][0]['text'], self.c.standalone(self.c.tabs[key]), key)
        self.assertFalse(self.broken, self.broken[:5])

    def test_the_map_holds_what_the_page_lists_as_reasons_and_findings(self):
        ns = self.maps['b']; by, edges = graph(ns)
        with open(os.path.join(self.site, 'p', 'b.json'), encoding='utf-8') as fh: page = json.load(fh)
        listed = [e for e in page['entries'] if e['section'] in ('reasons', 'evidence')]
        self.assertGreaterEqual(len(listed), 3)
        into_root = [a for a, b in edges if b == '1']
        self.assertEqual(sorted(by[a]['type'] for a in into_root), sorted('RA' if e['side'] == 'for' else 'CA' for e in listed))
        said = {by[a]['text'] for s in into_root for a, b in edges if b == s and by[a]['type'] == 'I'}
        self.assertEqual(said, {e['text'] for e in listed})

    def test_a_reason_on_a_linkage_page_is_in_the_map_pointing_at_its_listing(self):
        ns = self.maps['b']; by, edges = graph(ns)
        text = {p['key']: p['text'] for p in PAGES}
        node = {n['text']: k for k, n in by.items() if n['type'] == 'I'}
        listing = next(b for a, b in edges if a == node[text['r']] and (b, '1') in edges)
        steps = [b for a, b in edges if a == node[text['lr']]]
        self.assertEqual(len(steps), 1)
        self.assertEqual((by[steps[0]]['type'], (steps[0], listing) in edges), ('RA', True))
        self.assertNotIn(text['l'], node, 'the linkage page itself is the step, not a claim in the map')
        self.assertNotIn(text['n'], node, 'an interest is no part of the argument map')

    def test_a_claim_in_the_map_names_the_page_it_came_from_and_the_page_is_there(self):
        seen = 0
        for ns in self.maps.values():
            for n in ns['nodes']:
                if n['type'] != 'I': continue
                self.assertTrue(n['url'].startswith(RS.PUBLIC + 'p/'), n)
                self.assertTrue(os.path.exists(os.path.join(self.site, 'p', n['url'][len(RS.PUBLIC) + 2:])), n['url'])
                seen += 1
        self.assertGreater(seen, 3)

    def test_a_belief_page_names_its_map_for_a_program_and_no_other_page_does(self):
        link = re.compile(r'<link\b[^>]*href="\.\./aif/([^"]+)\.json"')
        for pid, key in self.c.key.items():
            path = os.path.join(self.site, 'p', key + '.html')
            if not os.path.exists(path): continue
            with open(path, encoding='utf-8') as fh: found = link.findall(fh.read())
            self.assertEqual(found, [key] if self.c.kind(pid) == 'belief' else [], key)

    def test_a_helping_argument_supports_the_listing_that_needs_it(self):
        src = tempfile.mkdtemp(prefix='aif-help-')
        l = next(e['link'] for e in EDGES if e['page'] == 'b' and e.get('link'))
        words = 'A thing seen in plain daylight is usually as it looks.'
        IT.write_csv(PAGES + [dict(key='needed', kind='claim', text=words, parent=l)],
                     EDGES + [dict(page=l, section='assumption', side='agree', claim='needed')], src, topics=TOPIC)
        c = RS.Corpus(src, 'x'); shutil.rmtree(src)
        ns = RS.aif_map(c, c.tabs['b']); by, edges = graph(ns)
        self.assertEqual(aif.faults(ns), [])
        node = next(k for k, n in by.items() if n['text'] == words)
        step = next(b for a, b in edges if a == node)
        listing = next(b for a, b in edges if a == step)
        self.assertEqual(by[step]['type'], 'RA')
        self.assertIn((listing, '1'), edges)

if __name__ == '__main__': unittest.main()
