# Maintaining the Site

This page is for whoever keeps the published site running: where its content lives, how the content moves between the workbook and the tables a reviewer reads, what CI checks before anything is published, the repository settings the workflows need, how the page templates and this wiki stay current, and which parts of the repository are retired. To add a reason, a finding or a belief, read [[Taking Part]] instead; nothing here is needed for that.

**Which engine.** Everything here is the **published site**, built by [`tools/static-site/`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/README.md). The unpublished Next.js app has its own checks and setup, on [[The Unpublished App]] and [[Contributing and Setup for Developers]].

## The content: one workbook, and the same tables as text

Everything a reader sees is generated from flat tables. Nothing typed in them is a score.

| Where | What it holds |
|---|---|
| `tools/static-site/ISE_Data_Entry.xlsx` | The workbook people type into: a `pages` sheet, an `edges` sheet and a `topics` sheet |
| `tools/static-site/content/pages.csv`, `edges.csv`, `topics.csv` | The same three tables as text, so a change to an argument shows in git as a change to an argument. On 5 December 2026 they held 7,141 pages, 13,106 edge rows and 104 topics |
| `content/votes.csv` | One row per vote (page key, login, vote, issue, date, what it is on); shown on the page, never scored |
| `content/proposals.csv` | Who proposed a belief and when; never scored |
| `content/users.csv`, `content/user_links.csv` | Profiles for contributor pages; never scored |
| `content/stakes.csv` | The play-money ledger, written by intake from the stake form and absent until the first stake (`market.py:39`); never scored |
| `content/issues.csv` | The markets behind What should happen, with the dollars bet on each and the day somebody read them (`issues.py`); never scored. An issue is never taken off, because its page offers a question that settles on a later day |
| `content/markets.csv` | Markets on Kalshi and Polymarket linked to a page, added by intake from the market form through a pull request and absent until the first link (`exchanges.py`); never scored. A row whose address is not on its exchange's own site stops the build |
| `content/wars.csv` | Wars of ideas, one row each: a belief or claim, the day the war started, the Score the page had that day and a last day when it has one. Written by intake from the war form straight to `master` and absent until the first war (`wars.py`); never scored |
| `content/recounts.csv` | What each change in how Scores are counted did to a belief, a running war or an open bet on a Score: the page's Score on the same tables before the change and after it. Written by "Record Scores" alone, and only a heading until a change is met (`recount.py`); never scored |

**Neither surface is the master** (`sync_content.py:14`). They are the same tables, and CI fails if they disagree. CI renders the site from the workbook (`.github/workflows/pages.yml:75`), and `render_site.py content/ site/` builds the identical site from the CSVs.

`sync_content.py` keeps them in step (`sync_content.py:3-5`):

```
python3 tools/static-site/sync_content.py --check         exit non-zero if they disagree, naming each row and column
python3 tools/static-site/sync_content.py --to-workbook   rewrite the workbook from content/*.csv
python3 tools/static-site/sync_content.py                 rewrite content/*.csv from the workbook
```

**The hazard.** Only `--check` and `--to-workbook` are recognised. Run it with no flag, or with anything else such as `--help`, and it overwrites `content/*.csv` from the workbook, silently undoing any edit made to the CSVs (`sync_content.py:40-58`). After editing the CSVs, run `--to-workbook`, then `--check`.

**Nothing is deleted.** Every belief in the tables is published, however far along it is, and no drafted argument, reason or analysis is removed: a weak page is improved by adding to it or by ranking it lower (the owner's standing rule, recorded in CLAUDE.md). A belief that meets the core bar (`CORE_BAR`, `publish.py:13-21`) is complete and comes first in every ranking; every other belief is published as a draft and listed in `data/drafts.json` (`render_site.py:5528-5531`). `--complete-only` builds the gated site of complete beliefs only; CI builds everything. The docstring at the top of `publish.py` (lines 1-8) still says drafts stay off the site; it describes only the `--complete-only` build.

## The table format

[`ise_tables.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/ise_tables.py) is the format. Every page is one row of `pages`; every row of every table on every page is one row of `edges`; pages refer to each other by a short **key**, never a number, so nothing is ever renumbered (`ise_tables.py:3-6`).

| Table | Columns (the lists in code are the authority) |
|---|---|
| `pages` | key, tab, kind, text, standalone, topic, parent, x, y, type, direction, rowkind, value, measured_by, where_found, etype, erq, erp, if_true, if_false, latest, bridge, bottom_line, hook, question, ask, positivity, strength, form (`PAGE_COLS`, `ise_tables.py:77-79`) |
| `edges` | page, section, side, claim, text, source, link, imp, uniq, drives, equiv, who, bearing, pattern, category, magnitude, mag_low, mag_high, deadline, extra (`EDGE_COLS`, `ise_tables.py:81-82`) |
| `topics` | key, name, parent, definition, scope, axis, dewey (`TOPIC_COLS`, `ise_tables.py:80`) |

The module's docstring (lines 8-12) prints an older, shorter column list; the three lists above are what the code reads and writes.

- **`extra`** carries the long tail as `name: value | name: value`, so the sheet stays narrow (`ise_tables.py:21-22`; parsed by `parse_extra`, line 198). Any row may carry `url`, `checked`, `added_by` and `added` there (`PROVENANCE`, line 101), and a `tag` naming its kind of post (`TAGS`, line 103). No scorer reads who added a row or its tag ([[What a Post Can Be]]).
- **`link`, `imp`, `uniq`, `drives`, `equiv`** name the pages that argue a row's multipliers. Left empty, the row reads a labelled constant ([[Guarantees and Conformance]]).
- **A topic's cells** are rows of `edges` whose `page` is the topic's key and whose `section` is one of `TOPIC_SECTIONS` (`ise_tables.py:65-76`), which also says what `category`, `side` and `extra` mean in each ([[Topic Pages]]).
- **`specs_to_tables` and `tables_to_specs`** (`ise_tables.py:125`, `:214`) turn the engine's page specs into these tables and back. They are inverses; `test_content.py:62-63` checks the workbook and the CSVs read to the same specs. The docstring's mention of `build_from_entry.py` (line 25) names a file that is no longer in the repository.

## Building and checking on your own machine

```
cd tools/static-site
python3 render_site.py content/ site/                 the site; prints "broken internal links: 0" or the broken ones
python3 render_site.py content/ site/ --complete-only the gated site (complete beliefs only)
python3 integrity.py content/                         refuses a circular argument and names the loop
python3 similarity.py --count                         counts again how many claims hold each word (wording.csv): a change in how Scores are counted, for when the build says the site has outgrown the last count
python3 conformance.py --check                        the engine against the contract numbers (--print shows them, --write regenerates them)
python3 run_tests.py                                  the whole suite, every module at once
python3 check_assertions.py                           which assertions in the suite never ran
```

Python 3.11 or newer; the only dependency is `openpyxl` (`requirements.txt`), and CI compiles every script on 3.11 so that floor holds. A full build of the current tables takes under a minute and writes about 480 MB.

Four lessons the maintainers recorded in CLAUDE.md ("Running agent work on the static site"), each learned when something broke:

- The full suite takes about 20 minutes run one module after another (`test_similarity` and `test_render` are most of it). `run_tests.py` runs every module at once, and the two slowest one class per process, so it takes as long as its slowest piece: about 8 minutes on a four-core machine. `check_assertions.py` traces the whole suite under a line tracer, "about four times a plain run" (`check_assertions.py:16`), so run it in the background.
- The tests read the live tables, which only grow. Never pin a page count or a similarity score to two decimals; assert a floor or a band.
- Match rendered HTML by tag and attribute, never by a literal opening tag: `ths()` adds `scope="col"` and folding adds an `id`, so a test looking for a bare `<th>` stops checking anything without failing.
- A loop that checks rows should end by asserting it found some. `check_assertions.py` catches an assertion that never runs, not one that runs and cannot fail.

A rule change is deliberate: change the engine, run `python3 conformance.py --write`, and review the diff to `conformance/expected.json` ([[Guarantees and Conformance]]).

## What CI runs before anything is published

**`pages.yml`, "Publish site"** runs on every push to `master` that touches `tools/static-site/`, `templates/`, the three tools beside it or the workflow itself, and by hand (`pages.yml:3-13`). Its steps, in order:

| Step | Command | Line |
|---|---|---|
| Fail if Pages still deploys from a branch | `gh api repos/.../pages` | `pages.yml:43-53` |
| The workbook and the CSVs agree | `sync_content.py --check` | `pages.yml:57-60` |
| No circular argument | `integrity.py tools/static-site/content` | `pages.yml:61-64` |
| The whole test suite, every module at once | `run_tests.py` | `pages.yml:65-68` |
| The page templates are current | `tools/check_templates.py` | `pages.yml:69-72` |
| The wiki copies of the templates match | `tools/wiki_templates.py --check` | `pages.yml:73-74` |
| The engine matches the contract, printed in the log | `conformance.py --print --check` | `pages.yml:75-78` |
| Render, refuse any broken internal link | `render_site.py ... _site/beliefs`, `grep -q 'broken internal links: 0'` | `pages.yml:79-88` |
| Write what stands above `beliefs/`: the home page, and a page for an address that holds nothing | `front.py _site` | `pages.yml:89-91` |
| Put `ads.txt` and Google's owner tag there, once a publisher id is filed | `ads.py top _site` | `pages.yml:92-96` |
| Every link on the front page reaches the site | `tools/check_front_page.py _site` | `pages.yml:97-100` |
| Deploy to GitHub Pages | `actions/deploy-pages` | `pages.yml:105-115` |

**`check.yml`, "Check a pull request"** runs the same gates on a pull request without deploying, minus the Pages check. It also refuses one that moves an entry the edges table already held, because a bet on a Score and a war of ideas read an entry's place as when it arrived: keep the main branch's entries where they stand and put the new ones after them (`integrity.py content before.csv`). An entry reworded, put under another page, or folded into the page that says the same passes. And it refuses a line of the tables of wars and bets that the site cannot read (`history.py --lines`), because such a line counts for nothing.

**`assertions.yml`, "Check every assertion runs"** runs `check_assertions.py`, which fails if any assertion in the suite never executed. It took 55 to 85 minutes of every publish, so a merge usually landed before a publish finished and the live site fell hours behind master; it now runs on every push to `master` that changes a test or the checker, nightly, and on demand, and a red run there means a test stopped checking what it says. It runs when a pull request touches `tools/static-site/`, `templates/`, either template tool or `docs/wiki/` (`check.yml:6-14`). A reader's contribution arrives as a pull request opened by intake, and the owner's rule is to merge it when these checks pass (`check.yml:3-5`).

**`intake.yml`** reads each issue opened from a form on the site and records a vote or opens a pull request ([[Taking Part]]). The runs for one issue wait for each other, and a run started again once its form has been corrected does nothing, so a form as it was first sent is never written down after its correction; the runs for two issues do not, and the one whose push loses tries again. It needs `actions: write` so that a vote pushed to `master` can start the publish workflow; a push made with the workflow's own token starts no run on its own (`intake.yml:12-13`).

**`marks.yml`, "Record Scores"** runs once a night, and whenever the site's code changes on `master`, and keeps two records, each worked out from the tables as they stood when the day in question ended. The first is the Score History every page shows: `history.py` adds each day on which a Score changed to `content/history.csv`, with what moved it, and works every day out again when the rule for a Score has changed. When it has, it also writes how far the change moved each belief, each running war and each open bet on a Score to `content/recounts.csv`, and that is left out of what a war or such a bet compares, so a change in how Scores are counted decides neither (`recount.py`). For a war or a bet the change is measured where it was put: the tables the pages last showed before it, counted by the code before it and by its own. Its commit names the version the run began with (`Counted-from:`), so a change that reaches `master` while it works is met by the next run; where no recorded day can be counted by the new code, or what the change did to one war or bet cannot be told, it stops with an error that says so, writes nothing, and settles nothing until it can. Where it never will be able to tell what a change did to one, the error gives the line to add to `content/recounts.csv`, with BEFORE and AFTER where the Score before the change and the Score after it have to go in. A war or a bet whose own line names no version of the tables stops it as well: write in the version the branch held just before the commit that added the line. A war over a page that is gone holds nobody up until the page is back. Each run goes on from what the last one left in `content/history.csv`, `content/history_days.csv` and `content/recounts.csv`, whatever anybody has done to them since, so a line that has been lost is there again after the next run. Never take a wrong line of `content/recounts.csv` out: put its two numbers right and empty its `tables`. A line that names no version of the tables is a person's, and the job writes over none of those. The second is the Score a play-money bet or a war of ideas is held to on its last day, counted by the code that stood there that day with each entry counted a seventh for each day it has stood and in full from the seventh, which `marks.py` writes to `content/marks.csv` once and never rewrites, and only after the first has worked. Bets on a Score run by the calendar month (taken from the 1st to the 15th, paid on the last day), so the first night of a month is the one with the most to write down. Tables that cannot be read are never published, so where a day's last version is one of those the version before it is read, and the job says so; where no version there was by the end of the day can be read, the bets and wars that end on it wait, the rest are settled, and the job ends with an error. While a line of `content/wars.csv`, `content/stakes.csv`, `content/marks.csv` or `content/recounts.csv` cannot be read, no Score is written down for anybody, and the job ends with an error that names the line. A version that cannot be downloaded stops the job with nothing written. Each record is pushed to `master` and starts the publish. On a night with nothing to do the job stops once it has counted what is waiting, which loads no tables and installs nothing. A night with nothing to add can still have something to look at: the last day, after the site's code has changed and until the record has been written since; a war or a bet that has not been counted past every change in the code since it began; and every day, on the nights that begin a Sunday and a Monday and when somebody has changed what the last run left. It needs `contents: write` for the push and `actions: write` to start the publish, as intake does.

**`wiki.yml`, "Publish wiki"** runs on a push to `master` that touches `docs/wiki/`. It checks the generated template pages, then copies `docs/wiki/*.md` into the wiki repository and pushes. Pages are added and updated, never deleted: a page removed from `docs/wiki/` stays on the wiki until someone removes it there (`wiki.yml:3-6`, `:29-43`).

**The gates are tested too.** `test_gates.py` breaks each of four gates on purpose (a CSV row the workbook lacks, a loop in the content, a changed rule, a link to nothing) and asserts the gate fires (`test_gates.py:41-79`), because "a gate nobody has watched fail is a gate nobody has shown can fail" (`test_gates.py:5-6`).

`app-check.yml` and `bootstrap-database.yml` belong to the Next.js app; see [[The Unpublished App]].

## Repository settings the workflows need

Three settings live outside the repository's files, and each workflow fails with a message naming its fix:

1. **Settings, Actions, General, Workflow permissions: "Allow GitHub Actions to create and approve pull requests."** Without it intake cannot open the pull request for a contribution. The branch is pushed either way, so nothing typed is lost (`intake.yml:59-61`).
2. **Settings, Pages, Build and deployment: Source set to "GitHub Actions".** The workflow token can read but not change it, so the publish workflow stops with this instruction (`pages.yml:36-46`).
3. **Settings, Environments, github-pages: the branch policy must allow `master`.** Otherwise the deploy job dies before its first step (`pages.yml:86-87`).

Two things need no setting: intake creates the labels its forms use on every run (the "Make sure the labels exist" step of `intake.yml`), and the wiki already exists, which `wiki.yml` requires (`wiki.yml:6`).

## The page templates, and this wiki

The HTML files under `templates/` are copied, not imported, so a stale one breaks nothing and quietly teaches the next pages the wrong shape. [`tools/check_templates.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/check_templates.py) refuses a template that uses the retired column names Argument Score or Evidence Score, an em dash, an empty anchor or an address that looks like an email; a topic template must carry the four magnitude bands Modest, Moderate, Strong and Total and treat engagement as a section, not a continuum (`check_templates.py:7-15`, `:24-34`).

[`tools/wiki_templates.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/wiki_templates.py) writes this wiki's `Template:` pages, [[Templates]] and the sidebar from that HTML. Do not edit those files by hand: `--check` fails in `check.yml`, `pages.yml` and `wiki.yml` when they differ from what the tool would write. To add a reader page to the sidebar, add its title to `WIKI_PAGES` in `wiki_templates.py` and run `python3 tools/wiki_templates.py`; a file dropped into `docs/wiki/` is published but does not appear in the sidebar until it is listed there.

## Other tools in the folder

| Tool | What it does | Notes |
|---|---|---|
| `build_example.py` | Builds the formatted Excel workbook with live formulas, recalculates it in LibreOffice and checks every engine cell against `score_reference.py` (README, "Files") | Run as `python3 build_example.py ISE_Data_Entry.xlsx`. Without an argument it imports `example_gov.py`, which is not in the repository (`build_example.py:13-22`). It needs `soffice` (line 96), which is why it is not a CI step: "the Excel workbook is an output, not an authority" (README, "Where each thing belongs") |
| `make_artifact.py` | A copy of the built site with the stylesheet inlined into every page, for hosted previews (`make_artifact.py:1-3`) | `python3 make_artifact.py site/ site_artifact/` |
| `export_db.py` | The tables as `schema.sql`, a data file, a loaded SQLite database, JSON and XML ([[Data and Downloads]]) | The build calls it with the stem `ise`, writing `data/ise_data.sql` (`render_site.py:5602`; `export_db.py:372`). Its docstring (line 1) and the README (line 9) still say `data.sql`. Run alone without an `.xlsx` it imports the missing `example_gov.py` too (`export_db.py:384-386`) |
| `outline_print.py` | Prints any page or topic as a Reason Outline that reads back to exactly its rows (`outline_print.py:5`) | [[The Reason Outline]] |
| `score_reference.py`, `fallacy.py` | Each prints its readout for the tables when run on its own | [[Guarantees and Conformance]] |
| `factcheck/` | The row fact-checking pipeline | [[How Rows Are Fact-Checked]] |

Two module docstrings cite wiki files under names that never existed: `integrity.py:3` names `docs/wiki/Algorithms.md` (the specification it means is `docs/ALGORITHMS.md`), and `similarity.py:3` names `docs/wiki/Equivalency-Score.md` and `docs/wiki/Redundancy-Problem.md` (the pages are [[Equivalency Score:]] and [[The Redundancy Problem]]).

## What is retired

Readers browsing the repository on GitHub meet these before they meet this wiki. None of them describes what runs.

- **`_archive/`** holds every earlier generation of the project: the Python backend (`python-backend/`), two Node and Express back ends (`backend/`, `server/`), the React front ends (`frontend/`, `client/`, `legacy-cra-client/`, `legacy-react-frontend/`), early experiments (`src-experimental-app/`, `-lib/`, `-server/`), old seeds, scripts, templates and workflows. Nothing imports it, and the app's test runner skips it (`vitest.config.ts:8`).
- **`_archive/wiki-2026-10/`** holds the wiki pages this wiki replaced: `dev-docs/` (a developer wiki for a React, Express and MongoDB stack the project does not have: API Reference, Algorithms, Architecture Overview, Core Concepts, Data Models, Frontend Components, Home, Installation Guide, Scoring System), `pbworks-originals/` (nine of the owner's pages from the old PBworks wiki) and `repo-drafts/` (five earlier drafts). The method page cites three of them by line for rules the site does not run ([method.html#notrun](https://myklob.github.io/ideastockexchange/beliefs/method.html#notrun)): evidence start values by kind, the -1 to +1 truth score and lifecycle multipliers, and the "only the first counts" corroboration rule.
- **`_archive/wiki-updates/`** is a set of 20 wiki pages whose README calls them "ready to push". They were never pushed and are superseded by `docs/wiki/`.
- **The root `components/` and `lib/` folders** (a mock trading panel, belief dashboard pieces and fake data, outside the TypeScript project and imported by nothing) were deleted on 2026-11-28 (commit `4eefe64`). **`generated/belief-pages/`** is still there: it is sample output of `npm run html:sample` (`scripts/generate-sample-belief-pages.ts:27`), not a page anyone serves.
- **Root `FEATURES.md`** documents an "Objective Criteria system" with interactive API docs at `/docs` and CORS between a separate front end and back end, which is the archived Python stack. **Root `ObjectiveCriteriaScoringAlgorithm.md`** points at `/backend/algorithms/scoring.py` (lines 357-360), which survives only as `_archive/python-backend/algorithms/scoring.py`.
- **`docs/QUICKSTART.md`** says at its top that it is retired. **`docs/CONTRIBUTING.md`** asks bug reporters for their Python version and LLM provider: it was written for the Python topic generator in `src/core/ai/` ([[The AI Framework and Developer CLIs]]), not for the site or the app.
- **`SESSION_HANDOFF.md`** at the root is a note from the last working session, replaced at the end of each one. **`docs/WIKI_AUDIT.md`** (October 2026) and **`docs/audit-2026-11/`** are audits of this wiki, kept as records.

Whether to mark each of these retired where it sits or move it into `_archive/` is the owner's call; this list records the state of `master` on 5 December 2026.

## Where this lives

`tools/static-site/` (`sync_content.py`, `ise_tables.py`, `publish.py`, `render_site.py`, `check_assertions.py`, `test_gates.py`, `build_example.py`, `make_artifact.py`, `export_db.py`); `.github/workflows/` (`pages.yml`, `check.yml`, `intake.yml`, `wiki.yml`); `tools/check_templates.py`; `tools/wiki_templates.py`; CLAUDE.md ("Running agent work on the static site").
