import { XMLParser, XMLValidator } from 'fast-xml-parser'
import {
  BELIEF_RELATIONS,
  CONFIDENCES,
  SIDES,
  STANCES,
  TIERS,
  type BeliefPage,
  type ClaimRow,
  type Labelled,
  type Ranked,
  type Reason,
  type RelatedBelief,
} from './types'

export class BeliefPageXmlError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'BeliefPageXmlError'
  }
}

const LIST_ELEMENTS = new Set([
  'reason-to-agree',
  'reason-to-disagree',
  'evidence',
  'value',
  'cross-context',
  'shared-value',
  'interest',
  'shared',
  'conflicting',
  'linkage',
  'assumption',
  'criterion',
  'benefit',
  'cost',
  'compromise',
  'obstacle',
  'alternative',
  'bias',
  'related-belief',
  'definition',
  'effect',
  'unit',
  'component',
  'test',
  'prediction',
  'dispute',
  'law',
  'media',
  'person',
])

const parser = new XMLParser({
  ignoreAttributes: false,
  attributeNamePrefix: '',
  parseAttributeValue: false,
  parseTagValue: false,
  ignoreDeclaration: true,
  ignorePiTags: true,
  isArray: (name, _jpath, _isLeaf, isAttribute) => !isAttribute && LIST_ELEMENTS.has(name),
})

type Node = Record<string, unknown>

function asNode(v: unknown): Node {
  return v !== null && typeof v === 'object' && !Array.isArray(v) ? (v as Node) : {}
}

function child(n: Node, name: string): Node {
  return asNode(n[name])
}

function items(n: Node, name: string): Node[] {
  const v = n[name]
  return Array.isArray(v) ? v.map(asNode) : []
}

function attr(n: Node, name: string): string {
  const v = n[name]
  return typeof v === 'string' ? v : ''
}

function required(n: Node, name: string, where: string): string {
  if (typeof n[name] !== 'string') {
    throw new BeliefPageXmlError(`${where}: missing required attribute "${name}"`)
  }
  return n[name] as string
}

function oneOf<T extends string>(allowed: readonly T[], value: string, where: string): T {
  const hit = allowed.find((a) => a === value)
  if (hit === undefined) {
    throw new BeliefPageXmlError(
      `${where}: "${value}" is not one of ${allowed.map((a) => `"${a}"`).join(', ')}`,
    )
  }
  return hit
}

function elementText(n: Node, name: string): string {
  const v = n[name]
  if (typeof v === 'string') return v.trim()
  const t = asNode(v)['#text']
  return typeof t === 'string' ? t.trim() : ''
}

function reasons(n: Node, name: string): Reason[] {
  return items(n, name).map((r, i) => {
    const where = `<${name}> #${i + 1}`
    const id = required(r, 'id', where)
    const stray = r['#text']
    if (typeof stray === 'string' && stray.trim()) {
      throw new BeliefPageXmlError(
        `${where} (${id}): holds text "${stray.trim()}". A reason is a label and a link; its sub-arguments live on its own page.`,
      )
    }
    return {
      id,
      label: required(r, 'label', where),
      page: attr(r, 'page'),
      score: attr(r, 'score'),
      linkage: attr(r, 'linkage'),
      importance: attr(r, 'importance'),
    }
  })
}

function labelled(n: Node, name: string): Labelled[] {
  return items(n, name).map((x, i) => {
    const where = `<${name}> #${i + 1}`
    return { id: required(x, 'id', where), label: required(x, 'label', where) }
  })
}

function claimRows(n: Node, name: string): ClaimRow[] {
  return items(n, name).map((x, i) => {
    const where = `<${name}> #${i + 1}`
    return {
      id: required(x, 'id', where),
      label: required(x, 'label', where),
      page: attr(x, 'page'),
      stance: oneOf([...STANCES, ''] as const, attr(x, 'stance'), `${where} stance`),
      deadline: attr(x, 'deadline'),
      type: attr(x, 'type'),
    }
  })
}

function ranked(x: Node, where: string): Ranked {
  return {
    id: required(x, 'id', where),
    label: required(x, 'label', where),
    supporterRank: attr(x, 'supporter-rank'),
    opponentRank: attr(x, 'opponent-rank'),
    gap: attr(x, 'gap'),
    selfReportedPct: attr(x, 'self-reported-pct'),
    confidence: oneOf(CONFIDENCES, attr(x, 'confidence'), `${where} confidence`),
    source: attr(x, 'source'),
  }
}

function related(n: Node, group: string): RelatedBelief[] {
  return items(child(n, group), 'related-belief').map((x, i) => {
    const where = `<${group}> related-belief #${i + 1}`
    return {
      ref: required(x, 'ref', where),
      stance: oneOf(BELIEF_RELATIONS, required(x, 'stance', where), `${where} stance`),
    }
  })
}

/** Parse one ISE belief page document. Throws BeliefPageXmlError on anything the schema forbids. */
export function parseBeliefPageXml(xml: string): BeliefPage {
  const wellFormed = XMLValidator.validate(xml)
  if (wellFormed !== true) {
    throw new BeliefPageXmlError(`not well-formed XML (line ${wellFormed.err.line}): ${wellFormed.err.msg}`)
  }

  const doc = asNode(parser.parse(xml))
  const roots = Object.keys(doc)
  if (roots.length !== 1 || roots[0] !== 'belief') {
    throw new BeliefPageXmlError(`root element must be <belief>, found <${roots.join('>, <')}>`)
  }
  const b = child(doc, 'belief')

  const trees = child(b, 'argument-trees')
  const va = child(b, 'values-analysis')
  const ia = child(b, 'interests-analysis')
  const ava = child(va, 'advertised-vs-actual')
  const motivation = (side: string) => {
    const s = child(ava, side)
    return { advertised: elementText(s, 'advertised'), actual: elementText(s, 'actual') }
  }
  const assumptions = child(b, 'assumptions')
  const cba = child(b, 'cost-benefit')
  const resolution = child(b, 'resolution')
  const biases = child(b, 'biases')
  const mapping = child(b, 'belief-mapping')

  return {
    id: required(b, 'id', '<belief>'),
    statement: required(b, 'statement', '<belief>'),
    topicCategory: required(b, 'topic-category', '<belief>'),
    topicSubcategory: attr(b, 'topic-subcategory'),
    score: attr(b, 'score'),
    lastUpdated: attr(b, 'last-updated'),
    reasonsToAgree: reasons(child(trees, 'reasons-to-agree'), 'reason-to-agree'),
    reasonsToDisagree: reasons(child(trees, 'reasons-to-disagree'), 'reason-to-disagree'),
    evidence: items(child(b, 'evidence-ledger'), 'evidence').map((e, i) => {
      const where = `<evidence> #${i + 1}`
      return {
        id: required(e, 'id', where),
        tier: oneOf(TIERS, required(e, 'tier', where), `${where} tier`),
        source: required(e, 'source', where),
        stance: oneOf(STANCES, required(e, 'stance', where), `${where} stance`),
        bearsOn: required(e, 'bears-on', where),
        linkage: attr(e, 'linkage'),
        format: attr(e, 'format'),
        description: attr(e, 'description'),
      }
    }),
    values: {
      rankings: items(child(va, 'value-rankings'), 'value').map((v, i) => {
        const where = `<value> #${i + 1}`
        return {
          ...ranked(v, where),
          crossContext: items(v, 'cross-context').map((c, j) => {
            const w = `${where} cross-context #${j + 1}`
            return {
              side: oneOf(SIDES, required(c, 'side', w), `${w} side`),
              otherTopic: required(c, 'other-topic', w),
              note: attr(c, 'note'),
            }
          }),
        }
      }),
      shared: items(child(va, 'shared-values'), 'shared-value').map((s, i) => ({
        ref: required(s, 'ref', `<shared-value> #${i + 1}`),
        supporterContext: attr(s, 'supporter-context'),
        opponentContext: attr(s, 'opponent-context'),
      })),
      supporters: motivation('supporters'),
      opponents: motivation('opponents'),
    },
    interests: {
      rankings: items(child(ia, 'interest-rankings'), 'interest').map((x, i) => {
        const where = `<interest> #${i + 1}`
        return { ...ranked(x, where), side: oneOf([...SIDES, ''] as const, attr(x, 'side'), `${where} side`) }
      }),
      shared: items(child(ia, 'shared-interests'), 'shared').map((s, i) =>
        required(s, 'label', `<shared> #${i + 1}`),
      ),
      conflicting: items(child(ia, 'conflicting-interests'), 'conflicting').map((c, i) => ({
        label: required(c, 'label', `<conflicting> #${i + 1}`),
        reason: attr(c, 'reason'),
      })),
      linkages: items(child(ia, 'interest-value-linkage'), 'linkage').map((l, i) => {
        const where = `<linkage> #${i + 1}`
        return {
          interestRef: required(l, 'interest-ref', where),
          side: oneOf(SIDES, required(l, 'side', where), `${where} side`),
          valueElevated: required(l, 'value-elevated', where),
          valueDeprioritized: required(l, 'value-deprioritized', where),
          confidence: oneOf(CONFIDENCES, attr(l, 'confidence'), `${where} confidence`),
        }
      }),
    },
    assumptions: {
      toAccept: labelled(child(assumptions, 'to-accept'), 'assumption'),
      toReject: labelled(child(assumptions, 'to-reject'), 'assumption'),
    },
    objectiveCriteria: items(child(b, 'objective-criteria'), 'criterion').map((c, i) => {
      const where = `<criterion> #${i + 1}`
      return {
        id: required(c, 'id', where),
        label: required(c, 'label', where),
        currentStatus: attr(c, 'current-status'),
        threshold: attr(c, 'threshold'),
      }
    }),
    costBenefit: {
      benefits: labelled(child(cba, 'benefits'), 'benefit'),
      costs: labelled(child(cba, 'costs'), 'cost'),
      shortTerm: claimRows(child(cba, 'short-term'), 'effect'),
      longTerm: claimRows(child(cba, 'long-term'), 'effect'),
      units: items(child(cba, 'units'), 'unit').map((u, i) => required(u, 'label', `<unit> #${i + 1}`)),
    },
    resolution: {
      compromises: labelled(child(resolution, 'compromises'), 'compromise'),
      obstacles: labelled(child(resolution, 'obstacles'), 'obstacle'),
      alternatives: items(child(resolution, 'best-alternatives'), 'alternative').map((x, i) => {
        const where = `<alternative> #${i + 1}`
        return {
          id: required(x, 'id', where),
          label: required(x, 'label', where),
          side: oneOf(SIDES, required(x, 'side', where), `${where} side`),
        }
      }),
    },
    biases: {
      supporters: labelled(child(biases, 'affecting-supporters'), 'bias'),
      opponents: labelled(child(biases, 'affecting-opponents'), 'bias'),
    },
    mapping: {
      upstream: related(mapping, 'upstream'),
      downstream: related(mapping, 'downstream'),
      similar: related(mapping, 'similar'),
    },
    definitions: items(child(b, 'definitions'), 'definition').map((d, i) => {
      const where = `<definition> #${i + 1}`
      return { term: required(d, 'term', where), value: required(d, 'value', where) }
    }),
    components: items(child(b, 'components'), 'component').map((c, i) => {
      const where = `<component> #${i + 1}`
      return {
        id: required(c, 'id', where),
        label: required(c, 'label', where),
        page: attr(c, 'page'),
        type: attr(c, 'type'),
        stated: attr(c, 'stated'),
        loadBearing: attr(c, 'load-bearing'),
        assumes: attr(c, 'assumes'),
      }
    }),
    falsifiability: claimRows(child(b, 'falsifiability'), 'test'),
    predictions: claimRows(child(b, 'testable-predictions'), 'prediction'),
    disputes: items(child(b, 'disputes'), 'dispute').map((d, i) => {
      const where = `<dispute> #${i + 1}`
      return { id: required(d, 'id', where), type: required(d, 'type', where), what: attr(d, 'what') }
    }),
    legal: claimRows(child(b, 'legal-framework'), 'law'),
    media: claimRows(child(b, 'media-resources'), 'media'),
    people: claimRows(child(b, 'people'), 'person'),
  }
}
