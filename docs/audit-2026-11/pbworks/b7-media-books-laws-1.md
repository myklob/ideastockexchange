# Batch b7-media-books-laws, part 1

Static site checked against the fresh build at `SCRATCH/site/` and `tools/static-site/` source. Next.js checked under
`src/`. Skeptic re-check 2026-11-28 against master 47f5535 and `SCRATCH/site-now/`: cited lines re-found (for example `carried_truth` :4065, `work_accuracy` :4071, Media Resources caption :1069, `MEDIA_DEFS` :1517-1523, Reach "not recorded" :1368); they match. Exports saved under `SCRATCH/export/b7-media-books-laws/`.

Three of these nine exports (Media Truth Score, Book Logical Validity Score, media) are the blank Topic Template
with the page title pasted in, and three (Books, Books that agree, book) are the blank Belief Template. Their
section-by-section promises are the templates' own, already audited row by row in
`SCRATCH/out/tpl-topic_template.md` and `SCRATCH/out/tpl-belief-template.md`. For those pages this file keeps the
rows that say something about media, books or the page's own subject, and summarises the template rows with a
pointer, rather than repeating 60 template rows six times.

## Media Truth Score

Source: PBWorks export, Drive file 1QGGL-Bvte8V53PeMobHdbtea-5bin9b6 (2026-03-12T02:51:08Z). Last edited: export header time=1767495175 (2026-01-04), by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | The page's subject: a "Media Truth Score" for a work ("Media Truth Score: When Stories Bypass Your Brain") | Implemented (checked) | `tools/static-site/render_site.py:4065-4077` (`carried_truth`, `work_accuracy`); `render_media` 1592; `p/<work>.html` "Accuracy of what it backs" | Each work's score is the beliefs it backs, each belief's truth put on -1..+1 and flipped where the work argues against it, averaged with the Bears linkage as weight. The app computes the same shape, Σ(signed truth x centrality)/Σ(centrality), in `src/core/scoring/media-truth.ts:105-135`. The static site calls it "Accuracy of what it backs", not "Media Truth Score". |
| 2 | It is filed as a topic page under Page Design > Algorithms, laid out as the Topic Template ("Topic: Media Truth Score ...", Definition, Scope) | Replaced by another mechanism (checked) | `SCRATCH/site/method.html#media`; `lists.html#works`; app `src/app/algorithms/media-truth-score/page.tsx` | A method is explained on the method page (static) or an algorithm explainer (app), not on a topic page; `content/topics.csv` has no such topic. The export carries no method text of its own, only template placeholders. |
| 3 | "Topic Metrics: Importance 0-100, Evidence Depth, Controversy Rating 0-100" | Partly implemented | `render_site.py:2371-2375` | Evidence depth (a count) and controversy (a share of beliefs) print on topic pages; Importance is left off deliberately (Rule 6, no placeholder numbers). See `tpl-topic_template.md` rows 6-9. |
| 4 | Spectrum 1, five direction bands -100% to +100% with a "Belief Score ... calculated dynamically from linked pro and con sub-arguments" | Implemented | `render_site.py:2230` (`DIRECTION_BANDS`), 2388 | Axis topic pages place each belief in a band and print its signed computed score. 23 of 104 topics have an axis. |
| 5 | Spectrum 2, "Claim Magnitude": Weak (20%), Moderate (50%), Strong (80%), Extreme (100%) | Replaced by another mechanism | `render_site.py:2224-2235` (`STRENGTH_ROWS`), 2427; `tools/check_templates.py` | Same four percentages under the canonical names Modest, Moderate, Strong, Total ("Continuum 2: Claim Strength"). CLAUDE.md names those as the canonical Magnitude bands and the template checker retires Weak and Extreme. |
| 6 | Spectrum 3, "Civic Engagement Level", four levels Preference, Active Advocacy, Principled Non-Compliance, Civil Disobedience, pro and anti columns | Implemented | `render_site.py:2241-2242` (`ENGAGEMENT`), 2526-2539 | "The Engagement Landscape (Passive <-> Active)", printed as a section, on 23 of 104 topic pages, with the template's five columns. |
| 7 | "Foundational Assumptions" with five position bands, five numbered assumptions in the outer bands | Partly implemented | `render_site.py:2236-2240` (`STACK_BANDS`), 2478 | Three bands, four lines each. The Skeptical and Supportive bands and line 5 are missing (`tpl-topic_template.md` rows 24, 26, 28). |
| 8 | Spectrum 4, Abstraction Ladder: Most General, Political/Ethical Philosophy, This Topic, Most Specific | Partly implemented | `render_site.py:2442` | A branching General-to-Specific tree; no Political/Ethical rung and no "This Topic" rung (`tpl-topic_template.md` rows 32-33). |
| 9 | Core Values Conflict (Advertised, "Critics say the actual motivation is") and Common Ground and Compromise | Implemented | `render_site.py:2507`, 2542 | Both sections print on axis topic pages from typed rows. |
| 10 | Evidence Ledger with a Quality column, "Quality scores based on methodology, sample size, and reproducibility" | Partly implemented | `render_site.py:2561`; `tools/static-site/evidence.py` (ESIW x ERQ x ERP) | Quality comes from the source type, the replications and the share agreeing (`method.html` evidence tiers). Sample size is not an input. |
| 11 | Best Objective Criteria "sorted by their community-assigned Objective Criteria Score", columns Criteria Score, Validity, Reliability, Linkage, Importance | Partly implemented | `render_site.py:2578` | The table prints, but rows keep authored order and most have no Criteria Score (`tpl-topic_template.md` row 129). |
| 12 | Best Media and Resources, "sorted by positivity score and informational value", columns Medium, Bias/Tone, Positivity, Magnitude, Escalation, Key Insight | Partly implemented | `render_site.py:2287-2306`; 45 of 104 `t/*.html` | Printed with Medium, Bias/Tone, Positivity, Claim Strength, Quality, Key Insight. Escalation is not printed (Quality takes its place), and rows sort by the work's argued influence, not by positivity. |
| 13 | Related Topics with Parents, Children, Siblings, Opposing/Critical Views | Implemented | `render_site.py:2308`, 2599 | Printed from `related` rows. |
| 14 | "Contact me to add beliefs, strengthen arguments, link new evidence, or propose objective criteria" | Replaced by another mechanism | `render_site.py` `add_form`; `contribute.js`; `intake.py` | Each table carries a form that opens a prefilled GitHub issue. |

The live page (crawl 01) is no longer the template: it is a full method essay (Plato, the five-step claim process,
truth vs influence, genre priors). That essay matches the app explainer `src/app/algorithms/media-truth-score/page.tsx`
section for section, but the export promises none of it, so it is not audited here.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Call the work score by the page's name** (row 1; work). The static site's "Accuracy of what it backs" is the Media Truth Score in all but name. Add "(the Media Truth Score)" to its definition in `MEDIA_DEFS` and to `method.html#media` so a reader can follow the wiki's term; touches `tools/static-site/render_site.py` and `method.py`.
- [ ] **Decide where a method page lives** (row 2; owner decision). The owner pasted the Topic Template over this method page in the export. Either the method stays on `method.html` and the wiki page is restored as a method page, or the owner wants methods filed as topics, which the static site does not do today.
- [ ] **Topic template gaps** (rows 3, 7, 8, 10, 11; work). Closed by the to-dos in `SCRATCH/out/tpl-topic_template.md`; nothing new here.
- [ ] **Print the Escalation column in Best Media, and say what the rows sort by** (row 12; work). `topic_media` rows already accept `escalation:` in `extra` (`ise_tables.py:71`) but `media_section` never prints it. Add the column (or name the Quality substitution in the caption) and either sort by positivity as the template says or keep influence and say so; `render_site.py:2299-2306`.

## Media Genre and Style Scores

Source: PBWorks export, Drive file 1vuSQ26AkFnPOSb1qCY2AFLj23_zlAvtZ (2026-03-12T02:31:24Z). Last edited: export header time=1767503442 (2026-01-04), by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "We solve this by scoring two distinct dimensions": the truth of what a work says apart from its craft, so "vibes" cannot pass as truth | Implemented | `tools/static-site/render_site.py:1517-1523` (`MEDIA_DEFS`), 1566-1568, 4065-4077 | Every work page keeps them apart: Quality is argued on the work's page and "says nothing about whether the work's message is true"; accuracy is read from the belief pages that cite it. The app keeps the same split (`src/core/scoring/media-truth.ts:1-25`, "Score the Claims, Not the Craft"). |
| 2 | The truth side is a "Logical Validity Score: Is the internal logic consistent? Are the claims true? Does the evidence support the conclusion?" | Replaced by another mechanism | `render_site.py:1517-1518`; `method.html#media` | Split in two: whether the claims are true is "Accuracy of what it backs"; whether the work is "well reasoned" and "accurate in its checkable facts" sits inside Quality. No score is named Logical Validity. |
| 3 | The art side is a "Media Genre & Style Score: Is it well-written? Is it engaging? Is it beautiful? Does it use satire or solemnity?" | Partly implemented | `render_site.py:1517` (Quality), 4025-4035 (`WORK_MEASURES`, "Most entertaining"); `SCRATCH/site/media.html#yardsticks` | "Well made" is part of the argued Quality score. "Engaging" is a yardstick (Most entertaining) read only from typed criteria, and none is typed yet (0 criterion rows on 361 work pages). Beauty and satire or solemnity are not scored. |
| 4 | Style decomposed into scoreable spectra: Cognitive (Complexity, Subversion, Didacticism, Logic Density) and Emotional (Tone, Tension, Warmth, Humor) | Not implemented (checked) | searched `tools/static-site/` and `src/`, `prisma/schema.prisma` for didactic, subversion, warmth, tension, humor, logic density, style score | No style spectrum exists in either implementation. The page says "four spectra" but names two. The app's `genreScore` (`schema.prisma:1382-1389`) is a reliability weight by source genre (peer-reviewed 1.0 to opinion 0.25), a different idea. |
| 5 | Style scores are "objective measurements derived through the ReasonRank Algorithm" from pro/con arguments with evidence (the Cunk on Earth "Discomfort" 0.85 example), so a studio "cannot simply tag their movie as Profound" | Partly implemented | `render_site.py:1599-1603` (Quality Arguments), 1525 (`media_pat_table`) | The mechanism exists for Quality: a work's quality is only what argued rows make it, starting at 0.50 (`method.html#media`), so no tag sets it. There is no per-property style score for those arguments to feed. 7 of 361 works have any quality argument. |
| 6 | Style is "the aesthetic packaging that allows this smuggling to happen" (how a claim gets past the reader's guard) | Replaced by another mechanism | `render_site.py:1503-1516` (`PERSUASION`), 1637-1651 | Persuasion Patterns: five named ways a work carries a claim past the reader (Emotional timing, Weakest opponent, and so on). Naming one is an argued reason under Quality or on the Bears linkage page, never an automatic penalty. |
| 7 | "By cross-referencing Style scores with Truth scores, we map the Ecosystem of Influence" (Ideal Educator, Propaganda Engine, Ivory Tower, Meme Virus) | Not implemented (checked) | searched both implementations for the four archetype names and for any quadrant of truth against influence | Nothing classifies works into archetypes. The parts exist separately (accuracy, influence, a reach field in the app) but no page crosses them. |
| 8 | "Pros/Cons are not comments; they are linked sub-beliefs with their own support/counters" | Implemented | `render_site.py:1599-1609`; `p/<work>.html` | Each quality and influence reason is a row that can point at its own claim page, scored by the same rule as every other page. |
| 9 | "Best Evidence ... Evidence competes. Garbage data shouldn't feel persuasive just because it's in a book" | Partly implemented | `render_site.py:1672-1678` | A work page has an Evidence section, but it is "shown, not counted": a finding moves the quality score only through a reason that cites it. |
| 10 | "Linkage Score ... Even if a fact is true, does it actually support the author's conclusion?" | Implemented | `render_site.py:1055-1066` (Bears), 1580-1583 | Each belief row for a work has a Bears linkage page; until argued it is the labelled constant. Only 3 of 375 media rows have an argued linkage. |
| 11 | "Topic Overlap ... Maps the media into the global graph. Shows which debates the work is pushing" | Implemented | `render_site.py:1572-1597` (Beliefs This Work Carries), 2287-2306 (topic Best Media) | A work page lists every belief that cites it and which way; topic pages roll the works up. |
| 12 | "Values & Interests ... Explains why people fight about this work" | Implemented | `render_site.py:1653-1670` | "Who Gains if the Audience Believes It", read from the interests on each belief the work backs, plus typed gainers and payers. |
| 13 | Movies and comedy are "training wheels": people learn evidence scoring and pro/con argument on low-stakes media | Not implemented (checked) | `content/pages.csv` kinds and types | The corpus has 6 films and 3 podcasts among 361 works, all cited as sources on policy beliefs, and no comedy or entertainment-first debates. The mechanics would work; nothing is filed. |

The live page (crawl 02) matches the export.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Name what stands in for Logical Validity** (row 2; work). Say on `method.html#media` and in `MEDIA_DEFS` that the wiki's Logical Validity is split between Accuracy (are the claims true) and Quality (is it well reasoned); `render_site.py`, `method.py`.
- [ ] **Decide whether style is scored** (rows 3, 4, 5, 7; owner decision). Style spectra would be a new set of argued per-work scores (one claim page per property, for example "This work is satirical"), plus a choice of whether any of them changes a published number. Smallest version: a typed `style` row section on work pages, each row a claim page scored like Quality, printed and read by no other number; the archetype table then follows from Quality, Accuracy and Influence bands.
- [ ] **Let evidence on a work page count, or say why not more plainly** (row 9; owner decision). Counting it changes Quality scores; today it is deliberate ("shown, not counted").
- [ ] **File some entertainment works** (row 13; work). Content, not code: add a film or comedy special with quality arguments, which also exercises the Persuasion Patterns table.

## Book Logical Validity Score

Source: PBWorks export, Drive file 1H-X2p9mNrCUxj3vYwJQVPt6Hpe0MAEhn (2026-03-12T02:50:50Z). Last edited: export header time=1769386972 (2026-01-26), by Mike.

The export is the blank Topic Template headed "Topic: Book Logical Validity Score" (Definition: Home > Page Design >
Algorithms > Logical Validity Score > Book Logical Validity Score). Every section is the same placeholder text as the
Media Truth Score export above, so rows 3 to 14 of that table apply here unchanged and are not repeated.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | The page's subject: a Logical Validity Score for each book, a child of a general Logical Validity Score | Not implemented (checked) | searched `tools/static-site/` and `src/` for logical validity, validity score, book score; `src/features/books/services/book-scoring.ts:7-33`; `src/features/books/services/book-service.ts:1-4`; `src/app/books/page.tsx:6-9` | No static page or column scores a book's logic; the nearest thing is a work's Quality, which includes "well reasoned" but is one argued number for all of craft. The app has a books feature (centrality-weighted claim validity; a final validity of 0.3 AI + 0.5 crowd + 0.2 expert), but its Book models were retired from the schema: the service is `@ts-nocheck` and `/books` renders an empty state. So it is dead code, not "App only". |
| 2 | It is filed as a topic page under Page Design > Algorithms, with Definition, Scope and Topic Metrics | Replaced by another mechanism | `SCRATCH/site/method.html#media` | Methods live on the method page; no topic exists for it (`content/topics.csv`). |
| 3 | Every Topic Template section (Spectrum 1 to 4, Foundational Assumptions, Core Values, Common Ground, Evidence Ledger, Objective Criteria, Best Media, Related Topics, Contribute) | Partly implemented | see the Media Truth Score table rows 3 to 14 | Same findings: direction, strength, engagement, values, common ground and related topics print on axis topic pages; assumptions, ladder rungs, criteria sorting, the Escalation column and Importance do not. |

The live page (crawl 03) is a full method page ("What Makes Books Unique", the six battlegrounds, inherited
validity). The export promises none of it. The app's `src/features/books/services/logic-battlegrounds.ts` follows the
live page, and is unwired for the same reason as row 1.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Decide the fate of the books feature** (row 1; owner decision). Either delete `src/features/books/`, `src/app/books/` and `src/app/api/books/` (dead since the Book models left the schema), or restore the models. Restoring it brings back a validity that takes 30% from an AI confidence, which conflicts with the owner's rule that a number a model asserted is not carried without a page arguing it (CLAUDE.md, `src/core/ai/` note).
- [ ] **Say where book logic is scored on the static site** (row 1; work). One sentence on `method.html#media`: a book's reasoning is argued as Quality reasons (patterns such as "Well reasoned", "Errors of fact"), and the truth of its claims on the belief pages it is cited on; `method.py`.
- [ ] **Decide where a method page lives** (row 2; owner decision). Same as Media Truth Score row 2.

## Books

Source: PBWorks export, Drive file 15kTC4sHetTLlC-t_cZ-3YOOGHT1_RN8S (2026-03-12T03:23:07Z). Last edited: export header time=1767569934 (2026-01-04), by Mike.

The export is the blank Belief Template headed "Belief: Book Analysis Examples" (Topic: Objective Criteria > Linkage
Scores). Its generic sections are audited row by row in `SCRATCH/out/tpl-belief-template.md`; the rows below are the
ones that bear on books and media, plus one summary row for the rest.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | The page heads a collection of book analyses ("Book Analysis Examples") | Implemented | `tools/static-site/render_site.py:4020-4021` (`KINDS_OF_WORK`), 4227-4288 (`render_media_index`); `SCRATCH/site/media.html#book` | "Best books" lists all 82 books cited on belief pages, each with its own work page laid out like `templates/media-analysis-template.html`. |
| 2 | "Each reason is a belief with its own page. Scoring is recursive based on truth, linkage, and importance" | Implemented | `tools/static-site/score_reference.py:172` | A row contributes sign x (2 x Truth - 1) x Conf x Link x Imp x Uniq, each factor read from its own page, recursively. Uniqueness and confidence are factors the template does not name. |
| 3 | Argument columns "Argument Score", "Linkage Score", "Impact" and "Total Pro" / "Total Con" rows | Replaced by another mechanism (corrected) | `tools/check_templates.py:27` (`RETIRED_COLUMNS` = Argument Score, Evidence Score); `render_site.py:844` (weight-for line); `tpl-belief-template.md` rows 9, 12 | Only "Argument Score" is refused (retired in the template check). Linkage and Impact survive as the Link and Score columns, and Total Pro / Total Con as "Weight for x · weight against y · net z", so the row as a whole is a replacement, as in `b6-conflict-interests-cba-1.md` cost-benefit analysis row 9. |
| 4 | Evidence columns "Evidence Score", "Type [T1-T4]", "Contributing Amount" | Replaced by another mechanism | `tools/static-site/evidence.py` (18 source types); `tpl-belief-template.md` row 211 to-do | T1 to T4 and "Evidence Score" are retired (Rule 4, `check_templates.py`); a finding's starting truth comes from its source type, replications and share agreeing. |
| 5 | "Media Resources", Supporting and Opposing, each listing Books, Articles, Podcasts, Movies, Songs | Partly implemented | `render_site.py:1055-1072`; `tools/static-site/ise_tables.py:289` | Supporting and Weakening tables with a Type column, on 87 of 245 beliefs. Types are Book, Study, Article, Report, Film, Podcast, Video: there is no Song type, and works are not grouped under per-medium headings. The app's `mediaType` allows "song" (`prisma/schema.prisma:1371`). |
| 6 | "Topic IDs: Dewey: [Number]" | App only (corrected) | `src/app/beliefs/[slug]/page.tsx:154` (`belief.deweyNumber`); `src/features/belief-analysis/types.ts:88`; `tpl-belief-template.md` row 3 | The app's belief page prints "Dewey <number>" on its metadata line when the field is set. The static site renders none, and neither `content/topics.csv` nor `content/pages.csv` has a Dewey column. Open owner decision there. |
| 7 | The other Belief Template sections (Objective Criteria If True / If False, Core Values Conflict, Conflict Resolution, Compromise and Obstacles, Biases, General to Specific, Similar Beliefs) | Partly implemented | `tpl-belief-template.md` rows 25 to 60 | All render where rows exist; most beliefs have few or none filled in (Biases on 4 beliefs; 13 upstream and downstream rows in the whole corpus). |

The live page (crawl 04) is different: a list of analysed books (Hamlet, A Farewell to Arms, Getting to Yes and
others) above a book-analysis template with Validity Weight and Quality Weight columns. The export promises neither.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Add Song (and decide on other media kinds) to the work types** (row 5; work). Add `Song` to the `type` list in `ise_tables.py:289` and 336, and to `KINDS_OF_WORK` (`render_site.py:4020`), so a song can be filed the way the template expects. Grouped per-medium headings are a layout choice the Type column already covers.
- [ ] **Belief Template gaps** (rows 6, 7; work or owner decision as marked there). For row 6 the app already carries `deweyNumber`; a static `dewey` column would mirror it. Closed by the to-dos in `SCRATCH/out/tpl-belief-template.md`.

## Books that agree

Source: PBWorks export, Drive file 11jguxwK5-MvQ-38zvMK-5KBuy14egbUu (2026-03-12T03:23:05Z). Last edited: export header time=1767322543 (2026-01-02), by Mike.

The export is the blank Belief Template headed "Belief: Other Examples" (Topic: truth scores > ReasonRank). Rows that
match the Books page above are not repeated.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | The page's title: for a belief, the books that agree with it (and, by the template's two columns, those that oppose it) | Implemented | `render_site.py:1055-1072`; `render_site.py:1572-1597`; e.g. any `p/<belief>.html` with a Media Resources section | A belief page lists the works that support it and those that weaken it, on 87 of 245 beliefs (87 with supporting works, 83 with weakening ones). Each work page lists every belief it backs, and which way. |
| 2 | Each agreeing or opposing row carries a score with "[+Points]" and "[-Points]" contributions that total into the belief | Refused by design (checked) | `render_site.py:1069` (Media Resources caption); `render_site.py:1517-1523` (`MEDIA_DEFS`) | A work row scores (2 x Quality - 1) x Bears x Influence x Importance and is "shown, not counted": the belief's score is its reasons, findings and predictions, "because a book is a container for reasons rather than a reason". |
| 3 | Rows are ranked so the best books come first ("Top Scoring") | Implemented | `render_site.py:1065` (sort by score) | Work rows sort by their signed score. Until a work's quality and influence are argued every row scores 0, so the order is the order typed (7 of 361 works have quality arguments). |
| 4 | The rest of the Belief Template (argument, evidence, criteria, values, conflict resolution, biases, media, general to specific, similar beliefs) | Partly implemented | Books table rows 2 to 7 above | Same findings. |

The live page (crawl 05) is a book template ("[Book Title] by [Author] is a Great Book") with an Overall Score Summary
whose Total Impact Score is Validity x Quality x Topic Overlap x log(Reach). The export promises none of it; that
formula exists only in the app's retired books feature (`src/features/books/services/book-scoring.ts:40-71`).

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Argue quality and influence on the works already filed** (row 3; work). Content, not code: with 354 of 361 works unargued, "top scoring" books cannot be told apart. A few quality and influence reasons on the most-cited works would make the ranking mean something.

## book

Source: PBWorks export, Drive file 1xSWEdm5UnKP0qL8KGolbzdXV2QiV-jPM (2026-03-12T03:31:53Z). Last edited: export header time=1745165609 (2025-04-20), by Mike.

The export is the Belief Template headed "Belief: Beyond Ratings: A Combat Report for Ideas" (Topic: books >
debate-tested as reasons to agree or disagree), with five reason rows typed and nothing scored.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Books are "debate-tested as reasons to agree or disagree" (the topic line) | Implemented | `render_site.py:1055-1072`, 1599-1609 | A book is filed on a belief page as supporting or weakening it, and its own page carries quality and influence arguments for and against, each a scored row. |
| 2 | Reasons to agree "Crowd", "Experts"; reasons to disagree "Pattern detection at scale", "Contextual nuance", "Deep domain analysis" | Not determined | `docs/BELIEF_PAGE_RULES.md` Rule 3 | The rows are two-word fragments with no claim, so what they assert (who should judge a book, perhaps, or crowd and experts against software) cannot be checked. Rule 3 requires an argument cell to be a complete proposition. |
| 3 | Potential Benefits "Improvements created / Who gains / Positive externalities"; Potential Costs "Problems created / Who loses / Negative externalities" | Implemented | `render_site.py:940` (who column), 969-970 | Cost and Gain rows name who gains or pays (411 cost-benefit rows have a `who`), and the interest roll-up reads them back. Externalities are not a separate column. |
| 4 | Obstacles prompts "What prevents acknowledging costs? Incentives for extreme positions?"; Biases prompts "Confirmation bias? Motivated reasoning? Availability heuristic?" | Implemented | `tpl-belief-template.md` row 46; `render_site.py` obstacle and bias sections | Sections exist and print where rows are filed: 8 obstacle rows and 8 bias rows in the whole corpus. |
| 5 | The rest of the Belief Template | Partly implemented | Books table rows 2 to 7 above | Same findings. |

The live page (crawl 06) is a method essay ("The Logical Validity Score: Battle-Testing Ideas", the six Logic
Battlegrounds, influence metrics from citations, sales and shares). The export promises none of it. The app's retired
books feature (`src/features/books/services/logic-battlegrounds.ts`, `book-scoring.ts:40-44`, log10 of reach) follows
the live page and runs nowhere.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Rewrite the five reason rows as claims, or drop them from the wiki page** (row 2; work). On the PBWorks page, not in the repository: for example "A crowd's verdict on a book is harder to buy than an expert's" in place of "Crowd". Until then there is nothing to file.

## media

Source: PBWorks export, Drive file 1AgIEwDf7-CkA55k1UeUP48GPgMZnPJDp (2026-03-12T02:51:31Z). Last edited: export header time=1767556171 (2026-01-04), by Mike.

The export is the blank Topic Template headed "Topic: media" (breadcrumb Hamlet > Media Truth Score > Media Genre and
Style Scores > media). Only its Related Topics row is filled in. This page is the "Media Framework" that every
topic's Best Media section links to ("See: Media Framework"). Template rows are as in the Media Truth Score table,
rows 3 to 14.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A "media" page that frames the media section of every topic ("See: Media Framework" under Best Media and Resources) | Replaced by another mechanism | `SCRATCH/site/media.html`; `method.html#media`; `lists.html#works`; `render_site.py:2296-2297` | The static site's framework is the best-works page (every work by kind, ranked under each yardstick) plus the method section. The topic Best Media caption says "Quality and impact are argued on the work's own page" but does not link either page. |
| 2 | Related Topics: parent "Media Analysis Template", child "Hamlet", sibling "Media Truth Score", opposing "Media Genre and Style Scores" | Partly implemented (checked) | `templates/media-analysis-template.html`; `render_site.py:1553` (`render_media` follows it); `content/pages.csv` | The Media Analysis Template is the layout of every work page. There is no Hamlet page (0 matches in `pages.csv`), no page named Media Truth Score, and no genre or style scores (see that page above). |
| 3 | It is a topic page with the Topic Template sections, filed under Hamlet | Not implemented (checked) | `content/topics.csv` | No "media" topic exists. `news-and-media` is a different subject (how news is made, paid for and trusted), has no axis, and prints only Sub-topics, Beliefs filed beneath and Contribute. Filing a method under a play reads as an artefact of the template paste. |
| 4 | The Topic Template sections themselves | Partly implemented | Media Truth Score table rows 3 to 14 | Same findings. |

The live page (crawl 07) is the Media Analysis Template itself (Work Quality, Societal Influence, Epistemic Impact
= Truth x Linkage x Reach, Core Beliefs Advocated). The static site's work pages follow the repo copy of that template
(`templates/media-analysis-template.html`); the export promises none of it.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Link Best Media to the media framework** (row 1; work). Add a "See: how media is scored" link to `method.html#media` and `media.html` under the topic Best Media caption (`render_site.py:2297`), matching the template's "See: Media Framework".
- [ ] **File Hamlet, or drop it from the wiki's related links** (row 2; work). Content: the wiki's one worked fiction example has no work page here. Adding it as a Book with a belief it carries would also exercise fiction on the work template.

## Media Discovery and Sorting

Source: PBWorks export, Drive file 1Q8G0g4HMaLIpgGBKuLSBtvHF6TA7TQnH (2026-03-12T02:31:24Z). Last edited: export header time=1763239249 (2025-11-15), by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Users can explore media by combining filters across all dimensions", as in the seven example queries (by truth, depth, impact, side, tone, originality, period) | Not implemented (checked) | `tools/static-site/render_site.py:4163` (`kind_section`), 4227-4288; `src/app/media/page.tsx:26-36`; searched both for filter, facet, searchParams on media | The static best-works page groups works by kind and ranks each kind under each yardstick; nothing can be combined or filtered. The home search finds claims by words. The app's `/media` is one list sorted by epistemic impact, with no filters. |
| 2 | "For any belief, users can sort media by" a chosen key | Not implemented | `render_site.py:1065` | A belief's Media Resources rows have one fixed order, by their signed score; a reader cannot re-sort them. The sort options below are judged by whether the site ranks works by that key anywhere. |
| 3 | Sort by "Impact/Reach (most viewed/read/influential)" | Partly implemented | `render_site.py:4028-4029` (Most important), 1368 ("Reach: not recorded") | Works rank by argued Influence on `media.html`. Reach is never recorded, so "most viewed/read" is absent. The app stores `reach` (`prisma/schema.prisma:1408`). |
| 4 | Sort by "Truth Score (most accurate)" | Implemented | `render_site.py:4026-4027`, 4071-4077; `SCRATCH/site/media.html` | "Most accurate" ranks each kind by the accuracy of what the work backs. |
| 5 | Sort by "Quality Score (best crafted)" | Implemented | `render_site.py:4030-4031` | "Best made" ranks by the argued Quality score. |
| 6 | Sort by "External Linkage (most influential on this belief)" | Partly implemented | `render_site.py:1055-1066` | On a belief page each work row multiplies Bears (its linkage to that belief) by Influence and sorts by the result, so this is the default order there, not a choice. Bears is argued on 3 of 375 rows. |
| 7 | Sort by "Internal Linkage (most central themes)" | App only | `src/app/media/[id]/page.tsx:185-232` (claim ledger, Centrality column) | The app lists a work's claims with their centrality to the work. The static site has no theme or claim list inside a work; its "Centrality" is the Bears linkage to a belief. |
| 8 | Sort by "Genre/Style match (best fit for preferences)" | Not implemented | see Media Genre and Style Scores row 4 | No style scores exist to match against. |
| 9 | Sort by "Pro vs. Con (supporting or opposing the belief)" | Implemented | `render_site.py:1070`, 1582-1583 | Supporting and weakening works sit in separate tables on every belief page; a work page shows which way it bears on each belief. |
| 10 | Sort by "Recency (newest or most historically significant)" | Not implemented (checked) | `content/pages.csv` columns; `prisma/schema.prisma:1375` (`year Int?`) | The static site records no year for a work (only `where_found`), so nothing can be ordered by date. The app has a `year` field and does not sort by it. |
| 11 | Sort by "Epistemic Impact (Truth x Reach)" | App only (checked) | `src/core/scoring/media-truth.ts:142-146`; `src/app/media/page.tsx:29-36` | The app computes signed truth x reach and orders `/media` by it. The static site computes no such product ("nothing is multiplied by it", `render_site.py:1368`). |
| 12 | "Media Quality Score: Originality + Depth + Truth", range -1.0 to +1.0 | Refused by design (checked) | `render_site.py:1566-1568` ("Two questions, kept apart on purpose"), 1517 | Quality is craft only and "says nothing about whether the work's message is true"; it runs 0 to 1 from argued reasons, starting at 0.50. Originality and depth are not separate inputs. The page's own Genre and Style page asks for the same separation. |
| 13 | "Media Truth Score: Accuracy of central claims", range -1.0 to +1.0 | Implemented (checked) | `render_site.py:4065-4077`; `src/core/scoring/media-truth.ts:105-135` | Both implementations put it on -1 to +1, weighting each claim or belief by how central it is to the work (static: Bears; app: claim centrality). |
| 14 | "Impact / Reach: Audience size and cultural presence", 0 to infinity | App only (checked) | `prisma/schema.prisma:1407-1408`; `render_site.py:1319`, 1368 | The app stores a reach count. The static site lists reach as a typed input "where one is recorded", but `content/pages.csv` has no column for it and every work page prints "not recorded". |
| 15 | "Internal Linkage: Centrality to the work itself", 0 to 1 | App only | as row 7 | As row 7. |
| 16 | "External Linkage: Influence on public belief", 0 to 1 | Partly implemented | `render_site.py:1055-1066`, 1605-1609 | Split in two: Bears (does the work bear on this belief, 0 to 1) and Influence (did it change minds, argued). No single number says how much the work moved one particular belief in public. |
| 17 | "Genre / Style Scores: Tone and emotional profile", 0 to 1 | Not implemented | as row 8 | None. |
| 18 | "Epistemic Impact: Truth x Influence", minus to plus infinity | App only | as row 11 | As row 11. |

The live page (crawl 08) matches the export.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Let a reader filter and sort the best-works page** (rows 1, 2; work). A small script on `media.html` (the page already lists every work with its accuracy, influence, quality and citation count) could filter by kind, side and topic and re-sort by any yardstick, like the existing `contribute.js` runs client-side; touches `render_site.py:4227` and a new or existing static script.
- [ ] **Record reach and year for a work** (rows 3, 10, 14; work). Add `reach`, `reach_source` and `year` columns to the pages table for media rows (`ise_tables.py`), print them on the work page and add Most read and Newest as yardsticks. Reach stays a typed, sourced number, never a score.
- [ ] **Decide whether the static site publishes Epistemic Impact** (rows 11, 18; owner decision). Once reach is recorded, accuracy x reach is one line of code, but it is a new published number, and the static site's own definition says "a large audience that already agreed is not influence", which argues for accuracy x Influence instead of x Reach. The app and the static site would then need to agree.
- [ ] **Decide whether works get an internal claim list** (rows 7, 15; owner decision). The app's claim ledger scores a work by its claims' centrality; the static site scores it by the beliefs that cite it. Adopting the app's model on the static site would change every work's accuracy number.
- [ ] **Style match** (rows 8, 17). Waits on the Media Genre and Style Scores decision above.

## Media Linkage Scores

Source: PBWorks export, Drive file 1WdHUuwde_8j_zGq5C1ttbrSVD2SDFSqu (2026-03-12T02:31:24Z). Last edited: export header time=1763239093 (2025-11-15), by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Each piece of media has two linkage scores, both derived from structured argument evaluation" | Partly implemented | `tools/static-site/render_site.py:1055-1066`, 1580-1583 | The static site has one: Bears, a linkage page per (work, belief) pair, argued like any page and starting at DEFLINK = 1 (`conformance.py:17`). There is no internal linkage. |
| 2 | Internal Linkage, "How central a theme, character, or idea is to the media's meaning" | App only (checked) | `prisma/schema.prisma:1436-1460` (`MediaClaim.linkageScore`, "Centrality (0-1)"); `src/app/media/[id]/page.tsx:185-232` | The app stores a centrality for each claim a work makes and weights the Media Truth Score by it. It is a stored number, not argued (see row 3). Claims, not themes or characters. |
| 3 | Internal linkage process: users propose "X is central to this work", others give reasons and evidence, "System calculates Linkage Score based on argument performance" | Not implemented (checked) | searched `tools/static-site/` and `src/` for a centrality claim page, theme, aspect | Neither implementation has a page where a work's centrality claim is argued. The app's centrality column defaults to 0.5 and is typed; the static site has nothing inside a work to be central. |
| 4 | External Linkage, "How much a work has shaped, reinforced, or challenged public beliefs, historically or currently", one score per (work, belief) | Partly implemented | `render_site.py:1605-1609` (Influence Arguments), 1517-1520 (`MEDIA_DEFS`) | Split in two: Influence is argued once per work ("did it change what people think, say or do"), and Bears per belief says only whether the work bears on it. A per-belief influence number (Silent Spring on chemical regulation, 0.95) does not exist. Influence is argued on 3 of 361 works. |
| 5 | Each linkage is "scored like everything else by the performance of pro/con sub-arguments and evidence" | Implemented | `tools/static-site/score_reference.py:172`; `render_site.py:1061` (`c.pg(d.get('link'), DEFLINK)`) | A Bears linkage page is scored by the same rule as every page; an empty one reads the default. Only 3 of 375 media rows point at an argued linkage page. |
| 6 | "For every belief, we should be able to identify the political cartoon, image, movie, or song that is currently, or has in the past done the most to strengthen or weaken each belief" | Partly implemented | `render_site.py:1055-1072`; `ise_tables.py:289` | A belief's Media Resources tables rank works by (2 x Quality - 1) x Bears x Influence x Importance, so the top row is that work once these are argued. Today 87 of 245 beliefs list any work, every unargued row scores 0, cartoons, images and songs are not work types, and "currently" and "in the past" are not told apart. |
| 7 | The worked examples (Cuckoo's Nest themes; Silent Spring, Uncle Tom's Cabin, An Inconvenient Truth, Super Size Me) | Not implemented (checked) | `content/pages.csv` | None of these works is filed (0 matches). |

The live page (crawl 09) matches the export.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Decide whether influence is argued per belief** (rows 1, 4, 6; owner decision). The page wants one external linkage per (work, belief); the static site argues influence once per work and multiplies it by a relevance linkage. A per-belief influence page (for example "Silent Spring changed what people believe about chemical regulation") would change what a Media Resources row scores.
- [ ] **Decide whether works get argued internal centrality** (rows 2, 3; owner decision). Same question as Media Discovery and Sorting rows 7 and 15. If yes, the app's typed centrality should become an argued page too, so the two implementations agree.
- [ ] **Add Cartoon, Image and Song as work types** (row 6; work). `ise_tables.py:289`, 336 and `KINDS_OF_WORK` (`render_site.py:4020`); together with the Song to-do under Books.
- [ ] **File the page's examples** (row 7; work). Content: Silent Spring with its belief and an Influence argument would be the first work whose external influence is argued end to end.
