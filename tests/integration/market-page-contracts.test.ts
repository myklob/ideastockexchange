/**
 * Contracts on a published belief page settle on the page engine: the site's own scorer, ported and held to
 * tools/static-site/conformance.py. The published site is replaced here by the conformance corpus, served in
 * the same two-file shape (ise.json plus pages_index.json), so nothing touches the network.
 */

import { describe, it, expect, beforeAll, afterAll, vi } from 'vitest'
import Database from 'better-sqlite3'
import fs from 'fs'
import path from 'path'
import { PageModel, type PageCorpus } from '@/lib/markets/page-engine'
import { assemblePublishedCorpus, type PublishedCorpus } from '@/lib/markets/published-corpus'

const DB_PATH = path.resolve(__dirname, 'tmp-market-page-contracts.test.db')
const CORPUS = JSON.parse(
  fs.readFileSync(path.resolve(__dirname, '../../tools/static-site/conformance/corpus.json'), 'utf8'),
) as PageCorpus
const ROOT_KEY = 'page-1'
const ROOT_TRUTH = new PageModel(CORPUS).truth(1)

function published(shift = 0): PublishedCorpus {
  const m = new PageModel(CORPUS)
  const pages = CORPUS.pages.map(p => ({
    id: p.id,
    key: `page-${p.id}`,
    kind: p.kind,
    text: p.text ?? null,
    truth: Math.round((m.truth(p.id) + (p.id === 1 ? shift : 0)) * 1e6) / 1e6,
  }))
  return assemblePublishedCorpus(CORPUS, { built_from: 'abc1234', built_on: '2026-12-01', pages }, 'https://example.test/data/')
}

vi.mock('@/lib/markets/published-corpus', async importOriginal => {
  const real = await importOriginal<typeof import('@/lib/markets/published-corpus')>()
  return { ...real, loadPublishedCorpus: async () => published() }
})

/* eslint-disable @typescript-eslint/no-explicit-any */
let prisma: any
let service: any
let settle: any
let engine: any
let epochLib: any
/* eslint-enable @typescript-eslint/no-explicit-any */
let EPOCH_A: string
let EPOCH_B: string

function applyMigrations(file: string) {
  const db = new Database(file)
  const root = path.resolve(__dirname, '../../prisma/migrations')
  for (const d of fs.readdirSync(root).filter(d => fs.existsSync(path.join(root, d, 'migration.sql'))).sort()) {
    db.exec(fs.readFileSync(path.join(root, d, 'migration.sql'), 'utf8'))
  }
  db.close()
}

const afterBoundary = (epoch: string) => new Date(epochLib.epochBoundary(epoch).getTime() + 3600 * 1000)

beforeAll(async () => {
  if (fs.existsSync(DB_PATH)) fs.unlinkSync(DB_PATH)
  applyMigrations(DB_PATH)
  process.env.DATABASE_URL = `file:${DB_PATH}`
  ;({ prisma } = await import('@/lib/prisma'))
  service = await import('@/lib/markets/service')
  settle = await import('@/lib/markets/settle')
  engine = await import('@/lib/markets/engine')
  epochLib = await import('@/lib/markets/epoch')
  EPOCH_A = epochLib.nextEpoch(epochLib.epochLabelFor(new Date()))
  EPOCH_B = epochLib.nextEpoch(EPOCH_A)
})

afterAll(async () => {
  await prisma?.$disconnect()
  if (fs.existsSync(DB_PATH)) fs.unlinkSync(DB_PATH)
})

describe('contracts on a published belief page', () => {
  let above: string
  let below: string
  let later: string

  it('opens only on a belief page the site publishes, and records its statement', async () => {
    const c = await service.createContract({
      pageKey: ROOT_KEY, thresholdValue: 0.04, direction: 'ABOVE', resolutionEpoch: EPOCH_A,
    })
    above = c.id
    expect(c.beliefId).toBeNull()
    expect(c.pageStatement).toBe('The root belief under test')
    below = (await service.createContract({
      pageKey: ROOT_KEY, thresholdValue: 0.04, direction: 'BELOW', resolutionEpoch: EPOCH_A,
    })).id
    later = (await service.createContract({
      pageKey: ROOT_KEY, thresholdValue: 0.04, direction: 'ABOVE', resolutionEpoch: EPOCH_B,
    })).id

    await expect(service.createContract({
      pageKey: 'page-2', thresholdValue: 0.5, direction: 'ABOVE', resolutionEpoch: EPOCH_A,
    })).rejects.toThrow(/No belief page/)
    await expect(service.createContract({
      pageKey: 'no-such-page', thresholdValue: 0.5, direction: 'ABOVE', resolutionEpoch: EPOCH_A,
    })).rejects.toThrow(/No belief page/)
  })

  it('reads its live score from the page engine', async () => {
    const contract = await prisma.marketContract.findUnique({ where: { id: above } })
    expect(await service.currentContractScore(prisma, contract)).toBe(ROOT_TRUTH)
  })

  it('settles on the page engine, and the archive reproduces the score exactly', async () => {
    expect(ROOT_TRUTH).toBeGreaterThan(0.04)
    await service.tradeLmsr({ contractId: above, username: 'pia', outcome: 'YES', side: 'BUY', shares: 10 })
    const before = (await prisma.user.findUnique({ where: { username: 'pia' } })).currentBalance

    const summary = await settle.runEpoch(EPOCH_A, afterBoundary(EPOCH_A), async () => published())
    expect(summary.snapshotsRefused).toEqual([])

    const snap = await prisma.epochSnapshot.findUnique({ where: { pageKey_epoch: { pageKey: ROOT_KEY, epoch: EPOCH_A } } })
    expect(snap.beliefId).toBeNull()
    expect(snap.algorithmVersion).toBe(engine.PAGE_ENGINE_VERSION)
    expect(snap.truthScore).toBe(ROOT_TRUTH)
    expect(engine.recomputeFromArchive(snap.graphArchive, snap.algorithmVersion)).toBe(snap.truthScore)
    const archive = JSON.parse(snap.graphArchive)
    expect(archive.rootKey).toBe(ROOT_KEY)
    expect(archive.source.builtFrom).toBe('abc1234')

    expect((await prisma.marketContract.findUnique({ where: { id: above } })).finalOutcome).toBe('YES')
    expect((await prisma.marketContract.findUnique({ where: { id: below } })).finalOutcome).toBe('NO')
    const after = (await prisma.user.findUnique({ where: { username: 'pia' } })).currentBalance
    expect(after).toBeCloseTo(before + 10, 6)
  })

  it('refuses to snapshot when the port and the site disagree, and leaves the contract open', async () => {
    const summary = await settle.runEpoch(EPOCH_B, afterBoundary(EPOCH_B), async () => published(0.01))
    expect(summary.snapshotsRefused).toHaveLength(1)
    expect(summary.snapshotsRefused[0].reason).toMatch(/drifted/)
    expect(await prisma.epochSnapshot.findUnique({ where: { pageKey_epoch: { pageKey: ROOT_KEY, epoch: EPOCH_B } } })).toBeNull()
    expect((await prisma.marketContract.findUnique({ where: { id: later } })).status).toBe('OPEN')

    const retry = await settle.runEpoch(EPOCH_B, afterBoundary(EPOCH_B), async () => published())
    expect(retry.snapshotsCreated).toBe(1)
    expect((await prisma.marketContract.findUnique({ where: { id: later } })).status).toBe('SETTLED')
  })

  it('refuses an archive scored by a version this build has no engine for', () => {
    expect(() => engine.recomputeFromArchive('{}', 'ise-argued-truth-v9.9')).toThrow(/no engine/)
  })
})
