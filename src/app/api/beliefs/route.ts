import { NextResponse } from 'next/server'
import { prisma } from '@/lib/prisma'
import {
  fetchFilteredBeliefs,
  type BeliefFilterParams,
} from '@/features/belief-analysis/data/fetch-belief'
import {
  toSpectrumCoordinates,
  fromValenceCoord,
  fromSpecificityCoord,
  fromIntensityCoord,
} from '@/features/belief-analysis/spectrum-coordinates'

/**
 * GET /api/beliefs
 *
 * The spectrum-query surface from /One Page Per Belief: Technical Specification (&sect;5).
 *
 * Query params (all optional; missing means "no bound on this axis"):
 *   valenceMin, valenceMax           — integers in -5..+5
 *   specificityMin, specificityMax   — integers in 1..10
 *   intensityMin, intensityMax       — integers in 1..5
 *   category                         — exact-match category string
 *   sortBy                           — 'valence' | 'specificity' | 'intensity' | 'statement' | 'updated' | 'grounding' (default 'valence')
 *                                      'grounding' is the evidence-based ranking: engine-computed
 *                                      contact with tiered evidence. Engagement is never a ranking input.
 *   sortDir                          — 'asc' | 'desc' (default 'asc' so the default sort goes negative → positive;
 *                                      'grounding' defaults to 'desc' so evidence-based ranking reads best-first)
 *   limit                            — max rows to return
 *
 * Response: { beliefs: [&lt;spec shape&gt;] } where each entry follows &sect;1 of the spec
 * (belief_id, canonical_text, spectrum_coordinates, parent_topic_id).
 */
export async function GET(request: Request) {
  const url = new URL(request.url)
  const sp = url.searchParams

  const parseInt10 = (key: string): number | undefined => {
    const raw = sp.get(key)
    if (raw === null || raw === '') return undefined
    const n = parseInt(raw, 10)
    return Number.isFinite(n) ? n : undefined
  }

  const valenceMin = parseInt10('valenceMin')
  const valenceMax = parseInt10('valenceMax')
  const specificityMin = parseInt10('specificityMin')
  const specificityMax = parseInt10('specificityMax')
  const intensityMin = parseInt10('intensityMin')
  const intensityMax = parseInt10('intensityMax')

  const filters: BeliefFilterParams = {
    ...(valenceMin !== undefined ? { positivityMin: fromValenceCoord(valenceMin) } : {}),
    ...(valenceMax !== undefined ? { positivityMax: fromValenceCoord(valenceMax) } : {}),
    ...(specificityMin !== undefined ? { specificityMin: fromSpecificityCoord(specificityMin) } : {}),
    ...(specificityMax !== undefined ? { specificityMax: fromSpecificityCoord(specificityMax) } : {}),
    ...(intensityMin !== undefined ? { claimStrengthMin: fromIntensityCoord(intensityMin) } : {}),
    ...(intensityMax !== undefined ? { claimStrengthMax: fromIntensityCoord(intensityMax) } : {}),
  }

  const category = sp.get('category')
  if (category) filters.category = category

  const sortByMap: Record<string, BeliefFilterParams['sortBy']> = {
    valence: 'positivity',
    specificity: 'specificity',
    intensity: 'claimStrength',
    statement: 'statement',
    updated: 'updatedAt',
    grounding: 'groundingScore',
  }
  const sortByKey = sp.get('sortBy') ?? 'valence'
  filters.sortBy = sortByMap[sortByKey] ?? 'positivity'
  const sortDirRaw = sp.get('sortDir')
  const defaultSortDir = sortByKey === 'grounding' ? 'desc' : 'asc'
  filters.sortDir =
    sortDirRaw === 'desc' ? 'desc' : sortDirRaw === 'asc' ? 'asc' : defaultSortDir

  const limitRaw = parseInt10('limit')
  if (limitRaw !== undefined && limitRaw > 0) {
    filters.limit = Math.min(limitRaw, 500)
  }

  const beliefs = await fetchFilteredBeliefs(filters)

  // Published reasons only, matching what the scoring engine counts.
  const argumentCounts = await prisma.argument.groupBy({
    by: ['parentBeliefId', 'side'],
    where: { status: 'published', parentBeliefId: { in: beliefs.map(b => b.id) } },
    _count: { _all: true },
  })
  const reasonCounts = new Map<number, { agree: number; disagree: number }>()
  for (const row of argumentCounts) {
    const entry = reasonCounts.get(row.parentBeliefId) ?? { agree: 0, disagree: 0 }
    if (row.side === 'agree') entry.agree = row._count._all
    else if (row.side === 'disagree') entry.disagree = row._count._all
    reasonCounts.set(row.parentBeliefId, entry)
  }

  return NextResponse.json({
    beliefs: beliefs.map(b => ({
      belief_id: String(b.id),
      canonical_text: b.statement,
      spectrum_coordinates: toSpectrumCoordinates({
        positivity: b.positivity,
        specificity: b.specificity,
        claimStrength: b.claimStrength,
      }),
      parent_topic_id: b.category ?? null,
      slug: b.slug,
      // Engine-computed: how much of this belief's support bottoms out in
      // tiered evidence (0 = unfounded). The evidence-based ranking input.
      grounding_score: b.groundingScore,
      reason_counts: reasonCounts.get(b.id) ?? { agree: 0, disagree: 0 },
    })),
    count: beliefs.length,
  })
}
