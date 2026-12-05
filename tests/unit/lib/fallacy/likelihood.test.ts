import { describe, it, expect } from 'vitest'
import { fallacyLikelihood } from '@/lib/fallacy/likelihood'

describe('fallacyLikelihood (Logical Fallacy Score)', () => {
  it('reports no estimate and the full interval with no votes', () => {
    expect(fallacyLikelihood([])).toEqual({ estimate: null, low: 0, high: 1, effectiveVotes: 0 })
  })

  it('ignores non-positive and non-finite weights', () => {
    const result = fallacyLikelihood([
      { agree: true, weight: 0 },
      { agree: true, weight: -2 },
      { agree: false, weight: Number.NaN },
    ])
    expect(result.estimate).toBeNull()
  })

  it('centres on the weighted agree share and stays inside [0, 1]', () => {
    const result = fallacyLikelihood([
      { agree: true, weight: 1 },
      { agree: true, weight: 1 },
      { agree: true, weight: 1 },
    ])
    expect(result.estimate).toBe(1)
    expect(result.high).toBe(1)
    expect(result.low).toBeGreaterThan(0)
    expect(result.low).toBeLessThan(1)
  })

  it('narrows as independent evaluations accumulate', () => {
    const few = fallacyLikelihood(
      Array.from({ length: 4 }, (_, i) => ({ agree: i < 3, weight: 1 })),
    )
    const many = fallacyLikelihood(
      Array.from({ length: 40 }, (_, i) => ({ agree: i < 30, weight: 1 })),
    )
    expect(few.estimate).toBe(0.75)
    expect(many.estimate).toBe(0.75)
    expect(many.high - many.low).toBeLessThan(few.high - few.low)
  })

  it('treats weight concentrated in one voter as less information than the same weight spread out', () => {
    const concentrated = fallacyLikelihood([
      { agree: true, weight: 1.4 },
      { agree: false, weight: 0.3 },
      { agree: false, weight: 0.3 },
    ])
    const spread = fallacyLikelihood([
      { agree: true, weight: 0.7 },
      { agree: true, weight: 0.7 },
      { agree: false, weight: 0.6 },
    ])
    expect(concentrated.estimate).toBe(spread.estimate)
    expect(concentrated.effectiveVotes).toBeLessThan(spread.effectiveVotes)
    expect(concentrated.high - concentrated.low).toBeGreaterThan(spread.high - spread.low)
  })

  it('matches the Wilson interval for equal weights', () => {
    const result = fallacyLikelihood(
      Array.from({ length: 10 }, (_, i) => ({ agree: i < 7, weight: 1 })),
    )
    expect(result.effectiveVotes).toBe(10)
    expect(result.low).toBeCloseTo(0.3968, 3)
    expect(result.high).toBeCloseTo(0.8922, 3)
  })
})
