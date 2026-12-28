"""One reader's whole trip through accounts, in a real browser against the practice copy (signin_rig.py).

    python3 signin_trip.py <path to the GoTrue binary> [<folder for pictures of each screen>]

builds a three-page site with accounts on, starts the practice database, the data API and the real sign-in service
behind it, and runs signin_trip.js: a thumb kept in the browser, signing in from its note with the code from the
email, setting the account up, votes made public and private, a rating, the account page, what a stranger sees,
signing out, signing in again by the link in an email, a link with a session written into it and a link opened in a
browser that did not ask for it (neither signs anybody in), and deleting the account. It prints each step with PASS
or FAIL and exits non-zero if any failed.

It is run by hand, before anything about accounts is published, and is not part of the test suite: it needs two
things the suite's runner does not have. Playwright (`require('playwright')` under node, with its Chromium), and the
sign-in service's binary, which is built from its source: fetch github.com/supabase/auth with `go mod download`, copy
the source out of the module cache, delete the `replace github.com/joho/godotenv` line from its go.mod and
`GOFLAGS=-mod=mod go build -o auth .` there. The first run of it found that the database's pace rule refused a
reader's first click after bringing their thumbs in, which no test of the rule alone had shown.
"""
import json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ise_tables as IT, render_site as RS, signin_rig as RIG


def site(root, cfg):
    """Three pages with accounts on, and a nightly count that differs from what the practice database holds, so the
    trip can tell the count a visitor is shown from the one a signed-in reader is."""
    src, out = os.path.join(root, 'src'), os.path.join(root, 'site')
    pages = [dict(key='street-trees', kind='belief', text='Cities should plant more street trees.', topic='t'),
             dict(key='trees-cool-streets', kind='claim', text='Trees cool the streets beneath them.', parent='street-trees'),
             dict(key='trees-cost-money', kind='claim', text='Trees cost money to water and prune.', parent='street-trees')]
    edges = [dict(page='street-trees', section='argument', side='agree', claim='trees-cool-streets'),
             dict(page='street-trees', section='argument', side='disagree', claim='trees-cost-money')]
    IT.write_csv(pages, edges, src, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='')])
    with open(os.path.join(src, 'account_votes.csv'), 'w', encoding='utf-8') as fh:
        fh.write('key,on,agree,disagree,latest\nstreet-trees,,2,1,2026-12-27\n')
    c, broken = RS.build(src, out, signin=cfg)
    if broken: raise SystemExit(f'broken links: {broken}')
    return out


def main(argv):
    if len(argv) not in (1, 2) or not os.path.exists(argv[0]):
        print(__doc__)
        return 2
    root = tempfile.mkdtemp(prefix='ise-signin-trip-')
    practice = RIG.Practice(os.path.join(root, 'site'), os.path.abspath(argv[0]))
    try:
        site(root, dict(practice.config, signin=['email', 'google']))
        with open(os.path.join(root, 'practice.json'), 'w', encoding='utf-8') as fh:
            json.dump({'site': practice.site.url, 'api': practice.api.url, 'key': RIG.KEY}, fh)
        return subprocess.run(['node', os.path.join(HERE, 'signin_trip.js'), root] + [os.path.abspath(a) for a in argv[1:]]).returncode
    finally:
        practice.stop()
        shutil.rmtree(root, True)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
