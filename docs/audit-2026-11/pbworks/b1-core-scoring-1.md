# Batch b1-core-scoring-1: core scoring rules (PBWorks export audit)

All eight pages were found in the PBWorks export on Drive (March 2026 copies). Every one of them is a page
template rather than prose: five are the belief-page template (01, 02, 05, 06, 08) and three the topic-page
template (03, 04, 07). The scoring explanations on the live wiki (the PageRank comparison, the two components
of truth, the LVS decomposition, the Evidence Impact formula) are not in the export, so per the owner's
instruction they are not audited here. What the export promises is the page layout and the few scoring rules
stated in the template text. The shared belief-template rows are audited in full under page 01 and the shared
topic-template rows under page 03; later pages repeat only what differs, plus the rows that matter most.

Built pages cited: `p/barring-members-congress-president.html` (a complete belief) and `t/us-economy.html`
(a topic), both under `SCRATCH/site/`.

Skeptic pass (28 November 2026, master at f8dd62d, build `SCRATCH/site-now/`): every row was re-checked and its line numbers re-found, since `render_site.py` has grown since 22 November. "(checked)" means the row stands; "(corrected)" means its status or substance changed.

## ReasonRank

Source: PBWorks export, Drive file 15sn-_hchIVu_mvz4TxWP011pBlpF_VZR (2026-03-20T18:48:34Z). Last edited: page stamp 2026-02-07 (Mike).

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Each reason is a belief with its own page" | Implemented (checked) | `tools/static-site/render_site.py:847-852`; `p/barring-members-congress-president.html` | Every argument row links to its own claim page under `p/`, where it is argued in turn. |
| 2 | "Scoring is recursive based on truth, linkage, and importance" | Implemented (checked) | `tools/static-site/score_reference.py:161-174` | A row scores sign x (2 x Truth - 1) x Conf x Link x Imp x Uniq, and each factor is itself a page score, so the rule recurses. It adds confidence and uniqueness to the three the page names. |
| 3 | Reasons tables with columns "Argument Score", "Linkage Score", "Impact" | Replaced by another mechanism (checked) | `tools/static-site/render_site.py:581-586`; `tools/check_templates.py:10,27` | Columns are #, Argument, Truth, Conf, Link, Imp, Uniq, Score. "Argument Score" is retired vocabulary that the template checker rejects; Truth plus Score carry its meaning. |
| 4 | "Top Scoring Reasons to Agree / Disagree" (ranked, top rows first) | Implemented (corrected) | `tools/static-site/render_site.py:399-425` (`collapse_tables`), `:567-571` (`side_order`) | Each side is sorted strongest first (`side_order`), and `collapse_tables` shows the top 5 rows with a "Top 5 of N rows shown. Show all" toggle. The earlier citation ("Not shown: N further inputs") was the sensitivity table, not the reasons. |
| 5 | "Total Pro:" and "Total Con:" rows | Implemented (checked) | `tools/static-site/render_site.py:853` | Printed as "Weight for X, weight against Y, net Z" under the reasons. |
| 6 | Evidence tables with "Evidence Score", "Linkage Score", "Type" (T1), "Contributing Amount" | Replaced by another mechanism (checked) | `tools/static-site/render_site.py:602-607,867`; `tools/static-site/evidence.py:102-144`; `tools/check_templates.py:27` | Columns are Finding, Bears on, Starts at, Truth, Confidence, Linkage, Importance, Uniqueness, Score, EVS. The T1 to T4 type is replaced by the source-type tiers that set "Starts at"; "Evidence Score" is retired (`check_templates.py:27`); Score is the contributing amount. |
| 7 | "all evidence is evaluated for its truth, quality and relevance" | Implemented (checked) | `tools/static-site/evidence.py:102-144`; `score_reference.py:161-174` | Truth is the finding's own page, quality sets its starting point (source type, replications, agreement), relevance is its Linkage page. |
| 8 | Objective Criteria as "If True, Value Supporters / If False, Value Opponents", each "Advertised / Actual" | Replaced by another mechanism (checked) | `tools/static-site/render_site.py:881,1031` | Objective Criteria lists criteria with the reading each side predicts; advertised versus actual motives moved to "Interests, Not Positions". |
| 9 | Core Values Conflict: supporters' and opponents' interests, shared and conflicting interests | Implemented (checked) | `tools/static-site/render_site.py:984-1030` | Shared values with each side's ranking and the gap, interests of each side, shared interests, and dispute types. |
| 10 | "Required to Accept / Required to Reject" | Implemented (checked) | `tools/static-site/render_site.py:921` (Logical Anatomy) | Logical Anatomy section, two sides. |
| 11 | Potential benefits and costs: improvements, who gains, positive externalities; problems, who loses, negative externalities | Partly implemented (checked) | `tools/static-site/render_site.py:955-960,1831` | Benefits and costs with who gains and who pays, likelihood and expected value. No externalities field: the add-a-cost-or-benefit form's hint now asks for "effects on people outside the deal (externalities)" (`render_site.py:1831`), but nothing records or prints one as such. `src/` has it only as prose (`src/app/cba/about/page.tsx`). |
| 12 | Best compromise; obstacles for supporters and for opponents | Implemented (checked) | `tools/static-site/render_site.py:1025,1045` | Both present, each with a form. |
| 13 | Biases for supporters and for opponents | Implemented (checked) | `tools/static-site/render_site.py:1048` | "Cognitive biases", affecting supporters and affecting opponents. |
| 14 | Media Resources, supporting and opposing, by Books, Articles, Podcasts, Movies, Songs | Partly implemented (checked) | `tools/static-site/render_site.py:1055-1069`; `tools/static-site/ise_tables.py:339` | Media types are Book, Study, Article, Report, Film, Podcast, Video. Songs exist on neither belief page; only the legacy `src/features/belief-analysis/components/MediaSection.tsx:9,16`, used by `/product-reviews`, has them. |
| 15 | General to Specific: upstream and downstream beliefs that support and oppose | Implemented (checked) | `tools/static-site/render_site.py:1079-1085` | Upstream and Downstream, each split into supports and opposes. |
| 16 | Similar Beliefs, more extreme and more moderate versions | Implemented (checked) | `tools/static-site/render_site.py:1088-1090` | Two sides, with an equivalence score per wording. |
| 17 | "Topic IDs: Dewey: [Number]" | App only (checked) | `src/app/beliefs/[slug]/page.tsx:154` | The app prints a typed Dewey number. The static site has none (searched `dewey` in `tools/static-site/` and the built site: no hits). |
| 18 | "Belief Positivity Towards Topic: [Scale -100% to +100%]" | Implemented (checked) | `tools/static-site/render_site.py:726-730` | Printed as a typed position from -100 to +100, labelled "typed, not scored"; omitted where the topic has no sides. |
| 19 | Topic shown at the top of the belief | Implemented (checked) | `tools/static-site/render_site.py:726-730` | Meta line links the belief's topic page. |

The live page is a long ReasonRank explainer (PageRank comparison table, propagation, spam filtering). None of it
is in the export, which is the empty belief template titled "ReasonRank: The PageRank for Arguments".

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Add an externalities field to costs and benefits** (row 11; work). Add an optional `externality` flag or column to cost and benefit rows in `ise_tables.py` and print it in the CBA table in `render_site.py`; no score reads it.
- [ ] **Add Song as a media type** (row 14; work). Add `Song` to the media type list in `ise_tables.py:339` and the media list in `render_site.py` (`KINDS_OF_WORK`), and to `MediaResourcesSection.tsx` in the app.
- [ ] **Print a topic classification number on the static site** (row 17; work). Add an optional `dewey` column to `content/topics.csv` and show it on the belief meta line and topic page, as the app does.

## Argument scores from sub-argument scores

Source: PBWorks export, Drive file 17QTv1NgxM6mWC4WscKosKTjfJHiuIs9U (2026-03-12T03:22:07Z). Last edited: page stamp 2026-03-07 (Mike).

The export is the belief template (all rows of page 01 apply unchanged) titled "ReasonRank: PageRank for Truth",
with one worked example in the reasons table.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Impact = Argument Score x Linkage Score: "Reduces fatal accidents by 90%", 95% x 1.0 = +0.95; "Improves traffic flow", 80% x 0.5 = +0.40 | Partly implemented (checked) | `tools/static-site/score_reference.py:161-174`; `src/core/scoring/scoring-engine.ts:493` | Static site: (2 x 0.95 - 1) x 1.0 = +0.90 and (2 x 0.80 - 1) x 0.5 = +0.30, then times Conf, Imp (unargued 0.5, `score_reference.py:34`) and Uniq. The app's shape (`rawImpact = reasonRank x linkage x importance x uniqueness`) gives +0.95 and +0.40 when Imp and Uniq are 1. |
| 2 | An argument's score comes from its sub-arguments (the page title) | Implemented (checked) | `tools/static-site/score_reference.py:161-174`; `tools/static-site/test_engines.py:43` | A reason's Truth is its own page's score, computed from that page's rows; unargued it sits at 0.50 and contributes 0 (`test_engines.py:43` pins this). |
| 3 | Linkage as a weight on the argument ("1.0 critical safety factor", "0.5 minor convenience") | Implemented (checked) | `tools/static-site/score_reference.py:34,173` | Link multiplies every row; an unargued linkage starts at DEFLINK (1), per the owner's October 2026 direction. |
| 4 | The importance of a reason ("critical safety" vs "minor convenience") weighs its impact | Implemented (checked) | `tools/static-site/score_reference.py:34,173` | Imp is a separate multiplier argued on an importance page, starting at DEFIMP 0.5 when unargued. The page folds importance into linkage; the site keeps them apart. |

The live page differs in a way that matters: it describes the recursion in prose. The export carries only the
two-row example (its reasons-to-disagree rows hold stray copies of the pro scores with no claim, a template slip, not a promise), whose arithmetic (truth x linkage) is the app's shape, not the static site's (2T - 1).

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Decide which row shape the worked example should show** (row 1; owner decision). The page's example is T x L (the app); the published site uses (2T - 1) x L, so 95% reads +0.90, not +0.95. Either re-word the example on the method page or note the two engines' shapes beside it; this is open decision 1 in CLAUDE.md.

## truth

Source: PBWorks export, Drive file 1_HysL_27QfCAzSkfLCNcH4DZxbgnEnjX (2026-03-12T02:51:22Z), exported as "Truth.html". Last edited: page stamp 2025-11-03 (Mike).

The export is the topic template filled in for "Truth Scoring: Measuring Belief Credibility". The rows below
cover the whole topic template; pages 04 and 07 refer back to them.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Truth scores measure how well beliefs are supported by logic and evidence ... how credible they are given current reasoning and data" | Implemented (checked) | `tools/static-site/score_reference.py:161-174`; `tools/static-site/evidence.py:1` | Truth is the argued share of weight around a starting point set by evidence; it is never a verdict (`method.py` says the page draws no conclusion). |
| 2 | Topic Metrics: Importance 0-100, Evidence Depth, Controversy Rating 0-100 | Partly implemented (checked) | `tools/static-site/render_site.py:2371-2375`; `src/components/debate-topic/TopicMetrics.tsx:4-6` | Static topic pages print Evidence Depth (findings listed and typed) and Controversy (share of beliefs weighed on both sides). No topic Importance on the static site (a belief-level Importance now exists, `views.py:56`, but nothing rolls it up to the topic); the app's `/debate-topics/[slug]` shows all three. |
| 3 | Spectrum 1: positions -100, -50, 0, +50, +100 with Core Belief, Top Underlying Argument, Belief Score | Implemented (checked) | `tools/static-site/render_site.py:2388-2400`; `t/us-economy.html` | Continuum 1 Direction table with the same four columns; beliefs placed by their typed positivity band. |
| 4 | "The Belief Score, calculated dynamically from linked pro and con sub-arguments" | Implemented (checked) | `tools/static-site/render_site.py:2394-2400`; `score_reference.py` | Belief Score column reads the computed score. |
| 5 | Spectrum 2 bands Weak (20%), Moderate (50%), Strong (80%), Extreme (100%) | Replaced by another mechanism (checked) | `tools/static-site/render_site.py:2231,2427`; `tools/check_templates.py:12,28` | Same percentages, renamed Modest, Moderate, Strong, Total; the checker rejects the old Weak and Extreme labels. |
| 6 | "The strongest arguments ... operate at Moderate (50%) ... engaging with the best version" | Not determined (checked) | none found | A principle for contributors; nothing ranks or flags an argument by its strength band, and the static site has no strength field on reasons. Not a checkable feature beyond the band table. |
| 7 | Spectrum 3: Civic Engagement Level, levels 1 to 4, "the three spectrums are fully independent" | Refused by design (checked) | `tools/check_templates.py:11-13,29`; `tools/static-site/render_site.py:2241-2242,2527-2530` | The four levels are shown, but as "The Engagement Landscape", a section and not a matching axis, because it "describes the believer" not the belief. |
| 8 | "For engagement beyond Level 4, see: Escalation Spectrum" | Not implemented (checked) | searched `escalation` in `tools/static-site/*.py`, `t/*.html` and `src/` | No levels past 4 and no escalation page. The word appears only in typed topic-media extras (`ise_tables.py:74`) and in prose rows; the app's `CivicEscalation.tsx` also stops at the stored levels. |
| 9 | Foundational Assumptions per position band (-100 to -50 ... +50 to +100), general to specific | Implemented (checked) | `tools/static-site/render_site.py:2478` | "Assumption Stack Behind Each Position", same bands. |
| 10 | Spectrum 4: Abstraction Ladder (General to Specific) | Implemented (checked) | `tools/static-site/render_site.py:2442` | Continuum 3 "General to Specific, with Branching Subcategories" (Rung / Branch column). |
| 11 | Core Values Conflict: values each side advertises, and "critics say the actual motivation is" | Implemented (checked) | `tools/static-site/render_site.py:2521` | Values Supporting and Values Opposing This Topic, with advertised and actual. |
| 12 | Common Ground and Compromise | Implemented (checked) | `tools/static-site/render_site.py:2550-2552` | Shared Interests, Real Value Conflicts, Proposed Compromises. |
| 13 | Evidence Ledger with a Quality score per item "based on methodology, sample size, and reproducibility" | Partly implemented (checked) | `tools/static-site/evidence.py:102-141` | Column shows each finding's Truth. Its starting point uses source type, replication count and agreement; sample size is not an input. |
| 14 | Objective criteria "sorted by their community-assigned Objective Criteria Score", with Validity, Reliability, Linkage, Importance | Partly implemented (checked) | `tools/static-site/render_site.py:2578-2590` | Columns are all there; Criteria Score is the criterion page's truth. Rows print in file order (`for d in crit`), not sorted by score, and the four labels are typed, not computed. |
| 15 | Best Media: Title, Medium, Bias/Tone, Positivity, Magnitude, Escalation, Key Insight; "sorted by positivity score and informational value" | Partly implemented (corrected) | `tools/static-site/render_site.py:2296-2305` | Columns are Title, Medium, Bias/Tone, Positivity, Claim Strength, Quality, Key Insight. Rows are now sorted by each work's impact on the topic's belief pages, descending (`render_site.py:2300`), not by positivity and informational value; Escalation is still not shown. |
| 16 | Related Topics: parents, children, siblings, opposing views | Implemented (checked) | `tools/static-site/render_site.py:2323`; `t/us-economy.html` | All four columns. |
| 17 | Contribute: "Contact me to add beliefs, strengthen arguments, link new evidence, or propose objective criteria" | Replaced by another mechanism (checked) | `tools/static-site/render_site.py:2519`; `contribute.js`; `intake.py` | A form under every table opens a prefilled GitHub issue; duplicates become votes. |

The live page is a prose explainer (two components, logical validity and verification, each 0-100%, and how
scores propagate). None of it is in the export. On that substance, the static site now prints both components on every belief page (Logical validity and Verification, `views.py:28-45`, `render_site.py:778-780`), each the truth rule on part of the rows and not a fallacy deduction (`method.py:316` says that version is not computed); the app averages the two (`src/core/scoring/all-scores.ts:311-342`).

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Add a topic Importance metric** (row 2; work). Compute it from the beliefs' importance pages (for example the largest or summed importance of the topic's beliefs) and print it in the Topic Metrics box at `render_site.py:2371`, with its rule on `lists.html`.
- [ ] **Sort topic criteria rows by score** (row 14; work). Sort `section_rows('criteria')` by criterion truth, descending, at `render_site.py:2583`, matching Rule 8. Media rows are already sorted by impact (`render_site.py:2300`); whether impact is the right key instead of positivity and informational value is a small wording change to the template.
- [ ] **Show the typed escalation level in topic media** (row 15; work). Print `escalation` from the row's extra (`ise_tables.py:74`) as a column, or drop it from the template; the data is already typed.
- [ ] **Decide what "beyond Level 4" points to** (row 8; work). Either add the escalation levels above 4 to `ENGAGEMENT` (`render_site.py:2241`) or remove the pointer from the topic template.

## Truth Scores

Source: PBWorks export, Drive file 1tYei9oaqknyr9yswD_Yrpc6nX6r912eg (2026-03-12T02:51:22Z). Last edited: page stamp 2026-01-04 (Mike).

The export is the same topic template as page 03, titled "Truth Scores: The Final Answer to 'But Is It Actually
True?'", with every cell left as a placeholder. Rows 2 to 17 of page 03 apply unchanged; only the rows that
matter most are repeated.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "The Belief Score, calculated dynamically from linked pro and con sub-arguments" | Implemented (checked) | `tools/static-site/render_site.py:2394-2400`; `score_reference.py:161-174` | As page 03 row 4. |
| 2 | Topic Metrics: Importance, Evidence Depth, Controversy Rating (linked to ReasonRank) | Partly implemented (checked) | `tools/static-site/render_site.py:2371-2375` | As page 03 row 2: no topic Importance on the static site; Controversy is a share, not a ReasonRank output. |
| 3 | Claim Magnitude bands Weak / Moderate / Strong / Extreme | Replaced by another mechanism (checked) | `tools/check_templates.py:12,28` | As page 03 row 5. |
| 4 | Objective criteria and media "sorted by" score | Partly implemented (corrected) | `tools/static-site/render_site.py:2296-2305,2578-2590` | Media rows are now sorted by impact on the topic's beliefs (not by positivity); criteria rows are still in file order. As page 03 rows 14 and 15. |

The live page is a long prose explainer of the Truth Score mechanism; none of it is in the export.

To do (only for rows that are not Implemented or Refused by design):
- [ ] Same as page 03 (topic Importance metric; sort criteria). No new items.

## Logical Validity

Source: PBWorks export, Drive file 1y-qGyvDUfaDpwGgzjPqqcm3QoluIHVzL (2026-03-12T03:26:57Z). Last edited: page stamp 2026-01-26 (Mike).

The export is the belief template (all rows of page 01 apply) titled "The Logical Validity Score". Its argument
tables carry media kinds rather than arguments.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Reasons rows "Books, Movies, Articles, Podcasts, Social Media" | Partly implemented (checked) | `tools/static-site/ise_tables.py:339` | Read as the kinds of media whose arguments are scored: Book, Film, Article, Podcast exist as media types; Social Media does not. |
| 2 | Per-medium treatment: "Extended arguments with cited evidence; nonfiction vs. fiction"; "documentaries vs. narrative films"; "op-ed vs. reporting; academic papers with methodology evaluation"; "interview dynamics"; "Viral claims; meme arguments; thread decomposition" | Partly implemented (checked) | `tools/static-site/render_site.py:1030`; `tools/static-site/vocab.py` | Each work has its own page with quality and influence argued separately; no rule distinguishes fiction from nonfiction, op-ed from reporting, or decomposes a thread. Searched `fiction`, `op-ed`, `thread` in `tools/static-site/*.py`: no scoring use. |
| 3 | A Logical Validity Score exists for a belief (page title) | Implemented (corrected) | `tools/static-site/views.py:28-45`; `tools/static-site/render_site.py:778-780`; `tools/static-site/method.py:133`; `p/barring-members-congress-president.html`; `all.html` | Since the views landed, every belief page prints "Logical validity" (the truth rule on its reasons alone, (pro + 0.5k) / (pro + con + k)) beside Verification, and `all.html` has a Logical validity column. It is not the fallacy-deduction version, which `method.py:316` says is not computed; the app also has `logicalValidityScore` (`all-scores.ts:311`). |
| 4 | "View the Algorithm Code" (topic line) | Implemented (checked) | site footer and `method.html`; `p/barring-members-congress-president.html` | Every page links the repository and the method page. |

The live page explains the LVS in prose (decomposing walls of text into atomic claims, merging duplicates). That
content is absent from the export.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Add Social Media as a media type** (row 1; work). Add it beside Song (page 01 to-do) in `ise_tables.py:339`.

## Truth - Logical Validity

Source: PBWorks export, Drive file 1zx6ezU20tJfUKtZkkfMfuMXTc9SR_LXu (2026-03-12T03:29:57Z). Last edited: page stamp 2024-12-22 (Mike).

The export is the empty belief template titled "Truth: Logical Validity", topic "[Category]". All rows of page 01
apply unchanged; it promises nothing further.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Belief page layout (argument trees, evidence, criteria, values, conflict resolution, media, general to specific, similar beliefs) | Implemented (checked) | page 01 rows 1-16 | As page 01, with the same partial gaps (externalities, songs). |
| 2 | A truth score built from logical validity (page title) | Implemented (corrected) | `tools/static-site/views.py:28-45`; `tools/static-site/render_site.py:778-780` | As page 05 row 3 (corrected): the static site now prints a logical validity score on every belief page and in `all.html`, from reasons alone, not from fallacy deductions. |

The live page (4 KB) is a short prose stub; it adds nothing the export lacks that is checkable.

To do (only for rows that are not Implemented or Refused by design):
- [ ] Covered by page 01 and page 05 items. No new items.

## Verification Truth Score

Source: PBWorks export, Drive file 1us6vLj_j1VUEPPW6fgiyvkV9TUqRwtE6 (2026-03-12T02:51:22Z). Last edited: page stamp 2026-02-23 (Mike).

The export is the topic template (rows 2 to 17 of page 03 apply) titled "Evidence Scores: When Arguments Break
Under Pressure", with linked pages filled into the Debate Landscape and Related Topics.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Evidence Ledger quality "based on methodology, sample size, and reproducibility" | Partly implemented (checked) | `tools/static-site/evidence.py:102-144` | Source type tier, replication count and share agreeing set where a finding starts; sample size is not an input. |
| 2 | Related scoring pages exist: Truth Scores, Linkage Scores, ReasonRank, Media Genre and Style Scores, Objective Criteria Scores | Partly implemented (checked) | `tools/static-site/method.py`; `src/app/algorithms/` | Static `method.html` covers truth, linkage, ReasonRank, evidence and objective criteria; no media genre and style score. The app has `/algorithms/media-truth-score`, which is a different measure. |
| 3 | Related Topics: Parents "Page Design", Children "Algorithms" | Replaced by another mechanism (checked) | `tools/static-site/method.py` | The method page and `lists.html` stand in for the Page Design and Algorithms index; topic tables hold subject topics only. |
| 4 | Topic Metrics including Importance | Partly implemented (checked) | `tools/static-site/render_site.py:2371-2375` | As page 03 row 2. |

The live page states a formula the export does not: "Evidence Impact = Quality Score x Linkage Score". The
static site instead lets quality set the finding's starting truth and scores the row as (2T - 1) x Conf x Link x
Imp x Uniq (`score_reference.py:161-169` says source quality is deliberately not a row factor). Not audited as a
promise because it is not in the export. Since the views landed, the static site does print a Verification score beside Logical validity on every belief page (`views.py:28-45`: findings, predictions and the declared source only), which is the closest thing to the page title.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Decide whether sample size enters a finding's starting point** (row 1; owner decision). It would change `evidence.py`'s prior and every published starting point, so it needs a conformance diff.
- [ ] **Name what stands in for "Media Genre and Style Scores"** (row 2; work). Either add a method-page entry saying media quality and influence pages serve that purpose, or list it as not built.

## Reason Rank vs PageRank A Direct Comparison

Source: PBWorks export, Drive file 1y8z7_QP3KyYbfGgviAmsTsIuYcUABqDP (2026-03-20T18:48:33Z). Last edited: page stamp 2026-02-07 (Mike).

The export's body is identical to the ReasonRank export (page 01): the empty belief template titled "ReasonRank:
The PageRank for Arguments". All rows of page 01 apply. The one promise specific to the title:

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | ReasonRank as "the PageRank for Arguments" (title; topic line "score of its sub-arguments > Evidence Verification Tiers") | Implemented (checked) | `tools/static-site/reasonrank.py:35-75`; `score_reference.py:161-174`; `evidence.py` | Two parts: the recursive score from sub-arguments (score_reference.py) and a PageRank-style walk weighted by Link x Imp x Uniq that ranks how much of the corpus rests on a claim (reasonrank.py), with evidence tiers setting where a finding starts. |
| 2 | Belief page layout | Implemented (checked) | page 01 rows 1-16 | As page 01, with the same gaps. |

The live page at this address is a different page altogether (the Page Design index: topic, belief, argument,
evidence tiers T1-T4, "No score is hand-entered"). That is not in the export and is not audited here.

To do (only for rows that are not Implemented or Refused by design):
- [ ] Covered by page 01. No new items.
