import type { BeliefPage, Labelled, Ranked, Reason, RelatedBelief } from './types'

type Attrs = [string, string][]

function escAttr(v: string): string {
  return v
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/\n/g, '&#10;')
}

function escText(v: string): string {
  return v.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
}

const pad = (depth: number) => '  '.repeat(depth)

function el(tag: string, attrs: Attrs, depth: number, kids: string[] = []): string {
  const a = attrs.map(([k, v]) => ` ${k}="${escAttr(v)}"`).join('')
  if (kids.length === 0) return `${pad(depth)}<${tag}${a} />`
  return [`${pad(depth)}<${tag}${a}>`, ...kids, `${pad(depth)}</${tag}>`].join('\n')
}

function textEl(tag: string, text: string, depth: number): string {
  return text ? `${pad(depth)}<${tag}>${escText(text)}</${tag}>` : `${pad(depth)}<${tag} />`
}

function reasonAttrs(r: Reason): Attrs {
  return [
    ['id', r.id],
    ['label', r.label],
    ['page', r.page],
    ['score', r.score],
    ['linkage', r.linkage],
    ['importance', r.importance],
  ]
}

function rankedAttrs(r: Ranked): Attrs {
  return [
    ['id', r.id],
    ['label', r.label],
    ['supporter-rank', r.supporterRank],
    ['opponent-rank', r.opponentRank],
    ['gap', r.gap],
    ['self-reported-pct', r.selfReportedPct],
    ['confidence', r.confidence],
    ['source', r.source],
  ]
}

function labelledList(tag: string, xs: Labelled[], depth: number): string[] {
  return xs.map((x) => el(tag, [['id', x.id], ['label', x.label]], depth))
}

function relatedList(xs: RelatedBelief[], depth: number): string[] {
  return xs.map((x) => el('related-belief', [['ref', x.ref], ['stance', x.stance]], depth))
}

/**
 * Write a belief page as ISE Belief Page XML v0.1. Every section is written,
 * an empty one as its bare wrapper, and blank scores stay blank.
 */
export function serializeBeliefPage(p: BeliefPage): string {
  const root: Attrs = [
    ['id', p.id],
    ['statement', p.statement],
    ['topic-category', p.topicCategory],
    ['topic-subcategory', p.topicSubcategory],
    ['score', p.score],
  ]
  if (p.lastUpdated) root.push(['last-updated', p.lastUpdated])

  const sections = [
    el('argument-trees', [], 1, [
      el('reasons-to-agree', [], 2, p.reasonsToAgree.map((r) => el('reason-to-agree', reasonAttrs(r), 3))),
      el('reasons-to-disagree', [], 2, p.reasonsToDisagree.map((r) => el('reason-to-disagree', reasonAttrs(r), 3))),
    ]),
    el(
      'evidence-ledger',
      [],
      1,
      p.evidence.map((e) =>
        el(
          'evidence',
          [
            ['id', e.id],
            ['tier', e.tier],
            ['source', e.source],
            ['stance', e.stance],
            ['bears-on', e.bearsOn],
            ['linkage', e.linkage],
            ['format', e.format],
            ['description', e.description],
          ],
          2,
        ),
      ),
    ),
    el('values-analysis', [], 1, [
      el(
        'value-rankings',
        [],
        2,
        p.values.rankings.map((v) =>
          el(
            'value',
            rankedAttrs(v),
            3,
            v.crossContext.map((c) =>
              el('cross-context', [['side', c.side], ['other-topic', c.otherTopic], ['note', c.note]], 4),
            ),
          ),
        ),
      ),
      el(
        'shared-values',
        [],
        2,
        p.values.shared.map((s) =>
          el(
            'shared-value',
            [['ref', s.ref], ['supporter-context', s.supporterContext], ['opponent-context', s.opponentContext]],
            3,
          ),
        ),
      ),
      el('advertised-vs-actual', [], 2, [
        el('supporters', [], 3, [
          textEl('advertised', p.values.supporters.advertised, 4),
          textEl('actual', p.values.supporters.actual, 4),
        ]),
        el('opponents', [], 3, [
          textEl('advertised', p.values.opponents.advertised, 4),
          textEl('actual', p.values.opponents.actual, 4),
        ]),
      ]),
    ]),
    el('interests-analysis', [], 1, [
      el(
        'interest-rankings',
        [],
        2,
        p.interests.rankings.map((x) => {
          const attrs = rankedAttrs(x)
          if (x.side) attrs.splice(2, 0, ['side', x.side])
          return el('interest', attrs, 3)
        }),
      ),
      el('shared-interests', [], 2, p.interests.shared.map((s) => el('shared', [['label', s]], 3))),
      el(
        'conflicting-interests',
        [],
        2,
        p.interests.conflicting.map((c) => el('conflicting', [['label', c.label], ['reason', c.reason]], 3)),
      ),
      el(
        'interest-value-linkage',
        [],
        2,
        p.interests.linkages.map((l) =>
          el(
            'linkage',
            [
              ['interest-ref', l.interestRef],
              ['side', l.side],
              ['value-elevated', l.valueElevated],
              ['value-deprioritized', l.valueDeprioritized],
              ['confidence', l.confidence],
            ],
            3,
          ),
        ),
      ),
    ]),
    el('assumptions', [], 1, [
      el('to-accept', [], 2, labelledList('assumption', p.assumptions.toAccept, 3)),
      el('to-reject', [], 2, labelledList('assumption', p.assumptions.toReject, 3)),
    ]),
    el(
      'objective-criteria',
      [],
      1,
      p.objectiveCriteria.map((c) =>
        el(
          'criterion',
          [['id', c.id], ['label', c.label], ['current-status', c.currentStatus], ['threshold', c.threshold]],
          2,
        ),
      ),
    ),
    el('cost-benefit', [], 1, [
      el('benefits', [], 2, labelledList('benefit', p.costBenefit.benefits, 3)),
      el('costs', [], 2, labelledList('cost', p.costBenefit.costs, 3)),
    ]),
    el('resolution', [], 1, [
      el('compromises', [], 2, labelledList('compromise', p.resolution.compromises, 3)),
      el('obstacles', [], 2, labelledList('obstacle', p.resolution.obstacles, 3)),
    ]),
    el('biases', [], 1, [
      el('affecting-supporters', [], 2, labelledList('bias', p.biases.supporters, 3)),
      el('affecting-opponents', [], 2, labelledList('bias', p.biases.opponents, 3)),
    ]),
    el('belief-mapping', [], 1, [
      el('upstream', [], 2, relatedList(p.mapping.upstream, 3)),
      el('downstream', [], 2, relatedList(p.mapping.downstream, 3)),
      el('similar', [], 2, relatedList(p.mapping.similar, 3)),
    ]),
    el('definitions', [], 1, p.definitions.map((d) => el('definition', [['term', d.term], ['value', d.value]], 2))),
  ]

  return `<?xml version="1.0" encoding="UTF-8"?>\n${el('belief', root, 0, sections)}\n`
}
