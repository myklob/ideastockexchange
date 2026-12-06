# Batch b8-vision-essays, part 1

Static site checked against the fresh build at `SCRATCH/site/` and `tools/static-site/` source; Next.js checked under
`src/`. Exports saved under `SCRATCH/export/b8-vision-essays/`. Several of these "essays" are not essays in the
export: page 01 and page 03 are filled or half-filled Belief Templates, page 02 is the blank Topic Template. For
template sections, the row-by-row audit is already in `SCRATCH/out/tpl-belief-template.md` and
`SCRATCH/out/tpl-topic_template.md`; this file keeps the rows that say what the system does, plus whether the
page's own content reached the published site.

Skeptic re-check 2026-12-05 against master 5b1540f plus the Dewey numbers in `content/topics.csv` (build `SCRATCH/dewey-build/`): 38 rows looked at, 6 corrected. Cited lines re-found where they had moved (`Argument Trees` caption `render_site.py:894`, Evidence Ledger :914, positivity line :739, `TestVotesAreShownAndNeverCounted` `test_render.py:2639`, People on the Record :1155, the tally line :789).

## Use data to drive collaborative and effective solutions, regardless of their ideological source

Source: PBWorks export, Drive file 1tGWyyBJ6oKfc4LUS90yTMhF5-mSZqaDH (2026-03-12T03:30:01Z). Last edited: export header time=1772921961 (2026-03-07), by Mike.

The export is a filled Belief Template headed "From Evidence to Action: How the Idea Stock Exchange Transforms Public
Debate". It is filed on the static site as `p/public-policy-driven-data.html` ("Public policy should be driven by data
and measurable outcomes rather than by ideology"), a draft.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Each reason is a belief with its own page. Scoring is recursive based on truth, linkage, and importance" | Implemented (checked) | `tools/static-site/render_site.py:894` ("Argument Trees"); `score_reference.py:11`; `p/public-policy-driven-data.html` | Every reason links to its own claim page and the row scores sign x (2 x Truth - 1) x Conf x Link x Imp x Uniq, with every column printed. |
| 2 | The page's five reasons to agree and five to disagree | Implemented (checked) | `content/edges.csv` (page `public-policy-driven-data`, 10 `argument` rows, 5 a side) | All ten are filed, reworded as atomic claims, five a side. |
| 3 | Typed row scores ("Argument Score 90", "Linkage 92%", "Impact Critical") | Refused by design (checked) | `docs/BELIEF_PAGE_RULES.md:146` (Rule 6); `CLAUDE.md` "blank scores until real"; `p/public-policy-driven-data.html` | The site computes every number; with nothing argued beneath them all ten rows read Truth 0.50, Confidence 0.00, Link 1.00, Imp 0.50, score +0.00. Typed numbers are not carried. |
| 4 | "Transparent, evidence-scored arguments ... every argument is traceable to its evidence base, and the quality of that base is publicly visible ... it makes it auditable" | Implemented | `render_site.py:847`, 654 (`What Would Change the Answer`), 1114 (`What the numbers are made of`); `SCRATCH/site/method.html`; `data/ise.sqlite`, `data/ise.json` | Each row's factors are printed so it can be multiplied out; the method page states every rule, and the full tables are exported so anyone can recompute. |
| 5 | "All evidence is evaluated for its truth, quality and relevance" and each finding carries a tier ("Type T1", "T1/T2") | Partly implemented (checked) | `tools/static-site/evidence.py:79-98` (18 source types); `render_site.py:914` (Evidence Ledger); `content/pages.csv` (no `etype` on any of the five findings) | The ledger has Truth, Linkage and a "Starts at" set by source type. But none of this belief's five filed findings has an `etype`, so all start at 0.50 and contribute nothing; the export's T1 labels were dropped on filing. |
| 6 | "Evidence quality tiers (T1-T4) should determine how much weight different sources receive" | App only (checked) | `evidence.py:79-98`; app `src/core/scoring/scoring-engine.ts:108-114` (T0 0.05, T1 1.0, T2 0.75, T3 0.5, T4 0.25) | The static site weights by 18 named source types (statistics 0.90 down to artifact 0.10), not four tiers; the app weights T1 to T4 at 1.0, 0.75, 0.5, 0.25 (T0 retracted 0.05), which is the four-tier design. |
| 7 | "Topic IDs: Dewey: 320.6" | Partly implemented (corrected) | `tools/static-site/content/topics.csv` (`evidence-and-process`, `dewey` 320.6); `render_site.py:2411`; `t/evidence-and-process.html`; app `src/app/beliefs/[slug]/page.tsx:154` | Topics now carry a Dewey number (the owner's decision), and the topic page prints "Dewey: 320.6", the number this page names. The belief page itself does not print it yet (that line is being added on a separate branch). The app prints a typed `deweyNumber` on its belief page. |
| 8 | "Belief Positivity Towards Topic: +70%" | Partly implemented (checked) | `content/pages.csv` (`positivity` 70); `render_site.py:739` | The value is filed but printed only when the topic has sides; topic `evidence-and-process` has no `axis`, so +70 shows nowhere (confirmed on the built page). |
| 9 | One Objective Criterion, "Pre-registration of success metrics before policy implementation ... Directly testable and binary", with a score of 95 | Not implemented (checked) | `content/edges.csv` (no `criterion` row for this page); `p/public-policy-driven-data.html` "Still needs: objective criteria" | The criterion was not filed (it appears only as a compromise row), so the page lists Objective Criteria as missing. |
| 10 | Core Values Conflict: supporters, opponents, shared and conflicting interests | Partly implemented (checked) | `content/edges.csv` (12 `interest`, 4 `shared_interest` rows) | Supporters, opponents and all four shared interests are filed (opponents reworded and extended). The four "Conflicting Interests" are not filed as rows. |
| 11 | Conflict Resolution Framework: required to accept / reject, potential benefits and costs with magnitudes, compromise, obstacles, biases | Partly implemented (checked) | `content/edges.csv` (3 `compromise` rows, no `cost`/`benefit`, assumption, obstacle or bias rows); page "What Acting On This Would Cost and Gain: no costs or benefits priced yet" | Three compromise rows are filed. The five benefits with magnitudes, the accept/reject assumptions, obstacles and biases are not, so the page counts as a draft. |
| 12 | Media Resources: nine books with ISBNs, three organizations, two podcasts, one film, both sides | Not implemented (checked) | `content/edges.csv` (no media rows for this page); page "Media Resources: no books, studies or films weighed" | None of the listed works is attached to this belief. |
| 13 | General to Specific (upstream and downstream beliefs) and Similar Beliefs (more extreme and more moderate versions) | Not implemented (checked) | page "Not filled in yet": "General to Specific not linked", "Similar Beliefs no more extreme or more moderate wording ... linked" | The export's 13 upstream/downstream beliefs and five extreme/moderate versions are not filed. The site has both sections and prints them empty-with-reason. |
| 14 | Disclose that "ISE and similar platforms have structural interest in promoting evidence-based norms" | Implemented (checked) | `content/pages.csv` interest page `organizations-like-idea-stock` ("Organizations like the Idea Stock Exchange need evidence-based norms to be adopted"), on the agree side of `content/edges.csv` | Filed as a supporter interest on the page. |

Drift: the live page (crawl 01) is a different, longer essay ("USE DATA TO DRIVE SOLUTIONS. We should care more about
solving problems than being right") under Requirements for a Healthy Democracy; the export replaced it with this
belief page. Not audited.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **File the export's source types for this belief's findings** (rows 5, 6; work). Give the five evidence rows an `etype` (NICE and What Works Clearinghouse as `statistics` or `record`, RAND as `observational`, Cochrane and Campbell as `meta`) with `erq`/`erp` where the sources say, so they stop starting at 0.50; touches `tools/static-site/content/pages.csv`, then `sync_content.py --to-workbook` and `--check`.
- [ ] **File the remaining sections from the export** (rows 9-13; work). Add the pre-registration criterion as a `criterion` row, the five benefits as `benefit` rows (magnitudes as given), the conflicting interests, the 14 media works, and the upstream, downstream, extreme and moderate beliefs as rows of `content/edges.csv`; this would move the page toward `publish.CORE_BAR`.
- [ ] **Decide whether typed positivity prints on a topic with no sides** (row 8; work). Either give `evidence-and-process` an axis or accept that +70 stays unprinted; `render_site.py:726`, `content/topics.csv`.
- [ ] **Print the topic's Dewey number on the belief page** (row 7; work). The owner decided that topics carry a Dewey Decimal number; `content/topics.csv` is filled and topic pages print it (`render_site.py:2411`). What remains is the belief-page line, which is being added on a separate branch.

## A conclusion is the place where you got tired of thinking

Source: PBWorks export, Drive file 1GgDuvwH4pWqG0AjzWMsCTKqikpNcE9-Z (2026-03-12T02:50:47Z). Last edited: export header time=1772916406 (2026-03-07), by Mike.

The export is not the essay. It is the blank Topic Template retitled "Topic: Argument Scores from Sub-Argument Scores"
(breadcrumb Page Design > Algorithms > ReasonRank), with only the five Spectrum 1 cells and Related Topics filled. The
template's own sections are audited row by row in `SCRATCH/out/tpl-topic_template.md`; the rows below keep what the page
says the system does. No topic or belief by either name is filed (searched `content/*.csv` for "tired of thinking",
"Sub-Argument").

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "The Belief Score, calculated dynamically from linked pro and con sub-arguments" | Implemented (checked) | `tools/static-site/score_reference.py:11`, `:34`; topic pages `t/*.html` (signed Belief Score column) | Every score is computed on read from the rows beneath it, row = sign x (2 x Truth - 1) x Conf x Link x Imp x Uniq; nothing is typed or stored. |
| 2 | Truth Score "derived recursively from the sub-argument's own foundations. For leaf nodes ... Evidence Scores based on study design, sample size, replication, and peer review" | Partly implemented | `evidence.py:23-31`, `:79-98` | A leaf's starting truth is set by its source type (ESIW, 18 kinds), its replication count (ERQ) and the share that agreed (ERP). Sample size is not an input, and peer review is only one of the source types. |
| 3 | "Independence Scores: preventing correlated arguments from inflating conclusions" | Implemented (corrected) | `score_reference.py:34` (DEFUNIQ 1, Uniq factor); `similarity.py:1-30`, `:226` (`ces`); `p/*.html` uniqueness column | Each row carries a uniqueness multiplier that is itself an argued page, and `similarity.py` computes which claims say the same thing. Unargued, uniqueness starts at 1, so nothing is discounted until someone shows overlap. |
| 4 | "By plotting a percentage on each of the three spectrums, we can accurately match and organize beliefs that are saying the same thing" | Partly implemented | `render_site.py:2527` (engagement section); `SCRATCH/site-now/grouping.html`; `similarity.py` (no positivity or magnitude input) | Topic pages place beliefs by direction, wording strength and specificity, with engagement as a section. Matching beliefs that say the same thing is done by `similarity.py` from the words, not from the spectrum coordinates. |
| 5 | Topic Metrics "Importance 0-100, Evidence Depth, Controversy Rating 0-100" | Partly implemented | `render_site.py:2372-2374`; `tpl-topic_template.md` rows 6-9 | Evidence Depth prints a count of findings, Controversy a share of beliefs with scored weight on both sides. Topic importance is deliberately not printed, because nothing computes it. |
| 6 | Objective criteria "sorted by their community-assigned Objective Criteria Score" | Replaced by another mechanism (checked) | `render_site.py:2738-2739` (topic criteria sorted by computed truth); `docs/BELIEF_PAGE_RULES.md` Rule 8 | Topic criteria are ranked by the criterion page's computed truth, not a community-assigned score; no number is typed by a person. The belief page's own criteria table keeps filing order (`render_site.py:926`). |
| 7 | Media "sorted by positivity score and informational value" | Replaced by another mechanism | `tpl-topic_template.md` row 50 | Media rows sort by computed impact; positivity is a typed column shown beside them. |
| 8 | "The ISE requires engaging with the best version of the opposing argument, not the loudest one" | Implemented | `render_site.py:686` (`two_sided`); Rule 8 ranking | Reasons to disagree sit beside reasons to agree and every table is ranked by score, so the strongest rebuttal is the top row, not the most voted one. |

Drift: the live page (crawl 02) is a full essay under the same breadcrumb, opening with the Steven Wright quote; the
export holds only the template shell. Ignored per the brief.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Say on the leaf rule that sample size is not an input** (row 2; work). Either add a sample-size note to `method.html#starts` or drop "sample size" from the template wording; `method.py`, `templates/topic-template.html`.
- [ ] **Decide whether spectrum coordinates should feed duplicate matching** (row 4; owner decision). Today matching is lexical (`similarity.py`); using positivity and magnitude would change which claims are offered as duplicates.
- [ ] **Topic importance stays unprinted until something computes it** (row 5; work). Already recorded in `tpl-topic_template.md` row 7; no new change.
- [ ] **Bring the template's sort wording in line with Rule 8** (rows 6, 7; work). Change "community-assigned" and "sorted by positivity" in `templates/topic-template.html` to "ranked by score".

## We finish the work of enlightenment using technology to tie the strength of conclusions to evidence

Source: PBWorks export, Drive file 1bbbvL30WjNpqidQNf6X7ptNtYTyqHw1f (2026-03-12T03:30:11Z). Last edited: export header time=1762142225 (2025-11-03), by Mike.

The export is a half-filled Belief Template, "Belief: We Can Now Finish the Enlightenment by Scoring Belief Strength
Proportional to Evidence Strength", with four reasons each way, five findings and a five-part compromise list. It is not
filed on the site (searched `content/*.csv` for "nlightenment", "Hume", "proportion").

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "every Truth score shows its calculation: which arguments, what evidence, how weighted. Anyone can audit, challenge, or improve the reasoning" | Implemented | Same as page "Use data to drive...", row 4; challenge forms under each table, `render_site.py:1706`, `intake.py:562` (`rows_for`) | Every factor is printed; anyone can file a reason, a finding or a factor page through a prefilled GitHub issue, which intake turns into a pull request. |
| 2 | "Evidence scoring, argument networks, and automated linkage propagation make systematic evaluation possible for millions of beliefs simultaneously" | Partly implemented (checked) | `score_reference.py:11`, `:34` (DEFLINK 1); `evidence.py:106` (`FACTOR_START`); CI build | Evidence and argument scores propagate through the whole corpus at every build. Linkage is not estimated automatically: it starts at 1 and moves only when a linkage page is argued, as the owner's October 2026 direction on linkage asks. |
| 3 | "The One Page Per Topic structure ensures every belief faces its strongest rebuttals ... systematically surfaced" | Partly implemented | `render_site.py:686`; `publish.py:13-27` (`CORE_BAR`) | Rebuttals sit beside the reasons and rank by score, and a belief without reasons both ways is marked draft and says so. Nothing surfaces rebuttals nobody has filed. |
| 4 | "every citizen can see how well beliefs are supported, update their views with new data, and contribute" | Implemented | `render_site.py:1706`, `:1837` (add forms); `intake.py:615` (`place_existing`); `contribute.js` | Pages are public, and every table has a one-line form that opens a prefilled GitHub issue; a duplicate becomes a vote on the existing claim. |
| 5 | Gaming by "coordinated voting, bot networks" is countered | Refused by design (checked) | `test_render.py:2639` (`TestVotesAreShownAndNeverCounted`); CLAUDE.md "Votes" (October 2026) | A vote never moves a score, so coordinated voting changes only the vote counts printed beside the score. The owner's direction settles this: votes decide attention, never validity. |
| 6 | "flooding with weak arguments" is countered | Implemented (checked) | `score_reference.py:11`; `test_engines.py:43` | A listed claim nobody has argued contributes exactly zero, so volume of weak rows cannot pad a score. |
| 7 | "transparent edit histories" | Partly implemented (checked) | Static: none on the page (searched `render_site.py` for history, commits); `content/*.csv` history is public in git. App: `src/app/beliefs/[slug]/page.tsx:312` (`ScoreHistorySection`) | The published page shows no history; the record is the repository's git log. The app has a per-belief score-history ledger. |
| 8 | "reputation systems" and "expert weighting as additional safeguards" | Refused by design (checked) | `render_site.py:1155` ("Who holds a belief never changes its score. These names carry history, not weight"); CLAUDE.md "No scorer reads any of it" | Contributor pages count what each person added, and no scorer reads them. The app weights fallacy-claim votes by caller credibility (`src/lib/fallacy/calibration.ts`, frozen per vote at `prisma/schema.prisma:718`), the only reputation weighting anywhere. |
| 9 | "ISE adds Evidence quality scoring" | Implemented | `evidence.py:79-98` | Same as page "Use data to drive...", row 5 (the source-type tiers). |
| 10 | "System is decentralized: open-source, community-governed, with transparent algorithms" | Partly implemented | Repository link in every footer; `SCRATCH/site-now/method.html`; `intake.py` opens pull requests | The code and every rule are public. Governance is not community-run: intake opens pull requests that the maintainer merges. |
| 11 | "System explicitly shows Assumptions and Values conflicts" | Implemented | `render_site.py:921` (Logical Anatomy, assumptions), `:984` (Interests, Not Positions) | Belief pages carry assumption and interest sections when filled, and list them under "Not filled in yet" when not. |
| 12 | "Flag beliefs as 'empirical' vs. 'ethical/aesthetic'; different scoring weights for different domains" | Partly implemented (corrected) | `render_site.py:266-270` (kind of dispute), `:2873` (`hardest.html`, "Ranked by kind of dispute"); app `prisma/schema.prisma:1062-1068` (dispute type) | Each belief's disagreement is classed from its rows as Factual, Linkage, Values or Mixed and ranked on `hardest.html`, which makes value conflicts explicit. One rule still scores every belief: there is no per-domain weight (searched empirical, ethical, aesthetic, domain weight in `tools/static-site/*.py` and `src/`). |
| 13 | "Community-Specific Weightings: different groups can assign different Importance scores" | Not implemented (checked) | Searched community weight, perspective, lens, weight profile, stakeholder weight in `tools/static-site/*.py` and `src/`; `score_reference.py:22` (one importance page per row) | Each row has one argued importance. The owner's direction for choices of action ("under different assumptions about which interests are valid") points toward this, but no view computes it yet. |
| 14 | "Meta-Scoring the System Itself: 'Is evidence-based reasoning valuable?' becomes a scored belief" | Partly implemented | `p/public-policy-driven-data.html`; linkage, importance and uniqueness are argued pages (`score_reference.py:8`) | The scoring factors are themselves argued pages, and a related belief about data-driven policy is filed. No belief argues the scoring method itself. |
| 15 | "Prediction Markets" cited as T1 evidence that "aggregating many judgments produces accurate forecasts" | Replaced by another mechanism (checked) | `market.py:1-25`; `test_market.py:240` (`test_no_scorer_reads_the_ledger`) | The site has play-money shares and bets, priced at the truth score and read by no scorer, so the market never aggregates judgments into a score. |

Drift: the live page (crawl 03) carries typed scores ("Score: +8.2 (strong pro) / -3.4"); the export has none, and
the site would not carry them (Rule 6).

To do (only for rows that are not Implemented or Refused by design):
- [ ] **File this belief from the export** (rows 1-15; work). Add the belief, its eight reasons reworded as atomic claims, the five findings with source types, the two interests and the five compromises to `content/pages.csv` and `content/edges.csv`, then `sync_content.py --to-workbook` and `--check`.
- [ ] **Decide whether linkage may get an automated starting guess** (row 2; owner decision). The owner allows "an AI estimate" as a starting linkage; none is wired, and adding one changes published numbers.
- [ ] **Link each page's history** (row 7; work). Print a "History of this page" link to the GitHub log of the rows that name it, or say on `method.html` that git is the edit history; `render_site.py`.
- [ ] **Say who governs** (row 10; work). State on `about.html` that contributions are pull requests merged by the maintainer.
- [ ] **Decide on per-domain weights and community weightings** (rows 12, 13; owner decision). The kind of dispute is already computed and printed; weighting beliefs by domain or by community both mean publishing a second rule beside the current one and comparing them, as the October 2026 direction prefers.
- [ ] **File a belief that argues the scoring method** (row 14; work). For example "Scoring a belief by its argued reasons and cited evidence promotes better ideas than counting votes", with `method.html` as its explainer.

## Current Debate Systems Are Designed to Manipulate, Not Inform

Source: PBWorks export, Drive file 10ryGzGdjxZlWXk2_kuYLHfhi73-6H48z (2026-03-12T02:50:53Z). Last edited: export header time=1763954004 (2025-11-24), by Mike.

The export is the blank Topic Template with this title, Spectrum 1 linked to five project pages (Main ISE Blueprint, One
Page Per Topic, Evidence Quality Tiers, Logical Validity Scoring, Product Review Template), and Related Topics naming the
essay series (Linking Evidence..., Grouping Similar Arguments..., Evidence Tiers..., Wikipedia, Google...). No topic or
belief by this name is filed (searched "anipulate").

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Belief Score "calculated dynamically from linked pro and con sub-arguments" | Implemented | Same as page "A conclusion is...", row 1 | |
| 2 | Three spectrums "match and organize beliefs that are saying the same thing" | Partly implemented | Same as page "A conclusion is...", row 4 | |
| 3 | Topic Metrics, Objective Criteria sort, Media sort | Partly implemented | Same as page "A conclusion is...", rows 5-7 | |
| 4 | Evidence Ledger "Quality scores based on methodology, sample size, and reproducibility" | Partly implemented | Same as page "A conclusion is...", row 2 | |
| 5 | "Logical Validity Scoring" listed as a component | Implemented (corrected) | `views.py:42` (`truth_parts`, validity); `render_site.py:827` (belief page), `:3434` (scores view); `all.html` "Logical validity" column | Logical validity is the truth rule run on a page's reasons alone, (weight for + 0.5k) / (weight for and against + k), printed on every belief page beside verification and as a column of `all.html`. `factors.html`, cited before, does not carry it. |

Drift: the live page (crawl 04) is the Part 1 essay of the series; the export holds the template shell only.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Rows 2-4** (work). Same as the to-dos under "A conclusion is the place where you got tired of thinking".

## Wikipedia, Google, and Stack Overflow Already Proved This Model Works

Source: PBWorks export, Drive file 1XiRe2aowPwKJ4PJvgybjBfsq7p6-ycdk (2026-03-12T02:51:26Z). Last edited: export header time=1763956033 (2025-11-24), by Mike.

The export is the blank Topic Template with this title, its Definition copied from the previous page ("Current Debate
Systems Are Designed to Manipulate, Not Inform"), Spectrum 1 linked to project pages (Belief Analysis Template, the
GitHub repository, Main Blueprint, Evidence Framework, a Direct Democracy Colorado Facebook group) and Related Topics
naming the series and Online Civic Juries. Not filed (the only "Stack Overflow" in `pages.csv` is an unrelated survey).

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Template promises (Belief Score, three spectrums, metrics, sorts, ledger quality) | Partly implemented | Same as page "A conclusion is...", rows 1-7 | |
| 2 | GitHub repository as a place to take part (Spectrum 1 link) | Implemented | Every page footer; issue forms (`render_site.py:1837`) | Contributions run through GitHub issues and pull requests, because there is no server. |

Drift: the live page (crawl 05) is the Part 5 essay arguing from Wikipedia, Google and Stack Overflow; the export holds
the template shell, with a Definition pasted from page 04 by mistake.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Row 1** (work). Same as the to-dos under "A conclusion is the place where you got tired of thinking".
- [ ] **Give this topic its own definition when it is filed** (row 1; work). The export's Definition names page 04; when the topic is added to `content/topics.csv`, write its own.

## algorithm to promote good ideas

Source: PBWorks export, Drive file 1j9ZkaGpnnPV1KxwNehKMuh1M03LuZhGC (2026-03-12T02:31:06Z). Last edited: export header time=1770569930 (2026-02-08), by Mike.

The export is a real essay, "Promoting Quality Arguments with an Algorithm Inspired by Google": seven reasons and a
seven-row table of score types. Nothing from it is filed as a belief (searched "promote good ideas", "PageRank").

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "we let logical support determine the 'price' of beliefs"; quality "propagates through networks" of support relationships | Implemented | `score_reference.py:11`; `market.py:13-25` | Truth propagates up the argument graph, and a play-money share costs the truth score, so the "price" is set by the argument alone. |
| 2 | "no claim gets credit unless it can trace its validity through a chain ... Weak foundations automatically weaken everything built on them" | Implemented (checked) | `score_reference.py:11`, `:19` (load-bearing cap); `test_engines.py:43`; `render_site.py:228` (weakest component) | An unargued row contributes zero, argument with no evidence beneath it stays at 0.50, and a conclusion cannot exceed its weakest load-bearing component. |
| 3 | Linkage Scores separate truth from relevance ("France has many roundabouts") | Implemented | `score_reference.py:11`, `:34`; `p/*.html` Link column | Each row multiplies by a linkage that is its own argued page, starting at 1. |
| 4 | "Peer-reviewed studies carry more weight than anecdotes. Original sources outweigh secondhand reports ... verification, methodology, and replicability" | Partly implemented | `evidence.py:23-31`, `:79-98` | Source type and replication set a finding's start (a published statistic 0.90 down to an artifact 0.10). Original versus secondhand and methodology are not separate inputs. |
| 5 | "The algorithm automatically propagates updates through the network. Retracted studies lower scores. New evidence raises them" | Implemented (checked) | Every number computed on read at each build (`score_reference.py`); `vocab.py:177` (`challenge.retracted`); app `src/core/scoring/evidence-exposure.ts:245` | A retraction is filed as a reason to disagree on the finding's page and the change flows up at the next build. The app also marks retracted evidence as contributing nothing. Updates are per build, not live. |
| 6 | Points "based on: Number and strength of supporting reasons ... opposing reasons ... Linkage ... Importance" | Implemented (checked) | `score_reference.py:11`; `tally.py:42`; `render_site.py:789` | The argued score weighs strength, linkage and importance; the owner's count-every-reason tally prints beside it ("Counting every reason until it is argued down"). Which leads is the open decision on volume. |
| 7 | "A belief's score = strength of supporting arguments minus strength of opposing arguments, weighted by ... linkage, importance, logical validity, and evidence quality" | Implemented (checked) | `score_reference.py:11`, `:20` (belief score = POS - NEG); app `src/core/scoring/scoring-engine.ts` | The static site's signed sum matches, with confidence and uniqueness as two more factors. The app scores A / (A + D) instead, the unresolved disagreement recorded in CLAUDE.md. |
| 8 | ReasonRank "Uses Google's PageRank algorithm on argument networks" to score beliefs | Replaced by another mechanism (checked) | `reasonrank.py:1-30` ("Nothing in this file changes a truth score"); `relied.html` | Truth is the recursive signed sum. The PageRank-style walk exists, but it ranks how much of the corpus depends on a claim and never changes a truth score. |
| 9 | Truth Scores measure whether a belief is "logically valid and empirically verified" | Implemented (corrected) | `views.py:42`; `all.html` | Same as page "Current Debate Systems...", row 5, corrected there: logical validity and verification print on every belief page and on `all.html`, not on `factors.html`. |
| 10 | Importance has "two components": alignment with the best objective criteria, and "total expected costs + benefits of acting on the belief" | Replaced by another mechanism (checked) | `score_reference.py:22`; `views.py:56` | An importance page reads the strongest listed interest (Validity x Bears). Neither objective criteria nor expected costs and benefits enter it. |
| 11 | Objective Criteria are "the highest ReasonRank-scoring standards for measuring belief strength" | Partly implemented | `score_reference.py:11` (rows that contribute are arguments, evidence, predictions); belief-page Objective Criteria section | Criteria are filed, scored and ranked, but no other number reads them. |
| 12 | Likelihood Scores: "'This bridge will cost $18.7M' competes against alternative forecasts, each backed by explicit reasons" | Partly implemented | `views.py:188` (likelihood = the row's truth score); `costs.html`; CLAUDE.md open decision 3 | Each cost or benefit has a likelihood, its own truth score. Competing forecasts of one quantity are not modelled, and every magnitude is a point estimate. |
| 13 | "Grouping Similar Arguments ... How semantic analysis prevents gaming" | Replaced by another mechanism (corrected) | `similarity.py:226` (`ces`: content-word Jaccard and character 4-gram cosine); `src/core/ai/similarity.py` (unwired) | Duplicates are found by a published lexical comparison, not semantic embeddings; the embedding version exists unwired in `src/core/ai/`. |

Drift: the live page (crawl 06) is a rewrite ("An Algorithm That Ranks Arguments the Way Google Ranks Pages") of the
same argument.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Name the missing evidence inputs on the method page** (row 4; work). Say on `method.html#starts` that methodology and original-versus-secondhand are not inputs, or add them as source-type distinctions in `evidence.py` (that second route is an owner decision, since it moves starting points).
- [ ] **Rename or explain "ReasonRank" where readers meet it** (row 8; work). The method page should say that the PageRank-style walk ranks dependence and the truth score is the recursive sum; `method.py`.
- [ ] **Decide whether importance should read criteria or costs and benefits** (rows 10, 11; owner decision). Either is a rule change; per the October 2026 direction, publish it beside the current importance rule and compare on real pages.
- [ ] **Let forecasts of one quantity compete** (row 12; owner decision). Needs `mag_low`/`mag_high` filled or several forecast rows per quantity; CLAUDE.md open decision 3.

## Algorithm

Source: PBWorks export, Drive file 13wKmKqfnbzTKjHvTZc76muFhSYJxJMtx (2026-03-12T02:31:33Z; exported as "algorithm.html"). Last edited: export header time=1735771434 (2025-01-01), by Mike.

A short page: the goal, three books, two thesis statements.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "a web page that uses an algorithm to promote good ideas in a way similar to how Google promotes high-quality web pages" | Implemented | Same as page "algorithm to promote good ideas", rows 1, 8; `SCRATCH/site-now/lists.html`, `best.html` | Beliefs are ranked by computed scores on the home page and list pages. |
| 2 | "a structured forum for organizing, analyzing, and voting on ideas" | Implemented | Vote forms on every reason (`p/*.html`); `intake.py:615`; `content/votes.csv`; `test_render.py:2623` | People vote and contribute through GitHub issues; votes are counted and printed after the score badge, and never move it. |
| 3 | An algorithm "learning from user input and improving over time ... could evolve into a form of artificial intelligence capable of generating its own innovative ideas" | Not implemented (checked) | `src/core/ai/` (unwired; `main.py` and `services.py` do not parse); searched learn from user, feedback, retrain in `tools/static-site/*.py` and `src/core/scoring/` | No scorer learns from input. An LLM page generator exists only unwired in `src/core/ai/`. |
| 4 | Three supporting books (The Master Algorithm, How Google Works, Superintelligence) | Not implemented (checked) | Searched `content/pages.csv` and `content/edges.csv` for each title (0 hits) | None is filed as a media row. |

Drift: the live page (crawl 07) is a filled Topic page, "Computer Algorithms for Debate (The Idea Stock Exchange)".

To do (only for rows that are not Implemented or Refused by design):
- [ ] **File the three books as media rows** (row 4; work). Attach them to the "algorithm to promote good ideas" belief once filed; `content/pages.csv`, `content/edges.csv`.
- [ ] **Decide the future of `src/core/ai/`** (row 3; owner decision). CLAUDE.md open decision 5; no session should wire a learning scorer, since a model-asserted number is the one thing the published engine refuses.

## computer algorithm

Source: PBWorks export, Drive file 1BQKqUXUzIZ8uBTz8aHOUurvxKWEoezmt (2026-03-12T03:33:23Z). Last edited: export header time=1762123246 (2025-11-02), by Mike.

The Belief Template headed "Belief: computer algorithm", with only four reason titles filled and no text.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Each reason is a belief with its own page. Scoring is recursive based on truth, linkage, and importance" | Implemented | Same as page "Use data to drive...", row 1 | |
| 2 | Columns "Argument Score", "Linkage Score", "Impact" | Refused by design (checked) | Same as page "Use data to drive...", row 3; `tools/check_templates.py:27` (`RETIRED_COLUMNS`) | |
| 3 | Reasons "Leverage Links for Organization:", "Weighted Influence for Stronger Arguments:", "Structured Evaluation:", "Encouraging Better Debate:" | Refused by design (checked) | `docs/BELIEF_PAGE_RULES.md:53` (Rule 3) | Fragments cannot be filed as written: an argument cell must be a complete proposition. The live page has the full text (crawl 08), which could be filed as claims. |
| 4 | "all evidence is evaluated for its truth, quality and relevance" | Partly implemented | Same as page "Use data to drive...", row 5 | |

Drift: the live page (crawl 08) carries the essay text that page 06's export now holds ("Promoting Quality Arguments
with an Algorithm Inspired by Google"); the export kept only the titles.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Row 4** (work). Same as the source-type to-do under page "Use data to drive...".

## Government By Algorithm

Source: PBWorks export, Drive file 1Sxvv5Ae_1MSEw53bztuci6BBjn7V9hJQ (2026-03-12T02:50:58Z). Last edited: export header time=1765757813 (2025-12-15), by Mike.

The blank Topic Template with a Definition ("An algorithm is a defined set of rules or procedures that consistently
transforms inputs into outputs. In governance ... The U.S. founding framework was itself an early form", cut off),
Spectrum 1 linked to Transparency, Accountability, Ethical Alignment and "Evidence-based evaluation of performance over
time", and Related Topics naming the Constitution and checks and balances. Not filed (searched "Government by algorithm").

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Template promises | Partly implemented | Same as page "A conclusion is...", rows 1-7 | |
| 2 | "Evidence-based evaluation of performance over time" (linked to ReasonRank) | Partly implemented | `predictions.py:1`, `:108` (`tracker`); `SCRATCH/site-now/predictions.html` | Dated predictions are tracked as overdue, due, resolved, and the page calls this the site's track record. No government or policy is scored on its performance over time. |
| 3 | "Transparency in how rules are constructed" | Implemented | `SCRATCH/site-now/method.html`; `conformance.py` | Every rule and constant is printed on the method page, and a conformance corpus lets any port be checked against it. |

Drift: the live page (crawl 09) is an essay on the Constitution as an algorithm; the export holds the template shell
with its definition cut off mid-sentence.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Rows 1-2** (work). Template rows as under "A conclusion is...". Performance over time would need predictions filed under policy beliefs, which `predictions.py` already tracks; content work.

## From Moral Algebra to PageRank The Evolution of Idea-Ranking

Source: PBWorks export, Drive file 1k3VaPSmny8soBNnlDTk4hVaPFzsA0odG (2026-03-12T02:50:58Z). Last edited: export header time=1762036111 (2025-11-01), by Mike.

The blank Topic Template with this title (breadcrumb "PageRank > PageRank > PageRank") and Related Topics four links to
PageRank; Spectrum 1 keeps its placeholders. Nothing else is filled. Not filed (searched "Moral Algebra", "PageRank").

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Template promises | Partly implemented | Same as page "A conclusion is...", rows 1-7 | |
| 2 | Idea ranking in the PageRank line | Replaced by another mechanism | Same as page "algorithm to promote good ideas", row 8 | |

Drift: the live page (crawl 10) is a full essay connecting Franklin's 1772 Moral Algebra to PageRank; the export
holds only the shell.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Rows 1-2** (work). Same as the to-dos under "A conclusion is..." and "algorithm to promote good ideas" row 8.

## Collaborative Intelligence

Source: PBWorks export, Drive file 1AwII9OAp4u7V65Gj9gKDovVF9XByMpXM (2026-03-12T02:50:52Z). Last edited: export header time=1762136734 (2025-11-03), by Mike.

The blank Topic Template titled "Collaborative Intelligence", Definition "Collaborative Intelligence - CI", Spectrum 1
holding four claims about AI ("There is a big problem with personalized AI, and we need to replace our AI efforts with
collective intelligence efforts", "Individual conversations with AI are a problem", "AI has already lied, manipulated,
and threatened researchers"). Not filed (searched "ollaborative", "ollective intelligence": one unrelated civic-jury claim).

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Template promises | Partly implemented | Same as page "A conclusion is...", rows 1-7 | |
| 2 | Collective work on one shared page per claim, instead of private AI conversations | Implemented | `intake.py:615`; `contribute.js`; `data/claims_index.json` | Every contribution lands on the one shared page for its claim, and a duplicate becomes a vote for the claim already there. |

Drift: the live page (crawl 11) is a short list of the same claims.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Row 1** (work). Same as the to-dos under "A conclusion is...". The four Spectrum 1 claims could be filed as beliefs under an AI topic.

## The Problem with Personalized AI, and Why We Need Collective Intelligence

Source: PBWorks export, Drive file 1Ipb5rveuudcMXAnd6BLCEC9ql89WDdgX (2026-03-12T02:51:20Z). Last edited: export header time=1755981530 (2025-08-23), by Mike.

The blank Topic Template with this title, a Definition chain ("Convenient Personal Answers -> Fragmented Truth ->
Unsolvable Problems -> More Dependence on AI -> Deeper Fragmentation"), Spectrum 1 holding two sourced sentences
repeated ("AIs have confidently cited fake cases", OC Bar Association; "Makes AI itself more accurate under public
review", arXiv 2305.13534) and Related Topics left as placeholders. Not filed (searched "ersonalized AI").

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Template promises | Partly implemented | Same as page "A conclusion is...", rows 1-7 | |
| 2 | Public review "makes AI itself more accurate" | Implemented | `factcheck/factcheck.js`, `factcheck/apply.py:50`; CLAUDE.md "a correction is only ever filed as a sourced reason to disagree" | Where the site uses AI (fact-checking rows), its output enters only as a sourced reason on the public page, where it can be argued like any other row. |

Drift: the live page (crawl 12) is the full essay ("The Fatal Flaws of Personalized AI").

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Row 1** (work). Same as the to-dos under "A conclusion is...".

## We should exhaust our collective intelligence efforts, before turning to AI

Source: PBWorks export, Drive file 1jGQSmH_b-erwsXBFHebz6DLVn-n5OyoM (2026-03-12T02:51:23Z). Last edited: export header time=1762134956 (2025-11-03), by Mike.

The blank Topic Template with this title, Definition "The Case for Building Collective Intelligence Before Artificial
Intelligence", and Spectrum 1 holding five claims about AI risk (alignment, lying to researchers, liability for false
information, locked-in discrimination). Not filed.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Template promises | Partly implemented | Same as page "A conclusion is...", rows 1-7 | |
| 2 | Collective intelligence first, AI second | Implemented | CLAUDE.md (`src/core/ai/`: "A number a model asserted is the one thing the published engine refuses to carry"); `fallacy.py` (a flag moves no score); `factcheck/apply.py:50` | Scores come only from rows people file and argue. AI is used to fact-check and flag, and what it finds enters as an arguable row; no model-asserted number is published. |

Drift: the live page (crawl 13) is the essay ("AI is expensive, bad for the environment ...").

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Row 1** (work). Same as the to-dos under "A conclusion is...".

## Good Politician Promoting Algorithms

Source: PBWorks export, Drive file 1nsanM-RrWLqEW99TxJGP1cAp3iiaiywm (2026-03-12T02:50:58Z). Last edited: export header time=1762045279 (2025-11-02), by Mike.

The blank Topic Template with Definition "How can we evaluate politicians to identify the most capable and principled
leaders?", Spectrum 1 linked to constitutional mechanisms (bicameralism, judicial review, supermajorities, explicit
rights) and Related Topics naming separation of powers, vetoes and federalism. Not filed (searched "Bicameral", "olitician").

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Template promises | Partly implemented | Same as page "A conclusion is...", rows 1-7 | |
| 2 | "How can we evaluate politicians to identify the most capable and principled leaders?" | Partly implemented (checked) | `content/topics.csv` (`bob-chew`, a candidate topic with an axis); `t/bob-chew.html`; app `src/app/candidate-evaluation/page.tsx` | A candidate can be a topic whose beliefs are argued and scored like any other. There is no ranking of politicians against each other; the app has a candidate-evaluation template page. |

Drift: the live page (crawl 14) is an essay ("Elevating Political Discourse").

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Row 1** (work). Same as the to-dos under "A conclusion is...".
- [ ] **Decide whether to rank candidates** (row 2; owner decision). A list of person topics ordered by their beliefs' scores would be a new published number about people.
