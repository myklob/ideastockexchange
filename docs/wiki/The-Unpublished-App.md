# The Unpublished App

**None of this page is on the published site.** The Next.js application in `src/` is the project's older product. It is not deployed at myklob.github.io, no number it computes reaches a published page, and a reader of the site never sees it (README.md:12, "the older product, which is not published"; README.md:76). What readers use is the static site built by `tools/static-site/` ([[A Tour of the Site]]). This page is for a developer who opens `src/` and wants to know what is there, what it computes, and how it is kept honest.

The app can be run on your own machine ([[Contributing and Setup for Developers]]) and deployed to Vercel with Postgres by following [`docs/DEPLOYMENT.md`](https://github.com/myklob/ideastockexchange/blob/master/docs/DEPLOYMENT.md).

## What is in it

The stack is Next.js 16 with the App Router, React 19, Prisma 7 (SQLite on your machine, Postgres in production), Tailwind v4 and Vitest (README.md:5; CLAUDE.md, "Project Stack"). On `master` it has 74 page routes, 70 API routes and 112 database models (counted from `src/app/**/page.tsx`, `src/app/api/**/route.ts` and `prisma/schema.prisma`).

### Page routes

| Group | Routes |
|---|---|
| Beliefs | `/beliefs`, `/beliefs/[slug]` (the app's belief page), `/beliefs/[slug]/interests`, `/beliefs/set-aside-distractions-for-real-solutions` (a bespoke page that predates the canonical layout) |
| Arguments | `/arguments/[id]/linkage` (an edge's linkage sub-debate), `/arguments/[id]/score` (how an edge's impact was derived, factor by factor) |
| Scores explained | `/algorithms` and sixteen explainers: assumptions, belief-equivalency, combine-similar-beliefs, decision-leverage, evidence-scores, fallacy-detection, importance-score, linkage-scores, media-truth-score, objective-criteria, reason-rank, reason-rank-vs-pagerank, strong-to-weak, topic-overlap, truth-scores, unique-scores; `/how-it-works` |
| Work queue | `/leverage` |
| Topics | `/topics`, `/topics/[slug]`, `/topic/[id]` (redirect), `/debate-topics`, `/debate-topics/[slug]`, `/debate-topics/new` |
| Cost-benefit | `/cba`, `/cba/[id]`, `/cba/about` |
| Equivalence | `/equivalence`, `/equivalence/[slug]` |
| Media | `/media`, `/media/[id]`, `/media/[id]/quality`, `/media/why-pro-con-media`; `/books`, `/books/[id]` (legacy) |
| Agents and conversations | `/audit`, `/batches`, `/batches/[id]`, `/agent-forum`, `/conversations`, `/demo` |
| Markets | `/markets`, `/markets/[contractId]`, `/prediction-markets-comparison` |
| Specialised pages | `/product-reviews`, `/product-reviews/[slug]`, `/product-reviews/categories`, `/candidate-evaluation`, `/law/[id]` |
| Games | `/battlefield`, `/arena`, `/arena/spectate` |
| Protocol demo | `/protocol`, `/protocol/[id]` |
| About the project | `/`, `/faq`, `/problems` and six problem pages, `/solutions`, `/search`, `/contribute`, `/contact` |

### API families

| Family | What it serves |
|---|---|
| `/api/beliefs`, `/api/beliefs/[id]` and its `arguments`, `evidence`, `history`, `leverage`, `outline`, `propagate`; `/api/beliefs/equivalency` | Beliefs as JSON (the iOS and Android Browse tabs read these), score history, a propagation dry run or run |
| `/api/arguments/[id]/linkage`, `importance`, `fallacy-claims`; `/api/fallacy-claims/[id]/votes` | Linkage and importance sub-debates and structured fallacy claims |
| `/api/scoring`, `/api/scoring/propagate-all` | Every score for a belief; a full recompute |
| `/api/cba/[id]` with `items`, per-item `likelihood` and `export` | The cost-benefit engine |
| `/api/equivalence`, `/api/equivalence/[slug]` and its `score`, `/api/equivalence-candidates/[id]/votes` | Equivalence scorecards and merge votes |
| `/api/topics`, `/api/debate-topics` (with `generate`), `/api/product-reviews`, `/api/evidence/[id]`, `/api/criteria/[id]/debate`, `/api/contributors/[userId]/track-record`, `/api/books` | The rest of the content |
| `/api/leverage` | The work queue as JSON |
| `/api/v1/ingest`, `/api/v1/forum/*`, `/api/v1/conversations/*`, `/api/v1/suggestions/*` | Agent participation, behind agent keys (below) |
| `/api/v1/market/*`, `/api/v1/oracle/snapshot`, `/api/v1/epoch/run` | The play-money market layer (below) |
| `/api/battlefield/*` | The games |
| `/api/health` | Whether the database is reachable and seeded |

Every keyless write route has to start with a guard from `src/lib/public-guard.ts`: `guardPublicWrite` (a per-client limit, and a switch that pauses every anonymous write), `requireOperatorSecret` (a bearer secret for recompute, destructive and cron routes, failing closed in production) or `guardMarketWrite` (`public-guard.ts:67`, `:99`, `:122`; CLAUDE.md, "Public write routes").

## How the app scores

The app runs its own engine, `src/core/scoring/`, which differs from the published site's in several ways that matter. The table under "Where the numbers come from" on [[Home]] lays them side by side; the short version is that the app scores a belief as the pro share of argued impact, so listing an unargued reason does raise its score, which the published site's rule does not allow. Each formula has its wiki page, labelled by engine: [[ReasonRank: Google's PageRank for Arguments]] (part three), [[Truth Score]], [[Linkage Scores]], [[Evidence Verification Score (EVS)]], [[The Redundancy Problem]], [[Confidence Stability Scores]], [[Likelihood of Costs and Benefits]] and [[Media]]. The app's belief page, section by section, is on [[Reading a Belief Page]]. Scores recompute upward after a write through `propagateBeliefScores` (`src/lib/propagate-belief-scores.ts:321`), and seed scripts never write a score: the last seed, `prisma/seed-propagate.ts`, computes them all (CLAUDE.md, "Scores are never seeded").

Three pieces have no wiki page of their own:

**Decision Leverage and the work queue.** For each argument edge under a belief, how much of the conclusion's score is still at stake on it. Transmission weight is `|linkage| x importance x uniqueness x 0.5^depth` (`computeTransmissionWeight`, `src/core/scoring/decision-leverage.ts:216-223`; `DEPTH_ATTENUATION = 0.5`, line 75). Open range is a weighted mean of four gaps: evidence 0.40 (one minus the child's grounding), linkage 0.25, scoring 0.15 (1 when the child has no score) and examination 0.20 (`GAP_WEIGHTS`, lines 78-83; `computeResolutionGaps`, lines 226-241). Leverage is `weight x openRange x 100` (line 289). The belief page shows it as section 1c, `/leverage` ranks every unsettled edge in the corpus, and `/api/leverage` and `/api/beliefs/[id]/leverage` serve it as JSON. It adds no database fields.

**Evidence Grounding.** How much of a belief rests on evidence anywhere beneath it: `raw = Σ tierWeight x |linkage|` over its own evidence plus `Σ |linkage| x grounding(child)` over its argument edges, and `grounding = raw / (raw + 1)`, so zero evidence anywhere reads 0 however many arguments pile up (`src/core/scoring/grounding.ts:13-16`, `computeGroundingScore` at line 80). The belief index, topic pages and Decision Leverage read it.

**The denominator (contrast class).** A pro-minus-con score "floats free until you divide it by something, and the right something is the rival claim" ([`docs/THE_DENOMINATOR.md`](https://github.com/myklob/ideastockexchange/blob/master/docs/THE_DENOMINATOR.md)). Justification is `J = (Pro - Con) / (Pro + Con)` (`src/core/scoring/contrast-class.ts:41-45`); the truth share is `Pro / (Pro + Con)`, null with no argued weight (lines 52-56); and against rival options, the opportunity-cost value is the option's score minus the best rival's, undefined with no rival (lines 92-98). The belief page shows it in its Contrast Class section.

## Agents: what an AI may file, and what it may not

The app accepts work from AI agents as decomposed claims with a linkage check, evidence provenance and a rationale for every move, never as conclusions ([`docs/AI_AGENT_INTEGRATION_SPEC.md`](https://github.com/myklob/ideastockexchange/blob/master/docs/AI_AGENT_INTEGRATION_SPEC.md); README.md:98-144).

- **Keys.** An agent authenticates with a bearer key prefixed `ise_agent_`; only its SHA-256 hash is stored, and the agent's identity is provenance, never an input to a score (`src/lib/agent-auth.ts:1-22`). `npx tsx scripts/create-agent.ts --name ... --operator ...` mints one; `scripts/ingest-batch.ts` posts a batch to `/api/v1/ingest`.
- **No scores.** Any field named score, strength, weight, impact, likelihood, rank, EVS, truth, importance or linkage, or ending in "score" or "rank", is refused with the "audit lock" message; the one number accepted is the author's provisional estimate inside the five-step linkage check (`src/lib/agent-ingest/validate-claim.ts:20-26`; `contract.ts:12-19`). A bare topic label, a fragment and a placement with no five-step check are refused by name (`FAILURE_MODES`, `contract.ts:27-46`).
- **Inspectable.** `/audit` and `/batches/[id]` show every part of an agent's work. The agent forum is "a lobby, not a ledger": nothing in it affects any score, ranking or market price (`contract.ts:21-25`). An automated fallacy detector on ingest drafts counter-arguments and changes no score (`src/lib/agent-ingest/fallacy-detector.ts:9`).
- **Conversations.** `/conversations` imports chatroom and forum threads and mines candidate arguments from them; `/demo` lets anyone paste a thread and review candidates into a belief page, keyless but capped (30 messages, 6,000 characters, 200 imports a day; `src/lib/conversations/demo-caps.ts:4-9`). Imported conversations never affect any score, ranking or market price; a candidate becomes an argument only through the audited ingestion path (`src/lib/conversations/contract.ts:12-15`).
- **A speed bump for people too.** When a person posts a new reason, it is compared with the reasons already on the belief: overlap of 0.5 or more is stored as an equivalence candidate for the uniqueness discount to price later, and 0.8 or more asks the poster to acknowledge the existing row first (`src/lib/posting/drift-guard.ts:1-6`; thresholds at `src/lib/agent-ingest/similarity.ts:58`, `:65`).

## The play-money market

The README describes a market in which users invest **IdeaCredits** through a constant-product market maker (README.md:36-38, :80). That is the **retired first generation**: its tables (`Claim`, `LiquidityPool`, `Share`, `Trade`, from `prisma/schema.prisma:10`) are read today only by the legacy books service (`src/features/books/services/book-service.ts:111`).

What the app carries now is the belief-score market layer ([`docs/MARKET_LAYER_SPEC.md`](https://github.com/myklob/ideastockexchange/blob/master/docs/MARKET_LAYER_SPEC.md)), played with play money:

- **Contracts** are binary bets on where a belief's engine score will land at the next monthly snapshot. A new market is made by a logarithmic market scoring rule (LMSR; `src/lib/markets/lmsr.ts:1-13`) and graduates to an order book matched by price and time, where a trader never crosses their own resting order (`matching.ts:1-11`).
- **Epochs** are calendar months. The snapshot is taken at 23:59:59.999 UTC on the last day, and every score-affecting write is refused from 23:50 to 00:10 UTC around it (`epoch.ts:1-9`). Settlement is arithmetic against the snapshot and pays 1.0 per winning share (`settle.ts:1-6`, `:164`). The snapshot's scoring function is versioned and its inputs archived, so anyone can rerun it (`engine.ts:1-14`).
- **The cron** calls `/api/v1/epoch/run` daily at 00:15 UTC (`vercel.json`), behind the operator secret; `npm run epoch:run` does the same by hand.
- **The oracle** at `/api/v1/oracle/snapshot` signs snapshot rows with Ed25519 so outside markets can settle against them; it only reads (`oracle.ts:1-12`).
- **The price feed** forecasts the score as `Normal(current, sigma^2 x t)` for display only, never for settlement or scoring (`forecast.ts:1-9`).
- **Off by default in production**: market writes need `MARKET_WRITES_ENABLED=1` (`public-guard.ts:118-129`; `.env.example`).

**The firewall: scores go to the market, nothing comes back.** `tests/unit/lib/markets/market-firewall.test.ts` scans the source both ways: market code never writes the argument graph, and scoring code never reads market tables. The published site's play money (`market.py`) follows the same rule ([[Votes Are Shown, Never Scored]]).

## Other features

- **Battlefield and arena.** Games over belief scores, in `src/lib/battlefield.ts` and `src/lib/arena-tank.ts`. Every rule is on [[Games and Gamification]].
- **wikiLaw.** `/law/[id]` diagnoses a law (its operating assumptions, purpose gap, evidence audit, stakeholder ledger) from static example data in `src/features/legal-framework/data/example-laws.ts`; there is no database behind it (`src/app/law/[id]/page.tsx:3`).
- **Product reviews.** A product's score is 0.70 x its belief's truth score + 0.15 x average evidence tier + 0.15 x performance comparison (`src/core/scoring/product-review-scoring.ts:27-30`, `:88-90`). See [[Template: Product Review]].
- **Candidate evaluation.** `/candidate-evaluation` renders the template with criteria defined for the office before any candidate is compared ([[Template: Candidate Evaluation]]).
- **The AI topic generator.** `/debate-topics/new` writes every section of a debate topic page with a configured model provider (`src/features/debate-topics/ai-generator.ts:1-7`). In production it is off unless `AI_GENERATION_ENABLED=1` (`public-guard.ts:133-135`). See [[The AI Framework and Developer CLIs]].
- **Spectrum coordinates.** The belief API converts stored positivity (-100 to +100), specificity and claim strength (0 to 1) into a public shape: valence -5 to +5, specificity 1 to 10, intensity 1 to 5 (`src/features/belief-analysis/spectrum-coordinates.ts:1-15`).
- **The evidence-store bridge.** A topic page's ledger row linked to an engine Evidence node reads its quality, linkage and standing at read time, so falsifying the node flips the row to FALSIFIED and zeroes its contribution to the belief (`tests/integration/evidence-bridge.test.ts:1-8`).

## How it is kept honest

**Six firewall tests** scan the scoring code for things that must never reach a score: engagement (`tests/unit/core/engagement-firewall.test.ts`), escalation (`escalation-firewall.test.ts`), the market (`tests/unit/lib/markets/market-firewall.test.ts`), the agent forum (`tests/unit/lib/agent-ingest/forum-firewall.test.ts`), imported conversations (`tests/unit/lib/conversations/conversation-firewall.test.ts`) and the games (`tests/unit/lib/games-firewall.test.ts`).

**CI.** Since `app-check.yml` landed, every pull request that touches `src/`, `tests/`, `prisma/`, `scripts/`, `examples/ise-zoning/` or the app's configuration runs `prisma generate`, then `tsc --noEmit`, `npm run lint`, `npm test` (every Vitest file, the integration tests included) and the page/edge contract check (`.github/workflows/app-check.yml:11-27`, `:50-67`). It deploys nothing. Earlier wiki drafts and the November audit say no CI runs the app's tests; that was true until this workflow.

**The seed-corpus pins.** `tests/integration/seed-corpus-pins.test.ts` seeds a temporary database and pins the numbers docs and wiki pages quote from the seeded corpus (the Finland pilot evidence on the basic-income belief is falsified, and the retraction propagates), so a change that shifts them fails loudly; whoever updates the pins must update every sentence that quotes them (lines 1-11). It runs under `npm test`.

## Scripts and data

`npm run` scripts (`package.json`): `dev`, `build`, `start`, `lint`, `test`; `db:generate`, `db:push`, `db:migrate`, `db:reset`; `db:seed` (sixteen scripts in order, ending with `seed-propagate.ts`), `db:seed-reviews`, `db:seed-markets`, `db:seed-constitution`, `db:bootstrap` (`prisma db push` and the full seed chain); `epoch:run`; `scan:duplicates` (a corpus-wide duplicate scan that stores equivalence candidates and scores nothing); `ise:score` ([[Reference Implementations]]); `html:generate` and `html:sample` (static HTML from a database belief; the sample writes `generated/belief-pages/`). Other scripts in `scripts/`: `verify-provenance.ts` (checks DOIs against CrossRef and records the verified tier, writing no score), `sync-external-markets.ts` (suggestion-only links to outside markets, never a score), `set-prisma-provider.mjs` (switches the schema between SQLite and Postgres by `DATABASE_URL`), and two shell scripts that open GitHub issues in bulk. `.github/workflows/bootstrap-database.yml` pushes the schema and seeds a production Postgres database by hand.

The 112 Prisma models fall into groups, in schema order: the retired prediction market; belief analysis (beliefs, arguments, the linkage sub-debate, fallacy claims, evidence, objective criteria, values and interests, assumptions, costs and benefits, media, law, mapping, definitions, predictions); the automated CBA engine; belief equivalence; topic hubs; debate topics; product reviews; AI agents and the forum; conversations; and the belief-score market layer.

## The mobile shells and the installable web app

- **iOS** (`ios/`, SwiftUI): four tabs, Browse, Portfolio, Top 10 and Web (`ios/Sources/App/RootView.swift:21-41`), with a $10,000 fake-money trading game on belief scores (`ios/README.md:6`). CLAUDE.md still says two tabs.
- **Android** (`android/`, Jetpack Compose): the same game, a share priced at `max(0.01, quality x 100)` (`android/README.md:31`). It is a committed native project; CLAUDE.md's note that the Android project is not committed refers to the older plan for a wrapper generated with Bubblewrap.
- Both talk to the app's API at a base URL that defaults to `https://ideastockexchange.com` (`ios/README.md:27`, `android/README.md:78`), so they need a deployed copy of this app; they do not read the published site.
- **PWA.** `public/manifest.webmanifest` makes the web app installable; its icons are solid-colour placeholders from `tools/generate-icons.mjs`.
- **Placeholders to fill before a store listing:** the Apple Team ID (`TEAMID` in `public/.well-known/apple-app-site-association:6`) and the signing key's SHA-256 fingerprint (`public/.well-known/assetlinks.json:8`). Roadmaps: `docs/IOS.md`, `docs/ANDROID.md`.

## Where this lives

`src/app/` (routes), `src/core/scoring/` (the engine), `src/lib/` (agents, markets, conversations, guards), `prisma/schema.prisma`, `scripts/`, `tests/`, `.github/workflows/app-check.yml`, `ios/`, `android/`, `public/`; specifications in `docs/AI_AGENT_INTEGRATION_SPEC.md`, `docs/MARKET_LAYER_SPEC.md`, `docs/THE_DENOMINATOR.md`, `docs/DEPLOYMENT.md`.
