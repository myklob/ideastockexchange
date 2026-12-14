/**
 * The published site's scoring engine, in TypeScript, for settlement.
 *
 * A port of tools/static-site/score_reference.py (the scorer), evidence.py (where a page's truth starts) and
 * confidence.py (how much a page's score counts), held to tools/static-site/conformance.py: the same corpus,
 * the same expected numbers, to 1e-9. It is the engine of record run in another language, not a new rule.
 * Change a rule there first; then this file, until tests/unit/lib/markets/page-engine.test.ts passes again.
 *
 * Arithmetic is written in the Python's operand order and sums with an exactly rounded fsum, so results
 * normally match the reference to the last bit, not just within tolerance.
 */

export interface PageRow {
  id: number
  kind: string
  text?: string | null
  etype?: unknown
  erq?: unknown
  erp?: unknown
  [field: string]: unknown
}

export interface EdgeRow {
  id: number
  page_id: number
  section: string
  side?: string | null
  claim_id?: number | null
  link_id?: number | null
  imp_id?: number | null
  uniq_id?: number | null
  bearing_id?: number | null
  deadline?: unknown
  attrs?: Record<string, unknown> | null
  [field: string]: unknown
}

export interface EngineConstants {
  K: number
  UNARG: number
  DEFLINK: number
  DEFIMP: number
  DEFUNIQ: number
}

export interface PageCorpus {
  constants?: { name: string; value: number }[]
  tiers?: { etype: string; weight: number }[]
  pages: PageRow[]
  edges: EdgeRow[]
}

export const DEFAULT_CONSTANTS: EngineConstants = { K: 1, UNARG: 0.5, DEFLINK: 1, DEFIMP: 0.5, DEFUNIQ: 1 }

/** evidence.py ESIW weights. The conformance test checks this copy against the corpus file's. */
export const EVIDENCE_TIERS: Readonly<Record<string, number>> = {
  statistics: 0.9,
  record: 0.9,
  rct: 0.85,
  meta: 0.8,
  observational: 0.75,
  historical: 0.7,
  expert_data: 0.65,
  expert_claim: 0.6,
  anecdote: 0.55,
  logic: 0.5,
  analogy: 0.45,
  norm: 0.4,
  intuition: 0.35,
  news: 0.3,
  survey: 0.25,
  eyewitness: 0.2,
  visual: 0.15,
  artifact: 0.1,
}

const SPECIAL = new Set(['linkage', 'importance', 'interest', 'uniqueness', 'equivalence', 'driver', 'media'])
const FACTOR_START: Readonly<Record<string, number>> = { linkage: 1.0, uniqueness: 1.0 }
const REP_CAP = 2.0

const STRUCTURAL: Readonly<Record<string, number>> = {
  grounding: 0.3,
  two_sided: 0.2,
  scrutiny: 0.2,
  breadth: 0.15,
  depth: 0.05,
  sourcing: 0.05,
  testability: 0.05,
}

export class CircularSupport extends Error {}

export const isPage = (v: unknown): v is number => typeof v === 'number' && Number.isInteger(v) && v >= 1

// Python's max(a, b) and min(a, b): the first argument wins unless the second is strictly greater (or less),
// which is also what they do with NaN.
const pyMax = (a: number, b: number) => (b > a ? b : a)
const pyMin = (a: number, b: number) => (b < a ? b : a)

/** Python's math.fsum: the exactly rounded sum, independent of the order the values arrive in. */
export function fsum(values: readonly number[]): number {
  const partials: number[] = []
  let special = 0
  for (let x of values) {
    if (!Number.isFinite(x)) {
      special += x
      continue
    }
    let i = 0
    for (let y of partials) {
      if (Math.abs(x) < Math.abs(y)) [x, y] = [y, x]
      const hi = x + y
      const lo = y - (hi - x)
      if (lo !== 0) partials[i++] = lo
      x = hi
    }
    partials.length = i
    partials.push(x)
  }
  if (special !== 0 || Number.isNaN(special)) return special
  let n = partials.length
  let hi = 0
  if (n > 0) {
    hi = partials[--n]
    let lo = 0
    while (n > 0) {
      const x = hi
      const y = partials[--n]
      hi = x + y
      const yr = hi - x
      lo = y - yr
      if (lo !== 0) break
    }
    if (n > 0 && ((lo < 0 && partials[n - 1] < 0) || (lo > 0 && partials[n - 1] > 0))) {
      const y = lo * 2
      const x = hi + y
      const yr = x - hi
      if (y === yr) hi = x
    }
  }
  return hi
}

const PY_FLOAT =
  /^[+-]?(?:(?:\d(?:_?\d)*)(?:\.(?:\d(?:_?\d)*)?)?|\.\d(?:_?\d)*)(?:[eE][+-]?\d(?:_?\d)*)?$/
const PY_SPECIAL = /^([+-]?)(inf|infinity|nan)$/i

/** evidence._num: float(str(v).strip().rstrip('%')), or the default when Python's float() would refuse. */
function pyNum(v: unknown, fallback: number | null): number | null {
  if (typeof v === 'number') return v
  if (typeof v !== 'string') return fallback
  const s = v.trim().replace(/%+$/, '').trim()
  if (PY_FLOAT.test(s)) return Number(s.replace(/_/g, ''))
  const m = PY_SPECIAL.exec(s)
  if (m) return m[2].toLowerCase() === 'nan' ? NaN : m[1] === '-' ? -Infinity : Infinity
  return fallback
}

const truthy = (v: unknown) =>
  !(v === undefined || v === null || v === false || v === 0 || v === '' || Number.isNaN(v))

export interface EvidencePrior {
  key: string | null
  esiw: number
  erq: number
  erp: number
  p0: number
  weight: number
  classified: boolean
  grounded: boolean
  factor: boolean
}

export function replication(n: number): number {
  const m = pyMax(1.0, n)
  return (REP_CAP * m) / (m + 1.0)
}

/** evidence.prior: where a page's truth starts, and how heavily, before its own rows count. */
export function evidencePrior(
  page: Partial<PageRow>,
  k = 1.0,
  tiers: Readonly<Record<string, number>> = EVIDENCE_TIERS,
): EvidencePrior {
  const raw = truthy(page.etype) ? String(page.etype) : ''
  let key: string | null = raw.trim().toLowerCase().replace(/ /g, '_').replace(/-/g, '_')
  let esiw = 0
  if (Object.prototype.hasOwnProperty.call(tiers, key)) esiw = tiers[key]
  else key = null
  let erq = pyNum(page.erq, null)
  if (erq === null || erq < 1) erq = 1.0
  let erp = pyNum(page.erp, null)
  if (erp === null) erp = 100.0
  erp = pyMin(100.0, pyMax(0.0, erp))
  let p0 = 0.5 + 0.5 * esiw * ((2.0 * erp) / 100.0 - 1.0)
  const weight = k * replication(erq)
  const classified = key !== null
  const grounded = classified || erq > 1
  const kind = typeof page.kind === 'string' ? page.kind : undefined
  const factor = !grounded && kind !== undefined && kind in FACTOR_START
  if (factor && kind !== undefined) p0 = FACTOR_START[kind]
  return { key, esiw, erq, erp, p0, weight, classified, grounded, factor }
}

// ─── confidence.py ────────────────────────────────────────────────────────────────────────────────────────

interface RowView {
  id?: unknown
  link?: unknown
  imp?: unknown
  uniq?: unknown
  addresses?: unknown
  deadline?: unknown
  source?: unknown
  [k: string]: unknown
}

interface Spec {
  page: PageRow
  argsAgree: RowView[]
  argsDisagree: RowView[]
  evidFor: RowView[]
  evidAgainst: RowView[]
  predTrue: RowView[]
  predFalse: RowView[]
  interests: RowView[]
}

const COL_FIELD: [keyof EdgeRow, string][] = [
  ['claim_id', 'id'],
  ['link_id', 'link'],
  ['imp_id', 'imp'],
  ['uniq_id', 'uniq'],
  ['bearing_id', 'addresses'],
]

/** confidence.TableCorpus: the two tables in the shape Confidence reads. */
function buildSpecs(pages: readonly PageRow[], edges: readonly EdgeRow[]): Map<number, Spec> {
  const specs = new Map<number, Spec>()
  for (const p of pages) {
    specs.set(p.id, {
      page: p,
      argsAgree: [],
      argsDisagree: [],
      evidFor: [],
      evidAgainst: [],
      predTrue: [],
      predFalse: [],
      interests: [],
    })
  }
  for (const e of edges) {
    const sp = specs.get(e.page_id)
    if (!sp) continue
    const side = e.side ?? null
    let list: RowView[] | null = null
    if (e.section === 'argument' && side === 'agree') list = sp.argsAgree
    else if (e.section === 'argument' && side === 'disagree') list = sp.argsDisagree
    else if (e.section === 'evidence' && side === 'agree') list = sp.evidFor
    else if (e.section === 'evidence' && side === 'disagree') list = sp.evidAgainst
    else if (e.section === 'prediction' && side === 'agree') list = sp.predTrue
    else if (e.section === 'prediction' && side === 'disagree') list = sp.predFalse
    else if (e.section === 'interest_listing' && side === null) list = sp.interests
    if (!list) continue
    const d: RowView = { ...(e.attrs ?? {}) }
    for (const [col, field] of COL_FIELD) {
      const v = e[col]
      if (v !== undefined && v !== null) d[field] = v
    }
    if (e.deadline !== undefined && e.deadline !== null) d.deadline = e.deadline
    list.push(d)
  }
  return specs
}

const saturate = (n: number, half: number) => (n > 0 ? n / (n + half) : 0.0)

interface ConfidenceParts {
  confidence: number
  cycle: boolean
}

class Confidence {
  private memo = new Map<number, ConfidenceParts>()
  private depths = new Map<number, number>()

  constructor(
    private specs: Map<number, Spec>,
    private k: number,
    private tiers: Readonly<Record<string, number>>,
  ) {}

  of(pid: number): number {
    return this.parts(pid, []).confidence
  }

  private spec(pid: number): Spec {
    const sp = this.specs.get(pid)
    if (!sp) throw new Error(`page ${pid} is read but not in the corpus`)
    return sp
  }

  private worked(v: unknown): boolean {
    const sp = isPage(v) ? this.specs.get(v) : undefined
    if (!sp) return false
    return sp.argsAgree.length > 0 || sp.argsDisagree.length > 0 || sp.interests.length > 0
  }

  private parts(pid: number, seen: readonly number[]): ConfidenceParts {
    const hit = this.memo.get(pid)
    if (hit) return hit
    if (seen.includes(pid)) return { confidence: 0.0, cycle: true }
    const sp = this.spec(pid)
    const below = [...seen, pid]
    const kind = truthy(sp.page.kind) ? String(sp.page.kind) : 'belief'

    const rows: RowView[] = []
    const kids: number[] = []
    for (const list of [sp.argsAgree, sp.argsDisagree, sp.evidFor, sp.evidAgainst]) {
      for (const d of list) {
        rows.push(d)
        if (isPage(d.id) && this.specs.has(d.id)) kids.push(d.id)
      }
    }
    const listings = kind === 'importance' ? [...sp.interests] : []
    for (const d of listings) {
      rows.push(d)
      if (isPage(d.id) && this.specs.has(d.id)) kids.push(d.id)
    }
    const preds = [...sp.predTrue, ...sp.predFalse]
    const nagree = sp.argsAgree.length + sp.evidFor.length
    const ndis = sp.argsDisagree.length + sp.evidAgainst.length

    const comp: [string, number][] = []
    if (kind !== 'importance') comp.push(['two_sided', nagree && ndis ? 1.0 : nagree || ndis ? 0.35 : 0.0])
    comp.push(['breadth', saturate(rows.length + preds.length, 6)])
    comp.push(['depth', saturate(this.depth(pid, below), 3)])
    const argued = rows.filter(d => !listings.includes(d))
    const slots: unknown[] = []
    for (const d of [...argued, ...preds]) slots.push(d.link, d.imp, d.uniq)
    for (const d of listings) slots.push(d.addresses)
    comp.push(['scrutiny', slots.length ? slots.filter(v => this.worked(v)).length / slots.length : 0.0])
    const own = evidencePrior(sp.page, this.k, this.tiers).esiw
    const kidParts = kids.map(kid => this.parts(kid, below))
    const kidsConf = kidParts.length
      ? kidParts.reduce((s, kp) => s + kp.confidence, 0) / kidParts.length
      : 0.0
    comp.push(['grounding', pyMax(own, kidsConf)])
    const cut = kidParts.some(kp => kp.cycle)

    const ev = [...sp.evidFor, ...sp.evidAgainst]
    if (ev.length) {
      const total = ev.reduce((s, d) => {
        const sourced = String(truthy(d.source) ? d.source : '').trim() !== ''
        const target = isPage(d.id) ? this.specs.get(d.id)?.page : undefined
        const classified = evidencePrior(target ?? {}, this.k, this.tiers).classified
        return s + (0.5 * (sourced ? 1 : 0) + 0.5 * (classified ? 1 : 0))
      }, 0)
      comp.push(['sourcing', total / ev.length])
    }
    if (preds.length) {
      comp.push(['testability', preds.filter(d => truthy(d.deadline) && this.worked(d.link)).length / preds.length])
    }

    const num = comp.reduce((s, [name, v]) => s + STRUCTURAL[name] * v, 0)
    const den = comp.reduce((s, [name]) => s + STRUCTURAL[name], 0)
    const out = { confidence: den ? num / den : 0.0, cycle: cut }
    if (!cut) this.memo.set(pid, out)
    return out
  }

  private depth(pid: number, seen: readonly number[]): number {
    const stack = new Set(seen)
    stack.delete(pid)
    return this.depthCut(pid, stack)[0]
  }

  private depthCut(pid: number, stack: ReadonlySet<number>): [number, boolean] {
    const hit = this.depths.get(pid)
    if (hit !== undefined) return [hit, false]
    if (stack.has(pid)) return [0, true]
    const sp = this.spec(pid)
    const below = new Set(stack)
    below.add(pid)
    let best = 0
    let cut = false
    for (const d of [...sp.argsAgree, ...sp.argsDisagree]) {
      if (isPage(d.id) && this.specs.has(d.id)) {
        const [kd, kc] = this.depthCut(d.id, below)
        best = pyMax(best, 1 + kd)
        cut = cut || kc
      }
    }
    if (!cut) this.depths.set(pid, best)
    return [best, cut]
  }
}

// ─── score_reference.Model ────────────────────────────────────────────────────────────────────────────────

export interface PageResult {
  truth: number
  belief: number
  pro: number
  con: number
  supp: number
  weak: number
  pred: number
  raw: number | null
  impact: number | null
  pos?: number
  neg?: number
  validity?: number
  verification?: number
  w_validity?: number
  w_verification?: number
}

/** One part of a truth score and its weight: a share that starts at p0 with weight w. */
function part(forIt: number, against: number, p0: number, w: number): [number, number] {
  const weight = forIt + against + w
  return [weight > 0 ? (forIt + w * p0) / weight : 0.5, weight]
}

/**
 * (logical validity, its weight, verification, its weight). The page's one starting point sits in verification
 * when the page names a source and in logical validity otherwise, so the two weights add up to POS + NEG + w.
 * This is score_reference.truth_parts under its 'standing' weighting, the one the site publishes.
 */
function truthParts(
  pro: number, con: number, seenFor: number, seenAgainst: number, b: EvidencePrior,
): [number, number, number, number] {
  return b.grounded
    ? [...part(pro, con, 0.5, 0.0), ...part(seenFor, seenAgainst, b.p0, b.weight)]
    : [...part(pro, con, b.p0, b.weight), ...part(seenFor, seenAgainst, 0.5, 0.0)]
}

/**
 * The weight logical validity counts with while a load-bearing component holds it at `weakest`. The hold brings
 * the argument down to its weakest premise by changing only the side that cannot then be rewarded for it: below
 * verification it trims the support and keeps the doubt, so the weight does not depend on PRO; above verification
 * it keeps the support and adds doubt, so the weight does not depend on CON. More support for a reason can never
 * lower the page, and at the edge of the hold both weights equal POS + NEG + w. This is score_reference.held_weight.
 */
function heldWeight(weakest: number, verification: number, pro: number, con: number, p0: number, w: number): number {
  if (weakest <= verification) return (con + w * (1.0 - p0)) / (1.0 - weakest)
  return (pro + w * p0) / weakest
}

function combine(validity: number, wValidity: number, verification: number, wVerification: number): number {
  if (wValidity + wVerification <= 0) return (validity + verification) / 2
  return (wValidity * validity + wVerification * verification) / (wValidity + wVerification)
}

type Scored = [EdgeRow, number]

const isLoadBearing = (e: EdgeRow) => String(e.attrs?.lb ?? '').toUpperCase() === 'Y'

export class PageModel {
  readonly C: EngineConstants
  readonly tiers: Readonly<Record<string, number>>
  private pages = new Map<number, PageRow>()
  private edgesByPage = new Map<number, EdgeRow[]>()
  private memo = new Map<number, PageResult>()
  private conf: Confidence

  constructor(corpus: PageCorpus) {
    const c: EngineConstants = { ...DEFAULT_CONSTANTS }
    for (const { name, value } of corpus.constants ?? []) {
      if (name in c) c[name as keyof EngineConstants] = value
    }
    this.C = c
    this.tiers = corpus.tiers
      ? Object.fromEntries(corpus.tiers.map(t => [t.etype, t.weight]))
      : EVIDENCE_TIERS
    for (const p of corpus.pages) this.pages.set(p.id, p)
    for (const e of corpus.edges) {
      const list = this.edgesByPage.get(e.page_id)
      if (list) list.push(e)
      else this.edgesByPage.set(e.page_id, [e])
    }
    this.conf = new Confidence(buildSpecs(corpus.pages, corpus.edges), this.C.K, this.tiers)
  }

  has(pid: number): boolean {
    return this.pages.has(pid)
  }

  confidence(pid: number): number {
    return this.conf.of(pid)
  }

  basis(pid: number): EvidencePrior {
    return evidencePrior(this.pages.get(pid) ?? {}, this.C.K, this.tiers)
  }

  rows(pid: number, section: string, side?: string): EdgeRow[] {
    return (this.edgesByPage.get(pid) ?? []).filter(
      e => e.section === section && (side === undefined || e.side === side),
    )
  }

  truth(pid: number, seen: readonly number[] = []): number {
    return this.evaluate(pid, seen).truth
  }

  private pg(v: unknown, fallback: number, seen: readonly number[]): number {
    return isPage(v) ? this.truth(v, seen) : fallback
  }

  private share(pro: number, con: number, pid: number): number {
    const b = this.basis(pid)
    return (pro + b.weight * b.p0) / (pro + con + b.weight)
  }

  contribution(e: EdgeRow, sign: number, seen: readonly number[] = []): number {
    const C = this.C
    const cid = e.claim_id
    return (
      sign *
      (2 * this.pg(cid, C.UNARG, seen) - 1) *
      (isPage(cid) ? this.confidence(cid) : 0.0) *
      this.pg(e.link_id, C.DEFLINK, seen) *
      this.pg(e.imp_id, C.DEFIMP, seen) *
      this.pg(e.uniq_id, C.DEFUNIQ, seen)
    )
  }

  /** A claim read by more than one row on a page and side counts once, at its strongest reading. */
  private once(rows: Scored[]): Scored[] {
    const best = new Map<string, Scored>()
    const out: Scored[] = []
    for (const [e, v] of rows) {
      const cid = e.claim_id
      if (!isPage(cid)) {
        out.push([e, v])
        continue
      }
      const key = `${cid}|${e.side ?? ''}`
      const prev = best.get(key)
      if (!prev || Math.abs(v) > Math.abs(prev[1])) best.set(key, [e, v])
    }
    return [...out, ...best.values()]
  }

  private split(vals: number[]): [number, number] {
    const pos = vals.filter(v => v > 0)
    const neg = vals.filter(v => v < 0)
    return [pos.length ? fsum(pos) : 0, neg.length ? -fsum(neg) : 0]
  }

  private signed(pid: number, section: string, seen: readonly number[]): Scored[] {
    return [
      ...this.rows(pid, section, 'agree').map((e): Scored => [e, this.contribution(e, 1, seen)]),
      ...this.rows(pid, section, 'disagree').map((e): Scored => [e, this.contribution(e, -1, seen)]),
    ]
  }

  /** Whether a load-bearing premise holds its conclusion down: only once something stands behind it. */
  private caps(pid: number, seen: readonly number[]): boolean {
    const r = this.evaluate(pid, seen)
    if (r.truth !== 0.5) return true
    if (this.basis(pid).classified) return true
    const pos = r.pos !== undefined ? r.pos : r.pro
    const neg = r.neg !== undefined ? r.neg : r.con
    return (pos || 0) + (neg || 0) > 0
  }

  evaluate(pid: number, seen: readonly number[] = []): PageResult {
    const hit = this.memo.get(pid)
    if (hit) return hit
    if (seen.includes(pid)) {
      throw new CircularSupport(`page ${pid} supports itself through ${[...seen, pid].join(' -> ')}`)
    }
    const page = this.pages.get(pid)
    if (!page) throw new Error(`page ${pid} is read but not in the corpus`)
    const below = [...seen, pid]
    const C = this.C
    const out: PageResult = {
      pro: 0.0, con: 0.0, supp: 0.0, weak: 0.0, pred: 0.0, impact: null, raw: null, belief: 0, truth: 0,
    }

    if (page.kind === 'importance') {
      const effs = this.rows(pid, 'interest_listing')
        .filter(e => isPage(e.claim_id))
        .map(e => this.truth(e.claim_id as number, below) * this.pg(e.bearing_id, C.DEFLINK, below))
      const t = effs.length ? effs.reduce((a, b) => pyMax(a, b)) : this.share(0.0, 0.0, pid)
      out.belief = t
      out.truth = t
      this.memo.set(pid, out)
      return out
    }

    const argRows = this.signed(pid, 'argument', below)
    if (SPECIAL.has(page.kind)) {
      const [pro, con] = this.split(this.once(argRows).map(([, v]) => v))
      out.pro = pro
      out.con = con
      out.belief = pro - con
      out.truth = this.share(pro, con, pid)
      if (page.kind === 'media') {
        const [ip, ic] = this.split(this.once(this.signed(pid, 'impact', below)).map(([, v]) => v))
        out.impact = this.share(ip, ic, pid)
      }
      this.memo.set(pid, out)
      return out
    }

    const kept = this.once([
      ...argRows,
      ...this.signed(pid, 'evidence', below),
      ...this.signed(pid, 'prediction', below),
    ])
    const of = (section: string) => kept.filter(([e]) => e.section === section).map(([, v]) => v)
    const args = of('argument')
    const evid = of('evidence')
    const preds = of('prediction')
    const [pro, con] = this.split(args)
    const [supp, weak] = this.split(evid)
    const [pos, neg] = this.split([...args, ...evid, ...preds])
    const raw = this.share(pos, neg, pid)
    const lb = this.rows(pid, 'component')
      .filter(e => isPage(e.claim_id) && isLoadBearing(e) && this.caps(e.claim_id as number, below))
      .map(e => this.truth(e.claim_id as number, below))
    const [seenFor, seenAgainst] = this.split([...evid, ...preds])
    const b = this.basis(pid)
    const [argued, wArgued, verification, wVerification] = truthParts(pro, con, seenFor, seenAgainst, b)
    // A load-bearing premise holds the argument down, not the tests, so truth stays between its two parts.
    const weakest = lb.length ? lb.reduce((a, b) => pyMin(a, b)) : null
    const held = weakest !== null && weakest < argued
    const validity = held ? (weakest as number) : argued
    // the held weight never grows with the side it would reward, so a hold only ever lowers a score
    const wValidity = held
      ? heldWeight(validity, verification, pro, con, b.grounded ? 0.5 : b.p0, b.grounded ? 0.0 : b.weight)
      : wArgued
    const truth = held ? combine(validity, wValidity, verification, wVerification) : raw
    Object.assign(out, {
      pro, con, supp, weak, pred: preds.length ? fsum(preds) : 0, belief: pos - neg, truth, raw, pos, neg,
      validity, verification, w_validity: wValidity, w_verification: wVerification,
    })
    this.memo.set(pid, out)
    return out
  }
}

// ─── the snapshot archive ─────────────────────────────────────────────────────────────────────────────────

/** The sections the scorer and the confidence rule read. Every other section is display only. */
const SCORED_SECTIONS = new Set(['argument', 'evidence', 'prediction', 'impact', 'component', 'interest_listing'])
const READ_COLUMNS = ['claim_id', 'link_id', 'imp_id', 'uniq_id', 'bearing_id'] as const
const PAGE_KEEP = ['id', 'kind', 'text', 'etype', 'erq', 'erp'] as const
const EDGE_KEEP = [
  'id', 'page_id', 'section', 'side', 'claim_id', 'link_id', 'imp_id', 'uniq_id', 'bearing_id', 'deadline', 'attrs',
] as const

export interface PageArchive {
  format: 'ise-pages'
  rootId: number
  rootKey: string | null
  constants: { name: string; value: number }[]
  tiers: { etype: string; weight: number }[]
  pages: PageRow[]
  edges: EdgeRow[]
}

function pick<T extends object>(row: T, keep: readonly string[]): T {
  const out: Record<string, unknown> = {}
  for (const k of keep) {
    const v = (row as Record<string, unknown>)[k]
    if (v !== undefined && v !== null) out[k] = v
  }
  return out as T
}

/**
 * Everything one page's score reads and nothing else: the pages reachable from it through the columns the
 * rules read, their scored rows, and the constants and tiers. Scoring the archive gives exactly the number
 * scoring the whole corpus gives, and the archive is small enough to store on every snapshot.
 */
export function extractPageArchive(corpus: PageCorpus, rootId: number, rootKey: string | null = null): PageArchive {
  const pages = new Map(corpus.pages.map(p => [p.id, p]))
  if (!pages.has(rootId)) throw new Error(`page ${rootId} is not in the corpus`)
  const byPage = new Map<number, EdgeRow[]>()
  for (const e of corpus.edges) {
    if (!SCORED_SECTIONS.has(e.section)) continue
    const list = byPage.get(e.page_id)
    if (list) list.push(e)
    else byPage.set(e.page_id, [e])
  }
  const keep = new Set([rootId])
  const todo = [rootId]
  while (todo.length) {
    const pid = todo.pop() as number
    for (const e of byPage.get(pid) ?? []) {
      for (const col of READ_COLUMNS) {
        const v = e[col]
        if (isPage(v) && pages.has(v) && !keep.has(v)) {
          keep.add(v)
          todo.push(v)
        }
      }
    }
  }
  const ids = [...keep].sort((a, b) => a - b)
  const constants = Object.entries({
    ...DEFAULT_CONSTANTS,
    ...Object.fromEntries((corpus.constants ?? []).map(c => [c.name, c.value])),
  }).map(([name, value]) => ({ name, value: value as number }))
  const tiers = corpus.tiers
    ? corpus.tiers.map(t => ({ etype: t.etype, weight: t.weight }))
    : Object.entries(EVIDENCE_TIERS).map(([etype, weight]) => ({ etype, weight }))
  return {
    format: 'ise-pages',
    rootId,
    rootKey,
    constants,
    tiers,
    pages: ids.map(id => pick(pages.get(id) as PageRow, PAGE_KEEP)),
    edges: ids.flatMap(id => (byPage.get(id) ?? []).map(e => pick(e, EDGE_KEEP))).sort((a, b) => a.id - b.id),
  }
}

export function truthFromArchive(archive: PageArchive): number {
  if (archive.format !== 'ise-pages') throw new Error('not a page-engine archive')
  return new PageModel(archive).truth(archive.rootId)
}

/** Every number conformance.py compares, in its expected.json shape. */
export function scoreCorpus(corpus: PageCorpus) {
  const m = new PageModel(corpus)
  const pages: Record<string, Record<string, unknown>> = {}
  for (const p of corpus.pages) {
    const r = m.evaluate(p.id)
    const b = m.basis(p.id)
    const row: Record<string, unknown> = {
      kind: p.kind, confidence: m.confidence(p.id), p0: b.p0, weight: b.weight, truth: r.truth, belief: r.belief,
    }
    for (const k of [
      'raw', 'validity', 'verification', 'w_validity', 'w_verification', 'pos', 'neg', 'pro', 'con', 'supp', 'weak',
      'pred', 'impact',
    ] as const) {
      const v = r[k]
      if (v !== null && v !== undefined) row[k] = v
    }
    pages[String(p.id)] = row
  }
  const edges: Record<string, Record<string, unknown>> = {}
  for (const e of corpus.edges) {
    if (!['argument', 'evidence', 'prediction', 'impact'].includes(e.section)) continue
    edges[String(e.id)] = {
      page_id: e.page_id, section: e.section, contribution: m.contribution(e, e.side === 'disagree' ? -1 : 1),
    }
  }
  return { pages, edges }
}
