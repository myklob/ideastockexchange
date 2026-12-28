/**
 * ISE Belief Page XML v0.1, as typed data.
 *
 * One document is one belief page (src/core/schemas/ise-belief-page.schema.xsd,
 * worked example ise-belief-page.example.xml). Every attribute is kept as the
 * string the document holds, and a blank attribute stays '' so a score nobody
 * has computed never turns into a number on the way through.
 */

export const STANCES = ['supports', 'weakens'] as const
export const TIERS = ['T1', 'T2', 'T3', 'T4', ''] as const
export const CONFIDENCES = ['high', 'med', 'low', ''] as const
export const SIDES = ['supporters', 'opponents'] as const
export const BELIEF_RELATIONS = ['support', 'oppose', 'more-extreme', 'more-moderate'] as const

export type Stance = (typeof STANCES)[number]
export type Tier = (typeof TIERS)[number]
export type Confidence = (typeof CONFIDENCES)[number]
export type Side = (typeof SIDES)[number]
export type BeliefRelation = (typeof BELIEF_RELATIONS)[number]

export interface Reason {
  id: string
  label: string
  /** Id of the reason's own belief page, e.g. bel-mass-shooting-frequency. */
  page: string
  score: string
  linkage: string
  importance: string
}

export interface Evidence {
  id: string
  tier: Tier
  source: string
  stance: Stance
  /** Id of the reason on this page it bears on, or the page's own id when it bears on the belief. */
  bearsOn: string
  linkage: string
  format: string
  description: string
}

export interface CrossContext {
  side: Side
  otherTopic: string
  note: string
}

export interface Ranked {
  id: string
  label: string
  supporterRank: string
  opponentRank: string
  gap: string
  selfReportedPct: string
  confidence: Confidence
  source: string
}

export interface Value extends Ranked {
  crossContext: CrossContext[]
}

export interface Interest extends Ranked {
  /** Whose interest it is, when the page says. */
  side: Side | ''
}

export interface SharedValue {
  ref: string
  supporterContext: string
  opponentContext: string
}

export interface Motivation {
  advertised: string
  actual: string
}

export interface InterestValueLinkage {
  interestRef: string
  side: Side
  valueElevated: string
  valueDeprioritized: string
  confidence: Confidence
}

export interface Labelled {
  id: string
  label: string
}

/** What one side would do if nothing is agreed. */
export interface Alternative extends Labelled {
  side: Side
}

export interface Criterion extends Labelled {
  currentStatus: string
  threshold: string
}

export interface RelatedBelief {
  ref: string
  stance: BeliefRelation
}

/** A row that is a claim with its own page: an effect, test, prediction, law, work or person. */
export interface ClaimRow {
  id: string
  label: string
  page: string
  /** Which way the row cuts for this belief, when it has a side. */
  stance: Stance | ''
  deadline: string
  type: string
}

export interface Component {
  id: string
  label: string
  page: string
  type: string
  stated: string
  loadBearing: string
  assumes: string
}

export interface Dispute {
  id: string
  type: string
  what: string
}

export interface Definition {
  term: string
  value: string
}

export interface BeliefPage {
  id: string
  statement: string
  topicCategory: string
  topicSubcategory: string
  score: string
  lastUpdated: string
  reasonsToAgree: Reason[]
  reasonsToDisagree: Reason[]
  evidence: Evidence[]
  values: {
    rankings: Value[]
    shared: SharedValue[]
    supporters: Motivation
    opponents: Motivation
  }
  interests: {
    rankings: Interest[]
    shared: string[]
    conflicting: { label: string; reason: string }[]
    linkages: InterestValueLinkage[]
  }
  assumptions: { toAccept: Labelled[]; toReject: Labelled[] }
  objectiveCriteria: Criterion[]
  costBenefit: {
    benefits: Labelled[]
    costs: Labelled[]
    shortTerm: ClaimRow[]
    longTerm: ClaimRow[]
    units: string[]
  }
  resolution: { compromises: Labelled[]; obstacles: Labelled[]; alternatives: Alternative[] }
  biases: { supporters: Labelled[]; opponents: Labelled[] }
  mapping: { upstream: RelatedBelief[]; downstream: RelatedBelief[]; similar: RelatedBelief[] }
  definitions: Definition[]
  components: Component[]
  falsifiability: ClaimRow[]
  predictions: ClaimRow[]
  disputes: Dispute[]
  legal: ClaimRow[]
  media: ClaimRow[]
  people: ClaimRow[]
}

/** A page with nothing filed: the honest starting state, every list empty. */
export function emptyBeliefPage(id: string, statement: string, topicCategory = ''): BeliefPage {
  return {
    id,
    statement,
    topicCategory,
    topicSubcategory: '',
    score: '',
    lastUpdated: '',
    reasonsToAgree: [],
    reasonsToDisagree: [],
    evidence: [],
    values: {
      rankings: [],
      shared: [],
      supporters: { advertised: '', actual: '' },
      opponents: { advertised: '', actual: '' },
    },
    interests: { rankings: [], shared: [], conflicting: [], linkages: [] },
    assumptions: { toAccept: [], toReject: [] },
    objectiveCriteria: [],
    costBenefit: { benefits: [], costs: [], shortTerm: [], longTerm: [], units: [] },
    resolution: { compromises: [], obstacles: [], alternatives: [] },
    biases: { supporters: [], opponents: [] },
    mapping: { upstream: [], downstream: [], similar: [] },
    definitions: [],
    components: [],
    falsifiability: [],
    predictions: [],
    disputes: [],
    legal: [],
    media: [],
    people: [],
  }
}
