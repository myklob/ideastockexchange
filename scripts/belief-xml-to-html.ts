/**
 * Render ISE Belief Page XML (src/core/schemas/ise-belief-page.schema.xsd)
 * into the canonical belief HTML, one belief_<slug>.html per page.
 *
 *   npx tsx scripts/belief-xml-to-html.ts <file-or-dir>... [--route] [--out DIR]
 *
 * Pages rendered together link to each other: a reason whose page is in the
 * set shows that page's statement and links to it; one whose page is not
 * shows its label as plain text. Integrity problems are printed and make the
 * exit status 1, but every page that parses is still rendered.
 */

import fs from 'fs'
import path from 'path'
import {
  BeliefPageXmlError,
  beliefPageToHtmlInput,
  checkBeliefPage,
  parseBeliefPageXml,
  pageSlug,
  type BeliefPage,
} from '@/lib/belief-page-xml'
import { renderBeliefHtml } from '@/lib/html-generator/belief-html'

function parseArgs(argv: string[]) {
  const outIdx = argv.indexOf('--out')
  const outDir = path.resolve(process.cwd(), outIdx >= 0 ? argv[outIdx + 1] : 'generated/belief-pages')
  const inputs = argv.filter((a, i) => !a.startsWith('--') && !(outIdx >= 0 && i === outIdx + 1))
  return { inputs, outDir, linkMode: argv.includes('--route') ? ('route' as const) : ('file' as const) }
}

function xmlFiles(input: string): string[] {
  if (!fs.statSync(input).isDirectory()) return [input]
  return fs
    .readdirSync(input)
    .filter((f) => f.endsWith('.xml'))
    .sort()
    .map((f) => path.join(input, f))
}

function main() {
  const { inputs, outDir, linkMode } = parseArgs(process.argv.slice(2))
  if (inputs.length === 0) {
    console.error('usage: belief-xml-to-html.ts <file-or-dir>... [--route] [--out DIR]')
    process.exit(2)
  }

  let failed = false
  const pages: BeliefPage[] = []
  for (const file of inputs.flatMap(xmlFiles)) {
    try {
      pages.push(parseBeliefPageXml(fs.readFileSync(file, 'utf8')))
    } catch (err) {
      if (!(err instanceof BeliefPageXmlError)) throw err
      console.error(`${file}: ${err.message}`)
      failed = true
    }
  }

  const statements = new Map(pages.map((p) => [p.id, p.statement]))
  fs.mkdirSync(outDir, { recursive: true })
  for (const page of pages) {
    for (const problem of checkBeliefPage(page)) {
      console.error(`${page.id}: ${problem.at}: ${problem.message}`)
      failed = true
    }
    const html = renderBeliefHtml(beliefPageToHtmlInput(page, { statements, linkMode }))
    fs.writeFileSync(path.join(outDir, `belief_${pageSlug(page.id)}.html`), html)
  }

  console.log(`Rendered ${pages.length} page(s) to ${outDir}`)
  process.exit(failed ? 1 : 0)
}

main()
