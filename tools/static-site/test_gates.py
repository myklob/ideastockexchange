"""Controls for the gates CI publishes behind.

Four commands stand between a bad change and the live site: the two authoring surfaces must agree, the claim
graph must have no loop, the engine must match the conformance numbers, and every internal link must resolve.
Each one is trusted because it has always passed, which is the weakest reason to trust anything. A gate nobody
has watched fail is a gate nobody has shown can fail.

So each test here breaks the thing the gate is for and asserts the gate says so. They are slow by the standards
of this suite, because three of them shell out, and they are worth it: an earlier version of this file reported
that the link check does not fire, which was wrong. The injection had renamed the output file as well as the
link, so the link resolved. The gate was fine; the control was broken. That is the failure mode these tests are
here to prevent, and it is a good reason to write the injection carefully and then read the message the gate
prints rather than only its exit code.
"""
import io, os, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ise_tables as IT


def _copy():
    d = tempfile.mkdtemp(prefix='gate-')
    shutil.copytree(HERE, d, dirs_exist_ok=True)
    return d


def _run(work, *args):
    # the limit ends a command that hangs. It is no measure of speed: one run on GitHub takes twice as long as the next.
    r = subprocess.run([sys.executable] + list(args), cwd=work, capture_output=True, text=True, timeout=900)
    return r.returncode, (r.stdout + r.stderr)


class TestTheGatesFailWhenTheyShould(unittest.TestCase):

    def setUp(self):
        self.work = _copy()

    def tearDown(self):
        shutil.rmtree(self.work, ignore_errors=True)

    def test_the_sync_gate_catches_a_csv_the_workbook_does_not_have(self):
        """The CSVs are the record a person reviews. If they drift from the workbook, the diff a reviewer reads
        is not the change that shipped."""
        content = os.path.join(self.work, 'content')
        pages, edges = IT.read_csv(content)
        pages[3]['text'] = (pages[3].get('text') or '') + ' AN EDIT THE WORKBOOK DOES NOT HAVE'
        IT.write_csv(pages, edges, content)
        code, out = _run(self.work, 'sync_content.py', '--check')
        self.assertNotEqual(code, 0, 'the sync gate passed on two surfaces that disagree')
        self.assertIn('disagree', out)
        self.assertIn('AN EDIT THE WORKBOOK DOES NOT HAVE', out, 'it does not show what differs')
        self.assertIn('sync_content.py', out, 'it does not say how to fix it')

    def test_the_cycle_gate_catches_a_loop_in_the_content(self):
        """The scorer raises on a loop part way through a build. This is the same answer in one line, first."""
        content = os.path.join(self.work, 'content')
        pages, edges = IT.read_csv(content)
        a = pages[0]['key']
        b = next(e['claim'] for e in edges if e['page'] == a and e.get('claim'))
        edges.append({'page': b, 'section': 'argument', 'side': 'agree', 'claim': a})
        IT.write_csv(pages, edges, content)
        code, out = _run(self.work, 'integrity.py', 'content')
        self.assertNotEqual(code, 0, 'the cycle gate passed on a corpus with a loop')
        self.assertIn('circular argument', out)
        self.assertIn(a, out, 'it does not name the loop')

    def test_the_place_gate_catches_a_merge_that_moves_entries(self):
        content, before = os.path.join(self.work, 'content'), os.path.join(self.work, 'before.csv')
        shutil.copy(os.path.join(content, 'edges.csv'), before); pages, edges = IT.read_csv(content)
        new = {'page': pages[0]['key'], 'section': 'argument', 'side': 'agree', 'text': 'A reason this branch adds.'}
        IT.write_csv(pages, edges + [new], content); code, out = _run(self.work, 'integrity.py', 'content', 'before.csv')
        self.assertEqual(code, 0, out); self.assertIn(f'every one of the {len(edges)} entries', out)
        IT.write_csv(pages, edges[:5] + [new] + edges[5:], content); code, out = _run(self.work, 'integrity.py', 'content', 'before.csv')
        self.assertNotEqual(code, 0, 'the gate passed on tables whose entries had moved')
        self.assertIn('entry 6 is entry 7 here', out, 'it does not name the first one'); self.assertIn('put the ones this branch adds after them', out, 'it does not say how to fix it')

    def test_a_pull_request_is_held_to_the_table_it_is_merged_into(self):
        with io.open(os.path.join(HERE, '..', '..', '.github', 'workflows', 'check.yml'), encoding='utf-8') as fh: wf = fh.read()
        self.assertIn('fetch-depth: 2', wf, 'the version it is merged into is not there to compare with')
        self.assertRegex(wf, r'git show HEAD\^1:tools/static-site/content/edges\.csv > "\$RUNNER_TEMP/before\.csv"\n +python3 tools/static-site/integrity\.py tools/static-site/content "\$RUNNER_TEMP/before\.csv"')

    def test_the_conformance_gate_catches_a_changed_rule(self):
        """A deliberate rule change arrives as a reviewed diff in expected.json. An accidental one has to
        arrive as a failure, naming every number that moved."""
        p = os.path.join(self.work, 'evidence.py')
        s = io.open(p, encoding='utf-8').read()
        self.assertIn('REP_CAP = 2.0', s, 'the constant this test changes has been renamed')
        io.open(p, 'w', encoding='utf-8').write(s.replace('REP_CAP = 2.0', 'REP_CAP = 3.0', 1))
        code, out = _run(self.work, 'conformance.py', '--check')
        self.assertNotEqual(code, 0, 'the conformance gate passed on a changed rule')
        self.assertIn('DOES NOT CONFORM', out)
        self.assertIn('expected', out, 'it does not say what the number should have been')

    def test_the_link_gate_catches_a_href_that_resolves_to_nothing(self):
        """Rule 5 of the belief-page rules is no broken links, and CI greps the build for a count of zero.

        The injection has to break the link and not the filename. Changing `href` alone renames the output too,
        so the link resolves and the gate looks broken when it is not; an earlier version of this test did
        exactly that and reported a defect that did not exist.

        A link can also name a part of a page that is there. If the part is missing, the browser opens the page at
        its top and reports nothing, so the second link is one only this gate can catch.

        The site is one of two claims. The gate reads it as it reads the whole, which CI builds beside this suite, and
        building the whole here once more took minutes, more with every page added, until it ran out of time."""
        small, out_dir = os.path.join(self.work, 'small'), os.path.join(self.work, 'out'); os.makedirs(small)
        IT.write_csv([dict(key='b', kind='belief', text='Cities should plant more street trees.', topic='t'),
                      dict(key='r', kind='claim', text='Trees cool the streets beneath them.', parent='b')],
                     [dict(page='b', section='argument', side='agree', claim='r')], small,
                     topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='')])
        code, out = _run(self.work, 'render_site.py', 'small/', out_dir)
        self.assertEqual(code, 0, out[-500:])
        self.assertIn('broken internal links: 0', out, 'this site has a dead link before one is planted, so the gate would speak up whatever is done here')
        p = os.path.join(self.work, 'render_site.py')
        s = io.open(p, encoding='utf-8').read()
        anchor = """    return re.sub(r'<th(?=[\\s>])(?![^>]*scope=)', '<th scope="col"', markup)"""
        self.assertIn(anchor, s, 'the per-page finalizer this test injects into has moved')
        io.open(p, 'w', encoding='utf-8').write(s.replace(
            anchor,
            """    markup = markup.replace('</main>', '<a href="never-written.html">x</a><a href="#never-written">y</a></main>', 1)\n"""
            + anchor, 1))
        code, out = _run(self.work, 'render_site.py', 'small/', out_dir)
        self.assertEqual(code, 0, out[-500:])
        self.assertNotIn('broken internal links: 0', out, 'the link gate passed on a link to nothing')
        self.assertIn('never-written.html', out, 'it does not name the link it could not resolve')
        self.assertIn("'#never-written'", out, 'it passed a link to a part of a page that is not there')


class TestEveryTestInThisDirectoryActuallyRuns(unittest.TestCase):
    """CI discovers tests by importing each module, so a `unittest.main()` left in the middle of a file runs
    nothing there but is invisible. Running that same file directly stops at the guard, so every class below
    it is silently skipped, and the file reports OK. That happened here: nine classes in test_render.py and
    twelve more across five other files went unrun by anyone who checked their work locally before pushing.
    The guard belongs at the end of the file or nowhere."""

    def test_no_main_guard_has_test_classes_below_it(self):
        import glob, re
        bad = []
        for path in sorted(glob.glob(os.path.join(HERE, 'test_*.py'))):
            with open(path, encoding='utf-8') as fh: src = fh.read()
            m = re.search(r"^if __name__ == '__main__':", src, re.M)
            if not m: continue
            hidden = re.findall(r'^class (\w+)', src[m.end():], re.M)
            if hidden: bad.append(f'{os.path.basename(path)} hides {", ".join(hidden)}')
        self.assertEqual(bad, [], 'a main guard sits above test classes, which never run when the file is '
                                  'executed directly:\n  ' + '\n  '.join(bad))

    def test_a_helper_in_a_folder_is_imported_by_the_folders_name(self):
        """Four folders here hold an apply.py and three a batches.py. A bare `import apply` takes whichever folder a test
        reached first, so running every test in one process gave test_kialo the helpers of test_atomic: 59 tests failed
        there and passed in run_tests.py, which gives each file a process of its own."""
        import ast, glob
        folders = [os.path.dirname(p) for p in glob.glob(os.path.join(HERE, '*', '__init__.py'))]
        inside = [p for d in folders for p in glob.glob(os.path.join(d, '*.py'))]
        stem = lambda p: os.path.basename(p)[:-3]
        helpers = {stem(p) for p in inside} - {stem(p) for p in glob.glob(os.path.join(HERE, '*.py'))} - {'__init__'}
        self.assertIn('apply', helpers)
        bad = []
        for path in sorted(glob.glob(os.path.join(HERE, 'test_*.py')) + inside):
            with open(path, encoding='utf-8') as fh: tree = ast.parse(fh.read())
            for n in ast.walk(tree):
                names = ([x.name for x in n.names] if isinstance(n, ast.Import) else
                         [n.module or ''] if isinstance(n, ast.ImportFrom) and not n.level else [])
                bad += [f'{os.path.relpath(path, HERE)}:{n.lineno} imports {x}' for x in names if x.split('.')[0] in helpers]
        self.assertEqual(bad, [], 'write `from <folder> import <helper>`, because another folder can hold a helper of '
                                  'the same name:\n  ' + '\n  '.join(bad))


if __name__ == '__main__':
    unittest.main(verbosity=2)
