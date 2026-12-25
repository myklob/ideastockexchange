# My conclusions: what follows from a reader's own answers and values

A reader answers the arguments under a belief, says what they value, and sees what the two add up to, why, and what would
change it. This document holds the audit made before anything was built, the plan, the data, every formula with its
definition, how each one touches the scores that were already here, and what the feature does not do.

The page is `mine.html` on the published site. Rules version: `personal-1`.

## 1. The audit

**Where it had to be built.** The published product is the static site in `tools/static-site/`. The web app under `src/`
has a database and routes, and no public address serves it. A feature built only there would be one nobody could open. So
this is built in the static site, and no database migration was needed.

**What was missing.** The site keeps a claim's scores and people's votes. It had no way to hold one person's answers, no
priorities among values, and no calculation that starts from a person. The static site has no accounts and no server.

**What could be reused, and was:**

| Already here | Used for |
|---|---|
| `Corpus.stats` (Truth, logical validity, verification, factors, settled outcomes) | the site's reading of every claim |
| `tally.py`, the signed sum behind a Score | the rule My score adds up by |
| Linkage pages and `Corpus.link_shown` | how much one belief counts toward another |
| The General to Specific Belief Mapping (`downstream`, `upstream`) | which conclusions a belief leads to |
| Costs and benefits, and the interest each one serves | the likely consequences of a conclusion |
| The Validity of an interest, and the value it names | connecting a consequence to what a reader values |
| The form that proposes a belief | arguing what a value means |
| `contribute.js`: plain script, tested under node | the pattern for `personal.js` |

**What was considered and left alone.** The app has a value-ranking model in its database schema; with no public copy of the app it could not be shown to
anyone. The `value` rows on belief pages rank what supporters and opponents care about; they describe two groups and not the
reader, so they are not used as a reader's priorities.

## 2. The plan

1. `personal.py` writes one file per belief from scores the site has already worked out. It computes no score.
2. `personal.js` does all the arithmetic in the reader's browser, on that file and the reader's answers.
3. `mine.html` is one page for every belief, opened as `mine.html?page=<key>` from a link on each belief's page.
4. Four connections from the belief about the cause of warming, each with a linkage page argued both ways, show one belief
   counting for different amounts toward different conclusions.
5. `test_personal.py` runs the script itself, so there is no second copy of the arithmetic to drift.

## 3. The data

### A belief's file, `mine/<key>.json`

| Field | What it holds |
|---|---|
| `version`, `rule`, `built_from` | the shape of the file, the rules it goes with, the revision it was built from |
| `conclusion`, `score` | the belief, and its Score on its own page |
| `nodes` | the belief and every claim beneath it: words, Truth, logical validity, verification, votes, and `rows` |
| `nodes.*.rows` | each reason, finding and prediction: side, Truth, linkage, importance, uniqueness, strength, and their product `force` |
| `nodes.*.rest`, `settled` | what a recorded outcome settled, where there is one |
| `outcomes` | each cost and benefit: likelihood, the interest it serves and that interest's Validity, the value it counts toward, its size as text |
| `from`, `leads` | beliefs that lead here and conclusions this one leads to, each with its linkage and the page that argues it |
| `on` | which other beliefs a claim also counts toward |

`mine/index.json` lists every belief and the values a reader can weigh.

### A reader's answers

Kept in the browser's own storage under `ise.my-conclusions`, and in the file Save to a file writes:

```json
{
  "version": 1,
  "rule": "personal-1",
  "unanswered": "site",
  "answers": {"some-claim": {"p": 0.8, "text": "the words answered", "at": "2026-12-25", "on": ["a-belief"]},
              "another-claim": {"unsure": true}},
  "values": {"mode": "weights", "weights": {"freedom": 8}, "order": []},
  "serves": {"some-cost": "fairness"}
}
```

A claim that is not listed has not been answered, which is a different thing from Unsure. A file from a later version is
refused, not guessed at. A file somebody else sends is read field by field and anything else in it is dropped. The words
of a claim are saved with each answer, so the page can say when they have changed since.

## 4. Every number, defined

These are also on the method page (`method.html#personal`), in the words a reader sees.

**My answer, `p`.** How far the reader agrees, 0 to 1. Accept is 1, Reject is 0, Unsure counts as 0.5 and is remembered as
unsure.

**What a claim is worth to the reader.** The site gives a claim `Truth + Argument score`, `T + A`. With an answer, the worth
runs along straight lines through three points:

| Answer | Worth |
|---|---|
| 0 | 0 |
| `T` | `max(0, T + A)` |
| 1 | `1 + max(0, A)` |

`A` is worked out again from the reader's own answers beneath the claim. Three things follow, and each is tested: answering
what the site already says changes nothing, wherever the site gives the claim more than nothing; agreeing more never lowers
a claim; and rejecting a reason takes it away without turning it into a reason for the other side.

With no answer, a claim is worth `T + A` (the default), or only `A` when the reader chooses to count only what they
answered.

**My total score.** `side x worth x linkage x importance x uniqueness x (1 + strength)`. The four factors are the site's and
no answer changes them. Strength is 0 for anything but a finding.

**Reasons and evidence.** The sum of My total score over the belief's rows, with any recorded outcome counted first the way
the Score counts it: `rest x net + settled x gross`. **With no answers this equals the page's Score.** That is tested on every published belief.

**Beliefs that lead here.** `side x worth x linkage x 0.5` for each, 0.5 being the importance the site starts any claim at.
Counted only once the reader has answered that belief, because no Score counts these connections at all.

**My priority.** By weight: a value's weight (0 to 10, 5 until changed) over the average weight. By order, with `n` values and
places counted from 0: `2 x (n - place) / (n + 1)`. Either way the average is 1, so caring more about one value takes from
the others and cannot make every consequence louder.

**Costs and benefits.** `side x likelihood x Validity of the interest x My priority`. Likelihood is the reader's answer, or the
site's Truth. A cost or benefit that names no value has a priority of 1. A reader who disagrees about what a value means can move
a cost or benefit to another value, or to none.

**My score.** The three parts added together.

**How strongly it follows.** My score over the total weight for and against, from -100% to 100%. The verdict:

| How strongly | Verdict |
|---|---|
| 50% or more | Accept it |
| 10% to 50% | Lean toward accepting it |
| between -10% and 10% | Too close to call |
| -10% to -50% | Lean toward rejecting it |
| -50% or beyond | Reject it |

The bands at 10% and 50% are a judgment, not a finding.

**Swing.** How far My score moves between rejecting a claim outright and accepting it outright, everything else as it stands.

**Openness.** `4 x p x (1 - p)`, 1 for an even split and 0 for a settled answer; the site's Truth stands in where there is no
answer, and a claim marked unsure is 1.

**What to look into next.** Swing times openness, with whatever could change the verdict listed first.

**Where answers pull apart.** Three checks, each only on answers the reader gave: a claim accepted (75% or more) or rejected
(25% or less) while the reader's answers beneath it lean the other way by a third or more; the reader's own view of the
conclusion against the verdict; and a belief accepted, with a linkage of 0.50 or more, against the reader's view of the
conclusion it leads to. A flag is a question, not a ruling.

**Where two people differ.** For each answer, priority or value they do not share, how far My score would move if the reader
took the other's answer to that one thing alone, largest first, labeled as a fact, an argument, what would happen, or what each
values. The effects are measured one at a time and need not add up to the whole gap.

## 5. How it touches the scores already here

| Already here | Read | Changed |
|---|---|---|
| Truth, logical validity, verification | yes | no |
| Linkage (the "relevance" of the request; the site's name for it is Linkage) | yes | no |
| Importance, uniqueness, evidence strength | yes | no |
| Score | matched exactly with no answers, then shown beside My score | no |
| Validity of an interest | yes | no |
| Votes | shown as counts, used in no calculation | no |

- **Opinions stay out of scores.** An answer never leaves the browser, so there is nothing for a score to read. A test
  also checks that no scoring module imports this one.
- **Values stay out of facts.** A priority multiplies costs and benefits only. A test changes every priority and
  checks that reasons and evidence do not move.
- **Popularity is not evidence.** A test gives every claim ninety thousand votes and checks that nothing moves. A thumb a reader
  clicked, and the 1 to 10 a claim's page asks for, are kept apart from the answers here and read by nothing on this page.
- **Nothing existing moved.** Built before and after, every existing page's scores were compared and none differed.

## 6. Limits

- **Few beliefs are connected to each other.** Ten connections exist, and four have an argued linkage. The arithmetic
  works for any pair; the arguments still have to be written.
- **No belief about a candidate for office is on the site**, so that part of the original example cannot be shown yet. A
  candidate would be one more belief with a connection to argue.
- **231 of the 332 beliefs published on 2026-12-25 have no costs or benefits filed.** On those, what a reader values changes nothing, and the page
  says so.
- **Sizes are shown and not counted.** Dollars, deaths and hours do not add without an exchange rate, and that rate is a
  claim somebody has to argue. A large cost and a small one weigh the same if they are equally likely.
- **Values are read off labels by a published word list.** It can misfile one; a reader can move any cost or benefit.
- **What each value means is listed and not yet argued.** Each meaning links to the form that proposes it as a belief, and
  to its page once it has one.
- **There are no accounts.** Answers stay on one device until saved to a file. Comparing with another person takes
  their file; there is no view of what everybody answered.
- **Mostly unargued claims.** Where nobody has argued a claim the site's reading is a starting value, so a verdict with few
  answers says more about what has been filed than about the question.

## 7. Changing it

A change to any formula takes a new `RULE` in both `personal.py` and `personal.js`, and a line here. A change to the shape
of a saved file takes a new `VERSION`, and `read()` in `personal.js` has to keep reading the old one. Tests:
`python3 -m unittest test_personal` from `tools/static-site`.
