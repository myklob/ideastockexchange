# Batch b7-media-books-laws, part 2

Static site checked against the fresh build at `SCRATCH/site/` and `tools/static-site/` source. Next.js checked under
`src/`. Exports saved under `SCRATCH/export/b7-media-books-laws/` with the crawl's file prefix (so "The best webpages"
is `15-`, not `14-`). Skeptic re-check 2026-11-28 against master 47f5535 and `SCRATCH/site-now/`: cited lines re-found and matching (Media Resources caption `render_site.py:1069`, Legal Framework :1074, Reach "not recorded" :1368, `MEDIA_DEFS` :1517-1523; 10 `law` rows on 4 pages and 8 `impact` rows in `content/edges.csv`).

## Media Quality Score

Source: PBWorks export, Drive file 1X_jqOgFkn5dOJ9Jm3EOoBd7WnZVs8J0U (2026-03-12T02:51:08Z). Last edited: export header time=1763238446 (2025-11-15), by Mike.

The export is the blank Topic Template with a one-line definition and the page's claim pasted into the Spectrum 1
rows. The template's own section promises are audited row by row in `SCRATCH/out/tpl-topic_template.md` and, for an
identical sibling export, in part 1 of this batch (Media Truth Score, rows 3 to 14); they are not repeated here.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A per-work quality score: "the overall creative and intellectual merit of a work" | Implemented | `tools/static-site/render_site.py:1517-1518` (`MEDIA_DEFS`), 1599-1603 (Quality Arguments); `p/<work>.html` "quality" total | Every work page carries Quality Arguments for and against and prints "quality" from them, scored like any page (0.50 until argued). Built site: 7 of 361 works have any quality argument, so nearly all read 0.50. App: `src/app/media/[id]/quality/page.tsx` does the same as a belief-template page, "Is X a great film?". |
| 2 | Quality is scored "regardless of how many people it reaches" | Implemented | `render_site.py:1519` (Influence def), 1605-1609 | Influence is a separate argued score and reach a separate typed number; neither enters Quality. |
| 3 | Quality is scored "regardless of how accurate it is" | Partly implemented | `render_site.py:1517`, 1566-1568 | Whether the work's message is true is kept out ("says nothing about whether the work's message is true"), but the static Quality definition includes "accurate in its checkable facts", so factual accuracy is one of the things Quality arguments are about. |
| 4 | Quality "includes separate scores for originality, depth, and truth" (the claim on every Spectrum 1 row) | Not implemented (checked) | searched `tools/static-site/` and `src/` for originality, depth, sub-score; `src/features/books/services/book-scoring.ts:51-58` | Static site: one quality number, no sub-scores. App `/books/[id]` prints a Book Quality Score described as "Writing, goals, engagement, originality" (`src/app/books/[id]/page.tsx:83-92`), but `calculateQualityScore` (clarity 0.2, goals 0.3, engagement 0.2, originality 0.15, historical importance 0.15) is called by nothing; the shown number is the stored `qualityScore` (default 75). Depth and truth sub-scores exist nowhere. |
| 5 | The page is filed as a topic ("Home > Topics > Media > Media Quality Score") with the template's sections | Replaced by another mechanism | `SCRATCH/site/method.html#media`; `media.html#yardsticks`; `content/topics.csv` (no such topic) | A score is explained on the method page and the "What best can mean" yardstick table (Best made = Quality), not on a topic page. |

The live page (crawl 10) is different from the export: it has a "Sub-Scores" list (Originality, Depth, Truth) and a
worked table (Silent Spring 0.95/0.90/0.92 gives 0.92). The export keeps only the claim naming the three sub-scores.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Decide whether Quality has sub-scores** (row 4; owner decision). Originality, depth and truth as separate argued pages would change what "quality" means on 361 work pages. Smallest version: let a quality argument carry a typed facet (`originality`, `depth`) in the same way it carries `pattern`, print a per-facet subtotal on the work page, and leave the quality number as it is; `render_site.py` `media_pat_table` and `ise_tables.py`.
- [ ] **Say whether factual accuracy belongs in Quality** (row 3; owner decision). The wiki keeps accuracy out of Quality; the static definition puts "accurate in its checkable facts" in. Either reword `MEDIA_DEFS[0]` or note on `method.html#media` that checkable facts are craft and the message's truth is Accuracy.
- [ ] **Wire or remove the app's book quality formula** (row 4; work). `calculateQualityScore` in `src/features/books/services/book-scoring.ts` has no caller while `/books/[id]` describes its factors; call it from `book-service.ts` or drop the caption.

## Media Logical Validity Score

Source: PBWorks export, Drive file 1CSfiONQTFQN5i7EroBSJFJmVJBMU6AeO (2026-03-12T02:31:24Z). Last edited: export header time=1763238723 (2025-11-15), by Mike.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Each claim, implied argument, or assumed cost, benefit ... advocated verbally or hinted at will be listed" for a work | Partly implemented | `tools/static-site/render_site.py:1572-1597` (Beliefs This Work Carries); app `src/app/media/[id]/page.tsx:180` (Claim Ledger) | Static: a work page lists every belief page that cites it and which way. Only claims filed from a belief page appear; nothing lists a work's implied costs or benefits, or a hinted claim, as such. App: a per-work Claim Ledger of extracted claims, empty ("No claims extracted yet") unless seeded. |
| 2 | "Each of these claims will have their own logical validity score" | Implemented | `render_site.py:4065-4069` (`carried_truth`) | Each row reads the belief's truth from its own page, put on -1..+1 and flipped when the work argues against it. App: `src/core/scoring/media-truth.ts` reads each claim's linked belief net. |
| 3 | "and a linkage score to the media assessing ... how central to the point of that media" the claim is | Implemented | `render_site.py:1580-1583`; `p/<work>.html` "Centrality" column | Centrality is the Bears linkage page for that row, or the grey constant (DEFLINK) until argued. App: `linkage` (0-1 centrality) per claim, `media-truth.ts:41`. |
| 4 | "The overall logical validity score will be a weighted measurement representing the overall positive or negative logical validity of these arguments" | Implemented (checked) | `render_site.py:4071-4076` (`work_accuracy`), 1592 | Σ(carried truth x centrality) / Σ(centrality), signed -1..+1, printed as "Accuracy of what it backs". App: the same formula as the Media Truth Score, `media-truth.ts:1-12`. App `/books/[id]` also prints a "Logical Validity Score" 0-100 from `calculateWeightedValidity` (Σ validity x centrality / Σ centrality, `src/features/books/services/book-scoring.ts:7-22`). |
| 5 | "... multiplied by our confidence level that they can be ascribed to that media" | Partly implemented (checked) | `render_site.py:4071-4076`; `book-scoring.ts:7-22` | No separate ascription confidence. One Bears linkage page stands for both "is this claim really the work's" and "how central is it". Neither engine has a second factor. |
| 6 | A Media Truth Score: "how accurately and responsibly a piece of media represents reality, and how central those claims are to its message" | Implemented | as rows 2 to 4 | Same computation; the static site does not use the name (part 1, Media Truth Score row 1). |
| 7 | "Genre doesn't matter. Fiction, news, documentary, and opinion are judged by one standard" | Implemented (checked) | `render_site.py:4071-4076`; app `src/core/scoring/all-scores.ts:196-205`, `media-truth.ts:17-21` | Static: no genre input anywhere in a work's accuracy. App: once claims are scored genre drops out, but until then a work sits at a genre prior (peer reviewed 0.90 down to social media 0.15), so in the app genre does set the starting number. |
| 8 | Worked examples: Silent Spring and The Good Earth score high, propaganda scores low | Not implemented (checked) | `grep -i "silent spring\|good earth" content/pages.csv` (0 hits) | Neither work is filed, so the examples are not on the site. Content, not code. |

The live page (crawl 11) matches the export.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **List a work's implied claims, costs and benefits** (row 1; work). Let a work page take rows of its own (`section=carries`) that point at a belief page, so a claim the work makes can be filed from the work without first finding the belief; cost and benefit rows could point at a belief's CBA rows. Touches `ise_tables.py`, `render_site.py` `work_cites`, `intake.py`.
- [ ] **Decide whether ascription is its own factor** (row 5; owner decision). The wiki multiplies by "confidence that they can be ascribed to that media" on top of centrality. Adding it changes every published work accuracy; the alternative is to say on `method.html#media` that the Bears linkage page argues both.
- [ ] **File the page's own examples** (row 8; work). Add Silent Spring as a work cited on a pesticide belief, which would also give the media pages a worked case.

## Why we need to track media that can be said to support or weaken each belief

Source: PBWorks export, Drive file 1lxc58wl7Qam9cMsADUxkLKFgsebcplc4 (2026-03-12T02:31:24Z). Last edited: export header time=1763250531 (2025-11-15), by Mike.

Mostly motivation (Plato, Voltaire, the reach asymmetry). The checkable promises are few.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "systematically track which media strengthens or weakens specific beliefs" | Implemented | `tools/static-site/render_site.py:1068-1072` (Media Resources, Supporting and Weakening); 1572-1597 (work page, Beliefs This Work Carries); `SCRATCH/site/media.html` | 375 `media` rows in `content/edges.csv`; 87 of 245 belief pages print a Media Resources section, and each work page lists the beliefs it backs and which way. App: `src/features/belief-analysis/components/MediaSection.tsx` and `/media/[id]`. |
| 2 | Each work's reach is tracked ("reach: hundreds", "50 million", "2 billion") | App only (checked) | static `render_site.py:1368` ("Reach: not recorded"), 1519; app `prisma/schema.prisma:1407-1408` (`reach`), `src/app/media/page.tsx:171`, `src/app/media/[id]/page.tsx:144` | Static: the method names reach as "a separate, typed number", but `content/pages.csv` has no reach column and every work's engine table says "not recorded". App: `Media.reach` stored and printed on the index and work pages. |
| 3 | An "Influence Ratio": entertainment reach against the reach of the expert debate on the same question | Not implemented (checked) | searched both implementations for ratio, influence ratio, reach comparison | Nothing compares the reach of works on one belief, and the static site records no reach to compare. |
| 4 | Influence is tracked apart from truth ("wins by orders of magnitude, regardless of truth content") | Implemented | `render_site.py:1519`, 1605-1609 (Influence Arguments), 4025-4030 (Most accurate and Most important yardsticks) | Influence is argued on each work's page and ranked as its own yardstick, separate from Accuracy. Only 3 of 361 works have any influence row (8 `impact` rows in `edges.csv`), so nearly every work reads the default. |
| 5 | Entertainment media is tracked, not only scholarship: "Movies, music, and memes", a Netflix series, a TikTok | Partly implemented | `render_site.py:4020-4021` (`KINDS_OF_WORK`); `tools/static-site/vocab.py:285-291` (`source.*`); app `prisma/schema.prisma:1371` | Static kinds are Book, Study, Report, Article, Film, Podcast, Video; there is no song, album, TV series or meme kind. The corpus holds 6 films and 3 podcasts among 361 works, all cited on policy beliefs. App `mediaType` also allows song, poem and image. |
| 6 | Linked pages such as "Which Movies Make Terrible Behavior Look Cool" (works that reward a bad choice) | Partly implemented | `render_site.py:1505-1506` (`PERSUASION`, "Rewarded choice") | The pattern can be named as a reason on a work page, but no list ranks works by it, and no work names it yet. |

The live page (crawl 12) matches the export.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Record reach on the static site** (rows 2, 3; work). Add a typed `reach` (with its source) to media pages in `content/pages.csv`, print it on the work page and in Media Resources, and fill the engine table's Reach line; it stays read by no score, as `MEDIA_DEFS` already says. Then a belief page can print reach by side, which is the page's Influence Ratio; touches `ise_tables.py`, `render_site.py`, `sync_content.py`.
- [ ] **Add the entertainment kinds** (row 5; work). Add song, TV series and social post kinds to `vocab.py` `source.*` and `KINDS_OF_WORK`, and file a few entertainment works on the beliefs they carry.
- [ ] **List works by persuasion pattern** (row 6; work). A short list on `media.html` of works where a pattern is named, ranked by that reason's score, once any is named; `render_site.py` `render_media_index`.

## We should organize media to clearly link them to the beliefs they support or oppose

Source: PBWorks export, Drive file 1_MaUnukRz95Lsli-om8ApQEfHNjC5mb7 (2026-03-12T02:51:24Z). Last edited: export header time=1734831350 (2024-12-22), by Mike.

The export is the blank Topic Template under a one-sentence thesis. Its template rows are those of part 1, Media
Truth Score rows 3 to 14, and `SCRATCH/out/tpl-topic_template.md`; only the thesis is audited here.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "organize media to clearly link them to the beliefs they support or oppose" | Implemented | `tools/static-site/render_site.py:1068-1072` (belief page Media Resources); 1572-1597 (work page); `SCRATCH/site/media.html` | Each work is a row on a belief page, under Supporting or Weakening, linking to the work's own page; the work page links back to every belief that cites it with "supports" or "opposes". |
| 2 | Linking promotes "critical evaluation of diverse perspectives": both sides shown together | Implemented | `render_site.py:1069-1070` (`stacked`, Supporting then Weakening), 689-694; 1612-1632 (The Strongest Case Against What It Carries) | Supporting and weakening works print on one page, stacked (a six-column table does not fit half a page, `stacked` docstring), and each work page prints the best-scoring reason against each belief it backs. App: `MediaSection.tsx` shows pro and con media. |
| 3 | The thesis is filed as a page of its own that can be argued (Home > Topics > ...) | Not implemented (checked) | `grep -i "organize media" content/pages.csv` (0 hits); `content/topics.csv` | No belief or topic page carries this claim. The static site states the practice on `method.html#media` instead of arguing it. |

The live page (crawl 13, edited about two years ago) is a full essay, not the template. It promises user-submitted
top media across books, movies, songs, laws, websites, videos, images and podcasts, and an "Impact Score = Sales x
Engagement x UGC x Citation x Viewership x Validity x Linkage x Unique". The export promises none of it. For reference
only: the static row score is (2 x Quality - 1) x Bears x Influence x Importance (`render_site.py:1063`), with no sales,
engagement, rating, citation or viewership factor.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **File the thesis as a belief, or drop it from the topic list** (row 3; work). Either add "Linking each work to the beliefs it supports or opposes improves how readers judge them" as a belief page with the reasons the live essay gives, or record that methods are argued on `method.html`; `content/pages.csv`.

## The best webpages that agree and disagree with each belief, listed by quality, on the same page

Source: PBWorks export, Drive file 1GywYTxMuyeBReWkDaAhFnyrLtw5Nf_u8 (2026-03-12T02:50:37Z). Last edited: export header time=1763951908 (2025-11-24), by Mike.

The export holds a full essay ("Ranking Webpages by Argument Quality, Not Ad Revenue") followed by an older blank
Belief Template. The template's rows are audited in `SCRATCH/out/tpl-belief-template.md`; only its Media Resources
and Legal Framework rows are kept here (rows 15, 16).

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | The page title: the best webpages that agree and disagree with each belief, "listed by quality, on the same page" | Implemented | `tools/static-site/render_site.py:1054-1072` (Media Resources, sorted by score descending at 1065) | Supporting and weakening works on the belief page, each side ranked by (2 x Quality - 1) x Bears x Influence x Importance. A web page is filed as an Article (128 of 361 works). Since nearly every work's quality and influence are unargued, nearly every score is 0 and the order is a tie. |
| 2 | "Open Scoring on Five Criteria (0-100)": Evidence Quality, Logical Coherence, Relevance, Position Clarity, Cultural Influence | Partly implemented | `render_site.py:1517-1520` (`MEDIA_DEFS`), 1056-1063 | Three of the five exist as argued numbers on 0..1: Quality (which folds in evidence and reasoning), Bears (relevance) and Influence. Evidence Quality and Logical Coherence are not separate scores, and Position Clarity (including steel-man bonus, straw-man penalty) is not scored, though "Weakest opponent" is a Persuasion Pattern (`render_site.py:1507-1508`). |
| 3 | Cultural Influence "NOT measured by raw clicks, engagement bait, viral outrage" but by citations and effect on downstream beliefs | Implemented | `render_site.py:1519`, 1605-1609 | Influence is argued ("is it cited ... does a law or ruling trace to it?") and reach is explicitly kept out ("a large audience that already agreed is not influence"). |
| 4 | Webpages are classified by source tier: "Tier 1 webpage ... Automatic high evidence score", "Tier 4 ... Starts with low score" | Partly implemented | static `tools/static-site/evidence.py` (tiers set where a finding starts); `render_site.py:607`, 867 ("Starts at"); app `src/core/scoring/all-scores.ts:196-205` | Static: source tier sets the starting truth of a finding (an Evidence Ledger row), not of a work; every work's Quality starts at 0.50 whatever its type. App: a work's Media Truth Score starts at a genre prior (peer reviewed 0.90 down to social media 0.15), which is the page's idea applied to truth. |
| 5 | Per argument, a tier tally: "This argument cites 3 Tier 1 webpages and 2 Tier 2" vs "15 Tier 4 webpages (possible Gish gallop)" | Not implemented (checked) | searched `tools/static-site/` and `src/` for Tier 1, T1, tier count, gish | No page counts its sources by tier. The static uniqueness factor and "a finding at 0.50 contributes nothing however often it is listed" (`render_site.py:867`) are the defence against volume instead. |
| 6 | Fallacy flags on a webpage are debated, and "If confirmed, logical coherence score drops" | Replaced by another mechanism | `tools/static-site/fallacy.py:1-17`; `render_site.py:1503-1516` (`PERSUASION`) | A fallacy or persuasion pattern is named as a reason to disagree under the work's Quality Arguments and lowers Quality only once it outscores its replies; a flag alone moves nothing, as the owner directed (CLAUDE.md, Fallacies). `fallacy.py` flags reasons and objections only, never a work. |
| 7 | Webpages "support specific arguments" and "Argument scores adjust based on webpage evidence tier ... Recursive scoring propagates up to parent beliefs" | Refused by design (checked) | `render_site.py:1521` (`MEDIA_DEFS`), 1069 | "A work's row on a belief page is shown and not counted ... a book is a container for reasons rather than a reason." What propagates is a finding filed under a reason, which counts through that reason (`render_site.py:867`). |
| 8 | Step 2 "Community Scores": many users rate 0-100, aggregated by median, "Weighted by evaluator credibility", shown as "Score +/- confidence" | Replaced by another mechanism | `render_site.py:1056-1063`; `tools/static-site/confidence.py:1-21` | No rating exists: every number is computed from argued rows, and votes never move a score (CLAUDE.md, Votes). Confidence is a structural measure of how much work stands behind a page, printed as Conf, not a spread of ratings. |
| 9 | Disagreement flagged when ratings differ by more than 30 points; structured debate; then a jury vote (50% users, 50% domain experts, 60% threshold) | Not implemented (checked) | searched both implementations for jury, threshold, variance, 30 point | No rating spread exists to flag, and nothing resembles a jury. The static site's equivalent is that a disputed score is argued on the row's own page. |
| 10 | Step 1 "Submit Webpage": URL, position (supports or opposes), classification, justification; "Duplicate detection" and "Auto-classification suggestion" | Partly implemented | `render_site.py:1852-1853` (media form, `url=True`, sides supports/weakens); `tools/static-site/contribute.js:1-21`; `tools/static-site/intake.py` | The form takes the work, where to find it, a URL and the side, and opens a prefilled GitHub issue. The duplicate check matches beliefs and claims, so a reworded work title is not caught as a duplicate work. No auto-classification of the work's type. |
| 11 | "All reasoning visible, All votes recorded, Version history tracked, Appeal process available" | Replaced by another mechanism | `content/votes.csv`; git history of `content/*.csv`; `render_site.py` `add_form` | Every row and vote is a line in a public table under version control; an appeal is a reason to disagree filed on the row's page. |
| 12 | Step 5: "Weekly reassessment", "Monthly aggregate score updates" | Replaced by another mechanism | CLAUDE.md (page/edge model, "every number is computed on read"); CI build | No stored scores: every build recomputes every number from the tables. |
| 13 | "Archive after 12 months of no activity" | Refused by design (checked) | CLAUDE.md, static site: "no drafted argument, reason, or analysis is ever deleted" | Nothing is archived or removed; a weak page is ranked lower, never taken down. |
| 14 | "Expert Input Without Expert Gatekeeping": domain expertise weighted, experts judged by track record | Not implemented (checked) | searched for expert weight, track record, credibility in `tools/static-site/` and `src/core/scoring/` | No contributor weight exists in either engine; `added_by` and `u/<login>.html` record who added a row and are read by no score. |
| 15 | Template "Media Resources: Supporting / Opposing" | Implemented | `render_site.py:1069-1070` | Printed as Supporting and Weakening on 87 of 245 belief pages. |
| 16 | Template "Legal Framework: Supporting Laws / Contradicting Laws (local, state, federal laws ... International treaties)" | Implemented | `render_site.py:1074-1077` | Printed as Supporting and Complicating; see the next page's audit for coverage (4 belief pages). |

The live page (crawl 15) carries the same essay; the export adds the old blank Belief Template below it.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Decide whether a work's evidence and reasoning are separate scores** (row 2; owner decision). The page wants Evidence Quality, Logical Coherence and Position Clarity apart; the site folds them into one Quality. Smallest version that changes no number: a typed facet on each quality argument (`evidence`, `reasoning`, `fairness`) with a per-facet subtotal printed on the work page; `render_site.py` `media_pat_table`.
- [ ] **Decide whether a work's type sets where its quality starts** (row 4; owner decision). The app starts a work at a genre prior; the static site starts every work at 0.50. Either give works an `etype` the way findings have, or say on `method.html#media` why a work's type does not set its start.
- [ ] **Print a source-tier tally on each belief page** (row 5; work). Count the belief's findings by `etype` tier ("3 peer-reviewed, 2 official, 15 opinion") under the Evidence Ledger, read by no score; `render_site.py` near 867.
- [ ] **Say plainly that works are not rated** (rows 8, 9, 14; work). One line on `method.html#media`: numbers come from argued rows, votes and contributors carry no weight, and a disputed number is argued on its row's page, which is what replaces median ratings, the 30-point flag and the jury; `method.py`.
- [ ] **Catch duplicate works at intake** (row 10; work). Add media pages to the kinds the media form's duplicate check matches, so a second copy of a book becomes a vote for the first; `contribute.js`, `render_site.py` `claims_index`, `intake.py`.

## Local, federal, and international laws that agree

Source: PBWorks export, Drive file 1gqiZO6EC5XL9kA0gLViDMJGasqzzC5_z (2026-03-12T03:26:55Z). Last edited: export header time=1771701832 (2026-02-21), by Mike.

The export is an old blank Belief Template under the heading "Belief: Why Track Laws That Agree or Disagree with
Beliefs?", filed under "Truth Score > Evidence Score". The text returned ends at Similar Beliefs. Template rows are
in `SCRATCH/out/tpl-belief-template.md`; only the rows about laws, and the template's media split, are kept here.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | The title: each belief tracks the local, federal and international laws that agree with it (and, per the heading, those that disagree) | Implemented (checked) | `tools/static-site/render_site.py:1074-1077` (Legal Framework, Supporting and Complicating), 1854-1855 (law form: "local, state, federal or international"); `p/barring-members-congress-president.html` | A belief page prints laws and rulings that assume it and those that complicate it, each a row with a vote and a source. Coverage is thin: 10 `law` rows in `content/edges.csv`, on 4 of 245 belief pages. App: `src/features/belief-analysis/components/LegalSection.tsx`, rendered by `/beliefs/[slug]`. |
| 2 | Laws are sorted by level: "Local, federal, and international" | App only (checked) | static `ise_tables.py:41` (no level field); app `LegalSection.tsx:15-22` (`jurisdiction`) | Static: no jurisdiction or level column, so a reader cannot tell a city ordinance from a treaty except by the row's words. All 10 filed rows are U.S. federal or state law; none is local or international. App: each legal item can carry a `jurisdiction`, printed beside it. |
| 3 | Laws belong to the evidence side of the score ("Topic: Truth Score > Evidence Score") | Partly implemented | `render_site.py:1074` ("Institutional agreement is a datum, not proof"); `tools/static-site/evidence.py:66-81` (`record` tier, 0.90) | A law filed under Legal Framework is shown and not counted. The same statute filed as a finding of type `record` ("Primary official record: statute, judicial holding, agency rule, sworn filing") starts at 0.90 and does count. So laws can move a score, but only when filed as evidence, and nothing on the page says which way a given law was filed. |
| 4 | A page explaining why laws are tracked, reachable from the section | Not implemented (corrected) | `render_site.py:1074` (link "Laws that agree" to `WIKI['laws']`); `tools/static-site/build_pages.py:36` (`'laws': 'formula'`); `SCRATCH/site/method.html` | The section's "Laws that agree" link goes to `method.html#formula` (confirmed in `site-now/p/barring-members-congress-president.html`), which says nothing about laws; the only uses of "laws" on `method.html` now are as a unit word in the cost-and-benefit categories (`views.py` `RULES`), not an explanation. App: `/law/[id]` is a per-law diagnostic page (operating assumptions, evidence audit, stakeholder ledger) over hand-written example data (`src/features/legal-framework/data/example-laws.ts`), not a page about why laws are tracked. |
| 5 | Template Media Resources grouped by kind: Books, Articles, Podcasts, Movies, Songs, on each side | Partly implemented | `render_site.py:1054-1070` (one table per side, with a Type column) | Works of every kind share one ranked table per side, with the kind in a Type column. There is no Songs kind (see the page on tracking media, row 5). |

The live page (crawl 16, edited about nine months before the crawl, which matches this export's February 2026 time)
is a full essay instead ("Laws Are Society's Receipts": revealed preferences, laws as Tier 1 evidence, legal consensus
as common ground, natural experiments across jurisdictions, legal change as a progress meter). The export promises
none of it.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Record a law's level and jurisdiction** (row 2; work). Add `jurisdiction` and `level` (local, state, federal, international) to law rows via `extra`, print them in the Legal Framework table, and let the form ask for them; `ise_tables.py`, `render_site.py:1075`, the law form at 1854.
- [ ] **Say whether a law counts** (row 3; owner decision). Either keep Legal Framework shown-not-counted and print that in its caption with a pointer to filing the statute as a `record` finding, or count law rows as `record` evidence. Counting changes published scores.
- [ ] **Point the Laws link at a section that explains laws** (row 4; work). Add a short "Laws and rulings" section to `method.py` (what Legal Framework shows, that it is not counted, how a `record` finding differs) and repoint `WIKI['laws']` in `build_pages.py:36`.
- [ ] **File more laws** (row 1; work). Content: 4 of 245 belief pages have any, and none local or international.

## We should track which scriptures can be said to support or oppose each belief

Source: PBWorks export, Drive file 1rsi6jcznIt48U8E4DvZJbm6b0JPQd5YB (2026-03-12T03:30:59Z). Last edited: export header time=1764184440 (2025-11-26), by Mike.

The export is the same old blank Belief Template as the laws page, under "Belief: We should track which scriptures can
be said to support or oppose different beliefs" ("Topic: truth > linkage"), with three compromise suggestions filled in.
Template rows are in `SCRATCH/out/tpl-belief-template.md`; the media split is row 5 of the laws page above.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Each belief tracks the scriptures that can be said to support or oppose it | Not implemented (checked) | searched `tools/static-site/` (`vocab.py`, `ise_tables.py`, `render_site.py`, `content/*.csv`) and `src/`, `prisma/schema.prisma` for scripture, bible, quran, torah, religious text | No scripture section, row kind or vocabulary entry exists in either implementation. `vocab.py:285-295` offers book, study, article, report, film, podcast, video, person and law as sources; a scripture could only be filed as a Book under Media Resources, and none is. |
| 2 | The scripture-to-belief tie is a linkage question ("Topic: truth > linkage"): how strongly a passage bears on the belief | Partly implemented | `render_site.py:1059` (Bears linkage on each Media Resources row) | The mechanism exists for any work (a Bears linkage page per row, the constant until argued), so a scripture filed as a work would get one. Nothing is filed, and there is no per-passage row (a verse rather than the whole book). |
| 3 | The proposal itself is argued as a belief, with the compromise "a pilot program for scripture analysis in a limited context", "engage religious leaders", "focus on shared values" | Not implemented (checked) | `content/pages.csv` (0 pages mention scripture); `content/topics.csv` (`religion` topic, 2 beliefs) | No belief page carries this claim. The Religion topic exists with 2 beliefs, neither about scripture. |

The live page (crawl 17) is a filled-in argument tree (reasons such as "This would surface competing teachings within
traditions"), not the blank template; the export promises none of those reasons.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Decide whether scriptures are tracked, and how** (rows 1, 2; owner decision). Choosing between filing scriptures as works under Media Resources (no code, but a whole book per row) and a new `scripture` section with one row per passage, its tradition and a Bears linkage, is a choice between two designs. The second touches `vocab.py`, `ise_tables.py` (`SECTIONS`), `render_site.py` (a section beside Legal Framework) and the intake forms.
- [ ] **File the proposal as a belief** (row 3; work). Add it under the `religion` topic with the reasons the live page lists and the export's three compromises; `content/pages.csv`, `content/edges.csv`.

