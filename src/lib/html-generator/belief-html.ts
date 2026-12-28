/**
 * Belief -> canonical HTML generator.
 *
 * The public ISE wiki pages are static HTML. The DB is the source of truth;
 * this module renders a Belief (and an argument's linkage sub-debate) into the
 * canonical belief template defined by:
 *   - templates/belief-analysis-template.html  (section order + table shapes)
 *   - docs/BELIEF_PAGE_RULES.md                 (the seven hard rules)
 *
 * Output constraints (PBworks strips CSS classes and custom ids, so):
 *   - inline styles only, no class=, no id=, no href="#" or internal anchors
 *   - no em dashes (use " - " or " to ")
 *   - definitions render LAST, never first (Rule 1)
 *   - argument cells are complete atomic propositions, never topic fragments;
 *     data lives in the Evidence Ledger (Rules 3, 4)
 *   - argument rows are score-ranked, strongest impact first, unscored last (Rule 8)
 *   - every score cell is a LINK to the page that produced it
 *     when those pages exist, plain text otherwise (Rules 5, 6)
 *
 * The renderer is pure (input -> string) so it is unit-testable and can render
 * either live DB rows (via the adapter in belief-html-db.ts) or worked-example
 * fixtures. Internal links default to sibling files (belief_<slug>.html) so a
 * generated set is self-navigable when opened straight from disk.
 */

export type Side = 'agree' | 'disagree'

export interface ArgRow {
  /**
   * A complete, atomic proposition whose pro/con direction is evident on its
   * own (Rule 3). Every argument is a belief with its own page, so this must be
   * able to headline that page as a claim ("RCV eliminates the spoiler effect"),
   * not a topic fragment ("spoiler effect").
   */
  label: string
  side: Side
  /** The argument's own belief page. The claim and its Score link here when set. */
  childSlug?: string | null
  /** The argument page's truth score, signed on -100..+100, i.e. (2 x Truth - 1) x 100. */
  score?: number | null
  /** How much of the work behind the argument's page has been done (0..1). */
  confidenceScore?: number | null
  linkageScore?: number | null
  importanceScore?: number | null
  /** The sub-belief that sources this argument's importance, if any. */
  importanceSlug?: string | null
  /** Whether this row makes a point no other row has made (0..1). */
  uniquenessScore?: number | null
  /** Builds the linkage and score-provenance links in route mode. */
  argumentId?: number | null
  /** sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness, scaled to the page's totals. */
  impactScore?: number | null
}

export interface EvidenceRow {
  tier: string // T1..T4
  source: string
  stance: string // Supports | Weakens
  bearsOn: string // argument label
  linkage?: string | null
}

export interface CriterionRow {
  criterion: string
  currentStatus?: string | null
  threshold?: string | null
}

export interface SupportsBacklink {
  /** Parent belief this page is a reason for. */
  parentStatement: string
  parentSlug?: string | null
  /** The atomic proposition this belief carries inside the parent's argument tree. */
  argumentLabel?: string | null
}

export interface DefinitionRow {
  term: string
  definition: string
}

// ── Values Conflict Analysis ──
export interface ValuePriorityRow {
  value: string
  supportersRank?: string | null // e.g. "#1"
  opponentsRank?: string | null
  gap?: string | null
}
export interface SharedValueRow {
  value: string
  supportersContext?: string | null
  opponentsContext?: string | null
}
export interface CrossContextRow {
  value: string
  deprioritizedBy: string // "Supporters" | "Opponents"
  otherTopic?: string | null
  whatThisSuggests?: string | null
}
export interface AdvertisedActual {
  supportersAdvertised?: string[]
  supportersActual?: string[]
  opponentsAdvertised?: string[]
  opponentsActual?: string[]
}
export interface ValuesSection {
  priorityRankings?: ValuePriorityRow[]
  sharedValues?: SharedValueRow[]
  crossContext?: CrossContextRow[]
  motivation?: AdvertisedActual
}

// ── Interests and Motivations ──
export interface InterestPriorityRow {
  interest: string
  supportersRank?: string | null
  opponentsRank?: string | null
  gap?: string | null
}
export interface SharedConflictingRow {
  shared?: string | null
  conflicting?: string | null
  why?: string | null
}
export interface InterestsSection {
  priorityRankings?: InterestPriorityRow[]
  sharedVsConflicting?: SharedConflictingRow[]
}

export interface AssumptionsSection {
  accept: string[]
  reject: string[]
}
export interface CBASection {
  benefits: string[]
  costs: string[]
  shortTerm?: string[]
  longTerm?: string[]
}
export interface ResolutionSection {
  compromises: string[]
  obstacles: string[]
  /** What each side would do if nothing is agreed. */
  supporterAlternatives?: string[]
  opponentAlternatives?: string[]
  supporterBiases?: string[]
  opponentBiases?: string[]
}
export interface MappingSection {
  upstreamSupport?: string[]
  upstreamOppose?: string[]
  downstreamSupport?: string[]
  downstreamOppose?: string[]
  moreExtreme?: string[]
  moreModerate?: string[]
}
export interface LegalSection {
  supporting: string[]
  contradicting: string[]
}

export interface BeliefHtmlInput {
  slug: string
  statement: string
  category?: string | null
  subcategory?: string | null
  /** Net score (-100..+100). Rendered blank when null (Rule 6). */
  netScore?: number | null
  args: ArgRow[]
  evidence?: EvidenceRow[]
  objectiveCriteria?: CriterionRow[]
  values?: ValuesSection
  interests?: InterestsSection
  assumptions?: AssumptionsSection
  costBenefit?: CBASection
  resolution?: ResolutionSection
  mapping?: MappingSection
  legal?: LegalSection
  definitions?: DefinitionRow[]
  /** "Supports:" backlinks to the parent argument/belief this page feeds. */
  supports?: SupportsBacklink[]
  /**
   * How to build internal hrefs.
   *   'file' (default) -> belief_<slug>.html siblings (self-navigable on disk)
   *   'route'          -> /beliefs/<slug> (the live Next.js app)
   */
  linkMode?: 'file' | 'route'
}

// ─── Link helpers ─────────────────────────────────────────────────

function beliefHref(slug: string, mode: 'file' | 'route'): string {
  return mode === 'route' ? `/beliefs/${slug}` : `belief_${slug}.html`
}

function linkageHref(argumentId: number, mode: 'file' | 'route'): string {
  return mode === 'route' ? `/arguments/${argumentId}/linkage` : `linkage_${argumentId}.html`
}

/** Score provenance has no static twin, so on disk the Impact stays plain text (Rule 5). */
function scoreProvenanceHref(argumentId: number, mode: 'file' | 'route'): string | null {
  return mode === 'route' ? `/arguments/${argumentId}/score` : null
}

/** The /algorithms explainers exist only in the live app. */
function algorithmLink(slug: string, text: string, mode: 'file' | 'route'): string {
  return mode === 'route' ? link(`/algorithms/${slug}`, text) : text
}

const LINK_STYLE = 'color:#1a5fb4; text-decoration:none;'

function link(href: string, text: string): string {
  return `<a href="${href}" style="${LINK_STYLE}">${text}</a>`
}

function linkIf(text: string, href: string | null | undefined): string {
  return text && href ? link(href, text) : text
}

// ─── Text helpers ─────────────────────────────────────────────────

/** Escape HTML special chars. Also strips em/en dashes per the no-em-dash rule. */
export function esc(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/—/g, ' - ') // em dash
    .replace(/–/g, '-') // en dash
}

function fmtNet(score: number | null | undefined): string {
  if (score === null || score === undefined) return ''
  const rounded = Math.round(score * 10) / 10
  return `${rounded >= 0 ? '+' : ''}${rounded}`
}

function fmtPct(value: number | null | undefined): string {
  if (value === null || value === undefined) return ''
  return `${Math.round(Math.abs(value) * 100)}%`
}

/**
 * A score cell: a link to the source page when a target exists, plain text
 * when the score is present but the page is not, and "[pending]" when no score
 * exists yet (Rule 6 — never a fake "+0").
 */
function scoreCell(display: string, href: string | null): string {
  if (display === '') {
    return '<em style="color:#888;">[pending]</em>'
  }
  if (href) {
    return `<a href="${href}" style="color:#1a5fb4; text-decoration:none;">${display}</a>`
  }
  return display
}

// ─── Section renderers ────────────────────────────────────────────

const TD = 'border:1px solid #b0b8c1; padding:8px 10px; vertical-align:top; text-align:left;'
const TH = `${TD} background-color:#f0f3f6; font-weight:bold;`
const TABLE = 'border-collapse:collapse; width:100%; margin-bottom:16px;'
const CENTER = 'text-align:center;'

function renderSupports(supports: SupportsBacklink[] | undefined, mode: 'file' | 'route'): string {
  if (!supports || supports.length === 0) return ''
  const rows = supports
    .map((s) => {
      const parent = s.parentSlug
        ? `<a href="${beliefHref(s.parentSlug, mode)}" style="color:#1a5fb4; text-decoration:none;">${esc(s.parentStatement)}</a>`
        : esc(s.parentStatement)
      const label = s.argumentLabel ? ` (as <em>${esc(s.argumentLabel)}</em>)` : ''
      return `<li>${parent}${label}</li>`
    })
    .join('\n    ')
  return `<div style="background-color:#eef6ff; border:1px solid #b0c4de; border-radius:6px; padding:10px 14px; margin-bottom:16px;">
  <strong>Supports:</strong>
  <ul style="margin:6px 0 0 18px; padding:0;">
    ${rows}
  </ul>
</div>`
}

/** Matches the live page's TABLE_TOP_LIMIT: top rows shown, the rest collapsed (Rule 8). */
export const ARGUMENT_TOP_LIMIT = 5

/** Rule 8: strongest impact first, either side; unscored rows sink to the bottom. */
function rankArguments(rows: ArgRow[]): ArgRow[] {
  const impact = (a: ArgRow) => (a.impactScore == null ? -Infinity : Math.abs(a.impactScore))
  return [...rows].sort((x, y) => impact(y) - impact(x))
}

// Each cell is blank until the engine has a number for it (Rule 6), the same as the live page.
const scoreText = (a: ArgRow) => (a.score == null ? '' : `${a.score >= 0 ? '+' : ''}${a.score.toFixed(0)}`)
const ratioText = (v: number | null | undefined) => (v == null ? '' : v.toFixed(2))
const linkageText = (a: ArgRow) => (a.linkageScore ? `${Math.round(Math.abs(a.linkageScore) * 100)}%` : '')
const importanceText = (a: ArgRow) =>
  a.importanceScore == null || (a.score == null && !a.impactScore) ? '' : a.importanceScore.toFixed(1)
const impactText = (a: ArgRow) =>
  a.impactScore ? `${a.side === 'agree' ? '+' : '-'}${Math.abs(a.impactScore).toFixed(1)}` : ''

const ARG_COLUMNS = 7
// Twelve number columns share the 960px page, so they get tight padding and the claims get the room.
const NUM = 'border:1px solid #b0b8c1; padding:6px 3px; vertical-align:top; text-align:center; font-family:monospace; font-size:85%;'
const NUM_TH = 'border:1px solid #b0b8c1; padding:5px 3px; vertical-align:bottom; text-align:center; background-color:#f0f3f6; font-weight:bold; font-size:75%;'
const CLAIM = 'border:1px solid #b0b8c1; padding:6px 8px; vertical-align:top; text-align:left;'

function halfRow(a: ArgRow | undefined, mode: 'file' | 'route'): string {
  if (!a) return [CLAIM, NUM, NUM, NUM, NUM, NUM, NUM].map((s) => `<td style="${s}">&nbsp;</td>`).join('')
  const page = a.childSlug ? beliefHref(a.childSlug, mode) : null
  const id = a.argumentId
  return [
    `<td style="${CLAIM}">${linkIf(esc(a.label), page)}</td>`,
    `<td style="${NUM}">${linkIf(scoreText(a), page)}</td>`,
    `<td style="${NUM}">${ratioText(a.confidenceScore)}</td>`,
    `<td style="${NUM}">${linkIf(linkageText(a), id != null ? linkageHref(id, mode) : null)}</td>`,
    `<td style="${NUM}">${linkIf(importanceText(a), a.importanceSlug ? beliefHref(a.importanceSlug, mode) : null)}</td>`,
    `<td style="${NUM}">${ratioText(a.uniquenessScore)}</td>`,
    `<td style="${NUM} font-weight:bold;">${linkIf(impactText(a), id != null ? scoreProvenanceHref(id, mode) : null)}</td>`,
  ].join('')
}

function columnHeaders(mode: 'file' | 'route'): string {
  const one = [
    `<th style="${TH} font-size:80%; vertical-align:bottom;" width="20%">Argument</th>`,
    `<th style="${NUM_TH}" width="5%">Score</th>`,
    `<th style="${NUM_TH}" width="5%">Confidence</th>`,
    `<th style="${NUM_TH}" width="5%">${algorithmLink('linkage-scores', 'Linkage', mode)}</th>`,
    `<th style="${NUM_TH}" width="5%">${algorithmLink('importance-score', 'Importance', mode)}</th>`,
    `<th style="${NUM_TH}" width="5%">${algorithmLink('unique-scores', 'Uniqueness', mode)}</th>`,
    `<th style="${NUM_TH}" width="5%">Impact</th>`,
  ].join('')
  return `<tr>${one}${one}</tr>`
}

function argumentTable(
  pro: ArgRow[],
  con: ArgRow[],
  from: number,
  to: number,
  mode: 'file' | 'route',
  head: boolean,
  footer = '',
): string {
  const rows =
    Array.from({ length: to - from }, (_, k) => from + k)
      .map((i) => `  <tr>${halfRow(pro[i], mode)}${halfRow(con[i], mode)}</tr>`)
      .join('\n') + footer
  const thead = head
    ? `<thead>
  <tr>
    <th style="${TH} ${CENTER} background-color:#dcfce7;" colspan="${ARG_COLUMNS}">&#x2705; Reasons to Agree</th>
    <th style="${TH} ${CENTER} background-color:#fee2e2;" colspan="${ARG_COLUMNS}">&#x274C; Reasons to Disagree</th>
  </tr>
  ${columnHeaders(mode)}
</thead>`
    : ''
  // The scroll wrapper keeps a wide table inside the 960px column on narrow screens, as on the live page.
  return `<div style="overflow-x:auto;">
<table style="${TABLE} font-size:90%;">
${thead}
<tbody>
${rows}
</tbody>
</table>
</div>`
}

/**
 * The live page's single side-by-side table: agree on the left, disagree on the
 * right, both ranked by impact. The top rows show; the rest fold into a
 * details block, which degrades to "shown" on hosts that strip it.
 */
function renderArgumentTrees(args: ArgRow[], mode: 'file' | 'route'): string {
  const pro = rankArguments(args.filter((a) => a.side === 'agree'))
  const con = rankArguments(args.filter((a) => a.side === 'disagree'))
  const rowCount = Math.max(pro.length, con.length, 1)
  const top = Math.min(rowCount, ARGUMENT_TOP_LIMIT)

  const sum = (rows: ArgRow[]) => rows.reduce((s, a) => s + Math.abs(a.impactScore ?? 0), 0)
  const totalPro = sum(pro)
  const totalCon = sum(con)
  // Totals live inside the main table so each sits exactly under its side's Impact column.
  const totalLabel = `${CLAIM} text-align:right; font-weight:bold; font-style:italic; color:#666; background-color:#f3f4f6;`
  const totalValue = `${NUM} font-weight:bold; background-color:#f3f4f6;`
  const totalsRow = `
  <tr>
    <td style="${totalLabel}" colspan="${ARG_COLUMNS - 1}">Pro Total:</td>
    <td style="${totalValue} color:#15803d;">${totalPro > 0 ? `+${totalPro.toFixed(1)}` : ''}</td>
    <td style="${totalLabel}" colspan="${ARG_COLUMNS - 1}">Con Total:</td>
    <td style="${totalValue} color:#b91c1c;">${totalCon > 0 ? `-${totalCon.toFixed(1)}` : ''}</td>
  </tr>`

  const hidden = rowCount - top
  const rest =
    hidden > 0
      ? `<details style="margin-bottom:16px;">
<summary style="cursor:pointer; color:#1a5fb4;">Show ${hidden} more (already counted in the totals)</summary>
${argumentTable(pro, con, top, rowCount, mode, false)}
</details>`
      : ''

  const total = totalPro + totalCon
  const net = totalPro - totalCon
  const netLine =
    total > 0
      ? `<strong>Net Belief Score: ${net >= 0 ? '+' : ''}${net.toFixed(1)}.</strong> The agree-case holds <strong>${Math.round((totalPro / total) * 100)}%</strong> of the argument weight, a <strong>${net >= 0 ? '+' : ''}${Math.round((net / total) * 100)}-point</strong> margin <span style="color:#666;">(mass ${total.toFixed(1)})</span>. <em style="color:#666;">This is the internal denominator only: how lopsided the belief is versus its own rebuttals, not whether it beats its rivals.</em>`
      : `<strong>Net Belief Score: [pending].</strong> <em style="color:#666;">Interpretation appears once arguments are scored.</em>`

  return `<h2>&nbsp;</h2>
<h1>&#x1F50D; Argument Trees</h1>
<p style="color:#555;">Each argument is a belief with its own page, and its Score is that page's truth score. A row contributes <strong>sign x (2 x Truth - 1) x Confidence x ${algorithmLink('linkage-scores', 'Linkage', mode)} x ${algorithmLink('importance-score', 'Importance', mode)} x ${algorithmLink('unique-scores', 'Uniqueness', mode)}</strong>, and that is the Impact column. A reason nobody has argued sits at Truth 0.50, so it reads exactly 0: listing a claim is worth nothing until it is argued. Every score is a doorway: click it to enter the sub-debate that produced it.</p>
${argumentTable(pro, con, 0, top, mode, true, totalsRow)}
${rest}
<p style="padding:8px; background-color:#f3f4f6; border:1px solid #d1d5db;">${netLine}</p>`
}

function renderEvidence(evidence: EvidenceRow[] | undefined): string {
  if (!evidence || evidence.length === 0) return ''
  const rows = evidence
    .map(
      (e) => `  <tr>
    <td style="${TD}"><strong>${esc(e.tier)}</strong></td>
    <td style="${TD}">${esc(e.source)}</td>
    <td style="${TD}">${esc(e.stance)}</td>
    <td style="${TD}">${esc(e.bearsOn)}</td>
    <td style="${TD}">${esc(e.linkage ?? '')}</td>
  </tr>`,
    )
    .join('\n')
  return `<h2>&nbsp;</h2>
<h1>&#x1F52C; Evidence Ledger</h1>
<p>Evidence is empirical data, tiered by source quality and linked to the argument it bears on. Tier reflects the underlying source, not the format.</p>
<h3>&#x1F4C4; Text and Data Sources</h3>
<table style="${TABLE}">
<thead>
  <tr>
    <th style="${TH}">Tier</th><th style="${TH}">Source</th><th style="${TH}">Stance</th><th style="${TH}">Argument It Bears On</th><th style="${TH}">Linkage</th>
  </tr>
</thead>
<tbody>
${rows}
</tbody>
</table>`
}

function renderCriteria(criteria: CriterionRow[] | undefined): string {
  if (!criteria || criteria.length === 0) return ''
  const rows = criteria
    .map(
      (c) => `  <tr>
    <td style="${TD}">${esc(c.criterion)}</td>
    <td style="${TD}">${esc(c.currentStatus ?? '')}</td>
    <td style="${TD}">${esc(c.threshold ?? '')}</td>
  </tr>`,
    )
    .join('\n')
  return `<h2>&nbsp;</h2>
<h1>&#x1F9EA; Objective Criteria</h1>
<p>How would we know if this belief is true? Measurable tests both sides should agree on before the debate starts.</p>
<table style="${TABLE}">
<thead>
  <tr><th style="${TH}">Criterion</th><th style="${TH}">Current Status</th><th style="${TH}">Threshold for Agreement</th></tr>
</thead>
<tbody>
${rows}
</tbody>
</table>`
}

// ── Generic helpers for the two-column list sections ──

/** A "Side A | Side B" table whose cells are numbered lists. Empty -> "". */
function twoColList(
  heading: string,
  leftLabel: string,
  rightLabel: string,
  left: string[],
  right: string[],
): string {
  if (left.length === 0 && right.length === 0) return ''
  const cell = (items: string[]) =>
    items.length === 0
      ? ''
      : items.map((it, i) => `${i + 1}. ${esc(it)}`).join('<br />')
  return `${heading}
<table style="${TABLE}">
<thead>
  <tr><th style="${TH}" width="50%">${leftLabel}</th><th style="${TH}" width="50%">${rightLabel}</th></tr>
</thead>
<tbody>
  <tr><td style="${TD}">${cell(left)}</td><td style="${TD}">${cell(right)}</td></tr>
</tbody>
</table>`
}

function renderValues(v: ValuesSection | undefined): string {
  if (!v) return ''
  let out = `<h2>&nbsp;</h2>
<h1>&#x2696;&#xFE0F; Values Conflict Analysis</h1>
<p><em>Most disagreements are priority conflicts, not value conflicts. Both sides usually hold the same values but rank them differently on this topic.</em></p>`

  if (v.priorityRankings && v.priorityRankings.length > 0) {
    const rows = v.priorityRankings
      .map(
        (r) => `  <tr>
    <td style="${TD}">${esc(r.value)}</td>
    <td style="${TD} ${CENTER}">${esc(r.supportersRank ?? '')}</td>
    <td style="${TD} ${CENTER}">${esc(r.opponentsRank ?? '')}</td>
    <td style="${TD} ${CENTER}">${esc(r.gap ?? '')}</td>
  </tr>`,
      )
      .join('\n')
    out += `
<h3>Value Priority Rankings on This Topic</h3>
<table style="${TABLE}">
<thead>
  <tr><th style="${TH}" width="40%">Value</th><th style="${TH} ${CENTER}">Supporters' Rank</th><th style="${TH} ${CENTER}">Opponents' Rank</th><th style="${TH} ${CENTER}">Gap</th></tr>
</thead>
<tbody>
${rows}
</tbody>
</table>`
  }

  if (v.sharedValues && v.sharedValues.length > 0) {
    const rows = v.sharedValues
      .map(
        (r) => `  <tr>
    <td style="${TD}">${esc(r.value)}</td>
    <td style="${TD}">${esc(r.supportersContext ?? '')}</td>
    <td style="${TD}">${esc(r.opponentsContext ?? '')}</td>
  </tr>`,
      )
      .join('\n')
    out += `
<h3>Shared Values, Different Priorities</h3>
<table style="${TABLE}">
<thead>
  <tr><th style="${TH}" width="20%">Shared Value</th><th style="${TH}" width="40%">Supporters' Priority Context</th><th style="${TH}" width="40%">Opponents' Priority Context</th></tr>
</thead>
<tbody>
${rows}
</tbody>
</table>`
  }

  if (v.crossContext && v.crossContext.length > 0) {
    const rows = v.crossContext
      .map(
        (r) => `  <tr>
    <td style="${TD}">${esc(r.value)}</td>
    <td style="${TD}">${esc(r.deprioritizedBy)}</td>
    <td style="${TD}">${esc(r.otherTopic ?? '')}</td>
    <td style="${TD}">${esc(r.whatThisSuggests ?? '')}</td>
  </tr>`,
      )
      .join('\n')
    out += `
<h3>Cross-Context Consistency Check</h3>
<table style="${TABLE}">
<thead>
  <tr><th style="${TH}" width="20%">Value Deprioritized Here</th><th style="${TH}" width="15%">Deprioritized By</th><th style="${TH}" width="30%">Other Topic Where They Champion It</th><th style="${TH}" width="35%">What This Suggests</th></tr>
</thead>
<tbody>
${rows}
</tbody>
</table>`
  }

  const m = v.motivation
  if (m) {
    const block = (advertised: string[] | undefined, actual: string[] | undefined) => {
      const list = (items: string[] | undefined) =>
        (items ?? []).map((it, i) => `${i + 1}. ${esc(it)}`).join('<br />')
      return `<strong>Advertised:</strong><br />${list(advertised)}<br /><strong>Actual (evidence-based):</strong><br />${list(actual)}`
    }
    out += `
<h3>Advertised vs. Actual Motivation</h3>
<table style="${TABLE}">
<thead>
  <tr><th style="${TH}" width="50%">Supporters</th><th style="${TH}" width="50%">Opponents</th></tr>
</thead>
<tbody>
  <tr>
    <td style="${TD}">${block(m.supportersAdvertised, m.supportersActual)}</td>
    <td style="${TD}">${block(m.opponentsAdvertised, m.opponentsActual)}</td>
  </tr>
</tbody>
</table>`
  }

  return out
}

function renderInterests(it: InterestsSection | undefined): string {
  if (!it) return ''
  let out = `<h2>&nbsp;</h2>
<h1>&#x1F4A1; Interests and Motivations</h1>
<p><em>Interests are what people actually need or want. Shared interests are where compromise lives; conflicting interests are where honesty about trade-offs is required.</em></p>`

  if (it.priorityRankings && it.priorityRankings.length > 0) {
    const rows = it.priorityRankings
      .map(
        (r) => `  <tr>
    <td style="${TD}">${esc(r.interest)}</td>
    <td style="${TD} ${CENTER}">${esc(r.supportersRank ?? '')}</td>
    <td style="${TD} ${CENTER}">${esc(r.opponentsRank ?? '')}</td>
    <td style="${TD} ${CENTER}">${esc(r.gap ?? '')}</td>
  </tr>`,
      )
      .join('\n')
    out += `
<h3>Interest Priority Rankings</h3>
<table style="${TABLE}">
<thead>
  <tr><th style="${TH}" width="40%">Interest</th><th style="${TH} ${CENTER}">Supporters' Rank</th><th style="${TH} ${CENTER}">Opponents' Rank</th><th style="${TH} ${CENTER}">Gap</th></tr>
</thead>
<tbody>
${rows}
</tbody>
</table>`
  }

  if (it.sharedVsConflicting && it.sharedVsConflicting.length > 0) {
    const rows = it.sharedVsConflicting
      .map(
        (r) => `  <tr>
    <td style="${TD}">${esc(r.shared ?? '')}</td>
    <td style="${TD}">${esc(r.conflicting ?? '')}</td>
    <td style="${TD}">${esc(r.why ?? '')}</td>
  </tr>`,
      )
      .join('\n')
    out += `
<h3>Shared vs. Conflicting Interests</h3>
<table style="${TABLE}">
<thead>
  <tr><th style="${TH}" width="30%">Shared Interests</th><th style="${TH}" width="30%">Conflicting Interests</th><th style="${TH}" width="40%">Why the Conflict Exists</th></tr>
</thead>
<tbody>
${rows}
</tbody>
</table>`
  }

  return out
}

function renderAssumptions(a: AssumptionsSection | undefined): string {
  if (!a) return ''
  return `<h2>&nbsp;</h2>
<h1>&#x1F4DC; Foundational Assumptions</h1>
${twoColList('', 'Required to Accept This Belief', 'Required to Reject This Belief', a.accept, a.reject)}`
}

function renderCBA(c: CBASection | undefined): string {
  if (!c) return ''
  let out = `<h2>&nbsp;</h2>
<h1>&#x1F4C9; Cost-Benefit Analysis</h1>
${twoColList('', '&#x1F514; Potential Benefits', '&#x1F518; Potential Costs', c.benefits, c.costs)}`
  if ((c.shortTerm && c.shortTerm.length) || (c.longTerm && c.longTerm.length)) {
    out += `
${twoColList('<h3>&#x1F3AF; Short vs. Long-Term</h3>', 'Short-Term (0-2 years)', 'Long-Term (5+ years)', c.shortTerm ?? [], c.longTerm ?? [])}`
  }
  return out
}

function renderResolution(r: ResolutionSection | undefined): string {
  if (!r) return ''
  let out = `<h2>&nbsp;</h2>
<h1>&#x1F91D; Resolution</h1>
${twoColList('', 'Best Compromise Solutions', 'Primary Obstacles', r.compromises, r.obstacles)}`
  if (r.supporterAlternatives?.length || r.opponentAlternatives?.length) {
    out += `
${twoColList('<h3>&#x1F6AA; Best Alternative to a Negotiated Agreement</h3>', 'Supporters', 'Opponents', r.supporterAlternatives ?? [], r.opponentAlternatives ?? [])}`
  }
  if ((r.supporterBiases && r.supporterBiases.length) || (r.opponentBiases && r.opponentBiases.length)) {
    out += `
${twoColList('<h3>&#x1F9E0; Biases</h3>', 'Affecting Supporters', 'Affecting Opponents', r.supporterBiases ?? [], r.opponentBiases ?? [])}`
  }
  return out
}

function renderMapping(m: MappingSection | undefined): string {
  if (!m) return ''
  let out = `<h2>&nbsp;</h2>
<h1>&#x1F9ED; Belief Mapping</h1>`
  const up = twoColList('<h3>&#x1F539; Upstream (More General)</h3>', 'Support', 'Oppose', m.upstreamSupport ?? [], m.upstreamOppose ?? [])
  const down = twoColList('<h3>&#x1F539; Downstream (More Specific)</h3>', 'Support', 'Oppose', m.downstreamSupport ?? [], m.downstreamOppose ?? [])
  const similar = twoColList('<h3>&#x1F504; Similar Beliefs</h3>', 'More Extreme', 'More Moderate', m.moreExtreme ?? [], m.moreModerate ?? [])
  if (!up && !down && !similar) return ''
  out += `\n${up}\n${down}\n${similar}`
  return out
}

function renderLegal(l: LegalSection | undefined): string {
  if (!l) return ''
  return `<h2>&nbsp;</h2>
<h1>&#x2696;&#xFE0F; Legal Framework</h1>
${twoColList('', 'Supporting Laws', 'Contradicting Laws', l.supporting, l.contradicting)}`
}

function renderDefinitions(definitions: DefinitionRow[] | undefined): string {
  // Definitions ALWAYS go last (Rule 1). The scoring-concepts paragraph is the
  // canonical glossary; per-belief term definitions append below it.
  const terms =
    definitions && definitions.length > 0
      ? definitions
          .map((d) => `<p><strong>${esc(d.term)}:</strong> ${esc(d.definition)}</p>`)
          .join('\n')
      : ''
  return `<h2>&nbsp;</h2>
<h1>&#x1F4D6; Definitions and Scoring Concepts</h1>
<p><strong>Arguments vs. Evidence:</strong> Arguments are logical claims, scored by logical validity and linkage strength. Evidence is empirical data, scored by source tier and conclusion relevance. An argument with great evidence but a logical fallacy still scores low, and evidence filed against the wrong argument contributes almost nothing.</p>
<p><strong>The row factors:</strong> Score is the argument page's own truth score. Confidence is how much of the work behind that page has been done. Linkage measures whether the reason actually bears on this conclusion. Importance weights how much it moves the needle, and can itself be sourced from a sub-belief. Uniqueness is whether the row makes a point no other row has made. Impact = sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness.</p>
<p><strong>Evidence Tiers:</strong> T1 = peer-reviewed / official data. T2 = expert analysis / institutional reports. T3 = investigative journalism / surveys. T4 = opinion / anecdotal.</p>
${terms}`
}

// ─── Page renderers ───────────────────────────────────────────────

/** Render a full belief page from the canonical template. */
export function renderBeliefHtml(input: BeliefHtmlInput): string {
  const mode = input.linkMode ?? 'file'

  const topic =
    input.category || input.subcategory
      ? `${esc(input.category ?? '')}${input.subcategory ? ` &gt; ${esc(input.subcategory)}` : ''}`
      : ''

  return `<!-- page=belief_${input.slug} -->
<!-- content-type=text/html -->
<!-- Generated from the ISE canonical belief template. DB is the source of truth. -->
<div style="font-family:'Segoe UI', Arial, sans-serif; max-width:960px; margin:0 auto;">

<h1>${esc(input.statement)}</h1>
<p>
  <strong>Score:</strong> ${scoreCell(fmtNet(input.netScore), null) || '<em style="color:#888;">[pending]</em>'} (computed from sub-argument scores)<br />
  <strong>Topic:</strong> ${topic || '<em style="color:#888;">[unclassified]</em>'}
</p>

${renderSupports(input.supports, mode)}

${renderArgumentTrees(input.args, mode)}

${renderEvidence(input.evidence)}
${renderValues(input.values)}
${renderInterests(input.interests)}
${renderAssumptions(input.assumptions)}
${renderCriteria(input.objectiveCriteria)}
${renderCBA(input.costBenefit)}
${renderResolution(input.resolution)}
${renderMapping(input.mapping)}
${renderLegal(input.legal)}
${renderDefinitions(input.definitions)}

<h2>&nbsp;</h2>
<h1>&#x1F52C; Contribute</h1>
<p><strong>Contact</strong> to add arguments, evidence, images, or video. | <strong>GitHub</strong> for scoring algorithms and technical documentation.</p>

</div>`
}

// ─── Linkage Score Analysis page ──────────────────────────────────

export interface LinkageSubArg {
  side: 'agree' | 'disagree' // agree = the link IS valid
  statement: string
  strength: number // 0..1
}

export interface LinkageHtmlInput {
  argumentId: number
  /** The atomic argument label (the reason). */
  argumentLabel: string
  /** The conclusion this reason is claimed to support. */
  parentStatement: string
  parentSlug?: string | null
  /** The child belief that IS the reason. */
  childStatement: string
  childSlug?: string | null
  linkageScore: number // 0..1
  subArguments: LinkageSubArg[]
  linkMode?: 'file' | 'route'
}

/** Render the "Linkage Score Analysis" page for one argument edge. */
export function renderLinkageHtml(input: LinkageHtmlInput): string {
  const mode = input.linkMode ?? 'file'
  const agree = input.subArguments.filter((s) => s.side === 'agree')
  const disagree = input.subArguments.filter((s) => s.side === 'disagree')

  const subRows = (rows: LinkageSubArg[]) =>
    rows.length === 0
      ? `<tr><td style="${TD}"><em style="color:#888;">None yet.</em></td><td style="${TD} ${CENTER}"></td></tr>`
      : rows
          .map(
            (r) => `  <tr>
    <td style="${TD}">${esc(r.statement)}</td>
    <td style="${TD} ${CENTER}">${fmtPct(r.strength)}</td>
  </tr>`,
          )
          .join('\n')

  const parent = input.parentSlug
    ? `<a href="${beliefHref(input.parentSlug, mode)}" style="color:#1a5fb4; text-decoration:none;">${esc(input.parentStatement)}</a>`
    : esc(input.parentStatement)
  const child = input.childSlug
    ? `<a href="${beliefHref(input.childSlug, mode)}" style="color:#1a5fb4; text-decoration:none;">${esc(input.childStatement)}</a>`
    : esc(input.childStatement)

  return `<!-- page=linkage_${input.argumentId} -->
<!-- content-type=text/html -->
<!-- Linkage Score Analysis, generated from the DB. -->
<div style="font-family:'Segoe UI', Arial, sans-serif; max-width:960px; margin:0 auto;">

<h1>Linkage Score Analysis</h1>
<p style="font-size:115%;">Does <strong>${esc(input.argumentLabel)}</strong> actually support the conclusion?</p>

<div style="background-color:#eef6ff; border:1px solid #b0c4de; border-radius:6px; padding:10px 14px; margin-bottom:16px;">
  <strong>Reason:</strong> ${child}<br />
  <strong>Supports conclusion:</strong> ${parent}<br />
  <strong>Linkage Score:</strong> ${fmtPct(input.linkageScore)} (from the sub-debate below)
</div>

<p>The linkage sub-debate scores whether the reason connects to the conclusion: Linkage = A / (A + D), where A and D are the strengths of the arguments that the link is valid versus invalid.</p>

<h3>&#x2705; The link IS valid</h3>
<table style="${TABLE}">
<thead><tr><th style="${TH}">Argument</th><th style="${TH} ${CENTER}">Strength</th></tr></thead>
<tbody>
${subRows(agree)}
</tbody>
</table>

<h3>&#x274C; The link is NOT valid</h3>
<table style="${TABLE}">
<thead><tr><th style="${TH}">Argument</th><th style="${TH} ${CENTER}">Strength</th></tr></thead>
<tbody>
${subRows(disagree)}
</tbody>
</table>

</div>`
}
