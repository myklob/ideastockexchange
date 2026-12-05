import { NextResponse } from 'next/server'
import { computePlayerStats } from '@/lib/battlefield'
import { fetchPlayerRecord } from '@/lib/battlefield-data'

/**
 * GET /api/battlefield/players/[id]
 *
 * `id` may be a User.id (cuid) or a username.
 */
export async function GET(
  _request: Request,
  { params }: { params: Promise<{ id: string }> },
) {
  const { id } = await params
  const record = await fetchPlayerRecord(id)

  if (!record) {
    return NextResponse.json({ error: 'Player not found' }, { status: 404 })
  }

  return NextResponse.json({
    user_id: record.id,
    username: record.username,
    stats: computePlayerStats(record.input),
    raw: record.input,
  })
}
