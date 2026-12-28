# Template: Legal Claim

> Generated from [`templates/claim-legal-template.html`](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-legal-template.html) by `tools/wiki_templates.py`. The HTML file is the template; edit it, not this page. CI regenerates this page and refuses a copy that has drifted.

**Kind:** Page template  
**Purpose:** What a law allows, requires or forbids: which law governs, what its text says, how courts and agencies have read it, whether the case fits, whether an exception applies, and whether the law itself is valid.  
**Rendered by:** tools/static-site/claim_types.py (writes this template); render_site.py names each claim page's kind at its foot  
**Live example:** https://myklob.github.io/ideastockexchange/beliefs/p/criminal-conflict-interest-statute.html  

**Currency rules.** `tools/check_templates.py` refuses a template that uses the retired column names Argument Score or Evidence Score (the current names are Truth, Importance and Linkage), an em dash, an empty anchor, or an address that looks like an email; a topic template must carry the four magnitude bands Modest, Moderate, Strong and Total and treat engagement as a section, not a continuum. It also refuses a verdict to be typed by an author (a bottom line) and an interest written as what a group needs instead of wants. CI runs it on every change under `templates/`, and `tools/wiki_templates.py --check` refuses a wiki copy that differs from the HTML.

Square-bracketed text is a placeholder for the author to fill; a token with underscores, such as [Truth_Score], is a slot the software fills. A score cell is blank until a real page stands behind it. Each table on the built site carries a form that files a row in it; a form cannot be submitted from a wiki page, so the forms are left out here.

---
> **Builder notes**
>
> ===== ISE LEGAL CLAIM TEMPLATE (2026-12-25, generated) =====
> The template for a legal claim. What it says: An act is lawful, required or forbidden under a named law in a named place.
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
>   Heading: the claim, in the form "[Act] is [lawful / required / forbidden] under [law, jurisdiction]"
>   The kind, what settles it, where its chain ends
>   1. Is it true?
>   2. What it does not settle
>   3. Once it is used as a reason
>   Where the chain ends
>   Related pages
>   Contribute
>   Version line

AUTHORING RULES (hidden text; leave in place, readers never see this). This page is a legal claim. 1. Write the heading as one complete proposition in the form shown, naming what it is about, so it can stand alone as a row on any page. 2. Answer each question with a row whose own page argues it; the row's kind is in the Its kind column and its page follows that kind's template. 3. File a cost, a right or a ranking where the template says, never as a reason the claim is false: a true cost is not evidence that a cause does not work. 4. Leave a question with no row in the open list, with one sentence saying what a first row would have to claim. 5. No em dashes, no empty links, no score typed by hand.

*[Home](https://myklob.github.io/ideastockexchange/beliefs/index.html) › [What each kind of claim has to show](https://myklob.github.io/ideastockexchange/beliefs/types.html)*

# [Act] is [lawful / required / forbidden] under [law, jurisdiction]

Kind: Legal. The question it answers: What does the law say? What it says: An act is lawful, required or forbidden under a named law in a named place.

What settles it: The text, how courts and agencies have read it, and which jurisdiction governs. Where its chain ends: what was observed (a finding, whose kind of source sets where its page starts). What it moves, once argued: the truth score of every page that reads it.

The questions include the critical questions of the argumentation schemes [rule](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#scheme.rule), [precedent](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#scheme.precedent) (Walton, Reed and Macagno, 2008), so a post made against this page means the same thing to a program that reads those names.

---

## 1. Is it true?

A claim page asks this in two halves: Is it logically valid? holds the reasons, and Is it verified? the findings and predictions. A belief page has Argument Trees and an Evidence Ledger for the same. These questions move this page's truth score. An answer that counts against the claim is a reason to disagree, filed where the last column says; one that counts for it is a row on the agree side or a load-bearing component.

| # | Question, and why it is asked | The claim that answers it (fill the brackets) | Its kind | Where it goes, and the post that files it |
|---|---|---|---|---|
| 1 | Which law governs, where, and as of when?<br>The same act can be lawful in one state and a felony in the next. | [Law] governs [act] in [jurisdiction] as of [date] | [Empirical](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-empirical-template.html) | Legal Framework<br>[`source.law`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#source.law) |
| 2 | What does the text say?<br>A summary of a law is a claim about the law; the text is the record. | [Section] of [law] says [words] | [Empirical](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-empirical-template.html) | Is it verified? on a claim page, the Evidence Ledger on a belief page<br>[`evidence.record`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#evidence.record) |
| 3 | How have courts or agencies read it?<br>Binding readings can narrow or widen a text well past its plain words. | [Court or agency] read [section] to mean [reading] in [case, year] | [Empirical](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-empirical-template.html) | Is it verified? on a claim page, the Evidence Ledger on a belief page<br>[`evidence.record`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#evidence.record) |
| 4 | Does this act fall under its terms?<br>Most legal disputes are about whether a case fits the words, not about what the words are. | [Act] is [a covered act] under [section] | [Definitional](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-definitional-template.html) | Reasons to agree, on this page<br>[`truth.reason-for`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#truth.reason-for) |
| 5 | Is there an exception, or a law that conflicts with it?<br>A rule read without its exceptions says more than the law does. | [Exception or other law] [exempts / overrides] [act] | [Legal](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-legal-template.html) | Reasons to disagree, on this page<br>[`truth.exception`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#truth.exception) |
| 6 | Is the law itself within the power of whoever made it?<br>A statute beyond the power of the body that passed it binds nobody once a court says so. | [Law] is within [lawmaker]'s power under [higher law] | [Legal](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-legal-template.html) | Reasons to agree, on this page<br>[`truth.reason-for`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#truth.reason-for) |

## 2. What it does not settle

None of these moves this page's truth score. Each is answered on another page, which this one links to, so that a cost is never counted as evidence that a cause does not work, and a doubt about a cause is never counted as a cost.

| # | Question, and why it is asked | The claim that answers it (fill the brackets) | Its kind | Where it goes, and the post that files it |
|---|---|---|---|---|
| 7 | Should the law say this?<br>What the law says and what it should say are different claims, and they belong on different pages. | [Law] should [say / be changed to say] [what] | [Policy](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-policy-template.html) | General to Specific: a narrower belief, downstream<br>[`truth.downstream`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#truth.downstream) |

## 3. Once It Is Used as a Reason

Every claim can be a row on other pages, and there it is asked three more things. The answers belong to the use, not to the claim, so they live on the row's own pages and the same claim can weigh a great deal under one belief and nothing under another.

| # | Question, and why it is asked | The claim that answers it (fill the brackets) | Its kind | Where it goes, and the post that files it |
|---|---|---|---|---|
| 8 | Does it bear on the claim it is filed under?<br>A true claim that does not bear on the conclusion moves nothing, and a claim filed under the wrong question moves the wrong number. | If [this claim] were true, it would [strengthen / weaken] [the claim above] | [Linkage](https://github.com/myklob/ideastockexchange/blob/master/templates/linkage-evaluation-template.html) | the row's linkage page<br>[`link.relevant`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#link.relevant) |
| 9 | How much does it matter there, and for what?<br>Importance is the most valid interest the row bears on. This is where "important for trust in government" or "important for progress" is said, each as an interest someone has. | [This claim] bears on [what a group of people wants] | [Importance](https://github.com/myklob/ideastockexchange/blob/master/templates/importance-evaluation-template.html) | the row's importance page<br>[`imp.interest`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#imp.interest) |
| 10 | Is it a new point there?<br>A point made three ways should count about once. | [This claim] says something [the other row] does not | [Uniqueness](https://github.com/myklob/ideastockexchange/blob/master/templates/uniqueness-evaluation-template.html) | the row's uniqueness page<br>[`uniq.duplicate`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#uniq.duplicate) |

## Where the Chain Ends

The questions above are answered by claims of these kinds: [Definitional](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-definitional-template.html), [Empirical](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-empirical-template.html), [Importance](https://github.com/myklob/ideastockexchange/blob/master/templates/importance-evaluation-template.html), [Legal](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-legal-template.html), [Linkage](https://github.com/myklob/ideastockexchange/blob/master/templates/linkage-evaluation-template.html), [Policy](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-policy-template.html), [Uniqueness](https://github.com/myklob/ideastockexchange/blob/master/templates/uniqueness-evaluation-template.html). Each follows its own template, whose questions are answered by claims of further kinds, and every chain arrives at an empirical claim, which touches the world through what it cites, or at an interest, which touches people through the mirror test. A chain that reaches neither leaves the truth score at 0.50 forever: argument about argument never touches the world.

## Related Pages

| [What each kind of claim has to show](https://myklob.github.io/ideastockexchange/beliefs/types.html) | Every kind on one page, with the questions each has to answer and how a page's kind is read |
|---|---|
| [What a post can be](https://myklob.github.io/ideastockexchange/beliefs/vocab.html) | Every kind of post, where it is filed and what it can move; the last column above names one for each question |
| [Belief Analysis template](https://github.com/myklob/ideastockexchange/blob/master/templates/belief-analysis-template.html) | The sections every belief and claim page has, in order; this template says which of them a claim of this kind has to fill |
| [The one formula](https://myklob.github.io/ideastockexchange/beliefs/method.html#formula) | What a scored row contributes, and why a row nobody has argued contributes exactly 0 |

---

### Contribute

Answer an open question with a row on either side, using the post the last column names. If a row on a page answers a question this kind does not ask, argue on that row's linkage page that it does not bear on the claim, and file it again where the template says it belongs; nothing is deleted. If a question is missing from this template, propose it in the [repository](https://github.com/myklob/ideastockexchange/issues/new) with a page where it would have caught a mistake.

ISE Legal Claim template (2026-12-25), generated from claim_types.py · ~Myclob
