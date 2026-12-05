# Batch b2-linkage-importance-evidence: linkage, importance, evidence, objective criteria (PBWorks export audit)

Source of truth is the owner's PBWorks export on Drive (March 2026 copies). Several pages in this batch are not
prose in the export: "Linkage Scores" and "Linkage Score Code" are copies of the belief-page template with a
few example rows, and "Strength of Linkages" is a copy of the topic-page template. The shared belief-template
rows are audited in full in `out/b1-core-scoring-1.md` (page "ReasonRank"); here they are repeated only where
they bear on this batch's theme (linkage, importance, evidence, objective criteria), plus whatever differs.

Built pages cited are under `SCRATCH/site/`: `p/barring-members-congress-president.html` (a complete belief) and
`p/argu-members-regularly-trade-barring-members.html` (one of its linkage pages).

Corpus counts used below, from `tools/static-site/content/` today: 245 beliefs, 34 linkage pages, 50
importance pages, 2 uniqueness pages, 670 pages with an evidence type (`etype`). Of 3,252 argument and evidence
rows, 23 have a linkage page and 41 an importance page; every other row reads DEFLINK = 1 and DEFIMP = 0.5.

Skeptic pass (28 November 2026, master at f8dd62d, build `SCRATCH/site-now/`): every row re-checked, line numbers re-found, corpus counts re-counted (unchanged). "(checked)" means the row stands; "(corrected)" means its status or substance changed.

## Linkage Scores

Source: PBWorks export, Drive file 1D6QPy6JKDPrqiQ3Ty8TzTHyiTBo3rXxi (2026-03-12T03:26:51Z). Last edited: page stamp 2026-02-22 (Mike).

The export is the belief template titled "Belief: How It Works: Debates Inside Debates", with example reasons
("We should implement a Carbon Tax.", "Sweden has a Carbon Tax.", "The sky is blue.", "100%") and every score
cell blank. It states no linkage formula.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Debates Inside Debates": linkage is itself argued (title) | Implemented (checked) | `tools/static-site/render_site.py:165-166,1400,1458-1461`; `p/argu-members-regularly-trade-barring-members.html` | A linkage page states "If it were true that X, it would significantly strengthen the conclusion that Y" and carries its own reasons to agree and disagree that X bears on Y, a check table and an engine readout. Only 34 such pages exist. |
| 2 | "Scoring is recursive based on truth, linkage, and importance" | Implemented (checked) | `tools/static-site/score_reference.py:161-174` | Row = sign x (2 x Truth - 1) x Conf x Link x Imp x Uniq; Link and Imp are each a page's truth, or DEFLINK = 1 and DEFIMP = 0.5 when no page exists (`score_reference.py:34`). |
| 3 | Reasons tables carry a "Linkage Score" column | Implemented (checked) | `tools/static-site/render_site.py:581-593`; `p/barring-members-congress-president.html` | Column "Link" on every scored table; it links to the linkage page when one exists and otherwise shows the labelled constant 1.00. |
| 4 | Reasons tables carry "Argument Score" and "Impact" columns | Replaced by another mechanism (checked) | `tools/static-site/render_site.py:581-586`; `tools/check_templates.py:10,27` | Truth plus Score carry those meanings; "Argument Score" is retired vocabulary the template checker rejects (see b1 row 3). |
| 5 | "Total Pro:" / "Total Con:" | Implemented (checked) | `tools/static-site/render_site.py:853` | "Weight for X, weight against Y, net Z" under each reasons pair. |
| 6 | Evidence tables with "Evidence Score", "Linkage Score", "Type" (T1), "Contributing Amount" | Replaced by another mechanism (corrected) | `tools/static-site/render_site.py:602-607,867`; `tools/static-site/evidence.py:79-106` | Evidence Ledger columns are Finding, Bears on, Starts at, Truth, Conf, Link, Imp, Uniq, Score, EVS. T1 to T4 is replaced by 18 source types in `evidence.ESIW` (statistics, record, rct, meta and the rest). The Next.js app still uses T1 to T4 (`src/core/scoring/all-scores.ts:206-226`). |
| 7 | "all evidence is evaluated for its truth, quality and relevance" | Implemented (checked) | `tools/static-site/evidence.py:102-156`; `score_reference.py:161-174` | Truth is the finding's page, quality sets where it starts (ESIW, ERQ, ERP), relevance is the row's Link. |

No to-dos beyond those already filed in b1 for the shared template.

## Linkage Score Code

Source: PBWorks export, Drive file 17ryGHpxK3bDjUBX7C_pwEqFOLlyzCK7x (2026-03-12T03:26:50Z). Last edited: page stamp 2026-02-22 (Mike).

The export is the same belief template, titled "Belief: The Problem: Truth Isn't Enough". It contains no code.
What differs from page 01 is its example rows: four reasons to agree that range from on-topic to irrelevant
("Carbon has atomic number 6."), and two "reasons to disagree" that are really definitions of two linkage types.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Truth Isn't Enough": a true but irrelevant reason ("Carbon has atomic number 6.") should count for little | Implemented (checked) | `tools/static-site/score_reference.py:161-174`; `evidence.py:106` | A row's contribution is multiplied by its linkage page's truth, so an argued-irrelevant row goes toward 0. But a row with no linkage page reads DEFLINK = 1, so irrelevance only bites once someone opens and argues the linkage page (owner's direction: start trusting, lower as shown). |
| 2 | ECLS, "Evidence-to-Conclusion Linkage Score: How directly does raw data support a claim?" | Replaced by another mechanism (checked) | `tools/static-site/render_site.py:165-166`; `src/app/arguments/[id]/linkage/page.tsx:430-432,862` | Static site: one linkage page kind whose Type field (Argument, Prediction, Interest, Media) changes the question; there is no separate ECLS label or number. The Next.js linkage page labels each edge ECLS or ACLS. |
| 3 | ACLS, "Argument-to-Conclusion Linkage Score: How strongly does one conceptual argument support another?" | Implemented (checked) | `p/argu-members-regularly-trade-barring-members.html` | Every static linkage page is the ACLS question in words ("If it were true that X, it would significantly strengthen the conclusion that Y"). Named ACLS only in the app. |
| 4 | Example values, "95% linkage", "75% linkage" (linkage as a percentage) | Partly implemented (checked) | `tools/static-site/evidence.py:106`; built linkage page | Linkage is a 0 to 1 truth score shown to two decimals, starting at 1.00 (`FACTOR_START`). Shown as a decimal, not a percent. |

To do:
- [ ] **Decide whether evidence and argument linkage are one kind or two** (row 2; owner decision). The export names ECLS and ACLS as two scores; the static site has one linkage kind with a Type field and the app has both labels. Either add an `ECLS`/`ACLS` label to the linkage page's Type line in `render_site.py` (cosmetic), or record that one kind serves both.

## Strength of Linkages

Source: PBWorks export, Drive file 1emnM8tB_K5D4o12e0JpeSFF3Xcy1qluv (2026-03-12T02:51:19Z). Last edited: page stamp 2024-12-24 (Mike).

The export is the topic template filled with the topic name only (every cell is a placeholder). The live
crawled copy is 794 bytes and says almost nothing. Rows below are the ones on this batch's theme; the rest of
the topic template is audited under "Truth" in `out/b1-core-scoring-1.md`.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A topic page "Strength of Linkages" | Replaced by another mechanism (checked) | `SCRATCH/site/method.html`; `tools/static-site/content/topics.csv` | No topic of that name; linkage is explained on the method page and on each linkage page's Definitions block. Searched `topics.csv` for "linkage": none. |
| 2 | Topic Metrics "Importance: 0-100 / Evidence Depth: Med / Controversy Rating: 0-100" | Partly implemented (checked) | `tools/static-site/render_site.py:2371-2375` | Evidence Depth is a count of findings listed and how many name a source type; Controversy is the share of beliefs with scored weight on both sides. No topic Importance score. |
| 3 | Evidence Ledger "Quality scores based on methodology, sample size, and reproducibility", column "Quality" | Replaced by another mechanism (checked) | `tools/static-site/evidence.py:102-141` | Column is the finding's Truth with its source type under it. Methodology is the source type (ESIW), reproducibility is ERQ and ERP; sample size is not an input. Searched `sample` in `evidence.py` and `score_reference.py`: none. |
| 4 | "Best Objective Criteria ... sorted by their community-assigned Objective Criteria Score" | Partly implemented (checked) | `tools/static-site/render_site.py:2578-2590` | Criteria Score is the criterion page's truth. Rows print in file order (`for d in crit`, after `section_rows('criteria')`), not sorted by score. |
| 5 | Criterion columns "Validity, Reliability, Linkage, Importance" | Partly implemented (checked) | `tools/static-site/render_site.py:2579-2590`; `src/core/scoring/all-scores.ts:406` | Shown, but typed labels (High, Med) that "nothing reads", not scores. The app computes a criterion score from four numbers, with Independence in place of Importance (`src/core/scoring/all-scores.ts:418-447`). |
| 6 | "Submit a proposal with reasons to support its validity, reliability, linkage, and importance" | Implemented (checked) | `tools/static-site/render_site.py:2590-2593` | A footer row and an add form under the criteria table open a prefilled GitHub issue. |

To do:
- [ ] **Sort topic criteria by Criteria Score** (row 4; work). Sort `crit` by the criterion page's truth, highest first, nulls last, before printing in `render_site.py` near line 2583, as Rule 8 requires of every per-row table.
- [ ] **Add sample size to the evidence prior or say why not** (row 3; owner decision). The template names sample size as a quality input; `evidence.py` uses source type, replications and agreement only. Adding it changes where findings start.

## LinkageStrengthAnalysisTemplate

Source: not in export, audited the live page (http://myclob.pbworks.com/w/page/163966659/LinkageStrengthAnalysisTemplate, crawled copy `SCRATCH/pb/b2-linkage-importance-evidence/04-linkagestrengthanalysistemplate.txt`). Last edited: "4 months, 3 weeks ago" (Mike). Searched Drive for titles containing "LinkageStrength", "Linkage Strength" and "Template" (text/html): no copy of this page.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | One question per page: "If X were true, would it necessarily support / weaken Y?"; never debates whether X or Y is true | Implemented (checked) | `tools/static-site/render_site.py:165-166`; `p/argu-members-regularly-trade-barring-members.html` | Heading reads "If it were true that X, it would significantly strengthen the conclusion that Y"; the blurb says every reason is about bearing, never truth. |
| 2 | Header: Linkage Score, Type (ECLS / ACLS), Direction, X and Y with links | Partly implemented (checked) | `tools/static-site/render_site.py:1400`; built page meta line; `src/app/arguments/[id]/linkage/page.tsx:430-432` | Score, Type (Argument, Prediction, Interest, Media), Direction and linked X and Y with their truths are shown. No ECLS/ACLS label; the Next.js page has it (`src/app/arguments/[id]/linkage/page.tsx:430-432`). |
| 3 | "Contribution to Y: [X argument score] x [linkage score]" | Partly implemented (checked) | `tools/static-site/score_reference.py:161-174`; `render_site.py:1300` (`used_on`) | On Y's page the row is sign x (2 x Truth - 1) x Conf x Link x Imp x Uniq; the linkage page itself does not print the contribution. |
| 4 | "every Linkage cell there links to its linkage page" | Partly implemented (checked) | `tools/static-site/render_site.py:581-593`; corpus counts above (23 of 3,252, re-counted 28 November) | A Link cell links when a page exists (23 of 3,252 argument and evidence rows). Others show 1.00 with a tooltip; "argue about this row" opens the page through intake. |
| 5 | Linkage Arguments with starter patterns per side (Mechanism, Necessity, Scope fit, Monotonicity / Missing step, True But Irrelevant, Scope mismatch, Wrong parent) | Implemented (checked) | `tools/static-site/render_site.py:1426,1527`; built page | Two-sided pattern tables with a Pattern label per row and the starter patterns shown when a side is empty. |
| 6 | Linkage Score = "(Agree total minus Disagree total) divided by (Agree total plus Disagree total)" | Replaced by another mechanism (corrected) | `tools/static-site/score_reference.py:152-155`; `evidence.py:106,156`; `method.py:324`; `build_subpages.py:28`; `src/core/scoring/scoring-engine.ts:173-190,269-290` | Static: (agree + k x 1.0) / (agree + disagree + k), starting at 1.0 (`FACTOR_START`). The linkage page's own Definitions block still says it is "shrunk toward the 0.50 starting point" (`build_subpages.py:28`, pinned by `test_render.py:751`), which no longer matches the engine. The app's `scoreLinkageDebate` implements the template's (A - D) / (A + D) exactly, on -1..+1 (`scoring-engine.ts:188-189`); its separate `calculateLinkageFromArguments` uses A / (A + D). |
| 7 | "Computed as Relevance x Network Strength x Contextual Fit x Uniqueness" | Not implemented (checked) | searched `network strength`, `contextual fit` in `tools/static-site/` (none) and `src/` (prose only, `src/app/arguments/[id]/linkage/page.tsx:697,857`) | Neither engine computes these four factors; linkage is the argued share only. |
| 8 | Equivalent Rephrasings of X and Y with equivalency, linkage under each phrasing and signed Drift | App only (checked) | `src/app/arguments/[id]/linkage/page.tsx:143-209`; `tools/static-site/render_site.py:1288` (`wordings`) | The app renders the table with drift. The static site lists other wordings of a page with their equivalence score, but no linkage under each wording and no drift. |
| 9 | Five-Step Linkage Check, step 4 a "provisional linkage estimate ... bracketed", step 5 flag below 0.7 | Partly implemented (checked) | `tools/static-site/render_site.py:1458-1461` | Five-row check table with the 0.7 flag; step 4 is the computed score, not a typed provisional bracket (the "audit lock" in row 13 is honoured instead). |
| 10 | Failure Mode Worked Examples table (Wrong parent, True But Irrelevant, Scope mismatch, Missing step, Reversal at scale) | App only (checked) | `src/app/arguments/[id]/linkage/page.tsx:392,749-750`; searched `failure mode`, `Reversal at scale` in `tools/static-site/*.py`: none | The app renders the table from `linkageFailureExamples`. The static site only uses the names as row patterns. Searched `failure mode` in `tools/static-site/`: none. |
| 11 | "Where Else X and Y Are Used": other Y for the same X, other X for the same Y, each ranked by argument score | Partly implemented (checked) | `tools/static-site/render_site.py:1300` (`used_on`) | "Where This Page Is Used" lists the pages that read this linkage page. X's and Y's own pages show their uses; the linkage page does not list sibling linkages. |
| 12 | Hidden Assumptions and Bias Risks tables, each row a scored claim | Implemented (checked) | `tools/static-site/render_site.py:1489` | Printed when the page has `assume_hold`, `assume_fail`, `bias_up` or `bias_down` rows; omitted otherwise. |
| 13 | "Audit lock: Linkage scores are computed from sub-arguments, never assigned by hand" | Implemented (checked) | `tools/static-site/score_reference.py:145-155`; built page engine table | The linkage score is the page's argued truth; there is no field to type one. |
| 14 | "the software shows each table's top five rows and collapses the rest" | Implemented (checked) | `tools/static-site/render_site.py:399-425` | `collapse_tables(markup, n=5)` runs on every claim and special page, linkage pages included: rows past the fifth fold behind a checkbox. |

Note: the live template's formula (row 6) and four-factor product (row 7) disagree with each other; the static site follows neither literally.

To do:
- [ ] **Add the failure-mode and rephrasing tables to static linkage pages** (rows 8, 10; work). The app has both; port them as optional sections in the linkage branch of `render_site.py` (near line 1458), fed by new edge sections, printing nothing when empty.
- [ ] **Decide the linkage formula the template should state** (rows 6, 7; owner decision). The template states (A - D)/(A + D) and a four-factor product; the static site runs the argued share around 1.0 and the app's `scoreLinkageDebate` runs the template's (A - D)/(A + D). Fix the template wording to the chosen rule.
- [ ] **Fix the stale linkage Definitions line** (row 6; work). `build_subpages.py:28` tells readers a linkage score is shrunk toward 0.50, but `evidence.FACTOR_START` starts it at 1.0; reword it (and the pin at `test_render.py:751`) to say it starts at 1.00.
- [ ] **List sibling linkages on a linkage page** (row 11; work). From `c.uses`, list other linkage pages with the same X or the same Y, ranked by score, in `render_site.py` beside `used_on`.

## Importance Score

Source: PBWorks export, Drive file 16FDRfcHR6QKqxglv_n8yiVKO4FmOBGCw (2026-03-12T02:31:24Z). Last edited: page stamp 2026-02-21 (Mike).

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Truth, importance and relevance are "three independent dimensions" scored separately | Implemented (checked) | `tools/static-site/score_reference.py:161-174` | Truth, Imp and Link are separate factors, each its own page, each its own column. |
| 2 | "Argument Impact = Truth Score x Importance Score x Linkage Score" | Partly implemented (checked) | `tools/static-site/score_reference.py:161-174`; `src/core/scoring/scoring-engine.ts:493` | Static: sign x (2 x Truth - 1) x Conf x Link x Imp x Uniq, so truth enters on -1..+1 and confidence and uniqueness are added; a false claim counts against its side rather than near zero. The app is closer: RR x linkage x importance x uniqueness. |
| 3 | Worked tables ("Vaccine reduces hospitalization" 0.95 x 0.95 x 0.95 = 0.86; "Vaccines cause autism" 0.05 x 0.95 x 0.9 = 0.04) | Partly implemented (checked) | as row 2 | On the static site the autism row would score about -0.77 x Conf (it counts against the side it was filed on), not +0.04. The true-but-trivial rows behave as the page says. |
| 4 | "Each argument gets an importance multiplier (0.0 to 1.0)" that multiplies with truth and linkage | Implemented (checked) | `tools/static-site/score_reference.py:34,173`; `render_site.py:581-593` | Imp is a 0 to 1 page truth; with no importance page it reads DEFIMP = 0.5, labelled "No importance page yet: the neutral start". Only 41 of 3,252 argument and evidence rows have one. |
| 5 | Importance "measured by concrete criteria": scale (how many, how severe, reversible), decision relevance, causal proximity, falsifiability | Replaced by another mechanism (checked) | `tools/static-site/score_reference.py:22,247`; `method.py:319` | An importance page scores the largest Validity x Bears over the interests it lists. The method page says so under "Rules in the wiki this site does not run". Searched `causal proximity`, `decision relevance`, `reversib` in both trees: none in scoring code. |
| 6 | "Scores can be adjusted as context changes (what's important in one debate might not be in another)" | Implemented (checked) | `tools/static-site/content/pages.csv` (50 importance pages); `render_site.py:168` | An importance page belongs to one row on one belief ("This row: X addresses the most important interest at stake in the belief: Y"), so the same claim can matter differently elsewhere. |
| 7 | Importance is argued, not "just another opinion" | Implemented (checked) | `tools/static-site/render_site.py:1438` | The importance page lists interests with Validity, Bears, Effective, Relative and Value columns, a check table, and an add form; each interest's validity is argued on its own page. |
| 8 | Trivial quibbles "get a low importance score, preventing [them] from derailing the discussion" | Partly implemented (checked) | as row 4 | Only once an importance page is argued low; an unargued row reads 0.5 whether it is a quibble or a crux. |
| 9 | "Related Scores Needed to be Calculated" (Book Logical Validity Score, Media Genre and Style Scores, topic overlap scores and others) | Partly implemented (corrected) | `tools/static-site/method.py:316-319`; `tools/static-site/views.py:28-45`; `src/core/scoring/media-truth.ts` | Media quality, evidence, linkage, truth and objective-criteria scores exist. The static site computes claim similarity (`similarity.py`) but only flags it; a topic overlap score that moves anything and a media genre score are app only. A belief-level Logical validity now prints on static belief pages (`views.py`), but no book logical validity score exists in either. |
| 10 | "Challenge our importance criteria" (a way to contest the score) | Implemented (checked) | `tools/static-site/render_site.py:1438-1445` | Every importance page has an add form for an interest, and its rows carry votes. |

To do:
- [ ] **Decide the shape of the impact product** (rows 2, 3; owner decision). The export states Truth x Importance x Linkage on 0..1; the static site uses (2 x Truth - 1) and adds confidence and uniqueness, so its own worked example would come out negative. Either update the page's example or note the rule difference on `method.html`.
- [ ] **Open importance pages for the rows that carry the most weight** (rows 4, 8; work). 41 of 3,252 rows have one, so most rows read DEFIMP = 0.5. The leverage queue (`next.html`) could rank "no importance page" rows by their stake so contributors open the ones that matter.
- [ ] **Say whether scale, reversibility and causal proximity feed the interests** (row 5; owner decision). The page names four criteria; the site derives importance from interest validity. Record on the importance page's Definitions how the four criteria enter, or adopt them as starter patterns.

## Evidence Scores

Source: PBWorks export, Drive file 1hDW3vKcGAmc35QaPHGCOIvWzJ41cWc4i (2026-03-12T02:50:56Z). Last edited: page stamp 2026-03-01 (Mike).

The export is the topic template titled "Topic: Evidence Scores: When Arguments Break Under Pressure", with
Spectrum 1 filled by links to five scoring pages and Related Topics set to Page Design and Algorithms. Every
other cell is a placeholder. Rows below are its evidence-specific promises; the shared topic-template rows are
audited under "Truth" in `out/b1-core-scoring-1.md`.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | An Evidence Ledger with supporting and weakening findings side by side | Implemented (checked) | `tools/static-site/render_site.py:867`; topic ledger in `render_site.py`; `p/barring-members-congress-president.html` | Belief pages have a two-sided Evidence Ledger; topic pages have a cross-topic ledger sorted by score. |
| 2 | Each finding shows "Source: [Institution/Author] (Year)" and "Finding: [Brief summary]" | Implemented (checked) | `tools/static-site/render_site.py:503-506` (`rowtext`) | The finding is the row's sentence; its `source` prints under it. Year is part of the typed source, not a separate field. |
| 3 | A "Quality" score per finding with its type ("[95%] (Peer Reviewed)", "[80%] (Meta-analysis)") | Replaced by another mechanism (checked) | `tools/static-site/evidence.py:79-156`; `render_site.py:602-607` | Belief pages show "Starts at" (the prior set by source type, replications and agreement) and the finding's Truth; topic pages show Truth with the source type under it. No single "Quality" number, and values are decimals, not percents. |
| 4 | "Quality scores based on methodology, sample size, and reproducibility" | Partly implemented (checked) | `tools/static-site/evidence.py:102-141` | Methodology is the source type (ESIW), reproducibility is ERQ and ERP. Sample size is not an input (searched `sample` in `evidence.py`, `score_reference.py`: none). Same gap as "Strength of Linkages" row 3. |
| 5 | Evidence Scores sit under Linkage Score in the hierarchy (breadcrumb "Algorithms > Linkage Score > Evidence Scores") | Implemented (checked) | `tools/static-site/evidence.py:52-56` | A finding's relevance to a conclusion is its linkage page, kept separate from its quality so the two are not counted twice. |
| 6 | "See: Evidence Scoring Methodology" | Implemented (checked) | `tools/static-site/render_site.py:867`; `SCRATCH/site-now/method.html` | Each ledger links "How evidence is scored"; the method page prints the tier table and prior formula. |

Note: the live page (crawled copy `06-evidence-scores.txt`) is a full essay on EVS that the export does not
contain; per the owner's instruction it is not audited here.

To do:
- [ ] **Show a Quality figure beside Starts at, or retire the word** (row 3; work). The template's ledger has one "Quality" column per side; the belief ledger has Starts at and Truth. Either label "Starts at" as the quality prior in `render_site.py:867` or update the template wording.

## Evidence Scoring

Source: PBWorks export, Drive file 1tJSJYMw0DeG-SroGjUIP0V3GuC5MuiuY (2026-03-12T02:50:56Z). Last edited: page stamp 2026-03-01 (Mike).

The export is the same page as "Evidence Scores" line for line; only the breadcrumb differs (it omits "Linkage
Score"). Its promises are those of the previous page and are not repeated.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Same Evidence Ledger, Quality and criteria promises as "Evidence Scores" rows 1 to 6 | Partly implemented (checked) | see "Evidence Scores" above | As above: rows 1, 2, 5 and 6 implemented, row 3 replaced, row 4 partly. |
| 2 | One evidence-scoring page (two PBWorks pages carry the same text) | Replaced by another mechanism (checked) | `SCRATCH/site/method.html`; `src/app/algorithms/evidence-scores/page.tsx` | Static site explains evidence once, on the method page; the app has one explainer at `/algorithms/evidence-scores`. |

To do: none beyond "Evidence Scores".

## Objective criteria scores

Source: PBWorks export, Drive file 1m-OJofYimpmEsHU0lPuTAJyYc-FqaktH (2026-03-12T02:51:11Z). Last edited: page stamp 2026-03-01 (Mike).

The export is the topic template titled "Topic: Objective Criteria: Agreeing on the Yardstick Before the
Fight". What it fills in is two example criteria in Spectrum 1 ("Low reliability: Candidate seems smart
(subjective, varies by observer)" and "Credible findings of misconduct: adjudicated ethics violations,
confirmed criminal conduct, or sustained formal investigations. Applied equally to all Candidates") and a
Related Topics row. The rest is the template's Best Objective Criteria section, audited here in full because
this is its home page.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "users must first agree on what good measurement looks like" before arguments are scored (criteria named before the reading) | Implemented (checked) | `tools/static-site/render_site.py:879-893`; `p/barring-members-congress-president.html` | Objective Criteria section on every belief that has criteria: "Pick the yardstick before you look at the reading", with the reading each side predicts and a Latest Reading column left blank until sourced. |
| 2 | A Criteria Score per criterion | Implemented (checked) | `tools/static-site/render_site.py:884,2586` | Score is the criterion page's own truth, argued like any claim. 627 criterion and criteria rows exist. |
| 3 | Criteria "sorted by their community-assigned Objective Criteria Score" | Not implemented (checked) | `tools/static-site/render_site.py:879,883` (belief), `2583-2585` (topic) | Both tables print in file order (`for d in crit`); neither sorts by score, contrary to Rule 8. Searched for a sort on `crit` in `render_site.py`: none. The app was not found to sort them either. |
| 4 | Each criterion rated for Validity, Reliability, Linkage, Importance | Partly implemented (checked) | `tools/static-site/render_site.py:885-890`; `src/core/scoring/all-scores.ts:406` | Static: four typed labels (High, Med, Low) that "nothing reads"; a Low validity or linkage label greys the row. App: a computed score, (validity + reliability + independence + linkage) / 4, with Independence in place of Importance. |
| 5 | A criterion's score combines those four ratings | Replaced by another mechanism (checked) | `tools/static-site/render_site.py:884` | Static: the Criteria Score is the criterion page's argued truth and ignores the four labels. App: the four-factor mean above. |
| 6 | "Low reliability: Candidate seems smart (subjective, varies by observer)" is rated down | Partly implemented (checked) | `tools/static-site/render_site.py:885`; `method.py:226` | Reliability is a typed label; a Low label is shown but does not lower the score (only Low validity or Low linkage greys a row). |
| 7 | Criteria "Applied equally to all Candidates" (one yardstick for every subject) | Not determined (checked) | `SCRATCH/site/t/elections.html` | No candidate-evaluation topic or criteria exist in the corpus (searched `misconduct`, `seems smart`, `candidate` in `content/edges.csv`: no criteria rows). The app has a `/candidate-evaluation` route (`src/app/candidate-evaluation/`); not checked whether it applies one set of criteria to every candidate. |
| 8 | "Submit a proposal with reasons to support its validity, reliability, linkage, and importance" | Partly implemented (checked) | `tools/static-site/render_site.py:893,2590-2593` | An add form under each criteria table opens a prefilled GitHub issue; the form takes the criterion, not separate reasons for each of the four dimensions. |
| 9 | "See: Full Objective Criteria Scoring Methodology" | Implemented (corrected) | `tools/static-site/method.py:223-226`; `SCRATCH/site-now/method.html#criteria`; `src/app/algorithms/objective-criteria/page.tsx` | The static method page has an "Objective criteria" section (anchor `criteria`) saying the four labels are typed and read by nothing, and how a failing criterion is marked; the app has `/algorithms/objective-criteria`. |

Note: the live page (crawled copy `08-objective-criteria-scores.txt`) is an essay ("The Moving Goalposts
Problem") that the export does not contain; not audited.

To do:
- [ ] **Sort Objective Criteria by score on belief and topic pages** (row 3; work). Sort `crit` by the criterion page's truth, descending, nulls last, at `render_site.py:879` (belief) and `:2583` (topic), and fold after the top rows like the other ranked tables.
- [ ] **Decide whether the four criterion labels should score** (rows 4, 5, 6; owner decision). The template rates each criterion on four dimensions; the static site types them and reads none, the app averages four (with Independence instead of Importance). Either make them argued factors on the criterion page or keep them as labels and say so on the template.

## Evidence Tiers and Objective Criteria Would Make Quality Visible

Source: PBWorks export, Drive file 1JcLo7Pp9Bj-nNw4U-5S5SreCQoJEfE1G (2026-03-12T02:50:56Z). Last edited: page stamp 2025-11-24 (Mike).

The export is the topic template with the title, a Definition line ("Current Debate Systems Are Designed to
Manipulate, Not Inform"), "Importance: 95" in Topic Metrics, and a Related Topics row naming the other parts
of the series. Every content cell is a placeholder. Its checkable promises are the title's and the template's
evidence and criteria sections.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Evidence tiers make source quality visible on the page (title) | Implemented (corrected) | `tools/static-site/evidence.py:79-99`; `method.html`; belief Evidence Ledger | Every finding shows its source type and "Starts at"; the method page prints all 18 source types (`evidence.ESIW`) with their weight and starting points. 670 pages name a tier. |
| 2 | Objective criteria make quality visible (title) | Partly implemented (checked) | see "Objective criteria scores" rows 1 to 4 | Criteria are shown with a score and four labels, but not ranked by score. |
| 3 | Topic Metrics "Importance: 95" (a topic importance score) | App only (corrected) | `tools/static-site/render_site.py:2371-2375`; `src/components/debate-topic/TopicMetrics.tsx:4` | Static topic metrics show Evidence Depth and Controversy only (searched `topic importance`, `Importance:` in `render_site.py`: none for topics). The app's `/debate-topics/[slug]` does print a topic `importanceScore` 0-100 (`TopicMetrics.tsx`). |
| 4 | Evidence Ledger "Quality" per finding, from methodology, sample size, reproducibility | Partly implemented (checked) | see "Evidence Scores" rows 3, 4 | Source type and replications, no sample size. |

Note: the live page is a long essay (crawled copy `09-...txt`); the export carries none of it.

To do:
- [ ] **Decide whether topics get an Importance score** (row 3; owner decision). The template prints one per topic; the app's debate-topic pages carry a stored one, and nothing on the static site computes it. Either derive it (for example from the beliefs beneath) or drop it from the template.

## Linking Evidence to Conclusions Would Automatically Update Truth

Source: PBWorks export, Drive file 1j1Dv4knPjzJadMzKhHqexhe1nB182NKN (2026-03-12T02:51:06Z). Last edited: page stamp 2025-11-24 (Mike).

The export is the topic template with Spectrum 1 filled by links (Argument Scoring Algorithm, Linkage Scores,
Evidence Quality Framework, Belief Analysis Template, Voter Turnout Metric Analysis) and a Related Topics row.
Its checkable promise is the title.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Evidence is linked to the conclusions it bears on | Implemented (checked) | `tools/static-site/render_site.py:602-607,867`; `p/barring-members-congress-president.html` | Every finding is a row filed under a belief or one of its reasons, with a "Bears on" column naming which. |
| 2 | A change in evidence "automatically" updates the truth of every conclusion above it | Implemented (checked) | `tools/static-site/score_reference.py:161-174`; `.github/workflows/pages.yml:3-6` | No score is stored; every truth is recomputed from the tables on each build, and a push to master rebuilds and publishes. The update happens at build, not live. The app recomputes on request (`src/core/scoring/scoring-engine.ts`). |
| 3 | Evidence, not argument alone, is what moves truth | Implemented (checked) | `tools/static-site/evidence.py:144-156`; `test_engines.py:43` | A page with no evidence prior starts at 0.50 and argument alone cannot leave it; a sourced finding starts off 0.50 and that is what propagates. |
| 4 | Evidence reaches a conclusion through the premise it supports | Partly implemented (checked) | CLAUDE.md, open decision 2 | It does, but beliefs 1 and 4 file findings above their premises, and the load-bearing cap holds them at 0.50. Re-filing is an editorial act left to the owner. |

To do:
- [ ] **Re-file findings under the premises they support** (row 4; owner decision). Already open decision 2 in CLAUDE.md; listed here because it is exactly what this page's title promises.

## Insisting on Objective Criteria

Source: PBWorks export, Drive file 1sAOwIizrrwC5MXqcmPbA0nqRpVuQJaND (2026-03-12T03:25:50Z). Last edited: page stamp 2024-12-24 (Mike).

The export is the belief template titled "Belief: Insisting on Objective Criteria" with two reasons to agree
filled in ("Create a hierarchical structure for arguments:" and "Visualize these layers in an expandable tree
or flowchart format to clarify their relationships.") and everything else blank. The template's Objective
Criteria block is audited under "ReasonRank" row 8 in `out/b1-core-scoring-1.md` (replaced).

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Create a hierarchical structure for arguments" | Implemented (checked) | `tools/static-site/render_site.py:847-852,1300` | Belief, reason and sub-reason are each a page linked by rows; every page carries breadcrumbs up its parent chain and a "Where This Page Is Used" table. |
| 2 | "Visualize these layers in an expandable tree or flowchart format" | Partly implemented (corrected) | `tools/static-site/render_site.py:399-425`; `SCRATCH/site-now/outline.html`; `src/features/belief-analysis/components/ArgumentTreesSection.tsx` | Static: ranked tables that fold after five rows, breadcrumbs, and a plain-text Reason Outline per page (`p/<key>.txt`); no tree or flowchart graphic (searched `flowchart`, `tree view` in `render_site.py`: none; its one `<details>` is a topic belief list, `render_site.py:3237`). App: Argument Trees with expandable rows, also no flowchart. |
| 3 | An Objective Criteria section on the belief page (template block "If True, Value Supporters / If False, Value Opponents") | Replaced by another mechanism (checked) | `tools/static-site/render_site.py:879-893` | The belief page's Objective Criteria lists each criterion with the reading that would strengthen and the reading that would weaken the belief; advertised versus actual motives moved to Interests (b1 row 8). |

Note: the live page (crawled copy) describes a feature to "propose, debate, and rank objective criteria for
evaluating evidence strength"; the export does not contain it, so it is not audited.

To do:
- [ ] **Offer a tree view of a belief's argument graph** (row 2; work). The static site could render the existing Reason Outline as a nested, collapsible list on each belief page (pure HTML `<details>`, no script), in `render_site.py` beside the outline link.

## facts

Source: PBWorks export, Drive file 1V5yxdrxNJrYQ1tXGQQBwGB-rfOeU2ykt (2026-03-12T03:33:48Z). Last edited: page stamp 2025-12-14 (Mike).

The export is the belief template titled "Belief: Climate change is caused by human activity", filed under
"Topic: evidence > arguments", with every table empty. Its only page-specific promise is the belief itself; the
shared template rows are audited in `out/b1-core-scoring-1.md`.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A belief page for "Climate change is caused by human activity" | Implemented (corrected) | `tools/static-site/content/pages.csv` (key `human-activity-clearly-main`, topic `climate`); `p/human-activity-clearly-main.html` | The belief exists as "Human activity is clearly the main cause of the warming seen over the past century", with reasons and an Evidence Ledger, published as a draft. The earlier search missed it because it matched "human activ" against a column other than the page text. |
| 2 | Facts are filed as evidence beneath arguments ("Topic: evidence > arguments") | Implemented (checked) | `tools/static-site/render_site.py:867`; `evidence.py:79-156` | Findings are rows in each belief's Evidence Ledger, filed under the belief or one of its reasons, with a source type that sets where each starts. |

Note: the live page (crawled copy `12-facts.txt`) is a topic essay on evaluating factual claims; the export
is this empty belief template instead.

To do:
- None: row 1 was corrected to Implemented (the belief `human-activity-clearly-main` exists, as a draft).
