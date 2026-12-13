# What a Post Can Be

Every post on the Idea Stock Exchange names what kind of post it is: a reason to agree, a counterexample, a "this does not follow", a statistic, a small-sample objection, a cost, a straw man, a vote, a correction. Naming the kind is what lets thousands of separate posts add up instead of piling up: the site knows where each one goes and which number it can move once argued, and a program anywhere can read it the same way.

The full list, with an example and a "post one" link for each kind, is [vocab.html](https://myklob.github.io/ideastockexchange/beliefs/vocab.html).

**Which engine.** This page describes the **published site**, built by [`tools/static-site/`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/README.md). The list lives in one file, [`vocab.py`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/vocab.py), which the forms, intake, the Reason Outline and the page's structured data all read.

## Naming the kind moves nothing

This is the rule to hold on to. A kind says **where a post is filed** and **which number it could move once its claim is argued**. It does not move anything by being named. The kind rides on the new row as `tag` in its `extra` cell (`tag: link.irrelevant`), and no scorer reads it (`vocab.py:8-9`). A straw-man accusation, for example, is filed on the accused row's linkage page as a reason to disagree, and it moves that linkage exactly as far as the accusation is argued, which at first is not at all.

One place reads a tag, and it scores nothing: the two kinds that report a prediction's outcome (`test.came-true`, `test.came-false`) are how the prediction tracker and the separate "Counting what has happened" reading tell a record of what happened from one more forecast (`outcome.py:65-69`). Neither moves a truth score or any other number ([[Predictions]]).

The README's guarantees table lists "A row's kind of post (its tag) moves nothing" with `test_vocab.py` pinning where each kind files ([[Guarantees and Conformance]]).

## Fourteen families

Each kind belongs to one of fourteen families, each a question a reader might ask about a claim (`FAMILIES`, `vocab.py:23`):

| Family | The question | Kinds |
|---|---|---|
| [truth](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#truth) | Is it true? | 6 |
| [scheme](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#scheme) | What kind of reason is it? | 25 |
| [link](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#link) | Does it bear on the conclusion? | 11 |
| [imp](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#imp) | How much does it matter? | 9 |
| [uniq](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#uniq) | Is it a new point? | 6 |
| [evidence](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#evidence) | What was observed? | 19 |
| [challenge](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#challenge) | Is the evidence sound? | 14 |
| [test](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#test) | How would we know? | 8 |
| [cba](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#cba) | What does it cost, and who gains? | 14 |
| [interest](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#interest) | Whose interests and which values? | 9 |
| [meaning](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#meaning) | What does it mean? | 12 |
| [source](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#source) | Who said it, and where? | 12 |
| [fallacy](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#fallacy) | Is the reasoning flawed? | 44 |
| [house](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#house) | Keeping the site in order | 8 |

The counts are read from `vocab.TYPES` on today's master. A family is the question its heading asks, so "Is it true?" holds only reasons a claim is true or false. Four kinds keep a `truth.` id from an earlier filing and are listed where they belong: a work's or a person's influence with the sources, and a broader or narrower belief with the other versions of a claim.

## Where each kind files

Every kind resolves to a place the two tables already have, so the list adds no new storage (`vocab.py:5-7`). The **target** says which page:

- **page**: the page you are reading, in a given section and side. A reason to agree (`truth.reason-for`) goes in its Reasons to agree; a statistic goes in its Evidence Ledger. 90 kinds.
- **claim**: the row's own claim page. "A reason a row's claim is false" (`truth.premise-false`) argues the row's own truth there; so do the challenges to a finding, such as a small sample or a source with a stake. 30 kinds.
- **link**: the row's linkage page, which argues whether it bears on the conclusion. All eleven of the "Does it bear?" family and 39 of the 44 fallacies land here; the other five fallacies go on the row's own claim page. 50 kinds.
- **imp**: the row's importance page. 11 kinds.
- **uniq**: the row's uniqueness page, which argues whether it repeats another row. 4 kinds.
- **equiv**: an equivalence page, which argues whether two wordings are the same claim. 2 kinds.
- **none**: no row at all. The eight house kinds (a vote, a duplicate, a correction, loaded wording, a missing source, a broken link, a new belief, a new topic) are requests or votes, and none moves a score.

When a post aims at a row's linkage, importance, uniqueness or equivalence page and the row has none, intake opens it, empty (`aim`, `intake.py:423`). An empty factor page starts at the same labelled constant the row already read (linkage 1, uniqueness 1), so opening one moves nothing until somebody argues there.

## What each kind can move, once argued

Each kind names the one number it can move (`moves`): the **truth** of the page it is filed on (89 kinds), a row's **linkage** (50), its **importance** (11) or its **uniqueness** (4). Forty-three move nothing even once argued: they are listed, not scored. Among them are a broader or narrower belief, a criterion, a cost or a benefit (which stay outside the truth score, see [[Likelihood of Costs and Benefits]]), the two equivalence kinds, and every house request.

## The "Respond to this argument" link

Every reason, finding, prediction and work row on a belief or claim page carries a **Respond to this argument** link (it says finding, prediction or work for those) to `respond.html?page=<page>&row=<row>&as=<what it is>`. That page names the argument and the page it is listed on, and asks the questions a reader can ask of it: is it true (argued on its own page, because that does not depend on where it is listed), does it bear on this page's claim, how much does it matter here, does it repeat another argument, and is its reasoning flawed. Each question has a post for and a post against, and each post link opens the contribution form with the page and the argument already filled in, so a reader can say "this does not follow" or "this is a straw man" about one exact argument without knowing its key. The form's **Kind of post** and **Argument listed on the page** fields carry them to intake ([[Taking Part]]). The full list on `vocab.html` shows every kind grouped by the question it answers, for on the left and against on the right. In a Reason Outline the same kinds are written by their label or by their id and a colon, as in `link.irrelevant:` ([[The Reason Outline]]).

## The outside names

Each kind also carries what it is called in the published standards for exchanging arguments, so a post made here means the same thing to anyone reading it elsewhere (`vocab.py:11-19`):

- **AIF**, the Argument Interchange Format (Chesnevar, Rahwan, Reed and others, 2006): I is a claim, RA a reason for, CA a reason against (a conflict), PA a preference, MA a rephrase.
- **ASPIC+** (Prakken, 2010), the three ways an objection lands: a **rebut** against the conclusion, an **undercut** against the step from reason to conclusion (what a linkage page argues), and an **undermine** against a reason's own truth (what its claim page argues).
- **Argumentation schemes** by the names in Walton, Reed and Macagno (2008). Each of the 25 schemes (from expert opinion, from analogy, from cause to effect, and so on) comes with its **critical questions**, 65 in all, and each question names the kind of post a "no" to it would be (`SCHEMES`, `vocab.py:321`). For example, "Do other experts in the field agree?" under From expert opinion is an undercut.
- **schema.org**: the type the thing is, where one exists (Claim is still a pending type there).

The 44 named fallacies (`FALLACIES`, `vocab.py:417`) include all nine patterns the site's own fallacy flagger looks for, so anything the software flags can also be posted and argued (`test_vocab.py::test_every_fallacy_the_software_flags_can_also_be_posted`). A flag is a question, never a verdict, and moves no score ([[Reading a Belief Page]], Structural Checks).

## For programs

- **[data/vocab.json](https://myklob.github.io/ideastockexchange/beliefs/data/vocab.json)** is the whole list as data: every family and every kind with its id, label, target, section, side, what it moves, its AIF node, its ASPIC+ attack, its schema.org type and an example (`as_json`, `vocab.py:483`).
- **JSON-LD on every claim page.** Each belief and claim page carries its numbers and its reason, finding and prediction rows as structured data in a `<script type="application/ld+json">` block, in schema.org's words where schema.org has them (`json_ld`, `render_site.py:528`). Each row carries its section, side, claim, contribution, linkage, importance and uniqueness, and its `tag` when it has one. The numbers are the same as the page's, nothing more.
- **[data/ise-context.jsonld](https://myklob.github.io/ideastockexchange/beliefs/data/ise-context.jsonld)** defines the terms schema.org has no word for (`truthScore`, `beliefScore`, `confidence`, `contribution`, `linkage`, `importance`, `uniqueness`, `tag` as `ise:postType`), each pointing into `vocab.html` (`CONTEXT`, `vocab.py:491`).
- The full numbers for any page are beside it at `p/<key>.json` ([[Data and Downloads]]).

`test_vocab.py` checks that every id is unique, that every family has kinds, that every section a kind files in is one a form can add to, that every critical question names a kind that exists, that intake files every kind that is a row, and that the page and the data carry the same list.

## Run your own

[vocab.html#programs](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#programs) says the repository is MIT-licensed for anyone who wants to run a copy with a different scoring rule over the same tables. Keep the two tables and this list of kinds and the two sites can read the same arguments, so two rules can be compared on the same pages, which is the fair test of which one ranks good ideas higher. The conformance corpus says exactly where a copy's rule differs ([[Guarantees and Conformance]]).
