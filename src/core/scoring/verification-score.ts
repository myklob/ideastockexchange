/**
 * A belief's Verification score: the evidence half of its truth score, the
 * share of weighed evidence that sits on the supporting side.
 *
 * The belief page and anything else that shows this number weigh a row here,
 * so no two readers of it can drift apart.
 *
 * Pure math, no I/O.
 */

import { VERIFICATION_SCORES } from '@/core/reasonrank/types'
import { calculateTruthScoreBreakdown } from './all-scores'
import { calculateEVS, getEvidenceTypeWeight } from './scoring-engine'

export interface VerificationEvidence {
  /** "supporting" | "weakening". */
  side: string
  evidenceType: string
  replicationQuantity: number
  conclusionRelevance: number
  replicationPercentage: number
  /** Stored EVS; 0 means not computed yet, and it is worked out from the tier. */
  evsScore: number
  linkageScore: number
  verificationStatus?: string | null
  criterion?: {
    totalScore: number
    criterionBeliefId: number | null
  } | null
}

/**
 * Verification lifecycle weight, taken from the engine's own
 * VERIFICATION_SCORES: FALSIFIED evidence contributes nothing (the retraction
 * propagates to every score built on it), UNVERIFIED and DISPUTED count at
 * half weight, VERIFIED at full. Legacy rows (null status) predate the
 * lifecycle and keep full weight, so existing seeded scores are unchanged
 * until a row's status is actually set — which is exactly the exposure
 * reported by src/core/scoring/evidence-exposure.ts.
 */
export function verificationWeight(status: string | null | undefined): number {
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
export function criterionWeight(criterion: VerificationEvidence['criterion']): number {
  if (!criterion || criterion.criterionBeliefId == null) return 1
  return Math.max(0, Math.min(1, criterion.totalScore))
}

/** Combined standing × yardstick weight for one evidence row. */
export function evidenceWeight(
  e: Pick<VerificationEvidence, 'verificationStatus' | 'criterion'>,
): number {
  return verificationWeight(e.verificationStatus) * criterionWeight(e.criterion)
}

/**
 * Each row as the truth score reads it: its EVS, worked out from the tier when
 * none is stored, weighed by standing and yardstick.
 *
 * A row weighed to nothing (FALSIFIED, or measured by a yardstick argued down
 * to zero) is left out, not passed on at zero: calculateTruthScoreBreakdown
 * reads an EVS of 0 as "not computed yet" and counts it at 0.1, which let a
 * belief whose only evidence had been falsified read 0.99 verified.
 */
export function weighEvidence(
  evidence: VerificationEvidence[],
): Array<{ side: string; evsScore: number; linkageScore: number }> {
  return evidence.filter(ev => evidenceWeight(ev) > 0).map(ev => {
    const evs = ev.evsScore > 0 ? ev.evsScore : calculateEVS({
      sourceIndependenceWeight: getEvidenceTypeWeight(ev.evidenceType),
      replicationQuantity: ev.replicationQuantity,
      conclusionRelevance: ev.conclusionRelevance,
      replicationPercentage: ev.replicationPercentage,
    })
    return {
      side: ev.side,
      evsScore: evs * evidenceWeight(ev),
      linkageScore: ev.linkageScore,
    }
  })
}

/** 0..1, and 0.5 when no evidence is filed. */
export function calculateVerificationScore(evidence: VerificationEvidence[]): number {
  return calculateTruthScoreBreakdown([], weighEvidence(evidence)).verificationTruthScore
}
