# How Rows Are Fact-Checked

Thousands of rows on the Idea Stock Exchange state checkable facts: a figure, a date, who said what, what a law or a ruling says. Every such row is checked against a source, and the result shows on the page. Under a row that passed you will see a line like "read the source; checked 2026-11-08". A row that turned out to be wrong is never edited or deleted. Instead it gets a sourced **reason to disagree**, filed on its own page, and the correction weighs what its source weighs.

**Which engine.** This page describes the **published site**, built by [`tools/static-site/`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/README.md). The checking tools are in [`tools/static-site/factcheck/`](https://github.com/myklob/ideastockexchange/tree/master/tools/static-site/factcheck). The checks are run by AI agents under the maintainer's direction; what they conclude is filed by `apply.py` as ordinary rows, argued and scored like any other.

## What a reader sees

**A row that checked out** carries a line under it with a link to the source that was read and the day it was checked, for example "read the source; checked 2026-11-08" under the first reason on [the congressional stock-trading belief](https://myklob.github.io/ideastockexchange/beliefs/p/barring-members-congress-president.html#reasons) (`provenance_line`, `render_site.py:367`). The check fills in the source's address only when the row had none.

**A row that was wrong** keeps its words exactly as published. Its own claim page gains a reason to disagree whose words are the correction, with the source's host as its source and a "read the source; checked" line. For example, the claim [Ranked-choice voting eliminates the spoiler effect](https://myklob.github.io/ideastockexchange/beliefs/p/ranked-choice-voting-eliminates.html) now carries, as a reason to disagree: "Ranked-choice voting reduces but does not eliminate the spoiler effect: in Burlington's 2009 mayoral election, removing the losing candidate Wright would have changed the winner from Kiss to Montroll...", sourced to arxiv.org and checked 2026-11-13. On the build of 2026-12-04 that correction reads 0.88 and contributes -0.09 to the claim, which reads 0.46.

That is the whole mechanism: **a correction is a claim, not an edit.** It moves the wrong row's truth score only as far as the correction's own page and its source carry it, and it can itself be argued down by anyone with a better source.

## How a correction is weighed

`apply.py` files a correction on the wrong row's claim page as a reason to disagree, tagged with its kind of post (`factcheck/apply.py:76-90`):

- **`challenge.misquoted`** when the wrong row is a finding, a work, a person on the record or a law;
- **`truth.premise-false`** for every other row (a reason, a cost or benefit, a prediction).

A row that was words only, with no page of its own, is first given a page holding a copy of its words, so the correction has somewhere to go.

The correction's evidence type is set from **where its source was read** (`etype_of`, `factcheck/apply.py:44-47`): a journal or preprint host (doi.org, PubMed, NBER, arXiv, SSRN and others) makes it an observational study; a government, court, legislature or international-agency host makes it a primary official record; anything else is a news report. Those types start at different places ([[Evidence Verification Score (EVS)]]): a primary official record weighs 0.90, an observational study 0.75 and a news report 0.30 (`evidence.py:81,84,93`). So a correction read from a statute weighs more than one read from a newspaper.

The kind of post itself moves nothing ([[What a Post Can Be]]); it only says where the row was filed and why.

## The pipeline

Four scripts, run by the maintainer, in order:

1. **`batches.py`** cuts the published rows into batch files a run reads (`factcheck/batches.py:1-10`). A row is one entry a reader can check (reasons, findings, works, people, laws, costs and benefits, predictions) on a belief page or any claim page beneath it, in the words the page shows. By default it takes only rows not yet judged: no `checked:` date and no verdict on record. A batch keeps one belief's rows together where it can, so a checker reads about one subject at a time.
2. **`factcheck.js`** is a Workflow script that runs three stages of agents (`factcheck/factcheck.js:1-9`):
   - **Check.** One adversarial pass per batch. For every row the agent says `opinion` (no checkable fact), `ok` (confirmed by a source it actually read, with the address), `wrong` (with the correct statement and the source) or `unverifiable`. It is told to act as an adversary: find the single detail most likely to be wrong and try to show it is wrong from a primary source.
   - **Second look.** Every row flagged `wrong` or `unverifiable` goes to a fresh agent that must settle it from a primary source: the agency's own statistics, the court record, the journal article, the person's own words.
   - **Refute.** Every proposed correction gets an agent whose only job is to refute it: are its facts accurate, does it really contradict what the row says (not a difference within rounding or within the row's own "about" or "roughly"), and is it fair to the row's context? It keeps, rewords, or drops the correction, and when in doubt it drops: "a published row is only answered with a correction that is certainly right."
3. **`verdicts.py`** rebuilds every row's verdict from the run journals and lists the work still owed (`factcheck/verdicts.py:1-17`). An answer that says it was cut short counts as no answer, so a run that dies partway loses only the agents in flight.
4. **`apply.py`** files the verdicts in the tables, never editing or deleting a published word (`factcheck/apply.py:1-13`):
   - **ok**: the row gains `checked: <date>` and the source's address if it had none.
   - **wrong**: the correction becomes a reason to disagree, as above.
   - **disputed** (the refute check dropped it), **unverifiable**, **opinion**: nothing changes. Unverifiable rows are listed in a report for the owner.

## The record of every verdict

`factcheck/judged.json` records every judged row's verdict and date, and for an unverifiable row, why. It is read first and written after, so applying the same verdicts twice never files a correction twice, and `batches.py` never hands a judged row out again. A value judgment is judged but never stamped `checked`, so its record lives only there.

On today's master it holds **4,322** rows, judged from 2026-11-08 to 2026-11-21: 2,230 ok, 1,771 opinion, 149 wrong, 121 unverifiable and 51 disputed. The 149 wrong rows are the 149 corrections now filed in `content/edges.csv` with one of the two tags. 2,676 rows in the tables carry a `checked:` date.

## Calibration

`factcheck/calibration/` holds ten batches from the November 2026 re-check, 209 rows, with each row's settled verdict in `expected.json`; 28 of them are corrections that survived the refute check (`factcheck/calibrate.py:1-17`). `calibrate.py` scores a check-only run against it, for catches and for cost. Its docstring records the measurements of 2026-11-14:

| First check | Corrections caught | Settled rows flagged |
|---|---|---|
| Opus, the November adversarial wording | 26 of 28 | 14 |
| Opus, a stricter wording | 24 of 28 | 3 |
| Sonnet, the stricter wording | 14 of 28 | 13 |

`factcheck.js` adds what those runs taught (`factcheck/factcheck.js:10-28`): the adversarial wording is the one used; Sonnet is not used for the first check because it confirmed rows from memory; and the refute stage is not optional, because it dropped 51 of 184 proposed corrections. CLAUDE.md records later runs with a small `fact-checker` agent type (`.claude/agents/fact-checker.md`, which reads the batch and the web and edits nothing) and the rule that fact-checking never runs on Sonnet.

## What this is not

- **Not a verdict on the belief.** A fact check settles whether a row's stated facts are right. Whether the row bears on the belief, how much it matters and whether it repeats another row are argued on its linkage, importance and uniqueness pages, as always.
- **Not an edit.** No published word is changed. A reader who thinks a correction is itself wrong argues it on its page, like any other claim ([[Taking Part]]).
- **Not automatic.** A run is started by the maintainer; nothing checks a row the moment it is posted.

## Where this lives

`tools/static-site/factcheck/` (`batches.py`, `factcheck.js`, `verdicts.py`, `apply.py`, `calibrate.py`, `calibration/`, `judged.json`); `test_factcheck.py`; `render_site.py:367` (the line under a row).
