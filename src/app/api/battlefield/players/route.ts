import { NextResponse } from 'next/server'
import { computePlayerStats, type PlayerCharacterStats } from '@/lib/battlefield'
import { fetchPlayerRecords } from '@/lib/battlefield-data'

const SORT_KEYS = ['overall', 'prowess', 'research', 'persuasion', 'wisdom', 'experience', 'level'] as const
type SortKey = (typeof SORT_KEYS)[number] & keyof PlayerCharacterStats

function isSortKey(value: string): value is SortKey {
  return (SORT_KEYS as readonly string[]).includes(value)
}

/**
 * GET /api/battlefield/players
 *
 * Returns one record per User, projected as a Battlefield-of-Ideas
 * character (Prowess, Research, Persuasion, Wisdom, Level, class).
 * Stats come from the only authored data the schema tracks per user:
 * LinkageVote rows and Trade rows.
 */
export async function GET(request: Request) {
  const sp = new URL(request.url).searchParams

  const limitRaw = parseInt(sp.get('limit') ?? '', 10)
  const limit = Number.isFinite(limitRaw) && limitRaw > 0 ? Math.min(limitRaw, 500) : 100
  const sortParam = sp.get('sortBy') ?? 'overall'
  const sortBy: SortKey = isSortKey(sortParam) ? sortParam : 'overall'
  const sortDir = sp.get('sortDir') === 'asc' ? 'asc' : 'desc'

  const records = await fetchPlayerRecords()
  const players = records.map(r => ({
    user_id: r.id,
    username: r.username,
    stats: computePlayerStats(r.input),
    raw: r.input,
  }))

  players.sort((a, b) => {
    const av = a.stats[sortBy]
    const bv = b.stats[sortBy]
    return sortDir === 'asc' ? av - bv : bv - av
  })

  return NextResponse.json({ players: players.slice(0, limit), count: players.length })
}
