# Games and Gamification

A game gives people a reason to come back. It also gives them a reason to cheat, and on a site that scores arguments the cheapest way to cheat is to move the score. So every game here is built like a scoreboard at a ball park: it shows what happened on the field, and nobody wins the game by climbing up and changing the numbers.

This page lists every way the project turns an argument into a game, with each rule as the code has it. They all share one: **scores go out to the games, and no scorer reads any game or market number.**

| Game | What you do | What decides it | Code | Published? |
|---|---|---|---|---|
| **War of ideas** | Take a side on a belief and argue for it | How far its Score has moved since the war began | [`wars.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/wars.py), [`site_api.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/site_api.py) | Yes |
| **Shares** | Buy a claim you think is underrated, or its opposite | Where its truth score goes | [`market.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/market.py) | Yes |
| **Bet on a prediction** | Say whether it will come true | What happens | `market.py` | Yes |
| **Bet on a Score** | Say whether a Score will be higher or lower on a set day | The Score written down for that day | `market.py`, [`marks.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/marks.py) | Yes |
| **Market questions** | Carry a prediction to Kalshi or Polymarket | Those exchanges, by their own rules | [`exchanges.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/exchanges.py) | Yes |
| **Battlefield of Ideas** | Watch two beliefs on one topic face off | The higher overall power | [`battlefield.ts`](https://github.com/myklob/ideastockexchange/blob/master/src/lib/battlefield.ts) | No |
| **Idea Arena** | Drive a belief around as a tank | Your aim, and the belief you picked | [`arena-tank.ts`](https://github.com/myklob/ideastockexchange/blob/master/src/lib/arena-tank.ts) | No |

"Published" means it is on the site at [myklob.github.io/ideastockexchange/beliefs](https://myklob.github.io/ideastockexchange/beliefs/index.html). The last two are in the older app, which is not ([[The Unpublished App]]). On 24 December 2026 nobody had started a war or placed a stake: the tables that would hold them, `wars.csv` and `stakes.csv`, are written by the first one and did not exist yet.

## The rule they all share

The wall between the games and the scores is a set of tests, so taking it down breaks the build.

| Game | What the test checks | Test |
|---|---|---|
| Wars | No scoring module imports the wars, names their table or names a Player strength. The site built with nine wars and with none has the same truth score, Score, confidence and rank on every page. | [`test_wars.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/test_wars.py): `test_no_scorer_reads_the_wars_or_the_files_a_game_reads`, `test_no_war_moves_any_number` |
| Shares and bets | No scoring module imports the market or names its ledger or its record of Scores. No stake moves any score. | [`test_market.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/test_market.py): `test_no_scorer_reads_the_ledger`, `test_no_stake_moves_any_score` |
| Kalshi and Polymarket | No scoring module reads a linked market. `exchanges.py` contains nothing that could fetch a price. | [`test_exchanges.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/test_exchanges.py): `test_no_scorer_reads_the_linked_markets_or_the_questions`, `test_no_linked_market_moves_any_number` |
| Battlefield and Arena | No scoring module in the app names a game module, and no game file writes a belief, an argument, a piece of evidence or a vote. | [`games-firewall.test.ts`](https://github.com/myklob/ideastockexchange/blob/master/tests/unit/lib/games-firewall.test.ts) |

One thing this does not say: a war is fought by posting reasons, and a reason moves a Score whether or not a war is on. It is the war's own numbers that nothing reads.

## Wars of ideas

Pick a belief. Write down its Score today. Two sides start level, and from then on the only weapon is a better argument.

- **What it is over.** One belief or claim page. The link is among that page's numbers.
- **The start.** Both sides get a **Player strength** of 1,000 (`BASE`), whatever the Score is that day. A belief that was already well argued gives no head start.
- **The rule.** The side for the belief gains 100 (`PER_POINT`) for each point the Score rises and loses 100 for each point it falls. The side against gets the opposite. Neither goes below 0 (`FLOOR`).
- **Rounding.** Scores are compared at the two decimals a page shows, so a strength is always a whole number. A move nobody can see on the page is no move.
- **A change in the rule.** When the way a Score is counted changes, every Score can move with nobody having filed anything. How far the change moved the page's Score is left out of the war's Change and shown on its page as Rule change (`recount.py`).
- **The end.** A war may have a last day. Once that day is over, a daily job writes down the Score the page had, and the war reads that number from then on. A war with no last day keeps running.
- **A page that goes.** When the page is folded into another that says the same, or taken off, the war keeps its page and its file. A war still running then has no Score to compare, and one that was over keeps its numbers.
- **What was added.** The war's page lists what was filed on the belief, or on a page beneath it, while the war ran: who filed it, what it counts for where it was filed, and the side of the war it was filed for. A reason against a reason to agree is on the side against the belief (`added_since` in `render_site.py`).
- **Limits.** One account can start three wars a day (`A_DAY`). A second war over the same page, started the same day with the same last day, is the first one. Editing the form does not move the starting line.

A war that starts at a Score of 4.16:

| Score now | Change | For | Against |
|---|---|---|---|
| 4.16 | 0.00 | 1,000 | 1,000 |
| 4.49 (about one new reason for it) | +0.33 | 1,033 | 967 |
| 3.36 (about one new finding against it) | −0.80 | 920 | 1,080 |

The 1,000 and the 100 are a judgment about what makes a good game. `wars.py` gives the measurement behind them: on the site's tables in December 2026, one reason moved a belief's Score by about 0.25 to 0.33, and one finding by about 0.8.

### Building a game on it

The site has no server, so its API is a set of files rewritten at every build, which a game on any website can read. A game can fetch a war once a day, which is enough, and set its player's strength from it.

| File under `api/v1/` | What it holds |
|---|---|
| [`index.json`](https://myklob.github.io/ideastockexchange/beliefs/api/v1/index.json) | Every address, the strength rule with its numbers, and the form that starts a war |
| [`beliefs.json`](https://myklob.github.io/ideastockexchange/beliefs/api/v1/beliefs.json) | Every belief with its Score |
| [`history.json`](https://myklob.github.io/ideastockexchange/beliefs/api/v1/history.json) | Every belief with its Score on each day it changed, back to September 19, 2026, and its `steady_score`, which a change in how Scores are counted does not move, for a game that keeps its own starting line |
| [`wars.json`](https://myklob.github.io/ideastockexchange/beliefs/api/v1/wars.json) | Every war with its numbers, running wars first |
| `wars/<number>.json` | One war, with what was added while it ran, on which side and by whom |

`site_api.py` calls v1 a promise: no address or field is removed, renamed or given a new meaning. A field may be added. A change that would break a program goes under `api/v2/`. Every field is described on the [API page](https://myklob.github.io/ideastockexchange/beliefs/api.html).

## Play money: shares and bets

Every GitHub account starts with 10,000 play dollars (`START`), and the smallest stake is 1 (`MIN_STAKE`). It is not real money and none of it can be withdrawn. A stake can be corrected on the day it is made. After that it stands, or a player could reprice shares at a later day's price, or pull a bet out once it was clear who was winning.

### Shares

On most exchanges a rich fool can push a price up. Here the price is the truth score, so a billion play dollars on a false claim moves it by nothing.

- A share **for** a belief or claim costs its truth score. At 0.62, it costs 0.62.
- A share **against** costs the rest of the dollar, here 0.38.
- A holding is worth its shares times today's price, and any part of it can be sold back at that price.
- One of each always costs one play dollar and is always worth one, so holding both gains nothing.

The only way to gain is for the truth score to move your way, and a truth score waits for evidence. (A change in how truth scores are counted can move it too. That is left out of a bet on a Score, and not of a share.) That makes a share the one game here that pays you for arguing well about something you have money on.

### Bets on a prediction

A bet goes on a dated prediction that has not been settled. All the money on it is one pool, the way a racetrack runs one. When an outcome is recorded on the prediction's page, the whole pool goes to the side that was right, in proportion to what each person put in. If nobody backed that side, every stake is returned.

For example, Ann puts 100 on yes and Bob puts 300 on no. It comes true, and Ann is paid 400. How an outcome gets recorded is on [[Predictions]].

### Bets on a Score

- **The question.** Will this page's Score end the month higher or lower than it began it?
- **The pool.** Every bet placed on one page in one month is one pool. The number to beat is the Score as the month began: everything filed before the 1st, at two decimals.
- **The month.** Every day is a UTC day.
  - The 1st: the rule for the month is in force, each page's Score is its line, and bets open.
  - The 1st to the 15th: bets are taken.
  - The 15th: bets close. The change proposed for next month's rule is shown beside every Score.
  - The 25th: that proposal can no longer be changed.
  - The last day: every pool is paid on the Score written down for that day.
  - The 1st: the proposal becomes the rule and the next bets open.
- **The Score it ends at.** Everything filed by the end of the last day, with each entry counted a seventh for each day it has stood and in full from the seventh. An entry posted on the last day counts a seventh, so whatever decides a pool has been there long enough to be answered.
- **The record.** Once the day is over, `marks.py` writes that Score down in `marks.csv` and never rewrites it. The pool is paid from that record.
- **The payout.** The whole pool goes to the side that was right, in proportion to stakes. With H on higher and W on lower, a dollar on higher pays (H + W) / H.
- **What the pool says.** p = H / (H + W) is the pool's forecast that the Score rises. Somebody who thinks the chance is q expects q / p - 1 on a dollar bet on higher, so a bet pays only for being more right than the pool.
- **A change in the rule.** How a Score is counted changes on the 1st and at no other time. If a fault has to be mended inside a month, the number to beat moves as far as the change moved the page's Score, so a bet is still decided by what was filed.
- **Refunds.** Every stake is returned if the Score ends exactly where it began, if the page is gone, or if nobody backed the side that was right.

**Whoever argues can win.** An account that bets "higher" and then files the reason that raises the Score is paid like any other. That is what the bet is for: it gives people on both sides a reason to do the work, to find the hole in a bad argument and say so on the page. The owner, December 2026: "Posters can win. That is the whole point." A bad argument posted to win a bet is answered by the people with money on the other side, and one posted in the last week counts for part of its weight.

For example, Ann and Cat each put 100 on higher, and Bob puts 300 on lower. Cat files a sourced finding on the 10th, Bob's answer to it does not hold up, and the Score goes from 1.50 to 1.75. Ann and Cat are paid 250 each, and Bob loses his 300.

A bettor is betting on which side has the better case as this month's rule counts it. Where a weak argument can move a Score, that is a fault in the rule. The pools are where it shows, and the fix goes into next month's rule, which everyone can try from the 15th.

## Kalshi and Polymarket

Neither exchange lets another site open a market. Both take suggestions from anyone and decide for themselves what to list (their help pages, read 22 December 2026 and linked from the [method page](https://myklob.github.io/ideastockexchange/beliefs/method.html#exchanges)). So the site hands over questions.

- **Which predictions.** One that has a date, has not come due, has no outcome recorded, and says how it will be checked. Without a way of checking, there is nothing to settle it by, so it is left out.
- **What is handed over.** Its page gets a part headed Market Question: the title, the case for it, the settlement source and the close date. Each is read from the tables and none is written for the page. All of them are in [`market_questions.csv`](https://myklob.github.io/ideastockexchange/beliefs/data/market_questions.csv).
- **Kalshi** takes a suggestion from a signed-in account, so the page gives text to paste and a link to Kalshi's instructions.
- **Polymarket** takes one on X, so the page gives a post that tags it.
- **A market that already asks the question** can be linked to the page with a form. The link goes through a pull request, so somebody reads the market first. The address has to be https and on that exchange's own site, or the build stops.
- **What comes back.** Nothing. No price, volume or outcome on an exchange is fetched, shown or read by any score.

### Which Scores are offered there

Only the Scores of the pages on [What should happen](https://myklob.github.io/ideastockexchange/beliefs/should.html): the issues with the most money bet on them at Polymarket, each with a page that argues what should be done about it. Each of those pages can ask an exchange one more question: will its Score be above zero on the last day of next month, which is which side is ahead when the month ends? The nightly job writes the Score of every such page down at the end of every month and never changes it, so there is one figure to settle by. The issues and their markets are rows of `content/issues.csv`, and the rule is `issues.py`.

**Play money, for now.** A Score is worded for an exchange only once its page has 25 accounts filing on it or beneath it, none with more than a quarter of what is filed, 50 reasons, findings and predictions, and three monthly pools paid in play money (`market.READY`). With that many people watching, one new reason moves a Score by little and is answered quickly. The four numbers are this site's judgment. No page meets them yet, so every bet on a Score is play money. Whether an exchange should take such bets at all is [argued as a belief](https://myklob.github.io/ideastockexchange/beliefs/p/prediction-markets-let-people-bet.html), with reasons both ways.

A prediction does not have that problem. Nobody can make a hurricane arrive by posting about it.

This is the project's judgment about what would happen. Neither exchange has said it.

## The Battlefield of Ideas (not published)

`/battlefield` in the older app turns each belief into a fighter. On each topic, the belief with the highest net score meets the one with the lowest. The higher **overall power** wins the round, and a tie goes to the higher-scored belief.

| Stat | Rule in `battlefield.ts` (each held between 0 and 100) | In overall power? |
|---|---|---|
| **HP** | stability score × 100 | Yes |
| **Strength** | (net score + 100) ÷ 2 | Yes |
| **Attack** | 10 + 50 × **Verification score** + 8 × log2(arguments + 1) + 0.5 × pieces of evidence | Yes |
| **Defense** | 10 + 6 × supporting laws + 2 × reasons to agree + 3 × supporting broader beliefs; × 1.2 if the net score is above zero with three or more reasons to disagree | Yes |
| **AoE** | 12 × beliefs that depend on it | Yes |
| **Speed** | 10 + 8 × log2(content + 1) + 6 × log2(voters + 1) + 3 × voters in the last day, counting at most ten | **No** |

Overall power is the mean of the five marked Yes (`POWER_STATS`). Content is the belief's arguments, evidence, media works and criteria added together. The Verification score is the evidence half of the belief's truth score: the share of its weighed evidence that supports it. It reads 0.5 when no evidence is filed, and a falsified study counts for nothing.

### Why votes and boldness were taken out

Until December 2026, a crowd could help a belief win in two ways: Speed was a sixth part of overall power, and Defense rose by 5 for each person who changed a vote, whichever way they changed it. And Attack was built on claim strength, which is how much a belief asserts. "This policy must be abolished" hit harder than "this policy has problems" because it was worded harder. That rewarded a crowd and a loud voice, the two things this project exists to discount.

Here are two beliefs with the same net score, eight arguments and five pieces of evidence each. The loud one is worded as strongly as possible and has 200 voters, 20 of whom changed a vote, but most of its evidence points the other way (verification 0.30). The quiet one is worded modestly and has no voters, and its evidence checks out (0.90).

| | Loud | Quiet | Winner |
|---|---|---|---|
| Overall power, old rule | 70.3 | 40.7 | Loud |
| Overall power, new rule | 41.7 | 47.7 | Quiet |

No vote is part of what decides a round now, and a test holds it to that ([`battlefield.test.ts`](https://github.com/myklob/ideastockexchange/blob/master/tests/unit/lib/battlefield.test.ts)). Evidence is not the only thing that counts: a belief can still win on a better net score, a steadier one, or more reasons and laws behind it.

### Players

A person gets a character too, from their votes on linkage and their trades in the app. No belief's score reads the character or those votes. The app counts the votes only to suggest what to argue next.

| Stat | Rule (each held between 0 and 100) |
|---|---|
| **Prowess** | 10 + 50 × average linkage vote + 0.4 × votes |
| **Research** | 10 + 2 × different arguments voted on + 4 × log2(votes + 1) |
| **Persuasion** | 10 + trading gains ÷ 100 + 30 × return, when positive + 0.3 × trades |
| **Wisdom** | 10 + 50 × how evenly the votes split between agree and disagree + 4 × votes changed |

Experience is 50 a vote, 25 a trade, 75 a changed vote and a tenth of trading gains. Changing your mind earns more than casting the vote did.

## The Idea Arena (not published)

In `/arena` you pick a belief and drive it as a tank against the others. `arena-tank.ts` turns the belief into eight stats.

| Stat | Rule |
|---|---|
| **Max Health** | 60 + 100 × stability + 2 × reasons to agree, counting at most 30 |
| **Health Regen** | 0.2 + 0.4 × supporting broader beliefs + 0.2 × supporting laws |
| **Body Damage** | 6 + 22 × claim strength |
| **Bullet Damage** | 5 + 15 × claim strength + 5 × log2(pieces of evidence + 1) |
| **Bullet Penetration** | 1 + 0.5 × supporting laws + 0.3 × media works, at most 5 |
| **Bullet Speed** | 320 + 200 × specificity + 150 × claim strength |
| **Reload** (seconds) | 0.40 − 0.04 × log2(arguments + evidence + 1), never below 0.10 |
| **Movement Speed** | 160 + 120 × (1 − claim strength) + 0.4 × net score, when positive |

Defeating a belief earns 1 plus its level in experience. The first level costs 5, and each one after costs half as much again. Every level buys one upgrade, up to seven per stat. Your best run and career total are kept in your own browser.

The Arena still reads claim strength, so a bold belief hits harder there. It pays for that by moving slower. The Arena is a game of aim and decides nothing about which belief is better.

`/arena/spectate` has no player: beliefs fight on their Battlefield stats until one is left. There, Speed still sets how fast a belief moves and reloads, so a popular belief keeps an edge in that show, though not in a Battlefield round.

## Also in the repository

- **Monthly contracts in the app**: play-money markets on where a belief's score will land at the end of the month, described on [[The Unpublished App]]. The published site does not use them.
- **The Android app** shows the published site's own market and its real accounts, and keeps no ledger ([`android/README.md`](https://github.com/myklob/ideastockexchange/blob/master/android/README.md)).
- **The iPhone app** has a separate $10,000 game stored on the phone. Nine of the ten names on its leaderboard are made up ([`ios/README.md`](https://github.com/myklob/ideastockexchange/blob/master/ios/README.md)).

## Read next

- [[Votes Are Shown, Never Scored]]: the same wall, for popularity.
- [[Predictions]]: how something people bet on gets settled.
- [[Taking Part]]: the forms that start a war, place a stake or link a market.
- [Play money on the method page](https://myklob.github.io/ideastockexchange/beliefs/method.html#market): the same rules, with the site's current numbers.
