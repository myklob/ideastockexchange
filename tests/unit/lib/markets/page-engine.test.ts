import fs from 'fs'
import path from 'path'
import {
  DEFAULT_CONSTANTS,
  EVIDENCE_TIERS,
  evidencePrior,
  extractPageArchive,
  fsum,
  PageModel,
  scoreCorpus,
  truthFromArchive,
  type PageArchive,
  type PageCorpus,
} from '@/lib/markets/page-engine'

const DIR = path.resolve(__dirname, '../../../../tools/static-site/conformance')
const corpus = JSON.parse(fs.readFileSync(path.join(DIR, 'corpus.json'), 'utf8')) as PageCorpus
const expected = JSON.parse(fs.readFileSync(path.join(DIR, 'expected.json'), 'utf8')) as {
  pages: Record<string, Record<string, unknown>>
  edges: Record<string, Record<string, unknown>>
}
const TOL = 1e-9

describe('page engine: tools/static-site/conformance.py', () => {
  const got = scoreCorpus(corpus)

  it('carries the same evidence tiers and constants as the corpus file', () => {
    expect(Object.fromEntries(corpus.tiers!.map(t => [t.etype, t.weight]))).toEqual(EVIDENCE_TIERS)
    expect(Object.fromEntries(corpus.constants!.map(c => [c.name, c.value]))).toEqual(DEFAULT_CONSTANTS)
  })

  for (const table of ['pages', 'edges'] as const) {
    it(`reproduces every number in expected.json ${table}`, () => {
      const bad: string[] = []
      for (const [key, want] of Object.entries(expected[table])) {
        const have = got[table][key]
        if (!have) {
          bad.push(`${table}[${key}] missing`)
          continue
        }
        for (const [field, v] of Object.entries(want)) {
          if (typeof v !== 'number') continue
          const g = have[field]
          if (typeof g !== 'number') bad.push(`${table}[${key}].${field} missing`)
          else if (Math.abs(g - v) > TOL) bad.push(`${table}[${key}].${field}: expected ${v}, got ${g}`)
        }
      }
      const extra = Object.keys(got[table]).filter(k => !(k in expected[table]))
      if (extra.length) bad.push(`${table}: unexpected rows ${extra.join(', ')}`)
      expect(bad).toEqual([])
      expect(Object.keys(expected[table]).length).toBeGreaterThan(20)
    })
  }
})

describe('page engine: snapshot archives', () => {
  const full = new PageModel(corpus)

  it('scores every page exactly as the whole corpus does, from its archive alone', () => {
    for (const p of corpus.pages) {
      const archive = JSON.parse(JSON.stringify(extractPageArchive(corpus, p.id))) as PageArchive
      expect(truthFromArchive(archive)).toBe(full.truth(p.id))
    }
  })

  it('keeps only what the score reads', () => {
    const archive = extractPageArchive(corpus, 23, 'premise-better-established')
    expect(archive.pages.map(p => p.id)).toEqual([2, 23])
    expect(archive.edges.every(e => e.page_id === 23)).toBe(true)
    expect(archive.rootKey).toBe('premise-better-established')
    expect(archive.tiers).toHaveLength(18)
  })
})

describe('page engine: the parts a corpus rarely exercises', () => {
  it('fsum is exactly rounded, whatever order the values arrive in', () => {
    expect(fsum([0.1, 0.2, 0.3])).toBe(0.6)
    expect(fsum([1e100, 1, -1e100])).toBe(1)
    expect(fsum([])).toBe(0)
  })

  it('reads numbers the way Python float() does, and refuses what it refuses', () => {
    expect(evidencePrior({ etype: 'statistics', erp: '90%' }).erp).toBe(90)
    expect(evidencePrior({ etype: 'statistics', erp: ' 1_0 ' }).erp).toBe(10)
    expect(evidencePrior({ etype: 'statistics', erp: '' }).erp).toBe(100)
    expect(evidencePrior({ etype: 'statistics', erp: true }).erp).toBe(100)
    expect(evidencePrior({ etype: 'statistics', erp: 'nan' }).erp).toBe(0)
  })

  it('starts an unargued linkage page at DEFLINK, so opening it moves nothing', () => {
    expect(evidencePrior({ kind: 'linkage' }).p0).toBe(1)
    expect(evidencePrior({ kind: 'claim' }).p0).toBe(0.5)
  })
})
