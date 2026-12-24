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

One request a second, a plain browser name, and nothing about this site or its owner in any request. A debate that
needs a sign-in is reported and skipped.
"""
import datetime, json, os, subprocess, sys, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import read as KR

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


def fetch(account, ident, today):
    raw = {'discussion': get(f'discussions/{ident}'), 'graph': get(f'discussiongraph?discussionId={ident}'),
           'participants': get(f'discussions/{ident}/participants')}
    if 'discussion' not in raw['discussion'] or 'claims' not in raw['graph']: return None
    d = KR.from_graph(raw['discussion'], raw['graph'], raw['participants'], account)
    d['fetched'] = today
    return d


def write(d, folder=None):
    folder = folder or os.path.join(HERE, 'debates')
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, f'{d["id"]}.json'), 'w', encoding='utf-8') as fh:
        json.dump(d, fh, indent=1, ensure_ascii=False)
        fh.write('\n')


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args: sys.exit(__doc__)
    account, ids = args[0], args[1:]
    today = datetime.date.today().isoformat()
    if '--find' in sys.argv:
        found = find(account)
        for i, title in sorted(found.items()): print(i, title)
        if '--fetch' in sys.argv: ids += [str(i) for i in found]
    for ident in ids:
        d = fetch(account, ident, today)
        if d is None:
            print(ident, 'did not open without a sign-in; skipped')
            continue
        write(d)
        print(ident, len(d['claims']), 'claims kept,', len(d['under_others']), 'answer somebody else,', d['left_out']['others'], "other people's left out")
