"""The fact-check tooling: which rows a batch takes, how a row's verdict is decided from the runs' journals, and that
filing a verdict adds to the tables without editing a published word or filing anything twice."""
import json, os, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ise_tables as IT
import intake as K
from factcheck import batches as B, verdicts as V, apply as A
import evidence as E
from test_intake import small_corpus


def journal(d, results):
    """A run's journal.jsonl with one started and one result line per (label, result)."""
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'journal.jsonl'), 'w') as fh:
        fh.write(json.dumps({'type': 'launched'}) + '\n')
        for k, (label, res) in enumerate(results):
            fh.write(json.dumps({'type': 'started', 'key': f'k{k}', 'label': label}) + '\n')
            fh.write(json.dumps({'type': 'result', 'key': f'k{k}', 'result': res}) + '\n')


def it(i, verdict, why='', url='', correct=''):
    return {'id': i, 'verdict': verdict, 'why': why, 'source_url': url, 'correct': correct}


class TestWhichRowsABatchTakes(unittest.TestCase):

    def setUp(self):
        self.d = small_corpus()
        self.tables = K.Tables(self.d)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_rows_a_reader_can_check_with_their_index_and_words(self):
        rs = B.rows(self.tables)
        sections = {r['section'] for r in rs}
        self.assertEqual(sections, {'argument', 'evidence', 'prediction', 'cba'}, 'criteria and interests are not checked as facts')
        for r in rs:
            e = self.tables.edges[r['id']]
            self.assertEqual((e['section'], e.get('claim') or ''), (r['section'], r.get('claim') or ''))
            self.assertEqual(r['text'], self.tables.by_key[e['claim']]['text'])
        self.assertIn('City survey, 2020', [r.get('source') for r in rs])

    def test_a_row_already_checked_is_left_out_unless_everything_is_asked_for(self):
        first = B.rows(self.tables)[0]['id']
        self.tables.edges[first]['extra'] = IT.fmt_extra({'url': 'https://example.org/x', 'checked': '2026-11-14'})
        self.assertNotIn(first, [r['id'] for r in B.rows(self.tables)])
        self.assertIn(first, [r['id'] for r in B.rows(self.tables, everything=True)])

    def test_a_belief_is_kept_together_and_no_batch_runs_over(self):
        rs = [{'id': i, 'section': 'argument', 'text': 't', '_belief': b} for i, b in enumerate('aaabbbbbcc')]
        got = B.cut(rs, 4)
        self.assertTrue(all(len(b) <= 4 for b in got))
        self.assertEqual([[r['id'] for r in b] for b in got], [[0, 1, 2], [3, 4, 5, 6], [7, 8, 9]])


class TestHowAVerdictIsDecided(unittest.TestCase):

    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='fc-')
        self.rows = [{'id': i, 'section': 'argument', 'text': f'row {i}'} for i in range(1, 8)]

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def decide(self, *runs):
        dirs = []
        for k, results in enumerate(runs):
            journal(os.path.join(self.d, f'run{k}'), results); dirs.append(os.path.join(self.d, f'run{k}'))
        return V.decide([(0, self.rows), (1, [{'id': 9, 'section': 'argument', 'text': 'r'}])], V.journals(dirs))

    def test_every_path_through_the_three_checks(self):
        check = {'items': [it(1, 'opinion'), it(2, 'ok', url='https://a.gov/x'), it(3, 'wrong', correct='c3'), it(4, 'wrong'),
                           it(5, 'wrong'), it(6, 'unverifiable', why='this turn\'s web search budget was used up')]}
        look = {'items': [it(3, 'wrong', url='https://b.gov', correct='c3 fixed'), it(4, 'wrong', url='https://c.gov', correct='c4'),
                          it(5, 'ok', url='https://d.gov')]}
        final, looks, refutes, checks = self.decide([
            ('check:0', check), ('look:0:0', look),
            ('refute:0:3', {'id': 3, 'verdict': 'keep', 'reason': 'holds', 'correct': '', 'source_url': ''}),
            ('refute:0:4', {'id': 4, 'verdict': 'drop', 'reason': 'the row hedges with roughly', 'correct': '', 'source_url': ''})])
        self.assertEqual({i: v['verdict'] for i, v in final.items()}, {1: 'opinion', 2: 'ok', 3: 'wrong', 4: 'disputed', 5: 'ok'})
        self.assertEqual(final[3]['correct'], 'c3 fixed', 'what is filed is what the second look found and the refute check kept')
        self.assertEqual(sorted(looks), ['0:6', '0:7'], 'a check cut short by the search allowance, and a row it never answered, are owed a look')
        self.assertEqual((refutes, checks), ({}, [1]))

    def test_a_reworded_correction_is_filed_reworded_and_a_starved_drop_is_owed_again(self):
        check = {'items': [it(i, 'wrong') for i in range(1, 8)]}
        look = {'items': [it(1, 'wrong', url='https://x.gov', correct='old'), it(2, 'wrong', url='https://y.gov', correct='c2')]}
        final, _, refutes, _ = self.decide([
            ('check:0', check), ('look:0:0', look),
            ('refute:0:1', {'id': 1, 'verdict': 'revise', 'reason': 'one figure off', 'correct': 'new', 'source_url': 'https://z.gov'}),
            ('refute:0:2', {'id': 2, 'verdict': 'drop', 'reason': 'The web search tool stopped working before I could check.',
                            'correct': '', 'source_url': ''})])
        self.assertEqual((final[1]['correct'], final[1]['source_url']), ('new', 'https://z.gov'))
        self.assertEqual(list(refutes), ['2'])

    def test_a_later_run_replaces_an_answer_cut_short_by_a_deadline(self):
        early = [('check:0', {'items': [it(i, 'unverifiable', why='Not checked: the user asked for this run to stop at Sunday 1:00 AM.')
                                        for i in range(1, 8)]})]
        late = [('look:0:j0', {'items': [it(i, 'ok', url='https://e.gov') for i in range(1, 8)]})]
        final, looks, _, _ = self.decide(early)
        self.assertEqual((final, len(looks)), ({}, 7))
        final, looks, _, _ = self.decide(early, late)
        self.assertEqual((len(final), looks), (7, {}))


class TestFilingAVerdict(unittest.TestCase):

    def setUp(self):
        self.d = small_corpus()
        self.tables = K.Tables(self.d)
        self.rows = {r['id']: r for r in B.rows(self.tables)}
        self.ids = sorted(self.rows)
        self.words = [(p['key'], p['text']) for p in self.tables.pages]

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_a_confirmed_row_gains_its_source_and_a_date_and_a_correction_becomes_a_reason_to_disagree(self):
        ok, wrong = self.ids[0], self.ids[1]
        v = [dict(it(ok, 'ok', url='https://www.example.gov/a')), dict(it(wrong, 'wrong', url='https://pubmed.ncbi.nlm.nih.gov/1/', correct='The right figure \u2014 12.'))]
        pages, edges, report, filed = A.apply(self.tables, self.rows, v, '2026-11-14')
        x = IT.parse_extra(self.tables.edges[ok]['extra'])
        self.assertEqual((x['url'], x['checked']), ('https://www.example.gov/a', '2026-11-14'))
        claim = self.tables.edges[wrong]['claim']
        self.assertEqual([(e['page'], e['section'], e['side']) for e in edges], [(claim, 'argument', 'disagree')])
        self.assertEqual(IT.parse_extra(edges[0]['extra'])['tag'], 'truth.premise-false')
        self.assertEqual((pages[0]['text'], pages[0]['etype'], pages[0]['parent']), ('The right figure, 12.', 'observational', claim),
                         'no em dash, and a study read on a .gov host is a study')
        self.assertEqual([(p['key'], p['text']) for p in self.tables.pages], self.words, 'no published word changed')
        self.assertEqual(filed, {B.row_key(self.tables.edges[ok]), B.row_key(self.tables.edges[wrong])})
        again = A.apply(K.Tables(self.d), self.rows, v, '2026-11-14', applied=filed)
        self.assertEqual((again[0], again[1], again[3]), ([], [], set()), 'the ledger keeps a correction from being filed twice')

    def test_nothing_is_filed_for_a_disputed_or_unverifiable_row_or_one_that_moved(self):
        a, b, c = self.ids[:3]
        moved = dict(self.rows); moved[c] = dict(moved[c], section='evidence' if moved[c]['section'] != 'evidence' else 'argument')
        _, edges, report, filed = A.apply(self.tables, moved, [it(a, 'disputed'), it(b, 'unverifiable', why='paywalled'),
                                                                it(c, 'ok', url='https://x.gov')], '2026-11-14')
        self.assertEqual((edges, filed, report['disputed'], len(report['unverifiable']), len(report['skipped'])), ([], set(), 1, 1, 1))


class TestTheRecordNamesRowsNotPositions(unittest.TestCase):
    """judged.json once kept verdicts by a row's index; rows inserted mid-sheet then moved a third of them onto rows
    nobody judged. It now keeps each verdict under the row's name, which an insertion does not change."""

    def setUp(self):
        self.d = small_corpus()
        self.tables = K.Tables(self.d)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_a_judged_row_is_skipped_by_its_name_after_a_row_is_inserted_above_it(self):
        first = B.rows(self.tables)[0]
        self.tables.edges.insert(0, {'page': 'a', 'section': 'argument', 'side': 'agree', 'text': 'A row filed later.'})
        left = [r['row'] for r in B.rows(self.tables, skip={first['row']: {'v': 'opinion'}})]
        self.assertNotIn(first['row'], left)
        self.assertIn('a|argument|agree|A row filed later.', left)

    def test_a_verdict_is_filed_on_the_row_it_was_given_to_even_after_an_insertion(self):
        rows = {r['id']: r for r in B.rows(self.tables)}
        i = sorted(rows)[0]
        self.tables.edges.insert(0, {'page': 'a', 'section': 'argument', 'side': 'agree', 'text': 'A row filed later.'})
        _, _, report, filed = A.apply(self.tables, rows, [it(i, 'ok', url='https://www.example.gov/a')], '2026-12-13')
        self.assertEqual(filed, {rows[i]['row']})
        self.assertEqual(IT.parse_extra(self.tables.edges[i + 1]['extra'])['checked'], '2026-12-13')
        self.assertNotIn('checked', IT.parse_extra(self.tables.edges[0].get('extra')))
        self.assertEqual(report['rows'], {i: rows[i]['row']})

    def test_the_record_in_the_repository_names_only_rows_a_reader_can_check(self):
        with open(B.JUDGED) as fh: record = json.load(fh)
        sections = {k.split('|')[1] for k in record}
        self.assertTrue(sections <= set(B.SECTIONS), sections - set(B.SECTIONS))


class TestAConfirmedClaimStartsFromItsSource(unittest.TestCase):
    """A confirmation weighs what its source weighs, as a correction already did: the claim page gains the etype of the
    source the checker read, so it starts where evidence.py puts that kind of source instead of at the coin flip."""

    def setUp(self):
        self.d = small_corpus()
        self.tables = K.Tables(self.d)
        self.rows = {r['id']: r for r in B.rows(self.tables)}
        self.bare = [i for i in sorted(self.rows) if self.rows[i].get('claim') and not any(
            self.tables.by_key[self.rows[i]['claim']].get(f) for f in ('etype', 'erq', 'erp'))]
        for i in self.bare:  # findings: a reason gives its strength to the fact it rests on instead (TestAReasonPassesItsSourceToItsFact)
            self.tables.edges[i]['section'] = 'evidence'
            self.rows[i] = dict(self.rows[i], section='evidence', row=B.row_key(self.tables.edges[i]))

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def page(self, i):
        return self.tables.by_key[self.tables.edges[i]['claim']]

    def test_the_tier_is_the_source_kind_the_checker_named_else_the_host(self):
        a, b = self.bare[:2]
        v = [dict(it(a, 'ok', url='https://www.mit.edu/~x/paper.pdf'), source_kind='observational'),
             dict(it(b, 'ok', url='https://www.example.gov/a'), source_kind='not a tier')]
        _, _, report, _ = A.apply(self.tables, self.rows, v, '2026-12-13')
        self.assertEqual((self.page(a)['etype'], self.page(b)['etype']), ('observational', 'record'))
        self.assertEqual([g['id'] for g in report['grounded']], [a, b])
        self.assertNotIn('erq', self.page(a), 'one source read is one finding: replication is left blank')
        self.assertAlmostEqual(E.prior(self.page(a))['p0'], 0.875)

    def test_a_page_that_already_says_what_it_rests_on_keeps_it(self):
        a = self.bare[0]
        self.page(a)['etype'] = 'meta'
        _, _, report, _ = A.apply(self.tables, self.rows, [it(a, 'ok', url='https://news.example.com/x')], '2026-12-13')
        self.assertEqual((self.page(a)['etype'], report['grounded']), ('meta', []))

    def test_the_source_read_is_kept_beside_a_different_address_the_row_already_had(self):
        a = self.bare[0]
        self.tables.edges[a]['extra'] = IT.fmt_extra({'url': 'https://example.org/cited'})
        A.apply(self.tables, self.rows, [it(a, 'ok', url='https://example.org/read')], '2026-12-13')
        x = IT.parse_extra(self.tables.edges[a]['extra'])
        self.assertEqual((x['url'], x['read']), ('https://example.org/cited', 'https://example.org/read'))

    def test_a_row_stamped_by_an_earlier_run_is_grounded_by_its_stamp(self):
        a, b, c = self.bare[:3]
        self.tables.edges[a]['extra'] = IT.fmt_extra({'url': 'https://www.example.gov/a', 'checked': '2026-11-08'})
        self.tables.edges[b]['extra'] = IT.fmt_extra({'url': 'https://www.example.gov/b', 'checked': '2026-11-08', 'tag': 'truth.premise-false'})
        self.tables.edges[c]['extra'] = IT.fmt_extra({'checked': '2026-11-08'})
        got = A.stamped(self.tables)
        self.assertEqual([(g['id'], g['etype']) for g in got], [(a, 'record')], 'a correction and a row with no source are left alone')
        self.assertEqual(A.stamped(self.tables), [], 'grounding twice changes nothing')

    def test_stamped_rows_can_be_picked_and_given_a_tier(self):
        a, b = self.bare[:2]
        for i in (a, b): self.tables.edges[i]['extra'] = IT.fmt_extra({'url': 'https://www.mit.edu/p.pdf', 'checked': '2026-11-08'})
        got = A.stamped(self.tables, ids={b}, tiers={b: 'observational'})
        self.assertEqual([(g['id'], g['etype']) for g in got], [(b, 'observational')])
        self.assertNotIn('etype', self.page(a))


class TestAReasonPassesItsSourceToItsFact(unittest.TestCase):
    """A confirmed reason is a checked fact and an inference drawn from it. The source vouches for the fact, so the
    fact is filed as its own claim page, holding the source's etype, as a finding on the reason's page; the reason
    keeps being scored as a reason. A reason that states only facts is grounded itself."""

    def setUp(self):
        self.d = small_corpus()
        self.tables = K.Tables(self.d)
        self.rows = {r['id']: r for r in B.rows(self.tables)}
        self.reasons = [i for i in sorted(self.rows) if self.rows[i]['section'] in A.REASON and self.rows[i].get('claim')]

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def page(self, i):
        return self.tables.by_key[self.tables.edges[i]['claim']]

    def test_the_fact_becomes_a_finding_on_the_reason_and_the_reason_keeps_no_tier(self):
        a = self.reasons[0]
        fact = 'Senators bought shares in 2004.'
        pages, edges, report, _ = A.apply(self.tables, self.rows, [dict(it(a, 'ok', url='https://www.example.gov/a'), fact=fact)], '2026-12-13')
        claim = self.tables.edges[a]['claim']
        self.assertEqual([(p['text'], p['etype'], p['parent']) for p in pages], [(fact, 'record', claim)])
        self.assertEqual([(e['page'], e['section'], e['side'], e['claim']) for e in edges], [(claim, 'evidence', 'agree', pages[0]['key'])])
        self.assertEqual(IT.parse_extra(edges[0]['extra']), {'url': 'https://www.example.gov/a', 'checked': '2026-12-13'})
        self.assertNotIn('etype', self.page(a), 'the inference is not vouched for by the source')
        self.assertEqual([g['claim'] for g in report['grounded']], [pages[0]['key']])

    def test_a_reason_that_states_only_facts_is_grounded_itself(self):
        a = self.reasons[0]
        v = dict(it(a, 'ok', url='https://news.example.com/x'), fact=self.page(a)['text'])
        pages, edges, _, _ = A.apply(self.tables, self.rows, [v], '2026-12-13')
        self.assertEqual((pages, edges, self.page(a)['etype']), ([], [], 'news'))

    def test_a_fact_that_points_outside_itself_or_no_fact_files_nothing(self):
        a, b = self.reasons[:2]
        v = [dict(it(a, 'ok', url='https://www.example.gov/a'), fact='These rules took effect in 2012.'), it(b, 'ok', url='https://www.example.gov/b')]
        pages, edges, report, _ = A.apply(self.tables, self.rows, v, '2026-12-13')
        self.assertEqual((pages, edges, report['grounded']), ([], [], []))
        self.assertNotIn('etype', self.page(a)); self.assertNotIn('etype', self.page(b))

    def test_a_record_of_facts_is_filed_once_and_skips_a_reworded_or_unconfirmed_reason(self):
        a, b, c = self.reasons[:3]
        self.tables.edges[a]['extra'] = IT.fmt_extra({'url': 'https://www.example.gov/a', 'checked': '2026-11-08'})
        self.tables.edges[b]['extra'] = IT.fmt_extra({'url': 'https://www.example.gov/b', 'checked': '2026-11-08'})
        items = [{'claim': self.tables.edges[a]['claim'], 'was': self.page(a)['text'], 'kind': 'fact', 'fact': 'Senators bought shares in 2004.'},
                 {'claim': self.tables.edges[b]['claim'], 'was': 'Words the reason no longer has.', 'kind': 'whole', 'fact': ''},
                 {'claim': self.tables.edges[c]['claim'], 'was': self.page(c)['text'], 'kind': 'whole', 'fact': ''}]
        pages, edges, report = A.split_all(self.tables, items)
        self.assertEqual({k: len(v) for k, v in report.items()}, {'split': 1, 'reworded since': 1, 'no confirmed row with a source': 1})
        self.assertEqual(IT.parse_extra(edges[0]['extra'])['checked'], '2026-11-08', 'the fact keeps the date it was checked')
        self.tables.add(pages, edges)
        self.assertEqual(A.split_all(self.tables, items[:1])[2], {'already split': [items[0]['claim']]})

    def test_the_same_fact_pulled_out_of_two_reasons_is_one_page(self):
        a, b = self.reasons[:2]
        fact = 'Senators bought shares in 2004.'
        v = [dict(it(i, 'ok', url='https://www.example.gov/a'), fact=fact) for i in (a, b)]
        pages, edges, _, _ = A.apply(self.tables, self.rows, v, '2026-12-13')
        self.assertEqual(len(pages), 1)
        self.assertEqual([(e['page'], e['claim']) for e in edges],
                         [(self.tables.edges[a]['claim'], pages[0]['key']), (self.tables.edges[b]['claim'], pages[0]['key'])])

    def test_a_stamp_on_a_reason_does_not_ground_the_reason(self):
        a = self.reasons[0]
        self.tables.edges[a]['extra'] = IT.fmt_extra({'url': 'https://www.example.gov/a', 'checked': '2026-11-08'})
        self.assertEqual(A.stamped(self.tables), [])


if __name__ == '__main__':
    unittest.main()
