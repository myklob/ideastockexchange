"""A belief with everything beneath it, as an argument map other tools open (aif/<key>.json).

The owner, December 2026, forwarding a note from a builder in the Collaborative Reasoning Tech community: "strengthen
the weak portions of the site and code to better explain and ensure work with collaborative reasoning". Before this the
site named each kind of post in the Argument Interchange Format (vocab.py) and wrote no file in it, so no other tool
could open one of its arguments.

The file is the JSON that AIFdb, the public database of maps in that format, writes and reads, and that OVA, the
University of Dundee's mapping tool, opens through Load Analysis: `nodes`, `edges`, `schemefulfillments`,
`participants`, `locutions`. AIFdb's import loops over all five, so all five are written, the last two empty. The
shape was read from AIFdb's own source and exports and from OVA's loader on 2026-12-23, and a file of this shape was
opened in OVA that day.

How the site's tables become a map (the format's own rules, from its 2011 specification, Definition 1.1):

  a claim                                    an I node, one for a page however many pages list it
  a reason or finding filed for a claim      reason (I) -> RA -> claim (I)
  a reason or finding filed against it       reason (I) -> CA -> claim (I)
  a reason on a listing's linkage page,
    against the link                         objection (I) -> CA -> that listing's RA or CA   (an undercut)
    for the link                             reason (I) -> RA -> that listing's RA or CA
  a necessary helping argument of a listing  helper (I) -> RA -> that listing's RA or CA

Each listing gets a scheme node of its own, because an RA has exactly one conclusion, so a claim listed under three
pages has three, all leaving the same I node. An edge never joins two I nodes. Importance and uniqueness pages have no
counterpart in the format and are left out, as are predictions, costs and benefits, interests and every other part of
a page that is not a reason or a finding: the map holds the argument and nothing else, and says so in `generator`.

No score is in the file's graph. An I node carries `url`, the page it came from, where every number is worked out.
Nothing here reads a score or is read by one: the builder hands this module plain lists and it imports nothing of the
site's.

Never give a node a property `x`, and never add a top-level key `OVA`: OVA picks its reader by those two, and either
one sends this file to the wrong one.
"""
import json

RA, CA = ('RA', 'Default Inference', '72'), ('CA', 'Default Conflict', '71')   # type, AIFdb's label, AIFdb's scheme number
LEFT_OUT = 'predictions, costs and benefits, interests, importance and uniqueness'


def nodeset(root, text, listed, on_link, url=None, generator=None):
    """The map of one page and everything beneath it.

    root: a page. text(page): its sentence. listed(page): what is filed on it as a reason or a finding, in page order,
    each (page or None, words, side, linkage page or None), side +1 for and -1 against; a listing with no page of its
    own brings its words. on_link(linkage page): the reasons filed on a linkage page, each (page or None, words, side).
    url(page): the page's address, left off when it gives none."""
    nodes, edges, fulfils, claim, walked = [], [], [], {}, set()

    def node(words, kind, page=None):
        n = {'nodeID': str(len(nodes) + 1), 'text': words, 'type': kind}
        if page is not None and url and url(page): n['url'] = url(page)
        nodes.append(n)
        return n['nodeID']

    def info(page, words):
        if page is None: return node(words, 'I')
        if page not in claim: claim[page] = node(text(page), 'I', page)
        return claim[page]

    def edge(a, b):
        edges.append({'edgeID': str(len(edges) + 1), 'fromID': a, 'toID': b, 'formEdgeID': None})

    def step(frm, to, side):
        kind, label, scheme = RA if side > 0 else CA
        s = node(label, kind)
        fulfils.append({'nodeID': s, 'schemeID': scheme})
        edge(frm, s); edge(s, to)
        return s

    todo = [root]
    info(root, None)
    while todo:
        page = todo.pop(0)
        if page in walked: continue
        walked.add(page)
        for child, words, side, link in listed(page):
            s = step(info(child, words), claim[page], side)
            if child is not None: todo.append(child)
            for q, qwords, qside in (on_link(link) if link is not None else ()):
                step(info(q, qwords), s, qside)
                if q is not None: todo.append(q)
    out = {'nodes': nodes, 'edges': edges, 'schemefulfillments': fulfils, 'participants': [], 'locutions': []}
    if generator: out['generator'] = generator
    return out


def faults(ns):
    """What is wrong with a map by the format's own rules, as sentences; nothing when it is sound. Used by the tests and
    by the build, which refuses to write a map a reader written to the specification could not load."""
    out = []
    for k in ('nodes', 'edges', 'schemefulfillments', 'participants', 'locutions'):
        if not isinstance(ns.get(k), list): out.append(f'{k} is missing')
    if 'OVA' in ns: out.append('a top-level key OVA sends the file to the wrong reader')
    if out: return out
    kind = {}
    for n in ns['nodes']:
        if not (isinstance(n.get('nodeID'), str) and n['nodeID'].isdigit()): out.append(f'node id {n.get("nodeID")!r} is not a string of digits')
        if n.get('nodeID') in kind: out.append(f'node {n["nodeID"]} is there twice')
        if n.get('type') not in ('I', 'RA', 'CA'): out.append(f'node {n.get("nodeID")} has type {n.get("type")!r}')
        if not str(n.get('text') or '').strip(): out.append(f'node {n.get("nodeID")} has no text')
        if 'x' in n: out.append(f'node {n.get("nodeID")} has a property x')
        kind[n.get('nodeID')] = n.get('type')
    into, outof = {k: [] for k in kind}, {k: [] for k in kind}
    for e in ns['edges']:
        a, b = e.get('fromID'), e.get('toID')
        if a not in kind or b not in kind: out.append(f'edge {e.get("edgeID")} joins a node that is not there'); continue
        if kind[a] == 'I' and kind[b] == 'I': out.append(f'edge {e.get("edgeID")} joins two claims with no step between them')
        outof[a].append(b); into[b].append(a)
    schemed = {f.get('nodeID') for f in ns['schemefulfillments']}
    for k, t in kind.items():
        if t == 'I': continue
        if len(outof[k]) != 1: out.append(f'step {k} points at {len(outof[k])} things, not one')
        if sum(1 for a in into[k] if kind[a] == 'I') != 1: out.append(f'step {k} does not start at exactly one claim')
        if k not in schemed: out.append(f'step {k} names no scheme')
    if not ns['nodes']: out.append('no nodes: an empty map loads nothing')
    return out


def dumps(ns):
    return json.dumps(ns, ensure_ascii=False, separators=(',', ':')) + '\n'
