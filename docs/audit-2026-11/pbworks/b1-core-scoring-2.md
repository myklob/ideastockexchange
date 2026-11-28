# b1-core-scoring-2: PBWorks export audit (pages 09 to 16)

All eight pages were found in the export. Six of the eight March 2026 exports are the blank page templates (topic or belief) with only a title and, for some, a one-line definition filled in; the substantive prose on the live pages (Pirsig media analysis, Confidence Interval requirements, Logic Analysis "Why" list, logical arguments list, Bad Logic fallacy voting) is not in the export and is ignored per the brief. Template promises that recur are audited in full the first time (page 09 for the topic template, page 10 for the belief template) and cited by row number after that.

## Zen, Motorcycle Maintenance, and the Engineering of ReasonRank

Source: PBWorks export, Drive file 1XhssbhpEln1WBbIpAg6E4R9OOFgTjNY9 (2026-03-12T02:51:27Z). Last edited: export header time=1771091702 (2026-02-14).

The export is the topic template with one filled cell, the Definition (Pirsig: Quality is experienced before it is defined). The site has no topic or page on Pirsig or this book (searched `content/topics.csv`, `content/pages.csv` and the built `site/` for "Pirsig" and "Motorcycle": no hits). The rows below are the template's promises about what a topic page shows, checked against the built topic pages.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A topic page on this subject ("Topic: Zen, Motorcycle Maintenance, and the Engineering of ReasonRank") | Not implemented | `content/topics.csv`; `site/t/` | No topic row and no claim page for it. The nearest page is the methodology page `method.html`, which does not mention Pirsig. |
| 2 | "Definition" and "Scope" lines at the top of a topic | Implemented | `render_site.py:2194`; `content/topics.csv` columns `definition`, `scope` | Every topic page prints its definition and scope when the topics table has them. |
| 3 | "Topic Metrics: Importance 0-100, Evidence Depth, Controversy Rating 0-100" | Partly implemented | `render_site.py:2289-2291`; `t/taxes.html` | Evidence Depth (count of findings, how many typed) and Controversy (share of beliefs with scored weight on both sides) are computed and shown. No topic Importance score is computed or shown. |
| 4 | "Spectrum 1: The Debate Landscape" table at -100, -50, 0, +50, +100 with Belief Score | Implemented | `render_site.py:2305-2311`; `t/taxes.html` | Continuum 1 table with the same four columns, filled from `direction` rows or from beliefs beneath, for topics that have an `axis`. A topic nobody takes sides on shows no continuum, by design (CLAUDE.md, topics). |
| 5 | "Spectrum 2: Claim Magnitude" with bands Weak 20%, Moderate 50%, Strong 80%, Extreme 100% | Replaced by another mechanism | `render_site.py:2141-2144`, `2344`; `tools/check_templates.py:10-16` | Bands are Modest, Moderate, Strong, Total with no percentages. The template checker fails any template that brings back Weak or Extreme, so the export's labels are retired vocabulary. |
| 6 | "Spectrum 3: Civic Engagement Level", four levels Preference to Civil Disobedience, pro and anti examples | Replaced by another mechanism | `render_site.py:2444`; `tools/check_templates.py:13-15` | Shown as "The Engagement Landscape" section (levels 1 to 4 from `engagement` rows), deliberately not a continuum, because "a continuum describes the belief and engagement describes the believer". |
| 7 | "Foundational Assumptions: What You Must Believe at Each Position", five position bands, ordered general to specific | Implemented | `render_site.py:2395-2396`; `ise_tables.py:66` | "Assumption Stack Behind Each Position" from `stack` rows (oppose, mixed, support; worldview, political, causal, specific). Three bands rather than five. |
| 8 | "Spectrum 4: The Abstraction Ladder (General to Specific)" | Implemented | `render_site.py:2359`; `ise_tables.py:65` | Continuum 3, General to Specific with branching subcategories, from `rung` rows. |
| 9 | "Core Values Conflict": advertised values and what critics say the actual motivation is, each side | Implemented | `render_site.py:2424`; `ise_tables.py:67` | Filled from `topic_values` rows (advertised; critics). |
| 10 | "Common Ground and Compromise" | Implemented | `render_site.py:2459`; `ise_tables.py:69` | Shared, conflict and compromise rows. |
| 11 | "The Evidence Ledger" with a Quality percentage per study | Partly implemented | `render_site.py:2478` | Shows the highest-impact findings from the beliefs beneath with their truth; there is no separate "Quality %" per study. A finding's source quality sets its starting truth (`evidence.py`), it is not printed as a quality column. |
| 12 | "Best Objective Criteria", sorted by a community-assigned Criteria Score, with Validity, Reliability, Linkage, Importance | Partly implemented | `render_site.py:2495`; `ise_tables.py:70` | Columns exist. Validity, Reliability, Linkage and Importance are typed labels (High, Med), not scores, and the Criteria Score is the criterion page's truth only when one exists. Not "community-assigned". |
| 13 | "Best Media and Resources": Title, Medium, Bias/Tone, Positivity, Magnitude, Escalation, Key Insight, "sorted by positivity score and informational value" | Partly implemented | `render_site.py:2213-2221`; `t/taxes.html` | Columns exist, filled from `topic_media` typed extras; the list is sorted by how much each work moved its pages, not by positivity. |
| 14 | "Related Topics": Parents, Children, Siblings, Opposing | Implemented | `render_site.py:2228`; `ise_tables.py:72` | Parent from the topics table, the other three from `related` rows. |
| 15 | "Contribute": contact to add beliefs, arguments, evidence, criteria | Replaced by another mechanism | `render_site.py:1649`; `contribute.js` | A form under every table opens a prefilled GitHub issue; `intake.py` turns it into a vote or a pull request. No contact page on the static site. |

The live page is a different document (a media analysis of Pirsig's book with Quality, Impact and Epistemic Impact scores); the export holds only the topic template.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Decide whether Pirsig gets a page** (row 1; work). Neither a topic nor a media page exists. The live page is a media analysis; a `content/pages.csv` row of kind media with its belief rows would carry it, or record that the export's template stub is not meant to be published.
- [ ] **Show a topic Importance figure or drop it from the template** (row 3; owner decision). Topic metrics print Evidence Depth and Controversy only. Computing a topic importance means defining it (for example the largest belief importance beneath); touches `render_site.py:2289` and `templates/topic-template.html`.
- [ ] **Print a source quality on the topic Evidence Ledger** (row 11; work). `evidence.prior()` already gives each finding a starting point from its tier; printing it as a Quality column next to each finding at `render_site.py:2478` closes the gap.
- [ ] **Say the criterion labels are typed** (row 12; work). The criteria table reads like scores; a caption at `render_site.py:2495` saying Validity to Importance are typed labels, and the score is the criterion page's truth, matches what the belief page already says.
- [ ] **Media sort order** (row 13; owner decision). The template sorts by positivity and informational value; the site sorts by impact on pages. Pick one and make the template and `render_site.py:2213` agree.

## Scores

Source: PBWorks export, Drive file 13qZbDPh0XNmKLxxGqoTBtA0MhduimYJo (2026-03-12T03:28:41Z). Last edited: export header time=1772204968 (2026-02-27).

The export is the blank belief template titled "Belief: ReasonRank : Algorithms and the Promotion of Good Ideas", every cell empty; the text returned stops inside "Similar Beliefs". (The live "Scores" page carries the ReasonRank prose that the export files under "algorithms", audited as page 11.) Rows are the belief template's promises, checked against a complete built belief page, `site/p/barring-members-congress-president.html`.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A belief page titled "ReasonRank: Algorithms and the Promotion of Good Ideas" | Replaced by another mechanism | `method.py`; `site/method.html` | Not a belief page. How scores work is explained on the methodology page, which is not itself argued with pro and con rows. |
| 2 | Metadata: "Topic", "Topic IDs: Dewey", "Belief Positivity Towards Topic -100% to +100%" | Partly implemented | `render_site.py:724-727` | Topic and a typed position on the topic's axis are printed ("typed, not scored"). No Dewey number on the static site (searched `tools/` for "dewey": none). The Next.js belief page has a Dewey slot (`src/app/beliefs/[slug]/page.tsx:129-147`). |
| 3 | "Argument Trees: each reason is a belief with its own page. Scoring is recursive based on truth, linkage, and importance" | Implemented | `score_reference.py:160-174`; `render_site.py:825` | Every reason links its own page; a row is sign x (2 x Truth - 1) x Conf x Link x Imp x Uniq, recursively. Two more factors (confidence, uniqueness) than the template names. |
| 4 | Reasons table columns "Argument Score", "Linkage Score", "Impact" | Refused by design | `tools/check_templates.py:10,27`; `render_site.py:586-587` | "Argument Score" is retired vocabulary the template checker rejects; columns are Truth, Conf, Link, Imp, Uniq, Score (the row's signed contribution, which is the template's Impact). |
| 5 | "Total Pro" and "Total Con" rows | Implemented | `p/barring-members-congress-president.html` (`class="tot"` line) | Printed under the reasons as "Weight for 0.02 · weight against 0.00 · net +0.01". |
| 6 | "All claims need evidence ... all evidence is evaluated for its truth, quality and relevance"; evidence tables with Evidence Score, Linkage Score, Type (T1), Contributing Amount | Implemented | `render_site.py:607`, `845`; `evidence.py` | Evidence Ledger, supporting and weakening, with Starts at (source tier and replication), Truth, Link and Score (contribution). "Evidence Score" as a column name is retired (`check_templates.py:27`); the wiki EVS is printed for comparison and read by nothing. |
| 7 | "Objective Criteria" section | Implemented | `render_site.py:884-896` | Criteria with score, validity, reliability, linkage, importance and the reading each side predicts. The export's cells under this heading (If True, Value Supporters, Advertised, Actual) belong to motivations, which the site prints under Interests (row 8). |
| 8 | "Core Values Conflict": Supporters and their interests, Opponents and their interests, Shared, Conflicting | Implemented | `render_site.py:958-992` | "Interests, Not Positions": interests of each side with Validity x Drives, shared interests, best compromise, advertised versus actual motivations. |
| 9 | "Conflict Resolution Framework": Required to Accept, Required to Reject, Potential Benefits, Potential Costs | Implemented | `render_site.py:953`; CBA section | Required to accept and reject are printed; benefits and costs are a scored cost-benefit section with expected values. |
| 10 | "Best Compromise", "Obstacles for Supporters/Opponents", "Biases for Supporters/Opponents" | Implemented | `render_site.py:992-1009` | All three present as sub-tables under Interests. |
| 11 | "Media Resources": Supporting and Opposing, grouped Books, Articles, Podcasts, Movies, Songs | Partly implemented | `render_site.py:1030` | Supporting and opposing works with Type, Quality, Influence, Importance and Score; one list with a Type column, not grouped by medium, and no songs filed. |
| 12 | "General to Specific": upstream and downstream beliefs that support and oppose | Implemented | `render_site.py:1040` | Upstream and downstream, each two-sided. |
| 13 | "Similar Beliefs (Extreme and Moderate Versions)" | Implemented | `render_site.py:1049` | More extreme and more moderate wordings, each with its equivalence score. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Dewey number on static belief pages** (row 2; work). Add an optional `dewey` column to the topics or pages sheet and print it on the meta line at `render_site.py:724`; the app already has the slot.
- [ ] **Group media by medium** (row 11; work). The Type column exists; sub-headings by medium at `render_site.py:1030` would match the template without changing any score.

## algorithms

Source: PBWorks export, Drive file 1WPM6UishHmk5_wfrZ3ZyfVkNYCeKy94N (2026-03-12T02:31:06Z). Last edited: export header time=1771858332 (2026-02-23).

The export of "algorithms" is the ReasonRank overview ("ReasonRank: Algorithms and the Promotion of Good Ideas"). The live "algorithms" page is a different, later text ("The ISE Algorithms: A Complete Map") with the formula RR(A) = (1 - d) baseTruth + d f(pro - con), d = 0.85, and TruthScore = ProRank / (ProRank + ConRank); that formula is not in the export and is ignored here.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "ReasonRank ... applies the same logic as PageRank ... an idea earns its score from the quality of reasons supporting it" | Implemented | `score_reference.py:160-174`; `reasonrank.py:1-12` | The score is the recursive signed sum over rows. `reasonrank.py` adds the PageRank part proper (how much of the corpus rests on a claim) and changes no truth score. |
| 2 | "Truth Scores ... combine two independent checks: whether the logic holds (Logical Validity) and whether the facts check out (Verification)" | App only | `src/core/scoring/all-scores.ts:255-345`; `method.py:231-232` | The app computes Truth = (Logical Validity + Verification) / 2 and shows it on the belief page (`fetch-belief.ts:381`). The static site computes one truth from reasons and evidence together and its method page lists the split as "not computed". |
| 3 | "Linkage Scores test the connection between evidence and conclusion" | Implemented | `score_reference.py:172`; `evidence.FACTOR_START` | Every row multiplies by its linkage page's truth, DEFLINK 1 until argued, as the owner directed (start trusting, argue down). |
| 4 | "Importance Scores separate truth from relevance ... a mountain of minor correct points can [not] bury one decisive counterargument" | Implemented | `score_reference.py:173`; `render_site.py:1285` | Every row multiplies by importance (DEFIMP 0.5 until argued; an importance page is the largest Validity x Bears among its interests). |
| 5 | "Evidence Scores ... using a tiered quality framework" | Implemented | `evidence.py:1`; `method.py:97` | Eighteen evidence tiers with replication count and agreement set where a finding's page starts. |
| 6 | "Cost or Benefit Likelihood Scores ... the probability that a projected cost or benefit will actually occur, based on the strength of the argument trees debating it" | Implemented | `score_reference.py` (README rule "cost or benefit = magnitude x the claim's truth"); `method.py:185` | Likelihood is the truth score of the cost or benefit's own page, argued like any claim. The wiki's competing estimates with an interval are not computed (method page says so). |
| 7 | "Objective Criteria Scores measure performance against standards ... both sides can agree to in advance" | Partly implemented | `render_site.py:884-893` | Criteria are listed with the reading each side predicts and, where the criterion has a page, its truth. Its validity, reliability, linkage and importance are typed labels, not computed scores. |
| 8 | "Confidence Stability Scores track how settled a score is as new arguments arrive ... a score that bounces around" | Partly implemented | `confidence.py:1-40`; `method.py:243` | Confidence is computed from structure (grounding, two-sidedness, scrutiny, breadth, depth, sourcing, testability) and gates each row. Stability over time (score variance, behaviour) has weight 0 because the tables keep no history. The app's stability score uses pro/con strength and count, also not history (`all-scores.ts:509`). |
| 9 | "Media Truth Scores and Media Genre and Style Scores flag when a source is editorializing, sensationalizing, or misleading" | App only | `src/core/scoring/media-truth.ts:14-19`; `site/media.html` | The app has a media truth score with a genre prior. The static site ranks works by how much they moved pages and argues quality on each work's page; no genre or style score (searched `render_site.py` for "genre": none). |
| 10 | "Topic Overlap Scores prevent the same basic point from inflating a score just because ten people said it slightly differently" | Partly implemented | `README.md` (guarantees, "Two different claims that say nearly the same thing still count twice"); `test_similarity.py:91` | A claim listed twice on a page counts once, and a uniqueness page can discount an overlap once argued. A computed similarity only flags the pair and moves nothing, by design, so near-duplicates count twice until someone argues the overlap. |
| 11 | Topic overlap "also powers the Related Pages feature, surfacing the highest-scoring pages on adjacent topics" | Partly implemented | `render_site.py:1066` | "Related Beliefs" lists the other beliefs under the same topic; not ranked by score, not drawn from adjacent topics, not driven by an overlap score. |
| 12 | "Belief Equivalency Scores identify when two differently-worded beliefs are making the same underlying claim, so the platform can link them and surface the better-argued version" | Implemented | `render_site.py:1216`; `similarity.py`; `contribute.js` | "Ways of Saying the Same Thing" with each wording's equivalence page truth; the duplicate detector flags pairs; a duplicate submission becomes a vote for the existing claim. |
| 13 | "All of these feed upward ... When any foundation shifts, every conclusion built on it updates automatically" | Implemented | `score_reference.py:145-174`; `README.md` (no stored scores) | Every number is computed on build from the two tables, so a changed premise moves every page above it on the next build. |
| 14 | "A claim backed by a debunked study, a weak analogy, and a logical fallacy accumulates three separate score penalties" | Partly implemented | `score_reference.py:162-166`; `fallacy.py:1-15`; `test_fallacy.py:41` | A finding argued false scores below zero through 2 x Truth - 1, and a weak analogy argued down lowers the row's linkage. A fallacy flag deliberately moves nothing until the accusation is argued (owner's October 2026 direction), so there is no automatic penalty. |
| 15 | "The reasoning is visible. Anyone can challenge the scoring. No black box" | Implemented | `render_site.py:1813-1818` (a form under every table); "What the numbers are made of" section on each belief page; `method.html` | Every factor is a column; unargued constants are greyed; every row has an "argue about this row" link and every table a form. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Publish a logic-and-verification split beside the static truth score** (row 2; owner decision). The owner prefers publishing a rule beside the current one and comparing. The app's rule (`all-scores.ts:268`) could be printed on static belief pages as a second readout that moves nothing, the way `tally.py` is.
- [ ] **Media genre or style factor on the static site** (row 9; owner decision). Adding a genre prior changes where a work's page starts, so it is a rule change. The smallest step is to print the work's genre on `media.html` without scoring it.
- [ ] **Related Beliefs by score and neighbouring topic** (row 11; work). Sort the Related Beliefs list by truth or impact and add the top belief from each sibling topic; `render_site.py:1066`.
- [ ] **Stability over time** (row 8; work). Needs a history the two tables do not keep. Recording each build's scores in `data/` and computing their variance would feed the zero-weighted BEHAVIOURAL slot in `confidence.py`.
- [ ] **Say on the page that a fallacy flag is not a penalty** (row 14; work). The export promises an automatic penalty; `method.html` already refuses it. A line on the fallacy flag itself ("argue it below; a flag moves nothing") closes the mismatch without a rule change.

## Scoring Problem

Source: PBWorks export, Drive file 17boKAY2uyyBrPybPTsfktp1ASShbH-0h (2026-03-12T02:51:17Z). Last edited: export header time=1771857401 (2026-02-23).

The export is the topic template (breadcrumb "Scores > Scoring Problem") with the Definition filled ("the absence of a scoring system for beliefs based on argument strength is ... a catastrophic failure ... Here's why") and Related Topics parent "Scores". The numbered reasons that follow "Here's why" on the live page are not in the export. Template rows 2 to 15 are as audited under page 09 and not repeated.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A topic page "Scoring Problem" filed under a parent topic "Scores" | Not implemented | `content/topics.csv`; `site/t/` | Neither topic exists (searched topics.csv for "scor"). The argument for scoring is made in prose on `about.html` and `method.html`, not as an argued topic. |
| 2 | A scoring system "for beliefs based on argument strength" (the remedy the definition implies) | Implemented | `score_reference.py:160-174`; every `p/*.html` | Every belief carries a computed truth score from its argued reasons and evidence. |
| 3 | Topic template sections (metrics, continua, assumptions, values, common ground, evidence, criteria, media, related, contribute) | Partly implemented | page 09 rows 2 to 15 | As page 09: Importance metric missing, Weak/Extreme bands and the engagement continuum replaced, evidence quality and media sort differ. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **File the methodology topics or say they are not topics** (row 1; work). "Scores", "Scoring Problem", "Logic Analysis" and the Pirsig page are method pages in the export's topic template. Either add a topic row whose beliefs argue them, or note in `method.py` that methodology is explained rather than argued.

## Confidence Interval

Source: PBWorks export, Drive file 1fkXhc0vXK5azUxV7nJbd1xfwUT_YW5w1 (2026-03-12T03:23:34Z). Last edited: export header time=1764438555 (2025-11-29).

The export is the blank belief template titled "Belief: Confidence Interval System - Technical Requirements for Developers"; every cell is empty and the text stops inside "Similar Beliefs". The live page's requirements (a 0 to 100 CI from reading time, verified readers, argument counts, stability, redundancy ratio, knowability, failed overturn attempts) are not in the export and are ignored per the brief. Belief template rows are as audited under page 10.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A "Confidence Interval System" for belief scores (the title) | Replaced by another mechanism | `confidence.py:1-40`; `sensitivity.py`; `score_reference.py` (mag_low, mag_high) | No interval is printed around a truth score. Confidence (0 to 1, how much of the work behind a score is done) gates each row; the sensitivity sweep shows which single input would change the answer; a cost or benefit range is carried where `mag_low`/`mag_high` are typed (all empty, open decision 3). |
| 2 | Belief template sections | Partly implemented | page 10 rows 2 to 13 | As page 10: no Dewey number, media not grouped by medium, retired Argument Score column refused. |

Difference that matters: the live page specifies behavioural inputs (reading time, verified readers) that `confidence.py` lists in `BEHAVIOURAL` at weight 0 because the tables hold no users; the export does not state them.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Decide whether a score gets a printed interval** (row 1; owner decision). The title promises an interval; the site prints a confidence and a sensitivity sweep instead. Printing a band (for example the sweep's low and high truth) beside each score would change what readers see, not any number.

## Logic Analysis

Source: PBWorks export, Drive file 1Ux8moJ_V5frUzm8u0lIqadt54NOlPCVZ (2026-03-12T02:51:06Z). Last edited: export header time=1762119762 (2025-11-02).

The export is the topic template (breadcrumb "Truth > Logic Analysis") with the Definition filled and the five Spectrum 1 cells holding claims about the score. Template rows are as audited under page 09.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "The logic analysis score is a specialized Truth metric that evaluates the logical validity of an argument's internal reasoning structure" | Replaced by another mechanism | `vocab.py:36`, `414-417`; `score_reference.py:172` | No separate logic score on the static site. A charge that a reason's inference fails (a named fallacy) is filed on the row's linkage page as a reason to disagree, so it lowers that row's linkage. The app computes a logicalValidityScore from fallacy penalties (`all-scores.ts:311`). |
| 2 | "It ranges from 0% to 100% and reflects the current relative performance of arguments supporting versus opposing the claim that the argument is logically sound" | Replaced by another mechanism | `score_reference.py:145-156`; `README.md` (page truth rule) | The linkage page's truth is exactly that shape: (POS + w x p0) / (POS + NEG + w) over the arguments for and against the connection, 0 to 1, starting at DEFLINK 1. The app's validity is the pro share of argument weight less fallacy penalties, not an argued soundness claim. |
| 3 | "When an argument's logic score changes, it affects all parent arguments that depend on it as a premise or assumption" | Implemented | `score_reference.py:160-174`; `README.md` ("page truth = min(argued, weakest load-bearing component)") | A lowered linkage lowers the row's contribution, and a load-bearing premise caps the conclusion above it. |
| 4 | "Similar to PageRank-inspired propagation in Linkage Scores, changes cascade through the network" | Implemented | `score_reference.py:145`; `reasonrank.py:1-12` | Scores are recomputed through the whole graph on every build; `reasonrank.py` measures how much rests on each claim. |
| 5 | "Truth - Integration of all validity metrics" | Partly implemented | `score_reference.py:160-174` | Truth integrates linkage, importance, uniqueness, confidence and evidence; no named logical validity metric is part of it on the static site. |
| 6 | A topic page "Logic Analysis" under "Truth" | Not implemented | `content/topics.csv`; `site/t/` | No such topic; see page 12 row 1. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Name the linkage page as the logic score** (rows 1, 2, 5; work). The static site already argues soundness on the linkage page; saying so on `method.html` (and on the linkage page heading) makes the export's "logic analysis score" findable. Touches `method.py:232`.
- [ ] **Reconcile the app's fallacy-penalty validity with the October direction** (row 2; owner decision). `all-scores.ts:268-311` deducts fallacy penalties directly, while the owner's direction is that a flag alone moves no score. Either the app's penalty must come from an argued accusation or be removed; either changes app truth scores.

## logical arguments

Source: PBWorks export, Drive file 1zW9b2WbmpODIpjIHeUVB4CBW39FH8lXg (2026-03-12T03:34:11Z). Last edited: export header time=1735762333 (2025-01-01).

The export is the blank belief template titled "Belief: Logical Arguments", every cell empty, the text stopping inside "Similar Beliefs". The live page's list (algorithmic scoring from separated columns, a site per issue, ranking the best arguments, Google Duel search metrics, community ratings) is not in the export. Belief template rows are as audited under page 10.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A belief page "Logical Arguments" | Not implemented | `content/pages.csv`; `site/p/` | No belief by that name. The idea it heads (reasons to agree and disagree in separate, scored, ranked columns) is how every belief page is built (`two_sided()` in `render_site.py`). |
| 2 | Belief template sections | Partly implemented | page 10 rows 2 to 13 | As page 10. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Leave or file the "Logical Arguments" belief** (row 1; work). It is an empty template in the export; filing it as a belief with its reasons from the live page is optional and touches only `content/pages.csv` and `content/edges.csv`.

## Bad Logic

Source: PBWorks export, Drive file 18DDu9ESMdN7QluJbosHFHrmeAn5WJYGR (2026-03-12T03:23:00Z). Last edited: export header time=1763950761 (2025-11-23).

The export is the belief template titled "Belief: Bad Logic used against Romney" with two cells filled in the reasons-to-agree table; everything else is blank and the text stops inside "Similar Beliefs".

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A belief page "Bad Logic used against Romney" | Not implemented | `content/*.csv` (searched "romney": no hits) | No such belief. |
| 2 | On a fallacy claim, readers can "Agree, citing reasons (e.g., showing the argument excludes reasonable alternatives)" | Implemented | `fallacy.py:1-15`; `render_site.py:1127-1143`; `p/philosophy-generally-makes-no.html` | A flagged reason gets a "Possible fallacy, Argue it" row linking a prefilled form for a reason saying it is the fallacy. Any reader can also file a fallacy accusation on a row's linkage page (`vocab.py:414-417`). |
| 3 | "Disagree, offering counter-reasons (e.g., explaining why only two options are logically possible in context)" | Implemented | `fallacy.py:12-14` | The same flag links a second form for a reason saying it is not the fallacy. |
| 4 | The fallacy claim's strength is scored from those agree and disagree reasons (filed in the scored Argument Trees table) | Implemented | `fallacy.py:14-15`; `test_fallacy.py:41` | What the argument concludes moves the claim's truth through the ordinary rules; the flag alone moves nothing. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Romney example** (row 1; work). Optional: file the false-dilemma example as a belief with its two rows if the owner wants the worked example published.

