# Batch b4-page-design-templates-1: page design and templates

Built site checked: `SCRATCH/site/` (fresh build). Rechecked by the skeptic against master at 08462b8 and `SCRATCH/site-check/`, built after PR #275 and its restore (2a6aeeb), because `SCRATCH/site-now/` predates the restore; bare `:NNN` citations are `tools/static-site/render_site.py` and were re-found in the current file. Two complete beliefs read section by section: `p/barring-members-congress-president.html` carries every section the template names (no "Not filled in yet" block), from Argument Trees through Similar Beliefs, plus the later ones (Falsifiability Test, Testable Predictions, Definitions, People on the Record). `p/tipping-american-restaurants-replaced.html` carries all but two, and names those two (Legal Framework, General to Specific) under "Not filled in yet".

## Colorado Should

Source: PBWorks export, Drive file 1Sf2DI8dunM4T6GYYJBPknKPoKW8X2DBi (2026-03-12T03:23:27Z). Last edited: PBWorks save stamp 2026-02-10 (time=1770764179), by Mike.

The export of this page is not about Colorado: it is a blank belief template headed "Belief: THE IDEA STOCK EXCHANGE". The reader returned it cut off inside the Similar Beliefs table, so nothing after that is audited.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Header names the belief's "Topic" | Implemented | `:718-719`; `p/barring-members-congress-president.html` meta line | The meta line prints "Topic:" linked to the topic page when the belief is filed under one. |
| 2 | "Topic IDs: Dewey: [Number]" | App only (checked) | `src/app/beliefs/[slug]/page.tsx:154` | Next.js prints `Dewey` when `deweyNumber` is set. The static site has no Dewey field (searched `dewey` in `tools/static-site/*.py` and `content/*.csv`: no hits). |
| 3 | "Belief Positivity Towards Topic: [Scale -100% to +100%]" | Implemented (checked) (corrected) | `:726-729`; 75 pages | Printed as "Position on the topic axis (typed, not scored): +65 on a -100 to +100 scale", only where the topic has sides. Nothing reads it. |
| 4 | Argument Trees: "Each reason is a belief with its own page. Scoring is recursive based on truth, linkage, and importance" | Implemented | `:825-830` | Every reason links to its own page; row score = sign x (2 x Truth - 1) x Conf x Link x Imp x Uniq, where Truth is the reason page's own computed score. Uniqueness and confidence are factors the export does not name. |
| 5 | Two tables, "Top Scoring Reasons to Agree" and "...to Disagree" | Implemented | `:828-830` (`two_sided`), `:686` | Agree on the left, disagree on the right, each ranked by score, top rows shown and the rest folded (`collapse_tables`, `:395`). |
| 6 | Columns "Argument Score", "Linkage Score", "Impact" | Replaced by another mechanism (checked) (corrected) | `tools/check_templates.py:10,27`; `:470` (spelled-out headers) | "Argument Score" is retired vocabulary. Since PR #275 the headers are spelled out: Truth, Confidence, Linkage, Importance, Uniqueness and Score, so every factor of the row can be multiplied out. |
| 7 | "Total Pro:" and "Total Con:" footer rows | Implemented (checked) (corrected) | `:853`; 6039 pages | One line under the pair: "Weight for x · weight against y · net z". |
| 8 | Evidence: "all evidence is evaluated for its truth, quality and relevance" | Implemented | `:845-855`, `evidence_table` `:602` | Each finding has its own page (truth), a starting point set by source type, replications and agreement (quality, `evidence.py`), and a linkage factor (relevance). |
| 9 | Evidence columns "Evidence Score", "Linkage Score", "Type", "Contributing Amount" | Replaced by another mechanism (checked) (corrected) | `:607`; `tools/check_templates.py:27` | Columns are #, Finding, Bears on, Starts at, Truth, Confidence, Linkage, Importance, Uniqueness, Score, EVS. Score is the contributing amount; "Evidence Score" is retired; the type shows as the Starts at tooltip. |
| 10 | Evidence "Type" filled as "T1" | Replaced by another mechanism (checked) | `docs/BELIEF_PAGE_RULES.md:92`; `evidence.py` | The four tiers T1 to T4 are retired for eighteen source types that set where a finding's truth starts. |
| 11 | Objective Criteria as "If True, Value Supporters / If False, Value Opponents", each "Advertised / Actual" | Replaced by another mechanism | `:882-896`; `:984` | Objective Criteria is a table of yardsticks with the reading each side predicts, Validity, Reliability, Linkage, Importance and latest reading. Advertised versus actual moved under Interests as "Advertised versus actual motivations" (1 page). |
| 12 | Core Values Conflict: "Supporters & Their Interests", "Opponents & Their Interests", "Shared Interests", "Conflicting Interests" | Implemented (checked) (corrected) | `:988-1019` | "Interests, Not Positions" carries interests of supporters and of opponents (scored Validity x Drives), Shared interests (24 pages), Shared values with each side's ranking (91 pages), and a computed "Primary conflict pair" (116 pages) for the conflicting interests. |
| 13 | Conflict Resolution: "Required to Accept / Required to Reject" | Implemented (checked) (corrected) | `:932`; 91 pages | Under Logical Anatomy: "Required to accept the belief" against "Required to reject the belief". |
| 14 | "Potential Benefits" (improvements, who gains, positive externalities) and "Potential Costs" (problems, who loses, negative externalities) | Implemented | `:898-939` | "What Acting On This Would Cost and Gain": every benefit and cost is a claim page with estimate, range, likelihood and expected value, plus "Who gains" and "Who pays" and a by-interest net. Externalities are not a separate label. |
| 15 | "Best Compromise or Solution", "Obstacles for Supporters / Opponents" | Implemented (checked) (corrected) | `:1025`, `:1045` | Sub-tables "Best compromise" (23 pages) and "Obstacles to resolution" for each side (4 pages), each with a first-row form where empty. |
| 16 | "Biases for Supporters / Opponents" (confirmation bias, motivated reasoning, availability) | Implemented (checked) (corrected) | `:1048`; 4 pages | "Cognitive biases" sub-table, "Affecting supporters" against "Affecting opponents". Only 4 pages carry rows. |
| 17 | Media Resources, Supporting and Opposing, by Books, Articles, Podcasts, Movies, Songs | Partly implemented (checked) (corrected) | `:1056-1068`; `content/pages.csv` (`type`) | Supporting and Weakening tables with a Type column, each work scored (2 x Quality - 1) x Bears x Influence x Importance. Filed types are Article 128, Book 82, Study 80, Report 62, Film 6, Podcast 3; no Song has been filed, and the page does not group by type. |
| 18 | General to Specific: upstream beliefs that support or oppose, downstream beliefs that support or oppose | Implemented | `:1040-1047`; 4 pages with Upstream | Upstream and Downstream sub-tables, each two-sided. Few pages fill them; the rest name the section under "Not filled in yet". |
| 19 | "Similar Beliefs (Extreme & Moderate Versions)" | Implemented | `:1048-1052` | "More extreme" against "More moderate", each with an Equiv score read from an equivalence page. |

Drift: the live page (crawled copy `pb/b4-page-design-templates/01-colorado-should.txt`) is now a front page for "America should..." beliefs with bracketed placeholder scores, not a template. Its promises belong to the Page Design and front-page rows below, not here.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Decide whether the static site carries a Dewey number** (row 2; work). Next.js prints one; the static site has no column. Either add an optional `dewey` column to `content/topics.csv` and print it on the meta line, or say on `method.html` that topics are filed by the topic tree instead. Touches `ise_tables.py`, `render_site.py:718`.
- [ ] **Group media by type or file songs and podcasts** (row 17; work). The Type column exists, but the page does not sort into Books, Articles, Podcasts, Movies, Songs, and no song is filed. Smallest change: show the type counts in the Media Resources caption. Touches `render_site.py:1056-1068`.
- Rows 6, 9, 10 and 11 are replaced on purpose by `docs/BELIEF_PAGE_RULES.md` and `tools/check_templates.py`; no work, unless the owner wants the export's column names back.


## Page Design

Source: PBWorks export, Drive file 1-x5DibcEbbwOh-KI2nGhVTCqkXe4svQr (2026-03-12T02:51:12Z). Last edited: PBWorks save stamp 2025-11-16 (time=1763332047), by Mike.

The export is a topic page, "Topic: Forum and Page Design", laid out as the topic template. Topic pages checked: `site/t/taxes.html` and `site/t/immigration.html` (both positional), plus counts over all 104 files under `site/t/` (23 positional). Line numbers are `render_site.py` inside `render_topic` (`:2169`).

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Breadcrumb "Home > Topics > ..." | Implemented | `:2190-2192`; `t/taxes.html` | Home, Topics, the parent topic, then this topic. |
| 2 | "Definition" and "Scope" under the title | Implemented | `:2195`; `content/topics.csv` columns `definition`, `scope` | Both printed when typed. |
| 3 | Topic Metrics: "Importance: 0-100" | Not implemented (checked) (corrected) | `:2361` comment | Left off on purpose: "Importance has no computation behind it yet, so it is left off rather than printed as a blank." Searched `Importance</a>:` in `site/t/`: 0 pages. |
| 4 | "Evidence Depth: Med" | Replaced by another mechanism | `:2288-2290` | A count, not a band: "15 findings listed, 0 with a source type named". |
| 5 | "Controversy Rating: 0-100" (linked to ReasonRank) | Replaced by another mechanism (checked) (corrected) | `:2366-2375` | Controversy = percent of the topic's beliefs with scored weight on both sides, plus how many have reasons listed on both sides. Not a ReasonRank number. |
| 6 | Spectrum 1: direction table, bands -100, -50, 0, +50, +100, columns Position, Core Belief, Top Underlying Argument, Belief Score | Implemented | `:2305-2343`; 23 pages carry "Top Underlying Argument" | Same four columns and five bands; a belief sits in a band by its typed `positivity`, sorted by belief score; a topic's `axis` says what positive means. |
| 7 | "This spectrum captures direction only"; Belief Score is separate | Implemented | `:2305-2307` | Caption says a claim can sit at +100% and still score badly. |
| 8 | Spectrum 2: Claim Magnitude, bands "Weak (20%) / Moderate (50%) / Strong (80%) / Extreme (100%)" | Replaced by another mechanism (checked) (corrected) | `:2231-2234`, `:2427`; `tools/check_templates.py:12,28` | Renamed Modest, Moderate, Strong and Total ("Claim Strength"). check_templates.py fails a template that keeps Weak or Extreme. |
| 9 | Key insight: the strongest arguments sit at Moderate; attacking only the Extreme version "is a straw man" | Refused by design (checked) (corrected) | `templates/topic-template.html:38-39`; searched `straw`, `best version` in `render_site.py` and `t/taxes.html`: none | The repo's topic template forbids it: "no 'Key insight' boxes: a box that reads the same on every topic says nothing about this one". This line is such a fixed box, so its absence is deliberate. |
| 10 | Spectrum 3: engagement levels 1 to 4 (Preference, Active Advocacy, Principled Non-Compliance, Civil Disobedience), pro and anti, with examples | Implemented | `ENGAGEMENT` `:2158-2159`; `:2444-2456`; 19 pages with rows | Same four levels and five columns. Shown as a section, "not a matching axis", which `check_templates.py` requires. |
| 11 | "By plotting a percentage on each of the three spectrums, we can accurately match ... beliefs that are saying the same thing" | Replaced by another mechanism | `:2296-2302`; `similarity.py` | The address is Direction, Claim Strength and Specificity (engagement is excluded as a fact about the person). The address "merges nothing by itself": near-duplicates are flagged by `similarity.py` and only an argued equivalence or uniqueness page changes how they count. |
| 12 | "For engagement beyond Level 4, see: Escalation Spectrum" | App only (checked) (corrected) | `src/components/debate-topic/CivicEscalation.tsx:15-22,29`; `src/app/debate-topics/[slug]/page.tsx:129-132`; searched `escalat` in `render_site.py`: none | The app's debate-topic page prints a six-level "Civic Escalation (Preference to Any Means)" ladder, levels 5 "Active disruption" and 6 "No limiting principles" past level 4. The static topic page stops at level 4 with no pointer. |
| 13 | Foundational Assumptions by position, five bands, ordered general to specific | Partly implemented (checked) (corrected) | `STACK_BANDS` `:2236-2241`; `:2478-2500` | "Assumption Stack Behind Each Position" has three bands (oppose, mixed, support), not five; each lists worldview, political, causal, topic-specific, plus the load-bearing parts of the beliefs in that band. |
| 14 | Spectrum 4: Abstraction Ladder, general to specific, pro and anti chains | Implemented | `:2359-2393` (Continuum 3) | "Continuum 3: General to Specific, with Branching Subcategories", rungs general, branch, leaf, on both sides. |
| 15 | Core Values Conflict: values for and against, "Advertised" and "Critics say the actual motivation is" | Implemented | `:2424-2442`; 23 pages | Two columns; typed `topic_values` rows, else the values ranked first on the beliefs beneath. |
| 16 | Common Ground and Compromise: what both sides might agree on, possible compromises | Implemented | `:2459-2476` | Shared, conflict and compromise rows, filled from topic rows or the beliefs beneath. |
| 17 | Evidence Ledger with a "Quality" percent per finding (methodology, sample size, reproducibility) | Replaced by another mechanism | `:2478-2494`; 17 pages | Pro and Con columns ranked by score with the finding's Truth and its source kind; quality enters through the evidence prior (source type, replications, agreement) in `evidence.py`. |
| 18 | Objective criteria "sorted by their community-assigned Objective Criteria Score", columns Criteria Score, Validity, Reliability, Linkage, Importance | Partly implemented (checked) (corrected) | `:2576-2592` | Columns match and Criteria Score is the criterion page's truth; the four labels are typed and read by nothing. Rows print in file order (`section_rows`, `:2260`, used at `:2583`), not sorted by score. |
| 19 | "Submit a proposal" for a criterion | Replaced by another mechanism | `:2508-2511`; `add_form` `:1936` | A prefilled GitHub issue form under the table, not Contact Me. |
| 20 | Media table: Title, Medium, Bias/Tone, Positivity, Magnitude, Escalation, Key Insight; "sorted by positivity score and informational value" | Partly implemented (checked) (corrected) | `:2287-2300` | Columns Title, Medium, Bias/Tone, Positivity, Claim Strength, Quality, Key Insight; Escalation is replaced by Quality (engagement is about people). Sorted by how much each work moved its pages, not by positivity. |
| 21 | Related Topics: Parents, Children, Siblings, Opposing / Critical Views | Implemented | `:2225-2250` | Four columns; parent from the topics table, children, siblings and opposing from `related` rows or the tree. |
| 22 | Contribute: add beliefs, arguments, evidence, criteria | Replaced by another mechanism | `:2519`; `contribute.js` | GitHub issue forms under every table plus propose-a-belief; duplicates become votes (`intake.py`). No Contact Me. |

Drift: the live page (`pb/b4-page-design-templates/02-page-design.txt`) is the same topic layout; no formula differs.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Compute or drop topic Importance** (row 3; owner decision). A topic importance needs a rule (for example ReasonRank of its beliefs, `reasonrank.py`). Choosing one gives a published number a meaning, so it is the owner's. Touches `render_site.py:2361`.
- [ ] **Say what Controversy measures** (row 5; work). It is a share of two-sided beliefs, not a ReasonRank rating; `lists.html#topics` should say so in one line. Touches `render_site.py` lists text.
- [ ] **Point past level 4** (row 12; work). The app already shows levels 5 and 6 (`CivicEscalation.tsx`); add a sentence after the static engagement table naming them, or a link once a page exists. `render_site.py`, engagement section.
- [ ] **Five position bands in the assumption stack** (row 13; work). Add skeptical (-50 to -20) and supportive (+20 to +50) to `STACK_BANDS` and to the `stack` category list in `ise_tables.py:66`.
- [ ] **Sort topic criteria by Criteria Score** (row 18; work). Sort `crit` by the criterion page's truth, nulls last, at `render_site.py:2583` (Rule 8).
- [ ] **Media sort and escalation column** (row 20; work). Rows 11 and 20 both follow the rule that engagement is not a claim property; only the sort needs work, if positivity order is still wanted.
- Rows 4, 8, 11, 17, 19, 22 are deliberate replacements documented in code or `check_templates.py`, and row 9 is refused by `templates/topic-template.html`; no work.

## One Page Per Topic

Source: PBWorks export, Drive file 1UFiLJQ4-E9oHrXwg0AGeApMYBtZvC6-y (2026-03-12T02:51:11Z). Last edited: PBWorks save stamp 2026-03-07 (time=1772917818), by Mike.

The export is the topic template again, word for word the one in Page Design above except a placeholder topic name, three example problem claims and a filled Related Topics row. Every section promise it shares with Page Design has the status given there (rows 1 to 22 of that table); only what is new is listed here.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | One topic page per topic, each a hub "where all perspectives converge" | Implemented (checked) | `render_topic`; `ise_tables.py:77` (`TOPIC_COLS`); `site/t/` 104 pages | One page per row of `content/topics.csv` (104), with every belief filed beneath it listed. `topics.html` links 84 of them (recounted). |
| 2 | Every topic page carries the whole template (three spectrums, assumptions, values, compromise, evidence, criteria, media, related) | Partly implemented | `:2196-2276` (directory branch); `t/history.html` | Only the 23 topics with a typed `axis` get the template. The other 81 are directories (Sub-topics, Beliefs filed beneath, Related Topics, Contribute), by the owner's rule that a subject nobody is for or against has no continuum (CLAUDE.md, static site modules). |
| 3 | "Scope: what is included in this topic vs. what belongs in related topics" | Partly implemented (checked) | `content/topics.csv` | Printed when typed; 4 of 104 topics have a scope, all 104 a definition (recounted). |
| 4 | Example claims on the direction table ("Topic Drift", "Scattered Arguments", "Repetition Without Progress") | Not implemented (checked) | searched those three phrases in `content/pages.csv` and `edges.csv`: 0 hits | No topic about debate or forum design is filed; these claims have no pages. |
| 5 | Related Topics row linking page-design concepts (spectrums, compromise, truth score, media framework) | Replaced by another mechanism | `:2225-2250`; `method.html`, `lists.html` | Related Topics links only other topic pages; the concepts are explained on `method.html` and `lists.html`, linked from section headings. |
| 6 | Contribute by "Contact me" | Replaced by another mechanism | `:2519`; `intake.py` | GitHub issue forms on every topic page, including propose-a-belief. |

Drift: the live page (`pb/b4-page-design-templates/03-one-page-per-topic.txt`) is no longer the template. It argues the belief "We need a web forum that creates one page for every topic, organizing beliefs in multiple dimensions ... so users can sort and navigate by each category", with parent topics Debate Reform, Internet Reform and Internet 3.0, and lists a fourth failure ("No Collective Memory"). Per the brief, the live-only promises are not audited.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Type a scope for the positional topics** (row 3; work). 22 of the 23 positional topics have no scope (only 1 positional topic has one). Fill the `scope` column in `content/topics.csv`, then `sync_content.py --to-workbook` and `--check`.
- [ ] **File the site's own case as a topic** (row 4; work). A "Debate reform" topic with the belief "We need a web forum that creates one page for every topic..." and its three failure claims would make the site argue its own design. Rows in `content/pages.csv`, `edges.csv`, `topics.csv`.
- [ ] **Say why topics.html lists 84 of 104 topics** (row 1; work). Either list all or add a line naming the rule that hides the rest (`topic_has_content`, `render_site.py:136`).
- Row 2 follows the owner's standing rule for subjects without sides, and rows 5 and 6 are deliberate replacements; no work.

## One Page Per Belief

Source: PBWorks export, Drive file 1SpAd8aftp1EE6-94h8RNqki33-uv7e6i (2026-03-12T03:27:46Z). Last edited: PBWorks save stamp 2026-03-07 (time=1772917231), by Mike.

The export is the belief template from Colorado Should above, headed "Belief: The Atomic Unit of Reason: One Page Per Belief", with explanatory text for Upstream and Downstream put in the argument tables. It is cut off inside Similar Beliefs. The shared section promises have the statuses in the Colorado Should table (rows 1 to 19); only what is new is listed.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Each reason is a belief with its own page" (the atomic unit: one claim, one page) | Implemented | `:141` (`href`), `:825-830`; 7,123 pages under `site/p/` | Every row on a belief page links to its claim's own page, which carries its own reasons; the row's Truth is that page's computed score. |
| 2 | One claim is used everywhere it applies, not retyped | Implemented (checked) (corrected) | `used_on` `:1300-1309`; `p/barring-members-congress-president.html` | "Where This Page Is Used: Every page that reads this one. One claim, one home, every use visible", with the table and role (row, linkage, importance, uniqueness, driver, equivalence). |
| 3 | Upstream = "foundational principles or facts you must accept to hold this belief" | Implemented | `:953` (Logical Anatomy); `:1040-1047` (General to Specific) | Two mechanisms: "Required to accept / Required to reject" under Logical Anatomy (91 pages), and the Upstream table under General to Specific (4 pages). The load-bearing cap (`:741-750`) holds a belief at its weakest load-bearing component. |
| 4 | Downstream = "If this belief is true, what else must be true?" | Partly implemented | `:1044-1045`; `used_on` `:1228` | A Downstream table exists but few pages fill it; "Where This Page Is Used" lists every page that reads this one, which covers the computed side. |
| 5 | Upstream and Downstream shown as the rows of the agree and disagree tables | Replaced by another mechanism (checked) (corrected) | `docs/BELIEF_PAGE_RULES.md:447` (section 10, General to Specific); `:1039-1047` | Upstream and downstream are their own section. No comment, test or doc refuses putting them in the argument tables (Rule 3 refuses fragments, not upstream claims), so this is a replacement, not a refusal. The export's placement reads as a drafting slip. |
| 6 | Topic line "Linkage Score > Truth Score" | Not implemented | searched "linkage" and "truth" in `content/topics.csv` names: no such topic | The site has no topic for its own method; method pages are `method.html` and `lists.html`. |
| 7 | The belief "One Page Per Belief" itself has a page | Not implemented (checked) | searched "one page per", "atomic unit" in `content/pages.csv`: 0 hits | The site's own design claims are not filed as beliefs. |

Drift: the live page (`pb/b4-page-design-templates/04-one-page-per-belief.txt`) is a long essay ("The Problem: Fragmentation and Amnesia", "typed once, scored once, and linked everywhere it applies"), not the template. Its central promise matches rows 1 and 2.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Fill Downstream where it is computable** (row 4; work). The engine already knows which pages read this one (`c.uses`); the Downstream table could list the pages whose truth depends on this one, labelled computed. Touches `render_site.py:1040-1047`.
- [ ] **File the design beliefs** (rows 6, 7; work). Same to-do as One Page Per Topic row 4: a "Debate reform" topic carrying "One page per belief", "One page per topic" and "Pros and cons on the same page" as beliefs. Rows in `content/*.csv`.

## Pros and Cons on the Same Page

Source: PBWorks export, Drive file 1xzO8xYvfBMlseOsgqLr8GOQelJ4a2vUl (2026-03-12T03:28:10Z). Last edited: PBWorks save stamp 2026-02-21 (time=1771691851), by Mike.

The export is the belief template again, headed "Belief: The Problem: Scattered Arguments Make Truth Invisible", with six example reasons. It is cut off inside Similar Beliefs. Shared section promises take the statuses in the Colorado Should table; only what is new is listed.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Reasons to agree and to disagree on one page, one table each | Implemented | `:828-830`; every belief page | Both tables sit in one "Argument Trees" section on the same page. |
| 2 | Agree and disagree shown side by side (the template's two tables, green and red) | Implemented (checked) (corrected) | `two_sided` `:686-687`; CSS `:4309` | Agree on the left, disagree on the right wherever each side gets 540 px; one column at 900 px and below. The owner's November 2026 direction (CLAUDE.md). |
| 3 | Every two-sided section keeps both sides (evidence, criteria, interests, media, general to specific, similar beliefs) | Implemented | `stacked` `:689-697`; `:846`, `:917`, `:980`, `:1031` | Wide tables (evidence, costs and benefits, interests, media) are stacked one above the other at full width so six columns fit; both sides stay on the page (Rule 7). |
| 4 | "Total Pro" and "Total Con" under each table | Implemented | `:831` | One line for both sides: weight for, weight against, net. |
| 5 | Example reasons are topic fragments ("Safety from threats", "Constitutional rights", "Who controls data", "Transparency vs. secrecy") | Refused by design (checked) | `docs/BELIEF_PAGE_RULES.md:53-57` (Rule 3) | Each argument cell must be a complete atomic proposition, because each is a belief with its own page and a fragment "can't anchor a sub-debate". |
| 6 | Topic line "Stakeholder Analysis > Assumptions" | Not implemented | searched `stakeholder`, `assumption` in `content/topics.csv`: no such topic | No method topic exists on the site, as in One Page Per Belief row 6. |

Drift: the live page (`pb/b4-page-design-templates/05-pros-and-cons-on-the-same-page.txt`) is now an essay ("One Page Per Topic, Two Columns Per Page", "Left Column: Reasons to Agree, Right Column: Reasons to Disagree", a ReasonRank section). Its column promise matches row 2.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **File the design beliefs** (row 6; work). Covered by the One Page Per Topic to-do.

## Why Every Idea Deserves a Two-Column Debate Page

Source: PBWorks export, Drive file 1pbCfggOE97bcjmw2bIDCweuNCJK1CR9M (2026-03-12T03:31:20Z). Last edited: PBWorks save stamp 2025-08-17 (time=1755393641), by Mike.

The export is the blank belief template under the title "Belief: Why Every Belief Must Face Its Critics, and Why Every Idea Deserves a Two-Column Debate Page"; every table is empty and it is cut off inside Similar Beliefs. Its section promises are those of Colorado Should; only what the title adds is listed.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Every belief must face its critics": a belief page always has a Reasons to Disagree column | Implemented | `:828-830`; `scored_table` `:598`; `publish.py:14-15` (`CORE_BAR`) | Both tables are always printed, an empty side reading "Nothing here yet." with a first-row form. A belief counts as complete only with reasons both ways. |
| 2 | Every idea has a two-column page | Partly implemented (checked) | `data/drafts.json`; `publish.py:13,25-27` | All 245 beliefs are published (owner's rule: quality is ranked, not gated), but 5 drafts have no reason to disagree and 2 none to agree; they carry a `draft` mark and "Still needs: reasons to disagree". |
| 3 | Topic line "See: Reasons to Agree and Disagree > See: Logical Arguments" | Replaced by another mechanism | `:825` (`WIKI['reasons']` link) | The Argument Trees heading links "How arguments are scored" to the method explainer instead of a topic path. |

Drift: the live page (`pb/b4-page-design-templates/06-why-every-idea-deserves-a-two-column-debate-page.txt`) is an essay version of the same argument; no formula or section differs that the export promises.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Give the 7 one-sided drafts their missing side** (row 2; work). The beliefs are listed in `site/data/drafts.json` with `reasons to disagree` or `reasons to agree` in `needs`; add at least one atomic reason each in `content/edges.csv`. A content task, not a code change.
- Row 3 is a deliberate replacement; no work.

## Template

Source: PBWorks export, Drive file 1vU2ieshQFiiruBAMIokYqsRGVXwvygCi (2026-03-12). Last edited: PBWorks save stamp 2026-02-02 (time=1770010872), by Mike.

The belief template. One row per section it says a page carries, then the columns that changed. Counts are of the 245 belief pages under `site/p/` (91 complete, 154 drafts), counted from the built HTML this run (`<h2><span>Name</span>`). Next.js = `src/app/beliefs/[slug]/page.tsx` and `src/features/belief-analysis/components/*`. A section with no rows is not printed: it is named in "Not filled in yet" with a first-row form (`:1070-1074`). The 84-row matrix with per-element counts is `SCRATCH/out/tpl-belief-template.md`.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Header: "Belief: [statement]", "Topic: [Category] > [Subcategory]", Positivity | Implemented | `:717-729`; `head` `:536` | Statement as H1 with the truth badge, topic on the meta line, full path in the breadcrumb, typed position on 75 pages. Next.js the same (`page.tsx:150-156`). |
| 2 | "Topic IDs: Dewey: [Number]" | App only (checked) | `page.tsx:154` | Next.js prints Dewey when stored; the static site has no Dewey field. |
| 3 | Argument Trees: agree and disagree tables, ranked, "Total Pro / Total Con" | Implemented | `:825-831`; 245 pages | Both tables on all 245, ranked, top 5 shown, totals line. Next.js `ArgumentTreesSection`. |
| 4 | "Best Evidence" with Supporting and Weakening tables and "Total Contributing / Total Weakening" | Implemented | `:845-855`; 112 pages | "Evidence Ledger", stacked, totals line plus EVS line. Next.js `EvidenceSection`. |
| 5 | Evidence key "T1=Peer-reviewed/Official ... T4=Opinion/Anecdote" and a "Type" column | Replaced by another mechanism | `docs/BELIEF_PAGE_RULES.md:92`; `evidence.py` | Eighteen source types set where a finding starts; the tiers are retired. |
| 6 | "Best Scoring Objective Criteria" | Implemented | `:882-896`; 91 pages | "Objective Criteria" with each side's predicted reading. Next.js `ObjectiveCriteriaSection`. |
| 7 | Criteria columns "Independence Score" and "Criteria Type" | Not implemented (checked) | searched `independence`, `criteria type` in `render_site.py`, `ObjectiveCriteriaSection.tsx`, `docs/BELIEF_PAGE_RULES.md` and the template: none | Columns are Score, Validity, Reliability, Linkage, Importance, Latest reading, the rules doc's set. Dropping the two is not recorded as a decision anywhere. |
| 8 | Core Values Conflict: Supporting / Opposing values, each "Advertised" and "Actual" | Partly implemented | `:960-966`, `:984` | "Shared values, different rankings" on 91 pages; "Advertised versus actual motivations" on 1 page. |
| 9 | Conflict Resolution: "Interest & Motivations", Supporters / Opponents | Implemented | `:958-980`; 119 pages | "Interests, Not Positions", each interest a page scored Validity x Drives. Next.js `ConflictResolutionSection`, `InterestsSection`. |
| 10 | "Shared and Conflicting Interests" | Implemented | `:981-987` | Shared interests on 24 pages; conflicting interests as the computed primary conflict pair on 116. |
| 11 | "Foundational Assumptions": Required to Accept / Required to Reject | Implemented | `:942-955`; 91 pages | Under "Logical Anatomy", with the component claims and the load-bearing cap. Next.js `AssumptionsSection`. |
| 12 | "Cost-Benefit Analysis": Potential Benefits and Costs, each with Likelihood | Implemented | `:898-939`; 91 pages | "What Acting On This Would Cost and Gain": estimate, range, likelihood (the claim's truth), expected value, who gains or pays. Next.js `CostBenefitSection`. |
| 13 | Prompts "Positive externalities" and "Negative externalities" | Partly implemented (checked) (corrected) | `:1831` | Since PR #275 the cost-and-benefit form prompts "including effects on people outside the deal (externalities)". The table still has no externality label or column; a third party appears only as a "who gains / who pays" row. |
| 14 | "Short vs. Long-Term Impacts" (0-2 years, 5+ years) | Implemented | `:937-938`; 91 pages | Sub-table inside the cost-benefit section, as CLAUDE.md says. |
| 15 | "Best Compromise Solutions" | Implemented | `:988-990`; 23 pages | Sub-table under Interests. Next.js `CompromisesSection`. |
| 16 | "Primary Obstacles to Resolution": Barriers to Supporter / Opposition Honesty | Implemented | `:996-998`; 4 pages | "Obstacles to resolution", for supporters and for opponents. Next.js `ObstaclesSection`. |
| 17 | "Biases": Affecting Supporters / Opponents | Implemented | `:999-1001`; 4 pages | "Cognitive biases". Next.js `BiasesSection`. |
| 18 | "Media Resources": Supporting / Opposing, by Books, Articles, Podcasts, Movies, Songs | Partly implemented | `:1016-1033`; 87 pages | Scored works with a Type column; no grouping by type and no song filed. Next.js `MediaResourcesSection`. |
| 19 | "Legal Framework": Supporting / Contradicting laws, treaties | Implemented | `:1034-1038`; 4 pages | Supporting / Complicating. Next.js `LegalSection`. |
| 20 | "General to Specific Belief Mapping": upstream and downstream, support and oppose | Implemented | `:1039-1047`; 5 pages | Upstream and Downstream sub-tables. Next.js `BeliefMappingSection`. |
| 21 | "Similar Beliefs": more extreme / more moderate | Implemented | `:1048-1052`; 91 pages | With an Equiv score per row. Next.js `SimilarBeliefsSection`. |
| 22 | "Contribute": "Contact me to contribute" | Implemented (checked) (corrected) | `contribute_footer` `:1164-1174`; `add_form` `:1962`; 6039 built pages | Since PR #275 every claim page ends with a Contribute section: "Contact [the maintainer] to contribute to the Idea Stock Exchange, or open an issue on GitHub", linking the maintainer's page, plus the code link; Add forms sit under every table. Next.js `ContributeSection` still links GitHub only (`ContributeSection.tsx:68`) and not `/contact`. |
| 23 | Contribute list: how we calculate argument scores, measure truth and evidence, apply linkage, ReasonRank | Replaced by another mechanism | `H.section` `:499-506` | Each section heading links its explainer on `method.html`; there is no list. |
| 24 | "Score: [To be calculated based on argument scores]" at the end | Implemented | `:717` badge; `engine_table` `:1259`; `:1079` | The truth score sits on the heading line; the derivation ("What the numbers are made of", "Scoring Engine") is at the end. Rule 1 forbids a verdict above the reasons (`:820-822`). |
| 25 | Every section shown, with blank rows to fill | Replaced by another mechanism (checked) (corrected) | `:1105`; BELIEF_PAGE_RULES Rule 8 corollary | Empty sections are named in "Not filled in yet" with a first-row form, on 241 belief pages (recounted); since PR #275 the list no longer folds. |
| 26 | Columns "Argument Score" and "Evidence Score" | Refused by design (checked) | `tools/check_templates.py:10,27` | Retired vocabulary for columns; CI fails a template that uses them. The site shows Truth and the row Score. The readout at the foot does print "Argument score" and "Evidence score" as net-weight lines (`:1336-1337`), which is not a column. |

Two complete beliefs read section by section: `p/barring-members-congress-president.html` carries 20 of the 21 sections the template and the rules doc name (it lacks only "Not filled in yet", because nothing is unfilled); `p/tipping-american-restaurants-replaced.html` carries 16 and names the rest (Legal Framework, General to Specific and others) under "Not filled in yet".

Drift: the live page (`pb/b4-page-design-templates/07-template.txt`) has moved further than the export (Falsifiability Test, Testable Predictions, Logical Anatomy, Dispute Types, Definitions, People on the Record, a How to Read box). Those are audited in `SCRATCH/out/tpl-belief-template.md` rows L1 to L24; that audit found the "How to read this page" box missing (row L7), but PR #275 has since added it (`HOW_TO_READ`, `:1156`, on 6039 built pages).

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Record the criteria column change** (row 7; owner decision). Independence Score and Criteria Type were dropped for Validity and Reliability without a note. Either restore one or add a line to `docs/BELIEF_PAGE_RULES.md` item 3 saying why they went.
- [ ] **Advertised versus actual on more pages** (row 8; work). Content: 1 page has it. Add `motive` rows in `content/edges.csv` for the complete beliefs.
- [ ] **Name externalities** (row 13; work). The form now asks for them; let a cost or benefit row carry `who` = a third party and label it "external" under the row. Touches the cost-and-benefit section of `render_site.py`, `ise_tables.py`.
- [ ] **Media by type** (row 18; work). As Colorado Should row 17.
- [ ] **Link a contact route from the app's belief pages** (row 22; work). The static footer now names the maintainer; Next.js has `/contact` but `ContributeSection` does not link it. Touches `src/features/belief-analysis/components/ContributeSection.tsx`.
- Rows 5, 23, 25 are deliberate replacements; no work.

## Topic_Template

Source: PBWorks export, Drive file 15QgAif9nfO1o-qH-TRqS-QOJXPkVRyMQ (2026-03-12T02:31:23Z). Last edited: PBWorks save stamp 2026-02-15 (time=1771175399), by Mike.

The topic template, an earlier and shorter form than the one in Page Design above: two spectrums (direction, then general to specific), no Claim Magnitude, no Engagement and no Objective Criteria section. One row per section it says a topic page carries. Topic pages checked: `t/taxes.html`, `t/immigration.html` (positional) and `t/history.html` (directory). The repo's `templates/topic-template.html` has the later 12-section layout and the site follows it (`render_topic` `:2169`). The full matrix is `SCRATCH/out/tpl-topic_template.md`.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | Two templates exist: Belief Analysis and Topic | Implemented | `templates/belief-analysis-template.html`, `templates/topic-template.html`; `tools/check_templates.py` | Both in the repo, kept current by CI on any change under `templates/`. |
| 2 | Breadcrumb "Home > Topics > [Category] > [Topic Name]" | Implemented | `:2190-2192` | Includes the parent topic. |
| 3 | "Definition: [Neutral, objective definition]" and "Scope" | Partly implemented | `:2194-2195`; `content/topics.csv` | All 104 topics have a definition; 4 have a scope. |
| 4 | Topic Metrics: Importance [0-100], Evidence Depth [Low/Med/High], Controversy Rating [0-100] | Partly implemented (checked) (corrected) | `:2361-2375` | Evidence Depth is a count of findings and Controversy a percent of two-sided beliefs; Importance is left off until it has a computation (`:2361`). As Page Design rows 3 to 5. |
| 5 | Spectrum 1: direction table by band, columns Position, Core Belief, Top Underlying Argument, Truth Score | Implemented | `:2305-2343`; 23 pages | Same bands; the score column is named "Belief Score" and is the belief's truth score. |
| 6 | Spectrum 1 "Media" column, a link per band | Not implemented (checked) (corrected) | `:2394` header has four columns | No media column on the direction table; media are in their own section (`:2204-2224`). |
| 7 | Foundational Assumptions: what you must believe at each of five positions, general to specific | Partly implemented (checked) (corrected) | `STACK_BANDS` `:2236-2241`; `:2478-2500` | Three bands (oppose, mixed, support), not five; each lists worldview, political, causal and topic-specific rows plus the load-bearing parts of the beliefs in that band. |
| 8 | "Key Insight: [State the core assumption that divides the two sides]" | Not implemented (checked) (corrected) | searched `key insight`, `core assumption`, `divides` in `render_site.py`: only the Media column header (`:2299`) | No typed or computed one-line crux on the topic page. `templates/topic-template.html:38-39` forbids a fixed "Key insight" box that reads the same on every topic; a typed per-topic crux would not be one. The belief pages' "What Would Change the Answer" (`:650`) is the nearest computed equivalent, per belief. |
| 9 | Spectrum 2: Abstraction Ladder, pro and anti assumption chains from worldview to policy | Implemented | `:2359-2393` | Continuum 3, General to Specific with branching subcategories. |
| 10 | Core Values Conflict: Advertised and "Actual (critics say)" on each side | Implemented | `:2424-2442`; 23 pages | Two columns, typed or drawn from the beliefs beneath. |
| 11 | Common Ground & Compromise | Implemented | `:2459-2476` | Shared, conflict and compromise rows. |
| 12 | Evidence Ledger, pro and con, each with a Quality percent and its kind (Peer Reviewed, Meta-analysis) | Replaced by another mechanism | `:2478-2494`; 17 pages | Truth of each finding with its source kind; quality enters through the evidence prior in `evidence.py`. |
| 13 | Best Media & Resources: Title, Medium, Bias/Tone, Positivity, Key Insight; "sorted by their bias (positivity) and informational value" | Partly implemented (checked) (corrected) | `:2287-2300`; 36 pages | Same columns plus Claim Strength and Quality; sorted by how much each work moved its pages, not by positivity. |
| 14 | Related Topics: Parents, Children, Siblings | Implemented | `:2225-2250` | Plus a fourth column, Opposing / Critical Views, from the later template. |
| 15 | Contribute: "Contact me to add beliefs, strengthen arguments, or link new evidence" | Replaced by another mechanism | `:2519`; `add_form` `:1936` | GitHub issue forms under every topic table and propose-a-belief. |
| 16 | Every topic page uses this layout | Partly implemented | `:2196-2276` | Only the 23 topics with an `axis`; the 81 others are directories, by the owner's rule for subjects nobody is for or against (CLAUDE.md). |

Drift: the live page (`pb/b4-page-design-templates/08-topic-template.txt`) is the later layout (three continuums, engagement, objective criteria), which is what the repo template and the site follow. The export's two-spectrum version is superseded, not contradicted: everything it asks for is in the later layout except rows 6 and 8.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **Add a topic Key Insight** (row 8; work). Smallest change: a typed `insight` on the `stack` rows (or a `crux` column in `topics.csv`) printed above the assumption stack, labelled typed. Touches `ise_tables.py:66`, `render_site.py:2478`.
- [ ] **Five bands in the assumption stack** (row 7; work). As Page Design row 13.
- [ ] **Media per direction band** (row 6; work). The topic's media rows already carry `positivity`; listing each work's title in the band its positivity falls in would fill the column. `render_site.py:2394-2415`.
- [ ] **Type scopes; sort media by positivity if wanted** (rows 3, 13; work). As One Page Per Topic row 3 and Page Design row 20.
- Row 4 (Importance) is the owner decision already listed under Page Design. Rows 12, 15 and 16 are deliberate; no work.
