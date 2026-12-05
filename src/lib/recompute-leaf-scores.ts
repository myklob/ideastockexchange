import { prisma } from '@/lib/prisma'
import { calculateEVS, getEvidenceTypeWeight } from '@/core/scoring/scoring-engine'
import { calculateObjectiveCriteriaScore } from '@/core/scoring/all-scores'

export interface LeafRecomputeResult {
  evidenceUpdated: number
  criteriaUpdated: number
}

const differs = (a: number, b: number) => Math.abs(a - b) > 1e-9

/**
 * Rewrite each stored leaf score from its own factor columns: Evidence.evsScore
 * (ESIW × log2(ERQ+1) × ECRS × ERP) and ObjectiveCriteria.totalScore. A stored
 * evsScore above zero overrides the formula at read time, so a hand-typed value
 * would otherwise outlive every change to the evidence it describes.
 */
export async function recomputeLeafScores(): Promise<LeafRecomputeResult> {
  const result: LeafRecomputeResult = { evidenceUpdated: 0, criteriaUpdated: 0 }

  const evidence = await prisma.evidence.findMany({
    select: {
      id: true,
      evidenceType: true,
      replicationQuantity: true,
      conclusionRelevance: true,
      replicationPercentage: true,
      evsScore: true,
    },
  })
  for (const ev of evidence) {
    const evs = calculateEVS({
      sourceIndependenceWeight: getEvidenceTypeWeight(ev.evidenceType),
      replicationQuantity: ev.replicationQuantity,
      conclusionRelevance: ev.conclusionRelevance,
      replicationPercentage: ev.replicationPercentage,
    })
    if (differs(evs, ev.evsScore)) {
      await prisma.evidence.update({ where: { id: ev.id }, data: { evsScore: evs } })
      result.evidenceUpdated++
    }
  }

  // A criterion with its own sub-debate takes its quality from that debate's
  // score (propagation derives it); the dimension formula would overwrite it.
  const criteria = await prisma.objectiveCriteria.findMany({
    where: { criterionBeliefId: null },
    select: {
      id: true,
      description: true,
      criteriaType: true,
      validityScore: true,
      reliabilityScore: true,
      independenceScore: true,
      linkageScore: true,
      totalScore: true,
    },
  })
  for (const c of criteria) {
    const { totalScore } = calculateObjectiveCriteriaScore(c)
    if (differs(totalScore, c.totalScore)) {
      await prisma.objectiveCriteria.update({ where: { id: c.id }, data: { totalScore } })
      result.criteriaUpdated++
    }
  }

  return result
}
