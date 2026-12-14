import type { ArgumentWithBelief, EvidenceItem, ObjectiveCriteriaItem } from '../types'

/**
 * What a belief page needs right now, read off its own tables, for the template's "What This Page Needs
 * Right Now" section, so the page never asks for a contribution to a slot that is already full. The
 * invitation block's ask is only what the author typed: a blank ask is left out of the box, never
 * filled from these gaps.
 */
export interface PageGap {
  /** The gap, stated as the shape of the contribution wanted, not a topic label. */
  gap: string
  /** The table and column it goes in. */
  where: string
  /** Who is best placed to fill it. */
  who: string
}

const impact = (a: ArgumentWithBelief) => Math.abs(a.impactScore ?? 0)

function strongest(args: ArgumentWithBelief[], side: string): ArgumentWithBelief | null {
  const rows = args.filter(a => a.side === side)
  if (!rows.length) return null
  return rows.reduce((best, a) => (impact(a) > impact(best) ? a : best), rows[0])
}

const label = (a: ArgumentWithBelief) => (a.belief?.statement ?? a.claim ?? '').replace(/\.$/, '')

export function pageGaps(
  args: ArgumentWithBelief[],
  evidence: EvidenceItem[],
  criteria: ObjectiveCriteriaItem[],
): PageGap[] {
  const out: PageGap[] = []
  const agree = args.filter(a => a.side === 'agree').length
  const disagree = args.filter(a => a.side === 'disagree').length
  if (disagree < Math.max(1, agree) || agree < Math.max(1, disagree)) {
    const weak = disagree <= agree ? 'disagree' : 'agree'
    const top = strongest(args, weak === 'disagree' ? 'agree' : 'disagree')
    out.push({
      gap: top
        ? `A reason to ${weak} that answers: “${label(top)}”`
        : `A first reason to ${weak}`,
      where: `Argument Trees, Reasons to ${weak}`,
      who: 'someone who holds the opposing position',
    })
  }
  const supporting = evidence.filter(e => /support|agree|strengthen/i.test(e.side)).length
  const weakening = evidence.filter(e => /weaken|disagree|against/i.test(e.side)).length
  if (!evidence.length) {
    out.push({
      gap: 'A study, record or dataset that bears on this belief directly; every row above rests on argument alone',
      where: 'Evidence Ledger',
      who: 'anyone with the source',
    })
  } else if (!supporting || !weakening) {
    out.push({
      gap: `A finding on the ${supporting ? 'weakening' : 'supporting'} side, which has none yet`,
      where: `Evidence Ledger, ${supporting ? 'Weakening' : 'Supporting'}`,
      who: 'anyone with the source',
    })
  }
  const unread = criteria.find(c => !(c.currentStatus ?? '').trim())
  if (!criteria.length) {
    out.push({
      gap: 'A measurement both sides would accept in advance, with the reading each side predicts',
      where: 'Objective Criteria',
      who: 'anyone who can name a yardstick the other side would sign',
    })
  } else if (unread) {
    out.push({
      gap: `The first sourced reading of: “${unread.description.replace(/\.$/, '')}”`,
      where: 'Objective Criteria, Latest Reading',
      who: 'anyone with the number',
    })
  }
  return out.slice(0, 3)
}
