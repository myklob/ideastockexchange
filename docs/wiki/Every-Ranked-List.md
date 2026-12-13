# Every Ranked List

Every list on the published site ranks something, and the site keeps one page, [lists.html](https://myklob.github.io/ideastockexchange/beliefs/lists.html), that says for each one what it shows, how it is worked out and why it is tracked. Every card on the home page and every column heading that ranks something links to its entry there. This wiki page mirrors that page, section for section, and adds for each list the page it lives on and the line of code that computes it, so a reader can check the words against the rule.

The text of every entry is one table in the code, `EXPLAIN` (`render_site.py:2781-2921`), rendered by `render_lists()` (`render_site.py:2936-2948`); the same three paragraphs appear at the top of each list's own page (`EXPLAIN_BLOCK`, `render_site.py:2934`). If the words on lists.html and the words here ever differ, lists.html is right, because it is generated from the same file as the lists.

Numbers quoted are from the build at revision `3eb69f1` (2026-11-28). Where a list rests on the owner's direction on scoring or on an open decision, that is said in its entry.

## Beliefs ranked by how well they are argued

### Highest belief scores

- **Lives at:** [best.html](https://myklob.github.io/ideastockexchange/beliefs/best.html), the home card of the same name; [lists.html#best](https://myklob.github.io/ideastockexchange/beliefs/lists.html#best).
- **Rule:** belief score is the weight of the rows for a belief minus the weight against it, where a row weighs `sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness` (`conformance.py:48-49`, rule 3; rule 5, `Belief score = POS - NEG`). Complete beliefs come before drafts; ties go to the belief with more scored rows, then the higher confidence (`best_beliefs()`, `render_site.py:2703-2708`). Only beliefs are listed, because a court record at 0.95 is a finding, not a developed position (the function's docstring).
- **Today:** the barring-members-of-Congress belief leads at +0.78 with 24 scored rows, truth 0.50. The truth is capped at 0.50 by its weakest load-bearing premise, which the page's lede says: "a well-argued belief can still read 0.50".
- **Why the words matter:** "listing twenty reasons nobody has argued moves a belief exactly as far as listing none." That is the `2 x Truth - 1` factor at work, and it is the rule the owner has asked to have compared against counting every reason (see "Where the two rules disagree").

### Short and strong beliefs

- **Lives at:** [short.html#beliefs](https://myklob.github.io/ideastockexchange/beliefs/short.html#beliefs); home card; [lists.html#short](https://myklob.github.io/ideastockexchange/beliefs/lists.html#short).
- **Rule:** take the top quarter of the best-beliefs list (at least three, `max(3, len(bs) // 4)`), keep those with a belief score above zero, order by the number of words in the belief's standalone wording, fewest first, and among equals keep the best-list order (`short_beliefs()`, `render_site.py:2741-2748`). The page shows up to 50 (`SHORT_SHOWN`, `render_site.py:2758`).
- **Today:** 52 qualify; "Pineapple belongs on pizza." leads at four words, belief score +0.13.

### Short reasons that carry weight

- **Lives at:** [short.html#reasons](https://myklob.github.io/ideastockexchange/beliefs/short.html#reasons); home card; [lists.html#shortreasons](https://myklob.github.io/ideastockexchange/beliefs/lists.html#shortreasons).
- **Rule:** every claim (not belief) whose ReasonRank share is at least the average page's share, `1 / (number of pages)`, ordered by word count, fewest first, then by rank (`short_reasons()`, `render_site.py:2750-2756`). Truth is left out of the bar and printed beside each row instead.
- **Today:** 788 clear the bar.

### Most argued over

- **Lives at:** [contested.html](https://myklob.github.io/ideastockexchange/beliefs/contested.html); home card; [lists.html#argued](https://myklob.github.io/ideastockexchange/beliefs/lists.html#argued).
- **Rule:** every reason beneath a belief, at every level, counted once (`reasons_beneath()`, `render_site.py:2622`; `contested()`, `render_site.py:2655-2658`). It measures how much has been argued, not how well. The home card adds one sentence of contrast when the most-argued belief is not the best: today the land-value-tax belief has the most reasons (44) and sits at number 229 of 245 on the best list, with a draft mark (`render_site.py:3076-3082`).
- **Today:** 244 of 245 beliefs have at least one reason.

### Hardest to resolve

- **Lives at:** [hardest.html](https://myklob.github.io/ideastockexchange/beliefs/hardest.html); home card; [lists.html#hardest](https://myklob.github.io/ideastockexchange/beliefs/lists.html#hardest).
- **Rule:** each belief with scored weight on both sides is classified from its own tables into one of four kinds. The three signals are the factual share (both sides have real weight in the evidence), the linkage share (most reasons argued beside the point) and the value gap (how differently the two sides rank the same values, the two rank columns being the only typed input). A kind is named when its signal leads both others by at least 0.1; otherwise the belief is a Mixed dispute (`render_site.py:262-266`). The list orders values conflict, mixed, linkage, factual (`HARDEST`, `render_site.py:2968`; `hardest()`, `render_site.py:2970-2973`), and lists.html says plainly that this order "is a judgment about which is hardest to settle, not a computed number."
- **Today:** 121 of 245 beliefs are classified; the rest need evidence on both sides and a ranking of values first.

## Claims ranked by how much rests on them

### Most relied on

- **Lives at:** [relied.html](https://myklob.github.io/ideastockexchange/beliefs/relied.html); home card; [lists.html#relied](https://myklob.github.io/ideastockexchange/beliefs/lists.html#relied).
- **Rule:** ReasonRank, a PageRank-style walk that starts at a belief, follows a row to its page in proportion to that row's linkage, importance and uniqueness, and restarts at a random belief 15% of the time (`DAMPING = 0.85`, `reasonrank.py:49`). The share is of the walker's time; all shares sum to 1. The home card prints each share as a multiple of the average page; the full page prints the share and shows the top 100 (`RELIED_SHOWN`, `render_site.py:2683`), saying the differences below that line are too small to rank usefully. Beliefs are excluded because the walk starts at them. Truth is deliberately not a factor, so a claim does not vanish from the list the moment it is argued false. See [[ReasonRank]].

### What to argue next

- **Lives at:** [next.html](https://myklob.github.io/ideastockexchange/beliefs/next.html); home card; [lists.html#next](https://myklob.github.io/ideastockexchange/beliefs/lists.html#next).
- **Rule:** work value is ReasonRank share times `(1 - confidence)` (`page_json()`, `render_site.py:4392`; `work_queue()`, `reasonrank.py:162-168`). The page shows 40 rows with each claim's share, truth, confidence, how many beliefs sit above it and its work value, and ends with how many claims sit beneath more than one belief. The 245 beliefs are left out "because 'argue the conclusion' is not a plan."

## Beliefs tested against the world

### Predictions coming due

- **Lives at:** [predictions.html](https://myklob.github.io/ideastockexchange/beliefs/predictions.html); home card; [lists.html#predictions](https://myklob.github.io/ideastockexchange/beliefs/lists.html#predictions).
- **Rule:** each prediction's deadline is read out of its words (a full date as written, a month or quarter to its last day, a year to 31 December) and compared with the date of the revision the site was built from, not the clock. Overdue first, then the next 90 days (`SOON = 90`, `predictions.py:20`), then later, with settled predictions listed apart. A prediction is settled once a finding about what happened is filed on its own page; it came true if that evidence lifts its truth to 0.55 or more, and did not if it drops it to 0.45 or less (`CAME_TRUE = 0.55`, `predictions.py:21`). Nobody types a verdict.
- **Today:** 372 predictions listed.

### Where counting every reason and the truth score disagree

- **Lives at:** [compare.html](https://myklob.github.io/ideastockexchange/beliefs/compare.html); [lists.html#compare](https://myklob.github.io/ideastockexchange/beliefs/lists.html#compare). No home card, and no earlier wiki draft named this page.
- **Rule:** every belief with a reason listed, ordered by the gap between its two strength numbers. The truth score counts a row as `(2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness`, so an unargued reason counts zero. The second rule, the owner's starting rule in [`tally.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/tally.py), counts a reason as `Truth x Linkage x Importance x Uniqueness` and a finding as that times `(1 + ESIW x ERQ x ERP/100)`, its uncapped evidence strength, and takes the share for from the same starting point the truth score uses (`tally.py:11-19`; `rule_gaps()`, `render_site.py:3719-3727`; `render_compare()`, `render_site.py:3730-3754`). The gap is the second minus the first. Under each belief the page prints its independent reasons for and against and the weight of its findings.
- **Today:** the truth score has moved 40 of 244 beliefs off an even split; the second rule moves many more, which is the point of the page.
- **Why it exists:** the owner's direction (CLAUDE.md, October 2026) is to publish a rule beside the current one and compare them on real pages rather than replace a rule unseen. This page is that comparison. Which rule should lead a page is open decision 1 in CLAUDE.md; the argued rule and its pinned test are unchanged until the two have been compared.

## The five views

Each view is a list page for one question, joined by one line at the top of every view and belief page (`VIEWS`, `render_site.py:3158-3159`). A view prints only what the belief page prints; `views.py` regroups factors and adds no rule (`views.py:8-9`). A number with nothing behind it prints grey; a number that does not exist prints blank, never a constant.

### Every page and its scores

- **Lives at:** [all.html](https://myklob.github.io/ideastockexchange/beliefs/all.html); [lists.html#scores](https://myklob.github.io/ideastockexchange/beliefs/lists.html#scores).
- **Rule:** one row per page, beliefs first (`render_all()`, `render_site.py:3214`). Logical validity is the truth rule run on the page's reasons alone from an even split; verification is the same rule on what has been checked against the world alone: the source the page rests on, its findings and its predictions (`truth_parts()`, `views.py:28-50`). The truth score runs over all of those together and is then capped by the weakest load-bearing part. Importance is the importance-page rule, the most valid interest at stake, on the interests a belief lists (`importance()`, `views.py:56`), blank until one is listed. A claim used as a reason shows its linkage and importance on each page it supports, up to three (`supports()`, `views.py:90`; `SUPPORTS_SHOWN = 3`, `render_site.py:3212`), because linkage and importance belong to a use of a claim, not to the claim.

### Costs and benefits

- **Lives at:** [costs.html](https://myklob.github.io/ideastockexchange/beliefs/costs.html); [lists.html#costs](https://myklob.github.io/ideastockexchange/beliefs/lists.html#costs).
- **Rule:** every cost and benefit is a claim with its own page; its likelihood is that page's truth score and its predicted value is the typed estimate times that likelihood, in the row's own unit. A row is filed under a category by the words of its unit against a published list (`RULES`, `views.py:113-145`: a currency is Money, deaths or lives are Lives, a unit that starts with hours or years is Time, and so on through Environment, Health, Freedom, Trust, Innovation, Security, Education, Government, Culture and sport); a unit the list does not know is Other, never guessed. Counts always add; predicted values add only within one unit, so a category priced in several units prints no total and says so (`category_totals()`, `views.py:207`). Do not "fix" a mixed column by converting; the conversion rate is a claim somebody has to argue.
- **Today:** 91 of 245 beliefs list a cost or benefit, 451 rows, 151 with an estimate. Every estimate is a point: `mag_low` and `mag_high` exist in the edge table and are empty, which is open decision 3 in CLAUDE.md.

### Investing

- **Lives at:** [invest.html](https://myklob.github.io/ideastockexchange/beliefs/invest.html); [lists.html#invest](https://myklob.github.io/ideastockexchange/beliefs/lists.html#invest).
- **Rule:** one share for a belief costs its truth score in play dollars, one share against costs one minus that (`price()`, `market.py:119-123`), so the two always cost one play dollar together and holding both gains nothing. Buying writes the amount and the price paid into the ledger `content/stakes.csv`; a holding is worth shares times today's price and any part can be sold back at the day's price. Every account starts with 10,000 play dollars (`START`, `market.py:58`). Money never moves the price; only the argument does.
- **Today:** nobody has invested; 40 of 245 beliefs have a price other than 0.50.

### Betting

- **Lives at:** [bets.html](https://myklob.github.io/ideastockexchange/beliefs/bets.html); [lists.html#bets](https://myklob.github.io/ideastockexchange/beliefs/lists.html#bets).
- **Rule:** every dated prediction can be bet on, for or against. All money on one prediction is one pool; when an outcome is recorded on the prediction's page (the same 0.55 and 0.45 lines the predictions page uses) the pool goes to the side that was right in proportion to stakes, and if nobody backed the right side every stake is returned (`payout_per_dollar()`, `market.py:220`). "The pool says" is the share of money on yes, printed only once the pool holds something; "the analysis says" is the truth score.
- **Today:** 372 predictions, no bets, so no odds are printed: "an empty pool says nothing."

### Conflict resolution and its parts

- **Lives at:** [resolve.html](https://myklob.github.io/ideastockexchange/beliefs/resolve.html) with [motives.html](https://myklob.github.io/ideastockexchange/beliefs/motives.html), [gain.html](https://myklob.github.io/ideastockexchange/beliefs/gain.html) and [factors.html](https://myklob.github.io/ideastockexchange/beliefs/factors.html); [lists.html#resolve](https://myklob.github.io/ideastockexchange/beliefs/lists.html#resolve), [#motives](https://myklob.github.io/ideastockexchange/beliefs/lists.html#motives), [#gain](https://myklob.github.io/ideastockexchange/beliefs/lists.html#gain), [#factors](https://myklob.github.io/ideastockexchange/beliefs/lists.html#factors).
- **All parts** (`render_resolve()`, `render_site.py:3497`): how far each belief has been worked through: interests listed for each side, shared interests and compromises proposed, the kind of dispute and how easy a settlement looks; beliefs with all three parts started come first. Today 19 of 245.
- **Who is for it, who is against it, and why** (`render_motives()`, `render_site.py:3378`): the people are read off each side's interest sentences and filed by party the way the stake list does; the primary interest on a side is the one with the highest validity times drives, each argued on its own page and reading 0.50 unargued (`primary_interest()`, `views.py:232`).
- **Where both sides could gain** (`render_gain()`, `render_site.py:3413`): shared interests and compromises are rows on the belief page; a compromise is a claim, so its number is its truth score. Ease of resolution is the best compromise's score times one minus the average score of the obstacles listed (0.50 when none) (`conflict()`, `views.py:263`).
- **What else decides whether it can be settled** (`render_factors()`, `render_site.py:3453`): kind of dispute, the value gap (the average difference between the two sides' typed ranks of each value), and counts of yardsticks, obstacles and biases.

## People and works

### Who has a stake

- **Lives at:** [interests.html](https://myklob.github.io/ideastockexchange/beliefs/interests.html); home card; [lists.html#stake](https://myklob.github.io/ideastockexchange/beliefs/lists.html#stake).
- **Rule:** every interest is written "who need what"; the group is read off the sentence (`STAKE`, `render_site.py:3809`) and filed under the party it names, a role it leads with, the role after "members of", or a nationality (`PARTIES`, `render_site.py:3817`; `party_of()`, `render_site.py:3874`). Groups rank by how many beliefs list one of their interests, then by how many interests; under each group, needs rank by how valid each is argued to be on its own page. Validity is settled by the mirror test (would the group accept the same need honored for its opponents?), never by who holds the need or how many of them there are. A group that is only "supporters" or "opponents" is a side, not a party, and is listed last (`GENERIC`, `render_site.py:3811`).
- **Today:** 204 groups. See [[Likely Interests of Those Who Agree and Disagree]].

### Best books, studies and reports, and its yardsticks

- **Lives at:** [media.html](https://myklob.github.io/ideastockexchange/beliefs/media.html); home card; [lists.html#works](https://myklob.github.io/ideastockexchange/beliefs/lists.html#works) with one entry per yardstick: [#works-accurate](https://myklob.github.io/ideastockexchange/beliefs/lists.html#works-accurate), [#works-important](https://myklob.github.io/ideastockexchange/beliefs/lists.html#works-important), [#works-made](https://myklob.github.io/ideastockexchange/beliefs/lists.html#works-made), [#works-entertaining](https://myklob.github.io/ideastockexchange/beliefs/lists.html#works-entertaining), [#works-cited](https://myklob.github.io/ideastockexchange/beliefs/lists.html#works-cited), [#works-proposed](https://myklob.github.io/ideastockexchange/beliefs/lists.html#works-proposed).
- **Rule:** every work cited on a belief page counts as one of the best until shown otherwise and is never removed. There is no single ranking: each kind of work (`KINDS_OF_WORK`, `render_site.py:3971`: books, studies, reports, articles, films) gets a short list under each yardstick that tells its works apart (`WORK_MEASURES`, `render_site.py:3976`; `render_media_index()`, `render_site.py:4178`). A yardstick on which every work ties is named and not ranked; a yardstick nobody can measure yet is named and left empty.
  - **Most accurate:** the truth of each belief the work is cited for, moved to a -1 to +1 scale and turned round when the work argues against the belief, averaged with each weighed by the work's Bears linkage (`work_accuracy()`, `render_site.py:4022`). Most works read 0.00 until the beliefs they back are argued.
  - **Most important:** the influence score from the work's own Influence Arguments table, by the ordinary truth rule, so 0.50 until argued.
  - **Best made:** the quality score from its Quality Arguments table, the same way; it says nothing about whether the message is true.
  - **Most entertaining:** nothing computes it; a reader proposes a measurement under the work's Objective Criteria, and until then the yardstick is named and empty.
  - **Most cited here:** a count of belief pages that list the work under Media Resources (`work_cites()`, `render_site.py:4007`).
  - **Yardsticks readers propose:** any criterion filed on a work's page, with the works that carry a reading for it (`work_criteria()`, `render_site.py:4040`).
- The home card shows the first yardstick that tells the cited works apart (`home_measure()`, `render_site.py:4162`). See [[Media]].

## What people say, kept apart from what stands up

### Votes vs the analysis

- **Lives at:** the home card only; [lists.html#votes](https://myklob.github.io/ideastockexchange/beliefs/lists.html#votes).
- **Rule:** one GitHub account, one vote, latest wins. Once three or more people have voted on a claim (`MIN_VOTERS = 3`, `render_site.py:2111`), the share that agree is compared with the truth score and the list is ordered by the size of the gap (`disagreement()`, `render_site.py:2120-2133`). Fewer votes show on the claim's own page but rank nothing. Votes never move a score.
- **Today:** no page has three votes, so the card is absent; the code leaves it off rather than showing an empty list.
- **Why it is tracked:** the owner's direction (CLAUDE.md): track what is popular separately from what stands up, and show the gap, because it says where people need more time with the argument. See [[Votes Are Shown, Never Scored]].

### Recently voted

- **Lives at:** the home card; [lists.html#voted](https://myklob.github.io/ideastockexchange/beliefs/lists.html#voted).
- **Rule:** every page anyone has voted on, newest vote first, with counts each way; it appears from the first vote (`recently_voted()`, `render_site.py:2100-2108`). Counts are printed as a share only once three people have voted, because one vote is always 100% or 0% (`vote_count_words()`, `render_site.py:2113-2118`).
- **Today:** two votes on the site, both on the home card.

### Topics

- **Lives at:** [topics.html](https://myklob.github.io/ideastockexchange/beliefs/topics.html), `t/<topic>.html`, the home shelf; [lists.html#topics](https://myklob.github.io/ideastockexchange/beliefs/lists.html#topics).
- **Rule:** each belief is filed under one topic. A topic page places every belief on three scales (which way it points, how strongly it is worded, how general or specific it is) and prints two metrics from the same rows its tables show: Evidence Depth, the findings listed under its beliefs and how many name a source type, and Controversy, the share of its beliefs with scored weight on both sides (`render_site.py:2323-2325`). The "Most argued" line at the top of the shelf orders topics by the reasons counted beneath their beliefs, the same count Most argued over uses, and never lists a topic and its parent together (`popular_topics()`, `render_site.py:2634`).
- **Today:** 104 topics in 14 categories, 89 with beliefs; the shelf leads with Sports, Government ethics, Military, Elections.

## Lists that are not here

- A list by votes, views or popularity: the site has none, on purpose. "Most relied on" is "the honest stand-in for 'popular'" because it counts what rests on a claim, not who likes it.
- A list by market price: the investing view prints the truth score as the price; there is no separate market-set price. If one is ever wanted, CLAUDE.md says to print it beside the truth score, not in its place.
- The Next.js app's `/leverage` work queue (Decision Leverage) and `/media` index are not published and are not on lists.html; see [[Home]] for where the app stands.

## Related pages

- [[A Tour of the Site]]: the pages these lists live on.
- [[Data and Downloads]]: the tables every list is computed from.
- [[ReasonRank]], [[Truth Score]], [[Votes Are Shown, Never Scored]], [[Likely Interests of Those Who Agree and Disagree]], [[Media]].
- [[Home]]
