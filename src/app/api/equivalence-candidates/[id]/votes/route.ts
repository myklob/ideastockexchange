/**
 * Community grouping votes on an EquivalenceCandidate pair — the "this is
 * the same as [existing claim]" flow. The redundancy scan proposes pairs;
 * the community decides. 60% weighted agreement groups the pair
 * (status "grouped"), 60% disagreement keeps it separate.
 *
 * A settled verdict replaces the mechanical similarity estimate for that
 * pair in the uniqueness factor: a grouped restatement counts once (the
 * later argument's uniqueness against the earlier one becomes 0), and a
 * pair kept separate stops discounting each other. Either change triggers
 * score propagation, so the verdict honors the epoch graph freeze.
 *
 * POST body: { userId: string, agree: boolean, reasoning?: string }
 *   agree = "same claim, group them"; disagree = "genuinely different".
 * GET returns the pair, tally, and current status.
 */

import { NextResponse } from 'next/server'
import { prisma } from '@/lib/prisma'
import { resolveConsensus, CONSENSUS_THRESHOLD, CONSENSUS_QUORUM } from '@/lib/consensus'
import { similarityBand } from '@/lib/agent-ingest/similarity'
import { isGraphFrozen, GRAPH_FREEZE_MESSAGE } from '@/lib/markets/epoch'
import { propagateFromArgumentChange } from '@/lib/propagate-belief-scores'
import { guardPublicWrite } from '@/lib/public-guard'

const OUTCOME_TO_STATUS = {
  upheld: 'grouped',
  rejected: 'kept-separate',
  open: 'open',
} as const

export async function GET(
  _request: Request,
  { params }: { params: Promise<{ id: string }> },
) {
  const { id } = await params
  const candidateId = Number(id)
  if (!Number.isInteger(candidateId)) {
    return NextResponse.json({ error: 'Invalid candidate id.' }, { status: 400 })
  }

  const candidate = await prisma.equivalenceCandidate.findUnique({
    where: { id: candidateId },
    include: {
      argument: { select: { id: true, claim: true, belief: { select: { slug: true, statement: true } } } },
      existingArgument: { select: { id: true, claim: true, belief: { select: { slug: true, statement: true } } } },
      votes: { orderBy: { createdAt: 'asc' } },
    },
  })
  if (!candidate) return NextResponse.json({ error: 'Candidate not found.' }, { status: 404 })

  const consensus = resolveConsensus(candidate.votes.map(v => ({ agree: v.agree, weight: v.weight })))
  return NextResponse.json({
    candidateId: candidate.id,
    similarity: candidate.similarity,
    band: similarityBand(candidate.similarity),
    status: candidate.status,
    newArgument: {
      id: candidate.argument.id,
      claim: candidate.argument.claim ?? candidate.argument.belief.statement,
      beliefSlug: candidate.argument.belief.slug,
    },
    existingArgument: {
      id: candidate.existingArgument.id,
      claim: candidate.existingArgument.claim ?? candidate.existingArgument.belief.statement,
      beliefSlug: candidate.existingArgument.belief.slug,
    },
    consensus: {
      agreeShare: consensus.agreeShare,
      voteCount: consensus.voteCount,
      threshold: CONSENSUS_THRESHOLD,
      quorum: CONSENSUS_QUORUM,
    },
    votes: candidate.votes.map(v => ({
      userId: v.userId,
      agree: v.agree,
      reasoning: v.reasoning,
      weight: v.weight,
    })),
  })
}

export async function POST(request: Request,
  { params }: { params: Promise<{ id: string }> },) {
  const blocked = guardPublicWrite(request, 'grouping-votes', 30)
  if (blocked) return blocked

  const { id } = await params
  const candidateId = Number(id)
  if (!Number.isInteger(candidateId)) {
    return NextResponse.json({ error: 'Invalid candidate id.' }, { status: 400 })
  }

  if (isGraphFrozen(new Date())) {
    return NextResponse.json({ error: GRAPH_FREEZE_MESSAGE }, { status: 423 })
  }

  let body: { userId?: string; agree?: boolean; reasoning?: string; weight?: unknown }
  try {
    body = await request.json()
  } catch {
    return NextResponse.json({ error: 'Body must be valid JSON.' }, { status: 400 })
  }

  if (body.weight !== undefined) {
    return NextResponse.json({ error: 'weight is never accepted from the voter.' }, { status: 422 })
  }
  const userId = body.userId?.trim()
  if (!userId) return NextResponse.json({ error: 'userId is required.' }, { status: 422 })
  if (typeof body.agree !== 'boolean') {
    return NextResponse.json({ error: 'agree must be true or false.' }, { status: 422 })
  }

  const candidate = await prisma.equivalenceCandidate.findUnique({
    where: { id: candidateId },
    select: { id: true, status: true, argumentId: true, existingArgumentId: true },
  })
  if (!candidate) return NextResponse.json({ error: 'Candidate not found.' }, { status: 404 })

  const result = await prisma.$transaction(async tx => {
    await tx.groupingVote.upsert({
      where: { candidateId_userId: { candidateId, userId } },
      create: {
        candidateId,
        userId,
        agree: body.agree as boolean,
        reasoning: body.reasoning?.trim() || null,
      },
      update: { agree: body.agree as boolean, reasoning: body.reasoning?.trim() || null },
    })
    await tx.auditLog.create({
      data: {
        action: 'grouping_vote',
        targetType: 'EquivalenceCandidate',
        targetId: String(candidateId),
        rationale:
          body.reasoning?.trim() ||
          `${userId} voted the pair ${body.agree ? 'equivalent (group)' : 'distinct (keep separate)'}.`,
        payload: JSON.stringify({ userId, agree: body.agree }),
      },
    })

    const votes = await tx.groupingVote.findMany({
      where: { candidateId },
      select: { agree: true, weight: true },
    })
    const consensus = resolveConsensus(votes)
    const newStatus = OUTCOME_TO_STATUS[consensus.outcome]

    if (newStatus !== candidate.status) {
      await tx.equivalenceCandidate.update({
        where: { id: candidateId },
        data: {
          status: newStatus,
          consensus: consensus.agreeShare,
          resolvedAt: newStatus === 'open' ? null : new Date(),
        },
      })
      await tx.auditLog.create({
        data: {
          action: 'resolve_equivalence_candidate',
          targetType: 'EquivalenceCandidate',
          targetId: String(candidateId),
          rationale:
            `Weighted community agreement ${((consensus.agreeShare ?? 0) * 100).toFixed(0)}% ` +
            `across ${consensus.voteCount} votes moved the pair to "${newStatus}".`,
        },
      })
    } else {
      await tx.equivalenceCandidate.update({
        where: { id: candidateId },
        data: { consensus: consensus.agreeShare },
      })
    }

    return { consensus, newStatus }
  })

  // The verdict changed the pair's uniqueness. Recompute from both edges; the
  // later one is the edge whose uniqueness moves, and either may be later.
  const statusChanged = result.newStatus !== candidate.status
  const updatedArgumentIds = new Set<number>()
  const updatedBeliefIds = new Set<number>()
  if (statusChanged) {
    for (const argumentId of [candidate.argumentId, candidate.existingArgumentId]) {
      const pass = await propagateFromArgumentChange(argumentId)
      pass.updatedArgumentIds.forEach(a => updatedArgumentIds.add(a))
      pass.updatedBeliefIds.forEach(b => updatedBeliefIds.add(b))
    }
  }

  return NextResponse.json({
    candidateId,
    status: result.newStatus,
    agreeShare: result.consensus.agreeShare,
    voteCount: result.consensus.voteCount,
    propagation: statusChanged
      ? { updatedArgumentIds: [...updatedArgumentIds], updatedBeliefIds: [...updatedBeliefIds] }
      : null,
    note:
      result.newStatus === 'grouped'
        ? 'Grouped: the community agreed these are the same claim, so the later restatement now counts once (uniqueness 0 against the earlier one) and scores propagated.'
        : result.newStatus === 'kept-separate'
          ? 'Kept separate: the community found a real difference, so these two no longer discount each other and scores propagated.'
          : `Open: needs ${CONSENSUS_QUORUM}+ votes and ${CONSENSUS_THRESHOLD * 100}% weighted agreement either way.`,
  })
}
