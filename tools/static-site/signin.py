"""Reader accounts: what the build is told about them, and the nightly count of public votes.

A reader can sign in and keep thumbs and ratings in an account in place of the browser (account.js). The accounts
live in a database outside this repository, a Supabase project holding signin.sql. The build is told about it by
signin.csv, beside this file, and **until that file names a project the site has no accounts**: no page loads
account.js, no page says Sign in, and nothing is asked of any service.

    kind,value
    project,https://abcdefghijklmnop.supabase.co     the project's address
    key,sb_publishable_...                           its public key, the one meant to sit in a page
    signin,email                                     a way to sign in, one to a line: email, google, facebook, github
    age,18                                           the age an account is for (18 when the line is left out)

The key is public by design: what a reader may read or change is decided in the database, by signin.sql. A secret
key is refused here, because a page cannot hold a secret.

What the repository keeps of the accounts is one file, content/account_votes.csv: how many public votes each item has
and the day of the latest, with no name and no account in it, written by `python3 signin.py counts <content>` from
the nightly job. A reader who makes a vote private or deletes an account is then out of the next count, and nothing in
the repository's history says whose a vote was. Names stay in the database, where deleting is real.

No vote moves a score. This module imports nothing of the site's and no scorer imports it (test_signin.py).
"""
import base64, csv, datetime, json, os, re, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, 'signin.csv')
COUNTS = 'account_votes.csv'
COUNT_FIELDS = ['key', 'on', 'agree', 'disagree', 'latest']
GROUP = 5000                          # items asked about at once, which is as many as the database answers for
MOST = 4 * 1024 * 1024                # bytes of one answer that will be read: 5,000 lines are under a million
CEILING = 10 ** 7                     # more votes than this on one item is not a count anybody cast
PAGE = 'account.html'
TITLE = 'My account'
SCRIPT = 'account.js'
DATA = 'signin.json'
SIGNIN = ('email', 'google', 'facebook', 'github')
OFF = {'project': '', 'key': '', 'signin': [], 'age': 18}
KEY = re.compile(r'[a-z0-9][a-z0-9-]{0,99}')


def _secret(key):
    """Whether a key is one that must never be in a page: Supabase's secret keys, by their prefix or by the role in them."""
    if key.startswith('sb_secret_'): return True
    parts = key.split('.')
    if len(parts) != 3: return False
    try: role = json.loads(base64.urlsafe_b64decode(parts[1] + '=' * (-len(parts[1]) % 4))).get('role')
    except Exception: return False
    return role != 'anon'


def read(path=None):
    """signin.csv as {'project', 'key', 'signin', 'age'}. A file with its heading only, or no file, is OFF. A line
    that cannot be used stops the build with what is wrong, because the alternative is a page that says Sign in and
    cannot."""
    path = path or FILE
    cfg = dict(OFF, signin=[])
    if not os.path.exists(path): return cfg
    with open(path, newline='', encoding='utf-8-sig') as fh:
        for n, d in enumerate(csv.DictReader(fh), 2):
            kind, value = (d.get('kind') or '').strip().lower(), (d.get('value') or '').strip()
            if not kind and not value: continue
            where = f'{os.path.basename(path)} line {n}'
            if kind == 'project':
                if not re.fullmatch(r'https://[a-z0-9][a-z0-9.-]*[a-z0-9]', value): raise ValueError(f'{where}: a project is an https address with nothing after its name, such as https://abcd.supabase.co')
                cfg['project'] = value
            elif kind == 'key':
                if _secret(value): raise ValueError(f'{where}: that is a secret key. A page can hold only the public (publishable or anon) key')
                if not re.fullmatch(r'[A-Za-z0-9._-]{20,600}', value): raise ValueError(f'{where}: that does not look like a project key')
                cfg['key'] = value
            elif kind == 'signin':
                if value.lower() not in SIGNIN: raise ValueError(f'{where}: a way to sign in is one of {", ".join(SIGNIN)}')
                if value.lower() not in cfg['signin']: cfg['signin'].append(value.lower())
            elif kind == 'age':
                if not value.isdigit() or not 13 <= int(value) <= 21: raise ValueError(f'{where}: an age is a whole number from 13 to 21')
                cfg['age'] = int(value)
            else:
                raise ValueError(f'{where}: a line is a project, a key, a signin or an age, not {kind!r}')
    if (cfg['project'] or cfg['key'] or cfg['signin']) and not on(cfg):
        raise ValueError(f'{os.path.basename(path)}: accounts need a project, a key and at least one signin line, and one of them is missing')
    return cfg


def on(cfg):
    """Whether this build has accounts: a project, its public key and a way to sign in are all named."""
    return bool(cfg and cfg.get('project') and cfg.get('key') and cfg.get('signin'))


def for_page(cfg):
    """data/signin.json: what account.js is told. All of it is public."""
    return {'project': cfg['project'], 'key': cfg['key'], 'signin': list(cfg['signin']), 'age': cfg['age']}


def host(cfg):
    return re.sub(r'^https://', '', cfg.get('project') or '')


# ------------------------------------------------------------------------------------------- the nightly count
def tally(cfg, ids, opener=None):
    """The public votes on the listed items (a page's address, or 'page other-page' for a page as it is listed on
    another), asked of the database's own function for it 5,000 at a time: rows of (key, on, agree, disagree, latest).
    Anyone may ask; the answer holds no name. The site asks about its own pages and never for everything there is,
    because anybody with an account can vote on an address that is only shaped like a page's. An answer that is not
    what was asked for (not a list, a line twice, a line for something not asked about, more than there is room for)
    stops the count, so the file from the night before stands."""
    ids, rows, seen = list(ids), [], set()
    for at in range(0, len(ids), GROUP):
        group = ids[at:at + GROUP]
        req = urllib.request.Request(cfg['project'] + '/rest/v1/rpc/tally', data=json.dumps({'ids': group}).encode('utf-8'), method='POST',
                                     headers={'apikey': cfg['key'], 'Authorization': 'Bearer ' + cfg['key'], 'Content-Type': 'application/json'})
        with (opener or urllib.request.urlopen)(req, timeout=60) as r: body = r.read(MOST + 1)
        if len(body) > MOST: raise ValueError(f'the count is more than {MOST} bytes for {len(group)} items: nothing was written')
        try: answer = json.loads(body.decode('utf-8'))
        except (ValueError, RecursionError) as e: raise ValueError(f'the count could not be read ({type(e).__name__}): nothing was written')
        if not isinstance(answer, list): raise ValueError('the count is not a list of lines: nothing was written')
        asked = set(group)
        for d in clean(answer):
            item = d['key'] + (' ' + d['on'] if d['on'] else '')
            if item not in asked or item in seen: raise ValueError(f'the count has a line that was not asked for, or one twice ({item}): nothing was written')
            seen.add(item)
            rows.append(d)
    return sorted(rows, key=lambda d: (d['key'], d['on']))


def known(content):
    """The addresses of the site's pages, and each (listed page, page it is listed on), read from the tables as plain
    files. A vote can be cast for any address that is shaped like one, so the count is held to the ones that exist."""
    def rows(name):
        with open(os.path.join(content, name), newline='', encoding='utf-8') as fh: yield from csv.DictReader(fh)
    pages = {r['key'] for r in rows('pages.csv') if r.get('key')}
    return pages, {(r['claim'], r['page']) for r in rows('edges.csv') if r.get('claim') in pages and r.get('page') in pages}


def real(rows, pages, listed):
    """The rows that are about a page of the site, or about a page as it is listed on another."""
    return [d for d in rows if d['key'] in pages and (not d['on'] or (d['key'], d['on']) in listed)]


DAY = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}')          # the ten digits and no other script's


def a_day(text):
    """Whether the text is a day there has been: a real date, and not after tomorrow."""
    try: day = datetime.date.fromisoformat(text)
    except ValueError: return False
    return day <= datetime.datetime.now(datetime.timezone.utc).date() + datetime.timedelta(days=1)


def clean(rows):
    """Only rows this site could show: two page addresses, two counts and a day. The database is outside the
    repository, so what it answers is checked as anything typed by a stranger would be."""
    out = []
    for r in rows if isinstance(rows, list) else []:
        if not isinstance(r, list) or len(r) != 5: continue
        key, onto, agree, disagree, latest = r
        if not (isinstance(key, str) and KEY.fullmatch(key) and isinstance(onto, str) and (onto == '' or KEY.fullmatch(onto))): continue
        if not all(isinstance(n, int) and not isinstance(n, bool) and 0 <= n <= CEILING for n in (agree, disagree)) or agree + disagree == 0: continue
        if not (isinstance(latest, str) and DAY.fullmatch(latest) and a_day(latest)): continue
        out.append({'key': key, 'on': onto, 'agree': agree, 'disagree': disagree, 'latest': latest})
    return sorted(out, key=lambda d: (d['key'], d['on']))


def read_counts(content):
    """content/account_votes.csv as rows of {'key', 'on', 'agree', 'disagree', 'latest'}; none when there is no file."""
    path = os.path.join(content, COUNTS)
    if not os.path.exists(path): return []
    with open(path, newline='', encoding='utf-8') as fh:
        return clean([[d.get('key', ''), d.get('on', ''), int(d['agree']) if (d.get('agree') or '').isdigit() else -1,
                       int(d['disagree']) if (d.get('disagree') or '').isdigit() else -1, d.get('latest', '')] for d in csv.DictReader(fh)])


def write_counts(content, rows):
    """Write the count, and say whether it differs from the one that was there."""
    path = os.path.join(content, COUNTS)
    before = read_counts(content)
    if rows == before and (rows or not os.path.exists(path)): return False
    with open(path, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, COUNT_FIELDS, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    return True


def merged(votes, relevance, latest, rows, pages=None):
    """The votes a page shows, with the public votes from accounts added to the ones recorded through GitHub. Returns
    (truth counts, relevance counts, latest, github): `github` is what each thumb had before the accounts were added,
    keyed as a thumb is ('key' or 'key on'), which account.js needs to show a signed-in reader a count that is live.
    A count for a page the site no longer has (`pages`, the addresses it has) is left out."""
    if pages is not None: rows = [d for d in rows if d['key'] in pages and (not d['on'] or d['on'] in pages)]
    votes = {k: dict(v) for k, v in votes.items()}
    relevance = {k: dict(v) for k, v in relevance.items()}
    latest = dict(latest)
    github = {k: dict(v) for k, v in votes.items()}
    github.update({f'{k} {o}': dict(v) for (k, o), v in relevance.items()})
    for d in rows:
        into = relevance.setdefault((d['key'], d['on']), {'agree': 0, 'disagree': 0}) if d['on'] else votes.setdefault(d['key'], {'agree': 0, 'disagree': 0})
        into['agree'] += d['agree']
        into['disagree'] += d['disagree']
        if not d['on']: latest[d['key']] = max(latest.get(d['key'], ('', '')), (d['latest'], ''))
    return votes, relevance, latest, github


# -------------------------------------------------------------------------------------------- what a page says
def privacy(cfg):
    """The notes the privacy page carries once accounts are on, as (heading, html, id): what is kept, where, who sees
    it and how it is removed. Each sentence is something signin.sql or account.js does, and test_signin.py holds
    the two to each other where a test can."""
    ways = [w for w in cfg['signin'] if w != 'email']
    names = {'google': 'Google', 'facebook': 'Facebook', 'github': 'GitHub'}
    others = ' or '.join(names[w] for w in ways)
    notes = [
        ('What an account keeps', 'An account is optional. It keeps the email address you signed in with, the name you chose, each thumb and each '
         'rating from 1 to 10 with the time you gave it, and whether each is public or private. It keeps no password, because there is none.', 'accounts'),
        ('Who sees a vote', 'You choose, for the account and for any one vote. A public vote is counted beside its thumb and listed under your name, '
         'where anyone can see it. A private vote is shown to you alone and is in no count. Your email address is shown to nobody. A name belongs to '
         'one account: no second account can take a name that differs from yours only in capitals, accents, spaces or punctuation.'),
        ('Where it is kept', f'In a database run for this site by Supabase, at <span class="mono">{host(cfg)}</span>, which your browser talks to once you '
         'sign in or ask to. A page asks it for nothing before that. Your browser keeps the sign-in in its own storage so that you stay signed in.'),
        ('Removing it', f'<a href="{PAGE}">{TITLE}</a> lists everything kept for you. There you can make a vote private, remove it, download a copy '
         'of everything, or delete the account, which removes the sign-in, the name and every vote and rating at once. Each night the site '
         'records how many public votes each claim has, with no name, so a vote you remove is out of the next count.'),
    ]
    if 'email' in cfg['signin']:
        notes.append(('Signing in by email', 'The code or link is sent by an email service on this site&rsquo;s behalf, which sees your address and the message.'))
    if ways:
        notes.append((f'Signing in with {others}', f'{others} learns that you signed in to this site and when, and tells the account service your email '
                      f'address, name and picture as {others} has them. This site shows only the name you choose here. Nothing you vote on is sent to {others}.'))
    return notes


CSS = (
    'dialog.acct{border:1px solid var(--line);border-radius:6px;padding:18px 20px;width:min(30rem,92vw);background:var(--paper);color:var(--ink);font:15px/1.5 var(--sans)}'
    'dialog.acct::backdrop{background:rgba(0,0,0,.4)}'
    '.acct-form{display:grid;gap:9px;position:relative}.acct-form h2{margin:0 3.5rem 0 0;font:700 20px/1.3 var(--sans);background:none;color:var(--ink);padding:0}.acct-form p{margin:0}'
    '.acct-form label{font-weight:600;font-size:14px}.acct-form label.pick{font-weight:400;display:block;margin:3px 0}'
    '.acct-form input:not([type=radio]):not([type=checkbox]){font:inherit;padding:7px 9px;border:1px solid var(--line);border-radius:4px;width:100%;box-sizing:border-box;background:var(--paper);color:var(--ink)}'
    '.acct-form fieldset{border:1px solid var(--line);border-radius:4px;margin:0;padding:6px 11px 8px}.acct-form legend{font-weight:600;font-size:14px;padding:0 4px}'
    '.acct-form.inline{max-width:30rem;margin:10px 0}'
    '.go{font:600 15px/1.3 var(--sans);padding:8px 14px;border:1px solid var(--navy);border-radius:4px;background:var(--navy);color:var(--paper);cursor:pointer;text-align:center;display:inline-block}'
    '.go.provider{background:transparent;color:var(--navy)}.go[disabled]{opacity:.55;cursor:default}'
    'button.lk{font:inherit;background:none;border:0;padding:0;color:var(--navy);cursor:pointer;text-decoration:underline}'
    'button.lk.danger{color:var(--dis-ink)}'
    '.acct-form button.x{position:absolute;top:0;right:0;font:inherit;font-size:13px;background:none;border:0;padding:0;color:var(--mute);cursor:pointer;text-decoration:underline}'
    '#account-app .acts{margin:10px 0}#account-app section:first-child{margin-top:14px}.vn.mine{margin-left:.4em}'
    'table.acct-list{width:100%;border-collapse:collapse}table.acct-list th{text-align:left}table.acct-list td.t{width:100%}table.acct-list td.u{white-space:nowrap}'
    '@media (max-width:640px){table.acct-list thead{display:none}table.acct-list tr{display:block;padding:8px 0;border-top:1px solid var(--line)}'
    'table.acct-list td{display:inline-block;border:0;padding:2px 10px 2px 0;width:auto}table.acct-list td.t{display:block}}'
)


def main(argv):
    if len(argv) == 2 and argv[0] == 'counts':
        cfg = read()
        if not on(cfg):
            print('accounts are off: nothing to count')
            return 0
        pages, listed = known(argv[1])
        rows = real(tally(cfg, sorted(pages) + sorted(f'{claim} {page}' for claim, page in listed)), pages, listed)
        print(('written: ' if write_counts(argv[1], rows) else 'no change: ') + f'{len(rows)} items with a public vote')
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
