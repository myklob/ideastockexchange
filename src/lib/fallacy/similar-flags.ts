// Automated fallacy flags by resemblance: an argument that restates one the
// community has already flagged probably shares its flaw. Following the
// owner's rule that software may flag but never decide, a flag here is an
// invitation to file a structured claim. It is not a claim, it carries no
// votes, and it moves no score.
//
// Claims the community REJECTED are excluded: they are settled evidence that
// the pattern is not fallacious, and resurfacing them would let a failed
// accusation spread by resemblance.

import {
  textSimilarity,
  similarityBand,
  RESTATEMENT_SPEEDBUMP_THRESHOLD,
  type SimilarityBand,
} from '@/lib/agent-ingest/similarity'

export interface FlaggedArgument {
  argumentId: number
  text: string
  claimId: number
  fallacyType: string
  status: string
}

export interface SimilarFallacyFlag {
  fallacyType: string
  sourceArgumentId: number
  sourceClaimId: number
  sourceStatus: string
  similarity: number
  band: SimilarityBand
}

/** The restatement threshold: at this overlap the posting flow already treats
 *  two statements as the same point, so a flaw in one is presumptively in both. */
export const SIMILAR_FALLACY_THRESHOLD = RESTATEMENT_SPEEDBUMP_THRESHOLD

/**
 * Flags for one target argument, at most one per fallacy type (the most
 * similar source wins), most similar first. Types the target already has a
 * claim for are skipped: that accusation is already being argued.
 */
export function similarFallacyFlags(
  target: { argumentId: number; text: string; existingFallacyTypes?: string[] },
  flagged: FlaggedArgument[],
  threshold: number = SIMILAR_FALLACY_THRESHOLD,
): SimilarFallacyFlag[] {
  const alreadyClaimed = new Set(target.existingFallacyTypes ?? [])
  const best = new Map<string, SimilarFallacyFlag>()

  for (const source of flagged) {
    if (source.argumentId === target.argumentId) continue
    if (source.status === 'rejected') continue
    if (alreadyClaimed.has(source.fallacyType)) continue

    const similarity = Math.round(textSimilarity(target.text, source.text) * 10000) / 10000
    if (similarity < threshold) continue

    const current = best.get(source.fallacyType)
    if (!current || similarity > current.similarity) {
      best.set(source.fallacyType, {
        fallacyType: source.fallacyType,
        sourceArgumentId: source.argumentId,
        sourceClaimId: source.claimId,
        sourceStatus: source.status,
        similarity,
        band: similarityBand(similarity),
      })
    }
  }

  return [...best.values()].sort((a, b) => b.similarity - a.similarity)
}
