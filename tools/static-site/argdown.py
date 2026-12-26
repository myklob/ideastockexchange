"""A belief with everything beneath it in Argdown, the plain-text argument format (argdown/<key>.argdown).

The owner, December 2026, forwarding a note from a builder in the Collaborative Reasoning Tech community: "strengthen
the weak portions of the site and code to better explain and ensure work with collaborative reasoning". The Reason
Outline is built on Argdown and adds headings and labels of its own, and Argdown's parser stops at one that stands in
front of a [key], as the first line of every printout does, so an Argdown tool could not open a printout as a map. This file is Argdown and nothing else, and holds what the
argument map in aif.py holds: reasons and findings, theirs in turn, and the reasons and necessary
helping arguments filed on each listing's linkage page.

How the site's tables become the file (argdown.org/syntax, and the parser @argdown/core, both read on 2026-12-25):

  a claim                                    [key]: its words, once, where it first comes up; [key] after that
  a reason or finding filed for a claim      + [reason], indented under the claim
  a reason or finding filed against it       - [reason]
  a listing whose linkage page has reasons   an argument, <linkage page's key>, between the two: + or - under the claim,
                                             with + [reason] under it
    a reason filed against the link          _ [objection] under that argument (Argdown's undercut)
    a reason filed for the link              + [reason] under that argument
    a necessary helping argument             + [helper] under that argument, being what it takes for granted

Argdown has a mark for an attack on a step of reasoning and none for support of one, which is why a linkage somebody has
argued gets an argument of its own: a reason under an argument supports something that argument takes for granted, and
the link is what it takes for granted. A linkage nobody has argued is the plain + or - it reads as.

No score is in the file. A claim's title is its page's key, so `pages` at the top gives every claim's address. Nothing
here reads a score or is read by one: the builder hands this module plain lists and it imports nothing of the site's.

Every sentence the site holds was put through @argdown/core 1.7.5 and 2.0.3 on 2026-12-25 and came back word for word,
with no error; test_argdown.py holds a file to the same rules with a reader of its own.
"""
import json, re

LEFT_OUT = 'predictions, costs and benefits, interests, importance and uniqueness'
STEP = '  '
# characters that open something in Argdown wherever they stand, // which starts a note, and === which fences off settings
_MARKS = re.compile(r'[\\@#*_\[\]<>{}]|/(?=/)|=(?===)')
# Argdown reads .name. and :name: as one piece, and draws it as a symbol when the name is one of its own: N.A.S.A. holds
# .A., its sign for "for all". Any other name comes back as typed, a backslash added inside it included.
CODES = {'A', 'E', 'O', 'P', '->', '<->', '~', '^', 'v', 'v_', '<>', '[]', 'happy', 'smile', 'smiley', 'laugh', 'lol', 'rofl', 'joy',
         'heart', '?', 'question', 'love', 'wink', 'shush', 'meh', 'eye-roll', 'sad', 'disappointed', 'scream', '+1', 'up', '-1',
         'down', 'think', 'star', 'y', 'agree', 'n', 'disagree'}
_PIECE = re.compile(r'\.(\S+?)\.|:(\S+?):')


def words(text):
    """A sentence as Argdown reads back exactly: on one line, with whatever Argdown would act on escaped."""
    s, out, i = ' '.join(str(text or '').split()), [], 0
    while i < len(s):
        m = _PIECE.match(s, i)
        name = m and (m.group(1) or m.group(2))
        if m and name not in CODES and not _MARKS.search(m.group()): out.append(m.group()); i = m.end(); continue
        out.append(('\\' if m or _MARKS.match(s, i) else '') + s[i]); i += 1
    return ''.join(out)


def plain(text):
    """The sentence behind words(): what a reader of the file sees."""
    return re.sub(r'\\(.)', r'\1', text)


def document(root, key, text, listed, on_link, head=None):
    """The file for one page and everything beneath it.

    root: a page. key(page): the title a claim goes by. text(page): its sentence. listed(page): what is filed on it as a
    reason or a finding, in page order, each (page or None, words, side, linkage page or None), side +1 for and -1
    against; a listing with no page of its own brings its words and gets no title. on_link(linkage page): the reasons
    filed there, each (page or None, words, side). head: what the top of the file says, name -> value."""
    out, told, steps = [], set(), {}
    if head: out += ['==='] + [f'{k}: ' + json.dumps(v, ensure_ascii=False).replace('=', '\\u003d') for k, v in head.items()] + ['===', '']

    todo = [(0, '', root, None)]
    while todo:                                    # a stack, so a chain of any length is written without recursion
        depth, mark, page, said = todo.pop()
        at = STEP * depth + mark
        if page is None: out.append(at + words(said)); continue
        if isinstance(page, _Step):
            out.append(at + f'<{page.name}>' + (f': {words(said)}' if said else ''))
            under = [(depth + 1, '+ ' if side > 0 else '_ ', q, w) for q, w, side in page.reasons]
            todo += reversed([(depth + 1, '+ ', page.child, page.words)] + under)
            continue
        if page in told: out.append(at + f'[{key(page)}]'); continue
        told.add(page)
        out.append(at + f'[{key(page)}]: {words(text(page))}')
        under = []
        for child, w, side, link in listed(page):
            sign, reasons = '+ ' if side > 0 else '- ', on_link(link) if link is not None else []
            if not reasons: under.append((depth + 1, sign, child, w)); continue
            steps[link] = steps.get(link, 0) + 1
            name = key(link) + (f' {steps[link]}' if steps[link] > 1 else '')
            under.append((depth + 1, sign, _Step(name, child, w, reasons), text(link)))
        todo += reversed(under)
    return '\n'.join(out) + '\n'


class _Step:
    """A listing whose linkage page has reasons filed on it: an argument of its own between the reason and the claim."""
    def __init__(self, name, child, words, reasons): self.name, self.child, self.words, self.reasons = name, child, words, reasons


_LINE = re.compile(r'^((?:  )*)(?:([+\-_]) )?(?:\[([^\[\]]+)\](?:: (.+))?|<([^<>]+)>(?:: (.+))?|(.+))$')


def read(doc):
    """The file's lines as (depth, mark, kind, title, words), kind 'claim' or 'step', for faults and for the tests. It
    reads what this module writes and not all of Argdown."""
    lines = doc.split('\n')
    if lines and lines[0] == '===': lines = lines[lines.index('===', 1) + 1:]
    out = []
    for line in lines:
        if not line: continue
        gap, mark, title, said, step, about, bare = _LINE.match(line).groups()
        out.append((len(gap) // 2, mark or '', 'step' if step else 'claim', title or step, said or about or bare))
    return out


def faults(doc):
    """What is wrong with a file by Argdown's rules, as sentences; nothing when it is sound. The build refuses to write
    one an Argdown tool would read as a different argument."""
    rows = read(doc)
    if not rows: return ['no claim: an empty file draws nothing']
    out, last, told, path = [], -1, {'claim': set(), 'step': set()}, []
    for depth, mark, kind, title, said in rows:
        name = title or said
        if depth > last + 1: out.append(f'{name!r} is pushed in under nothing')
        if (depth == 0) != (mark == ''): out.append(f'{name!r} has {"no mark" if depth else "a mark"} before it')
        if depth == 0 and last >= 0: out.append(f'{name!r} is a second claim at the top')
        path = path[:depth]
        if mark == '_' and not (path and path[-1] == 'step'): out.append(f'{name!r} attacks a step where there is none')
        path.append(kind)
        if title:
            if said and title in told[kind]: out.append(f'{title} is given its words twice')
            if not said and kind == 'claim' and title not in told[kind]: out.append(f'{title} is named before its words')
            if kind == 'step' and title in told[kind]: out.append(f'the step {title} is there twice')
            told[kind].add(title)
        if said and words(plain(said)) != said: out.append(f'{name!r} holds a character Argdown would act on')
        last = depth
    return out
