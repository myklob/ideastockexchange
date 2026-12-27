# Data and Downloads

Everything the published site says is computed from two flat tables, and both tables go out beside the site in every shape a reader might want to load. This page lists each file under `https://myklob.github.io/ideastockexchange/beliefs/data/`, what is in it, and which line of code writes it. The method page carries the same list in one paragraph at [method.html#data](https://myklob.github.io/ideastockexchange/beliefs/method.html#data).

Two things to know before downloading anything:

- **No score is stored anywhere.** The exports hold `page` and `edge` rows, five labelled constants and the evidence tiers, and nothing else; every truth score, belief score, confidence and rank is recomputed from those on every build (`export_db.py:26`: "Scores are never stored: they are computed from these tables"). A number you find in `p/<key>.json` is a readout of that computation, not an input to it.
- **Every build names its revision.** Each page's footer and each JSON file carry the short git hash the site was built from (`render_site.py:4438-4455`, `provenance()`), so a number can be cited as "truth 0.50 at revision 3eb69f1" and anyone can check out that revision and rebuild it. The figures on this page are from revision `3eb69f1`, committed 2026-11-28: 7,123 pages, 8,473 edges, 104 topics, 245 beliefs.

## The tables, in five shapes

Written by `export(...)` in [`tools/static-site/export_db.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/export_db.py) (`export_db.py:313-357`), called from the build at `render_site.py:5377`. All five carry the same rows; `TestEveryExportCarriesTheSameTwoTables` (`test_render.py:492`) compares them field by field so a value the XML writer dropped or the SQL escaper mangled cannot ship.

| File | Shape | Size at 3eb69f1 |
|---|---|---|
| [`ise.json`](https://myklob.github.io/ideastockexchange/beliefs/data/ise.json) | One object with `constants`, `pages`, `edges`, `topics`, `topic_rows`, `votes` | 6.3 MB |
| [`ise.xml`](https://myklob.github.io/ideastockexchange/beliefs/data/ise.xml) | The same six lists as elements; a nested value (an edge's `attrs`) is JSON inside the element | 5.2 MB |
| [`schema.sql`](https://myklob.github.io/ideastockexchange/beliefs/data/schema.sql) | The schema, PostgreSQL dialect with a note for MySQL 8, plus the analyst views below | 16 KB |
| [`ise_data.sql`](https://myklob.github.io/ideastockexchange/beliefs/data/ise_data.sql) | One `INSERT` per row; load `schema.sql` first | 5.6 MB |
| [`ise.sqlite`](https://myklob.github.io/ideastockexchange/beliefs/data/ise.sqlite) | The same schema and rows already loaded, so `sqlite3 ise.sqlite 'select * from page_inert'` works with nothing set up (`export_db.py:279-292`; `JSONB` and `NUMERIC` become `TEXT` and `REAL` on the way, `export_db.py:270`) | 5.0 MB |

Seven tables (`export_db.py:44-160`):

| Table | What a row is | Rows at 3eb69f1 |
|---|---|---|
| `constant` | One of the five labelled constants: `K` 1, `UNARG` 0.5, `DEFLINK` 1, `DEFIMP` 0.5, `DEFUNIQ` 1, each with the sentence that defends it | 5 |
| `evidence_tier` | One evidence type and its weight (ESIW), carried as data so a port reads the weights the scorer uses rather than copying them | 18 |
| `page` | One claim: `kind` (belief, claim, linkage, importance, interest, uniqueness, equivalence, driver, media), its wording in context and standing alone, its topic and parents, and for a sourced claim `etype`, `erq`, `erp` | 7,123 |
| `edge` | One row of one table on one page: `section`, `side`, the row's own page (`claim_id`), and the pages that argue its linkage, importance, uniqueness, driver, equivalence, who pays and bearing (`*_id`), each `NULL` where the labelled constant still applies | 8,473 |
| `topic` | One topic, with its parent, definition, scope and `axis` | 104 |
| `topic_row` | One cell of a topic page | 4,606 |
| `vote` | One vote from `content/votes.csv`: who, on what, which way, in which issue. Read by nothing that scores (`export_db.py:25`) | 2 |

The kinds at this revision: 5,794 claims, 625 interests, 361 media works, 245 beliefs, 50 importance pages, 34 linkage pages, 9 drivers, 3 equivalence pages, 2 uniqueness pages (counted from `pages_index.json`).

### The analyst views

`schema.sql` ends with seven views (`export_db.py:168-259`). The comments in the file say what each is for; the short version:

| View | Question it answers | Rows at 3eb69f1 |
|---|---|---|
| `page_uses` | Where is this page read, in any column, not only as a row's claim? A linkage page is read as a multiplier and never appears in `claim_id`, so a view that looked only there would call it an orphan | 7,403 |
| `page_start` | Where does each page's truth start? This view *is* rule 1 of the contract in SQL: `p0 = 0.5 + 0.5 x ESIW x (2 x ERP/100 - 1)`, `w = k x 2 x ERQ / (ERQ + 1)`, with the three coercions (ERQ below 1 reads 1, ERP held inside 0 and 100, the type matched on its normalised name) that once let a typo of 150 give a truth starting point of 1.40 (`export_db.py:181-216`) | 7,123 |
| `page_coverage` | How much of the template has each page filled in, and how many of its rows still rest on a presumed multiplier? | 7,123 |
| `page_one_sided` | Which pages are argued on one side only? | 133 |
| `page_inert` | Which pages cite nothing and have nothing argued beneath them, so they read 0.50 and every row that reads them contributes exactly zero? The work queue in its rawest form | 5,854 |
| `evidence_ledger` | Every cited finding with its tier, replication count and agreement, and how far its source moves it off 0.50 | 670 |
| `page_orphan` | Pages nothing reads | 0 |

The recursive half of the score (truth is a ratio and then a minimum over children) is deliberately not in SQL; the comment at `export_db.py:179-182` says a recursive CTE cannot aggregate its way to it, so it stays in code.

## Every page's numbers

The whole-corpus export is tables and no scores; the per-page JSON is the other half. For each page `p/<key>.html` the build writes `p/<key>.json` (`render_site.py:5327-5329`, built by `page_json()` at `render_site.py:4380-4436`): `truth`, `confidence`, `starts_at` and `start_weight` (the evidence prior), `rests_on` (etype, erq, erp), `reasonrank` and `reasonrank_place`, `work_value` (ReasonRank x (1 - confidence)), `beliefs_beneath`, `complete`, `checks` (the structural checks with severity), `used_on`, `reads`, `cite` (the citation sentence with the revision), `truth_parts` (logical validity and verification, each flagged `argued` or `verified` when something stands behind it), `share_price` (the play-money price for and against, which is the truth score and one minus it), and `built_from`. A belief or claim adds `importance`, `argued_truth`, `belief_score`, `weight_for`, `weight_against`, `counting_every_reason` (the owner's count-every-reason rule from `tally.py`), `possible_fallacies` and `capped_by`; a page with a sensitivity sweep adds `sensitivity` with its top eight inputs. Every number is rounded to six decimals (eight for ReasonRank) because the one field once passed through raw disagreed in the last bit between two honest builds on 133 of 261 pages (comment at `render_site.py:4397-4400`).

Example: [`p/barring-members-congress-president.json`](https://myklob.github.io/ideastockexchange/beliefs/p/barring-members-congress-president.json) for the belief the site opened with.

## The indexes and lists

| File | What it holds | Written at |
|---|---|---|
| [`pages_index.json`](https://myklob.github.io/ideastockexchange/beliefs/data/pages_index.json) | Every page: key, id, kind, text, standalone wording, truth, confidence, the HTML and JSON paths, and `draft: true` on a belief that does not meet the publish bar. 7,123 entries. The home page's search box fetches this file and matches your words against it (`render_site.py:2992`) | `render_site.py:5384-5386` |
| [`claims_index.json`](https://myklob.github.io/ideastockexchange/beliefs/data/claims_index.json) | Every belief, claim and interest in the *full* tables, drafts included (6,664 at this revision), each with the belief it sits under and whether it is live. This is what `contribute.js` checks your typing against so a duplicate becomes a vote instead of a second page; it is built from the tables, not from the published pages, so a claim that exists but is not published yet is still caught (`claims_index()` at `render_site.py:2136-2160`) | `render_site.py:5363-5364` |
| [`drafts.json`](https://myklob.github.io/ideastockexchange/beliefs/data/drafts.json) | The seven parts of the publish bar (`publish.py:13-21`) and, for each of the 154 draft beliefs, which parts it still lacks, fewest first | `render_site.py:5380-5383` |
| [`vocab.json`](https://myklob.github.io/ideastockexchange/beliefs/data/vocab.json) | The 197 kinds of post in 14 families (`vocab.py`), each with where it files, what it can move once argued, and its AIF, ASPIC+, Walton and schema.org names | `render_site.py:5366-5367` |
| [`ise-context.jsonld`](https://myklob.github.io/ideastockexchange/beliefs/data/ise-context.jsonld) | The JSON-LD `@context` (17 terms: `Belief`, `Row`, `truthScore`, `beliefScore`, `confidence`, `contribution` and the rest) that the JSON-LD block on every claim page uses (`json_ld()` at `render_site.py:511`) | `render_site.py:5368-5369` |
| [`outline-spec.json`](https://myklob.github.io/ideastockexchange/beliefs/data/outline-spec.json) | The names the Reason Outline reader accepts (signs, words, labels, headings, fields), so a program can write one. Every page and topic is also printed as an outline beside its page at `p/<key>.txt` and `t/<key>.txt` (`render_site.py:5355-5356`) | `render_site.py:5370-5371` |
| [`stakes.csv`](https://myklob.github.io/ideastockexchange/beliefs/data/stakes.csv) | The play-money ledger as the build read it, one row per stake, so the investing and betting views can be recomputed from it. At this revision it is the header line only: nobody has staked. No scorer reads it; `test_market.py:239` scans the scoring modules to make sure | `market.py:90-97`, called at `render_site.py:5373` |
| [`market_questions.csv`](https://myklob.github.io/ideastockexchange/beliefs/data/market_questions.csv) | Every dated prediction that has not come due, has no outcome recorded and says how it is checked, worded as the market question Kalshi and Polymarket ask for: title, the case for it, settlement source, close date, and the belief it tests (`exchanges.py`). Every cell is the prediction's own; nothing is written for the file. The question about the Score of each page on [What should happen](https://myklob.github.io/ideastockexchange/beliefs/should.html) is on that page |
| [`issues.csv`](https://myklob.github.io/ideastockexchange/beliefs/data/issues.csv) | The markets behind [What should happen](https://myklob.github.io/ideastockexchange/beliefs/should.html), one line each: issue, the page that argues it, exchange, address, title, closing day, dollars bet and the day they were read (`issues.py`). No scorer reads it |
| `markets.csv` (at `data/markets.csv` once the first is linked) | The markets on Kalshi and Polymarket linked to a page, one row each: page, exchange, address, the market's title and the day it was checked. No scorer reads it, and no price is in it; `test_exchanges.py` scans the scoring modules for it |
| [`api/v1/index.json`](https://myklob.github.io/ideastockexchange/beliefs/api/v1/index.json), [`beliefs.json`](https://myklob.github.io/ideastockexchange/beliefs/api/v1/beliefs.json), [`history.json`](https://myklob.github.io/ideastockexchange/beliefs/api/v1/history.json), [`wars.json`](https://myklob.github.io/ideastockexchange/beliefs/api/v1/wars.json), `wars/<number>.json` | The files a game or any other program reads: every belief with its Score, every belief's Score on each day it changed, and every war of ideas with the Score it started at, the Score it is compared with and each side's Player strength; a war's own file also lists what was added while it ran. [api.html](https://myklob.github.io/ideastockexchange/beliefs/api.html) lists every address and field. Nothing under `api/v1/` is removed, renamed or changed in meaning; a breaking change goes under `api/v2/` | `site_api.py`, `wars.py` |
| `wars.csv` (at `data/wars.csv` once the first war is started) | The wars of ideas as the build read them, one row each: the war's number, the page, the day it started, its last day if it has one, the Score the page had at the start, how many entries the tables held then and which version of them it was. No scorer reads it; `test_wars.py` scans the scoring modules for it | `wars.py` |
| [`history.csv`](https://myklob.github.io/ideastockexchange/beliefs/data/history.csv), [`history_days.csv`](https://myklob.github.io/ideastockexchange/beliefs/data/history_days.csv) | Every belief and claim page's Score at the end of each day it changed, with the entries that moved it and by how much, and the version of the tables each day was read from, with how many entries they held. Every day is counted by the rule in force now. No scorer reads it; `test_history.py` scans the scoring modules for it | `history.py` |
| [`recounts.csv`](https://myklob.github.io/ideastockexchange/beliefs/data/recounts.csv) | What each change in how Scores are counted did to a belief, a running war of ideas or an open bet on a Score: the version that changed the code and the day it was put there (for a belief, the newest of the changes made between two runs of the job, which are one line), the version of the tables, and the page's Score on them as it was counted before the change and as it is counted since. A bet is named by its page, the day it settles and the version of the tables its pool opened from. Only its heading until a change is met. No scorer reads it; `test_recount.py` scans the scoring modules for it | `recount.py`, written by `history.py` |
| `marks.csv` (at `data/marks.csv` once the first is recorded) | The Score a page had on the day each bet on that Score settles and on the last day of each war of ideas that has one, one row per page and day with the day it was written down and the accounts that had posted while a bet on it was open and so win nothing from it, so the pools can be paid again from the files. No scorer reads it; `test_market.py` scans the scoring modules for it as it does for the ledger | `market.read_marks`, written by `marks.py` |
| [`conformance_corpus.json`](https://myklob.github.io/ideastockexchange/beliefs/data/conformance_corpus.json), [`conformance_expected.json`](https://myklob.github.io/ideastockexchange/beliefs/data/conformance_expected.json) | The cross-implementation contract, copied from `tools/static-site/conformance/` so nobody has to clone anything to run it (comment at `render_site.py:5387-5389`). See below | `render_site.py:5390-5393` |

The source tables themselves live in the repository as `content/pages.csv`, `edges.csv`, `topics.csv`, `votes.csv`, `users.csv`, `user_links.csv` and `proposals.csv`, kept in step with the workbook by `sync_content.py`.

## The conformance contract

[`conformance.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/conformance.py) exists because the rules once lived in Python, Excel, SQL and PHP at once, and the only check was recalculating a 270-sheet workbook in LibreOffice, which stopped being done. Its docstring states the contract in eight numbered rules: the starting point and its three coercions; confidence from the seven components; a row's contribution `sign x (2 x Truth - 1) x Confidence x Link x Imp x Uniq`; POS and NEG with a claim read twice on one page counting once at its largest contribution; argued truth `(POS + w x p0) / (POS + NEG + w)` and belief score `POS - NEG`; the two parts of truth and the hold a load-bearing premise puts on logical validity; the importance-page rule; and media pages. The corpus is 30 pages and 34 edges, each built to exercise one rule (`build_corpus()`), and a port compares at `TOL = 1e-9`. A deliberate rule change means `python3 conformance.py --write` and a reviewed diff of `expected.json`; an accidental one is a failing test. CI runs `conformance.py --print --check` before it renders anything (`.github/workflows/pages.yml:72-75`).

## What the build checks before it publishes

- **No broken link.** After writing everything, `build()` reads every page back and resolves every internal `href` to a file it wrote, in `p/`, `t/`, `u/` and the root (`render_site.py:5394-5407`); `test_no_internal_link_is_broken` (`test_render.py:57`) fails the suite on the first one.
- **Same tables, five shapes.** `TestEveryExportCarriesTheSameTwoTables` (`test_render.py:492`), as above.
- **Reproducible numbers.** `TestThePublishedNumbersAreReproducible` (`test_render.py:456`) holds printed precision to the engine's tolerance, so two clean builds of one revision print the same bytes.
- **A footer that says what it can promise.** A clean checkout prints "Built from revision `<hash>`, committed `<date>`. Every number above is computed from the tables in that revision"; a build with uncommitted edits says so and warns the numbers may differ; a build outside a checkout says the revision is unidentified rather than inventing one (`_stamp()` at `render_site.py:5286-5300`).

## What is not here

- The Next.js app under `src/` has its own Prisma database and API routes (`/api/beliefs`, `/api/leverage`); none of it is published, and none of these files feed it or come from it.
- No file here carries a stored score, a vote weight or a stake that any scorer reads. If you want a number the site does not print, recompute it from `page` and `edge` with the rules above; that is what the files are for.

## Related pages

- [[A Tour of the Site]]: where each of these files is linked from on the site.
- [[Every Ranked List]]: the lists computed from these tables.
- [[Evidence‐based policy]]: the "open to review" promise these files keep.
- [[Votes Are Shown, Never Scored]]: why `vote` and `stakes.csv` are exported and read by nothing that scores.
- [[Home]]
