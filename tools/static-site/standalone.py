"""Words that point outside the claim they are in.

Every claim has a page of its own, and one claim can be a row on several pages, so it is read without the page it
was first written under: as a heading, in search, in a list, on a second belief. "Two thirds of households hold the
kind of assets these rules restrict" says nothing there. Which rules? The sentence was written under a belief about
officials' stock holdings and left half its meaning behind on that page.

The owner's direction (December 2026): a claim cannot say things like "these". Each argument stands on its own,
with its context written in. This file is the check, and like fallacy.py it is a short list a reader can see
rather than a model, so anyone told their wording points outside itself can see which words did it.

What it catches, outside quotation marks (a quotation is somebody else's wording):

    an opening pronoun      It reports..., They trade..., This is what..., Their returns...
    this, these             unless the thing is named earlier in the same claim: "war crimes ... these crimes"
    the belief              meaning the page the row sits on, unless the claim says which: "the belief that ..."
    at issue, in question   "the grants at issue" (which grants?)

"Those" and "such" inside a sentence are left alone: in these tables they almost always point back at something
the same sentence just named ("teaches people to write and reason, and those skills hold their value").

What it cannot catch is a claim that uses none of these words and still leans on its parent: "Fans of film franchises
would get fewer new installments" is a cost of something it never mentions. That takes a reader, and the rule for the
reader is the same one: a consequence states its condition ("If Hollywood studios relied less on sequels and remakes,
..."), and a person, a team or a body is named ("the WNBA", not "the league"). The `standalone` column on the pages
sheet may hold a longer wording, and both columns are checked here, as is every row that carries its own words rather
than pointing at a claim page.

    python3 standalone.py content/      prints every claim in the tables that points outside itself
"""
import os, re, sys

KINDS = ('belief', 'claim', 'interest')     # a work's title is what it is, and a formula-built page names both its ends
LABELS = ('dispute', 'category')            # a row that names a question or a heading rather than making a claim
OPENERS = ('it', 'its', 'they', 'their', 'them', 'this', 'that', 'these', 'those', 'he', 'she', 'his', 'her', 'such')
EMPTY_IT = ('is', 'was', 'takes', 'took', 'remains', 'seems')     # "It is not fair that", "It takes decades to"
MODALS = ('will', 'would', 'may', 'might', 'could', 'should', 'must')   # "It would be wrong to"
SAYS_WHICH = ('who', 'whom', 'whose', 'that', 'which', 'with', 'without', 'in', 'of', 'at', 'on', 'from', 'under')
NEAR = ('this', 'these')
PAGE_WORDS = ('belief',)
PHRASES = ('at issue', 'in question')
REACH = 3          # how many words after "this" or "these" may hold the noun it points at
IT_REACH = 4       # how soon "that" or "to" must follow "It is" for the "it" to stand for nothing
LINKS = ('is', 'are', 'was', 'were', 'be', 'been', 'has', 'have', 'had', 'would', 'will', 'could', 'can', 'may', 'might',
         'should', 'must', 'does', 'do', 'did', 'and', 'or', 'but', 'as', 'than', 'to', 'by', 'so', 'because', 'while',
         'when', 'if', 'of', 'in', 'on', 'at', 'for', 'from', 'with', 'that', 'which', 'who')
STOP = ('the', 'a', 'an', 'not', 'no', 'very', 'more', 'most', 'less', 'same', 'other', 'two', 'three', 'new', 'old',
        'first', 'last', 'many', 'few', 'all', 'some')
WORD = re.compile(r"[A-Za-z][A-Za-z'’-]*")
QUOTED = 'Quoted'
PAIRS = {'"': '"', '“': '”', "'": "'’", '‘': "'’"}


def unquoted(text):
    """The claim with every quotation replaced by one placeholder word. An apostrophe is not a quotation mark: a
    single quote opens only at the start of a word and closes only at the end of one."""
    text = str(text or '')
    out, i, n = [], 0, len(text)
    while i < n:
        ch = text[i]
        if ch in PAIRS and (ch not in "'‘" or ((i == 0 or not text[i - 1].isalnum()) and i + 1 < n and not text[i + 1].isspace())):
            j = i + 1
            while j < n:
                if text[j] in PAIRS[ch] and (ch not in "'‘" or j + 1 >= n or not text[j + 1].isalpha()): break
                j += 1
            if j < n:
                out.append(' ' + QUOTED + ' '); i = j + 1
                continue
        out.append(ch); i += 1
    return ''.join(out)


def stem(word):
    w = word.lower().replace('’', "'")
    if w.endswith("'s"): w = w[:-2]
    w = w.strip("'")
    for suffix, back in (('ies', 'y'), ('es', ''), ('s', '')):
        if w.endswith(suffix) and len(w) - len(suffix) >= 3: return w[:-len(suffix)] + back
    return w


def pointers(text):
    """The words in a claim that point at something the claim does not name, as written, in order. Empty when the
    claim stands on its own as far as a word list can tell."""
    plain = unquoted(text)
    words = WORD.findall(plain)
    low = [w.lower().replace('’', "'") for w in words]
    stems = [stem(w) for w in words]
    out = []

    def at(i): return low[i] if 0 <= i < len(low) else ''

    def named(i):
        before = set(stems[:i])
        for j in range(i + 1, min(i + 1 + REACH, len(low))):
            if low[j] in LINKS: return False
            if low[j] not in STOP and len(stems[j]) > 2 and stems[j] in before: return True
        return False

    def empty_it():
        # an "it" that stands for nothing: "It is too early to name", "It would be wrong to", never "It would force"
        verb = 2 if at(1) in MODALS and at(2) == 'be' else 1 if at(1) in EMPTY_IT else 0
        return bool(verb) and any(at(j) in ('that', 'to') for j in range(verb + 1, verb + 1 + IT_REACH))

    for i, w in enumerate(low):
        two = ' '.join(words[i:i + 2])
        if i == 0 and w in OPENERS:
            if w == 'it' and empty_it(): continue
            if w in ('those', 'such') and at(1) in SAYS_WHICH: continue
            if w == 'this' and stem(at(1)) == 'century': continue
            out.append(two)
        elif w in NEAR:
            if stem(at(i + 1)) == 'century' or named(i): continue
            out.append(two)
        elif w == 'the' and stem(at(i + 1)) in PAGE_WORDS:
            if at(i + 2) in ('that', 'in') or stem(at(i + 1)) in set(stems[:i]): continue
            out.append(two)
    for phrase in PHRASES:
        m = re.search(r'\b' + phrase + r'\b', plain, re.I)
        if m: out.append(m.group(0))
    return out


def why(text):
    """One sentence for whoever wrote the claim, or None."""
    found = pointers(text)
    if not found: return None
    said = ', '.join(f'"{w}"' for w in found)
    return (f'{said} {"points" if len(found) == 1 else "point"} at something this sentence does not name. A claim is read on '
            f'its own page, away from the page it was written under, so say what it is: "a ban on officials owning '
            f'individual stocks", not "these rules".')


def table_pointers(pages):
    """Every wording in the pages table that points outside itself, as [(key, column, [words])]."""
    out = []
    for p in pages:
        if p.get('kind') not in KINDS: continue
        for col in ('text', 'standalone'):
            found = pointers(p.get(col))
            if found: out.append((p['key'], col, found))
    return out


def row_pointers(pages, edges):
    """Every row that carries its own words (no claim page behind it) and points outside itself, as
    [(row number, page, section, [words])], with the number of such rows read. A topic's cells are headings and
    summaries laid out by the topic template, so only rows on a claim's page are read."""
    keys = {p['key'] for p in pages}
    out, read = [], 0
    for i, e in enumerate(edges):
        if e.get('claim') or not e.get('text') or e.get('page') not in keys or e.get('section') in LABELS: continue
        read += 1
        found = pointers(e['text'])
        if found: out.append((i, e['page'], e.get('section'), found))
    return out, read

if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import ise_tables as IT
    pages, edges = IT.read_csv(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'content'))
    by = {p['key']: p for p in pages}
    found = table_pointers(pages)
    for key, col, words in found:
        print(f'{key} ({col}): {", ".join(words)}\n    {by[key].get(col)}')
    rows, read = row_pointers(pages, edges)
    for i, page, section, words in rows:
        print(f'row {i} on {page} ({section}): {", ".join(words)}\n    {edges[i]["text"]}')
    print(f'{len(found)} of {sum(1 for p in pages if p.get("kind") in KINDS)} claims and {len(rows)} of {read} rows with their own words point outside themselves')
    sys.exit(1 if found or rows else 0)
