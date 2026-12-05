# Batch b5-features-overview-2: debate reform, taking part, markets, about pages

Built site checked: `SCRATCH/site/` (fresh build). Skeptic re-check 2026-11-28 against master 47f5535 and `SCRATCH/site-now/`: `market.py` and `views.py` landed after this file was written, which changed Buy stock rows 1 and 2 and Solutions rows 5 and 6; other `render_site.py` lines have shifted by up to about 35. Paths are under `tools/static-site/` unless they start with `site/`, `src/`, `.github/`, `prisma/` or `docs/`. Topic-template and belief-template section statuses already set in `SCRATCH/out/b5-features-overview-1.md` ("Beliefs" rows 2 to 18, "Generating beliefs" rows 3 to 9) are referred to rather than repeated.

## Debate Reform

Source: PBWorks export, Drive file 1Oy7Dp8ZXe_szyqQHZZ99pmhykyb70kji (2026-03-12T02:50:54Z). Last edited: PBWorks save stamp 2025-12-07 (time=1765149090), by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A topic page "Debate Reform: Organizing Truth-Seeking Conversations" with a Definition | Not implemented (checked) | `content/topics.csv` (searched `debate`, `reform`, `truth-seeking`: none); nearest is `evidence-and-process` | No topic about debate reform. The site's own case for itself is `site/about.html` and `site/method.html`, not a topic people take sides on. |
| 2 | Five beliefs placed on the direction table: "Current Debate Systems Are Designed to Manipulate, Not Inform", "Linking Evidence to Conclusions Would Automatically Update Truth", "Grouping Similar Arguments and Detecting Fallacies Would End Repetitive Debates", "Evidence Tiers and Objective Criteria Would Make Quality Visible", "Wikipedia, Google, and Stack Overflow Already Proved This Model Works" | Not implemented (checked) | searched `content/pages.csv` for `manipulate`, `automatically update`, `repetitive`, `quality visible`, `Stack Overflow`: no such belief (only unrelated rows) | None of the five is filed, so none has a page, a score or reasons either way. |
| 3 | The mechanism the second title names: strengthen or weaken evidence and every conclusion resting on it updates | Implemented | `score_reference.py:145` (`truth`, recursive), `:159-176` (`_contrib`); README guarantees | Every score is recomputed from the graph on each build, so a finding argued down lowers every page that cites it. Nothing is stored. |
| 4 | Retraction weakening what rests on a source (implied by the second title; spelled out on the live page as a "T0 retraction tier") | Partly implemented (checked) | `vocab.py:177` (`challenge.retracted`); `outline_names.py:260` ("Retracted"); app `src/core/scoring/evidence-exposure.ts:11-21` | On the static site a retraction is a post, a reason to disagree filed on the finding's truth, and it moves scores only once argued. There is no retraction tier among the eighteen evidence tiers. The app tracks a FALSIFIED status that counts a row at 0 and shows retraction exposure (App only). |
| 5 | Grouping duplicates and detecting fallacies (third title) | Partly implemented | `similarity.py`; `fallacy.py:1-5,22-26`; `site/grouping.html` | Near-duplicates are detected and published, a duplicate post becomes a vote, and fallacies are flagged by wording; by the owner's direction a flag moves no score and filed rows are never merged by software. |
| 6 | Evidence tiers and objective criteria make quality visible (fourth title) | Implemented | `evidence.py` (eighteen tiers); `render_site.py` Objective Criteria and Evidence sections | Each finding's source type sets where its page starts and prints on the row; objective criteria are a section on every belief and topic page. |
| 7 | Topic template sections (metrics, four spectrums, assumptions, values, common ground, evidence ledger, criteria, media, related topics, contribute) | Partly implemented | `render_site.py:2169-2519` | Same statuses as "Beliefs" rows 2 to 18 in `b5-features-overview-1.md` (no Importance metric, Spectrum 2 renamed Modest to Total, three assumption bands not five, criteria not sorted). |
| 8 | Related Topics lists the five essays as Parents, Children, Siblings and Opposing | Not implemented | see row 2 | Nothing to link, since none of the five is filed. The placement (an essay as "parent" of the topic) reads as a template leftover. |
| 9 | Contribute: "Contact me to add beliefs ... GitHub for technical implementation" | Replaced by another mechanism | `render_site.py:2519`; `.github/ISSUE_TEMPLATE/belief.yml`; `contribute.js` | A propose-a-belief form and per-table row forms open prefilled GitHub issues; the repository link is on `site/method.html`. |

Drift: the live page (`pb/b5-features-overview/13-debate-reform.txt`) is a different page, an introduction to a five-essay series that names an evidence ledger, a "T0 retraction tier" and an "audit lock". The export is the topic template filled with the five essay titles, so rows 2, 4 and 8 rest on the titles only.

To do:
- [ ] **File the five debate-reform essays as beliefs** (rows 1, 2, 8; work). Add a `debate-reform` topic to `content/topics.csv` (under `evidence-and-process`) and the five titles as beliefs in `content/pages.csv`, so the site's own premises are argued both ways like any other claim; then `sync_content.py --to-workbook` and `--check`.
- [ ] **Decide whether a retraction is an evidence tier or only a post** (row 4; owner decision). Today a retraction moves nothing until argued; a tier that starts a retracted finding at 0 would change published numbers. Touches `evidence.py`, `conformance.py --write`.

## Problems

Source: PBWorks export, Drive file 1oig6lOY5pVwV2F8_buuDNjMKnNu78_wH (2026-03-12T02:51:13Z). Last edited: PBWorks save stamp 2026-03-01 (time=1772320223), by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A topic page "The Problem: Why Online Debate Is Broken" under "Topic Drift" | Not implemented | `content/topics.csv` (searched `problem`, `drift`, `debate`: none) | No such topic. The diagnosis lives in prose on `site/about.html`, not as a topic people argue. |
| 2 | "One Page Per Belief: keeps arguments from fracturing across threads" | Implemented | `site/about.html` ("each belief gets one page"); `intake.py` (duplicate post becomes a vote); `contribute.js` (checks `data/claims_index.json`) | Every claim has one page `p/<key>.html`; a new post that repeats a filed claim is turned into a vote for it rather than a second page. |
| 3 | "One Page Per Topic: prevents topic drift and redundant re-litigation" | Implemented | `render_site.py:2169-2519`; `site/t/*.html` (104 topic pages); `site/topics.html` | One page per row of `content/topics.csv`, every belief filed under exactly one topic. |
| 4 | "ReasonRank: replaces engagement metrics with evidence quality scoring" | Implemented (checked) | `score_reference.py:159-176` (recursive score); `reasonrank.py:1-30`; `render_site.py:1297` | Rankings use the computed truth score, never views or clicks (the site counts none). ReasonRank as a network walk is shown on each page as "Relied on", and is a measure of dependence, not of quality. |
| 5 | "Importance Scores: weights arguments by how much they actually matter" | Implemented (checked) | `score_reference.py:172-176` (Imp factor); `build_pages.py:193` | Every row's Imp is the truth of its importance page (the most valid interest it bears on) or the neutral constant. |
| 6 | "Redundancy Scoring: groups synonymous arguments so repetition does not masquerade as consensus" | Partly implemented | `similarity.py`; `render_site.py:835` ("Wording overlap, unargued"), `:1402`; `site/grouping.html` | A repeat filed as a separate row counts in full until a uniqueness page is argued; the computed overlap is printed beside the totals but read by no score. Only a new post is merged (into a vote). |
| 7 | Children topics "Echo Chambers", "Polarization", "Topic Overlap Scores" | Not implemented (corrected) | `content/topics.csv`; `src/app/algorithms/topic-overlap/page.tsx:1-24` (prose explainer, no computation) | No such topics are filed. A topic overlap score is computed, though: the app's `calculateTopicOverlapScore` (`src/core/scoring/all-scores.ts:646`, used by `src/app/api/scoring/route.ts:53` and `src/features/belief-analysis/data/fetch-belief.ts`), and on the static site `similarity.py` wording overlap; the explainer page itself is prose. |
| 8 | Topic template sections and "Contact me" | Partly implemented | `render_site.py:2169-2519` | As "Debate Reform" rows 7 and 9. |

Drift: the live page (`pb/b5-features-overview/14-problems.txt`) is an essay ("The Places We Discuss Ideas Are Paid to Hold Attention") listing five failures; the export is the topic template with the five design responses in the direction column. The direction placement (One Page Per Belief at -100%) is a template leftover, not a promise.

To do:
- [ ] **Make the computed overlap discount a published rule beside the argued one** (row 6; owner decision). Repeats count in full until a uniqueness page is argued. Printing a "deduplicated" total beside the argued total, as `tally.py` does for volume, would let the two be compared on real pages; touches `render_site.py`, `similarity.py`.
- [ ] **File the problem topic and its children** (rows 1, 7; work). Add `online-debate-problems` with `echo-chambers` and `polarization` under it in `content/topics.csv`, so beliefs about the failures the site answers have a home.

## Solutions

Source: PBWorks export, Drive file 1bmr9eGlikhGjzaQLp3uoj09Be9CspRsc (2026-03-12T03:29:00Z). Last edited: PBWorks save stamp 2026-02-22 (time=1771804315), by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A belief page "The Standard" with the six mechanisms as its reasons, argued both ways | Not implemented (checked) | searched `content/pages.csv` for `the standard`, `canonical home`, `conflict resolution`, `cost-benefit`: no such belief | Not filed. The export lists the same six rows under both Agree and Disagree, so the page is a stub; the site's mechanisms are explained on `site/method.html` rather than argued as a belief. |
| 2 | "linkage between arguments and evidence" | Implemented | `score_reference.py:159-176`; `render_site.py:825` (Link column), `:845` (Evidence Ledger, "Bears on") | Every reason and finding row has an argued Link factor and names the claim it bears on. |
| 3 | "grouping similar ways of saying the same thing to reduce redundancy" | Partly implemented | `render_site.py:1216` ("Ways of Saying the Same Thing"), `:1049` (Similar Beliefs); `similarity.py` | Equivalent wordings are listed with an argued Equiv score; overlap is detected but a filed repeat counts in full until a uniqueness page is argued (see "Problems" row 6). |
| 4 | "identifying the best objective criteria for measuring the strength of beliefs" | Implemented | `render_site.py:884` (Objective Criteria); topic `criteria` section (`ise_tables.py:70`) | Each criterion is a claim with its own page and an argued truth score; beliefs and topics both carry the table. |
| 5 | "automating conflict resolution between those who agree and disagree" | Implemented (corrected) | `render_site.py:958` ("Interests, Not Positions"); topic Common Ground (`render_site.py:2459-2476`); `views.py`; `site-now/resolve.html`, `motives.html`, `gain.html`, `factors.html` | Interests, shared ground, compromise and obstacles are tables on every belief page, and the resolve views regroup them across beliefs (primary interest by validity x drives; ease of resolution = best compromise's score x (1 - mean obstacle score), 0.50 with none). The views say "No software settles a conflict"; nothing is automated beyond scoring and ranking. |
| 6 | "automating cost-benefit analysis" | Partly implemented (corrected) | `render_site.py:916` ("What Acting On This Would Cost and Gain"); `views.py` (`RULES`); `site-now/costs.html`; app `src/core/scoring/cba-scoring.ts`, `/cba` | The static site lists costs and benefits per belief and, in `costs.html`, every belief's predicted values (estimate x the row page's truth as likelihood), filed by unit and added only within one unit. All are point estimates (`mag_low`, `mag_high` empty, CLAUDE.md open decision 3), and there is no single net figure across units by design. The app runs a separate three-factor CBA engine. |
| 7 | "continual improvements to the hundreds of algorithms" as "new evidence is evaluated" | Implemented | `score_reference.py:145` (scores recomputed every build); `factcheck/` (`batches.py`, `verdicts.py`, `apply.py`); `conformance.py` | Every number is recomputed from the tables on each build, published rows are re-checked by fact-check runs, and a rule change requires a reviewed conformance diff. |
| 8 | Belief template sections (Argument Score, Linkage Score, Impact; Evidence Score, Type T1, Contributing Amount; Objective Criteria; Core Values; Conflict Resolution; Media by type; General to Specific; Similar Beliefs) | Partly implemented | `render_site.py:825-1052` | Same statuses as "Generating beliefs" rows 3 to 9 in `b5-features-overview-1.md` (retired score columns, media not grouped by type, no Dewey). |

Drift: the live page (`pb/b5-features-overview/15-solutions.txt`) is an essay "How the Idea Stock Exchange Fixes This" naming three mechanisms (Order, Automated Scoring with linkage, importance and duplication scores, and a third); the export is the belief template "The Standard". The live text's "a thousand people saying the same thing ... registers as one argument with a thousand endorsements" is what the static site does for new posts only (`intake.py`).

To do:
- [ ] **File "The Standard" as a belief with distinct reasons each way** (row 1; work). Write the six mechanisms as atomic claims for, and real objections against (for example that computed scores invite gaming), in `content/pages.csv` and `content/edges.csv`.
- [ ] **Give costs and benefits a range** (row 6; owner decision). Already open decision 3 in CLAUDE.md: `mag_low` and `mag_high` exist and are empty.

## Online Debate

Source: PBWorks export, Drive file 1bv7Qj6FQ-C7SfxqcnEoEPWq5cAKHYBfW (2026-03-12T03:27:47Z). Last edited: PBWorks save stamp 2006-10-27 (time=1161919547), by myclob; the body is the current belief template, so the stamp predates the text.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A belief page "Online Debate" filed under "Reasons > Algorithm" | Not implemented (checked) | searched `content/pages.csv` for `online debate`, `algorithm`; `content/topics.csv` for `reasons`, `algorithm`: none | Not filed. The page has no claim beyond its title, so there is nothing yet to argue. |
| 2 | Belief template sections, all empty | Partly implemented | `render_site.py:825-1052` | Same statuses as "Generating beliefs" rows 3 to 9 in `b5-features-overview-1.md`. A belief with empty sections would publish as a draft naming what it lacks (`render_site.py:1070`, `:1076`). |

Drift: the live page (`pb/b5-features-overview/16-online-debate.txt`) is the 2006 essay ("an Algorithm that promotes quality arguments similar to the way that Google promotes quality websites", "re-use information to support multiple different beliefs"). Neither is in the export. Both are done on the static site: rankings by computed score, and one claim page read by every page that cites it ("Where This Page Is Used", `render_site.py:1237`).

To do:
- [ ] **Turn the 2006 Online Debate essay into an argued belief** (row 1; work). File "An online debate site should rank arguments by computed strength, not by votes or recency" with the essay's reasons, so the page has content rather than an empty template.

## Colaborative Debate

Source: PBWorks export, Drive file 17CQP21ChnMK_5InN5NVNm-pt3HWGXj1I (2026-03-12T03:23:26Z). Last edited: PBWorks save stamp 2025-05-16 (time=1747359843), by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A belief page "Colaborative Debate", topic "[Category]" | Not implemented (checked) | searched `content/pages.csv` for `collaborative`, `colaborative`: none | Not filed; the export is the empty belief template with only the title filled. |
| 2 | Belief template sections, all empty | Partly implemented | `render_site.py:825-1052` | As "Online Debate" row 2. |

Drift: the live page (`pb/b5-features-overview/17-colaborative-debate.txt`, "Revolutionizing Collaborative Debate") is a specification (beliefs, arguments, evidence, assumptions and stakeholder interests broken out; roles for fact-checking, logic validation, media curation and rephrasing; each argument assessed on logical soundness, empirical verification and impact). None of it is in the export, so none of it is audited here. The roles it names map to the static site's post kinds (`vocab.py`) and the work queue (`site/next.html`) if the owner wants that page audited.

To do:
- [ ] **Re-export or retire "Colaborative Debate"** (row 1; work). The export holds an empty template while the live page holds a full specification; whichever the owner means to keep should be the one in the export, and the misspelt title fixed.

## Buy stock in an idea

Source: PBWorks export, Drive file 104Oa9lfK0a2D4Dz9JXPErJds1zaJSI_r (2026-03-12T02:50:51Z). Last edited: PBWorks save stamp 2025-11-17 (time=1763386379), by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | That a reader can "buy stock in an idea" (the page's title and Definition) | Implemented (corrected) | `market.py:1-60`, `:119` (`price`); `render_site.py:3585` (`render_invest`), `:822` (link from every belief page); `.github/ISSUE_TEMPLATE/stake.yml`; `site-now/invest.html`, `site-now/bets.html` | Since `market.py` landed, the static site sells play-money shares: a share for costs the belief's truth score and a share against costs 1 minus it, every GitHub account starts with 10,000 play dollars, and dated predictions take pooled bets. Stakes go through a prefilled issue (`stake.yml`) into `content/stakes.csv`, absent until the first stake. The app separately runs an LMSR play-money market (`src/lib/markets/lmsr.ts:51`, `prisma/schema.prisma` `MarketContract`). |
| 2 | Market price as a reading of an idea's value (implied by "stock") | Refused by design (corrected) | `market.py:3-7` ("data flows one way"); `test_market.py:239` (`test_no_scorer_reads_the_ledger`); `docs/MARKET_LAYER_SPEC.md` "The Firewall"; `tests/unit/lib/markets/market-firewall.test.ts` | Both implementations refuse it. On the static site the price is the truth score and money never moves it ("a billion play dollars on a false claim moves its truth score by nothing"); the app's market settles against the engine's score. Matches the owner's direction that popularity may decide attention, never validity. |
| 3 | A topic page "Buy stock in an idea" with the topic template | Not implemented (checked) | `content/topics.csv` (searched `stock`, `market`, `invest`: none) | No such topic, and no belief argues whether idea markets work. Template sections otherwise as "Debate Reform" row 7. |

Drift: the export holds only the first line of the Definition. The live page (`pb/b5-features-overview/18-buy-stock-in-an-idea.txt`) goes on to three designs (price at the percentage who agree plus a three-cent service fee; rate an idea on clarity, logic, practicality, fairness and peace-promotion from 1 to 10 with reasons voted to the top; a free market). Not audited, since the export does not carry them; none of the three is what the app built (an LMSR market settled on the computed score).

To do:
- [ ] **File "Buying stock in an idea" as a topic with the market question argued** (row 3; work). One belief ("A market in beliefs, priced at their computed scores, would improve how ideas are judged") with the firewall and the play-money `invest.html` and `bets.html` views as reasons, under a new topic in `content/topics.csv`.
- [ ] **Re-export "Buy stock in an idea"** (drift; work). The export lost the page body after its first sentence; the owner should confirm which of the three designs is current before any of it is audited.

## my positions

Source: PBWorks export, Drive file 1gOI3ZE4BVCiG973qFgAGCqoRt0EsojQu (2026-03-12T02:51:32Z). Last edited: PBWorks save stamp 2026-03-01 (time=1772381647), by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A page of the owner's positions (the title) | Partly implemented (corrected) | `render_site.py:4551` (`render_user`, moved); `site/u/myklob.html`; `content/votes.csv` | The maintainer's page lists what he built, where to reach him and every vote he cast (two today, both "agree"); there is no list of positions he holds with his reasons, and by design a vote moves no score (`render_site.py:3881`). |
| 2 | A topic "my positions" under "debate" whose Definition is the claim "We will never fix our country until we fix the underlying infrastructure of how we debate" | Not implemented | searched `content/pages.csv` for `infrastructure of how we debate`, `fix our country`; `content/topics.csv` for `debate`: none | The claim is not filed, so it has no page and no reasons either way. |
| 3 | Related topics: persuasive essay, propaganda, advertising, Republicans, Democrats, Fox News | Not implemented | `content/topics.csv` (searched each name: none); `content/pages.csv` (`propaganda`, `persuasive essay`: none) | No such topics. `news-and-media` and `elections` are the nearest existing topics. |
| 4 | Related: templates, conflict resolution, cost-benefit analysis | Implemented | `templates/`; `render_site.py:916` (costs and benefits), `:958` (interests) | These are features of every belief page rather than topics; nothing links them as related topics. |
| 5 | Topic template sections | Partly implemented | `render_site.py:2169-2519` | As "Debate Reform" row 7. |

Drift: the live page (`pb/b5-features-overview/19-my-positions.txt`) is the "About the ISE" essay (the persuasive essay is "propaganda", pro and con arguments "on the exact same page", "a recursive system that mathematically ties the strength of a belief to the strength of its evidence"). The export carries only its first sentence, as the Definition, and the "Myclob" export (below) is an empty template, so the essay is in neither export and is not audited.

To do:
- [ ] **File the founding claim as a belief** (row 2; work). "The country cannot fix its policy disagreements until it changes how public debate is structured" under a new debate-reform topic (see "Debate Reform" to-do), with reasons both ways.
- [ ] **Let the maintainer's page show positions, not only votes** (row 1; work). A "Positions" table on `u/<login>.html` listing beliefs the user has voted agree or disagree on beside each belief's computed score would make the vote-versus-score gap visible per person; touches `render_site.py` `render_user`.

## Myclob

Source: PBWorks export, Drive file 1CGrYpU39Sd_uphmShllMgw-KuJqLo_Pf (2026-03-12T03:27:24Z). Last edited: PBWorks save stamp 2026-03-02 (time=1772464979), by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A page "About the Idea Stock Exchange" | Replaced by another mechanism (corrected) | `site/about.html` ("What this site is"); `render_site.py:3023` (`render_about`, moved) | The static site has a two-paragraph about page with live counts (245 beliefs, 89 topics, 91 complete) and links to the method, lists, vocabulary and contributors pages. It is prose, not a belief page. |
| 2 | Filed as a belief under "propaganda > advertising", with the belief template | Not implemented | `content/pages.csv`, `content/topics.csv` (searched `propaganda`, `advertising`, `about the idea stock`: none) | "About the Idea Stock Exchange" is a title, not a claim, so there is nothing to argue; no propaganda or advertising topic exists. |
| 3 | Belief template sections, all empty | Partly implemented | `render_site.py:825-1052` | As "Online Debate" row 2. |

Drift: the live page (`pb/b5-features-overview/20-myclob.txt`) is the full "About the Idea Stock Exchange" essay (pro and con on the same page, a recursive score tying a belief to its evidence, changing a fact updates every conclusion connected to it). The export is an empty template, so the essay's promises are not audited here; the main ones are implemented (see "Debate Reform" row 3 and "Problems" row 2).

To do:
- [ ] **Re-export "Myclob" with its essay** (row 2; work). The export lost the page body; once the owner confirms the essay is current, its claims ("persuasive essays that exclude counter-evidence are propaganda") can be filed as beliefs rather than kept as an about page.

## Contact Me

Source: PBWorks export, Drive file 1EflmDOnfnTSn5rR4FvgkcuNCuvmj8XDw (2026-03-12T02:50:53Z). Last edited: PBWorks save stamp 2026-03-03 (time=1772503362), by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A place to "reach out on any of these platforms" to "contribute, collaborate, or just argue about it" | Implemented | `content/users.csv` (`about`, the Definition's words verbatim); `content/user_links.csv` (13 platforms in three groups); `render_site.py:3846-3857`; `site/u/myklob.html` | The maintainer's page carries the same introduction and the platform tables (Social and discussion, Long-form content, Technical and platform), each with Best for and Link. |
| 2 | Reachable from every page (the PBWorks pages end "Contact me to add beliefs ...") | Implemented | every built page's footer, "Built and maintained by" linking `u/myklob.html` | Every footer links the maintainer's page. Adding content goes through the forms instead (see row 3). |
| 3 | Contact as the way to "add beliefs, strengthen arguments, link new evidence, or propose objective criteria" | Replaced by another mechanism | `.github/ISSUE_TEMPLATE/contribute.yml`, `belief.yml`; `contribute.js`; `intake.py` | Each table has a form that opens a prefilled GitHub issue; intake files it as a pull request or a vote. The app has `/contact` (`src/app/contact/page.tsx`). |
| 4 | Filed as a topic under "Idea Stock Exchange", with the topic template | Not implemented (checked) | `content/topics.csv` (no `idea-stock-exchange` topic) | A contact page is not a topic people take sides on; the template here is a leftover. |

Drift: the live page (`pb/b5-features-overview/21-contact-me.txt`) has the platform tables the export's Definition introduces and then loses; `content/user_links.csv` matches the live tables.

To do:
- [ ] **Re-export "Contact Me" as a plain page** (row 4; work). The export wraps the contact list in the topic template and cuts it off; the static site already has the right shape (`u/myklob.html`), so only the wiki copy needs fixing.

## DebateQuestions

Source: PBWorks export, Drive file 122uL6B9qYfjzSFzOHVBUElT_LggYLGkQ (2026-03-12T02:50:54Z). Last edited: PBWorks save stamp 2026-02-15 (time=1771187814), by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Five 2008-campaign debate questions placed on the direction table as "Core Belief / Claim" | Refused by design (checked) | `docs/BELIEF_PAGE_RULES.md:55-57` (Rule 3, atomic propositions); `content/pages.csv` (searched `Schiavo`, `Communion`, `Giuliani`, `Bill Clinton`: none) | A question cannot carry a truth score, so the site files only claims someone can agree or disagree with. None of the five has been rewritten as a claim. |
| 2 | A question attached to a belief, to open the debate | Implemented | `render_site.py:1738-1753` (`invitation`, the `question` column) | A belief may carry a `question` (and `hook`, `ask`) printed in its invitation block above the tables; the question frames the page, the belief is the claim scored. |
| 3 | A topic "DebateQuestions" with the topic template | Not implemented | `content/topics.csv` (searched `question`: none) | No such topic; the template here is filled with nothing but the five questions. |

Drift: the live page (`pb/b5-features-overview/22-debatequestions.txt`) is a longer list of the same questions grouped by subject (Abortion, Iraq, Immigration, Stem Cells, Taxes and others); the export keeps five of them in the template's direction column, where their placement means nothing.

To do:
- [ ] **Turn the debate questions into claims or drop them** (rows 1, 3; work). Each question that still matters ("Should Congress have acted in the Terri Schiavo case?") can become a belief with the question in its `question` column; the rest are 2008 campaign artifacts.

## About

Source: PBWorks export, Drive file 1km2tY6un1tygwggjQegNdVSRIVSgqmMx (2026-03-12T02:31:06Z). Last edited: PBWorks save stamp 2006-07-28 (time=1154102490), by myclob.

No rows. The page is a 2006 personal note ("My experience with electromneyin2008.com") about blogging for a campaign site and backing up press releases and photos. It predates the Idea Stock Exchange and makes no checkable promise about what the site does. The site's own about page is `site/about.html` (see "Myclob" row 1).

Drift: the export and the live page (`pb/b5-features-overview/23-about.txt`) match.

No to-do. The owner may want this page unlinked from anything that presents it as the site's "About" page.

## AmericanScoreCard

Source: PBWorks export, Drive file 1uuXgMnUFjctFghS37s98vqW_UwtFiC49 (2026-03-12T03:21:52Z). Last edited: PBWorks save stamp 2025-11-23 (time=1763874868), by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A belief page "America should adopt a comprehensive scorecard measuring national progress across human development, economic vitality, environmental health, and social cohesion, not just GDP" | Implemented (checked) | `content/pages.csv:1370` (`america-adopt-comprehensive-scorecard`, 46 rows in `content/edges.csv`); `site/p/america-adopt-comprehensive-scorecard.html` | Published with reasons both ways (GDP measures activity not well-being; a scorecard is too complex, would become a political football), an Evidence Ledger and Interests, and marked draft: "Still needs: objective criteria, testable predictions or a falsifiability test, costs and benefits". |
| 2 | Filed under "interests > cost-benefit analysis" | Replaced by another mechanism | `content/pages.csv` topic column `evidence-and-process`; breadcrumb "Government > Evidence & Process" | Filed under Evidence & Process, whose definition names scorecards; no topic named interests or cost-benefit analysis exists. |
| 3 | Argument Trees with Total Pro and Total Con | Partly implemented | `site/p/america-adopt-comprehensive-scorecard.html` ("Weight for 0.00 · weight against 0.00 · net +0.00", truth 0.49) | The tables and totals are there, but every reason is unargued, so each contributes exactly 0 and the belief sits near 0.50. That is the published rule (CLAUDE.md, "The rule that keeps being rediscovered"); the tally printed beside it counts the reasons. |
| 4 | Objective Criteria, Conflict Resolution (benefits and costs), Media, General to Specific, Similar Beliefs | Partly implemented | same page: sections present are Argument Trees, What Would Change the Answer, Evidence Ledger, Interests, Related Beliefs, "Not filled in yet" | The page names the missing sections rather than showing them empty (`render_site.py:1070`). Template statuses otherwise as "Generating beliefs" rows 3 to 9 in `b5-features-overview-1.md`. |

Drift: the live page (`pb/b5-features-overview/24-americanscorecard.txt`) is a long page with a "Four Dimensions" metrics table (life expectancy, mental health, substance abuse, educational attainment and more, each with a current trend). The export is the empty belief template with the title. The filed reasons on the site match the live page's arguments rather than anything in the export.

To do:
- [ ] **Finish the scorecard belief** (rows 3, 4; work). Add objective criteria (the four dimensions' metrics are natural yardsticks), predictions, costs and benefits, and argue the existing reasons so they carry weight; all in `content/edges.csv` and `content/pages.csv`.
