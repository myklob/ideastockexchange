# Taking Part

Anyone with a free GitHub account can add to any page on the Idea Stock Exchange: a reason, a finding, a prediction, a cost, an interest, a whole new belief, or a vote. There is no server and no sign-in on the site itself. GitHub is the backend: a form on a page opens a prefilled GitHub issue, a GitHub Action reads it, and what it adds arrives as a pull request the maintainer merges.

**Which engine.** This page describes the **published site**, built by [`tools/static-site/`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/README.md). The browser side is [`contribute.js`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/contribute.js), the GitHub side is [`intake.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/intake.py), run by `.github/workflows/intake.yml` on every issue opened or edited. The Next.js app in `src/` has its own submission API and is not published.

## Where the forms are

Every belief and claim page has one link under every table: "Add a reason to agree", "Add a finding", and so on. A short note, **Add to this belief** (`take_part` in `render_site.py`), opens the Contribute section at the foot of the page and links the guide page for the rest. The link opens the form as a popover over the page, so no table is followed by a box of empty fields. A browser that does not support popovers shows every form in place.

- **Under each table** of a belief page there is a form for that table. There are twenty-six of them (`BELIEF_FORMS`, `render_site.py:2008`): reasons on either side, findings, what would strengthen or weaken it, predictions, criteria, costs and benefits, short and long-term effects, components, assumptions, interests, values, shared interests, compromises, best alternatives, motives, disputes, obstacles, biases, works, laws, broader and narrower beliefs, similar beliefs, definitions and people on the record.
- **Under Add to this page**, each part nothing is filed in gets a link that opens the form for its first row. The part itself is left off the page until it holds something.
- **A propose-a-belief form** sits under Related Beliefs on every belief page, on every topic page, in the Search card of the [home page](https://myklob.github.io/ideastockexchange/beliefs/index.html#add-belief) and on the topics list. A search that finds nothing leads to it.
- **Topic pages** carry a form under each of their cell tables, which files a row with the topic as its page ([[Topic Pages]]).
- **Linkage, importance, uniqueness, interest, equivalence and media pages** carry forms under their argued tables.
- **The prediction tracker** has "It happened" and "It did not" links on every prediction ([[Predictions]]).
- **Vote thumbs** sit on the heading line of every page and on every row that is a page ([[Votes Are Shown, Never Scored]]).

Each form is a plain GET request to GitHub's new-issue address, prefilled with the page, the section and the side, so it works with scripts turned off. Without an account, the **Copy as text** button in any form puts the submission on the clipboard in the shape intake reads, so it can be sent another way (`contribute.js:280`).

## The issue forms

Every form on the site opens one of the GitHub issue forms in `.github/ISSUE_TEMPLATE/`:

| Form | Label | What it takes |
|---|---|---|
| `contribute.yml` | contribution | A row on a page or a topic cell: Page, Section, Side, Kind of post, Row, The claim, Category, Source, URL, Date checked, Estimate, Low end, High end, Units, Who gains or pays, Latest reading, Why it bears on the page |
| `belief.yml` | belief | A new belief: The belief, Topic, a reason to agree, a reason to disagree, Source |
| `vote.yml` | vote | Page, Vote, On page, Why. Nothing needs filling in; the thumb fills it |
| `outline.yml` | outline | Any number of rows as plain text ([[The Reason Outline]]) and a Note |
| `stake.yml` | stake | Play money: Page, Kind (invest or bet), Side, Amount |
| `market.yml` | market | A market on Kalshi or Polymarket that asks a page's question: Page, Exchange, Market address, Market title |
| `war.yml` | war | A war of ideas over a belief or claim: Page, Ends on |
| `elsewhere.yml` | elsewhere | The same claim on another argument site: Page, Other site, Claim address |

Intake accepts thirty-six sections in all: twenty-seven a page can take and nine topic cells (`PAGE_SECTIONS` and `TOPIC_SECTIONS`, `intake.py:97-101`). A topic cell with fixed categories takes only those, for example the four strength bands Modest, Moderate, Strong and Total, or shared, conflict and compromise for common ground (`CATEGORIES`, `intake.py:108-110`).

On the cost and benefit form, Estimate, Low end and High end are copied onto the row only when each is a number, the units go into the row's category, and who gains or pays goes into its `who` field when it names an interest page (`estimate`, `intake.py:342`). Whatever is typed and not copied is named in the answer on your issue, with the reason.

**Kind of post** and **Argument listed on the page** let a post say what it is and which argument it is about: "this reason does not bear on the claim" (`link.irrelevant`) or "this is a straw man" (`fallacy.straw-man`). The kind decides where it lands: the page, the row's own claim page, or the row's linkage, importance, uniqueness or equivalence page, which intake opens when the row has none (`aim`, `intake.py:423`). Every reason, finding, prediction and work row has a "Respond to this argument" link (finding, prediction, work) that opens a page of the questions a reader can ask of it and fills both in. The list of kinds is on [[What a Post Can Be]].

## The duplicate check, twice

The owner's rule is that a claim already on the site must not be added twice.

**As you type**, `contribute.js` compares what you write with every claim in `data/claims_index.json`, which the build writes from the full tables, drafts included. It uses a port of the site's similarity measure:

- The very words of a claim this page already lists turn the button into "open it and vote", or, once you have typed something beside it such as a newer reading or a source, into "send what is new about it".
- The very words of a claim elsewhere on the site turn it into "add it here as well".
- A claim that reads alike (0.45 or more, `FLAG`) is shown with an agree and a disagree link, and the button stays. What you typed is sent as you typed it, because one word can turn a claim round: "misses the poorest families" and "reaches the poorest families" read almost the same.

**When the issue arrives**, intake checks with the real engine over the full tables (`process_form` and `same_claim` in `intake.py`). A match at 0.70 or more that is not a denial of the claim, not the claim turned round and not one word swapped ("expand" for "reduce") is counted as your vote to agree with the claim already there. If that claim is not yet a row on the page you submitted it to, a pull request files it there anyway, so the placement you proposed is kept. If the page lists it already and your form holds something the row does not, such as a newer reading or another source, the vote is counted and the issue stays open for the maintainer, because no post changes a row already on the site (`not_there_yet`). Anything less than that is added as new rows, and the pull request lists the near matches so the maintainer can decide. A row that would make a circular argument is refused by name.

A computed similarity never moves a score. It decides only whether a submission is a new claim or a vote for an old one, and the maintainer sees the near matches ([[The Redundancy Problem]]).

## What happens next

1. **A vote** is written to `content/votes.csv` and pushed straight to the default branch, and the issue is answered and closed. One row per page, per kind of vote and per person; the latest vote wins, so voting again replaces the earlier one (`record_vote`, `intake.py:644`). The answer ends with the sentence "A vote never moves a score; the page shows it next to what the analysis says, as what people think." (`NO_MOVE`, `intake.py:148`).
2. **A contribution or a belief** becomes a branch and a pull request with the new rows in `content/pages.csv` and `content/edges.csv`, the workbook brought into step (`sync_content.py --to-workbook`, then `--check`) and the structural checks run. The issue gets a comment linking the pull request.
3. **An edited issue** is read again while it is open. It brings its own pull request up to date rather than opening a second. One edited into a duplicate, or into something that has to be refused, closes the pull request its first version opened, and a vote an earlier version cast and the new one does not is taken back.
4. **The checks.** `.github/workflows/check.yml` runs the test suite, the templates check, the conformance contract and a full render on every pull request that touches the site.
5. **The maintainer merges**, and `.github/workflows/pages.yml` rebuilds and publishes the site.

A stake is checked against the account's balance (every account starts with 10,000 play dollars, `market.py:58`), written to `content/stakes.csv` and pushed like a vote (`process_stake` in `intake.py`), and the issue is answered and closed. Editing that issue corrects the stake until the day it was made is over, in UTC; after that the stake stands. A stake that cannot be taken is answered in a comment and closed. No score reads the ledger.

A market on Kalshi or Polymarket that asks the same question as a page is linked with the market form (`.github/ISSUE_TEMPLATE/market.yml`): the page, the exchange, the market's address and its title. Intake checks that the address is https on the exchange's own site, drops whatever follows its path, and opens a pull request that adds one row to `content/markets.csv` (`process_market` in `intake.py`), so somebody reads the market before the page shows it. An address anywhere else is answered in a comment and closed. No score reads the table, and a market's price is never copied onto a page.

A page on another argument site that makes the same claim as a page here is linked with the form behind **Link the same claim on another site**, the last line of Add to this page (`.github/ISSUE_TEMPLATE/elsewhere.yml`): the page, the other site and the address of the claim there. Intake checks that the address is https on that site's own hosts, drops whatever follows its path, and opens a pull request that adds one row to `content/elsewhere.csv` (`process_elsewhere` in `intake.py`), so somebody reads the claim there before the page names it. The bar is that somebody who agrees with one of the two sentences would have to agree with the other. Nothing on the other site is copied, shown or scored.

A war of ideas is started with the war form (`.github/ISSUE_TEMPLATE/war.yml`), from the link among the numbers on any belief or claim page: the page, and a last day if the war is to have one. Intake writes down the Score the page has that day as the starting line and adds one row to `content/wars.csv`, pushed like a vote (`process_war` in `intake.py`). Both sides start with the same Player strength, and from then on the side for the belief gains as its Score rises and the side against it gains as it falls (`wars.py`). The war gets a page and a file a game reads, both listed in the reply. An edited form does not move a starting line, one account can start three wars a day, and a form that cannot start a war (no such page, a page that is not a belief or claim, a last day that is not a later day) is answered in a comment and closed. No score reads a war. A war is fought the way any page is argued: by adding reasons, findings and predictions, which are reviewed and argued down like any others.

Typed words that reach a pull request, its title, a commit message or a comment are made inert first: `#12` and `@name` are written with full-width characters and a `[skip ci]` marker with full-width brackets, so a post cannot close another issue, notify anyone or skip the checks (`inert`, `intake.py:894`).

## Where your name shows

Every row a submission adds carries who added it and when (`added_by`, `added`) and, for a source, its address and the day it was checked (`url`, `checked`), as named fields in the row's `extra` cell. The page prints them in a line under the row, linking the login to its contributor page; a row recorded as added by `anonymous` says "added anonymously" and counts for nobody (`provenance_line`, `render_site.py:367-379`).

A proposed belief is the one page no row points at, so `content/proposals.csv` records who proposed it (key, login, date, issue), written by intake in the same pull request as the belief (`record_proposals`, `intake.py:324`). The belief's own page says "Proposed by" with the login, linked to their page, and the date (`render_site.py:734-736`), and the JSON, XML, SQL and SQLite exports carry the table as `proposal`, as they carry `vote`. It sits beside `votes.csv` and outside the two scored tables on purpose: a column of either that named a person is a column a scorer could read.

- **[contributors.html](https://myklob.github.io/ideastockexchange/beliefs/contributors.html)** lists everyone who has started a belief, added to one or voted, counted by what they added: Beliefs, Beliefs started, Reasons, Evidence, Other additions, Up votes and Down votes (`added_counts`, `render_site.py:4743`). Anything that carries no other contributor's name was entered by the maintainer and is counted on their line.
- **`u/<login>.html`** is one page per person, listing what they added. `content/users.csv` (name, role, a few sentences, `maintainer` Y) and `content/user_links.csv` (where to reach them) fill in a profile, as on the [maintainer's page](https://myklob.github.io/ideastockexchange/beliefs/u/myklob.html). The one marked maintainer, Mike Laub, is credited in every page footer and every citation.

**None of this is scored.** Who added a row and who proposed a belief move no number: `test_invariants.py::TestWhoAddedARowMovesNothing` (`test_invariants.py:208`) and `test_who_proposed_a_belief_moves_no_number` (`test_invariants.py:231`) fail the build if they ever do.

## By pull request instead

Every cell on the site is a row in the repository, so you can skip the forms and edit the tables directly. The three tables are text files in `tools/static-site/content/`:

- `pages.csv`, one row per page: `key, tab, kind, text, standalone, topic, parent, ..., etype, erq, erp, ..., hook, question, ask, positivity, strength, form`.
- `edges.csv`, one row per row of every table on every page: `page, section, side, claim, text, source, link, imp, uniq, drives, equiv, who, bearing, pattern, category, magnitude, mag_low, mag_high, deadline, extra`. A row points at the page it sits on by `page` and at the claim it carries by `claim`; `extra` carries the long tail as `name: value | name: value`.
- `topics.csv`: `key, name, parent, definition, scope, axis`.

Keys are slugs, never numbers, so nothing renumbers. No column holds a score: every number is computed on read. After editing the CSVs, run `python3 sync_content.py --to-workbook` and then `--check`. Do not run it with no flag: that overwrites the CSVs from the workbook and silently undoes your edits. The format is `ise_tables.py`.

## Where this lives

`render_site.py:2200` (the take-part paragraph), `contribute.js` (the as-you-type check and Copy as text), `intake.py` (everything after the button), `.github/ISSUE_TEMPLATE/` (the forms), `.github/workflows/intake.yml` and `check.yml`. See also [[Votes Are Shown, Never Scored]], [[The Reason Outline]] and [[What a Post Can Be]].
