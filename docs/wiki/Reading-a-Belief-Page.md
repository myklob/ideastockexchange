# Reading a Belief Page

A belief page is the product. Everything else on the Idea Stock Exchange exists to fill one in, check one, or find one. This page walks a belief page from the top down, in the order the published site prints its sections today, and says what each section is for and which number in it is computed and which is typed.

**Which engine.** Everything below describes the **published site** at [myklob.github.io/ideastockexchange/beliefs](https://myklob.github.io/ideastockexchange/beliefs/index.html), built by [`tools/static-site/render_site.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/render_site.py). One function, `render_belief` in `render_site.py`, prints every belief page and every claim page, so a reason that has a page of its own is laid out exactly like the belief it supports. Unless a section below names another function, its code is the block of `render_belief` that prints its heading. The Next.js app in `src/` is not published; it has its own layout, covered in the last section.

Follow along on a real one: [Barring members of Congress and the president from owning or trading individual stocks would reduce the use of public office for private gain](https://myklob.github.io/ideastockexchange/beliefs/p/barring-members-congress-president.html).

**Where the explanations live.** The page keeps one caption line under each section (a formula, a colour key, a note that a column is typed by the author), besides its totals. Every section heading carries a "How to read this" link to its part of the [guide page](https://myklob.github.io/ideastockexchange/beliefs/reading.html), built by [`reading.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/reading.py), which explains each section in full and in the same order as the page. This walkthrough follows that order too and adds the code behind each number.

## The eight rules every belief page follows

The rules are written down in [`docs/BELIEF_PAGE_RULES.md`](https://github.com/myklob/ideastockexchange/blob/master/docs/BELIEF_PAGE_RULES.md), and each exists to stop one way a debate page goes wrong.

1. **Definitions go at the back.** The page is a way into a scored argument, not a tutorial, so terms are defined after the analysis, not before it. Only lists and derivations (people on the record, what the page needs, the readout, the checks, the engine table, related beliefs) may follow Definitions.
2. **No summary or background at the top.** Between the heading and the arguments sit only one short line, the question of how much you support the claim and the line of links to the page's parts, and nothing is said twice there.
3. **Arguments are atomic propositions.** Each reason is one complete claim that could headline a page of its own ("Postal infrastructure already reaches every zip code"), never a topic fragment ("long-term cost") and never a sentence with its evidence attached.
4. **Arguments are not evidence.** Reasons fail logically and findings fail empirically, so they sit in different tables. Both count by the same rule (below).
5. **No broken links.** A target that does not exist is plain text, never a link to nowhere.
6. **Scores stay blank until they are real.** A cell with nothing argued beneath it is blank or shows the labelled starting value in grey; it is never a confident-looking number.
7. **Supporters and opponents get the same structure.** Every two-sided table has the same shape and the same columns on both sides.
8. **Every table ranks by its score.** Rows are ordered by how their own sub-debates perform, not by hand, and a table longer than five rows shows its top five and folds the rest under a Show all box (`collapse_tables` in `render_site.py`).

The rule for how a reason counts in the Score, printed in the caption of the Argument Trees, is:

> Total score = (Truth + Argument score) x Linkage x Importance x Uniqueness

Truth is the reason's own truth score from 0 to 1, and Argument score is the Score its own page leads with. Truth is added rather than multiplied, so a reason with nothing argued under it still counts from the moment it is posted, and is argued down from there. The truth score, the number a page passes up to the pages it supports, counts a row by a second rule:

> sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness

Under that rule a reason nobody has argued sits at 0.50, so (2 x 0.50 - 1) is 0 and the row adds exactly nothing to the truth score, however famous the claim, and listing more reasons cannot pad it. See [[Truth Score]] for the whole rule and [[Linkage Scores]] for the multipliers.

## The heading line

Above the heading, the trail: Home, Topics, the topic and its parents, and for a claim the pages it is a reason on. It stops at the page above, because the page itself is the heading right under it (`head` in `render_site.py`).

The heading is the claim, then **Score** and its number, then a thumb up and a thumb down with their counts and a "who voted" link (`score_button` and `vote_links` in `render_site.py`). The Score is the only number above the arguments (Rule 2). On a belief or claim page it counts every reason: the weight of everything filed for the claim less the weight of everything filed against it, signed and with no ceiling, so it reads +3.35 or -37 rather than a percentage, and a page with nothing filed reads 0 (`tally.py`). Pressing it opens a panel (`score_panel`) that names the kind of debate and what settles it, gives the rule and its formula, works the rule through with the page's own numbers, and prints the **truth score** beside it. The truth score, from 0 to 1, is the argued rule, and it is the number every other page reads: a page passes its truth score up to the pages it supports, never its Score. The method page compares the two rules on every build at [method.html#compared](https://myklob.github.io/ideastockexchange/beliefs/method.html#compared). Until December 2026 the heading carried two badges instead, a share "for" counted by every reason and the truth score. Votes are covered in [[Votes Are Shown, Never Scored]].

## The meta line and the line of links

Under the heading, a **draft** mark at the right if the belief is not complete yet, and nothing on a finished page. A prediction's own page has the line "By when, and how it is checked" there, from the row that makes it. How the page is filed is a quiet line at the right at the foot of the page (`filed_line` in `render_site.py`): the topic's Dewey class where one is typed, the kind of claim, what a draft still needs, **Proposed by** and the proposer's login and date when `content/proposals.csv` names one, and the **Position on the topic axis (typed, not scored)** on a -100 to +100 scale where the topic has sides. The line under the heading does not name the topic or the page the belief is used on, which are the trail's last links. On a claim page whose wording differs where it is listed, one more line, `As listed: "..."`, quotes that wording with no link, because the trail already names the page.

Above that wording and the line of links, every belief and claim page asks **How much do you support this belief?** (or "this claim"), with ten buttons from 1, not at all, to 10, completely. `support_scale` in `render_site.py` leaves the place for it and `contribute.js` draws it, so with scripts off it is not there. The answer is kept in the reader's own browser, is sent nowhere, and is read by no score. Nothing written for one page sits under the heading: every line there is the same form on every page of its kind.

Last, on a belief page, one line of plain links to the parts of the page, in the owner's own words from his template of 2026-03-30: Arguments, Evidence, Criteria, Assumptions, Cost-Benefit, Interests, Values, Resolution, Definitions, in page order and only for the parts the page has (`BELIEF_PARTS` in `render_site.py`). A page with only one of those parts has no line. The lists that ask a question of every belief (Scores, Costs and benefits, Investing, Betting, Conflict resolution) are linked from the home page and from "Where everything is" at the foot.

## Argument Trees

Two tables, **Reasons to agree** on the left and **Reasons to disagree** on the right. Like every pair of tables on the page, they sit side by side in a window about 1,136 pixels wide or wider, and one above the other below that, for above against. Each reason carries its rank, and under it one line gives Truth, Argument score, Linkage, Importance and Uniqueness, each word spelled out with what it measures as hover text, ending in its **Total score**, what the reason adds to the Score: (Truth + Argument score) x Linkage x Importance x Uniqueness. Argument score is the Score of the reason's own page; Linkage and Importance are to this belief only, and the same reason has a linkage of its own on every other page that lists it. Every factor is printed, so you can multiply a reason out and check it. A factor with no page of its own prints in grey at its labelled constant (Truth 0.5, Linkage 1, Importance 0.5, Uniqueness 1); one whose page exists but has nothing argued on it prints as a link, at where that page starts. A reason whose own Score is argued far enough below 0 counts against the side it was filed on (`weight` in `tally.py`). Each side ranks by Total score, heaviest first, and the Score on the heading is what everything filed for weighs less what everything filed against weighs. The truth score, which the page passes up, still counts a reason by the signed rule sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness, and the panel the Score opens prints it beside the Score.

Under each reason that has a page of its own: its Truth thumbs, a "Linkage: strong / weak" pair (a vote on how strongly the reason bears on the page it is filed under, also never scored), an "Importance: high / low" pair where the reason has an importance page, and a "Respond to this argument" link that opens a page asking whether it is true, whether it bears here, how much it matters here, whether it repeats another and whether its reasoning is flawed, each with a post for and against (see [[What a Post Can Be]]); a reason typed without a page of its own has none of these. Under any reason that carries them, typed or not, a line gives its source, the day it was checked and who added it (`provenance_line`). Under the tables, a line gives what the reasons on each side weigh. If two claims filed on the same side, as reasons, findings or predictions, read alike, a **Wording overlap, unargued** line names the pair; it moves nothing until somebody argues the overlap on a uniqueness page ([[The Redundancy Problem]]).

## What Would Change the Answer

The sensitivity sweep (`sensitivity_section` in `render_site.py`; engine `sensitivity.py`). Every claim beneath the page is held at false and then at true, one at a time, and the whole graph is recomputed. The columns are # / Input / Truth / Confidence / If false / If true / Move / If settled / What it does here.

- **If false** and **If true** are where this page's truth lands.
- **Move** is how far from 0.50 the farther of the two lands (`reach` in `Sensitivity.of`, `sensitivity.py`), 0.50 being the line a truth score crosses when the conclusion changes sides.
- **If settled** is the same with the input's confidence held at 1. On a page that sits exactly on 0.50, the gap between Move and If settled is what finishing the work on that input would be worth. On a page off 0.50, both include the distance the page already sits from the line, so what an input moves there is the gap between If false and If true.
- **What it does here** says "breaks it alone" or "carries it alone" when holding the input false or true lands the page on the other side of 0.50 from where it sits (`Sensitivity.of` in `sensitivity.py`; the bisection in `_flip` finds the crossing point, which no page prints); "moves it" when it moves the page by more than 0.005 without crossing (`INERT`), or "moves it down", "moves it up" or "moves it either way" on a page that sits exactly on 0.50 (a truth score printed as 0.50 can sit just off it, and then the for and against phrases apply); and otherwise "worth settling" or "inert". The guide defines each phrase ([reading.html#change](https://myklob.github.io/ideastockexchange/beliefs/reading.html#change)), and pointing at one on the page shows its meaning.

The sweep looks six levels down (`DEPTH` in `sensitivity.py`) and a closing line says how many inputs were not shown and how many sit deeper and were not swept. It tests one input at a time, so it finds single points of failure and does not test correlated assumptions failing together; the caption under the section says so in one line ("inputs that move together are not tested"). When nothing sits beneath the page, the section is listed under Not filled in yet instead.

## Evidence Ledger

Findings that can fail empirically, **Supporting** on the left and **Weakening** on the right. Each finding carries its rank, its source where one is typed, a **Rests on** line where its kind of source or more than one replication is recorded (typed by the author), a **Bears on** line, and then one line of **Starts at**, Truth, Argument score, Linkage, Importance, Uniqueness and **Strength**, ending in its Total score, with its EVS after it. Strength is 1 + ESIW x ERQ x ERP/100, with no ceiling (1 + `finding_strength` in `tally.py`, as `weight` applies it). **Bears on** names the claim a finding is filed under: this belief, or one of its reasons, in which case it reaches this page through that reason's truth. **Starts at** is where the finding's own page begins before anyone argues with it, set by its source type, its replications and the share that agreed ([[Evidence Verification Score (EVS)]], [method page](https://myklob.github.io/ideastockexchange/beliefs/method.html#starts)). A finding nobody has classified starts at 0.50 with Strength 1: it weighs in the Score what a reason does, and adds nothing to the truth score until something stands behind it.

Below the tables: what the findings filed on this belief weigh for and against, then the Evidence Verification Score. EVS is the wiki's older unbounded measure of evidence strength, printed for comparison and read by no score.

## Objective Criteria

Yardsticks both sides should accept before the reading is in: Proposed criterion, and the reading each side predicts / Truth / Validity / Reliability / Linkage / Importance / Latest reading, with how it is measured and the reading each side predicts printed under the criterion. Truth is the criterion page's own truth score. The four labels are typed by the author and nothing reads them; the section says so. Latest reading is a sourced number somebody has found, and its column is shown once one of the page's criteria has one. A page whose criteria include none that fails gets a note in Structural Checks and a gap in What This Page Needs Right Now.

## Falsifiability Test and Testable Predictions

**Falsifiability Test** lists the strongest realistic score-movers each way, Evidence that would strengthen beside Evidence that would weaken, stated like a bet.

**Testable Predictions** (anchor `#predictions`) has two tables, **Follows if the belief is true** on the left and **Follows if the belief is false** on the right. Under each prediction come "By when, and how it is checked" and then one line of Truth, Argument score, Linkage, Importance and Uniqueness, ending in its Total score. A prediction's Truth is its own truth score (the Score its page leads with is its Argument score): 0.50 until somebody argues whether it will happen, and a recorded outcome, one more finding on the prediction's page, moves it only slightly. **Prediction with the most at stake**, in the readout, is the prediction with no outcome recorded whose Truth could still move the truth score most, either way: Conf x Link x Imp x Uniq x (1 - |2 x Truth - 1|). How outcomes are recorded, and the separate reading that counts what has happened first, is on [[Predictions]].

## Logical Anatomy

One sentence is usually several claims. The logical form, then Component claim / Type / Stated? / Load bearing (typed) / Truth / What it silently assumes, then the owner's sub-heading **Foundational Assumptions** with its two sides, **Required to Accept This Belief** and **Required to Reject This Belief** (until December 2026 the two sides sat under the table with no heading, as "Required to accept the belief" and "Required to reject the belief"). This is where the **load-bearing cap** lives, and the section's one caption line states it: "Logical validity cannot exceed the weakest load-bearing component that has its own page and has been argued or sourced." Logical validity is the argument-based part of the truth score, so the cap holds the reasons down and not the tests, and the truth score still lies between its two parts (`Model._evaluate` in `score_reference.py`). "Argued or sourced" means a named source, or rows that contribute either way (`Model.caps` in `score_reference.py`). A premise nobody has argued sits at 0.50 for want of anything known and caps nothing; one argued to 0.50, or whose source says the studies split, still caps. Before this rule changed in November 2026, 47 beliefs read 0.50 for that reason alone (CLAUDE.md); `test_engines.py::test_an_unargued_premise_holds_nothing_down` pins it. The line under the table gives the weakest of the load-bearing components that can cap (those with something behind them), logical validity as argued and as counted, the truth score, and the product of those same components' truths, which is shown for comparison and read by nothing. A load-bearing component with nothing behind it is left out of both, and the line reads "(none argued or sourced yet)" when none qualifies. The load-bearing flag itself is typed, not argued. See [[Assumptions]].

## Cost-Benefit Analysis

Not the cost of the belief being true, but of doing what it implies (anchor `#costs`). **Potential Benefits** on the left and **Potential Costs** on the right, the owner's headings (until December 2026, "Benefits" and "Costs and risks"), ranked by expected value. Under each claim, one line gives Estimate, Range and Likelihood, with Expected value at its end. Likelihood is the cost or benefit's own page truth; the estimate and range are typed by the author in the row's own units, and a row with one figure and no range is marked. Then **Totals for each category**, **Net by unit** (one line per unit something is priced in), **Who gains, who pays (by interest)** (only when some interest the page lists names a priced row) and **Short vs. Long-Term**, with **Short-Term (0-2 years)** beside **Long-Term (5+ years)**. Values in different units are never added. None of this enters the truth score. See [[Likelihood of Costs and Benefits]].

## Interests, Not Positions

Positions are what people say they want; interests are why (anchor `#interests`). In order, under the owner's sub-headings: **Core Values Conflict** (the two ranks are typed; the gap is the only typed input to the kind of dispute), **Interests and Motivations** (**Supporters** on the left and **Opponents** on the right, strongest first; under each interest, the value it serves and then one line of Validity and Drives with Interest score at its end, Interest score = Validity x Drives; a side with an interest argued below 0.50 names it on a "Pretextual or low validity" line under its table), **Shared and Conflicting Interests** (the shared interests, then the computed **Primary conflict pair**), **Advertised vs. Actual Motivations**, **Dispute types** (the kind computed from the page's own tables is marked "leading here", and the line under the table then reads "The kind marked leading here is computed from the tables above. A definitional dispute is not computed."; where the table has no row of that kind, the line names the kind computed, or says none leads), and then **Resolution** (anchor `#resolution`, shown when any of its four parts has a row), the owner's heading from his template of 2026-03-30, over **Best Compromise Solutions**, **Best Alternative to a Negotiated Agreement** (what supporters and opponents would each do if nothing is agreed; no score reads it), **Primary Obstacles to Resolution** (For supporters, For opponents) and **Biases** (Affecting Supporters, Affecting Opponents). Until December 2026 the site called these Interests of each side, Shared interests, Best compromise, Advertised versus actual motivations, Obstacles to resolution and Cognitive biases, and had no Resolution heading. Who holds a need, how many of them and how much power they have never count. See [[Likely Interests of Those Who Agree and Disagree]] and [[Automated Conflict Resolution Platform]].

## Media Resources

Books, studies and films, Supporting on the left and Weakening on the right, each work with one line under it giving its Type (when typed), Linkage, Quality, Influence and Importance, with Total score at its end, where Total score = Quality x Linkage x Influence x Importance, the way a reason's is counted on a page whose Score counts every reason (pages scored by the row rule show Total score = (2 x Quality - 1) x Linkage x Influence x Importance instead). These rows are **shown, not counted**: the belief score is arguments, evidence and predictions only, because a book is a container for reasons rather than a reason. See [[Media]].

## Legal Framework, General to Specific Belief Mapping, Similar Beliefs

- **Legal Framework**: **Supporting Laws** beside **Contradicting Laws**, the owner's words for the two sides (until December 2026, "Supporting" and "Complicating"), under one caption line: "These laws are shown, not counted; a statute filed as a finding counts as a primary official record." Institutional agreement is a datum, not proof.
- **General to Specific Belief Mapping** (cut to "General to Specific" until December 2026): **Upstream (More General)**, the broader principles this belief inherits from, and **Downstream (More Specific)**, the narrower beliefs that inherit from it, each split into Support and Oppose. See [[Belief Web Navigation]].
- **Similar Beliefs**: More extreme beside More moderate wordings, each with Equivalence, the truth of an equivalence page, ranked by Equivalence with unargued rows last. A row with no equivalence page shows no number: its Equivalence cell holds only the link to the post that would open one (Rule 6). Near 1 means a merge candidate, not a new page. See [[Equivalency Score:]].

## Ways of Saying the Same Thing, and Where This Page Is Used

**Ways of Saying the Same Thing** (`wordings` in `render_site.py`) appears only when an equivalence page connects this claim to another wording: Wording / Characters / Equivalence / Verdict. **Where This Page Is Used** (`used_on`) lists every page that reads this one: Page / Table / As / Truth. One claim, one home, every use visible.

## Definitions and People on the Record

**Definitions**: Term / What it means here / Truth, defined operationally. The truth is blank for a definition no page argues. This is the last analysis section (Rule 1).

**People on the Record**: **On record agreeing** beside **On record disagreeing**, and what each said. Who holds a belief never changes its score; these names carry history, not weight.

## Add to this page, and What this page needs right now

**Add to this page** holds the link that posts the first entry of every part of the template nothing is filed in on this page. A part with nothing filed is not shown and not listed as missing: an empty table is not a finding, and a line saying a part is empty is not one either. Each empty part is still a reason the page's confidence is not higher. Its last line, on every belief and claim page, opens the form that links the same claim on another argument site ([[Taking Part]]).

**What this page needs right now** (`page_gaps` in `render_site.py`) is at most three concrete gaps read off the tables above (# / The gap / Where it goes / Who is best placed to fill it): the missing counterargument on the thinner side, a study for the reason resting on argument alone, a first reading for a yardstick the page lists, and a criterion that fails. Each points at something the page holds, never at a part that is empty. None of them requires agreeing with the page, and each links to the form it goes in.

## What the numbers are made of

The readout, deliberately placed after the arguments (its lines are assembled in the list `read` near the top of `render_belief`). Each line is computed from the tables above, except the last:

- **Score**: the number on the heading, with what is filed for and against it, and the rule it is counted by, linked to that rule's account on the method page.
- **Truth score**: what the page passes up to any page that lists it as a reason, with a link to how the two compare ([method](https://myklob.github.io/ideastockexchange/beliefs/method.html#compared)).
- **What this rests on**, when the page declares a source.
- **Agree share of the truth score's weight**, before the starting point, and the load-bearing cap if it applies.
- **Truth score, counting what has happened first**, once a prediction on the page has an outcome recorded: a reading that counts the observation first ([[Predictions]], [method](https://myklob.github.io/ideastockexchange/beliefs/method.html#outcome)). No other number reads it.
- **The two parts of the truth score**: logical validity (the reasons alone) and verification (what has been checked against the world alone), grey where nothing stands behind them ([method](https://myklob.github.io/ideastockexchange/beliefs/method.html#parts)).
- **Importance**, **Confidence** with its two weakest parts ([[Confidence Stability Scores]]), and **Relied on** ([[ReasonRank]]).
- **Strongest reason for** and **against**, each with what it weighs in the Score, **What would move this most**, **Prediction with the most at stake**, the **Net expected value** (only when some cost or benefit is priced), the **Kind of dispute** (linked to how the kind is worked out on the method page) and **Coverage**.
- **Shares in this belief** (or claim): what a play-money share costs (the truth score, and the rest of the dollar). Money never moves the price.
- **Bets on this Score**: play-money bets that the Score will be higher or lower on a set day than when the month's first bet was recorded, with the pool once one is open. No score reads a bet.
- **War of ideas**: a link that starts a war over the page's Score, and any war already started over it with both sides' Player strength. A war starts at the Score the page has that day; the side for the belief gains as the Score rises from there and the side against it gains as it falls. No score reads a war.
- **On Kalshi**, **On Polymarket**: a market on that exchange linked to the page because it asks the same question, with the day it was checked. Shown only when one is linked; its price is the exchange's and is not copied here.

The rules every table is ranked by, and what an unargued factor reads, are the first part of the guide page ([reading.html#ranked](https://myklob.github.io/ideastockexchange/beliefs/reading.html#ranked), built by [`reading.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/reading.py)); the readout's own part of the guide points there. When the readout prints a grey number, its one caption line says what grey means: "A grey number is a starting point nothing stands behind yet."

## Share this argument

The argument as plain text to paste into a reply wherever the question is being fought over, with both sides in it, and share links for Facebook, X, Reddit and email (`share_section` in `render_site.py`). Belief pages only.

## Market Question

On the page of a dated prediction that has not come due, has no outcome recorded and says how it is checked: the prediction worded as Kalshi and Polymarket ask for a suggested market, as text to copy (`market_question` in `render_site.py`; engine `exchanges.py`). Title is the prediction's sentence, the case for it is the belief it tests, settlement source is what its row says it is checked against, close date is its day. A page listed on [What should happen](https://myklob.github.io/ideastockexchange/beliefs/should.html) has the same part, asking whether its Score will be above zero on a named day (`issues.py`). Under it are Kalshi's own instructions, a post on X that tags Polymarket, and a form that links a market already listed. Neither exchange lets a site open a market, and each decides what it lists. An exchange that already has a market linked to the page is not offered a suggestion, and the linked market shows among the page's numbers as **On Kalshi** or **On Polymarket**. No score reads an exchange.

## Structural Checks

Faults the shape of the argument shows without reading a word of it (`checks_section` in `render_site.py`; engine `integrity.py`): circular support, a page that assumes its own conclusion, the same page listed more than once, reasons that may be the same point twice, resting only on authority or experience, evidence filed above the premise it bears on, costs and benefits given as single figures, nothing stated that would show it false, no criterion that fails, and nobody having argued the other side. Below those, reasons whose wording matches one of nine published fallacy patterns (`fallacy.py`), each with "It is" and "It is not" links that open a form on the flagged claim's own page. **None of these changes a score.** A flag is a question, not a verdict. The section appears only when something fires.

## Scoring Engine and Cite this page

Every value on the page computed at build time, as Quantity / Value (`engine_table` in `render_site.py`), with how each is worked out shown when its name is pointed at and listed once on the site's guide page (`reading.ENGINE_LINES`): reasons, findings and predictions by the truth score's rule, the belief score, the positive and negative totals, the starting point and its weight, logical validity and verification with their weights, the argued and final truth score, the count-every-reason figures and the Score, ReasonRank, work value and completeness. It ends with the list of what an author typed on this kind of page, the citation, and a link to every number on the page as `p/<key>.json` ([[Data and Downloads]]).

**Cite this page** names the claim, the page key, its truth and confidence, and the git revision and date the numbers came from (`cite` in `render_site.py`). The revision is what makes it quotable: rebuilding that revision reproduces the numbers exactly. A build with no revision says so instead.

## Contribute and Related Beliefs

**Contribute** opens with the one note on taking part (what a form does, the free account it needs, and a link to the guide for the rest; `take_part` in `render_site.py`), then the closing contact line: the maintainer, a link to open an issue for anything the Add links do not take, and the repository (`contribute_footer`). How the forms work is on [[Taking Part]].

**Related Beliefs** comes last: the beliefs filed under the same topic, the highest Score first and drafts after complete beliefs, with this one in its own place, unlinked, and the propose-a-belief form.

## Forms under every table

Each table above carries one link under it ("Add a reason to agree", "Add a finding") that opens a form as a popover, prefilled for that table, plus the take-part note under the Contribute heading at the foot. There are twenty-five such forms (`BELIEF_FORMS` in `render_site.py`). See [[Taking Part]].

## The Next.js app (not published)

The app's belief route, `src/app/beliefs/[slug]/page.tsx`, renders its own sixteen-section layout and is not what the public site serves. Differences a reader of the rules doc will notice:

- It adds a **Contrast Class** (1b, rival options priced against each other), **Decision Leverage** (1c, which argument edge is worth settling next, `src/core/scoring/decision-leverage.ts`) and a **Score History** (11c) with every movement the engine computed, where the static site has one line for each day the Score changed. The static site has neither of the first two.
- It has no What Would Change the Answer yet, because `src/core/scoring` has no sensitivity engine.
- Its Evidence Ledger carries a **Standing** column from a verification lifecycle the static site does not have.
- Every ranked table shows its top five rows with unscored rows last (`TABLE_TOP_LIMIT` in `src/features/belief-analysis/lib/ranking.ts`).
- It scores A / (A + D) over argument strengths, so an unargued reason does raise a score there. That counts volume the way the site's Score does, though as a share where the site's Score is a signed sum; the site's truth score, the number pages pass up, still counts a reason only once it is argued (see [[Home]]).

## See also

[[Template: Belief Analysis]] is the blank template these pages follow. [[A Tour of the Site]] covers the rest of the site, and the [method page](https://myklob.github.io/ideastockexchange/beliefs/method.html) shows every rule computed on the current tables.
