"""Tests for intake.py: an issue in, and rows, a vote, or a pull request out, with gh and git never called.

Every command intake.py would run goes through a runner. The tests hand it one that records what it was
asked and answers what the test needs (a push rejected once, a pull request refused), so the whole flow is
exercised, including the parts that only happen when GitHub says no, without a token or a repository.
"""
import contextlib, io, itertools, json, os, re, shutil, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ise_tables as IT
import intake as K
from similarity import FLAG, MERGE

CONTRIBUTE = ('### Page\n\n{page}\n\n### Section\n\n{section}\n\n### Side\n\n{side}\n\n### The claim\n\n{text}\n\n'
              '### Category\n\n{category}\n\n### Source\n\n{source}\n\n### URL\n\n{url}\n\n### Date checked\n\n{date}\n\n'
              '### Why it bears on the page\n\n{why}')
# the form as it arrived before the category, URL and date fields existed; intake still has to read it
CONTRIBUTE_OLD = ('### Page\n\n{page}\n\n### Section\n\n{section}\n\n### Side\n\n{side}\n\n### The claim\n\n{text}\n\n'
                  '### Source\n\n{source}\n\n### Why it bears on the page\n\n{why}')
BELIEF = ('### The belief\n\n{text}\n\n### Topic\n\n{topic}\n\n### A reason to agree\n\n{agree}\n\n'
          '### A reason to disagree\n\n{disagree}\n\n### Source\n\n{source}')
VOTE = '### Page\n\n{page}\n\n### Vote\n\n{vote}\n\n### Why\n\n{why}'
# the vote form since it took the page a claim is a row on, for a vote on whether it bears there
VOTE_ON = '### Page\n\n{page}\n\n### Vote\n\n{vote}\n\n### On page\n\n{on}\n\n### Why\n\n{why}'
NONE = '_No response_'
# the cost or benefit fields, as the form renders them after Date checked
ESTIMATE = ('\n\n### Estimate\n\n{magnitude}\n\n### Low end\n\n{mag_low}\n\n### High end\n\n{mag_high}\n\n'
            '### Units\n\n{units}\n\n### Who gains or pays\n\n{who}')


def bare(e):
    """A row without the who-and-when every submission stamps on it (tested on its own, in
    test_every_row_a_submission_adds_says_who_added_it_and_when), so a shape test reads as the shape."""
    e = dict(e)
    x = {k: v for k, v in IT.parse_extra(e.get('extra')).items() if k not in ('added_by', 'added')}
    if x: e['extra'] = IT.fmt_extra(x)
    else: e.pop('extra', None)
    return e


def small_corpus():
    """A belief with one row in every section the forms can add to, written as a content folder."""
    pages = [dict(key='a', kind='belief', text='Cities should plant more trees.', topic='t'),
             dict(key='b', kind='belief', text='Cities should pave their parks.', topic='t'),
             dict(key='r1', kind='claim', text='Trees cool the streets beneath them.', parent='a'),
             dict(key='r2', kind='claim', text='Trees cost money to water and prune.', parent='a'),
             dict(key='e1', kind='claim', text='Shaded streets measure cooler than bare ones.', parent='a'),
             dict(key='c1', kind='claim', text='Summer street temperature is a fair yardstick for tree planting.', parent='a'),
             dict(key='p1', kind='claim', text='Planted blocks will read cooler within five years.', parent='a'),
             dict(key='k1', kind='claim', text='Cooler streets reduce heat illness.', parent='a'),
             dict(key='i1', kind='interest', text='Residents need cool streets in summer.'),
             dict(key='s1', kind='claim', text='Parks cost more to keep than pavement.', parent='b')]
    edges = [dict(page='a', section='argument', side='agree', claim='r1'), dict(page='a', section='argument', side='disagree', claim='r2'),
             dict(page='a', section='evidence', side='agree', claim='e1', source='City survey, 2020'), dict(page='a', section='criterion', claim='c1'),
             dict(page='a', section='prediction', side='agree', claim='p1', deadline='By 2031; the city heat map'),
             dict(page='a', section='cba', side='agree', claim='k1', category='cases', magnitude='10'),
             dict(page='a', section='interest', side='agree', claim='i1'),
             dict(page='b', section='argument', side='agree', claim='s1')]
    d = tempfile.mkdtemp(prefix='intake-')
    # the topic has sides, so a typed position cell filed on it has a Direction table to appear in
    IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='cities should do more about trees')])
    return d


class Runner:
    """Records every command. `fail` maps a command prefix (as a tuple) to how many times it fails first,
    and `say` maps a prefix to the output it prints."""

    def __init__(self, fail=None, say=None):
        self.log, self.fail, self.say = [], dict(fail or {}), dict(say or {})

    def __call__(self, args, cwd=None):
        self.log.append(list(args))
        # a fresh repository has no branch for the issue unless a test says so
        if args[:2] == ['git', 'ls-remote'] and not any(tuple(args[:len(p)]) == p for p in list(self.say) + list(self.fail)): return 1, ''
        for prefix, n in list(self.fail.items()):
            if tuple(args[:len(prefix)]) == prefix and n > 0:
                self.fail[prefix] = n - 1
                return 1, self.say.get(prefix, 'refused')
        for prefix, out in self.say.items():
            if tuple(args[:len(prefix)]) == prefix: return 0, out
        return 0, ''

    def ran(self, *prefix):
        return [a for a in self.log if tuple(a[:len(prefix)]) == prefix]


def event(body, label, number=7, login='ann', title='Reason to agree: something'):
    return {'issue': {'number': number, 'title': title, 'body': body, 'labels': [{'name': label}],
                      'user': {'login': login}, 'created_at': '2026-09-29T10:00:00Z', 'state': 'open'},
            'repository': {'html_url': 'https://github.com/x/y', 'default_branch': 'master'}}


def contribute(page='a', section='argument', side='agree', text='', source=NONE, why=NONE, category=NONE, url=NONE, date=NONE, estimate=None, **kw):
    body = CONTRIBUTE.format(page=page, section=section, side=side, text=text, source=source, why=why, category=category, url=url, date=date)
    if estimate is not None:
        est = ESTIMATE.format(**{k: estimate.get(k) or NONE for k in ('magnitude', 'mag_low', 'mag_high', 'units', 'who')})
        body = body.replace('\n\n### Why it bears', est + '\n\n### Why it bears')
    return event(body, 'contribution', **kw)


class TestAPostFromGitHubsPhoneApp(unittest.TestCase):
    """The app keeps an issue's title and drops the form's fields, so a phone's title says where the post goes."""
    CLAIM = 'Street trees drop limbs: parked cars pay for it [every] winter.'

    def read(self, title, body=None, form='contribution'): return K.submission(event(body, form, title=title)['issue'])

    def test_the_title_stands_in_for_the_missing_fields(self):
        sub = self.read(f'Reason to disagree: {self.CLAIM} [a argument disagree]')
        f = sub['fields']
        self.assertEqual((f['text'], f['page'], f['section'], f['side'], f['why']), (self.CLAIM, 'a', 'argument', 'disagree', ''))
        self.assertEqual(sub['title'], f'Reason to disagree: {self.CLAIM}', 'the ending would reach the commit message')
        self.assertFalse(sub['dropped'])

    def test_what_was_typed_in_the_empty_box_is_kept(self):
        self.assertEqual(self.read(f'Reason to agree: {self.CLAIM} [a argument agree]', 'From my own street.')['fields']['why'], 'From my own street.')
        self.assertEqual(self.read(f'Reason to agree: {self.CLAIM} [a argument agree]', self.CLAIM)['fields']['why'], '')
        f = self.read('Its linkage is weak: [a argument disagree truth.reason-against r1]', 'It is about another street.')['fields']
        self.assertEqual((f['text'], f['tag'], f['row'], f['why']), ('It is about another street.', 'truth.reason-against', 'r1', ''))

    def test_what_a_link_calls_a_post_is_never_filed_as_the_claim(self):
        for named in ('Reason to disagree: it is a straw man:', 'An official record: a statute, ruling or sworn filing:', 'Counterexample:'):
            f = self.read(f'{named} [a argument disagree]', 'Oaks shed no limbs.')['fields']
            self.assertEqual((f['text'], f['why']), ('Oaks shed no limbs.', ''))
            self.assertEqual(self.read(f'{named} [a argument disagree]')['fields']['text'], '')

    def test_a_category_comes_through_and_a_dropped_field_is_named_in_the_refusal(self):
        f = self.read('Position: Cities should plant oaks. [t direction agree =+50 +]')
        self.assertEqual((f['fields']['category'], f['dropped']), ('+50', True))
        run = Runner()
        self.assertTrue(K.tell_the_sender(event(None, 'contribution', title='Definition: Any place with a mayor. [a definition agree +]'),
                                          K.IntakeError('a definition needs the term being defined'), run))
        self.assertIn('paste the copied post', ' '.join(run.ran('gh', 'issue', 'comment')[0]))

    def test_the_title_says_which_form_when_the_label_did_not_stick(self):
        for title, form in (('Reason to agree: A claim. [a argument agree]', 'contribution'), ('Belief: A claim. [belief]', 'belief')):
            self.assertEqual(K.submission({'number': 1, 'title': title, 'body': None, 'labels': []})['form'], form)
        with self.assertRaisesRegex(K.IntakeError, K.NOT_OURS): K.submission({'number': 1, 'title': 'Search is slow [bug]', 'body': None, 'labels': []})

    def test_a_belief_comes_through_with_its_topic(self):
        f = self.read('Belief: Cities should plant oaks. [belief Food + farming +]', 'City survey, 2020', form='belief')
        self.assertEqual((f['fields']['topic'], f['fields']['why'], f['dropped']), ('Food + farming', 'City survey, 2020', True))
        f = self.read('Proposed belief: Cities should plant oaks. [belief Trees and parks]', form='belief')['fields']
        self.assertEqual((f['text'], f['topic']), ('Cities should plant oaks.', 'Trees and parks'))
        f = self.read('Belief: Cities should plant oaks. [belief +]', form='belief')
        self.assertEqual((f['fields']['topic'], f['dropped']), ('', True), 'the mark that more was typed is no topic')

    def test_the_fields_win_when_they_arrived(self):
        sub = K.submission(contribute(text='The field.', side='agree', title='Reason to disagree: The title. [b evidence disagree +]')['issue'])
        self.assertEqual((sub['fields']['text'], sub['fields']['page'], sub['fields']['side']), ('The field.', 'a', 'agree'))
        self.assertFalse(sub['dropped'])

    def test_a_title_that_does_not_say_where_is_not_guessed_at(self):
        run = Runner()
        for title in ('Reason to disagree: a claim cut at sixty lett', 'Reason to agree: [a argument agree]', 'Reason to agree: A claim. [belief]'):
            with self.assertRaisesRegex(K.IntakeError, 'has no words in it', msg=title):
                K.process(event(None, 'contribution', title=title), content=small_corpus(), run=run)

    def test_it_is_filed_and_the_sender_is_told_what_was_dropped(self):
        for more in ('', ' +'):
            with self.subTest(more=more):
                run = Runner(say={('gh', 'pr', 'create'): 'https://github.com/x/y/pull/9'})
                done = K.process(event(None, 'contribution', title=f'Reason to disagree: {self.CLAIM} [a argument disagree{more}]'),
                                 content=small_corpus(), run=run)
                self.assertEqual((done['did'], done['edges'][0]['page'], done['edges'][0]['side'], done['pages'][0]['text']),
                                 ('pr', 'a', 'disagree', self.CLAIM))
                said = ' '.join(' '.join(c) for c in run.ran('gh', 'issue', 'comment'))
                self.assertIn('Thank you.', said)
                self.assertEqual('phone app drops' in said, bool(more))

    def test_a_claim_the_site_has_stays_open_while_something_typed_is_missing(self):
        for more, (kind, title, box) in itertools.product(('', ' +'), (
                ('contribution', 'Reason to agree: Trees cool the streets beneath them. [a argument agree%s]', None),
                ('belief', 'Belief: Cities should plant more trees. [belief%s]', 'From my own street.'))):
            with self.subTest(more=more, form=kind):
                run = Runner()
                done = K.process(event(box, kind, title=title % more), content=small_corpus(), run=run)
                said = ' '.join(' '.join(c) for c in run.ran('gh', 'issue', 'comment'))
                self.assertEqual((done['did'], bool(run.ran('gh', 'issue', 'close')), 'paste the copied post' in said),
                                 ('request', False, True) if more else ('duplicate', True, False))
                self.assertEqual('What you typed in the empty box ("From my own street.")' in said, kind == 'belief', said)


class TestReadingTheForm(unittest.TestCase):

    def test_a_contribution_form_parses_into_its_fields(self):
        sub = K.submission(contribute(text='Street trees drop limbs on parked cars.', source='City works log, 2025', why='It is a cost of planting.',
                                      url='https://city.example/works', date='2026-09-28')['issue'])
        self.assertEqual(sub['form'], 'contribution')
        self.assertEqual(sub['fields'], {'page': 'a', 'section': 'argument', 'side': 'agree',
                                         'text': 'Street trees drop limbs on parked cars.', 'category': '',
                                         'source': 'City works log, 2025', 'url': 'https://city.example/works', 'date': '2026-09-28',
                                         'magnitude': '', 'mag_low': '', 'mag_high': '', 'units': '', 'who': '', 'reading': '',
                                         'why': 'It is a cost of planting.', 'tag': '', 'row': ''})
        self.assertEqual((sub['number'], sub['login'], sub['date']), (7, 'ann', '2026-09-29'))

    def test_a_form_from_before_the_new_fields_still_parses(self):
        body = CONTRIBUTE_OLD.format(page='a', section='evidence', side='agree', text='Anything.', source=NONE, why=NONE)
        ev = event(body, 'nothing'); ev['issue']['labels'] = []
        sub = K.submission(ev['issue'])
        self.assertEqual(sub['form'], 'contribution')
        self.assertEqual((sub['fields']['url'], sub['fields']['date'], sub['fields']['category']), ('', '', ''))

    def test_an_issue_filed_before_a_label_was_renamed_still_parses(self):
        """The form's Row field became Belief listed on the page and then Argument listed on the page; an issue that still
        carries either old heading reads the same."""
        new, old, mid = contribute(text='Anything.'), contribute(text='Anything.'), contribute(text='Anything.')
        new['issue']['body'] += '\n\n### Kind of post\n\nlink.irrelevant\n\n### Argument listed on the page\n\nr1'
        old['issue']['body'] += '\n\n### Kind of post\n\nlink.irrelevant\n\n### Row\n\nr1'
        mid['issue']['body'] += '\n\n### Kind of post\n\nlink.irrelevant\n\n### Belief listed on the page\n\nr1'
        a, b, m = K.submission(new['issue']), K.submission(old['issue']), K.submission(mid['issue'])
        self.assertEqual((a['fields']['tag'], a['fields']['row']), ('link.irrelevant', 'r1'))
        self.assertEqual(a['fields'], b['fields'])
        self.assertEqual(a['fields'], m['fields'])

    def test_a_belief_form_parses_and_no_response_reads_as_empty(self):
        body = BELIEF.format(text='Cities should ban leaf blowers.', topic='Cities', agree='They are loud.', disagree=NONE, source=NONE)
        sub = K.submission(event(body, 'belief')['issue'])
        self.assertEqual(sub['form'], 'belief')
        self.assertEqual(sub['fields'], {'text': 'Cities should ban leaf blowers.', 'topic': 'Cities',
                                         'agree': 'They are loud.', 'disagree': '', 'source': ''})

    def test_a_vote_form_parses(self):
        sub = K.submission(event(VOTE.format(page='a', vote='disagree', why=NONE), 'vote')['issue'])
        self.assertEqual(sub['form'], 'vote')
        self.assertEqual(sub['fields'], {'page': 'a', 'vote': 'disagree', 'on': '', 'why': ''})
        sub = K.submission(event(VOTE_ON.format(page='r1', vote='agree', on='a', why=NONE), 'vote')['issue'])
        self.assertEqual(sub['fields'], {'page': 'r1', 'vote': 'agree', 'on': 'a', 'why': ''})

    def test_the_form_is_known_from_its_headings_when_the_label_did_not_stick(self):
        ev = contribute(text='Anything.')
        ev['issue']['labels'] = []
        self.assertEqual(K.submission(ev['issue'])['form'], 'contribution')
        ev = event(VOTE.format(page='a', vote='agree', why=NONE), 'nothing')
        self.assertEqual(K.submission(ev['issue'])['form'], 'vote')

    def test_an_issue_from_no_form_is_refused_rather_than_guessed(self):
        with self.assertRaises(K.IntakeError):
            K.submission({'number': 1, 'body': 'I found a bug in the search box.', 'labels': [{'name': 'bug'}]})

    def test_a_multi_line_value_keeps_its_lines_and_windows_line_ends_are_fine(self):
        body = CONTRIBUTE_OLD.format(page='a', section='argument', side='agree', text='Line one.\nLine two.', source=NONE, why=NONE).replace('\n', '\r\n')
        self.assertEqual(K.parse_body(body)['The claim'], 'Line one.\nLine two.')


class TestTheFlow(unittest.TestCase):
    """Each test gets its own copy of the small content folder, so what one appends the next does not see."""

    @classmethod
    def setUpClass(cls):
        try:
            import render_site  # noqa: F401
        except ImportError as e:
            raise unittest.SkipTest(f'openpyxl missing: {e}')
        cls.src = small_corpus()
        cls.matcher = K.Matcher(cls.src)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.src, ignore_errors=True)

    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='intake-')
        for f in os.listdir(self.src): shutil.copy(os.path.join(self.src, f), self.d)
        self.run = Runner(say={('gh', 'pr', 'create'): 'https://github.com/x/y/pull/9\n'})

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def go(self, ev, run=None):
        return K.process(ev, content=self.d, run=run or self.run, matcher=self.matcher, root=self.d, workbook='/x/ISE_Data_Entry.xlsx')

    def tables(self):
        p, e = IT.read_csv(self.d)
        return {r['key']: r for r in p}, e

    path = property(lambda self: os.path.join(self.d, 'votes.csv'))

    def votes(self): return K.read_votes(self.path)

    def told(self, n): return self.run.ran('gh', 'issue', 'comment', n)[-1][-1]

    # ---------------------------------------------------------------- a kind of post
    def tagged(self, tag, row='r1', text='Cool streets in one summer do not show trees pay for themselves.', side='agree', **kw):
        body = contribute(side=side, text=text, **kw)
        body['issue']['body'] += f'\n\n### Kind of post\n\n{tag}\n\n### Argument listed on the page\n\n{row}'
        return self.go(body)

    def test_a_relevance_challenge_opens_the_rows_linkage_page_and_files_there(self):
        done = self.tagged('link.irrelevant')
        self.assertEqual(done['did'], 'pr')
        pages, edges = self.tables()
        row = next(e for e in edges if e['page'] == 'a' and e['claim'] == 'r1')
        lp = pages[row['link']]
        self.assertEqual((lp['kind'], lp['x'], lp['y'], lp['type'], lp['direction']), ('linkage', 'r1', 'a', 'Argument', 'Supports'))
        # named and parented as the stored pages are, the same way a Reason Outline opens one (intake.factor_page)
        self.assertTrue(lp['key'].startswith('argu-trees-cool-streets-'), lp['key'])
        self.assertEqual(lp['parent'], 'a')
        new = [e for e in edges if e['page'] == lp['key']]
        self.assertEqual([(e['section'], e['side']) for e in new], [('argument', 'disagree')])
        self.assertEqual(IT.parse_extra(new[0]['extra'])['tag'], 'link.irrelevant')
        self.assertEqual(pages[new[0]['claim']]['parent'], lp['key'])
        self.assertTrue(any('Opened the linkage page' in n for n in done['notes']))

    def test_a_helping_argument_is_filed_on_the_linkage_page_as_what_the_link_needs(self):
        import render_site as RS
        done = self.tagged('link.needs', text='A cooler street is a good reason to plant a tree.')
        self.assertEqual(done['did'], 'pr')
        pages, edges = self.tables()
        lp = next(e for e in edges if e['page'] == 'a' and e['claim'] == 'r1')['link']
        self.assertEqual(pages[lp]['kind'], 'linkage')
        new = [e for e in edges if e['page'] == lp]
        self.assertEqual([(e['section'], e['side']) for e in new], [('assumption', 'agree')])
        c = RS.Corpus(self.d, 'x')
        self.assertEqual([c.key[d['id']] for d in c.helping(c.tabs[lp])], [new[0]['claim']])

    def test_a_reason_that_a_helping_argument_is_not_needed_opens_that_listings_own_linkage_page(self):
        import render_site as RS
        self.tagged('link.needs', text='A cooler street is a good reason to plant a tree.')
        pages, edges = self.tables()
        lp = next(e for e in edges if e['page'] == 'a' and e['claim'] == 'r1')['link']
        helper = next(e for e in edges if e['page'] == lp)['claim']
        body = contribute(side='disagree', text='Trees pay for themselves in clean air alone.', page=lp)
        body['issue']['body'] += f'\n\n### Kind of post\n\nlink.irrelevant\n\n### Argument listed on the page\n\n{helper}'
        self.assertEqual(self.go(body)['did'], 'pr')
        c = RS.Corpus(self.d, 'x')
        d = c.helping(c.tabs[lp])[0]
        self.assertTrue(d.get('link'), 'the helping argument has no linkage page of its own')
        self.assertAlmostEqual(c.link_shown(d['link']), 0.5)

    def test_a_report_that_a_prediction_came_true_files_on_the_predictions_own_page_as_a_record_of_what_happened(self):
        """The two forms on the predictions page post this kind, about the prediction's row on its belief."""
        import outcome as O, render_site as RS
        done = self.tagged('test.came-true', row='p1', section='evidence', text='It happened: the 2031 heat map shows planted blocks two degrees cooler.',
                           source='City heat map, 2031')
        self.assertEqual(done['did'], 'pr')
        pages, edges = self.tables()
        new = [e for e in edges if e['page'] == 'p1']
        self.assertEqual([(e['section'], e['side'], IT.parse_extra(e['extra']).get('tag')) for e in new], [('evidence', 'agree', 'test.came-true')])
        c = RS.Corpus(self.d, 'x')
        yes, no = O.records(c, c.tabs['p1'])
        self.assertEqual(([c.key[d['id']] for d in yes], no), ([new[0]['claim']], []))
        self.assertIsNotNone(c.stats(c.tabs['a'])['outcome'])

    def test_a_second_challenge_to_the_same_row_uses_the_page_the_first_opened(self):
        self.tagged('link.irrelevant')
        self.tagged('fallacy.straw-man', text='The reason answers a claim nobody on the other side makes.', number=8)
        pages, edges = self.tables()
        self.assertEqual(sum(1 for p in pages.values() if p['kind'] == 'linkage'), 1)
        lk = next(e for e in edges if e['page'] == 'a' and e['claim'] == 'r1')['link']
        self.assertEqual(sorted(IT.parse_extra(e['extra'])['tag'] for e in edges if e['page'] == lk), ['fallacy.straw-man', 'link.irrelevant'])

    def test_an_importance_challenge_opens_an_importance_page(self):
        self.tagged('imp.less', row='e1', text='The survey covered three blocks in one city.')
        pages, edges = self.tables()
        ip = pages[next(e for e in edges if e['page'] == 'a' and e['claim'] == 'e1')['imp']]
        self.assertEqual((ip['kind'], ip['rowkind']), ('importance', 'supporting finding'))

    def test_a_premise_challenge_lands_on_the_rows_own_page(self):
        self.tagged('truth.premise-false', text='Street trees in dense downtowns cool the air by less than a degree.')
        pages, edges = self.tables()
        new = [e for e in edges if e['page'] == 'r1']
        self.assertEqual([(e['section'], e['side']) for e in new], [('argument', 'disagree')])

    def test_a_type_with_one_side_files_on_it_whatever_side_was_picked(self):
        self.tagged('link.irrelevant', side='agree')
        _, edges = self.tables()
        lk = next(e for e in edges if e['page'] == 'a' and e['claim'] == 'r1')['link']
        self.assertEqual({e['side'] for e in edges if e['page'] == lk}, {'disagree'})

    def test_a_post_filed_before_the_row_field_was_renamed_still_reads(self):
        """The form's field was labelled Row until December 2026. An issue filed then, or a post copied as text from
        an older page, carries that heading, and it must still name the belief the post is about."""
        body = contribute(side='agree', text='Cool streets in one summer do not show trees pay for themselves.')
        body['issue']['body'] += '\n\n### Kind of post\n\nlink.irrelevant\n\n### Row\n\nr1'
        self.assertEqual(K.submission(body['issue'])['fields']['row'], 'r1')
        self.assertEqual(self.go(body)['did'], 'pr')

    def test_an_unknown_kind_or_a_missing_row_is_refused_with_the_reason(self):
        with self.assertRaisesRegex(K.IntakeError, 'not a kind of post'): self.tagged('link.nonsense')
        with self.assertRaisesRegex(K.IntakeError, 'put that argument\'s key under "Argument listed on the page"'): self.tagged('link.irrelevant', row=NONE)
        with self.assertRaisesRegex(K.IntakeError, 'not listed on'): self.tagged('link.irrelevant', row='s1')
        with self.assertRaisesRegex(K.IntakeError, 'not listed on a page'): self.tagged('house.vote')

    # ---------------------------------------------------------------- duplicates
    def test_the_measure_puts_an_exact_duplicate_first_at_or_above_merge(self):
        near = self.matcher.nearest('Trees cool the streets beneath them.')
        self.assertEqual(near[0]['key'], 'r1')
        self.assertGreaterEqual(near[0]['score'], MERGE)

    def test_a_rewording_lands_between_flag_and_merge(self):
        near = self.matcher.nearest('The streets beneath trees are cooler.')
        self.assertEqual(near[0]['key'], 'r1')
        self.assertGreaterEqual(near[0]['score'], FLAG)
        self.assertLess(near[0]['score'], MERGE)

    def test_an_unrelated_claim_matches_nothing(self):
        self.assertEqual(self.matcher.nearest('Bike lanes reduce traffic deaths.'), [])

    def test_one_word_swapped_for_its_opposite_is_a_new_claim_not_a_vote(self):
        """'warm' for 'cool' reads as a near copy to the measure, which counts shared words, and says the opposite.
        It must get a page of its own, never be counted as a vote for the claim it contradicts."""
        text = 'Trees warm the streets beneath them.'
        self.assertGreaterEqual(self.matcher.nearest(text)[0]['score'], MERGE, 'the pair no longer reads alike, so this proves nothing')
        done = self.go(contribute(text=text))
        self.assertEqual(done['did'], 'pr')
        self.assertEqual([p['text'] for p in done['pages']], [text])

    def test_a_duplicate_becomes_a_vote_for_the_existing_claim_and_adds_no_rows(self):
        before = self.tables()
        done = self.go(contribute(side='disagree', text='Trees cool the streets beneath them.'))
        self.assertEqual(done['did'], 'duplicate'); self.assertEqual(done['key'], 'r1')
        self.assertEqual(self.tables(), before, 'a duplicate must not add rows')
        votes = K.read_votes(os.path.join(self.d, 'votes.csv'))
        self.assertEqual(votes, [{'key': 'r1', 'login': 'ann', 'vote': 'agree', 'issue': '7', 'date': '2026-09-29', 'on': ''}])
        self.assertTrue(self.run.ran('git', 'push', 'origin', 'HEAD:master'))
        self.assertTrue(self.run.ran('gh', 'workflow', 'run', 'pages.yml', '--ref', 'master'), 'a vote pushed with the workflow token starts no build by itself')
        self.assertTrue(self.run.ran('gh', 'issue', 'edit', '7', '--add-label', 'duplicate'))
        self.assertTrue(self.run.ran('gh', 'issue', 'close', '7'))
        comment = self.run.ran('gh', 'issue', 'comment', '7')[0][-1]
        self.assertIn('already listed on that page as a reason to agree, and a page lists a claim once', comment); self.assertIn('p/r1.html', comment)
        self.assertIn('never moves a score', comment)
        self.assertFalse(self.run.ran('gh', 'pr', 'create'))

    def test_what_was_typed_in_a_box_the_entry_has_no_place_for_is_named_in_the_reply(self):
        """GitHub's own form shows every box for every kind of entry. What an entry has no place for is not filed, so the sender
        and the maintainer are told, in words that notify nobody and close no other issue."""
        typed = dict(category='Fixes #12', estimate=dict(magnitude='40', who='@bob'))
        self.go(contribute(text='Street trees drop limbs on parked cars every storm.', why='It resolves #3.', **typed))
        reply = self.run.ran('gh', 'issue', 'comment', '7')[-1][-1]; body = self.run.ran('gh', 'pr', 'create')[-1]; body = body[body.index('--body') + 1]
        for text in (reply, body):
            self.assertIn('Not filed: Category ("Fixes \uff0312"). A category is where an entry stands on a topic page', text)
            self.assertIn('Not filed: Estimate ("40"), Who gains or pays ("\uff20bob"). An estimate, its units, and who gains or pays go with a cost or a benefit.', text)
            self.assertNotRegex(text, r'#(?:12|3)\b|@bob')
        self.assertIn('It resolves \uff033.', body); self.assertIn('Closes #7', body)
        # the claim is on the page already: what its entry has a place for is left for somebody to read, and the rest is named
        done = self.go(contribute(text='Trees cool the streets beneath them.', source='City survey', why='See\nthe map. ' + 'x' * 900, number=8, **typed)); self.assertEqual(done['did'], 'request')
        reply = self.run.ran('gh', 'issue', 'comment', '8')[-1][-1]
        self.assertIn('is not on the entry yet: Source ("City survey"), Why it bears on the page ("See the map. xxx', reply)
        self.assertIn('Not filed: Category ("Fixes \uff0312"). A category is where', reply); self.assertIn('Not filed: Estimate ("40"), Who gains or pays ("\uff20bob"). An estimate', reply); self.assertLess(len(reply), 1500)
        done = self.go(contribute(text='Trees cool the streets beneath them.', number=13, **typed)); self.assertEqual(done['did'], 'duplicate')
        reply = self.run.ran('gh', 'issue', 'comment', '13')[-1][-1]; self.assertEqual(reply.count('Not filed: '), 2); self.assertIn('Not filed: Category ("Fixes \uff0312"). A category is where', reply)
        # a claim typed on its own page has no entry there: everything typed beside it is named, with the page it can be added on
        done = self.go(contribute(page='r1', text='Trees cool the streets beneath them.', source='City survey', number=14)); self.assertEqual(done['did'], 'duplicate')
        reply = self.run.ran('gh', 'issue', 'comment', '14')[-1][-1]; self.assertIn('Not filed: Source ("City survey"). What you typed can be added on the page of the claim: ', reply); self.assertIn('p/r1.html#take-part', reply)
        # and it is on the site but not on this page: what the new entry takes is filed, and the rest is named
        done = self.go(contribute(page='b', text='Trees cool the streets beneath them.', number=9, **typed)); self.assertEqual(done['did'], 'placed')
        self.assertIn('Not filed: Category', self.run.ran('gh', 'issue', 'comment', '9')[-1][-1])
        # the box that names a listed argument is read only with a kind of post that is about one
        ev = contribute(text='Street trees hide the signs of shops.', number=11); ev['issue']['body'] += '\n\n### Argument listed on the page\n\nr1'
        self.go(ev); self.assertIn('Not filed: Argument listed on the page ("r1"). The Respond link beside an argument fills in that box', self.run.ran('gh', 'issue', 'comment', '11')[-1][-1])
        self.tagged('link.irrelevant', text='A cool street in one summer says nothing of the next.', number=12); self.assertNotIn('Not filed', self.run.ran('gh', 'issue', 'comment', '12')[-1][-1])
        # a form with no such box filled in is told nothing of the kind
        self.go(contribute(text='Street trees lift the sidewalk beside them.', source='City survey', number=10)); self.assertNotIn('Not filed', self.run.ran('gh', 'issue', 'comment', '10')[-1][-1])

    def test_something_new_about_a_claim_the_page_lists_is_left_open_for_the_maintainer(self):
        """A newer reading of a yardstick, another source or a new figure, sent with the words of an entry the page has. A post
        changes no entry, so the issue used to close as a duplicate and the reading went with it."""
        pages, edges = IT.read_csv(self.d)
        pages.append(dict(key='w1', kind='media', text='Street Notes', where_found='City Press, 2024, https://example.org/notes')); edges.append(dict(page='a', section='media', side='agree', claim='w1'))
        for e in edges:
            if e['claim'] == 'e1': e['extra'] = 'url: https://example.org/survey'
            if e['claim'] == 'k1': e['who'] = 'i1'
        IT.write_csv(pages, edges, self.d, topics=IT.read_topics(self.d)); self.matcher = K.Matcher(self.d)
        before = self.tables()
        with_reading = lambda text, **kw: (lambda ev: (ev['issue'].update(body=ev['issue']['body'] + f'\n\n### Latest reading\n\n{text}'), ev)[1])(
            contribute(section='criterion', text='Summer street temperature is a fair yardstick for tree planting.', **kw))
        run = Runner(say={('git', 'ls-remote'): 'abc\trefs/heads/contrib/issue-7\n'})
        done = self.go(with_reading('31 C, City survey, 2026; see #4'), run=run)
        self.assertEqual((done['did'], done['key']), ('request', 'c1'))
        self.assertEqual(self.tables(), before, 'a post changed an entry already there')
        self.assertEqual([(v['key'], v['vote']) for v in K.read_votes(os.path.join(self.d, 'votes.csv'))], [('c1', 'agree')])
        reply = run.ran('gh', 'issue', 'comment', '7')[-1][-1]
        self.assertIn('Latest reading ("31 C, City survey, 2026; see \uff034")', reply); self.assertIn('for the maintainer', reply); self.assertIn('stays open', reply)
        self.assertFalse(run.ran('gh', 'issue', 'close')); self.assertFalse(run.ran('gh', 'issue', 'edit')); self.assertFalse(run.ran('gh', 'pr', 'create'))
        self.assertEqual(len(run.ran('gh', 'pr', 'close')), 1, 'the pull request of the version before the edit is left open')
        # what the entry says already is nothing new, however it is typed
        same = [contribute(section='evidence', text='Shaded streets measure cooler than bare ones.', source='city survey,  2020.', number=8),
                contribute(section='prediction', text='Planted blocks will read cooler within five years.', source='By 2031; the city heat map', number=9),
                contribute(section='cba', text='Cooler streets reduce heat illness.', estimate=dict(magnitude='10.0', units='Cases'), number=10),
                contribute(section='evidence', text='Shaded streets measure cooler than bare ones.', url='example.org/survey', number=12),
                contribute(section='media', text='Street Notes', url='https://example.org/notes', number=13), contribute(section='media', text='Street Notes', source='City Press', number=15),
                contribute(section='cba', text='Cooler streets reduce heat illness.', estimate=dict(who='residents need cool streets in summer'), number=14)]
        for ev in same:
            n = str(ev['issue']['number'])
            with self.subTest(issue=n):
                self.assertEqual(self.go(ev)['did'], 'duplicate'); self.assertTrue(self.run.ran('gh', 'issue', 'close', n)); self.assertNotIn('Not filed', self.run.ran('gh', 'issue', 'comment', n)[-1][-1])
        # and a new figure is
        done = self.go(contribute(section='cba', text='Cooler streets reduce heat illness.', estimate=dict(magnitude='12', units='cases'), number=11))
        self.assertEqual(done['did'], 'request'); self.assertEqual(done['asks'], ['Estimate ("12")']); self.assertFalse(self.run.ran('gh', 'issue', 'close', '11'))

    def test_a_work_is_known_by_its_title_and_never_taken_for_a_claim(self):
        """A work posted a second time was given a second page, and one whose title a claim says was counted as a vote for the claim."""
        pages, edges = IT.read_csv(self.d)
        pages.append(dict(key='w1', kind='media', text='A Walker\u2019s Street Notes', where_found='https://example.org/notes')); edges.append(dict(page='a', section='media', side='agree', claim='w1'))
        IT.write_csv(pages, edges, self.d, topics=IT.read_topics(self.d)); self.matcher = K.Matcher(self.d)
        done = self.go(contribute(page='b', section='media', side='disagree', text="a walker's street notes", url='https://example.org/second-edition'))
        self.assertEqual((done['did'], done['key'], done['pages']), ('placed', 'w1', []))
        added = self.tables()[1][-1]; self.assertEqual({k: added.get(k) for k in ('page', 'section', 'side', 'claim')}, {'page': 'b', 'section': 'media', 'side': 'disagree', 'claim': 'w1'})
        self.assertEqual(IT.parse_extra(added['extra'])['url'], 'https://example.org/second-edition')
        self.assertTrue(self.run.ran('gh', 'issue', 'comment', '7')[-1][-1].startswith('That work is already on the site')); body = self.run.ran('gh', 'pr', 'create')[-1]; self.assertIn('The work already has a page', body[body.index('--body') + 1])
        votes = K.read_votes(os.path.join(self.d, 'votes.csv')); self.assertEqual([v['key'] for v in votes], ['w1'])
        # a title that is a claim's sentence is a work all the same
        done = self.go(contribute(section='media', text='Trees cool the streets beneath them.', number=8)); self.assertEqual((done['did'], done['near']), ('pr', []))
        self.assertEqual([(p['kind'], p['text']) for p in done['pages']], [('media', 'Trees cool the streets beneath them.')])
        self.assertEqual(K.read_votes(os.path.join(self.d, 'votes.csv')), votes)

    def test_a_sentence_typed_where_only_words_go_is_filed_there_though_a_claim_reads_the_same(self):
        """A dispute, a value, a definition and an assumption behind a position are words on the page they are typed for and never
        a claim's page. One that read like a claim was closed as a vote for the claim, or filed by a key no page shows."""
        text = 'Trees cool the streets beneath them.'
        cases = [('a', 'dispute', {}), ('a', 'value', {}), ('a', 'definition', {'source': 'Street tree'}), ('t', 'stack', {'category': 'support'}), ('t', 'topic_values', {})]
        for i, (page, section, more) in enumerate(cases):
            with self.subTest(section=section):
                done = self.go(contribute(page=page, section=section, text=text, number=20 + i, **more)); self.assertEqual(done['did'], 'pr')
                e = self.tables()[1][-1]; self.assertEqual((e['page'], e['section'], e.get('claim') or ''), (page, section, ''))
                self.assertIn(text, (e.get('text'), *IT.parse_extra(e.get('extra')).values()))
        self.assertFalse(os.path.exists(os.path.join(self.d, 'votes.csv')) and K.read_votes(os.path.join(self.d, 'votes.csv')))
        self.assertEqual({s for _, s, _ in cases}, set(K.CELLS_ONLY))

    def test_a_denial_of_a_claim_is_never_counted_as_agreeing_with_it(self):
        """'Not' is a stop word to the measure, so a denial reads almost exactly like the claim it denies. It used to
        be recorded as an agree vote for that claim and the issue closed; it is filed as its own claim instead."""
        done = self.go(contribute(side='disagree', text='Trees do not cool the streets beneath them.'))
        self.assertEqual(done['did'], 'pr')
        self.assertTrue(done['near'] and done['near'][0]['key'] == 'r1' and done['near'][0]['opposite'])
        self.assertFalse(os.path.exists(os.path.join(self.d, 'votes.csv')) and K.read_votes(os.path.join(self.d, 'votes.csv')),
                         'the denial was recorded as a vote')

    def test_a_variant_filed_under_similar_beliefs_is_kept_and_not_turned_into_a_vote(self):
        done = self.go(contribute(page='a', section='similar', side='agree', text='Trees cool all the streets beneath them.'))
        self.assertEqual(done['did'], 'pr', 'a deliberately near-identical variant was swallowed as a duplicate')
        self.assertGreaterEqual(done['near'][0]['score'], MERGE, 'any other part would have taken these words for the claim'); self.assertFalse(self.votes())

    def test_a_similar_belief_in_the_very_words_of_a_claim_points_at_its_page(self):
        """A version of a belief that is a belief of its own was given a second page in the same words. Listing it says nothing of
        whether it is true, so it is no vote."""
        done = self.go(contribute(page='a', section='similar', side='disagree', text='cities should pave their parks'))
        self.assertEqual((done['did'], done['key'], done['pages']), ('placed', 'b', [])); e = self.tables()[1][-1]
        self.assertEqual((e['page'], e['section'], e['side'], e['claim']), ('a', 'similar', 'moderate', 'b')); self.assertNotIn('vote', self.told('7'))
        with self.assertRaisesRegex(K.IntakeError, 'the words of the page itself'): self.go(contribute(page='a', section='similar', side='agree', text='Cities should plant more trees.', number=8))
        done = self.go(contribute(page='a', section='similar', side='agree', text='Trees cool the streets beneath them.', number=9))
        self.assertEqual((done['did'], done['key']), ('duplicate', 'r1')); self.assertIn('already listed on that page as a reason to agree, and a page lists a claim once, so nothing was added', self.told('9'))
        self.assertFalse(self.votes())

    def test_what_a_part_holds_as_words_is_filed_once(self):
        """A value, a definition, a dispute or a cell of a topic page that somebody sent again was filed a second time. The same words
        are another entry only where the part says whose they are: both sides can advertise fairness."""
        parts = [('a', 'value', {}), ('a', 'definition', {'source': 'Street tree'}), ('a', 'dispute', {}), ('t', 'topic_values', {}), ('t', 'stack', {'category': 'support'}), ('t', 'direction', {'category': '+50'}),
                 ('t', 'strength', {'category': 'Strong'}), ('t', 'rung', {'category': 'A.1'}), ('t', 'engagement', {'category': '2'}), ('t', 'common', {'category': 'shared'}), ('t', 'criteria', {}), ('t', 'related', {'category': 'child'})]
        self.assertEqual({s for _, s, _ in parts}, {*K.TEXT_ONLY, *IT.TOPIC_SECTIONS} - {'topic_media'})
        for i, (page, section, more) in enumerate(parts):
            with self.subTest(section=section):
                text = f'What nobody\u2019s part {i} holds'; self.assertEqual(self.go(contribute(page=page, section=section, text=text, number=100 + i, **more))['did'], 'pr'); before = self.tables()
                done = self.go(contribute(page=page, section=section, text=f"what nobody's part {i} holds.", number=200 + i, **more))
                self.assertEqual((done['did'], done['key'], self.tables()), ('duplicate', None, before)); self.assertIn('This is already listed on that page, so nothing was added.', self.told(str(200 + i)))
                self.assertTrue(self.run.ran('gh', 'issue', 'close', str(200 + i)))
        self.assertEqual({s: K.WHOSE.get(s) for s in ('topic_values', 'stack', 'engagement')}, {'topic_values': 'side', 'stack': 'category', 'engagement': 'side'})
        for i, (section, more) in enumerate([('topic_values', {'side': 'disagree'}), ('stack', {'category': 'oppose'}), ('engagement', {'side': 'disagree', 'category': '2'})]):
            text = f'What nobody\u2019s part {dict(topic_values=3, stack=4, engagement=8)[section]} holds'
            with self.subTest(section=section, whose='the other side'): self.assertEqual(self.go(contribute(page='t', section=section, text=text, number=300 + i, **more))['did'], 'pr')
        # a topic's yardstick holds its reading and where that comes from in one cell
        read = lambda n, **kw: (lambda ev: (ev['issue'].update(body=ev['issue']['body'] + f'\n\n### Latest reading\n\n{kw.pop("reading", NONE)}'), ev)[1])(contribute(page='t', section='criteria', text='Shade over the walk at noon', number=n, source=kw.pop('source', NONE)))
        self.assertEqual(self.go(read(306, reading='31 percent of blocks', source='City heat map, 2026'))['did'], 'pr')
        for n, kw in ((307, dict(source='city heat map')), (308, dict(reading='31 percent of blocks')), (309, dict(reading='31 percent of blocks', source='City heat map, 2026'))): self.assertEqual(self.go(read(n, **kw))['did'], 'duplicate', kw)
        self.assertEqual(self.go(read(304, reading='40 percent of blocks'))['asks'], ['Latest reading ("40 percent of blocks")'])
        # the same words in another part are another entry
        for n, (page, section, category, i) in enumerate([('a', 'dispute', '', 0), ('t', 'rung', 'A.1', 6), ('t', 'strength', 'Strong', 7)]): self.assertEqual(self.go(contribute(page=page, section=section, category=category or NONE, text=f'What nobody\u2019s part {i} holds', number=320 + n))['did'], 'pr', section)
        # one of several values in one cell, and a belief at another place on the scale, which somebody has to decide
        pages, edges = IT.read_csv(self.d); edges.append(dict(page='t', section='topic_values', side='agree', extra='advertised: fairness; public health')); IT.write_csv(pages, edges, self.d, topics=IT.read_topics(self.d))
        for i, typed in enumerate(('Public health', 'Fairness; public health', 'public health ; Fairness.')): self.assertEqual(self.go(contribute(page='t', section='topic_values', text=typed, number=310 + 20 * i))['did'], 'duplicate', typed)
        self.assertEqual(self.go(contribute(page='t', section='topic_values', text='Fairness; quiet streets', number=370))['did'], 'pr')
        # a claim is on one place of a topic's page as well as another, and what is new beside it is asked for
        self.assertEqual(self.go(contribute(page='t', section='strength', category='Strong', text='Trees cool the streets beneath them.', number=371))['did'], 'placed')
        self.assertEqual(self.go(contribute(page='t', section='rung', category='A.1', text='Trees cool the streets beneath them.', number=372))['did'], 'placed'); before = self.tables()
        done = self.go(contribute(page='t', section='rung', category='A.1', text='Trees cool the streets beneath them.', source='City heat map, 2026', number=373))
        self.assertEqual((done['did'], done['asks'], self.tables()), ('request', ['Source ("City heat map, 2026")'], before)); self.assertIn('This is already listed on that page, so it is counted as your vote', self.told('373'))
        done = self.go(contribute(page='t', section='direction', category='-50', text='What nobody\u2019s part 5 holds', number=311)); self.assertEqual((done['did'], done['asks']), ('request', ['Category ("-50")']))
        self.assertFalse(self.run.ran('gh', 'issue', 'close', '311')); self.assertEqual([(v['key'], v['issue']) for v in self.votes()], [('r1', '373')])

    def test_what_is_typed_beside_a_listed_claim_is_compared_with_the_cell_it_goes_in(self):
        """An estimate of 500 beside a range that ends at 500, a day checked that was the day the entry was added, and the word that what was
        forecast has happened were each taken for something the entry says already."""
        pages, edges = IT.read_csv(self.d); pages += [dict(key='f1', kind='claim', text='The 2031 heat map shows planted blocks two degrees cooler.', parent='p1'), dict(key='f2', kind='claim', text='Bus stops without shade were the hottest places in the city.', parent='p1')]
        edges.append(dict(page='p1', section='evidence', side='agree', claim='f2', source='City heat map, https://example.org/heat.'))
        edges.append(dict(page='p1', section='evidence', side='agree', claim='f1', source='City heat map', extra='url: https://example.org/map ; https://example.org/map2 | added: 2026-12-10'))
        for e in edges:
            if e['claim'] == 'k1': e.update(mag_low='300', mag_high='500')
        IT.write_csv(pages, edges, self.d, topics=IT.read_topics(self.d)); self.matcher = K.Matcher(self.d); before = self.tables()
        cost, finding = dict(section='cba', text='Cooler streets reduce heat illness.'), dict(page='p1', section='evidence', text='The 2031 heat map shows planted blocks two degrees cooler.')
        cases = [(dict(cost, estimate=dict(magnitude='500')), '', ['Estimate ("500")']), (dict(cost, estimate=dict(mag_high='500', mag_low='300.0')), '', []), (dict(cost, estimate=dict(mag_low='-500', mag_high='-300')), '', []),
                 (dict(cost, estimate=dict(mag_low='-500', mag_high='-200')), '', ['Low end ("-500")', 'High end ("-200")']), (dict(finding, date='2026-12-10'), '', ['Date checked ("2026-12-10")']),
                 (finding, 'test.came-true', ['Kind of post ("test.came-true")']), (dict(finding, source='city heat map', url='www.example.org/map'), '', ['URL ("www.example.org/map")']),
                 (dict(finding, text='Bus stops without shade were the hottest places in the city.', url='https://example.org/heat'), '', []),
                 (dict(finding, url='example.org/map.'), '', []), (dict(finding, url='https://example.org/map ; https://example.org/map2'), '', []),
                 (dict(finding, url='https://example.org/map https://example.org/map3'), '', ['URL ("https://example.org/map https://example.org/map3")']), (dict(finding, url='https://example.org/map, page 4'), '', ['URL ("https://example.org/map, page 4")']),
                 (dict(section='cba', text='Trees cool the streets beneath them.', estimate=dict(magnitude='40')), '', ['Estimate ("40")'])]
        for i, (typed, kind, asks) in enumerate(cases):
            ev = contribute(number=20 + i, **typed)
            if kind: ev['issue']['body'] += f'\n\n### Kind of post\n\n{kind}'
            with self.subTest(case=i):
                done = self.go(ev); self.assertEqual((done['did'], done.get('asks', [])), ('request' if asks else 'duplicate', asks)); self.assertEqual(self.tables(), before)
        self.assertIn('already listed on that page as a reason to agree, and a page lists a claim once', self.told(str(19 + len(cases))))
        # the kind a part's own form sends is the kind every entry there is
        ev = contribute(text='Trees cool the streets beneath them.', number=40); ev['issue']['body'] += '\n\n### Kind of post\n\ntruth.reason-for'; self.assertEqual(self.go(ev)['did'], 'duplicate')
        # and a belief that is there already keeps its topic
        belief = lambda topic, n: event(BELIEF.format(text='Cities should plant more trees.', topic=topic, agree=NONE, disagree=NONE, source=NONE), 'belief', number=n)
        self.go(belief('Forestry', 41)); self.assertIn('Not filed: Topic ("Forestry"). It is filed under [t](', self.told('41')); self.go(belief('cities', 42)); self.assertNotIn('Not filed', self.told('42'))

    def test_a_reason_typed_with_a_proposed_belief_is_listed_by_the_page_it_has(self):
        """A reason that is word for word a claim on the site was given a second page, and one in the belief's own words a page beneath it."""
        belief = lambda n, **kw: event(BELIEF.format(**{'topic': 'Cities', 'agree': NONE, 'disagree': NONE, 'source': NONE, **kw}), 'belief', number=n)
        done = self.go(belief(7, text='Every city should plant lindens.', agree='trees cool the streets beneath them', disagree='Every city should plant lindens'))
        self.assertEqual([p['kind'] for p in done['pages']], ['belief']); self.assertEqual([(e['section'], e['side'], e['claim']) for e in done['edges']], [('argument', 'agree', 'r1')])
        for text in (self.told('7'), '\n'.join(done['notes'])):
            self.assertIn('Already on the site: the reason to agree is the claim [Trees cool the streets beneath them.](', text)
            self.assertIn('Not filed: A reason to disagree ("Every city should plant lindens"). It is the belief itself, and a page lists a claim once.', text)
        done = self.go(belief(8, text='Every city should plant oaks.', agree='Oaks live longest of all.', disagree='oaks live longest of all'))
        self.assertEqual([(e['side'], e['claim']) for e in done['edges']], [('agree', done['pages'][1]['key'])]); self.assertIn('It is the reason to agree as well', self.told('8'))
        done = self.go(belief(10, text='Every city should plant firs.', agree='Trees cool the streets beneath them.', disagree='The trees cool the city streets beneath them.'))
        self.assertEqual([(e['side'], e['claim']) for e in done['edges']], [('agree', 'r1')]); self.assertIn('It is the reason to agree as well', self.told('10'))
        done = self.go(belief(9, text='Every city should plant elms.', agree='Trees do not cool the streets beneath them.')); self.assertEqual(len(done['pages']), 2, 'a denial of a claim is a claim of its own')
        self.assertFalse(self.votes())

    # ---------------------------------------------------------------- an edited form is the post
    def test_what_an_earlier_version_of_a_post_did_is_undone_by_one_that_does_not_ask_for_it(self):
        """Its vote stayed counted for a claim the sender had taken back, and its pull request stayed open to be merged."""
        mine, others = dict(key='r1', login='ann', vote='agree', issue='7', date='2026-09-28', on=''), [dict(key='r1', login='bob', vote='agree', issue='7', date='2026-09-28', on=''), dict(key='r2', login='ann', vote='agree', issue='5', date='2026-09-28', on='')]
        new = contribute(text='Street trees hide the signs of shops.')
        cases = [('filed', new, None), ('refused', contribute(section='direction', text='Anything at all.', category='+50'), 'a cell of a topic page'), ('circular', contribute(page='r1', text='Cities should plant more trees.'), 'circular argument: a -> r1 -> a'),
                 ('no such page', contribute(page='nosuch', text='Anything at all.'), None), ('no such page to vote on', event(VOTE.format(page='nosuch', vote='agree', why=NONE), 'vote'), None),
                 ('a vote for another', event(VOTE.format(page='s1', vote='agree', why=NONE), 'vote'), None), ('an argument that is not there', event(VOTE_ON.format(page='r1', vote='agree', on='b', why=NONE), 'vote'), None), ('no words', contribute(text='... !'), 'no words in it'), ('words there already', contribute(section='value', text='Shade'), None)]
        for name, ev, refused in cases:
            with self.subTest(version=name):
                self.tearDown(); self.setUp(); run = Runner(say={('git', 'ls-remote'): 'abc\trefs/heads/contrib/issue-7\n', ('gh', 'pr', 'create'): 'https://github.com/x/y/pull/9\n'})
                pages, edges = IT.read_csv(self.d); edges.append(dict(page='a', section='value', extra='value: Shade')); IT.write_csv(pages, edges, self.d, topics=IT.read_topics(self.d)); K.write_votes(self.path, [mine, *others])
                with self.assertRaisesRegex(K.IntakeError, refused) if refused else contextlib.nullcontext() as said: self.go(ev, run=run)
                told = str(said.exception) if refused else run.ran('gh', 'issue', 'comment', '7')[-1][-1]
                self.assertIn('Taken back: 1 vote an earlier version of this issue counted', told)
                self.assertEqual([v for v in self.votes() if v['key'] != 's1'], sorted(others, key=lambda v: v['key'])); self.assertEqual(len(run.ran('git', 'push', 'origin', 'HEAD:master')), 1)
                gone = name in ('refused', 'circular', 'no such page', 'no such page to vote on', 'an argument that is not there', 'no words', 'words there already'); self.assertEqual(len(run.ran('gh', 'pr', 'close')), gone)
                self.assertEqual('is closed, so it cannot be merged by mistake' in told, gone and name != 'words there already')
        # the vote it casts again is the one it cast, whichever way it goes now, and nothing is taken back
        self.tearDown(); self.setUp(); K.write_votes(self.path, [mine, *others]); self.go(event(VOTE.format(page='r1', vote='disagree', why=NONE), 'vote'))
        self.assertEqual([v['vote'] for v in self.votes() if v['login'] == 'ann' and v['key'] == 'r1'], ['disagree']); self.assertNotIn('Taken back', self.run.ran('gh', 'issue', 'comment', '7')[-1][-1])
        # tables that hold a circular argument already are no fault of the post
        self.tearDown(); self.setUp(); pages, edges = IT.read_csv(self.d); edges.append(dict(page='r1', section='argument', side='agree', claim='a')); IT.write_csv(pages, edges, self.d, topics=IT.read_topics(self.d)); K.write_votes(self.path, [mine])
        run = Runner(say={('git', 'ls-remote'): 'abc\trefs/heads/contrib/issue-7\n'})
        with self.assertRaisesRegex(K.StepFailed, 'the tables already make a circular argument: '): self.go(contribute(page='b', text='Parks flood in every storm.'), run=run)
        self.assertEqual([v['key'] for v in self.votes()], ['r1']); self.assertFalse(run.ran('gh', 'pr', 'close'))
        # a step of the site's own that failed says nothing about the post, so nothing is undone
        self.tearDown(); self.setUp(); K.write_votes(self.path, [mine]); run = Runner(fail={('git', 'switch'): 9, ('git', 'checkout'): 9}, say={('git', 'ls-remote'): 'abc\trefs/heads/contrib/issue-7\n'})
        with self.assertRaises(K.StepFailed): self.go(contribute(page='b', text='Trees cool the streets beneath them.'), run=run)
        self.assertEqual([v['key'] for v in self.votes()], ['r1']); self.assertFalse(run.ran('gh', 'pr', 'close'))

    def test_a_form_corrected_on_the_day_it_was_sent_is_read_in_a_real_repository(self):
        """The vote it casts is written already, so git has nothing to commit. The run stopped there, told the sender that nothing from
        the issue was filed, and left the pull request with the words from before the correction."""
        import subprocess
        if not shutil.which('git'): self.skipTest('git is not installed')
        g = tempfile.mkdtemp(prefix='intake-again-'); me = ['-c', 'user.name=t', '-c', 'user.email=t@example.org', '-c', 'commit.gpgsign=false']
        def sh(*a, cwd=None):
            r = subprocess.run(list(a), cwd=cwd, capture_output=True, text=True); self.assertEqual(r.returncode, 0, f'{a}: {r.stdout}{r.stderr}'); return r.stdout
        try:
            sh('git', 'init', '-q', '--bare', '-b', 'master', f'{g}/origin.git'); sh('git', 'clone', '-q', f'{g}/origin.git', f'{g}/seed'); shutil.copytree(self.d, f'{g}/seed/content')
            with open(f'{g}/seed/wb.xlsx', 'w') as fh: fh.write('a workbook')
            sh('git', *me, 'add', '-A', cwd=f'{g}/seed'); sh('git', *me, 'commit', '-qm', 'seed', cwd=f'{g}/seed'); sh('git', 'push', '-q', 'origin', 'HEAD:master', cwd=f'{g}/seed'); told, ran = [], []
            def send(n, ev):
                root = f'{g}/run{n}'; sh('git', 'clone', '-q', f'{g}/origin.git', root)
                for k, v in (('user.name', 't'), ('user.email', 't@example.org'), ('commit.gpgsign', 'false')): sh('git', 'config', k, v, cwd=root)
                def run(args, cwd=None):
                    if args[0] == 'gh':
                        if args[1:3] == ['issue', 'comment']: told.append(args[-1])
                        return (0, 'https://github.com/x/y/pull/9\n') if args[1:3] == ['pr', 'create'] else (0, '')
                    if args[0] == 'python3': return 0, ''
                    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True); return r.returncode, r.stdout + r.stderr
                ran.append([]); return K.process(ev, content=f'{root}/content', run=lambda args, cwd=None: (ran[-1].append(args[:3]), run(args, cwd))[1], matcher=self.matcher, root=root, workbook=f'{root}/wb.xlsx')
            there = lambda ref, name: sh('git', 'show', f'{ref}:content/{name}', cwd=f'{g}/origin.git')
            place = lambda source: contribute(page='b', text='Trees cool the streets beneath them.', source=source)
            self.assertEqual(send(1, place('City survey, 2020'))['did'], 'placed'); votes, before = there('master', 'votes.csv'), sh('git', 'rev-parse', 'master', cwd=f'{g}/origin.git')
            self.assertEqual(send(2, place('City survey, 2021'))['did'], 'placed'); self.assertIn('City survey, 2021', there('contrib/issue-7', 'edges.csv')); self.assertNotIn('City survey, 2020', there('contrib/issue-7', 'edges.csv').split('page,section')[-1].split('b,argument')[-1])
            self.assertEqual((there('master', 'votes.csv'), sh('git', 'rev-parse', 'master', cwd=f'{g}/origin.git')), (votes, before)); self.assertIn('r1,ann,agree,7,2026-09-29', votes)
            self.assertEqual([['gh', 'workflow', 'run'] in r for r in ran], [True, False], 'the site is published again only where a vote changed')
            # and edited into something else, the vote is taken back where everybody counts it
            self.assertEqual(send(3, contribute(text='Street trees hide the signs of shops.'))['did'], 'pr'); self.assertNotIn('ann', there('master', 'votes.csv')); self.assertIn('Taken back: 1 vote', told[-1])
        finally: shutil.rmtree(g, ignore_errors=True)

    def test_what_a_claim_is_on_the_page_already_is_said_in_its_own_words(self):
        """A page lists a claim once, so the reply says what it is there, and points to the Respond link only where the entry has one and its side is what differs."""
        pages, edges = IT.read_csv(self.d); edges += [dict(page='a', section='similar', side='extreme', claim='b'), dict(page='b', section='similar', side='moderate', claim='a')]; IT.write_csv(pages, edges, self.d, topics=IT.read_topics(self.d)); self.matcher = K.Matcher(self.d)
        other = 'To argue that it belongs on the other side'
        for i, (typed, said, sides) in enumerate([(dict(text='Cities should pave their parks.'), 'a stronger version', False), (dict(page='b', text='Cities should plant more trees.'), 'a weaker version', False), (dict(side='disagree', text='Shaded streets measure cooler than bare ones.'), 'a finding on the side for it', False),
                                                  (dict(section='cba', side='disagree', text='Trees cool the streets beneath them.'), 'a reason to agree', False), (dict(section='cba', side='disagree', text='Cooler streets reduce heat illness.'), 'a benefit', False), (dict(side='disagree', text='Trees cool the streets beneath them.'), 'a reason to agree', True)]):
            with self.subTest(typed=typed):
                self.assertEqual(self.go(contribute(number=90 + i, **typed))['did'], 'duplicate'); told = self.told(str(90 + i)); self.assertIn(f'This is already listed on that page as {said}, and a page lists a claim once, so', told); self.assertEqual(other in told, sides)

    def test_a_claim_turned_round_is_a_claim_of_its_own(self):
        """The two sides of a comparison swapped read 0.93 alike, and say the opposite with no word that denies anything."""
        text = 'Bare streets measure cooler than shaded ones.'; near = self.matcher.nearest(text); self.assertEqual((near[0]['key'], near[0]['opposite'], near[0]['score'] >= K.MERGE), ('e1', False, True))
        self.assertEqual(self.go(contribute(side='disagree', text=text))['did'], 'pr'); self.assertFalse(self.votes())

    def test_a_reply_to_an_argument_is_read_as_what_it_is_filed_as(self):
        """A reply is filed where its kind says, and is compared with what stands in that part, whatever part the form it came from was for."""
        done = self.tagged('link.irrelevant', section='interest', text='Residents need cool streets in summer.'); self.assertEqual((done['did'], [(p['kind'], p['text']) for p in done['pages']]), ('pr', [('claim', 'Residents need cool streets in summer.')]))

    def test_a_page_named_by_its_address_is_that_page(self):
        """GitHub's form asks for the page, and its address is what a reader has at hand. It was no page, and the issue was closed."""
        import address
        here = f'{address.SITE}p/b.html'
        for i, typed in enumerate(('b', here, here + '#add-argument-agree', f'<{here}>', '`b`', 'b.html', '../p/b.html', here[:-5], here.split('://')[1])):
            with self.subTest(typed=typed): done = self.go(contribute(page=typed, text=f'Paved parks flood in storm number {"abcdefghi"[i]}{i}.', number=50 + i)); self.assertEqual([(e['page'], e['section']) for e in done['edges']], [('b', 'argument')])
        self.assertEqual(self.go(event(VOTE.format(page=f'{address.SITE}p/r1.html', vote='agree', why=NONE), 'vote'))['key'], 'r1')
        self.assertEqual(self.go(contribute(page=f'{address.SITE}t/t.html', section='criteria', text='The heat map', number=70))['edges'][0]['page'], 't')
        done = self.tagged('link.irrelevant', row=f'{address.SITE}p/r1.html', text='A cool street says nothing of the money.', number=71); self.assertEqual(done['did'], 'pr')
        self.assertEqual([e.get('link') for e in self.tables()[1] if (e['page'], e.get('claim')) == ('a', 'r1')], [done['edges'][-1]['page']])
        for typed in ('https://example.org/p/b.html', 'the page on parks', f'{address.SITE}g/b.html'):
            with self.subTest(typed=typed): self.assertEqual(self.go(contribute(page=typed, text='Anything at all.', number=80))['why'], 'unknown page')
        # and it is shown back in a piece of code it cannot end, so it notifies nobody and closes nothing
        typed = 'b` @octocat fixes #1 `'
        for ev in (contribute(page=typed, text='Anything at all.', number=81), event(VOTE.format(page=typed, vote='agree', why=NONE), 'vote', number=82)):
            self.assertEqual(self.go(ev)['why'], 'unknown page'); told = self.run.ran('gh', 'issue', 'comment')[-1][-1]
            self.assertIn('no page with the key `b @octocat fixes #1 `, so', told); self.assertEqual(told.count('`'), 2)

    def test_a_near_match_still_opens_the_pull_request_and_names_the_candidates(self):
        done = self.go(contribute(text='The streets beneath trees are cooler.'))
        self.assertEqual(done['did'], 'pr')
        self.assertEqual([r['key'] for r in done['near']], ['r1'])
        body = self.run.ran('gh', 'pr', 'create')[0]
        body = body[body.index('--body') + 1]
        self.assertIn('Near matches already on the site', body); self.assertIn('p/r1.html', body)
        self.assertIn('Closes #7', body)
        comment = self.run.ran('gh', 'issue', 'comment', '7')[0][-1]
        self.assertIn('read alike', comment); self.assertIn('p/r1.html', comment)

    # ---------------------------------------------------------------- the rows
    def test_an_argument_adds_a_claim_page_under_the_page_and_an_argument_row(self):
        done = self.go(contribute(side='disagree', text='Street trees drop limbs on parked cars every storm.'))
        self.assertEqual(done['did'], 'pr')
        pages, edges = self.tables()
        key = 'street-trees-drop-limbs-parked'
        self.assertEqual(pages[key], {'key': key, 'kind': 'claim', 'text': 'Street trees drop limbs on parked cars every storm.', 'parent': 'a', 'topic': 't'})
        self.assertEqual(bare(edges[-1]), {'page': 'a', 'section': 'argument', 'side': 'disagree', 'claim': key})

    def test_evidence_carries_its_source_on_the_row_and_no_evidence_type_on_the_page(self):
        self.go(contribute(section='evidence', text='Shaded blocks were 3 degrees cooler in the 2024 heat survey.', source='City heat survey, 2024'))
        pages, edges = self.tables()
        key = edges[-1]['claim']
        self.assertEqual(pages[key], {'key': key, 'kind': 'claim', 'text': 'Shaded blocks were 3 degrees cooler in the 2024 heat survey.', 'parent': 'a'})
        self.assertEqual(bare(edges[-1]), {'page': 'a', 'section': 'evidence', 'side': 'agree', 'claim': key, 'source': 'City heat survey, 2024'})

    def test_a_prediction_keeps_where_it_is_settled_in_the_deadline_column(self):
        self.go(contribute(section='prediction', text='Tree canopy will cover a third of streets by 2035.', source='By 2035; the city canopy survey'))
        pages, edges = self.tables()
        self.assertEqual(bare(edges[-1]), {'page': 'a', 'section': 'prediction', 'side': 'agree', 'claim': edges[-1]['claim'], 'deadline': 'By 2035; the city canopy survey'})
        self.assertEqual(pages[edges[-1]['claim']]['kind'], 'claim')

    def test_a_criterion_row_has_no_side_and_invents_no_ratings(self):
        done = self.go(contribute(section='criterion', side='agree', text='Heat illness admissions per summer are a fair yardstick for street trees.',
                                  source='Count summer admissions coded for heat in the state discharge data'))
        pages, edges = self.tables()
        self.assertEqual(bare(edges[-1]), {'page': 'a', 'section': 'criterion', 'claim': edges[-1]['claim'],
                                     'extra': 'method: Count summer admissions coded for heat in the state discharge data'})
        for rating in ('validity', 'reliability', 'linkage', 'importance'): self.assertNotIn(rating, edges[-1]['extra'])
        self.assertEqual(pages[edges[-1]['claim']]['parent'], 'a')
        self.assertFalse(any('Source given' in n for n in done['notes']), 'the method is on the row, not in the notes')

    def test_a_cost_or_benefit_with_no_estimate_leaves_magnitude_units_and_interest_empty(self):
        done = self.go(contribute(section='cba', side='disagree', text='Root damage to sidewalks costs the city repairs.'))
        pages, edges = self.tables()
        self.assertEqual(bare(edges[-1]), {'page': 'a', 'section': 'cba', 'side': 'disagree', 'claim': edges[-1]['claim']})
        self.assertNotIn('magnitude', edges[-1]); self.assertNotIn('category', edges[-1]); self.assertNotIn('who', edges[-1])
        self.assertTrue(any('unpriced' in n for n in done['notes']))

    def test_a_cost_or_benefit_carries_its_estimate_range_units_and_who_pays(self):
        """The form takes a best number, a low and a high end, the units and who gains or pays. A number is
        copied onto the row's own columns only when it is one; the units are the row's category, which is where
        the page reads them; who pays becomes the row's interest when it names an interest page."""
        done = self.go(contribute(section='cba', side='disagree', text='Root damage to sidewalks costs the city repairs.', source='Public works budget, 2025',
                                  estimate={'magnitude': '1,200,000', 'mag_low': '800000', 'mag_high': '2000000',
                                            'units': 'dollars per year', 'who': 'Residents need cool streets in summer.'}))
        _, edges = self.tables()
        self.assertEqual(bare(edges[-1]), {'page': 'a', 'section': 'cba', 'side': 'disagree', 'claim': edges[-1]['claim'], 'who': 'i1', 'source': 'Public works budget, 2025',
                                           'category': 'dollars per year', 'magnitude': 1200000, 'mag_low': 800000, 'mag_high': 2000000})
        self.assertTrue(any('check it before merging' in n for n in done['notes']))
        import render_site
        c = render_site.Corpus(self.d, 'after')
        d = c.specs[c.tabs['a']]['costs'][-1]
        self.assertEqual((d['magnitude'], d['mag_low'], d['mag_high']), (1200000, 800000, 2000000), 'the page cannot read the estimate back')

    def test_an_estimate_that_is_not_a_number_or_names_no_interest_is_not_copied_and_the_note_says_so(self):
        done = self.go(contribute(section='cba', side='agree', text='Fewer heat deaths each summer on planted blocks.',
                                  estimate={'magnitude': 'a lot', 'mag_low': '9', 'mag_high': '3', 'who': 'Older residents'}))
        _, edges = self.tables()
        for col in ('magnitude', 'mag_low', 'mag_high', 'who', 'category'): self.assertNotIn(col, edges[-1], col)
        # the maintainer is told in the pull request and the sender in the reply
        told = self.run.ran('gh', 'issue', 'comment')[-1][-1]
        for said in ('Not filed: Estimate ("a lot"). It is not a number.', 'Not filed: Low end ("9"), High end ("3"). The low end is above the high end.',
                     'Not filed: Who gains or pays ("Older residents"). No interest on the site says exactly that.'):
            self.assertIn(said, ' '.join(done['notes'])); self.assertIn(said, told)
        cols, said = K.estimate({'magnitude': '-5', 'units': 'cases'}, K.Tables(self.d))
        self.assertEqual(cols, {'magnitude': 5, 'category': 'cases'}); self.assertTrue(any('positive' in n for n in said))
        # a range typed below zero is the same range written positive, and one on both sides of zero is none; -500 to -100 was called one with its low end above its high end
        crosses, turned = 'One end is below zero and the other above it.', 'The low end is above the high end.'
        for low, high, kept, why in (('-500', '-100', (100, 500), None), ('-100', '-500', (100, 500), None), ('-100', '0', (0, 100), None), ('-100', '20', (None, None), crosses), ('-20', '100', (None, None), crosses), ('500', '100', (None, None), turned)):
            cols, said = K.estimate({'magnitude': '60', 'mag_low': low, 'mag_high': high, 'units': 'cases'}, K.Tables(self.d)); told = [n for n in said if n.startswith(K.LEFT_OUT)]
            self.assertEqual((cols.get('mag_low'), cols.get('mag_high'), len(told)), (*kept, 1 if why else 0), (low, high)); self.assertIn(why or '', ' '.join(told))
        cols, said = K.estimate({'magnitude': '5'}, K.Tables(self.d))
        self.assertTrue(any('no units' in n for n in said))
        cols, said = K.estimate({'magnitude': '12,000 dollars', 'units': 'dollars'}, K.Tables(self.d))
        self.assertEqual((cols, 'Write the number alone' in said[0]), ({'category': 'dollars'}, True))
        # an interest is found by its words, whatever the letters and however it ends
        i = next(p for p in K.Tables(self.d).pages if p['kind'] == 'interest')
        for typed in (i['key'], i['text'], i['text'].upper().rstrip('.')): self.assertEqual(K.estimate({'who': typed}, K.Tables(self.d))[0], {'who': i['key']}, typed)

    def test_words_that_point_outside_a_claim_are_named_in_the_reply_to_either_form(self):
        for ev, words in ((contribute(text='These zorblat rules cost quixotic money.'), 'These zorblat'),
                          (event(BELIEF.format(text='Those wombat fees cost quixotic money.', topic=NONE, agree=NONE, disagree=NONE, source=NONE), 'belief'), 'Those wombat')):
            with self.subTest(ev['issue']['labels'][0]['name']):
                done = self.go(ev); said = self.run.ran('gh', 'issue', 'comment')[-1][-1]
                self.assertEqual(len([n for n in done['notes'] if n.startswith(K.WORDING)]), 1); self.assertIn(f'"{words}" points', said)

    def test_a_sentence_typed_over_two_lines_is_stored_on_one(self):
        done = self.go(contribute(text='Fewer people die of heat\non planted\tblocks.', source='City survey,\n\n2026', why='First.\nSecond.'))
        pages, edges = self.tables()
        self.assertEqual((pages[edges[-1]['claim']]['text'], edges[-1]['source']), ('Fewer people die of heat on planted blocks.', 'City survey, 2026'))
        self.assertTrue(any('First.\nSecond.' in n for n in done['notes']), 'a note keeps its lines')

    def test_an_interest_adds_an_interest_page_under_the_belief(self):
        self.go(contribute(page='r1', section='interest', side='disagree', text='Drivers need parking that trees do not shade with sap.'))
        pages, edges = self.tables()
        key = edges[-1]['claim']
        self.assertEqual(pages[key], {'key': key, 'kind': 'interest', 'text': 'Drivers need parking that trees do not shade with sap.', 'parent': 'a'})
        self.assertEqual(bare(edges[-1]), {'page': 'r1', 'section': 'interest', 'side': 'disagree', 'claim': key})

    def test_the_action_scores_against_exactly_the_claims_the_page_loads(self):
        """The page checks what is typed against data/claims_index.json, which carries beliefs, claims and
        interests with their kind. The Action must see the same list with the same weights, or the two disagree
        at the thresholds. An interest form matches interests only, so a reworded need is caught there and a
        reason that happens to read like a need is not."""
        import render_site
        index = render_site.claims_index(render_site.Corpus(self.src, 'index'), self.src)['claims']
        self.assertEqual([x['key'] for x in self.matcher.claims], [x['key'] for x in index])
        self.assertIn('interest', {x['kind'] for x in self.matcher.claims})
        self.assertEqual(self.matcher.nearest('Residents need cool streets in summer.', kinds=('belief', 'claim')), [])
        self.assertEqual(self.matcher.nearest('Residents need cool streets in summer.', kinds=('interest',))[0]['key'], 'i1')
        before = self.tables()
        done = self.go(contribute(section='interest', text='Residents need cool streets in summer.'))
        self.assertEqual(done['did'], 'duplicate'); self.assertEqual(done['key'], 'i1')
        self.assertEqual(self.tables(), before, 'an interest already on this page was added again')
        self.run.log.clear()
        done = self.go(contribute(section='argument', text='Residents need cool streets in summer.'))
        self.assertEqual(done['did'], 'pr', 'a reason form matched an interest')

    # ---------------------------------------------------------------- a duplicate filed somewhere new
    def test_a_claim_already_on_the_site_but_not_on_this_page_is_voted_for_and_filed_here_as_a_row(self):
        """The reader's placement is kept: the existing claim becomes a row on the page they put it on, with no
        second page, and their submission still counts as a vote for it."""
        done = self.go(contribute(page='b', side='disagree', text='Trees cool the streets beneath them.'))
        self.assertEqual(done['did'], 'placed'); self.assertEqual(done['key'], 'r1')
        pages, edges = self.tables()
        self.assertEqual(bare(edges[-1]), {'page': 'b', 'section': 'argument', 'side': 'disagree', 'claim': 'r1'})
        self.assertEqual(done['pages'], [], 'a page was added for a claim that has one')
        self.assertEqual(len(pages), 10)
        votes = K.read_votes(os.path.join(self.d, 'votes.csv'))
        self.assertEqual([(v['key'], v['vote']) for v in votes], [('r1', 'agree')])
        self.assertTrue(self.run.ran('gh', 'pr', 'create'))
        body = self.run.ran('gh', 'pr', 'create')[0]; body = body[body.index('--body') + 1]
        self.assertIn('b / argument / disagree -> `r1`', body); self.assertIn('no page is added', body)
        comment = self.run.ran('gh', 'issue', 'comment', '7')[-1][-1]
        self.assertIn('counts as a vote', comment); self.assertIn('files it as a row where you put it', comment)
        self.assertTrue(self.run.ran('gh', 'issue', 'edit', '7', '--add-label', 'duplicate'))

    def test_a_duplicate_already_on_the_page_adds_no_row_and_a_need_is_not_filed_as_a_reason(self):
        before = self.tables()
        done = self.go(contribute(page='a', text='Trees cool the streets beneath them.'))
        self.assertEqual(done['did'], 'duplicate'); self.assertEqual(self.tables(), before)
        done = self.go(contribute(page='b', section='interest', text='Trees cool the streets beneath them.'))
        self.assertEqual(done['did'], 'pr', 'a claim offered as an interest was matched to a claim')

    # ---------------------------------------------------------------- every table
    def test_every_section_a_page_carries_adds_a_row_in_the_shape_its_rows_already_have(self):
        shapes = {
            'falsify': ({'page': 'a', 'section': 'falsify', 'side': 'disagree', 'claim': '?'}, 'claim'),
            'assumption': ({'page': 'a', 'section': 'assumption', 'side': 'agree', 'claim': '?'}, 'claim'),
            'component': ({'page': 'a', 'section': 'component', 'claim': '?'}, 'claim'),
            'short_term': ({'page': 'a', 'section': 'short_term', 'claim': '?'}, 'claim'),
            'long_term': ({'page': 'a', 'section': 'long_term', 'claim': '?'}, 'claim'),
            'shared_interest': ({'page': 'a', 'section': 'shared_interest', 'claim': '?', 'extra': 'direction: Plant where both agree'}, 'claim'),
            'compromise': ({'page': 'a', 'section': 'compromise', 'claim': '?', 'extra': 'premise: Plant where both agree'}, 'claim'),
            'motive': ({'page': 'a', 'section': 'motive', 'side': 'disagree', 'claim': '?', 'extra': 'advertised: TEXT | actual: Plant where both agree'}, 'claim'),
            'obstacle': ({'page': 'a', 'section': 'obstacle', 'side': 'agree', 'claim': '?'}, 'claim'),
            'alternative': ({'page': 'a', 'section': 'alternative', 'side': 'disagree', 'claim': '?'}, 'claim'),
            'bias': ({'page': 'a', 'section': 'bias', 'side': 'disagree', 'claim': '?'}, 'claim'),
            'media': ({'page': 'a', 'section': 'media', 'side': 'agree', 'claim': '?'}, 'media'),
            'law': ({'page': 'a', 'section': 'law', 'side': 'agree', 'claim': '?', 'source': 'Plant where both agree'}, 'claim'),
            'upstream': ({'page': 'a', 'section': 'upstream', 'side': 'agree', 'claim': '?'}, 'claim'),
            'downstream': ({'page': 'a', 'section': 'downstream', 'side': 'disagree', 'claim': '?'}, 'claim'),
            'similar': ({'page': 'a', 'section': 'similar', 'side': 'moderate', 'claim': '?'}, 'claim'),
            'person': ({'page': 'a', 'section': 'person', 'side': 'agree', 'claim': '?', 'source': 'Plant where both agree'}, 'claim'),
            'impact': ({'page': 'WORK', 'section': 'impact', 'side': 'agree', 'claim': '?'}, 'claim'),
            'interest_listing': ({'page': 'a', 'section': 'interest_listing', 'claim': '?'}, 'interest'),
        }
        self.assertEqual(set(shapes) | {'argument', 'evidence', 'prediction', 'criterion', 'cba', 'interest', 'value', 'dispute', 'definition'}, set(K.PAGE_SECTIONS))
        texts = {s: f'A fresh {s.replace("_", " ")} nobody has typed about frogs {i}.' for i, s in enumerate(shapes)}
        work = None
        for section, (want, kind) in shapes.items():
            side, on = want.get('side', 'agree'), work if want['page'] == 'WORK' else 'a'
            if section == 'similar': side = 'disagree'
            source = 'Plant where both agree' if 'extra' in want or 'source' in want else NONE
            done = self.go(contribute(page=on, section=section, side=side, text=texts[section], source=source))
            self.assertEqual(done['did'], 'pr', section)
            pages, edges = self.tables()
            e = edges[-1]; key = e['claim']
            want = dict(want, page=on, claim=key)
            if section == 'media': work = key
            if 'extra' in want: want['extra'] = want['extra'].replace('TEXT', texts[section])
            self.assertEqual(bare(e), want, section)
            self.assertEqual(pages[key]['kind'], kind, section); self.assertEqual(pages[key]['text'], texts[section])
            self.assertEqual(pages[key]['parent'], on, section)
            for typed in ('link', 'imp', 'uniq', 'equiv', 'magnitude', 'etype'): self.assertNotIn(typed, e, f'{section}: the engine typed {typed}')
        import render_site
        c = render_site.Corpus(self.d, 'after')
        self.assertEqual(len(c.specs), 10 + len(shapes), 'a row was added that the site cannot read back')

    def test_an_entry_is_refused_where_the_page_has_no_part_for_it_and_told_where_it_goes(self):
        """A finding or a cost filed on a linkage page, or a reason about a work's influence on a belief, was filed and was on no page of
        the site (December 2026)."""
        tables = K.Tables(self.d); taken = n = 0
        for key, p in tables.by_key.items():
            for section in K.PAGE_SECTIONS:
                f = dict(page=key, section=section, side='agree', text='Shade is worth a watering bill.', source='A term', category='')
                if IT.holds(p['kind'], section): K.check_contribution(f, tables); taken += 1; continue
                with self.assertRaises(K.IntakeError) as no: K.check_contribution(f, tables)
                n += 1
                self.assertRegex(str(no.exception), rf'^`{key}` is .*, which has no part for (?:an? )?{re.escape(K.THING[section])}\. (?:It goes on the page of |Where This Page Is Used|The page reads)')
                self.assertNotRegex(str(no.exception), r'\ban (?:evidence|uniqueness)\b|\ba (?:interest|importance|equivalence|assumption|obstacle)\b')
        self.assertGreater(min(n, taken), 20, 'the small site no longer has pages of both sorts')
        before = self.tables()
        with self.assertRaisesRegex(K.IntakeError, 'It goes on the page of the work it is about'): self.go(contribute(section='impact', text='Three councils cite it.'))
        self.assertEqual(self.tables(), before)

    def test_the_text_only_sections_add_a_row_and_no_page(self):
        n0 = len(self.tables()[0])
        self.go(contribute(section='value', text='Shade', source='Supporters rank it first; opponents rank cost first.'))
        pages, edges = self.tables()
        self.assertEqual(bare(edges[-1]), {'page': 'a', 'section': 'value', 'extra': 'value: Shade | why: Supporters rank it first; opponents rank cost first.'})
        self.go(contribute(section='definition', text='A tree planted in the public right of way.', source='Street tree'))
        pages, edges = self.tables()
        self.assertEqual(bare(edges[-1]), {'page': 'a', 'section': 'definition', 'extra': 'term: Street tree | definition: A tree planted in the public right of way.'})
        self.go(contribute(section='dispute', text='Whether shade measured at noon is the right reading.', source='A reading at 4 pm as well.'))
        self.go(contribute(section='dispute', text='Whether maintenance costs are counted at all.'))
        pages, edges = self.tables()
        self.assertEqual(bare(edges[-2]), {'page': 'a', 'section': 'dispute', 'text': 'Open question',
                                     'extra': 'what: Whether shade measured at noon is the right reading. | move: A reading at 4 pm as well.'})
        self.assertEqual(edges[-1]['text'], 'Open question', 'a second dispute of one kind is filed as the first is')
        self.assertEqual(len(pages), n0, 'a text-only row grew a page')
        with self.assertRaises(K.IntakeError): self.go(contribute(section='definition', text='A tree in the right of way.'))
        import render_site
        c = render_site.Corpus(self.d, 'after')
        sp = c.specs[c.tabs['a']]
        self.assertEqual([d['what'] for d in sp['disputes']], ['Whether shade measured at noon is the right reading.', 'Whether maintenance costs are counted at all.'], 'both are on the page')
        self.assertEqual(sp['values'][-1]['value'], 'Shade'); self.assertEqual(sp['definitions'][-1]['term'], 'Street tree')

    def test_a_finding_keeps_its_address_and_the_day_it_was_checked_as_fields_of_their_own(self):
        self.go(contribute(section='evidence', text='Shaded blocks were 3 degrees cooler in the 2024 heat survey.', source='City heat survey, 2024',
                           url='https://city.example/heat?a=1|2', date='2026-09-28'))
        _, edges = self.tables()
        self.assertEqual(edges[-1]['source'], 'City heat survey, 2024')
        x = IT.parse_extra(edges[-1]['extra'])
        self.assertEqual((x['url'], x['checked']), ('https://city.example/heat?a=1%7C2', '2026-09-28'), 'a bar in an address split the cell')
        import render_site
        c = render_site.Corpus(self.d, 'after')
        d = c.specs[c.tabs['a']]['evid']['for'][-1]
        self.assertEqual((d['url'], d['checked'], d['added_by']), ('https://city.example/heat?a=1%7C2', '2026-09-28', 'ann'))
        # a work's page has no fields for them, so its where-to-find line still carries all three
        self.assertEqual(K.source_text({'source': '', 'url': 'https://x', 'date': ''}), 'https://x')
        self.assertEqual(K.source_text({'source': 'A', 'url': '', 'date': '2026-01-01'}), 'A (checked 2026-01-01)')
        self.assertEqual(K.source_text({'source': '', 'url': '', 'date': ''}), '')

    def test_a_section_the_tables_do_not_have_is_refused_with_the_list(self):
        with self.assertRaises(K.IntakeError) as cm: self.go(contribute(section='footnote', text='Anything new about frogs.'))
        self.assertIn('argument', str(cm.exception)); self.assertIn('direction', str(cm.exception))
        with self.assertRaises(K.IntakeError): self.go(contribute(section='direction', text='Anything new about frogs.', category='+50'))

    # ---------------------------------------------------------------- a topic page's cells
    def test_a_topic_cell_adds_one_row_with_the_topic_as_its_page(self):
        done = self.go(contribute(page='t', section='direction', text='Cities should plant a tree on every block.', category='+50'))
        self.assertEqual(done['did'], 'pr'); self.assertEqual(done['pages'], [])
        _, edges = self.tables()
        self.assertEqual(bare(edges[-1]), {'page': 't', 'section': 'direction', 'category': '+50', 'text': 'Cities should plant a tree on every block.'})
        self.go(contribute(page='t', section='strength', side='disagree', text='No street anywhere needs a canopy.', category='Total'))
        self.go(contribute(page='t', section='engagement', side='agree', text='Plants a tree in the yard.', category='2', source='A block captain'))
        self.go(contribute(page='t', section='topic_values', side='agree', text='Shade for all'))
        self.go(contribute(page='t', section='rung', side='agree', text='Trees belong on every street.', category='A.1'))
        self.go(contribute(page='t', section='criteria', text='Canopy cover is a fair yardstick.', source='31% in 2024, city survey'))
        _, edges = self.tables()
        got = {e['section']: e for e in edges if e['page'] == 't'}
        self.assertEqual(bare(got['strength']), {'page': 't', 'section': 'strength', 'side': 'disagree', 'category': 'Total', 'text': 'No street anywhere needs a canopy.'})
        self.assertEqual(bare(got['engagement']), {'page': 't', 'section': 'engagement', 'side': 'agree', 'category': '2', 'text': 'Plants a tree in the yard.', 'extra': 'example: A block captain'})
        self.assertEqual(bare(got['topic_values']), {'page': 't', 'section': 'topic_values', 'side': 'agree', 'extra': 'advertised: Shade for all'})
        self.assertEqual(got['rung']['category'], 'A.1')
        self.assertEqual(bare(got['criteria']), {'page': 't', 'section': 'criteria', 'text': 'Canopy cover is a fair yardstick.', 'extra': 'reading: 31% in 2024, city survey'})
        import render_site
        c = render_site.Corpus(self.d, 'after'); c.prov = {'rev': None, 'date': None, 'dirty': False}
        self.assertEqual(len(c.topic_rows['t']), 6)
        self.assertIn('Cities should plant a tree on every block.', render_site.render_topic(c, 't', 'x'))

    def test_a_topic_cell_that_names_a_claim_already_on_the_site_points_at_its_page(self):
        done = self.go(contribute(page='t', section='common', text='Trees cool the streets beneath them.', category='shared'))
        self.assertEqual(done['did'], 'placed')
        _, edges = self.tables()
        self.assertEqual(bare(edges[-1]), {'page': 't', 'section': 'common', 'category': 'shared', 'claim': 'r1'})

    def test_a_topic_cell_needs_its_category_and_a_page_section_is_refused_on_a_topic(self):
        with self.assertRaises(K.IntakeError) as cm: self.go(contribute(page='t', section='direction', text='Anything new about frogs.'))
        self.assertIn('-100, -50, 0, +50, +100', str(cm.exception))
        with self.assertRaises(K.IntakeError): self.go(contribute(page='t', section='rung', side='agree', text='Anything new about frogs.', category='nowhere'))
        with self.assertRaises(K.IntakeError) as cm: self.go(contribute(page='t', section='argument', text='Anything new about frogs.'))
        self.assertIn('topic', str(cm.exception))
        self.assertEqual(self.go(contribute(page='nowhere', section='direction', text='Anything.', category='0'))['did'], 'nothing')

    def test_a_belief_with_reasons_adds_the_belief_and_two_argued_claims_under_it(self):
        body = BELIEF.format(text='Cities should ban gas leaf blowers.', topic='cities', agree='Gas blowers are as loud as a chainsaw at the curb.',
                             disagree='Electric blowers cannot clear wet leaves.', source=NONE)
        done = self.go(event(body, 'belief', title='Belief: Cities should ban gas leaf blowers.'))
        self.assertEqual(done['did'], 'pr')
        pages, edges = self.tables()
        b = 'cities-ban-gas-leaf-blowers'
        self.assertEqual(pages[b], {'key': b, 'kind': 'belief', 'text': 'Cities should ban gas leaf blowers.', 'topic': 't'})
        new = [e for e in edges if e['page'] == b]
        self.assertEqual([(e['section'], e['side']) for e in new], [('argument', 'agree'), ('argument', 'disagree')])
        for e in new:
            self.assertEqual(pages[e['claim']]['parent'], b)
            self.assertEqual(pages[e['claim']]['kind'], 'claim')
        self.assertTrue(any('Strength and positivity' in n for n in done['notes']))

    def test_a_belief_whose_topic_matches_nothing_is_filed_with_no_topic_and_the_pull_request_says_so(self):
        body = BELIEF.format(text='Cities should ban gas leaf blowers.', topic='Noise', agree=NONE, disagree=NONE, source=NONE)
        done = self.go(event(body, 'belief'))
        pages, _ = self.tables()
        self.assertNotIn('topic', pages['cities-ban-gas-leaf-blowers'])
        self.assertTrue(any("No topic matches 'Noise'" in n for n in done['notes']))
        body = self.run.ran('gh', 'pr', 'create')[0]
        self.assertIn("No topic matches 'Noise'", body[body.index('--body') + 1])

    def test_keys_stay_unique_across_the_tables_and_within_one_run(self):
        t = K.Tables(self.d)
        t.add([{'key': 'street-trees-raise-value-homes', 'kind': 'claim', 'text': 'x'}], [])
        t.keys.add('street-trees-raise-value-homes')
        text = 'Street trees raise the value of the homes beside them.'
        self.assertEqual(t.new_key(text), 'street-trees-raise-value-homes-2', 'a key already in pages is taken')
        self.assertEqual(t.new_key(text), 'street-trees-raise-value-homes-3', 'a key handed out this run is taken')
        self.assertEqual(t.new_key('Cities'), 'cities')
        self.assertEqual(K.Tables(self.d).new_key('t is the topic key and stays reserved'), 't-topic-key-stays-reserved')
        self.assertIn('t', K.Tables(self.d).keys, 'topic keys share the namespace edges point into')

    def test_the_rows_still_read_as_a_corpus_after_appending(self):
        self.go(contribute(text='Street trees raise the value of the homes beside them.'))
        import render_site
        c = render_site.Corpus(self.d, 'after')
        self.assertIn('street-trees-raise-value-homes', c.tabs)

    def test_the_pull_request_is_opened_from_a_branch_named_for_the_issue_after_the_workbook_is_synced(self):
        self.go(contribute(text='Street trees raise the value of the homes beside them.', number=12))
        cmds = [' '.join(a[:3]) for a in self.run.log]
        self.assertIn('git checkout -B', cmds)
        self.assertEqual(self.run.ran('git', 'checkout', '-B')[0][-1], 'contrib/issue-12')
        syncs = [a[2] for a in self.run.log if a[1].endswith('sync_content.py')]
        self.assertEqual(syncs, ['--to-workbook', '--check'], 'a pull request that would fail the publish check is never opened')
        self.assertTrue(any(a[1].endswith('integrity.py') for a in self.run.log))
        order = [i for i, a in enumerate(self.run.log) if a[:2] in (['git', 'commit'], ['gh', 'pr'], ['git', 'push'])]
        self.assertEqual([self.run.log[i][:2] for i in order], [['git', 'commit'], ['git', 'push'], ['gh', 'pr']])
        self.assertEqual(self.run.ran('git', 'push')[0][-1], 'HEAD:refs/heads/contrib/issue-12')
        self.assertEqual(self.run.ran('git', 'config', 'user.name')[0][-1], 'github-actions[bot]')

    def test_an_unknown_page_key_adds_nothing_and_says_so_on_the_issue(self):
        before = self.tables()
        done = self.go(contribute(page='nowhere', text='Anything at all that is new.'))
        self.assertEqual(done['did'], 'nothing')
        self.assertEqual(self.tables(), before)
        self.assertIn('no page with the key `nowhere`', self.run.ran('gh', 'issue', 'comment')[0][-1])
        self.assertEqual(self.run.ran('gh', 'issue', 'close')[0][-1], 'not planned', 'an issue with nothing to do is not left open')

    def test_a_title_that_is_only_the_forms_prefix_is_replaced_by_the_claim(self):
        """Without a script the issue arrives under the form's own default title, which is only the prefix."""
        self.go(contribute(section='evidence', text='Shaded blocks were 3 degrees cooler in the 2024 heat survey.', title='Reason to agree: '))
        self.assertEqual(self.run.ran('gh', 'pr', 'create')[0][-3], 'Finding: Shaded blocks were 3 degrees cooler in the 2024 heat survey.')
        self.run.log.clear()
        self.go(contribute(text='Street trees drop limbs on parked cars every storm.', title='Reason to agree: limbs'))
        self.assertEqual(self.run.ran('gh', 'pr', 'create')[0][-3], 'Reason to agree: limbs')

    def test_a_checkout_that_already_loops_is_refused_before_anything_is_written(self):
        """A fresh key has nothing beneath it, so a submission cannot close a loop on its own; what it can do
        is land on a checkout somebody else broke, and then the pull request would carry the loop along."""
        pages, edges = IT.read_csv(self.d)
        edges.append({'page': 'r1', 'section': 'argument', 'side': 'agree', 'claim': 'a'})
        IT.write_csv(pages, edges, self.d, topics=IT.read_topics(self.d))
        before = self.tables()
        with self.assertRaises(K.IntakeError) as cm:
            self.go(contribute(text='Street trees raise the value of the homes beside them.'))
        self.assertIn('circular', str(cm.exception))
        self.assertEqual(self.tables(), before)
        self.assertFalse(self.run.ran('git', 'commit'))

    def test_every_row_a_submission_adds_says_who_added_it_and_when(self):
        """Who typed what is on the row itself, not only in the pull request that is gone once it is merged."""
        stamp = {'added_by': 'ann', 'added': '2026-09-29'}
        def prov(e): return {k: v for k, v in IT.parse_extra(e.get('extra')).items() if k in stamp}
        self.go(contribute(text='Street trees drop limbs on parked cars every storm.'))
        self.go(contribute(section='value', text='Shade', number=8))
        self.go(contribute(page='t', section='direction', text='Cities should plant a tree on every block.', category='+50', number=9))
        self.go(contribute(page='b', side='disagree', text='Trees cool the streets beneath them.', number=10))
        body = BELIEF.format(text='Cities should ban gas leaf blowers.', topic='cities', agree='Gas blowers are as loud as a chainsaw at the curb.',
                             disagree=NONE, source=NONE)
        self.go(event(body, 'belief', number=11))
        _, edges = self.tables()
        new = edges[8:]
        self.assertEqual(len(new), 5)
        for e in new: self.assertEqual(prov(e), stamp, e)
        for e in edges[:8]: self.assertEqual(prov(e), {}, 'a row already in the tables was stamped')
        self.assertEqual(IT.parse_extra(new[1]['extra'])['value'], 'Shade', 'the stamp replaced what the row already carried')
        # the stamp survives the trip through the page specs (which carry every row but the topic cell)
        pages, edges2 = IT.read_csv(self.d)
        back = IT.specs_to_tables(*IT.tables_to_specs(pages, edges2))[1]
        self.assertEqual(sum(prov(e) == stamp for e in back), 4, 'the round trip dropped who added a row')

    # ---------------------------------------------------------------- who proposed a belief
    def proposals(self):
        return IT.read_proposals(self.d)

    def test_a_belief_proposed_with_no_reason_attached_still_says_who_proposed_it(self):
        """No row points at a new belief, so no row's extra cell can carry who added it: the proposals table does."""
        body = BELIEF.format(text='Cities should ban gas leaf blowers.', topic='cities', agree=NONE, disagree=NONE, source=NONE)
        done = self.go(event(body, 'belief', number=11, login='bea'))
        self.assertEqual(done['did'], 'pr')
        b = 'cities-ban-gas-leaf-blowers'
        self.assertEqual(self.proposals(), [{'key': b, 'login': 'bea', 'date': '2026-09-29', 'issue': '11'}])
        pages, edges = self.tables()
        self.assertEqual(len(edges), 8, 'a belief with no reason attached added a row')
        self.assertEqual(pages[b], {'key': b, 'kind': 'belief', 'text': 'Cities should ban gas leaf blowers.', 'topic': 't'},
                         'who proposed a belief is written on the page row, where a scorer could read it')
        self.assertIn(os.path.join(self.d, 'proposals.csv'), self.run.ran('git', 'add')[-1], 'the record is not in the pull request with the belief')
        pr = self.run.ran('gh', 'pr', 'create')[0]
        self.assertIn('content/proposals.csv', pr[pr.index('--body') + 1])
        self.assertIn('Rows added:\n- none', pr[pr.index('--body') + 1], 'a pull request that adds no row leaves the list blank')

    def test_a_belief_proposed_with_reasons_is_recorded_once_and_its_rows_are_stamped_as_before(self):
        body = BELIEF.format(text='Cities should ban gas leaf blowers.', topic='cities', agree='Gas blowers are as loud as a chainsaw at the curb.',
                             disagree='Electric blowers cannot clear wet leaves.', source=NONE)
        self.go(event(body, 'belief'))
        self.assertEqual([(r['key'], r['login']) for r in self.proposals()], [('cities-ban-gas-leaf-blowers', 'ann')],
                         'a reason proposed with the belief was recorded as a belief of its own')
        _, edges = self.tables()
        self.assertEqual([IT.parse_extra(e['extra'])['added_by'] for e in edges[8:]], ['ann', 'ann'])

    def test_only_a_proposed_belief_is_recorded(self):
        self.go(contribute(text='Street trees drop limbs on parked cars every storm.'))
        self.go(contribute(section='upstream', text='Cities should spend more on what cools them.', number=8))
        dup = BELIEF.format(text='Cities should plant more trees.', topic=NONE, agree=NONE, disagree=NONE, source=NONE)
        self.assertEqual(self.go(event(dup, 'belief', number=9))['did'], 'duplicate')
        self.assertEqual(self.proposals(), [], 'a row, a broader belief filed as a claim, or a vote was recorded as a proposed belief')
        self.assertFalse(os.path.exists(os.path.join(self.d, 'proposals.csv')), 'a submission that proposes nothing wrote the table')
        for add in self.run.ran('git', 'add'): self.assertNotIn(os.path.join(self.d, 'proposals.csv'), add)

    def test_a_second_proposal_keeps_the_first_and_the_table_stays_sorted_by_key(self):
        IT.write_proposals([{'key': 'b', 'login': 'bob', 'date': '2026-01-05', 'issue': '3'}], self.d)
        for n, text in ((11, 'Cities should ban gas leaf blowers.'), (12, 'Aldermen should publish their calendars every week.')):
            self.go(event(BELIEF.format(text=text, topic=NONE, agree=NONE, disagree=NONE, source=NONE), 'belief', number=n, login=f'u{n}'))
        self.assertEqual([(r['key'], r['login'], r['issue']) for r in self.proposals()],
                         [('aldermen-publish-calendars-every-week', 'u12', '12'), ('b', 'bob', '3'), ('cities-ban-gas-leaf-blowers', 'u11', '11')])
        with open(os.path.join(self.d, 'proposals.csv')) as fh: self.assertEqual(fh.readline().strip(), ','.join(IT.PROPOSAL_COLS))

    # ---------------------------------------------------------------- votes
    def test_a_vote_on_whether_a_row_bears_on_its_page_is_kept_apart_from_a_vote_on_its_truth(self):
        """A reader can vote on an argument as an argument: yes or no to whether r1 bears on a, which is not the
        same question as whether r1 is true, so neither vote replaces the other."""
        path = os.path.join(self.d, 'votes.csv')
        done = self.go(event(VOTE_ON.format(page='r1', vote='disagree', on='a', why=NONE), 'vote', login='bob', number=3))
        self.assertEqual(done, {'did': 'vote', 'key': 'r1', 'vote': 'disagree', 'on': 'a'})
        comment = self.run.ran('gh', 'issue', 'comment', '3')[0][-1]
        self.assertIn('does not bear on', comment); self.assertIn('p/a.html', comment); self.assertIn('argument as an argument', comment)
        self.go(event(VOTE.format(page='r1', vote='agree', why=NONE), 'vote', login='bob', number=4))
        self.go(event(VOTE_ON.format(page='r1', vote='agree', on='a', why=NONE), 'vote', login='bob', number=5))
        self.assertEqual(sorted((v['key'], v['on'], v['vote'], v['issue']) for v in K.read_votes(path)),
                         [('r1', '', 'agree', '4'), ('r1', 'a', 'agree', '5')])

    def test_a_vote_on_a_row_that_is_not_on_that_page_counts_nothing(self):
        done = self.go(event(VOTE_ON.format(page='r1', vote='agree', on='b', why=NONE), 'vote', number=3))
        self.assertEqual(done, {'did': 'nothing', 'why': 'not a row there'})
        self.assertIn('not a row on `b`', self.run.ran('gh', 'issue', 'comment', '3')[0][-1])
        done = self.go(event(VOTE_ON.format(page='r1', vote='agree', on='nowhere', why=NONE), 'vote', number=4))
        self.assertEqual(done['did'], 'nothing')
        self.assertFalse(os.path.exists(os.path.join(self.d, 'votes.csv')))

    def test_the_reason_on_a_vote_is_read_back_with_the_form_it_belongs_in(self):
        self.go(event(VOTE.format(page='a', vote='disagree', why='Trees drop limbs on cars.'), 'vote', login='bob', number=3))
        comment = self.run.ran('gh', 'issue', 'comment', '3')[0][-1]
        self.assertIn('You wrote: "Trees drop limbs on cars."', comment)
        self.assertIn('p/a.html#add-argument-disagree', comment)
        self.run.log.clear()
        self.go(event(VOTE.format(page='a', vote='agree', why=NONE), 'vote', login='bob', number=4))
        self.assertNotIn('You wrote', self.run.ran('gh', 'issue', 'comment', '4')[0][-1])

    def test_a_vote_is_recorded_committed_to_master_and_the_issue_closed(self):
        done = self.go(event(VOTE.format(page='a', vote='disagree', why=NONE), 'vote', login='bob', number=3))
        self.assertEqual(done, {'did': 'vote', 'key': 'a', 'vote': 'disagree', 'on': ''})
        self.assertEqual(K.read_votes(os.path.join(self.d, 'votes.csv')),
                         [{'key': 'a', 'login': 'bob', 'vote': 'disagree', 'issue': '3', 'date': '2026-09-29', 'on': ''}])
        self.assertEqual(self.run.ran('git', 'push')[0], ['git', 'push', 'origin', 'HEAD:master'])
        i = self.run.log.index(['git', 'push', 'origin', 'HEAD:master'])
        self.assertIn(['gh', 'workflow', 'run', 'pages.yml', '--ref', 'master'], self.run.log[i:], 'the site is rebuilt after the vote lands')
        self.assertTrue(self.run.ran('gh', 'issue', 'close', '3'))
        self.assertIn('never moves a score', self.run.ran('gh', 'issue', 'comment', '3')[0][-1])

    def test_the_latest_vote_per_person_wins_and_rows_are_sorted(self):
        path = os.path.join(self.d, 'votes.csv')
        self.go(event(VOTE.format(page='r1', vote='agree', why=NONE), 'vote', login='bob', number=3))
        self.go(event(VOTE.format(page='a', vote='agree', why=NONE), 'vote', login='zed', number=4))
        self.go(event(VOTE.format(page='a', vote='agree', why=NONE), 'vote', login='bob', number=5))
        self.go(event(VOTE.format(page='a', vote='disagree', why=NONE), 'vote', login='bob', number=6))
        self.assertEqual(K.read_votes(path), [
            {'key': 'a', 'login': 'bob', 'vote': 'disagree', 'issue': '6', 'date': '2026-09-29', 'on': ''},
            {'key': 'a', 'login': 'zed', 'vote': 'agree', 'issue': '4', 'date': '2026-09-29', 'on': ''},
            {'key': 'r1', 'login': 'bob', 'vote': 'agree', 'issue': '3', 'date': '2026-09-29', 'on': ''}])
        with open(path) as fh: self.assertEqual(fh.readline().strip(), 'key,login,vote,issue,date,on')

    def test_a_rejected_push_is_retried_once_after_a_rebase(self):
        run = Runner(fail={('git', 'push', 'origin', 'HEAD:master'): 1})
        self.go(event(VOTE.format(page='a', vote='agree', why=NONE), 'vote'), run=run)
        self.assertEqual(len(run.ran('git', 'push', 'origin', 'HEAD:master')), 2)
        self.assertEqual(len(run.ran('git', 'pull', '--rebase', 'origin', 'master')), 1)
        kinds = [a[1] for a in run.log if a[0] == 'git' and a[1] in ('push', 'pull')]
        self.assertEqual(kinds, ['push', 'pull', 'push'])
        self.assertFalse(run.ran('git', 'reset'), 'what landed changed none of the files the vote is in, and it is applied twice')

    def test_a_vote_is_applied_again_where_what_landed_changed_the_same_file_whether_or_not_git_could_join_the_two(self):
        """Git joins two changes to different lines. What a run writes is worked out from the whole file, so lines taken out of it meanwhile are lines it has read."""
        run = Runner(fail={('git', 'push', 'origin', 'HEAD:master'): 1, ('git', 'diff', '--quiet'): 1}, say={('git', 'rev-parse', 'HEAD'): 'a' * 40})
        self.go(event(VOTE.format(page='a', vote='agree', why=NONE), 'vote'), run=run); votes = os.path.join(self.d, 'votes.csv')
        self.assertEqual(run.ran('git', 'diff', '--quiet'), [['git', 'diff', '--quiet', 'a' * 40, 'origin/master', '--', votes]])
        self.assertEqual([a[1] for a in run.log if a[0] == 'git' and a[1] in ('push', 'pull', 'rebase', 'reset', 'commit')], ['commit', 'push', 'pull', 'reset', 'commit', 'push'])
        self.assertEqual([v['vote'] for v in K.read_votes(votes)], ['agree'])

    def test_a_commit_that_fails_on_top_of_what_landed_is_an_error_unless_nothing_was_left_to_write(self):
        """What landed can be the very thing the run was about to write, and git has nothing to commit then. A commit that fails for any other reason has put a vote nowhere."""
        for left in (0, 1):
            run = Runner(fail={('git', 'push', 'origin', 'HEAD:master'): 1, ('git', 'pull', '--rebase'): 1, ('git', 'diff', '--cached'): left})
            again = lambda args, cwd=None: (1, 'no') if args[:2] == ['git', 'commit'] and run(args, cwd) and len(run.ran('git', 'commit')) == 2 else run(args, cwd) if args[:2] != ['git', 'commit'] else (0, '')
            with self.assertRaises(K.IntakeError) if left else contextlib.nullcontext(): self.go(event(VOTE.format(page='a', vote='agree', why=NONE), 'vote'), run=again)
            self.assertEqual([a[1] for a in run.log if a[0] == 'git' and a[1] in ('push', 'pull', 'reset', 'commit', 'diff')], ['commit', 'push', 'pull', 'reset', 'commit', 'diff'])
            self.assertEqual(len(run.ran('gh', 'workflow', 'run')), 1 - left, 'the site is not published with what landed' if not left else 'the run goes on as if the vote were in')

    def test_a_rebase_that_cannot_finish_reapplies_the_vote_on_top_of_master(self):
        run = Runner(fail={('git', 'push', 'origin', 'HEAD:master'): 1, ('git', 'pull', '--rebase'): 1})
        self.go(event(VOTE.format(page='a', vote='agree', why=NONE), 'vote'), run=run)
        self.assertTrue(run.ran('git', 'rebase', '--abort'))
        self.assertTrue(run.ran('git', 'reset', '--hard', 'origin/master'))
        self.assertEqual(len(run.ran('git', 'commit')), 2)
        self.assertEqual(len(run.ran('git', 'push', 'origin', 'HEAD:master')), 2)
        self.assertEqual(K.read_votes(os.path.join(self.d, 'votes.csv'))[0]['vote'], 'agree')

    def test_two_votes_at_once_converge_and_a_push_rejected_three_times_fails_the_run(self):
        run = Runner(fail={('git', 'push', 'origin', 'HEAD:master'): 2})
        done = self.go(event(VOTE.format(page='a', vote='agree', why=NONE), 'vote'), run=run)
        self.assertEqual(done['did'], 'vote')
        self.assertEqual(len(run.ran('git', 'push', 'origin', 'HEAD:master')), 3)
        run = Runner(fail={('git', 'push', 'origin', 'HEAD:master'): 3})
        with self.assertRaises(K.IntakeError):
            self.go(event(VOTE.format(page='a', vote='agree', why=NONE), 'vote'), run=run)
        self.assertFalse(run.ran('gh', 'workflow', 'run'), 'nothing to publish when nothing landed')

    def test_a_publish_that_cannot_be_started_is_a_warning_and_the_vote_still_counts(self):
        run = Runner(fail={('gh', 'workflow', 'run'): 1})
        out = io.StringIO()
        with contextlib.redirect_stdout(out): done = self.go(event(VOTE.format(page='a', vote='agree', why=NONE), 'vote'), run=run)
        self.assertEqual(done['did'], 'vote')
        self.assertIn('::warning::', out.getvalue()); self.assertIn('actions: write', out.getvalue())
        self.assertTrue(run.ran('gh', 'issue', 'close'))

    def test_a_vote_for_an_unknown_page_counts_nothing(self):
        done = self.go(event(VOTE.format(page='nowhere', vote='agree', why=NONE), 'vote'))
        self.assertEqual(done['did'], 'nothing')
        self.assertFalse(os.path.exists(os.path.join(self.d, 'votes.csv')))
        self.assertEqual(self.run.ran('gh', 'issue', 'close')[0][-1], 'not planned')

    # ---------------------------------------------------------------- when GitHub says no
    def test_a_refused_pull_request_names_the_repository_setting_and_fails(self):
        run = Runner(fail={('gh', 'pr', 'create'): 1},
                     say={('gh', 'pr', 'create'): 'GraphQL: GitHub Actions is not permitted to create or approve pull requests (createPullRequest)'})
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(K.IntakeError):
            self.go(contribute(text='Street trees raise the value of the homes beside them.'), run=run)
        self.assertIn('::error::', out.getvalue())
        self.assertIn(K.PR_SETTING, out.getvalue())
        self.assertTrue(run.ran('git', 'push', '--force'), 'the branch is still pushed so nothing typed is lost')

    def test_the_pull_request_address_is_the_line_gh_prints_and_not_what_it_says_after(self):
        run = Runner(say={('gh', 'pr', 'create'): 'https://github.com/x/y/pull/9\nCreating pull request for contrib/issue-7 into master in x/y\n'})
        done = self.go(contribute(text='Street trees raise the value of the homes beside them.'), run=run)
        self.assertEqual(done['url'], 'https://github.com/x/y/pull/9')
        self.assertIn('https://github.com/x/y/pull/9', run.ran('gh', 'issue', 'comment', '7')[0][-1])

    def test_an_existing_pull_request_for_the_issue_is_brought_up_to_date_when_the_issue_is_edited(self):
        run = Runner(fail={('gh', 'pr', 'create'): 1},
                     say={('gh', 'pr', 'create'): 'a pull request for branch "contrib/issue-7" into branch "master" already exists:\nhttps://github.com/x/y/pull/9'})
        done = self.go(contribute(text='Street trees raise the value of the homes beside them.'), run=run)
        self.assertEqual(done['url'], 'https://github.com/x/y/pull/9')
        self.assertEqual(run.ran('git', 'push', '--force')[0][-1], 'HEAD:refs/heads/contrib/issue-7')
        edit = run.ran('gh', 'pr', 'edit')
        self.assertEqual(edit[0][3], 'contrib/issue-7', 'the open pull request was not brought up to date')
        self.assertIn('--title', edit[0]); self.assertIn('--body', edit[0])
        self.assertIn('Street trees raise the value', edit[0][edit[0].index('--body') + 1])
        comments = run.ran('gh', 'issue', 'comment', '7')
        self.assertEqual(len(comments), 1); self.assertIn('Updated', comments[0][-1]); self.assertNotIn('Thank you', comments[0][-1])

    def test_an_issue_edited_into_a_duplicate_closes_the_pull_request_its_first_version_opened(self):
        run = Runner(say={('git', 'ls-remote'): 'abc\trefs/heads/contrib/issue-7\n'})
        done = self.go(contribute(page='a', text='Trees cool the streets beneath them.'), run=run)
        self.assertEqual(done['did'], 'duplicate')
        close = run.ran('gh', 'pr', 'close')
        self.assertEqual(close[0][3], 'contrib/issue-7'); self.assertIn('--delete-branch', close[0]); self.assertIn('counted as a vote', close[0][close[0].index('--comment') + 1])
        self.assertFalse(self.run.ran('gh', 'pr', 'close'), 'a fresh duplicate has no pull request to close')


OUTLINE = '### The outline\n\n```text\n{text}\n```\n\n### Note\n\n{note}'


def outline(text, note=NONE, **kw):
    """An outline issue as GitHub renders the form: its box is a code block (render: text in outline.yml)."""
    kw.setdefault('title', 'Reason Outline: ')
    return event(OUTLINE.format(text=text, note=note), 'outline', **kw)


class TestTheOutlineForm(unittest.TestCase):
    """The fourth form: a Reason Outline, any number of rows in one post. Each test gets its own copy of the small
    content folder, as TestTheFlow does."""

    @classmethod
    def setUpClass(cls):
        try:
            import render_site  # noqa: F401
        except ImportError as e:
            raise unittest.SkipTest(f'openpyxl missing: {e}')
        cls.src = small_corpus()
        cls.matcher = K.Matcher(cls.src)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.src, ignore_errors=True)

    def setUp(self):
        self.d = tempfile.mkdtemp(prefix='intake-')
        for f in os.listdir(self.src): shutil.copy(os.path.join(self.src, f), self.d)
        self.run = Runner(say={('gh', 'pr', 'create'): 'https://github.com/x/y/pull/9\n'})

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def go(self, ev, run=None):
        return K.process(ev, content=self.d, run=run or self.run, matcher=self.matcher, root=self.d, workbook='/x/ISE_Data_Entry.xlsx')

    def tables(self):
        p, e = IT.read_csv(self.d)
        return {r['key']: r for r in p}, e

    def votes(self):
        return K.read_votes(os.path.join(self.d, 'votes.csv'))

    def comment(self, n=7):
        return self.run.ran('gh', 'issue', 'comment', str(n))[-1][-1]

    def pr_body(self):
        a = self.run.ran('gh', 'pr', 'create')[0]
        return a[a.index('--body') + 1]

    # ---------------------------------------------------------------- reading the form
    def test_the_form_parses_its_box_comes_off_and_a_line_inside_it_is_never_a_heading(self):
        sub = K.submission(outline('Page: [a]\n  + One.\n### Not a heading', note='For the maintainer.')['issue'])
        self.assertEqual(sub['form'], 'outline')
        self.assertEqual(sub['fields'], {'text': '```text\nPage: [a]\n  + One.\n### Not a heading\n```', 'note': 'For the maintainer.'})
        self.assertEqual(K.outline_text(sub['fields']['text']), 'Page: [a]\n  + One.\n### Not a heading')
        self.assertEqual(K.outline_text('```reasons\nPage: [a]\n```'), '```reasons\nPage: [a]\n```', "the language's own fence is the reader's")
        self.assertEqual(K.outline_text('Page: [a]\n  + One.'), 'Page: [a]\n  + One.')
        ev = outline('Page: [a]'); ev['issue']['labels'] = []
        self.assertEqual(K.submission(ev['issue'])['form'], 'outline', 'the heading did not stand in for a label that did not stick')

    def test_the_form_has_the_fields_intake_reads_and_the_workflow_runs_on_it(self):
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
        with open(os.path.join(root, '.github', 'ISSUE_TEMPLATE', 'outline.yml')) as fh: yml = fh.read()
        self.assertIn('labels: [outline]', yml)
        self.assertEqual(set(re.findall(r'^\s+label: (.+)$', yml, re.M)), set(K.FIELDS['outline']))
        self.assertEqual(set(re.findall(r'^\s+id: ([a-z_]+)$', yml, re.M)), {'outline', 'note'})
        self.assertIn('render: text', yml, 'without a code block GitHub shows the outline as a list and loses its indentation')
        with open(os.path.join(root, '.github', 'workflows', 'intake.yml')) as fh: wf = fh.read()
        self.assertIn("contains(github.event.issue.labels.*.name, 'outline')", wf)
        self.assertIn("contains(github.event.issue.body, '### The outline')", wf)
        self.assertIn('gh label create outline', wf)

    def test_two_readings_of_one_form_wait_for_each_other_and_two_forms_do_not(self):
        """Corrected seconds after it was sent, a form is read twice. Side by side, the slower run wrote the form as it was first sent over its correction.
        A run that will read nothing is in no line with them, or it would cancel the correction that waits. The issue of a stake is closed once the stake
        is recorded, and an edit to it was read by nobody, though the page says a stake can be corrected on the day it is made."""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '.github', 'workflows', 'intake.yml')) as fh: wf = fh.read()
        rest = re.search(r'(?m)^concurrency:\n  group: intake-\$\{\{ github\.event\.issue\.number \}\}\$\{\{ (.+) \}\}\n  cancel-in-progress: false\n', wf)[1]
        read = re.search(r'(?m)^    if: >-\n      (.+) && \(\n', wf)[1]
        def comes_to(text, state, label):
            text = text.replace("contains(github.event.issue.labels.*.name, 'stake')", str(label == 'stake')).replace('github.event.issue.state', repr(state))
            self.assertNotIn('github.', text); return eval(re.sub(r'!(?!=)', ' not ', text).replace('&&', ' and ').replace('||', ' or '), {})
        for state, label, is_read in (('open', 'stake', True), ('closed', 'stake', True), ('open', 'vote', True), ('closed', 'vote', False)):
            self.assertIs(comes_to(read, state, label), is_read, (state, label))
            self.assertEqual(comes_to(rest, state, label), '' if is_read else '-unread', (state, label))

    # ---------------------------------------------------------------- filed
    def test_an_outline_files_its_rows_in_one_pull_request_whose_body_is_the_reply(self):
        text = ('Page: [a]\n  + Street trees drop limbs on parked cars every storm.\n'
                '    - Most limbs fall in storms that would break them off anyway.\n'
                '  - Prediction: Planted blocks will need new sidewalks within ten years.\n    Settled by: The 2036 city sidewalk survey')
        done = self.go(outline(text, note='Two reasons and a prediction.'))
        self.assertEqual(done['did'], 'pr'); self.assertEqual(done['url'], 'https://github.com/x/y/pull/9')
        pages, edges = self.tables()
        k = 'street-trees-drop-limbs-parked'
        self.assertEqual(pages[k]['parent'], 'a')
        self.assertEqual(bare(edges[-3]), {'page': 'a', 'section': 'argument', 'side': 'agree', 'claim': k})
        self.assertEqual((edges[-2]['page'], edges[-2]['section'], edges[-2]['side']), (k, 'argument', 'disagree'))
        self.assertEqual(bare(edges[-1]), {'page': 'a', 'section': 'prediction', 'side': 'disagree', 'claim': edges[-1]['claim'],
                                           'deadline': 'The 2036 city sidewalk survey'})
        self.assertEqual(IT.parse_extra(edges[-1]['extra'])['added_by'], 'ann')
        self.assertEqual(self.run.ran('git', 'checkout', '-B')[0][-1], 'contrib/issue-7')
        self.assertEqual([a[2] for a in self.run.log if a[1].endswith('sync_content.py')], ['--to-workbook', '--check'])
        self.assertTrue(any(a[1].endswith('integrity.py') for a in self.run.log))
        body = self.pr_body()
        for want in ('```reasons\n// Filed: 3 new pages and 3 new rows.', f'// new page [{k}] (claim)', 'Note from the sender: Two reasons and a prediction.',
                     'Closes #7', 'Settled by: The 2036 city sidewalk survey'):
            self.assertIn(want, body)
        title = self.run.ran('gh', 'pr', 'create')[0]
        self.assertEqual(title[title.index('--title') + 1], 'Reason Outline: Cities should plant more trees.', 'a title that is only the prefix names the page')
        comment = self.comment()
        self.assertIn('A pull request now carries your rows: https://github.com/x/y/pull/9', comment)
        self.assertIn(f'// new page [{k}] (claim)', comment)
        self.assertIn('edit this issue rather than opening a new one', comment)
        self.assertFalse(self.run.ran('gh', 'issue', 'close'), 'the pull request closes the issue when it is merged')
        self.assertFalse(self.run.ran('git', 'push', 'origin', 'HEAD:master'), 'nothing went straight to master')

    def test_the_reply_reads_back_as_a_post_and_sending_it_back_after_the_merge_adds_nothing(self):
        import outline_read as R
        self.go(outline('Page: [a]\n  + Street trees drop limbs on parked cars every storm.'))
        reply = self.comment()
        inner = reply[reply.index('```reasons\n') + len('```reasons\n'):reply.rindex('\n```')]
        self.assertEqual(R.read(inner, mode='strict').stops, [], 'the reply is not a valid post')
        self.run = Runner(say={('gh', 'pr', 'create'): 'https://github.com/x/y/pull/10\n'})
        before = self.tables()
        done = self.go(outline(inner, number=8))
        self.assertEqual(done['did'], 'nothing'); self.assertEqual(self.tables(), before)
        self.assertIn('Nothing new', self.comment(8))
        self.assertEqual(self.run.ran('gh', 'issue', 'close', '8')[0][-1], 'not planned')
        self.assertFalse(self.run.ran('git', 'commit'))

    def test_typed_words_already_on_the_site_are_a_vote_recorded_in_one_commit_on_the_default_branch(self):
        text = 'Page: [b]\n  + Trees cool the streets beneath them.\n  + Parks cost more to keep than pavement.\n\nPage: [r2]\n  Vote: disagree'
        done = self.go(outline(text))
        self.assertEqual(done['did'], 'pr', 'r1 is not yet a row on b, so the row files it there')
        self.assertEqual(sorted((v['key'], v['vote'], v['on']) for v in self.votes()), [('r1', 'agree', ''), ('r2', 'disagree', ''), ('s1', 'agree', '')])
        pushes = self.run.ran('git', 'push', 'origin', 'HEAD:master')
        self.assertEqual(len(pushes), 1, "a post's votes are one commit, not one push each")
        self.assertIn('Record 3 votes from #7', self.run.ran('git', 'commit')[0][-1])
        self.assertTrue(self.run.ran('gh', 'workflow', 'run', 'pages.yml', '--ref', 'master'))
        _, edges = self.tables()
        self.assertEqual(bare(edges[-1]), {'page': 'b', 'section': 'argument', 'side': 'agree', 'claim': 'r1'})
        self.assertNotIn('votes.csv', ' '.join(self.run.ran('git', 'add')[-1]), 'the votes rode in the pull request as well')
        comment = self.comment()
        self.assertIn('Counted: 3 votes', comment); self.assertIn('never moves a score', comment)
        self.assertIn('// matched [r1] (1.00): counted as your vote to agree', comment)
        self.assertIn('already recorded on master', self.pr_body())

    def test_a_post_of_votes_alone_opens_no_pull_request_and_closes_the_issue(self):
        done = self.go(outline('Page: [r1]\n  Vote: agree', number=4))
        self.assertEqual(done['did'], 'vote')
        self.assertEqual([(v['key'], v['vote'], v['issue']) for v in self.votes()], [('r1', 'agree', '4')])
        self.assertFalse(self.run.ran('gh', 'pr', 'create'))
        self.assertEqual(self.run.ran('gh', 'issue', 'close', '4')[0][-1], 'completed')

    def test_a_post_of_requests_alone_files_nothing_and_leaves_the_issue_open_for_the_maintainer(self):
        before = self.tables()
        done = self.go(outline('Page: [r1]\n  Needs a source: Which survey measured the street temperatures?'))
        self.assertEqual(done['did'], 'request'); self.assertEqual(self.tables(), before)
        self.assertIn('left on this issue for the maintainer', self.comment())
        self.assertFalse(self.run.ran('gh', 'issue', 'close')); self.assertFalse(self.run.ran('gh', 'pr', 'create'))

    # ---------------------------------------------------------------- stops
    def test_a_post_with_stops_files_nothing_and_the_comment_lists_every_stop(self):
        before = self.tables()
        text = 'Page: [a]\n  + Street trees drop limbs on parked cars every storm.\n  + [nope]\n  Matter less: Most limbs are small.\n  Vote: agree'
        done = self.go(outline(text))
        self.assertEqual(done['did'], 'stops'); self.assertEqual(len(done['stops']), 2)
        self.assertEqual(self.tables(), before)
        self.assertFalse(os.path.exists(os.path.join(self.d, 'votes.csv')), 'a vote in a post that stopped was counted')
        comment = self.comment()
        self.assertIn('the outline has 2 stops', comment)
        self.assertIn('- Line 3: there is no page [nope]', comment); self.assertIn("- Line 4: 'Matter less:' is not a label", comment)
        self.assertIn('// stop: Line 3', comment)
        for cmd in (('git', 'commit'), ('git', 'push'), ('gh', 'pr', 'create'), ('gh', 'issue', 'close')): self.assertFalse(self.run.ran(*cmd), cmd)

    def test_an_issue_edited_into_a_stop_closes_the_pull_request_its_first_version_opened(self):
        run = Runner(say={('git', 'ls-remote'): 'abc\trefs/heads/contrib/issue-7\n'})
        done = self.go(outline('Page: [a]\n  + [nope]'), run=run)
        self.assertEqual(done['did'], 'stops')
        close = run.ran('gh', 'pr', 'close')
        self.assertEqual(close[0][3], 'contrib/issue-7'); self.assertIn('--delete-branch', close[0])
        self.assertIn('earlier version of this issue opened is closed', run.ran('gh', 'issue', 'comment', '7')[0][-1])

    def test_an_edited_issue_brings_its_pull_request_up_to_date(self):
        run = Runner(fail={('gh', 'pr', 'create'): 1},
                     say={('gh', 'pr', 'create'): 'a pull request for branch "contrib/issue-7" into branch "master" already exists:\nhttps://github.com/x/y/pull/9'})
        done = self.go(outline('Page: [a]\n  + Street trees drop limbs on parked cars every storm.'), run=run)
        self.assertEqual(done['url'], 'https://github.com/x/y/pull/9')
        edit = run.ran('gh', 'pr', 'edit')
        self.assertEqual(edit[0][3], 'contrib/issue-7'); self.assertIn('Street trees drop limbs', edit[0][edit[0].index('--body') + 1])
        comments = run.ran('gh', 'issue', 'comment', '7')
        self.assertEqual(len(comments), 1); self.assertIn('Updated', comments[0][-1])

    def test_a_reply_too_long_for_github_is_cut_with_a_note_and_every_stop_is_still_listed(self):
        reply = '\n'.join(f'  + Line {i} of a long reply.' for i in range(9000))
        short = K.cut(reply)
        self.assertLessEqual(len(short), K.REPLY_ROOM)
        self.assertTrue(short.endswith('the pull request carries every row'))
        self.assertEqual(K.cut('short'), 'short')
        self.assertEqual(K.fenced('a\n'), '```reasons\na\n```')

    def test_a_checkout_that_already_loops_is_refused_before_a_vote_or_a_row_is_written(self):
        pages, edges = IT.read_csv(self.d)
        edges.append({'page': 'r1', 'section': 'argument', 'side': 'agree', 'claim': 'a'})
        IT.write_csv(pages, edges, self.d, topics=IT.read_topics(self.d))
        before = self.tables()
        with self.assertRaisesRegex(K.IntakeError, 'circular'):
            self.go(outline('Page: [b]\n  + Trees cool the streets beneath them.\n  + Street trees drop limbs on parked cars every storm.'))
        self.assertEqual(self.tables(), before)
        self.assertFalse(os.path.exists(os.path.join(self.d, 'votes.csv')))
        self.assertFalse(self.run.ran('git', 'commit')); self.assertFalse(self.run.ran('git', 'push'))

    # ---------------------------------------------------------------- what a review found
    def test_a_body_too_long_for_one_argument_goes_to_gh_in_a_file(self):
        import random
        rnd = random.Random(7)
        lines = ['Page: [a]'] + ['  + ' + ''.join(chr(0x4E00 + rnd.randrange(3000)) for _ in range(400)) + '\u3002' for _ in range(150)]
        seen = []
        class Reading(Runner):
            def __call__(inner, args, cwd=None):
                for a in args: self.assertLessEqual(len(str(a).encode('utf-8')), K.ARG_ROOM)
                if '--body-file' in args:
                    with open(args[args.index('--body-file') + 1], encoding='utf-8') as fh: seen.append((args[:3], len(fh.read())))
                return Runner.__call__(inner, args, cwd)
        run = Reading(say={('gh', 'pr', 'create'): 'https://github.com/x/y/pull/9\n'})
        done = self.go(outline('\n'.join(lines)), run=run)
        self.assertEqual(done['did'], 'pr')
        self.assertEqual(sorted(a[:2] for a, _ in seen), [['gh', 'issue'], ['gh', 'pr']])
        self.assertTrue(all(n <= K.GITHUB_ROOM for _, n in seen))

    def test_no_line_the_sender_typed_can_close_the_reply_block(self):
        self.assertEqual(K.fenced('a\n  ````\n@octocat see #1'), '`````reasons\na\n  ````\n@octocat see #1\n`````')
        done = self.go(outline('Page: [a]\n  + Members of Congress trade on nonpublic information.\n  ````\n  + @octocat please look, see #1'))
        self.assertEqual(done['did'], 'stops')
        comment = self.comment()
        block = comment[comment.index('`````reasons\n'):]
        self.assertTrue(block.rstrip().endswith('\n`````'))
        self.assertIn('@octocat please look', block)
        self.assertNotIn('@octocat', comment[:comment.index('`````reasons\n')])

    def test_an_edited_issue_takes_back_the_votes_its_earlier_version_counted(self):
        self.go(outline('Page: [b]\n  + Trees cool the streets beneath them.\n  + Parks cost more to keep than pavement.'))
        self.assertEqual(sorted(v['key'] for v in self.votes()), ['r1', 's1'])
        self.run = Runner(say={('gh', 'pr', 'create'): 'https://github.com/x/y/pull/9\n'})
        done = self.go(outline('Page: [b]\n  + Trees cool the streets beneath them.\n  + Street trees drop limbs on parked cars every storm.'))
        self.assertEqual(done['did'], 'pr')
        self.assertEqual(sorted(v['key'] for v in self.votes()), ['r1'])
        self.assertIn('and take back 1 vote from #7', self.run.ran('git', 'commit')[0][-1])
        self.assertIn('Taken back: 1 vote', self.comment())
        # a version that stops casts nothing, so it takes back every vote the issue counted
        self.run = Runner()
        done = self.go(outline('Page: [b]\n  + [nope]'))
        self.assertEqual((done['did'], self.votes()), ('stops', []))
        self.assertEqual(len(self.run.ran('git', 'push', 'origin', 'HEAD:master')), 1)
        self.assertIn('Taken back: 1 vote', self.comment())

    def test_a_vote_on_a_page_the_post_adds_goes_in_its_pull_request(self):
        done = self.go(outline('Belief: Officials should publish their calendars every week.\n  Vote: agree\n'
                               '  + Public calendars let voters see who lobbies whom.'))
        self.assertEqual(done['did'], 'pr')
        self.assertFalse(self.run.ran('git', 'push', 'origin', 'HEAD:master'), 'a vote on a page not yet on the site went to master')
        commit = [a for a in self.run.ran('git', 'add')][-1]
        self.assertIn(os.path.join(self.d, 'votes.csv'), commit)
        self.assertEqual([(v['key'], v['vote']) for v in self.votes()], [('officials-publish-calendars-every-week', 'agree')])
        self.assertIn('on pages this pull request adds', self.pr_body())
        self.assertIn('counts once it is merged', self.comment())

    def test_a_belief_an_outline_proposes_says_who_proposed_it_and_a_post_that_proposes_none_writes_nothing(self):
        done = self.go(outline('Belief: Officials should publish their calendars every week.', login='bea', number=14))
        self.assertEqual(done['did'], 'pr')
        self.assertEqual(done['edges'], [], 'the post was meant to propose a belief with nothing under it')
        self.assertEqual(IT.read_proposals(self.d), [{'key': 'officials-publish-calendars-every-week', 'login': 'bea', 'date': '2026-09-29', 'issue': '14'}])
        self.assertIn(os.path.join(self.d, 'proposals.csv'), self.run.ran('git', 'add')[-1])
        self.assertIn('content/proposals.csv', self.pr_body())
        self.run.log.clear()
        self.go(outline('Page: [a]\n  + Street trees drop limbs on parked cars every storm.', number=15))
        self.assertEqual(len(IT.read_proposals(self.d)), 1, 'a post that adds a row to a page was recorded as proposing a belief')
        self.assertNotIn(os.path.join(self.d, 'proposals.csv'), self.run.ran('git', 'add')[-1])

    def test_a_heading_inside_the_senders_own_fence_stays_in_the_outline(self):
        text = ('```reasons\nPage: [a]\n### Reasons to agree\n  + Street trees drop limbs on parked cars every storm.\n'
                '  + Shade lowers summer power bills for nearby homes.\n```')
        parsed = K.parse_body(OUTLINE.format(text=text, note=NONE))
        self.assertEqual(sorted(parsed), ['Note', 'The outline'])
        self.assertIn('### Reasons to agree', parsed['The outline'])
        done = self.go(outline(text))
        self.assertEqual(done['did'], 'stops', 'the outline lost its lines and was closed as nothing new')
        self.assertIn('### Reasons to agree', self.comment()); self.assertIn('Shade lowers summer power bills', self.comment())
        self.assertFalse(self.run.ran('gh', 'issue', 'close'))
        self.assertEqual(K.parse_body('### The outline\n\n```text\nPage: [a]\n```\n\n### Note\n\nSee you.'), {'The outline': '```text\nPage: [a]\n```', 'Note': 'See you.'})
        import time
        t = time.time(); K.parse_body('### a' + ' ' * 40000 + 'b\n### Note\n\n### a' + ' ' * 40000 + 'b')
        self.assertLess(time.time() - t, 1, 'a heading with a long run of spaces is read in one pass')

    def test_lines_that_were_not_read_keep_the_issue_open(self):
        done = self.go(outline('Page: [a]\n\nI think street trees are great because they cool the sidewalks in July.\nAlso they make the block look nicer.'))
        self.assertEqual(done['did'], 'nothing')
        self.assertFalse(self.run.ran('gh', 'issue', 'close'))
        comment = self.comment()
        self.assertNotIn('every line is already on the site', comment)
        self.assertIn('2 lines of the outline were not read', comment)
        self.assertIn('edit this issue to send it again', comment)
        self.run = Runner()
        done = self.go(outline('Hi Mike,\n\nPage: [r1]\n  Vote: agree', number=4))
        self.assertEqual(self.run.ran('gh', 'issue', 'close', '4')[0][-1], 'completed')
        self.assertIn('open a new issue to send it again', self.comment(4))
        self.assertNotIn('edit this issue', self.comment(4))

    def test_no_body_sent_to_github_is_longer_than_it_takes(self):
        text = '\n'.join(f'- Point {i}: the city should plant trees on block {i} because shade cuts summer heat there.' for i in range(300))
        done = self.go(outline(text))
        self.assertEqual(done['did'], 'stops')
        self.assertLessEqual(len(self.comment()), K.GITHUB_ROOM)
        self.assertIn('more, each marked at its line in the reply', self.comment())
        self.run = Runner(say={('gh', 'pr', 'create'): 'https://github.com/x/y/pull/9\n'})
        text = 'Page: [a]\n' + '\n'.join(f'  + Street trees on block {i} lower the summer heat by about {i % 9 + 1} degrees for walkers there.'
                                         for i in range(200))
        done = self.go(outline(text, note='n' * 29700))
        self.assertEqual(done['did'], 'pr')
        self.assertLessEqual(len(self.pr_body()), K.GITHUB_ROOM)
        self.assertIn('the note is cut here', self.pr_body())
        self.assertLessEqual(len(self.comment()), K.GITHUB_ROOM)

    def test_a_post_nested_as_deep_as_the_form_allows_gets_a_reply(self):
        lines = ['Page: [a]'] + ['\t' * (i // 4) + ' ' * (i % 4) + f'+ c{i}.' for i in range(1, 401)]
        done = self.go(outline('\n'.join(lines)))
        self.assertEqual((done['did'], len(done['edges'])), ('pr', 400))
        self.assertTrue(self.comment())

    def test_a_control_character_never_reaches_the_tables(self):
        done = self.go(outline('Page: [a]\n  + Street trees drop limbs\x0bon parked cars every storm.'))
        self.assertEqual(done['did'], 'pr')
        pages, edges = self.tables()
        self.assertIn('Street trees drop limbs on parked cars every storm.', [p['text'] for p in pages.values()])
        IT.write_entry(*IT.read_csv(self.d), os.path.join(self.d, 'wb.xlsx'), topics=IT.read_topics(self.d))

    def test_an_empty_outline_is_refused(self):
        with self.assertRaises(K.IntakeError): self.go(outline(''))

    def test_a_form_heading_typed_inside_the_outline_box_is_part_of_the_outline(self):
        for head in ('Source', 'Note', 'The outline', 'Why'):
            with self.subTest(head):
                text = (f'Page: [a]\n  + Officials who trade on tips should resign at once.\n### {head}\n'
                        f'  + Officials who front-run votes betray voters every single time.')
                parsed = K.parse_body(OUTLINE.format(text=text, note='Thanks.'))
                self.assertEqual(sorted(parsed), ['Note', 'The outline'])
                self.assertIn('front-run votes', parsed['The outline'])
                self.assertEqual(parsed['Note'], 'Thanks.')

    def test_typed_words_outside_a_code_block_cannot_close_or_mention(self):
        done = self.go(outline('Page: [a]\n  + Officials who trade on tips should resign at once.', note='Fixes #1\n\nAlso @octocat look',
                               title='Fixes #2 now'))
        self.assertEqual(done['did'], 'pr')
        body = self.pr_body()
        self.assertNotIn('#1', body); self.assertNotIn('@octocat', body)
        self.assertIn('Fixes \uff031', body); self.assertIn('Closes #7', body)
        commit = self.run.ran('git', 'commit')[-1]
        self.assertNotIn('#2', commit[commit.index('-m') + 1])
        title = self.run.ran('gh', 'pr', 'create')[0]
        self.assertEqual(title[title.index('--title') + 1], 'Fixes \uff032 now')

    def test_no_issue_address_gh_reference_or_ci_marker_survives_in_typed_words(self):
        done = self.go(outline('Page: [a]\n  + Officials who trade on tips should resign at once.',
                               note='Resolves GH-3. Closes https://github.com/x/y/issues/4 [ci skip]',
                               title='Fixes https://github.com/x/y/issues/1 and closes gh-2 [skip ci]'))
        self.assertEqual(done['did'], 'pr')
        commit = self.run.ran('git', 'commit')[-1]
        pr = self.run.ran('gh', 'pr', 'create')[0]
        for typed in (commit[commit.index('-m') + 1], pr[pr.index('--title') + 1], self.pr_body().rsplit('Note from the sender', 1)[1]):
            for live in (r'github\.com', r'(?i)\bgh-\d', r'(?i)\[\s*(skip ci|ci skip|no ci|skip actions|actions skip)\s*\]'):
                self.assertIsNone(re.search(live, typed), (live, typed))
        self.assertEqual(K.inert('[skip actions] [Actions Skip] [no ci] GH-12 MGH-2 www.github.com/x'),
                         '\uff3bskip actions\uff3d \uff3bActions Skip\uff3d \uff3bno ci\uff3d GH\u201112 MGH-2 www.github\u2024com/x')
        self.run.log.clear()
        done = self.go(contribute(page='a', text='Street trees cool parked cars on hot days [skip ci].', title='Reason to agree: [skip ci]'))
        commit = self.run.ran('git', 'commit')[-1]
        self.assertNotIn('[skip ci]', commit[commit.index('-m') + 1])

    def test_a_reply_with_a_long_run_of_backticks_still_fits_in_a_comment(self):
        class GitHubLike(Runner):
            def __call__(self, args, cwd=None):
                if '--body' in args and len(args[args.index('--body') + 1]) > K.GITHUB_ROOM: return 1, 'Body is too long'
                return super().__call__(args, cwd)
        for text in ('Belief: Zebras should vote in every town election.\n  + Zebras pay taxes on every stripe.\n  ' + '`' * 30000,
                     'Belief: Zebras should vote in every town election.\n  + Zebras pay taxes on every stripe.\n    ' + '`' * 30000 + '\n  + More.'):
            self.run = GitHubLike(say={('gh', 'pr', 'create'): 'https://github.com/x/y/pull/9\n'})
            done = self.go(outline(text))
            self.assertEqual(done['did'], 'stops')
            comment = self.comment()
            self.assertLessEqual(len(comment), K.GITHUB_ROOM)
            self.assertIn('Nothing was filed', comment)
            self.assertRegex(comment, r'\n- Line 3\b', 'the sender gets the list of stops')
        for room in (500, 5000, 60000):
            self.assertLessEqual(len(K.fenced('a\n' + '`' * 30000 + '\nb', room)), room)
        self.assertEqual(K.fenced('a\n```\nb'), '````reasons\na\n```\nb\n````')

    def test_a_vote_push_rebased_onto_newer_rows_leaves_them_in_the_pull_request(self):
        """Two issues share no concurrency group, so a run that pushes a vote can find the default branch moved on: a
        pull request merged meanwhile. The outline's pull request must add rows to what it read and take none away."""
        import subprocess
        if not shutil.which('git'): self.skipTest('git is not installed')
        g = tempfile.mkdtemp(prefix='intake-race-')
        try:
            def sh(*a, cwd=None):
                r = subprocess.run(list(a), cwd=cwd, capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, f'{a}: {r.stdout}{r.stderr}')
                return r.stdout
            me = ['-c', 'user.name=t', '-c', 'user.email=t@example.org', '-c', 'commit.gpgsign=false']
            sh('git', 'init', '-q', '--bare', '-b', 'master', f'{g}/origin.git')
            sh('git', 'clone', '-q', f'{g}/origin.git', f'{g}/seed')
            shutil.copytree(self.d, f'{g}/seed/content')
            with open(f'{g}/seed/wb.xlsx', 'w') as fh: fh.write('a workbook')
            sh('git', *me, 'add', '-A', cwd=f'{g}/seed'); sh('git', *me, 'commit', '-qm', 'seed', cwd=f'{g}/seed')
            sh('git', 'push', '-q', 'origin', 'HEAD:master', cwd=f'{g}/seed')
            for c in ('runner', 'other'): sh('git', 'clone', '-q', f'{g}/origin.git', f'{g}/{c}')
            merged = 'a,argument,agree,,A row merged while the outline run was working.'
            with open(f'{g}/other/content/edges.csv', 'a', encoding='utf-8') as fh: fh.write(merged + '\n')
            sh('git', *me, 'commit', '-qam', 'Merge a contribution', cwd=f'{g}/other')
            raced = []
            def run(args, cwd=None):
                if args[0] == 'gh': return (0, 'https://github.com/x/y/pull/9\n') if args[1:3] == ['pr', 'create'] else (0, '')
                if args[0] == 'python3': return 0, ''
                if args[:2] == ['git', 'push'] and not raced:
                    raced.append(1); sh('git', 'push', '-q', 'origin', 'HEAD:master', cwd=f'{g}/other')
                r = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
                return r.returncode, r.stdout + r.stderr
            done = K.process(outline('Page: [b]\n  + Trees cool the streets beneath them.\n  + Wombats would trade fewer stocks than voters do.'),
                             content=f'{g}/runner/content', run=run, matcher=self.matcher, root=f'{g}/runner', workbook=f'{g}/runner/wb.xlsx')
            self.assertEqual((done['did'], [v['key'] for v in done['votes']], bool(raced)), ('pr', ['r1'], True))
            self.assertIn(merged, sh('git', 'show', 'master:content/edges.csv', cwd=f'{g}/origin.git'))
            change = sh('git', 'diff', 'master...contrib/issue-7', '--', 'content/', cwd=f'{g}/origin.git').split('\n')
            self.assertEqual([l for l in change if l.startswith('-') and not l.startswith('---')], [], 'the pull request takes no row out')
            self.assertTrue(any(l.startswith('+') and 'wombats' in l for l in change), 'and it adds the post\'s rows')
        finally:
            shutil.rmtree(g, ignore_errors=True)


class TestTheMatcherIsQuick(unittest.TestCase):
    """Matcher.nearest scores only the claims an upper bound of the measure cannot rule out, and must find exactly the
    claims that scoring every one in turn finds, with the same scores, or a text could land on the other side of FLAG
    or MERGE from where the site's own measure puts it."""

    @classmethod
    def setUpClass(cls):
        try:
            import render_site  # noqa: F401
        except ImportError as e:
            raise unittest.SkipTest(f'openpyxl missing: {e}')
        cls.m = K.Matcher(K.CONTENT)

    def every(self, text, kinds=None):
        from similarity import words, grams, wjaccard, opposite
        m, w, gv = self.m, words(text), self.m.vector(grams(text))
        out = []
        for i, x in enumerate(m.claims):
            if kinds and x['kind'] not in kinds: continue
            sc = 0.5 * wjaccard(w, m._w[i], m.widf) + 0.5 * sum(v * m._gv[i].get(t, 0.0) for t, v in gv.items())
            if sc >= FLAG: out.append({'key': x['key'], 'kind': x['kind'], 'text': x['text'], 'score': sc, 'opposite': opposite(text, x['text'])})
        return sorted(out, key=lambda r: (-r['score'], r['key']))

    def test_nearest_finds_what_scoring_every_claim_finds(self):
        import random, time
        rnd = random.Random(7)
        texts = []
        for c in rnd.sample(self.m.claims, 12):
            ws = c['text'].split()
            texts += [c['text'], ' '.join(ws[::-1]), ' '.join(ws[:max(1, len(ws) // 2)]), c['text'].replace('-', '').upper()]
        texts += ['abc-def ghi-jkl', 'abcdef ghijkl', 'the of and', '', 'x']
        for text in texts:
            for kinds in (None, ('belief', 'claim'), ('interest',)):
                self.assertEqual(self.m.nearest(text, k=50, kinds=kinds), self.every(text, kinds)[:50], (text, kinds))
        t = time.time()
        for text in texts: self.m.nearest(text)
        self.assertLess((time.time() - t) / len(texts), 0.05, 'a line is matched in well under a tenth of a second')


class TestTheCommandLine(unittest.TestCase):

    def test_dry_run_prints_the_commands_and_runs_none_of_them(self):
        try:
            import render_site  # noqa: F401
        except ImportError as e:
            raise unittest.SkipTest(f'openpyxl missing: {e}')
        d = small_corpus()
        try:
            ev = event(VOTE.format(page='a', vote='agree', why=NONE), 'vote')
            path = os.path.join(d, 'event.json')
            with open(path, 'w') as fh: json.dump(ev, fh)
            calls = []
            real = K.subprocess.run
            K.subprocess.run = lambda *a, **k: calls.append(a) or real(*a, **k)
            out = io.StringIO()
            try:
                with contextlib.redirect_stdout(out), mock.patch.dict(os.environ, GITHUB_RUN_ATTEMPT='2'): code = K.main(['--event', path, '--dry-run', '--content', d])
            finally:
                K.subprocess.run = real
            self.assertEqual(code, 0)
            self.assertEqual(calls, [], 'dry run must not start a process')
            self.assertNotIn('gh api', out.getvalue(), 'a dry run in a job that was started again takes the form for one that has been corrected')
            text = out.getvalue()
            self.assertIn('would run: git push origin HEAD:master', text)
            self.assertIn('would run: gh issue close 7', text)
            self.assertIn('"did": "vote"', text)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_a_run_started_again_does_nothing_once_its_form_has_been_corrected(self):
        """GitHub gives a run that is started again the form as it was when that run first began. The first vote was put back over the one that corrected it."""
        d = small_corpus(); self.addCleanup(shutil.rmtree, d, ignore_errors=True); path = os.path.join(d, 'event.json')
        form = lambda vote: VOTE.format(page='a', vote=vote, why=NONE)
        votes = lambda: [(v['login'], v['vote']) for v in K.read_votes(os.path.join(d, 'votes.csv'))]
        def run(attempt, says, now):
            with open(path, 'w') as fh: json.dump(event(form(says), 'vote'), fh)
            r, out = Runner(say={('gh', 'api'): form(now) + '\n'}), io.StringIO()
            with contextlib.redirect_stdout(out), mock.patch.object(K, 'subprocess_runner', r), mock.patch.dict(os.environ):
                os.environ.pop('GITHUB_RUN_ATTEMPT', None)
                if attempt: os.environ['GITHUB_RUN_ATTEMPT'] = attempt
                self.assertEqual(K.main(['--event', path, '--content', d]), 0)
            return r, out.getvalue()
        for attempt in (None, '1'):
            r, _ = run(attempt, 'disagree', 'disagree'); self.assertEqual((r.ran('gh', 'api'), votes()), ([], [('ann', 'disagree')]), 'a first run asks what it has just been told')
        r, said = run('2', 'agree', 'disagree')
        self.assertEqual(votes(), [('ann', 'disagree')]); self.assertEqual(r.log, [['gh', 'api', 'repos/{owner}/{repo}/issues/7', '--jq', '.body']])
        self.assertIn('#7 has been corrected since this run first began', said); self.assertIn('"why": "corrected since"', said)
        r, _ = run('2', 'agree', 'agree'); self.assertEqual(votes(), [('ann', 'agree')], 'a form nobody has corrected is not read by the run that was started again for it')

    def test_a_post_it_cannot_read_is_answered_on_the_issue(self):
        """Issue 252 came in labelled `contribution` with the claim and none of the form's fields. The run
        failed and nobody told the sender. Now the reason goes back on the issue, and the run still fails."""
        try:
            import render_site  # noqa: F401
        except ImportError as e:
            raise unittest.SkipTest(f'openpyxl missing: {e}')
        d = small_corpus()
        try:
            ev = event('This is a great way of lining up incentives.', 'contribution')
            path = os.path.join(d, 'event.json')
            with open(path, 'w') as fh: json.dump(ev, fh)
            out = io.StringIO()
            with contextlib.redirect_stdout(out): code = K.main(['--event', path, '--dry-run', '--content', d])
            text = out.getvalue()
            self.assertEqual(code, 1, 'a post that files nothing must still fail the run, so the maintainer sees it')
            self.assertIn('::error::', text)
            self.assertIn('would run: gh issue comment 7', text)
            self.assertIn('Nothing from this issue was filed', text)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_an_issue_from_no_form_gets_no_reply(self):
        ev = {'issue': {'number': 9, 'body': 'hello', 'labels': []}}
        self.assertFalse(K.tell_the_sender(ev, K.IntakeError("this issue did not come from one of the site's forms; nothing to do"),
                                           lambda args, cwd=None: self.fail('nothing may run')))

    def test_the_votes_header_is_the_contract(self):
        """`on` came last so that a votes.csv written before it existed is the same table with one column
        fewer: the checked-in file has either header, and the next vote written rewrites it with all six."""
        self.assertEqual(K.VOTE_COLS, ['key', 'login', 'vote', 'issue', 'date', 'on'])
        with open(os.path.join(K.CONTENT, 'votes.csv')) as fh:
            self.assertIn(fh.readline().strip(), (','.join(K.VOTE_COLS), ','.join(K.VOTE_COLS[:-1])))
        self.assertTrue(all('on' in v for v in K.read_votes(os.path.join(K.CONTENT, 'votes.csv'))), 'an older file reads without its on column')

    def test_the_proposals_header_is_the_contract_and_names_no_scored_table(self):
        """Who proposed a belief is kept beside the votes, outside pages and edges: a column of either that named a
        person is a column a scorer could read (test_invariants pins that no such column exists)."""
        self.assertEqual(IT.PROPOSAL_COLS, ['key', 'login', 'date', 'issue'])
        with open(os.path.join(K.CONTENT, 'proposals.csv')) as fh:
            self.assertEqual(fh.readline().strip(), ','.join(IT.PROPOSAL_COLS))
        beliefs = {p['key'] for p in IT.read_csv(K.CONTENT)[0] if p.get('kind') == 'belief'}
        self.assertLessEqual({r['key'] for r in IT.read_proposals(K.CONTENT)}, beliefs, 'a proposal names a key that is not a belief in the tables')

    def test_the_thresholds_are_the_measures_own(self):
        import similarity
        self.assertEqual((K.FLAG, K.MERGE), (similarity.FLAG, similarity.MERGE))


class TestATopicCellTakesTheTemplatesCategories(unittest.TestCase):
    """The Topic Template's five assumption bands, its core split, a second parent and the two rungs above the
    branches are categories a post may name; the form offers each one, and the check accepts what the form offers."""

    def test_the_check_accepts_every_category_the_form_offers(self):
        import intake as K, render_site as RS
        for section in ('stack', 'related'):
            offered = [k for k, _ in RS.FORMS[section]['cats']]
            self.assertEqual(sorted(offered), sorted(K.CATEGORIES[section]), section)
        for band in ('skeptical', 'supportive', 'split'): self.assertIn(band, K.CATEGORIES['stack'])
        self.assertIn('parent', K.CATEGORIES['related'])
        for rung in ('general', 'political', 'topic', 'A', 'A.1'): self.assertTrue(K.RUNG.match(rung), rung)
        self.assertFalse(K.RUNG.match('worldview'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
