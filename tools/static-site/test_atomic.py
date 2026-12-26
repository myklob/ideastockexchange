"""Splitting a compound reason (atomic/): every part goes where that kind of thing is argued, nothing argued is deleted,
no truth score moves, and a rewrite that breaks the rules is held and the reason left as it was."""
import contextlib, copy, io, json, os, re, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ise_tables as IT
import intake as K
import render_site as RS
from atomic import batches as B, apply as A

COMPOUND = ('Most residents in a 2023 city survey said they like shaded streets, so trees pass the main test of a public '
            'work, which is that people want it.')
JOINED = 'Trees cool the streets beneath them, and the mayor planted the first one with her children.'
CHAIN = 'Street trees raise nearby home prices because buyers pay more for shade.'
WORDS = 'Tree roots lift pavements, and fallen leaves block drains.'


def content():
    pages = [dict(key='a', kind='belief', text='Cities should plant more trees.', topic='t'),
             dict(key='r1', kind='claim', text=COMPOUND, parent='a'),
             dict(key='r2', kind='claim', text=JOINED, parent='a'),
             dict(key='r3', kind='claim', text=CHAIN, parent='a'),
             dict(key='r4', kind='claim', text='Trees cost money to water and prune.', parent='a')]
    edges = [dict(page='a', section='argument', side='agree', claim='r1', extra='url: https://example.org/survey | checked: 2026-11-01'),
             dict(page='a', section='argument', side='agree', claim='r2'),
             dict(page='a', section='argument', side='agree', claim='r3'),
             dict(page='a', section='argument', side='disagree', claim='r4'),
             dict(page='a', section='argument', side='disagree', text=WORDS)]
    d = tempfile.mkdtemp(prefix='atomic-')
    IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='cities should plant trees')])
    return d


def decision(rid, **parts):
    return dict({'id': rid, 'verdict': 'rewrite', 'problem': '', 'core': '', 'because': [], 'bridge': '', 'siblings': [], 'findings': [],
                 'dropped': '', 'changed': False, 'note': ''}, **parts)


GOOD = [
    decision('r1', core='Most residents like shaded streets.',
             findings=['In a 2023 city survey, most residents said they like shaded streets.'],
             bridge='The main test of a public work is that people want it, so trees, whose shade most residents like, pass it.'),
    decision('r2', core='Trees cool the streets beneath them.', siblings=['The mayor planted the first street tree.'],
             dropped='with her children: who was there claims nothing about trees'),
    decision('r3', core='Street trees raise nearby home prices.', because=['Home buyers pay more for shade.']),
    decision('r4', verdict='keep'),
    decision('row:4', core='Tree roots lift pavements.', siblings=['Fallen leaves from street trees block drains.']),
]


class TestSplittingAReason(unittest.TestCase):

    def setUp(self):
        self.d = content()
        self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)
        self.before = K.Tables(self.d)
        self.batch = {'batch': 0, 'pages': B.groups(self.before)}

    def file(self, rows, ledger=None):
        t = K.Tables(self.d)
        f = A.Filer(t, {} if ledger is None else ledger)
        f.batch(self.batch, rows, True)
        t.write()
        return f, K.Tables(self.d)

    def test_a_reader_sees_the_reasons_on_the_page_that_are_not_handed_out(self):
        ledger = {'a|r4': {'verdict': 'keep', 'was': 'Trees cost money to water and prune.', 'second_reader': True}}
        g = next(g for g in B.groups(self.before, ledger=ledger) if g['parent'] == 'a')
        self.assertNotIn('r4', [r['id'] for r in g['rows']])
        self.assertEqual(g['other_rows'], [{'side': 'disagree', 'text': 'Trees cost money to water and prune.'}])

    def test_a_reason_brought_in_from_kialo_is_not_handed_out_again(self):
        """It was split into single claims and read a second time on its way in, and so was every part split off it."""
        kept = os.path.join(self.d, 'kialo.json')
        with open(kept, 'w', encoding='utf-8') as fh:
            json.dump({'9.1': {'words': 'x', 'key': 'r1', 'parts': {'b1': 'r2'}}, '9.2': {'verdict': 'drop', 'key': ''}}, fh)
        single = B.brought_in(kept)
        self.assertEqual(single, {'r1', 'r2'})
        def ids(**more): return [r['id'] for g in B.groups(self.before, single=single, **more) for r in g['rows']]
        self.assertEqual(ids(), ['r3', 'r4', 'row:4'])
        self.assertEqual(ids(everything=True), ['r1', 'r2', 'r3', 'r4', 'row:4'])
        self.assertEqual(B.brought_in(os.path.join(self.d, 'none.json')), set())

    def test_the_batch_holds_every_reason_with_what_its_page_already_has(self):
        rows = self.batch['pages'][0]['rows']
        self.assertEqual([r['id'] for r in rows], ['r1', 'r2', 'r3', 'r4', 'row:4'])
        self.assertEqual([r['has_page'] for r in rows], [True, True, True, True, False])
        self.assertTrue(rows[0]['cites_url'])

    def test_every_part_is_filed_where_it_is_argued(self):
        f, t = self.file(copy.deepcopy(GOOD))
        self.assertEqual(f.count['held'], 0, f.held)
        by, text = t.by_key, lambda k: t.by_key[k]['text']
        on = lambda page, section, side: [e for e in t.edges if e.get('page') == page and e.get('section') == section and e.get('side') == side]
        # the reason keeps its key, its page and its side, and reads the core
        self.assertEqual(text('r1'), 'Most residents like shaded streets.')
        self.assertEqual([e.get('claim') or e.get('text') for e in on('a', 'argument', 'agree')][:3], ['r1', 'r2', 'r3'])
        # the finding sits in the reason's own Evidence Ledger with the source the sentence cited, and without the date
        # a fact-check stamped on the sentence: the finding's own words were never checked, and a row that says it
        # was is never handed out to be
        found = on('r1', 'evidence', 'agree')
        self.assertEqual([text(e['claim']) for e in found], ['In a 2023 city survey, most residents said they like shaded streets.'])
        self.assertEqual(IT.parse_extra(found[0]['extra']), {'url': 'https://example.org/survey'})
        # the "so" half is the one sentence on a linkage page opened for the reason
        link = next(e for e in t.edges if e.get('page') == 'a' and e.get('claim') == 'r1')['link']
        self.assertEqual((by[link]['kind'], by[link]['x'], by[link]['y']), ('linkage', 'r1', 'a'))
        self.assertIn('pass it', by[link]['bridge'])
        # a second claim is a new reason beside the first, on the same side
        new = [text(e['claim']) for e in on('a', 'argument', 'agree')[3:]]
        self.assertEqual(new, ['The mayor planted the first street tree.'])
        # the "because" half is a reason to agree on the reason's own page
        self.assertEqual([text(e['claim']) for e in on('r3', 'argument', 'agree')], ['Home buyers pay more for shade.'])
        # a reason that is words only takes its core, and its second claim beside it
        self.assertEqual([e['text'] for e in on('a', 'argument', 'disagree') if not e.get('claim')],
                         ['Tree roots lift pavements.', 'Fallen leaves from street trees block drains.'])

    def test_nothing_is_deleted_and_new_rows_are_appended(self):
        """Other records name a row by where it sits in edges.csv, so a new row never goes in the middle."""
        _, t = self.file(copy.deepcopy(GOOD))
        old = self.before
        self.assertLessEqual(set(old.by_key), set(t.by_key), 'a page was removed')
        for i, e in enumerate(old.edges):
            now = t.edges[i]
            self.assertEqual((now.get('page'), now.get('section'), now.get('side'), now.get('claim')),
                             (e.get('page'), e.get('section'), e.get('side'), e.get('claim')), f'row {i} moved or changed hands')
        self.assertGreater(len(t.edges), len(old.edges))

    def test_no_truth_score_moves(self):
        """Nothing split off is argued yet, and a linkage page opened empty starts where the reason already read."""
        was = RS.Corpus(self.d, 'before')
        truth = {k: was.truth(was.tabs[k]) for k in ('a', 'r1', 'r2', 'r3', 'r4')}
        self.file(copy.deepcopy(GOOD))
        now = RS.Corpus(self.d, 'after')
        for k, v in truth.items(): self.assertAlmostEqual(now.truth(now.tabs[k]), v, places=9, msg=k)

    def test_filing_twice_adds_nothing_and_a_judged_reason_is_not_handed_out_again(self):
        ledger = {}
        _, first = self.file(copy.deepcopy(GOOD), ledger)
        f, second = self.file(copy.deepcopy(GOOD), ledger)
        self.assertEqual((len(second.pages), len(second.edges)), (len(first.pages), len(first.edges)))
        self.assertEqual(f.count['already'] + f.count['held'], len(GOOD))
        self.assertEqual(ledger['a|r4'], {'verdict': 'keep', 'was': 'Trees cost money to water and prune.', 'second_reader': True})
        self.assertEqual(ledger['a|r2']['dropped'], 'with her children: who was there claims nothing about trees')
        left = [r['id'] for g in B.groups(second, ledger=ledger) for r in g['rows'] if g['parent'] == 'a']
        self.assertEqual([i for i in left if i in ('r1', 'r2', 'r3', 'r4', 'row:4')], [])

    def test_a_rewrite_that_breaks_the_rules_is_held_and_the_reason_left_as_it_was(self):
        bad = [
            decision('r1', core='They like shaded streets.'),                                              # names nothing
            decision('r2', core='Trees cool the streets beneath them by 4 degrees.'),                      # a number from nowhere
            decision('r3', core='Street trees raise nearby home prices.', because=['Street trees raise nearby home prices.']),
            decision('row:4', core='Tree roots lift 7 pavements.', because=['Roots grow toward water.']),  # and again, on a reason with no page
        ]
        ledger = {}
        f, t = self.file(bad, ledger)
        self.assertEqual(f.count['held'], 4, f.held)
        self.assertEqual(ledger, {}, 'a held decision was recorded as judged')
        self.assertEqual([t.by_key[k]['text'] for k in ('r1', 'r2', 'r3')], [COMPOUND, JOINED, CHAIN])
        self.assertEqual(len(t.edges), len(self.before.edges))
        self.assertIn('Held', f.report())

    def test_a_reason_reworded_since_its_batch_was_cut_is_held(self):
        t = K.Tables(self.d); t.by_key['r3']['text'] = 'Street trees raise home prices.'; t.write()
        f, t = self.file([copy.deepcopy(GOOD[2])])
        self.assertEqual(f.count['held'], 1)
        self.assertEqual(t.by_key['r3']['text'], 'Street trees raise home prices.')

    def test_a_reason_whose_page_says_what_it_rests_on_keeps_its_words(self):
        """A fact-check gives a reason that states only facts its source's strength, for the sentence as it reads. Reworded,
        the strength could be left on an inference: "A dictionary defines a sandwich as a filling in a split roll, and
        a hot dog is one" became "A hot dog fits the dictionary's definition" with the dictionary's strength still on it."""
        t = K.Tables(self.d)
        t.by_key['r3']['etype'] = 'news'; t.write()
        self.assertNotIn('r3', [r['id'] for g in B.groups(K.Tables(self.d)) for r in g['rows']], 'a grounded reason was handed out to be reworded')
        f, t = self.file([copy.deepcopy(GOOD[2])])
        self.assertEqual(f.count['held'], 1)
        self.assertEqual((t.by_key['r3']['text'], t.by_key['r3']['etype']), (CHAIN, 'news'))

    def test_a_correction_a_fact_check_filed_keeps_the_words_that_were_checked(self):
        t = K.Tables(self.d)
        t.edges[2]['extra'] = 'url: https://example.org/prices | checked: 2026-11-01 | tag: truth.premise-false'; t.write()
        self.assertNotIn('r3', [r['id'] for g in B.groups(K.Tables(self.d)) for r in g['rows']], 'a correction was handed out to be reworded')
        f, t = self.file([copy.deepcopy(GOOD[2])])
        self.assertEqual(f.count['held'], 1)
        self.assertEqual(t.by_key['r3']['text'], CHAIN)
        # a reader's post of the same kind names who added it, and is an ordinary reason
        t.edges[2]['extra'] += ' | added_by: someone | added: 2026-12-01'; t.write()
        self.assertIn('r3', [r['id'] for g in B.groups(K.Tables(self.d)) for r in g['rows']])

    def test_a_part_that_is_already_a_page_is_listed_not_written_twice(self):
        t = K.Tables(self.d)
        t.add([dict(key='shade', kind='claim', text='Home buyers pay more for shade.', parent='a')], []); t.write()
        self.batch = {'batch': 0, 'pages': B.groups(K.Tables(self.d))}
        _, t = self.file([copy.deepcopy(GOOD[2])])
        self.assertEqual([e['claim'] for e in t.edges if e.get('page') == 'r3'], ['shade'])
        self.assertEqual(sum(p.get('text') == 'Home buyers pay more for shade.' for p in t.pages), 1)

    def beneath(self, **more):
        """The tables with the bare fact r3 rests on already filed under it by a fact-check, as its own page."""
        t = K.Tables(self.d)
        t.add([dict(dict(key='fact', kind='claim', text='Street trees raise nearby home prices.', parent='r3', etype='observational'), **more)],
              [dict(page='r3', section='evidence', side='agree', claim='fact', source='example.org', extra='url: https://example.org/homes | checked: 2026-11-08')])
        t.write()
        self.before = K.Tables(self.d)
        self.batch = {'batch': 0, 'pages': B.groups(self.before)}
        self.split = os.path.join(self.d, 'split.json')
        with open(self.split, 'w', encoding='utf-8') as fh:
            json.dump([{'claim': 'r3', 'was': CHAIN, 'kind': 'fact', 'fact': 'Street trees raise nearby home prices.'}], fh)

    def run_filer(self, rows, ledger=None):
        batches, given = os.path.join(self.d, 'cut'), os.path.join(self.d, 'given.json')
        os.makedirs(batches)
        led = os.path.join(self.d, 'judged.json')
        for path, what in ((os.path.join(batches, 'b000.json'), self.batch), (given, {'b000': rows}), (led, ledger or {})):
            with open(path, 'w', encoding='utf-8') as fh: json.dump(what, fh)
        with contextlib.redirect_stdout(io.StringIO()):
            f = A.main([batches, '--decisions', given, '--content', self.d, '--ledger', led, '--split', self.split])
        with open(led, encoding='utf-8') as fh: return f, K.Tables(self.d), json.load(fh)

    def test_a_reason_that_now_says_the_fact_beneath_it_takes_its_source_and_the_two_pages_are_one(self):
        self.beneath()
        t = K.Tables(self.d); t.add([], [dict(page='a', section='argument', side='disagree', text='Saplings die in dry summers.')]); t.write()
        last = f'row:{len(t.edges) - 1}'
        f, t, ledger = self.run_filer([decision('r3', core='Street trees raise nearby home prices.')],
                                      {f'a|{last}': {'verdict': 'keep', 'was': 'Saplings die in dry summers.', 'second_reader': True}})
        self.assertEqual((f.count['rewritten'], f.count['folded'], f.count['held']), (1, 1, 0), f.held)
        r = t.by_key['r3']
        self.assertEqual((r['text'], r['etype']), ('Street trees raise nearby home prices.', 'observational'))
        self.assertNotIn('fact', t.by_key)
        self.assertFalse([e for e in t.edges if 'fact' in e.values()], 'a row still points at the page that was folded away')
        self.assertEqual([e.get('source') for e in t.edges if e.get('claim') == 'r3'], ['example.org'], 'the name of the source did not come with it')
        row = next(e for e in t.edges if e.get('claim') == 'r3')
        self.assertEqual(IT.parse_extra(row['extra']), {'url': 'https://example.org/homes', 'checked': '2026-11-08'})
        # the place it left goes to the last row, which is words only: its record is named by where it sits, so it moves too
        at = next(i for i, e in enumerate(t.edges) if e.get('text') == 'Saplings die in dry summers.')
        self.assertEqual(len(t.edges), len(self.before.edges))
        self.assertIn(f'a|row:{at}', ledger); self.assertNotIn(f'a|{last}', ledger)
        self.assertEqual(ledger['a|r3']['folded'], 'fact')
        # the fact-check's record, the way on from the old address, and the old key kept from any new page
        with open(self.split, encoding='utf-8') as fh:
            self.assertEqual(json.load(fh), [{'claim': 'r3', 'was': 'Street trees raise nearby home prices.', 'kind': 'whole', 'fact': ''}])
        self.assertEqual(IT.read_moved(self.d), {'fact': 'r3'})
        self.assertIn('fact', t.keys)
        out = os.path.join(self.d, 'site')
        with contextlib.redirect_stdout(io.StringIO()): c, broken = RS.build(self.d, out)
        self.assertEqual(broken, [])
        with open(os.path.join(out, 'p', 'fact.html'), encoding='utf-8') as fh: self.assertIn('url=r3.html', fh.read())

    def test_a_heading_typed_for_the_compound_sentence_goes_and_its_words_are_kept_in_the_record(self):
        t = K.Tables(self.d); t.by_key['r3']['standalone'] = 'Street trees raise the price of a home because buyers pay for shade.'; t.write()
        ledger = {}
        f, t = self.file([copy.deepcopy(GOOD[2])], ledger)
        self.assertEqual(f.count['held'], 0, f.held)
        self.assertEqual((t.by_key['r3']['text'], t.by_key['r3'].get('standalone') or ''), ('Street trees raise nearby home prices.', ''))
        self.assertEqual(ledger['a|r3']['standalone'], 'Street trees raise the price of a home because buyers pay for shade.')

    def test_a_part_split_off_is_not_handed_out_to_be_read_again(self):
        ledger = {}
        f, t = self.file(copy.deepcopy(GOOD), ledger)
        new = [e for e in t.edges if e.get('section') == 'argument' and (e.get('claim') or '') not in ('', 'r1', 'r2', 'r3', 'r4')]
        self.assertTrue(new)
        self.assertEqual({B.ledger_key(e['page'], e['claim']) for e in new} - set(ledger), set())
        self.assertEqual([r['text'] for g in B.groups(t, ledger=ledger) for r in g['rows'] if r['id'] in {e['claim'] for e in new}], [])

    def test_a_reason_that_was_words_only_gets_a_page_when_something_supports_it(self):
        """Filed beside the reason, a half that only backs it up would count the same point twice in a sum of reasons."""
        ledger = {}
        f, t = self.file([decision('row:4', core='Tree roots lift pavements.', because=['Tree roots grow toward water.'])], ledger)
        self.assertEqual((f.count['held'], f.count['opened'], f.count['siblings']), (0, 1, 0), f.held)
        k = t.edges[4]['claim']
        self.assertEqual((t.by_key[k]['text'], t.edges[4].get('text') or '', t.edges[4]['page']), ('Tree roots lift pavements.', '', 'a'))
        under = [e for e in t.edges if e['page'] == k]
        self.assertEqual([(e['section'], e['side'], t.by_key[e['claim']]['text']) for e in under], [('argument', 'agree', 'Tree roots grow toward water.')])
        self.assertEqual({n: d['verdict'] for n, d in ledger.items()}, {f'a|{k}': 'rewrite', f'{k}|{under[0]["claim"]}': 'part'})

    def test_a_second_reader_may_split_what_a_first_reader_kept(self):
        for second, verdict in ((False, 'rewrite'), (True, 'keep')):
            row = [r for g in self.batch['pages'] for r in g['rows'] if r['id'] == 'r1'][0]
            ledger = {'a|r1': {'verdict': 'keep', 'was': row['text'], 'second_reader': second}}
            f, t = self.file([copy.deepcopy(GOOD[0])], ledger)
            self.assertEqual(ledger['a|r1']['verdict'], verdict)

    def test_a_part_the_site_already_has_a_page_for_lists_that_page(self):
        """A second page is not written, and the words are not held for a number this reason did not have."""
        t = K.Tables(self.d); t.by_key['r4']['text'] = 'Watering a young street tree took 20 gallons a week in 2019.'; t.write()
        d = copy.deepcopy(GOOD[0]); d['because'] = ['Watering a young street tree took 20 gallons a week in 2019.']
        f, t = self.file([d])
        self.assertEqual(f.count['held'], 0, f.held)
        self.assertEqual([e['claim'] for e in t.edges if e['page'] == 'r1' and e['section'] == 'argument'], ['r4'])
        d['because'] = ['Watering a young street tree took 21 gallons a week in 2019.']
        self.assertIn('a number the reason did not', ' '.join(A.faults(A.tidy(d), 'Shade.', '', f.by_text)))

    def test_how_a_split_reason_bears_on_the_page_shows_on_its_linkage_figure(self):
        """The "so" half of a split reason is on its linkage page, so the figure that opens that page says it on hover."""
        self.file([copy.deepcopy(GOOD[0])])
        out = os.path.join(self.d, 'site')
        with contextlib.redirect_stdout(io.StringIO()): RS.build(self.d, out)
        with open(os.path.join(out, 'p', 'a.html'), encoding='utf-8') as fh: h = fh.read()
        self.assertRegex(h, r'<a class="n" href="argu-[^"]+" title="' + re.escape(GOOD[0]['bridge']) + '"')

    def test_a_reason_is_held_when_the_page_that_says_the_same_holds_more(self):
        """Folding a page away may lose nothing: one with an argument on it, or listed elsewhere, stays, and the reason waits."""
        self.beneath()
        t = K.Tables(self.d); t.add([], [dict(page='fact', section='argument', side='disagree', text='Prices rose on treeless streets too.')]); t.write()
        self.batch = {'batch': 0, 'pages': B.groups(K.Tables(self.d))}
        f, t, ledger = self.run_filer([decision('r3', core='Street trees raise nearby home prices.')])
        self.assertEqual((f.count['held'], f.count['folded']), (1, 0))
        self.assertIn('another page already says exactly that', f.held[0][2])
        self.assertEqual((t.by_key['r3']['text'], ledger), (CHAIN, {}))
        self.assertIn('fact', t.by_key)

    def test_the_decisions_are_read_from_a_run_journal(self):
        j = os.path.join(self.d, 'journal.jsonl')
        first = [{k: v for k, v in d.items() if k not in ('changed', 'note')} for d in GOOD]
        with open(j, 'w') as fh:
            fh.write(json.dumps({'type': 'started'}) + '\n')
            fh.write(json.dumps({'type': 'result', 'result': {'rows': first}}) + '\n')
        results = A.read_journals([j])
        self.assertEqual(A.decisions(results, self.batch), (None, False), 'a batch no second reader finished was filed')
        self.assertEqual(A.decisions(results, self.batch, first_pass=True), (first, False))
        with open(j, 'a') as fh: fh.write(json.dumps({'type': 'result', 'result': {'rows': GOOD}}) + '\n')
        self.assertEqual(A.decisions(A.read_journals([j]), self.batch), (GOOD, True))

    def test_the_published_ledger_matches_the_tables(self):
        """Every reason judged.json says was rewritten still reads its core, or has been reworded since by hand."""
        t, ledger = K.Tables(os.path.join(HERE, 'content')), B.judged()
        seen = 0
        for key, d in ledger.items():
            page, rid = key.split('|', 1)
            self.assertIn(d['verdict'], ('keep', 'rewrite', 'part'), key)
            if rid.startswith('row:'):
                e = t.edges[int(rid[4:])]
                self.assertEqual(e.get('page'), page, key)
            else:
                self.assertIn(rid, t.by_key, f'{key}: a judged reason has no page any more')
                self.assertTrue(t.on_page(page, rid, 'argument'), f'{key}: a judged reason is no longer listed on its page')
            seen += 1
        self.assertEqual(seen, len(ledger))


if __name__ == '__main__':
    unittest.main()
