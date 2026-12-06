/**
 * The versioned snapshot-scoring function the market settles against.
 *
 * Transparency requirements (docs/MARKET_LAYER_SPEC.md):
 *   - every EpochSnapshot records the algorithm version that produced it;
 *   - the exact inputs are archived alongside the score;
 *   - given the archive and the version, any third party reruns this file
 *     and reproduces the score to the decimal. No hidden parameters.
 *
 * This module is pure — no database, no clock. Two versions run side by side:
 * contracts on a published belief page settle on the site's own engine
 * (PAGE_ENGINE_VERSION, page-engine.ts); contracts on an app belief settle on
 * the provisional engine below, importance-weighted argument impact with the
 * claim-strength burden penalty. Existing snapshots keep their own version.
 */

import { applyStrengthPenalty } from '@/core/scoring/claim-strength'
import { truthFromArchive, type PageArchive } from './page-engine'

/** Contracts on app beliefs (beliefId). */
export const SCORING_ALGORITHM_VERSION = 'reasonrank-provisional-v0.1'
/**
 * Contracts on published belief pages (pageKey): the site's own argued truth score, by the port in
 * page-engine.ts. MINOR bumps may not move any listed belief's settled score by more than 0.005.
 */
export const PAGE_ENGINE_VERSION = 'ise-argued-truth-v1.0'

export interface GraphArgumentInput {
  side: string // "agree" | "disagree"
  impactScore: number
  importanceScore: number
}

export interface GraphInputs {
  beliefId: number
  slug: string
  claimStrength: number
  arguments: GraphArgumentInput[]
}

interface BeliefLike {
  id: number
  slug: string
  claimStrength: number
  arguments: { side: string; impactScore: number; importanceScore: number }[]
}

/** Extract exactly the fields the algorithm reads, for archival. */
export function extractGraphInputs(belief: BeliefLike): GraphInputs {
  return {
    beliefId: belief.id,
    slug: belief.slug,
    claimStrength: belief.claimStrength,
    arguments: belief.arguments.map(a => ({
      side: a.side,
      impactScore: a.impactScore,
      importanceScore: a.importanceScore,
    })),
  }
}

/**
 * truth_score in [0,1]: importance-weighted share of pro impact, put through
 * the claim-strength burden penalty. An argument-free belief scores the
 * uninformative prior 0.5 before the penalty.
 */
export function computeTruthScore(inputs: GraphInputs): number {
  const pro = inputs.arguments
    .filter(a => a.side === 'agree')
    .reduce((s, a) => s + Math.abs(a.impactScore) * a.importanceScore, 0)
  const con = inputs.arguments
    .filter(a => a.side === 'disagree')
    .reduce((s, a) => s + Math.abs(a.impactScore) * a.importanceScore, 0)
  const total = pro + con
  const raw = total > 0 ? pro / total : 0.5
  return applyStrengthPenalty(raw, inputs.claimStrength)
}

export function archiveToJson(inputs: GraphInputs): string {
  return JSON.stringify(inputs)
}

/**
 * Re-run the archived inputs: the reproducibility path for settled epochs. The version recorded on the
 * snapshot picks the rule; an unknown version is refused rather than scored by whichever rule is current.
 */
export function recomputeFromArchive(graphArchive: string, algorithmVersion = SCORING_ALGORITHM_VERSION): number {
  if (algorithmVersion === PAGE_ENGINE_VERSION) return truthFromArchive(JSON.parse(graphArchive) as PageArchive)
  if (algorithmVersion === SCORING_ALGORITHM_VERSION) return computeTruthScore(JSON.parse(graphArchive) as GraphInputs)
  throw new Error(`no engine for algorithm version "${algorithmVersion}"`)
}
