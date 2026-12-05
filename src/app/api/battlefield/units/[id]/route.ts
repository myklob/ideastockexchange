import { NextResponse } from 'next/server'
import { computeBeliefUnitStats } from '@/lib/battlefield'
import { fetchBeliefUnitRecord } from '@/lib/battlefield-data'

/**
 * GET /api/battlefield/units/[id]
 *
 * Returns one Belief projected as a Battlefield unit. `id` may be a
 * numeric Belief.id or a slug.
 */
export async function GET(
  _request: Request,
  { params }: { params: Promise<{ id: string }> },
) {
  const { id } = await params
  const record = await fetchBeliefUnitRecord(id)

  if (!record) {
    return NextResponse.json({ error: 'Unit not found' }, { status: 404 })
  }

  return NextResponse.json({
    belief_id: String(record.id),
    slug: record.slug,
    name: record.statement,
    category: record.category,
    stats: computeBeliefUnitStats(record.input),
    raw: record.input,
  })
}
