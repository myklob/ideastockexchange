/**
 * Database adapter for the Battlefield of Ideas. Every page and route that
 * shows game stats loads them through here, so a new input reaches all of
 * them at once. The formulas live in ./battlefield and stay pure.
 */
import type { Prisma } from '@/generated/prisma/client'
import { prisma } from '@/lib/prisma'
import { calculateVerificationScore } from '@/core/scoring/verification-score'
import {
  EMPTY_BELIEF_VOTE_SUMMARY,
  summarizeEdgeVotes,
  summarizePlayerVotes,
  type BeliefUnitInput,
  type PlayerCharacterInput,
} from './battlefield'

const UNIT_SELECT = {
  id: true,
  slug: true,
  statement: true,
  category: true,
  subcategory: true,
  positivity: true,
  stabilityScore: true,
  claimStrength: true,
  arguments: { select: { side: true } },
  evidence: {
    select: {
      side: true,
      evidenceType: true,
      replicationQuantity: true,
      conclusionRelevance: true,
      replicationPercentage: true,
      evsScore: true,
      linkageScore: true,
      verificationStatus: true,
      criterion: { select: { totalScore: true, criterionBeliefId: true } },
    },
  },
  legalEntries: { select: { side: true } },
  mediaResources: { select: { id: true } },
  objectiveCriteria: { select: { id: true } },
  downstreamMappings: { select: { id: true } },
  upstreamMappings: { select: { side: true } },
} satisfies Prisma.BeliefSelect

export interface BeliefUnitRecord {
  id: number
  slug: string
  statement: string
  category: string | null
  subcategory: string | null
  positivity: number
  input: BeliefUnitInput
}

export async function fetchBeliefUnitRecords(
  opts: { where?: Prisma.BeliefWhereInput; take?: number } = {},
  now: Date = new Date(),
): Promise<BeliefUnitRecord[]> {
  const beliefs = await prisma.belief.findMany({
    where: opts.where,
    take: opts.take,
    select: UNIT_SELECT,
  })
  if (beliefs.length === 0) return []

  const votes = await prisma.linkageVote.findMany({
    where: { argument: { parentBeliefId: { in: beliefs.map(b => b.id) } } },
    select: {
      userId: true,
      createdAt: true,
      updatedAt: true,
      argument: { select: { parentBeliefId: true } },
    },
  })
  const summaries = summarizeEdgeVotes(
    votes.map(v => ({
      beliefId: v.argument.parentBeliefId,
      userId: v.userId,
      createdAt: v.createdAt,
      updatedAt: v.updatedAt,
    })),
    now,
  )

  return beliefs.map(b => ({
    id: b.id,
    slug: b.slug,
    statement: b.statement,
    category: b.category,
    subcategory: b.subcategory,
    positivity: b.positivity,
    input: {
      positivity: b.positivity,
      stabilityScore: b.stabilityScore,
      claimStrength: b.claimStrength,
      verificationScore: calculateVerificationScore(b.evidence),
      argumentCount: b.arguments.length,
      agreeArgumentCount: b.arguments.filter(a => a.side === 'agree').length,
      disagreeArgumentCount: b.arguments.filter(a => a.side === 'disagree').length,
      evidenceCount: b.evidence.length,
      supportingLawsCount: b.legalEntries.filter(l => l.side === 'supporting').length,
      downstreamCount: b.downstreamMappings.length,
      upstreamSupportCount: b.upstreamMappings.filter(m => m.side === 'support').length,
      mediaCount: b.mediaResources.length,
      criteriaCount: b.objectiveCriteria.length,
      ...(summaries.get(b.id) ?? EMPTY_BELIEF_VOTE_SUMMARY),
    },
  }))
}

/** Look a belief up by numeric id or by slug. */
export async function fetchBeliefUnitRecord(idOrSlug: string): Promise<BeliefUnitRecord | null> {
  const numericId = /^\d+$/.test(idOrSlug) ? parseInt(idOrSlug, 10) : NaN
  const where: Prisma.BeliefWhereInput = Number.isFinite(numericId)
    ? { OR: [{ id: numericId }, { slug: idOrSlug }] }
    : { slug: idOrSlug }
  const [record] = await fetchBeliefUnitRecords({ where, take: 1 })
  return record ?? null
}

export interface PlayerRecord {
  id: string
  username: string
  input: PlayerCharacterInput
}

export async function fetchPlayerRecords(
  opts: { where?: Prisma.UserWhereInput } = {},
): Promise<PlayerRecord[]> {
  const users = await prisma.user.findMany({
    where: opts.where,
    select: {
      id: true,
      username: true,
      realizedPnl: true,
      roi: true,
      _count: { select: { trades: true } },
    },
  })
  if (users.length === 0) return []

  const votes = await prisma.linkageVote.findMany({
    where: { userId: { in: users.map(u => u.id) } },
    select: {
      userId: true,
      argumentId: true,
      score: true,
      direction: true,
      createdAt: true,
      updatedAt: true,
    },
  })
  const byUser = new Map<string, typeof votes>()
  for (const v of votes) {
    const list = byUser.get(v.userId)
    if (list) list.push(v)
    else byUser.set(v.userId, [v])
  }

  return users.map(u => ({
    id: u.id,
    username: u.username,
    input: {
      ...summarizePlayerVotes(byUser.get(u.id) ?? []),
      tradeCount: u._count.trades,
      realizedPnl: u.realizedPnl,
      roi: u.roi,
    },
  }))
}

/** Look a player up by User.id or by username. */
export async function fetchPlayerRecord(idOrUsername: string): Promise<PlayerRecord | null> {
  const [record] = await fetchPlayerRecords({
    where: { OR: [{ id: idOrUsername }, { username: idOrUsername }] },
  })
  return record ?? null
}
