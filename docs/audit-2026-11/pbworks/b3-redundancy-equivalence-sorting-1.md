# Batch b3-redundancy-equivalence-sorting-1: combining, duplication, equivalence, overlap (PBWorks export audit)

Ten of the eleven pages are in the PBWorks export on Drive (March 2026 copies); `Belief_equivalency_Score` is not, so
it is audited from the live crawl. Every exported page is a page template rather than prose: six are the belief
template (01, 02, 05, 06, 07, 10) and four the topic template (03, 08, 09, 11). The shared belief-template rows were
audited in full under ReasonRank, and the topic-template rows under truth, in
`SCRATCH/out/b1-core-scoring-1.md`; this batch refers back to them and audits in full only what the templates on
these pages add: the reasons, spectrum cells and definitions typed into them, which is where this batch's theme
(duplicates, equivalence, overlap, grouping) actually appears in the export.

Skeptic's note: rows marked (checked) were verified against master at 08462b8 and the build `SCRATCH/site-check/` (made after PR #275's restore); line numbers were re-found there and will drift with later commits. Built pages cited are under `SCRATCH/site/`: `grouping.html` (the site's own account of grouping), `p/2027-will-hotter-than.html`
(a page with Similar Beliefs; the checker found `p/10-year-u-s.html` has none), `p/equiv-barring-members-congress-members-congress-2.html` (an equivalence page).

## combine similar beliefs

Source: PBWorks export, Drive file 1Z_fY9L-Cs9ZNh_UfNCWpdOunnGVRVYpQ (2026-03-12T03:33:20Z). Last edited: page stamp 2025-12-27 (Mike).

The export is the empty belief template titled "combine similar beliefs", topic "[Category]".

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Belief template sections: Argument Trees, Evidence, Objective Criteria, Core Values Conflict, Conflict Resolution, Biases, Media, General to Specific, Dewey, topic line | Partly implemented | same as ReasonRank (b1-core-scoring-1), rows 1-15, 17, 19 | Implemented except externalities (row 11), Songs as a media type (row 14), and a Dewey number (row 17, app only). |
| 2 | "Similar Beliefs (Extreme & Moderate Versions)", two columns | Implemented (checked) (corrected) | `tools/static-site/render_site.py:1088-1090`; `p/2027-will-hotter-than.html` (91 built pages carry the section) | More extreme and More moderate side by side; each wording has its own page and an Equiv column ("Same claim?") read from an equivalence page. |
| 3 | Variants of one belief are combined, not left as separate debates (the page's name) | Partly implemented (checked) (corrected) | `render_site.py:4750-4754` (`grouping.html#variants`); `render_site.py:1270-1288` | Variants are linked under Similar Beliefs and kept apart on purpose (each "has its own page and its own score"); exact wordings are combined only through an equivalence page at 0.90 or more, which changes the wording shown, not the score. |
| 4 | "Top Scoring Reasons to Agree / Disagree" (sorted strong to weak) | Implemented | same as ReasonRank, row 4 | Rows ranked by contribution, the rest folded. |
| 5 | "Belief Positivity Towards Topic: [Scale -100% to +100%]" | Implemented | same as ReasonRank, row 18; `grouping.html#direction` | Typed position -100 to +100, labelled typed, read by no score. |

The live page is a prose explainer (the "Ford trucks are junk" example, mapping thousands of phrasings to one core
belief). None of it is in the export, so it is not audited.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Template gaps carried from ReasonRank** (row 1; work). Same three to-dos as b1-core-scoring-1 ReasonRank rows 11, 14 and 17.
- [ ] **Say on the belief page that variants are kept apart by design** (row 3; work). The Similar Beliefs note at `render_site.py:1088` says "Near 1 means a merge candidate"; add one clause that a variant keeps its own score, as `grouping.html#variants` already says.

## Duplication Scores

Source: PBWorks export, Drive file 1viYPew4zQBjLV5rdwdNjczcmceoYSom3 (2026-03-12T03:24:09Z). Last edited: page stamp 2026-03-07 (Mike).

The export is the belief template titled "Why Volume Is Not Votes", topic "One Page Per Topic > One Page Per Belief",
with the same twelve mechanisms typed, unscored, as reasons under both Agree and Disagree.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Belief template sections | Partly implemented | same as ReasonRank (b1-core-scoring-1), rows 1-19 | As there. |
| 2 | "Why Volume Is Not Votes": repeating a claim or voting for it does not make it truer | Implemented (checked) (corrected) | `tools/static-site/score_reference.py:176-182` (`_once`); `render_site.py:4806-4816` (`grouping.html#moves`); `intake.py:15-19` | The same claim listed again counts once at its strongest reading; a vote is shown beside the score, never inside it. Settled by the owner's October 2026 direction on votes ("votes may decide what is promoted, never what is valid"); the code follows it. |
| 3 | "Duplication Scores" | Replaced by another mechanism (checked) (corrected) | `score_reference.py:34,174`; `similarity.py:15-19,36-39`; `integrity.py:186-190` | No computed duplication score moves a number. A row is multiplied by its argued uniqueness page (DEFUNIQ = 1 when none); the computed wording similarity only flags "Rows that may be the same point twice" (33 built pages carry it). The app instead discounts each later same-side argument by 1 - max Jaccard similarity automatically (`src/lib/propagate-belief-scores.ts:139-176`, `src/core/scoring/duplication-scoring.ts:355`); the static count of 33 pages is confirmed on today's build. |
| 4 | "Independence Scores" | Implemented (checked) (corrected) | `tools/static-site/tally.py:13,60-66`; `render_site.py:1348-1349`; `evidence.py:101,113` | "Independent reasons for / against" is the sum of Uniqueness over each side's reasons; independent replication of a finding raises its weight, capped at REP_CAP x k. |
| 5 | "Topic Overlap Scores" | App only (checked) (corrected) | `src/core/scoring/all-scores.ts:646,893`; `src/features/belief-analysis/components/ScorecardSection.tsx:95` | The app prints "Uniqueness (avg)" from `calculateTopicOverlapScore`. The static site has only a per-page "Wording overlap, unargued" note (`render_site.py:857`, 33 built pages); searched `overlap` in `tools/static-site/*.py` and the built site. |
| 6 | "Grouping Similar Ways of Saying the Same Thing" | Implemented (checked) (corrected) | `render_site.py:43,1270-1288`; `render_site.py:4736-4741` (`grouping.html#wordings`) | Equivalence pages argue "this makes the same claim as that"; at 0.90 or more the shortest wording stands in and every wording is listed, ranked by length. 3 equivalence pages today, none argued yet. |
| 7 | "Grouping Beliefs by Topic and Sub-Topic" | Implemented (checked) (corrected) | `content/topics.csv` (`parent` column); `render_site.py:4768` (`grouping.html#topics`) | Topics nest under categories; every belief is filed under one topic, and `t/<topic>.html` lists what is beneath. |
| 8 | "One Page Per Topic", "One Page Per Belief" | Implemented (checked) (corrected) | `intake.py:1207`; `contribute.js:10,243`; `similarity.py:52`; `p/`, `t/` | One page per claim and per topic; a submission reading 0.70 alike or more is recorded as a vote for the claim already there instead of a new page. |
| 9 | Linkage, Objective Criteria, ReasonRank, Truth Scores, Argument Scores from Sub-Argument Scores | Implemented | same as ReasonRank (b1-core-scoring-1), rows 1-2; `reasonrank.py` | Each is a computed factor or page; covered in batch b1. |

The export lists the same twelve items as reasons to agree and to disagree, none written as a proposition and none
scored, so the page itself breaks Rule 3 (atomic propositions) as a belief page; that is a content fault, not a site
one. The live page is the "Why Volume Is Not Votes" explainer, not audited.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Decide whether computed similarity may discount a score** (row 3; owner decision). The app discounts restatements automatically; the static site counts them until a uniqueness page argues the overlap, which is what the owner's direction ("contributions count from the moment they are posted and are argued down") asks. Either align the app (`propagate-belief-scores.ts:139-176`) with the static rule or publish the app's discount beside it as a second rule, as `tally.py` is.
- [ ] **Print a topic overlap figure on the static belief page** (row 5; work). Add the mean Uniqueness of the page's reasons (already summed in `tally.py`) as a line in the scorecard at `render_site.py:1276`, labelled as read by no score.

## Redundancy Scoring

Source: PBWorks export, Drive file 1ieijbJgi2ZQAqz9c4fW2_aBhjNeQ-ibh (2026-03-12T02:51:14Z). Last edited: page stamp 2026-02-27 (Mike).

The export is the topic template filled in for "Scattered Arguments: Why Good Reasoning Gets Lost", with five
mechanism claims typed into the Spectrum 1 cells. The topic-template rows are those audited under truth.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Topic template: metrics, Spectrums 1 to 4, assumptions, values, compromise, evidence ledger, criteria, media, related topics, contribute | Partly implemented | same as truth (b1-core-scoring-1), rows 2-17 | As there: no topic Importance (row 2), Weak/Extreme renamed Modest/Total (row 5), engagement shown as a section by design (row 7), criteria and media unsorted (rows 14-15). |
| 2 | "Topic Overlap Scores identify when two differently-worded arguments are making the same underlying claim and merge them. If a thousand people make the same point, it registers as one argument with strong support" | Partly implemented (checked) (corrected) | `score_reference.py:176-182`; `intake.py:1207`; `contribute.js:243`; `similarity.py:36-39`; `render_site.py:4819-4825` | The same claim listed again counts once; a new submission reading 0.70 alike or more becomes a vote for the existing claim, so support collects on one page. A differently worded copy is flagged, never merged: `grouping.html` says under "Not built yet" that there is no clustering of restatements and paraphrases in different words are missed. |
| 3 | "Repetition is not confirmation, and the system treats them differently" | Implemented (checked) (corrected) | `score_reference.py:176-182`; `evidence.py:101,113`; `render_site.py:4719` (`grouping.html#repeats`) | A repeated row adds +0.00 with a note; independent replication of a finding raises its starting weight (bounded at REP_CAP = 2 x k). |
| 4 | "Sub-Argument Score Cascades ... the resolution propagates automatically. Every argument that depended on the debunked claim updates in real time" | Implemented | `score_reference.py:1-34,161-174`; `src/lib/propagate-belief-scores.ts` | No score is stored: every page is computed from page and edge on each build, so a changed premise moves every page above it at the next build (CI publishes on each commit). Not real time on the static site; the app propagates on write. |
| 5 | "By plotting a percentage on each of the three spectrums, we can accurately match and organize beliefs that are saying the same thing"; Spectrum 2 lets "equivalent claims ... be matched and grouped correctly" | Not implemented (checked) (corrected) | `render_site.py:4820-4822`; `similarity.py:201-247`; `src/core/scoring/claim-strength.ts:254-275` | Direction and strength are typed labels that place a belief on its topic page; nothing on either site compares them between beliefs. `grouping.html` says so: two beliefs at the same address (direction band, strength, rung) "are not merged or flagged". The app does carry `coordinateDistance` and `isSameCoordinate` (positivity and strength, threshold 0.15), exercised only by `tests/unit/core/scoring/claim-strength.test.ts`: exists unwired, no route calls it. |
| 6 | Spectrum 3 engagement levels as a third matching axis ("the three spectrums are fully independent") | Refused by design (checked) (corrected) | `render_site.py:2527-2530`; same as truth, row 7 | Shown as a section; the topic page says engagement is "a fact about the person, not the belief, so it never feeds the three-part address". |

The live page is the "Scattered Arguments" prose explainer; none of it is in the export.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Topic template gaps** (row 1; work). Same to-dos as b1-core-scoring-1 truth rows 2, 8, 14 and 15.
- [ ] **Group restatements into one entry** (row 2; work). Cluster the pairs `similarity.py` already finds at MERGE or above (`merge_candidates`, `similarity.py:425`) into one list per claim on `next.html`, each linking a prefilled equivalence-page form; no score reads it.
- [ ] **Flag beliefs at the same address on a topic** (row 5; work). In `integrity.py` (the app's unwired `isSameCoordinate` in `claim-strength.ts` is a ready rule), flag two beliefs on one topic with the same direction band, strength band and rung whose wording reads FLAG alike or more, as a "worth checking" fault; it moves nothing, and `grouping.html#not-built` drops that sentence.

## Belief_equivalency_Score

Source: not in export, audited the live page (http://myclob.pbworks.com/w/page/163582959/Belief_equivalency_Score, crawled copy `SCRATCH/pb/b3-redundancy-equivalence-sorting/04-belief-equivalency-score.txt`). Searched Drive for titles containing Belief_equivalency, equivalency_Score, Equivalency Score and equivalency: only "Belief Equivalency Scores.html" (page 05) and two GitHub-wiki markdown copies. Last edited: "8 months ago" (Mike).

The live page is the empty "Belief Equivalence Scorecard": 17 steps for deciding whether two beliefs merge, link or
stay separate. The repository carries it as `templates/belief-equivalence-scorecard-template.html` (current by
`tools/check_templates.py`: "all 15 templates current").

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A scorecard page comparing two beliefs, Steps 1 to 17 | App only (checked) (corrected) | `src/app/equivalence/[slug]/page.tsx:77-414`; `prisma/schema.prisma:1579-1660` | The app renders Steps 1 to 10, 12, 13 and 15 from a stored `EquivalenceAnalysis` (no panel for Steps 11, 14, 16, 17). The static site's equivalence page is an ordinary claim ("this makes the same claim as that") argued pro and con (`p/equiv-barring-members-congress-members-congress-2.html`). |
| 2 | Step 2 fast path: identical after lowercasing and stripping punctuation, "skip to Verdict = MERGE" | Implemented (checked) (corrected) | `contribute.js:243`; `intake.py:1207`; `similarity.py:52` | Any text reading 0.70 alike or more (an exact match reads 1.00) is treated as the claim already there and recorded as a vote for it. App stores `fastPathPassed` as a typed field. |
| 3 | Step 5 Synonym Convergence Score: agreement of Merriam-Webster, Oxford, WordNet and an embedding model | App only (checked) (corrected) | `prisma/schema.prisma:1596`; `src/app/equivalence/[slug]/page.tsx:187` | A typed field in the app, not computed. The static site uses no dictionary or model; character 4-grams catch inflections and `substitutes()` catches a swapped word (`similarity.py:181`). |
| 4 | Step 6 Strength Delta (certainty, scope, causal force, 0 to 1) | Partly implemented (checked) (corrected) | `prisma/schema.prisma:1598-1608`; `render_site.py:4792-4799` | App stores the deltas typed. The static site types one strength band per belief (Modest, Moderate, Strong, Total) but computes no delta between two beliefs. |
| 5 | Step 7 classification: same claim, same topic different claim, subset or superset, different topic | Partly implemented (checked) (corrected) | `render_site.py:1283` | Static wordings get three verdicts from the equivalence score: same claim (0.90 or more), overlapping claim (0.50 or more), distinct claim. No subset or superset class; Similar Beliefs records more extreme and more moderate versions instead. |
| 6 | Step 8 Overlap Score = Subject x 0.25 + Predicate x 0.35 + Context x 0.20 + Mechanism x 0.20 | App only (checked) | `src/app/api/equivalence/[slug]/score/route.ts:32-36` | Same constants and shape, over typed overlaps. Static site: none. |
| 7 | Step 9 non-equivalence triggers apply a penalty | Partly implemented | `route.ts:38-43`; `similarity.py:65-75,143` | App subtracts typed penalties. The static site has one trigger of its own: a negation or a reversed comparison never merges, whatever the wording overlap. |
| 8 | Step 10 argument battle: pro and anti equivalence arguments with Truth, Linkage, Importance, Contribution; balance Pro / (Pro + Anti) | Partly implemented (checked) (corrected) | `similarity.py:8-12`; `score_reference.py:170-174` | The equivalence page is argued like any claim and its truth score is what the site reads (the wiki's UES). The shape differs, so this is not Implemented: the site scores signed rows (2 x Truth - 1) x Conf x Link x Imp x Uniq from a 0.50 start, not Pro / (Pro + Anti), and has no Contribution column. |
| 9 | Step 12 Final = 0.40 x Synonym + 0.40 x Overlap + 0.20 x Balance + network adjustment - penalties | App only (checked) | `route.ts:38-45`; `similarity.py:429-437` | App computes it with these constants. The static site's rule is ES = w_ces x CES + w_ues x UES with w_ces = 0 until an argued page sets it, so the argued page alone decides; `blend()` is called only by `test_similarity.py`. |
| 10 | Step 13 verdicts: 90-100% MERGE ("redirect one page to the other; combine all arguments"), 75-89% MERGE with note, 50-74% LINK only, under 50% SEPARATE | Partly implemented (checked) (corrected) | `render_site.py:43,151-154,1283`; `route.ts:48-56`; `grouping.html#moves` | App computes the verdict label but merges nothing. Static: at 0.90 the shortest wording stands in for display; arguments are never combined and an equivalence page moves no score. |
| 11 | Step 14 network position adjustment from shared upstream, downstream and evidence | Partly implemented | `similarity.py:382-402`; `prisma/schema.prisma` (`networkAdjustment`) | App: a typed number. Static: pairs are grouped by shared parent to report them, never to adjust a score. |
| 12 | Step 11 shared versus distinct evidence and arguments, with an overlap rate | App only | `prisma/schema.prisma` (`evidenceArgumentOverlapRate`) | Typed field in the app; the static site does not compare two pages' rows. Searched `shared` in `similarity.py` and `render_site.py`. |
| 13 | Step 15 audit trail: analyst type (human, ai, hybrid), reviewer, review date, revision | Partly implemented (checked) (corrected) | `prisma/schema.prisma:1647` (`analystType`, `reviewedBy`, `reviewDate`); `render_site.py:374-377` | App stores all of them. Static rows print who added them and when; git history holds revisions. |
| 14 | Step 17 machine-readable JSON | Implemented (checked) | `SCRATCH/site-now/p/equiv-barring-members-congress-members-congress-2.json` | Every page, equivalence pages included, has a JSON twin, in the site's own schema rather than the scorecard's. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Choose the equivalence rule** (rows 1, 3, 6, 8, 9, 10; owner decision). The app runs the scorecard's 0.40/0.40/0.20 formula over typed inputs; the static site lets only the argued equivalence page decide and computes the lexical score as a report. Publish the scorecard number beside the argued one on static equivalence pages and compare, or retire the app's formula.
- [ ] **Show a strength delta on equivalence pages** (row 4; work). Print both beliefs' typed strength bands and their difference on the static equivalence page; it is a label, read by no score.
- [ ] **Compare shared rows on equivalence pages** (rows 11, 12; work). On a static equivalence page list the reasons and findings the two claims share and those unique to each, with the overlap rate; nothing reads it.

## Belief Equivalency Scores

Source: PBWorks export, Drive file 1f_I3AXoWZY6p5WQbxNIrNbZZnST0XLZU (2026-03-12T03:23:01Z; identical copy 1DtWGUjI_kzjTay1HR1CozbjF3y8BWurR). Last edited: page stamp 2026-03-01 (Mike).

The export is the empty belief template titled "Identifying redundant arguments is required to address the problems
of scattered and redundant arguments, and problems that never get solved", topic "strong-to-weak > spectrums".

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Belief template sections | Partly implemented | same as ReasonRank (b1-core-scoring-1), rows 1-19 | As there. |
| 2 | Its belief: identifying redundant arguments is how scattered and redundant arguments get addressed | Implemented | same as Redundancy Scoring, rows 2-3; `integrity.py:170-174` | Repeats count once, near copies become votes, reworded copies are flagged on the page for a uniqueness page. |

The live page is the "Belief Equivalence Engine" explainer (a different text from the export); not audited.

To do: none beyond those under ReasonRank and Redundancy Scoring.

## similar ways of saying the same thing

Source: PBWorks export, Drive file 1QmKYDQwrhNWRHjl-gEDGS4PqDpC5Y27Q (2026-03-12T03:34:55Z). Last edited: page stamp 2026-02-22 (Mike).

The export is the belief template titled "The Redundancy Problem: Why Volume Is Not Votes", empty except one
Objective Criteria row ("Endless loops" if true, "Cumulative learning" if false), which is content, not a site promise.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Belief template sections | Partly implemented | same as ReasonRank (b1-core-scoring-1), rows 1-19 | As there. |
| 2 | "Why Volume Is Not Votes" | Implemented | same as Duplication Scores, row 2 | Repeats and votes move no score. |
| 3 | Similar ways of saying the same thing are grouped (the page's name) | Implemented | same as Duplication Scores, row 6 | Equivalence pages and Ways of Saying the Same Thing. |

To do: none beyond those under ReasonRank.

## scattered and redundant arguments

Source: PBWorks export, Drive file 1SQw_g_2IlrJ00c334VG5xZ6aYfCOdJOM (2026-03-20T18:55:20Z). Last edited: page stamp 2026-02-27 (Mike).

The export is the empty belief template titled "Scattered and Redundant Arguments: Why Every Forum Produces the Same
Mess", topic "One Page Per Topic > One Page Per Belief".

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Belief template sections | Partly implemented | same as ReasonRank (b1-core-scoring-1), rows 1-19 | As there. |
| 2 | One page per belief so arguments are not scattered (topic line) | Implemented | same as Duplication Scores, row 8 | One page per claim, duplicate check at entry. |

The live page is the prose explainer; not audited. To do: none beyond those under ReasonRank.

## Semantic Clustering

Source: PBWorks export, Drive file 1ug7WMKh2kL2nRtAyHv3KusLhpgTr5vO- (2026-03-12T02:51:17Z). Last edited: page stamp 2025-11-16 (Mike).

The export is the topic template for "Semantic Clustering" (breadcrumb "evidence > Semantic Clustering"), with its
definition typed in and Spectrum 1 cells naming related pages.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Topic template sections | Partly implemented | same as truth (b1-core-scoring-1), rows 2-17 | As there. |
| 2 | "Machine learning analyzes argument text using NLP techniques (TF-IDF, word embeddings) to identify semantically similar reasons" | Partly implemented (checked) (corrected) | `tools/static-site/similarity.py:21-31,213-247`; `src/core/scoring/duplication-scoring.ts:244-268,312,509-532`; `src/core/ai/similarity.py:3,20` | Static: IDF-weighted word overlap plus character 4-gram cosine, which is TF-IDF-like, with no model and no embeddings ("Not meaning"). App: plain Jaccard; its "Layer 2" semantic input reaches `blendSimilarityLayers` only through `scoreArgumentsForDuplication`, which nothing outside its own file and tests calls. Embeddings exist only in `src/core/ai/`, unwired. |
| 3 | "Arguments expressing the same core idea get grouped together, even when phrased differently" | Partly implemented (checked) (corrected) | `render_site.py:857,4819-4825`; `integrity.py:186-190`; `src/core/scoring/duplication-scoring.ts:599` | Pairs that read alike are flagged per page; they are never grouped into one entry, and the site says plainly that claims "in entirely different words are missed". The app has `clusterArguments` (one representative per cluster at 0.70), exercised only by its unit test: exists unwired. |
| 4 | "Evidence and linkage scores transfer to the refined version" | Partly implemented | `content/edges.csv` (`page`, `claim` are page keys); `render_site.py:3931-3940` | Rewording a page in place keeps its key, so its rows, findings and linkage pages stay with it. A refined version filed as a new page (a Similar Beliefs variant or an equivalent wording) inherits nothing: each variant has its own page and score by design. Searched `refine`, `supersed`, `merged_into` in `tools/static-site/` and `src/`. |

The live page ("Argument Clustering and Redundancy Reduction") opens with the same definition; the rest is not in the export.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Decide whether a meaning-level similarity may join the lexical one** (row 2; owner decision). CLAUDE.md already notes that an embedding score from `src/core/ai/` would need a page arguing it; if wanted, run it as a second flagger whose pairs go to the same queue and move nothing.
- [ ] **Group restatements into one entry** (row 3; work). Same as Redundancy Scoring, to-do 2.
- [ ] **Let a refined page carry its predecessor's rows** (row 4; work). Add a `supersedes` column to `pages.csv` that makes intake and the builder move the old page's rows to the new key and print the old wording under Ways of Saying the Same Thing, so nothing is deleted.

## topic_overlap_scores

Source: PBWorks export, Drive file 1beNIe5oow2uipmciwLaqR_WsygkTmk3P (2026-03-12T02:51:35Z). Last edited: page stamp 2026-01-04 (Mike).

The export is the empty topic template titled "Topic Overlap Scores: PageRank for Ideas" (breadcrumb "Page Design >
Algorithms"); every cell is a placeholder.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Topic template sections | Partly implemented | same as truth (b1-core-scoring-1), rows 2-17 | As there. |
| 2 | A Topic Overlap Score (the page's title) | App only | same as Duplication Scores, row 5 | App prints average uniqueness of a belief's arguments; the static site prints per-page wording overlap and the "Independent reasons" sums. |

The live page (the formula and PageRank comparison) is not in the export, so its formula is not audited.

To do: Duplication Scores, to-do 2.

## Grouping Similar Arguments and Detecting Fallacies Would End Repetitive Debates

Source: PBWorks export, Drive file 1Y_L3tdC81rSc9l32TWkjfSeI0Z-zdoEP (2026-03-12T03:25:24Z). Last edited: page stamp 2025-11-24 (Mike).

The export is the empty belief template titled "The Repetition Disaster: Same Debate, 1,000 Locations", topic
"[Category]".

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Belief template sections | Partly implemented | same as ReasonRank (b1-core-scoring-1), rows 1-19 | As there. |
| 2 | Similar arguments are grouped (file title) | Partly implemented | same as Redundancy Scoring, row 2 | Repeats and near copies collapse; reworded copies are flagged, not grouped. |
| 3 | Fallacies are detected (file title) | Implemented (checked) (corrected) | `tools/static-site/fallacy.py:1-17,48`; `render_site.py:1196-1216` | A published phrase list flags a possible fallacy as a question with two prefilled forms; the flag moves no score. Settled by the owner's October 2026 direction on fallacies; the code follows it. |

The live page ("Current Debate Systems Are Designed to Manipulate, Not Inform") is not in the export.

To do: Redundancy Scoring, to-do 2.

## Redundant Debunking

Source: PBWorks export, Drive file 1-Xr8qNRB78Nl_Ezf4HNpfQk-Y_gvem_h (2026-03-12T02:51:14Z). Last edited: page stamp 2025-07-13 (Mike).

The export is the topic template for "Redundant Debunking" (breadcrumb "Problems"), with five solution claims typed
into the Spectrum 1 cells.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Topic template sections | Partly implemented | same as truth (b1-core-scoring-1), rows 2-17 | As there. |
| 2 | "Group and rank similar ways of saying the same thing, and link all unique pro/con arguments and evidence" | Implemented (checked) (corrected) | `render_site.py:1270-1288`; same as Duplication Scores, row 6 | Wordings listed under one page ranked by length with their equivalence score; the page's own reasons and findings are linked beneath it. |
| 3 | "Present all pro/con arguments, supporting and opposing evidence, relevant media, as well as the interests, motivations, and values ... all on the same page" | Implemented | same as ReasonRank (b1-core-scoring-1), rows 1-16 | One belief page carries every section. |
| 4 | "Allow community members to propose, rate, and update arguments and evidence based on new research, corrections, or stronger counterpoints" | Implemented (checked) (corrected) | `render_site.py:2011` (`add_form`); `contribute.js:243`; `intake.py:15-19` | A form under every table opens a prefilled GitHub issue; a duplicate becomes a vote; a correction is filed as a sourced reason to disagree, never an edit. |
| 5 | "Display historical context and the origins of arguments, tracking when and how they were addressed or debunked, so users can see which points have been resolved and which remain genuinely contested" | Partly implemented (checked) (corrected) | `render_site.py:368-377` | Each row prints its source, who added it and when, and when it was checked. Nothing records when a reason was answered or by which rebuttal, and no page lists resolved against still-contested points. Searched `debunk`, `history`, `resolved` in `render_site.py` and `integrity.py`. |
| 6 | "Integrate linkage scores to automatically surface the strongest and most relevant responses to each argument" | Implemented | `score_reference.py:161-174`; same as ReasonRank, row 4 | Rows are ranked by contribution, which multiplies Linkage, so the strongest relevant response leads and weak ones fold. |

The live page is a short prose version of the same list.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Show when a point was answered** (row 5; work). On each claim page, under its reasons to disagree, print the date the top-ranked rebuttal was added (its `added` field already exists) and mark the claim "answered" when its truth is 0.45 or less; list those on a page beside the contested ones. No score reads it.
