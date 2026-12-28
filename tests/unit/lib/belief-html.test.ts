/**
 * Tests for the canonical belief HTML generator.
 *
 * These lock in the non-negotiable rules from docs/BELIEF_PAGE_RULES.md:
 * definitions last, Truth/Importance/Linkage score cells as links to their
 * source pages, plain text (never a broken link) when a page is absent,
 * [pending] for unpopulated scores, no href="#", no em dashes.
 */

import { describe, it, expect } from 'vitest'
import {
  renderBeliefHtml,
  renderLinkageHtml,
  esc,
  type BeliefHtmlInput,
} from '../../../src/lib/html-generator/belief-html'

const base: BeliefHtmlInput = {
  slug: 'ranked-choice-voting',
  statement: 'Adopt ranked-choice voting',
  category: 'Politics',
  subcategory: 'Electoral Reform',
  netScore: 41,
  args: [
    {
      label: 'RCV eliminates the spoiler effect',
      side: 'agree',
      childSlug: 'rcv-eliminates-spoiler-effect',
      score: 72,
      confidenceScore: 0.8,
      linkageScore: 0.9,
      importanceScore: 0.75,
      importanceSlug: 'spoiler-effect-major-problem',
      uniquenessScore: 1,
      argumentId: 1,
      impactScore: 38.9,
    },
    {
      label: 'Ranking confuses a meaningful share of voters',
      side: 'disagree',
      childSlug: null,
      score: 20,
      confidenceScore: 0.5,
      linkageScore: 0.45,
      importanceScore: 0.4,
      uniquenessScore: 1,
      argumentId: null,
      impactScore: 1.8,
    },
    { label: 'Ranked ballots reduce negative campaigning', side: 'agree' },
  ],
  definitions: [{ term: 'Spoiler effect', definition: 'a minor candidate flips the outcome.' }],
}

describe('renderBeliefHtml', () => {
  const html = renderBeliefHtml(base)

  it('renders the belief statement as the H1', () => {
    expect(html).toContain('<h1>Adopt ranked-choice voting</h1>')
  })

  it('places Definitions LAST, after Argument Trees (Rule 1)', () => {
    const argIdx = html.indexOf('Argument Trees')
    const defIdx = html.indexOf('Definitions and Scoring Concepts')
    expect(argIdx).toBeGreaterThan(-1)
    expect(defIdx).toBeGreaterThan(argIdx)
  })

  it('has no summary/background before the argument trees (Rule 2)', () => {
    const head = html.slice(0, html.indexOf('Argument Trees'))
    expect(head).not.toMatch(/background|summary|overview/i)
  })

  it('links the Score cell to the argument page that produced it', () => {
    expect(html).toMatch(/<a\b[^>]*href="belief_rcv-eliminates-spoiler-effect\.html"[^>]*>\+72<\/a>/)
  })

  it('links the Importance cell to the importance sub-belief page', () => {
    expect(html).toMatch(/<a\b[^>]*href="belief_spoiler-effect-major-problem\.html"[^>]*>0\.8<\/a>/)
  })

  it('links the Linkage cell to the argument linkage page', () => {
    expect(html).toMatch(/<a\b[^>]*href="linkage_1\.html"[^>]*>90%<\/a>/)
  })

  it('shows Confidence and Uniqueness as plain ratios', () => {
    expect(html).toMatch(/<td\b[^>]*>0\.80<\/td>/)
    expect(html).toMatch(/<td\b[^>]*>1\.00<\/td>/)
  })

  it('renders plain text (not a link) when a score page is absent (Rule 5)', () => {
    // The confusion row has no importance page and no argument id.
    expect(html).toMatch(/<td\b[^>]*>0\.4<\/td>/)
    expect(html).toMatch(/<td\b[^>]*>45%<\/td>/)
  })

  it('keeps the Impact plain text on disk, where no score-provenance page exists (Rule 5)', () => {
    expect(html).toMatch(/<td\b[^>]*>\+38\.9<\/td>/)
    expect(html).not.toContain('/score')
  })

  it('leaves every score cell of an unargued row blank, never +0 (Rule 6)', () => {
    const row = html.slice(html.indexOf('Ranked ballots reduce negative campaigning'))
    const cells = row.slice(0, row.indexOf('</tr>')).match(/<td\b[^>]*>([^<]*)<\/td>/g) ?? []
    expect(cells.length).toBeGreaterThanOrEqual(6)
    for (const c of cells.slice(0, 6)) expect(c).toMatch(/>(&nbsp;)?<\/td>$/)
    expect(html).not.toContain('>+0<')
  })

  it('never emits href="#" or internal anchors (Rule 5)', () => {
    expect(html).not.toContain('href="#"')
    expect(html).not.toMatch(/href="#[^"]*"/)
  })

  it('contains no em dashes', () => {
    expect(html).not.toContain('—')
  })

  it('renders the live page column set on both sides, side by side', () => {
    const header = html.slice(html.indexOf('Reasons to Agree'), html.indexOf('</thead>'))
    expect(header.indexOf('Reasons to Agree')).toBeLessThan(header.indexOf('Reasons to Disagree'))
    for (const col of ['Argument', 'Score', 'Confidence', 'Linkage', 'Importance', 'Uniqueness', 'Impact']) {
      expect(header.match(new RegExp(`<th\\b[^>]*>${col}</th>`, 'g'))?.length).toBe(2)
    }
    expect(html).not.toMatch(/Argument Score|Evidence Score/)
  })

  it('shows the top five rows per side and folds the rest (Rule 8)', () => {
    const many = renderBeliefHtml({
      ...base,
      args: Array.from({ length: 7 }, (_, i) => ({
        label: `Reason number ${i + 1} holds`,
        side: 'agree' as const,
        impactScore: 70 - i,
      })),
    })
    const fold = many.indexOf('<details')
    expect(many).toContain('Show 2 more (already counted in the totals)')
    expect(many.indexOf('Reason number 5 holds')).toBeLessThan(fold)
    expect(many.indexOf('Reason number 6 holds')).toBeGreaterThan(fold)
  })

  it('totals each side and reports the net, share and margin', () => {
    expect(html).toContain('+38.9')
    expect(html).toContain('-1.8')
    expect(html).toContain('Net Belief Score: +37.1.')
    expect(html).toContain('<strong>96%</strong>')
  })

  it('renders a Supports backlink when provided', () => {
    const child = renderBeliefHtml({
      ...base,
      slug: 'rcv-eliminates-spoiler-effect',
      statement: 'RCV eliminates the spoiler effect',
      supports: [
        { parentStatement: 'Adopt ranked-choice voting', parentSlug: 'ranked-choice-voting', argumentLabel: 'RCV eliminates the spoiler effect' },
      ],
    })
    expect(child).toContain('Supports:')
    expect(child).toContain('href="belief_ranked-choice-voting.html"')
  })

  it('supports route link mode for the live app', () => {
    const routed = renderBeliefHtml({ ...base, linkMode: 'route' })
    expect(routed).toContain('href="/beliefs/rcv-eliminates-spoiler-effect"')
    expect(routed).toContain('href="/arguments/1/linkage"')
    expect(routed).toContain('href="/arguments/1/score"')
    expect(routed).toContain('href="/algorithms/unique-scores"')
  })

  it('links the algorithm explainers only where they exist (Rule 5)', () => {
    expect(html).not.toContain('/algorithms/')
  })

  it('ranks argument rows by impact, strongest first, unscored last (Rule 8)', () => {
    const ranked = renderBeliefHtml({
      ...base,
      args: [
        { label: 'Unscored claim', side: 'agree', impactScore: null },
        { label: 'Weak claim', side: 'agree', impactScore: 10 },
        { label: 'Strong claim', side: 'agree', impactScore: 80 },
      ],
    })
    const strong = ranked.indexOf('Strong claim')
    const weak = ranked.indexOf('Weak claim')
    const unscored = ranked.indexOf('Unscored claim')
    expect(strong).toBeGreaterThan(-1)
    expect(strong).toBeLessThan(weak)
    expect(weak).toBeLessThan(unscored)
  })

  it('renders the full canonical section set in order, definitions last', () => {
    const full = renderBeliefHtml({
      ...base,
      evidence: [{ tier: 'T1', source: 'Maine 2018 results', stance: 'Supports', bearsOn: 'RCV eliminates the spoiler effect' }],
      objectiveCriteria: [{ criterion: 'majority winner rate', currentStatus: 'plurality common', threshold: '95%+' }],
      values: {
        priorityRankings: [{ value: 'Fairness', supportersRank: '#1', opponentsRank: '#3', gap: '2' }],
        motivation: { supportersAdvertised: ['fairer outcomes'], opponentsAdvertised: ['simplicity'] },
      },
      interests: { sharedVsConflicting: [{ shared: 'trust', conflicting: 'who benefits', why: 'marginal seats' }] },
      assumptions: { accept: ['voters can rank'], reject: ['plurality is fine'] },
      costBenefit: { benefits: ['fewer spoilers'], costs: ['new equipment'], shortTerm: ['rollout cost'], longTerm: ['competitive races'] },
      resolution: { compromises: ['pilot locally'], obstacles: ['incumbents'], supporterBiases: ['optimism'], opponentBiases: ['status quo'] },
      mapping: { upstreamSupport: ['systems matter'], downstreamSupport: ['RCV for primaries'], moreExtreme: ['abolish plurality'] },
      legal: { supporting: ['Maine 2016'], contradicting: ['state bans'] },
    })

    const order = [
      'Argument Trees',
      'Evidence Ledger',
      'Values Conflict Analysis',
      'Interests and Motivations',
      'Foundational Assumptions',
      'Objective Criteria',
      'Cost-Benefit Analysis',
      'Resolution',
      'Belief Mapping',
      'Legal Framework',
      'Definitions and Scoring Concepts',
    ]
    const positions = order.map((s) => full.indexOf(s))
    positions.forEach((p) => expect(p).toBeGreaterThan(-1))
    const sorted = [...positions].sort((a, b) => a - b)
    expect(positions).toEqual(sorted)
  })

  it('shows what each side would do if nothing is agreed once one side has something listed', () => {
    const resolution = { compromises: ['pilot locally'], obstacles: ['incumbents'] }
    const heading = 'Best Alternative to a Negotiated Agreement'
    expect(renderBeliefHtml({ ...base, resolution })).not.toContain(heading)
    const full = renderBeliefHtml({ ...base, resolution: { ...resolution, opponentAlternatives: ['put it to the voters'] } })
    expect(full).toContain(heading)
    expect(full).toContain('put it to the voters')
  })

  it('mirrors Supporters and Opponents structure in symmetric sections (Rule 7)', () => {
    const full = renderBeliefHtml({
      ...base,
      assumptions: { accept: ['a1', 'a2'], reject: ['r1', 'r2'] },
      legal: { supporting: ['s1'], contradicting: ['c1'] },
    })
    expect(full).toContain('Required to Accept This Belief')
    expect(full).toContain('Required to Reject This Belief')
    expect(full).toContain('Supporting Laws')
    expect(full).toContain('Contradicting Laws')
  })
})

describe('renderLinkageHtml', () => {
  const html = renderLinkageHtml({
    argumentId: 1,
    argumentLabel: 'RCV eliminates the spoiler effect',
    parentStatement: 'Adopt ranked-choice voting',
    parentSlug: 'ranked-choice-voting',
    childStatement: 'RCV eliminates the spoiler effect',
    childSlug: 'rcv-eliminates-spoiler-effect',
    linkageScore: 0.9,
    subArguments: [
      { side: 'agree', statement: 'Direct mechanism', strength: 1.0 },
      { side: 'disagree', statement: 'Only when a spoiler exists', strength: 0.2 },
    ],
  })

  it('shows the linkage score and both sub-debate sides', () => {
    expect(html).toContain('Linkage Score Analysis')
    expect(html).toContain('90%')
    expect(html).toContain('Direct mechanism')
    expect(html).toContain('Only when a spoiler exists')
  })

  it('backlinks to the parent and child belief pages', () => {
    expect(html).toContain('href="belief_ranked-choice-voting.html"')
    expect(html).toContain('href="belief_rcv-eliminates-spoiler-effect.html"')
  })
})

describe('esc', () => {
  it('escapes HTML and normalizes dashes', () => {
    expect(esc('a & b <c> "d"')).toBe('a &amp; b &lt;c&gt; &quot;d&quot;')
    const dashed = esc('one — two')
    expect(dashed).not.toContain('—')
    expect(dashed).toContain(' - ')
  })
})
