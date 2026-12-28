"""Tests for computed equivalency (similarity.py).

The thing under test is a redundancy detector, and a redundancy detector has exactly two ways to fail: it
misses the duplicate, or it cries wolf until nobody reads it. Both are tested here.
"""
import csv, os, random, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import similarity as S

ENTRY = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ISE_Data_Entry.xlsx')


class TestTheMeasure(unittest.TestCase):

    def test_a_claim_is_identical_to_itself(self):
        t = 'Officials should not trade individual stocks while in office.'
        self.assertAlmostEqual(S.ces(t, t), 1.0, places=6)

    def test_unrelated_claims_score_near_zero(self):
        self.assertLess(S.ces('Officials should not trade individual stocks.',
                              'Rainfall in the Cascades peaks in November.'), 0.1)

    def test_word_order_does_not_matter_much(self):
        a = 'A holdings ban can be enacted and enforced against sitting members.'
        b = 'Against sitting members, a holdings ban can be enforced and enacted.'
        self.assertGreater(S.ces(a, b), 0.8)

    def test_it_is_symmetric(self):
        a, b = 'the ban is unenforceable in practice', 'in practice the ban cannot be enforced'
        self.assertAlmostEqual(S.ces(a, b), S.ces(b, a), places=12)

    def test_it_stays_in_range(self):
        for a in ('', 'x', 'a much longer claim about several things at once', 'ban'):
            for b in ('', 'x', 'an entirely different claim', 'ban'):
                v = S.ces(a, b)
                self.assertGreaterEqual(v, 0.0); self.assertLessEqual(v, 1.0 + 1e-12)

    def test_empty_text_never_divides_by_zero(self):
        for pair in ((None, 'something'), ('', ''), ('   ', 'something'), (None, None)):
            self.assertEqual(S.ces(*pair), 0.0)

    def test_common_words_are_discounted_by_document_frequency(self):
        """Boilerplate every page shares must not make different claims look alike, which is what the
        unweighted version did to three separate policy proposals."""
        boiler = 'the president and members of congress shall be required to '
        docs = [S.words(boiler + tail) for tail in
                ('sell individual stocks', 'publish tax returns', 'recuse from family business',
                 'disclose gifts', 'report travel')]
        w = S.idf(docs)
        self.assertGreater(w['stocks'], w['president'])
        self.assertEqual(w['president'], 0.0, 'a word on every page must carry no weight at all')


def every_pair_near(s, slack=1e-6):
    """Every pair of claims, compared in full with no index, that scores within `slack` of the flag or over it. The
    same arithmetic as Similarity.between, done as matrix products: one pair at a time in Python this took twenty
    minutes of every publish at 10,300 claims. The caller scores what comes back with between() itself, so rounding
    here decides nothing. Without scipy it falls back to full_sweep below, which is slower and never skipped."""
    ids = sorted(s.texts)
    try:
        import numpy as np
        from scipy.sparse import csr_matrix
    except ImportError:
        return sorted(full_sweep(s)[0])

    def matrix(rows):
        col, data, where, ptr = {}, [], [], [0]
        for r in rows:
            for k, v in r.items(): where.append(col.setdefault(k, len(col))); data.append(v)
            ptr.append(len(where))
        return csr_matrix((data, where, ptr), shape=(len(rows), max(1, len(col))), dtype=np.float64)

    has = [{w: 1.0 for w in s._w[p]} for p in ids]
    weighted = [{w: s.widf.get(w, 0.0) for w in h} for h in has]
    mass = np.array([sum(w.values()) for w in weighted])
    H, W, G = matrix(has), matrix(weighted), matrix([s._gv[p] for p in ids])
    # H and W number their words in the same order, because both read the same words in the same order
    out, step = [], 400
    for lo in range(0, len(ids), step):
        shared = (W[lo:lo + step] @ H.T).toarray()
        union = mass[lo:lo + step, None] + mass[None, :] - shared
        words = np.divide(shared, union, out=np.zeros_like(shared), where=union > 0)
        score = 0.5 * words + 0.5 * (G[lo:lo + step] @ G.T).toarray()
        for i, j in zip(*np.nonzero(score >= s.flag - slack)):
            if j > i + lo: out.append((ids[i + lo], ids[j]))
    return out


def full_sweep(s, sample=3):
    """Every pair of claims that reaches the flag, with no pair and no word passed over: what similarity.pairs() must
    find, worked out without any of its shortcuts. Asking s.between() about each pair by turns took seventeen minutes at
    11,000 claims, so each claim's score against every later one is added up a shared word and a shared 4-gram at a
    time, which visits only what two claims have in common and gives the same numbers: a pair that shares neither
    scores 0. Returns the pairs, and for each claim a few of its scores beside what s.between() says of them."""
    ids = sorted(s.texts); n = len(ids); pick = random.Random(7)
    words, grams, found, checks = {}, {}, set(), []
    vocab = [set(s._w[p]) for p in ids]
    mass = [sum(s.widf.get(w, 0.0) for w in ws) for ws in vocab]
    for i in range(n - 1, -1, -1):      # from the last claim back, so what is listed under a word is always a later claim
        a = ids[i]; dot, shared = [0.0] * n, [0.0] * n
        for g, x in s._gv[a].items():
            at = grams.get(g)
            if at is None: grams[g] = ([i], [x]); continue
            for j, y in zip(*at): dot[j] += x * y
            at[0].append(i); at[1].append(x)
        for w in vocab[i]:
            at, wt = words.setdefault(w, []), s.widf.get(w, 0.0)
            for j in at: shared[j] += wt
            at.append(i)
        def score(j):
            union = mass[i] + mass[j] - shared[j]
            return 0.5 * (shared[j] / union if union > 0 else 0.0) + 0.5 * dot[j]
        # a pair within rounding of the flag is decided by the measure itself
        found.update((a, ids[j]) for j in range(i + 1, n)
                     if dot[j] + shared[j] > 0 and score(j) >= s.flag - 1e-9 and s.between(a, ids[j]) >= s.flag)
        if i + 1 < n: checks += [(a, ids[j], score(j)) for j in {pick.randrange(i + 1, n) for _ in range(sample)}]
    return found, [(a, b, v, s.between(a, b)) for a, b, v in checks]


class TestTheFullSweep(unittest.TestCase):
    def test_the_matrix_sweep_reads_every_pair_as_between_does(self):
        """The sweep checks the index, so something has to check the sweep: on claims few enough to compare one at a
        time, both must name the same pairs, at a bar low enough that hundreds clear it."""
        import csv
        with open(os.path.join(os.path.dirname(ENTRY), 'content', 'pages.csv'), encoding='utf-8') as fh:
            texts = [r['text'] for r in csv.DictReader(fh) if r['kind'] in ('belief', 'claim') and r['text']][:400]

        class C:
            specs = {i: {} for i in range(len(texts))}
            uses, equivalents = {}, {}
            def kind(self, p): return 'claim'
            def text(self, p): return texts[p]
        s = S.Similarity(C(), flag=0.12)
        ids = sorted(s.texts)
        slow = {(a, b) for i, a in enumerate(ids) for b in ids[i + 1:] if s.between(a, b) >= s.flag}
        self.assertGreater(len(slow), 100)
        self.assertEqual({(a, b) for a, b in every_pair_near(s) if s.between(a, b) >= s.flag}, slow)
        reach, checks = full_sweep(s)
        self.assertEqual(reach, slow)
        for a, b, swept, asked in checks: self.assertAlmostEqual(swept, asked, places=9, msg=f'the sweep misreads {a} against {b}')
        self.assertGreater(sum(1 for c in checks if c[3] > 0), len(checks) // 4, 'the sampled pairs share nothing, so they check nothing')


class TestOnTheCorpus(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if not os.path.exists(ENTRY): raise unittest.SkipTest('no data workbook')
        try:
            import render_site
        except ImportError as e:
            raise unittest.SkipTest(f'openpyxl missing: {e}')
        cls.c = render_site.Corpus(ENTRY, 'test')
        cls.s = S.Similarity(cls.c)

    def test_the_flag_list_stays_short_enough_to_read(self):
        """A detector that flags a hundred pairs is a detector nobody opens."""
        self.assertLess(len(self.s.pairs()), max(10, len(self.s.texts) // 8))

    def test_every_flagged_pair_is_two_different_pages_above_the_threshold(self):
        for r in self.s.pairs():
            self.assertNotEqual(r['a'], r['b'])
            self.assertGreaterEqual(r['ces'], self.s.flag)
            self.assertIn(r['a'], self.c.specs); self.assertIn(r['b'], self.c.specs)

    def test_pairs_are_ordered_most_alike_first(self):
        vals = [r['ces'] for r in self.s.pairs()]
        self.assertEqual(vals, sorted(vals, reverse=True))

    def test_the_index_finds_what_a_full_sweep_would_find(self):
        """The inverted index is an optimisation. If it ever drops a pair the full comparison would have
        flagged, the detector is silently blind."""
        near = every_pair_near(self.s)
        self.assertGreater(len(near), len(self.s.pairs()) // 2, 'the sweep came back all but empty')
        full = {(a, b) for a, b in near if self.s.between(a, b) >= self.s.flag
                and not self.s.finding_on(a, b) and not self.s.one_groups_cells(a, b)
                and not (self.s.between(a, b) < S.MERGE and (self.s.reason_on(a, b) or self.s.helping_of(a, b)))}
        got = {(r['a'], r['b']) for r in self.s.pairs()}
        self.assertEqual(got, full, 'the index and the full sweep disagree')

    def test_it_changes_no_score(self):
        """CES reports; it must not move anything. w_ces is 0 until a validity comparison argument exists."""
        before = {p: self.c.truth(p) for p in sorted(self.c.specs)}
        self.s.pairs()
        for p, v in before.items():
            self.assertEqual(self.c.truth(p), v, f'page {p} moved when similarity was computed')

    def test_the_wiki_blend_defaults_to_the_argued_page(self):
        eqs = [p for p in self.c.specs if self.c.kind(p) == 'equivalence']
        if not eqs: self.skipTest('no equivalence page in this corpus')
        for q in eqs:
            b = self.s.blend(q)
            self.assertEqual(b['w_ces'], 0.0)
            self.assertAlmostEqual(b['es'], b['ues'], places=12)
            half = self.s.blend(q, w_ces=0.5)
            if half['ces'] is not None:
                self.assertAlmostEqual(half['es'], 0.5 * half['ces'] + 0.5 * half['ues'], places=12)


class TestHowRareAWordIsWasCountedOnce(unittest.TestCase):
    """Counted over the whole site at every build, how rare a word is let claims filed under one belief change how alike two reasons under
    another read. Fourteen of them took a page from +4.72 to +3.30 with nothing filed on it, which would have decided a war of ideas and a bet."""

    PAIR = ('Street trees lower summer temperatures on hot pavements downtown.', 'Street trees lower summer temperatures on hot pavements nearby.')
    ELSEWHERE = ('Children who live downtown walk to school in winter.', 'Shops downtown open before the first bell.', 'Bakeries nearby sell breakfast to pupils.',
                 'Parents who work nearby drop children off early.', 'Buses from downtown run late on Mondays.', 'A clinic nearby treats tired teenagers.')

    def site(self, *under):
        """The tables of two beliefs, `a` with the first of these lists of reasons and `z` with the second, and what is read from them."""
        import ise_tables as IT, render_site as RS
        pages = [dict(key='a', kind='belief', text='Cities should plant more trees.', topic='t'), dict(key='z', kind='belief', text='Schools should start later in the morning.', topic='t')]
        pages += [dict(key=f'{p}{i}', kind='claim', text=t) for p, texts in zip('az', under) for i, t in enumerate(texts)]
        edges = [dict(page=p, section='argument', side='agree', claim=f'{p}{i}') for p, texts in zip('az', under) for i in range(len(texts))]
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        IT.write_csv(pages, edges, d.name, topics=[dict(key='t', name='Cities')])
        return d.name, RS.Corpus(d.name, 'x')

    def test_claims_filed_under_another_belief_move_nothing_on_a_page(self):
        def afresh(c):
            (x, y), texts = self.PAIR, c.sim.texts.values()
            return 0.5 * S.wjaccard(S.words(x), S.words(y), S.idf([S.words(t) for t in texts])) + 0.5 * S.wcosine(S.grams(x), S.grams(y), S.idf([S.grams(t) for t in texts]))
        alone, among = self.site(self.PAIR, ())[1], self.site(self.PAIR, self.ELSEWHERE)[1]
        self.assertLess(afresh(alone), S.MERGE); self.assertGreater(afresh(among), S.MERGE, 'counted afresh these claims would have moved nothing either, so this test shows nothing')
        alike, score = zip(*((c.sim.between(c.tabs['a0'], c.tabs['a1']), c.score(c.tabs['a'])) for c in (alone, among)))
        self.assertEqual(alike[0], alike[1]); self.assertEqual(score[0], score[1])

    def test_the_table_is_the_count_of_the_claims_in_the_tables(self):
        content, c = self.site(self.PAIR, self.ELSEWHERE); path = os.path.join(content, S.KEPT)
        self.assertEqual(S.keep(content, '2026-12-27', path), 10); day, claims, word, run = S.kept(path)
        self.assertEqual((day, claims), ('2026-12-27', 10))
        self.assertEqual({w: n for w, n in word.items() if w in ('downtown', 'nearby', 'trees', 'bakeries')}, {'downtown': 4, 'nearby': 4, 'trees': 3})
        self.assertEqual((run['town'], run[' nea'], run.get('bake')), (4, 4, None), 'what a single claim holds is listed')
        # with the table just made, the weights are what counting afresh gives, a word one claim holds and one that none does among them
        texts = list(c.sim.texts.values()); w = S.idf([S.words(t) for t in texts])
        self.assertEqual(S.weights(w, claims, word), w); self.assertEqual(S.weights(['quokka'], claims, word)['quokka'], w['bakeries'])

    def test_the_table_with_the_code_is_one_the_count_could_have_written(self):
        with open(os.path.join(S.HERE, S.KEPT), encoding='utf-8', newline='') as fh: head, first, *rows = csv.reader(fh)
        day, claims, word, run = S.kept()
        self.assertEqual((head, first), (['kind', 'text', 'claims'], ['claims', day, str(claims)])); self.assertRegex(day, r'^\d{4}-\d\d-\d\d$')
        self.assertEqual(rows, sorted(rows, key=lambda r: (r[0] != 'word', r[1])), 'it is out of order, so it was written by hand')
        self.assertEqual(len(rows), len(word) + len(run)); self.assertGreater(min(len(word), len(run)), 5000)
        self.assertTrue(all(2 <= n <= claims for held in (word, run) for n in held.values()))
        self.assertTrue(all(S.words(w) == [w] for w in word)); self.assertTrue(all(len(k) <= S.NGRAM for k in run))

    def test_the_build_says_when_the_site_has_outgrown_the_count(self):
        day, claims, _, _ = S.kept()
        self.assertEqual(S.outgrown(claims), ''); self.assertEqual(S.outgrown(int(1.5 * claims) - 1), '')
        self.assertIn(f'counted on {day} over {claims:,} claims', S.outgrown(int(1.5 * claims) + 1))


class TestTheFullSweepIsTheMeasure(unittest.TestCase):

    def test_it_finds_what_asking_about_every_pair_finds(self):
        """On a few hundred claims both can be run, so the sweep is held to the plain double loop it stands in for."""
        c = TestItStaysReadableAtScale._corpus(260)
        for i in range(1, 121): c.specs[i]['belief'] = f'Officials holding office must divest every security they own, as point {i % 40} says of seat {i}.'
        for i in range(121, 160): c.specs[i]['belief'] = ['Zebra', 'Quartz', 'Lantern'][i % 3] + f' {i}'
        sim = S.Similarity(c); ids = sorted(sim.texts)
        plain = {(a, b) for i, a in enumerate(ids) for b in ids[i + 1:] if sim.between(a, b) >= sim.flag}
        found, checks = full_sweep(sim)
        self.assertEqual(found, plain)
        self.assertTrue(0 < len(plain) < len(ids) * (len(ids) - 1) // 2, 'every pair or none is alike, so nothing is told apart')
        for a, b, swept, asked in checks: self.assertAlmostEqual(swept, asked, places=9)


class TestItStaysReadableAtScale(unittest.TestCase):
    """A detector that flags seventeen thousand pairs is a detector nobody opens, and truncating the list
    without saying so reads as coverage."""

    @staticmethod
    def _corpus(n):
        class C:
            def __init__(s):
                s.specs = {i: {'belief': f'Claim number {i} asserting a specific thing about the world and its parts.'}
                           for i in range(1, n + 1)}
                s.uses = {}
                s.equivalents = {}
            def kind(s, p): return 'claim'
            def text(s, p): return s.specs[p]['belief']
            def truth(s, p): return 0.5
        return C()

    def test_two_identical_claims_are_found_however_common_their_words_are(self):
        """The bar used to be a word count: a word on more than sixty pages was skipped, so two pages with
        identical text became invisible to each other the moment the words they shared sat on sixty-one. The
        rule is now the one the score already implies, that a word is skipped only when it carries no weight,
        so how many pages share a word cannot on its own hide a duplicate."""
        for carriers in (10, 60, 61, 120):
            c = self._corpus(200)
            shared = 'Officials holding office must divest every security they own before taking the seat.'
            for i in range(1, carriers + 1):
                c.specs[i]['belief'] = shared if i <= 2 else shared + f' Separately, point {i} about {i}.'
            sim = S.Similarity(c)
            found = {(r['a'], r['b']) for r in sim.pairs()}
            self.assertGreater(sim.between(1, 2), S.FLAG)
            self.assertIn((1, 2), found, f'identical pages missed when {carriers} pages share their words')

    def test_the_report_names_what_it_could_not_reach(self):
        """A work limit is allowed; a work limit nobody is told about is not. Whatever the budget stopped it
        from examining comes back as a list of claims, not as an empty result."""
        c = self._corpus(300)
        for i in range(1, 101):
            c.specs[i]['belief'] = f'Divestiture before taking the seat, considered as point {i}.'
        sim = S.Similarity(c)
        sim.paircap = 10
        r = sim.report()
        self.assertTrue(r['unreached'])
        self.assertLessEqual(r['candidates'], 10)
        full = S.Similarity(c)
        self.assertEqual(full.report()['unreached'], [])

    def test_the_report_says_how_many_pairs_it_is_not_showing(self):
        sim = S.Similarity(self._corpus(400))
        r = sim.report(limit=5)
        self.assertLessEqual(len(r['shown']), 5)
        self.assertEqual(r['total'], len(sim.pairs()))
        self.assertEqual(r['hidden'], max(0, r['total'] - len(r['shown'])))
        self.assertEqual(r['claims'], len(sim.texts))


class TestADenialIsNotTheClaimItDenies(unittest.TestCase):
    def test_negated_reads_the_polarity_of_the_wording(self):
        import similarity as S
        self.assertTrue(S.negated('A hot dog is not a sandwich.'))
        self.assertTrue(S.negated("A hot dog isn't a sandwich."))
        self.assertFalse(S.negated('A hot dog is a sandwich.'))
        self.assertFalse(S.negated('It is not true that a hot dog is not a sandwich.'))
        self.assertFalse(S.negated('Knowledge of nothingness is notable.'.replace('nothingness', 'voids')))
        self.assertTrue(S.opposite('Officials should trade stocks.', 'Officials should never trade stocks.'))
        self.assertGreater(S.ces('A hot dog is a sandwich.', 'A hot dog is not a sandwich.'), 0.7, 'the measure alone cannot tell them apart')


class TestTheOtherWaysOfSayingAClaim(unittest.TestCase):
    """What the page behind a Uniqueness figure lists: broader versions upstream, narrower ones downstream (the owner,
    December 2026: "see upstream and downstream (less specific and more specific sub-categories of saying similar things)")."""

    @classmethod
    def setUpClass(cls):
        c = TestItStaysReadableAtScale._corpus(60)
        cls.said = {1: 'Officials should divest every individual stock.',
                    2: 'Officials should divest every individual stock within ninety days of taking an elected office.',
                    3: 'Officials should never divest every individual stock.',
                    4: 'Every individual stock should be divested by officials.',
                    5: 'Railways moved 44 tons of copper ore across the northern plateau.',
                    6: 'Railways moved 97 tons of copper ore across the northern plateau.'}
        for i, t in cls.said.items(): c.specs[i]['belief'] = t
        cls.sim = S.Similarity(c)

    def test_a_claim_that_says_less_is_upstream_and_the_other_way_round(self):
        self.assertIn(1, [b for b, _ in self.sim.sayings(2)['general']])
        self.assertIn(2, [b for b, _ in self.sim.sayings(1)['specific']])

    def test_a_denial_and_another_reading_are_not_ways_of_saying_it(self):
        for a, b in ((1, 3), (5, 6)):
            self.assertGreater(self.sim.between(a, b), S.NEAR, 'the pair must be close enough to have been listed')
            for x, y in ((a, b), (b, a)): self.assertNotIn(y, [p for rows in self.sim.sayings(x).values() for p, _ in rows], f'{self.said[x]} lists {self.said[y]}')

    def test_every_claim_listed_lists_this_one_back(self):
        turned, n = {'general': 'specific', 'specific': 'general', 'same': 'same', 'near': 'near'}, 0
        for a in self.sim.texts:
            for g, rows in self.sim.sayings(a).items():
                for b, _ in rows: self.assertIn(a, [p for p, _ in self.sim.sayings(b)[turned[g]]]); n += 1
        self.assertGreater(n, 3)


class TestOnlyRowsThatCarryWeightCanPad(unittest.TestCase):
    """The flag "Entries that may be the same point twice" is for entries that each carry weight. That is only true of
    a reason, finding or prediction on the same side; two outcomes of a falsifiability test, or a prediction if true
    beside a prediction if false, read alike on purpose and carry none."""

    def corpus(self, edges):
        import shutil, tempfile, ise_tables as IT, render_site as RS
        pages = [dict(key='b', kind='belief', text='Cities should plant more trees along every street.', topic='t'),
                 dict(key='x', kind='claim', text='Street trees cut summer surface temperatures by several degrees.', parent='b'),
                 dict(key='y', kind='claim', text='Street trees cut summer surface temperatures by several whole degrees.', parent='b')]
        d = tempfile.mkdtemp()
        try:
            IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='')])
            c = RS.Corpus(d, 'x')
        finally:
            shutil.rmtree(d, ignore_errors=True)
        return c, {(c.key[r['a']], c.key[r['b']]) for r in c.sim.unguarded()}

    def test_two_reasons_on_one_side_are_flagged(self):
        c, flagged = self.corpus([dict(page='b', section='argument', side='agree', claim='x'),
                                  dict(page='b', section='argument', side='agree', claim='y')])
        self.assertEqual(len(flagged), 1)

    def test_opposite_sides_and_unscored_tables_are_not(self):
        for edges in ([dict(page='b', section='argument', side='agree', claim='x'), dict(page='b', section='argument', side='disagree', claim='y')],
                      [dict(page='b', section='falsify', side='agree', claim='x'), dict(page='b', section='falsify', side='disagree', claim='y')],
                      [dict(page='b', section='prediction', side='agree', claim='x'), dict(page='b', section='prediction', side='disagree', claim='y')]):
            c, flagged = self.corpus(edges)
            self.assertEqual(flagged, set(), f'{edges[0]["section"]} rows that carry no weight on one side were flagged as padding')


class TestAClaimAndTheFindingUnderItAreNotAPair(unittest.TestCase):
    """A checked reason and the fact pulled out of it read nearly alike, and the fact is filed as a finding on the
    reason's own page. The two are never weighed side by side, so the pair is not flagged; the same two wordings
    as two reasons on one belief are."""

    def test_a_finding_on_a_claim_is_not_flagged_against_it(self):
        import shutil, tempfile, ise_tables as IT, render_site as RS
        pages = [dict(key='b', kind='belief', text='Cities should plant more trees along every street.', topic='t'),
                 dict(key='x', kind='claim', text='Street trees cut summer surface temperatures by several degrees, so cities should plant them.', parent='b'),
                 dict(key='y', kind='claim', text='Street trees cut summer surface temperatures by several degrees.', parent='x')]
        flagged = []
        for edges in ([dict(page='b', section='argument', side='agree', claim='x'), dict(page='x', section='evidence', side='agree', claim='y')],
                      [dict(page='b', section='argument', side='agree', claim='x'), dict(page='b', section='argument', side='agree', claim='y')]):
            d = tempfile.mkdtemp()
            try:
                IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='')])
                c = RS.Corpus(d, 'x')
            finally:
                shutil.rmtree(d, ignore_errors=True)
            flagged.append({(c.key[r['a']], c.key[r['b']]) for r in S.Similarity(c).pairs()})
        self.assertEqual(flagged[0], set())
        self.assertEqual(flagged[1], {('x', 'y')})

    def test_a_reason_is_flagged_against_the_claim_it_argues_only_when_it_says_the_claim_again(self):
        import shutil, tempfile, ise_tables as IT, render_site as RS
        belief = 'Cities should plant more trees along every street.'
        claim = 'Street trees make summer afternoons safer for older residents.'
        shares = 'Street trees make summer afternoons cooler for older residents who walk to the shops.'
        again = 'Street trees make summer afternoons safer for the older residents.'
        found = {}
        for name, words, on in (('shares', shares, 'x'), ('again', again, 'x'), ('beside', shares, 'b')):
            pages = [dict(key='b', kind='belief', text=belief, topic='t'), dict(key='x', kind='claim', text=claim, parent='b'),
                     dict(key='y', kind='claim', text=words, parent=on)]
            edges = [dict(page='b', section='argument', side='agree', claim='x'), dict(page=on, section='argument', side='agree', claim='y')]
            d = tempfile.mkdtemp()
            try:
                IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='')])
                c = RS.Corpus(d, 'x')
            finally:
                shutil.rmtree(d, ignore_errors=True)
            s = S.Similarity(c, flag=0.3)
            found[name] = ({(c.key[r['a']], c.key[r['b']]) for r in s.pairs()}, s.report()['reasons'], s.between(c.tabs['x'], c.tabs['y']))
        self.assertTrue(0.3 <= found['shares'][2] < S.MERGE <= found['again'][2], found)
        self.assertEqual(found['shares'][:2], (set(), 1), 'a reason that shares its claim\'s subject is not a repeat of it, and the report says one was held back')
        self.assertEqual(found['again'][:2], ({('x', 'y')}, 0), 'a reason that says its claim again is')
        self.assertEqual(found['beside'][:2], ({('x', 'y')}, 0), 'two reasons weighed side by side are flagged as before')


    def test_a_helping_argument_is_flagged_against_its_argument_only_when_it_says_the_argument_again(self):
        """A helping argument says what has to be true before an argument bears on its conclusion, so it shares words with
        both. The helping arguments filed on every belief in December 2026 put 265 such pairs on a list of 2,211."""
        import shutil, tempfile, ise_tables as IT, render_site as RS
        belief = 'Cities should plant more trees along every street.'
        claim = 'Street trees make summer afternoons safer for older residents.'
        shares = 'Street trees make summer afternoons cooler for older residents who walk to the shops.'
        again = 'Street trees make summer afternoons safer for the older residents.'
        found = {}
        for name, words, helps in (('shares', shares, True), ('again', again, True), ('beside', shares, False)):
            pages = [dict(key='b', kind='belief', text=belief, topic='t'), dict(key='x', kind='claim', text=claim, parent='b'),
                     dict(key='l', kind='linkage', text='', parent='b', x='x', y='b', type='Argument', direction='Supports'),
                     dict(key='y', kind='claim', text=words, parent='l' if helps else 'b')]
            edges = [dict(page='b', section='argument', side='agree', claim='x', link='l'),
                     dict(page='l', section='assumption', side='agree', claim='y') if helps else
                     dict(page='b', section='argument', side='agree', claim='y')]
            d = tempfile.mkdtemp()
            try:
                IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='')])
                c = RS.Corpus(d, 'x')
            finally:
                shutil.rmtree(d, ignore_errors=True)
            s = S.Similarity(c, flag=0.3)
            found[name] = ({(c.key[r['a']], c.key[r['b']]) for r in s.pairs()}, s.report()['helping'], s.between(c.tabs['x'], c.tabs['y']))
        self.assertTrue(0.3 <= found['shares'][2] < S.MERGE <= found['again'][2], found)
        self.assertEqual(found['shares'][:2], (set(), 1), 'a helping argument that shares its argument\'s subject is not a repeat of it, and the report says one was held back')
        self.assertEqual(found['again'][:2], ({('x', 'y')}, 0), 'a helping argument that says its argument again is')
        self.assertEqual(found['beside'][:2], ({('x', 'y')}, 0), 'two reasons weighed side by side are flagged as before')


if __name__ == '__main__':
    unittest.main(verbosity=2)
