"""Tests for bringing an Ameliorate topic in as a Reason Outline (bring.js, on outline.html#ameliorate).

A belief goes out as a topic file (ameliorate.py). Whoever worked on it there downloads it and chooses it on the outline
page, and what comes back is an outline they word and post. So the lines have to read without a stop, file where they
were drawn, leave out everything this site already lists, and say what was left behind. Ameliorate gives every box and
line a new id when it opens a file, so each topic here is given new ids the same way before it is brought back.
"""
import copy, json, os, re, shutil, subprocess, sys, tempfile, unittest, uuid
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ameliorate as A
import intake as K
import ise_tables as IT
import outline_file as F
import outline_read as R
import render_site as RS

JS = os.path.join(HERE, 'bring.js')
RUNNER = ("var B = require(process.argv[2]), job = JSON.parse(require('fs').readFileSync(process.argv[3], 'utf8'));"
          "process.stdout.write(JSON.stringify({here: B.HERE, got: job.map(function (t) { var g = B.outline(t); g.said = B.said(g); return g; })}));")


def bring(topics):
    d = tempfile.mkdtemp(prefix='bring-')
    try:
        run, job = os.path.join(d, 'run.js'), os.path.join(d, 'job.json')
        with open(run, 'w', encoding='utf-8') as fh: fh.write(RUNNER)
        with open(job, 'w', encoding='utf-8') as fh: json.dump(topics, fh)
        r = subprocess.run(['node', run, JS, job], capture_output=True, text=True, timeout=120)
        if r.returncode: raise AssertionError('node failed: ' + r.stderr)
        return json.loads(r.stdout)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def reopened(t):
    """The topic as Ameliorate writes it after opening it: every node and edge under a new id, their notes kept."""
    words = json.dumps(t['diagram'])
    for p in t['diagram']['state']['nodes'] + t['diagram']['state']['edges']: words = words.replace(p['id'], str(uuid.uuid4()))
    return dict(t, diagram=json.loads(words))


class Topic:
    """A topic file drawn on: boxes and lines added the way a person adds them there."""
    def __init__(self, t=None):
        self.t = copy.deepcopy(t) if t else {'topic': {'state': {'topic': {'description': ''}}, 'version': 1},
                                             'diagram': {'state': {'nodes': [], 'edges': [], 'userScores': {}}, 'version': 28},
                                             'views': {'state': {'views': []}, 'version': 3}}
        self.st = self.t['diagram']['state']

    def box(self, kind, text, notes='', argued=None, custom=None):
        data = {'customType': custom, 'text': text, 'notes': notes}
        if argued: data['arguedDiagramPartId'] = argued
        self.st['nodes'].append({'id': str(uuid.uuid4()), 'type': kind, 'data': data})
        return self.st['nodes'][-1]['id']

    def line(self, kind, a, b):
        self.st['edges'].append({'id': str(uuid.uuid4()), 'type': kind, 'sourceId': a, 'targetId': b, 'data': {'customLabel': None, 'notes': ''}})
        return self.st['edges'][-1]['id']

    def find(self, words): return next(n['id'] for n in self.st['nodes'] if n['data']['text'].startswith(words))

    def argue(self, part, kind, text, notes=''):
        """A support or a critique of a box or a line, under its root claim, which is drawn when it has none."""
        root = next((n['id'] for n in self.st['nodes'] if n['type'] == 'rootClaim' and n['data'].get('arguedDiagramPartId') == part), None)
        root = root or self.box('rootClaim', 'claims this matters here', argued=part)
        n = self.box(kind, text, notes, argued=part)
        self.line({'support': 'supports', 'critique': 'critiques'}[kind], n, root)
        return n


def tables():
    pages = [dict(key='a', kind='belief', text='Cities should plant more trees.', topic='t'),
             dict(key='r1', kind='claim', text='Trees cool the streets beneath them.', parent='a'),
             dict(key='r2', kind='claim', text='Trees cost money to water and prune.', parent='a'),
             dict(key='r3', kind='claim', text='Shaded asphalt lasts longer between repairs.', parent='r1'),
             dict(key='e1', kind='claim', text='Shaded streets measured cooler than bare ones in a 2020 survey.', parent='a'),
             dict(key='k1', kind='claim', text='Cooler streets reduce heat illness.', parent='a'),
             dict(key='o1', kind='claim', text='Power lines run over most streets.', parent='a')]
    edges = [dict(page='a', section='argument', side='agree', claim='r1'), dict(page='a', section='argument', side='disagree', claim='r2'),
             dict(page='r1', section='argument', side='agree', claim='r3'), dict(page='r2', section='argument', side='disagree', claim='r3'),
             dict(page='a', section='evidence', side='agree', claim='e1', source='City survey, 2020'),
             dict(page='a', section='cba', side='agree', claim='k1', category='cases', magnitude='10'),
             dict(page='a', section='obstacle', side='disagree', claim='o1'), dict(page='a', section='compromise', text='Plant short trees under power lines.')]
    return pages, edges


class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not shutil.which('node'): raise unittest.SkipTest('node is not on PATH')
        cls.content = tempfile.mkdtemp(prefix='bring-src-')
        pages, edges = tables()
        IT.write_csv(pages, edges, cls.content, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='more trees')])
        cls.c = RS.Corpus(cls.content, 'x')
        cls.c.prov = {'rev': None, 'date': None, 'dirty': False}
        cls.sent = RS.ameliorate_topic(cls.c, cls.c.tabs['a'])

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.content, ignore_errors=True)

    def filed(self, text):
        """What an outline adds to the tables: its new rows as (page, section, side, words), after reading it with no stop."""
        post = R.read(text)
        self.assertEqual([m.text for m in post.stops], [], text)
        t = K.Tables(self.content)
        got = F.file(post, t, login='somebody', date='2026-12-25')
        self.assertEqual([m.text for m in got.stops], [], text)
        self.assertEqual([str(x) for x in got.corrections], [], 'words the site already has were read as a correction')
        said = {p['key']: p.get('text', '') for p in t.pages}
        return {(e['page'], e['section'], e.get('side') or '', said.get(e.get('claim'), '') or e.get('text', '')) for e in got.edges}, got, t


class WhatThisSiteAlreadyHasIsNotSentBack(Case):
    def test_every_belief_goes_out_and_comes_back_adding_nothing(self):
        c = RS.Corpus(os.path.join(HERE, 'content'), 'x')
        topics = [reopened(RS.ameliorate_topic(c, b)) for b in c.beliefs]
        self.assertTrue(topics)
        for b, g in zip(c.beliefs, bring(topics)['got']):
            self.assertEqual((g['text'], g['added'], g['held'], g['fault']), ('', 0, 0, ''), c.key[b])
            self.assertTrue(g['said'].startswith('Nothing new'), g['said'])

    def test_both_files_name_a_listed_line_in_the_same_words(self):
        self.assertEqual(bring([])['here'], A.HERE)

    def test_only_what_was_added_there_comes_back_and_each_line_is_filed_where_it_was_drawn(self):
        t = Topic(reopened(self.sent)); root = t.find('Cities should')
        t.argue(root, 'support', 'Trees raise the value of nearby homes')
        deep = t.box('critique', 'Tree roots crack the asphalt they shade.', argued=root); t.line('critiques', deep, t.find('Shaded asphalt'))
        cost = t.box('detriment', 'fallen leaves block storm drains'); t.line('causes', root, cost)
        t.argue(t.find('Cooler streets'), 'critique', 'Most heat illness happens indoors.')
        g = bring([reopened(t.t)])['got'][0]
        self.assertEqual((g['fault'], g['added'], g['held']), ('', 4, 0), g['text'])
        rows, got, _ = self.filed(g['text'])
        self.assertEqual(rows, {('a', 'argument', 'agree', 'Trees raise the value of nearby homes.'), ('r3', 'argument', 'disagree', 'Tree roots crack the asphalt they shade.'),
                                ('a', 'cba', 'disagree', 'Fallen leaves block storm drains.'), ('k1', 'argument', 'disagree', 'Most heat illness happens indoors.')})
        self.assertEqual(len(got.pages), 4)

    def test_a_claim_listed_in_two_places_keeps_what_was_added_under_each(self):
        t = Topic(reopened(self.sent)); twice = [n['id'] for n in t.st['nodes'] if n['data']['text'].startswith('Shaded asphalt')]
        self.assertEqual(len(twice), 2)
        for n, words in zip(twice, ('Shade slows the oxidation of asphalt.', 'Repair crews count shaded blocks separately.')): t.line('supports', t.box('support', words), n)
        rows, _, _ = self.filed(bring([t.t])['got'][0]['text'])
        self.assertEqual(rows, {('r3', 'argument', 'agree', 'Shade slows the oxidation of asphalt.'), ('r3', 'argument', 'agree', 'Repair crews count shaded blocks separately.')})

    def test_a_claim_of_this_site_drawn_to_a_new_place_is_listed_there_by_its_key(self):
        t = Topic(reopened(self.sent)); home = next(n for n in t.st['nodes'] if n['data']['text'].startswith('Power lines'))
        t.argue(t.find('Cooler streets'), 'critique', home['data']['text'], notes=home['data']['notes'])
        rows, got, _ = self.filed(bring([t.t])['got'][0]['text'])
        self.assertEqual(rows, {('k1', 'argument', 'disagree', 'Power lines run over most streets.')})
        self.assertEqual(got.pages, [], 'the claim has a page already')

    def test_a_claim_the_page_lists_already_is_held_back_and_says_so(self):
        t = Topic(reopened(self.sent)); home = next(n for n in t.st['nodes'] if n['data']['text'].startswith('Power lines'))
        t.argue(t.find('Cities should'), 'critique', home['data']['text'], notes=home['data']['notes'])
        g = bring([t.t])['got'][0]
        self.assertEqual((g['added'], g['held']), (0, 1)); self.assertIn('// Listed on this page already: Power lines run over most streets.', g['text'])

    def test_an_argument_about_a_line_is_filed_on_that_rows_linkage_page(self):
        t = Topic(reopened(self.sent)); root, gain = t.find('Cities should'), t.find('Cooler streets')
        tie = next(e['id'] for e in t.st['edges'] if (e['sourceId'], e['targetId']) == (root, gain))
        t.argue(tie, 'critique', 'Heat illness fell in cities that planted no trees.')
        g = bring([t.t])['got'][0]
        rows, got, tabs = self.filed(g['text'])
        self.assertEqual(g['added'], 1); self.assertEqual(len(rows), 1, rows)
        page, section, side, words = next(iter(rows))
        self.assertEqual((section, side, words), ('argument', 'disagree', 'Heat illness fell in cities that planted no trees.'))
        link = next(p for p in tabs.pages if p['key'] == page)
        self.assertEqual((link['kind'], link['x'], link['y']), ('linkage', 'k1', 'a'))
        self.assertEqual(sum(e.get('claim') == 'k1' and e['page'] == 'a' for e in tabs.edges), 1, 'the benefit was listed a second time')

    def test_what_is_added_under_a_line_with_no_page_is_said_and_not_filed(self):
        t = Topic(reopened(self.sent)); t.argue(t.find('Plant short trees'), 'critique', 'Short trees give little shade.')
        g = bring([t.t])['got'][0]
        self.assertEqual((g['added'], g['held']), (0, 1)); self.assertIn('Short trees give little shade.', g['text'])
        self.assertEqual(self.filed('Page: [a]\n' + g['text'])[0], set())


class ATopicFromSomewhereElse(Case):
    def setUp(self):
        self.t = t = Topic()
        self.root = t.box('solution', 'the town should put a speed bump on the hill', notes='Raised at the March meeting.')
        self.problem = t.box('problem', 'cars going too fast'); t.line('addresses', self.root, self.problem)
        self.part = t.box('solutionComponent', 'a rubber bump'); t.line('has', self.root, self.part)
        self.gain = t.box('benefit', 'Cars slow down before the corner.'); t.line('causes', self.part, self.gain)
        self.then = t.box('benefit', 'Fewer people are hit at the corner.'); t.line('causes', self.gain, self.then)
        self.loss = t.box('detriment', 'Ambulances take longer to climb the hill.', notes='Fire service report: https://example.org/times.'); t.line('causes', self.root, self.loss)
        t.line('impedes', t.box('obstacle', 'The street is a bus route.'), self.root)
        t.line('mitigates', t.box('mitigation', 'Put the bump on the downhill side only.'), self.loss)
        self.why = t.argue(self.root, 'support', 'Two people were hit there last year.', notes='https://example.org/log')
        t.line('critiques', t.box('critique', 'Neither driver was speeding.'), self.why)
        fact = t.box('fact', 'The posted limit is 25 miles an hour.'); t.line('relevantFor', fact, self.root)
        t.line('sourceOf', t.box('source', 'Town traffic manual', notes='https://example.org/manual'), fact)
        t.box('question', 'What do the traffic counts say?')

    def test_each_box_is_filed_as_what_it_is_there(self):
        g = bring([self.t.t])['got'][0]
        rows, got, tabs = self.filed(g['text'])
        new = {p['text']: p['key'] for p in got.pages}
        b, why = new['The town should put a speed bump on the hill.'], new['Two people were hit there last year.']
        self.assertEqual(rows, {(b, 'cba', 'agree', 'Cars slow down before the corner.'), (b, 'cba', 'agree', 'Fewer people are hit at the corner.'),
                                (b, 'cba', 'disagree', 'Ambulances take longer to climb the hill.'), (b, 'obstacle', 'agree', 'The street is a bus route.'),
                                (b, 'compromise', '', 'Put the bump on the downhill side only.'), (b, 'argument', 'agree', 'Two people were hit there last year.'),
                                (why, 'argument', 'disagree', 'Neither driver was speeding.')})
        self.assertEqual(g['added'], len(rows) + 1, 'the count the page gives is the rows and the belief')
        at = {next(p['text'] for p in tabs.pages if p['key'] == e['claim']): IT.parse_extra(e['extra']).get('url') for e in got.edges if e.get('claim')}
        self.assertEqual(at['Two people were hit there last year.'], 'https://example.org/log')
        self.assertEqual(at['Ambulances take longer to climb the hill.'], 'https://example.org/times')

    def test_a_fact_waits_for_a_side_and_files_with_its_source_once_the_slashes_go(self):
        g = bring([self.t.t])['got'][0]
        held = [x for x in g['text'].split('\n') if re.match(r'\s*// (\+ Evidence|  Source|  Address)', x)]
        self.assertEqual(len(held), 3, g['text']); self.assertIn('two slashes', g['said'])
        rows, got, _ = self.filed(re.sub(r'(?m)^(\s*)// (\+ Evidence|  Source|  Address)', r'\1\2', g['text']))
        found = next(e for e in got.edges if e['section'] == 'evidence')
        self.assertEqual((found['side'], found['source'], IT.parse_extra(found['extra']).get('url')), ('agree', 'Town traffic manual', 'https://example.org/manual'))

    def test_a_file_with_nothing_but_a_fact_added_is_not_called_empty(self):
        t = Topic(reopened(self.sent)); t.line('relevantFor', t.box('fact', 'The city has 400 miles of streets.'), t.find('Cities should'))
        g = bring([t.t])['got'][0]
        self.assertEqual((g['added'], g['held']), (0, 1)); self.assertNotIn('Nothing new', g['said']); self.assertIn('two slashes', g['said'])
        self.assertRegex(g['text'], r'(?m)^  // \+ Evidence: The city has 400 miles of streets\.$')

    def test_nothing_in_the_file_is_dropped_without_a_word(self):
        g = bring([self.t.t])['got'][0]
        for n in self.t.st['nodes']:
            if n['type'] in ('rootClaim', 'solutionComponent'): continue
            self.assertIn(n['data']['text'].rstrip('.')[1:], g['text'], n['type'])
        self.assertRegex(g['text'], r'(?m)^// Question: What do the traffic counts say\?$')
        self.assertRegex(g['text'], r'(?m)^// Part of a solution: a rubber bump$')

    def test_a_topic_with_no_solution_starts_from_its_problems(self):
        t = Topic(); p = t.box('problem', 'Cars go too fast on the hill'); t.line('causes', p, t.box('detriment', 'People are afraid to cross.'))
        rows, got, _ = self.filed(bring([t.t])['got'][0]['text'])
        self.assertIn('Cars go too fast on the hill.', {x['text'] for x in got.pages})
        self.assertEqual({r[1:] for r in rows}, {('cba', 'disagree', 'People are afraid to cross.')})

    def test_words_that_look_like_a_mark_stay_words(self):
        said = ['Cost: the town pays for it.', '- a dash opens this sentence.', '[r1] is a key.', '// two slashes open this one.', '2. a number opens this one.',
                'Page: is a header.', 'https://example.org is an address.', '\\ a backslash opens this one.', 'A ratio of 3:1 is common.', '=== is a fence.', '``` is a fence.', 'Vote: agree.']
        t = Topic(); root = t.box('solution', 'Belief: a label opens this belief.')
        for w in said: t.argue(root, 'support', w)
        post = R.read(bring([t.t])['got'][0]['text'])
        self.assertEqual([m.text for m in post.stops], [])
        self.assertEqual([n.words for n in post.nodes if n.shape == 'entry'], [w[0].upper() + w[1:] for w in said])

    def test_a_loop_drawn_there_ends(self):
        t = Topic(); root = t.box('solution', 'The town should close the road.')
        a, b = t.argue(root, 'support', 'The road floods.'), t.box('support', 'The drains are full.')
        t.line('supports', b, a); t.line('supports', a, b)
        gain = t.box('benefit', 'Repairs cost less.'); t.line('causes', root, gain); t.line('causes', gain, root)
        g = bring([t.t])['got'][0]
        self.assertEqual(g['text'].count('The drains are full.'), 1); self.assertEqual(g['added'], 4)

    def test_a_file_that_is_not_a_topic_says_so(self):
        old = {'state': {'nodes': [], 'edges': [], 'topic': {}}, 'version': 9}
        broken = copy.deepcopy(self.t.t); broken['diagram']['state']['nodes'][0]['data'] = {'label': 'Older files kept the words here'}
        got = bring([None, [], {}, 7, {'diagram': {'state': {'nodes': 3}}}, old, broken, Topic().t])['got']
        self.assertTrue(all(g['fault'] and not g['text'] and g['said'] == g['fault'] for g in got), got)
        for g in got[:5]: self.assertIn('not a topic file', g['fault'])
        for g in got[5:7]: self.assertIn('download it again', g['fault'])
        self.assertIn('empty', got[7]['fault'])


class ThePage(Case):
    def test_the_outline_page_takes_the_file_and_nothing_sends_it(self):
        h = RS.render_outline(self.c, 'x')
        self.assertRegex(h, r'<section id="ameliorate">.*<input type="file" accept="\.json,application/json">')
        self.assertIn('<script src="bring.js" defer></script>', h)
        with open(JS, encoding='utf-8') as fh: js = fh.read()
        for word in ('fetch(', 'XMLHttpRequest', 'sendBeacon', 'WebSocket', 'innerHTML', 'insertAdjacentHTML', 'eval('): self.assertNotIn(word, js, 'the page says the file is sent nowhere')

    def test_a_beliefs_page_links_its_file_and_the_way_back_and_a_claims_page_does_not(self):
        belief, claim = (RS.render_belief(self.c, self.c.tabs[k]) for k in ('a', 'r1'))
        self.assertIn('href="../ameliorate/a.json" download', belief); self.assertIn('href="../outline.html#ameliorate"', belief)
        self.assertNotIn('ameliorate/r1', claim); self.assertNotIn('outline.html#ameliorate', claim)


if __name__ == '__main__': unittest.main()
