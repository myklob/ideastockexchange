# Session handoff

Written 2026-11-28 and updated 2026-12-06 at the end of the audit session (branches `claude/gifted-edison-*`). Replace this file at the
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

## Closed on 2026-12-06

Every item the audit left open is closed:

- **Owner decisions, decided from the project's goals** and recorded in each template report and in
  `docs/BELIEF_PAGE_RULES.md`:
  - The argued equivalence page stays the published score, with the PBWorks scorecard printed beside it for
    comparison. The verdict bands are the PBWorks 90/75/50 (`EQUIV_BANDS`).
  - Topic Importance is computed from the interests of the beliefs beneath it.
  - Every topic carries a Dewey number, printed on topic and belief pages.
  - The rules doc wins on criteria columns, the values model, the T1 to T4 tiers, topic media order and the ladder's
    place.
- **Fallacy flags carry to near-duplicate claims** as a question that moves no score (issue #8 step 4).
- **The front page's links are checked in CI** (`tools/check_front_page.py`).
- **Every PBWorks batch is second-read**, and every item of the wiki-coverage checklist is written and published.
- **Generated template placeholders** no longer render as broken wiki links.

Not defects, so not owed:
- Seven topics fill their cells from the beliefs beneath them, by design.
- Certified 2026 election tallies can be added as `record` findings as they publish. The called results are already
  filed.
- Seed scripts never write scores (`CLAUDE.md`).

`CLAUDE.md` lists no open decisions.
