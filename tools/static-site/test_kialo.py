"""The Kialo import (kialo/): a person's own claims are brought in word for word, and a claim somebody else wrote
is brought in only as a restatement in new words, with none of that person's sentences kept anywhere.

Every sentence here is made up for the test. Nothing in this file is a real person's claim.
"""
import contextlib, hashlib, io, json, os, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ise_tables as IT
import intake as K
import elsewhere as E
from kialo import read as KR, batches as B, check as C, apply as A, fetch as FETCH

ME, THEM = 'account-of-the-importer', 'account-of-somebody-else'
TITLE = 'Should Vellmark charge drivers to enter its old town?'
COUNTS = 'https://example.org/counts'
# as Kialo holds them, markup and all
MINE_AS_SENT = {
    '900.1': 'The city of Vellmark should charge drivers a fee to enter its old town at busy hours.',
    '900.2': 'A fee to drive into the old town of Vellmark would cut traffic on the streets of the old town.',
    '900.4': f'Traffic counts on the Vellmark ring road fell during the trial of the old town driving fee, as [the council counts]({COUNTS}) show.',
    '900.6': 'They said the same about the harbour tunnel, and it stayed empty. See the council report.',
    '900.7': 'see the comments',
    '900.9': 'Shops in the old town of Vellmark would lose the customers who arrive by car.',
    '900.12': 'The traders of the old town of Vellmark counted how each customer arrived on market days.',
    '900.13': 'The traffic office of Vellmark counted cars at one set of points before the fee trial and during the fee trial.',
}
THEIRS_AS_SENT = {
    '900.3': 'Drivers will simply go around the edge of the zone instead, so the traffic only moves somewhere else.',
    '900.5': 'A trial of a few weeks says little, because drivers change their habits slowly over many months.',
    '900.8': 'A flat fee falls hardest on the drivers who earn the least.',
    '900.10': 'Most Vellmark shoppers motor in from outlying villages, where **no bus runs** after dusk ([timetable](https://example.org/timetable)).',
    '900.11': 'A tally kept by the stallholders themselves found that barely three in ten buyers come by motor.',
}
MINE = {i: KR.clean(t)[0] for i, t in MINE_AS_SENT.items()}
THEIRS = {i: KR.clean(t)[0] for i, t in THEIRS_AS_SENT.items()}
RESTATED = {
    '900.3': 'A fee to drive into the old town of Vellmark would shift traffic to the roads around the old town without reducing it.',
    '900.5': 'A short trial of the Vellmark old town driving fee is weak evidence, since habits of driving take many months to change.',
    '900.10': 'The villages that send Vellmark the largest share of its shoppers have no evening bus service.',
    '900.11': 'According to a count the stallholders of Vellmark ran, hardly three buyers in ten arrive by car.',
}
# (claim, the claim it sits under, relation: 1 for, -1 against, 0 a thesis). Two chains hang from the importer's own
# claims: 900.2 <- theirs 900.3 <- his 900.4 <- theirs 900.5 <- his 900.6, with his 900.13 under his reply 900.4;
# and 900.9 <- theirs 900.10 <- theirs 900.11 <- his 900.12. Both sides occur among their claims and among his replies.
PLACES = [('900.0', None, 0), ('900.1', '900.0', 0), ('900.2', '900.1', 1), ('900.3', '900.2', -1), ('900.4', '900.3', -1),
          ('900.5', '900.4', -1), ('900.6', '900.5', -1), ('900.7', '900.3', 1), ('900.8', '900.1', -1), ('900.9', '900.1', -1),
          ('900.10', '900.9', 1), ('900.11', '900.10', -1), ('900.12', '900.11', 1), ('900.13', '900.4', 1)]
SIDES = {'900.3': 'con', '900.5': 'con', '900.10': 'pro', '900.11': 'con'}
ALL_FOUR = ('900.3', '900.5', '900.10', '900.11')


def raw(places=PLACES, started='i-me', theirs=(), extra=None):
    """What Kialo's page loads for a public debate, in the shape fetch.py reads. `theirs` names claims of the
    importer's to hand to somebody else; `extra` adds claims as {id: (author, words)}."""
    said = {i: ('i-me', t) for i, t in MINE_AS_SENT.items()}
    said.update({i: ('i-them', t) for i, t in THEIRS_AS_SENT.items()})
    said.update(extra or {})
    for i in theirs: said[i] = ('i-them', said[i][1])
    claims = [{'id': '900.0', 'text': '', 'authorIdentityId': 'i-me', 'created': 1}]
    claims += [{'id': i, 'text': t, 'authorIdentityId': who, 'created': 1700000000000} for i, (who, t) in said.items()]
    spots = [{'targetId': c, 'parentId': p, 'relation': r, 'created': n} for n, (c, p, r) in enumerate(places)]
    return {'discussion': {'discussion': {'id': 900, 'title': TITLE, 'created': 1700000000000, 'tags': [], 'authorIdentityId': started}},
            'graph': {'claims': claims, 'locations': spots},
            'participants': {'participants': [{'id': 'i-me', 'accountId': ME}, {'id': 'i-them', 'accountId': THEM}]}}


def read(r):
    d = KR.from_graph(r['discussion'], r['graph'], r['participants'], ME)
    d['fetched'] = '2026-12-24'
    return d


def debate(): return read(raw())


def theirs(): return {c['id']: KR.clean(c['text'])[0] for c in raw()['graph']['claims']}


def restated(*ids):
    by = {o['id']: o for o in debate()['others']}
    return {i: {'words': RESTATED[i], 'of': by[i]['mark'], 'debate': '900', 'second_reader': True} for i in ids}


def runs(words, n):
    w = words.split()
    return [' '.join(w[i:i + n]) for i in range(len(w) - n + 1)]


class TestTheReaderKeepsNothingSomebodyElseWrote(unittest.TestCase):
    def test_the_claims_between_a_reply_and_a_kept_claim_are_listed_by_place_alone(self):
        d = debate()
        self.assertEqual([c['id'] for c in d['claims']], ['900.1', '900.2', '900.9'])
        self.assertEqual(sorted(u['id'] for u in d['under_others']), ['900.12', '900.13', '900.4', '900.6', '900.7'])
        # each parent before its children, a chain of two of their claims climbed to the importer's own claim
        self.assertEqual([(o['id'], o['parent'], o['side']) for o in d['others']],
                         [('900.3', '900.2', 'con'), ('900.5', '900.4', 'con'), ('900.10', '900.9', 'pro'), ('900.11', '900.10', 'con')])
        for o in d['others']:
            self.assertEqual(set(o), {'id', 'parent', 'side', 'address', 'mark'})
            self.assertEqual(o['mark'], KR.mark(THEIRS[o['id']]))
        by = {u['id']: u for u in d['under_others']}
        self.assertEqual([(by[i]['answers'], by[i]['side']) for i in ('900.4', '900.7', '900.12', '900.13')],
                         [('900.3', 'con'), ('900.3', 'pro'), ('900.11', 'pro'), ('900.4', 'pro')])
        self.assertEqual(by['900.4']['addresses'], [COUNTS])

    def test_a_claim_of_somebody_elses_that_nobody_answered_is_not_listed(self):
        d = debate()
        self.assertNotIn('900.8', [o['id'] for o in d['others']])
        self.assertEqual(d['left_out']['others'], len(THEIRS))

    def test_no_word_somebody_else_wrote_is_in_the_debate_file(self):
        text = json.dumps(debate())
        for words in THEIRS.values():
            for run in runs(words, 4): self.assertNotIn(run, text)
        # an address is built from the debate's title, which the importer wrote here, never from the claim's words
        for o in debate()['others']:
            self.assertTrue(o['address'].endswith('-' + o['id']))
            self.assertIn(KR.slug(TITLE), o['address'])

    def test_a_debate_somebody_else_started_is_kept_without_its_title(self):
        d = read(raw(started='i-them'))
        self.assertEqual(d['title'], '')
        text = json.dumps(d)
        self.assertNotIn(TITLE.rstrip('?'), text)
        self.assertNotIn(KR.slug(TITLE)[:20], text)
        self.assertIn(KR.slug(TITLE)[:20], json.dumps(debate()))
        self.assertTrue(d['address'].endswith('-900'))
        for o in d['others']: self.assertTrue(o['address'].endswith('/claim-' + o['id']), o['address'])
        # the importer's own claims keep the addresses made from his own words
        self.assertEqual([c['address'] for c in d['claims']], [c['address'] for c in debate()['claims']])

    def test_a_reply_under_a_thesis_somebody_else_wrote_is_counted_and_not_brought_in(self):
        d = read(raw(places=PLACES + [('900.20', '900.0', 0), ('900.21', '900.20', -1), ('900.22', '900.21', 1), ('900.23', '900.22', -1)],
                     extra={'900.20': ('i-them', 'Vellmark should close its old town to every car.'),
                            '900.21': ('i-me', 'Deliveries to the old town of Vellmark need vans.'),
                            '900.22': ('i-them', 'Vans can be let in before the shops open.'),
                            '900.23': ('i-me', 'A morning window for vans in Vellmark would need wardens to enforce it.')}))
        self.assertEqual(d['left_out']['under_other_thesis'], 2)
        ids = {u['id'] for u in d['under_others']} | {c['id'] for c in d['claims']}
        self.assertFalse(ids & {'900.21', '900.23'})
        self.assertFalse({o['id'] for o in d['others']} & {'900.20', '900.22'})
        self.assertTrue(all(o['parent'] for o in d['others']))
        self.assertEqual(debate()['left_out']['under_other_thesis'], 0)

    def test_a_claim_shown_in_two_places_is_kept_where_every_claim_above_it_is_the_importers(self):
        # Kialo lists 900.4 under their 900.3 first and under his own 900.9 second; it is kept under 900.9 either way
        d = read(raw(places=PLACES + [('900.4', '900.9', -1)]))
        kept = {c['id']: c for c in d['claims']}
        self.assertEqual((kept['900.4']['parent'], kept['900.4']['side']), ('900.9', 'con'))
        self.assertEqual(kept['900.13']['parent'], '900.4')
        self.assertFalse({'900.4', '900.13'} & {u['id'] for u in d['under_others']})
        # what hangs from it follows: their 900.5 now answers a kept claim, and 900.3 is still needed for 900.7
        self.assertEqual({o['id']: o['parent'] for o in d['others']}['900.5'], '900.4')
        self.assertEqual(len([c for c in d['claims'] if c['id'] == '900.4']), 1)

    def test_a_mark_is_the_same_for_the_same_words_and_cannot_be_read_back(self):
        self.assertEqual(KR.mark('A  claim.'), KR.mark('A claim.'))
        self.assertNotEqual(KR.mark('A claim.'), KR.mark('A claim!'))
        self.assertRegex(KR.mark('A claim.'), r'^[0-9a-f]{16}$')
        # the mark is of the words with Kialo's markup taken out, which is what a kept copy is compared by
        by = {o['id']: o for o in debate()['others']}
        self.assertNotIn('**', THEIRS['900.10'])
        self.assertEqual(by['900.10']['mark'], KR.mark(THEIRS['900.10']))
        self.assertNotEqual(by['900.10']['mark'], KR.mark(THEIRS_AS_SENT['900.10']))

    def test_the_published_debate_files_hold_place_and_mark_alone_for_other_people(self):
        seen = 0
        for d in B.debates():
            known = {c['id'] for c in d['claims']} | {u['id'] for u in d['under_others']} | {o['id'] for o in d.get('others', [])}
            for o in d.get('others', []):
                seen += 1
                self.assertEqual(set(o), {'id', 'parent', 'side', 'address', 'mark'}, o['id'])
                self.assertIn(o['parent'], known, o['id'])
                self.assertIn(o['side'], ('pro', 'con'), o['id'])
            for u in d['under_others']: self.assertIn(u['answers'], known, u['id'])
            kept = [c['id'] for c in d['claims']]
            self.assertEqual(len(kept), len(set(kept)), d['id'])
            self.assertFalse(set(kept) & {u['id'] for u in d['under_others']}, d['id'])
        self.assertGreater(seen, 0)


class TestWhatKialoSentStaysOutsideTheRepository(unittest.TestCase):
    def setUp(self):
        self.dir = os.path.realpath(tempfile.mkdtemp(prefix='kialo-test-'))
        self.was = (FETCH.REPO, FETCH.DEBATES, FETCH.get, FETCH.PAUSE, B.REPO, B.DEBATES, B.LEDGER, B.RESTATED)
        FETCH.DEBATES = B.DEBATES = os.path.join(self.dir, 'repo', 'debates')
        B.LEDGER, B.RESTATED = os.path.join(self.dir, 'repo', 'judged.json'), os.path.join(self.dir, 'repo', 'restated.json')
        FETCH.REPO = B.REPO = os.path.join(self.dir, 'repo')
        os.makedirs(FETCH.DEBATES)
        self.inside, self.out = os.path.join(self.dir, 'repo', 'kept'), os.path.join(self.dir, 'kept')

    def tearDown(self):
        FETCH.REPO, FETCH.DEBATES, FETCH.get, FETCH.PAUSE, B.REPO, B.DEBATES, B.LEDGER, B.RESTATED = self.was
        shutil.rmtree(self.dir, ignore_errors=True)

    def quiet(self, fn, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): fn(*args)
        return out.getvalue()

    def fake_kialo(self):
        r = raw()
        FETCH.PAUSE = 0
        FETCH.get = lambda path: r['graph'] if path.startswith('discussiongraph') else r['participants'] if path.endswith('participants') else r['discussion']

    def test_the_real_repository_is_what_the_two_checks_guard(self):
        FETCH.REPO, B.REPO = self.was[0], self.was[4]
        self.assertIsNone(FETCH.outside(os.path.join(HERE, 'kialo', 'raw')))
        self.assertIsNone(B.outside(os.path.join(HERE, 'kialo', 'debates')))
        self.assertIsNone(B.outside(os.path.join(HERE, '..', '..', 'anywhere')))
        self.assertIsNotNone(FETCH.outside(tempfile.gettempdir()))
        self.assertEqual(FETCH.REPO, B.REPO)
        # a folder in a clone, a file in a second working copy (git worktree) of one
        self.assertTrue(os.path.exists(os.path.join(B.REPO, '.git')))

    def test_fetching_keeps_the_whole_reply_only_in_a_folder_outside_the_repository(self):
        self.fake_kialo()
        for flag in ('--raw', '--reread'):
            with self.assertRaises(SystemExit):
                self.quiet(FETCH.main, [ME, '900', flag, self.inside])
        self.assertFalse(os.path.exists(self.inside))
        self.quiet(FETCH.main, [ME, '900', '--raw', self.out])
        with open(os.path.join(self.out, '900.json'), encoding='utf-8') as fh: self.assertIn(THEIRS['900.3'], fh.read())
        with open(os.path.join(FETCH.DEBATES, '900.json'), encoding='utf-8') as fh: written = json.load(fh)
        self.assertEqual({k: v for k, v in written.items() if k != 'fetched'}, {k: v for k, v in debate().items() if k != 'fetched'})

    def test_reading_a_kept_copy_again_writes_the_same_file_and_keeps_its_day(self):
        self.fake_kialo()
        self.quiet(FETCH.main, [ME, '900', '--raw', self.out])
        path = os.path.join(FETCH.DEBATES, '900.json')
        with open(path, 'w', encoding='utf-8') as fh: json.dump({'id': 900, 'fetched': '2026-01-02'}, fh)
        FETCH.get = lambda path: self.fail('reading a kept copy fetches nothing')
        self.quiet(FETCH.main, [ME, '--reread', self.out])
        with open(path, encoding='utf-8') as fh: self.assertEqual(json.load(fh), dict(debate(), fetched='2026-01-02'))

    def test_batches_that_hold_other_peoples_words_are_cut_only_outside_the_repository(self):
        self.fake_kialo()
        self.quiet(FETCH.main, [ME, '900', '--raw', self.out])
        for flag in ('--others', '--replies'):
            with self.assertRaises(SystemExit):
                self.quiet(B.main, [self.inside, flag, self.out])
        self.assertFalse(os.path.exists(self.inside))
        cut = os.path.join(self.dir, 'cut')
        self.quiet(B.main, [cut, '--others', self.out])
        with open(os.path.join(cut, 'others-1.json'), encoding='utf-8') as fh: batch = json.load(fh)
        self.assertEqual((batch['kind'], [r['id'] for r in batch['rows']]), ('others', list(ALL_FOUR)))
        self.assertIn('wait for a restatement', self.quiet(B.main, [cut, '--replies', self.out]))
        with open(B.RESTATED, 'w', encoding='utf-8') as fh: json.dump(restated(*ALL_FOUR), fh)
        self.quiet(B.main, [cut, '--replies', self.out])
        with open(os.path.join(cut, '900-r1.json'), encoding='utf-8') as fh: batch = json.load(fh)
        self.assertEqual((batch['kind'], len(batch['rows'])), ('replies', 5))

    def test_a_kept_copy_that_is_not_the_one_the_file_was_read_from_cuts_nothing(self):
        self.fake_kialo()
        self.quiet(FETCH.main, [ME, '900', '--raw', self.out])
        path = os.path.join(self.out, '900.json')
        with open(path, encoding='utf-8') as fh: kept = json.load(fh)
        for c in kept['graph']['claims']:
            if c['id'] == '900.3': c['text'] += ' And more.'
        with open(path, 'w', encoding='utf-8') as fh: json.dump(kept, fh)
        cut = os.path.join(self.dir, 'cut')
        self.assertIn('not the one its file was read from', self.quiet(B.main, [cut, '--others', self.out]))
        self.assertEqual(os.listdir(cut), [])

    def test_a_rerun_takes_away_the_batches_an_earlier_run_left(self):
        self.fake_kialo()
        self.quiet(FETCH.main, [ME, '900', '--raw', self.out])
        cut = os.path.join(self.dir, 'cut')
        self.quiet(B.main, [cut, '--others', self.out, '--size', '1'])
        self.assertEqual(sorted(os.listdir(cut)), [f'others-{n}.json' for n in (1, 2, 3, 4)])
        with open(B.RESTATED, 'w', encoding='utf-8') as fh: json.dump(restated('900.3', '900.5', '900.10'), fh)
        self.quiet(B.main, [cut, '--others', self.out, '--size', '1'])
        self.assertEqual(os.listdir(cut), ['others-1.json'])
        with open(os.path.join(cut, 'others-1.json'), encoding='utf-8') as fh: self.assertEqual([r['id'] for r in json.load(fh)['rows']], ['900.11'])


class TestTheBatches(unittest.TestCase):
    def test_a_claim_to_restate_comes_with_what_it_answers_and_the_replies_under_it(self):
        rows = B.others_rows(debate(), theirs(), {})
        self.assertEqual([r['id'] for r in rows], list(ALL_FOUR))
        self.assertEqual([r['side'] for r in rows], [SIDES[i] for i in ALL_FOUR])
        first = rows[0]
        self.assertEqual(first['text'], THEIRS['900.3'])
        self.assertEqual(first['answers'], MINE['900.2'])
        self.assertEqual(first['above'], [MINE['900.1']])
        self.assertEqual(first['title'], TITLE)
        self.assertEqual(sorted(x['text'] for x in first['replies']), sorted([MINE['900.4'], MINE['900.7']]))
        self.assertEqual({x['text']: x['side'] for x in first['replies']}, {MINE['900.4']: 'con', MINE['900.7']: 'pro'})

    def test_the_words_shown_with_it_that_are_not_the_importers_are_listed_as_such(self):
        by = {r['id']: r for r in B.others_rows(debate(), theirs(), {})}
        self.assertEqual(by['900.3']['theirs'], [])
        self.assertEqual((by['900.5']['answers'], by['900.5']['theirs']), (MINE['900.4'], [THEIRS['900.3']]))
        self.assertEqual((by['900.11']['answers'], by['900.11']['theirs']), (THEIRS['900.10'], [THEIRS['900.10']]))
        self.assertEqual(by['900.11']['above'], [MINE['900.1'], MINE['900.9']])
        self.assertNotIn('**', by['900.10']['text'])

    def test_a_claim_already_restated_is_not_handed_out_until_its_words_change(self):
        done = restated('900.3')
        self.assertEqual([r['id'] for r in B.others_rows(debate(), theirs(), done)], ['900.5', '900.10', '900.11'])
        done['900.3']['of'] = 'a-mark-of-other-words'
        self.assertEqual([r['id'] for r in B.others_rows(debate(), theirs(), done)], list(ALL_FOUR))

    def test_a_reply_waits_until_every_claim_of_somebody_elses_above_it_is_restated(self):
        def cut(*ids):
            rows, waiting = B.reply_rows(debate(), theirs(), restated(*ids))
            return sorted(r['id'] for r in rows), sorted(waiting)
        self.assertEqual(cut(), ([], ['900.12', '900.13', '900.4', '900.6', '900.7']))
        self.assertEqual(cut('900.3'), (['900.13', '900.4', '900.7'], ['900.12', '900.6']))
        # every claim of theirs above a reply, not only the nearest
        self.assertEqual(cut('900.5'), ([], ['900.12', '900.13', '900.4', '900.6', '900.7']))
        self.assertEqual(cut('900.11'), ([], ['900.12', '900.13', '900.4', '900.6', '900.7']))
        self.assertEqual(cut('900.10', '900.11'), (['900.12'], ['900.13', '900.4', '900.6', '900.7']))
        self.assertEqual(cut(*ALL_FOUR), (['900.12', '900.13', '900.4', '900.6', '900.7'], []))

    def test_a_restatement_of_words_the_claim_no_longer_has_keeps_the_reply_waiting(self):
        done = restated(*ALL_FOUR)
        done['900.3']['of'] = 'a-mark-of-other-words'
        rows, waiting = B.reply_rows(debate(), theirs(), done)
        self.assertEqual(sorted(waiting), ['900.13', '900.4', '900.6', '900.7'])
        self.assertEqual([r['id'] for r in rows], ['900.12'])

    def test_a_reply_is_read_against_the_restatement_with_the_claims_own_words_beside_it(self):
        rows, _ = B.reply_rows(debate(), theirs(), restated(*ALL_FOUR))
        by = {r['id']: r for r in rows}
        self.assertEqual((by['900.4']['answers'], by['900.4']['answers_was']), (RESTATED['900.3'], THEIRS['900.3']))
        self.assertEqual(by['900.6']['above'], [MINE['900.1'], MINE['900.2'], RESTATED['900.3'], MINE['900.4']])
        self.assertEqual((by['900.12']['answers'], by['900.12']['answers_was']), (RESTATED['900.11'], THEIRS['900.11']))
        self.assertEqual(by['900.12']['above'], [MINE['900.1'], MINE['900.9'], RESTATED['900.10']])
        # a reply to one of his own replies answers his own words, and nothing of anybody else's is beside it
        self.assertEqual(by['900.13']['answers'], MINE['900.4'])
        self.assertNotIn('answers_was', by['900.13'])
        self.assertEqual({i: by[i]['side'] for i in by}, {'900.4': 'con', '900.6': 'con', '900.7': 'pro', '900.12': 'pro', '900.13': 'pro'})
        # everything a reply's row shows of somebody else's claim, but for answers_was, is the restatement
        for r in rows:
            shown = json.dumps({k: v for k, v in r.items() if k != 'answers_was'})
            for words in THEIRS.values(): self.assertNotIn(words, shown)

    def test_a_restatement_held_for_a_person_keeps_the_replies_under_it_waiting(self):
        done = restated('900.3')
        done['900.5'] = {'hold': True, 'of': KR.mark(THEIRS['900.5']), 'debate': '900'}
        rows, waiting = B.reply_rows(debate(), theirs(), done)
        self.assertEqual(sorted(waiting), ['900.12', '900.6'])

    def test_a_claim_with_another_claim_under_it_counts_as_answered_and_is_never_dropped(self):
        by = {r['id']: r for r in B.rows_of(debate())}
        self.assertEqual(by['900.2']['answered_by'], 1)     # only 900.3, somebody else's, is under it
        self.assertEqual(by['900.9']['answered_by'], 1)
        self.assertEqual(by['900.1']['answered_by'], 2)
        rows, _ = B.reply_rows(debate(), theirs(), restated(*ALL_FOUR))
        replies = {r['id']: r for r in rows}
        self.assertEqual(replies['900.4']['answered_by'], 2)        # their 900.5 and his own 900.13
        self.assertEqual(replies['900.7']['answered_by'], 0)
        batch = {'debate': '900', 'title': TITLE, 'kind': 'replies', 'rows': [replies['900.4']]}
        found = C.check(batch, {'rows': [decision('900.4', verdict='drop', dropped='argues nothing')]})
        self.assertTrue(any('never dropped' in f for f in found), found)

    def test_a_kept_copy_that_is_not_the_one_the_file_was_read_from_is_noticed(self):
        d, t = debate(), theirs()
        self.assertEqual(B.moved(d, t), [])
        t['900.3'] += ' And more.'
        self.assertEqual(B.moved(d, t), ['900.3'])


def others_batch(): return {'kind': 'others', 'rows': B.others_rows(debate(), theirs(), {})}


def restate(i, words=None, verdict='restate', note=''):
    return {'id': i, 'verdict': verdict, 'words': RESTATED[i] if words is None else words, 'note': note}


def decision(i, verdict='keep', core='', because=(), siblings=(), address='', dropped=''):
    return {'id': i, 'verdict': verdict, 'core': core, 'because': list(because), 'siblings': list(siblings),
            'address': address, 'dropped': dropped}


SIX = ' '.join(THEIRS['900.3'].split()[1:7])        # 'will simply go around the edge'
FIVE = ' '.join(THEIRS['900.3'].split()[1:6])


class TestARestatementIsInNewWords(unittest.TestCase):
    def faults(self, *rows):
        given = {r['id'] for r in rows}
        return C.check(others_batch(), {'rows': list(rows) + [restate(i) for i in ALL_FOUR if i not in given]})

    def test_restatements_in_new_words_pass(self):
        self.assertEqual(self.faults(), [])

    def test_the_original_word_for_word_is_refused(self):
        found = self.faults(restate('900.3', THEIRS['900.3']))
        self.assertTrue(any('word for word' in f for f in found), found)

    def test_six_of_the_originals_words_in_a_row_are_refused_and_five_are_not(self):
        self.assertEqual((len(SIX.split()), C.RUN), (6, 6))
        six = f'Around the old town of Vellmark, cars {SIX} roads and keep the traffic as heavy.'
        five = f'Around the old town of Vellmark, cars {FIVE} outer roads and keep the traffic as heavy.'
        self.assertEqual((C.shared_run(six, THEIRS['900.3']), C.shared_run(five, THEIRS['900.3'])), (6, 5))
        found = self.faults(restate('900.3', six))
        self.assertTrue(any('900.3' in f and 'in a row' in f for f in found), found)
        self.assertEqual(self.faults(restate('900.3', five)), [])

    def test_the_original_with_a_few_words_changed_is_refused(self):
        # never five of its words in a row, and still plainly the author's sentence
        near = 'Drivers will merely go around the edge of that zone instead, and the traffic then moves somewhere else.'
        self.assertLess(C.shared_run(near, THEIRS['900.3']), 6)
        self.assertGreater(C.kept(THEIRS['900.3'], near), C.KEPT)
        found = self.faults(restate('900.3', near))
        self.assertTrue(any('a few words changed' in f for f in found), found)
        self.assertLess(C.kept(THEIRS['900.3'], RESTATED['900.3']), C.KEPT)

    def test_a_short_claim_is_held_to_a_shorter_run_down_to_the_whole_of_it(self):
        self.assertTrue(C.borrowed('Fees hurt the poor.', 'Fees hurt the poor most.'))
        self.assertTrue(C.borrowed('Flat fees hit poor drivers hardest.', 'In Vellmark flat fees hit poor drivers worst.'))
        self.assertFalse(C.borrowed('Flat fees hit poor drivers hardest.', 'In Vellmark flat fees hit the poor worst.'))
        self.assertTrue(C.borrowed('Taxes are theft.', 'Taxes are theft in Vellmark.'))
        self.assertTrue(C.borrowed('Cars pollute.', 'Cars pollute the old town.'))
        self.assertFalse(C.borrowed('Taxes are theft.', 'Taxation is a form of theft.'))

    def test_words_in_any_script_are_compared(self):
        self.assertIn('word for word', C.borrowed('Налоги это кража у народа.', 'Налоги это кража у народа'))
        self.assertTrue(C.borrowed('Налоги это кража у народа всей страны.', 'Да, налоги это кража у народа всей страны.'))
        self.assertIn('held for a person', C.borrowed('🙂🙂', 'A smile.'))

    def test_a_name_is_nobodys_wording_and_a_headline_is_not_a_name(self):
        said = 'The Universal Declaration of Human Rights already protects free speech in Vellmark.'
        self.assertFalse(C.borrowed(said, 'Free speech in Vellmark is already covered by the Universal Declaration of Human Rights.'))
        self.assertTrue(C.borrowed(said, 'In law the Universal Declaration of Human Rights already protects free speech everywhere.'))
        shouted = 'The Old Town Of Vellmark Must Never Charge Its Own Drivers A Fee'
        said_again = 'A slogan heard at every council meeting this past winter is that The Old Town Of Vellmark Must Never Charge anybody.'
        self.assertLess(C.kept(shouted, said_again), C.KEPT)
        self.assertIn('in a row', C.borrowed(shouted, said_again))

    def test_a_run_from_another_claim_somebody_else_wrote_is_refused(self):
        # 900.11 answers their 900.10, whose own words its writer was shown
        lifted = 'Even if most Vellmark shoppers motor in from outlying villages, a count by stallholders found hardly three buyers in ten arrive by car.'
        self.assertGreaterEqual(C.shared_run(lifted, THEIRS['900.10']), 6)
        self.assertLess(C.shared_run(lifted, THEIRS['900.11']), 5)
        found = self.faults(restate('900.11', lifted))
        self.assertTrue(any('900.11' in f and 'another claim somebody else wrote' in f for f in found), found)
        # and from a claim of the same batch that is not above it
        other = f'A count the stallholders of Vellmark ran found hardly three buyers in ten arrive by car, though cars {SIX} roads.'
        found = self.faults(restate('900.11', other))
        self.assertTrue(any('900.11' in f and 'another claim somebody else wrote' in f for f in found), found)
        # the importer's own words above it are his to repeat
        own = 'A fee to drive into the old town of Vellmark would move the cars elsewhere and leave the total unchanged.'
        self.assertGreaterEqual(C.shared_run(own, MINE['900.2']), 6)
        self.assertEqual(self.faults(restate('900.3', own)), [])

    def test_it_is_held_to_what_every_claim_on_the_site_is_held_to(self):
        for words, said in (('It would only move the traffic of Vellmark somewhere else.', 'points outside itself'),
                            ('A fee in Vellmark moves 40 percent of traffic to other roads.', 'a number the original does not'),
                            ('A fee in Vellmark moves traffic. The traffic goes to other roads.', 'more than one sentence'),
                            ('Would a fee in Vellmark only move the traffic to other roads?', 'a question')):
            found = self.faults(restate('900.3', words))
            self.assertTrue(any(said in f for f in found), (words, found))

    def test_every_claim_gets_a_restatement_or_a_hold_with_its_reason(self):
        some = C.check(others_batch(), {'rows': [restate('900.3')]})
        self.assertEqual(sorted(f for f in some if 'no decision' in f), [f'{i}: no decision' for i in sorted(ALL_FOUR) if i != '900.3'])
        self.assertTrue(any('says why' in f for f in self.faults(restate('900.5', '', 'hold'))))
        self.assertEqual(self.faults(restate('900.5', '', 'hold', 'points at a comment that is not in the file')), [])

    def test_the_rules_the_readers_are_given_are_the_rules_the_checker_holds(self):
        number = {6: 'six', 45: '45'}
        scripts = {}
        for name in ('restate.js', 'kialo.js'):
            with open(os.path.join(HERE, 'kialo', name), encoding='utf-8') as fh: scripts[name] = fh.read()
            self.assertIn(f'{number[C.RUN]} or more of', scripts[name], name)
        # the writer of a restatement has no sentence of the author's to keep, so it is told how long one may be
        self.assertIn(f'at most {number[C.MOST]} words', scripts['restate.js'])


class TestAReplyDoesNotCarryTheOtherPersonsSentence(unittest.TestCase):
    def batch(self, ident='900.4'):
        rows, _ = B.reply_rows(debate(), theirs(), restated(*ALL_FOUR))
        return {'debate': '900', 'title': TITLE, 'kind': 'replies', 'rows': [r for r in rows if r['id'] == ident]}

    def faults(self, **fields): return C.check(self.batch(), {'rows': [decision('900.4', **fields)]})

    def test_a_reply_kept_or_rewritten_in_the_persons_own_words_passes(self):
        self.assertEqual(self.faults(address=COUNTS), [])
        self.assertEqual(self.faults(verdict='rewrite', core='Traffic counts on the Vellmark ring road fell during the trial of the old town driving fee.'), [])

    def test_six_words_in_a_row_of_the_claim_it_answers_are_refused_wherever_they_are_put(self):
        lifted = f'Vellmark cars {SIX} roads, yet ring road traffic counts fell.'
        self.assertEqual(C.shared_run(lifted, THEIRS['900.3']), 6)
        own = 'Traffic counts on the Vellmark ring road fell during the trial of the old town driving fee.'
        for fields in (dict(core=lifted), dict(core=own, because=[lifted]), dict(core=own, siblings=[lifted])):
            found = self.faults(verdict='rewrite', **fields)
            self.assertTrue(any('somebody else wrote' in f for f in found), (fields, found))
        five = f'Vellmark cars {FIVE} outer roads, yet ring road traffic counts fell.'
        self.assertEqual(C.shared_run(five, THEIRS['900.3']), 5)
        self.assertEqual(self.faults(verdict='rewrite', core=five), [])

    def test_a_long_run_of_the_persons_own_words_beside_it_does_not_hide_the_lift(self):
        both = f'Traffic counts on the Vellmark ring road fell during the trial of the old town driving fee, although cars {SIX} roads.'
        self.assertGreater(C.shared_run(both, MINE['900.4']), C.shared_run(both, THEIRS['900.3']))
        found = self.faults(verdict='rewrite', core=both)
        self.assertTrue(any('somebody else wrote' in f for f in found), found)

    def test_words_of_the_claim_that_the_reply_itself_quoted_are_the_persons_to_keep(self):
        b = self.batch()
        quoting = f'Nobody in Vellmark {SIX} of the old town, because the ring road is slower.'
        b['rows'][0]['text'] = quoting
        self.assertEqual(C.check(b, {'rows': [decision('900.4')]}), [])
        self.assertEqual(C.check(b, {'rows': [decision('900.4', verdict='rewrite', core=quoting.replace('Nobody', 'No driver'))]}), [])

    def test_the_claim_it_answers_with_a_few_words_changed_is_refused(self):
        near = 'Drivers will merely go around the edge of that zone instead, and the traffic then moves somewhere else.'
        found = self.faults(verdict='rewrite', core=near)
        self.assertTrue(any('a few words changed' in f for f in found), found)

    def test_a_keep_is_the_text_as_it_stands(self):
        b = self.batch('900.6')         # two sentences that open with a pointer: not a claim as it stands
        found = C.check(b, {'rows': [decision('900.6', core='Critics of the Vellmark harbour tunnel were wrong about the tunnel.')]})
        self.assertTrue(any('a keep files the text as it stands' in f for f in found), found)
        self.assertTrue(any('more than one sentence' in f for f in found), found)
        self.assertTrue(any('more than one sentence' in f for f in C.check(b, {'rows': [decision('900.6')]})))


class Filing(unittest.TestCase):
    """A copy of the site's tables, the made-up debate, and the folders apply.py reads and writes, all thrown away."""
    CORE = 'Critics of the Vellmark harbour tunnel said drivers would be slow to use the tunnel, and the tunnel stayed empty.'
    BECAUSE = 'The harbour tunnel of Vellmark carried few cars in the years after the tunnel opened.'
    SIBLING = 'Forecasts that drivers in Vellmark change slowly have been wrong before.'

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix='kialo-test-')
        self.content = os.path.join(self.dir, 'content')
        shutil.copytree(K.CONTENT, self.content)
        for name in ('debates', 'batches', 'decisions'): os.makedirs(os.path.join(self.dir, name))
        self.debate = debate()
        self.write_debate()
        topic = K.Tables(self.content).topics[0]['key']
        with open(os.path.join(self.dir, 'topics.json'), 'w', encoding='utf-8') as fh: json.dump({'900': topic}, fh)
        self.was = (B.DEBATES, B.LEDGER, B.RESTATED, A.TOPICS, B.REPO, B.HELD)
        B.DEBATES, B.LEDGER, B.RESTATED, B.HELD = (os.path.join(self.dir, n) for n in ('debates', 'judged.json', 'restated.json', 'held.json'))
        A.TOPICS = os.path.join(self.dir, 'topics.json')
        self.before = self.pages()

    def tearDown(self):
        B.DEBATES, B.LEDGER, B.RESTATED, A.TOPICS, B.REPO, B.HELD = self.was
        shutil.rmtree(self.dir, ignore_errors=True)

    def seen(self):
        """The debate as the tools see it: without what is held for a person to check."""
        return B.set_aside(self.debate, B.held())

    def write_debate(self):
        with open(os.path.join(self.dir, 'debates', '900.json'), 'w', encoding='utf-8') as fh: json.dump(self.debate, fh)

    def pages(self): return {p['key']: p for p in K.Tables(self.content).pages}

    def texts(self): return {p.get('text') for p in self.pages().values()}

    def put(self, folder, name, value):
        with open(os.path.join(self.dir, folder, name), 'w', encoding='utf-8') as fh: json.dump(value, fh)

    def run_apply(self, *flags, only=()):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            A.main(list(flags) + [os.path.join(self.dir, 'decisions'), os.path.join(self.dir, 'batches'),
                                   '--content', self.content, '--date', '2026-12-24', '--login', 'somebody'] + list(only))
        return out.getvalue()

    def own_chains(self):
        batch = B.cut(self.seen(), B.judged())[0]
        self.put('batches', '900-1.json', batch)
        self.put('decisions', '900-1.json', {'rows': [decision(r['id']) for r in batch['rows']]})
        return [r['id'] for r in batch['rows']]

    def restate(self, *ids, hold=(), words=None, name='others-1.json'):
        rows = [r for r in B.others_rows(self.debate, theirs(), {}) if r['id'] in ids + tuple(hold)]
        self.put('batches', name, {'kind': 'others', 'rows': rows})
        self.put('decisions', name, {'rows': [restate(i, (words or {}).get(i)) for i in ids] +
                                     [restate(i, '', 'hold', f'cannot be read: "{THEIRS[i]}"') for i in hold]})
        return self.run_apply('--restated')

    def decisions(self):
        return {'900.4': decision('900.4', address=COUNTS),
                '900.6': decision('900.6', 'rewrite', self.CORE, [self.BECAUSE], [self.SIBLING],
                                  dropped=f'"See the council report." points at a report; it answered "{THEIRS["900.5"]}"'),
                '900.7': decision('900.7', 'drop', dropped=f'points at comments under "{THEIRS["900.3"]}"; it claims nothing'),
                '900.12': decision('900.12'), '900.13': decision('900.13')}

    def replies(self, **changed):
        batches, waiting = B.cut_replies(self.seen(), theirs(), B.restated(), B.judged())
        got = dict(self.decisions(), **{'900.' + k[1:]: v for k, v in changed.items()})
        for n, batch in enumerate(batches, 1):
            self.put('batches', f'900-r{n}.json', batch)
            self.put('decisions', f'900-r{n}.json', {'rows': [got[r['id']] for r in batch['rows']]})
        return sorted(waiting)

    def everything(self):
        """Own chains, every restatement, every reply: all filed."""
        self.own_chains(); self.run_apply(); self.restate(*ALL_FOUR); self.replies()
        return self.run_apply()

    def new_pages(self): return {k: p for k, p in self.pages().items() if k not in self.before}

    def by_words(self): return {p['text']: k for k, p in self.new_pages().items()}

    def sides(self, page, claim):
        return [e['side'] for e in K.Tables(self.content).edges if e.get('page') == page and e.get('claim') == claim]

    def links(self): return {(r['page'], r['address']): r['how'] for r in E.read(self.content)}

    def kept_files(self):
        """{path: sha} of everything a run may change: the tables, the links and the two records."""
        out = {}
        for folder, _, files in os.walk(self.dir):
            if os.path.basename(folder) in ('batches', 'decisions'): continue
            for f in files:
                with open(os.path.join(folder, f), 'rb') as fh: out[os.path.join(folder, f)] = hashlib.sha256(fh.read()).hexdigest()
        return out

    def everything_written(self):
        out = []
        for folder, _, files in os.walk(self.dir):
            if os.path.basename(folder) in ('batches', 'decisions'): continue     # what the readers saw, kept outside the repository
            for f in files:
                with open(os.path.join(folder, f), encoding='utf-8', errors='replace') as fh: out.append(fh.read())
        return '\n'.join(out)

    def assert_none_of_their_words(self, n=5):
        text = self.everything_written()
        for words in THEIRS.values():
            for run in runs(words, n): self.assertNotIn(run, text)


class TestTheRepliesAreFiledUnderRestatements(Filing):
    def test_the_persons_own_chains_are_filed_first_and_the_replies_wait(self):
        self.own_chains()
        said = self.run_apply()
        self.assertIn('900 filed: 3 claims', said)
        self.assertIn('no restatement yet', said)
        words = {p['text'] for p in self.new_pages().values()}
        self.assertEqual(words, {MINE['900.1'], MINE['900.2'], MINE['900.9']})

    def test_a_main_claim_already_filed_as_a_reason_becomes_a_belief_and_stays_listed(self):
        """Five of the owner's debates open with a sentence he had also posted as a reason in another one."""
        t = K.Tables(self.content)
        host = next(p['key'] for p in t.pages if p.get('kind') == 'belief')
        t.pages.append({'key': 'said-before', 'kind': 'claim', 'text': MINE['900.1'], 'parent': host})
        t.edges.append({'page': host, 'section': 'argument', 'side': 'agree', 'claim': 'said-before'})
        t.write()
        self.own_chains()
        self.assertIn('900 filed: 3 claims', self.run_apply())
        page = self.pages()['said-before']
        with open(A.TOPICS, encoding='utf-8') as fh: topic = json.load(fh)['900']
        self.assertEqual((page['kind'], page['topic'], page.get('parent')), ('belief', topic, None))
        self.assertEqual(self.sides(host, 'said-before'), ['agree'])
        self.assertEqual(self.sides('said-before', self.by_words()[MINE['900.2']]), ['agree'])
        self.assertIn('said-before', {r['key'] for r in IT.read_proposals(self.content)})
        self.assertEqual(B.judged()['900.1']['key'], 'said-before')

    def test_each_restatement_and_reply_is_filed_under_the_claim_it_answered_on_the_side_it_took(self):
        self.own_chains(); self.run_apply()
        self.assertIn('4 restatements taken', self.restate(*ALL_FOUR))
        self.assertEqual(self.replies(), [])
        said = self.run_apply()
        self.assertIn('replies filed: 4 restatements, 6 pages made from replies, 0 already on the site, 1 dropped', said)
        by = self.by_words()
        for page, claim, side in ((MINE['900.2'], RESTATED['900.3'], 'disagree'), (RESTATED['900.3'], MINE['900.4'], 'disagree'),
                                  (MINE['900.4'], RESTATED['900.5'], 'disagree'), (MINE['900.4'], MINE['900.13'], 'agree'),
                                  (RESTATED['900.5'], self.CORE, 'disagree'), (RESTATED['900.5'], self.SIBLING, 'disagree'),
                                  (self.CORE, self.BECAUSE, 'agree'),
                                  (MINE['900.9'], RESTATED['900.10'], 'agree'), (RESTATED['900.10'], RESTATED['900.11'], 'disagree'),
                                  (RESTATED['900.11'], MINE['900.12'], 'agree')):
            self.assertEqual(self.sides(by[page], by[claim]), [side], (page, claim))
        row = [e for e in K.Tables(self.content).edges if e.get('page') == by[RESTATED['900.3']] and e.get('claim') == by[MINE['900.4']]]
        self.assertIn(COUNTS, row[0]['extra'])

    def test_a_restatement_is_linked_as_the_same_claim_and_a_reply_as_brought_in(self):
        self.everything()
        by, links = self.by_words(), self.links()
        for o in self.debate['others']: self.assertEqual(links[(by[RESTATED[o['id']]], o['address'])], 'same')
        mine = {u['id']: u for u in self.debate['under_others']}
        for i in ('900.4', '900.12', '900.13'): self.assertEqual(links[(by[MINE[i]], mine[i]['address'])], 'from')
        for words in (self.CORE, self.BECAUSE, self.SIBLING): self.assertEqual(links[(by[words], mine['900.6']['address'])], 'from')
        for c in self.debate['claims']: self.assertEqual(links[(by[c['text']], c['address'])], 'from')
        ledger = B.judged()
        self.assertEqual(ledger['900.6']['key'], by[self.CORE])
        self.assertEqual(sorted(ledger['900.6']['parts'].values()), sorted([by[self.BECAUSE], by[self.SIBLING]]))
        self.assertEqual(ledger['900.3'], {'of': KR.mark(THEIRS['900.3']), 'restated': RESTATED['900.3'], 'key': by[RESTATED['900.3']], 'filed': '2026-12-24'})

    def test_no_sentence_somebody_else_wrote_reaches_the_tables_or_the_records(self):
        self.everything()
        self.assertIn(RESTATED['900.3'], self.everything_written())
        self.assert_none_of_their_words()
        # nor does what a reader wrote about a reply, which quoted the claim it answered
        ledger = B.judged()
        for i in ('900.6', '900.7'): self.assertFalse({'dropped', 'note'} & set(ledger[i]), i)
        self.assertEqual(ledger['900.7']['verdict'], 'drop')

    def test_a_reason_split_off_a_reply_that_would_argue_in_a_circle_is_left_out_and_the_rest_is_filed(self):
        """The person made one point twice and it was split two ways: the first claim rests on the third in one place,
        and the third on the first in the other."""
        self.own_chains(); self.run_apply(); self.restate(*ALL_FOUR)
        self.replies(r6=decision('900.6', 'rewrite', MINE['900.9'], [MINE['900.1'], self.BECAUSE]))
        said = self.run_apply()
        self.assertIn('replies filed', said)
        self.assertIn(f'900.6 b1 left out where it would argue in a circle: {MINE["900.1"]}', said)
        by = self.by_words()
        self.assertEqual(self.sides(by[RESTATED['900.5']], by[MINE['900.9']]), ['disagree'])
        self.assertEqual(self.sides(by[MINE['900.9']], by[self.BECAUSE]), ['agree'])
        self.assertEqual(self.sides(by[MINE['900.9']], by[MINE['900.1']]), [])
        self.assertEqual(B.judged()['900.6']['parts'], {'b2': by[self.BECAUSE]})

    def test_a_reply_that_is_itself_the_circle_stops_the_filing(self):
        self.own_chains(); self.run_apply(); self.restate(*ALL_FOUR)
        before = self.kept_files()
        self.replies(r6=decision('900.6', 'rewrite', MINE['900.2'], [self.BECAUSE]))
        said = self.run_apply()
        self.assertIn('replies STOPPED', said); self.assertIn('circular argument', said)
        changed = [f for f, sha in self.kept_files().items() if before.get(f) != sha]
        self.assertEqual([os.path.basename(f) for f in changed], ['judged.json'], 'only the reply that argues nothing is recorded')

    def test_a_restatement_the_checker_refuses_is_not_taken(self):
        self.own_chains(); self.run_apply()
        said = self.restate(*ALL_FOUR, words={'900.3': THEIRS['900.3']})
        self.assertIn('3 restatements taken', said)
        self.assertIn('word for word', said)
        self.assertEqual(sorted(B.restated()), ['900.10', '900.11', '900.5'])
        self.assert_none_of_their_words()

    def test_a_batch_of_replies_with_a_fault_files_none_of_its_replies(self):
        self.own_chains(); self.run_apply(); self.restate(*ALL_FOUR)
        lifted = f'Vellmark cars {SIX} roads, yet ring road traffic counts fell.'
        self.replies(r4=decision('900.4', 'rewrite', lifted))
        before = self.kept_files()
        said = self.run_apply()
        self.assertIn('somebody else wrote', said)
        self.assertNotIn('replies filed', said)
        self.assertEqual(self.kept_files(), before)
        self.assertEqual({p['text'] for p in self.new_pages().values()}, {MINE['900.1'], MINE['900.2'], MINE['900.9']})
        self.assert_none_of_their_words()

    def test_a_debate_with_a_fault_in_its_own_chains_files_nothing(self):
        batch = B.cut(self.debate, {})[0]
        self.put('batches', '900-1.json', batch)
        rows = [decision(r['id']) for r in batch['rows']]
        rows[1] = decision(rows[1]['id'], 'rewrite', 'It would cut traffic.')
        self.put('decisions', '900-1.json', {'rows': rows})
        before = self.kept_files()
        said = self.run_apply()
        self.assertIn('900 HELD', said)
        self.assertEqual(self.kept_files(), before)

    def test_replies_that_stop_in_the_filer_change_nothing_and_file_once_the_line_is_changed(self):
        self.own_chains(); self.run_apply(); self.restate(*ALL_FOUR)
        # a reply that says what a claim above it says would be a reason for itself
        self.replies(r6=decision('900.6', 'rewrite', MINE['900.2']))
        before, ledger = self.kept_files(), B.judged()
        said = self.run_apply()
        self.assertIn('replies STOPPED', said)
        # only the reply that argues nothing is recorded, so that it is not handed out again; no table is touched
        after = self.kept_files()
        self.assertEqual({f for f in after if after[f] != before.get(f)}, {B.LEDGER})
        self.assertEqual({k: v for k, v in B.judged().items() if k != '900.7'}, ledger)
        self.assertEqual({p['text'] for p in self.new_pages().values()}, {MINE['900.1'], MINE['900.2'], MINE['900.9']})
        self.replies()
        self.assertIn('replies filed: 4 restatements', self.run_apply())

    def test_a_reply_under_a_claim_held_for_a_person_waits_and_is_filed_by_a_later_run(self):
        self.own_chains(); self.run_apply()
        said = self.restate('900.3', '900.10', '900.11', hold=('900.5',))
        self.assertIn('3 restatements taken, 1 held for a person to read', said)
        self.assertEqual(self.replies(), ['900.6'])
        said = self.run_apply()
        self.assertIn('replies filed: 3 restatements, 3 pages made from replies', said)
        self.assertIn('900.5: held for a person to read', said)
        self.assertNotIn(RESTATED['900.5'], self.by_words())
        # the person reads it and a restatement is written: the rest is filed under the reply already on the site
        self.assertIn('1 restatements taken', self.restate('900.5'))
        self.assertEqual(self.replies(), [])
        said = self.run_apply()
        self.assertIn('replies filed: 1 restatements, 3 pages made from replies', said)
        by = self.by_words()
        self.assertEqual(self.sides(by[MINE['900.4']], by[RESTATED['900.5']]), ['disagree'])
        self.assertEqual(self.sides(by[RESTATED['900.5']], by[self.CORE]), ['disagree'])

    def test_what_the_reader_noted_about_somebody_elses_claim_is_not_kept(self):
        self.own_chains(); self.run_apply()
        said = self.restate('900.3', hold=('900.5',))
        self.assertIn(THEIRS['900.5'], said)        # printed, for the person who reads it
        with open(B.RESTATED, encoding='utf-8') as fh: kept = fh.read()
        self.assertNotIn('cannot be read', kept)
        self.assertTrue(json.loads(kept)['900.5']['hold'])
        self.assert_none_of_their_words()
        # read again on a later day, what is already recorded is left as it is
        with contextlib.redirect_stdout(io.StringIO()):
            A.main(['--restated', os.path.join(self.dir, 'decisions'), os.path.join(self.dir, 'batches'), '--date', '2026-12-25'])
        with open(B.RESTATED, encoding='utf-8') as fh: self.assertEqual(fh.read(), kept)

    def test_a_restatement_is_filed_only_with_a_reply_of_the_persons_under_it(self):
        self.own_chains(); self.run_apply(); self.restate(*ALL_FOUR)
        # no reply has been decided yet: nothing of somebody else's is filed on its own
        said = self.run_apply()
        self.assertNotIn('replies filed', said)
        self.assertEqual({p['text'] for p in self.new_pages().values()}, {MINE['900.1'], MINE['900.2'], MINE['900.9']})
        # the only reply under 900.11 is dropped: neither 900.11 nor 900.10 above it is filed, and the rest is
        self.replies(r12=decision('900.12', 'drop', dropped='argues nothing'))
        said = self.run_apply()
        self.assertIn('replies filed: 2 restatements', said)
        words = set(self.by_words())
        self.assertFalse({RESTATED['900.10'], RESTATED['900.11']} & words)
        self.assertTrue({RESTATED['900.3'], RESTATED['900.5']} <= words)

    def test_a_reply_that_argues_nothing_is_recorded_even_when_nothing_else_files(self):
        self.own_chains(); self.run_apply(); self.restate(*ALL_FOUR)
        batches, _ = B.cut_replies(self.debate, theirs(), B.restated(), B.judged())
        rows = [r for b in batches for r in b['rows'] if r['id'] == '900.7']
        self.put('batches', '900-r1.json', dict(batches[0], rows=rows))
        self.put('decisions', '900-r1.json', {'rows': [self.decisions()['900.7']]})
        said = self.run_apply()
        self.assertIn('900.7 dropped as arguing nothing', said)
        self.assertEqual(B.judged()['900.7']['verdict'], 'drop')
        handed = [r['id'] for b in B.cut_replies(self.debate, theirs(), B.restated(), B.judged())[0] for r in b['rows']]
        self.assertEqual(sorted(handed), ['900.12', '900.13', '900.4', '900.6'])

    def test_filing_the_same_decisions_twice_adds_nothing(self):
        self.everything()
        before = self.kept_files()
        said = self.run_apply()
        self.assertNotIn('filed', said)
        self.assertEqual(self.kept_files(), before)
        self.assertEqual(B.cut_replies(self.debate, theirs(), B.restated(), B.judged())[0], [])
        self.assertIn('4 already restated', self.run_apply('--restated'))
        self.assertEqual(self.kept_files(), before)

    def test_a_dry_run_changes_no_file(self):
        self.own_chains()
        before = self.kept_files()
        self.assertIn('900 filed: 3 claims', self.run_apply('--dry'))
        self.assertEqual(self.kept_files(), before)
        self.run_apply()
        self.put('batches', 'others-1.json', others_batch())
        self.put('decisions', 'others-1.json', {'rows': [restate(i) for i in ALL_FOUR]})
        before = self.kept_files()
        self.assertIn('4 restatements taken', self.run_apply('--restated', '--dry'))
        self.assertEqual(self.kept_files(), before)
        self.run_apply('--restated'); self.replies()
        before = self.kept_files()
        self.assertIn('replies filed', self.run_apply('--dry'))
        self.assertEqual(self.kept_files(), before)

    def test_a_run_for_another_debate_leaves_this_one_alone(self):
        self.own_chains()
        before = self.kept_files()
        self.assertEqual(self.run_apply(only=['901']).strip(), 'nothing to file')
        self.assertEqual(self.kept_files(), before)
        self.assertIn('900 filed: 3 claims', self.run_apply(only=['901', '900']))

    def test_a_reply_edited_against_an_earlier_restatement_waits_once_the_claim_is_restated_again(self):
        self.own_chains(); self.run_apply(); self.restate(*ALL_FOUR); self.replies()
        done = B.restated()
        done['900.3']['words'] = 'A driving fee for the old town of Vellmark would send cars onto nearby roads and leave total traffic unchanged.'
        self.put('.', 'restated.json', done)
        said = self.run_apply()
        self.assertIn('restated again', said)
        words = set(self.by_words())
        self.assertFalse({MINE['900.4'], RESTATED['900.3'], done['900.3']['words']} & words)
        self.assertIn(MINE['900.12'], words)            # the other chain is not held up

    def test_a_restatement_already_filed_keeps_its_page_whatever_is_written_afterwards(self):
        self.everything()
        before = self.kept_files()
        again = 'A driving fee for the old town of Vellmark would send cars onto nearby roads and leave total traffic unchanged.'
        # a second reader's file for the same claim, read again
        said = self.restate('900.3', words={'900.3': again}, name='others-2.json')
        self.assertIn('already restated', said)
        self.assertEqual(B.restated()['900.3']['words'], RESTATED['900.3'])
        # and the record changed by hand
        done = B.restated()
        done['900.3']['words'] = again
        self.put('.', 'restated.json', done)
        said = self.run_apply()
        self.assertNotIn('filed', said)
        self.assertNotIn('restated again', said)
        self.assertNotIn(again, self.texts())
        self.assertIn(RESTATED['900.3'], self.texts())
        rows, _ = B.reply_rows(self.debate, theirs(), B.restated(), B.judged())
        self.assertEqual({r['id']: r['answers'] for r in rows}['900.4'], RESTATED['900.3'])

    def test_a_hold_never_takes_the_place_of_a_restatement(self):
        self.own_chains(); self.run_apply(); self.restate(*ALL_FOUR)
        self.restate('900.3', '900.10', '900.11', hold=('900.5',), name='others-2.json')
        self.assertEqual(B.restated()['900.5']['words'], RESTATED['900.5'])

    def test_a_reply_whose_words_changed_after_its_batch_was_cut_waits(self):
        self.own_chains(); self.run_apply(); self.restate(*ALL_FOUR); self.replies()
        for u in self.debate['under_others']:
            if u['id'] == '900.12': u['text'] += ' The count ran for a month.'
        self.write_debate()
        said = self.run_apply()
        self.assertIn('900.12: its words changed after the batch was cut', said)
        self.assertNotIn('900.12', B.judged())
        self.assertNotIn(MINE['900.12'], self.by_words())
        self.assertIn(MINE['900.4'], self.by_words())

    def test_a_restatement_or_a_reply_that_says_what_a_page_already_says_is_filed_as_that_page(self):
        t = K.Tables(self.content)
        on_a_page = {e.get('claim') for e in t.edges if e.get('section') == 'argument'}
        there = [p for p in t.pages if p.get('kind') == 'claim' and p['key'] in on_a_page and 6 < len(p.get('text', '').split()) < 30
                 and not C.faults_of(p['text'], set(), 'x')]
        self.assertGreater(len(there), 1)
        one, two = there[0], there[-1]
        self.own_chains(); self.run_apply()
        self.restate(*ALL_FOUR, words={'900.3': one['text']})
        self.replies(r12=decision('900.12', 'rewrite', two['text']))
        said = self.run_apply()
        self.assertIn('4 restatements (1 said what a page already on the site says)', said)
        self.assertIn('1 already on the site', said)
        self.assertFalse({one['text'], two['text']} & set(self.by_words()))
        by, links, d = self.by_words(), self.links(), self.debate
        their, mine = {o['id']: o for o in d['others']}, {u['id']: u for u in d['under_others']}
        self.assertEqual(links[(one['key'], their['900.3']['address'])], 'same')
        self.assertEqual(links[(two['key'], mine['900.12']['address'])], 'same')
        self.assertEqual(self.sides(by[MINE['900.2']], one['key']), ['disagree'])
        self.assertEqual(self.sides(one['key'], by[MINE['900.4']]), ['disagree'])
        self.assertEqual(self.sides(by[RESTATED['900.11']], two['key']), ['agree'])

    def test_the_report_and_the_readers_folders_are_refused_inside_the_repository(self):
        self.own_chains(); self.run_apply()
        self.put('batches', 'others-1.json', others_batch())
        self.put('decisions', 'others-1.json', {'rows': [restate(i) for i in ALL_FOUR]})
        outside = os.path.join(tempfile.gettempdir(), 'kialo-test-report.txt')
        B.REPO = os.path.realpath(self.dir)             # as if these folders were inside the repository
        with self.assertRaises(SystemExit): self.run_apply('--restated')
        with self.assertRaises(SystemExit): self.run_apply()
        self.assertFalse(os.path.exists(B.RESTATED))
        B.REPO = self.was[4]
        with self.assertRaises(SystemExit): self.run_apply('--restated', '--report', os.path.join(HERE, 'kialo', 'report.txt'))
        self.assertFalse(os.path.exists(os.path.join(HERE, 'kialo', 'report.txt')))
        try:
            self.assertIn('4 restatements taken', self.run_apply('--restated', '--report', outside))
            with open(outside, encoding='utf-8') as fh: self.assertIn('4 restatements taken', fh.read())
        finally:
            if os.path.exists(outside): os.remove(outside)

    def test_claims_left_out_under_somebody_elses_thesis_are_said(self):
        self.debate['left_out']['under_other_thesis'] = 2
        self.write_debate()
        self.own_chains()
        self.assertIn('900: 2 claims answer a thesis somebody else wrote and are not brought in', self.run_apply())


class TestAClaimHeldForAPersonToCheck(Filing):
    def hold(self, *ids): self.put('.', 'held.json', {i: {'why': 'names a person', 'held': '2026-12-24'} for i in ids})

    def test_a_held_claim_and_everything_under_it_is_set_aside(self):
        d = B.set_aside(debate(), {'900.9': {}})
        self.assertEqual([c['id'] for c in d['claims']], ['900.1', '900.2'])
        self.assertEqual([o['id'] for o in d['others']], ['900.3', '900.5'])
        self.assertEqual(sorted(u['id'] for u in d['under_others']), ['900.13', '900.4', '900.6', '900.7'])
        self.assertEqual(d['held'], [{'id': '900.9', 'parent': '900.1'}, {'id': '900.12', 'parent': '900.11'}])
        # the claim it sat under still counts as answered, so no editor drops it for having nothing under it
        by = {r['id']: r for r in B.rows_of(d)}
        self.assertNotIn('900.9', by)
        self.assertEqual(by['900.1']['answered_by'], {r['id']: r for r in B.rows_of(debate())}['900.1']['answered_by'])
        # a reply can be held, with what is under it; a claim somebody else wrote is not held this way
        d = B.set_aside(debate(), {'900.4': {}})
        self.assertEqual(sorted(u['id'] for u in d['under_others']), ['900.12', '900.7'])
        self.assertEqual([o['id'] for o in d['others']], ['900.3', '900.10', '900.11'])
        self.assertEqual([c['id'] for c in d['claims']], ['900.1', '900.2', '900.9'])
        whole = debate()
        self.assertIs(B.set_aside(whole, {'900.3': {}, '901.1': {}}), whole)

    def test_a_held_claim_is_handed_to_no_editor_and_filed_nowhere_until_it_is_let_through(self):
        self.hold('900.9')
        self.assertEqual(self.own_chains(), ['900.1', '900.2'])
        said = self.run_apply()
        self.assertIn('900 filed: 2 claims, 2 pages made', said)
        self.assertIn('900: 2 claims are held for a person to check', said)
        self.restate('900.3', '900.5'); self.replies()
        self.assertIn('replies filed: 2 restatements', self.run_apply())
        words = set(self.by_words())
        self.assertFalse({MINE['900.9'], MINE['900.12'], RESTATED['900.10'], RESTATED['900.11']} & words)
        self.assertTrue({MINE['900.4'], RESTATED['900.3']} <= words)
        self.assertFalse({'900.9', '900.12'} & set(B.judged()))
        before = self.kept_files()
        self.assertNotIn('filed', self.run_apply())
        self.assertEqual(self.kept_files(), before)
        # let through: it is filed alone under the page the claim it answers has, and what is filed is not filed again
        self.hold()
        self.assertEqual(self.own_chains(), ['900.9'])
        pages = len(self.pages())
        said = self.run_apply()
        self.assertIn('900 filed: 1 claims under the claims filed earlier, 1 pages made, 0 already on the site', said)
        self.assertNotIn('are held', said)
        self.assertEqual(len(self.pages()), pages + 1)
        by = self.by_words()
        self.assertEqual(self.sides(by[MINE['900.1']], by[MINE['900.9']]), ['disagree'])
        self.assertEqual(self.sides(by[MINE['900.1']], by[MINE['900.2']]), ['agree'])
        address = {c['id']: c['address'] for c in self.debate['claims']}['900.9']
        self.assertEqual(self.links()[(by[MINE['900.9']], address)], 'from')
        self.assertEqual(B.judged()['900.9']['key'], by[MINE['900.9']])
        # and the replies under it follow
        self.restate('900.10', '900.11'); self.replies()
        self.assertIn('replies filed: 2 restatements, 1 pages made from replies', self.run_apply())
        by = self.by_words()
        self.assertEqual(self.sides(by[MINE['900.9']], by[RESTATED['900.10']]), ['agree'])
        self.assertEqual(self.sides(by[RESTATED['900.11']], by[MINE['900.12']]), ['agree'])
        before = self.kept_files()
        self.assertNotIn('filed', self.run_apply())
        self.assertEqual(self.kept_files(), before)

    def test_a_claim_let_through_is_filed_in_its_second_place_too(self):
        self.debate = read(raw(places=PLACES + [('900.9', '900.2', -1)]))
        self.write_debate()
        first = {c['id']: c['parent'] for c in self.debate['claims']}['900.9']
        self.assertEqual({first} | {a['parent'] for a in self.debate['also'] if a['id'] == '900.9'}, {'900.1', '900.2'})
        self.hold('900.9'); self.own_chains()
        self.assertIn('0 second places', self.run_apply())
        self.hold(); self.own_chains()
        self.assertIn('1 second places', self.run_apply())
        by = self.by_words()
        self.assertEqual(self.sides(by[MINE['900.1']], by[MINE['900.9']]), ['disagree'])
        self.assertEqual(self.sides(by[MINE['900.2']], by[MINE['900.9']]), ['disagree'])

    def test_a_claim_let_through_waits_when_the_claim_it_answers_was_dropped(self):
        self.hold('900.9'); self.own_chains(); self.run_apply()
        ledger = B.judged()
        ledger['900.1'].update(key='', verdict='drop')
        self.put('.', 'judged.json', ledger)
        self.hold()
        self.assertEqual(self.own_chains(), ['900.9'])
        before = self.kept_files()
        said = self.run_apply()
        self.assertIn('900 nothing ready', said)
        self.assertIn('900.9: the claim it answers was dropped and has no page', said)
        self.assertEqual(self.kept_files(), before)

    def test_every_claim_the_published_list_holds_is_one_of_the_accounts_in_the_debate_files(self):
        hold = B.held(self.was[5])
        mine = set()
        for d in B.debates(self.was[0], {}):
            mine |= {c['id'] for c in d['claims']} | {u['id'] for u in d['under_others']}
        self.assertEqual(sorted(set(hold) - mine), [])      # a line that names no claim would hold nothing
        for i, line in hold.items(): self.assertTrue(line.get('why') and line.get('held'), i)
        held = [h['id'] for d in B.debates(self.was[0], hold) for h in d.get('held', [])]
        self.assertTrue(set(hold) <= set(held))


if __name__ == '__main__': unittest.main()
