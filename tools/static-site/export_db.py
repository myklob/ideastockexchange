"""Export the workbook's content in database-ready form: schema.sql, <stem>_data.sql, a loaded
<stem>.sqlite, JSON and XML.

The shape is the one score_reference.normalize() produces, so the same two tables feed the SQL, the JSON, the XML
and the reference scorer. A web front end (PHP, Node, anything) that reads `page` and `edge` and runs the rules in
score_reference.py reproduces every number in the workbook.

Tables
  constant   name, value, meaning                          the five labelled constants (k, UNARG, DEFLINK, DEFIMP, DEFUNIQ)
             A page's starting point is computed from its etype/erq/erp, not stored: see evidence.py.
  page       id, kind, text, standalone, topic, parent_id, x_id, y_id, type, direction, rowkind, value, measured_by, where_found,
             etype, erq, erp, if_true, if_false, latest, bridge, bottom_line, positivity, logical_form
             kind: belief | claim | linkage | importance | interest | uniqueness | equivalence | driver | media
             text is the in-context wording, what the claim says in the table of the page it sits under; it is
             NULL for the formula-built kinds, whose question is rendered from x_id / y_id and the row-2 field.
             standalone is the same claim with its context written back in, for reading the page on its own; it
             is NULL when the in-context wording already stands alone, which is the common case.
  edge       id, page_id, section, side, position, claim_id, text, link_id, imp_id, uniq_id, drives_id, equiv_id,
             who_id, bearing_id, pattern, category, magnitude, deadline, attrs (JSON)
             One row per row of every table on a page. claim_id is the row's own page (its Truth); text is used only
             when the row has no page yet. The *_id columns are the multipliers: each is a page whose truth score is
             read, or NULL for the labelled constant. section values: argument, evidence, prediction, cba, short_term,
             long_term, component, assumption, interest, shared_interest, compromise, motive, obstacle, alternative, bias,
             media, law, upstream, downstream, similar, person, value, definition, used, dispute, category, impact,
             interest_listing, related.
  vote       key, on_page, login, vote, issue, date         what people said, from content/votes.csv; read by nothing that scores
  proposal   key, login, date, issue                        who proposed a belief, from content/proposals.csv; read by nothing that scores
  Scores are never stored: they are computed from these tables (score_reference.Model), so nothing typed is a score.
"""
import json, sys, os, sqlite3, re
from xml.sax.saxutils import escape
from score_reference import normalize, CONSTS as DEFAULT_CONSTS
import evidence as EV

def _write(path, text):
    with open(path, 'w', encoding='utf-8') as fh: fh.write(text)

PAGE_COLS = ['id', 'kind', 'text', 'standalone', 'topic', 'parent_id', 'x_id', 'y_id', 'type', 'direction', 'rowkind', 'value', 'measured_by', 'where_found',
             'etype', 'erq', 'erp', 'if_true', 'if_false', 'latest', 'bridge', 'bottom_line', 'hook', 'question', 'ask', 'positivity', 'logical_form']
EDGE_COLS = ['id', 'page_id', 'section', 'side', 'position', 'claim_id', 'text', 'link_id', 'imp_id', 'uniq_id', 'drives_id', 'equiv_id',
             'who_id', 'bearing_id', 'pattern', 'category', 'magnitude', 'mag_low', 'mag_high', 'deadline', 'attrs']

SCHEMA = '''-- Idea Stock Exchange belief pages: schema (PostgreSQL; MySQL 8 needs JSON instead of JSONB and no "IF NOT EXISTS" on indexes).
-- Nothing typed is a score. Scores are computed from page + edge by the rules in score_reference.py.

CREATE TABLE IF NOT EXISTS constant (
  name     VARCHAR(16) PRIMARY KEY,   -- K, UNARG, DEFLINK, DEFIMP, DEFUNIQ
  value    NUMERIC(6,3) NOT NULL,
  meaning  TEXT NOT NULL
);

-- The evidence tiers, as data rather than as a constant buried in code, so a front end in any language reads
-- the same weights the scorer uses. wiki_rank is the row's place in the wiki's own table; NULL marks the one
-- category added beyond it (see evidence.py).
CREATE TABLE IF NOT EXISTS evidence_tier (
  etype      VARCHAR(16) PRIMARY KEY,
  weight     NUMERIC(4,2) NOT NULL,
  wiki_rank  INTEGER,
  meaning    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS page (
  id           INTEGER PRIMARY KEY,   -- the workbook tab number; hidden on the web page, it is the link
  kind         VARCHAR(12) NOT NULL CHECK (kind IN ('belief','claim','linkage','importance','interest','uniqueness','equivalence','driver','media')),
  text         TEXT,                  -- the claim as it reads under its parent; NULL for formula-built kinds
  standalone   TEXT,                  -- the same claim with its context written back in; NULL when text stands alone
  topic        VARCHAR(80),
  parent_id    INTEGER REFERENCES page(id),   -- "Used on": the page this one is a row of (first use; the edge table has every use)
  x_id         INTEGER REFERENCES page(id),   -- linkage / importance / uniqueness / equivalence / driver: the row (X)
  y_id         INTEGER REFERENCES page(id),   -- the conclusion, belief, interest or other reason (Y or Z)
  type         VARCHAR(12),           -- linkage: Argument | Evidence | Prediction | Interest | Media;  media: Book | Study | Article | Report | Film | Song | Poem | Scripture | Image | Website | Podcast | Video | Other
  direction    VARCHAR(12),           -- linkage: Supports | Weakens;  driver: Support | Opposition
  rowkind      VARCHAR(40),           -- importance: reason to agree | reason to disagree | supporting finding | weakening finding | prediction if the belief is true | prediction if the belief is false | work
  value        VARCHAR(40),           -- interest: the value it appeals to (Opportunity, Security, ...)
  measured_by  TEXT,                  -- interest: what a reading of this interest looks like
  where_found  TEXT,                  -- media: citation or link
  etype        VARCHAR(16),           -- what this claim rests on, if it is an observed finding: see evidence.py's table.
                                      -- NULL means nothing observed, and the claim starts at 0.5 and contributes nothing until argued.
  erq          INTEGER,               -- independent replications of the finding. NULL counts as one, the finding itself.
  erp          NUMERIC(5,2),          -- percent of those replications that agreed. NULL counts as 100.
  if_true      TEXT,                  -- interest: what the measure should show if the belief is true
  if_false     TEXT,                  -- interest: ... if the belief is false
  latest       TEXT,                  -- interest: latest reading, with source
  bridge       TEXT,                  -- the one-sentence check-table answer (how X bears on Y, who is affected, ...)
  bottom_line  TEXT,                  -- the only typed line in a scorecard
  hook         TEXT,                  -- belief: the invitation block's opening line
  question     TEXT,                  -- belief: the one question the page dissects
  ask          TEXT,                  -- belief: a typed slot for a newcomer; left out of the box when blank
  positivity   INTEGER,               -- belief: -100..+100 on the topic page's valence axis
  logical_form TEXT                   -- belief: the anatomy's logical form
);

-- The question of a formula-built page is rendered, never stored:
--   linkage   (Argument/Evidence): If this were true ({x.text}), it would necessarily {strengthen|weaken} the belief that: {y.text}
--   linkage   (Prediction):        If this came true ({x.text}), ...
--   linkage   (Interest):          If this were true ({x.text}), it would matter to the interest: {y.text}
--   linkage   (Media):             If this work were right ({x.text}), it would necessarily {strengthen|weaken} the belief that: {y.text}
--   importance:                    This {rowkind}: "{x.text}"  addresses the most important interest at stake in the belief: "{y.text}"
--   uniqueness:                    The reason: "{x.text}"  makes a different point from: "{y.text}"
--   equivalence:                   The belief: "{x.text}"  makes the same claim as: "{y.text}"
--   driver:                        The interest: "{x.text}"  is what actually drives {support for|opposition to} the belief that: "{y.text}"

CREATE TABLE IF NOT EXISTS edge (
  id          INTEGER PRIMARY KEY,
  page_id     INTEGER NOT NULL REFERENCES page(id),   -- the page this row sits on
  section     VARCHAR(20) NOT NULL,                   -- which table on the page (see export_db.py docstring)
  side        VARCHAR(10),                            -- agree | disagree for two-sided tables; extreme | moderate; x | y; NULL for single lists
  position    INTEGER NOT NULL,                       -- entry order; display order is by computed score, never by position
  claim_id    INTEGER REFERENCES page(id),            -- the row's own page: its Truth (UNARG when NULL)
  text        TEXT,                                   -- typed text, only while the row has no page
  link_id     INTEGER REFERENCES page(id),            -- linkage page (DEFLINK when NULL)
  imp_id      INTEGER REFERENCES page(id),            -- importance page (DEFIMP when NULL)
  uniq_id     INTEGER REFERENCES page(id),            -- uniqueness page (DEFUNIQ when NULL)
  drives_id   INTEGER REFERENCES page(id),            -- interest rows: driver page (UNARG when NULL)
  equiv_id    INTEGER REFERENCES page(id),            -- similar rows: equivalence page
  who_id      INTEGER REFERENCES page(id),            -- cba rows: the interest that gains or pays
  bearing_id  INTEGER REFERENCES page(id),            -- interest_listing rows: bearing page (DEFLINK when NULL)
  pattern     VARCHAR(60),                            -- specialized pages: the shape of the reason (Mechanism, Missing step, ...)
  category    VARCHAR(120),                           -- cba rows: the units
  magnitude   NUMERIC(14,4),                          -- cba rows: typed central estimate in those units (the one typed number; likelihood is claim_id's truth)
  mag_low     NUMERIC(14,4),                          -- cba rows: low end of that estimate. NULL means no range was stated, which is a deficiency, not a zero.
  mag_high    NUMERIC(14,4),                          -- cba rows: high end of that estimate
  deadline    TEXT,                                   -- prediction rows: deadline and method
  attrs       JSONB,                                  -- section-specific extras: component type/stated/lb/assumes, motive actual, compromise premise/difficult, value ranks, definition term, media type, dispute what/move, used side
  UNIQUE (page_id, section, side, position)
);
-- The topics table scores nothing: it is where a belief is filed. A topic's cells (the direction bands, the
-- strength bands, the rungs, the assumption stack, the values, the engagement levels, the common ground, the
-- criteria, the media, the related topics) are rows in topic_row, keyed by the topic's text key.
CREATE TABLE IF NOT EXISTS topic (
  key          VARCHAR(64) PRIMARY KEY,
  name         TEXT NOT NULL,
  parent       VARCHAR(64) REFERENCES topic(key),
  definition   TEXT,
  scope        TEXT,
  axis         TEXT
);

CREATE TABLE IF NOT EXISTS topic_row (
  id           INTEGER PRIMARY KEY,
  topic        VARCHAR(64) NOT NULL REFERENCES topic(key),
  section      VARCHAR(24) NOT NULL,   -- direction, strength, rung, stack, topic_values, engagement, common, criteria, topic_media, related
  category     TEXT,                   -- the band, rung or level the cell sits in
  side         VARCHAR(8),             -- agree (for the topic) or disagree (against it), where a cell has a side
  claim_id     INTEGER REFERENCES page(id),   -- the page, when the cell is one
  text         TEXT,                   -- the cell, when it is only words
  source       TEXT,
  attrs        TEXT                    -- JSON: the named extras (branch, argument, advertised, critics, validity, ...)
);

-- A group of people with a stake scores nothing either: it is who an interest belongs to. A group's cells (the interests it
-- is tied to, its record, the stories and conclusions it accepts, its divisions) are rows in stake_group_row, keyed
-- by the group's text key. What carries a number is what a row points at: claim_id is the interest (its page)
-- and drives_id the claim page that argues the interest moves this group more than it moves other people.
CREATE TABLE IF NOT EXISTS stake_group (
  key          VARCHAR(64) PRIMARY KEY,
  name         TEXT NOT NULL,
  also         TEXT,                   -- other names people use
  definition   TEXT,
  compare      TEXT,                   -- who the group is compared with
  size         TEXT,
  size_source  TEXT,
  size_url     TEXT,
  organised    TEXT,
  speaks_for   TEXT,
  record       TEXT,                   -- how well the available record speaks for the whole group
  heading      TEXT
);

CREATE TABLE IF NOT EXISTS stake_group_row (
  id           INTEGER PRIMARY KEY,
  group_key    VARCHAR(64) NOT NULL REFERENCES stake_group(key),
  section      VARCHAR(24) NOT NULL,   -- group_need, group_story, group_premise, group_conclusion, group_record, group_split, group_gap
  side         VARCHAR(8),             -- current or likely (an interest); accepts or rejects (a conclusion)
  category     TEXT,                   -- an interest: the conflict it is most at stake in
  claim_id     INTEGER REFERENCES page(id),   -- the interest, or the belief a conclusion is about
  drives_id    INTEGER REFERENCES page(id),   -- an interest: the page that argues the tie to this group
  text         TEXT,
  source       TEXT,
  attrs        TEXT                    -- JSON: the named extras (rung, prevalence, finding, fits, cuts, url, checked, ...)
);

-- What people said, kept apart from what the analysis says. One row per (page key, on_page, GitHub login), the
-- latest vote by that login on that question; the issue is where it was cast. Nothing reads this into a score.
CREATE TABLE IF NOT EXISTS vote (
  key          VARCHAR(64) NOT NULL,   -- the page key (page.id is the tab number; the key is the address)
  on_page      VARCHAR(64) NOT NULL DEFAULT '',  -- empty: a vote on whether the claim is true; a page key: on whether
                                                 -- the claim bears on that page, a vote on the argument as an argument
  login        VARCHAR(64) NOT NULL,
  vote         VARCHAR(8) NOT NULL,    -- agree or disagree; for a vote with on_page, agree means it bears there
  issue        INTEGER,
  date         DATE,
  PRIMARY KEY (key, on_page, login)
);

-- Who proposed a belief, and when. A new belief is the one page a submission adds that no edge points at, so no
-- edge's attrs can say who added it, and page has no author column on purpose. A belief with no row here was
-- entered by the maintainer. Nothing reads this into a score.
CREATE TABLE IF NOT EXISTS proposal (
  key          VARCHAR(64) PRIMARY KEY,   -- the belief's page key
  login        VARCHAR(64) NOT NULL,      -- the GitHub login that proposed it; anonymous when the issue named none
  date         DATE,
  issue        INTEGER                    -- the issue it was proposed in
);

CREATE INDEX IF NOT EXISTS edge_claim ON edge(claim_id);
CREATE INDEX IF NOT EXISTS edge_page_section ON edge(page_id, section);

-- Where a page is used: every edge whose claim_id is the page. (The workbook's "Where This Belief Is Used" table.)
-- A page is used wherever any column reads it, not only as a row's claim: a linkage page is read as a
-- multiplier and never appears in claim_id, so a view that looked only there would call it an orphan.
CREATE VIEW page_uses AS
      SELECT claim_id   AS page_id, page_id AS used_on, section, side, 'claim'      AS role FROM edge WHERE claim_id   IS NOT NULL
  UNION ALL SELECT link_id,    page_id, section, side, 'linkage'    FROM edge WHERE link_id    IS NOT NULL
  UNION ALL SELECT imp_id,     page_id, section, side, 'importance' FROM edge WHERE imp_id     IS NOT NULL
  UNION ALL SELECT uniq_id,    page_id, section, side, 'uniqueness' FROM edge WHERE uniq_id    IS NOT NULL
  UNION ALL SELECT drives_id,  page_id, section, side, 'driver'     FROM edge WHERE drives_id  IS NOT NULL
  UNION ALL SELECT equiv_id,   page_id, section, side, 'equivalence' FROM edge WHERE equiv_id  IS NOT NULL
  UNION ALL SELECT who_id,     page_id, section, side, 'who pays'   FROM edge WHERE who_id     IS NOT NULL
  UNION ALL SELECT bearing_id, page_id, section, side, 'bearing'    FROM edge WHERE bearing_id IS NOT NULL;

-- ---------------------------------------------------------------------------------------------------------
-- What SQL is good at here. The recursive part of the score belongs in code: truth is a non-linear function of
-- the children (a ratio, then a minimum), which a recursive CTE cannot aggregate its way to. Everything below
-- needs no recursion, and these are the questions an analyst actually opens the database to ask.

-- Where each page's truth starts, before any of its own rows count. This one IS the rule, in SQL, and it is
-- here to show the rule is small enough to reimplement anywhere: p0 = 0.5 + 0.5 x ESIW x (2 x ERP/100 - 1),
-- w = k x 2 x ERQ / (ERQ + 1).
--
-- The three coercions are part of the rule and not tidying. A replication count below one is one, because the
-- weight formula reads it as "how many independent looks at this", and no page has had fewer than one. A
-- replication percentage is a percentage, so it is held inside 0 and 100: without that clamp a typo of 150
-- put a page's truth starting point at 1.40, which is not a probability. And an evidence type is matched on
-- its normalised name, so "Meta Analysis" and "meta_analysis" are the same tier rather than a tier and
-- nothing. The Python scorer does all three, and this view claims to be the same rule; a port that agrees on
-- every row of one corpus and disagrees on typed input is a port that has not been checked.
--
-- A linkage or uniqueness page that names no tier and has one look starts at DEFLINK or DEFUNIQ, what a row
-- with no such page reads, so opening the page to argue a row's relevance moves nothing until someone argues.
CREATE VIEW page_start AS
  SELECT q.id, q.kind, q.etype, q.esiw, q.erq, q.erp,
         CASE WHEN q.esiw = 0 AND q.erq <= 1 AND q.kind = 'linkage'
                THEN (SELECT value FROM constant WHERE name = 'DEFLINK')
              WHEN q.esiw = 0 AND q.erq <= 1 AND q.kind = 'uniqueness'
                THEN (SELECT value FROM constant WHERE name = 'DEFUNIQ')
              ELSE 0.5 + 0.5 * q.esiw * (2.0 * q.erp / 100.0 - 1) END   AS p0,
         (SELECT value FROM constant WHERE name = 'K')
           * 2.0 * q.erq / (q.erq + 1)                                   AS weight
  FROM (SELECT p.id, p.kind, p.etype,
               COALESCE(t.weight, 0)                                     AS esiw,
               CASE WHEN COALESCE(p.erq, 1) < 1 THEN 1.0
                    ELSE COALESCE(p.erq, 1) END                          AS erq,
               CASE WHEN COALESCE(p.erp, 100) > 100 THEN 100.0
                    WHEN COALESCE(p.erp, 100) < 0   THEN 0.0
                    ELSE COALESCE(p.erp, 100) END                        AS erp
        FROM page p
        LEFT JOIN evidence_tier t
          ON t.etype = LOWER(REPLACE(REPLACE(TRIM(p.etype), ' ', '_'), '-', '_'))) q;

-- How much of the template each page has actually had filled in, and how much of it still rests on a presumed
-- multiplier rather than an argued one.
CREATE VIEW page_coverage AS
  SELECT p.id, p.kind, p.text,
         SUM(CASE WHEN e.section = 'argument'   AND e.side = 'agree'    THEN 1 ELSE 0 END) AS reasons_for,
         SUM(CASE WHEN e.section = 'argument'   AND e.side = 'disagree' THEN 1 ELSE 0 END) AS reasons_against,
         SUM(CASE WHEN e.section = 'evidence'                           THEN 1 ELSE 0 END) AS findings,
         SUM(CASE WHEN e.section = 'prediction'                         THEN 1 ELSE 0 END) AS predictions,
         SUM(CASE WHEN e.section IN ('argument','evidence','prediction') AND e.link_id IS NULL THEN 1 ELSE 0 END) AS rows_without_linkage,
         SUM(CASE WHEN e.section IN ('argument','evidence','prediction') AND e.imp_id  IS NULL THEN 1 ELSE 0 END) AS rows_without_importance,
         SUM(CASE WHEN e.section IN ('argument','evidence','prediction') AND e.uniq_id IS NULL THEN 1 ELSE 0 END) AS rows_without_uniqueness
  FROM page p LEFT JOIN edge e ON e.page_id = p.id
  GROUP BY p.id, p.kind, p.text;

-- Argued on one side only: the template's own definition of an incomplete page.
CREATE VIEW page_one_sided AS
  SELECT * FROM page_coverage
  WHERE kind IN ('belief','claim','linkage','interest','uniqueness','equivalence','driver','media')
    AND (reasons_for = 0) <> (reasons_against = 0);

-- Claims that can never move anything: nothing argued beneath them and nothing cited for them, so their truth
-- is 0.50 and every row that reads them contributes exactly zero. This is the work queue in its rawest form.
CREATE VIEW page_inert AS
  SELECT p.id, p.text
  FROM page p
  WHERE p.etype IS NULL
    AND NOT EXISTS (SELECT 1 FROM edge e WHERE e.page_id = p.id
                    AND e.section IN ('argument','evidence','prediction','interest_listing'));

-- Every cited finding in the corpus with what it rests on, ranked by how far its source moves it off the flip.
CREATE VIEW evidence_ledger AS
  SELECT p.id, p.text, s.etype, t.meaning, t.wiki_rank, s.erq, s.erp, s.p0,
         (SELECT COUNT(*) FROM edge e WHERE e.claim_id = p.id AND e.section = 'evidence') AS cited_on
  FROM page p JOIN page_start s ON s.id = p.id
              LEFT JOIN evidence_tier t
                ON t.etype = LOWER(REPLACE(REPLACE(TRIM(p.etype), ' ', '_'), '-', '_'))
  WHERE p.etype IS NOT NULL;

-- Pages nothing reads: written and then orphaned.
CREATE VIEW page_orphan AS
  SELECT p.id, p.kind, p.text FROM page p
  WHERE p.kind <> 'belief' AND NOT EXISTS (SELECT 1 FROM page_uses u WHERE u.page_id = p.id);
'''

def sqlval(v):
    if v is None: return 'NULL'
    if isinstance(v, bool): return '1' if v else '0'
    if isinstance(v, (int, float)): return str(v)
    if isinstance(v, (dict, list)): return "'" + json.dumps(v, ensure_ascii=False).replace("'", "''") + "'"
    return "'" + str(v).replace("'", "''") + "'"

# Postgres is the schema of record; SQLite needs three substitutions and nothing else. Keeping one schema and
# naming the differences here beats keeping two that drift.
SQLITE_SUBS = [(r'\bJSONB\b', 'TEXT'), (r'NUMERIC\(\d+,\s*\d+\)', 'REAL'), (r'\bCREATE OR REPLACE VIEW\b', 'CREATE VIEW')]


def sqlite_schema(schema=None):
    out = schema or SCHEMA
    for pat, rep in SQLITE_SUBS: out = re.sub(pat, rep, out)
    return out


def build_sqlite(path, data_sql, schema=None):
    """A loaded database beside the .sql files, so the two tables can be queried without setting anything up:
    sqlite3 ise.sqlite 'select * from page_inert'."""
    if os.path.exists(path): os.remove(path)
    con = sqlite3.connect(path)
    try:
        con.executescript(sqlite_schema(schema))
        con.executescript(data_sql)
        con.commit()
        n = con.execute('SELECT (SELECT COUNT(*) FROM page), (SELECT COUNT(*) FROM edge)').fetchone()
    finally:
        con.close()
    return n


TOPIC_COLS = ['key', 'name', 'parent', 'definition', 'scope', 'axis']
TOPIC_ROW_COLS = ['id', 'topic', 'section', 'category', 'side', 'claim_id', 'text', 'source', 'attrs']
GROUP_COLS = ['key', 'name', 'also', 'definition', 'compare', 'size', 'size_source', 'size_url', 'organised', 'speaks_for', 'record', 'heading']
GROUP_ROW_COLS = ['id', 'group_key', 'section', 'side', 'category', 'claim_id', 'drives_id', 'text', 'source', 'attrs']
VOTE_COLS = ['key', 'on_page', 'login', 'vote', 'issue', 'date']
PROPOSAL_COLS = ['key', 'login', 'date', 'issue']

def topic_tables(topics, topic_rows, tabs):
    """The topics table and a topic's rows in the export's shape: a claim key becomes the page id it names,
    and the extra column becomes the attrs object, as edge rows already do."""
    from ise_tables import parse_extra
    ts = [{c: ((topics[k].get(c) or None) if c != 'key' else k) for c in TOPIC_COLS} for k in sorted(topics or {})]
    rows, i = [], 0
    for k in sorted(topic_rows or {}):
        for e in topic_rows[k]:
            i += 1
            claim = e.get('claim'); cid = (tabs or {}).get(claim) if claim else None
            rows.append({'id': i, 'topic': k, 'section': e.get('section'), 'category': (str(e['category']) if e.get('category') not in (None, '') else None),
                         'side': e.get('side') or None, 'claim_id': cid, 'text': (e.get('text') or None) if not cid else None,
                         'source': e.get('source') or None, 'attrs': parse_extra(e.get('extra')) if e.get('extra') else None})
    return ts, rows

def group_tables(groups, group_rows, tabs):
    """The groups table and a group's rows in the export's shape, as topic_tables does for topics."""
    from ise_tables import parse_extra
    gs = [{c: ((groups[k].get(c) or None) if c != 'key' else k) for c in GROUP_COLS} for k in sorted(groups or {})]
    rows, i = [], 0
    for k in sorted(group_rows or {}):
        for e in group_rows[k]:
            i += 1
            cid, did = ((tabs or {}).get(e.get(c)) if e.get(c) else None for c in ('claim', 'drives'))
            rows.append({'id': i, 'group_key': k, 'section': e.get('section'), 'side': e.get('side') or None,
                         'category': (str(e['category']) if e.get('category') not in (None, '') else None),
                         'claim_id': cid, 'drives_id': did, 'text': e.get('text') or None, 'source': e.get('source') or None,
                         'attrs': parse_extra(e.get('extra')) if e.get('extra') else None})
    return gs, rows

def export(specs, consts, outdir, stem='ise_zoning', const_meanings=None, beliefs=None, topics=None, topic_rows=None, tabs=None, votes=None, proposals=None, groups=None, group_rows=None):
    pages, edges = normalize(specs, beliefs)
    ts, trows = topic_tables(topics, topic_rows, tabs)
    gs, grows = group_tables(groups, group_rows, tabs)
    vs = [{'key': v['key'], 'on_page': v.get('on') or '', 'login': v['login'], 'vote': v['vote'],
           'issue': (int(v['issue']) if str(v.get('issue') or '').isdigit() else None), 'date': v.get('date') or None} for v in (votes or [])]
    ps = [{'key': r['key'], 'login': r['login'], 'date': r.get('date') or None,
           'issue': (int(r['issue']) if str(r.get('issue') or '').isdigit() else None)} for r in sorted(proposals or [], key=lambda r: r['key'])]
    constants = [{'name': k, 'value': v, 'meaning': (const_meanings or {}).get(k, '')} for k, v in consts.items()]
    os.makedirs(outdir, exist_ok=True)
    data = {'constants': constants, 'pages': pages, 'edges': edges, 'topics': ts, 'topic_rows': trows, 'stake_groups': gs, 'stake_group_rows': grows, 'votes': vs, 'proposals': ps}
    _write(os.path.join(outdir, stem + '.json'), json.dumps(data, indent=1, ensure_ascii=False))
    # XML
    def el(tag, d, cols):
        attrs = ''.join(f' {c}="{escape(str(d[c]), {chr(34): "&quot;"})}"' for c in cols if c in d and not isinstance(d[c], (dict, list)) and d[c] is not None)
        inner = ''.join(f'<{k}>{escape(json.dumps(v, ensure_ascii=False))}</{k}>' for k, v in d.items() if isinstance(v, (dict, list)))
        return f'  <{tag}{attrs}>{inner}</{tag}>' if inner else f'  <{tag}{attrs}/>'
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<ise>', ' <constants>'] + [el('constant', c, ['name', 'value', 'meaning']) for c in constants] + [' </constants>', ' <pages>'] \
        + [el('page', p, PAGE_COLS) for p in pages] + [' </pages>', ' <edges>'] + [el('edge', e, EDGE_COLS) for e in edges] + [' </edges>', ' <topics>'] \
        + [el('topic', t, TOPIC_COLS) for t in ts] + [' </topics>', ' <topic_rows>'] + [el('topic_row', r, TOPIC_ROW_COLS) for r in trows] + [' </topic_rows>', ' <stake_groups>'] \
        + [el('stake_group', g, GROUP_COLS) for g in gs] + [' </stake_groups>', ' <stake_group_rows>'] + [el('stake_group_row', r, GROUP_ROW_COLS) for r in grows] + [' </stake_group_rows>', ' <votes>'] \
        + [el('vote', v, VOTE_COLS) for v in vs] + [' </votes>', ' <proposals>'] + [el('proposal', r, PROPOSAL_COLS) for r in ps] + [' </proposals>', '</ise>']
    _write(os.path.join(outdir, stem + '.xml'), '\n'.join(xml))
    # SQL
    _write(os.path.join(outdir, 'schema.sql'), SCHEMA)
    lines = ['-- Idea Stock Exchange belief pages as data. Load schema.sql first. Scores are computed, not stored.', 'BEGIN;']
    for c in constants: lines.append(f"INSERT INTO constant (name, value, meaning) VALUES ({sqlval(c['name'])}, {sqlval(c['value'])}, {sqlval(c['meaning'])});")
    for key, (w, rank, meaning) in sorted(EV.ESIW.items(), key=lambda kv: (-kv[1][0], kv[0])):
        lines.append(f"INSERT INTO evidence_tier (etype, weight, wiki_rank, meaning) VALUES ({sqlval(key)}, {sqlval(w)}, {sqlval(rank)}, {sqlval(meaning)});")
    for p in pages:
        cols = [c for c in PAGE_COLS if p.get(c) is not None]
        lines.append(f"INSERT INTO page ({', '.join(cols)}) VALUES ({', '.join(sqlval(p[c]) for c in cols)});")
    for e in edges:
        cols = [c for c in EDGE_COLS if e.get(c) is not None]
        lines.append(f"INSERT INTO edge ({', '.join(cols)}) VALUES ({', '.join(sqlval(e[c]) for c in cols)});")
    for t in ts:
        cols = [c for c in TOPIC_COLS if t.get(c) is not None]
        lines.append(f"INSERT INTO topic ({', '.join(cols)}) VALUES ({', '.join(sqlval(t[c]) for c in cols)});")
    for r in trows:
        cols = [c for c in TOPIC_ROW_COLS if r.get(c) is not None]
        lines.append(f"INSERT INTO topic_row ({', '.join(cols)}) VALUES ({', '.join(sqlval(json.dumps(r[c], ensure_ascii=False) if c == 'attrs' else r[c]) for c in cols)});")
    for g in gs:
        cols = [c for c in GROUP_COLS if g.get(c) is not None]
        lines.append(f"INSERT INTO stake_group ({', '.join(cols)}) VALUES ({', '.join(sqlval(g[c]) for c in cols)});")
    for r in grows:
        cols = [c for c in GROUP_ROW_COLS if r.get(c) is not None]
        lines.append(f"INSERT INTO stake_group_row ({', '.join(cols)}) VALUES ({', '.join(sqlval(json.dumps(r[c], ensure_ascii=False) if c == 'attrs' else r[c]) for c in cols)});")
    for v in vs:
        cols = [c for c in VOTE_COLS if v.get(c) is not None]
        lines.append(f"INSERT INTO vote ({', '.join(cols)}) VALUES ({', '.join(sqlval(v[c]) for c in cols)});")
    for r in ps:
        cols = [c for c in PROPOSAL_COLS if r.get(c) is not None]
        lines.append(f"INSERT INTO proposal ({', '.join(cols)}) VALUES ({', '.join(sqlval(r[c]) for c in cols)});")
    lines.append('COMMIT;')
    data_sql = '\n'.join(lines) + '\n'
    _write(os.path.join(outdir, stem + '_data.sql'), data_sql)
    build_sqlite(os.path.join(outdir, stem + '.sqlite'), data_sql)
    return pages, edges

if __name__ == '__main__':
    # python3 export_db.py [entry.xlsx] [outdir] [stem]   (without an .xlsx it falls back to example_gov.py, the Python corpus)
    HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
    from build_pages import CONSTS
    xlsx = next((a for a in sys.argv[1:] if a.endswith('.xlsx')), None); rest = [a for a in sys.argv[1:] if a != xlsx]
    if xlsx:
        from ise_tables import read_source, tables_to_specs
        specs, beliefs = tables_to_specs(*read_source(xlsx))
    else:
        import example_gov as ez
        specs, beliefs = ez.PAGES, getattr(ez, 'BELIEFS', None)
    pages, edges = export(specs, {k: v for k, _, v, _ in CONSTS}, rest[0] if rest else os.path.join(HERE, 'db'), stem=(rest[1] if len(rest) > 1 else 'ise_gov_ethics'), const_meanings={k: m for k, _, _, m in CONSTS}, beliefs=beliefs)
    print('pages', len(pages), 'edges', len(edges))
