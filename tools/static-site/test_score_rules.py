"""The Score (score_rules.py): one number on every heading, scored by the rule for the page's kind of debate, that opens
the rule worked through with the page's own numbers. Which rule leads a page moves no other number."""
import html, json, os, re, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ise_tables as IT
import render_site as RS
import claim_types as CT
import score_rules as SR
import reading as GUIDE
import tally

TOPIC = [dict(key='t', name='Cities', parent='', definition='', scope='', axis='cities should plant trees')]
PAGES = [dict(key='b', kind='belief', text='Cities should plant more street trees.', topic='t'),
         dict(key='e', kind='belief', text='Nobody has filed anything about this belief on park benches yet.', topic='t'),
         dict(key='r', kind='claim', text='Shade from a mature tree keeps the pavement under it cooler.', parent='b'),
         dict(key='r2', kind='claim', text='Tree roots crack sidewalks and raise repair costs for the city.', parent='b'),
         dict(key='f', kind='claim', text='Shaded asphalt measured up to twenty degrees cooler than asphalt in sun.', parent='b',
              etype='statistics', erq='1', erp='100'),
         dict(key='l', kind='linkage', text='Cooler pavement is a reason for cities to plant street trees.', parent='b', x='r', y='b'),
         dict(key='lr', kind='claim', text='Cooler pavement lowers the heat that residents of a block feel.', parent='l',
              etype='statistics', erq='1', erp='100'),
         dict(key='i', kind='importance', text='How much cooler pavement matters to whether cities should plant trees.', parent='b',
              x='r', y='b', rowkind='reason to agree'),
         dict(key='n', kind='interest', text='City residents want relief from summer heat.', parent='b'),
         dict(key='u', kind='uniqueness', text='Whether cooler pavement repeats another reason to plant trees.', parent='b', x='r', y='b')]
EDGES = [dict(page='b', section='argument', side='agree', claim='r', link='l', imp='i', uniq='u'),
         dict(page='b', section='argument', side='disagree', claim='r2'),
         dict(page='b', section='evidence', side='agree', claim='f'),
         dict(page='l', section='argument', side='agree', claim='lr'),
         dict(page='i', section='interest_listing', claim='n')]
HERE_SUM = re.compile(r'\(([\d.]+) \+ ([\d.]+) × ([\d.]+)\) ÷ \(([\d.]+) \+ ([\d.]+) \+ ([\d.]+)\) = (\d+)%')
HERE_NET = re.compile(r'weighs (-?[\d.]+)(?: \(findings -?[\d.]+ of it\))?, everything against (-?[\d.]+).*?: (-?[\d.]+) − (-?[\d.]+) = ([+-][\d.]+)\.')


def panel(h):
    i = h.find('<div class="how" id="score-how"')
    return h[i:h.find('</div>', i) + 6] if i >= 0 else ''


def labelled(p, lab):
    m = re.search(rf'<span class="lab">{lab}</span>(.*?)</p>', p, re.S)
    return m.group(1) if m else ''


def words(h):
    """What a reader reads on a page: its text and its hover text, without its scripts, styles or markup."""
    h = re.sub(r'<(script|style)\b.*?</\1>', ' ', h, flags=re.S)
    hover = ' '.join(re.findall(r'\b(?:title|aria-label|placeholder)="([^"]*)"', h))
    return html.unescape(re.sub(r'<[^>]+>', ' ', h) + ' ' + hover)


class TestEveryKindOfDebateHasARule(unittest.TestCase):

    def test_every_kind_of_claim_and_every_page_that_argues_a_factor_is_scored_by_a_rule(self):
        self.assertEqual([k for k in CT.CLAIMS + CT.FACTORS if k not in SR.DEBATE_RULE], [])
        self.assertEqual([k for k in RS.KINDNAME if k not in ('belief', 'claim', 'media') and k not in SR.DEBATE_RULE], [])
        self.assertEqual(sorted(SR.kinds()), sorted(SR.DEBATE_RULE))
        for kid in SR.kinds():
            self.assertIn(SR.DEBATE_RULE[kid], SR.SCORE_RULES, kid)
            d = SR.debate(kid)
            self.assertTrue(d['name'] and d['asks'].endswith('?') and d['settles'], f'{kid} is not described in full')

    def test_a_page_that_counts_every_reason_has_a_rule_of_its_own_for_it(self):
        """Which kinds count is tally.FROM_THE_DAY. A kind that counts and names no rule would head its page by one it is not scored by."""
        self.assertEqual(sorted(SR.COUNTED), ['importance', 'linkage', 'uniqueness'])
        self.assertLessEqual(set(tally.FROM_THE_DAY), set(SR.COUNTED))
        for kid, rid in SR.COUNTED.items():
            self.assertEqual(SR.rule_for(kid, (kid,))['id'], rid); self.assertNotEqual(SR.rule_for(kid)['id'], rid, kid)
            self.assertIn(rid, [x for x, r in SR.SCORE_RULES.items() if r in SR.rules((kid,))]); self.assertNotIn(SR.SCORE_RULES[rid], SR.rules(()))

    def test_every_rule_names_a_formula_and_a_page_that_explains_it(self):
        for rid, r in SR.SCORE_RULES.items():
            self.assertTrue(r['formula'].startswith('Score = '), rid)
            self.assertRegex(r['href'], r'^method\.html#[\w-]+$', rid)
            self.assertTrue(r['name'] and r['says'], rid)

    def test_a_reader_meets_a_belief_not_a_row(self):
        """The owner's direction (December 2026): a row is how the tables are built, and to a reader it is a belief."""
        for kid in SR.kinds():
            d = SR.debate(kid)
            self.assertNotRegex(d['asks'] + ' ' + d['settles'], r'(?i)\brows?\b', kid)
        for rid, r in SR.SCORE_RULES.items():
            self.assertNotRegex(r['name'] + ' ' + r['says'] + ' ' + r['formula'], r'(?i)\brows?\b', rid)

    def test_no_question_a_claim_page_asks_says_row(self):
        """Every claim page lists the questions its kind of claim has to answer. The small site below holds only some
        kinds, and one sentence said "a cell of the row" on every prediction's page, so each kind's are read here."""
        asked = 0
        for kid in CT.CLAIMS:
            for q in CT.BY_ID[kid]['truth']:
                shown = words(' '.join((q.ask, q.why, RS.KINDQ_WHERE.get(q.files) or CT.WHERE[q.files])))
                self.assertNotRegex(shown, r'(?i)\brows?\b', f'{kid}: {q.ask}')
                asked += 1
        self.assertGreater(asked, 30)

    def test_no_scorer_reads_which_rule_leads_a_page(self):
        """The rule chooses only the number a page leads with; what a page passes up is its truth score either way."""
        for name in ('score_reference', 'evidence', 'confidence', 'tally', 'outcome', 'sensitivity', 'reasonrank', 'similarity',
                     'integrity', 'conformance', 'views', 'predictions', 'publish', 'market', 'ise_tables'):
            with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: src = fh.read()
            self.assertNotRegex(src, r'\bscore_rules\b|\bscore_value\b', f'{name}.py reads the Score')
        with open(os.path.join(HERE, 'score_rules.py'), encoding='utf-8') as fh: src = fh.read()
        self.assertNotRegex(src, r'(?m)^\s*(?:import|from)\s+(?:score_reference|evidence|confidence|tally|render_site)\b')


class TestTheScore(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        src, cls.out = tempfile.mkdtemp(prefix='score-src-'), tempfile.mkdtemp(prefix='score-out-')
        try:
            IT.write_csv([dict(p) for p in PAGES], [dict(e) for e in EDGES], src, topics=TOPIC)
            RS.build(src, cls.out)
            cls.c = RS.Corpus(src, 'x'); cls.c.prov = {'rev': None, 'date': None, 'dirty': False}
        finally:
            shutil.rmtree(src, ignore_errors=True)
        cls.html = {}
        for pid in cls.c.specs:
            with open(os.path.join(cls.out, 'p', cls.c.href(pid)), encoding='utf-8') as fh: cls.html[cls.c.key[pid]] = fh.read()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.out, ignore_errors=True)

    def scored(self):
        out = [(k, self.c.tabs[k]) for k in self.html if RS.debate_of(self.c, self.c.tabs[k]) is not None]
        self.assertEqual({self.c.kind(p) for _, p in out}, {'belief', 'claim', 'linkage', 'importance', 'interest', 'uniqueness'})
        return out

    def test_the_heading_carries_one_score_and_nothing_else_that_scores(self):
        for key, pid in self.scored():
            h1 = re.search(r'<h1\b.*?</h1>', self.html[key], re.S).group(0)
            self.assertEqual(len(re.findall(r'<button\b[^>]*class="hs"', h1)), 1, key)
            self.assertIn('popovertarget="score-how"', h1, key)
            self.assertIn(f'Score <b>{RS.score_text(self.c, pid)}</b>', h1, key)
            for gone in ('Counting every reason', 'Truth score', '% for'): self.assertNotIn(gone, h1, key)
            # a belief or claim leads with a signed sum, never a percent; a factor page is a multiplier and keeps one
            self.assertEqual('%</b>' in h1, RS.rule_of(self.c, pid)['id'] != 'count', key)

    def test_every_scored_page_has_one_panel_and_it_sits_after_the_arguments(self):
        """Nothing leads the arguments (Rule 1): a browser that cannot open a popover shows it at the foot."""
        for key, pid in self.scored():
            h = self.html[key]
            self.assertEqual(h.count('id="score-how"'), 1, key)
            self.assertRegex(panel(h), r'^<div class="how" id="score-how" popover\b', key)
            self.assertGreater(h.index('id="score-how"'), h.rindex('<table'), key)

    def test_the_panel_names_the_kind_of_debate_and_the_rule_that_scores_it(self):
        for key, pid in self.scored():
            p, d = panel(self.html[key]), RS.debate_of(self.c, pid)
            rule = RS.rule_of(self.c, pid)
            self.assertIn(RS.esc(d['name']), labelled(p, 'Kind of debate'), key)
            self.assertIn(RS.esc(d['asks']), labelled(p, 'Kind of debate'), key)
            self.assertIn(RS.esc(rule['name']), labelled(p, 'Rule'), key)
            self.assertIn(RS.esc(rule['formula']), p, key)

    def test_the_panel_works_out_the_number_on_the_heading(self):
        """Its arithmetic, done again with the figures it prints, lands on the Score the heading shows."""
        worked = 0
        for key, pid in self.scored():
            v = RS.score_text(self.c, pid); here = labelled(panel(self.html[key]), 'Score')
            self.assertIn(v, here, key)
            n = HERE_NET.search(here)
            if n:
                x, y, x2, y2, said = n.groups()
                self.assertEqual((x, y), (x2, y2), key)
                self.assertAlmostEqual(float(x) - float(y), float(said), delta=0.011, msg=f'{key}: {here}')
                self.assertEqual(said, v, key)
                worked += 1
            m = HERE_SUM.search(here)
            if m:
                x, w, p0, x2, y, w2, said = m.groups()
                self.assertEqual((x, w), (x2, w2), key)
                got = (float(x) + float(w) * float(p0)) / (float(x) + float(y) + float(w))
                self.assertLessEqual(abs(round(got * 100) - int(said)), 1, f'{key}: {here}')
                self.assertEqual(f'{said}%', v, key)
                worked += 1
        self.assertGreaterEqual(worked, 2, 'no page worked a sum through, so this checked nothing')

    def test_a_claim_named_inside_a_sentence_of_the_panel_drops_its_own_full_stop(self):
        for key, pid in self.scored():
            self.assertNotRegex(panel(self.html[key]), r'\.</a>[.:,]', key)
        self.assertIn('summer heat</a>:', labelled(panel(self.html['i']), 'Score'))

    def test_the_score_is_what_the_rule_it_names_gives(self):
        c = self.c
        b, e, l, i = (c.tabs[k] for k in ('b', 'e', 'l', 'i'))
        self.assertEqual(RS.rule_of(c, b)['id'], 'count')
        t = c.stats(b)['tally']
        self.assertAlmostEqual(RS.score_value(c, b), t['weight_for'] - t['weight_against'])
        self.assertIsNone(c.stats(e)['tally']['share'])
        self.assertEqual(RS.score_value(c, e), 0)
        self.assertIn('Nothing is filed for or against it yet, so its Score is +0.00.',
                      labelled(panel(self.html['e']), 'Score'))
        self.assertAlmostEqual(RS.score_value(c, l), c.truth(l))
        self.assertGreater(c.stats(l)['pro'], 0)
        self.assertAlmostEqual(RS.score_value(c, i), c.truth(i), msg='nobody has filed a reason that it matters more or less')
        self.assertIn('n.html', labelled(panel(self.html['i']), 'Score'))

    def test_a_belief_scored_by_counting_every_reason_shows_its_truth_score_in_the_panel(self):
        p = panel(self.html['b'])
        self.assertIn(RS.f2(self.c.truth(self.c.tabs['b'])), labelled(p, 'Truth score'))
        self.assertEqual(labelled(panel(self.html['l']), 'Truth score'), '', 'a page scored by its truth score prints it twice')

    def test_a_policy_points_to_what_acting_on_it_would_cost_and_gain(self):
        """Where somebody has filed a cost or a benefit; nothing is said of one nobody has filed, and nothing of a price nobody
        has given (the owner, December 2026: "Just hide fields that don't have findings yet")."""
        self.assertEqual(RS.debate_of(self.c, self.c.tabs['b'])['id'], 'policy')
        self.assertEqual(labelled(panel(self.html['b']), 'Costs and benefits'), '')
        gain = dict(page='b', section='cba', side='agree', text='Fewer people would be hurt.')
        def line(*rows):
            with tempfile.TemporaryDirectory() as d:
                IT.write_csv([dict(p) for p in PAGES], [dict(e) for e in EDGES] + list(rows), d, topics=TOPIC)
                c = RS.Corpus(d, 'x'); c.prov = self.c.prov
                self.assertEqual(labelled(panel(RS.finish(RS.render_special(c, c.tabs['l']))), 'Costs and benefits'), '')
                return labelled(panel(RS.finish(RS.render_belief(c, c.tabs['b']))), 'Costs and benefits')
        listed = line(gain)
        self.assertIn('href="#costs"', listed); self.assertRegex(words(listed), r'with a stake \( ?Cost-Benefit Analysis ?\)')
        priced = dict(gain, category='dollars a year', magnitude=500); cost = dict(gain, side='disagree', text='Crews would prune.')
        self.assertIn(': net expected value +200.00', line(priced, dict(cost, category='dollars a year', magnitude=100)))
        for no_net in ([priced], [priced, cost], [priced, dict(cost, category='hours a year', magnitude=5)]):
            self.assertEqual(words(line(*no_net)), words(listed), 'the panel names a net nobody can work out')

    def test_every_link_in_the_panel_lands_on_something_that_exists(self):
        """The build's link check stops at the #, so a panel link to a section a page does not have would pass it."""
        seen = 0
        for key, pid in self.scored():
            for href in re.findall(r'href="([^"]+)"', panel(self.html[key])):
                path, _, frag = href.partition('#')
                f = os.path.normpath(os.path.join(self.out, 'p', path)) if path else os.path.join(self.out, 'p', self.c.href(pid))
                self.assertTrue(os.path.exists(f), f'{key}: {href}')
                if frag:
                    with open(f, encoding='utf-8') as fh: self.assertRegex(fh.read(), rf'\bid="{re.escape(frag)}"', f'{key}: {href}')
                seen += 1
        self.assertGreater(seen, 20)

    def test_the_page_json_and_the_share_text_carry_the_score(self):
        shown = 0
        for key, pid in self.scored():
            v = RS.score_value(self.c, pid); d = RS.debate_of(self.c, pid)
            with open(os.path.join(self.out, 'p', key + '.json'), encoding='utf-8') as fh: j = json.load(fh)
            want = {'value': round(v, 6), 'debate': d['id'], 'rule': RS.rule_of(self.c, pid)['id'], 'rule_name': RS.rule_of(self.c, pid)['name']}
            if self.c.kind(pid) in ('belief', 'claim'):
                # the Score at the two decimals the page shows, rounded once from the Score itself and written as the page writes it
                want['shown'] = RS.MARKET.shown(v)
                self.assertEqual(RS.sf(want['shown']), RS.score_text(self.c, pid), key)
                shown += 1
            self.assertEqual(j['score'], want, key)
        self.assertGreater(shown, 1, 'no belief or claim page was read')
        self.assertIn(f'Score so far: {RS.score_text(self.c, self.c.tabs["b"])}, by counting every reason.',
                      RS.share_text(self.c, self.c.tabs['b']))

    def test_the_readout_leads_with_the_score_and_puts_the_truth_score_second(self):
        h = self.html['b']
        self.assertLess(h.index('<dt>Score</dt>'), h.index('<dt>Truth score</dt>'))

    def test_no_page_prints_an_entity_escaped_twice(self):
        """A section blurb is escaped, so an entity typed into one prints as its own name (&rsquo;) instead of its character."""
        seen = 0
        for root, _, names in os.walk(self.out):
            for n in names:
                if n.endswith('.html'):
                    with open(os.path.join(root, n), encoding='utf-8') as fh: self.assertNotRegex(fh.read(), r'&amp;(?:[a-z]+|#\d+);', n)
                    seen += 1
        self.assertGreater(seen, 20)

    def test_a_reader_never_meets_the_word_row(self):
        # the hover texts every page shares are in page.js, once, and not in the pages
        shared = [*RS.tips().values(), RS.WEAK_TIP, RS.VOTE_GO, *GUIDE.ENGINE_LINES, *GUIDE.ENGINE_LINES.values()]
        self.assertGreater(len(shared), 50)
        for text_ in shared: self.assertNotRegex(str(text_), r'(?i)\brows?\b')
        for key in self.html:
            found = re.findall(r'[^.]{0,60}\brows?\b[^.]{0,60}', words(self.html[key]), re.I)
            self.assertEqual(found, [], key)
        # and the guide and the list of kinds of post, which a reader opens to learn what a word on a page means
        for name in ('reading.html', 'vocab.html'):
            with open(os.path.join(self.out, name), encoding='utf-8') as fh: said = words(re.sub(r'<script\b.*?</script>', ' ', fh.read(), flags=re.S))
            self.assertGreater(len(said), 5000, name)
            self.assertEqual(re.findall(r'[^.]{0,60}\brows?\b[^.]{0,60}', said, re.I), [], name)


if __name__ == '__main__':
    unittest.main()
