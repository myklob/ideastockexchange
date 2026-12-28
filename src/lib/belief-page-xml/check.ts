import type { BeliefPage } from './types'

export interface PageProblem {
  /** The id (or element) the problem sits on. */
  at: string
  message: string
}

export const ID_PATTERN = /^(bel|rta|rtd|ev|val|int|asm|crit|cba-b|cba-c|eff|res|bias|comp|fals|pred|disp|law|med|per)-[a-z0-9]+(-[a-z0-9]+)*$/
const PAGE_REF = /^bel-[a-z0-9]+(-[a-z0-9]+)*$/

/** The page's slug: bel-gun-control -> gun-control. */
export function pageSlug(pageId: string): string {
  return pageId.replace(/^bel-/, '')
}

/**
 * What the XSD cannot say: ids unique and named for their element and page,
 * every reference resolving to something on the page, scores blank or numeric,
 * and a stated rank gap agreeing with the ranks it summarizes.
 */
export function checkBeliefPage(p: BeliefPage): PageProblem[] {
  const problems: PageProblem[] = []
  const say = (at: string, message: string) => problems.push({ at, message })
  const slug = pageSlug(p.id)
  const seen = new Set<string>()

  if (!p.id.startsWith('bel-') || !ID_PATTERN.test(p.id)) {
    say(p.id, 'a belief page id must look like bel-<slug>')
  }

  const own = (id: string, prefix: string, what: string) => {
    if (seen.has(id)) say(id, 'duplicate id on this page')
    seen.add(id)
    if (!ID_PATTERN.test(id)) say(id, 'not a valid id ([type]-[belief-slug]-[sequence])')
    else if (!id.startsWith(`${prefix}-${slug}-`)) say(id, `a ${what} on ${p.id} should be named ${prefix}-${slug}-<n>`)
  }
  const numeric = (at: string, name: string, v: string) => {
    if (v !== '' && !Number.isFinite(Number(v))) say(at, `${name} "${v}" is neither blank nor a number`)
  }
  const pageRef = (at: string, name: string, v: string) => {
    if (v !== '' && !PAGE_REF.test(v)) say(at, `${name} "${v}" is not a belief page id (bel-<slug>)`)
    if (v === p.id) say(at, `${name} points at this page itself`)
  }

  numeric(p.id, 'score', p.score)

  const reasonIds = new Set<string>()
  for (const [list, prefix, what] of [
    [p.reasonsToAgree, 'rta', 'reason to agree'],
    [p.reasonsToDisagree, 'rtd', 'reason to disagree'],
  ] as const) {
    for (const r of list) {
      own(r.id, prefix, what)
      reasonIds.add(r.id)
      if (!r.label.trim()) say(r.id, 'label is blank')
      pageRef(r.id, 'page', r.page)
      numeric(r.id, 'score', r.score)
      numeric(r.id, 'linkage', r.linkage)
      numeric(r.id, 'importance', r.importance)
    }
  }

  for (const e of p.evidence) {
    own(e.id, 'ev', 'evidence item')
    numeric(e.id, 'linkage', e.linkage)
    if (e.bearsOn !== p.id && !reasonIds.has(e.bearsOn)) {
      say(e.id, `bears-on "${e.bearsOn}" is neither a reason on this page nor the page itself`)
    }
  }

  const valueIds = new Set(p.values.rankings.map((v) => v.id))
  const interestIds = new Set(p.interests.rankings.map((x) => x.id))
  for (const [list, prefix, what] of [
    [p.values.rankings, 'val', 'value'],
    [p.interests.rankings, 'int', 'interest'],
  ] as const) {
    for (const r of list) {
      own(r.id, prefix, what)
      const s = r.supporterRank === '' ? null : Number(r.supporterRank)
      const o = r.opponentRank === '' ? null : Number(r.opponentRank)
      if (r.gap !== '' && s !== null && o !== null && Number(r.gap) !== Math.abs(s - o)) {
        say(r.id, `gap ${r.gap} does not match ranks ${s} and ${o}`)
      }
    }
  }
  for (const v of p.values.rankings) {
    for (const c of v.crossContext) pageRef(v.id, 'cross-context other-topic', c.otherTopic)
  }
  for (const s of p.values.shared) {
    if (!valueIds.has(s.ref)) say(s.ref, 'shared-value ref is not a value on this page')
  }
  for (const l of p.interests.linkages) {
    if (!interestIds.has(l.interestRef)) say(l.interestRef, 'linkage interest-ref is not an interest on this page')
    for (const v of [l.valueElevated, l.valueDeprioritized]) {
      if (!valueIds.has(v)) say(v, 'linkage value is not a value on this page')
    }
    if (l.valueElevated === l.valueDeprioritized) say(l.interestRef, 'linkage elevates and deprioritizes the same value')
  }

  for (const a of [...p.assumptions.toAccept, ...p.assumptions.toReject]) own(a.id, 'asm', 'assumption')
  for (const c of p.objectiveCriteria) own(c.id, 'crit', 'criterion')
  for (const b of p.costBenefit.benefits) own(b.id, 'cba-b', 'benefit')
  for (const c of p.costBenefit.costs) own(c.id, 'cba-c', 'cost')
  for (const r of [...p.resolution.compromises, ...p.resolution.obstacles, ...p.resolution.alternatives]) own(r.id, 'res', 'resolution item')
  for (const b of [...p.biases.supporters, ...p.biases.opponents]) own(b.id, 'bias', 'bias')
  for (const d of p.disputes) own(d.id, 'disp', 'dispute')
  for (const [list, prefix, what] of [
    [[...p.costBenefit.shortTerm, ...p.costBenefit.longTerm], 'eff', 'effect'],
    [p.components, 'comp', 'component'],
    [p.falsifiability, 'fals', 'falsifiability test'],
    [p.predictions, 'pred', 'prediction'],
    [p.legal, 'law', 'law'],
    [p.media, 'med', 'media resource'],
    [p.people, 'per', 'person'],
  ] as const) {
    for (const r of list) {
      own(r.id, prefix, what)
      pageRef(r.id, 'page', r.page)
    }
  }

  for (const r of [...p.mapping.upstream, ...p.mapping.downstream, ...p.mapping.similar]) {
    pageRef(r.ref, 'related-belief ref', r.ref)
  }

  return problems
}
