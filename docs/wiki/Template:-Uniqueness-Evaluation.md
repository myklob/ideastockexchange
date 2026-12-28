# Template: Uniqueness Evaluation

> Generated from [`templates/uniqueness-evaluation-template.html`](https://github.com/myklob/ideastockexchange/blob/master/templates/uniqueness-evaluation-template.html) by `tools/wiki_templates.py`. The HTML file is the template; edit it, not this page. CI regenerates this page and refuses a copy that has drifted.

**Kind:** Page template  
**Purpose:** One uniqueness page: how much of a row is not already said by another row on the same side, by the same evidence, the same cause or the same route to the conclusion, so a point made three ways counts about once.  
**Rendered by:** tools/static-site/claim_types.py (writes this template); similarity.py proposes the overlapping pairs  

**Currency rules.** `tools/check_templates.py` refuses a template that uses the retired column names Argument Score or Evidence Score (the current names are Truth, Importance and Linkage), an em dash, an empty anchor, or an address that looks like an email; a topic template must carry the four magnitude bands Modest, Moderate, Strong and Total and treat engagement as a section, not a continuum. It also refuses a verdict to be typed by an author (a bottom line) and an interest written as what a group needs instead of wants. CI runs it on every change under `templates/`, and `tools/wiki_templates.py --check` refuses a wiki copy that differs from the HTML.

Square-bracketed text is a placeholder for the author to fill; a token with underscores, such as [Truth_Score], is a slot the software fills. A score cell is blank until a real page stands behind it. Each table on the built site carries a form that files a row in it; a form cannot be submitted from a wiki page, so the forms are left out here.

---
> **Builder notes**
>
> ===== ISE UNIQUENESS EVALUATION TEMPLATE (2026-12-25, generated) =====
> The template for a uniqueness page. What it says: A row adds something the other rows on the page do not already say.
> The questions below are the ways a claim of this kind can fail. Each is answered by a claim of a
> known kind, filed in a known place, and that claim follows its own kind's template, so the chain
> of templates ends where every chain of argument on this site has to end: in what was observed,
> or in what people want.
>
> GENERATED from tools/static-site/claim_types.py. Edit the lists there and run
> python3 tools/static-site/claim_types.py --write; test_claim_types.py refuses a template that
> differs from what the module writes, and the published site renders the same lists at
> https://myklob.github.io/ideastockexchange/beliefs/types.html.
>
> HARD RULES:
>   1. One claim, one kind. A sentence that reads as two kinds is two claims (Belief Page Rule 3):
>      split it, and give each its own page.
>   2. Every question is answered by a row, never by prose on this page. A question nobody has
>      answered is listed as open, not filled with a guess.
>   3. Is it true, is it good, and how much does it matter are three questions on three pages. Only
>      the first moves this page's truth score; the second is a value claim; the third is argued
>      through the interests it serves or harms, here and on the importance page of any row it sits on.
>   4. A kind moves no score. It says which questions the page is held to.
>   5. Square-bracketed text is the author's to fill. Score cells stay blank until a page stands behind them.
>
> SECTION ORDER:
>   Breadcrumb
>   Heading: the claim, in the form "[Row] says something [other row] does not"
>   The kind, what settles it, where its chain ends
>   1. Is it a new point?
>   Where the chain ends
>   Related pages
>   Contribute
>   Version line

AUTHORING RULES (hidden text; leave in place, readers never see this). This page is a uniqueness page about one row. 1. Write the heading as one complete proposition in the form shown, naming what it is about, so it can stand alone as a row on any page. 2. Answer each question with a row whose own page argues it; the row's kind is in the Its kind column and its page follows that kind's template. 3. File a cost, a right or a ranking where the template says, never as a reason the claim is false: a true cost is not evidence that a cause does not work. 4. Leave a question with no row in the open list, with one sentence saying what a first row would have to claim. 5. No em dashes, no empty links, no score typed by hand.

*[Home](https://myklob.github.io/ideastockexchange/beliefs/index.html) › [What each kind of claim has to show](https://myklob.github.io/ideastockexchange/beliefs/types.html)*

# [Row] says something [other row] does not

Kind: Uniqueness. The question it answers: Is it a new point? What it says: A row adds something the other rows on the page do not already say.

What settles it: Whether two rows rest on the same evidence, the same cause or the same route to the conclusion. Where its chain ends: what was observed (a finding, whose kind of source sets where its page starts). What it moves, once argued: the Uniqueness of one row.

---

## 1. Is it a new point?

These questions are argued on this page, and what they settle moves one factor of one row: the Uniqueness of one row.

| # | Question, and why it is asked | The claim that answers it (fill the brackets) | Its kind | Where it goes, and the post that files it |
|---|---|---|---|---|
| 1 | Does another row make the same point?<br>Counting one point twice is how a long list beats a strong one. | [Row] and [other row] rest on [the same evidence or cause] | [Comparative](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-comparative-template.html) | Reasons to disagree, on this page<br>[`uniq.duplicate`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#uniq.duplicate) |
| 2 | Does it overlap another row in part?<br>Overlap in part should cost part of the weight, not all of it. | [Row] adds [detail] to [other row] but no new reason | [Comparative](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-comparative-template.html) | Reasons to disagree, on this page<br>[`uniq.overlap`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#uniq.overlap) |
| 3 | Are two rows one cause counted twice?<br>Higher rents and longer commutes can be one housing shortage listed twice. | [Row] and [other row] are both [one underlying cause] | [Causal](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-causal-template.html) | Reasons to disagree, on this page<br>[`uniq.same-cause`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#uniq.same-cause) |
| 4 | What does it add that the other does not?<br>Two rows that sound alike can make different points, and should both count. | [Row] is about [one thing]; [other row] is about [another] | [Comparative](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-comparative-template.html) | Reasons to agree, on this page<br>[`uniq.distinct`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#uniq.distinct) |
| 5 | Are two pages the same claim in other words?<br>Two pages for one claim split its reasons in half. | [Wording A] and [wording B] say the same thing | [Definitional](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-definitional-template.html) | an equivalence page for the two wordings<br>[`uniq.same-claim`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#uniq.same-claim) |

## Where the Chain Ends

The questions above are answered by claims of these kinds: [Causal](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-causal-template.html), [Comparative](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-comparative-template.html), [Definitional](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-definitional-template.html). Each follows its own template, whose questions are answered by claims of further kinds, and every chain arrives at an empirical claim, which touches the world through what it cites, or at an interest, which touches people through the mirror test. A chain that reaches neither leaves the truth score at 0.50 forever: argument about argument never touches the world.

## Related Pages

| [What each kind of claim has to show](https://myklob.github.io/ideastockexchange/beliefs/types.html) | Every kind on one page, with the questions each has to answer and how a page's kind is read |
|---|---|
| [What a post can be](https://myklob.github.io/ideastockexchange/beliefs/vocab.html) | Every kind of post, where it is filed and what it can move; the last column above names one for each question |
| [Belief Analysis template](https://github.com/myklob/ideastockexchange/blob/master/templates/belief-analysis-template.html) | The sections every belief and claim page has, in order; this template says which of them a claim of this kind has to fill |
| [The one formula](https://myklob.github.io/ideastockexchange/beliefs/method.html#formula) | What a scored row contributes, and why a row nobody has argued contributes exactly 0 |

---

### Contribute

Answer an open question with a row on either side, using the post the last column names. If a row on a page answers a question this kind does not ask, argue on that row's linkage page that it does not bear on the claim, and file it again where the template says it belongs; nothing is deleted. If a question is missing from this template, propose it in the [repository](https://github.com/myklob/ideastockexchange/issues/new) with a page where it would have caught a mistake.

ISE Uniqueness Evaluation template (2026-12-25), generated from claim_types.py · ~Myclob
