import type { Metadata } from 'next'
import { notFound } from 'next/navigation'
import Link from 'next/link'
import { fetchBeliefBySlug, computeBeliefScores } from '@/features/belief-analysis/data/fetch-belief'
import { computeConflictReadout, deriveCbaItems } from '@/features/belief-analysis/lib/conflict-pipeline'
import { fetchBeliefLeverage, hasLeverageToShow } from '@/features/belief-analysis/lib/leverage'
import ScorecardSection from '@/features/belief-analysis/components/ScorecardSection'
import ArgumentTreesSection from '@/features/belief-analysis/components/ArgumentTreesSection'
import DecisionLeverageSection from '@/features/belief-analysis/components/DecisionLeverageSection'
import ContrastClassSection from '@/features/belief-analysis/components/ContrastClassSection'
import EvidenceSection from '@/features/belief-analysis/components/EvidenceSection'
import ConflictResolutionSection from '@/features/belief-analysis/components/ConflictResolutionSection'
import ObjectiveCriteriaSection from '@/features/belief-analysis/components/ObjectiveCriteriaSection'
import FalsifiabilityTestSection from '@/features/belief-analysis/components/FalsifiabilityTestSection'
import AssumptionsSection from '@/features/belief-analysis/components/AssumptionsSection'
import CostBenefitSection from '@/features/belief-analysis/components/CostBenefitSection'
import MediaResourcesSection from '@/features/belief-analysis/components/MediaResourcesSection'
import LegalSection from '@/features/belief-analysis/components/LegalSection'
import BeliefMappingSection from '@/features/belief-analysis/components/BeliefMappingSection'
import SimilarBeliefsSection from '@/features/belief-analysis/components/SimilarBeliefsSection'
import UsedAsReasonSection from '@/features/belief-analysis/components/UsedAsReasonSection'
import ScoreHistorySection from '@/features/belief-analysis/components/ScoreHistorySection'
import MarketPointer from '@/features/belief-analysis/components/MarketPointer'
import ContributeSection from '@/features/belief-analysis/components/ContributeSection'
import DefinitionsSection from '@/features/belief-analysis/components/DefinitionsSection'
import PeopleOnRecordSection from '@/features/belief-analysis/components/PeopleOnRecordSection'
import RelatedTopicsSection from '@/features/belief-analysis/components/RelatedTopicsSection'
import InvitationBlock from '@/features/belief-analysis/components/InvitationBlock'
import WhatThisPageNeedsSection from '@/features/belief-analysis/components/WhatThisPageNeedsSection'
import { pageGaps } from '@/features/belief-analysis/lib/gaps'
import { truthShare } from '@/core/scoring/contrast-class'
import { openContractsForBelief } from '@/lib/markets/belief-pointer'
import { fetchTopicsForBelief } from '@/features/topics/data/fetch-topics'
import { prisma } from '@/lib/prisma'

interface BeliefPageProps {
  params: Promise<{ slug: string }>
}

/** Split a pipe- or newline-separated metadata list into trimmed, non-empty labels. */
function splitList(text: string | null): string[] {
  if (!text) return []
  return text
    .split(/[|\n]/)
    .map(s => s.trim())
    .filter(Boolean)
}

const bare = (s: string) => s.replace(/[.\s]+$/, '').toLowerCase()

/** Slugs for the labels that name an existing belief, so only real pages are linked (Rule 5). */
async function slugsFor(labels: string[]): Promise<Map<string, string>> {
  if (labels.length === 0) return new Map()
  const variants = labels.flatMap(l => [l, l.replace(/\.$/, ''), `${l.replace(/\.$/, '')}.`])
  const rows = await prisma.belief.findMany({ where: { statement: { in: variants } }, select: { statement: true, slug: true } })
  const byBare = new Map(rows.map(r => [bare(r.statement), r.slug]))
  return new Map(labels.flatMap(l => (byBare.has(bare(l)) ? [[l, byBare.get(bare(l))!] as const] : [])))
}

function LabelList({ labels, slugs }: { labels: string[]; slugs: Map<string, string> }) {
  return (
    <>
      {labels.map((l, i) => (
        <span key={l}>
          {i > 0 && ' | '}
          {slugs.has(l) ? (
            <Link href={`/beliefs/${slugs.get(l)}`} className="text-[var(--accent)] hover:underline">{l}</Link>
          ) : (
            l
          )}
        </span>
      ))}
    </>
  )
}

export async function generateMetadata({ params }: BeliefPageProps): Promise<Metadata> {
  const { slug } = await params
  const b = await prisma.belief.findUnique({ where: { slug: decodeURIComponent(slug) }, select: { statement: true } })
  if (!b) return { title: 'Belief not found — Idea Stock Exchange' }
  return {
    title: `${b.statement} — Idea Stock Exchange`,
    description: `Reasons to agree and disagree with "${b.statement}", each scored by the argument beneath it.`,
  }
}

export default async function BeliefAnalysisPage({ params }: BeliefPageProps) {
  const { slug } = await params
  const belief = await fetchBeliefBySlug(decodeURIComponent(slug))

  if (!belief) {
    notFound()
  }

  const scores = computeBeliefScores(belief)
  const related = splitList(belief.relatedBeliefs)
  const supports = splitList(belief.supportsBeliefs)
  const labelSlugs = await slugsFor([...related, ...supports])
  const category = belief.category || 'Uncategorized'

  // The conflict-resolution pipeline reads the scored rows sideways; the CBA
  // rows get their likelihood derived from each claim's own belief tree.
  const derivedCbaItems = deriveCbaItems(belief.costBenefitItems ?? [])
  const conflictReadout = computeConflictReadout(
    belief.interestEntries,
    belief.valueRankings,
    belief.costBenefitItems ?? [],
  )

  // The belief→market half of the engagement loop (display only; the market
  // firewall guarantees nothing flows the other way).
  const [openContracts, topicHubs, leverage] = await Promise.all([
    openContractsForBelief(belief.id),
    fetchTopicsForBelief(belief.id),
    // Which edge is worth settling next: points of conclusion score still at
    // stake per argument (src/core/scoring/decision-leverage.ts).
    fetchBeliefLeverage(belief.id),
  ])
  // What the page needs, read off its own tables, for the "What This Page Needs
  // Right Now" table. The invitation's ask is only what the author typed; a
  // blank ask is left out of the box.
  const gaps = pageGaps(belief.arguments, belief.evidence, belief.objectiveCriteria)
  // The heading line's single Score: the only number above the arguments, linked
  // to the rule that produced it. Blank until arguments are scored (Rule 6); what
  // it is made of is read out after What This Page Needs Right Now.
  const headlineTruth = truthShare(scores.totalPro, scores.totalCon)
  const position = belief.stance == null ? null : Math.round(belief.stance)
  const meta = [
    belief.deweyNumber && <>Dewey {belief.deweyNumber}</>,
    position != null && (
      <>
        Position on the topic axis (typed, not scored): {position > 0 ? '+' : ''}
        {position} on a -100 to +100 scale
      </>
    ),
    related.length > 0 && (
      <>
        Related: <LabelList labels={related} slugs={labelSlugs} />
      </>
    ),
    topicHubs.length > 0 && (
      <>
        Topic pages:{' '}
        {topicHubs.map((t, i) => (
          <span key={t.slug}>
            {i > 0 && ', '}
            <Link href={`/topics/${t.slug}`} className="text-[var(--accent)] hover:underline">
              {t.title}
            </Link>
          </span>
        ))}
      </>
    ),
  ].filter(Boolean)

  return (
    <div className="min-h-screen bg-white">
      <div className="max-w-[960px] mx-auto px-4 py-8 leading-7 text-[#333]">
        {/* Breadcrumb: Home › Topics › Category › Subcategory. It stops at the topic: the belief is the
            heading right under it, so the trail does not name it again. */}
        <p className="text-right text-xs text-[var(--muted-foreground)] mb-2">
          <Link
            href={`/api/beliefs/${belief.id}`}
            className="float-left font-mono hover:text-[var(--accent)] border border-[var(--border)] px-1.5 rounded"
          >
            View JSON
          </Link>
          <Link href="/" className="text-[var(--accent)] hover:underline">Home</Link> ›{' '}
          <Link href="/topics" className="text-[var(--accent)] hover:underline">Topics</Link> ›{' '}
          {belief.category ? (
            <Link
              href={`/beliefs?category=${encodeURIComponent(belief.category)}`}
              className="text-[var(--accent)] hover:underline"
            >
              {category}
            </Link>
          ) : (
            category
          )}
          {belief.subcategory && <> › {belief.subcategory}</>}
        </p>

        {/*
          Header per the canonical template (docs/BELIEF_PAGE_RULES.md):
            Belief statement, with its single Score on the heading line (the only
            number above the arguments) → invitation block (the hook, question and ask
            typed for the page, and nothing when none is typed; not a summary, Rule 2) →
            metadata line (Dewey / Position on the topic axis / Related / Topic pages; the
            topic is in the breadcrumb) → "Beliefs this supports" → Argument Trees. The
            readout of what the numbers are made of comes after What This Page Needs Right
            Now.
        */}
        <h1 className="text-2xl font-bold text-[var(--foreground)] mb-2 leading-tight">
          Belief: {belief.statement}
          {headlineTruth != null && (
            <Link
              href="/algorithms/truth-scores"
              className="ml-3 text-base font-normal text-[#555] whitespace-nowrap hover:text-[var(--accent)]"
              title="How this score is worked out: the pro share of argued weight on this page. What it is made of is read out after What This Page Needs Right Now."
            >
              Score {Math.round(headlineTruth * 100)}%
            </Link>
          )}
        </h1>
        <InvitationBlock hook={belief.hook} question={belief.question} ask={belief.ask} />
        {/* Net Belief Score lives in What the numbers are made of, at the back,
            not here: the metadata line carries only Dewey / Position on the topic
            axis / Related / Topic pages. The position is the typed `stance`, never
            `positivity`, which propagation overwrites with the engine's net score
            once the belief has arguments or evidence: shown here, it would be a second
            computed score above the arguments beside the heading's one Score. Dewey
            is a typed number; the rules doc says a typed number without a source
            stays blank, and the belief record carries no source field yet, so the
            number is shown as stored. */}
        {meta.length > 0 && (
          <p className="text-xs text-[var(--muted-foreground)] mb-3">
            {meta.map((part, i) => (
              <span key={i}>
                {i > 0 && ' · '}
                {part}
              </span>
            ))}
          </p>
        )}
        {supports.length > 0 && (
          <p className="text-sm mb-6">
            <strong>🔗 Beliefs this supports:</strong> <LabelList labels={supports} slugs={labelSlugs} />
          </p>
        )}

        {/* Belief→market pointer: an affordance, not a summary (Rule 2 intact) */}
        <MarketPointer contracts={openContracts} />

        <div className="space-y-12">
          {/* 1. Argument Trees. Nothing scored sits above them: the readout of what
              the numbers are made of is section 14, after What This Page Needs. */}
          <ArgumentTreesSection
            arguments={belief.arguments}
            totalPro={scores.totalPro}
            totalCon={scores.totalCon}
            netInterpretation={belief.netInterpretation}
          />

          {belief.contrastClass && belief.contrastClass.options.length > 0 && (
            <>
              <hr className="border-gray-200" />
              {/* The denominator, made visible: rivals this belief is priced against. */}
              <ContrastClassSection contrastClass={belief.contrastClass} />
            </>
          )}

          {/* 1c. Decision Leverage: the argument table read sideways, which
              edge still holds unsettled conclusion score. Renders only when
              something is actually at stake. 1d, What Would Change the Answer
              (the sensitivity sweep), is in the template and the rules doc but
              not here yet: src/core/scoring has no sensitivity engine, and the
              static site is the only implementation that computes it. */}
          {hasLeverageToShow(leverage) && (
            <>
              <hr className="border-gray-200" />
              <DecisionLeverageSection leverage={leverage} />
            </>
          )}

          <hr className="border-gray-200" />

          {/* 2. Evidence Ledger */}
          <EvidenceSection evidence={belief.evidence} />

          <hr className="border-gray-200" />

          {/* 3. Objective Criteria */}
          <ObjectiveCriteriaSection criteria={belief.objectiveCriteria} />

          <hr className="border-gray-200" />

          {/* 4. Falsifiability Test + Testable Predictions */}
          <FalsifiabilityTestSection
            items={belief.falsifiabilityItems ?? []}
            confirm={belief.falsifiabilityConfirm}
            falsify={belief.falsifiabilityFalsify}
            legacy={belief.falsifiability}
            predictions={belief.testablePredictions}
          />

          <hr className="border-gray-200" />

          {/* 5. Logical Anatomy (with Foundational Assumptions) */}
          <AssumptionsSection
            assumptions={belief.assumptions}
            componentClaims={belief.componentClaims ?? []}
            logicalForm={belief.logicalForm ?? null}
          />

          <hr className="border-gray-200" />

          {/* 6. Cost-Benefit Analysis (+ Short vs. Long-Term) */}
          <CostBenefitSection
            cba={belief.costBenefitAnalysis}
            items={derivedCbaItems}
            impact={belief.impactAnalysis}
            impactEntries={belief.impactEntries ?? []}
          />

          <hr className="border-gray-200" />

          {/* 7. Conflict Resolution Framework: the scored cost-benefit trees
              read sideways: values rankings, interests, shared/conflicting,
              compromises, advertised vs. actual, dispute types, obstacles,
              biases. */}
          <ConflictResolutionSection
            values={belief.valuesAnalysis}
            interests={belief.interestsAnalysis}
            valueRankings={belief.valueRankings}
            interestEntries={belief.interestEntries}
            sharedInterests={belief.sharedInterests}
            disputeTypes={belief.disputeTypes}
            obstacles={belief.obstacles}
            compromises={belief.compromises}
            biases={belief.biases}
            interestsDashboardHref={`/beliefs/${belief.slug}/interests`}
            readout={conflictReadout}
          />

          <hr className="border-gray-200" />

          {/* 8. Media Resources */}
          <MediaResourcesSection media={belief.mediaResources} />

          <hr className="border-gray-200" />

          {/* 9. Legal Framework */}
          <LegalSection legal={belief.legalEntries} />

          <hr className="border-gray-200" />

          {/* 10. General to Specific Belief Mapping */}
          <BeliefMappingSection
            upstreamMappings={belief.upstreamMappings}
            downstreamMappings={belief.downstreamMappings}
          />

          <hr className="border-gray-200" />

          {/* 11. Similar Beliefs */}
          <SimilarBeliefsSection
            similarTo={belief.similarTo}
            similarFrom={belief.similarFrom}
            currentBeliefId={belief.id}
          />

          {/* 11b. Where This Belief Is Used: what-links-here (renders only when used) */}
          {(belief.usedIn?.length ?? 0) > 0 && (
            <>
              <hr className="border-gray-200" />
              <UsedAsReasonSection usedIn={belief.usedIn ?? []} />
            </>
          )}

          {/* 11c. Score History: the accumulation ledger (renders only when events exist) */}
          {(belief.scoreEvents?.length ?? 0) > 0 && (
            <>
              <hr className="border-gray-200" />
              <ScoreHistorySection events={belief.scoreEvents ?? []} />
            </>
          )}

          <hr className="border-gray-200" />

          {/* 12. Definitions: last analysis section (Rule 1) */}
          <DefinitionsSection definitions={belief.definitions} />

          {/* 12b. People on the Record: history, never weight (renders only
              when positions are on record). */}
          {(belief.peopleOnRecord?.length ?? 0) > 0 && (
            <>
              <hr className="border-gray-200" />
              <PeopleOnRecordSection people={belief.peopleOnRecord ?? []} />
            </>
          )}

          <hr className="border-gray-200" />

          {/* 13. What This Page Needs Right Now: the gaps, read off the tables above. */}
          <WhatThisPageNeedsSection gaps={gaps} />

          <hr className="border-gray-200" />

          {/* 14. What the numbers are made of (formerly the Scorecard): a readout
              of the top-scoring rows above, not a prose summary. It sits here so
              that no score or verdict is announced before the arguments. */}
          <ScorecardSection
            arguments={belief.arguments}
            totalPro={scores.totalPro}
            totalCon={scores.totalCon}
            bottomLine={belief.bottomLine ?? null}
            scoreMover={belief.scoreMover ?? null}
            falsifiabilityItems={belief.falsifiabilityItems ?? []}
            scores={scores}
          />

          <hr className="border-gray-200" />

          {/* 15. Contribute / footer: the add-a-row move, with speed bumps on
              high-stakes beliefs (steelman acknowledgment + principle check). */}
          <ContributeSection
            beliefId={belief.id}
            beliefSlug={belief.slug}
            highStakes={belief.highStakes ?? false}
            arguments={belief.arguments}
          />

          {/* 16. Related Topics: the category cluster, current page unlinked
              (renders only when siblings exist). */}
          <RelatedTopicsSection
            category={belief.category}
            siblings={belief.siblingBeliefs ?? []}
            currentBeliefId={belief.id}
          />
        </div>
      </div>
    </div>
  )
}
