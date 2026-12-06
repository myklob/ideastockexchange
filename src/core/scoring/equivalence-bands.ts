/**
 * The owner's equivalence verdict bands (PBWorks Belief Equivalency Score page), shared by every place the app
 * turns an equivalence score into a decision. The published static site uses the same cut points
 * (`tools/static-site/build_subpages.py` `EQUIV_BANDS`); `tests/unit/core/scoring/equivalence-bands.test.ts`
 * reads that file and fails if the two drift apart.
 */

export type EquivalenceRelationship = 'identical' | 'near-identical' | 'overlapping' | 'distinct'

/** The API's verdict names, kept for the equivalence analysis routes that already return them. */
export type EquivalenceVerdict = 'merge' | 'merge_with_note' | 'link' | 'separate'

export interface EquivalenceBand {
  min: number
  relationship: EquivalenceRelationship
  verdict: EquivalenceVerdict
  label: string
  range: string
  advice: string
}

export const EQUIVALENCE_BANDS: readonly EquivalenceBand[] = [
  {
    min: 0.9,
    relationship: 'identical',
    verdict: 'merge',
    label: 'Merge candidate',
    range: '0.90 or more',
    advice: 'Merge candidate: the arguments should live on one page.',
  },
  {
    min: 0.75,
    relationship: 'near-identical',
    verdict: 'merge_with_note',
    label: 'Merge with a note',
    range: '0.75 to 0.89',
    advice: 'Merge with a note naming the difference.',
  },
  {
    min: 0.5,
    relationship: 'overlapping',
    verdict: 'link',
    label: 'Overlapping',
    range: '0.50 to 0.74',
    advice: 'Overlapping: keep both pages and name the difference on each.',
  },
  {
    min: 0,
    relationship: 'distinct',
    verdict: 'separate',
    label: 'Distinct',
    range: 'below 0.50',
    advice: 'Distinct claims: keep both and cross-link.',
  },
]

/** The band a score falls in. Scores outside 0 to 1 are clamped. */
export function equivalenceBand(score: number): EquivalenceBand {
  const s = Math.max(0, Math.min(1, score))
  return EQUIVALENCE_BANDS.find(b => s >= b.min) ?? EQUIVALENCE_BANDS[EQUIVALENCE_BANDS.length - 1]
}

/** At or above this, two wordings say the same thing: same-strength paraphrases, merge candidates. */
export const MERGE_THRESHOLD = EQUIVALENCE_BANDS[0].min
