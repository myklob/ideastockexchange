"""A belief as a topic file that Ameliorate opens (ameliorate/<key>.json).

The owner, December 2026, of six other projects for mapping arguments: "search these projects for ways we could integrate
our efforts, merge, share resources, share code, get our APIs to do stuff together". Ameliorate (Joel Keyser, MIT
License) lets anyone open a topic file in its playground with no account, so a file it can read is the one connection
that asks nothing of either side's maintainer.

The shape was read from Ameliorate's own source on 2026-12-24 (src/common/topic.ts, node.ts and edge.ts; the loader is
src/web/topic/loadStores.ts), and a file of this shape, made from made-up sentences, was opened in its playground that day.
Three stores, each with the version it was written at, so an older file is migrated when Ameliorate changes: `topic`,
`diagram` (nodes and edges) and `views` (what is shown first).

How a belief page becomes a topic:

  the belief, when it says what should be done    a solution
  any other belief                                a custom node named Belief
  a benefit, a cost                               a benefit, a detriment, caused by the solution or tied to the belief
  a reason or finding for, against                a support, a critique of the belief's root claim, and so on down
  an obstacle                                     an obstacle, impeding the solution or tied to the belief
  a compromise                                    a mitigation tied to the solution or the belief

Ameliorate's text for a node holds 200 characters, so a longer sentence is cut at a word and stands whole in the node's
notes above the address of its page here. A justification there is a tree, so a claim listed under two pages is two
nodes, and a claim met again beneath itself is not walked again. LEFT_OUT has no counterpart there.

Ameliorate gives every node and edge a new id when it opens a file and keeps their notes, so the notes are what tells a
line drawn there from one of these. A node's hold its sentence and then a line that starts with FROM: its page's address and
a mark of the sentence (mark), so the words can be told from whatever a person types around them. An edge's hold what it was
listed as. bring.js reads both, on outline.html, and turns what was added or changed there into a Reason Outline.

No score is in the file. A score there is one reader's typed opinion from 1 to 9, and a number of this site's put in its
place would read as a person's. Nothing here reads a score or is read by one: the builder hands this module plain lists
and it imports nothing of the site's.
"""
import json, re, uuid

TOPIC, DIAGRAM, VIEWS = 1, 28, 3        # the versions of Ameliorate's three stores this shape was read at
TEXT, NOTES, DEPTH = 200, 10000, 3      # its limit on a node's text and notes; how many steps down reasons are followed
LEFT_OUT = 'scores, linkage, importance and uniqueness pages, predictions, interests, and reasons more than three steps down'
COSTS, REASONS = 'Costs and benefits', 'Reasons for and against'     # the two views a file opens with
# In the notes of every node and edge written here, and in the same words in bring.js, which reads them back
FROM = 'On the Idea Stock Exchange'
HERE = 'Listed on the Idea Stock Exchange '
LISTED = {'benefit': 'as a benefit', 'detriment': 'as a cost', 'obstacle': 'as an obstacle for supporters',
          'obstacle against': 'as an obstacle for opponents', 'mitigation': 'as a compromise', 'support': 'for the claim it points to', 'critique': 'against the claim it points to'}
SPACE = uuid.UUID('6f1c8a52-6f0b-5d0e-9c53-3f0f8d7a2b41')
NODES = ('solution', 'custom', 'benefit', 'detriment', 'obstacle', 'mitigation', 'rootClaim', 'support', 'critique')
EDGES = ('causes', 'impedes', 'relatesTo', 'supports', 'critiques')


def short(words):
    """A sentence as a node's text: whole when it fits, and cut at a word when it does not."""
    words = ' '.join(str(words).split())
    if len(words) <= TEXT: return words
    return words[:TEXT - 3].rsplit(' ', 1)[0].rstrip(' ,;:') + '...'


def mark(words):
    """A sentence's length and a sum of its letters, which bring.js works out again to tell whether a box still has its
    words and to find the sentence among whatever a person typed around it. Letters are counted the way a browser counts
    them, and those nobody can see are left out, as they are there."""
    words = ' '.join(re.sub(r'[\x00-\x08\x0e-\x1f\x7f\u180e\u200b\u2060\ufeff\ufffe\uffff]', '', str(words)).split()).encode('utf-16-le')
    letters = [words[i] + 256 * words[i + 1] for i in range(0, len(words), 2)]
    total = 0
    for x in letters: total = (total * 31 + x) % 2 ** 32
    return f'{len(letters)}.{total:x}'


def signed(words, address=None, belief=False):
    """The last line of a box's notes: where its claim stands here, and its mark."""
    return f'{FROM}{": " + address if address else ""} (keep this line: {"belief " if belief else ""}{mark(words)})'


def topic(key, words, action, listed, parts, url=None, about=''):
    """The topic file of one belief.

    key: the belief's key. words: its sentence. action: whether it says what should be done. listed(page): what is filed
    on a page as a reason or a finding, each (page or None, words, side), side +1 for and -1 against; None asks for the
    belief's own. parts: its benefits, costs, obstacles and compromises, each (a name in LISTED, page or None, words). url(page): the
    page's address, None for the belief's own."""
    nodes, edges = [], []

    def ident(*path): return str(uuid.uuid5(SPACE, '/'.join(str(x) for x in (key,) + path)))

    def node(kind, text, page, *path, own=False, argued=None, custom=None):
        whole = ' '.join(str(text).split())
        at = url(page) if url and (own or page is not None) else None
        last = '' if kind == 'rootClaim' else signed(whole, at, own)
        notes = whole[:NOTES - len(last) - 2] + '\n\n' + last if last else ''
        data = {'customType': custom, 'text': short(whole), 'notes': notes}
        if argued: data['arguedDiagramPartId'] = argued
        nodes.append({'id': ident('n', *path), 'type': kind, 'data': data})
        return nodes[-1]['id']

    def edge(kind, a, b, listed, argued=None):
        data = {'customLabel': None, 'notes': HERE + LISTED[listed] + '.'}
        if argued: data['arguedDiagramPartId'] = argued
        edges.append({'id': ident('e', kind, a, b), 'type': kind, 'sourceId': a, 'targetId': b, 'data': data})

    root = node('solution' if action else 'custom', words, None, 'root', own=True, custom=None if action else 'Belief')
    for i, (listed_as, page, text) in enumerate(parts):
        kind = listed_as.split()[0]
        n = node(kind, text, page, kind, i)
        if kind == 'mitigation' or not action: edge('relatesTo', n, root, listed_as)
        elif kind == 'obstacle': edge('impedes', n, root, listed_as)
        else: edge('causes', root, n, listed_as)
    said = nodes[0]['data']['text']
    claim = node('rootClaim', f'"{said}" is an important {"Solution" if action else "Belief"} in this topic', None, 'claim', argued=root)

    def under(page, above, path, seen):
        if len(path) >= DEPTH: return
        for i, (child, text, side) in enumerate(listed(page)):
            here = path + (i,)
            kind = 'support' if side > 0 else 'critique'
            n = node(kind, text, child, 'why', *here, argued=root)
            edge('supports' if side > 0 else 'critiques', n, above, kind, argued=root)
            if child is not None and child not in seen: under(child, n, here, seen | {child})
    under(None, claim, (), frozenset())
    # Ameliorate opens a file on costs and benefits and hides reasons until a view that shows them is picked, so the
    # file carries one of each, named for what it shows
    views = [{'id': ident('v', i)[:22], 'type': 'quick', 'title': title, 'order': i, 'viewState': {'format': 'diagram', 'categoriesToShow': [shows]}}
             for i, (title, shows) in enumerate(((COSTS, 'breakdown'), (REASONS, 'justification')))]
    return {'topic': {'state': {'topic': {'description': about}}, 'version': TOPIC},
            'diagram': {'state': {'nodes': nodes, 'edges': edges, 'userScores': {}}, 'version': DIAGRAM},
            'views': {'state': {'views': views, 'selectedViewId': views[0]['id']}, 'version': VIEWS}}


def faults(t):
    """What Ameliorate's own schema would refuse in a topic file, as sentences; nothing when it is sound."""
    out = []
    for k in ('topic', 'diagram', 'views'):
        if not isinstance(t.get(k), dict) or not isinstance(t[k].get('version'), int) or not isinstance(t[k].get('state'), dict): out.append(f'{k} is missing')
    if out: return out
    ids, st = set(), t['diagram']['state']
    uu = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')
    for n in st['nodes']:
        d = n['data']
        if not uu.match(n['id']) or n['id'] in ids: out.append(f'node id {n["id"]} is not a UUID of its own')
        ids.add(n['id'])
        if n['type'] not in NODES: out.append(f'node {n["id"]} has type {n["type"]!r}')
        if not d['text'].strip() or len(d['text']) > TEXT: out.append(f'node {n["id"]} has text of {len(d["text"])} characters')
        if len(d['notes']) > NOTES: out.append(f'node {n["id"]} has notes too long to open')
        if d['customType'] is not None and not re.fullmatch(r'[A-Za-z ]{1,30}', d['customType']): out.append(f'node {n["id"]} has a custom type it cannot have')
    joined = set()
    for e in st['edges']:
        if not uu.match(e['id']) or e['id'] in ids: out.append(f'edge id {e["id"]} is not a UUID of its own')
        ids.add(e['id'])
        if e['type'] not in EDGES: out.append(f'edge {e["id"]} has type {e["type"]!r}')
        for end in (e['sourceId'], e['targetId']):
            if end not in ids: out.append(f'edge {e["id"]} joins a node that is not there')
            joined.add(end)
    for p in st['nodes'] + st['edges']:
        a = p['data'].get('arguedDiagramPartId')
        if a is not None and a not in ids: out.append(f'{p["id"]} argues a part that is not there')
        if p['type'] in ('rootClaim', 'support', 'critique', 'supports', 'critiques') and a is None: out.append(f'{p["id"]} argues nothing')
    if st['userScores']: out.append('a score of this site would read there as a person\'s opinion')
    if not st['nodes']: out.append('no nodes: an empty topic loads nothing')
    return out


def dumps(t):
    return json.dumps(t, ensure_ascii=False, separators=(',', ':')) + '\n'
