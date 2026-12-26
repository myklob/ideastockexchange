# Reference Implementations

The repository keeps several implementations of the Idea Stock Exchange's scoring rules that **no published page runs**. They are kept on purpose: as the worked record of how the rules got to where they are, as a design under evaluation, and as proof that the rules port to SQL, PHP or another language without the site's code. This page says what each one is, how to run it, what checks it, and how its rule differs from the one the published site runs.

**Which engine is live.** The published site runs [`tools/static-site/score_reference.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/score_reference.py), held to the conformance contract described on [[Guarantees and Conformance]]. The unpublished Next.js app runs `src/core/scoring/` ([[The Unpublished App]]). Everything below is a reference: unwired, imported by no route and read by no page. Home's table "Where the numbers come from" lists all of them with the two running engines ([[Home]]).

## The page/edge model: `src/lib/ise-pages/` and the zoning example

**What it is.** One claim per page, one row per edge, and no stored scores: every number is computed on read from the two tables. A row's multipliers (linkage, importance, uniqueness) are themselves argued pages, or a labelled constant when nobody has opened one. It is a complete, tested TypeScript engine that CLAUDE.md calls "a proposed successor, not yet wired"; only `scripts/score-ise-pages.ts` and its test import it.

**Its rules** (`src/lib/ise-pages/score.ts:10-21`):

```
row score           = Truth x Link x Imp x Uniq
prediction          = sign x (2 x Truth - 1) x Link x Imp x Uniq
page truth (argued) = (POS + k x 0.5) / (POS + NEG + k)
page truth          = min(argued, weakest load-bearing component with a page)
belief score        = POS - NEG
importance page     = max over listed interests of Validity x Linkage
```

The five constants are `K = 1`, `UNARG = 0.5`, `DEFLINK = 1`, `DEFIMP = 0.5` and `DEFUNIQ = 1` (`src/lib/ise-pages/types.ts:117-123`), the same five the published site uses. The load-bearing cap is `score.ts:243-251`. `questions.ts` writes each linkage and importance page's question from the two pages it joins, so nobody types it ("If it were true that: ..., it would matter to the interest: ...", line 54), and `scorecard.ts` builds a belief's scorecard.

**How it differs from the published site.** It is the earlier form of the rule the site runs. A reason scores `Truth x Link x Imp x Uniq` unsigned (`rowScore`, `score.ts:115-123`), so a reason argued false still adds a little to its side, and listing a reason nobody has argued adds 0.25 at the default constants (UNARG 0.5 x DEFLINK 1 x DEFIMP 0.5 x DEFUNIQ 1); only a prediction is signed. Every page starts at 0.5 with weight k, with no evidence prior, and there is no confidence factor. The load-bearing cap is the earlier one too: it holds the whole of a page's truth at the weakest load-bearing component that has a page, whether or not anybody has argued that component. The published site signs every row with `2 x Truth - 1`, gates it by confidence and starts a cited page where its evidence puts it. Its truth score is the average of logical validity (the reasons) and verification (the findings and predictions), each weighted by what stands behind it, and a load-bearing premise holds down logical validity alone, once that premise has been argued or sourced ([[Truth Score]], [[Evidence Verification Score (EVS)]]).

**The worked example.** [`examples/ise-zoning/`](https://github.com/myklob/ideastockexchange/tree/master/examples/ise-zoning) argues one belief, "Ending single-family-only zoning lowers housing costs in the cities that do it", all the way down: 131 pages and 612 edges, with no score typed anywhere (`examples/ise-zoning/README.md:3-6`). It carries the data as JSON (`ise-zoning.json`) and SQL (`zoning-data.sql`), a PostgreSQL schema (`schema.sql`), and a Python reference scorer (`score_reference.py`).

```
npm run ise:score -- --card 1                         every page's score, then belief 1's scorecard (scripts/score-ise-pages.ts)
python3 examples/ise-zoning/score_reference.py examples/ise-zoning/ise-zoning.json
python3 examples/ise-zoning/check_contract.py         the reference against the pinned numbers
```

**What holds it.** `tests/unit/lib/ise-pages.test.ts` pins all 131 page scores to values transcribed from the Python reference. That test only reads the pinned numbers, so `check_contract.py` runs the reference and compares it with the pins in both directions, to ten decimal places (`check_contract.py:1-28`). Both run on every pull request that touches the app or the example (`.github/workflows/app-check.yml:61-67`). On `master` on 5 December 2026, `check_contract.py` reports that "the reference and the pinned numbers agree on all 131 pages". Changing a rule means changing the engine, the reference and the pins together.

**The open decision.** CLAUDE.md is plain that two engines left side by side indefinitely is the outcome that costs: if the page/edge model wins, the app's `src/core/scoring/` migrates onto it and the loser is deleted; if it does not, `src/lib/ise-pages/` is deleted. The published site already runs the page/edge model, in its later form.

## The founding workbook's process, three ways

**What it is.** The algorithm of the spreadsheet the project started from. Every conclusion has a page with reasons to agree and to disagree in two columns, and (`src/lib/conclusion-score.ts:9-19`):

```
linkage(edge) = (agree - disagree) / (agree + disagree), in -1 to 1, and 1 when nobody has debated the link
score(C)      = nAgree - nDisagree + m x (Σ agree score(child) x linkage - Σ disagree score(child) x linkage)
```

Each listed reason counts one point toward its column whether or not it has a page; the recursive term adds what each reason's own debate has earned. The multiplier `m` is 0.7, the workbook's `Index!O1` (`DEFAULT_SUB_ARGUMENT_MULTIPLIER`, line 74); its older per-sheet formulas use 1.0 (`LEGACY_SUB_ARGUMENT_MULTIPLIER`, line 77). Under this rule listing a reason nobody has argued adds a full point, which is the opposite of the published site's rule and close to the owner's count-every-reason starting rule ([[Home]], "The owner's direction on scoring").

**Three twins that must agree.** The same process, run on the same zoning argument tree (`conclusion-score.ts:26-30`):

| Implementation | Where | How to run it |
|---|---|---|
| TypeScript | `src/lib/conclusion-score.ts`, tested by `tests/unit/lib/conclusion-score.test.ts` | `npm test` (runs in `app-check.yml`) |
| SQL | `sql/conclusion_score_process.sql`: MariaDB or MySQL recursive views `v_cs_edge_linkage`, `v_cs_conclusion_scores` and `v_cs_index` (lines 114, 152, 195) | Load it into MariaDB or MySQL |
| PHP and SQLite | [`examples/php-score-retrieval/`](https://github.com/myklob/ideastockexchange/tree/master/examples/php-score-retrieval): retrieves every score two independent ways, a recursive query in the database and PHP recursion over the edge rows, and **refuses to render scores if the two disagree** (`belief.php:21-25`). `?m=` on any page changes the multiplier, held between 0 and 2 (`scoring.php:244-245`) | `cd examples/php-score-retrieval && php -S localhost:8080` (PHP 8 with `pdo_sqlite`) |

The workbook itself, `docs/conclusion-score-calculations.xlsx`, gained the zoning set on 5 December 2026. The commit that added it reports every one of its 74 scores matching the SQL view at m = 0.7 and at m = 1, with the zoning root z1 at 0.3733 and 0.5333 (commit `67cbed0`); the PHP demo's README gives the same two root scores (`examples/php-score-retrieval/README.md:28-32`).

Two more engines nothing imports sit beside it: `src/lib/truth-score.ts` ("TruthScore = LogicalValidity * EvidenceQuality", line 4) and `src/lib/reason-rank.ts` (`computeReasonRank`, line 58). Firewall tests read them to keep market prices and engagement out.

## SQL and HTML shapes for a linkage page

[`sql/LINKAGE_ARCHITECTURE.md`](https://github.com/myklob/ideastockexchange/blob/master/sql/LINKAGE_ARCHITECTURE.md) describes three layers that make a linkage page readable by a program before any database exists: `data-ise-*` attributes on every dynamic slot of [[Template: Linkage Evaluation]]'s HTML, a JSON-LD block at the top of each page that wins whenever it and the HTML disagree, and SQL tables behind both. [`sql/linkage_pages_schema.sql`](https://github.com/myklob/ideastockexchange/blob/master/sql/linkage_pages_schema.sql) is that SQL: schema version 1.3.0, 18 tables, for MariaDB 10.4+ or MySQL 8.0+ (lines 1-17), with audit-locked score columns and a front-page ranking view that has no engagement column. It is a target shape; nothing loads it.

The published site has its own structured data, unrelated to this: the JSON-LD on every claim page and `data/ise-context.jsonld` ([[What a Post Can Be]], [[Data and Downloads]]).

## The forum integration demo

[`examples/php-forum-integration/`](https://github.com/myklob/ideastockexchange/tree/master/examples/php-forum-integration) is a runnable PHP and SQL demonstration of one idea: give every belief one permanent page and let every forum conversation plug into it, so a thread does not start again from zero (its README, lines 1-12). It is seeded with a "Protecting the Constitution" topic. The Next.js app's `/conversations` and `/demo` are the same idea in the app ([[The Unpublished App]]).

## The justification pipeline: `pipeline/`

**What it is.** A standalone Python command-line tool that turns a spreadsheet (CSV, Excel, Access or Google Sheets) into PHP, SQL and XML that render an argument tree as HTML, and reads rendered HTML or XML back into CSV (`pipeline/main.py:2-14`):

```
python -m pipeline generate --input beliefs.csv --output ./output
python -m pipeline reverse --html-input rendered.html --output ./output
python -m pipeline score --input beliefs.csv
```

**Its rule** is a sixth one: "(Impact - CounterImpact) * Relevance * Evidence * Uniqueness" (`pipeline/scoring/reason_rank.py:9`), over scores typed into the input sheet, with a uniqueness penalty when sentence-transformer similarity passes 0.75, a floor of 0.001 so a node sinks and is never deleted, and "debunked" below 0.05 (`pipeline/config.py:52-55`). Typed scores are what the published site refuses to carry.

**What checks it.** `pipeline/tests/test_pipeline.py`: 25 tests, which pass on `master` (run by hand on 5 December 2026). No workflow runs them. CLAUDE.md's list of engines does not mention the pipeline; Home's does.

## Tests that only run by hand

| What | Command |
|---|---|
| The pipeline's tests | `python3 -m pytest pipeline/tests` (needs `pipeline/requirements.txt`) |
| The PHP demos | `php -S localhost:8080` in each example folder; the score page itself is the check |
| The workbook's formulas | Recalculate `docs/conclusion-score-calculations.xlsx` in LibreOffice |

Everything else on this page runs in CI: the TypeScript engines' tests and `check_contract.py` through `app-check.yml`.

## Where this lives

`src/lib/ise-pages/`, `examples/ise-zoning/`, `scripts/score-ise-pages.ts`, `tests/unit/lib/ise-pages.test.ts`; `src/lib/conclusion-score.ts`, `sql/conclusion_score_process.sql`, `examples/php-score-retrieval/`, `docs/conclusion-score-calculations.xlsx`; `sql/LINKAGE_ARCHITECTURE.md`, `sql/linkage_pages_schema.sql`; `examples/php-forum-integration/`; `pipeline/`; CLAUDE.md ("Scoring: which engine is which", "The page/edge model").
