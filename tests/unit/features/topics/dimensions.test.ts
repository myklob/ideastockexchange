import { describe, it, expect } from 'vitest'
import {
  boldestClaimTrailsBest,
  getDirectionBand,
  getAbstractionLabel,
  formatSignedScore,
  parseSortDir,
  parseTopicSortKey,
  sortTopicBeliefs,
  toTopicBeliefRow,
  type RawTopicBelief,
  type TopicBeliefRow,
} from '@/features/topics/lib/dimensions'

const belief = (
  id: number,
  overrides: Partial<Omit<TopicBeliefRow, 'id'>> = {},
): TopicBeliefRow => ({
  id,
  slug: `belief-${id}`,
  statement: `Statement ${id}`,
  direction: 0,
  score: 0,
  claimStrength: 0.5,
  specificity: 0.5,
  groundingScore: 0,
  ...overrides,
})

const raw = (overrides: Partial<RawTopicBelief> = {}): RawTopicBelief => ({
  id: 1,
  slug: 'b',
  statement: 'B',
  positivity: 0,
  stance: null,
  claimStrength: 0.5,
  specificity: 0.5,
  groundingScore: 0,
  argumentCount: 0,
  evidenceCount: 0,
  ...overrides,
})

describe('toTopicBeliefRow', () => {
  it('leaves the score blank for a belief with no arguments or evidence (Rule 6)', () => {
    const row = toTopicBeliefRow(raw({ positivity: 72, stance: 72 }))
    expect(row.score).toBeNull()
    expect(row.direction).toBe(72)
  })

  it('reads the score from positivity once the belief has arguments', () => {
    expect(toTopicBeliefRow(raw({ positivity: 16.7, argumentCount: 3 })).score).toBe(16.7)
  })

  it('counts evidence alone as scored content, matching propagation', () => {
    expect(toTopicBeliefRow(raw({ positivity: 40, evidenceCount: 1 })).score).toBe(40)
  })

  it('keeps the stance as direction after the engine replaces positivity', () => {
    // accept-certified-election-results: placed at +75, argued down to +16.7.
    // Its position on the topic did not move; only its support did.
    const row = toTopicBeliefRow(raw({ positivity: 16.7, stance: 75, argumentCount: 2 }))
    expect(row.direction).toBe(75)
    expect(row.score).toBe(16.7)
  })

  it('falls back to positivity for direction only while it is still editorial valence', () => {
    expect(toTopicBeliefRow(raw({ positivity: -45 })).direction).toBe(-45)
    expect(toTopicBeliefRow(raw({ positivity: -45, argumentCount: 1 })).direction).toBeNull()
  })
})

describe('getDirectionBand', () => {
  it('maps the five buckets used by the /beliefs index', () => {
    expect(getDirectionBand(-75).label).toBe('Strongly Negative')
    expect(getDirectionBand(-45).label).toBe('Moderately Negative')
    expect(getDirectionBand(0).label).toBe('Neutral / Mixed')
    expect(getDirectionBand(38).label).toBe('Moderately Positive')
    expect(getDirectionBand(72).label).toBe('Strongly Positive')
  })

  it('treats bucket edges consistently with the index filters', () => {
    expect(getDirectionBand(60).label).toBe('Strongly Positive')
    expect(getDirectionBand(20).label).toBe('Moderately Positive')
    expect(getDirectionBand(-20).label).toBe('Moderately Negative')
    expect(getDirectionBand(-60).label).toBe('Strongly Negative')
  })

  it('labels an unplaced claim instead of guessing a side', () => {
    expect(getDirectionBand(null).label).toBe('Not placed')
  })
})

describe('getAbstractionLabel', () => {
  it('maps the three specificity buckets', () => {
    expect(getAbstractionLabel(0.05)).toBe('General Principle')
    expect(getAbstractionLabel(0.5)).toBe('Case-Level')
    expect(getAbstractionLabel(0.9)).toBe('Specific Instance')
  })
})

describe('formatSignedScore', () => {
  it('prefixes non-negative scores with +', () => {
    expect(formatSignedScore(38)).toBe('+38')
    expect(formatSignedScore(0)).toBe('+0')
    expect(formatSignedScore(-52)).toBe('-52')
  })

  it('rounds fractional engine output', () => {
    expect(formatSignedScore(37.6)).toBe('+38')
    expect(formatSignedScore(-44.5)).toBe('-44')
  })
})

describe('sortTopicBeliefs', () => {
  const rows = [
    belief(1, { direction: 42, score: 42, claimStrength: 0.2, specificity: 0.35, groundingScore: 0.6 }),
    belief(2, { direction: 68, score: 68, claimStrength: 0.5, specificity: 0.4, groundingScore: 0.1 }),
    belief(3, { direction: 35, score: 35, claimStrength: 1.0, specificity: 0.05, groundingScore: 0.9 }),
  ]

  it('direction reads negative → positive', () => {
    expect(sortTopicBeliefs(rows, 'direction').map(b => b.id)).toEqual([3, 1, 2])
  })

  it('strength reads modest → total', () => {
    expect(sortTopicBeliefs(rows, 'strength').map(b => b.id)).toEqual([1, 2, 3])
  })

  it('abstraction reads general → specific', () => {
    expect(sortTopicBeliefs(rows, 'abstraction').map(b => b.id)).toEqual([3, 1, 2])
  })

  it('score reads best-supported first', () => {
    expect(sortTopicBeliefs(rows, 'score').map(b => b.id)).toEqual([2, 1, 3])
  })

  it('a refuted claim ranks below a supported one, whatever side it takes', () => {
    // The score's sign is support, not stance: -90 means thoroughly refuted.
    const mixed = [
      belief(1, { direction: -75, score: -90 }),
      belief(2, { direction: -75, score: 50 }),
      belief(3, { direction: 40, score: 10 }),
    ]
    expect(sortTopicBeliefs(mixed, 'score').map(b => b.id)).toEqual([2, 3, 1])
  })

  it('direction sorts by stance, independent of the score', () => {
    const rowsByStance = [
      belief(1, { direction: 75, score: 16.7 }),
      belief(2, { direction: 10, score: 60 }),
    ]
    expect(sortTopicBeliefs(rowsByStance, 'direction').map(b => b.id)).toEqual([2, 1])
  })

  it('puts blank values last in either order, so blanks never bury real ones', () => {
    const withBlanks = [
      belief(1, { score: null }),
      belief(2, { score: 20 }),
      belief(3, { score: null }),
      belief(4, { score: -10 }),
    ]
    expect(sortTopicBeliefs(withBlanks, 'score').map(b => b.id)).toEqual([2, 4, 1, 3])
    expect(sortTopicBeliefs(withBlanks, 'score', 'asc').map(b => b.id)).toEqual([4, 2, 1, 3])

    const unplaced = [belief(1, { direction: null }), belief(2, { direction: 5 })]
    expect(sortTopicBeliefs(unplaced, 'direction').map(b => b.id)).toEqual([2, 1])
    expect(sortTopicBeliefs(unplaced, 'direction', 'desc').map(b => b.id)).toEqual([2, 1])
  })

  it('grounding reads most-evidence-grounded first', () => {
    expect(sortTopicBeliefs(rows, 'grounding').map(b => b.id)).toEqual([3, 1, 2])
  })

  it('an explicit dir overrides the natural reading order', () => {
    expect(sortTopicBeliefs(rows, 'score', 'asc').map(b => b.id)).toEqual([3, 1, 2])
    expect(sortTopicBeliefs(rows, 'direction', 'desc').map(b => b.id)).toEqual([2, 1, 3])
    expect(sortTopicBeliefs(rows, 'direction', 'asc').map(b => b.id)).toEqual([3, 1, 2])
  })

  it('does not mutate the input array', () => {
    const input = [...rows]
    sortTopicBeliefs(input, 'score')
    expect(input.map(b => b.id)).toEqual(rows.map(b => b.id))
  })

  it('breaks ties by statement for a stable order', () => {
    const tied = [
      belief(2, { score: 10 }),
      belief(1, { score: 10 }),
    ]
    expect(sortTopicBeliefs(tied, 'score').map(b => b.id)).toEqual([1, 2])
  })
})

describe('boldestClaimTrailsBest', () => {
  it('fires when the boldest scored claim does not hold the best score', () => {
    expect(
      boldestClaimTrailsBest([
        belief(1, { claimStrength: 0.2, score: 42 }),
        belief(2, { claimStrength: 0.5, score: 68 }),
        belief(3, { claimStrength: 1.0, score: 35 }),
      ]),
    ).toBe(true)
  })

  it('stays quiet when the boldest claim is also the best supported', () => {
    expect(
      boldestClaimTrailsBest([
        belief(1, { claimStrength: 0.2, score: 10 }),
        belief(2, { claimStrength: 1.0, score: 80 }),
      ]),
    ).toBe(false)
  })

  it('stays quiet when every claim is equally bold', () => {
    expect(
      boldestClaimTrailsBest([
        belief(1, { claimStrength: 0.5, score: 78 }),
        belief(2, { claimStrength: 0.5, score: 18 }),
      ]),
    ).toBe(false)
  })

  it('ignores unscored rows: with no scores there is nothing to compare', () => {
    expect(
      boldestClaimTrailsBest([
        belief(1, { claimStrength: 0.2, score: null }),
        belief(2, { claimStrength: 1.0, score: null }),
      ]),
    ).toBe(false)
    // An unscored total claim must not stand in as "the boldest".
    expect(
      boldestClaimTrailsBest([
        belief(1, { claimStrength: 0.2, score: 30 }),
        belief(2, { claimStrength: 0.5, score: 50 }),
        belief(3, { claimStrength: 1.0, score: null }),
      ]),
    ).toBe(false)
  })
})

describe('parseTopicSortKey', () => {
  it('accepts every valid key and falls back to score otherwise', () => {
    expect(parseTopicSortKey('direction')).toBe('direction')
    expect(parseTopicSortKey('strength')).toBe('strength')
    // published links still say magnitude; the alias keeps them working
    expect(parseTopicSortKey('magnitude')).toBe('strength')
    expect(parseTopicSortKey('abstraction')).toBe('abstraction')
    expect(parseTopicSortKey('grounding')).toBe('grounding')
    expect(parseTopicSortKey('bogus')).toBe('score')
    expect(parseTopicSortKey(null)).toBe('score')
    expect(parseTopicSortKey(undefined)).toBe('score')
  })
})

describe('parseSortDir', () => {
  it('accepts asc/desc and treats anything else as unset', () => {
    expect(parseSortDir('asc')).toBe('asc')
    expect(parseSortDir('desc')).toBe('desc')
    expect(parseSortDir('sideways')).toBeUndefined()
    expect(parseSortDir(null)).toBeUndefined()
  })
})
