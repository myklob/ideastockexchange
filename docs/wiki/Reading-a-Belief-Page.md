# Reading a Belief Page

A belief page is the product. Everything else on the Idea Stock Exchange exists to fill one in, check one, or find one. This page walks a belief page from the top down, in the order the published site prints its sections today, and says what each section is for and which number in it is computed and which is typed.

**Which engine.** Everything below describes the **published site** at [myklob.github.io/ideastockexchange/beliefs](https://myklob.github.io/ideastockexchange/beliefs/index.html), built by [`tools/static-site/render_site.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/render_site.py). One function, `render_belief` (`render_site.py:726`), prints every belief page and every claim page, so a reason that has a page of its own is laid out exactly like the belief it supports. The Next.js app in `src/` is not published; it has its own layout, covered in the last section.

Follow along on a real one: [Barring members of Congress and the president from owning or trading individual stocks would reduce the use of public office for private gain](https://myklob.github.io/ideastockexchange/beliefs/p/barring-members-congress-president.html).

**Where the explanations live.** The page keeps one caption line under each section (a formula, a colour key, a note that a column is typed by the author), besides its totals. Every section heading carries a "How to read this" link to its part of the [guide page](https://myklob.github.io/ideastockexchange/beliefs/reading.html), built by [`reading.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/reading.py), which explains each section in full and in the same order as the page. This walkthrough follows that order too and adds the code behind each number.

## The eight rules every belief page follows

The rules are written down in [`docs/BELIEF_PAGE_RULES.md`](https://github.com/myklob/ideastockexchange/blob/master/docs/BELIEF_PAGE_RULES.md), and each exists to stop one way a debate page goes wrong.

1. **Definitions go at the back.** The page is a way into a scored argument, not a tutorial, so terms are defined after the analysis, not before it. Only lists and derivations (people on the record, what the page needs, the readout, the checks, the engine table, related beliefs) may follow Definitions.
2. **No summary or background at the top.** The only thing between the heading and the arguments is the invitation block. It names an itch and asks a question; it explains nothing about the topic.
3. **Arguments are atomic propositions.** Each reason is one complete claim that could headline a page of its own ("Postal infrastructure already reaches every zip code"), never a topic fragment ("long-term cost") and never a sentence with its evidence attached.
4. **Arguments are not evidence.** Reasons fail logically and findings fail empirically, so they sit in different tables. Both count by the same rule (below).
5. **No broken links.** A target that does not exist is plain text, never a link to nowhere.
6. **Scores stay blank until they are real.** A cell with nothing argued beneath it is blank or shows the labelled starting value in grey; it is never a confident-looking number.
7. **Supporters and opponents get the same structure.** Every two-sided table has the same shape and the same columns on both sides.
8. **Every table ranks by its score.** Rows are ordered by how their own sub-debates perform, not by hand, and a table longer than five rows shows its top five and folds the rest under a Show all box (`collapse_tables`, `render_site.py:406`).

The rule for how a row counts, printed in the caption of the Argument Trees, is:

> sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness

Truth is the row's own page score from 0 to 1. A reason nobody has argued sits at 0.50, so (2 x 0.50 - 1) is 0 and the row adds exactly nothing, however famous the claim. Listing more reasons cannot pad a score. See [[Truth Score]] for the whole rule and [[Linkage Scores]] for the multipliers.

## The heading line

The claim, then two badges, then a thumb up and a thumb down with their counts and a "who voted" link (`render_site.py:729`):

- **Counting every reason**, a share "for" (`tally_badge`, `render_site.py:1849`). This is the owner's count-every-reason rule (`tally.py`): a reason counts from the moment it is posted, weighed by how well it has been argued, and is argued down from there. It leads the heading because, compared on every belief in November 2026, the argued rule read 0.50 on most of them while this one gave a reading on dozens more, and where both moved off 0.50 they pointed the same way about 85 percent of the time (CLAUDE.md, "The rule that keeps being rediscovered"). The method page recounts that comparison on every build at [method.html#compared](https://myklob.github.io/ideastockexchange/beliefs/method.html#compared). The badge is empty when nothing is listed on either side.
- **Truth score**, from 0 to 1 (`score_badge`, `render_site.py:1856`). This is the argued rule, and it is the number every other page reads: a page passes its truth score up to the pages it supports, never the count. Hover over it and it says what the number means and that votes do not change it (`SCORE_TIP`, `render_site.py:1845`). It links to the method page's [starting-point rule](https://myklob.github.io/ideastockexchange/beliefs/method.html#starts).

No other number appears above the arguments (Rule 2). Votes are covered in [[Votes Are Shown, Never Scored]].

Above it, the trail: Home, Topics, the topic and its parents, and for a claim the pages it is a reason on. It stops at the page above, because the page itself is the heading right under it (`head` in `render_site.py`).

Under the heading, the meta line: the topic's Dewey class where one is typed, the kind of claim, a **draft** mark with what the belief still needs if it is not complete yet, **Proposed by** and the proposer's login and date when `content/proposals.csv` names one, the sentence that votes never move a score, and the **Position on the topic axis (typed, not scored)** on a -100 to +100 scale where the topic has sides (`render_belief` in `render_site.py`). It does not name the topic or the page the belief is used on, which are the trail's last links.

Then one line of plain links to the parts of the page, in the owner's own words from his template of 2026-03-30: Arguments, Evidence, Criteria, Assumptions, Cost-Benefit, Interests, Values, Resolution, Definitions, in page order and only for the parts the page has (`BELIEF_PARTS` in `render_site.py`). A page with only one of those parts has no line. The lists that ask a question of every belief (Scores, Costs and benefits, Investing, Betting, Conflict resolution) are linked from the home page and from "Where everything is" at the foot.

## The invitation block

A box with what is typed for the page in the `hook`, `question` and `ask` columns of the pages table: the itch it is about, the one question it takes apart, and one specific slot to fill (`invitation` in `render_site.py`). A part nobody typed is left out, and a page with none of them has no box. Until December 2026 the box also carried two sentences printed on every page alike, a promise ("One belief, both sides, ranked by how well the arguments hold up...") and "If you disagree, this page has a column for you.", and where no ask was typed it repeated the first row of What This Page Needs Right Now; the owner never wrote them and they said nothing about the page.

## Argument Trees

Two tables, **Reasons to agree** on the left and **Reasons to disagree** on the right (`render_site.py:891-897`). Like every pair of tables on the page, they sit side by side in a window about 1,136 pixels wide or wider, and one above the other below that, for above against. Each reason carries its rank, and under it one line gives Truth, Linkage, Importance and Uniqueness, in the order they multiply, ending in what the reason **Weighs** in the Score; where two tables share a screen that has a pointer, the words shrink to their initials, and each word comes back above its letter while the pointer is on the letter or its number, or the keyboard is on the number. Every factor is printed, so you can multiply a reason out and check it. A factor with no page of its own prints in grey at its labelled constant (Truth 0.5, Linkage 1, Importance 0.5, Uniqueness 1); one whose page exists but has nothing argued on it prints as a link, at where that page starts. A reason argued false weighs next to nothing, and never counts for the other side (`weight`, `tally.py`). Each side ranks heaviest first, and the Score on the heading adds up what each side weighs. The truth score, which the page passes up, still counts a reason by the signed rule sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness, and the panel the Score opens prints it beside the Score.

Under each reason that has a page of its own: its True thumbs, a "Relevant" pair (a vote on whether the reason bears on the page it is filed under, also never scored), a "Matters here" pair where the reason has an importance page, and an "argue about this belief" link (see [[What a Post Can Be]]); a reason typed without a page of its own has none of these. Under any reason that carries them, typed or not, a line gives its source, the day it was checked and who added it (`provenance_line`). Under the tables, a line gives what the reasons on each side weigh. If two claims filed on the same side, as reasons, findings or predictions, read alike, a **Wording overlap, unargued** line names the pair; it moves nothing until somebody argues the overlap on a uniqueness page ([[The Redundancy Problem]]).

## What Would Change the Answer

The sensitivity sweep (`sensitivity_section`, `render_site.py:659`; engine `sensitivity.py`). Every claim beneath the page is held at false and then at true, one at a time, and the whole graph is recomputed. The columns are # / Input / Its truth / Confidence / If false / If true / Move / If settled / What it does here.

- **If false** and **If true** are where this page's truth lands.
- **Move** is how far from 0.50 the farther of the two lands (`reach`, `sensitivity.py:187`), 0.50 being the line a truth score crosses when the conclusion changes sides.
- **If settled** is the same with the input's confidence held at 1. On a page that sits exactly on 0.50, the gap between Move and If settled is what finishing the work on that input would be worth. On a page off 0.50, both include the distance the page already sits from the line, so what an input moves there is the gap between If false and If true.
- **What it does here** says "breaks it alone" or "carries it alone" when holding the input false or true lands the page on the other side of 0.50 from where it sits (`Sensitivity.of` in `sensitivity.py`; the bisection in `_flip` finds the crossing point, which no page prints); "moves it" when it moves the page by more than 0.005 without crossing (`INERT`), or "moves it down", "moves it up" or "moves it either way" on a page that sits exactly on 0.50 (a truth score printed as 0.50 can sit just off it, and then the for and against phrases apply); and otherwise "worth settling" or "inert". The guide defines each phrase ([reading.html#change](https://myklob.github.io/ideastockexchange/beliefs/reading.html#change)), and pointing at one on the page shows its meaning.

The sweep looks six levels down (`DEPTH`, `sensitivity.py:41`) and a closing line says how many inputs were not shown and how many sit deeper and were not swept. It tests one input at a time, so it finds single points of failure and does not test correlated assumptions failing together; the caption under the section says so in one line ("inputs that move together are not tested"). When nothing sits beneath the page, the section is listed under Not filled in yet instead.

## Evidence Ledger

Findings that can fail empirically, **Supporting** on the left and **Weakening** on the right (`render_site.py:911`). Each finding carries its rank, its source where one is typed, a **Rests on** line where its kind of source or more than one replication is recorded (typed by the author), a **Bears on** line, and then one line of **Starts at**, Truth, Linkage, Importance, Uniqueness and **Strength**, ending in what it Weighs, with its EVS after it. Strength is 1 + ESIW x ERQ x ERP/100, with no ceiling (1 + `finding_strength` in `tally.py`, as `weight` applies it). **Bears on** names the claim a finding is filed under: this belief, or one of its reasons, in which case it reaches this page through that reason's truth. **Starts at** is where the finding's own page begins before anyone argues with it, set by its source type, its replications and the share that agreed ([[Evidence Verification Score (EVS)]], [method page](https://myklob.github.io/ideastockexchange/beliefs/method.html#starts)). A finding nobody has classified starts at 0.50 with Strength 1: it weighs in the Score what a reason does, and adds nothing to the truth score until something stands behind it.

Below the tables: what the findings filed on this belief weigh for and against, then the Evidence Verification Score. EVS is the wiki's older unbounded measure of evidence strength, printed for comparison and read by no score (`render_site.py:916-919`).

## Objective Criteria

Yardsticks both sides should accept before the reading is in: Proposed criterion / Score / Validity / Reliability / Linkage / Importance / Latest reading, with how it is measured and the reading each side predicts printed under the criterion (`render_site.py:925-936`). Score is the criterion page's own truth. The four labels are typed by the author and nothing reads them; the section says so. Latest reading stays blank until somebody fills it with a sourced number. A page whose criteria include none that fails gets a note in Structural Checks and a gap in What This Page Needs Right Now.

## Falsifiability Test and Testable Predictions

**Falsifiability Test** (`render_site.py:951`) lists the strongest realistic score-movers each way, Evidence that would strengthen beside Evidence that would weaken, stated like a bet.

**Testable Predictions** (`render_site.py:956`, anchor `#predictions`) has two tables, **Follows if the belief is true** on the left and **Follows if the belief is false** on the right. Under each prediction come "By when, and how it is checked" and then one line of Truth, Linkage, Importance and Uniqueness, ending in what it Weighs. A prediction's Truth is its own truth score, not the Score its page leads with: 0.50 until somebody argues whether it will happen, and a recorded outcome, one more finding on the prediction's page, moves it only slightly. **Prediction with the most at stake**, in the readout, is the prediction with no outcome recorded whose Truth could still move the truth score most, either way: Conf x Link x Imp x Uniq x (1 - |2 x Truth - 1|). How outcomes are recorded, and the separate reading that counts what has happened first, is on [[Predictions]].

## Logical Anatomy

One sentence is usually several claims (`render_site.py:965`). The logical form, then Component claim / Type / Stated? / Load bearing (typed) / Truth / What it silently assumes, then the two-sided **Required to accept the belief** and **Required to reject the belief**. This is where the **load-bearing cap** lives: the truth score other pages read cannot exceed the weakest load-bearing component that has its own page and has something behind it (`score_reference.py:280-282`). "Something behind it" means a named source, or rows that contribute either way (`Model.caps`, `score_reference.py:198`). A premise nobody has argued sits at 0.50 for want of anything known and caps nothing; one argued to 0.50, or whose source says the studies split, still caps. Before this rule changed in November 2026, 47 beliefs read 0.50 for that reason alone (CLAUDE.md); `test_engines.py::test_an_unargued_premise_holds_nothing_down` pins it. The line under the table gives the weakest of the load-bearing components that can cap (those with something behind them), the argued truth and the truth score, and the product of those same components' truths, which is shown for comparison and read by nothing. A load-bearing component with nothing behind it is left out of both, and the line reads "(none argued or sourced yet)" when none qualifies. The load-bearing flag itself is typed, not argued. See [[Assumptions]].

## Cost-Benefit Analysis

Not the cost of the belief being true, but of doing what it implies (`render_site.py:999`, anchor `#costs`). **Benefits** on the left and **Costs and risks** on the right, ranked by expected value. Under each claim, one line gives Estimate, Range and Likelihood, with Expected value at its end. Likelihood is the cost or benefit's own page truth; the estimate and range are typed by the author in the row's own units, and a row with one figure and no range is marked. Then **Totals for each category**, **Net by unit**, **Who gains, who pays (by interest)** and **Short vs. Long-Term**. Values in different units are never added. None of this enters the truth score. See [[Likelihood of Costs and Benefits]].

## Interests, Not Positions

Positions are what people say they want; interests are why (`render_site.py:1028`, anchor `#interests`). In order: **Core Values Conflict** (the two ranks are typed; the gap is the only typed input to the kind of dispute), **Interests of each side** (supporters on the left and opponents on the right, strongest first; under each interest, the value it serves and then one line of Validity and Drives with Score at its end, Score = Validity x Drives), the computed **Primary conflict pair**, **Shared interests**, **Best compromise**, **Advertised versus actual motivations**, **Dispute types** (the kind computed from the page's own tables is marked "leading here"; a definitional dispute is not computed), **Obstacles to resolution** and **Cognitive biases**. Who holds a need, how many of them and how much power they have never count. See [[Likely Interests of Those Who Agree and Disagree]] and [[Automated Conflict Resolution Platform]].

## Media Resources

Books, studies and films, Supporting on the left and Weakening on the right, each work with one line under it giving its Type (when typed), Bears, Quality, Influence and Importance, with Score at its end, where Score = (2 x Quality - 1) x Bears x Influence x Importance (`render_site.py:1113`). These rows are **shown, not counted**: the belief score is arguments, evidence and predictions only, because a book is a container for reasons rather than a reason. See [[Media]].

## Legal Framework, General to Specific, Similar Beliefs

- **Legal Framework** (`render_site.py:1118`): laws and rulings that assume the belief beside those that complicate it. Institutional agreement is a datum, not proof.
- **General to Specific** (`render_site.py:1123`): Upstream, the broader principles this belief inherits from, and Downstream, the narrower beliefs that inherit from it, each split into supports and opposes. See [[Belief Web Navigation]].
- **Similar Beliefs** (`render_site.py:1131-1141`): More extreme beside More moderate wordings, each with Equiv, the truth of an equivalence page, ranked by Equiv with unargued rows last. A row with no equivalence page prints no number: its Equiv cell says **not argued yet** and links the post that would open one (Rule 6). Near 1 means a merge candidate, not a new page. See [[Equivalency Score:]].

## Ways of Saying the Same Thing, and Where This Page Is Used

**Ways of Saying the Same Thing** (`wordings`, `render_site.py:1321`) appears only when an equivalence page connects this claim to another wording: Wording / Chars / Equiv / Verdict. **Where This Page Is Used** (`used_on`, `render_site.py:1351`) lists every page that reads this one: Page / Table / As / Its truth. One claim, one home, every use visible.

## Definitions and People on the Record

**Definitions** (`render_site.py:1146`): Term / What it means here / Score, defined operationally. The score is blank for a definition no page argues. This is the last analysis section (Rule 1).

**People on the Record** (`render_site.py:1152`): who is on record agreeing and disagreeing, and what they said. Who holds a belief never changes its score; these names carry history, not weight.

## Not filled in yet, and What this page needs right now

**Not filled in yet** (`render_site.py:1156`) names every part of the template nobody has filled in on this page, with what it is missing, and puts a first-row form under it. An empty table is not a finding, so the page names the gap instead of printing a blank table, and each one is a reason the page's confidence is not higher.

**What this page needs right now** (`page_gaps`, `render_site.py:1867`) is at most three concrete gaps read off the tables above (# / The gap / Where it goes / Who is best placed to fill it): the missing counterargument on the thinner side, a study for the reason resting on argument alone, a yardstick or its first reading, and a criterion that fails. None of them requires agreeing with the page, and each links to the form it goes in.

## What the numbers are made of

The readout, deliberately placed after the arguments (`render_site.py:1165`; its lines are assembled at `render_site.py:777-881`). Each line is computed from the tables above, except the last:

- **Counting every reason until it is argued down**: the share on the heading badge, with its count of independent reasons for and against and the weight of the findings each way ([method](https://myklob.github.io/ideastockexchange/beliefs/method.html#tally), `tally.py`). No other number reads it.
- **What this rests on**, when the page declares a source.
- **Agree share of scored weight**, before the starting point and the load-bearing cap, and the cap if it applies.
- **Counting what has happened**, once a prediction on the page has an outcome recorded: a third reading that counts the observation first ([[Predictions]], [method](https://myklob.github.io/ideastockexchange/beliefs/method.html#outcome)). No other number reads it either.
- **The two parts of the truth score**: logical validity (the reasons alone) and verification (what has been checked against the world alone), grey where nothing stands behind them ([method](https://myklob.github.io/ideastockexchange/beliefs/method.html#parts)).
- **Importance**, **Confidence** with its two weakest parts ([[Confidence Stability Scores]]), and **Relied on** ([[ReasonRank]]).
- **Strongest reason for** and **against**, **What would move this most**, **Prediction with the most at stake**, the **Net expected value**, the **Kind of dispute** and **Coverage**.
- **Shares in this belief**: what a play-money share costs (the truth score, and the rest of the dollar). Money never moves the price.
- **Bottom line (typed by the author)**: the one sentence that is not computed, flagged when every row on the page scores 0.

The rules every table is ranked by, and what an unargued factor reads, are the first part of the guide page ([reading.html#ranked](https://myklob.github.io/ideastockexchange/beliefs/reading.html#ranked), built by [`reading.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/reading.py)); the readout's own part of the guide points there. When the readout prints a grey number, its one caption line says what grey means: "A grey number is a starting point nothing stands behind yet."

## Share this argument

The argument as plain text to paste into a reply wherever the question is being fought over, with both sides in it, and share links for Facebook, X, Reddit and email (`share_section`, `render_site.py:1229`). Belief pages only.

## Structural Checks

Faults the shape of the argument shows without reading a word of it (`checks_section`, `render_site.py:1247`; engine `integrity.py:162-244`): circular support, a page that assumes its own conclusion, the same page listed more than once, rows that may be the same point twice, resting only on authority or experience, evidence filed above the premise it bears on, costs and benefits given as single figures, nothing stated that would show it false, no criterion that fails, and nobody having argued the other side. Below those, reasons whose wording matches one of nine published fallacy patterns (`fallacy.py:22`), each with "It is" and "It is not" links that open a form on the flagged claim's own page. **None of these changes a score.** A flag is a question, not a verdict. The section appears only when something fires.

## Scoring Engine and Cite this page

Every value on the page computed at build time, as Quantity / Value / How (`engine_table`, `render_site.py:1382`): argument, evidence and prediction scores, the belief score, the positive and negative totals, the starting point and its weight, the argued and final truth score, the count-every-reason figures, ReasonRank, work value and completeness. It ends with the list of what an author typed on this kind of page, the citation, and a link to every number on the page as `p/<key>.json` ([[Data and Downloads]]).

**Cite this page** names the claim, the page key, its truth and confidence, and the git revision and date the numbers came from (`cite`, `render_site.py:1285`). The revision is what makes it quotable: rebuilding that revision reproduces the numbers exactly. A build with no revision says so instead.

## Contribute and Related Beliefs

**Contribute** opens with the one note on taking part (what a form does, the free account it needs, and a link to the guide for the rest; `take_part` in `render_site.py`), then the closing contact line: the maintainer, a link to open an issue for anything the Add links do not take, and the repository (`contribute_footer`). How the forms work is on [[Taking Part]].

**Related Beliefs** comes last: the other beliefs filed under the same topic, each with its truth score, this one listed unlinked, and the propose-a-belief form (`render_site.py:1181-1185`).

## Forms under every table

Each table above carries one link under it ("Add a reason to agree", "Add a finding") that opens a form as a popover, prefilled for that table, plus the take-part note under the Contribute heading at the foot. There are twenty-five such forms (`BELIEF_FORMS`, `render_site.py:2008`). See [[Taking Part]].

## The Next.js app (not published)

The app's belief route, `src/app/beliefs/[slug]/page.tsx`, renders its own sixteen-section layout and is not what the public site serves. Differences a reader of the rules doc will notice:

- It adds a **Contrast Class** (1b, rival options priced against each other), **Decision Leverage** (1c, which argument edge is worth settling next, `src/core/scoring/decision-leverage.ts`) and **Score History** (11c, every engine-computed movement of the score). The static site has none of the three.
- It has no What Would Change the Answer yet, because `src/core/scoring` has no sensitivity engine.
- Its Evidence Ledger carries a **Standing** column from a verification lifecycle the static site does not have.
- Every ranked table shows its top five rows with unscored rows last (`TABLE_TOP_LIMIT`, `src/features/belief-analysis/lib/ranking.ts:13`).
- It scores A / (A + D) over argument strengths, so an unargued reason does raise a score there. That counts volume the way the count-every-reason badge does, so the app and the site's heading now lead with the same kind of number; the site's truth score, the number pages pass up, still counts a reason only once it is argued (see [[Home]]).

## See also

[[Template: Belief Analysis]] is the blank template these pages follow. [[A Tour of the Site]] covers the rest of the site, and the [method page](https://myklob.github.io/ideastockexchange/beliefs/method.html) shows every rule computed on the current tables.
