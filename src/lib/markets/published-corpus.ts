/**
 * The published site's tables, read for settlement. One-way like everything in the market layer: this reads
 * the site's exports and nothing here writes anywhere the site reads.
 *
 * Two files from the same build: data/ise.json (the pages and edges the engine scores) and
 * data/pages_index.json (each page's key and the truth the site itself computed). The second is how a
 * contract's page key becomes a page id, and it is also the check on the port: if the page engine does not
 * reproduce the number the site published, the snapshot is refused rather than settled on a number nobody
 * can see on the site.
 */

import { extractPageArchive, PageModel, type PageArchive, type PageCorpus } from './page-engine'

export const DEFAULT_PUBLISHED_DATA_URL = 'https://myklob.github.io/ideastockexchange/beliefs/data/'
const CACHE_MS = 10 * 60 * 1000
/** pages_index.json prints six decimals. */
const INDEX_TOLERANCE = 1e-6

interface IndexRow {
  id: number
  key: string
  kind: string
  text?: string | null
  truth: number | null
}

export interface PublishedCorpus {
  corpus: PageCorpus
  model: PageModel
  index: Map<string, IndexRow>
  builtFrom: string | null
  builtOn: string | null
  url: string
}

export interface PageArchiveWithSource extends PageArchive {
  source: { url: string; builtFrom: string | null; builtOn: string | null }
}

export class PublishedCorpusError extends Error {}

export function publishedDataUrl(): string {
  const url = process.env.ISE_PUBLISHED_DATA_URL || DEFAULT_PUBLISHED_DATA_URL
  return url.endsWith('/') ? url : `${url}/`
}

async function fetchJson(url: string): Promise<unknown> {
  const res = await fetch(url, { cache: 'no-store' })
  if (!res.ok) throw new PublishedCorpusError(`${url}: HTTP ${res.status}`)
  return res.json()
}

/** Build the corpus from the two parsed files, refusing a pair that did not come from one build. */
export function assemblePublishedCorpus(ise: unknown, pagesIndex: unknown, url = publishedDataUrl()): PublishedCorpus {
  const corpus = ise as PageCorpus
  const idx = pagesIndex as { built_from?: string; built_on?: string; pages?: IndexRow[] }
  if (!Array.isArray(corpus?.pages) || !Array.isArray(corpus?.edges) || !Array.isArray(idx?.pages)) {
    throw new PublishedCorpusError('published data is not in the expected shape')
  }
  const byId = new Map(corpus.pages.map(p => [p.id, p]))
  if (byId.size !== idx.pages.length) {
    throw new PublishedCorpusError(
      `ise.json has ${byId.size} pages and pages_index.json ${idx.pages.length}: the two files are from different builds`,
    )
  }
  const index = new Map<string, IndexRow>()
  for (const row of idx.pages) {
    const page = byId.get(row.id)
    // Formula-built pages (linkage, importance and the like) carry no text in the tables; the index prints
    // the question built for them, so only pages with their own words are compared word for word.
    const textDiffers = page && page.text != null && page.text !== (row.text ?? null)
    if (!page || page.kind !== row.kind || textDiffers) {
      throw new PublishedCorpusError(`page ${row.key} differs between ise.json and pages_index.json`)
    }
    index.set(row.key, row)
  }
  return {
    corpus,
    model: new PageModel(corpus),
    index,
    builtFrom: idx.built_from ?? null,
    builtOn: idx.built_on ?? null,
    url,
  }
}

let cached: { at: number; data: PublishedCorpus } | null = null

export async function loadPublishedCorpus(opts: { fresh?: boolean } = {}): Promise<PublishedCorpus> {
  if (!opts.fresh && cached && Date.now() - cached.at < CACHE_MS) return cached.data
  const url = publishedDataUrl()
  const [ise, pagesIndex] = await Promise.all([fetchJson(`${url}ise.json`), fetchJson(`${url}pages_index.json`)])
  const data = assemblePublishedCorpus(ise, pagesIndex, url)
  cached = { at: Date.now(), data }
  return data
}

/** Where a page is read on the site: its data folder's sibling p/<key>.html. */
export function publishedPageUrl(pageKey: string): string {
  return new URL(`../p/${encodeURIComponent(pageKey)}.html`, publishedDataUrl()).toString()
}

/** The corpus if one was loaded in the last ten minutes, else null. Never fetches. */
export function cachedPublishedCorpus(): PublishedCorpus | null {
  return cached && Date.now() - cached.at < CACHE_MS ? cached.data : null
}

export function pageStatement(pub: PublishedCorpus, pageKey: string): string | null {
  return rowFor(pub, pageKey).text ?? null
}

function rowFor(pub: PublishedCorpus, pageKey: string): IndexRow {
  const row = pub.index.get(pageKey)
  if (!row) throw new PublishedCorpusError(`no page "${pageKey}" on the published site`)
  return row
}

export function isBeliefPage(pub: PublishedCorpus, pageKey: string): boolean {
  return pub.index.get(pageKey)?.kind === 'belief'
}

/** The page engine's live score for a published page. Display only; settlement goes through pageSnapshot. */
export function livePageScore(pub: PublishedCorpus, pageKey: string): number {
  return pub.model.truth(rowFor(pub, pageKey).id)
}

/**
 * The archive and score a snapshot stores. Refuses when the engine and the site disagree: that means the
 * site's rules changed without this port, which is an unannounced algorithm change, and settlement waits.
 */
export function pageSnapshot(pub: PublishedCorpus, pageKey: string): { truthScore: number; archive: PageArchiveWithSource } {
  const row = rowFor(pub, pageKey)
  const truthScore = pub.model.truth(row.id)
  if (typeof row.truth === 'number' && Math.abs(truthScore - row.truth) > INDEX_TOLERANCE) {
    throw new PublishedCorpusError(
      `page engine reads ${truthScore} for "${pageKey}" but the site published ${row.truth}; ` +
        'the site rules and the port have drifted, so this page is not snapshotted',
    )
  }
  const archive = {
    ...extractPageArchive(pub.corpus, row.id, pageKey),
    source: { url: pub.url, builtFrom: pub.builtFrom, builtOn: pub.builtOn },
  }
  return { truthScore, archive }
}
