/**
 * Integration tests for three-way (Truth / Importance / Linkage) score
 * propagation through a live SQLite database.
 *
 * Builds an isolated temp database from the committed migration chain, points
 * the Prisma singleton at it (via DATABASE_URL set before any import that pulls
 * `@/lib/prisma`), seeds a small belief graph, and asserts that editing each of
 * the three child-score sources ripples up to the parent argument's impact and
 * the parent belief's net score.
 *
 * Covers acceptance criteria 1–3 and the cycle-safety requirement of Task 6.
 */

import { describe, it, expect, beforeAll, afterAll } from 'vitest'
import Database from 'better-sqlite3'
import fs from 'fs'
import path from 'path'

const DB_PATH = path.resolve(__dirname, 'tmp-propagation.test.db')

// Module-level handles populated in beforeAll after DATABASE_URL is set, so the
// Prisma singleton binds to the temp database rather than the default dev.db.
/* eslint-disable @typescript-eslint/no-explicit-any */
let prisma: any
let propagateBeliefScores: any
let propagateFromLinkageChange: any
let propagateFromArgumentChange: any
let previewArgumentImpacts: any
/* eslint-enable @typescript-eslint/no-explicit-any */

// Seeded ids, filled during setup.
let gpId: number          // parent conclusion
let truthChildId: number  // the reason (Truth edge)
let impChildId: number    // the importance sub-belief (Importance edge)
let mainArgId: number     // gp ← truthChild, importance from impChild

function applyMigrations(file: string) {
  const db = new Database(file)
  const root = path.resolve(__dirname, '../../prisma/migrations')
  const dirs = fs
    .readdirSync(root)
    .filter(d => fs.existsSync(path.join(root, d, 'migration.sql')))
    .sort()
  for (const d of dirs) {
    db.exec(fs.readFileSync(path.join(root, d, 'migration.sql'), 'utf8'))
  }
  db.close()
}

beforeAll(async () => {
  if (fs.existsSync(DB_PATH)) fs.unlinkSync(DB_PATH)
  applyMigrations(DB_PATH)

  process.env.DATABASE_URL = `file:${DB_PATH}`

  // Dynamic imports AFTER DATABASE_URL is set so the singleton binds correctly.
  ;({ prisma } = await import('@/lib/prisma'))
  ;({
    propagateBeliefScores,
    propagateFromLinkageChange,
    propagateFromArgumentChange,
    previewArgumentImpacts,
  } = await import('@/lib/propagate-belief-scores'))

  const belief = (statement: string, slug: string) =>
    prisma.belief.create({ data: { slug, statement } })

  const gp = await belief('Adopt ranked-choice voting', 'rcv-gp')
  const truthChild = await belief('RCV eliminates the spoiler effect', 'rcv-truth')
  const impChild = await belief('The spoiler effect is a major, solvable problem', 'rcv-importance')
  const grand = await belief('Supporting sub-point', 'rcv-grand')
  gpId = gp.id
  truthChildId = truthChild.id
  impChildId = impChild.id

  // Give truthChild a net truth of 1.0 (single agree argument, full impact).
  await prisma.argument.create({
    data: {
      parentBeliefId: truthChild.id,
      beliefId: grand.id,
      side: 'agree',
      linkageScore: 1.0,
      importanceScore: 1.0,
      impactScore: 60,
    },
  })

  // Give impChild a net score of +50 → derived importance 0.75.
  // pro 30, con 10 → overall = (30 - 10) / 40 * 100 = 50.
  await prisma.argument.create({
    data: {
      parentBeliefId: impChild.id,
      beliefId: grand.id,
      side: 'agree',
      linkageScore: 1.0,
      importanceScore: 1.0,
      impactScore: 30,
    },
  })
  await prisma.argument.create({
    data: {
      parentBeliefId: impChild.id,
      beliefId: grand.id,
      side: 'disagree',
      linkageScore: 1.0,
      importanceScore: 1.0,
      impactScore: -10,
    },
  })

  // The main argument under test: gp ← truthChild, importance sourced from impChild.
  const mainArg = await prisma.argument.create({
    data: {
      parentBeliefId: gp.id,
      beliefId: truthChild.id,
      importanceBeliefId: impChild.id,
      side: 'agree',
      linkageScore: 0.8,
      importanceScore: 1.0, // stale manual value; derivation should overwrite it
      impactScore: 0,
    },
  })
  mainArgId = mainArg.id
}, 60_000)

afterAll(async () => {
  if (prisma) await prisma.$disconnect()
  if (fs.existsSync(DB_PATH)) fs.unlinkSync(DB_PATH)
})

describe('Importance edge: editing the importance sub-belief', () => {
  it('derives importanceScore from the sub-belief and recomputes impact', async () => {
    await propagateBeliefScores(impChildId)

    const arg = await prisma.argument.findUnique({ where: { id: mainArgId } })
    // impChild net score +50 → importance 0.75 (overwrites the stale 1.0).
    expect(arg.importanceScore).toBeCloseTo(0.75, 5)
    // impact = +1.0(truth) × 0.8(linkage) × 0.75(importance) × 100 = 60.
    expect(arg.impactScore).toBeCloseTo(60, 5)
  })

  it('updates the parent belief net score with no manual entry', async () => {
    const gp = await prisma.belief.findUnique({ where: { id: gpId } })
    // gp has a single agree argument (impact 60) → net score +100.
    expect(gp.positivity).toBeCloseTo(100, 5)
  })

  it('reacts when the importance sub-belief is weakened', async () => {
    // Flip the importance debate negative: net score becomes -50 → importance 0.25.
    await prisma.argument.updateMany({
      where: { parentBeliefId: impChildId, side: 'agree' },
      data: { impactScore: 10 },
    })
    await prisma.argument.updateMany({
      where: { parentBeliefId: impChildId, side: 'disagree' },
      data: { impactScore: -30 },
    })

    await propagateBeliefScores(impChildId)

    const arg = await prisma.argument.findUnique({ where: { id: mainArgId } })
    expect(arg.importanceScore).toBeCloseTo(0.25, 5)
    // impact = 1.0 × 0.8 × 0.25 × 100 = 20.
    expect(arg.impactScore).toBeCloseTo(20, 5)
  })
})

describe('Truth edge: editing the reason belief', () => {
  it('re-derives importance and recomputes impact from the truth child', async () => {
    // Restore importance belief to +50 (importance 0.75) for a clean assertion.
    await prisma.argument.updateMany({
      where: { parentBeliefId: impChildId, side: 'agree' },
      data: { impactScore: 30 },
    })
    await prisma.argument.updateMany({
      where: { parentBeliefId: impChildId, side: 'disagree' },
      data: { impactScore: -10 },
    })
    // Re-derive importance via the importance edge first.
    await propagateBeliefScores(impChildId)

    // Now propagate from the Truth child. truthChild truth stays 1.0.
    await propagateBeliefScores(truthChildId)

    const arg = await prisma.argument.findUnique({ where: { id: mainArgId } })
    expect(arg.importanceScore).toBeCloseTo(0.75, 5)
    expect(arg.impactScore).toBeCloseTo(60, 5)
  })
})

describe('Linkage edge: editing the linkage sub-debate', () => {
  it('recomputes linkage from the sub-debate and ripples to impact', async () => {
    // Two "agree" linkage arguments, no opposition → linkage A/(A+D) = 1.0.
    await prisma.linkageArgument.create({
      data: { argumentId: mainArgId, side: 'agree', statement: 'Direct causal mechanism', strength: 1.0 },
    })
    await prisma.linkageArgument.create({
      data: { argumentId: mainArgId, side: 'agree', statement: 'Corroborated by data', strength: 1.0 },
    })

    await propagateFromLinkageChange(mainArgId)

    const arg = await prisma.argument.findUnique({ where: { id: mainArgId } })
    expect(arg.linkageScore).toBeCloseTo(1.0, 5)
    // impact = 1.0(truth) × 1.0(linkage) × 0.75(importance) × 100 = 75.
    expect(arg.impactScore).toBeCloseTo(75, 5)
  })
})

describe('Uniqueness edge: restatements are discounted at scoring time', () => {
  it('persists uniqueness 1.0 and the child tree score for a lone argument', async () => {
    const arg = await prisma.argument.findUnique({ where: { id: mainArgId } })
    // Recomputed several times above; the only same-side sibling context is itself.
    expect(arg.uniquenessScore).toBeCloseTo(1.0, 5)
    // argumentScore = truthChild's own tree score (1.0 → 100), computed not hand-set.
    expect(arg.argumentScore).toBeCloseTo(100, 5)
  })

  it('discounts a near-duplicate same-side sibling and keeps the original whole', async () => {
    // A second reason under gp whose claim restates the first one nearly verbatim.
    const dupChild = await prisma.belief.create({
      data: { slug: 'rcv-truth-dup', statement: 'RCV eliminates the spoiler effect entirely' },
    })
    await prisma.argument.create({
      data: {
        parentBeliefId: gpId,
        beliefId: dupChild.id,
        side: 'agree',
        claim: 'RCV eliminates the spoiler effect',
        linkageScore: 0.8,
        importanceScore: 0.75,
        impactScore: 0,
      },
    })

    await propagateBeliefScores(dupChild.id)

    const args = await prisma.argument.findMany({
      where: { parentBeliefId: gpId, side: 'agree' },
      orderBy: { createdAt: 'asc' },
    })
    const original = args.find((a: { id: number }) => a.id === mainArgId)
    const duplicate = args.find((a: { id: number }) => a.id !== mainArgId)

    // The restatement is heavily discounted; the first statement keeps credit.
    expect(duplicate.uniquenessScore).toBeLessThan(0.5)
    expect(Math.abs(duplicate.impactScore)).toBeLessThan(
      Math.abs(duplicate.linkageScore) * duplicate.importanceScore * 100,
    )
    // Propagating the duplicate's child does not re-touch the original edge,
    // and the original's stored uniqueness stays undiscounted.
    expect(original.uniquenessScore).toBeCloseTo(1.0, 5)
  }, 20_000)

  it('a genuinely novel argument keeps ~full uniqueness', async () => {
    const novelChild = await prisma.belief.create({
      data: { slug: 'rcv-novel', statement: 'Ranked ballots raise turnout among independents' },
    })
    await prisma.argument.create({
      data: {
        parentBeliefId: gpId,
        beliefId: novelChild.id,
        side: 'agree',
        claim: 'Ranked ballots raise turnout among independents',
        linkageScore: 0.6,
        importanceScore: 1.0,
        impactScore: 0,
      },
    })

    await propagateBeliefScores(novelChild.id)

    const novel = await prisma.argument.findFirst({
      where: { parentBeliefId: gpId, beliefId: novelChild.id },
    })
    expect(novel.uniquenessScore).toBeGreaterThan(0.7)
  }, 20_000)

  it('a grouped community verdict makes a paraphrase the wording missed count once', async () => {
    const paraChild = await prisma.belief.create({
      data: { slug: 'rcv-paraphrase', statement: 'Instant-runoff ballots stop third candidates splitting votes' },
    })
    const para = await prisma.argument.create({
      data: {
        parentBeliefId: gpId,
        beliefId: paraChild.id,
        side: 'agree',
        claim: 'Instant-runoff ballots stop third candidates splitting votes',
        linkageScore: 0.8,
        importanceScore: 1.0,
        impactScore: 0,
      },
    })
    await propagateFromArgumentChange(para.id)
    const before = await prisma.argument.findUnique({ where: { id: para.id } })
    expect(before.uniquenessScore).toBeGreaterThan(0.7)
    expect(Math.abs(before.impactScore)).toBeGreaterThan(0)

    await prisma.equivalenceCandidate.create({
      data: { argumentId: para.id, existingArgumentId: mainArgId, similarity: 0.55, status: 'grouped' },
    })
    await propagateFromArgumentChange(para.id)

    const after = await prisma.argument.findUnique({ where: { id: para.id } })
    const original = await prisma.argument.findUnique({ where: { id: mainArgId } })
    expect(after.uniquenessScore).toBe(0)
    expect(after.impactScore).toBe(0)
    expect(original.uniquenessScore).toBeCloseTo(1.0, 5)
  }, 20_000)

  it('a kept-separate verdict lifts the mechanical discount on that pair', async () => {
    const dup = await prisma.argument.findFirst({
      where: { parentBeliefId: gpId, belief: { slug: 'rcv-truth-dup' } },
    })
    expect(dup.uniquenessScore).toBeLessThan(0.5)

    await prisma.equivalenceCandidate.create({
      data: { argumentId: dup.id, existingArgumentId: mainArgId, similarity: 0.9, status: 'kept-separate' },
    })
    await propagateFromArgumentChange(dup.id)

    const after = await prisma.argument.findUnique({ where: { id: dup.id } })
    expect(after.uniquenessScore).toBeCloseTo(1.0, 5)
  }, 20_000)

  it('an open candidate changes nothing', async () => {
    const novel = await prisma.argument.findFirst({
      where: { parentBeliefId: gpId, belief: { slug: 'rcv-novel' } },
    })
    const before = novel.uniquenessScore
    await prisma.equivalenceCandidate.create({
      data: { argumentId: novel.id, existingArgumentId: mainArgId, similarity: 0.6 },
    })
    await propagateFromArgumentChange(novel.id)
    const after = await prisma.argument.findUnique({ where: { id: novel.id } })
    expect(after.uniquenessScore).toBeCloseTo(before, 10)
  }, 20_000)
})

describe('Criterion edge: yardsticks are scored sub-debates that weigh evidence', () => {
  let pageId: number
  let criterionId: number
  let criterionBeliefId: number

  it('derives a criterion quality from its sub-debate and weighs measured evidence by it', async () => {
    const page = await prisma.belief.create({ data: { slug: 'yardstick-page', statement: 'Yardstick page' } })
    pageId = page.id
    const criterionBelief = await prisma.belief.create({
      data: { slug: 'sentiment-is-a-good-measure', statement: 'Survey sentiment is a good measure here' },
    })
    criterionBeliefId = criterionBelief.id
    const reason = await prisma.belief.create({
      data: { slug: 'sentiment-measures-perception', statement: 'Sentiment measures perception, not outcomes' },
    })
    // Sub-debate argued down: pro 7.5, con 30 → net −60 → quality 0.2.
    await prisma.argument.create({
      data: { parentBeliefId: criterionBelief.id, beliefId: reason.id, side: 'disagree', linkageScore: 0.8, impactScore: -30 },
    })
    await prisma.argument.create({
      data: { parentBeliefId: criterionBelief.id, beliefId: reason.id, side: 'agree', claim: 'cheap at scale', linkageScore: 0.5, impactScore: 7.5 },
    })
    const criterion = await prisma.objectiveCriteria.create({
      data: { beliefId: page.id, description: 'Survey sentiment', criterionBeliefId: criterionBelief.id, totalScore: 0.9 },
    })
    criterionId = criterion.id

    // Two equal evidence rows on opposite sides; only the supporting one is
    // measured by the weak yardstick, so the page must net negative.
    for (const side of ['supporting', 'weakening']) {
      await prisma.evidence.create({
        data: {
          beliefId: page.id,
          side,
          description: `${side} poll`,
          impactScore: 40,
          verificationStatus: 'VERIFIED',
          criterionId: side === 'supporting' ? criterion.id : null,
        },
      })
    }

    await propagateBeliefScores(criterionBeliefId)

    const fresh = await prisma.objectiveCriteria.findUnique({ where: { id: criterionId } })
    expect(fresh.totalScore).toBeCloseTo(0.2, 2)
    const freshPage = await prisma.belief.findUnique({ where: { id: pageId } })
    // supporting 40 × 0.2 = 8 vs weakening 40 → (8 − 40) / 48 × 100 ≈ −66.7
    expect(freshPage.positivity).toBeCloseTo(-66.7, 0)
  }, 20_000)

  it('re-arguing the yardstick re-weighs the evidence and the page that uses it', async () => {
    const support = await prisma.belief.create({
      data: { slug: 'sentiment-tracks-outcomes', statement: 'Sentiment tracks measured outcomes here' },
    })
    await prisma.argument.create({
      data: { parentBeliefId: criterionBeliefId, beliefId: support.id, side: 'agree', linkageScore: 0.9, impactScore: 60 },
    })
    await propagateBeliefScores(criterionBeliefId)

    const fresh = await prisma.objectiveCriteria.findUnique({ where: { id: criterionId } })
    expect(fresh.totalScore).toBeGreaterThan(0.2)
    const freshPage = await prisma.belief.findUnique({ where: { id: pageId } })
    expect(freshPage.positivity).toBeGreaterThan(-66.7)
  }, 20_000)

  it('the leaf pass leaves a debated criterion at its derived quality', async () => {
    const before = await prisma.objectiveCriteria.findUnique({ where: { id: criterionId } })
    const { recomputeLeafScores } = await import('@/lib/recompute-leaf-scores')
    await recomputeLeafScores()
    const after = await prisma.objectiveCriteria.findUnique({ where: { id: criterionId } })
    expect(after.totalScore).toBe(before.totalScore)
  }, 20_000)
})

describe('Cycle safety', () => {
  it('terminates when beliefs reference each other in a cycle', async () => {
    const a = await prisma.belief.create({ data: { slug: 'cycle-a', statement: 'Belief A' } })
    const b = await prisma.belief.create({ data: { slug: 'cycle-b', statement: 'Belief B' } })

    // A ← B and B ← A : a directed cycle in the argument graph.
    await prisma.argument.create({
      data: { parentBeliefId: a.id, beliefId: b.id, side: 'agree', linkageScore: 0.5, importanceScore: 1.0, impactScore: 0 },
    })
    await prisma.argument.create({
      data: { parentBeliefId: b.id, beliefId: a.id, side: 'agree', linkageScore: 0.5, importanceScore: 1.0, impactScore: 0 },
    })

    // Should return (the visited-set breaks the cycle) rather than hang.
    const result = await propagateBeliefScores(a.id)
    expect(result).toHaveProperty('updatedBeliefIds')
    expect(Array.isArray(result.updatedArgumentIds)).toBe(true)
  }, 20_000)
})

describe('Dry-run preview parity', () => {
  it('previewArgumentImpacts projects exactly what propagateBeliefScores then writes', async () => {
    const preview = await previewArgumentImpacts(truthChildId)
    expect(preview.length).toBeGreaterThan(0)

    await propagateBeliefScores(truthChildId)

    for (const p of preview) {
      const arg = await prisma.argument.findUnique({ where: { id: p.argumentId } })
      expect(arg.impactScore).toBeCloseTo(p.projectedImpactScore, 5)
      expect(arg.importanceScore).toBeCloseTo(p.effectiveImportance, 5)
      expect(arg.uniquenessScore).toBeCloseTo(p.uniqueness, 5)
    }
  }, 20_000)
})
