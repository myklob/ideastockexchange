# ReasonRank Equations (Canonical)

**This document is canonical for the math the app's engine (`src/core/scoring/`)
runs.** Every equation below is implemented and tested; file references point
at the implementation. If you change an equation here, change the code, and
vice versa. The published static site (`tools/static-site/`) runs a different
rule — see CLAUDE.md, "Scoring: which engine is which" — and is not described
here.

## 1. The per-edge impact (the conclusion-score core)

For every argument edge (child belief → parent belief):

```
impact = sign × truth × |linkage| × importance × uniqueness × 100
```

| Term | Range | Source |
|---|---|---|
| `sign` | ±1 | +1 for `agree`, −1 for `disagree` |
| `truth` | 0–1 | the child belief's own importance-weighted pro share (§3) |
| `linkage` | 0–1 | the edge's linkage sub-debate (§4) |
| `importance` | 0–1 | manual weight, or derived from an importance sub-belief (§5) |
| `uniqueness` | 0–1 | 1 − max similarity to earlier same-side siblings (§6) |

Rounded to one decimal. **Implementation:** `computeArgumentImpactScore`,
`src/core/scoring/scoring-engine.ts`.

## 2. Evidence impact and weight

Stored impact, set when a row is created or reclassified:

```
EVS    = ESIW × log2(ERQ + 1) × ECRS × ERP
impact = clamp(EVS × linkage × 10, 0, 100)
```

`ESIW` is the tier weight (T0 0.05, T1 1.0, T2 0.75, T3 0.5, T4 0.25), `ERQ`
replication quantity, `ECRS` conclusion relevance, `ERP` replication
consistency. **Implementation:** `calculateEVS`, `computeEvidenceImpactScore`;
`POST /api/beliefs/[id]/evidence` and `PATCH /api/evidence/[id]`.

At read time each row's contribution is multiplied by two weights:

```
contribution = |impact| × verificationWeight × criterionWeight
```

- `verificationWeight` — `VERIFICATION_SCORES`: VERIFIED 1.0, UNVERIFIED and
  DISPUTED 0.5, FALSIFIED 0; a row with no status (legacy) counts 1.0. A
  retraction zeroes the row and propagates to every score built on it.
- `criterionWeight` — the quality of the yardstick that measured the row
  (§2b) when that quality comes from a scored sub-debate; 1 otherwise.

**Implementation:** `verificationWeight`, `criterionWeight`, `evidenceWeight`
in `src/features/belief-analysis/data/fetch-belief.ts`.

## 2b. Objective criteria (the recursive yardstick)

```
quality = (criterionDebateNet + 100) / 200   clamped to [0, 1]
```

when a criterion names a quality sub-belief ("X is a good measure of Y",
`ObjectiveCriteria.criterionBeliefId`). The four quality dimensions —
validity, reliability, independence, linkage — anchor that sub-debate as its
falsifiability tests. A criterion with only hand-set dimension scores weighs
no evidence: a constant nobody argued may not move a score. Attach via
`POST /api/criteria/[id]/debate`; the criterion's Score cell links into the
sub-debate. Propagation runs both ways: sub-debate → quality → every evidence
row measured by it (`Evidence.criterionId`) → the page's net.

**Implementation:** `recomputeCriterionScores`,
`src/lib/propagate-belief-scores.ts`.

## 3. Belief truth (the recursion)

```
pro   = Σ |impact| over agree arguments   + Σ contribution over supporting evidence
con   = Σ |impact| over disagree arguments + Σ contribution over weakening evidence
net   = (pro − con) / (pro + con) × 100          (0 when pro + con = 0)
truth = importance-weighted pro share ∈ [0, 1]   (0.5 when unargued)
```

Each edge's `truth` is the child belief's own score, whose edges use their
children's, down to evidence; there is no hardcoded floor. A belief with no
scored content keeps its editorial valence (Rule 6).

**Implementation:** `computeBeliefScores`,
`src/features/belief-analysis/data/fetch-belief.ts`; recursion by
`propagateBeliefScores` (visited-set cycle guard, upward from any change).
`propagateAllBeliefScores` repeats whole sweeps until no impact moves
(bounded at 4), so cross-branch sub-debates settle regardless of order.

## 4. Linkage

```
LS = A / (A + D)     over the edge's published linkage arguments   (0.5 when empty)
```

**Implementation:** `calculateLinkageFromArguments`; posting a linkage
argument triggers `propagateFromLinkageChange`.

## 5. Importance

```
importance = (importanceDebateNet + 100) / 200   clamped to [0, 1]
```

when the edge names an importance sub-belief (`Argument.importanceBeliefId`);
otherwise the manual placement-time weight. Attaching is one call
(`POST /api/arguments/[id]/importance`, or *Make importance debatable* on the
impact-provenance page): it opens neutral (0.5), anchored by four criteria as
falsifiability tests — scale of impact, decision relevance, causal proximity,
testability. Each edge's sub-belief is its own tree, so the same claim can
matter more in one debate than another.

**Implementation:** `deriveImportanceFromBeliefScore`,
`resolveEffectiveImportance`.

## 6. Uniqueness (the restatement discount)

```
uniqueness(i) = 1 − max similarity(i, j)   over earlier same-side siblings j
```

Oldest keeps full credit; computed and persisted at scoring time.
**Implementation:** `siblingUniquenessFor`; `mechanicalSimilarity`,
`uniquenessFromSimilarities` in `src/core/scoring/duplication-scoring.ts`.

## 7. The Denominator (rivals)

```
J   = (Pro − Con) / (Pro + Con)      justification, internal
OCV = S(option) − max S(rivals)      opportunity cost, external
```

Read-only outputs. Spec: `docs/THE_DENOMINATOR.md`; implementation
`src/core/scoring/contrast-class.ts`.

## 8. Conflict-resolution pipeline

Read-only, over scored rows: shared interests (cross-side similarity ≥ 0.5,
both validities ≥ 70), primary conflict pair (per side, max
`linkageAccuracy × validity / 100` among unshared interests), value conflicts
(rank gap ≥ 2), compromise candidates (`|categoryNet| / |magnitude| ≤ 0.15`
with the shifted likelihood in [0, 1]). **Implementation:**
`src/core/scoring/conflict-resolution.ts`.

## 9. Propagation triggers

Linkage posts, human argument posts, agent ingestion, evidence acceptance and
reclassification, importance and criterion attachment, manual
`/api/beliefs/[id]/propagate` and `/api/scoring/propagate-all`, and the seed
chain's final pass (`prisma/seed-propagate.ts`). Every belief a cascade moves
records a `BeliefScoreEvent` naming the trigger. Ingestion writes no scores;
the engine derives every number.
