"""belief_xml.py: every belief and claim page as ISE Belief Page XML v0.1."""
import os
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from collections import Counter

import belief_xml as BX
import evidence as EV
import ise_tables as IT

HERE = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(HERE, 'content')
XSD = os.path.join(HERE, '..', '..', 'src', 'core', 'schemas', 'ise-belief-page.schema.xsd')


class TheLiveTables(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages, cls.edges = IT.read_source(CONTENT)
        cls.out = tempfile.mkdtemp(prefix='ise-belief-xml-')
        cls.report = BX.export(cls.pages, cls.edges, IT.read_topics(CONTENT), cls.out)
        cls.files = {f[:-4]: os.path.join(cls.out, f) for f in os.listdir(cls.out)}
        cls.docs = {k: ET.parse(f).getroot() for k, f in cls.files.items()}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.out)

    def test_every_belief_and_claim_page_is_written(self):
        kinds = Counter(p['kind'] for p in self.pages)
        self.assertGreater(kinds['belief'], 0)
        self.assertEqual(self.report['beliefs'], kinds['belief'])
        self.assertEqual(self.report['claims'], kinds['claim'])
        self.assertEqual(len(self.files), kinds['belief'] + kinds['claim'])

    def test_every_page_link_lands_on_a_written_page(self):
        checked = 0
        for doc in self.docs.values():
            for el in doc.iter():
                ref = el.get('page') if el.tag in ('reason-to-agree', 'reason-to-disagree') else \
                    el.get('ref') if el.tag == 'related-belief' else None
                if ref:
                    self.assertIn(ref, self.files)
                    checked += 1
        self.assertGreater(checked, 1000)

    def test_no_score_is_frozen_into_a_file(self):
        for doc in self.docs.values():
            for el in doc.iter():
                for name in ('score', 'linkage', 'importance'):
                    if el.tag != 'evidence' or name == 'linkage':
                        self.assertIn(el.get(name, ''), ('',), f"{doc.get('id')} <{el.tag}> {name}")

    def test_every_carried_row_is_written(self):
        keys = {p['key'] for p in self.pages if p['kind'] in BX.KINDS}
        rows = Counter(e['section'] for e in self.edges if e.get('page') in keys)
        written = Counter()
        for doc in self.docs.values():
            written['argument'] += len(doc.findall('argument-trees/*/*'))
            written['evidence'] += len(doc.findall('evidence-ledger/evidence'))
            written['interest'] += len(doc.findall('interests-analysis/interest-rankings/interest'))
            written['assumption'] += len(doc.findall('assumptions/*/assumption'))
            written['criterion'] += len(doc.findall('objective-criteria/criterion'))
            written['prediction'] += len(doc.findall('testable-predictions/prediction'))
            written['falsify'] += len(doc.findall('falsifiability/test'))
            written['media'] += len(doc.findall('media-resources/media'))
            written['person'] += len(doc.findall('people/person'))
            written['component'] += len(doc.findall('components/component'))
            written['law'] += len(doc.findall('legal-framework/law'))
        for section, count in written.items():
            self.assertEqual(count, rows[section], section)
        self.assertGreater(written['evidence'], 0)
        self.assertEqual(self.report['dropped'], {}, 'a section the schema has no home for: extend the schema')

    def test_evidence_bears_on_its_own_page(self):
        n = 0
        for doc in self.docs.values():
            for ev in doc.iter('evidence'):
                self.assertEqual(ev.get('bears-on'), doc.get('id'))
                n += 1
        self.assertGreater(n, 0)

    @unittest.skipUnless(shutil.which('xmllint'), 'xmllint not installed')
    def test_every_page_validates_against_the_schema(self):
        files = sorted(self.files.values())
        for i in range(0, len(files), 500):
            r = subprocess.run(['xmllint', '--noout', '--schema', XSD, *files[i:i + 500]],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr[-2000:])


class TheMapping(unittest.TestCase):
    def setUp(self):
        self.pages = [
            {'key': 'tax-carbon', 'kind': 'belief', 'text': 'We should tax carbon.', 'topic': 'carbon'},
            {'key': 'taxes-cut-use', 'kind': 'claim', 'text': 'Taxing a good reduces its use.'},
            {'key': 'study-found-cut', 'kind': 'claim', 'text': 'A study found a 10 percent cut.', 'etype': 'rct'},
            {'key': 'someone-said-so', 'kind': 'claim', 'text': 'Someone said so.'},
            {'key': 'firms-pass-on', 'kind': 'claim', 'text': 'Firms pass the cost on.'},
            {'key': 'cheap-energy', 'kind': 'interest', 'text': 'Households want cheap energy.'},
            {'key': 'states-go-ahead', 'kind': 'claim', 'text': 'Without a national tax, supporters can win one state at a time.'},
            {'key': 'firms-wait', 'kind': 'claim', 'text': 'Without a national tax, opponents keep the prices they have.'},
        ]
        self.edges = [
            {'page': 'tax-carbon', 'section': 'argument', 'side': 'agree', 'claim': 'taxes-cut-use'},
            {'page': 'tax-carbon', 'section': 'argument', 'side': 'disagree', 'text': 'Prices rise for the poor.'},
            {'page': 'tax-carbon', 'section': 'evidence', 'side': 'agree', 'claim': 'study-found-cut', 'source': 'J. Econ (2020)'},
            {'page': 'tax-carbon', 'section': 'evidence', 'side': 'disagree', 'claim': 'someone-said-so'},
            {'page': 'tax-carbon', 'section': 'value', 'extra': 'value: Fairness | srank: 3 | orank: 1 | why: x'},
            {'page': 'tax-carbon', 'section': 'interest', 'side': 'disagree', 'claim': 'cheap-energy'},
            {'page': 'tax-carbon', 'section': 'assumption', 'side': 'disagree', 'claim': 'firms-pass-on'},
            {'page': 'tax-carbon', 'section': 'motive', 'side': 'agree', 'extra': 'advertised: Climate | actual: Revenue'},
            {'page': 'tax-carbon', 'section': 'similar', 'side': 'moderate', 'claim': 'taxes-cut-use'},
            {'page': 'tax-carbon', 'section': 'definition', 'extra': 'term: Carbon tax | definition: A levy per ton.'},
            {'page': 'tax-carbon', 'section': 'prediction', 'side': 'agree', 'claim': 'taxes-cut-use', 'deadline': 'By 2030'},
            {'page': 'tax-carbon', 'section': 'alternative', 'side': 'agree', 'claim': 'states-go-ahead'},
            {'page': 'tax-carbon', 'section': 'alternative', 'side': 'disagree', 'claim': 'firms-wait'},
        ]
        self.topics = [{'key': 'climate', 'name': 'Climate'}, {'key': 'carbon', 'name': 'Carbon pricing', 'parent': 'climate'}]
        self.doc = ET.fromstring(BX.Converter(self.pages, self.edges, self.topics).render('tax-carbon'))

    def one(self, path):
        found = self.doc.find(path)
        self.assertIsNotNone(found, path)
        return found

    def test_page_and_topic(self):
        self.assertEqual(self.doc.get('id'), 'bel-tax-carbon')
        self.assertEqual((self.doc.get('topic-category'), self.doc.get('topic-subcategory')), ('Climate', 'Carbon pricing'))

    def test_reasons_carry_the_whole_claim_and_link_its_page(self):
        pro = self.one('argument-trees/reasons-to-agree/reason-to-agree')
        self.assertEqual((pro.get('id'), pro.get('label'), pro.get('page')),
                         ('rta-tax-carbon-001', 'Taxing a good reduces its use.', 'bel-taxes-cut-use'))
        con = self.one('argument-trees/reasons-to-disagree/reason-to-disagree')
        self.assertEqual((con.get('label'), con.get('page')), ('Prices rise for the poor.', ''))

    def test_evidence_tier_from_the_source_type_and_blank_when_none(self):
        found, unnamed = self.doc.findall('evidence-ledger/evidence')
        self.assertEqual((found.get('tier'), found.get('format'), found.get('stance'), found.get('source')),
                         ('T1', 'rct', 'supports', 'J. Econ (2020)'))
        self.assertEqual((unnamed.get('tier'), unnamed.get('stance')), ('', 'weakens'))

    def test_every_source_type_has_a_tier(self):
        self.assertEqual(set(BX.TIER), set(EV.ESIW))
        self.assertTrue(set(BX.TIER.values()) <= {'T1', 'T2', 'T3', 'T4'})

    def test_values_interests_motives_assumptions(self):
        v = self.one('values-analysis/value-rankings/value')
        self.assertEqual((v.get('label'), v.get('supporter-rank'), v.get('opponent-rank'), v.get('gap')), ('Fairness', '3', '1', '2'))
        i = self.one('interests-analysis/interest-rankings/interest')
        self.assertEqual((i.get('label'), i.get('side')), ('Households want cheap energy.', 'opponents'))
        self.assertEqual(self.one('values-analysis/advertised-vs-actual/supporters/actual').text, 'Revenue')
        self.assertEqual(self.one('assumptions/to-reject/assumption').get('id'), 'asm-tax-carbon-r01')
        self.assertEqual(self.one('belief-mapping/similar/related-belief').get('stance'), 'more-moderate')
        self.assertEqual(self.one('definitions/definition').get('term'), 'Carbon tax')

    def test_a_prediction_keeps_its_side_and_deadline(self):
        pred = self.one('testable-predictions/prediction')
        self.assertEqual((pred.get('id'), pred.get('stance'), pred.get('deadline'), pred.get('page')),
                         ('pred-tax-carbon-001', 'supports', 'By 2030', 'bel-taxes-cut-use'))

    def test_what_each_side_would_do_with_no_agreement_keeps_its_side_and_is_left_out_where_nobody_listed_one(self):
        said = [(a.get('id'), a.get('side'), a.get('label')) for a in self.doc.findall('resolution/best-alternatives/alternative')]
        self.assertEqual(said, [('res-tax-carbon-b01', 'supporters', 'Without a national tax, supporters can win one state at a time.'),
                                ('res-tax-carbon-b02', 'opponents', 'Without a national tax, opponents keep the prices they have.')])
        rest = [e for e in self.edges if e['section'] != 'alternative']
        self.assertNotIn('best-alternatives', BX.Converter(self.pages, rest, self.topics).render('tax-carbon'))

    @unittest.skipUnless(shutil.which('xmllint'), 'xmllint not installed')
    def test_the_schema_takes_a_page_with_every_part_this_one_has(self):
        d = tempfile.mkdtemp(prefix='ise-belief-xml-one-')
        try:
            path = os.path.join(d, 'one.xml')
            with open(path, 'w', encoding='utf-8') as fh: fh.write(BX.Converter(self.pages, self.edges, self.topics).render('tax-carbon'))
            r = subprocess.run(['xmllint', '--noout', '--schema', XSD, path], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        finally: shutil.rmtree(d)

    def test_a_section_the_schema_lacks_is_counted_not_written(self):
        conv = BX.Converter(self.pages, self.edges + [{'page': 'tax-carbon', 'section': 'brand_new', 'text': 'x'}], self.topics)
        conv.render('tax-carbon')
        self.assertEqual(conv.dropped, Counter({'brand_new': 1}))


if __name__ == '__main__':
    unittest.main()
