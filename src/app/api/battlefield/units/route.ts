import { NextResponse } from 'next/server'
import { computeBeliefUnitStats, type BeliefUnitStats } from '@/lib/battlefield'
import { fetchBeliefUnitRecords } from '@/lib/battlefield-data'

const SORT_KEYS = ['overall', 'hp', 'strength', 'attack', 'defense', 'speed', 'aoe', 'level'] as const
type SortKey = (typeof SORT_KEYS)[number] & keyof BeliefUnitStats

function isSortKey(value: string): value is SortKey {
  return (SORT_KEYS as readonly string[]).includes(value)
}

/**
 * GET /api/battlefield/units
 *
 * Returns one record per Belief, projected as a Battlefield-of-Ideas unit
 * (HP, Strength, Attack, Defense, Speed, AoE, Level, class). Optional params:
 *   ?limit=N        max rows (default 100, capped at 500)
 *   ?sortBy=overall|hp|strength|attack|defense|speed|aoe|level  (default overall)
 *   ?sortDir=asc|desc                                            (default desc)
 */
export async function GET(request: Request) {
  const sp = new URL(request.url).searchParams

  const limitRaw = parseInt(sp.get('limit') ?? '', 10)
  const limit = Number.isFinite(limitRaw) && limitRaw > 0 ? Math.min(limitRaw, 500) : 100
  const sortParam = sp.get('sortBy') ?? 'overall'
  const sortBy: SortKey = isSortKey(sortParam) ? sortParam : 'overall'
  const sortDir = sp.get('sortDir') === 'asc' ? 'asc' : 'desc'

  const records = await fetchBeliefUnitRecords()
  const units = records.map(r => ({
    belief_id: String(r.id),
    slug: r.slug,
    name: r.statement,
    category: r.category,
    stats: computeBeliefUnitStats(r.input),
    raw: r.input,
  }))

  units.sort((a, b) => {
    const av = a.stats[sortBy]
    const bv = b.stats[sortBy]
    return sortDir === 'asc' ? av - bv : bv - av
  })

  return NextResponse.json({ units: units.slice(0, limit), count: units.length })
}
