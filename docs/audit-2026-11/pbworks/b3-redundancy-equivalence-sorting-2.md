# Batch b3-redundancy-equivalence-sorting-2: repetition, scatter, drift, the two spectrums, sorting (PBWorks export audit)

All ten pages are in the PBWorks export on Drive (March 2026 copies; December 2025 copies of some also exist and
were not used). As in part 1 (`SCRATCH/out/b3-redundancy-equivalence-sorting-1.md`), most exports are page templates:
the belief template's shared rows were audited in full under ReasonRank, and the topic template's under truth, in
`SCRATCH/out/b1-core-scoring-1.md`. Rows here say "same as" those and audit in full only what each export adds.
Rows marked (checked) were verified by the skeptic against master at 08462b8 and the build `SCRATCH/site-check/` (made after PR #275's restore); line numbers were re-found there and will drift with later commits. Built pages cited are under `SCRATCH/site/`: `grouping.html` (the site's account of grouping, positions and strength),
`t/<topic>.html` (topic pages), `next.html` (what to argue next).

## Repetition Without Progress

Source: PBWorks export, Drive file 19l6SfBL5fdx3W7Xtl8S2gkhYiFqdiO9V (2026-03-12T02:50:34Z). Last edited: page stamp 2025-11-23 (Mike).

The export is an older belief template (with Legal Framework, a T1 to T4 evidence key and a Short vs Long-Term table)
whose H1 holds the whole explainer, so the explainer's promises are audited here. Its reasons to agree and to
disagree are the same four rows ("Buried Evidence" and so on), topic fragments rather than propositions.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Belief template sections: argument trees, evidence, objective criteria, values, interests, assumptions, cost-benefit, short vs long term, compromise, obstacles, biases, media, legal framework, general to specific, similar beliefs | Partly implemented (checked) (corrected) | same as ReasonRank (b1-core-scoring-1), rows 1-19; `render_site.py:1074-1075` (Legal Framework) | As there; Short-term against long-term and Legal Framework are both present. The criteria table's "Independence Score" column is not: criteria print Score, Validity, Reliability, Linkage, Importance, Latest reading (`render_site.py:882`). |
| 2 | "Different phrasings of the same core concept converge on a single authoritative page" ("UBI unaffordable" / "Basic income too costly" ... one core belief) | Partly implemented | same as Redundancy Scoring (part 1), row 2; `grouping.html#not-built` | Near-identical wordings are caught at entry and become votes; paraphrases in different words ("too costly" against "unaffordable") are missed, which `grouping.html` states. |
| 3 | "Hierarchical Topics: Economics -> Redistribution -> UBI -> Cost Analysis -> Implementation Models" | Partly implemented (checked) (corrected) | `content/topics.csv` (`parent`); `render_site.py:4768`; `grouping.html#topics` | Topics nest under categories: 14 categories and 90 topics, at most 3 levels deep today (recounted from `topics.csv`). A five-level chain is allowed by the `parent` column but not present. |
| 4 | "Polarity Mapping: Strong Opposition (-100%) <-> Neutral (0%) <-> Strong Support (+100%)" | Implemented (checked) (corrected) | `render_site.py:2230,2388-2423`; `grouping.html#direction` | A typed position from -100 to +100, placed in five bands on the topic page; a belief with none is listed as not labelled yet. Read by no score. |
| 5 | "Intensity Levels: Mild Concern -> Moderate Opposition -> Catastrophic Prediction" | Replaced by another mechanism (checked) (corrected) | `render_site.py:2231-2234,4792-4799`; `grouping.html#strength` | Four typed strength bands, Modest, Moderate, Strong, Total (6, 186, 48 and 5 of 245 beliefs, confirmed on today's build). |
| 6 | "Specificity Range: General Principle -> Detailed Critique -> Technical Implementation" | Implemented (checked) (corrected) | `render_site.py:2442`; `grouping.html#specificity` | Continuum 3 on the topic page draws beliefs as a general-to-specific tree by rung; the belief page has Upstream and Downstream. |
| 7 | "Evidence Quality Tiers: Tier 1 Peer-reviewed ... Tier 4 Opinion pieces, anecdotal claims" | Replaced by another mechanism (checked) | `tools/static-site/evidence.py:79` (`ESIW`); `src/core/types/cba.ts:26` | The static site uses eighteen source types, each with its own weight, plus replications and agreement, to set where a finding starts. The app keeps T1 to T4 in its CBA types. |
| 8 | "When a user starts typing ... ISE immediately detects potential duplication" and "Identifies existing page" | Implemented (checked) (corrected) | `tools/static-site/contribute.js:111,236-262,285-289` | While a form is being typed in, the nearest five claims from `data/claims_index.json` are listed; at MERGE or above the button becomes "This is already here: open it and vote" or "Already on the site; add it here as well". |
| 9 | "Reveals linked evidence: Displays 42 studies, 17 counterarguments ... already connected" and shows the existing page's topic path | Not implemented (checked) | `contribute.js:254-262`; `SCRATCH/site-now/data/claims_index.json` | A match shows the claim's text, a link and agree/disagree votes only. The index carries key, kind, text, page, belief and draft; no counts of reasons or findings and no topic path. Searched `count`, `topic` in `contribute.js`. |
| 10 | "Suggests contribution paths: Strengthen this argument with new data, or challenge existing analysis" | Partly implemented | `contribute.js:248-251`; every claim page's forms | The match redirects to the existing page, which has a form under every table; the match box itself does not word the two paths. |
| 11 | "Progressive Knowledge Refinement": versions 1.0, 2.1, 3.4, 4.2 "with tracked improvements" | Not implemented | searched `version`, `revision`, `history` in `render_site.py` and `prisma/schema.prisma` | Rows print who added them and when; git history holds every change. No page shows a version number or what changed between versions, in either implementation. |
| 12 | "Each argument is scored by the truth, linkage, and importance of their linked pro/con sub-arguments" | Implemented | same as ReasonRank, row 2 | sign x (2 x Truth - 1) x Conf x Link x Imp x Uniq, recursively. |
| 13 | Evidence "Post once ... Link to every relevant belief page ... Update all linked beliefs when new evidence emerges" | Partly implemented | `content/edges.csv` (`claim` is a page key); `render_site.py:729` | Any finding page can be the claim of rows on many pages, and every page is recomputed each build, so a change reaches all of them. In practice 2 of 697 findings are filed on more than one page, and a finding page's "Used on" line names only its one `supports` parent, not every page citing it. |
| 14 | "Track how it supports or opposes different conclusions" | Partly implemented | `render_site.py:607,1902` | Each evidence row says which claim it "Bears on" and on which side; a finding page does not list every conclusion it is cited for. |
| 15 | "Contradiction Detection: Flag conflicting studies on same claim" | Not implemented (checked) (corrected) | `tools/static-site/integrity.py:40-48`; searched `contradict`, `conflict` in `integrity.py`, `evidence.py`, `render_site.py`, `src/core/scoring/` | The structural checks flag circular support, self-assumption, repeats, near repeats, authority-only, misfiled evidence, point estimates, nothing falsifiable and one-sided pages. None flags two findings on one claim that point opposite ways. `contradict` does occur in `evidence.py:34-37`, but only for replications that disagree lowering one finding's start (ERP), not for two findings set against each other. |
| 16 | "Methodology Comparison: Contrast research designs" | Partly implemented | `evidence.py:79`; `render_site.py:845` | Each finding's source type is shown and sets where it starts; no view sets two findings' designs side by side. |
| 17 | "Replication Tracking: Monitor verification attempts" | Implemented (checked) | `evidence.py:24-42`; `factcheck/judged.json` | ERQ (independent replications) and ERP (share agreeing) set a finding's start and weight; the fact-check run records a verdict per published row. |
| 18 | "Confidence Scoring: Adjust belief weights based on evidence quality" | Implemented (checked) (corrected) | `tools/static-site/confidence.py:1-20`; `score_reference.py:172` | Confidence in [0,1] multiplies every row's contribution, built from sources cited, both sides argued and multipliers challenged. |
| 19 | "Knowledge Gap Identification: Highlight questions needing research" | Implemented (checked) (corrected) | `render_site.py:3755` (`next.html`), `render_site.py:3155` (home card) | "What to argue next" ranks claims by how much rests on them times how much work is undone; every belief page also lists what it still needs. |
| 20 | KPIs: "Argument Duplication <15%", "Evidence Reuse Rate >60%", "Dispute Resolution ... 75%+" | Not implemented (checked) | searched `duplication`, `reuse`, `rate`, `resolved` in `render_site.py`, `src/`, and the built `index.html`, `lists.html`, `about.html`, `method.html` | No page publishes a duplication rate, a reuse rate or a resolved share. The data exists: 33 pages carry "Rows that may be the same point twice", and 2 of 697 findings are reused. |
| 21 | "Progress becomes measurable: fewer unresolved core disagreements over time" | Not implemented (checked) (corrected) | `confidence.py:15-20`; `prisma/schema.prisma:2733` | Static: one snapshot per build; nothing stores or plots a score or a count over time, and `confidence.py` says the "standard deviation of a score over time" has no data. The app does store a monthly `EpochSnapshot` truth score per belief, but only for market settlement; no page plots it or counts unresolved disagreements. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Template gaps carried from ReasonRank** (row 1; work). Same to-dos as b1-core-scoring-1 ReasonRank rows 11, 14 and 17.
- [ ] **Group restatements into one entry** (row 2; work). Same as Redundancy Scoring (part 1), to-do 2.
- [ ] **Show what is already on the matched page** (rows 9, 10; work). Add `reasons`, `findings` and `topic` (the breadcrumb) to each entry `build()` writes to `claims_index.json`, and have `showMatches` in `contribute.js` print "N reasons, M findings, under Topic" and the two paths ("add a finding", "add a reason to disagree") as links to that page's forms.
- [ ] **Show a page's change history** (row 11; work). On each claim page, link "History" to the GitHub commit log filtered to that page's rows (or print the dates its rows were added, already in the `added` field), so refinement over time is visible without inventing version numbers.
- [ ] **List every page a finding is cited on** (rows 13, 14; work). Replace the single "Used on" line at `render_site.py:729` with every page whose rows name this one as `claim`, with the side and section; the edge table already holds them.
- [ ] **Flag opposing findings on one claim** (rows 15, 16; work). In `integrity.py`, flag a claim with findings on both sides as "Findings disagree", printing each one's source type side by side; it moves no score.
- [ ] **Publish the corpus-wide rates** (rows 20, 21; work). On `lists.html` or `method.html`, print the share of pages with a possible repeat, the share of findings cited on more than one page and the share of beliefs with both sides argued, and append each build's figures to a dated CSV under `data/` so the trend can be shown.

## Scattered Arguments

Source: PBWorks export, Drive file 1y0QNA5g24ZTu2H-7j7zq77suZ5dNrQfc (2026-03-12T02:51:17Z). Last edited: page stamp 2026-02-27 (Mike).

The export is the topic template "Scattered Arguments: Why Good Reasoning Gets Lost", the same text as the Redundancy
Scoring export (part 1) except its Spectrum 1 cells, which here name five related pages, and its Related Topics row.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Topic template sections | Partly implemented | same as truth (b1-core-scoring-1), rows 2-17 | As there. |
| 2 | "By plotting a percentage on each of the three spectrums, we can accurately match and organize beliefs that are saying the same thing" | Not implemented (checked) | same as Redundancy Scoring (part 1), row 5 | Positions place a belief; nothing compares them between beliefs, as `grouping.html#not-built` says. |
| 3 | Spectrum 3 as a third matching axis | Refused by design | same as Redundancy Scoring (part 1), row 6 | Engagement is a section, because it describes the believer. |
| 4 | "One Page Per Topic, canonical home for every argument" | Implemented | same as Duplication Scores (part 1), row 8 | One page per claim and per topic; a duplicate at entry becomes a vote. |
| 5 | "Belief Equivalency Scores, linking synonymous beliefs across pages to the best-argued version" | Partly implemented (checked) (corrected) | `render_site.py:151-154,1270-1288`; `src/app/api/beliefs/equivalency/route.ts:99` | Static: equivalent wordings are linked under Ways of Saying the Same Thing, and at 0.90 or more the shortest, not the best-argued, stands in for display. App: the "identical" verdict only returns the advice "Route all variants to the better-argued version"; nothing routes. |
| 6 | "Spectrums ... organizing the full family of related claims on one page" | Implemented (checked) (corrected) | `render_site.py:2388-2442`; `t/*.html` | Each topic page places every belief filed under it on Direction, Claim Strength and General to Specific. |
| 7 | "ReasonRank, how argument quality determines what rises" | Implemented | same as ReasonRank (b1-core-scoring-1), row 4; `reasonrank.py` | Rows rank by contribution; ReasonRank says how much of the site rests on a page. |
| 8 | Related Topics: parents, children, siblings, opposing views | Implemented | same as truth, row 16 | All four columns. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Topic template gaps** (row 1; work). Same as Redundancy Scoring (part 1), to-do 1.
- [ ] **Flag beliefs at the same address on a topic** (row 2; work). Same as Redundancy Scoring (part 1), to-do 3.
- [ ] **Decide which equivalent wording leads** (row 5; owner decision). The static site shows the shortest wording that clears 0.90; the page asks for the best-argued. Either rank equivalent wordings by their own truth score first and length second in `brief()` and `render_site.py:154`, or keep succinctness and say so here; it changes what a page is called, not any score.

## Topic Drift

Source: PBWorks export, Drive file 1lVl6eqItEGawUeY5Ua0m-qIVoB4uxvVz (2026-03-12T02:51:22Z). Last edited: page stamp 2025-07-13 (Mike).

The export is the topic template for "Topic Drift" (definition "Undermined Logical Progression"), with One Page Per
Topic typed into three Spectrum 1 cells and "Grouping and ranking similar ways of saying the same thing and linking
all the unique pro/con arguments and evidence" into two.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Topic template sections, and matching beliefs by their three spectrum positions | Partly implemented | same as Scattered Arguments, rows 1-3 | As there. |
| 2 | "One page per topic" as the answer to drift | Implemented | same as Duplication Scores (part 1), row 8 | One page per claim and per topic. |
| 3 | "Grouping and ranking similar ways of saying the same thing and linking all the unique pro/con arguments and evidence" | Implemented | same as Redundant Debunking (part 1), row 2 | Wordings listed under one page, ranked by length, with the page's own reasons and findings beneath. |
| 4 | Off-topic contributions do not pull a page's score (the page's subject, and its "linking" related view) | Implemented | `score_reference.py:161-174`; `render_site.py:829` | Every row is multiplied by its linkage, an argued page that starts at DEFLINK = 1 and drops as people show the row does not bear on the claim, so an argued-down tangent contributes little and folds below the shown rows. |

The live page adds that "every contribution [is] scored for relevance, so wandering off-topic stops paying"; that is
row 4, and is the one promise of the live text the export also carries (through its "linking" related view).

To do: Scattered Arguments, to-dos 1 and 2.

## strong to weak

Source: PBWorks export, Drive file 1wAkjroRq9_tFw6pTs1CFMkBM5ypEtzZh (2026-03-12T03:34:58Z). Last edited: page stamp 2026-02-27 (Mike).

The export is the belief template "The Strong-to-Weak Spectrum: Separating Valid Concerns from Extreme Claims", empty
except one reason each side: direction ("What side are you on?") and strength ("How much are you claiming? ... How
much it asserts, and therefore how much evidence it requires to be defensible").

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Belief template sections | Partly implemented | same as ReasonRank (b1-core-scoring-1), rows 1-19 | As there. |
| 2 | Direction ("What side are you on? ... Pro vs. con") is a separate axis from strength | Implemented (checked) (corrected) | `render_site.py:2388,2427`; `grouping.html#direction`, `#strength` | Direction (-100 to +100) and Claim Strength (four bands) are separate typed fields and separate tables on every topic page. |
| 3 | Strength is "how much it asserts", in bands | Implemented (checked) (corrected) | `render_site.py:2231-2234,2427-2440` | Modest (20%), Moderate (50%), Strong (80%), Total (100%), with telltale words, typed per belief; the export's Weak and Extreme names are the retired ones (`tools/check_templates.py:12,28`). |
| 4 | "... and therefore how much evidence it requires to be defensible": a stronger claim needs more evidence to score as well | App only (checked) (corrected) | `src/core/scoring/claim-strength.ts:16-23,169-173`; `src/features/belief-analysis/data/fetch-belief.ts:473`; `render_site.py:4795-4797` | The app multiplies a belief's score by 1 - 0.75 x claimStrength (weak 0.85, moderate 0.625, strong 0.40, extreme 0.25), explained at `/algorithms/strong-to-weak`. The static site types the band and says "no number reads it", so a Total claim and a Modest one face the same bar. |
| 5 | Similar Beliefs, more extreme and more moderate versions | Implemented | same as ReasonRank, row 16 | Each variant has its own page and score. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Template gaps carried from ReasonRank** (row 1; work). Same to-dos as b1-core-scoring-1 ReasonRank rows 11, 14 and 17.
- [ ] **Decide whether claim strength raises the bar** (row 4; owner decision). The two engines disagree: the app discounts bold claims by a fixed multiplier, the static site lets strength move nothing. Following the owner's October direction (publish a rule beside the current one and compare), print the app's burden-adjusted figure as a labelled line beside the truth score on static belief pages (`render_site.py` scorecard, read by no score), compare on real pages, then adopt or drop it in both.

## positive to negative

Source: PBWorks export, Drive file 1RoMxhxtajaxvqepHJeZztA7qMzOAk7k8 (2026-03-12T03:34:24Z). Last edited: page stamp 2026-02-27 (Mike).

The export is the belief template "The Positive-to-Negative Spectrum: Why Every Topic Needs a Full Debate Landscape",
topic "arguments scatter > Belief Equivalency Scores", with every cell empty.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Belief template sections | Partly implemented | same as ReasonRank (b1-core-scoring-1), rows 1-19 | As there. |
| 2 | "Every Topic Needs a Full Debate Landscape" from -100% to +100% | Implemented (checked) (corrected) | `render_site.py:2388-2423`; `grouping.html#direction` | Every topic that takes sides prints all five bands, filled from its beliefs' typed positions, each with its strongest reason and Belief Score. A subject with no `axis` (history, music) gets no landscape by design: it is a directory. |
| 3 | "Belief Positivity Towards Topic" on each belief | Implemented | same as ReasonRank, row 18 | Typed, -100 to +100, read by no score. |

The live page adds that equivalence matching uses the spectrum position as its first filter; the export does not
say so, and the static site does not do it (same as Redundancy Scoring, part 1, row 5).

To do: none beyond those under ReasonRank. Row 2's exception for subjects follows the `axis` rule in CLAUDE.md (typed
only for a topic people take a side on as a whole), so it needs no change.

## Belief Sorting

Source: PBWorks export, Drive file 1vt54zJFmcfeIRtOHnj92l_5PHeOZ8HZj (2026-03-12T03:23:03Z). Last edited: page stamp 2025-11-28 (Mike).

The export is the belief template "How the ISE Organizes Beliefs: Topics, Synonyms, Strength, and Positivity" (topic
"linkage scores > ReasonRank"), empty except one compromise cell. Its title names four organizing axes.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Belief template sections | Partly implemented | same as ReasonRank (b1-core-scoring-1), rows 1-19 | As there. |
| 2 | Beliefs organized by topic | Implemented | same as Duplication Scores (part 1), row 7 | One topic per belief; topics nest, at most 3 levels today. |
| 3 | Beliefs organized by synonyms | Partly implemented | same as Redundancy Scoring (part 1), row 2; same as Duplication Scores (part 1), row 6 | Argued equivalence pages group wordings (3 today, none argued off 0.50); near copies at entry become votes; paraphrases are flagged or missed, never grouped automatically. |
| 4 | Beliefs organized by strength | Implemented | same as strong to weak, row 3 | Four typed bands, shown on topic pages. |
| 5 | Beliefs organized by positivity | Implemented | same as Repetition Without Progress, row 4 | Typed -100 to +100, five bands on topic pages. |
| 6 | General to Specific "helps us avoid repeating debates, trace disagreements to their root" | Implemented | same as ReasonRank, row 15; `render_site.py:2359` | Upstream and Downstream on the belief page; the topic page's general-to-specific tree. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Template gaps carried from ReasonRank** (row 1; work). Same to-dos as b1-core-scoring-1 ReasonRank rows 11, 14 and 17.
- [ ] **Group restatements into one entry** (row 3; work). Same as Redundancy Scoring (part 1), to-do 2.

## Beliefs_on_topic_organized_by_Spectrum_Positions

Source: PBWorks export, Drive file 13hCzS1WkcqjGIKEArXrv1Oeh9soAXe_J (2026-03-12T03:23:04Z). Last edited: page stamp 2026-03-08 (Mike).

The export is a hybrid: the belief template with the topic template's Claim Magnitude rows pasted into Reasons to
Agree, Evidence Ledger placeholders into Reasons to Disagree, and the assumption bands into the Conflict Resolution
table, under the H1 "Belief: Home > Topics > [Category] > [Topic Name]".

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | The beliefs on a topic organized by their spectrum positions (the page's name) | Implemented (checked) (corrected) | `render_site.py:2388-2442`; `t/*.html` | Each topic page that takes sides places every belief filed under it by direction band, strength band and rung, each with its strongest reason and Belief Score. |
| 2 | Claim Magnitude bands Weak 20%, Moderate 50%, Strong 80%, Extreme 100% with pro and anti examples | Replaced by another mechanism | same as truth (b1-core-scoring-1), row 5 | Same percentages, renamed Modest and Total. |
| 3 | Assumption stack per position band (-100% to -50% ... ), general to specific | Implemented | same as truth, row 9 | "Assumption Stack Behind Each Position" on the topic page. |
| 4 | Evidence placeholders with a quality percentage "(Peer Reviewed)", "(Meta-analysis)" | Replaced by another mechanism | same as ReasonRank (b1-core-scoring-1), row 6 | A finding's start comes from its source type, replications and agreement, not a typed percentage. |
| 5 | Belief template sections | Partly implemented | same as ReasonRank, rows 1-19 | As there. |

The export misplaces topic content inside belief sections (strength bands as reasons to agree, evidence as reasons to
disagree), which as a belief page breaks Rules 3 and 4 (atomic propositions; arguments are not evidence); the static
site keeps the two templates apart (`templates/belief-analysis-template.html`, `templates/topic-template.html`), so
this is a content fault in the export, not a site gap.

To do: those under ReasonRank, and the topic template gaps under Scattered Arguments, to-do 1.

## beliefs grouped and eventually sorted along the the positivity continuum

Source: PBWorks export, Drive file 1fw_UEgH3C90grJ73Maxe5iPb0D0VucZg (2026-03-12T02:31:24Z). Last edited: page stamp 2026-02-09 (Mike).

The export is a prose page ("Stop Fighting Extremes. Start Mapping Reality."), not a template, so its promises are
audited one by one.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Map beliefs numerically along a spectrum from -100% to +100%"; "Every topic gets organized along a continuum" | Implemented | same as Repetition Without Progress, row 4 | Typed position on each belief; every topic that takes sides prints the five bands. Subjects with no `axis` get none, by the CLAUDE.md rule. |
| 2 | "0%: Neutral or status quo"; "-100%: The most extreme negative position imaginable" | Implemented (checked) (corrected) | `render_site.py:2230,2392-2393` | Bands are Strongly Oppose to Strongly Support with 0 as Neutral/Nuanced, and each topic's `axis` says what positive means (Immigration: "favors more immigration; negative favors less, down to halting it"). |
| 3 | Example continuums: immigration, guns, climate, healthcare, economic policy, free speech, abortion | Partly implemented (checked) | `content/topics.csv` (`axis`); `t/immigration.html` | 23 topics take sides (recounted), including Immigration, Taxes, The U.S. economy, Climate outcomes and Press Freedom; there is no gun, abortion or healthcare-policy continuum (Health Insurance has no `axis`). |
| 4 | "Most Americans cluster between -30% and +40%"; "Reveals Common Ground: 70% of people between ..." | Not implemented | searched `cluster`, `distribution`, `holders` in `render_site.py`; `prisma/schema.prisma` (`DebatePosition`) | Positions belong to beliefs, not to people: no page records where readers stand or shows how many sit in each band. Votes are per claim (`content/votes.csv`), not a position on the axis. |
| 5 | "Tracks Position Evolution" and "Version History: Track how your position evolved numerically"; "Learning is measurable" | Not implemented | `render_site.py:3780` (user pages); same as Repetition Without Progress, row 21 | A contributor page lists the rows a person added and the votes they cast; no person has a position, so none can be tracked over time. |
| 6 | "Enables Nuanced Sorting": sort beliefs by Positivity, Strength ("How well-evidenced?") and Specificity | App only (checked) | `src/app/beliefs/page.tsx:6-15,47-83` | The app's belief index has a sort control (valence, specificity, intensity, grounding). The static site fixes the order: a topic page groups by direction band and ranks by Belief Score within it; `lists.html` ranks by score. No reader-chosen sort. |
| 7 | "Side-by-Side Comparison: See positions at -30%, -20%, -10% together" | Partly implemented (checked) (corrected) | `render_site.py:2270-2271,2395-2415` | Beliefs in one band (cut at 25 and 75 either side) sit in one row, and `belief_cell` prints only the linked wording, not the typed number, so -30 and -10 look alike; the number is on each belief page. |
| 8 | "Belief Subpages: Specific positions ... with dedicated argument space" | Implemented | same as ReasonRank (b1-core-scoring-1), row 1 | Every belief has its own page with reasons both ways. |
| 9 | Evidence, cost-benefit, stakeholder interests and assumptions for each position ("What data justifies your position at -30% vs. -40%?") | Implemented | `render_site.py:845,916,962,2395`; same as ReasonRank, rows 7-11 | Each belief, wherever it sits, carries its own evidence ledger, costs and benefits, interests and assumptions; the topic page adds the Assumption Stack per band. |
| 10 | "Dynamic Scoring: Positions shift as new evidence emerges" | Refused by design (checked) (corrected) | `render_site.py:4781-4784` (`grouping.html#direction`) | Scores move with evidence at every build; the position does not, because it is a typed label saying which way a belief points, and "no number on the site reads it". |
| 11 | "Truth Integration: Combine spectrum position with argument quality" | Implemented (checked) (corrected) | `render_site.py:2388-2391,2412-2415` | Each band lists its beliefs with their strongest reason and Belief Score side by side, and says "A claim can sit at +100% and still score badly." |
| 12 | "Peer review catches strawman attempts" | Implemented (checked) (corrected) | `tools/static-site/vocab.py:427`; `intake.py:15-19` | "Straw man" is a kind of post anyone can file against a row; it opens a question argued on that row, and every submission is a pull request the maintainer reviews. |
| 13 | "Recognition for contributors who clarify spectrum positions" | Partly implemented | `render_site.py:368-371,3780` | Every row credits its `added_by` and every contributor has a page under `u/`; nothing singles out work on positions. |
| 14 | "Expert input on calibrating the scale for specialized topics" | Partly implemented | `content/topics.csv` (`axis`) | Each sided topic types what positive means; nobody calibrates where the band edges fall, and the bands are fixed for every topic. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Add the missing example continuums** (row 3; work). Give gun policy, abortion and health-care policy their own sided topics in `content/topics.csv` with an `axis`, or add `axis` to Health Insurance, and file at least one belief per band.
- [ ] **Let readers place themselves on a topic's axis** (rows 4, 5; owner decision). A per-person position (for example a `position` column on `content/votes.csv`, keyed by topic and login) would let a topic page show how many people sit in each band and a contributor page show how their position moved. It never feeds a score, but it publishes a new kind of number about people.
- [ ] **Offer reader-chosen sorting on static lists** (row 6; work). Add a small script to `all.html` and topic pages that re-sorts rows by position, strength band, rung or Belief Score from data attributes the builder writes.
- [ ] **Print each belief's position on the topic page** (row 7; work). Append the typed number (for example "-30") after each belief in Continuum 1 (`belief_cell`, `render_site.py:2270`), so beliefs within a band can be compared.
- [ ] **Credit position work** (rows 13, 14; work). On contributor pages, count rows added in the `direction`, `strength` and `rung` sections separately; let a topic row note who set its `axis`.

## continuums

Source: PBWorks export, Drive file 1oJjRlUIAq-ue-cXtEHXdV5QqGQp7WoqJ (2026-03-12T02:31:24Z). Last edited: page stamp 2026-02-22 (Mike).

The export is an older, empty topic template with two spectrums (Debate Landscape, Abstraction Ladder) instead of four.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Topic template sections (metrics, assumptions per band, abstraction ladder, values, common ground, evidence ledger, media, related topics) | Partly implemented | same as truth (b1-core-scoring-1), rows 2-17 | As there. |
| 2 | Spectrum 1 table with a "Truth Score" column and a "Media" link per position | Partly implemented (checked) (corrected) | `render_site.py:2394`; `prisma/schema.prisma:1913` (`DebatePosition.mediaUrl`) | The static table has Position, Core Belief, Top Underlying Argument and Belief Score; no Media column (media sit in their own section). The app's `DebatePosition` stores a `mediaUrl` per position. |
| 3 | "Key Insight: ... 'Most disagreements about X are really disagreements about Y'" above the assumption bands | Not implemented (checked) (corrected) | `render_site.py:2478-2481`; searched `key insight`, `divid`, `core assumption` in `render_site.py` | The Assumption Stack prints each band's assumptions under a fixed caption; no typed line names the one assumption that divides the sides. "Key Insight" appears only as a Media column (`render_site.py:2299`). `templates/topic-template.html:38-39` forbids only a fixed box that reads the same on every topic, so a typed per-topic crux is still open work. |
| 4 | Media "sorted by their bias (positivity) and informational value" | Partly implemented | same as truth, row 15 | Media listed with a typed positivity, not sorted by it. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Topic template gaps** (rows 1, 4; work). Same as Scattered Arguments, to-do 1.
- [ ] **Link a position's media from the landscape** (row 2; work). In Continuum 1, add a small link after each belief to its Media Resources section when it has any; no new column needed.
- [ ] **Print the dividing assumption** (row 3; work). Add a `crux` field to a topic row in `content/topics.csv` and print it as "Key insight" above the Assumption Stack at `render_site.py:2478`, left out when empty.

## General Belief

Source: PBWorks export, Drive file 1dlAAHfj2nUkUEDy7AqcSn8zOsVawUyX9 (2026-03-12T02:50:58Z). Last edited: page stamp 2025-06-08 (Mike).

The export is the four-spectrum topic template for "General Belief" (breadcrumb "combine similar beliefs > General
Belief", parent "combine similar beliefs"), with placeholders everywhere and a definition cut off mid-sentence ("To do
this well, we need to be able to:").

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Topic template sections, and matching beliefs by their three spectrum positions | Partly implemented | same as Scattered Arguments, rows 1-3 | As there. |
| 2 | A general belief gathers the more specific beliefs that combine under it (the page's place under "combine similar beliefs") | Implemented | same as ReasonRank (b1-core-scoring-1), row 15; `render_site.py:2359` | Upstream and Downstream on each belief page, and the topic page's general-to-specific tree, link a general belief to the specific ones beneath it. |

To do: Scattered Arguments, to-dos 1 and 2.
