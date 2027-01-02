# CLAUDE.md

Project-level guidance for Claude Code working in this repo. Keep this short and current — if something here goes stale, fix it instead of working around it.

## Project Stack

- **TypeScript + Next.js 16** (App Router, RSC by default). React 19. Path alias `@/*` -> `./src/*`.
- **Prisma 7** with SQLite via `@prisma/adapter-better-sqlite3`. Schema lives in `prisma/schema.prisma`. Generated client lives at `src/generated/prisma/client` (run `npm run db:generate` if `@/generated/prisma/client` errors appear).
- **Tailwind v4** with PostCSS. `src/app/globals.css` starts with `@import "tailwindcss"` and an `@theme` block; the v3 `@tailwind` directives silently emit no theme under v4, so never reintroduce them. Belief pages are constrained to `max-w-[960px]`. Site chrome (sticky header, footer) lives in `src/components/site/` and is mounted once in `src/app/layout.tsx`; per-page breadcrumb bars are not sticky. On phones every table of three or more columns shows as labelled cards: `src/components/site/PhoneTables.tsx` copies each table's last header row onto its cells as `data-label` and marks it `data-stack` (`"paired"` when a group row above names two sides), and the `@media (max-width: 639px)` block at the end of `globals.css` does the rest. Opt a table out with `data-stack="off"`; a table whose cells already carry `data-label` is left alone. The layout's content wrapper is the page's only `<main>` (with a skip link), so a page or component opens a `<div>`, never its own `<main>`, and site-wide headings start at `<h2>` below the page's `<h1>`. Text colours must pass 4.5:1 on the background they sit on (an axe-core run over one page of every route type is clean at 1280px and 390px): use the `--muted-foreground`, `--success`, `--warning` and `--destructive` tokens or Tailwind's 700/800 shades for coloured text, not 400 to 600. Links inside running text in `<main>` are underlined by a rule at the end of `globals.css`.
- **Vitest** for unit tests under `tests/`. ESLint via `eslint-config-next` flat config.
- TypeScript is in `strict` mode. Don't introduce `any` to silence errors — fix the type or narrow with a guard.

## Verification Commands

After multi-file edits, run these before declaring work done:

```bash
npx tsc --noEmit      # typecheck — must be clean for files you touched
npx eslint <files>    # lint files you edited (`npm run lint` runs the whole repo)
npm test              # vitest, only when changing scoring / core logic
```

The global typecheck is currently clean (0 errors) — keep it that way. If `@/generated/prisma/client` import errors appear, run `npm run db:generate` first; that is a missing-artifact problem, not a code problem.

## The Belief Page Is the Crown Jewel

The single most important thing to get right in this codebase is the belief page (`/beliefs/[slug]`). It is the product. Everything else supports it.

- **Canonical rules:** `docs/BELIEF_PAGE_RULES.md`. Read this before generating, restructuring, or refactoring any belief content. The eight hard rules (no top-of-page summary, definitions go last, arguments are atomic propositions, arguments != evidence, no broken links, blank scores until real, symmetric Supporters/Opponents, every table score-ranked with top rows shown and the rest collapsed) are non-negotiable.

Rule 3 changed in the second July 2026 layout update: an argument cell is a complete, atomic proposition ("Postal infrastructure already reaches every zip code"), not a 2-6 word topic fragment ("long-term cost"). Every argument is a belief with its own page, so a cell that cannot headline a page as a claim cannot carry a truth score. The rules doc is authoritative on the current wording.
- **Canonical template:** `templates/belief-analysis-template.html`. This is the source of truth for the canonical section order. The live page is built around it.
- **Live implementation:** `src/app/beliefs/[slug]/page.tsx` plus the section components in `src/features/belief-analysis/components/*`.
- **Types:** `src/features/belief-analysis/types.ts`. New fields on Values/Interests analysis are optional so existing Prisma data still flows; populate via seed scripts as data lands.

If you change the rules doc, update the template and the page. If you change the template or page, update the rules doc. The three must stay in sync.

### Section layout notes (July 2026 template)

Falsifiability Test, Testable Predictions, and Media Resources ARE standalone sections
(reintroduced in the April 2026 redesign; the current components are
`FalsifiabilityTestSection` and `MediaResourcesSection`). Short vs Long-Term still
renders as a sub-table inside Cost-Benefit Analysis. Every per-row table carries a
nullable relationship `score`, sorts by it descending (nulls last), and shows its top
rows with the rest collapsed — see Rule 8 and `src/features/belief-analysis/lib/ranking.ts`.

Retraction exposure rides in the Evidence Ledger: `src/core/scoring/evidence-exposure.ts`
turns the verification lifecycle (`VERIFICATION_SCORES`, the single source of those weights)
into a Standing column plus a readout of how many points rest on unestablished standing.
Rows with no status are counted in full by the engine, so they carry the largest exposure —
that is deliberate, not a bug to "fix" by defaulting them to verified.

The Argument Trees render one table per side (`ArgumentTreesSection`): agree left and disagree right only
at 1200px and up, where the pair breaks out of the 960px column so each side gets the ~540px its seven
columns need, stacked below that, and as one labelled card per row on phones. An argument cell shows the
linked belief's `statement`, never `Argument.claim`, the legacy 2-6 word label Rule 3 now forbids.

Decision Leverage (`DecisionLeverageSection`, section 1c, right after the argument trees)
ranks the belief's argument edges by the conclusion score still at stake on each one:
`src/core/scoring/decision-leverage.ts` is the pure engine,
`src/features/belief-analysis/lib/leverage.ts` the DB adapter, `/api/beliefs/[id]/leverage`
the JSON readout, `/algorithms/decision-leverage` the explainer. It reuses existing scores
(linkage, importance, uniqueness, grounding) and adds no schema — if you change the impact
formula in `scoring-engine.ts`, the transmission weight and its test pin must follow.

The legacy `FalsifiabilitySection`, `TestablePredictionsSection`, `MediaSection`, and `ImpactSection` components remain on disk because `/product-reviews/[slug]` and `/beliefs/set-aside-distractions-for-real-solutions` still import them. Don't delete them without migrating those routes.

## Scoring: which engine is which

The repo carries more than one scoring implementation. Know which one you are
touching before you change a formula.

- **`src/core/scoring/` is what the product runs.** ReasonRank propagation,
  linkage, importance, evidence (EVS), media truth, decision leverage,
  retraction exposure. The belief page, `/algorithms/*`, `/leverage` and
  `/media` all read this. **Default here for any change that affects a page.**

  `calculateTruthScoreBreakdown` in `all-scores.ts` used to average every
  argument's weight regardless of the side it was filed on, so a well-argued
  objection raised a belief's logical validity by as much as an equally
  well-argued reason for it: one strong con took a belief from 0.600 to 0.775.
  It now takes the pro share of argued weight, which is what the evidence half
  of the same function and `scoring-engine.ts` both already did. Belief-page
  truth scores move as a result, in the direction of meaning what they say.

  Not all of it scores the same way. `cba-scoring.ts` implements a different
  rule, from `docs/automated-cba/SKILL.md`: three factors rather than five, a
  depth attenuation of `0.5^(d-1)` that nothing else has, an unargued
  importance of 1.0 where the static site reads 0.5. It does now share the
  uniqueness multiplier: `recalculateCBA` runs `dedupeEstimateArguments` on every
  estimate before scoring, so the weaker of two overlapping sibling arguments
  (same side, any depth) has its `uniquenessScore` lowered to the share it does
  not repeat, and a point made three ways counts about once. Pro and con are
  never compared with each other, and impact-level de-duplication still runs
  separately afterwards. The two published CBAs have no overlapping arguments,
  so wiring it in moved none of their numbers.
  `tests/unit/core/scoring/cba-scoring.test.ts` pins each of those differences
  so that reconciling the two engines has to be deliberate.
- **`src/lib/ise-pages/` is a proposed successor, not yet wired.** No route or
  component imports it. It is a complete, tested reference implementation of
  the page/edge model plus its worked example; treat it as a design under
  evaluation, not as the engine to build against.
- **`src/lib/conclusion-score.ts`** (with its SQL and PHP twins) preserves the
  founding workbook's original process for reference. Also unwired.

- **`tools/static-site/` is the published site and the most developed engine.**
  It builds `myklob.github.io/ideastockexchange/beliefs/` from two flat sheets. It
  is the page/edge model in production, plus four things none of the others have:
  an evidence prior, a sensitivity sweep, ReasonRank as a network walk, and a
  computed duplicate detector. Read its README before changing any of it, and see
  the note below on the one rule that matters most.

- **`src/core/ai/` is a fifth, and it is not in the same business.** A Python and
  TypeScript framework for generating analysis pages with an LLM. It matters here
  because three of its modules produce numbers: `scorer.py` asks a model for an
  importance score out of 100, and `overlap_engine.py` and `similarity.py` compute
  claim overlap from sentence-transformer embeddings, which is the same question
  `tools/static-site/similarity.py` answers lexically and transparently. A number a
  model asserted is the one thing the published engine refuses to carry, so if any
  of this is ever wired to a page, it needs a page arguing it like every other
  factor. Nothing imports the scoring half today.

  Every Python file in it parses (`python3 -m py_compile src/core/ai/*.py`). The
  topic-overlap web server that did not (`main.py`, `services.py`, and the
  `demo.py`/`demo_data.py` scripts that imported them and a `database` module
  that was never in this directory) was deleted in November 2026: no version in
  history parsed and the missing lines existed nowhere else. Its models survive in
  `_archive/legacy-root/`.

- **`src/lib/markets/page-engine.ts` is the static site's engine in TypeScript, not another rule.** It
  ports `score_reference.py`, `evidence.py` and `confidence.py` for market settlement and is held to
  `conformance.py` (`tests/unit/lib/markets/page-engine.test.ts`; CI runs it when `conformance/` changes). A
  deliberate rule change on the site (`conformance.py --write`) must be followed here, or page-keyed
  contracts stop settling: `published-corpus.ts` refuses a snapshot the site's own number disagrees with.

Adding a sixth is the wrong move. If the page/edge model wins, migrate
`src/core/scoring/` onto it and delete the loser; if it doesn't, delete
`src/lib/ise-pages/`. Leaving both indefinitely is the outcome that costs.

### The rule that keeps being rediscovered (`tools/static-site/`)

A row contributes `sign x (2 x Truth - 1) x Conf x Link x Imp x Uniq`. That is
deliberate: listing a claim nobody has argued is worth exactly zero, so a score
cannot be padded. It also means a page with no rows reads 0.50 and contributes
nothing, so its parent reads 0.50, and **by induction every page of an argument
graph in which nothing is cited reads exactly 0.50 forever.** Argument about
argument never touches the world.

The way out is evidence: a page declares `etype`, `erq` and `erp` on the `pages`
sheet and that sets where its truth starts (`evidence.py`). A page that declares
nothing starts at 0.50 with weight k, exactly as before.
`test_engines.py::test_argument_alone_can_never_leave_the_neutral_point` pins
this. If it ever fails, something has been added that lets a score move without
evidence, and that needs a reason, not a fix to the test.

That rule governs the truth score, the number a page passes up to its parents. It
no longer leads the belief page. Compared on every belief (November 2026), the
argued rule read 0.50 on most of them; where both rules moved off 0.50 they
pointed the same way about 85 percent of the time, and `tally.py` gave a reading
on dozens more. So each belief and claim page's heading now leads with one number,
Score, counted by that rule (the owner's direction, December 2026: "Score, and if you
click on it it can show the appropriate algorithm for this type of debate").

**The Score is a signed sum, not a share** (the owner's direction, December 2026: "Truth
(logical validity * verification) * importance * unique * linkage * weight for each.
Pro-con", prices "free to range so that one argument's score might be 1,527 and a belief's
score might be -37 and not a percentage", and "an argument can have a score of 17 and
another argument can have a score of 5, but then you would need to multiply them by their
linkage to result in the contribution amount for that specific argument"). A belief or
claim's Score is everything filed for it less everything filed against it
(`Corpus.score`, `tally.py`); a row adds `(Truth + Score) x Linkage x Importance x
Uniqueness x Weight`, where Score is the listed claim's own Score, read from its own
page, and a finding weighs 1 + evidence strength times what a reason does. Each of the
five factors (logical validity, verification, linkage, importance, uniqueness) has its own
weight per kind of question (`tally.FACTORS`, `tally.BY_KIND`, keyed by the page's kind of
claim), all 1 today: linkage, importance and uniqueness are raised to their weights,
because a weight that only multiplied a factor would rescale every reason alike, and the
weights of validity and verification scale what stands behind each part inside Truth.
Truth is added and not multiplied because a claim with nothing argued under it has a
Score of 0, and a product would make every claim at the foot of a tree, and so everything
above it, worth nothing. Five unargued reasons for and six against read -0.25
(`test_tally.py::TestTheScoreIsASignedSum`). A recorded outcome takes the settled part of
everything filed to the side it came out on: `rest x net + (up - down) x gross`. The
truth score never reads the Score, so `test_argument_alone_can_never_leave_the_neutral_point`
still holds. Linkage, importance and uniqueness pages keep a 0 to 1 Score, because they are
multipliers. The old share survives as `tally['share']` for the method page's comparison
and `compare.html`. Importance still reads its 0.5 default on nearly every reason, so
until importance pages are argued the Score is close to a count.

On a belief or claim page a row's line reads Truth, Argument score, Linkage,
Importance, Uniqueness, then **Total score** (`COUNT_FACTORS`, `TOTAL`), always
spelled out, each word carrying what it measures as hover text (the owner, December 2026,
could not tell what S and L were, asked for "total score" so the result reads as the
result, and wanted a reader to know a linkage is to "this specific question" and that
the argument "might have another linkage score" elsewhere). That last part lives in the
hover text, never in the label: "Linkage here" was tried and the owner turned it down
("It is the argument-to-conclusion linkage score. I would just use Linkage."), so the
label is plain Linkage, and Importance beside it. A vote on whether a claim is true is led by `Feels true:`
(the owner, December 2026: a vote "is just saying what people feel"). The vote on linkage uses the
same word, `Linkage: strong / weak`, never "not relevant". That is the rule for every label on the site
(the owner, December 2026, after turning down "Linkage here": "Fix all these types of problems"): a column
heading, a figure on a row's line and the word in front of a pair of thumbs is the score's own name, one
number has one name on every page, and whatever a qualifier was trying to say goes in hover text. So a row
ends in Total score on every kind of page (an interest in Interest score, the interest page's own number
being its Validity score), a work's linkage is Linkage on the belief's page and on the work's own (it had
been Bears on one and Centrality on the other), the average on a work's page is the Media truth score, the
Similar Beliefs column is Equivalence, a column of truth scores is headed Truth (never "Its truth"), and the
thumbs read `Feels true:`, `Linkage:`, `Importance:`. The Reason Outline's headings follow: `Linkage:` and `Equivalence:`
are the names it prints, and `Relevance:`, `Sameness:` and the votes `bears on it` / `does not bear on it` are still read
(`outline_names.HEAD_ALSO`, `VOTES`), because a stored format cannot drop a word people have already written.
`docs/BELIEF_PAGE_RULES.md` lists the names. The line under the
reasons shows the factor weights for the page's kind of question. Uniqueness is automatic
for the Score until a uniqueness page is argued: reasons on one side whose wording reaches
`similarity.MERGE` share the worth of one, so two count half each and three a third each
(`Corpus.stats`, `test_tally.py::TestTheSamePointSaidTwiceCountsOnce`). How rare a word is, which is how much it counts
for there, was counted once and is kept in `wording.csv`: counted over the whole site at every build, as it was until
December 2026, it let claims filed under one belief move the Score of another with nothing filed on it, which decided wars
and bets. `python3 similarity.py --count` counts it again. That is a change in how Scores are counted like any other
(`history.CODE`), so do it only when the build says the site has outgrown it. The truth
score still reads the uniqueness page or 1. Pages scored by the row rule keep the initials.
`score_rules.py` says which rule scores which kind of debate; `render_site.score_button`
prints the number and `score_panel` the popover it opens, which works the rule through
with the page's own numbers and prints the truth score beside it. The method page
(`#score`, `#compared`) lists the rules and recounts the comparison on every build. `src/core/scoring/scoring-engine.ts` scores `A / (A + D)` over argument
strengths, which counts volume as `tally.py` does; the static site now leads with the
signed sum of those weights and the app still shows the share.

**In a Score a linkage counts every reason filed on its linkage page** (the owner, December 2026, of a reason to disagree
that answered a softer claim than the one it was filed under: the two "are talking past each other and have different
subjects", so "the linkage score would be low (not 100%)", and "Start developing linkage scores based on true topic overlap,
straw-man changes to subjects, and a pure analysis of 'if x were true, would it weaken y'"). Whether one claim bears on
another is a point of logic with no finding to cite, so under the rule that waits for an argument no objection to a link
could ever lower it: all 35 linkage pages with reasons filed read 0.99 or 1.00. Now being listed under a claim counts as one
reason nobody has argued yet that the reason bears on it, and every reason filed on the linkage page counts beside it from
the day it is posted: `Linkage = (weight for + listing x start) / (weight for + weight against + listing)`
(`tally.linkage`, `Corpus.link_shown`, `LISTING` = 0.25, start = DEFLINK). A linkage nobody has questioned still reads 1, one
unanswered objection halves it, and a reason filed for the link raises it. The linkage page's heading shows that number
(`score_rules` rule `linkage`, `rule_of`), its reasons' lines end in what they weigh, and its Score panel shows the truth
score's reading beside it. No truth score moves: `Corpus.row` keeps `link_argued`, and `score_reference.py`, conformance
and the TypeScript port are untouched. A work's linkage to a belief and a reason's linkage to an interest are multiplied
into no Score, so those pages keep the argued rule (`Corpus.link_counts`), which keeps one number under one name. When it
went in it moved four beliefs' Scores (the stock-ban belief from +4.16 to +2.16, because nearly every one of its rows has a
linkage page with two objections filed) and no truth score. Linkage pages ask two more questions, same subject and claim as
stated (`link.different-subject`, `link.straw-man`). Word overlap must never set a linkage, and no page marks a reason by
its words either: 8 percent of listed reasons share no word stem with their claim, and of 36 read from the 229 that share
nothing but the site's commonest words, one was about a different subject (the owner's own example) and 35 were sound
reasons in other words (a vaccine belief, "children who cannot be vaccinated"). A word rule for an objection that answers a
stronger claim than the one stated (a hedge in the claim, an absolute in the objection) fired 16 times and was right on
none. Whether a reason is on its claim's subject takes a reader. A recorded outcome is weighed by the same
number (`outcome.py` reads `Corpus.link_shown` for the prediction's linkage to its belief and for the record's to its
prediction), so one unanswered objection halves what a result settles. It had read the linkage page's truth, under which a
signpost prediction (a rate rise as a test of where rates will be a year later) settled as much as the belief's own outcome
and no objection could lower it: on a trial build the Fed's December 2026 rise took two beliefs' Scores down by more than
ten points each. When it went in no prediction with a recorded outcome had a linkage page with reasons, so it moved no number.

**A claim and an objection that both hold up are listed** (`integrity.clashes`, `clash.html`, Claims and objections that clash; the owner,
December 2026: "Build the conflict check", after asking what could be used from Carroll Markets, an MIT-licensed project whose one rule is
that a claim, an objection and "this objection defeats the claim" cannot all be true). A pair is listed when both truth scores are 0.60 or
more and, with the linkage between them, come to more than 2. A linkage here says a reason bears on a claim, which is less than that it
defeats it, so a pair is a question to argue and never a fault, and no scorer reads it. No code was copied, so no notice is owed. **An
argument has a score and never a price** (the owner, of that project's priced arguments: "I think arguments will have scores but not
necessarily prices"): do not carry its trading into how an argument is scored.

**An argument lists the helping arguments it needs** (the owner, December 2026: "Arguments with lower linkage scores that
need connecting arguments should list necessary assumptions", of "Die Hard is an R-rated film built around killing" filed
against its being a Christmas movie, which "needs helper arguments to have a strong 'linkage score'"). A necessary helping
argument is what has to be true before the argument, if true, bears on the page: a claim with a page of its own, filed as an
`assumption` row with side `agree` on the argument's linkage page (`Corpus.helping`), shown under the argument in the owner's
words and place, `Necessary helping arguments:` between the thumbs and the Respond link (`helping_line`), posted as
`link.needs` from the respond page, and written `Helping argument:` under `Linkage:` in a Reason Outline. A linkage reads no
higher than the weakest of them holds up (`tally.held`; `standing`, every reason on the helper's own page counted from a start
of 1), so listing one moves nothing and one unanswered objection to it halves the linkage. Whether it is needed at all is argued on
the helping row's own linkage page, from the Respond link beside it, and what is shown there loosens the hold (`tally.limit`:
1 - Linkage x (1 - standing)), so nobody can sink an argument by naming a false claim it never needed. That Linkage is shown after each
helping argument wherever it is listed and opens where a reason that it is not needed is posted (`needed_fact`): it had been on the linkage page
alone, and the owner, reading a belief page (December 2026), could not tell a helping argument's necessity was scored at all ("You would need
linkage scores for these 'necessary' arguments"). No truth score reads any of it.
The test for necessary is to suppose the argument true and the helping argument false: if the argument would still move the
page, it is a reason to agree and not a helping argument. Write it as weak as the step allows, or it is a straw man of the
argument, and list none where the step needs nothing anyone would dispute. A reason beneath a helping argument can need its own, on
its own linkage page. `integrity.cycles_in_tables` follows a row to its linkage page and on to its helping arguments, because
a Score does. The first two pages, `die-hard-christmas-movie` and `barring-members-congress-president`, were written by one
reader and checked by a second told to break each, with reasons filed both ways on each helping argument. The owner then said
"Add to other beliefs" (December 2026), and every argument on every belief was judged by the same two readers and a third who was
not told who wrote them (`helping/`: `batches.py` hands out what is not judged, `helping.js` is the Workflow script, `apply.py` files,
`judged.json` records each with its words). Those are filed with **no reasons for or against them**, on purpose: one unanswered objection
halves a linkage, so a stock objection written under each would have halved nearly every argument on the site at once. Listing them moved
no truth score, and one Score by a tenth, where an argument needs a claim that already had objections. A new belief's arguments are handed out by the next run; the reasons beneath reasons are on the task list.

A truth score is the weighted average of two parts and always lies between them
(the owner's direction, December 2026: "The score can't be lower than both but would
need to be between them", shown after them as a Total "so you can see that the result
follows the two other values"). Logical validity is the share over the reasons alone,
verification the share over the findings and predictions alone, and the page's one
starting point sits in verification when the page names a source and in logical
validity otherwise (`score_reference.truth_parts`), so the average weighted by what
stands behind each part is exactly `(POS + w x p0) / (POS + NEG + w)` and no number
moved when the parts were introduced. A load-bearing premise now holds logical
validity down, and not the total, which is the one thing
that changed a score: before, the cap put four beliefs below both of their parts. Under a
hold the weight of validity comes from `score_reference.held_weight`, which never grows
with the side the hold would reward, so more support for a reason never lowers its belief
(test_engines checks this on every input of every belief).
`PART_WEIGHTING = 'equal'` is the plain midpoint the owner also named; measured on
6,059 claims it halves the average distance from 0.50, because a part nobody has
filled in still counts as 0.50, and any rule that shrinks both parts and weights them
by what is filed lets a weak supporting reason lower a well-tested claim (the two
sensitivity tests in `test_engines.py` catch it). The Scores list groups the three
under a Truth heading, parts first with their weights, Total last
(`test_views.py::test_no_page_reads_outside_its_two_parts`).

The load-bearing hold applies only to a premise something stands behind: a named
source, or rows that contribute either way (`Model.caps`). A premise nobody has
argued sits at 0.50 for want of anything known and caps nothing; one argued to
0.50, or whose source says the studies split, still caps. Before this, 47 beliefs
read 0.50 for that reason alone. `test_an_unargued_premise_holds_nothing_down`
and conformance pages 29 and 30 pin it; `render_site.py`, `integrity.py` and the
workbook's LB truth column use the same predicate.

### The owner's direction on scoring (October 2026)

The owner answered the scoring questions the wiki audit (`docs/WIKI_AUDIT.md`) raised, and asked not to be
asked again at this level of detail: know the goals and build toward them. The goal is a score that promotes good
ideas and demotes bad ones in the real world; whatever rule does that best wins, so prefer publishing a rule beside
the current one and comparing them on real pages over replacing a rule unseen.

- **Volume.** For belief strength, start from the quantity of truly independent reasons to agree and disagree,
  rank how valid they are against each other, and let the weight of pro against con decide. Contributions count
  from the moment they are posted and are argued down from there; a rule under which work counts for nothing until
  someone proves it tells contributors their effort is wasted. For choices of action the question is different:
  costs and benefits across every stakeholder with a legitimate interest, the quantity and the quality of
  interests met, under different assumptions about which interests are valid. `tools/static-site/tally.py` is that
  rule. It leads every belief page's heading with the argued truth score beside it, and is still read by no other
  number, so what propagates between pages is unchanged (see above for the comparison that decided it).
- **Votes.** There are many scores. Track what is popular separately from what stands up to analysis: votes may
  decide what is promoted and given attention, never what is valid, and the gap between the two is worth showing
  because it says where people need more time with the argument. The static site already does this.
- **Fallacies.** Nothing is final. Software may flag a possible fallacy, and the flag is a claim people argue
  for and against like any other; a flag alone moves no score.
- **Linkage with no argument.** Start trusting (the static site's 1) and lower it as people show a reason is
  unrelated or invalid, so contributors stay engaged; a link that is argued well must be able to rise. Any
  sensible starting guess (the contributor's record, topic relatedness, an AI estimate, or 0.5 where tokens are
  short) is acceptable.
- **Evidence weight.** The owner prefers an evidence weight with no ceiling, so a body of replicated work can
  outweigh opinion by 15 or 200 times; `tally.py` uses ESIW x ERQ x ERP/100 uncapped for that reason.

### A Score is a price, and the test for every rule (December 2026)

The owner's test for any choice about scoring, to be asked before asking him anything: "What will result in the truth score that
actually represents the objective value of the belief based on the relative value of the supporting and weakening evidence and
arguments that the evidence are valid, relevant, or important, and if no evidence can or could be conducted, what would result in
a belief score that is proportional to the strengthening or weakening arguments? ... what algorithm would most likely expose the
true value of these different beliefs in a transparent way that others could follow."

- **A belief's Score is never a percentage.** "I would like the score of a belief to closely estimate the price or market cap, and
  to go up and down independently of percentage changes", built "similarly to PageRank". A session proposed a 0 to 1 share as the
  belief's number the same day and he turned it down. Linkage has to be a percentage, a range around a finding could be, and an
  argument that is both true and important has to count for more than one that is only true. `method.KINDS_OF_NUMBER` lists every
  number, share or open ended, and why (`method.html#kinds-of-number`).
- **One rule for every kind of argument, and no label in place of it.** Offered a label (tested, argued only, not yet examined), he
  said no: the rule has to score by evidence where there is some and by the logical validity of the reasons beneath where there is none.
- **A belief priced wrong is an opening.** Holes are to be filled, quoting whoever said a thing first when that can be shown, and
  somebody who sees an under or over valued page should be able to invest against it and gain credit. `onesided.html` lists the beliefs
  argued on one side only.
- **Questions go to other people, on the site.** He is at work and does not answer rule questions. `questions.csv`, shown as
  `questions.html`, is the list for anybody to answer: a session with a question about a rule measures what it can, adds a line and
  goes on with what is clear.
- `unexamined.py` is a Score with a limit on what unexamined reasons can add, shown on `compare.html` and read by no number. Passing
  85 percent down the tree as PageRank does was measured the same day and hardly changed the order of the beliefs.

### Open decisions

No decisions are open. All six that stood here were resolved in November 2026. Argument-level CBA
de-duplication and the unparseable `src/core/ai` files: see the sections above. Volume and the load-bearing cap:
as described under "The rule that keeps being rediscovered". The findings on beliefs 1 and 4 now also sit on the
premises they bear on (the originals kept). Cost and benefit ranges are filled only where a row's own sentence
states one (two rows); every other magnitude is a single figure, the pages say so, and a range is added the same
way once a source gives one.

### The static site's modules

`score_reference.py` is the scorer; `tally.py` the owner's count-every-reason rule printed beside it; `outcome.py` what a
recorded outcome settles once a belief's prediction has one (the observation is counted first, ahead of the evidence that only
forecast it): a belief's Score counts it first, the settled part and then the count of every reason for the rest
(December 2026, after both beliefs it applied to had held their pre-election Score through the result), and the readout prints the
truth score counted the same way; no other number reads it. An outcome is a finding on the prediction's page posted as
`test.came-true` or `test.came-false`, which is what the forms on the predictions page post; any other finding there is a
forecast of the prediction, and neither `outcome.py` nor the tracker in `predictions.py` counts it as what happened. The words came true
and did not on the predictions list are read from those reports alone (`predictions.SETTLED_AT`: what is recorded weighs 0.50 or
more one way, so an official record settles it and a news report alone reads recorded, still unclear), never from the page's truth
score, under which one sourced forecast hid a certified result; `evidence.py` sets where a page starts;
`confidence.py` how much a page's score counts; `sensitivity.py` which single
input would change the answer; `reasonrank.py` how much of the corpus depends on
a page; `similarity.py` which claims say the same thing; `integrity.py` the
structural faults the graph can show, and a pre-publish cycle check CI runs first; `fallacy.py` flags a
possible fallacy by a published phrase list, as a question argued on the flagged claim's page that moves no score;
`standalone.py` holds every claim to standing on its own (the owner's direction, December 2026: a claim cannot say "these rules", open with "It" or say "the belief" for something only its parent page names, because it is read on its own page and can be a row on several), by a published word list the build fails on, with a copy in `contribute.js` for the typing hint and a note from intake; what a word list cannot see (a cost with no "if", "the league" for the WNBA) is fixed by reading, to the same rule, and a prediction's deadline is not copied into its sentence: it stays in the row's `deadline` column, stated once, and the prediction's own page prints that line;
`method.py` the reader-facing methodology page, headed Method, the word every link to the whole page uses; `reading.py` the
guide page `reading.html`, which holds the full account of every section of a belief or claim page in page order, then one
part for each other kind of page (`<kind>-page` for linkage, importance, interest, uniqueness, equivalence and driver pages,
`work-page` with a `work-*` part per section of a book, study or other work): the page itself keeps one caption line per
section (a formula, a colour key, that a column is typed by an author, a disclosure) besides its totals lines and the
typed-inputs and starting-values lines Rule 6 requires, and each section heading links its part of the guide (the owner's
direction, December 2026: the same explanations on thousands of pages had grown to a quarter of each one), and
`TestTheGuideCarriesTheExplanations` holds each section's caption paragraph to 30 words and every heading to a part of the
guide that exists, on every kind of page;
`sync_content.py` keeps the workbook and the reviewable CSVs in step; `vocab.py` what a post can be (each kind mapped to
where intake files it and to AIF, ASPIC+, Walton's schemes and schema.org), behind `vocab.html`, `data/vocab.json`, the JSON-LD
on every claim page, and intake's `Kind of post` and `Argument listed on the page` fields, which can open a row's linkage, importance or uniqueness
page. An empty linkage or uniqueness page starts at DEFLINK or DEFUNIQ (`evidence.FACTOR_START`), so opening one moves nothing.
`vocab.GROUPS` puts kinds that answer one question together and `vocab.html` shows a group's kinds for on the left and against
on the right; a family holds only what its heading asks (the owner, December 2026, read the ten kinds once listed under
"Is it true?" as a pile of unrelated things), so a work's influence sits with the sources and broader and narrower beliefs
with the other versions of a claim, their `truth.` ids unchanged because rows already carry them.
`score_rules.py` is which rule each kind of debate leads with (a belief or claim of any kind counts every reason; a linkage,
uniqueness, equivalence, driver or interest page counts a reason once it is argued; an importance page takes the most valid
interest at stake); it chooses the heading's number and nothing else, and no scorer imports it.
`claim_types.py` is what a claim can be (the owner's question, December 2026: "x causes y" can be true or not, and separately
good or not, and important for given things or not): eight kinds of claim and the four pages behind a row, each with the
questions its page answers and the kind of claim that answers each, so whether a cause is real is never answered by whether its
effect is good. It writes `templates/claim-<kind>-template.html` and the importance and uniqueness templates (`--write`;
`--check` in the tests), `types.html` and `data/claim_types.json`, and reads each claim page's kind for the line at its
foot: a Type typed on the component row wins, then how a row uses the page, then its wording by a published rule list.
No scorer reads it (`test_claim_types.py::test_the_kind_moves_no_score`), with one exception that moves nothing yet: a Score's factor weights are looked up by it (`tally.BY_KIND`, empty today).
`outline_names.py`, `outline_read.py`, `outline_print.py` and `outline_file.py` are the Reason Outline, a plain-text post of any
number of rows (its names, its reader, the printer behind every page's `p/<key>.txt`, and the filer intake's `outline` form
uses, explained on `outline.html`); a printout reads back to exactly the rows it was printed from, so sending one back adds
nothing. `groups/` gives each group of people with a stake a page, `g/<key>.html` (the owner, December 2026: "a better page for
interest groups, with an analysis of their current and likely interests across different scenarios and conflicts", sortable
by how confidently an interest belongs to the group and by how valid it is). A group is a row of `content/groups.csv` and its
cells are edge rows in `ise_tables.GROUP_SECTIONS`, skipped by `tables_to_specs` like topic cells, so no scorer reads them
(`test_groups.py::test_group_rows_reach_no_scorer`). What a group wants is an **interest**, never a "need" (the owner, December 2026: "Just because a group is motivated by
specific interests doesn't mean they are 'needs'"), and an interest's sentence reads "<who> want <what>" on every page of
the site; a key written when the verb was "need" keeps its address. An interest is an interest page, whose truth is its
Validity; the claim that it motivates the group more than the group it is compared with is a claim page, whose truth is
Drives, with the sourced findings beneath it; Interest score = Validity x Drives ranks the interests. A button that re-ranks
them (by Drives, by Validity) is drawn only where it would change the order, and with fewer than two the Rank by line is left
off (`RANK_JS`): while every Validity read 0.50 the Drives button gave the order already shown, and the owner reported that
clicking did nothing. A group page's parts are Interests and Motivations, Likely Interests, If Things Change, Shared
Interests and Interests by Conflict, then the stories, arguments, conclusions, record and divisions (`GROUP_PARTS`); under
each conflict it names the other groups with interests filed there, in the owner's framing that groups mostly share the
same core interests and a conflict is where distrust makes the question whose interests get met at whose cost. No interest
is marked as opposed to another: the tables record which conflict an interest is in, not which interests cannot both be met.
The home page has a Groups card and a
Conflicts card in its upper half (`groups_card`, `conflicts_card`; the owner, December 2026, asked for both to be
reachable from the main page, where only the site map on `about.html` had linked them), each ordered as its list is.
`research.js` (one
researcher, then a second reader in three parts), `collect.py` (rebuilds `found/` from run journals) and `apply.py` (files
only what the second reader confirmed, and findings under a tie only where the tie was shown) fill it. `audit.js` has three
readers judge whether each tie, if true, would show the interest moves the group more than its comparison group; a tie two of
them find unfit (it says who favors the group, points the other way, is about something else, compares the group with
itself or with no one, is about an institution and not its members, or is true by the way its people were picked) is recorded in `audit.json` and on its row
(`unfit`, `unfit_why`), and the page shows that interest's Drives and Interest score as "not shown" and lists it last with
the reason. The interest and its tie stay on the page. Before a new group is filed its page is read the way a visitor reads
it: `review.js` has a reader list faults on a trial build and a second reader keep the real ones, `edit.js` has an editor
rewrite the research's words for each and a third reader try to break each rewrite, and `collect.py --page-text`,
`--review` and `--edits` carry each step to the next (a second review of the page as edited gets a second round,
`--edits --round 2`, kept after the first); `apply.py` applies `edits/<key>.json` to a copy of the research
(an edit whose words are no longer there is refused, a drop marks and never removes, a whole interest is never dropped, an
unlink takes one wrong interest off a record entry's Fits or Cuts against line and keeps the entry, a group already filed
takes none, except that a group filed before its page was read, whose edits file says `filed_after_round`, takes the
later rounds into its published sentences where they stand, every page keeping its address and every row its place, a
drop refused, and a cell a person has changed since left alone: `restate_edits`). A fault in the layout is fixed in
`render_site.py` for every group instead. An entry the page readers found filed under the wrong heading on a group
already published (a story the group is not shown to tell, a division that is about people outside the group) cannot be
dropped or moved, so `groups/misfit.json` records it with the reason, `apply.mark_misfits` puts the reason on the row
(`misfit` in its `extra`), and the page lists it last under its heading with "Why it may not belong under this heading".
What no edit could reach (the line under a title, a name in Also called, a tie reader's reason, a record entry linked to
an interest it does not bear on) is changed by hand, in the wave file and `audit.json` as well as the tables, so a later
filing agrees with the page.
`factcheck/` re-checks published rows with a Workflow run (`batches.py` cuts the rows not yet judged,
`factcheck.js` runs one adversarial check, a primary-source second look and a refute check, `verdicts.py` rebuilds every
verdict from the run journals, `apply.py` files them); `factcheck/judged.json` is the record of every row's verdict, and a
correction is only ever filed as a sourced reason to disagree, never as an edit. `atomic/` splits compound reasons into
atomic claims, Rule 3 (the owner, December 2026, of a Die Hard reason that also said whom McClane was visiting: "The wife
and kids inclusion doesn't seem to support the argument"): `batches.py` cuts the reasons not yet judged, `atomic.js` is the
Workflow script (one editor a batch, then a second reader told to break each rewrite), and `apply.py` files the decisions.
The reason keeps its page and key and takes the core claim as its words; a "because" half becomes a reason on the reason's
own page, a "so" half the one sentence on its linkage page (opened empty, which moves nothing, and shown as hover text on
the row's Linkage figure), a second claim a new
reason beside it, and a poll or figure a finding on its own page. **The core is the half that shows which side the reason
is on**: a reader given every new sentence without its side could not place 73 of 1,613, nearly all of them a fact kept as
the core ("Every gasoline car sold today will be on the road for many years.") with its point moved to the linkage page.
**A half that only backs up the core goes under it, never beside it**, because a Score adds up what is filed side by side
and would count one point twice: of 128 pairs split from reasons that were words only, 79 were one claim and its support,
filed side by side because such a reason had no page. `apply.py` now opens the page. A premise the core needs and does not
follow from ("An unusable check deters nobody") is the step on the linkage page, not a support. Before a step is added to a
linkage page that already has its sentence, read what that page says: three of the last run's repeated a reason there. And word
the halves of a pair apart: reasons on one side that read nearly alike (`similarity.MERGE`) share the worth of one, and four pairs
had been halved only because both halves opened with the same words.
Nothing argued is deleted, and a rewrite that fails `standalone.py` or carries a number the reason did
not have is held and listed. **One claim, one page:** where the core comes out word for word what a finding on the reason's
own page says, `apply.py` gives the reason that finding's source and strength and folds the finding's page into it
(`content/moved.csv` holds the old address, which forwards); where a part says what a page already says, that page is
listed. A folded row's place is filled by the last row, because `atomic/judged.json` names a words-only reason by its place.
Run new sentences past the pages already there (`similarity`) before filing: the word-for-word check misses a rewording.
`atomic/judged.json` records every reason judged with the words it was judged in, and every part split off (`part`), so a rerun
hands out only what is new. Every reason has been judged (December 2026). Of the reasons the first reader of all kept, about 200 looked
compound and were read again; a reason one reader kept as it was, which no second reader saw,
is marked `second_reader: false`, and `batches.py --all` hands every reason out again. A correction a fact-check filed is never handed out: its words were checked as they stand.
Nor is a reason whose page says what it rests on (an `etype`): a fact-check gives a reason that states only facts its source's
strength for the sentence as it reads, and reworded, two of them had left a dictionary's and a court's strength on the inference
drawn from them. A part split off keeps the source its sentence cited and not the date a fact-check stamped on the sentence,
because its own words were never checked and a row that says it was is not handed out to be. The fact-check splits the same
sentences another way (`factcheck/split.json`: the fact a confirmed reason rests on, filed as a sourced finding under it), so
where a reason was reworded to exactly that fact the reason holds the tier itself (`whole` in `split.json`) and no second page
says the same words, and where a split-off part said what a sourced finding on that page already said, the finding stands alone.
Splitting barely moves a truth score, because nothing split off is argued yet: the last 1,225 rewrites moved the truth of 31
of 332 beliefs by 0.005 or more, the most by 0.064, nearly all where a reason now states only a fact the fact-check had
checked and so counts at its source's strength. A Score moves by what each new reason weighs (180 beliefs, 1.06 at most, and
a belief near zero can cross it). **An entry already on a reason's own page may answer a half that became a separate claim:
refile it under the claim it answers.** Two readers of 369 such entries moved 64, among them corrections of a half the
reason no longer states ("Most of the bills do reach spouses and dependent children"). There is no verdict module any more: a
page prints its numbers and does not tell the reader what to conclude from them. The site is one idea per
page: `index.html` is a way in (flowing columns of cards: search, the ranked lists, topics once more than one is filed; the cards come first, and what the site is takes two sentences at the foot with a More link to `about.html`), `lists.html`
says for every ranking what it shows, how it is worked out and why it is tracked, and every card and column that ranks
links there; in tables, columns hold numbers and short labels and any sentence goes on a line under the row's main text. A row
the row rule scores (reasons, findings, predictions, and the reasons on linkage, interest and media pages) has no number
columns at all: `factor_line()` prints its factors on one line under the claim with what they come to at its end (the
owner's proposal, December 2026), and they are the inputs of the rule the page's Score is counted by, so the reasons beneath
a Score add up to it. On a belief or claim page, whose Score counts every reason, that is Truth, Linkage, Importance and
Uniqueness (a finding's Strength last) ending in the row's Total score, and each table ranks by it
(`test_the_weights_under_the_reasons_add_up_to_the_score`); with the truth score's line there, every reason nobody had
argued read 0 under a belief whose Score read 56%. A linkage, interest or media page keeps Truth, Confidence, Linkage,
Importance and Uniqueness ending in the row's Total score too. The factors shrink to their initials with the word as hover text only
where two tables share a screen with a pointer (the page draws that word itself, above the letter, while the pointer is on
the letter or its number or the keyboard is on the number; never a `title`, which a browser shows after a second's stillness
or not at all, and never the help cursor, which the owner read as a question mark where the word should be), and
`test_every_row_multiplies_out_to_the_weight_it_prints` checks that every row can be multiplied out. Everything for a claim
sits on the left and everything against it on the right, in every
section (the owner's direction, November 2026 for the reasons, December 2026 for every pair): every pair of tables goes
through `two_sided()`, which lays its sides beside each other wherever each can have 540 pixels and stacks them below that,
so that number must stay small enough for two to fit the page and above the 450 a prediction's factor line needs in
letters. A criterion's two readings share a smaller grid of their own (`readings()`), strengthen on the left, and a topic
page pairs its columns in one table, the pro column first. A side is half the page, so the tables with a row of figures
(reasons, findings, predictions, costs and benefits, interests, works) print them on a line under each row's text
(`factor_line()`, `figure_line()`), ending with what the table ranks by, and a short table keeps one narrow Truth
column; a figure of several words (a range) may wrap at its spaces, so a long one cannot push a table past a phone's
screen. `test_everything_for_sits_left_and_everything_against_right` reads each row's side from the tables and fails when a
row filed for a claim is not in the left side of its section's pair, under that side's heading, or a row filed against it
is not in the right. `t/<topic>.html` is
one page per row of the third table `content/topics.csv`, laid out section for section like
`templates/topic-template.html`; a topic's cells are rows in `edges.csv` with `page` set to the topic key and a
section from `ise_tables.TOPIC_SECTIONS`, and any cell the topic has no row for is filled from the belief pages
beneath it or left empty, never invented. A topic's `axis` column says what a positive position
means, and is typed only for a topic people take a side on as a whole (Taxes, Immigration, a person); a subject
nobody is for or against (History, Music) leaves it empty, and its page is a directory of sub-topics and the beliefs
beneath, with no continuum and no position printed on its beliefs; a belief's `hook`, `question` and `ask` columns are retired and empty (see "No page carries a paragraph written for it"); the `criterion` and
`falsify` edge sections feed Objective Criteria and the Falsifiability Test. All of it rides along
in the JSON, XML, SQL and SQLite exports (`topic` and `topic_row` tables), but a score still rests
on `page` and `edge` alone. The full list, the interests, the works cited
and the what-to-argue-next queue each have a page of their own. **Every belief in the tables is published, however far along it is, and no drafted argument, reason, or
analysis is ever deleted.** That is the owner's standing rule (quality is ranked, not gated): a belief that meets
`publish.CORE_BAR` (reasons both ways, evidence, objective criteria, predictions or a falsifiability test, costs and
benefits, interests) is complete and comes first in every ranking (`Corpus.complete`, `best_beliefs`); every other
belief is a draft, published with a `draft` mark in lists and under its own title, what it still needs on the filing line at its foot, and
listed in `data/drafts.json`. Improve a weak page by adding to it or by ranking it lower, never by removing it or its
rows. `--complete-only` builds the gated site (complete beliefs and the pages beneath them, a row pointing at a draft
keeping its words but not its link); CI builds everything. The home page's cards flow in columns so a short card leaves no gap; no card spans the page. People take part
through GitHub, because there is no server: every belief page carries an Add link under each table that takes rows plus a
propose-a-belief form (also on topic pages, on the topics list and in the home page's Search card, where a search that finds nothing leads to it), and each is one line on the page (so no table is followed by a box of
empty fields). **A page carries the link and not the form** (December 2026): a hidden form under every table was half
of all the HTML on the site, 219 MB of 667. The forms are written once, to `data/forms.html` (`forms_fragment()`), and
`contribute.js` builds a link's form from that file the first time the link is used, as a popover filled in for the
page, the table and the side. The link keeps the id the form had (`add-argument-agree`). It is a button of one of the
two small forms at the foot of the page (`github_forms()`), which hold GitHub's address, the page and the side once, so with
scripts off it still opens GitHub's issue form with the page, section and side filled in. Only the
propose-a-belief form and the two forms on `media.html` that pick their page from a list stay whole on the page. Never
put a form back on every page; a new kind of form goes in `FORMS` and is built on demand like the rest. Each form is a
plain GET to a prefilled GitHub issue form, and
`contribute.js` shows what reads like the typed claim from `data/claims_index.json` (written by `build()` from the full tables, drafts
included) and stops a post only where the words are the very ones of a claim the page lists: which of two claims that read alike is
the other turned round takes `intake.py`, which checks the issue and makes a duplicate a vote for the claim already there (what is new in it, such as a newer reading, stays on the open issue for the maintainer), and
records a vote in `content/votes.csv` or opens a pull request. A proposed belief has no row pointing at it to carry an `added_by`, so intake records who proposed it in `content/proposals.csv` (beside `votes.csv`, never in `pages`, which names no author on purpose), and `contributors.html` counts Beliefs started from it, the maintainer's line taking every belief the table names nobody for; the belief's page names the proposer and the exports carry it as `proposal`. A belief or row recorded as added by `anonymous` counts for nobody. Every login that proposes a belief, adds a row (its `added_by`) or votes gets a page at `u/<login>.html`, and `content/users.csv` with `user_links.csv` give a person a profile; the one marked maintainer (the owner, Mike Laub) is credited in every page footer and citation. No scorer reads any of it. A vote never moves a score: the page shows the counts on the
heading line after the score badge, and a home card ranks the gap between the vote share and the truth score only once
anyone has voted. Reader-facing pages use plain words;
`test_render.py::TestThePagesSpeakPlainly` fails the build on engine words like "corpus" anywhere but the
method page. `conformance.py` holds the cross-implementation
contract: a small corpus with its expected numbers, the five constants and
the eighteen evidence tiers checked in, so a port in any language can be held to
the same rules without reading this repository's source. Several of its pages exist
because the contract stated a rule the corpus did not exercise, and the SQL port of
that same rule passed conformance while returning a truth starting point of 1.40. A
deliberate rule change means `python3 conformance.py --write` and a reviewed diff.
CI runs the whole suite before it will publish anything.

### No page carries a paragraph written for it

The owner's direction, December 2026, of the paragraphs that opened each group page ("How they are organized: There is no
single body.", "Who speaks for them: No one speaks for all Black Americans."): "Delete all that stupid stuff. I don't want
essays written for each page. I don't want it to be AI summaries. I don't want you to generate paragraphs. I want it to be a
simple template and form that all similar pages share with no differences between any page except what rises to the top of
a specific page based on score results. Remove all commentary, intros, outros like this from every page on the site and
remember never to put them back. Only short explanations with links to longer explanations in templates that are the same
for each similar instance (i.e., group)."

So pages of one kind share one template and differ only in their scored entries. Gone, and never to come back: a group
page's Who They Are (definition, how organized, who speaks for them, how well the record speaks for them) and Looked For
and Not Found; the box of a hook, a question and an ask under a belief's heading; the typed bottom line on a scorecard,
a check table and a work's page; the sentence of commentary after a typed logical form. The cells that held them are
retired: `ise_tables.RETIRED` names them, and nothing read from the workbook or the CSVs or written to either carries
one, whoever typed it and by whatever route (the Reason Outline still reads `Hook:`, `Question:`, `Ask:` and `Bottom
line:`, and files nothing). The sentence of commentary on the labels of a topic's criterion is retired the same way
(`RETIRED_DETAILS`). What they held, by the day it was taken out, is in `_archive/removed-page-commentary/`. `groups/research.js`
no longer asks for them. What a page may say in sentences is its template's: one caption line a section, the same on
every page of that kind, linking the guide. So that the order is the scores' too, every table that shows a score beside
each entry ranks by it (`truth_order`, `test_ranked.py`), except Logical Anatomy, Earliest Found, Score History and a
linkage page's helping arguments, whose orders the guide gives. A structured field a template names (a topic's
definition and scope, a linkage page's one-sentence bridge, an interest's measure and readings) is a cell of the form,
not an essay, and stays one sentence. `test_render.py::TestNoPageCarriesAParagraphWrittenForIt` and `test_groups.py`
hold it.

### What every page shares is written once (`page.js`)

GitHub Pages publishes a site of up to 1 GB, and by December 2026 this one was 770 MB, about 39 KB a claim or belief page
and a claim nobody has argued no lighter than the rest. The owner: "Make pages lighter". A page is now about 23 KB and the
site 527 MB, and nothing anybody wrote was removed: what went was the same words written out on every page. So **a text that
reads the same on every page is never written into a page**. It goes in `page.js` or in the guide, and a page names it:

- **Hover text** that reads the same everywhere (what a factor measures, a column of What Would Change the Answer, a vote)
  is a line of `render_site.tips()`, and a page writes `data-t="<code>"` through `tip_attr()`, which falls back to a plain
  `title` for a text no line holds. `page.js` puts the words on when the page opens. With scripts off a page has no hover
  text and nothing else is lost; the guide says what each figure means.
- **The Scoring Engine** shows Quantity and Value. How each is worked out is one table in the guide
  (`reading.ENGINE_LINES`) and the hover text of the line's name; a new line needs a line there
  (`test_render.py` holds the two to each other).
- **What a score on one of the other kinds of page means** (linkage, interest, media and the rest), and what each label over a
  reason there says, is in that kind's part of the guide, which every section's heading links. Those pages have no Definitions
  part: 3,860 of them once ended with the same 31 to 237 words. A belief or claim page keeps its own, whose terms are typed for it.
- **A link to a GitHub form** on a page holds the form and the fields intake reads, and not the claim in words where the
  page has them beside the link: `contribute.js` writes the issue's title and the new tab as the link is used (`finish()`, `titleFor()`), from the heading
  and the row it stands in. A vote on a factor page, or on a pair of claims the page does not lead with, keeps its title in
  its address, as every link on a list page does. Intake reads the
  fields and never the title, so an issue opened with scripts off files the same way.
- **The names in a page's structured data** are explained by address (`LD_CONTEXT`, `data/ise-context.jsonld`).

`test_render.py::TestPeopleCanTakePart` holds the size of a bare claim page, and the publish fails above 900 MB
(`SIZE_LIMIT`). The answer to that failure is to write a repeated part once, never to remove an entry.

### Consensus (`consensus.py`)

The owner's definition (December 2026): "Consensus is achieved when belief scores stabilize with a sufficient number and
diversity of people verifying the validity of data and the soundness of arguments supporting the likelihood of
cause-and-effect relationships. Consensus is improved with linkage scores and the quality and quantity of independent, blind
scientific studies." A belief page's Consensus section is that sentence as five tests, all needed: the Score within a tenth of
everything filed for 90 days, five people filing reasons, findings or predictions on the page or beneath, none of them filing more than half, nine in ten
findings with the day their source was checked, three in four reasons with something filed on their own page. Linkages argued and
independent studies (how many were blind) stand beside them with no bar. The bars are this site's judgment, on
`method.html#consensus`. It never says people agree, counts no vote, and no scorer reads it (`test_consensus.py`). No belief
passes the two tests about people while one account files everything: never lower a bar to make one pass.

How long a Score has been steady is read from the Score History (`history.py`), the one record of past Scores: a second one was
written the same week and taken out before it was published. A finding that is a study can carry `blind` (double, single, open, not
reported), filed only from the study's own words or its registration.

His second line, "We will use every available algorithm to quantify the validity of each argument, including allowing users to
continually provide and evaluate evidence that an argument is a logical fallacy", is `method.html#every-check`: every check an
argument goes through and which of them change a Score. A new check gets a line there.

### Engagement, and what the home page may show (`engagement.py`)

A page's **Engagement** score is the number of entries filed on it and on every page beneath it, each counted once, plus the
votes cast on it (the owner, December 2026: "Develop an 'engagement' score counting the # of sub-content (arguments,
evidence, etc.)", after a five-word reason with nothing argued under it appeared on the home page: "Any page on the front
page needs to have a high engagement score"). It measures attention and never worth, and no scorer reads it
(`test_engagement.py::test_no_scorer_reads_it`). Every home page card takes the first pages of its own order that clear the
bar (`render_index`'s `add`, `engaged()`): the top quarter of pages of the same kind and never fewer than `HOME_FLOOR`
entries. A card none of whose pages clears it is left off; the full list it links stays whole. Each page shows its own score
among its numbers once something is filed on it or beneath it, or somebody has voted on it, and `lists.html#engagement` explains it.
Visits are not counted, because the site is static files with no visitor counter; counting them would take an outside service that
records visits.

**The home page lists no claim that is losing its own argument** (the owner, December 2026, of a reason with one reason for
it and two sourced reasons against it that stood first under "Short reasons that carry weight": "We can't have stupid
arguments on the front of the page", and "The wording makes it sound like it is a strong belief"). That card ranked by how
many pages lean on a claim and left out whether the claim held up; its first entry had a Score of -0.25. So a claim whose
Score is below zero is taken off every home page card (`argued_down()`, applied in `home_rows()`), whatever the card ranks
by, and the two short cards are named for strength and held to it: a belief or reason is listed there only while its Score
is above zero and its truth score is above 0.50 (`ahead()`; 0.50 is what a claim reads while nothing cited stands beneath it,
and while 0.50 was enough the owner's short Kialo lines would have put "We need liberals." first, on bare reasons), and Short and strong reasons takes the top quarter of
those by Score (`short_reasons()`), shortest first. Every bar is compared at the two decimals a page shows, so a reader
can check it against the page, and the cut is a Score and not a count: every reason whose page shows the Score of the
last one in is in (eight once tied there and the alphabet chose three). **Every list of beliefs shows and ranks by the
Score the belief's own page leads with** (`by_score()`: the Highest scoring beliefs card and list, Short and strong beliefs,
the Scores list, Related Beliefs, every position and every cell of a topic page that lists beliefs; a complete belief before a draft, a tie to the page more of the site rests
on). They once ranked by the belief score, the net of argued weight a page shows under Scoring Engine, which had the
opposite sign on 41 of 332 beliefs. Never rank or label a list of beliefs by it again. The Highest scoring beliefs card
also leaves out a belief that is behind (`behind()`), because it is filled from the few beliefs over the engagement bar. **A belief below zero stays on the cards that say how much is argued, what kind of dispute it is or
how people voted** (Most argued over, Hardest to resolve, the vote cards): 28 of the 65 beliefs over the engagement bar
were behind when that was decided, and a contested belief is what those cards are for. The line at the foot of the home
page says which rule is which in one place (`HOME_RULE`); it once read "a claim only while its Score is not below zero"
under a card that listed a belief at -0.75, and a belief's own page calls it a kind of claim. The Best books, studies and
reports card ranks by a yardstick of the work itself that puts one of the works it can list above the rest
(`home_works()`, `OF_THE_WORK`: influence or quality once one is argued above 0.50 on its own page, else how many beliefs
cite it, else by title with no number, which is where it stands today: three works clear the engagement bar and nothing
separates them, and both yardsticks tried first numbered them 1, 1, 1; works that tie above a fourth it does not show are
listed by title too, `share_first()`) and never by Most accurate, which is turned round for a work filed against a belief: under a title that says best it
had listed a sound study at -0.35 for the side it was filed on. The card leaves out a work its own page
argues below 0.50 for influence or quality, whatever it ranks by (`stands_as_best()`); `media.html` keeps every work. Each entry on both short cards shows its
Score. The full lists stay whole,
nothing is deleted, and a claim comes back the day the reasons for it outweigh the reasons against it. The front page
follows Scores and nobody's taste: the way to take a weak argument off it is a reason against it on its own page.
`test_render.py::test_no_card_on_the_home_page_lists_a_claim_with_more_filed_against_it_than_for_it` holds it. A rule
like this one changes nothing on the day it goes in if every card's first three already pass, and then a test that only
reads the built page cannot fail: the two tests beside that one hold a page to be losing and build the home page again
(`test_a_card_leaves_out_a_losing_claim_wherever_the_claim_stands_in_the_cards_order`). A card may
never be given a title that says its entries are strong, important or true unless its bar checks that.

### The label over a title opens the reasons for that kind of page

The word over a page's title (Interest, Group, Linkage, and so on) is a link (`kind_label()`; the owner, December 2026: "you
should be able to click on 'interest' to have an explanation or even see arguments why we need to focus on interests instead
of positions", on "an 'idea stock exchange foundation' topics page" laid out like other topic pages, with its beliefs and
their scores). `FOUNDATION` names the sub-topic of Idea Stock Exchange foundations that argues a kind of page: Interests,
not positions, for interest, driver and group pages, and One scored page per belief for belief and claim pages, each
holding beliefs with reasons both ways in the owner's own wording from `docs/wiki/` and his older pages. A kind with no
such topic yet opens the guide's account of that page. The reasons for a
design are beliefs like any other, scored like any other, so a design that loses its argument shows it. Add a foundation by
adding a sub-topic and its beliefs to the tables and a line to `FOUNDATION`; never write the case for a design as prose on a
page.

**What the site is for is argued there too** (the owner, December 2026: "develop the meta page for the strength of
arguments related to this forum and how it could and should be used"). The foundations topic has a second new sub-topic,
Uses of the Idea Stock Exchange: whether a political party should tie each platform position to the strength of the
evidence, whether a new party that promises to can win seats, and whether the site should be paid for by advertising. The
home page links the foundations topic from the line under its cards. These are beliefs like any other: several opened with
a Score below zero, because the record of third parties in United States elections and the owner's own earlier writing
against advertising are filed on the side they support. Never raise one by leaving out a sourced finding against it; add
the reasons and findings for it. That holds inside one source too: the two Gallup polls filed for the new-party belief
are on its page with what the same two articles say against the inference (most self-described independents lean toward
a major party; 15 percent say they are very likely to vote for a third-party candidate), each on the finding's linkage
page. **File an outline only after running its lines past the pages already there** (`similarity`): nine entries of the
first filing restated claims the site already had pages for, because an outline filed directly never meets the duplicate
check a contributor's form meets. The rule the home page follows is itself one of them ("A forum that scores arguments
should list on its front page only arguments with more filed for them than against them"), still a draft with no finding.

### A thumb is one click and reports a feeling

The owner, December 2026, of a thumb that opened a GitHub issue: "It shouldn't do that. I don't want to create a new issue. I
just want to say that this argument 'feels true'", and "I'm not saying it is true". So a thumb never leaves the page:
`contribute.js` (`wireVotes`) keeps the vote in the reader's browser and sends nothing. There is no server, so such a vote is
not in anybody else's count, and the note beside the thumb says so and links the GitHub form for a reader who wants it counted;
never raise the figure beside a thumb for a vote nobody else can see. Asked about a
service that counts one-click votes for everyone, the owner said "You would associate a vote with a user" (December 2026): a
counted vote belongs to a named user, so never build an anonymous count. One-click votes tied to a user need a sign-in,
which is built and off (Reader accounts, below). **Who sees a vote is the voter's choice** (the owner, December 2026: "I don't think we need to
keep upvotes or downvotes private. THe user should be able to decide"). He also wants a dating service in which a user can
"prohibit connecting with other users who upvoted specific thing" and move others up a list by their votes or by rankings from
1 to 10. It reads votes and is read by no scorer, and a vote its owner keeps private is never used to block, rank or explain a
match, because a person who vanishes from a list has had the vote revealed. **Two questions, two places** (the owner, December 2026): a thumb
under a reason says "what feels right or wrong to you", and a belief or claim's own page asks "how much you support the belief on
a scale of 1 to 10" (`support_scale`, drawn by `wireRating`, kept in `ise-ratings`); which question is better is argued at
`site-scores-arguments-ask-readers`. No scorer reads either. Every word about a vote says what feels true, never what
is true. The research is argued as a belief (`site-scores-arguments-never-let`), with the findings that crowds can judge well
filed against it. Do not write that split-brain research shows neither half of the brain can tell what is logical: it shows
that people sincerely give reasons that were not the real cause of what they did, in a few patients.

### Reader accounts (`signin.py`, `signin.sql`, `account.js`)

The owner, December 2026, asked for Google or Facebook sign-in so that a vote is not "the clunky GitHub submit-text-looking
tool", then said "Start accounts". They are built and **off until `signin.csv` holds a project**: the file ships with its
heading only, and then no page mentions an account and the site is what it was. Only the build that publishes reads the file
(`build(signin=SIGNIN.read())`, as with `advertise=True`); a test passes settings of its own.

**The names.** The site already had accounts, the play-money ones of the market (`data/accounts.json`, which the Android app
reads), and a trial build of this work wrote over that file. So in code everything of a reader's account is named **signin**
(`signin.py`, `signin.csv`, `signin.sql`, `signin_rig.py`, `data/signin.json`, `test_signin.py`), and only what a reader sees
says account (`account.html`, My account, `account.js`). Never name a file accounts for this.

**Where it is kept.** There is no server, so accounts live in a Supabase project: its sign-in service and its PostgreSQL. A
reader signs in with Google or with a six-digit code sent by email (the same email carries a link), and no password exists
anywhere. At first sign-in the reader picks a name, says who sees their votes (public or private, neither picked in advance),
says they are 18 or over (`age` in `signin.csv`) and may bring in the thumbs the browser kept. The key a page holds is public
by design: `signin.read` refuses a secret key, and no secret goes in the file, a workflow or chat (the owner types Google's
secret into Supabase himself, or uses the secure credential form).

**The rules are the database's**, because anyone can call it with the public key. `signin.sql` is all of it and can be run
again: a reader reads and changes only their own votes, ratings and account; everyone else learns only what four functions
give (`counts`, `tally`, `voters`, `voter`), each of which reads public votes alone; **a private vote is in no count and no
list**, because a count that moves by one gives its owner away; `close_account` removes the sign-in and everything under it;
an account is held to 60 changes a minute and 10,000 votes and 10,000 ratings, and the database stamps every time. `test_signin.py` loads the file into a real
PostgreSQL that `signin_rig.py` starts and throws away, and holds each rule. Those tests are skipped on a machine with no
PostgreSQL and fail on GitHub's runner if it has none, and a new function is closed to visitors until that file lists it.

**A session is never taken from an address.** A second reader told to break the first version (December 2026) could not
read or change another account's votes, and found that the page took any session written after the `#` of its address: a
link somebody made could sign a reader in to that somebody's account, and the reader's votes from then on would be kept
where the other person reads them. So a sign-in that leaves the page (the email's link, Google) comes back with a code, and
the code is good only with a secret the same browser made when it asked (PKCE: `begin`, `finish`). A link opened in another
browser signs nobody in and says so; the typed code works anywhere. Whatever the service, or anyone posing as it, wrote into
an address is taken out before anything is fetched, and `account.html?on=` and `?who=` use only a page's address or an
account's id. Never put back a path that reads a session from an address. **A name is one reader's**: plain Latin letters,
digits and `. ' _ -`, a dot only at the end of a word, and two names that differ only in capitals, accents, spaces, marks or
letters drawn alike (i, l and 1; O and 0; rn and m; vv and w) are one name (`name_key`), because a public vote is listed under
it; names that read as the site, a moderator or the maintainer are kept back from readers (`named`), and the project's owner
gives the maintainer his in the SQL editor. That list will always miss some: a name that gets past it is changed by the owner
in the same editor.

**A third reader, told to break those fixes, could not break the sign-in** and found the edges, all closed since. A reader
writes an account only through `open_account` and `set_account`, which count each try at a name before looking it up and
answer a taken name (`{refused}`, read by `took` in `account.js`) and never raise it: a raised refusal undid its own count,
so which names exist could be asked without end. One change at a time for an account, a removal included (`kept`, an advisory
lock), or a vote put back during its own removal was counted by nobody. **Anybody with an account can vote on any address
shaped like a page's**, so nothing public trusts such an address: the nightly count asks about the site's own pages, 5,000 at
a time (`tally(ids)`; asking for everything, cut to the most voted, let made-up addresses push real ones out), stops with
nothing written on an answer it did not ask for, and a list anyone can open shows a vote only where the site has the page
(`has` in `account.js`). An account does nothing on a page shown inside another page's frame (`framed`).

**What a page does.** `contribute.js`, on every page, knows only a flag on its own script tag (`data-acct`) and fetches
`account.js` for a reader who is signed in, has come back from signing in, or uses Sign in to count it, so a visitor's browser
asks the database for nothing. The repository keeps **counts only**: each night `.github/workflows/signin.yml` asks `tally`
about the site's own pages and writes `content/account_votes.csv`, with no name and no account in it, so a vote made private or deleted leaves nothing
behind in the history. Never write a voter's name or id into the repository. The build adds those counts to GitHub's for what a
visitor sees (`SIGNIN.merged`); a thumb carries GitHub's part as `data-g`, and a signed-in reader sees that plus the live count.
They add to Engagement as GitHub's votes do, and **no scorer reads any of it** (`TestNoScoreReadsAnAccount`).

`signin_trip.py` is one reader's whole trip in a real browser against the real sign-in service. Run it by hand before
anything about accounts is published: its first run found that the pace rule refused the first click after a reader brought
their thumbs in, which no test of the rule alone had shown. Facebook is not built, because the work there is Meta's paperwork;
the task list has every step to switch accounts on.

### A post sent from a phone (`contribute.js` `phoneTitle`, `intake.py` `from_title`)

GitHub's phone app opens the site's links to its forms, keeps the title and drops every field. Both posts the owner sent
that way (November and December 2026) arrived as sixty letters of a claim with no page. So on a phone the title holds the whole claim and
ends in where it goes, `[page section side =category tag row]` or `[belief topic]`, with a `+` when more was typed than a title
carries, and intake reads it when the body has none of the form's headings. A claim too long for a title gets no ending, so a
cut claim is never filed. What a link calls a post ends in the title's only colon, or the label would be filed as the claim. The
whole post is also copied for the reader to paste. The ending and `PLACE` change together (`test_contribute.py` feeds one to the other).
A post that says more was typed stays open, even for a claim the site has already, so what was typed can still be pasted in.

### Advertising (`ads.py`, `ads.csv`, `privacy.html`)

The owner, December 2026: "I want to make money with adds on the side of the page." One advertisement can be shown beside
every page, and **none is shown until `ads.csv` holds a line**; the file ships with its heading only. A line is an AdSense
publisher id with an ad unit's slot number, a page Google's advertising may run on, or a sponsor's sentence and https
address (several sponsors rotate by page, the same one on a page at every build).
**Google's script and its unit go only on a page a `page` line names, and a page is named once a person has read it**
(`ads.google_on`; the line holds the file, `p/<key>.html`, the day it was read and who read it). Until 2026-12-25 a filed
publisher id would have put Google's script on every page, which Google's rules forbid three ways: no ads on
"automatically generated content without manual review or curation" (most claims here were drafted with AI tools and the
About page says so), no script that needs consent on the page that explains cookies, and no ads on pages of links. So
a `page` line names the page of a belief, a claim or a group (`ads.PAGE`) and everything else is refused: `privacy.html`,
the home page, every list, every topic. **Never file a `page` line for a page the
owner has not said he read**, and never call a second reader's check, which is an AI's, a person's. Whoever reads a page
also looks for a listed reason Google bars ads beside (a false claim about an election, a disease or the climate, a line
that demeans a group), because Google states no exception for a page that lists both sides; the advertising belief and the
pages beneath it stay off the list, because a reader's reason there could ask for clicks. A reading is of the page as it stood that day: a
session that files drafted entries on a named page tells the owner, and takes the line out until he has read them. File no
`page` line until the owner says Google's consent message for European visitors is published in his account. GitHub's terms
neither approve nor forbid advertising like this on GitHub Pages ("We do not generally prohibit use of GitHub for
advertising"; the primary focus of a Pages site "should not be advertising"), which has to be said to the owner as unsettled. Every page carries Google's owner
tag, which loads nothing. Words that ask a reader to support the site through its ads are forbidden by Google
("support us", "help keep this site running"): never write one. The build adds the advertisement to each finished page after `</main>`
(`ADS.place`, the last step before the link check), so no page's own writer knows about it: at 1400 pixels and wider it
sits in the margin to the right of the 1180-pixel column (160 wide, 300 from 1560), and on anything narrower it sits at
the foot, because a two-sided table needs the whole column. **The label is plain words with no link in it:**
Advertisements over a unit of Google's, because Google's ad placement policy says "Publishers may only label Google ads
with either 'Advertisements' or 'Sponsored Links'" and warns against a site's own links beside its ads, and Advertisement
over a sponsor's line. The label once read Advertisement with a link beside it over both. Over a unit of Google's the
label shows only once Google marks the unit filled (`data-ad-status`), and a unit Google found no ad for is taken off the
page; never hide the unit itself while it waits, because Google makes no ad request for a unit set to `display:none`. The way to `privacy.html` is a
line at the foot of every page (`ads.foot`), added with the advertising and outside `<main>`, so nothing between a page's
opening and closing `<main>` changes when advertising is turned on. The advertisement is not printed and does not follow
the reader down the page. An ad unit and a sponsor can both be filed: the unit takes the pages named for it and the
sponsor every other. The owner will open `ads.csv` in a spreadsheet, so it is read as one saves it
(a mark before the first column's name, a space or a capital in a cell, Windows-1252 letters where the bytes are not
UTF-8, semicolons or tabs between cells, empty cells past the last column); a kind typed with a space after it was once
read as a sponsor with no words, and a file saved a way that cannot be read stops the build with what to save it as,
which covers many, not all, of the MS-DOS and Macintosh saves whose accented letters would come out as others.
**Only the build that publishes carries advertising** (`build(advertise=True)`, which the command line passes and no
test outside `test_ads.py` does): the tests that hold the site's own wording read every built page, and a sponsor's sentence with a dash or the word
"row" in it would have stopped a publish over a word no rule forbids an advertiser. A publisher id with no slot loads
Google's script on the named pages and draws no unit, which is what AdSense's own Auto ads need. That script is Google's Auto ads code with
or without a unit, and with Auto ads on in the account Google places advertisements of its own, inside a page's content
included, so once a page is named `privacy.html` promises only what the build holds, says who decides the rest
(`ad_notes()`) and carries what Google's publisher policy says a privacy page must disclose; the owner leaves only the side rail format on in the account. `ads.txt` is written beside the pages when
an id is set, but an ad network reads that file at the top of a web address, and the pages are published one folder down,
so the publish workflow also runs `python3 ads.py top _site`, which writes `ads.txt` at the top of the published folder
and adds Google's owner tag to the page that stands there. This site is still a folder of `myklob.github.io`, and AdSense
takes no address with a folder in it. It does take a name under a public suffix, which `github.io` is, so
`myklob.github.io` itself could be tried, but its top belongs to a repository that does not exist and Google's own pages
disagree about it; an address of the site's own is the sure way. `ideastockexchange.org` is the owner's and shows his
WordPress.com blog, and it stays there (the owner, December 2026: "Keep both"), so this site needs a name beside it (`tasks.csv`, the
advertising line, has the choices). `privacy.html` says what
the site records and what runs today, from the same file. **An advertisement never reads or moves a score, a ranking or
what a card lists**: nothing but `render_site.py` imports `ads.py`, which imports no module of the site's and names no
file but its own, and the builder hands it only a finished page's file; `test_ads.py` holds all three by what each file
imports and calls, not by searching for one spelling of an import (a search for `import ads` passed `from tally import`
and `import zlib, tally` alike). The owner's earlier
writing argued against ranking for revenue ("Can't buy rankings (no ad revenue motive)"); that is why the firewall is a
test, and those words are filed as reasons to disagree on the advertising belief's page. No secret goes in `ads.csv`; a
publisher id is public by design. The owner chose AdSense on 2026-12-25; the first line of `tasks.csv` says what is done and what waits on him.

### Product pages (templates only so far)

The owner, December 2026: "I think we will make more money on the product analysis portion of the website. Can you do more to
develop that? At least the templates?" Three templates share one form: `product-category-template.html` (the best product for
a use, the page a shopper looks for first), `product-comparison-template.html` (product A or product B, where agreeing is
choosing A) and `product-review-template.html` (one product). Each title is an ordinary belief, so a product's Score is
counted by the rule every Score is and there is **no product scoring rule**: the 70/15/15 blend in the unpublished app is not
to be carried over. Criteria are fixed for the use before any product is entered. **No score, ranking or order reads whether
a product pays**, a product that pays nothing is listed and linked on the same terms, each seller row says whether its link
pays, `(paid link)` stands beside every link that does, and no sentence reads as if this site tested anything. The templates'
notes hold those rules with their sources; `tasks.csv` has the steps. No product type is filled until the owner names one.

**The address is on hold** (the owner, the same day, after choosing the free debate.ideastockexchange.org: "I want to work
out some more kinks before I pay for an address"). `address.py` holds the site's address: the publish workflow passes the one
GitHub serves, everything else uses the first one, and a pasted address of either kind is read as the site's own. Never write
the address out in the builder; use `address.SITE`. The vocabulary's `ise:` prefix stays at the first address on purpose.

### The views (`views.py`, `market.py`)

The same beliefs are published five ways, each a list page for one question, joined by one line of links at the top
of each: `all.html` (scores), `costs.html`, `invest.html`, `bets.html`, and `resolve.html` with its
three parts `motives.html` (interests), `gain.html` (mutual gain) and `factors.html`, each headed by the word its links
use (`test_render.py::TestNothingIsSaidTwiceAtTheTopOfAPage`). **A line of links is links and nothing else** (the
owner's direction, December 2026: "people don't care about the ways, just have boring simple links"): no label in
front of it, never the same words twice on one page, and no reader-facing text calls the lists "ways"
(`test_views.py::test_a_line_of_links_is_links_and_nothing_else`). A belief page's line goes to the parts of that page,
not to the views, in the owner's words from his template of 2026-03-30 (`BELIEF_PARTS`: Arguments, Evidence, Criteria,
Assumptions, Cost-Benefit, Interests, Values, Resolution, Definitions), in page order and only for parts the page has.
It once named the five views twice, for the page and for every belief, under "This belief, five ways". **A view prints only what the
belief page prints.** `views.py` regroups factors the scorer already computed and adds no rule: logical validity and
verification are the two parts the scorer averages into a page's truth, read from it with their weights; a belief's importance
is the importance-page rule on the interests it lists; linkage and importance belong to a use of a claim, not to the
claim. A number with nothing behind it prints grey; a number that does not exist prints blank, never a constant.

**A page shows first and explains at its foot** (the owner's direction, December 2026: "we always want explanations at
the bottom and short linked to further explanations", and each part of a page should be "self-evident with headings and
stuff and minimal explanation"). A list page is a title, one line under it (`deck()`), then the list. **No page opens by
counting what it holds** (the owner, December 2026: "I hate your intros that count the # of things on a page", of "The 197
kinds of post the site takes"): the line under a title says what the page is for, a `<p class="facts">` line gives facts a
reader acts on (what is ranked, what is left out), never a tally of the page, and a "see all" link names the list without
its size (`test_views.py::test_no_page_opens_by_counting_what_it_holds`). A cut list's Previous and Next bar says where the
reader is in it ("Beliefs 1 to 100 of 246"), which is a place and not a tally, and stays; the line over a list cut into
parts (`part_links()`) is links to the parts, never how many each holds. What the list means comes after the last table, as short notes side by side (`about_list()`,
`about_foot()`), ending in links to `lists.html` for the longer account and to the method page for the rule. `about.html`
is the side page, questions and answers beside a map of the site, and `help_line()` links both from the foot of every
page. Never open a list or a reference table with a paragraph, and never hold explaining text narrower than its column:
the blank right side the owner objected to was a 720px cap on `.lede`. On a belief, claim or work page the note on
how to take part (`take_part()`, under 60 words, linking `reading.html#take-part` for the rest) is the first thing under the
Contribute heading at the foot for the same reason, and the line under the heading holds a draft's mark and no
explanation. "Votes never move a score." stood there on every page until the owner (December 2026) said "I want to move all
explanations like this to the bottom or keep them in context. It is weird to say this, and not have it be near the discussion
of the vote": it is now `votes_note()`, under how to take part, in terms of what is popular and what is strong, linking
What a vote says in the guide, which links Votes vs the analysis. How a claim's kind was read moved the same day into the panel the Score opens.
**How a page is filed is a quiet, right-aligned line at its foot** (`filed_line()`, `.filed`; the owner, December 2026, of a line
that opened "Dewey 791.4": "it needs to be more in the background, right justified or at the bottom of the page"): Dewey, the kind
of claim, the position on the topic axis, what a draft still needs and who proposed it. Whatever is left under a title is short,
grey and right-aligned, and so are captions and totals under the tables, by one CSS rule. A prediction's deadline stays under its title
on a line of its own (`.due`), because the claim cannot be judged without it. Under a belief's heading sits one line of links with no
label (see The views below). Two sessions answered the owner's objection to "This belief, five ways" at once: one
relabelled the two lines This belief and All beliefs, the other dropped the second line and both labels; the merge kept
the second, because the owner named the repetition itself ("duplicating the same thing twice") and asked for plain links.
**Nothing is said twice at the top of a page, and nothing is printed on every page alike** (the owner, the same day:
"Fix all these types of problems"). The trail stops at the page above, because the page is the heading under it; the
line under the heading names neither the topic nor the page a claim is used on, which are the trail's last links, nor a
work's kind, which is the label over its title; there is no box under a belief's heading (the hook, question and ask once typed for it are gone with every other sentence
written for one page), no fixed promise or "If you disagree, this page has a column for you."; the home page is
headed by the site's name, not a slogan; and a heading the owner's template names keeps his words, from his template of
2026-03-30 where it names them: Foundational Assumptions (sides Required to Accept This Belief / Required to Reject This
Belief), Cost-Benefit Analysis (Potential Benefits / Potential Costs), Short vs. Long-Term (Short-Term (0-2 years) /
Long-Term (5+ years)), Core Values Conflict, Interests and Motivations, Shared and Conflicting Interests, Resolution
(his grouping of Best Compromise Solutions, Best Alternative to a Negotiated Agreement (added December 2026: what each side
does if nothing is agreed, read by no score), Primary Obstacles to Resolution and Biases (Affecting Supporters / Affecting
Opponents), which follow it a level down and come after Advertised vs. Actual Motivations and Dispute types; the two
sides of a pair under one of those are a level below it again, `two_sided(level=5)`), Supporting
Laws / Contradicting Laws, and General to Specific Belief Mapping (Upstream (More General) / Downstream (More Specific)).
The belief template, the rules doc and the React page's headings use the same words and the same order.
Each word in the line of links under a belief's heading opens a heading that says it
(`test_each_link_under_a_beliefs_heading_opens_a_heading_that_says_its_word`).
Sessions had renamed all of these (December 2026). Three labels keep other words on purpose: the obstacle sides For
supporters / For opponents, the media sides Supporting / Weakening, and a work page's The Strongest Case Against What It
Carries, because his "Leaves Out" would claim something nobody checks. "Interests, Not Positions" stays: it is his phrase,
from his wiki page "Focusing on Interests, Not Positions". A link says the heading of what it opens, and a list is headed
by the words every link to it uses (the predictions list is Predictions, the method page Method;
`test_render.py::test_a_list_is_headed_by_the_words_every_link_to_it_uses`).
A label says what it holds (the same instruction, read for labels): no slogan or teaser, no count built into a fixed
name ("in three parts", "The five steps" over six rows), no metaphor the note under it has to decode, no two look-alike
labels doing different things, and a finding, prediction or work is never labelled an argument or a reason.
`test_render.py::TestNothingIsSaidTwiceAtTheTopOfAPage` holds the top of every page to it. A printed page ends with the
site's name and address and no sentence about the site.
On a topic page each section's caption
follows its table, then the link to the longer account: a topic section is a heading and not a `<section>`, so
`blurbs_below` cannot move it, and `explains()` in `render_topic` holds it until the next section opens. Only the topic's
own typed line (Positive means, Core split) sits above a table, and what the metrics mean is in notes beside What this
page does. In the site's own words a page shows, lists or gives; it never "prints" (the Reason Outline's printout is the
one exception), and that holds for `reading.py` as for `render_site.py` and `method.py`. Logical validity is "the
argument-based score" and verification "the test-based score", in those words, and neither is defined as the mirror of the
other. `test_views.py::TestAPageShowsFirstAndExplainsAtItsFoot`, `test_render.py::TestThePagesSpeakPlainly` and
`TestATopicPageCarriesEveryPartOfTheTopicTemplate` hold all of it. Left as they were: the how-to documents `grouping.html`,
`outline.html` and `reading.html` open with a summary paragraph (full width), and the files in `templates/` still write each
caption under its heading, which the built pages move.

The build's link check (the end of `render_site.build`) fails a link whose file was not written and a link that names a part
of a page (`#id`) the page does not have, which a browser opens at the top of the page without a word (Rule 5 counts that as
broken). It found 16 beliefs linked at an Interests section their page leaves off, so a link to a section a page may not
carry goes through a helper that asks first (`at_interests()`), and `test_gates.py` plants one of each kind of dead link.

**The Scores list is a hundred pages to a file** (the owner, December 2026: "the page has so much stuff it would take too
long to load", "bring in the top pages and have you push next"). As one table of 7,144 pages `all.html` was 6 MB and
115,000 elements, and a mid-range phone took 12 seconds to lay it out; a file of a hundred takes half a second. Each kind
of page has a list of its own, the highest Score first (books, studies and other works by Truth, the number their column shows), ties going to the page more of the site rests on, complete
beliefs before drafts (`scores_order`). The list opens on `all.html` and runs on through `all-2.html`, `all-claim.html`,
`all-claim-2.html` and so on (`scores_pages`); Next runs from the end of one kind into the next, so a reader without
scripts still reaches every page. The box above the list cannot search what is not on the screen, so it reads
`data/scores_index.json` (every page's words, key and the file of the list it sits on) on the first word typed and fetches
only the files its matches sit on (`FIND`). `test_render.py::TestTheScoresListComesAHundredAtATime` holds every file to a
hundred pages and the index to the lists. A list that grows the same way gets the same treatment, never one long table:
**every list that names every belief, prediction, interest, work or contributor is cut the same way** (`LIST_PER`, the
owner's "fix all these types of problems"). `chain()` cuts any list into files (`stem.html`, `stem-2.html`, ...; a
group's name and order ride along), `pager()` draws the one Previous and Next bar above and under each table, `list_title()`,
`list_head()` and `list_h1()` the tab title, trail and heading of each file (a later file is headed as its tab is, "Betting:
Predictions, page 3", because its trail ends at the file the list opens on and a heading that only repeated the trail would
say nothing: `TestNothingIsSaidTwiceAtTheTopOfAPage`), `one_list()` a list of its own or its one empty file, and
`list_files()` a whole list page file by file (head, deck, the section with its pagers, the notes at the foot). The views (`costs`, `invest`,
`resolve`, `motives`, `gain`, `factors`), the ranked lists (`best`, `contested`, `hardest`, `compare`), `bets` and
`predictions` (`flow_parts`), `interests` (`stake_pages`; a group that runs over a cut is "X, continued", and a link to a
group goes through `stake_href`), `contributors` and the list of works all return `{file: page}` and `build()` writes each.
A section that does not grow (the category totals on the costs view, the accounts on investing) sits on the first or last
file only, and a `rest_list` on the last. The list of works (`media.html`) is a way in: each kind ranks its `YARD_SHOWN`
best under every yardstick, and every work of the kind by title with all its numbers is on `media-<kind>.html` and on.
The home page's search box reads `scores_index.json` too, and the vocabulary page names a page from its own
`p/<key>.json`, so no page loads the 4 MB `pages_index.json` or the 2 MB `claims_index.json` to show a line; both are
still written, for the Android app and the duplicate check in the forms. `test_render.py::TestNoPageGrowsWithTheSite`
is the backstop: no page outside `p/` but the four reference pages may hold more than a file and a half of rows or weigh
more than 250 KB. A test of a list reads every file of it (`test_paging.follow`), never `stem.html` alone.

A cost or benefit is filed under a category by the words of its unit (`views.RULES`, printed on the method page), and
a unit the list does not know is Other. Expected values are added only inside one unit. Do not "fix" a column of
mixed units by converting; the conversion rate is a claim somebody has to argue. **A net needs an estimate
on both sides, in the same unit**, and a total with nothing priced behind it is blank, never 0 (`estimated`): in December
2026 all 11 nets given for a whole belief were one estimate less nothing, on pages listing costs or benefits nobody had priced.

`market.py` is play money and sits behind the same firewall as the app's market layer: scores go to it and nothing
comes back. A share costs the truth score, so money never moves a price; a bet is a pool on a dated prediction. The
ledger is `content/stakes.csv`, written by intake from the stake form and absent until the first stake.
`test_market.py::test_no_scorer_reads_the_ledger` scans the scoring modules for it. If a market-set price is ever
wanted (the app uses LMSR), print it beside the truth score as a second number; do not replace the price.

**Betting on a Score is a core feature, and it runs by the calendar month** (the owner, December 2026: "make this a core
feature, further develop it mathematically, and better define and explain the schedule"; "we end all bets by the end of
that month"; "people would be betting on whether, given the existing algorithms, page design, and other factors, the
score will go up or not"). Every belief and claim page has two links, higher and lower (`score_bets()`), a bet is ledger
kind `score`, and every bet placed on one page in one month is one pool (`market.py`). Every day is a UTC day:

- **The 1st.** The rule for the month is in force. A page's line is its Score as the month began: everything filed before
  the 1st (`market.filed_before`, `render_site.opening_of`), at the two decimals a page shows. It is counted when the
  pool's first bet is recorded and carried on every row of the pool (`line`, `rows`), and the page shows it before
  anybody has bet (`opening_scores`). Bets open.
- **The 1st to the 15th.** Bets are taken (`market.LAST_BET`, `takes_bets`). Intake refuses one sent later (`bets closed`).
  A bet on the last day would be placed with the answer nearly known and take a share from everyone who bet before.
- **The 15th.** Bets close. The change proposed for next month's rule is shown beside every Score (`next_rule.py`,
  `beta_scores`).
- **The 25th.** The proposal is no longer changed (`next_rule.LOCK`).
- **The last day.** Every pool settles (`market.due_of`). Once it is over `marks.py` writes the Score to
  `content/marks.csv`, from the tables as they stood when the day ended and by the code that stood there, and never
  rewrites it (`.github/workflows/marks.yml`); a page that was gone that day is recorded as gone.
- **The 1st.** The proposal becomes the rule, in the same change that empties `next_rule.PROPOSED`.

**The Score a pool is paid on counts each entry by the days it has stood**: a seventh for each day, the day it was posted
and the last day both counted, and in full from the seventh (`market.stood`, `FULL`, `Corpus.stands`, `history.settled`).
An entry posted on the last day counts a seventh, so what decides a pool has been on the page long enough to be answered.
A war that ends that day and an issue's month-end Score are the same number, because all three share one line of
`marks.csv`. The Score a page shows never has this weight on it: `Corpus.stands` is None in every build, and
`history.scores` is unchanged. **The whole pool goes to the side that was right, in proportion**: with H on higher and W
on lower, a dollar on higher pays (H + W) / H; p = H / (H + W) is the pool's forecast that the Score rises, and somebody
who thinks the chance is q expects q / p - 1 a dollar, so a bet pays only for being more right than the pool. A Score that
ends exactly on the line, a page that is gone, or nobody on the right side returns every stake.

**Whoever posts can win. Never put back a rule that keeps a bettor who posted from winning** (the owner, December 2026:
"Yes. Posters can win. That is the whole point. TO motivate people on both sides of the issue to have a reason to punch
holes in bad arguments, to do the work of detailed analysis. Remember that."). Such a rule stood until then ("Nobody wins
by posting": a winning stake returned with no winnings, a bet refused from an account that had posted) and is gone from
`market.py`, intake, `marks.py`, `marks.csv` and every page. The owner's reasoning, which is also filed as reasons on
`prediction-markets-let-people-bet`: a smart bettor knows what arguments people will make, so a smart bet is on the truly
better idea; a site that a bad argument can move is a site with a fault, and bets are where the fault shows; and it
"wouldn't be the case if thousands or millions of people were using this site". **Never tell the owner again that
posting to move a Score is manipulation to be prevented**: say what the rule does and let the pools show its faults.

**How Scores are counted changes on the 1st of a month and at no other time.** A session that wants to change the rule
for a Score files the change in `next_rule.PROPOSED` before the 25th (the month it would take effect, the module and
name of the number, the value, one sentence, the page where it is argued) and makes it on the 1st. From the 15th the
build counts every Score a second time with the proposed number in place (`next_rule.trial`) and the bet line says what
the Score would be. A change that is more than one number is tried on a branch and merged on the 1st. Mending a fault
inside a month is still allowed, and `recount.py` (below) moves each pool's line by what the change did, so no pool is
decided by it; say so to the owner when it happens.

**Proposed for 1 February 2027: a reason on a uniqueness or importance page counts from the day it is posted**, as one on a
linkage page does (from the owner's "we would need similar ways of saying the same thing and group other arguments" and "It
doesn't matter if it would reduce"). `tally.FROM_THE_DAY` names the kinds of page that count so, linkage alone until then, and
`next_rule.PROPOSED` holds the longer list. Both wordings of every page that explains it are written and chosen by that one
name, `test_tally.py` holds both rules, and the task list has what to do on the day. One reason nobody has answered that an
argument repeats another halves its Uniqueness; one that it is a side issue takes an Importance of 0.50 to 0.25, and one
that it goes to the heart of the question to 0.75. Arguments worded nearly alike keep sharing the worth of one until somebody
files that one is a new point, so that opening an empty page never raises a Score. No truth score reads any of it, and a
work's importance, which no Score reads, keeps its interests alone. `Corpus.from_the_day` says which pages count;
`integrity.READ_THROUGH` already refuses a loop through a reason on an importance page.

**The bets are play money until a page is steady** (the owner, December 2026: "For now, we will only allow play money
until we reach a certain level of stability", and of real money, "we only allowed betting on those beliefs that met
certain criteria for stability, number of users, number of arguments"). `market.READY` is the bar, this site's judgment:
25 accounts filing on the page or beneath it, none with more than a quarter of what is filed, 50 reasons, findings and
predictions, and three monthly pools paid. `ready_of` reads it from the Consensus counts and the ledger. No page meets
it, so no page words its Score for an exchange today. Never lower a number of the bar to make a page pass.

**A stake of any kind is corrected only on the day it is made:** an edited stake form replaces its stake that day and is
refused after it (intake's `stake stands`), or a player could price shares again at a later day's price or take a bet
back out of a pool once the Score had moved. Its issue is closed as soon as the stake is recorded, so `intake.yml` reads
an edit to a closed stake and to no other closed form. A form counts by the day it was sent: a run that failed and is
started again days later still takes the bet into the pool of the month it was sent in, whose line does not depend on the
day it is read, and refuses it once that month is over. A page is read long after it is built, so the bet line names the
month and its days and never says "today" or "next month" (`bet_month`, `bet_days`), and a test of what a page says
about a month's bets builds the site as of a fixed day (`test_market.built_on`), never the clock. The record of Scores
is kept apart from the Score History, which is counted again when the rule changes, because a bet is paid once. No
scorer reads the ledger or the record of Scores (`test_market.py` scans for both).

**A page shows how its Score has moved** (Score History, `history.py`; December 2026, from the owner's war of ideas, which "start[s]
from scratch with today's belief score", and section 11c of his page rules). Each day a belief or claim page's Score changed has a
line, latest first: the Score when the day ended (UTC), the change, and what moved it, with a drawing above the table
(`history_section`, `history.chart`, the readout under the pointer in `page.js`). A page whose Score has never moved has no such
part. The record is `content/history.csv` (only the days a Score changed) and `content/history_days.csv` (which version of the
tables each day was read from, and how many entries they held). **The nightly job writes both and nobody else does**, so no pull request touches them. Nothing is
measured on the day: the repository holds every version of the tables, so a day is worked out afterwards from the last version the
default branch held before it ended that can be read, and a night the job misses is filled in by the next. A version that cannot be
fetched stops the run; it is never taken for one that cannot be read, or a failed download would drop a day for good. **Every day is counted by the rule in
force now.** Each run first works out the last recorded day again; where any Score differs the rule has changed, and every day is
worked out again (under a minute for the first 20), as it is on the nights that begin a Sunday and a Monday, for a change in the rule that the last day does not show. So a line is always something filed and never a change in how Scores are counted, a
session that changes the rule has nothing to do here, and a past Score can differ from the one the page showed at the time, which
the guide says. A Score is a sum, so a change splits exactly into the entries that were filed, taken off, or came to weigh more or
less, with a recorded result as one part of its own; the split reads `entries_json`, so a new factor on an entry's line or a new
kind of entry has to reach `entries_json` and `history.FACTORS`, or the entries no longer add up to the Score and `measure`
refuses (`test_history.py`). `history.scores(content)` is what the job asks **every earlier version** of the site for its Scores with, so its name, its argument and what it gives back never change. The ones that moved the Score the way it went are named first; where more than four entries moved it,
three are named and the rest are one sum. An entry is followed by the page it lists, and by its place in its table when it has none; a change names every figure on
its line that changed, and a result says how much of the question it settles. `api/v1/history.json` gives every belief's Scores by day, all counted by one rule, with its `steady_score` beside them, the one
to keep for a game with a number of its own (below); `p/<key>.json`
carries each page's own. Scores that moved most (`moved.html`, with a home page card) ranks the beliefs by how far their Score went
over the 30 days to the last day recorded, the furthest first whichever way it went. Both Scores on a line come from the record and
are headed by their days, never the Score of the build: until the nightly job has worked the past out again, a changed rule would
show there as every belief moving. No scorer reads any of it.

**Kalshi and Polymarket get the site's questions, and nothing comes back** (`exchanges.py`; the owner, December 2026, asked
for "kalshi or polymarket integration"). Neither exchange lets a site open a market: both take suggestions and decide what
to list (their own help pages, read 2026-12-22 and linked from the method page). Kalshi asks for a title, the case for it, a
settlement source and a close date; Polymarket for a title, a resolution source and evidence of demand. A dated prediction
already holds all of that, so the page of every prediction that has a day, has not come due, has no outcome recorded,
says how it is checked and is not linked to a market on both exchanges already has a part headed Market Question (`market_question()`): those cells as text to copy, a link to
Kalshi's instructions (its form needs a signed-in account and takes no filled-in link), a post on X that tags Polymarket,
and a form that links a market. Nothing in it is written for the page, and every one is in `data/market_questions.csv`. A
market that already asks a page's question is a row of `content/markets.csv`, added by the `market` issue form through a
pull request so somebody reads the market before the page shows it; it is shown among the page's numbers as On Kalshi or
On Polymarket and under the prediction wherever it is listed (`on_exchanges()`, `market_line()`). An address is https on the
exchange's own site or it is refused (`exchanges.fault`), by intake and by the build. A market is linked only when its own
rules, not its title, would settle the page's question: the same measure, the same line and the same day (the bar on the
method page). A market that has closed is not linked;
what happened is recorded from the primary source. `kalshi.com` answers a script with a bot checkpoint, so a Kalshi address
is confirmed another way (a search index) and never by getting past it; `polymarket.com` answers 200 for any address, so the
page's own title is checked. **A linked market's price is shown by the exchange and never copied.** A link to a single
market on Polymarket (`/event/<event>/<market>`, `exchanges.card`) has a button, Show its price, that opens the card
Polymarket makes for other websites, without its trade buttons (`price()` in `page.js`); nothing is asked of Polymarket
until it is pressed, and `privacy.html` says so. An address that names an event of several markets has no button, because
the card would show the first of them. **Never read Kalshi's data through its API**: its developer agreement
(`exchanges.TERMS`, section 3, read 2026-12-27) limits it to a member's own trading and forbids storing it or showing it to
others without written authorization, so a Kalshi link is a link and its markets are looked for with a web search. (Three
findings filed before this was read quote a price from it; the unpublished app's `scripts/sync-external-markets.ts` would
read it, so do not run that.) No price, volume or outcome on an exchange is read by any score, and no scorer imports the
module (`test_exchanges.py`). **A Score is offered as an exchange question only for the issues of `content/issues.csv`**
(see below), and only once the page meets `market.READY` (above), which none does yet. Whether an exchange should list one
is argued at `prediction-markets-let-people-bet`.

**What should happen** (`issues.py`, `should.html`; the owner, December 2026: Kalshi and Polymarket "just bet on what will
happen. I want to have our site argue about what SHOULD happen", on "the 5 main issues on these sites", and then they "could
even bet on the score of what side will have the best score"). `content/issues.csv` has one line a market: the issue, the page
that argues what should happen, the exchange, the market's address and title, its closing day, and the dollars bet on it on the
day somebody read it. Issues are ranked by those dollars added up and never chosen by taste. The page lists each issue with its
Score, the strongest argument each way, its markets (Show its price for a single market) and the two play-money bets; then
every page a market asks the question of beside its Truth; then predictions that missed. Read dollars from Polymarket by
hand or its public event list, never from Kalshi's API. **Never take an issue off the list**: its page can offer a question that
settles on the last day of next month (`issues.day_for`, the day the site's own pool of that month settles), and `marks.py` writes the Score down at the end of every month only for a listed issue.
Truth is not a probability and a gap from a price is not investment advice; the page says both. What "should" means for a party
is argued at `what-political-party-do-means`. No scorer reads any of it (`test_issues.py`).

**A war of ideas ties a game to a Score, and nothing comes back** (`wars.py`, `site_api.py`; the owner, December 2026: "an
API that would let people have a 'war of ideas' that allows them to start from scratch with today's belief score (about god
or anything else) and if the score goes up their game's player's strength score would go up"). His own account of the game is
in an early note of his, "Battle Field of Ideas": a player goes "looking for the idea that he thought was the best", and
"maybe once a day, your game would download the strengths for your character from our database". The site has no server, so
the API is files written at every build under `api/v1/` and served to any origin: `index.json`, `beliefs.json` (every belief
with its Score), `history.json` (every belief's Score on each day it changed, and its `steady_score`, for a game that keeps its own starting line), `wars.json` and `wars/<number>.json`. A war is one row of
`content/wars.csv`: a belief or claim, the day it started, the Score the page had that day and a last day when it has one. The
war form (`war.yml`, the link among the numbers on every belief and claim page) starts one, and intake writes the row straight
to the default branch as it does a stake, because nothing typed reaches a page (`process_war`); a war is known by its number,
the number of the issue that started it. **Both sides start level**, which is the "from scratch" of the request: a Player
strength of `wars.BASE` (1,000) each, the side for the belief gaining `wars.PER_POINT` (100) for every point the Score has
risen since the start and losing it for every point it has fallen, the side against it the opposite, neither below 0, Scores
compared at the two decimals a page shows. The two numbers are a judgment about what makes a game, set from a measurement:
one reason added to a belief moves its Score by about 0.25 to 0.33 and one finding by about 0.8, so a reason is worth about
30 of a side's 1,000. A war with a last day is fixed at the Score `marks.py` writes down for that day, in the same file as a
bet's, so what was filed in its last week counts by the days it has stood. **A war is fought by posting**, and a bet on a Score can be won by posting too: a strength moves only with
what is filed on the page or beneath it (such as a reason, a finding or a prediction added, a source named for one already there, or one taken off),
and what is added is argued down like anything else. An edited form does not move a starting
line, one account starts at most three wars a day, and a second war over the same page with the same last day on the same day
is the first one. Each war has a page (`w/<number>.html`, `render_war`: one template, the two Scores, the change, both
strengths, what a change in how Scores are counted did where it has met one, and what was added while it ran, nothing written for it), the list is `wars.html` (written only once a war exists, so every link to it asks first)
and `api.html` documents every address and field from the lists in `site_api.py`, which `test_wars.py` holds the files to in
both directions. What was added (`added_since`) is every entry a Score reads that was filed on the page or beneath it while the
war ran, on the side of the war it was filed for, and on both where reasons on each side rest on the page it was filed on. The
pages looked under are the scorer's own (`rests_on`, which a test holds to `Model._reads` on every belief), and the sides are held to
the way taking an entry off moves the Score, which is the same thing until a result is recorded or a reason counts below 0: both cases
are said in the guide. It rests on entries only ever being appended, so never put a new entry anywhere but at the end of the table. A war keeps its page and
its file when the page it is over is folded into another or gone, because a game has the address; one still running then has no Score to compare. **`api/v1/` is a promise**: an address or field under it is never removed, renamed or changed in meaning; a
field may be added; a breaking change goes under `api/v2/`. The number is always "Player strength" in full, because
Strength already names a finding's evidence strength, and columns read "Score at the start" and "Score", never "today". No
scorer reads a war or imports either module, and a war moves no number on any page (`test_wars.py`). The unpublished app's
"Battlefield of Ideas" prototype is a separate thing and is not wired to this.

**A change in how Scores are counted decides no war and no bet on a Score** (`recount.py`, `content/recounts.csv`; December 2026). A war and a
pool hold a Score against the one written down when they began, and one change in the rule can move every Score with nobody having
filed anything. Counting both ends again by the new rule is not enough, because how far apart they are changes too: one belief's
fall over 33 days read 12.89 before December's linkage change and 5.97 after it. So this does what a stock market index does when
one company in it is replaced by another: the same tables are counted both ways, and the difference is left out. It comes off a war's Change, and so off both
sides' Player strength, and is added to the number a pool has to beat. **Each change is measured where it was put** (`history.Chain`): the
tables the pages last showed before it, counted by the code before it and by its own, each version's code taken out of the repository and run in a
process of its own (`Repo.count`). So what was filed counts by the rule a page first showed it by: what was filed before a change stays as it was
counted then, and what is filed after it counts by the new rule. A war or a pool goes on from the version it began from (`commit` in `wars.csv` and `stakes.csv`), or from the one the last
run that counted it had in hand, which a run names in its commit (`Counted-from:`): never drop that line from the message. It meets no change made after its last
day. A pool is named by the version it opened from (`began`), because a bet corrected on its own day opens its pool again. Each is dated by the
day its form was sent, or the day the tables it was read from were put there where that is later (`intake.Git.day`). Where what a change
did to one of them cannot be told, the job writes nothing, settles nothing and ends with an error that names it (`history.Stopped`) and gives the line of
`recounts.csv` a person can tell it with. One whose line names no version stops it too, and one whose page is gone holds nobody up until the page is back. Each
run goes on from what the last one left in the job's three files, whatever anybody has done to them since (`history.taken_up`), so a line lost from `recounts.csv`
comes back. Never take a wrong one out: put its two numbers right and empty its `tables`, which makes it a person's, and the job writes over none of those. Nothing filed after a last day has a part in what a change did to a war or a pool that ended on it. A
belief's lines are for a game with a number of its own, and come from the last day recorded, by the record and by the new rule:
`steady_score` in `api/v1/history.json` is its Score with every one of them left out, and the sample character on `api.html` keeps that.
**A session that changes the rule has nothing to do here**: `marks.yml` runs when the site's code changes on `master` as well as at night. It
brings the history up to date first, and `marks.py` holds back a war or a bet that has met a change not yet written down
(`history.waiting_for_a_change`), because a number written once has to be written after the change has been left out. Until that run has
published, some 15 to 20 minutes, a running war shows the jump. No scorer reads the table
(`test_recount.py`). A line of the four tables of wars and bets that the site could not have written counts for nothing and is kept as it stands (`ledger.py`),
no Score is written down for anybody while there is one, and `check.yml` refuses a pull request that has one (`history.py --lines`). Not covered: a share, priced at the
truth score, and a bet on a dated prediction, paid by how its recorded result reads at every build (`predictions.tracker`); the task list has what to build.
Nor a question about a Score worded for an exchange (`issues.as_text`), which settles on the Score as it was counted that day and says so.

Contributor pages count what a person added by what it is (beliefs, reasons, evidence), never "rows". The same holds for
every page a reader argues on, and `test_score_rules.py::test_a_reader_never_meets_the_word_row` holds every kind of
page to it. The method page, `types.html`, `outline.html` and the tables' own files keep the word where they document how
pages are stored. What is listed under a claim is an **argument** (the owner, December 2026, of a reason on the Die Hard
page: "This isn't a belief... This is an argument", and of the link that had read "argue about this belief": "I don't
understand what [it] means and why it links here"). The link under each one reads `Respond to this argument` (finding,
prediction or work for those; `respond_link()`), and opens `respond.html`, which names the argument and the page it is
listed on and asks what can be asked of it: is it true, does it bear on this page, how much does it matter here, does it
repeat another reason here, is its reasoning flawed, each answer a post for or against (`RESPOND`, `render_respond()`).
Intake's field is `Argument listed on the page`, and the two older labels still parse (`intake.RENAMED`).

**Every number on an argument's line opens what argues it** (the owner, December 2026: "When you click on truth ... you
should see the sub-arguments that the argument is or isn't 1) logically valid and 2) verified", "When you click on linkage
... If this were true (X) it would necessarily strengthen the belief that: Y", and "When you click on 'Uniqueness 1.00' it
would take you to a page with all the similar ways of saying the same thing and see upstream and downstream"). So a claim
page's one section Is it true? has two halves, `VALID_ASKS` (reasons) and `VERIFIED_ASKS` (findings and predictions), always
both shown, and Truth links to `#true` (`TRUTH_AT`). Linkage, Importance and Uniqueness open the argument's own page of that
kind, and where it has none (nearly all of 11,000 listings) one shared file for each question, `linkage.html`,
`importance.html` and `uniqueness.html` with the page and the argument in the address (`render_listing`, `LISTING_JS`), filled
in from `p/<key>.json`; never write a file per listing, which would be some 30,000. Importance was not asked for by name and
was made to work the same way, because one dead number beside three that open reads as a fault. The linkage wording is the
owner's and is settled: "necessarily", never "significantly". Upstream and downstream come from what a person filed first
(`filed_sayings`), then from wording (`Similarity.sayings`: a claim that holds most of the other's words and adds its own is
the narrower one), each line saying which. A Similar Beliefs row is a more extreme or more moderate version and never "the
same point"; a broader or narrower belief filed on the disagree side is a principle against the claim and is kept off both
pages; and wording never shows a conclusion as the broader version of what is listed under it (a poll about a belief quotes
the belief). A shared page opened for a listing that is gone, or that cannot load, says so and offers no post. It is display only, in `sayings` in `p/<key>.json`, and no scorer reads it.
Only an argued uniqueness page or the wording bar that was there before moves a Uniqueness.

**A claim page asks whether its claim is true** (the owner, December 2026: "an 'Is this true?' claim-specific reasons to
agree/disagree template"). Its section is headed `Is it true?` where a belief page says Argument Trees
(`REASONS_TITLE`), holds the two halves above, and ends with the questions a claim of its kind has to answer, from `claim_types.py`, each with where
its answer is filed and a link that posts one (`kind_questions()`). A part nothing is filed in is not shown and not listed as missing (the owner, December 2026, of a table that read
"Evidence Ledger: no findings cited yet": "Don't do this. Just hide fields that don't have findings yet."); every empty
part keeps its Add link under Add to this page (`ADD_PARTS`), and What a claim of its kind has to show lists the questions
its kind asks (`kind_sections()`). That holds on every kind of page and for every line that only says something is empty:
a side of a pair with nothing filed draws no table, a part of a list with nothing in it is on no file and has no link
(`flow_parts`), and a cell with nothing to show is blank.
**A column with nothing under its heading is taken out of every table by the last step of every page** (`finish()`, `filled()`
in `render_site.py`), so a writer gives the heading and the cells as if the column were always there, and it comes back with the
first row that has something in it. The Scores lists (`id="all"`) keep such cells marked `hidden`, because the search box puts rows of
other lists into the same table and `fit()` in its script shows the columns those rows fill. **A line names nothing it has no value for:** a
cost nobody priced shows its Likelihood alone (never "unpriced", "not priced" or "none stated"), a check nothing answers is off the
Check table, a position on a topic page's scale with nothing filed at it is left out (Claim Strength keeps its four bands, whose rows hold
the words that give each away), and a group's answer that names nobody ("no survey was found") is filed as no answer
(`answered` in `groups/apply.py`). **A caption or a note names only the columns and parts its page shows** (`headings()` reads them off the
table), and one entry filed alone in any part puts that part on the page (`test_filled.ANoteGoesWithItsColumn`, `WhatIsFiledIsShown`):
readers of the change that took the blanks out found captions describing columns it had just removed. **Which parts each kind of page
shows is one list, `ise_tables.HOLDS`**: an entry filed on a page with no part for it would be on no page of the site (three disputes and five
sentences on criteria were), so the forms and the Reason Outline refuse one and say where it goes, and `test_filled` files an entry in
every section of every kind of page to hold that list to the pages. A part added to a kind of page goes in the list. `ise_tables.no_place`
is the same for one detail of an entry (a reason's category, an interest's measure typed on the belief's line): an outline can name any
detail on any entry, so one its page would not show is answered with where it goes and not filed, and a detail added to the outline has
to be drawn or listed there. This rule was reported finished once
while 306 pages held a column with nothing in it and 2,700 a label with nothing after it, because the test read for the old sentences and
not for the blanks:
`test_render.py::TestNothingIsShownWhereNothingIsFiled` reads every table and every labelled line on the built site, and
`test_filled.py` builds small sites with entries and cells left out at random, which finds the blanks no published page shows yet.
`test_render.py::test_a_part_with_nothing_filed_is_not_shown_and_not_announced` reads every belief, claim, topic and group
page for a table with no rows, a note of class `empty`, or one of the old sentences. Two things stay on purpose: the working
in a Score's panel ("Nothing is filed for or against it yet, so its Score is +0.00"), which explains a number, and the
Structural Checks finding that nobody has argued the other side, which is a finding. A test that reads one side of a pair
takes it from that side's own half (`_pair`, `_pair_tables`), because an empty side has no table to count past.
Where This Page Is Used carries a
Respond link on each listing, for the three questions that belong to a listing and not to the claim. A test that reads
the reasons of both kinds of page finds them with `sec_at()` in `test_render.py`;
`TestAClaimPageAsksWhetherItIsTrue` holds the layout.

**Only a link is underlined, and not every link** (the owner, December 2026: "Shouldn't we only use underlines when there is
a link? Doesn't modern design not always have underlines?"). A word with hover text (a factor on a reason's line) has no
underline and no help cursor. Links inside sentences are underlined; a link that stands alone (a row's claim, a heading, a
menu, an Add or Respond link) shows its underline on hover. `test_only_a_link_is_underlined` holds it.

### Running agent work on the static site (learned in the November 2026 re-check)

- `sync_content.py` takes `--check` or `--to-workbook` and nothing else: with no flag, or an unknown one such as
  `--help`, it overwrites `content/*.csv` from the workbook and silently undoes CSV edits. After editing the CSVs,
  run `--to-workbook`, then `--check`.
- Tests read the live tables, which only grow. Never pin their page count or a similarity score to two decimals;
  assert a floor or a band. Three such pins broke on content alone.
- Match rendered HTML by tag and attribute (`<th\b[^>]*>`, `<table\b[^>]*class="scored mini"`), never by a literal
  opening tag. `ths()` adds `scope="col"` and folding adds an `id` before the class, so tests looking for `<th>` or
  `<table class="...">` stopped checking anything without failing, and `Publish site` failed from 2026-10-04 until
  they were fixed. `check_assertions.py` catches an assertion that never runs, not one that runs and cannot fail
  (an `assertNotIn` of a tag that no longer exists), so a loop that checks rows should end by asserting it found some.
  It looks for the assertion's own call, so one on the line of its own `if` or `for` is named too when it is skipped.
  An assertion in a branch only a few live rows reach
  passes until those rows' numbers move, and then fails the nightly check on content alone: state the rule as a
  function, hold every row to it with one assertion, and show each branch on numbers built to reach it
  (`test_engines.narrowed`), or build a small site that reaches it (`test_builders`, `test_similar`).
- A helper inside a folder (`atomic/`, `factcheck/`, `groups/`, `kialo/`) is imported by the folder's name,
  `from kialo import batches`, never `import batches`: four of the folders hold an `apply.py`, and where every test runs
  in one process (`unittest discover`) the second test file to ask gets the first one's helper. 59 tests failed that way
  that passed in `run_tests.py`, which gives each file a process of its own. `test_gates.py` holds every file to it.
- A test run that is killed (a timeout, `pkill`, a usage limit) leaves its built site behind as `/tmp/ise-render-*`, about
  470 MB each. Forty of them filled the session's disk allowance, and then every tool call failed with no output. Before a
  long run, clear the stale ones: `find /tmp -maxdepth 1 -name 'ise-render-*' -mmin +120 -exec rm -rf {} +`.
- Run the full suite with `python3 tools/static-site/run_tests.py`, never serially. Every module runs in a process of its
  own, and the classes of `test_render` share one build of the site: one process builds it and forks a copy for each class
  (`share()`), because each class building its own cost about thirty builds a run. A new test class that reads the live
  site borrows `TestTheRenderedSite` and must not write into its folder. The full comparison of every pair of claims in
  `test_similarity` is done as matrix products with scipy (30 seconds, 20 minutes without scipy), and its own test holds it to
  `Similarity.between`. Never answer a slow suite by checking a sample: both of these still check everything.
  `check_assertions.py` runs the same suite with every assertion call written down and takes about as long, so before
  merging a change to the tests it can stand in for the last run of `run_tests.py`. It is no publish step and no check of
  a pull request, because content alone can stop an assertion from being reached: it runs in
  `.github/workflows/assertions.yml` on every push to master that changes a test or the checker, nightly, and on demand.
- Recording what happened (December 2026): a result is a finding on the prediction's own page tagged `test.came-true` or
  `test.came-false`, read from the source its deadline names and never from an exchange. An official record or a published
  figure settles 0.90 of the belief's question and a news report 0.30, and the belief's Score moves by about that share of
  everything filed on it (eight to eleven points on two beliefs). File one objection on the prediction's linkage page, which
  halves what the result settles, only where both sides would have expected the result (a later year, a vote share against a
  value claim), and none where the result is the belief's own outcome. `tasks.csv` names the entries to copy.
- Workflow runs: WebSearch is capped at 200 calls per turn, shared by every agent launched in that turn; agents
  inherit the session's model unless the script names one; agent types in `.claude/agents/` load when a session
  starts; agents see the owner's messages, so a prompt must tell them to ignore any deadline or usage limit they read;
  a usage limit kills every agent in flight, so keep waves small and rebuild results from the run journals
  (`factcheck/verdicts.py`). An agent that edits files leaves its work on disk when it is cut off: twice in December
  2026 a fixer was stopped after most of its edits and before it wrote its log, and relaunching it spent the next
  allowance re-reading the same files. Read what is on disk (`git diff`, the agent's working folder) and finish by hand,
  and have an agent that edits write its log as it goes.
- Fact-checking runs on Opus or Fable, never Sonnet, with `agentType: 'fact-checker'` (five tools, a 16,600-token start
  instead of 80,000). On the calibration set (`factcheck/calibration/`, scored by `factcheck/calibrate.py`) Sonnet caught
  14 of 28 known corrections; with the small agent, Fable caught 24 of 26 and flagged none of 155 settled rows, Opus 18 of
  20 with 2 of 141 flagged. The November re-check of the newer rows ran on Fable in batches of six with `ration: 2`.

### The page/edge model (`src/lib/ise-pages/`)

One claim per page, one row per edge, and **no stored scores** — every number
is computed on read from `page` and `edge`. A row scores Truth x Link x Imp x
Uniq, where each multiplier is itself an argued page (linkage, importance,
uniqueness) or a labelled constant when no such page exists yet.

- **Worked example:** `examples/ise-zoning/` — the zoning belief argued all the
  way down (131 pages, 612 edges), plus the SQL schema and a Python reference
  scorer. `npm run ise:score -- --card 1` prints every page and the belief
  page's scorecard.
- **Cross-implementation contract:** `tests/unit/lib/ise-pages.test.ts` pins all
  131 page scores to values transcribed from the Python reference's output, which
  catches the TypeScript engine drifting from them. `examples/ise-zoning/check_contract.py`
  closes the other direction: it runs the reference and compares it with those
  pinned numbers at all ten decimal places, failing on a value that moved, a page
  the reference no longer scores, a page pinned that it does not produce, and a
  typo in the last digit. CI runs it on any change to the engine, the example or
  the test (`.github/workflows/app-check.yml`), so the three no longer have to be
  reconciled by hand. Changing a rule still means changing the engine, the
  reference and those numbers together; the check says so until they agree.
- **The older process:** `src/lib/conclusion-score.ts`,
  `sql/conclusion_score_process.sql` and `examples/php-score-retrieval/` keep
  the founding workbook's process runnable (one point per listed reason,
  linkage as a ratio of counts). All three share the zoning argument tree as
  their example set; they must produce identical numbers on it.

### The front page (`front.py`)

The pages are published in the folder `beliefs/`, and `front.py` writes what stands above it in the publish: the site's
own home page again, so the bare address opens the site, and `404.html`. A page written by hand used to stand at the
bare address, with invented scores and counts long out of date; it is in `_archive/front-page/`. Never put a second front
page there: nothing would keep it true. `front.py` reads the site's address from the build (`api/v1/index.json`), so it
follows the address wherever the site is served.

### Similar efforts and inspirations (`similar.csv`, `similar.html`)

The owner, December 2026: "a public page of all the similar efforts and inspirations including the book David's Sling",
then six addresses (five videos and playlists, one LinkedIn event), some of them his own earlier attempts: "These are all
sort of cringe but need to be listed", and "Can you make sure you link to all of those?", then a podcast episode on Spotify
and one more video the same way. `similar.csv`, beside the builder, is the list: `part` (inspiration, earlier, talk,
effort, person, community), `name`, `by`, `year`, `address`, `what`. `render_similar`
shows each part that has a line, in the file's order, the name as a link that leaves the site and, on the line under it,
who made it, the year and at most one sentence. `read_similar` stops the build on a line that cannot be shown (an address
that is not https, two sentences, a part the page does not have). The page is linked from the line under the home page's
cards, from the site map and from the README. **Never take one of the owner's own links off it**
(`test_similar.ASKED_FOR`). A listing goes in only with an address that answered on the day it was added: three tools in
the Collaborative Reasoning Tech community's table whose sites no longer answer are left to that table, which is listed.
LogicLens came from the introductions in that community's channel, which the owner pasted (the channel itself opens only
for a signed-in member); Clarify, from the same introductions, answered with an error each time it was tried and is on the
task list until it answers.
The years of the owner's three videos and his playlist come from his "N years ago" and not from YouTube, which turned the
page reads away, so each may be a year off; the last video he sent has no year for the same reason; the LinkedIn event
has no title because LinkedIn shows it only to a reader who is signed in. A second batch from the owner, the same month (Reason Tracker, Bentley Davis, Debate Map's code, Ameliorate, Stephen Llano, the
Canonical Debate, Visionary Vocabularies, LokiTalk), is listed the same way, two of them under People; academia.edu and
github.com refuse a program's request from a session, which is not a dead address. Being listed says nothing for or against a project. The case for or against working the way another tool
does is argued as beliefs under the foundations topic, never as sentences on this page.

### My conclusions (`personal.py`, `personal.js`, `mine.html`)

The owner, December 2026: let people "enter their own positions on arguments and prioritize their values" and work out "which
conclusions follow from their beliefs and values, explain why, and identify disagreements or inconsistencies", while "a
user's opinion should not automatically change an argument's objective score". `docs/PERSONAL_CONCLUSIONS.md` holds the
audit, the data, every formula and the limits. `personal.py` writes `mine/<key>.json` for each belief from scores already
worked out; `personal.js` does the arithmetic in the reader's browser; answers live in that browser and are sent nowhere.
What must stay true, each held by `test_personal.py`: **with no answers, reasons and evidence come to exactly the page's
Score** on every belief, so a change to how a Score is counted (`tally.py`, `Corpus.stats`) must be followed in both files; a
priority weighs costs and benefits and never a reason; votes are shown and counted nowhere; no scorer imports the module;
an answer equal to the site's Truth changes nothing. A formula change takes a new `RULE` in both files. A belief counts
toward a conclusion by a `downstream` or `upstream` row, in proportion to the linkage page that row names, and no Score reads
those rows; `human-activity-clearly-main` has four, each argued, as the worked example. The linkage page is named on the
`upstream` row of the conclusion's page, which is the direction the site's naming of factor pages gives it, and shows at both ends. The list of values and their label
words is `personal.VALUES`; a value always lists more than one meaning, because what a value means is argued and never assumed.

### Forecasting (`forecasting.py`, `forecast.js`, `forecast.html`)

The owner, January 2027: "I would like to set up a page to help facilitate Superforecasting as described in The Art and Science
of Prediction (2015)", then "We need to engage people in predictions that are actually happening". The page lists the dated
predictions still open, takes a whole percent from 1 to 99 for each, keeps every change with its day, and once the site records
what happened gives each forecast its Brier score on the book's scale (0 perfect, 0.5 for 50 percent, 2 the worst) and groups
the forecasts by how sure they were. Its last table is the book's ten steps, reworded, each with what on this site does that
step. `build()` writes `data/forecasts.json` (`forecasting.as_json`); `forecast.js` does the rest in the reader's browser, and
the tests run that file under node. **Only a forecast made before the answer was on the site is scored**: the last one on or
before the day the prediction fell due and before the day its result was filed. A forecast is kept in the reader's browser and
sent nowhere, so it is combined with nobody else's (a task line says what combining them takes), no scorer imports the module,
and the module imports nothing of the site's (`test_forecasting.py`). **A truth score is not a forecast and the page says so**;
never show one as a chance that something happens.

**The page states nothing the book found.** The owner's own summary (a top 2 percent of volunteers who "outperformed prediction
markets and intelligence analysts who had access to classified information") was checked on 2027-01-02: the 2 percent is how
superforecasters were chosen; the comparison with analysts reading classified material rests on a 2013 newspaper column and
no published study; and the published comparison with a market (Atanasov and others, 2017) found that teams' forecasts beat a
prediction market only once combined by a statistical algorithm, while the market beat their plain average. So the case for
forecasting here is a belief, `idea-stock-exchange-used-forecast` (`forecasting.CASE`), under Uses of the Idea Stock Exchange,
with the owner's reasons to agree ("We can have a 'meta' page with reasons to agree that this is a legitimate use of ISE",
and "We need to be honest"), the reasons to disagree, and findings filed on the side each supports. A second reader opened
every source before it was filed. Never raise that belief by leaving out a finding against it, and never write the case as
sentences on `forecast.html`. The steps link the book's own wording and copy none of it.

### For builders of other argument tools (`builders.py`, `builders.html`, `aif.py`)

The owner, December 2026, forwarding a note from Joel Keyser of the Collaborative Reasoning Tech community (it grew out of
the Canonical Debate Lab), who found the site "a bit hard to read through": "Can you update the site to explain our overlap
to people like Joel?" and "strengthen the week portions of the site and code to better explain and ensure work with
collaborative reasoning". `builders.html` is the way in for someone who builds another tool: the questions that
community's table of projects asks of every tool, answered for this site in that table's order (`builders.QUESTIONS`); that
community's shared terms beside this site's names, marked Same, Close or Differs (`TERMS`: their Confidence, Topic and
Strength all mean something else here); and every file a program can read (`FILES`, each one held by a test to be a file
the build wrote). It is linked from the line under the home page's cards, the site map, one answer on `about.html`, the
foot of `api.html` and the README. **Every answer is a fact about the site with a link to the longer account. Whether this
site's way of working is better than another tool's is never said there**: "How is this better than Kialo?" is answered
with what differs and a link to the foundations topic, where it is argued as beliefs. No answer holds a count of the site's
pages.

**The page's last table is that community's list of interests, each with whether it is built here** (`builders.INTERESTS`:
Yes, In part or No, one sentence, and a link whose words are the heading of the page it opens, `NAMES`). The owner,
December 2026, of the sheet in which that community's members each mark how much every interest matters to them: "Should
we have a tool like this for organizing interests for those who contribute to our page? Should we organize our efforts
along these lines?" What was decided, as this site's judgment: the list is a good map of the field and a poor plan for one
project, so it is shown as a table a member of that community can scan, and the order of work stays the task list's. No
grid of contributors by interest is built while nearly everything is added by one account (a task line says what to build
when there are several). **A mark of interest or concern is a preference with no reason attached, and this site records no
such mark about its own design**: where that community's members disagree (scores worked out from arguments or typed by
readers, a maintainer merging every post, claims drafted by AI, earning money), each is a belief to argue under the
foundations topic. **Never show who marked what, a count of marks, or a link to that sheet**: the marks are its members'
(`test_builders.py::test_who_marked_which_interest_is_not_on_the_page`). A builder comes for the files, so the files
table stays above this one, which is the longest on the page.

Two things were added so the page could tell the truth about what a program can read:

- **`p/<key>.json` names what a page lists by address.** It had named them by a number that changes from build to build
  and held no figures for a line. A belief or claim's file now has `entries` (each reason, finding and prediction: the
  listed page's key, its words, section, side, Truth, Argument score, Linkage, Importance, Uniqueness, a finding's
  Strength, Total score, whether it is counted, and the keys of its linkage, importance and uniqueness pages), and every
  page's file has `listed_on`. The entries counted on a side add up to `counting_every_reason` for that side
  (`test_builders.py`). `id`, `used_on` and `reads` keep their numbers, because the Android app and older readers use them.
- **`aif/<key>.json` is each belief with everything beneath it as an argument map** in the JSON that AIFdb stores and the
  mapping tool OVA opens (the Argument Interchange Format). A claim is an `I` node, one for a page however many pages list
  it; a reason or finding filed for a claim is `reason -> RA -> claim`, against it `reason -> CA -> claim`, one step node
  for each listing; and a reason on a listing's linkage page points at that listing's step node, which is the format's own
  undercut when it is filed against the link. Importance and uniqueness pages, predictions, costs and interests have no
  counterpart and are left out, and the file says so. `aif.faults` holds a map to the format's rules and the build refuses
  to write one that breaks them. A file of this shape, made by `aif.nodeset` from textbook sentences, was opened in OVA on
  2026-12-23 (13 nodes, 12 edges, schemes set). **Never give a node a property `x` or the file a top-level key `OVA`**:
  OVA picks its reader by those two. Loading a file in OVA sends its sentences to OVA's server, so test with made-up
  sentences, never with the site's. No score is in the graph, `aif.py` imports nothing of the site's, and no scorer imports
  it (`test_aif.py`, by each file's parsed imports).

**Six other projects each have their words beside this site's, and a line on working together** (the owner, December 2026, of
Reason Tracker, Debate Map, Ameliorate, the Canonical Debate, Visionary Vocabularies and LokiTalk: "search these projects for
ways we could integrate our efforts, merge, share resources, share code, get our APIs to do stuff together" and "Track what
words I should be using instead"). `builders.WORDS` is a word a project uses, this site's name for it, Same, Close or Differs,
and one sentence of difference, rows for one thing here standing together so a word several projects share shows as one;
`builders.PROJECTS` is what works with each today and what is next. Both take the project's name from `similar.csv`, whose
address the name opens, and the six are the same in both (`test_builders.py`). Each word was read in the project's own pages
or code. **No label here was renamed**: three of the six say Relevance where this site says Linkage, theirs folding Importance
in, and the owner chose Linkage, so the change is his and sits on the task list.

**`ameliorate/<key>.json` is each belief as a topic file Ameliorate opens** in its playground under More, Topic, Upload, with no
account (`ameliorate.py`, modelled on `aif.py`: it is handed plain lists, imports nothing of the site's, and no scorer imports
it). A policy belief is a solution there and any other a custom node named Belief; costs, benefits, obstacles and compromises
join it; reasons and findings hang from a root claim, three steps down. `ameliorate.faults` holds a file to that tool's own
limits (200 characters a node, UUIDs, its versions of three stores) and the build refuses to write one that breaks them. **No
score goes in it**, because a score there is one reader's typed opinion. A made-up file was opened there on 2026-12-24, both
its views drawn; test with made-up sentences, never the site's. If Ameliorate changes its shape, `TOPIC`, `DIAGRAM` and `VIEWS`
are the versions to raise after reading its source again.

**A topic comes back the same way, by hand** (`bring.js`, on `outline.html#ameliorate`). It reads a downloaded topic file in
the reader's browser, sends nothing, and writes a Reason Outline into a box for the reader to word and post, so intake, the
duplicate check and `standalone.py` all apply. Ameliorate gives every box and line a new id when it opens a file and keeps
their notes, so the notes are what says a box or a line came from here: a box's hold its sentence and then a line that starts
with `ameliorate.FROM`, its page's address and a mark of the sentence (`ameliorate.mark`), and a line's hold `ameliorate.HERE`
and what it was listed as, the same words in both files (`test_bring.py`). **A box or line is known by these and never by its
type, its label or where its words stand**, all of which a person changes there: the mark tells whether a box still has its
words and finds the sentence among whatever was typed around it. A line drawn again there loses its notes, so its box is held
for the reader to place. Every belief sent out and brought back adds nothing, and what was added there comes back filed where
it was drawn. New words on one of this site's claims come back as a Correction on its page, and a changed side, type or note as
a line behind two slashes. A fact there has no side, so it waits the same way until the reader gives it one, and a sweep at the
end lists every box, note, name and label nothing else has written: nothing is dropped without a word. The filer refuses a
whole post for one bad line, so `bring.js` holds back what it would refuse (a circle of reasons, a claim the page lists
already); after a change to either, bring in a few thousand made-up topics at random and file them, which found faults no
written test had.

**A prediction shows what is at stake in it** (`at_stake()`, `stake_line()`; from Alex Weissenfels's suggestion that people who
disagree about a forecast can still plan together for its failing). The line under a prediction names the interests its
importance page lists, each on the side of this belief that lists it, and `p/<key>.json` carries them as
`interests_at_stake`. No new cell holds it: file an interest on the prediction's importance page and the line appears. No
scorer reads it.

**`argdown/<key>.argdown` is the same argument in Argdown**, the plain-text format the Reason Outline is built on
(`argdown.py`; December 2026). A printout (`p/<key>.txt`) adds headings and labels of its own, and Argdown's parser stops at the
first one that stands in front of a `[key]` (the `Page:` line), so an Argdown tool could not open one as a map. It holds what the AIF map holds (`filed_as_argument` in
`render_site.py` feeds both). Argdown has a mark for an attack on a step of reasoning (`_`) and none for support of one, so a
listing whose linkage page has reasons is written as an argument named by that page, with the listed reason and the reasons for
the link under it as support and the objections as undercuts. Every sentence on the site was put through Argdown's own parser,
versions 1.7.5 and 2.0.3, on 2026-12-25 and came back word for word, and every relation matched the tables; that parser is not in
the repository, so after changing `argdown.words` run the site's sentences through `@argdown/core` again. It reads `.name.` and
`:name:` as one piece and draws some names as symbols (`N.A.S.A.` holds `.A.`), which is what `CODES` is for. No score is in it and
no scorer imports it (`test_argdown.py`).

**Reason Tracker's published rule is run over the same tables and shown on `compare.html`** (`reason_tracker.py`,
`Corpus.tracker`; December 2026, on the owner's direction to publish a rule beside the current one before choosing). It averages
the reasons where a Score adds them up, from -1 to +1, and a claim with nothing filed scores 1. It was written from the
description on that site and no code was copied, because no license is stated. It is the form that site calls simplified, in
which a reason argued below 0 counts for the other side; its full rule holds most claims at 0 instead, and every page that shows
the column says so. Over 325 beliefs it came out on the same side as the Score on 175 and on the opposite side on 26, one or both
reading zero on the rest; `method.html#reason-tracker` recounts that on every build. It is a readout: no
number of a page's own reads it, no scorer imports it (`test_reason_tracker.py`), and it is not a sixth engine.

The session that made the builders page corrected what a builder would have tripped on: the method and grouping pages said in four places that
wording alone never lowers what a reason counts for, which is true of a truth score and false of a Score (reasons on one
side that read nearly alike share the worth of one there), so each now says which number it means; the guide described a
box under a belief's heading that no page has had since the typed hook, question and ask were retired; and the README said
the published site has no market.

**A page can name the same claim on another argument site** (`elsewhere.py`, `content/elsewhere.csv`). A row is a page,
the other site, the claim's address there and how the two are related: `from`, where the person who wrote the claim
there carried the words over to this site, and `same`, where the page there makes the claim this page makes. The page
shows it among its numbers as Brought in from or Also argued on, the link saying the number the other site knows the
claim by, or on Debate Map the map it is in (nothing is fetched, so its wording there is not known), and the link beside it opens the note at the foot of
`builders.html` (`#elsewhere`). The same links are in `p/<key>.json` (`elsewhere`), in the page's JSON-LD (`isBasedOn`,
`sameAs`) and in `data/elsewhere.json`, which leaves out who recorded each. An address that is not https on that site's
own hosts stops the build (`elsewhere.fault`), and a site is added with a line in `SITES` only once its front page has
answered. A Debate Map address has to carry the claim's own part (`?s=`, the first three characters of each step down the
map and the claim's whole id), because without it the link opens a map and no claim. No vote, score or text on the other site is fetched, shown or read by any score; `elsewhere.py` imports
nothing of the site's and no scorer imports it or names its table (`test_elsewhere.py`, by each file's parsed imports).
`kialo/apply.py` writes the rows for the owner's arguments. Anybody else says that a claim is also argued on another site
with the form behind Link the same claim on another site, the last line of Add to this page on every belief and claim
page (`elsewhere_link`, `elsewhere.yml`, `intake.process_elsewhere`): one row with `how` = `same`, through a pull request, so
somebody reads the claim there first. Merge one only when somebody who agrees with one sentence would have to agree with the
other. The form lists the sites in `SITES` by name and a test holds the two to each other. A row that says a page's words came
`from` an address is never written over by a form that says `same`. Kialo opens a claim by the number that ends its address,
whatever words stand before it, so two Kialo addresses with one number are one claim (`elsewhere.same_claim`). An edited form
that no longer asks for a link closes the pull request its first version opened, as the market form now does too.

Debate Map was compared once, on 2026-12-26: 429 public maps, about 23,500 claims that look typed by a person (the
rest were written by a program), read against every belief and claim here by two similarity models and then by three readers.
**One claim there is the claim a page here makes** (`earth-flat-but-spherical`). Its long maps are on governing AI and brain
technology, so comparing again is worth it only once either site has grown into the other's subjects.

`kialo/` brings the owner's Kialo arguments in (the owner, December 2026: "Can you include all my Kialo arguments on our
example page?", and of his replies to other people's arguments there, "Bring replies in"). 54 public debates were read
through Kialo's public API (`fetch.py`); `batches.py` cuts them for the editors, `kialo.js` and `restate.js` are the
Workflow scripts (an editor or a restater, then a second reader told to break each decision), `check.py` is the checker
both second readers run, and `apply.py` files each debate as one strict Reason Outline through the filer a contributor's
outline goes through, under the topic `topics.json` names, linking every page to its Kialo claim in
`content/elsewhere.csv`. `judged.json` records every claim filed with the words it was judged in, so a rerun hands out
and files only what is left, and a claim added to a debate filed earlier is filed alone under the page its parent has.

**Nothing another person wrote on Kialo is kept in this repository.** A claim somebody else wrote comes in only as a
restatement written here in new words (`restated.json`): one sentence that stands on its own, at the strength its author
gave it, filed as a reason for or against the claim it answered and linked `same`, never `from`. The owner's reply is
filed under it, and a restatement is filed only together with a reply beneath it and keeps its words once filed. For
another person's claim a debate file holds its place, side, address and a mark of its words, and nothing else; a debate
somebody else started is kept without its title; a reply under a thesis somebody else wrote is counted and not brought
in. What Kialo sent, the batches that show a restater or an editor the claim's own words, the second readers' decision
files and the filer's report stay outside the repository, and `fetch.py`, `batches.py`, `apply.py` and both scripts
refuse a folder inside it. `check.py` holds a restatement to new words: no six of the original's words in a row (fewer
for a claim under seven words, the whole of it for one of four or fewer), not the original with a few words changed,
in any script, a name being nobody's wording, and the same against every other sentence its writer was shown that the
owner did not write. A reply's sentences are held to the same against the claim it answers, apart from words the
owner's reply itself quoted. No reader's note about another person's claim is stored, because a note can quote it.

`held.json` names claims of the owner's that are not brought in until a person has checked each against a source: seven
in the debate on bishops' interviews that say a named private person was convicted of or charged with abuse, and one joke
from a running exchange that, alone on a page of its own, reads as a call to attack people. They and
everything under them are handed to no editor and filed nowhere; taking a line out of the file lets its claim through.
A debate's main claim is a belief under the debate's topic even when its words were filed first as a reason in another
debate (`apply.to_beliefs`): the page keeps its address and stays listed where it was.
**Never file a claim that ties a named private person to a crime on the strength of its having been written on Kialo.**
`test_kialo.py` holds all of it with made-up sentences; never put a sentence from Kialo in a test.

### The goals (`goals.py`, `goals.html`)

The owner, December 2026, set out nine goals, "These efforts could be developed independently but eventually work together as
parts of the larger Collaborative Reasoning Tech project", and gave a channel of that community's Discord to integrate with:
automated conflict resolution, automated cost-benefit analysis, evidence-based voting (a party whose votes follow the two), a
game whose character's abilities follow belief scores, betting on Scores through Kalshi and Polymarket, a PageRank-style score
for arguments, grouping arguments that say the same thing, truth in two parts, and linkage. `goals.html` gives each in the
owner's words with whether it is built (Yes, In part, No), what is and is not, the headings to open, the files a program reads
to use that part alone, the code, where it is argued, which parts it depends on, and what is left: the lines of `tasks.csv`
that `goals.LEFT` ties to it by their opening words. So a goal's work is planned in `tasks.csv` and nowhere else, and a session that builds a piece of
a goal deletes its task and corrects that goal's `built` and `standing` in `goals.py`. A goal is described and never praised on
that page; the case for one is argued as beliefs. The Discord channel opens only for a signed-in member, so nothing in it has
been read, and no page may say what it holds.

**No page shows how the party would vote yet, on purpose.** Measured before building (2026-12-24): of the 14 complete policy
beliefs none prices a cost and a benefit in the same unit, and 2 have an ease of resolution, so a vote tied to both analyses
would read "not settled" fourteen times, and a vote read from the Score alone is not the goal the owner set. The costs come
first (`tasks.csv`). A game character with several abilities needs nothing stored here: `api.html#character` gives each
ability a belief, a side and the belief's `steady_score` on the day it was made and applies the rule of `wars.strength`, and `test_wars.py` runs
that sample against a build's own files, so change the sample and the rule together.

### The one list of algorithms (`algorithms.csv`, `algorithms.html`)

The owner, December 2026: "I would like one complete list somewhere of all the the algorithms or processes we use to promote
good ideas and punish bad ideas. The laws that agree / disagree, argument stability score, popularity, time on the page, # of
contributions, other ways of measuring effort." `algorithms.csv`, beside the builder, is that list, one line for each
algorithm or process: the part of the page, its name (the site's own name for the number), other names, what it looks at,
what raises an idea, what lowers one, whether it is used (`scores` it changes a number an idea is scored by, and `moves` names
the number; `site` it decides what is shown, ordered, let in or corrected; `app` only in the unpublished app; `design`,
`replaced`, `refused`), a note, the address that explains it and the files that hold the rule. `render_algorithms` shows it
and `test_algorithms.py` holds it. **It lists what is not used as well**, because a list of only what runs would leave out half
of what he named; nothing he named is ever taken off it. A session that adds, changes, replaces or drops a rule, a check or a
ranking changes its line in the same pull request, and one that builds a measure marked `design` changes `used`. One line for
an algorithm, never one for each factor inside it: the first sweep of the code and his old pages came back as 2,182 notes,
which nobody could have read, and the note of a line names its parts. The page shows a name, one sentence and whether it is
used, and opening the sentence shows the rest, so that 200 entries can be scanned; it is one of the four reference pages,
because its length moves with the file and not with what is filed on the site. The page says what each does and never that it
is good. Before the list went up, four readers checked every line against the code and 60 fields were corrected, most of them a
number a rule moves that the line had left out: `moves` names every score a rule changes, on the page and on the pages above.

The nine goals on `goals.html` are some of his goals and not all of them ("those were just some of my goals. I have a bunch
more"), and the page says so. Add each one he sends to `goals.GOALS` in his words.

## One belief first

The owner, December 2026: finish one belief "until the kinks are worked out", with "all the stuff I have mentioned over the
years (laws that agree, books, movies, songs, poems, shortest way of saying the same thing, oldest recorded person who said
something...". The one is `barring-members-congress-president`. No other belief gets new content until the owner has read
that page and said so; every other page stays published. Asked on 2026-12-27 "Have you read the stock-ban page, so I can start
fixing the other belief pages?", the owner answered "Fix the other pages": so a fault on any page is fixed, with whatever
sourced entry the fix takes, and entries that are not a fix still wait for a yes to that question. What was asked for in the owner's old pages and has no place yet is on the
task list. A person row with `earliest: <date>` in its `extra` is shown under **Earliest Found**, oldest first. It says
"found" and never "first": give the oldest record of the idea and the oldest that is about the same people and the same thing,
each read at its source. A work that bears only partly is filed with the objection to its bearing on its linkage page, never
stretched. A second reader checks every entry before it is filed: of the first 23, eight needed rewording and one was
dropped.

**Read the page's own sentence before judging what is under it** (December 2026). The stock-ban page claims the ban *would reduce* the
use of public office for private gain; that officials *should* be barred is another page, a draft beneath it. The owner read the first as the
case for the ban and objected that a helping argument was not needed ("We can't prove that and don't have to prove that") and that its
claim "isn't a very good argument... It doesn't matter if it would reduce". For a claim about what would happen the helping argument is
needed; for a claim about what should be done it is not, and a second reader found 12 of the page's 16 helping arguments unneeded or too
strong once the conclusion is "should". Costs, rights and "fix a wrong incentive without waiting for proof" are reasons about a "should"
claim: file them there, and never bolt a helping argument onto one to make it bear on a "would" claim. His arguments are on the "should"
page in his words. Asked on 2026-12-28 whether the finished page should take that headline, he said no: "We can have separate arguments, but we should
group similar arguments and link to 'more important' or 'better questions' or 'better arguments.'" So the two claims keep their pages.

**Similar arguments are grouped under each other, and the better one is named by its score** (`similar_line`, `better_there`; that answer).
Under an argument on a belief or claim page, `Similar arguments:` lists the arguments on its side that read nearly like it (the groups a
Score already shares worth among, `same` on a row of `Corpus._counting`) or that a uniqueness page compares with it, each followed by its
Total score there, and `Better arguments:` the ones that score higher at the two decimals a page shows. On a claim's own page, Where This
Page Is Used names up to three better arguments under each page that lists it as a reason. It moves no number
(`test_tally.py::TestSimilarArgumentsAreGroupedAndTheBetterOneIsNamed`). **Which argument is better is read from the Total scores and never
typed**: the day it went in, "would reduce" (0.62) stood as the better argument over the owner's own "removes an incentive" (0.25), because
one has findings under it and the other nothing yet. Never reorder or relabel that by hand, and say so to the owner in plain words; what
changes it is something filed for the argument, or against the other. His reasons that one argument is a side issue and another central
are on their importance pages and move nothing until importance reasons are counted, which is proposed for 1 February 2027 (see How
Scores are counted). His were the first two reasons ever filed on an importance page, which shows them under
Reasons It Matters More or Less (`MATTERS_TITLE`, another session's work of the same day). `read_by_a_score` leaves a reason on an
importance page out until then, so a war does not list one as having moved a Score: the test that holds a war to the pages the scorer reads
failed on them, and would have stopped the publish for whoever posted the first one. On the "should" page "would reduce" is now one reason to agree and not a premise.

**A fault on a published page is fixed where it stands.** A sentence its source does not bear out is reworded to the source, and
the correction filed against the old words goes where it still says something true (under the reworded reason as its finding, or on
the linkage page it now bears on); a finding about something else gets a linkage page with the reason on it; a finding that
repeats a fuller one is folded into it (`content/moved.csv`, the fuller page's source on the row). Count one study once: a
finding filed on a belief is not filed again under a reason to give the reason a source. The Evidence Ledger shows a finding
filed in two places as one row that names both (`ledger_with_reasons`).

**Read the finished page the way a visitor does before calling it done** (December 2026): every entry had passed a second
reader, and three fresh readers given the page's text and pictures still found an entry on the wrong side (Kennedy asking
for a conflict-of-interest law, listed as disagreeing), a reason its own first finding contradicted, three trade lookup
sites listed as works against the ban, and a vote cited without saying what else the bill did. A fault in the layout is
fixed for every page. From that reading: Move in What Would Change the Answer is the distance between If false and If true
(it had shown the distance from 0.50, against the rules doc); a column blank on every row, or a side with nothing on it,
is not drawn; and a pair that is not for and against has grey headings (`two_sided(opposed=False)`).

## Remaining development tasks

`tools/static-site/tasks.csv` is the one list of what is left to build, in the order planned, published as `tasks.html`
(the owner, December 2026: "Lets have a list of 'remaining development tasks'", kept "so that when I have extra tokens you
can always work on stuff"). A session with nothing else asked of it takes the first task whose `needs` is `nothing`; a task
that needs a reader run is started only when the owner says he has tokens to spend, and one that needs the owner's answer
is asked in plain words. A session that finishes a task deletes its line, one that starts a task sets `state` to `started`
and rewrites `start` so the next session can pick it up, and one that finds new work adds a line where it belongs in the
order. `task`, `why` and `needs` are what a visitor reads, so they name no file and no code; `start` is for the session and
is not shown on the page. `SESSION_HANDOFF.md` keeps the history of past sessions and is not the list.
The file has Windows line endings; keep them. A new task that serves one of the goals gets a line in `goals.LEFT`: the tie
is kept there and not in a column, because a new column rewrites every line and several sessions add to this list at once.
`test_tasks.py` holds the file and the page to this.

## Conventions

- **Comments:** default to none. Only write a comment when the *why* is non-obvious. Don't restate what the code does. Don't reference task IDs or PR numbers — those rot.
- **No new top-level docs (*.md, README, etc.) unless explicitly asked.**
- **Templates are always brought to the current form, never left stale.** `templates/` holds the page
  templates and `tools/check_templates.py` decides whether each is current, by the ISE page skill's
  fingerprints: no retired `Argument Score` or `Evidence Score` columns, canonical Magnitude bands of Modest,
  Moderate, Strong and Total, engagement as a section rather than a continuum, no em dashes, no empty anchors.
  CI runs it on any change under `templates/`. A template is copied rather than imported, so a stale one
  breaks nothing and quietly teaches the next dozen pages the wrong shape.
- **Edit before Write.** Use `Edit` for changes to existing files. `Write` only for new files or full rewrites.
- **Branch convention:** Claude-driven work goes on `claude/<short-slug>-<id>` branches. **Every session that improves a page, fixes a bug
  or makes any other change worth keeping opens a pull request against `master` as soon as the work is pushed**, without
  waiting to be asked (the owner's standing instruction, November 2026), so no progress is left on a branch nobody merges.
  Before opening it, merge `master` into the branch and resolve conflicts, and run the checks this file lists. In `edges.csv` keep
  every entry of `master`'s where it stands and put the branch's own after them: a bet on a Score and a war of ideas read an
  entry's place as when it arrived, three merges of December 2026 moved up to 12,734 of them, and `check.yml` now refuses a pull
  request that moves or loses one (`integrity.py content before.csv`); an entry reworded, refiled, given a page, or folded into the
  page that says the same (`content/moved.csv`) is not lost. Later pushes to
  the same branch update the same PR. **Merge it yourself once the checks pass** (the owner's instruction, November 2026):
  merge `master` in first, re-run the checks on the merged tree, and merge with a merge commit. An open PR left for the
  owner is the outcome to avoid; a PR whose checks fail stays open with a comment saying what failed.
- **The owner does not program** (the owner's direction, December 2026: "I want you to merge any pull request that improves
  the site. As long as you are careful not to undo progress made by other threads, I need to trust whatever you think is
  correct, since I do not program."). Merge every pull request that improves the site once its checks pass. When `master`
  is merged in, keep both sides' work in every conflict, so no other session's progress is lost. Decide anything that takes
  programming knowledge to judge, toward the goals in this file, and tell the owner in plain words what was decided and
  why; never hand the owner a list of open technical decisions. When a question for the owner cannot be avoided, ask it in
  plain language, with no code, file names or jargon, and say what each answer would change on the site.
  A session's automatic permission check has refused a merge that only this file asked for, and refused a permission rule a
  session wrote to allow its own merges; it let the merge through once the owner asked for it in that session (December
  2026). If a merge is refused, do not work around the refusal: leave the pull request open with its checks passing, and
  ask the owner in one plain sentence to say "merge it".
- **A session restarts itself after a usage limit** (the owner, December 2026: "You should auto start when tokens are back",
  and, after a session took its restart down too early, "You should have auto started when tokens were back"). Before starting
  work for the owner that will take more than a few minutes, set one hourly scheduled task into the same session. Its message
  says to pick up what the owner asked for where it stopped, to start nothing new, to leave other sessions' branches alone, and
  to delete itself when nothing is unfinished or the work only waits for the owner's answer. Keep it until the work is merged,
  published, checked on the live page and reported to the owner: one session deleted its restart when its pull request opened,
  the limit then stopped it between the merge and the report, and a finished page went four hours unreported. One restart a
  session, and none in a session whose schedule already wakes it to finish its work.
- **JSX entities:** the lint rule `react/no-unescaped-entities` will flag bare apostrophes/quotes inside JSX text. Use `&apos;`, `&ldquo;`, `&rdquo;`.
- **Public write routes:** the site has no user accounts, so every keyless `POST`/`PUT`/`PATCH`/`DELETE` under `src/app/api` must start with a guard from `src/lib/public-guard.ts` — `guardPublicWrite` (per-client limiter + `PUBLIC_WRITES_DISABLED`), `requireOperatorSecret` (`CRON_SECRET` bearer; fails closed in production) for recompute/destructive/cron routes, or `guardMarketWrite` for play-money markets. Agent routes under `/api/v1` use `authenticateAgentKey` instead. Never return raw `error.message` to the client.
- **Scores are never seeded.** Seed scripts write structure only (statements, labels, evidence, relationships); `prisma/seed-propagate.ts` runs last and computes every score. `npm run db:bootstrap` = `prisma db push` + the full seed chain, idempotent.
- **Deploying:** `docs/DEPLOYMENT.md` is the runbook (Vercel + Postgres; pooled `DATABASE_URL` for the app, `DATABASE_URL_UNPOOLED` for schema ops; `CRON_SECRET` and `DEMO_REVIEW_SECRET` required in production). `/api/health` reports whether the database is reachable and seeded.

## Debug Logging

Claude Code does not auto-create `~/.claude/debug/<session-id>.txt`. The `/debug` skill's prompt is stale on this point. To get persistent file logs, restart the CLI with:

```bash
mkdir -p ~/.claude/debug
claude --debug-file ~/.claude/debug/session-$(date +%s).txt
```

Or set `CLAUDE_DEBUG_FILE` before launching. File logging cannot be enabled mid-session.

## Android / PWA

- `public/manifest.webmanifest` makes the web app installable on Android Chrome. Icons live at `public/icons/icon-{192,512}.png` (currently solid-color placeholders generated by `tools/generate-icons.mjs`).
- The roadmap to a Play Store listing is `docs/ANDROID.md` — TWA wrapper via Google's Bubblewrap CLI. The Bubblewrap-generated project is *not* committed; it's generated against the deployed manifest. (The native app in `android/` is separate; see below.)
- `public/.well-known/assetlinks.json` is the Digital Asset Links file Android fetches to verify the TWA. The signing-key SHA-256 placeholder must be filled in after generating the keystore. If a future host strips `.well-known/`, add a rewrite.

## Android app

- `android/` is a Compose app over the **published static site**, not the Next.js API: it reads `data/pages_index.json`,
  `data/ise.json`, `p/<key>.json` and `data/accounts.json` from `myklob.github.io/ideastockexchange/beliefs/`, and prints
  only numbers the site computed. `ideastockexchange.com` is somebody else's site now, with articles that promote online
  casinos (read 2026-12-25), so never link it or send a reader there (its `/api/*` paths redirect to blog posts), and no public deployment of the Next.js app is named anywhere in this repo, so the static site is
  the one live source.
- Its market is the site's (`market.py`): price = truth score, stakes go through the stake issue form under the
  player's GitHub login, and Portfolio and Top 10 read `data/accounts.json` (`market.as_json`). It keeps no ledger.
  If the export's shape changes, `android/app/src/test` and `.github/workflows/android.yml` are what catch it.
- Builds on Linux: JDK 17+, Gradle 8.14, SDK platform 35 (`android/README.md`).

## iOS app

- `ios/` holds a SwiftUI shell with four tabs. **Browse** is native: it calls `/api/beliefs` and `/api/beliefs/[id]` to traverse Reasons-to-Agree / Reasons-to-Disagree with each argument's impact, linkage and importance scores, and shows the belief's costs, benefits, risks and likelihoods. **Portfolio** and **Top 10** are the play-money game. **Web** is a `WKWebView` over the deployed site. Deployment target is iOS 17.
- The play-money game (`ios/Sources/Game/`) starts each player with $10,000 and lets them buy a belief they think is underrated or short one they think is overrated. It lives on the device only (`UserDefaults`): scores go in as prices and nothing comes back, and nine of the ten leaderboard rows are seeded names. `strengthAdjustedScore` is 0 to 1 and `overallScore` is -100 to +100, so never multiply the overall score by 100. The Android app replaced this design with the site's own market and real accounts (see above); iOS is to follow.
- The `.xcodeproj` is **not** committed; run `xcodegen` from `ios/` to materialize it from `ios/project.yml`. Same philosophy as not committing the Bubblewrap-generated Android project — pbxproj files merge-conflict constantly.
- Roadmap: `docs/IOS.md` (mirrors `docs/ANDROID.md`). PWA → WKWebView App Store wrapper → optional full SwiftUI rebuild.
- `public/.well-known/apple-app-site-association` is the Universal Links manifest. The placeholder `TEAMID` must be replaced with a real Apple Team ID before submission. Apple is strict: no `.json` extension, `Content-Type: application/json`, status 200 with no redirect.
- The native tabs model only the subset of the API needed for argument traversal, the cost-benefit and impact cards, and pricing (`ios/Sources/Native/Models.swift`). When new fields land server-side, add them here as needed — don't try to mirror the full Prisma payload.
- iOS builds require macOS + Xcode 15.4+. The repo is editable on Linux but the build step is not. Don't try to "fix" Swift errors locally without a Mac to verify.
- The iOS app still defaults to `ideastockexchange.com` and its Browse tab still calls `/api/beliefs`, neither of which
  serves this project (see the Android section). Porting it to the static site's exports, the way `android/` reads them,
  needs a Mac to verify.

## Routes Worth Knowing

- `/beliefs` — index of all beliefs.
- `/beliefs/[slug]` — the canonical belief page (this is the one that matters).
- `/beliefs/set-aside-distractions-for-real-solutions` — bespoke route, predates the canonical structure. Don't use as a template.
- `/product-reviews/[slug]` — separate concept that reuses some belief components. Edits to belief sections may affect it; check before refactoring.
- `/algorithms` — index of every score explainer; subpages include `reason-rank`, `reason-rank-vs-pagerank` (the comparison page with a live engine-computed example), `linkage-scores`, `importance-score`, `truth-scores`, `evidence-scores`, `unique-scores`, `assumptions`, `topic-overlap`, `objective-criteria`, `strong-to-weak`, `belief-equivalency`, `combine-similar-beliefs`, `fallacy-detection`, `decision-leverage`, `media-truth-score`. Belief-page components link these — if you add a link, verify the target exists or use plain text (Rule 5). Wiki-style space-URL routes (`/Linkage Scores` etc.) do NOT exist; never link them.
- `/leverage` — the work queue: every unsettled argument edge in the corpus ranked by Decision Leverage, the per-belief roll-up, the beliefs resting on one crux, and the evidence rows counted in published scores without being checked (retraction exposure). JSON twin at `/api/leverage`.
- `/media` — index of tracked media works ranked by signed epistemic impact; `/media/[id]` — a work's claim ledger and computed Media Truth Score (engine: `src/core/scoring/media-truth.ts`, canonical over prose).
- `/how-it-works` — the Engine of Reason explainer, with a live engine readout.
- `/arguments/[id]/linkage` — an edge's linkage sub-debate; `/arguments/[id]/score` — the edge's impact-provenance page (factor-by-factor derivation).
- `/contact` — contact/contribution pointers (target for all former Contact Me links).
- `/topics` and `/topics/[slug]` — topic hubs: every belief on a topic at its direction/magnitude/specificity address.
- `/demo` — the public playground: a chat statement resolves to its belief page (`GET /api/v1/conversations/lookup`), a pasted thread is mined into candidate arguments and reviewed into the page through the ingestion firewall (`/api/v1/conversations/demo/*`, keyless but capped).
- `/conversations` — imported chatroom/forum threads and the candidates mined from them; `src/lib/conversations/*` is the pipeline (extract, match, import, integrate, outline, lookup). The firewall test in `tests/unit/lib/conversations/` forbids score identifiers in those files.
- `/api/health`, `/robots.txt`, `/sitemap.xml` — public-site plumbing.
