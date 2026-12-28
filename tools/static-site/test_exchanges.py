"""Tests for exchanges.py, the form that links a market, and what the pages show of both.

Two rules matter here. A market question holds only cells the prediction already has, in the shape the two exchanges
ask for, so every test of one reads the cell back from the tables. And everything goes one way: no score reads the
table of linked markets, and an address that is not on an exchange's own site never reaches a page.
"""
import csv, json, os, re, shutil, subprocess, sys, tempfile, unittest
from urllib.parse import urlparse, parse_qs
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ise_tables as IT
import exchanges as EX
import predictions as PR
import intake as K
from test_views import corpus, text
from test_intake import Runner, event, small_corpus
from test_paging import follow

HERE = os.path.dirname(os.path.abspath(__file__))
MARKET = '### Page\n\n{page}\n\n### Exchange\n\n{exchange}\n\n### Market address\n\n{address}\n\n### Market title\n\n{title}'
KALSHI, POLY = 'https://kalshi.com/markets/kxheat', 'https://polymarket.com/event/planted-blocks-cooler'
ONE = 'https://polymarket.com/event/trees-by/trees-by-2031'


def link(page='p1', exchange='Kalshi', address=KALSHI, title='Will planted blocks read cooler by 2031?', **kw):
    kw.setdefault('title_', f'Link a market: {page}')
    return event(MARKET.format(page=page, exchange=exchange, address=address, title=title), 'market', title=kw.pop('title_'), **kw)


def with_predictions(d):
    """corpus() has one prediction, p1, due at the end of 2031 and checked against the city heat map. This adds one of
    every kind that is not a question: a day and no way of checking (p2), checkable now (p3), overdue (p4), no date (p5)
    and an outcome recorded (p6); then a second question, p7, for the page with a market linked on both exchanges."""
    pages, edges = IT.read_csv(d)[:2]
    topics = IT.read_topics(d)
    pages += [dict(key='p2', kind='claim', text='Paved blocks will read hotter than planted ones.', parent='a'),
              dict(key='p3', kind='claim', text='The 2020 survey shows planted blocks cooler.', parent='a'),
              dict(key='p4', kind='claim', text='The first planted block read cooler in its first summer.', parent='a'),
              dict(key='p5', kind='claim', text='Tree cover downtown will keep rising.', parent='a'),
              dict(key='p6', kind='claim', text='The trees planted in 2025 survived their first winter.', parent='a'),
              dict(key='o1', kind='claim', text='The parks department counted the 2025 trees alive in spring.', parent='p6', etype='statistics', erq='3', erp='100'),
              dict(key='o2', kind='claim', text='The city arborist reports the same count.', parent='p6', etype='record', erq='2', erp='100'),
              dict(key='p7', kind='claim', text='Street trees will outnumber parking spaces downtown.', parent='a')]
    edges += [dict(page='a', section='prediction', side='disagree', claim='p2', deadline='By 2033'),
              dict(page='a', section='prediction', side='agree', claim='p3', deadline='Reviewable now; the 2020 city survey'),
              dict(page='a', section='prediction', side='agree', claim='p4', deadline='By June 30, 2021; the city heat map'),
              dict(page='a', section='prediction', side='agree', claim='p5'),
              dict(page='a', section='prediction', side='agree', claim='p6', deadline='By December 31, 2035; the parks department count'),
              dict(page='p6', section='evidence', side='agree', claim='o1', source='Parks count, 2026', extra='tag: test.came-true'),
              dict(page='p6', section='evidence', side='agree', claim='o2', source='Arborist report, 2026', extra='tag: test.came-true'),
              dict(page='a', section='prediction', side='disagree', claim='p7', deadline='March 31, 2030, settled against the city parking inventory.')]
    IT.write_csv(pages, edges, d, topics=topics)
    return d


class TestAnAddressIsOnTheExchangeOrIsRefused(unittest.TestCase):

    def test_a_market_on_the_exchanges_own_site_is_taken(self):
        for exchange, address in (('kalshi', KALSHI), ('kalshi', 'https://www.kalshi.com/markets/kxfed/fed-decision'),
                                  ('polymarket', POLY), ('polymarket', 'https://www.polymarket.com/event/fed-decision-in-january')):
            self.assertIsNone(EX.fault(exchange, address), address)

    def test_an_address_anywhere_else_is_refused_however_it_is_dressed(self):
        bad = [('kalshi', 'http://kalshi.com/markets/kxheat'), ('kalshi', 'https://kalshi.com.example.org/markets/kxheat'),
               ('kalshi', 'https://example.org/kalshi.com/markets/kxheat'), ('kalshi', 'https://kalshi.com@example.org/markets/kxheat'),
               ('kalshi', 'https://user:pw@kalshi.com/markets/kxheat'), ('kalshi', 'https://kalshi.com:8443/markets/kxheat'),
               ('kalshi', 'https://kalshi.com/'), ('kalshi', 'https://kalshi.com'), ('kalshi', ''), ('kalshi', 'kalshi.com/markets/kxheat'),
               ('kalshi', 'javascript:alert(1)'), ('kalshi', 'https://kalshi.com/markets/kx heat'), ('kalshi', 'https://kalshi.com/markets/"><script>'),
               ('kalshi', POLY), ('polymarket', KALSHI), ('polymarket', 'https://polymarket.com.example.org/event/x'),
               ('polymarket', 'https://xn--polymrket-example.com/event/abc'), ('predictit', 'https://www.predictit.org/markets/detail/1'),
               ('kalshi', 'https://kalshi.com:notaport/markets/kxheat'), ('kalshi', 'https://[kalshi.com/markets/kxheat')]
        for exchange, address in bad:
            self.assertIsInstance(EX.fault(exchange, address), str, f'{exchange} took {address!r}')

    def test_what_follows_the_path_is_dropped(self):
        self.assertEqual(EX.clean('https://Polymarket.com/event/planted-blocks-cooler/?tid=1766&ref=x#comments'), POLY)
        self.assertEqual(EX.clean('  ' + KALSHI + '/  '), KALSHI)
        self.assertEqual(EX.clean(KALSHI), KALSHI)

    def test_every_help_page_and_the_post_address_is_https_on_its_own_site(self):
        for key, x in EX.EXCHANGES.items():
            u = urlparse(x['how'])
            self.assertEqual(u.scheme, 'https'); self.assertTrue(u.hostname.endswith(x['hosts'][0]), x['how'])
            for h in x['hosts']: self.assertIsNone(EX.fault(key, f'https://{h}/markets/abc'))
        self.assertEqual(urlparse(EX.POST).scheme, 'https')
        self.assertRegex(EX.CHECKED, r'^\d{4}-\d\d-\d\d$')


class TestTheTableOfLinkedMarkets(unittest.TestCase):

    def setUp(self): self.d = tempfile.mkdtemp(prefix='ex-')
    def tearDown(self): shutil.rmtree(self.d, ignore_errors=True)

    def test_no_table_is_no_markets(self):
        self.assertEqual(EX.read(self.d), [])

    def test_a_link_reads_back_as_it_was_recorded(self):
        rows = EX.record([], 'p1', 'kalshi', KALSHI + '?x=1', 'Will planted blocks read cooler by 2031?', '2026-12-01', 'ann', 7)
        rows = EX.record(rows, 'a', 'polymarket', POLY, 'Cities plant more trees, by 2031?', '2026-12-02')
        EX.write(self.d, rows)
        got = EX.read(self.d)
        self.assertEqual(got, rows)
        self.assertEqual(got[0], {'page': 'p1', 'exchange': 'kalshi', 'address': KALSHI, 'title': 'Will planted blocks read cooler by 2031?',
                                  'checked': '2026-12-01', 'added_by': 'ann', 'issue': '7'})
        with open(EX.path(self.d), encoding='utf-8') as fh: self.assertEqual(fh.readline().strip().split(','), EX.COLS)

    def test_the_same_market_on_the_same_page_is_one_row_brought_up_to_date(self):
        rows = EX.record([], 'p1', 'kalshi', KALSHI, 'An old title', '2026-12-01')
        rows = EX.record(rows, 'p1', 'kalshi', KALSHI + '/', 'The title now', '2026-12-20')
        rows = EX.record(rows, 'a', 'kalshi', KALSHI, 'The title now', '2026-12-20')
        self.assertEqual([(r['page'], r['title'], r['checked']) for r in rows],
                         [('p1', 'The title now', '2026-12-20'), ('a', 'The title now', '2026-12-20')])

    def test_a_row_that_is_not_a_market_on_its_exchange_stops_the_read(self):
        good = dict(page='p1', exchange='kalshi', address=KALSHI, title='A market', checked='2026-12-01')
        for change, why in ((dict(address='https://example.org/markets/kxheat'), 'not on kalshi.com'), (dict(exchange='predictit'), 'not one of'),
                            (dict(page=''), 'no page'), (dict(title=''), 'title'), (dict(checked='yesterday'), 'not a date'),
                            (dict(address=POLY), 'not on kalshi.com')):
            with open(EX.path(self.d), 'w', newline='', encoding='utf-8') as fh:
                w = csv.DictWriter(fh, EX.COLS); w.writeheader(); w.writerow(dict(good)); w.writerow({**good, **change})
            with self.assertRaises(ValueError) as e: EX.read(self.d)
            self.assertIn('line 3', str(e.exception)); self.assertIn(why, str(e.exception))

    def test_a_pages_markets_are_grouped_by_exchange_then_title(self):
        rows = [dict(page='p1', exchange='polymarket', address=POLY, title='b', checked='2026-12-01'),
                dict(page='p1', exchange='kalshi', address=KALSHI + '2', title='Zed', checked='2026-12-01'),
                dict(page='p1', exchange='kalshi', address=KALSHI, title='alpha', checked='2026-12-01'),
                dict(page='a', exchange='kalshi', address=KALSHI, title='alpha', checked='2026-12-01')]
        got = EX.linked(rows)
        self.assertEqual([(r['exchange'], r['title']) for r in got['p1']], [('kalshi', 'alpha'), ('kalshi', 'Zed'), ('polymarket', 'b')])
        self.assertEqual(len(got['a']), 1)


class TestThePriceIsPolymarketsOwnCard(unittest.TestCase):
    """A page holds no price. Beside a link to a single market on Polymarket a button opens the card Polymarket makes for
    other websites, and nothing is asked of Polymarket before it is pressed. Kalshi's data is never read."""

    PAGE = r"""
var fs = require('fs'), made = [];
function El(tag) { this.tag = tag; this.kids = []; this.at = {}; this.on = {}; this.textContent = ''; made.push(this); }
El.prototype.appendChild = function (k) { k.parentNode = this; this.kids.push(k); return k; };
El.prototype.remove = function () { this.parentNode.kids.splice(this.parentNode.kids.indexOf(this), 1); };
El.prototype.addEventListener = function (n, f) { this.on[n] = f; };
El.prototype.setAttribute = function (n, v) { this.at[n] = v; };
El.prototype.getAttribute = function (n) { return this.at[n]; };
var line = new El('dd'), span = line.appendChild(new El('span')), out = [];
span.setAttribute('data-card', 'more-trees-by-2031');
global.window = {matchMedia: function () { return {matches: process.argv[3] === 'dark'}; }};
global.document = {createElement: function (t) { return new El(t); }, querySelectorAll: function (sel) { return sel === '[data-card]' ? [span] : []; }};
eval(fs.readFileSync(process.argv[2], 'utf8'));
var button = span.kids[0];
function look() {
  var f = made.filter(function (e) { return e.tag === 'iframe'; }), on = line.kids[1];
  out.push([button.textContent, button.at['aria-expanded'], f.length, on ? on.src : '', on ? on.referrerPolicy : '']);
}
look(); button.on.click(); look(); button.on.click(); look();
process.stdout.write(JSON.stringify(out));
"""

    def test_only_an_address_that_names_one_market_has_a_card(self):
        has = lambda address, exchange='polymarket': EX.card(dict(exchange=exchange, address=address))
        self.assertEqual(has('https://polymarket.com/event/trees-by/more-trees-by-2031'), 'more-trees-by-2031')
        for address in (POLY, 'https://polymarket.com/event/trees-by/', 'https://polymarket.com/markets/trees/more-trees',
                        'https://polymarket.com/event/a/b/c', 'https://polymarket.com/event/a/B%22onload'):
            self.assertEqual(has(address), '', f'{address} is not known to name one market')
        self.assertEqual(has('https://kalshi.com/event/trees-by/more-trees-by-2031', 'kalshi'), '', 'Kalshi has no card')

    def pressed(self, scheme):
        if not shutil.which('node'): self.skipTest('node is not on PATH')
        import render_site as RS
        with tempfile.TemporaryDirectory() as d:
            for name, words in (('run.js', self.PAGE), ('page.js', RS.page_js())):
                with open(os.path.join(d, name), 'w', encoding='utf-8') as fh: fh.write(words)
            r = subprocess.run(['node', os.path.join(d, 'run.js'), os.path.join(d, 'page.js'), scheme], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_nothing_is_asked_of_polymarket_until_the_button_is_pressed(self):
        before, open_, shut = self.pressed('light')
        self.assertEqual(before, ['Show its price', 'false', 0, '', ''], 'a page asked for a price nobody pressed for')
        self.assertEqual(open_, ['Hide its price', 'true', 1, EX.CARD + 'more-trees-by-2031&theme=light', 'no-referrer'])
        self.assertEqual(shut, ['Show its price', 'false', 1, '', ''], 'the card stayed after it was put away')
        self.assertTrue(self.pressed('dark')[1][3].endswith('&theme=dark'))


class TestAQuestionHoldsOnlyWhatThePredictionHolds(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.RS = RS
        cls.d = with_predictions(corpus())
        cls.c = RS.Corpus(cls.d, 'q')
        cls.qs = {cls.c.key[q['pid']]: q for q in EX.questions(cls.c)}

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.d, ignore_errors=True)

    def test_the_fixture_holds_one_prediction_of_every_kind(self):
        t = PR.tracker(self.c)
        got = {self.c.key[r['page']]: k for k in t for r in t[k]}
        self.assertEqual(got['p4'], 'overdue'); self.assertEqual(got['p5'], 'undated'); self.assertEqual(got['p6'], 'resolved')
        self.assertIn(got['p1'], ('soon', 'later')); self.assertIn(got['p2'], ('soon', 'later')); self.assertIn(got['p7'], ('soon', 'later'))
        self.assertEqual(PR.due_date('Reviewable now; the 2020 city survey'), PR.NOW)

    def test_only_a_dated_prediction_that_is_still_open_and_says_how_it_is_checked_is_a_question(self):
        self.assertEqual(set(self.qs), {'p1', 'p7'})

    def test_how_it_is_checked_is_the_rows_own_words_with_the_day_said_once(self):
        self.assertEqual(EX.source_of('By December 31, 2031; the city heat map', PR.due_date('By December 31, 2031; the city heat map')), 'The city heat map')
        whole = 'March 31, 2030, settled against the city parking inventory.'
        self.assertEqual(EX.source_of(whole, PR.due_date(whole)), whole)
        for only_a_day in ('By 2033', 'By the end of 2033', 'December 31, 2033', 'By Q2 2031', 'No later than June 2030'):
            self.assertEqual(EX.source_of(only_a_day, PR.due_date(only_a_day)), '', only_a_day)

    def test_every_cell_of_a_question_is_read_from_the_tables(self):
        c = self.c
        deadline = {e['claim']: e.get('deadline') or '' for e in c.rows[1] if e.get('section') == 'prediction'}
        for key, q in self.qs.items():
            self.assertEqual(q['title'], c.standalone(c.tabs[key]))
            self.assertEqual(q['close'], PR.due_date(deadline[key]).isoformat())
            self.assertIn(q['source'].lower().rstrip('.'), deadline[key].lower())
            self.assertEqual(c.key[q['belief']], 'a')
        self.assertEqual((self.qs['p1']['close'], self.qs['p1']['side']), ('2031-12-31', 'true'))
        self.assertEqual((self.qs['p7']['close'], self.qs['p7']['side']), ('2030-03-31', 'false'))

    def test_the_text_to_paste_gives_what_kalshi_asks_for_in_its_order(self):
        q = self.qs['p1']
        lines = EX.as_text(self.c, q, self.RS.PUBLIC).split('\n')
        self.assertEqual([l.split(':')[0] for l in lines],
                         ['Title', 'The case for it', 'Settlement source', 'Close date', 'The prediction, with what is argued for and against it'])
        self.assertEqual(lines[0], 'Title: Planted blocks will read cooler within five years.')
        self.assertEqual(lines[1], 'The case for it: It tests the belief "Cities should plant more trees.", and follows if that belief is true. '
                                   'The reasons on both sides are at https://myklob.github.io/ideastockexchange/beliefs/p/a.html')
        self.assertEqual(lines[2], 'Settlement source: The city heat map')
        self.assertEqual(lines[3], 'Close date: 2031-12-31')
        self.assertTrue(lines[4].endswith('https://myklob.github.io/ideastockexchange/beliefs/p/p1.html'))
        self.assertIn('follows if that belief is false', EX.as_text(self.c, self.qs['p7'], self.RS.PUBLIC))

    def test_the_post_tags_polymarket_and_carries_the_title_the_day_and_the_page(self):
        u = urlparse(EX.post_url(self.c, self.qs['p1'], self.RS.PUBLIC)); q = parse_qs(u.query)
        self.assertEqual((u.scheme, u.hostname, u.path), ('https', 'twitter.com', '/intent/tweet'))
        self.assertTrue(q['text'][0].startswith('@Polymarket market suggestion: Planted blocks will read cooler within five years.'))
        self.assertIn('Close date: 2031-12-31', q['text'][0])
        self.assertEqual(q['url'], ['https://myklob.github.io/ideastockexchange/beliefs/p/p1.html'])


class TestNoScoreReadsAnExchange(unittest.TestCase):

    def test_no_scorer_reads_the_linked_markets_or_the_questions(self):
        for name in ('score_reference', 'evidence', 'confidence', 'tally', 'sensitivity', 'reasonrank', 'similarity', 'integrity',
                     'conformance', 'views', 'predictions', 'ise_tables', 'outcome', 'score_rules', 'engagement', 'market', 'marks'):
            with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: src = fh.read()
            self.assertNotRegex(src, r'\bimport exchanges\b|\bfrom exchanges\b|markets\.csv|market_questions|\.markets\b',
                                f'{name}.py reads the outside markets')
        with open(os.path.join(HERE, 'exchanges.py'), encoding='utf-8') as fh: src = fh.read()
        self.assertNotRegex(src, r'(?m)^\s*(?:import|from)\s+(?:score_reference|render_site|ise_tables|confidence|evidence|tally|market)\b',
                            'exchanges.py is handed the tables as read; it scores nothing and reads no ledger')
        self.assertNotRegex(src, r'urlopen|requests\.|http\.client|socket', 'exchanges.py fetches nothing: a price on an exchange is never read')


class TestThePagesShowTheQuestionAndTheMarket(unittest.TestCase):
    """One corpus built twice: with a Kalshi market linked to prediction p1, a Polymarket market linked to belief a and
    both exchanges linked to prediction p7, and with no table of markets at all."""

    @classmethod
    def setUpClass(cls):
        import render_site as RS
        cls.RS = RS
        cls.with_, cls.without = with_predictions(corpus()), with_predictions(corpus())
        rows = EX.record([], 'p1', 'kalshi', KALSHI, 'Will planted blocks read cooler by 2031?', '2026-12-01', 'ann', 7)
        rows = EX.record(rows, 'a', 'polymarket', POLY, 'More city trees <b>by</b> 2031?', '2026-12-02')
        rows = EX.record(rows, 'p7', 'kalshi', KALSHI + '-b', 'Trees over parking by 2030?', '2026-12-03')
        rows = EX.record(rows, 'p7', 'polymarket', POLY + '-b', 'Trees outnumber parking?', '2026-12-04')
        rows = EX.record(rows, 'b', 'polymarket', ONE, 'One market among several?', '2026-12-05')
        EX.write(cls.with_, rows)
        cls.out_w, cls.out_n = tempfile.mkdtemp(prefix='ex-w-'), tempfile.mkdtemp(prefix='ex-n-')
        cls.cw, cls.broken_w = RS.build(cls.with_, cls.out_w)
        cls.cn, cls.broken_n = RS.build(cls.without, cls.out_n)

    @classmethod
    def tearDownClass(cls):
        for d in ('with_', 'without', 'out_w', 'out_n'): shutil.rmtree(getattr(cls, d, ''), ignore_errors=True)

    def page(self, out, name):
        with open(os.path.join(out, name), encoding='utf-8') as fh: return fh.read()

    def part(self, out, key):
        """The Market Question part of a page, or '' when the page has none."""
        m = re.search(r'<section\b[^>]*id="market-question".*?</section>', self.page(out, f'p/{key}.html'), re.S)
        return m.group(0) if m else ''

    def numbers(self, out, key):
        """The lines among a page's numbers, as {name: the line's html}."""
        m = re.search(r'<dl\b[^>]*class="readout"[^>]*>(.*?)</dl>', self.page(out, f'p/{key}.html'), re.S)
        self.assertIsNotNone(m, f'{key} has no numbers')
        return dict(re.findall(r'<dt>(.*?)</dt><dd>(.*?)</dd>', m.group(1), re.S))

    def test_both_builds_are_whole(self):
        self.assertEqual((self.broken_w, self.broken_n), ([], []))
        self.assertEqual(len(self.cw.markets), 5); self.assertEqual(self.cn.markets, [])

    def test_no_linked_market_moves_any_number(self):
        moved = 0
        for pid in self.cw.specs:
            key = self.cw.key[pid]
            self.assertEqual(self.cw.truth(pid), self.cn.truth(pid), f'{key}: a linked market moved the truth score')
            if self.cw.kind(pid) in ('belief', 'claim'):
                self.assertEqual(self.cw.score(pid), self.cn.score(pid), f'{key}: a linked market moved the Score')
                moved += abs(self.cw.score(pid)) > 0.01
            self.assertEqual(self.cw.conf.of(pid), self.cn.conf.of(pid)); self.assertEqual(self.cw.rank.of(pid), self.cn.rank.of(pid))
        self.assertTrue(moved, 'every Score here is 0, so the comparison above shows nothing')
        # a page with no market linked to it, or to a prediction it lists, is the same page either way
        for key in ('r1', 'p2', 'p6'):
            self.assertEqual(self.page(self.out_w, f'p/{key}.html'), self.page(self.out_n, f'p/{key}.html'), key)

    def test_an_open_dated_prediction_has_the_part_and_no_other_page_does(self):
        for key in ('p1', 'p7'): self.assertTrue(self.part(self.out_n, key), f'{key} has no Market Question')
        for key in ('a', 'b', 'r1', 'p2', 'p3', 'p4', 'p5', 'p6'):
            self.assertEqual(self.part(self.out_n, key), '', f'{key} is not an open dated prediction with a way of checking')

    def test_the_part_is_the_question_as_text_and_three_ways_on(self):
        h = self.part(self.out_n, 'p1')
        box = re.search(r'<textarea\b[^>]*readonly[^>]*>(.*?)</textarea>', h, re.S)
        self.assertIsNotNone(box)
        import html
        q = next(q for q in EX.questions(self.cn) if self.cn.key[q['pid']] == 'p1')
        self.assertEqual(html.unescape(box.group(1)), EX.as_text(self.cn, q, self.RS.PUBLIC))
        links = re.findall(r'<a\b([^>]*)>([^<]*)</a>', re.search(r'<p\b[^>]*class="fine"[^>]*>(.*?)</p>', h, re.S).group(1))
        self.assertEqual([w for _, w in links], ['How Kalshi takes a suggestion', 'Post it to @Polymarket on X', 'Link a market that asks this'])
        for attrs, words in links[:2]:
            self.assertIn('rel="nofollow noopener"', attrs, words); self.assertIn('target="_blank"', attrs, words)
        self.assertIn('rel="nofollow"', links[2][0], 'contribute.js gives a link to a form its new tab as it is used')
        hrefs = [html.unescape(re.search(r'href="([^"]*)"', a).group(1)) for a, _ in links]
        self.assertEqual(hrefs[0], EX.EXCHANGES['kalshi']['how'])
        self.assertTrue(hrefs[1].startswith(EX.POST + '?text=%40Polymarket'))
        q = parse_qs(urlparse(hrefs[2]).query)
        self.assertEqual(q, {'template': ['market.yml'], 'page': ['p1']})
        # the heading opens a part of the guide that exists, and the caption is one line
        self.assertIn('href="../reading.html#market-question"', h)
        self.assertIn('id="market-question"', self.page(self.out_n, 'reading.html'))
        cap = text(re.search(r'<p\b[^>]*class="blurb"[^>]*>(.*?)</p>', h, re.S).group(1)).split()
        self.assertLessEqual(len(cap), 30)

    def test_an_exchange_with_a_market_linked_is_not_offered_a_suggestion(self):
        h = self.part(self.out_w, 'p1')
        words = re.findall(r'<a\b[^>]*>([^<]*)</a>', re.search(r'<p\b[^>]*class="fine"[^>]*>(.*?)</p>', h, re.S).group(1))
        self.assertEqual(words, ['Post it to @Polymarket on X', 'Link a market that asks this'])
        self.assertEqual(self.part(self.out_w, 'p7'), '', 'both exchanges list p7, so there is nothing left to suggest')

    def test_a_linked_market_is_among_the_pages_numbers_under_its_exchanges_name(self):
        got = self.numbers(self.out_w, 'p1')
        self.assertIn('On Kalshi', got); self.assertNotIn('On Polymarket', got)
        self.assertIn(f'<a href="{KALSHI}" target="_blank" rel="nofollow noopener">Will planted blocks read cooler by 2031?</a>, checked 2026-12-01', got['On Kalshi'])
        self.assertIn('href="../method.html#exchanges"', got['On Kalshi'])
        both = self.numbers(self.out_w, 'p7')
        self.assertIn('Trees over parking by 2030?', both['On Kalshi']); self.assertIn('Trees outnumber parking?', both['On Polymarket'])
        # the market's title is the exchange's words, shown as words: a tag in it is text
        a = self.numbers(self.out_w, 'a')
        self.assertIn('More city trees &lt;b&gt;by&lt;/b&gt; 2031?', a['On Polymarket']); self.assertNotIn('<b>by</b>', a['On Polymarket'])
        for key in ('a', 'b', 'p1', 'p7'):
            for name in self.numbers(self.out_n, key): self.assertNotRegex(name, r'^On (Kalshi|Polymarket)$', f'{key}: no market is linked in this build')
        method = re.sub(r'<[^>]+>', '', self.page(self.out_w, 'method.html')); self.assertIn('id="exchanges"', self.page(self.out_w, 'method.html'))
        # p1 has the part and p7, linked on both exchanges, does not, and both questions are in the file
        self.assertEqual([bool(self.part(self.out_w, key)) for key in ('p1', 'p7')], [True, False])
        self.assertIn('All 2 of these questions, the ones already linked included, are in one file', method); self.assertIn('until a market on both exchanges is linked to it', method)

    def test_only_a_single_market_on_polymarket_has_a_place_for_its_card_and_no_page_holds_the_card(self):
        self.assertIn('One market among several?</a>, checked 2026-12-05<span data-card="trees-by-2031"></span>', self.numbers(self.out_w, 'b')['On Polymarket'])
        for key in ('a', 'p7'): self.assertNotIn('data-card', self.numbers(self.out_w, key)['On Polymarket'], f'{key}: the address names an event')
        self.assertNotIn('data-card', self.numbers(self.out_w, 'p1')['On Kalshi'])
        read = 0
        for where, _, files in os.walk(self.out_w):
            for name in files:
                if not name.endswith('.html'): continue
                h = self.page(where, name); read += 1
                self.assertNotIn('embed.polymarket.com', h, f'{name} asks Polymarket for something as it opens')
                self.assertNotIn('<iframe', h, name)
        self.assertGreater(read, 20)
        self.assertIn('Show its price', self.page(self.out_w, 'privacy.html')); self.assertIn(EX.CARD_HOW, self.page(self.out_w, 'method.html'))

    def test_a_linked_market_is_under_its_prediction_wherever_it_is_listed(self):
        a = self.page(self.out_w, 'p/a.html')
        row = re.search(r'<tr><td class="t">(?:(?!</tr>).)*Planted blocks will read cooler(?:(?!</tr>).)*</tr>', a, re.S)
        self.assertIsNotNone(row)
        self.assertIn(f'<div class="src">On Kalshi: <a href="{KALSHI}"', row.group(0))
        bets = ''.join(h for _, h in follow(self.out_w, 'bets.html'))
        row = re.search(r'<tr><td class="t"><a href="p/p1\.html">(?:(?!</tr>).)*</tr>', bets, re.S)
        self.assertIsNotNone(row); self.assertIn(f'On Kalshi: <a href="{KALSHI}"', row.group(0))
        for h in (self.page(self.out_n, 'p/a.html'), ''.join(h for _, h in follow(self.out_n, 'bets.html'))):
            self.assertNotIn('On Kalshi:', h); self.assertNotIn('On Polymarket:', h)

    def test_the_questions_and_the_links_are_published_as_files(self):
        for out, c in ((self.out_w, self.cw), (self.out_n, self.cn)):
            with open(os.path.join(out, 'data', EX.Q_FILE), newline='', encoding='utf-8') as fh: rows = list(csv.DictReader(fh))
            self.assertEqual([r['page'] for r in rows], [c.key[q['pid']] for q in EX.questions(c)])
            self.assertEqual(list(rows[0]), EX.Q_COLS)
            one = next(r for r in rows if r['page'] == 'p1')
            self.assertEqual((one['title'], one['settlement_source'], one['close_date'], one['tests'], one['follows_if_the_belief_is']),
                             ('Planted blocks will read cooler within five years.', 'The city heat map', '2031-12-31', 'a', 'true'))
            self.assertTrue(one['address'].endswith('/p/p1.html')); self.assertTrue(one['tests_address'].endswith('/p/a.html'))
        self.assertEqual(EX.read(os.path.join(self.out_w, 'data')), self.cw.markets)
        self.assertFalse(os.path.exists(EX.path(os.path.join(self.out_n, 'data'))), 'a build with no markets linked publishes no table of them')

    def test_an_address_off_the_exchange_stops_the_build(self):
        d = with_predictions(corpus()); out = tempfile.mkdtemp(prefix='ex-bad-')
        try:
            with open(EX.path(d), 'w', newline='', encoding='utf-8') as fh:
                w = csv.DictWriter(fh, EX.COLS); w.writeheader()
                w.writerow(dict(page='p1', exchange='kalshi', address='https://example.org/markets/kxheat', title='Not a market', checked='2026-12-01'))
            with self.assertRaises(ValueError): self.RS.build(d, out)
        finally:
            shutil.rmtree(d, ignore_errors=True); shutil.rmtree(out, ignore_errors=True)


class TestTheFormThatLinksAMarket(unittest.TestCase):

    def setUp(self):
        self.content = small_corpus()
        self.root = tempfile.mkdtemp(prefix='market-root-')

    def tearDown(self):
        for d in (self.content, self.root): shutil.rmtree(d, ignore_errors=True)

    def run_(self, ev, **kw):
        kw.setdefault('say', {('gh', 'pr', 'create'): 'https://github.com/x/y/pull/9\n'})
        r = Runner(**kw)
        return K.process(ev, content=self.content, run=r, root=self.root), r

    def comment(self, r):
        return next(a[a.index('--body') + 1] for a in r.ran('gh', 'issue', 'comment'))

    def test_the_form_parses_by_its_label_and_by_its_heading(self):
        sub = K.submission(link()['issue'])
        self.assertEqual((sub['form'], sub['fields']), ('market', {'page': 'p1', 'exchange': 'Kalshi', 'address': KALSHI,
                                                                    'title': 'Will planted blocks read cooler by 2031?'}))
        ev = link(); ev['issue']['labels'] = []
        self.assertEqual(K.submission(ev['issue'])['form'], 'market')

    def test_an_edited_form_that_no_longer_asks_for_the_link_closes_the_pull_request_its_first_version_opened(self):
        """Left open, it could be merged with a market its sender took back."""
        ev = link(address='https://example.org/markets/x')
        done, r = self.run_(ev, say={('git', 'ls-remote'): 'abc\trefs/heads/contrib/issue-7\n'})
        self.assertEqual(done['did'], 'nothing')
        self.assertEqual([a[3] for a in r.ran('gh', 'pr', 'close')], [f"contrib/issue-{ev['issue']['number']}"])
        self.assertFalse(self.run_(ev)[1].ran('gh', 'pr', 'close'), 'a first version has no pull request to close')

    def test_the_issue_form_declares_the_fields_the_page_sends(self):
        import render_site as RS
        with open(os.path.join(HERE, '..', '..', '.github', 'ISSUE_TEMPLATE', 'market.yml')) as fh: yml = fh.read()
        self.assertEqual(set(re.findall(r'^\s+label: (.+)$', yml, re.M)), set(K.FIELDS['market']))
        self.assertEqual(set(re.findall(r'^\s+id: (.+)$', yml, re.M)), set(K.FIELDS['market'].values()))
        self.assertIn('labels: [market]', yml)
        self.assertEqual({o.lower() for o in re.findall(r'^\s+- (\S+)$', yml, re.M)}, set(EX.EXCHANGES))
        c = RS.Corpus(self.content, 'form')
        q = parse_qs(urlparse(re.search(r'href="([^"]*)"', RS.market_link(c, c.tabs['p1'])).group(1).replace('&amp;', '&')).query)
        self.assertEqual(q, {'template': ['market.yml'], 'page': ['p1']})
        with open(os.path.join(HERE, '..', '..', '.github', 'workflows', 'intake.yml')) as fh: wf = fh.read()
        self.assertIn("'market'", wf); self.assertIn('### Market address', wf); self.assertIn('gh label create market', wf)

    def test_a_link_goes_through_a_pull_request_with_one_row_and_nothing_else(self):
        done, r = self.run_(link(address=KALSHI + '/?utm=x#top', number=31, login='ann'))
        self.assertEqual((done['did'], done['kind'], done['key'], done['exchange'], done['address']), ('pr', 'market', 'p1', 'kalshi', KALSHI))
        self.assertEqual(EX.read(self.content), [{'page': 'p1', 'exchange': 'kalshi', 'address': KALSHI, 'title': 'Will planted blocks read cooler by 2031?',
                                                  'checked': '2026-09-29', 'added_by': 'ann', 'issue': '31'}])
        added = [a for add in r.ran('git', 'add') for a in add[3:]]
        self.assertEqual(added, [EX.path(self.content)], 'the commit holds the table of markets and nothing a score reads')
        self.assertEqual(len(r.ran('git', 'commit')), 1)
        self.assertTrue(r.ran('git', 'checkout', '-B', 'contrib/issue-31')); self.assertTrue(r.ran('gh', 'pr', 'create'))
        self.assertFalse([a for a in r.ran('git', 'push') if 'master' in ' '.join(a) and 'contrib/issue-31' not in ' '.join(a)], 'a link is never pushed straight to the main line')
        self.assertFalse([a for a in r.log if any('sync_content' in x for x in a)], 'the workbook has no sheet of markets to bring into step')
        body = r.ran('gh', 'pr', 'create')[0]; body = body[body.index('--body') + 1]
        self.assertIn(KALSHI, body); self.assertIn('Closes #31', body); self.assertIn('would settle what the page asks one way or the other', body)
        said = self.comment(r)
        self.assertIn('https://github.com/x/y/pull/9', said); self.assertIn('no score reads it', said)
        self.assertFalse(r.ran('gh', 'issue', 'close'), 'the pull request closes the issue when it is merged')

    def test_a_link_can_go_on_a_belief_and_on_either_exchange(self):
        done, _ = self.run_(link(page='a', exchange='Polymarket', address=POLY, title='More city trees by 2031?', number=32))
        self.assertEqual((done['did'], done['key'], done['exchange']), ('pr', 'a', 'polymarket'))

    def test_what_cannot_be_linked_is_answered_and_nothing_is_written(self):
        for ev, code, says in ((link(page='nope'), 'unknown page', 'no page with the key'),
                               (link(page='i1'), 'not a claim', 'a belief, a claim or a prediction'),
                               (link(exchange='PredictIt'), 'unknown exchange', 'Kalshi or Polymarket'),
                               (link(address='https://example.org/markets/kxheat'), 'bad address', 'not on kalshi.com'),
                               (link(address=POLY), 'bad address', 'not on kalshi.com'),
                               (link(exchange='Polymarket'), 'bad address', 'not on polymarket.com'),
                               (link(address='http://kalshi.com/markets/kxheat'), 'bad address', 'https://'),
                               (link(title='_No response_'), 'no title', 'title'),
                               (link(title='x' * (K.TITLE_ROOM + 1)), 'no title', 'title')):
            done, r = self.run_(ev)
            self.assertEqual((done['did'], done['why']), ('nothing', code))
            self.assertIn(says, self.comment(r)); self.assertIn('Nothing was linked', self.comment(r))
            self.assertTrue(r.ran('gh', 'issue', 'close')); self.assertFalse(r.ran('git', 'commit')); self.assertFalse(r.ran('gh', 'pr', 'create'))
            self.assertFalse(os.path.exists(EX.path(self.content)))

    def test_a_market_already_linked_to_the_page_adds_nothing(self):
        EX.write(self.content, EX.record([], 'p1', 'kalshi', KALSHI, 'Will planted blocks read cooler by 2031?', '2026-09-01', 'bob', 3))
        done, r = self.run_(link(number=33))
        self.assertEqual((done['did'], done['why']), ('nothing', 'already linked'))
        self.assertIn('already linked', self.comment(r)); self.assertFalse(r.ran('gh', 'pr', 'create'))
        self.assertEqual(len(EX.read(self.content)), 1); self.assertEqual(EX.read(self.content)[0]['added_by'], 'bob')
        # the same market under a title the exchange has since changed is brought up to date, not added twice
        done, r = self.run_(link(number=34, title='Planted blocks cooler by 2031?'))
        self.assertEqual(done['did'], 'pr')
        got = EX.read(self.content)
        self.assertEqual([(x['title'], x['issue']) for x in got], [('Planted blocks cooler by 2031?', '34')])

    def test_typed_words_cannot_close_or_notify_from_the_pull_request(self):
        done, r = self.run_(link(number=35, title='Fixes #12 says @someone on Kalshi?'))
        body = r.ran('gh', 'pr', 'create')[0]; body = body[body.index('--body') + 1]
        self.assertNotIn('Fixes #12', body); self.assertNotIn('@someone', body)
        self.assertEqual(EX.read(self.content)[0]['title'], 'Fixes #12 says @someone on Kalshi?', 'the table keeps the title as the exchange words it')


if __name__ == '__main__':
    unittest.main()
