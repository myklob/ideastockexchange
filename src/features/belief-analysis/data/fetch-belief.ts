import { prisma } from '@/lib/prisma'
import type { BeliefWithRelations, BeliefScores, EvidenceItem } from '../types'
import {
  calculateTruthScoreBreakdown,
  calculateConfidenceStabilityScore,
  calculateObjectiveCriteriaScore,
  aggregateObjectiveCriteriaScores,
  aggregateMediaScores,
  calculateTopicOverlapScore,
} from '@/core/scoring/all-scores'
import { calculateEVS, getEvidenceTypeWeight } from '@/core/scoring/scoring-engine'
import { applyStrengthPenalty } from '@/core/scoring/claim-strength'
import { resolveContrastClass } from './contrast-classes'
import { VERIFICATION_SCORES } from '@/core/reasonrank/types'

/**
 * Standard ordering for score-ranked table rows: highest relationship score
 * first, unscored rows last (their score cells render blank per Rule 6),
 * then editorial sortOrder as the tiebreak. Mutable arrays (not `as const`)
 * because Prisma's orderBy input types reject readonly tuples.
 */
const SCORE_RANKED = [
  { score: { sort: 'desc' as const, nulls: 'last' as const } },
  { sortOrder: 'asc' as const },
]

/** Same ranking for row models without a sortOrder column (id as tiebreak). */
const SCORE_RANKED_BY_ID = [
  { score: { sort: 'desc' as const, nulls: 'last' as const } },
  { id: 'asc' as const },
]

/** Media rows rank by their impact on this belief; unscored works sink. */
const MEDIA_IMPACT_RANKED = [
  { impactScore: { sort: 'desc' as const, nulls: 'last' as const } },
  { id: 'asc' as const },
]

/** Cost/benefit rows rank by Expected Value = Magnitude × Likelihood. */
const EXPECTED_VALUE_RANKED = [
  { expectedValue: { sort: 'desc' as const, nulls: 'last' as const } },
  { sortOrder: 'asc' as const },
]

/** Shared include clause for all belief queries — includes all score-related fields. */
const BELIEF_INCLUDE = {
  definitions: { orderBy: SCORE_RANKED },
  testablePredictions: { orderBy: SCORE_RANKED },
  valueRankings: { orderBy: SCORE_RANKED },
  interestEntries: { orderBy: SCORE_RANKED },
  sharedInterests: { orderBy: SCORE_RANKED },
  disputeTypes: { orderBy: SCORE_RANKED },
  falsifiabilityItems: { orderBy: SCORE_RANKED },
  componentClaims: { orderBy: SCORE_RANKED },
  impactEntries: { orderBy: SCORE_RANKED },
  costBenefitItems: {
    include: {
      claimBelief: { select: { id: true, slug: true, statement: true, positivity: true } },
    },
    orderBy: EXPECTED_VALUE_RANKED,
  },
  arguments: {
    include: {
      belief: {
        select: {
          id: true,
          slug: true,
          statement: true,
          positivity: true,
          // Provenance for the "show the work" trace on agent-submitted rows.
          evidence: {
            select: {
              id: true,
              description: true,
              sourceUrl: true,
              doi: true,
              pmid: true,
              isbn: true,
              tierClaim: true,
              tierVerified: true,
              retrievedByAgentId: true,
            },
          },
        },
      },
      importanceBelief: {
        select: { id: true, slug: true, statement: true, positivity: true },
      },
      submittedByAgent: {
        select: { id: true, name: true, operator: true },
      },
      linkageFiveStepCheck: true,
      // Confirmed claims only: an unconfirmed accusation changes nothing and
      // is not rendered. Confirmed ones are noted inline in the argument cell.
      fallacyClaims: {
        where: { status: 'confirmed' },
        select: { id: true, fallacyType: true, targetFactor: true, severity: true },
      },
    },
    orderBy: { impactScore: 'desc' as const },
  },
  evidence: {
    include: {
      // The "Bears On" cell: the argument this evidence bears on, named by its
      // opening words. Null renders as "this belief".
      bearsOnArgument: {
        select: {
          id: true,
          claim: true,
          side: true,
          belief: { select: { slug: true, statement: true } },
        },
      },
      criterion: {
        select: { id: true, description: true, totalScore: true, criterionBeliefId: true },
      },
    },
    orderBy: { impactScore: 'desc' as const },
  },
  peopleOnRecord: { orderBy: { sortOrder: 'asc' as const } },
  objectiveCriteria: {
    include: { criterionBelief: { select: { id: true, slug: true, statement: true } } },
    orderBy: { totalScore: 'desc' as const },
  },
  valuesAnalysis: true,
  interestsAnalysis: true,
  assumptions: { orderBy: SCORE_RANKED_BY_ID },
  costBenefitAnalysis: true,
  impactAnalysis: true,
  compromises: { orderBy: SCORE_RANKED_BY_ID },
  obstacles: { orderBy: SCORE_RANKED_BY_ID },
  biases: { orderBy: SCORE_RANKED_BY_ID },
  mediaResources: {
    include: {
      qualityArguments: {
        orderBy: { impactScore: 'desc' as const },
      },
    },
    orderBy: MEDIA_IMPACT_RANKED,
  },
  legalEntries: { orderBy: SCORE_RANKED_BY_ID },
  upstreamMappings: {
    include: {
      parentBelief: { select: { id: true, slug: true, statement: true } },
      childBelief: { select: { id: true, slug: true, statement: true } },
    },
    orderBy: SCORE_RANKED_BY_ID,
  },
  downstreamMappings: {
    include: {
      parentBelief: { select: { id: true, slug: true, statement: true } },
      childBelief: { select: { id: true, slug: true, statement: true } },
    },
    orderBy: SCORE_RANKED_BY_ID,
  },
  similarTo: {
    include: {
      fromBelief: { select: { id: true, slug: true, statement: true } },
      toBelief: { select: { id: true, slug: true, statement: true } },
    },
    orderBy: { equivalencyScore: 'desc' as const },
  },
  similarFrom: {
    include: {
      fromBelief: { select: { id: true, slug: true, statement: true } },
      toBelief: { select: { id: true, slug: true, statement: true } },
    },
    orderBy: { equivalencyScore: 'desc' as const },
  },
} as const

/** Fetch a complete belief with all analysis sections */
export async function fetchBeliefBySlug(slug: string): Promise<BeliefWithRelations | null> {
  const belief = await prisma.belief.findUnique({
    where: { slug },
    include: BELIEF_INCLUDE,
  })

  if (!belief) return null

  // Resolve the contrast class (the denominator): each rival option's score is
  // computed from its own argument tree, so OCV stays traceable. Null when no
  // contrast class is defined for this belief.
  const contrastClass = await resolveContrastClass(slug)

  // Page-only extras, fetched here rather than in BELIEF_INCLUDE so score
  // propagation (which reuses the include) stays lean:
  //   scoreEvents    — the accumulation ledger behind Score History.
  //   usedIn         — every parent debate using this belief as a reason.
  //   siblingBeliefs — the category cluster behind the Related Topics footer
  //                    (includes this belief, rendered as plain text).
  const [scoreEvents, usedIn, siblingBeliefs] = await Promise.all([
    prisma.beliefScoreEvent.findMany({
      where: { beliefId: belief.id },
      orderBy: { createdAt: 'desc' },
      take: 30,
    }),
    prisma.argument.findMany({
      where: { beliefId: belief.id, status: 'published' },
      select: {
        id: true,
        side: true,
        impactScore: true,
        claim: true,
        parentBelief: { select: { id: true, slug: true, statement: true } },
      },
    }),
    belief.category
      ? prisma.belief.findMany({
          where: { category: belief.category },
          select: { id: true, slug: true, statement: true },
          orderBy: { statement: 'asc' },
          take: 12,
        })
      : Promise.resolve([]),
  ])

  return {
    ...belief,
    contrastClass,
    scoreEvents,
    usedIn,
    siblingBeliefs,
  } as BeliefWithRelations | null
}

/** Fetch a belief by numeric ID */
export async function fetchBeliefById(id: number): Promise<BeliefWithRelations | null> {
  const belief = await prisma.belief.findUnique({
    where: { id },
    include: BELIEF_INCLUDE,
  })

  return belief as BeliefWithRelations | null
}

/** List all beliefs (for the /beliefs index page) */
export async function fetchAllBeliefs() {
  return prisma.belief.findMany({
    select: {
      id: true,
      slug: true,
      statement: true,
      category: true,
      subcategory: true,
      positivity: true,
      specificity: true,
      claimStrength: true,
    },
    orderBy: { updatedAt: 'desc' },
  })
}

/**
 * Filters for spectrum-driven belief navigation, mirroring &sect;5 of
 * /One Page Per Belief: Technical Specification. All bounds are inclusive
 * and use internal storage scales (positivity -100..+100, specificity 0..1,
 * claimStrength 0..1). Use the spectrum-coordinates helpers to translate
 * from the spec's coarse 1..10 / -5..+5 / 1..5 scales.
 */
export interface BeliefFilterParams {
  positivityMin?: number
  positivityMax?: number
  specificityMin?: number
  specificityMax?: number
  claimStrengthMin?: number
  claimStrengthMax?: number
  category?: string
  /** Field to sort on. Defaults to positivity (the "valence spectrum" surface).
   *  'groundingScore' is the evidence-based ranking: engine-computed contact
   *  with tiered evidence, never engagement. */
  sortBy?: 'positivity' | 'specificity' | 'claimStrength' | 'statement' | 'updatedAt' | 'groundingScore'
  /** Sort direction. Defaults to 'asc' so the page reads negative → positive. */
  sortDir?: 'asc' | 'desc'
  limit?: number
}

export async function fetchFilteredBeliefs(params: BeliefFilterParams = {}) {
  const where: Record<string, unknown> = {}

  if (params.positivityMin !== undefined || params.positivityMax !== undefined) {
    where.positivity = {
      ...(params.positivityMin !== undefined ? { gte: params.positivityMin } : {}),
      ...(params.positivityMax !== undefined ? { lte: params.positivityMax } : {}),
    }
  }

  if (params.specificityMin !== undefined || params.specificityMax !== undefined) {
    where.specificity = {
      ...(params.specificityMin !== undefined ? { gte: params.specificityMin } : {}),
      ...(params.specificityMax !== undefined ? { lte: params.specificityMax } : {}),
    }
  }

  if (params.claimStrengthMin !== undefined || params.claimStrengthMax !== undefined) {
    where.claimStrength = {
      ...(params.claimStrengthMin !== undefined ? { gte: params.claimStrengthMin } : {}),
      ...(params.claimStrengthMax !== undefined ? { lte: params.claimStrengthMax } : {}),
    }
  }

  if (params.category) {
    where.category = params.category
  }

  const sortBy = params.sortBy ?? 'positivity'
  const sortDir = params.sortDir ?? 'asc'

  return prisma.belief.findMany({
    where,
    select: {
      id: true,
      slug: true,
      statement: true,
      category: true,
      subcategory: true,
      positivity: true,
      specificity: true,
      claimStrength: true,
      groundingScore: true,
    },
    orderBy: { [sortBy]: sortDir },
    ...(params.limit !== undefined ? { take: params.limit } : {}),
  })
}

/** All distinct category values currently used on Belief rows, for filter dropdowns. */
export async function fetchBeliefCategories(): Promise<string[]> {
  const rows = await prisma.belief.findMany({
    where: { category: { not: null } },
    select: { category: true },
    distinct: ['category'],
    orderBy: { category: 'asc' },
  })
  return rows.map(r => r.category).filter((c): c is string => c !== null)
}

/** Compute all 12 ReasonRank scores for a belief */
/**
 * Verification lifecycle weight, taken from the engine's own
 * VERIFICATION_SCORES: FALSIFIED evidence contributes nothing (the retraction
 * propagates to every score built on it), UNVERIFIED and DISPUTED count at
 * half weight, VERIFIED at full. Legacy rows (null status) predate the
 * lifecycle and keep full weight, so existing seeded scores are unchanged
 * until a row's status is actually set — which is exactly the exposure
 * reported by src/core/scoring/evidence-exposure.ts.
 */
function verificationWeight(status: string | null | undefined): number {
  if (status != null && status in VERIFICATION_SCORES) {
    return VERIFICATION_SCORES[status as keyof typeof VERIFICATION_SCORES]
  }
  return 1
}

/**
 * The yardstick factor: evidence measured by a criterion whose quality is
 * sourced from a scored sub-debate carries that quality (0–1), so data from a
 * weak yardstick is filtered and data from a strong one carries. A criterion
 * with only hand-set dimension scores weighs nothing — a constant nobody
 * argued is not allowed to move a score.
 */
function criterionWeight(criterion: EvidenceItem['criterion']): number {
  if (!criterion || criterion.criterionBeliefId == null) return 1
  return Math.max(0, Math.min(1, criterion.totalScore))
}

/** Combined standing × yardstick weight for one evidence row. */
function evidenceWeight(e: EvidenceItem): number {
  return verificationWeight(e.verificationStatus) * criterionWeight(e.criterion)
}

export function computeBeliefScores(belief: BeliefWithRelations): BeliefScores {
  const proArgs = belief.arguments.filter(a => a.side === 'agree')
  const conArgs = belief.arguments.filter(a => a.side === 'disagree')

  // ── Raw totals ─────────────────────────────────────────────────────────
  const totalPro = proArgs.reduce((sum, a) => sum + Math.abs(a.impactScore), 0)
  const totalCon = conArgs.reduce((sum, a) => sum + Math.abs(a.impactScore), 0)

  const supportingEvidence = belief.evidence.filter(e => e.side === 'supporting')
  const weakeningEvidence = belief.evidence.filter(e => e.side === 'weakening')

  const totalSupportingEvidence = supportingEvidence.reduce(
    (sum, e) => sum + Math.abs(e.impactScore) * evidenceWeight(e), 0)
  const totalWeakeningEvidence = weakeningEvidence.reduce(
    (sum, e) => sum + Math.abs(e.impactScore) * evidenceWeight(e), 0)

  const totalPositive = totalPro + totalSupportingEvidence
  const totalNegative = totalCon + totalWeakeningEvidence
  const total = totalPositive + totalNegative
  const overallScore = total > 0 ? ((totalPositive - totalNegative) / total) * 100 : 0

  // ── 1. Truth Score (Logical Validity + Verification) ───────────────────
  // Compute EVS for each evidence item if not already stored
  const evidenceWithEVS = belief.evidence.map(ev => {
    const storedEVS = ev.evsScore
    const computedEVS = storedEVS > 0 ? storedEVS : calculateEVS({
      sourceIndependenceWeight: getEvidenceTypeWeight(ev.evidenceType),
      replicationQuantity: ev.replicationQuantity,
      conclusionRelevance: ev.conclusionRelevance,
      replicationPercentage: ev.replicationPercentage,
    })
    return {
      side: ev.side,
      evsScore: computedEVS * evidenceWeight(ev),
      linkageScore: ev.linkageScore,
    }
  })

  const truthBreakdown = calculateTruthScoreBreakdown(
    belief.arguments.map(a => ({
      side: a.side,
      truthScore: Math.max(0, Math.min(1, Math.abs(a.impactScore) / 100)),
      impactScore: a.impactScore,
    })),
    evidenceWithEVS,
  )

  // ── 2. Linkage Score ────────────────────────────────────────────────────
  const allArgs = belief.arguments
  const avgLinkageScore = allArgs.length > 0
    ? allArgs.reduce((sum, a) => sum + a.linkageScore, 0) / allArgs.length
    : 0.5

  // ── 3. Importance Score ─────────────────────────────────────────────────
  const importanceWeightedPro = proArgs.reduce(
    (s, a) => s + Math.abs(a.impactScore) * a.importanceScore, 0
  )
  const importanceWeightedCon = conArgs.reduce(
    (s, a) => s + Math.abs(a.impactScore) * a.importanceScore, 0
  )
  const importanceTotal = importanceWeightedPro + importanceWeightedCon
  const importanceWeightedScore = importanceTotal > 0
    ? importanceWeightedPro / importanceTotal
    : 0.5

  // ── 4. Evidence Score (EVS aggregate) ───────────────────────────────────
  const supportingEVS = evidenceWithEVS
    .filter(e => e.side === 'supporting')
    .reduce((s, e) => s + e.evsScore, 0)
  const weakeningEVS = evidenceWithEVS
    .filter(e => e.side === 'weakening')
    .reduce((s, e) => s + e.evsScore, 0)
  const totalEVS = supportingEVS + weakeningEVS
  const aggregateEvidenceScore = totalEVS > 0 ? supportingEVS / totalEVS : 0.5

  // ── 5. CBA Likelihood Score ─────────────────────────────────────────────
  const cba = belief.costBenefitAnalysis
  const cbaLikelihoodScore = (() => {
    if (!cba) return null
    const bl = cba.benefitLikelihood
    const cl = cba.costLikelihood
    if (bl === null && cl === null) return null
    const b = bl ?? 0.5
    const c = cl ?? 0.5
    return Math.max(0, Math.min(1, (b - c) / 2 + 0.5))
  })()

  // ── 6. Objective Criteria Score ─────────────────────────────────────────
  const criteriaScores = belief.objectiveCriteria.map(c =>
    calculateObjectiveCriteriaScore(c)
  )
  const objectiveCriteriaScore = aggregateObjectiveCriteriaScores(criteriaScores)

  // ── 7. Confidence Stability Score ───────────────────────────────────────
  const stabilityResult = calculateConfidenceStabilityScore(
    totalPro, totalCon, allArgs.length
  )

  // ── 8 & 9. Media Truth and Genre Scores ────────────────────────────────
  const mediaAgg = aggregateMediaScores(
    belief.mediaResources.map(m => ({
      truthScore: m.truthScore,
      genreScore: m.genreScore,
    }))
  )

  // ── 10. Topic Overlap Score ─────────────────────────────────────────────
  // Use argument statements as text proxies; if text not available use id+side
  const argTexts = allArgs.map(a => ({
    id: String(a.id),
    text: a.belief.statement + ' ' + a.side,
  }))
  const topicOverlapScore = argTexts.length > 1
    ? calculateTopicOverlapScore(argTexts).averageUniqueness
    : 1.0

  // ── 11. Belief Equivalency Score ────────────────────────────────────────
  const allSimilarScores = [
    ...belief.similarTo.map(s => s.equivalencyScore),
    ...belief.similarFrom.map(s => s.equivalencyScore),
  ]
  const beliefEquivalencyScore = allSimilarScores.length > 0
    ? Math.max(...allSimilarScores)
    : null

  // ── 12. Claim Strength / Strong-to-Weak Spectrum ─────────────────────────
  // The raw 0–1 score we use as "rawScore" is the argument-weighted truth score
  // (importanceWeightedScore), since it represents the best available evidence
  // quality independent of claim strength.
  const claimStrength = belief.claimStrength ?? 0.5
  const strengthAdjustedScore = applyStrengthPenalty(importanceWeightedScore, claimStrength)

  return {
    totalPro,
    totalCon,
    totalSupportingEvidence,
    totalWeakeningEvidence,
    overallScore,
    logicalValidityScore: truthBreakdown.logicalValidityScore,
    verificationTruthScore: truthBreakdown.verificationTruthScore,
    avgLinkageScore,
    importanceWeightedScore,
    aggregateEvidenceScore,
    cbaLikelihoodScore,
    objectiveCriteriaScore,
    stabilityScore: stabilityResult.stabilityScore,
    stabilityStatus: stabilityResult.status,
    mediaTruthScore: mediaAgg.avgTruthScore,
    mediaGenreScore: mediaAgg.avgGenreScore,
    topicOverlapScore,
    beliefEquivalencyScore,
    claimStrength,
    strengthAdjustedScore,
  }
}
