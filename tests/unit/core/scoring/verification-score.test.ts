import { describe, it, expect } from 'vitest'
import {
  calculateVerificationScore,
  evidenceWeight,
  weighEvidence,
  type VerificationEvidence,
} from '@/core/scoring/verification-score'
import { calculateTruthScoreBreakdown } from '@/core/scoring/all-scores'
import { calculateEVS, getEvidenceTypeWeight } from '@/core/scoring/scoring-engine'

const row = (over: Partial<VerificationEvidence> = {}): VerificationEvidence => ({
  side: 'supporting',
  evidenceType: 'T1',
  replicationQuantity: 3,
  conclusionRelevance: 0.8,
  replicationPercentage: 0.9,
  evsScore: 0,
  linkageScore: 0.7,
  ...over,
})

describe('calculateVerificationScore', () => {
  it('reads 0.5 when no evidence is filed', () => {
    expect(calculateVerificationScore([])).toBe(0.5)
  })

  it('is the share of weighed evidence on the supporting side', () => {
    expect(calculateVerificationScore([row()])).toBe(0.99)
    expect(calculateVerificationScore([row({ side: 'weakening' })])).toBe(0.01)
    expect(calculateVerificationScore([row(), row({ side: 'weakening' })])).toBeCloseTo(0.5)
    const lopsided = calculateVerificationScore([row(), row(), row(), row({ side: 'weakening' })])
    expect(lopsided).toBeCloseTo(0.75)
  })

  it('weighs a row by its standing', () => {
    expect(evidenceWeight({ verificationStatus: 'FALSIFIED' })).toBe(0)
    expect(evidenceWeight({ verificationStatus: 'UNVERIFIED' })).toBe(0.5)
    expect(evidenceWeight({ verificationStatus: 'VERIFIED' })).toBe(1)
    expect(evidenceWeight({ verificationStatus: null })).toBe(1)
    const unchecked = calculateVerificationScore([
      row({ verificationStatus: 'UNVERIFIED' }),
      row({ side: 'weakening', verificationStatus: 'VERIFIED' }),
    ])
    expect(unchecked).toBeCloseTo(1 / 3)
  })

  it('a falsified study supports nothing', () => {
    const falsified = row({ verificationStatus: 'FALSIFIED' })
    expect(weighEvidence([falsified])).toEqual([])
    expect(calculateVerificationScore([falsified])).toBe(0.5)
    expect(calculateVerificationScore([falsified, row({ side: 'weakening' })])).toBe(0.01)
    expect(calculateVerificationScore([falsified, row(), row({ side: 'weakening' })])).toBeCloseTo(0.5)
  })

  it('a study measured by a yardstick argued down to nothing supports nothing', () => {
    const filtered = row({ criterion: { totalScore: 0, criterionBeliefId: 9 } })
    expect(calculateVerificationScore([filtered, row({ side: 'weakening' })])).toBe(0.01)
  })

  it('weighs a row by the argued quality of its yardstick, and ignores a quality nobody argued', () => {
    expect(evidenceWeight({ criterion: { totalScore: 0.4, criterionBeliefId: 9 } })).toBe(0.4)
    expect(evidenceWeight({ criterion: { totalScore: 0.4, criterionBeliefId: null } })).toBe(1)
  })

  it('uses a stored EVS, and works one out from the tier when none is stored', () => {
    const [stored] = weighEvidence([row({ evsScore: 1.25 })])
    expect(stored.evsScore).toBe(1.25)
    const [computed] = weighEvidence([row()])
    expect(computed.evsScore).toBeCloseTo(
      calculateEVS({
        sourceIndependenceWeight: getEvidenceTypeWeight('T1'),
        replicationQuantity: 3,
        conclusionRelevance: 0.8,
        replicationPercentage: 0.9,
      }),
    )
  })

  it('is the evidence half of the truth score, whatever is argued beside it', () => {
    const evidence = [row(), row({ side: 'weakening', evidenceType: 'T3', linkageScore: 0.4 })]
    const args = [
      { side: 'agree', truthScore: 0.9, impactScore: 70 },
      { side: 'disagree', truthScore: 0.2, impactScore: -10 },
    ]
    const withArgs = calculateTruthScoreBreakdown(args, weighEvidence(evidence))
    expect(calculateVerificationScore(evidence)).toBe(withArgs.verificationTruthScore)
  })
})
