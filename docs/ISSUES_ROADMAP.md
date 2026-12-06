# Issues Roadmap

This document tracks TODO items that should be converted to GitHub Issues for proper task management.

## How to Convert to GitHub Issues

Once you have GitHub CLI configured, run:

```bash
./scripts/create-issues.sh
```

Or manually create issues using the GitHub web interface.

---

## Active TODOs

Re-checked against the code on 2026-11-22, and closed out on 2026-12-05: item 1 is closed as not planned and item 2 is
done, so nothing here is open and `scripts/create-issues.sh` files nothing. Items 2 and 3 of the earlier list are done
or superseded and are under Completed TODOs.

### Core Implementation

#### 1. HTML Parsing for Topic Updates (closed, not planned)
- **Location**: `src/core/ai/generator.py:165-178`
- **Priority**: Low
- **Status**: Closed as not planned (decided 2026-12-05). The published site updates pages from `content/*.csv`
  through `intake.py`, never by re-parsing HTML, and the AI server files this belonged with (`main.py`, `services.py`
  and their demos) were deleted in PR #292. Nothing outside `src/core/ai/` imports `generator.py`, so its
  `NotImplementedError` path is left as it is rather than built.
- **Labels**: `enhancement`, `core`

### Fallacy flags

#### 2. Carry a fallacy accusation to near-duplicate claims (done)
- **Location**: `tools/static-site/fallacy.py` (`accusations`, `carried`), `render_site.py` (`checks_section`, `page_json`)
- **Priority**: Medium
- **Status**: Done 2026-12-05 (GitHub issue #8, step 4). An accusation is a row of the `fallacy` family filed on a
  row's linkage page or on a claim's own page. Every claim `similarity.py` flags as reading the same, leaving out a
  pair where one denies or reverses the other, now carries a line in its "Possible fallacy" table naming the accused
  claim, linked, with the usual forms to argue that it is or is not the fallacy, and the per-page JSON lists it as
  `carried_fallacies`. It moves no score: `test_fallacy.py::test_a_carried_accusation_moves_no_score` checks every
  page of a corpus with and without the accusation. No live claim has an accusation filed yet, so the tests build one.
  The app carries flags by resemblance on its own (`src/lib/fallacy/similar-flags.ts`), also moving no score.
- **Labels**: `enhancement`, `fallacy`

### Contributions

#### 3. Issue #252 (done)
- **Status**: Filed 2026-11-28. The text ("a great way of lining up incentives to reward the right thing and encourage
  the free market, without the government having to run things itself") is not a claim that stands alone (Rule 3),
  and on every belief it fits it repeats a reason already there. It is recorded as the submitter's agree vote on
  `single-economy-wide-carbon`, the carbon-pricing reason it restates, in `content/votes.csv`. Intake now replies on
  any issue it cannot read (`intake.py` `tell_the_sender`), so this no longer fails silently.

### Issue #8 can be closed

Every step of GitHub issue #8 ("Truth Score", 2023) is done or replaced, step 4 by item 2 above: a phrase list
of fallacies (`fallacy.py`, 44 named kinds in `vocab.py`), accusations filed as rows (`vocab.py` `fallacy` family,
`intake.py` Row field), a place to argue each one (`render_site.py` "Possible fallacy" table), and the argued
accusation's own truth score in place of a five-band Logical Fallacy Score. The evidence half is `evidence.py`'s
eighteen tiers and prior.

---

## Issue Creation Script

`scripts/create-issues.sh` files nothing: every item above is closed.

---

## Completed TODOs

- **Evidence-based sub-argument scoring** (was item 2). Done: `tools/static-site/score_reference.py` (one
  contribution formula for reasons, evidence and predictions, recursion through `evaluate`), `evidence.py` (tiers
  and the evidence prior); app: `src/core/scoring/scoring-engine.ts`. A fallacy penalty is refused by design on the
  published site: a flag moves no score (owner direction, October 2026; `fallacy.py`).
- **ML fallacy detection** (was item 3). Replaced: the published site flags possible fallacies by a published phrase
  list, deliberately not a model, so a flag can say why it fired (`fallacy.py`), and the flag is argued like any
  other claim. The app's ingest path uses six regexes (`src/lib/agent-ingest/fallacy-detector.ts`). Nothing returns
  an empty placeholder any more.
