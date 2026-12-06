import type { Metadata } from 'next'
import Link from 'next/link'
import {
  fetchAllMedia,
  computeEpistemicImpact,
  resolveMediaTruth,
  formatReach,
  formatEpistemicImpact,
  formatSignedScore,
  getMediaTypeLabel,
  getMediaTypeEmoji,
} from '@/features/media/fetch-media'


export const dynamic = 'force-dynamic'
function scoreColor(score: number): string {
  if (score >= 0.7) return 'text-green-700'
  if (score >= 0.4) return 'text-orange-600'
  return 'text-red-700'
}

/** Signed -1..+1 scale: positive green, balanced orange, negative red. */
function signedScoreColor(score: number): string {
  if (score >= 0.2) return 'text-green-700'
  if (score > -0.2) return 'text-orange-600'
  return 'text-red-700'
}

export const metadata: Metadata = {
  title: 'Media Index — Idea Stock Exchange',
  description: 'Books, films and songs ranked by how well their claims hold up.',
}

export default async function MediaIndexPage() {
  const allMedia = await fetchAllMedia()

  // Signed Media Truth Score and epistemic impact per work, best impact first.
  const byEpistemicImpact = allMedia
    .map(media => ({
      media,
      truth: resolveMediaTruth(media),
      impact: computeEpistemicImpact(media),
    }))
    .sort((a, b) => b.impact - a.impact)

  // Group by media type for summary counts
  const typeCounts = allMedia.reduce<Record<string, number>>((acc, m) => {
    acc[m.mediaType] = (acc[m.mediaType] || 0) + 1
    return acc
  }, {})

  // Group by category
  const categoryMap = allMedia.reduce<Record<string, typeof allMedia>>((acc, m) => {
    const cat = m.belief.category || 'Uncategorized'
    if (!acc[cat]) acc[cat] = []
    acc[cat].push(m)
    return acc
  }, {})

  return (
    <div className="min-h-screen bg-white">
      {/* Navigation */}
      <nav className="bg-white border-b border-[var(--border)]">
        <div className="max-w-[960px] mx-auto px-4 py-3 flex items-center gap-3">
          <Link href="/" className="text-lg font-bold text-[var(--foreground)]">ISE</Link>
          <span className="text-[var(--muted-foreground)]">/</span>
          <span className="text-sm text-[var(--muted-foreground)]">Media Index</span>
        </div>
      </nav>

      <main className="max-w-[960px] mx-auto px-4 py-8">
        <h1 className="text-2xl font-bold text-[var(--foreground)] mb-4 leading-tight">
          Media Index: Best Books, Movies, Songs, and More by Topic
        </h1>

        {/* Rationale callout */}
        <div className="bg-blue-50 border border-blue-200 border-l-4 border-l-blue-600 p-4 mb-6 text-sm">
          <strong>Why track media per belief?</strong> Every belief is shaped by the media that reaches people
          &mdash; books, movies, songs, scientific papers, images, and more. ISE identifies which media currently
          carry the most weight for each belief, measures their <em>epistemic impact</em> (Truth Score &times; Reach),
          and helps you find the best content for and against any idea.{' '}
          <Link href="/media/why-pro-con-media" className="text-[var(--accent)] hover:underline">
            Read the full rationale &rarr;
          </Link>
        </div>

        {/* Media type summary */}
        <section className="mb-8">
          <h2 className="text-xl font-bold text-[var(--foreground)] flex items-center gap-2 mb-3">
            <span>&#x1F3AC;</span> Media Types at a Glance
          </h2>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {Object.entries(typeCounts).sort((a, b) => b[1] - a[1]).map(([type, count]) => (
              <div key={type} className="bg-gray-50 border border-gray-200 rounded p-3 text-center">
                <div className="text-2xl">{getMediaTypeEmoji(type)}</div>
                <div className="text-sm font-semibold">{getMediaTypeLabel(type)}s</div>
                <div className="text-lg font-bold text-[var(--foreground)]">{count}</div>
              </div>
            ))}
          </div>
        </section>

        <hr className="border-gray-200 mb-8" />

        {/* Top media by epistemic impact */}
        <section className="mb-8">
          <h2 className="text-xl font-bold text-[var(--foreground)] flex items-center gap-2 mb-2">
            <span>&#x1F4CA;</span> Top Media by Epistemic Impact
          </h2>
          <p className="text-sm text-[var(--muted-foreground)] mb-4">
            Epistemic Impact ={' '}
            <Link href="/algorithms/media-truth-score" className="text-[var(--accent)] hover:underline">
              Media Truth Score
            </Link>{' '}
            &times; Reach — signed, so wrong-and-viral shows up as a large negative number. Truth is
            the centrality-weighted average of the work&apos;s extracted claims; works with no claims
            yet sit at their genre prior (marked *).
          </p>

          {byEpistemicImpact.length === 0 ? (
            <p className="text-sm text-[var(--muted-foreground)] italic">No media resources tracked yet.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse border border-gray-300 text-sm">
                <thead>
                  <tr className="bg-gray-100">
                    <th className="px-3 py-2 text-left font-semibold border border-gray-300">#</th>
                    <th className="px-3 py-2 text-left font-semibold border border-gray-300">Title</th>
                    <th className="px-3 py-2 text-center font-semibold border border-gray-300">Type</th>
                    <th className="px-3 py-2 text-left font-semibold border border-gray-300">Related Belief</th>
                    <th className="px-3 py-2 text-center font-semibold border border-gray-300">Side</th>
                    <th className="px-3 py-2 text-center font-semibold border border-gray-300">Quality</th>
                    <th className="px-3 py-2 text-center font-semibold border border-gray-300">Truth</th>
                    <th className="px-3 py-2 text-center font-semibold border border-gray-300">Reach</th>
                    <th className="px-3 py-2 text-center font-semibold border border-gray-300">Epistemic Impact</th>
                    <th className="px-3 py-2 text-center font-semibold border border-gray-300">Directness</th>
                  </tr>
                </thead>
                <tbody>
                  {byEpistemicImpact.map(({ media: m, truth, impact }, i) => (
                    <tr key={m.id} className={i % 2 === 1 ? 'bg-gray-50' : ''}>
                      <td className="px-3 py-2 border border-gray-300">{i + 1}</td>
                      <td className="px-3 py-2 border border-gray-300">
                        <Link href={`/media/${m.id}`} className="text-[var(--accent)] hover:underline font-medium">
                          {m.title}
                        </Link>
                        {m.author && <span className="text-[var(--muted-foreground)] text-xs block">by {m.author}</span>}
                      </td>
                      <td className="px-3 py-2 border border-gray-300 text-center">
                        {getMediaTypeEmoji(m.mediaType)} {getMediaTypeLabel(m.mediaType)}
                      </td>
                      <td className="px-3 py-2 border border-gray-300">
                        <Link href={`/beliefs/${m.belief.slug}`} className="text-[var(--accent)] hover:underline text-xs">
                          {m.belief.statement}
                        </Link>
                      </td>
                      <td className="px-3 py-2 border border-gray-300 text-center">
                        {m.side === 'supporting' ? (
                          <span className="text-green-700">&#x2705;</span>
                        ) : (
                          <span className="text-red-700">&#x274C;</span>
                        )}
                      </td>
                      <td className={`px-3 py-2 border border-gray-300 text-center font-semibold ${scoreColor(m.qualityScore)}`}>
                        {m.qualityScore.toFixed(2)}
                      </td>
                      <td
                        className={`px-3 py-2 border border-gray-300 text-center font-semibold ${signedScoreColor(truth.score)}`}
                        title={
                          truth.basis === 'claims'
                            ? `Centrality-weighted average of ${truth.scoredClaimCount} scored claim(s)`
                            : 'Genre prior — no claims extracted yet'
                        }
                      >
                        {formatSignedScore(truth.score)}
                        {truth.basis === 'genre-prior' && '*'}
                      </td>
                      <td className="px-3 py-2 border border-gray-300 text-center">
                        {formatReach(m.reach)}
                      </td>
                      <td className={`px-3 py-2 border border-gray-300 text-center font-semibold ${signedScoreColor(truth.score)}`}>
                        {formatEpistemicImpact(impact)}
                      </td>
                      <td className="px-3 py-2 border border-gray-300 text-center">
                        {m.directnessOfAdvocacy}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <hr className="border-gray-200 mb-8" />

        {/* Media by category */}
        <section className="mb-8">
          <h2 className="text-xl font-bold text-[var(--foreground)] flex items-center gap-2 mb-3">
            <span>&#x1F4DA;</span> Media by Category
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full border-collapse border border-gray-300 text-sm">
              <thead>
                <tr className="bg-blue-50">
                  <th className="px-3 py-2 text-left font-semibold border border-gray-300">Category</th>
                  <th className="px-3 py-2 text-center font-semibold border border-gray-300">Total Media</th>
                  <th className="px-3 py-2 text-center font-semibold border border-gray-300">Beliefs Covered</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(categoryMap).sort((a, b) => b[1].length - a[1].length).map(([cat, items]) => {
                  const uniqueBeliefs = new Set(items.map(m => m.belief.id))
                  return (
                    <tr key={cat}>
                      <td className="px-3 py-2 border border-gray-300 font-medium">{cat}</td>
                      <td className="px-3 py-2 border border-gray-300 text-center">{items.length}</td>
                      <td className="px-3 py-2 border border-gray-300 text-center">{uniqueBeliefs.size}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </section>

        <hr className="border-gray-200 mb-8" />

        {/* Related pages */}
        <div className="bg-blue-50 border-l-4 border-blue-600 px-4 py-4 rounded-r text-sm">
          <p className="font-bold mb-2">Related pages:</p>
          <ul className="list-disc list-inside space-y-1">
            <li><Link href="/media/why-pro-con-media" className="text-[var(--accent)] hover:underline">Why We Track Pro/Con Media Per Belief</Link></li>
            <li><Link href="/beliefs" className="text-[var(--accent)] hover:underline">All Beliefs</Link></li>
          </ul>
        </div>
      </main>
    </div>
  )
}
