# Session handoff

Written 2026-11-28 at the end of the audit session on branch `claude/gifted-edison-nii1je`. Replace this file at the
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
- **Wiki drafts corrected** in `docs/wiki/`: Votes Are Shown, Never Scored (new), Truth Score, Quantifying Reason,
  Argument Scores from Sub-Argument Scores, both ReasonRank pages, EVS, both linkage pages. Nothing is pushed to the live
  wiki; publishing is a copy of `docs/wiki/*.md` into a clone of the wiki repository and a push, which is the owner's call.

## In flight when this was written

Two branches off master, each to be merged by its own PR once its checks pass:

- `claude/gifted-edison-topic-nii1je`: the Topic Template and Belief Equivalency Score work items from
  `docs/audit-2026-11/templates/`.
- `claude/gifted-edison-wiki1-nii1je`: nine more wiki drafts (confidence, equivalency, redundancy, media, conflict
  resolution, interests, costs and benefits, Electronic Democracy, data and downloads, a site tour, every ranked list).

If either branch has no PR, its work did not finish: check it out, review the uncommitted state, and finish it.

## Not done

- PBWorks batches b8 (vision essays, pages 2 to 14) and b9 (20 method pages only the export holds), and the
  adversarial second read of batches b1 to b7.
- Wiki checklist items: Reading a Belief Page, Predictions, Taking Part, The Reason Outline, What a Post Can Be, How
  Rows Are Fact-Checked, Topic Pages, Guarantees and Conformance, then Home and the sidebar list in
  `tools/wiki_templates.py` (`WIKI_PAGES`), which names the explanation pages the sidebar carries.
- Carry a fallacy accusation to near-duplicate claims (issue #8 step 4, `docs/ISSUES_ROADMAP.md` item 2).
- Make the build's link check cover `_site/index.html` (`.github/workflows/pages.yml` copies it in after the check).
- Still open from the previous handoff: 1,166 published rows without a fact-check verdict (`factcheck/batches.py`); the
  `fact-checker` agent type is unmeasured; seven topics have no cell rows of their own; certified 2026 election results
  are due through December; the Next.js Prisma seed was never audited for placeholder scores.

## Decisions for the owner

The template reports' owner-decision items (listed in `docs/audit-2026-11/README.md`), issue #252's belief, closing issue
#8, and the six open decisions in `CLAUDE.md`, none of which moved.
