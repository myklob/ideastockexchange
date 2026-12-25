/**
 * The games read scores and nothing reads the games. A unit's stats, a tank's
 * stats and a player's character are worked out from numbers the scoring
 * engine already published; no score, ranking or page is worked out from them.
 *
 * Held as a source scan in both directions, the way the market firewall is:
 *   1. No scoring or graph module imports or names a game module.
 *   2. No game file writes to a graph model.
 */

import { describe, it, expect } from 'vitest'
import fs from 'fs'
import path from 'path'

const SRC_ROOT = path.resolve(__dirname, '../../../src')

function walk(dir: string): string[] {
  if (!fs.existsSync(dir)) return []
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap(entry => {
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) return walk(full)
    return /\.(ts|tsx)$/.test(entry.name) ? [full] : []
  })
}

const GAME_FILES = [
  path.join(SRC_ROOT, 'lib/battlefield.ts'),
  path.join(SRC_ROOT, 'lib/battlefield-data.ts'),
  path.join(SRC_ROOT, 'lib/battlefield-pairings.ts'),
  path.join(SRC_ROOT, 'lib/arena-tank.ts'),
  ...walk(path.join(SRC_ROOT, 'app/battlefield')),
  ...walk(path.join(SRC_ROOT, 'app/arena')),
  ...walk(path.join(SRC_ROOT, 'app/api/battlefield')),
]

const SCORING_FILES = [
  ...walk(path.join(SRC_ROOT, 'core/scoring')),
  ...walk(path.join(SRC_ROOT, 'core/reasonrank')),
  path.join(SRC_ROOT, 'lib/propagate-belief-scores.ts'),
  path.join(SRC_ROOT, 'lib/reason-rank.ts'),
  path.join(SRC_ROOT, 'lib/truth-score.ts'),
  path.join(SRC_ROOT, 'lib/grounding.ts'),
  path.join(SRC_ROOT, 'features/belief-analysis/data/fetch-belief.ts'),
  path.join(SRC_ROOT, 'lib/agent-ingest/ingest.ts'),
].filter(f => fs.existsSync(f))

const GAME_REFERENCE =
  /battlefield|arena-tank|BeliefUnitStats|computeBeliefUnitStats|PlayerCharacterStats|computePlayerStats|TankStats|computeTankBaseStats/i

const GRAPH_WRITE =
  /\.(belief|argument|evidence|linkageArgument|linkageFiveStepCheck|linkageAssumption|linkageVote)\.(create|update|upsert|delete|createMany|updateMany|deleteMany)\b/

describe('games firewall: games read scores, and no score reads a game', () => {
  it('no scoring or graph module names a game module', () => {
    expect(SCORING_FILES.length).toBeGreaterThan(3)
    const offenders = SCORING_FILES.filter(f => GAME_REFERENCE.test(fs.readFileSync(f, 'utf8')))
    expect(offenders.map(f => path.relative(SRC_ROOT, f))).toEqual([])
  })

  it('no game file writes to a graph model', () => {
    expect(GAME_FILES.filter(f => fs.existsSync(f)).length).toBeGreaterThan(8)
    const offenders = GAME_FILES.filter(
      f => fs.existsSync(f) && GRAPH_WRITE.test(fs.readFileSync(f, 'utf8')),
    )
    expect(offenders.map(f => path.relative(SRC_ROOT, f))).toEqual([])
  })

  it('the scan would catch a scoring file that imported the game', () => {
    expect(GAME_REFERENCE.test("import { computeBeliefUnitStats } from '@/lib/battlefield'")).toBe(true)
    expect(GRAPH_WRITE.test('await prisma.belief.update({ where, data })')).toBe(true)
  })
})
