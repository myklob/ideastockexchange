# Batch b4-page-design-templates-2: page design and templates (pages 09 to 15)

Paths: `render_site.py`, `score_reference.py`, `evidence.py` and the other `.py` files are under `tools/static-site/`. Built pages are under `SCRATCH/site/`. Complete beliefs checked: `p/barring-members-congress-president.html` (every section filled) and `p/tipping-american-restaurants-replaced.html`; topic checked: `t/taxes.html` (positional). Section counts below are the number of built belief pages whose `<h2>` carries that section. Skeptic's note: rows marked (checked) were verified against master at 08462b8 and `SCRATCH/site-check/`, built after PR #275 and its restore (2a6aeeb); `SCRATCH/site-now/` predates the restore. Line numbers were re-found there and will drift with later commits.

What the export holds for this batch: six of the seven pages were found. Five of them (Reasons; Reasons, Ya'll Got Any More of them; A page of one's own; Argument Trees; Explanation) are not the essays now on the live wiki: each is the same blank belief-analysis template that the Colorado Should export carries (audited in `out/b4-page-design-templates-1.md`, rows 1 to 19), cut off by the reader inside the Similar Beliefs table, with a few page-specific rows typed into the Argument Trees tables. Assumptions is the later 12-section topic template. The template rows are audited once, under Reasons; the later pages audit only what they add.

## Simplified Belief Analytis Text Template (No Tables)

Source: not in export, audited the live page. Searched Drive for `title = 'Simplified Belief Analytis Text Template (No Tables).html'`, `title contains 'Simplified'` and `title contains 'Text Template' / 'No Tables' / 'Analytis'` (text/html): no file. Crawled copy `pb/b4-page-design-templates/09-simplified-belief-analytis-text-template-no-tables.txt` (http://myclob.pbworks.com/w/page/164833032/). Last edited: "last edited by Mike 3 months ago" (after the export, which explains why it is missing).

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A text-only form of a belief analysis, "No Tables" | Partly implemented (checked) (corrected) | `render_site.py:1141-1154` (`share_text`); `outline_print.py`; `p/<key>.txt` (7123 files) | Two plain-text forms exist: "Share this argument" (claim, truth score, the two strongest reasons each side, link) and the Reason Outline printout (every row, no numbers). Neither carries this template's per-line scores, evidence, cost-benefit or conflict blocks. Searched `simplified`, `no tables`, `text template` in `tools/` and `src/`: no such form. |
| 2 | "Each line is its own belief with its own pro/con tree" | Implemented | `render_site.py:825-830`; `p/barring-members-congress-president.html` | Every reason links to its own page with its own two-sided table. |
| 3 | "Impact = Score x Linkage x Importance" per reason | Partly implemented (checked) | `score_reference.py:172` | Same idea, different shape: sign x (2 x Truth - 1) x Conf x Link x Imp x Uniq. The (2 x Truth - 1), confidence and uniqueness factors are not in the template. |
| 4 | "A true but irrelevant reason scores high on truth, near zero on linkage, and contributes nothing" | Implemented | `score_reference.py:172` | Linkage multiplies the row, so a linkage near 0 zeroes it. |
| 5 | "PRO TOTAL", "CON TOTAL", "NET = PRO + CON" | Implemented (checked) (corrected) | `render_site.py:853` | "Weight for x · weight against y · net z" under the reasons; cons are stored as positive weight and subtracted, the same net. |
| 6 | "[One line on what that number means]" under the net | Partly implemented (checked) (corrected) | `render_site.py:841` (Rule 1 comment), `:1336-1352` | The page deliberately announces no verdict above the arguments; the meaning is in "What the numbers are made of" lower down and on `method.html`, not one line beside the net. |
| 7 | Evidence tiers "Tier 1 peer-reviewed ... Tier 4 opinion or anecdote" | Replaced by another mechanism | `evidence.py:17-27`; `docs/BELIEF_PAGE_RULES.md:92` | Eighteen source types, each with an ESIW weight, set where a finding's truth starts (p0 = 0.5 + 0.5 x ESIW x (2 x ERP/100 - 1)). |
| 8 | Each finding shows "Tier", "Bears on: [argument]", "Linkage", "Impact" | Implemented (checked) (corrected) | `render_site.py:867`, `evidence_table` `:607` | Columns Finding, Bears on, Starts at, Truth, Confidence, Linkage, Importance, Uniqueness, Score, EVS (spelled out since PR #275); the source shows under the finding. |
| 9 | "What Would Change My Mind": "Would strengthen / Would weaken", "as specific as a bet: what result, from what kind of source, by when" | Implemented (checked) | `render_site.py` Falsifiability Test section; 87 pages (recounted) | "Falsifiability Test", Evidence that would strengthen against Evidence that would weaken, each row its own page with a truth score; the section text uses the same "stated like a bet" words. |
| 10 | "If no realistic evidence could move this belief, say so here" | Partly implemented | `render_site.py:872` | A page with no rows lists Falsifiability Test under "Not filled in yet"; it does not say the belief is unfalsifiable or lower anything for it. |
| 11 | Cost-benefit: "Expected Value = Magnitude x Likelihood" | Implemented | `render_site.py:897-917` | Each cost and benefit is a claim page; Likelihood is its truth score; EV = estimate x Likelihood, with a range when typed. |
| 12 | "Keep unlike units in separate lines" | Implemented (checked) (corrected) | `render_site.py:961-975` | "Measured in" under each row, "Net by unit" (renamed from "Net by category"), and a by-interest net that refuses to add "more than one unit, which do not add". |
| 13 | "If you convert across units, say the conversion out loud"; "compared to what" | Not implemented (checked) (corrected) | searched `conversion`, `compared to what`, `baseline`, `counterfactual` in `render_site.py`, `views.py` and `src/`: none; `docs/BELIEF_PAGE_RULES.md:561` | No conversion field and no baseline for a row; rows simply never convert. The rules doc checklist asks that cross-category conversions be "stated out loud", and CLAUDE.md ("The views") says a conversion rate is a claim somebody has to argue, so a stated conversion would need its own page. |
| 14 | "Shared values, different rankings": each side's rank and "Why they differ" | Implemented | `render_site.py:962`; 91 pages | Value, Supporters rank, Opponents rank, Gap, Why the rankings differ. |
| 15 | "Shared interests ... Validity [__]" | Implemented | `render_site.py:986`; 24 pages | Shared-interest rows with a direction both could take and the row's truth. |
| 16 | "Primary conflict pair" with "standalone validity" and "claim strength here" as different numbers | Replaced by another mechanism | `render_site.py:983`; 116 pages | Computed pair: the interest with the highest Validity x Drives on each side. Drives (is this really why the side holds it) stands where the template has claim strength (how much it supports the position). The two-numbers point is kept. |
| 17 | "Best compromise ... interests satisfied [__] ... Why it is hard" | Partly implemented (checked) (corrected) | `render_site.py:1025`; 23 pages | Rows carry "Rests on" and "Why difficult" (23 pages, recounted); no count of interests satisfied (searched `satisf` in `render_site.py`: none). |
| 18 | "SOURCES [Producer, Year] [URL]" | Replaced by another mechanism | `render_site.py:845`; `p/<key>.txt` "Address:" lines | No sources list on the page: each row shows its own source under it, and works have their own pages and `media.html`. |
| 19 | "Build the engine with us: github..." and "No score here is placed by opinion" | Implemented (checked) (corrected) | `p/barring-members-congress-president.html` footer; `contribute_footer` `render_site.py:1165-1174` | Readout: "Every value here is computed from the tables above at build time", then what an author typed. Since PR #275 a Contribute section links the code on GitHub "for anyone who wants to check how a number is worked out, help build the site". |
| 20 | "if you break one, the number above it moves" | Implemented | `score_reference.py:172` | Recursive: a reason's own truth score is the row's Truth. |
| 21 | "OPTIONAL BLOCKS (add only when filled, otherwise delete)" | Implemented (checked) (corrected) | `render_site.py:1105` | Empty parts are named under "Not filled in yet", each with a first-row form, never shown as empty tables. |
| 22 | Testable Predictions "by [when], verified by [method]. Score" | Implemented (checked) | `render_site.py` Testable Predictions section; 99 pages (recounted) | "By when, and how it is checked" under each row; truth, Contrib. and At stake. |
| 23 | Load-bearing assumptions: "This belief = [Part 1] AND [Part 2] AND ([Part 3] OR [Part 4])"; each part's type, stated/implied, "Survives if false?", "Assumes", Score | Implemented (checked) (corrected) | `render_site.py:932`; `score_reference.py:20`; 91 pages | "Logical Anatomy": Logical form line (4 pages fill it, recounted), Component claim, Type, Stated?, Load bearing (typed), Truth, What it silently assumes; the weakest load-bearing component caps the truth score. |
| 24 | Objective Criteria: "measured by [method], strengthens if, weakens if, latest reading, Score"; "A criterion both sides expect to read the same way tests nothing" | Implemented (checked) (corrected) | `render_site.py:881-882`; `integrity.py:48,57-68`; 91 pages | Same fields; the section text states the same rule. It is stated, not checked: nothing flags a criterion whose two readings agree. Since PR #275 a related structural note does fire when a page's criteria include none that fails ("No criterion that fails"). |
| 25 | Advertised vs actual motivation, each side, with "Evidence" | Implemented (checked) (corrected) | `render_site.py:1030`; 1 page | Since PR #275 each Actual cell carries "Evidence for divergence" ("none cited yet" when empty). The structure is there; only one page fills it, which is content work. |
| 26 | "BIASES IN PLAY ... Score" | Implemented | `render_site.py:1009`; 4 pages | Affecting supporters against affecting opponents, each row with its truth. |
| 27 | Similar beliefs, more extreme and more moderate, with "equivalency" | Implemented (checked) (corrected) | `render_site.py:1088-1090` | Each row's "Same claim?" is the truth of an equivalence page; 0.9 or more is a merge candidate (`EQUIV_MERGE`, `:43`). |
| 28 | "Same-strength paraphrases ... All merge candidates" | Implemented (checked) (corrected) | `render_site.py:857`; `similarity.py`; 33 pages | "Wording overlap, unargued" lists same-page pairs the duplicate detector finds; a uniqueness page can then count them once. |
| 29 | Legal Framework, "Supporting" and "Complicating", with Score | Implemented | `render_site.py:1035`; 4 pages | Laws that assume the belief and laws that complicate it. |
| 30 | People on the Record; "Who holds a belief never changes its score. These names carry history, not weight." | Implemented (checked) (corrected) | `render_site.py:1101`; 84 pages | Same sentence on the page; no scorer reads the people rows. |

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Offer the scored plain-text form** (row 1; work). Add a third printout beside `share_text`, in this template's order: claim, each reason with Truth x Link x Imp (and the site's other factors) = contribution, the totals and net, then the filled blocks only. It can reuse `c.stats(pid)` and be written to `p/<key>.post.txt`. Touches `render_site.py:1141-1154`.
- [ ] **Show the row formula as the site computes it wherever the template's is quoted** (row 3; work). The template says Score x Linkage x Importance; the site multiplies in (2 x Truth - 1), Conf and Uniq. Updating the PBWorks template (or adding the full formula to the share text) closes the gap without changing a number.
- [ ] **Say what the net means in one line** (row 6; owner decision). The page refuses a verdict above the arguments on purpose (`render_site.py:841`); a one-line gloss beside the net would be a reading of the number, so it is the owner's call.
- [ ] **Mark a belief nothing could move** (row 10; work). Add an optional `unfalsifiable` note under Falsifiability Test so an author can say so, printed as typed. `render_site.py:869-872`, `ise_tables.py`.
- [ ] **Add a baseline and a stated conversion to cost-benefit rows** (row 13; work). Optional `compared_to` and `conversion` columns, printed under the row like "Measured in". `render_site.py:897-917`, `ise_tables.py`.
- [ ] **Count interests a compromise satisfies** (row 17; work). The compromise row could name the interest pages it meets and print their count. `render_site.py:989`.
- [ ] **Flag criteria both sides read alike** (row 24; work). Motive rows now carry evidence (row 25 closed by PR #275); what remains is a structural check when a criterion's strengthen and weaken readings are the same, beside `criteria_none_fail` in `integrity.py:64`.

## Reasons

Source: PBWorks export, Drive file 1ZYzFE9YiyZAgWC7bhPWsH8ExNcrH8grn (2026-03-12T03:34:50Z). Last edited: PBWorks save stamp 2006-09-29 (time=1159564601), by myclob (the stamp predates the template it carries, so it is the page's original header, not the date of this text).

The export is the blank belief template headed "Belief: Beliefs about Reason", with nine reasons to agree typed in and nothing else filled; it is cut off inside Similar Beliefs. Rows T1 to T19 are the template, one per section or column it names, and apply unchanged to the four later pages built on it. Rows R1 to R9 are the page's own reasons, each read as a promise about what the system does.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| T1 | Header "Topic: [Category]" | Implemented | `render_site.py:718-726` | Meta line "Topic:" linked to the topic page. |
| T2 | "Topic IDs: Dewey: [Number]" | App only | `src/app/beliefs/[slug]/page.tsx:154` | Next.js prints Dewey when set; the static site has no Dewey field (searched `dewey` in `tools/static-site/*.py` and `content/*.csv`: none). |
| T3 | "Belief Positivity Towards Topic: [Scale -100% to +100%]" | Implemented (checked) (corrected) | `render_site.py:726-729`; 75 pages | "Position on the topic axis (typed, not scored)", only where the topic has sides. |
| T4 | Argument Trees: "Each reason is a belief with its own page. Scoring is recursive based on truth, linkage, and importance" | Implemented | `render_site.py:825-830`; `score_reference.py:172` | Recursive, with confidence and uniqueness as two more factors. |
| T5 | Two tables, "Top Scoring Reasons to Agree" and "to Disagree" | Implemented | `render_site.py:686` (`two_sided`), `:568` (`side_order`) | Agree left, disagree right, each strongest first, top rows shown and the rest folded. |
| T6 | Columns "Argument Score", "Linkage Score", "Impact" | Replaced by another mechanism (checked) (corrected) | `tools/check_templates.py:27`; `render_site.py:470` | "Argument Score" is retired; columns are Truth, Confidence, Linkage, Importance, Uniqueness, Score (spelled out since PR #275). |
| T7 | "Total Pro:" and "Total Con:" | Implemented (checked) (corrected) | `render_site.py:853` | "Weight for · weight against · net". |
| T8 | Evidence "evaluated for its truth, quality and relevance" | Implemented | `render_site.py:845-855`; `evidence.py` | Truth from the finding's page, quality from the evidence prior, relevance from linkage. |
| T9 | Evidence columns "Evidence Score", "Linkage Score", "Type", "Contributing Amount"; Type "T1" | Replaced by another mechanism | `render_site.py:602-608`; `evidence.py:17-27` | Score is the contributing amount; "Evidence Score" is retired; eighteen source types replace T1 to T4. |
| T10 | Objective Criteria as "If True, Value Supporters / If False, Value Opponents", each "Advertised / Actual" | Replaced by another mechanism | `render_site.py:882-894`, `:990-992` | A yardstick table (method, the reading each side predicts, Validity, Reliability, Linkage, Importance, latest reading); advertised against actual moved under Interests. |
| T11 | Core Values Conflict: supporters' and opponents' interests, shared, conflicting | Implemented | `render_site.py:958-1014` | "Interests, Not Positions": interests each side (Validity x Drives), shared interests, shared values ranked, computed primary conflict pair. |
| T12 | "Required to Accept / Required to Reject" | Implemented | `render_site.py:953` | Under Logical Anatomy (91 pages). |
| T13 | "Potential Benefits" and "Potential Costs" (who gains, who loses, externalities) | Implemented | `render_site.py:897-939` | Each a claim page with estimate, range, likelihood and EV; "Who gains" and "Who pays". Externalities are not a separate label. |
| T14 | "Best Compromise or Solution", "Obstacles for Supporters / Opponents" | Implemented (checked) (corrected) | `render_site.py:1025`, `:1045` | Best compromise (23 pages) and "Obstacles to resolution" for each side (4 pages). |
| T15 | "Biases for Supporters / Opponents" | Implemented | `render_site.py:1009` | Cognitive biases, two-sided (4 pages). |
| T16 | Media, Supporting and Opposing, by Books, Articles, Podcasts, Movies, Songs | Partly implemented (checked) (corrected) | `render_site.py:1056-1070`; `content/pages.csv` `type` | Two-sided and scored with a Type column; not grouped by type, and no Song is filed (Article 128, Book 82, Film 6, Podcast 3). |
| T17 | General to Specific: upstream and downstream, each supporting and opposing | Implemented | `render_site.py:1040-1047` | Upstream and Downstream sub-tables, two-sided. |
| T18 | Similar Beliefs, more extreme and more moderate | Implemented | `render_site.py:1049-1051` | Each with "Same claim?" read from an equivalence page. |
| T19 | Every section is part of one page per belief | Implemented | `p/barring-members-congress-president.html` | All of T1 to T18 sit on the one belief page; empty ones are named under "Not filled in yet" (`:1070`). |
| R1 | "a computer algorithm that gives points to the main idea, depending on things like the number of reasons to agree & disagree" | Implemented (checked) (corrected) | `tally.py`; `render_site.py:1352`; `p/barring-members-congress-president.html` (517 built pages carry the line) | "Counting every reason until it is argued down: 62% for", printed beside the argued truth score, as the owner's October 2026 volume direction asks. The argued score itself gives an unargued reason zero weight. |
| R2 | "Every issue should have it's own website with a comprehensive list of reasons to agree or disagree" | Implemented | `render_site.py:825-830`; `SCRATCH/site/p/` | One page per claim, with every reason filed for it on that page. |
| R3 | "put the best reasons at the top of each column" | Implemented | `render_site.py:568-572` | Each side sorted strongest first by its own signed score (Rule 8). |
| R4 | "perform a Google duel between all the items that agree and disagree" | Not implemented (checked) | searched `google duel`, `google fight`, `googlefight`, `hit count` in `tools/static-site/` and `src/`: none | No search-engine popularity count. Popularity is tracked only through votes, which never move a score. |
| R5 | "let people rate the reasons ... the overall score of the reasons that agree contribute to the idea, and ... disagree take away" | Refused by design (checked) (corrected) | `render_site.py:1812` (`VOTE_NOTE`); `intake.py:18`; CLAUDE.md "Votes" | Agree rows add and disagree rows subtract (`:853`), but by argued scores; people's votes are counted and shown and never move a score (settled in the owner's October 2026 direction). |
| R6 | "assign a score to each reason based on the number of reasons that agree with it" | Implemented | `score_reference.py:172`; `tally.py` | A reason's Truth is its own page's score, built from that page's reasons; the tally counts them as well. |
| R7 | "talk to our ancestors, and include all the smart things that they said ... What does Abraham Lincoln have to say" | Partly implemented (checked) (corrected) | `render_site.py:1101`; 84 pages | People on the Record, "Who, and what they said", each side; a quotation is a row, not a searchable per-person record of what someone said across beliefs. |
| R8 | "Each side should bring their best arguments, and list them on a page", without either side able to "hi-jack the discusion" | Implemented | `render_site.py:686` | Both sides on one page, each ranked by score, not by who posted first or longest. |
| R9 | "Everyone needs to feel that they got all of their reasons out on the table" | Implemented (checked) (corrected) | `render_site.py:2011` (`add_form`); `intake.py:15-19` | A form under every table, so any reason can be added; duplicates become votes for the existing claim. |

Drift: the live page (`pb/b4-page-design-templates/10-reasons.txt`, "Why Every Belief Must Face Its Critics") is an essay, not this template. A 106 KB Drive copy `Reasons.html` dated 2025-12-26 (1p6mTrQMQHHWi9vez-k85C2oO07FdXBLI) probably holds that essay and was not audited, per the brief's March rule.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Decide whether the static site carries a Dewey number** (row T2; work). As Colorado Should row 2 in `out/b4-page-design-templates-1.md`.
- [ ] **Group media by type** (row T16; work). As Colorado Should row 17.
- [ ] **Decide on a popularity readout from outside the site** (row R4; owner decision). A Google hit count would be a third popularity measure next to votes; it may only ever be shown beside the truth score, never read by it. Owner's call whether it is worth tracking at all.
- [ ] **Give people a page of what they said** (row R7; work). `u/<login>.html` exists for contributors; a page per person quoted under People on the Record (all their rows, both sides) would answer "what does Lincoln say". Touches `render_site.py:1101` and the user-page builder.
- Rows T6, T9 and T10 are replaced on purpose (`docs/BELIEF_PAGE_RULES.md`, `tools/check_templates.py`); no work.

## Reasons, Ya'll Got Any More of them

Source: PBWorks export, Drive file 1luXv1kfbIvJbfR0UTeSwp-PVwa91yDh8 (2026-03-12T03:28:18Z). Last edited: PBWorks save stamp 2025-05-11 (time=1746987076), by Mike.

The export is the same belief template as Reasons (rows T1 to T19 there apply unchanged), headed "Belief: Reason / Y'all Got Any More of Them Reasons?", with four reasons to agree typed in. Only those four are audited here.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Group similar claims. Stop faking 'new' takes by rewording old ones." | Implemented (checked) (corrected) | `similarity.py`; `render_site.py:857`, `:4719-4741` (`grouping.html`); `contribute.js:243` | The duplicate detector flags pairs on a page ("Wording overlap, unargued") and corpus-wide (`grouping.html`); a uniqueness page counts a reworded reason once; a proposed duplicate becomes a vote for the existing claim. |
| 2 | "Score arguments like a ref: by strength, logic, evidence, relevance" | Partly implemented | `score_reference.py:172`; `evidence.py:144`; `fallacy.py:4` | Strength (Truth, Importance), evidence (prior) and relevance (Linkage) are factors. Logic enters only as an argued page: a fallacy flag is a question and "a flag alone moves no score" (owner direction, settled). |
| 3 | "Rank them by verified proof and pro/con sub-arguments, not likes or vibes" | Implemented | `render_site.py:568-572`, `:3855` | Rows ranked by computed score from sub-arguments and evidence; votes are shown beside and never move a score. |
| 4 | "Link conclusion scores to the weight of their evidence and assumptions" | Implemented (checked) | `evidence.py:144` (`prior`); `score_reference.py:20` | Evidence sets where a page starts and how much it counts; the page truth is capped at the weakest load-bearing component with its own page. |

Drift: the live page (`pb/b4-page-design-templates/11-reasons-ya-ll-got-any-more-of-them.txt`, "Saving Civilization Before We Meme It to Death") is an essay; the export is only its template shell.

To do (only for rows that are not Implemented or Refused by design):
- Row 2 is Partly by the owner's settled rule on fallacies (a flag is argued, never a score by itself); no work unless a logic factor is wanted, which would be a rule change (owner decision).

## Assumptions

Source: PBWorks export, Drive file 1dtWpx5utqNFtSFnbJ1PuGD6tcTjMoXKT (2026-03-12T02:50:49Z). Last edited: PBWorks save stamp 2026-02-07 (time=1770504546), by Mike.

The export is the later topic template filled in for "Topic: Assumptions" (Definition: "The Problem: The 'Wall of Text' Trap"), returned whole: Topic Metrics, Spectrums 1 to 3, Foundational Assumptions, Spectrum 4 (Abstraction Ladder), Core Values Conflict, Common Ground, Evidence Ledger, Objective Criteria, Media, Related Topics, Contribute. One row per section or rule it states. Topic page checked: `t/taxes.html`, whose `<h2>` sections run Continuum 1, 2, 3, Assumption Stack, Core Values Conflict, Engagement, Common Ground, Evidence Ledger, Objective Criteria, Media, Related Topics, Contribute. There is no topic or belief page for "Assumptions" itself: the site's word for the idea is the belief page's Logical Anatomy section.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Breadcrumb "Home > Topics > [Topic]" | Implemented | `render_site.py:2190-2192` | Includes the parent topic. |
| 2 | "Definition:" and "Scope:" | Partly implemented | `render_site.py:2194-2195`; `content/topics.csv` | Every topic has a definition; only 4 have a scope. |
| 3 | Topic Metrics: "Importance: 0-100, Evidence Depth, Controversy Rating: 0-100" | Partly implemented (checked) (corrected) | `render_site.py:2361-2375` | Evidence Depth is a count of findings (and how many name a source type); Controversy is the percent of beliefs with scored weight on both sides. Importance is left off "rather than printed as a blank" (`:2361`). |
| 4 | Spectrum 1: bands -100%, -50%, 0%, +50%, +100%, columns Position, Core Belief, Top Underlying Argument, Belief Score | Implemented | `render_site.py:2305-2343`; `t/taxes.html` | Same bands and columns; Belief Score is the belief's truth score, never typed. |
| 5 | "This spectrum captures direction only" | Implemented | `render_site.py:724-728` | Position is typed per belief, labelled "typed, not scored", and nothing reads it. |
| 6 | Spectrum 2, Claim Magnitude "Weak (20%) / Moderate (50%) / Strong (80%) / Extreme (100%)" | Replaced by another mechanism (checked) (corrected) | `render_site.py:2231-2234`, `:2427`; `tools/check_templates.py:12-14`, `:28` | Same four percentages renamed Modest, Moderate, Strong, Total ("Continuum 2: Claim Strength"); the checker fails any template that brings Weak or Extreme back. |
| 7 | "The Belief Score, calculated dynamically from linked pro and con sub-arguments, separately indicates how well-supported any given claim actually is" | Implemented | `render_site.py:2183-2185` | A cell that is a page carries that page's computed truth; typed words carry none. |
| 8 | "The ISE requires engaging with the best version of the opposing argument, not the loudest one" | Implemented | `render_site.py:568-572` | Each side is ranked by argued score, so the strongest objection leads its column, not the most voted. |
| 9 | Spectrum 3, Civic Engagement, as one of "three spectrums" whose coordinates "match beliefs accurately" | Refused by design (checked) (corrected) | `render_site.py:2527-2530`; `tools/check_templates.py:13-14,29` | Engagement is a section, "a map of who will act, not a matching axis": it describes the believer, not the belief, so it never feeds the address. The address's third part is General to Specific. |
| 10 | Engagement levels 1 to 4 (Preference, Active Advocacy, Principled Non-Compliance, Civil Disobedience), pro and anti, with examples | Implemented | `render_site.py:2158` (`ENGAGEMENT`), `:2449-2456` | Same levels and five columns where a topic has engagement rows; otherwise "nothing yet". |
| 11 | Foundational Assumptions: what you must believe at five positions, ordered general to specific | Partly implemented (checked) (corrected) | `render_site.py:2235-2241` (`STACK_BANDS`), `:2478-2500` | Three bands (Strongly Oppose, Nuanced/Mixed, Strongly Support), each with worldview, political, causal and topic-specific rows; the Skeptical and Supportive bands are missing. |
| 12 | "Key Insight: [State the core assumption that divides the two sides]" | Not implemented (checked) | searched `key insight`, `core assumption`, `divides`, `crux` in `render_site.py` and `src/`: none on the topic page | No typed or computed crux line on a topic page. Per belief, "What Would Change the Answer" (`:654`) names the single input that would flip it. |
| 13 | Spectrum 4: Abstraction Ladder, pro and anti assumption chains from worldview down to policy | Implemented | `render_site.py:2359-2393` | "Continuum 3: General to Specific, with Branching Subcategories". |
| 14 | Core Values Conflict: "Advertised" and "Critics say the actual motivation is" on each side | Implemented | `render_site.py:2424-2442` | Two columns, typed on the topic or drawn from the beliefs beneath. |
| 15 | Common Ground and Compromise: what both sides might agree on, possible compromises | Implemented | `render_site.py:2459-2476` | Shared, values-conflict and compromise rows; the caption says compromises are typed and untested. |
| 16 | Evidence Ledger, pro and con, "Quality scores based on methodology, sample size, and reproducibility", shown as a percent with a kind | Replaced by another mechanism | `render_site.py:2478-2494`; `evidence.py:17-27` | Highest-impact findings under the topic, each side by score; quality is the evidence prior (source type, replications, share agreeing), not a typed percent. Sample size is not an input. |
| 17 | Best Objective Criteria, "sorted by their community-assigned Objective Criteria Score", with Validity, Reliability, Linkage, Importance | Partly implemented (checked) (corrected) | `render_site.py:2576-2592` | Same columns; the Criteria Score is the criterion page's truth and the four labels are typed. The rows are not sorted by score (`section_rows` keeps typed order); the one topic with two scored criteria happens to read in order. |
| 18 | "Submit a proposal with reasons to support its validity, reliability, linkage, and importance" | Replaced by another mechanism | `render_site.py:1936` (`add_form`) | A GitHub issue form under the table; the four labels stay typed, not argued. |
| 19 | Best Media and Resources: Title, Medium, Bias/Tone, Positivity, Magnitude, Escalation [1-6], Key Insight; "sorted by positivity score and informational value" | Partly implemented (checked) (corrected) | `render_site.py:2287-2300` | Columns Title, Medium, Bias/Tone, Positivity, Claim Strength, Quality, Key Insight: no Escalation column, Quality added; sorted by how much each work moved its pages, not by positivity. |
| 20 | Related Topics: Parents, Children, Siblings, Opposing / Critical Views | Implemented | `render_site.py:2226-2250` | All four columns. |
| 21 | Contribute: "Contact me to add beliefs, strengthen arguments, link new evidence, or propose objective criteria" | Replaced by another mechanism (checked) (corrected) | `render_site.py:2602`; `add_form` `:2011`; `t/taxes.html` | Forms under every topic table and a propose-a-belief form, each opening a prefilled GitHub issue. Unlike belief pages since PR #275, the topic Contribute section names no person to contact. |

Drift: the live page (`pb/b4-page-design-templates/12-assumptions.txt`) is an essay on hidden foundations, the "pivot maneuver" and load-bearing assumptions; the export keeps only its first heading as the topic's Definition. Those essay promises are served by the belief pages' Logical Anatomy (`render_site.py:941-955`: components, Stated?, load bearing, the weakest-component cap), which the live copy would map to.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Add a topic Key Insight** (row 12; work). A typed `crux` on the topic (printed as typed above the Assumption Stack), or the most-cited "What Would Change the Answer" input among its beliefs, computed. `ise_tables.py`, `render_site.py:2478`.
- [ ] **Five bands in the Assumption Stack** (row 11; work). Add Skeptical (-50% to -20%) and Supportive (+20% to +50%) to `STACK_BANDS` and let `stack` rows name them. `render_site.py:2235-2241`.
- [ ] **Sort topic criteria by Criteria Score** (row 17; work). Rule 8 asks every table to be score-ranked; sort `crit` by the criterion page's truth, unscored last. `render_site.py:2583`.
- [ ] **Topic Importance** (row 3; owner decision). Needs a computation that does not exist yet (ReasonRank share of the corpus is a candidate); choosing one decides what the number means.
- [ ] **Escalation column in topic media; positivity sort** (row 19; work). Media rows have no escalation field; add an optional one, or drop it from the PBWorks template. Sorting by positivity is a display choice.
- [ ] **Type scopes** (row 2; work). Content work in `content/topics.csv`.
- Rows 6, 9, 16, 18 and 21 are deliberate (`tools/check_templates.py:12-14`; GitHub as the contribution route); no work.

## A page of one's own

Source: PBWorks export, Drive file 1CqMKgRKRevdvxKocSOlkxytfF8RWIFZ7 (2026-03-12T03:21:12Z). Last edited: PBWorks save stamp 2025-11-23 (time=1763940305), by Mike. (A second March copy, `page of one's one.html` 1llpFow7sEiVXbK4lpDM_DdjlFcCHD47L, was not read.)

The export is the belief template (rows T1 to T19 under Reasons apply unchanged) headed "Belief: A Page of One's Own", topic "Y` > Z`", with every table blank. It adds two checkable things.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | The page's title as a claim: a belief gets "A Page of One's Own" | Implemented | `render_site.py:715-717`; `SCRATCH/site/p/` (one file per claim) | Every claim, reason, finding and factor page has its own address; `similarity.py` and equivalence pages keep a reworded claim from getting a second one. |
| 2 | The header names the topic as a path, "Topic: Y` > Z`" (parent > child) | Implemented (checked) (corrected) | `render_site.py:718-726`; `p/barring-members-congress-president.html` | The belief page's own breadcrumb prints the whole path, linked (Home > Topics > Government > Government ethics > Public office and private gain > the belief); the meta line then names the immediate topic. |

Drift: the live page (`pb/b4-page-design-templates/13-a-page-of-one-s-own.txt`) is the Virginia Woolf essay arguing each belief needs a protected page; its claim is row 1.

To do (only for rows that are not Implemented or Refused by design):
To do: none. (The earlier to-do to print the topic path is dropped: the belief page's breadcrumb already prints it.)

## Argument Trees

Source: PBWorks export, Drive file 1fn9jtw2ubpJ8C-QPoNeAh0oyWtsVhp35 (2026-03-12T03:22:04Z). Last edited: PBWorks save stamp 2026-03-01 (time=1772324203), by Mike.

The export is the belief template (rows T1 to T19 under Reasons apply unchanged) headed "Belief: The Problem: Scattered Arguments Make Truth Invisible", topic "Stakeholder Analysis > Assumptions", with three reasons each side typed as bullet topics. Its Argument Trees heading and sentence ("Each reason is a belief with its own page. Scoring is recursive...") are row T4 under Reasons, Implemented.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Reasons written as topics: "Safety from threats", "Constitutional rights", "Effective law enforcement" against "Who controls data", "Scope of monitoring", "Transparency vs. secrecy" | Refused by design (checked) (corrected) | `docs/BELIEF_PAGE_RULES.md:53-57`; `render_site.py:5097` (outline rule 3) | Rule 3: every cell is a complete atomic proposition, because a topic fragment cannot headline a page or carry a truth score. The rule is stated to writers; no check rejects a fragment (searched `fragment`, `atomic` in `integrity.py`, `intake.py`, `publish.py`: none). |
| 2 | Topic as a path, "Stakeholder Analysis > Assumptions" | Implemented (checked) (corrected) | belief-page breadcrumb | As A page of one's own row 2: the breadcrumb prints the path. |
| 3 | The argument tree laid out as two tables on one page, each reason linked down to its own tree | Implemented | `render_site.py:686`, `:825-830` | Each reason links to its page, whose own two tables continue the tree; `p/<key>.txt` prints the same tree as an indented outline. |

Drift: the live page (`pb/b4-page-design-templates/14-argument-trees.txt`, "Why Every Idea Deserves a Two-Column Debate Page") is an essay; the export keeps its first problem heading as the belief's title.

To do (only for rows that are not Implemented or Refused by design):
- Row 1 is refused by Rule 3. If the owner wants it enforced, a structural check could flag reason rows under four words with no verb, as `integrity.py` flags other faults; that is optional work, not a gap.

## Explanation

Source: PBWorks export, Drive file 1BNrLvy5BNfGF_kg2fk_470GGgpF_bvFU (2026-03-12T03:33:47Z). Last edited: PBWorks save stamp 2006-10-01 (time=1159672045), by myclob (original header; the text is the later template).

The export is the belief template (rows T1 to T19 under Reasons apply unchanged), headed "Belief: Explaining this website one letter at a time", topic "Mitt Romney > reasons to agree and disagree", every table blank. It adds one checkable thing.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | A person can be a topic, with beliefs about them beneath it ("Mitt Romney > reasons to agree and disagree") | Implemented | `content/topics.csv` (`Caitlin Clark`, `Bob Chew`, each with an `axis`); `render_site.py:2169` | A person is a topic people take a side on, so it has an axis and the positional layout (CLAUDE.md). No Mitt Romney topic is filed. The path form of the header is A page of one's own row 2. |

Drift: the live page (`pb/b4-page-design-templates/15-explanation.txt`, "The Engine of Reason: How the Idea Stock Exchange Works") is a long explainer. A 65 KB Drive copy `Explanation.html` dated 2025-12-26 (1_fx-NfuK7vYuxo79z44z40RiDeChYBN8) probably holds it and was not audited, per the brief's March rule; it is the copy to audit if the owner meant the explainer.

To do: none (the topic path item was dropped; see A page of one's own row 2).

