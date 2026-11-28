# Batch b6-conflict-interests-cba-1: cost-benefit analysis, likelihood, interests, compromise, conflict resolution

Built site checked: `SCRATCH/site/` (fresh build). Paths are under `tools/static-site/` unless they start with `site/`, `src/` or `templates/`. `render_site.py` was being edited by another session while this ran; line numbers are from 2026-11-22 and each cite also names the function or heading text. Skeptic re-check 2026-11-28 against master 47f5535 and `SCRATCH/site-now/`: lines have shifted (for example ease of resolution is now `render_site.py:270`, Best compromise `:1025`, "No software settles a conflict" `:3564`, `InterestValiditySection.tsx:131`, `types.ts:596`); the formulas re-found there match the rows. Counts of rows come from `content/edges.csv` and `content/pages.csv` read today.

Most pages in this batch are, in the export, the unfilled topic template or the unfilled belief template with a handful of page-specific lines. The template layouts were audited in full in `out/b4-page-design-templates-1.md` (Page Design, Template, Topic_Template) and `out/tpl-belief-template.md`; rows below cover only what each page itself says, plus the template sections that belong to this batch's theme (costs and benefits, interests, compromise, obstacles, biases).

## cost-benefit analysis

Source: PBWorks export, Drive file 1PWkIpN4njJ1igvJU_l_Dzk1z-AOmp8gi (2026-03-12T03:33:24Z). Last edited: PBWorks save stamp time=1771857499 (2026-02-23), by Mike.

The export is the blank belief template headed "Belief: Automated Cost-Benefit Analysis (ACBA)", with no row filled in. The live page (crawled copy, 9 KB) carries the same template; nothing in it is missing from the export.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Potential Benefits" and "Potential Costs" tables on a belief page | Implemented (checked) | `render_site.py:914` (`cba_table`), `:932` ("What Acting On This Would Cost and Gain"); 91 built pages carry it | Benefits and Costs and risks tables, each row a claim with its own page, Estimate, Range, Likelihood and Expected value columns, ranked by expected value. 451 rows on 91 beliefs. |
| 2 | "Who gains:" and "Who loses:" under benefits and costs | Implemented | `render_site.py:924` (`who_label`), `:941` ("Who gains, who pays (by interest)") | Each row names the interest that gains or pays (411 of 451 rows do), and a table sums expected value by interest, never across units. |
| 3 | "Positive externalities:" and "Negative externalities:" prompts | Partly implemented (corrected) | `render_site.py:1831` (`FORMS['cba']` hint); `test_render.py:2225` | The add-a-cost-or-benefit form now prompts for them ("including effects on people outside the deal (externalities)"), and a test pins that hint. No column, label or row kind marks a filed cost or benefit as an externality, so the table cannot show which ones are. |
| 4 | "Required to Accept" and "Required to Reject" | Implemented | `render_site.py:910` (inside Logical Anatomy) | "Required to accept the belief" and "Required to reject the belief" sub-table, each row its own page, on 91 pages. |
| 5 | "Supporters & Their Interests", "Opponents & Their Interests", "Shared Interests", "Conflicting Interests" | Implemented | `render_site.py:958-986`; `site/interests.html` | Interests of each side scored Validity x Drives; Shared interests sub-table (72 rows); the conflicting pair is computed ("Primary conflict pair", `:983`, 116 pages) rather than listed. |
| 6 | "Best Compromise or Solution" ("How could we address both sides' core interests?") | Implemented | `render_site.py:989` | "Best compromise" sub-table with "Rests on" and "Why difficult"; 77 rows, on 23 built pages. Each compromise is a page whose truth feeds ease of resolution (`:266`). |
| 7 | "Obstacles for Supporters / Opponents" ("What prevents acknowledging costs?", "Incentives for extreme positions?") | Implemented | `render_site.py:1006` | "Obstacles to resolution", For supporters / For opponents; only 8 rows, on 4 pages. |
| 8 | "Biases for Supporters / Opponents" (confirmation bias, motivated reasoning, availability heuristic) | Implemented | `render_site.py:1009` | "Cognitive biases", Affecting supporters / Affecting opponents; 8 rows on 4 pages. A bias row is a claim argued like any other and moves no score. |
| 9 | "Argument Score", "Linkage Score", "Impact" columns and "Total Pro / Total Con" | Replaced by another mechanism | `out/tpl-belief-template.md` rows 18 to 22 | Truth, Conf, Link, Imp, Uniq and Score columns with a "Weight for · against · net" line; `tools/check_templates.py` retires "Argument Score" on purpose. |
| 10 | The page is itself a belief, "Automated Cost-Benefit Analysis", argued for and against | Not implemented (checked) | searched `content/pages.csv` for "cost-benefit", "automated cost": three linkage notes only | No belief page argues whether automated CBA works. The method is explained on `site/method.html#cba`, not argued. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Mark externalities on cost and benefit rows** (row 3; work). The form already prompts for them; add an optional `external` flag (Y when the gain or cost lands on people outside the decision) to the `cba` edge fields in `ise_tables.py` and print it under the row in `cba_table`. Moves no number.
- [ ] **File "Automated cost-benefit analysis gives better decisions than unaided judgment" as a belief** (row 10; work). Content only: a row in `content/pages.csv` with reasons both ways, so the method is argued on the site the way the export frames it.
- Row 9 is replaced on purpose (retired columns); no work.

## Cost or Benefit Likelihood Scores

Source: PBWorks export, Drive file 1EXL2DKQ0s8CiK_uiGkZPoTmC-aDiw4bX (2026-03-12T02:50:53Z). Last edited: PBWorks save stamp time=1771703096 (2026-02-21), by Mike.

The export is the topic template with its definition and the Spectrum 1 claim cells filled in; the rest is unfilled. The live page matches it.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A likelihood "is not a subjective guess, a slider, or a gut feeling. It is a nested belief that must earn its probability through structured reasoning" | Implemented (checked) | `render_site.py:277-279` (`ev`), `:932` | Likelihood is the truth score of the cost or benefit's own page; the author types no probability. |
| 2 | Adding "This project will save $1M" makes a second claim, "There is an X% chance", which "becomes a nested belief node with its own page" | Partly implemented | `content/edges.csv` (451 `cba` rows, every one with a claim page) | Every cost and benefit has its own page, but there is one page per row, holding both the amount and the likelihood. Only 32 of the 451 pages carry any row and none declares an evidence prior (`etype`), so 419 likelihoods read 0.50 unargued. |
| 3 | "Multiple competing estimates (e.g., '30%', '50-60%', '90%+') can coexist and compete for dominance" | App only (checked) | `site/method.html#cba` ("Not computed ... Here there is one estimate per row"); `src/core/scoring/scoring-engine.ts:671` (`determineActiveLikelihood`); `src/features/cost-benefit-analysis/components/LikelihoodPanel.tsx` | The app's `/cba/[id]` holds several argued probability estimates per line item, picks the one with the highest ReasonRank, and labels it emerging, contested or calibrated (gap over 0.2). The static site has one likelihood per row. |
| 4 | Linkage: "How strongly does this reasoning connect to this specific prediction?" ("twice the size = twice the cost" has low linkage) | Implemented | `render_site.py` Link column on every row; `evidence.FACTOR_START` | A reason on a cost or benefit page carries its own argued linkage page, starting at DEFLINK 1. |
| 5 | "Argument scores from sub-argument scores" | Implemented | `score_reference.py:237` (`_evaluate`) | A cost or benefit page's truth is computed from its own rows recursively, like any page. |

Not in the export but on neither copy: no formula for combining likelihood with magnitude. The site's is Expected value = estimate x Likelihood (`site/method.html#cba`).

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Argue the likelihoods that hold up the priced rows** (row 2; work). 419 of 451 cost and benefit pages have no reason or evidence, so their expected value is half the estimate by default. Start with the 151 priced rows, ranked by estimate; content only, in `content/edges.csv`.
- [ ] **Decide whether a row may carry competing probability estimates** (row 3; owner decision). The app picks a winning estimate; the static site reads one page's truth. Porting the app's rule changes what Likelihood means on 91 published pages; publishing it beside the current Likelihood first, as the owner prefers for rule changes, is the smallest step.

## Most Likely Benefits

Source: PBWorks export, Drive file 16EpmqTEYJki-0xJpcZAhhUc-V1vTk1Fz (2026-03-12T02:51:09Z). Last edited: PBWorks save stamp time=1764303361 (2025-11-28), by Mike.

Topic template with the definition and the five Spectrum 1 cells filled in. The live page matches.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "The Idea Stock Exchange automates evidence-driven cost-benefit analysis" | Partly implemented | `render_site.py:932-956`; `site/method.html#cba` | The arithmetic is automated (expected value, ranges, net by unit, by interest). The evidence half is not happening yet: no cost or benefit page declares evidence (row 4). |
| 2 | "Linkage Score: How strongly proving this benefit supports the belief" | Replaced by another mechanism | `render_site.py:932` ("Not the cost of the belief being true, but of doing what it implies"); `tally.py:24-25` | Costs and benefits never enter the belief's truth score; they price acting on it. A cost raised as a reason has a low linkage note saying it "counts fully in the cost-benefit table instead" (`content/pages.csv` line 178). |
| 3 | "Belief Score: The independent strength of the benefit itself, based on all its supporting and opposing arguments" | Implemented | `render_site.py:277` (`ev(b, t)` with t = the page's truth) | The Likelihood column is that page's truth score, argued on its own page. |
| 4 | "Forcing specificity: Every claimed benefit must be stated as a testable belief with its own argument page" | Partly implemented | `content/edges.csv` (451 of 451 `cba` rows name a claim page) | Every benefit has its own page. Nothing tests that it is testable: no prediction or falsifiability row sits on any cost or benefit page. |
| 5 | "Demanding evidence: Benefits inherit strength from their supporting evidence, not from who said them loudest" | Partly implemented | `evidence.py` (prior from `etype`, `erq`, `erp`); votes move no score (`intake.py`) | The mechanism exists and loudness never counts, but 0 of 451 cost and benefit pages declare evidence, so none inherits any. |
| 6 | "Assumption testing: What must be true for claimed benefits to materialize?" | Partly implemented | `render_site.py:910` (Required to accept / reject) | Assumptions are listed for beliefs. None of the 451 cost or benefit pages lists a component or assumption (the only rows on them are 57 arguments). |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **File evidence on the priced benefits** (rows 1, 5; work). Declare `etype`, `erq` and `erp` on the cost and benefit pages that have a source, starting with the 151 priced rows; content only.
- [ ] **Flag a cost or benefit page that names no prediction** (row 4; work). Extend the existing structural check "Nothing stated would show it false" in `integrity.py:47` to cost and benefit pages, so the page says it is untested. Moves no score.
- [ ] **Show assumptions on a benefit's own page** (row 6; work). Content first; the renderer already prints Required to accept on any claim page that has the rows.
- Row 2 is replaced on purpose: costs and benefits price the action and stay out of the truth score; no work.

## Interests

Source: PBWorks export, Drive file 1g5s2FGaZu8Vcfpy2xEhA4VLaodbHWMjJ (2026-03-12T02:51:01Z). Last edited: PBWorks save stamp time=1770507514 (2026-02-07), by Mike.

The export is the topic template titled "What We Build: The Interest Profile" with five Spectrum 1 cells filled in. The live page (crawled copy, 21 KB) is a much longer interest-profile essay; none of its extra promises is in the export, so they are not audited here.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Interest Analysis: Score the 'Why' Behind Beliefs" | Implemented | `render_site.py:958-983`; `site/interests.html` | Every interest is a need with its own page; Score = Validity x Drives, ranked per side, and the top pair is named. 645 interest rows on 625 interest pages. |
| 2 | "Evidence strength: Surveys, interviews, public statements (Evidence tiers)" behind an interest | Partly implemented | `score_reference.py:35` (`interest` is in SPECIAL), `:209` (SPECIAL pages read argument rows only) | An interest page is scored from its reasons only; evidence rows do not apply to it. Evidence enters only through a reason's own page. Drives (is this really why the side holds the position) is "settled by the side's record", but only 9 of 645 interest rows have a driver page; the rest read 0.50. |
| 3 | "Dynamic updates: Recalculates scores when new evidence / arguments appear" | Implemented | `score_reference.py` (no stored scores); CI rebuild on every merge | Every number is computed from the tables at build, so a merged row moves every score that depends on it on the next publish. |
| 4 | "Contextual Relevance (C): Linkage strength to specific belief" | Implemented | `score_reference.py:246-249`; `render_site.py:1409` | Drives is the interest's linkage to the side's position; an importance page reads max over listed interests of Validity x Bears, where Bears is the interest's bearing page (DEFLINK when none). |
| 5 | "Stakeholder Interest Analysis Framework" | Implemented | `render_site.py:3212` (`party_of`), `:3269` (`render_interests`); `site/interests.html`; `templates/stakeholder-index.html` | interests.html groups every interest by the party its sentence names, ranks groups by how many beliefs list them, and ranks needs by validity. Headcount and power never count. |
| 6 | "Values Framework" | Implemented | `render_site.py:962` ("Shared values, different rankings") | 112 value rows: each side's rank, the gap, and why; the gap feeds the kind of dispute. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Argue Drives for the interests that lead each side** (row 2; work). 636 of 645 interest rows have no driver page, so Drives reads 0.50 and the primary conflict pair is decided by validity alone. Start with the 116 pages that print a primary conflict pair; content only.

## Interest

Source: PBWorks export, Drive file 18NbuM-r38ltulepZzLc1G3ZVm5GBVmiy (2026-03-12T02:51:01Z). Last edited: PBWorks save stamp time=1735359406 (2024-12-28), by Mike.

The export is the topic template with a one-sentence definition that is cut off mid-word ("this approach reveals why focusing on interests t") and every Spectrum 1 cell reading "Interests". It promises one thing.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Shift the focus "from rigid positions to underlying interests", after Getting to Yes | Implemented | `render_site.py:958` ("Interests, Not Positions"); `site/interests.html` | Every belief page has the section; positions are the belief, interests are scored needs with their own pages. |

No to-dos. The export's definition is truncated; the live copy completes the sentence and adds nothing checkable.

## Interests_evaluation_template

Source: PBWorks export, Drive file 10PCwzY492L1kCpYkxyB9xVtTN62axFmj (2026-03-12T02:51:01Z). Last edited: PBWorks save stamp time=1766613010 (2025-12-24), by Mike.

The export is the topic template with one filled pattern in Spectrum 1. The live page (15 KB) is longer; its extra promises are not in the export.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Each reason shows "Score", an evidence tier ("Tier 1 Evidence: [Source]") and "Linkage: [0.82]" | Implemented | `render_site.py` reasons tables; `evidence.py` (18 tiers) | Every row shows Truth, Link and Score; an evidence row shows its tier and source. |
| 2 | Each reason has "One sentence explaining the wellbeing/suffering impact" or "harms / trade-offs / unintended suffering" | Partly implemented | `render_site.py:914` (`cba_table`); `ise_tables.py:94` (`interest`: `value`, `measured`) | Harms and gains are rows of the cost-benefit section in the row's own units, and an interest row carries the value it appeals to. No column states a reason's wellbeing impact. |
| 3 | Breadcrumb "Conflict Resolution > Interest Analysis > [Belief / Topic Name]": one interest evaluation per belief or topic | Implemented | `render_site.py:958`; `templates/interest-validity-debate-template.html` | Each belief page carries its interest analysis; each interest has its own page arguing validity. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Say on the method page that wellbeing impact lives in the cost-benefit rows** (row 2; work). One sentence in `method.py` under the costs and benefits section. No new column.

## InterestsMotivation Template

Source: PBWorks export, Drive file 10VWB0OBHC5Wejep8vIjxbypT-9uqQLHF (2026-03-12T03:25:51Z). Last edited: PBWorks save stamp time=1735774911 (2025-01-01), by Mike.

The export is the blank belief template word for word (the same body as "cost-benefit analysis" above); nothing in it is specific to interests or motivation. Its interest and motivation sections are rows 2 and 5 to 8 of that page, and the full template is audited in `out/tpl-belief-template.md`.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "If True / If False ... Advertised: ... Actual:" (stated against actual motivation, each side) | Implemented | `render_site.py:992` ("Advertised versus actual motivations") | Supporters and Opponents columns with Advertised and Actual; only 2 rows exist, on 1 page. |
| 2 | Interests of supporters and opponents, shared and conflicting | Implemented | `render_site.py:958-986` | As "cost-benefit analysis" row 5. |

To do (only for rows that are not Implemented or Refused by design):
- None. Content is thin (2 motive rows site-wide); that is a content gap, not a missing feature.

## Focusing on Interests, Not Positions

Source: PBWorks export, Drive file 1-RTSt_UUfpPToVmXPMaC0W_0b6AlEpBJ (2026-03-12T02:50:57Z). Last edited: PBWorks save stamp time=1771107219 (2026-02-14), by Mike.

The export is the topic template titled "Interest Analysis: Score the 'Why' Behind Beliefs". Its definition promises "two scores" and stops before naming them; the live copy (10 KB) names them, but that wording is not in the export, so the row below takes the export's words only. Rows 2 and 3 of "Interests" above repeat here and are not repeated.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Stop debating only positions ... start scoring motivations"; "For every belief, we generate two scores that make conflict measurable" | Implemented | `render_site.py:958` (Validity, Drives, Score = Validity x Drives), `:983` | Every belief page scores each interest twice: Validity (should the need be honored, its own page) and Drives (is it really why the side holds the position, a driver page). Drives is unargued on 636 of 645 rows (see "Interests" row 2). |
| 2 | "Flag shared interests to build compromise options" | Partly implemented | `render_site.py:986` ("Shared interests", "A direction both could take"); `src/core/scoring/conflict-resolution.ts:69` (`findSharedInterests`) | The static site shows shared interests only when an author types them (72 rows, 24 pages); nothing flags them from the two sides' interest lists. The app matches a supporter and an opponent interest when their wording is similar (0.5) and both validities clear the Resolution Floor of 70, and shows it in `ConflictResolutionSection` on `/beliefs/[slug]`. |
| 3 | "Automated Conflict Resolution: How we map shared interests to find solutions" | Partly implemented | `render_site.py:266` (`s['ease']`), `:989`; `site/method.html#dispute` | The static site computes the kind of dispute and an ease of resolution from typed compromises and obstacles; it does not derive a solution from shared interests. The app's `findCompromiseCandidates` (`conflict-resolution.ts:255`) proposes the cost or benefit whose likelihood, moved by at most 0.15, would flip a category's net. |
| 4 | "Values Framework" | Implemented | `render_site.py:962` | As "Interests" row 6. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Flag candidate shared interests on the static site** (row 2; work). Port the app's rule: pair a supporter and an opponent interest whose `similarity.py` score clears a threshold and whose validity pages both read 0.70 or more, and print the pair under "Shared interests" as a suggestion people can file. Moves no score; touches `render_site.py` and `similarity.py`.
- [ ] **Port the compromise-candidate readout** (row 3; work). `findCompromiseCandidates` reads existing likelihoods and magnitudes and moves no number; a static twin under "What Acting On This Would Cost and Gain" would say which single likelihood the decision turns on. It needs priced rows in one unit, so it shows on few pages today.

## Compromise

Source: PBWorks export, Drive file 1Wx3u1pT8cxMX1H7Tbx4rUchepHjiOz5N (2026-03-12T03:23:32Z). Last edited: PBWorks save stamp time=1764371906 (2025-11-28), by Mike.

The export is the belief template headed "Belief: 1. Step One: List Out the Valid Concerns on All Sides", with one filled cell: nine example compromises for a road ("Build a smaller version", "Build a phased version to measure impact", "Run a pilot program (ISE favorite)"). The example values are not audited; the rows are what the page asks the system to do with them. The live copy (6.6 KB) is the same template.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "List Out the Valid Concerns on All Sides": every side's concerns listed and judged for validity | Implemented | `render_site.py:968-981` (`int_table`) | Interests of supporters and of opponents, each with its argued Validity; a weak concern stays listed with its low score. |
| 2 | Several candidate compromises listed under "Best Compromise or Solution" | Implemented | `render_site.py:989` | "Best compromise" lists every filed compromise with what it rests on and why it is difficult; each is a page argued like any claim. 77 rows on 23 pages. |
| 3 | The best one is identified ("Best Compromise") | Partly implemented (checked) | `render_site.py:266` (ease uses `max` of compromise truths); `simple_rows` (no sort) | Ease of resolution reads the best-argued compromise, but the table lists compromises in filed order, not ranked by truth, so the best is not shown first (Rule 8 asks every per-row table to be score-ranked). The same holds for the shared-interest, obstacle, bias and motive tables, which also use `simple_rows`. |
| 4 | Phased versions and pilot programs as a kind of compromise ("ISE favorite") | Not implemented (checked) | searched `pilot`, `phased`, `trial` in `vocab.py`, `ise_tables.py`, `render_site.py`: none as a kind | A pilot can be typed as a compromise's text, but there is no kind or field that marks a compromise as a test that produces evidence, or links it to a prediction. |
| 5 | Obstacles for each side ("What prevents acknowledging costs?") | Implemented (checked) | `render_site.py:1006`, `:266` | Listed per side; their average truth lowers ease of resolution (1 minus the average, 0.50 when none is listed). |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Rank the compromise, shared-interest, obstacle, bias and motive tables by truth** (row 3; work). Sort `items` in `simple_rows` by `c.pg(id, UNARG)` descending, unargued last, as `cba_table` already does for expected value. Moves no number.
- [ ] **Let a compromise be marked as a pilot or phase that tests a prediction** (row 4; work). Add an optional `tests` field on `compromise` rows naming a prediction page, printed under the row. No score change.

## Conflict Resolution Scoring

Source: not in export, audited the live page (http://myclob.pbworks.com/w/page/164190102/Conflict%20Resolution%20Scoring, crawled copy `pb/b6-conflict-interests-cba/10-conflict-resolution-scoring.txt`). Searched Drive for `title = 'Conflict Resolution Scoring.html'`, `title contains 'Resolution Scoring'`, `title contains 'Conflict Resolution'` (text/html) and `fullText contains 'Maslow Validity Prior'`: no copy of this page. Last edited: "5 months, 3 weeks ago" at crawl time, by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "There is no second engine here": conflict resolution is "the same scored argument trees ... read sideways across the parties" | Implemented | `score_reference.py:35` (`interest`, `driver` in SPECIAL); `render_site.py` Interests, Not Positions | Validity and Drives are ordinary argued pages scored by the same rule; the conflict readouts read them. |
| 2 | "Interest Validity (0 to 100)", "scored by a pro and con argument table" | Implemented | `render_site.py` ("Interests, Not Positions", `int_table`); interest pages under `site/p/` | Validity is the interest page's truth from its reasons, printed 0 to 1. |
| 3 | An interest fails on "zero-sum domination", "available substitutes" or "reciprocity failure" | Partly implemented | `render_site.py` section text ("the mirror test: would the side accept the same need honored for its opponents, and what happens if everyone pursues it?") | Reciprocity and the universal test are named and argued. Zero-sum and substitutes are not named tests; a reason can say so, but no kind or prompt asks for them (searched `zero-sum`, `substitut` in `vocab.py`, `render_site.py`: none in this sense). |
| 4 | "Linkage Accuracy (0 to 100)": is this the real driver, "Backed by tiered evidence (T1 through T7)" | Partly implemented | `render_site.py` Drives column ("the scoring methodology calls it Linkage Accuracy"); `score_reference.py:209` | Drives is a driver page argued by reasons only; evidence rows do not apply to SPECIAL pages, so no tier backs it directly. 9 of 645 interest rows have a driver page. |
| 5 | "Composite: Validity x 0.6 + Linkage x 0.4" as the default ranking | Replaced by another mechanism (checked) | `render_site.py` `int_table` (Score = Validity x Drives); `src/core/scoring/conflict-resolution.ts:115` (linkage x validity / 100) | Both implementations multiply, so a cover story (high validity, low drive) and an unmoving worthy need both score low; the page's weighted sum would let either lead. The section text says the product is used "on purpose". |
| 6 | "A low-validity, high-linkage interest is not deleted. It is scored low and de-weighted" | Implemented | `render_site.py` section text ("scored, not deleted"); `site/interests.html` | Every interest stays listed with its score on both sides. |
| 7 | "The Maslow Validity Prior": validity starts from a need-level band (Physiological 85 to 100 ... Invalid / Zero-Sum 0 to 20) | App only (checked) | `src/features/belief-analysis/components/InterestValiditySection.tsx:114`, `types.ts:595` (`maslowPrior`) | The app shows a typed Maslow band per interest as a prior, not used in any score. The static site has no need-level field; every interest page starts at 0.50. |
| 8 | "Shared Interest / Resolution Potential Score": the average validity of interests at 70 or above on both sides | Partly implemented (checked) | `src/core/scoring/conflict-resolution.ts:31` (`RESOLUTION_FLOOR = 70`), `:69` (`findSharedInterests`) | The app finds the matching pairs above the floor but computes no average score (searched `resolutionPotential`, `resolution potential`: none). The static site shows typed shared interests and no score. |
| 9 | "The Compromise Engine" generates bridging proposals "keyed to the need level they serve" | Not implemented (checked) | searched `bridg`, `need level`, `maslow` in `tools/static-site/`; `findCompromiseCandidates` (`conflict-resolution.ts:255`) | Nothing generates proposals. The app's candidates are cost or benefit likelihoods that would flip a net, not bridging deals; the static site lists typed compromises. |
| 10 | "Structural trade-offs" flagged "as needing a human political choice" | Partly implemented | `render_site.py:260-263` (kind of dispute), `site/lists.html#hardest`; `conflict-resolution.ts:177` (`findValueConflicts`) | A belief whose value-ranking gap leads is named a "Values conflict" and listed under Hardest to resolve. No interest pair is marked as a genuine trade-off. |
| 11 | Five Power dimensions (political, economic, military, narrative, institutional) per stakeholder, "Two columns, never one" | Not implemented (checked) | searched `power` in `tools/static-site/*.py` (only the "never ... how much power they have" text), `src/features/belief-analysis` | No power score exists anywhere. The firewall half is honoured: power never enters validity (`render_site.py` section text, interests.html lede). |
| 12 | Planned: BATNA Score, Resolution Stability, Compromise Leverage, Interest Intensity ("Designed, Not Yet Built") | Not implemented (checked) | searched `batna`, `stability`, `leverage`, `intensity` | None exists, as the page says. `decision-leverage.ts` ranks argument edges by conclusion score at stake, which is not compromise leverage; `claim-strength.ts` intensity is claim magnitude, not interest intensity. |
| 13 | Ease of resolution (not on the page, but its nearest computed twin) | Implemented (checked) | `render_site.py:266`; `site/method.html#dispute` | Ease = truth of the best compromise x (1 minus the average truth of the obstacles, 0.50 when none); shown on 18 built pages, moves no score. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Name zero-sum and substitutes as validity tests** (row 3; work). Add them to the Interests section text and to the `interest` form hint in `render_site.py`, and two `challenge.*` kinds in `vocab.py` that file a reason to disagree on the interest's page. Moves no number until someone argues one.
- [ ] **Decide between Validity x Drives and the 0.6/0.4 composite** (row 5; owner decision). The page and the code disagree. The owner's direction is to publish a rule beside the current one and compare; print the weighted composite in the interest table as a second, unread column first.
- [ ] **Add a Maslow need level to interest rows as a prior** (row 7; owner decision). A typed band that sets where a validity page starts is a new evidence-like prior and changes published validities; the smaller step is to show the band beside Validity and read it nowhere, as the app does.
- [ ] **Compute a resolution potential score** (row 8; work). Average Validity over interests at 0.70 or more on both sides (matched by `similarity.py`), printed beside ease of resolution and read by nothing. Needs the shared-interest flag in "Focusing on Interests, Not Positions" to-do first.
- [ ] **Mark trade-off pairs** (row 10; work). Let an interest row name the opposing interest it is in tension with (`against` field), and print such pairs under Dispute types as "needs a political choice". No score.
- [ ] **Record power separately, never in validity** (row 11; owner decision). A per-party power profile is a new data kind with a stated firewall; whether to carry it at all is the owner's call. If yes, it belongs on `u/` or a party page, never in `int_table`.
- [ ] **Keep the planned scores listed as not built** (row 12; work). Add BATNA, stability, compromise leverage and intensity to `site/method.html#notrun` so the site says what the wiki says.

Live page versus repository: the live page's composite (0.6/0.4) contradicts both implementations' product; see row 5.


Note for the three pages below (written 2026-11-27): `render_site.py` line numbers are from the working tree on 2026-11-27 and drift as another session edits it, so each cite also names the function or heading. The file did not parse at commit `5f312e8` (a merge on 2026-11-22: `SyntaxError: '(' was never closed` at the "Best beliefs" card), and HEAD still carried it when this section began; the working tree parsed again before it ended. Built pages cited as `b6site/` come from a fresh build of commit `4f5446e` (the last parsing parent, which has `resolve.html`, `motives.html`, `gain.html`, `factors.html`) into `SCRATCH/b6site/`, because `SCRATCH/site/` predates those pages.

## Conflict Resolution Framework in the Idea Stock Exchange, Understanding Interests not just positions

Source: PBWorks export, Drive file 1b4bB4BS0V-j4KZ9zYAjzoVaYKdtP1fu_ (2026-03-12T02:50:53Z). Last edited: PBWorks save stamp time=1766609756 (2025-12-24), by Mike.

The export is the unfilled topic template headed "Interest Analysis: Score the "Why" Behind Beliefs". Only the Definition and the Spectrum 1 cells are page-specific; the template's sections were audited in `out/b4-page-design-templates-1.md` (Topic_Template) and are not repeated, except the two that belong to this batch (values conflict, common ground).

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "stop debating only positions ... and start scoring motivations ("why do you want it?")" | Implemented | `render_site.py:982` ("Interests, Not Positions"), `:992` (`int_table`); `b6site/motives.html` | Every belief page has interests for each side scored Validity x Drives (645 interest rows); `motives.html` names each side's primary interest for 119 of 245 beliefs. |
| 2 | Positions placed by "Evidence strength: surveys, interviews, public statements (Evidence tiers)" | Partly implemented | `score_reference.py:209` (SPECIAL kinds read argument rows only); `ise_tables.py:292` (`measured_by`); `evidence.py:94` (`survey` tier) | An interest page can say what a reading of it looks like ("Measured by", shown under the row) and is argued by reasons, but evidence rows are never read on interest or driver pages, so a survey or public statement cannot be filed as a finding for or against a motive. Surveys are a tier (0.25) for beliefs only. |
| 3 | Core Values Conflict: "Advertised" values per side and "Critics say the actual motivation is" | Implemented | `render_site.py:2464` (topic page "core values conflict"); `:1016` ("Advertised versus actual motivations" on belief pages) | Topic pages print both lists per side (164 `topic_values` rows, falling back to the values each side ranks first). Belief pages have the same table, but only 2 `motive` rows exist. |
| 4 | Common Ground and Compromise: shared value, shared concern, common enemy; solutions for both, incremental approach, pilot | Implemented | `render_site.py:2500` (topic page), `:1013` ("Best compromise"); `b6site/gain.html` | Topic pages merge their own `common` rows (468) with the shared interests and compromises of the beliefs beneath; `gain.html` lists 25 beliefs with either, ordered by ease of resolution. Incremental and pilot are not typed kinds (see Compromise row 4). |
| 5 | The page is itself a topic, "ISE Framework > Conflict Resolution > Interest Analysis" | Not implemented (checked) | searched `content/topics.csv` for `conflict`, `interest`, `negotiat`, `framework`: only `world-conflicts` (wars) | The method is explained on `method.html` and the four conflict-resolution list pages, not filed as a topic with beliefs people argue. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Let a motive be backed by findings** (row 2; owner decision). Reading evidence rows on interest and driver pages changes how validity and drives are computed. The smaller step, which moves nothing: let an interest row carry a `source` shown under "Measured by", and say on `method.html#dispute` that motives are argued, not measured.
- [ ] **File the interest-analysis method as beliefs** (row 5; work). Content only: beliefs such as "Scoring why each side holds a position finds settlements that scoring positions alone misses", with reasons both ways, under a topic for the ISE's own method.

The live page is a different, newer text (a nine-step pipeline from belief to compromise, "Power never feeds back into validity", compromise candidates as likelihood flips). It promises more than the export and is ignored here per the brief; its pipeline matches what `resolve.html` and Conflict Resolution Scoring (above) already cover.

## Applying "Getting to Yes" Principles

Source: PBWorks export, Drive file 1TOS4r5bstHM0AAWFJbZ2IaDw7RjzduDP (2026-03-12T02:50:48Z). Last edited: PBWorks save stamp time=1771107199 (2026-02-14), by Mike.

The export is the topic template. The Definition and the five Spectrum 1 cells are page-specific; the rest is template filler.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "We use software structure to force users to follow the four pillars" of Fisher and Ury | Replaced by another mechanism | `publish.py:13` (`CORE_BAR`); `render_site.py:982`, `:1013`, `:879`; `fallacy.py:23` | Nothing is forced: the owner's standing rule is that quality is ranked, not gated. A belief lacking interests, criteria or costs and benefits is published as a draft that says what it still needs. The people pillar is served by rule: who added a row, who holds a need and how many vote never move a score, and "Attacking the person" is a flag argued on the claim's page. |
| 2 | "Interest Mapping: Users must tag arguments with underlying motivations (e.g., "Safety," "Profit," "Liberty")" | Partly implemented | `ise_tables.py:292` (`value`: "the value it appeals to"), `:322` (`who`: "cost and benefit rows" only) | Interests carry the value they serve (525 of 625 interest pages) and every cost or benefit names the interest that gains or pays. A reason to agree or disagree carries no motivation tag, and nothing requires one. |
| 3 | "Standardized Evidence: Claims are measured against external standards (data, precedent, law) rather than opinion" | Implemented | `evidence.py:79` (`ESIW`), `:81` (`record`: statute, judicial holding, agency rule) | Statistics and primary official records sit at the top of the source table (0.90); intuition, common sense and norms rank far lower. A page's declared source sets where its truth starts. |
| 4 | "Interests: The database of human motivations" | Implemented | `render_site.py:3938` (`render_interests`); `b6site/interests.html` | One page of every group with a stake and what each needs, each interest on its own page with its validity and the beliefs that list it. |
| 5 | "ReasonRank: The scoring engine that acts as the "Objective Criteria"" | Replaced by another mechanism | `render_site.py:1330` ("Relied on (ReasonRank)"); `reasonrank.py`; `render_site.py:879` (Objective Criteria) | On the static site ReasonRank is how much of the site depends on a page (a network walk), not the truth score, which `score_reference.py` computes. Objective criteria are their own argued rows (230). In the app, ReasonRank propagation in `src/core/scoring/` is the scoring engine, closer to the page's wording. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Let a reason name the motivation behind it** (row 2; work). Allow the existing `who` field (or a `value` tag) on argument rows in `ise_tables.py`, print it under the row, and add it to the reason forms. Optional and read by no scorer, so the page's "must" becomes a prompt, in keeping with ranking rather than gating.
- Rows 1 and 5 are replaced on purpose; no work.

The live page is an older prose version that adds "ReasonRank: We replace willpower with math", a "Hidden Agenda" crowdsourced-speculation feature and a list of "Common Interest Codes". None of it is in the export, so it is not audited.

## Getting to Yes

Source: PBWorks export, Drive file 1vPogZDwtRt9RxZfpxgrfl7_73Pv8AwKF (2026-03-12T02:31:05Z). Last edited: PBWorks save stamp time=1767330242 (2026-01-02), by Mike.

A book analysis ("Literary Combat Report"). Per the batch instructions, only rows about what the system does are given; the book's own scores and claims are not audited. Getting to Yes itself is not filed on the site (searched `content/pages.csv` for "getting to yes", "fisher", "ury": none).

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A book gets a page of its own, "... is a Great Book", with evidence, objective criteria and reasons for and against | Implemented | `render_site.py:1560` ("Quality Arguments"), `:1566` ("Influence Arguments"), `:1633` ("Is It a Great Work? Evidence and Objective Criteria") | 361 media pages, each with quality and influence argued separately, its findings and its yardsticks. The work is a media page rather than a belief, so its row on a belief page is shown and not counted (`:1483`). |
| 2 | "Overall Score Summary": Logical Validity, Work Quality, "Belief Impact (R0)", and a multiplied "Total Impact Score" (75,208) | Replaced by another mechanism | `render_site.py:1325` (Influence score), `:1329` (Reach "not recorded"); `src/core/scoring/media-truth.ts:138` | The static site prints Quality, Influence and Accuracy of what it backs as separate scores and multiplies nothing; reach is typed and no work has one. The app computes epistemic impact = Media Truth Score x reach. |
| 3 | "Truth scores are calculated claim-by-claim based on logical validity and the centrality (importance) of that claim to the work" | Implemented | `render_site.py:1533` ("Beliefs This Work Carries"), `:4029` (`work_accuracy`) | Each belief the work backs is a row with Bears, Centrality and that belief's own truth; Accuracy of what it backs is the carried truth averaged with centrality as the weight. |
| 4 | "Centrality Weights: Core Thesis (1.0), Major Support (0.7), Examples (0.4), Footnotes (0.1)" | Replaced by another mechanism | `render_site.py:4029` (`work_accuracy` reads the row's linkage page); `score_reference.py:34` (`DEFLINK` = 1) | Centrality is the linkage page on the work's row, argued like any other, and reads 1 until somebody argues it. There are no location bands. |
| 5 | "Evidence Types: T1 = Peer-reviewed/Official ... T4 = Opinion/Anecdote", and point totals ("Contributing Amount +8,415") | Replaced by another mechanism | `evidence.py:79-98` | Eighteen source types with published weights, not four tiers; a finding contributes a signed share on the 0 to 1 scale, not points in the thousands. |
| 6 | Reasons to disagree with an "ISE Rebuttal / Correction" column ("Nirvana Fallacy", "Logic Error") | Replaced by another mechanism | `fallacy.py:23`; every row is its own page | A rebuttal is a reason to disagree filed on the objection's own page, and a fallacy label is a flag argued there that moves no score. No page writes a verdict beside an objection. |
| 7 | "Predictions & Reality Check" with an "Accuracy Score" per prediction | Partly implemented | `render_site.py:1654` ("Predictions the Work Made") | Predictions are listed as borne out or not, shown and not counted; a failed one becomes a reason to disagree under Quality. No per-prediction accuracy percentage exists. |
| 8 | "Interests & Motivations": supporters and opponents of the book | Replaced by another mechanism | `render_site.py:1614` ("Who Gains if the Audience Believes It") | The page lists who each belief the work carries serves, not who backs or opposes the work. |
| 9 | Page designs "that guide users through interest identification before position-taking" | Not implemented | `.github/ISSUE_TEMPLATE/belief.yml` (fields: belief, topic, a reason each way, source); `render_site.py:1825` | Proposing a belief asks for reasons, not needs. Interests are added afterwards with their own form, and the publish bar only ranks a belief lower until someone does. |
| 10 | "AI coaches that ask "What's your underlying concern?" rather than "What's your demand?"" | Not implemented (checked) | searched `underlying concern`, `coach`, `batna` in `src/` and `tools/static-site/`: no hit; `src/core/ai/` is unwired | Nothing asks a contributor questions. `resolve.html` says "No software settles a conflict; these are the things a person trying to settle one needs in front of them" (`render_site.py:3522`). |
| 11 | "Option generators that combine interests from both sides to invent new possibilities" | Not implemented (checked) | `render_site.py:2502` ("A compromise here is typed by its author"); `src/core/scoring/conflict-resolution.ts` (`findCompromiseCandidates`) | Compromises are typed by people. The app's candidates are likelihood shifts that would flip a net, not options built from interests. |
| 12 | "Criteria databases of objective standards for evaluating options" | Partly implemented (checked) | `render_site.py:879` (Objective Criteria per belief); `b6site/lists.html` (yardsticks for best works) | 230 criteria, each its own argued page, sit on the beliefs that use them and in the data exports. No page collects them across beliefs, so a criterion cannot be found and reused from one place. |
| 13 | "Benefit-cost calculators that analyze proposed solutions for mutual gains" | Partly implemented | `render_site.py:934` (`cba_table`), `:267` (ease from compromises); `b6site/costs.html`; `src/app/cba` | Beliefs get costs and benefits with expected value. A compromise is a claim page with reasons only, so a proposed solution gets no cost-benefit table unless it is filed as a belief. |
| 14 | "Challenge a Claim / Submit Evidence / Evidence Leaderboard" | Partly implemented | add forms under every table (`render_site.py:1825` onward); `b6site/lists.html` | Challenging and submitting are GitHub issue forms. Works are ranked ("Best books, studies and reports"), but no list ranks individual findings. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Ask for the need behind a proposed belief** (row 9; work). Add an optional "Who needs this, and why?" field to `.github/ISSUE_TEMPLATE/belief.yml` and the propose form, and have `intake.py` file it as an interest row. No score change.
- [ ] **Suggest compromises from the primary conflict pair** (row 11; work). Under the computed primary conflict pair (`int_table`), print a fixed prompt naming the two interests ("A proposal that meets both ...?") linked to the compromise form. It invents nothing and moves nothing.
- [ ] **Publish an index of objective criteria** (row 12; work). A `criteria.html` listing every criterion page with its truth and the beliefs that use it, built from the `criterion` edge section, linked from `lists.html`.
- [ ] **Give a compromise its own costs and benefits** (row 13; owner decision). Letting `cba` rows sit on a compromise page and feed ease of resolution changes a published number; the smaller step is to link each compromise to a belief page that carries them.
- [ ] **Rank findings** (row 14; work). A list of findings by source weight and the beliefs they move, read by nothing.
- [ ] **Agent coaches and BATNA** (rows 10 and Conflict Resolution Scoring row 12; owner decision). A question-asking coach is a new kind of feature, and the owner's line that a model may not assert a number applies if it ever scores. Record it under `method.html#notrun` until decided.
- [ ] **File Getting to Yes as a work** (page; work). Content only: a media page with its quality and influence argued and the beliefs it carries (interests over positions, objective criteria), since the conflict-resolution pages lean on it.
- [ ] **Show a work's prediction record** (row 7; work). Print the share of a work's predictions borne out under "Predictions the Work Made", read by no score.
- Rows 2, 4, 5, 6 and 8 are replaced on purpose; no work.
