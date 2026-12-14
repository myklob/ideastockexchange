# Session handoff

Written 2026-12-14 at the end of the "do everything you can to improve the site" session (branch
`claude/upbeat-knuth-4wifzo`). Replace this file at the end of each session rather than appending to it.

## Shipped and verified

- **A page carries a link under each table, not a form.** A hidden form under every table was half of all the HTML
  on the site. The forms are now written once, to `data/forms.html`, and `contribute.js` builds a link's form the
  first time the link is used. The built site went from 667 MB to 451 MB, with four more beliefs finished in between.
  Checked in a browser at 1280 and 390 pixels: a link builds and opens its form filled in for the page, table and
  side; the duplicate check answers as before; a link to `#add-...` opens the form; with scripts off the link goes to
  GitHub's issue form with page, section and side filled in. `CLAUDE.md` and the static-site README say how it works.
- **Four draft beliefs are complete** (95 complete of 246, 151 drafts): energy research, congressional term limits,
  data-driven policy, ranked-choice voting. Each gained three objective criteria, three benefits, three costs, and a
  hook, question and ask. Every figure with an address was read back against its source before filing.
- **Small confirmed fixes from the audit:** a page name cut for the tab or the trail ends at a word (`Corpus.short`);
  the fold under a ranked table reads "All shown. Show fewer" once opened; Investing, Betting and Predictions say that
  their links open a form on GitHub and that an account is a GitHub login, and those links open a new tab; a vote
  thumb opens its GitHub form in a new tab (set by `contribute.js`, so no page grew) and is 24 pixels tall; the front
  page no longer says "the five real belief pages" or "twenty-four pages".
- `.claude/worktrees/` is ignored, so an isolated agent's working copy no longer shows as untracked.

## Started and not finished

A usage limit stopped every background run twice. What survived is in the repository, so none of it has to be redone.

- **Splitting compound reasons (Rule 3).** `atomic/batches.py` finds 1,650 reasons on 345 pages not yet judged, 46
  batches. Eleven batches had their first reading (387 reasons: 313 rewrites, 74 kept) and **none had a second
  reader**, so nothing was filed. The batches and the first reader's decisions are in
  `tools/static-site/atomic/first_pass/` (`decisions.json` is `{batch: [decisions]}`). To finish them, run a second
  reader over each batch against its decisions (the Verify stage of `atomic/atomic.js`), then
  `python3 atomic/apply.py atomic/first_pass --decisions <the second reader's file>`. A reason whose words changed
  since the batch was cut is held by `apply.py`, so stale batches are safe to file. Delete the folder once filed.
- **Finishing drafts.** The method that worked: one writer per belief produces a Reason Outline of only the missing
  parts; a second reader opens every address and confirms each figure; the outline is filed the way intake files one
  (`outline_file.file`), then Hook, Question and Ask are stored where the page had none. An outline must put its
  Interest lines first and name them (`[name]`), because a cost or benefit's `Who:` has to name an interest by key.
  Three of four first-draft hooks stated facts no source had been opened for; hold a hook to the same check as a
  finding. 151 drafts remain: 123 need evidence, criteria, predictions, costs and benefits, and interests; the rest
  need only criteria and costs and benefits, with or without predictions.
- **Fact-check.** `factcheck/batches.py` finds 217 published entries with no verdict (14 batches of six). Not started.
  The 36 entries added this session are opinion (criteria, costs, benefits) or carry a source that was read.
- **The audit.** Two of thirteen readers finished (first visit, wording): 29 findings in
  `docs/audit-2026-12/findings.json`, with evidence and a proposed fix each. No second reader tried to refute them;
  the ones fixed above were confirmed in the code first. Phone, clicking through, accessibility, lists, desktop,
  content, rendering, security, exports and search-engine readers did not run.

## Audit findings still open

Confirmed in the code, not fixed:

- **`journey-1` / `copy-1`, the largest.** The home page's first two cards, `best.html`, `short.html` and every topic
  page show and rank by the belief score (the argued sum), while each belief's own page leads with Score (every
  reason counted). Die Hard reads +0.30 on the home card and +3.06 on its page, and the two lists order beliefs
  differently. The owner's direction is that a page leads with Score and one number has one name. Recommended: show
  and rank by Score in those places, and keep the argued sum in the Scoring Engine and on the method page's
  comparison. It touches `render_index`, `best_beliefs`, `short_table`, the topic renderer, `lists.html` and their
  tests, so it is its own change.
- **`journey-5`.** No page but a topic page offers the propose-a-belief form: not the home page, the topics list, the
  about page or a search with no match. `CLAUDE.md` said the home page had one; it does not.
- **`journey-4` / `copy-2`.** The front page (`index.html` at the repository root) still describes the row rule as the
  rule a reader meets, never uses the word Score, and shows two mock-up beliefs with invented scores.

Not yet checked against the code (see the file for each): `journey-6` to `journey-14` except 8, and `copy-3` to
`copy-15` except 6. `copy-7` (half of all findings name a web host as their source and are typed as news) and
`copy-8` (a draft says "Still needs: evidence" above a ledger that lists findings) look the most worth a reader.

## Learned this session

- Seven Workflow runs at once reached the usage limit in twenty minutes and lost every agent in flight, twice. Run
  one or two, file what they return, then start the next.
- `factcheck/batches.py` and `atomic/batches.py` take an output folder as their first argument and nothing else:
  `--help` creates a folder named `--help` and fills it.
- A test that looks for a file's name in a page must anchor it: `'forms.html' in page` matched
  `advertisers-left-online-platforms.html`.
- A site build is 451 MB. GitHub's documented limit for a published Pages site is 1 GB (from memory of GitHub's
  documentation, not re-read this session). Finishing the 151 drafts adds roughly 3,000 pages at about 30 KB each, so
  the forms change bought the room for them. The next largest repeated block on a page is the GitHub address written
  into every vote thumb, about 30 MB across the site.

`CLAUDE.md` lists no open decisions.
