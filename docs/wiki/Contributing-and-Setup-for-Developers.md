# Contributing and Setup for Developers

There are three ways to help, and only two of them need a development setup.

| You want to | You need | Read |
|---|---|---|
| Add a reason, a finding, a prediction, a vote or a new belief | A free GitHub account and a browser | [[Taking Part]] |
| Change how the **published site** is built, scored or laid out | Python 3 and one package | this page, then [[Maintaining the Site]] |
| Work on the **unpublished Next.js app** in `src/` | Node.js 20 or later | this page, then [[The Unpublished App]] |

If you are pointing an AI tool at the repository, tell it what the stack is: Next.js with the App Router, TypeScript, React 19, Prisma 7 with SQLite on your machine and Postgres in production, Tailwind v4 and Vitest for the app, and plain Python for the published site. Not Astro, not MongoDB or Express (README.md:5).

## The published site

The site is built by `tools/static-site/` from flat tables, with no server and no database.

```
git clone https://github.com/myklob/ideastockexchange.git
cd ideastockexchange
pip install -r tools/static-site/requirements.txt         openpyxl, the only dependency
cd tools/static-site
python3 render_site.py content/ site/                    build every page into site/
```

Open `site/index.html` in a browser. The build prints `broken internal links: 0` when every link resolves, and CI refuses anything else. CI uses Python 3.12 and Node 20; Node is there because `test_contribute.py` runs the browser-side duplicate check, `contribute.js`, under `node` (`.github/workflows/check.yml:28-34`; `test_contribute.py:41-48`).

Before you open a pull request, run what CI will run: `sync_content.py --check`, `integrity.py content/`, the test suite, `conformance.py --check`, and a build with no broken links ([[Maintaining the Site]] lists each with its line in `check.yml`). Three rules catch most first pull requests:

- **Edit the CSVs, then sync.** The content is in both `ISE_Data_Entry.xlsx` and `content/*.csv`. After editing the CSVs run `sync_content.py --to-workbook` and then `--check`. Running it with no flag overwrites the CSVs from the workbook and silently throws your edit away (`sync_content.py:40-58`).
- **Never delete a belief or a row.** Every belief is published, however far along, and a weak page is improved by adding to it or ranking it lower (CLAUDE.md).
- **A rule change is a reviewed diff.** If you change how a number is computed, run `python3 conformance.py --write` and commit the change to `conformance/expected.json` with it; anything else fails CI ([[Guarantees and Conformance]]).

## The unpublished app

The app is not on the published site ([[The Unpublished App]]). To run it on your own machine, from the repository root (`SETUP.md:23-45`, corrected below where it has gone stale):

```bash
npm install                  # postinstall picks the database provider and generates the Prisma client
cp .env.example .env         # DATABASE_URL="file:./prisma/dev.db"
npm run db:generate          # the client lands in src/generated/prisma
npx prisma db push           # creates the SQLite tables
npm run db:seed              # sixteen scripts; the last computes every score
npm run dev                  # http://localhost:3000
```

Two corrections to `SETUP.md`:

- It says `db push` creates "~64 tables" (line 37). The schema has **112 models** (`prisma/schema.prisma`).
- It says `db:seed` seeds "beliefs, the marriage debate topic, and product reviews" (lines 40 and 64). It now runs sixteen scripts: beliefs, the distraction belief, debate topics, product reviews and their extras, the linkage, leverage and interests examples, markets, topics, the constitution topic and its analysis, the ReasonRank belief, importance and criterion debates, and finally `seed-propagate.ts`, which computes every score (`package.json`, `db:seed`). No seed script writes a score.

Once it is seeded, try `/beliefs`, `/beliefs/universal-basic-income-should-be-implemented`, `/debate-topics/marriage` and `/product-reviews` (`SETUP.md:47-53`).

**The database path.** The local database is `file:./prisma/dev.db`, and that value must match in `.env`, `prisma.config.ts` and `src/lib/prisma.ts`. A root-level `./dev.db` creates a second, empty database and the pages render blank (`SETUP.md:71-74`). If `@/generated/prisma/client` cannot be found, run `npm run db:generate`; that is a missing build artefact, not a code problem (`SETUP.md:75-77`).

**Before you open a pull request**, run:

```bash
npx tsc --noEmit             # must be clean
npm run lint
npm test                     # every Vitest file, integration tests included
```

These are what `.github/workflows/app-check.yml` runs on every pull request that touches `src/`, `tests/`, `prisma/`, `scripts/`, `examples/ise-zoning/` or the app's configuration, along with the page/edge contract check (`app-check.yml:11-27`, `:50-67`). The typecheck is clean on `master`, so `SETUP.md`'s note that "the repo has some pre-existing implicit-any errors in legacy routes" (lines 104-105) no longer holds: an error anywhere fails the check.

**House rules for the app** (CLAUDE.md, "Project Stack" and "Conventions"):

- TypeScript is strict. Do not add `any` to silence an error; fix the type or narrow it.
- Tailwind v4: `src/app/globals.css` starts with `@import "tailwindcss"`. The v3 `@tailwind` directives silently produce no theme under v4.
- In JSX text, write `&apos;`, `&ldquo;` and `&rdquo;` rather than bare quotes, or the linter flags them.
- Every keyless write route under `src/app/api` starts with a guard from `src/lib/public-guard.ts`, and never returns a raw error message to the client.
- Seed scripts write structure only; `prisma/seed-propagate.ts` computes the scores.
- The belief page follows `docs/BELIEF_PAGE_RULES.md`, `templates/belief-analysis-template.html` and `src/app/beliefs/[slug]/page.tsx` together: change one and you change all three ([[Reading a Belief Page]]).
- Comments only where the reason is not obvious from the code.

## Deploying the app

[`docs/DEPLOYMENT.md`](https://github.com/myklob/ideastockexchange/blob/master/docs/DEPLOYMENT.md) is the runbook, for Vercel and Postgres (Neon or Supabase):

1. **Two connection strings.** `DATABASE_URL` is the pooled one, for the app; `DATABASE_URL_UNPOOLED` is the direct one, for schema changes and the seed. The split is not optional: schema changes do not work through a pooler, and direct connections from every serverless instance would exhaust the database (`DEPLOYMENT.md:19-30`).
2. **Schema and content.** The committed migrations are SQLite-only, so the first Postgres deploy uses `prisma db push`. Either run the "Bootstrap production database" workflow from the Actions tab after adding `DATABASE_URL_UNPOOLED` as a repository secret, typing `bootstrap` when it asks (`.github/workflows/bootstrap-database.yml:7-17`), or run `npm run db:bootstrap` from your shell (`DEPLOYMENT.md:32-61`). The seed chain is idempotent.
3. **Vercel.** Import the repository; `vercel.json` already sets the build command, which switches the Prisma provider to Postgres by the URL (`scripts/set-prisma-provider.mjs`). Set `DATABASE_URL`, `DATABASE_URL_UNPOOLED`, `CRON_SECRET` (for the daily settlement cron and the operator-only routes, which answer 503 in production without it), `DEMO_REVIEW_SECRET` (for the `/demo` playground) and `NEXT_PUBLIC_APP_URL` (`DEPLOYMENT.md:63-78`).
4. **Check it.** `/api/health` reports whether the database is reachable and seeded (`DEPLOYMENT.md:89-100`).

Writes are cautious by default in production: market trading stays off unless `MARKET_WRITES_ENABLED=1`, and the paid AI topic generator unless `AI_GENERATION_ENABLED=1` (`.env.example`; `src/lib/public-guard.ts:118-135`).

## Pull requests

Open a pull request against `master`. A reader's contribution from the site arrives as a pull request opened by the intake workflow, and the owner's rule is to merge any pull request whose checks pass (`.github/workflows/check.yml:3-5`). The README asks developers to start from issues labelled `good first issue` or `help wanted` (README.md:156). Work done by Claude Code sessions follows extra conventions recorded in CLAUDE.md (branch names, merging its own pull requests once checks pass).

## Older setup documents to ignore

Several files in the repository describe stacks the project no longer has. Each is listed with what it describes on [[Maintaining the Site]] ("What is retired"); in short:

- `docs/SETUP.md` sets up a "Book Analysis System" on PostgreSQL. Use the root `SETUP.md`.
- `docs/DEVELOPER_QUICK_START.md` assumes MongoDB.
- `docs/QUICKSTART.md` says at its top that it is retired.
- `docs/CONTRIBUTING.md` was written for the Python topic generator in `src/core/ai/` ([[The AI Framework and Developer CLIs]]).
- The developer pages under `_archive/wiki-2026-10/dev-docs/` (Installation Guide, API Reference, Data Models) describe a React, Express and MongoDB stack.

## Where this lives

`README.md`; `SETUP.md`; `.env.example`; `package.json`; `docs/DEPLOYMENT.md`; `.github/workflows/check.yml`, `app-check.yml`, `bootstrap-database.yml`; `tools/static-site/requirements.txt`; CLAUDE.md ("Project Stack", "Verification Commands", "Conventions").
