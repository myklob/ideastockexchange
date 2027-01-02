# A Tour of the Site

The published site is `https://myklob.github.io/ideastockexchange/beliefs/`, a set of static pages that [`tools/static-site/render_site.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/render_site.py) writes from two flat tables on every push. There is no server, no login and no stored score: every number on every page is recomputed at build time, and every page's footer names the revision it was built from. This page walks through the pages in the order a reader meets them. The Next.js app under `src/` is a separate, unpublished thing and is not on this tour.

Figures below are from the build at revision `3eb69f1` (2026-11-28): 7,123 pages, 245 beliefs across 89 topics, 91 of them complete.

## The home page

[index.html](https://myklob.github.io/ideastockexchange/beliefs/index.html) opens with the site's name and then a set of cards in flowing columns (`render_index()` in `render_site.py`). The cards come first and what the site is comes last, in two sentences at the foot with a link to [about.html](https://myklob.github.io/ideastockexchange/beliefs/about.html); the docstring says why: a reader comes for the arguments. Each ranked card shows its top three rows (`TOP = 3` in `render_index()`) and a "What this means" link to the lists page; a ranking the site cannot compute is left off rather than faked.

The cards, in the order `render_index()` adds them:

| Card | What it shows | Full list |
|---|---|---|
| Short beliefs that test as true | The shortest beliefs among the top quarter of the best-beliefs list that pass the truth test: a Score above zero and a truth score above 0.50, which takes a source somewhere beneath them | [short.html](https://myklob.github.io/ideastockexchange/beliefs/short.html) |
| Short reasons that test as true and relevant | The shortest reasons among the top quarter by Score of those that pass the truth test (a Score above zero and a truth score above 0.50) and the relevance test (a Linkage above 0.50 to a belief that lists a cost or benefit), each shown with that belief | [short.html#reasons](https://myklob.github.io/ideastockexchange/beliefs/short.html#reasons) |
| Search | See below | [all.html](https://myklob.github.io/ideastockexchange/beliefs/all.html) |
| Topics | The shelf: every category with its topics and belief counts, and a "Most argued" line; inserted fourth once more than one topic has beliefs | [topics.html](https://myklob.github.io/ideastockexchange/beliefs/topics.html) |
| Lists of every belief | Links to the five views, each with the question it answers | see "The five views" |
| Highest scoring beliefs | Score, everything filed for a belief less everything filed against it, complete beliefs first | [best.html](https://myklob.github.io/ideastockexchange/beliefs/best.html) |
| Scores that moved most | How far each belief's Score rose or fell over the 30 days to the last day recorded | [moved.html](https://myklob.github.io/ideastockexchange/beliefs/moved.html) |
| What should happen | The issues with the most money bet on them at Polymarket, each with a page that argues what should be done | [should.html](https://myklob.github.io/ideastockexchange/beliefs/should.html) |
| Most argued over | Reasons counted at every level beneath a belief; the blurb adds where the most-argued belief sits on the best list (today: number 229 of 245) | [contested.html](https://myklob.github.io/ideastockexchange/beliefs/contested.html) |
| Hardest to resolve | Kind of dispute, values conflicts first | [hardest.html](https://myklob.github.io/ideastockexchange/beliefs/hardest.html) |
| Votes vs the analysis | Only once some page has three or more votes (`MIN_VOTERS = 3` in `render_site.py`); absent today | none; the card is the list |
| Recently voted | Appears from the first vote; present today with two votes | none |
| Most relied on | ReasonRank share as a multiple of the average page | [relied.html](https://myklob.github.io/ideastockexchange/beliefs/relied.html) |
| What to argue next | Relied on times the work still undone | [next.html](https://myklob.github.io/ideastockexchange/beliefs/next.html) |
| Predictions | Overdue first, with counts of overdue, due soon and settled (headed "Predictions coming due" until December 2026) | [predictions.html](https://myklob.github.io/ideastockexchange/beliefs/predictions.html) |
| Who has a stake | Groups ranked by how many beliefs touch them, each with its best-argued need | [interests.html](https://myklob.github.io/ideastockexchange/beliefs/interests.html) |
| Best books, studies and reports | The cited works over the engagement bar, under the first yardstick of the work itself that puts one of them above the rest (influence or quality once one is argued above 0.50 on its own page, else how many beliefs cite it, else by title with no number; never Most accurate, which reads the side a work is filed on), leaving out a work its own page argues below 0.50 for influence or quality | [media.html](https://myklob.github.io/ideastockexchange/beliefs/media.html) |

Each of these lists is explained, one by one, on [[Every Ranked List]].

Under the cards: the two-sentence "what this is" line with a count of how far along the site is and a More link to the about page (`so_far()` in `render_site.py`), then one line of plumbing, plain links to Contributors, What a post can be, the Reason Outline and The tables behind every page, then the help line every page ends with (Questions and answers, Where everything is: `help_line()`) and the footer stamp. Until December 2026 the first of those links read "Who takes part".

### Search

The Search card's box (`SEARCH` in `render_site.py`; its label, Search, is read out to screen readers and not printed, because the card's heading already says it, and until December 2026 it read "Find a claim") fetches `data/pages_index.json` the first time you type, keeps every page whose wording contains all your words, sorts beliefs first, and shows the first eight with each hit's kind and a "draft" note where it applies. Without scripts the box is replaced by a sentence: every page is listed on [all.html](https://myklob.github.io/ideastockexchange/beliefs/all.html) and the browser's own find searches that list. There is no search server because there is no server.

## One page per claim: `p/<key>.html`

Every belief, reason, finding, interest, linkage page and work has one page under `p/`, 7,123 at this revision, built by `render_belief()` for beliefs and claims, `render_special()` for the other kinds and `render_media()` for works, which `render_special()` hands them to. Beside each page sit `p/<key>.json`, its computed numbers as data, and `p/<key>.txt`, the page printed as a Reason Outline. What a belief page shows, section by section, is the subject of [[Template: Belief Analysis]] and `docs/BELIEF_PAGE_RULES.md`; the forms under each table are covered in [[Votes Are Shown, Never Scored]].

## Complete beliefs and drafts

Every belief in the tables is published, however far along it is. A belief is **complete** when it has all seven parts of the publish bar (`CORE_BAR` in `publish.py`): reasons to agree, reasons to disagree, evidence, objective criteria, testable predictions or a falsifiability test, costs and benefits, and interests on either side. Everything else is a **draft**: still published, still ranked, but carrying the word "draft" beside its title in every list with a tooltip naming what it still needs (`draft_mark()` in `render_site.py`), and always ranked after the complete beliefs (`best_beliefs()` sorts on `not c.complete(b)` first). The about page prints the count: 91 of 245 complete at this revision. `data/drafts.json` lists the bar and each of the 154 drafts with what it lacks (written by `build()`); the two drafts with the least to do are the immigration beliefs, each missing objective criteria and costs and benefits.

This is the owner's standing rule (CLAUDE.md): quality is ranked, not gated, and no drafted argument is ever deleted; improve a weak page by adding to it or ranking it lower, never by removing it. The `build()` docstring says the same.

One flag reverses it for a special build. `python3 render_site.py ... --complete-only` runs `publish.split()` first, which keeps only complete beliefs and the pages beneath them; a row pointing at a draft keeps its words but loses its link so no published page links to a page that does not exist. CI does not use it; both workflows build everything (the render step in `.github/workflows/pages.yml` and in `check.yml`).

**One thing to report, not fix here.** The module docstring of `publish.py` (lines 1 to 8) still describes the gated build as the rule: "A belief is published only when it meets the core bar below; everything else stays in the tables... nothing half-built is put in front of a reader." Since the owner's standing rule that is true only of the `--complete-only` build; the default build and CI publish every draft. The code is right and the docstring is stale. The inventory flagged this at `inv-static-engine.md:180`.

## The five views

One belief is several questions, and the site answers each on a list page of its own (`VIEWS` in `render_site.py`; the line that joins them, `view_nav()`, appears on every view as plain links with no label in front, and each view is headed by the word its links use). A belief page's own line of links goes to the parts of that page instead (Arguments, Evidence, Criteria and so on), not to the views. They print only what the belief page prints: [`views.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/views.py) regroups factors the scorer already computed and adds no rule (the docstring of `views.py`).

| View | Question | Page |
|---|---|---|
| Scores | Is it true, and is that from reasoning or from checking? Every page with its truth score, its two parts (logical validity, verification), importance, and for a claim used as a reason its linkage and importance on each page it supports | [all.html](https://myklob.github.io/ideastockexchange/beliefs/all.html) |
| Costs and benefits | What would acting on it most likely gain and cost? Each row filed under a category by the words of its unit (`views.RULES`); predicted values add only within one unit; 91 of 245 beliefs list a cost or benefit, 451 rows, 151 with an estimate | [costs.html](https://myklob.github.io/ideastockexchange/beliefs/costs.html) |
| Investing | What does a share cost today? Its truth score in play dollars for, one minus that against (`market.price()`); every account starts with 10,000 play dollars (`START` in `market.py`) | [invest.html](https://myklob.github.io/ideastockexchange/beliefs/invest.html) |
| Betting | Which predictions come due, and what rides on them? One pool per prediction, paid to the side that was right (`market.payout_per_dollar()`) | [bets.html](https://myklob.github.io/ideastockexchange/beliefs/bets.html) |
| Conflict resolution | Who wants what, and where could both sides gain? In three parts: [motives.html](https://myklob.github.io/ideastockexchange/beliefs/motives.html) (interests), [gain.html](https://myklob.github.io/ideastockexchange/beliefs/gain.html) (mutual gain), [factors.html](https://myklob.github.io/ideastockexchange/beliefs/factors.html) (other factors); 19 of 245 beliefs have all three started | [resolve.html](https://myklob.github.io/ideastockexchange/beliefs/resolve.html) |

The market is play money behind a firewall: scores go to it and nothing comes back. Its ledger is `content/stakes.csv`, written by intake from the stake form and empty at this revision, and `test_no_scorer_reads_the_ledger` in `test_market.py` scans every scoring module to make sure none reads it. If a market-set price is ever wanted, CLAUDE.md says to print it beside the truth score, not in its place. A belief or claim page also takes play-money bets on whether its Score will be higher or lower on a set day; the Score for that day is written to `content/marks.csv` by a daily job (`marks.py`), and an account that adds to the page after a pool opens cannot win from it. Kalshi and Polymarket are outside that firewall and further still: a dated prediction's page words it as the market question both exchanges ask for, a market that already asks it can be linked to the page, and no price on either is fetched or read (`exchanges.py`). A war of ideas goes the same one way for games: anyone can start one over a belief or claim, both sides start with the same Player strength, and each side's strength then follows how far the page's Score has moved since that day (`wars.py`). Each war has a page, the wars are listed on [wars.html](https://myklob.github.io/ideastockexchange/beliefs/wars.html) once one exists, and [api.html](https://myklob.github.io/ideastockexchange/beliefs/api.html) documents the files a game reads (`site_api.py`). No score reads a war.

## The other ways in

| Page | What it is | Code |
|---|---|---|
| [about.html](https://myklob.github.io/ideastockexchange/beliefs/about.html) | The site in four short paragraphs: the problem, how far along it is, how to take part, and links to the lists, the method, the vocabulary and the contributors | `render_about()` |
| [lists.html](https://myklob.github.io/ideastockexchange/beliefs/lists.html) | For every ranking on the site, what it shows, how it is worked out and why it is tracked; every card and column heading that ranks something links here | `render_lists()`; the text is `EXPLAIN` |
| [topics.html](https://myklob.github.io/ideastockexchange/beliefs/topics.html) and `t/<topic>.html` | Fourteen categories, 104 topics, every belief filed under one; a topic page places its beliefs on three scales and prints Evidence Depth and Controversy from the same rows its tables show | `render_topics_index()`; `render_topic()`; see [[Template: Topic]] |
| [method.html](https://myklob.github.io/ideastockexchange/beliefs/method.html) | The page headed Method (every link to it says Method): how the numbers are worked out, generated from the live modules so it cannot describe a rule the site does not run; ends with the data section | `method.py`, called from `build()` |
| [grouping.html](https://myklob.github.io/ideastockexchange/beliefs/grouping.html) | How the site decides what counts as the same claim (0.45 flags, 0.70 merges, a denial never merges with what it denies) and where a belief is placed, with live examples | `render_grouping()` |
| [vocab.html](https://myklob.github.io/ideastockexchange/beliefs/vocab.html) | The 197 kinds a post can be, in 14 families, each with where it files and what it can move once argued | `render_vocab()` |
| [outline.html](https://myklob.github.io/ideastockexchange/beliefs/outline.html) | The Reason Outline: a plain-text post of any number of rows, `+` and `-` lines nested by two spaces | `render_outline()` |
| [all.html](https://myklob.github.io/ideastockexchange/beliefs/all.html) | Every page in one table, beliefs first; also the no-script search | `render_all()` |
| [contributors.html](https://myklob.github.io/ideastockexchange/beliefs/contributors.html) and `u/<login>.html` | See below | `render_contributors()`; `render_user()` |
| [privacy.html](https://myklob.github.io/ideastockexchange/beliefs/privacy.html) | What the site records about a visitor (nothing of its own), who serves the files, and what advertising runs, read from `ads.csv`; once a page is named for Google's advertising it says that Google's script runs only on pages a person has read, what that advertising collects and how to turn it off, and that the AdSense account's settings decide where Google places advertisements of its own (`ad_notes()`); a line at the foot of every page links here once advertising runs | `render_privacy()`; `ads.py` |

## Contributors

Every GitHub login that appears anywhere in the tables gets a page at `u/<login>.html`: in `content/users.csv` or `user_links.csv` (a profile), as the `added_by` of a row, as the proposer of a belief in `proposals.csv`, or as a voter in `votes.csv` (`load_people()` in `render_site.py`). [contributors.html](https://myklob.github.io/ideastockexchange/beliefs/contributors.html) lists them with what each added counted by what it is (beliefs worked on, beliefs started, reasons, evidence, other additions, up and down votes), never as "rows". The login marked maintainer in `users.csv` is credited in every footer ("Built and maintained by Mike Laub", `credit()`) and anything carrying no other name is counted on their line. At this revision there is one page, [u/myklob.html](https://myklob.github.io/ideastockexchange/beliefs/u/myklob.html). No scorer reads any of it; who added something never changes its score.

## The footer on every page

Every page ends with the same stamp (`_stamp()` in `render_site.py`): "Built from revision `3eb69f1`, committed 2026-11-28. Every number above is computed from the tables in that revision (pages, edges, topics and votes), so a reader who fetches it gets these numbers and not different ones. 7123 pages." A build with uncommitted edits says instead that the numbers may differ from what that revision gives; a build outside a git checkout says the revision is unidentified. Belief pages add a "Cite this page" line carrying the same revision. The tables themselves are listed on [[Data and Downloads]].

## Related pages

- [[Every Ranked List]]: each list on the home page and the lists page, with its rule.
- [[Data and Downloads]]: the files under `data/`.
- [[Belief Web Navigation]]: what one belief page shows and how the pages link.
- [[Votes Are Shown, Never Scored]]: the forms, the votes and the duplicate check.
- [[Home]]
