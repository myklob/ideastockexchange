import Link from 'next/link'
import type { ArgumentWithBelief, ConfirmedFallacyNote } from '../types'
import { TABLE_TOP_LIMIT, byScoreDesc } from '../lib/ranking'
import ExpandableRows from './ExpandableRows'
import { justificationScore, truthShare, argumentMass } from '@/core/scoring/contrast-class'

interface ArgumentTreesSectionProps {
  arguments: ArgumentWithBelief[]
  totalPro: number
  totalCon: number
  netInterpretation: string | null
}

/** Signed argument score for the "Score" column. Blank until real scoring exists (Rule 6). */
function scoreCell(arg: ArgumentWithBelief): string {
  if (arg.argumentScore == null) return ''
  const v = arg.argumentScore
  return `${v >= 0 ? '+' : ''}${v.toFixed(0)}`
}

function linkCell(arg: ArgumentWithBelief): string {
  if (!arg.linkageScore) return ''
  return `${Math.round(arg.linkageScore * 100)}%`
}

function impactCell(arg: ArgumentWithBelief): string {
  if (!arg.impactScore) return ''
  const sign = arg.side === 'agree' ? '+' : '-'
  return `${sign}${Math.abs(arg.impactScore).toFixed(1)}`
}

/** Importance column: blank until the argument itself is scored (Rule 6). */
function impCell(arg: ArgumentWithBelief): string {
  if (arg.argumentScore == null && !arg.impactScore) return ''
  return arg.importanceScore.toFixed(1)
}

/** Confidence and Uniqueness columns: blank until the engine computes them (Rule 6). */
function ratioCell(value: number | null | undefined): string {
  if (value == null) return ''
  return value.toFixed(2)
}

/**
 * "Show the work" trace for agent-submitted arguments: the submitting agent,
 * its rationale, the five-step check answers, and the evidence provenance.
 * Provenance display only; none of this feeds any score.
 */
function AgentWorkTrace({ arg }: { arg: ArgumentWithBelief }) {
  const agent = arg.submittedByAgent
  if (!agent) return null
  const check = arg.linkageFiveStepCheck
  const evidence = (arg.belief.evidence ?? []).filter(e => e.retrievedByAgentId)
  return (
    <details className="mt-1 text-xs not-italic">
      <summary className="cursor-pointer text-[var(--muted-foreground)] hover:text-[var(--accent)]">
        &#129302; Show the work
      </summary>
      <div className="mt-1 space-y-1 border-l-2 border-gray-200 pl-2 text-[#555]">
        <p>
          <strong>Agent:</strong> {agent.name}
          {agent.operator && <> (operator: {agent.operator})</>}
        </p>
        {arg.rationale && <p><strong>Rationale:</strong> {arg.rationale}</p>}
        {check && (
          <div>
            <p className="font-semibold">Five-Step Linkage Check</p>
            {check.parentWording && <p>1. Parent wording: &ldquo;{check.parentWording}&rdquo;</p>}
            {check.sourceWording && <p>2. Claim wording: &ldquo;{check.sourceWording}&rdquo;</p>}
            {check.mechanismSentence && <p>3. Mechanism: {check.mechanismSentence}</p>}
            {check.provisionalEstimate != null && (
              <p>4. Author bracket: [{check.provisionalEstimate}], superseded by the engine</p>
            )}
            {check.flagNote && <p>5. Flag: {check.flagNote}</p>}
          </div>
        )}
        {evidence.length > 0 && (
          <div>
            <p className="font-semibold">Evidence provenance</p>
            <ul className="list-disc ml-4">
              {evidence.map(e => (
                <li key={e.id}>
                  {e.sourceUrl ? (
                    <a href={e.sourceUrl} className="text-[var(--accent)] hover:underline">{e.description}</a>
                  ) : (
                    e.description
                  )}
                  {e.doi && <span className="font-mono"> doi:{e.doi}</span>}
                  {e.tierClaim && (
                    <span>
                      {' '}, claimed {e.tierClaim}
                      {e.tierVerified ? `, verified ${e.tierVerified}` : ', unverified'}
                    </span>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </details>
  )
}

/** Which factor a confirmed fallacy of this kind damages, for the inline note. */
function fallacyTargetLabel(targetFactor: string): string {
  switch (targetFactor) {
    case 'relevance': return 'Linkage'
    case 'logical-validity': return 'Argument Score (validity)'
    case 'evidence-quality': return 'Evidence Quality'
    default: return targetFactor
  }
}

function fallacyTypeLabel(slug: string): string {
  return slug.replace(/-/g, ' ')
}

/**
 * Inline note for community-confirmed fallacy claims. A confirmed fallacy
 * damages exactly the factor its type targets; the damage itself flows
 * through the linkage sub-debate's published counter-argument; this note just
 * makes it visible in the cell. Unconfirmed accusations are never rendered.
 */
function ConfirmedFallacyNotes({ notes }: { notes: ConfirmedFallacyNote[] | undefined }) {
  if (!notes || notes.length === 0) return null
  return (
    <span className="block text-xs text-[#c0392b] not-italic">
      {notes.map(n => (
        <span key={n.id} className="mr-2">
          ⚠{' '}
          <Link href="/algorithms/fallacy-detection" className="text-[#c0392b] underline decoration-dotted hover:decoration-solid">
            {fallacyTypeLabel(n.fallacyType)}
          </Link>{' '}
          confirmed, dents {fallacyTargetLabel(n.targetFactor)}
        </span>
      ))}
    </span>
  )
}

// Rule 3: the cell is the proposition that heads the argument's own page, never the short `claim` label.
function ArgumentCell({ arg }: { arg: ArgumentWithBelief }) {
  const label = arg.belief.statement
  return (
    <>
      <Link href={`/beliefs/${arg.belief.slug}`} className="text-[var(--accent)] hover:underline">
        {label}
      </Link>
      {arg.famousQuote && (
        <span className="text-xs text-[#555]">
          {' '}<em>&ldquo;{arg.famousQuote}&rdquo;</em>
        </span>
      )}
      {arg.quoteAuthor && (
        <span className="text-xs text-[var(--muted-foreground)]">
          {' '}~
          {arg.quoteAuthorUrl ? (
            <a href={arg.quoteAuthorUrl} className="text-[var(--accent)] hover:underline">{arg.quoteAuthor}</a>
          ) : (
            arg.quoteAuthor
          )}
        </span>
      )}
      <ConfirmedFallacyNotes notes={arg.fallacyClaims} />
      <AgentWorkTrace arg={arg} />
    </>
  )
}

// Below the sm breakpoint each row becomes a card: the argument across the top, then the six
// factors in a three-column grid, each labelled from its data-label since the header row is hidden.
const CELL = 'border border-gray-300 px-2 py-2 align-top max-sm:border-0'
const NUM =
  `${CELL} text-center font-mono text-xs max-sm:text-left max-sm:before:block max-sm:before:font-sans ` +
  'max-sm:before:text-[10px] max-sm:before:uppercase max-sm:before:tracking-wide max-sm:before:text-gray-500 ' +
  'max-sm:before:content-[attr(data-label)]'
const ROW = 'max-sm:grid max-sm:grid-cols-3 max-sm:border max-sm:border-gray-300 max-sm:mb-2 max-sm:bg-white'

function ArgumentRow({ arg }: { arg: ArgumentWithBelief }) {
  return (
    <tr className={ROW}>
      <td className={`${CELL} px-3 max-sm:col-span-3 max-sm:border-b max-sm:border-gray-200`}><ArgumentCell arg={arg} /></td>
      <td data-label="Score" className={NUM}>
        {/* Every score is a doorway (Rule 6 keeps unscored cells blank, so a
            blank is never a link). The Score is the child belief's own tree
            score; clicking it drops into the sub-debate that produced it. */}
        {scoreCell(arg) ? (
          <Link
            href={`/beliefs/${arg.belief.slug}`}
            className="text-[var(--accent)] hover:underline"
            title="The sub-debate that produced this score"
          >
            {scoreCell(arg)}
          </Link>
        ) : (
          ''
        )}
      </td>
      <td data-label="Confidence" className={NUM}>
        {/* Confidence: how much of the work behind the argument's page has been
            done. Blank until the engine computes it. */}
        {ratioCell(arg.confidenceScore)}
      </td>
      <td data-label="Linkage" className={NUM}>
        {/* The linkage value links to the edge's own page: the debate about
            whether this argument actually bears on this belief. */}
        {linkCell(arg) ? (
          <Link
            href={`/arguments/${arg.id}/linkage`}
            className="text-[var(--accent)] hover:underline"
            title="Debate this linkage"
          >
            {linkCell(arg)}
          </Link>
        ) : (
          ''
        )}
      </td>
      <td data-label="Importance" className={NUM}>
        {/* Importance links to the sub-belief that sources it, when one exists. */}
        {impCell(arg) && arg.importanceBelief ? (
          <Link
            href={`/beliefs/${arg.importanceBelief.slug}`}
            className="text-[var(--accent)] hover:underline"
            title="The sub-debate about whether this argument matters"
          >
            {impCell(arg)}
          </Link>
        ) : (
          impCell(arg)
        )}
      </td>
      <td data-label="Uniqueness" className={NUM}>
        {/* Uniqueness: whether this row makes a point no other row has made.
            Blank until the engine computes it. */}
        {ratioCell(arg.uniquenessScore)}
      </td>
      <td data-label="Impact" className={`${NUM} font-semibold`}>
        {/* Impact links to the score-provenance page: the full derivation of
            this edge's contribution, factor by factor. */}
        {impactCell(arg) ? (
          <Link
            href={`/arguments/${arg.id}/score`}
            className="text-[var(--accent)] hover:underline"
            title="How this impact was computed"
          >
            {impactCell(arg)}
          </Link>
        ) : (
          ''
        )}
      </td>
    </tr>
  )
}

const HEAD = 'border border-gray-300 px-2 py-1.5'

function SideTable({ side, args, total }: { side: 'agree' | 'disagree'; args: ArgumentWithBelief[]; total: number }) {
  const agree = side === 'agree'
  const top = args.slice(0, TABLE_TOP_LIMIT)
  const rest = args.slice(TABLE_TOP_LIMIT)
  return (
    <div className="min-w-0">
      <h3 className={`border border-gray-300 border-b-0 text-center font-semibold text-sm px-3 py-2 ${agree ? 'bg-green-100' : 'bg-red-100'}`}>
        {agree ? '✅ Reasons to Agree' : '❌ Reasons to Disagree'}
      </h3>
      <div className="overflow-x-auto max-sm:overflow-visible">
        <table className="w-full border-collapse border border-gray-300 text-sm max-sm:block max-sm:border-0">
          <thead className="max-sm:hidden">
            {/* Spelled-out headers: no abbreviated column names. */}
            <tr className="bg-gray-100 text-xs">
              <th className={`${HEAD} text-left w-[34%]`}>Argument</th>
              <th className={HEAD}>Score</th>
              <th className={HEAD}>Confidence</th>
              <th className={HEAD}>
                <Link href="/algorithms/linkage-scores" className="text-[var(--accent)] hover:underline">Linkage</Link>
              </th>
              <th className={HEAD}>
                <Link href="/algorithms/importance-score" className="text-[var(--accent)] hover:underline">Importance</Link>
              </th>
              <th className={HEAD}>
                <Link href="/algorithms/unique-scores" className="text-[var(--accent)] hover:underline">Uniqueness</Link>
              </th>
              <th className={HEAD}>Impact</th>
            </tr>
          </thead>
          <tbody className="max-sm:block">
            {args.length === 0 && (
              <tr className={ROW}>
                <td colSpan={7} className={`${CELL} px-3 italic text-[var(--muted-foreground)] max-sm:col-span-3`}>
                  None yet.
                </td>
              </tr>
            )}
            {top.map(a => <ArgumentRow key={a.id} arg={a} />)}
            <ExpandableRows moreCount={rest.length} colSpan={7} rowClassName={ROW} cellClassName="max-sm:col-span-3">
              {rest.map(a => <ArgumentRow key={a.id} arg={a} />)}
            </ExpandableRows>
            <tr className={`bg-gray-100 italic text-[#666] ${ROW}`}>
              <td className={`${CELL} px-3 text-right font-semibold max-sm:col-span-2 max-sm:text-left`} colSpan={6}>
                {agree ? 'Pro Total:' : 'Con Total:'}
              </td>
              <td className={`${CELL} text-center font-mono ${agree ? 'text-green-700' : 'text-red-700'}`}>
                {total > 0 ? `${agree ? '+' : '-'}${total.toFixed(1)}` : ''}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default function ArgumentTreesSection({
  arguments: args,
  totalPro,
  totalCon,
  netInterpretation,
}: ArgumentTreesSectionProps) {
  // impactScore is stored SIGNED (negative for 'disagree'), so the DB's
  // `impactScore desc` ordering lists con arguments weakest-first. Rank each
  // side by magnitude: the strongest argument of either side comes first.
  const byImpactMagnitude = byScoreDesc<ArgumentWithBelief>(a =>
    a.impactScore == null ? null : Math.abs(a.impactScore),
  )
  const proArgs = args.filter(a => a.side === 'agree').sort(byImpactMagnitude)
  const conArgs = args.filter(a => a.side === 'disagree').sort(byImpactMagnitude)

  const net = totalPro - totalCon
  const netLabel = `${net >= 0 ? '+' : ''}${net.toFixed(1)}`

  // §4 of THE_DENOMINATOR: a bare net "+9.2" floats free. Divide it by the
  // belief's own total argument weight to get the justification score: the
  // share (implied probability) and margin a reader can actually act on.
  const hasArgs = totalPro > 0 || totalCon > 0
  const share = truthShare(totalPro, totalCon)
  const margin = justificationScore(totalPro, totalCon)
  const mass = argumentMass(totalPro, totalCon)

  return (
    <section>
      <h2 className="text-xl font-bold text-[var(--foreground)] flex items-center gap-2 mb-2">
        <span>&#128269;</span>
        Argument Trees
      </h2>
      <p className="text-sm text-[var(--muted-foreground)] mb-4">
        Each argument is a belief with its own page, and its Score is that page&apos;s truth score.
        A row contributes{' '}
        <strong>
          sign × (2 × Truth − 1) × Confidence ×{' '}
          <Link href="/algorithms/linkage-scores" className="text-[var(--accent)] hover:underline">Linkage</Link> ×{' '}
          <Link href="/algorithms/importance-score" className="text-[var(--accent)] hover:underline">Importance</Link> ×{' '}
          <Link href="/algorithms/unique-scores" className="text-[var(--accent)] hover:underline">Uniqueness</Link>
        </strong>
        , and that is the Impact column. A reason nobody has argued sits at Truth 0.50, so it
        reads exactly 0: listing a claim is worth nothing until it is argued. Confidence is how
        much of the work behind the argument&apos;s page has been done; Uniqueness is whether this
        row makes a point no other row has made. Both stay blank until the engine computes them.
        Every score is a doorway: click it to enter the sub-debate that
        produced it. Pro and con impacts sum to the Net Belief Score. A true-but-irrelevant
        argument scores high on truth and near zero on linkage, so it contributes nothing.{' '}
        <Link href="/algorithms/fallacy-detection" className="text-[var(--accent)] hover:underline">
          Confirmed fallacy claims
        </Link>{' '}
        feed these factors too: a community-confirmed fallacy damages exactly the factor its type
        targets (relevance fallacies hit Linkage, formal fallacies hit the validity component of
        the Argument Score, evidence fallacies hit Evidence Quality) and is noted inline in the
        argument cell. A fallacy accusation that has not been confirmed changes nothing.
      </p>

      {/* Agree on the left, disagree on the right, but only where each side gets the ~540px its
          seven columns need: on wide screens the pair breaks out of the 960px reading column,
          and below that the sides stack, agree first. */}
      <div className="grid gap-6 min-[1200px]:grid-cols-2 min-[1200px]:relative min-[1200px]:left-1/2 min-[1200px]:w-[min(1240px,calc(100vw-3rem))] min-[1200px]:-translate-x-1/2">
        <SideTable side="agree" args={proArgs} total={totalPro} />
        <SideTable side="disagree" args={conArgs} total={totalCon} />
      </div>

      <p className="text-sm mt-4 p-2 bg-gray-100 border border-gray-300">
        <strong>Net Belief Score: {hasArgs ? netLabel : '[pending]'}.</strong>{' '}
        {hasArgs && share != null && (
          <span>
            The agree-case holds{' '}
            <strong>{Math.round(share * 100)}%</strong> of the argument weight, a{' '}
            <strong>{margin >= 0 ? '+' : ''}{Math.round(margin * 100)}-point</strong>{' '}
            margin{' '}
            <span className="text-[var(--muted-foreground)]">
              (mass {mass.toFixed(1)})
            </span>
            .{' '}
          </span>
        )}
        {netInterpretation ?? (
          <span className="text-[var(--muted-foreground)] italic">
            {hasArgs
              ? 'This is the internal denominator only: how lopsided the belief is versus its own rebuttals, not whether it beats its rivals.'
              : 'Interpretation appears once arguments are scored.'}
          </span>
        )}
      </p>
    </section>
  )
}
