import Link from 'next/link'
import type { DefinitionItem } from '../types'
import { formatScore, rankByScore } from '../lib/ranking'
import ExpandableRows from './ExpandableRows'

interface DefinitionsSectionProps {
  definitions: DefinitionItem[]
}

/**
 * Per BELIEF_PAGE_RULES.md Rule 1, this section renders LAST — after every
 * scored analysis section and immediately before the Contribute footer.
 * Definitions are a footnote for readers who need them, not a tutorial that
 * pushes the argument network below the fold. Do not move this component
 * above the Argument Trees.
 *
 * The Arguments-vs-Evidence, Evidence Tiers, and Scoring Concepts prose
 * below is canonical — mirrored in templates/belief-analysis-template.html
 * and docs/BELIEF_PAGE_RULES.md. Keep the three in sync.
 */
export default function DefinitionsSection({ definitions }: DefinitionsSectionProps) {
  return (
    <section>
      <h1 className="text-2xl font-bold text-[var(--foreground)] mb-4">
        📖 Definitions and Scoring Concepts
      </h1>
      <div className="text-sm text-[var(--foreground)] space-y-3 mb-5">
        <p>
          <strong>Arguments vs. Evidence.</strong>{' '}
          <Link href="/algorithms/reason-rank" className="text-[var(--accent)] hover:underline">Arguments</Link>{' '}
          are logical claims — scored by{' '}
          <Link href="/algorithms/truth-scores" className="text-[var(--accent)] hover:underline">logical validity</Link>{' '}
          and{' '}
          <Link href="/algorithms/linkage-scores" className="text-[var(--accent)] hover:underline">linkage strength</Link>.{' '}
          <Link href="/algorithms/evidence-scores" className="text-[var(--accent)] hover:underline">Evidence</Link>{' '}
          is empirical data — scored by source tier and conclusion relevance. The scoring
          formula is <em>Argument Score = Evidence Quality x Logical Validity x Linkage Strength</em>.
          An argument with great evidence but a logical fallacy still scores low. Evidence
          attached to the wrong argument contributes almost nothing even if the data is
          impeccable. Both layers are required.
        </p>
        <p>
          <strong>Evidence Tiers.</strong> Tier 1 = peer-reviewed / official data.
          Tier 2 = expert analysis / institutional reports. Tier 3 = investigative journalism /
          surveys. Tier 4 = opinion / anecdotal. Tier is set by the underlying source, not the
          format — a meme visualizing a Tier 1 study is Tier 1. A pundit asserting a claim is
          Tier 4 at best, and is an argument, not evidence.
        </p>
        <p>
          <strong>Scoring Concepts.</strong>{' '}
          <Link href="/algorithms/reason-rank" className="text-[var(--accent)] hover:underline">Argument Scores</Link>{' '}
          are computed recursively — never manually assigned.{' '}
          <Link href="/algorithms/truth-scores" className="text-[var(--accent)] hover:underline">Truth Scores</Link>{' '}
          integrate validity, evidence, and linkage.{' '}
          <Link href="/algorithms/importance-score" className="text-[var(--accent)] hover:underline">Importance Scores</Link>{' '}
          weight arguments by how much they move the needle.{' '}
          <Link href="/algorithms/reason-rank" className="text-[var(--accent)] hover:underline">ReasonRank</Link>{' '}
          sorts by quality, not volume or recency.
        </p>
      </div>
      <p className="text-sm text-[var(--muted-foreground)] mb-2">
        Key terms used in this analysis, defined operationally (how would you measure it?), not
        philosophically:
      </p>
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-sm" style={{ borderColor: '#cccccc' }}>
          <thead>
            <tr>
              <th className="border border-gray-300 px-3 py-2 text-center bg-gray-50 w-[26%]">Term</th>
              <th className="border border-gray-300 px-3 py-2 text-center bg-gray-50 w-[66%]">Definition Used in This Analysis</th>
              <th className="border border-gray-300 px-3 py-2 text-center bg-gray-50 w-[8%]">Score</th>
            </tr>
          </thead>
          <tbody>
            {definitions.length > 0 ? (
              (() => {
                const { top, rest } = rankByScore(definitions, d => d.score)
                const row = (def: DefinitionItem) => (
                  <tr key={def.id}>
                    <td className="border border-gray-300 px-3 py-2 font-medium">{def.term}</td>
                    <td className="border border-gray-300 px-3 py-2">{def.definition}</td>
                    <td className="border border-gray-300 px-3 py-2 text-center font-mono">
                      {formatScore(def.score) ?? <span>&nbsp;</span>}
                    </td>
                  </tr>
                )
                return (
                  <>
                    {top.map(row)}
                    <ExpandableRows moreCount={rest.length} colSpan={3}>
                      {rest.map(row)}
                    </ExpandableRows>
                  </>
                )
              })()
            ) : (
              <tr>
                <td className="border border-gray-300 px-3 py-2 text-[var(--muted-foreground)] italic" colSpan={3}>
                  No page-specific definitions yet. Contribute to clarify the terms this page uses.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  )
}
