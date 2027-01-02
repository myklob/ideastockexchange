"""Tests on the rendered HTML, not on the engine.

Everything else in this suite checks that the numbers are right. These check that the page tells the reader the
truth about them: that a headline tile agrees with the table at the bottom of its own page, that no link is
broken, and that no sentence left over from an older version of the rules is still on the page contradicting the
numbers beside it. Copy rots faster than code and nothing else here was watching it.

The site builds once for the whole class; on this corpus that is about a second.
"""
import html as htmlmod
import atexit, json, math, os, re, shutil, sys, tempfile, unittest
from collections import Counter


def f2(v): return f'{v:.2f}'

def thumbs(h, cls='votes'):
    """The (up, down) counts of every pair of thumbs in `h` whose span has exactly the class `cls`."""
    return [(int(a), int(b)) for a, b in re.findall(
        rf'<span class="{cls}">(?:(?!<span class="votes).)*?<span class="vc">(\d+)</span>(?:(?!<span class="votes).)*?<span class="vc">(\d+)</span>', h, re.S)]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HERE = os.path.dirname(os.path.abspath(__file__))
ENTRY = os.path.join(HERE, 'ISE_Data_Entry.xlsx')


def strip(h):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', h))


def scores_list(folder):
    """Every file of the Scores list as (name, html), in order, read the way a reader without scripts reads it: from
    all.html, following Next until a file has none."""
    out, name = [], 'all.html'
    while name and name not in [n for n, _ in out]:
        with open(os.path.join(folder, name), encoding='utf-8') as fh: h = fh.read()
        out.append((name, h))
        m = re.search(r'<a rel="next" href="([^"]+)"', h)
        name = m.group(1) if m else None
    return out


def works_list(folder):
    """The list of works as one string: media.html, which ranks the best of each kind, and every file of each kind's
    list by title (media-<kind>.html, media-<kind>-2.html and on), followed from media.html's own links."""
    with open(os.path.join(folder, 'media.html'), encoding='utf-8') as fh: h = fh.read()
    parts = [h]
    from test_paging import follow
    for first in sorted({m.group(1) for m in re.finditer(r'href="(media-[a-z]+\.html)"', h)}):
        parts += [page for _, page in follow(folder, first)]
    return ''.join(parts)


def scores_rows(h):
    """The pages one file of the Scores list holds, as (kind, href, words, draft, score) in the order it lists them. A work
    has no Score, so the files of works keep that cell hidden and empty for the search box to fill."""
    body = re.search(r'<table\b[^>]*id="all"[^>]*>.*?<tbody>(.*?)</tbody>', h, re.S).group(1)
    out = []
    for row in body.split('</tr>'):
        m = re.match(r'<tr><td class="u"[^>]*>([^<]*)</td><td class="t"><a href="p/([^"]+)">(.*?)</a>(.*?)</td><td(?: hidden)? class="sc"[^>]*>([^<]*)</td>', row, re.S)
        if m: out.append((m.group(1), m.group(2), htmlmod.unescape(m.group(3)), 'class="dm"' in m.group(4), m.group(5)))
    return out


def readable(h):
    """strip(), plus the entities resolved, so a test can look for the sentence an author typed."""
    return re.sub(r'\s+', ' ', htmlmod.unescape(re.sub(r'<[^>]+>', ' ', h)))


def linked_words(h):
    """The words of each link in a piece of a page, in order."""
    return [htmlmod.unescape(re.sub(r'<[^>]+>', '', words)).strip() for words in re.findall(r'<a\b[^>]*>(.*?)</a>', h, re.S)]


def own_stop(name):
    """Whether a claim named in a line still ends in its own full stop, which only an abbreviation written with stops ("U.S.") keeps."""
    return name.endswith('.') and not re.search(r'(?:^|[\s(])(?:[A-Za-z][a-z]?\.){2,}$', name)


def add_links(h, page=None):
    """The Add links on a page, or in a part `h` of the page `page`, by id. A page carries a link under each table and not a form (the forms are written once,
    to data/forms.html, and contribute.js builds a link's form from there). Each link is a button of one of the two small
    forms at the foot of the page, which hold the address, the page and the side, so what a browser with scripts off sends
    is put together here as the browser puts it together: the form's fields and the button's own."""
    from urllib.parse import parse_qs, urlencode, urlsplit
    out, targets = {}, {}
    for tag, body in re.findall(r'(<form id="g[hd]"[^>]*>)(.*?)</form>', page or h, re.S):
        a = dict(re.findall(r'\s([\w-]+)="([^"]*)"', tag))
        targets[a['id']] = (tag, a['action'], [(n, htmlmod.unescape(v)) for n, v in re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)">', body)])
    for tag, text in re.findall(r'(<button\b[^>]*\bclass="addlink"(?![^>]*popovertarget)[^>]*>)([^<]*)</button>', h):
        a = dict(re.findall(r'\s([\w-]+)="([^"]*)"', tag))
        o = re.search(r"\sdata-o='([^']*)'", tag)
        at, action, fields = targets[a['form']]
        href = action + '?' + urlencode(fields + [(a['name'], a['value'])])
        out[a['id']] = {'section': a['value'], 'side': dict(fields).get('side'), 'text': text, 'href': href, 'tag': tag, 'form': at,
                        'q': parse_qs(urlsplit(href).query), 'o': json.loads(htmlmod.unescape(o.group(1))) if o else {}}
    return out


def pointed(h):
    """The page with each shared hover text in its place. A page names it by a code (data-t), and page.js, which holds
    every one of them once, writes the words on."""
    import render_site as RS
    return re.sub(r'\sdata-t="([^"]+)"', lambda m: f' title="{htmlmod.escape(RS.tips()[m.group(1)])}"', h)


def forms_in(markup):
    """The forms in a piece of markup, a page or data/forms.html, by id less the add- every one starts with."""
    return {m.group(1): m.group(0) for m in re.finditer(r'<form class="add" id="add-([a-z_-]+)".*?</form>', markup, re.S)}


def sec_at(h, sec):
    """Where a section's heading starts on a page, or -1. A claim page heads its reasons "Is it true?" where a belief
    page says Argument Trees (render_site.REASONS_TITLE), and a check of the reasons has to read both."""
    i = h.find(f'<span>{sec}</span>')
    if i < 0 and sec == 'Argument Trees': i = h.find('<span>Is it true?</span>')
    return i


def sec_block(h, sec):
    """A section's HTML, '' where the page has none. A claim page answers Is it true? in one section with two halves, so
    there the reasons, the findings and the predictions are the parts of it under their own headings."""
    i = h.find('<span>Is it true?</span>')
    if i < 0 or sec not in ('Argument Trees', 'Evidence Ledger', 'Testable Predictions'):
        i = sec_at(h, sec)
        return h[i:h.find('</section>', i)] if i >= 0 else ''
    h = h[i:h.find('</section>', i)]
    cuts = [0] + [h.find(f' id="{x}"') for x in ('evidence', 'predictions', 'two-parts')]
    if sec == 'Argument Trees': return h[:cuts[1]]
    end = cuts[3] if cuts[3] >= 0 else len(h)
    if sec == 'Evidence Ledger': return h[cuts[1]:cuts[2] if cuts[2] >= 0 else end]
    return h[cuts[2]:end] if cuts[2] >= 0 else ''


def _letters(t): return re.sub(r'[^a-z0-9]+', '', htmlmod.unescape(t).lower())


def filed_with(c, pattern):
    """The sentences filed on the site that hold a match of the pattern, each with where the match starts and ends."""
    out = []
    for p in c.specs:
        for t in {c.text(p) or '', c.standalone(p) or ''}:
            out += [(t[:m.start()], t[m.end():]) for m in re.finditer(pattern, t, re.I)]
    return out


def in_filed_words(t, start, end, filed):
    """Whether what stands at t[start:end] is there because a filed sentence is shown at that place. A contributor may
    write any word they like; the checks below are of the words the site says for itself. The words before the match
    must be the sentence's own, back to its start or for thirty letters, and the words after it too, unless the page
    cut the sentence short."""
    before, after = _letters(t[max(0, start - 200):start]), htmlmod.unescape(t[end:end + 200])
    cut = '\u2026' in after[:120]
    got = _letters(after.split('\u2026')[0] if cut else after)[:12]
    for b, a in filed:
        b, a = _letters(b)[-30:], _letters(a)[:12]
        if (b or a) and before.endswith(b) and (got.startswith(a) or (cut and a.startswith(got))): return True
    return False


class TestTheRenderedSite(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if not os.path.exists(ENTRY): raise unittest.SkipTest('no data workbook')
        try:
            import render_site
        except ImportError as e:
            raise unittest.SkipTest(f'openpyxl missing: {e}')
        cls.dir = tempfile.mkdtemp(prefix='ise-render-')
        cls.c, cls.broken = render_site.build(ENTRY, cls.dir)
        atexit.register(shutil.rmtree, cls.dir, True)
        cls.html = {}
        for pid in cls.c.specs:
            with open(os.path.join(cls.dir, 'p', cls.c.href(pid))) as fh: cls.html[pid] = fh.read()
        for name in ('index.html', 'method.html'):
            with open(os.path.join(cls.dir, name)) as fh: cls.html[name] = fh.read()

    # Other classes borrow this build and only rebuild it when it was never made, so it is removed when the
    # process exits rather than when this class finishes: under pytest's file order the borrowers run after.
    # ------------------------------------------------------------------ links
    def test_no_internal_link_is_broken(self):
        self.assertEqual(self.broken, [], f'{len(self.broken)} broken links, first few: {self.broken[:5]}')

    def test_a_prediction_page_says_by_when(self):
        """A prediction is read on its own page too, and its sentence often carries no date: the deadline is typed
        once, on the row that makes the prediction, so the page of the claim has to print that line."""
        seen = 0
        for sp in self.c.specs.values():
            for d in sp.get('pred_true', []) + sp.get('pred_false', []):
                due = re.sub(r'\s+', ' ', d.get('deadline') or '').strip()
                if not due or d.get('id') not in self.html: continue
                seen += 1
                self.assertIn('By when, and how it is checked: ' + due, readable(self.html[d['id']]),
                              f'{self.c.key[d["id"]]} is a prediction with a deadline its own page does not print')
        self.assertGreater(seen, 100, 'no prediction with a deadline was looked at')

    def test_every_page_offers_the_method(self):
        for key, h in self.html.items():
            if key == 'method.html': continue
            self.assertIn('method.html', h, f'{key} does not link the methodology')

    # ------------------------------------------------------------------ the numbers on the page agree
    def _engine(self, h):
        return dict(re.findall(r'<tr><td class="t">([^<]+)</td><td class="sc">([^<]*)</td>', h))

    @staticmethod
    def _num(x):
        try: return float(str(x).replace('+', '').replace('%', ''))
        except ValueError: return None

    def test_no_score_is_announced_above_the_arguments(self):
        """The page used to open with a row of tiles: confidence, belief score, weight for, weight against.
        A number a reader meets before the reasons for it is a verdict, whatever it is called. The truth
        score stays on the heading line, and every other number appears where it comes from: under the table
        it sums, and in the derivation at the end, where the engine table still carries all of them."""
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) not in ('belief', 'claim'): continue
            args = h.find('Reasons to agree')
            self.assertGreater(args, 0, f'{self.c.key[pid]} has no argument trees')
            self.assertNotIn('class="tiles"', h[:args], f'{self.c.key[pid]} announces scores above its arguments')
            eng = self._engine(h)
            # the totals of what is filed are there once something is
            totals = ('Belief score', 'Positive total', 'Negative total') if self.c.stats(pid)['nrows'] else ()
            for row in (*totals, 'Truth score', 'Score', 'Starting point'):
                self.assertIn(row, eng, f'{self.c.key[pid]} lost the {row} row from its derivation')
                self.assertIsNotNone(self._num(eng[row].split(', ')[0]), f'{self.c.key[pid]} engine {row} is not a number: {eng[row]!r}')

    def test_a_scored_table_never_shows_a_score_with_no_row(self):
        for pid, h in self.html.items():
            if isinstance(pid, str): continue
            self.assertNotIn('<td class="sc"></td>', h, f'{self.c.key[pid]} has an empty score cell')

    # ------------------------------------------------------------------ the prose has not rotted
    def test_no_page_still_describes_a_rule_the_engine_no_longer_runs(self):
        """Each pattern here is a sentence that was true of an earlier version of the rules. Add to this list
        whenever a rule changes; a page that explains itself wrongly is worse than one that says nothing."""
        gone = [
            (r'\bVer is\b', 'the evidence verification multiplier was moved off the row onto the page'),
            (r'k x 0\.5|k × 0\.5', 'the neutral vote was replaced by the page’s own starting point'),
            (r'Truth x Link x Imp x Uniq', 'the unsigned row formula'),
            (r'# of reasons|number of reasons to agree', 'counts were removed from the top of a page'),
        ]
        filed = {pat: filed_with(self.c, pat) for pat, _ in gone}
        for key, h in self.html.items():
            for pat, why in gone:
                name = key if isinstance(key, str) else self.c.key[key]
                for m in re.finditer(pat, h):
                    self.assertTrue(in_filed_words(h, m.start(), m.end(), filed[pat]), f'{name} still says "{m.group(0)}": {why}')

    def test_no_placeholder_leaks_into_the_prose(self):
        for key, h in self.html.items():
            name = key if isinstance(key, str) else self.c.key[key]
            for pat in (r'\{[a-z_]+\}', r'\bNaN\b', r'\bnan\b', r'>None<', r'<a [^>]*></a>'):
                m = re.search(pat, h)
                self.assertIsNone(m, f'{name} leaks {m.group(0) if m else ""}')

    @staticmethod
    def folded(words): return ' '.join(htmlmod.unescape(words).lower().split()).rstrip('.\u2026')

    @classmethod
    def filed(cls):
        """What people typed into the tables, a cell at a time and each part of a cell that is a list, with what matters to the two
        checks below kept: the cells that end in a colon, and the ones that hold words the site may not say of a part of its own."""
        if not hasattr(TestTheRenderedSite, 'colons'):
            import ise_tables as IT
            folder = os.path.join(HERE, 'content')
            rows = [r for table in IT.read_csv(folder)[:2] for r in table] + [*IT.read_topics(folder), *IT.read_groups(folder)]
            TestTheRenderedSite.keep({str(x) for r in rows for x in (*r.values(), *IT.parse_extra(r.get('extra')).values()) if x})
        return cls.colons, cls.said_so

    @classmethod
    def keep(cls, cells):
        cells = {cls.folded(part) for x in cells for part in (x, *x.split(';'))}; own = [cls.folded(w.strip('<>')) for w in cls.SAYS_EMPTY]
        TestTheRenderedSite.colons = [x for x in cells if x.endswith(':')]
        TestTheRenderedSite.said_so = [x for x in cells if any(w in x for w in own)]

    @classmethod
    def ends_in_theirs(cls, label):
        """Whether a label with nothing after it is a colon somebody typed at the end of a cell ("Tree:", a term), and not one of the site's."""
        return any(cls.folded(label + ':').endswith(x) for x in cls.filed()[0])

    @classmethod
    def announced(cls, h, said):
        """Whether a page says these words itself, and not somebody who filed them ("None found." in a finding)."""
        for m in re.finditer(re.escape(said), h):
            i = m.start() + 1 if said[0] == '>' else max(h.rfind('>', 0, m.start()), h.rfind('"', 0, m.start())) + 1  # words, or a tag's own words
            run, own = cls.folded(re.match('[^<"]*', h[i:]).group(0)), cls.folded(said.strip('<>'))
            if not any(own in x and (x in run or len(run) > 20 and run in x) for x in cls.filed()[1]): return True
        return False

    # what a page once said where a part of it had nothing filed; none of it may come back
    SAYS_EMPTY = ('Nothing here yet', 'no findings cited yet', 'none cited yet', 'Nobody has said yet', 'No deadline or method stated',
                  'No deadline stated', 'inputs not filled in', 'Not mapped yet', 'None found.', 'No work here has one yet',
                  'no belief here lists an interest yet', '>not argued yet<', '>not recorded<', '>none yet<', '>none<', '>None.<',
                  'No reason on this side yet', 'has been added yet', 'nobody on record either way', '>unpriced<', '>not priced<', '>none stated<',
                  '>not yet read<', 'no estimate typed, likelihood', 'Not answered until both', 'Measured: no figure',
                  'no cost or benefit is listed yet', 'costs and benefits is priced yet', '>0: 0 entries filed', '> 0 independent reasons for and 0 against')

    def test_a_part_with_nothing_filed_is_not_shown_and_not_announced(self):
        """The owner, December 2026, of a line that read "Evidence Ledger: no findings cited yet": "Don't do this. Just
        hide fields that don't have findings yet." So no page a reader argues on (a belief, claim, work, topic or group
        page, or any page that argues a factor) draws a table with no rows, carries a note in the style kept for an
        empty part, or says in words that a part of it is empty. A part with nothing filed keeps its Add link, under
        Add to this page."""
        read = 0
        for sub in ('p', 't', 'g'):
            for fn in sorted(os.listdir(os.path.join(self.dir, sub))):
                if not fn.endswith('.html'): continue
                with open(os.path.join(self.dir, sub, fn), encoding='utf-8') as fh: h = fh.read()
                read += 1
                where = f'{sub}/{fn}'
                self.assertNotRegex(h, r'<tbody>\s*</tbody>', f'{where} draws a table with no rows')
                self.assertNotRegex(h, r'<\w+\b[^>]*\bclass="(?:[^"]* )?empty(?: [^"]*)?"', f'{where} carries a note that a part of it is empty')
                for said in self.SAYS_EMPTY: self.assertFalse(self.announced(h, said), f'{where} says a part of it is empty: {said}')
        self.assertGreater(read, len(self.c.specs), 'the pages were not read')

    def test_words_somebody_filed_are_told_from_a_note_of_the_sites(self):
        """A term typed "Tree:" and a finding that says "None found." each stopped a copy of the site from publishing (December 2026)."""
        kept = self.filed(); told = 'The city looked for a count of its trees. None found. It began one in May.'
        try:
            self.keep({told, 'Tree:', 'Health; Beauty:', 'none yet'})
            for theirs in (f'<p>{told}</p>', f'<p>Shown by: {told[0].lower()}{told[1:-1]} (City, 2025)</p>'): self.assertFalse(self.announced(theirs, 'None found.'), theirs)
            self.assertTrue(self.announced(f'<p>{told}</p><p>None found.</p>', 'None found.'))
            self.assertFalse(self.announced(f'<a href="x" title="{told}">a count</a>', 'None found.')); self.assertTrue(self.announced('<a href="x" title="None found.">a count</a>', 'None found.'))
            self.assertFalse(self.announced('<td>none yet</td>', '>none yet<')); self.assertTrue(self.announced('<td>none</td>', '>none<'))
            for label, theirs in (('Tree', True), ('2. Beauty', True), ('Core split', False), ('Health', False)): self.assertEqual(self.ends_in_theirs(label), theirs, label)
        finally: TestTheRenderedSite.colons, TestTheRenderedSite.said_so = kept

    def test_no_page_shows_the_code_for_a_character(self):
        """The caption over a market question read "this page&rsquo;s Score", code and all, on the five pages that ask one about a Score."""
        code, read = re.compile(r'&amp;(?:#\w+|[A-Za-z]{2,8});'), 0
        for folder, _, names in os.walk(self.dir):
            for fn in names:
                if not fn.endswith('.html'): continue
                with open(os.path.join(folder, fn), encoding='utf-8') as fh: h = fh.read()
                read += 1
                self.assertIsNone(code.search(h), f'{os.path.join(os.path.relpath(folder, self.dir), fn)} shows the code for a character')
        self.assertGreater(read, len(self.c.specs), 'the pages were not read')

    def test_no_cost_or_benefit_unit_is_dropped_from_the_net(self):
        """The category list is typed and the rows are not, so a unit can appear on a row and not in the list.
        A summary that silently omits the largest cost is worse than no summary."""
        for pid in self.c.specs:
            if self.c.kind(pid) not in ('belief', 'claim'): continue
            s = self.c.stats(pid)
            on_rows = {x.get('category') for x, *_ in s['cba']['ben'] + s['cba']['cos'] if x.get('category')}
            in_net = {cat for cat, _, _ in s['catnet']}
            self.assertEqual(on_rows - in_net, set(),
                             f'{self.c.key[pid]} drops {sorted(on_rows - in_net)} from the net by category')

    def test_a_formula_built_headline_reads_as_a_sentence(self):
        """Its two halves are separate spans. Without a space between them the text content runs together, which
        is what a screen reader reads out and what every link to the page shows."""
        import re as _re
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) in ('belief', 'claim', 'interest', 'media'): continue
            m = _re.search(r'<h1 class="q"><span>(.*?)</span><span>', h)
            self.assertIsNotNone(m, f'{self.c.key[pid]} has no formula headline')
            self.assertTrue(m.group(1).endswith(' '), f'{self.c.key[pid]} headline halves run together')

    def test_a_section_with_findings_actually_reaches_the_page(self):
        """A section can be computed, tested and never rendered, because wiring it in is a separate edit from
        writing it. That happened to the structural checks on belief pages and nothing caught it."""
        for pid, h in self.html.items():
            if isinstance(pid, str): continue
            if self.c.integ.of(pid):
                self.assertIn('Structural Checks', h,
                              f'{self.c.key[pid]} has structural findings that never reach the page')
            if self.c.sens.of(pid)['n'] and self.c.kind(pid) in ('belief', 'claim'):
                self.assertIn('What Would Change the Answer', h,
                              f'{self.c.key[pid]} has sensitivity inputs that never reach the page')

    def test_every_page_publishes_its_numbers_as_data(self):
        """HTML is for a reader. An institution reads with a script, and a score it has to scrape is a score
        nobody checks."""
        import json as _json
        for pid in self.c.specs:
            path = os.path.join(self.dir, 'p', self.c.key[pid] + '.json')
            self.assertTrue(os.path.exists(path), f'{self.c.key[pid]} has no JSON beside it')
            with open(path) as fh: d = _json.load(fh)
            self.assertEqual(d['id'], pid)
            self.assertEqual(d['key'], self.c.key[pid])
            self.assertAlmostEqual(d['truth'], self.c.truth(pid), places=5,
                                   msg=f'{self.c.key[pid]} JSON truth disagrees with the engine')
            self.assertAlmostEqual(d['confidence'], self.c.conf.of(pid), places=5)
            self.assertEqual(len(d['checks']), len(self.c.integ.of(pid)))

    def test_the_index_lists_every_page_and_points_at_files_that_exist(self):
        import json as _json
        with open(os.path.join(self.dir, 'data', 'pages_index.json')) as fh: idx = _json.load(fh)
        self.assertEqual(idx['count'], len(self.c.specs))
        keys = {r['key'] for r in idx['pages']}
        self.assertEqual(keys, {self.c.key[p] for p in self.c.specs})
        for r in idx['pages'][:20]:
            for rel in (r['page'], r['json']):
                self.assertTrue(os.path.exists(os.path.join(self.dir, rel)), f'{rel} is listed and missing')

    def test_the_front_page_is_the_home_page_and_every_link_on_it_reaches_the_site(self):
        """The bare address of the site opened a page written by hand, with invented scores and counts years out of
        date, because nothing built it and no test could keep it true. It is the site's own home page now, one folder
        up, so the same links are read from another place."""
        import front, render_site, shutil, tempfile
        sys.path.insert(0, os.path.dirname(HERE))
        import check_front_page as FRONT
        d = tempfile.mkdtemp(prefix='ise-render-top-'); self.addCleanup(shutil.rmtree, d, True)
        os.symlink(self.dir, os.path.join(d, 'beliefs'))
        front.top(d)
        self.assertEqual(FRONT.broken(d), [])
        links = FRONT.parse(os.path.join(d, 'index.html')).links
        self.assertGreater(len(links), 60)
        self.assertEqual(len(links) - 1, len(FRONT.parse(os.path.join(self.dir, 'index.html')).links), 'every link and the canonical one')
        with open(os.path.join(d, '404.html'), encoding='utf-8') as fh: whole = re.findall(r'href="([^"]+)"', fh.read())
        self.assertEqual(len(whole), 3)
        for link in whole:
            self.assertTrue(link.startswith(render_site.PUBLIC), link)
            self.assertTrue(os.path.exists(os.path.join(self.dir, link[len(render_site.PUBLIC):] or 'index.html')), link)

    def test_finding_a_page_is_an_enhancement_and_not_a_requirement(self):
        """Thousands of pages with no way to look one up is a filing cabinet with no drawer labels. The search box is
        created by script, so a reader without JavaScript still has every page and nothing missing, which is this
        site's rule everywhere else: the list is in the static HTML, a hundred pages to a file, and Next leads from
        each file to the one after it."""
        files = scores_list(self.dir)
        self.assertIn('Find a page', files[0][1], 'no way to look a page up')
        self.assertIn('id="all"', files[0][1], 'the table the search reads has no id')
        listed = [r[1] for _, h in files for r in scores_rows(h)]
        self.assertEqual(sorted(listed), sorted(self.c.href(p) for p in self.c.specs),
                         'following Next from all.html must reach every page once, in the static HTML, before any script runs')
        for name, h in files:
            self.assertNotIn('<noscript', h, f'{name}: nothing here should require a script to read')

    def test_every_page_can_be_cited(self):
        """A score with no way to name the version it came from cannot be quoted in anything anybody has to
        stand behind, because these numbers move as the argument is worked on."""
        import json as _json
        for pid, h in self.html.items():
            if isinstance(pid, str): continue
            self.assertIn('Cite this page', h, f'{self.c.key[pid]} cannot be cited')
            self.assertIn('revision', h, f'{self.c.key[pid]} does not say which revision it is')
            with open(os.path.join(self.dir, 'p', self.c.key[pid] + '.json')) as fh: d = _json.load(fh)
            self.assertIn('cite', d)
            self.assertIn(self.c.key[pid], d['cite'])
            self.assertIn(f'{self.c.truth(pid):.2f}', d['cite'])

    def test_the_build_says_what_it_was_built_from(self):
        """A number nobody can trace to a revision is not citable, and a build that cannot name its revision
        has to say so rather than say nothing: silence reads as an ordinary build."""
        for name in ('index.html', 'method.html'):
            self.assertIn('revision', self.html[name], f'{name} carries no provenance at all')


class TestItCanBeRead(unittest.TestCase):
    """Accessibility, checked on the output. A tool proposed for public use has to clear WCAG A, and these are
    the failures that were actually here: no way past the breadcrumb, table cells whose header a screen reader
    had to infer, links whose entire text was "0.50", and the grey that marks an unargued factor being the
    least readable thing on the page."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        cls.html, cls.c, cls.dir = cls.parent.html, cls.parent.c, cls.parent.dir

    def test_every_page_can_be_skipped_into(self):
        for key, h in self.html.items():
            name = key if isinstance(key, str) else self.c.key[key]
            self.assertIn('class="skip"', h, f'{name} has no way past the breadcrumb')

    def test_every_column_header_declares_its_column(self):
        """The tag boundary in the pattern matters: written without it this matched `<thead>` too, which is
        the same mistake ths() was making, so the test agreed with the bug instead of catching it."""
        for key, h in self.html.items():
            name = key if isinstance(key, str) else self.c.key[key]
            m = re.search(r'<th(?=[\s>])(?![^>]*scope=)[^>]*>', h)
            self.assertIsNone(m, f'{name} has a header without scope: {m.group(0) if m else ""}')

    def test_no_link_is_only_a_number(self):
        """"Link, zero point five zero" is what a screen reader says otherwise."""
        for key, h in self.html.items():
            name = key if isinstance(key, str) else self.c.key[key]
            m = re.search(r'<a class="n"(?![^>]*aria-label)[^>]*>', h)
            self.assertIsNone(m, f'{name} has an unlabelled number link')

    def test_headings_go_down_one_level_at_a_time(self):
        for key, h in self.html.items():
            name = key if isinstance(key, str) else self.c.key[key]
            prev = 0
            for lvl in (int(x) for x in re.findall(r'<h([1-6])[ >]', h)):
                if prev: self.assertLessEqual(lvl, prev + 1, f'{name} skips from h{prev} to h{lvl}')
                prev = lvl

    def test_every_colour_pair_clears_the_contrast_threshold(self):
        """Including, especially, the grey that means "nobody has argued this factor". It carries information,
        so it cannot be the hardest thing on the page to read."""
        import render_site
        def lum(hexcol):
            x = hexcol.lstrip('#')
            ch = [int(x[i:i + 2], 16) / 255 for i in (0, 2, 4)]
            f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
            return 0.2126 * f(ch[0]) + 0.7152 * f(ch[1]) + 0.0722 * f(ch[2])
        def ratio(a, b):
            hi, lo = sorted((lum(a), lum(b)), reverse=True)
            return (hi + 0.05) / (lo + 0.05)
        css = render_site.CSS
        blocks = re.findall(r'(?:^:root|@media[^{]*\{:root[^{]*)\{([^}]*)\}', css, re.M)
        self.assertTrue(blocks, 'no theme variables found')
        for block in blocks:
            v = dict(re.findall(r'--([a-z0-9-]+):(#[0-9a-f]{6})', block))
            if not {'mute', 'const', 'paper'} <= set(v): continue
            for fg in ('ink', 'ink2', 'mute', 'const'):
                for bg in ('paper', 'ground', 'head', 'tile'):
                    if fg in v and bg in v:
                        r = ratio(v[fg], v[bg])
                        self.assertGreaterEqual(round(r, 2), 4.5, f'{fg} {v[fg]} on {bg} {v[bg]} is {r:.2f}:1')

    def test_a_title_runs_the_width_of_the_page(self):
        """Balancing a title's lines makes them the same length by breaking each one early, so on a wide screen
        every title of more than one line stood beside a blank strip about a fifth of the page wide."""
        import render_site
        rules = [(sel.strip(), body) for sel, body in re.findall(r'([^{}]+)\{([^{}]*)\}', render_site.CSS)
                 if re.search(r'\bh1\b', sel)]
        self.assertIn('h1', [sel for sel, _ in rules], 'the stylesheet has no rule for the page title')
        for sel, body in rules:
            self.assertNotIn('text-wrap:balance', body, f'{sel} balances its lines')


class TestTheCaveatsReachThePage(unittest.TestCase):
    """A disclosure computed and not rendered is the same as no disclosure, and it is harder to notice. These
    ask the built HTML, not the engine, because that is the difference the defect turned on."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        cls.html, cls.c = cls.parent.html, cls.parent.c

    def test_a_priced_page_says_how_many_of_its_rows_state_no_range(self):
        """The string was built into a local called `note` and never concatenated into anything, so the
        readout the whole range feature exists for ended at the benefit-to-cost ratio. A page says it beside its net where
        it has one and in its structural checks wherever a priced row has no range."""
        priced = [p for p in self.c.specs if (self.c.stats(p).get('ev_range') or {}).get('priced')]
        self.assertTrue(priced, 'no page in the corpus prices anything')
        for pid in priced:
            s = self.c.stats(pid); rg = s['ev_range']
            h = self.html[pid]
            self.assertEqual('Every priced cost and benefit states a range' in h, bool(s['unit_nets']) and not rg['no_range'], self.c.key[pid])
            if rg['no_range']:
                self.assertRegex(h, rf'\b{rg["no_range"]} of (?:the )?{rg["priced"]} priced costs and benefits have no range', f'{self.c.key[pid]} does not disclose its range coverage')

    def test_no_page_presents_a_band_that_runs_backwards(self):
        nets = [(c.key[pid], c.stats(pid)) for c in (self.c, self._priced_with_ranges()) for pid in c.specs if c.stats(pid).get('netev') is not None]
        self.assertTrue(nets, 'no page has a net')
        for key, s in nets: self.assertLessEqual(s['netev_low'], s['netev_high'] + 1e-9, key)

    def test_the_range_readout_and_the_structural_check_agree(self):
        """One said "2 of 2 priced rows state one number and no range" while the other presented a band as the
        ends of stated estimates. Both now count a row as ranged only when it states both ends.

        No row in the published corpus states a range, so the branch where the check should stay silent could
        not run against it and was a check in name only. A second corpus supplies the rows that do."""
        seen = {'flagged': 0, 'silent': 0}
        for c in (self.c, self._priced_with_ranges()):
            for pid in c.specs:
                rg = c.stats(pid).get('ev_range') or {}
                if not rg.get('priced'): continue
                check = [w for _s, t, w in c.integ.of(pid) if t == 'Costs and benefits given as single figures']
                if rg['no_range']:
                    seen['flagged'] += 1
                    self.assertTrue(check, c.key[pid])
                    self.assertIn(f'{rg["no_range"]} of {rg["priced"]} priced costs and benefits', check[0])
                else:
                    seen['silent'] += 1
                    self.assertFalse(check, c.key[pid])
        self.assertGreater(seen['flagged'], 0, 'nothing exercised the case where the check fires')
        self.assertGreater(seen['silent'], 0, 'nothing exercised the case where the check stays silent')

    @staticmethod
    def _priced_with_ranges():
        """A belief whose priced rows do state both ends, which nothing in the published corpus does."""
        import tempfile
        import ise_tables as IT, render_site as RS
        pages = [dict(key='b', kind='belief', text='The reform would work.', etype='statistics', erq=3, erp=100),
                 dict(key='g', kind='claim', text='It saves money every year it runs.', etype='statistics'),
                 dict(key='x', kind='claim', text='It costs money to set up in the first year.', etype='statistics')]
        edges = [dict(page='b', section='cba', side='agree', claim='g', category='dollars',
                      magnitude=100, mag_low=80, mag_high=130),
                 dict(page='b', section='cba', side='disagree', claim='x', category='dollars',
                      magnitude=50, mag_low=40, mag_high=75)]
        d = tempfile.mkdtemp()
        IT.write_csv(pages, edges, d)
        return RS.Corpus(d, 'ranged')


class TestThePublishedContractIsRunnable(unittest.TestCase):
    """The site claims an implementation in any language can be held to these rules without cloning anything.
    That is only true if what is published is the whole contract and the published numbers are the ones the
    engine actually produces, so this runs the engine against the published files rather than the checked-in
    ones."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        cls.dir = cls.parent.dir

    def _load(self, name):
        import json
        with open(os.path.join(self.dir, 'data', 'conformance_' + name), encoding='utf-8') as fh:
            return json.load(fh)

    def test_both_halves_of_the_contract_are_published(self):
        for name in ('corpus.json', 'expected.json'):
            self.assertTrue(os.path.exists(os.path.join(self.dir, 'data', 'conformance_' + name)), name)

    def test_the_published_corpus_carries_everything_a_port_needs(self):
        """Constants and tier weights included. A contract that asks a port to already know eighteen weights
        held in this repository's Python is not a contract a port can run."""
        import evidence as EV
        d = self._load('corpus.json')
        self.assertEqual({c['name'] for c in d['constants']}, {'K', 'UNARG', 'DEFLINK', 'DEFIMP', 'DEFUNIQ'})
        self.assertEqual({t['etype']: t['weight'] for t in d['tiers']},
                         {k: w for k, (w, _r, _m) in EV.ESIW.items()})
        self.assertTrue(d['pages'] and d['edges'])

    def test_the_engine_reproduces_the_published_numbers(self):
        import conformance as C
        got = C.compute(self._load('corpus.json'))
        want = self._load('expected.json')
        for table in ('pages', 'edges'):
            for key, exp in want[table].items():
                have = got[table].get(key)
                self.assertIsNotNone(have, f'{table}[{key}] in the published expectations, not in the result')
                for field, v in exp.items():
                    if not isinstance(v, (int, float)) or isinstance(v, bool): continue
                    self.assertAlmostEqual(float(have[field]), float(v), places=9,
                                           msg=f'{table}[{key}].{field}')


class TestThePublishedNumbersAreReproducible(unittest.TestCase):
    """Every number the site publishes is presented as computable from the two tables, which is only useful if
    two people computing it get the same answer. Floating point across machines does not guarantee the last
    bit, so nothing published may carry more precision than the engine's own tolerance."""

    TOL_DIGITS = 9    # conformance compares to 1e-9; publishing past that is noise that cannot be reproduced

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        cls.dir = cls.parent.dir

    def test_no_published_number_carries_more_precision_than_the_tolerance(self):
        """It was one field: the confidence inside each page's verdict, passed through raw while every other
        number went through round(). Two builds of one revision on different machines disagreed in the last
        bit of it on 133 of 261 pages, which reads as the site being irreproducible and was not."""
        import json
        with open(os.path.join(self.dir, 'data', 'pages_index.json')) as fh:
            idx = json.load(fh)
        long = {}

        def walk(o, path=''):
            if isinstance(o, dict):
                for k, v in o.items(): walk(v, f'{path}.{k}' if path else k)
            elif isinstance(o, list):
                for v in o: walk(v, path + '[]')
            elif isinstance(o, float) and len(repr(o).split('.')[-1]) > self.TOL_DIGITS:
                long[path] = long.get(path, 0) + 1

        for r in idx['pages']:
            with open(os.path.join(self.dir, r['json'])) as fh: walk(json.load(fh))
        self.assertEqual(long, {}, f'published beyond {self.TOL_DIGITS} decimals: {sorted(long)}')
        self.assertTrue(idx['pages'], 'no pages were checked')


class TestEveryExportCarriesTheSameTwoTables(unittest.TestCase):
    """The site publishes the same `page` and `edge` tables in five shapes: the reviewable CSVs, JSON, XML, a
    SQL data file and a loaded SQLite database. An analyst picks one and works from it, so a field the XML
    writer drops or the SQL escaper mangles is wrong data delivered with the site's name on it, in a shape
    nobody who reads the JSON would ever see. Nothing compared them until this."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        import json, sqlite3
        import xml.etree.ElementTree as ET
        cls.json, cls.sqlite3, cls.ET = json, sqlite3, ET
        d = os.path.join(cls.parent.dir, 'data')
        with open(os.path.join(d, 'ise.json')) as fh: cls.j = json.load(fh)
        cls.root = ET.parse(os.path.join(d, 'ise.xml')).getroot()
        cls.con = sqlite3.connect(os.path.join(d, 'ise.sqlite'))

    @classmethod
    def tearDownClass(cls):
        cls.con.close()

    @staticmethod
    def _same(a, b):
        """Equal as data. SQLite hands back a NUMERIC column as a float, so 50 and 50.0 are the same number
        written down twice, not a difference in what was published."""
        if a is None or b is None: return a is None and b is None
        if isinstance(b, (int, float)) and not isinstance(b, bool):
            try: return float(a) == float(b)
            except (TypeError, ValueError): return False
        return str(a) == str(b)

    def test_every_shape_holds_every_row(self):
        for table, tag in (('page', 'page'), ('edge', 'edge'), ('topic', 'topic'), ('topic_row', 'topic_row')):
            n = len(self.j[table + 's'])
            self.assertGreater(n, 0, f'the JSON export carries no {table} rows')
            self.assertEqual(len(self.root.findall('.//' + tag)), n, f'the XML dropped {table} rows')
            self.assertEqual(self.con.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0], n,
                             f'the database dropped {table} rows')

    def test_the_database_holds_what_the_json_holds(self):
        checked = 0
        for table in ('page', 'edge', 'topic', 'topic_row'):
            cols = [r[1] for r in self.con.execute(f'PRAGMA table_info({table})')]
            db = {r[0]: dict(zip(cols, r)) for r in self.con.execute(f'SELECT * FROM {table}')}
            for row in self.j[table + 's']:
                ident = row['key'] if table == 'topic' else row['id']
                have = db.get(ident)
                self.assertIsNotNone(have, f'{table} {ident} is in the JSON and not the database')
                for k, v in row.items():
                    if k not in cols: continue
                    checked += 1
                    if k == 'attrs':
                        got = self.json.loads(have[k]) if isinstance(have[k], str) and have[k] else have[k]
                        self.assertEqual(got, v, f'{table} {ident}.attrs')
                    else:
                        self.assertTrue(self._same(have[k], v),
                                        f'{table} {ident}.{k}: database {have[k]!r}, JSON {v!r}')
        self.assertGreater(checked, 1000, 'this compared almost nothing')

    def test_the_xml_holds_what_the_json_holds(self):
        checked = 0
        for table, tag in (('page', 'page'), ('edge', 'edge'), ('topic', 'topic'), ('topic_row', 'topic_row')):
            x = {(e.get('key') if table == 'topic' else int(e.get('id'))): e for e in self.root.findall('.//' + tag)}
            for row in self.j[table + 's']:
                ident = row['key'] if table == 'topic' else row['id']
                e = x.get(ident)
                self.assertIsNotNone(e, f'{table} {ident} is in the JSON and not the XML')
                for k, v in row.items():
                    if v is None or k == 'attrs': continue
                    checked += 1
                    got = e.get(k)
                    if got is None:
                        child = e.find(k)
                        got = child.text if child is not None else None
                    self.assertTrue(self._same(got, v),
                                    f'{table} {ident}.{k}: XML {got!r}, JSON {v!r}')
        self.assertGreater(checked, 1000, 'this compared almost nothing')

    def test_the_topics_and_their_rows_are_in_every_shape(self):
        """The site is one page per topic now, and a topic's cells are rows. An export that carried pages and
        edges and not these was the site with its directory missing."""
        self.assertEqual(len(self.j['topics']), len(self.parent.c.topics))
        self.assertEqual(len(self.j['topic_rows']), sum(len(v) for v in self.parent.c.topic_rows.values()))
        self.assertGreater(len(self.j['topic_rows']), 0, 'no topic has rows, so the shape is untested')
        keyed = [r for r in self.j['topic_rows'] if r.get('claim_id')]
        self.assertTrue(keyed, 'no topic row points at a page, so the id check below would never run')
        for r in keyed:
            self.assertIn(r['claim_id'], {p['id'] for p in self.j['pages']}, 'a topic row names a page that is not in the export')
        parents = {t['parent'] for t in self.j['topics'] if t.get('parent')}
        self.assertTrue(parents <= {t['key'] for t in self.j['topics']}, 'a topic names a parent that is not a topic')


class TestTheMethodPageStatesEveryRule(unittest.TestCase):
    """It is subtitled "every rule on one page", and a reader who cannot find the rule that produced the number
    in front of them has been told the site is transparent and handed something they cannot check.

    The conformance contract in conformance.py enumerates the rules an implementation must get right. This
    holds the reader-facing page to the same list. It was missing three: the load-bearing minimum, which is
    why a belief that cites findings can still read lower than its rows argue (TestTheMethodPageDescribesThisBuild checks the count
    it prints), and how an importance page and a media page compute their own scores."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        cls.prose = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', cls.parent.html['method.html']))

    # contract rule -> a phrase the page has to carry for that rule to be stated at all
    RULES = {
        '1 starting point': 'p₀ = 0.5 + 0.5',
        '1 starting weight': 'w = k × 2 × ERQ',
        '2 confidence renormalises': 'renormalis',
        '3 a row is signed': '2 × Truth − 1',
        '4 POS and NEG take sides by sign': 'the side its sign puts it on',
        '5 argued truth': '(POS + w × p₀)',
        '5 belief score': 'POS − NEG',
        '6 the load-bearing minimum': 'min(Logical validity as argued',
        '6 truth lies between its two parts': '(a × Logical validity + v × Verification) / (a + v)',
        '7 an importance page is a maximum': 'max over the interests',
        '8 a media page scores twice': 'quality from its own argument rows',
    }

    def test_it_states_every_rule_the_contract_enumerates(self):
        missing = [name for name, phrase in self.RULES.items() if phrase not in self.prose]
        self.assertEqual(missing, [], f'the method page does not state: {missing}')

    def test_the_list_is_checked_against_a_page_that_has_content(self):
        """So this cannot pass by comparing an empty page against an empty list."""
        self.assertGreater(len(self.prose), 5000)
        self.assertGreaterEqual(len(self.RULES), 10)


class TestTheMethodPageDescribesThisBuild(unittest.TestCase):
    """The method page said "the five beliefs here read 0.50 while citing twenty findings", "1911 pages on one
    topic" and "nothing in this corpus sits deeper than the sweep reaches" long after each stopped being true.
    Every count it prints is now worked out from the build, and each is checked here against the corpus."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        cls.c = cls.parent.c
        cls.text = readable(cls.parent.html['method.html'])

    def test_no_stale_count_survives(self):
        for stale in ('the five beliefs here', 'twenty findings', 'pages on one topic', 'Nothing in this corpus sits deeper',
                      'only typed numbers', 'is a rule, not a judgement'):
            self.assertNotIn(stale, self.text, f'the method page still says {stale!r}')

    def test_the_held_beliefs_are_counted_from_the_build(self):
        import method
        held = [b for b in self.c.beliefs if self.c.stats(b)['held']]
        cited = sum(self.c.stats(b)['nsupp'] + self.c.stats(b)['nweak'] for b in held)
        # the live tables hold beliefs down, so the sentence for a build that holds none is checked on the small corpus
        # in TestEveryBeliefIsPublishedAndTheCompleteOnesComeFirst
        want = [f'{method.count_words(len(held))} belief', f'citing {cited} finding'] if held else ['no belief is held below what its rows argue']
        for w in want: self.assertIn(w, self.text)

    def test_the_corpus_and_the_sweep_are_counted_from_the_build(self):
        topics = {self.c.topic_of(b) for b in self.c.beliefs if self.c.topic_of(b)}
        self.assertIn(f'{len(self.c.specs)} pages, {len(self.c.beliefs)} of them beliefs, filed under {len(topics)} topics', self.text)
        swept = [p for p in self.c.specs if self.c.kind(p) in ('belief', 'claim')]
        deep = [p for p in swept if self.c.sens.of(p)['n'] and self.c.sens.of(p)['deeper'] > 0]
        self.assertIn(f'{len(deep)} of the {len(swept)}' if deep else f'none of the {len(swept)}', self.text)

    def test_every_number_a_page_prints_is_defined_here(self):
        """EVS, the four kind-of-dispute numbers and their 0.1 margin, the cost-benefit arithmetic, and the
        structural checks were printed on pages and defined nowhere."""
        for phrase in ('ESIW × Linkage × ERQ × ERP/100', 'read by no score', 'Evidence on both sides', 'Linkages argued down',
                       'Value-ranking gap', 'Ease of resolution', 'at least 0.1', 'the typed estimate × Likelihood',
                       'every benefit at its low end', 'competing', 'A phrase match never lowers a score.'):
            self.assertIn(phrase, self.text, f'the method page does not define {phrase!r}')

    def test_the_structural_checks_listed_are_the_ones_the_pages_run(self):
        import integrity as IG
        listed = {t for _, t, _ in IG.CHECKS}
        for _, title, _ in IG.CHECKS: self.assertIn(title, self.text)
        found = {f['title'] for f in self.c.integ.corpus()}
        self.assertEqual(found - listed, set(), 'a structural check the pages report is missing from integrity.CHECKS and the method page')

    def test_the_rules_the_engine_does_not_run_are_named(self):
        self.assertIn('Rules in the wiki this site does not run', self.text)
        for rule in ('Lifecycle multipliers', 'TopicRank', 'scope, magnitude, reversibility and urgency', 'agree share of all argued strength'):
            self.assertIn(rule, self.text)

    def test_the_kind_of_dispute_on_a_page_links_its_definition(self):
        checked = 0
        for b in self.c.beliefs:
            if not self.c.stats(b)['dispute']: continue
            h = self.parent.html[b]
            # the kind's name is the one link to its definition; the factors it was computed from are plain words, so
            # one entry does not link the same place four times
            self.assertRegex(h, r'<dt>Kind of dispute</dt><dd><a href="\.\./method\.html#dispute">[^<]+</a> · evidence on both sides ')
            self.assertNotIn('>evidence on both sides</a>', h)
            checked += 1
        self.assertGreater(checked, 0)
        self.assertIn('id="dispute"', self.parent.html['method.html'])


class TestNoPageCarriesAParagraphWrittenForIt(unittest.TestCase):
    """The owner's direction, December 2026: "I don't want essays written for each page. I don't want it to be AI
    summaries. I don't want you to generate paragraphs. I want it to be a simple template and form that all similar
    pages share with no differences between any page except what rises to the top of a specific page based on score
    results. Remove all commentary, intros, outros like this from every page on the site and remember never to put them
    back." The cells that held them are retired (ise_tables.RETIRED): the tables carry none, nothing read or written
    carries one, and no page shows the part that printed it."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html') or not os.path.isdir(cls.parent.dir): cls.parent.setUpClass()
        cls.c, cls.html = cls.parent.c, cls.parent.html

    def test_the_tables_hold_nothing_in_a_retired_cell(self):
        import csv, ise_tables as IT
        csv.field_size_limit(10 ** 9)
        seen = 0
        for name, cols in IT.RETIRED.items():
            with open(os.path.join(HERE, 'content', name + '.csv'), newline='', encoding='utf-8') as fh:
                for r in csv.DictReader(fh):
                    seen += 1
                    for col in cols:
                        self.assertFalse((r.get(col) or '').strip(), f'{name}.csv: {r.get("key")} has a {col} typed for it')
        self.assertGreater(seen, 1000)

    def test_a_retired_cell_survives_neither_a_write_nor_a_read(self):
        import csv, ise_tables as IT
        d = tempfile.mkdtemp(prefix='ise-retired-')
        try:
            pages = [dict(key='b', kind='belief', text='Denver should build protected bike lanes on every arterial street.',
                          hook='Ever been doored?', question='Would lanes help?', ask='Add a counterexample.', bottom_line='Probably.')]
            groups = [dict(key='g', name='Denver cyclists', compare='Denver adults who do not ride', definition='People who ride.',
                           organised='Loosely.', speaks_for='Nobody.', record='Thin.')]
            IT.write_csv(pages, [], d, topics=[], groups=groups)
            for name in IT.RETIRED:
                with open(os.path.join(d, name + '.csv'), newline='', encoding='utf-8') as fh:
                    for r in csv.DictReader(fh):
                        for col in IT.RETIRED[name]: self.assertEqual(r[col], '', f'{name}.csv was written with a {col}')
            with open(os.path.join(d, 'pages.csv'), 'a', newline='', encoding='utf-8') as fh:
                csv.DictWriter(fh, fieldnames=IT.PAGE_COLS).writerow(dict(key='b2', kind='belief', text='Denver should plow its bike lanes.', hook='Typed by hand.'))
            read, _ = IT.read_csv(d)
            self.assertEqual([p['key'] for p in read], ['b', 'b2'])
            for p in read:
                for col in IT.RETIRED['pages']: self.assertNotIn(col, p, f'a {col} typed into the file was read back')
            for g in IT.read_groups(d):
                for col in IT.RETIRED['groups']: self.assertNotIn(col, g)
                self.assertEqual(g['compare'], 'Denver adults who do not ride', 'a cell that is not retired was dropped with them')
        finally: shutil.rmtree(d)

    def test_no_page_shows_a_part_that_held_one(self):
        """Matched as the heading or label each part had, never as bare words: a source cited on the site is titled
        "Political Independents: Who They Are, What They Think"."""
        gone = ('class="invite"', '<dt>Bottom line', 'Bottom line, typed by the author', '<span>Bottom Line</span>', '<span>Who They Are</span>',
                '<span>Looked For and Not Found</span>')
        on_a_group = ('How they are organi', 'Who speaks for them', 'How well the record speaks', 'id="who"', 'id="gaps"')
        pages = dict(self.html)
        gdir = os.path.join(self.parent.dir, 'g'); groups = []
        for f in sorted(os.listdir(gdir)):
            with open(os.path.join(gdir, f), encoding='utf-8') as fh: pages['g/' + f] = fh.read(); groups.append('g/' + f)
        self.assertGreater(len(groups), 20)
        for pid, h in pages.items():
            for words in gone + (on_a_group if pid in groups else ()):
                self.assertNotIn(words, h, f'{pid} shows {words!r}')

    def test_the_label_over_a_title_opens_the_reasons_for_that_kind_of_page(self):
        """The owner, December 2026: "you should be able to click on 'interest' to have an explanation or even see
        arguments why we need to focus on interests instead of positions". The label over every title is a link: to the
        foundations topic that argues the design where one is filed, and to the guide's account of that page otherwise.
        The case for a design is beliefs with scores, never prose on the page."""
        import render_site as RS
        topic = f'../t/{self.c.topic_href("interests-not-positions")}'
        self.assertEqual(RS.FOUNDATION['interest'], 'interests-not-positions')
        self.assertEqual(RS.FOUNDATION['belief'], 'one-scored-page-per-belief'); self.assertEqual(RS.FOUNDATION['claim'], 'one-scored-page-per-belief')
        seen = Counter()
        for pid, h in self.html.items():
            if isinstance(pid, str): continue
            k = self.c.kind(pid)
            m = re.search(r'<p class="kind"><a href="([^"]+)">([^<]+)</a></p>\s*<h1', h)
            self.assertTrue(m, f'{self.c.key[pid]}: the label over the title is not a link')
            seen[k] += 1
            if k in RS.FOUNDATION:
                self.assertEqual(m.group(1), f'../t/{self.c.topic_href(RS.FOUNDATION[k])}', f'{self.c.key[pid]} ({k}) does not open the reasons for its design')
            else: self.assertTrue(m.group(1).startswith('../reading.html'), f'{self.c.key[pid]} ({k}) opens {m.group(1)}')
        for k in ('belief', 'claim', 'interest', 'linkage'): self.assertGreater(seen[k], 0, f'no {k} page was read')
        gdir = os.path.join(self.parent.dir, 'g')
        for f in sorted(os.listdir(gdir)):
            with open(os.path.join(gdir, f), encoding='utf-8') as fh: h = fh.read()
            self.assertIn(f'<p class="kind"><a href="{topic}">Group</a></p>', h, f)

    def test_the_foundations_topic_lists_its_belief_like_any_other_topic(self):
        import render_site as RS
        c = self.c
        self.assertIn(RS.FOUNDATIONS, c.topics); self.assertEqual({c.topics[t].get('parent') for t in set(RS.FOUNDATION.values())}, {RS.FOUNDATIONS})
        with open(os.path.join(self.parent.dir, 't', c.topic_href('interests-not-positions')), encoding='utf-8') as fh: page = fh.read()
        with open(os.path.join(self.parent.dir, 't', c.topic_href(RS.FOUNDATIONS)), encoding='utf-8') as fh: above = fh.read()
        beliefs = c.topic_beliefs('interests-not-positions')
        self.assertTrue(beliefs, 'the topic that argues for interests over positions holds no belief')
        for b in beliefs:
            self.assertIn(f'href="../p/{c.href(b)}"', page)
            sp = c.specs[b]
            self.assertTrue(sp['args']['agree'] and sp['args']['disagree'], f'{c.key[b]} argues its design one way only')
        self.assertIn(f'href="{c.topic_href("interests-not-positions")}"', above, 'the foundations topic does not list its sub-topic')
        # every topic a label opens argues its design both ways, and the home page links the topic they sit under
        for t in sorted(set(RS.FOUNDATION.values())):
            held = c.topic_beliefs(t)
            self.assertTrue(held, f'{t} argues a design and holds no belief')
            for b in held:
                sp = c.specs[b]
                self.assertTrue(sp['args']['agree'] and sp['args']['disagree'], f'{c.key[b]} argues its design one way only')
            self.assertIn(f'href="{c.topic_href(t)}"', above, f'the foundations topic does not list {t}')
        self.assertIn(f'href="t/{c.topic_href(RS.FOUNDATIONS)}"', self.parent.html['index.html'], 'the home page does not link the beliefs about the site itself')

    def test_every_group_page_has_the_same_parts_under_the_same_captions(self):
        """Group pages differ in their entries and in nothing else: the line under a part's heading reads the same on
        every group page that has the part, but for the name of the group and of the group it is compared with."""
        gdir = os.path.join(self.parent.dir, 'g'); said = {}
        for f in sorted(os.listdir(gdir)):
            with open(os.path.join(gdir, f), encoding='utf-8') as fh: h = fh.read()
            g = self.c.groups[f[:-5]]
            for sec in re.findall(r'<section\b[^>]*>\s*<h2\b.*?</section>', h, re.S):
                title = re.search(r'<h2\b[^>]*><span>(.*?)</span>', sec, re.S).group(1)
                cap = ' '.join(re.findall(r'<p class="blurb">(.*?)</p>', sec, re.S))
                for k in ('compare', 'name'):
                    v = htmlmod.escape(g.get(k) or '', quote=False)
                    if v: cap = cap.replace(v, '{' + k + '}').replace(v[:1].lower() + v[1:], '{' + k + '}')
                said.setdefault(title, set()).add(cap)
        self.assertIn('Interests and Motivations', said)
        self.assertTrue(any(c for caps in said.values() for c in caps), 'no caption was read, so nothing was compared')
        for title, caps in said.items():
            self.assertEqual(len(caps), 1, f'the line under {title} is not the same on every group page: {sorted(caps)[:2]}')


class TestTheLabelsTypedByAnAuthorSaySo(unittest.TestCase):
    """Pages said "Nothing is typed" and "the only typed numbers in the system" while a bottom line, value
    rankings, criteria labels, the load-bearing flag and every evidence classification were typed by an author."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html') or not os.path.isdir(cls.parent.dir): cls.parent.setUpClass()
        cls.c, cls.html = cls.parent.c, cls.parent.html

    def test_no_page_claims_nothing_is_typed(self):
        for pid, h in self.html.items():
            t = readable(h)
            self.assertNotIn('Nothing is typed', t, f'{pid} says nothing is typed')
            self.assertNotIn('nothing here is typed', t, f'{pid} says nothing is typed')
            self.assertNotIn('only typed numbers in the system', t, f'{pid} says the estimates are the only typed numbers')

    def _typed(self, key):
        """The words the last line of a page's Scoring Engine should hold, read off the tables and not off the page's own code."""
        import ise_tables as IT
        p, at = self.tables[0][key], self.tables[1].get(key, {})
        cell = lambda row, *names: any(str('' if row.get(n) is None else row[n]).strip() for n in names)
        extras = lambda section: [IT.parse_extra(e.get('extra')) for e in at.get(section, [])]
        def listed(names): return ', '.join(names[:-1]) + ' and ' + names[-1] if len(names) > 1 else ''.join(names)
        def spread(rows, names, on_each, on_some):
            """What every one of these rows has typed, then what only some of them have, each said once."""
            got = {n: sum(cell(r, x) for r in rows) for n, x in names}
            every, few = [n for n, k in got.items() if k and k == len(rows)], [n for n, k in got.items() if 0 < k < len(rows)]
            return ([on_each(every)] if every else []) + ([on_some(few)] if few else [])
        figures = (('source type', 'etype'), ('replications', 'erq'), ('share agreeing', 'erp'))
        kind, topic = p['kind'], self.c.topics.get(self.c.topic_of(self.c.tabs[key]) or '')
        if kind not in ('belief', 'claim'):
            return [words for words, names in {
                'media': (('the type of work', ('type',)), ('the line on what it shows', ('bridge',))),
                'interest': (('what the interest is measured by', ('measured_by',)), ('the value it serves', ('value',)),
                             ('the expected readings' if cell(p, 'if_true') and cell(p, 'if_false') else 'the expected reading', ('if_true', 'if_false')), ('the latest reading', ('latest',))),
                'linkage': (('the kind of thing it connects', ('type',)), ('the direction it pushes', ('direction',)), ('how X bears on Y, in one sentence', ('bridge',))),
                'importance': (('the kind of entry it weighs', ('rowkind',)), ('who is affected by what it says', ('bridge',))),
                'driver': (('the side the interest drives', ('direction',)), ('what would show the position is driven by something else', ('bridge',))),
                'uniqueness': (('what X says that Z does not', ('bridge',)),), 'equivalence': (('what separates them', ('bridge',)),),
            }[kind] if cell(p, *names)]
        priced = [e for e in at.get('cba', []) if cell(e, 'magnitude')]
        whole = [e for e in priced if cell(e, 'mag_low') and cell(e, 'mag_high')]
        found = [self.tables[0][e['claim']] for e in at.get('evidence', []) if e.get('claim') in self.tables[0]]
        ranked = [who for who, x in (("supporters'", 'srank'), ("opponents'", 'orank')) if any(cell(v, x) for v in extras('value'))]
        of = lambda names: 'the four labels' if len(names) == 4 else f'the {listed(names)} label' + 's' * (len(names) > 1)
        return [w for w in (
            'the position on the topic axis' if cell(p, 'positivity') and (not topic or cell(topic, 'axis')) else '',
            *spread([p], figures, lambda n: f'the {listed(n)} for this {kind}', None),
            *spread(found, figures, lambda n: f'the {listed(n)} for each finding', lambda n: f'the {listed(n)} for some findings'),
            *spread(extras('criterion'), [(n, n.lower()) for n in ('Validity', 'Reliability', 'Linkage', 'Importance')],
                    lambda n: of(n) + ' on each objective criterion', lambda n: of(n) + ' on some objective criteria'),
            f'the {listed(ranked)} value rankings' if ranked else '',
            *spread(extras('component'), (('flag', 'lb'),), lambda n: 'the load-bearing flag on each component', lambda n: 'the load-bearing flag on some components'),
            'the cost and benefit estimates' + ('' if not whole else ' and their ranges' if len(whole) == len(priced) else ', some with a range') if priced else '') if w]

    def test_the_scoring_engine_names_what_was_typed_on_the_page_and_nothing_else(self):
        """Every claim page said an author had typed its value rankings, criterion labels and cost estimates, none of which a
        claim has, because one list was written for each kind of page (December 2026)."""
        import ise_tables as IT
        pages, edges = IT.read_csv(os.path.join(HERE, 'content'))
        at = {}
        for e in edges: at.setdefault(e['page'], {}).setdefault(e['section'], []).append(e)
        type(self).tables = ({p['key']: p for p in pages}, at)
        said, wrong = {}, []
        for pid, h in self.html.items():
            if isinstance(pid, str): continue
            got = re.search(r'Typed by an author, not computed: (.*?)\.</', h, re.S)
            want = self._typed(self.c.key[pid])
            for w in want or ['nothing']: said.setdefault(w, set()).add(self.c.kind(pid))
            if (readable(got.group(1)).split('; ') if got else []) != want: wrong.append((self.c.key[pid], got and got.group(1), want))
        self.assertEqual(wrong[:5], [], f'{len(wrong)} pages name something nobody typed there, or leave out something somebody did')
        for w in ('nothing', 'the load-bearing flag on each component', 'the four labels on each objective criterion', 'how X bears on Y, in one sentence', 'the source type for this claim'):
            self.assertIn(w, said, 'no page was read that shows this case')

    def test_an_interest_page_has_a_check_table_only_where_a_reading_is_typed(self):
        """630 interest pages explained the readings in a check table they did not have (December 2026)."""
        seen = set()
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) != 'interest': continue
            typed = any((self.c.specs[pid].get(k) or '').strip() for k in ('if_true', 'if_false', 'latest')); seen.add(typed)
            self.assertEqual('check table' in readable(h).lower(), typed, self.c.key[pid])
        self.assertEqual(seen, {True, False}, 'some case was never read')

    def test_a_page_of_another_kind_does_not_repeat_the_guide(self):
        """3,860 linkage, interest, media, importance, uniqueness, equivalence and driver pages each ended with the same
        definitions as every other page of their kind, up to 234 words of them (December 2026). The guide holds them."""
        read = {}
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) in ('belief', 'claim'): continue
            read[self.c.kind(pid)] = read.get(self.c.kind(pid), 0) + 1
            self.assertNotIn('Definitions', re.findall(r'<h2><span>([^<]+)</span>', h), self.c.key[pid])
        self.assertGreaterEqual(len(read), 5, f'too few kinds of page were read: {read}')

    def test_no_page_tells_the_reader_what_to_conclude(self):
        """The readout states numbers. It used to open with a generated sentence that named a verdict, said
        where the page stood, and told the reader whether acting on it paid. Those are judgements assembled
        from the numbers below them, and a reader who wants one can assemble it; a tool that states it in the
        tool's own voice is asking to be quoted as an authority it has no claim to be."""
        banned = ('Verdict', 'Where it stands', 'How much to bet on it', 'Whether acting pays',
                  'What would change it', 'Bottom line')
        checked = 0
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) not in ('belief', 'claim'): continue
            m = re.search(r'<dl class="readout">(.*?)</dl>', h, re.S)
            if not m: continue
            labels = re.findall(r'<dt>(.*?)</dt>', m.group(1))
            checked += 1
            for phrase in banned:
                self.assertNotIn(phrase, labels,
                                 f'{self.c.key[pid]} states a conclusion about its own score: {phrase!r}')
        self.assertGreater(checked, 0, 'no readouts were checked')

    def test_the_captions_sit_under_the_tables_they_explain(self):
        """A caption telling a reader how to read a table is no use before they have seen the table."""
        checked = 0
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) != 'belief': continue
            for m in re.finditer(r'<section[^>]*>(.*?)</section>', h, re.S):
                body = m.group(1)
                b = body.find('<p class="blurb">')
                if b < 0: continue
                table = body.find('<table')
                if table < 0: continue
                self.assertGreater(b, table,
                                   f'{self.c.key[pid]} prints a caption above the table it explains')
                checked += 1
        self.assertGreater(checked, 0, 'no captioned tables were checked')


class TestOnlyFinishedBeliefsArePublished(unittest.TestCase):
    """The public site carries only beliefs that meet the core bar in publish.CORE_BAR, and the pages beneath
    them. Everything else stays in the tables as a draft: not rendered, not linked, and named with what it still
    needs in data/drafts.json. Built on a two-belief corpus: one finished, one a draft the finished one points at."""

    @classmethod
    def setUpClass(cls):
        import tempfile
        import ise_tables as IT, render_site as RS
        pages = [dict(key='a', kind='belief', text='Cities should plant more trees.', topic='t'),
                 dict(key='b', kind='belief', text='Cities should pave their parks.', topic='t'),
                 dict(key='r1', kind='claim', text='Trees cool the streets beneath them.', parent='a'),
                 dict(key='r2', kind='claim', text='Trees cost money to water and prune.', parent='a'),
                 dict(key='e1', kind='claim', text='Shaded streets measure cooler than bare ones.', parent='a'),
                 dict(key='c1', kind='claim', text='Summer street temperature is a fair yardstick for tree planting.', parent='a'),
                 dict(key='p1', kind='claim', text='Planted blocks will read cooler within five years.', parent='a'),
                 dict(key='k1', kind='claim', text='Cooler streets reduce heat illness.', parent='a'),
                 dict(key='i1', kind='interest', text='Residents need cool streets in summer.', parent='a'),
                 dict(key='s1', kind='claim', text='Parks cost more to keep than pavement.', parent='b')]
        edges = [dict(page='a', section='argument', side='agree', claim='r1'), dict(page='a', section='argument', side='disagree', claim='r2'),
                 dict(page='a', section='evidence', side='agree', claim='e1', source='City survey, 2020'), dict(page='a', section='criterion', claim='c1'),
                 dict(page='a', section='prediction', side='agree', claim='p1'),
                 dict(page='a', section='cba', side='agree', claim='k1', category='cases', magnitude='10'),
                 dict(page='a', section='interest', side='agree', claim='i1'), dict(page='a', section='similar', side='extreme', claim='b'),
                 dict(page='b', section='argument', side='agree', claim='s1')]
        d = tempfile.mkdtemp(); IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='')])
        cls.out = tempfile.mkdtemp(); cls.c, cls.broken = RS.build(d, cls.out, gate=True)

    def test_the_finished_belief_is_published_with_everything_beneath_it(self):
        self.assertEqual([self.c.key[b] for b in self.c.beliefs], ['a'])
        for k in ('a', 'r1', 'r2', 'e1', 'c1', 'p1', 'k1', 'i1'):
            self.assertTrue(os.path.exists(os.path.join(self.out, 'p', k + '.html')), f'{k} is beneath a published belief and was not written')

    def test_the_draft_and_its_own_pages_are_not(self):
        for k in ('b', 's1'):
            self.assertFalse(os.path.exists(os.path.join(self.out, 'p', k + '.html')), f'draft page {k} was published')

    def test_a_row_pointing_at_a_draft_keeps_its_words_and_loses_its_link(self):
        with open(os.path.join(self.out, 'p', 'a.html')) as fh: h = fh.read()
        self.assertIn('pave their parks', h)
        self.assertNotIn('href="b.html"', h)
        self.assertEqual(self.broken, [])

    def test_the_drafts_are_named_with_what_they_still_need(self):
        with open(os.path.join(self.out, 'data', 'drafts.json')) as fh: d = json.load(fh)
        self.assertEqual([x['key'] for x in d['drafts']], ['b'])
        self.assertIn('objective criteria', d['drafts'][0]['needs'])
        self.assertNotIn('reasons to agree', d['drafts'][0]['needs'])


class TestEveryBeliefIsPublishedAndTheCompleteOnesComeFirst(unittest.TestCase):
    """The default build publishes every belief in the tables, however far along: an argument somebody started
    is never thrown away. Quality is ranked rather than gated: a belief that meets the bar comes first, and a
    draft is marked as one, in the lists and on its own page, with what it still needs. Same two-belief corpus
    as the gate test above, built without the gate."""

    @classmethod
    def setUpClass(cls):
        import tempfile
        import ise_tables as IT, render_site as RS
        pages = [dict(key='b', kind='belief', text='Cities should pave their parks.', topic='t'),
                 dict(key='a', kind='belief', text='Cities should plant more trees.', topic='t'),
                 dict(key='r1', kind='claim', text='Trees cool the streets beneath them.', parent='a'),
                 dict(key='r2', kind='claim', text='Trees cost money to water and prune.', parent='a'),
                 dict(key='e1', kind='claim', text='Shaded streets measure cooler than bare ones.', parent='a'),
                 dict(key='c1', kind='claim', text='Summer street temperature is a fair yardstick for tree planting.', parent='a'),
                 dict(key='p1', kind='claim', text='Planted blocks will read cooler within five years.', parent='a'),
                 dict(key='k1', kind='claim', text='Cooler streets reduce heat illness.', parent='a'),
                 dict(key='i1', kind='interest', text='Residents need cool streets in summer.', parent='a'),
                 dict(key='s1', kind='claim', text='Parks cost more to keep than pavement.', parent='b'),
                 dict(key='s2', kind='claim', text='Pavement sheds rain into the drains faster than grass.', parent='b'),
                 dict(key='s3', kind='claim', text='Paved parks stay usable after rain.', parent='b')]
        edges = [dict(page='a', section='argument', side='agree', claim='r1'), dict(page='a', section='argument', side='disagree', claim='r2'),
                 dict(page='a', section='evidence', side='agree', claim='e1', source='City survey, 2020'), dict(page='a', section='criterion', claim='c1'),
                 dict(page='a', section='prediction', side='agree', claim='p1'),
                 dict(page='a', section='cba', side='agree', claim='k1', category='cases', magnitude='10'),
                 dict(page='a', section='interest', side='agree', claim='i1'), dict(page='a', section='similar', side='extreme', claim='b'),
                 dict(page='b', section='argument', side='agree', claim='s1'), dict(page='b', section='argument', side='agree', claim='s2'),
                 dict(page='b', section='argument', side='agree', claim='s3')]
        d = tempfile.mkdtemp(); IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='')])
        cls.out = tempfile.mkdtemp(); cls.c, cls.broken = RS.build(d, cls.out)
        cls.f = {}
        for name in ('index.html', 'best.html', 'contested.html'):
            with open(os.path.join(cls.out, name)) as fh: cls.f[name] = fh.read()
        for k in ('a', 'b'):
            with open(os.path.join(cls.out, 'p', k + '.html')) as fh: cls.f[k] = fh.read()

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.out, ignore_errors=True)

    def test_the_draft_is_published_too_with_everything_beneath_it(self):
        self.assertEqual(sorted(self.c.key[b] for b in self.c.beliefs), ['a', 'b'])
        for k in ('a', 'b', 's1', 'r1'):
            self.assertTrue(os.path.exists(os.path.join(self.out, 'p', k + '.html')), f'{k} was not written')
        self.assertEqual(self.broken, [])
        self.assertIn('href="b.html"', self.f['a'], 'the finished belief no longer links the draft it points at')

    def test_the_complete_belief_comes_first_even_when_the_draft_has_more_rows(self):
        i = self.f['best.html'].find('<tbody>')
        order = re.findall(r'<td class="t"><a href="p/([^"]+)\.html">', self.f['best.html'][i:])
        self.assertEqual(order[:2], ['a', 'b'])
        self.assertTrue(self.c.complete(self.c.tabs['a']) and not self.c.complete(self.c.tabs['b']))

    def test_the_draft_is_marked_in_the_lists_and_on_its_own_page_with_what_it_still_needs(self):
        i = self.f['best.html'].find('href="p/b.html"'); row = self.f['best.html'][i:self.f['best.html'].find('</tr>', i)]
        self.assertIn('class="dm"', row, 'the draft carries no mark in the ranking')
        self.assertIn('objective criteria', row)
        i = self.f['best.html'].find('href="p/a.html"'); row = self.f['best.html'][i:self.f['best.html'].find('</tr>', i)]
        self.assertNotIn('class="dm"', row, 'the finished belief is marked as a draft')
        line = lambda k, cls: re.search(rf'<p class="{cls}"[^>]*>.*?</p>', self.f[k], re.S).group(0)
        self.assertIn('<a href="#filed"><span class="dm">draft</span></a>', line('b', 'meta'))
        self.assertIn('Still needs: reasons to disagree, findings of its own, objective criteria', line('b', 'filed'))
        top = self.f['a'][self.f['a'].find('</h1>'):self.f['a'].find('<section')]
        self.assertGreater(len(top), 0); self.assertNotIn('class="dm"', top, 'the finished belief is marked as a draft on its own page')
        self.assertNotIn('Still needs', line('a', 'filed'))

    def test_the_home_page_says_the_finished_ones_come_first_without_counting_them(self):
        lede = self.f['index.html'][self.f['index.html'].find('<p class="lede"'):]; lede = lede[:lede.find('</p>')]
        self.assertIn('worked all the way through come first', lede); self.assertIn('drafts', lede)
        self.assertNotRegex(lede, r'\b(Two|2) beliefs', 'the home page counts its beliefs again')
        self.assertIn('href="about.html"', lede)
        self.assertGreater(self.f['index.html'].find('<p class="lede"'), self.f['index.html'].find('<div class="cards">'),
                           'the explanation is above the cards again')
        with open(os.path.join(self.out, 'about.html')) as fh: about = fh.read()
        self.assertIn('worked all the way through', about); self.assertIn('Nothing is deleted for being unfinished.', about)
        self.assertNotIn('Two beliefs', about, 'the page that says what the site is opens by counting it')
        with open(os.path.join(self.out, 'data', 'drafts.json')) as fh: d = json.load(fh)
        self.assertEqual([x['key'] for x in d['drafts']], ['b'])

    def test_a_build_that_holds_no_belief_down_says_so(self):
        c = self.c
        self.assertEqual([b for b in c.beliefs if c.stats(b)['held']], [],
                         'this corpus marks no premise load-bearing, so nothing can hold a belief down')
        with open(os.path.join(self.out, 'method.html')) as fh: text = readable(fh.read())
        self.assertIn('no belief is held below what its rows argue', text)


class TestANewcomerKnowsWhereToStart(unittest.TestCase):
    """Four outside reviews of the home page made the same three complaints: nothing said where to click first, two
    different numbers were both called a score with no scale given, and shares like 0.073% meant nothing to a
    newcomer. Each fix is pinned here."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        cls.h = cls.parent.html['index.html']
        cls.c = cls.parent.c

    def card(self, name):
        i = self.h.find(f'<span>{name}</span>'); return self.h[i:self.h.find('</section>', i)]

    def test_the_short_cards_come_first_and_clear_the_tests_they_name(self):
        import render_site as RS
        self.assertLess(self.h.find('<span>Short beliefs that test as true</span>'), self.h.find('<span>Search</span>'))
        self.assertLess(self.h.find('<span>Short reasons that test as true and relevant</span>'), self.h.find('<span>Search</span>'))
        bs, rs = RS.short_beliefs(self.c), RS.short_reasons(self.c)
        self.assertTrue(bs and rs, 'a short list is empty on the live tables')
        best = RS.best_beliefs(self.c)[:max(3, len(self.c.beliefs) // 4)]
        for b in bs:
            self.assertIn(b, best); self.assertGreater(RS.MARKET.shown(RS.score_value(self.c, b)), 0)
        for p in rs:
            self.assertEqual(self.c.kind(p), 'claim')
            self.assertTrue(any(sec == 'argument' for _, sec, _ in self.c.uses[p]), 'a claim no page lists as a reason is on the reasons list')
        # the truth test is read from the page's own numbers, never from where a claim sits in the tables: the reasons list once
        # took every claim many pages lean on, and led with one whose Score was below zero
        # each bar is held at the two decimals a page shows, so a reader can check it against the page
        shown = RS.MARKET.shown
        for p in bs + rs:
            self.assertGreater(shown(RS.score_value(self.c, p)), 0, f'{self.c.standalone(p)!r} is said to test as true with nothing net filed for it')
            self.assertGreater(shown(self.c.truth(p)), 0.5, f'{self.c.standalone(p)!r} is said to test as true with nothing cited beneath it')
        bare = cited = 0
        for p in self.c.specs:
            if self.c.kind(p) in ('belief', 'claim') and shown(RS.score_value(self.c, p)) > 0:
                t = float(f2(self.c.truth(p)))
                self.assertEqual(RS.ahead(self.c, p), t > 0.5, f'{self.c.standalone(p)!r} shows a Score above zero and a truth score of {t:.2f}')
                bare += t == 0.5; cited += t > 0.5
        self.assertTrue(bare and cited, 'no claim sits on one side of the bar, so it is untested')
        # the top quarter by Score, and the bar is that Score and not a count: a reason tied with the last one in is in
        ahead = sorted((shown(RS.score_value(self.c, p)) for p in self.c.specs if RS.true_and_relevant(self.c, p)), reverse=True)
        bar = ahead[min(len(ahead), max(3, len(ahead) // 4)) - 1]
        self.assertGreaterEqual(min(shown(RS.score_value(self.c, p)) for p in rs), bar, 'a reason outside the top quarter by Score is on the list')
        self.assertEqual(len(rs), sum(1 for v in ahead if v >= bar), 'a reason whose page shows the Score of the last one in was left off the list')
        for rows in (bs, rs):
            n = [RS.words(self.c, p) for p in rows]
            self.assertEqual(n, sorted(n), 'not shortest first')
        # the card takes the first of each list that clear the home page's bar (engagement.py); the full list has them all
        for rows, title in ((bs, 'Short beliefs that test as true'), (rs, 'Short reasons that test as true and relevant')):
            shown = RS.engaged(self.c, rows) if rows is bs else [p for p in rows if RS.debate_clears(self.c, p)]
            self.assertTrue(shown, f'no page of {title} clears the bar, so its card is untested')
            self.assertIn(f'href="p/{self.c.href(shown[0])}"', self.card(title))
            self.assertIn(f'Score {RS.score_text(self.c, shown[0])}', self.card(title), 'the card does not show the number the page leads with')
            for p in rows:
                if p not in shown: self.assertNotIn(f'href="p/{self.c.href(p)}"', self.card(title), 'a page under the bar is on the home page')
        self.assertIn('href="lists.html#short"', self.h)
        self.assertIn('href="lists.html#shortreasons"', self.h)
        with open(os.path.join(self.parent.dir, 'short.html')) as fh: page = fh.read()
        self.assertIn('id="reasons"', page)
        self.assertIn(f'href="p/{self.c.href(rs[0])}"', page)

    def test_a_short_reason_is_shown_with_the_belief_it_bears_on_and_passes_the_relevance_test(self):
        """The owner, January 2027, of a reason about pardons that stood alone on the home page: "'Strong' means nothing",
        and "You would have to know the context". So no card or list is named strong, a listed reason names the belief it
        is a reason for or against, and the relevance test its title names is checked: a Linkage above 0.50 to a belief
        that lists a cost or a benefit."""
        import render_site as RS, views as VW
        c, shown = self.c, RS.MARKET.shown
        cards = self.h[self.h.find('<div class="cards'):self.h.find('<p class="lede" id="about">')]
        titles = re.findall(r'<h2\b[^>]*>\s*<span>([^<]+)</span>', cards)
        self.assertTrue(titles)
        for t in titles: self.assertNotIn('strong', t.lower(), 'a card is named strong, which says no test its entries pass')
        with open(os.path.join(self.parent.dir, 'short.html')) as fh: page = fh.read()
        self.assertNotIn('strong', readable(page).lower())
        for key in ('short', 'shortreasons'):
            self.assertNotIn('strong', ' '.join(x or '' for x in RS.EXPLAIN_BY[key]).lower())
        rs = RS.short_reasons(c)
        for p in rs:
            parent, label, link = RS.relevant_to(c, p)
            self.assertEqual(c.kind(parent), 'belief')
            self.assertIn(label, ('reason to agree', 'reason to disagree'))
            self.assertGreater(shown(link), 0.5, f'{c.standalone(p)!r} is said to be relevant with a Linkage of {f2(link)}')
            self.assertTrue(VW.cba_rows(c, parent), 'the belief a reason is said to be relevant to lists no cost or benefit')
            self.assertTrue(any(d.get('id') == p for side in ('agree', 'disagree') for d in c.specs[parent]['args'][side]),
                            'the belief named under a reason does not list it')
        # both sides of each half of the test stand in the live tables, or the test could not fail
        true = [p for p in c.specs if RS.is_reason(c, p) and RS.ahead(c, p)]
        self.assertTrue(any(RS.relevant_to(c, p) is None for p in true) and any(RS.relevant_to(c, p) for p in true))
        # a Linkage held at the bar takes the reason off the list, and one just above it keeps it
        victim, real = rs[0], c.link_shown
        for value, stays in ((0.504, False), (0.506, True)):
            c.link_shown = lambda lid, value=value: value
            try: now = RS.relevant_to(c, victim)
            finally: del c.link_shown
            self.assertEqual(now is not None, stays, f'a reason whose Linkage shows {f2(value)} {"fails" if stays else "passes"} the relevance test')
        # the home card and the list both name the belief under each reason they show
        on_card = RS.home_reasons(c, 3)
        # the card reads the engagement bar off the belief named under a reason, and states that rule at the page's foot
        for p in on_card: self.assertTrue(c.engaged.home(RS.relevant_to(c, p)[0]), 'a reason is on the home page under a belief below the engagement bar')
        self.assertTrue(any(not RS.debate_clears(c, p) for p in rs), 'every reason clears the bar, so it is untested')
        self.assertIn('On Short reasons that test as true and relevant, the Engagement score is that of the belief named under each reason.', readable(self.h))
        self.assertTrue(on_card)
        card = self.card('Short reasons that test as true and relevant')
        i = page.find('id="reasons"'); part = page[i:page.find('</section>', i)]
        parent, label, link = RS.relevant_to(c, rs[0])
        self.assertIn(f'A {label} with: <a href="p/{c.href(parent)}">', part, 'the list does not say what its first reason is for or against')
        for p in on_card:
            parent, label, link = RS.relevant_to(c, p)
            line = f'A {label} with: <a href="p/{c.href(parent)}">'
            self.assertIn(line, card, 'a reason on the home page does not say what it is a reason for or against')
            self.assertIn(f'Linkage {f2(link)}', card)

    def test_no_card_on_the_home_page_lists_a_claim_with_more_filed_against_it_than_for_it(self):
        """The owner, December 2026, of a reason with a Score of -0.25 that led a card: "We can't have stupid arguments
        on the front of the page". Which arguments are weak is read from their own pages and never typed in, so the
        rule is the Score: a claim below zero is on no card, whatever the card ranks by. The full lists keep it."""
        import render_site as RS
        cards = self.h[self.h.find('<div class="cards'):self.h.find('<p class="lede" id="about">')]
        by_href = {self.c.href(p): p for p in self.c.specs}
        seen = [by_href[h] for h in re.findall(r'href="p/([^"#]+)"', cards) if h in by_href]
        claims = [p for p in seen if self.c.kind(p) == 'claim']
        self.assertTrue(claims, 'no card lists a claim, so the rule is untested')
        for p in claims:
            self.assertGreaterEqual(RS.MARKET.shown(RS.score_value(self.c, p)), 0, f'{self.c.standalone(p)!r} is on the home page with a Score below zero')
        down = [p for p in self.c.specs if RS.argued_down(self.c, p) and self.c.engaged.home(p)]
        self.assertTrue(down, 'no claim with a Score below zero clears the engagement bar, so nothing was there to leave out')

    def test_the_foot_of_the_home_page_says_what_the_cards_leave_out_and_no_more(self):
        """The line once read "a claim only while its Score is not below zero" above a card that listed a belief with a
        Score of -0.75, and a belief's own page calls it a kind of claim. A belief that is behind is left off only the
        cards that say their beliefs test as true or score highest; the words say which, and every card is held to them."""
        import render_site as RS
        c = self.c
        facts = re.findall(r'<p\b[^>]*class="facts"[^>]*>(.*?)</p>', self.h, re.S)
        self.assertEqual(len(facts), 1, 'what the home page leaves out is no longer one line at its foot')
        line = readable(facts[0])
        self.assertIn('A claim page (such as a reason, a finding or a prediction filed under a belief) is on no card while its Score is below zero.', line)
        self.assertIn('A belief with a Score below zero is left off Short beliefs that test as true and Highest scoring beliefs, and can be on the other cards.', line)
        self.assertNotIn('a claim only while', line)
        with open(os.path.join(self.parent.dir, 'lists.html')) as fh: lists = fh.read()
        i = lists.find('<section id="engagement"'); entry = readable(lists[i:lists.find('</section>', i)])
        self.assertGreater(i, 0)
        self.assertIn('A belief with a Score below zero is left off the two cards that say their beliefs test as true or score highest, Short beliefs that test as true and Highest scoring beliefs.', entry)
        self.assertIn('It can still be listed under Most argued over, Hardest to resolve and the cards that list votes', entry)
        self.assertIn('is not shown there on any card while its Score is below zero', entry)
        # and the cards do as the line says. The first belief each card lists is held to a Score of -0.75 and the home
        # page built again: the two cards the line names drop it, and the others keep it
        by_href = {c.href(p): p for p in c.specs}
        on = lambda h, name: [by_href[x] for x in re.findall(r'href="p/([^"#]+)"', h[h.find(f'<span>{name}</span>'):h.find('</section>', h.find(f'<span>{name}</span>'))]) if x in by_href]
        shown, real = RS.MARKET.shown, RS.score_value
        def held_behind(victim):
            RS.score_value = lambda c, p: -0.75 if p == victim else real(c, p)
            try: return RS.render_index(c, 'Idea Stock Exchange')
            finally: RS.score_value = real
        for name in ('Short beliefs that test as true', 'Highest scoring beliefs'):
            listed = on(self.h, name)
            self.assertTrue(listed, f'{name} lists nothing, so the line is untested for it')
            for b in listed:
                self.assertEqual(c.kind(b), 'belief')
                self.assertGreaterEqual(shown(real(c, b)), 0, f'{name} lists {c.standalone(b)!r}, whose Score is below zero')
            self.assertNotIn(listed[0], on(held_behind(listed[0]), name), f'{name} kept a belief held to a Score of -0.75')
        others = [n for n in ('Most argued over', 'Hardest to resolve') if on(self.h, n)]
        self.assertTrue(others, 'neither card that may list a belief that is behind is on the page')
        for name in others:
            victim = on(self.h, name)[0]
            self.assertEqual(c.kind(victim), 'belief')
            self.assertIn(victim, on(held_behind(victim), name), f'{name} dropped a belief for being behind, which the line at the foot says it does not')
        # the two cards that list votes can list a belief too, and neither heads it Claim: held on a site that always
        # has both cards, in TestVotesAreShownAndNeverCounted, because the live home page has them only once people vote

    def test_the_zero_line_is_held_at_the_two_decimals_a_page_shows(self):
        """A Score of -0.004 and one of +0.004 both show as +0.00. A reader can only check a bar against what the page
        shows, so a claim at -0.004 is not below zero and a belief at +0.004 is not above it. No page sits in either
        band on the live tables, so one is held there."""
        import render_site as RS
        c = self.c
        up = [p for p in c.specs if c.kind(p) == 'claim' and c.engaged.home(p) and not RS.argued_down(c, p)]
        self.assertGreaterEqual(len(up), 4, 'the live tables hold nothing to try the zero line on')
        victim, real = up[0], RS.score_value
        for value, stays in ((-0.004, True), (-0.006, False), (-0.0049, True), (-0.0051, False)):
            RS.score_value = lambda c, p, real=real, value=value: value if p == victim else real(c, p)
            try: rows, down, back = RS.home_rows(c, up[:4], 3), RS.argued_down(c, victim), RS.behind(c, victim)
            finally: RS.score_value = real
            self.assertEqual(victim in rows, stays, f'a claim whose Score is {value}, shown as {RS.sf(value)}, is {"left off" if stays else "on"} a card')
            self.assertEqual((down, back), (not stays, not stays))
        # the Score a short belief that tests as true is held to, with the order of the best-beliefs list held still so that only
        # the bar is tried
        bs = RS.short_beliefs(c)
        self.assertTrue(bs)
        victim, order, real_best = bs[0], RS.best_beliefs(c), RS.best_beliefs
        for value, stays in ((0.004, False), (0.006, True)):
            RS.score_value = lambda c, p, value=value: value if p == victim else real(c, p)
            RS.best_beliefs = lambda c, limit=None: order[:limit] if limit else order
            try: now = RS.short_beliefs(c)
            finally: RS.score_value, RS.best_beliefs = real, real_best
            self.assertEqual(victim in now, stays, f'a belief whose Score is {value}, shown as {RS.sf(value)}, is {"left off" if stays else "on"} Short beliefs that test as true')
        self.assertEqual(RS.short_beliefs(c), bs, 'the corpus every test shares was left changed')

    def test_a_short_list_leaves_out_a_page_whose_truth_score_shows_a_half_or_less(self):
        """The truth test is both numbers a page shows: a Score above zero and a truth score above 0.50, the number a claim
        reads while nothing cited stands beneath it. A test that only read the lists could pass with the truth half of
        the bar taken out, so one listed belief and one listed reason are held at it here."""
        import render_site as RS
        c = self.c
        bs, rs = RS.short_beliefs(c), RS.short_reasons(c)
        self.assertTrue(bs and rs, 'a short list is empty on the live tables')
        held, real = {bs[0], rs[0]}, c.truth
        for value, stays in ((0.494, False), (0.5, False), (0.504, False), (0.506, True)):
            c.truth = lambda pid, value=value: value if pid in held else real(pid)
            try: nb, nr = RS.short_beliefs(c), RS.short_reasons(c)
            finally: del c.truth
            # the pages, not the sizes: the reasons list works out its cut again when one leaves
            self.assertEqual(bs[0] in nb, stays, f'a belief whose truth score shows {f2(value)} is {"left off" if stays else "on"} Short beliefs that test as true')
            self.assertEqual(rs[0] in nr, stays, f'a reason whose truth score shows {f2(value)} is {"left off" if stays else "on"} Short reasons that test as true and relevant')
        self.assertEqual((RS.short_beliefs(c), RS.short_reasons(c)), (bs, rs), 'the corpus every test shares was left changed')

    def test_the_relied_on_entry_says_what_the_home_card_leaves_out(self):
        """The entry a reader opens from the Most relied on card said a claim "does not drop off the list the moment it
        is argued false", on the one surface where a claim with a Score below zero is left off. The full list keeps it;
        the card does not, and the entry says which is which."""
        with open(os.path.join(self.parent.dir, 'lists.html')) as fh: lists = fh.read()
        i = lists.find('<section id="relied"'); entry = readable(lists[i:lists.find('</section>', i)])
        self.assertGreater(i, 0)
        self.assertIn('so the full list keeps a claim that is argued false', entry)
        self.assertIn('The home page card of this name is narrower', entry)
        self.assertIn('the bar described under Engagement on this page', entry)
        # Score below zero, and not argued false: a page can show a Score above zero and a truth score under 0.50
        self.assertIn('it leaves out a claim page whose Score is below zero', entry)
        self.assertNotIn('does not drop off the list', entry)
        self.assertIn('<section id="engagement"', lists, 'the entry it names is gone')
        self.assertIn('href="lists.html#relied"', self.card('Most relied on'), 'the card no longer opens this entry')

    def test_the_wiki_says_of_the_home_page_what_the_home_page_does(self):
        """The wiki's account of the lists said a claim never leaves Most relied on, that no claim below zero is on
        any card, and that the works card takes the first yardstick that tells works apart. Each was true of the full
        list or of an earlier rule and not of the home page."""
        wiki = os.path.join(HERE, '..', '..', 'docs', 'wiki')
        if not os.path.isdir(wiki): self.skipTest('this checkout holds no wiki')
        with open(os.path.join(wiki, 'Every-Ranked-List.md'), encoding='utf-8') as fh: every = fh.read()
        with open(os.path.join(wiki, 'A-Tour-of-the-Site.md'), encoding='utf-8') as fh: tour = fh.read()
        self.assertNotIn('does not vanish from the list the moment it is argued false', every)
        self.assertIn('leaves out a claim page whose Score is below zero', every)
        self.assertNotIn('no card lists a claim whose Score is below zero', every, 'the wiki says of every claim what holds of a claim page')
        self.assertIn('A belief whose Score is below zero is left off the two cards that say their beliefs test as true or score highest', every)
        for text in (every, tour):
            self.assertNotRegex(text, r'first yardstick that tells (the cited works|them) apart', 'the wiki says the works card ranks by Most accurate')
            self.assertIn('never Most accurate' if text is tour else 'It never ranks by Most accurate', text)

    # the cards that list pages by an order and a bar. The others draw something else (a search box, links to lists,
    # topics, groups, conflicts, who has a stake) or, for the works card, link a belief under each work it lists.
    NOT_RANKED_PAGES = ('Search', 'Lists of every belief', 'Topics', 'Groups', 'Conflicts', 'Who has a stake', 'Best books, studies and reports')

    def cards_of(self, h):
        """{title: its html} for every card of a home page."""
        out = {}
        for m in re.finditer(r'<section\b[^>]*class="card"[^>]*>.*?</section>', h, re.S):
            t = re.search(r'<h2\b[^>]*>.*?<span\b[^>]*>(.*?)</span>', m.group(0), re.S)
            if t: out[t.group(1)] = m.group(0)
        return out

    def test_every_card_that_ranks_pages_leaves_out_what_the_rule_holds_to_be_losing(self):
        """Every card, and not only the one a test happens to build again. With Most relied on and What to argue next
        taking their pages past the rule, every test passed, because the first pages of those two orders are interest
        pages today. So every page every such card lists is held to be losing at once, whatever its kind, and none may
        be left on any of them. A card written tomorrow that skips the rule fails here the day it lists a page."""
        import render_site as RS
        c = self.c
        by_href = {c.href(p): p for p in c.specs}
        # the page a line of a card lists is the first link of its cell; the belief named under a reason is what the
        # reason is for or against, and is not listed by the card
        pages = lambda card: {by_href[x] for x in re.findall(r'<td class="t"><a href="p/([^"#]+)"', card) if x in by_href}
        before = {t: pages(card) for t, card in self.cards_of(self.h).items() if t not in self.NOT_RANKED_PAGES}
        before = {t: ps for t, ps in before.items() if ps}
        for name in ('Short reasons that test as true and relevant', 'Highest scoring beliefs', 'Most argued over', 'Hardest to resolve', 'Most relied on', 'What to argue next'):
            self.assertIn(name, before, f'{name} is not on the home page or lists nothing, so it is untested')
        held = set().union(*before.values())
        real = RS.argued_down
        RS.argued_down = lambda c, p: p in held or real(c, p)
        try: h = RS.render_index(c, 'Idea Stock Exchange')
        finally: RS.argued_down = real
        after = self.cards_of(h)
        for t, card in after.items():
            if t in self.NOT_RANKED_PAGES: continue
            kept = sorted(c.standalone(p) for p in pages(card) & held)
            self.assertEqual(kept, [], f'{t} lists pages the rule holds to be losing')
        # the rule took them, and not an empty page: the cards with more pages over the bar list the next ones
        self.assertTrue(any(pages(after[t]) for t in before if t in after), 'no card lists anything once its first pages are held to be losing')
        for t in self.NOT_RANKED_PAGES:
            if t in self.cards_of(self.h): self.assertIn(t, after, f'{t} left the page with the pages of other cards')

    def test_the_works_card_ranks_by_a_yardstick_of_the_work_and_lists_none_argued_down_on_its_own_page(self):
        """The card's title says best. It once ranked by Most accurate, which reads the beliefs a work is filed under
        and turns the number around for a work filed against one, and it listed a study at -0.35 that nothing on its
        own page had been argued against. The side a work is filed on is no fault of the work, so the card ranks by a
        yardstick of the work itself and leaves out only a work that yardstick shows argued down on its own page."""
        import render_site as RS
        c = self.c
        name = 'Best books, studies and reports'
        card = lambda h: self.cards_of(h).get(name, '')
        by_href = {c.href(p): p for p in c.specs}
        listed = lambda h: [by_href[x] for x in re.findall(r'<td\b[^>]*class="t"[^>]*>\s*<a\b[^>]*href="p/([^"#]+)"', card(h)) if x in by_href]
        works = [p for p in RS.engaged(c, [p for p in c.specs if c.kind(p) == 'media']) if RS.stands_as_best(c, p)]
        on = listed(self.h)
        self.assertTrue(on, 'the works card lists nothing, so it is untested')
        for p in on: self.assertEqual(c.kind(p), 'media')
        key = RS.home_measure(c, works)
        self.assertEqual(key, RS.home_works(c, 3)[0], 'the card takes its yardstick from works it cannot list')
        self.assertNotIn('accurate', RS.OF_THE_WORK)
        self.assertIn(key, RS.OF_THE_WORK + (None,))
        self.assertNotIn('lists.html#works-accurate', card(self.h), 'the card that says best shows the yardstick that reads which side a work is filed on')
        # the entry the card's heading links says how the card ranks and what it leaves out
        how = RS.EXPLAIN_BY['works'][2]
        self.assertIn('It never ranks by Most accurate', how)
        self.assertIn('The card leaves out a work that the arguments on its own page have moved below 0.50', how)
        self.assertIn('the full list keeps every work', how)
        # a card ranked by a yardstick links what it means, and one listed by title, or whose works all tie, names none
        linked = lambda h, k: f'href="lists.html#works-{k}"' in card(h)
        self.assertEqual(linked(self.h, key), bool(key) and not RS.share_first(c, on, key))
        starts = RS.work_value
        for k in RS.WORK_START:
            RS.work_value = lambda c, mp, kk, k=k: RS.WORK_START[kk] + 0.3 * (mp == on[-1] and kk == k) if kk in RS.WORK_START else starts(c, mp, kk)
            try: h = RS.render_index(c, 'Idea Stock Exchange')
            finally: RS.work_value = starts
            self.assertEqual((listed(h)[0], linked(h, k)), (on[-1], True), f'a work above the rest under {k} is not first, or the card does not say what {k} means')
        for p in on: self.assertTrue(RS.stands_as_best(c, p), f'{c.standalone(p)!r} is under a title that says best and its own page argues it down')
        # which side of a belief a work is filed on, and how that belief reads, moves nothing on the card
        real_acc = RS.work_accuracy
        RS.work_accuracy = lambda c, mp: -0.9 if mp == on[0] else 0.9
        try: h = RS.render_index(c, 'Idea Stock Exchange'); still = RS.home_measure(c, works)
        finally: RS.work_accuracy = real_acc
        self.assertEqual(still, key, 'the card took Most accurate for its yardstick once it told works apart')
        self.assertEqual(listed(h), on, 'a work left the card, or moved on it, for the side of a belief it is filed on')
        # the bar is every yardstick argued on the work's own page: below where every work starts under any of them, at
        # the two decimals a page shows, and never for how few beliefs cite it
        real_val = RS.work_value
        for k in RS.OF_THE_WORK:
            for value, stays in ((0.494, k not in RS.WORK_START), (0.496, True), (0.2, k not in RS.WORK_START)):
                RS.work_value = lambda c, mp, kk, k=k, value=value: value if (mp == on[0] and kk == k) else real_val(c, mp, kk)
                try: got = RS.stands_as_best(c, on[0])
                finally: RS.work_value = real_val
                self.assertEqual(got, stays, f'{k}: a work that reads {value} {"may not" if stays else "may"} stand on the card')
        self.assertEqual(set(RS.WORK_START), {'important', 'made'}, 'a yardstick argued on a work\'s own page has no bar, or one that is not has')
        # and on the page as built, whatever the card ranks by, a count and a list by title included: the line under
        # its title says a work counts as best until an argument on its own page shows otherwise. The first work
        # listed is held to be argued down
        real_measure = RS.home_measure
        for k, by in [(k, by) for k in RS.WORK_START for by in RS.OF_THE_WORK + (None,)]:
            RS.home_measure = lambda c, works, by=by: by
            try:
                first = listed(RS.render_index(c, 'Idea Stock Exchange'))
                self.assertTrue(first, f'no work is listed under {by}')
                victim = first[0]
                RS.work_value = lambda c, mp, kk, k=k, victim=victim: 0.494 if (mp == victim and kk == k) else real_val(c, mp, kk)
                h = RS.render_index(c, 'Idea Stock Exchange')
                # and with every other work held lower still, so that the order alone would put it first: a card that
                # only took the first works of its order would drop the work above once more works were listed than it shows
                RS.work_value = lambda c, mp, kk, k=k, victim=victim: (0.494 if mp == victim else 0.3) if kk == k else real_val(c, mp, kk)
                lone = listed(RS.render_index(c, 'Idea Stock Exchange'))
            finally:
                RS.home_measure = real_measure
                RS.work_value = real_val
            self.assertNotIn(victim, listed(h), f'ranked by {by}, the card that says best kept a work its own page argues down under {k}')
            for w in first[1:]: self.assertIn(w, listed(h), f'ranked by {by}, a work that stands left the card with the one that does not')
            self.assertEqual(lone, [], f'ranked by {by}, the card that says best lists works their own pages argue down under {k}')
            self.assertIn(c.href(victim), {c.href(w) for _, _, ps in RS.works_by_kind(c) for w in ps}, 'the full list lost the work')

    def test_the_works_card_does_not_rank_by_a_yardstick_that_only_argues_works_down(self):
        """Under Best made 356 of 361 works read 0.50 and five had been argued down to 0.49, so the yardstick told works
        apart and the card listed three works tied first at 0.50. A yardstick argued on a work's own page ranks the
        card only once some work stands above where every work starts, at the two decimals a page shows."""
        import render_site as RS
        c = self.c
        every = [p for p in c.specs if c.kind(p) == 'media']
        works = RS.engaged(c, every)
        self.assertGreater(len(works), 1, 'fewer than two works clear the engagement bar, so the card is untested')
        low, high = works[0], works[1]
        real_val = RS.work_value
        def chosen(held):
            RS.work_value = lambda c, mp, kk: held.get((mp, kk), RS.WORK_START[kk]) if kk in RS.WORK_START else real_val(c, mp, kk)
            try: return RS.home_measure(c, works)
            finally: RS.work_value = real_val
        counted = len({real_val(c, m, 'cited') for m in works}) > 1
        for k in RS.WORK_START:
            start = RS.WORK_START[k]
            for held, why in (({(low, k): 0.3}, 'one work argued down and none argued up'),
                              ({(low, k): 0.3, (high, k): start + 0.004}, 'a work above the start by less than a page shows')):
                got = chosen(held)
                self.assertNotEqual(got, k, f'{k} ranks the card with {why}')
                self.assertEqual(got, 'cited' if counted else None, f'with {why} under {k}, the card took {got}')
            self.assertEqual(chosen({(high, k): start + 0.1}), k, f'{k} does not rank the card though a work stands above the rest under it')
        # the yardstick is chosen over the works the card can list. Over every work cited, Most cited here told works
        # apart (one work is cited by three beliefs) and the card numbered three works that each showed one belief.
        outside = next((m for m in every if m not in works), None)
        if outside is not None:
            RS.work_value = lambda c, mp, kk: (0.9 if mp == outside else RS.WORK_START[kk]) if kk in RS.WORK_START else (7 if mp == outside else 1)
            try: got = RS.home_works(c, 3)[0]
            finally: RS.work_value = real_val
            self.assertIsNone(got, f'a work the card cannot list chose the card\'s yardstick: {got}')
        # and the page as built: numbered only under a yardstick that separates the works listed, else by title with no number
        name = 'Best books, studies and reports'
        card_of = lambda h: self.cards_of(h).get(name, '')
        def fault(card, key, shown):
            """What is wrong with the works card, read as one drawn under this yardstick for these works; None if nothing."""
            heads = [re.sub(r'<[^>]+>', '', x).strip() for x in re.findall(r'<th\b[^>]*>(.*?)</th>', card, flags=re.S)]
            if key is None or RS.share_first(c, shown, key):
                titles = [re.sub(r'<[^>]+>', '', x).strip() for x in re.findall(r'<td\b[^>]*class="t"[^>]*>\s*(<a\b[^>]*>.*?</a>)', card, flags=re.S)]
                if heads != ['Work']: return 'it numbers works that nothing separates'
                if 'listed by title' not in card: return 'it does not say that its works are listed by title'
                if len(titles) != len(shown): return 'it does not name each work it lists'
                if titles != sorted(titles, key=str.lower): return 'it says its works are listed by title and they are not'
                return None
            if len(heads) < 2: return f'it does not number works that {key} separates'
            top = max(RS.work_value(c, m, key) for m in works)
            if all(RS.work_value(c, m, key) == top for m in works): return f'under {key} every work it can list shares first place'
            return None
        key, shown, _ = RS.home_works(c, 3)
        self.assertTrue(shown, 'the works card lists nothing, so it is untested')
        self.assertIsNone(fault(card_of(self.h), key, shown))
        # the page as built shows one of the two cards the rule allows, whichever the works call for today. So both are
        # drawn here, and each has to be at fault when it is read as the other
        held = {'by title': {}, 'numbered': {(high, 'important'): 0.6}}
        def under(case, read):
            RS.work_value = lambda c, mp, kk: held[case].get((mp, kk), RS.WORK_START.get(kk, 1))
            try: return read()
            finally: RS.work_value = real_val
        drawn = {case: under(case, lambda: card_of(RS.render_index(c, 'Idea Stock Exchange'))) for case in held}
        for a in held:
            for b in held:
                got = under(b, lambda: fault(drawn[a], *RS.home_works(c, 3)[:2]))
                self.assertEqual(got is None, a == b, f'the card drawn {a}, read as one {b}: {got}')

    def test_the_works_card_does_not_number_works_that_tie_above_a_work_it_does_not_show(self):
        """The yardstick is chosen over every work the card can list, so a fourth work below three that tie chose one,
        and the card numbered the three 1, 1, 1 under a line that said one of them stood above the rest. Works that
        share first place are listed by title, with no number and a line that says they share it."""
        import render_site as RS
        c = self.c
        four = sorted((p for p in c.specs if c.kind(p) == 'media'), key=lambda m: (c.standalone(m).lower(), m))[:4]
        self.assertEqual(len(four), 4, 'fewer than four works are cited, so the tie is untested')
        name = 'Best books, studies and reports'
        by_href = {c.href(p): p for p in c.specs}
        real_val, real_home, real_engaged = RS.work_value, c.engaged.home, RS.engaged
        def card(key, held):
            RS.work_value = lambda c, mp, k: (held[four.index(mp)] if k == key and mp in four else RS.WORK_START.get(k, 1))
            c.engaged.home = lambda p: p in four if c.kind(p) == 'media' else real_home(p)
            try: h = self.cards_of(RS.render_index(c, 'Idea Stock Exchange')).get(name, '')
            finally: RS.work_value = real_val; del c.engaged.home
            heads = [re.sub(r'<[^>]+>', '', x).strip() for x in re.findall(r'<th\b[^>]*>(.*?)</th>', h, flags=re.S)]
            return h, heads, [by_href[x] for x in re.findall(r'<td\b[^>]*class="t"[^>]*>\s*<a\b[^>]*href="p/([^"#]+)"', h) if x in by_href]
        # the odd one out stands first by title, so a card that ranked wrongly could not list the right three by luck
        for key, held, wname in (('cited', (1, 2, 2, 2), 'most cited here'), ('important', (0.5, 0.6, 0.6, 0.6), 'most influential'),
                                 ('important', (0.5, 0.6101, 0.6102, 0.6103), 'most influential')):
            h, heads, on = card(key, held)
            self.assertEqual(heads, ['Work'], f'{key} at {held}: the card numbers works that share first place')
            self.assertEqual(on, four[1:], f'{key} at {held}: the card does not list the works that share first place by title')
            self.assertIn(f'these works share first place under {wname}', h)
            self.assertNotIn('tells these works apart', h)
        # and one work above the others is still numbered
        for key, held in (('cited', (1, 2, 3, 2)), ('important', (0.5, 0.6, 0.7, 0.6))):
            h, heads, on = card(key, held)
            self.assertGreater(len(heads), 1, f'{key} at {held}: the card does not number works the yardstick separates')
            self.assertEqual(on[0], four[2])
            self.assertNotIn('share first place', h)
        # the yardstick is chosen over the works the card lists: a work argued up for influence and down for quality is
        # left off, so it may not choose a yardstick under which the works left all read the same
        def held_off(c, mp, k): return {'important': 0.7, 'made': 0.4}.get(k, 1) if mp == four[0] else RS.WORK_START.get(k, 1)
        RS.work_value = held_off; c.engaged.home = lambda p: p in four if c.kind(p) == 'media' else real_home(p)
        try: got, shown, _ = RS.home_works(c, 3)
        finally: RS.work_value = real_val; del c.engaged.home
        self.assertIsNone(got, f'a work the card leaves out chose its yardstick: {got}')
        self.assertEqual(shown, four[1:])

    def test_a_card_leaves_out_a_losing_claim_wherever_the_claim_stands_in_the_cards_order(self):
        """The filter itself, and not the luck of an order. On the day the rule went in, the first three pages of every
        card happened to be ahead, so the home page was the same with the filter taken out and no test could tell."""
        import render_site as RS
        c = self.c
        down = [p for p in c.specs if RS.argued_down(c, p) and c.engaged.home(p)]
        up = [p for p in c.specs if c.kind(p) == 'claim' and c.engaged.home(p) and not RS.argued_down(c, p)]
        self.assertTrue(down and len(up) >= 3, 'the live tables hold nothing to try the filter on')
        self.assertEqual(RS.home_rows(c, down[:5] + up[:5], 3), up[:3], 'a claim with a Score below zero was taken for a card')
        # and on the page as built: hold the first reason of a card to be losing, and the card must drop it
        name = '<span>Short reasons that test as true and relevant</span>'
        card = lambda h: h[h.find(name):h.find('</section>', h.find(name))]
        victim = RS.home_reasons(c, 1)[0]
        self.assertIn(f'href="p/{c.href(victim)}"', card(self.h))
        real = RS.argued_down
        RS.argued_down = lambda c, p: p == victim or real(c, p)
        try: h = RS.render_index(c, 'Idea Stock Exchange')
        finally: RS.argued_down = real
        self.assertIn(name, h)
        self.assertNotIn(f'href="p/{c.href(victim)}"', card(h), 'a card listed a page the rule holds to be losing its own argument')

    def test_the_highest_scoring_beliefs_card_lists_no_belief_that_is_behind_on_its_own_page(self):
        """The card says highest, and it is filled from the beliefs over the engagement bar, so where few of them are
        ahead its order alone would let a belief with a Score below zero in."""
        import render_site as RS
        c = self.c
        card = lambda h: h[h.find('<span>Highest scoring beliefs</span>'):h.find('</section>', h.find('<span>Highest scoring beliefs</span>'))]
        by_href = {c.href(p): p for p in c.specs}
        listed = [by_href[h] for h in re.findall(r'href="p/([^"#]+)"', card(self.h)) if h in by_href]
        self.assertTrue(listed, 'the card lists nothing, so the rule is untested')
        for b in listed:
            self.assertGreaterEqual(RS.MARKET.shown(RS.score_value(c, b)), 0, f'{c.standalone(b)!r} is under Highest scoring beliefs with a Score below zero')
        real = RS.behind
        RS.behind = lambda c, p: p == listed[0] or real(c, p)
        try: h = RS.render_index(c, 'Idea Stock Exchange')
        finally: RS.behind = real
        self.assertNotIn(f'href="p/{c.href(listed[0])}"', card(h), 'the card kept a belief its own page shows to be behind')
        # a list that does not call its beliefs the highest keeps a belief that is behind: that is what contested means
        ok = [b for b in RS.best_beliefs(c) if c.engaged.home(b)]
        self.assertTrue(ok)
        RS.behind = lambda c, p: p == ok[0] or real(c, p)
        try: self.assertEqual(RS.home_rows(c, ok, 1), ok[:1])
        finally: RS.behind = real

    def test_scores_that_moved_most_are_read_from_the_record_and_the_card_takes_the_first_of_them(self):
        """Every belief whose Score reads differently at the end of the last day recorded than 30 days before it, the
        furthest first. Worked out here from the file a game reads (api/v1/history.json) and from nothing the list used."""
        import datetime
        from test_paging import follow
        with open(os.path.join(self.parent.dir, 'api', 'v1', 'history.json'), encoding='utf-8') as fh: g = json.load(fh)
        end = g['last_day']; start = str(datetime.date.fromisoformat(end) - datetime.timedelta(days=30))
        want = {}
        for b in g['beliefs']:
            held = [s for s in b['scores'] if s['day'] <= start][-1:]
            first = held or b['scores'][:1]
            if first and round(b['scores'][-1]['score'] - first[0]['score'], 2):
                want[b['key']] = (first[0]['score'] if held else None, b['scores'][-1]['score'], round(b['scores'][-1]['score'] - first[0]['score'], 2), first[0])
        files = follow(self.parent.dir, 'moved.html')
        for name, h in files:
            self.assertEqual(re.findall(r'<th\b[^>]*>([^<]*)</th>', h), ['#', 'Belief', f'Score, {start}', f'Score, {end}', 'Change'], name)
        rows = re.findall(r'<tr><td class="rk">(\d+)</td><td class="t"><a href="p/([^"]+)\.html">(.*?)</td><td>([^<]*)</td><td>([^<]*)</td>'
                          r'<td class="sc"><a href="p/([^"]+)\.html#history">([^<]*)</a></td></tr>', ''.join(h for _, h in files))
        self.assertEqual([int(r[0]) for r in rows], list(range(1, len(rows) + 1)))
        self.assertEqual({k for _, k, *_ in rows}, set(want), 'the list and the record disagree about which Scores moved')
        self.assertGreater(len(rows), 20, 'too few Scores moved for this to have checked anything')
        signed = lambda v: '' if v is None else f'{v + 0.0:+.2f}'
        for _, key, said, then, now, opens, change in rows:
            was, is_, moved, first = want[key]
            self.assertEqual((then, now, change, opens), (signed(was), signed(is_), signed(moved), key))
            new = f'First recorded {first["day"]}, at {signed(first["score"])}'
            self.assertEqual(new in said, was is None, key)
        far = [abs(want[k][2]) for _, k, *_ in rows]
        self.assertEqual(far, sorted(far, reverse=True), 'a Score that moved further stands lower')
        card = self.card('Scores that moved most')
        on_card = re.findall(r'<td class="t"><a href="p/([^"]+)\.html">.*?<div class="src">([^<]*)</div></td><td class="sc"><a href="p/[^"]+#history">([^<]*)</a>', card)
        tabs = self.c.tabs
        self.assertEqual([k for k, *_ in on_card], [k for _, k, *_ in rows if self.c.engaged.home(tabs[k])][:3])
        self.assertTrue(on_card, 'no belief whose Score moved clears the bar for the home page, so the card is untested')
        for k, said, change in on_card:
            was, is_, moved, first = want[k]
            self.assertEqual((said, change), (f'Score from {signed(first["score"])} to {signed(is_)}', signed(moved)))

    def test_the_best_beliefs_card_says_what_each_number_is(self):
        card = self.card('Highest scoring beliefs')
        self.assertIn('The Score is everything filed for the belief less everything filed against it', readable(card))
        self.assertIn('0 to 1, where 0.50 means', card)

    def test_shares_on_the_home_page_are_multiples_of_the_average_page(self):
        import render_site as RS
        card = self.card('Most relied on')
        cells = re.findall(r'<td class="sc">([0-9.]+)&times;</td>', card)
        self.assertTrue(cells, 'the relied-on card prints no multiples')
        self.assertNotRegex(card, r'<td class="sc">[0-9.]+%</td>', 'a share is still printed as a percent on the card')
        first = RS.home_rows(self.c, [r['page'] for r in self.c.rank.top(len(self.c.specs)) if self.c.kind(r['page']) != 'belief'], 1)[0]
        self.assertEqual(RS.times_avg(self.c, self.c.rank.of(first)), cells[0] + '&times;')
        self.assertAlmostEqual(sum(self.c.rank.of(p) for p in self.c.specs), 1.0, places=6, msg='the shares do not add to 1, so 1x is not the average page')

    def test_the_search_box_says_where_to_go_without_scripts_and_puts_beliefs_first(self):
        card = self.card('Search')
        self.assertRegex(card, r'<noscript>.*href="all.html".*</noscript>')
        self.assertIn("(a.kind!=='belief')-(b.kind!=='belief')", card)
        import json as _json
        with open(os.path.join(self.parent.dir, 'data', 'pages_index.json')) as fh: idx = _json.load(fh)
        drafts = {r['key'] for r in idx['pages'] if r.get('draft')}
        self.assertEqual(drafts, {self.c.key[b] for b in self.c.beliefs if not self.c.complete(b)})


class TestTheRankedListsStayReadable(unittest.TestCase):
    """A ranked list is for the top of the ranking. Past a hundred rows the differences are too small to rank, and
    the page says where the rest are rather than shipping every claim to every phone."""

    def test_the_relied_on_page_shows_at_most_a_hundred_and_says_where_the_rest_are(self):
        import render_site as RS
        parent = TestTheRenderedSite
        if not hasattr(parent, 'html'): parent.setUpClass()
        with open(os.path.join(parent.dir, 'relied.html')) as fh: h = fh.read()
        body = h[h.find('<tbody>'):h.find('</tbody>')]
        self.assertLessEqual(body.count('<tr'), RS.RELIED_SHOWN)
        total = len([r for r in parent.c.rank.top(len(parent.c.specs)) if parent.c.kind(r['page']) != 'belief'])
        if total > RS.RELIED_SHOWN: self.assertIn('href="all.html"', h, 'the page drops rows without saying where they are')


class TestTheScoresListComesAHundredAtATime(unittest.TestCase):
    """The Scores list was one table of every page on the site: 6 MB and 115,000 elements at 7,144 pages, which a
    mid-range phone took twelve seconds to lay out (the owner, December 2026: "the page has so much stuff it would
    take too long to load", and "bring in the top pages and have you push next"). It is a hundred pages to a file
    now, each kind of page in a list of its own with the highest Score first, and the search box reads an index,
    so it still reaches every page."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        import render_site as RS
        cls.RS, cls.c, cls.dir = RS, cls.parent.c, cls.parent.dir
        cls.files = scores_list(cls.dir)
        cls.rows = {name: scores_rows(h) for name, h in cls.files}

    def test_no_file_of_the_list_holds_more_than_a_hundred_pages_or_more_than_one_kind(self):
        self.assertGreater(len(self.files), 1, 'the list is one file, so nothing here is tested')
        for name, _ in self.files:
            rows = self.rows[name]
            self.assertTrue(rows, f'{name} lists nothing')
            self.assertLessEqual(len(rows), self.RS.LIST_PER, f'{name} has grown past what a phone lays out at once')
            self.assertEqual(len({r[0] for r in rows}), 1, f'{name} mixes kinds of page')

    def test_next_reaches_every_file_and_previous_leads_back(self):
        names = [n for n, _ in self.files]
        written = sorted(f for f in os.listdir(self.dir) if re.fullmatch(r'all(-[a-z]+)?(-\d+)?\.html', f))
        self.assertEqual(sorted(names), written, 'a file of the Scores list is written that Next never reaches')
        back = [re.search(r'<a rel="prev" href="([^"]+)"', h) for _, h in self.files]
        self.assertIsNone(back[0], 'the first file of the list leads back to something')
        self.assertEqual([m.group(1) for m in back[1:]], names[:-1], 'Previous does not lead back the way Next came')
        for name, h in self.files:
            navs = re.findall(r'<nav class="pager"[^>]*>.*?</nav>', h, re.S)
            self.assertEqual(len(navs), 2, f'{name}: the ways on are not both above the table and under it')
            self.assertLess(h.find('</nav>'), h.find('<table'), f'{name}: no way on above the table')
            self.assertGreater(h.rfind('<nav class="pager"'), h.rfind('</table>'), f'{name}: no way on under the table, where a reader finishes')

    def test_every_file_says_which_pages_it_holds_and_links_each_kind_of_list(self):
        kinds = {}
        for name, _ in self.files: kinds.setdefault(self.rows[name][0][0], []).append(name)
        total = {k: sum(len(self.rows[n]) for n in ns) for k, ns in kinds.items()}
        self.assertEqual(sum(total.values()), len(self.c.specs))
        for kind, ns in kinds.items():
            at = 0
            for name in ns:
                h = dict(self.files)[name]
                said = re.search(r'<span class="at"><b>[^<]*? ([\d,]+) to ([\d,]+)</b> of ([\d,]+)', h)
                self.assertIsNotNone(said, f'{name} does not say which pages of the list it holds')
                first, last, of = (int(x.replace(',', '')) for x in said.groups())
                self.assertEqual((first, last, of), (at + 1, at + len(self.rows[name]), total[kind]), name)
                at = last
        for name, h in self.files:
            # two lines of links sit under the heading: the views, and the kinds of page, each with how many it holds
            line = next((l for l in re.findall(r'<p class="views">(.*?)</p>', h, re.S) if re.search(r'&nbsp;[\d,]+</', l)), None)
            self.assertIsNotNone(line, f'{name} does not offer the other kinds of page')
            linked = re.findall(r'<a href="([^"]+)">', line)
            mine = self.rows[name][0][0]
            self.assertEqual(sorted(linked), sorted(ns[0] for k, ns in kinds.items() if k != mine),
                             f'{name}: the line of kinds does not lead to where each other kind opens')
            self.assertEqual(len(re.findall(r'<strong>', line)), 1, f'{name} does not name the kind a reader is on')
            rest = re.sub(r'<a\b[^>]*>.*?</a>|<strong>.*?</strong>', '', line, flags=re.S)
            self.assertEqual(rest.replace('·', '').strip(), '', f'{name} puts something besides links in its line of kinds')

    def test_each_list_runs_from_the_highest_score_down_with_complete_beliefs_first(self):
        def shown(s): return float(s.rstrip('%')) if s else 0.0
        by, moved = {}, 0
        for name, _ in self.files:
            for kind, _, _, draft, score in self.rows[name]: by.setdefault(kind, []).append((draft, shown(score)))
        for kind, rows in by.items():
            drafts = [d for d, _ in rows]
            self.assertEqual(drafts, sorted(drafts), f'{kind}: a draft is listed before a complete belief')
            for part in (False, True):
                scores = [s for d, s in rows if d is part]
                self.assertEqual(scores, sorted(scores, reverse=True), f'{kind}: a lower Score is listed above a higher one')
                moved += len(set(scores)) > 1
        self.assertGreater(moved, 0, 'every Score on the list is the same, so the order was not tested')

    def test_the_search_reads_an_index_that_says_where_every_page_sits(self):
        """The box cannot search a list that is not on the screen, so it reads this file and fetches the files of the
        list its matches sit on. Each entry has to name the file and, by its place among that file's entries, the
        position its page really has there, or the box shows the wrong page under a reader's words."""
        with open(os.path.join(self.dir, 'data', 'scores_index.json'), encoding='utf-8') as fh: idx = json.load(fh)
        self.assertEqual(idx['per'], self.RS.LIST_PER)
        self.assertEqual([f for f, _ in idx['files']], [n for n, _ in self.files], 'the index names the files in another order than Next visits them')
        self.assertEqual(len(idx['pages']), len(self.c.specs), 'the index leaves a page out, so the box cannot find it')
        at = {}
        for f, words, key, *draft in idx['pages']:
            name, kind = idx['files'][f]
            self.assertIn(key, self.c.key.values(), f'{key} is not a page')
            self.assertEqual(bool(draft), key in {self.c.key[b] for b in self.c.beliefs if not self.c.complete(b)}, f'{key}: the index is wrong about it being a draft')
            i = at.get(f, 0); at[f] = i + 1
            row = self.rows[name][i]
            self.assertEqual(re.sub(r'\s+', ' ', row[2]).strip(), re.sub(r'\s+', ' ', words).strip(), f'{name}, place {i + 1}: the index and the list disagree')
            self.assertEqual(row[0], kind, f'{name}: the index gives its pages another kind than the list does')
        self.assertEqual({k for k, _ in idx['kinds']}, {k for _, k in idx['files']})
        for name, h in self.files:
            self.assertIn("fetch('data/scores_index.json')", h, f'{name}: the box does not read the index, so it can only search what is on the screen')
            self.assertIn(f'data-file="{name}"', h, f'{name}: the table does not say which file of the list it is')




class TestNoPageGrowsWithTheSite(unittest.TestCase):
    """The owner (December 2026) on the Scores list, then one table of every page: "Isn't the page too big. Too many
    arguments? Wouldn't you just bring in the top pages and have you push next", and then "fix all these types of
    problems". Every list that names every belief, claim, interest, work or prediction is now cut into files of
    LIST_PER (render_site.chain) and each has a test of its own. This one is the backstop over the whole built site:
    any page that is not a claim's own page, holding more than a file of a list may, or weighing more than a phone
    should parse at once, is a list that grows with the site and was never cut. The reference pages are written from
    the rules and not from what is filed (every kind of post, every kind of claim, the method, every algorithm), so their length moves
    only when the code does."""

    REFERENCE = ('vocab.html', 'types.html', 'method.html', 'algorithms.html')
    MOST_KB = 250

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        import render_site as RS
        cls.per, cls.dir = RS.LIST_PER, cls.parent.dir
        cls.files = []
        for sub in ('', 't', 'u', 'g'):
            folder = os.path.join(cls.dir, sub)
            for f in sorted(os.listdir(folder)):
                if f.endswith('.html') and (sub or f not in cls.REFERENCE):
                    cls.files.append((os.path.join(sub, f) if sub else f, os.path.join(folder, f)))

    def test_no_page_holds_more_than_a_file_of_a_list(self):
        over, most = [], 0
        for name, path in self.files:
            with open(path, encoding='utf-8') as fh: h = fh.read()
            n = sum(body.count('<tr') for body in re.findall(r'<tbody>(.*?)</tbody>', h, re.S))
            most = max(most, n)
            # half a file again for a page's fixed tables beside its list (the categories on the costs view, the accounts on betting)
            if n > self.per * 3 // 2: over.append(f'{name}: {n}')
        self.assertGreaterEqual(most, self.per // 2, 'no page holds even half a file of a list, so nothing here is tested')
        self.assertEqual(over, [], 'pages that list more than a file of a list may, so they grow with the site:\n  ' + '\n  '.join(over))

    def test_no_page_weighs_more_than_a_phone_should_parse_at_once(self):
        heavy = [f'{name}: {os.path.getsize(path) // 1024} KB' for name, path in self.files if os.path.getsize(path) > self.MOST_KB * 1024]
        self.assertGreater(len(self.files), 100, 'the pages were not found, so nothing here is tested')
        self.assertEqual(heavy, [], 'pages too heavy to load quickly on a phone:\n  ' + '\n  '.join(heavy))


class TestTheHomePageIsAWayInAndNotADump(unittest.TestCase):
    """The home page used to list all 261 pages, the whole tree and the interest registry on one page. It is a
    way in now: topics, four short lists, and one line for everything else. Each list ranks something the
    site can compute; a ranking nobody can compute is the one number here a reader could not check."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        cls.c = cls.parent.html
        cls.corpus = cls.parent.c
        cls.text = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', cls.c['index.html']))
        cls.root = {}
        for name in ('all', 'next', 'interests', 'media', 'topics'):
            with open(os.path.join(cls.parent.dir, name + '.html')) as fh: cls.root[name] = fh.read()
        from test_paging import follow
        cls.stake = dict(follow(cls.parent.dir, 'interests.html'))

    def test_the_home_page_is_a_directory_of_every_category_and_sub_topic(self):
        """Like the old web directories: every top-level category with its sub-topics on one line beneath it,
        so a reader can see the whole shape of the site and where a belief would go."""
        self.assertIn('Topics', self.text)
        tops = [k for k, t in self.corpus.topics.items() if not (t.get('parent') or '')]
        self.assertGreaterEqual(len(tops), 10, 'the directory has fewer than ten categories')
        for k in self.corpus.topics:
            if self.corpus.topics[k].get('parent') and self.corpus.topics[k]['parent'] not in tops: continue   # third level and below live on their parent's page
            self.assertIn(f'href="t/{self.corpus.topic_href(k)}"', self.c['index.html'],
                          f'topic {k} is not reachable from the home page')

    def test_no_part_of_the_home_page_spans_the_whole_width(self):
        """Topics are one way in among several, not the page. Every section is a card in the grid, and the grid
        lets no card be wider than a column once there is room for two."""
        h = self.c['index.html']
        i = h.find('<div class="cards">')
        self.assertGreater(i, 0, 'the home page has no card grid')
        self.assertEqual(h[:i].count('<section'), 0, 'a section sits above the card grid')
        self.assertGreaterEqual(h.count('<section class="card"'), 6, 'fewer than six ways in')
        self.assertEqual(h.count('<section'), h.count('<section class="card"'), 'a section on the home page is not a card')
        for way in ('Search', 'Highest scoring beliefs', 'Most argued over', 'Hardest to resolve', 'Most relied on', 'What to argue next', 'Who has a stake', 'Groups', 'Conflicts', 'Best books, studies and reports', 'Topics'):
            self.assertIn(f'<span>{way}</span>', h, f'{way} is not a way in')

    def test_the_groups_and_the_conflicts_are_ways_in_from_the_home_page(self):
        """The group pages and the list of conflicts were reachable only from the site map on the about page, so a
        reader who arrived at the home page never found them (the owner, December 2026). Each has a card in the
        upper half of the cards: its first rows, each a link to the group's page or to the conflict's place on the
        list, and a link to the whole list that no other card's link shares the words of."""
        import render_site as RS
        h = self.c['index.html']
        titles = re.findall(r'<section class="card"><h2><span>([^<]+)</span>', h)
        for way in ('Groups', 'Conflicts'):
            self.assertLess(titles.index(way), len(titles) / 2, f'{way} sits in the lower half of the home page')
        g = h[h.find('<span>Groups</span>'):]; g = g[:g.find('</section>')]
        shown = re.findall(r'<td class="t"><a href="g/([^"]+)\.html">', g)
        self.assertTrue(shown, 'the Groups card names no group')
        self.assertLessEqual(len(shown), 3)
        order = sorted(self.corpus.groups, key=lambda k: RS.group_rank(self.corpus, k))
        self.assertEqual(shown, [RS.group_href(k)[:-5] for k in order[:len(shown)]], 'the card and the list of groups rank differently')
        for k in shown: self.assertTrue(os.path.exists(os.path.join(self.parent.dir, 'g', k + '.html')), f'no page for {k}')
        self.assertRegex(g, r'<p class="more"><a href="groups\.html">')
        k = h[h.find('<span>Conflicts</span>'):]; k = k[:k.find('</section>')]
        at = re.findall(r'<td class="t"><a href="(conflicts[^"#]*\.html)#([^"]+)">([^<]+)</a>', k)
        self.assertTrue(at, 'the Conflicts card names no conflict')
        self.assertLessEqual(len(at), 3)
        first = []
        for conflict, _, _ in RS.conflict_items(self.corpus):
            if conflict not in first: first.append(conflict)
        self.assertEqual([htmlmod.unescape(t) for _, _, t in at], first[:len(at)], 'the card and the list of conflicts order differently')
        for file, anchor, _ in at:
            with open(os.path.join(self.parent.dir, file)) as fh: self.assertIn(f'id="{anchor}"', fh.read(), f'{file} has no part {anchor}')
        self.assertRegex(k, r'<p class="more"><a href="conflicts\.html">')
        more = re.findall(r'<p class="more"><a href="([^"]+)">([^<]+?)(?: &rarr;)?</a>', h)
        words = [w for _, w in more]
        self.assertEqual(len(words), len(set(words)), 'two cards on the home page end in links that read the same and open different lists')

    def test_every_ranking_on_the_home_page_links_to_what_it_means(self):
        """A number a reader cannot look up is a number they have to take on trust. Every card that ranks
        something links its heading and its column to the section of lists.html that says what the ranking
        shows, how it is worked out and why it is tracked, and every one of those sections exists."""
        import render_site as RS
        h = self.c['index.html']
        with open(os.path.join(self.parent.dir, 'lists.html')) as fh: lists = fh.read()
        for key, title, *_ in RS.EXPLAIN:
            self.assertIn(f'id="{key}"', lists, f'lists.html has no section for {title}')
            sec = lists[lists.find(f'id="{key}"'):]
            sec = sec[:sec.find('</section>')]
            for part in ('What it shows.', 'How it is worked out.', 'Why it is tracked.'):
                self.assertIn(part, sec, f'{title} does not say {part}')
        for i in [m.start() for m in re.finditer(r'<section class="card">', h)]:
            card = h[i:h.find('</section>', i)]
            if '<table' not in card: continue
            self.assertRegex(card, r'<h2><span>[^<]+</span><a class="wiki" href="lists\.html#', 'a ranking card does not link to what it means')
            # a card that ranks has a column of numbers, and its heading is the link. One list may carry no number: the
            # best works while nothing separates them, which says that it is in the order of their titles
            if len(re.findall(r'<th\b', card)) == 1:
                self.assertIn('<span>Best books, studies and reports</span>', card, 'a ranking card shows no number')
                self.assertIn('so they are listed by title', card, 'a list with no number does not say what order it is in')
                continue
            self.assertRegex(card, r'<th[^>]*><a href="lists\.html#', 'a ranking card\'s number column does not link to what it means')

    def test_no_count_is_printed_twice_in_the_directory(self):
        """A category with one filed sub-topic holding all of its beliefs used to say "4 beliefs" and then "(4)".
        Built on a small corpus that has exactly that shape."""
        import tempfile
        import ise_tables as IT, render_site as RS
        pages = [dict(key='b1', kind='belief', text='Officials should not trade stocks.', topic='e'),
                 dict(key='b2', kind='belief', text='Officials should publish tax returns.', topic='e')]
        topics = [dict(key='g', name='Government', parent='', definition='', scope='', axis=''),
                  dict(key='e', name='Ethics', parent='g', definition='', scope='', axis='')]
        d = tempfile.mkdtemp(); IT.write_csv(pages, [], d, topics=topics)
        html = RS.directory(RS.Corpus(d, 'x'))
        self.assertEqual(len(re.findall(r'\b2\b', re.sub(r'<[^>]+>', ' ', html))), 1, f'the count is printed more than once: {html}')

    def test_most_argued_over_counts_reasons_at_every_level(self):
        """It used to rank by the weight of the weaker side, which is not what "argued over" means. It now
        counts the reasons for and against beneath a belief, each row once, however deep."""
        import render_site as RS
        c = self.corpus
        rows, n = RS.contested(c)
        self.assertTrue(rows)
        self.assertEqual(rows, sorted(rows, key=lambda b: (-n[b], c.standalone(b))))
        b = rows[0]; direct = len(c.specs[b]['args']['agree']) + len(c.specs[b]['args']['disagree'])
        self.assertGreaterEqual(n[b], direct)

    def test_who_has_a_stake_names_groups_of_people_not_sentences(self):
        """The card asks who, so its rows are groups (citizens, voters, officials), each with the number of beliefs
        that touch them and their best argued need under the name; the sentences themselves live on the stake
        page, grouped the same way. A group that is only "supporters" or "opponents" is a side, not a party, and
        never leads the card."""
        import render_site as RS
        h = self.c['index.html']; i = h.find('<span>Who has a stake</span>'); card = h[i:h.find('</section>', i)]
        rows = re.findall(r'<td class="t"><a href="(interests(?:-\d+)?\.html)#(g-[a-z0-9-]+)">([^<]+)</a><div class="src">', card)
        self.assertGreaterEqual(len(rows), 1, 'the stake card has no group rows')
        for file, anchor, name in rows:
            self.assertFalse(RS.GENERIC.match(name), f'{name} leads the stake card but is only a side of the argument')
            self.assertIn(f'id="{anchor}"', self.stake.get(file, ''), f'{name} has no anchor on the file of the stake list the card links')
            self.assertNotRegex(name, r'\b(need|needs|want|wants)\b', f'{name} is a sentence, not a group')
        named, generic = RS.stake_groups(self.corpus)
        self.assertEqual([g for g, _ in named[:len(rows)]], [n for _, _, n in rows], 'the card does not follow the group ranking')
        ints = [p for p in self.corpus.specs if self.corpus.kind(p) == 'interest']
        self.assertEqual(sum(len(ps) for _, ps in named + generic), len(ints), 'an interest belongs to no group')

    def test_best_works_are_listed_by_kind_and_each_work_says_what_it_bears_on(self):
        """A book and a study are not best at the same thing, so the works page ranks each kind on its own; under
        every work on the card sits what it is and the belief it bears on most, and every work's own page opens
        with the beliefs it bears on before the argument about how good it is."""
        import render_site as RS
        page = self.root['media']; every = works_list(self.parent.dir)
        groups = RS.works_by_kind(self.corpus)
        self.assertGreaterEqual(len(groups), 2, 'the works page has fewer than two kinds to rank')
        for k, heading, ps in groups:
            self.assertIn(f'<span>{heading}</span>', page, f'{heading} is not a section of the works page')
            for mp in ps: self.assertIn(f'href="p/{self.corpus.href(mp)}"', every)
        h = self.c['index.html']; i = h.find('<span>Best books, studies and reports</span>'); card = h[i:h.find('</section>', i)]
        self.assertRegex(card, r'<div class="src">(Book|Study|Report|Article|Film|Song|Poem|Scripture|Image|Website|Podcast|Video|Work)', 'a work on the card does not say what kind it is')
        self.assertIn('yardstick', card, 'the card does not say that best is a yardstick anyone can argue')
        mp = groups[0][2][0]
        with open(os.path.join(self.parent.dir, 'p', self.corpus.href(mp))) as fh: w = fh.read()
        self.assertGreater(w.find('<span>Beliefs This Work Carries</span>'), 0, 'the work page does not say which beliefs it carries')
        self.assertIn('What it shows:', w)
        seen = 0
        for p in (q for q in self.corpus.specs if self.corpus.kind(q) == 'media'):
            with open(os.path.join(self.parent.dir, 'p', self.corpus.href(p))) as fh: wp = fh.read()
            at = wp.find('<span>Beliefs This Work Carries</span>'); sec = wp[at:wp.find('</section>', at)] if at > 0 else ''
            argued = wp.find('<span>Quality Arguments</span>')
            if argued > 0: self.assertLess(at, argued, f'{self.corpus.key[p]} argues quality before saying what the work bears on')
            if 'class="votes rel"' not in sec: continue
            # each row asks whether the work is relevant to the belief on that row, which is not the page being read
            self.assertIn('<span class="vl">Linkage:</span>', sec)
            self.assertIn('title="Strong: this work bears on “', sec, f'{self.corpus.key[p]}: the hover does not say the work is what bears on it')
            self.assertNotIn('bears on this page', sec, f'{self.corpus.key[p]}: a vote about a belief says this page')
            seen += 1
        self.assertGreater(seen, 0, 'no work page lists a belief it carries, so its vote was not checked')

    def test_it_does_not_list_every_page(self):
        """One idea per page. The full list has its own page and a search box; the home page is not it."""
        links = set(re.findall(r'href="p/([^"#]+)"', self.c['index.html']))
        self.assertLess(len(links), len(self.corpus.specs) // 2,
                        f'the home page links {len(links)} of {len(self.corpus.specs)} pages; that is the all-pages list, not a home page')
        for gone in ('The tree', 'The interest registry', 'All pages', 'How to read a page'):
            self.assertNotIn(gone, self.text, f'"{gone}" is back on the home page')

    def test_the_four_lists_are_there_and_ranked(self):
        for heading in ('Highest scoring beliefs', 'Most argued over', 'Most relied on'):
            i = self.text.find(heading)
            self.assertGreater(i, 0, f'{heading} is missing')
            self.assertRegex(self.text[i:i + 900], r'\b1\b', f'{heading} printed no ranked rows')

    def test_best_beliefs_ranks_beliefs_and_only_beliefs(self):
        """The list used to rank every page by truth score, so a court record at 0.95 came first and no belief
        appeared at all. A reader opening a debate site wants the best argued positions, not the best sourced
        footnotes."""
        i = self.text.find('Highest scoring beliefs'); j = self.text.find('Most argued over')
        block = self.c['index.html'][self.c['index.html'].find('Highest scoring beliefs'):self.c['index.html'].find('Most argued over')]
        linked = re.findall(r'href="p/([^"#]+)"', block)
        self.assertTrue(linked, 'the best-beliefs list is empty')
        keys = {self.corpus.key[b] + '.html' for b in self.corpus.beliefs}
        for h in linked:
            self.assertIn(h, keys, f'{h} is in the best-beliefs list and is not a belief')
        scores = [float(x) for x in re.findall(r'<td class="sc">([+-][0-9.]+)</td>', block)]
        self.assertEqual(scores, sorted(scores, reverse=True), 'best beliefs are not in Score order')
        from test_paging import follow
        full = ''.join(h for _, h in follow(self.parent.dir, 'best.html'))
        self.assertEqual(len(re.findall(r'href="p/', full)), len(self.corpus.beliefs), 'best.html and its later files do not list every belief exactly once')

    def test_every_list_of_beliefs_shows_the_score_the_beliefs_own_page_leads_with(self):
        """One number has one name on every page. The ranked list, the short list, the home cards and the topic pages
        once showed and ranked by the net of argued weight, a number a page shows further down, so a belief with a Score
        of -3.61 on its own page was seventh among the highest at +0.24 (December 2026)."""
        import render_site as RS
        from test_paging import follow
        c, d = self.corpus, self.parent.dir
        def leads(href):
            with open(os.path.join(d, 'p', href)) as fh: m = re.search(r'class="hs"[^>]*>Score <b>([^<]+)</b>', fh.read())
            return m.group(1)
        rows = re.findall(r'<tr><td class="rk">.*?</tr>', ''.join(h for _, h in follow(d, 'best.html')), re.S)
        listed = [(re.search(r'href="p/([^"]+)"', r).group(1), re.search(r'<td class="sc">([^<]+)</td>', r).group(1)) for r in rows]
        self.assertEqual(len(listed), len(c.beliefs))
        for href, score in listed: self.assertEqual(score, leads(href), f'best.html and {href} show different Scores')
        # one order: the Scores list of beliefs, with every reader's column on it, is this list
        scores = ''.join(h[h.index('id="all"'):h.index('</table>', h.index('id="all"'))] for n, h in follow(d, 'all.html') if re.fullmatch(r'all(-\d+)?\.html', n))
        self.assertEqual(re.findall(r'<td class="t"><a href="p/([^"]+)"', scores), [href for href, _ in listed], 'the ranked list and the Scores list put beliefs in different orders')
        for done in (True, False):
            shown = [float(v.replace(',', '')) for href, v in listed if c.complete(c.tabs[href[:-5]]) == done]
            self.assertEqual(shown, sorted(shown, reverse=True), 'the ranked list is not in Score order')
        h = self.c['index.html']
        for name, cell in (('Highest scoring beliefs', r'href="p/([^"]+)".*?<td class="sc">([^<]+)</td>'), ('Short beliefs that test as true', r'href="p/([^"]+)".*?Score ([+-][\d.,]+)')):
            i = h.find(f'<span>{name}</span>')
            got = [m.groups() for r in re.findall(r'<tr><td class="rk">.*?</tr>', h[i:h.find('</section>', i)], re.S) for m in [re.search(cell, r, re.S)]]
            self.assertTrue(got, f'{name} lists nothing')
            for href, score in got: self.assertEqual(score.rstrip(','), leads(href), f'the {name} card and {href} show different Scores')

    def test_each_home_list_is_short_and_links_to_the_full_ranking(self):
        """Three rows a list on the home page; the whole ranking lives on its own page. A home page that
        prints ten of everything is the all-pages list again."""
        h = self.c['index.html']
        for heading, href in (('Highest scoring beliefs', 'best.html'), ('Most argued over', 'contested.html'), ('Most relied on', 'relied.html')):
            i = h.find(f'<span>{heading}</span>'); j = h.find('</section>', i)
            block = h[i:j]
            self.assertLessEqual(len(re.findall(r'<td class="rk">', block)), 3, f'{heading} prints more than three rows on the home page')
            self.assertIn(f'href="{href}"', block, f'{heading} does not link its full ranking')
            with open(os.path.join(self.parent.dir, href)) as fh: full = fh.read()
            self.assertGreaterEqual(len(re.findall(r'<td class="rk">', full)), len(re.findall(r'<td class="rk">', block)),
                                    f'{href} carries fewer rows than the home page shows')

    def test_popular_is_named_as_a_stand_in(self):
        """There are no votes or views here. The list that stands in for popularity has to say so, in the
        list, not in a footnote."""
        h = self.c['index.html']
        i = h.find('<span>Most relied on</span>'); j = h.find('</section>', i)
        self.assertIn('votes', h[i:j], 'the most-relied-on list does not say what it is standing in for')

    def test_it_does_not_claim_a_ranking_it_has_no_data_for(self):
        self.assertNotIn('changes.html', self.c['index.html'], 'the home page links a revision page that is no longer built')
        for faked in ('Most popular', 'Trending', 'This week&apos;s top', 'Most viewed'):
            self.assertNotIn(faked, self.c['index.html'], f'the home page prints a "{faked}" list it cannot compute')

    def test_each_split_off_page_exists_and_carries_what_it_took(self):
        self.assertEqual(sum(len(scores_rows(h)) for _, h in scores_list(self.parent.dir)),
                         len(self.corpus.specs), 'the Scores list does not list every page')
        ints = [p for p in self.corpus.specs if self.corpus.kind(p) == 'interest']
        stake = ''.join(self.stake.values())
        for p in ints: self.assertIn(self.corpus.href(p), stake, 'an interest is missing from the stake list')
        works = [p for p in self.corpus.specs if self.corpus.kind(p) == 'media']
        every = works_list(self.parent.dir)
        for p in works: self.assertIn(self.corpus.href(p), every, 'a work is missing from the list of works')
        self.assertRegex(re.sub(r'<[^>]+>', ' ', self.root['next']), r'\b1\b', 'the what-to-argue-next page has no ranked rows')


class TestTheBestWorksAreBestByAYardstick(unittest.TestCase):
    """Every work is best until shown otherwise, and best by what is argued too (most accurate, most important,
    most entertaining). The list of works ranks each kind under every yardstick the tables can answer, names a
    yardstick that ties or that nobody can measure yet instead of numbering it, and a work's own page follows the
    media template's order with no score above its arguments."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        import render_site as RS
        cls.RS, cls.c, cls.dir = RS, cls.parent.c, cls.parent.dir
        with open(os.path.join(cls.dir, 'media.html')) as fh: cls.media = fh.read()
        with open(os.path.join(cls.dir, 'lists.html')) as fh: cls.lists = fh.read()
        cls.works = [p for p in cls.c.specs if cls.c.kind(p) == 'media']

    def _sections(self):
        """media.html's kind sections, as {anchor: markup}."""
        out = {}
        for k, heading, ps in self.RS.works_by_kind(self.c):
            a = self.RS.kind_anchor(k)
            i = self.media.find(f'<h2 id="{a}">'); j = self.media.find('</section>', i)
            self.assertGreater(i, 0, f'{heading} has no section'); out[a] = (k, ps, self.media[i:j])
        return out

    def test_every_yardstick_is_named_and_explained(self):
        i = self.media.find('<span>What best can mean</span>'); j = self.media.find('</section>', i)
        self.assertGreater(i, 0, 'the list of works does not say what best can mean')
        block = self.media[i:j]
        for key, name, *_ in self.RS.WORK_MEASURES:
            self.assertIn(f'<a href="lists.html#works-{key}">{name}</a>', block, f'{name} is not named among the yardsticks')
            self.assertIn(f'id="works-{key}"', self.lists, f'lists.html does not explain {name}')
        self.assertLess(i, self.media.find('<h2 id="' + self.RS.kind_anchor(self.RS.works_by_kind(self.c)[0][0]) + '">'),
                        'the yardsticks come after the lists ranked by them')

    def test_a_yardstick_that_ties_is_named_not_numbered(self):
        """The old list numbered fifteen works 1 to 15 while every one of them read 0.50. A yardstick on which
        every work of a kind scores the same gets a sentence saying so, and no numbered list. The only work of its kind
        reads the same as nothing: it is listed with its numbers, and nothing is said about a tie."""
        RS = self.RS
        self.assertEqual({len(ps) > 1 for k, ps, sec in self._sections().values()}, {True, False}, 'no kind holds one work, or every kind does')
        for a, (k, ps, sec) in self._sections().items():
            for key, name, col, how, *_ in RS.WORK_MEASURES:
                if how == 'typed': continue
                vals = {round(v, 4) for v in (RS.work_value(self.c, mp, key) for mp in ps) if v is not None}
                card = f'<h3><a href="lists.html#works-{key}">{name}</a></h3>'
                if len(vals) > 1:
                    self.assertIn(card, sec, f'{a}: {name} tells these works apart and has no list')
                else:
                    self.assertNotIn(card, sec, f'{a}: {name} is numbered although every work reads the same')
                    said = f'>{name.lower()}</a> (all ' in sec
                    self.assertEqual(said, bool(vals) and len(ps) > 1, f'{a}: the tie on {name} is not named, or one is named where nothing ties')
            # the list by title is not a ranking, carries no rank column, and is a hundred works to a file of its own
            from test_paging import follow
            self.assertIn(f'href="media-{a}.html"', sec, f'{a}: the section does not lead to the list by title')
            files = follow(self.dir, f'media-{a}.html')
            self.assertEqual(len(files), -(-len(ps) // RS.LIST_PER), f'{a}: the list by title is not cut a hundred to a file')
            for name, t in files:
                self.assertNotRegex(t[:t.find('</thead>')], r'<th\b[^>]*class="rk"', f'{name}: the list by title is numbered')
                self.assertLessEqual(t.count('<tr>') - 1, RS.LIST_PER, f'{name} holds more than a file of the list may')
                self.assertIn(f'href="media.html#{a}"', t, f'{name} does not lead back to its kind on the list of works')
            every = ''.join(t for _, t in files)
            for mp in ps: self.assertIn(f'href="p/{self.c.href(mp)}"', every, f'{a}: a work is missing from the list by title')
            for m in re.finditer(r'<table\b[^>]*class="scored mini"[^>]*>.*?</table>', sec, re.S):
                self.assertLessEqual(m.group(0).count('<tr>') - 1, RS.YARD_SHOWN, f'{a}: a card ranks more than the {RS.YARD_SHOWN} best')

    def test_works_that_tie_share_a_rank(self):
        self.assertEqual(self.RS.comp_ranks([3, 1, 1, 0]), [1, 2, 2, 4])
        pairs = ties = 0
        for a, (k, ps, sec) in self._sections().items():
            for m in re.finditer(r'<table\b[^>]*class="scored mini"[^>]*>.*?</table>', sec, re.S):
                rows = re.findall(r'<td class="rk">(\d+)</td>.*?<td class="sc">([^<]+)</td>', m.group(0), re.S)
                for (r1, v1), (r2, v2) in zip(rows, rows[1:]):
                    pairs += 1; ties += v1 == v2
                    if v1 == v2: self.assertEqual(r1, r2, f'{a}: two works with {v1} have ranks {r1} and {r2}')
                    else: self.assertLess(int(r1), int(r2))
        self.assertGreater(ties, 0, 'no two ranked works tie, so shared ranks are untested')
        self.assertGreater(pairs - ties, 0, 'every ranked pair ties, so the order of ranks is untested')

    def test_a_yardstick_nobody_measures_is_named_and_says_nothing_more(self):
        """The table of yardsticks names every one and says what it is worked out from, which is how a reader learns to
        give it a reading. One nothing is read by yet has no "So far" and nothing in its last cell, and no kind of work
        lists it: a part with nothing in it is not announced (the owner, December 2026)."""
        RS = self.RS
        crit = RS.work_criteria(self.c)
        if crit.get('entertaining'): self.skipTest('the tables now carry a reading for most entertaining')
        row = re.search(r'<tr><td class="t"><a href="lists\.html#works-entertaining">Most entertaining</a>:(.*?)</td><td>(.*?)</td></tr>', self.media, re.S)
        self.assertIsNotNone(row, 'most entertaining is no longer named among the yardsticks')
        self.assertIn('Worked out from', row.group(1))
        self.assertNotIn('So far', row.group(1)); self.assertEqual(row.group(2), '')
        sections = self._sections()
        self.assertGreater(len(sections), 1)
        for a, (k, ps, sec) in sections.items():
            self.assertNotIn('most entertaining', sec.lower(), f'{a} lists a yardstick nothing is read by')
        for said in ('nobody has proposed a way to measure it', 'has a reading yet', 'no work has a value yet', '<td>empty</td>'):
            self.assertNotIn(said, self.media)

    def test_a_typed_yardstick_is_read_from_criterion_rows_and_never_made_up(self):
        """A reader proposes a yardstick on a work's page, as an Objective Criteria row. Readings that are all
        numbers are ranked; readings in words are listed by title; a row about entertainment is filed under
        Most entertaining."""
        RS = self.RS
        books = [mp for k, h, ps in RS.works_by_kind(self.c) for mp in ps][:3]
        a, b, w = books
        saved = {mp: self.c.specs[mp].get('criteria') for mp in books}
        try:
            self.c.specs[a]['criteria'] = [{'text': 'Positive reviews on a named aggregator', 'latest': '71% positive across 40 reviews'}]
            self.c.specs[b]['criteria'] = [{'text': 'Positive reviews on a named aggregator', 'latest': '92% positive across 300 reviews'},
                                           {'text': 'Share of readers who finish it, as a measure of how entertaining it is', 'latest': 'about half'}]
            self.c.specs[w]['criteria'] = [{'text': 'Positive reviews on a named aggregator', 'latest': 'mixed'}]
            crit = RS.work_criteria(self.c)
            self.assertEqual([mp for mp, _ in crit['entertaining'][1]], [b])
            groups = [g for g, (name, rows) in crit.items() if g != 'entertaining']
            self.assertEqual(len(groups), 1, 'one yardstick typed on three works became several')
            name, rows = crit[groups[0]]
            both = RS.typed_table(self.c, [r for r in rows if r[0] in (a, b)])
            self.assertLess(both.find(self.c.href(b)), both.find(self.c.href(a)), 'the higher reading is not ranked first')
            self.assertIn('<td class="rk">1</td>', both)
            words = RS.typed_table(self.c, rows)
            self.assertNotIn('<td class="rk">', words, 'readings in words were put in a numbered order')
            self.assertIn('Listed by title', words)
        finally:
            for mp, v in saved.items():
                if v is None: self.c.specs[mp].pop('criteria', None)
                else: self.c.specs[mp]['criteria'] = v

    def test_a_reader_can_propose_a_yardstick_or_a_work_from_the_list(self):
        import intake
        forms = {m.group(1): m.group(0) for m in re.finditer(r'<form class="add" id="add-([a-z_-]+)".*?</form>', self.media, re.S)}
        keys = set(self.c.key.values())
        for sec, what in (('criterion', 'works'), ('media', 'beliefs')):
            self.assertIn(sec, forms, f'media.html has no form for a {sec}')
            f = forms[sec]
            self.assertIn(sec, intake.PAGE_SECTIONS)
            self.assertNotIn('<input type="hidden" name="page"', f, 'the page is fixed although the reader chooses it')
            self.assertIn("onchange=\"this.form.setAttribute('data-page',this.value)\"", f)
            opts = self._page_options(f)
            self.assertTrue(opts and set(opts) <= keys, f'the {sec} form offers a page that does not exist')
            first = re.search(r'data-page="([^"]*)"', f).group(1)
            self.assertEqual(first, opts[0], 'the script would file the row on a page the form does not show')
        self.assertEqual(set(self._page_options(forms['criterion'])), {self.c.key[p] for p in self.works})
        self.assertEqual(set(self._page_options(forms['media'])), {self.c.key[b] for b in self.c.beliefs})

    @staticmethod
    def _page_options(form):
        sel = re.search(r'<select id="[^"]*" name="page".*?</select>', form, re.S)
        return re.findall(r'<option value="([^"]+)">', sel.group(0)) if sel else []

    def test_the_old_impact_sentences_are_gone(self):
        """The list said best meant how much of these pages a work moved, while ranking by a number nobody had
        argued; and it said one sentence twice."""
        for h in (self.media, self.lists, self.parent.html['index.html']):
            self.assertNotIn('how much of these pages the work moved', h)
            self.assertNotIn('moved these pages the most', h)
        self.assertLessEqual(self.media.count('different problems'), 1)

    def _work(self, mp):
        with open(os.path.join(self.dir, 'p', self.c.href(mp))) as fh: return fh.read()

    WORK_ORDER = ('Beliefs This Work Carries', 'Quality Arguments', 'Influence Arguments', 'The Strongest Case Against What It Carries',
                  'Persuasion Patterns', 'Who Gains if the Audience Believes It', 'Is It a Great Work? Evidence and Objective Criteria',
                  'Predictions the Work Made', 'Hidden Assumptions and Bias Risks', 'Add to this page', 'Scoring Engine', 'Contribute')
    # the foot of the page; every other part, the two tables a work is argued in among them, is shown once something is filed in it
    WORK_ALWAYS = ('Scoring Engine', 'Contribute')
    WORK_SAYS_EMPTY = ('No finding about how good this work', 'Nobody has proposed a measurement', 'No reason on this side yet', 'Starter patterns',
                       'Nothing here yet', 'none yet', 'not yet</span>')

    def _shown(self, h):
        """The template's sections a work page shows, as [(where, name)] in the template's order."""
        return [(i, s) for i, s in ((h.find(f'<span>{s}</span>'), s) for s in self.WORK_ORDER) if i > 0]

    def test_a_work_page_follows_the_media_template_with_no_score_above_the_arguments(self):
        for mp in self.works:
            h, key = self._work(mp), self.c.key[mp]
            shown = self._shown(h)
            for s in self.WORK_ALWAYS: self.assertIn(s, [n for _, n in shown], f'{key} has no {s} section')
            self.assertEqual([i for i, _ in shown], sorted(i for i, _ in shown), f'{key} sections are out of the template order')
            self.assertNotIn('Impact Arguments', h, f'{key} still calls the second table Impact')
            top = h[:shown[0][0]]
            self.assertNotIn('class="hs"', top, f'{key} announces a score above its arguments')
            self.assertNotIn('class="tiles"', top)

    def test_a_work_with_every_part_filed_shows_every_section_in_the_templates_order(self):
        """The published works have nothing filed yet under several parts of the media template, and a part with nothing
        filed is not shown, so those parts are drawn here from a small set of tables that files one entry in each."""
        pages = [dict(key='b', kind='belief', text='Rain is good for crops.'),
                 dict(key='r', kind='claim', text='Crops need water.', parent='b'),
                 dict(key='x', kind='claim', text='Floods drown crops.', parent='b'),
                 dict(key='g', kind='interest', text='Farmers want a harvest.', parent='b'),
                 dict(key='w', kind='media', text='The Rain Book', parent='b', type='Book'),
                 dict(key='wq', kind='claim', text='The Rain Book cites its sources on every page.', parent='w'),
                 dict(key='wf', kind='claim', text='A review board rated The Rain Book highly.', parent='w', etype='record', erq='2', erp='100'),
                 dict(key='wc', kind='claim', text='Citations per chapter of The Rain Book.', parent='w'),
                 dict(key='wp', kind='claim', text='The Rain Book said wheat yields would rise by 2030.', parent='w'),
                 dict(key='wa', kind='claim', text='Readers of The Rain Book farm in wet regions.', parent='w'),
                 dict(key='wb', kind='claim', text='The Rain Book samples only good harvests.', parent='w'),
                 dict(key='wi', kind='claim', text='Three farm bills quote The Rain Book.', parent='w')]
        edges = [dict(page='b', section='argument', side='agree', claim='r'), dict(page='b', section='argument', side='disagree', claim='x'),
                 dict(page='b', section='interest', side='agree', claim='g'),
                 dict(page='b', section='media', side='agree', claim='w'),
                 dict(page='w', section='argument', side='agree', claim='wq', pattern=self.RS.PERSUASION[0][0]),
                 dict(page='w', section='impact', side='agree', claim='wi'),
                 dict(page='w', section='evidence', side='agree', claim='wf', source='Review board'),
                 dict(page='w', section='criterion', claim='wc', extra='method: Count them.'),
                 dict(page='w', section='prediction', side='agree', claim='wp', deadline='By 2030; county records'),
                 dict(page='w', section='assumption', side='agree', claim='wa'),
                 dict(page='w', section='bias', side='agree', claim='wb')]
        c = _small_corpus(pages, edges)
        h = self.RS.render_media(c, c.tabs['w'])
        shown = self._shown(h)
        self.assertEqual([n for _, n in shown], [s for s in self.WORK_ORDER if s != 'Add to this page'],
                         'a part with an entry filed is not shown, or a page with every part shown still lists parts to add')
        self.assertEqual([i for i, _ in shown], sorted(i for i, _ in shown), 'the sections are out of the template order')
        for said in self.WORK_SAYS_EMPTY: self.assertNotIn(said, h)
        # and the same work with nothing filed but the citation: the parts are gone, and each one's link is under Add to this page
        bare = _small_corpus(pages[:5], edges[:2] + edges[3:4])
        h = self.RS.render_media(bare, bare.tabs['w'])
        names = [n for _, n in self._shown(h)]
        for s in self.WORK_ALWAYS + ('Beliefs This Work Carries', 'Add to this page'): self.assertIn(s, names)
        for s in ('Quality Arguments', 'Influence Arguments', 'Persuasion Patterns', 'Is It a Great Work? Evidence and Objective Criteria', 'Predictions the Work Made', 'Hidden Assumptions and Bias Risks'):
            self.assertNotIn(s, names, f'{s} is shown with nothing filed in it')
        i = h.find('<span>Add to this page</span>'); spare = add_links(h[i:h.find('</section>', i)], h)
        for f in ('argument-agree', 'argument-disagree', 'impact', 'evidence', 'criterion', 'prediction', 'assumption', 'bias'): self.assertIn('add-' + f, spare, f'the link that files the first {f} is gone')
        for said in self.WORK_SAYS_EMPTY: self.assertNotIn(said, h)

    def test_a_work_page_is_reached_from_the_list_of_works(self):
        for mp in self.works:
            h = self._work(mp)
            crumb = re.search(r'<p class="crumb">(.*?)</p>', h, re.S).group(1)
            a = self.RS.kind_anchor(self.c.specs[mp].get('typ') or '')
            self.assertIn('href="../media.html"', crumb)
            self.assertIn(f'href="../media.html#{a}"', crumb)
            self.assertIn(f'<h2 id="{a}">', self.media, f'the crumb points at #{a}, which is not on the list')

    def test_a_part_with_nothing_filed_is_left_off_and_still_takes_its_first_entry(self):
        """The owner, December 2026, of a line that read "Evidence Ledger: no findings cited yet": "Don't do this. Just
        hide fields that don't have findings yet." So a work page shows no part with nothing filed and no sentence
        saying so, and the link that files a part's first entry is under Add to this page."""
        with open(os.path.join(self.dir, 'data', 'forms.html'), encoding='utf-8') as fh: written = forms_in(fh.read())
        for mp in self.works:
            h, key, sp = self._work(mp), self.c.key[mp], self.c.specs[mp]
            links = add_links(h)
            for f in ('argument-agree', 'argument-disagree', 'impact', 'evidence', 'criterion', 'prediction', 'interest', 'assumption', 'bias'):
                self.assertIn('add-' + f, links, f'{key} has no {f} link')
                self.assertIn(f, written, f'the {f} link on {key} opens a form that was never written')
            for fid, a in links.items():
                self.assertEqual(a['q']['page'], [key], f'{key}: {fid} files its row somewhere else')
            self.assertNotIn('<form class="add"', h, f'{key} carries a form its link could have opened')
            for said in self.WORK_SAYS_EMPTY: self.assertNotIn(said, h, f'{key} says a part of it is empty')
            names = [n for _, n in self._shown(h)]
            great = bool(sp['evid']['for'] or sp['evid']['against'] or sp.get('criteria'))
            self.assertEqual('Is It a Great Work? Evidence and Objective Criteria' in names, great, f'{key}: the part is shown without an entry, or hidden with one')
            i = h.find('<span>Add to this page</span>'); spare = add_links(h[i:h.find('</section>', i)], h) if i > 0 else {}
            if not (sp['evid']['for'] or sp['evid']['against']): self.assertIn('add-evidence', spare, f'{key}: the link that files its first finding is not under Add to this page')
            if not sp.get('criteria'): self.assertIn('add-criterion', spare, f'{key}: the link that files its first criterion is not under Add to this page')

    def test_the_beliefs_a_work_carries_and_its_accuracy_are_read_from_the_belief_pages(self):
        RS = self.RS
        checked = 0
        for mp in self.works:
            cites = RS.work_cites(self.c, mp)
            if not cites: continue
            num = sum(RS.carried_truth(self.c, u, side) * self.c.pg(d.get('link'), RS.DEFLINK) for u, side, d in cites)
            den = sum(self.c.pg(d.get('link'), RS.DEFLINK) for _, _, d in cites)
            acc = RS.work_accuracy(self.c, mp)
            self.assertAlmostEqual(acc, num / den, places=6)
            h = self._work(mp)
            for u, side, d in cites:
                self.assertIn(f'href="{self.c.href(u)}"', h)
                t = self.c.truth(u)
                self.assertAlmostEqual(RS.carried_truth(self.c, u, side), (2 * t - 1) if side == 'supports' else (1 - 2 * t), places=6)
            self.assertIn(f'<tr><td class="t">Media truth score</td><td class="sc">{RS.sf(acc)}</td>', h)
            self.assertIn(f'Media truth score: {RS.sf(acc)}', h)
            checked += 1
        self.assertGreater(checked, 0)


class TestATopicPageHoldsWhatTheTemplateSays(unittest.TestCase):
    """One page per topic, in the layout of templates/topic-template.html, section for section and in its
    order. A cell is filled from the topic's own rows, or from the belief pages beneath the topic where those
    can supply it, and left honestly empty otherwise. A cell that is a page carries that page's score; a cell
    that is only words carries none."""

    SECTIONS = ('Continuum 1: Direction', 'Continuum 2: Claim Strength', 'Continuum 3: General to Specific',
                'Assumption Stack Behind Each Position', 'Core Values Conflict', 'The Engagement Landscape',
                'Common Ground and Compromise', 'The Evidence Ledger', 'Best Objective Criteria',
                'Best Media and Resources', 'Related Topics', 'Contribute')

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        cls.corpus = cls.parent.c
        cls.pages = {}
        for k in cls.corpus.topics:
            with open(os.path.join(cls.parent.dir, 't', cls.corpus.topic_href(k))) as fh: cls.pages[k] = fh.read()

    def _text(self, h): return re.sub(r'\s+', ' ', htmlmod.unescape(re.sub(r'<[^>]+>', ' ', h)))

    def test_there_is_a_topic_with_beliefs_so_the_rest_tests_something(self):
        self.assertTrue([k for k in self.corpus.topics if self.corpus.topic_beliefs(k)], 'no topic has a belief filed under it')

    def _filled(self):
        return [k for k in self.corpus.topics if self.corpus.topic_has_content(k) and self.corpus.topic_has_sides(k)]

    def _on_scales(self, k):
        """Which of the three continuums a topic has something for, read from the tables and not from the page. A belief filed
        there is always on Direction, at its position or as not labelled yet; it is on Claim Strength once its strength and
        its position are typed, and in General to Specific once its position is. Each also takes entries typed on the topic."""
        bs = [self.corpus.specs[b] for b in self.corpus.topic_beliefs(k)]
        typed = {r.get('section') for r in self.corpus.topic_rows.get(k, [])}
        placed = [sp for sp in bs if sp.get('positivity') is not None]
        return {'Continuum 1: Direction': bool(bs) or 'direction' in typed,
                'Continuum 2: Claim Strength': 'strength' in typed or any(sp.get('strength') for sp in placed),
                'Continuum 3: General to Specific': 'rung' in typed or bool(placed)}

    def _sections(self, h):
        """The template's sections a topic page shows, in the order it shows them, read from its headings."""
        heads = [self._text(x).strip() for x in re.findall(r'<h2\b[^>]*class="th"[^>]*>(.*?)</h2>', h, re.S)]
        return [sec for head in heads for sec in self.SECTIONS if head.startswith(sec)]

    def test_every_topic_carries_the_template_sections_in_order(self):
        """A topic page is the template's sections in the template's order. Contribute is on every one; any other section
        is shown once something is filed in it and left off until then (the owner, December 2026: hide what has
        nothing, and never say that it has nothing)."""
        self.assertTrue(self._filled(), 'no topic has content, so nothing here is tested')
        shown = set()
        for k in self._filled():
            got = self._sections(self.pages[k])
            self.assertEqual(got, [sec for sec in self.SECTIONS if sec in got], f'topic {k}: its sections are out of the template\'s order, or one is shown twice')
            self.assertIn('Contribute', got, f'topic {k}: section "Contribute" is missing')
            for sec, filed in self._on_scales(k).items():
                self.assertEqual(sec in got, filed, f'topic {k}: "{sec}" is shown with nothing on it, or left off with something')
            shown.update(got)
        self.assertEqual(shown, set(self.SECTIONS), 'a section of the template is on no topic page, so nothing here reads it')

    def test_the_direction_table_has_the_bands_something_is_filed_at_and_places_every_belief(self):
        """A position nothing is filed at is left out, the ones shown keep the scale's order, and a belief nobody has placed
        stands under Not labelled yet and in no band."""
        import render_site as RS
        c, bands = self.corpus, [b for b, _ in RS.DIRECTION_BANDS]
        band_of = lambda p: '+100' if p >= 75 else '+50' if p >= 25 else '0' if p > -25 else '-50' if p > -75 else '-100'
        left_out = 0
        for k in self._filled():
            shown = [self._text(row[0]).split('%')[0].strip() for row in self._direction(self.pages[k])]
            typed = {str(r.get('category')) for r in c.topic_rows.get(k, []) if r.get('section') == 'direction'}
            at = [c.specs[b].get('positivity') for b in c.topic_beliefs(k)]
            want = [b for b in bands if b in typed or b in {band_of(p) for p in at if p is not None}]
            self.assertEqual(list(dict.fromkeys(x for x in shown if x in bands)), want, f'topic {k}: its bands are not the ones something is filed at, in order')
            self.assertEqual(any(x not in bands for x in shown), None in at, f'topic {k}: Not labelled yet stands over no belief, or an unplaced belief has no line')
            left_out += len(bands) - len(want)
            for b in c.topic_beliefs(k):
                self.assertIn(c.href(b), self.pages[k], f'{c.key[b]} is filed under {k} and not on its page')
        self.assertGreater(left_out, 0, 'every topic has something at every position, so leaving one out went untested')

    def _direction(self, h):
        """The rows of a topic page's Direction table, each as position, claim, argument, media and Score, read by the
        table's own headings: a column no row fills is not drawn."""
        i = h.find('id="direction"')
        if i < 0: return []  # nothing is filed at any position
        table = h[h.index('<table', i):h.index('</table>', i)]
        heads = re.findall(r'<th\b[^>]*>(.*?)</th>', table, re.S)
        rows = [re.findall(r'<td\b[^>]*>(.*?)</td>', r, re.S) for r in re.findall(r'<tr>.*?</tr>', table, re.S) if '<td' in r]
        for r in rows: self.assertEqual(len(r), len(heads), 'a row of the Direction table does not match its headings')
        return [[dict(zip(heads, r)).get(x, '') for x in ('Position', 'Core Belief / Claim', 'Top Underlying Argument', 'Media', 'Score')] for r in rows]

    def test_each_belief_on_a_topic_page_stands_beside_its_own_score(self):
        """A position's beliefs shared one cell and their Scores another, so the first claim to wrap moved every Score
        under it beside the wrong belief, and the unlabelled row listed them in two different orders."""
        import render_site as RS
        c, seen, crowded = self.corpus, 0, 0
        def leads(href):
            with open(os.path.join(self.parent.dir, 'p', href)) as fh: return re.search(r'class="hs"[^>]*>Score <b>([^<]+)</b>', fh.read()).group(1)
        for k in c.topics:
            h = self.pages[k]
            if 'id="direction"' not in h: continue
            by_position = {}
            for position, claim, argument, media, score in self._direction(h):
                pages = re.findall(r'href="\.\./p/([^"#]+)"', claim)
                self.assertLessEqual(len(pages), 1, f'topic {k}: two beliefs share a row')
                self.assertEqual(bool(score), bool(pages), f'topic {k}: a Score with no belief beside it, or a belief with none')
                for href in pages:
                    seen += 1
                    self.assertEqual(score, leads(href), f'topic {k}: {href} stands beside a Score its own page does not show')
                    by_position.setdefault(position, []).append(c.tabs[href[:-5]])
            for bs in by_position.values():
                crowded += len(bs) > 1
                self.assertEqual(bs, RS.by_score(c, bs), f'topic {k}: a position does not list its beliefs in the order of their Scores')
        self.assertGreater(seen, 50, 'hardly any topic page places a belief, so this checked nothing')
        self.assertGreater(crowded, 5, 'hardly any position holds two beliefs, so the order went untested')

    def test_a_topic_directory_lists_beliefs_by_the_score_their_pages_lead_with(self):
        import render_site as RS
        c, seen = self.corpus, 0
        for k in c.topics:
            h = self.pages[k]; i = h.find('Beliefs filed beneath')
            if 'id="direction"' in h or i < 0: continue
            listed = []
            for r in re.findall(r'<tr>.*?</tr>', h[i:h.index('</table>', i)], re.S):
                m = re.search(r'href="\.\./p/([^"#]+)"', r)
                if not m: continue
                pid = c.tabs[m.group(1)[:-5]]; listed.append(pid)
                shown = re.findall(r'<td class="num">([^<]*)</td>', r)
                self.assertEqual(shown, [f2(c.truth(pid)), RS.score_text(c, pid)], f'topic {k}: {m.group(1)}')
            self.assertEqual(listed, RS.by_score(c, listed), f'topic {k} does not list its beliefs in the order of their Scores')
            seen += len(listed)
        self.assertGreater(seen, 100, 'hardly any topic directory lists a belief, so this checked nothing')

    def test_beliefs_nobody_has_placed_keep_their_own_scores_beside_them(self):
        """Three unplaced beliefs filed lowest Score first: the case the old row got wrong, held here because the live
        tables place nearly every belief."""
        import tempfile
        import ise_tables as IT, render_site as RS
        pages = [dict(key=k, kind='belief', text=f'Weather claim {k} is right.', topic='t') for k in ('low', 'mid', 'top')]
        edges = []
        for k, sides in (('low', ('disagree',)), ('mid', ('agree',)), ('top', ('agree', 'agree'))):
            for n, side in enumerate(sides):
                pages.append(dict(key=f'{k}-{n}', kind='claim', text=f'Reason {n} about {k} holds.', parent=k))
                edges.append(dict(page=k, section='argument', side=side, claim=f'{k}-{n}'))
        d = tempfile.mkdtemp(); IT.write_csv(pages, edges, d, topics=[dict(key='t', name='Weather', parent='', definition='', scope='', axis='more rain is better for farming')])
        c = RS.Corpus(d, 'x'); c.prov = {'rev': None, 'date': None, 'dirty': False}
        rows = [r for r in self._direction(RS.render_topic(c, 't', 'x')) if 'Not labelled yet' in r[0]]
        self.assertEqual([re.search(r'p/([a-z]+)\.html', r[1]).group(1) for r in rows], ['top', 'mid', 'low'])
        self.assertEqual([r[4] for r in rows], [RS.score_text(c, c.tabs[k]) for k in ('top', 'mid', 'low')])
        self.assertEqual([r[4][0] for r in rows], ['+', '+', '-'])
        # the argument beneath each belief carries what it adds to that Score, below zero for the one filed against
        self.assertEqual([re.search(r'class="tn"[^>]*>([+-])', r[2]).group(1) for r in rows], ['+', '+', '-'])

    def test_a_belief_with_no_position_is_not_filed_as_neutral(self):
        """A belief nobody has placed on the axis goes in its own row, not the 0% band. Built on a second
        corpus, because nearly every belief in the published one is labelled."""
        import tempfile
        import ise_tables as IT, render_site as RS
        def shown(*more):
            pages = [dict(key='b', kind='belief', text='Rain is good for crops.', topic='t'),
                     dict(key='r', kind='claim', text='Crops need water.', parent='b')] + list(more)
            edges = [dict(page='b', section='argument', side='agree', claim='r')]
            topics = [dict(key='t', name='Weather', parent='', definition='', scope='', axis='more rain is better for farming')]
            d = tempfile.mkdtemp(); IT.write_csv(pages, edges, d, topics=topics)
            c = RS.Corpus(d, 'x'); c.prov = {'rev': None, 'date': None, 'dirty': False}
            h = RS.render_topic(c, 't', 'x')
            self.assertNotIn('Nothing here yet', self._text(h), 'a band with no belief says so instead of being left out')
            return [(self._text(r[0]).strip(), re.findall(r'p/([a-z]+)\.html', r[1])) for r in self._direction(h)]
        unplaced = ('Not labelled yet (no position typed)', ['b'])
        # a position nothing is filed at is left out, the neutral one included
        self.assertEqual(shown(), [unplaced])
        self.assertEqual(shown(dict(key='n', kind='belief', text='Rain is neither good nor bad.', topic='t', positivity=0)),
                         [('0% (Neutral/Nuanced)', ['n']), unplaced], 'an unlabelled belief was filed as neutral')

    def test_a_topic_with_an_axis_says_what_positive_means(self):
        """Continuum 1 runs from Oppose to Support, which tells a reader nothing until the page says what a
        positive position on this topic is. The axis column supplies that line; a topic without one prints no
        line rather than a guess."""
        import tempfile
        import ise_tables as IT, render_site as RS
        pages = [dict(key='b', kind='belief', text='Rain is good for crops.', topic='t', positivity=80)]
        edges = []
        topics = [dict(key='t', name='Weather', parent='', definition='', scope='', axis='more rain is better for farming'),
                  dict(key='u', name='Clouds', parent='', definition='', scope='', axis='')]
        d = tempfile.mkdtemp(); IT.write_csv(pages, edges, d, topics=topics)
        c = RS.Corpus(d, 'x'); c.prov = {'rev': None, 'date': None, 'dirty': False}
        t = self._text(RS.render_topic(c, 't', 'x'))
        i = t.find('Continuum 1'); j = t.find('Continuum 2')
        self.assertIn('Positive means: more rain is better for farming', t[i:j])
        self.assertNotIn('Positive means', self._text(RS.render_topic(c, 'u', 'x')))

    def test_a_typed_cell_carries_no_score_and_a_page_cell_carries_its_own(self):
        """The template rule: never fill a score cell for a row that has no page. A cell that is only words
        has no page to read a number from, so it prints none; a cell that is a page prints that page's."""
        for k in self._filled():
            rows = self.corpus.topic_rows.get(k, [])
            typed = [r for r in rows if r.get('section') == 'direction' and r.get('text') and not r.get('claim')]
            if not typed: continue
            h = self.pages[k]
            for r in typed:
                i = h.find(htmlmod.escape(r['text'], quote=True)[:60])
                self.assertGreater(i, 0, f'topic {k}: a typed direction row is not on the page')
                row_html = h[i:h.find('</tr>', i)]
                self.assertNotRegex(row_html, r'<td class="num">[^<]*[0-9]', f'topic {k}: a typed cell got a score')

    def test_a_subject_nobody_is_for_or_against_has_no_continuum(self):
        """History and Music are subjects, not positions: there is no Oppose-to-Support scale to place a belief on.
        A topic says it has sides by typing what a positive position means; one that does not is a directory of its
        sub-topics and the beliefs beneath it, each of which takes its own side."""
        subjects = [k for k in self.corpus.topics if self.corpus.topic_has_content(k) and not self.corpus.topic_has_sides(k)]
        self.assertTrue(subjects, 'no topic with content lacks sides, so the subject page is untested')
        self.assertTrue(self._filled(), 'no topic has sides, so the continuum page is untested')
        for k in subjects:
            t = self._text(self.pages[k])
            self.assertNotIn('Continuum 1', t, f'topic {k} has no sides and still prints a continuum')
            self.assertIn('is a subject, not a position', t)
            for b in self.corpus.topic_beliefs_deep(k):
                self.assertIn(self.corpus.href(b), self.pages[k], f'{self.corpus.key[b]} is filed beneath {k} and not on its page')
            for kid in self.corpus.topic_children(k):
                self.assertIn(self.corpus.topic_href(kid), self.pages[k], f'topic {k} does not list its sub-topic {kid}')
            for b in self.corpus.topic_beliefs(k):
                with open(os.path.join(self.parent.dir, 'p', self.corpus.href(b))) as fh:
                    self.assertNotIn('Position on', fh.read(), f'{self.corpus.key[b]} is placed on an axis {k} does not have')
        for k in self._filled():
            self.assertEqual(self._text(self.pages[k]).count('Positive means:'), 1, f'topic {k} says which way is positive twice, or not at all')

    def test_an_empty_topic_is_a_directory_page_not_a_blank_template(self):
        """Twelve empty tables are not a finding. A topic with nothing filed lists its sub-topics, says nothing is
        filed, and says how to file something; the template layout appears once there is content to put in it."""
        empties = [k for k in self.corpus.topics if not self.corpus.topic_has_content(k)]
        self.assertTrue(empties, 'every topic has content, so the directory page is untested')
        for k in empties:
            t = self._text(self.pages[k])
            self.assertNotIn('Continuum 1', t, f'topic {k} has no content and still prints the template')
            self.assertTrue('No belief is filed here yet' in t or 'Beliefs filed beneath this topic' in t, f'topic {k} does not say what is filed')
            self.assertIn('Contribute', t)
            for kid in self.corpus.topic_children(k):
                self.assertIn(self.corpus.topic_href(kid), self.pages[k], f'topic {k} does not list its sub-topic {kid}')

    def test_a_category_counts_the_beliefs_beneath_it(self):
        """The directory count on a category is every belief under it or under anything beneath it."""
        gov = self.corpus.topics.get('government')
        if not gov: self.skipTest('no government category')
        deep = self.corpus.topic_beliefs_deep('government')
        self.assertEqual(len(deep), sum(1 for b in self.corpus.beliefs if self.corpus.topic_of(b) in {'government', *self.corpus.topic_descendants('government')}))
        self.assertGreater(len(deep), 0)

    def test_a_belief_links_its_topic_by_name(self):
        for b in self.corpus.beliefs:
            k = self.corpus.topic_of(b)
            if not k: continue
            h = self.parent.html[b]
            self.assertIn(f'href="../t/{self.corpus.topic_href(k)}"', h, f'{self.corpus.key[b]} does not link its topic')
            self.assertIn(self.corpus.topics[k]['name'], htmlmod.unescape(h), f'{self.corpus.key[b]} prints the topic key instead of its name')

    def test_an_empty_section_is_left_off_and_its_form_is_under_add_to_this_page(self):
        """A section with nothing filed is not shown: no heading, no caption, no table of blanks and no sentence saying
        nothing is here (the owner, December 2026, of a line that read "Evidence Ledger: no findings cited yet":
        "Don't do this. Just hide fields that don't have findings yet."). The link that takes its first entry moves to
        Add to this page, so the section can still be started. One topic that has engagement entries is drawn with
        them taken away."""
        import render_site as RS
        k = next(k for k in self._filled() if 'The Engagement Landscape' in self._sections(self.pages[k]))
        rows = self.corpus.topic_rows.get(k, [])
        self.corpus.topic_rows[k] = [r for r in rows if r.get('section') != 'engagement']
        try:
            h = RS.render_topic(self.corpus, k, self.corpus.topics[k]['name'])
        finally:
            self.corpus.topic_rows[k] = rows
        self.assertNotIn('The Engagement Landscape', self._sections(h), f'topic {k}: a section with nothing filed is still drawn')
        self.assertNotIn('Nothing here yet', h)
        self.assertIn('Common Ground and Compromise', self._sections(h), 'taking one section away took another with it')
        i = h.find(f'>{RS.ADD_PARTS}</h2>'); j = h.find('>Contribute</h2>')
        self.assertGreater(i, -1, f'topic {k}: no Add to this page for the section that was left off'); self.assertGreater(j, i)
        self.assertIn('Add what engagement looks like', h[i:j], f'topic {k}: the section that was left off lost its form')
        self.assertNotIn('Add what engagement looks like', h[:i], f'topic {k}: the form of a section that is not shown is still where the section was')

    def test_the_metrics_count_the_rows_the_page_shows(self):
        """Evidence Depth counts the findings the topic's Evidence Ledger lists, so the two cannot disagree;
        Importance is the one the beliefs beneath compute (grey while nothing behind it is argued, left off when none lists
        an interest), never a typed or constant number; and each metric links to where it is defined."""
        import render_site as RS
        checked = with_importance = 0
        for k in self._filled():
            h = self.pages[k]
            beliefs = self.corpus.topic_beliefs(k)
            n = sum(len(self.corpus.specs[b]['evid']['for']) + len(self.corpus.specs[b]['evid']['against']) for b in beliefs)
            m = re.search(r'<div class="metrics">.*?</div>', h, re.S)
            self.assertEqual(bool(m), bool(beliefs), f'topic {k}: metrics of no belief, or beliefs with no metrics')
            if not m: continue
            m = m.group(0)
            said = f'{n} finding{"" if n == 1 else "s"} listed' if n else 'Evidence Depth'
            self.assertEqual(said in self._text(m), n > 0, f'topic {k}: Evidence Depth disagrees with its ledger')
            sourced = sum(bool((self.corpus.specs[d['id']].get('etype') or '').strip()) for b in beliefs for side in ('for', 'against') for d in self.corpus.specs[b]['evid'][side] if RS.is_page(d.get('id')))
            named = re.search(r'listed\s*, (\d+) with a source type named', self._text(m))
            self.assertEqual(int(named.group(1)) if named else 0, sourced, f'topic {k}: the findings with a source type are miscounted')
            both = sum(bool(self.corpus.specs[b]['args']['agree']) and bool(self.corpus.specs[b]['args']['disagree']) for b in beliefs)
            self.assertIn(f'({both} of {len(beliefs)} have reasons listed on both sides)', self._text(m), f'topic {k}: the beliefs argued both ways are miscounted')
            self.assertNotIn('method.html#formula', m)
            self.assertIn('lists.html#topics', m)
            checked += 1
            ti = RS.topic_importance(self.corpus, beliefs)
            shown = re.search(r'<a href="\.\./method\.html#importance">Importance</a>: (.*?)</p>', m, re.S)
            self.assertEqual(bool(shown), bool(ti), f'topic {k}: an Importance nothing stands behind, or none where a belief lists an interest')
            if not ti: continue
            self.assertTrue(shown.group(1).startswith(f'<strong>{RS.grey(ti[0], ti[1])}</strong>'), f'topic {k}: Importance is not the one computed')
            with_importance += 1
        self.assertGreater(checked, 0)
        self.assertGreater(with_importance, 0, 'no topic shows an Importance, so the computed one is not checked')

    def test_a_topic_page_carries_no_boilerplate_that_reads_the_same_everywhere(self):
        """Headings are words, the Key insight boxes are gone, the producer of a finding is printed once, and
        the parent topic in the breadcrumb is a link."""
        for k in self._filled():
            h = self.pages[k]
            self.assertNotRegex(h, r'<h2[^>]*>&#\d+;', f'topic {k}: a heading starts with a picture')
            self.assertNotIn('Key insight', h)
            self.assertNotIn('redundancy discount', h)
            self.assertNotIn('Compromise Candidates', h)
            i = h.find('The Evidence Ledger'); block = h[i:h.find('Best Objective Criteria', i)]
            self.assertNotRegex(block, r'<div class="src">([^<]+)</div><br><span class="sub">\1</span>', f'topic {k}: a producer is printed twice')
            parent = self.corpus.topics[k].get('parent')
            if parent:
                crumb = re.search(r'<p class="crumb">.*?</p>', h, re.S).group(0)
                self.assertIn(f'href="{self.corpus.topic_href(parent)}"', crumb, f'topic {k}: the parent topic is not linked')


class TestAContributorsWordsAreTheirOwn(unittest.TestCase):
    def test_only_a_filed_sentence_shown_whole_or_cut_short_may_hold_such_a_word(self):
        """The checks of the words the site says for itself pass over a contributor's sentence and nothing around
        it, so the site saying the same word beside that sentence is still caught."""
        class C:
            specs = {1: {}}
            def text(self, p): return 'A semantic web of parks would help cities.'
            standalone = text
        filed = filed_with(C(), 'semantic')
        def held(t):
            m = [m for m in re.finditer('semantic', t)][-1]
            return in_filed_words(t, m.start(), m.end(), filed)
        self.assertTrue(held('home a semantic web of parks would help cities. +0.25'))
        self.assertTrue(held('home a semantic web of\u2026 claim'))
        for said in ('the semantic score', 'a semantic web of parks would help cities. semantic distance', 'a semantic score of parks',
                     'a semantic readout'):
            self.assertFalse(held(said), said)


class TestThePagesSpeakPlainly(unittest.TestCase):
    """The site is for people deciding things, not for the people who built the engine. A heading like
    "What the corpus rests on" tells a reader the page was not written for them. The method page is the
    one place the engine is allowed to talk about itself in its own words, so it is exempt."""

    BANNED = ('corpus', 'readout', 'provenance', 'conformance', 'epistemic', 'damped', 'residual',
              'heuristic', 'semantic')

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        cls.corpus = cls.parent.c
        cls.pages, cls.keys = dict(cls.parent.html), set(cls.corpus.key.values())
        del cls.pages['method.html']
        for name in ('all', 'next', 'interests', 'media', 'topics', 'outline', 'vocab', 'types', 'costs', 'invest', 'bets', 'resolve',
                     'motives', 'gain', 'factors', 'contributors', 'reading'):
            with open(os.path.join(cls.parent.dir, name + '.html')) as fh: cls.pages[name + '.html'] = fh.read()
        # a list cut a hundred to a file (all, bets, interests, and any other): every later file of it is read as its first is
        listed = tuple(n[:-5] for n in cls.pages if isinstance(n, str) and n.endswith('.html')) + ('predictions',)
        for name in sorted(os.listdir(cls.parent.dir)):
            stem = name[:-5]
            if name.endswith('.html') and name not in cls.pages and (stem == 'predictions' or any(stem.startswith(l + '-') for l in listed)):
                with open(os.path.join(cls.parent.dir, name)) as fh: cls.pages[name] = fh.read()
        for k in cls.corpus.topics:
            with open(os.path.join(cls.parent.dir, 't', cls.corpus.topic_href(k))) as fh: cls.pages['t/' + k] = fh.read()

    @staticmethod
    def _visible(h):
        h = re.sub(r'<script\b[^>]*>.*?</script>', ' ', h, flags=re.S)
        h = re.sub(r'(title|aria-label)="[^"]*"', ' ', h)
        return re.sub(r'\s+', ' ', htmlmod.unescape(re.sub(r'<[^>]+>', ' ', h)))

    def _in_a_key(self, t, start, end):
        """A page's key is made from its claim's words, and its address and its line under How to cite show it."""
        while start and re.match('[a-z0-9-]', t[start - 1]): start -= 1
        return re.match('[a-z0-9-]*', t[start:]).group().strip('-') in self.keys

    def test_no_page_but_the_method_page_uses_engine_words(self):
        bad = []
        # A work's title is its author's words, not the site's, and keeps its name wherever it is cited, even
        # cut short in a list. Each exemption is a phrase from a real title, so a new one is a deliberate act.
        exempt = ('a semantic, syntactic',)
        filed = {w: filed_with(self.corpus, w) for w in self.BANNED}
        for key, h in self.pages.items():
            t = self._visible(h).lower()
            for phrase in exempt: t = t.replace(phrase, ' ')
            for w in self.BANNED:
                i = next((m.start() for m in re.finditer(w, t) if not in_filed_words(t, m.start(), m.end(), filed[w])
                          and not self._in_a_key(t, m.start(), m.end())), -1)
                if i >= 0:
                    name = key if isinstance(key, str) else self.corpus.key[key]
                    bad.append(f'{name}: {w!r} in "{t[max(0, i - 40):i + 40]}"')
        self.assertEqual(bad, [], 'engine words on reader-facing pages:\n  ' + '\n  '.join(bad[:12]))


    def test_the_sites_own_words_never_say_printed_for_what_a_page_shows(self):
        """The owner's word for it (December 2026): "Printed is weird." A page shows a number, lists a claim or gives a
        total. The word keeps two homes: the Reason Outline, where a printout is the plain-text file a page is written
        out as, and a work that has stayed in print. So this reads the words the three modules that write the pages hold,
        not the pages, where a claim about newspapers is entitled to say print."""
        import ast
        here = os.path.dirname(os.path.abspath(__file__))
        allowed = ('stayed in print', '@media print', 'a printout read back matches every row it was printed from')
        bad, read = [], 0
        for mod in ('render_site.py', 'method.py', 'reading.py'):
            with open(os.path.join(here, mod), encoding='utf-8') as fh: tree = ast.parse(fh.read())
            for top in tree.body:
                name = getattr(top, 'name', None) or (top.targets[0].id if isinstance(top, ast.Assign) and isinstance(top.targets[0], ast.Name) else '')
                if 'outline' in name.lower(): continue
                docs = {id(n.body[0].value) for n in ast.walk(top) if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.body
                        and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
                if isinstance(top, ast.Expr) and isinstance(top.value, ast.Constant): docs.add(id(top.value))
                for n in ast.walk(top):
                    if not (isinstance(n, ast.Constant) and isinstance(n.value, str)) or id(n) in docs: continue
                    read += 1
                    words = n.value
                    for phrase in allowed: words = words.replace(phrase, ' ')
                    m = re.search(r'.{0,50}\bprint(?:s|ed|ing)?\b.{0,30}', words, re.I | re.S)
                    if m: bad.append(f'{mod}:{n.lineno} {m.group(0)!r}')
        self.assertGreater(read, 2000, 'the words the pages are written from were not read')
        self.assertEqual(bad, [], 'a page shows, lists or gives; it does not print:\n  ' + '\n  '.join(bad[:12]))


class TestAClaimHasTwoWordings(unittest.TestCase):
    """A claim written as a row under its parent leans on that parent for half its meaning. Read on its own
    page it has to be a complete proposition, which is a different sentence. Both are stored, and the page a
    reader lands on has to show the one that matches where they are reading it."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        cls.html, cls.c, cls.dir = cls.parent.html, cls.parent.c, cls.parent.dir

    def _contextual(self):
        return [p for p in self.c.specs if self.c.contextual(p)]

    def test_the_corpus_exercises_the_rule(self):
        """A rule nothing in the corpus uses is a rule nothing is checking."""
        self.assertGreater(len(self._contextual()), 0,
                           'no page carries a standalone wording, so nothing below tests anything')

    def test_a_page_headlines_its_standalone_wording(self):
        for pid in self._contextual():
            h1 = re.search(r'<h1>(.*?)</h1>', self.html[pid], re.S)
            self.assertIsNotNone(h1, f'{self.c.key[pid]} has no h1')
            heading = re.sub(r'<button[^>]*class="hs".*?</button>', '', h1.group(1))   # the score shares the line
            heading = heading.split('<span class="votes">')[0]   # so do the vote links, at the end of it
            self.assertEqual(strip(heading).strip(), self.c.standalone(pid),
                             f'{self.c.key[pid]} headlines its in-context wording, which does not stand alone')

    def test_a_page_still_shows_how_it_reads_under_its_parent(self):
        """Dropping the short wording would leave a reader who arrived from the parent unable to tell they are
        on the same claim."""
        for pid in self._contextual():
            self.assertIn('class="wording"', self.html[pid],
                          f'{self.c.key[pid]} hides the wording its parent shows')
            self.assertIn(re.sub(r'\.$', '', self.c.text(pid)), readable(self.html[pid]),
                          f'{self.c.key[pid]} does not print its in-context wording anywhere')

    def test_the_parent_table_keeps_the_short_wording(self):
        """The standalone sentence repeats the parent's own claim back at it. Putting it in the parent's table
        would make every row restate the page it is on."""
        for pid in self._contextual():
            par = self.c.specs[pid].get('supports')
            if par not in self.html: continue
            self.assertIn(self.c.text(pid), readable(self.html[par]),
                          f'{self.c.key[pid]} does not appear in its parent table in its short form')

    def test_falling_back_is_the_common_case(self):
        """standalone is blank on most pages, and a blank must read as the in-context wording rather than as
        an empty heading."""
        blank = [p for p in self.c.specs
                 if not (self.c.specs[p].get('standalone') or '').strip()]
        self.assertGreater(len(blank), 0, 'every page carries a standalone wording, so the fallback is untested')
        for pid in blank:
            self.assertEqual(self.c.standalone(pid), self.c.text(pid),
                             f'{self.c.key[pid]} has no standalone wording and does not fall back')

    def test_the_json_beside_each_page_carries_both(self):
        import json
        for pid in self._contextual()[:5]:
            with open(os.path.join(self.dir, 'p', f'{self.c.key[pid]}.json')) as fh: d = json.load(fh)
            self.assertEqual(d['text'], self.c.text(pid), f'{self.c.key[pid]}.json lost its in-context wording')
            self.assertEqual(d['standalone'], self.c.standalone(pid), f'{self.c.key[pid]}.json lost its standalone wording')


class TestATableIsInTheOrderOfTheNumberItShows(unittest.TestCase):
    """Rule 8 on the live pages: a table that shows a Truth beside each claim has the highest first, and one that shows a Gap the widest, with
    what shows no number last. test_ranked.py files the lowest first in every table and holds each of them to it."""
    # what heads a table with an order of its own: the parts of the logical form as typed, the oldest record first, the helping argument that
    # limits the linkage first, the wording argued the same or reading most alike first, what a work moves, and what would change the answer
    OWN = {'Component claim', 'When', 'Holds Linkage to', 'Equivalence', 'Alike', 'Carried truth', 'Move'}

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        cls.html, cls.c = cls.parent.html, cls.parent.c

    @classmethod
    def ranks(cls, table):
        """The numbers a table goes by, one a line and None where the line shows none, or None for a table that goes by neither."""
        heads = [readable(x).strip() for x in re.findall(r'<th\b[^>]*>(.*?)</th>', table, re.S)]
        by = [x for x in ('Truth', 'Gap') if x in heads]
        if not by or cls.OWN & set(heads): return None
        lines = [re.findall(r'<td\b[^>]*>(.*?)</td>', x, re.S) for x in re.findall(r'<tr\b[^>]*>(.*?)</tr>', table, re.S)]
        said = [readable(x[heads.index(by[0])]).strip() for x in lines if x]
        return [float(x) if x else None for x in said]

    def test_every_table_puts_what_shows_no_number_last_and_the_highest_first(self):
        looked, varied, off = 0, 0, []
        for pid, h in self.html.items():
            if isinstance(pid, str): continue
            for table in re.findall(r'<table\b.*?</table>', h, re.S):
                got = self.ranks(table)
                if not got or len(got) < 2: continue
                looked += 1; varied += len(set(got)) > 1
                want = sorted((x for x in got if x is not None), reverse=True) + [x for x in got if x is None]
                if got != want: off.append((self.c.key[pid], got))
        self.assertEqual(off, [])
        self.assertGreater(looked, 500, 'hardly a table was looked at')
        self.assertGreater(varied, 10, 'no table shows two different numbers, so nothing here is tested')

    def test_the_reading_of_a_table_sees_one_that_is_out_of_order(self):
        table = ('<table><thead><tr><th scope="col">Claim</th><th scope="col" title="x">Truth</th></tr></thead><tbody><tr><td class="t">One</td><td class="n1">'
                 '<a href="a.html">0.05</a></td></tr><tr><td class="t">Two</td><td class="n1"></td></tr><tr><td>Three</td><td>0.95</td></tr></tbody></table>')
        self.assertEqual(self.ranks(table), [0.05, None, 0.95])
        self.assertIsNone(self.ranks(table.replace('Claim', 'Component claim')))
        self.assertIsNone(self.ranks(table.replace('Truth', 'Words')))


class TestNothingIsShownWhereNothingIsFiled(unittest.TestCase):
    """The owner, December 2026, of a line that read "Evidence Ledger: no findings cited yet": "Don't do this. Just hide fields
    that don't have findings yet." That was reported finished while 306 pages held a column with a heading and nothing under
    it and 2,700 a label with nothing after it, because the test read for the old sentences and not for the blanks. So this
    reads the blanks, on every page of the site: test_filled.py holds the rule itself on small tables."""
    # A table whose lines each open with a fixed label: the checks, a page's connections, and the scales of a topic page. A
    # line of any other table is an entry, and what nobody has filed for it stays blank in its cell.
    LABELLED = re.compile(r'class="[^"]*\b(?:check|conn)\b|<th\b[^>]*>(?:Position|To Hold Position|Claim Strength|Engagement Level|Rung / Branch)</th>')
    # a label, a figure's name or a fact's name with nothing between it and the end of what holds it
    NOTHING_AFTER = (re.compile(r'>([^<>:\u00b7]{2,60}):\s*(?:</(?:strong|b|em|i|span|small|abbr)>\s*)*</(?:p|td|div|li|dd)>'),
                     re.compile(r'<span class="f"[^>]*><span class="w"[^>]*>([^<]*)</span>\s*</span>'),
                     re.compile(r'\u00b7 ([^<\u00b7:]{2,40}):\s*(?:\u00b7|</)'))
    HEADS_THE_LINKS = 'Not here yet, and each takes a first entry'  # the Add links stand under it

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        cls.dir, cls.c = cls.parent.dir, cls.parent.c
        cls.columns, cls.lines, cls.labels, cls.read, cls.tables, cls.labelled = [], [], [], 0, 0, 0
        for folder, _, names in os.walk(cls.dir):
            if os.path.relpath(folder, cls.dir) == 'data': continue
            for fn in names:
                if not fn.endswith('.html'): continue
                with open(os.path.join(folder, fn), encoding='utf-8') as fh: h = fh.read()
                where = os.path.join(os.path.relpath(folder, cls.dir), fn); cls.read += 1
                for table in re.findall(r'<table\b.*?</table>', h, re.S):
                    cls.tables += '</thead>' in table
                    cls.columns += [(where, k) for k in cls.empty_columns(table)]
                    if cls.LABELLED.search(table):
                        cls.labelled += 1; cls.lines += [(where, k) for k in cls.bare_lines(table)]
                cls.labels += [(where, k) for k in cls.bare_labels(h) if not cls.parent.ends_in_theirs(k)]

    @staticmethod
    def said(cell): return readable(cell).strip() or ('a picture' if re.search(r'<(?:img|svg|input|button|select)\b', cell) else '')

    @classmethod
    def laid(cls, rows):
        """What each line says in each column, as {column: (words, how many columns they run across)}."""
        out, down = [], {}
        for row in rows:
            line, at, now = {}, 0, dict(down)
            for attrs, cell in re.findall(r'<t[dh]\b([^>]*)>(.*?)</t[dh]>', row, re.S):
                while now.get(at): at += 1
                wide, deep = (int(m.group(1)) if (m := re.search(what + r'="?(\d+)', attrs)) else 1 for what in ('colspan', 'rowspan'))
                for k in range(at, at + wide): line[k] = (cls.said(cell), wide); now[k] = deep
                at += wide
            down = {k: n - 1 for k, n in now.items() if n > 1}
            out.append(line)
        return out

    @classmethod
    def empty_columns(cls, table):
        """The headings of a table with nothing under them on any line but what says that the numbers do not add."""
        table = re.sub(r'<(t[dh]) hidden\b[^>]*>.*?</\1>', '', table, flags=re.S)
        head, end, body = table.partition('</thead>')
        if not end or not re.search(r'>(?:\s|&nbsp;)*</td>|mixed units', body): return []
        top, lines = (cls.laid(re.findall(r'<tr\b[^>]*>(.*?)</tr>', part, re.S)) for part in (head, body))
        out = []
        for k in sorted({k for line in top for k in line}):
            named = [line[k][0] for line in top if k in line and line[k][0]]
            alone = [line[k][0] for line in lines if k in line and line[k][1] == 1]
            if named and alone and not any(w not in ('', 'mixed units') for w in alone): out.append(named[-1])
        return out

    @classmethod
    def bare_lines(cls, table):
        """The label of each line that has nothing after it."""
        out = []
        for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>', table.partition('</thead>')[2] or table, re.S):
            cells = [cls.said(cell) for attrs, cell in re.findall(r'<t[dh]\b([^>]*)>(.*?)</t[dh]>', row, re.S) if 'class="rk"' not in attrs]
            if len(cells) > 1 and sum(map(bool, cells)) == 1: out.append(next(filter(None, cells)))
        return out

    @classmethod
    def bare_labels(cls, h): return [w.strip() for pattern in cls.NOTHING_AFTER for w in pattern.findall(h) if w != cls.HEADS_THE_LINKS]

    def test_no_column_has_a_heading_and_nothing_under_it(self):
        self.assertGreater(self.read, len(self.c.specs), 'the pages were not read')
        self.assertGreater(self.tables, self.read, 'hardly a table was read')
        self.assertEqual(self.columns, [])

    def test_no_line_has_a_label_and_nothing_after_it(self):
        self.assertGreater(self.labelled, 1000, 'hardly a table of labels was read')
        self.assertEqual(self.lines, [])

    def test_no_label_or_figure_is_named_with_nothing_after_it(self): self.assertEqual(self.labels, [])

    def test_the_reading_sees_each_kind_of_blank(self):
        table = lambda head, *rows, cls='plain': (f'<table class="{cls}"><thead><tr>' + ''.join(f'<th scope="col">{x}</th>' for x in head) + '</tr></thead><tbody>'
                                                  + ''.join('<tr>' + ''.join(x if x.startswith('<td') else f'<td>{x}</td>' for x in r) + '</tr>' for r in rows) + '</tbody></table>')
        self.assertEqual(self.empty_columns(table(['Claim', 'Bias', 'Tone'], ['Bids', '', '<b> </b>'], ['Votes', '&nbsp;', 'Calm'])), ['Bias'])
        self.assertEqual(self.empty_columns(table(['Claim', 'Net'], ['Bids', 'mixed units'], ['Votes', ''])), ['Net'])
        self.assertEqual(self.empty_columns(table(['Claim', 'Net'], ['Bids', 'mixed units'], ['Votes', '+4'])), [])
        self.assertEqual(self.empty_columns(table(['Claim', 'Mark'], ['Bids', '<img src="a.png">'], ['Votes', ''])), [])
        self.assertEqual(self.empty_columns(table(['Claim', 'Truth'], ['Bids', '<td hidden></td>'], ['Votes', '<td hidden></td>']).replace('<th scope="col">Truth', '<th hidden scope="col">Truth')), [])
        two = ('<table><thead><tr><th rowspan="2">Page</th><th colspan="2">Truth</th><th rowspan="2">Engagement</th></tr><tr><th>Total</th><th>Verification</th></tr></thead>'
               '<tbody><tr><td>Bids</td><td>0.50</td><td></td><td>4</td></tr></tbody></table>')
        self.assertEqual(self.empty_columns(two), ['Verification'])
        self.assertEqual(self.empty_columns(two.replace('<td>0.50</td><td></td>', '<td colspan="2"></td>')), [], 'a cell across two columns stands in neither alone')
        checks = '<table class="plain check"><tbody><tr><td class="rk">1</td><td class="lab">Exact wording</td><td>Bids</td></tr><tr><td class="rk">2</td><td class="lab">Latest reading</td><td></td></tr></tbody></table>'
        self.assertTrue(self.LABELLED.search(checks)); self.assertEqual(self.bare_lines(checks), ['Latest reading'])
        scale = table(['Position', 'Truth', 'Media'], ['+100%', '', ''], ['0%', '0.50', ''], cls='tpl')
        self.assertTrue(self.LABELLED.search(scale)); self.assertEqual(self.bare_lines(scale), ['+100%'])
        self.assertIsNone(self.LABELLED.search(table(['Claim', 'Truth'], ['Bids', ''])))
        for blank in ('<p><strong>Core split:</strong></p>', '<div class="src">Core split: </div>', '<span class="f"><span class="w">Core split</span> </span>',
                      '<div>Law \u00b7 Core split: \u00b7 2026</div>', '<div>Law \u00b7 Core split:</div>', '<td>Canopy<br><span class="sub">Core split:</span></td>',
                      '<td>Canopy<br>Core split: </td>'):
            self.assertEqual(self.bare_labels(blank), ['Core split'], blank)
        for full in ('<p><strong>Core split:</strong> who pays</p>', '<div>Core split: <a href="x">who pays</a></div>', '<span class="f"><span class="w">Truth</span> <b>0.50</b></span>',
                     '<td><strong>Core split:</strong><br>1. who pays</td>', f'<p class="fine">{self.HEADS_THE_LINKS}:</p>'):
            self.assertEqual(self.bare_labels(full), [], full)


class TestNoTableIsWiderThanWhatHoldsIt(unittest.TestCase):
    """A table in a `.sides` grid gets half the page. The Interests table had three free-flowing columns in
    that half, the interest itself plus Measured-by plus Value, and scrolled sideways: two of its columns sat
    behind a horizontal gesture nobody makes, so for most readers they did not exist.

    Column count is the wrong measure, because the scored tables constrain every numeric cell to 3.7em and
    nowrap, so eight of those fit where three sentences do not. What overflows is free-flowing text, which is
    the `t` and `u` cells. One of those fits in half a page. Two do not, so the tables with a row of figures
    (reasons, findings, predictions, costs and benefits, interests, works) print them on a line under each
    row's text (factor_line, figure_line), and a short table keeps one narrow column of its truth.
    """

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        cls.html, cls.c = cls.parent.html, cls.parent.c

    @staticmethod
    def _flexible(table):
        """Free-flowing columns, read off the widest body row: cells the stylesheet does not pin."""
        rows = re.findall(r'<tr>(.*?)</tr>', table, re.S)
        return max((len(re.findall(r'<td class="[tu]"', r)) for r in rows), default=0)

    @staticmethod
    def _tables(block):
        return re.findall(r'<table\b.*?</table>', block, re.S)

    @staticmethod
    def _blocks(h, cls):
        """The div's own contents, found by balancing tags. A lookahead for the next section instead ran past
        the closing tag and swept in whatever followed, which is how this test first reported a scrolling
        table that was not in a column at all."""
        out, open_tag, i = [], f'<div class="{cls}">', 0
        while True:
            j = h.find(open_tag, i)
            if j < 0: return out
            k, depth = j + len(open_tag), 1
            for m in re.finditer(r'<(/?)div\b', h[k:]):
                depth += -1 if m.group(1) else 1
                if depth == 0:
                    out.append(h[k:k + m.start()]); i = k + m.end(); break
            else:
                return out

    def test_a_side_by_side_table_has_at_most_one_free_flowing_column(self):
        checked = 0
        for pid, h in self.html.items():
            if isinstance(pid, str): continue
            for block in self._blocks(h, 'sides'):
                for t in self._tables(block):
                    n = self._flexible(t)
                    checked += 1
                    self.assertLessEqual(n, 1,
                                         f'{self.c.key[pid]} puts a table with {n} free-flowing columns in a '
                                         'half-width column, which scrolls sideways; put the second on a line under '
                                         'the row\'s text, as figure_line does')
        self.assertGreater(checked, 0, 'no side-by-side tables were found, so nothing here was checked')

    def test_the_limit_sees_a_wide_table_and_the_tables_that_were_wide(self):
        """The control. Four sections used to lay their sides one above the other because their tables were too wide
        for half a page; they now sit side by side like every other pair, so no wide table is left on the site to
        prove the limit above can fail. This checks the measure itself, and that the four are among the tables it
        reads."""
        self.assertEqual(self._flexible('<table class="scored"><tbody><tr><td class="t">A need</td><td>0.50</td>'
                                        '<td class="u">A value it serves</td></tr></tbody></table>'), 2)
        self.assertEqual(self._flexible('<table class="scored flat"><tbody><tr><td class="rk">1</td><td class="t">A need'
                                        '<div class="fx">Validity 0.50</div></td></tr></tbody></table>'), 1)
        found = set()
        for pid, h in self.html.items():
            if isinstance(pid, str): continue
            for section, left in (('Evidence Ledger', 'Supporting'), ('Cost-Benefit Analysis', 'Potential Benefits'),
                                  ('Interests, Not Positions', 'Supporters'), ('Media Resources', 'Supporting')):
                i = h.find(f'<span>{section}</span>')
                if i >= 0 and f'<div class="sides"><div class="side agree"><h3>{left}</h3>' in h[i:h.find('</section>', i)]:
                    found.add(section)
        self.assertEqual(found, {'Evidence Ledger', 'Cost-Benefit Analysis', 'Interests, Not Positions', 'Media Resources'},
                         'a section that used to be too wide for two sides was not found as a pair with its side for on the left')

    # Every pair on a belief or claim page: the section of the tables its rows are filed under, a pattern for where the
    # pair starts on the page, and the headings of the side for and the side against, in the owner's words from his
    # template of 2026-03-30 where he named them. A sub-heading may carry an id (assumptions, values), so it is matched
    # by its words, not by a literal opening tag; the parts of Resolution are a level below its own heading.
    PAIRS = {
        'argument': (re.escape('<span>Argument Trees</span>'), 'Reasons to agree', 'Reasons to disagree'),
        'evidence': (re.escape('<span>Evidence Ledger</span>'), 'Supporting', 'Weakening'),
        'falsify': (re.escape('<span>Falsifiability Test</span>'), 'Evidence that would strengthen', 'Evidence that would weaken'),
        'prediction': (re.escape('<span>Testable Predictions</span>'), 'Follows if the belief is true', 'Follows if the belief is false'),
        'assumption': (r'<h3\b[^>]*>Foundational Assumptions</h3>', 'Required to Accept This Belief', 'Required to Reject This Belief'),
        'cba': (re.escape('<span>Cost-Benefit Analysis</span>'), 'Potential Benefits', 'Potential Costs'),
        'interest': (r'<h3\b[^>]*>Interests and Motivations</h3>', 'Supporters', 'Opponents'),
        'motive': (r'<h3\b[^>]*>Advertised vs\. Actual Motivations</h3>', 'Supporters', 'Opponents'),
        'alternative': (r'<h4\b[^>]*>Best Alternative to a Negotiated Agreement</h4>', 'Supporters', 'Opponents'),
        'obstacle': (r'<h4\b[^>]*>Primary Obstacles to Resolution</h4>', 'For supporters', 'For opponents'),
        'bias': (r'<h4\b[^>]*>Biases</h4>', 'Affecting Supporters', 'Affecting Opponents'),
        'media': (re.escape('<span>Media Resources</span>'), 'Supporting', 'Weakening'),
        'law': (re.escape('<span>Legal Framework</span>'), 'Supporting Laws', 'Contradicting Laws'),
        'upstream': (r'<h3\b[^>]*>Upstream \(More General\)</h3>', 'Support', 'Oppose'),
        'downstream': (r'<h3\b[^>]*>Downstream \(More Specific\)</h3>', 'Support', 'Oppose'),
        'person': (re.escape('<span>People on the Record</span>'), 'On record agreeing', 'On record disagreeing'),
    }

    # the same three on a claim page, where they are the parts of Is it true?, a level below its heading
    HALVES = {
        'argument': (r'<h3\b[^>]*id="reasons"', 'Reasons to agree', 'Reasons to disagree'),
        'evidence': (r'<h3\b[^>]*id="evidence"', 'Supporting', 'Weakening'),
        'prediction': (r'<h4\b[^>]*id="predictions"', 'Follows if the claim is true', 'Follows if the claim is false'),
    }

    @staticmethod
    def _div(h, k):
        """The div that opens at h[k], whole, found by balancing div tags."""
        depth = 0
        for m in re.finditer(r'<(/?)div\b[^>]*>', h[k:]):
            depth += -1 if m.group(1) else 1
            if depth == 0: return h[k:k + m.end()]
        return None

    @staticmethod
    def _pair(h, start):
        """The two sides of the first two-sided grid after the pattern `start` and inside its section, or None."""
        div = TestNoTableIsWiderThanWhatHoldsIt._div
        m = re.search(start, h)
        if not m: return None
        i = m.start()
        j, end = h.find('<div class="sides">', i), h.find('</section>', i)
        if j < 0 or 0 <= end < j: return None
        k = j + len('<div class="sides">')
        left = div(h, k)
        right = div(h, k + len(left)) if left else None
        return (left, right) if left and right else None

    def test_everything_for_sits_left_and_everything_against_right(self):
        """The owner's direction: the side for a claim on the left and the side against it on the right, in every
        section. A grid lays its children out in the order they are written, so each pair is one `.sides` grid with
        the side for written first; the grid stacks the two only where a screen cannot give each 540 pixels.

        Counting the side markup alone could not tell which side a page wrote first, because two_sided() calls
        whatever it is handed first the side for: costs written under Benefits passed. So every row the tables file
        for a claim must print in the left side of its section's pair, under that side's heading, and every row
        filed against it in the right."""
        pairs = 0
        for pid, h in self.html.items():
            name = pid if isinstance(pid, str) else self.c.key[pid]
            self.assertNotIn('class="stack"', h, f'{name} lays a pair out one above the other on every screen')
            n = h.count('<div class="side agree">')
            self.assertEqual(len(re.findall(r'<div class="sides(?: even)?"><div class="side agree">', h)), n, f'{name} has a side for that does not open a two-sided grid')
            self.assertEqual(h.count('<div class="side disagree">'), n, f'{name} has a side for with no side against beside it')
            pairs += n
        self.assertGreater(pairs, 0, 'no pair was found on the site, so nothing here was checked')
        import render_site as RS
        found = dict.fromkeys(self.PAIRS, 0)
        for e in self.c.norm_edges:
            pid, sec, side = e['page_id'], e['section'], e.get('side')
            if sec not in self.PAIRS or side not in ('agree', 'disagree') or not RS.is_page(e.get('claim_id')): continue
            if self.c.kind(pid) not in ('belief', 'claim'): continue
            start, for_head, against_head = self.PAIRS[sec]
            claim = self.c.kind(pid) == 'claim' and sec in self.HALVES
            if claim: start, for_head, against_head = self.HALVES[sec]
            if sec == 'person':
                # the section holds two pairs once a dated earliest record is filed, each found by its own heading
                rows = self.c.specs[pid]['people_for' if side == 'agree' else 'people_against']
                if next(d for d in rows if d.get('id') == e['claim_id']).get('earliest'):
                    for_head, against_head = 'Earliest found agreeing', 'Earliest found disagreeing'
                start = (re.escape(f'<div class="sides"><div class="side agree"><h3>{for_head}</h3>') + '|'
                         + re.escape(f'<div class="sides"><div class="side agree"></div><div class="side disagree"><h3>{against_head}</h3>'))
            where = f'{self.c.key[pid]} ({sec})'
            pair = self._pair(self.html[pid], start)
            self.assertIsNotNone(pair, f'{where} files rows on a side but prints no two-sided pair for them')
            left, right = pair
            # a pair under an h4 (the parts of Resolution) heads its sides a level below it, at h5
            lv = 5 if start.startswith('<h4') else 4 if claim and sec != 'prediction' else 5 if claim else 3
            # a side with nothing on it, not so much as an Add link, has no heading either
            for half, on, head in ((left, 'agree', for_head), (right, 'disagree', against_head)):
                empty = f'<div class="side {on}"></div>'
                self.assertTrue(half == empty or half.startswith(f'{empty[:-6]}<h{lv}>{head}</h{lv}><'), f'{where} does not head its {on} side {head}, or heads a side with nothing on it')
            row = f'<td class="t"><a href="{self.c.href(e["claim_id"])}"'
            self.assertIn(row, left if side == 'agree' else right,
                          f'{where}: {self.c.key[e["claim_id"]]} is filed {side} but is not a row of the '
                          f'{"left" if side == "agree" else "right"} side')
            found[sec] += 1
        for sec in ('argument', 'evidence', 'cba', 'interest', 'media'):
            self.assertGreater(found[sec], 0, f'no row of the {sec} pair was read, so its sides were not checked')

    def test_a_criterions_two_readings_put_strengthen_on_the_left(self):
        """The same direction inside a criterion's cell: the reading that would strengthen the belief beside the one
        that would weaken it, strengthen first, in a grid of their own narrow enough for both to fit the cell."""
        import render_site as RS
        rule = re.search(r'\n\.reads\{([^}]*)\}', RS.CSS)
        self.assertTrue(rule and 'display:grid' in rule.group(1) and re.search(r'repeat\(auto-fit,minmax\(min\(100%,\d+px\),1fr\)\)', rule.group(1)),
                        'the readings are no longer a grid that puts the two beside each other where they fit')
        grids = 0
        for pid, h in self.html.items():
            if isinstance(pid, str): continue
            for m in re.finditer(r'<div class="reads">', h):
                inner = self._div(h, m.start())[len('<div class="reads">'):-len('</div>')]
                halves, k = [], 0
                while k < len(inner):
                    d = self._div(inner, k); halves.append(d); k += len(d)
                where = self.c.key[pid]
                self.assertEqual(len(halves), 2, f'{where}: a criterion\'s readings are not two halves')
                self.assertTrue(halves[0] == '<div></div>' or halves[0].startswith('<div class="src side-agree">A reading that would strengthen'),
                                f'{where}: the left half of a criterion\'s readings is not the one that would strengthen the belief')
                self.assertTrue(halves[1] == '<div></div>' or halves[1].startswith('<div class="src side-disagree">A reading that would weaken'),
                                f'{where}: the right half of a criterion\'s readings is not the one that would weaken it')
                self.assertNotEqual(halves, ['<div></div>', '<div></div>'], f'{where}: a criterion prints an empty pair of readings')
                grids += 1
        self.assertGreater(grids, 0, 'no criterion\'s readings were found, so nothing here was checked')

    def test_a_long_figure_wraps_rather_than_pushing_its_table_past_the_screen(self):
        """A figure line keeps each label beside its number, but a figure of several words (a range, or an expected
        value followed by its range) may break at its spaces. Kept on one line, "Expected value 50,000,000
        (42,500,000 to 58,000,000)" was 311 pixels wide, wider than a side on a 360-pixel phone, and pushed its
        table and the page sideways. The line still breaks between whole figures first, so nothing moves where
        each fits."""
        import render_site as RS
        self.assertIn('.fx .f{white-space:nowrap}', RS.CSS, 'a label may break away from its number')
        self.assertIn('.fx .f .n,.fx .f .u{white-space:normal}', RS.CSS, 'a figure of several words cannot break, so a long range runs past a phone\'s screen')

    def test_two_sides_fit_beside_each_other_on_a_full_width_page(self):
        """The reasons to agree go on the left and the reasons to disagree on the right. The stylesheet once asked
        for 720 pixels a side on a page whose content is 1,140 wide, so two sides needed 1,456 and never got it:
        every two-sided section on the site stacked on every screen, and nothing failed, because a grid that never
        forms a second column is still a valid grid.

        The floor is the other half of the same number. The factors used to be six columns, and that table could
        not be laid out narrower than 534 pixels. They now ride on a line under each row, so the floor is what the
        widest of those lines needs to stay on one line in letters beside its rank: measured in a browser over the
        longest pages, 346 pixels for a reason and 450 for a prediction, while its line also carried Confidence, a
        contribution and At stake. A belief's lines now end with what each weighs instead, which measured narrower for
        a reason and a prediction and within a few pixels for a finding, so 450 still covers the widest."""
        import render_site as RS
        side = re.search(r'\.sides\{display:grid;grid-template-columns:repeat\(auto-fit,minmax\(min\(100%,(\d+)px\),1fr\)\);gap:(\d+)px\}', RS.CSS)
        page = re.search(r'\nmain\{max-width:(\d+)px;[^}]*padding-inline:(\d+)px\}', RS.CSS)
        self.assertTrue(side and page, 'the stylesheet no longer states a side or the page width where this test reads them')
        each, gap = int(side.group(1)), int(side.group(2))
        room = int(page.group(1)) - 2 * int(page.group(2))
        self.assertLessEqual(2 * each + gap, room, f'two sides need {2 * each + gap}px and a page holds {room}px, so they can never sit side by side')
        self.assertGreaterEqual(each, 450, f'a side may be as narrow as {each}px, and a prediction\'s factor line needs 450')
        # A media rule that forces one column must stop short of the window where two sides first fit, or it stacks
        # pairs that have the room to sit side by side.
        window = 2 * each + gap + 2 * int(page.group(2))
        forced = []
        for m in re.finditer(r'@media \(max-width:(\d+)px\)\{', RS.CSS):
            depth, k = 1, m.end()
            while depth and k < len(RS.CSS):
                depth += {'{': 1, '}': -1}.get(RS.CSS[k], 0); k += 1
            if re.search(r'[{}]\.sides\{grid-template-columns:1fr', '{' + RS.CSS[m.end():k]): forced.append(int(m.group(1)))
        self.assertTrue(forced, 'the stylesheet no longer says where a pair goes to one column, where this test reads it')
        for w in forced:
            self.assertLess(w, window, f'pairs are forced into one column up to {w}px, but two sides fit from {window}px')

    def test_the_reasons_to_agree_come_first_so_they_sit_on_the_left(self):
        """A grid lays its children out in the order they are written, so the left column is whichever side the
        page writes first."""
        checked = 0
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) not in ('belief', 'claim'): continue
            mine = [b for b in self._blocks(h, 'sides') if re.match(r'<div class="side agree"><h[34]>Reasons to agree</h', b)]
            self.assertEqual(len(mine), 1, f'{self.c.key[pid]} does not open its two-sided reasons with the reasons to agree')
            self.assertRegex(mine[0], r'<div class="side disagree"><h[34]>Reasons to disagree</h',
                          f'{self.c.key[pid]} does not put the reasons to disagree beside the reasons to agree')
            checked += 1
        self.assertGreater(checked, 0, 'no belief or claim page was found, so nothing here was checked')

    def test_a_folded_table_keeps_its_toggle_under_it(self):
        """Two tables side by side start level only if nothing sits above one of them that the other lacks. The
        note that a table is folded used to sit above it, so the side with six rows began a line lower than the
        side with five."""
        folded = 0
        for pid, h in self.html.items():
            if isinstance(pid, str): continue
            for m in re.finditer(r'<input\b[^>]*class="xt"[^>]*aria-controls="([^"]+)"[^>]*>', h):
                folded += 1
                before = h[:m.start()]
                self.assertTrue(before.endswith('</table>'), f'{self.c.key[pid]}: the toggle for {m.group(1)} does not follow a table')
                self.assertIn(f'<table id="{m.group(1)}"', before[before.rfind('<table'):],
                              f'{self.c.key[pid]}: the toggle for {m.group(1)} follows some other table')
        self.assertGreater(folded, 0, 'no table on the site is folded, so nothing here was checked')

    def test_every_table_keeps_its_thead(self):
        """`ths()` added scope= to header cells with a pattern that also matched `<thead>`, rewriting it to
        `<th scope="col"ead>`. Every table on the site shipped with its header row loose in an implicit tbody
        and no thead anywhere, which is exactly the header-to-cell association that function exists to
        establish, and which the mobile column labels read at runtime. The attribute it adds was present and
        correct on every header cell, so the accessibility test that looked for it passed throughout."""
        for pid, h in self.html.items():
            self.assertNotIn('scope="col"ead', h, f'{pid} has a mangled thead')
            for t in re.findall(r'<table\b.*?</table>', h, re.S):
                if '<th ' not in t and '<th>' not in t: continue
                self.assertIn('<thead>', t, f'{pid} has a table with header cells and no thead')

class TestTheBeliefPageFollowsTheTemplate(unittest.TestCase):
    """The pieces of templates/belief-analysis-template.html that the built page has to carry: the top rows
    shown and the rest collapsed, the invitation under the heading, the breadcrumb through the topic, what each
    finding bears on, predictions apart from falsifiability, the sibling beliefs, and the named gaps."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        cls.html, cls.c = cls.parent.html, cls.parent.c
        cls.beliefs = [b for b in cls.c.beliefs]

    def _text(self, h): return re.sub(r'\s+', ' ', htmlmod.unescape(re.sub(r'<[^>]+>', ' ', h)))

    def test_ranked_tables_show_five_rows_and_keep_the_rest(self):
        """Rule 8. The rows past the fifth are still in the HTML, marked, behind a real form control; a reader
        without a script, or printing, gets all of them."""
        folded = 0
        for pid, h in self.html.items():
            if isinstance(pid, str): continue
            for m in re.finditer(r'<input type="checkbox" class="xt" id="(x\d+)"[^>]*><label class="xl" for="\1">Top 5 of (\d+) shown', h):
                n = int(m.group(2)); folded += 1
                # the toggle sits under the table it folds, so that table is the one that ends where it starts
                table = h[h.rfind('<table', 0, m.start()):m.start()]
                opening = table[:table.find('>') + 1]
                self.assertIn(f'id="t{m.group(1)}"', opening, f'{pid}: the toggle {m.group(1)} is not under its own table')
                self.assertNotIn('engine', opening, f'{pid} folded its derivation table')
                rows = re.findall(r'<tr\b[^>]*>', table[table.find('<tbody>'):])
                self.assertEqual(len(rows), n, f'{pid}: the label says {n} rows and the table has {len(rows)}')
                self.assertEqual(sum(1 for r in rows if 'xtra' in r), n - 5, f'{pid}: the wrong number of rows is folded')
        self.assertGreater(folded, 0, 'no table on the site has more than five rows, so folding is untested')

    def test_there_is_no_box_under_the_heading(self):
        """The owner's direction, December 2026. First, of the same two sentences the box printed on every page: "I don't
        know why you have all these stupid things. I never said any of it." Then, of every paragraph written for one
        page: "I don't want essays written for each page... Remove all commentary, intros, outros like this from every
        page on the site and remember never to put them back." So the hook, question and ask once typed for a belief
        are gone with the box that held them."""
        for b in self.beliefs:
            self.assertNotIn('class="invite"', self.html[b], f'{self.c.key[b]} has a box under its heading')
            self.assertRegex(self.html[b], r'</h1>\s*<(?:p class="(?:meta|due|wording)"|div class="rate"|nav\b|p class="views")', f'{self.c.key[b]}: something sits between the heading and the line under it')
        for b in self.beliefs:
            self.assertNotIn('column for you', self.html[b], f'{self.c.key[b]} still prints the line every page carried')
            self.assertNotIn('class="promise"', self.html[b], f'{self.c.key[b]} still prints the promise every page carried')

    def test_the_breadcrumb_runs_through_the_topic(self):
        for b in self.beliefs:
            tk = self.c.topic_of(b)
            if not tk: continue
            crumb = re.search(r'<p class="crumb">.*?</p>', self.html[b], re.S).group(0)
            self.assertIn('topics.html', crumb, f'{self.c.key[b]}: the crumb does not pass through Topics')
            self.assertIn(f'../t/{self.c.topic_href(tk)}', crumb, f'{self.c.key[b]}: the crumb does not name its topic')

    def test_the_ledger_says_what_each_finding_bears_on(self):
        seen = 0
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) not in ('belief', 'claim'): continue
            for row in re.findall(r'<td class="t">(.*?)</td>', sec_block(h, 'Evidence Ledger'), re.S):
                self.assertIn('<div class="src">Bears on: ', row, f'{self.c.key[pid]}: a finding does not say what it bears on')
                seen += 1
        self.assertGreater(seen, 0)

    def test_predictions_and_falsifiability_are_separate_sections(self):
        seen = 0
        for b in self.beliefs:
            t = self._text(self.html[b]); sp = self.c.specs[b]
            self.assertNotIn('If the belief is true, we should observe', t, f'{self.c.key[b]} still merges the two sections')
            if sp.get('pred_true') or sp.get('pred_false'):
                self.assertIn('Testable Predictions', t, self.c.key[b]); seen += 1
        self.assertGreater(seen, 0, 'no belief checked has a prediction, so the section is untested')

    def test_a_belief_lists_its_siblings_and_itself_unlinked(self):
        for b in self.beliefs:
            tk = self.c.topic_of(b)
            if not tk or len(self.c.topic_beliefs(tk)) < 2: continue
            h = self.html[b]
            i = h.find('Related Beliefs'); self.assertGreater(i, 0, f'{self.c.key[b]} has no Related Beliefs')
            block = h[i:h.find('</section>', i)]
            for sib in self.c.topic_beliefs(tk):
                if sib == b: self.assertNotIn(self.c.href(sib), block, 'the page links itself')
                else: self.assertIn(self.c.href(sib), block, f'{self.c.key[b]} does not list {self.c.key[sib]}')

    def test_what_this_page_needs_names_where_each_gap_goes(self):
        """The table lists only gaps that point at something the page already holds (its strongest unanswered reason, a
        reason with no source filed for it or beneath it, a criterion nobody has read). A part with nothing filed is not a line of it
        (the owner, December 2026: hide what has nothing), so a belief with no such gap has no such table."""
        import render_site as RS
        read = 0
        for b in self.beliefs:
            h = self.html[b]
            i = h.find('What this page needs right now')
            H = RS.Html(self.c); H.pid = b
            gaps = RS.page_gaps(H, self.c, b)
            self.assertEqual(i > 0, bool(gaps), f'{self.c.key[b]}: the table of gaps is shown with none to name, or left off with some')
            for said in ('A first reason to', 'that bears on this claim directly', 'A measurement both sides would accept'):
                self.assertNotIn(said, h, f'{self.c.key[b]} lists a part with nothing filed as a gap')
            if i < 0: continue
            read += 1
            block = h[i:h.find('</section>', i)]
            rows = re.findall(r'<tr><td class="rk">\d+</td>', block)
            self.assertTrue(1 <= len(rows) <= 3)
            # a form, or Contribute, whose issue link takes what no form does (a criterion's reading)
            wheres = re.findall(r'<td class="u"><a href="#(add-[a-z-]+|contribute)">([^<]*)</a></td>', block)
            headings = {readable(x).split(' (')[0] for x in re.findall(r'<h[1-6]\b[^>]*>(?:<span>)?(.*?)(?:</span>.*?)?</h[1-6]>', h, re.S)}
            self.assertEqual(len(wheres), len(rows), f'{self.c.key[b]}: a gap does not link the form it goes in')
            for anchor, where in wheres:
                self.assertTrue(where.strip(), 'a gap has no place to go')
                place = readable(where)
                self.assertTrue(any(place == x or place.startswith(x + ', ') for x in headings), f'{self.c.key[b]}: a gap is said to go under {place}, which is no heading of the page')
                if anchor == 'contribute': self.assertEqual(where, 'Contribute', f'{self.c.key[b]}: a gap links Contribute in other words')
                self.assertIn(f'id="{anchor}"', h, f'{self.c.key[b]}: the gap points at #{anchor}, which is not on the page')
        self.assertGreater(read, len(self.beliefs) // 2, 'too few beliefs name a gap for this to have read the table')


    def test_a_reason_rests_on_argument_alone_only_when_nothing_beneath_it_names_a_source(self):
        """Seven in ten of the pages with this line named a reason that had a source: the list looked only for findings
        on the reason's own page. The first repair looked at the reason and its own page and no further, so 36 pages
        still asked for a study of a claim with a sourced answer filed under it. This reads the tables' own rows, all the
        way down, and not the rule it holds: a page carries the line when one of its reasons has nothing sourced
        beneath it, names one of those, and carries it for no other."""
        import csv, render_site as RS
        with open(os.path.join(HERE, 'content', 'pages.csv'), encoding='utf-8', newline='') as fh: page = {p['key']: p for p in csv.DictReader(fh)}
        rows = {}
        with open(os.path.join(HERE, 'content', 'edges.csv'), encoding='utf-8', newline='') as fh:
            for e in csv.DictReader(fh):
                if e['section'] in ('argument', 'evidence'): rows.setdefault(e['page'], []).append(e)
        def named(e, above=()):
            if e['section'] == 'evidence' or e['source'].strip() or re.search(r'(?:^|\|)\s*url:\s*\S', e['extra']): return True
            k = e['claim']
            if k not in page or k in above: return False
            return bool(page[k]['etype'].strip()) or any(named(r, (*above, k)) for r in rows.get(k, ()))
        with_line = without = 0
        for p in self.c.specs:
            if self.c.kind(p) not in ('belief', 'claim'): continue
            H = RS.Html(self.c); H.pid = p
            said = [g for g, *_ in RS.page_gaps(H, self.c, p) if 'rests on argument alone' in g]
            key = self.c.key[p]
            bare = [e['claim'] for e in rows.get(key, ()) if e['section'] == 'argument' and e['claim'] in page and not named(e)]
            self.assertEqual(len(said), 1 if bare else 0, f'{key}: {said} against the reasons with nothing sourced beneath them, {bare}')
            if not bare: without += 1; continue
            with_line += 1
            self.assertTrue(any(f'href="{k}.html"' in said[0] for k in bare), f'{key}: {said[0]} names none of {bare}')
        self.assertGreater(with_line, 50, 'too few pages carry the line for this to have read it')
        self.assertGreater(without, 50, 'every page carries the line, so this has not seen one left off')


class TestNothingIsSaidTwiceAtTheTopOfAPage(unittest.TestCase):
    """The owner's direction, December 2026: "You are duplicating the same thing twice ... I don't know why you have all
    these stupid things. I never said any of it. Its redundant, people don't care about the ways, just have boring simple
    links." A page's first lines once named the claim and its kind in the trail and again right under it, the topic in
    the trail and again on the line under the heading, the page a claim is used on both ways too, a work's kind above
    its title and again beside it, and a list under one name in every link to it and another over the list."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        cls.html, cls.c, cls.dir = cls.parent.html, cls.parent.c, cls.parent.dir
        import render_site
        cls.RS = render_site

    def root(self, name):
        with open(os.path.join(self.dir, name), encoding='utf-8') as fh: return fh.read()

    def trail(self, h):
        m = re.search(r'<p class="crumb">(.*?)</p>', h, re.S)
        return m.group(1) if m else None

    def test_the_trail_stops_at_the_page_above(self):
        kinds = set()
        for pid in self.c.specs:
            h, t = self.html[pid], self.trail(self.html[pid])
            self.assertIsNotNone(t, f'{self.c.key[pid]} has no trail')
            self.assertNotIn('<strong>', t, f'{self.c.key[pid]}: the trail names the page it is on')
            self.assertNotIn(f'href="{self.c.href(pid)}"', t, f'{self.c.key[pid]}: the trail links the page it is on')
            kinds.add(self.c.kind(pid))
        self.assertGreaterEqual(len(kinds), 5, 'the trail was checked on too few kinds of page')
        roots = sorted(f for f in os.listdir(self.dir) if f.endswith('.html') and f != 'index.html')
        self.assertGreater(len(roots), 20)
        for sub in ('t', 'u', 'g'):
            roots += [f'{sub}/{f}' for f in sorted(os.listdir(os.path.join(self.dir, sub)))[:5] if f.endswith('.html')]
        for name in roots:
            h = self.root(name); t = self.trail(h)
            self.assertIsNotNone(t, f'{name} has no trail')
            self.assertNotIn('<strong>', t, f'{name}: the trail names the page it is on')
            heading = re.search(r'<h1>(.*?)</h1>', h, re.S)
            if heading:
                said = re.sub(r'<[^>]+>', '', heading.group(1)).strip()
                self.assertNotIn(f'>{said}<', t, f'{name}: the trail repeats the heading under it')
        self.assertIsNone(self.trail(self.html['index.html']), 'the home page has a trail with nothing above it')

    def test_the_trail_opens_at_home_and_ends_at_the_page_above(self):
        """Stopping short of the page itself is half of it: the trail is the way up, so its first link is Home and its
        last is the page directly above, the page this claim is filed under, else its topic, else the list that names
        it; a work's ends at the shelf of its kind of work."""
        import render_site as RS
        kinds = set()
        for pid in self.c.specs:
            hrefs = re.findall(r'href="([^"]+)"', self.trail(self.html[pid]) or '')
            k, up, tk = self.c.kind(pid), self.c.crumbs(pid), self.c.topic_of(pid)
            self.assertTrue(hrefs and hrefs[0] == '../index.html', f'{self.c.key[pid]}: the trail does not open at Home')
            if k == 'media': want = '../media.html#' + RS.kind_anchor(self.c.specs[pid].get('typ') or '')
            elif up: want = self.c.href(up[-1])
            elif tk: want = '../t/' + self.c.topic_href(tk)
            else: want = '../interests.html' if k == 'interest' else '../method.html'
            self.assertEqual(hrefs[-1], want, f'{self.c.key[pid]} ({k}): the trail does not end at the page above')
            kinds.add(k)
        self.assertGreaterEqual(len(kinds), 5, 'the trail was checked on too few kinds of page')
        topics = [f for f in sorted(os.listdir(os.path.join(self.dir, 't'))) if f.endswith('.html')]
        self.assertGreater(len(topics), 20)
        for f in topics:
            hrefs = re.findall(r'href="([^"]+)"', self.trail(self.root(f't/{f}')) or '')
            self.assertTrue(hrefs and hrefs[0] == '../index.html', f't/{f}: the trail does not open at Home')
            self.assertNotEqual(os.path.basename(hrefs[-1]), f, f't/{f}: the trail ends at the page it is on')

    def test_each_link_under_a_beliefs_heading_opens_a_heading_that_says_its_word(self):
        """The line of links names the parts of the page in the owner's words (his template of 2026-03-30). Each lands
        on a heading that says its word, Assumptions on Foundational Assumptions and Resolution on Resolution, and they
        come in the order the parts come down the page."""
        lines = 0
        for pid in self.c.beliefs:
            h = self.html[pid]
            m = re.search(r'<p class="views">(.*?)</p>', h, re.S)
            if not m: continue
            got = re.findall(r'<a href="#([\w-]+)">([^<]+)</a>', m.group(1))
            at = {a: h.find(f' id="{a}"') for a, _ in got}
            self.assertTrue(all(i >= 0 for i in at.values()), f'{self.c.key[pid]}: a link under the heading opens a part the page does not have')
            self.assertEqual([a for a, _ in got], sorted(at, key=at.get), f'{self.c.key[pid]}: the links are not in the order the parts come')
            for a, word in got:
                heading = (re.search(r'<section id="' + a + r'">\s*<h2><span>([^<]+)</span>', h)
                           or re.search(r'<h3\b[^>]*\bid="' + a + r'"[^>]*>([^<]+)</h3>', h))
                self.assertIsNotNone(heading, f'{self.c.key[pid]}: {word} opens a part with no heading')
                self.assertIn(word[:-1] if word.endswith('s') else word, heading.group(1),
                              f'{self.c.key[pid]}: {word} opens a part headed {heading.group(1)!r}')
            lines += 1
        self.assertGreater(lines, 50, 'hardly any belief carries the line of links, so where it lands was barely checked')

    def test_the_low_validity_line_sits_only_under_a_side_that_has_one(self):
        """Interests argued down to 0.20 or lower are named under their side's table, the same way on both sides; a side
        with none has no such line, because a line that says nothing printed under both sides of a hundred pages is the
        boilerplate the owner asked to have taken out. TestAnInterestIsCalledPretextualOnlyWhenArguedThatLow builds a
        site that has the line."""
        import render_site as RS
        sides = 0
        for pid in self.c.specs:
            if self.c.kind(pid) not in ('belief', 'claim'): continue
            h = self.html[pid]
            m = re.search(r'<h3\b[^>]*>Interests and Motivations</h3>', h)
            if not m: continue
            pair = TestNoTableIsWiderThanWhatHoldsIt._pair(h, r'<h3\b[^>]*>Interests and Motivations</h3>')
            self.assertIsNotNone(pair, f'{self.c.key[pid]}: the interests are not a pair')
            sp = self.c.specs[pid]
            for typed, side in zip((sp.get('int_sup', []), sp.get('int_opp', [])), pair):
                low = RS.low_validity(self.c, typed)
                self.assertEqual('Pretextual or low validity</strong>' in side, bool(low),
                                 f'{self.c.key[pid]}: the low-validity line does not match the interests argued to 0.20 or lower on that side')
                sides += 1
        self.assertGreater(sides, 50, 'hardly any side of interests was read')

    def test_the_line_under_a_heading_repeats_no_link_of_the_trail(self):
        checked = 0
        for pid in self.c.specs:
            h = self.html[pid]
            meta = re.search(r'<p class="meta">(.*?)</p>', h, re.S)
            if not meta: continue
            checked += 1
            # whole addresses: a position links the axis part of the topic page (#direction), which the trail does not
            both = set(re.findall(r'href="([^"]+)"', meta.group(1))) & set(re.findall(r'href="([^"]+)"', self.trail(h)))
            self.assertEqual(both, set(), f'{self.c.key[pid]}: the line under the heading links again what the trail links')
            kind = re.search(r'<p class="kind">(.*?)</p>', h)
            if kind:
                items = [text.strip() for text in re.sub(r'<[^>]+>', '', meta.group(1)).split('·')]
                self.assertNotIn(kind.group(1), items, f'{self.c.key[pid]}: the line under the heading names its kind again')
        self.assertGreater(checked, 1000)

    def test_how_a_page_is_filed_is_at_the_foot_of_the_page_and_never_under_its_title(self):
        """The owner, December 2026, of a line under the title that opened "Dewey 791.4": "it needs to be more in the
        background, right justified or at the bottom of the page"."""
        checked = numbered = 0
        for pid in self.c.specs:
            if self.c.kind(pid) not in ('belief', 'claim'): continue
            h, key = self.html[pid], self.c.key[pid]
            body = h[h.index('</h1>'):]; top = body[:body.index('<section')]
            for words in ('Dewey', 'Kind of claim:', 'Position on', 'Still needs', 'Proposed by'):
                self.assertNotIn(words, re.sub(r'<p class="(?:wording|due)">.*?</p>', '', top, flags=re.S), f'{key}: how the page is filed is under its title')
            self.assertEqual(h.count('id="filed"'), 1, key)
            foot = h[h.index('id="filed"'):]
            self.assertIn('Kind of claim:', foot[:foot.index('</p>')], key)
            self.assertNotIn('<section', foot, f'{key}: a section follows the line that closes the page')
            checked += 1; numbered += 'Dewey' in foot[:foot.index('</p>')]
        self.assertGreater(checked, 1000); self.assertGreater(numbered, 0, 'no page has a Dewey number to look at')
        css = self.root('ise.css')
        for cls in ('meta', 'filed'): self.assertRegex(css, rf'(?m)^\.{cls}\{{[^}}]*text-align:right', f'.{cls} is not at the right')

    def test_a_list_is_headed_by_the_words_every_link_to_it_uses(self):
        for href, words in list(self.RS.VIEWS) + [x for x in self.RS.RESOLVE_PARTS if x[0] != 'resolve.html']:
            h = self.root(href)
            self.assertRegex(h, rf'<h1>{re.escape(words)}</h1>', f'{href} is linked as {words!r} and headed otherwise')
            self.assertRegex(h, rf'<title>{re.escape(words)}</title>', f'{href} is linked as {words!r} and named otherwise in the tab')

    def test_the_home_page_is_headed_by_the_sites_name(self):
        h = self.html['index.html']
        self.assertIn('<h1>Idea Stock Exchange</h1>', h)
        self.assertNotIn('<p class="kind">Idea Stock Exchange</p>', h, 'the home page names the site twice at the top')


class TestAnInterestIsCalledPretextualOnlyWhenArguedThatLow(unittest.TestCase):
    """The owner's wiki keeps the word for an invalid interest, "0-20: domination, tribal winning, pretextual claims". The
    page printed it for any reading under 0.50, so a single weak objection had it calling "Citizens want government
    decisions made on the merits" pretextual at 0.49."""

    def test_the_bar_is_read_at_the_two_decimals_a_page_shows(self):
        import render_site as RS
        truths = {1: 0.49, 2: 0.21, 3: 0.2049, 4: 0.2, 5: 0.05, 6: 0.2051}
        class Truths:
            truth = staticmethod(truths.get)
        got = [d['id'] for d in RS.low_validity(Truths, [{'id': k} for k in truths] + [{'id': None}, {}])]
        self.assertEqual(got, [3, 4, 5])

    def test_the_page_names_it_and_leaves_a_weak_one_alone(self):
        import tempfile
        import ise_tables as IT, render_site as RS
        n = 40
        pages = [dict(key='a', kind='belief', text='Cities should plant more trees.', topic='t'),
                 dict(key='low', kind='interest', text='Rivals want the other side humiliated.', parent='a'),
                 dict(key='weak', kind='interest', text='Residents want cool streets.', parent='a')]
        pages += [dict(key=f'f{i}', kind='claim', text=f'Survey {i} found that humiliating rivals harmed district {i}.', parent='low', etype='meta') for i in range(n)]
        pages += [dict(key='g', kind='claim', text='Some residents like the heat.', parent='weak', etype='news')]
        edges = [dict(page='a', section='interest', side='agree', claim='low'), dict(page='a', section='interest', side='disagree', claim='weak')]
        edges += [dict(page='low', section='argument', side='disagree', claim=f'f{i}') for i in range(n)]
        edges += [dict(page='weak', section='argument', side='disagree', claim='g')]
        src, out = tempfile.mkdtemp(), tempfile.mkdtemp()
        try:
            IT.write_csv(pages, edges, src, topics=[dict(key='t', name='Cities', parent='', definition='', scope='', axis='')])
            c, _ = RS.build(src, out)
            with open(os.path.join(out, 'p', 'a.html'), encoding='utf-8') as fh: h = fh.read()
        finally:
            for d in (src, out): shutil.rmtree(d, ignore_errors=True)
        at = {k: p for p, k in c.key.items()}
        self.assertLessEqual(round(c.truth(at['low']), 2), 0.20, 'the interest meant to be argued down is not')
        self.assertLess(c.truth(at['weak']), 0.5, 'the interest meant to be a little weak is not')
        lines = re.findall(r'Pretextual or low validity</strong>: (.*?)</p>', h)
        self.assertEqual(len(lines), 1)
        self.assertEqual(linked_words(lines[0]), ['Rivals want the other side humiliated'], 'the interest argued low is named, without its own stop, and the weak one is not')
        self.assertEqual(strip(lines[0])[-1], '.')


class TestTheBeliefPageKeepsTheTemplatesOrderAndRows(unittest.TestCase):
    """A small corpus with one of every row the Belief Template asks for, built once. Belief a has every section;
    belief b has reasons both ways, each with a finding, a direct finding and a criterion already read, so the only
    gap left on it is the failing criterion the rules doc asks every page to name."""

    @classmethod
    def setUpClass(cls):
        import tempfile
        import ise_tables as IT, render_site as RS
        pages = [dict(key='a', kind='belief', text='Cities should plant more trees.', topic='t'),
                 dict(key='b', kind='belief', text='Cities should pave their parks.', topic='t'),
                 dict(key='r1', kind='claim', text='Trees cool the streets beneath them.', parent='a'),
                 dict(key='r2', kind='claim', text='Trees cost money to water and prune.', parent='a'),
                 dict(key='e1', kind='claim', text='Shaded streets measure cooler than bare ones.', parent='a'),
                 dict(key='c1', kind='claim', text='Summer street temperature is a fair yardstick for tree planting.', parent='a'),
                 dict(key='p1', kind='claim', text='Planted blocks will read cooler within five years.', parent='a'),
                 dict(key='f1', kind='claim', text='A city that planted and saw no cooling would weaken this.', parent='a'),
                 dict(key='m1', kind='claim', text='Trees planted are trees that live.', parent='a'),
                 dict(key='k1', kind='claim', text='Cooler streets reduce heat illness.', parent='a'),
                 dict(key='i1', kind='interest', text='Residents need cool streets in summer.', parent='a'),
                 dict(key='i2', kind='interest', text='Taxpayers need low upkeep costs.', parent='a'),
                 dict(key='s1', kind='claim', text='Parks cost more to keep than pavement.', parent='b'),
                 dict(key='s2', kind='claim', text='Paved lots flood the streets around them.', parent='b'),
                 dict(key='n1', kind='claim', text='Taxpayers in the city already pay the lowest park levy in the state.', parent='i2', etype='statistics', erq='5', erp='100'),
                 dict(key='n2', kind='claim', text='The upkeep taxpayers object to costs each household two dollars a year.', parent='i2', etype='statistics', erq='5', erp='100'),
                 dict(key='e3', kind='claim', text='Park upkeep runs to a third of the parks budget.', parent='s1'),
                 dict(key='e4', kind='claim', text='Runoff from paved lots doubled in the 2019 storm survey.', parent='s2'),
                 dict(key='e5', kind='claim', text='Three cities paved parks and kept the budget flat.', parent='b'),
                 dict(key='c2', kind='claim', text='Upkeep spending per acre is a fair yardstick.', parent='b')]
        edges = [dict(page='a', section='argument', side='agree', claim='r1'), dict(page='a', section='argument', side='disagree', claim='r2'),
                 dict(page='a', section='evidence', side='agree', claim='e1'),
                 dict(page='a', section='criterion', claim='c1', extra='validity: High | reliability: Low'),
                 dict(page='a', section='falsify', side='disagree', claim='f1'),
                 dict(page='a', section='prediction', side='agree', claim='p1'),
                 dict(page='a', section='component', claim='m1', extra='type: Empirical | lb: Y'),
                 dict(page='a', section='cba', side='agree', claim='k1', category='cases', magnitude='10'),
                 dict(page='i2', section='argument', side='disagree', claim='n1'), dict(page='i2', section='argument', side='disagree', claim='n2'),
                 dict(page='a', section='interest', side='agree', claim='i1', extra='prevalence: 62% | prevalence_source: City survey, 2024'),
                 dict(page='a', section='interest', side='disagree', claim='i2', extra='prevalence: 40%'),
                 dict(page='a', section='value', extra='value: Health | srank: 1 | orank: 3 | why: Opponents weigh cost first. | shift: A costed heat illness study'),
                 dict(page='a', section='motive', side='agree', extra='advertised: Cooler streets | actual: Higher house prices | evidence: Realtor ads that list tree cover'),
                 dict(page='a', section='motive', side='disagree', extra='advertised: Lower taxes | actual: Less street work'),
                 dict(page='a', section='definition', extra='term: Street tree | definition: A tree in the public strip between curb and walk.'),
                 dict(page='a', section='person', side='agree', text='Ada Moss backed the street tree tax in council.'),
                 dict(page='a', section='person', side='agree', text='Pliny praised shade trees on public streets.', extra='earliest: 77'),
                 dict(page='a', section='person', side='agree', text='A Greek orator called for trees along the walls.', extra='earliest: about 350 BC'),
                 dict(page='b', section='argument', side='agree', claim='s1'), dict(page='b', section='argument', side='disagree', claim='s2'),
                 dict(page='s1', section='evidence', side='agree', claim='e3'), dict(page='s2', section='evidence', side='agree', claim='e4'),
                 dict(page='b', section='evidence', side='agree', claim='e5'),
                 dict(page='b', section='criterion', claim='c2', extra='latest: 120 dollars an acre in 2025')]
        topics = [dict(key='t', name='Cities', parent='', definition='', scope='', axis='')]
        cls.pages, cls.edges = pages, edges
        cls.src = tempfile.mkdtemp(); IT.write_csv(pages, edges, cls.src, topics=topics)
        with open(os.path.join(cls.src, 'users.csv'), 'w') as fh:
            fh.write('login,name,maintainer,role,about,method,closing\nann,Ann Example,Y,Maintainer,,,\n')
        cls.out = tempfile.mkdtemp()
        cls.c, cls.broken = RS.build(cls.src, cls.out)
        with open(os.path.join(cls.out, 'p', 'a.html')) as fh: cls.a = fh.read()
        with open(os.path.join(cls.out, 'p', 'b.html')) as fh: cls.b = fh.read()

    @classmethod
    def tearDownClass(cls):
        for d in ('src', 'out'): shutil.rmtree(getattr(cls, d, ''), ignore_errors=True)

    @staticmethod
    def _section(h, title):
        i = h.find(f'<span>{title}</span>')
        return h[i:h.find('</section>', i)] if i >= 0 else ''

    def test_no_link_is_broken(self):
        self.assertEqual(self.broken, [])

    def test_the_earliest_record_found_comes_first_with_its_date(self):
        """The owner asked for the oldest recorded person who said something. Dated records sit in a part of their own
        above the rest, oldest first, and a page with none has no such part."""
        sec = self._section(self.a, 'People on the Record')
        first, rest = sec.split('On record agreeing', 1)
        self.assertIn('Earliest Found', first)
        self.assertLess(first.index('Greek orator'), first.index('Pliny'))
        self.assertIn('about 350 BC', first)
        self.assertNotIn('Ada Moss', first); self.assertIn('Ada Moss', rest)
        self.assertNotIn('Pliny', rest)
        self.assertNotIn('Earliest Found', self.b)

    def test_the_sections_run_in_the_rules_doc_order(self):
        """Rules doc items 2 to 6, then 14 to 16: the yardstick before the tests, the anatomy before the costs,
        and the related beliefs last, after the contact line."""
        order = ('Evidence Ledger', 'Objective Criteria', 'Falsifiability Test', 'Testable Predictions', 'Logical Anatomy',
                 'Cost-Benefit Analysis', 'Interests, Not Positions', 'Definitions',
                 'What the numbers are made of', 'Scoring Engine', 'Contribute', 'Related Beliefs')
        at = [self.a.find(f'<span>{t}</span>') for t in order]
        for t, i in zip(order, at): self.assertGreater(i, 0, f'page a has no {t}')
        self.assertEqual(at, sorted(at), 'the sections are out of the rules doc order: ' + ', '.join(t for _, t in sorted(zip(at, order))))
        import render_site as RS
        # the forms of the sections page a fills; an empty section is left off and its form waits under Add to this page
        filled = ('evidence', 'criterion', 'falsify', 'prediction', 'component', 'assumption', 'cba', 'short_term', 'long_term',
                  'value', 'interest', 'motive', 'definition')
        forms = [f for f in RS.BELIEF_FORMS if f in filled]
        self.assertEqual(forms, sorted(forms, key=lambda f: self.a.find(f'id="add-{f}"')), 'BELIEF_FORMS is not in the page order')

    def test_the_factors_on_a_row_are_spelled_out(self):
        """Rule 8 corollary: never Link or Imp. The four numbers a reason or prediction weighs by ride on a line under
        it, in the order they multiply, and the line ends with what it weighs. Where two tables share a screen with a
        pointer they shorten to their initials, so each initial carries its word as the text a pointer shows, and the
        word stays on the page for a screen reader and for a touch screen, which has nothing to point with."""
        import render_site as RS
        for title in ('Argument Trees', 'Testable Predictions'):
            lines = re.findall(r'<div class="fx">(.*?)</div>', pointed(self._section(self.a, title)), re.S)
            self.assertTrue(lines, f'{title}: no row carries its factor line')
            for line in lines:
                self.assertEqual(self._words(line), [w for _, w in RS.COUNT_FACTORS] + [RS.TOTAL], f'{title}: {line}')
                # on a page that counts every reason the words are never shortened: an initial alone left the owner
                # asking what S and L were (December 2026), and each word says what it measures when pointed at
                self.assertNotRegex(line, r'<abbr\b[^>]*class="k"', f'{title}: a factor is shortened to an initial')
                for w in [w for _, w in RS.COUNT_FACTORS] + [RS.TOTAL]:
                    self.assertRegex(line, r'<abbr title="[^"]{20,}">' + re.escape(w) + '</abbr>', f'{title}: {w} does not say what it measures')
            self.assertNotRegex(self._section(self.a, title), r'<abbr\b[^>]*>(Conf|Link|Imp|Uniq)</abbr>', f'{title} still abbreviates a factor')
        lines = re.findall(r'<div class="fx">(.*?)</div>', self._section(self.a, 'Evidence Ledger'), re.S)
        self.assertTrue(lines, 'Evidence Ledger: no finding carries its factor line')
        for line in lines:
            self.assertEqual(self._words(line),
                             ['Starts at'] + [w for _, w in RS.COUNT_FACTORS] + ['Strength', RS.TOTAL], f'Evidence Ledger: {line}')

    @staticmethod
    def _words(line):
        """The label of each number on a factor line, in order, with any hover text around it taken off."""
        return [re.sub(r'<[^>]+>', '', w) for w in re.findall(r'<span class="w">(.*?)</span>', line)]

    @staticmethod
    def _inside(css, opener):
        """What is between the braces of the first block opened at or after `opener`, or None when there is none."""
        i = css.find(opener)
        if i < 0: return None
        start = css.index('{', i + len(opener) - 1) + 1
        depth, j = 1, start
        while depth and j < len(css):
            depth += {'{': 1, '}': -1}.get(css[j], 0); j += 1
        return css[start:j - 1] if not depth else None

    def test_only_a_link_is_underlined(self):
        """The owner (December 2026) clicked "Truth" under a reason because it was underlined, and it was not a link:
        a browser underlines every abbreviation that carries hover text, and each factor word carries what it
        measures that way. So an underline means a link and nothing else, and no label takes the help cursor."""
        import render_site as RS
        css = RS.CSS
        rule = re.search(r'(?:^|\})\s*abbr\[title\]\{([^{}]*)\}', css)
        self.assertTrue(rule, 'nothing takes away the underline a browser puts under a word with hover text')
        self.assertIn('text-decoration:none', rule.group(1))
        self.assertNotIn('cursor:help', css, 'a label shows the help cursor, which reads as something to click')
        underlined = re.findall(r'([^{}]+)\{[^{}]*text-decoration:\s*underline[^{}]*\}', css)
        self.assertTrue(underlined, 'no rule underlines anything, so nothing here was checked')
        for sel in underlined:
            # a link, or the "+ Add" button, which opens a form the way a link opens a page
            self.assertRegex(sel.strip(), r'^(a|\.addlink:hover)$', f'{sel.strip()} is underlined and is not a link')
        for hover in ('', ':hover'):  # a claim's link looks the same with a tag over it as without one
            self.assertRegex(css, rf'td\.t>a:first-child{hover},td\.t>\.patl\+a{hover},[^{{}}]*\{{border-bottom-color:')
        line = RS.fact('Truth', '0.50', None, 'How true the argument has been shown to be')
        self.assertRegex(line, r'<abbr title="[^"]+">Truth</abbr>', 'the factor word lost the hover text that says what it measures')

    def test_the_style_of_a_question_heading_reaches_its_two_clauses_and_nothing_inside_them(self):
        """A linkage page is headed by two clauses, the second set in under the first. The style reached every span in
        them, so the vote beside the Score dropped to a line of its own with the foot of its label cut off by the
        thumbs, and each count stood a gap away from its thumb."""
        import render_site as RS
        rules = re.findall(r'(h1\.q[^{},]*)\{', RS.CSS)
        self.assertGreaterEqual(len(rules), 2, 'nothing sets the two clauses on lines of their own')
        for sel in rules: self.assertRegex(sel, r'^h1\.q>span(?:\+span)?$', sel)

    def test_pointing_at_an_initial_shows_its_word_and_not_a_question_mark(self):
        """The page draws the word itself. It was once the initial's title, which left it to the browser: nothing
        showed until the pointer had rested still for about a second on a letter seven pixels wide, some viewers
        never show a title at all, and the help cursor that went with it put a question mark where the word was
        promised. So no initial carries a title or the help cursor, and in the very block that shortens the words
        the stylesheet brings each word back while the pointer is on its letter or its number, or the keyboard is
        on the number: every property that tucked the word away is undone by the rule that shows it. The label
        takes no clicks, so it never stands between a reader and the link it covers. The block is for a screen
        only: a page printed narrow once shortened the words too, and nobody can point at paper."""
        import render_site as RS
        # a belief or claim page spells its factors out; the initials are on the pages scored by the row rule
        initials = re.findall(r'<abbr\b[^>]*class="k"[^>]*>', RS.fact('Truth', '0.50', 'T', 'what it measures'))
        self.assertTrue(initials, 'no page prints an initial, so nothing here was checked')
        for tag in initials:
            self.assertNotIn('title=', tag, 'an initial leaves its word to the browser\'s own tooltip')
        self.assertNotRegex(RS.CSS, r'\.k\{[^{}]*cursor:help', 'an initial shows the help cursor, a question mark, where its word belongs')
        hover = self._inside(RS.CSS, '@media screen and (hover:hover){')
        self.assertTrue(hover and hover.startswith('@container side '),
                        'the factor words are no longer shortened in one block, for a screen that can hover and only where two sides share it')
        block = self._inside(hover, '@container side ')
        rules = {sel.strip(): dict(d.split(':', 1) for d in body.split(';') if ':' in d)
                 for sel, body in re.findall(r'([^{}]+)\{([^{}]*)\}', block)}
        self.assertEqual(rules.get('.fx .k'), {'display': 'inline'}, 'the initials are not switched on in this block')
        self.assertEqual(rules.get('.fx .f', {}).get('position'), 'relative', 'a word is not placed against its own letter and number')
        hidden = rules.get('.fx .k+.w')
        self.assertTrue(hidden, 'no rule tucks the word away where its initial shows')
        shown = [(sel, d) for sel, d in rules.items() if sel.endswith('.k+.w') and ':hover' in sel]
        self.assertEqual(len(shown), 1, f'one rule should bring the word back under the pointer, found {[s for s, _ in shown]}')
        sel, show = shown[0]
        self.assertIn('.f:hover', sel, 'the word does not come back when the pointer is on the letter or its number')
        self.assertIn(':focus-visible', sel, 'the word does not come back when the keyboard is on the number')
        hiding = [p for p in ('width', 'height', 'overflow', 'clip') if p in hidden]
        self.assertEqual(len(hiding), 4, f'the word is tucked away some other way than this test knows: {hidden}')
        for p in hiding:
            self.assertIn(p, show, f'the rule that shows the word leaves its {p} as it was hidden')
            self.assertNotEqual(show[p], hidden[p], f'the rule that shows the word leaves its {p} as it was hidden')
        self.assertEqual(show.get('pointer-events'), 'none', 'the label can take a click meant for the link under it')

    def test_how_the_tables_are_ranked_is_on_the_guide_the_numbers_link_to(self):
        """The box that told every page how its tables are ranked is the guide page's: a part of its own ahead of the
        sections, since it is about every table, reached from the part the numbers section's heading links to."""
        block = self._section(self.a, 'What the numbers are made of')
        self.assertIn('href="../reading.html#numbers"', block)
        self.assertNotIn('How to read this page.', block)
        with open(os.path.join(self.out, 'reading.html'), encoding='utf-8') as fh: guide = fh.read()
        def part(a):
            p = guide[guide.find(f'id="{a}"'):]; return p[:p.find('</section>')]
        self.assertIn('href="#ranked"', part('numbers'))
        for key in ('Score', 'Expected value', 'top five', 'blank', 'Ways of Saying the Same Thing the shortest wording first',
                    'except the Scoring Engine', 'Beliefs This Work Carries the belief whose carried truth times Linkage is largest, whichever way it points'):
            self.assertIn(key, part('ranked'))

    def test_the_contribute_footer_names_a_person_to_contact(self):
        block = self._section(self.a, 'Contribute')
        self.assertIn('Contact <a href="../u/ann.html">Ann Example</a>', block)
        self.assertTrue(os.path.exists(os.path.join(self.out, 'u', 'ann.html')))
        self.assertIn('href="https://github.com/myklob/ideastockexchange/issues/new"', block)
        self.assertIn('href="https://github.com/myklob/ideastockexchange"', block)

    def test_a_page_whose_criteria_all_pass_is_asked_for_one_that_fails(self):
        """A Low Reliability does not make a criterion fail, so page a is asked too. Page b has nothing else
        missing, so the gap reaches its What this page needs table."""
        for h in (self.a, self.b):
            self.assertIn('No criterion that fails', self._section(h, 'Structural Checks'))
        self.assertIn('A criterion that looks relevant and fails', self._section(self.b, 'What this page needs right now'))
        with open(os.path.join(self.out, 'method.html'), encoding='utf-8') as fh:
            self.assertIn('id="criteria"', fh.read())
        self.assertIn('href="../reading.html#criteria"', self._section(self.a, 'Objective Criteria'))
        with open(os.path.join(self.out, 'reading.html'), encoding='utf-8') as fh: guide = fh.read()
        part = guide[guide.find('id="criteria"'):]
        self.assertIn('href="method.html#criteria"', part[:part.find('</section>')], 'the guide does not reach the exact rule')

    def test_an_empty_part_is_not_listed_as_missing(self):
        """The owner, December 2026, of a table that read "Evidence Ledger: no findings cited yet": "Don't do this. Just
        hide fields that don't have findings yet." A part nothing is filed in is not shown and not named as missing; it
        keeps the Add link for its first entry."""
        for page in (self.a, self.b):
            self.assertNotIn('Not filled in yet', page)
            self.assertNotIn('What it is missing', page)
            self.assertNotRegex(page, r'no findings cited yet|nobody on record either way')
        block = self._section(self.b, 'Add to this page')
        self.assertNotIn('<table', block)
        self.assertGreater(len(re.findall(r'id="add-[a-z-]+"', block)), 5, 'page b has five empty parts or fewer, so their Add links are untested')

    def test_definitions_have_no_truth_column_while_no_page_argues_one(self):
        """The column is the truth score of a definition's own page, so with none it would be blank on every row."""
        block = self._section(self.a, 'Definitions')
        self.assertIn('What it means here</th>', block)
        self.assertNotRegex(block, r'<th\b[^>]*>(?:Truth|Score)</th>')
        self.assertNotIn('class="n1"', block, 'a definition no page argues has a cell for a number')

    def test_the_interest_rows_the_rules_doc_names(self):
        """Rules doc 7a, 7b, 7c and 7f. A typed prevalence is printed only with its source (Rule 6)."""
        block = self._section(self.a, 'Interests, Not Positions')
        self.assertIn('What would shift these rankings?</strong> Health: A costed heat illness study', block)
        self.assertIn('Prevalence (typed): 62% (City survey, 2024)', block)
        self.assertNotIn('40%', block, 'a prevalence with no source is printed')
        self.assertNotIn('Pretextual or low validity', block, 'a side with no interest argued to 0.20 or lower still carries the pretextual line')
        self.assertIn('Evidence for divergence: Realtor ads that list tree cover', block)
        self.assertEqual(block.count('Evidence for divergence:'), 1, 'a motive with no evidence typed still carries the line')
        self.assertNotIn('none cited yet', block)

    def test_the_new_fields_survive_the_round_trip(self):
        import ise_tables as IT
        specs, beliefs = IT.tables_to_specs(self.pages, self.edges)
        _, edges = IT.specs_to_tables(specs, beliefs)
        extras = {IT.parse_extra(e.get('extra')).get(k) for e in edges for k in ('prevalence', 'prevalence_source', 'shift', 'evidence')}
        for v in ('62%', 'City survey, 2024', '40%', 'A costed heat illness study', 'Realtor ads that list tree cover'):
            self.assertIn(v, extras, f'{v} was lost between the tables and the specs')

    def test_the_form_hints_carry_the_templates_prompts(self):
        import render_site as RS
        for sec, words in (('cba', 'externalities'), ('short_term', 'transition cost'), ('long_term', 'structural change'),
                           ('obstacle', 'acknowledging'), ('bias', 'confirmation bias'), ('law', 'federal')):
            self.assertIn(words, RS.FORMS[sec]['hint'], sec)
            self.assertIn(f'id="add-{sec}"', self.a, f'page a has no link that opens the {sec} form')
            self.assertIn(htmlmod.escape(RS.FORMS[sec]['hint'], quote=True)[:30], forms_in(RS.forms_fragment())[sec], f'the {sec} form does not show its hint')


class TestPeopleCanTakePart(unittest.TestCase):
    """There is no server, so GitHub is the backend: every form is a GET to the new-issue address, prefilled from
    the fields the issue forms declare, and contribute.js checks what is typed against every claim in the tables
    before it gets that far. A form has to carry exactly the field ids the issue forms and the intake Action
    parse, or a submission lands in GitHub with its fields empty.

    A page carries a link under each table and not the form: a form under every table was half of all the HTML on
    the site. The forms are written once, to data/forms.html, and contribute.js builds a link's form from there
    when the link is used (test_contribute runs that). So each promise about a form is checked in two places, the
    link on the page and the form in that file, and three forms that stay whole on a page are read where they are."""

    # every table a belief page carries, as the form ids: the arguments by side, then one per section
    SECTIONS = ('argument-agree', 'argument-disagree', 'evidence', 'falsify', 'prediction', 'criterion', 'cba', 'short_term', 'long_term',
                'component', 'assumption', 'interest', 'value', 'shared_interest', 'compromise', 'alternative', 'motive', 'dispute', 'obstacle', 'bias',
                'media', 'law', 'upstream', 'downstream', 'similar', 'definition', 'person')
    # what GitHub fills in from an address: the boxes the issue form itself declares, and the three every form of GitHub's takes
    with open(os.path.join(HERE, '..', '..', '.github', 'ISSUE_TEMPLATE', 'contribute.yml'), encoding='utf-8') as fh:
        CONTRIBUTE_FIELDS = {'template', 'labels', 'title'} | set(re.findall(r'^\s+id: (\w+)$', fh.read(), re.M))
    BELIEF_FIELDS = {'template', 'labels', 'title', 'text', 'topic', 'agree', 'disagree', 'source'}

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        cls.html, cls.c, cls.dir = cls.parent.html, cls.parent.c, cls.parent.dir
        cls.claims = [p for p in cls.c.specs if cls.c.kind(p) in ('belief', 'claim')]
        cls.indexed = [p for p in cls.c.specs if cls.c.kind(p) in ('belief', 'claim', 'interest')]
        with open(os.path.join(cls.dir, 'data', 'forms.html'), encoding='utf-8') as fh: cls.written = fh.read()
        cls.templates = forms_in(cls.written)

    @staticmethod
    def _forms(h):
        return forms_in(h)

    @staticmethod
    def _names(form):
        return set(re.findall(r'name="([a-z_]+)"', form))

    def test_every_belief_and_claim_page_carries_every_form_with_the_issue_form_fields(self):
        import render_site as RS
        import intake
        self.assertEqual(set(RS.BELIEF_FORMS), {s.split('-')[0] for s in self.SECTIONS}, 'the list of forms a belief page carries moved')
        self.assertTrue(set(RS.BELIEF_FORMS) <= set(intake.PAGE_SECTIONS), 'a form on the page has no branch in intake')
        # the form each link opens, as data/forms.html holds it: the page and where the claims index is are the two
        # things it cannot know, and the script fills them from the link and from its own address
        for sec in self.SECTIONS:
            self.assertIn(sec, self.templates, f'data/forms.html has no form for {sec}')
            f = self.templates[sec]
            self.assertLessEqual(self._names(f), self.CONTRIBUTE_FIELDS, f'{sec}: a field the issue form does not declare')
            self.assertIn('<textarea id="add-%s-text" name="text"' % sec, f)
            self.assertIn('name="template" value="contribute.yml"', f); self.assertIn('name="labels" value="contribution"', f)
            self.assertIn('name="page" value=""', f, f'{sec}: the form names a page before a link has said which')
            self.assertIn(f'name="section" value="{sec.split("-")[0]}"', f)
            self.assertIn('name="side"', f, f'{sec} has no side')
            title = RS.TITLES[sec.split('-')[0]]
            if isinstance(title, dict): title = title[sec.split('-')[1]]
            self.assertIn(f'name="title" value="{title}: "', f, f'{sec}: the issue would carry the wrong title')
            self.assertIn('data-index="data/claims_index.json"', f); self.assertIn('data-page=""', f)
            self.assertIn('action="https://github.com/myklob/ideastockexchange/issues/new"', f)
            self.assertIn('<button type="submit">', f); self.assertIn('class="dup" aria-live="polite"', f)
            self.assertIn('opens GitHub', f, f'{sec} does not say submitting opens GitHub')
        checked = 0
        for pid in self.claims:
            h, key = self.html[pid], self.c.key[pid]
            links = add_links(h)
            for sec in self.SECTIONS:
                self.assertIn('add-' + sec, links, f'{key} has no link for {sec}')
                self.assertEqual(h.count(f'id="add-{sec}"'), 1, f'{key} carries the {sec} link twice')
                a, (name, _, side) = links['add-' + sec], sec.partition('-')
                self.assertEqual((a['section'], a['side']), (name, side or 'agree'), f'{key} {sec}: the link opens another table\'s form')
                self.assertEqual(a['q'], {'template': ['contribute.yml'], 'page': [key], 'section': [name], 'side': [side or 'agree']},
                                 f'{key} {sec}: with scripts off the link does not open the issue form for this page and table')
            # the script finds the claims index, and the forms, from the address the page loaded it by
            self.assertIn('<script src="../contribute.js" defer></script>', h, f'{key} carries Add links and not the script')
            checked += 1
        self.assertGreater(checked, 0)

    def test_the_issue_form_declares_every_section_the_pages_and_intake_know(self):
        """The dropdown on GitHub is the contract between the forms, intake and the tables: a section a form
        posts that the dropdown lacks arrives in GitHub with the field empty."""
        import intake
        root = os.path.dirname(os.path.dirname(HERE))
        with open(os.path.join(root, '.github', 'ISSUE_TEMPLATE', 'contribute.yml')) as fh: yml = fh.read()
        block = yml[yml.find('id: section'):yml.find('id: side')]
        options = re.findall(r'^\s+- ([a-z_]+)$', block, re.M)
        self.assertEqual(options, list(intake.SECTIONS), 'the dropdown and intake.SECTIONS disagree')
        for field in ('id: category', 'id: url', 'id: date'):
            self.assertIn(field, yml, f'the issue form has no {field}')

    def test_the_source_forms_take_an_address_and_a_date(self):
        """A finding's source stays one cell, but the form takes the address and the day it was checked, and
        intake folds them into that cell as "title, producer, year, URL (checked date)"."""
        import render_site as RS
        seen = 0
        forms = self.templates
        for sec in ('evidence', 'media', 'law', 'person'):
            self.assertTrue(RS.FORMS[sec]['url'])
            self.assertIn('name="url" type="url"', forms[sec], f'{sec} form takes no address')
            self.assertIn('name="date" type="date"', forms[sec], f'{sec} form takes no date')
            for pid in self.claims[:10]:
                self.assertIn('add-' + sec, add_links(self.html[pid]), f'{self.c.key[pid]} has no link that opens the {sec} form')
                seen += 1
        self.assertNotIn('name="url"', forms['argument-agree'], 'a reason is not a source and takes no address')
        self.assertGreater(seen, 0)

    def test_the_cost_and_benefit_form_takes_an_estimate_a_range_units_and_who_pays(self):
        """Every priced row on the site states one number and no range, and the form was the reason: it took a
        sentence and nothing else. It now takes the estimate, its low and high ends, the units and who pays."""
        f = self.templates['cba']
        for n in ('magnitude', 'mag_low', 'mag_high'):
            self.assertIn(f'name="{n}" type="number" step="any" min="0"', f, f'the cost or benefit form has no {n}')
        self.assertIn('name="units"', f); self.assertIn('name="who"', f)
        self.assertNotIn('required', f.split('name="units"')[1].split('<button')[0], 'an estimate is demanded of a reader who has none')
        self.assertNotIn('name="magnitude"', self.templates['evidence'], 'a finding asks for an estimate')
        for pid in self.claims[:10]:
            self.assertEqual(add_links(self.html[pid])['add-cba']['section'], 'cba', f'{self.c.key[pid]}: no link opens the cost or benefit form')

    def test_a_form_takes_one_line_of_the_page_until_its_link_is_clicked(self):
        """A box per table was a quarter of a belief page's height, spent on fields most readers never type in, and a
        hidden form per table was half of all the HTML on the site. What a page carries for a table is one link, and
        the form it opens is in data/forms.html, written once. The link is all the markup this costs, since a byte
        here is repeated under every table of every page. It is named as the form it opens is, or as the first of
        its kind where the table is empty. A form that stays whole on a page is a popover behind a button that opens
        it with no script; the styles that hide a closed one sit inside a check that the browser knows popovers, so
        one that does not shows the form in place and hides the button, which would do nothing there. An Add link
        is shown everywhere, because it does something everywhere."""
        import render_site as RS
        checked = whole = 0
        for pid in self.claims:
            h, key = self.html[pid], self.c.key[pid]
            links = add_links(h)
            self.assertGreaterEqual(len(links), len(self.SECTIONS), f'{key} lost a link')
            self.assertEqual(len(links), h.count('<button class="addlink" form="'), f'{key}: two links carry one id')
            for fid, a in links.items():
                label = re.search(r'<label\b[^>]*\bfor="%s-text"[^>]*>([^<]+)</label>' % re.escape(fid), self.written)
                self.assertIsNotNone(label, f'{key} {fid}: the form the link opens has no heading')
                self.assertIn(a['text'], (label.group(1), re.sub(r'^Add an? ', 'Add the first ', label.group(1))),
                              f'{key} {fid}: the link and the form it opens are named differently')
                self.assertLessEqual(len(a['tag']), 110 + len(re.sub(r"^.*? data-o='|'>$", '', a['tag']) if a['o'] else ''), f'{key} {fid}: the link has grown, and it is under every table of every page')
                checked += 1
            forms = {re.search(r'\bid="([^"]+)"', t).group(1): t for t in re.findall(r'<form\b[^>]*\bclass="add"[^>]*>', h)}
            self.assertLessEqual(set(forms), {'add-belief'}, f'{key}: a form its link could have opened is on the page again')
            buttons = {}
            for tag, text in re.findall(r'(<button\b[^>]*\bpopovertarget="[^"]+"[^>]*>)([^<]*)</button>', h):
                fid = re.search(r'\bpopovertarget="([^"]+)"', tag).group(1)
                self.assertIn('type="button"', tag, f'{key} {fid}: the button that opens the form would submit it')
                # the Score's panel is one per page, not one per form, and closes with a button of its own
                if fid == 'score-how': continue
                self.assertIn('class="addlink"', tag, f'{key} {fid}: a second button per form is on every page of the site')
                buttons.setdefault(fid, []).append(text)
            self.assertEqual(set(buttons), set(forms), f'{key}: a form no button opens, or a button that opens nothing')
            for fid, tag in forms.items():
                self.assertRegex(tag, r'\spopover[\s>]', f'{key} {fid}: the form is a box on the page again')
                self.assertEqual(len(buttons[fid]), 1, f'{key} {fid}: more than one button opens the form')
                label = re.search(r'<label\b[^>]*\bfor="%s-text"[^>]*>([^<]+)</label>' % re.escape(fid), h)
                self.assertIsNotNone(label, f'{key} {fid}: the form has no heading')
                self.assertEqual(buttons[fid][0], label.group(1), f'{key} {fid}: the button and the form it opens are named differently')
                whole += 1
        self.assertGreater(checked, len(self.claims)); self.assertGreater(whole, 0, 'no form that stays whole on a page was read')
        css = RS.CSS
        i = css.find('@supports selector(:popover-open){'); j = css.find('\n}\n', i)
        self.assertGreater(i, 0, 'the popover styles are not behind a check that the browser knows popovers'); self.assertGreater(j, i)
        inside, outside = css[i:j], css[:i] + css[j:]
        self.assertNotIn(':popover-open', outside, 'a browser that cannot open a popover is told to hide the forms')
        self.assertIn('button.addlink[popovertarget],.add .x{display:none}', outside, 'a browser that cannot open a popover shows a button that does nothing')
        self.assertIn('button.addlink[popovertarget]{display:block}', inside)
        self.assertRegex(outside, r'[\n}]\.addlink\{display:block', 'an Add link is hidden from a browser in which it would still open its form')
        self.assertIn('.add[popover]:not(:popover-open):not(:target),.add[data-wired]:not(:popover-open){display:none}', inside,
                      'with scripts off, a link to a form\'s address reaches nothing')
        self.assertIn('.add[popover]:popover-open{position:fixed', inside)
        self.assertIn('position:static', re.search(r'\n\.add\{([^}]*)\}', css).group(1), 'a form shown in place would be pinned to the window')
        self.assertIn('@media print{.add,.addlink,', css)
        with open(os.path.join(self.dir, 'contribute.js')) as fh: js = fh.read()
        self.assertIn("popovertargetaction: 'hide'", js, 'an open form has no button that closes it')
        self.assertIn("'aria-label': 'Close'", js)

    def test_a_link_to_a_form_on_the_page_names_a_form_the_script_can_open(self):
        """The gaps table, the invitation and the comment intake leaves on a vote all link to a form by its id, which
        is now the id of the link that opens it. The page moves to that link and contribute.js opens its form; the
        link has to start with #add- for the script to notice, and name a link, or a whole form, that is there."""
        seen = 0
        for pid in self.claims:
            h, key = self.html[pid], self.c.key[pid]
            ids = set(add_links(h)) | {re.search(r'\bid="([^"]+)"', t).group(1) for t in re.findall(r'<form\b[^>]*\bclass="add"[^>]*>', h)}
            for target in re.findall(r'<a\b[^>]*\bhref="#(add-[^"]+)"', h):
                self.assertIn(target, ids, f'{key} links to #{target}, which is neither an Add link nor a form on the page')
                seen += 1
        self.assertGreater(seen, 0)
        with open(os.path.join(self.dir, 'contribute.js')) as fh: js = fh.read()
        self.assertIn('a[href^="#add-"]', js)
        self.assertIn("getAttribute('name') === 'section'", js, 'the script does not know a link from a form when it is asked to open one')

    def test_every_link_to_a_form_anywhere_on_the_site_lands_on_one(self):
        """From any page to any page: the lists that end "with no cost or benefit listed yet" link a belief's page at
        #add-cba, and a link to a part of a page that is not there opens the page at its top without a word."""
        from_to, opens = [], {}
        def openers(path):
            if path not in opens:
                with open(path, encoding='utf-8') as fh: h = fh.read()
                opens[path] = set(add_links(h)) | {'add-' + k for k in forms_in(h)}
            return opens[path]
        for sub in ('', 'p', 't', 'u', 'g'):
            for fn in sorted(os.listdir(os.path.join(self.dir, sub))):
                if not fn.endswith('.html'): continue
                path = os.path.join(self.dir, sub, fn)
                with open(path, encoding='utf-8') as fh: h = fh.read()
                for where, part in set(re.findall(r'href="([^"#:]*)#(add-[^"]+)"', h)):
                    from_to.append((os.path.join(sub, fn), where, part, os.path.normpath(os.path.join(self.dir, sub, where)) if where else path))
        # a page names a gap only where it points at something the page holds, so not every page links a form of its own
        beliefs = [p for p in self.claims if self.c.kind(p) == 'belief']
        self.assertGreater(len(from_to), len(beliefs), 'too few links to a form were found for this to have read the site')
        self.assertTrue(any(where for _, where, _, _ in from_to), 'no link from one page to a form on another was read')
        self.assertTrue(any(not where for _, where, _, _ in from_to), 'no link from a page to a form of its own was read')
        for fn, where, part, target in from_to:
            self.assertTrue(os.path.exists(target), f'{fn} links {where}#{part}, a page that was not written')
            self.assertIn(part, openers(target), f'{fn} links {where}#{part}, which is neither an Add link nor a form there')

    def test_the_forms_are_written_once_beside_the_other_data(self):
        """data/forms.html holds every form an Add link can open and nothing else: one for each table a page or a topic
        can take an entry in, a reason's once for each side, and not the one that proposes a belief, which stays on its
        page. It is a piece of markup and not a page, so nothing links it and no list of pages names it."""
        import render_site as RS
        self.assertEqual(self.written, RS.forms_fragment(), 'data/forms.html is not what the build renders')
        want = [x for s in RS.FORMS if s != 'belief' for x in ((s + '-agree', s + '-disagree') if s == 'argument' else (s,))]
        self.assertEqual(re.findall(r'<form class="add" id="add-([a-z_-]+)"', self.written), want)
        self.assertEqual(self.written.count('<form'), len(want)); self.assertEqual(self.written.count('</form>'), len(want))
        self.assertTrue(self.written.startswith('<form') and self.written.endswith('</form>'), 'something other than forms is in the file')
        self.assertEqual(re.sub(r'<form\b.*?</form>', '', self.written, flags=re.S), '', 'something sits between the forms')
        for tag in ('<html', '<head', '<title', '<body', '<main', '<a ', '<script', 'addlink', 'href='):
            self.assertNotIn(tag, self.written, f'{tag}: the forms have a page around them, or a link in them')
        for sec, f in self.templates.items():
            self.assertRegex(f, r'^<form class="add" id="add-%s" popover ' % re.escape(sec), f'{sec}: the form would not open over the page')
            self.assertIn(f'data-repo="{RS.REPO}"', f)
        self.assertFalse(os.path.exists(os.path.join(self.dir, 'forms.html')), 'the forms were written among the pages')
        # the file by its own name, and not a page whose name ends in the same letters (online-platforms.html)
        the_forms, named = re.compile(r'(?<![\w-])forms\.html'), []
        for sub in ('', 't', 'u', 'g'):
            for fn in os.listdir(os.path.join(self.dir, sub)):
                if fn.endswith('.html'):
                    with open(os.path.join(self.dir, sub, fn), encoding='utf-8') as fh: named += [fn] * bool(the_forms.search(fh.read()))
        self.assertEqual(named, [], 'a page links the forms as if they were a page')
        for name in ('pages_index.json', 'scores_index.json', 'claims_index.json'):
            with open(os.path.join(self.dir, 'data', name), encoding='utf-8') as fh: self.assertIsNone(the_forms.search(fh.read()), f'{name} lists the forms as a page')
        with open(os.path.join(self.dir, 'contribute.js'), encoding='utf-8') as fh: self.assertIn("'data/forms.html'", fh.read(), 'the script does not fetch the forms')

    def test_every_add_link_on_every_kind_of_page_opens_a_form_that_was_written_and_files_on_its_page(self):
        """Every page of every kind, and every topic: an Add link names a table and a side whose form is in
        data/forms.html, carries the id a link to the form uses, and goes with scripts off to the issue form with its
        own page, table and side filled in and nothing else, since every byte of it is repeated under every table.
        Wording a page changes rides on the link, and has to be wording of a field that form has."""
        import render_site as RS
        pages = [(self.c.kind(pid), self.c.key[pid], self.html[pid]) for pid in self.c.specs]
        for k in self.c.topics:
            with open(os.path.join(self.dir, 't', self.c.topic_href(k)), encoding='utf-8') as fh: pages.append(('topic', k, fh.read()))
        seen, worded = Counter(), Counter()
        for kind, key, h in pages:
            links = add_links(h)
            self.assertEqual(len(links), h.count('<button class="addlink" form="'), f'{key}: two Add links carry one id')
            for fid, a in links.items():
                sec, side = a['section'], a['side']
                self.assertIn(sec, RS.FORMS, f'{key}: {fid} names a table no form is for'); self.assertNotEqual(sec, 'belief')
                self.assertIn(side, ('agree', 'disagree'), f'{key}: {fid}')
                name = sec + ('-' + side if sec == 'argument' else '')
                self.assertEqual(fid, 'add-' + name, f'{key}: a link to #add-{name} would not land on this link')
                self.assertIn(name, self.templates, f'{key}: {fid} opens a form that was never written')
                self.assertEqual(a['q'], {'template': ['contribute.yml'], 'page': [key], 'section': [sec], 'side': [side]}, f'{key}: {fid}')
                self.assertTrue(a['href'].startswith(RS.NEW_ISSUE + '?template=contribute.yml&page='), f'{key}: {fid} goes to {a["href"]}')
                self.assertRegex(a['form'], r'\starget="_blank" rel="noopener">$', f'{key}: {fid}')
                self.assertTrue(a['text'].strip(), f'{key}: {fid} has no words')
                f = self.templates[name]
                self.assertLessEqual(set(a['o']), set(RS.SAID), f'{key}: {fid} hands its form wording the script does not place')
                if 'source' in a['o']: self.assertIn('name="source"', f, f'{key}: {fid} words a field its form does not have')
                if 'sides' in a['o']:
                    self.assertEqual(len(a['o']['sides']), 2, f'{key}: {fid}'); self.assertIn('<select id="%s-side" name="side"' % fid, f, f'{key}: {fid} names sides its form does not ask for')
                for said in a['o']: worded[said] += 1
                seen[kind] += 1
        for kind in ('belief', 'claim', 'interest', 'media', 'linkage', 'importance', 'uniqueness', 'equivalence', 'topic'):
            self.assertGreater(seen[kind], 0, f'no Add link on a {kind} page was read')
        for said in RS.SAID: self.assertGreater(worded[said], 0, f'no link that changes its form\'s {said} was read')

    def test_no_page_carries_a_form_its_link_can_open(self):
        """The forms were half of all the HTML on the site. The ones left on a page are the one that proposes a belief,
        where a topic is known, and the two on the list of works that pick their page from a list."""
        for pid in self.c.specs:
            self.assertLessEqual(set(forms_in(self.html[pid])), {'belief'}, f'{self.c.key[pid]} carries a form its link could have opened')
            if self.c.kind(pid) not in ('belief', 'claim'): self.assertNotIn('<form class="add"', self.html[pid], self.c.key[pid])
        for k in self.c.topics:
            with open(os.path.join(self.dir, 't', self.c.topic_href(k)), encoding='utf-8') as fh:
                self.assertLessEqual(set(forms_in(fh.read())), {'belief'}, f'topic {k} carries a form its link could have opened')
        with open(os.path.join(self.dir, 'media.html'), encoding='utf-8') as fh: media = fh.read()
        self.assertEqual(set(forms_in(media)), {'criterion', 'media'}); self.assertEqual(add_links(media), {})

    def test_a_claim_nobody_has_argued_is_a_small_page(self):
        """A claim page with nothing on it weighed 63,000 bytes, 37,000 of them forms nobody had opened, and there are
        thousands of such pages. They came to 40,000 once the forms were written
        once, and to 21,000 once the addresses, hover texts and the scoring table's working were too, which is what keeps
        the whole site under the size its host takes."""
        bare = [pid for pid in self.claims if self.c.kind(pid) == 'claim'
                and not any(any(v.values()) if isinstance(v, dict) else v for k, v in self.c.specs[pid].items() if k in ('args', 'evid', 'pred_true', 'pred_false'))
                and len(self.c.specs[pid].get('used_in') or []) <= 1]
        self.assertGreater(len(bare), 100, 'too few claims with nothing on them to say what one weighs')
        sizes = sorted(len(self.html[pid].encode('utf-8')) for pid in bare)
        self.assertLess(sizes[len(sizes) // 2], 23000, 'a claim page with nothing on it has grown back')
        self.assertLess(sizes[len(sizes) * 9 // 10], 26000, 'one bare claim page in ten is over the size its repeated parts were taken off to reach')
        for pid in bare[:50]:
            links = add_links(self.html[pid])
            self.assertLess(sum(len(a['tag']) + len(a['text']) + 4 for a in links.values()), 4500, f'{self.c.key[pid]}: its Add links have grown')

    def test_with_scripts_off_every_link_still_reaches_its_form(self):
        """Each Add link goes to GitHub's form for its table by itself, and every other link to one of those forms holds
        each field intake reads. Only the title is left to the script, and what needs scripts is on the guide."""
        from urllib.parse import parse_qs, urlsplit
        need = {'vote.yml': {'page', 'vote'}, 'stake.yml': {'page', 'kind', 'side'}, 'war.yml': {'page'}, 'market.yml': {'page'}, 'elsewhere.yml': {'page'}, 'outline.yml': set(),
                'contribute.yml': {'page', 'section', 'side'}}
        seen, titled = Counter(), 0
        for pid in self.claims:
            h, key = self.html[pid], self.c.key[pid]
            for href in re.findall(r'href="(https://github\.com/myklob/ideastockexchange/issues/new\?[^"]+)"', h):
                q = parse_qs(urlsplit(htmlmod.unescape(href)).query); form = q['template'][0]
                self.assertLessEqual(need[form], set(q), f'{key}: a link to {form} leaves a field empty: {href}')
                if 'title' not in q: self.assertLessEqual(len(href) - sum(len(q[k][0]) for k in ('page', 'on') if k in q), 230, f'{key}: {href} has grown')
                seen[form] += 1; titled += 'title' in q
        for form in ('vote.yml', 'stake.yml', 'war.yml', 'elsewhere.yml', 'outline.yml', 'contribute.yml'): self.assertGreater(seen[form], 0, f'no link to {form} was read')
        # a link whose claim the page does not have beside it keeps the title in its address, and there are few of those
        self.assertGreater(titled, 0); self.assertLess(titled / seen['vote.yml'], 0.1, 'the claim is written out again inside the votes')
        with open(os.path.join(self.dir, 'reading.html'), encoding='utf-8') as fh: guide = fh.read()
        part = readable(guide[guide.index('id="take-part"'):])
        for want in ('With scripts turned off', 'the words a number or a factor shows when pointed at'): self.assertIn(want, part[:6000])

    def test_the_words_every_page_shares_are_in_one_file(self):
        """A hover text that reads the same on every row, and the working of the Scoring Engine table, were a tenth of the
        site, one copy a page. page.js holds each once: every page loads it, every code a page uses is in it, and every
        line of every page's Scoring Engine has its working there and on the guide."""
        import reading as G, render_site as RS
        with open(os.path.join(self.dir, 'page.js'), encoding='utf-8') as fh: js = fh.read()
        shared = json.loads(re.search(r'var TIPS = (\{.*?\n\});', js, re.S).group(1))
        self.assertEqual(shared['engine'], G.ENGINE_LINES)
        self.assertEqual({k: shared[k] for k in RS.tips()}, RS.tips())
        self.assertEqual(len(set(RS.tips().values())), len(RS.tips()), 'one text has two codes')
        used, lines = set(), set()
        for key, h in self.html.items():
            name = key if isinstance(key, str) else self.c.key[key]
            self.assertRegex(h, r'<script src="(\.\./)?page\.js" defer></script>', f'{name} does not load what every page shares')
            used |= set(re.findall(r'\sdata-t="([^"]*)"', h))
            for t in set(re.findall(r'\stitle="([^"]*)"', h)): self.assertNotIn(htmlmod.unescape(t), RS.tips().values(), f'{name} writes a shared text out in full')
            i = h.find('class="plain engine"')
            if i > 0: lines |= {htmlmod.unescape(x) for x in re.findall(r'<td class="t">([^<]*)</td>', h[i:h.index('</table>', i)])}
        self.assertGreater(len(used), 20, 'hardly any page names a shared text, so this checked nothing')
        self.assertLessEqual(used, set(RS.tips()))
        self.assertGreater(len(lines), 30); self.assertEqual(lines - set(G.ENGINE_LINES), set(), 'a line of the Scoring Engine has no working anywhere')
        self.assertEqual(set(G.ENGINE_LINES) - lines, set(), 'the guide explains a line no page has')

    def test_the_whole_site_fits_its_host(self):
        """GitHub Pages publishes at most 1 GB. A publish stops a tenth short of that, and says what to do."""
        import render_site as RS
        size = RS.site_size(self.dir)
        self.assertGreater(size, 100e6); self.assertEqual(RS.size_fault(size), '', 'the site is too big to publish')
        self.assertIn('Never remove an entry', RS.size_fault(RS.SIZE_LIMIT + 1)); self.assertLess(RS.SIZE_LIMIT, 1e9)

    def test_the_page_says_once_how_to_take_part_and_links_the_rest(self):
        """The note under the Contribute heading says what a form does and the account it needs, in a sentence or two,
        and links the guide page for what happens after the button and the ways in without a form or an account."""
        import render_site as RS
        for pid in self.claims:
            h, key = self.html[pid], self.c.key[pid]
            self.assertEqual(h.count('id="take-part"'), 1, f'{key} does not say once how to take part')
            i = h.find('id="take-part"'); note = h[i:h.find('</p>', i)]
            self.assertIn('https://github.com/signup', note, f'{key} does not say where to get an account')
            self.assertIn('href="../reading.html#take-part"', note, f'{key} does not link the rest of how to take part')
            self.assertLess(len(readable(note).split()), 60, f'{key}: the note has grown back into an explanation')
            # an explanation goes under what it explains: each table ends with its own Add link, and how the forms work is
            # said once, under the Contribute heading at the foot, not in a paragraph a reader has to pass to reach the reasons
            self.assertRegex(h[h.rfind('<section', 0, i):i],
                             r'^<section\b[^>]*><h2\b[^>]*><span>Contribute</span>(?:<a\b[^>]*>[^<]*</a>)?</h2><p\b[^>]*$',
                             f'{key}: how to take part is not the first thing under the Contribute heading')
            self.assertGreater(i, h.rfind('Reasons to disagree'), f'{key}: how to take part is explained above the reasons')
        with open(os.path.join(self.dir, 'reading.html'), encoding='utf-8') as fh: guide = fh.read()
        part = guide[guide.find('id="take-part"'):]; part = part[:part.find('</section>')]
        for want in ('https://github.com/signup', 'rather use git', 'Copy as text', RS.NEXT_NOTE, 'Respond to this argument'):
            self.assertIn(want, part, f'the guide lost {want!r}')

    def test_every_argument_row_takes_a_vote_on_whether_it_bears_here_and_one_with_an_importance_page_on_whether_it_matters(self):
        """A reader can vote on an argument as an argument, not only on whether its claim is true. Every row that
        is a page takes strong or weak on its linkage to this page, as a vote on the claim with `on` set to this
        page, whether or not anybody has written a linkage page for it yet; a row with an importance page also
        takes high or low on its importance, which is a vote on that page. Each pair is led by the name of the
        score it is a vote about (Truth, Linkage, Importance), the word the row's own line uses, and never by a
        phrase of its own such as "Matters here" (the owner, December 2026, on "Linkage here")."""
        from ise_tables import is_page
        rows = imps = 0
        for pid in self.claims:
            h, sp, here = self.html[pid], self.c.specs[pid], self.c.key[pid]
            before = rows
            for d in sp['args']['agree'] + sp['args']['disagree']:
                if not is_page(d.get('id')) or d['id'] == pid: continue
                k = self.c.key[d['id']]
                for v, w in (('agree', 'strong'), ('disagree', 'weak')):
                    self.assertIn(f'page={k}&amp;vote={v}&amp;on={here}" rel="nofollow"><span class="sr">{w}</span>', h, f'{here}: no {w} on whether {k} bears here')
                rows += 1
                if is_page(d.get('imp')):
                    ik = self.c.key[d['imp']]
                    self.assertIn(f'page={ik}&amp;vote=agree" rel="nofollow"><span class="sr">high</span>', h, f'{here}: no vote on the importance of {k}')
                    imps += 1
            if rows > before:
                self.assertIn('<span class="vl">Linkage:</span>', h)
                self.assertIn('title="Strong: it bears on this page (', h, f'{here}: a row filed here does not say so')
        self.assertGreater(rows, 0)
        self.assertGreater(imps, 0, 'no argument row has an importance page, so that half was not checked')

    def test_every_row_that_is_a_page_takes_a_vote_whatever_its_table(self):
        """Not only the argument rows: a finding, a prediction, a criterion, a cost, an interest, a law or a
        person on the record is a page, and a page can be voted on where it is read."""
        from ise_tables import is_page
        found = {k: 0 for k in ('evid', 'pred_true', 'criteria', 'benefits', 'int_sup', 'law_for', 'falsify_for', 'people_for')}
        for pid in self.claims:
            h, sp = self.html[pid], self.c.specs[pid]
            rows = list(sp['evid']['for']) + list(sp.get('pred_true', [])) + list(sp.get('criteria', [])) + list(sp.get('benefits', [])) \
                + list(sp.get('int_sup', [])) + list(sp.get('law_for', [])) + list(sp.get('falsify_for', [])) + list(sp.get('people_for', []))
            for d in rows:
                if not is_page(d.get('id')): continue
                k = self.c.key[d['id']]
                self.assertIn(f'page={k}&amp;vote=agree" rel="nofollow"><span class="sr">Feels true</span>', h, f'{self.c.key[pid]}: the row for {k} has no vote link')
            for name, lst in (('evid', sp['evid']['for']), ('pred_true', sp.get('pred_true', [])), ('criteria', sp.get('criteria', [])), ('benefits', sp.get('benefits', [])),
                              ('int_sup', sp.get('int_sup', [])), ('law_for', sp.get('law_for', [])), ('falsify_for', sp.get('falsify_for', [])), ('people_for', sp.get('people_for', []))):
                found[name] += sum(1 for d in lst if is_page(d.get('id')))
        for name, n in found.items(): self.assertGreater(n, 0, f'no {name} row is a page, so that table was not checked')

    def test_the_vote_count_links_to_the_votes_themselves(self):
        """A page that has votes links, on its heading line, to the issues that recorded each of them."""
        import render_site as RS
        voted = [k for k in self.c.votes if k in self.c.tabs]
        self.assertTrue(voted, 'nothing is voted on, so the count line is untested')
        for key in voted:
            h = self.html[self.c.tabs[key]]
            h1 = re.search(r'<h1[^>]*>(.*?)</h1>', h, re.S).group(1)
            self.assertIn(f'href="{RS.votes_search(key).replace("&", "&amp;")}" rel="nofollow">see who voted</a>', h1, f'{key}: the count does not link to its votes')

    def test_linkage_importance_uniqueness_interest_media_and_equivalence_pages_take_part_too(self):
        """These pages carry arguments and are read by the belief pages; they take a vote on the heading line, a
        form under each argued table, a vote on each row that is a page, and a Contribute line naming the
        repository, like a belief page does."""
        import render_site as RS
        checked = {}
        for pid in self.c.specs:
            k = self.c.kind(pid)
            if k in ('belief', 'claim'): continue
            h, key = self.html[pid], self.c.key[pid]
            h1 = re.search(r'<h1[^>]*>(.*?)</h1>', h, re.S).group(1)
            sp = self.c.specs[pid]
            if k == 'linkage' and sp.get('x') in self.c.specs and sp.get('y') in self.c.specs and sp.get('typ') != 'Interest':
                # a linkage page asks whether its row bears on its page: the heading takes that vote, the one the row takes
                x, y = self.c.key[sp['x']], self.c.key[sp['y']]
                for v, w in (('agree', 'strong'), ('disagree', 'weak')):
                    self.assertIn(f'page={x}&amp;vote={v}&amp;on={y}" rel="nofollow"><span class="sr">{w}</span>', h1, f'{key} has no {w} vote on whether {x} bears on {y}')
                self.assertIn('<span class="vl">Linkage:</span>', h1, f'{key}: the heading vote on linkage is not headed by the word the rows use')
                self.assertIn('title="Strong: it bears on “', h1, f'{key}: the heading vote does not name the conclusion it is about')
            else:
                for v in ('agree', 'disagree'):
                    self.assertIn(f'page={key}&amp;vote={v}" rel="nofollow"><span class="sr">{"Feels true" if v == "agree" else "Feels false"}</span>', h1, f'{key} ({k}) has no {v} vote on its heading line')
            links = add_links(h)
            if k == 'importance': self.assertIn('add-interest_listing', links, f'{key} has no link to add an interest at stake')
            else:
                self.assertIn('add-argument-agree', links, f'{key} ({k}) has no link to add a reason to agree'); self.assertIn('add-argument-disagree', links)
                for a in (links['add-argument-agree'], links['add-argument-disagree']): self.assertEqual(a['q']['page'], [key], f'{key}: a reason would be filed somewhere else')
            if k == 'media': self.assertIn('add-impact', links, f'{key} has no link to add a reason about its reach')
            self.assertIn('<span>Contribute</span>', h, f'{key} ({k}) has no Contribute section')
            self.assertIn('href="https://github.com/myklob/ideastockexchange"', h, f'{key} does not link the repository')
            self._votes_are_explained_at_the_foot(h, key)
            self.assertNotIn(RS.VOTE_NOTE, h, f'{key} ({k}): the longer account of a vote is back on the page')
            i = h.find('id="take-part"')
            self.assertRegex(h[h.rfind('<section', 0, i):i], r'^<section\b[^>]*><h2\b[^>]*><span>Contribute</span>(?:<a\b[^>]*>[^<]*</a>)?</h2><p\b[^>]*$',
                             f'{key} ({k}): how to take part is not the first thing under the Contribute heading')
            self.assertIn('id="take-part"', h); self.assertIn('<script src="../contribute.js" defer></script>', h, f'{key} carries forms and not the script')
            for d in self.c.specs[pid]['args']['agree'] + self.c.specs[pid]['args']['disagree']:
                if d.get('id') in self.c.specs:
                    self.assertIn(f'page={self.c.key[d["id"]]}&amp;vote=agree" rel="nofollow"><span class="sr">Feels true</span>', h, f'{key}: a reason row has no vote link')
            checked[k] = checked.get(k, 0) + 1
        for k in ('linkage', 'importance', 'uniqueness', 'interest', 'media', 'equivalence'):
            self.assertGreater(checked.get(k, 0), 0, f'no {k} page in the build, so that kind was not checked')

    def test_the_media_and_stake_pages_say_how_to_contribute(self):
        for name in ('media', 'interests'):
            with open(os.path.join(self.dir, name + '.html')) as fh: h = fh.read()
            i = h.find('Contribute:'); self.assertGreater(i, 0, f'{name}.html has no Contribute line')
            self.assertIn('href="https://github.com/myklob/ideastockexchange"', h[i:], f'{name}.html does not link the repository')

    def test_every_cell_of_a_topic_page_has_a_form_that_files_a_row_in_it(self):
        import intake
        filled = [k for k in self.c.topics if self.c.topic_has_content(k) and self.c.topic_has_sides(k)]
        self.assertTrue(filled)
        for k in filled:
            with open(os.path.join(self.dir, 't', self.c.topic_href(k))) as fh: h = fh.read()
            links, forms = add_links(h), self.templates
            for sec in intake.TOPIC_SECTIONS:
                self.assertIn('add-' + sec, links, f'topic {k} has no link for its {sec} cells')
                self.assertEqual(links['add-' + sec]['q'], {'template': ['contribute.yml'], 'page': [k], 'section': [sec], 'side': ['agree']}, f'topic {k} {sec}')
                self.assertIn(sec, forms, f'the form for a topic\'s {sec} cells was never written')
                f = forms[sec]
                self.assertIn('name="page"', f); self.assertIn(f'name="section" value="{sec}"', f)
                self.assertLessEqual(self._names(f), self.CONTRIBUTE_FIELDS)
                if sec in intake.CATEGORIES:
                    for cat in intake.CATEGORIES[sec]: self.assertIn(f'<option value="{cat}">', f, f'{sec}: the form cannot file in {cat}')
            self.assertIn('name="category" required', forms['rung'], 'a rung is typed, so its category is required')

    def test_a_form_for_a_side_sets_the_side_the_script_reads(self):
        """contribute.js reads data-side at submit time. A form with a side switch has to keep that attribute
        in step with the switch, and one without has to carry the side as a field, or the no-script GET and
        the scripted submit disagree about which side the row is on."""
        self.assertGreater(len(self.templates), 30)
        for sec, f in self.templates.items():
            side = re.search(r'data-side="(agree|disagree)"', f)
            self.assertIsNotNone(side, f'{sec} has no data-side')
            self.assertEqual(side.group(1), 'disagree' if sec.endswith('-disagree') else 'agree', sec)
            if '<select id="add-%s-side"' % sec in f:
                self.assertIn("this.form.setAttribute('data-side',this.value)", f)
                self.assertIn(f'<option value="{side.group(1)}" selected>', f)
            else:
                self.assertIn(f'<input type="hidden" name="side" value="{side.group(1)}">', f)
        # the link says which side its form opens on, and its own address, where it goes with scripts off, says the same
        seen = Counter()
        for pid in self.claims[:20]:
            for fid, a in add_links(self.html[pid]).items():
                self.assertEqual(a['q']['side'], [a['side']], f'{self.c.key[pid]} {fid}: the link and its address name different sides')
                self.assertEqual(a['side'], 'disagree' if fid.endswith('-disagree') else 'agree', f'{self.c.key[pid]} {fid}')
                seen[a['side']] += 1
        self.assertGreater(seen['agree'], 0); self.assertGreater(seen['disagree'], 0)

    def _votes_are_explained_at_the_foot(self, h, key):
        """The owner, December 2026, of "Votes never move a score." under every heading: "It is weird to say this, and
        not have it be near the discussion of the vote." It is said once, with how to take part."""
        i = h.find('id="votes-note"')
        self.assertGreater(i, h.find('id="take-part"'), f'{key} does not say with how to take part what a vote measures')
        self.assertEqual(h[h.rfind('<section', 0, i):i].count('<span>Contribute</span>'), 1, f'{key}: the note on votes is outside Contribute')
        self.assertEqual(h.count('id="votes-note"'), 1)
        self.assertNotRegex(h[:h.find('<section')], r'(?i)votes? (?:never|does not|do not|cannot) move', f'{key} explains votes at the top of the page')
        self.assertNotIn('<p class="meta"></p>', h, f'{key} has an empty line under its heading')

    def test_the_heading_line_carries_the_two_vote_links_and_the_page_says_they_are_not_a_score(self):
        import render_site as RS
        for pid in self.claims:
            h, key = self.html[pid], self.c.key[pid]
            h1 = re.search(r'<h1>(.*?)</h1>', h, re.S).group(1)
            self.assertLess(h1.find('class="hs"'), h1.find('class="votes"'), f'{key}: the votes come before the score badge')
            for v in ('agree', 'disagree'):
                url = RS.vote_url(key, v).replace('&', '&amp;')
                self.assertIn(f'href="{url}" rel="nofollow"><span class="sr">{"Feels true" if v == "agree" else "Feels false"}</span>', h1,
                              f'{key} has no {v} vote link on its heading line')
                self.assertIn(f'class="vote {"up" if v == "agree" else "down"}"', h1, f'{key}: the {v} link is not a thumb')
            self._votes_are_explained_at_the_foot(h, key)
            self.assertNotIn(RS.VOTE_NOTE, h, f'{key}: the longer account of a vote is back on the page')
            n = self.c.votes.get(key)
            self.assertEqual(thumbs(h1)[0], (n['agree'], n['disagree']) if n else (0, 0), f'{key}: the thumbs show the wrong counts')
            if not n: self.assertNotIn('class="vn"', h1, f'{key} links to votes it does not have')

    def test_every_argument_row_that_is_a_page_carries_its_own_two_vote_links(self):
        """The brief asks for a small agree/disagree on each argument row, not only on the heading line."""
        from ise_tables import is_page
        checked = 0
        for pid in self.claims:
            h, sp = self.html[pid], self.c.specs[pid]
            trees = re.search(r'<h2><span>(?:Argument Trees|Is it true\?)</span>.*?</section>', h, re.S)
            for d in sp['args']['agree'] + sp['args']['disagree']:
                if not is_page(d.get('id')): continue
                k = self.c.key[d['id']]
                self.assertIsNotNone(trees, f'{self.c.key[pid]} has argument rows but no scored table')
                for v in ('agree', 'disagree'):
                    self.assertIn(f'page={k}&amp;vote={v}" rel="nofollow"><span class="sr">{"Feels true" if v == "agree" else "Feels false"}</span>', trees.group(0),
                                  f'{self.c.key[pid]}: the row for {k} has no {v} vote link')
                checked += 1
        self.assertGreater(checked, 0)

    def test_the_claims_index_covers_every_claim_and_points_at_pages_that_exist(self):
        with open(os.path.join(self.dir, 'data', 'claims_index.json')) as fh: d = json.load(fh)
        self.assertEqual(d['count'], len(d['claims']))
        keys = {r['key'] for r in d['claims']}
        expected = {self.c.key[p] for p in self.indexed if (self.c.text(p) or '').strip()}
        self.assertEqual(keys, expected, 'the index does not hold exactly the belief, claim and interest pages with text')
        self.assertIn('interest', {r['kind'] for r in d['claims']}, 'the index carries no interests, so the interest forms cannot see a duplicate')
        for r in d['claims']:
            self.assertEqual(set(r), {'key', 'kind', 'text', 'page', 'belief', 'draft'}, f'{r["key"]}: not the contract shape')
            self.assertIn(r['kind'], ('belief', 'claim', 'interest')); self.assertTrue(r['text'].strip())
            self.assertFalse(r['draft'], f'{r["key"]} is a draft in an ungated build')
            self.assertEqual(r['page'], f'p/{r["key"]}.html')
            self.assertTrue(os.path.exists(os.path.join(self.dir, r['page'])), f'{r["page"]} does not exist')
            if r['belief'] is not None: self.assertIn(r['belief'], keys, f'{r["key"]} sits under a belief that is not in the index')
        self.assertEqual({r['key'] for r in d['claims'] if r['kind'] == 'belief'}, {self.c.key[b] for b in self.c.beliefs})

    def test_the_script_is_copied_and_referenced_from_every_page_that_carries_a_form(self):
        self.assertTrue(os.path.exists(os.path.join(self.dir, 'contribute.js')), 'contribute.js was not copied beside the pages')
        with open(os.path.join(self.dir, 'contribute.js')) as fh: self.assertIn('ISEContribute', fh.read())
        seen = 0
        for sub in ('', 'p', 't', 'g'):
            for fn in os.listdir(os.path.join(self.dir, sub)):
                if not fn.endswith('.html'): continue
                with open(os.path.join(self.dir, sub, fn)) as fh: h = fh.read()
                if '<form class="add"' not in h and 'class="addlink"' not in h: continue
                seen += 1
                self.assertIn(f'<script src="{"../" if sub else ""}contribute.js" defer></script>', h, f'{sub}/{fn} carries a form or an Add link and not the script')
        self.assertGreater(seen, len(self.claims), 'the Add links are not on the belief pages plus the topic and home pages')

    def test_the_topic_pages_and_the_home_page_propose_a_belief(self):
        for k in self.c.topics:
            with open(os.path.join(self.dir, 't', self.c.topic_href(k))) as fh: h = fh.read()
            f = self._forms(h).get('belief')
            self.assertIsNotNone(f, f'topic {k} has no propose-a-belief form')
            self.assertIn('name="template" value="belief.yml"', f); self.assertIn('name="labels" value="belief"', f)
            self.assertIn(f'name="topic" value="{k}"', f, f'topic {k} does not prefill itself as the topic')
            self.assertLessEqual(self._names(f), self.BELIEF_FIELDS)
            self.assertIn('data-index="../data/claims_index.json"', f)
            self.assertIn('rather use git', h, f'topic {k} lost the sentence for people who prefer git')
        # A visitor with a belief of their own arrives on the home page or the topics list, and the form was only at the
        # foot of a belief or topic page (December 2026). These two leave the topic to be typed.
        for name in ('index.html', 'topics.html'):
            with open(os.path.join(self.dir, name)) as fh: h = fh.read()
            f = self._forms(h).get('belief')
            self.assertIsNotNone(f, f'{name} has no propose-a-belief form')
            self.assertIn('name="template" value="belief.yml"', f)
            self.assertIn('id="add-belief"', f, f'{name}: links to #add-belief open nothing')
            self.assertLessEqual(self._names(f), self.BELIEF_FIELDS)
            self.assertIn('data-index="data/claims_index.json"', f)
        # and a search that finds nothing leads to it, on the home page and above the Scores list
        home = self.html['index.html']; card = home[home.index('<span>Search</span>'):]; card = card[:card.index('</section>')]
        self.assertIn('id="add-belief"', card, 'the form is not in the Search card, whose empty result points below')
        self.assertIn('you can propose one below', card)
        with open(os.path.join(self.dir, 'all.html')) as fh: self.assertIn('index.html#add-belief', fh.read())
        for b in self.c.beliefs:
            if self.c.topic_of(b): self.assertIn('belief', self._forms(self.html[b]), f'{self.c.key[b]} has no propose-a-belief form under Related Beliefs')

    def test_the_forms_cannot_scroll_sideways(self):
        import render_site as RS
        rule = re.search(r'\n\.add\{([^}]*)\}', RS.CSS).group(1)
        self.assertIn('width:100%', rule); self.assertIn('max-width:100%', rule)
        fields = re.search(r'\.add textarea,\.add input:not\(\[type=hidden\]\),\.add select\{([^}]*)\}', RS.CSS).group(1)
        self.assertIn('width:100%', fields); self.assertIn('max-width:100%', fields)
        self.assertIn('.sides>*{min-width:0}', RS.CSS, 'a side column may grow past its half of the page')

    def test_lists_says_what_the_votes_card_would_show(self):
        with open(os.path.join(self.dir, 'lists.html')) as fh: lists = fh.read()
        self.assertIn('id="votes"', lists)
        sec = lists[lists.find('id="votes"'):]; sec = sec[:sec.find('</section>')]
        self.assertIn('never move a score', sec)


class TestVotesAreShownAndNeverCounted(unittest.TestCase):
    """A small corpus built twice, once with a votes table and once without. With votes the heading line shows
    the counts and the home page has the card that ranks the gap between people and the analysis; without,
    neither exists. Either way every truth score is identical, because a vote is not an argument."""

    @classmethod
    def setUpClass(cls):
        import tempfile
        import ise_tables as IT, render_site as RS
        pages = [dict(key='a', kind='belief', text='Cities should plant more trees.', topic='t'),
                 dict(key='b', kind='belief', text='Cities should pave their parks.', topic='t'),
                 dict(key='r1', kind='claim', text='Trees cool the streets beneath them.', parent='a'),
                 dict(key='r2', kind='claim', text='Trees cost money to water and prune.', parent='a'),
                 dict(key='e1', kind='claim', text='Shaded streets measure cooler than bare ones.', parent='a'),
                 dict(key='c1', kind='claim', text='Summer street temperature is a fair yardstick for tree planting.', parent='a'),
                 dict(key='p1', kind='claim', text='Planted blocks will read cooler within five years.', parent='a'),
                 dict(key='k1', kind='claim', text='Cooler streets reduce heat illness.', parent='a'),
                 dict(key='i1', kind='interest', text='Residents need cool streets in summer.', parent='a'),
                 dict(key='s1', kind='claim', text='Parks cost more to keep than pavement.', parent='b'),
                 dict(key='e2', kind='claim', text='Pruning crews bill the city for every street tree each year.', parent='r2')]
        edges = [dict(page='a', section='argument', side='agree', claim='r1'), dict(page='a', section='argument', side='disagree', claim='r2'),
                 dict(page='r2', section='evidence', side='agree', claim='e2'),
                 dict(page='a', section='evidence', side='agree', claim='e1', source='City survey, 2020',
                      extra='url: https://city.example/survey | checked: 2026-09-01 | added_by: ann | added: 2026-09-02'),
                 dict(page='a', section='criterion', claim='c1'),
                 dict(page='a', section='prediction', side='agree', claim='p1'),
                 dict(page='a', section='cba', side='agree', claim='k1', category='cases', magnitude='10'),
                 dict(page='a', section='interest', side='agree', claim='i1'), dict(page='a', section='similar', side='extreme', claim='b'),
                 dict(page='b', section='argument', side='agree', claim='s1')]
        topics = [dict(key='t', name='Cities', parent='', definition='', scope='', axis='')]
        cls.with_votes = tempfile.mkdtemp(); IT.write_csv(pages, edges, cls.with_votes, topics=topics)
        # the last two rows are votes on whether r1 bears on a, the same login twice: the later one counts
        with open(os.path.join(cls.with_votes, 'votes.csv'), 'w') as fh:
            fh.write('key,login,vote,issue,date,on\n'
                     'a,u1,agree,1,2026-09-01,\na,u1,disagree,5,2026-09-03,\na,u2,agree,2,2026-09-02,\na,u3,agree,3,2026-09-02,\n'
                     'r1,u2,disagree,4,2026-09-02,\nb,u1,agree,6,2026-09-04,\nnot-a-page,u1,agree,7,2026-09-04,\n'
                     'r1,u4,agree,8,2026-09-05,a\nr1,u4,disagree,9,2026-09-06,a\n')
        cls.without = tempfile.mkdtemp(); IT.write_csv(pages, edges, cls.without, topics=topics)
        cls.out_v, cls.out_n = tempfile.mkdtemp(), tempfile.mkdtemp()
        cls.cv, cls.broken_v = RS.build(cls.with_votes, cls.out_v, gate=True)
        cls.cn, cls.broken_n = RS.build(cls.without, cls.out_n, gate=True)

    @classmethod
    def tearDownClass(cls):
        for d in ('with_votes', 'without', 'out_v', 'out_n'): shutil.rmtree(getattr(cls, d, ''), ignore_errors=True)

    def _page(self, out, name):
        with open(os.path.join(out, name)) as fh: return fh.read()

    def test_one_row_per_login_and_the_latest_wins(self):
        self.assertEqual(self.cv.votes['a'], {'agree': 2, 'disagree': 1})
        self.assertEqual(self.cv.votes['r1'], {'agree': 0, 'disagree': 1}, 'a vote on whether r1 bears on a was counted as a vote on r1')
        self.assertEqual(self.cn.votes, {})

    def test_a_vote_on_whether_a_row_bears_on_its_page_is_counted_apart_and_shown_on_that_row(self):
        self.assertEqual(self.cv.relevance, {('r1', 'a'): {'agree': 0, 'disagree': 1}})
        h = self._page(self.out_v, 'p/a.html')
        i = h.find('<span class="vl">Linkage:</span>'); self.assertGreater(i, 0)
        self.assertIn('page=r1&amp;vote=agree&amp;on=a" rel="nofollow"><span class="sr">strong</span>', h)
        self.assertIn((0, 1), thumbs(h, 'votes rel'))
        self.assertNotIn((0, 1), thumbs(self._page(self.out_v, 'p/r1.html'), 'votes rel'), 'the count of a vote about page a is shown on r1 itself')
        self.assertEqual(set(thumbs(self._page(self.out_n, 'p/a.html'))), {(0, 0)})

    def test_a_finding_filed_under_a_reason_takes_its_bears_vote_about_that_reason(self):
        """The Evidence Ledger on a also lists e2, which is filed under the reason r2. It is a row on r2's page,
        not on a, so its vote on whether it bears names r2; naming a would ask about a row that is not there, and
        intake would refuse the vote."""
        h = self._page(self.out_v, 'p/a.html')
        self.assertIn('page=e2&amp;vote=agree&amp;on=r2"', h)
        self.assertNotIn('page=e2&amp;vote=agree&amp;on=a"', h)
        self.assertIn('page=e1&amp;vote=agree&amp;on=a"', h)
        # the hover names the page the vote is about when it is not the page being read
        for k, on in (('e2', '“Trees cost money to water and prune”'), ('e1', 'this page')):
            m = re.search(rf'<a class="vote up" title="([^"]*)" href="[^"]*page={k}&amp;vote=agree&amp;on=', h)
            self.assertTrue(m, f'no relevance thumb for {k}')
            self.assertTrue(m.group(1).startswith(f'Strong: it bears on {on} ('), m.group(1))

    def test_a_row_shows_where_its_source_is_and_who_added_it(self):
        """The address and the day it was checked sit under the finding in the Evidence Ledger, with who added
        the row linked to their page on this site; a row that carries none of these shows nothing extra."""
        h = self._page(self.out_v, 'p/a.html')
        line = re.search(r'<div class="src prov">(.*?)</div>', h).group(1)
        self.assertEqual(line, '<a href="https://city.example/survey" rel="nofollow noopener">read the source</a>; checked 2026-09-01; '
                               'added by <a href="../u/ann.html">@ann</a> on 2026-09-02')
        self.assertEqual(h.count('class="src prov"'), 1, 'a row with no provenance grew a line')
        import render_site as RS
        self.assertEqual(RS.provenance_line({'url': 'javascript:alert(1)'}), '<div class="src prov">Where to read it: javascript:alert(1)</div>', 'what is not a web address is words and never a link')
        self.assertEqual(RS.provenance_line({'added': '2026-01-02'}), '<div class="src prov">Added 2026-01-02</div>')

    def test_the_counts_sit_on_the_heading_line_and_are_called_votes_not_a_score(self):
        h1 = re.search(r'<h1>(.*?)</h1>', self._page(self.out_v, 'p/a.html'), re.S).group(1)
        self.assertEqual(thumbs(h1), [(2, 1)])
        self.assertIn('class="hs"', h1)
        self.assertIn('who voted</a>', h1)
        for out, page in ((self.out_n, 'p/a.html'), (self.out_v, 'p/r2.html')):
            h1 = re.search(r'<h1>(.*?)</h1>', self._page(out, page), re.S).group(1)
            self.assertEqual(thumbs(h1), [(0, 0)], f'{page}: a page nobody voted on shows a count')
            self.assertNotIn('who voted', h1)

    def test_one_vote_is_a_count_and_the_share_waits_for_enough_voters(self):
        """One vote is always 100% or 0%, and a gap from the analysis built on it says nothing. The counts are
        shown from the first vote; the share and the gap appear on the heading line only once MIN_VOTERS people
        have voted, which is the same threshold the ranked list uses."""
        a = re.search(r'<h1>(.*?)</h1>', self._page(self.out_v, 'p/a.html'), re.S).group(1)
        self.assertIn('67% of voters say it feels true vs a truth score of', a)
        r1 = re.search(r'<h1>(.*?)</h1>', self._page(self.out_v, 'p/r1.html'), re.S).group(1)
        self.assertEqual(thumbs(r1), [(0, 1)])
        self.assertNotIn('of voters agree', r1, 'one vote is shown as a share with a gap')

    def test_no_vote_moves_any_score(self):
        for pid in self.cv.specs:
            self.assertEqual(self.cv.truth(pid), self.cn.truth(pid), f'{self.cv.key[pid]}: a vote moved the truth score')
            self.assertEqual(self.cv.stats(pid)['belief'], self.cn.stats(pid)['belief'])

    def test_the_home_card_appears_only_once_somebody_has_voted(self):
        import render_site as RS
        with_ = self._page(self.out_v, 'index.html'); without = self._page(self.out_n, 'index.html')
        self.assertIn('<span>Votes vs the analysis</span>', with_)
        self.assertIn('href="lists.html#votes"', with_)
        self.assertNotIn('Votes vs the analysis', without)
        self.assertNotIn('lists.html#votes', without)
        ranked = RS.disagreement(self.cv)
        # r1 has one vote and a wider gap, but one person's vote ranks nothing: a claim enters the card at MIN_VOTERS
        self.assertEqual([self.cv.key[p] for p, *_ in ranked], ['a'], 'a claim with fewer than MIN_VOTERS votes is ranked, or the one with enough is not')
        i = with_.find('Votes vs the analysis'); card = with_[i:with_.find('</section>', i)]
        self.assertNotIn('href="p/r1.html"', card, 'a claim one person voted on is ranked against the analysis')
        self.assertIn('href="p/a.html"', card)
        # the card ranks beliefs and claims, and the one it lists here is a belief: its column is not headed Claim
        self.assertEqual(self.cv.kind(self.cv.tabs['a']), 'belief')
        self.assertEqual([strip(x).strip() for x in re.findall(r'<th\b[^>]*>(.*?)</th>', card, re.S)], ['#', 'Belief or claim', 'Gap'])
        self.assertNotIn('href="p/b.html"', card, 'a draft is ranked on the home page')
        self.assertEqual(with_.count('<section'), with_.count('<section class="card"'))

    def test_a_vote_is_on_the_home_page_the_day_it_is_cast(self):
        """One person's vote ranks nothing against the analysis, but it is not invisible: the Recently voted card
        lists the pages anyone has voted on, newest first, with the count each way. Like every card it takes only
        pages over the home page's engagement bar, so a claim with one vote and nothing argued under it stays off
        the home page; its own page still shows the vote."""
        import render_site as RS
        with_ = self._page(self.out_v, 'index.html'); without = self._page(self.out_n, 'index.html')
        self.assertIn('<span>Recently voted</span>', with_); self.assertNotIn('Recently voted', without)
        self.assertIn('href="lists.html#voted"', with_); self.assertNotIn('lists.html#voted', without)
        i = with_.find('<span>Recently voted</span>'); card = with_[i:with_.find('</section>', i)]
        a, r1 = self.cv.tabs['a'], self.cv.tabs['r1']
        self.assertTrue(self.cv.engaged.home(a)); self.assertFalse(self.cv.engaged.home(r1), 'r1 clears the bar, so leaving it off is untested')
        self.assertIn('href="p/a.html"', card); self.assertNotIn('href="p/r1.html"', card, 'a page under the engagement bar is on the home page')
        self.assertNotIn('href="p/b.html"', card, 'an unpublished draft is listed')
        # a vote can be on a page of any kind, and the one listed here is a belief: its column is not headed Claim
        self.assertEqual([strip(x).strip() for x in re.findall(r'<th\b[^>]*>(.*?)</th>', card, re.S)], ['#', 'Page', 'Votes'])
        # the number column is the count of votes; the line under the claim says the share and the date once
        # MIN_VOTERS people have voted, and the plain counts before that, because one vote is always 0% or 100%
        self.assertIn('67% feel it is true, last on 2026-09-03', card)
        self.assertEqual(RS.vote_count_words(self.cv.votes['r1']), 'feels true 0, feels false 1', 'one vote is shown as a share')
        self.assertRegex(card, r'<td class="sc">3</td>')
        self.assertEqual([self.cv.key[p] for p, *_ in RS.recently_voted(self.cv)], ['a', 'r1'], 'not newest vote first')
        self.assertIn(RS.VOTE_NOTE, card)
        with open(os.path.join(self.out_v, 'lists.html')) as fh: lists = fh.read()
        self.assertIn('id="voted"', lists)

    def test_the_votes_ride_along_in_every_export(self):
        import sqlite3
        with open(os.path.join(self.out_v, 'data', 'ise.json')) as fh: j = json.load(fh)
        rows = {(v['key'], v['login']): v for v in j['votes']}
        self.assertEqual(rows[('a', 'u1')]['vote'], 'disagree', 'the export carries an earlier vote, not the latest')
        self.assertEqual(rows[('a', 'u1')]['issue'], 5)
        self.assertEqual(len(j['votes']), 7)
        self.assertEqual(rows[('r1', 'u4')]['on_page'], 'a'); self.assertEqual(rows[('a', 'u1')]['on_page'], '')
        con = sqlite3.connect(os.path.join(self.out_v, 'data', 'ise.sqlite'))
        self.assertEqual(con.execute('SELECT COUNT(*) FROM vote').fetchone()[0], 7)
        self.assertEqual(con.execute("SELECT vote FROM vote WHERE key='r1' AND on_page='a'").fetchone()[0], 'disagree')
        self.assertEqual(con.execute("SELECT vote FROM vote WHERE key='a' AND login='u1'").fetchone()[0], 'disagree')
        con.close()
        with open(os.path.join(self.out_v, 'data', 'ise.xml')) as fh: self.assertEqual(fh.read().count('<vote '), 7)
        with open(os.path.join(self.out_n, 'data', 'ise.json')) as fh: self.assertEqual(json.load(fh)['votes'], [])

    def test_the_claims_index_covers_the_drafts_and_says_which_they_are(self):
        with open(os.path.join(self.out_v, 'data', 'claims_index.json')) as fh: d = json.load(fh)
        by = {r['key']: r for r in d['claims']}
        self.assertEqual(set(by), {'a', 'b', 'r1', 'r2', 'e1', 'e2', 'c1', 'p1', 'k1', 's1', 'i1'}, 'not every belief, claim and interest')
        self.assertEqual(d['count'], 11)
        self.assertEqual(by['i1']['kind'], 'interest'); self.assertEqual(by['i1']['belief'], 'a')
        self.assertEqual(by['b'], {'key': 'b', 'kind': 'belief', 'text': 'Cities should pave their parks.', 'page': None, 'belief': 'b', 'draft': True})
        self.assertEqual(by['s1']['page'], None); self.assertTrue(by['s1']['draft']); self.assertEqual(by['s1']['belief'], 'b')
        self.assertEqual(by['r1'], {'key': 'r1', 'kind': 'claim', 'text': 'Trees cool the streets beneath them.', 'page': 'p/r1.html', 'belief': 'a', 'draft': False})
        for r in d['claims']:
            if r['page']: self.assertTrue(os.path.exists(os.path.join(self.out_v, r['page'])), f'{r["page"]} does not exist')
            else: self.assertFalse(os.path.exists(os.path.join(self.out_v, 'p', r['key'] + '.html')), f'{r["key"]} is published and the index says it is not')

    def test_an_empty_section_still_gets_a_form_for_its_first_row(self):
        """r1 has no findings, predictions, criteria, costs or interests. Its page shows none of those parts and does
        not list them as missing, and every one of them has a form for its first entry: a finding and a prediction under Is it
        verified?, which a claim page always asks, and the rest under Add to this page."""
        h = self._page(self.out_v, 'p/r1.html')
        i = h.find('Add to this page'); block = h[i:h.find('</section>', i)]
        self.assertGreater(i, -1, 'r1 has nowhere to start the parts it does not show')
        verified = sec_block(h, 'Evidence Ledger')
        for sec in ('evidence', 'prediction', 'criterion', 'cba', 'interest'):
            self.assertIn(f'id="add-{sec}"', verified if sec in ('evidence', 'prediction') else block, f'r1 has no first-row form for {sec}')
            self.assertEqual(h.count(f'id="add-{sec}"'), 1)
        self.assertIn('Add a finding', verified); self.assertIn('Add the first interest', block)
        for said in ('Evidence Ledger</span>', 'no findings cited yet', 'Nothing here yet', 'that bears on this claim directly'):
            self.assertNotIn(said, h, 'r1 shows or names a part that has nothing filed in it')
        self.assertEqual(self.broken_v, [])



class TestEveryContributorHasAPage(unittest.TestCase):
    """Every login that proposes a belief, adds a row or casts a vote gets a page listing what they did; the
    maintainer's page carries their profile and every page credits them. None of it reaches a score."""

    @classmethod
    def setUpClass(cls):
        # the votes fixture is torn down after its own class runs, so this class builds its own copy of it
        class V(TestVotesAreShownAndNeverCounted): pass
        V.setUpClass(); cls.v = V
        cls.site = TestTheRenderedSite
        if not hasattr(cls.site, 'html'): cls.site.setUpClass()

    @classmethod
    def tearDownClass(cls):
        cls.v.tearDownClass()

    def read(self, out, name):
        with open(os.path.join(out, name)) as fh: return fh.read()

    def test_every_voter_and_every_row_adder_has_a_page_and_the_list_names_them(self):
        out = self.v.out_v
        people = self.read(out, 'contributors.html')
        for login in ('u1', 'u2', 'u3', 'u4', 'ann'):
            self.assertTrue(os.path.exists(os.path.join(out, 'u', login + '.html')), f'{login} has no page')
            self.assertIn(f'href="u/{login}.html"', people)
        self.assertIn('What @ann added', self.read(out, 'u/ann.html'))
        self.assertNotIn('Rows added', self.read(out, 'u/ann.html') + people, 'a reader adds a reason or a finding, not a row')
        self.assertIn('Votes cast', self.read(out, 'u/u1.html'))
        # u4 voted on whether r1 is relevant to a, agree and then disagree: the page names a, which the vote is about
        u4 = self.read(out, 'u/u4.html')
        self.assertIn('weak linkage to <a href="../p/a.html">“Cities should plant more trees”</a>', u4)
        self.assertNotIn('page above', u4)
        self.assertRegex(u4, r'<th\b[^>]*>Vote</th><th\b[^>]*>Date</th>')
        self.assertEqual(self.v.broken_v, [], 'a contributor link points at a page that was not written')

    def test_the_list_counts_up_and_down_votes_apart(self):
        people = self.read(self.v.out_v, 'contributors.html')
        self.assertRegex(people, r'<th\b[^>]*>Up votes</th><th\b[^>]*>Down votes</th>')
        self.assertNotIn('Votes cast', people)
        # u1 voted on a twice, agree then disagree; only the later vote stands. The votes are the last two cells of a
        # person's line, however many counts come before them
        self.assertRegex(people, r'href="u/u1\.html">[^<]*</a></td><td class="u">[^<]*</td>(?:<td>[\d,]+</td>)+<td>2</td><td>1</td></tr>')
        self.assertRegex(people, r'href="u/u4\.html">[^<]*</a></td><td class="u">[^<]*</td>(?:<td>[\d,]+</td>)+<td>0</td><td>1</td></tr>')
        self.assertRegex(people, r'href="u/u2\.html">[^<]*</a></td><td class="u">[^<]*</td>(?:<td>[\d,]+</td>)+<td>1</td><td>1</td></tr>')

    def test_a_list_too_long_for_a_persons_page_is_cut_like_any_other_list(self):
        """Bringing one person's debates in made their page 1,108 lines. A long list shows its newest there and links
        a list of its own, a hundred to a file, where every line of it is found once."""
        import render_site as RS
        c, out = self.site.c, self.site.dir
        cut = whole = 0
        for login in c.people:
            page = self.read(out, f'u/{RS.user_slug(login)}.html')
            for l in RS.user_lists(c, login):
                first = os.path.join(out, 'u', l['stem'] + '.html')
                if len(l['rows']) <= RS.LIST_PER // 3:
                    whole += bool(l['rows'])
                    self.assertFalse(os.path.exists(first), f'{first} repeats a list the page already shows whole')
                    continue
                cut += 1
                self.assertIn(f'href="{l["stem"]}.html"', page, f'{login}: no way from the page to the rest of "{l["head"]}"')
                rows, name, seen = 0, l['stem'] + '.html', set()
                while name:
                    self.assertNotIn(name, seen); seen.add(name)
                    h = self.read(out, 'u/' + name)
                    n = sum(b.count('<tr') for b in re.findall(r'<tbody>(.*?)</tbody>', h, re.S))
                    self.assertLessEqual(n, RS.LIST_PER); rows += n
                    self.assertIn(f'<h1>{RS.esc(l["full"])}', h)
                    nxt = re.search(r'<a rel="next" href="([^"]+)"', h); name = nxt and nxt.group(1)
                self.assertEqual(rows, len(l['rows']), f'{login}: "{l["full"]}" lost or repeated lines')
        self.assertGreater(cut, 0, 'nobody has a list long enough to be cut, so nothing here is tested')

    def test_added_by_links_to_the_contributors_page_on_this_site(self):
        h = self.read(self.v.out_v, 'p/' + self.v.cv.href(self.v.cv.tabs['a']))
        self.assertIn('added by <a href="../u/ann.html">@ann</a>', h)

    def test_the_maintainer_has_a_profile_and_every_kind_of_page_credits_them(self):
        import render_site as RS
        c = self.site.c
        if not c.maintainer: self.skipTest('the shipped tables name no maintainer')
        out = self.site.dir; name = c.users[c.maintainer]['name']
        page = self.read(out, f'u/{c.maintainer}.html')
        self.assertIn(f'<h1>{name}</h1>', page)
        for l in c.user_links.get(c.maintainer, []): self.assertIn(l['url'], page, f'{l["platform"]} is missing from the profile')
        credit = f'Built and maintained by <a href="{{}}u/{c.maintainer}.html">{name}</a>'
        self.assertIn(credit.format(''), self.read(out, 'index.html'))
        self.assertIn(credit.format('../'), self.read(out, 't/' + c.topic_href(next(iter(c.topics)))))
        b = RS.best_beliefs(c)[0]
        claim = self.read(out, 'p/' + c.href(b))
        self.assertIn(credit.format('../'), claim)
        self.assertIn(f'Idea Stock Exchange, maintained by {name}', claim)

    def test_the_people_tables_move_no_number(self):
        """The same tables built with and without users.csv and user_links.csv publish the same numbers."""
        import json as _json, render_site as RS
        src = tempfile.mkdtemp(); outs = [tempfile.mkdtemp(), tempfile.mkdtemp()]
        try:
            for f in os.listdir(self.v.without): shutil.copy(os.path.join(self.v.without, f), src)
            RS.build(src, outs[0])
            with open(os.path.join(src, 'users.csv'), 'w') as fh:
                fh.write('login,name,maintainer,role,about\nzed,Zed Example,Y,Maintainer,Builds things.\n')
            with open(os.path.join(src, 'user_links.csv'), 'w') as fh:
                fh.write('login,group,platform,best_for,label,url\nzed,Social,Blog,Essays,zed.example,https://zed.example/\n')
            c, broken = RS.build(src, outs[1])
            self.assertEqual(broken, [])
            self.assertEqual(c.maintainer, 'zed')
            idx = []
            for o in outs:
                with open(os.path.join(o, 'data', 'pages_index.json')) as fh: idx.append({r['key']: (r['truth'], r['confidence']) for r in _json.load(fh)['pages']})
            self.assertEqual(idx[0], idx[1], 'naming a maintainer moved a published number')
        finally:
            for d in [src] + outs: shutil.rmtree(d, ignore_errors=True)


class TestTheGroupingMethodIsPublished(unittest.TestCase):
    """How claims are grouped and placed is one page, linked from the method page and every sided topic page, and
    every example on it is read off the tables."""

    @classmethod
    def setUpClass(cls):
        cls.site = TestTheRenderedSite
        if not hasattr(cls.site, 'html'): cls.site.setUpClass()
        with open(os.path.join(cls.site.dir, 'grouping.html')) as fh: cls.h = fh.read()

    def test_it_says_what_moves_a_score_and_what_is_not_built(self):
        for part in ('Before a claim is added', 'The same point twice on one page', 'Ways of saying the same thing',
                     'More extreme and more moderate wordings', 'Topics and sub-topics', 'Which way a belief points',
                     'How strongly it is worded', 'General to specific', 'What moves a score and what does not', 'Not built yet'):
            self.assertIn(f'<span>{part}', self.h)
        self.assertIn('A denial is never the claim it denies', self.h)

    def test_it_is_linked_from_the_method_page_and_the_topic_pages(self):
        self.assertIn('href="grouping.html"', self.site.html['method.html'])
        sided = next(k for k, t in self.site.c.topics.items() if (t.get('axis') or '').strip() and self.site.c.topic_beliefs(k))
        with open(os.path.join(self.site.dir, 't', self.site.c.topic_href(sided))) as fh: t = fh.read()
        self.assertIn('href="../grouping.html"', t)
        self.assertNotIn('so it merges', t, 'the topic page still says the same address merges two claims')


class TestTheBeliefPageReadsInPlainOrder(unittest.TestCase):
    """The belief-page audit, read off the published build: every table ranks its own side strongest first, every
    factor of the row rule is on the row, a page carries one meaning of complete, zero has one spelling, headers say
    what they are, and the invitation sends a reader who disagrees to the disagreeing column."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html'): cls.parent.setUpClass()
        cls.html, cls.c = cls.parent.html, cls.parent.c
        cls.beliefs = list(cls.c.beliefs)

    @staticmethod
    def _text(h): return re.sub(r'\s+', ' ', htmlmod.unescape(re.sub(r'<[^>]+>', ' ', h)))

    @staticmethod
    def _num(cell):
        t = htmlmod.unescape(re.sub(r'<[^>]+>', '', cell)).strip().split(' ')[0].replace(',', '').replace('+', '')
        try: return float(t)
        except ValueError: return None

    SCORED = r'<table\b[^>]*class="scored(?: flat)?(?: pred)?"[^>]*>.*?</table>'

    def _side_tables(self, h, section):
        return re.findall(self.SCORED, sec_block(h, section), re.S)

    def _pair_tables(self, h, section):
        """The scored tables in each side of a section's first pair, as [the left side's, the right side's]. A side with
        nothing filed draws no table, so a side is read from its own half of the pair and never by counting the
        section's tables: the first table after a heading is the right side's when the left side is empty."""
        pair = TestNoTableIsWiderThanWhatHoldsIt._pair(sec_block(h, section), '')
        if not pair: return [[], []]
        return [re.findall(self.SCORED, half, re.S) for half in pair]

    def test_the_ledger_shows_a_finding_once_and_names_each_place_it_bears_on(self):
        """The same poll filed on a belief and under one of its reasons was two rows, so three polls read as five."""
        both = 0
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) not in ('belief', 'claim'): continue
            sp, args = self.c.specs[pid], self.c.specs[pid]['args']
            under = lambda sec, side: {e['id'] for d in args[side] if isinstance(d.get('id'), int) for e in self.c.specs[d['id']]['evid'][sec]
                                       if isinstance(e.get('id'), int)}
            for side, tables in enumerate(self._pair_tables(h, 'Evidence Ledger')):
                rows = [x for t in tables for x in re.findall(r'<td class="t">(.*?)</td>', t, re.S)]
                led = [re.search(r'href="([^"#]+)"', x).group(1) for x in rows]
                self.assertEqual(sorted(led), sorted(set(led)), f'{self.c.key[pid]} shows a finding twice')
                own = {e['id'] for e in sp['evid'][('for', 'against')[side]] if isinstance(e.get('id'), int)}
                shared = own & (under(('for', 'against')[side], 'agree') | under(('against', 'for')[side], 'disagree'))
                for f in shared:
                    row = next(x for x in rows if f'href="{self.c.href(f)}"' in x)
                    self.assertRegex(row, r'Bears on: this (?:belief|claim), and <a ', f'{self.c.key[f]} does not say that it is filed under a reason too')
                    both += 1
        self.assertGreater(both, 5, 'no finding filed both on a page and under one of its reasons was looked at')

    @staticmethod
    def _facts(line):
        """A row's factor line as {word: number}: Truth, Confidence, Linkage, Importance, Uniqueness, then the
        score and whatever the table adds (Starts at, EVS, At stake)."""
        line = re.sub(r'<abbr class="k"[^>]*>[^<]*</abbr>', '', line)
        out = {}
        for part in line.split('<span class="f">')[1:]:
            text = htmlmod.unescape(re.sub(r'<[^>]+>', '', part)).strip()
            word, _, value = text.rpartition(' ')
            try: out[word] = float(value.replace('+', ''))
            except ValueError: pass
        return out

    def _scores(self, table):
        return [self._num(x) for x in re.findall(r'<b class="sc">([^<]+)</b>', table)]

    def test_a_side_ranks_its_strongest_row_first(self):
        """Rule 8 on both sides. A row's score is signed for the page above it, so the strongest objection is the
        most negative one; ranking the disagreeing side by the raw score put the weakest first."""
        import render_site as RS
        rows = [dict(score=-0.0, sign=-1), dict(score=-0.25, sign=-1), dict(score=-0.13, sign=-1)]
        self.assertEqual(RS.side_order(rows), [1, 2, 0])
        self.assertEqual(RS.side_order([dict(score=0.1, sign=1), dict(score=0.3, sign=1)]), [1, 0])
        # where the Score counts every reason a side ranks by weight, which has no sign, and a claim listed again on
        # the same side weighs nothing where it is not counted
        weighed = [dict(weight=0.2, counted=True), dict(weight=0.9, counted=False), dict(weight=0.5, counted=True), dict(weight=0.2, counted=True)]
        self.assertEqual(RS.weight_order(weighed), [2, 0, 3, 1])
        checked = rows = ordered = 0
        for b in self.beliefs:
            for sec in ('Argument Trees', 'Evidence Ledger', 'Testable Predictions'):
                for side in self._pair_tables(self.html[b], sec):
                    self.assertLessEqual(len(side), 1, f'{self.c.key[b]} {sec}: a side holds more than one table')
                    for t in side:
                        col = [v for v in self._scores(t) if v is not None]
                        self.assertEqual(col, sorted(col, reverse=True), f'{self.c.key[b]} {sec}: a side is not heaviest first: {col}')
                        checked += 1; rows += len(col); ordered += len(set(col)) > 1
        self.assertGreater(checked, 0)
        self.assertGreater(rows, checked, 'the sides were found but no weight was read off their rows')
        self.assertGreater(ordered, 0, 'every side read holds equal weights, so no order was checked')

    def _line_figure(self, row, word):
        """The figure a row's line ranks by, shown after `word`, or None where its line does not name it (a cost nobody has
        priced shows its Likelihood alone). Fails the test when the line names it and gives no figure."""
        parts = [p for p in row.split('<span class="f">')[1:] if htmlmod.unescape(re.sub(r'<[^>]+>', '', p)).strip().startswith(word)]
        self.assertLessEqual(len(parts), 1, f'a row shows its {word} twice on its line: {row[:200]}')
        if not parts: return None
        m = re.search(r'<b class="sc">([^<]+)</b>', parts[0])
        self.assertIsNotNone(m, f'a row names its {word} and gives no figure for it: {row[:200]}')
        return self._num(m.group(1))

    def test_costs_and_benefits_rank_by_expected_value_with_unpriced_rows_last(self):
        import views as VW
        checked = ordered = unpriced = 0
        for b in self.beliefs:
            for t in sum(self._pair_tables(self.html[b], 'Cost-Benefit Analysis'), []):
                col = [self._line_figure(row, 'Expected value') for row in re.findall(r'<td class="t">(.*?)</td>', t, re.S)]
                if not col: continue
                unpriced += col.count(None)
                priced = [v for v in col if v is not None]
                self.assertEqual(priced, sorted(priced, reverse=True), f'{self.c.key[b]}: costs or benefits out of order: {col}')
                self.assertEqual(col[:len(priced)], priced, f'{self.c.key[b]}: an unpriced row sits above a priced one')
                checked += 1; ordered += len(set(priced)) > 1
        self.assertGreater(checked, 0)
        # An expected value the line stops marking as the rank key reads as unpriced, and a side of unpriced rows
        # has no order to check, so the test would pass with every side upside down.
        self.assertGreater(ordered, 0, 'no side had two different expected values to compare, so no order was checked')
        filed = [x for b in self.beliefs for side in ('ben', 'cos') for x in self.c.stats(b)['cba'][side]]
        self.assertEqual(unpriced, sum(not VW.priced(x[0]) for x in filed), 'the rows shown with no expected value are not the ones nobody has priced')

    def test_each_sides_interests_rank_strongest_first(self):
        """Rule 8. The interests used to print in the order they were typed, so the rows folded past the fifth were
        whichever came last rather than the weakest. The printed scores are rounded to two places, and most of the
        rows the sort moves print the same 0.25 as the row they pass, so the order is checked against the exact
        Validity x Drives of each interest, with a tie keeping the order typed."""
        import render_site as RS
        sides = moved = 0
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) not in ('belief', 'claim'): continue
            # each side is read from its own half of the pair: a side with nothing filed draws no table, so the first
            # table after the heading is not always the supporters'
            pair = TestNoTableIsWiderThanWhatHoldsIt._pair(h, r'<h3\b[^>]*>Interests and Motivations</h3>')
            if not pair: continue
            sp = self.c.specs[pid]
            for typed, half in zip((sp.get('int_sup', []), sp.get('int_opp', [])), pair):
                rows = [d for d in typed if RS.is_page(d.get('id'))]
                want = [self.c.href(d['id']) for d in sorted(rows, key=lambda d: -self.c.truth(d['id']) * self.c.pg(d.get('drives'), RS.UNARG))]
                tables = re.findall(r'<table\b[^>]*class="scored flat"[^>]*>.*?</table>', half, re.S)
                self.assertLessEqual(len(tables), 1, f'{self.c.key[pid]}: a side of the interests holds more than one table')
                if not typed: self.assertEqual(tables, [], f'{self.c.key[pid]}: a side with no interest filed draws a table')
                got = re.findall(r'<td class="t"><a href="([^"]+)"', tables[0]) if tables else []
                self.assertEqual(got, want, f'{self.c.key[pid]}: a side\'s interests are not strongest first, ties in the order typed')
                sides += 1; moved += want != [self.c.href(d['id']) for d in rows]
        self.assertGreater(sides, 0, 'no interest table was found, so nothing here was checked')
        self.assertGreater(moved, 0, 'no side\'s interests were typed out of order, so this could not tell a sorted side from an unsorted one')

    def test_a_list_of_claims_ends_each_claim_once(self):
        """A claim's sentence carries its own full stop, so a line that names claims and then ends its own sentence
        printed two: "...a party or top-two/top-four primary.." among the pages read that are one-sided or empty, and
        "...what enriches the decider., Voters..." among the interests named as low validity. Each claim is named
        without its stop, which strip_period keeps only after an abbreviation written with stops ("U.S."). The second line is
        on a page only while an interest is argued very low, so TestAnInterestIsCalledPretextualOnlyWhenArguedThatLow builds one."""
        named = []
        for pid, h in self.html.items():
            if isinstance(pid, str): continue
            m = re.search(r'one-sided or empty\..*?<ol class="sibs">(.*?)</ol>', h, re.S)
            for line in ([m.group(1)] if m else []) + re.findall(r'Pretextual or low validity</strong>: (.*?)</p>', h):
                named += [(self.c.key[pid], name) for name in linked_words(line)]
        self.assertGreater(len(named), 0, 'no line naming claims was found, so a doubled stop could not be seen')
        self.assertEqual([(page, name) for page, name in named if own_stop(name)], [], 'named with a stop of its own')

    @staticmethod
    def _figures(cell):
        """The words of a row's line in order, and the first number after each (None where it gives none)."""
        m = re.search(r'<div class="fx">(.*?)</div>', cell, re.S)
        if not m: return [], {}
        words, vals = [], {}
        for part in m.group(1).split('<span class="f">')[1:]:
            w = re.search(r'<span class="w">(.*?)</span>', part, re.S)
            word = htmlmod.unescape(re.sub(r'<[^>]+>', '', w.group(1))).strip() if w else None
            words.append(word)
            rest = htmlmod.unescape(re.sub(r'<[^>]+>', ' ', part[w.end():] if w else part)).split()
            try: vals[word] = float(rest[0].replace(',', '').replace('+', ''))
            except (IndexError, ValueError): vals[word] = None
        return words, vals

    def test_every_cost_interest_and_work_prints_its_figures_in_order(self):
        """These rows lost their number columns to fit half a page, so each figure is now one item on a line, where
        one can drop out without leaving a hole that anybody would notice. Every line must carry its figures in
        order, and the figure it ends with must come out of the others: Expected value = Estimate x Likelihood,
        Interest score = Validity x Drives, and Total score = Quality x Linkage x Influence x Importance, the way a reason
        weighs on a page whose Score counts every reason. A cost with no estimate in a unit has a Likelihood and nothing to
        multiply it by, so its line comes to nothing. None of them is called Score alone: the heading's is the page's
        one, and none is called by a word of its own (Weighs, Bears) where the number already has a name. Each figure is
        rounded where it prints, so the check allows for that at both ends."""
        from itertools import product
        def half(v): return 0.5 if abs(v) >= 100 else 0.005       # how far money() or f2() can round
        def fits(f, ins, got):
            reach = [f(*x) for x in product(*[(v - half(v), v + half(v)) for v in ins])]
            return min(reach) - half(got) <= got <= max(reach) + half(got)
        LINES = {
            # an estimate, a range, one end of a range, or an estimate with either, and Expected value only where there is an estimate
            'Cost-Benefit Analysis': (tuple([*one, *ends, 'Likelihood', *comes] for one in ([], ['Estimate']) for ends in ([], ['Range'], ['Low end'], ['High end'])
                                            for comes in ([], ['Expected value']) if one or not comes),
                                                        lambda v: (lambda m, t: m * t, (v['Estimate'], v['Likelihood']), v['Expected value'])),
            'Interests, Not Positions': ((['Validity', 'Drives', 'Interest score'],),
                                         lambda v: (lambda a, b: a * b, (v['Validity'], v['Drives']), v['Interest score'])),
            'Media Resources': ((['Type', 'Linkage', 'Quality', 'Influence', 'Importance', 'Total score'], ['Linkage', 'Quality', 'Influence', 'Importance', 'Total score']),
                                lambda v: (lambda q, b, i, m: q * b * i * m, (v['Quality'], v['Linkage'], v['Influence'], v['Importance']), v['Total score'])),
        }
        rows, worked = {sec: 0 for sec in LINES}, {sec: 0 for sec in LINES}
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) not in ('belief', 'claim'): continue
            for sec, (orders, rule) in LINES.items():
                for t in sum(self._pair_tables(h, sec), []):
                    for cell in re.findall(r'<td class="t">(.*?)</td>', t, re.S):
                        if 'class="empty"' in cell: continue
                        words, v = self._figures(cell)
                        self.assertIn(words, [list(o) for o in orders], f'{self.c.key[pid]} {sec}: a row\'s line reads {words}')
                        rows[sec] += 1
                        bare = [w for w in words if v[w] is None and w != 'Type']
                        self.assertEqual(bare, [], f'{self.c.key[pid]} {sec}: a line names a figure and gives no number for it')
                        if sec == 'Cost-Benefit Analysis' and 'Expected value' not in words: continue  # an estimate with no unit, or none
                        f, ins, got = rule(v)
                        self.assertTrue(fits(f, ins, got), f'{self.c.key[pid]} {sec}: {v} does not come out to {got}')
                        worked[sec] += 1
        for sec in LINES:
            self.assertGreater(worked[sec], 0, f'no row of {sec} was worked out, so its lines were not checked')

    def test_every_factor_of_the_row_rule_is_on_the_row(self):
        """The evidence and prediction weights multiply by uniqueness, and a finding's by its Strength, so a reader
        who cannot see them cannot check the row."""
        import render_site as RS
        seen = {}
        for b in self.beliefs:
            for sec in ('Argument Trees', 'Evidence Ledger', 'Testable Predictions'):
                for t in self._side_tables(self.html[b], sec):
                    for row in re.findall(r'<td class="t">(.*?)</td>', t, re.S):
                        if 'class="empty"' in row: continue
                        facts = self._facts(re.search(r'<div class="fx">(.*?)</div>', row, re.S).group(1))
                        for word in [w for _, w in RS.COUNT_FACTORS] + (['Strength'] if sec == 'Evidence Ledger' else []) + [RS.TOTAL]:
                            self.assertIn(word, facts, f'{self.c.key[b]} {sec}: a row does not show its {word}')
                        seen[sec] = seen.get(sec, 0) + 1
        for sec in ('Argument Trees', 'Evidence Ledger', 'Testable Predictions'): self.assertGreater(seen.get(sec, 0), 0, f'no row of {sec} was read')

    def test_every_row_multiplies_out_to_the_weight_it_prints(self):
        """The point of printing every factor is that a reader can work a row out and get what it weighs: Truth plus
        the row's own Score, times the rest. Each
        factor is printed to two places, so the check takes every factor at both ends of its rounding and asks
        whether the weight printed lies between the least and the most the row could come to. A row listed twice on
        a side is counted once and prints 0 where it is not counted, so it is left out."""
        import render_site as RS
        from itertools import product
        rows = findings = 0
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) not in ('belief', 'claim'): continue
            for sec in ('Argument Trees', 'Evidence Ledger', 'Testable Predictions'):
                block = sec_block(h, sec)
                for m in re.finditer(r'<td class="t">(.*?)</td>', block, re.S):
                    cell = m.group(1)
                    line = re.search(r'<div class="fx">(.*?)</div>', cell, re.S)
                    if not line or 'Listed again on this page' in cell: continue
                    f = self._facts(line.group(1))
                    got = f[RS.TOTAL]
                    ins = [f['Linkage'], f['Importance'], f['Uniqueness']] + ([f['Strength']] if 'Strength' in f else [])
                    # Truth and the row's own Score are added before the rest multiply, and each is rounded
                    own = f['Truth'] + f['Argument score']
                    reach = [math.prod(x) for x in product((own - 0.01, own + 0.01), *[(v - 0.005, v + 0.005) for v in ins])]
                    self.assertTrue(min(reach) - 0.005 <= got <= max(reach) + 0.005, f'{self.c.key[pid]} {sec}: {f} does not multiply out to {got}')
                    rows += 1; findings += 'Strength' in f and f['Strength'] > 1.005
        self.assertGreater(rows, 1000, 'too few rows were multiplied out for this check to mean anything')
        self.assertGreater(findings, 10, 'too few findings weigh more than a reason for their Strength to have been checked')

    def test_the_weights_under_the_reasons_add_up_to_the_score(self):
        """The Score on a belief's heading counts every reason, and its working says what each side weighs. That has
        to be the sum of the weights printed under the reasons, findings and predictions filed on the page, or the
        reasons beneath a Score do not make it. A finding filed under one of the page's reasons counts on that
        reason's page and is left out; each printed weight is rounded, so the sum may be off by that much a row."""
        import render_site as RS
        sides = checked = 0
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) not in ('belief', 'claim'): continue
            said = re.search(r'Everything for weighs ([\d.]+)(?: \(findings [\d.]+ of it\))?, everything against ([\d.]+)', h)
            if not said: continue
            sums, n = [0.0, 0.0], [0, 0]
            for sec in ('Argument Trees', 'Evidence Ledger', 'Testable Predictions'):
                for side, tables in enumerate(self._pair_tables(h, sec)):
                    for cell in (x for t in tables for x in re.findall(r'<td class="t">(.*?)</td>', t, re.S)):
                        if 'class="empty"' in cell or 'counted on that page' in cell: continue
                        sums[side] += self._facts(re.search(r'<div class="fx">(.*?)</div>', cell, re.S).group(1))[RS.TOTAL]; n[side] += 1
            for side in (0, 1):
                # the bound is reached when every weight rounds up and the total rounds down (three reasons of 0.375
                # print 0.38 each under a total of 1.12), so a float's last digit must not be what fails it
                self.assertAlmostEqual(sums[side], float(said.group(side + 1)), delta=0.005 * (n[side] + 1) + 1e-9,
                                       msg=f'{self.c.key[pid]}: the weights printed on the {("agree", "disagree")[side]} side add up to {sums[side]:.2f}, not {said.group(side + 1)}')
                sides += n[side] > 0
            checked += 1
        self.assertGreater(checked, 100, 'too few pages carried the working of a Score that counts every reason')
        self.assertGreater(sides, checked, 'the working was found but no weight was read off the pages\' rows')

    def test_a_page_carries_one_meaning_of_complete(self):
        """A draft says what it still needs on its filing line; the Scoring Engine must not say yes to a second,
        looser test under the same word."""
        import publish as PUBLISH
        for b in self.beliefs:
            h = self.html[b]
            row = re.search(r'<tr><td class="t">Complete</td><td class="sc">(yes|no)</td>', h)
            self.assertIsNotNone(row, f'{self.c.key[b]}: no Complete row in the Scoring Engine')
            self.assertEqual(row.group(1) == 'yes', not PUBLISH.missing(self.c.specs[b]), f'{self.c.key[b]}: Complete disagrees with the draft mark')
            self.assertNotIn('Completeness', h)

    def test_zero_has_one_spelling(self):
        for pid, h in self.html.items():
            # the page's structured data carries numbers to six places, where -0.000123 is a real number, not a zero
            h = re.sub(r'<script type="application/ld\+json">.*?</script>', '', h, flags=re.S)
            self.assertNotIn('-0.00', h, f'{pid}: a negative zero is printed')

    def test_factor_headers_are_words_or_say_what_they_stand_for(self):
        for b in self.beliefs:
            for short in ('Conf', 'Link', 'Imp', 'Uniq', 'EVS', 'Likelih.', 'Exp. value', 'Contrib.', 'Benefit EV', 'Cost EV'):
                self.assertNotIn(f'<th scope="col">{short}</th>', self.html[b], f'{self.c.key[b]}: a bare abbreviation heads a column')

    def test_every_plain_table_says_what_its_columns_are(self):
        """A table with no header row leaves a bare number at the right of every row, and on a phone the cells
        have no labels at all, because the labels are read from the header."""
        for b in self.beliefs:
            for t in re.findall(r'<table\b[^>]*class="plain[^"]*"[^>]*>.*?</table>', self.html[b], re.S):
                self.assertIn('<thead>', t, f'{self.c.key[b]}: a plain table has no header row: {t[:120]}')

    def test_a_gap_on_the_agreeing_side_is_asked_of_someone_who_holds_the_belief(self):
        checked = 0
        for b in self.beliefs:
            h = self.html[b]
            i = h.find('<span>What this page needs right now</span>')
            if i < 0: continue
            for row in re.findall(r'<tr\b[^>]*><td class="rk">\d+</td>(.*?)</tr>', h[i:h.find('</section>', i)], re.S):
                if 'add-argument-agree' in row:
                    self.assertIn('someone who holds the belief', row); checked += 1
        self.assertGreater(checked, 0, 'no gap on the agreeing side was read, so its wording was not checked')

    def test_a_finding_with_no_source_type_does_not_repeat_it_on_every_row(self):
        import evidence as EV
        said = 'Rests on: ' + EV.rests({})
        for b in self.beliefs:
            self.assertNotIn(said, self.html[b], f'{self.c.key[b]}: the unclassified sentence repeats on every row')

    def test_the_foot_of_a_belief_page_speaks_plainly(self):
        drawn = {'with': 0, 'without': 0}
        for b in self.beliefs:
            t = self._text(self.html[b])
            self.assertNotIn('The wiki also specifies', t)
            self.assertNotIn("the wiki's own rule", t)
            verdicts = {r['verdict'] for r in self.c.sens.of(b)['rows']}
            # a column that reads "moves it" on every line says nothing, so it is there only when some line reads otherwise
            says = bool(verdicts - {'moves it'}); drawn['with' if says else 'without'] += bool(verdicts)
            self.assertEqual('What it does here</th>' in self.html[b], says, f'{self.c.key[b]}: {verdicts}')
            for v in verdicts if says else ():
                self.assertRegex(pointed(self.html[b]), r'<td class="u" title="[^"]+">' + re.escape(v) + '</td>',
                                 f'{self.c.key[b]}: {v!r} in What it does here carries no meaning to point at')
            if self.c.specs[b].get('positivity') is not None and self.c.topic_has_sides(self.c.topic_of(b)):
                self.assertIn('on a -100 to +100 scale', t, f'{self.c.key[b]}: the axis position has no scale')
        self.assertGreater(min(drawn.values()), 0, f'only one of the two layouts was seen: {drawn}')

    def test_move_is_the_distance_between_if_false_and_if_true(self):
        """The rules doc's definition. The page once showed how far the farther end sat from 0.50, so an input that moved
        a belief from 0.65 to 0.63 read as moving it by 0.15."""
        seen = 0
        for b in self.beliefs:
            i = self.html[b].find('What Would Change the Answer</span>')
            if i < 0: continue
            block = self.html[b][i:self.html[b].find('</section>', i)]
            for cells in re.findall(r'<td>(\d\.\d\d)</td><td>(\d\.\d\d)</td><td class="sc">(\d\.\d\d)</td>', block):
                lo, hi, move = map(float, cells)
                self.assertAlmostEqual(abs(hi - lo), move, delta=0.0101, msg=f'{self.c.key[b]}: {cells}')
                seen += 1
        self.assertGreater(seen, 100, 'hardly any line was read')

    def test_the_sections_that_list_wordings_and_uses_come_before_definitions(self):
        for b in self.beliefs:
            h = self.html[b]; d = h.find('<span>Definitions</span>')
            if d < 0: continue
            for sec in ('Ways of Saying the Same Thing', 'Where This Page Is Used'):
                i = h.find(f'<span>{sec}</span>')
                if i >= 0: self.assertLess(i, d, f'{self.c.key[b]}: {sec} follows Definitions')


class TestTheWorksRankAndTheirLinesAddUp(unittest.TestCase):
    """Nobody has argued a work's quality on the live tables yet, so every work there starts at the same 0.50 and the
    order of Media Resources rests on its other figures alone. Three works whose sources set where their quality
    starts, typed weakest first, put quality to the test: the stronger supporting work must come first, and each line
    must multiply out to a weight that is not 0, since a weight of 0 multiplies out to anything."""

    @classmethod
    def setUpClass(cls):
        import tempfile
        import ise_tables as IT, render_site as RS
        pages = [dict(key='a', kind='belief', text='Cities should plant more trees.', topic='t'),
                 dict(key='w1', kind='media', text='A city heat survey, 2019', parent='a', type='Report', etype='statistics', erp='75'),
                 dict(key='w2', kind='media', text='A national street-tree census, 2021', parent='a', type='Study', etype='statistics', erp='100'),
                 dict(key='w3', kind='media', text='A column against street trees', parent='a', type='Article', etype='statistics', erp='25')]
        edges = [dict(page='a', section='media', side='agree', claim='w1'), dict(page='a', section='media', side='agree', claim='w2'),
                 dict(page='a', section='media', side='disagree', claim='w3')]
        topics = [dict(key='t', name='Cities', parent='', definition='', scope='', axis='')]
        cls.src, cls.out = tempfile.mkdtemp(prefix='ise-works-'), tempfile.mkdtemp(prefix='ise-works-out-')
        atexit.register(shutil.rmtree, cls.src, True); atexit.register(shutil.rmtree, cls.out, True)
        IT.write_csv(pages, edges, cls.src, topics=topics)
        cls.c, _ = RS.build(cls.src, cls.out)
        with open(os.path.join(cls.out, 'p', cls.c.href(cls.c.tabs['a']))) as fh: h = fh.read()
        cls.pair = TestNoTableIsWiderThanWhatHoldsIt._pair(h, '<span>Media Resources</span>')

    def test_the_stronger_work_comes_first_on_its_side(self):
        self.assertIsNotNone(self.pair, 'the works are not printed as a pair')
        left, right = self.pair
        self.assertEqual(re.findall(r'<td class="t"><a href="([^".]+)\.html"', left), ['w2', 'w1'],
                         'the supporting works are not strongest first: the census starts at 0.95 and the survey at 0.725')
        self.assertEqual(re.findall(r'<td class="t"><a href="([^".]+)\.html"', right), ['w3'])

    def test_each_works_line_multiplies_out_to_what_it_weighs(self):
        from itertools import product
        self.assertIsNotNone(self.pair, 'the works are not printed as a pair')
        rows = 0
        for side in self.pair:
            for cell in re.findall(r'<td class="t">(.*?)</td>', side, re.S):
                words, v = TestTheBeliefPageReadsInPlainOrder._figures(cell)
                self.assertEqual(words, ['Type', 'Linkage', 'Quality', 'Influence', 'Importance', 'Total score'])
                ends = [(x - 0.005, x + 0.005) for x in (v['Quality'], v['Linkage'], v['Influence'], v['Importance'])]
                reach = [q * b * i * m for q, b, i, m in product(*ends)]
                self.assertNotEqual(v['Total score'], 0, 'a work that weighs 0 multiplies out to anything, so this check cannot fail')
                self.assertTrue(min(reach) - 0.005 <= v['Total score'] <= max(reach) + 0.005, f'{v} does not multiply out to {v["Total score"]}')
                rows += 1
        self.assertEqual(rows, 3)


class TestEveryPageIsAReasonOutline(unittest.TestCase):
    """Every page and topic is printed beside itself as a Reason Outline, the plain text a post is written in, and a
    printout sent back adds nothing. outline.html explains the language to a reader, so every name it teaches is
    checked against the reader's own lists, and every example on it is read back."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html') or not os.path.isdir(cls.parent.dir): cls.parent.setUpClass()
        cls.c, cls.dir = cls.parent.c, cls.parent.dir
        with open(os.path.join(cls.dir, 'outline.html')) as fh: cls.page = fh.read()

    def read(self, *path):
        with open(os.path.join(self.dir, *path), encoding='utf-8') as fh: return fh.read()

    def test_outline_html_exists_and_every_link_on_it_resolves(self):
        hrefs = [h for h in re.findall(r'href="([^"#]+)"', self.page) if not h.startswith(('http', 'mailto:'))]
        self.assertTrue(hrefs)
        for h in hrefs: self.assertTrue(os.path.exists(os.path.join(self.dir, h.split('?')[0])), f'outline.html links {h}, which is not there')
        for want in ('id="example"', 'id="marks"', 'id="details"', 'id="naming"', 'id="post"', 'id="reply"', 'id="argdown"', 'id="ai"',
                     'template=outline.yml&amp;labels=outline', 'href="data/outline-spec.json"', 'href="https://argdown.org/"'):
            self.assertIn(want, self.page)
        self.assertEqual(self.parent.broken, [])

    def test_the_vocabulary_the_home_page_and_the_method_page_point_at_it(self):
        vocab = self.read('vocab.html')
        self.assertIn('href="outline.html#ai"', vocab)
        self.assertNotIn('<pre class="brief">', vocab, 'the vocabulary page kept a brief of its own beside the outline brief')
        self.assertIn('<pre class="brief">', self.page)
        under = re.search(r'<p class="under">(.*?)</p>', self.read('index.html'), re.S).group(1)
        self.assertIn('href="outline.html"', under)
        self.assertIn('href="outline.html"', self.read('method.html'))

    def test_every_page_and_topic_has_its_outline_and_each_reads_back_with_no_stop(self):
        import outline_read as R
        bad, n = [], 0
        # strict, because a printout is valid strict input: strict stops on anything loose mode would repair
        for where, key in [('p', self.c.key[pid]) for pid in self.c.specs] + [('t', t) for t in self.c.topics]:
            text = self.read(where, key + '.txt'); n += 1
            self.assertTrue(text.startswith('===\nreasons: 1\nfrom: ' + key + '\n'), key)
            stops = R.read(text, mode='strict').stops
            if stops: bad.append((key, stops[:2]))
        self.assertEqual(bad, [], f'{len(bad)} printouts do not read back: {bad[:3]}')
        self.assertEqual(n, len(self.c.specs) + len(self.c.topics))

    def test_a_printout_sent_back_files_nothing(self):
        """Sampled: every belief and every topic, filed against the tables intake files against. The full round trip
        over every page is test_outline_file's; this checks the files the site actually publishes."""
        import intake as K, outline_read as R, outline_file as F

        class NoMatcher:
            def nearest(self, *a, **k): raise AssertionError('a printed line was measured instead of matched')
        tables = K.Tables(K.CONTENT)
        sample = [('p', self.c.key[b]) for b in sorted(self.c.beliefs)] + [('t', t) for t in sorted(self.c.topics)]
        for where, key in sample:
            f = F.file(R.read(self.read(where, key + '.txt')), tables, matcher=NoMatcher(), login='x', date='2026-11-01', issue=1)
            self.assertEqual((f.stops, f.pages, f.edges, f.changed, f.votes, f.requests, f.corrections), ([],) * 7, f'{where}/{key}.txt')

    def test_every_page_links_its_outline_next_to_the_take_part_paragraph(self):
        import render_site as RS
        for pid in self.c.specs:
            h, key = self.parent.html[pid], self.c.key[pid]
            i = h.find('id="take-part"')
            self.assertGreater(i, 0, key)
            j = h.find(f'<a href="{key}.txt">{RS.OUTLINE_LINK}</a>')
            self.assertGreater(j, i, f'{key} does not link its outline after the take-part paragraph')
            self.assertLess(j - i, 3000, f'{key}: the outline link is not next to the take-part paragraph')
            line = h[j:h.find('</p>', j)]
            for want in ('copy it', 'add your own lines', 'post it back', 'template=outline.yml', '../outline.html'): self.assertIn(want, line, key)
        for tkey in self.c.topics:
            h = self.read('t', self.c.topic_href(tkey))
            self.assertIn(f'<a href="{tkey}.txt">{RS.OUTLINE_LINK}</a>', h, f'topic {tkey} does not link its outline')

    def test_every_name_the_page_teaches_is_one_the_reader_knows(self):
        import outline_names as N, render_site as RS
        for names, written, _ in RS.OUTLINE_LABELS:
            for name in names: self.assertIn(N.fold(name), N.LABELS, f'{name} is not a label')
            for part in written.split(' / '):
                head = re.sub(r' \(with \+ or -\)$', '', part).split(' [')[0].split(' <')[0].rstrip(':').strip()
                self.assertTrue(N.fold(head) in N.LABELS, f'{written!r}: {head!r} is not a label')
        for name in ('Linkage', 'Relevance', 'Importance', 'Uniqueness vs'): self.assertIn(N.fold(name), N.HEADS)
        taught = [row[0] for row in RS.OUTLINE_MARKS if row[0].endswith(':')]
        self.assertIn('Linkage:', taught, 'the page does not teach the heading by the name of its score')
        self.assertNotIn('Relevance:', taught, 'the page teaches the older word for the Linkage heading as its name')
        for name, _, example in RS.OUTLINE_DETAILS:
            self.assertIn(N.fold(name), N.FIELDS, f'{name} is not a detail'); self.assertTrue(example.startswith(name + ': '), name)
        for name in RS.OUTLINE_MAINTAINER: self.assertEqual(N.FIELDS[N.fold(name)].use, 'request', f'{name} is not a maintainer cell')
        for w in ('Agree', 'Disagree', 'Pro', 'Con', 'For', 'Against'): self.assertIn(N.fold(w), N.SIGNWORDS)
        # any name and colon in the prose (Many people:, Settled by:, Where to find it:) is one the reader knows too
        prose = [RS.OUTLINE_PARAGRAPH] + [m for _, _, m in RS.OUTLINE_LABELS] + [m for _, m, _ in RS.OUTLINE_MARKS + RS.OUTLINE_MARKS_AFTER] \
            + [m for _, m, _ in RS.OUTLINE_DETAILS] + [m for _, m in RS.OUTLINE_STEPS]
        named = {t for m in prose for t in re.findall(r"(?<![\w'])([A-Z][a-z-]*(?: [a-z-]+){0,4}):", m)}
        self.assertGreater(len(named), 30)
        self.assertEqual(sorted(t for t in named if N.fold(t) not in N.NAMES), [], 'the page names something the reader does not know')
        for line in ('- Small sample:', '+ Statistics:', '- link.does-not-follow:'):
            self.assertIn(line, RS.OUTLINE_BRIEF)
            post = R_read('Page: [k]\n  ' + line + ' Something that is new.')
            self.assertEqual(post.stops, [], line); self.assertIsNotNone(post.nodes[1].label, line)

    def test_the_examples_on_the_page_read_back_and_the_reply_is_a_post(self):
        import render_site as RS
        self.assertEqual(R_read(RS.OUTLINE_EXAMPLE).stops, [])
        self.assertEqual(R_read(RS.OUTLINE_REPLY, mode='strict').stops, [], 'the reply shown is not a valid post')
        self.assertIn(htmlmod.escape(RS.OUTLINE_EXAMPLE), self.page); self.assertIn(htmlmod.escape(RS.OUTLINE_REPLY), self.page)
        for line in RS.OUTLINE_EXAMPLE.splitlines()[1:]:
            self.assertTrue(line.strip() in RS.OUTLINE_REPLY or line.split(': ', 1)[-1] in RS.OUTLINE_REPLY, f'the reply shown does not print back {line!r}')

    def test_the_page_says_how_an_outline_gets_in_and_what_it_calls_a_page(self):
        import render_site as RS
        self.assertNotIn('straight into', RS.OUTLINE_PARAGRAPH)
        self.assertIn('outline form on GitHub', RS.OUTLINE_PARAGRAPH); self.assertIn('pull request', RS.OUTLINE_PARAGRAPH)
        self.assertNotIn('so a slip of the keyboard never makes a new page', self.page)
        self.assertIn('linkage page', self.page); self.assertNotIn('relevance page', self.page)

    def test_the_data_carries_every_name_a_program_needs(self):
        import outline_names as N, vocab as V
        with open(os.path.join(self.dir, 'data', 'outline-spec.json'), encoding='utf-8') as fh: d = json.load(fh)
        self.assertEqual(d['version'], N.VERSION)
        self.assertEqual(sorted(N.fold(w) for x in d['labels'] for w in [x['name']] + x['also']), sorted(N.LABELS))
        self.assertEqual({x['name']: x['also'] for x in d['labels'] if x['also']}, {'Evidence': ['Finding']})
        self.assertEqual(sorted(N.fold(x['name']) for x in d['fields']), sorted(N.FIELDS))
        self.assertEqual(sorted(N.fold(w) for x in d['headings'] for w in [x['name']] + x['also']), sorted(N.HEADS))
        self.assertEqual({x['name']: x['also'] for x in d['headings'] if x['also']}, {'Linkage': ['Relevance'], 'Equivalence': ['Sameness']})
        self.assertEqual(sorted(N.fold(x['name']) for x in d['sign_words']), sorted(N.SIGNWORDS))
        for x in d['labels']:
            for i in x['ids']: self.assertIn(i, V.BY_ID, x['name'])
        self.assertIn('E-UNKNOWN-KEY', d['codes']); self.assertIn('E-NEAR', d['codes'])
        self.assertNotIn('\u2014', json.dumps(d, ensure_ascii=False))

    def test_the_lede_is_a_few_sentences_and_links_the_form(self):
        import render_site as RS
        lede = re.search(r'<p class="lede">(.*?)</p>', self.page, re.S).group(1)
        words = re.sub(r'<[^>]+>', '', lede)
        self.assertLessEqual(len(re.split(r'(?<=[.!?])\s+', words.strip())), 4)
        self.assertLess(len(words.split()), 150)
        self.assertIn(f'href="{htmlmod.escape(RS.outline_form_url())}"', lede)
        # the one rule the long lede held that no section did, with the space the dots need
        marks = self.page[self.page.index('id="marks"'):self.page.index('id="details"')]
        self.assertIn('one dot and a space for each step in', marks)
        self.assertIn('<code>. + reason   and   .. - reason</code>', marks)
        self.assertIn('is read as the rest of the line above it', marks)

    def test_the_brief_breaks_its_long_addresses_on_a_phone(self):
        css = self.read('ise.css')
        self.assertRegex(css, r'pre\.brief\{[^}]*overflow-wrap:anywhere')

    def test_a_long_code_cell_wraps_on_a_phone(self):
        """The Method page lists the phrases that raise a possible fallacy as patterns with no space to break at. In a
        table cell that could not wrap them they pushed the whole page 284 pixels past a phone's screen."""
        self.assertRegex(self.read('ise.css'), r'td code\{[^}]*overflow-wrap:anywhere')
        self.assertRegex(self.read('method.html'), r'<td class="u"><code>', 'the Method page no longer has the table this rule is for')

    def test_no_word_in_a_table_is_cut_while_the_table_has_room(self):
        """A cell that may break a word anywhere counts one letter as its narrowest width, so a table handed the room to its other
        columns and cut words in half in the first one, on some 66 belief pages at the width of a laptop (December 2026)."""
        css = self.read('ise.css')
        self.assertRegex(css, r'td\.t\{[^}]*overflow-wrap:break-word')
        # an address longer than the screen still breaks where the column has the whole width: the Scores lists, and any table on a phone
        self.assertIn('table.all td.t{overflow-wrap:anywhere}', css)
        self.assertRegex(css, r'@media \(max-width:640px\)\{table thead\{display:none\}[^@]*\}td\.t\{overflow-wrap:anywhere\}')

    def test_a_column_heading_wraps_on_a_tablet(self):
        """The rule for narrow screens let headings wrap and lost to a stronger one that keeps them on one line, so the list of
        conflicts ran 49 pixels past a 768-pixel screen (December 2026). Named the same way inside thead, it wins."""
        css = self.read('ise.css')
        one_line = re.search(r'(table\.scored th[^,{]*)\{width:1%;white-space:nowrap\}', css).group(1)
        self.assertRegex(css, r'@media \(max-width:1000px\)\{[^@]*' + re.escape(one_line.replace('table.scored ', 'table.scored thead ')) + r'\{white-space:normal\}')

    def test_a_printouts_first_lines_are_explained(self):
        post = self.page[self.page.index('id="post"'):self.page.index('id="reply"')]
        self.assertIn('<code>===</code> lines that say which page it was printed from', post)
        with open(os.path.join(self.dir, 'data', 'outline-spec.json'), encoding='utf-8') as fh: d = json.load(fh)
        for name in ('reasons:', 'mode:', 'from:', 'printed:', 'depth:', 'cells:'): self.assertIn(name, d['how_to_read']['frontmatter'])

    def test_where_the_keys_are_listed_reads_as_one_sentence(self):
        self.assertIn('the list of every page</a> (works and the pages that argue a row included), and every topic&apos;s key and name are in',
                      self.page)


class TestAPrintoutAndAClaimsWordsAreInert(unittest.TestCase):
    """Two small builds of three pages: a claim whose words would end the page's structured data early is written so
    it cannot, and a printout carries the revision's time in UTC, or no printed: line when there is no revision."""

    @classmethod
    def setUpClass(cls):
        import tempfile
        import ise_tables as IT, render_site as RS
        pages = [dict(key='a', kind='belief', text='Officials should not trade stocks.'),
                 dict(key='r1', kind='claim', text='Officials who trade <!--<script> before votes profit from what they know.', parent='a'),
                 dict(key='r2', kind='claim', text='Trading rules are hard to enforce.', parent='a')]
        edges = [dict(page='a', section='argument', side='agree', claim='r1'), dict(page='a', section='argument', side='disagree', claim='r2')]
        cls.src = tempfile.mkdtemp(prefix='ise-inert-')
        IT.write_csv(pages, edges, cls.src, topics=[])
        cls.out, real = {}, RS.provenance
        try:
            for name, prov in (('rev', {'rev': 'abc1234', 'date': '2026-10-10', 'dirty': False, 'time': '2026-10-11T02:05Z'}),
                               ('none', {'rev': '', 'date': '', 'dirty': False})):
                RS.provenance = lambda *a, _p=prov, **k: _p
                cls.out[name] = tempfile.mkdtemp(prefix='ise-inert-out-')
                RS.build(cls.src, cls.out[name])
        finally:
            RS.provenance = real

    @classmethod
    def tearDownClass(cls):
        for d in [cls.src] + list(cls.out.values()): shutil.rmtree(d, ignore_errors=True)

    def read(self, build, *path):
        with open(os.path.join(self.out[build], *path), encoding='utf-8') as fh: return fh.read()

    def test_no_claims_words_change_where_the_structured_data_ends(self):
        for key in ('a', 'r1'):
            h = self.read('rev', 'p', key + '.html')
            i = h.index('<script type="application/ld+json">') + len('<script type="application/ld+json">')
            j = h.index('</script>', i)
            self.assertNotIn('<', h[i:j], key)
            self.assertEqual(json.loads(h[i:j])['@id'].rsplit('/', 1)[-1], key + '.html')
            self.assertIn('<h1', h[j:], f'{key}: the heading is not after the structured data')
        self.assertIn('&lt;!--&lt;script&gt;', self.read('rev', 'p', 'a.html'))

    def test_a_printout_carries_the_revisions_time_in_utc_or_no_time(self):
        self.assertIn('\nprinted: 2026-10-11T02:05Z\n', self.read('rev', 'p', 'a.txt'))
        self.assertNotIn('printed:', self.read('none', 'p', 'a.txt'))
        import render_site as RS, subprocess, datetime
        p = RS.provenance()
        if not p.get('rev'): self.skipTest('not in a git checkout')
        root = os.path.dirname(os.path.dirname(HERE))
        ct = subprocess.run(['git', '-C', root, 'log', '-1', '--format=%ct'], capture_output=True, text=True).stdout.strip()
        self.assertEqual(p['time'], datetime.datetime.fromtimestamp(int(ct), datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'))


def R_read(text, mode=None):
    import outline_read as R
    return R.read(text, mode)


def _small_corpus(pages, edges, topics=None):
    import ise_tables as IT, render_site as RS
    d = tempfile.mkdtemp(); IT.write_csv(pages, edges, d, topics=topics)
    c = RS.Corpus(d, 'x'); c.prov = {'rev': None, 'date': None, 'dirty': False}
    return c


def _plain(h): return re.sub(r'\s+', ' ', htmlmod.unescape(re.sub(r'<[^>]+>', ' ', h)))


class TestATopicPageCarriesEveryPartOfTheTopicTemplate(unittest.TestCase):
    """The Topic Template's parts the site once left out: the assumption bands, the core split, the Media column
    of Direction, the See lines, the two rungs above the branches, a second parent, a Dewey line, ranked tables
    folded and the rest not, criteria ranked by score, Sub-topics only on a directory page. Built on a small
    corpus so each part is exercised whatever the published tables hold."""

    @classmethod
    def setUpClass(cls):
        import render_site as RS
        pages = [dict(key='b', kind='belief', text='Rain is good for crops.', topic='t', positivity=80, strength='Strong'),
                 dict(key='r', kind='claim', text='Crops need water.', parent='b'),
                 dict(key='f', kind='claim', text='Wheat yields rose in the wet years of one county record.', parent='b', etype='record', erq='2', erp='100'),
                 dict(key='cr', kind='claim', text='Yield per acre rises in wet years.', parent='b')]
        edges = [dict(page='b', section='argument', side='agree', claim='r'),
                 dict(page='b', section='evidence', side='agree', claim='f', source='County crop record'),
                 # a section with nothing filed is left off a topic page, so the fixture files one entry in each
                 dict(page='t', section='topic_values', side='agree', extra='advertised: Plenty | critics: Waste'),
                 dict(page='t', section='engagement', category='1', side='agree', text='A farmer who plants by the forecast.', extra='example: careful farmer'),
                 dict(page='t', section='common', category='shared', text='Both sides want a harvest.')]
        for i in range(6):
            pages.append(dict(key=f'm{i}', kind='media', text=f'Book number {i} about rain', parent='b'))
            edges.append(dict(page='b', section='media', side='agree', claim=f'm{i}'))
        pages.append(dict(key='mi', kind='claim', text='Three county plans quote Book number 3.', parent='m3', etype='record', erq='2', erp='100'))
        edges.append(dict(page='m3', section='impact', side='agree', claim='mi'))
        # typed the strongest position first, so an order read off the page is the scale's and not the order of filing
        edges += [dict(page='t', section='stack', category='support', text='Water is what limits yield nearly everywhere.'),
                  dict(page='t', section='stack', category='skeptical', text='Rain is overrated for most crops.'),
                  dict(page='t', section='direction', category='-100', side='disagree', text='Rain ruins farms.'),
                  dict(page='t', section='rung', category='A', side='agree', text='Dry regions gain most from rain.', extra='branch: Where it falls'),
                  dict(page='t', section='stack', category='split', text='Whether water or soil limits yield.'),
                  dict(page='t', section='rung', category='general', side='agree', text='Nature provides.'),
                  dict(page='t', section='rung', category='political', side='agree', text='Farm policy should follow the weather.'),
                  dict(page='t', section='rung', category='topic', side='disagree', text='Rain matters less than people think.'),
                  dict(page='t', section='criteria', text='A typed criterion with no page.'),
                  dict(page='t', section='criteria', claim='cr', text=''),
                  dict(page='t', section='related', category='parent', text='q')]
        topics = [dict(key='p', name='Farming', parent='', definition='', scope='', axis='', dewey=''),
                  dict(key='q', name='Climate', parent='', definition='', scope='', axis='', dewey=''),
                  dict(key='t', name='Weather', parent='p', definition='', scope='', axis='more rain is better for farming', dewey='551.6'),
                  dict(key='k', name='Drought', parent='t', definition='', scope='', axis='', dewey='')]
        cls.c = _small_corpus(pages, edges, topics)
        cls.h = RS.collapse_tables(RS.render_topic(cls.c, 't', 'x'))
        cls.t = _plain(cls.h)
        cls.dir = RS.render_topic(cls.c, 'p', 'x')

    def _between(self, a, b):
        i = self.t.find(a); j = self.t.find(b, i + 1)
        self.assertGreater(i, -1, a); self.assertGreater(j, i, b)
        return self.t[i:j]

    def _rows(self, a, b, h=None):
        """The rows of the table between two headings, each as the plain text of its cells."""
        h = h or self.h
        i = h.index(a); j = h.index(b, i)
        return [[_plain(x).strip() for x in re.findall(r'<td\b[^>]*>(.*?)</td>', r, re.S)] for r in re.findall(r'<tr\b[^>]*>.*?</tr>', h[i:j], re.S) if '<td' in r]

    def _without(self, drop, **columns):
        """The page with the entries `drop` picks taken off the topic, and columns of its belief changed."""
        import render_site as RS
        rows, sp = self.c.topic_rows['t'], self.c.specs[self.c.tabs['b']]
        kept = {k: sp.get(k) for k in columns}
        self.c.topic_rows['t'] = [r for r in rows if not drop(r)]; sp.update(columns)
        try: return RS.finish(RS.render_topic(self.c, 't', 'x'))
        finally: self.c.topic_rows['t'] = rows; sp.update(kept)

    def test_the_assumption_stack_shows_the_bands_something_is_filed_in(self):
        """A band with nothing filed in it is left out, and nothing says so (the owner, December 2026: hide what has
        nothing). It had been drawn with a blank cell, on every topic that has this part."""
        rows = self._rows('Assumption Stack Behind Each Position', 'Core Values Conflict')
        self.assertEqual([r[0].split(' (')[0] for r in rows], ['-50% to -20%', '+50% to +100%'], 'the bands shown are not the ones filled, in the scale\'s order')
        self.assertEqual([r[1] for r in rows], ['Rain is overrated for most crops.', 'Water is what limits yield nearly everywhere.'])
        self.assertNotIn('Nothing here yet', self.t)

    def test_claim_strength_keeps_its_four_bands_once_one_has_something(self):
        """Each band's row holds the words that give it away, so the four are shown together or not at all."""
        a, b = 'id="claim-strength"', 'id="specificity"'
        rows = self._rows(a, b)
        self.assertEqual([r[0].split(' (')[0] for r in rows], ['Modest', 'Moderate', 'Strong', 'Total'])
        self.assertEqual([bool(r[1]) for r in rows], [False, False, True, False])
        bare = self._without(lambda r: False, strength='')
        self.assertNotIn(a, bare, 'the scale is drawn with nothing on it')
        self.assertIn('id="add-strength"', bare[bare.index('id="add-parts"'):], 'the way to file the first one went with the scale')

    def test_an_engagement_level_nothing_is_filed_at_is_left_out(self):
        rows = self._rows('id="engagement"', 'Common Ground and Compromise')
        self.assertEqual([r[0].split(' Passive')[0] for r in rows], ['1. Preference'])

    def test_the_core_split_heads_the_stack_and_is_absent_without_a_row(self):
        import render_site as RS
        self.assertIn('Core split: Whether water or soil limits yield.', self.t)
        # the split is the topic's own line, so it stays above the table; how to read the table goes below it
        block = self.h[self.h.find('Assumption Stack Behind Each Position'):self.h.find('Core Values Conflict')]
        self.assertLess(block.find('Core split:'), block.find('<table'), 'the core split is no longer above the stack')
        self.assertGreater(block.find('Not a fourth axis'), block.find('</table>'), 'the stack is explained before it is shown')
        rows = self.c.topic_rows['t']
        self.c.topic_rows['t'] = [r for r in rows if r.get('category') != 'split']
        try: self.assertNotIn('Core split', _plain(RS.render_topic(self.c, 't', 'x')))
        finally: self.c.topic_rows['t'] = rows

    def test_direction_names_the_work_that_moved_the_band_most(self):
        i = self.h.find('id="direction"'); j = self.h.find('id="claim-strength"')
        table = self.h[i:j]
        self.assertRegex(table, r'<th\b[^>]*>Media</th>')
        row = re.search(r'<tr><td class="band b-p100">.*?</tr>', table, re.S).group(0)
        self.assertEqual(re.findall(r'<a href="\.\./p/[^"]+">(Book number \d about rain)</a>', row), ['Book number 3 about rain'])
        typed = re.search(r'<tr><td class="band b-n100">.*?</tr>', table, re.S).group(0)
        self.assertIn('Rain ruins farms.', typed)
        self.assertNotIn('Book number', typed)
        self.assertEqual(re.findall(r'<td class="band (b-\w+)">', table), ['b-n100', 'b-p100'], 'a position nothing is filed at is drawn')

    def test_four_tables_point_at_their_framework(self):
        for label, target in (('Full Positivity Framework', 'grouping.html#direction'), ('General to Specific Framework', 'grouping.html#specificity'),
                              ('Evidence Scoring Methodology', 'method.html#starts'), ('Media Framework', 'method.html#media')):
            self.assertRegex(self.h, r'<p class="see">See: <a href="\.\./' + re.escape(target) + '">' + label + '</a></p>')

    def test_the_rungs_above_the_branches_print_in_order(self):
        block = self._between('Continuum 3', 'Assumption Stack Behind Each Position')
        i, j, k = block.find('Most General'), block.find('Political/Ethical Philosophy'), block.find('This Topic')
        self.assertTrue(-1 < i < j < k, 'the rungs are missing or out of order')
        self.assertIn('Farm policy should follow the weather', block[j:k])
        self.assertIn('Rain matters less than people think', block[k:])
        arrow = block.find('branches into subcategories \u2193')
        self.assertLess(k, arrow, 'no arrow leads from the rungs to the branches')
        self.assertLess(arrow, block.find('Dry regions gain most from rain.'))
        a, b = 'id="specificity"', 'Assumption Stack Behind Each Position'
        some = _plain(self._without(lambda r: r.get('section') == 'rung' and r.get('category') in ('political', 'A')))
        some = some[some.index('Continuum 3'):some.index(b)]
        self.assertIn('Most General', some); self.assertIn('This Topic', some)
        self.assertNotIn('Political/Ethical Philosophy', some, 'a rung nothing is filed at is drawn')
        self.assertNotIn('branches into subcategories \u2193', some, 'an arrow leads to branches nobody has filed')
        # with nothing typed the tree is the topic's beliefs, and with none of those placed there is no tree
        own = self._without(lambda r: r.get('section') == 'rung')
        self.assertEqual([r[0] for r in self._rows(a, b, own)], ['Most General (Worldview)'])
        self.assertNotIn(a, self._without(lambda r: r.get('section') == 'rung', positivity=None), 'the tree is drawn with nothing on it')

    def test_a_second_parent_and_the_dewey_line(self):
        block = self._between('Related Topics', 'Contribute')
        self.assertIn('Farming', block); self.assertIn('Climate', block)
        self.assertIn('<p class="filed" id="filed">Dewey 551.6</p>', self.h)
        self.assertGreater(self.h.find('class="filed"'), self.h.rfind('</h2>'), 'the Dewey number is not at the foot of the topic page')
        self.assertNotIn('Dewey', _plain(self.dir))

    def test_the_facts_under_a_topics_name_take_a_line_each_and_leave_no_gap(self):
        """Definition and Scope are each typed or left empty. With Scope empty, as on most topics, the page had
        a blank line where it would have been, and a topic with neither had an empty paragraph."""
        import render_site as RS
        t = self.c.topics['t']; kept = dict(t)
        typed = dict(definition='What the sky does from day to day.', scope='Not the climate.')
        seen = 0
        try:
            for mask in range(4):
                want = [k for i, k in enumerate(typed) if mask >> i & 1]
                t.update({k: typed[k] if k in want else '' for k in typed})
                h = RS.render_topic(self.c, 't', 'x')
                block = re.search(r'</h1>\s*(<p\b[^>]*class="meta"[^>]*>.*?</p>)?', h, re.S).group(1)
                if not want:
                    self.assertIsNone(block, 'a topic with nothing typed under its name has a paragraph there')
                    continue
                self.assertIsNotNone(block, want)
                lines = re.sub(r'^<p\b[^>]*>|</p>$', '', block).split('<br>')
                got = [m.group(1).lower() if m else line
                       for line in lines for m in [re.match(r'<strong>(\w+):</strong> \S', line)]]
                self.assertEqual(got, want, block)
                seen += 1
        finally:
            t.clear(); t.update(kept)
        self.assertEqual(seen, 3)

    def test_only_ranked_tables_fold(self):
        folded = re.findall(r'<table\b[^>]*id="t[^"]*"[^>]*class="([^"]*)"', self.h)
        self.assertTrue(folded, 'the six works did not fold')
        self.assertTrue(all('ranked' in f for f in folded), folded)
        self.assertIn('Top 5 of 6 shown', self.t)

    def test_criteria_rank_scored_rows_first(self):
        block = self._between('Best Objective Criteria', 'Best Media and Resources')
        self.assertLess(block.find('Yield per acre rises'), block.find('A typed criterion with no page'))

    def test_sub_topics_are_a_directory_table_and_axis_pages_list_them_in_related(self):
        self.assertNotRegex(self.h, r'<h2\b[^>]*>Sub-topics</h2>')
        self.assertIn('Drought', self._between('Related Topics', 'Contribute'))
        self.assertRegex(self.dir, r'<h2\b[^>]*>Sub-topics</h2>')
        self.assertRegex(self.dir, r'<h2\b[^>]*id="related"[^>]*>Related Topics</h2>')

    def test_the_contribute_caption_names_the_tables_that_take_no_row(self):
        self.assertIn('the Evidence Ledger and Best Media are read from the belief pages', self._between('Contribute', 'Built from'))

    def test_what_this_page_does_follows_the_analysis(self):
        """Rule 1: any "what this is" text comes after the analysis, so the callout sits after Best Media and before
        Related Topics, not between the metrics and Direction."""
        m = re.search(r'<div\b[^>]*class="callout"[^>]*><strong>What this page does\.', self.h)
        self.assertIsNotNone(m, 'the page no longer says what it does')
        i = m.start()
        media = re.search(r'<h2\b[^>]*>Best Media and Resources</h2>', self.h)
        self.assertIsNotNone(media, 'the page has lost its Best Media heading')
        self.assertGreater(i, media.start())
        self.assertGreater(self.h.find('id="direction"'), -1)
        self.assertGreater(i, self.h.find('id="direction"'))
        self.assertLess(i, self.h.find('id="related"'))

    def test_every_section_shows_its_table_before_it_explains_it(self):
        """The owner's rule (December 2026): explanations go at the bottom, short, and link to the longer account. A
        section is its heading, what it shows, then the caption saying how to read it, then the link to the longer
        account where it has one. All that may sit above a table is the topic's own typed line: what a positive
        position means, or the assumption the two sides split on."""
        heads = list(re.finditer(r'<h2\b[^>]*>(.*?)</h2>', self.h, re.S))
        self.assertGreaterEqual(len(heads), 12, 'the page has lost sections')
        explained = 0
        for m, nxt in zip(heads, heads[1:]):
            name = _plain(m.group(1)).strip(); block = self.h[m.end():nxt.start()]
            first = block.find('<table')
            above = block[:first] if first > -1 else ''
            above = re.sub(r'<(p|div) class="cap"><strong>(?:Positive means|Core split):</strong>.*?</\1>', '', above, flags=re.S)
            self.assertEqual(_plain(above).strip(), '', f'{name}: something is explained above the table')
            caps = [c.start() for c in re.finditer(r'<p class="cap below">', block)]
            if not caps: continue
            explained += 1
            shown = block.rfind('</table>')
            self.assertGreater(shown, -1, f'{name}: a section explains a table it does not show')
            self.assertGreater(min(caps), shown, f'{name}: the caption comes before what it explains')
        self.assertGreaterEqual(explained, 9, 'the sections have lost their captions')
        for see in re.finditer(r'<p class="see">', self.h):
            self.assertRegex(self.h[:see.start()], r'<p class="cap below">(?:(?!</p>).)*</p>$', 'a link to the longer account does not follow its caption')

    def test_the_metrics_box_holds_counts_and_what_they_mean_is_at_the_foot(self):
        box = re.search(r'<div class="metrics">.*?</div>', self.h, re.S).group(0)
        fine = re.search(r'<p class="fine">(.*?)</p>', box, re.S)
        self.assertIsNotNone(fine, 'the metrics box no longer counts what is beneath the topic')
        self.assertLessEqual(len(_plain(fine.group(1)).strip()), 80, 'the metrics box has grown an explanation')
        self.assertIn('href="#about"', fine.group(1), 'the metrics box does not lead to what the metrics mean')
        about = self.h.find('id="about"')
        self.assertGreater(about, self.h.find('Best Media and Resources'), 'what the page does is said before the page has shown it')
        after = _plain(self.h[about:self.h.find('id="related"')])
        for words in ('Where the scores come from', 'What an author typed'): self.assertIn(words, after)
        self.assertEqual('Importance' in _plain(box), 'Importance' in after, 'a figure is shown and not explained, or explained and not shown')

    def test_a_subject_page_lists_what_is_filed_before_it_says_why_it_has_no_scale(self):
        """A topic with beliefs and no axis is a subject nobody is for or against. The topic here has an axis, so it is
        rendered once with the axis taken away."""
        import render_site as RS
        was = self.c.topics['t']['axis']
        self.c.topics['t']['axis'] = ''
        try: h = RS.render_topic(self.c, 't', 'x')
        finally: self.c.topics['t']['axis'] = was
        i = h.find('is a subject, not a position')
        self.assertGreater(i, -1, 'a subject with no sides no longer says why it has no scale')
        filed = re.search(r'<h2\b[^>]*>Beliefs filed beneath this topic</h2>', h)
        self.assertIsNotNone(filed, 'the subject page has lost its list of beliefs')
        self.assertGreater(h.find('</table>', filed.end()), -1, 'the subject page lists no belief')
        self.assertGreater(i, h.find('</table>', filed.end()), 'the page explains itself before it lists what is filed')
        self.assertLess(i, h.find('id="related"'))

    def test_a_belief_page_names_its_topics_dewey_class_only_when_typed(self):
        import render_site as RS
        filed = lambda: re.search(r'<p class="filed"[^>]*>.*?</p>', RS.render_belief(self.c, self.c.tabs['b']), re.S).group(0)
        self.assertIn('Dewey 551.6', filed())
        was = self.c.topics['t']['dewey']
        self.c.topics['t']['dewey'] = ''
        try: self.assertNotIn('Dewey', filed())
        finally: self.c.topics['t']['dewey'] = was

    def test_importance_is_left_off_when_no_belief_beneath_lists_an_interest(self):
        """A metric with nothing behind it is not shown, and no sentence stands in for it."""
        line = re.search(r'<div class="metrics">.*?</div>', self.h, re.S).group(0)
        self.assertIn('Evidence Depth', line); self.assertIn('Controversy', line)
        self.assertNotIn('Importance', line)
        self.assertNotIn('class="empty"', line)


class TestTopicImportanceIsComputedNeverTyped(unittest.TestCase):
    """A topic's Importance is the highest importance among the beliefs filed under it, each read the way views.py reads
    a belief's (the most valid interest it lists), grey while nothing behind it is argued. Nothing reads it."""

    def corpus(self, grounded):
        import render_site as RS
        i2 = dict(key='i2', kind='interest', text='Gardeners need water in dry summers.')
        if grounded: i2.update(etype='statistics', erq=3, erp=100)
        pages = [dict(key='b1', kind='belief', text='Rain is good for crops.', topic='t', positivity=80),
                 dict(key='b2', kind='belief', text='Wet summers raise vegetable yields.', topic='t', positivity=60),
                 dict(key='b3', kind='belief', text='Irrigation beats waiting for rain.', topic='t', positivity=-40),
                 dict(key='i1', kind='interest', text='Farmers need a dependable harvest.'), i2]
        edges = [dict(page='b1', section='interest', side='agree', claim='i1'),
                 dict(page='b2', section='interest', side='disagree', claim='i2')]
        topics = [dict(key='t', name='Weather', parent='', definition='', scope='', axis='more rain is better for farming', dewey='')]
        c = _small_corpus(pages, edges, topics)
        return c, RS.render_topic(c, 't', 'x')

    def test_the_highest_importance_beneath_prints_on_the_metrics_line(self):
        import render_site as RS, views as VW
        c, h = self.corpus(grounded=True)
        line = re.search(r'<div class="metrics">.*?</div>', h, re.S).group(0)
        top = max((VW.importance(c, b) for b in c.topic_beliefs('t') if VW.importance(c, b)), key=lambda im: im['value'])
        self.assertGreater(top['value'], 0.5)
        self.assertTrue(top['argued'])
        self.assertRegex(line, r'Importance</a>: <strong>' + re.escape(RS.f2(top['value'])) + r'</strong>, from <a href="\.\./p/[^"]+">Wet summers raise')
        self.assertEqual(RS.topic_importance(c, c.topic_beliefs('t'))[2], c.tabs['b2'])

    def test_it_is_grey_while_nothing_behind_it_is_argued(self):
        c, h = self.corpus(grounded=False)
        line = re.search(r'<div class="metrics">.*?</div>', h, re.S).group(0)
        self.assertRegex(line, r'Importance</a>: <strong><span class="g">0\.50</span></strong>')

    def test_it_moves_no_other_number(self):
        a, _ = self.corpus(grounded=True)
        for key in ('b1', 'b2', 'b3'):
            pid = a.tabs[key]
            self.assertAlmostEqual(a.truth(pid), 0.5, places=12)
            self.assertAlmostEqual(a.stats(pid)['belief'], 0.0, places=12)


class TestAnEquivalencePageShowsWhatTheTemplateAsks(unittest.TestCase):
    """The Belief Equivalency template's parts the site can print without a new rule: the wording measure and its
    reversal flags, the wording that stands in, where the two sit among the other pages, the unfilled assumptions
    named rather than dropped, the pattern note, the pair and verdict in the JSON; and on a belief page, Similar
    Beliefs ranked by Equivalence with no constant printed where no equivalence page exists."""

    @classmethod
    def setUpClass(cls):
        import render_site as RS
        pages = [dict(key='x', kind='belief', text='Taxes on sugar cut obesity.'),
                 dict(key='y', kind='belief', text='Taxes on sugar do not cut obesity.'),
                 dict(key='e', kind='equivalence', text='', parent='x', x='x', y='y'),
                 dict(key='s1', kind='claim', text='Sugar taxes always cut obesity everywhere.', parent='x'),
                 dict(key='s2', kind='claim', text='Sugar taxes cut obesity in every country.', parent='x'),
                 dict(key='e2', kind='equivalence', text='', parent='x', x='x', y='s2'),
                 dict(key='f', kind='claim', text='A study found lower obesity after the tax.', parent='x')]
        edges = [dict(page='x', section='similar', side='extreme', claim='s1'),
                 dict(page='x', section='similar', side='extreme', claim='s2', equiv='e2'),
                 dict(page='x', section='evidence', side='agree', claim='f')]
        cls.pages, cls.edges, cls.c = pages, edges, _small_corpus(pages, edges)
        cls.e = cls.c.tabs['e']
        cls.h = RS.render_special(cls.c, cls.e); cls.t = _plain(cls.h)
        cls.b = RS.render_belief(cls.c, cls.c.tabs['x'])

    def test_the_check_table_reads_the_wordings_and_names_who_stands_in(self):
        self.assertIn('How alike the two wordings read (spelling, not meaning)', self.t)
        self.assertIn('one says the opposite of the other', self.t)
        self.assertIn('moves no score', self.t)
        self.assertIn('Wording that stands in (0.90 or more)', self.t)

    def test_the_network_readout_counts_three_layers_and_moves_nothing(self):
        import render_site as RS
        def block(h):
            i = h.find('Where the Two Sit Among the Other Pages')
            return _plain(h[i:h.index('</section>', i)]) if i >= 0 else ''
        here = block(RS.finish(self.h))
        self.assertIn('Layer Belief X Belief Y Shared Pages it reads 4 0 0% Findings it cites 1 0 0% Reasons and findings Only on X A study found lower obesity', here)
        self.assertIn('none of it moves a score', here)
        self.assertNotIn('Pages that read it', here, 'no page lists either belief')
        self.assertNotIn('Only on Y', here, 'nothing is filed on Y')
        # a belief that lists X, and a finding the two share, fill the layer and the column that were left off
        c = _small_corpus([*self.pages, dict(key='r', kind='belief', text='Cities should tax sugar.')],
                          [*self.edges, dict(page='r', section='argument', side='agree', claim='x'), dict(page='y', section='evidence', side='disagree', claim='f')])
        full = block(RS.finish(RS.render_special(c, c.tabs['e'])))
        self.assertIn('Pages that read it 1 0 0%', full)
        self.assertIn('Findings it cites 1 1 100% Reasons and findings Shared A study found lower obesity', full)
        # and with nothing listed under either and neither listed anywhere, there is nothing to compare
        self.assertEqual(block(RS.finish(RS.render_special(*(lambda k: (k, k.tabs['e']))(_small_corpus(self.pages[:3], []))))), '')

    def test_unfilled_assumptions_are_named_with_their_first_forms(self):
        i = self.t.find('Add to this page'); self.assertGreater(i, -1)
        self.assertNotIn('Not filled in yet', self.t)
        links = add_links(self.h)
        self.assertEqual(links['add-assumption']['text'], 'Add the first assumption'); self.assertEqual(links['add-bias']['text'], 'Add the first bias')
        # an equivalence has two wordings and not a claim, so each form's two sides are named for them, on the link
        import render_site as RS
        for fid, sec in (('add-assumption', 'assume'), ('add-bias', 'bias')):
            self.assertEqual(links[fid]['o'], {'sides': [x.lower() for x in RS.KINDS['equivalence'][sec]]}, f'{fid}: the sides are the belief page\'s')

    def test_what_the_labels_mean_is_in_the_guide_and_not_on_the_page(self):
        from build_subpages import KINDS, meanings
        import reading as G
        says, guide = meanings(KINDS['equivalence']['pattern_note']), str(next(p for p in G.other_pages() if p[0] == 'equivalence-page'))
        for p_ in ('Same truth conditions', 'Different evidence', 'Different assumptions', 'Different policy implication'):
            self.assertIn(p_, says)
            self.assertIn(says[p_], guide)
            self.assertNotIn(says[p_], self.t)
        self.assertIn('reading.html#equivalence-page', self.h)

    def test_the_json_carries_the_pair_and_the_verdict(self):
        import render_site as RS
        j = RS.page_json(self.c, self.e)
        self.assertEqual((j['x'], j['y']), ('x', 'y'))
        self.assertEqual(j['verdict'], RS.equiv_verdict(j['truth']))
        self.assertNotIn('verdict', RS.page_json(self.c, self.c.tabs['x']))
        self.assertEqual(j['scorecard_rule'], {'value': None, 'inputs_not_filled_in': ['synonym', 'overlap', 'balance', 'penalties'], 'used': False})

    def test_the_scorecard_rule_is_shown_beside_the_argued_score_only_once_it_has_a_value(self):
        """The rule is worked out only from inputs the tables hold. Three of its four have no column yet, so it gives no
        number, and a line with nothing to show is left off the check table (the owner, December 2026: "Just hide fields
        that don't have findings yet."). With every input in, the row is shown, marked as not used."""
        import render_site as RS
        ROW = r'<tr><td class="rk">\d+</td><td class="lab">Scorecard rule[^<]*</td><td class="u">(.*?)</td></tr>'
        self.assertIsNone(re.search(ROW, self.h, re.S), 'the scorecard row is shown with no value to show')
        for said in ('inputs not filled in', 'Scorecard rule'): self.assertNotIn(said, self.t)
        was = RS.scorecard_rule
        RS.scorecard_rule = lambda c, pid: dict(inputs={'synonym': 0.9, 'overlap': 0.8, 'balance': 1.0, 'penalties': 0.0}, missing=[], value=0.88)
        try: filled = RS.render_special(self.c, self.e)
        finally: RS.scorecard_rule = was
        row = re.search(ROW, filled, re.S)
        self.assertIsNotNone(row, 'no scorecard row in the check table once the rule has a value')
        self.assertIn('0.40 x synonym + 0.40 x overlap + 0.20 x balance, minus penalties', _plain(filled))
        self.assertEqual(row.group(1), '0.88. Shown for comparison; not used.')
        c = _small_corpus([dict(key='x', kind='belief', text='Taxes on sugar cut obesity.'),
                           dict(key='y', kind='belief', text='Sugar taxes reduce obesity.'),
                           dict(key='e', kind='equivalence', text='', parent='x', x='x', y='y'),
                           dict(key='a', kind='claim', text='Both claims are settled by the same obesity counts.', parent='e',
                                etype='statistics', erq=3, erp=100)],
                          [dict(page='e', section='argument', side='agree', claim='a')])
        r = RS.scorecard_rule(c, c.tabs['e'])
        self.assertAlmostEqual(r['inputs']['balance'], 1.0)
        self.assertIsNone(r['value'])
        self.assertEqual(r['missing'], ['synonym', 'overlap', 'penalties'])
        self.assertNotIn('Scorecard rule', RS.render_special(c, c.tabs['e']))

    def test_the_verdict_reads_the_four_bands_everywhere(self):
        import render_site as RS, build_subpages as BS
        bands = [(0.95, 'Merge candidate: the arguments should live on one page'), (0.90, 'Merge candidate: the arguments should live on one page'),
                 (0.80, 'Merge with a note naming the difference'), (0.75, 'Merge with a note naming the difference'),
                 (0.60, 'Overlapping: keep both pages and name the difference on each'), (0.50, 'Overlapping: keep both pages and name the difference on each'),
                 (0.49, 'Distinct claims: keep both and cross-link'), (0.0, 'Distinct claims: keep both and cross-link')]
        for t, words in bands: self.assertEqual(RS.equiv_verdict(t), words, t)
        formula = BS.equiv_verdict_formula()
        self.assertEqual([formula.find(w) > -1 for _, w in BS.EQUIV_BANDS], [True] * 4)
        self.assertIn(BS.equiv_verdict_formula(), BS.KINDS['equivalence']['readout'])
        self.assertIn('Verdict ' + RS.equiv_verdict(self.c.truth(self.e)), self.t)
        def said(b):
            i = b.find('Ways of Saying the Same Thing</span>'); self.assertGreater(i, -1)
            return b[i:b.find('</section>', i)]
        self.assertIn('Not argued yet', said(self.b), 'an equivalence nobody has argued is given a verdict')
        self.assertNotIn('Sugar taxes cut obesity in every country', said(self.b), 'a more extreme belief is listed as the same thing')
        c = _small_corpus([dict(key='x', kind='belief', text='Taxes on sugar cut obesity.'),
                           dict(key='y', kind='belief', text='Sugar taxes lower obesity.'),
                           dict(key='e', kind='equivalence', text='', parent='x', x='x', y='y')],
                          [dict(page='e', section='argument', side='agree', text='Both name the same tax and the same effect.')])
        block = said(RS.render_belief(c, c.tabs['x']))
        self.assertNotIn('Not argued yet', block)
        self.assertIn(RS.equiv_verdict(c.truth(c.tabs['e'])), block)

    def test_similar_beliefs_rank_by_equiv_and_print_no_constant(self):
        i = self.b.find('Similar Beliefs'); block = self.b[i:self.b.find('</section>', i)]
        self.assertLess(block.find('in every country'), block.find('always cut obesity everywhere'), 'the row with an equivalence page is not first')
        row = block[block.find('always cut obesity everywhere'):]
        row = row[:row.find('</tr>')]
        self.assertNotIn('not argued yet', row)
        cell = re.search(r'<td class="ex">(.*?)</td>', row, re.S)
        self.assertIsNotNone(cell, 'the row has lost its Equivalence cell')
        self.assertEqual(_plain(cell.group(1)).strip(), 'post whether it is the same claim', 'a wording with no equivalence page shows more than the link that opens one')
        # the link beside a similar belief posts whether the two are the same claim, which the uniqueness part of the list holds
        self.assertRegex(row, r'<a class="argue" href="\.\./vocab\.html\?page=x&amp;row=s1#uniq"[^>]*>post whether it is the same claim</a>')
        self.assertNotRegex(row, r'<span class="n c"[^>]*>0\.50</span></td><td class="n1">')


class TestTheGuideCarriesTheExplanations(unittest.TestCase):
    """The owner's direction (December 2026): a belief page keeps at most a line under each table and links each
    section's heading to reading.html, which holds the full account. These pin both halves, so the paragraphs do
    not grow back onto thousands of pages and the guide does not lose what the pages stopped saying."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html') or not os.path.isdir(cls.parent.dir): cls.parent.setUpClass()
        cls.c, cls.html, cls.dir = cls.parent.c, cls.parent.html, cls.parent.dir
        cls.claims = [p for p in cls.c.specs if cls.c.kind(p) in ('belief', 'claim')]
        with open(os.path.join(cls.dir, 'reading.html'), encoding='utf-8') as fh: cls.guide = fh.read()

    def part(self, anchor):
        i = self.guide.find(f'<section id="{anchor}">')
        self.assertGreaterEqual(i, 0, f'the guide has no part {anchor!r}')
        return self.guide[i:self.guide.find('</section>', i)]

    def test_the_guide_says_what_every_label_over_a_reason_means(self):
        from build_subpages import KINDS, meanings
        held = 0
        for kind, K in KINDS.items():
            part = self.part('work-page' if kind == 'media' else f'{kind}-page')
            for labels, note in (('patterns', 'pattern_note'), ('patterns2', 'pattern_note2')):
                says = meanings(K.get(note, ''))
                self.assertEqual(sorted(says), sorted(w for side in K.get(labels, ()) for w in side), f'{kind}: each label is explained once')
                for w, m in says.items():
                    held += 1
                    self.assertIn(f'<strong>{w}</strong>: {m}', part)
        self.assertGreater(held, 50)

    def test_every_link_to_the_guide_lands_on_a_part_of_it(self):
        import reading as G
        ids = set(re.findall(r'<section id="([\w-]+)">', self.guide))
        self.assertEqual(ids, G.ANCHORS)
        seen = set()
        for pid in self.claims:
            for a in re.findall(r'href="\.\./reading\.html#([\w-]+)"', self.html[pid]):
                self.assertIn(a, ids, f'{self.c.key[pid]} links to reading.html#{a}, which the guide does not have')
                seen.add(a)
        self.assertGreater(len(seen), 20, 'hardly any section links the guide')

    def test_every_section_heading_on_a_belief_page_links_its_part_of_the_guide(self):
        checked = 0
        for pid in self.claims:
            for title, rest in re.findall(r'<h2><span>([^<]+)</span>(.*?)</h2>', self.html[pid]):
                self.assertIn('href="../reading.html#', rest, f'{self.c.key[pid]}: {title} does not link the guide')
                checked += 1
        self.assertGreater(checked, len(self.claims) * 5)

    def test_the_readout_names_the_row_each_side_ranks_first(self):
        """The guide says Strongest reason for and against are the rows the Argument Trees rank first. The readout
        used to take the row largest in size, which could be a reason argued false, counting for the other side, from
        the foot of its own table."""
        checked = 0
        for pid in self.claims:
            h = self.html[pid]
            block = sec_block(h, 'Argument Trees')
            for lab, cls in (('Strongest reason for', 'agree'), ('Strongest reason against', 'disagree')):
                m = re.search(r'<dt>' + lab + r'</dt><dd>(.*?) <span class="tn"', h, re.S)
                if not m: continue
                side = re.search(r'<div class="side ' + cls + r'"><h[34]>[^<]*</h[34]>(.*?)</table>', block, re.S)
                self.assertIsNotNone(side, f'{self.c.key[pid]}: the readout names a {lab.lower()} but the trees have no such side')
                first = re.search(r'<td class="t">(.*?)</td>', side.group(1), re.S)
                self.assertTrue(first and first.group(1).startswith(m.group(1)),
                                f'{self.c.key[pid]}: {lab} is not the row its side of the Argument Trees ranks first')
                checked += 1
        self.assertGreater(checked, 100, 'hardly any readout named a strongest reason, so the order was barely checked')

    def test_a_grey_number_in_the_readout_comes_with_its_key(self):
        """Grey is the readout's only mark that a number is a starting point nothing stands behind. The sentence that
        said so moved to the guide with the rest; a colour key is what a layout cannot say, so it is the caption."""
        import render_site as RS
        grey = plain = 0
        for pid in self.claims:
            h = self.html[pid]
            i = h.find('<span>What the numbers are made of</span>'); block = h[i:h.find('</section>', i)]
            has = '<span class="g"' in block
            self.assertEqual(RS.GREY_KEY in block, has, f'{self.c.key[pid]}: the readout\'s grey key does not match its grey numbers')
            grey += has; plain += not has
        self.assertGreater(grey, 0, 'no readout printed a grey number, so the key was not checked')
        self.assertGreater(plain, 0, 'every readout printed a grey number, so a key printed everywhere would pass')

    def test_a_caption_under_a_table_is_one_line(self):
        """What the layout cannot say (a formula, that a column is typed) in a line; anything longer is the guide's."""
        checked = 0
        for pid in self.claims:
            for b in re.findall(r'<p class="blurb">(.*?)</p>', self.html[pid], re.S):
                self.assertLessEqual(len(readable(b).split()), 30, f'{self.c.key[pid]}: a caption has grown back: {readable(b)[:120]}')
                checked += 1
        self.assertGreater(checked, len(self.claims))

    def test_every_section_heading_on_another_kind_of_page_links_its_part_of_the_guide(self):
        """The same direction on the pages that are not beliefs or claims: linkage, importance, interest, uniqueness,
        equivalence and driver pages, and the page for a book, study or other work. Each keeps one caption line under a
        section and links its heading to the guide, which has a part for each kind (`<kind>-page`) and a sub-part for
        each section of a work page (`work-*`)."""
        ids = set(re.findall(r'<(?:section|h3)\b[^>]*\bid="([\w-]+)"', self.guide))
        kinds, checked = set(), 0
        for pid in self.c.specs:
            k = self.c.kind(pid)
            if k in ('belief', 'claim'): continue
            for title, rest in re.findall(r'<h2><span>([^<]+)</span>(.*?)</h2>', self.html[pid]):
                m = re.search(r'href="\.\./reading\.html#([\w-]+)"', rest)
                self.assertIsNotNone(m, f'{self.c.key[pid]} ({k}): {title} does not link its part of the guide')
                self.assertIn(m.group(1), ids, f'{self.c.key[pid]}: {title} links reading.html#{m.group(1)}, which the guide does not have')
                checked += 1
            kinds.add(k)
        self.assertGreaterEqual(len(kinds), 5, 'the headings were checked on too few kinds of page')
        self.assertGreater(checked, len(kinds) * 4)

    def test_the_guide_says_what_each_kind_of_page_once_defined(self):
        for kind, said in (
            ('linkage', ('Being listed under the claim counts as one reason', 'the linkage reads no higher than the weakest of them', 'came true, and a result both sides expect should score low',
                         'really speaks to that interest', 'A relevance fallacy')),
            ('importance', ('nobody argues importance twice', 'To dispute an importance')),
            ('interest', ('how legitimate the interest is in general', 'argued on a driver page', 'what each side expects the measure to show', 'no score reads them')),
            ('uniqueness', ('Z keeps all of its own', 'X adds about 10 percent')), ('equivalence', ('shows this score as Equivalence', 'belong on one page')),
            ('driver', ('shows this score as Drives', 'by argument and never by power')),
            ('work', ('That is its Quality', 'the page only reads their scores', 'That is its Influence', 'with linkage as the weight', 'a large audience that already agreed is not influence'))):
            part = readable(self.part(f'{kind}-page'))
            for x in said: self.assertIn(x, part, f'{kind}: the guide no longer says this, and no page does')
        self.assertIn('is a container for reasons rather than a reason', readable(self.guide))

    def test_a_caption_on_another_kind_of_page_is_one_line(self):
        checked = 0
        for pid in self.c.specs:
            if self.c.kind(pid) in ('belief', 'claim'): continue
            for b in re.findall(r'<p class="blurb">(.*?)</p>', self.html[pid], re.S):
                self.assertLessEqual(len(readable(b).split()), 30, f'{self.c.key[pid]}: a caption has grown back: {readable(b)[:120]}')
                checked += 1
        self.assertGreater(checked, 100, 'hardly any caption was read on the other kinds of page')

    def test_every_phrase_a_page_points_at_is_explained_on_the_guide(self):
        import reading as G, render_site as RS
        change = htmlmod.unescape(self.part('change'))
        verdicts = {r['verdict'] for p in self.claims for r in self.c.sens.of(p)['rows']}
        self.assertTrue(verdicts)
        self.assertEqual(sorted(verdicts - set(G.VERDICTS)), [], 'a verdict the sweep prints has no meaning on the guide')
        for v, meaning in G.VERDICTS.items():
            self.assertIn(f'>{v}</td><td class="u">{meaning}</td>', change)
        swept = next(p for p in self.claims if any(r['verdict'] != 'moves it' for r in self.c.sens.of(p)['rows']))
        for head, tip in G.SWEEP_COLUMNS.items():
            self.assertRegex(pointed(self.html[swept]), r'<th\b[^>]*title="' + re.escape(htmlmod.escape(tip)) + '"[^>]*>' + re.escape(head) + '</th>')
        listed = next(p for p in self.c.beliefs if self.c.specs[p].get('int_sup'))
        for word, tip in G.INTEREST_COLUMNS.items():
            self.assertRegex(pointed(self.html[listed]), r'<span class="w"><abbr\b[^>]*title="' + re.escape(htmlmod.escape(tip)) + '"[^>]*>' + word + '</abbr>',
                             f'{self.c.key[listed]}: {word} under an interest does not say what it measures')
        self.assertIn('href="#votes"', self.part('heading'))
        for note in (RS.VOTE_HOW, RS.VOTE_NOTE): self.assertIn(note, self.part('votes'))

    def test_what_left_the_page_is_on_the_guide(self):
        """Every explanation that used to sit under a table was moved, not deleted. One phrase from each."""
        text = readable(self.guide)
        for phrase in ('Pick the yardstick before you look at the reading', 'stated like a bet', 'mirror test', 'Linkage Accuracy',
                       'a cover story cannot lead a side', 'a container for reasons rather than a reason', 'a datum, not proof',
                       'merge candidate', 'One claim, one home, every use visible', 'defined operationally', 'carry history, not weight',
                       'an empty table is not a finding', 'None of them requires agreeing with the page', 'Necessity Score',
                       'rebuilding that revision reproduces them exactly', 'does not test several inputs moving together',
                       'A finding nobody has classified starts at 0.50', 'Starts at = 0.5 + 0.5 x ESIW x (2 x ERP/100 - 1)',
                       'Expected value is the estimate times Likelihood', 'Counts always add', 'An argument settles nothing on a page nobody reads'):
            self.assertIn(phrase, text, f'the guide lost {phrase!r}')
        for anchor, href in (('reasons', 'method.html#tally'), ('change', 'method.html#sensitivity'), ('evidence', 'method.html#starts'),
                             ('costs', 'method.html#cba'), ('interests', 'method.html#dispute'), ('engine', 'method.html#constants')):
            self.assertIn(f'href="{href}"', self.part(anchor), f'the guide part {anchor!r} does not reach the exact rule')

    def test_the_about_page_links_the_guide(self):
        with open(os.path.join(self.dir, 'about.html'), encoding='utf-8') as fh: self.assertIn('href="reading.html"', fh.read())

    def test_the_guide_gives_taking_part_where_the_page_does(self):
        """The guide is in page order. The note on taking part opens the Contribute section at the foot of a page, so
        its part of the guide sits just ahead of Contribute and Related Beliefs, after the Scoring Engine. The parts
        for the other kinds of page come after the belief page's, each named for its page."""
        import reading as G
        order = [a for a, *_ in G.sections()]
        belief = order[:next((i for i, a in enumerate(order) if a.endswith('-page')), len(order))]
        self.assertEqual(belief[-3:], ['engine', 'take-part', 'related'])
        self.assertTrue(all(a.endswith('-page') for a in order[len(belief):]), 'a part of the belief page comes after the other kinds of page')
        self.assertGreaterEqual(len(order) - len(belief), 7, 'the guide lost a part for one of the other kinds of page')
        self.assertIn('href="#take-part"', self.part('related'), 'the part on Contribute does not lead to the rest of taking part')

    def test_the_guide_calls_the_two_parts_of_a_truth_score_what_the_owner_calls_them(self):
        """Logical validity is the argument-based score and verification the test-based score (the owner's words, December
        2026). Neither is defined as what the score would be on half of the page alone, and two things are not "all"."""
        numbers = readable(self.part('numbers'))
        self.assertIn('Logical validity is the argument-based score', numbers)
        self.assertIn('Verification is the test-based score', numbers)
        for stale in ('what the score would be', 'what it would be on', 'all of those together'):
            self.assertNotIn(stale, numbers, f'the guide still says {stale!r}')
        seen = 0
        for pid in self.claims:
            m = re.search(r'<dt>The two parts of the truth score</dt><dd>(.*?)</dd>', self.html[pid], re.S)
            if not m: continue
            line = readable(m.group(1)); seen += 1
            self.assertRegex(line, r'^ ?Logical validity [\d.]+ ?, the argument-based score · verification [\d.]+ ?, the test-based score',
                             f'{self.c.key[pid]}: the readout words the two parts some other way')
            self.assertNotIn('alone', line, f'{self.c.key[pid]}: the readout defines a part as the score on half the page alone')
        # a page with nothing filed on it has no two parts to give, so this is a floor and not a share of every page
        self.assertGreater(seen, 2000, 'hardly any page gave the two parts, so the wording was barely checked')


class TestAClaimPageAsksWhetherItIsTrue(unittest.TestCase):
    """The owner's direction, December 2026. A claim page is not a small belief page: it asks whether its claim is
    true, under that heading, with the questions a claim of its kind has to answer. What is listed under a claim is an
    argument, and the link under each one says what it does (it had read "argue about this belief", which named the
    wrong thing and led to a list nobody could tell from a glossary)."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html') or not os.path.isdir(cls.parent.dir): cls.parent.setUpClass()
        cls.c, cls.html, cls.dir = cls.parent.c, cls.parent.html, cls.parent.dir
        with open(os.path.join(cls.dir, 'respond.html'), encoding='utf-8') as fh: cls.respond = fh.read()

    def test_a_claim_page_heads_its_reasons_is_it_true(self):
        import render_site as RS
        seen = {'belief': 0, 'claim': 0}
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) not in seen: continue
            claim = self.c.kind(pid) == 'claim'
            self.assertIn(f'<span>{RS.REASONS_TITLE[claim]}</span>', h, f'{self.c.key[pid]} does not head its reasons {RS.REASONS_TITLE[claim]}')
            self.assertNotIn(f'<span>{RS.REASONS_TITLE[not claim]}</span>', h, f'{self.c.key[pid]} carries the other kind of page\'s heading')
            seen[self.c.kind(pid)] += 1
        for kind, n in seen.items(): self.assertGreater(n, 0, f'no {kind} page was read')

    def test_a_claim_page_lists_the_questions_its_kind_has_to_answer(self):
        """One row for each question claim_types.py asks of that kind of claim, in its order, each saying where the
        answer goes. A belief page carries no such table: its sections are the questions."""
        import render_site as RS, claim_types as CT
        kinds, left_off = set(), 0
        # one question is about the listing that makes a claim a prediction, so only a claim some page lists as one is asked it
        tests = {self.c.key[d['id']] for sp in self.c.specs.values() for side in ('pred_true', 'pred_false') for d in sp.get(side, []) if RS.is_page(d.get('id'))}
        self.assertGreater(len(tests), 100)
        about_a_listing = {q.ask for k in CT.KINDS for q in k['truth'] if q.files == 'linkage'}
        self.assertEqual(len(about_a_listing), 1)
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) not in ('belief', 'claim'): continue
            table = re.search(r'<table\b[^>]*class="plain kindq"[^>]*>(.*?)</table>', h, re.S)
            if self.c.kind(pid) == 'belief':
                self.assertIsNone(table, f'{self.c.key[pid]} is a belief and lists a claim\'s questions'); continue
            ck = CT.BY_ID[RS.claim_kind(self.c, pid)[0]]
            self.assertIsNotNone(table, f'{self.c.key[pid]} does not list what a {ck["name"].lower()} claim has to show')
            asked = [htmlmod.unescape(m) for m in re.findall(r'<td class="t">([^<]*)</td>', table.group(1))]
            here = [q.ask for q in ck['truth'] if q.ask not in about_a_listing or self.c.key[pid] in tests]
            self.assertEqual(asked, here, f'{self.c.key[pid]}: the questions are not its kind\'s')
            left_off += len(here) < len(ck['truth'])
            # a line that sends a reader to a Respond link is on a page that has one
            self.assertTrue('the Respond link beside' not in table.group(1) or 'Respond to this' in h[h.index('Where This Page Is Used'):], self.c.key[pid])
            self.assertIn(f'<a href="../types.html#{ck["id"]}">Why each is asked</a>', h, f'{self.c.key[pid]} does not link why each is asked')
            kinds.add(ck['id'])
        self.assertGreaterEqual(len(kinds), 4, 'too few kinds of claim were read for this check to mean much')
        self.assertGreater(left_off, 0, 'no claim was read that no page lists as a prediction')

    def test_a_claim_page_lists_no_part_as_missing_and_keeps_a_link_for_each(self):
        """No belief or claim page names an empty part as missing. Add to this page is on every one of them: the links for
        its empty parts, when it has any (every part's link is held by test_every_belief_and_claim_page_carries_every_form_with_the_issue_form_fields), and last the
        form that links the same claim on another site."""
        checked = 0
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) not in ('belief', 'claim'): continue
            key = self.c.key[pid]
            self.assertNotIn('Not filled in yet', h, key); self.assertNotIn('class="plain todo"', h, key)
            i = h.find('<span>Add to this page</span>')
            self.assertGreater(i, -1, f'{key} has no Add to this page')
            block = h[i:h.find('</section>', i)]
            self.assertTrue(block.endswith(f'?template=elsewhere.yml&amp;page={key}" rel="nofollow">Link the same claim on another site</a></p>'),
                            f'{key}: Add to this page does not end in the link to the same claim on another site')
            checked += '<div class="forms">' in block
        self.assertGreater(checked, 100, 'hardly any page had an empty part, so the links for them were barely checked')

    def test_every_listed_argument_has_a_respond_link_that_names_it(self):
        """Under each reason, finding, prediction and work with a page: Respond to this <what it is>, to the respond
        page with the page and the argument named. Nothing says "argue about this belief" any more."""
        from ise_tables import is_page
        nouns = {'argument': 'argument', 'evidence': 'finding', 'prediction': 'prediction', 'media': 'work'}
        seen = dict.fromkeys(nouns.values(), 0)
        for e in self.c.norm_edges:
            pid, sec = e['page_id'], e['section']
            if sec not in nouns or not is_page(e.get('claim_id')) or self.c.kind(pid) not in ('belief', 'claim'): continue
            noun, key, row = nouns[sec], self.c.key[pid], self.c.key[e['claim_id']]
            self.assertIn(f'href="../respond.html?page={key}&amp;row={row}&amp;as={noun}" rel="nofollow">Respond to this {noun}</a>',
                          self.html[pid], f'{key}: the {noun} {row} has no Respond link')
            seen[noun] += 1
        for noun, n in seen.items(): self.assertGreater(n, 0, f'no {noun} was read')
        for pid, h in self.html.items():
            self.assertNotIn('argue about this belief', h, f'{pid if isinstance(pid, str) else self.c.key[pid]} still says argue about this belief')

    def test_the_respond_page_asks_each_question_once_and_every_answer_is_a_post(self):
        import render_site as RS, vocab as V
        h = self.respond
        self.assertIn('<h1>Respond to this <span class="noun">argument</span></h1>', h)
        heads = re.findall(r'<section\b[^>]*id="q\d+"[^>]*>\s*<h2><span>(.*?)</span>', h, re.S)
        self.assertEqual(heads, [r[1] for r in RS.RESPOND], 'the respond page does not ask the questions RESPOND lists, in order')
        posts = re.findall(r'<a class="post"[^>]*href="([^"]+)"', h)
        self.assertGreater(len(posts), 40, 'the respond page offers hardly any post')
        kinds = set()
        for url in posts:
            m = re.search(r'[?&]tag=([a-z.\-]+)', htmlmod.unescape(url))
            self.assertTrue(m and m.group(1) in V.BY_ID, f'a post on the respond page names no kind the site takes: {url}')
            kinds.add(m.group(1))
        for must in ('truth.premise-true', 'truth.premise-false', 'link.relevant', 'link.irrelevant', 'imp.more', 'imp.less', 'uniq.duplicate'):
            self.assertIn(must, kinds, f'the respond page cannot post {must}')

    def test_the_uses_of_a_claim_carry_a_respond_link(self):
        """Where This Page Is Used names every page a claim is listed on; listed as a reason, a finding, a prediction
        or a work there, it is asked three more things about that listing alone, and the link that asks them sits on
        its row and calls it what that table holds."""
        import render_site as RS
        noun = {RS.AS_ITEM[sec]: n for sec, n in RS.RESPOND_NOUN.items()}
        checked = Counter()
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) != 'claim': continue
            i = h.find('<span>Where This Page Is Used</span>')
            if i < 0: continue
            block = h[i:h.find('</section>', i)]
            for row in re.findall(r'<tr>(.*?)</tr>', block, re.S):
                cells = re.findall(r'<td\b[^>]*>(.*?)</td>', row, re.S)
                if len(cells) != 5 or cells[2] not in noun: continue
                self.assertRegex(cells[4], r'respond\.html\?page=[^"&]+&amp;row=' + re.escape(self.c.key[pid]) + r'&amp;as=' + noun[cells[2]] + '"',
                                 f'{self.c.key[pid]} is used as {cells[2]} and that use carries no Respond link for one')
                self.assertIn(f'>Respond to this {noun[cells[2]]}</a>', cells[4])
                checked[cells[2]] += 1
        self.assertGreater(checked['a reason'], 100, 'hardly any claim used as a reason was read')
        self.assertGreater(checked['a finding'], 100, 'hardly any claim used as a finding was read')


class TestEveryFigureOpensWhatArguesIt(unittest.TestCase):
    """The owner, December 2026: "When you click on truth (i.e., Truth 0.51), you should see the sub-arguments that the
    argument is or isn't 1) logically valid and 2) verified", "When you click on linkage (Linkage 1.00) you should see the
    format: If this were true (...) it would necessarily strengthen the belief that: ...", and "When you click on
    'Uniqueness 1.00' it would take you to a page with all the similar ways of saying the same thing and see upstream and
    downstream"."""

    @classmethod
    def setUpClass(cls):
        cls.parent = TestTheRenderedSite
        if not hasattr(cls.parent, 'html') or not os.path.isdir(cls.parent.dir): cls.parent.setUpClass()
        cls.c, cls.html, cls.dir = cls.parent.c, cls.parent.html, cls.parent.dir

    def _read(self, name):
        with open(os.path.join(self.dir, name), encoding='utf-8') as fh: return fh.read()

    def test_each_figure_on_an_arguments_line_opens_the_page_that_argues_it(self):
        from ise_tables import is_page
        c, seen = self.c, Counter()
        files = {'Linkage': ('linkage.html', 'link'), 'Importance': ('importance.html', 'imp'), 'Uniqueness': ('uniqueness.html', 'uniq')}
        for pid, h in self.html.items():
            if isinstance(pid, str) or c.kind(pid) not in ('belief', 'claim'): continue
            sp = c.specs[pid]
            for nouns, sides in (('argument', (('agree', sp['args']['agree']), ('disagree', sp['args']['disagree']))),
                                 ('finding', (('agree', sp['evid']['for']), ('disagree', sp['evid']['against'])))):
                for side, rows in sides:
                    for d in rows:
                        if not is_page(d.get('id')): continue
                        row = c.key[d['id']]
                        at = '#true' if c.kind(d['id']) == 'claim' else '#reasons'
                        self.assertRegex(h, r'<a class="fa" href="' + re.escape(row) + r'\.html' + at + r'">[^\n]{0,400}?Truth',
                                         f'{c.key[pid]}: the Truth of {row} does not open its arguments')
                        seen['Truth'] += 1
                        for word, (file, field) in files.items():
                            if is_page(d.get(field)): want = f'<a class="fa" href="{c.key[d[field]]}.html'; seen['argued'] += 1
                            else:
                                want = (f'<a class="fa" href="../{file}?page={c.key[pid]}&amp;row={row}' + ('&amp;side=disagree' if side == 'disagree' else '')
                                        + ('&amp;as=finding' if nouns == 'finding' else ''))
                                seen[word] += 1
                            self.assertIn(want, h, f'{c.key[pid]}: the {word} of {row} opens nothing')
        for word in ('Truth', 'Linkage', 'Importance', 'Uniqueness', 'argued'): self.assertGreater(seen[word], 40, f'hardly any {word} was read: {seen}')

    def test_a_claim_page_answers_in_two_halves(self):
        """Logically valid, then verified, in one section, both there whether or not anything is filed in them. A side
        of the findings is headed only when a finding is filed on it."""
        import render_site as RS
        claims = beliefs = 0
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) not in ('belief', 'claim'): continue
            if self.c.kind(pid) == 'belief':
                self.assertNotIn(RS.VALID_ASKS, h); beliefs += 1; continue
            i = h.find('id="true"'); block = h[i:h.find('</section>', i)]
            self.assertGreater(i, 0, self.c.key[pid])
            ev = self.c.specs[pid]['evid']
            sides = []
            for on, head in (('for', 'Supporting'), ('against', 'Weakening')):
                at = f'>{head}</h4>'
                if at in block: sides.append(at)
                filled = '<tr' in block[block.find(at):].split('<div class="side ')[0].split('</table>')[0]
                self.assertTrue(filled if at in block else not ev[on], f'{self.c.key[pid]}: {head} is headed with nothing under it, or has findings and no heading')
            order = [block.find(x) for x in ('<span>Is it true?</span>', RS.VALID_ASKS, 'Reasons to agree', 'Reasons to disagree',
                                             RS.VERIFIED_ASKS, *sides, 'id="two-parts"', 'claim has to show')]
            self.assertTrue(all(x >= 0 for x in order) and order == sorted(order), f'{self.c.key[pid]}: {order}')
            self.assertNotIn('<span>Evidence Ledger</span>', h, self.c.key[pid]); claims += 1
        self.assertGreater(claims, 100); self.assertGreater(beliefs, 100)

    def test_a_linkage_page_asks_in_the_owners_words(self):
        way, seen = {'Weakens': 'weaken'}, Counter()
        for pid, h in self.html.items():
            if isinstance(pid, str) or self.c.kind(pid) != 'linkage': continue
            sp = self.c.specs[pid]
            if sp.get('typ') in ('Interest', 'Media', 'Prediction'): continue
            head = re.search(r'<h1\b[^>]*>(.*?)</h1>', h, re.S).group(1)
            word = way.get(sp.get('direction'), 'strengthen')
            self.assertRegex(re.sub(r'<(?!/?a\b)[^>]+>', '', head), r'^If this were true \(<a href="[^"]+">.+?</a>\), it would necessarily ' + word
                             + r' the (belief|case) that: <a href="[^"]+">', self.c.key[pid])
            seen[word] += 1
        self.assertGreater(seen['strengthen'], 10); self.assertGreater(seen['weaken'], 10)

    def test_the_three_shared_pages_ask_their_question_and_post_each_answer(self):
        import render_site as RS, vocab as V
        for what, file in RS.LISTING_PAGE.items():
            h = self._read(file); L = RS.LISTINGS[what]
            group = next(g for g in V.GROUPS if g[1] == L['posts'])
            posted = {m for u in re.findall(r'<a class="post"[^>]*href="([^"]+)"', h) for m in re.findall(r'[?&]tag=([a-z.\-]+)', htmlmod.unescape(u))}
            self.assertEqual(posted, {k for k in V.BY_ID if k.startswith(what + '.')} & posted, file)
            self.assertGreaterEqual(len(posted), 3, f'{file} takes hardly any answer')
            self.assertTrue(group and L['title'] in h, file)
            self.assertNotIn('innerHTML', h[h.rfind('LISTING') if 'LISTING' in h else h.find('var WHAT='):h.find('.catch(function(){})})()')], f'{file} writes markup from an address')
            self.assertIn('/^[a-z0-9-]+$/', h, f'{file} takes any key it is given')
        head = lambda f: re.sub(r'<[^>]+>', '', re.search(r'<h1\b[^>]*>(.*?)</h1>', self._read(f), re.S).group(1))
        self.assertIn('If this were true (X), it would necessarily strengthen the belief that: Y', head('linkage.html'))
        self.assertIn('Other ways of saying: X', head('uniqueness.html'))
        for name in ('Upstream (More General)', 'Downstream (More Specific)'): self.assertIn(f'<span>{name}</span>', self._read('uniqueness.html'))

    def test_a_linkage_nobody_has_questioned_can_be_given_a_helping_argument(self):
        h = self._read('linkage.html'); part = h[h.find('<section id="needs">'):]; part = part[:part.find('</section>')]
        self.assertIn('What does it need in order to bear on the belief?', part)
        posts = [htmlmod.unescape(u) for u in re.findall(r'<a class="post"[^>]*href="([^"]+)"', part)]
        self.assertEqual([re.findall(r'[?&]tag=([a-z.\-]+)', u) for u in posts], [['link.needs']])
        for other in ('importance.html', 'uniqueness.html'): self.assertNotIn('id="needs"', self._read(other))

    def test_a_beliefs_map_files_hold_the_helping_arguments_of_what_it_lists(self):
        import argdown
        from ise_tables import is_page
        seen = 0
        for pid in self.c.beliefs:
            sp = self.c.specs[pid]
            for d in sp['args']['agree'] + sp['args']['disagree']:
                for h in self.c.helping(d.get('link')) if is_page(d.get('link')) else []:
                    if not is_page(h.get('id')): continue
                    key, link = self.c.key[h['id']], self.c.key[d['link']]
                    rows = argdown.read(self._read(f'argdown/{self.c.key[pid]}.argdown'))
                    at = next(i for i, r in enumerate(rows) if r[2] == 'step' and r[3].split(' ')[0] == link)
                    under = [r for r in rows[at + 1:next((i for i in range(at + 1, len(rows)) if rows[i][0] <= rows[at][0]), len(rows))]
                             if r[0] == rows[at][0] + 1]
                    self.assertIn(('+', key), [(r[1], r[3]) for r in under], f'{link} does not hold {key}')
                    self.assertIn(self.c.standalone(h['id']), [n['text'] for n in json.loads(self._read(f'aif/{self.c.key[pid]}.json'))['nodes']])
                    seen += 1
        self.assertGreater(seen, 10)

    def test_another_way_of_saying_a_claim_is_posted_on_that_claims_page(self):
        """The page for one listing is one file for every listing, so its Add links hold a stand-in for the claim's key and
        the page's script puts the key in. The script runs where it stands, so the form it fills has to come before it."""
        h = self._read('uniqueness.html')
        self.assertEqual(len(add_links(h)), 3)
        form, script = h.find('<form id="gh"'), h.find("all('#gh input[name=page],#gd input[name=page]'")
        self.assertGreater(form, 0); self.assertGreater(script, form, 'the script runs before the form it fills is on the page')
        self.assertRegex(h[form:script], r'<input type="hidden" name="page" value="KEY">')

    def test_the_sayings_of_a_claim_are_pages_and_run_both_ways(self):
        """A claim filed as broader than another lists that one as narrower, and a claim is in one group once."""
        import render_site as RS
        filed = worded = 0; keys = set(self.c.key.values())
        for pid in self.c.specs:
            if self.c.kind(pid) not in ('belief', 'claim'): continue
            data = json.loads(self._read(f'p/{self.c.key[pid]}.json')).get('sayings', {})
            self.assertLessEqual(set(data), {g for g, _ in RS.SAYINGS})
            pages = [r['page'] for rows in data.values() for r in rows]
            self.assertEqual(len(pages), len(set(pages)), f'{self.c.key[pid]} lists one claim twice')
            self.assertNotIn(self.c.key[pid], pages)
            for rows in data.values():
                for r in rows:
                    self.assertIn(r['page'], keys)
                    self.assertIn(r['placed_by'], RS.SAID_HOW)
                    filed += r['placed_by'] != 'wording'; worded += r['placed_by'] == 'wording'
        self.assertGreater(filed, 10); self.assertGreater(worded, 1000)
        turned, n, apart = {'general': 'specific', 'specific': 'general', 'same': 'same', 'extreme': 'moderate', 'moderate': 'extreme'}, 0, 0
        for pid in list(self.c.specs):
            for group, b, how, argued in RS.filed_sayings(self.c)(pid, ()):
                if group == 'apart':
                    self.assertNotIn(b, [r[0] for rows in RS.sayings_of(self.c, pid).values() for r in rows])
                    apart += 1
                elif group:
                    self.assertIn((turned[group], pid, how, argued), RS.filed_sayings(self.c)(b, ()))
                    n += 1
        self.assertGreater(n, 10); self.assertGreater(apart, 0, 'no principle filed against a belief was read')

    def test_no_scorer_reads_the_sayings(self):
        here = os.path.dirname(os.path.abspath(__file__))
        for f in ('score_reference.py', 'tally.py', 'evidence.py', 'confidence.py', 'outcome.py', 'sensitivity.py', 'reasonrank.py', 'score_rules.py', 'integrity.py'):
            with open(os.path.join(here, f), encoding='utf-8') as fh: self.assertNotIn('sayings', fh.read(), f)


if __name__ == '__main__':
    unittest.main(verbosity=2)
