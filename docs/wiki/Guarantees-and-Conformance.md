# Guarantees and Conformance

This page is for anyone who wants to check the Idea Stock Exchange's numbers, port its rules to another language, or run a copy of the site with a rule of their own. It lists what the published engine promises, the test that fails if a promise is broken, and the small contract any implementation can be held to without reading this repository's source.

**Which engine.** Everything here is the **published site's** engine, [`tools/static-site/`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/README.md), whose scorer of record is `score_reference.py`. The unpublished Next.js app (`src/core/scoring/`) is held to its own unit tests, and the proposed page/edge model (`src/lib/ise-pages/`, unwired) to its own contract, covered at the end.

## The guarantees, and the test that pins each

The README keeps this list ([README, "The guarantees"](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/README.md)). A failure in any of these means a score moved for a reason that is not an argument or a finding, "and that needs a reason, not a fix to the test."

| Guarantee | Test |
|---|---|
| A reason nobody has argued adds exactly 0 | `test_engines.py:43` `test_argument_alone_can_never_leave_the_neutral_point` |
| Only evidence moves a page off its start | the same test |
| A premise nobody has argued holds nothing down | `test_engines.py:67` `test_an_unargued_premise_holds_nothing_down` |
| Truth stays in 0 to 1; a row adds at most 1 | `test_scoring.py:120` `test_every_truth_in_range`, `test_scoring.py:60` `test_contribution_is_bounded_by_one_in_magnitude` |
| No number is NaN or infinite | `test_invariants.py:114` `TestNoNumberIsUndefined` |
| A circular argument is refused, not scored | `test_engines.py:354` `test_a_cycle_is_refused_by_name_rather_than_by_running_out_of_stack` |
| The scorer walks a chain of any length | `test_engines.py:362` `test_a_chain_of_any_length_is_scored_without_the_stack` |
| The order rows are stored in changes nothing | `test_invariants.py:81` `TestOrderChangesNothing` |
| A claim listed twice on a page counts once | `test_invariants.py:52` `TestARepeatedClaimCountsOnce` |
| The same tables give the same site, byte for byte | `test_invariants.py:148` `TestTheSameTablesGiveTheSameSite` |
| Who added a row moves nothing | `test_invariants.py:208` `TestWhoAddedARowMovesNothing` |
| Who proposed a belief moves nothing | `test_invariants.py:231` `test_who_proposed_a_belief_moves_no_number` |
| Opening an empty linkage page moves no score | `test_invariants.py:175` `TestOpeningAFactorPageMovesNothing` |
| A row's kind of post (its tag) moves nothing | no scorer reads `tag`; `test_vocab.py` pins where each kind files |
| A claim that reads alike but says the opposite is never counted as a vote for the other | `test_intake.py`; `test_outline_file.py:990` `test_a_claim_turned_round_is_not_the_claim` |
| A vote moves nothing | `test_render.py:2731` `test_no_vote_moves_any_score` |
| A fallacy flag moves nothing | `test_fallacy.py:41` `test_a_flag_moves_no_score` |
| A computed similarity moves nothing | `test_similarity.py:91` `test_it_changes_no_score` |
| The count-every-reason rule moves nothing else | `test_tally.py:81` `test_it_moves_no_other_number` |
| Play money moves nothing | `test_market.py:222` `test_no_stake_moves_any_score`, `test_market.py:240` `test_no_scorer_reads_the_ledger` |
| A view prints only what the belief page prints | `test_views.py:109` `test_the_parts_never_reach_the_scorer`, and the page tests |
| Costs in different units are never added | `test_views.py:200` `test_two_units_in_one_category_print_no_total` |
| The outcome reading moves nothing else | `test_outcome.py:181` `test_it_moves_no_other_number_on_any_page` |
| Every port gives the same numbers | `conformance.py`, run in CI; `test_engines.py:462` `test_the_engine_of_record_conforms` |

The README names the count-every-reason rule "the second strength rule". It now leads every belief page's heading, and it still moves no other number: what a page passes to its parents is the argued truth score ([[Reading a Belief Page]]).

Two things the list does not promise, on purpose. Two different claims that say nearly the same thing still count twice until somebody argues the overlap on a uniqueness page: the duplicate detector flags the pair and moves nothing, because a lexical match is a guess about meaning ([[The Redundancy Problem]]). And independent findings that agree are not duplicates at all: replication raises a finding's weight through ERQ, which is the opposite of the uniqueness discount and is meant to be.

## The rule that keeps being rediscovered

The first guarantee is the one that matters most. A row contributes `sign x (2 x Truth - 1) x Conf x Link x Imp x Uniq`, so a page with no rows reads 0.50 and contributes nothing, so its parent reads 0.50, and by induction every page of an argument graph in which nothing is cited reads exactly 0.50 forever. Argument about argument never touches the world; only evidence does, by setting where a page's truth starts ([[Evidence Verification Score (EVS)]]). `test_argument_alone_can_never_leave_the_neutral_point` pins it. If it ever fails, something has been added that lets a score move without evidence, and CLAUDE.md asks for a reason, not a change to the test.

That rule governs the truth score, the number pages pass up. Since December 2026 the belief page leads with a second reading, the Score: the owner's count-every-reason rule as a signed sum, everything filed for less everything filed against, with the truth score beside it and read by nothing else (CLAUDE.md, "The rule that keeps being rediscovered").

## The conformance contract

[`conformance.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/conformance.py) states the whole contract in its docstring (`conformance.py:14-66`), so a port needs nothing else. In short:

**Input** is two tables, five constants and the evidence tiers, in the shape `export_db.py` emits:

- **Constants**: k = 1, UNARG = 0.5, DEFLINK = 1, DEFIMP = 0.5, DEFUNIQ = 1 (`CONSTS`, `score_reference.py:34`).
- **Tiers**: the **eighteen** evidence categories, each etype with its weight, carried in the corpus file.
- **Pages**: id, kind, and for a grounded claim its etype, erq and erp.
- **Edges**: page_id, section, side, claim_id, link_id, imp_id, uniq_id, bearing_id, attrs.

**The eight rules:**

1. **Starting point.** ESIW is the tier weight, or 0 when no type is named or the name matches no tier; p0 = 0.5 + 0.5 x ESIW x (2 x ERP/100 - 1); w = k x 2 x ERQ / (ERQ + 1). Absent fields read ERQ = 1 and ERP = 100. Three coercions are part of the rule: the etype is matched on its normalised name (so "Expert Claim" and "expert-claim" are the same tier), ERQ below 1 reads as 1, and ERP is held inside 0 and 100. A linkage or uniqueness page that names no tier starts at DEFLINK or DEFUNIQ instead.
2. **Confidence**, from seven structural components and their weights in `confidence.py`, with the ones that do not apply dropped and the rest renormalised ([[Confidence Stability Scores]]).
3. **A row's contribution**: sign x (2 x Truth(claim) - 1) x Confidence(claim) x Link x Imp x Uniq. A missing claim reads UNARG with confidence 0, so it contributes exactly 0; a missing factor page reads its constant.
4. **POS and NEG** over argument, evidence and prediction rows together, each row landing on the side its sign puts it. A claim read by more than one row on the same page and filed side counts once, at the contribution largest in magnitude.
5. **Argued truth** = (POS + w x p0) / (POS + NEG + w). **Belief score** = POS - NEG. On a belief or claim page the argued truth is also the average of two parts, each weighted by what stands behind it: **logical validity**, the same share over the argument rows alone, and **verification**, the same share over the evidence and prediction rows alone. The starting point sits in verification when the page names a source and in logical validity otherwise.
6. **Truth** = that average, with logical validity held at the smallest truth among load-bearing components that name a page and have something behind them. Verification is not held. While a component holds, the weight of logical validity is the one that keeps extra support from lowering the page and keeps a hold from raising it (`held_weight` in `score_reference.py`). With nothing held, Truth is the argued truth. A premise at exactly 0.5 with no source tier and nothing contributing either way holds nothing down; one at 0.5 because its source is split still holds.
7. **An importance page** reads the max over its listed interests of Truth x Linkage, or its own starting point when none is listed.
8. **A media page** computes quality from its argument rows by rule 5 and impact from its impact rows the same way.

**Compare to 1e-9** (`TOL`, `conformance.py:82`). Every number is a short chain of multiplications and one division, so any IEEE 754 double implementation lands within that.

### The corpus

`conformance/corpus.json` is 30 pages and 34 edges, built to exercise every rule at least once; `conformance/expected.json` is what they score. Run `python3 conformance.py --print` to see every page with its p0, w, confidence, truth and belief score. Some of the pages exist because a failure got past an earlier version of the contract:

- **Pages 17 to 21** exercise the three coercions. The SQL port of the starting-point rule agreed with the scorer on all 261 pages of the live corpus at the time and returned a truth starting point of 1.40 the first time it was handed a replication percentage of 150 (README, "Where each thing belongs"). A test checks that each of these pages differs from what a port skipping the coercion would produce.
- **Pages 22 to 24** cover branches where a rule should do nothing: an importance page with nothing listed, a premise better established than its conclusion (the cap is a minimum, not a replacement), and a premise in words with no page yet (which caps nothing rather than capping at zero).
- **Page 26** lists one reason three times; it counts once. **Pages 27 and 28** check that an empty linkage page reads the same as no linkage page. **Pages 29 and 30** pin the November 2026 change to the cap: an unargued premise holds nothing down, a split one still does.

### Running it

```
python3 conformance.py            check the engine of record against expected.json (prints "conforms")
python3 conformance.py --check    the same, alongside --print or --write
python3 conformance.py --print    show the corpus and its numbers
python3 conformance.py --write    rebuild corpus.json and expected.json after a deliberate rule change
```

(`conformance.py:274-289`.) A deliberate rule change arrives as a reviewed diff in `expected.json`; an accidental one arrives as a failing check. CI runs `--check` on every pull request that touches the site (`.github/workflows/check.yml:46`) and `--print --check` before every publish (`.github/workflows/pages.yml:72`). `test_gates.py:67` changes a rule on purpose and checks that the gate fails and prints the number it expected.

### The published contract

Both files are published beside the site, so a port can run the contract without cloning anything: [data/conformance_corpus.json](https://myklob.github.io/ideastockexchange/beliefs/data/conformance_corpus.json) and [data/conformance_expected.json](https://myklob.github.io/ideastockexchange/beliefs/data/conformance_expected.json) (`render_site.py:5606-5608`). [vocab.html#programs](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#programs) points anyone running their own copy at them, so a copy can say exactly where its rule differs ([[Data and Downloads]]).

### A port in SQL

`export_db.py` writes the starting-point rule as a SQL view, `page_start`, to show the non-recursive parts port in a few lines. `test_engines.py:568` `TestTheSqlPortIsTheSameRule` runs both on the same input, including the inputs the live tables never contain. The recursive part (a ratio over children, then a minimum) has to live in code; no recursive query can aggregate its way to it.

## The other gates

Four commands stand between a bad change and the live site, and `test_gates.py` breaks the thing each gate is for to check the gate says so usefully (README, "The gates"): `sync_content.py --check` (the workbook and the CSVs agree, printing the row, the column and both versions), `integrity.py content` (no circular argument, naming the loop), `conformance.py --check` (printing the number it expected), and the internal link count the render prints (naming the link it could not resolve). `check_assertions.py` fails its own workflow (`assertions.yml`, on every change to a test and nightly) if any assertion in the suite never ran, because "a check that can only pass is not a check."

## Other contracts in the repository

- **The page/edge model** (`src/lib/ise-pages/`, unwired): `tests/unit/lib/ise-pages.test.ts` pins all 131 page scores of the zoning example to values from the Python reference, and `examples/ise-zoning/check_contract.py` runs the reference and compares it with those pinned numbers at ten decimal places. CI runs it on any change to the engine, the example or the test (`.github/workflows/app-check.yml:67`).
- **The founding workbook's process** (`src/lib/conclusion-score.ts`, `sql/conclusion_score_process.sql`, `examples/php-score-retrieval/`, unwired): the three share the zoning argument tree and must produce identical numbers on it.
- **The Next.js app's CBA engine** (`src/core/scoring/cba-scoring.ts`, unpublished) scores by a different rule, and `tests/unit/core/scoring/cba-scoring.test.ts` pins each difference so reconciling the two engines has to be deliberate.

See [[Home]] for which engine is which.
