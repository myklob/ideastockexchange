# Site audit, November 2026

The owner asked for a complete audit of the site against the PBWorks wiki (the exported pages in the owner's Drive,
`myclob_2026_03_08.1.zip`, are the authority) and the GitHub wiki, with every open to-do list brought up to date. The
owner made compliance with the page templates the first priority.

## What is here

| Folder | What it holds | Status |
|---|---|---|
| `templates/` | The built site against the Belief Template (PBWorks 21959883), the Topic Template (163299003) and the Belief Equivalency Score page (163582959), one matrix per template in the template's own order, each re-measured by a second reader; `sources/` holds the export text read | Complete and checked. Belief Template work items fixed and merged; Topic and Equivalency work items in progress |
| `pbworks/` | 154 PBWorks method pages in nine themes, each promise one row: Implemented, Partly, Not implemented, App only, Replaced, Refused by design; `export/` holds the export text each auditor read (PBWorks header lines with IP and email removed) | All 17 batches written; b1 to b7 second-read by a skeptic, rows marked (checked) or (corrected) |
| `wiki-coverage/` | 365 features of the repository against the 13 live GitHub wiki pages; `inv-summary.md` ends in a 33-item checklist of wiki pages to write or correct | Complete and critic-checked |
| `todo-recheck/` | Every open to-do list in the repository re-checked against the code | Complete and checked; applied to `docs/ISSUES_ROADMAP.md`, `docs/TAXONOMY_ROADMAP.md`, `FEATURES.md` |

## Headline findings

- **The GitHub wiki does not explain the repository.** Of 365 features, it explains 6 correctly, is outdated on 53,
  contradicts the code on 50 and never mentions 256. The worst contradictions: several pages say votes and fallacy flags
  move scores (on the published site neither ever does), and the wiki calls ReasonRank argument strength (on the site
  it measures reliance). The pages in `docs/wiki/` are corrected item by item from the checklist and published to the live wiki by
  `.github/workflows/wiki.yml` on every merge that changes them (the owner's go-ahead, 2026-11-28).
- **PBWorks promises, 1,056 rows across 17 batches:** 462 implemented, 282 partly, 115 not implemented, 124 replaced by
  another mechanism, 42 in the unpublished app only, 27 refused by design, 4 not determined. A skeptic re-checked 447 rows
  in batches b1 to b7 and corrected 140 of them, mostly because the five views and play money (`views.py`, `market.py`)
  landed after the first read. Seven of the 20 export-only pages in b9 are not in the export at all, and most b8 essay
  pages are blank templates in the export, so they promise little.
- **Templates.** Most of the gap between the Belief Template and the built pages is unwritten content, not missing code:
  a page omits a section with no rows and names it under "Not filled in yet" instead (rules doc line 26). The owner chose to keep it that way (2026-11-28):
  show only content that exists, and give every missing part a way to submit it, which the one-line Add links under
  that list already do. The code gaps that need no decision are fixed. What remains are owner decisions, listed at the end of each template report.

## Not yet done

- The row-by-row re-check of the October audit (`docs/WIKI_AUDIT.md`) did not run; `wiki-coverage/` covers the same
  ground by feature rather than by row, and the wiki pages themselves have been rewritten from it.
- Batches b8 and b9 were not second-read.

## Decisions for the owner

From the template reports and the to-do re-check: Dewey numbers; Independence Score and Criteria Type on criteria; supporting versus opposing
values or shared values ranked differently; retiring T1 to T4 on PBWorks; which equivalence rule is published and its
verdict bands; what Topic Importance shows; the Media sort order and the Evidence Ledger's score label on topic pages;
closing issue #8; and restoring or deleting `src/core/ai/main.py` and `services.py`.
