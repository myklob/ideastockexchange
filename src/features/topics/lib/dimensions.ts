/**
 * Dimension helpers for topic hub pages (One Page Per Topic).
 *
 * Every belief is a coordinate on three axes of its wording:
 *   Direction    — stance, -100..+100 (negative ↔ positive)
 *   Strength     — claimStrength, 0..1 (modest ↔ total phrasing)
 *   Abstraction  — specificity, 0..1 (general principle ↔ concrete instance)
 * plus one number that is not a coordinate: the engine's score, which says how
 * well supported the claim is. The topic page sorts one shared belief set
 * along each axis in turn, and by that score, so the best-supported version of
 * a claim rises to the top of any view.
 */

export interface TopicBeliefRow {
  id: number
  slug: string
  statement: string
  /** Null when nobody has placed the claim on the spectrum. */
  direction: number | null
  /** Engine score, -100..+100 (supported ↔ refuted). Null until computed (Rule 6). */
  score: number | null
  claimStrength: number
  specificity: number
  groundingScore: number
}

export interface RawTopicBelief {
  id: number
  slug: string
  statement: string
  positivity: number
  stance: number | null
  claimStrength: number
  specificity: number
  groundingScore: number
  argumentCount: number
  evidenceCount: number
}

/**
 * Split the two meanings `positivity` carries. Propagation writes the score
 * into it only once a belief has arguments or evidence of its own (the same
 * test as `hasScoredContent` in src/lib/propagate-belief-scores.ts); before
 * that it holds editorial valence, which is a direction and not a score.
 */
export function toTopicBeliefRow(raw: RawTopicBelief): TopicBeliefRow {
  const scored = raw.argumentCount > 0 || raw.evidenceCount > 0
  return {
    id: raw.id,
    slug: raw.slug,
    statement: raw.statement,
    direction: raw.stance ?? (scored ? null : raw.positivity),
    score: scored ? raw.positivity : null,
    claimStrength: raw.claimStrength,
    specificity: raw.specificity,
    groundingScore: raw.groundingScore,
  }
}

export const TOPIC_SORT_KEYS = ['direction', 'strength', 'abstraction', 'score', 'grounding'] as const
export type TopicSortKey = (typeof TOPIC_SORT_KEYS)[number]

/** Links published before the axis was renamed still say ?sortBy=magnitude. */
const SORT_KEY_ALIASES: Record<string, TopicSortKey> = { magnitude: 'strength' }
export type SortDir = 'asc' | 'desc'

export function parseTopicSortKey(raw: string | null | undefined): TopicSortKey {
  if (TOPIC_SORT_KEYS.includes(raw as TopicSortKey)) return raw as TopicSortKey
  return (raw ? SORT_KEY_ALIASES[raw] : undefined) ?? 'score'
}

export function parseSortDir(raw: string | null | undefined): SortDir | undefined {
  return raw === 'asc' || raw === 'desc' ? raw : undefined
}

export interface DirectionBand {
  label: string
  /** Tailwind classes for the position cell, matching the /beliefs palette. */
  className: string
}

/** Thresholds match the /beliefs index valence filter buckets (±60 / ±20). */
export function getDirectionBand(direction: number | null): DirectionBand {
  if (direction === null) return { label: 'Not placed', className: 'text-[var(--muted-foreground)]' }
  if (direction >= 60) return { label: 'Strongly Positive', className: 'bg-green-200 text-green-900' }
  if (direction >= 20) return { label: 'Moderately Positive', className: 'bg-green-100 text-green-800' }
  if (direction > -20) return { label: 'Neutral / Mixed', className: 'bg-yellow-100 text-yellow-900' }
  if (direction > -60) return { label: 'Moderately Negative', className: 'bg-red-100 text-red-800' }
  return { label: 'Strongly Negative', className: 'bg-red-200 text-red-900' }
}

/** Thresholds match the /beliefs index specificity filter buckets (0.33 / 0.66). */
export function getAbstractionLabel(specificity: number): string {
  if (specificity < 0.33) return 'General Principle'
  if (specificity < 0.66) return 'Case-Level'
  return 'Specific Instance'
}

export function formatSignedScore(value: number): string {
  const rounded = Math.round(value)
  return rounded >= 0 ? `+${rounded}` : `${rounded}`
}

/**
 * Sort along one axis. Each dimension has a natural reading direction —
 * direction and abstraction read low → high (negative → positive, general →
 * specific), strength reads modest → total, and the two score sorts read
 * best-first. `dir` flips the natural order when set.
 *
 * Rows with no value on the axis (an unplaced direction, a score not yet
 * computed) go last in either order, so blanks never bury real values.
 */
export function sortTopicBeliefs(
  rows: TopicBeliefRow[],
  key: TopicSortKey,
  dir?: SortDir,
): TopicBeliefRow[] {
  const naturalDesc = key === 'score' || key === 'grounding'
  const flip = dir === undefined ? false : (dir === 'desc') !== naturalDesc

  const value = (row: TopicBeliefRow): number | null => {
    switch (key) {
      case 'direction':
        return row.direction
      case 'strength':
        return row.claimStrength
      case 'abstraction':
        return row.specificity
      case 'score':
        return row.score
      case 'grounding':
        return row.groundingScore
    }
  }

  const byStatement = (a: TopicBeliefRow, b: TopicBeliefRow) => a.statement.localeCompare(b.statement)
  const valued = rows.filter(r => value(r) !== null)
  const blank = rows.filter(r => value(r) === null).sort(byStatement)

  const sorted = valued.sort((a, b) => {
    const va = value(a) as number
    const vb = value(b) as number
    const diff = naturalDesc ? vb - va : va - vb
    return diff !== 0 ? diff : byStatement(a, b)
  })
  return [...(flip ? sorted.reverse() : sorted), ...blank]
}

/**
 * True when the boldest scored claims do not hold the best score, which is the
 * burden-of-proof pattern worth pointing out. Only scored rows count, and only
 * when their strength varies: with all claims equally bold there is no
 * "boldest claim", and with no scores there is nothing to compare.
 */
export function boldestClaimTrailsBest(rows: TopicBeliefRow[]): boolean {
  const scored = rows.filter((r): r is TopicBeliefRow & { score: number } => r.score !== null)
  if (scored.length < 2) return false
  const strengths = scored.map(r => r.claimStrength)
  const maxStrength = Math.max(...strengths)
  if (maxStrength === Math.min(...strengths)) return false
  const boldestBest = Math.max(...scored.filter(r => r.claimStrength === maxStrength).map(r => r.score))
  return boldestBest < Math.max(...scored.map(r => r.score))
}
