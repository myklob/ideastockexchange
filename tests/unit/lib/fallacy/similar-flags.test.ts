import { describe, it, expect } from 'vitest'
import { similarFallacyFlags, type FlaggedArgument } from '@/lib/fallacy/similar-flags'

const AD_HOMINEM = 'You cannot trust his economic plan because he was convicted of fraud'
const RESTATED = 'You should not trust his economic plan because he was convicted of fraud'
const UNRELATED = 'Solar panels lower household electricity bills over a decade'

function flagged(overrides: Partial<FlaggedArgument> = {}): FlaggedArgument {
  return {
    argumentId: 1,
    text: AD_HOMINEM,
    claimId: 10,
    fallacyType: 'ad-hominem',
    status: 'confirmed',
    ...overrides,
  }
}

describe('similarFallacyFlags', () => {
  it('flags a restatement of an argument already flagged elsewhere', () => {
    const flags = similarFallacyFlags({ argumentId: 2, text: RESTATED }, [flagged()])
    expect(flags).toHaveLength(1)
    expect(flags[0]).toMatchObject({
      fallacyType: 'ad-hominem',
      sourceArgumentId: 1,
      sourceClaimId: 10,
      sourceStatus: 'confirmed',
    })
    expect(flags[0].similarity).toBeGreaterThanOrEqual(0.8)
  })

  it('does not flag an unrelated argument', () => {
    expect(similarFallacyFlags({ argumentId: 2, text: UNRELATED }, [flagged()])).toEqual([])
  })

  it('never spreads an accusation the community rejected', () => {
    const flags = similarFallacyFlags({ argumentId: 2, text: RESTATED }, [
      flagged({ status: 'rejected' }),
    ])
    expect(flags).toEqual([])
  })

  it('carries open accusations as flags too, labelled with their status', () => {
    const flags = similarFallacyFlags({ argumentId: 2, text: RESTATED }, [
      flagged({ status: 'open' }),
    ])
    expect(flags[0]?.sourceStatus).toBe('open')
  })

  it('skips the target itself and fallacy types it is already accused of', () => {
    expect(similarFallacyFlags({ argumentId: 1, text: AD_HOMINEM }, [flagged()])).toEqual([])
    expect(
      similarFallacyFlags(
        { argumentId: 2, text: RESTATED, existingFallacyTypes: ['ad-hominem'] },
        [flagged()],
      ),
    ).toEqual([])
  })

  it('keeps one flag per fallacy type, the most similar source, most similar first', () => {
    const flags = similarFallacyFlags({ argumentId: 3, text: RESTATED }, [
      flagged({ argumentId: 1, claimId: 10, text: AD_HOMINEM }),
      flagged({ argumentId: 4, claimId: 11, text: RESTATED }),
      flagged({ argumentId: 5, claimId: 12, text: AD_HOMINEM, fallacyType: 'red-herring' }),
    ])
    expect(flags.map(f => f.fallacyType)).toEqual(['ad-hominem', 'red-herring'])
    expect(flags[0].sourceClaimId).toBe(11)
    expect(flags[0].similarity).toBe(1)
    expect(flags[0].band).toBe('same-claim')
  })
})
