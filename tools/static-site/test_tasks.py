"""Tests for the list of remaining development tasks (tasks.csv, shown as tasks.html).

The owner, December 2026: "Lets have a list of 'remaining development tasks'", kept where a session with spare
capacity can always find work. The file is the list; the page shows it in plain words and leaves out the column that
says where a session starts.
"""
import csv, html, os, re, shutil, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ise_tables as IT
import render_site as RS
from test_engagement import tables


class TheFile(unittest.TestCase):
    def setUp(self): self.rows = RS.read_tasks()

    def test_every_task_says_what_why_and_where_to_start(self):
        self.assertTrue(self.rows, 'the list is empty or missing')
        for r in self.rows:
            for col in ('task', 'why', 'needs', 'start'):
                self.assertTrue(r[col].strip(), f'{r["task"][:50]!r} has no {col}')
            self.assertTrue(r['task'].endswith('.'), r['task']); self.assertLess(len(r['task']), 220, r['task'])
            self.assertIn(r['state'], RS.TASK_STATES); self.assertIn(r['size'], RS.TASK_SIZES)
        self.assertEqual(len({r['task'] for r in self.rows}), len(self.rows), 'a task is listed twice')

    def test_what_a_visitor_reads_is_in_plain_words(self):
        """The owner does not program: the task, the reason and what it waits on name no file, no code and none of the
        engine's own words. Where a session starts is for the session and may."""
        for r in self.rows:
            shown = ' '.join(r[c] for c in ('task', 'why', 'needs', 'size', 'state'))
            self.assertNotRegex(shown, r'[\u2013\u2014]', 'a dash')
            self.assertNotRegex(shown, r'\.(py|js|csv|json|html|ts|md)\b|[a-z]_[a-z]|\(\)', f'{r["task"][:50]!r} names a file or code')
            self.assertNotRegex(shown.lower(), r'\b(rows?|corpus|readout|provenance|conformance|epistemic|heuristic|semantic)\b', r['task'][:50])
            self.assertNotRegex(r['start'], r'[\u2013\u2014]', 'a dash')

    def test_a_state_size_or_goal_nobody_defined_is_refused(self):
        d = tempfile.mkdtemp(prefix='tasks-')
        try:
            for bad in (dict(state='maybe'), dict(size='huge'), dict(why=''), dict(goal='fame')):
                row = dict(task='Build a thing.', why='It is missing.', needs='nothing', size='small', state='not started', goal='', start='here')
                row.update(bad)
                p = os.path.join(d, 't.csv')
                with open(p, 'w', newline='', encoding='utf-8') as fh:
                    w = csv.DictWriter(fh, RS.TASK_COLS); w.writeheader(); w.writerow(row)
                with self.assertRaises(ValueError): RS.read_tasks(p)
        finally: shutil.rmtree(d)


class ThePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = tempfile.mkdtemp(prefix='tasks-src-')
        pages, edges = tables()
        IT.write_csv(pages, edges, cls.src, topics=[])
        cls.out = tempfile.mkdtemp(prefix='tasks-out-')
        cls.site = os.path.join(cls.out, 's')
        cls.c, cls.broken = RS.build(cls.src, cls.site)
        def read(name):
            with open(os.path.join(cls.site, name), encoding='utf-8') as fh: return fh.read()
        cls.page, cls.about, cls.home = read('tasks.html'), read('about.html'), read('index.html')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.src); shutil.rmtree(cls.out)

    def test_the_page_lists_every_task_in_the_files_order(self):
        rows = RS.read_tasks()
        body = self.page[self.page.index('<tbody>'):self.page.index('</tbody>')]
        shown = [html.unescape(re.sub(r'<div\b.*', '', t, flags=re.S)) for t in re.findall(r'<td class="t">(.*?)</td>', body, re.S)]
        self.assertEqual(shown, [r['task'] for r in rows])
        text = html.unescape(re.sub(r'<[^>]+>', ' ', body)); whole = html.unescape(self.page)
        for r in rows:
            self.assertIn(r['why'], text)
            self.assertNotIn(r['start'][:60], whole, 'where a session starts is shown to the visitor')

    def test_it_is_headed_as_every_link_to_it_reads(self):
        t = RS.TASKS_TITLE
        self.assertEqual(t, 'Remaining development tasks')
        self.assertIn(f'<h1>{t}</h1>', self.page); self.assertIn(f'<title>{t}</title>', self.page)
        for name, h in (('the site map', self.about), ('the home page', self.home)):
            self.assertRegex(h, rf'<a href="tasks\.html">{t}</a>', f'{name} does not link the list by its heading')
        self.assertEqual(self.broken, [])

    def test_the_list_comes_before_what_explains_it(self):
        self.assertLess(self.page.index('<table'), self.page.index('id="about"'))
        self.assertNotRegex(self.page[:self.page.index('<table')], r'<p class="deck">[^<]*\d', 'the line under the title counts the list')


if __name__ == '__main__':
    unittest.main()
