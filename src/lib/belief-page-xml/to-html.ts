import type { ArgRow, BeliefHtmlInput, EvidenceRow } from '@/lib/html-generator/belief-html'
import { pageSlug } from './check'
import type { BeliefPage, Ranked, RelatedBelief, Side } from './types'

export interface ToHtmlOptions {
  /**
   * Statements of the other belief pages in the set, by page id. An argument
   * cell shows the linked page's statement (Rule 3) and links to it only when
   * the page is here (Rule 5); otherwise it shows the XML label, unlinked.
   */
  statements?: ReadonlyMap<string, string>
  linkMode?: 'file' | 'route'
}

function num(v: string): number | null {
  if (v.trim() === '') return null
  const n = Number(v)
  return Number.isFinite(n) ? n : null
}

const blankToNull = (v: string) => (v.trim() === '' ? null : v)
const sideName = (s: Side) => (s === 'supporters' ? 'Supporters' : 'Opponents')
const rank = (v: string) => (v.trim() === '' ? null : `#${v}`)
const commaList = (v: string) =>
  v
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean)

/** Map one parsed belief page onto the canonical HTML renderer's input. */
export function beliefPageToHtmlInput(p: BeliefPage, opts: ToHtmlOptions = {}): BeliefHtmlInput {
  const statements = opts.statements ?? new Map<string, string>()
  const named = (ref: string) => statements.get(ref) ?? ref

  const args: ArgRow[] = [
    ...p.reasonsToAgree.map((r) => ({ r, side: 'agree' as const })),
    ...p.reasonsToDisagree.map((r) => ({ r, side: 'disagree' as const })),
  ].map(({ r, side }) => {
    const linked = r.page ? statements.get(r.page) : undefined
    return {
      label: linked ?? r.label,
      side,
      childSlug: linked !== undefined ? pageSlug(r.page) : null,
      score: num(r.score),
      linkageScore: num(r.linkage),
      importanceScore: num(r.importance),
    }
  })

  const argText = new Map<string, string>()
  ;[...p.reasonsToAgree, ...p.reasonsToDisagree].forEach((r, i) => argText.set(r.id, args[i].label))

  const evidence: EvidenceRow[] = p.evidence.map((e) => ({
    tier: e.tier,
    source: e.description ? `${e.source}: ${e.description}` : e.source,
    stance: e.stance === 'supports' ? 'Supports' : 'Weakens',
    bearsOn: e.bearsOn === p.id ? '' : (argText.get(e.bearsOn) ?? e.bearsOn),
    linkage: blankToNull(e.linkage),
  }))

  const valueLabel = new Map(p.values.rankings.map((v) => [v.id, v.label]))
  const priority = (r: Ranked) => ({
    supportersRank: rank(r.supporterRank),
    opponentsRank: rank(r.opponentRank),
    gap: blankToNull(r.gap),
  })

  const conflictRows = Math.max(p.interests.shared.length, p.interests.conflicting.length)
  const relatedBy = (xs: RelatedBelief[], stance: RelatedBelief['stance']) =>
    xs.filter((x) => x.stance === stance).map((x) => named(x.ref))
  const allRelated = [...p.mapping.upstream, ...p.mapping.downstream, ...p.mapping.similar]

  return {
    slug: pageSlug(p.id),
    statement: p.statement,
    category: blankToNull(p.topicCategory),
    subcategory: blankToNull(p.topicSubcategory),
    netScore: num(p.score),
    args,
    evidence,
    objectiveCriteria: p.objectiveCriteria.map((c) => ({
      criterion: c.label,
      currentStatus: blankToNull(c.currentStatus),
      threshold: blankToNull(c.threshold),
    })),
    values: {
      priorityRankings: p.values.rankings.map((v) => ({ value: v.label, ...priority(v) })),
      sharedValues: p.values.shared.map((s) => ({
        value: valueLabel.get(s.ref) ?? s.ref,
        supportersContext: blankToNull(s.supporterContext),
        opponentsContext: blankToNull(s.opponentContext),
      })),
      crossContext: p.values.rankings.flatMap((v) =>
        v.crossContext.map((c) => ({
          value: v.label,
          deprioritizedBy: sideName(c.side),
          otherTopic: named(c.otherTopic),
          whatThisSuggests: blankToNull(c.note),
        })),
      ),
      motivation: {
        supportersAdvertised: commaList(p.values.supporters.advertised),
        supportersActual: commaList(p.values.supporters.actual),
        opponentsAdvertised: commaList(p.values.opponents.advertised),
        opponentsActual: commaList(p.values.opponents.actual),
      },
    },
    interests: {
      priorityRankings: p.interests.rankings.map((x) => ({ interest: x.label, ...priority(x) })),
      sharedVsConflicting: Array.from({ length: conflictRows }, (_, i) => ({
        shared: p.interests.shared[i] ?? null,
        conflicting: p.interests.conflicting[i]?.label ?? null,
        why: blankToNull(p.interests.conflicting[i]?.reason ?? ''),
      })),
    },
    assumptions: {
      accept: p.assumptions.toAccept.map((a) => a.label),
      reject: p.assumptions.toReject.map((a) => a.label),
    },
    costBenefit: {
      benefits: p.costBenefit.benefits.map((b) => b.label),
      costs: p.costBenefit.costs.map((c) => c.label),
      shortTerm: p.costBenefit.shortTerm.map((e) => e.label),
      longTerm: p.costBenefit.longTerm.map((e) => e.label),
    },
    legal: {
      supporting: p.legal.filter((l) => l.stance !== 'weakens').map((l) => l.label),
      contradicting: p.legal.filter((l) => l.stance === 'weakens').map((l) => l.label),
    },
    resolution: {
      compromises: p.resolution.compromises.map((c) => c.label),
      obstacles: p.resolution.obstacles.map((o) => o.label),
      supporterAlternatives: p.resolution.alternatives.filter((a) => a.side === 'supporters').map((a) => a.label),
      opponentAlternatives: p.resolution.alternatives.filter((a) => a.side === 'opponents').map((a) => a.label),
      supporterBiases: p.biases.supporters.map((b) => b.label),
      opponentBiases: p.biases.opponents.map((b) => b.label),
    },
    mapping: {
      upstreamSupport: relatedBy(p.mapping.upstream, 'support'),
      upstreamOppose: relatedBy(p.mapping.upstream, 'oppose'),
      downstreamSupport: relatedBy(p.mapping.downstream, 'support'),
      downstreamOppose: relatedBy(p.mapping.downstream, 'oppose'),
      moreExtreme: relatedBy(allRelated, 'more-extreme'),
      moreModerate: relatedBy(allRelated, 'more-moderate'),
    },
    definitions: p.definitions.map((d) => ({ term: d.term, definition: d.value })),
    linkMode: opts.linkMode,
  }
}
