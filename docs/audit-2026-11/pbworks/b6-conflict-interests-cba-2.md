# Batch b6-conflict-interests-cba-2: mutual gain, obstacles, automated conflict resolution, interests, values, bias, candidates

Paths are under `tools/static-site/` unless they start with `src/`, `templates/` or a built-site folder. `render_site.py` was being edited by another session while this ran (uncommitted, lines moving by up to 40 between reads), so its line numbers are those of the committed HEAD (`git show HEAD:tools/static-site/render_site.py`), and each cite also names the function, form key or heading text to search for. Where the uncommitted edit changes a finding, the row says so. Skeptic re-check 2026-11-28 against master 47f5535: those edits are now committed (the `cba` and `bias` hints at `render_site.py:1831` and `:1850`), and other lines have shifted by up to about 45 (for example `render_gain` :3462, `render_motives` :3427, `render_factors` :3502, `render_resolve` :3546, "People on the Record" :1101, "Nothing here reaches a scorer" :4515). `SCRATCH/site/` is older than the code (it has no `resolve.html`, `gain.html`, `motives.html` or `factors.html`), so this batch built the current code into `SCRATCH/b6site2/` (7123 pages, 0 broken links, no repository file changed) and cites that build as `b6site2/`. Counts come from `content/edges.csv` read today: compromise 77 rows on 23 beliefs, shared_interest 72 on 24, obstacle 8 on 4, bias 8 on 4, motive 2 on 1, interest 645 on 119 of 245 beliefs, cba 451 with `mag_low` and `mag_high` empty on all 451.

Eleven of the thirteen pages are in the export (Outgroup tribal bias and status-quo bias are not, so their live pages were audited), and all eleven are the unfilled belief template or the unfilled topic template with a title and at most a few page-specific lines. The templates were audited section by section in `out/tpl-belief-template.md` and `out/tpl-topic_template.md`, and the cost, interest, compromise, obstacle and bias sections again in `out/b6-conflict-interests-cba-1.md`; rows below cover what each page itself says plus the template sections that are this batch's theme, and point to those files rather than repeat them. In most cases the live page is much fuller than the export; per the brief only the export is audited, and the difference is noted in one line under each table.

## Inventing Options for Mutual Gain

Source: PBWorks export, Drive file 1Mu4JN2vj1V-6zCfwoTccqgeNirbV1ZRo (2026-03-12T03:25:52Z). Last edited: PBWorks save stamp time=1735071139 (2024-12-24), by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Best Compromise or Solution" on the belief page | Implemented | `render_site.py:1004` ("Best compromise"); 23 built belief pages | Compromises are listed with what each rests on and why it is difficult, with an add form. Only 4 of the 77 point at a claim page with its own truth score; the other 73 are typed text and read the unargued 0.50. The app has `CompromisesSection.tsx`. |
| 2 | The prompts "How could we address both sides' core interests? What creative solutions haven't been tried? What partial implementations could test ideas?" | Partly implemented (checked) | `render_site.py:1795` (`FORMS['compromise']`) | The add form asks only for "A deal both sides could live with". Nothing asks for an untried option or a pilot, and no row kind marks a compromise as a partial or trial implementation. |
| 3 | "Shared Interests" column | Implemented | `render_site.py:1001` ("Shared interests"); 24 belief pages | A "Shared interests" sub-table with "A direction both could take". 4 of the 72 rows point at a claim page; the rest are typed text. |
| 4 | "Conflicting Interests" column | Replaced by another mechanism | `render_site.py:998` (primary conflict pair); `:1010` (Dispute types) | Not a list: a computed line names the highest Validity x Drives interest on each side and the share of paired weight on each; a values conflict is named from the value-rank gap. |
| 5 | Options for mutual gain gathered across beliefs (the page's subject) | Implemented (checked) | `render_site.py:3415` (`render_gain`); `b6site2/gain.html` | "Where both sides could gain" lists, for every belief, its shared interests, compromises and ease of resolution; 25 of 245 beliefs have one listed. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Give typed compromises and shared interests pages of their own** (rows 1 and 3; work). 73 of 77 compromises and 68 of 72 shared interests are text with no page, so nobody can argue them and ease of resolution reads their 0.50. Content work: mint a claim key for each in `content/edges.csv` and `pages.csv`, then `sync_content.py --to-workbook` and `--check`.
- [ ] **Ask for untried and trial options in the compromise form** (row 2; work). Extend the `compromise` hint in `render_site.py` `FORMS` to "a deal both sides could live with, an option not yet tried, or a pilot that would test it", and offer a `pilot` kind in `vocab.py` so a trial is labelled. No number changes.

Live page versus export: the live page adds a benefit-to-cost ratio for each solution, an Interest Validity Score that weights solutions by the validity of the group they serve, and merging of similar solutions; none of it is in the export.

## Obstacles to Resolution

Source: PBWorks export, Drive file 1lwZt6uuGkEo05DRwFQKLCovBCOEZQP-V (2026-03-12T02:51:11Z). Last edited: PBWorks save stamp time=1764372444 (2025-11-28), by Mike.

The export is the unfilled topic template. Its only page-specific lines are the breadcrumb (Conflict Resolution > interests > Compromise), a definition that stops at "Before any conflict can be solved, the ISE asks one simple question:", and Spectrum 1 rows naming Conflict Resolution / Compromise, Interests, Values, Assumptions and Reasons.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Obstacles to resolution are listed for each side of a belief (the template's "Obstacles for Supporters / Obstacles for Opponents") | Implemented | `render_site.py:1021` ("Obstacles to resolution", For supporters / For opponents); 4 built belief pages | Obstacles are laid out two-sided with an add form; the app has `ObstaclesSection.tsx`. Content is thin: 8 rows on 4 beliefs, and only 2 of them point at a claim page with its own truth score; the other 6 are typed text reading 0.50. |
| 2 | Obstacles are weighed when judging whether a conflict can be resolved | Implemented (checked) | `render_site.py:269` (`s['ease']`); `b6site2/gain.html`, `b6site2/factors.html` | Ease of resolution = truth of the best compromise x (1 minus the average truth of the obstacles listed, 0.50 when none). `factors.html` counts obstacles per belief. Shown, read by no other score. Because most compromise and obstacle rows are unargued text, ease mostly reads 0.50 x (1 - 0.50) = 0.25. |
| 3 | "the ISE asks one simple question:" | not determined | export definition | The sentence stops at the colon; the question is never stated, so there is nothing to check. |
| 4 | A topic page for Obstacles to Resolution, with a debate landscape from Conflict Resolution (-100%) to Reasons (+100%) | Replaced by another mechanism | `content/topics.csv` (no such topic); `b6site2/method.html#dispute`; `render_site.py:3455` (`render_factors`) | Method concepts are not filed as topics. How obstacles count is explained on the method page and the per-belief counts are on `factors.html`. The Spectrum 1 rows on this page are concept names, not positions, so there is no position to place. |
| 5 | Topic Metrics "Importance: 0-100 \| Evidence Depth \| Controversy Rating: 0-100" | Partly implemented (checked) | `render_site.py` topic renderer, comment "Importance has no computation behind it yet" (`:2312`) | Evidence Depth (findings listed, and how many name a source type) and Controversy (share of beliefs with scored weight on both sides) are computed. Importance is left off on purpose: the comment above the box reads "Importance has no computation behind it yet, so it is left off rather than printed as a blank". |
| 6 | Topic "Common Ground and Compromise": what both sides might agree on, possible compromise positions | Implemented | `render_site.py:2493` ("Common Ground and Compromise") | Three columns on every topic page: Shared Interests, Real Value Conflicts, Proposed Compromises, gathered from topic rows and from the beliefs beneath. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Show a topic Importance or drop it from the topic template** (row 5; work). Either print the topic's reach (for example the ReasonRank share of its beliefs, which `reasonrank.py` already computes) beside Evidence Depth and Controversy in the Topic Metrics box, or remove "Importance: 0-100" from `templates/topic-template.html` so the template says what the page shows.

Live page versus export: the live page explains why to identify, list and score obstacles and what scoring them lets the ISE identify; none of that text is in the export.

## automate conflict resolution

Source: PBWorks export, Drive file 1uKeGhLrSYV_ol8x_vQrbaL-ONbgH4wlP (2026-03-12T03:31:45Z). Last edited: PBWorks save stamp time=1765057333 (2025-12-06), by Mike.

The export is a belief page, "Automating Conflict Resolution: A Smarter Way to Solve Big Problems", whose five reasons to agree are the Getting to Yes principles and whose five reasons to disagree describe what goes wrong without each. Every score cell is blank; the rest is the unfilled belief template. Each principle is read as a promise that the system does it.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Separate People from the Problem: Focus on the issue, not the person making the argument" | Implemented (checked) | `score_reference.py:259-267` (truth reads argument, evidence and prediction rows only); `render_site.py:4467` ("Nothing here reaches a scorer"); `fallacy.py:23` ("Attacking the person") | No scorer reads who added a row (`added_by`) or who holds a belief ("People on the Record": "Who holds a belief never changes its score"). A reason that attacks the speaker is flagged as a question, argued on its own page, and the flag moves no score. |
| 2 | "Focus on Interests, Not Positions: Surface the underlying motivations behind stated positions" | Implemented | `render_site.py:975` ("Interests, Not Positions"), `:985` (`int_table`); `b6site2/interests.html`, `b6site2/motives.html` | Each side's interests are needs with their own pages, scored Validity x Drives, where Drives asks whether the need really moves that side. 645 interest rows on 119 of 245 beliefs. |
| 3 | "Insist on Objective Criteria: Evaluate proposals against standards both parties accept before the debate begins" | Partly implemented | `render_site.py:897` ("Objective Criteria": "Pick the yardstick before you look at the reading") | Criteria are listed, each a claim page with a truth score and a Latest Reading column. Nothing records that both sides accepted a criterion, or when, so "before the debate begins" is advice in the caption, not a check. Validity, Reliability, Linkage and Importance are typed labels nothing reads. |
| 4 | "Invent Options for Mutual Gain: Explore the solution space before selecting a winner" | Partly implemented | `render_site.py:1004` ("Best compromise"); `:3415` (`render_gain`) | Compromises are listed (4 of 77 on pages of their own, so argued and scored), and `gain.html` gathers them. Nothing generates options, and the page does not hold off ranking until options are explored (see Inventing Options for Mutual Gain, row 2). |
| 5 | "Develop Your BATNA: Know your Best Alternative to a Negotiated Agreement" | Not implemented (checked) | searched `batna`, `best alternative to a negotiated`, `cost of inaction`, `cost of doing nothing` in `tools/static-site/*.py` and `src/` (outside `src/core/ai`): no hit | No section, row kind or score holds either side's alternative to agreement. `out/b6-conflict-interests-cba-1.md` (Conflict Resolution Scoring, row 12) found the planned BATNA Score unbuilt too. |
| 6 | Con 5: "Most public policy debates proceed with no clear accounting of what the status quo actually costs" | Partly implemented (checked) | `render_site.py:911` (`cba_table`, "What Acting On This Would Cost and Gain") | Costs and benefits of acting are priced with likelihood and expected value on 91 beliefs. The status quo is not priced as its own option; a cost of not acting can only be entered as a benefit of acting. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Record who accepted a criterion** (row 3; work). Let a criterion row carry `accepted_by` (supporters, opponents, both) and a date, typed by the author, and print "accepted by both sides before the reading" or "not yet accepted by" beside it. Moves no score. Touches `ise_tables.py`, `render_site.py` Objective Criteria section, intake's `criterion` form.
- [ ] **Add a BATNA row for each side** (row 5; work). A two-sided `alternative` section ("what this side does if no deal is reached"), each a claim page, shown under Interests, Not Positions beside Obstacles; read by nothing until the owner decides it should enter ease of resolution.
- [ ] **Price the status quo as an option** (row 6; owner decision). Whether a belief's cost table must include the cost of leaving things as they are changes what the published net means; the smallest step is a `status_quo` category label so such rows can be told apart.

Live page versus export: the live page (18 KB) explains each principle at length; the export carries only the ten reason sentences above.

## Brainstorming Interests for Policy Debates

Source: PBWorks export, Drive file 1r1OCoknLHIRlwL1umwMlt2ZHTsWwciaN (2026-03-12T02:50:50Z). Last edited: PBWorks save stamp time=1766609497 (2025-12-24), by Mike.

The export is the unfilled topic template titled "Interest Analysis: Score the 'Why' Behind Beliefs". Its page-specific lines are the definition and five Spectrum 1 rows that name parts of interest analysis rather than positions.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Stop debating only positions ... and start scoring motivations ('why do you want it?')" | Implemented | `render_site.py:975` ("Interests, Not Positions"), `:985` (`int_table`) | Every interest is a need with a subject, its own page, and a score; the section opens "Positions are what people say they want; interests are why". |
| 2 | "For every belief, we generate two scores that make conflict measurable" | Partly implemented | `render_site.py:985` (`int_table`: Validity, Drives, Score); `content/edges.csv` | The page never names the two scores. The site gives every interest two (Validity, whether the need should be honored, and Drives, whether it really moves the side) and a product. "For every belief" is not met: 119 of 245 beliefs have an interest listed. |
| 3 | "Evidence strength: Surveys, interviews, public statements (Evidence tiers)" behind interest claims | Partly implemented (corrected) | `score_reference.py:35` (`interest`, `driver` in SPECIAL), `:209`, `:251` (SPECIAL pages read argument rows only), `:152-159` (`_share` uses the page's own prior); `evidence.py:80-97` | Findings are never read on an interest or driver page, so a survey cannot be filed as evidence for or against a motive. The page itself may declare a source type (`etype` on the pages sheet) that sets where it starts, but 0 of 634 interest and driver pages does. Agrees with `b6-conflict-interests-cba-1.md` Interests row 2. No tier is named "interview" or "public statement". |
| 4 | "Dynamic updates: Recalculates scores when new evidence / arguments appear" | Implemented | `score_reference.py` (no stored scores; every number computed from `page` and `edge` on build); CI publish on change | Scores are recomputed on every build, and the site is rebuilt and published when the tables change. Not live between builds. |
| 5 | "Contextual Relevance (C): Linkage strength to specific belief" for an interest | Implemented | `render_site.py:975` (section text: Drives, "the scoring methodology calls it Linkage Accuracy"), `:985` | Drives is the interest's linkage to the side's position, read from a driver page (a labelled 0.5 when none exists). In content it is nearly all constant: 9 of 645 interest rows name a driver page, so 636 read 0.5. |
| 6 | "Stakeholder Interest Analysis Framework" and "Values Framework" | Implemented | `render_site.py:977` ("Shared values, different rankings"); `:3933` (`render_interests`); `b6site2/interests.html` | Values are listed with each side's rank and the gap; `interests.html` lists every group with a stake and what each needs. |
| 7 | A topic page for Interest Analysis | Replaced by another mechanism | `content/topics.csv` (no such topic); `render_site.py:3380` (`render_motives`), `b6site2/motives.html` | Method concepts are not topics. The cross-belief view of interests is "Who is for it, who is against it, and why" under Conflict resolution. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Let a motive be backed by findings** (row 3; owner decision). Same to-do as `b6-conflict-interests-cba-1.md` (Conflict Resolution Framework row 2): reading evidence rows on interest and driver pages changes how validity and drives are computed.
- [ ] **Map interests on the 126 beliefs that have none** (row 2; work). This is content, not code: `publish.py:20` already counts "interests on either side" in the core bar and `data/drafts.json` names it as what each such draft still needs.

Live page versus export: the live page names the two scores and gives worked examples; the export's definition stops at the colon.

## Brainstorming Solutions for Better Online Problem-Solving

Source: PBWorks export, Drive file 1IoHZ74euCkP56I-yjSKhcPYdaE8LYCg1 (2026-03-12T03:23:09Z). Last edited: PBWorks save stamp time=1734829306 (2024-12-22), by Mike.

The export is the unfilled belief template with this title and nothing else. Its sections are audited one by one in `out/tpl-belief-template.md`; only the rows that bear on solving problems are repeated here.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Each reason is a belief with its own page. Scoring is recursive based on truth, linkage, and importance" | Implemented | `score_reference.py:11` (row contribution) | Every reason is a page; a row counts sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness, recursively. Two factors (Confidence, Uniqueness) are added to the three the page names. |
| 2 | "Potential Benefits" with "Improvements created / Who gains / Positive externalities", and "Potential Costs" with "Problems created / Who loses / Negative externalities" | Partly implemented (corrected) | `render_site.py:911` (`cba_table`), Who gains / Who pays under each row | Benefits and costs are priced with likelihood and expected value, and who gains or pays is named on 411 of 451 rows. No row, column or label marks an externality; the `cba` form hint, now committed (`render_site.py:1831`), asks for "effects on people outside the deal (externalities)" but nothing marks them once filed (`out/b6-conflict-interests-cba-1.md`, cost-benefit analysis row 3). Every row is a point estimate: `mag_low` and `mag_high` are empty on all 451. |
| 3 | "Best Compromise or Solution" with its three prompts | Partly implemented | `render_site.py:1004`, `:1795` | As Inventing Options for Mutual Gain rows 1 and 2: the section exists on 23 beliefs, the prompts for untried and trial solutions do not. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Mark externalities on cost and benefit rows** (row 2; work). Already filed in `out/b6-conflict-interests-cba-1.md` (cost-benefit analysis row 3); the cost ranges are open decision 3 in `CLAUDE.md` and are the owner's to fill.

Live page versus export: the live page (3 KB) describes a problem list where each problem opens a page of candidate solutions, each with reasons both ways and stakeholder interests, ranked so well-argued solutions rise; the export has none of it.

## Values

Source: PBWorks export, Drive file 1GJx7q1zXappn8D64MoZFMTUP4FZ9kmtq (2026-03-12T02:51:22Z). Last edited: PBWorks save stamp time=1329417466 (2012-02-16), by Mike.

The export is the unfilled topic template titled "Affirming America's Culture and Values". The definition lists example values (hard work, sacrifice, civility, family, life, education, freedom) and is cut off mid-word; the five Spectrum 1 rows are a 2005 to 2006 candidate's quotes, none scored. A list of example values promises nothing checkable, so it has no row.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A topic page for "Affirming America's Culture and Values" | Not implemented (checked) | searched `content/topics.csv` (105 rows) for `value`, `culture`, `america`: only the parent "Society & Culture" | No values topic exists. Values are carried per belief instead (row 3), and "Core Principles" holds the principles positions are argued from. |
| 2 | A public figure's dated statements placed on the topic's debate landscape | Replaced by another mechanism | `render_site.py` "People on the Record" section (`:1077`); `content/edges.csv` section `person` (286 rows on 84 pages) | Statements by named people sit on the belief they bear on, for and against, captioned "Who holds a belief never changes its score". A topic's Continuum 1 places beliefs, not quotes. |
| 3 | Core Values Conflict: "Values Supporting This Topic" / "Values Opposing This Topic", each "Advertised:" and "Critics say the actual motivation is:" | Implemented | `render_site.py` "Core Values Conflict" (`:2458`); 82 topics have `topic_values` rows | Typed advertised values and critics' attributions for each side; with none typed, it falls back to the values each side ranks first on the beliefs beneath. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **File a values topic or point the page at Core Principles** (row 1; work). Content, not code: a `values` row in `content/topics.csv` under Society & Culture, with an empty `axis` since nobody is for or against values as a whole, would make it a directory of the beliefs that argue a value.

Live page versus export: the live page (last edited about 14 years ago) is the 2012 text, a definition and a string of Romney quotes with no template; the export pours those quotes into the topic template's Spectrum 1 rows.

## American values

Source: PBWorks export, Drive file 15Z9q7w723nDoHlgFmFqCO_ID3TnSfQ_N (2026-03-12T02:50:48Z). Last edited: PBWorks save stamp time=1763925927 (2025-11-23), by Mike.

The export is the unfilled topic template titled "American Values: Mapping Beliefs Through Value Conflicts", with a two-sentence definition and every Spectrum 1 row reading "Linkage strength ( how connected is this value to this belief? )".

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | The ISE "automates conflict resolution between those who agree and disagree with each belief" | Partly implemented (checked) | `render_site.py:269` (`s['ease']`), `:3499` (`render_resolve`), `b6site2/resolve.html`; topic caption at `:2495`; `src/core/scoring/conflict-resolution.ts:255` (`findCompromiseCandidates`) via `src/features/belief-analysis/lib/conflict-pipeline.ts` | The static site maps each side's interests, shared interests, typed compromises and the kind of dispute, and computes ease of resolution. It proposes nothing itself: its own caption says "A compromise here is typed by its author; nothing on this site yet tests which disagreements a small change in likelihood would flip". The app does that test (cost or benefit likelihoods that would flip a category net). |
| 2 | "identifying the values and interests that drive each side" | Implemented | `render_site.py:977` ("Shared values, different rankings"), `:985` (`int_table`, Drives) | Values carry each side's rank and the gap; interests carry Drives, whether the need really moves the side, settled by its record (though only 9 of 645 interest rows have a driver page yet). |
| 3 | "Linkage strength (how connected is this value to this belief?)" | Partly implemented | `render_site.py:977` (values table: Value, Supporters rank, Opponents rank, Gap, Why) | An interest's tie to a side is scored (Drives, from a driver page). A value's tie to the belief is not: the value table has typed ranks and no linkage page or score. The app's `ValuesSection.tsx` has none either. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Port the likelihood-flip compromise test to the static site** (row 1; work). `findCompromiseCandidates` in `conflict-resolution.ts` already names the cost or benefit whose likelihood, moved by at most 0.15, would flip a category net; the static site has every input (`s['cba']`, `catnet`). Print the candidates under the cost tables, read by nothing, and drop the caption's "nothing on this site yet tests".
- [ ] **Give a value row a linkage page** (row 3; owner decision). A value-to-belief linkage that enters the value gap, and so the kind of dispute, changes a computed label; the smaller step is a `link` page on value rows that is shown and read by nothing.

Live page versus export: the live page adds eight value continua (Freedom against Security and others) with a scored table of them and four uses of mapping them (hidden common ground, genuine conflicts, better compromises, stated values against actual priorities); none is in the export.

## bias

Source: PBWorks export, Drive file 15WlkAQkcbK58Qx0GdM7KRepBAXE5cpl9 (2026-03-12T03:31:50Z). Last edited: PBWorks save stamp time=1764384547 (2025-11-29), by Mike.

The export is the unfilled belief template titled "Cognitive Biases in the ISE: How We Identify, Score, and Integrate Them" (Topic: values > interests). Only the title and the template's bias rows bear on bias.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Biases for Supporters" and "Biases for Opponents" on every belief | Implemented | `render_site.py:1024` ("Cognitive biases", Affecting supporters / Affecting opponents); `:1443` ("Hidden assumptions and bias risks" on specialized pages); 4 built belief pages | Biases are laid out two-sided with an add form; `factors.html` counts them per belief. The app has `BiasesSection.tsx`. Content is thin: 8 rows on 4 beliefs, and only 2 point at a claim page with its own truth score; the other 6 are typed text reading 0.50. |
| 2 | The prompts "Confirmation bias? Motivated reasoning? Availability heuristic?" | Partly implemented (corrected) | `render_site.py:1850` (`FORMS['bias']`); `vocab.py:257` (`interest.bias`), `:409` ("From bias" scheme), `:461` ("Survivorship bias") | The hint, now committed, reads "A habit of thought that could be shaping a side, as one sentence, for example confirmation bias, motivated reasoning or availability". No bias is a named kind a contributor can pick. |
| 3 | "How We Identify, Score, and Integrate Them" | Partly implemented | `score_reference.py:259-267` (belief truth reads argument, evidence and prediction rows only); `fallacy.py:1-15` | Score: a bias row that points at a claim page is scored like any other claim (2 of 8 do); typed text reads 0.50. Integrate: a bias never moves the belief's score, which matches the owner's October 2026 direction that a flag alone moves no score. Identify: nothing flags a likely bias; `fallacy.py` flags fallacies by a phrase list, not biases. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Make the common biases pickable** (row 2; work). The form hint has landed; add `bias.confirmation`, `bias.motivated`, `bias.availability` and the others the live bias library names as kinds in `vocab.py`, so a bias row can be labelled and counted by kind.
- [ ] **Flag possible biases the way fallacies are flagged** (row 3; work). Extend `fallacy.py` (or a sibling) with a short published phrase list for the tells the live page names (absolutist words, us-versus-them framing, anecdote over base rate), each flag a question argued on the claim's page that moves no score, as the owner's direction on fallacies requires.

Live page versus export: the live page is a different, much fuller page ("Cognitive Bias in the ISE": five scored signal sources, a Bias Library of eight biases, a Default Sorting Score DSS = confidence x confidence on 0 to 100 that feeds sorting and never truth, and "A Bias Accusation Is Itself an Argument"). None of it is in the export; the two bias pages below, which exist only live, carry the same design.

## Outgroup tribal bias

Source: not in export, audited the live page, http://myclob.pbworks.com/w/page/164356203/Outgroup%20%20tribal%20bias (crawled copy `pb/b6-conflict-interests-cba/22-outgroup-tribal-bias.txt`). Last edited: "last edited by Mike 5 months ago". Searched Drive for `title = 'Outgroup tribal bias.html'` and `title contains` 'tribal', 'Tribal', 'Outgroup', 'outgroup', 'Out-group', plus `fullText contains 'Outgroup tribal'`, all restricted to text/html: no export copy.

The page is a bias page built from the live Bias Template. Its list of cited studies and its definitions are content; the rows below are what it says the system does.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A page per bias, with "Detection Signals" each scored for Reliability, Linkage and False-Positive Risk ("The ISE scores these signals rather than guessing") | Not implemented (checked) | searched `detection signal`, `false.positive`, `default sorting`, `debias` (any case) in `tools/static-site/*.py`, `*.js` and `src/` outside `src/core/ai`: no hit | A bias exists only as a row on a belief, which is a claim page with a truth score. There is no bias page type, no signal table and no false-positive score. |
| 2 | "Where This Bias Shows Up": every belief the bias affects, the side, and its Default Sorting Score | Not implemented | `content/edges.csv` section `bias` (8 rows on 4 beliefs; 2 point at a claim page, 6 are typed text) | No page gathers the beliefs one bias affects. The generic "used in" list on a claim page would, if one bias claim were filed on several beliefs; none is. |
| 3 | "DSS = (confidence the bias applies to the typical holder of that side) x (confidence the behavior is a bias in this scenario)", 0 to 100, that "feeds belief sorting; it never feeds back into a belief's own truth score" | Partly implemented (checked) | `score_reference.py:259-267` | The firewall half holds: no bias row reaches a belief's truth. No DSS is computed, and no ranking sorts beliefs by bias. |
| 4 | "Alleging the bias is itself a scored claim, not an automatic penalty" | Implemented | `render_site.py:1024` ("Cognitive biases"); `score_reference.py:259-267` | A bias row moves no score by being listed. When it points at a claim page (2 of 8 do) that page is argued for and against like any claim; the rest are typed text that nobody can yet argue. |
| 5 | "Is It Always a Bias?": when it distorts judgment against when the shortcut is adaptive, "Both columns get equal rigor" | Replaced by another mechanism | every claim page's two-sided Argument Trees | The bias claim's own page holds reasons to agree (it is distorting here) and to disagree (the shortcut is adaptive here), side by side and scored by the same rule. |
| 6 | Evidence key "T1=Peer-reviewed/Official, T2=Expert/Institutional, T3=Journalism/Surveys, T4=Opinion/Anecdote" | Replaced by another mechanism | `evidence.py:80-97` | Eighteen source types, each with a starting truth (statistics 0.90 down to artifact 0.10), not four tiers. |
| 7 | "Debiasing Interventions": what measurably reduces the bias, ranked by evidence, "An intervention with no evidence stays blank" | Not implemented (checked) | as row 1 | No section or row kind holds interventions. |
| 8 | "strip author identity from the claim: Score the argument blind to who made it (ISE invariant 1)" | Implemented | `render_site.py:4467` ("Nothing here reaches a scorer"); `score_reference.py:259-267` | No scorer reads who added a row or who holds a belief. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Add a bias page type** (rows 1, 2, 7; work). A `bias` page kind with sections for detection signals (each a claim page), the beliefs it affects (bias rows on beliefs pointing at one shared bias page instead of a fresh claim each time) and interventions, laid out from the live Bias Template; every number read from argued pages, blank until argued. Touches `ise_tables.py`, `render_site.py`, `vocab.py`.
- [ ] **Decide whether to compute a Default Sorting Score** (row 3; owner decision). A DSS that sorts beliefs adds a ranking the owner has not approved; if yes, it should be the product of two argued pages (applies to the side, is a bias here), printed beside the bias row, read by sorting only and never by truth.

## status-quo bias

Source: not in export, audited the live page, http://myclob.pbworks.com/w/page/164356233/status-quo%20bias (crawled copy `pb/b6-conflict-interests-cba/23-status-quo-bias.txt`). Last edited: "last edited by Mike 5 months ago". Searched Drive for `title = 'status-quo bias.html'` and `title contains` 'status-quo', 'status quo', 'quo', plus `fullText contains 'status-quo bias'`, restricted to text/html: no export copy.

The page uses the same live Bias Template as Outgroup tribal bias, so detection signals, Where This Bias Shows Up, DSS, Is It Always a Bias, the evidence key and the interventions table stand exactly as rows 1 to 7 there. Only the rows specific to this page follow.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | The bias-page layout (detection signals, affected beliefs with DSS, debiasing interventions) | Not implemented | as Outgroup tribal bias rows 1, 2, 3 and 7 | No bias page type exists; a bias is a row on a belief. |
| 2 | Intervention "symmetric burden of proof: Hold the status quo and the alternative to the identical standard of evidence" | Implemented (checked) | `score_reference.py:15` (page truth = (POS + w x p0) / (POS + NEG + w)); `evidence.py:99` (`NOSOURCE`) | Every claim starts at the same place whatever it proposes: p0 is set only by the source type a page cites, never by whether the claim defends or changes the current arrangement. |
| 3 | Intervention "price the current state: Put the ongoing costs of the status quo into the same ledger as the reform's costs" | Partly implemented | `render_site.py:911` (`cba_table`) | Costs and benefits of acting share one ledger with likelihood and expected value. The status quo is not an option with its own priced rows (see automate conflict resolution, row 6). |
| 4 | Intervention "reversal test: If we did not already do it this way, would we adopt it now?" | Not implemented (checked) | searched `reversal`, `would we adopt` in `tools/static-site/*.py` and `src/`: one unrelated hit ("Reversal at scale", `src/app/arguments/[id]/linkage/page.tsx`) | No prompt, row kind or section asks it. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Bias page type** (row 1; work). As Outgroup tribal bias.
- [ ] **Offer the reversal test as a critical question** (row 4; work). Add it to the questions `vocab.py` attaches to a status-quo argument (beside "From bias" at `vocab.py:409`), so a reader can file it as a reason to disagree on the claim's page. No number changes.

## Group Goals

Source: PBWorks export, Drive file 16bczTCpnta4NRQZfOJT8RNY7K7-pd-m6 (2026-03-12T02:50:59Z). Last edited: PBWorks save stamp time=1737341023 (2025-01-20), by Mike.

The export is the unfilled topic template titled "Group Goals". Its one page-specific line is the definition, "These goals should focus on building a robust, user-friendly platform that achieves the vision of the Idea Stock Exchange." No goal is listed.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "a robust, user-friendly platform that achieves the vision of the Idea Stock Exchange" | not determined | export definition | The export names no goal, so there is nothing specific to check. |

Live page versus export: the live page is a long goals list (topic pages with arguments side by side, a scoring system, evidence upload and fact-checking, argument maps, real-time updates, tracking idea "performance" over time, a reputation system for early contributors, AI summaries and bias detection). None of it is in the export, so none is audited here.

## Candidate Evaluation

Source: PBWorks export, Drive file 1DHKRU0_Kr_w7j3cy879Y1S1Bewmxhcwb (2026-03-12T03:23:15Z). Last edited: PBWorks save stamp time=1772334369 (2026-03-01), by Mike.

The export is the unfilled belief template titled "Candidate Evaluation Template", filed under "Cost-Benefit Analysis > Conflict Resolution mapping". The promise it carries is that a candidate is evaluated on the same belief template as any other claim.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A candidate is evaluated with the ordinary belief template | Implemented | `content/topics.csv` (`bob-chew` under `elections`); `b6site2/p/bob-chew-forward-party.html` | "Bob Chew, the Forward Party candidate, is the best choice for the Colorado office he is seeking" is a belief page with the same sections as every other: Argument Trees, Evidence Ledger, Falsifiability Test, Testable Predictions, Objective Criteria, Cost and Gain, Logical Anatomy, Interests, Not Positions, Media, People on the Record. No rule is special to candidates. |
| 2 | Filed under "Cost-Benefit Analysis > Conflict Resolution mapping": a candidate's costs and benefits and the interests on each side | Implemented | `content/edges.csv` (page `bob-chew-forward-party`: 4 `cba`, 5 `interest`, 3 `dispute`, 2 `criterion` rows) | The candidate page prices what electing him would cost and gain and maps each side's interests, by the same rules as any belief. |
| 3 | The template as a page of its own | App only (checked) | `src/app/candidate-evaluation/page.tsx` (720 lines, static example data); `templates/candidate-evaluation-template.html` | The app has a Candidate Evaluation explainer with hardcoded example criteria and scores; the static site has no explainer page for candidates, only the candidate's belief page. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Link the candidate template from the elections topic** (row 3; work). Either publish the template's explanation as a short section of `method.html`, or link `templates/candidate-evaluation-template.html` from `t/elections.html`, so a reader filing a candidate sees that the ordinary belief template is the whole of it.

Live page versus export: the live page works an example ("Jane Smith is the most qualified candidate for U.S. Senate in Colorado"), says office-level Objective Criteria are fixed before the campaign and inherited by every candidate, and says Importance neutralizes manufactured scandal. None is in the export. Inheriting criteria from an office node is not implemented on the static site: criteria are listed on each belief and on each topic ("Best Objective Criteria for This Topic"), and a belief does not inherit its topic's.

## Motivation

Source: PBWorks export, Drive file 1AfCNA-egN3NhiDQ618fvrtdvSAHCUV0l (2026-03-20T18:47:19Z). Last edited: PBWorks save stamp time=1735761817 (2025-01-01), by Mike.

The export is the unfilled belief template titled with Upton Sinclair's line, "It is difficult to get a man to understand something when his job depends on not understanding it." Every cell is empty or holds the template prompts.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A belief page for the Sinclair claim | Not implemented (checked) | searched `content/*.csv` for `job depends` and `Upton Sinclair`: no hit | No such belief or claim is filed. |
| 2 | The template's "Advertised:" and "Actual:" motivations for each side (what a side says against what moves it) | Implemented | `render_site.py:1007` ("Advertised versus actual motivations") | A two-sided Advertised / Actual table with an add form. Content: 2 rows on 1 belief. |
| 3 | Motives judged by what a side does, not what it says (the quote's point, carried by the template's interest columns) | Implemented | `render_site.py:975` (section text: Drives "is settled by the side's record, not its rhetoric"), `:985` (`int_table`) | Each interest's Drives score asks whether the need is really why the side holds its position. Content is thin: 9 of 645 interest rows have a driver page; the rest read 0.5. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **File the Sinclair claim as a belief** (row 1; work). Content, not code: a belief page under Psychology or Core Principles, argued like any other, would also give the motive rows a page to link to.

Live page versus export: the live page argues for "a dedicated platform for each belief where people can contribute and discuss the common and acceptable interests of both supporters and opponents", which is what Interests, Not Positions and Shared interests do; the export carries only the title.

