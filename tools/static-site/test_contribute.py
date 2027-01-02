"""Tests for the browser-side duplicate check (contribute.js).

The page scores what a reader types against every claim already in the tables, and the intake Action re-checks
with similarity.py. The two must agree, or the page promises a merge the Action refuses (or the other way
round). So the port is held to intake.Matcher, the Python engine over the very list the page loads
(data/claims_index.json), to 1e-9 on real pairs, and the URLs it opens are held to the issue-form field ids the
Action parses.
"""
import html, json, os, re, shutil, subprocess, sys, tempfile, unittest
from urllib.parse import parse_qs, urlsplit
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import similarity as S

HERE = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(HERE, 'content')
JS = os.path.join(HERE, 'contribute.js')
REPO = 'https://github.com/myklob/ideastockexchange'

RUNNER = r"""
var C = require(process.argv[2]), fs = require('fs');
var job = JSON.parse(fs.readFileSync(process.argv[3], 'utf8')), model = C.build(job.claims), out = {};
out.constants = {FLAG: C.FLAG};
out.folded = job.folds.map(C.fold);
out.words = job.claims.map(function (c) { return C.words(c.text); });
out.widf = model.widf;
out.scores = job.pairs.map(function (p) { return C.score(job.claims[p[0]].text, job.claims[p[1]].text, model); });
out.nearest = job.queries.map(function (q) {
  return C.nearest(q, model, 5).map(function (m) { return {key: m.claim.key, score: m.score, same: m.same}; });
});
out.kinds = job.kinds.map(function (q) {
  return C.nearest(q.text, model, 5, q.kinds).map(function (m) { return {key: m.claim.key, kind: m.claim.kind, score: m.score}; });
});
out.interestSections = C.INTEREST_SECTIONS; out.notAClaim = C.NOT_A_CLAIM;
out.urls = job.urls.map(function (u) { return C.issueUrl(REPO, u.section, u.side, u.page, u.fields); });
out.vote = C.voteUrl(REPO, 'some-key', 'disagree');
out.voteOn = C.voteUrl(REPO, 'some-key', 'agree', 'some-page');
out.parsed = [C.parseVote(out.vote), C.parseVote(out.voteOn), C.parseVote('https://example.org/issues/new?page=a')];
var up = {id: 'a', vote: 'agree'}, down = {id: 'a', vote: 'disagree'}, one = C.castVote({b: 'agree'}, up);
out.cast = [one, C.castVote(one, down), C.castVote(one, up)];
out.rated = [C.castVote({}, {id: 'a', vote: 7}), C.castVote({a: 7}, {id: 'a', vote: 9}), C.castVote({a: 9}, {id: 'a', vote: 9})];
out.titles = job.titles.map(function (t) { return C.voteTitle(t[0], t[1], t[2], t[3], t[4]); });
process.stdout.write(JSON.stringify(out));
""".replace('REPO', json.dumps(REPO))


def run_node(job, script=None):
    d = tempfile.mkdtemp(prefix='ise-contrib-')
    try:
        runner, inp = os.path.join(d, 'run.js'), os.path.join(d, 'job.json')
        with open(runner, 'w', encoding='utf-8') as fh: fh.write(script or RUNNER)
        with open(inp, 'w', encoding='utf-8') as fh: json.dump(job, fh)
        r = subprocess.run(['node', runner, JS, inp], capture_output=True, text=True, timeout=120)
        if r.returncode: raise AssertionError('node failed: ' + r.stderr)
        return json.loads(r.stdout)
    finally:
        shutil.rmtree(d, ignore_errors=True)


class TestTheScoringPort(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if not shutil.which('node'): raise unittest.SkipTest('node is not on PATH')
        if not os.path.isdir(CONTENT): raise unittest.SkipTest('no content tables')
        import render_site, intake
        cls.m = intake.Matcher(CONTENT)
        cls.claims = cls.m.claims
        self_check = render_site.claims_index(cls.m.c, CONTENT)['claims']
        assert [x['key'] for x in self_check] == [x['key'] for x in cls.claims]
        at = {x['key']: i for i, x in enumerate(cls.claims)}
        # the pairs the site's own detector flags share many words; the strided ones are ordinary strangers
        cls.pairs = [(at[str(cls.m.c.key[r['a']])], at[str(cls.m.c.key[r['b']])]) for r in S.Similarity(cls.m.c).pairs()[:16]
                     if str(cls.m.c.key[r['a']]) in at and str(cls.m.c.key[r['b']]) in at][:12]
        n = len(cls.claims)
        cls.pairs += [(i, (i * 7 + 3) % n) for i in range(0, n, max(1, n // 16))][:16]
        cls.pairs = [p for p in cls.pairs if p[0] != p[1]]
        longest = max(range(n), key=lambda i: len(S.words(cls.claims[i]['text'])))
        cls.exact = cls.claims[longest]['text']
        cls.reworded = ' '.join(reversed(cls.exact.split()))
        cls.expect = {'exact': cls.claims[longest]['key'], 'reworded': cls.claims[longest]['key']}
        cls.queries = [cls.exact, cls.reworded, 'Rainfall in the Cascades peaks in November.',
                       'The constructor of a bridge answers for its load.']
        interest = next(x for x in cls.claims if x['kind'] == 'interest')
        cls.kinds = [{'text': interest['text'], 'kinds': ['interest']}, {'text': interest['text'], 'kinds': ['belief', 'claim']},
                     {'text': cls.exact, 'kinds': ['belief', 'claim']}, {'text': cls.exact, 'kinds': ['interest']}]
        cls.urls = [
            {'section': 'argument', 'side': 'disagree', 'page': 'some-belief',
             'fields': {'text': 'A ban moves the money into spouses and partnerships.', 'source': 'GAO 2024'}},
            {'section': 'belief', 'side': 'agree', 'page': None,
             'fields': {'text': 'Cities should abolish parking minimums.', 'topic': 'zoning',
                        'agree': 'Parking mandates raise rents.', 'disagree': 'Street parking fills up.'}},
            {'section': 'evidence', 'side': 'agree', 'page': 'some-belief', 'fields': {'text': 'x' * 9000}},
            {'section': 'evidence', 'side': 'agree', 'page': 'some-belief', 'fields': {'text': 'A short finding.', 'source': 'y' * 7000}},
            {'section': 'falsify', 'side': 'disagree', 'page': 'some-belief',
             'fields': {'title': 'Would move it: ', 'text': 'A matched study finds no trading edge.', 'url': 'https://example.org/s', 'date': '2026-09-30'}},
            {'section': 'direction', 'side': 'agree', 'page': 'some-topic', 'fields': {'title': 'Position: ', 'text': 'Cities should plant trees.', 'category': '+50'}},
            {'section': 'cba', 'side': 'disagree', 'page': 'some-belief',
             'fields': {'title': 'Cost or benefit: ', 'text': 'Officials pay to sell their holdings.', 'magnitude': '20000', 'mag_low': '5000',
                        'mag_high': '60000', 'units': 'dollars per official per term', 'who': 'Officials need rules they can follow'}},
        ]
        long_claim = 'Members regularly trade in the industries their own committees oversee, which puts a private financial stake on both sides of decisions they control.'
        cls.titles = [['some-key', 'agree', None, None, None], ['some-key', 'disagree', None, long_claim, None],
                      ['r1', 'agree', 'a', 'A short reason.', long_claim], ['r1', 'disagree', 'a', long_claim, 'A short page.'],
                      ['k', 'agree', None, '  spaced   out\nclaim  ', None]]
        cls.folds = [' Trees  cool\nthe streets. ', '\u201cShade\u201d isn\u2019t \u2018free\u2019', 'Up 5% ...', 'Up -5%', '\u041c\u043e\u0441\u043a\u0432\u0430 2020', '', '...', 'A\u00a0tree.', *(x['text'] for x in cls.claims[::50])]
        cls.out = run_node({'claims': cls.claims, 'pairs': cls.pairs, 'queries': cls.queries, 'kinds': cls.kinds, 'urls': cls.urls,
                            'titles': cls.titles, 'folds': cls.folds})

    def python_score(self, i, j):
        """Similarity.between() over the Matcher's weights: the same rule, the weights the page has."""
        m = self.m
        return 0.5 * S.wjaccard(m._w[i], m._w[j], m.widf) + 0.5 * sum(v * m._gv[j].get(k, 0.0) for k, v in m._gv[i].items())

    def test_the_constants_are_the_engines(self):
        self.assertEqual(self.out['constants'], {'FLAG': S.FLAG})

    def test_words_are_the_same_words_to_the_page_and_to_the_action(self):
        import intake
        self.assertEqual(self.out['folded'], [intake._fold(x) for x in self.folds]); self.assertGreater(len(self.folds), 100)
        self.assertEqual([[m['same'] for m in near] for near in self.out['nearest'][:2]], [[i == 0 for i in range(len(near))] if n == 0 else [False] * len(near) for n, near in enumerate(self.out['nearest'][:2])],
                         'the words of a claim are not known for it, or words in another order are')

    def test_words_and_weights_match_python(self):
        for i, x in enumerate(self.claims):
            self.assertEqual(self.out['words'][i], S.words(x['text']), x['text'])
        self.assertEqual(set(self.out['widf']), set(self.m.widf))
        for t, v in self.m.widf.items(): self.assertAlmostEqual(self.out['widf'][t], v, delta=1e-12)

    def test_the_index_the_page_loads_carries_interests_with_their_kind(self):
        self.assertEqual({x['kind'] for x in self.claims}, {'belief', 'claim', 'interest'})
        self.assertEqual(sum(1 for x in self.claims if x['kind'] == 'interest'), sum(1 for p in self.m.c.specs if self.m.c.kind(p) == 'interest'))

    def test_a_form_matches_only_the_kinds_its_section_takes(self):
        """An interest form sees interests and nothing else; every other form sees beliefs and claims, so a
        need is never offered as a duplicate of a reason. The Action filters the same way."""
        import intake
        self.assertEqual(self.out['interestSections'], list(intake.INTEREST_SECTIONS))
        self.assertEqual(set(self.out['notAClaim']), {'similar', 'media', *intake.CELLS_ONLY}, 'the page would promise a vote for words intake files, or the other way round')
        as_interest, as_claim, exact_claim, exact_interest = self.out['kinds']
        self.assertTrue(as_interest); self.assertEqual(as_interest[0]['kind'], 'interest'); self.assertGreaterEqual(as_interest[0]['score'], S.MERGE)
        self.assertTrue(all(m['kind'] == 'interest' for m in as_interest))
        self.assertTrue(all(m['kind'] in ('belief', 'claim') for m in as_claim))
        self.assertNotIn(as_interest[0]['key'], [m['key'] for m in as_claim])
        self.assertTrue(exact_claim); self.assertTrue(all(m['kind'] in ('belief', 'claim') for m in exact_claim))
        self.assertTrue(all(m['kind'] == 'interest' for m in exact_interest))
        for q, got in zip(self.kinds, self.out['kinds']):
            want = self.m.nearest(q['text'], kinds=tuple(q['kinds']))
            self.assertEqual([m['key'] for m in got], [r['key'] for r in want], q)

    def test_score_matches_the_action_on_real_pairs(self):
        self.assertGreaterEqual(len(self.pairs), 20)
        for (i, j), got in zip(self.pairs, self.out['scores']):
            self.assertAlmostEqual(got, self.python_score(i, j), delta=1e-9, msg=f'{self.claims[i]["key"]} vs {self.claims[j]["key"]}')

    def test_nearest_puts_an_exact_duplicate_first_at_merge(self):
        exact, reworded, stranger = self.out['nearest'][:3]
        self.assertTrue(exact)
        self.assertEqual(exact[0]['key'], self.expect['exact'])
        self.assertGreaterEqual(exact[0]['score'], S.MERGE)
        self.assertTrue(reworded)
        self.assertEqual(reworded[0]['key'], self.expect['reworded'])
        self.assertGreaterEqual(reworded[0]['score'], S.FLAG)
        self.assertEqual(stranger, [])

    def test_nearest_is_what_the_action_would_find(self):
        """Same list, same order, same scores to 1e-9: what the page shows is what intake.py will do."""
        for q, got in zip(self.queries, self.out['nearest']):
            want = self.m.nearest(q)
            self.assertEqual([m['key'] for m in got], [r['key'] for r in want], q)
            for m, r in zip(got, want): self.assertAlmostEqual(m['score'], r['score'], delta=1e-9)

    def test_issue_urls_carry_the_form_field_ids(self):
        arg, belief, long, wide, mover, cell, cost = (urlsplit(u) for u in self.out['urls'])
        for u in (arg, belief, long, wide, mover, cell, cost): self.assertEqual(u.path, '/myklob/ideastockexchange/issues/new')
        k = parse_qs(cost.query)
        self.assertEqual({f: k[f][0] for f in ('magnitude', 'mag_low', 'mag_high', 'units', 'who')},
                         {f: self.urls[6]['fields'][f] for f in ('magnitude', 'mag_low', 'mag_high', 'units', 'who')}, 'the estimate does not reach the issue')
        for f in ('magnitude', 'units', 'who'): self.assertNotIn(f, parse_qs(arg.query), 'an empty field was sent')
        m = parse_qs(mover.query)
        self.assertEqual(m['title'], ['Would move it: A matched study finds no trading edge.'], 'the title the form carries is not used')
        self.assertEqual(m['section'], ['falsify']); self.assertEqual(m['url'], ['https://example.org/s']); self.assertEqual(m['date'], ['2026-09-30'])
        self.assertNotIn('category', m)
        t = parse_qs(cell.query)
        self.assertEqual(t['category'], ['+50']); self.assertEqual(t['page'], ['some-topic']); self.assertEqual(t['title'], ['Position: Cities should plant trees.'])
        self.assertLessEqual(len(wide.query), 6000, 'a pasted citation of any length must still open the issue')
        self.assertEqual(parse_qs(wide.query)['text'], ['A short finding.'])
        a = parse_qs(arg.query)
        self.assertEqual(a['template'], ['contribute.yml']); self.assertEqual(a['labels'], ['contribution'])
        self.assertEqual(a['page'], ['some-belief']); self.assertEqual(a['section'], ['argument'])
        self.assertEqual(a['side'], ['disagree']); self.assertEqual(a['source'], ['GAO 2024'])
        self.assertEqual(a['text'], [self.urls[0]['fields']['text']])
        self.assertEqual(a['title'], ['Reason to disagree: ' + self.urls[0]['fields']['text'][:60]])
        b = parse_qs(belief.query)
        self.assertEqual(b['template'], ['belief.yml']); self.assertEqual(b['labels'], ['belief'])
        self.assertEqual(b['title'], ['Belief: Cities should abolish parking minimums.'])
        self.assertEqual(b['topic'], ['zoning']); self.assertEqual(b['agree'], ['Parking mandates raise rents.'])
        self.assertEqual(b['disagree'], ['Street parking fills up.'])
        self.assertNotIn('page', b)
        self.assertLessEqual(len(long.query), 6000, 'the free text must be cut to keep the query under GitHub\'s limit')
        self.assertTrue(parse_qs(long.query)['text'][0].startswith('xxx'))
        v = urlsplit(self.out['vote'])
        self.assertEqual(parse_qs(v.query), {'template': ['vote.yml'], 'labels': ['vote'], 'page': ['some-key'],
                                             'vote': ['disagree'], 'title': ['👎 Feels false: some-key']})
        v = urlsplit(self.out['voteOn'])
        self.assertEqual(parse_qs(v.query)['on'], ['some-page'], 'a vote on whether a row bears on its page lost the page')
        self.assertEqual(parse_qs(v.query)['title'], ['👍 Strong linkage: "some-key" bears on "some-page"'])

    def test_a_thumb_is_one_click_that_is_kept_changed_or_taken_back(self):
        """The owner, December 2026, of a thumb that opened a GitHub issue: "It shouldn't do that. I don't want to create
        a new issue. I just want to say that this argument feels true"."""
        self.assertEqual(self.out['parsed'], [{'id': 'some-key', 'vote': 'disagree'}, {'id': 'some-key some-page', 'vote': 'agree'}, None],
                         'whether a claim feels true and whether it bears on a page are two votes')
        self.assertEqual(self.out['cast'], [{'b': 'agree', 'a': 'agree'}, {'b': 'agree', 'a': 'disagree'}, {'b': 'agree'}],
                         'the other thumb changes a vote, the same thumb takes it back, and no other vote is touched')
        with open(JS, encoding='utf-8') as fh: src = fh.read()
        use = src[src.index('function wireVotes'):src.index('function showMatches')]
        self.assertIn('ev.preventDefault()', use, 'a click on a thumb leaves the page')

    def test_a_number_from_1_to_10_is_kept_changed_or_taken_back(self):
        self.assertEqual(self.out['rated'], [{'a': 7}, {'a': 9}, {}])

    def test_a_vote_arrives_under_the_same_title_from_the_script_and_from_the_page(self):
        """The issue title is the first thing the GitHub page shows, so it names the thumb clicked and the claim in
        words; the page's links and the script's write it the same way, a long claim cut at a word."""
        import render_site as RS
        self.assertGreater(len(self.titles), 3)
        for t, js in zip(self.titles, self.out['titles']):
            self.assertEqual(js, RS.vote_title(*t), f'the script and the page title {t} differently')
        self.assertTrue(self.out['titles'][1].endswith('…'), 'a long claim was not cut')
        self.assertLessEqual(len(self.out['titles'][1]), 135)

    def test_every_field_the_script_sends_is_one_the_issue_form_has_and_intake_reads(self):
        """A query parameter GitHub has no field for is dropped without a word, and a heading intake does not
        read is thrown away, so the three lists are held to each other: the script's, the issue form's, intake's."""
        import re, intake
        root = os.path.dirname(os.path.dirname(HERE))
        for form, yml_name in (('contribution', 'contribute.yml'), ('vote', 'vote.yml')):
            with open(os.path.join(root, '.github', 'ISSUE_TEMPLATE', yml_name)) as fh: yml = fh.read()
            ids = set(re.findall(r'^\s+id: "?([a-z_]+)"?$', yml, re.M))
            labels = set(re.findall(r'^\s+label: (.+)$', yml, re.M))
            for label, fid in intake.FIELDS[form].items():
                self.assertIn(fid, ids, f'{yml_name} has no field {fid}')
                self.assertIn(label, labels, f'{yml_name} labels {fid} differently from what intake reads')
        sent = set()
        for u in self.out['urls']:
            q = parse_qs(urlsplit(u).query)
            if q['template'] == ['contribute.yml']: sent |= set(q)
        self.assertEqual(sent - {'template', 'labels', 'title'} - set(intake.FIELDS['contribution'].values()), set())
        with open(JS, encoding='utf-8') as fh: src = fh.read()
        for label in intake.FIELDS['contribution']: self.assertIn(f"'{label}'", src, f'Copy as text does not write the heading {label!r}')


OPENER = r"""
var shown = [], scrolled = [];
function form(id, attrs) {
  return {id: id, showPopover: function () { shown.push(id); }, hasAttribute: function (a) { return attrs.indexOf(a) >= 0; },
    getAttribute: function () { return null; }};
}
var forms = {'add-argument-agree': form('add-argument-agree', ['popover', 'data-wired']),
             'add-evidence': form('add-evidence', ['popover']), 'add-old': form('add-old', ['data-wired'])};
global.document = {
  getElementById: function (id) { return forms[id] || null; },
  querySelector: function (sel) { return {scrollIntoView: function () { scrolled.push(sel); }}; }
};
var C = require(process.argv[2]), out = {};
out.wired = C.openForm('add-argument-agree');
out.unwired = C.openForm('add-evidence');
out.notPopover = C.openForm('add-old');
out.missing = C.openForm('add-nothing');
out.empty = C.openForm('');
out.shown = shown; out.scrolled = scrolled;
process.stdout.write(JSON.stringify(out));
"""


class TestALinkToAFormOpensIt(unittest.TestCase):
    """A form that stays whole on a page is a popover behind a one-line button, so a link to its id has nowhere on
    the page to scroll to. The script opens the form instead, with the table the row would join behind it. It
    leaves alone a form it has not wired (which the styles then show in place) and anything that is not a popover."""

    @classmethod
    def setUpClass(cls):
        if not shutil.which('node'): raise unittest.SkipTest('node is not on PATH')
        d = tempfile.mkdtemp(prefix='ise-open-')
        try:
            runner = os.path.join(d, 'run.js')
            with open(runner, 'w', encoding='utf-8') as fh: fh.write(OPENER)
            r = subprocess.run(['node', runner, JS], capture_output=True, text=True, timeout=60)
            if r.returncode: raise AssertionError('node failed: ' + r.stderr)
            cls.out = json.loads(r.stdout)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_a_wired_popover_opens_over_its_table(self):
        self.assertTrue(self.out['wired'])
        self.assertEqual(self.out['shown'], ['add-argument-agree'], 'only the wired popover is opened, and once')
        self.assertEqual(self.out['scrolled'], ['[popovertarget="add-argument-agree"]:not(.x)'],
                         'the page does not move to the link that opens the form, or moves to its close button')

    def test_anything_else_is_left_to_the_browser(self):
        for case in ('unwired', 'notPopover', 'missing', 'empty'):
            self.assertFalse(self.out[case], f'{case}: the script claims a link it cannot serve, so the click goes nowhere')


# A page small enough to hold in a test: elements, attributes, a reader for the markup render_site writes and the
# few selectors contribute.js asks for. With it the script's own code runs on the build's own markup under node.
PAGE = r"""
var fs = require('fs'), job = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
var VOID = {input: 1, br: 1, hr: 1, img: 1}, ENT = {amp: '&', lt: '<', gt: '>', quot: '"', apos: "'"};
var shown = [], scrolled = [], opened = [], asked = [], later = [];
function decode(s) {
  return s.replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, function (m, e) {
    if (e.charAt(0) !== '#') return ENT.hasOwnProperty(e) ? ENT[e] : m;
    return String.fromCharCode(e.charAt(1).toLowerCase() === 'x' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10));
  });
}
function Node(tag, text) { this.tagName = tag; this.text = text; this.attrs = {}; this.order = []; this.childNodes = []; this.parentNode = null; this.handlers = {}; }
var P = Node.prototype;
P.getAttribute = function (k) { return this.attrs.hasOwnProperty(k) ? this.attrs[k] : null; };
P.hasAttribute = function (k) { return this.attrs.hasOwnProperty(k); };
P.setAttribute = function (k, v) { if (!this.attrs.hasOwnProperty(k)) this.order.push(k); this.attrs[k] = String(v); };
P.appendChild = function (n) { return this.insertBefore(n, null); };
P.removeChild = function (n) { this.childNodes.splice(this.childNodes.indexOf(n), 1); n.parentNode = null; return n; };
P.insertBefore = function (n, ref) {
  if (n.parentNode) n.parentNode.childNodes.splice(n.parentNode.childNodes.indexOf(n), 1);
  n.parentNode = this;
  if (ref) this.childNodes.splice(this.childNodes.indexOf(ref), 0, n); else this.childNodes.push(n);
  return n;
};
P.cloneNode = function () {
  var c = new Node(this.tagName, this.text), self = this;
  this.order.forEach(function (k) { c.setAttribute(k, self.attrs[k]); });
  this.childNodes.forEach(function (n) { c.appendChild(n.cloneNode(true)); });
  return c;
};
P.walk = function (fn) { this.childNodes.forEach(function (n) { if (n.tagName) { fn(n); n.walk(fn); } }); };
function simple(sel) {
  var m = /^([a-z][a-z0-9]*|)((?:\.[\w-]+|\[[^\]]+\]|:not\(\.[\w-]+\))*)$/.exec(sel.trim());
  if (!m) throw new Error('a selector this page cannot read: ' + sel);
  return {tag: m[1], rest: m[2].match(/\.[\w-]+|\[[^\]]+\]|:not\(\.[\w-]+\)/g) || []};
}
P.matches = function (list) {
  var self = this, cls = (this.attrs['class'] || '').split(' ');
  if (list === ':popover-open') return !!this.open;
  return list.split(',').some(function (sel) {
    var s = simple(sel);
    return (!s.tag || s.tag === self.tagName) && s.rest.every(function (r) {
      if (r.charAt(0) === '.') return cls.indexOf(r.slice(1)) >= 0;
      if (r.charAt(0) === ':') return cls.indexOf(r.slice(6, -1)) < 0;
      var a = /^\[([\w-]+)(?:([\^$*]?=)"?([^"\]]*)"?)?\]$/.exec(r), v = self.getAttribute(a[1]);
      if (v === null) return false;
      return !a[2] || (a[2] === '=' ? v === a[3] : a[2] === '^=' ? v.indexOf(a[3]) === 0 : a[2] === '*=' ? v.indexOf(a[3]) >= 0 : v.slice(-a[3].length) === a[3]);
    });
  });
};
P.querySelectorAll = function (sel) { var out = []; this.walk(function (n) { if (n.matches(sel)) out.push(n); }); return out; };
P.querySelector = function (sel) { return this.querySelectorAll(sel)[0] || null; };
P.closest = function (sel) { for (var n = this; n && n.tagName; n = n.parentNode) if (n.matches(sel)) return n; return null; };
P.addEventListener = function (type, fn) { (this.handlers[type] = this.handlers[type] || []).push(fn); };
/* an event runs the element's own attribute (onchange) and listeners, then those of everything above it */
P.fire = function (type, ev) {
  ev = ev || {}; ev.target = this; ev.prevented = false; ev.preventDefault = function () { ev.prevented = true; };
  if (this.attrs.hasOwnProperty('on' + type)) new Function(this.attrs['on' + type]).call(this);
  for (var n = this; n; n = n.parentNode) (n.handlers[type] || []).forEach(function (fn) { fn.call(n, ev); });
  return ev;
};
P.showPopover = function () { if (this.open) throw new Error('open already'); this.open = true; shown.push(this.id); this.fire('toggle', {newState: 'open'}); };
P.hidePopover = function () { this.open = false; };
P.scrollIntoView = function () { scrolled.push(this.id); };
P.focus = function () {};
function prop(name, get, set) { Object.defineProperty(P, name, {get: get || undefined, set: set || undefined}); }
prop('nodeType', function () { return this.tagName ? 1 : 3; });
prop('nodeValue', function () { return this.text; });
prop('className', function () { return this.attrs['class'] || ''; });
prop('id', function () { return this.attrs.id || ''; }, function (v) { this.setAttribute('id', v); });
prop('name', function () { return this.attrs.name || ''; });
prop('form', function () { return this.closest('form'); });
prop('firstChild', function () { return this.childNodes[0] || null; });
prop('nextSibling', function () { var s = this.parentNode.childNodes; return s[s.indexOf(this) + 1] || null; });
prop('nextElementSibling', function () { for (var n = this.nextSibling; n; n = n.nextSibling) if (n.tagName) return n; return null; });
prop('textContent', function () { return this.tagName ? this.childNodes.map(function (n) { return n.textContent; }).join('') : this.text; },
  function (v) { this.childNodes = []; if (v) this.appendChild(new Node(null, String(v))); });
/* what a field holds: a hidden field in its attribute, a typed one apart from it, a list by the option chosen */
prop('value', function () {
  if (this.tagName !== 'select') return this.typed !== undefined ? this.typed : (this.tagName === 'textarea' ? this.textContent : this.attrs.value || '');
  var o = this.querySelectorAll('option'), i = this.chosen;
  if (i === undefined) i = Math.max(0, o.findIndex(function (x) { return x.hasAttribute('selected'); }));
  return o[i] ? o[i].attrs.value : '';
}, function (v) {
  if (this.tagName === 'select') this.chosen = this.querySelectorAll('option').findIndex(function (x) { return x.attrs.value === v; });
  else if (this.attrs.type === 'hidden') this.setAttribute('value', v);
  else this.typed = String(v);
});
prop('innerHTML', null, function (markup) {
  var at = this, m, a, re = /<(\/?)([a-zA-Z][\w-]*)([^>]*)>|([^<]+)/g, attr = /([^\s=]+)(?:=(?:"([^"]*)"|'([^']*)'|(\S+)))?/g;
  this.childNodes = [];
  while ((m = re.exec(markup))) {
    if (m[4] !== undefined) { at.appendChild(new Node(null, decode(m[4]))); continue; }
    if (m[1]) { at = at.parentNode; continue; }
    var n = new Node(m[2].toLowerCase());
    while ((a = attr.exec(m[3]))) n.setAttribute(a[1], decode(a[2] !== undefined ? a[2] : a[3] !== undefined ? a[3] : a[4] || ''));
    at.appendChild(n);
    if (!VOID[n.tagName]) at = n;
  }
  if (at !== this) throw new Error('markup that does not close what it opens');
});
/* an element as markup, with what was typed or chosen in each field beside its attributes */
function html(n) {
  if (!n.tagName) return n.text.replace(/&/g, '&amp;').replace(/</g, '&lt;');
  var held = n.attrs.hasOwnProperty('name') && n.attrs.type !== 'hidden' ? ' {' + n.value + '}' : '';
  return '<' + n.tagName + n.order.map(function (k) { return ' ' + k + '="' + n.attrs[k].replace(/&/g, '&amp;').replace(/"/g, '&quot;') + '"'; }).join('') + held + '>' +
    (VOID[n.tagName] ? '' : n.childNodes.map(html).join('') + '</' + n.tagName + '>');
}
var body = new Node('body');
global.document = {
  currentScript: {getAttribute: function (name) { return name === 'src' ? job.script : null; }}, readyState: 'complete',
  createElement: function (t) { return new Node(t); }, createTextNode: function (t) { return new Node(null, t); },
  getElementById: function (id) { return body.querySelector('[id="' + id + '"]'); },
  querySelector: function (s) { return body.querySelector(s); }, querySelectorAll: function (s) { return body.querySelectorAll(s); },
  addEventListener: function (type, fn) { body.addEventListener(type, fn); }
};
global.XMLHttpRequest = function () { var x = this; x.open = function (m, url) { x.url = url; }; x.send = function () { asked.push(x); }; };
/* the window has no document of its own, so the script wires nothing until the test has put a page together */
global.window = {open: function (url) { opened.push(url); }, location: {hash: ''}, handlers: {},
  addEventListener: function (type, fn) { global.window.handlers[type] = fn; }, setTimeout: function (fn) { later.push(fn); }};
/* the script afresh on an empty page: nothing fetched, nothing built, nobody listening */
function load() {
  body.childNodes = []; body.innerHTML = job.foot || ''; body.handlers = {}; asked.length = 0; later.length = 0; shown.length = 0; scrolled.length = 0;
  delete require.cache[require.resolve(process.argv[2])];
  return require(process.argv[2]);
}
function put(markup) { var host = new Node('div'); body.appendChild(host); host.innerHTML = markup; return host.firstChild; }
function arrive(x, status, text) { x.status = status; x.responseText = text; x.onload(); }
"""

BUILDER = PAGE + r"""
var out = {cases: []}, C = load();
var TYPED = {text: 'Rainfall in the Cascades peaks in November & nobody disputes it.', source: 'GAO, "Stock trading", 2024', units: 'dollars per year',
  magnitude: '20000', mag_low: '5000', mag_high: '60000', who: 'Officials need rules they can follow', url: 'https://example.org/s?a=1&b=2', date: '2026-12-01'};

/* the form the script builds for a link, beside the form the page used to carry for it, each then filled in and sent */
C.useForms(job.forms);
job.cases.forEach(function (c, at) {
  var link = put(c.link), built = C.formFor(link), ref = new Node('div'), fields = {};
  var r = {id: link.id, after: link.nextElementSibling === built, again: C.formFor(link) === built};
  ref.innerHTML = c.whole;
  ref.firstChild.id = link.id + '-form';
  C.wire(ref);
  r.built = html(built); r.whole = html(ref.firstChild);
  [built, ref.firstChild].forEach(function (form) {
    form.querySelectorAll('[name]').forEach(function (n) {
      if (n.attrs.type === 'hidden') { if (n.name === 'title') fields.title = n.value; return; }
      if (n.tagName === 'select') { n.value = n.querySelectorAll('option')[n.name === 'side' ? at % 2 : 1].attrs.value; n.fire('change'); }
      else n.value = n.name === 'category' ? 'A.1' : TYPED[n.name];
      fields[n.name] = n.value;
    });
  });
  r.side = built.getAttribute('data-side'); r.fields = fields;
  built.fire('submit'); r.url = opened.pop();
  ref.firstChild.fire('submit'); r.wholeUrl = opened.pop();
  r.direct = C.issueUrl(job.repo, c.section, r.side, c.page, fields);
  out.cases.push(r);
});

/* a click before the forms have arrived, a link to the form meanwhile, their arrival, and the clicks after it */
C = load();
var link = put(job.cases[0].link), other = put(job.cases[job.other].link), flow = out.flow = {};
C.wire();
flow.early = link.fire('click').prevented;
flow.waits = C.openForm(link.id);
flow.asked = asked.map(function (x) { return x.url; });
later.forEach(function (fn) { fn(); });
flow.askedOnce = asked.length;
arrive(asked[0], 200, job.forms);
flow.shown = shown.slice(); flow.scrolled = scrolled.slice();
var form = link.nextElementSibling;
flow.index = form.getAttribute('data-index');
form.querySelector('[name=text]').value = 'kept';
link.fire('pointerdown'); flow.second = link.fire('click').prevented; flow.shut = !form.open;
link.fire('pointerdown'); flow.third = link.fire('click').prevented; flow.reopened = !!form.open;
flow.kept = form.querySelector('[name=text]').value; flow.forms = body.querySelectorAll('form.add').length;
flow.held = other.fire('click', {ctrlKey: true}).prevented; flow.heldBuilt = !!other.nextElementSibling;
global.window.location.hash = '#' + other.id; global.window.handlers.hashchange();
flow.byHash = !!(other.nextElementSibling && other.nextElementSibling.open);
flow.unknown = C.openForm('add-nothing');

/* the forms never arrive, refused by the server or lost on the way: every click is left to the link's own address */
['refused', 'lost'].forEach(function (how) {
  C = load();
  var a = put(job.cases[0].link), r = out[how] = {};
  C.wire();
  later.forEach(function (fn) { fn(); });
  if (how === 'refused') arrive(asked[0], 404, 'Not found');
  r.asked = asked.length; r.click = a.fire('click').prevented; r.open = C.openForm(a.id); r.forms = body.querySelectorAll('form.add').length;
});
process.stdout.write(JSON.stringify(out));
"""


class TestAFormIsBuiltWhenItsLinkIsUsed(unittest.TestCase):
    """A page carries a link under each table, and the forms are written once, to data/forms.html. The script
    builds a link's form from that file the first time the link is used. Run here on the build's own markup: for
    every table a page or a topic can take an entry in, each side of a reason, the first entry and the wording a
    work's page gives its forms, the form the script builds is the form the page used to carry, and it sends
    what that form sent. Until the forms have arrived, and if they never do, a click is left to the link's own
    address, which is GitHub's form for the same table, so no click does nothing."""

    PAGE_KEY = 'some-belief'
    WORDED = [('prediction', True, {'label': 'Add a prediction the work made', 'hint': 'What the work said would happen, as one sentence',
                                    'source': 'By when, and how it turned out (optional)', 'sides': ('borne out so far', 'not borne out')}),
              ('interest', False, {'label': 'Add who gains or pays', 'sides': ('gains if the audience believes it', 'pays if the audience believes it')}),
              ('obstacle', False, {'hint': 'It\'s "quoted" & <tagged>, in the reader\'s own words', 'sides': ('for A & B', "for 'them'")}),
              ('criterion', True, {'label': 'Add a criterion for a great work'})]

    @classmethod
    def setUpClass(cls):
        if not shutil.which('node'): raise unittest.SkipTest('node is not on PATH')
        import render_site as RS
        cls.RS = RS
        made = [(s, side, first, None) for s in RS.FORMS if s != 'belief'
                for side in (('agree', 'disagree') if s == 'argument' else ('agree',)) for first in (False, True)]
        made += [(s, 'agree', first, o) for s, first, o in cls.WORDED]
        cls.cases = []
        for s, side, first, o in made:
            fid, label, whole = RS._form('../', s, side, cls.PAGE_KEY, first=first, override=o)
            cls.cases.append({'section': s, 'side': side, 'page': cls.PAGE_KEY, 'label': label, 'whole': whole, 'worded': bool(o),
                              'link': RS.add_form('../', s, side, cls.PAGE_KEY, first=first, override=o)})
        other = next(i for i, c in enumerate(cls.cases) if c['side'] == 'disagree')
        cls.out = run_node({'script': '../contribute.js', 'foot': RS.github_forms(cls.PAGE_KEY), 'forms': RS.forms_fragment(), 'repo': REPO, 'cases': cls.cases, 'other': other}, BUILDER)

    def test_every_built_form_is_the_form_the_page_used_to_carry(self):
        self.assertGreater(len(self.cases), 2 * (len(self.RS.FORMS) - 1))
        self.assertEqual(len(self.out['cases']), len(self.cases))
        for c, r in zip(self.cases, self.out['cases']):
            what = f'{c["section"]} {c["side"]} "{c["label"]}"'
            self.assertTrue(c['link'].startswith(f'<button class="addlink" form="{self.RS.ADD_FORM[c["side"]]}" id="'), f'{what}: the page would carry the form and not a link')
            self.assertEqual(r['built'], r['whole'], f'{what}: the form built for the link is not the form the page carried')
            self.assertIn(f'<label for="{r["id"]}-text">{html.escape(c["label"], quote=False)}</label>', r['built'], f"{what}: the form is not headed by its link's words")
            self.assertIn('data-index="../data/claims_index.json"', r['built'], f'{what}: the duplicate check would look for the claims in the wrong place')
            self.assertIn(f'data-page="{self.PAGE_KEY}"', r['built']); self.assertIn(f'<input type="hidden" name="page" value="{self.PAGE_KEY}">', r['built'])
            self.assertIn(f'id="{r["id"]}-form"', r['built'], f'{what}: the form took the id of the link that opens it')
            self.assertTrue(r['after'], f'{what}: the form is not put right after its link')
            self.assertTrue(r['again'], f'{what}: a second use of the link built a second form')
        worded = [r for c, r in zip(self.cases, self.out['cases']) if c['worded']]
        self.assertIn('placeholder="What the work said would happen, as one sentence"', worded[0]['built'])
        self.assertIn('aria-label="By when, and how it turned out (optional)"', worded[0]['built'])
        self.assertIn('>borne out so far</option>', worded[0]['built']); self.assertIn('>not borne out</option>', worded[0]['built'])
        self.assertIn('placeholder="It\'s &quot;quoted&quot; &amp; <tagged>, in the reader\'s own words"', worded[2]['built'], 'wording with a quote or an ampersand in it does not survive the link')

    def test_a_built_form_opens_the_address_the_page_form_opened(self):
        """Character for character: what the form sends is what the script's own issueUrl gives for the same fields,
        and what the form the page used to carry sent. The page, the table and the side are the link's."""
        sides = set()
        for c, r in zip(self.cases, self.out['cases']):
            what = f'{c["section"]} {c["side"]} "{c["label"]}"'
            self.assertTrue(r['url'], f'{what}: submitting opened nothing')
            self.assertEqual(r['url'], r['wholeUrl'], f'{what}: the built form and the form the page carried open different addresses')
            self.assertEqual(r['url'], r['direct'], f'{what}: the form does not open what issueUrl gives for its fields')
            u = urlsplit(r['url']); q = parse_qs(u.query)
            self.assertEqual(u.scheme + '://' + u.netloc + u.path, REPO + '/issues/new')
            title = self.RS.TITLES[c['section']]
            if isinstance(title, dict): title = title[c['side']]
            text = r['fields']['text']
            self.assertEqual(q['title'], [f'{title}: {text[:60]}'], f'{what}: the issue arrives under the wrong title')
            self.assertEqual((q['template'], q['labels'], q['page'], q['section'], q['text']),
                             (['contribute.yml'], ['contribution'], [self.PAGE_KEY], [c['section']], [text]), what)
            self.assertEqual(q['side'], [r['side']], what)
            for name, typed in r['fields'].items():
                if name not in ('title', 'side'): self.assertEqual(q[name], [typed], f'{what}: {name} did not reach the issue')
            # with scripts off the link goes, as a button of its small form, to the same issue form for the same page and table
            foot = re.search(r'<form id="%s"[^>]*>(.*?)</form>' % self.RS.ADD_FORM[c['side']], self.RS.github_forms(self.PAGE_KEY)).group(1)
            link = {n: [html.unescape(v)] for n, v in re.findall(r'\bname="(\w+)" value="([^"]*)"', foot + c['link'])}
            self.assertEqual(link, {'template': q['template'], 'page': q['page'], 'section': q['section'], 'side': [c['side']]}, what)
            sides.add((c['side'], r['side']))
        self.assertIn(('agree', 'disagree'), sides, 'no form had its side switched before it was sent, so the switch was not checked')
        self.assertIn(('disagree', 'disagree'), sides, 'no reason to disagree was sent')

    def test_until_the_forms_arrive_a_click_is_left_to_the_links_own_address(self):
        flow = self.out['flow']
        self.assertFalse(flow['early'], 'a click before the forms arrived was stopped, so it did nothing')
        self.assertFalse(flow['waits'], 'the script claimed a link to a form it could not yet build')
        self.assertEqual(flow['asked'], ['../data/forms.html'], 'the forms are not fetched from the site root, found from the script\'s own address')
        self.assertEqual(flow['askedOnce'], 1, 'the forms were fetched twice')

    def test_a_link_to_a_form_opens_it_when_the_forms_arrive(self):
        flow = self.out['flow']
        self.assertEqual(flow['shown'], ['add-argument-agree-form'], 'the form asked for while the forms were on their way did not open when they came')
        self.assertIn('add-argument-agree', flow['scrolled'], 'the page did not move to the link whose form was asked for')
        self.assertEqual(flow['index'], '../data/claims_index.json')
        self.assertTrue(flow['byHash'], 'a link to #add-... did not open the form once the forms were in')
        self.assertFalse(flow['unknown'], 'the script claims a link to a form that is not on the page')

    def test_a_second_click_closes_the_form_and_a_third_brings_back_what_was_typed(self):
        flow = self.out['flow']
        self.assertTrue(flow['second']); self.assertTrue(flow['shut'], 'a click on the link of an open form left it open, where a button closes it')
        self.assertTrue(flow['third']); self.assertTrue(flow['reopened'], 'the link did not open its form again')
        self.assertEqual(flow['kept'], 'kept', 'what was typed was lost when the form was opened again')
        self.assertEqual(flow['forms'], 1, 'a second form was built for the same link')

    def test_a_click_with_a_key_held_is_left_to_the_browser(self):
        self.assertFalse(self.out['flow']['held'], 'a click that asked for a new tab was stopped')
        self.assertFalse(self.out['flow']['heldBuilt'])

    def test_if_the_forms_never_arrive_every_click_still_goes_somewhere(self):
        for how in ('refused', 'lost'):
            r = self.out[how]
            self.assertEqual(r['asked'], 1, how)
            self.assertFalse(r['click'], f'{how}: with no forms to build from, a click was stopped and did nothing')
            self.assertFalse(r['open'], f'{how}: the script claimed a link it could not serve'); self.assertEqual(r['forms'], 0, how)


POSTER = PAGE + r"""
var out = {}, C = load();
var about = put(job.about), link = put(job.link), bare = put(job.bare), own = put(job.own);
C.wire();
later.forEach(function (fn) { fn(); });
out.asked = asked.map(function (x) { return x.url; });
out.early = link.fire('click').prevented;
arrive(asked[0], 200, job.forms);
out.held = link.fire('click', {ctrlKey: true}).prevented;
link.fire('pointerdown'); out.click = link.fire('click').prevented;
var form = link.nextElementSibling;
out.open = !!(form && form.open); out.built = html(form);
form.querySelector('[name=text]').value = job.text;
form.fire('submit'); out.url = opened.pop();
link.fire('pointerdown'); link.fire('click'); out.shut = !form.open;
link.fire('pointerdown'); link.fire('click'); out.kept = form.open && form.querySelector('[name=text]').value; out.forms = body.querySelectorAll('form.add').length;
out.bare = bare.fire('click').prevented;
own.fire('pointerdown'); out.own = own.fire('click').prevented;
var mine = own.nextElementSibling;
out.ownBuilt = html(mine);
mine.querySelector('[name=text]').value = job.text;
mine.fire('submit'); out.ownUrl = opened.pop();
process.stdout.write(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class TestAnAnswerToOneArgumentIsTypedOnThePage(unittest.TestCase):
    """A link that posts one kind of answer (the respond page's, and the questions at the foot of a claim page) went
    straight to GitHub, where a reader with no account met a sign-in page before anywhere to type and nothing compared
    the words with the claims the site has. It opens the table's own form on the page instead, naming what is being
    answered, and the form sends the kind of post and the argument with everything else."""

    TEXT = 'Miracle on 34th Street opened in June 1947.'

    @classmethod
    def setUpClass(cls):
        import render_site as RS, vocab as V
        cls.RS, cls.kind = RS, V.BY_ID['truth.premise-false']
        post = RS.vocab_post(cls.kind)
        # what the respond page's own script makes of the link: the page and the argument added to its address
        link = post.replace('tag=truth.premise-false', 'tag=truth.premise-false&amp;page=a-page&amp;row=a-row')
        own = RS.github_link([('template', 'contribute.yml'), ('page', 'a-claim'), ('section', 'argument'), ('side', 'disagree'),
                              ('tag', 'truth.premise-false')], cls.kind['label'])
        cls.about = 'The argument: \u201cA summer release.\u201d, listed on \u201cDie Hard.\u201d.'
        cls.out = run_node({'script': 'contribute.js', 'forms': RS.forms_fragment(), 'about': f'<p id="row">{cls.about}</p>', 'link': link, 'bare': post,
                            'own': own, 'text': cls.TEXT}, POSTER)

    def test_until_the_forms_arrive_the_link_goes_where_its_address_says(self):
        self.assertEqual(self.out['asked'], ['data/forms.html'], 'a page with a post link and no Add link never fetched the forms')
        self.assertFalse(self.out['early'], 'a click before the forms arrived was stopped, so it did nothing')

    def test_a_click_opens_a_form_that_names_the_kind_of_answer_and_what_it_answers(self):
        o = self.out
        self.assertTrue(o['click']); self.assertTrue(o['open'], 'the link did not open a form on the page')
        self.assertIn(f'>{self.kind["label"]}</label>', o['built'], 'the form is not headed by the kind of answer')
        self.assertIn(html.escape(self.about, quote=False), o['built'], 'the form does not say which argument is being answered')
        self.assertIn('name="tag" value="truth.premise-false"', o['built']); self.assertIn('name="row" value="a-row"', o['built'])
        self.assertIn('data-page="a-page"', o['built']); self.assertIn('data-index="data/claims_index.json"', o['built'])
        self.assertIn('Copy as text', o['built'], 'a reader with no GitHub account has no way to take the post with them')

    def test_the_form_sends_the_kind_of_post_and_the_argument_it_answers(self):
        q = parse_qs(urlsplit(self.out['url']).query)
        self.assertEqual({k: q[k] for k in ('template', 'labels', 'page', 'section', 'side', 'tag', 'row', 'text')},
                         {'template': ['contribute.yml'], 'labels': ['contribution'], 'page': ['a-page'], 'section': ['argument'], 'side': ['disagree'],
                          'tag': ['truth.premise-false'], 'row': ['a-row'], 'text': [self.TEXT]})
        self.assertEqual(q['title'], [f'{self.kind["label"]}: {self.TEXT}'])

    def test_a_second_click_closes_it_and_a_third_brings_back_what_was_typed(self):
        self.assertTrue(self.out['shut']); self.assertEqual(self.out['kept'], self.TEXT); self.assertEqual(self.out['forms'], 1)

    def test_a_click_with_a_key_held_and_a_link_that_names_no_page_are_left_to_the_browser(self):
        self.assertFalse(self.out['held'], 'a click that asked for a new tab was stopped')
        self.assertFalse(self.out['bare'], 'a post link that names no page has nothing to fill a form in with, and was stopped')

    def test_a_question_at_the_foot_of_a_claim_page_opens_its_form_too(self):
        self.assertTrue(self.out['own'])
        self.assertIn('name="tag" value="truth.premise-false"', self.out['ownBuilt']); self.assertNotIn('name="row"', self.out['ownBuilt'])
        self.assertNotIn('class="fine about"', self.out['ownBuilt'])
        q = parse_qs(urlsplit(self.out['ownUrl']).query)
        self.assertEqual((q['page'], q['tag'], q['side'], q['text']), (['a-claim'], ['truth.premise-false'], ['disagree'], [self.TEXT]))
        self.assertNotIn('row', q)
        self.assertEqual(q['title'], [f'{self.kind["label"]}: {self.TEXT}'])


LISTED = PAGE + r"""
var out = {steps: []}, C = load();
global.setTimeout = function (fn) { fn(); return 1; };
C.useForms(job.forms);
put(job.page);
function type(form, name, words) { var n = form.querySelector('[name=' + name + ']'); n.value = words; n.fire('input'); }
job.steps.forEach(function (s) {
  var host = new Node('div'), form;
  body.querySelector(s.at).appendChild(host); host.innerHTML = s.link; global.window.location.href = '';
  if (host.querySelector('form.add')) { C.wire(host); form = host.querySelector('form.add'); } else form = C.formFor(host.firstChild);
  s.typed.forEach(function (t) { type(form, t[0], t[1]); });
  if (asked.length && !asked[0].done) { asked[0].done = true; arrive(asked[0], 200, JSON.stringify({claims: job.claims})); s.typed.forEach(function (t) { type(form, t[0], t[1]); }); }
  var r = {button: form.querySelector('button[type=submit]').textContent, says: form.querySelector('.dup').textContent, before: opened.length};
  form.fire('submit'); r.went = global.window.location.href; r.url = opened.length > r.before ? opened.pop() : null;
  if (s.typed.length > 1) { type(form, s.typed[1][0], ''); r.cleared = form.querySelector('button[type=submit]').textContent; }
  out.steps.push(r);
});
process.stdout.write(JSON.stringify(out));
"""


class TestWhatThePageHasAlready(unittest.TestCase):
    """The page stops a post in one case: the words are a claim's own and the page lists that claim. Its button then opens the
    claim's page, or sends the form where something new is typed beside the claim. Two readers (December 2026) found it
    stopping three posts intake files: a reason with one word turned round ("reaches" for "misses"), a claim the page only
    names, and a newer reading of a claim it lists."""

    HELD, AWAY = 'Summer street temperature is a fair yardstick for tree planting.', 'Trees cool the streets beneath them.'
    PLACED = 'Every street in the city must be shaded.'
    NAMED = {'beneath': 'A reason beneath this one is no entry of the page.', 'used': 'A page that uses this claim is no entry of it.', 'related': 'A belief under the same topic is no entry here.'}
    HERE, ELSEWHERE, OPENS = 'This is already here: open it and vote', 'Already on the site; add it here as well', '../p/held.html'

    @classmethod
    def setUpClass(cls):
        if not shutil.which('node'): raise unittest.SkipTest('node is not on PATH')
        import render_site as RS
        import intake
        cls.words_only = list(intake.CELLS_ONLY)
        entry = lambda key, text, more='': f'<table class="scored"><tbody><tr><td class="rk">1</td><td class="t"><a href="{key}.html">{text}</a>{more}</td></tr></tbody></table>'
        page = ('<main><section id="criteria"><h2>Objective Criteria</h2>' + entry('held', cls.HELD, f'<div class="src">Bears on: <a href="beneath.html">{cls.NAMED["beneath"]}</a></div>') + '</section>'
                '<section id="used"><h2>Where This Page Is Used</h2>' + entry('used', cls.NAMED['used']) + '</section>'
                f'<section id="numbers"><ol class="sibs"><li><a href="related.html">{cls.NAMED["related"]}</a></li></ol></section></main>'
                f'<div class="topic"><h2>Continuum 3</h2><table><tbody><tr><td><a href="../p/placed.html">{cls.PLACED}</a></td></tr></tbody></table></div>')
        cls.steps = {}
        def step(name, section, *typed, at='section', side='agree'):
            cls.steps[name] = {'link': RS.add_form('../', section, side, None if section == 'belief' else 'home'), 'at': at, 'typed': [list(t) for t in typed]}
        step('listed', 'criterion', ('text', cls.HELD)); step('a newer reading', 'criterion', ('text', cls.HELD), ('reading', '31 C, City survey, 2026'))
        step('in other capitals', 'argument', ('text', ' summer street  TEMPERATURE is a fair yardstick for tree planting'))
        step('elsewhere', 'criterion', ('text', cls.AWAY))
        for key, text in cls.NAMED.items(): step(key, 'upstream', ('text', text))
        step('turned round', 'argument', ('text', cls.HELD.replace('fair', 'poor')), side='disagree'); step('denied', 'argument', ('text', cls.HELD.replace('is a', 'is not a')), side='disagree')
        step('reworded', 'criterion', ('text', cls.HELD.replace('Summer', 'The summer')))
        for section in ('similar', 'media', *cls.words_only): step(section, section, ('text', cls.HELD))
        step('on a topic', 'rung', ('text', cls.PLACED), ('category', 'A.1'), at='.topic')
        step('proposed', 'belief', ('text', cls.AWAY)); step('proposed under a topic', 'belief', ('text', cls.AWAY), ('topic', 'Trees')); step('a new belief', 'belief', ('text', 'Rainfall in the Cascades peaks in November.'), ('topic', 'Rain'))
        claims = [{'key': k, 'kind': 'claim', 'text': t, 'page': f'p/{k}.html'} for k, t in {'held': cls.HELD, 'away': cls.AWAY, 'placed': cls.PLACED, **cls.NAMED}.items()]
        got = run_node({'script': '../contribute.js', 'foot': RS.github_forms('home'), 'forms': RS.forms_fragment(), 'page': page, 'claims': claims, 'steps': list(cls.steps.values())}, LISTED)['steps']
        cls.out = dict(zip(cls.steps, got))

    def sent(self, name, **fields):
        """The form of that step opened GitHub's, with these fields filled in."""
        r = self.out[name]; self.assertEqual(r['went'], '', name); self.assertTrue(r['url'], f'{name}: nothing was sent')
        q = parse_qs(urlsplit(r['url']).query); self.assertEqual({k: q.get(k) for k in fields}, {k: [v] for k, v in fields.items()}, name)
        return r

    def test_the_words_of_a_claim_the_page_lists_open_its_page(self):
        for name in ('listed', 'in other capitals'):
            r = self.out[name]; self.assertEqual((r['button'], r['went'], r['url']), (self.HERE, self.OPENS, None), name); self.assertTrue(r['says'].startswith('Already on the site: '), name)

    def test_with_something_new_beside_them_the_form_is_sent(self):
        r = self.sent('a newer reading', page='home', section='criterion', text=self.HELD, reading='31 C, City survey, 2026')
        self.assertEqual(r['button'], 'Already here: send what is new about it')
        self.assertEqual(r['cleared'], self.HERE, 'the button still offers to send what was taken out again')

    def test_a_claim_the_page_does_not_list_can_be_added_to_it(self):
        """23 pages the Die Hard page only names could not be added to it as a broader belief: its form opened their pages instead."""
        for name in ('elsewhere', *self.NAMED): self.assertEqual(self.sent(name, page='home')['button'], self.ELSEWHERE, name)

    def test_a_claim_turned_round_or_reworded_is_sent_as_typed_with_the_near_one_shown(self):
        """One word put for another is the commonest shape of a reason to disagree, and only intake can tell it from a repeat."""
        for name in ('turned round', 'denied', 'reworded'):
            r = self.sent(name, text=self.steps[name]['typed'][0][1]); self.assertEqual(r['button'], 'Add it', name)
            self.assertTrue(r['says'].startswith('Is it one of these? ' + self.HELD), f'{name}: the claim it reads like is not shown')

    def test_a_topics_part_always_takes_a_belief(self):
        """A topic shows what the beliefs beneath it hold in the same cells as what is filed there, so only intake knows what it lists."""
        self.assertEqual(self.sent('on a topic', section='rung', text=self.PLACED, category='A.1')['button'], self.ELSEWHERE)

    def test_a_belief_the_site_has_is_opened_and_not_proposed_again(self):
        for name in ('proposed', 'proposed under a topic'):
            r = self.out[name]; self.assertEqual((r['button'], r['went'], r['url']), (self.HERE, '../p/away.html', None), name)
        self.assertEqual(self.sent('a new belief', template='belief.yml', topic='Rain')['says'], '')

    def test_a_part_whose_entries_are_only_words_takes_a_sentence_a_claim_has(self):
        self.assertGreaterEqual(len(self.words_only), 5)
        for section in ('similar', 'media', *self.words_only):
            with self.subTest(section=section):
                r = self.sent(section, section=section); self.assertEqual(r['button'], 'Add it'); self.assertTrue(r['says'].startswith('Is it one of these?'), r['says'])


FINDER = PAGE + r"""
var C = load(), out = {};
job.pages.forEach(function (p) { body.childNodes = []; put(p.main); out[p.key] = p.named.filter(C.listedHere); });
process.stdout.write(JSON.stringify(out));
"""


class TestWhatAPageListsIsFoundOnIt(unittest.TestCase):
    """What a page lists is read off the page itself, so every kind of page has to show an entry where the script looks. On a
    site with an entry in every part of every kind of page, the script finds each claim a page lists and no other, but for
    what a page shows from the pages it rests on: the findings under its reasons, and the interests a work's beliefs name."""

    def test_every_entry_is_found_and_nothing_a_page_only_names(self):
        if not shutil.which('node'): raise unittest.SkipTest('node is not on PATH')
        import contextlib, io
        import render_site as RS, test_filled, ise_tables as IT
        src, out = tempfile.mkdtemp(), tempfile.mkdtemp()
        try:
            pages, edges, topics, groups = test_filled.everything(); IT.write_csv(pages, edges, src, topics=topics, groups=groups)
            with contextlib.redirect_stdout(io.StringIO()): RS.build(src, out)
            job, links = [], {}
            for p in pages:
                with open(os.path.join(out, 'p', p['key'] + '.html'), encoding='utf-8') as fh: main = re.search(r'<main\b.*?</main>', fh.read(), re.S).group(0)
                links[p['key']] = sorted(set(re.findall(r'href="([\w-]+)\.html"', main)))
                job.append({'key': p['key'], 'named': links[p['key']], 'main': main})
            found = run_node({'script': '../contribute.js', 'pages': job}, FINDER)
        finally:
            shutil.rmtree(src, ignore_errors=True); shutil.rmtree(out, ignore_errors=True)
        at = lambda key, *sections: {e['claim'] for e in edges if e['page'] == key and e.get('claim') and (not sections or e['section'] in sections)}
        entries = only_named = 0
        for p in pages:
            filed, got = at(p['key']), set(found[p['key']])
            shown = set().union(*(at(r, 'evidence') for r in at(p['key'], 'argument')), at(p.get('y'), 'interest') if p['kind'] == 'media' else set())
            self.assertEqual(filed - got, set(), f'{p["key"]}: an entry the script does not find'); self.assertEqual(got - filed - shown, set(), f'{p["key"]}: a page it names is taken for an entry')
            entries += len(filed); only_named += len(set(links[p['key']]) - got)
        self.assertGreater(entries, 40); self.assertGreater(only_named, 40, 'no page names one it does not list, so nothing was told apart')


class TestTheIssueFormsLoad(unittest.TestCase):

    # what YAML 1.1, which GitHub reads issue forms with, takes for a boolean or for nothing rather than a word
    NOT_WORDS = {'y', 'n', 'yes', 'no', 'on', 'off', 'true', 'false', 'null', '~'}
    BOOLEAN_KEYS = {'required', 'multiple', 'blank_issues_enabled'}

    def test_no_issue_form_has_a_bare_word_yaml_reads_as_a_boolean(self):
        """An id, a label or an option YAML reads as true, false or null makes the whole form invalid, and GitHub
        then opens a blank issue in its place without saying why. A bare `id: on` on the vote form did that to
        every vote link on the site until it was quoted."""
        import re, glob
        root = os.path.dirname(os.path.dirname(HERE))
        forms = sorted(glob.glob(os.path.join(root, '.github', 'ISSUE_TEMPLATE', '*.yml')))
        self.assertGreaterEqual(len(forms), 4)
        checked = 0
        for path in forms:
            with open(path, encoding='utf-8') as fh: lines = fh.read().splitlines()
            for i, line in enumerate(lines, 1):
                m = re.match(r'^\s*(?:-\s+)?(?:([A-Za-z_]+):\s*)?(\S.*?)\s*$', line)
                if not m or line.lstrip().startswith('#') or m.group(1) in self.BOOLEAN_KEYS: continue
                if m.group(1) is None and not line.lstrip().startswith('-'): continue
                value = m.group(2).split(' #')[0].strip()
                self.assertNotIn(value.lower(), self.NOT_WORDS,
                                 f'{os.path.basename(path)} line {i}: {value!r} is read as a boolean or null; quote it')
                checked += 1
        self.assertGreater(checked, 50, 'the forms were not read')


    def test_the_form_says_how_many_of_its_parts_are_a_topics(self):
        import intake
        with open(os.path.join(os.path.dirname(os.path.dirname(HERE)), '.github', 'ISSUE_TEMPLATE', 'contribute.yml'), encoding='utf-8') as fh: form = fh.read()
        box = form[form.index('id: section'):form.index('id: side')]; parts = re.findall(r'^        - (\w+)$', box, re.M)
        self.assertEqual(sorted(parts), sorted(intake.SECTIONS)); n = len(intake.TOPIC_SECTIONS); self.assertEqual(set(parts[-n:]), set(intake.TOPIC_SECTIONS))
        said = re.search(r'The last (\w+) are the cells of a topic page\.', box).group(1)
        self.assertEqual('one two three four five six seven eight nine ten eleven twelve'.split().index(said) + 1, n)


TITLER = PAGE + r"""
global.document.location = global.window.location; global.window.location.pathname = '/beliefs/p/' + job.key + '.html';
var C = load(), out = [];
body.innerHTML = job.markup; C.wire();
body.querySelectorAll('a[href^="https://github.com"]').forEach(function (a) {
  var before = a.getAttribute('href');
  a.fire('pointerdown'); a.fire('click');
  out.push({words: a.textContent, before: before, after: a.getAttribute('href'), target: a.getAttribute('target'), rel: a.getAttribute('rel')});
});
/* the page opened again: the link beside a vote this browser kept has the thumb's plain address until it is used */
body.innerHTML = job.markup; C.wire();
var notes = body.querySelectorAll('.mine').map(function (note) { var a = note.querySelector('a'), before = a.getAttribute('href'); a.fire('pointerdown'); return {before: before, after: a.getAttribute('href')}; });
process.stdout.write(JSON.stringify({links: out, notes: notes}));
"""


class TestALinkToGitHubGetsItsTitleAsItIsUsed(unittest.TestCase):
    """The claim in words was written out again inside the address of every thumb, share and bet on a page. A page's own
    links now hold the fields intake reads, and the script writes the title, the same one the build writes on a list,
    from the heading and the row the link stands in. Run on the build's own markup for a heading, a row and a line."""

    @classmethod
    def setUpClass(cls):
        if not shutil.which('node'): raise unittest.SkipTest('node is not on PATH')
        import render_site as RS
        cls.RS = RS
        cls.here, cls.row = 'Cities should plant more “street” trees & hedges.', 'Trees cool the streets beneath them.'
        link = lambda url, words: f'<a href="{html.escape(url)}" rel="nofollow">{html.escape(words)}</a>'
        thumbs = lambda key, on=None: '<span class="votes">' + ''.join(RS.thumb(RS.vote_url(key, v, on), v, v, 'tip', 0) for v in ('agree', 'disagree')) + '</span>'
        stakes = ''.join(link(RS.NEW_ISSUE + '?' + RS._q(RS.stake_query('home', k, s)), f'{k} {s}')
                         for k in ('invest', 'sell', 'bet', 'score') for s in ('agree', 'disagree'))
        cls.markup = (f'<h1>{html.escape(cls.here)} <button>Score <b>+1.00</b></button> {thumbs("home")}</h1>'
                      f'<table><tbody><tr><td class="t"><a href="reason.html">{html.escape(cls.row)}</a><a class="n" href="reason.html">0.50</a>'
                      f'<div class="acts">{thumbs("reason")}{thumbs("reason", "home")}{thumbs("elsewhere")}</div></td></tr></tbody></table><p>{stakes}'
                      + RS.github_link([('template', 'war.yml'), ('page', 'home')], 'Start a war of ideas')
                      + RS.github_link([('template', 'market.yml'), ('page', 'home')], 'Link a market that asks this')
                      + RS.github_link([('template', 'elsewhere.yml'), ('page', 'home')], 'Link the same claim on another site')
                      + RS.github_link([('template', 'outline.yml')], 'outline form')
                      + RS.github_link([('template', 'contribute.yml'), ('page', 'home'), ('section', 'argument'), ('side', 'disagree')], 'The finding is out of date')
                      + link(RS.vote_url('home', 'agree', text='A title of its own'), 'titled') + '</p>')
        got = run_node({'script': '../contribute.js', 'markup': cls.markup, 'key': 'home'}, TITLER)
        cls.out, cls.notes = got['links'], got['notes']

    def test_each_link_gets_the_title_the_build_would_write(self):
        RS, here, row = self.RS, self.here, self.row
        want = [RS.vote_title('home', v, None, here) for v in ('agree', 'disagree')]
        want += [RS.vote_title('reason', v, None, row) for v in ('agree', 'disagree')]
        want += [RS.vote_title('reason', v, 'home', row, here) for v in ('agree', 'disagree')]
        want += [RS.vote_title('elsewhere', v, None, None) for v in ('agree', 'disagree')]   # nothing beside it says the claim, so its key does
        want += [dict(RS.stake_query('home', k, s, here))['title'] for k in ('invest', 'sell', 'bet', 'score') for s in ('agree', 'disagree')]
        want += [parse_qs(urlsplit(RS.war_url('home', here)).query)['title'][0], f'Link a market: {here}', f'Also argued elsewhere: {here}', 'Reason Outline: home', 'The finding is out of date: ',
                 RS.vote_title('home', 'agree', None, 'A title of its own')]
        got = [parse_qs(urlsplit(x['after']).query).get('title', [None])[0] for x in self.out]
        self.assertEqual(got, want)

    def test_the_link_that_has_a_kept_vote_counted_gets_its_title_too(self):
        RS, here, row = self.RS, self.here, self.row
        want = [RS.vote_title('home', 'disagree', None, here), RS.vote_title('reason', 'disagree', None, row),
                RS.vote_title('reason', 'disagree', 'home', row, here), RS.vote_title('elsewhere', 'disagree', None, None)]
        self.assertEqual([parse_qs(urlsplit(x['after']).query).get('title', [None])[0] for x in self.notes], want)
        for x in self.notes: self.assertNotIn('title=', x['before'])

    def test_on_a_phone_a_link_says_where_the_post_goes_and_intake_reads_it(self):
        import intake as K
        RS = self.RS
        link = lambda title, **kw: RS.github_link([('template', 'contribute.yml'), ('page', 'home')] + list(kw.items()) + ([('title', title)] if title else []), 'An official record: a statute')
        markup = ('<h1>Home.</h1><p>' + link('', section='evidence', side='agree', tag='evidence.record')
                  + link('Reason to disagree: it is a straw man', section='argument', side='disagree', tag='', row='')
                  + link('A helping argument: what has to be true', section='argument', side='agree', tag='link.needs', row='r-1') + '</p>')
        script = TITLER.replace("global.document.location", "global.window.navigator = {userAgent: 'Android'};\nglobal.document.location", 1)
        script = script.replace("process.stdout.write(JSON.stringify({", "body.innerHTML = job.foot + job.add; C = load(); body.innerHTML = job.foot + job.add; C.wire();\n"
                                "body.querySelector('.addlink').fire('click'); body.querySelector('.addlink').fire('click');\n"
                                "process.stdout.write(JSON.stringify({waiting: body.querySelectorAll('input[name=title]').map(function (n) { return n.getAttribute('value'); }), ", 1)
        add = RS.add_form('../', 'argument', 'disagree', 'home')
        got = run_node({'script': '../contribute.js', 'markup': markup, 'key': 'home', 'add': add, 'foot': RS.github_forms('home', add)}, script)
        self.assertEqual(len(got['waiting']), 1, 'a link pressed before the forms arrive says nothing of where the post goes')
        self.assertEqual(K.PLACE.search(got['waiting'][0]).group('page', 'section', 'side'), ('home', 'argument', 'disagree'))
        got = got['links']
        read = []
        for x in got:
            q = parse_qs(urlsplit(x['after']).query)
            self.assertEqual((len(q['title']), q['labels']), (1, ['contribution']))
            f = K.submission({'number': 1, 'title': q['title'][0], 'body': 'What was typed.', 'labels': []})['fields']
            read.append((f['text'], f['page'], f['section'], f['side'], f['tag'], f['row']))
        self.assertEqual(read, [('What was typed.', 'home', 'evidence', 'agree', 'evidence.record', ''), ('What was typed.', 'home', 'argument', 'disagree', '', ''),
                                ('What was typed.', 'home', 'argument', 'agree', 'link.needs', 'r-1')])

    def test_nothing_else_about_the_link_changes_and_it_opens_in_a_new_tab(self):
        self.assertGreater(len(self.out), 20)
        for x in self.out:
            self.assertTrue(x['after'].startswith(x['before']), x); self.assertEqual(x['after'].count('title='), 1, 'a second use added a second title')
            self.assertEqual((x['target'], x['rel']), ('_blank', 'nofollow noopener'), x)


PHONES = r"""
var fs = require('fs'), job = JSON.parse(fs.readFileSync(process.argv[3], 'utf8')), C = require(process.argv[2]);
process.stdout.write(JSON.stringify({
  phones: job.agents.map(function (a) { return C.onPhone({userAgent: a[0], maxTouchPoints: a[1]}); }),
  urls: job.posts.map(function (p) { return [true, false].map(function (phone) { return C.issueUrl(job.repo, p.section, p.side, p.page, p.fields, phone); }); })
}));
"""


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class TestAPhonesTitleCarriesTheWholePost(unittest.TestCase):
    """GitHub's phone app keeps the title of an issue link and drops the form's fields."""

    def test_what_the_script_writes_intake_reads(self):
        import intake as K
        claim = 'A message about saving enemies asks more of a person than one about saving a neighbor and friends.'
        posts = [dict(section='argument', side='disagree', page='a-page', fields={'text': claim}),
                 dict(section='evidence', side='agree', page='a-page', fields={'text': claim, 'source': 'GAO, 2024'}),
                 dict(section='belief', side='agree', page='', fields={'text': claim, 'topic': 'Food + farming [US]'}),
                 dict(section='argument', side='agree', page='a-page', fields={'text': claim * 3}),
                 dict(section='argument', side='disagree', page='a-page', fields={'text': claim, 'tag': 'truth.premise-false', 'row': 'a-row'})]
        agents = [['Mozilla/5.0 (Linux; Android 14; Pixel 8)', 5], ['Mozilla/5.0 (iPhone; CPU iPhone OS 18_0)', 5],
                  ['Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)', 5], ['Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)', 0],
                  ['Mozilla/5.0 (Windows NT 10.0; Win64; x64)', 10]]
        for p in posts: p['fields'].update(template='contribute.yml', labels='contribution')   # the hidden inputs every form carries
        out = run_node(dict(repo=REPO, posts=posts, agents=agents), PHONES)
        self.assertEqual(out['phones'], [True, True, True, False, False])
        got = []
        for post, (phone, desk) in zip(posts, out['urls']):
            q, plain = parse_qs(urlsplit(phone).query), parse_qs(urlsplit(desk).query)
            self.assertLessEqual(len(q['title'][0]), 256, "longer than GitHub's title")
            self.assertTrue(plain['title'][0].endswith(': ' + post['fields']['text'][:60]))
            self.assertEqual({k: v for k, v in q.items() if k != 'title'}, {k: v for k, v in plain.items() if k != 'title'})
            got.append(K.submission({'number': 1, 'title': q['title'][0], 'body': None, 'labels': q['labels']}))
        self.assertEqual([(g['fields'].get('page'), g['fields'].get('section'), g['fields'].get('side'), g['fields']['text'], g['dropped']) for g in got],
                         [('a-page', 'argument', 'disagree', claim, False), ('a-page', 'evidence', 'agree', claim, True),
                          (None, None, None, claim, False), ('', '', '', '', False), ('a-page', 'argument', 'disagree', claim, False)],
                         'a claim too long for a title must not be filed cut')
        self.assertEqual((got[4]['fields']['tag'], got[4]['fields']['row']), ('truth.premise-false', 'a-row'),
                         'an answer to one argument, sent from a phone, lost its kind or the argument it answers')
        self.assertEqual(got[2]['fields']['topic'], 'Food + farming US')


class TestItIsPlainScript(unittest.TestCase):

    def test_no_em_dashes_and_no_es6_syntax(self):
        with open(JS, encoding='utf-8') as fh: src = fh.read()
        self.assertNotIn('\u2014', src)
        for token in ('=>', 'const ', 'let ', '`', 'class '):
            self.assertNotIn(token, src, f'{token!r} is not ES5')
        # every page loads this file, so it is held short. It grew by the two dozen lines that hand a signed-in reader's
        # thumbs to account.js, which is fetched only for a reader who signs in and holds everything else about accounts,
        # and by the three dozen that open an answer to one argument as a form on the page and send its kind and the argument
        self.assertLessEqual(src.count('\n'), 790)
        for word in ('Copy as text', 'add it here as well', 'open it and vote', 'data/forms.html'):
            self.assertIn(word, src, f'the script lost {word!r}')
        self.assertIn("voteUrl(repo, c.key, 'disagree', null, c.text)", src, 'a match offers no disagree link')


if __name__ == '__main__':
    unittest.main(verbosity=2)
