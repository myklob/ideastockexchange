"""Tests for My conclusions (personal.py, personal.js and mine.html): what follows from a reader's own answers and values.

Five rules matter here. With no answers the reasons and evidence come to exactly the Score the belief's page shows,
so the site's own reading and the reader's differ only by what the reader said. An answer never leaves the browser and no
scorer reads one. What a reader values weighs costs and benefits and never a reason or a fact. How many people agree with a
claim is shown and counted nowhere. And a belief moves a conclusion in proportion to the linkage between the two.

The arithmetic is personal.js, so these tests run that file itself, under node, never a second copy of it in Python.
"""
import ast, copy, json, os, re, shutil, subprocess, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import personal as P
import ise_tables as IT

HERE = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(HERE, 'content')
JS = os.path.join(HERE, 'personal.js')


def node(code, **given):
    """Run a few lines of script against personal.js; what they return comes back. `D` is the data, `V` the values."""
    d = tempfile.mkdtemp(prefix='ise-mine-')
    try:
        run, inp = os.path.join(d, 'run.js'), os.path.join(d, 'in.json')
        with open(inp, 'w', encoding='utf-8') as fh: json.dump(given, fh)
        with open(run, 'w', encoding='utf-8') as fh:
            fh.write('var P = require(process.argv[2]), G = JSON.parse(require("fs").readFileSync(process.argv[3], "utf8")), D = G.D, V = G.V;\n'
                     'function doc(answers, more) { var d = {version: 1, answers: answers || {}}; for (var k in more || {}) d[k] = more[k]; return P.read(d); }\n'
                     'function run() {' + code + '}\nprocess.stdout.write(JSON.stringify(run()));')
        r = subprocess.run(['node', run, JS, inp], capture_output=True, text=True, timeout=120)
        if r.returncode: raise AssertionError('node failed: ' + r.stderr[-2000:])
        return json.loads(r.stdout)
    finally: shutil.rmtree(d, ignore_errors=True)


def row(claim, side, what='reason', truth=.5, force=.5, **kw):
    return dict(dict(claim=claim, side=side, what=what, truth=truth, linkage=1, importance=.5, uniqueness=1, strength=0, force=force), **kw)


def claim(text, *rows, truth=.5, score=0, **kw):
    return dict(dict(text=text, kind='claim', truth=truth, score=score, rows=list(rows), validity=.5, verification=truth), **kw)


def belief():
    """One belief worked out by hand. `a` is backed .5 and answered by .25, so its Argument score is .25; the page's Score
    is (.5 + .25) x .5 for `a`, less .5 x .5 for `b`, plus .9 x 1.5 for the finding: .375 - .25 + 1.35 = 1.475."""
    return {'version': 1, 'rule': P.RULE, 'conclusion': 'c', 'score': 1.475,
            'nodes': {'c': claim('The city should build the line.', row('a', 1), row('b', -1), row('f', 1, 'finding', truth=.9, force=1.5, strength=2), kind='belief'),
                      'a': claim('The line would cut travel times.', row('a1', 1, force=1), row('a2', -1), score=.25),
                      'b': claim('The line would cost more than buses.'), 'f': claim('Riders on the last line saved ten minutes.', truth=.9),
                      'a1': claim('Trains skip traffic.'), 'a2': claim('Stations are far apart.'),
                      'h': claim('Transit cuts pollution.', truth=.6, kind='belief')},
            'outcomes': [dict(claim='o1', text='Residents go where they like.', side=1, truth=.5, validity=.8, value='freedom', interest=None, label='', size=''),
                         dict(claim='o2', text='Taxes rise.', side=-1, truth=.5, validity=.6, value='prosperity', interest=None, label='', size='9 dollars'),
                         dict(claim='o3', text='The square is dug up.', side=-1, truth=.4, validity=.5, value=None, interest=None, label='', size='')],
            'from': [dict(claim='h', text='Transit cuts pollution.', side=1, linkage=.6, linkage_page='l', importance=.5, force=.3)], 'leads': [], 'on': {}}


VALS = ['freedom', 'prosperity', 'fairness']


class TestTheSitesOwnReadingIsWhereItStarts(unittest.TestCase):

    def test_with_no_answers_the_reasons_come_to_the_score(self):
        r = node('var r = P.conclude(D, P.fresh(), V); return [r.reasons.net, r.held.net, r.outcomes.net];', D=belief(), V=VALS)
        self.assertAlmostEqual(r[0], 1.475); self.assertEqual(r[1], 0, 'a belief nobody said they hold counts for nothing')
        self.assertAlmostEqual(r[2], .5 * .8 - .5 * .6 - .4 * .5)

    def test_answering_what_the_site_already_says_changes_nothing(self):
        r = node('return P.claims(D, P.fresh()).filter(function (q) { return q.what !== "belief"; }).map(function (q) { var a = {}; a[q.claim] = {p: q.truth};'
                 'return [q.claim, P.conclude(D, doc(a), V).total]; }).concat([["none", P.conclude(D, P.fresh(), V).total]]);', D=belief(), V=VALS)
        self.assertEqual(len(r), 9, 'five claims, three outcomes, and no answer at all')
        for k, total in r: self.assertAlmostEqual(total, r[-1][1], msg=k)

    def test_on_every_belief_the_site_publishes(self):
        """The one test on the live tables: every belief's file gives back that belief's own Score, its reasons and its
        settled outcomes alike, and every number in every file is one the scorer worked out."""
        import render_site as RS
        c = RS.Corpus(CONTENT, 'mine'); c.prov = {'rev': None, 'date': None, 'dirty': False}
        files = [P.belief_file(c, b) for b in sorted(c.beliefs)]
        self.assertGreater(len(files), 200)
        got = node('return D.map(function (d) { return P.conclude(d, P.fresh(), V).reasons.net; });', D=files, V=[v[0] for v in P.VALUES])
        for f, mine in zip(files, got): self.assertAlmostEqual(mine, f['score'], places=6, msg=f['conclusion'])
        for f in files:
            self.assertEqual(f['score'], P.r9(c.score(next(p for p, k in c.key.items() if k == f['conclusion']))))
        self.assertTrue(any('rest' in n for f in files for n in f['nodes'].values()), 'a belief whose prediction has an outcome is among them')
        # one belief, four conclusions, each moved in proportion to the linkage argued on its own page
        warm = next(f for f in files if f['conclusion'] == 'human-activity-clearly-main')
        self.assertGreaterEqual(len(warm['leads']), 4)
        self.assertGreater(len({x['linkage'] for x in warm['leads']}), 1, 'every conclusion is given the same linkage')
        out = node('return P.leads(D, doc({"human-activity-clearly-main": {p: 1}}));', D=warm)
        for x, lead in zip(out, warm['leads']):
            self.assertAlmostEqual(x['adds'] / out[0]['adds'], lead['side'] * lead['linkage'] / (warm['leads'][0]['side'] * warm['leads'][0]['linkage']))
        for lead in warm['leads']:
            there = next(f for f in files if f['conclusion'] == lead['claim'])
            self.assertIn(warm['conclusion'], [x['claim'] for x in there['from']], 'a connection is in the file at both of its ends')


class TestWhatAnAnswerIsWorth(unittest.TestCase):

    def test_agreeing_more_never_lowers_it_and_the_ends_are_what_the_method_page_says(self):
        r = node('var out = []; [0, .2, .5, .9, 1].forEach(function (t) { [-3, -.25, 0, .4, 6].forEach(function (b) { var w = [];'
                 'for (var i = 0; i <= 20; i++) w.push(P.worth(t, b, i / 20)); out.push([t, b, w, P.worth(t, b, t)]); }); }); return out;')
        self.assertEqual(len(r), 25)
        for t, b, w, at in r:
            self.assertEqual(w[0], 0, 'a rejected claim is worth nothing'); self.assertAlmostEqual(w[-1], 1 + max(0, b))
            self.assertEqual(w, sorted(w), (t, b))
            if 0 < t < 1: self.assertAlmostEqual(at, max(0, t + b), msg='the site\'s own Truth, answered back')

    def test_a_rejected_reason_is_taken_away_and_not_turned_round(self):
        r = node('var n = P.conclude(D, P.fresh(), V).reasons.net; return [n - P.conclude(D, doc({a: {p: 0}}), V).reasons.net, P.conclude(D, doc({b: {p: 0}}), V).reasons.net - n];', D=belief(), V=VALS)
        self.assertAlmostEqual(r[0], .375); self.assertAlmostEqual(r[1], .25)

    def test_an_answer_deep_in_the_tree_reaches_the_conclusion(self):
        """Rejecting `a1` takes 1 x .5 off `a`, and so .5 x .5 off the conclusion."""
        r = node('return P.conclude(D, P.fresh(), V).total - P.conclude(D, doc({a1: {p: 0}}), V).total;', D=belief(), V=VALS)
        self.assertAlmostEqual(r, .25)

    def test_unsure_counts_as_an_even_answer_and_gives_a_range(self):
        r = node('var u = doc({f: {unsure: true}}); return [P.conclude(D, u, V).total, P.conclude(D, doc({f: {p: .5}}), V).total, P.range(D, u, V), P.range(D, doc({f: {p: .5}}), V),'
                 'P.conclude(D, doc({f: {p: 0}}), V).total, P.conclude(D, doc({f: {p: 1}}), V).total];', D=belief(), V=VALS)
        self.assertAlmostEqual(r[0], r[1]); self.assertIsNone(r[3], 'an answer of 50% is an answer')
        self.assertEqual(r[2]['unsure'], 1); self.assertAlmostEqual(r[2]['low'], r[4]); self.assertAlmostEqual(r[2]['high'], r[5])

    def test_a_reader_can_count_only_what_they_answered(self):
        r = node('return [P.conclude(D, doc({}, {unanswered: "leave"}), V), P.conclude(D, doc({a1: {p: 1}}, {unanswered: "leave"}), V).reasons.net];', D=belief(), V=VALS)
        self.assertEqual((r[0]['total'], r[0]['gross'], r[0]['verdict']), (0, 0, 'none'))
        self.assertAlmostEqual(r[1], .5, msg='one answer two levels down: 1 x 1 on `a`, and x .5 on the conclusion')

    def test_a_recorded_outcome_is_counted_first_as_the_score_counts_it(self):
        d = belief(); d['nodes']['c'].update(rest=.7, settled=-.3)
        r = node('return P.conclude(D, P.fresh(), V).reasons;', D=d, V=VALS)
        self.assertAlmostEqual(r['net'], .7 * 1.475 - .3 * (.375 + .25 + 1.35))

    def test_a_circle_of_claims_ends(self):
        d = belief(); d['nodes']['a1']['rows'] = [row('a', 1)]
        self.assertGreater(node('return P.conclude(D, P.fresh(), V).total;', D=d, V=VALS), 0)


class TestWhatAReaderValues(unittest.TestCase):

    def test_priorities_average_one_however_they_are_given(self):
        r = node('return [doc(), doc({}, {values: {weights: {freedom: 10, fairness: 0}}}), doc({}, {values: {mode: "order", order: ["fairness", "freedom"]}})].map(function (d) { return P.priorities(d, V); });', V=VALS)
        self.assertEqual(r[0], {v: 1 for v in VALS})
        self.assertEqual(r[1], {'freedom': 2, 'prosperity': 1, 'fairness': 0})
        self.assertEqual(r[2], {'fairness': 1.5, 'freedom': 1, 'prosperity': .5}, 'a value nobody placed comes after those they did')
        for p in r: self.assertAlmostEqual(sum(p.values()) / 3, 1)

    def test_a_value_moves_costs_and_benefits_and_never_a_reason(self):
        r = node('return [P.conclude(D, P.fresh(), V), P.conclude(D, doc({}, {values: {weights: {freedom: 10, prosperity: 0, fairness: 5}}}), V)];', D=belief(), V=VALS)
        self.assertEqual(r[0]['reasons']['net'], r[1]['reasons']['net'], 'a priority changed what counts as true')
        self.assertEqual(r[0]['held']['net'], r[1]['held']['net'])
        self.assertAlmostEqual(r[1]['outcomes']['net'], 2 * .5 * .8 - 0 - .4 * .5, msg='an outcome that names no value keeps a priority of 1')

    def test_a_reader_can_say_an_outcome_serves_another_value_or_none(self):
        w = '{values: {weights: {freedom: 0, prosperity: 5, fairness: 10}}, serves: {o1: "%s"}}'
        r = node('return [' + ', '.join(f'P.conclude(D, doc({{}}, {w % v}), V).outcomes.rows[0].weight' for v in ('fairness', 'none', 'freedom')) + '];', D=belief(), V=VALS)
        self.assertAlmostEqual(r[0], .4 * 2); self.assertEqual(r[1:], [0, 0])

    def test_every_value_shows_more_than_one_meaning_and_each_can_be_a_page(self):
        import standalone
        seen = 0
        for key, name, words, meanings in P.VALUES:
            self.assertGreaterEqual(len(meanings), 2, f'{name} is given one meaning as if everybody shared it')
            for m in meanings:
                self.assertFalse(standalone.why(m), m); seen += 1
        self.assertGreater(seen, 20)
        self.assertEqual([v[1] for v in P.VALUES][:7], ['Fairness', 'Freedom', 'Security', 'Economic prosperity', 'Equality', 'Individual responsibility', 'Environmental protection'])

    def test_a_label_is_filed_by_the_published_rules(self):
        for label, want in (('Economic fairness', 'fairness'), ('Religious freedom', 'freedom'), ('Job security', 'prosperity'), ('National security', 'security'),
                            ('Environmental protection', 'environment'), ('Personal responsibility', 'responsibility'), ('Equality', 'equality'), ('Public health', 'health'),
                            ('None (a positioning move, not a value)', 'other'), ('Zest', 'other'), ('', None), (None, None)):
            self.assertEqual(P.value_of(label), want, label)


class TestABeliefLeadsToAConclusionByItsLinkage(unittest.TestCase):

    def test_influence_is_proportional_to_linkage_and_waits_for_an_answer(self):
        d = belief(); far = copy.deepcopy(d); far['from'][0].update(linkage=.2, force=.1)
        r = node('return D.map(function (d) { return [P.conclude(d, P.fresh(), V).held.net, P.conclude(d, doc({h: {p: 1}}), V).held.net, P.conclude(d, doc({h: {p: 0}}), V).held.net]; });', D=[d, far], V=VALS)
        self.assertEqual([x[0] for x in r], [0, 0]); self.assertAlmostEqual(r[0][1], .3); self.assertAlmostEqual(r[0][1] / r[1][1], .6 / .2)
        self.assertEqual([x[2] for x in r], [0, 0], 'a rejected belief leads nowhere, and is no reason against')


class TestWhatThePageSaysAboutTheResult(unittest.TestCase):

    def test_my_score_is_its_three_parts_and_the_verdict_is_their_share(self):
        r = node('return P.conclude(D, doc({h: {p: 1}, o1: {p: 1}, b: {p: .7}}), V);', D=belief(), V=VALS)
        parts = [r[k] for k in ('reasons', 'held', 'outcomes')]
        self.assertTrue(all(abs(p['net']) > .01 for p in parts), 'every part has to weigh something for this to check the sum')
        self.assertAlmostEqual(r['total'], sum(p['net'] for p in parts)); self.assertAlmostEqual(r['gross'], sum(p['gross'] for p in parts))
        self.assertAlmostEqual(r['lean'], r['total'] / r['gross'])

    def test_the_verdict_follows_the_published_bands(self):
        def at(up, down): return {'conclusion': 'c', 'nodes': {'c': claim('C.', row('x', 1, truth=1, force=up), row('y', -1, truth=1, force=down)), 'x': claim('X.', truth=1), 'y': claim('Y.', truth=1)}}
        cases = [(3, 1, 'accept'), (3, 2, 'lean-accept'), (1.05, 1, 'close'), (2, 3, 'lean-reject'), (1, 3, 'reject')]
        r = node('return D.map(function (d) { return P.conclude(d, P.fresh(), V).verdict; });', D=[at(a, b) for a, b, _ in cases], V=VALS)
        self.assertEqual(r, [w for *_, w in cases])

    def test_influences_are_ranked_and_their_shares_add_to_the_whole(self):
        r = node('return P.influences(P.conclude(D, doc({h: {p: 1}}), V));', D=belief(), V=VALS)
        self.assertEqual(r[0]['row']['claim'], 'f'); self.assertAlmostEqual(sum(x['share'] for x in r), 1)
        self.assertEqual([abs(x['weight']) for x in r], sorted((abs(x['weight']) for x in r), reverse=True))

    def test_what_a_value_adds_is_shown_beside_an_even_priority(self):
        r = node('return P.byValue(P.conclude(D, doc({}, {values: {weights: {freedom: 10, prosperity: 5, fairness: 0}}}), V));', D=belief(), V=VALS)
        self.assertEqual([x['value'] for x in r], ['freedom', 'prosperity'])
        self.assertAlmostEqual(r[0]['weight'], .8); self.assertAlmostEqual(r[0]['even'], .4)

    def test_what_to_look_into_puts_what_could_change_the_verdict_first(self):
        qs = node('return P.questions(D, doc({b: {p: 1}, a: {unsure: true}}), V);', D=belief(), V=VALS)
        first = [q['flips'] and q['open'] > 0 for q in qs]
        self.assertEqual(first, sorted(first, reverse=True), 'a question that changes nothing is listed over one that could')
        by = {q.get('claim') or q['value']: q for q in qs}
        self.assertEqual(by['a']['open'], 1); self.assertEqual(by['b']['open'], 0, 'a settled answer is not a question')
        self.assertAlmostEqual(by['f']['open'], 4 * .9 * .1); self.assertAlmostEqual(by['f']['swing'], 1.5)
        for q in qs: self.assertAlmostEqual(q['worth'], q['swing'] * q['open'])
        self.assertIn('freedom', by); self.assertNotIn('fairness', by, 'a value no outcome here serves is not a question')
        self.assertTrue(all(q['what'] in ('reason', 'finding', 'prediction', 'belief', 'benefit', 'cost', 'value') for q in qs))

    def test_a_question_changes_the_verdict_when_the_words_of_the_verdict_change(self):
        """Down from accept to a lean is a change the reader sees, so the page may not say that nothing would change it."""
        d = belief(); d['outcomes'], d['from'] = [], []
        now, qs = node('return [P.conclude(D, P.fresh(), V), P.questions(D, P.fresh(), V)];', D=d, V=VALS)
        self.assertEqual(now['verdict'], 'accept')
        f = next(q for q in qs if q['claim'] == 'f')
        self.assertEqual(f['lowVerdict'], 'lean-accept'); self.assertTrue(f['flips'])
        for q in qs: self.assertEqual(q['flips'], {q['lowVerdict'], q['highVerdict']} != {now['verdict']}, q['claim'])

    def test_answers_that_pull_apart_are_named(self):
        for answers, kind in (({'a': {'p': 1}, 'a1': {'p': 0}, 'a2': {'p': 1}}, 'beneath'), ({'a': {'p': 0}, 'a1': {'p': 1}}, 'beneath'),
                              ({'c': {'p': 0}, 'a': {'p': 1}}, 'conclusion'), ({'c': {'p': 0}, 'h': {'p': 1}}, 'leads')):
            r = node('return P.inconsistencies(D, doc(G.A), V).map(function (x) { return x.kind; });', D=belief(), V=VALS, A=answers)
            self.assertIn(kind, r, answers)
        for answers in ({}, {'a': {'p': 1}}, {'a': {'p': 1}, 'a1': {'p': 1}}, {'c': {'p': 1}, 'a': {'p': 1}}, {'c': {'p': 0}}):
            r = node('return P.inconsistencies(D, doc(G.A), V);', D=belief(), V=VALS, A=answers)
            self.assertEqual(r, [], f'answers that agree were called inconsistent: {answers}')

    def test_a_disagreement_is_put_down_to_its_facts_arguments_and_values(self):
        r = node('return P.compare(D, doc({f: {p: 0}, a: {p: 1}, o1: {p: 1}}), doc({f: {p: 1}, a: {p: 1}, a1: {p: .5}, o1: {p: 0}}, {values: {weights: {freedom: 0}}}), V);', D=belief(), V=VALS)
        got = r['differences']; by = {d.get('claim') or d['value']: d for d in got}
        self.assertNotIn('a', by, 'an answer the two share is not a difference')
        self.assertEqual((by['f']['kind'], by['o1']['kind'], by['freedom']['kind']), ('fact', 'consequence', 'value'))
        self.assertAlmostEqual(by['f']['change'], 1.5)
        self.assertEqual([abs(d['change']) for d in got], sorted((abs(d['change']) for d in got), reverse=True))
        self.assertEqual(node('var d = doc({f: {p: 0}}); return P.compare(D, d, d, V).differences;', D=belief(), V=VALS), [])


class TestWhatIsKept(unittest.TestCase):

    def test_a_saved_file_reads_back_the_same(self):
        raw = {'version': 1, 'answers': {'a': {'p': .4, 'text': 'T', 'at': '2026-12-25', 'on': ['c']}, 'b#0123456789': {'unsure': True}}, 'unanswered': 'leave',
               'values': {'mode': 'order', 'weights': {'freedom': 7}, 'order': ['freedom']}, 'serves': {'o1': 'none'}}
        r = node('var d = P.read(G.R); return [d, P.read(JSON.parse(JSON.stringify(d)))];', R=raw)
        self.assertEqual(r[0], r[1]); self.assertEqual(r[0]['answers']['a']['p'], .4); self.assertEqual(r[0]['answers']['b#0123456789']['unsure'], True)
        self.assertEqual((r[0]['unanswered'], r[0]['values']['order'], r[0]['serves']), ('leave', ['freedom'], {'o1': 'none'}))

    def test_a_file_from_a_later_version_or_of_another_kind_is_refused(self):
        r = node('return [{version: 2}, {}, null, [], "x", {version: "1"}].map(function (x) { try { P.read(x); return ""; } catch (e) { return e.message; } });')
        self.assertIn('later version', r[0]); self.assertTrue(all(r), 'a file that holds no answers was read as one')

    def test_a_file_somebody_else_wrote_cannot_carry_anything_but_answers(self):
        r = node('var d = P.read(JSON.parse(G.T)); return [d, ({}).p === undefined, Object.keys(d.answers)];',
                 T='{"version":1,"extra":{"x":1},"answers":{"__proto__":{"p":1},"a":{"p":9},"b":{"p":"1"},"<img>":{"p":1},"d":{"p":-4,"text":5,"on":["ok","<b>",7]},"e":null},'
                   '"values":{"mode":"eval","weights":{"freedom":99,"x y":1},"order":["freedom","freedom",3]},"serves":{"o1":"<b>"}}')
        self.assertTrue(r[1]); self.assertNotIn('extra', r[0])
        self.assertEqual({k for k in r[2] if k != '__proto__'}, {'a', 'd'}); self.assertEqual((r[0]['answers']['a']['p'], r[0]['answers']['d']['p']), (1, 0))
        self.assertEqual(r[0]['answers']['d']['on'], ['ok']); self.assertEqual(r[0]['values'], {'mode': 'weights', 'weights': {'freedom': 10}, 'order': ['freedom']})
        self.assertEqual(r[0]['serves'], {})


class TestNothingComesBack(unittest.TestCase):
    SCORERS = ('score_reference', 'evidence', 'confidence', 'tally', 'sensitivity', 'reasonrank', 'similarity', 'integrity', 'conformance', 'outcome',
               'market', 'marks', 'score_rules', 'ise_tables', 'engagement', 'views', 'predictions', 'publish', 'intake', 'wars', 'site_api')

    def test_no_scorer_reads_a_readers_conclusions(self):
        for name in self.SCORERS:
            with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: tree = ast.parse(fh.read())
            got = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
            self.assertNotIn('personal', got, f'{name}.py reads the module a reader\'s own conclusions are made from')

    def test_the_page_sends_nothing(self):
        with open(JS, encoding='utf-8') as fh: src = fh.read()
        self.assertNotRegex(src, r'XMLHttpRequest|sendBeacon|WebSocket|EventSource|\.cookie|new Image|https?://|method:')
        self.assertEqual(sorted(set(re.findall(r"fetch\(('[^']*')", src))), ["'mine/'", "'mine/index.json'"], 'the page asks for its own two kinds of file')
        self.assertNotRegex(src, r'innerHTML|insertAdjacentHTML|document\.write|\beval\(', 'words from a file are set as text')

    def test_votes_are_shown_and_never_counted(self):
        d = belief(); loud = copy.deepcopy(d)
        for n in loud['nodes'].values(): n['votes'] = [90000, 1]
        r = node('return D.map(function (d) { return [P.conclude(d, P.fresh(), V).total, P.questions(d, P.fresh(), V)]; });', D=[d, loud], V=VALS)
        self.assertEqual(r[0], r[1])
        with open(JS, encoding='utf-8') as fh: engine = fh.read().split('=== the page */')[0]
        self.assertNotIn('votes', engine.split('var api =')[0])

    def test_the_arithmetic_changes_neither_the_file_nor_the_answers(self):
        r = node('var d = doc({f: {unsure: true}, h: {p: 1}, a: {p: .3}}), was = JSON.stringify([D, d]); P.conclude(D, d, V); P.questions(D, d, V); P.range(D, d, V); P.inconsistencies(D, d, V);'
                 'P.compare(D, d, P.fresh(), V); P.leads(D, d); return JSON.stringify([D, d]) === was;', D=belief(), V=VALS)
        self.assertTrue(r)


class TestThePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import render_site as RS
        from test_views import corpus
        cls.src = corpus(); cls.out = tempfile.mkdtemp(prefix='mine-out-'); cls.site = os.path.join(cls.out, 's')
        # a belief that leads to another one, with the linkage argued on a page of its own
        pages, edges = IT.read_csv(cls.src)
        pages.append(dict(key='l', kind='linkage', x='a', y='b', parent='b', type='Argument', direction='Weakens'))
        edges += [dict(page='a', section='downstream', side='disagree', claim='b'), dict(page='b', section='upstream', side='disagree', claim='a', link='l'),
                  dict(page='l', section='argument', side='disagree', text='A city can plant trees and pave parks in the same year.')]
        IT.write_csv(pages, edges, cls.src, topics=IT.read_topics(cls.src))
        cls.c, cls.broken = RS.build(cls.src, cls.site); cls.RS = RS
        cls.page = cls.read('mine.html')

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.src); shutil.rmtree(cls.out)

    @classmethod
    def read(cls, *at):
        with open(os.path.join(cls.site, *at), encoding='utf-8') as fh: return fh.read()

    def test_every_belief_has_a_file_and_every_belief_page_opens_it(self):
        self.assertEqual(self.broken, [])
        idx = json.loads(self.read('mine', 'index.json'))
        self.assertEqual({b['key'] for b in idx['beliefs']}, {'a', 'b'}); self.assertEqual([v['key'] for v in idx['values']], [v[0] for v in P.VALUES] + ['other'])
        for k in ('a', 'b'):
            f = json.loads(self.read('mine', k + '.json'))
            self.assertEqual((f['version'], f['rule'], f['conclusion']), (P.VERSION, P.RULE, k))
            self.assertIn(f'href="../mine.html?page={k}"', self.read('p', k + '.html'))
        self.assertNotIn('mine.html?page=', self.read('p', 'r1.html'), 'a reason is worked out on the page of the belief it is under')

    def test_a_connection_carries_its_linkage_to_both_ends_and_to_no_score(self):
        a, b = (json.loads(self.read('mine', k + '.json')) for k in ('a', 'b'))
        self.assertEqual([(x['claim'], x['side'], x['linkage_page']) for x in a['leads']], [('b', -1, 'l')]); self.assertEqual([x['claim'] for x in b['from']], ['a'])
        self.assertAlmostEqual(a['leads'][0]['linkage'], .5, msg='one objection nobody answered halves a linkage')
        got = node('var d = P.conclude(D, P.fresh(), V); return d.reasons.net;', D=b, V=[v[0] for v in P.VALUES])
        self.assertAlmostEqual(got, b['score'], places=6)
        for page, part in (('a', 'Downstream (More Specific)'), ('b', 'Upstream (More General)')):
            shown = self.read('p', page + '.html'); at = shown.index(part)
            self.assertRegex(shown[at:at + 1500], r'Linkage', page); self.assertRegex(shown[at:at + 1500], r'0\.50', page)

    def test_the_two_halves_carry_one_version(self):
        r = node('return [P.VERSION, P.RULE];')
        self.assertEqual(r, [P.VERSION, P.RULE]); self.assertIn(P.RULE, self.read('method.html'))

    def test_every_part_the_script_fills_is_on_the_page(self):
        with open(JS, encoding='utf-8') as fh: src = fh.read()
        ids = set(re.findall(r"\$\('([\w-]+)'\)", src)); here = set(re.findall(r'\bid="([\w-]+)"', self.page))
        self.assertGreater(len(ids), 25); self.assertEqual(ids - here, set())
        self.assertIn('<noscript>', self.page); self.assertIn('src="personal.js"', self.page)
        with open(os.path.join(self.site, 'personal.js'), encoding='utf-8') as fh: self.assertEqual(fh.read(), src)

    def test_a_reader_can_find_it_and_what_every_number_is(self):
        for page in ('index.html', 'about.html', 'privacy.html'): self.assertIn('href="mine.html"', self.read(page), page)
        self.assertIn('href="method.html#personal"', self.page)
        method = self.read('method.html'); part = method[method.index('id="personal"'):]; part = part[:part.index('</section>')]
        for name in ('My answer', 'My total score', 'My priority', 'My score', 'How strongly it follows', 'What to look into next', 'Where answers pull apart', 'Where two people differ'):
            self.assertIn(f'<strong>{name}</strong>', part, f'{name} is on the page and nowhere defined')


if __name__ == '__main__': unittest.main()
