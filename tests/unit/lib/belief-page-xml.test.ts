import { execFileSync, spawnSync } from 'child_process'
import fs from 'fs'
import os from 'os'
import path from 'path'
import { describe, expect, it } from 'vitest'
import {
  BeliefPageXmlError,
  beliefPageToHtmlInput,
  checkBeliefPage,
  emptyBeliefPage,
  parseBeliefPageXml,
  serializeBeliefPage,
} from '@/lib/belief-page-xml'
import { renderBeliefHtml } from '@/lib/html-generator/belief-html'

const SCHEMAS = path.resolve(__dirname, '../../../src/core/schemas')
const XSD = path.join(SCHEMAS, 'ise-belief-page.schema.xsd')
const EXAMPLE = fs.readFileSync(path.join(SCHEMAS, 'ise-belief-page.example.xml'), 'utf8')

const hasXmllint = spawnSync('xmllint', ['--version']).status === 0

function xsdValid(xml: string): boolean {
  const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'bel-xml-')), 'page.xml')
  fs.writeFileSync(file, xml)
  try {
    execFileSync('xmllint', ['--noout', '--schema', XSD, file], { stdio: 'pipe' })
    return true
  } catch {
    return false
  }
}

describe('parseBeliefPageXml on the worked example', () => {
  const page = parseBeliefPageXml(EXAMPLE)

  it('reads the belief and every section', () => {
    expect(page.id).toBe('bel-gun-control')
    expect(page.topicCategory).toBe('Policy')
    expect(page.lastUpdated).toBe('2026-04-18')
    expect(page.reasonsToAgree.map((r) => r.page)).toEqual([
      'bel-mass-shooting-frequency',
      'bel-international-gun-comparison',
      'bel-guns-public-health',
    ])
    expect(page.reasonsToDisagree).toHaveLength(3)
    expect(page.evidence.map((e) => [e.tier, e.stance, e.bearsOn])).toContainEqual(['T2', 'weakens', 'rta-gun-control-001'])
    expect(page.values.rankings[0].crossContext[0].otherTopic).toBe('bel-immigration-enforcement')
    expect(page.values.opponents.actual).toMatch(/^gun ownership identity/)
    expect(page.interests.shared).toHaveLength(3)
    expect(page.interests.linkages[0].valueElevated).toBe('val-gun-control-002')
    expect(page.assumptions.toReject.map((a) => a.id)).toContain('asm-gun-control-r02')
    expect(page.costBenefit.costs).toHaveLength(3)
    expect(page.resolution.obstacles[0].label).toBe('NRA political influence')
    expect(page.biases.opponents).toHaveLength(2)
    expect(page.mapping.similar.map((r) => r.stance)).toEqual(['more-extreme', 'more-moderate'])
    expect(page.definitions.at(-1)?.term).toBe('cross-context consistency')
  })

  it('keeps blank scores blank', () => {
    expect(page.score).toBe('')
    expect(page.reasonsToAgree.every((r) => r.score === '' && r.linkage === '' && r.importance === '')).toBe(true)
  })

  it('finds nothing wrong with it', () => {
    expect(checkBeliefPage(page)).toEqual([])
  })
})

describe('serializeBeliefPage', () => {
  it('round-trips the example without loss', () => {
    const page = parseBeliefPageXml(EXAMPLE)
    expect(parseBeliefPageXml(serializeBeliefPage(page))).toEqual(page)
  })

  it('escapes markup in attributes and text', () => {
    const page = emptyBeliefPage('bel-a', 'Tax "A" & <B>', 'Policy')
    page.values.supporters.advertised = 'safety & <order>'
    expect(parseBeliefPageXml(serializeBeliefPage(page))).toEqual(page)
  })

  it.runIf(hasXmllint)('writes documents the XSD accepts, the example and an empty page alike', () => {
    expect(xsdValid(EXAMPLE.replace('tier="T2"', 'tier="T9"'))).toBe(false)
    expect(xsdValid(EXAMPLE)).toBe(true)
    expect(xsdValid(serializeBeliefPage(parseBeliefPageXml(EXAMPLE)))).toBe(true)
    expect(xsdValid(serializeBeliefPage(emptyBeliefPage('bel-nothing-filed', 'Nothing filed yet')))).toBe(true)
  })
})

describe('what the published site needs from the format', () => {
  const page = () => {
    const p = emptyBeliefPage('bel-tax-carbon', 'We should tax carbon.', 'Climate')
    p.reasonsToAgree.push({
      id: 'rta-tax-carbon-001',
      label: 'Taxing a good reduces how much of it people buy, which is the mechanism a carbon tax relies on.',
      page: 'bel-taxes-cut-use',
      score: '',
      linkage: '',
      importance: '',
    })
    p.evidence.push({ id: 'ev-tax-carbon-001', tier: '', source: '', stance: 'supports', bearsOn: 'bel-tax-carbon', linkage: '', format: '', description: 'A finding with no source type named.' })
    p.interests.rankings.push({ id: 'int-tax-carbon-001', label: 'Households want cheap energy.', side: 'opponents', supporterRank: '', opponentRank: '', gap: '', selfReportedPct: '', confidence: '', source: '' })
    return p
  }

  it('evidence on the belief as a whole, a blank tier, an interest with a side, a full-sentence reason', () => {
    const p = page()
    expect(checkBeliefPage(p)).toEqual([])
    expect(parseBeliefPageXml(serializeBeliefPage(p))).toEqual(p)
    expect(beliefPageToHtmlInput(p).evidence?.[0].bearsOn).toBe('')
  })

  it.runIf(hasXmllint)('and the XSD accepts all four', () => {
    expect(xsdValid(serializeBeliefPage(page()))).toBe(true)
  })
})

describe('what each side would do if nothing is agreed', () => {
  const page = () => {
    const p = emptyBeliefPage('bel-arena', 'The city should pay for a new arena.', 'City budgets')
    p.resolution.alternatives.push(
      { id: 'res-arena-b01', label: 'Without a deal, the team can stay in the arena it has.', side: 'supporters' },
      { id: 'res-arena-b02', label: "Without a deal, opponents can put the subsidy to the city's voters.", side: 'opponents' },
    )
    return p
  }

  it('is kept with its side, and reaches the generated page under its own heading', () => {
    const p = page()
    expect(checkBeliefPage(p)).toEqual([])
    expect(parseBeliefPageXml(serializeBeliefPage(p))).toEqual(p)
    const { resolution } = beliefPageToHtmlInput(p)
    expect(resolution?.supporterAlternatives).toEqual(['Without a deal, the team can stay in the arena it has.'])
    expect(resolution?.opponentAlternatives).toEqual(["Without a deal, opponents can put the subsidy to the city's voters."])
  })

  it('is left out of a file that has none, and refused without a side', () => {
    expect(serializeBeliefPage(emptyBeliefPage('bel-a', 'A.'))).not.toContain('best-alternatives')
    expect(() => parseBeliefPageXml(serializeBeliefPage(page()).replace(' side="supporters"', ''))).toThrow(/side/)
  })

  it.runIf(hasXmllint)('and the XSD accepts it with a side and refuses it without one', () => {
    expect(xsdValid(serializeBeliefPage(page()))).toBe(true)
    expect(xsdValid(serializeBeliefPage(page()).replace(' side="supporters"', ''))).toBe(false)
  })
})

describe('parseBeliefPageXml rejects what the schema forbids', () => {
  const bad = (from: string, to: string) => () => parseBeliefPageXml(EXAMPLE.replace(from, to))

  it('a different root, malformed XML, a bad enum, a missing attribute, text in a reason', () => {
    expect(() => parseBeliefPageXml('<beliefs/>')).toThrow(/root element must be <belief>/)
    expect(() => parseBeliefPageXml('<belief id="bel-x"')).toThrow(BeliefPageXmlError)
    expect(bad('tier="T2"', 'tier="T9"')).toThrow(/tier/)
    expect(bad('stance="more-extreme"', 'stance="sideways"')).toThrow(/stance/)
    expect(bad('topic-category="Policy"', '')).toThrow(/topic-category/)
    expect(bad('<!-- Sub-arguments would live', 'Because studies show <!-- Sub-arguments would live')).toThrow(
      /its own page/,
    )
  })
})

describe('checkBeliefPage', () => {
  const broken = () => {
    const p = parseBeliefPageXml(EXAMPLE)
    p.evidence[0].bearsOn = 'rta-gun-control-099'
    p.reasonsToDisagree[0].id = 'rta-gun-control-001'
    p.values.shared[0].ref = 'val-gun-control-404'
    p.values.rankings[0].gap = '1'
    p.interests.linkages[0].valueDeprioritized = p.interests.linkages[0].valueElevated
    p.reasonsToAgree[2].linkage = 'strong'
    p.costBenefit.costs[0].id = 'cba-c-knife-control-001'
    p.mapping.upstream[0].ref = 'bel-gun-control'
    return checkBeliefPage(p).map((x) => `${x.at}: ${x.message}`)
  }

  it('reports each broken reference, misnamed id and inconsistent number', () => {
    const found = broken()
    const expectations = [
      /^ev-gun-control-001: bears-on "rta-gun-control-099" is neither/,
      /^rta-gun-control-001: duplicate id/,
      /^rta-gun-control-001: a reason to disagree on bel-gun-control should be named rtd-gun-control-<n>/,
      /^val-gun-control-404: shared-value ref/,
      /^val-gun-control-001: gap 1 does not match ranks 1 and 3/,
      /elevates and deprioritizes the same value/,
      /^rta-gun-control-003: linkage "strong"/,
      /^cba-c-knife-control-001: a cost on bel-gun-control should be named cba-c-gun-control-<n>/,
      /^bel-gun-control: related-belief ref points at this page itself/,
    ]
    for (const re of expectations) expect(found.some((f) => re.test(f)), String(re)).toBe(true)
  })
})

describe('beliefPageToHtmlInput', () => {
  const page = parseBeliefPageXml(EXAMPLE)

  it('shows the label, unlinked, when the reason page is not in the set', () => {
    const input = beliefPageToHtmlInput(page)
    const first = input.args[0]
    expect(first).toMatchObject({ label: 'mass shooting frequency', side: 'agree', childSlug: null, score: null })
    expect(input.slug).toBe('gun-control')
    expect(input.netScore).toBeNull()
    expect(input.evidence?.[2]).toMatchObject({ stance: 'Weakens', bearsOn: 'mass shooting frequency' })
    expect(input.values?.motivation?.opponentsAdvertised).toEqual([
      'constitutional rights',
      'self-reliance',
      'government overreach prevention',
    ])
    expect(input.values?.crossContext?.[0]).toMatchObject({ deprioritizedBy: 'Opponents' })
    expect(input.interests?.sharedVsConflicting).toHaveLength(3)
    expect(input.mapping).toMatchObject({ moreExtreme: ['bel-knife-control'], upstreamOppose: ['bel-individual-vs-collective-rights'] })
  })

  it("shows and links the reason page's own statement when it is in the set", () => {
    const statements = new Map([['bel-mass-shooting-frequency', 'Mass shootings in the US have become more frequent since 2000']])
    const input = beliefPageToHtmlInput(page, { statements })
    expect(input.args[0]).toMatchObject({ label: statements.get('bel-mass-shooting-frequency'), childSlug: 'mass-shooting-frequency' })
    expect(input.evidence?.[0].bearsOn).toBe(statements.get('bel-mass-shooting-frequency'))

    const html = renderBeliefHtml(input)
    expect(html).toContain('belief_mass-shooting-frequency.html')
    expect(html).toContain('The United States should enact stricter federal gun control legislation')
    expect(html).toContain('universal background checks')
    expect(html.indexOf('identity-protective cognition')).toBeLessThan(html.indexOf('cross-context consistency'))
  })
})
