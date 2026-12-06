import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { EQUIVALENCE_BANDS, MERGE_THRESHOLD, equivalenceBand } from '@/core/scoring/equivalence-bands'
import { calculateBeliefEquivalencyScore } from '@/core/scoring/all-scores'

describe('equivalence verdict bands', () => {
  it('uses the same cut points as the published static site', () => {
    const py = readFileSync(join(process.cwd(), 'tools/static-site/build_subpages.py'), 'utf8')
    const block = py.slice(py.indexOf('EQUIV_BANDS = '), py.indexOf('\n\n', py.indexOf('EQUIV_BANDS = ')))
    const cuts = [...block.matchAll(/\((\d\.\d+),/g)].map(m => Number(m[1]))
    expect(cuts.length).toBeGreaterThan(0)
    expect(EQUIVALENCE_BANDS.map(b => b.min)).toEqual(cuts)
  })

  it('places each boundary score in the band that starts at it', () => {
    expect(equivalenceBand(0.9).relationship).toBe('identical')
    expect(equivalenceBand(0.8999).relationship).toBe('near-identical')
    expect(equivalenceBand(0.75).relationship).toBe('near-identical')
    expect(equivalenceBand(0.7499).relationship).toBe('overlapping')
    expect(equivalenceBand(0.5).relationship).toBe('overlapping')
    expect(equivalenceBand(0.4999).relationship).toBe('distinct')
    expect(equivalenceBand(0).relationship).toBe('distinct')
    expect(equivalenceBand(1.5).relationship).toBe('identical')
    expect(equivalenceBand(-1).relationship).toBe('distinct')
  })

  it('makes the paraphrase line the merge band', () => {
    expect(MERGE_THRESHOLD).toBe(0.9)
  })

  it('drives the engine relationship label', () => {
    const same = calculateBeliefEquivalencyScore('We should reduce carbon emissions.', 'We should reduce carbon emissions.')
    expect(same.relationship).toBe('identical')
    const r = calculateBeliefEquivalencyScore('We should raise the minimum wage.', 'We should abolish the estate tax.', 0.6)
    expect(r.relationship).toBe(equivalenceBand(r.equivalencyScore).relationship)
  })
})
