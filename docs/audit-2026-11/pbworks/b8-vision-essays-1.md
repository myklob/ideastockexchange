# Batch b8-vision-essays, part 1

Static site checked against the fresh build at `SCRATCH/site/` and `tools/static-site/` source; Next.js checked under
`src/`. Exports saved under `SCRATCH/export/b8-vision-essays/`. Several of these "essays" are not essays in the
export: page 01 and page 03 are filled or half-filled Belief Templates, page 02 is the blank Topic Template. For
template sections, the row-by-row audit is already in `SCRATCH/out/tpl-belief-template.md` and
`SCRATCH/out/tpl-topic_template.md`; this file keeps the rows that say what the system does, plus whether the
page's own content reached the published site.

## Use data to drive collaborative and effective solutions, regardless of their ideological source

Source: PBWorks export, Drive file 1tGWyyBJ6oKfc4LUS90yTMhF5-mSZqaDH (2026-03-12T03:30:01Z). Last edited: export header time=1772921961 (2026-03-07), by Mike.

The export is a filled Belief Template headed "From Evidence to Action: How the Idea Stock Exchange Transforms Public
Debate". It is filed on the static site as `p/public-policy-driven-data.html` ("Public policy should be driven by data
and measurable outcomes rather than by ideology"), a draft.

| # | What the page promises | Status | Where | What the site actually does |
|---|---|---|---|---|
| 1 | "Each reason is a belief with its own page. Scoring is recursive based on truth, linkage, and importance" | Implemented | `tools/static-site/render_site.py:847`; `score_reference.py`; `p/public-policy-driven-data.html` | Every reason links to its own claim page and the row scores sign x (2 x Truth - 1) x Conf x Link x Imp x Uniq, with every column printed. |
| 2 | The page's five reasons to agree and five to disagree | Implemented | `content/edges.csv` (page `public-policy-driven-data`, 10 argument rows) | All ten are filed, reworded as atomic claims, five a side. |
| 3 | Typed row scores ("Argument Score 90", "Linkage 92%", "Impact Critical") | Refused by design | `docs/BELIEF_PAGE_RULES.md` Rule 6; `CLAUDE.md` "blank scores until real"; `p/public-policy-driven-data.html` | The site computes every number; with nothing argued beneath them all ten rows read Truth 0.50, Link 1.00, Imp 0.50, score +0.00. Typed numbers are not carried. |
| 4 | "Transparent, evidence-scored arguments ... every argument is traceable to its evidence base, and the quality of that base is publicly visible ... it makes it auditable" | Implemented | `render_site.py:847`, 654 (`What Would Change the Answer`), 1114 (`What the numbers are made of`); `SCRATCH/site/method.html`; `data/ise.sqlite`, `data/ise.json` | Each row's factors are printed so it can be multiplied out; the method page states every rule, and the full tables are exported so anyone can recompute. |
| 5 | "All evidence is evaluated for its truth, quality and relevance" and each finding carries a tier ("Type T1", "T1/T2") | Partly implemented | `tools/static-site/evidence.py:79-98` (18 source types); `render_site.py:867`; `content/pages.csv` | The ledger has Truth, Linkage and a "Starts at" set by source type. But none of this belief's five filed findings has an `etype`, so all start at 0.50 and contribute nothing; the export's T1 labels were dropped on filing. |
| 6 | "Evidence quality tiers (T1-T4) should determine how much weight different sources receive" | App only | `evidence.py:79-98`; app `src/core/scoring/scoring-engine.ts:108-114` (T0 0.05, T1 1.0, T2 0.75, T3 0.5, T4 0.25) | The static site weights by 18 named source types (statistics 0.90 down to artifact 0.10), not four tiers; the app weights T1 to T4 at 1.0, 0.75, 0.5, 0.25 (T0 retracted 0.05), which is the four-tier design. |
| 7 | "Topic IDs: Dewey: 320.6" | App only | `src/app/beliefs/[slug]/page.tsx:129-147`; searched `dewey` in `tools/static-site/*.py` (none) | The app's metadata line carries a typed Dewey number; the static site has no Dewey field. |
| 8 | "Belief Positivity Towards Topic: +70%" | Partly implemented | `content/pages.csv` (`positivity` 70); `render_site.py:726` | The value is filed but printed only when the topic has sides; topic `evidence-and-process` has no `axis`, so +70 shows nowhere. |
| 9 | One Objective Criterion, "Pre-registration of success metrics before policy implementation ... Directly testable and binary", with a score of 95 | Not implemented | `content/edges.csv` (no `criterion` row for this page); `p/public-policy-driven-data.html` "Still needs: objective criteria" | The criterion was not filed (it appears only as a compromise row), so the page lists Objective Criteria as missing. |
| 10 | Core Values Conflict: supporters, opponents, shared and conflicting interests | Partly implemented | `content/edges.csv` (12 `interest`, 4 `shared_interest` rows) | Supporters, opponents and all four shared interests are filed (opponents reworded and extended). The four "Conflicting Interests" are not filed as rows. |
| 11 | Conflict Resolution Framework: required to accept / reject, potential benefits and costs with magnitudes, compromise, obstacles, biases | Partly implemented | `content/edges.csv` (3 `compromise` rows, no `cost`/`benefit`, assumption, obstacle or bias rows); page "What Acting On This Would Cost and Gain: no costs or benefits priced yet" | Three compromise rows are filed. The five benefits with magnitudes, the accept/reject assumptions, obstacles and biases are not, so the page counts as a draft. |
| 12 | Media Resources: nine books with ISBNs, three organizations, two podcasts, one film, both sides | Not implemented | `content/edges.csv` (no media rows for this page); page "Media Resources: no books, studies or films weighed" | None of the listed works is attached to this belief. |
| 13 | General to Specific (upstream and downstream beliefs) and Similar Beliefs (more extreme and more moderate versions) | Not implemented | page "Not filled in yet": "General to Specific not linked", "Similar Beliefs no more extreme or more moderate wording ... linked" | The export's 13 upstream/downstream beliefs and five extreme/moderate versions are not filed. The site has both sections and prints them empty-with-reason. |
| 14 | Disclose that "ISE and similar platforms have structural interest in promoting evidence-based norms" | Implemented | `content/edges.csv` interest row "Organizations like the Idea Stock Exchange need evidence-based norms to be adopted" | Filed as a supporter interest on the page. |

Drift: the live page (crawl 01) is a different, longer essay ("USE DATA TO DRIVE SOLUTIONS. We should care more about
solving problems than being right") under Requirements for a Healthy Democracy; the export replaced it with this
belief page. Not audited.

To do (only for rows that are not Implemented or Refused by design):
- [ ] **File the export's source types for this belief's findings** (rows 5, 6; work). Give the five evidence rows an `etype` (NICE and What Works Clearinghouse as `statistics` or `record`, RAND as `observational`, Cochrane and Campbell as `meta`) with `erq`/`erp` where the sources say, so they stop starting at 0.50; touches `tools/static-site/content/pages.csv`, then `sync_content.py --to-workbook` and `--check`.
- [ ] **File the remaining sections from the export** (rows 9-13; work). Add the pre-registration criterion as a `criterion` row, the five benefits as `benefit` rows (magnitudes as given), the conflicting interests, the 14 media works, and the upstream, downstream, extreme and moderate beliefs as rows of `content/edges.csv`; this would move the page toward `publish.CORE_BAR`.
- [ ] **Decide whether typed positivity prints on a topic with no sides** (row 8; work). Either give `evidence-and-process` an axis or accept that +70 stays unprinted; `render_site.py:726`, `content/topics.csv`.
- [ ] **Add a Dewey field to the static site or drop it from the template** (row 7; owner decision). The app carries it, the published site does not; choosing whether topic IDs are part of the page is a choice between two designs.
