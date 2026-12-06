# The AI Framework and Developer CLIs

`src/core/ai/` is a set of tools for writing analysis pages with a language model. It is not a scoring engine for the published site, and **no number it produces reaches a published page**. It is on this wiki because three of its modules produce numbers, and a number a model asserted is the one thing the published engine refuses to carry (CLAUDE.md, "Scoring: which engine is which"). This page says what is in the folder after the November 2026 clean-up, what is wired to what, and what the developer command-line tools elsewhere in the repository do.

**Which engine.** None. The published site's numbers come from `tools/static-site/` ([[Guarantees and Conformance]]); the unpublished app's from `src/core/scoring/` ([[The Unpublished App]]). This folder feeds neither, with one exception named below.

## What changed in November 2026

Until 28 November two of the folder's files did not parse: `main.py`, a FastAPI server for a "topic overlap" service, and `services.py`, which it imported. Both had been broken in every revision, and the missing lines existed nowhere else. The pull request merged that day (commit `ce7a7d6`, PR #292) deleted them along with `demo.py` and `demo_data.py`, which imported them and a database module that was never in the folder. Every remaining Python file compiles (checked with `py_compile` on `master` on 5 December 2026). CLAUDE.md now records that decision as settled, and lists no open decisions. The same pull request also wired argument-level de-duplication into the app's cost-benefit engine, so a point made three ways in one estimate's argument tree no longer counts three times ([[Likelihood of Costs and Benefits]]).

## What is in the folder now

### The Python topic-page generator

A command-line tool that asks a model to write a topic page and renders it into `topic-template.html` with Jinja2 (`template_engine.py:2`, `:55`).

| File | What it does |
|---|---|
| `cli.py` | Five commands: `generate` (one topic, from a description or a JSON file), `batch`, `update` (add a belief to a topic), `test` and `init` (`cli.py:56-185`). Run as a module (`__main__.py`) |
| `generator.py` | Builds a page from the three modules below (`generator.py:9-12`) |
| `llm_client.py` | The model client |
| `belief_analyzer.py` | Asks the model to sort beliefs into Purpose, Function and Form (`belief_analyzer.py:1-4`) |
| `scorer.py` | **Asks the model for an importance score from 0 to 100**, and an engagement score (`scorer.py:15-30`, `:70`). The generator calls it for every page it writes (`generator.py:68`) |
| `template_engine.py` | Renders the result |

### Modules nothing imports

| File | What it does |
|---|---|
| `overlap_engine.py` | Topic overlap from sentence-transformer embeddings (`overlap_engine.py:14`, `:35`). The server that used it was the deleted `main.py` |
| `similarity.py` | Claim similarity from sentence-transformer embeddings (`similarity.py:3`, `:20`) |
| `scraper.py` | Fetches statements from web pages with aiohttp and BeautifulSoup |

`similarity.py` answers the same question as the published site's [`tools/static-site/similarity.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/similarity.py), which does it lexically, with every step printable, and moves no score ([[Equivalency Score:]]).

### The TypeScript "Distributed AI Framework"

A second generator with its own `package.json` (`ise-distributed-ai-framework`) and a command-line tool, `ise-cli`, with the commands `analyze`, `daemon`, `queue`, `status`, `interactive` and `init` (`cli.ts:147-170`). It writes linked argument-analysis pages (`page-generator.ts`, `analysis-generator.ts`), can queue work for a background daemon using spare CPU (`task-queue.ts`), and talks to Ollama, LM Studio, OpenAI, Anthropic or a custom endpoint (`ai-client.ts:3`). Its README tells you to `cd distributed-ai-framework` (`src/core/ai/README.md:22`); there is no such directory, and the files are in `src/core/ai/` itself.

### The one wired piece

`ai-client.ts` is the only file in the folder that the app imports. The app's debate-topic generator (`src/features/debate-topics/ai-generator.ts:7`) uses it to write every section of a new topic page at `/debate-topics/new`, through `/api/debate-topics/generate`. On a production deployment that route is off unless `AI_GENERATION_ENABLED=1`, because model calls cost money (`src/lib/public-guard.ts:133-135`). What it writes is content to be argued, not a score.

## Why a model's number stays off the published site

The published site's rule is that every number is a link to the page that argues it. A model's importance score has no such page: nobody can argue it down, and it would change if the model or the prompt changed. So if any of this folder were ever wired to a page, the number would need a page arguing it like every other factor (CLAUDE.md).

The owner's direction leaves one door open on purpose. For a link nobody has argued yet, "any sensible starting guess (the contributor's record, topic relatedness, an AI estimate, or 0.5 where tokens are short) is acceptable", as long as people can then argue it down or up (CLAUDE.md, "The owner's direction on scoring (October 2026)"). The published site uses 1 for that starting point today (DEFLINK, [[Linkage Scores]]). An AI estimate in its place would be a rule change, compared on real pages before it replaced anything.

`docs/CONTRIBUTING.md` asks bug reporters for their Python version and LLM provider: it was written for the Python generator in this folder, not for the site or the app.

## Developer command-line tools across the repository

| Tool | What it does | Page |
|---|---|---|
| `tools/ise-dev/` (`ise-dev`) | A Node tool with no dependencies (`tools/ise-dev/README.md:3`). `score <a> <b>` prints the equivalency of two beliefs and `analyze <file>` scans a list for near-duplicates, both with a local copy of the app's mechanical similarity layer (`cli.js:50`, "mirrors all-scores.ts Layer 1"); `api-check [baseUrl]` calls the app's `/api/beliefs/equivalency` (`cli.js:359`); `dev` starts the app's dev server; `seed` pushes the Prisma schema and then looks for `prisma/seed.ts`, which does not exist (the seeds are separate scripts run by `npm run db:seed`), so it skips seeding (`cli.js:318-325`). Install with `cd tools/ise-dev && npm link` (`cli.js:13-15`) | this page |
| `python -m pipeline` | Spreadsheets to PHP, SQL and XML argument trees, and back | [[Reference Implementations]] |
| `npm run ise:score` | Every page of the zoning example, and a belief's scorecard | [[Reference Implementations]] |
| `npm run` scripts in `package.json` | The app's build, database, seed, market and export commands | [[The Unpublished App]] |
| `tools/static-site/*.py` | Build, check and export the published site | [[Maintaining the Site]] |
| `tools/check_templates.py`, `tools/wiki_templates.py` | Keep the page templates and this wiki's template pages current | [[Maintaining the Site]] |
| `tools/generate-icons.mjs` | Writes the solid-colour placeholder icons of the installable web app | [[The Unpublished App]] |

None of the `ise-dev` commands touch the published site; they work against the app and its database.

## Where this lives

`src/core/ai/` (`cli.py`, `generator.py`, `scorer.py`, `belief_analyzer.py`, `overlap_engine.py`, `similarity.py`, `scraper.py`, `template_engine.py`, `cli.ts`, `ai-client.ts`, `README.md`); `src/features/debate-topics/ai-generator.ts`; `src/lib/public-guard.ts`; `tools/ise-dev/src/cli.js`; CLAUDE.md ("Scoring: which engine is which", "The owner's direction on scoring").
