# Batch b9: uncrawled method pages

Checked against master at `f8dd62d` (2026-11-28) and the build in `SCRATCH/site-now/`. Line numbers in
`tools/static-site/render_site.py` moved while this batch ran (master advanced twice), so each cite also names the
constant or section heading it points at. Export texts are in `SCRATCH/export/b9-uncrawled-method-pages/`.

Skeptic re-check 2026-12-05 against master 5b1540f plus the Dewey numbers in `content/topics.csv` (build `SCRATCH/dewey-build/`): 44 rows looked at, 17 corrected. Most corrections are Topic Template parts that have since been built (the five-band assumption stack, the "Core split" line, the ladder rungs, a second parent, criteria ranked on topic pages) and the product-review rows, which cited the template instead of the app.

Most exports in this batch are not essays. Nine of the thirteen found are the newer PBWorks **Topic Template** or
**Belief Template** filled in with the page title and little else. The Topic Template's promises are audited once,
under page 01 (rows T1 to T20), and the Belief Template's once, under page 16 (rows B1 to B20). Other pages point
there and add only what they fill in themselves.

## Objective criteria

Source: PBWorks export, Drive file 1m-OJofYimpmEsHU0lPuTAJyYc-FqaktH (2026-03-12T02:51:11Z). Last edited: export header time=1772334461 (2026-03-01), by Mike.

No export is titled "Objective criteria.html". The wiki's Objective criteria page is PBWorks 22375903 (linked from
page 08's export) and is not in the Drive export. Searched `title = 'Objective criteria.html'`, then `title contains
'Objective'` (text/html): the nearest is "Objective criteria scores" (page 159351732), audited here. It is the Topic
Template titled "Objective Criteria: Agreeing on the Yardstick Before the Fight", so its rows are also the shared
Topic Template rows. b2 audited the same Drive file; rows 21 and 22 confirm its findings against today's master.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| T1 | Spectrum 1, "direction only", five bands -100% Strongly Oppose to +100% Strongly Support, each with a Core Belief, Top Underlying Argument and Belief Score | Implemented (checked) | `render_site.py:2353` (`DIRECTION_BANDS`), "Continuum 1: Direction" (:2525); `t/ai-progress.html` | All 23 topics with an `axis` draw the five bands, with the strongest reason and a signed belief score. |
| T2 | Spectrum 2, Claim Magnitude: Weak (20%), Moderate (50%), Strong (80%), Extreme (100%), "independent of whether it is true" | Implemented (checked) | `render_site.py:2354-2357` (`STRENGTH_ROWS`), "Continuum 2: Claim Strength" (:2573) | Same four steps at 20/50/80/100%, labelled Modest, Moderate, Strong, Total. Those names are the canonical bands that `tools/check_templates.py` requires (CLAUDE.md, Conventions). |
| T3 | Spectrum 3, Civic Engagement Level: 1 Preference, 2 Active Advocacy, 3 Principled Non-Compliance, 4 Civil Disobedience, pro and anti sides with examples | Implemented (checked) | `render_site.py:2373-2374` (`ENGAGEMENT`), "The Engagement Landscape (Passive ↔ Active)" (:2681) | Four levels, two sides, an example column. Drawn only when engagement rows are typed. |
| T4 | The same four levels when a reader adds an engagement row | Partly implemented (checked) | `render_site.py:2001-2003` (`'engagement': _f(...)`) against `ENGAGEMENT` at :2373-2374 | The add form offers "3. Material sacrifice" and "4. Total commitment". The table it feeds prints "Principled Non-Compliance" and "Civil Disobedience" at those levels, so a contributor files under one meaning and the row prints under another. |
| T5 | "For engagement beyond Level 4, see: Escalation Spectrum" (the media table's Escalation runs 1 to 6) | App only (checked) | `src/components/debate-topic/CivicEscalation.tsx:16-23`; `src/app/debate-topics/[slug]/page.tsx:132` | The app has six levels (5 Active disruption, 6 No limiting principles). The static site stops at 4. Searched `escalat` in `tools/static-site/*.py`: it appears only as a typed `topic_media` field (`ise_tables.py:74`) and in `outline_names.py:433`. |
| T6 | Foundational Assumptions in five bands (-100 to -50, -50 to -20, -20 to +20, +20 to +50, +50 to +100), five numbered lines for the outer bands | Implemented (corrected) | `render_site.py:2358-2367` (`STACK_BANDS`), "Assumption Stack Behind Each Position"; `test_render.py:3335`; `t/ai-progress.html` | Five bands. The two outer bands have five lines (worldview, political/philosophical, causal claim, topic-specific, most specific) and the three inner bands four; a band with no row says "Nothing here yet". |
| T7 | "Key Insight: [State the core assumption that divides the two sides]" | Implemented (corrected) | `render_site.py:2632-2634` ("Core split:" from `stack` rows of category `split`); `test_render.py:3342`; app `src/app/debate-topics/[slug]/page.tsx:142` (`assumptionKeyInsight`) | The template's current form carries the split inline as "Core split:", and the topic page closes the stack caption with it when a row is filed. No topic has one filed yet. |
| T8 | Spectrum 4, the Abstraction Ladder: Most General (Worldview), Political/Ethical Philosophy, This Topic, Most Specific (Policy/Action) | Implemented (corrected) | `render_site.py:2369` (`RUNG_STEPS`), `:2596-2604` (Continuum 3); `test_render.py:3364` | Most General, then the Political/Ethical Philosophy and This Topic rungs, then the branching subcategories down to the specific beliefs. A rung with no row is left out, and no topic files either middle rung yet (the 164 rung sets start at general and branch). |
| T9 | Core Values Conflict: values supporting and opposing, "Advertised" against "Critics say the actual motivation is" | Implemented | `render_topic`, "Core Values Conflict" | Both lists are printed. The critics' list appears only when someone has typed it. |
| T10 | Common Ground and Compromise: what both sides might agree on, and possible compromise positions | Implemented | `render_topic`, "Common Ground and Compromise" | A three-column form: shared interests, real value conflicts, compromise candidates. |
| T11 | Evidence Ledger, "Quality scores based on methodology, sample size, and reproducibility", per study with source and year | Replaced by another mechanism | `render_topic`, "The Evidence Ledger"; `tools/static-site/evidence.py` | Each finding prints its argued truth. That truth starts where the finding's source type and replication set it (the evidence prior), so it is not a separate quality score. |
| T12 | Best Objective Criteria "sorted by their community-assigned Objective Criteria Score" | Replaced by another mechanism (corrected) | `render_site.py:2738-2739` (topic criteria sorted by the criterion page's truth, `tpl ranked`); belief page `render_site.py:926` (no sort) | Topic pages rank criteria by their computed Criteria Score, unscored last, and fold the rest (Rule 8); no score is community-assigned. The belief page's Objective Criteria table still prints in filing order. |
| T13 | Each criterion carries a Criteria Score plus Validity, Reliability, Linkage, Importance | Partly implemented | `render_site.py:2578-2589` | The Criteria Score is the criterion page's own truth. The four labels are typed by the author and, as the caption says, "nothing reads them". |
| T14 | "Submit a proposal with reasons to support its validity, reliability, linkage, and importance" | Partly implemented | `render_site.py:2588-2590` (criteria add form) | The form opens a GitHub issue that takes the criterion only. There is no field for reasons on the four dimensions. |
| T15 | Best Media "sorted by positivity score and informational value" | Replaced by another mechanism (checked) | `render_site.py:2437` (`sorted(works, key=... 'impact')`) | Works are sorted by how much they moved the topic's belief pages. Sorting by typed positivity would be the editorial order Rule 8 forbids. |
| T16 | Media columns Magnitude and Escalation [1-6] | Partly implemented (checked) | `render_site.py:2436-2441` (`media_section`); `src/components/debate-topic/MediaResources.tsx:36` | Magnitude prints as "Claim Strength". Escalation can be typed (`ise_tables.py:74`) but is never printed, and a Quality column stands in its place. The app prints Escalation. |
| T17 | Related Topics: Parents, Children, Siblings, Opposing/Critical Views, with several parents | Implemented (corrected) | `render_site.py:2454-2462` (`related_section`); `test_render.py:3372` (`test_a_second_parent_and_the_dewey_line`) | All four columns print, and a `related` row of type parent adds a parent beside the one in `topics.csv`, so a topic can have several. No topic files a second parent yet (the 532 `related` rows are child, sibling and opposing). |
| T18 | Topic Metrics "Importance: 0-100" | Refused by design (checked) | `render_site.py:2498` (comment "Importance has no computation behind it yet, so it is left off rather than printed as a blank") | Left off on purpose, as Rule 6 requires (no placeholder number). |
| T19 | Topic Metrics "Evidence Depth: Med" and "Controversy Rating: 0-100" | Replaced by another mechanism (checked) | `render_site.py:2509-2511` | Evidence Depth prints a count of findings listed. Controversy prints the share of beliefs with scored weight on both sides. |
| T20 | "Contact me to add beliefs, strengthen arguments, link new evidence, or propose objective criteria" | Replaced by another mechanism | `contribute.js`; add forms under the topic tables | The site has no server, so contributions go through prefilled GitHub issue forms, deduplicated against `data/claims_index.json`. |
| 21 | Criteria scores that rate "Candidate seems smart" low on reliability ("subjective, varies by observer") | Partly implemented | `render_site.py:2588` | Reliability is a typed label. A Low label prints but does not lower any score. |
| 22 | Misconduct findings used as a criterion "Applied equally to all Candidates" | App only (corrected) | `src/app/candidate-evaluation/page.tsx:45-90` (`CRITERIA`), `:280-283`; static `content/edges.csv` | The app's candidate page lists one set of criteria, including "Ethical conduct & conflict-of-interest disclosures", and says every candidate inherits them, "fixed equally" before the campaign. It is a page over fixed example data, not criteria computed per candidate. No candidate criteria are filed on the static site (searched `misconduct`, `seems smart` in `content/edges.csv`: 0 hits). |

The template governs only topics with an `axis` (23 of 104). The others are subjects nobody takes a side on, and
they get a directory page by the owner's direction (CLAUDE.md). That is why `t/elections.html` (pages 19, 20) has no
spectrums at all.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Make the engagement form match the table** (T4; work). In `render_site.py`, rename the `'engagement'` form options 3 and 4 to "Principled non-compliance" and "Civil disobedience" so they match `ENGAGEMENT`.
- [ ] **Add escalation levels 5 and 6, or say the scale stops at 4** (T5, T16; work). Add the app's two levels to `ENGAGEMENT` and print the typed `escalation` field in `media_section`, or drop "escalation" from `ise_tables.py:74` so it is not collected without being shown.
- [ ] **Rank the belief page's objective criteria by score** (T12; work). Topic pages already sort by the criterion page's truth (`render_site.py:2739`); do the same for the belief page's table at `render_site.py:926`, unscored last, and fold after the top rows (Rule 8).
- [ ] **Decide whether the four criterion labels score** (T13, T14, 21; owner decision). Either make validity, reliability, linkage and importance argued pages that feed the Criteria Score, or keep them as labels and add a field for the reasons behind each.
- [ ] **Carry candidate criteria to the static site** (22; work). The app's candidate page states one fixed set of criteria for every candidate over example data; on the static site that is `criteria` rows filed under a candidate topic such as `bob-chew`, the same rows for every candidate in the race.

## Topic Overlap Scores

Source: PBWorks export, Drive file 1beNIe5oow2uipmciwLaqR_WsygkTmk3P (2026-03-12T02:51:35Z). Last edited: export header time=1767495445 (2026-01-04), by Mike.

The export is `topic_overlap_scores` (PBWorks 162854901). It is the Topic Template titled "Topic Overlap Scores:
PageRank for Ideas", and every cell is a placeholder.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Topic Template sections | Partly implemented | page 01, rows T1-T20 | As there. |
| 2 | A Topic Overlap Score, "PageRank for Ideas" (the title) | App only (checked) | `src/app/api/scoring/route.ts:52-53` (`calculateTopicOverlapScore`); `src/app/books/[id]/page.tsx:263`; `src/app/algorithms/topic-overlap/`; static `similarity.py`, `reasonrank.py` | The app has a topic-overlap explainer and score. The static site computes claim-to-claim wording overlap (`similarity.py`) and a PageRank-style walk (`reasonrank.py`), but no score of how much a belief overlaps a topic. |

The formula on the live page is not in the export, so it is not audited.

To do: page 01 to-dos; also see b3 (Duplication Scores) for whether to publish a topic-overlap number.

## Logical Validity Scores

Source: PBWorks export, Drive file 1y-qGyvDUfaDpwGgzjPqqcm3QoluIHVzL (2026-03-12T03:26:57Z). Last edited: export header time=1769386942 (2026-01-26), by Mike.

No export is titled "Logical Validity Scores.html". The nearest is "Logical Validity", the Belief Template titled
"The Logical Validity Score", with media kinds in its reasons tables. b1 audited it.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A Logical Validity Score for each belief (the title) | Implemented (checked) | `tools/static-site/views.py:11`, `:42`; `method.py:153`; `all.html` ("Logical validity" column) | Defined as "the truth rule applied to the page's reasons alone, from the neutral start", (weight for + 0.5k) / (weight for and against + k), and printed on the scores view. This corrects b1 row 3, which predates `views.py`. The app has `logicalValidityScore` too (`src/core/scoring/all-scores.ts`). |
| 2 | Per-medium scoring rows: Books, Movies, Articles, Podcasts, Social Media | Partly implemented (checked) | `tools/static-site/ise_tables.py:292`, `:339` (media `type`) | The media types are Book, Study, Article, Report, Film, Podcast and Video. There is no Social Media type (and no Song, which page 16 B13 also needs). |
| 3 | Distinctions by medium: nonfiction against fiction, documentary against narrative film, op-ed against reporting, "thread decomposition" of viral posts | App only (corrected) | app `src/core/scoring/all-scores.ts:177-185`, `:196-228` (`MediaGenreType`, genre truth and reliability weights), `prisma/schema.prisma:1426-1430`; searched `fiction`, `op-ed`, `documentary`, `thread`, `genre` in `tools/static-site/*.py` | The app does one of the four: each media resource has a genre (peer reviewed, institutional, investigative, news report, editorial, opinion, social media) that sets its base truth and a reliability weight, so an op-ed weighs less than reporting. Fiction against nonfiction, documentary against narrative, and thread decomposition are in neither; the static site reads no genre at all. |
| 4 | Belief Template sections | Partly implemented | page 16, rows B1-B20 | As there. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Add Social Media and Song media types** (row 2; work). Extend the `type` list in `ise_tables.py:292` and the vocabulary in `vocab.py`.
- [ ] **Decide whether genre changes how a work is scored** (row 3; owner decision). The app already weights op-ed below reporting by a fixed genre table; the static site argues each work's Quality row by row. Carrying genre over would change Quality scores. The smallest version is a typed genre on the work page that no number reads.

## Media Genre and Style Scores

Source: PBWorks export, Drive file 1vuSQ26AkFnPOSb1qCY2AFLj23_zlAvtZ (2026-03-12T02:31:24Z). Last edited: export header time=1767503442 (2026-01-04), by Mike.

b7 audited the same file. These rows are re-checked against today's master.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "scoring two distinct dimensions" (truth apart from craft) so "vibes" cannot pass as truth | Implemented | `render_site.py` `MEDIA_DEFS` and the work page's "Quality Arguments" and "Beliefs This Work Carries"; `src/core/scoring/media-truth.ts:1-25` | A work's Quality is argued on its own page and "says nothing about whether the work's message is true". Accuracy comes from the belief pages that cite the work. |
| 2 | The truth side as a "Logical Validity Score" (consistent logic, true claims, evidence that supports the conclusion) | Replaced by another mechanism | `MEDIA_DEFS`; `method.html#media` | Split between "Accuracy of what it backs" and the reasoning part of Quality. No work-level score is called Logical Validity. |
| 3 | A "Media Genre & Style Score" (well written, engaging, beautiful, satire or solemnity) | Partly implemented | Quality Arguments; `media.html` yardsticks | Craft is one part of Quality, and "Most entertaining" is a yardstick with no criteria filed. Beauty and tone are not scored. |
| 4 | Style decomposed into a Cognitive spectrum (Complexity, Subversion, Didacticism, Logic Density) and an Emotional one (Tone, Tension, Warmth, Humor) | Not implemented (checked) | searched `didactic`, `subversion`, `warmth`, `logic density` and the spectrum names in `tools/static-site/`, `src/`, `templates/`, `prisma/schema.prisma` | Neither implementation has a style spectrum. The app's `genreScore` is a reliability weight by source genre, which is a different idea. |
| 5 | Style scores come from argued pros and cons with evidence (Cunk on Earth "Discomfort 0.85"), so a studio "cannot simply tag their movie as Profound" | Partly implemented | Quality Arguments (work pages) | Quality works this way: only argued rows move it, starting from 0.50. No per-property style score exists for such arguments to feed. |
| 6 | "Ecosystem of Influence": Ideal Educator, Propaganda Engine, Ivory Tower, Meme Virus from Style x Truth | Not implemented (checked) | searched the four archetype names in `tools/static-site/`, `src/`, `templates/`, `prisma/` (0 hits) | Accuracy, Quality and Influence each exist, but nothing crosses them into archetypes. |
| 7 | Pros and cons are "linked sub-beliefs with their own support/counters" | Implemented | work pages, Quality and Influence Arguments | Each row can point at its own claim page and is scored by the same rule as every other page. |
| 8 | "Evidence competes", so garbage data does not persuade just because it is in a book | Partly implemented | work page "Is It a Great Work? Evidence and Objective Criteria" | Evidence on a work page is "shown, not counted". It moves Quality only through a reason that cites it. |
| 9 | Linkage: "does it actually support the author's conclusion?" | Implemented | work page "Beliefs This Work Carries", with each row's Bears linkage page | Each belief a work is cited on has its own linkage page, which reads the labelled constant until someone argues it. |
| 10 | Topic Overlap: "Shows which debates the work is pushing"; Values and Interests: "why people fight about this work" | Implemented | "Beliefs This Work Carries"; "Who Gains if the Audience Believes It"; topic Best Media | All three are printed on each work page and rolled up on topic pages. |
| 11 | Low-stakes media debates as "training wheels" | Partly implemented (corrected) | `content/pages.csv` (`die-hard-christmas-movie`, `sopranos-best-television-drama`, `beatles-overrated`, `hot-dog-sandwich`); `t/movies-and-television.html`, `t/popular-music.html`, `t/everyday-arguments.html` | Low-stakes debates are now filed and argued by the same rules (6 beliefs under Movies and television, 4 under Popular music, 4 under Everyday arguments). Nothing presents them as practice for the policy debates: searched low-stakes, training wheels, practice in the build and `render_site.py`. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Name what stands in for Logical Validity on work pages** (row 2; work). State in `MEDIA_DEFS` and `method.py` that Accuracy plus Quality replace it.
- [ ] **Decide whether style is scored** (rows 3-6; owner decision). Each style property would be a claim page per work ("This work is satirical"). Decide whether any of them may move a published number, and whether to print the archetype as a derived label.
- [ ] **Decide whether evidence on a work page counts** (row 8; owner decision). Today it is deliberately shown and not counted.
- [ ] **Offer the low-stakes debates as the way in** (row 11; work). They are filed; a home card or a line on `about.html` pointing newcomers at them as the place to practise would close the row; `render_site.py`.

## escalation spectrum

Not in the export: searched `title = 'escalation spectrum.html'`, then `title contains 'scalation'` (text/html); no match. The app's six-level scale is recorded under page 01, row T5.

## Core Values Conflict

Not in the export: searched `title = 'Core Values Conflict.html'`, then `title contains 'Core Value'` (text/html); no match. The section itself is page 01 row T9 and page 16 row B7.

## Collective Intelligence

Not in the export: searched `title = 'Collective Intelligence.html'`, then `title contains 'Collective Intelligence'` (text/html). The only matches are two different belief pages ("We should exhaust our collective intelligence efforts, before turning to AI" and "The Problem with Personalized AI, and Why We Need Collective Intelligence"), not this page.

## Process over party

Source: PBWorks export, Drive file 1Y5fuo5Ysz-uJ4wRDDlaHE8LBYEnYqEsC (2026-03-12T02:51:13Z). Last edited: export header time=1762121010 (2025-11-02), by Mike.

No export is titled "Process over party.html". The match by distinctive words is "Process over party or principles",
a Topic Template with the definition "Process Before Principle and Party" and five Spectrum 1 rows filled in.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Topic Template sections | Partly implemented | page 01, rows T1-T20 | As there. |
| 2 | A topic page "Process over party or principles", with positions from "Hold the scales of Objective Criteria" to "The Founders' Warning Against Political Parties" | Not implemented (checked) | searched `process over party`, `process before principle`, `farewell`, `Washington` in `content/topics.csv`, `content/pages.csv` and `content/edges.csv` | There is no such topic and none of the five positions is filed. The idea itself (scores rest on argument and evidence, never on who holds a view) is the site's method rather than a page. |
| 3 | Spectrum 1 positions linked to working pages | Not implemented | export rows 0% and +100% | Two of the five links point at `https://claude.ai/chat/link`, a dead placeholder. The other three point at method pages (truth, linkage, objective criteria), which are not positions on the topic. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **File "Process over party" as a topic with real positions** (rows 2, 3; work). Add a `topics.csv` row with an axis, and file beliefs such as "Washington's Farewell Address warned that parties replace judgment with faction" as pages with sources. Do not carry over the claude.ai links.

## Automating Arbitration: A Framework for Rational Discourse

Source: PBWorks export, Drive file 1G_SboxdwyfU0bxHavuwlddGidhIScHXD (2026-03-12T02:50:22Z). Last edited: export header time=1745169033 (2025-04-20), by Mike.

The export is the Belief Template with the title filled in and every table empty.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Belief Template sections | Partly implemented | page 16, rows B1-B20 | As there. |
| 2 | A belief page for "Automating Arbitration: A Framework for Rational Discourse" | Not implemented (checked) | searched `arbitrat` in `content/pages.csv` (8 hits, all about forced consumer arbitration clauses) | The static site is itself such a framework, but no belief claims that automating arbitration works, so the claim is not argued anywhere. The app's conflict tools (`src/app/cba`, the `ConflictResolution` sections) are a framework, not this belief. |

To do:
- [ ] **File the belief "Automated arbitration of arguments produces better decisions than unstructured debate"** (row 2; work). Add it with reasons both ways and its evidence (for example, deliberative-polling studies) in `content/pages.csv` and `edges.csv`.

## Franklin's Moral Algebra: The First Decision-Making Algorithm

Source: PBWorks export, Drive file 1wuqmMlUuwYt5_O67zvP1HlsNbgU2tylU (2026-03-12T02:50:57Z). Last edited: export header time=1762121925 (2025-11-02), by Mike.

The export is the Topic Template. All five Spectrum 1 rows carry the same link, "Benjamin Franklin proposed a 'Party
for Virtue' organized around decision-making processes, not policy platforms".

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Topic Template sections | Partly implemented | page 01, rows T1-T20 | As there. |
| 2 | Franklin's moral algebra (list the pros and cons, weigh them, strike out equal weights, decide on the balance) as the site's ancestor algorithm (the title) | Replaced by another mechanism (checked) | `tools/static-site/tally.py`; `score_reference.py:11`; belief pages ("Counting every reason until it is argued down", `render_site.py:789`) | Every belief page weighs signed reasons for and against, and the owner's tally rule counts each independent reason until it is argued down. Franklin is not named anywhere (searched `franklin`, `moral algebra` in `tools/static-site/` and `src/`; one hit, about a musician). |
| 3 | A belief "Franklin proposed a Party for Virtue organized around decision-making processes, not platforms", placed at a position on the topic | Not implemented (checked) | searched `Party for Virtue`, `franklin` in `content/pages.csv` | Not filed. The export places the same claim at all five positions, which the direction rule (one belief, one band) cannot represent. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Credit moral algebra on the method page** (row 2; work). Add one sentence to `method.py` saying the signed pro and con weighing descends from Franklin's 1772 letter to Priestley, with the source.
- [ ] **File the Party for Virtue claim once, with a source** (row 3; work). Add it as a claim page citing Franklin's autobiography, at a single position.

## AI Bias

Not in the export: searched `title = 'AI Bias.html'`, then `title contains 'Bias'` (text/html); only "bias.html" and a cognitive-bias belief match, neither this page.

## AI Falsehoods

Not in the export: searched `title = 'AI Falsehoods.html'`, then `title contains 'Falsehood'` (text/html); no match.

## AI Threats

Not in the export: searched `title = 'AI Threats.html'`, then `title contains 'Threat'` (text/html); only unrelated beliefs match (Castro and Chavez regimes, jihadists, the US economy).

## templates

Not in the export: searched `title = 'templates.html'` and `title = 'Templates.html'`, then `title contains 'template'` (text/html). Many individual templates match (Template.html, Topic_Template, media templates), but no index page titled "templates". The individual templates are audited in `SCRATCH/out/tpl-*.md`.

## Product Review Template

Source: PBWorks export, Drive file 1QeKs0FRDqf5HFL_SIzgitMHbE-XVy-mu (2026-03-12T03:28:08Z). Last edited: export header time=1770599372 (2026-02-09), by Mike.

The Belief Template for the claim "You should Buy This Product:", with product-specific placeholder rows.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A product review is a belief page ("You should Buy This Product") with reasons for and against, evidence, criteria, interests, costs and media | App only (checked) | `src/app/product-reviews/[slug]/page.tsx:97-186`; `src/core/scoring/product-review-scoring.ts` | The app has product review pages built from the belief sections plus product ones. The static site has no product kind: `content/pages.csv` kinds are claim, interest, media, belief and the factor pages, and `render_site.py` has no product path. |
| 2 | Standard reasons: superior or inferior performance on a criterion, value for money, reliability and durability, customer satisfaction | App only (corrected) | `src/app/product-reviews/[slug]/page.tsx:107` (`ArgumentTreesSection`), `:118` (`PerformanceSection`), `:146` (`OwnershipSection`), `:150` (`UserProfilesSection`) | The app's product page carries reasons for and against, a performance table, ownership costs against value, and user profiles. The row cited `templates/product-review-template.html` before, which is a template, not the app. |
| 3 | Objective Criteria: "What measurable standards define excellence in this product category?" | App only (corrected) | `src/app/product-reviews/[slug]/page.tsx:101` (`CategoryCriteriaSection`, from `fetchCategoryCriteria`) | The app fills a category criteria table before the arguments, the template's "criteria before brands". |
| 4 | Interests: brand loyalists against competitors' customers; obstacles such as "Brand loyalty ignoring better value" and "Focus only on upfront cost, ignore TCO"; biases "Post-purchase rationalization" and "Buyer's remorse" | App only (corrected) | `src/app/product-reviews/[slug]/page.tsx:130` (`RecommenderInterestsSection`), `:154` (`DecisionObstaclesSection`), `:160` (`BiasesSection`) | The app prints recommenders' interests, decision obstacles and biases on each product page. |
| 5 | Costs and benefits "Initial: [Purchase price]" and "Performance" | App only (corrected) | `src/app/product-reviews/[slug]/page.tsx:146` (`OwnershipSection`), `:118` (`PerformanceSection`) | Ownership costs and value items, and a performance table, on the app's product page. |
| 6 | Media: Video Reviews (supporting), Forums/Subreddits (opposing) | Partly implemented (checked) | `ise_tables.py:292`; app `src/app/product-reviews/[slug]/page.tsx:172` (`MediaResourcesSection`) | The static media types include Video but not forum or subreddit threads. No product pages exist to use them. |
| 7 | Remaining Belief Template sections | Partly implemented | page 16, rows B1-B20 | As there. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Decide whether product reviews belong on the published site** (rows 1-5; owner decision). Products would need a new `kind` (or beliefs of the form "[Product] is the best [type] for [use]") and a render path in `render_site.py` following `templates/product-review-template.html`.
- [ ] **Add a forum or thread media type** (row 6; work). Extend `ise_tables.py:292` together with page 03's Social Media type.

## Belief Template

Source: PBWorks export, Drive file 1kq-Q_2r2xWrL0tjAk7-ox5CWpYr5zQQt (2026-03-12T02:31:23Z). Last edited: export header time=1771173820 (2026-02-15), by Mike.

No export is titled "Belief Template.html". The nearest is "Belief_Template.html" (`page=Belief_Analysis_Template`),
audited here. These rows apply to every Belief Template shell in the batch (pages 03, 09, 15). A full section-by-section
matrix is in `SCRATCH/out/tpl-belief-template.md`.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| B1 | "Each reason is a belief with its own page. Scoring is recursive based on truth, linkage, and importance" | Implemented (checked) | `render_site.py:894` ("Argument Trees"); `score_reference.py:11` | Every reason links to its own page, and its contribution is sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness. |
| B2 | Reason columns "Argument Score", "Linkage Score", "Impact" | Replaced by another mechanism | `tools/check_templates.py` (retired `Argument Score` column) | Rows print the truth, factor and contribution columns. "Argument Score" is retired by the ISE page skill's fingerprints. |
| B3 | "Total Pro" and "Total Con" rows | Implemented (corrected) | `render_site.py:1402-1403` (in "What the numbers are made of", :1168); `:1421` for pages other than beliefs | The belief page prints a positive and a negative total, by the sign each row's contribution came out with rather than the side it was filed on, in the readout below the tables. Claim pages print "Reasons to agree, total" and "Reasons to disagree, total". |
| B4 | Evidence key "T1=Peer-reviewed/Official, T2=Expert/Institutional, T3=Journalism/Surveys, T4=Opinion/Anecdote" | Replaced by another mechanism | `tools/static-site/evidence.py`; `conformance.py` (eighteen tiers) | Eighteen source types set where a finding's truth starts, with replications, instead of four tiers. |
| B5 | Evidence tables with Evidence Score, Linkage Score, Type, Impact and totals | Implemented | `render_site.py:867` ("Evidence Ledger") | Each finding shows its truth, where it starts, what it bears on and its contribution. EVS is printed and read by nothing. |
| B6 | Objective Criteria with "Independence Score", "Criteria Type", "Total Score" | Replaced by another mechanism | `render_site.py:881-906` | Columns are Score (the criterion page's truth), Validity, Reliability, Linkage, Importance (typed labels) and Latest reading. There is no independence column. |
| B7 | Core Values Conflict, "Advertised" against "Actual" | Implemented | `render_site.py:1031` ("Advertised versus actual motivations") | Supporters' and opponents' advertised and actual motives sit side by side. |
| B8 | Interests and motivations of supporters and opponents; shared and conflicting interests | Implemented | `render_site.py:984` ("Interests, Not Positions") | Each interest has a validity page and a Drives figure, and the primary conflict pair is computed. |
| B9 | Foundational Assumptions: "Required to Accept" and "Required to Reject" | Implemented | `render_site.py:932` | Two columns, as in the template. |
| B10 | Cost-Benefit Analysis with Likelihood (improvements, who gains, externalities) | Implemented | `render_site.py:937,955` | Rows carry an estimate, range, likelihood and expected value. Ranges are empty throughout (open decision 3 in CLAUDE.md). |
| B11 | Short-Term (0-2 Years) and Long-Term (5+ Years) | Implemented | `render_site.py:979` | A sub-table inside the cost-benefit section. |
| B12 | Best Compromise; Obstacles to Resolution; Biases affecting supporters and opponents | Implemented | `render_site.py:1023-1048` | All three are present when filled. |
| B13 | Media Resources by Books, Articles, Podcasts, Movies, Songs | Partly implemented (checked) | `render_site.py:1116` (Media Resources); `ise_tables.py:292` | Supporting and opposing works are listed. Song is not a media type, and neither is Social Media (page 03). |
| B14 | Legal Framework: supporting and contradicting laws, treaties | Implemented | `render_site.py:1074` | Present when laws are filed. |
| B15 | General to Specific: upstream and downstream beliefs that support or oppose | Implemented | `render_site.py:1079` | Present when filed. |
| B16 | Similar Beliefs: more extreme and more moderate versions | Implemented | `render_site.py:1088-1091` | Two columns, as in the template. |
| B17 | Header "Topic IDs: Dewey: [Number]" | Partly implemented (corrected) | `content/topics.csv` (`dewey`, all 104 topics); `render_site.py:2411`; `t/*.html`; app `src/app/beliefs/[slug]/page.tsx:154`, `prisma/schema.prisma:186` | The owner decided topics carry a Dewey Decimal number. Every topic has one and the topic page prints it; a belief page does not print its topic's number yet (being added on a separate branch). The app prints a typed `deweyNumber` on its belief page. |
| B18 | Header "Belief Positivity Towards Topic: [Scale -100% to +100%]" | Implemented | `content/pages.csv` `positivity` column; topic Continuum 1 | A belief's position on its topic's axis is typed and shown in its topic's direction bands. |
| B19 | "Score: [To be calculated based on argument scores]" | Implemented | score badge on every `p/<key>.html` | Computed on build. Blank or grey until something stands behind it (Rule 6). |
| B20 | "Contact me to contribute"; GitHub for the codebase | Replaced by another mechanism | `contribute.js`; per-table forms | Prefilled GitHub issue forms under each table, with duplicate checks. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Add Song as a media type** (B13; work). `ise_tables.py:292`, with page 03's Social Media.
- [ ] **Print the topic's Dewey number on belief pages** (B17; work). `content/topics.csv` is filled and topic pages print it (`render_site.py:2411`); the belief-page line is being added on a separate branch.

## Help

Source: PBWorks export, Drive file 1aVDpHC-UwXmr8De68vB9qyQho4KVyYYv (2026-03-12T02:50:59Z). Last edited: export header time=1171079547 (2007-02-10, the original page), by myclob.

The body is the Topic Template titled "Help" with every cell a placeholder. It promises nothing about help itself.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Topic Template sections | Partly implemented | page 01, rows T1-T20 | As there. |
| 2 | A Help page (the title) | Replaced by another mechanism | `site-now/about.html`, `method.html`, `outline.html`, `vocab.html`, `lists.html` | There is no page called Help. About says what the site is, Method how it scores, Outline and Vocab how to post, and Lists what each ranking means. |

To do: page 01 to-dos only.

## Beliefs Supported In Media That We Should Track

Source: PBWorks export, Drive file 1aCu1KkX0zpQOdOMgMhl5yuRqRewIl_BN (2026-03-12T02:31:24Z). Last edited: export header time=1763250567 (2025-11-16), by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Track which movies most strengthen given beliefs (violence, relationships, intelligence, ethics) | Partly implemented | work pages "Beliefs This Work Carries"; `render_site.py` topic `media_section` | Any belief can list the works that back or weaken it, ranked by influence. None of the page's named beliefs is filed with movies: the corpus has 6 films among about 360 works. |
| 2 | Violence beliefs: "Violence is the best solution", "Revenge is justified", "Torture works and is acceptable", "Killing makes you heroic" | Partly implemented (corrected) | `content/pages.csv` (`coercive-methods-justified-emergency`, `violent-video-games-do`, `violent-content-video-games`) | One torture-related claim exists, as a reason under the belief "A good end does not justify using means that would otherwise be wrong", with no media. Two beliefs about whether violent video games make players violent are filed, about media effects rather than the beliefs a film carries. The other three are not filed (searched `revenge`, `heroic`, `violence is`). |
| 3 | Relationship beliefs: jealousy as love, "Persistence overrides consent", emotional unavailability as attractive, abuse accepted if dramatic | Not implemented (checked) | searched `jealous`, `persistence`, `consent`, `abusive` in `pages.csv` | Not filed. The `consent` hits are about app permission screens. |
| 4 | Intelligence beliefs: education uncool, instinct over systematic thinking, experts corrupt, anti-intellectualism authentic | Not implemented (checked) | searched `anti-intellect`, `instinct`, `experts are`, `uncool` in `pages.csv` | Not filed. |
| 5 | Ethics beliefs: "Ends justify means", loyalty over principle, emotion over reason, individual over collective, intention over consequences | Partly implemented | `site-now/p/if-ends-justify-means.html` and two related pages | Ends-justify-means beliefs exist with arguments; the other four are not filed. None cites a film. |
| 6 | Track what evidence says, the real-world cost-benefit, and the "Linkage between media exposure and attitude shifts" | Partly implemented | Evidence Ledger; cost-benefit section; Bears linkage page per work row | Each mechanism exists per belief. Exposure-to-attitude linkage is argued per work row, and only 3 of about 375 media rows have an argued linkage. |
| 7 | "Truth scores of these frameworks" and "Ethics Scores for moral evaluation" | Partly implemented | belief truth scores; export link `link` (broken) | Truth scores exist for any filed belief. No separate ethics score exists in either implementation, and the export's Ethics Scores link points at a placeholder. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **File the tracked media beliefs with films that carry them** (rows 1-5; work). Add the sixteen beliefs as pages in `content/pages.csv` under a topic such as "Media and culture", each with `media_for` rows citing films, so the work pages and topic Best Media fill in.
- [ ] **Argue exposure-to-attitude linkage on a few work rows** (row 6; work). Add Bears linkage arguments citing media-effects studies.

## Elections

Source: PBWorks export, Drive file 1lSYmULA64a7cmKIuAeQGDcVD8rcey8dV (2026-03-12T02:50:55Z). Last edited: export header time=1762045371 (2025-11-02), by Mike.

No export is titled "Elections.html". The match by distinctive word is "Elections and Term Limits as an algorithm to
promote good ideas and prevent the adoption of bad ones", a Topic Template with "Engineering purpose: Provide
accountability mechanisms and fresh perspectives" and five constitutional mechanisms filled in.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Topic Template sections | Replaced by another mechanism | `site-now/t/elections.html`; CLAUDE.md (subject topics) | Elections is a subject topic with no `axis`, so its page is a directory of sub-topics and beliefs, with no spectrums, per the owner's direction. |
| 2 | Elections and term limits treated as a process "to promote good ideas and prevent the adoption of bad ones" | Partly implemented | `content/pages.csv` (`congressional-term-limits-reduce`, `term-limits-weaken-incumbents` and others; 18 term-limit pages) | Term limits are argued as beliefs with evidence. No page claims elections as an idea-filtering algorithm, and no page has the "accountability and fresh perspectives" purpose. |
| 3 | Sibling mechanisms as pages: bicameralism, presidential vetoes, federalism, explicit rights protections, "Existing constitutional good idea promotion algorithms", "Good Politician Promoting Algorithms" | Not implemented (checked) | searched `bicameral`, `veto`, `federalism`, `rights protection` in `content/topics.csv` and `pages.csv` | Not filed as topics or as an algorithm family. |
| 4 | Related Topics with one parent and several siblings and opposing views | Implemented (corrected) | page 01, row T17 | A topic takes several parents, siblings and opposing views. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **File "Constitutional mechanisms" as a topic with its mechanisms** (rows 2, 3; work). Add a `topics.csv` row under Government with children for elections and term limits, separation of powers, bicameralism, vetoes, federalism and rights protections, each carrying the belief "X filters out bad policy better than the alternative".

## Separation of Powers

Source: PBWorks export, Drive file 1Qtj7dpOn9ojQKCbgiQiTVIYLJZZKY1pM (2026-03-12T02:51:18Z). Last edited: export header time=1762100453 (2025-11-02), by Mike.

No export is titled "Separation of Powers.html". The match by distinctive words is "Separation of Power as an
algorithm to promote good ideas and kill bad ideas": a Topic Template under Topics > Governance Design > Constitutional
Mechanisms, defined as "Claim: Separation of powers improves idea filtering and governance quality", with Importance "1".

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Topic Template sections | Partly implemented | page 01, rows T1-T20 | As there. |
| 2 | A topic or belief "Separation of powers improves idea filtering and governance quality" | Not implemented (checked) | searched `separation of power`, `checks and balances` in `content/topics.csv` and `pages.csv` (0 hits for the first) | Not filed. The nearest topic is `democracy-and-rule-of-law` ("How elections, courts and the constitution keep power answerable"). |
| 3 | A topic Importance of "1" | Refused by design (checked) | page 01, row T18; `render_site.py:2498` | Topic importance is not printed, because nothing computes it. |
| 4 | Related Topics that link method pages (linkage, importance, values, interests, assumptions, cost-benefit) as children, siblings and opposing views | Not implemented (corrected) | `render_site.py:2454-2460` (`related_section`) | No comment, test or doc refuses this, so it is not a refusal. A `related` row naming a page that is not a topic prints as plain text, unlinked (Rule 5), so these could be filed as text; none is, because the topic itself is not filed. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **File separation of powers under the constitutional mechanisms topic** (rows 2, 4; work). Same change as Elections row 3; its related rows can name the method pages as plain text until each has a topic of its own.

## Tally

Rows: 91 (T1-T20 and B1-B20 counted once each). After the skeptic re-check: Implemented 29, Partly implemented 27,
Not implemented 11, App only 9, Replaced by another mechanism 13, Refused by design 2 (first read: 24, 29, 14, 8, 12, 3,
and 1 not determined). Pages not in the export: escalation spectrum,
Core Values Conflict, Collective Intelligence, AI Bias, AI Falsehoods, AI Threats, templates (7 of 20). Seven more were
matched by near title: Objective criteria, Topic Overlap Scores, Logical Validity Scores, Process over party, Belief
Template, Elections, Separation of Powers.
