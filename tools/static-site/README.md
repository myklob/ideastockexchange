# Static site generator: belief pages from two tables

`ISE_Data_Entry.xlsx` is the content: a `pages` sheet (one row per page) and an `edges` sheet (one row per row of
every table on every page). Nothing typed in it is a score. Everything else here is generated from those two tables.
Python 3.11 or newer and `openpyxl` (`requirements.txt`); CI compiles every script on 3.11 so that floor holds.

    python3 render_site.py ISE_Data_Entry.xlsx site/   the website (index, one page per claim, ise.css, page.js, and data/)
    python3 render_site.py content/ site/              the same site, built from the reviewable CSVs instead
    python3 sync_content.py [--check]                  rewrite content/*.csv from the workbook, or verify
    python3 export_db.py  ISE_Data_Entry.xlsx db/      schema.sql, data.sql, a loaded ise.sqlite, JSON and XML
    python3 conformance.py                             check the engine against the expected numbers
    python3 check_assertions.py                        which assertions in the suite never ran
    python3 run_tests.py                               the whole suite, every module at once; CI runs this before it publishes anything
    python3 build_example.py ISE_Data_Entry.xlsx       the formatted Excel workbook (LibreOffice for the recalc step)

## The rules

`score_reference.py` is the scorer of record. It computes every number from the two tables:

    row contribution    = sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness
                          signed, so a claim argued false counts against the side it was filed on and a
                          claim nobody has argued contributes exactly 0
    page start          = p0 = 0.5 + 0.5 x ESIW x (2 x ERP/100 - 1),  w = k x 2 x ERQ / (ERQ + 1)
    page truth (argued) = (POS + w x p0) / (POS + NEG + w), k = 1
    its two parts       = logical validity (that share over the reasons alone) and verification (over the
                          findings and predictions alone); the starting point sits in verification when the
                          page names a source and in logical validity otherwise, so the argued truth is their
                          average weighted by what stands behind each (score_reference.truth_parts, combine)
    page truth          = that average, with logical validity held at the weakest load-bearing component that
                          has its own page and something behind it (weight from held_weight, which never grows with the
                          side the hold would reward, so more support never lowers a score), so
                          truth always lies between its two parts and a hold can only lower it
    cost or benefit     = expected value = magnitude x the claim's truth, with the range magnitude_low to
                          magnitude_high carried through where one is stated; the worst case is every benefit
                          low and every cost high
    belief score        = POS - NEG, open ended, where POS and NEG are the positive and negative
                          contributions as magnitudes (a row lands on the side its sign puts it on)
    a repeated claim    = counts once: a claim page read by more than one reason, finding or prediction
                          row on the same page and side counts at its strongest reading and no more
    importance page     = max over listed interests of Validity x Linkage

A multiplier with no page reads a labelled constant (UNARG 0.5, DEFLINK 1, DEFIMP 0.5, DEFUNIQ 1), and the site shows
those in grey so the reader can see which factors nobody has argued yet. A linkage or uniqueness page that cites
nothing starts at that same constant rather than at 0.50 (`evidence.FACTOR_START`), so opening the page to question a
row's relevance moves nothing until somebody argues there. It used to start at 0.50, which halved every row the moment
its linkage page existed; all 39 such pages on the site had nothing argued on them and were doing exactly that.

**The starting point is load-bearing, not decoration.** A row contributes `(2 x Truth - 1)`, so a page with no rows
reads 0.50 and contributes nothing, so every page above it also reads 0.50, and by induction every page of any
unsourced argument graph reads exactly 0.50 forever. Argument about argument never touches the world. What touches
the world is evidence, so a page may declare what it rests on (`etype`, `erq`, `erp`) and that sets where its truth
starts. A page that declares nothing starts at 0.50 with weight k, which is the rule as it always was.
`test_engines.py` pins the fixed point, so anything that later lets a score move without evidence has to say why.

## The guarantees, and the test that pins each

Outside reviewers keep asking where the invariants are written down. Here, each with the test that fails if a
change breaks it. A failure in any of them means a score has moved for a reason that is not an argument or a
finding, and that needs a reason, not a fix to the test.

    A reason nobody has argued adds exactly 0          test_engines  test_argument_alone_can_never_leave_the_neutral_point
    Only evidence moves a page off its start           test_engines  (the same test)
    A premise nobody has argued holds nothing down     test_engines  test_an_unargued_premise_holds_nothing_down
    Truth stays in 0 to 1; a row adds at most 1        test_scoring  test_every_truth_in_range, test_contribution_is_bounded_by_one_in_magnitude
    No number is NaN or infinite                       test_invariants  TestNoNumberIsUndefined
    A circular argument is refused, not scored         test_engines  test_a_cycle_is_refused_by_name_rather_than_by_running_out_of_stack
    The scorer walks a chain of any length             test_engines  test_a_chain_of_any_length_is_scored_without_the_stack
    The order rows are stored in changes nothing       test_invariants  TestOrderChangesNothing
    A claim listed twice on a page counts once         test_invariants  TestARepeatedClaimCountsOnce
    The same tables give the same site, byte for byte  test_invariants  TestTheSameTablesGiveTheSameSite
    Who added a row moves nothing                      test_invariants  TestWhoAddedARowMovesNothing
    Who proposed a belief moves nothing                test_invariants  test_who_proposed_a_belief_moves_no_number
    Opening an empty linkage page moves no score       test_invariants  TestOpeningAFactorPageMovesNothing
    A row's kind of post (its tag) moves nothing       no scorer reads `tag`; test_vocab pins where each kind files
    A claim that reads alike but says the opposite     test_intake, test_outline_file: never merged into a vote for it
      is never counted as a vote for the other
    A vote moves nothing                               test_render   test_no_vote_moves_any_score
    A fallacy flag moves nothing                       test_fallacy  test_a_flag_moves_no_score
    An accusation carried to a near duplicate moves    test_fallacy  test_a_carried_accusation_moves_no_score
      nothing
    A topic's importance moves nothing else            test_render   TestTopicImportanceIsComputedNeverTyped
    A page's kind of claim moves nothing               test_claim_types  test_the_kind_moves_no_score
    Whether a cause is real is never answered by       test_claim_types  test_whether_a_cause_is_real_is_never_answered_by_...
      whether its effect is good
    A claim stands on its own                          test_standalone  test_no_claim_in_the_tables_points_outside_itself
    A computed similarity moves no truth score         test_similarity  test_it_changes_no_score
    A claim filed on one page never changes how alike  test_similarity  TestHowRareAWordIsWasCountedOnce
      two reasons on another read
    The second strength rule moves nothing else        test_tally    test_it_moves_no_other_number
    Which rule leads a page moves no other number      test_score_rules  test_no_scorer_reads_which_rule_leads_a_page
    The weights under a belief's reasons, findings     test_render   test_the_weights_under_the_reasons_add_up_to_the_score
      and predictions add up to its Score
    Play money moves nothing                           test_market   test_no_stake_moves_any_score, test_no_scorer_reads_the_ledger
    A view prints only what the belief page prints     test_views    test_the_parts_never_reach_the_scorer and the page tests
    Costs in different units are never added           test_views    test_two_units_in_one_category_print_no_total
    A recorded outcome moves a belief's Score and      test_outcome  test_it_moves_the_score_of_a_belief_and_no_other_number_on_any_page
      no other number
    An advertisement moves nothing                     test_ads      test_nothing_but_the_page_builder_imports_the_advertising, test_the_module_imports_nothing_of_the_sites_and_opens_no_table,
                                                                     test_at_run_time_no_scorer_loads_the_advertising, test_the_page_builder_hands_the_advertising_no_score
    Google's advertising runs only on pages a person   test_ads      test_googles_script_is_only_on_a_page_the_file_names, test_a_page_is_named_with_who_read_it_and_when
      has read
    Only the build that publishes carries advertising  test_ads      test_a_build_carries_no_advertisement_unless_it_is_asked_to, test_only_the_command_that_publishes_asks
    The home page lists no claim with more filed       test_render   test_no_card_on_the_home_page_lists_a_claim_with_more_filed_against_it_than_for_it,
      against it than for it, on any card                            test_every_card_that_ranks_pages_leaves_out_what_the_rule_holds_to_be_losing,
                                                                     test_the_zero_line_is_held_at_the_two_decimals_a_page_shows
    A card that says strong or best checks it          test_render   test_a_short_and_strong_list_leaves_out_a_page_whose_truth_score_shows_below_half,
                                                                     test_the_works_card_ranks_by_a_yardstick_of_the_work_and_lists_none_argued_down_on_its_own_page
    Every port gives the same numbers                  conformance.py, run in CI

Two things the list does not promise, on purpose. In a truth score two different claims that say nearly the same thing still count
twice until somebody argues the overlap on a uniqueness page: the duplicate detector flags the pair on the page and
moves nothing there, because a lexical match is a guess about meaning. (In a page's Score, reasons on one side that read
`similarity.MERGE` alike or more share the worth of one until that page is argued.) And independent findings that agree are not
duplicates at all: replication raises a finding's weight through ERQ, which is the opposite of the uniqueness
discount and is meant to be.

## Files

    render_site.py       the site generator; prints an internal link check (must be 0 broken) and each belief's truth.
                         A link is broken when its file was not written, or when it names a part of a page (#id)
                         that the page does not have
    score_reference.py   the scorer and normalize() (specs -> pages + edges)
    evidence.py          the evidence tiers, and where a claim's truth starts because of what it cites
    confidence.py        how much of the work behind a page has been done, and how much its score therefore counts
    sensitivity.py       which single input, moved, would change the answer, and what it would be worth to settle it
    reasonrank.py        the damped walk from the beliefs: how much of the corpus depends on each page
    similarity.py        which claims say the same thing in different words, so padding can be seen; and which pairs read
                         alike but say opposite things (a denial, a comparison turned round, one word swapped: 'expand' for
                         'reduce'), which no path ever merges into a vote for the other
    wording.csv          how many claims held each word and each run of four letters on the day that was counted: how rare a word is
                         is how much it counts for in similarity.py. Counted over the whole site at every build, it let a claim filed on
                         one page move the Score of another. `python3 similarity.py --count` counts it again, which is a change in how
                         Scores are counted (history.CODE) and is left out of wars and bets; the build says when the site has outgrown it
    integrity.py         faults the shape of the graph shows: circularity, question-begging, a page listed twice; and, given the
                         edges table a branch is merged into, any entry the merge would move or lose
    standalone.py        words that point outside the claim they are in ("these rules", an opening "It", "the belief"): a
                         claim is read on its own page and can be a row on several, so it names what it is about. A short
                         published word list, like fallacy.py; the build fails on a claim that trips it, the forms show the
                         same hint while typing (contribute.js carries a copy the tests hold to this one), and intake files
                         such a post with a note saying which words to replace. A prediction's deadline stays in the
                         row's own column, stated once; render_site prints it on the prediction's own page
    atomic/              splits a compound reason into atomic claims (Rule 3): batches.py cuts the reasons not yet judged,
                         atomic.js has one editor rewrite a batch and a second reader try to break each rewrite, and
                         apply.py files the decisions. The reason keeps its page and key and takes the core claim as its
                         words; a "because" half becomes a reason on its own page, a "so" half the sentence on its linkage
                         page, a second claim a new reason beside it, a poll or figure a finding on its own page. A core
                         that comes out saying word for word what a finding on its own page says takes that finding's
                         source and the two become one page, the old address forwarding (content/moved.csv). Nothing
                         argued is deleted; judged.json records every reason judged, in the words it was judged in
    groups/              a page for each group of people with a stake (g/<key>.html, groups.html, conflicts.html):
                         research.js has one researcher per group find sourced interests, stories, arguments, conclusions,
                         record and divisions, then a second reader open every source in three parts; collect.py
                         rebuilds found/<key>.json from the run journals; audit.js has three readers judge whether each
                         tie bears on its interest, and collect.py --audit keeps their verdicts in audit.json; apply.py files
                         only what the second reader confirmed, and marks a tie two readers found unfit, whose interest the
                         page lists last with its Drives "not shown". Before a new group is filed, review.js has a
                         reader list faults on a trial build of its page, edit.js has an editor rewrite the research's
                         words to fix them and a third reader try to break each rewrite, and apply.py applies the
                         rewrites that stand (edits/<key>.json) to a copy of the research.
                         A group is a row of content/groups.csv and its cells are edge rows in
                         ise_tables.GROUP_SECTIONS, which no scorer reads. What a group wants is an interest page (its truth is
                         Validity); the claim tying it to the group is a claim page with the findings beneath it (its
                         truth is Drives); Interest score = Validity x Drives
    views.py             what each view of the beliefs reads off the tables: the two parts of a truth score (logical
                         validity and verification, each the truth rule run on part of a page's rows), a belief's
                         importance, linkage per use, the category a cost or benefit is filed under by its unit, the
                         totals that are allowed to add, and the interests, mutual gain and other factors of a conflict
    market.py            play money: shares in a claim priced at its truth score, a pool on a dated prediction, and a
                         pool on whether a page's Score will be higher or lower on a set day; the ledger is
                         content/stakes.csv, and nothing that scores reads it
    consensus.py         whether a belief has reached consensus: a Score that has settled and enough different people
                         testing it, five tests with published bars; nothing that scores reads it
    history.py           each belief and claim page's Score at the end of each day it changed, and what moved it, worked
                         out from the versions of the tables the repository holds; a nightly job keeps
                         content/history.csv, every page's Score History shows it, and nothing that scores reads it
    marks.py             the nightly job behind a bet on a Score and a war of ideas with a last day: once that day is
                         over it writes the Score the page had when it ended to content/marks.csv, once, and the pool
                         is paid, and the war fixed, from that record
    recount.py           what a change in how Scores are counted did to a belief, a running war or an open pool on a Score, so
                         that it decides neither of the two; history.py finds it, the table is content/recounts.csv, and nothing
                         that scores reads it
    ledger.py            how the tables of wars and bets are read: a line the site could not have written counts for nothing,
                         is named with where it stands, and is kept as it stands when the table is written again
    exchanges.py         Kalshi and Polymarket: each open dated prediction worded as the market question both ask for
                         (title, case, settlement source, close date), from the prediction's own cells, and the table
                         of markets linked to a page, content/markets.csv; nothing that scores reads either
    ads.py               the one advertisement a page may carry beside its content, from ads.csv (an AdSense
                         publisher id and slot, the pages Google's advertising may run on, and sponsors' lines),
                         added to the finished pages by the build: Google's script and unit only on a page a person
                         has read and a `page` line names, a sponsor on every other;
                         shown in the margin only on a screen wide enough for the page and the advertisement both;
                         the file ships empty, so nothing runs, and nothing that scores reads it
    personal.py          the file each belief's own-conclusions page is worked out from, written from scores already
                         worked out; personal.js does the arithmetic in the reader's browser, and no answer comes
                         back (docs/PERSONAL_CONCLUSIONS.md)
    forecasting.py       the Forecasting page (forecast.html): every dated prediction and what happened, written to
                         data/forecasts.json; forecast.js keeps a reader's own forecasts in the browser, scores each
                         settled one by its Brier score, and no forecast comes back to any score.
    wars.py              a war of ideas: one belief or claim, the Score it had the day the war started, and each
                         side's Player strength, which follows how far the Score has moved since; the table is
                         content/wars.csv, and nothing that scores reads it
    site_api.py          the files a game or any other program reads, written under api/v1/ at every build: every
                         belief with its Score and every war of ideas, with the field lists api.html shows
    method.py            the reader-facing methodology page: every rule the contract enumerates, every number a page
                         prints (EVS, kind of dispute, costs and benefits, structural checks), the wiki rules the
                         engine does not run, and what the tool cannot do; every count on it is read from the build
    reading.py           the guide page, reading.html: every section of a belief or claim page, what it shows and how to
                         read it, in page order. A belief page keeps one caption line per section, besides its totals
                         and the inputs it lists as typed, and links each section's heading here; each part that has a
                         rule on method.html (or grouping.html, for equivalence) links to it
    conformance.py       the cross-implementation contract: conformance/corpus.json and conformance/expected.json
    check_assertions.py  which assertions in the suite never ran; its own workflow fails if any of them does not
    run_tests.py         the whole suite in parallel (one process per module, per class for the two slowest), as CI runs it
    sync_content.py      keeps ISE_Data_Entry.xlsx and content/*.csv in step; --check runs in CI
    contribute.js        the browser side of taking part: the duplicate check as a reader types, and the prefilled issue URLs
    intake.py            the GitHub Action side: parses a submitted issue form, re-checks for duplicates, records a vote or opens a PR
    aif.py, argdown.py,  each belief with everything beneath it as a file another argument tool opens: aif/<key>.json for AIFdb
      ameliorate.py      and OVA, argdown/<key>.argdown for Argdown's tools, ameliorate/<key>.json for Ameliorate
    reason_tracker.py    the rule another argument site publishes, run over the same tables for compare.html; no score reads it
    elsewhere.py         links from a page to the same claim on another argument site (content/elsewhere.csv, elsewhere.yml)
    vocab.py             what a post can be: 197 kinds in 14 families, each with where it files, what it can move once argued,
                         and its names in AIF, ASPIC+, Walton's schemes (65 critical questions) and schema.org; vocab.html,
                         data/vocab.json, and the JSON-LD context every claim page's structured data uses
    claim_types.py       what a claim can be: eight kinds (empirical, causal, predictive, comparative, definitional, value,
                         policy, legal) and the four pages behind a row (linkage, importance, uniqueness, interest), each
                         with the questions its page answers and the kind of claim that answers each, so every chain ends
                         at something observed or an interest somebody holds; writes templates/claim-<kind>-template.html
                         and the importance and uniqueness templates (--write, --check), types.html and
                         data/claim_types.json, and reads each claim page's kind for the line at its foot (a Type
                         typed on its component row, else how a row uses it, else its wording); nothing that scores reads it
    score_rules.py       which rule scores each kind of debate, for the one number every heading leads with (Score) and the
                         panel it opens: counting every reason for a belief or claim of any kind, counting a reason once it
                         is argued for a linkage, uniqueness, equivalence, driver or interest page, the most valid interest at
                         stake for an importance page; what a page passes up is still its truth score, and no scorer reads it
    outline_names.py     the Reason Outline's closed lists: the labels (each naming a kind from vocab.py or a place), the
                         sign words, the factor headings and the details; data/outline-spec.json is these lists as data
    outline_read.py      reads an outline into a tree of lines, every stop and notice at once, with nothing looked up
    outline_print.py     prints any page or topic as an outline (p/<key>.txt, t/<key>.txt) that reads back to its rows
    outline_file.py      files a read outline against the tables, all or nothing, and writes the reply that prints it back
    content/votes.csv    the fourth table, one row per (page key, on, GitHub login), latest wins; shown on the page, never scored
    content/proposals.csv  who proposed a belief and when, one row per belief (key, login, date, issue); written by
                         intake, counted on contributors.html as Beliefs started, named on the belief's page,
                         exported as the proposal table; never scored
    content/stakes.csv   the play-money ledger, one row per stake (page key, login, kind, side, amount, the price paid,
                         issue, date, and for a bet on a Score the day its pool settles, the Score it opened at, how many
                         rows and which version the tables then had, and the day it opened); written by intake from the
                         stake form, absent until the first stake, published as data/stakes.csv; shown on invest.html
                         and bets.html, never scored
    content/users.csv    who takes part: one row per GitHub login (name, role, a few sentences, maintainer Y), with
    content/user_links.csv  where to reach each one, grouped as on their own contact page; every login that proposes
                         a belief, adds a row or votes gets a page at u/<login>.html, listed on contributors.html;
                         never scored
    ise_tables.py        the table format: pages, edges, topics and groups; specs_to_tables / tables_to_specs, and both read surfaces;
                         HOLDS is the one list of which parts each kind of page shows, and the forms and the Reason Outline
                         refuse an entry filed where a page has no part for it, saying where it goes; no_place() is the same
                         for one detail of an entry, which is read, answered and not filed
    export_db.py         SQL schema and data, a loaded SQLite database, JSON and XML, plus the analyst views
    build_pages.py       the Excel belief-page renderer (also supplies the constants and wiki link map to the site). Every
                         sheet of a kind keeps the same number of lines, because the other sheets read its truth from a
                         fixed one, so make_room() sizes the tables that grow once for the whole book
    build_subpages.py    the Excel renderer for linkage, importance, interest, uniqueness, equivalence, driver, media
    build_example.py     builds the workbook, recalculates it and checks every engine cell against score_reference
    test_scoring.py      the scoring rules, the confidence rules and the workbook formula strings
    test_engines.py      evidence, sensitivity, ReasonRank and the conformance fixture
    test_similarity.py   the duplicate detector: that it finds duplicates and that it does not cry wolf
    test_integrity.py    each structural check, with a case built to trip it and a case built not to
    test_render.py       the rendered HTML: tiles against the engine table, links, and prose that has rotted
    test_content.py      that the workbook and the reviewable CSVs cannot drift apart
    test_views.py        the views: both parts of a truth score, importance, linkage per use, categories and what may
                         be added, the conflict view, and the list pages that print them
    test_market.py       the ledger's arithmetic worked by hand, the firewall (a build with money in it publishes the
                         same numbers as one without), the stake form through intake, and bets on a Score: the pool,
                         the pages, and the record of Scores marks.py keeps
    test_exchanges.py    a market question holds only what its prediction holds, an address off an exchange's own site
                         is refused everywhere, the form that links a market, and a build with markets linked publishes
                         the same numbers as one without
    test_ads.py          the advertising file read and refused, one labelled advertisement after the content, the
                         widths it is shown at against the page's own, ads.txt, and that no scorer reads any of it
    test_outline_*.py    the outline's names, reader, printer and filer, and the round trip: every page printed and read
                         back adds nothing
    make_artifact.py     variant of the built site with the stylesheet and scripts inlined (for hosted previews)
    requirements.txt     openpyxl

## Where each thing belongs

One question keeps coming back: should the rules live in a spreadsheet, in SQL, in PHP, or in code? They have lived
in all four here, and four implementations of a rule is four chances to be wrong in private. The split now is:

- **Author** in the two flat sheets. They are a boring, wide CSV that happens to live in `.xlsx` for the dropdowns
  and the column comments. No formulas, no formatting to maintain, keys instead of numbers so nothing renumbers.
- **Review** in `content/pages.csv` and `content/edges.csv`, the same two tables as text. A spreadsheet is a good
  place to type a hundred claims and a bad place to review one: a change to a belief shows up in git as
  `Bin 98313 -> 98414 bytes`, which is not a record of anything. The CSVs diff line by line, so
  `git log -p content/pages.csv` is the history of the claims themselves. Either surface builds the site, and CI
  fails if they disagree. Neither is the master; `sync_content.py` writes in both directions.
- **Compute** in Python, in `score_reference.py` and the four engines beside it. The recursive part has to live in
  code: a page's truth is a ratio over its children and then a minimum over them, which no recursive query can
  aggregate its way to, and a spreadsheet can only do it by carrying one sheet per page.
- **Store and query** in SQL. `export_db.py` emits the schema, the data, and a loaded `ise.sqlite` with the views an
  analyst actually opens a database for: `page_start`, `page_coverage`, `page_one_sided`, `page_inert`,
  `evidence_ledger`, `page_orphan`, `page_uses`. `page_start` is the starting-point rule written in SQL, which is
  there to show the non-recursive parts port in a few lines, and `test_engines.py::TestTheSqlPortIsTheSameRule`
  holds it to that by running both on the same input. It had to: the view agreed with the scorer on all 261
  rows of this corpus and disagreed the moment it was given anything the corpus does not contain, because the
  corpus exercises none of the three coercions the rule makes. A replication percentage typed as 150 came back
  as a truth starting point of 1.40, which is not a probability. A port checked only against the data that
  happens to exist is not a port, it is a coincidence.
- **Price with a range, not a point.** A cost or benefit row carries `magnitude`, and optionally `mag_low` and
  `mag_high` in the same units. The rows that state one figure and no range are counted in the structural checks,
  and beside the net where a page has one, because a decision cannot be checked against a point estimate: the reader cannot tell
  whether the answer survives the estimate being wrong, which is usually the whole question. A row nobody has priced
  shows its Likelihood alone.
- **Publish numbers two people can get the same answer for.** Nothing published carries more precision than
  the engine's own tolerance of 1e-9, and `test_render.py::TestThePublishedNumbersAreReproducible` fails the
  build if anything does. One field did: the confidence inside each page's verdict went out raw while every
  other number went through `round()`, so it published seventeen significant digits of a quantity compared to
  nine. Two honest builds of one revision, on two machines, then disagreed in the last bit on 133 of 261
  pages, which reads as the site being irreproducible and was not. With it rounded, a local build of the
  deployed revision reproduces all 261 pages of published numbers exactly, fetched from the live site and
  compared field by field.
- **One set of tables, five shapes, checked against each other.** The same `page` and `edge` rows go out as
  the reviewable CSVs, JSON, XML, a SQL data file and a loaded SQLite database. An analyst picks one and works
  from it, so a field the XML writer drops or the SQL escaper mangles is wrong data with the site's name on it
  in a shape nobody reading the JSON would ever see. `test_render.py::TestEveryExportCarriesTheSameTwoTables`
  compares them row by row and field by field, and was checked by dropping a column from the XML writer to see
  it fail.
- **Publish as data, not only as pages.** Every page writes its computed numbers beside it as
  `p/<key>.json`, indexed at `data/pages_index.json`: truth, confidence, starting point, ReasonRank, work value,
  the structural checks and the sensitivity summary. A score somebody has to scrape out of HTML is a score
  nobody checks.
- **Serve** as static HTML today. A PHP, Node or Next front end reading `page` and `edge` is a drop-in replacement
  for the renderer; it does not need permission from this toolchain, it needs to pass conformance.
- **The Excel workbook is an output, not an authority.** It is still built and its formulas still match, but it is
  no longer how the rules are checked. LibreOffice cannot be driven in a build container, so a check that depends on
  it is a check that stops running.

**The conformance suite is what makes any of that safe.** `conformance/corpus.json` is a small corpus
built to exercise every rule once, plus the five constants and the eighteen evidence tiers, so a
port needs nothing from this repository's source to run it; `conformance/expected.json` is what they score. Any
implementation in any language loads the first, computes, and compares against the second, and both are published beside the site at
`data/conformance_corpus.json` and `data/conformance_expected.json`, because a contract somebody has to clone a
repository to run is a contract that gets read about rather than run. `conformance.py --write`
regenerates them, so a deliberate rule change arrives as a reviewed diff and an accidental one arrives as a failing
test.

Five of those pages are there because of a failure this suite did not catch. The starting-point rule makes three
coercions, and none of them appeared in the corpus, so the SQL port of that rule passed on all 261 pages of the
live corpus and returned a truth starting point of 1.40 the first time it was handed a replication percentage of
150. A rule the conformance corpus does not exercise is a rule nothing enforces, whatever the contract says in
prose. Pages 17 to 21 exercise the three, and a test checks that each of them differs from what a port skipping
the coercion would produce, because a case that agrees either way is testing nothing.

Three more cover the branches where a rule is supposed to do nothing, which is the other way a port goes wrong:
an importance page with nothing listed under it, a load-bearing premise better established than the conclusion
it holds up (the hold on logical validity is a minimum, not a replacement), and a premise stated in words that nobody has
opened a page for yet (which holds nothing down).

## Reading it

The site is proposed for public use, so it has to clear WCAG A, and it did not. Four failures, all now fixed
and all pinned by `test_render.py::TestItCanBeRead`, which checks the rendered output rather than the intent:

- No way past the breadcrumb, on all 261 pages. There is a skip link.
- Table cells whose header a screen reader had to infer from the layout. `ths()` is applied once to each
  finished page, so a column header added anywhere gets its `scope` without the author remembering.
- Links whose entire text was `0.50`. They carry an `aria-label` naming the page the number was argued on.
- The grey that marks an unargued factor was the least readable thing on the page, at 2.5:1 against white. It
  carries information, so it now clears 4.5:1 against every background it sits on, in both themes.

## The views: one set of beliefs, read five ways

A belief page answers several questions one after another: is it true, what would acting on it cost, who wants it
and why, what does it predict. A reader who has one of those questions about every belief had nowhere to go, and
the list of every page printed one number, Truth. There are now five lists, each the same beliefs with the columns
for one question, joined by one line of plain links at the top of each (`render_site.view_nav`), and each headed by
the word its links use. A belief page's own line of links goes to the parts of that page, in the owner's words from
his template of 2026-03-30 (`render_site.BELIEF_PARTS`: Arguments, Evidence, Criteria, Assumptions, Cost-Benefit,
Interests, Values, Resolution, Definitions), and only to the parts it has. `views.py` is the arithmetic they share. None of it is a new score: every function regroups factors
the scorer already computed, and `test_views.py` holds each list to what the belief page prints.

    all.html       Scores               the Score a page leads with, its truth score, the argument-based and the
                                        test-based part of that in their own columns, importance, and under a claim
                                        used as a reason, its linkage and importance on each page that uses it;
                                        a hundred pages to a file, one list for each kind of page, highest Score
                                        first (all.html, all-2.html, all-claim.html, ...), searched as a whole
                                        through data/scores_index.json; every list below is cut the same way, a
                                        hundred to a file, with Previous and Next above and under the table
    costs.html     Costs and benefits   each belief's most likely benefit and cost, the category and predicted value
                                        of each, and the totals for each category
    invest.html    Investing            what a share in each belief costs today, and the play money for and against it
    bets.html      Betting              every dated prediction, the pool on each side, and the prediction's truth score
    resolve.html   Conflict resolution  how far each belief is worked through as a conflict, and its three parts:
      motives.html   Interests          likely supporters, likely opponents, and the primary interest behind each side
      gain.html      Mutual gain        shared interests and the compromises proposed
      factors.html   Other factors      kind of dispute, value gap, objective criteria, obstacles, biases

**The two parts of a truth score.** Logical validity is the argument-based score: the truth rule run on a page's
reasons to agree and to disagree, from an even split. Verification is the test-based score: the same rule run on
the page's own starting point (its source), its findings and its predictions. Those are the owner's definitions
(December 2026), and the pages use them word for word; do not describe one part as the mirror of the other. The
truth score runs the rule over both together and is then held to the weakest load-bearing part, so it can read
lower than either. A part with no weight behind it is its starting value and shows in grey. This is the wiki's
original framing (a truth score combining logical validity with evidence verification) read off the engine as it
runs, not a two-part average like the app's `calculateTruthScoreBreakdown`.

**Importance of a belief.** The importance-page rule (the most valid interest at stake) applied to the interests a
belief lists on its own page. Blank until one is listed. It says whether what is at stake deserves weight, not how
much is at stake; size is the costs and benefits. A claim has no importance of its own: importance and linkage
belong to a use, so the Scores list gives each use a line of its own under the claim.

**A page shows first and explains at its foot.** The owner's rule (December 2026), after the Scores page opened
with a nine-sentence paragraph held to 720 pixels on a page 1,140 wide: explanations go at the bottom, short, and
link to the longer account, and each part of a page says what it is in its heading. So a list page is a title, one
line under it (`deck()`, with a link down to the notes), its counts if it has any (`<p class="facts">`), and then
the list. What the list means comes after the last table, as short notes side by side (`about_list()` for a list
`lists.html` explains, `about_foot()` for the rest, both through `notes()`), ending in links to `lists.html#<key>`
for the longer account and to the method page for the rule (`goes()`). `about.html` is the side page: questions
and answers beside a map of every list and reference page, and `help_line()` puts the way to both at the foot of
every page. No paragraph that explains is held narrower than its column; a note shares its row with other notes
instead. `test_views.py::TestAPageShowsFirstAndExplainsAtItsFoot` holds every list to this, and
`test_render.py::TestThePagesSpeakPlainly` keeps "printed" out of the site's own words: a page shows a number,
lists a claim or gives a total, in `reading.py` as in the other two modules that write pages. On a belief, claim or
work page the same rule puts the note on how to take part first under the Contribute heading at the foot
(`take_part()`): every table already ends with its own Add link. The note is under 60 words and links
`reading.html#take-part` for the rest. The line under a heading holds facts about the page only: what a vote measures
is said with how to take part (`votes_note()`), and how a claim's kind was read is in the panel its Score opens. On a topic page each section's caption follows its table, with the link
to the longer account right after it. A topic section is a heading and not a `<section>` element, so `blurbs_below`
cannot move its caption; `explains()` in `render_topic` holds it until the next section opens. All that sits above a
topic table is the topic's own typed line (what a positive position means, the assumption the two sides split on),
the metrics box holds counts, and what the metrics mean is in notes beside What this page does, after the analysis.
The files in `templates/` still write each caption under its heading, as they did before `blurbs_below`; the built
pages move it.

**Categories.** A cost or benefit is filed under one of twelve categories, or Other, by the words of the unit it is
counted in (`views.RULES`, printed on the method page). Eight are the categories of `docs/automated-cba/SKILL.md`:
Money, Lives, Time, Environment, Health, Freedom, Trust, Innovation. Four more were added because with only the eight,
four rows in ten sat under Other, nearly all of them counted in the same few things: Security (war, troops,
territory), Government (votes, seats, laws), Education, and Culture and sport (audiences, works, results). The order
of the rules is the argument: what the number counts (a currency, lives, a stretch of time) outranks what the row is
about. A unit no rule recognises is Other, never a guess; today that is about one row in seven. The units are free
text, which is the thing to fix at the source. Counts always add. Expected values add only inside one unit, and a net needs an estimate on both sides: a side nobody has priced is not worth 0.

**Play money (`market.py`).** A share for a claim costs its truth score and a share against costs the rest of the
dollar, so money never moves a price and the only way a holding gains is for the truth score to move. A row filed on the
page or beneath it moves it, and so can a change in how truth scores are counted, which nothing leaves out of a share.
A bet is a pool on a dated prediction, paid to the side that was right when the outcome is recorded.
Any part of a holding can be sold back at the day's price; the ledger is read in the order the issues were opened,
because a sale can only sell what was bought before it. Every account starts with 10,000 play dollars. The ledger is
`content/stakes.csv`, written by intake from `.github/ISSUE_TEMPLATE/stake.yml`; it follows the firewall the app's
market layer runs under (`docs/MARKET_LAYER_SPEC.md`): scores go to the market and nothing comes back. Not built: the
ledger in the SQL, SQLite and XML exports (it is published as `data/stakes.csv`).

**A bet on a Score.** A belief or claim page also takes bets on whether its Score will end the calendar month higher or
lower than it began it (ledger kind `score`, `market.py`). Every day is a UTC day. Every bet placed on one page in one
month is one pool. Bets are taken from the 1st to the 15th (`market.LAST_BET`) and the pool settles on the last day of
the month (`market.due_of`). The number to beat is the Score as the month began: everything filed before the 1st,
counted when the pool's first bet is recorded (`market.filed_before`, `render_site.opening_of`) and carried on every row
of the pool. Once the last day is over `marks.py` writes the Score the pool is paid on to `content/marks.csv`
(`.github/workflows/marks.yml` runs it nightly) and never rewrites it. That Score counts each entry by the days it has
stood, a seventh a day and in full from the seventh (`market.stood`, `history.settled`), so an entry posted on the last
day counts a seventh. It is read from that day's own version of the tables by that day's own code
(`history.ended_with`). Tables that cannot be read are never published, so where a day's last version is one of those
the version before it is read; where no version up to the end of that day can be read, the bets and wars that end on it
wait, every other one is settled, and the job ends with an error. The whole pool goes to the side that was right, in
proportion: with H on higher and W on lower, a dollar on higher pays (H + W) / H. Every stake is returned when the Score
shows exactly the number to beat, the page is gone, or nobody backed the side that was right. **Whoever posts can win**:
an account that bets and then files the reason that moves the Score is paid like any other (the owner, December 2026:
"Posters can win. That is the whole point."). How Scores are counted changes on the 1st of a month and at no other
time; `next_rule.py` holds the change proposed for next month, and from the 15th every page shows its Score under it
beside the Score it has. Should the count change inside a month all the same, the number to beat moves as far as the
change moved the Score (below). The bets are play money, and a Score is worded as a question for an exchange that takes
real money only once its page meets `market.READY`.

**Score History.** `content/history.csv` has a line for each day on which a belief or claim page's Score came out different
from the day before (`day,page,score,moved`), back to 2026-09-19, the first day of the tables, and
`content/history_days.csv` names the version of the tables each day was read from and how many entries they held. `history.py` works a day out afterwards
from the last version the default branch held before the day ended (UTC), so it needs a copy of the repository with its whole
history, and refuses a shallow one. A day whose last version cannot be read is worked out from the last one of that day that
can, and says so; a version that cannot be fetched stops the run with nothing written, so a failed download never costs a day.
Every day is counted by the rule in force now: a run first works out the last recorded
day again, and where any Score differs it works out every day again, as it does on the nights that begin a Sunday and a Monday
whatever that day says, so a line is always something filed. `moved` splits
the change into entries (`+0.42 changed for <page> truth 0.50 0.56 argument_score 0.25 1.65; -0.25 added against <page>;
-6.67 result against <page> settled 0.00 0.45; +0.02 others 9`), whose amounts add up to it to the hundredth: every figure on
an entry's line that changed, with its two values, and for a recorded result how much of the question it settles. An entry
is followed by the page it lists, and one with no page of its own by its place in its table, so an entry that is reworded or
given a page is not told as one taken off and another filed. The page shows it as Score History, `p/<key>.json` as `score_history`, and
`api/v1/history.json` gives every belief's Scores by day. `moved.html` and its home page card rank the beliefs by how far
their Score went over the 30 days to the last day recorded (`render_site.moved_most`), both Scores read from the record.
`python3 history.py --write` brings the record up to date by
hand, `recounts.csv` with it, in a copy of the default branch, whose versions its lines name; `--waiting` says whether there is anything to do without
loading the tables.

**Kalshi and Polymarket.** Neither exchange lets a site open a market; both take suggestions and decide what to list
(their help pages, read on the day `exchanges.CHECKED` names, are linked from the method page). Kalshi asks for a title,
the case for it, a settlement source and a close date; Polymarket for a title, a resolution source and evidence of
demand. A dated prediction already holds those, so `exchanges.questions()` words every prediction that has a day, has
not come due, has no outcome recorded and says how it is checked as that question, from its own cells and nothing
else: the title is its sentence, the case is the belief it tests, the source is what its `deadline` cell says after the
day. Its page shows it under Market Question as text to copy, with Kalshi's instructions, a post on X that tags
Polymarket, and a form that links a market; all of them are in `data/market_questions.csv`. A market that already asks
a page's question is one row of `content/markets.csv` (page, exchange, address, title, the day it was checked), added by
`.github/ISSUE_TEMPLATE/market.yml` through a pull request so somebody reads the market first. The page shows it among
its numbers as On Kalshi or On Polymarket, and under the prediction wherever it is listed. An address must be https on
the exchange's own site (`exchanges.fault`); intake refuses any other and a bad row stops the build. It is one way
only: the site fetches and keeps no price or outcome from an exchange, and no score reads one. Beside a link to a single
market on Polymarket a button, Show its price, opens the card Polymarket makes for other websites (`exchanges.card`,
`price()` in `page.js`); a Kalshi link has none, because Kalshi's developer agreement (`exchanges.TERMS`) keeps its
prices for a member's own trading. `content/issues.csv` groups the markets with the most money bet on them into issues
and names, for each issue, the page that argues what should happen (`issues.py`, `should.html`). That page's Market
Question asks whether its Score will be above zero on the last day of next month, and is shown only once the page meets
`market.READY`; `marks.py` writes the Score of every listed issue down at the end of every month.

**A war of ideas, and the files a game reads.** The owner's idea, from an early note of his: a player picks the idea
he thinks is best and his character's strength follows how that idea does, the game downloading the strengths about
once a day. A war is one row of `content/wars.csv`: a belief or claim page, the day it started, the Score the page had
that day, and a last day when it has one. `.github/ISSUE_TEMPLATE/war.yml` starts one from the link among the numbers
on every belief and claim page, and intake writes the row straight to the default branch, as it does a stake, because
nothing typed reaches a page (`process_war`). Both sides start with a Player strength of `wars.BASE`; the side for the
belief gains `wars.PER_POINT` for every point the Score has risen since and loses it for every point it has fallen,
the side against it gets the opposite, and neither goes below `wars.FLOOR`. Scores are compared at the two decimals a
page shows. A war with a last day is fixed at the Score `marks.py` writes down for that day. Unlike a bet on a Score,
a war is fought by posting: a strength moves only with what is filed on the page or beneath it (such as a reason, a finding or a
prediction added, a source named for one already there, or one taken off), and what is added is argued down like anything else. Each war has a page (`w/<number>.html`, one template for all), the list is `wars.html` (written
once a war exists), and `site_api.py` writes what a program reads under `api/v1/`: `index.json`, `beliefs.json` (every
belief with its Score), `history.json` (every belief's Score on each day it changed, and its `steady_score`, for a game
that keeps its own starting line), `wars.json` and `wars/<number>.json`. `api.html`
documents every address and field from the same lists the files are tested against, and v1 is a promise: nothing
under it is removed, renamed or changed in meaning, and a breaking change goes under `api/v2/`. GitHub Pages serves
the files to any origin, so a game in a browser reads them directly. It is one way only: no scorer reads a war
(`test_wars.py` scans the scoring modules), and a war moves no number on any page. A war's page lists what was filed on
its belief, or on a page beneath it, while the war ran, with who filed it and what it counts for on the page it was filed
on, each on the side of the war it was filed for (`render_site.added_since`; a reason against a reason to agree is against
the belief, and an entry on an interest that reasons on both sides serve is on both). `wars.csv` keeps how many entries the tables held when a war began, and entries are only ever appended, so
those past that count are the war's; a war that is over stops at the count `history_days.csv` gives for its last day. The
war's own file carries the same list as `added`. A war keeps its page and its file when the page it is over is folded into another
(`content/moved.csv`) or gone, because a game has the address: it is then headed by the page that says the same now, or by the last part of the old address, and one still
running has no Score to compare. Not built: joining a side under an account, and a tournament over several
beliefs.

**A change in how Scores are counted.** One change in the rule can move every Score with nobody having filed anything, and it
must not decide a war or a bet on a Score. The repository holds every version of the tables and of the code, so each change in the
code that a running war or an open pool has lived through is measured where it was put: `history.py` counts the tables the pages last
showed before it by the code before it and by its own (`history.Chain`; each version's code runs in a process of its own and is asked for
`history.scores`, whose name, argument and answer therefore never change). The difference is what the change did, and it is left out of a
war's Change and Player strength, and of the distance between a pool's line and the Score it is held to. A stock market index such as
the S&P 500 does the same when one company in it is replaced by another. So what was filed counts by the rule a page first showed it by: what was
filed before a change stays as it was counted then, and what is filed with it or after it counts by the new rule. Where the new code cannot count the
tables shown before it, the change is measured on the first a page showed by the new code, so what was filed with the change counts by the old one. Where
the old code cannot count those either, it is measured on the nearest tables that both can count, the ones from before the change first. A page that was
gone when the change came is read on the last version shown that had it. A version whose code cannot count its own tables was never published, and what
it changed is met with the change after it. No war or pool meets a change made after its last day, and nothing filed after that day has a part in how
one is measured, because the Score it ends at is counted from the tables and by the code of that day. `test_recount.py` holds the chain to the rule in
these words on 5,000 made-up histories.

`content/recounts.csv` has a line for each change that moved one of them (`of,key,due,began,code,day,tables,was,now`): the version that
changed the code and its day, the version of the tables, and the Score on them before the change and after it. It has one for every belief
too, where changes made between two runs of the job are one line that names the newest of them, for a game that keeps a number of its own: `steady_score` in `api/v1/history.json` is a belief's Score with every one of its lines left
out. A belief's line comes from the last day recorded, or for a belief that has gone the last day it was there, which the record has by the old
rule and the run has just counted by the new; where the new code cannot count that day's tables, from the newest recorded day before it that it
can (`history.BothWays`). A pool is named by the version it opened from (`began`), because a
bet corrected on its own day opens its pool again, and every bet in it carries the day it opened (`opened` in `stakes.csv`), because an
older form can join it on a later day. Wars and pools are dated by the later of two days, the one the form was sent on and the one the tables it was
read from were put there (`intake.Git.day`), because a form can be read after midnight, or days late when a run is started again.

Where what a change did to a war or a pool cannot be told, the job stops (`history.Stopped`): it writes nothing, says which one it is, and
ends with an error every night until it can be told. Where it never will be, because no tables that have the page can be counted by both codes, a
person tells it with a line in `recounts.csv`. The error gives the line, with BEFORE and AFTER where the two Scores go: put in the Score before the change
and the Score after it, or the same number in both to leave nothing out. As the error gives it, the line cannot be read, so it is never added undecided. A war or a pool whose line names no version of the tables (`commit`), or one the default branch has never held, stops the job as
well, because nothing says which changes it has met. Write in the version the branch held just before the commit that added the line.
One whose page is gone, because it was folded into another, holds nobody up: what can be told of it is written down, and once the page is back it is asked
again about every change since.
While the newest code cannot count the tables it stands beside, nothing can be published, so then the job stops for any war or pool whose page is there.
Each run goes on from what the last one left in `history.csv`, `history_days.csv` and `recounts.csv`, whatever anybody has done to them since
(`history.taken_up`). What was lost, because somebody took the job's commit back or in a merge put right by hand, is there again after the next run, and
where the first two are not as the last run left them every day is worked out again. So a wrong line of `recounts.csv` is never taken out: put its two numbers
right and empty its `tables`. A line that names no version of the tables is a person's, and the job writes over none of those. One that names a version
and that no run of the job left there was worked out on another branch, and goes: the run meets the change under the name it has here. So does any line
whose change (`code`) the default branch has not held, while its war or bet is open, and the job says so. What a run writes names the version the run began with, in its commit (`Counted-from:`), so a
change in the rule, a war or a bet that reaches the branch while it works is met by the next run. What the branch held before a merge is the merge's first
parent, except where somebody committed in a clone, pulled and pushed: git then calls it a merge of the default branch, and the second parent is
followed (`history.Repo.own`). `marks.yml` runs when the site's code
changes on the default branch as well as at night (`--pushed`, which leaves working every day out again to the night), with the history first,
and `marks.py` holds back any war or pool that has met a change the table does not have yet (`history.waiting_for_a_change`). A line of
`wars.csv`, `stakes.csv`, `marks.csv` or `recounts.csv` that the site could not have written is named by `python3 history.py --lines`: a pull
request with one is refused, and no Score is written down for anybody while there is one, because it may be a war or a bet that settles by the same
Score as another. Not covered: a share, priced at the truth score,
and a bet on a dated prediction, paid by how its recorded result reads at every build (`predictions.tracker`). A change in how truth scores
are counted can move either. Nor is anything left out of a question about a Score worded for an outside exchange, which settles on the Score as it was
counted on its day and says so (`issues.as_text`).

**Contributors.** `contributors.html` and each `u/<login>.html` count what a person added by what it is (beliefs
worked on, beliefs started, reasons, evidence, other additions), not rows. A belief counts as started by whoever
`content/proposals.csv` names for it, which intake writes when the belief is proposed, so a belief proposed with no
reason attached is credited to its proposer and no longer to the maintainer (`render_site.added_counts`). The `pages`
table still carries no `added_by`, on purpose. A belief the table names nobody for is counted on the maintainer's
line, so one typed straight into the tables on somebody else's behalf needs a row there. A belief or a row recorded
as added by `anonymous` is counted for nobody, and the row says it was added anonymously rather than linking a page
that does not exist. See How people take part.

## Scale

Measured on a synthetic corpus of 14,480 pages and as many edges, 55 times the published one:

    corpus load, scoring, confidence and ReasonRank              4.5 s
    every page's stats                                          1.3 s
    every structural check, the duplicate sweep included        9.0 s
    sensitivity, one belief with 361 inputs                     0.4 s
    a full publish, 28,970 files, 207 MB                      107   s

Four things had to change to get there, each of them a rule rather than a tuning. Page ids ran to 10,000 and
then raised a bare `StopIteration`. Every page scanned the whole edge table to list what it reads. Every page
scanned the whole duplicate list to find its own pairs. And a what-if cleared the entire memo, so pinning one
input recomputed a belief's whole subtree; it now invalidates only the pages that read the pinned page, which
took sensitivity from 24 seconds a page to 0.4. `test_engines.py::TestItScales` pins all four as bounds on work
rather than on the clock.

Two of the cheap answers were cheap because they had stopped answering, and both are worth naming because
neither failed loudly. "Does this premise rest on its own conclusion" was a search that gave up after four
thousand steps and returned False, so on the corpus this section is about, the check silently stopped firing;
it is now a strongly-connected-component lookup, which is exact and costs nothing. And the duplicate detector
skipped any word carried by more than sixty pages, which made two pages with identical text invisible to each
other as soon as the words they shared sat on sixty-one. The rule is now the one the score already implies,
that a word is skipped only when it carries no weight in it.

That second one is why the structural checks read 9.0 s here and 1.1 s in an earlier version of this table.
The 1.1 s was fast because the detector was not looking: on this corpus, which is fifty-five near-copies of
every claim, it now examines every pair that shares an informative word, six hundred thousand of them in full,
and finds them all. The cost came back down by paying for each half of the score separately. The word half is
exact for every candidate pair straight out of the inverted index; the character half, which is a hundred
times dearer, is computed only for pairs the word half says are worth it, and from vectors built once per page
rather than once per comparison.

## How it publishes

Everything. Every belief in the tables gets its page, however far along it is, and nothing anyone has drafted is ever
deleted: a belief that meets `publish.CORE_BAR` (reasons both ways, evidence, objective criteria, predictions or a
falsifiability test, costs and benefits, interests) is complete and comes first in every ranking; the rest are marked
`draft`, each saying what it still needs, and `data/drafts.json` lists them. `render_site.py --complete-only` builds
only the complete beliefs and the pages beneath them, for a build that has to be finished work only.

`.github/workflows/pages.yml` runs the test suite and then `render_site.py` on every push to `master` that touches
this folder, then deploys: the generated pages sit under `beliefs/`, and `front.py` writes what stands above them (the
home page again, and a page for an address that holds nothing). The repository's Pages source must be set to "GitHub Actions" (Settings, Pages,
Build and deployment).

To change the content, edit `ISE_Data_Entry.xlsx` (the how-to-use sheet inside it explains the columns), run
`python3 sync_content.py`, and push both. Or edit `content/*.csv` directly and run `sync_content.py --to-workbook`.
To add a page, add a row to `pages` with a new key, then refer to that key from `edges`; keys are slugs, never
numbers, so nothing renumbers. To ground a claim in evidence, fill its `etype` on the `pages` sheet, and `erq` and
`erp` when replications are known.

## How people take part

There is no server, so GitHub is the backend. Every belief and claim page carries a form under every table it
has (`render_site.BELIEF_FORMS` lists the twenty-six: reasons by side, findings, what would move it, predictions,
criteria, costs and benefits, short and long-term effects, components, assumptions, interests, values, shared
interests, compromises, best alternatives, motives, disputes, obstacles, biases, works, laws, broader and narrower beliefs, similar
beliefs, definitions, people on the record) and a propose-a-belief form under Related Beliefs; a part of the
template nobody has filled in is left off the page and gets a form for its first row, under "Add to this page". Linkage, importance,
uniqueness, interest, equivalence and media pages carry forms under their argued tables (an importance page for an
interest at stake) and a Contribute line. A work's page follows templates/media-analysis-template.html: its Influence
table, findings and yardsticks for a great work, predictions it made, who gains, assumptions and biases each take a
first row from a form, and `media.html` takes a proposed yardstick for best (filed on the work picked from a list) and a
proposed work (filed on the belief picked from a list). Every topic page carries a
form under each of its cell tables that files a row with the topic as its page, plus the propose-a-belief form.
A page carries no form until someone wants one: what shows under a table is a link ("Add a reason to agree"), and
the forms are written once, to `data/forms.html` (`forms_fragment()`). `contribute.js` fetches that file when the
page has loaded and is idle, and builds a link's form from it the first time the link is used, as a popover over the
page, or in place under the link in a browser that does not know popovers. A form under every table had been half of
all the HTML on the site. The link is a button of one of two small forms at the foot of the page (`github_forms()`:
`gh` for the agree side and `gd` for the disagree side), which hold GitHub's address, the page and the side once; the
button is the table (`name="section"`), its words the form's heading, and `data-o` any wording that differs on that page. It keeps the id the form had
(`add-argument-agree`), so a link to that id (the gaps table, the invitation, the comment intake leaves on a vote)
still lands, and `contribute.js` opens the form. With scripts off, or before the forms have arrived, the button sends
its small form, which is GitHub's issue form with the page, section and side filled in. Three forms stay whole
on the page, each a popover behind a button that opens it with no script: the one that proposes a belief, and the two
on `media.html` that pick their page from a list; a browser that does not know popovers shows those in place, because
the styles that hide a closed one sit behind an `@supports` check.
Each form is a plain GET to GitHub's new-issue address, prefilled from the fields the issue forms in
`.github/ISSUE_TEMPLATE/` declare; a form whose source is a work also takes an address
and the date it was checked, and the cost or benefit form takes a best estimate, a low and a high end, the units
and who gains or pays (each optional; intake copies a number onto the row only when it is one, the units into
`category`, and who pays into `who` when it names an interest page). Every row a submission adds carries named
fields in its `extra` cell: `url` and `checked` for a source, and `added_by` and `added` for who added the row and
when. They ride along in every export (an edge's `attrs`), and the page shows them in a line under the row. They
live in `extra` rather than in columns of their own so that adding them did not change the shape of the tables.

A proposed belief is the one page a submission adds that no row points at, so no `extra` cell can say who proposed
it. `content/proposals.csv` does: one row per belief (`key`, `login`, `date`, `issue`), written by intake in the same
pull request as the belief, whether it came through the belief form or a `Belief:` line of a Reason Outline
(`intake.record_proposals`). `contributors.html` counts Beliefs started from it (`render_site.added_counts`) and
`u/<login>.html` lists them, so a belief proposed with no reason attached is credited to whoever proposed it, and
counts among the beliefs they worked on. A belief the table names nobody for is
counted on the maintainer's line, which is the site's rule for everything that carries no other name; a belief typed
straight into the tables on somebody else's behalf therefore needs a row in `proposals.csv`, or it reads as the
maintainer's. A belief recorded as proposed by `anonymous` is credited to nobody. The belief's own page says who
proposed it ("Proposed by @login on date", linked to their page), and the JSON, XML, SQL and SQLite exports carry the
table as `proposal`, as they carry `vote`. The table sits beside `votes.csv` and outside `pages` and `edges` on
purpose: a column of either that named a person is a column a scorer could read, and
`test_invariants.py::TestWhoAddedARowMovesNothing` refuses one. It is not in the workbook, `sync_content.py` does not
check it, and a Reason Outline printout does not print it.

**What every page shares is written once** (the owner, December 2026: "Make pages lighter"; the site had reached 770 of
the 1,000 MB GitHub Pages publishes). `page.js`, which every page loads beside `ise.css`, holds the column labels a phone
shows, every hover text that reads the same on every row (`render_site.tips()`; a page names one with a short code,
`data-t`, through `tip_attr()`) and the working of each line of the Scoring Engine (`reading.ENGINE_LINES`, printed in
the guide too). A thumb, a share, a bet, a war, a market or a question's link on a page holds the form it opens and the
fields intake reads; `contribute.js` adds the issue's title and the new tab as the link is used (`finish()`), from the
heading and the row it stands in, so the claim is not written again inside each address. A list page's links keep their
title in the address, because there is one of each. The names in a page's structured data are explained by address
(`LD_CONTEXT`). All of it works with scripts off except the hover texts and the titles. A publish stops at 900 MB
(`SIZE_LIMIT`), and the answer is always to write a repeated part once, never to remove an entry.

Under its Contribute heading, at the foot, a page says once what a form does and the free account it needs, and links
`reading.html#take-part` for what happens next, the git path and the ways in without an account. With `contribute.js` (copied beside the pages by `render_site.build`), what a reader types is scored as
they type against every claim in `data/claims_index.json`, which `build()` writes from the FULL tables, drafts
included, beliefs, claims and interests each with its kind (an interest form matches interests only). A
claim whose very words were typed (`fold()`: capitals, spaces, the shape of a quotation mark and a full stop at the end
aside) turns the button into "open it and vote" where the page lists it (`listedHere()`), or into "send what is new about it"
once something is typed beside the claim, and into "add it here as well" where it is elsewhere on the site. One that only
reads alike (`similarity.FLAG`) is shown with an agree and a disagree link and is sent as typed, because one word put for
another turns a claim round as often as not, and which of the two it is takes the checks intake makes: a rule of the
page's own at `similarity.MERGE` took 296 of 300 reasons turned round for the reasons they answered. "Copy as text" puts the submission on the
clipboard, in the shape the intake parses, for a reader without an account. The intake Action (`intake.py`, on
issue open or edit) checks with the Python engine and either records a vote in `content/votes.csv`, converts a
duplicate into a vote (and, when the claim is not yet a row on the page it was filed on, opens a pull request
adding just that row; when it is and the form holds something the row does not, the issue stays open for the
maintainer), or opens a pull request with the new rows. An edited issue brings its pull request up to
date rather than opening a second; one edited into a duplicate, or refused, closes the one its first version opened, and
a vote the first version counted and the new one does not cast is taken back.
`.github/workflows/check.yml` runs the test suite, the templates check, the contract and a full render on every
pull request that touches the site, so "merge when its checks pass" has a check to mean.

A post can name its kind (`Kind of post`, an id from `vocab.py` such as `link.irrelevant` or `fallacy.straw-man`) and
the argument listed on the page it is about (`Argument listed on the page`, that argument's claim key; the field was `Row`
and then `Belief listed on the page` until December 2026, and intake still reads both old headings). The kind decides the section and side, and where it lands: the page,
the row's own claim page, or the row's linkage, importance, uniqueness or equivalence page, which intake opens when the
row has none (`intake.aim`). The kind rides on the new row as `tag` in its `extra` cell and nothing scores it. Every
reason, finding, prediction and work row carries a "Respond to this argument" link (finding, prediction, work) to
`respond.html?page=...&row=...&as=...`, which names the row and the page it is listed on, asks the questions a reader can
ask of it (is it true, does it bear on the page, how much does it matter here, does it repeat another, is its reasoning
flawed) with a post for and against each, and fills both keys into every post link. A post link that names a page
opens the table's own form on the page (`postFor` in `contribute.js`), with the kind of post and the argument filled in, the
check for a claim already on the site and Copy as text; until the forms have arrived it goes to GitHub's form. `vocab.html` lists every kind of post,
grouped by the question it answers (`vocab.GROUPS`), for on the left and against on the right.

Every number on an argument's line opens what argues it (`listing_href`, `TRUTH_AT`). Truth opens the argument's own page at
Is it true?, whose halves are Is it logically valid? (its reasons) and Is it verified? (its findings and predictions).
Linkage, Importance and Uniqueness open the argument's own page of that kind where it has one, and otherwise
`linkage.html`, `importance.html` or `uniqueness.html` with `?page=...&row=...&side=...&as=...` (and the listing's other pages of that kind, `link`, `imp` and `uniq`, so it can link them), one file for every listing
(`render_listing`), filled in from `p/<key>.json`. The uniqueness page lists the other ways of saying the argument, broader
ones upstream and narrower ones downstream (`sayings_of`, `similarity.Similarity.sayings`, `sayings` in `p/<key>.json`): the
ones a person filed first, then the ones placed by their wording, marked as such. No scorer reads them.

`vocab.html` also says that the repository is MIT-licensed for anyone who wants
to run a copy with a rule of their own over the same tables, and points an AI assistant at the brief on `outline.html`.

A vote never moves a score. `render_site.py` reads `votes.csv` when it is present (it is not in the workbook and
`sync_content.py` does not check it) and shows a vote as a thumb up and a thumb down, each with its count, zero
included. The heading line carries them after the Score ("Score 56%", a button that opens the rule scoring the page), with a "who voted"
link to the issues that recorded them, and every row that is a page (a reason, a finding, a prediction, a
criterion, a cost, an interest, a law, a person) carries its own pair. A reason, finding, prediction or work also
carries "Linkage:" thumbs (strong / weak), a vote on the argument as an argument rather than on its claim: it is stored as a vote on
the claim with `on` set to the page the row sits on, counted apart from the votes on whether the claim is true, and
the linkage page for that row (when there is one) takes the same vote on its heading with the same counts. A work's
page carries the pair beside each belief the work carries, as a vote on whether the work is relevant to it. The
hover says "this page" when the vote is about the page being read and names the page otherwise. A row with
an importance page also carries "Importance:" thumbs (high / low), a vote on that page; a row with either labels its first
pair "Feels true:". A thumb is one click: `contribute.js` keeps the vote in the reader's browser (`localStorage`, `ise-votes`), marks the thumb,
and takes it back on a second click; a belief or claim's own page also asks for 1 to 10 (`support_scale`, `ise-ratings`); nothing is sent, and the figure beside the thumb stays the count from `votes.csv`. The link in the note
that appears ("Count it for everyone"), which is also the thumb's own address with scripts off, opens `vote.yml` prefilled, under a title that repeats the thumb and names the claim in words
(`vote_title`, mirrored in `contribute.js`); the form says at its top that nothing needs filling in. Keep every
value in the issue forms a word YAML 1.1 reads as a string: a bare `on`, `yes` or `no` is a boolean, GitHub then
rejects the whole form and opens a blank issue instead, and `test_contribute.py` checks for it. `on` is the last column of `votes.csv`, so a file written before it existed reads as the same table. Once anyone has voted the home page gets a "Recently voted" card
(newest vote first, counts each way) and, once three people have voted on a claim, "Votes vs the analysis",
which ranks voted-on claims by how far the share of votes to agree sits from the truth score. The votes ride
along in the exports as a `vote` table. No votes: no cards, no counts. The engine rule stands: a claim nobody
has argued is worth exactly nothing, however many people like it.

Play money works the same way and is just as inert. The "Buy shares: for · against" links on `invest.html` and on
every belief and claim page, and the "Bet that it: happens · does not" links on `bets.html`, open the stake form
(`.github/ISSUE_TEMPLATE/stake.yml`: page, kind, side, amount). A side somebody holds also carries a "Sell shares
back" link. `intake.process_stake` checks that the page exists, that an investment or a sale goes on a belief or a
claim, a bet on a dated prediction that has not settled, and a bet on a Score on a belief or claim from an account that
has added nothing to that page since the month's pool opened, that the account has the amount left of the 10,000 it
started with, and for a sale that it holds that much on that side (the amount can be the word all); it computes the
price from the tables as they stand, writes one row to `content/stakes.csv`, pushes it to the default branch the
way a vote is pushed, and answers with the shares bought or what the sale made, and what is left. The issue is closed once the stake is recorded, and an edit to it is read all the same (`intake.yml`). Edited on the day its stake was made, it replaces that stake; after that day the stake stands and the edit is refused, so nobody prices shares again at a later price or takes a bet back out of a pool. A form that says what is recorded of it already leaves the stake as it is: it was read before, by a run that failed afterwards and was started again. A run of any form that is started again once the form has been corrected does nothing, because it is given the form as it was before (`process`, `again`). A first bet on a page that lands after somebody else's joins the pool that one opened, with its number. The runs for one issue wait for each other, so a form is never written down after its correction. A stake that cannot be taken is answered
in a comment and closed, not failed. It touches no table a score is computed from, and `test_market.py` checks that.

## Reason Outline

A form takes one row; a Reason Outline takes any number, as plain text a person can write anywhere (or ask an AI to
write) and send through the outline issue form on GitHub, the one way in. A block starts at the left edge with `Page:` and a page's address or `[key]`, or with
`Belief:` and a new claim; every line under it is one claim, pushed in two spaces under the line it is about, with `+`
or `-` for its side, an optional label for its kind (`Does not follow:`, `Matters less:`, `Statistics:`, `Cost:`, or any
vocab.py id and a colon but `house.vote` and `house.new-belief`, which are written as a `Vote:` line and a `Belief:`
header) and its details on lines of their own (`Source:`, `Checked:`, `Estimate:`). `Linkage:`, `Importance:` and
`Uniqueness vs [k]:` under a row argue that row's factor pages, opened empty for the first line filed under them, to
any depth. It is built on Argdown: `+`, `-`, indentation and `[name]: words` mean what they mean there.

`outline_names.py` holds every name, `outline_read.py` reads the text alone, `outline_file.py` settles what needs the
tables (which page a line lands on, whether its words are already a page or a stored row, what it may set and what it
may only compare) and `outline_print.py` writes any page back in the same form. `build()` writes every page as
`p/<key>.txt` and every topic as `t/<key>.txt`, and every page links its printout next to the take-part paragraph; a
printout sent back matches every line to the row it came from and adds nothing, a line added to it adds its own rows,
a line left out deletes nothing, and a line edited in it becomes a correction request. `outline.html` explains the
language to a reader, with the brief for an AI assistant, and `data/outline-spec.json` carries the closed lists for a
program. The fourth issue form (`.github/ISSUE_TEMPLATE/outline.yml`, label `outline`) is filed by
`intake.process_outline`: one stop and nothing is filed, and the reply on the issue lists every stop by its line;
otherwise the post's votes go to the default branch in one commit (a vote on a page the post itself adds goes in the
pull request instead, since that page is not on the site until it is merged), its rows to one pull request whose body is the reply,
and the reply on the issue shows every new key, every match and every near match. Where the four modules make a choice
the language left open, or part from it to follow the stored data, their docstrings say so under Decisions.

## What a mutation sweep found that reading did not

Every check here passing says the suite noticed nothing wrong. It does not say the suite would notice. So each
numeric constant in the five scoring modules was changed, one at a time, and the whole suite re-run. Seven
changes to rules survived, meaning each could be made and every check in this repository would still pass.

Three were the labelled constants DEFLINK, DEFIMP and DEFUNIQ, which are the multipliers most rows in this
corpus actually read, because almost no row has a linkage, importance or uniqueness page yet. They survived
for a reason worth keeping: this repository held the five constants twice, once in `score_reference.py` and
once in `build_pages.py`, and the copy the site reads was the second one. Changing the scorer's copy moved
nothing and nothing said so. The numbers now live once, in the scorer; `build_pages.py` keeps the labels and
the meanings and reads the values, and `conformance.py` checks the scorer's copy against the one the corpus
file declares.

One was the sign on the agree side of the evidence table. The conformance corpus had exactly one evidence-agree
row and it pointed at a claim sitting on the neutral line, so it contributed exactly 0 and the sign it was read
with had no consequence. A row pointing at an established finding is in the corpus now.

One was the confidence the scorer defaults to when nothing attaches a real one. Two paths use it that way, the
command line this file documents and `build_example.py` with no corpus to gate on, and neither was exercised
anywhere. Both are now.

Two more were rules held up by a coincidence, which is the same defect wearing a different face. The contract
says a row pointing at no page reads UNARG for truth and 0 for confidence, so it contributes exactly nothing.
UNARG is 0.5 here, so the truth term is 2 x 0.5 - 1 = 0 and the row contributes nothing whatever the confidence
factor says; setting that factor to 2 changed no number anywhere. The test that pins it now moves UNARG off the
neutral point, which separates the two halves of the rule so each has to hold on its own. The same went for the
starting weight `prior()` returns when nobody passes k: every caller that reads the weight passes it, and the
ones that do not only ask whether the page is classified, so the default was free to be anything.

The first sweep of this kind reported 527 of 527 caught, which was a measurement with no control and no
meaning: see the section above on a build that cannot name itself.

## The gates, and whether they can fail

Four commands stand between a bad change and the live site: `sync_content.py --check`, `integrity.py content`,
`conformance.py --check`, and the link count the render prints. Each was trusted because it had always passed,
which is the weakest reason to trust anything, so `test_gates.py` breaks the thing each gate is for and checks
the gate says so, and says it usefully: the sync gate has to print the row, the column and both versions; the
cycle gate has to name the loop; the conformance gate has to print the number it expected; the link gate has to
name the link it could not resolve. All four pass.

Writing that file produced a false finding worth keeping. The first link-gate injection changed `href`, which
renames the output file as well as the link, so the link resolved and the gate looked broken when it was not.
A control can be wrong in the direction of reporting a defect that does not exist, and the way to catch that is
to read the message the gate prints rather than only its exit code.

## A build that cannot name itself says so

`cite()` and the build stamp read the revision from git, and when there is no revision, both used to render
nothing at all. So a build from an export, a tarball, or any copy that is not a checkout produced 261 pages
with no citation block and no provenance line, and looked exactly like an ordinary build. The numbers were
right and nothing on the page said they could not be tied to a state of the argument or reproduced from one,
which is the whole reason the citation exists.

Both now render either way and name the build as unidentified when it is. The tests cover both, because the
one that only checked the in-repo case was also what hid this: a copy of this directory outside the repository
failed two tests, which is how a mutation sweep run against copies scored a meaningless 527 out of 527.

## What a green suite does not say

It says how many tests passed. It does not say how much was checked, and the difference is not academic here.
An assertion inside a loop over a collection that turns out to be empty, or in a branch this corpus never
reaches, reads in the file exactly like one that can fail and verifies nothing. `check_assertions.py` runs the
suite, writes down every assertion call the first time it is made, and fails if any was never made, one on the line of
its own `if` included. It costs about what the suite costs. It runs in its own workflow (`assertions.yml`), on every push
to master that changes a test or the checker, nightly, and on demand, and not before a publish, because content alone can
stop an assertion from being reached. A red run there means a test stopped checking what it says.

Two were live the first time it ran, and both were in checks written to catch real defects. The sensitivity
suite asserted that no input is ever reported as flipping a page whose range does not straddle the line; every
belief in this corpus sits on the neutral line with nothing decisive beneath it, so no row carried a flip value
and the assertion never executed. The range readout asserted that the structural check stays silent when every
priced row states a range; no row in this corpus states one. Both now run against a corpus built to reach them,
and each ends by asserting it got there.

That is the same failure as the SQL port agreeing on 261 pages and returning 1.40 on the first typed input, and
the same as the duplicate detector passing a test that it finds what a full sweep finds on a corpus where no
word sat on more than sixty pages. A check that can only pass is not a check, and the corpus you happen to have
is not a test suite.
