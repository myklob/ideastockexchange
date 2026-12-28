# Session handoff

The list of what is left to build is `tools/static-site/tasks.csv` (published as `tasks.html`), not this file. This file
keeps what past sessions did and learned.

## 2026-12-28: the owner's objections to the stock-ban page (branch `claude/busy-lovelace-sln780`)

The owner read the page ("The page reads right") and then objected twice. A helping argument listed as necessary under "A ban on officials
holding individual stocks removes the conflict of interest itself..." was not, he said ("We can't prove that and don't have to prove that"),
and the page's own claim "isn't a very good argument... It doesn't matter if it would reduce the use of public office for private gain."

- For the claim as the page words it (the ban **would reduce** the use of public office for private gain) that helping argument is needed:
  if owning stocks never leads to misuse there is nothing to reduce. His arguments are for the policy (officials **should** be barred), which
  is the draft `members-congress-president-barred`. A second reader, given his words and the drafted entries, said the same before being told.
- His arguments are filed there in his words: the ban removes an incentive, with "a rule that rewards officials for the wrong thing should
  be fixed without waiting for proof" (his software-bug analogy, the delay tactic, that misuse can rarely be proved, what the rules of
  government are for) and no "just trust me" (with the history of abuse) as reasons on its linkage page, so one argument counts once;
  the honey trap; the unnecessary temptation, marked as overlapping the first. The second reader reworded five of nine. "Honey trap" is kept
  with what it draws said in the sentence, because alone it reads as a sting. Nothing was filed against them; the reader's objections were
  given to the owner in the reply.
- The "should be barred" page listed "would reduce the use of public office for private gain" as a premise the belief fails without, so
  What Would Change the Answer said that claim "breaks it alone". The owner's words are that it does not matter whether it would, so the
  premise is kept and no longer marked load-bearing. No number moved: the hold was not binding.
- Every helping argument now shows its own Linkage under the argument (`needed_fact`), which opens where a reason that it is not needed
  is posted. None of the 2,342 on the site has such a reason yet.
- The list of claims that read alike had reached its cap in `test_similarity` (one pair for every eight claims): master was four pairs
  under it and the eleven new sentences added five. The cause was the helping arguments filed on every belief earlier in the month: 265
  of 2,211 flagged pairs were a helping argument beside the argument or conclusion it was written for, which share words by design. Such
  a pair is now flagged only at `MERGE`, as a reason beside its claim already was (`Similarity.helping_of`). The cap was not changed, and
  no Score reads the list. A pair weighed side by side on some page is still flagged.
- Marking two reasons as one point (`Repeats`, `Overlaps`) moves no Score until that reason has evidence behind it. A task line says to
  count it from the day it is posted, as linkage is.
- ASKED the owner whether the finished page's headline should become the "should be barred" claim. HE SAID NO: "We can have separate
  arguments, but we should group similar arguments and link to 'more important' or 'better questions' or 'better arguments.'"
- Built for that answer: under an argument, `Similar arguments:` and `Better arguments:` (`similar_line`), the arguments on its side that
  read nearly like it or that a uniqueness page compares with it, each with its Total score, the higher-scoring ones named as better; and
  on an argument's own page, up to three better arguments under each page that lists it (`better_there`, in Where This Page Is Used).
  It reads scores and moves none. "Better questions" has no display of its own: nothing on the site scores one question against another.
- On the "should" page, "would reduce" was a premise and is now one reason to agree (the same entry, refiled where it stood, because a
  claim is listed once on a page). His "It doesn't matter if it would reduce..." is a Side issue reason on that listing's importance page,
  worded as a second reader advised ("The case for barring ... does not depend on showing that the bar would reduce ..."): his target is
  the demand for proof, and "does not matter" would not survive the objection that an incentive is worth removing only for the conduct it
  produces. A Central reason in his words sits on the importance page of "removes an incentive", and a Different from reason keeps the two
  from sharing worth by wording (they read 0.78 alike; without it each counted half). The should page's Score went from +1.69 to +2.31.
- WHAT THE OWNER MAY NOT LIKE, said to him plainly: by today's scores "would reduce" (0.62) is the better argument and "removes an
  incentive" (0.25) the similar one, the reverse of his view, because the first has findings under it and his three have nothing filed
  under them. Importance reads 0.50 on both: an importance page reads no reason. Counting importance and same-point reasons from the
  day they are posted is the second task line, and by the monthly rule it can go in on 2027-02-01 at the earliest.
- A FAULT FOUND BY FILING THEM: his two were the first reasons on any importance page. `test_render` (every reason on a factor page
  takes a vote) failed because the page showed its interests and nothing else, and `test_wars` (a war looks only under pages a Score
  reads) because `read_by_a_score` took every reason on every page as read. Another session's change, merged the same day, shows such
  reasons under Reasons It Matters More or Less (`MATTERS_TITLE`); this branch built the same thing, dropped its copy in the merge, and
  keeps the other half: `read_by_a_score` skips a reason on an importance page, with a test in `test_tally.py`.
- A second reader judged the page's 16 helping arguments against the conclusion that the ban is good policy (the session gave that
  conclusion by mistake; it is the one a retitled page would have). Needed as written: that a ban would stop some trading disclosure
  leaves, that officials would not make up all the lost gain another way, that being elected does not make a ban unworkable, that a stake
  in the whole market can lead to misuse. Not needed: "sometimes leads a federal official to use public office for private gain" under the
  conflict-itself and the president's-gap arguments, "much of the gain would move" under the real-estate argument, "the people kept out
  are less likely to misuse office" under both cost arguments, "courts might strike it down" under the lawful-activity argument. Stronger
  than the step needs: "sometimes leads" under the committee-trading and disclosure arguments (enough: the stake could sway the work or
  appear to), "some trade on what they learn in office" (enough: they learn what they could profit from), "one of the main ways" under the
  returns argument, "many members would keep trading" (enough: some), "most would choose blind trusts" (enough: a trust could be required).

## 2026-12-27: the 33 faults on eight popular belief pages (branch `claude/cool-curie-ia75ub`)

The owner answered "Fix the other pages" to "Have you read the stock-ban page, so I can start fixing the other belief pages?". That was
read as leave to fix faults on every page; new content on other beliefs is asked about in one more question (first line of `tasks.csv`).

- Every fault on The Beatles, LeBron James, streaming pay, AI-written novels, school phone bans, film sequels, pineapple on pizza and
  Colorado zoning is fixed where it stands, and the list of them is gone (it is in this branch's history as
  `factcheck/page_faults.json`). Nine findings that repeated a fuller one are folded into it.
- Two readings were needed. The first four readers, given the reworded entries and their sources and not told what had been wrong with
  them, objected to about half, and most of the objections held when the source was opened: a study of poems cited for poems and
  stories, "widely regarded" where the source says "called", an order that ranks grant applicants described as holding grants back, a
  count of users written as accounts. The second three asked for seven smaller changes. So a reworded sentence needs a second
  reader as much as a new one does.
- The Evidence Ledger showed a finding filed on a belief and under one of its reasons as two rows. It is one row now, which names both.
- Scores moved on seven of the eight and nowhere else. The Beatles, Colorado zoning and (just) school phone bans went from above zero to below it, because
  findings that bore only partly on them have that argued on their linkage pages now; each page's Score History names what moved it.

## 2026-12-27: a linked Polymarket market can show its price (branch `claude/cool-curie-ia75ub`)

The daily job took the task on showing what a linked market is trading at. Neither way it named was open: Kalshi's developer
agreement keeps its data for a member's own trading, and its API refuses a request from another site's page. Polymarket makes a card
for other websites, so a link to a single market there now has a button that opens it (three pages: the ceasefire belief, its prediction, and
Nvidia as the most valuable company). The rest of the task is a question for the owner. The reading of Kalshi's whole list on December
23 went through that API, so the task to search again now says to use a web search. The task on what each contributor wants to work on
waits for a second contributor. The tasks before this one change what other beliefs hold and wait for the owner to read the stock-ban page.

## 2026-12-26: a topic comes back from Ameliorate, Debate Map compared, what is at stake in a prediction (branch `claude/cool-curie-ia75ub`)

The owner asked whether there was anything else to do for the request to work with other projects. This closes three lines of
`tasks.csv`.

- **Ameliorate.** `outline.html#ameliorate` reads a topic file downloaded there, in the reader's browser, and writes it as a
  Reason Outline to word and post (`bring.js`). Every belief sent out and brought back adds nothing.
- Four readers and four refuters were set on the first version and proved about 30 faults in it, two of which filed a
  person's words on the wrong side or replaced them with another claim. A fifth reader proved eight more in the rewrite, most
  of them from judging a box by its type or by where its words stood, so each box sent out now carries a mark of its sentence.
  All are fixed, each with a test. The last 3,800 random made-up topics all filed with no line refused, no typed word missing
  and nothing on the wrong side: do that again after any change. A made-up topic opened in its playground
  and downloaded again kept every word, type and note and gave every box a new id. The menu there is More, Topic, Download.
- **Debate Map.** All 431 public maps were asked for and 429 answered. They hold 745,000 claims, of which about 23,500 look
  typed by a person; most of the rest start with a phrase in brackets that a program wrote. Two similarity models cut the
  pairs, and three readers, one of whom never saw the models' list, found the same single match
  (`earth-flat-but-spherical`), which is linked. An address there needs the claim's own part or it opens a map and no claim,
  and `elsewhere.fault` now refuses one without it. No words were copied.
- **Predictions.** The line under a prediction names the interests its importance page lists, with the side that holds each
  (`at_stake`, `stake_line`). File an interest on a prediction's importance page and the line appears. Six show one today.

## 2026-12-26: the stock-ban page read through before the owner reads it (branch `claude/upbeat-knuth-4wifzo`)

Read as a visitor would, top to bottom, the page `CLAUDE.md` puts first had five faults. All are fixed.

- "Pretextual or low validity" named every interest reading under 0.50, so "Citizens want government decisions made on the
  merits" was called pretextual at 0.49, on this page and four others. The bar is now `render_site.LOW_VALIDITY`, 0.20, the
  owner's own band ("Invalid, 0-20"). No interest on the live tables is that low, so a test builds a small site that has one.
- Two motives carried a sentence that began "Evidence:" and cited nothing. Each is now a reason on that motive's own page.
- The narrower belief that staff should face the same ban was filed on the Oppose side. It is under Support.
- The definition of use of public office for private gain said it was defined on another page. It now says what it means.
- The study of trades placed before legislative events covers senators only, by its own abstract. Filed as a sourced
  objection on that finding's page. The paper's full text would not open to a program that day, so its "about 3 to 5
  percent" stands on the November check.
- The page's Score went from +2.16 to +1.98 and no truth score moved anywhere.
- Not settled: two findings on opposite sides each say "2 independent replications, 50% consistent", and no line names the
  studies meant, while a reason under one of them says it has not been replicated.

## 2026-12-26: every list of beliefs ranks by the Score its pages lead with (branch `claude/upbeat-knuth-4wifzo`)

The owner asked for everything that would improve the site. This closes two lines of `tasks.csv`.

- The Highest scoring beliefs list and card (once "Highest belief scores"), Short and strong beliefs and every topic page
  ranked by the belief score, the net of argued weight, while a belief's own page leads with its Score. On 332 beliefs the
  two had opposite signs on 41, 117 read +0.00 on the list and something else on the page, and one at -3.61 was seventh.
  `by_score()` is now the one order, shared with the Scores list. The belief score stays under Scoring Engine and in the
  exports.
- A topic page put a position's beliefs in one cell and their Scores in another, so a claim that wrapped moved every Score
  under it beside the wrong belief, and the unlabelled row listed the two in different orders (live on Taxes). Each belief
  now has a row, with its own argument, work and Score.
- Propose a belief is on the home page (in the Search card) and the topics list, and a search that finds nothing leads to it.
  It leaves the topic to be typed.
- Seen and left alone: tipping leads every list at +31.60, of which one review of 74 studies is +27.09, because the owner
  wants evidence strength with no ceiling. Told to the owner.

## 2026-12-25: a reader's own conclusions (branch `claude/cool-ptolemy-qrcntn`)

The owner asked for a page where a person answers the arguments, ranks what they value and sees which conclusions follow and
why, with every existing score left as it is, and asked that the pull request wait for approval.

- `docs/PERSONAL_CONCLUSIONS.md` holds the audit, the plan, the data, every formula and the limits. `personal.py` writes the
  files, `personal.js` does the arithmetic and draws `mine.html`, `test_personal.py` runs that script under node.
- Four linkage pages run from the belief about the cause of warming to four conclusions, as the worked example.
- No score moved on any of the 15,389 pages `master` held when it was merged.
- Learned: a linkage page takes its key and direction from `intake.factor_page` (x the listed claim, y the page listing it);
  several sessions merge on one evening, so merge `master` in and run the whole suite again right before merging.
- On the task list: arguing more connections between beliefs, and arguing what each value means.

## 2026-12-25: three ways to work with other argument tools (branch `claude/awesome-feynman-krt9a9`)

The owner asked whether anything else could be done toward his first request here, to make the site work better with other
collaborative reasoning tools. Three lines of the task list were done; `CLAUDE.md`, "For builders of other argument tools", has
the rules.

- `argdown/<key>.argdown` (`argdown.py`, `test_argdown.py`): each belief in Argdown and nothing else. Checked with Argdown's own
  parser, versions 1.7.5 and 2.0.3: 332 files, 12,130 relations and 16,164 sentences, no error and no word changed.
- Reason Tracker's rule on `compare.html` and `method.html#reason-tracker` (`reason_tracker.py`, `test_reason_tracker.py`).
- A form for saying that a claim here is also argued on another site (`elsewhere.yml`, `intake.process_elsewhere`).

## 2026-12-25: every page is lighter (branch `claude/awesome-feynman-krt9a9`)

The owner, told the site was near the size its host allows, answered "Make pages lighter".

- The site went from 770 MB to 527 MB and a claim or belief page from 39 KB to 23 KB. A script compared all 15,303 pages
  before and after: no claim, figure, id or internal link was lost and no number moved. `CLAUDE.md`, "What every page shares
  is written once", has the rules.
- What took the room: the addresses in the Add and vote links (each held the page's key and the claim in words, several
  times over), the How column of the Scoring Engine, and the hover text repeated on every row.
- What works only with scripts on: hover text and the title of a new GitHub issue. Intake reads the fields and not the
  title.
- Counting everything written for a page (its data file and its printout too), the site now reaches the limit near 29,000
  pages, not 20,000. The next largest parts of a bare claim page are
  its structured data and What the numbers are made of.

## 2026-12-26: the bare address opens the home page (branch `claude/admiring-bardeen-o0syrg`)

- What stood at the bare address was a page written by hand, with invented scores. It is the home page now (`front.py`),
  with a page for an address that holds nothing. The workbook builder's links to the method page had left out a folder and
  opened nothing; they are right now. The check that every assertion runs prints which test failed and why.
- This branch first held a move of the site to ideastockexchange.org, with the blog going to blog.ideastockexchange.org,
  on the owner's "Use my .org address". Later the same day, in another session, the owner said "Keep both", "Use the free
  address" and "I want to work out some more kinks before I pay for an address", so the move was taken out before the merge.
  If it is ever wanted, commit 4a3b434 has it, tried on a copy: the address said once, forwarding pages for the blog's
  old addresses, and the owner's steps.
- Learned: several sessions talk to the owner at once. Before merging anything that rests on an answer of the owner's,
  read the other open pull requests for a later one.
- The owner's DNS has a catch-all record: any name under ideastockexchange.org answers as the blog until it has a record
  of its own, so a name that opens there proves nothing.

## 2026-12-25: ready for Google AdSense, with nothing turned on (branch `claude/admiring-bardeen-o0syrg`)

The owner, asked which advertising to set up first, answered "Start with AdSense".

- `ads.csv` takes a `page` line: Google's script and unit run only on a belief, claim or group page a person has read, with
  the day and the reader. Before this, filing a publisher id would have put Google's script on every page, against its
  rules on unreviewed drafted text and on the page that explains cookies. A unit and a sponsor can now both be filed.
- `privacy.html` gains what Google asks a site to disclose, only once such a page is named. `about.html` says how to reach
  the maintainer.
- The steps for the address, AdSense and undoing the move are in the first line of `tasks.csv`, in an order in which neither
  site goes dark. The first draft of that order would have taken both down for up to three days; a reviewer caught it.
- Twelve belief pages were read against Google's advertising rules. None held a sentence Google bars ads beside. All twelve
  held faults a visitor would notice, nearly all confirmed by a second reader. Four pages were fixed from the sources (Die
  Hard, working from home, video games, tipping), and four entries that misstated a living
  person were put right on the pages about LeBron James, AI novels and school phones. Five beliefs' Scores moved. The other 33 faults are in
  `factcheck/page_faults.json`, with a line on the task list.
- What this page needs right now said a reason "rests on argument alone" on 604 pages where a source was filed for it. It
  now reads every source filed for the reason and beneath it, and 279 pages carried the line that day.
- A second pair of readers went over those fixes before the merge and found faults in them, among them a restaurant owner
  listed as against ending tips who has said the opposite, and one trial counted several times over for one belief. Read
  a fix against its source the way a new entry is read.
- Waits on the owner: the address, the publisher id, and which pages have been read.

## 2026-12-24: the owner's Kialo arguments, with his replies under restatements (branch `claude/awesome-feynman-krt9a9`)

The owner asked for all his Kialo arguments ("Can you include all my Kialo arguments on our example page?") and, asked
whether his replies to other people's arguments should come in too, said "Bring replies in".

- A reply needs the claim it answers, and that claim is somebody else's sentence. It comes in as a restatement written
  here in new words (`kialo/restated.json`, 157 of them, each read by a second reader), filed as a reason for or against
  the claim it answered and linked `same` to that person's claim on Kialo. Nothing another person wrote is stored: not in
  the debate files, the tables, the records or the tests. `CLAUDE.md` has the rules.
- An independent review of the first version found the checks too weak: a copy with one word changed passed, a short
  claim could be repeated whole inside a longer sentence, only Latin letters were compared, a reply could carry the
  other person's sentence beside a long run of the owner's own, and a reader's note that quoted a claim was stored. All
  fixed, and `test_kialo.py` was rewritten around those cases. Each rule was then broken on purpose in a copy to see a
  test fail.
- The reader walks a debate twice, so a claim Kialo shows in two places is kept where every claim above it is the
  owner's. Eight claims moved from replies to the owner's own chains.
- Seven claims in the debate on bishops' interviews say a named private person was convicted of or charged with abuse.
  They are held (`kialo/held.json`) until each is checked against a source, with the two replies beneath one of them.
- A new sub-topic, How a debate site should work, holds the thirteen debates about features of a debate site.
- A page for another person's claim opens with a Score below zero, because the only things filed under it are the
  owner's replies. That is what the tables hold, not a fault.
- All 54 debates are filed. What is left is on the task list: the seven held claims, and the books, podcasts and videos
  the owner posted as bare titles, which claim nothing. The editors' batches and decisions were kept outside the
  repository; a debate that gains claims is cut again with `batches.py`, which hands out only what `judged.json` does not
  already hold.
- Twice the owner had made one point in two places and it was split two ways (A because B, then B because A), which is a
  circular argument. The filer now leaves out the second listing of a reason it split off, says so, and files the rest;
  a claim of its own that closes a circle still stops the filing.
- He had made many points in more than one debate, and near-identical sentences became separate pages. Before anything
  was published, a reader judged all 630 look-alike pairs and a second reader tried to break each match; 59 pairs are now
  one page listed in both places. The near-duplicate list was two pairs over the length its test allows, and that is why.
- One reader each then read every one of the 4,403 new sentences as it will stand alone on a page, for a private person
  accused, a crime stated as fact, contact details, a slur or threat, or words that say nothing, and a second reader
  tried to break each flag. Four garbled sentences were repaired. One joke that read as a call to attack people is held
  with the reply beneath it, a sentence about one person's family and mission years and one that named nothing were
  taken out (each a half split from a reason that stays), and the claim that Trump used campaign money to silence Stormy
  Daniels stands with the prosecutor's account of who was repaid from what, filed as a finding against it.
- Five debates open with a sentence he had also posted as a reason in another debate, and it had stayed a reason. Those
  five pages are beliefs now, under their own debate's topic, still listed where they were.
- His debates hold thousands of short claims with nothing cited beneath them, and the home page's Short and strong reasons
  would have led with "We need liberals." A card that says strong now takes a truth score above 0.50, which no claim
  reaches on uncited reasons.
- What the import made slow or long, fixed for every page of that kind: a contributor's page is cut into lists like any
  other list (the owner's had reached 1,108 lines), and the test that compares every pair of claims works from what two
  claims share instead of asking about each pair by turns (100 seconds instead of 17 minutes, held to the plain loop on a
  small set and to the measure itself on a sample).
- The checks of the site's own wording (no engine words, no retired rule) pass over a contributor's sentence where it is
  shown, whole or cut short, and nothing around it: the owner's own claims say "semantic" and "number of reasons".
- Merging `master` when its last rows were edited and ours only added: take its tables whole and append our rows.
  `sync_content.py --to-workbook` run on tables that still hold conflict markers writes a wrong workbook without a word,
  so join the tables first.
- A usage limit stopped the editors three times in one day; each time the second readers in flight were lost and the
  first editors' work was kept by the run's journal, so the run was resumed and only the second readers ran again.
- A second reader made a scratch folder with the same name as the session's own and deleted it when it finished. The
  scripts now tell each reader to keep its files in a folder named for its batch and to delete nothing else, and the
  session keeps a second copy of the decisions.
- The scan for other people's wording compares a page only with claims of the debate it came from: across 54 debates
  six common words in a row ("the same amount of money whether") meet by chance.
- Learned: a helper that puts a flag before the positional arguments made one test unable to fail (the debate number
  was read as a folder); a check of two run lengths against each other let a lifted sentence through whenever the
  owner's own words ran longer; an agent's test runs share the machine, so a long harness and a review at once take
  several times as long.


## 2026-12-25: six similar projects, their words, and a file Ameliorate opens (branch `claude/cool-curie-ia75ub`)

The owner sent six addresses to list, then Visionary Vocabularies and two introductions (Alex Weissenfels, Bjorn Moren), and
asked: "search these projects for ways we could integrate our efforts, merge, share resources, share code, get our APIs to do
stuff together" and "Track what words I should be using instead".

- `similar.csv` lists them all, with a part for people. `builders.html` gains Other tools' words and this site's
  (`builders.WORDS`) and Working together (`builders.PROJECTS`).
- `ameliorate/<key>.json` (`ameliorate.py`, `test_ameliorate.py`): each belief as a topic file. Made-up files of 10 and 94
  boxes were opened in Ameliorate's playground on 2026-12-24 and 2026-12-25.
- `elsewhere.SITES` takes LokiTalk addresses.
- What was read of each: Reason Tracker's repository and pages (no license stated; first commit April 2026, front page
  says Coming Soon), Debate Map's source and its public data address (maps readable with no account, loading a file is for
  its administrators), the Canonical Debate paper, Ameliorate's source and docs, Visionary Vocabularies and its author's
  older articles, LokiTalk's help page and app code, and Stephen Llano's university page and newsletter. Not read:
  his academia.edu page (it turns programs away) and anything behind a login or in a chat channel.
- Not done, and on the task list: bringing an Ameliorate topic in, comparing Debate Map's claims with those here, what each
  side stands to lose if a prediction is wrong (from Weissenfels), Reason Tracker's rule on the comparison page. Two lines
  wait on the owner: whether Linkage becomes Relevance, and writing to the makers about copying claims.
- Two checks in `test_similar.py` and `test_builders.py` that never ran now run; they had failed the assertions workflow.
- A limit stopped the full test run once. A scheduled check-in was set so the session restarts by itself.

## 2026-12-23: a page for builders of other argument tools, and two files they can read (branch `claude/awesome-feynman-krt9a9`)

The owner forwarded a note from Joel Keyser of the Collaborative Reasoning Tech community and asked for the site to explain
the overlap to people like him and for the weak parts to be strengthened so the site works with that community's tools.

- `builders.html` (`builders.py`, `test_builders.py`): that community's questions answered in its own table's order, its
  terms beside this site's names, and every file a program can read. Facts and links only; "better than Kialo" is left to
  the foundations beliefs.
- `p/<key>.json` now has `entries` and `listed_on`, by page key, with the figures on each line.
- `aif/<key>.json` (`aif.py`, `test_aif.py`): each belief's tree as an AIF map. A file of this shape was opened in OVA.
- Corrected: four sentences about wording and a reason's weight now say which number they mean; the guide no longer
  describes a box under a belief's heading; the README describes the Score and the play-money market.
- Two questions added to `about.html` (what happens to a post; where a builder starts).
- Not done, and on the task list: the Kialo import (tooling in `kialo/`, nothing filed: the editing run was cut off by a
  usage limit), a form for linking the same claim on another site, the overlap argued as foundations
  beliefs, an Argdown file per belief, and the project's line in the community's table (the owner's to add).
- Research that fed this is not in the repository: the community's table and terms, the AIF and Argdown formats (read from
  AIFdb's and OVA's source), and a newcomer's read of the site. What it found that is still open: lists and topic pages
  rank by the older belief score while a page leads with its Score (already a task), and the front page at the top of
  the repository still shows mock-up scores (already a task).
- Two of the three Kialo debates the README links (65470 and 65463) now ask for a Kialo login.
- Added on 2026-12-24: a page can name the same claim on another argument site (`elsewhere.py`, `test_elsewhere.py`;
  Brought in from, Also argued on). The table is absent until the Kialo import writes its first row, so no page shows
  it yet. A form for a reader to add such a link is a task line.
- Added on 2026-12-24, after the owner sent that community's interests sheet ("Should we have a tool like this for
  organizing interests for those who contribute to our page? Should we organize our efforts along these lines?") and three
  introductions from its channel: the builders page ends with that community's list of interests, each with whether it is
  built here; LogicLens is on `similar.html`; Clarify's address returned an error (502) three times and is a task line; a
  task line says what a contributor-interests tool here would be. Answer given to the owner: use the list as a map and not
  as the plan, and argue the choices that community is split on as foundations beliefs. How its members marked the
  sheet was told to the owner in the conversation and is kept out of the repository, as is a draft introduction for
  him to post in that channel.

## 2026-12-23: similar efforts and inspirations (branch `claude/awesome-feynman-krt9a9`)

**What the owner asked for (his words).** "Can you create a public page of all the similar efforts and inspirations
including the book David's Sling", an explanation of redundancy (a TruthMapping.com video), three of his own videos, his
playlist and a LinkedIn event from 2022: "These are all sort of cringe but need to be listed... Can you make sure you link
to all of those?"

**What was built.** `similar.html`, from `tools/static-site/similar.csv` (`read_similar`, `render_similar`,
`test_similar.py`): Inspirations, Earlier attempts at the Idea Stock Exchange, Talks and interviews, Similar efforts,
Communities. A Spotify episode and one more video the owner sent while the page was being built are on it too. Linked from
the home page, the site map and the README. See CLAUDE.md, "Similar efforts and inspirations".

**What is not known.** The exact dates of the owner's videos (YouTube refused the reads; the years are from his "N years
ago"), the LinkedIn event's title (sign-in wall), and whether YouTube's playlist title, which it gives as "Reason Ranks:
The Idea Stock Exchange Podcas", is cut off there or typed that way; the page says Podcast.

**Still in progress in the same session, not in this change.** The owner also asked, earlier the same day, for the site to
explain its overlap with the Collaborative Reasoning Tech community (Joel Keyser's email) and for all his Kialo arguments
to be brought onto the site. His 54 public Kialo debates are fetched and a two-reader editing run is written; a usage
limit stopped the trial run before its second readers finished. That work follows in its own change.

## 2026-12-23: the front page, advertising, and the site's own case (branch `claude/admiring-bardeen-o0syrg`)

**What the owner asked for (his words).** Of `p/forced-divestiture-imposes-real.html`, first on the home page under
"Short reasons that carry weight": "We can't have stupid arguments on the front of the page", "The wording makes it sound
like it is a strong belief". "Please word on having add sense or other advertising on the side of the page." "Please
develop the meta page for the strength of arguments related to this forum and how it could and should be used." And the
aim behind all three: "I want hundreds or thousands of contributors. I want to start a new political party that promises
to tie the strength of conclusions to the strength of the evidence with this approach. I want to make money with adds on
the side of the page."

**The front page.** The card ranked reasons by how many pages lean on them and left truth out of its bar on purpose. Seven
reasons cleared the engagement bar, the first two with a Score below zero; the one he named had one reason for it and two
sourced reasons against it (Score -0.25, truth 0.50). Now no home page card lists a claim whose Score is below zero, the
card is Short and strong reasons, and both short cards require a Score above zero and a truth score of 0.50 or more and
show the Score. Of 2,167 reasons beneath a belief, 661 are ahead, 87 behind and 1,417 at zero; the card takes the top
quarter of the 661 by Score, with every reason whose page shows the same Score as the last one in (eight tied at the cut
and the alphabet had picked three). Both bars are held at the two decimals a page shows: one belief with a Score of +2.25
had been left off because its truth score was 0.497 behind the 0.50 its page showed. Nothing was deleted and the claim's page is unchanged. One of the three reasons now shown
("The best-identified studies of actual returns find congressional portfolios underperform the market") also cuts against
the stock ban; it is there because it is ahead on its own page. The rule follows Scores and nobody's taste, and CLAUDE.md
says so.

Seen and not changed: the home cards Highest belief scores and Best beliefs still show the older "belief score" and not
the Score a page leads with (the stock ban reads +0.79 on the card and +2.16 on its page). That is the task line "Show
and rank by Score". Until then the Highest belief scores card lists no belief whose own page leads with a Score below
zero (`behind()`): twelve beliefs in the top quarter of that list had one, none of them among the three the card showed.

**Advertising.** Built and off. `ads.py` adds one labelled advertisement to each finished page, in the right margin on a
screen 1400 pixels or wider and at the foot below that, from `ads.csv`, which ships empty. `privacy.html` is new and says
what the site records. The label over a unit of Google's reads Advertisements and holds no link, because Google's ad
placement policy allows that word or Sponsored Links and nothing else over its ads
(support.google.com/adsense/answer/1346295, read 2026-12-23); the way to the privacy page is a line at the foot of every
page once anything runs. The label waits until Google marks the unit filled and a unit Google found no ad for is taken
off the page, so a reader whose browser blocks the script sees no label over nothing; the unit itself is never hidden
while it waits, because Google makes no ad request for a unit set to `display:none`
(support.google.com/adsense/answer/9183363). `ads.csv` is read as a spreadsheet saves it. The layout was measured in a
browser at six widths from 390 to 1920 pixels with a sponsor line of one 60-letter word and with a blocked Google unit:
no sideways scroll, the page no narrower, no overlap. What was found and has not been settled, because
only the owner can:

- An ad network reads `ads.txt` at the top of a web address. This site is a folder of `myklob.github.io`, whose top
  belongs to another repository, so the site needs an address of its own before AdSense can verify it. Reports from site
  owners (not a Google statement) say applications from `github.io` addresses without a custom domain do not reach review.
- GitHub's terms do not ban advertising on Pages but say Pages is not meant as free hosting for a business; display
  advertising is not addressed either way.
- Visitors in the EEA and the UK must be asked for consent before a personalised ad loads; AdSense's own consent message
  (Privacy and messaging) does that and has to be turned on in the AdSense account.
- A sponsor's line needs none of the above and can run today.
- His earlier writing argues against ranking for revenue: "Can't buy rankings (no ad revenue motive)" and "Google ranks
  for profit" are both on his PBworks page transcribed at
  `docs/audit-2026-11/pbworks/export/b7-media-books-laws/15-the-best-webpages-that-agree-and-disagree-with-each-belief-listed-by-q.txt`
  (an earlier note here named two other files, which do not hold them). `docs/COMPETITIVE_STRATEGY.md`
  says "Never: ads, sponsored content, or manipulated scores" and `docs/MONETIZATION.md` plans an ad-supported free tier;
  who wrote those two is not confirmed. No statement by him in favour of advertising was found before this request. His
  words against are filed as reasons to disagree on the advertising belief's page, and no scorer can read the
  advertising (`test_ads.py`).

**The site's own case.** Idea Stock Exchange foundations has two new sub-topics and six new beliefs, each with reasons
both ways, measures, and (all but one) predictions, a cost, a benefit, two interests and sourced findings:

- One scored page per belief: a contested question is argued better on one scored page than in threads; the strength of
  a conclusion should be scored in proportion to the strength of the evidence; a forum that scores arguments should list
  on its front page only arguments with more filed for them than against them (a draft, no finding).
- Uses of the Idea Stock Exchange: a political party should tie each platform position to the strength of the evidence;
  a new party that promises to can win seats in United States elections; the site should be paid for by advertising.

The Belief and Claim labels over a title now open the first sub-topic, and the home page links the foundations topic.
Scores when filed: one scored page +1.08; strength in proportion to evidence -0.38; the front page rule -0.25; a party
should tie positions to evidence -0.85; a new party can win seats -0.75; paid for by advertising -1.15. Five are below
zero. Nearly every reason on them is unargued, so each counts a quarter of a point and the side with more reasons leads
by count; the new-party belief has five sourced findings for it and four against, which weigh 3.61 each, and it trails
because eight reasons are listed against it and five for it. These are the numbers on the day of filing; the second
review below moved all six.

Nine of the entries first filed restated a claim the site already had a page for (six reasons from "Public policy should
be driven by data", two Gallup findings and the 2024 presidential vote share), because the outlines were filed directly
and never met the duplicate check a contributor's form meets. Each now uses the page that was there and the nine new
pages are gone; nothing argued was on them. That moved two Scores: the party belief from -0.63 to -0.85, because the
existing reasons against it have findings argued under them, and the new-party belief, because the existing Gallup pages
are filed as statistics where this session had filed them as surveys. Counted at that strength with nothing said about
what they show, the two polls took that belief to +0.15, so the numbers the same two Gallup articles give against the
inference are filed on each finding's linkage page (35 of the 45 percent who call themselves independents lean toward a
major party; 15 percent say they are very likely to vote for a third-party candidate), which is where the belief's -0.75
comes from. Before filing an outline, run its lines past `similarity` against the pages already there.

**His sources for the reasons** (quoted or adapted; the second-reader task in `tasks.csv` points here):
`docs/wiki/Pros-and-Cons-on-the-Same-Page.md`, `One-Page-per-Debate-Topic.md`, `The-Redundancy-Problem.md`,
`Electronic-Democracy.md` (the five aims of a party), `Automated-Conflict-Resolution-Platform.md`, `Taking-Part.md` and
`Home.md`; `src/app/faq/page.tsx` (his answers on gaming, false precision, who decides, values); his older page
`_archive/legacy-root/index.html` ("How the Idea Stock Exchange Works"); and the auditor's transcriptions of his PBworks
pages under `docs/audit-2026-11/pbworks/export/b8-vision-essays/`: `03-we-finish-the-work-of-enlightenment-...` (his own
belief page with reasons both ways, which also asks for "Meta-Scoring the System Itself") and
`01-use-data-to-drive-collaborative-and-effective-solutions.txt`. Nothing in his words was found on journalists or
schools using the site, on the maintainer's own bias, or on how a party would work beyond those five aims, so no reason
was written for him on those.

**How the findings were checked.** One reader with web access confirmed each of the 16 sentences against its source (9
as written, 5 reworded to what the source says: Gallup's 2025 figures, the November 2024 House elections, the Wikimedia
figures, the Nature comparison, and "won re-election" for the two independent senators; the two state-legislature counts
were read off the NCSL table by the reader and again by this session). That is one pass, not the three-stage run in
`factcheck/`, so none of them is in `factcheck/judged.json`. The rows carry their source's address and no `checked` date,
because `factcheck/batches.py` skips a row that has one: the next fact-check wave hands them out like any row nobody has
judged. The three findings that reuse a page already fact-checked carry that page's date. Nearly all the reasons are
still unargued: that is the last line of `tasks.csv`.

**The review that did not report.** After the pull request opened, ten reviewers were started (four on the code and the
written record, six second readers on the new pages, each followed by a checker told to refute it). All ten were stopped
by the plan's usage limit before writing a word of findings. What they had run was still on disk, and this session read
it: a harness that broke `ads.py` 26 ways and found 16 that no test caught; `ads.csv` cases that crashed or drew an empty
box (a space after `adsense`, a file saved by a spreadsheet, a short line); a sponsor's long word pushing the rail off a
1400-pixel screen; Google's label rule; the ties at the cut, the 0.497, and a home page that was identical with its new
filter taken out; the nine restated entries; and the two wrong file names above. All of that is fixed, each with a test
that fails when the fix is undone (40 of 40 deliberate breakages of `ads.py` are now caught). What the six second readers
concluded about the pages was lost, and the review was run again.

**The second review, and what it changed (2026-12-24, a pull request of its own).** Ten readers, all finished: 60 faults
confirmed, 17 in the code and 43 in the six beliefs. The first pull request had been merged and published by then, so
entries that were live for a day were reworded, merged or taken off the list they stood on. They were this session's own
drafts, nothing anybody else argued was removed, and every row older than the first pull request is unchanged but two
compound reasons split by `atomic/apply.py` (each keeps its page and key). Every finding taken off one of the six is
listed on the page it bears on. Four pages are gone, each a draft with nothing argued on it whose point another page
already made. What moved:

| Belief | Filed | Now | Why |
|---|---|---|---|
| A contested question is argued better on one scored page | +1.08 | +0.51 | his concession that earlier pro and con sites did not last was missing and is now a reason to disagree (-0.46); the Nature count of errors in Wikipedia moved to the page of the objection it answers (-0.42) |
| The strength of a conclusion follows the strength of the evidence | -0.38 | +1.04 | the replication study was filed on the wrong side (his page on data-driven policy lists it under supporting evidence, and also under opposing resources, which is the objection kept on its linkage page), which alone is 0.77; two reasons to agree and one reason to disagree were added; one reason to disagree that repeated another was merged into it, which raises this belief, one of the site's own, by 0.25; his answer to the objection that bad actors can flood the system (Wikipedia succeeds despite the same risk) moved from a linkage page to the objection it answers and gained the reason he gave for it, which raises it by another 0.16 |
| The front page lists only arguments that are ahead | -0.25 | -0.75 | one reason to agree only answered an objection, so it moved under that objection, and a reason to disagree was added: the rule leaves every new argument off the front page until somebody files a reason for it |
| A party ties each position to the evidence | -0.85 | -0.06 | the replication study again (0.77), and three of his five reasons to agree that had been left out; one reason to disagree, that the Idea Stock Exchange has an interest of its own, was merged into the interest he files it as and is now listed under supporters' interests and as an obstacle, which raises this belief, one of the site's own, by 0.25; his objection that bad actors can flood the system was added, and with the Nature count and his Wikipedia answer filed under it, it now weighs 0.05 for the belief and not against it; against it, his finding that measuring a failed policy does not get it corrected (-0.90) |
| A new party that promises to can win seats | -0.75 | -1.48 | the Forward Party's results are now on both sides, the Utah seat it lost in November 2026 among them (-0.96), and findings about presidents and about incumbents say on their linkage pages that they are about something else |
| The site is paid for by advertising | -1.15 | -1.28 | two reasons moved under the reasons they support, and one was added on each side |

In the code: the build that publishes is the only one that carries advertising, so a sponsor's words cannot fail the
site's own wording tests; `ads.txt` and Google's tags go to the top of the published folder; the privacy page promises
only what the build can hold once Google's script runs; a file saved by Excel in its other formats is read. On the home
page: the line at the foot says which rule covers claims and which covers beliefs, and Best books, studies and reports
no longer ranks by the side of a belief a work is filed on (it listed a sound study at -0.35). Its next yardstick
numbered three works 1, 1, 1, so the card now numbers works only when something separates the ones it lists and lists them
by title until then. It leaves out a work its own page argues below 0.50 whatever it ranks by.

**Three more readers then checked that work** (the code, the two party beliefs, the four about the site) and confirmed 17
faults, all fixed in the same pull request. The one that mattered most: the Forward Party's Utah Senate seat stood as
evidence that a new party can win seats, and the party had lost that seat in November 2026. The loss is now a finding
against the belief, with two sources the session read (Deseret News, November 24, 2026, and the vote count on Wikipedia). The others: a 43-point loss
in Colorado filed as support now says on its linkage page that it was a loss; a finding about failed programs named one
source for three programs; the two predictions about the site's own truth scores read the score after the outcomes had
already moved it, and now read it on January 1, 2027; a reworded reason kept the date its old words were checked. Two
last readers went over those fixes and found one more false sentence, taken from a reader's own suggestion: the party
had gained the seat when a sitting Republican senator joined it, not by appointment. **A reader's suggested wording is
checked against its source like any other sentence.** The
prediction that fewer than 100 accounts will have posted here stands on the reason that few people have time, with a
reason filed against that link, because no belief about the site gaining contributors exists yet.

Two fixers were each cut off twice by a usage limit after most of their edits, so the end of that work was finished and
read through by hand.

**Learned.** `run_tests.py` ends with one line that says passed or names what failed, and that line is the result: run
behind a pipe or a redirect with another command after it, the shell reports the other command's 0, and a session told
the owner a run had passed that had failed one test. The outline filer makes a key from a line's words and ignores a `[name]` typed for a new page, so look the
keys up after filing. It stamps `added_by: anonymous`; a session's own rows carry no author, so strip the stamp.
`Evidence type:` in an outline is a request to the maintainer and sets nothing; set `etype` in `pages.csv` afterwards.
`tasks.csv` has Windows line endings; write it back with them or every line shows as changed.

## Finished at the owner's request (2026-12-22): a page for each group with a stake (branch `claude/wonderful-turing-vtdyto`)

**Where it stands.** All 32 group pages are published, and every one has had the same checks: sourced research, a
second reader on every source, three readers on every tie, and two rounds of page review and edits. On 2026-12-21 the
owner asked for the group pages and the conflicts list to be reachable from the home page and for anything left to be
finished. Both are done, and no agent run is in flight:

- The home page has a Groups card and a Conflicts card in its second row.
- The faults the editors could not fix by rewording are settled where a fix exists. 22 entries on five of the seven
  early groups that sit under a heading they do not belong under are marked and listed last with the reason
  (`groups/misfit.json`). The line under eight groups' titles, one name under Also called, fifteen tie readers'
  reasons and five wrong links from a record entry to a need were changed by hand, and the group pages' British
  spellings were made American.
- What is left in the `unfixed` lists has no fix without new research: a figure the sources do not give (the opposed
  share on an LGBTQ adults row, a Democratic citizens' share on three technology founders rows, a suburban figure on a
  rural residents row), an entry that could only be added as a new one, and figures two entries share.

What could come next, none of it started:

- Every need's Validity reads 0.50 because nobody has argued any need's own page, so sorting by Validity does nothing
  yet and Interest score is Drives halved.
- More groups: `research.js` takes any list (see the steps below).

The notes from the session before it follow below, unchanged.

### What the owner asked for (his words)

"I need a better page for interest groups, with an analysis of their current and likely interests across different
scenarios and conflicts." For each group ("billionaires, tech-bros, Mormons, reform jews, Catholics, Muslim Americans,
pro-abortion rights activists, MAGA, Denver residents without cars, young people, childless women, and every other
group we can") the page lists "the interests and motivations that are more confidently associated with distinctly
being something motivating that group with regard to the important conflicts". "What are the interests of the Forward
Party members? What are things that would cause them to be different than other groups? ... the things that motivate
them, the stories they would accept, the arguments they would accept, and the conclusions other groups don't accept?"
"You can sort by the confidence that the interest is particularly associated with that group, and by how important or
valid that interest is."

He also said, later the same night: "When you run out of tokens, restart when the tokens reset. When you run out of
weekly fable tokens, switch to Opus 5.5 and keep going until all this week's tokens are gone." The weekly allowance
resets 2026-12-20 08:00 UTC (1:00 AM Mountain).

### What his own writing says (read from his Drive copies of the wiki; the wiki host turned a direct read away)

An interest is "the underlying need, desire, fear, or concern that drives someone to hold a position", scored as a
claim about motivation, "not mind-reading". Two scores: Linkage Accuracy ("Are we right about which interests motivate
which groups?", moved by surveys, public statements, and revealed preferences such as votes, donations and spending)
and Interest Validity (how legitimate the need is; his Maslow ranges are the opening guess). "Invalid interests get low
scores, not ignored." "Each stakeholder has a dedicated profile tracking their behavior across multiple conflicts."
`templates/stakeholder-profile.html` (2026-10-04) is the repository's form of that page and nothing renders it yet.

### What was decided, and why

- **The pages go on the static site** (`tools/static-site/`), the one live site.
- **A group is not a page in `pages`.** It is a row of a fourth table, `content/groups.csv`, and its cells are rows of
  `edges.csv` whose `page` is the group's key and whose section is in `ise_tables.GROUP_SECTIONS`. That is how topics
  work (`TOPIC_SECTIONS`), so a group gets no truth score, no place on the Scores list, and no scorer reads its rows.
  Do not add group sections to `TOPIC_SECTIONS` (the outline and intake modules derive from it and their tests pin
  it), and keep `Corpus.rows` a 3-tuple (it is unpacked in two places).
- **No number is typed or asserted by a model.** A need is an interest page ("Latter-day Saints need ..."); its
  Validity is that page's own number, as on every belief page. The tie is an ordinary claim page ("A larger share of
  Latter-day Saints than of U.S. adults say ..."), named in the group row's `drives` column; each finding a second
  reader confirmed is filed under it as evidence, on a page that says what kind of source it rests on (`etype`), and
  the second reader's objection is filed as a reason to disagree. The page's truth score is the confidence, shown as
  **Drives**, the name belief pages already use for "does this need really move these people". **Interest score** =
  Validity x Drives, as on a belief page. The Maslow rung is a typed label that breaks ties and is never a number; a
  share of the group ("62%") is a typed reading with its source.
- **Sorting:** needs rank by Interest score; the reader can re-sort by Drives or by Validity.
- **Neutral names**, the owner's own words kept as other names: "Technology founders, executives and venture
  investors" (tech-bros), "Latter-day Saints" (Mormons), "Abortion-rights activists", "MAGA Republicans", "Adults under
  30" (young people), "Women without children" (childless women). Every side gets the same test, so the second wave
  researches the counterparts (anti-abortion activists, white evangelical Protestants, the religiously unaffiliated,
  progressive activists, adults 65 and older, parents, independents, rural residents, Democrats, Republicans).
- **Nothing a researcher wrote is filed until a second reader opened its source.** A finding corrected by the second
  reader is filed as corrected; one it could not support or reach is left out and listed under what was not found.

### The plan, step by step (tick these off here as they land)

1. [x] Research tool in `tools/static-site/groups/`: `research.js` (the Workflow script: one researcher per group,
   then a second reader on every source), `wave_a.json` and `wave_b.json` (its args), `collect.py` (rebuilds
   `found/<key>.json` from run journals; prints which groups are still owed a researcher or a second reader).
2. [x] Research: wave A (12 groups) is running in two Workflow runs whose journals are under
   `~/.claude/projects/-home-user-ideastockexchange/424c30b3-681a-5aa5-afb5-9df4d396a1ab/subagents/workflows/`
   (`wf_bf6fd00b-a29`: Forward Party, MAGA, Latter-day Saints, Catholics, abortion-rights activists, adults under 30;
   `wf_f5a915a2-acd`: billionaires, tech founders, Reform Jews, Muslim Americans, Denver residents without cars, women
   without children). Both runs were cut off by the 5-hour usage limit at about 07:00 UTC: billionaires and tech
   founders finished research (now in `found/`), the other ten did not. The second reading is now cut in three parts
   (a, b, c; see `collect.py`), and `python3 groups/collect.py --checks key,key` writes each part a group is owed to
   `checks/` and prints the groups to pass to `research.js` with `"dir"` set to the absolute path of `groups/`, so the
   run's arguments stay small. Run `wf_7344fb1e-d9a` (10:45 UTC) is the Forward Party's research plus the second
   reading of billionaires and tech founders. Those journals live only in the first session's container; run `python3 groups/collect.py <journal dir>`
   and commit `found/` whenever a group finishes. A group with `"verdicts": null` is owed a second reader: pass it
   to `research.js` with its `research` object in the args and the script skips straight to the second reader.
   Then wave B. Agents use `agentType: 'fact-checker'`; WebSearch is capped at about 200 calls a turn across all
   agents, so run one wave per turn.
   Filed (2026-12-19, `groups/apply.py`): billionaires, technology founders and investors, Forward Party members
   (merged in the first pull request), then MAGA Republicans, Latter-day Saints, Catholics and abortion-rights
   activists. Run `wf_1d3da436-f5a` (12:18 UTC) researched Reform Jews, Muslim Americans, Denver residents without
   cars, adults under 30 and women without children (all five in `found/`, second reader done); run `wf_a9318639-4e4`
   (13:35 UTC) is their tie audit. Run `wf_f72a60b4-7f4` (13:36 UTC, resumed 15:43 after a usage limit) is researching
   the first half of wave B (anti-abortion activists, white evangelical Protestants, religiously unaffiliated adults,
   progressive activists, adults 65 and older); run `wf_592ae61e-637` (15:50 UTC, with `"style": 2`, the researcher
   rules readers asked for) the second half (parents, independents, rural residents, Democrats, Republicans). The first
   half finished at 16:20 UTC (its five `found/` files are committed) and run `wf_ec80974d-1f6` is its tie audit (7 of 64
   ties unfit, in `audit.json`). The second half finished at 19:30 UTC (committed) and run `wf_27a761c3-135` is its tie
   audit (cut off by a usage limit at 19:31, resumed 20:41). Filed after three rounds of page review and edits:
   Reform Jews, Muslim Americans, Denver residents without cars, adults under 30 and women without children; then,
   after two rounds each, all ten groups of wave B (runs `wf_a92b2355-df1` and `wf_48da5ef0-a54` reviewed the edited
   pages, `wf_f90c172e-511` and `wf_05c41daf-b93` wrote the second round of edits, and `wf_45a6b5ad-599` judged three
   anti-abortion ties again with the new `circular` fault). Twenty-two groups are filed. Wave C (`wave_c.json`: gun
   owners, union members, Black, Hispanic and Asian Americans, small business owners, veterans, LGBTQ adults,
   immigrants, renters) started at 22:35 UTC: run `wf_5beba825-5aa` researches the first five (cut off by a usage
   limit at 23:15 with four researchers done, resumed 01:43 UTC on 2026-12-20 with the same arguments), and run
   `wf_cafddc4e-33b` (01:45 UTC, arguments: `wave_c.json` groups 6 to 10 with `"today": "2026-12-20"`) the other
   five. The first five finished at 02:25 UTC (their `found/` files are committed); run `wf_26f715bd-b30` is their tie
   audit (11 of 61 unfit); run `wf_4e9fda4b-f16` reviewed their trial pages (91 wording faults kept, 8 layout faults fixed in
   `render_site.py` and `apply.read_as` for every group, with the readings of the 20 filed groups that had the old form
   restated); run `wf_512608e6-9be` wrote their first round of edits (151 kept, in `groups/edits/`), run
   `wf_bcb3c990-cd6` reviewed their pages as edited (57 wording faults kept; 9 layout faults fixed in `render_site.py` and
   `apply.read_as`) and run `wf_44dfd57d-c12` wrote the second round, from the research with the first applied. The other
   five finished at 02:45 UTC (`found/` committed); their tie audit, run `wf_b2093ffa-c09`, was cut off by the weekly limit
   at 02:50 and resumed at 08:16 (8 of 58 unfit), run `wf_eeaacef2-9ef` reviewed their trial pages (98 wording faults kept,
   4 layout faults fixed in `render_site.py`), run `wf_2653dcb9-e12` wrote their first round of edits (190 kept, 1 turned
   down), run `wf_f94d5f31-f52` reviewed their pages as edited (55 wording faults kept; 9 layout and title-line faults
   fixed) and run `wf_2f04515d-b46` wrote the second round. Run `wf_3a54d880-b58` judged three ties again, each reader
   shown the page reviewer's objection beside the first readers' reasons: the LGBTQ Pride tie (now unfit, elsewhere,
   2 to 1) and the small business pass-through tie (unfit, circular, 3 to 0); the Asian American H-1B tie stands, 2 to 1.
   All ten were filed on 2026-12-20: 32 groups, 10681 pages, 17246 rows (merged in PR 378, live the same day). A group
   already in `groups.csv` is skipped
   by `apply.py` (only its tie marks, below, are added), so refiling everything is safe.
   The first seven groups filed (billionaires, technology founders, Forward Party, MAGA Republicans, Latter-day Saints,
   Catholics, abortion-rights activists) were filed before page review existed, so their pages were never read and
   edited. `apply.restate_edits` now puts edits written after filing into the published sentences where they stand
   (each edits file carries `"filed_after_round": 0`), and `edit.js` takes `"filed": [keys]` so their editors are told
   no drop applies. Run `wf_14f96b22-a00` reviews the seven published pages (texts in the scratchpad's `page_a7`,
   rebuilt with `collect.page_text` from any full build); it was cut off by a usage limit at 11:00 UTC with five second
   readers owed and resumed at 13:02. Its 131 kept faults: the ten about layout were fixed in `render_site.py` for every
   group (one need a line in the conflicts table, a comparison named before its note, no "(typed)" on reasons, a short
   Measured line), and edit run `wf_ca0742d7-837` rewrote the rest (round 1, 300 edits kept, no drops; the trial
   filing restates 287 published sentences and figures, adds and moves nothing). Second review: run `wf_8bb4a36b-895`
   on the page texts in the scratchpad's `a7r1/pages`, 105 faults kept; its six layout faults were fixed in
   `render_site.py` (the source under what shows it, a plain Measured line, no measure the figure already says, American
   spelling) and the rest went to edit run `wf_cb8f5e53-3cb` (round 2, on the research with round 1 applied, in the
   scratchpad's `found_a7e1`). Both rounds were filed on 2026-12-20: 470 rewrites a third reader let stand restate
   387 published sentences and figures in place, with no page or row added, moved or taken down.
2b. [x] Tie audit. Three readers judge whether each need's tie shows the need moves this group more than its
   comparison group (`groups/audit.js`, run with the arguments `python3 groups/collect.py --audit-inputs key,key` prints
   after writing its inputs to `checks/audit-<key>.json`). `python3 groups/collect.py --audit <run dir>` writes
   `groups/audit.json`; a tie two of three readers find unfit (it runs backwards, says the reverse, is about another
   group, compares the group with itself, names no comparison, is about an institution and not its members, or is
   true by the way its people were picked) is
   filed with `unfit` and `unfit_why` on its row, and the page shows its Drives and Interest score as "not shown" and
   lists it last with the reason. Nothing is deleted. Run `wf_db05ee61-2fc` judged the seven filed groups: 15 of 86 ties
   unfit, 5 of them on the three groups already published. Each new group gets the same audit before it is filed.
2c. [x] Page review and wording edits, before a group is filed. File it into a scratch copy of the content, build
   that, and `python3 groups/collect.py --page-text <site> key,key` writes each page's text to `checks/page/` and prints
   the arguments for `groups/review.js` (a reader lists faults on each page; a second reader keeps the real ones).
   `collect.py --review <run dir>` writes `checks/faults/<key>.json` and prints the arguments for `groups/edit.js` (an
   editor rewrites the research's words for each fault; a third reader tries to break each rewrite). `collect.py
   --edits <run dir>` writes `groups/edits/<key>.json`, which `apply.py` applies to a copy of the research when it
   files the group (an edit whose words are no longer there is refused; a drop marks and never removes; a whole need is
   never dropped). Faults in the layout are fixed in `render_site.py` instead. Run `wf_75d2dd27-cf8` reviewed the five
   groups researched in `wf_1d3da436-f5a` (95 real faults: 87 wording, 8 layout, all 8 layout faults fixed); run
   `wf_0b15b339-7f5` wrote their edits (161 of 162 kept, in `groups/edits/`), and run `wf_eebe4b76-763` reviewed the
   pages as filed with them (76 real faults: 69 wording, 7 layout; the layout ones that were layout are fixed). Run
   `wf_1e4507e8-085` is the second round of edits, written against the research with the first round applied
   (`apply.apply_edits` into a scratch folder, passed to `edit.js` as `found`); collect it with `collect.py --edits
   --round 2 <run dir>`, which keeps it after the first round in the same file. The first half of wave B was reviewed in
   run `wf_7acb2da6-a43` (95 real faults: 89 wording, 6 layout) and run `wf_3ce13ada-458` wrote its edits (213 kept,
   1 turned down); run `wf_a92b2355-df1` reviews those pages as edited (the second round). The second half of wave B was
   reviewed in run `wf_f9afd65d-762` (114 real faults) and run `wf_6cbdda5b-687` writes its edits. A third round goes
   to the sentences a filing held back: `collect.py --held <apply report> <faults dir>` adds each as a fault. Revert the
   scratch filing before the real one. A group already filed takes no edits to its rows, but `apply.py` reads its
   research as edited, so a question an editor dropped is never put back on it, and it restates a filed group's record
   note only where the note is word for word what the old filing wrote.
3. [x] Tables: `GROUP_SECTIONS`, `GROUP_COLS`, `group_rows()`, `read_groups()`, the skip in `tables_to_specs`, the
   workbook sheet (`write_entry`, including `wb._sheets`), `write_csv`, `sync_content.py` in all three modes,
   `intake.Tables.keys`, `publish.py` (needed nothing: the gated build stages no `groups.csv`, so its site has no
   group pages), `export_db.py` (`stake_group` and `stake_group_row`, in JSON, XML, SQL and SQLite), `test_content.py` header pin, `test_outline_names.py` (two tests that walk every stored row).
4. [x] Pages (`test_groups.py` holds them; the method page's list of tables is still to do, in step 6): `render_group` (one file per group in `g/`), `render_groups` (`groups.html`, cut a hundred to a
   file with `one_list`), the conflicts view, links from `interests.html`, the interest page and the site map; the
   build's link check and `TestNoPageGrowsWithTheSite` must learn the `g/` folder. Guide parts in `reading.py`,
   an entry in `lists.html`, the method page's list of tables.
5. [x] `groups/apply.py` (written and tested in `test_groups.py::TheFiler`; run it once `found/` holds groups with
   verdicts): file `found/*.json` into `groups.csv`, `pages.csv` and `edges.csv` (new rows appended at
   the end, because `factcheck/judged.json` names rows by position), every sentence held to `standalone.py`; then
   `python3 sync_content.py --to-workbook` and `--check` (never run it with no flag).
6. [x] Bring `templates/stakeholder-profile.html`, `templates/stakeholder-index.html`, `docs/BELIEF_PAGE_RULES.md`,
   the wiki copies (`tools/wiki_templates.py --check`), the static-site README and `CLAUDE.md` into step.
7. [x] Checks: `python3 tools/static-site/run_tests.py`, `python3 tools/check_templates.py`, a full build with its
   link check (0 broken), a look in a browser at 1280 and 390 pixels (done 2026-12-19: no overflow, no script errors,
   axe clean on a group page, `groups.html`, `conflicts.html`, a need page, a tie page and `interests.html`). Then merge `master` in, open a pull request, and merge it
   once its checks pass. The first three groups were merged this way; each later batch goes the same route.
8. [x] Tell the owner in plain words what was built and decided, and answer the Forward Party questions directly
   from `found/forward-party-members.json` (needs, what sets members apart, stories, arguments, conclusions others
   reject), saying what could not be sourced.

### If you are picking this up in another session

Fetch the branch and read `git log` first: the list above is only as current as its last commit. Commit and push
after every step that passes its tests, so the next session can carry on. Do not start a second copy of work another
session is still doing on this branch.

---

## The session before (2026-12-14)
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

- **Splitting compound reasons (Rule 3) is finished** (December 26, 2026). Every listed reason has been read, all but 292 by
  two readers (`second_reader` in `atomic/judged.json`); `atomic/batches.py` hands out only what is added from now on. The section on `atomic/` in
  `CLAUDE.md` says what was learned.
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
