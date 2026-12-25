# Predictions

A belief that predicts something checkable can be caught out, and catching it out is the best test of whether the arguments behind it were any good. Every belief page on the Idea Stock Exchange has a place to say what the world should show if the belief is true and what it should show if it is false, each with a date and a way to check. The site then holds every belief to those dates on one page: [Predictions and how they turned out](https://myklob.github.io/ideastockexchange/beliefs/predictions.html).

**Which engine.** This page describes the **published site**, built by [`tools/static-site/`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/README.md). The tracker is [`predictions.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/predictions.py), the reading of recorded outcomes is [`outcome.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/outcome.py), and the page is `render_predictions` in `render_site.py:3961`.

## Where a prediction is written

On a belief page, the **Testable Predictions** section ([example](https://myklob.github.io/ideastockexchange/beliefs/p/barring-members-congress-president.html#predictions)) has two tables: **Follows if the belief is true** and **Follows if the belief is false**. Each prediction is a claim with a page of its own, and under it the page prints "By when, and how it is checked", or "No deadline or method stated yet." (`render_site.py:944`).

A deadline is written in words, in the form "By *when*; checked against *how*", for example "November 30, 2026, settled against the Associated Press race calls."

## How a prediction counts toward the belief's truth score

A prediction row counts by the same rule as every other row:

> sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness

Truth is the prediction's own page. While nothing is filed there it sits at 0.50, so the row contributes exactly nothing to the truth score.

The **At stake** figure, at the end of the line of figures under each prediction, says what a pending prediction would add once it is settled: Conf x Link x Imp x Uniq x (1 - |2 x Truth - 1|) (`render_site.py:960`). The line under the tables gives the prediction contribution, the points at stake, and the share of predictions that are dated and have a linkage reading of 0.50 or more. The belief page's readout names the **Prediction with the most at stake**.

## The track record page

[predictions.html](https://myklob.github.io/ideastockexchange/beliefs/predictions.html) lists every prediction on every belief in five groups (`tracker`, `predictions.py:111`; `render_site.py:3999-4005`):

| Group | What is in it | Columns |
|---|---|---|
| [Overdue](https://myklob.github.io/ideastockexchange/beliefs/predictions.html#overdue) | The date has passed and no outcome is recorded. "These are the most useful forms on the site to fill in." | Due, Record it |
| [Coming due in the next 90 days](https://myklob.github.io/ideastockexchange/beliefs/predictions.html#soon) | Due within ninety days (`SOON = 90`, `predictions.py:23`). | Due, Record it |
| [Settled](https://myklob.github.io/ideastockexchange/beliefs/predictions.html#resolved) | A report of what happened is recorded on the prediction's page. | Outcome, Truth |
| [Later](https://myklob.github.io/ideastockexchange/beliefs/predictions.html#later) | Due after the next three months, soonest first. | Due, Record it |
| [No date yet](https://myklob.github.io/ideastockexchange/beliefs/predictions.html#undated) | No date could be read. "Adding a date is a contribution in itself." | Record it |

Under each prediction the page names the belief it sits on and which way it follows. On the build of 2026-12-04 the page listed 372 predictions: 4 overdue, 23 coming due, 5 settled, 296 later and 44 with no date.

The home page carries a **Predictions coming due** card (overdue first) linking here (`render_site.py:3303-3309`), and [[Every Ranked List]] explains it among the other rankings.

## What "today" means

"Today" is the date of the git revision the site was built from, not the clock (`today_of`, `predictions.py:104`). Two builds of the same revision therefore sort every prediction the same way, which is what lets a published page be reproduced exactly. A copy that is not a git checkout falls back to the clock.

## How the deadline is read

`due_date` (`predictions.py:45`) reads the latest date the words allow:

- a full date as written ("November 30, 2026");
- a month or a quarter to its last day ("June 2027" is 30 June 2027; "Q3 2027" is 30 September 2027);
- "the end of" a year, or a bare year, to 31 December.

The date is read from the clause before the first semicolon, and from the whole text only when that clause names none. A date in parentheses, or one that follows "as of", "as at", "checked" or "after", usually says when the words were written or when a source was looked at, so it is passed over when the clause names a later year: "The 2034 final (dates not yet set as of October 2026)" falls due in 2034. A date that "after", "since", "from" or "following" leads into opens a window rather than closing one. A clause saying the prediction can be checked "now", "already", "currently" or "today" falls due on the build date. Text that names no year has no date, and the prediction goes under No date yet. `test_predictions.py` pins each of these readings.

## How an outcome is recorded

Nobody types in a verdict. Each prediction on the tracker has two links, **It happened** and **It did not** (`outcome_urls`, `render_site.py:3951`). Each opens the ordinary contribution form on GitHub, prefilled as a particular kind of post: **a report that a prediction came true** (`test.came-true`) or **a report that a prediction did not come true** (`test.came-false`). Intake files it as a finding on the prediction's own page, supporting or weakening it, with its source ([[What a Post Can Be]]).

Only a finding posted as one of those two kinds counts as a record of what happened. Any other finding on a prediction's page is evidence about whether it *will* happen, a forecast of the forecast, and does not settle anything (`outcome.py:30-31`, `predictions.py:123`).

Once a record is filed:

1. **The prediction is settled** and moves to the Settled group. Under it the tracker says how much the record weighs ("What is recorded weighs 0.30 toward it happened"), that records both ways cancel, or that it weighs nothing yet because its finding names no kind of source.
2. **Its outcome reads** (`SETTLED_AT = 0.50` in `predictions.py`): **came true** when what is recorded weighs 0.50 or more toward it happened, **did not** when it weighs 0.50 or more toward it did not, and **recorded, still unclear** in between. What is recorded is the strongest report that it happened less the strongest that it did not (`outcome.settled`), so a forecast filed on the page before the event never counts as what happened. Until December 2026 the words were read from the page's truth score (0.55 or more, 0.45 or less), under which a certified result could be hidden by one sourced forecast. Under the outcome the page says what that means for the belief (`record`, `predictions.py:141`): a prediction that follows if the belief is true and came true **supports the belief**; one that follows if the belief is false and came true **undercuts the belief**, and the reverse when it did not.
3. **The truth score counts the record as one more finding**, through the same gates as any other: where it starts depends on what kind of source it is ([[Evidence Verification Score (EVS)]]), and it reaches the belief through the row the prediction always sat on.

On the build of 2026-12-04 all five settled predictions read "recorded, still unclear". Each record weighs 0.30, the weight of a news report, which is short of the 0.50 either word takes; an official record weighs 0.90.

## Counting what has happened (a reading beside the truth score)

The truth score is slow to register an outcome. Under its rule, a single news report passes about (2 x 0.65 - 1) x confidence 0.10 x importance 0.50 = 0.015 to the prediction, and less than that to the belief, while every poll and forecast filed before the event still counts in full. So an election that has been held leaves the page that forecast it where the polls left it (`outcome.py:6-9`).

`outcome.py` prints a separate reading once a belief has any recorded outcome, **Counting what has happened**, in the belief page's readout (`render_site.py:792-821`). It follows the rule probability gives: once what a belief predicted has been observed, the observation is counted first, and evidence that only forecast the answer adds nothing to the part the observation settles (`outcome.py:11-28`):

- a record weighs max(0, 2 x Truth - 1) x Linkage, read from the record's own page and its row: a news report starts at 0.30 and an official record at 0.90, lower once argued down, higher once corroborated;
- for each prediction, the strongest record each way;
- **toward** the belief is the strongest, over the page's predictions, of Linkage x "happened" for one that follows if the belief is true and Linkage x "did not" for one that follows if it is false; **against** is the same with the cases swapped;
- records that disagree cancel as far as the weaker goes;
- the part left unsettled keeps the ordinary truth score.

A record argued false weighs zero rather than counting the other way, and two records of one event count once, at the stronger. The method page explains it and states its two limits at [method.html#outcome](https://myklob.github.io/ideastockexchange/beliefs/method.html#outcome): an unargued prediction linkage reads 1, so a prediction that came true counts as if nothing else could have produced it until its linkage page is argued down; and one linkage discounts both directions.

**This reading moves no other number.** No truth score, confidence, ranking or tally reads it; it is printed so the readings can be compared on real pages, which is the owner's standing direction on scoring rules. `test_outcome.py::test_it_moves_no_other_number_on_any_page` pins that, and the tracker reads only whether a record exists.

## Betting on a prediction (play money)

Every dated prediction can also carry a play-money pool on [bets.html](https://myklob.github.io/ideastockexchange/beliefs/bets.html): "Bet that it: happens · does not". When an outcome is recorded the whole pool goes to the side that was right, split by what each person put in, and if nobody backed the right side every stake is returned (`market.py:26-33`). Every account starts with 10,000 play dollars (`market.py:58`). The money is shown beside what the analysis says and never feeds it: no score reads the ledger (`test_market.py::test_no_scorer_reads_the_ledger`). See [[Taking Part]].

## Where this lives

`tools/static-site/predictions.py` (the tracker and the deadline reader), `outcome.py` (the outcome reading), `render_site.py:3961` (the page), `test_predictions.py` and `test_outcome.py`. The section on a belief page is described on [[Reading a Belief Page]].
