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
          "process.stdout.write(JSON.stringify({here: B.HERE, from: B.FROM, listed: B.LISTED, marks: ['Trees cool streets.', 'Stra\\u00dfen \\ud83c\\udf33'].map(B.mark), got: job.map(function (t) { var g = B.outline(t); g.said = B.said(g); return g; })}));")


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
        root = root or self.box('rootClaim', '"This" is an important Solution in this topic', argued=part)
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

    def filed(self, text, reworded=()):
        """What an outline adds to the tables: its new rows as (page, section, side, words), after reading it with no stop."""
        post = R.read(text)
        self.assertEqual([m.text for m in post.stops], [], text)
        t = K.Tables(self.content)
        got = F.file(post, t, login='somebody', date='2026-12-25')
        self.assertEqual([m.text for m in got.stops], [], text)
        self.assertEqual([str(x) for x in got.corrections], [], 'words the site already has were read as a correction')
        self.assertEqual([(x['kind'], x['about'], x['text'].split(': ', 1)[1]) for x in got.requests], [('house.correction', k, w) for k, w in reworded])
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

    def test_both_files_mark_what_came_from_here_in_the_same_words(self):
        got = bring([])
        self.assertEqual((got['here'], got['from'], got['listed']), (A.HERE, A.FROM, A.LISTED))
        self.assertEqual(got['marks'], [A.mark('Trees cool streets.'), A.mark('Stra\u00dfen \U0001f333')])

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
        t = Topic(reopened(self.sent)); t.line('critiques', t.find('Power lines'), t.find('Cooler streets'))
        g = bring([t.t])['got'][0]; rows, got, _ = self.filed(g['text'])
        self.assertEqual(rows, {('k1', 'argument', 'disagree', 'Power lines run over most streets.')})
        self.assertEqual(got.pages, [], 'the claim has a page already'); self.assertIn('// It is an obstacle there', g['text'])

    def test_a_copy_of_a_box_from_here_waits_for_its_place_and_files_there_once_the_slashes_go(self):
        t = Topic(reopened(self.sent)); home = self.node(t, 'Power lines')['data']
        t.argue(t.find('Cooler streets'), 'critique', home['text'], notes=home['notes'])
        g = bring([t.t])['got'][0]; self.assertEqual((g['added'], g['held']), (0, 1))
        rows, _, _ = self.filed(g['text'].replace('// - [o1]', '- [o1]'))
        self.assertEqual(rows, {('k1', 'argument', 'disagree', 'Power lines run over most streets.')})

    def test_a_claim_the_page_lists_already_is_held_back_and_says_so(self):
        t = Topic(reopened(self.sent)); t.line('critiques', t.find('Power lines'), t.find('Cities should'))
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

    def test_an_argument_about_the_line_to_an_opponents_obstacle_keeps_its_side(self):
        t = Topic(reopened(self.sent)); wires, root = t.find('Power lines'), t.find('Cities should')
        t.argue(next(e['id'] for e in t.st['edges'] if (e['sourceId'], e['targetId']) == (wires, root)), 'critique', 'Buried lines are common in new districts.')
        rows, got, tabs = self.filed(bring([t.t])['got'][0]['text'])
        page = next(iter(rows))[0]
        self.assertEqual([(p['kind'], p['x'], p['y']) for p in tabs.pages if p['key'] == page], [('linkage', 'o1', 'a')])
        self.assertEqual([e['side'] for e in tabs.edges if e.get('claim') == 'o1'], ['disagree'], 'the obstacle was moved to the other side')

    def test_new_words_on_a_claim_come_back_as_a_correction_of_its_page(self):
        t = Topic(reopened(self.sent)); node = {n['data']['text']: n for n in t.st['nodes']}
        node['Trees cost money to water and prune.']['data']['text'] = 'Trees cost cities $50 each a year to water and prune'
        node['Cities should plant more trees.']['data']['text'] = 'Cities should plant more shade trees.'
        node['Plant short trees under power lines.']['data']['text'] = 'Bury the power lines.'
        g = bring([t.t])['got'][0]
        self.assertEqual((g['added'], g['held']), (2, 1), g['text'])
        rows, _, _ = self.filed(g['text'], (('a', 'Cities should plant more shade trees.'), ('r2', 'Trees cost cities $50 each a year to water and prune.')))
        self.assertEqual(rows, set()); self.assertIn('// Its words here are "Plant short trees under power lines." and it was reworded there: Bury the power lines.', g['text'])

    def test_notes_typed_on_a_box_from_here_are_said_on_its_page(self):
        t = Topic(reopened(self.sent)); node = next(n for n in t.st['nodes'] if n['data']['text'].startswith('Trees cost money'))
        for typed in ('The city budget says $48. ', '\n\nThe city budget says $48.', ' The city budget says $48.'):
            kept = node['data']['notes']; node['data']['notes'] = typed.strip(' ') + '\n\n' + kept if typed.endswith(' ') else kept + typed
            g = bring([t.t])['got'][0]; node['data']['notes'] = kept
            self.assertEqual(g['text'], 'Page: [r2]\n  // Notes added there: The city budget says $48.\n')
        tie = next(e for e in t.st['edges'] if e['sourceId'] == node['id']); tie['data']['notes'] += ' Only in dry years.'
        self.assertIn('// Notes added there on the line to "Trees cost money to water and prune.": Only in dry years.', bring([t.t])['got'][0]['text'])

    def test_a_claim_given_another_type_there_says_what_it_was_and_is_not_filed_again(self):
        t = Topic(reopened(self.sent))
        for n in t.st['nodes']:
            if n['data']['text'].startswith('Cooler streets'): n['type'] = 'detriment'
            if n['data']['text'].startswith('Trees cool'): n['type'] = 'critique'
        for e in t.st['edges']:
            if e['sourceId'] == t.find('Trees cost money'): e['type'] = 'supports'
            if e['targetId'] == t.find('Plant short trees') or e['sourceId'] == t.find('Plant short trees'): e['data']['customLabel'] = 'makes worse'
        g = bring([t.t])['got'][0]
        self.assertEqual((g['added'], g['held']), (0, 4), g['text'])
        self.assertIn('// Listed here against the claim it points to, and the line to it there says "supports": Trees cost money to water and prune.', g['text'])
        self.assertIn('// Listed here as a compromise, and the line to it there says "makes worse": Plant short trees under power lines.', g['text'])
        self.assertIn('// Listed here as a benefit and made a detriment there: Cooler streets reduce heat illness.', g['text'])
        self.assertIn('// Listed here for the claim it points to and made a critique there: Trees cool the streets beneath them.', g['text'])

    def node(self, t, words): return next(n for n in t.st['nodes'] if n['data']['text'].startswith(words))

    def marked(self, t, words):
        n = self.node(t, words)['id']
        return next(e for e in t.st['edges'] if n in (e['sourceId'], e['targetId']) and e['data']['notes'].startswith(A.HERE) and t.find('Cities should') in (e['sourceId'], e['targetId']))

    def test_whatever_is_typed_in_the_notes_around_a_sentence_is_said_and_corrects_nothing(self):
        t = Topic(reopened(self.sent)); n = self.node(t, 'Trees cost money')['data']; kept, said = n['notes'], n['text']
        for typed, want in ((kept.replace(said, said + '\nThe 2024 budget says $48 a tree.'), 'Notes added there: The 2024 budget says $48 a tree.'),
                            (kept.replace(said, 'Trees cost $48 a year.'), 'Its notes there now read: Trees cost $48 a year.'),
                            ('The budget says $48.\n\n' + kept.split('\n\n')[1], 'Its notes there now read: The budget says $48.')):
            n['notes'] = typed; g = bring([t.t])['got'][0]
            self.assertEqual((g['text'], g['added']), (f'Page: [r2]\n  // {want}\n', 0))
        n['notes'] = kept.replace(said, ''); self.assertEqual(bring([t.t])['got'][0]['text'], '')
        n['text'] = 'Trees cost cities money.'; g = bring([t.t])['got'][0]
        self.assertEqual(g['text'], 'Page: [r2]\n  Correction: Trees cost cities money.\n', 'the sentence is gone from the notes and the mark still tells the words are new')

    def long(self):
        whole = ('Street trees planted along the older avenues of the city cool the asphalt beneath them by several degrees on every summer '
                 'afternoon that was measured, in the wet years as well as in the dry ones, and the crews who mend the road there come back half as often.')
        t = A.topic('x', 'Cities should plant trees.', True, lambda p: [('r9', whole, 1)] if p is None else [], [], url=lambda p: RS.PUBLIC + f'p/{p or "x"}.html')
        t = Topic(reopened(t)); n = self.node(t, 'Street trees planted')['data']
        self.assertTrue(n['text'].endswith('...'))
        return t, n, whole

    def test_a_box_that_was_cut_short_gets_its_end_back_when_its_start_is_changed(self):
        t, n, whole = self.long()
        n['text'] = n['text'].replace('Street trees planted', 'Trees planted')
        self.assertEqual(bring([t.t])['got'][0]['text'], 'Page: [r9]\n  Correction: ' + whole.replace('Street trees planted', 'Trees planted') + '\n')

    def test_a_box_that_was_cut_short_and_changed_at_the_cut_waits_for_its_end(self):
        t, n, whole = self.long(); n['text'] = n['text'][:-3].rsplit(' ', 2)[0] + ' sometimes return...'
        g = bring([t.t])['got'][0]
        self.assertEqual((g['added'], g['held']), (0, 1)); self.assertIn('write out its end before you send it as a correction: ' + n['text'], g['text'])
        t, n, whole = self.long(); n['text'] = 'Street trees cool the road.'
        self.assertEqual(bring([t.t])['got'][0]['text'], 'Page: [r9]\n  Correction: Street trees cool the road.\n', 'words that end where they end are whole')

    def test_a_line_drawn_again_there_is_held_and_the_rest_of_the_post_files(self):
        for words, blank in (('Shaded asphalt', 'Only one city.'), ('Shaded streets measured', 'Only one city.'), ('Power lines', ''), ('Plant short trees', ''), ('Trees cool the streets', '')):
            t = Topic(reopened(self.sent)); t.argue(t.find('Cities should'), 'support', 'Birds nest in trees.')
            n = self.node(t, words)['id']
            for e in t.st['edges']:
                if n == e['sourceId'] and e['data']['notes'].startswith(A.HERE): e['data']['notes'] = blank
            g = bring([t.t])['got'][0]; rows, _, _ = self.filed(g['text'])
            self.assertEqual(rows, {('a', 'argument', 'agree', 'Birds nest in trees.')}, words)
            self.assertRegex(g['text'], r'// The line to it was drawn again there, now as an? [a-z ]+: ' + words, 'one of two places a claim is listed in counts as well')
            self.assertIn(blank, g['text'])

    def test_a_near_copy_of_a_claim_the_page_lists_does_not_stop_the_post(self):
        t = Topic(reopened(self.sent)); root = t.find('Cities should'); t.argue(root, 'support', 'Birds nest in trees.')
        t.line('causes', root, t.box('detriment', 'trees cost money to water, and to prune', notes='Budget, page 4.'))
        g = bring([t.t])['got'][0]; rows, _, _ = self.filed(g['text'])
        self.assertEqual(rows, {('a', 'argument', 'agree', 'Birds nest in trees.')})
        self.assertIn('// Listed on this page already: Trees cost money to water, and to prune. (its notes there: Budget, page 4.)', g['text'])

    def test_a_box_from_here_is_known_by_its_mark_whatever_it_is_called_there(self):
        for words, kind, name, page in (('Power lines', 'detriment', None, 'o1'), ('Cooler streets', 'effect', None, 'k1'), ('Cooler streets', 'benefit', 'Risk', 'k1'),
                                        ('Trees cost money', 'custom', 'Worry', 'r2'), ('Trees cost money', 'question', None, 'r2'), ('Cities should', 'custom', 'Claim', 'a')):
            t = Topic(reopened(self.sent)); n = self.node(t, words); t.argue(n['id'], 'critique', 'Lines are buried in new districts.')
            n['type'], n['data']['customType'] = kind, name
            g = bring([t.t])['got'][0]; rows, _, _ = self.filed(g['text'])
            self.assertEqual(rows, {(page, 'argument', 'disagree', 'Lines are buried in new districts.')}, g['text'])
            self.assertIn((name or kind).lower(), g['text'].lower(), 'what it is called there is not said'); self.assertEqual((g['added'], g['held']), (1, 1), g['text'])

    def test_a_new_line_between_two_boxes_from_here_is_said(self):
        t = Topic(reopened(self.sent)); e = t.line('causes', t.find('Cooler streets'), t.find('Trees cost money'))
        self.assertIn('// The line from "Cooler streets reduce heat illness." to "Trees cost money to water and prune." there says "causes".', bring([t.t])['got'][0]['text'])
        t.st['edges'][-1]['data']['notes'] = 'In dry years.'
        g = bring([t.t])['got'][0]; self.assertIn('says "causes" and its notes read: In dry years.', g['text']); self.assertEqual(g['held'], 1)

    def test_a_new_claim_whose_notes_mention_a_page_here_keeps_its_own_words(self):
        t = Topic(reopened(self.sent)); there = next(n['data']['notes'] for n in t.st['nodes'] if n['data']['text'].startswith('Shaded asphalt')).split(A.FROM + ': ')[1].split(' ')[0]
        t.argue(t.find('Cities should'), 'support', 'Street trees raise the price of nearby homes.', notes='Compare ' + there + ', which says something else.')
        g = bring([t.t])['got'][0]
        self.assertEqual({r[3] for r in self.filed(g['text'])[0]}, {'Street trees raise the price of nearby homes.'})
        self.assertNotIn('Address:', g['text'], 'a page of this site is not where the claim was read'); self.assertIn('// Its notes there: Compare', g['text'])

    def test_a_belief_added_beside_one_from_here_is_written(self):
        t = Topic(reopened(self.sent)); t.box('solution', 'Cities should pay people to plant trees at home.')
        g = bring([t.t])['got'][0]
        self.assertEqual((g['text'], g['added']), ('Belief: Cities should pay people to plant trees at home.\n', 1))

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
            self.assertIn(n['data']['notes'], g['text'], 'the notes of a ' + n['type'])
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

    def test_a_belief_with_nothing_drawn_to_it_is_still_written(self):
        for kind in ('solution', 'problem'):
            t = Topic(); t.box(kind, 'the hill needs a speed bump')
            g = bring([t.t])['got'][0]
            self.assertEqual((g['text'], g['added']), ('Belief: The hill needs a speed bump.\n', 1), kind)

    def test_a_box_nobody_typed_in_is_not_a_claim(self):
        t = Topic(); root = t.box('solution', 'The hill needs a speed bump.'); t.argue(root, 'support', 'new node'); t.line('causes', root, t.box('benefit', 'new node'))
        t.box('solution', 'new node'); t.box('question', 'new node')
        self.assertEqual(bring([t.t])['got'][0]['text'], 'Belief: The hill needs a speed bump.\n')
        t = Topic(); t.box('problem', 'new node')
        self.assertTrue(bring([t.t])['got'][0]['said'].startswith('Nothing new'))

    def test_what_follows_through_an_effect_is_filed_and_the_effect_is_named(self):
        t = Topic(); root, mid = t.box('solution', 'The hill needs a speed bump.'), t.box('effect', 'Cars drive at 20 miles an hour.')
        t.line('causes', root, mid); t.line('causes', mid, t.box('benefit', 'Fewer people are hit.')); t.line('causes', mid, t.box('detriment', 'Ambulances take longer.'))
        g = bring([t.t])['got'][0]
        self.assertEqual({r[1:] for r in self.filed(g['text'])[0]}, {('cba', 'agree', 'Fewer people are hit.'), ('cba', 'disagree', 'Ambulances take longer.')})
        self.assertIn('// Effect: Cars drive at 20 miles an hour.', g['text'])

    def test_a_mitigation_of_an_obstacle_is_a_compromise(self):
        t = Topic(); root, bus = t.box('solution', 'The hill needs a speed bump.'), t.box('obstacle', 'The street is a bus route.')
        t.line('impedes', bus, root); t.line('mitigates', t.box('mitigation', 'Use a bump buses can straddle.'), bus)
        self.assertEqual({r[1:] for r in self.filed(bring([t.t])['got'][0]['text'])[0]},
                         {('obstacle', 'agree', 'The street is a bus route.'), ('compromise', '', 'Use a bump buses can straddle.')})

    def test_the_box_says_which_side_an_argument_is_on(self):
        t = Topic(); n = t.argue(t.box('solution', 'The hill needs a speed bump.'), 'support', 'Bumps make cars louder.')
        next(x for x in t.st['nodes'] if x['id'] == n)['type'] = 'critique'      # its line still says supports, as it does there
        self.assertEqual({r[1:3] for r in self.filed(bring([t.t])['got'][0]['text'])[0]}, {('argument', 'disagree')})

    def test_a_line_given_words_of_its_own_is_not_read_as_a_cause(self):
        t = Topic(); root = t.box('solution', 'The hill needs a speed bump.')
        tie = t.line('causes', root, t.box('detriment', 'Children are hit on the hill.'))
        next(x for x in t.st['edges'] if x['id'] == tie)['data']['customLabel'] = 'prevents'
        g = bring([t.t])['got'][0]
        self.assertEqual(self.filed(g['text'])[0], set())
        self.assertIn('// The line to it there says "prevents", so it was not filed as a cost: Children are hit on the hill.', g['text'])

    def test_what_comes_of_a_harm_a_solution_prevents_is_no_cost_of_it(self):
        for kind in ('detriment', 'effect'):
            t = Topic(); root, mid, end = t.box('solution', 'The hill needs a speed bump.'), t.box(kind, 'Cars take the corner fast.'), t.box('detriment', 'People are hit at the corner.')
            t.line('causes', root, mid); t.st['edges'][-1]['data'].update(customLabel='prevents', notes='Seen in May.'); t.line('causes', mid, end)
            g = bring([t.t])['got'][0]
            self.assertEqual(self.filed(g['text'])[0], set(), kind)
            for words in ('prevents', 'Seen in May.', 'Cars take the corner fast.', '// Detriment: People are hit at the corner.'): self.assertIn(words, g['text'])

    def test_a_box_or_a_reasons_line_given_a_name_of_its_own_is_held(self):
        t = Topic(); root = t.box('solution', 'The hill needs a speed bump.')
        t.line('causes', root, t.box('benefit', 'Cars brake hard at the bump.', custom='Downside'))
        t.argue(root, 'support', 'Bumps make cars louder.'); t.st['edges'][-1]['data']['customLabel'] = 'argues against'
        t.line('causes', root, t.box('benefit', 'Cars slow down.', custom='benefit'))
        g = bring([t.t])['got'][0]
        self.assertEqual({r[1:] for r in self.filed(g['text'])[0]}, {('cba', 'agree', 'Cars slow down.')})
        self.assertIn('// It is called "Downside" there, so it was not filed as a benefit: Cars brake hard at the bump.', g['text'])
        self.assertIn('// The line to it there says "argues against", so it was not filed as a reason to agree: Bumps make cars louder.', g['text'])

    def test_an_address_with_a_bar_in_it_does_not_stop_the_post(self):
        t = Topic(); t.argue(t.box('solution', 'The hill needs a speed bump.'), 'support', 'Two people were hit.', notes='https://example.org/a|b')
        g = bring([t.t])['got'][0]; _, got, _ = self.filed(g['text'])
        self.assertIn('https://example.org/a%7Cb', {IT.parse_extra(e['extra']).get('url') for e in got.edges}); self.assertIn('// Its notes there: https://example.org/a|b', g['text'])

    def test_every_note_name_and_label_a_person_typed_is_somewhere_in_the_outline(self):
        t = Topic(); root = t.box('solution', 'The hill needs a speed bump.', notes='Note root.')
        slow, part = t.box('problem', 'Cars go too fast.', notes='Note problem.'), t.box('solutionComponent', 'a rubber bump', notes='Note part.')
        gain, loss = t.box('benefit', 'Cars slow down.', notes='Note gain.'), t.box('detriment', 'Ambulances take longer.', notes='Note loss.')
        def tie(kind, a, b, notes): t.line(kind, a, b); t.st['edges'][-1]['data']['notes'] = notes
        tie('addresses', root, slow, 'Line problem.'); tie('has', root, part, 'Line part.'); tie('causes', root, gain, 'Line gain.')
        tie('causes', part, gain, 'Line second.'); tie('causes', root, loss, 'Line loss.')
        t.argue(root, 'support', 'Cars slow down.', notes='Note repeat.'); t.st['edges'][-1]['data']['notes'] = 'Line repeat.'
        claim = next(n for n in t.st['nodes'] if n['type'] == 'rootClaim'); claim['data'].update(text='The bump matters most.', notes='Note claim.')
        t.box('source', 'new node', notes='Note source.'); t.box('question', 'What does it cost?', custom='Worry')
        t.t['topic']['state']['topic']['description'] = 'Note topic.'; t.st['userScores'] = {'me.': {root: 7}}
        g = bring([t.t])['got'][0]; self.assertEqual(self.filed(g['text'])[1].stops, [])
        typed = [n['data']['notes'] for n in t.st['nodes'] + t.st['edges'] if n['data']['notes']] + ['The bump matters most.', 'Worry', 'Note topic.', 'Scores given there are not brought in']
        self.assertEqual(len(typed), 18)
        for words in typed: self.assertEqual(g['text'].count(words), 1, words + '\n' + g['text'])

    def test_notes_on_a_line_a_fact_and_a_second_source_are_all_there(self):
        t = Topic(); root = t.box('solution', 'The hill needs a speed bump.')
        tie = t.line('causes', root, t.box('detriment', 'Ambulances take longer.')); next(x for x in t.st['edges'] if x['id'] == tie)['data']['notes'] = 'Measured in 2022.'
        fact = t.box('fact', 'Crashes fell by a third on Elm Street.', notes='Counted by hand.'); t.line('relevantFor', fact, root)
        for name, notes in (('Town crash log', 'https://example.org/log'), ('State crash file', 'Page 9.')): t.line('sourceOf', t.box('source', name, notes=notes), fact)
        g = bring([t.t])['got'][0]
        for words in ('// Notes on the line to it there: Measured in 2022.', '// Its notes there: Counted by hand.', '//   Address: https://example.org/log',
                      '// Another source there: State crash file (its notes there: Page 9.)'): self.assertIn(words, g['text'])
        self.assertEqual(self.filed(g['text'])[1].stops, [])

    def test_an_argument_with_no_place_says_what_it_argues(self):
        t = Topic(); root, slow = t.box('solution', 'The hill needs a speed bump.'), t.box('problem', 'Cars go too fast.')
        t.argue(t.line('addresses', root, slow), 'critique', 'Drivers speed up again after a bump.'); t.argue(slow, 'support', 'The radar sign says so.')
        g = bring([t.t])['got'][0]
        self.assertIn('// Critique of the line from "The hill needs a speed bump." to "Cars go too fast.": Drivers speed up again after a bump.', g['text'])
        self.assertIn('// Support of "Cars go too fast.": The radar sign says so.', g['text'])

    def test_an_argument_about_any_line_to_a_row_is_filed_on_its_linkage_page(self):
        t = Topic(); root, bump, gain = t.box('solution', 'The hill needs a speed bump.'), t.box('solutionComponent', 'a rubber bump'), t.box('benefit', 'Cars slow down.')
        t.line('has', root, bump); t.line('causes', root, gain)
        t.argue(t.line('causes', bump, gain), 'critique', 'Rubber wears flat in a year.')
        rows, _, tabs = self.filed(bring([t.t])['got'][0]['text'])
        page = next(r[0] for r in rows if r[3] == 'Rubber wears flat in a year.')
        self.assertEqual(next(p['kind'] for p in tabs.pages if p['key'] == page), 'linkage')

    def test_an_address_in_a_boxs_words_stays_in_its_words(self):
        page = RS.PUBLIC + 'p/r1.html'
        said = {'Shade cools streets, see https://example.org/a.': 'https://example.org/b', 'Shade cools streets (https://example.org/a and www.example.org/b).': '',
                f'Shade cools streets, see {page}.': ''}
        t = Topic(); root = t.box('solution', 'The town should plant trees.')
        for words, notes in said.items(): t.argue(root, 'support', words, notes=notes)
        fact = t.box('fact', 'Shade was measured, see https://example.org/c.'); t.line('relevantFor', fact, root)
        t.line('sourceOf', t.box('source', 'Survey at https://example.org/d', notes='https://example.org/d'), fact)
        text = re.sub(r'(?m)^(\s*)// (\+ Evidence|  Source|  Address)', r'\1\2', bring([t.t])['got'][0]['text'])
        rows, got, _ = self.filed(text)
        self.assertEqual({r[3] for r in rows}, set(said) | {'Shade was measured, see https://example.org/c.'})
        self.assertIn('https://example.org/b', {IT.parse_extra(e['extra']).get('url') for e in got.edges})

    def test_an_address_is_whole_when_it_ends_in_a_bracket_and_ends_where_the_sentence_does(self):
        t = Topic(); root = t.box('solution', 'The town should plant trees.')
        want = {'https://en.wikipedia.org/wiki/Tree_(plant)': 'https://en.wikipedia.org/wiki/Tree_(plant)', '(see https://example.org/a).': 'https://example.org/a',
                '[https://example.org/a[1]]': 'https://example.org/a[1]', 'Page 3, https://example.org/b.': 'https://example.org/b'}
        for i, notes in enumerate(want): t.argue(root, 'support', f'Trees are plants of kind {i}.', notes=notes)
        self.assertEqual(re.findall(r'(?m)^ *Address: (.*)$', bring([t.t])['got'][0]['text']), list(want.values()))

    def test_words_typed_another_way_stay_words(self):
        said = ['Cost\uff1athe town pays little.', '- Shade is cheap.', '[r1] is a claim.', 'iPhone maps mark it closed\u2026', '\u9053\u8def\u306f\u51a0\u6c34\u3059\u308b\u3002']
        typed = said[:1] + ['\u200b' + w for w in said[1:3]] + said[3:]       # a character nobody can see, as a web page leaves in copied text
        t = Topic(); root = t.box('solution', 'The town should close the road.')
        for w in typed: t.argue(root, 'support', w)
        self.assertEqual({r[1:] for r in self.filed(bring([t.t])['got'][0]['text'])[0]}, {('argument', 'agree', w) for w in said})

    def test_the_same_new_words_in_two_places_do_not_stop_the_rest(self):
        t = Topic(); root = t.box('solution', 'The town should plant trees.')
        t.line('causes', root, t.box('benefit', 'Cars slow down')); t.argue(root, 'support', 'cars slow down.'); t.argue(root, 'support', 'Walkers get shade.')
        g = bring([t.t])['got'][0]
        self.assertEqual({r[1:] for r in self.filed(g['text'])[0]}, {('cba', 'agree', 'Cars slow down.'), ('argument', 'agree', 'Walkers get shade.')})
        self.assertIn('// Listed on this page already: Cars slow down.', g['text'])

    def test_a_circle_of_reasons_is_held_back_and_the_rest_files(self):
        t = Topic(); root = t.box('solution', 'The town should close the road.')
        a, b = t.argue(root, 'support', 'The road floods.'), t.argue(root, 'support', 'The drains are full.')
        t.line('supports', b, a); t.line('supports', a, b)
        g = bring([t.t])['got'][0]
        rows, _, _ = self.filed(g['text'])
        self.assertEqual(len(rows), 3, rows); self.assertIn('an argument for a claim cannot rest on that claim', g['text'])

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
