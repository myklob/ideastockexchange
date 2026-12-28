# ISE Belief Page Rules (Canonical)

**This is the authoritative rulebook for generating any Idea Stock Exchange belief page, CBA, blog post, or scored argument content. Read before generating. Every rule has a specific failure mode it exists to prevent.**

This document is referenced by:

- `src/app/beliefs/[slug]/page.tsx`: the live belief page route
- `src/features/belief-analysis/components/DefinitionsSection.tsx`: renders last per Rule 1
- `src/core/scoring/decision-leverage.ts`: the Decision Leverage engine behind section 1c
- `src/core/scoring/evidence-exposure.ts`: the retraction-exposure readout under the Evidence Ledger
- `src/features/belief-analysis/components/ScorecardSection.tsx`: the readout, What the numbers are made of (section 14)
- `tools/static-site/score_reference.py`, `evidence.py` and `sensitivity.py`: the published engine's row rule, the eighteen source types, and the What Would Change the Answer sweep
- `tools/static-site/claim_types.py`: the kinds of claim, the questions a page of each kind answers, and the claim templates written from them
- `templates/belief-analysis-template.html`: the PBworks / wiki template
- Any skill, generator, or prompt that produces ISE belief pages

If you change the rules here, update the code that implements them. If you change the code, update these rules.

---

## Rule 1: Definitions Go at the BACK

Definitions, scoring concept explanations, and terminology glossaries live at the END of the page, never the top.

**Why:** The page is a navigation tool into a scored argument network, not a tutorial. Readers come to see the structured argument, not to be taught what a Linkage Score is. Anyone who needs a definition clicks the link to that concept's own page. Definitions at the top are friction; they push the scored content below the fold.

**How to apply:** If a page has a Definitions section, Scoring Concepts section, or anything labeled "What this is": it goes AFTER arguments, evidence, values, interests, assumptions, CBA, resolution, and belief mapping. It is the last *analysis* section; only People on the Record (history, not analysis), What This Page Needs Right Now, What the numbers are made of (the readout), Add to This Page (the links that post a first entry to each part nobody has filled), the Contribute footer, and Related Topics may follow it. The published static site (`tools/static-site/`) names a few of these differently and adds three that are lists or derivations rather than analysis: Related Beliefs (the other beliefs filed under the same topic, its Related Topics), Structural Checks (faults the shape of the argument shows, none of which moves a score) and Scoring Engine (every computed value and how it was worked out). Those three may follow Definitions too; Ways of Saying the Same Thing and Where This Page Is Used come before it. Definitions are operational (how would you measure it?), not philosophical. The same holds on a topic page: its "What this page does" callout comes after the analysis, below Best Media and above Related Topics and Contribute, never between the metrics and the first continuum.

The readout sits at the back for the same reason the definitions do. The single Score on the heading line is the only number above the arguments; no other score and no verdict is announced before them, and what the numbers are made of is read out only after the reader has seen what they rest on.

---

## Rule 2: No Wikipedia-Style Summary or Background

Do NOT write a "Background," "Summary," "Context," or "Overview" section explaining what the topic is.

Nothing written for one page sits under its heading, or anywhere else on it. The page once carried an
**invitation block** there (a hook, a question and an ask typed for the page) and a typed bottom line in
the readout, and a group page opened with paragraphs on who the group is, how it is organized and who
speaks for it. The owner had all of it removed (December 2026): "I don't want essays written for each
page. I don't want it to be AI summaries. I don't want you to generate paragraphs. I want it to be a
simple template and form that all similar pages share with no differences between any page except what
rises to the top of a specific page based on score results. Remove all commentary, intros, outros like
this from every page on the site and remember never to put them back. Only short explanations with links
to longer explanations in templates that are the same for each similar instance." The cells that held
them are retired and empty (`ise_tables.RETIRED`), and what they held is kept in
`_archive/removed-page-commentary/`. The same holds for an empty part: a part nothing is filed in is not
shown and not listed as missing ("Just hide fields that don't have findings yet"); it keeps an Add link
under Add to this page.

**Why:** ISE does not compete with Wikipedia for topic explanation. People have a billion places to go for "what is public banking." ISE's only value proposition is the ReasonRank decomposition: chopping arguments into atomic scored parts. A background paragraph at the top dilutes that value proposition and makes ISE look like a worse Wikipedia.

**How to apply:**

- No prose intro before the Argument Trees section.
- No callout boxes with historical context or framing.
- No "Sections:" jump list on a PBworks page: Rule 5 rules out the anchor links it needs there (decided 2026-12-05). The built site, where anchors work, puts one line of plain links under the metadata, to the parts of the page in the owner's own words from his template of 2026-03-30 (Arguments · Evidence · Criteria · Assumptions · Cost-Benefit · Interests · Values · Resolution · Definitions), in page order and only for the parts the page has, with no label in front (the owner's direction, December 2026: "people don't care about the ways, just have boring simple links"). It once named the five lists of every belief (Scores, Costs and benefits, Investing, Betting, Conflict resolution), under a label, beside a second line of the same five words.
- Nothing is said twice at the top. The breadcrumb runs to the page above and stops: the belief is the heading right under it, so the trail does not end in "Belief: [statement]". How the page is filed is not at the top either: the Dewey class, the kind of claim, the position on the topic axis, what a draft still needs and who proposed the belief are one quiet, right-aligned line at the foot of the page (the owner, December 2026, of a line that opened "Dewey 791.4": "it needs to be more in the background, right justified or at the bottom of the page"). On the built site a draft carries its mark under the heading and a finished page has no metadata line. A metadata line does not repeat the topic or the page the belief is listed on, which are the breadcrumb's last links (the owner, December 2026: "You are duplicating the same thing twice"). On a claim page whose wording differs where it is listed, one line, `As listed: "..."`, quotes that wording with no link, because the breadcrumb already names the page.
- Breadcrumb → belief statement (its single Score on the heading line) → metadata → on the built site, the line of links → Argument Trees. Nothing else before the decomposition: the Score on the heading line is the only number above the arguments, and the readout of what the numbers are made of comes after What This Page Needs Right Now.
- If the user explicitly asks for a summary, ask them to clarify why. The answer is almost always "move straight to the arguments."

---

## Rule 3: Arguments Are ATOMIC PROPOSITIONS, Not Essays

Every cell in the Reasons-to-Agree / Reasons-to-Disagree tables is a complete, atomic proposition whose pro/con direction is evident from the cell alone: one short claim, not a paragraph, not a claim with evidence attached.

**Why:** Each argument is a belief with its own page, so its cell must stand alone as a claim someone could agree or disagree with; a bare topic fragment ("long-term cost") can't anchor a sub-debate, and a mini-essay dumps evidence into the wrong place and turns the page into a wall of text. ISE only works if each argument is atomic, linkable to its own page, and scannable at a glance.

**How to apply:**

GOOD argument cells (atomic, direction evident, one clause):

- "Financial exclusion imposes a poverty tax on the unbanked"
- "Postal infrastructure already reaches every zip code"
- "Public banks capture political influence"
- "RCV eliminates the spoiler effect"

BAD argument cells:

- Too fragmentary to be a proposition: "long-term cost", "voter confusion"
- Embeds the evidence: "The EITC, which requires earned income, raised single mothers' employment by 6 to 10 percent after the 1993 expansion..."
- Chains reasoning: "RCV eliminates the spoiler effect: voters can rank their genuine first choice without wasting their vote on a non-viable candidate"
- Points outside itself: "Two thirds of households hold the kind of assets these rules restrict" (which rules?), "It reports trades late" (what does?), "would weaken the belief" (which belief?), "The league will redesign its marketing" (which league?)

Test: If the cell contains a percentage, a citation, the word "because," or more than one clause, it's wrong. If it couldn't headline its own belief page as a claim, it's too fragmentary. State the single proposition and stop.

**Where the rest of a compound cell goes.** Nothing argued is deleted when a cell is cut down to one proposition; each part is filed where that kind of thing is argued. "Most Americans in a March 2023 YouGov poll said they love or like pineapple on pizza, so pineapple passes the main test any pizza topping has to pass, which is that people enjoy eating it" becomes the reason "Most Americans like pineapple on pizza"; the poll is a finding on that reason's own page; and the "so" half is the one sentence on the reason's linkage page, which is where people argue whether it bears on the belief at all. A "because" half is a reason to agree on the reason's own page. A second, independent claim is a new reason beside the first. A detail that claims nothing bearing on the page is dropped ("...to spend Christmas with his wife and children" on whether Die Hard is a Christmas movie). On the static site `tools/static-site/atomic/` does this from reviewed decisions and records each one.

**Each argument stands on its own, with its context written in.** A claim has a page of its own and can be a row on several pages, so it is read without the page it was first written under: as a heading, in search, in a list, under a second belief. Name what the claim is about ("a ban on officials owning individual stocks", not "these rules"; "the USA Basketball selection committee", not "the committee"), and give a consequence its condition ("If Hollywood studios relied less on sequels and remakes, fans of film franchises would get fewer new installments", not "Fans of film franchises would get fewer new installments"). Naming the subject is context, not evidence or a second clause, and does not break the atomic rule. On the static site the build enforces the part a word list can see (`tools/static-site/standalone.py`: an opening "It", "They" or "This", a "this" or "these" whose noun the claim has not named, "the belief", "at issue", "in question"); the contribution forms show the same hint while a claim is typed, and intake files a post that fails it with a note saying which words to replace. The part a word list cannot see takes a reader, and the rule for the reader is the same.

---

## Rule 4: Arguments Are NOT Evidence

Arguments are logical claims. Evidence is empirical data. They go in DIFFERENT sections and fail differently.

**Why:** Arguments fail logically (wrong reasoning, fallacies, non-sequiturs). Evidence fails empirically (bad data, weak methodology, small sample). Conflating them means a true data point piled into the argument column inflates the score without any logical scrutiny, and a weak argument in the evidence column looks T1 because it's labeled as evidence.

**How a row counts (the published engine's rule, computed on read, never typed):**

> *sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness*

Truth is the row's own page score on 0 to 1. A reason nobody has argued sits at 0.50, so (2 x Truth - 1) is 0 and the row reads exactly 0, however famous the claim: listing a reason is worth nothing until it is argued, and no score can be padded by listing more. Confidence is how much of the work behind that page has been done (0 to 1); a claim with no page contributes 0. Linkage, Importance and Uniqueness are each argued on a page of their own and read a labelled constant until then (Linkage 1, Importance 0.5, Uniqueness 1). The same rule applies to arguments and to evidence, which is why they can share a column set; they live in separate sections because they fail differently. An argument with a fallacy loses truth on its own page; a finding attached to the wrong argument loses linkage and contributes almost nothing however impeccable the data. The rule is `tools/static-site/score_reference.py`; `src/core/scoring/scoring-engine.ts` still scores A / (A + D) over argument strengths, so a listed-but-unargued reason raises a score there, and that disagreement is open (see CLAUDE.md), not accidental.

**Source type (set by what the claim says, not the instrument that produced it):**

Each finding in the Evidence Ledger names one of the eighteen source types the engine knows (`tools/static-site/evidence.py`). The type sets where the finding's truth starts before anyone argues it. The weight is how far that kind of source can move it: a finding every replication confirms starts at 0.5 plus half the weight, one every replication contradicts starts at 0.5 minus half the weight, and one at half agreement starts at 0.50 whatever its type. The old four tiers (T1 to T4) are retired, and so are the "Argument Score" and "Evidence Score" columns that went with them; a row still carrying a tier renders it as plain text until it is reclassified. They stay retired (decided 2026-12-05): the eighteen source types say what a tier said and set where a finding starts, which a tier never did.

| Source type | Key | Weight | Starts at, when every replication confirms it |
|---|---|---|---|
| Statistics and data, with the source cited | `statistics` | 0.90 | 0.95 |
| Primary official record: statute, judicial holding, agency rule, sworn filing | `record` | 0.90 | 0.95 |
| Randomized controlled trial | `rct` | 0.85 | 0.925 |
| Meta-analysis | `meta` | 0.80 | 0.90 |
| Observational or correlational study | `observational` | 0.75 | 0.875 |
| Historical trend, with references | `historical` | 0.70 | 0.85 |
| Expert testimony with supporting data | `expert_data` | 0.65 | 0.825 |
| Expert or social media claim | `expert_claim` | 0.60 | 0.80 |
| Personal experience or anecdote | `anecdote` | 0.55 | 0.775 |
| Common sense or logic | `logic` | 0.50 | 0.75 |
| Analogy or metaphor | `analogy` | 0.45 | 0.725 |
| Cultural norm | `norm` | 0.40 | 0.70 |
| Intuition or gut feeling | `intuition` | 0.35 | 0.675 |
| News or media report | `news` | 0.30 | 0.65 |
| Survey or poll | `survey` | 0.25 | 0.625 |
| Eyewitness testimony | `eyewitness` | 0.20 | 0.60 |
| Visual evidence | `visual` | 0.15 | 0.575 |
| Historical artifact | `artifact` | 0.10 | 0.55 |

A finding with no source type named starts at 0.50 exactly and pulls nothing either way. A published poll result is a statistic; what the public believes, inferred from it, is a survey. A meme visualizing a published statistic is a statistic. A pundit asserting a claim on video is an expert or social media claim at best, and is usually an argument, not evidence.

**How to apply:**

- Argument cell: an atomic proposition naming a reason. No citations, no percentages, no study names.
- Evidence Ledger row: `Evidence (Producer, Year) / Bears On / Source type / Standing / Confidence / Linkage / Uniqueness / Impact`. Data lives HERE, formatted as Finding (Producer, Year).
- Every evidence item must name what it **bears on**: a specific argument above, identified by its opening words, or this belief directly. Evidence that bears on nothing contributes nothing, no matter how true it is. (In the software this is the `bearsOnArgumentId` edge; null means the belief itself.)
- Visual and video evidence (charts, photos, memes, documentaries, book imagery) belongs in the Evidence Ledger too, typed by what the claim says (a chart of a published statistic is a statistic; footage of an event is visual evidence), and paired with the argument it bears on.
- If a cell in the Argument Tree contains "FDIC data," "Pew research shows," or a number, it's misfiled. Move the data to the Evidence Ledger and keep the proposition in the argument tree.
- Confirmed fallacy claims bridge the two: a community-confirmed fallacy damages exactly the factor its type targets (relevance fallacies hit Linkage, formal fallacies hit the validity component of the Argument Score, evidence fallacies hit Evidence Quality) and is noted inline in the argument cell. An unconfirmed accusation changes nothing.

---

## Rule 5: No Broken Links. Ever.

Never use `href="#"` placeholder links. Never link to a PBworks or blog page that does not exist. Never link to a canonical term if its canonical page hasn't been created yet.

**Why:** Broken links destroy trust in the whole system. A reader who clicks three dead links will never click another. It is always better to show plain text than a link that goes to 404 or to the same page's top.

**How to apply:**

- If the target page exists: link to it.
- If the target page doesn't exist yet: use plain text. No `<a href="#">`. No `<a href="">`. Just text.
- When in doubt about whether a page exists, use plain text. It's safer to miss a link than to publish a broken one.
- Internal anchor links (`href="#some-id"`) DO NOT WORK on PBworks because PBworks strips custom `id` attributes. Don't use them. Use plain text section labels instead.

---

## Rule 6: Score Columns Stay Empty Until Content Exists

Do not assign scores (Truth, Linkage, Importance, argument score, net score) to cells that don't have actual scored arguments underneath them.

**Why:** Fake scores make the page look populated when it isn't. Readers can't tell which numbers are real and which are placeholders, which destroys the value of the numbers that ARE real. Either a score is grounded in sub-argument scoring or the cell is blank.

**How to apply:**

- Placeholder cells: leave blank or use "[pending]" in italics.
- Never use "+0" or "-0" as a default. That's a score, not a blank.
- Never assign a confident-looking score to an argument that has no sub-arguments, no linked evidence, and no linkage evaluation.
- Confidence and Uniqueness cells follow the same rule: blank until the engine computes them. The software carries them as optional fields and renders blank when absent.
- Readout cells marked auto-derived (What the numbers are made of) are computed from the tables above them, never hand-picked.
- A factor with a published starting value is not a placeholder score. On the built site an unargued Linkage reads 1, Importance 0.50 and Uniqueness 1, each printed grey and labelled as a starting point nobody has argued, and an unargued reason's contribution reads +0.00 because the row rule gives exactly 0 (Rule 4). That is the owner's direction (start trusting and argue down) made visible, so a reader can multiply a row out. Any other number with nothing behind it stays blank (decided 2026-12-05).
- A typed number is not a score and is not exempt. Prevalence in the interest tables and the cost and benefit estimates are typed by a person, not computed; each carries its source in the cell or in a parenthetical (`[share] ([survey or record, year])`), and a typed number without a source stays blank. An estimate already typed without one is not deleted (nothing drafted is ever removed): it stays labelled as the author's estimate until a source is filed beside it (decided 2026-12-05).
- Every typed input is labelled typed where it appears, and the page never says "nothing is typed". On a belief page the typed inputs are: the position on the topic axis, each finding's source type, replications and share agreeing, the four labels on each objective criterion, the supporters' and opponents' value ranks, the load-bearing flag on each component, and the cost and benefit estimates and their ranges. The Scoring Engine section lists the ones the page has, and carries no such line on a page where nothing is typed.

---

## Rule 7: Symmetry Between Supporters and Opponents

Every section with "Supporters" and "Opponents" (Values, Interests, Biases, Motivations) must have the same structure, same depth, and same rigor for both sides.

**Why:** Asymmetric treatment is the single most common way debate systems fail at neutrality. If "Advertised vs Actual" appears under Supporters, it must appear under Opponents. If Opponents get three rows of biases, Supporters must get three rows. Any asymmetry signals to the reader that the page is biased.

**How to apply:** Mirror the structure exactly. Both sides get the same table shape, the same number of labeled rows, the same analytical lenses.

---

## Rule 8: Every Table Ranks by Its Rank Key

Every row in every table relates to the belief through a scored relationship: the
ReasonRank performance of that row's own pro/con sub-debate. Tables sort by their
rank key, descending, highest-scoring content first, and the software shows each
table's top five rows and collapses the rest until expanded. The rank key is the
rightmost score column: **Impact** for arguments and evidence, **Expected Value**
for costs and benefits, **Gap** for Core Values Conflict, **Equivalence** for similar beliefs, and
**Score** everywhere else. Rows enter and rank only by how their sub-arguments
perform, never by editorial placement.

**Why:** If editors can order rows by hand, the ordering becomes an argument nobody
can audit. Score-ranked tables make placement itself a claim that traces to scored
sub-debates, and top-five collapse keeps every table scannable without hiding
anything, a row's position always traces to its score.

**How to apply:**

- Every per-row model carries a nullable `score` (Cost-Benefit rows use
  `expectedValue = magnitude × likelihood` as their rank key; Media rows use their
  impact score; Similar Beliefs use the equivalency score).
- Sort descending with unscored rows last: their score cells render blank (Rule 6),
  and blanks must never bury real scores. Until scores exist, Interests rows sort by
  prevalence, which is typed with its source or left blank (Rule 6).
- Render the top five rows, then a "Show N more lower-scoring rows" toggle for the
  rest (`TABLE_TOP_LIMIT` in `src/features/belief-analysis/lib/ranking.ts`).
- Never hand-order rows to promote a favorite. If a row deserves to be higher, win
  its sub-debate.
- The same goes for a topic page's tables: Best Media ranks by each work's influence, argued
  on the work's own page, never by positivity, and the Evidence Ledger by the
  finding's score (decided 2026-12-05).
- On the published static site a belief or claim page's reasons, findings and predictions
  rank by what each weighs in the Score the page leads with, the figure its line ends with,
  heaviest first and ties in the order filed (December 2026), so the order of a table and
  the Score above it are worked out by the same rule.
- Every other table there that shows a Truth beside each claim ranks by it, the highest
  first, ties in the order filed, and a claim whose cell is blank last (December 2026; the
  short tables had kept the order filed until then). Logical Anatomy is exempt, because its
  components follow the parts of the logical form above them; Earliest Found goes oldest
  first; and a linkage page puts its weakest helping argument first, the one that limits the
  linkage.

### Presentation conventions (Rule 8 corollary)

- **Spell words out.** No abbreviated column headers ("Linkage" and "Importance",
  never "Link" / "Imp") and no cryptic placeholder tokens. One exception, for the
  factor line: where a row's factors ride on a line under the claim instead of in
  columns (the published static site, and the linkage and equivalence templates,
  December 2026), they may shrink to their
  initials (T, L, I, U and a finding's S, or T, C, L, I, U on a page whose Score is its
  truth score) only where two tables share a screen that has a pointer,
  each initial showing its word the moment the pointer is on it or its number, or the
  keyboard is on the number, with the word still on the page for a screen reader and
  printed in full on a touch screen. The page draws that word itself and never leaves it
  to a `title`: a browser shows a title only after the pointer has rested still for about
  a second, some viewers never show one, and the help cursor that went with it put a
  question mark where the word was promised. Six columns of numbers beside a
  half-width claim wrapped a thirty-word reason to eight lines and left every number
  cell mostly empty; the line keeps every factor and gives the claim the width.
- **For on the left, against on the right.** On the published static site every pair of
  tables sits side by side, the side for the claim on the left and the side against it on
  the right, wherever each side can have 540 pixels, and the side for above the side
  against below that (the owner's direction, December 2026). A side is half the page, so
  the costs and benefits, the interests and the works print their figures on a line under
  each row, as the reasons and findings do, ending with what the table ranks by.
- **One caption line per section; the full account is one link away** (the owner's
  direction, December 2026, for the published static site). A section's caption says only
  what the layout cannot say for itself: a formula (what a reason weighs, Expected Value),
  a colour key (a grey number is a starting point), that a column is typed by an author, or
  a disclosure about what the section shows. Beside it a section keeps its totals
  lines and the disclosures Rule 6 requires (the typed inputs the page has and the starting
  values, under the Scoring Engine); those are not captions and stay. Anything longer, what
  a section is for, how to read each column, why a rule is what it is, goes on the guide
  page `reading.html` (`tools/static-site/reading.py`), one part per section in the order
  the page prints them after a part on how every table is ranked, and each section's
  heading links to its part ("How to read this"). A column heading or figure whose name does
  not say what it measures (the What Would Change the Answer columns, the lines of the Scoring Engine, and Validity, Drives
  and Interest score under each interest) and the phrases in What Would Change the Answer's last
  column carry their meaning as hover text, each text written once for the whole site
  (`page.js`). A grey number on a list page does not: its key
  is printed once where grey numbers appear, because a list page carries thousands of them. The guide never
  calls an entry a row, as no page a reader meets does. Each part of the guide that has a
  rule on `method.html` (or, for equivalence, `grouping.html`) links to it. The explanations
  had grown to about a quarter of a belief page, the same paragraphs on every one of
  thousands of pages; they were moved to the guide, not deleted.
  `test_render.py::TestTheGuideCarriesTheExplanations` holds each section's caption
  paragraph to 30 words and checks that every heading links a part of the guide that
  exists. The other kinds of page on the built site follow the same rule (December 2026): a
  linkage, importance, interest, uniqueness, equivalence or driver page, and a work's page,
  keep one caption line under each section, and the argued section of each of the six, like
  every section of a work's page from Beliefs This Work Carries to Hidden Assumptions and Bias
  Risks, links its own part of the guide, after the belief page's parts
  (`reading.html#linkage-page` and its five twins, and `#work-page`, with one sub-part for
  each of those sections). The wiki template and the React page still print their longer
  captions.
- **A label is the score's own name, and one number has one name** (the owner's direction,
  December 2026: "Linkage here" was turned down for plain Linkage, then "fix all these types
  of problems"). A column heading, a figure on a row's line, and the word in front of a pair
  of thumbs each use the established name of the score they show or vote on: Truth,
  Argument score, Linkage, Importance, Uniqueness, Total score, Equivalence, Validity,
  Drives, Interest score, Media truth score. On a group's own page (`g/<key>.html`)
  Drives is the truth score of the claim that ties an interest to the group, so it keeps
  its name there too. No qualifier is glued onto the name (not "Its truth",
  "Linkage here", "Linkage to that conclusion"), no second word stands for the same number
  on another page (not "Bears" or "Centrality" for a work's Linkage, "Weighs" for a Total
  score, "Same claim?" or "Equiv" for Equivalence, "Accuracy of what it backs" for the Media
  truth score), and a vote is led by the score it votes on (`Linkage:`,
  `Importance:`), except the vote on whether a claim is true, which is led by `Feels true:`, because a vote
  reports a feeling and never the truth score. Whatever a qualifier was trying to say (whose truth, linkage to which
  claim) goes in the label's hover text.
- **Underscored [Bracketed_Tokens]** in the wiki template are machine-replaceable
  substitution slots: keep the underscores so a script can find them, but keep
  every word readable.
- **An Importance of 0.50 is the default** meaning "not yet differentiated": the
  neutral start (the published engine's `DEFIMP`), neither a penalty nor a claim of
  importance; differentiate it whenever the material supports it.
- **Delete empty scaffolding.** When publishing an instance of the template, drop
  any section that would ship with nothing but blank cells; a short correct page
  beats a long blank one. (The software equivalent: sections like People on the
  Record and Related Topics render only when they have rows.)
- **What nobody has filed is not shown, and nothing says that it is missing** (the owner,
  December 2026: "Just hide fields that don't have findings yet."). The published static
  site takes a column whose heading has nothing under it out of the table, as the last
  step for every table it writes; the column comes back by itself with the first row that
  has something in it. In the same way it leaves off a figure nobody typed (an estimate, a
  range, a reading), a check nothing answers yet, a position on a topic page's scale with
  nothing filed at it, and a section or a side with no rows. A cell in a column other rows
  fill is blank, and says nothing. Words such as unpriced, none stated or not yet read are
  never printed in place of a number. A caption or a note names only the columns, parts and
  typed answers that are there. The link that adds a first row stays, under Add to
  this page. It works the other way too: one entry filed in any part puts that part on the
  page, with the section it belongs to, whatever else the section lacks.
- **Migrations preserve content.** When migrating an old page, keep its filled
  content somewhere on the new page (People lists → People on the Record;
  equivalent phrasings → Similar Beliefs prose) rather than deleting it.

---

### Kinds of claim (Rule 3 and Rule 4 corollary)

Every argument is a belief with a page of its own (Rule 3), and what that page has to show depends on what kind of claim it makes. "Barring members of Congress and the president from owning or trading individual stocks would reduce the use of public office for private gain" is a causal claim. It is true only if the change happens, through a route somebody can name, with everything else held still. Whether that change is good, whose interests it serves and how much each matters, and whether to act on it are three more questions, each answered on a page of its own, and none of them moves the causal claim's truth. A claim can be true and unimportant, or important and false; a page that lets one stand in for the other has stopped measuring either.

`tools/static-site/claim_types.py` defines eight kinds of claim (empirical, causal, predictive, comparative, definitional, value, policy, legal) and the four pages behind a row (linkage, importance, uniqueness, interest). For each it lists the questions a page of that kind answers and the kind of claim that answers each question, so every chain of sub-claims ends at something observed or at an interest somebody holds. The templates `templates/claim-<kind>-template.html`, `templates/importance-evaluation-template.html` and `templates/uniqueness-evaluation-template.html` are written from that file (`python3 tools/static-site/claim_types.py --write`; `--check` fails when one differs), and the built site publishes the same lists as `types.html` and `data/claim_types.json`.

**How to apply:**

- Truth, goodness and importance stay on separate pages. A question that moves the truth of a claim about the world (empirical, causal, predictive, comparative) is answered by claims about the world, never by a value, a policy, an interest or an importance page. `tools/static-site/test_claim_types.py` pins this.
- On the built site the filing line at the foot of every belief and claim page names its kind, links that kind's questions on `types.html`, and says how the kind was read: from the Type typed on the component row that uses the page, from how a row uses it (a finding, a prediction, a law), or from its wording by the published rule list on `types.html#reading`. Wording is matched, not understood, so a misread kind is corrected by typing the component's Type or by rewording the claim. The kind is a reading aid: no score reads it. The React page does not show it yet.
- On the built site a claim page asks one thing first, whether its claim is true: where a belief page has Argument Trees and an Evidence Ledger, a claim page has one section headed "Is it true?" in two halves, "1. Is it logically valid?" (reasons to agree and disagree) and "2. Is it verified?" (findings and predictions, supporting and weakening). Both halves are always shown, because their Add links are where the first entry goes. A line under them gives what each half comes to and weighs, the average of which is the claim's truth, and the section ends with the questions a claim of its kind has to answer, each with where the answer is filed and a link that posts one. Add to this page lists only the parts that kind of claim is asked for. What is listed under a claim is an argument, and the link under each one reads "Respond to this argument".
- Every number on an argument's line opens what argues it. Truth opens the argument's own page at the two halves above. Linkage opens "If this were true ([the argument]), it would necessarily strengthen (or weaken) the belief that: [the belief]", both ends linked. Importance opens how much it would matter to the belief. Uniqueness opens the other ways of saying the same thing: broader versions upstream, narrower ones downstream. A listing nobody has argued yet opens a page that asks the question with both claims filled in, with a link that posts each kind of answer. Claims are placed upstream or downstream by what somebody filed, and otherwise by wording, which the page says beside each; wording moves no truth score and is never read as linkage.
- A row filed under a question it does not answer is a linkage problem, not a deletion. Argue it down on its linkage page and file it on the page whose question it answers.

### Agent provenance traces (Rule 6 corollary)

Arguments submitted through the agent ingestion API (`/api/v1/ingest`) carry an
expandable "Show the work" trace in their Argument Trees cell: the submitting
agent, its rationale, the Five-Step Linkage Check answers, and the evidence
provenance. The trace is display-only. The five-step `provisionalEstimate`
renders bracketed (e.g. `[0.8]`) because it is the author's placement-time
bracket, superseded by the engine; it is never shown as a computed score, and
nothing in the trace feeds any score column.

---

## Canonical Section Order

The July 2026 revision adds the Scorecard readout, per-row relationship scores on
every table, the **Logical Anatomy** decomposition, and row-based Falsifiability and
Cost-Benefit tables. The second layout update adds the Evidence Ledger's **Bears On**
column, spelled-out column headers, inline confirmed-fallacy notes, **People on the
Record**, and the **Related Topics** footer. The third layout update prints the
published engine's row rule, adds the **Confidence** and **Uniqueness** columns to the
Argument Trees and the Evidence Ledger, adds **What Would Change the Answer** (the
sensitivity sweep) after Decision Leverage, replaces the four evidence tiers with the
engine's eighteen **Source types**, gives People on the Record a **Source** column,
marks Prevalence as typed with source, and moves the Scorecard to the back
as **What the numbers are made of**, after What This Page Needs Right Now, so that the
heading line's single Score is the only number above the arguments. The October
2026 update brings the template and these rules to the shapes the published static site
builds: Objective Criteria with four typed labels, predictions split by which way they
follow, a Range column and Net by Category (since November 2026 Totals for Each
Category and Net by Unit) and Who Gains, Who Pays under the cost-benefit tables, a Gap column on Core Values Conflict, interest tables of Validity x Drives,
a computed Primary Conflict Pair line, Dispute Types with a Linkage row and the computed
kind marked, media rows that are shown and not counted, and the built-site sections
(Ways of Saying the Same Thing, Structural Checks, Scoring Engine, Cite This Page). The
React page (`/beliefs/[slug]`) still renders the earlier shapes of sections 3, 4, 7a to 7d,
7g and 8 and has not yet been migrated. The source of truth is
`templates/belief-analysis-template.html`.

Breadcrumb (`Home › Topics › Category › Subcategory`, then the page this belief is listed on when it is
a row on another page, stopping at the page above and never naming the page itself, Rule 2), then the
header: Belief statement, with the page's single Score on the heading line (the only number
above the arguments; blank until computed). It is named in one word, Score, and a click
on it opens the rule that scores this kind of debate, worked through with the page's own
numbers: a belief or claim counts every reason, finding and prediction from the moment it
is posted; a linkage, uniqueness or interest page counts a reason once it is argued; an
importance page takes the most valid need at stake. The
truth score, what the page passes up to the pages that use it, is printed in that panel
and in the readout, never as a second number on the heading line (the owner's direction,
December 2026) → on the built site, the draft mark on a draft, small, grey and right-aligned, and no
metadata line on a finished page (what a vote measures is said at the foot, 14b; the topic and the
page this belief is a row on are the breadcrumb's and are not repeated here; the Net Belief Score
lives in What the numbers are made of, not here) → on a prediction's own page, by when and how it is
checked, on a line of its own, because the claim cannot be judged without it → on a claim page whose wording differs where it is
listed, one line, `As listed: "..."`, with no link, because the breadcrumb's last link already names
that page → on the built site, the line of links to the page's parts (Rule 2) → Argument Trees.
No summary or background (Rule 2).
When an open prediction-market contract exists on this belief's score, a one-line
**market pointer** follows the header (an affordance, not a summary): it links the
contract on `/markets` and restates the firewall: prices predict the engine, never
feed it. Renders nothing when no open contract exists.

**The filing line** closes the page, after Related Beliefs, small, grey and right-aligned: Dewey N, the
topic's Dewey Decimal class, only when the topic's `dewey` column is typed and never a placeholder /
Kind of claim, which sets the questions the page has to answer (built site: linked to `types.html`
with how it was read; never scored) / on the built site, what a draft still needs and who proposed
the belief / Position on the topic axis (typed, not scored). The captions and totals under each table
are small, grey and right-aligned too, so the claims and their scores are what a reader sees first.

0a. No invitation block. The hook, question and ask once boxed under the H1 are gone, with every other
   sentence written for one page (Rule 2).
1. **Argument Trees**: one two-sided scored table (Reasons to Agree / Reasons to
   Disagree), each side with `Argument / Score / Confidence / Linkage / Importance /
   Uniqueness / Impact` (spelled out, no abbreviated headers). The caption prints the
   row rule, `sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness`,
   and says that a reason nobody has argued reads exactly 0 (Rule 4). Each argument cell is the claim (a
   complete atomic proposition), the single most famous supporting quote inline
   (italic, small), then the submitter as `~Name`; community-confirmed fallacy
   claims render an inline note naming the factor they dent (Rule 4). The published
   static site prints its factors as a line under each argument rather than as columns,
   and they are the inputs of the rule its heading's Score is counted by, so the reasons
   beneath a Score add up to it: on a belief or claim page, counted by every reason,
   `Truth / Argument score / Linkage / Importance / Uniqueness`, spelled out, then the
   reason's `Total score` at the end of the line, which is `(Truth + Argument score) x Linkage
   x Importance x Uniqueness`, Argument score being the reason's own Score, the number
   its own page leads with, and Linkage being the argument-to-conclusion linkage: it and
   Importance belong to this use of the reason and not to the reason, which each word's hover
   text says and the label does not; the line under each side gives what that side's
   reasons weigh, and the Score's working adds them to the findings and predictions. A line
   by the truth score's rule read 0 under every reason nobody had argued, beneath a belief
   whose Score read 56% (December 2026). A page whose Score is its truth score (linkage,
   uniqueness, equivalence, driver and interest pages) keeps that rule's line, `Truth /
   Confidence / Linkage / Importance / Uniqueness` with the row's `Total score` at its end (the
   Rule 8 corollary says when either may shrink to initials). **Every score
   cell is a doorway** (a blank cell is never a link, per Rule 6): Score opens the
   child belief's own page, Linkage opens the edge's linkage debate, Importance
   opens the importance sub-belief when one sources it, and Impact opens the
   score-provenance page (`/arguments/[id]/score`) showing the full
   derivation, factor by factor, with a live
   uniqueness trace. Confidence and Uniqueness render blank until the engine
   computes them (Rule 6). Pro Total / Con Total row, then the **Net Belief Score** line.
   The Net Belief Score is reported as a **share and margin**, the net divided by the
   belief's own `Pro + Con` total, not as a bare numerator. A bare "+9.2" floats free;
   "58% of the argument weight, a +15-point margin" is actionable. This is the *internal*
   denominator (the belief vs. its own rebuttals). See `docs/THE_DENOMINATOR.md`.
   The published static site does the opposite on its heading, by the owner's direction
   (December 2026): its Score is the bare signed sum, everything for less everything against,
   free to range like a price and not a percentage, so that one argument can score 17 and
   another 5 and each one's linkage decides what it adds to a given belief.
   Under a reason that needs them, a line reads `Necessary helping arguments:` with each one
   linked to its own page: the claims that have to be true before the reason, if true, bears on
   this belief (the owner, December 2026: "Arguments with lower linkage scores that need
   connecting arguments should list necessary assumptions"). "Die Hard is an R-rated film built
   around killing" counts against its being a Christmas movie only if a Christmas movie has to
   share the values Christmas celebrates. They are filed on the reason's linkage page, because
   they belong to that one step; the linkage reads no higher than the weakest holds up; and a
   claim that only adds support, without which the reason would still bear on the belief, is a
   reason to agree and not a helping argument. Each helping argument is followed by its own
   `Linkage`, how far the reason needs it: 1 until somebody files a reason that the reason bears on
   the belief without it, and lower after (the owner, December 2026, of a claim listed as necessary
   that he judged was not: "You would need linkage scores for these 'necessary' arguments"). That
   number opens where such a reason is posted, on this page and on the linkage page alike, and
   showing that the step does not need a helping argument loosens its hold. A reason that needs
   none shows no line.
   Under a reason that has them, a line reads `Similar arguments:` with the reasons on its side
   that read nearly like it or that a uniqueness page compares with it (the uniqueness page says
   how far the two make one point), each linked and followed by its `Total score` on this page, and ahead of it
   `Better arguments:` with the ones whose Total score is higher than this reason's (the owner,
   December 2026: "We can have separate arguments, but we should group similar arguments and link
   to 'more important' or 'better questions' or 'better arguments.'"). Which argument is better
   is read from the scores and never typed. On a claim's own page, Where This Page Is Used names
   under each page that lists it as a reason up to three `Better arguments:` there, the reasons on
   the same side with a higher Total score than it has.
1b. **Contrast Class** *(only when the topic has a rival option set)*: the *external*
   denominator made visible: the mutually exclusive rivals this belief is priced against,
   each with its own argument-tree score `S` and an **opportunity-cost value**
   `OCV = S(this) − max S(rivals)`. Exactly one option (the field winner) has `OCV > 0`.
   Every option's score must trace to its own belief's tree, never a fabricated constant
   (Rule 6). Options rank by score descending, nulls last (Rule 8). Comparative arguments
   ("rival Y beats X") belong here, not in the con column.
1c. **Decision Leverage** *(software only; only when something is actually at stake)*: the argument
   table read sideways: which edge is worth settling next. One row per edge from the
   tree above (`Argument / Leverage / Weight / Open / What would settle it / Status`),
   ranked by Leverage descending. **Leverage** is the points of conclusion score still
   at stake on that edge: `weight × openRange × 100`, where `weight = |linkage| ×
   importance × uniqueness × 0.5^depth` (the impact formula with truth factored out, so
   weight × 100 is how many points of impact move per unit of truth) and `openRange` is
   the weighted shortfall across four resolution gaps: evidence 0.40 (1 − the child's
   grounding), linkage 0.25 (`1/√(1+votes)`), examination 0.20
   (`1/√(1+min(support, opposition))` over the child's sub-arguments *and* its evidence
   by side), scoring 0.15 (1 while the child sub-debate is unscored). Status is the
   quadrant on (weight ≥ 0.35, openRange ≥ 0.40): **Crux** carries weight and rests on
   little, **Load-bearing** carries weight and is supported, **Open but minor**,
   **Settled or minor**. The "What would settle it" cell names the widest gap and links
   the page where it closes (the child belief, the linkage sub-debate, or the
   score-provenance page), plain text when no such route exists (Rule 5). A closing
   line reports the total at stake and flags **concentration** above 0.5, where one
   unresolved edge is carrying the verdict. Engine-computed from scores the page already
   shows (`src/core/scoring/decision-leverage.ts`); never hand-ranked, and the whole
   section is omitted when every edge is settled. Explainer:
   `/algorithms/decision-leverage`.
1d. **What Would Change the Answer** *(only when something sits beneath the page)*: the
   sensitivity sweep: which single input, moved alone, would change this belief's
   score. Every claim beneath the page is held at false and then at true, one at a
   time, and the whole graph is recomputed. One row per input (`# / Input / Truth /
   Confidence / If false / If true / Move / If settled / What it does here`, the last left
   off where every input shown only moves the page), ranked by the larger of Move and If settled. **If false** and **If true** are where this page's truth lands;
   **Move** is the distance between them; **If settled** is the same distance with the
   input's confidence held at 1, which is what the input would be worth once the work
   behind it is finished, so the gap between Move and If settled is the value of doing
   that work. The flip point, where the page crosses 0.50 and the conclusion changes
   sides, is found by bisection against the one engine, never by a second formula. An
   input that moves the page by less than 0.005 is inert. A closing line says how many
   inputs were not shown, how deep the sweep looked and how many inputs sit deeper, and,
   when one input alone can flip the conclusion, that the verdict rests on one claim.
   The sweep is one input at a time: it finds single points of failure and does not
   test correlated inputs moving together. Engine-computed and never hand-ranked. The
   static site computes it (`tools/static-site/sensitivity.py`); the React page does
   not yet, because `src/core/scoring` has no sensitivity engine, so the section
   appears in the template and not on `/beliefs/[slug]` until one exists.
2. **Evidence Ledger**: one two-sided table (Supporting / Weakening), each side with
   `Evidence (Producer, Year) / Bears On / Source type / Standing / Confidence / Linkage /
   Uniqueness / Impact`. Items are formatted as Finding (Producer, Year); **Source type**
   is one of the engine's eighteen (the table in Rule 4), spelled out in the cell, and
   it sets where the finding's truth starts before anyone argues it; a row counts by the
   same rule as an argument row, so a finding nobody has argued or sourced reads exactly
   0; the
   Bears On cell names the argument the item bears on by its opening words (linking
   into that argument's sub-debate) or reads "this belief". **Standing** is the
   verification lifecycle, and it is not decoration: it decides how much of the row's
   impact the engine counts: Verified in full, Unverified and Disputed at half,
   Falsified at nothing, and *Unrecorded* (no status on the row at all) in full. A row
   is never shown without its standing, because a reader cannot otherwise tell a checked
   source from an unchecked one carrying the same weight. Below the table, when anything
   is actually at risk, a **retraction exposure** line reports how many of the points the
   belief draws from evidence rest on standing nobody has established, how many rows are
   counted in full on no record, how many are weighted by an unconfirmed source-type
   claim, and, above half, that the score should be read as provisional. Engine-computed
   (`src/core/scoring/evidence-exposure.ts`); omitted when every row is established.
   **Standing is software only.** The published static site has no verification
   lifecycle in its tables, so every row there is the Unrecorded case and counts in
   full; its ledger prints no Standing column rather than a column that reads
   Unrecorded on every row. Under each finding a Bears on line names its target, then it
   carries the factor line `Starts at / Truth / Linkage / Importance / Uniqueness /
   Strength`, with `Total score` and `EVS` at its end, every factor of the Score's rule shown so
   the row can be multiplied out: a finding weighs what a reason does times its Strength,
   `1 + ESIW x ERQ x ERP/100`, with no ceiling. Testable Predictions carries a reason's
   line, Uniqueness included, ending in `Total score`.
3. **Objective Criteria** (`Criterion / Score / Validity / Reliability / Linkage / Importance /
   Latest Reading`, with how it is measured, the Reading That Would Strengthen and the Reading That
   Would Weaken printed under the criterion; the published static site sets those two readings side by
   side, strengthen on the left), each criterion is itself a belief with its own page,
   and Score is that page's truth. The published static site heads that column Truth, because a page's
   one Score is the number on its heading. Validity, Reliability, Linkage and Importance are labels typed by
   the author, not computed, and no score reads them; the page says so. The Reading That Would Strengthen
   and the Reading That Would Weaken must differ from each other: a criterion both sides expect to come
   out the same way tests nothing. Every page includes at least one **deliberately failing criterion**,
   scored low with its reasons, because a rubric with no failing example does not show readers where the
   line is. A criterion fails when its Validity or Linkage is typed Low or its own page argues below 0.50
   (a Low Reliability does not count); a page whose criteria include none is asked for one in What This
   Page Needs Right Now and noted in Structural Checks, and neither moves a score. Latest Reading is a sourced
   number somebody has found; its column is shown once one of the page's criteria has one. These four labels are the criteria's columns; the older export's Independence
   Score and Criteria Type are not used (decided 2026-12-05).
4. **Falsifiability Test** (`Evidence That Would Strengthen / Score / Evidence That
   Would Weaken / Score`, each row a realistic, bet-specific score-mover) +
   **Testable Predictions**, two tables, Follows If the Belief Is True and Follows If the
   Belief Is False, each `Prediction / Result So Far / Confidence / Linkage / Importance /
   Contribution / At Stake`, with the timeframe and how it is checked under the prediction and,
   where its importance page lists any, the interests at stake with the side that holds each.
   At Stake = Confidence x Linkage x Importance x Uniqueness x (1 - |2 x Truth - 1|), what a
   pending prediction would add once settled; the footnote says so, and says the share of
   predictions that are dated with a linkage reading of 0.50 or more.
5. **Logical Anatomy** (the heading on the built site, in the template and on the React page; it
   was "Logical Anatomy & Foundational Assumptions" until December 2026, when Foundational
   Assumptions became the sub-heading below): the belief's logical form
   (ANDs/ORs), the Component Claims table (`Component Claim / Type / Stated? /
   Load Bearing (typed) / Truth / What it silently assumes`), whose heading marks the
   load-bearing flag as typed, not argued, and whose footnote gives logical validity as argued and
   as counted, after the weakest load-bearing component where one has been argued or sourced; then **Foundational Assumptions**, the owner's
   heading, two-sided: `Required to Accept This Belief / Score / Required to Reject This
   Belief / Score`, his words for the two sides, each claim with its Score (the built site's
   narrow Truth column). On the built site
   Foundational Assumptions is a sub-heading carrying `id="assumptions"`, which the Assumptions
   link in the line of links opens; until December 2026 the two sides sat there with no heading,
   as "Required to accept the belief" and "Required to reject the belief"
6. **Cost-Benefit Analysis** (the built site's heading too, as in the owner's template, December
   2026; a plain-words pass had named it "What Acting On This Would Cost and Gain"): a **Potential
   Benefits** table and a **Potential Costs** table, the owner's words on the built site and in the
   template (the built site had said "Benefits" and "Costs and risks"), each
   `Claim (links to its own page; who gains or pays under it) / Category (Units) /
   Magnitude / Range / Likelihood / Expected Value`, ranked by Expected Value with
   subtotals only within a category. Magnitude and Range are typed; Likelihood is the
   claim page's truth. A row nobody has priced shows its Likelihood alone and goes last, the
   likeliest first among those, and the Structural Checks count the priced rows with no range. The published static site puts
   Potential Benefits on the left and Potential Costs on the right, prints the units and category
   under the claim, and prints the figures as a line under it rather than as columns:
   `Estimate` (the magnitude) and `Range` (`Low end` or `High end` where only one is typed), each
   where it is typed, and `Likelihood`, with
   `Expected value` at its end where there is an estimate in a unit (one with no unit is added to
   nothing until the unit is typed). On the built site **Totals for each category** (`Category /
   Benefits / Costs / Benefits, expected value / Costs, expected value / Net`; an entry with no
   unit is in no category), **Net by
   unit** (`Units / Benefits, expected value / Costs, expected value / Net`, one row for each unit with an estimate on both sides;
   left off where each unit belongs to one interest the page lists, because Who gains, who pays
   then shows the same figures) and **Who gains, who pays (by interest)** (`Interest / Benefits,
   expected value / Costs, expected value / Net`, shown only when it has rows: an interest the
   page lists that gains or pays something priced; a side priced in more than one unit says in how
   many and gives no net) follow, all computed. In every one of them a net needs an
   estimate on both sides, because a side nobody has priced is not worth 0, and a total with no
   estimate behind it is blank. The readout, What the numbers are made of, carries a Net expected
   value line only where some unit has a net, and says how many costs and benefits it leaves out
   for want of an estimate, and how many for want of a unit. Then
   **Short vs. Long-Term** (`Short-Term (0-2 years) / Score / Long-Term (5+ years) /
   Score`; the owner's own words, which the template had lengthened to "Short vs. Long-Term
   Impacts" and a plain-words pass on the built site had made "Short-term against long-term", and
   its sides are his "Short-Term
   (0-2 years)" and "Long-Term (5+ years)", where the built site had said "Short-term (0 to 2
   years)" and "Long-term (5 years and beyond)")
7. **Conflict Resolution Framework** (the built site's heading is **Interests, Not Positions**,
   chosen in a later plain-words pass and kept, decided 2026-12-05). The order stands: values and
   interests come after the assumptions and the costs and benefits, as the template and the page
   have them. It opens with the **Pipeline readout**, computed
   from the scored rows below (never hand-authored): interests both sides actually
   share (cross-side similarity, both clearing the Resolution Floor), the primary
   conflict pair (highest validity-weighted linkage-accuracy unshared interest per
   side), genuine value conflicts (values both sides hold, ranked far apart), and compromise
   candidates (cost/benefit items where a likelihood shift ≤ 15 points flips their
   category's net: the winnable disagreements). On the built site its sub-headings are, in
   this order and in the owner's words (December 2026): Core Values Conflict (7a), Interests
   and Motivations (7b and 7c side by side, sides Supporters and Opponents), Shared and
   Conflicting Interests (7d), Advertised vs. Actual Motivations (7f), Dispute types (7g), and
   then **Resolution**, the heading the owner's template of 2026-03-30 gives compromise,
   obstacles and biases together, carrying `id="resolution"` (the target of the Resolution
   link in the line of links) and shown only when one of its four parts has a row: Best
   Compromise Solutions (7e), Best Alternative to a Negotiated Agreement (7j), Primary
   Obstacles to Resolution (7h) and Biases (7i), each under its own heading below it. Until then the built site called them "Interests of each side",
   "Shared interests", "Best compromise", "Advertised versus actual motivations", "Obstacles
   to resolution" and "Cognitive biases", with no Resolution heading.
   - 7a. Core Values Conflict, the owner's heading for it (`Value / Supporters Rank / Opponents Rank /
     Gap / Why Rankings Differ`, then a "What would shift these rankings?" row). The two
     ranks are typed by the author and say so; Gap is the only typed input to the
     computed kind of dispute (7g). Both sides rank the same values; the older export's
     "supporting values versus opposing values" split is not used, and what a side says
     it values against what drives it is the Advertised vs. Actual sub-table, 7f
     (decided 2026-12-05). The sub-heading was "Shared values, different rankings" until December
     2026, when the owner's own words came back.
   - 7b. Interests and Motivations, the Supporters side (the owner's heading over both sides; the
     template's two headings were "Likely Interests of Supporters" and "Likely Interests of
     Opponents" until December 2026) (`Interest / Validity / Drives / Score / Value`,
     and under the table a "Pretextual or low validity" line naming the interests argued down to
     0.20 or lower, the owner's band for an invalid interest, only when the side has one; a side
     with none has no such line. Until December 2026 the bar was 0.50, so one weak objection
     printed a plain public interest under the word pretextual at 0.49). Each interest is one sentence that says who wants what ("renters
     want housing they can afford"), with what it is measured by and its Prevalence under
     it. Validity is argued on the interest's own page by the mirror test; Drives is the
     driver page, whether this interest is really why the side holds its position (Linkage
     Accuracy in the interest scoring methodology); Score = Validity x Drives. Prevalence
     is typed by a person, not computed, so it carries its source in a parenthetical, and
     a typed number without a source stays blank (Rule 6). The published static site puts
     the supporters' interests on the left and the opponents' on the right, under the one
     sub-heading Interests and Motivations with the sides Supporters and Opponents, each side
     strongest first by Validity x Drives, prints the value under the interest as "Value it
     serves", and prints `Validity` and `Drives` as a line under it, with `Interest score` (their
     product) at its end: not Score, because a page's one Score is the number on its heading.
   - 7c. Interests and Motivations, the Opponents side (same columns, symmetric). An interest filed as at
     stake with no side stands under the two, headed Interests with No Side Yet, with its Validity
     alone, until somebody files it on one
   - 7d. Shared and Conflicting Interests (the built site's sub-heading too): Shared Interests
     table (`Shared Interest / Validity / Compromise direction / Score`) + the **Primary
     Conflict Pair** line, computed, never typed: the interest with the highest Validity x
     Drives on each side, each with its two factors, and the share of the paired weight on
     the supporting side
   - 7f. Advertised vs. Actual Motivations (rows: Advertised reason / Actual driver /
     Evidence for divergence / Divergence Score, columns Supporters / Opponents)
   - 7g. Dispute Types (`Dispute Type / The Specific Disagreement / Evidence That Would
     Move Both Sides`; rows Factual dispute, Definitional dispute, Values conflict, Linkage
     dispute), the kind computed from the page's own tables (evidence on both sides,
     linkages argued down, value-ranking gap, a 0.1 margin; otherwise a mixed
     dispute) marked "leading here". When the table marks a kind, the footnote reads only
     "The kind marked leading here is computed from the tables above. A definitional dispute
     is not computed." Otherwise it names the computed kind, or says that none leads yet
     because nothing listed carries weight, and for a mixed dispute that no one kind leads
     the others by 0.1, so none is marked. The link to how the kind is worked out
     (`method.html#dispute`) is on the readout's Kind of dispute entry, not in the footnote.
     The built site's sub-heading is Dispute types.
   - Resolution (the owner's heading over the next four; `id="resolution"` on the built site):
     - 7e. Best Compromise Solutions (`Shared Premise / Proposed Synthesis / Why This Is
       Difficult / Score (interests satisfied)`)
     - 7j. Best Alternative to a Negotiated Agreement (`Supporters / Truth / Opponents / Truth`):
       what each side would do if nothing is agreed, each entry a claim with a page of its own.
       The name and the test are the owner's: "A resolution only holds if it beats every
       party's walk-away." Whether a compromise beats a side's best alternative is argued on
       the compromise's own page, as a reason. No score reads this part, ease of resolution
       included, and nothing works out which side has the better alternative.
     - 7h. Primary Obstacles to Resolution (`For Supporters / Score / For Opponents / Score`;
       the heading already says obstacles, so the sides do not repeat it)
     - 7i. Biases (`Affecting Supporters / Score / Affecting Opponents / Score`)
8. **Media Resources** (two-sided: `Work (Author, Year) / Type / Linkage / Quality / Influence /
   Importance / Total score`, Total score = Quality x Linkage x Influence x Importance). The rows
   are **shown, not counted**: the belief score is arguments, evidence and predictions only,
   because a book is a container for reasons rather than a reason. The published static site
   puts Supporting on the left and Weakening on the right and prints `Type`, `Linkage`,
   `Quality`, `Influence` and `Importance` as a line under each work, with `Total score` at its end.
   Linkage is the work's linkage to this belief, the same number the work's own page shows as
   Linkage beside the belief. On a belief or claim page, whose Score counts every reason, a
   work's Total score is counted the way a reason's is, Quality x Linkage x Influence x
   Importance, and each side ranks its works by it; on a page the row rule scores it is
   (2 x Quality - 1) x Linkage x Influence x Importance.
9. **Legal Framework** (`Supporting Laws / Score / Contradicting Laws / Score`, the owner's
   words for the two sides, where the built site had said "Supporting" and "Complicating"), with
   the caption "These laws are shown, not counted; a statute filed as a finding counts as a
   primary official record."
10. **General to Specific Belief Mapping** (the built site's heading too, which had been cut to
    "General to Specific"): the sub-headings **Upstream (More General)** and **Downstream (More
    Specific)**, the owner's words from his template of 2026-03-30, each `Support / Score /
    Oppose / Score`. A Linkage column is shown where a linkage page argues how strongly one
    belief leads to the other; no score reads it
11. **Similar Beliefs** (`More Extreme / Equivalence / More Moderate / Equivalence`, Equivalence the truth
    of an equivalence page). Rows rank by Equivalence, highest first, with unargued rows last.
    A row with no equivalence page prints no number: its Equivalence cell holds only the link
    to the post that would open one (Rule 6). Same-strength paraphrases
    (equivalency 0.90 or more, the merge band) render as prose merge candidates above the
    table, not as table rows; the React page's `PARAPHRASE_THRESHOLD` still reads 0.95
    until it is migrated.
11a. **Ways of Saying the Same Thing** *(built site; renders only when an equivalence page
    connects this belief to another wording)*: `Wording / Characters / Equivalence / Verdict`; the
    shortest wording whose equivalence scores at least 0.90 stands in where space is short. A
    belief filed as more extreme or more moderate is under Similar Beliefs and not here, and a
    wording whose equivalence nobody has argued reads "Not argued yet".
    Every verdict on the site reads an equivalence score on the same four bands (decided
    2026-12-05): 0.90 or more, "Merge candidate: the arguments should live on one page";
    0.75 to 0.90, "Merge with a note naming the difference"; 0.50 to 0.75, "Overlapping:
    keep both pages and name the difference on each"; below 0.50, "Distinct claims: keep
    both and cross-link". A verdict is advice; nothing is merged or deleted. The published
    equivalence score is the equivalence page's argued truth. Beside it the page prints the
    scorecard rule (0.40 x synonym + 0.40 x overlap + 0.20 x argument balance, minus
    penalties), marked printed for comparison and not used, from the inputs the tables hold;
    while any input is missing the row is left off and no number is shown (Rule 6).
11b. **Where This Belief Is Used** *(renders only when the belief serves as a
    reason somewhere)*: what-links-here, every parent debate using this belief
    as a reason (`Used as a reason in / Side / Impact`), ranked by impact
    magnitude (Rule 8), impact 0 rendering blank (Rule 6). One argument, one
    home, every use visible. The published static site shows the Truth of each page
    that lists it, and ranks by that.
11c. **Score History** *(renders only when score events exist)*: the
    accumulation ledger: every engine-computed movement of this belief's score
    (`When / Score / Change / What moved it`), latest first, written exclusively
    by score propagation. The visible answer to the clean-slate problem; nothing
    here is hand-entered, so history rows are never authored (Rule 6 by
    construction). Also served by `GET /api/beliefs/[id]/history`. The published
    static site (`tools/static-site/history.py`) has one line for each day the Score
    changed, the Score when that day ended, under a drawing of the whole record. Every
    day there is counted by the rule in force now, so a line is always something filed.
    It renders on belief and claim pages whose Score has changed at least once.
12. **Definitions** (`Term / Definition / Score`, defined operationally (how would
    you measure it?), not philosophically), last analysis section (Rule 1). The published
    static site heads the last column Truth, the definition page's truth score, and leaves it
    off while no definition on the page has a page of its own, for the same reason
12b. **People on the Record** *(renders only when notable positions are on
    record)*: recorded public positions, preserved for tracing the debate
    (`On record agreeing / Source / On record disagreeing / Source`). The **Source**
    column says where the position was stated (the bill, the floor statement, the
    column, the interview), linked where the source exists, with its date; a name
    with no source is a rumour, not a record. Who holds a belief never changes its
    score: author identity is orthogonal to the final score, so these names carry
    history, not weight. Each listing is itself a debatable claim that the person
    holds the position; contested listings are annotated. **Earliest Found** comes first in the
    section: the oldest record found so far of somebody saying the claim, and of somebody
    denying it, each with its date. It says "found", never "first", because an older record
    can always turn up, and an older one goes above it.
13. **What This Page Needs Right Now** (`# / The gap / Where it goes / Who is best placed to fill
    it`): concrete gaps, updated as they fill: the strongest missing counterargument stated as the shape
    of the argument wanted (not a topic label), an evidence slot (a claim resting on argument alone), a
    criterion nobody has proposed or a proposed one that needs its first reading. The software derives
    these from the tables above (`src/features/belief-analysis/lib/gaps.ts`); none of them require
    agreeing with the page.
13a. **Consensus** *(built site; belief pages with an entry filed)*: `Test / Now / Needed /
    Passed`, the five tests a belief passes when its Score has settled and enough different
    people have tested it (days steady, people who tested it, the largest share one person filed,
    sources checked, reasons tested), then on one line the linkages argued and the
    independent studies cited, with how many were blind. The days steady are read from Score
    History and link to it. It never says people agree or that the belief is true, votes
    are not counted, and no score reads it (`tools/static-site/consensus.py`).
14. **What the numbers are made of**: the readout, formerly the Scorecard. It sits
    here, after the arguments and after What This Page Needs Right Now, because no
    score or verdict is announced before the arguments; the single Score on
    the heading line is the only number above them. It is a readout of the scored
    content above, not a prose summary:
    `Net Belief Score (Pro vs. Con)` / `Strongest pro / con` (**auto-derived**: the top-ranked
    row from each side of the Argument Trees) / `What would move this score most`
    (**auto-derived**: the top-scoring row of the Falsifiability Test) / `How a row
    counts` (the row rule from Rule 4, with the sentence that a claim nobody has argued
    reads exactly 0), plus, in the software, a collapsed **twelve-dimension engine
    readout** (each dimension links to its `/algorithms/*` explainer; null dimensions
    render blank per Rule 6). Cells marked auto-derived are computed from the tables
    above, never hand-picked. Followed by the "How to read this page" box explaining
    score-ranked tables and naming the rank key (Rule 8). On the built site that box is a
    part of the guide page of its own (`reading.html#ranked`), ahead of the sections because
    it is about every table, and the part the section heading links to
    (`reading.html#numbers`) points to it.
14a. **Share this argument** *(built site; belief pages)*: the argument as plain text to copy,
    both sides in it, with links that share it. On the page of a dated prediction that has not
    come due, has no outcome recorded and says how it is checked, **Market Question** comes at
    this point, after it when a page has both: the prediction worded as Kalshi and Polymarket ask for a suggested market
    (`Title` / `The case for it` / `Settlement source` / `Close date`), every cell the
    prediction's own, as text to copy, with Kalshi's instructions, a post that tags Polymarket
    and a form that links a market already listed. A linked market is shown among the page's
    numbers under the exchange's name, **On Kalshi** or **On Polymarket**, and under the
    prediction wherever it is listed. Beside a single market on Polymarket, **Show its price**
    opens Polymarket's own card for it. Neither exchange lets a site open a market, no price is
    copied onto a page, and no score reads an exchange (`tools/static-site/exchanges.py`).
14b. **Add to This Page**: the participation block. On the built site every
    table above carries a form that takes rows (a reason to agree or disagree, a
    finding, a prediction, a criterion, a cost or benefit, an interest) and the
    Related Beliefs section carries a propose-a-belief form; the block's last line,
    on every belief and claim page, opens the form that links the same claim on
    another argument site; the heading line
    carries Feels true and Feels false thumbs after the score badge, with their counts,
    zero included (the who-voted link appears once anyone has voted). As a reader types, claims already on the site that say the
    same thing are shown, and a near-identical one turns the submit button into
    a vote for the claim already here (with something new typed beside it, such as
    a newer reading, into sending that to the maintainer). A thumb is one click, kept in the
    reader's own browser, with a link that has it counted for everyone on GitHub. Under the
    heading's meta line the page asks how much the reader supports the belief, 1 to 10, kept the same way. A vote is shown as what a person feels,
    next to what the analysis says, and never moves a score. On the built site the
    page says so once, in the note on votes under how to take part (what is popular and
    what is strong are tracked apart), never under the heading, and the note that opens the Contribute section at the foot (where this item
    sits in the order above, after the numbers; every table already ends with its own Add link)
    says what a form does and the account it needs and links the guide page for what
    happens after the button and the ways in without a form or an account.
14c. **Structural Checks** *(built site; renders only when one fires)*: `Finding / How
    serious / What it means`, the ten faults the shape of the argument can show (circular
    support, assumes its own conclusion, the same page listed twice, rows that may be the
    same point, rests only on authority, evidence filed above its premise, single-figure
    costs, nothing that would show it false, criteria none of which fails, one side argued).
    Below them, the Possible fallacy table: reasons whose wording matches a published phrase
    list, and, when a claim that reads the same as this one has a fallacy accusation filed
    against it, a line saying so with a link to it. Each is a question with forms to argue
    that it is, or is not, the fallacy. None of it moves a score.
14d. **Scoring Engine and Cite This Page** *(built site)*: `Quantity / Value`, every
    value computed at build time, with how each is worked out as hover text on its name and
    in one table in the guide's part on this section, because the working is the same on every
    page; the totals of what is filed are left
    out while nothing is. It is followed by the list of what an author typed on this
    kind of page and a citation naming the revision the numbers came from.
15. **Contribute / footer**: the three moves, stated and usable: a
    suggest-evidence form (queue-only; a suggestion becomes evidence only on
    acceptance, which runs the same validation as agent ingestion),
    challenge-a-number, and an add-a-reason form
    (the new reason becomes a belief page of its own; no score field is ever
    submitted; the audit lock rejects them and the engine computes scores on
    propagation), and the reminder that every score above is a clickable doorway.
    On high-stakes beliefs the form and API walk the speed bumps: acknowledge the
    strongest current opposing argument (verified server-side) and affirm the moral
    principle the post rests on. On the built site it is the contact line: the maintainer,
    linked to their contributor page, a link to open an issue for anything no Add link
    takes, and the repository, since the Add links under each table are the forms.
16. **Related Topics** *(renders only when the belief has category siblings)*:
    the category cluster: a link to the topic hub (the category-filtered belief
    index) and the sibling beliefs in this cluster, each linked, with the current
    page appearing as plain text, unlinked. The published static site calls it Related
    Beliefs and lists them by Score, the highest first and drafts after complete beliefs,
    each with the Score its own page leads with and this page in its own place.

---

## Topic Pages

A topic page (`templates/topic-template.html`, `render_topic` on the built site) gathers the beliefs filed under one
topic. The rules above apply to it as written; these are the places where it needs saying (decided 2026-12-05):

- **Importance is computed, never typed** (Rule 6): the Topic Metrics line prints the highest importance among the
  beliefs filed under the topic, each read as the validity of the most valid interest the belief lists (the
  importance-page rule). It is grey while nothing behind it is argued, and left off the line, never a constant, when no
  belief there lists an interest. No other number reads it.
- **Dewey** is shown on the filing line at the foot of the page, never under the title, and only when the topic's `dewey` column is typed.
- **What this page does** comes after the analysis (Rule 1), after Best Media and before Related Topics.
- **The Abstraction Ladder** (Continuum 3, general to specific) comes before the Assumption Stack.
- **A position with nothing filed at it is left out** (December 2026): a band of Direction or of the Assumption Stack, a rung
  of the Abstraction Ladder, a level of the Engagement Landscape. The ones shown keep the scale's order. Claim Strength
  shows all four bands, because each band's row also holds the words that give it away.
- **Every cell that lists beliefs** lists them by Score, the highest first, with the draft mark a list carries.
- **Best Media** ranks by each work's influence, argued on the work's own page (Rule 8), not by positivity. A tie
  goes to its Quality, the number the table shows (December 2026).
- **The Evidence Ledger's score column is Truth**, the finding page's truth score. Calling it "Quality" would claim
  something the number does not measure.

---

## Pre-Generation Checklist

Before outputting any ISE belief page, verify:

- [ ] No summary or background section at the top, and no readout before the arguments: the heading line's single Score is the only number above them
- [ ] Breadcrumb reads Home › Topics › Category › Subcategory (then the page the belief is listed on, when it is a row on another page) and stops there; the belief is the heading under it
- [ ] No sentence written for this one page appears on it: no hook, question, ask, bottom line, summary or commentary (Rule 2)
- [ ] Under the heading, no filing data: Dewey N (only when typed), Kind of claim and Position on the topic axis (typed) are the right-aligned line at the foot of the page. A metadata line there is short and right-aligned, naming no topic or page the breadcrumb already links; the Net Belief Score appears in What the numbers are made of, not the metadata line
- [ ] No "Sections:" jump list on a PBworks page (Rule 5); on the built site, only the one unlabelled line of links to the page's parts, in the owner's words, under the metadata line, and no other table of contents above Argument Trees
- [ ] The claim's kind is known, its template's truth questions are answered by claims of the kinds that template names, and whether the claim is good or important is argued on separate pages, never among its truth questions
- [ ] Belief is stated in positive form so the page headlines the supported claim
- [ ] Objective Criteria has at least one deliberately failing criterion scored low with its reasons, and every Strengthen/Weaken pair differs
- [ ] "What This Page Needs Right Now" names concrete gaps with where each goes and who fills it, above Contribute
- [ ] What the numbers are made of sits after What This Page Needs Right Now and shows Net Belief Score (Pro vs. Con), the auto-derived Strongest pro/con and top score-mover, and How a row counts; auto-derived cells computed from the tables above, never hand-picked
- [ ] Definitions section is the last analysis section; only People on the Record, What This Page Needs Right Now, What the numbers are made of, Add to This Page, Contribute, and Related Topics follow
- [ ] Add to This Page sits after What the numbers are made of: a form per table, Agree/Disagree links after the score, and the sentence that a vote is shown and never counted
- [ ] Argument Trees and Evidence Ledger carry Confidence and Uniqueness columns; the Argument Trees caption prints sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness with the sentence that a reason nobody has argued reads exactly 0, and the Evidence Ledger's says a finding counts by the same rule
- [ ] On the built site every caption is one line and every section heading links its part of `reading.html`
- [ ] What Would Change the Answer follows Decision Leverage when anything sits beneath the page (template; the React page waits on an engine), ranked by Move, with the not-shown and sweep-depth line
- [ ] Argument cells are complete atomic propositions with the famous quote inline and `~Name` submitter, no citations, percentages, or study names; confirmed fallacies noted inline
- [ ] Argument Trees and Evidence Ledger each render as a single two-sided table with Pro/Con (or Supporting/Weakening) halves
- [ ] Column headers are spelled out (Linkage, Importance, Confidence, Uniqueness, Standing, Source type), no abbreviations; a factor line shrinks to initials only where each shows its word on hover and on keyboard focus, drawn by the page and not by a `title`, and keeps it for screen readers
- [ ] All evidence lives in the Evidence Ledger as Finding (Producer, Year) with one of the eighteen Source types named and a Bears On target (an argument's opening words or "this belief")
- [ ] Every evidence row shows its Standing, and the retraction-exposure line appears whenever points are at risk
- [ ] Every table sorts by its rank key descending (Impact / Expected Value / Gap / Equivalence / Score), unscored rows sink to the bottom, and the software shows the top five rows
- [ ] Objective Criteria has Criterion (how measured, strengthen and weaken readings under it) / Score / Validity / Reliability / Linkage / Importance / Latest Reading, and says the four labels are typed
- [ ] Falsifiability Test rows are bet-specific score-movers with per-row Scores (plus the nothing-could-falsify note row); Testable Predictions are split into Follows If True and Follows If False, with Result So Far and At Stake
- [ ] Logical Anatomy decomposes the belief (logical form + component claims with Load Bearing (typed))
- [ ] Cost-Benefit rows carry Category (Units) / Magnitude / Range / Likelihood / Expected Value and subtotal only within a category; cross-category conversions are stated out loud
- [ ] Conflict Resolution Framework (Interests, Not Positions on the built site) has all sub-sections in order: Core Values Conflict, Interests and Motivations (Supporters / Opponents), Shared and Conflicting Interests (Shared Interests + Primary Conflict Pair), Advertised vs. Actual Motivations (with Divergence Score), Dispute Types, then Resolution over Best Compromise Solutions, Primary Obstacles to Resolution and Biases (Affecting Supporters / Affecting Opponents)
- [ ] Decision Leverage is engine-ranked (never hand-ordered), each row's "what would settle it" link resolves, and the section is omitted when nothing is at stake
- [ ] Where This Belief Is Used, Score History, People on the Record, and Related Topics render only when they have rows; sections that would ship all-blank are deleted (wiki) or self-suppressed (software)
- [ ] People on the Record carries a Source column (the bill, floor statement, column or interview, with date) beside each name
- [ ] Prevalence and the cost and benefit estimates, the typed numbers, carry a source or stay blank, and every typed input is labelled typed
- [ ] No column, figure, check or side is shown with nothing in it, and no words stand where a number is missing
- [ ] Similar Beliefs puts paraphrases scoring 0.90 or more in prose as merge candidates, not in the table, and every equivalence verdict uses the four bands (0.90 / 0.75 / 0.50)
- [ ] Every link points to a page that exists OR is plain text
- [ ] No `href="#"` anchors anywhere
- [ ] Both sides have symmetric structure in Interests, Advertised vs. Actual, Biases, Obstacles
- [ ] Score cells are blank for unpopulated arguments; Importance 0.50 is treated as "not yet differentiated"
