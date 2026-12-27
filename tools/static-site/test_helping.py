"""The helping-arguments run (helping/): what it hands out, what it files, and what it refuses."""
import json, os, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import integrity as I
import intake as K
import ise_tables as IT
import render_site as RS
from helping import apply as A, batches as B

BELIEF, FOR, AGAINST = 'Cities should plant more street trees.', 'Street trees cool a block in summer.', 'Street trees lift paving stones.'
NEED = 'Cooler blocks in summer are worth some of a city budget.'


def tables():
    d = tempfile.mkdtemp(prefix='helping-')
    pages = [dict(key='b', kind='belief', text=BELIEF, topic='t')] + [
        dict(key=k, kind='claim', text=x, parent='b') for k, x in (('f', FOR), ('a', AGAINST), ('u', 'Shade lowers the temperature of pavement.'))]
    edges = [dict(page='b', section='argument', side='agree', claim='f'), dict(page='b', section='argument', side='disagree', claim='a'),
             dict(page='f', section='argument', side='agree', claim='u')]
    IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Cities')])
    return d


class TestAHelpingArgumentsRun(unittest.TestCase):
    def setUp(self):
        self.d = tables(); self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)
        self.out = os.path.join(self.d, 'out'); os.mkdir(self.out)
        self.t, self.ledger = K.Tables(self.d), {}

    def hand_out(self):
        gs = B.beliefs(RS.Corpus(self.d, 'helping'), self.ledger)
        with open(os.path.join(self.out, 'h000.json'), 'w', encoding='utf-8') as fh: json.dump(gs, fh)
        return A.handed_out(self.out)

    def file(self, needs, claim='f', **kw):
        row = dict(belief='b', id=claim, helping=[dict(text=x, if_false='') for x in needs], why_none='' if needs else 'direct', note='')
        return A.file(self.t, {('b', claim): row}, self.hand_out(), self.ledger, **kw)

    def test_one_is_filed_on_the_linkage_page_and_moves_no_number(self):
        before = RS.Corpus(self.d, 'before')
        new, reused, opened, held = self.file([NEED])
        self.assertEqual((len(new), reused, len(opened), held), (1, [], 1, []))
        self.t.write(); c = RS.Corpus(self.d, 'after')
        link = c.specs[c.tabs['b']]['args']['agree'][0]['link']
        self.assertEqual([c.rowtext(h) for h in c.helping(link)], [NEED])
        for k in ('b', 'f', 'a'):
            self.assertEqual(c.score(c.tabs[k]), before.score(before.tabs[k]), k)
            self.assertEqual(c.model.evaluate(c.tabs[k])['truth'], before.model.evaluate(before.tabs[k])['truth'], k)
        self.assertEqual(self.t.edges[-1]['page'], opened[0], 'new entries go at the end of the table')

    def test_an_argument_is_handed_out_until_it_is_judged_and_again_when_its_words_change(self):
        self.assertEqual(set(self.hand_out()), {('b', 'f'), ('b', 'a')})
        self.file([]); self.assertEqual(self.ledger['b|f'], {'belief': BELIEF, 'was': FOR, 'needs': [], 'why_none': 'direct'})
        self.assertEqual(set(self.hand_out()), {('b', 'a')})
        self.t.by_key['f']['text'] = 'Street trees cool a block on hot days.'; self.t.write()
        self.assertEqual(set(self.hand_out()), {('b', 'f'), ('b', 'a')})

    def test_filing_twice_adds_nothing(self):
        batches = self.hand_out(); row = dict(belief='b', id='f', helping=[dict(text=NEED)], note='')
        A.file(self.t, {('b', 'f'): row}, batches, self.ledger); n = len(self.t.pages), len(self.t.edges)
        self.assertEqual(A.file(self.t, {('b', 'f'): row}, batches, self.ledger), ([], [], [], []))
        self.assertEqual((len(self.t.pages), len(self.t.edges)), n)

    def test_two_arguments_that_need_the_same_thing_list_one_page(self):
        new, _, _, _ = self.file([NEED]); _, reused, _, held = self.file([NEED], claim='a')
        self.assertEqual((reused, held), (new, []))

    def test_a_sentence_that_cannot_stand_on_its_own_page_is_held_and_nothing_is_filed(self):
        n = len(self.t.pages), len(self.t.edges)
        for text in ('This argument matters to a city.', 'Shade is worth money because heat harms people.', 'Shade is worth money; heat harms people.',
                     'Shade is worth money \u2014 some of it.', 'Shade is worth 40 dollars a tree.', 'Heat harms people, so shade is worth money.', FOR, BELIEF, 'Shade ' * 40 + 'helps.', 'shade helps a city'):
            _, _, _, held = self.file([NEED, text]); self.assertEqual([h[1] for h in held], [text])
        self.assertEqual(((len(self.t.pages), len(self.t.edges)), self.ledger), (n, {}))

    def test_a_sentence_that_already_has_a_page_is_that_page_whatever_its_wording(self):
        old = 'Shade is worth money, so a city should pay for some.'
        self.t.add([dict(key='o', kind='claim', text=old, parent='b')], []); self.t.write()
        new, reused, _, held = self.file([old])
        self.assertEqual((new, reused, held), ([], ['o'], []))

    def test_a_claim_that_rests_on_the_page_that_would_list_it_is_held(self):
        self.t.add([dict(key='z', kind='claim', text='Heat in cities is a problem.', parent='f')], [dict(page='z', section='argument', side='agree', claim='f')])
        self.t.write()
        _, _, _, held = self.file(['Heat in cities is a problem.'])
        self.assertEqual([h[2] for h in held], ['would argue in a circle'])
        self.assertEqual(I.cycles_in_tables(self.t.pages, self.t.edges), [])

    def test_words_changed_after_the_batch_was_cut_hold_the_decision(self):
        batches = self.hand_out(); self.t.by_key['f']['text'] = 'Street trees cool a street.'
        held = A.file(self.t, {('b', 'f'): dict(belief='b', id='f', helping=[], note='')}, batches, self.ledger)[3]
        self.assertEqual([h[2] for h in held], ['has changed since the batch was cut'])

    def test_a_hand_edit_rewords_one_or_drops_it(self):
        new, _, _, _ = self.file([NEED, 'Heat harms people.'], edits={NEED: 'Cooler blocks are worth some of a city budget.', 'Heat harms people.': ''})
        self.assertEqual([self.t.by_key[k]['text'] for k in new], ['Cooler blocks are worth some of a city budget.'])

    def test_only_a_second_readers_decisions_are_read(self):
        path = os.path.join(self.d, 'journal.jsonl')
        rows = lambda **kw: dict(type='result', result=dict(rows=[dict(belief='b', id='f', helping=[], **kw)]))
        with open(path, 'w', encoding='utf-8') as fh: fh.write('\n'.join(map(json.dumps, (dict(type='started'), rows()))))
        self.assertEqual(A.decisions([path]), {})
        with open(path, 'a', encoding='utf-8') as fh: fh.write('\n' + json.dumps(rows(note='')))
        self.assertEqual(set(A.decisions([path])), {('b', 'f')})


class TestTheRecord(unittest.TestCase):
    def test_every_page_the_record_names_is_a_helping_argument_where_it_says(self):
        t = K.Tables(os.path.join(HERE, 'content')); kinds = {p['key']: p.get('kind') for p in t.pages}
        link = {(e.get('page'), e.get('claim')): e.get('link') for e in t.edges if e.get('section') == 'argument'}
        needs = {(e['page'], e.get('claim')) for e in t.edges if I.helping_argument(kinds.get(e.get('page')), e)}
        wrong = [(where, k) for where, d in B.judged().items() for k in d['needs']
                 if tuple(where.split('|')) in link and (link[tuple(where.split('|'))], k) not in needs]
        self.assertEqual(wrong, [])


if __name__ == '__main__':
    unittest.main()
