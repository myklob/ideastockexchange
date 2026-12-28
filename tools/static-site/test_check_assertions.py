"""The check that names assertions that never run, on a small folder of tests planted with some."""
import os, subprocess, sys, tempfile, textwrap, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import check_assertions as C

EVERY = """
    import unittest
    class A(unittest.TestCase):
        def test_all_of_it_runs(self):
            for x in [1]: self.assertEqual(x, 1)
            (self
                .assertTrue(x))
            with self.assertRaises(ValueError): raise ValueError
    """
SOME = """
    import unittest
    class B(unittest.TestCase):
        def test_half_of_it_runs(self):
            for x in []:
                self.assertTrue(x)
            y = 1
            if y == 2: self.assertEqual(y, 3)
            for z in []: self.assertIn(z, [])
            self.assertEqual(
                y, 1)
    """
WRONG = """
    import unittest
    class D(unittest.TestCase):
        def test_it_fails(self): self.assertEqual(1, 2)
    """


@unittest.skipIf(sys.version_info < (3, 12), 'the check needs Python 3.12')
class TestItNamesWhatNeverRan(unittest.TestCase):

    def said(self, **files):
        with tempfile.TemporaryDirectory() as d:
            for name, text in files.items():
                with open(os.path.join(d, name + '.py'), 'w') as fh: fh.write(textwrap.dedent(text).lstrip())
            r = subprocess.run([sys.executable, os.path.join(HERE, 'check_assertions.py'), d], capture_output=True, text=True, timeout=120)
        return r.returncode, r.stdout

    def test_a_skipped_assertion_is_named_whether_or_not_it_has_a_line_of_its_own(self):
        code, out = self.said(test_every=EVERY, test_some=SOME)
        self.assertEqual(code, 1); self.assertTrue(out.startswith('3 of 7 assertions never ran'), out)
        self.assertEqual([x.strip() for x in out.splitlines()[1:]], ['test_some.py:5  assertTrue in test_half_of_it_runs', 'test_some.py:7  assertEqual in test_half_of_it_runs',
                                                                     'test_some.py:8  assertIn in test_half_of_it_runs'])

    def test_a_suite_whose_assertions_all_run_passes_and_one_that_fails_is_not_asked(self):
        code, out = self.said(test_every=EVERY)
        self.assertEqual(code, 0, out); self.assertTrue(out.startswith('all 3 assertions ran. Ran 1 test in'), out)
        code, out = self.said(test_every=EVERY, test_wrong=WRONG)
        self.assertEqual(code, 1); self.assertIn('fix the suite before asking what it checked', out); self.assertNotIn('never ran', out)

    def test_the_whole_suite_is_run_by_the_script_that_runs_it_everywhere_else(self):
        """Every assertion of this folder is looked for, in the files run_tests.py runs."""
        import run_tests
        self.assertEqual(C.HERE, run_tests.HERE)
        self.assertEqual({os.path.basename(p)[:-3] for p, _, _ in C.assertions_in(HERE)}, {m for m in run_tests.modules()})


if __name__ == '__main__':
    unittest.main()
