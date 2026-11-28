/**
 * Generates a self-navigable worked example of the canonical belief template
 * so the layout can be reviewed straight from disk (no server needed).
 *
 *   npx tsx scripts/generate-sample-belief-pages.ts
 *
 * Output: generated/belief-pages/*.html (belief_<slug>.html + linkage_<id>.html
 * + index.html). All internal links are sibling files, so opening index.html
 * lets you click through the parent belief, its Truth and Importance children,
 * and the Linkage Score Analysis page.
 *
 * Numbers follow the live page's row rule:
 *   Impact = sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness
 * where the Score column is (2 x Truth - 1) x 100. A row nobody has argued has
 * no Score and stays blank, so it contributes nothing.
 */

import fs from 'fs'
import path from 'path'
import {
  renderBeliefHtml,
  renderLinkageHtml,
  type ArgRow,
  type BeliefHtmlInput,
} from '../src/lib/html-generator/belief-html'

const OUT_DIR = path.resolve(process.cwd(), 'generated/belief-pages')

/** Importance sourced from a sub-belief: its net score mapped onto 0..1, as the engine does. */
const importanceFrom = (net: number) => Math.max(0, Math.min(1, (net + 100) / 200))

type Factors = { score: number; confidence: number; linkage: number; importance: number; uniqueness: number }

/** An argued row: Impact is computed from its five factors by the live rule. */
function argued(label: string, side: ArgRow['side'], f: Factors, extra: Partial<ArgRow> = {}): ArgRow {
  const raw = (f.score / 100) * f.confidence * f.linkage * f.importance * f.uniqueness * 100
  return {
    label,
    side,
    score: f.score,
    confidenceScore: f.confidence,
    linkageScore: f.linkage,
    importanceScore: f.importance,
    uniquenessScore: f.uniqueness,
    impactScore: Math.round(Math.abs(raw) * 10) / 10,
    ...extra,
  }
}

/** A row somebody listed but nobody has argued yet: every score cell stays blank (Rule 6). */
const unargued = (label: string, side: ArgRow['side']): ArgRow => ({ label, side, linkageScore: null })

// ── Child belief net scores (would come from the DB in production) ──
const TRUTH_NET = 72 // "RCV eliminates the spoiler effect"
const IMPORTANCE_NET = 50 // "The spoiler effect is a major, solvable problem"
const LINKAGE = 0.9

// ── Parent belief: Adopt ranked-choice voting ──
const parent: BeliefHtmlInput = {
  slug: 'ranked-choice-voting',
  statement: 'Adopt ranked-choice voting',
  category: 'Politics',
  subcategory: 'Electoral Reform',
  netScore: 41,
  args: [
    argued(
      'RCV eliminates the spoiler effect',
      'agree',
      { score: TRUTH_NET, confidence: 0.8, linkage: LINKAGE, importance: importanceFrom(IMPORTANCE_NET), uniqueness: 1 },
      { childSlug: 'rcv-eliminates-spoiler-effect', importanceSlug: 'spoiler-effect-major-problem', argumentId: 1 },
    ),
    argued('RCV winners reflect majority support', 'agree', { score: 40, confidence: 0.6, linkage: 0.7, importance: 0.6, uniqueness: 0.9 }),
    argued('Candidates must court rivals for second choices', 'agree', { score: 35, confidence: 0.5, linkage: 0.6, importance: 0.5, uniqueness: 1 }),
    argued('Ranking lets voters express a fuller preference', 'agree', { score: 50, confidence: 0.4, linkage: 0.5, importance: 0.4, uniqueness: 0.8 }),
    argued('RCV replaces costly separate runoff elections', 'agree', { score: 30, confidence: 0.5, linkage: 0.5, importance: 0.3, uniqueness: 1 }),
    unargued('Ranked ballots reduce negative campaigning', 'agree'),
    argued('Exhausted ballots stop counting before the final round', 'disagree', { score: 45, confidence: 0.7, linkage: 0.55, importance: 0.5, uniqueness: 1 }),
    argued('Ranking confuses a meaningful share of voters', 'disagree', { score: 20, confidence: 0.5, linkage: 0.45, importance: 0.4, uniqueness: 1 }),
    argued('Tabulation is slower and harder to audit', 'disagree', { score: 30, confidence: 0.4, linkage: 0.4, importance: 0.3, uniqueness: 0.9 }),
    unargued('Non-monotonic outcomes can punish extra support', 'disagree'),
  ],
  evidence: [
    { tier: 'T1', source: 'Maine 2018 federal election results', stance: 'Supports', bearsOn: 'RCV eliminates the spoiler effect', linkage: 'strong' },
    { tier: 'T3', source: 'FairVote turnout analysis', stance: 'Supports', bearsOn: 'RCV winners reflect majority support', linkage: 'medium' },
    { tier: 'T3', source: 'San Francisco exit survey on ranking', stance: 'Weakens', bearsOn: 'Ranking confuses a meaningful share of voters', linkage: 'low confidence' },
  ],
  objectiveCriteria: [
    {
      criterion: 'Share of races won without majority',
      currentStatus: 'plurality winners common under FPTP',
      threshold: 'majority winner in 95%+ of RCV races',
    },
  ],
  values: {
    priorityRankings: [
      { value: 'Fair representation', supportersRank: '#1', opponentsRank: '#3', gap: '2' },
      { value: 'Simplicity', supportersRank: '#3', opponentsRank: '#1', gap: '2' },
      { value: 'Stability', supportersRank: '#2', opponentsRank: '#2', gap: '0' },
    ],
    sharedValues: [
      { value: 'Legitimacy', supportersContext: 'majority winners feel more legitimate', opponentsContext: 'familiar plurality rules feel more legitimate' },
    ],
    crossContext: [
      { value: 'Simplicity', deprioritizedBy: 'Supporters', otherTopic: 'tax-code reform', whatThisSuggests: 'context-driven, not a fixed principle' },
    ],
    motivation: {
      supportersAdvertised: ['fairer outcomes', 'less negative campaigning'],
      supportersActual: ['help third parties they favor'],
      opponentsAdvertised: ['protect simplicity', 'avoid voter confusion'],
      opponentsActual: ['protect two-party advantage'],
    },
  },
  interests: {
    priorityRankings: [
      { interest: 'Electoral influence', supportersRank: '#1', opponentsRank: '#1', gap: '0' },
      { interest: 'Low admin cost', supportersRank: '#3', opponentsRank: '#2', gap: '1' },
    ],
    sharedVsConflicting: [
      { shared: 'trust in election results', conflicting: 'which party benefits', why: 'RCV shifts marginal seats between coalitions' },
    ],
  },
  assumptions: {
    accept: ['voters can rank candidates', 'majority support is the goal'],
    reject: ['plurality winners are legitimate', 'ranking is too complex'],
  },
  costBenefit: {
    benefits: ['fewer spoiled outcomes', 'broader-consensus winners'],
    costs: ['new tabulation equipment', 'voter education spending'],
    shortTerm: ['upfront rollout cost', 'some ballot errors'],
    longTerm: ['more competitive races', 'reduced negative campaigning'],
  },
  resolution: {
    compromises: ['pilot in local races first', 'pair with voter-education funding'],
    obstacles: ['incumbent resistance', 'vendor certification timelines'],
    supporterBiases: ['optimism about turnout effects'],
    opponentBiases: ['status-quo bias'],
  },
  mapping: {
    upstreamSupport: ['Electoral systems shape outcomes'],
    downstreamSupport: ['Adopt RCV for primaries'],
    downstreamOppose: ['Adopt RCV for judicial elections'],
    moreExtreme: ['Abolish plurality voting nationwide'],
    moreModerate: ['Allow RCV as a local option'],
  },
  legal: {
    supporting: ['Maine RCV statute (2016)', 'Alaska Measure 2 (2020)'],
    contradicting: ['states banning RCV by statute'],
  },
  definitions: [
    { term: 'Spoiler effect', definition: 'when a minor candidate draws votes from a similar major candidate, flipping the outcome.' },
    { term: 'Ballot exhaustion', definition: 'a ballot stops counting once all its ranked candidates are eliminated.' },
  ],
}

// ── Truth child: RCV eliminates the spoiler effect ──
const truthChild: BeliefHtmlInput = {
  slug: 'rcv-eliminates-spoiler-effect',
  statement: 'RCV eliminates the spoiler effect',
  category: 'Politics',
  subcategory: 'Electoral Reform',
  netScore: TRUTH_NET,
  supports: [
    { parentStatement: 'Adopt ranked-choice voting', parentSlug: 'ranked-choice-voting', argumentLabel: 'RCV eliminates the spoiler effect' },
  ],
  args: [
    argued('A later choice still counts once a first choice is eliminated', 'agree', { score: 85, confidence: 0.8, linkage: 0.95, importance: 0.9, uniqueness: 1 }),
    argued('Voters have no incentive to abandon a sincere first choice', 'agree', { score: 70, confidence: 0.7, linkage: 0.85, importance: 0.8, uniqueness: 0.8 }),
    argued('A broadly preferred centrist can still be eliminated early', 'disagree', { score: 40, confidence: 0.6, linkage: 0.6, importance: 0.5, uniqueness: 1 }),
  ],
  definitions: [
    { term: 'Center squeeze', definition: 'a centrist preferred by most voters can be eliminated early for lacking first-choice votes.' },
  ],
}

// ── Importance child: The spoiler effect is a major, solvable problem ──
const importanceChild: BeliefHtmlInput = {
  slug: 'spoiler-effect-major-problem',
  statement: 'The spoiler effect is a major, solvable problem',
  category: 'Politics',
  subcategory: 'Electoral Reform',
  netScore: IMPORTANCE_NET,
  supports: [
    { parentStatement: 'Adopt ranked-choice voting', parentSlug: 'ranked-choice-voting', argumentLabel: 'importance of "RCV eliminates the spoiler effect"' },
  ],
  args: [
    argued('Spoilers have changed presidential outcomes', 'agree', { score: 60, confidence: 0.7, linkage: 0.8, importance: 0.9, uniqueness: 1 }),
    argued('The spoiler threat suppresses third-party support', 'agree', { score: 55, confidence: 0.6, linkage: 0.75, importance: 0.7, uniqueness: 0.9 }),
    argued('Decisive spoilers are rare in practice', 'disagree', { score: 35, confidence: 0.6, linkage: 0.5, importance: 0.5, uniqueness: 1 }),
  ],
}

const linkagePage = renderLinkageHtml({
  argumentId: 1,
  argumentLabel: 'RCV eliminates the spoiler effect',
  parentStatement: 'Adopt ranked-choice voting',
  parentSlug: 'ranked-choice-voting',
  childStatement: 'RCV eliminates the spoiler effect',
  childSlug: 'rcv-eliminates-spoiler-effect',
  linkageScore: LINKAGE,
  subArguments: [
    { side: 'agree', statement: 'Eliminating spoilers is the direct mechanism RCV provides', strength: 1.0 },
    { side: 'agree', statement: 'Corroborated by Maine and Alaska results', strength: 0.8 },
    { side: 'disagree', statement: 'Only matters when a spoiler is actually present', strength: 0.2 },
  ],
})

/** The headline score is the table's own net, so the two numbers on the page agree. */
function netOf(b: BeliefHtmlInput): number {
  const total = (side: ArgRow['side']) =>
    b.args.filter((a) => a.side === side).reduce((s, a) => s + Math.abs(a.impactScore ?? 0), 0)
  return Math.round((total('agree') - total('disagree')) * 10) / 10
}
for (const b of [parent, truthChild, importanceChild]) b.netScore = netOf(b)

function indexPage(slugs: { href: string; label: string }[]): string {
  const items = slugs.map((s) => `  <li><a href="${s.href}">${s.label}</a></li>`).join('\n')
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><title>ISE sample belief pages</title></head>
<body style="font-family:'Segoe UI', Arial, sans-serif; max-width:760px; margin:24px auto;">
<h1>ISE sample belief pages</h1>
<p>Generated from the canonical belief template. Every score cell is a link to the page that produced it: click a Score to enter that argument's own page, a Linkage to its linkage debate, an Importance to the belief that sources it.</p>
<ul>
${items}
</ul>
</body></html>`
}

function main() {
  fs.mkdirSync(OUT_DIR, { recursive: true })

  const files: { name: string; html: string }[] = [
    { name: 'belief_ranked-choice-voting.html', html: renderBeliefHtml(parent) },
    { name: 'belief_rcv-eliminates-spoiler-effect.html', html: renderBeliefHtml(truthChild) },
    { name: 'belief_spoiler-effect-major-problem.html', html: renderBeliefHtml(importanceChild) },
    { name: 'linkage_1.html', html: linkagePage },
  ]

  for (const f of files) {
    fs.writeFileSync(path.join(OUT_DIR, f.name), f.html, 'utf8')
  }

  fs.writeFileSync(
    path.join(OUT_DIR, 'index.html'),
    indexPage([
      { href: 'belief_ranked-choice-voting.html', label: 'Adopt ranked-choice voting (parent)' },
      { href: 'belief_rcv-eliminates-spoiler-effect.html', label: 'RCV eliminates the spoiler effect (Truth child)' },
      { href: 'belief_spoiler-effect-major-problem.html', label: 'The spoiler effect is a major, solvable problem (Importance child)' },
      { href: 'linkage_1.html', label: 'Linkage Score Analysis: RCV eliminates the spoiler effect' },
    ]),
    'utf8',
  )

  console.log(`Wrote ${files.length + 1} files to ${OUT_DIR}`)
}

main()
