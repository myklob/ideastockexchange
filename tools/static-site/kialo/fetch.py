"""Fetch a person's public Kialo debates, keeping only that person's own claims.

Kialo's page for a public debate loads three things with no sign-in: the debate's details, every claim with where
it sits, and who took part. This reads the same three, hands them to read.from_graph, and writes what comes back to
debates/<id>.json: the account's own claims whose every claim above them is the account's too, and, apart, the
account's claims that answer somebody else's. Nobody else's words are written anywhere.

Kialo has no public list of one person's debates. `--find` asks its public search for each word in WORDS and keeps
every debate whose latest edit was the account's, which finds the debates a person works on alone and misses one
where somebody else edited last; pass the ids of any others.

    python3 kialo/fetch.py ACCOUNT --find            list the account's debates the search shows
    python3 kialo/fetch.py ACCOUNT ID [ID ...]       fetch those debates
    python3 kialo/fetch.py ACCOUNT --find --fetch    both
    python3 kialo/fetch.py ACCOUNT ID --raw DIR      also keep what Kialo sent, whole, as DIR/<id>.json
    python3 kialo/fetch.py ACCOUNT --reread DIR      write debates/ again from the files in DIR, fetching nothing

One request a second, a plain browser name, and nothing about this site or its owner in any request. A debate that
needs a sign-in is reported and skipped.

What Kialo sends holds every participant's words. The account's replies to other people are brought in under a
restatement of each claim they answer, and whoever writes the restatement has to read the claim, so --raw keeps the
whole reply for that. DIR must be outside this repository: a folder inside it is refused, because those words are
other people's and are never committed.
"""
import datetime, json, os, subprocess, sys, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.realpath(os.path.join(HERE, '..', '..', '..'))
DEBATES = os.path.join(HERE, 'debates')
sys.path.insert(0, os.path.dirname(HERE))
from kialo import read as KR

API = 'https://www.kialo.com/api/v1/'
AGENT = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'
PAUSE = 1.0
WORDS = ('should', 'we', 'pro/con', 'kialo', 'debate', 'policy', 'government', 'party', 'vote', 'democracy', 'law', 'tax',
         'trade', 'war', 'immigration', 'housing', 'school', 'religion', 'science', 'evidence', 'media', 'internet')


def get(path):
    """One public address as JSON, or {} when it does not answer with JSON. curl is used because it already
    follows the machine's proxy settings."""
    r = subprocess.run(['curl', '-sS', '-L', '-m', '120', '-A', AGENT, '-H', 'Accept: application/json', API + path],
                       capture_output=True, text=True)
    time.sleep(PAUSE)
    try: return json.loads(r.stdout)
    except ValueError: return {}


def find(account, words=WORDS):
    found = {}
    for w in words:
        d = get('discussions/search?' + urllib.parse.urlencode({'text': w, 'language': 'en', 'maxResults': 10000, 'showAll': 'true'}))
        hits = {h['id']: h for h in d.get('hits', [])}
        for who in d.get('discussionIdentityInfos', []):
            h = hits.get(who.get('discussionId'))
            if h and who.get('accountId') == account: found[h['id']] = h.get('title', '')
    return found


def outside(folder):
    """The folder as a full path, or None when it is inside this repository, where other people's words do not go."""
    full = os.path.realpath(folder)
    return None if (full + os.sep).startswith(REPO + os.sep) else full


def read_raw(account, raw, today):
    if 'discussion' not in raw.get('discussion', {}) or 'claims' not in raw.get('graph', {}): return None
    d = KR.from_graph(raw['discussion'], raw['graph'], raw.get('participants'), account)
    d['fetched'] = today
    return d


def fetch(account, ident, today, keep=None):
    raw = {'discussion': get(f'discussions/{ident}'), 'graph': get(f'discussiongraph?discussionId={ident}'),
           'participants': get(f'discussions/{ident}/participants')}
    d = read_raw(account, raw, today)
    if d is not None and keep:
        os.makedirs(keep, exist_ok=True)
        with open(os.path.join(keep, f'{ident}.json'), 'w', encoding='utf-8') as fh: json.dump(raw, fh)
    return d


def fetched(ident, folder=None):
    """The day the debate's file says it was fetched, so that reading a kept copy again does not move it."""
    try:
        with open(os.path.join(folder or DEBATES, f'{ident}.json'), encoding='utf-8') as fh:
            return json.load(fh).get('fetched', '')
    except (OSError, ValueError): return ''


def write(d, folder=None):
    folder = folder or DEBATES
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, f'{d["id"]}.json'), 'w', encoding='utf-8') as fh:
        json.dump(d, fh, indent=1, ensure_ascii=False)
        fh.write('\n')


def said(d):
    return (f'{d["id"]} {len(d["claims"])} claims kept, {len(d["under_others"])} answer somebody else under '
            f'{len(d.get("others", []))} claims of theirs, {d["left_out"]["others"]} other people\'s left out')


def main(argv):
    def opt(name):
        return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else None
    keep, again = opt('--raw'), opt('--reread')
    args = [a for a in argv if not a.startswith('--') and a not in (keep, again)]
    if not args: sys.exit(__doc__)
    account, ids = args[0], args[1:]
    today = datetime.date.today().isoformat()
    for folder in (keep, again):
        if folder and not outside(folder): sys.exit(f'{folder} is inside the repository; what Kialo sends holds other people\'s words and is kept outside it')
    if again:
        for f in sorted(os.listdir(again), key=lambda n: (len(n), n)):
            if not f.endswith('.json') or (ids and f[:-5] not in ids): continue
            with open(os.path.join(again, f), encoding='utf-8') as fh: raw = json.load(fh)
            d = read_raw(account, raw, fetched(f[:-5]) or today)
            if d is None or not (d['claims'] or d['under_others']):
                print(f[:-5], 'holds nothing of the account\'s; no file written')
                continue
            write(d)
            print(said(d))
        return
    if '--find' in argv:
        found = find(account)
        for i, title in sorted(found.items()): print(i, title)
        if '--fetch' in argv: ids += [str(i) for i in found]
    for ident in ids:
        d = fetch(account, ident, today, keep and outside(keep))
        if d is None:
            print(ident, 'did not open without a sign-in; skipped')
            continue
        write(d)
        print(said(d))


if __name__ == '__main__': main(sys.argv[1:])
