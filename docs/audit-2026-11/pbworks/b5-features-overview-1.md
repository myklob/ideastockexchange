# Batch b5-features-overview-1: features, taking part, indexes

Built site checked: `SCRATCH/site/` (fresh build). Paths are under `tools/static-site/` unless they start with `site/`, `src/`, `.github/` or `prisma/`. Inventories reused and re-checked where cited: `SCRATCH/out/inv-static-contribute.md`, `inv-static-pages.md`, `inv-next-app.md`.

Skeptic's note (2026-11-28, master 47f5535, build `SCRATCH/site-now/`): `render_site.py` line numbers below have shifted by roughly +3 to +35 since this file was written (for example `side_order` is now :559, `collapse_tables` :398, the weight-for line :844, `VOTE_NOTE` :1763, `STACK_BANDS` :2186, topic Importance comment :2312, criteria :2529-2545, `render_topics_index` :2566; `intake.py` `NO_MOVE` :148, `factor_page` :383). The content at each re-found line matches the row. Rows marked (checked) were re-verified against the code and the fresh build.

## 2) Website Features and Functionalities

Source: PBWorks export, Drive file 1Tr1nNGgNIzLumN0ME-AdSCcZeAj3J-7q (2026-03-12T02:31:24Z). Last edited: PBWorks save stamp 2025-11-09 (time=1762657000), by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "We rank by quality", not "popularity (upvotes)" | Implemented (checked) | `render_site.py:572` (`side_order`), `:582`; `intake.py:145` | Rows are ranked by computed score; votes are recorded and shown, never scored (NO_MOVE). |
| 2 | "Users vote on whether arguments strengthen or weaken the conclusion", "connect logically", "say something new" | Replaced by another mechanism (checked) | `render_site.py:1902-1930`; `intake.py:145`; CLAUDE.md "Votes" (October 2026) | Every row carries votes (True, "Bears on this", "Matters here"), but they never move a score; importance, linkage and uniqueness are argued pages instead. Settled by the owner: votes decide attention, never validity. The app does let linkage votes set linkage when no sub-debate exists (`src/core/scoring/scoring-engine.ts:215`). |
| 3 | Same-meaning arguments ("Trump is unqualified" / "lacks experience") are grouped so they are not "counted twice" | Partly implemented | `similarity.py:48,52`; `site/grouping.html`; Uniq column | Near-duplicates are flagged (0.45) and a new post at 0.70 becomes a vote for the existing claim; a repeat already filed counts in full until a uniqueness page is argued (its truth multiplies the row). Nothing groups existing rows automatically. |
| 4 | Pros and cons on the same page, "Top reasons to agree" and "to disagree" | Implemented | `render_site.py:825-831` (`two_sided`); any `site/p/*.html` | Agree left, disagree right, each folded after the top 5 (`collapse_tables`, `:395`). |
| 5 | Each side "sorted by evidence quality" | Replaced by another mechanism (checked) | `render_site.py:572` | Sorted by the row's score, sign x (2 x Truth - 1) x Conf x Link x Imp x Uniq; evidence quality enters only through the reason page's own truth. |
| 6 | "Intelligent Deduplication": "System groups these, scores them once" | Partly implemented | `similarity.py:426`; `render_site.py` Uniq; `site/grouping.html` ("Grouping and placing move no score") | Detection exists and is published; scoring once requires an argued uniqueness page. Automatic merge of filed rows is deliberately absent. |
| 7 | "Users can flag common fallacies": ad hominem, false equivalence, strawman, appeal to emotion | Implemented (checked) | `vocab.py:414-460` (FALLACIES incl. `straw-man`, `emotion`, `false-equivalence`); `.github/ISSUE_TEMPLATE/contribute.yml` Kind of post | A post of kind `fallacy.<name>` is filed as a reason to disagree on the row's linkage or claim page. `fallacy.py` also flags nine by wording (`fallacy.py:23-42`; 2 built pages show "Possible fallacy"). |
| 8 | "Arguments flagged as fallacious receive lower scores" | Refused by design (checked) | `fallacy.py:3-4`; `vocab.py:414-416`; CLAUDE.md "Fallacies" | "A flag alone moves no score"; only the argued accusation moves the row, through linkage or truth. App: only a confirmed fallacy claim (ladder 0.95 to 0.25) lowers base truth (`src/lib/fallacy/claims.ts:105`). |
| 9 | Linkage scoring: "Even if this argument is true, does it actually support the conclusion?" | Implemented | `render_site.py:582` Link column; `evidence.FACTOR_START` | Every row has a Link factor read from its own argued linkage page, starting at DEFLINK 1. |
| 10 | "Precision Scoring": "Precise claims score higher. Vague claims get challenged" | Not implemented (checked) | searched `precis`, `vague`, `weasel`, `imprecis` in `tools/static-site/*.py`, `contribute.js`, `src/`: none relevant | No precision score, column or post kind. The nearest things are Claim Strength bands and General to Specific on topic pages, which place a claim but do not score its precision. |
| 11 | Submit arguments: "Add reasons to agree or disagree with any belief", "Attach evidence", "Link to supporting sub-arguments" | Implemented | `.github/ISSUE_TEMPLATE/contribute.yml`; `render_site.py:1936-2020`; `intake.py` | A form under every table opens a prefilled GitHub issue; intake opens a pull request. Every reason is its own page, so sub-arguments are filed on it. Needs a GitHub account (or Copy as text). |
| 12 | Rate quality: "Flag fallacies and imprecision", "Mark duplicate arguments" | Partly implemented | `vocab.py` (fallacy and uniqueness kinds); `intake.py:365` (`factor_page`) | Fallacies and repeats can be posted (a post about a row opens its uniqueness page). There is no way to flag imprecision (row 10). |
| 13 | "Every belief gets an overall score: +X (pro) / -Y (con)" | Implemented (checked) | `render_site.py:831`; `site/p/*.html` | "Weight for x · weight against y · net z" under the reasons, plus the truth score badge. |
| 14 | "Top arguments float to the top", "weak arguments sink", "everyone can see why" | Implemented | `render_site.py:395`, `:582`; `site/method.html` | Ranked by score with every factor in its own column, so the score multiplies out; method.html gives the formula. |
| 15 | "Duplicate arguments merged automatically" | Refused by design (checked) | `site/grouping.html` ("Grouping and placing move no score"); CLAUDE.md `similarity.py` | Only a new post is merged (into a vote). Filed rows are never merged by software; an argued uniqueness or equivalence page decides. |
| 16 | "Help Build This Platform" button | Implemented | `site/index.html` propose form; every page's forms | The equivalent is the propose-a-belief and add-a-row forms; the site has no "Help me" page (see Help me below). |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Decide whether precision is a factor** (row 10, 12; owner decision). Nothing scores vague against precise claims. Smallest step that moves no number: add a `challenge.vague` kind to `vocab.py` that files a reason to disagree on the claim's own page, and a phrase list for weasel words in `fallacy.py`. A precision multiplier would be a rule change.
- [ ] **Say on the page that duplicates are flagged, not merged** (rows 3, 6; work). The export promises automatic merging; the site flags at 0.45, turns new posts at 0.70 into votes, and leaves filed repeats at full weight until a uniqueness page is argued. `site/grouping.html` already says so; link it from `about.html`.
- Row 2 and row 5 are replaced on purpose (votes never move a score, CLAUDE.md October 2026); no work.

## Beliefs

Source: PBWorks export, Drive file 1ggzeSaQuPf-O_kktAqqoBV5VbimtZOLa (2026-03-12T02:51:27Z). Last edited: PBWorks header time=1207437837 (2008-04-05), by mike (the header predates the content, which is the 2026 topic template).

The export is not a belief list: it is the blank topic template filled in as "Topic: beliefs". The same layout was audited in full under "Page Design" in `out/b4-page-design-templates-1.md` (rows 1 to 22); line numbers below were re-checked in `render_site.py` today. No topic about beliefs is filed (`content/topics.csv` has no such key), so these rows are about the layout every positional topic page carries (`site/t/taxes.html`).

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A topic page for "beliefs" with Definition and Scope | Not implemented (checked) | `content/topics.csv` (searched `belief`, `reason`, `epistem`, `argument`: only `everyday-arguments`) | No topic page about beliefs as a subject; the layout exists for 104 other topics. |
| 2 | Topic Metrics: Importance 0-100 | Not implemented (checked) | `render_site.py:2278` | Left off on purpose until it has a computation. |
| 3 | Evidence Depth "Med", Controversy Rating 0-100 linked to ReasonRank | Replaced by another mechanism | `render_site.py:2287-2292` | Evidence Depth is a count of findings; Controversy is the share of beliefs with weight on both sides, not ReasonRank. |
| 4 | Spectrum 1 direction table, five bands, Position, Core Belief, Top Underlying Argument, Belief Score | Implemented | `render_site.py:2305-2343` | Same columns and bands on 23 positional topic pages. |
| 5 | Spectrum 2 bands Weak (20%), Moderate (50%), Strong (80%), Extreme (100%) | Replaced by another mechanism | `render_site.py:2344`; `tools/check_templates.py` | Renamed Modest, Moderate, Strong, Total; the template check fails Weak or Extreme. |
| 6 | Key insight: attacking only the Extreme version "is a straw man"; engage "the best version" | Not implemented (checked) | searched `straw`, `best version` in `render_site.py`: none in the topic caption | The caption explains the axis but not this rule. |
| 7 | Spectrum 3 engagement levels 1 to 4, pro and anti, with examples | Implemented | `render_site.py:2444-2456` | "The Engagement Landscape", same four levels, a section rather than a matching axis. |
| 8 | "Plotting a coordinate on each spectrum is what lets the system match beliefs" | Replaced by another mechanism | `render_site.py:2296-2302`; `similarity.py` | The address is Direction, Claim Strength, Specificity (engagement excluded); matching is by `similarity.py` plus argued equivalence pages. |
| 9 | Escalation Spectrum past level 4 | Not implemented (checked) | searched `escalation` in `render_site.py` | No pointer. |
| 10 | Foundational Assumptions in five position bands | Partly implemented (checked) | `render_site.py:2152` (`STACK_BANDS`), `:2394` | Three bands (oppose, mixed, support), not five. |
| 11 | Spectrum 4 Abstraction Ladder, general to specific, both sides | Implemented | `render_site.py:2359` | "Continuum 3: General to Specific" with branching rungs. |
| 12 | Core Values Conflict, "Advertised" and "Critics say the actual motivation is" | Implemented | `render_site.py:2424-2442` | Two columns from topic rows or the beliefs beneath. |
| 13 | Common Ground and Compromise | Implemented | `render_site.py:2459-2476` | Shared ground and compromise rows. |
| 14 | Evidence Ledger with a Quality percent "based on methodology, sample size, and reproducibility" | Replaced by another mechanism | `render_site.py:2478-2494`; `evidence.py` | Ranked by score with the finding's truth; quality enters as the evidence prior (source type, replications, agreement). Sample size is not an input. |
| 15 | Criteria "sorted by their community-assigned Objective Criteria Score" | Partly implemented (checked) | `render_site.py:2495-2512` | Same columns; Criteria Score is the criterion page's truth, not a community vote, and rows print in file order (`:2502`), not sorted. |
| 16 | Media "sorted by positivity score", with an Escalation column | Partly implemented | `render_site.py:2204-2223` | Escalation replaced by Quality; sorted by how much each work moved its pages. |
| 17 | Related Topics: parents, children, siblings, opposing | Implemented | `render_site.py:2225-2250` | Four columns. |
| 18 | Contribute through "Contact me" | Replaced by another mechanism | `render_site.py:2519`; `contribute.js` | Prefilled GitHub issue forms under every table. |

Drift: the live page (`pb/b5-features-overview/02-beliefs.txt`, page 21956921) is a "Belief Index", an A to Z list of several hundred belief and topic titles. No export of that index was found (title search for `Beliefs.html` returns only this file; full-text search for its first entry finds only the entry's own page). Its equivalent on the site is `site/all.html` (every page by kind) and the home search (`data/pages_index.json`); neither is alphabetical by letter.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Decide whether "beliefs" is a topic** (row 1; work). If the owner wants a topic about belief itself, add a row to `content/topics.csv` (no axis, a directory topic) and file `everyday-arguments` under it; otherwise nothing.
- [ ] **Add the straw-man key insight to the Claim Strength caption** (row 6; work). One sentence at `render_site.py:2344`. Same to-do as Page Design row 9.
- [ ] **Five bands in the assumption stack, sorted criteria, escalation pointer** (rows 9, 10, 15; work). Already listed under Page Design in `out/b4-page-design-templates-1.md`; do them once.
- [ ] **Topic Importance** (row 2; owner decision). Needs a rule; same as Page Design row 3.

## Generating beliefs

Source: PBWorks export, Drive file 1nSnpweYciyGIEd2USaCcywiUfZnM38CV (2026-03-12T03:24:50Z). Last edited: PBWorks save stamp 2025-11-28 (time=1764363948), by Mike.

The export is the blank belief template titled "Automating Belief Generation: How the ISE Maps Wikipedia to Arguments"; every table is empty and the reader's text stops inside Similar Beliefs. The template's sections are the same ones audited row by row under "Colorado Should" in `out/b4-page-design-templates-1.md` (rows 1 to 19), so they are summarised here, not repeated. The rows that matter for this batch are the title's claim and whether the site carries this belief.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A belief page "Automating Belief Generation: How the ISE Maps Wikipedia to Arguments" | Not implemented (checked) | searched `content/pages.csv` for `belief generation`, `automat` + `belief`, `Wikipedia` (15 rows, all citations) | No such belief is filed, so no page argues whether automated generation works. |
| 2 | Software that generates beliefs from a topic (implied by the title; spelled out on the live page) | App only (checked) | `src/app/api/debate-topics/generate/route.ts:8`; `src/features/debate-topics/ai-generator.ts:3-4,37` | The app asks a configured model for a whole debate-topic page from a topic name and stores it. It does not read Wikipedia categories or use per-type belief templates. The static site has no generator: every row is typed or posted (`intake.py`). |
| 3 | Header: Topic, Dewey number, Positivity -100% to +100% | Partly implemented (checked) | `render_site.py:718-728` | Topic and typed position print; no Dewey field on the static site (App only, `src/app/beliefs/[slug]/page.tsx:154`). |
| 4 | Argument Trees, recursive on truth, linkage and importance, with Total Pro and Total Con | Implemented | `render_site.py:825-831` | Two sides, row = sign x (2 x Truth - 1) x Conf x Link x Imp x Uniq, "Weight for x · weight against y · net z". |
| 5 | Columns Argument Score, Linkage Score, Impact; evidence columns Evidence Score, Type T1, Contributing Amount | Replaced by another mechanism | `tools/check_templates.py:27`; `docs/BELIEF_PAGE_RULES.md:92` | Retired vocabulary: the site shows Truth, Conf, Link, Imp, Uniq, Score; tiers T1 to T4 replaced by eighteen source types. |
| 6 | Objective Criteria, Core Values Conflict, Conflict Resolution (accept/reject, benefits/costs, compromise, obstacles, biases) | Implemented | `render_site.py:882-1014` | All present; Objective Criteria became a yardstick table and Advertised/Actual moved under Interests (see b4 Colorado Should rows 11 to 16). |
| 7 | Media Resources split by Books, Articles, Podcasts, Movies, Songs | Partly implemented | `render_site.py:1016-1033` | Supporting and Weakening tables with a Type column, not grouped by type; no Song filed. |
| 8 | General to Specific, upstream and downstream, "helps us avoid repeating debates, trace disagreements to their root" | Implemented | `render_site.py:1040-1047` | Upstream and Downstream sub-tables, two-sided; few pages fill them. |
| 9 | Similar Beliefs, more extreme and more moderate | Implemented | `render_site.py:1048-1052` | Two columns with an Equiv score from an argued equivalence page. |

Drift: the live page (`pb/b5-features-overview/03-generating-beliefs.txt`) is a full design for the generator: classify a Wikipedia page by category and NLP, fill per-type templates ("X is effective at...", "X caused Y"), and spawn subtopic beliefs, each its own scored page. The export carries none of that text, only the title. Note that a generated claim is a model's assertion, which CLAUDE.md says the published engine refuses to carry without a page arguing it.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **File the generation belief or retitle the export** (row 1; work). Either add "Belief pages can be generated automatically from Wikipedia topics" to `content/pages.csv` with its reasons (the app generator and the refusal to carry model-asserted numbers are both reasons), or tell the owner the export page is an empty template.
- [ ] **Decide whether the static site gets a generator** (row 2; owner decision). Generated rows would be drafts posted through intake like any other; whether to build one is a product choice. The app route exists and is unwired to the published site.
- Rows 3, 5 and 7 are already in the b4 Colorado Should to-do list (Dewey, retired columns, media grouping); do them once.

## This Site

Source: PBWorks export, Drive file 1DXlJcl6fqdQJa76uU9JQfxW6SFc9Nzp_ (2026-03-12T02:51:21Z). Last edited: PBWorks save stamp 2025-01-20 (time=1737340890), by Mike.

The export is the topic template applied to "The Idea Stock Exchange: A New Framework for Evaluating Ideas". Only the title, the Definition (cut off mid-word) and five links in the direction table are specific to this page; every other section is the template text audited under "Beliefs" above (rows 2 to 18) and under "Page Design" in `out/b4-page-design-templates-1.md`. Those rows are not repeated.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A topic page for the Idea Stock Exchange itself, with Definition and Scope | Not implemented (checked) | `content/topics.csv` (searched `idea stock`, `ise`, `site`: none) | No topic about the site. What the site is lives on `site/about.html` (two paragraphs and counts), not as a topic people take sides on. |
| 2 | Definition: arguments are "scattered across countless websites, forums, and social media", which makes them hard to weigh | Implemented | `site/about.html` ("each belief gets one page, with every reason for it and against it") | The site's answer to the stated problem: one page per belief, and a repeat post becomes a vote, not a second copy. |
| 3 | Beliefs about the site placed on the -100% to +100% direction table, each with its top argument and belief score | Not implemented (checked) | searched `content/pages.csv` for `Idea Stock Exchange`: one interest row (`organizations-like-idea-stock`), no belief | No belief argues for or against the ISE, so there is nothing to place. The export's five entries (Group Goals, help Mitt, State of the States, reasons, Kevin) are links to unrelated old pages, not claims. |
| 4 | Topic sections (metrics, three spectrums, assumptions, values, common ground, evidence, criteria, media, related, contribute) | Implemented | `render_site.py:2169-2519` | Built for every positional topic, not for this one; same statuses as "Beliefs" rows 2 to 18; they apply to every positional topic, not to one about the site. |

Drift: the live page (`pb/b5-features-overview/04-this-site.txt`) is the full essay the Definition was cut from, with "Core Features" (systematic categorization by type, visualization tools, conflict-of-interest labels, crowd-sourced fact-checking), "The Process" (consensus tracking over time) and "Market-Inspired Features" (metaphorical investing, performance metrics, reputation systems, consensus metrics). None of that is in the export, so it is not audited here; the investing and reputation promises are covered under "Idea Stock Exchange" below.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **File beliefs about the ISE itself** (rows 1, 3; work). Add a topic `idea-stock-exchange` (axis: favors structured, scored debate) to `content/topics.csv` and two or three beliefs such as "Scoring arguments by their reasons produces better public decisions than counting votes", argued both ways. This would also give the PBWorks feature pages a page where their claims can be argued.

## Idea Stock Exchange

Source: PBWorks export, Drive file 1K5elndXJZx9zJUMAMVe37hoDUm8WgdCh (2026-03-12T02:51:01Z). Last edited: PBWorks save stamp 2024-12-21 (time=1734820013), by Mike.

The export is the topic template applied to "Good Idea Promoting Algorithms", with one specific sentence in the Definition. The template sections are audited under "Beliefs" above (rows 2 to 18); only what is specific to this page is listed.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A topic page "Good Idea Promoting Algorithms" | Not implemented (checked) | `content/topics.csv` (searched `algorithm`: none); `content/pages.csv` (`algorithm`: two unrelated rows) | No topic or belief about idea-promoting algorithms. The site's own algorithms are described on `site/method.html`, not argued as a topic. |
| 2 | The ISE is "a platform for structured intellectual discourse" that turns "debates, conflict resolution, and decision-making" into collaborative work | Implemented | `render_site.py:825` (reasons), `:958` (Interests, conflict resolution), `:916` (costs and benefits); `site/about.html` | Each belief page carries reasons both ways, interests with shared ground and compromise, and costs and benefits. "Collaborative" is through GitHub issue forms (`contribute.js`, `intake.py`). |
| 3 | Topic template sections | Implemented | `render_site.py:2169-2519` | Built for every positional topic, not for this one; same statuses as "Beliefs" rows 2 to 18. |

Drift: the live page (`pb/b5-features-overview/05-idea-stock-exchange.txt`) carries the "core principles" the export cuts off: a Multi-Dimensional Scoring System of Linkage Strength (L), Logical Validity (LV) and Empirical Support (ES) aggregated into a Claim Score (C), and "community-driven voting and feedback integrate collective insights dynamically into the scoring system". The last is refused on the static site (`intake.py:145`, votes never move a score); Logical Validity as a separate factor exists only in the app (`src/core/scoring/all-scores.ts:268`). Neither is in the export.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **File "Good Idea Promoting Algorithms" as a topic or drop it** (row 1; work). Smallest change: one directory topic in `content/topics.csv` with the beliefs about the ISE proposed under "This Site" filed beneath it.

## Wikipedia for Debates

Source: PBWorks export, Drive file 1gzinwCp_SymdzG06ph1aO1dqcdZNE_w9 (2026-03-12T03:31:22Z). Last edited: PBWorks save stamp 2025-11-23 (time=1763920330), by Mike.

The export is the blank belief template titled "The Wikipedia for Debates: Where Conflicts Become Clarity", filed under "climate change > education". Its sections are the same as "Generating beliefs" rows 3 to 9 above and are not repeated.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A belief page "The Wikipedia for Debates: Where Conflicts Become Clarity" | Not implemented (checked) | searched `content/pages.csv` for `Wikipedia for debates`, `one page per`: none | Not filed, so the claim that a debate wiki turns conflict into clarity is not argued anywhere. |
| 2 | The idea itself: one page per debate, built collaboratively, like Wikipedia | Implemented | `site/about.html` ("each belief gets one page"); `contribute.js`; `intake.py` | One page per claim, any reader can post a row through a GitHub issue form; a repeat post becomes a vote, so a claim keeps one page. The app also calls its topic pages "Wikipedia-for-debates" (`src/features/debate-topics/ai-generator.ts:3`). |
| 3 | Filed under Topic "climate change > education" | Not implemented (checked) | `content/topics.csv:54` (`education`, no parent), `:68` (`climate`, parent `science`) | Both topics exist but neither is under the other, and the placement looks like a template leftover rather than a promise. |
| 4 | Belief template sections | Partly implemented | `render_site.py:718-1052` | Present, with the gaps listed under "Generating beliefs" rows 3, 5 and 7 (Dewey, retired columns, media grouping). |

Drift: the live page (`pb/b5-features-overview/06-wikipedia-for-debates.txt`) is the essay the title belongs to ("Wikipedia organized knowledge. We're organizing decisions", "One Page Per Decision", a problems table: scattered arguments, no quality filter, repetitive circles). None of it is in the export.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **File the "Wikipedia for debates" belief under a topic about the ISE** (rows 1, 3; work). One belief row in `content/pages.csv` under the `idea-stock-exchange` topic proposed under "This Site", instead of under climate or education.

## Code Instructions

Source: PBWorks export, Drive file 1iqRJ8X44vIDFo-vxjk2n56CK7gkgqd0g (2026-03-12T03:23:25Z). Last edited: PBWorks save stamp 2025-11-29 (time=1764435694), by Mike.

The export is the blank belief template titled "Instructions for Programmers: Argument Extraction, Decomposition, and Scoring", with a header link "View the full technical documentation on GitHub". The template sections are as under "Generating beliefs" rows 3 to 9. What the title and the GitHub link promise is checkable: that programmers have instructions for extracting, decomposing and scoring arguments.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Instructions for programmers on scoring | Implemented | `site/method.html` (#formula, #constants, #data); `tools/static-site/README.md`; `data/conformance_corpus.json`, `data/conformance_expected.json` (`conformance.py`) | The scoring rules, the five constants and the eighteen evidence tiers are published with a small corpus and its expected numbers, so a port in any language can be checked without reading the source. |
| 2 | Instructions for programmers on decomposition (posting a structured argument) | Implemented | `site/outline.html` #programs, #ai; `data/outline-spec.json`; `data/vocab.json` | A program writes a strict Reason Outline (every name exact, a mistake is a stop); every label, sign word and kind is published as data, and the AI section gives a prompt to paste. |
| 3 | Instructions for automatic argument extraction from natural language | App only (checked) | `src/lib/conversations/extract.ts:1-25`; used by `src/lib/conversations/import.ts`, behind `src/app/api/v1/conversations/route.ts` | The app mines candidate pro and con claims from imported conversations using argumentative markers ("because", "studies show"), each a candidate pending review. The static site has no extractor and no instructions for one (searched `extract`, `premise`, `indicator` in `tools/static-site/`). |
| 4 | "View the full technical documentation on GitHub" | Implemented | `site/method.html` (link to `github.com/myklob/ideastockexchange`) | The method page links the repository, where `tools/static-site/README.md` and `CLAUDE.md` are the technical docs. |
| 5 | A belief page under this title, argued both ways | Not implemented (checked) | searched `content/pages.csv` for `programmer`, `extraction`: none | The title is not filed as a claim. It reads as documentation rather than a belief, so filing it may not be wanted. |

Drift: the live page (`pb/b5-features-overview/07-code-instructions.txt`) is a full specification: conclusion and premise indicator words ("therefore", "because"), worked extractions, argument-type classification and scoring. None of that text is in the export. The indicator-word approach matches the app's `extract.ts` markers, not anything on the static site.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Publish extraction guidance for programs on the static site, or say there is none** (row 3; work). Smallest change: a paragraph in `site/outline.html` #programs (generated by `render_site.py:4315`) saying extraction is the poster's job, with the AI prompt as the supported route; or port the marker list from `src/lib/conversations/extract.ts`.
- [ ] **Retitle or drop the export page as a belief** (row 5; work). Tell the owner the export holds only an empty template under a documentation title.

## Help me

Source: PBWorks export, Drive file 1zqfXSqrzFbCaj1nGusHfhcIpcalrS6vs (2026-03-12T03:25:37Z). Last edited: PBWorks save stamp 2025-12-21 (time=1766289238), by Mike.

The export is the blank belief template titled "Help me"; nothing in it is specific to the page except the title and the GitHub link. This is the page the "Help Build This Platform" button on "2) Website Features and Functionalities" links to, so the one checkable promise is that a newcomer can find how to help.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A page telling a visitor how to help build the platform (the target of "Help Build This Platform") | Partly implemented | `site/about.html` ("Anyone can add a reason, a finding or a vote on any page"); `site/next.html`; every page's forms (`render_site.py:1936-2020`) | Readers are told how to add rows and are given a ranked list of what to argue next. There is no help-wanted page for code work: no list of open developer tasks, setup steps or skills wanted (searched `help`, `get involved`, `good first issue` in `site/*.html` and `render_site.py`). |
| 2 | "View the full technical documentation on GitHub" | Implemented | `site/method.html` (repository link) | The repository is linked; its README is the technical documentation. |

Drift: the live page (`pb/b5-features-overview/08-help-me.txt`) is a "Get Involved" page: four surfaces (GitHub repo, PBWorks wiki, ideastockexchange.org, Kialo) with their maturity, and concrete developer tasks (deduplication, the scoring recursion, belief-page rendering, setup time). It describes the repo as "Next.js, TypeScript, PostgreSQL"; the app uses SQLite through Prisma (CLAUDE.md), and the published site is the Python static build, which the live page does not mention. None of this is in the export.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Add a short "Help build it" section to `about.html`** (row 1; work). Two lines in `render_site.py`'s about page: readers start at `next.html` and the forms; developers start at the repository README and its open issues (`.github/ISSUE_TEMPLATE/bug-report.md`, `feature-request.md`). Point the PBWorks button at it.

## What Work

Source: PBWorks export, Drive file 1cvsF58VJH0iVOq9ne3GusfOD-pJDEpO- (2026-03-12T02:51:24Z). Last edited: PBWorks save stamp 2025-03-26 (time=1742959143), by Mike.

The export is the topic template applied to "What Work", whose only specific line is the Definition: "'What works' is better than Republican, Democratic, Liberal, or Libratarian dogmas." The template sections are audited under "Beliefs" above.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | The claim that "what works" beats party dogma, argued as a page | Implemented | `content/pages.csv` row `public-policy-driven-data`; `site/p/public-policy-driven-data.html` | Filed as the belief "Public policy should be driven by data and measurable outcomes rather than by ideology", with interests on both sides (for example "Politicians whose brand is ideological clarity..."). It reads 0.50 today. |
| 2 | A topic page for "What Work" | Replaced by another mechanism | `content/topics.csv` `evidence-and-process`; `site/t/evidence-and-process.html` | The belief sits under the directory topic "Evidence & Process" ("How public decisions should be made: on evidence..."), not under a topic of its own. |
| 3 | Topic template sections | Implemented | `render_site.py:2169-2519` | Built for every positional topic, not for this one; same statuses as "Beliefs" rows 2 to 18. |

Drift: the live page (`pb/b5-features-overview/09-what-work.txt`) was not compared row by row; the export's single claim is the one checked above.

To do (only for rows that are not Implemented or Refused by design):
- None. Row 2 is a reasonable replacement; if the owner wants "What works" as its own topic, it is one row in `content/topics.csv`.

## By Topic

Source: PBWorks export, Drive file 1e3Gy0izBXhG_rXk9MdzH2CeCFXQBjEMV (2026-03-12T02:50:51Z). Last edited: PBWorks save stamp 2025-11-22 (time=1763849425), by Mike.

The export is the topic template retitled "Topics A-Z" (breadcrumb "Page Design > Topics A-Z"). Its direction table is used as a navigation list: One Page Per Topic, One Page Per Belief, Spectrum Positions, Contact Me. As an index page, the row that matters is whether the site offers a browse-by-topic index.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | An index of topics ("Topics A-Z") | Implemented | `render_site.py:2532-2558` (`render_topics_index`, `directory`); `site/topics.html` | Every topic in its top-level category, categories and sub-topics each sorted by name, with a count of the beliefs beneath; empty categories are still listed. It is A to Z within each category, not one flat A to Z list. |
| 2 | Links from the index to "One Page Per Topic" and "One Page Per Belief" | Implemented | `site/topics.html` links to `t/*.html`; topic pages list their beliefs, `site/all.html` lists every page | Each topic has one page (104) and each belief one page; both are reachable from the index. |
| 3 | "Spectrum Positions": beliefs on a topic organized by position | Implemented | `render_site.py:2305-2343`; `site/t/taxes.html` | Positional topics place their beliefs in five direction bands. |
| 4 | "Contact Me to contribute" | Replaced by another mechanism (checked) | `site/t/taxes.html` ("Propose a belief", `belief.yml`); `.github/ISSUE_TEMPLATE/belief.yml` | A propose-a-belief form (a prefilled GitHub issue) on every topic page, not a contact page. Neither `site/topics.html` nor `site/index.html` carries the form today (searched `belief.yml`, `Propose`), although CLAUDE.md says the home page does. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Put the propose-a-belief form back on the home and topics pages, or correct CLAUDE.md** (row 4; work). CLAUDE.md says the form is "also on the home and topic pages"; the built `index.html` and `topics.html` have none. Touches `render_site.py:2532` and the home page renderer.
- If a flat A to Z list of topics is wanted (the export's title), it is a sorted list appended to `render_topics_index`.

## Alphabetical List of Topics

Source: PBWorks export, Drive file 1Z3xI4qZNzovDCTYm9O39Xe5bMjb9Nuwy (2026-03-12T02:50:48Z). Last edited: PBWorks save stamp 2025-11-22 (time=1763849401), by Mike.

The export is word for word the same as "By Topic" above (the topic template retitled "Topics A-Z"). Its rows are the same and are not repeated; the one index question specific to this title is whether the site offers an alphabetical list.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | An alphabetical list of topics ("Topics A-Z") | Partly implemented | `render_site.py:2541-2558` (`directory`); `site/topics.html` | Topics are sorted by name within their category, and categories by name, so a reader scans two levels, not one A to Z list. There is no letter index ("Jump to: A B C"). The home search (`data/pages_index.json`) finds a topic by name. |

Drift: the live page (`pb/b5-features-overview/11-alphabetical-list-of-topics.txt`) is a real A to Z index with a letter bar and several hundred old wiki topics (Abortion, Abraham Lincoln, ... ). Many of those topics are not filed on the site (104 topics today), which is a content gap rather than a feature gap.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Add a flat A to Z topic list with a letter bar** (row 1; work). Under the category directory on `topics.html`, list every topic sorted by name with anchors per letter. Touches `render_site.py:2532` only; no data change.

## clean slate

Source: PBWorks export, Drive file 1EnHABaY6cVmeuw6UTUVoXhQac9cmqTMH (2026-03-12T02:51:28Z). Last edited: PBWorks save stamp 2026-02-28 (time=1772320071), by Mike.

The export is the topic template for "clean slate" ("The Clean Slate Problem: Why We Keep Arguing Like We Have Amnesia"). Its direction table carries three real promises, each a link to a method page; the rest is the blank template audited under "Beliefs" above.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Arguments are not restarted from nothing: one place keeps what was argued ("Why We Keep Arguing Like We Have Amnesia") | Implemented | `site/about.html`; CLAUDE.md standing rule; `factcheck/apply.py:1-10` | One page per claim; every belief is published and no drafted argument is deleted, and a correction is filed as a reason to disagree, so the record accumulates. |
| 2 | "When a foundational assumption gets debunked, every argument that depended on it weakens automatically. No manual updating" | Implemented | `score_reference.py:145-175` (`truth`, `_contrib`); `render_site.py:729` ("Used on") | A row's Truth is the cited page's own computed score, evaluated recursively on every build, so arguing a premise down lowers every row that cites it and every belief above. Load-bearing premises also cap a belief (`render_site.py:942-951`). |
| 3 | Topic Overlap Scores "identify when two differently-worded arguments are making the same underlying claim and merge them" | Partly implemented | `similarity.py:48,52,426`; `contribute.js`; `intake.py`; `site/grouping.html` | Detected (0.45 flag, 0.70 merge). A new post at 0.70 is merged into the existing claim as a vote; claims already filed are flagged, not merged, and count in full until a uniqueness or equivalence page is argued. App: `calculateTopicOverlapScore` (`src/core/scoring/all-scores.ts:646`) computes a token-overlap uniqueness, used by `/api/scoring` and the belief page. |
| 4 | "A thousand people asserting the same point registers as one argument with strong support, not a thousand separate entries" | Partly implemented | `intake.py:145, 998`; `render_site.py:1737` (VOTE_NOTE) | The thousand become one row plus a thousand votes, so repetition never inflates the score (the first half holds). The votes are shown but add no "support" to the score: votes never move a score, settled by the owner (CLAUDE.md, October 2026). |
| 5 | "ReasonRank surfaces the strongest arguments on both sides first", so a newcomer meets the best reasoning first | Implemented | `render_site.py:572` (`side_order`), `:395` (`collapse_tables`), `:825-830` | Both sides are ranked by row score and the top five are shown, the rest folded. On the static site the ordering is the row score, not ReasonRank; ReasonRank there is the "Most relied on" walk (`reasonrank.py`), which ranks pages by how much depends on them. |
| 6 | Topic template sections | Implemented | `render_site.py:2169-2519` | Built for every positional topic, not for this one; same statuses as "Beliefs" rows 2 to 18; no topic "clean slate" is filed (searched `content/topics.csv` for `clean`, `slate`, `amnesia`: none). |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Say on the page that repeats are flagged and merged only at intake** (rows 3, 4; work). The PBWorks promise is "merge them"; the site merges a new post but not filed rows. One sentence in `site/grouping.html` (`render_site.py:3861`) already nearly says it; add that filed near-duplicates keep full weight until a uniqueness page is argued, so the claim "repetition is not confirmation" holds only for new posts.
- [ ] **Name the ordering rule where ReasonRank is promised** (row 5; work). The PBWorks page credits ReasonRank with ordering; on the site that is the row score. A line on `method.html#reasonrank` saying "reasons are ordered by score, not by ReasonRank" prevents the mix-up. Touches `method.py`.

