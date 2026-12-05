// The Logical Fallacy Score: how likely the community's weighted evaluation
// says an argument commits the alleged fallacy, as a point estimate with a
// confidence interval rather than a bare verdict. It is a readout. Scores
// move only through consensus confirmation (src/lib/consensus.ts), so a wide
// interval tells readers the accusation is still unsettled.
//
// Weighted votes are not independent coin flips: a few heavy voters carry
// less information than the same weight spread across many. The interval
// uses Kish's effective sample size, n_eff = (Σw)² / Σw², so concentration
// widens it honestly, then a Wilson score interval, which stays inside [0, 1]
// and behaves at small n where the normal approximation does not.

export interface WeightedFallacyVote {
  agree: boolean
  weight: number
}

export interface FallacyLikelihood {
  /** Weighted share agreeing the fallacy is present; null with no votes. */
  estimate: number | null
  low: number
  high: number
  effectiveVotes: number
}

const Z_95 = 1.96

function round4(value: number): number {
  return Math.round(value * 10000) / 10000
}

export function fallacyLikelihood(
  votes: WeightedFallacyVote[],
  z: number = Z_95,
): FallacyLikelihood {
  let agreeWeight = 0
  let totalWeight = 0
  let sumSquares = 0
  for (const vote of votes) {
    const w = Number.isFinite(vote.weight) && vote.weight > 0 ? vote.weight : 0
    totalWeight += w
    sumSquares += w * w
    if (vote.agree) agreeWeight += w
  }

  if (totalWeight === 0) {
    return { estimate: null, low: 0, high: 1, effectiveVotes: 0 }
  }

  const p = agreeWeight / totalWeight
  const n = (totalWeight * totalWeight) / sumSquares
  const z2 = z * z
  const denominator = 1 + z2 / n
  const centre = (p + z2 / (2 * n)) / denominator
  const margin = (z / denominator) * Math.sqrt((p * (1 - p)) / n + z2 / (4 * n * n))

  return {
    estimate: round4(p),
    low: round4(Math.max(0, centre - margin)),
    high: round4(Math.min(1, centre + margin)),
    effectiveVotes: round4(n),
  }
}
