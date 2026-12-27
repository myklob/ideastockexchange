"""Tests for elsewhere.py, the table that links a page to the same claim on another argument site, and what a page shows of it.

Two rules matter here. An address that is not on the other site's own hosts never reaches a page. And everything goes
one way: the table is a link and nothing else, so no score reads it and nothing on the other site is fetched.
"""
import ast, json, os, re, shutil, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from urllib.parse import parse_qs, urlsplit
import builders as B
import elsewhere as EL
import intake as K
from test_views import corpus
from test_intake import Runner, event, small_corpus

HERE = os.path.dirname(os.path.abspath(__file__))
CLAIM, THESIS = 'https://www.kialo.com/trees-cool-the-streets-15551.2', 'https://www.kialo.com/cities-should-plant-more-trees-15551'
MAPPED = 'https://debatemap.app/debates/what-shape-is-the-earth-demo.1xSIqiEQR7u4Xn88Q9_t_g?s=0v-/iEX/57w/RQre92wNQ3mDdq3E7hUD7Q'
SCORERS = ('score_reference', 'evidence', 'confidence', 'tally', 'sensitivity', 'reasonrank', 'similarity', 'integrity', 'conformance',
           'views', 'predictions', 'ise_tables', 'outcome', 'score_rules', 'engagement', 'market', 'marks', 'wars', 'exchanges', 'aif')


def imports(name):
    with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: tree = ast.parse(fh.read())
    got = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import): got.update(a.name.split('.')[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module: got.add(node.module.split('.')[0])
    return got


class AnAddressIsOnTheOtherSiteOrIsRefused(unittest.TestCase):

    def test_a_claim_on_the_sites_own_hosts_is_taken(self):
        for site, address in (('kialo', CLAIM), ('kialo', 'https://kialo.com/a-debate-1234'), ('howdju', 'https://www.howdju.com/p/1234'),
                              ('wikidata', 'https://www.wikidata.org/wiki/Q42'), ('debatemap', MAPPED),
                              ('lokitalk', 'https://lokitalk.com/p/123')):
            self.assertIsNone(EL.fault(site, address), address)

    def test_an_address_anywhere_else_is_refused_however_it_is_dressed(self):
        for site, address in (('kialo', 'http://www.kialo.com/a-debate-1234'), ('kialo', 'https://www.kialo.com.evil.example/a-debate-1234'),
                              ('kialo', 'https://evil.example/www.kialo.com/a-1'), ('kialo', 'https://user:pw@www.kialo.com/a-debate-1234'),
                              ('kialo', 'https://www.kialo.com:8443/a-debate-1234'), ('kialo', 'https://www.kialo.com/'), ('kialo', ''),
                              ('kialo', 'https://www.kialo.com/a"onmouseover="x'), ('kialo', 'javascript:alert(1)'),
                              ('kialo', 'https://www.kialo.com/a debate'), ('wikidata', 'https://www.wikidata.org/w/index.php'), ('howdju', CLAIM), ('nowhere', CLAIM),
                              ('debatemap', 'https://debatemap.app/debates/a-map.abc'), ('debatemap', 'https://debatemap.app/debates/a-map.abc?s=abc'),
                              ('debatemap', MAPPED + '&extra=x')):
            self.assertIsNotNone(EL.fault(site, address), f'{site}: {address}')

    def test_what_follows_the_path_is_dropped(self):
        self.assertEqual(EL.clean(CLAIM + '?path=15551.0~15551.2&active=x#frag'), CLAIM)
        self.assertEqual(EL.clean('HTTPS://WWW.Kialo.com/a-debate-1234/'), 'https://www.kialo.com/a-debate-1234')

    def test_the_part_that_names_the_claim_on_debate_map_is_kept_and_nothing_else_is(self):
        self.assertEqual(EL.clean(MAPPED + '&timeline=x#frag'), MAPPED)
        self.assertEqual(EL.clean(MAPPED.replace('?', '?analytics=1&')), MAPPED)
        both = MAPPED.split('?')[0] + '?s=7O-/_EX/abcdefghij-klmnop_qrst'      # a claim's number there holds dashes and underscores
        self.assertEqual((EL.clean(both), EL.fault('debatemap', both)), (both, None))
        self.assertEqual(EL.clean(CLAIM + '?' + MAPPED.split('?')[1]), CLAIM, 'no other site names a claim that way')

    def test_every_site_listed_is_https_on_its_own_host(self):
        self.assertGreater(len(EL.SITES), 1)
        for key, x in EL.SITES.items():
            self.assertTrue(x['name'] and x['hosts'], key)
            m = re.fullmatch(r'https://([^/]+)/', x['home'])
            self.assertIsNotNone(m, key); self.assertIn(m.group(1), x['hosts'], key)

    def test_a_link_says_the_number_the_other_site_knows_the_claim_by(self):
        row = lambda site, address: {'site': site, 'address': address}
        self.assertEqual(EL.words(row('kialo', CLAIM)), 'claim 15551.2')
        self.assertEqual(EL.words(row('kialo', THESIS)), 'debate 15551')
        self.assertEqual(EL.words(row('debatemap', MAPPED)), 'a claim in the map \u201cwhat shape is the earth demo\u201d')
        self.assertEqual(EL.words(row('wikidata', 'https://www.wikidata.org/wiki/Q42')), 'Q42')
        self.assertLessEqual(len(EL.words(row('howdju', 'https://www.howdju.com/p/' + 'x' * 90))), 40)


class TheTable(unittest.TestCase):

    def setUp(self): self.d = tempfile.mkdtemp(prefix='elsewhere-')
    def tearDown(self): shutil.rmtree(self.d, ignore_errors=True)

    def test_no_table_is_no_links(self):
        self.assertEqual(EL.read(self.d), [])

    def test_a_link_reads_back_as_it_was_recorded(self):
        rows = EL.record([], 'r1', 'kialo', CLAIM + '?active=x', 'from', '2026-12-24', 'ann')
        EL.write(self.d, rows)
        self.assertEqual(EL.read(self.d), [{'page': 'r1', 'site': 'kialo', 'address': CLAIM, 'how': 'from', 'date': '2026-12-24', 'added_by': 'ann'}])

    def test_the_same_address_on_the_same_page_is_one_row_the_later_one(self):
        rows = EL.record([], 'r1', 'kialo', CLAIM, 'same', '2026-12-01')
        rows = EL.record(rows, 'r1', 'kialo', CLAIM + '#x', 'from', '2026-12-24')
        rows = EL.record(rows, 'a', 'kialo', CLAIM, 'same', '2026-12-24')
        self.assertEqual([(r['page'], r['how'], r['date']) for r in rows], [('r1', 'from', '2026-12-24'), ('a', 'same', '2026-12-24')])

    def test_a_row_that_is_not_a_claim_on_its_site_stops_the_read(self):
        good = {'page': 'r1', 'site': 'kialo', 'address': CLAIM, 'how': 'from', 'date': '2026-12-24', 'added_by': ''}
        for change in ({'address': 'https://evil.example/x-1'}, {'site': 'nowhere'}, {'how': 'copied'}, {'date': 'yesterday'}, {'page': ''}):
            EL.write(self.d, [dict(good, **change)])
            with self.assertRaises(ValueError, msg=str(change)): EL.read(self.d)
        EL.write(self.d, [good]); self.assertEqual(len(EL.read(self.d)), 1)

    def test_a_pages_links_put_where_its_words_came_from_first(self):
        rows = EL.record([], 'r1', 'wikidata', 'https://www.wikidata.org/wiki/Q42', 'same', '2026-12-24')
        rows = EL.record(rows, 'r1', 'kialo', CLAIM, 'from', '2026-12-24')
        rows = EL.record(rows, 'a', 'kialo', THESIS, 'from', '2026-12-24')
        by = EL.linked(rows)
        self.assertEqual([r['how'] for r in by['r1']], ['from', 'same']); self.assertEqual(len(by['a']), 1)
        self.assertEqual(EL.same_as(by['r1']), {'isBasedOn': [CLAIM], 'sameAs': ['https://www.wikidata.org/wiki/Q42']})


class NoScoreReadsIt(unittest.TestCase):

    def test_no_scorer_imports_it_or_names_its_table(self):
        for name in SCORERS:
            self.assertNotIn('elsewhere', imports(name), f'{name}.py imports elsewhere')
            with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: src = fh.read()
            self.assertNotRegex(src, r'elsewhere\.csv|\.elsewhere\b', f'{name}.py reads the table of links to other sites')

    def test_it_imports_nothing_of_the_sites_and_fetches_nothing(self):
        mine = {f[:-3] for f in os.listdir(HERE) if f.endswith('.py')}
        self.assertEqual(imports('elsewhere') & mine, set(), 'elsewhere.py is handed rows; it reads no table but its own')
        with open(os.path.join(HERE, 'elsewhere.py'), encoding='utf-8') as fh: src = fh.read()
        self.assertNotRegex(src, r'urlopen|requests\.|http\.client|socket', 'nothing on another site is fetched')


class TestTheFormThatLinksAClaim(unittest.TestCase):
    """The builder of another tool says that a page of theirs makes the claim a page here makes. It goes through a pull
    request, so somebody reads the claim there first, and what cannot be linked is answered and nothing is written."""

    MAP = 'https://debatemap.app/debates/street-trees.abc123?s=ab1/cd2EfGh3iJkL4mNoP5qRsT'

    def setUp(self):
        self.content = small_corpus()
        self.root = tempfile.mkdtemp(prefix='elsewhere-root-')

    def tearDown(self):
        for d in (self.content, self.root): shutil.rmtree(d, ignore_errors=True)

    def sent(self, page='p1', site='Debate Map', address=MAP, **kw):
        kw.setdefault('title', f'Also argued elsewhere: {page}')
        return event(f'### Page\n\n{page}\n\n### Other site\n\n{site}\n\n### Claim address\n\n{address}\n', 'elsewhere', **kw)

    def run_(self, ev, r=None):
        r = r or Runner(say={('gh', 'pr', 'create'): 'https://github.com/x/y/pull/9\n'})
        return K.process(ev, content=self.content, run=r, root=self.root), r

    def comment(self, r): return next(a[a.index('--body') + 1] for a in r.ran('gh', 'issue', 'comment'))

    def test_the_form_parses_by_its_label_and_by_its_heading(self):
        ev = self.sent()
        sub = K.submission(ev['issue'])
        self.assertEqual((sub['form'], sub['fields']), ('elsewhere', {'page': 'p1', 'site': 'Debate Map', 'address': self.MAP}))
        ev['issue']['labels'] = []
        self.assertEqual(K.submission(ev['issue'])['form'], 'elsewhere')

    def test_the_issue_form_declares_the_fields_the_page_sends_and_every_site_the_table_knows(self):
        import render_site as RS
        at = os.path.join(HERE, '..', '..', '.github')
        with open(os.path.join(at, 'ISSUE_TEMPLATE', 'elsewhere.yml')) as fh: yml = fh.read()
        self.assertEqual(set(re.findall(r'^\s+label: (.+)$', yml, re.M)), set(K.FIELDS['elsewhere']))
        self.assertEqual(set(re.findall(r'^\s+id: (.+)$', yml, re.M)), set(K.FIELDS['elsewhere'].values()))
        self.assertIn('labels: [elsewhere]', yml)
        self.assertEqual(re.findall(r'^ {8}- (.+)$', yml, re.M), sorted(x['name'] for x in EL.SITES.values()))
        c = RS.Corpus(self.content, 'form')
        q = parse_qs(urlsplit(re.search(r'href="([^"]*)"', RS.elsewhere_link(c, c.tabs['p1'])).group(1).replace('&amp;', '&')).query)
        self.assertEqual(q, {'template': ['elsewhere.yml'], 'page': ['p1']})
        with open(os.path.join(at, 'workflows', 'intake.yml')) as fh: wf = fh.read()
        for want in ("'elsewhere'", '### Claim address', 'gh label create elsewhere'): self.assertIn(want, wf)

    def test_a_link_goes_through_a_pull_request_with_one_row_and_nothing_else(self):
        done, r = self.run_(self.sent(address=self.MAP + '&view=2#x', number=31, login='ann'))
        self.assertEqual((done['did'], done['kind'], done['key'], done['site'], done['address']), ('pr', 'elsewhere', 'p1', 'debatemap', self.MAP))
        self.assertEqual(EL.read(self.content), [{'page': 'p1', 'site': 'debatemap', 'address': self.MAP, 'how': 'same', 'date': '2026-09-29', 'added_by': 'ann'}])
        self.assertEqual([a for add in r.ran('git', 'add') for a in add[3:]], [EL.path(self.content)], 'the commit holds the table of links and nothing a score reads')
        self.assertEqual(len(r.ran('git', 'commit')), 1); self.assertTrue(r.ran('gh', 'pr', 'create'))
        self.assertFalse([a for a in r.ran('git', 'push') if 'master' in ' '.join(a) and 'contrib/issue-31' not in ' '.join(a)], 'a link is never pushed straight to the main line')
        body = r.ran('gh', 'pr', 'create')[0]; body = body[body.index('--body') + 1]
        for want in (self.MAP, 'Closes #31', 'would have to agree with the other'): self.assertIn(want, body)
        self.assertTrue(self.comment(r).startswith('Thank you.'), self.comment(r)); self.assertIn('https://github.com/x/y/pull/9', self.comment(r))
        self.assertFalse(r.ran('gh', 'issue', 'close'), 'the pull request closes the issue when it is merged')

    def test_what_cannot_be_linked_is_answered_and_nothing_is_written(self):
        for ev, code, says in ((self.sent(page='nope'), 'unknown page', 'no page with the key'),
                               (self.sent(page='i1'), 'not a claim', 'a belief or a claim'),
                               (self.sent(site='Another Site'), 'unknown site', 'one of Ameliorate, Debate Map'),
                               (self.sent(address='https://example.org/debates/x.y'), 'bad address', 'not on debatemap.app'),
                               (self.sent(address=CLAIM), 'bad address', 'not on debatemap.app'),
                               (self.sent(address='http://debatemap.app/debates/x.y'), 'bad address', 'https://'),
                               (self.sent(address='https://debatemap.app/'), 'bad address', 'the front of debatemap.app'),
                               (self.sent(address=self.MAP.split('?')[0]), 'bad address', 'click the claim there')):
            done, r = self.run_(ev)
            self.assertEqual((done['did'], done['why']), ('nothing', code))
            self.assertIn(says, self.comment(r)); self.assertIn('Nothing was linked', self.comment(r))
            self.assertTrue(r.ran('gh', 'issue', 'close')); self.assertFalse(r.ran('git', 'commit')); self.assertFalse(r.ran('gh', 'pr', 'create'))
            self.assertFalse(os.path.exists(EL.path(self.content)))

    def test_a_page_already_linked_keeps_its_row_even_when_its_words_came_from_there(self):
        rows = EL.record([], 'p1', 'debatemap', self.MAP, 'from', '2026-09-01', 'bob')
        EL.write(self.content, rows)
        done, r = self.run_(self.sent())
        self.assertEqual((done['did'], done['why']), ('nothing', 'already linked'))
        self.assertEqual(EL.read(self.content), rows, 'where the words were brought in from was written over'); self.assertFalse(r.ran('git', 'commit'))

    def test_an_edited_form_that_no_longer_asks_for_the_link_closes_the_pull_request_its_first_version_opened(self):
        """Left open, it could be merged with an address its sender took back."""
        EL.write(self.content, EL.record([], 'p2', 'debatemap', self.MAP, 'same', '2026-09-01', 'bob'))
        for ev in (self.sent(address='https://example.org/x', number=31), self.sent(page='p2', number=31), self.sent(page='nope', number=31)):
            done, r = self.run_(ev, Runner(say={('git', 'ls-remote'): 'abc\trefs/heads/contrib/issue-31\n'}))
            self.assertEqual(done['did'], 'nothing'); self.assertEqual([a[3] for a in r.ran('gh', 'pr', 'close')], ['contrib/issue-31'], done)
            _, r = self.run_(ev)
            self.assertFalse(r.ran('gh', 'pr', 'close'), 'a first version has no pull request to close')

    def test_the_page_can_be_given_by_its_whole_address(self):
        done, r = self.run_(self.sent(page=K.SITE + 'p/p1.html'))
        self.assertEqual((done['did'], done['key']), ('pr', 'p1'))

    def test_what_was_typed_for_a_page_reaches_the_answer_as_plain_words(self):
        done, r = self.run_(self.sent(page='p1` @octocat fixes #1 `'))
        self.assertEqual(done['why'], 'unknown page'); self.assertIn('`p1 @octocat fixes #1 `', self.comment(r)); self.assertEqual(self.comment(r).count('`'), 2)

    def test_one_kialo_claim_under_two_addresses_is_linked_once(self):
        """Kialo opens a claim by the number at the end, and its own page writes more words before that than the table does."""
        same = ('https://www.kialo.com/trees-cool-15551.2', 'https://www.kialo.com/planting-street-trees-cools-the-streets-beneath-them-15551.2')
        self.assertTrue(EL.same_claim('kialo', *same))
        self.assertTrue(EL.same_claim('kialo', 'https://www.kialo.com/x-15551.0', 'https://www.kialo.com/y-15551'), "a debate's main claim")
        for a, b in (('x-15551.2', 'x-15551.20'), ('x-15551.2', 'x-15552.2'), ('x-15551', 'x-1555')):
            self.assertFalse(EL.same_claim('kialo', 'https://www.kialo.com/' + a, 'https://www.kialo.com/' + b), (a, b))
        self.assertFalse(EL.same_claim('howdju', 'https://www.howdju.com/propositions/12/x', 'https://www.howdju.com/propositions/12/y'))
        rows = EL.record([], 'p1', 'kialo', same[0], 'from', '2026-09-01', 'bob'); EL.write(self.content, rows)
        done, r = self.run_(self.sent(site='Kialo', address=same[1]))
        self.assertEqual((done['did'], done['why']), ('nothing', 'already linked')); self.assertEqual(EL.read(self.content), rows)

    def test_an_edited_form_brings_its_own_pull_request_up_to_date(self):
        ev = self.sent(site='Howdju', address='https://www.howdju.com/propositions/12/x', number=31)
        done, r = self.run_(ev, Runner(fail={('gh', 'pr', 'create'): 1}, say={('gh', 'pr', 'create'):
                            'a pull request for branch "contrib/issue-31" into branch "master" already exists:\nhttps://github.com/x/y/pull/9'}))
        self.assertEqual((done['did'], done['site'], done['url']), ('pr', 'howdju', 'https://github.com/x/y/pull/9'))
        self.assertTrue(r.ran('git', 'checkout', '-B', 'contrib/issue-31'))
        edit = r.ran('gh', 'pr', 'edit')
        self.assertEqual((len(edit), edit[0][3]), (1, 'contrib/issue-31')); self.assertIn('https://www.howdju.com/propositions/12/x', edit[0][edit[0].index('--body') + 1])
        self.assertTrue(self.comment(r).startswith('Updated: '), self.comment(r))


class WhatAPageShows(unittest.TestCase):
    """One small site built twice: with a reason brought in from Kialo, a belief brought in from Kialo that is also the
    same claim as a Wikidata item, and with no table at all."""

    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.with_, cls.without = corpus(), corpus()
        rows = EL.record([], 'r1', 'kialo', CLAIM, 'from', '2026-12-24', 'ann')
        rows = EL.record(rows, 'a', 'kialo', THESIS, 'from', '2026-12-24', 'ann')
        rows = EL.record(rows, 'a', 'wikidata', 'https://www.wikidata.org/wiki/Q42', 'same', '2026-12-24')
        rows = EL.record(rows, 'gone', 'kialo', CLAIM + '9', 'same', '2026-12-24')
        EL.write(cls.with_, rows)
        cls.out_w, cls.out_n = tempfile.mkdtemp(prefix='el-w-'), tempfile.mkdtemp(prefix='el-n-')
        cls.cw, cls.broken_w = RS.build(cls.with_, cls.out_w)
        cls.cn, cls.broken_n = RS.build(cls.without, cls.out_n)

    @classmethod
    def tearDownClass(cls):
        for d in ('with_', 'without', 'out_w', 'out_n'): shutil.rmtree(getattr(cls, d, ''), ignore_errors=True)

    def page(self, out, name):
        with open(os.path.join(out, name), encoding='utf-8') as fh: return fh.read()

    def numbers(self, out, key):
        m = re.search(r'<dl\b[^>]*class="readout"[^>]*>(.*?)</dl>', self.page(out, f'p/{key}.html'), re.S)
        self.assertIsNotNone(m, f'{key} has no numbers')
        return dict(re.findall(r'<dt>(.*?)</dt><dd>(.*?)</dd>', m.group(1), re.S))

    def test_both_builds_are_whole(self):
        self.assertEqual((self.broken_w, self.broken_n), ([], []))
        self.assertEqual(len(self.cw.elsewhere), 4); self.assertEqual(self.cn.elsewhere, [])

    def test_no_link_moves_any_number(self):
        moved = 0
        for pid in self.cw.specs:
            key = self.cw.key[pid]
            self.assertEqual(self.cw.truth(pid), self.cn.truth(pid), f'{key}: a link moved the truth score')
            if self.cw.kind(pid) in ('belief', 'claim'):
                self.assertEqual(self.cw.score(pid), self.cn.score(pid), f'{key}: a link moved the Score')
                moved += abs(self.cw.score(pid)) > 0.01
            self.assertEqual(self.cw.conf.of(pid), self.cn.conf.of(pid)); self.assertEqual(self.cw.rank.of(pid), self.cn.rank.of(pid))
        self.assertTrue(moved, 'every Score here is 0, so the comparison above shows nothing')
        for key in ('b', 'r2', 'e1'):
            self.assertEqual(self.page(self.out_w, f'p/{key}.html'), self.page(self.out_n, f'p/{key}.html'), key)

    def test_a_linked_page_names_the_other_site_among_its_numbers(self):
        r1 = self.numbers(self.out_w, 'r1')
        self.assertIn('Brought in from Kialo', r1); self.assertNotIn('Also argued on Kialo', r1)
        self.assertIn(f'<a href="{CLAIM}" target="_blank" rel="nofollow noopener">claim 15551.2</a>', r1['Brought in from Kialo'])
        self.assertIn(f'href="../{B.PAGE}#elsewhere"', r1['Brought in from Kialo'])
        a = self.numbers(self.out_w, 'a')
        self.assertIn('debate 15551', a['Brought in from Kialo']); self.assertIn('>Q42</a>', a['Also argued on Wikidata'])
        seen = 0
        for key in ('a', 'b', 'r1', 'r2'):
            for name in self.numbers(self.out_n, key):
                self.assertNotRegex(name, r'^(Brought in from|Also argued on) ', f'{key}: nothing is linked in this build'); seen += 1
        self.assertGreater(seen, 0)

    def test_the_link_on_a_page_opens_a_note_that_exists(self):
        m = re.search(r'<div class="note" id="elsewhere"><h3>(.*?)</h3><p>(.*?)</p></div>', self.page(self.out_w, B.PAGE), re.S)
        self.assertIsNotNone(m, 'the builders page has no note for the link to open')
        self.assertIn('Brought in from', m.group(2)); self.assertIn('Also argued on', m.group(2))

    def test_the_links_are_in_the_pages_own_files_and_in_one_file_for_all(self):
        with open(os.path.join(self.out_w, 'p', 'r1.json'), encoding='utf-8') as fh: one = json.load(fh)
        self.assertEqual(one['elsewhere'], [{'site': 'kialo', 'name': 'Kialo', 'address': CLAIM, 'how': 'from', 'date': '2026-12-24'}])
        with open(os.path.join(self.out_n, 'p', 'r1.json'), encoding='utf-8') as fh: self.assertEqual(json.load(fh)['elsewhere'], [])
        with open(os.path.join(self.out_w, 'data', 'elsewhere.json'), encoding='utf-8') as fh: every = json.load(fh)
        self.assertEqual(sorted((x['page'], x['site'], x['how']) for x in every), [('a', 'kialo', 'from'), ('a', 'wikidata', 'same'), ('r1', 'kialo', 'from')],
                         'a link to a page the tables do not hold is not published')
        with open(os.path.join(self.out_n, 'data', 'elsewhere.json'), encoding='utf-8') as fh: self.assertEqual(json.load(fh), [])
        self.assertNotIn('ann', json.dumps(every), 'who recorded a link is in the table and not in the published file')

    def test_the_pages_json_ld_names_the_claim_there(self):
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', self.page(self.out_w, 'p/a.html'), re.S)
        self.assertTrue(blocks)
        got = {}
        for b in blocks:
            d = json.loads(b)
            for k in ('sameAs', 'isBasedOn'):
                if k in d: got[k] = d[k]
        self.assertEqual(got, {'sameAs': ['https://www.wikidata.org/wiki/Q42'], 'isBasedOn': [THESIS]})
        for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', self.page(self.out_n, 'p/a.html'), re.S):
            self.assertNotIn('isBasedOn', json.loads(b)); self.assertNotIn('sameAs', json.loads(b))

    def test_an_address_off_the_other_site_stops_the_build(self):
        import render_site as RS
        d, out = corpus(), tempfile.mkdtemp(prefix='el-bad-')
        try:
            with open(EL.path(d), 'w', encoding='utf-8') as fh:
                fh.write(','.join(EL.COLS) + '\nr1,kialo,https://evil.example/trees-15551.2,from,2026-12-24,\n')
            with self.assertRaises(ValueError): RS.build(d, out)
        finally:
            shutil.rmtree(d, ignore_errors=True); shutil.rmtree(out, ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
