"""The site carries the address it is published at, and reads a pasted address of either one as its own."""
import os, re, subprocess, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import address as A


class TestTheAddress(unittest.TestCase):
    def test_nothing_set_is_the_first_address(self):
        for v in (None, '', '  '): self.assertEqual(A.of(v), A.FIRST)

    def test_what_github_reports_becomes_the_address_of_the_belief_pages(self):
        for v in ('https://myklob.github.io/ideastockexchange', 'https://myklob.github.io/ideastockexchange/'):
            self.assertEqual(A.of(v), A.FIRST)
        for v in ('https://debate.ideastockexchange.org', 'http://debate.ideastockexchange.org', 'https://debate.ideastockexchange.org/'):
            self.assertEqual(A.of(v), A.OWN)

    def test_something_that_is_no_address_stops_the_build(self):
        for v in ('debate', 'ftp://x.org', 'https://x.org/" onload="', 'https://x.org/a b'):
            with self.assertRaises(SystemExit): A.of(v)

    def test_a_pasted_address_of_either_kind_names_its_page(self):
        import intake as K, outline_read as R
        for site in (A.FIRST, A.OWN):
            self.assertEqual(K.key_typed(site + 'p/some-page.html#arguments'), 'some-page')
            for at in (site, site.replace('https://', '')):
                m = re.fullmatch(R._SITE, at + 'p/some-page.txt')
                self.assertTrue(m, at); self.assertEqual(m.groups(), ('p', 'some-page'))
        for other in ('https://ideastockexchange.org/beliefs/p/some-page.html', 'https://example.org/beliefs/p/some-page.html'):
            self.assertEqual(K.key_typed(other), other)
            self.assertIsNone(re.fullmatch(R._SITE, other))

    def test_a_build_told_the_new_address_names_the_old_one_nowhere_it_is_shown(self):
        """Everything the builder holds that a page shows, in a process told the new address."""
        code = ("import render_site as RS, claim_types as CT, intake as K, address as A\n"
                "print(RS.PUBLIC, CT.SITE, K.SITE)\n"
                "for t in (RS.CSS, RS.OUTLINE_BRIEF, RS.OUTLINE_EXAMPLE): print(A.SHORT in t, 'github.io' in t)")
        r = subprocess.run([sys.executable, '-c', code], cwd=HERE, capture_output=True, text=True, timeout=300,
                           env=dict(os.environ, ISE_ADDRESS='http://debate.ideastockexchange.org'))
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertEqual(r.stdout.split('\n')[:4], [' '.join([A.OWN] * 3)] + ['True False'] * 3)

    def test_the_publish_step_passes_the_address_github_serves(self):
        with open(os.path.join(HERE, '..', '..', '.github', 'workflows', 'pages.yml'), encoding='utf-8') as fh: y = fh.read()
        self.assertRegex(y, r'id: pages\n\s+uses: actions/configure-pages')
        self.assertIn('ISE_ADDRESS: ${{ steps.pages.outputs.base_url }}', y)


if __name__ == '__main__':
    unittest.main()
