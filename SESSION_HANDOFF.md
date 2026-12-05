# Session handoff

Written 2026-11-28 and updated 2026-12-05 at the end of the audit session (branches `claude/gifted-edison-*`). Replace this file at the
end of each session rather than appending to it.

## Shipped and verified

- **Master builds again.** The merge of PR #266 kept both sides of two conflicts in `tools/static-site/render_site.py`
  and `predictions.py`, so `render_site.py` did not parse and `Publish site` failed from 2026-11-22. PR #275 combined
  them; run 100 published.
- **Belief pages follow the PBWorks Belief Template** wherever that takes no decision (PR #275): section order,
  spelled-out factor headers, a How to read this page box, a Contribute footer, a gap and a structural check when no
  criterion fails, four typed Interests fields, the template's prompts in the first-row forms, a Score column on
  Definitions, `method.html#criteria`, and an unfolded "Not filled in yet" list. No truth or confidence value moved on
  any of 7,123 pages; conformance passes; all 21 static-site test modules passed.
- **Intake answers a post it cannot read** on the issue itself (`intake.py` `tell_the_sender`, two tests).
- **The front page** (`index.html`) no longer claims five beliefs, and its method links resolve.
- **The audit** is in `docs/audit-2026-11/`; its README says what is complete and what is not.
- **To-do lists re-checked against the code:** `docs/ISSUES_ROADMAP.md`, `docs/TAXONOMY_ROADMAP.md`, `FEATURES.md`,
  `scripts/create-issues.sh`.
- **Topic and equivalence pages follow their PBWorks templates** (PR #303): five assumption bands, See: lines, a Media
  column in Direction, more rungs, folding ranked tables, criteria sorted by score; Similar Beliefs says "not argued
  yet" instead of printing 0.50, and equivalence pages show wording similarity and network overlap. No score moved on
  any of 7,141 pages; all 22 test modules passed.
- **The wiki is published from `docs/wiki/`** by `.github/workflows/wiki.yml` on every merge that changes it (the
  owner's go-ahead, 2026-11-28). It adds and updates pages and never deletes one. Every Priority 1 and 2 item of the
  wiki-coverage checklist is written, with Home naming every engine and the sidebar listing every reader page.
- **The PBWorks audit is complete:** all 17 batches, 1,056 rows, b1 to b7 second-read (`docs/audit-2026-11/pbworks/`).
- **Issue #252** is filed as the submitter's agree vote on the carbon-pricing reason it restates (PR #288).
- **Linkage pages** say an unargued link starts at 1, where the engine starts it (PR #290).

## Added 2026-11-21 and 22 (fact-check branch, merged 2026-11-28)

- **Every published row now has a verdict.** The 1,166 rows on the 49 newer beliefs were checked on Fable 5.2 with the
  `fact-checker` agent type in 216 batches of six: 811 confirmed against a source read, 322 opinion, 17 unverifiable and
  16 corrections, each filed as a sourced reason to disagree. `factcheck/judged.json` holds 4,322 verdicts; `batches.py`
  finds no row without one.
- **The small agent type is measured and adopted.** Its starting context is about 16,600 tokens, not 80,000. On the
  calibration batches that survived a full disk, Fable 5.2 caught 24 of 26 known corrections and flagged 0 of 155 settled
  rows; Opus caught 18 of 20 and flagged 2 of 141. The November two-pass method flagged 24 settled rows. Per agent it cost
  about 2.5 million input tokens on Opus and 5.4 million on Fable, so the saving is in false alarms (second looks not
  owed), not in the first check itself.
- **Counting what has happened** (`outcome.py`): a third reading printed beside the truth score once a prediction has a
  report of its outcome (`test.came-true` or `test.came-false`). Reviewed by three independent agents; their fixes are in.
  The House belief reads 0.50 by the truth score and 65% by this reading; the Senate belief 0.45 and 32%.
- **Senate results** reported by the AP, and South Carolina's certification of November 11, are filed as `news` findings.
  No other state had certified by November 21.
- **The full assertion audit passes:** all 2,613 assertions run across 830 tests.

## Not done

- Carry a fallacy accusation to near-duplicate claims (issue #8 step 4, `docs/ISSUES_ROADMAP.md` item 2), then close
  issue #8, whose other steps are done or replaced.
- Make the build's link check cover `_site/index.html` (`.github/workflows/pages.yml` copies it in after the check).
- Batches b8 and b9 of the PBWorks audit were not second-read, and the row-by-row re-check of `docs/WIKI_AUDIT.md` did
  not run (`docs/audit-2026-11/wiki-coverage/` covers the same ground by feature).
- Wiki checklist Priority 3 (maintainers, references, the unpublished app) in
  `docs/audit-2026-11/wiki-coverage/inv-summary.md`.
- Six placeholder `[[...]]` links in the generated `Template:-Media-Analysis.md` and `Template:-Stakeholder-Index.md`
  point at no wiki page; they come from the HTML templates.
- Seven topics have no cell rows of their own; certified 2026 election results are due through December; the Next.js
  Prisma seed was never audited for placeholder scores.

## Decisions for the owner

The owner-decision items at the end of each template report in `docs/audit-2026-11/templates/` (Dewey numbers,
Independence Score and Criteria Type, the values model, retiring T1 to T4 on PBWorks, which equivalence rule is
published and its verdict bands, what Topic Importance shows, the topic Media sort order and Evidence Ledger label).
`CLAUDE.md` lists no open decisions.
