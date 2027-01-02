"""Tests for Forecasting (forecasting.py, forecast.js and forecast.html): a reader's own forecasts of the site's dated
predictions, scored once each is settled.

Four rules matter here. The score is the Brier score as the book gives it, and the Python and the script agree on it.
Only a forecast made before the answer was on the site is scored. A forecast never leaves the browser and no scorer reads
one. And the page says what it does, in one template, with the case for it argued on a belief's page and not in prose.

The arithmetic is forecast.js, so these tests run that file itself, under node.
"""
import ast, datetime, json, os, re, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import forecasting as F
import ise_tables as IT

JS = os.path.join(HERE, 'forecast.js')
TEXT = re.compile(r'<[^>]+>')
def plain(s): return re.sub(r'\s+', ' ', TEXT.sub(' ', s)).strip()


def node(code, **given):
    """Run a few lines of script against forecast.js; what they return comes back. `G` is what was given."""
    d = tempfile.mkdtemp(prefix='ise-forecast-')
    try:
        run, inp = os.path.join(d, 'run.js'), os.path.join(d, 'in.json')
        with open(inp, 'w', encoding='utf-8') as fh: json.dump(given, fh)
        with open(run, 'w', encoding='utf-8') as fh:
            fh.write('var P = require(process.argv[2]), G = JSON.parse(require("fs").readFileSync(process.argv[3], "utf8"));\n'
                     'function run() {' + code + '}\nprocess.stdout.write(JSON.stringify(run()));')
        r = subprocess.run(['node', run, JS, inp], capture_output=True, text=True, timeout=120)
        if r.returncode: raise AssertionError('node failed: ' + r.stderr[-2000:])
        return json.loads(r.stdout)
    finally: shutil.rmtree(d, ignore_errors=True)


def pred(key, state='open', due='2027-06-30', **more):
    return dict(dict(key=key, text=f'Prediction {key} happens.', belief='b', belief_text='A belief', side='true', due=due, how='the report', state=state), **more)


BANDS = [dict(low=a, high=b, name=n) for a, b, n in F.BANDS]


class TheScore(unittest.TestCase):
    def test_it_is_the_books_scale(self):
        self.assertEqual(F.brier(100, True), 0); self.assertEqual(F.brier(50, True), .5); self.assertEqual(F.brier(50, False), .5)
        self.assertEqual(F.brier(100, False), 2); self.assertAlmostEqual(F.brier(90, True), .02); self.assertAlmostEqual(F.brier(90, False), 1.62)

    def test_the_script_and_the_python_agree_on_every_forecast(self):
        got = node('var o = []; for (var p = 1; p < 100; p++) o.push([P.brier(p, true), P.brier(p, false)]); return o;')
        self.assertEqual(len(got), 99)
        for p, (yes, no) in enumerate(got, 1):
            self.assertAlmostEqual(yes, F.brier(p, True), places=12, msg=p); self.assertAlmostEqual(no, F.brier(p, False), places=12, msg=p)

    def test_a_surer_forecast_scores_better_when_right_and_worse_when_wrong(self):
        right = [F.brier(p, True) for p in range(1, 100)]; wrong = [F.brier(p, False) for p in range(1, 100)]
        self.assertEqual(right, sorted(right, reverse=True)); self.assertEqual(wrong, sorted(wrong))


class TheForecasts(unittest.TestCase):
    def test_a_day_holds_one_forecast_and_every_other_change_is_kept(self):
        got = node('var d = P.fresh(); P.put(d, G.p, 60, "2027-01-02"); P.put(d, G.p, 70, "2027-01-02"); P.put(d, G.p, 55, "2027-02-01");'
                   'return [d.forecasts.a, P.latest(d, "a"), P.latest(d, "zz")];', p=pred('a'))
        self.assertEqual(got, [[dict(p=70, day='2027-01-02'), dict(p=55, day='2027-02-01')], dict(p=55, day='2027-02-01'), None])

    def test_only_a_whole_percent_from_1_to_99_on_an_open_prediction_is_taken(self):
        got = node('function t(p, x, day) { try { P.put(P.fresh(), p, x, day); return "taken"; } catch (e) { return e.message; } }'
                   'return [t(G.open, 0, "2027-01-02"), t(G.open, 100, "2027-01-02"), t(G.open, 62.5, "2027-01-02"), t(G.open, "60", "2027-01-02"),'
                   't(G.open, 1, "2027-01-02"), t(G.open, 99, "2027-06-30"), t(G.open, 50, "2027-07-01"), t(G.waiting, 50, "2027-01-02"), t(G.done, 50, "2027-01-02")];',
                   open=pred('a'), waiting=pred('w', 'waiting'), done=pred('s', 'settled', happened=True))
        self.assertEqual(got[4:6], ['taken', 'taken'])
        for said in got[:4]: self.assertIn('whole number from 1 to 99', said)
        for said in got[6:]: self.assertIn('no longer takes a forecast', said)

    def test_a_forecast_made_once_the_answer_was_on_the_site_is_not_scored(self):
        doc = dict(version=1, forecasts=dict(a=[dict(p=30, day='2027-01-02'), dict(p=60, day='2027-03-01'), dict(p=99, day='2027-03-10'), dict(p=98, day='2027-07-04')],
                                             late=[dict(p=99, day='2027-07-01')]))
        got = node('var d = P.read(G.doc); return [P.counted(d, G.a), P.counted(d, G.b), P.counted(d, G.late), P.counted(d, G.none)];', doc=doc,
                   a=pred('a', 'settled', happened=True, recorded='2027-03-10'), b=pred('a', 'settled', happened=True),
                   late=pred('late', 'settled', happened=True), none=pred('none', 'settled', happened=True))
        self.assertEqual(got[0], dict(p=60, day='2027-03-01'), 'the forecast of the day the result was filed is left out')
        self.assertEqual(got[1], dict(p=99, day='2027-03-10'), 'with no day for the record, the last one up to the day it fell due')
        self.assertEqual(got[2:], [None, None])

    def test_the_record_scores_each_settled_forecast_and_groups_them_by_how_sure(self):
        preds = [pred('a', 'settled', happened=True), pred('b', 'settled', happened=False), pred('c', 'settled', happened=True),
                 pred('d', 'open'), pred('e', 'waiting'), pred('f', 'settled', happened=True)]
        doc = dict(version=1, forecasts={k: [dict(p=p, day='2027-01-02')] for k, p in (('a', 90), ('b', 85), ('c', 10), ('d', 50), ('e', 50))})
        r = node('return P.record(P.read(G.doc), G.data);', doc=doc, data=dict(bands=BANDS, predictions=preds))
        self.assertEqual([x['key'] for x in r['rows']], ['a', 'b', 'c'], 'open, waiting and never forecast are left out')
        want = [F.brier(90, True), F.brier(85, False), F.brier(10, True)]
        for x, w in zip(r['rows'], want): self.assertAlmostEqual(x['score'], w)
        self.assertAlmostEqual(r['mean'], sum(want) / 3)
        self.assertEqual([(b['name'], b['forecasts'], b['came_true']) for b in r['bands']], [('Under 20%', 1, 1), ('80% and over', 2, 1)])
        empty = node('return P.record(P.fresh(), G.data);', data=dict(bands=BANDS, predictions=preds))
        self.assertEqual(empty, dict(rows=[], mean=None, bands=[]))

    def test_every_percent_falls_in_one_band(self):
        for p in range(1, 100): self.assertEqual(sum(1 for a, b, _ in F.BANDS if a <= p < b), 1, p)

    def test_a_saved_file_is_read_back_clean(self):
        raw = dict(version=1, junk=1, forecasts={'a': [dict(p=70, day='2027-02-01', x=1), dict(p=60, day='2027-01-02'), dict(p=0, day='2027-01-03'),
                                                       dict(p=50, day='soon'), 'no'], 'bad key!': [dict(p=50, day='2027-01-02')], 'b': 'no', 'c': []})
        got = node('var o = []; o.push(P.read(G.raw)); [null, {version: 1}, {version: 2, forecasts: {}}, {forecasts: {}}].forEach(function (x) {'
                   'try { P.read(x); o.push("read"); } catch (e) { o.push(e.message); } }); return o;', raw=raw)
        self.assertEqual(got[0], dict(version=1, forecasts=dict(a=[dict(p=60, day='2027-01-02'), dict(p=70, day='2027-02-01')])))
        self.assertIn('later version', got[3])
        for said in (got[1], got[2], got[4]): self.assertIn('not a file of forecasts', said)


def row(key, due, outcome=None, **more):
    return dict(dict(key=key, text=f'Prediction {key} happens.', belief='b', belief_text='A belief', side='true',
                     due=due and datetime.date.fromisoformat(due), how='the report', outcome=outcome, recorded=None), **more)


class TheFile(unittest.TestCase):
    TODAY = datetime.date(2027, 1, 2)

    def test_each_prediction_is_open_waiting_or_settled(self):
        rows = [row('later', '2027-12-31'), row('today', '2027-01-02'), row('overdue', '2026-12-31'), row('unclear', '2027-12-31', 'recorded, still unclear'),
                row('yes', '2026-06-30', 'came true', recorded='2026-07-04'), row('no', '2027-06-30', 'did not'), row('undated', None),
                row('later', '2027-12-31', belief='other')]
        d = F.as_json(rows, self.TODAY, 'abc')
        got = {p['key']: p for p in d['predictions']}
        self.assertEqual({k: p['state'] for k, p in got.items()}, dict(later='open', today='open', overdue='waiting', unclear='waiting', yes='settled', no='settled'))
        self.assertEqual((got['yes']['happened'], got['no']['happened'], got['yes']['recorded']), (True, False, '2026-07-04'))
        self.assertNotIn('happened', got['later']); self.assertNotIn('recorded', got['no'])
        self.assertEqual(got['later']['belief'], 'b', 'a prediction listed under two beliefs is given once, under the first')
        self.assertEqual([p['key'] for p in d['predictions']], ['today', 'later', 'overdue', 'unclear', 'yes', 'no'], 'open ones first, the soonest first')
        self.assertEqual((d['version'], d['as_of'], d['built_from'], d['settled']), (F.VERSION, '2027-01-02', 'abc', dict(count=2, came_true=1)))
        self.assertEqual([(b['low'], b['high'], b['name']) for b in d['bands']], F.BANDS)


class TestNothingComesBack(unittest.TestCase):
    SCORERS = ('score_reference', 'evidence', 'confidence', 'tally', 'sensitivity', 'reasonrank', 'similarity', 'integrity', 'conformance', 'outcome',
               'market', 'marks', 'score_rules', 'ise_tables', 'engagement', 'views', 'predictions', 'publish', 'intake', 'wars', 'site_api', 'history')

    @staticmethod
    def imports(name):
        with open(os.path.join(HERE, name + '.py'), encoding='utf-8') as fh: tree = ast.parse(fh.read())
        return ({a.name.split('.')[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
                | {(n.module or '').split('.')[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)})

    def test_no_scorer_reads_a_forecast(self):
        for name in self.SCORERS: self.assertNotIn('forecasting', self.imports(name), f'{name}.py reads the module a reader\'s forecasts are made from')

    def test_the_module_reads_nothing_of_the_sites(self):
        mine = {f[:-3] for f in os.listdir(HERE) if f.endswith('.py')}
        self.assertEqual(self.imports('forecasting') & mine, set())

    def test_the_page_sends_nothing(self):
        with open(JS, encoding='utf-8') as fh: src = fh.read()
        self.assertNotRegex(src, r'XMLHttpRequest|sendBeacon|WebSocket|EventSource|\.cookie|new Image|https?://|method:')
        self.assertEqual(re.findall(r"fetch\(('[^']*')", src), ["'data/forecasts.json'"], 'the page asks for its own one file')
        self.assertNotRegex(src, r'innerHTML|insertAdjacentHTML|document\.write|\beval\(', 'words from a file are set as text')


class TheSteps(unittest.TestCase):
    def test_there_are_ten_and_each_names_where_it_is_done(self):
        self.assertEqual(len(F.STEPS), 10)
        for step, here, links in F.STEPS:
            self.assertTrue(step and here.endswith('.') and links, step)
            for h, t in links: self.assertTrue(t and (h.startswith('#') or h.startswith('https://') or re.match(r'[a-z]+\.html(#[a-z-]+)?$', h)), h)

    def test_they_state_facts_in_plain_words_and_call_nothing_strong(self):
        for step, here, _ in F.STEPS:
            said = plain(step + ' ' + here)
            self.assertNotRegex(said, r'[\u2013\u2014]', step)
            self.assertNotRegex(said.lower(), r'\b(rows?|corpus|readout|provenance|epistemic|heuristic|strong|stronger|strongest|best|better|superior)\b', step)


class TestThePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import render_site as RS
        from test_outcome import tables, TOPIC
        from test_market import built_on
        pages, edges = tables([('p1', 'agree', 'record')])
        pages += [dict(key='p4', kind='claim', text='The city will open a second tree nursery.', parent='b'),
                  dict(key='p5', kind='claim', text='The city will hire a second arborist.', parent='b'),
                  dict(key=F.CASE, kind='belief', text='A site of scored arguments should be used to forecast real events.', topic='t')]
        edges += [dict(page='b', section='prediction', side='agree', claim='p4', deadline='By December 31, 2027; the parks report'),
                  dict(page='b', section='prediction', side='agree', claim='p5')]
        cls.src, cls.out = tempfile.mkdtemp(prefix='forecast-src-'), tempfile.mkdtemp(prefix='forecast-out-')
        cls.site = os.path.join(cls.out, 's')
        IT.write_csv(pages, edges, cls.src, topics=TOPIC)
        cls.c, cls.broken = built_on('2027-01-02', cls.src, cls.site); cls.RS = RS
        cls.page = cls.read(F.PAGE)
        cls.data = json.loads(cls.read(*F.DATA.split('/')))

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.src); shutil.rmtree(cls.out)

    @classmethod
    def read(cls, *at):
        with open(os.path.join(cls.site, *at), encoding='utf-8') as fh: return fh.read()

    def test_no_link_is_broken(self): self.assertEqual(self.broken, [])

    def test_the_file_holds_every_dated_prediction_and_what_happened(self):
        got = {p['key']: p for p in self.data['predictions']}
        self.assertEqual({k: p['state'] for k, p in got.items()}, dict(p1='settled', p2='waiting', p4='open'), 'the one with no date is left out')
        self.assertIs(got['p1']['happened'], True)
        self.assertEqual((got['p4']['due'], got['p4']['belief'], got['p4']['side'], got['p4']['how']), ('2027-12-31', 'b', 'true', 'The parks report'))
        self.assertEqual((got['p2']['side'], self.data['as_of'], self.data['settled']), ('false', '2027-01-02', dict(count=1, came_true=1)))
        for p in got.values():
            self.assertTrue(os.path.exists(os.path.join(self.site, 'p', p['key'] + '.html')), 'the script links each prediction by its key')
            self.assertTrue(os.path.exists(os.path.join(self.site, 'p', p['belief'] + '.html')))

    def test_the_script_scores_the_file_the_build_wrote(self):
        doc = dict(version=1, forecasts=dict(p1=[dict(p=80, day='2026-06-01')], p4=[dict(p=40, day='2027-01-02')]))
        r = node('return P.record(P.read(G.doc), G.data);', doc=doc, data=self.data)
        self.assertEqual([(x['key'], x['p'], x['happened']) for x in r['rows']], [('p1', 80, True)])
        self.assertAlmostEqual(r['mean'], F.brier(80, True))

    def test_every_part_the_script_fills_is_on_the_page(self):
        with open(JS, encoding='utf-8') as fh: src = fh.read()
        ids = set(re.findall(r"\$\('([\w-]+)'\)", src)); here = set(re.findall(r'\bid="([\w-]+)"', self.page))
        self.assertGreater(len(ids), 10); self.assertEqual(ids - here, set())
        self.assertIn('<noscript>', self.page); self.assertIn('src="forecast.js"', self.page)
        self.assertEqual(self.read('forecast.js'), src)

    def test_the_page_is_one_template_with_the_ten_steps_and_no_table_waiting_to_be_filled(self):
        self.assertEqual(re.findall(r'<h1[^>]*>(.*?)</h1>', self.page), [F.TITLE])
        tables = re.findall(r'<table\b.*?</table>', self.page, re.S)
        self.assertEqual(len(tables), 1, 'the lists are drawn by the script once there is something in them')
        self.assertEqual(tables[0].count('<tr'), len(F.STEPS))
        for step, _, _ in F.STEPS: self.assertIn(step, self.page)
        for sec in ('waiting', 'record'): self.assertRegex(self.page, rf'<section id="{sec}" hidden>', 'a part with nothing in it is not shown')
        self.assertNotIn('<main', self.page.split('<main', 1)[1], 'one main')

    def test_the_case_for_it_is_a_beliefs_page_and_not_prose(self):
        self.assertIn(f'href="p/{F.CASE}.html"', self.page)
        said = plain(self.page[:self.page.index('id="about"')])
        self.assertNotRegex(said, r'(?i)\b(2%|two percent|intelligence analysts|outperform)', 'what the book found is argued on a page, with its sources')
        self.assertNotRegex(plain(self.page).lower(), r'\bstrong(er|est)?\b')

    def test_a_reader_can_find_it_and_is_told_where_a_forecast_is_kept(self):
        for page in ('index.html', 'about.html', 'privacy.html', 'predictions.html'): self.assertIn(f'href="{F.PAGE}"', self.read(page), page)
        for page in ('index.html', 'about.html', 'predictions.html'):
            for words in re.findall(rf'<a href="{F.PAGE}"[^>]*>(.*?)</a>', self.read(page)): self.assertEqual(words, F.TITLE, page)
        about = plain(self.page[self.page.index('id="about"'):])
        for words in ('In this browser', 'combined with nobody else', 'changes no score', 'a truth score is not a forecast', 'before the day its result was recorded'):
            self.assertIn(words, about)
        self.assertIn('My forecasts', self.read('privacy.html'))

    def test_the_site_links_the_book_and_copies_none_of_its_wording(self):
        self.assertIn(f'href="{F.WORDING}"', self.page); self.assertIn(F.PRACTICE[0], self.page)
        self.assertIn('Tetlock', self.page); self.assertIn('reworded', self.page)


if __name__ == '__main__':
    unittest.main()
