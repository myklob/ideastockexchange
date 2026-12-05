import { NextResponse } from 'next/server'
import { fetchTopicBySlug } from '@/features/topics/data/fetch-topics'
import {
  parseSortDir,
  parseTopicSortKey,
  sortTopicBeliefs,
} from '@/features/topics/lib/dimensions'

/**
 * GET /api/topics/[slug]
 *
 * One topic hub with its full belief set. Each belief carries its coordinates
 * on the three dimensions (direction / magnitude / abstraction) plus the
 * engine-computed score and evidence grounding.
 *
 * `direction` is the claim's position on the topic spectrum (-100..+100), null
 * when nobody has placed it. `score` is how well supported the claim is
 * (+100 supported, -100 refuted), null until the belief has an argument or a
 * piece of evidence; it is never a position.
 *
 * Query params:
 *   sortBy  — 'direction' | 'strength' | 'abstraction' | 'score' | 'grounding' ('magnitude' accepted as a legacy alias)
 *             (default 'score': best-supported first)
 *   sortDir — 'asc' | 'desc' (default: the dimension's natural reading order)
 *   Rows with a null value on the sorted axis come last in either order.
 */
export async function GET(
  request: Request,
  { params }: { params: Promise<{ slug: string }> },
) {
  const { slug } = await params
  const topic = await fetchTopicBySlug(slug)
  if (!topic) {
    return NextResponse.json({ error: 'Topic not found' }, { status: 404 })
  }

  const sp = new URL(request.url).searchParams
  const sortBy = parseTopicSortKey(sp.get('sortBy'))
  const sortDir = parseSortDir(sp.get('sortDir'))

  const beliefs = sortTopicBeliefs(topic.beliefs, sortBy, sortDir)

  return NextResponse.json({
    topic: {
      id: topic.id,
      slug: topic.slug,
      title: topic.title,
      question: topic.question,
      description: topic.description,
      parent_topics: topic.parents,
      child_topics: topic.children,
      debate_topic_slug: topic.debateTopicSlug,
    },
    sort: { by: sortBy, dir: sortDir ?? 'natural' },
    beliefs: beliefs.map(b => ({
      belief_id: b.id,
      slug: b.slug,
      statement: b.statement,
      direction: b.direction,
      magnitude: b.claimStrength,
      abstraction: b.specificity,
      score: b.score,
      grounding: b.groundingScore,
    })),
    grouped_duplicates: topic.similarPairs.map(p => ({
      from_slug: p.fromSlug,
      to_slug: p.toSlug,
      equivalency_score: p.equivalencyScore,
    })),
  })
}
