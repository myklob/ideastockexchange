# Team Instructions: Building the Exchange for the Price of an Argument

**For:** the scientists and programmers building the Idea Stock Exchange market.
**From:** Mike Laub (owner).
**Status:** working instructions. Where this document and code disagree, the code and its tests describe what
exists; this document describes what to build next and why.

---

## 1. What you are building, in one page

People bet on where a belief's score will be at the end of the month. The score is not a poll and not a price.
It is computed by a published algorithm from a structured tree of reasons to agree and disagree, the evidence
under them, and how well each reason actually bears on its conclusion.

Polymarket and Kalshi price whether something will happen in the world. We price whether an argument will
survive scrutiny. On their sites news moves the price. On ours the price moves only when the argument tree
changes: a new reason, better evidence, a refutation, a demonstration that a reason is irrelevant or repeats
another. So the only way to win a bet is to do, or predict, better reasoning than the other side.

That is the whole design. People on both sides of a question are paid to find the strongest case for their side
and the weakest point in the other's. We do not take a side. We write the referee (the scoring algorithm),
publish it in advance, and earn a fee on every trade.

The plan in brief:

- Start with a handful of beliefs and play money. Add beliefs every month.
- Every month: freeze the argument tree, run the algorithm, publish every score, settle every contract.
- Announce each algorithm change before it takes effect, so traders can bet on the algorithm too.
- Make money from transaction fees once real money is legal for us, and not before.

## 2. What already exists (read before writing code)

More is built than most newcomers assume. Do not rebuild any of this.

| Piece | Where | State |
|---|---|---|
| Market layer: LMSR pricing, order book after graduation, fees, margin, bundles | `src/lib/markets/`, `docs/MARKET_LAYER_SPEC.md` | Built, play money, tested |
| Monthly epochs, graph freeze, immutable snapshots, settlement, payout | `src/lib/markets/epoch.ts`, `settle.ts`, `scripts/run-epoch.ts` (`npm run epoch:run`) | Built |
| Contract types: score above/below, algorithm-change meta-markets, platform-failure | `MarketContract` in `prisma/schema.prisma` | Built |
| Signed oracle so outside markets can settle on our snapshots | `src/lib/markets/oracle.ts`, `/api/v1/oracle/snapshot` | Built |
| The firewall: market data never reaches a score | `tests/unit/lib/markets/market-firewall.test.ts`, `tools/static-site/test_market.py` | Enforced in CI |
| Manipulation monitors (near-threshold editors, wash trading) | `settle.ts` | Built; flags go to humans |
| The published scoring engine: recursive truth, linkage, importance, uniqueness, evidence priors, sensitivity, duplicate detection | `tools/static-site/` (read its README) | Live at the published site |
| The app's scoring engine (belief pages in Next.js) | `src/core/scoring/` | Live in the app |
| Belief page structure: pros/cons, evidence, assumptions, interests, cost-benefit, objective criteria, falsifiability | `docs/BELIEF_PAGE_RULES.md`, `templates/belief-analysis-template.html` | Canonical |
| Play-money shares and prediction pools on the static site | `tools/static-site/market.py` | Live; price = truth score |

What is **not** done, and is the work in this document:

1. **Contracts settle on a placeholder.** `src/lib/markets/engine.ts` (`reasonrank-provisional-v0.1`) reads only
   a belief's direct arguments. It does not recurse, does not read evidence, linkage pages, or uniqueness. The
   engine that does all of that is `tools/static-site/score_reference.py`. Connecting the real engine to
   settlement is job one (section 5).
2. **The trading app is not publicly deployed.** The static site is the one live surface, and it has no server, so
   it cannot run an order book. `docs/DEPLOYMENT.md` is the runbook.
3. **No operating cadence.** The code can run an epoch; nobody has defined the month: when contributions stop
   counting, when the next algorithm is announced, which beliefs are listed.
4. **No evidence that the score tracks truth.** This is the science team's job (section 9). Without it we are a
   casino with extra steps.
5. **Real money** needs lawyers before it needs code (section 12).

## 3. Rules that cannot break

These are settled. A change that violates one is a bug, however good the reason sounds.

1. **The firewall.** Prices, volume, positions and trader identities never feed any score. Data flows one way:
   the engine publishes, the market reads. A billion play dollars on a false claim moves its score by nothing.
   The firewall tests scan both directions; keep them passing.
2. **No number without an argument behind it.** No score is seeded, typed in, or asserted by a model. A number
   an AI produced may enter a score only if it has its own page arguing it, like every other factor.
3. **Only evidence moves a score off neutral.** In the published engine a tree with nothing cited reads exactly
   0.50 at every level, forever (`test_argument_alone_can_never_leave_the_neutral_point`). This is the property
   that makes the market honest: you cannot talk a price up, you have to bring evidence.
4. **Every settled score is reproducible.** Snapshot = archived inputs + algorithm version. Anyone can rerun it
   and get the same number to the last decimal. If a settlement cannot be reproduced, it does not settle.
5. **Algorithm changes are announced before they take effect and never apply retroactively.**
6. **Votes, reputation, and popularity never decide validity.** They may decide what gets attention and in what
   order the review queue is read. No scorer reads user data. (This overrides any proposal to "weight
   contributions by reputation." Weight the review queue, not the score.)
7. **Quality is ranked, not gated.** Weak arguments are argued down or ranked low, never deleted. Every drafted
   reason stays on the record.

## 4. Decisions for week one

Each has a recommendation. The team lead confirms or changes each one in writing in this file before Phase 0
code lands.

**4.1 Which number settles contracts.** The published site leads each belief with two numbers: the
count-every-reason tally (`tally.py`) and the argued truth score (`score_reference.py`) beside it.
*Recommendation: settle on the argued truth score.* The tally counts volume, which is right for showing readers
the weight of reasons, but a contract settling on volume pays whoever posts the most rows, and spam becomes the
winning strategy. The argued score only moves with evidence (rule 3), so it pays the people who bring evidence.
Print the tally beside every contract; list tally contracts later only if the team can show they are not
spam-driven.

**4.2 Score scale.** Contracts and code use 0 to 1. Display may use -1 to +1 (`2 x score - 1`, so 0 is a dead
heat). Pick one display scale for the whole UI and never mix them on one screen.

**4.3 Contract shape.** Today each threshold is its own two-outcome LMSR market. Several thresholds on the same
belief priced independently can contradict each other (a higher price for "above 0.60" than for "above 0.50").
*Recommendation: one multi-outcome LMSR market per belief per month over ranges* (0.00-0.10, ..., 0.90-1.00),
which is coherent by construction, with "above X" offered as a bundle of ranges (bundles exist). Worst-case
subsidy for `n` outcomes is `b x ln(n)`: about 230 play dollars per belief per month at `b = 100`, `n = 10`.
`lmsr.ts` is two-outcome today; generalizing it is a Phase 0 task.

**4.4 The freeze.** The current freeze is 20 minutes around midnight. Two problems: rows accepted in the last
hours can swing a settlement before anyone can answer them, and once the graph is frozen and the algorithm is
public, the settlement value is computable by anyone, so trading after the freeze rewards whoever runs the
script first. *Recommendation:* a contribution cutoff three days before the boundary; trading halts at the
cutoff; the last three days are for reviewing submissions made before the cutoff, with every accept or reject
published with its reason. Make the cutoff a parameter in `epoch.ts`.

**4.5 Who is an insider.** *Recommendation:* anyone who can accept or reject submissions, run fact-checks, or
change the algorithm may not hold a position in a belief they acted on that month, and the algorithm authors
may not trade at all in the month a change they wrote takes effect. Publish the list of insiders each month.

## 5. The scoring engine (science and backend)

### 5.1 The formula, in the form the code already uses

The proposal "Belief score = sum of (argument score x linkage x decay)" is already the engine's shape. Each row
under a page contributes

```
sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness
```

where `sign` is +1 for a reason to agree and -1 for a reason to disagree, `Truth` is the truth score of the
reason's own page (computed the same way, recursively), and Linkage, Importance and Uniqueness are each the
score of a page arguing that factor, or a labelled default when nobody has argued it yet (linkage starts
trusting at 1 and is argued down). A page's argued truth is then

```
truth = (POS + w x p0) / (POS + NEG + w)
```

with POS and NEG the summed positive and negative contributions, and `p0`, `w` the evidence prior the page
declares (`evidence.py`). That share is the average of two parts, logical validity (the reasons alone) and
verification (the findings and predictions alone), each weighted by what stands behind it. Finally logical
validity, and not the total, is held at the weakest load-bearing premise that has been argued or sourced.

**Decay with distance.** There is no explicit `1/n` term. Influence fades with depth already, because every
multiplier is at most 1 and `(2 x Truth - 1)` shrinks toward 0 at each level. A `1/n` or `0.5^(n-1)` term is a
candidate rule, not a requirement: implement it as a published variant, run both on every real belief, and
adopt it only if section 9's tests say it tracks truth better. (`src/core/scoring/cba-scoring.ts` uses
`0.5^(d-1)` for cost-benefit; the owner wants such differences reconciled deliberately, not by drift.)

### 5.2 Job one: put the real engine behind settlement

**Status (December 2026): done for contracts on published pages.** `src/lib/markets/page-engine.ts` is the
port; it passes `conformance.py` and reproduces all 7,141 published pages bit for bit. Contracts take a
`pageKey`, snapshot as `ise-argued-truth-v1.0` with a per-page archive, and refuse to settle when the port
and the site disagree. Still open: pinning a snapshot to the last site build before the boundary (it reads
the build current when the job runs), and the cutoff in decision 4.4. See `docs/MARKET_LAYER_SPEC.md`.
The steps below are kept as the record of what was required.

1. Define the snapshot input as the published site's two tables (`pages`, `edges`) restricted to the subgraph
   reachable from the belief, plus the constants and evidence tiers. That is the graph archive.
2. Make the settlement engine a version of `score_reference.py`'s rule. Either call the Python reference in the
   epoch job or port it to TypeScript in `engine.ts`. If you port it, it must pass `tools/static-site/conformance.py`
   (the cross-implementation contract: a fixed corpus and its expected numbers). A port that passes conformance
   is the same engine; one that does not is a sixth engine, which the repo forbids.
3. Bump `SCORING_ALGORITHM_VERSION`. Old snapshots keep pointing at v0.1; nothing is rescored.
4. `recomputeFromArchive` must reproduce every new snapshot exactly. Add an integration test that settles an
   epoch on the real engine and reruns it from the archive.
5. Publish the archive with each snapshot (JSON export) so outsiders can verify settlement without our servers.

### 5.3 Versioning rules

- Version names are `ise-<rule>-vMAJOR.MINOR`. MAJOR changes can move any score; MINOR may not move any listed
  belief's settled score by more than 0.005 (prove it with the backtest).
- A version is a git tag plus a changelog entry plus a backtest table (section 6, day 1).
- Never edit a released version. Fix forward.

## 6. The monthly cycle

Epoch N is calendar month N. All times UTC.

| When | What happens | Who |
|---|---|---|
| Day 1, 00:10 | Epoch N-1 snapshots run and contracts settle (`npm run epoch:run`). Scores, archives, and payouts published. | Backend (automated) |
| Day 1 | Contracts for epoch N open (if not already). New beliefs for epoch N+1 announced. | Product |
| Day 1 | **Algorithm for epoch N+1 announced:** tagged code, changelog, and a backtest table showing every listed belief's current score under the current version and under N+1's. Meta-market contracts on the change open. | Science |
| Days 1 to cutoff | Contributions: reasons, evidence, refutations, linkage and uniqueness challenges, duplicate merges. Each counts from the moment it is accepted. Live scores update continuously on the belief pages so traders can see where things stand. | Everyone |
| Cutoff (3 days before month end, 23:59) | Score-affecting submissions stop counting for epoch N (later ones count for N+1). Trading on epoch N halts. | Automated |
| Last 3 days | Review of submissions made before cutoff. Each decision published with its reason. The candidate frozen graph is published so anyone can compute the settlement in advance. Settlement dry run. | Editors, backend |
| Month end, 23:59:59.999 | Boundary. | |

The announcement on day 1 of N-1 gives at least four weeks' notice before an algorithm settles anything,
which exceeds the spec's two-week minimum. That is deliberate: the announcement doubles as a pre-registration
(section 9.3).

**Listing beliefs.** Start with 5 to 10 beliefs. Add 3 to 5 a month. List only beliefs that already meet the
published completeness bar (`publish.CORE_BAR` in `tools/static-site/publish.py`: reasons both ways, evidence,
objective criteria, predictions or a falsifiability test, costs and benefits, interests). Drafts stay published
and rankable; they are just not tradable. Prefer beliefs that are contested, have evidence available on both
sides, and that people care about.

## 7. The market (quant and backend)

Most of this is built. Remaining work:

1. **Multi-outcome LMSR** per decision 4.3, with "above X" and "below X" as bundles of ranges.
2. **Cutoff and trading halt** per decision 4.4, replacing the 20-minute window.
3. **Contract generator:** on listing, create the month's range market for each belief automatically, with `b`
   set from expected volume.
4. **Linkage contracts.** "Reason A supports belief B" is already a page of its own (the linkage page,
   `/arguments/[id]/linkage`) with its own argued score. A linkage contract settles on that page's score at the
   boundary, exactly like a belief contract. It never sets the linkage score: the firewall applies to linkage
   too. Market odds on linkage may be printed beside the argued linkage, like votes are.
5. **Fees.** Keep the 100 bps taker fee. In the play phase, report "fees that would have been earned" every
   month; that is the revenue metric that tells us whether the business works.
6. **Subsidy accounting.** Report monthly maker loss against fees per market. Raise `b` only where fees cover it.
7. **Contributor rewards (play money).** At settlement, measure each accepted row's effect on the settled score
   by leave-one-out on the archived graph (reproducible, and it reads only scores, so it respects the
   firewall). Pay a share of that month's fees to contributors whose rows moved a score and survived the
   month. `src/core/scoring/decision-leverage.ts` already ranks edges by what is at stake on them; build on it.
8. **Divergence display.** Show the market's implied score beside the engine's live score on every belief page.
   The gap is the most interesting number on the site: it says where traders think the argument is about to go.

## 8. Defending against garbage

People will submit "grass is green, therefore legalize drugs." They will also post the same point ten ways,
run sockpuppets, and try to move scores near a threshold. Defenses, in order of importance:

1. **The evidence rule** (rule 3). Unsupported argument cannot move a score. Garbage costs effort and earns
   nothing.
2. **Linkage.** A reason that does not bear on its conclusion is argued down on its linkage page and its
   contribution goes toward zero, because linkage multiplies.
3. **Uniqueness.** `tools/static-site/similarity.py` flags overlapping claims transparently (lexically, with
   published thresholds). The weaker of two overlapping siblings has its uniqueness lowered to the share it
   does not repeat, so a point made three ways counts about once. Prefer transparent methods; an embedding
   model's similarity is a number a model asserted (rule 2).
4. **Standalone check.** Every claim must make sense on its own page (`standalone.py`). This blocks most
   vague filler.
5. **Fallacy flags are questions, not penalties.** `fallacy.py` flags a possible fallacy; the flag becomes a claim
   argued like any other and moves nothing by itself.
6. **Intake review.** Early on, every contribution goes through human review (the static site already routes
   contributions through GitHub issues and pull requests). Reputation decides the order of the queue, not the
   outcome.
7. **Insider rules** (decision 4.5) and the existing settlement monitors. Flags go to humans; they are never
   settlement inputs.
8. **Sockpuppets** matter less here than elsewhere, because votes and accounts do not move scores. They matter
   for trading limits and contributor rewards; handle with account age, rate limits, and (real-money phase
   only) identity verification.

Brigading, meaning many traders improving the graph for their side, is not an attack. It is the product working.
If the engine cannot survive adversarial contributors, fix the engine; do not add market-side censorship.

## 9. Proving the score tracks truth (science team)

This is what separates us from a betting site. Every month, publish a short report with these measurements.

**9.1 Calibration on outcomes.** Some beliefs carry dated predictions that eventually come true or false
(`predictions.py`, `outcome.py`). Treat the belief's score before the outcome as a probability and measure the
Brier score and calibration curve across all resolved predictions. This is the primary metric. It needs volume,
so list beliefs with near-term testable predictions early.

**9.2 Known-answer benchmark.** Maintain a held-out set of beliefs whose answers are settled (well-established
findings, debunked claims, and some deliberately tricky ones). Build them with the same process as any belief,
without telling contributors which are benchmarks. Report how often the engine lands on the right side, and by
how much.

**9.3 Pre-registered algorithm changes.** Every proposed change states its hypothesis and the metric it should
improve before it ships (the day-1 announcement). After it settles a month, report whether it did. Changes that
do not improve 9.1 or 9.2 are reverted in the next version.

**9.4 Manipulation cost.** Each month a red team tries to move a listed score past a threshold with garbage:
duplicates, irrelevant reasons, weak sources, sockpuppets. Report how far they moved it and at what effort. The
target is that moving a score requires real evidence.

**9.5 Sensitivity.** For every listed belief, publish which single input would change the answer
(`sensitivity.py`). A belief whose score hangs on one unexamined premise should be flagged to contributors, not
traded blindly.

**9.6 Rule comparisons.** The owner's standing direction: when a better rule is proposed, publish it beside the
current one and compare them on real pages rather than replacing the current rule unseen. The tally versus the
argued score is the model for this (the method page recomputes the comparison on every build).

## 10. Team and responsibilities

A founding team of eight to ten:

| Role | Count | Owns |
|---|---|---|
| Scoring scientist (lead) | 1 | Algorithm versions, conformance, the monthly science report |
| Research scientist / statistician | 1 | Calibration, benchmark set, red-team design, sensitivity |
| Quant / market engineer | 1 | LMSR generalization, contract generator, subsidy and fee accounting |
| Backend engineers | 2 | Engine-to-settlement bridge, epoch job, deployment, archives, oracle |
| Frontend engineer | 1 to 2 | Belief page (the product; follow `docs/BELIEF_PAGE_RULES.md`), trading UI, divergence display |
| Data engineer | 1 | Duplicate detection, fact-check pipeline (`tools/static-site/factcheck/`), exports |
| Editors / trust and safety | 1 to 2 | Intake review, insider list, manipulation flags |
| Legal and compliance (advisor) | part time | Real-money path |
| Product lead | owner | Listings, epoch announcements, priorities |

Scientists and editors are insiders under decision 4.5.

## 11. Roadmap with exit criteria

**Phase 0: weeks 1 to 4. Make settlement real.**
- Week-one decisions recorded in section 4.
- Real engine behind settlement (5.2), passing conformance and reproducing from archive.
- Multi-outcome LMSR and cutoff/halt implemented.
- App deployed per `docs/DEPLOYMENT.md`, reading the published site's exports for the listed beliefs.
- 5 to 10 beliefs listed.
- *Exit:* a dry-run epoch settles every contract on the real engine and an outsider reproduces every score from
  the published archive.

**Phase 1: months 2 to 4. Run live epochs on play money.**
- Three consecutive epochs on schedule, each with an algorithm announcement, settlement, and science report.
- Contributor rewards and divergence display shipped.
- *Exit:* three clean settlements with no unreproducible score; a measurable count of score-moving
  contributions per epoch; first calibration and benchmark numbers published.

**Phase 2: months 5 to 9. Grow.**
- 3 to 5 new beliefs a month; linkage contracts; algorithm meta-markets in regular use.
- Dispute protocol written and tested (the open question in `MARKET_LAYER_SPEC.md`): a trader who claims a
  miscalculation gets an independent rerun from the archive within 72 hours, and a published ruling.
- *Exit:* calibration better than a naive baseline (0.5 for everything, and the vote share) on resolved
  predictions; red-team cost rising month over month; play-money fee volume that would cover operating cost at
  a realistic conversion rate.

**Phase 3: real money. Gated on legal, not engineering.**
- In the United States, real-money event contracts are regulated by the CFTC; Kalshi operates as a registered
  exchange. Options include registering, partnering with a registered exchange that settles on our signed
  oracle (already built), or operating only where it is lawful. Get commodities and gaming counsel before any
  design work for this phase.
- Identity verification, deposits, withdrawals, jurisdiction gating, and audited settlement are required.
- *Exit:* counsel signs off in writing.

## 12. Definition of done for every change

- `npx tsc --noEmit` clean; `npx eslint` on touched files; `npm test` when scoring or market logic changes.
- Static site changes: its test suite and `conformance.py`.
- Firewall tests pass in both directions.
- Any score-affecting change carries a version bump, a changelog line, and a backtest table.
- No score is seeded; no number without an argued page; no deletion of drafted content.

## 13. What failure looks like

If we get this wrong we build another echo chamber, another forum, or another Polymarket clone. The signs:

- Scores move with trading volume or popularity (the firewall has a hole).
- Winning traders are the ones who post most, not the ones who bring evidence (wrong settlement number, or
  uniqueness is not working).
- Algorithm changes are made to move particular beliefs (governance capture; cut the meta-markets first).
- Nobody can reproduce a settlement (transparency failure; stop settling until fixed).
- The calibration report shows the score is no better than a coin flip or the vote share (the engine is not
  measuring what we claim; fix the engine before growing).

If we get it right, bad arguments lose money and fade, good ones earn and rise, and anyone can check the math.
