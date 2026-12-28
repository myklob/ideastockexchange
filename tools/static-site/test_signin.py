"""Reader accounts: the settings file, the build with them on and off, the database's rules and the script a page loads.

The rules that matter most are the database's, because the page's key is public and anyone can call the database with
it: a private vote is in no count and no list, one reader cannot read or change another's, and deleting an account
removes everything. They are tested against a real PostgreSQL (signin_rig.py starts one and throws it away), loaded
with signin.sql as a project would be, and asked the way the data API asks. Where the machine has no PostgreSQL those
tests are skipped, except on the publishing runner, where a missing database fails them: rules that keep a vote
private must never go unchecked into a publish.

Votes move no score, so no scorer may read any of this; the last class holds that by each file's parsed imports.
"""
import ast, csv, datetime, io, json, os, re, shutil, subprocess, sys, tempfile, unittest, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import signin as SIGNIN
import signin_rig as RIG

JS = os.path.join(HERE, SIGNIN.SCRIPT)
PROJECT = 'https://abcdefghijklmnop.supabase.co'
PUBLIC = 'sb_publishable_0123456789abcdefghij'
ON = {'project': PROJECT, 'key': PUBLIC, 'signin': ['email', 'google'], 'age': 18}


def written(lines):
    d = tempfile.mkdtemp(prefix='ise-signin-')
    path = os.path.join(d, 'signin.csv')
    with open(path, 'w', encoding='utf-8', newline='') as fh: fh.write('kind,value\n' + ''.join(line + '\n' for line in lines))
    return d, path


def jwt(role):
    return '.'.join(RIG.b64(json.dumps(part).encode()) for part in ({'alg': 'HS256', 'typ': 'JWT'}, {'role': role, 'iss': 'supabase', 'ref': 'abcdefghijklmnop'})) + '.' + 'x' * 43


class TestTheSettingsFile(unittest.TestCase):
    """signin.csv decides whether the site has accounts at all. Its heading alone means it does not."""

    def read(self, lines):
        d, path = written(lines)
        self.addCleanup(shutil.rmtree, d, True)
        return SIGNIN.read(path)

    def test_a_heading_alone_or_no_file_is_no_accounts(self):
        self.assertEqual(self.read([]), SIGNIN.OFF)
        self.assertEqual(SIGNIN.read(os.path.join(HERE, 'no-such-folder', 'signin.csv')), SIGNIN.OFF)
        self.assertFalse(SIGNIN.on(SIGNIN.OFF))
        self.assertFalse(SIGNIN.on(None))

    def test_the_file_in_the_repository_reads(self):
        """Whatever the file holds today, it is a file the build can read, and its key is one a page may hold."""
        cfg = SIGNIN.read()
        self.assertEqual(sorted(cfg), ['age', 'key', 'project', 'signin'])
        self.assertEqual(bool(cfg['project']), SIGNIN.on(cfg), 'a project is named exactly when accounts are on')

    def test_a_project_a_key_and_a_way_in_switch_them_on(self):
        cfg = self.read([f'project,{PROJECT}', f'key,{PUBLIC}', 'signin,email', 'signin,google'])
        self.assertEqual(cfg, {'project': PROJECT, 'key': PUBLIC, 'signin': ['email', 'google'], 'age': 18})
        self.assertTrue(SIGNIN.on(cfg))
        self.assertEqual(SIGNIN.for_page(cfg), cfg)
        self.assertEqual(SIGNIN.host(cfg), 'abcdefghijklmnop.supabase.co')

    def test_it_is_read_as_a_spreadsheet_saves_it(self):
        d = tempfile.mkdtemp(prefix='ise-signin-'); self.addCleanup(shutil.rmtree, d, True)
        path = os.path.join(d, 'signin.csv')
        with open(path, 'w', encoding='utf-8-sig', newline='') as fh:
            fh.write(f'kind,value\r\n Project ,{PROJECT} \r\nKEY,{PUBLIC}\r\nSignin, Email\r\nsignin,email\r\nage,16\r\n,\r\n')
        self.assertEqual(SIGNIN.read(path), {'project': PROJECT, 'key': PUBLIC, 'signin': ['email'], 'age': 16})

    def test_a_secret_key_is_refused(self):
        """The page can hold only the public key. A secret one in the file would be published with the site."""
        for secret in ('sb_secret_0123456789abcdefghij', jwt('service_role'), jwt('supabase_admin')):
            with self.assertRaisesRegex(ValueError, 'secret key'): self.read([f'project,{PROJECT}', f'key,{secret}', 'signin,email'])
        self.assertTrue(SIGNIN.on(self.read([f'project,{PROJECT}', f'key,{jwt("anon")}', 'signin,email'])), 'the older public key is a token whose role is anon')

    def test_half_a_file_stops_the_build(self):
        """A page that says Sign in and cannot is worse than no accounts, so a file is whole or it is refused."""
        whole = [f'project,{PROJECT}', f'key,{PUBLIC}', 'signin,email']
        for i in range(len(whole)):
            with self.assertRaisesRegex(ValueError, 'one of them is missing'): self.read(whole[:i] + whole[i + 1:])
        self.assertEqual(self.read(['age,18']), SIGNIN.OFF, 'an age alone asks for nothing')

    def test_a_line_that_cannot_be_used_is_named(self):
        for line, says in (('project,http://abcd.supabase.co', 'https address'), ('project,https://abcd.supabase.co/rest/v1', 'https address'),
                           ('key,short', 'project key'), ('signin,password', 'a way to sign in'), ('age,12', '13 to 21'), ('age,old', '13 to 21'),
                           ('secret,abc', 'not')):
            with self.assertRaisesRegex(ValueError, 'line 2.*' + says): self.read([line])


class TestTheNightlyCount(unittest.TestCase):
    """All the repository keeps of the accounts: how many public votes each item has, with no name in it."""
    ROWS = [{'key': 'a-page', 'on': '', 'agree': 3, 'disagree': 1, 'latest': '2026-12-27'},
            {'key': 'a-reason', 'on': 'a-page', 'agree': 0, 'disagree': 2, 'latest': '2026-12-26'}]

    def test_only_what_a_page_could_show_is_kept(self):
        """The database is outside the repository, so its answer is read as a stranger's."""
        good = [['a-page', '', 3, 1, '2026-12-27'], ['a-reason', 'a-page', 0, 2, '2026-12-26']]
        bad = [['A Page', '', 1, 0, '2026-12-27'], ['a-page', '<b>', 1, 0, '2026-12-27'], ['a-page', '', -1, 0, '2026-12-27'], ['a-page', '', True, 0, '2026-12-27'],
               ['a-page', '', 1, 0, 'yesterday'], ['a-page', '', 0, 0, '2026-12-27'], ['a-page', '', '1', 0, '2026-12-27'], ['a-page', '', 1, 0], 'a-page', None,
               ['a-page', '', 1, 0, '2026-12-27', 'ann@example.org']]
        self.assertEqual(SIGNIN.clean(good + bad), sorted(self.ROWS, key=lambda d: (d['key'], d['on'])))
        self.assertEqual(SIGNIN.clean({'message': 'error'}), [])
        self.assertEqual(SIGNIN.clean(None), [])

    def test_the_file_reads_back_as_it_was_written_and_names_nobody(self):
        d = tempfile.mkdtemp(prefix='ise-signin-'); self.addCleanup(shutil.rmtree, d, True)
        self.assertEqual(SIGNIN.read_counts(d), [])
        self.assertFalse(SIGNIN.write_counts(d, []), 'nothing to count and no file: none is made')
        self.assertFalse(os.path.exists(os.path.join(d, SIGNIN.COUNTS)))
        self.assertTrue(SIGNIN.write_counts(d, self.ROWS))
        self.assertEqual(SIGNIN.read_counts(d), self.ROWS)
        self.assertFalse(SIGNIN.write_counts(d, self.ROWS), 'the same count again is no change, so the job commits nothing')
        with open(os.path.join(d, SIGNIN.COUNTS), encoding='utf-8') as fh: head = fh.readline().strip().split(',')
        self.assertEqual(head, ['key', 'on', 'agree', 'disagree', 'latest'], 'a column for a name or an account would end deleting for good')
        self.assertTrue(SIGNIN.write_counts(d, []), 'every public vote gone is a change')
        self.assertEqual(SIGNIN.read_counts(d), [])

    def test_the_nightly_job_asks_nobody_while_accounts_are_off(self):
        from unittest import mock
        d = tempfile.mkdtemp(prefix='ise-signin-'); self.addCleanup(shutil.rmtree, d, True)
        asked = []
        with mock.patch.object(SIGNIN, 'read', lambda: dict(SIGNIN.OFF)), mock.patch.object(SIGNIN, 'tally', lambda cfg, ids: asked.append(cfg) or []), mock.patch('sys.stdout', io.StringIO()):
            self.assertEqual(SIGNIN.main(['counts', d]), 0)
        self.assertEqual(asked, [])
        self.assertEqual(os.listdir(d), [])
        self.tables(d)
        rows = [dict(self.ROWS[0])]
        with mock.patch.object(SIGNIN, 'read', lambda: dict(ON)), mock.patch.object(SIGNIN, 'tally', lambda cfg, ids: asked.append((cfg, ids)) or rows), mock.patch('sys.stdout', io.StringIO()):
            self.assertEqual(SIGNIN.main(['counts', d]), 0)
        self.assertEqual(asked, [(ON, ['a-page', 'a-reason', 'a-reason a-page'])], 'asked about the pages the site has and the listings it draws, and nothing else')
        self.assertEqual(SIGNIN.read_counts(d), rows)
        with mock.patch('sys.stdout', io.StringIO()):
            self.assertEqual(SIGNIN.main(['count']), 2, 'anything else is answered with how to use it')

    def tables(self, d):
        """The two tables of a site with two pages, one of them listed on the other."""
        with open(os.path.join(d, 'pages.csv'), 'w', encoding='utf-8', newline='') as fh: fh.write('key,kind,text\r\na-page,belief,A page\r\na-reason,claim,A reason\r\n')
        with open(os.path.join(d, 'edges.csv'), 'w', encoding='utf-8', newline='') as fh: fh.write('page,section,side,claim\r\na-page,argument,agree,a-reason\r\na-page,argument,agree,\r\n')

    def test_a_vote_for_an_address_the_site_has_no_page_at_is_left_out(self):
        """Anybody with an account can vote on any address shaped like a page's. The count the repository keeps is of
        the site's own pages and listings: those are what the database is asked about, and a line for anything else
        is kept out even if it is answered."""
        from unittest import mock
        d = tempfile.mkdtemp(prefix='ise-signin-'); self.addCleanup(shutil.rmtree, d, True)
        self.tables(d)
        pages, listed = SIGNIN.known(d)
        self.assertEqual((pages, listed), ({'a-page', 'a-reason'}, {('a-reason', 'a-page')}))
        junk = [{'key': 'no-such-page', 'on': '', 'agree': 9, 'disagree': 0, 'latest': '2026-12-27'}, {'key': 'a-page', 'on': 'a-reason', 'agree': 9, 'disagree': 0, 'latest': '2026-12-27'},
                {'key': 'a-reason', 'on': 'no-such-page', 'agree': 9, 'disagree': 0, 'latest': '2026-12-27'}, {'key': 'a-page', 'on': 'a-page', 'agree': 9, 'disagree': 0, 'latest': '2026-12-27'}]
        self.assertEqual(SIGNIN.real(self.ROWS + junk, pages, listed), self.ROWS)
        with mock.patch.object(SIGNIN, 'read', lambda: dict(ON)), mock.patch.object(SIGNIN, 'tally', lambda cfg, ids: self.ROWS + junk), mock.patch('sys.stdout', io.StringIO()):
            self.assertEqual(SIGNIN.main(['counts', d]), 0)
        self.assertEqual(SIGNIN.read_counts(d), self.ROWS)
        empty = tempfile.mkdtemp(prefix='ise-signin-'); self.addCleanup(shutil.rmtree, empty, True)
        with mock.patch.object(SIGNIN, 'read', lambda: dict(ON)), mock.patch.object(SIGNIN, 'tally', lambda cfg, ids: self.ROWS), mock.patch('sys.stdout', io.StringIO()):
            with self.assertRaises(OSError, msg='with no tables to hold the count to, none is written'): SIGNIN.main(['counts', empty])
        self.assertEqual(os.listdir(empty), [])

    class Answer(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *a): return False

    def answers(self, body):
        """An opener that gives the same bytes to whoever asks, and keeps what each was asked."""
        asked = []
        def opener(req, timeout=None):
            asked.append(json.loads(req.data.decode())['ids'])
            return self.Answer(body if isinstance(body, bytes) else json.dumps(body).encode())
        opener.asked = asked
        return opener

    def test_the_count_is_asked_for_five_thousand_items_at_a_time(self):
        """The site asks about its own pages, in groups the database will answer for, and never for everything there
        is: the answer for everything was cut to the items with the most votes, and accounts voting on made-up
        addresses could fill it."""
        ids = [f'page-{n}' for n in range(SIGNIN.GROUP * 2 + 7)]
        asked = []
        def opener(req, timeout=None):
            group = json.loads(req.data.decode())['ids']
            asked.append(group)
            return self.Answer(json.dumps([[i, '', 1, 0, '2026-12-27'] for i in group[:2]]).encode())
        rows = SIGNIN.tally(ON, ids, opener)
        self.assertEqual([len(g) for g in asked], [SIGNIN.GROUP, SIGNIN.GROUP, 7])
        self.assertEqual(sum(asked, []), ids, 'every item asked about once')
        self.assertEqual(len(rows), 6)
        self.assertEqual(SIGNIN.tally(ON, [], opener), [], 'a site with no pages asks nothing')
        self.assertEqual(len(asked), 3)

    def test_an_answer_that_is_not_what_was_asked_for_stops_the_count(self):
        """Whatever the database says, the file from the night before stands unless the answer is a list of lines for
        the items asked about, each once. An empty object once emptied the file; a line repeated 260,000 times once
        made a file of 13 MB."""
        from unittest import mock
        good = [['a-page', '', 3, 1, '2026-12-27'], ['a-reason', 'a-page', 1, 0, '2026-12-26']]
        ids = ['a-page', 'a-reason a-page']
        self.assertEqual(len(SIGNIN.tally(ON, ids, self.answers(good))), 2)
        self.assertEqual(SIGNIN.tally(ON, ids, self.answers([])), [], 'no public vote on any of them is an answer')
        for what, body in (('an object', {}), ('nothing', None), ('a number', 7), ('a word', 'ok'), ('no bytes', b''), ('not JSON', b'<html>'),
                           ('bytes that are not text', b'\xff\xfe['), ('brackets without end', b'[' * 200000), ('a number with no end', b'[' + b'9' * 5000 + b']'),
                           ('a line twice', good + good[:1]), ('a line nobody asked for', good + [['other-page', '', 1, 0, '2026-12-27']]),
                           ('a listing nobody asked for', [['a-page', 'a-reason', 1, 0, '2026-12-27']])):
            with self.subTest(what):
                with self.assertRaisesRegex(ValueError, 'nothing was written'): SIGNIN.tally(ON, ids, self.answers(body))
        body = json.dumps(good).encode()
        with mock.patch.object(SIGNIN, 'MOST', len(body) - 1):
            with self.assertRaisesRegex(ValueError, 'nothing was written'): SIGNIN.tally(ON, ids, self.answers(body))
        self.assertGreaterEqual(SIGNIN.MOST, 1024 * 1024)
        d = tempfile.mkdtemp(prefix='ise-signin-'); self.addCleanup(shutil.rmtree, d, True)
        self.tables(d)
        SIGNIN.write_counts(d, self.ROWS)
        with mock.patch.object(SIGNIN, 'read', lambda: dict(ON)), mock.patch('urllib.request.urlopen', self.answers({})), mock.patch('sys.stdout', io.StringIO()):
            with self.assertRaises(ValueError): SIGNIN.main(['counts', d])
        self.assertEqual(SIGNIN.read_counts(d), self.ROWS, 'and what was there the night before is still there')

    def test_a_count_nobody_cast_and_a_day_there_never_was_are_left_out(self):
        today = datetime.datetime.now(datetime.timezone.utc).date()
        def kept(agree, day): return bool(SIGNIN.clean([['a-page', '', agree, 0, day]]))
        self.assertTrue(kept(3, '2026-12-27'))
        self.assertTrue(kept(SIGNIN.CEILING, today.isoformat()))
        self.assertFalse(kept(SIGNIN.CEILING + 1, '2026-12-27'), 'more votes than there are readers')
        self.assertFalse(kept(999999999, '2026-12-27'))
        for day in ('9999-99-99', '2026-02-30', '2026-13-01', '\u0662\u0660\u0662\u0666-\u0661\u0662-\u0662\u0667', '\uff12\uff10\uff12\uff16-\uff11\uff12-\uff12\uff17',
                    (today + datetime.timedelta(days=3)).isoformat(), '9999-12-31', '2026-12-27 ', '2026-12-27\n'):
            with self.subTest(day=day): self.assertFalse(kept(3, day))

    def test_a_count_for_a_page_that_is_gone_is_not_shown(self):
        rows = self.ROWS + [{'key': 'gone-page', 'on': '', 'agree': 1, 'disagree': 0, 'latest': '2026-12-01'}, {'key': 'a-reason', 'on': 'gone-page', 'agree': 1, 'disagree': 0, 'latest': '2026-12-01'}]
        v, r, when, github = SIGNIN.merged({}, {}, {}, rows, {'a-page', 'a-reason'})
        self.assertEqual((sorted(v), sorted(r)), (['a-page'], [('a-reason', 'a-page')]))

    def test_a_count_joins_the_votes_recorded_through_github(self):
        votes, rel, latest = {'a-page': {'agree': 1, 'disagree': 0}}, {('a-reason', 'a-page'): {'agree': 1, 'disagree': 0}}, {'a-page': ('2026-11-02', '17')}
        v, r, when, github = SIGNIN.merged(votes, rel, latest, self.ROWS + [{'key': 'new-page', 'on': '', 'agree': 1, 'disagree': 0, 'latest': '2026-12-01'}])
        self.assertEqual(v, {'a-page': {'agree': 4, 'disagree': 1}, 'new-page': {'agree': 1, 'disagree': 0}})
        self.assertEqual(r, {('a-reason', 'a-page'): {'agree': 1, 'disagree': 2}})
        self.assertEqual(when, {'a-page': ('2026-12-27', ''), 'new-page': ('2026-12-01', '')})
        self.assertEqual(github, {'a-page': {'agree': 1, 'disagree': 0}, 'a-reason a-page': {'agree': 1, 'disagree': 0}})
        self.assertEqual(votes, {'a-page': {'agree': 1, 'disagree': 0}}, 'what was handed in is left as it was')


class TestASiteWithAndWithoutAccounts(unittest.TestCase):
    """The same three pages built twice. Without accounts no page mentions one; with them, a page says only where the
    account script is, and everything a reader's account holds stays in the database."""

    @classmethod
    def setUpClass(cls):
        import ise_tables as IT, render_site as RS
        cls.RS = RS
        cls.root = tempfile.mkdtemp(prefix='ise-signin-site-')
        src = os.path.join(cls.root, 'src')
        pages = [dict(key='street-trees', kind='belief', text='Cities should plant more street trees.', topic='t'),
                 dict(key='trees-cool-streets', kind='claim', text='Trees cool the streets beneath them.', parent='street-trees'),
                 dict(key='trees-cost-money', kind='claim', text='Trees cost money to water and prune.', parent='street-trees')]
        edges = [dict(page='street-trees', section='argument', side='agree', claim='trees-cool-streets'),
                 dict(page='street-trees', section='argument', side='disagree', claim='trees-cost-money')]
        IT.write_csv(pages, edges, src, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='')])
        with open(os.path.join(src, 'votes.csv'), 'w', encoding='utf-8', newline='') as fh:
            w = csv.writer(fh, lineterminator='\n')
            w.writerows([['key', 'login', 'vote', 'issue', 'date', 'on'], ['street-trees', 'a-reader', 'agree', '7', '2026-11-02', ''],
                         ['trees-cool-streets', 'a-reader', 'agree', '8', '2026-11-03', 'street-trees']])
        SIGNIN.write_counts(src, [{'key': 'street-trees', 'on': '', 'agree': 2, 'disagree': 1, 'latest': '2026-12-27'},
                                  {'key': 'trees-cost-money', 'on': 'street-trees', 'agree': 0, 'disagree': 4, 'latest': '2026-12-26'}])
        cls.sites = {}
        for name, cfg in (('off', None), ('on', ON)):
            out = os.path.join(cls.root, name)
            c, broken = RS.build(src, out, signin=cfg)
            assert broken == [], broken
            cls.sites[name] = out
        cls.after = dict(RS.ACCT)
        RS.build(src, os.path.join(cls.root, 'again'))
        cls.reset = dict(RS.ACCT)

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.root, True)

    def files(self, name):
        out = set()
        for folder, _, names in os.walk(self.sites[name]):
            out |= {os.path.relpath(os.path.join(folder, f), self.sites[name]) for f in names}
        return out

    def page(self, name, path):
        with open(os.path.join(self.sites[name], path), encoding='utf-8') as fh: return fh.read()

    def pages(self, name):
        return {f: self.page(name, f) for f in self.files(name) if f.endswith('.html')}

    def test_without_accounts_no_page_knows_of_one(self):
        self.assertEqual(self.files('on') - self.files('off'), {SIGNIN.PAGE, SIGNIN.SCRIPT, 'data/' + SIGNIN.DATA})
        self.assertEqual(self.files('off') - self.files('on'), set())
        told = [f for f, h in self.pages('off').items() if 'data-acct' in h or SIGNIN.PAGE in h or SIGNIN.SCRIPT in h or 'data-g=' in h]
        self.assertEqual(told, [])
        self.assertNotIn('acct', self.page('off', 'ise.css'))
        self.assertIn('no accounts of its own', self.page('off', 'privacy.html'))
        self.assertIn('counted on GitHub', self.page('off', 'privacy.html'))

    def test_a_build_is_without_accounts_unless_it_is_told_of_a_project(self):
        """The setting is the build's and not the module's: a build after one with accounts has none again."""
        self.assertEqual(self.after, ON)
        self.assertEqual(self.reset, SIGNIN.OFF)
        with open(os.path.join(HERE, 'render_site.py'), encoding='utf-8') as fh: src = fh.read()
        self.assertIn("advertise=True, signin=SIGNIN.read())", src, 'the build that publishes is the one that reads signin.csv')

    def test_with_accounts_a_page_names_the_script_and_nothing_of_anybody(self):
        pages = self.pages('on')
        with_thumbs = [f for f, h in pages.items() if 'contribute.js' in h]
        self.assertGreater(len(with_thumbs), 3)
        for f in with_thumbs:
            self.assertRegex(pages[f], r'<script src="[^"]*contribute\.js" defer data-acct></script>', f)
        loads = sorted(f for f, h in pages.items() if 'account.js' in h)
        self.assertEqual(loads, [SIGNIN.PAGE], 'only the account page loads the account script itself; every other page leaves it to a reader who signs in')
        def text(f):
            with open(os.path.join(self.sites['on'], f), encoding='utf-8', errors='ignore') as fh: return fh.read()
        holds = sorted(f for f in self.files('on') if not f.endswith(('.png', '.ico', '.sqlite', '.xlsx', '.db')) and PUBLIC in text(f))
        self.assertEqual(holds, ['data/' + SIGNIN.DATA], 'the project and its key are written once')
        told = json.loads(self.page('on', 'data/' + SIGNIN.DATA))
        self.assertEqual(sorted(told), ['age', 'github', 'key', 'project', 'signin'])
        self.assertEqual({k: told[k] for k in ON}, ON)

    def test_the_play_money_accounts_keep_their_own_file(self):
        """data/accounts.json is the market's and the Android app reads it. The account script's settings once
        overwrote it in a trial build, which is why they are in a file of another name."""
        for name in ('off', 'on'):
            self.assertEqual(sorted(json.loads(self.page(name, 'data/accounts.json'))), ['accounts', 'built_from', 'built_on', 'holdings', 'start'], name)
        self.assertNotEqual(SIGNIN.DATA, 'accounts.json')

    def test_a_thumb_counts_both_kinds_of_vote_and_says_how_many_came_through_github(self):
        def thumbs(name):
            return re.findall(r'<a class="vote (up|down)"[^>]*?href="[^"]*?page=([a-z-]+)&amp;vote=\w+(?:&amp;on=([a-z-]+))?[^"]*"[^>]*?( data-g="\d+")?><span class="sr">[^<]*</span><span class="vc">(\d+)</span>',
                              self.page(name, 'p/street-trees.html'))
        off = {(way, key, on): n for way, key, on, g, n in thumbs('off')}
        on = {(way, key, on): (n, g.strip()) for way, key, on, g, n in thumbs('on')}
        self.assertEqual(set(off), set(on))
        self.assertEqual(off[('up', 'street-trees', '')], '1')
        self.assertEqual(on[('up', 'street-trees', '')], ('3', 'data-g="1"'), 'one through GitHub and two public votes from accounts')
        self.assertEqual(on[('down', 'street-trees', '')], ('1', ''), 'no attribute where nothing came through GitHub')
        self.assertEqual(on[('up', 'trees-cool-streets', 'street-trees')], ('1', 'data-g="1"'))
        self.assertEqual(on[('down', 'trees-cost-money', 'street-trees')], ('4', ''))
        self.assertEqual(off[('down', 'trees-cost-money', 'street-trees')], '0', 'without accounts the count file is not read')

    def test_who_voted_opens_the_sites_own_list(self):
        self.assertIn(f'href="../{SIGNIN.PAGE}?on=street-trees">see who voted</a>', self.page('on', 'p/street-trees.html'))
        self.assertIn('issues?q=label%3Avote', self.page('off', 'p/street-trees.html'))
        self.assertNotIn('issues?q=label%3Avote', self.page('on', 'p/street-trees.html'))

    def test_the_account_page_is_one_file_for_every_reader(self):
        page = self.page('on', SIGNIN.PAGE)
        self.assertIn('<div id="account-app" hidden></div>', page)
        self.assertIn(f'<script src="{SIGNIN.SCRIPT}" defer></script>', page)
        self.assertIn(f'<h1>{SIGNIN.TITLE}</h1>', page)
        self.assertEqual(page.count('<main'), 1)
        self.assertIn(f'<a href="{SIGNIN.PAGE}">{SIGNIN.TITLE}</a>', self.page('on', 'about.html'))
        with open(JS, encoding='utf-8') as fh: self.assertEqual(self.page('on', SIGNIN.SCRIPT), fh.read())

    def test_the_privacy_page_says_what_an_account_keeps(self):
        page = self.page('on', 'privacy.html')
        self.assertNotIn('no accounts of its own', page)
        self.assertIn('Nothing, unless you sign in.', page)
        for heading in ('What an account keeps', 'Who sees a vote', 'Where it is kept', 'Removing it', 'Signing in by email', 'Signing in with Google'):
            self.assertIn(f'<h3>{heading}</h3>', page)
        self.assertIn('id="accounts"', page)
        self.assertIn('abcdefghijklmnop.supabase.co', page)
        self.assertNotIn('Signing in with', self.privacy(['email']))
        self.assertNotIn('Signing in by email', self.privacy(['google']))

    def privacy(self, ways):
        return ' '.join(f'<h3>{n[0]}</h3>{n[1]}' for n in SIGNIN.privacy(dict(ON, signin=ways)))

    def test_the_guide_says_where_a_thumb_is_kept_either_way(self):
        self.assertIn('unless you sign in', self.page('on', 'reading.html'))
        self.assertIn('no server to send them to', self.page('off', 'reading.html'))
        self.assertNotIn('no server to send them to', self.page('on', 'reading.html'))

    def test_every_word_about_a_vote_says_what_a_reader_feels(self):
        """A vote says what feels true, never what is true, and the words the account script puts on a page keep to it."""
        with open(JS, encoding='utf-8') as fh: src = re.sub(r'/\*.*?\*/', '', fh.read(), flags=re.S)       # an apostrophe in a comment opens no words
        said = ' '.join(re.findall(r"'((?:[^'\\]|\\.)*)'", src))
        for wrong in ('is true', 'is false', 'voted true', 'voted false', 'correct'):
            self.assertNotIn(wrong, said)
        self.assertIn('A vote says what a person feels, and moves no score.', said)


class TestTheDatabaseKeepsAPrivateVotePrivate(unittest.TestCase):
    """signin.sql, loaded into a real PostgreSQL and asked as the data API asks it."""

    @classmethod
    def setUpClass(cls):
        if not RIG.bindir():
            if os.environ.get('GITHUB_ACTIONS'):
                raise AssertionError('PostgreSQL is not on this runner, so the rules that keep a private vote private were not checked')
            raise unittest.SkipTest('no PostgreSQL on this machine')
        cls.db = RIG.Postgres()
        cls.api = RIG.Api(cls.db)

    @classmethod
    def tearDownClass(cls):
        cls.api.stop()
        cls.db.stop()

    def reader(self, name=None, shows='public'):
        """A signed-in reader with an account, as (id, token)."""
        who = str(uuid.uuid4())
        self.db.user(who, who[:8] + '@secret.example')
        if name is not False:
            self.assertEqual(self.call('open_account', {'name': name or 'Reader ' + who[:8], 'shows': shows, 'of_age': True}, who)[0], 200)
        return who

    def call(self, fn, args=None, who=None):
        return self.api.call(fn, json.dumps(args or {}).encode(), 'Bearer ' + (RIG.mint(who) if who else RIG.KEY))

    def ok(self, fn, args=None, who=None):
        status, out = self.call(fn, args, who)
        self.assertEqual(status, 200, out)
        return out

    def refused(self, says, fn, args=None, who=None):
        status, out = self.call(fn, args, who)
        self.assertEqual((status, out['code']), (400, 'P0001'), out)
        self.assertRegex(out['message'], says)

    def taken(self, fn, args, who):
        """A name that is somebody else's is answered and not raised, so that the try stays counted."""
        out = self.ok(fn, args, who)
        self.assertEqual(out, {'refused': 'That name is taken. Choose another.'})

    def page(self):
        return 'page-' + uuid.uuid4().hex[:12]

    def minute(self, who, n):
        """Put the count of this reader's changes in the current minute at n."""
        self.db.run(f"insert into public.pace (account, minute, n) values ('{who}', date_trunc('minute', now()), {n}) "
                    "on conflict (account) do update set minute = excluded.minute, n = excluded.n, batches = 0")

    def this_minute(self, who):
        return self.db.run(f"select minute = date_trunc('minute', now()) from public.pace where account = '{who}'") == [['t']]

    def test_the_file_loads_twice(self):
        """A project is brought up to date by running the whole file again, as one change: there is no moment at which
        a table stands without its rules or the trigger that holds it to them."""
        self.db.load()
        self.assertEqual(self.db.run("select count(*) from pg_policies where schemaname = 'public'"), [['3']])
        self.assertEqual(self.db.run("select tgrelid::regclass::text, tgname from pg_trigger where not tgisinternal and tgrelid::regclass::text in ('account', 'vote', 'support') order by 1"),
                         [['account', 'named'], ['support', 'kept'], ['vote', 'kept']])
        with open(RIG.SQL, encoding='utf-8') as fh: sql = fh.read()
        statements = [line for line in sql.splitlines() if line and not line.startswith('--')]
        self.assertEqual((statements[0], statements[-1]), ('begin;', 'commit;'))
        self.assertEqual(sql.count('\nbegin;\n'), 1)

    def test_a_name_cannot_pass_for_another_readers(self):
        """A public vote is listed under a name, so a name that looks like somebody else's is a vote put in their
        mouth. A name is plain letters, and two that differ only in capitals, accents, spaces or marks, or in letters
        that are drawn alike, are one name."""
        ann, bob = self.reader(False), self.reader(False)
        tail = uuid.uuid4().hex[:6]
        name = 'Renee O-Brien ' + tail
        self.assertEqual(self.ok('open_account', {'name': name, 'shows': 'public', 'of_age': True}, ann)['name'], name)
        for alike in (name.lower(), name.replace('-', ' '), name.replace('Renee', 'Ren\u00e9e'), name.replace(' ', '_') + '.', name.replace('-', "'"),
                      name.replace('O-Brien', '0-Brien'), name.upper(), name.replace('Brien', 'BrIen')):
            self.minute(bob, 0)
            self.taken('open_account', {'name': alike, 'shows': 'public', 'of_age': True}, bob)
        for unseen in ('Ann\u200b Lee', 'Ann\u00a0Lee', 'Ann\u202eeeL', 'Ann Le\u0435', 'Ann Lee\u0301', '\u0410nn Lee', 'Ann\tLee', 'Ann\nLee', 'Ann\u2028Lee',
                       'Ann  Lee', ' ', '.Ann', '-Ann', 'Ann <b>', 'Ann & Lee', 'Ann "Lee"', 'A', 'Ann Lee \U0001F600', 'Ann/Lee', 'Ann@Lee',
                       'Ann.Lee', 'A.B. Lee', 'annlee.example', 'Ann.lee ' + tail):
            self.minute(bob, 0)
            self.refused('2 to 40 letters', 'open_account', {'name': unseen, 'shows': 'public', 'of_age': True}, bob)
        for theirs in ('Admin', 'admin.', 'Site Admin', 'The-Moderator', 'Moderator 7', 'Admin7', 'STAFF', 'Official', 'Support', 'Idea Stock Exchange', 'IdeaStockExchange.org',
                       'Mike Laub', 'mike.laub', 'M\u00efke Laub', 'myklob', 'Sysadmin', 'Anonymous', 'Nobody', 'Deleted', 'You', 'Private',
                       # spelled with letters that are drawn like the ones above, run together, or with a word beside them
                       'OfficiaI', 'AdminTeam', 'TheAdmin', 'WebAdmin', 'Administration', 'ModeratorBob', 'ModTeam', 'SupportTeam', 'SiteOwner', 'Maintainers',
                       'System', 'Root', 'Security', 'Webmaster', 'Helpdesk', 'ISE Team', 'ISE', 'ldea Stock Exchange', 'Idea St0ck Exchange', 'Mlke Laub',
                       'Mike Iaub', 'MykIob', 'myk1ob', 'M Laub', 'M. Laub', 'Anon', 'Everybody', 'DeletedAccount', 'Go to www.evil-example.com now', 'Adm1n', 'adrnin'):
            self.minute(bob, 0)
            self.refused('kept back|2 to 40 letters', 'open_account', {'name': theirs, 'shows': 'public', 'of_age': True}, bob)
        self.assertEqual(self.ok('me', None, bob), None, 'and none of those opened an account')
        for fine in ('Badminton Fan ' + tail, 'Stafford ' + tail, "D'Arcy_" + tail, 'Zo\u00eb ' + tail, 'Tom Laub ' + tail, 'Rooted ' + tail, 'Modest Mouse ' + tail,
                     'Teamster ' + tail, 'J. R. ' + tail, 'Dr. Okafor ' + tail):
            self.minute(ann, 0)
            self.assertEqual(self.ok('set_account', {'name': fine}, ann)['name'], fine, 'a word that only holds one of those is nobody\'s')
        self.refused('kept back', 'set_account', {'name': 'Moderator'}, ann)
        # the maintainer is given his name by the project's owner, in the project's own editor, where no reader is
        self.db.run(f"update public.account set name = 'Mike Laub' where id = '{ann}'")
        self.assertEqual(self.ok('me', None, ann)['name'], 'Mike Laub')
        self.assertEqual(self.ok('set_account', {'shows': 'private'}, ann)['name'], 'Mike Laub', 'and keeps it through a change to anything else')
        self.db.run(f"update public.account set name = 'Was Ann {tail}' where id = '{ann}'")

    def test_letters_that_are_drawn_alike_are_one_name(self):
        """A capital I, a small l and a 1; an O and a 0; rn and m; vv and w. Beside a Bill Miller nobody is BiII MiIIer."""
        tail = uuid.uuid4().hex[:6]
        letters = ''.join(c for c in tail if c.isalpha()) or 'q'
        ann, bob = self.reader(False), self.reader(False)
        for theirs, alike in (('Bill Miller', ('BiII MiIIer', 'Bi11 Mi11er', 'BILL MILLER', 'bill miller')), ('Olivia Moon', ('0livia Moon', 'OIivia Moon', 'Olivia M00n')),
                              ('William Burns', ('VVilliam Burns', 'vvilliam bums', 'Wi11iam Burns')), ('Morna Kern', ('Moma Kem', 'M0rna Kern'))):
            mine = f'{theirs} {letters}'
            self.minute(ann, 0)
            self.assertEqual(self.ok('set_account' if self.ok('me', None, ann) else 'open_account', {'name': mine, 'shows': 'public', 'of_age': True} if not self.ok('me', None, ann) else {'name': mine}, ann)['name'], mine)
            for other in alike:
                self.minute(bob, 0)
                self.taken('open_account', {'name': f'{other} {letters}', 'shows': 'public', 'of_age': True}, bob)
        self.assertEqual(self.db.run("select public.name_key('BiII MiIIer') = public.name_key('Bill Miller'), public.name_key('Ren\u00e9e') = public.name_key('renee'), "
                                     "public.name_key('Bill') = public.name_key('Bell')"), [['t', 't', 'f']])

    def test_a_reader_sets_a_name_and_a_choice_and_nothing_else_of_an_account(self):
        """And both through the two functions that count each try at a name. Written straight to the table, a refused
        try would undo its own count."""
        ann, bob = self.reader(), self.reader(False)
        for change in (f"update public.account set since = '2001-01-01' where id = '{ann}'", f"update public.account set of_age = false where id = '{ann}'",
                       f"update public.account set id = '{bob}' where id = '{ann}'", f"update public.account set name = 'Straight In {ann[:6]}' where id = '{ann}'",
                       f"update public.account set shows = 'private' where id = '{ann}'", f"delete from public.account where id = '{ann}'",
                       f"insert into public.account (id, name, shows, of_age) values ('{bob}', 'New Hand {bob[:6]}', 'public', true)",
                       f"insert into public.account (id, name, shows, of_age, since) values ('{bob}', 'Old Hand {bob[:6]}', 'public', true, '2001-01-01')"):
            with self.assertRaises(RIG.Refused, msg=change) as no: self.db.ask(change, ann if 'insert' not in change else bob)
            self.assertEqual(no.exception.code, '42501', change)
        self.assertEqual(self.ok('open_account', {'name': 'New Hand ' + bob[:6], 'shows': 'public', 'of_age': True}, bob)['shows'], 'public')
        self.assertEqual(self.db.run(f"select since > now() - interval '1 minute', of_age from public.account where id = '{bob}'"), [['t', 't']])
        self.assertEqual(self.ok('set_account', {'name': 'Newer Hand ' + bob[:6], 'shows': 'private'}, bob)['shows'], 'private')
        self.assertEqual(self.ok('me', None, bob)['name'], 'Newer Hand ' + bob[:6])
        self.assertEqual(self.db.ask(f"select name from public.account", bob), [['Newer Hand ' + bob[:6]]], 'a reader still reads their own account, and only theirs')

    def test_a_change_of_name_counts_toward_the_pace(self):
        """Or names could be tried by the hundred to learn which are taken."""
        ann = self.reader()
        for attempt in range(3):
            self.minute(ann, 59)
            sixtieth = self.call('set_account', {'name': 'Pace One ' + ann[:6]}, ann)
            next_one = self.call('set_account', {'name': 'Pace Two ' + ann[:6]}, ann)
            same = self.call('set_account', {'name': 'Pace One ' + ann[:6], 'shows': 'public'}, ann)
            choice = self.call('set_account', {'shows': 'private'}, ann)
            if self.this_minute(ann): break
        self.assertEqual(sixtieth[0], 200)
        self.assertEqual((next_one[0], next_one[1]['code']), (400, 'P0001'))
        self.assertRegex(next_one[1]['message'], '60 changes in a minute')
        self.assertEqual(same[0], 200, 'asking for what the account has already is no change')
        self.assertEqual((choice[0], choice[1].get('code')), (400, 'P0001'), 'who sees the votes is a change like any other')

    def test_a_try_at_a_name_that_is_taken_stays_counted(self):
        """A refusal that was raised would undo its own count with everything else, and whether a name is in use could
        be asked without end. A taken name is answered, so the try is kept, and the sixty-first in a minute is turned
        away without being looked up. That holds before the reader has an account, and after they have closed it."""
        theirs = 'Held Name ' + uuid.uuid4().hex[:6]
        self.reader(theirs)
        ann, bob = self.reader(), self.reader(False)
        for who, fn, args in ((ann, 'set_account', {'name': theirs.upper()}), (bob, 'open_account', {'name': theirs.upper(), 'shows': 'public', 'of_age': True})):
            for attempt in range(3):
                self.minute(who, 57)
                tries = [self.call(fn, args, who) for i in range(5)]
                if self.this_minute(who): break
            self.assertEqual([t[0] for t in tries], [200, 200, 200, 400, 400], fn)
            self.assertEqual([t[1] for t in tries[:3]], [{'refused': 'That name is taken. Choose another.'}] * 3, fn)
            for t in tries[3:]: self.assertRegex(t[1]['message'], '60 changes in a minute', 'and past the pace the answer no longer says whether the name is taken')
        self.assertEqual(self.ok('me', None, bob), None)
        # a reader who closed their account and still holds the sign-in is nobody: no name is looked up for them
        gone = self.reader()
        self.ok('close_account', None, gone)
        for name in (theirs, 'Free Name ' + uuid.uuid4().hex[:6]):
            self.refused('Sign in first', 'open_account', {'name': name, 'shows': 'public', 'of_age': True}, gone)
        self.assertEqual(self.db.run(f"select count(*) from public.pace where account = '{gone}'"), [['0']])

    def test_a_vote_put_back_while_its_removal_is_under_way_is_counted(self):
        """One change at a time for an account. A vote put back while its removal had not yet finished was once taken
        for one already there, so nobody counted it, and an account could come to hold more than its limit."""
        import threading, time
        ann, p = self.reader(), self.page()
        self.ok('cast_vote', {'id': p, 'vote': 'agree'}, ann)
        for attempt in range(3):
            self.minute(ann, 0)
            done = {}
            def remove(): self.db.ask(f"delete from public.vote where account = '{ann}' and page = '{p}'; select pg_sleep(1.2)", ann); done['removed'] = time.monotonic()
            t = threading.Thread(target=remove); t.start()
            time.sleep(0.4)
            self.db.ask(f"insert into public.vote (account, page, vote, shows) values ('{ann}', '{p}', 'agree', 'private')", ann)
            back = time.monotonic()
            t.join()
            if self.this_minute(ann): break
        self.assertGreaterEqual(back, done['removed'], 'the vote put back waited for the removal to finish')
        self.assertEqual(self.db.run(f"select n from public.pace where account = '{ann}'"), [['1']], 'and was counted as the new vote it is')
        self.assertEqual(self.db.run(f"select count(*) from public.vote where account = '{ann}'"), [['1']])
        triggers = self.db.run("select c.relname, t.tgtype & 8 > 0 from pg_trigger t join pg_class c on c.oid = t.tgrelid where t.tgname = 'kept' order by 1")
        self.assertEqual(triggers, [['support', 't'], ['vote', 't']], 'a removal passes the same gate on both tables')

    def test_an_account_holds_so_many_and_can_still_change_the_ones_it_has(self):
        """At the limit a reader can still change a vote or take one back; only a new one is turned away. And a row
        written for somebody else's account is refused before anything is counted, so the refusal says nothing about
        how many that account holds."""
        ann, bob = self.reader(), self.reader()
        self.db.run(f"insert into public.vote (account, page, vote, shows) select '{ann}', 'full-' || g, 'agree', 'private' from generate_series(1, 10000) g")
        self.refused('at most 10,000', 'cast_vote', {'id': self.page(), 'vote': 'agree'}, ann)
        self.assertEqual(self.ok('cast_vote', {'id': 'full-1', 'vote': 'disagree'}, ann)['vote'], 'disagree', 'a vote already there is changed')
        self.assertEqual(self.ok('cast_vote', {'id': 'full-2', 'vote': 'agree', 'shows': 'public'}, ann)['shows'], 'public')
        self.refused('at most 10,000', 'bring', {'votes': {'full-3': 'disagree', self.page(): 'agree'}, 'ratings': {}, 'shows': 'private'}, ann)
        self.assertEqual(self.ok('bring', {'votes': {'full-3': 'disagree', 'full-4': 'agree'}, 'ratings': {'full-5': 4}, 'shows': 'private'}, ann), {'votes': 0, 'ratings': 1},
                         'what is there already is not counted against the limit, and is not written over')
        self.assertIsNone(self.ok('cast_vote', {'id': 'full-9', 'vote': None}, ann)['vote'])
        self.assertEqual(self.ok('cast_vote', {'id': self.page(), 'vote': 'agree'}, ann)['vote'], 'agree', 'with one taken back there is room for one')
        with self.assertRaises(RIG.Refused) as no:
            self.db.ask(f"insert into public.vote (account, page, vote, shows) values ('{ann}', '{self.page()}', 'agree', 'public')", bob)
        self.assertEqual(no.exception.code, '42501', 'the same refusal as for an account with nothing in it')
        self.assertNotIn('10,000', str(no.exception))
        with self.assertRaises(RIG.Refused) as no:
            self.db.ask(f"insert into public.support (account, page, value, shows) values ('{ann}', '{self.page()}', 5, 'public')", bob)
        self.assertEqual(no.exception.code, '42501')

    def test_changing_a_vote_counts_once_toward_the_pace(self):
        ann, p = self.reader(), self.page()
        n = lambda: int(self.db.run(f"select n from public.pace where account = '{ann}' and minute = date_trunc('minute', now())")[0][0])
        for attempt in range(3):
            self.ok('cast_vote', {'id': p, 'vote': 'agree'}, ann)
            before = n()
            self.ok('cast_vote', {'id': p, 'vote': 'disagree'}, ann)
            self.ok('rate', {'page': p, 'value': 4}, ann)
            self.ok('rate', {'page': p, 'value': 9}, ann)
            try: after = n()
            except IndexError: continue                                       # the minute turned over
            if after > before: break
        self.assertEqual(after - before, 3, 'a changed vote, a new rating and a changed rating')

    def test_what_is_asked_for_at_once_has_a_limit(self):
        ann = self.reader()
        self.refused('5,000', 'mine', {'ids': [f'p-{i}' for i in range(5001)]}, ann)
        self.assertEqual(self.ok('mine', {'ids': [f'p-{i}' for i in range(5000)]}, ann), {'votes': {}, 'ratings': {}})
        self.refused('5,000', 'counts', {'ids': [f'p-{i}' for i in range(5001)]})
        for fn in ('counts', 'mine'):
            with self.assertRaises(RIG.Refused, msg='a list of lists is as long as everything in it') as no:
                self.db.ask(f"select public.{fn}((select array_agg(array['p-' || g, 'q-' || g]) from generate_series(1, 2501) g))", ann)
            self.assertEqual(no.exception.code, 'P0001')
        # an account's public page lists its latest 500 of each
        self.db.run(f"insert into public.vote (account, page, vote, shows, at) select '{ann}', 'many-' || g, 'agree', 'public', now() from generate_series(1, 520) g")
        self.db.run(f"insert into public.support (account, page, value, shows) select '{ann}', 'many-' || g, 5, 'public' from generate_series(1, 520) g")
        shown = self.ok('voter', {'who': ann})
        self.assertEqual((len(shown['votes']), len(shown['ratings'])), (500, 500))
        with open(RIG.SQL, encoding='utf-8') as fh: sql = fh.read()
        self.refused('5,000', 'tally', {'ids': ['p'] * 5001})
        self.assertEqual(self.ok('tally', {'ids': ['p'] * 5000}), [])
        self.assertEqual(self.call('tally')[0], 404, 'and there is no asking for every item there is')

    def test_a_private_vote_is_in_no_count_and_no_list(self):
        ann, bob, p = self.reader('Ann ' + uuid.uuid4().hex[:6]), self.reader(shows='private'), self.page()
        self.assertEqual(self.ok('cast_vote', {'id': p, 'vote': 'agree'}, ann), {'id': p, 'vote': 'agree', 'shows': 'public'})
        self.assertEqual(self.ok('cast_vote', {'id': p, 'vote': 'disagree'}, bob), {'id': p, 'vote': 'disagree', 'shows': 'private'})
        self.ok('rate', {'page': p, 'value': 9}, bob)
        self.assertEqual(self.ok('counts', {'ids': [p]}), {p: [1, 0]})
        self.assertEqual([v['who'] for v in self.ok('voters', {'id': p})], [ann])
        self.assertEqual([r[:4] for r in self.ok('tally', {'ids': [p]})], [[p, '', 1, 0]])
        self.assertIsNone(self.ok('voter', {'who': bob}), 'an account with nothing public shows nothing, not even its name')
        self.assertEqual(self.ok('mine', {'ids': [p]}, bob)['votes'][p][:2], ['disagree', 'private'], 'its owner still has it')
        for asker in (None, ann):
            everything = json.dumps([self.ok('counts', {'ids': [p]}, asker), self.ok('voters', {'id': p}, asker), self.ok('tally', {'ids': [p]}, asker), self.ok('voter', {'who': bob}, asker)])
            self.assertNotIn(bob, everything)

    def test_making_a_vote_private_takes_it_out_of_the_count_at_once(self):
        ann, p = self.reader(), self.page()
        self.ok('cast_vote', {'id': p, 'vote': 'agree'}, ann)
        self.assertEqual(self.ok('counts', {'ids': [p]}), {p: [1, 0]})
        self.assertEqual(self.ok('cast_vote', {'id': p, 'vote': 'agree', 'shows': 'private'}, ann)['shows'], 'private')
        self.assertEqual(self.ok('counts', {'ids': [p]}), {})
        self.assertEqual(self.ok('cast_vote', {'id': p, 'vote': 'disagree'}, ann)['shows'], 'private', 'changing a vote keeps who sees it')
        self.assertEqual(self.ok('show_all', {'shows': 'public'}, ann), {'votes': 1, 'ratings': 0})
        self.assertEqual(self.ok('counts', {'ids': [p]}), {p: [0, 1]})
        self.assertEqual(self.ok('cast_vote', {'id': p}, ann), {'id': p, 'vote': None})
        self.assertEqual(self.ok('counts', {'ids': [p]}), {})

    def test_a_linkage_vote_is_counted_apart_from_the_vote_on_the_claim(self):
        ann, p, q = self.reader(), self.page(), self.page()
        self.ok('cast_vote', {'id': p, 'vote': 'agree'}, ann)
        self.ok('cast_vote', {'id': f'{p} {q}', 'vote': 'disagree'}, ann)
        self.assertEqual(self.ok('counts', {'ids': [p, f'{p} {q}', q]}), {p: [1, 0], f'{p} {q}': [0, 1]})
        self.assertEqual(sorted(self.ok('mine', None, ann)['votes']), sorted([p, f'{p} {q}']))

    def test_one_reader_cannot_read_or_change_anothers(self):
        """Asked of the tables themselves, which the data API also opens: the rules are the database's, not the functions'."""
        ann, bob, p = self.reader(), self.reader(), self.page()
        self.ok('cast_vote', {'id': p, 'vote': 'agree', 'shows': 'private'}, ann)
        self.ok('rate', {'page': p, 'value': 3, 'shows': 'private'}, ann)
        for table in ('vote', 'support'):
            self.assertEqual(self.db.ask(f"select count(*) from public.{table} where page = '{p}'", bob), [['0']], table)
            self.assertEqual(self.db.ask(f"select count(*) from public.{table} where page = '{p}'", ann), [['1']], table)
            self.db.ask(f"delete from public.{table} where page = '{p}'", bob)
            self.assertEqual(self.db.run(f"select count(*) from public.{table} where page = '{p}'"), [['1']], 'a delete by another reader removes nothing')
        self.db.ask(f"update public.vote set vote = 'disagree', shows = 'public' where page = '{p}'", bob)
        self.assertEqual(self.db.run(f"select vote, shows from public.vote where page = '{p}'"), [['agree', 'private']])
        with self.assertRaises(RIG.Refused) as e: self.db.ask(f"insert into public.vote (account, page, vote, shows) values ('{ann}', '{self.page()}', 'agree', 'public')", bob)
        self.assertEqual(e.exception.code, '42501', 'a vote cannot be cast in another reader\'s name')
        self.assertEqual(self.db.ask('select count(*) from public.account', bob), [['1']], 'a reader sees their own account and no other')
        with self.assertRaises(RIG.Refused): self.db.ask(f"update public.account set name = 'Taken over' where id = '{ann}' returning id", role='anon')

    def test_a_visitor_reads_no_table_and_has_no_account_of_their_own(self):
        for table in ('account', 'vote', 'support', 'pace'):
            with self.assertRaises(RIG.Refused) as e: self.db.ask(f'select count(*) from public.{table}')
            self.assertEqual(e.exception.code, '42501', table)
        ann = self.reader()
        with self.assertRaises(RIG.Refused, msg='the tally of changes is nobody\'s to read'): self.db.ask('select count(*) from public.pace', ann)
        with self.assertRaises(RIG.Refused, msg='nor to reset'): self.db.ask('delete from public.pace', ann)
        for fn, args in (('me', None), ('mine', None), ('everything', None), ('cast_vote', {'id': 'a-page', 'vote': 'agree'}), ('rate', {'page': 'a-page', 'value': 5}),
                         ('open_account', {'name': 'Nobody', 'shows': 'public', 'of_age': True}), ('close_account', None), ('show_all', {'shows': 'public'}),
                         ('bring', {'votes': {}, 'ratings': {}, 'shows': 'public'}), ('set_account', {'name': 'Nobody'})):
            self.assertEqual(self.call(fn, args)[0], 401, fn)

    def test_only_the_four_public_readers_are_open_to_a_visitor(self):
        """Every function in the schema the API opens, and who may call it. A new one is closed until it is listed here."""
        rows = self.db.run("select p.proname, has_function_privilege('anon', p.oid, 'execute'), has_function_privilege('authenticated', p.oid, 'execute') "
                           "from pg_proc p where p.pronamespace = 'public'::regnamespace order by 1")
        open_to_all = sorted(r[0] for r in rows if r[1] == 't')
        signed_in = sorted(r[0] for r in rows if r[2] == 't' and r[1] != 't')
        nobody = sorted(r[0] for r in rows if r[2] != 't' and r[1] != 't')
        self.assertEqual(open_to_all, ['counts', 'item', 'tally', 'voter', 'voters'])
        self.assertEqual(signed_in, ['batch', 'bring', 'cast_vote', 'close_account', 'everything', 'me', 'mine', 'name_key', 'name_plain', 'open_account', 'rate', 'reader', 'set_account', 'show_all', 'shown'])
        self.assertEqual(nobody, ['kept', 'named', 'paced'])

    def test_no_public_answer_holds_an_email_address(self):
        ann, p = self.reader(), self.page()
        self.ok('cast_vote', {'id': p, 'vote': 'agree'}, ann)
        self.ok('rate', {'page': p, 'value': 4}, ann)
        seen = json.dumps([self.ok('counts', {'ids': [p]}), self.ok('voters', {'id': p}), self.ok('voter', {'who': ann}), self.ok('tally', {'ids': [p]})])
        self.assertIn(ann, seen, 'the answers do name the account')
        self.assertNotIn('secret.example', seen)
        self.assertNotIn('@', seen)
        self.assertNotIn('email', json.dumps(self.ok('everything', None, ann)), 'the address stays with the sign-in service')

    def test_an_account_needs_a_name_a_choice_and_an_adult(self):
        who = self.reader(False)
        self.assertIsNone(self.ok('me', None, who))
        self.refused('Finish setting up', 'cast_vote', {'id': 'a-page', 'vote': 'agree'}, who)
        for args, says in (({'name': 'Ok Name', 'shows': 'public', 'of_age': False}, 'old enough'), ({'name': 'Ok Name', 'shows': 'public', 'of_age': None}, 'old enough'),
                           ({'name': 'Ok Name', 'shows': None, 'of_age': True}, 'who sees your votes'), ({'name': 'Ok Name', 'shows': 'friends', 'of_age': True}, 'who sees your votes'),
                           ({'name': 'x', 'shows': 'public', 'of_age': True}, '2 to 40'), ({'name': 'y' * 41, 'shows': 'public', 'of_age': True}, '2 to 40'),
                           ({'name': '<b>Ann</b>', 'shows': 'public', 'of_age': True}, 'name'), ({'name': 'Admin', 'shows': 'public', 'of_age': True}, 'name'),
                           ({'name': 'Idea Stock Exchange', 'shows': 'public', 'of_age': True}, 'name'), ({'name': 'Ann  Lee', 'shows': 'public', 'of_age': True}, 'name')):
            self.refused(says, 'open_account', args, who)
        name = 'Ann Lee ' + uuid.uuid4().hex[:6]
        made = self.ok('open_account', {'name': f'  {name} ', 'shows': 'private', 'of_age': True}, who)
        self.assertEqual((made['name'], made['shows']), (name, 'private'))
        again = self.ok('open_account', {'name': 'Ann Again', 'shows': 'public', 'of_age': True}, who)
        self.assertEqual((again['name'], again['shows']), (name, 'private'), 'asked twice, the account is the one already there')
        other = self.reader(False)
        self.taken('open_account', {'name': name.upper(), 'shows': 'public', 'of_age': True}, other)
        self.assertEqual(self.ok('set_account', {'shows': 'public'}, who)['shows'], 'public')
        self.assertEqual(self.ok('set_account', {'name': 'Ann L.'}, who)['name'], 'Ann L.')
        with self.assertRaises(RIG.Refused, msg='the tables hold the same rule as the function'):
            self.db.ask(f"insert into public.account (id, name, shows, of_age) values ('{other}', 'Too Young', 'public', false)", other)

    def test_a_vote_is_for_a_page_and_is_agree_or_disagree(self):
        ann = self.reader()
        for bad in ('A Page', 'a page too many', '../x', '', 'a' * 101, 'a-page '):
            self.refused('No such page', 'cast_vote', {'id': bad, 'vote': 'agree'}, ann)
        self.refused('agree or disagree', 'cast_vote', {'id': 'a-page', 'vote': 'maybe'}, ann)
        self.refused('public or private', 'cast_vote', {'id': 'a-page', 'vote': 'agree', 'shows': 'friends'}, ann)
        for bad in (0, 11, -3):
            self.refused('1 to 10', 'rate', {'page': 'a-page', 'value': bad}, ann)
        self.refused('No such page', 'rate', {'page': 'a-page other', 'value': 5}, ann)
        self.assertEqual(self.ok('rate', {'page': 'a-page', 'value': 10}, ann), {'page': 'a-page', 'value': 10, 'shows': 'public'})
        self.assertEqual(self.ok('rate', {'page': 'a-page', 'value': 2, 'shows': 'private'}, ann), {'page': 'a-page', 'value': 2, 'shows': 'private'})
        self.assertEqual(self.ok('rate', {'page': 'a-page'}, ann), {'page': 'a-page', 'value': None})

    def test_the_time_and_the_page_of_a_vote_are_the_databases(self):
        """A reader writing to the table directly cannot date a vote, move it to another page or hand it to another account."""
        ann, bob, p = self.reader(), self.reader(), self.page()
        self.db.ask(f"insert into public.vote (account, page, vote, shows, at) values ('{ann}', '{p}', 'agree', 'public', '2001-01-01')", ann)
        self.assertEqual(self.db.run(f"select at > now() - interval '1 minute' from public.vote where page = '{p}'"), [['t']])
        self.db.ask(f"update public.vote set page = 'another-page', on_page = 'x', at = '2001-01-01' where page = '{p}'", ann)
        self.assertEqual(self.db.run(f"select page, on_page, at > now() - interval '1 minute' from public.vote where account = '{ann}'"), [[p, '', 't']])
        self.db.ask(f"update public.vote set account = '{bob}' where page = '{p}'", ann)
        self.assertEqual(self.db.run(f"select account from public.vote where page = '{p}'"), [[ann]])
        self.assertEqual(self.db.run(f"select count(*) from public.vote where account = '{bob}'"), [['0']])

    def test_bringing_in_a_browsers_thumbs_adds_and_never_overwrites(self):
        ann, p, q, r = self.reader(), self.page(), self.page(), self.page()
        self.ok('cast_vote', {'id': p, 'vote': 'disagree', 'shows': 'private'}, ann)
        got = self.ok('bring', {'votes': {p: 'agree', q: 'agree', f'{q} {r}': 'disagree', 'Bad Id': 'agree', r: 'perhaps'}, 'ratings': {q: 7, r: 11, 'Bad': 3}, 'shows': 'public'}, ann)
        self.assertEqual(got, {'votes': 2, 'ratings': 1})
        mine = self.ok('mine', None, ann)
        self.assertEqual({k: v[:2] for k, v in mine['votes'].items()}, {p: ['disagree', 'private'], q: ['agree', 'public'], f'{q} {r}': ['disagree', 'public']})
        self.assertEqual({k: v[:2] for k, v in mine['ratings'].items()}, {q: [7, 'public']})
        self.assertEqual(self.ok('cast_vote', {'id': r, 'vote': 'agree'}, ann)['vote'], 'agree', 'a reader who brought thumbs in can go straight on voting')
        self.refused('5,000', 'bring', {'votes': {f'p-{i}': 'agree' for i in range(5001)}, 'ratings': {}, 'shows': 'public'}, ann)
        self.refused('public or private', 'bring', {'votes': {}, 'ratings': {}, 'shows': None}, ann)

    def test_an_account_is_held_to_a_pace(self):
        ann, bob = self.reader(), self.reader()
        for attempt in range(3):
            # 59 changes already counted in this minute; if the minute turns over while the three below run, it is done again
            self.db.run(f"insert into public.pace (account, minute, n) values ('{ann}', date_trunc('minute', now()), 59) "
                        "on conflict (account) do update set minute = excluded.minute, n = 59, batches = 0")
            sixtieth = self.call('cast_vote', {'id': self.page(), 'vote': 'agree'}, ann)
            next_one = self.call('cast_vote', {'id': self.page(), 'vote': 'agree'}, ann)
            try:
                self.db.ask(f"insert into public.vote (account, page, vote, shows) values ('{ann}', '{self.page()}', 'agree', 'public')", ann)
                direct = None
            except RIG.Refused as e:
                direct = e.code
            if self.db.run(f"select minute = date_trunc('minute', now()) from public.pace where account = '{ann}'") == [['t']]: break
        self.assertEqual(sixtieth[0], 200, 'the sixtieth change in a minute')
        self.assertEqual((next_one[0], next_one[1]['code']), (400, 'P0001'))
        self.assertRegex(next_one[1]['message'], '60 changes in a minute')
        self.assertEqual(direct, 'P0001', 'the table is held to the same pace as the function')
        self.assertEqual(self.call('cast_vote', {'id': self.page(), 'vote': 'agree'}, bob)[0], 200, 'one reader\'s pace holds nobody else up')
        self.db.run(f"update public.pace set minute = minute - interval '1 minute' where account = '{ann}'")
        self.assertEqual(self.call('cast_vote', {'id': self.page(), 'vote': 'agree'}, ann)[0], 200, 'a new minute starts the count again')
        for attempt in range(3):
            self.db.run(f"update public.pace set minute = date_trunc('minute', now()), batches = 0 where account = '{bob}'")
            four = [self.call('show_all', {'shows': 'public'}, bob)[0] for _ in range(4)]
            fifth = self.call('show_all', {'shows': 'private'}, bob)
            if self.db.run(f"select minute = date_trunc('minute', now()) from public.pace where account = '{bob}'") == [['t']]: break
        self.assertEqual(four, [200] * 4)
        self.assertEqual((fifth[0], fifth[1]['code']), (400, 'P0001'))
        self.assertRegex(fifth[1]['message'], 'Wait a minute')

    def test_deleting_an_account_removes_everything(self):
        ann, p = self.reader(), self.page()
        self.ok('cast_vote', {'id': p, 'vote': 'agree'}, ann)
        self.ok('rate', {'page': p, 'value': 6}, ann)
        kept = self.ok('everything', None, ann)
        self.assertEqual((kept['account']['id'], len(kept['votes']), len(kept['ratings'])), (ann, 1, 1))
        self.assertEqual(self.ok('close_account', None, ann), {'closed': True})
        for table, col in (('account', 'id'), ('vote', 'account'), ('support', 'account'), ('pace', 'account')):
            self.assertEqual(self.db.run(f"select count(*) from public.{table} where {col} = '{ann}'"), [['0']], table)
        self.assertEqual(self.db.run(f"select count(*) from auth.users where id = '{ann}'"), [['0']], 'the sign-in goes too, with its email address')
        self.assertEqual(self.ok('counts', {'ids': [p]}), {})
        self.assertEqual(self.ok('voters', {'id': p}), [])

    def test_the_nightly_count_is_what_the_database_answers(self):
        ann, bob, p = self.reader(), self.reader(shows='private'), self.page()
        self.ok('cast_vote', {'id': p, 'vote': 'agree'}, ann)
        self.ok('cast_vote', {'id': p, 'vote': 'agree'}, bob)

        class Answer(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *a): return False
        seen = {}
        def opener(req, timeout=None):
            seen.update(url=req.full_url, key=req.get_header('Apikey'), auth=req.get_header('Authorization'), method=req.get_method())
            return Answer(json.dumps(self.ok('tally', json.loads(req.data.decode()))).encode())
        rows = [d for d in SIGNIN.tally(ON, [p, 'some-other-page'], opener) if d['key'] == p]
        self.assertEqual(seen, {'url': PROJECT + '/rest/v1/rpc/tally', 'key': PUBLIC, 'auth': 'Bearer ' + PUBLIC, 'method': 'POST'}, 'asked with the public key and nothing else')
        self.assertEqual([(d['on'], d['agree'], d['disagree']) for d in rows], [('', 1, 0)])
        self.assertRegex(rows[0]['latest'], r'^\d{4}-\d\d-\d\d$')


RUNNER = r"""
const A = require(process.argv[2]);
const job = JSON.parse(require('fs').readFileSync(process.argv[3], 'utf8'));
const out = {};
function store(first) { const m = Object.assign({}, first); return { getItem: k => (k in m ? m[k] : null), setItem: (k, v) => { m[k] = String(v); }, removeItem: k => { delete m[k]; }, all: m }; }
function reply(status, body) { return Promise.resolve({ ok: status < 400, status: status, text: () => Promise.resolve(body == null ? '' : JSON.stringify(body)) }); }
const cfg = { project: 'https://proj.example', key: 'PUBLIC' };
(async () => {
  out.exports = Object.keys(A).sort();
  out.returned = job.returned.map(r => A.returned(r[0], r[1]));
  out.cleaned = job.cleaned.map(c => A.cleaned(c[0], c[1], c[2]));
  const webcrypto = require('crypto').webcrypto;
  const hashed = v => require('crypto').createHash('sha256').update(v).digest('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  out.votes = job.hrefs.map(A.parseVote);
  out.same = job.hrefs.map(h => JSON.stringify(A.parseVote(h)) === JSON.stringify(require(job.contribute).parseVote(h)));
  out.bringable = A.bringable(job.kept.votes, job.kept.ratings);
  out.moved = job.moves.map(m => A.moved(m[0], m[1], m[2]));
  out.embedded = job.agents.map(A.embedded);
  out.said = job.faults.map(f => A.said(Object.assign(new Error(f.message || ''), f)));
  out.claims = A.claims(job.token);

  // a session near its end is renewed once, however many calls wait on it, and the calls go out with the new one
  let now = 1000, asked = [];
  const s1 = store({ 'ise-session': JSON.stringify({ access_token: 'old', refresh_token: 'r1', expires_at: 1030, user: { id: 'u', email: 'e' } }) });
  const c1 = A.client(cfg, { storage: s1, now: () => now, fetch: (url, o) => {
    asked.push([o.method, url.replace(cfg.project, ''), o.headers.Authorization, o.headers.apikey, o.body || null]);
    if (/token\?grant_type=refresh_token/.test(url)) return reply(200, { access_token: 'new', refresh_token: 'r2', expires_in: 3600 });
    return reply(200, { ok: true });
  } });
  await Promise.all([c1.rpc('me'), c1.rpc('mine', { ids: ['a'] }), c1.rpc('counts', { ids: ['a'] }, true)]);
  out.renewed = { asked: asked, kept: JSON.parse(s1.all['ise-session']) };

  // a session the service turns down early is renewed once and the call made again
  asked = []; now = 1000;
  const s2 = store({ 'ise-session': JSON.stringify({ access_token: 'stale', refresh_token: 'r1', expires_at: 9000 }) });
  const c2 = A.client(cfg, { storage: s2, now: () => now, fetch: (url, o) => {
    asked.push([url.replace(cfg.project, ''), o.headers.Authorization]);
    if (/refresh_token/.test(url)) return reply(200, { access_token: 'fresh', refresh_token: 'r2', expires_in: 3600 });
    return o.headers.Authorization === 'Bearer stale' ? reply(401, { code: 'PGRST301', message: 'JWT expired' }) : reply(200, { name: 'Ann' });
  } });
  out.retried = { got: await c2.rpc('me'), asked: asked };

  // a refresh the service refuses ends the sign-in; a connection that drops does not
  const s3 = store({ 'ise-session': JSON.stringify({ access_token: 'old', refresh_token: 'used', expires_at: 0 }) });
  const c3 = A.client(cfg, { storage: s3, now: () => now, fetch: () => reply(400, { error_code: 'refresh_token_not_found', msg: 'Invalid Refresh Token' }) });
  out.refused = { error: await c3.rpc('me').then(() => null, e => [e.status, e.code]), session: c3.session() };
  const s4 = store({ 'ise-session': JSON.stringify({ access_token: 'old', refresh_token: 'r1', expires_at: 0 }) });
  const c4 = A.client(cfg, { storage: s4, now: () => now, fetch: () => Promise.reject(new TypeError('Failed to fetch')) });
  out.dropped = { error: await c4.rpc('me').then(() => null, e => e.name), session: !!c4.session() };

  // signed out, a function for a signed-in reader is not sent at all, and an open one goes with the public key
  asked = [];
  const c5 = A.client(cfg, { storage: store({}), now: () => now, fetch: (url, o) => { asked.push([url.replace(cfg.project, ''), o.headers.Authorization]); return reply(200, {}); } });
  out.signedOut = { error: await c5.rpc('me').then(() => null, e => [e.status, A.said(e)]), open: await c5.rpc('counts', { ids: [] }, true), asked: asked };

  // signing in: the code is asked for and used, and the session is kept; signing out forgets it even if the service does not answer
  asked = [];
  const s6 = store({});
  const c6 = A.client(cfg, { storage: s6, now: () => now, crypto: webcrypto, fetch: (url, o) => {
    asked.push([o.method, url.replace(cfg.project, ''), o.body || null]);
    if (/\/verify$/.test(url)) return reply(200, { access_token: job.token, refresh_token: 'r', expires_in: 3600, user: { id: 'u-1', email: 'ann@example.org' } });
    if (/\/logout/.test(url)) return Promise.reject(new TypeError('offline'));
    return reply(200, {});
  } });
  await c6.sendCode('ann@example.org', 'https://site.example/p/a.html?x=1');
  const secret6 = JSON.parse(s6.all['ise-asked']).v;
  out.secret = { letters: /^[A-Za-z0-9_-]{64}$/.test(secret6), hash: hashed(secret6), sent: JSON.parse(asked[0][2]).code_challenge, inBody: asked[0][2].indexOf(secret6) >= 0 };
  const got = await c6.useCode('ann@example.org', ' 123 456 ');
  out.signedIn = { asked: asked.slice(), user: got.user, expires: got.expires_at, kept: !!s6.all['ise-session'], secretLeft: 'ise-asked' in s6.all };
  out.provider = await c6.provider('google', 'https://site.example/p/a.html');
  const secret6b = JSON.parse(s6.all['ise-asked']).v;
  out.providerSecret = { hash: hashed(secret6b), fresh: secret6b !== secret6, inAddress: out.provider.indexOf(secret6b) >= 0 };
  await c6.signOut();
  out.signedOutAfter = { kept: 'ise-session' in s6.all, last: asked[asked.length - 1].slice(0, 2) };

  // A code in the address is finished only with the secret this browser made. With none, nothing is sent at all.
  asked = [];
  const s8 = store({});
  const c8 = A.client(cfg, { storage: s8, now: () => now, crypto: webcrypto, fetch: (url, o) => { asked.push([o.method, url.replace(cfg.project, ''), o.body || null]); return reply(200, { access_token: job.token, refresh_token: 'theirs', expires_in: 3600 }); } });
  out.notAsked = { error: await c8.finish('11111111-2222-3333-4444-555555555555').then(() => null, e => [e.code, A.said(e)]), asked: asked.slice(), session: c8.session() };
  // with it, the code and the secret go to the service together, the session is kept and the secret is used up
  asked = [];
  const s9 = store({ 'ise-asked': JSON.stringify({ v: 'the-secret-this-browser-made', at: 1 }) });
  const c9 = A.client(cfg, { storage: s9, now: () => now, crypto: webcrypto, fetch: (url, o) => { asked.push([o.method, url.replace(cfg.project, ''), o.body || null]); return reply(200, { access_token: job.token, refresh_token: 'mine', expires_in: 3600 }); } });
  const fin = await c9.finish('11111111-2222-3333-4444-555555555555');
  out.finished = { asked: asked.slice(), refresh: fin.refresh_token, kept: JSON.parse(s9.all['ise-session']).refresh_token, secretLeft: 'ise-asked' in s9.all };
  // a code the service turns down changes nothing: a reader already signed in stays signed in, as themselves
  const before = JSON.stringify({ access_token: 'own', refresh_token: 'own-r', expires_at: 9000, user: { id: 'me', email: 'me@example.org' } });
  const s10 = store({ 'ise-session': before, 'ise-asked': JSON.stringify({ v: 'another-secret', at: 1 }) });
  const c10 = A.client(cfg, { storage: s10, now: () => now, crypto: webcrypto, fetch: () => reply(400, { code: 400, error_code: 'bad_code_verifier', msg: 'code challenge does not match previously saved code verifier' }) });
  out.turnedDown = { error: await c10.finish('99999999-2222-3333-4444-555555555555').then(() => null, e => [e.status, e.code, A.said(e)]), same: s10.all['ise-session'] === before, secretLeft: 'ise-asked' in s10.all };
  // a browser that cannot make a secret asks the service for nothing
  asked = [];
  const c11 = A.client(cfg, { storage: store({}), now: () => now, fetch: (url, o) => { asked.push(url); return reply(200, {}); } });
  out.noSecret = { email: await c11.sendCode('ann@example.org', 'https://site.example/').then(() => null, e => [e.code, A.said(e)]),
    provider: await c11.provider('google', 'https://site.example/').then(() => null, e => e.code), asked: asked.slice() };

  // a browser that will not store anything keeps the session for the visit
  const c7 = A.client(cfg, { storage: { getItem: () => { throw new Error('denied'); }, setItem: () => { throw new Error('denied'); }, removeItem: () => {} }, now: () => now, fetch: () => reply(200, {}) });
  c7.adopt({ access_token: job.token, refresh_token: 'r', expires_in: 60 });
  out.unstored = !!c7.session();
  process.stdout.write(JSON.stringify(out));
})().catch(e => { process.stderr.write(String(e && e.stack || e)); process.exit(1); });
"""

LIVE = r"""
const A = require(process.argv[2]);
const job = JSON.parse(require('fs').readFileSync(process.argv[3], 'utf8'));
function store(first) { const m = Object.assign({}, first); return { getItem: k => (k in m ? m[k] : null), setItem: (k, v) => { m[k] = String(v); }, removeItem: k => { delete m[k]; } }; }
(async () => {
  const out = {};
  const who = t => A.client(job.cfg, { storage: store(t ? { 'ise-session': JSON.stringify({ access_token: t, refresh_token: 'r', expires_at: Date.now() / 1000 + 3000 }) } : {}), fetch: fetch });
  const ann = who(job.ann), bob = who(job.bob), visitor = who(null);
  out.opened = await ann.rpc('open_account', { name: job.name, shows: 'public', of_age: true });
  await bob.rpc('open_account', { name: job.name + ' B', shows: 'private', of_age: true });
  out.cast = await ann.rpc('cast_vote', { id: job.page, vote: 'agree', shows: null });
  await bob.rpc('cast_vote', { id: job.page, vote: 'disagree', shows: null });
  out.counts = await visitor.rpc('counts', { ids: [job.page] }, true);
  out.mine = Object.keys((await ann.rpc('mine', { ids: [job.page] })).votes);
  out.taken = await bob.rpc('set_account', { name: job.name }).then(A.took).then(() => null, e => [e.status, e.code, A.said(e)]);
  out.took = [A.took({ id: 'x', name: 'Ann' }), A.took(null)];
  out.visitor = await visitor.rpc('mine', {}).then(() => null, e => e.status);
  out.wrongKey = await A.client({ project: job.cfg.project, key: 'not-the-key' }, { storage: store({}), fetch: fetch }).rpc('counts', { ids: [] }, true).then(() => null, e => e.status);
  process.stdout.write(JSON.stringify(out));
})().catch(e => { process.stderr.write(String(e && e.stack || e)); process.exit(1); });
"""


def run_node(script, job):
    d = tempfile.mkdtemp(prefix='ise-signin-node-')
    try:
        runner, inp = os.path.join(d, 'run.js'), os.path.join(d, 'job.json')
        with open(runner, 'w', encoding='utf-8') as fh: fh.write(script)
        with open(inp, 'w', encoding='utf-8') as fh: json.dump(job, fh)
        r = subprocess.run(['node', runner, JS, inp], capture_output=True, text=True, timeout=120)
        if r.returncode: raise AssertionError('node failed: ' + r.stderr)
        return json.loads(r.stdout)
    finally:
        shutil.rmtree(d, ignore_errors=True)


VOTE = 'https://github.com/myklob/ideastockexchange/issues/new?template=vote.yml&page=a-page&vote=agree'


class TestTheAccountScript(unittest.TestCase):
    """account.js under node: what it makes of an address, a vote and a refusal, and how it keeps a reader signed in."""

    @classmethod
    def setUpClass(cls):
        if not shutil.which('node'): raise unittest.SkipTest('node is not on PATH')
        cls.token = RIG.mint('11111111-2222-3333-4444-555555555555', email='ann@example.org')
        cls.out = run_node(RUNNER, {
            'contribute': os.path.join(HERE, 'contribute.js'), 'token': cls.token,
            'returned': [['#access_token=a.b.c&refresh_token=r&expires_in=3600&token_type=bearer', ''], ['', ''], ['#add-argument-agree', '?page=x'],
                         ['#error=access_denied&error_code=otp_expired&error_description=Email+link+is+invalid+or+has+expired', ''],
                         ['', '?error=server_error&error_description=Unable%20to%20exchange'], ['#access_token=only', ''],
                         ['', '?code=3e0f2a6c-aaaa-bbbb-cccc-1234567890ab&on=a-page'], ['#access_token=a.b.c&refresh_token=r', '?code=3e0f2a6c-aaaa-bbbb-cccc-1234567890ab'],
                         ['', '?code=%3Cscript%3E'], ['', '?code=x']],
            'cleaned': [['/p/a.html', '?code=abc12345&on=x&error=1&error_code=y&error_description=z', '#top'], ['/p/a.html', '?code=abc12345', '#access_token=z&refresh_token=y'],
                        ['/p/a.html', '', '#add-argument-agree'], ['/account.html', '?on=a-page', ''], ['/p/a.html', '?page=x&encode=1', '#error=denied'], ['/p/a.html', '', '']],
            'hrefs': [VOTE, VOTE.replace('agree', 'disagree') + '&on=other-page&title=x%20y', VOTE.replace('vote=agree', 'vote=perhaps'), 'https://example.org/', VOTE.replace('page=a-page&', '')],
            'kept': {'votes': {'a-page': 'agree', 'a-page other-page': 'disagree', 'Bad Id': 'agree', 'one two three': 'agree', 'b-page': 'yes', '__proto__': 'agree'},
                     'ratings': {'a-page': 7, 'b-page': 11, 'c-page': 0, 'd-page': 2.5, 'e-page': '3', 'Bad': 4}},
            'moves': [[[2, 1], ['agree', 'public'], ['disagree', 'public']], [[2, 1], ['agree', 'public'], ['agree', 'private']], [[0, 0], None, ['agree', 'public']],
                      [[0, 0], None, ['disagree', 'private']], [[1, 0], ['agree', 'public'], None], [None, ['agree', 'private'], ['agree', 'public']], [[0, 0], ['disagree', 'public'], None]],
            'agents': ['Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/21A329 [FBAN/FBIOS;FBAV/438.0.0.33.118]',
                       'Mozilla/5.0 (Linux; Android 14; Pixel 8 Build/UQ1A; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/120.0 Mobile Safari/537.36 Instagram 312.0',
                       'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36',
                       'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1', ''],
            'faults': [{'code': 'P0001', 'status': 400, 'message': 'That name is taken.'}, {'code': 'otp_expired', 'status': 403, 'message': 'Token has expired or is invalid'},
                       {'code': 'over_email_send_rate_limit', 'status': 429, 'message': 'email rate limit exceeded'}, {'code': 'validation_failed', 'status': 400, 'message': 'Unable to validate email address: invalid format'},
                       {'code': '42501', 'status': 403, 'message': 'permission denied for table vote'}, {'code': 'PGRST301', 'status': 401, 'message': 'JWT expired'},
                       {'code': '', 'status': 500, 'message': 'pq: connection refused to 10.0.0.7'}]})

    def test_it_is_plain_script_with_no_secret_in_it(self):
        with open(JS, encoding='utf-8') as fh: src = fh.read()
        self.assertNotIn('\u2014', src)
        for token in ('=>', 'const ', 'let ', '`', 'class ', 'async ', 'await '):
            self.assertNotIn(token, src, f'{token!r} is not what the other scripts of the site are written in')
        for never in ('service_role', 'sb_secret', 'supabase.co', 'innerHTML', 'eval(', 'document.write'):
            self.assertNotIn(never, src)
        self.assertEqual(self.out['exports'], ['ASKED', 'ITEM', 'SESSION', 'WHO', 'bringable', 'claims', 'cleaned', 'client', 'embedded', 'moved', 'parseVote', 'returned', 'said', 'took'])

    def test_what_the_sign_in_service_sent_back(self):
        back = self.out['returned']
        self.assertEqual(back[0], {'refused': True}, 'a session written into an address is never taken')
        self.assertIsNone(back[1])
        self.assertIsNone(back[2], 'a link to a part of the page is not a sign-in')
        self.assertEqual(back[3], {'error': 'Email link is invalid or has expired', 'why': 'otp_expired'})
        self.assertEqual(back[4]['error'], 'Unable to exchange')
        self.assertEqual(back[5], {'refused': True}, 'nor is half of one')
        self.assertEqual(back[6], {'code': '3e0f2a6c-aaaa-bbbb-cccc-1234567890ab'})
        self.assertEqual(back[7], {'code': '3e0f2a6c-aaaa-bbbb-cccc-1234567890ab'}, 'beside a code, a session in the address is still not read')
        self.assertIsNone(back[8], 'a code is letters, digits and a few marks')
        self.assertIsNone(back[9])

    def test_a_session_in_an_address_signs_nobody_in(self):
        """The serious fault an outside review found (December 2026): the page took any session written after the # of
        its address, so a link somebody made could sign a reader in to that somebody's account, and the reader's votes
        from then on would be kept where the other person reads them. Nothing in an address is a session now. A sign-in
        that leaves the page comes back with a code, and the code is of use only with the secret this browser made."""
        with open(JS, encoding='utf-8') as fh: src = fh.read()
        self.assertNotIn('back.tokens', src)
        self.assertNotIn('adopt(back', src)
        self.assertNotIn('adopt(h', src)
        self.assertEqual(src.count('return adopt(t); }'), 2, 'a session is taken from an answer of the service to this page, in two places')
        self.assertEqual(src.count('.then(adopt'), 1, 'and when one is renewed')
        self.assertEqual(self.out['notAsked'], {'error': ['not_asked_here', self.out['notAsked']['error'][1]], 'asked': [], 'session': None})
        self.assertIn('only in the browser that asked for it', self.out['notAsked']['error'][1])
        done = self.out['finished']
        self.assertEqual(done['asked'][0][:2], ['POST', '/auth/v1/token?grant_type=pkce'])
        self.assertEqual(json.loads(done['asked'][0][2]), {'auth_code': '11111111-2222-3333-4444-555555555555', 'code_verifier': 'the-secret-this-browser-made'})
        self.assertEqual((done['refresh'], done['kept'], done['secretLeft']), ('mine', 'mine', False), 'the secret is good once')
        self.assertEqual(self.out['turnedDown']['error'][:2], [400, 'bad_code_verifier'])
        self.assertIn('run out or was used already', self.out['turnedDown']['error'][2])
        self.assertTrue(self.out['turnedDown']['same'], 'a reader already signed in stays signed in, as themselves')
        self.assertEqual(self.out['noSecret'], {'email': ['no_secret', self.out['noSecret']['email'][1]], 'provider': 'no_secret', 'asked': []})

    def test_the_service_is_told_the_hash_of_the_secret_and_never_the_secret(self):
        secret = self.out['secret']
        self.assertTrue(secret['letters'])
        self.assertEqual(secret['sent'], secret['hash'])
        self.assertFalse(secret['inBody'])
        self.assertFalse(self.out['signedIn']['secretLeft'], 'a code typed in uses the secret up')
        self.assertEqual(self.out['provider'], 'https://proj.example/auth/v1/authorize?provider=google&redirect_to=https%3A%2F%2Fsite.example%2Fp%2Fa.html'
                         '&code_challenge=' + self.out['providerSecret']['hash'] + '&code_challenge_method=s256')
        self.assertTrue(self.out['providerSecret']['fresh'], 'each sign-in has a secret of its own')
        self.assertFalse(self.out['providerSecret']['inAddress'])

    def test_what_the_service_put_in_the_address_is_taken_out_of_it(self):
        self.assertEqual(self.out['cleaned'], ['/p/a.html?on=x#top', '/p/a.html', '/p/a.html#add-argument-agree', '/account.html?on=a-page', '/p/a.html?page=x&encode=1', '/p/a.html'])
        with open(JS, encoding='utf-8') as fh: src = fh.read()
        start = src[src.index('  function start() {'):]
        self.assertLess(start.index('replaceState'), start.index('config()'), 'before anything is fetched, so a file that fails to load leaves nothing in the address')

    def test_an_address_anyone_can_write_is_checked_before_it_is_used(self):
        """account.html?on= and ?who= are addresses a stranger can hand a reader. Only a page's own address or an
        account's id is used from one, so no words of the stranger's are shown and no link leads off the site's pages."""
        with open(JS, encoding='utf-8') as fh: src = fh.read()
        self.assertIn('if (q.who && WHO.test(q.who))', src)
        self.assertIn('if (q.on && ITEM.test(q.on))', src)
        self.assertIn('var titles = Object.create(null);', src)
        self.assertIn('if (!KEY.test(key)) return into;', src)
        item, who = re.search(r"ITEM = /(.+?)/;", src).group(1), re.search(r"WHO = /(.+?)/i,", src).group(1)
        for good in ('a-page', 'a-page other-page', '2026-budget'):
            self.assertTrue(re.fullmatch(item.strip('^$'), good), good)
        for bad in ('constructor', '__proto__', '../../x', 'a-page/../b', 'A-Page', 'a b c', 'a-page ', '<b>', 'a%20b', ''):
            self.assertEqual(bool(re.fullmatch(item.strip('^$'), bad)), bad == 'constructor', bad)
        self.assertTrue(re.fullmatch(who.strip('^$'), '11111111-2222-3333-4444-555555555555'))
        self.assertFalse(re.fullmatch(who.strip('^$'), "11111111-2222-3333-4444-555555555555' or 1=1"))

    def test_a_thumb_is_named_as_the_page_script_names_it(self):
        """The two scripts must agree on what a thumb is about, or a vote kept in the browser could not be brought in."""
        self.assertEqual(self.out['votes'], [{'id': 'a-page', 'vote': 'agree'}, {'id': 'a-page other-page', 'vote': 'disagree'}, None, None, None])
        self.assertEqual(self.out['same'], [True] * 5)

    def test_only_what_the_database_would_take_is_brought_in(self):
        self.assertEqual(self.out['bringable'], {'votes': {'a-page': 'agree', 'a-page other-page': 'disagree'}, 'ratings': {'a-page': 7, 'e-page': 3}, 'nv': 2, 'nr': 2})

    def test_only_a_public_vote_moves_the_count_a_reader_sees(self):
        self.assertEqual(self.out['moved'], [[1, 2], [1, 1], [1, 0], [0, 0], [0, 0], [1, 0], [0, 0]])

    def test_a_browser_inside_another_app_is_told_apart(self):
        """Google refuses its sign-in there, so the page offers the email code and says why."""
        self.assertEqual(self.out['embedded'], [True, True, False, False, False])

    def test_a_refusal_is_said_in_plain_words_and_never_in_the_services(self):
        said = self.out['said']
        self.assertEqual(said[0], 'That name is taken.', 'the database words its own refusals for a reader')
        self.assertIn('wrong or has run out', said[1])
        self.assertIn('too many times', said[2])
        self.assertIn('email address', said[3])
        self.assertEqual(said[4], said[6])
        self.assertIn('Sign in again', said[5])
        for line in said[1:]:
            self.assertNotRegex(line, r'JWT|pq:|permission denied|rate limit exceeded|10\.0\.0\.7|Token')

    def test_the_address_in_a_token_is_read_for_its_owner(self):
        self.assertEqual((self.out['claims']['sub'], self.out['claims']['email']), ('11111111-2222-3333-4444-555555555555', 'ann@example.org'))

    def test_a_session_is_renewed_once_and_every_call_carries_the_readers_own_token(self):
        asked = self.out['renewed']['asked']
        self.assertEqual([a[1] for a in asked].count('/auth/v1/token?grant_type=refresh_token'), 1, 'a refresh token is good once, so two calls must not both spend it')
        self.assertEqual(json.loads(asked[[a[1] for a in asked].index('/auth/v1/token?grant_type=refresh_token')][4]), {'refresh_token': 'r1'})
        by = {a[1]: a for a in asked}
        self.assertEqual(by['/rest/v1/rpc/me'][2], 'Bearer new')
        self.assertEqual(by['/rest/v1/rpc/mine'][2], 'Bearer new')
        self.assertEqual(by['/rest/v1/rpc/counts'][2], 'Bearer PUBLIC', 'a count is asked as anyone, so it is the count anyone sees')
        self.assertEqual({a[3] for a in asked}, {'PUBLIC'})
        self.assertEqual(json.loads(by['/rest/v1/rpc/mine'][4]), {'ids': ['a']})
        kept = self.out['renewed']['kept']
        self.assertEqual((kept['access_token'], kept['refresh_token'], kept['expires_at']), ('new', 'r2', 4600))

    def test_a_token_turned_down_early_is_renewed_and_the_call_made_again(self):
        self.assertEqual(self.out['retried']['got'], {'name': 'Ann'})
        self.assertEqual(self.out['retried']['asked'], [['/rest/v1/rpc/me', 'Bearer stale'], ['/auth/v1/token?grant_type=refresh_token', 'Bearer PUBLIC'], ['/rest/v1/rpc/me', 'Bearer fresh']])

    def test_a_refused_renewal_ends_the_sign_in_and_a_dropped_connection_does_not(self):
        self.assertEqual(self.out['refused'], {'error': [400, 'refresh_token_not_found'], 'session': None})
        self.assertEqual(self.out['dropped'], {'error': 'TypeError', 'session': True})

    def test_signed_out_nothing_of_a_readers_is_asked_for(self):
        self.assertEqual(self.out['signedOut']['error'][0], 401)
        self.assertEqual(self.out['signedOut']['asked'], [['/rest/v1/rpc/counts', 'Bearer PUBLIC']])

    def test_signing_in_by_code_and_out_again(self):
        asked = self.out['signedIn']['asked']
        self.assertEqual(asked[0][:2], ['POST', '/auth/v1/otp?redirect_to=' + 'https%3A%2F%2Fsite.example%2Fp%2Fa.html%3Fx%3D1'])
        self.assertEqual(json.loads(asked[0][2]), {'email': 'ann@example.org', 'create_user': True, 'code_challenge': self.out['secret']['hash'], 'code_challenge_method': 's256'})
        self.assertEqual(asked[1][:2], ['POST', '/auth/v1/verify'])
        self.assertEqual(json.loads(asked[1][2]), {'type': 'email', 'email': 'ann@example.org', 'token': '123456'}, 'a code typed with spaces is the same code')
        self.assertEqual(self.out['signedIn']['user'], {'id': 'u-1', 'email': 'ann@example.org'})
        self.assertTrue(self.out['signedIn']['kept'])
        self.assertEqual(self.out['signedOutAfter'], {'kept': False, 'last': ['POST', '/auth/v1/logout?scope=local']})
        self.assertTrue(self.out['unstored'])

    def test_it_speaks_to_the_database_as_the_data_api_answers(self):
        """The same client, over HTTP, against the practice database: the names of the functions, their arguments and
        the shape of a refusal are the ones signin.sql has."""
        if not RIG.bindir():
            if os.environ.get('GITHUB_ACTIONS'): raise AssertionError('PostgreSQL is not on this runner')
            self.skipTest('no PostgreSQL on this machine')
        db = RIG.Postgres(); self.addCleanup(db.stop)
        api = RIG.Api(db); self.addCleanup(api.stop)
        ann, bob = str(uuid.uuid4()), str(uuid.uuid4())
        db.user(ann); db.user(bob)
        out = run_node(LIVE, {'cfg': {'project': api.url, 'key': RIG.KEY}, 'ann': RIG.mint(ann), 'bob': RIG.mint(bob), 'name': 'Ann Live', 'page': 'a-page'})
        self.assertEqual((out['opened']['name'], out['opened']['shows']), ('Ann Live', 'public'))
        self.assertEqual(out['cast'], {'id': 'a-page', 'vote': 'agree', 'shows': 'public'})
        self.assertEqual(out['counts'], {'a-page': [1, 0]}, 'the private vote is not in it')
        self.assertEqual(out['mine'], ['a-page'])
        self.assertEqual(out['taken'], [400, 'P0001', 'That name is taken. Choose another.'], 'a name that is taken is answered, and the page reads the answer as a refusal')
        self.assertEqual(out['took'], [{'id': 'x', 'name': 'Ann'}, None], 'and any other answer as what it is')
        self.assertEqual(out['visitor'], 401)
        self.assertEqual(out['wrongKey'], 401)
        names = {c[0] for c in api.calls}
        self.assertEqual(names, {'open_account', 'cast_vote', 'counts', 'mine', 'set_account'})

    def test_every_function_the_script_calls_is_one_the_database_has(self):
        with open(JS, encoding='utf-8') as fh: called = set(re.findall(r"\.rpc\('(\w+)'", fh.read()))
        with open(RIG.SQL, encoding='utf-8') as fh: defined = set(re.findall(r'create or replace function public\.(\w+)\(', fh.read()))
        self.assertEqual(called - defined, set())
        self.assertEqual(called, {'me', 'open_account', 'set_account', 'mine', 'cast_vote', 'rate', 'bring', 'show_all', 'everything', 'close_account', 'counts', 'voters', 'voter'})
        self.assertIn('tally', defined - called, 'the nightly count is the build\'s to ask for, not a page\'s')


class TestThePageScriptLeavesAccountsToTheirOwn(unittest.TestCase):
    """contribute.js is on every page; account.js is fetched only for a reader who is signed in or asks to be."""

    def test_the_hook_waits_for_the_flag_and_a_reason(self):
        with open(os.path.join(HERE, 'contribute.js'), encoding='utf-8') as fh: src = fh.read()
        self.assertIn("SCRIPT.getAttribute('data-acct') != null", src)
        self.assertEqual(src.count("'account.js'"), 1)
        self.assertRegex(src, r"if \(ACCT\) \{\n\s+if \(readKept\('ise-session'\)\.access_token \|\| /\[#&\?\]\(code\|access_token\|error\|error_description\)=/", 'loaded for a kept sign-in or a return from one')
        self.assertIn("ACCT ? el('a', 'Sign in to count it', {'class': 'signin', href: UP + 'account.html'})", src)
        self.assertEqual(src.count('if (signed()) return;'), 2, 'the thumbs and the rating both step aside for a signed-in reader')
        with open(JS, encoding='utf-8') as fh: acct = fh.read()
        self.assertIn("SESSION = 'ise-session'", acct, 'the two scripts name the kept sign-in alike')
        self.assertIn("VOTES = 'ise-votes', RATINGS = 'ise-ratings'", acct)
        self.assertIn('root.ISEContribute.showKept', acct)


class TestNoScoreReadsAnAccount(unittest.TestCase):
    """A vote shows what is popular and moves no score, whoever cast it and however it was counted."""

    def imports(self, path):
        with open(path, encoding='utf-8') as fh: tree = ast.parse(fh.read())
        out = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import): out |= {a.name.split('.')[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.module: out.add(n.module.split('.')[0])
        return out

    def test_only_the_builder_imports_it_and_it_imports_nothing_of_the_sites(self):
        mine = {f[:-3] for f in os.listdir(HERE) if f.endswith('.py')}
        self.assertEqual(self.imports(os.path.join(HERE, 'signin.py')) & mine, set())
        self.assertEqual(self.imports(os.path.join(HERE, 'signin_rig.py')) & mine, set())
        users = sorted(f for f in os.listdir(HERE) if f.endswith('.py') and not f.startswith('test_') and 'signin' in self.imports(os.path.join(HERE, f)))
        self.assertEqual(users, ['render_site.py'])

    def test_no_scorer_names_the_count_or_the_settings(self):
        scorers = ['score_reference.py', 'tally.py', 'outcome.py', 'evidence.py', 'confidence.py', 'sensitivity.py', 'reasonrank.py', 'similarity.py',
                   'integrity.py', 'consensus.py', 'engagement.py', 'history.py', 'market.py', 'wars.py', 'recount.py', 'personal.py', 'views.py']
        for f in scorers:
            with open(os.path.join(HERE, f), encoding='utf-8') as fh: src = fh.read()
            for word in ('account_votes', 'signin', 'vote_github'):
                self.assertNotIn(word, src, f)
        self.assertGreater(len(scorers), 10)

    def test_a_count_from_accounts_moves_no_score(self):
        """The same pages built with and without a count: every score, truth score and place in a ranking is the same."""
        import ise_tables as IT, render_site as RS
        root = tempfile.mkdtemp(prefix='ise-signin-score-'); self.addCleanup(shutil.rmtree, root, True)
        self.addCleanup(setattr, RS, 'ACCT', dict(SIGNIN.OFF))     # the nightly check runs every test in one process
        src = os.path.join(root, 'src')
        pages = [dict(key='a', kind='belief', text='Cities should plant more street trees.', topic='t'),
                 dict(key='r1', kind='claim', text='Trees cool the streets beneath them.', parent='a'),
                 dict(key='r2', kind='claim', text='Trees cost money to water and prune.', parent='a')]
        edges = [dict(page='a', section='argument', side='agree', claim='r1'), dict(page='a', section='argument', side='disagree', claim='r2')]
        IT.write_csv(pages, edges, src, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='')])
        plain, _ = RS.build(src, os.path.join(root, 'plain'), signin=ON)
        SIGNIN.write_counts(src, [{'key': 'r2', 'on': '', 'agree': 900, 'disagree': 0, 'latest': '2026-12-27'}, {'key': 'r2', 'on': 'a', 'agree': 0, 'disagree': 900, 'latest': '2026-12-27'}])
        voted, _ = RS.build(src, os.path.join(root, 'voted'), signin=ON)
        self.assertEqual(voted.votes['r2'], {'agree': 900, 'disagree': 0})
        for p in plain.specs:
            self.assertEqual((plain.truth(p), plain.score(p)), (voted.truth(p), voted.score(p)), plain.key[p])
        for name in ('p/a.json', 'api/v1/beliefs.json'):
            with open(os.path.join(root, 'plain', name), encoding='utf-8') as fh: a = fh.read()
            with open(os.path.join(root, 'voted', name), encoding='utf-8') as fh: b = fh.read()
            self.assertEqual(a, b, name)


if __name__ == '__main__':
    unittest.main()
