# Site audit, November 2026

The owner asked for a complete audit of the site against the PBWorks wiki (the exported pages in the owner's Drive,
`myclob_2026_03_08.1.zip`, are the authority) and the GitHub wiki, with every open to-do list brought up to date. The
owner made compliance with the page templates the first priority.

## What is here

| Folder | What it holds | Status |
|---|---|---|
| `templates/` | The built site against the Belief Template (PBWorks 21959883), the Topic Template (163299003) and the Belief Equivalency Score page (163582959), one matrix per template in the template's own order, each re-measured by a second reader; `sources/` holds the export text read | Complete and checked. Belief Template work items fixed and merged; Topic and Equivalency work items in progress |
| `pbworks/` | 154 PBWorks method pages in nine themes, each promise one row: Implemented, Partly, Not implemented, App only, Replaced, Refused by design; `export/` holds the export text each auditor read | 13 of 17 batches written; not yet second-read (see below) |
| `wiki-coverage/` | 365 features of the repository against the 13 live GitHub wiki pages; `inv-summary.md` ends in a 33-item checklist of wiki pages to write or correct | Complete and critic-checked |
| `todo-recheck/` | Every open to-do list in the repository re-checked against the code | Complete and checked; applied to `docs/ISSUES_ROADMAP.md`, `docs/TAXONOMY_ROADMAP.md`, `FEATURES.md` |

## Headline findings

- **The GitHub wiki does not explain the repository.** Of 365 features, it explains 6 correctly, is outdated on 53,
  contradicts the code on 50 and never mentions 256. The worst contradictions: several pages say votes and fallacy flags
  move scores (on the published site neither ever does), and the wiki calls ReasonRank argument strength (on the site
  it measures reliance). The drafts in `docs/wiki/` are being corrected item by item from the checklist; nothing has
  been pushed to the live wiki.
- **PBWorks promises, 901 rows across 13 batches:** 408 implemented, 227 partly, 106 not implemented, 103 replaced by
  another mechanism, 33 in the unpublished app only, 21 refused by design, 3 not determined. These counts are one
  auditor's reading per batch; the adversarial second read hit a usage limit before it ran.
- **Templates.** Most of the gap between the Belief Template and the built pages is unwritten content, not missing code:
  a page omits a section with no rows and names it under "Not filled in yet" instead (rules doc line 26). The code gaps
  that need no decision are fixed. What remains are owner decisions, listed at the end of each template report.

## Not yet done

- PBWorks batches b8 (vision essays, pages 2 to 14) and b9 (20 method pages the live crawl could not load) were not
  audited, and the second read of b1 to b7 did not run.
- The re-check of the October audit (`docs/WIKI_AUDIT.md`) row by row did not run; `wiki-coverage/` covers the same
  ground by feature rather than by row.
- Wiki checklist items not yet drafted: Reading a Belief Page, Predictions, Taking Part, The Reason Outline, What a Post
  Can Be, How Rows Are Fact-Checked, Topic Pages, Guarantees and Conformance, and the Home page and sidebar entries that
  link them (Priority 2 and 3 of the checklist).

## Decisions for the owner

From the template reports and the to-do re-check: whether belief pages show empty template tables or keep naming them
under "Not filled in yet"; Dewey numbers; Independence Score and Criteria Type on criteria; supporting versus opposing
values or shared values ranked differently; retiring T1 to T4 on PBWorks; which equivalence rule is published and its
verdict bands; what Topic Importance shows; the Media sort order and the Evidence Ledger's score label on topic pages;
which belief issue #252 belongs on; closing issue #8; and restoring or deleting `src/core/ai/main.py` and `services.py`.
