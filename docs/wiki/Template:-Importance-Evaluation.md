# Template: Importance Evaluation

> Generated from [`templates/importance-evaluation-template.html`](https://github.com/myklob/ideastockexchange/blob/master/templates/importance-evaluation-template.html) by `tools/wiki_templates.py`. The HTML file is the template; edit it, not this page. CI regenerates this page and refuses a copy that has drifted.

**Kind:** Page template  
**Purpose:** One importance page: how much a row matters to the claim above it, read as the most valid interest the row bears on (Validity x Linkage), each interest argued on its own page and each bearing on another. Lists the further questions (size, reach, how long it lasts, how central it is) and says plainly that the engine reads only the listed interests today.  
**Rendered by:** tools/static-site/claim_types.py (writes this template); score_reference.py scores the page from its interest rows  

**Currency rules.** `tools/check_templates.py` refuses a template that uses the retired column names Argument Score or Evidence Score (the current names are Truth, Importance and Linkage), an em dash, an empty anchor, or an address that looks like an email; a topic template must carry the four magnitude bands Modest, Moderate, Strong and Total and treat engagement as a section, not a continuum. It also refuses a verdict to be typed by an author (a bottom line) and an interest written as what a group needs instead of wants. CI runs it on every change under `templates/`, and `tools/wiki_templates.py --check` refuses a wiki copy that differs from the HTML.

Square-bracketed text is a placeholder for the author to fill; a token with underscores, such as [Truth_Score], is a slot the software fills. A score cell is blank until a real page stands behind it. Each table on the built site carries a form that files a row in it; a form cannot be submitted from a wiki page, so the forms are left out here.

---
> **Builder notes**
>
> ===== ISE IMPORTANCE EVALUATION TEMPLATE (2026-12-25, generated) =====
> The template for an importance page. What it says: A row carries a lot of weight in the claim it is filed under, or little, because of the interests it bears on.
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
>   Heading: the claim, in the form "[Row] matters to [the claim above] because it bears on [what a group wants]"
>   The kind, what settles it, where its chain ends
>   1. How much does it matter here?
>   Where the chain ends
>   Related pages
>   Contribute
>   Version line

AUTHORING RULES (hidden text; leave in place, readers never see this). This page is an importance page about one row. 1. Write the heading as one complete proposition in the form shown, naming what it is about, so it can stand alone as a row on any page. 2. Answer each question with a row whose own page argues it; the row's kind is in the Its kind column and its page follows that kind's template. 3. File a cost, a right or a ranking where the template says, never as a reason the claim is false: a true cost is not evidence that a cause does not work. 4. Leave a question with no row in the open list, with one sentence saying what a first row would have to claim. 5. No em dashes, no empty links, no score typed by hand.

*[Home](https://myklob.github.io/ideastockexchange/beliefs/index.html) › [What each kind of claim has to show](https://myklob.github.io/ideastockexchange/beliefs/types.html)*

# [Row] matters to [the claim above] because it bears on [what a group wants]

Kind: Importance. The question it answers: How much does it matter here? What it says: A row carries a lot of weight in the claim it is filed under, or little, because of the interests it bears on.

What settles it: The most valid interest the row bears on, Validity x Linkage, where Validity is argued on the interest's own page and Linkage on a linkage page of its own. Where its chain ends: what people want (an interest, whose validity is argued by the mirror test) and what was observed (a finding, whose kind of source sets where its page starts). What it moves, once argued: the Importance of one row.

---

## 1. How much does it matter here?

These questions are argued on this page, and what they settle moves one factor of one row: the Importance of one row. In the published engine the number is the strongest Validity x Linkage among the interests listed (questions 1 to 3). Questions 4 to 7 are argued here and read by nothing yet, so a reason filed under them moves no score until the engine reads them.

| # | Question, and why it is asked | The claim that answers it (fill the brackets) | Its kind | Where it goes, and the post that files it |
|---|---|---|---|---|
| 1 | Which interests does the row bear on?<br>Importance on this site is the most valid interest a row bears on, so naming the interests comes first. Trust in government, transparency, freedom from corruption and progress each enter here as an interest someone has. | [Group] wants [what] | [Interest](https://github.com/myklob/ideastockexchange/blob/master/templates/interest-validity-debate-template.html) | the row's importance page<br>[`imp.interest`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#imp.interest) |
| 2 | Should each interest be honoured?<br>Validity is argued once, on the interest's own page, and read by every row that bears on the interest. | [The interest] passes [a mirror-test criterion] | [Interest](https://github.com/myklob/ideastockexchange/blob/master/templates/interest-validity-debate-template.html) | the interest's own page<br>[`interest.valid`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#interest.valid) |
| 3 | How far does the row bear on each interest?<br>The causal half of the pair. The row counts at its largest Validity x Linkage. | [Row] [protects / threatens] [the interest] | [Causal](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-causal-template.html) | the page that argues how far the row bears on the interest<br>[`link.interest-bears`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#link.interest-bears) |
| 4 | How big is the effect?<br>An interest that is real and valid can be touched only slightly. | [Row] changes [the interest] by [amount] | [Empirical](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-empirical-template.html) | the row's importance page<br>[`imp.more`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#imp.more) |
| 5 | How many people does it touch?<br>One person's interest and a nation's are both interests, and they are not the same weight. | [Row] affects [number] people | [Empirical](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-empirical-template.html) | the row's importance page<br>[`imp.many-people`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#imp.many-people) |
| 6 | How long does it last, and can it be undone?<br>An effect the next legislature can undo weighs less than one nobody can. | [Effect] lasts [period] and [can / cannot] be reversed | [Predictive](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-predictive-template.html) | the row's importance page<br>[`imp.lasting`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#imp.lasting) |
| 7 | Does it go to the heart of the question, or is it a side issue?<br>Some rows settle a question; others decorate it. | [Row] decides [the question] if [condition] | [Value](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-value-template.html) | the row's importance page<br>[`imp.central`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#imp.central) |

## Where the Chain Ends

The questions above are answered by claims of these kinds: [Causal](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-causal-template.html), [Empirical](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-empirical-template.html), [Interest](https://github.com/myklob/ideastockexchange/blob/master/templates/interest-validity-debate-template.html), [Predictive](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-predictive-template.html), [Value](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-value-template.html). Each follows its own template, whose questions are answered by claims of further kinds, and every chain arrives at an empirical claim, which touches the world through what it cites, or at an interest, which touches people through the mirror test. A chain that reaches neither leaves the truth score at 0.50 forever: argument about argument never touches the world.

## Related Pages

| [What each kind of claim has to show](https://myklob.github.io/ideastockexchange/beliefs/types.html) | Every kind on one page, with the questions each has to answer and how a page's kind is read |
|---|---|
| [What a post can be](https://myklob.github.io/ideastockexchange/beliefs/vocab.html) | Every kind of post, where it is filed and what it can move; the last column above names one for each question |
| [Belief Analysis template](https://github.com/myklob/ideastockexchange/blob/master/templates/belief-analysis-template.html) | The sections every belief and claim page has, in order; this template says which of them a claim of this kind has to fill |
| [The one formula](https://myklob.github.io/ideastockexchange/beliefs/method.html#formula) | What a scored row contributes, and why a row nobody has argued contributes exactly 0 |

---

### Contribute

Answer an open question with a row on either side, using the post the last column names. If a row on a page answers a question this kind does not ask, argue on that row's linkage page that it does not bear on the claim, and file it again where the template says it belongs; nothing is deleted. If a question is missing from this template, propose it in the [repository](https://github.com/myklob/ideastockexchange/issues/new) with a page where it would have caught a mistake.

ISE Importance Evaluation template (2026-12-25), generated from claim_types.py · ~Myclob
