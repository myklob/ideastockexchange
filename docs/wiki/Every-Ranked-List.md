# Every Ranked List

Every list on the published site ranks something, and the site keeps one page, [lists.html](https://myklob.github.io/ideastockexchange/beliefs/lists.html), that says for each one what it shows, how it is worked out and why it is tracked. Every card on the home page and every column heading that ranks something links to its entry there. This wiki page mirrors that page, section for section, and adds for each list the page it lives on and the function or constant in the code that computes it, so a reader can check the words against the rule.

The text of every entry is one table in the code, `EXPLAIN` in `render_site.py`, rendered by `render_lists()`. A list's own page does not repeat it: the page shows one line under its title (`deck()`) and, at its foot, short notes headed "About this list" that link back to its entry on lists.html (`about_list()`). Until December 2026 the three paragraphs also opened each list's own page. If the words on lists.html and the words here ever differ, lists.html is right, because it is generated from the same file as the lists.

Numbers quoted are from the build at revision `3eb69f1` (2026-11-28). Where a list rests on the owner's direction on scoring or on an open decision, that is said in its entry.

## Beliefs ranked by how well they are argued

### Highest scoring beliefs

- **Lives at:** [best.html](https://myklob.github.io/ideastockexchange/beliefs/best.html), the home card of the same name; [lists.html#best](https://myklob.github.io/ideastockexchange/beliefs/lists.html#best).
- **Rule:** Score is everything filed for a belief less everything filed against it, where a row adds `(Truth + Score) x Linkage x Importance x Uniqueness`, and a finding is multiplied again by 1 + its evidence strength, with no ceiling (`tally.py`). It is the number each belief's own page leads with, compared at the two decimals a page shows. Complete beliefs come before drafts; ties go to the belief more of the site rests on (`by_score()` in `render_site.py`, the one order for every list of beliefs, the Scores list and the topic pages included). Only beliefs are listed, because a court record at 0.95 is a finding, not a developed position (the docstring of `best_beliefs()`).
- **Today (2026-12-25):** "Tipping in American restaurants should be replaced by higher menu prices and higher wages." leads at +31.60, of which one review of 74 studies is worth +27.09, because evidence strength has no ceiling. The next is +7.47.
- **History:** until 2026-12-25 this list was "Highest belief scores" and ranked by the belief score, `POS - NEG` over `sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness`. A belief's page shows that number under Scoring Engine and leads with the Score, so one belief carried two numbers. On 41 of 332 beliefs they had opposite signs, and a belief whose page read -3.61 was seventh on the list.

### Short beliefs that test as true

- **Lives at:** [short.html#beliefs](https://myklob.github.io/ideastockexchange/beliefs/short.html#beliefs); home card; [lists.html#short](https://myklob.github.io/ideastockexchange/beliefs/lists.html#short).
- **Rule:** take the top quarter of the best-beliefs list (at least three, `max(3, len(bs) // 4)`), keep those whose own page shows a Score above zero and a truth score above 0.50 (`ahead()`), which takes a source somewhere beneath it, order by the number of words in the belief's standalone wording, fewest first, and among equals keep the best-list order (`short_beliefs()` in `render_site.py`). The page shows up to 50 (`SHORT_SHOWN` in `render_site.py`).
- **Today (2026-12-25):** 35 qualify; "Die Hard is a Christmas movie." leads at six words, Score +2.34.

### Short reasons that test as true and relevant

- **Lives at:** [short.html#reasons](https://myklob.github.io/ideastockexchange/beliefs/short.html#reasons); home card; [lists.html#shortreasons](https://myklob.github.io/ideastockexchange/beliefs/lists.html#shortreasons).
- **Rule:** every claim a page beneath a belief lists as a reason to agree or disagree (`is_reason()`), kept only while it is ahead on its own page: a Score above zero and a truth score above 0.50 (`ahead()`), which takes a source somewhere beneath it, both compared at the two decimals a page shows. Of those, the top quarter by Score (at least three), with every reason whose page shows the same Score as the last one in, ordered by word count, fewest first, then by Score (`short_reasons()` in `render_site.py`). Since January 2027 a reason also has to pass the relevance test before that cut: a Linkage above 0.50, at the two decimals a page shows, to a belief that lists a cost or benefit (`relevant_to()`), and the card and the list name that belief under the reason. On the home page this card reads the engagement bar off that belief and not off the reason's own page (`debate_clears()`). How much of the site rests on a reason is not part of the bar.
- **History:** until December 2026 this list was "Short reasons that carry weight": every claim with at least an average ReasonRank share, with truth left out of the bar. It led the home page with a reason whose own Score was -0.25, and the owner's objection was that the name called a weak argument strong. Where a claim sits in the tables no longer stands in for how well it is argued. Until January 2027 the two lists were "Short and strong beliefs" and "Short and strong reasons"; the owner's objection was that "strong" names no test ("We have to break things down into 'True (logically valid or verified), important (has substantial costs or benefits), or relevant to important beliefs if it is an argument'") and that a reason alone on the home page made no sense without its context.
- **On the home page:** no card lists a claim page (kind `claim`: a reason, a finding, a prediction or anything else filed under a belief that has a page of its own) whose Score is below zero, whatever the card ranks by (`argued_down()`, applied in `home_rows()`). A belief whose Score is below zero is left off the two cards that say their beliefs test as true or score highest, Short beliefs that test as true (`ahead()`) and Highest scoring beliefs (`behind()`), and can be on the others (Most argued over, Hardest to resolve, the vote cards), which say how much is argued, what kind of dispute it is or how people voted. The line at the foot of the home page says exactly that (`HOME_RULE`), and so does [lists.html#engagement](https://myklob.github.io/ideastockexchange/beliefs/lists.html#engagement). Every bar is compared at the two decimals a page shows, so a Score of -0.004, shown as +0.00, is not below zero. The full lists keep every page.

### Most argued over

- **Lives at:** [contested.html](https://myklob.github.io/ideastockexchange/beliefs/contested.html); home card; [lists.html#argued](https://myklob.github.io/ideastockexchange/beliefs/lists.html#argued).
- **Rule:** every reason beneath a belief, at every level, counted once (`reasons_beneath()` and `contested()` in `render_site.py`). It measures how much has been argued, not how well. The home card adds one sentence of contrast when the most-argued belief is not the best: today the land-value-tax belief has the most reasons (44) and sits at number 229 of 245 on the best list, with a draft mark (`render_index()` in `render_site.py`).
- **Today:** 244 of 245 beliefs have at least one reason.

### Scores that moved most

- **Lives at:** [moved.html](https://myklob.github.io/ideastockexchange/beliefs/moved.html); home card; [lists.html#moved](https://myklob.github.io/ideastockexchange/beliefs/lists.html#moved).
- **Rule:** a belief's Score at the end of the last day recorded less its Score at the end of the day 30 days before it, the furthest first whichever way it went (`moved_most()` in `render_site.py`, `between()` in `history.py`). Both Scores come from the record behind each page's Score History, which counts every day by the rule in force now. When that rule changes both are worked out again, and how far apart they are can change, and with it the order. A belief first recorded inside the 30 days is measured from the first Score recorded for it and says so. One whose Score reads the same on both days is not listed.
- **Each change opens** the Score History on the belief's own page, which names what moved it.

### What should happen

- **Lives at:** [should.html](https://myklob.github.io/ideastockexchange/beliefs/should.html); home card; [lists.html#should](https://myklob.github.io/ideastockexchange/beliefs/lists.html#should).
- **Rule:** the issues of `content/issues.csv`, the one with the most dollars bet on it first. The dollars are added up over the markets listed for the issue, as read from Polymarket on the day given in the file (`ranked()` in `issues.py`). A market with no figure shows none. Each issue links the page that argues what should be done, whose Score is counted like any other.
- **Below it:** the pages a market already asks about, with this site's Truth to set beside the market's price, and the predictions that did not come true.

### Hardest to resolve

- **Lives at:** [hardest.html](https://myklob.github.io/ideastockexchange/beliefs/hardest.html); home card; [lists.html#hardest](https://myklob.github.io/ideastockexchange/beliefs/lists.html#hardest).
- **Rule:** each belief with scored weight on both sides is classified from its own tables into one of four kinds. The three signals are the factual share (both sides have real weight in the evidence), the linkage share (most reasons argued beside the point) and the value gap (how differently the two sides rank the same values, the two rank columns being the only typed input). A kind is named when its signal leads both others by at least 0.1; otherwise the belief is a Mixed dispute (`Corpus.stats()` in `render_site.py`). The list orders values conflict, mixed, linkage, factual (`HARDEST` and `hardest()` in `render_site.py`), and lists.html says plainly that this order "is a judgment about which is hardest to settle, not a computed number."
- **Today:** 121 of 245 beliefs are classified; the rest need evidence on both sides and a ranking of values first.

## Claims ranked by how much rests on them

### Most relied on

- **Lives at:** [relied.html](https://myklob.github.io/ideastockexchange/beliefs/relied.html); home card; [lists.html#relied](https://myklob.github.io/ideastockexchange/beliefs/lists.html#relied).
- **Rule:** ReasonRank, a PageRank-style walk that starts at a belief, follows a row to its page in proportion to that row's linkage, importance and uniqueness, and restarts at a random belief 15% of the time (`DAMPING = 0.85` in `reasonrank.py`). The share is of the walker's time; all shares sum to 1. The home card prints each share as a multiple of the average page; the full page prints the share and shows the top 100 (`RELIED_SHOWN` in `render_site.py`), saying the differences below that line are too small to rank usefully. Beliefs are excluded because the walk starts at them. Truth is deliberately not a factor in the ranking, so the full list keeps a claim that is argued false. The home card is narrower: it takes the first claims of this order that clear the engagement bar and leaves out a claim page whose Score is below zero ([lists.html#engagement](https://myklob.github.io/ideastockexchange/beliefs/lists.html#engagement)). See [[ReasonRank]].

### Claims and objections that clash

- **Lives at:** [clash.html](https://myklob.github.io/ideastockexchange/beliefs/clash.html); [lists.html#clash](https://myklob.github.io/ideastockexchange/beliefs/lists.html#clash).
- **Rule:** every reason or finding filed against a belief or claim where both have a truth score of 0.60 or more and the two truth scores and the linkage between them add up to more than 2, the largest sum first (`clashes()` in `integrity.py`). A claim, an objection to it and "this objection defeats the claim" cannot all be true. An objection can bear on a claim without defeating it, so a pair is a question to argue. It moves no score, and the claim's own page names its strongest pair under Structural Checks.

### Argued on one side only

- **Lives at:** [onesided.html](https://myklob.github.io/ideastockexchange/beliefs/onesided.html); [lists.html#onesided](https://myklob.github.io/ideastockexchange/beliefs/lists.html#onesided).
- **Rule:** every belief with a reason, finding or prediction on one side and none on the other, the Score furthest from zero first (`onesided_rows()` in `render_site.py`). A Score weighs what has been filed, so these are the beliefs most likely to be priced too high or too low. Each line links the way to add to the empty side and to buy shares on it. It moves no score.

### What to argue next

- **Lives at:** [next.html](https://myklob.github.io/ideastockexchange/beliefs/next.html); home card; [lists.html#next](https://myklob.github.io/ideastockexchange/beliefs/lists.html#next).
- **Rule:** work value is ReasonRank share times `(1 - confidence)` (`page_json()` in `render_site.py`; `work_queue()` in `reasonrank.py`). The page shows 40 rows with each claim's share, truth, confidence, how many beliefs sit above it and its work value, and ends with how many claims sit beneath more than one belief. The 245 beliefs are left out "because 'argue the conclusion' is not a plan."

## Beliefs tested against the world

### Predictions

- **Lives at:** [predictions.html](https://myklob.github.io/ideastockexchange/beliefs/predictions.html); home card; [lists.html#predictions](https://myklob.github.io/ideastockexchange/beliefs/lists.html#predictions).
- **Rule:** each prediction's deadline is read out of its words (a full date as written, a month or quarter to its last day, a year to 31 December) and compared with the date of the revision the site was built from, not the clock. Overdue first, then the next 90 days (`SOON = 90` in `predictions.py`), then later, with settled predictions listed apart. A prediction is settled once a report of what happened is filed on its own page; it came true if what is recorded weighs 0.50 or more toward it happened, and did not if it weighs 0.50 or more toward it did not (`SETTLED_AT = 0.50` in `predictions.py`). Nobody types a verdict.
- **Today:** 372 predictions listed.

### Where counting every reason and the truth score disagree

- **Lives at:** [compare.html](https://myklob.github.io/ideastockexchange/beliefs/compare.html); [lists.html#compare](https://myklob.github.io/ideastockexchange/beliefs/lists.html#compare). No home card, and no earlier wiki draft named this page.
- **Rule:** every belief with a reason listed, ordered by the gap between its two strength numbers. The truth score counts a row as `(2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness`, so an unargued reason counts zero. The second rule, the owner's starting rule in [`tally.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/tally.py), counts a reason as `(Truth + Argument score) x Linkage x Importance x Uniqueness` and a finding as that times `(1 + ESIW x ERQ x ERP/100)`, its uncapped evidence strength, and takes the share for from the same starting point the truth score uses (the docstring of `tally.py`; `rule_gaps()` and `render_compare()` in `render_site.py`). The gap is the second minus the first. Under each belief the page prints its independent reasons for and against and the weight of its findings. The last column is what the simplified form of [the rule Reason Tracker publishes](https://reasontracker.com/a-formula-you-can-inspect/) makes of the same entries, an average of the reasons from -1.00 to +1.00 in which a reason argued below 0 counts for the other side ([`reason_tracker.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/reason_tracker.py)); no score reads it.
- **Today:** the truth score has moved 40 of 244 beliefs off an even split; the second rule moves many more, which is the point of the page.
- **Why it exists:** the owner's direction (CLAUDE.md, October 2026) is to publish a rule beside the current one and compare them on real pages rather than replace a rule unseen. This page is that comparison. It settled which rule leads a page: since December 2026 the count-every-reason rule does, as the Score, a signed sum (this page keeps the share so the two can be read on one scale). The argued rule and its pinned test are unchanged, and the truth score is still what a page passes up to its parents.

## The five views

Each view is a list page for one question, headed by the word its link uses and joined to the others by one line of links at its top (`VIEWS` and `view_nav()` in `render_site.py`); a belief page's line goes to the parts of that page instead (`BELIEF_PARTS`). A view prints only what the belief page prints; `views.py` regroups factors and adds no rule (the docstring of `views.py`). A number with nothing behind it prints grey; a number that does not exist prints blank, never a constant.

### Scores

- **Lives at:** [all.html](https://myklob.github.io/ideastockexchange/beliefs/all.html); [lists.html#scores](https://myklob.github.io/ideastockexchange/beliefs/lists.html#scores).
- **Rule:** one row per page, beliefs first (`render_all()` in `render_site.py`). Logical validity is the truth rule run on the page's reasons alone, held down by a weaker load-bearing premise that has been argued or sourced; verification is the same rule on what has been checked against the world alone: the source the page rests on, its findings and its predictions. The truth score is the average of the two, each weighted by what stands behind it, so it always lies between them (`truth_parts()` in `score_reference.py`). Importance is the importance-page rule, the most valid interest at stake, on the interests a belief lists (`importance()` in `views.py`), blank until one is listed. A claim used as a reason shows its linkage and importance on each page it supports, up to three (`supports()` in `views.py`; `SUPPORTS_SHOWN = 3` in `render_site.py`), because linkage and importance belong to a use of a claim, not to the claim.

### Costs and benefits

- **Lives at:** [costs.html](https://myklob.github.io/ideastockexchange/beliefs/costs.html); [lists.html#costs](https://myklob.github.io/ideastockexchange/beliefs/lists.html#costs).
- **Rule:** every cost and benefit is a claim with its own page; its likelihood is that page's truth score and its predicted value is the typed estimate times that likelihood, in the row's own unit. A row is filed under a category by the words of its unit against a published list (`RULES` in `views.py`: a currency is Money, deaths or lives are Lives, a unit that starts with hours or years is Time, and so on through Environment, Health, Freedom, Trust, Innovation, Security, Education, Government, Culture and sport); a unit the list does not know is Other, never guessed. Counts always add; predicted values add only within one unit, so a category priced in several units prints no total and says so (`category_totals()` in `views.py`), and a net needs an estimate on both sides. Do not "fix" a mixed column by converting; the conversion rate is a claim somebody has to argue.
- **Today** (25 December 2026): 101 of 332 beliefs list a cost or benefit, 486 rows, 162 with an estimate. Two estimates carry a low and a high end (`mag_low`, `mag_high`); a range is filled only where a row's own sentence states one, and every other estimate is a single figure.

### Investing

- **Lives at:** [invest.html](https://myklob.github.io/ideastockexchange/beliefs/invest.html); [lists.html#invest](https://myklob.github.io/ideastockexchange/beliefs/lists.html#invest).
- **Rule:** one share for a belief costs its truth score in play dollars, one share against costs one minus that (`price()` in `market.py`), so the two always cost one play dollar together and holding both gains nothing. Buying writes the amount and the price paid into the ledger `content/stakes.csv`; a holding is worth shares times today's price and any part can be sold back at the day's price. Every account starts with 10,000 play dollars (`START` in `market.py`). Money never moves the price; only the argument does.
- **Today:** nobody has invested; 40 of 245 beliefs have a price other than 0.50.

### Betting

- **Lives at:** [bets.html](https://myklob.github.io/ideastockexchange/beliefs/bets.html); [lists.html#bets](https://myklob.github.io/ideastockexchange/beliefs/lists.html#bets).
- **Rule:** every prediction can be bet on, for or against. All money on one prediction is one pool; when an outcome is recorded on the prediction's page (read as the predictions page reads it: what the recorded results weigh together, 0.50 or more one way) the pool goes to the side that was right in proportion to stakes, and if nobody backed the right side every stake is returned (`payout_per_dollar()` in `market.py`). "The pool says" is the share of money on yes, printed only once the pool holds something; "the analysis says" is the truth score.
- **Today:** 372 predictions, no bets, so no odds are printed: "an empty pool says nothing."

### Conflict resolution, and its three parts

- **Lives at:** [resolve.html](https://myklob.github.io/ideastockexchange/beliefs/resolve.html), headed Conflict resolution, with its three parts, each headed by the word its link uses: [motives.html](https://myklob.github.io/ideastockexchange/beliefs/motives.html), [gain.html](https://myklob.github.io/ideastockexchange/beliefs/gain.html) and [factors.html](https://myklob.github.io/ideastockexchange/beliefs/factors.html); [lists.html#resolve](https://myklob.github.io/ideastockexchange/beliefs/lists.html#resolve), [#motives](https://myklob.github.io/ideastockexchange/beliefs/lists.html#motives), [#gain](https://myklob.github.io/ideastockexchange/beliefs/lists.html#gain), [#factors](https://myklob.github.io/ideastockexchange/beliefs/lists.html#factors).
- **Conflict resolution** (`render_resolve()` in `render_site.py`): how far each belief has been worked through in the three parts below (interests listed for each side, shared interests and compromises proposed, the kind of dispute) and how easy a settlement looks; beliefs with all three parts started come first. Today 19 of 245.
- **Interests** (`render_motives()` in `render_site.py`): who is for it, who is against it, and why. The people are read off each side's interest sentences and filed by party the way the stake list does; the primary interest on a side is the one with the highest validity times drives, each argued on its own page and reading 0.50 unargued (`primary_interest()` in `views.py`).
- **Mutual gain** (`render_gain()` in `render_site.py`): where both sides could gain. Shared interests and compromises are rows on the belief page; a compromise is a claim, so its number is its truth score. Ease of resolution is the best compromise's score times one minus the average score of the obstacles listed (0.50 when none) (`conflict()` in `views.py`).
- **Other factors** (`render_factors()` in `render_site.py`): what else decides whether it can be settled: kind of dispute, the value gap (the average difference between the two sides' typed ranks of each value), and counts of yardsticks, obstacles and biases.

## People and works

### Who has a stake

- **Lives at:** [interests.html](https://myklob.github.io/ideastockexchange/beliefs/interests.html); home card; [lists.html#stake](https://myklob.github.io/ideastockexchange/beliefs/lists.html#stake).
- **Rule:** every interest is written "who want what"; the group is read off the sentence (`STAKE` in `render_site.py`) and filed under the party it names, a role it leads with, the role after "members of", or a nationality (`PARTIES` and `party_of()` in `render_site.py`). Groups rank by how many beliefs list one of their interests, then by how many interests; under each group, interests rank by how valid each is argued to be on its own page. Validity is settled by the mirror test (would the group accept the same interest honored for its opponents?), never by who holds the interest or how many of them there are. A group that is only "supporters" or "opponents" is a side, not a party, and is listed last (`GENERIC` in `render_site.py`).
- **Today:** 204 groups. See [[Likely Interests of Those Who Agree and Disagree]].

### Best books, studies and reports, and its yardsticks

- **Lives at:** [media.html](https://myklob.github.io/ideastockexchange/beliefs/media.html); home card; [lists.html#works](https://myklob.github.io/ideastockexchange/beliefs/lists.html#works) with one entry per yardstick: [#works-accurate](https://myklob.github.io/ideastockexchange/beliefs/lists.html#works-accurate), [#works-important](https://myklob.github.io/ideastockexchange/beliefs/lists.html#works-important), [#works-made](https://myklob.github.io/ideastockexchange/beliefs/lists.html#works-made), [#works-entertaining](https://myklob.github.io/ideastockexchange/beliefs/lists.html#works-entertaining), [#works-cited](https://myklob.github.io/ideastockexchange/beliefs/lists.html#works-cited), [#works-proposed](https://myklob.github.io/ideastockexchange/beliefs/lists.html#works-proposed).
- **Rule:** every work cited on a belief page counts as one of the best until shown otherwise and is never removed. There is no single ranking: each kind of work (`KINDS_OF_WORK` in `render_site.py`: books, studies, reports, articles, films) gets a short list under each yardstick that tells its works apart (`WORK_MEASURES` and `render_media_index()` in `render_site.py`). A yardstick on which every work ties is named and not ranked; a yardstick nobody can measure yet is named and left empty.
  - **Most accurate:** the truth of each belief the work is cited for, moved to a -1 to +1 scale and turned round when the work argues against the belief, averaged with each weighed by the work's linkage (`work_accuracy()` in `render_site.py`). Most works read 0.00 until the beliefs they back are argued.
  - **Most influential:** the influence score from the work's own Influence Arguments table, by the ordinary truth rule, so 0.50 until argued.
  - **Best made:** the quality score from its Quality Arguments table, the same way; it says nothing about whether the message is true.
  - **Most entertaining:** nothing computes it; a reader proposes a measurement under the work's Objective Criteria, and until then the yardstick is named and empty.
  - **Most cited here:** a count of belief pages that list the work under Media Resources (`work_cites()` in `render_site.py`).
  - **Yardsticks readers propose:** any criterion filed on a work's page, with the works that carry a reading for it (`work_criteria()` in `render_site.py`).
- The home card lists works of every kind together and only works over the engagement bar, under the first yardstick of the work itself that puts one of those works above the rest: Most influential or Best made once one is argued above 0.50 on its own page, where every work starts, or Most cited here when they are cited by different numbers of beliefs (`OF_THE_WORK`, `home_measure()` and `home_works()` in `render_site.py`). While nothing separates the works it lists, because none stands above the rest or because they share first place, the card lists them by title with no number (`share_first()`). A yardstick that only argues works down ranks no card: with nearly every work at 0.50 and five at 0.49 the card had listed three works tied first. It never ranks by Most accurate. That number is turned round for a work filed against a belief, so it shows a sound study below zero when the belief it is filed against reads as true, and a card whose title says best once listed one at -0.35. The card leaves out a work that the arguments on its own page have moved below 0.50 under Most influential or Best made, whatever the card ranks by, compared at the two decimals a page shows (`stands_as_best()`); media.html keeps every work. See [[Media]].

## What people say, kept apart from what stands up

### Votes vs the analysis

- **Lives at:** the home card only; [lists.html#votes](https://myklob.github.io/ideastockexchange/beliefs/lists.html#votes).
- **Rule:** one GitHub account, one vote, latest wins. Once three or more people have voted on a claim (`MIN_VOTERS = 3` in `render_site.py`), the share that agree is compared with the truth score and the list is ordered by the size of the gap (`disagreement()` in `render_site.py`). Fewer votes show on the claim's own page but rank nothing. Votes never move a score.
- **Today:** no page has three votes, so the card is absent; the code leaves it off rather than showing an empty list.
- **Why it is tracked:** the owner's direction (CLAUDE.md): track what is popular separately from what stands up, and show the gap, because it says where people need more time with the argument. See [[Votes Are Shown, Never Scored]].

### Recently voted

- **Lives at:** the home card; [lists.html#voted](https://myklob.github.io/ideastockexchange/beliefs/lists.html#voted).
- **Rule:** every page anyone has voted on, newest vote first, with counts each way; it appears from the first vote (`recently_voted()` in `render_site.py`). Counts are printed as a share only once three people have voted, because one vote is always 100% or 0% (`vote_count_words()` in `render_site.py`).
- **Today:** two votes on the site, both on the home card.

### Topics

- **Lives at:** [topics.html](https://myklob.github.io/ideastockexchange/beliefs/topics.html), `t/<topic>.html`, the home shelf; [lists.html#topics](https://myklob.github.io/ideastockexchange/beliefs/lists.html#topics).
- **Rule:** each belief is filed under one topic. A topic page places every belief on three scales (which way it points, how strongly it is worded, how general or specific it is) and prints two metrics from the same rows its tables show: Evidence Depth, the findings listed under its beliefs and how many name a source type, and Controversy, the share of its beliefs with scored weight on both sides (`render_topic()` in `render_site.py`). The "Most argued" line at the top of the shelf orders topics by the reasons counted beneath their beliefs, the same count Most argued over uses, and never lists a topic and its parent together (`popular_topics()` in `render_site.py`).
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
