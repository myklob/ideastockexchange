# The Reason Outline

A form on a belief page takes one row. A **Reason Outline** takes any number of them, as plain text you can write anywhere (in an email, a notes app, or by asking an AI assistant) and send through one GitHub form. It is also how the site prints itself: every page can be read as an outline, and a printout sent back adds nothing.

The site's own explanation, with every label in a table, is [outline.html](https://myklob.github.io/ideastockexchange/beliefs/outline.html). This page is the short version and says where each rule lives in the code.

**Which engine.** This page describes the **published site**, built by [`tools/static-site/`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/README.md). Four modules make up the outline: `outline_names.py` (every name the language reads), `outline_read.py` (reads the text alone, with nothing looked up), `outline_file.py` (files a read outline against the tables, all or nothing) and `outline_print.py` (prints any page back). The issue is handled by `process_outline` in `intake.py:917`.

## An example

This adds three lines to a page already on the site ([outline.html#example](https://myklob.github.io/ideastockexchange/beliefs/outline.html#example)):

```
Page: https://myklob.github.io/ideastockexchange/beliefs/p/barring-members-congress-president.html
  + [members-regularly-trade-industries]
    - Matters less: Most trades are small next to members' total wealth.
    Does not follow: Holding a stock in an industry is not the same as voting to help it.
  + Statistics: Dozens of members of the 117th Congress filed trade reports after the 45-day deadline.
    Source: Insider, Conflicted Congress, 2021
    Checked: 2026-10-31
```

- `Page:` and the page's address say which page the lines under it are about.
- `+ [members-regularly-trade-industries]` names a reason already on that page by its key. It adds nothing; it is there so the next two lines can sit under it.
- `- Matters less:` argues that the reason matters less than it looks. It is filed on the reason's importance page, which is opened, empty, when the reason has none.
- `Does not follow:` argues that the reason does not carry the conclusion even if it is true. It is filed on the reason's linkage page. The label says which side it is on, so it needs no sign.
- `+ Statistics:` is a new finding for the page. It gets a page of its own.
- `Source:` and `Checked:`, pushed in under the finding, are details of that row.

## The grammar in five rules

1. **A block starts at the left edge** with `Page:` and a page's address or `[key]`, or with `Belief:` and a new claim in one sentence. When a `Belief:` line's words are already a page, that page is used instead and the line counts as your vote to agree with it.
2. **One claim per line, pushed in two spaces** under the line it is about. `+` is a reason to agree with the line above and `-` a reason to disagree; `Agree:`, `Disagree:`, `Pro:`, `Con:`, `For:` and `Against:` mean the same.
3. **A label after the sign** says what kind of post the line is and so where it is filed: `Statistics:`, `Counterexample:`, `Prediction:`, `Cost:`, `Straw man:` and so on. Any of the 197 kinds on [[What a Post Can Be]] can be written by its label or by its id and a colon (`link.irrelevant:`), except a vote, written `Vote:`, and a new belief, written `Belief:`. A finding whose kind of source is not named is `Evidence:`, and `Finding:`, the pages' own word for it, is read the same. **A label only says where the line is filed; it never changes a score.**
4. **Details go on lines of their own**, pushed in under the line they describe: `Source:`, `Address:`, `Checked:` (YYYY-MM-DD), `Settled by:` for a prediction, and `Estimate:`, `Low end:`, `High end:`, `Units:` and `Who:` for a cost or benefit.
5. **Headings under a row argue that row's factors**: `Linkage:` (how strongly does it bear on the page? `Relevance:`, the word this heading was first written in, is still read), `Importance:` (how much does it matter? with `At stake:` lines naming the interests), and `Uniqueness vs [other]:` (is it a repeat of another row?). The lines under a heading are filed on that row's linkage, importance or uniqueness page, which is opened, empty, for the first line filed under it. Headings nest to any depth.

A claim already on the site is **named, never retyped**: by `[key]` (the last part of its address, before `.html`), by its pasted address, or by a name given earlier in the same post with `[name]: words`. Words typed after a `[key]` that differ from the page's words become a correction request for the maintainer, never an edit. A line typed without a key is checked against every claim first: one that says the same thing names that page and counts as your vote to agree.

Some names only the maintainer may fill, because they set where a page's score starts or what it reads: `Evidence type:`, `Replication count:`, `Replication agreement:`, `Strength:`, `Positivity:` and `Load-bearing:`. A post that carries one gets a request, not a change.

## Read whole, filed all or nothing

`outline_read.py` reads the whole post at once and reports every **stop** and every **notice** together, not one at a time. A single stop and **nothing in the post is filed**; the reply lists every stop by its line number so they can all be fixed in one edit. A notice travels with the rows and files anyway (for example, "the finding has no evidence type yet, so it starts at a coin flip until the maintainer fills one in").

There are two modes (`outline_read.py:17-31`):

- **Loose**, the default, repairs what it can and says so: a long line a box wrapped is joined to the line above, and a list bullet is read with a notice. A repair is only ever made to new words.

In either mode a name that is close to a known one and is not one (`Soruce:`, `Beleif:`) stops the post and suggests the nearest names, and a `[key]` written alone that names no page stops it and lists the nearest keys, so a slip of the keyboard never makes a new page.
- **Strict**, which a post asks for with `mode: strict` in its frontmatter, makes no repair and stops instead. A program writes strict outlines so a mistake is always a stop and never a guess. A post that says it is strict is strict whatever the caller passed.

An outline can ride inside other text: put it between a line ` ```reasons ` and a line ` ``` `, and only the lines between are read. Quoted mail (lines starting with `>`) and a signature after `--` are left out.

## The reply

Within a few minutes the issue gets a comment with the post printed back as it was filed, each new page under its real key, and under each line a note starting with `//` that says what became of it: `// new page [key] (claim)`, `// new row on [page] in Reasons to agree`, `// already on the page: nothing added`, `// matched [key] (0.89): counted as your vote to agree`, `// near: [key] 0.52`, `// stop: ...`. Notes are never read, so the reply is itself an outline you can edit and send again. It sits inside a ` ```reasons ` fence so GitHub keeps its indentation.

Then (`intake.py:32-75`, the "Decisions" in its docstring):

- the post's votes go to the default branch in one commit, except a vote on a page the post itself adds, which waits in the pull request;
- its rows go in one pull request whose body is the reply;
- a post that only asks for things (a source, a correction, a duplicate to merge) opens no pull request and leaves the issue open for the maintainer;
- editing the issue is how a stop is fixed. An edited issue is the post: it is read again, and a vote an earlier version cast that this version does not is taken back.

## Every page prints as an outline

The build writes every page as `p/<key>.txt` and every topic as `t/<key>.txt` (`render_site.py:5569-5570`), and every page links its printout next to the take-part paragraph ("This page as a Reason Outline"). For example, [p/barring-members-congress-president.txt](https://myklob.github.io/ideastockexchange/beliefs/p/barring-members-congress-president.txt). A printout opens with frontmatter between two `===` lines saying which page it came from, when, at what depth, and in which cell mode.

A printout reads back to exactly the rows it was printed from (`outline_print.py:1-4`):

- sent back unchanged, it matches every line to the row it came from and **adds nothing**;
- a line added to it adds its own rows;
- a line taken out of it **deletes nothing**;
- a line edited in it becomes a correction request.

`test_outline_file.py` pins these (for example `test_6_a_printout_sent_back_with_one_line_added` and `test_a_line_taken_out_takes_nothing_out`), and `test_outline_print.py` checks that every row of a page appears exactly once in its place and that every name printed is one the reader knows.

To print one yourself:

```
python3 outline_print.py <key> [--depth N] [--cells words|all] [--content DIR]
```

`--cells words` (the default) prints a page's rows and the cells people write (the full wording, the logical form, the one-sentence bridge, where a definition or a value comes from, an interest's measure and its readings); `--cells all` prints every cell that is not empty, which is what a program needs for an exact round trip. `--depth` (default 1) is how many levels of claim and factor pages are followed below the page's own rows (`outline_print.py:379-384`).

## Built on Argdown

The language is built on [Argdown](https://argdown.org/), a plain-text format for argument maps. `+` and `-` with indentation, `[name]: words` and `[name]`, `===` frontmatter, whole-line `//` notes and a backslash escape all mean what they mean there, so an outline that uses only those is an Argdown document, given an empty line after the closing `===`. What does not carry over: Argdown reads a label, a detail or a heading as part of a statement's words and stops at one that stands in front of a `[key]`, as the first line of every printout does, so its tools do not open a printout; and where Argdown merges every `[same title]` into one statement with several wordings, here a different wording under a key on the site is a correction request ([outline.html#argdown](https://myklob.github.io/ideastockexchange/beliefs/outline.html#argdown)). Each belief is also written in Argdown and nothing else, at `argdown/<key>.argdown` (`argdown.py`): its reasons and findings, none of an outline's own labels, and Argdown's tools open it as it stands.

## Asking an AI to write one

[outline.html#ai](https://myklob.github.io/ideastockexchange/beliefs/outline.html#ai) carries a twelve-point brief to paste into any AI assistant with the address of the page to add to. It asks for strict mode, claims named by `[key]`, one atomic sentence per line, no invented sources, numbers, dates or people, and no long dashes. What an assistant writes goes through the same checks as anything a person types: a claim already here becomes a vote for it, and nothing is published until a person merges it.

## For programs

Every name the language reads (each label with the kind it names and where it files, the sign words, the headings and the details) is published as [data/outline-spec.json](https://myklob.github.io/ideastockexchange/beliefs/data/outline-spec.json), and the kinds themselves as [data/vocab.json](https://myklob.github.io/ideastockexchange/beliefs/data/vocab.json). The lists live once, in `outline_names.py`, which refuses to load if two names could be read alike. See [[Data and Downloads]].

## Where this lives

`tools/static-site/outline_names.py`, `outline_read.py`, `outline_file.py`, `outline_print.py`; `intake.py:917` (`process_outline`); `.github/ISSUE_TEMPLATE/outline.yml` (label `outline`). See also [[Taking Part]] and [[What a Post Can Be]].
