# Template: Empirical Claim

> Generated from [`templates/claim-empirical-template.html`](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-empirical-template.html) by `tools/wiki_templates.py`. The HTML file is the template; edit it, not this page. CI regenerates this page and refuses a copy that has drifted.

**Kind:** Page template  
**Purpose:** Something observed or recorded: a count, a measurement, a finding, what someone said. Its questions ask who reported it and how they knew, what was counted and how, whether it holds again, and whether it is still current; its chain ends at what it cites.  
**Rendered by:** tools/static-site/claim_types.py (writes this template); render_site.py names each claim page's kind at its foot  
**Live example:** https://myklob.github.io/ideastockexchange/beliefs/p/78-members-117th-congress.html  

**Currency rules.** `tools/check_templates.py` refuses a template that uses the retired column names Argument Score or Evidence Score (the current names are Truth, Importance and Linkage), an em dash, an empty anchor, or an address that looks like an email; a topic template must carry the four magnitude bands Modest, Moderate, Strong and Total and treat engagement as a section, not a continuum. It also refuses a verdict to be typed by an author (a bottom line) and an interest written as what a group needs instead of wants. CI runs it on every change under `templates/`, and `tools/wiki_templates.py --check` refuses a wiki copy that differs from the HTML.

Square-bracketed text is a placeholder for the author to fill; a token with underscores, such as [Truth_Score], is a slot the software fills. A score cell is blank until a real page stands behind it. Each table on the built site carries a form that files a row in it; a form cannot be submitted from a wiki page, so the forms are left out here.

---
> **Builder notes**
>
> ===== ISE EMPIRICAL CLAIM TEMPLATE (2026-12-25, generated) =====
> The template for an empirical claim. What it says: Something is, or was, the case: an event happened, a quantity has a size, a trend ran one way, a person said certain words.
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
>   Heading: the claim, in the form "[Something that can be observed] is (or was) [so]"
>   The kind, what settles it, where its chain ends
>   1. Is it true?
>   2. Once it is used as a reason
>   Where the chain ends
>   Related pages
>   Contribute
>   Version line

AUTHORING RULES (hidden text; leave in place, readers never see this). This page is an empirical claim. 1. Write the heading as one complete proposition in the form shown, naming what it is about, so it can stand alone as a row on any page. 2. Answer each question with a row whose own page argues it; the row's kind is in the Its kind column and its page follows that kind's template. 3. File a cost, a right or a ranking where the template says, never as a reason the claim is false: a true cost is not evidence that a cause does not work. 4. Leave a question with no row in the open list, with one sentence saying what a first row would have to claim. 5. No em dashes, no empty links, no score typed by hand.

*[Home](https://myklob.github.io/ideastockexchange/beliefs/index.html) › [What each kind of claim has to show](https://myklob.github.io/ideastockexchange/beliefs/types.html)*

# [Something that can be observed] is (or was) [so]

Kind: Empirical. The question it answers: Is it so? What it says: Something is, or was, the case: an event happened, a quantity has a size, a trend ran one way, a person said certain words.

Other forms of the same kind: [Quantity] was [amount] in [place, period]; [Person] said [words] on [date].

What settles it: An observation or a record from a named source that someone else can check. The kind of source sets where the page starts; replications move it from there. Where its chain ends: what was observed (a finding, whose kind of source sets where its page starts). What it moves, once argued: the truth score of every page that reads it.

The questions include the critical questions of the argumentation schemes [position to know](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#scheme.position-to-know), [expert opinion](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#scheme.expert-opinion), [sign](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#scheme.sign), [example](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#scheme.example) (Walton, Reed and Macagno, 2008), so a post made against this page means the same thing to a program that reads those names.

---

## 1. Is it true?

A claim page asks this in two halves: Is it logically valid? holds the reasons, and Is it verified? the findings and predictions. A belief page has Argument Trees and an Evidence Ledger for the same. These questions move this page's truth score. An answer that counts against the claim is a reason to disagree, filed where the last column says; one that counts for it is a row on the agree side or a load-bearing component.

| # | Question, and why it is asked | The claim that answers it (fill the brackets) | Its kind | Where it goes, and the post that files it |
|---|---|---|---|---|
| 1 | Who observed or recorded it, and where?<br>A claim no source stands behind starts at 0.50 and stays there, however often it is repeated. | [Producer] reported [finding] in [work, year] | [Empirical](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-empirical-template.html) | Is it verified? on a claim page, the Evidence Ledger on a belief page<br>[`evidence.statistics`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#evidence.statistics) |
| 2 | Does what was counted match the words of the claim?<br>The commonest way a true number ends up supporting a false sentence. | [The measure] counts [something other than the claim names] | [Empirical](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-empirical-template.html) | Reasons to disagree, on this page<br>[`challenge.proxy`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#challenge.proxy) |
| 3 | Do the cases counted stand for all the cases the claim covers?<br>A claim about everyone needs more than the cases that were easy to count. | [The study] counted only [subset] | [Empirical](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-empirical-template.html) | Reasons to disagree, on this page<br>[`challenge.unrepresentative`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#challenge.unrepresentative) |
| 4 | Has anyone else found the same?<br>Replication is what lifts a finding above the start its kind of source gives it, and a failure to replicate is what lowers it. | [Second producer] found [the same / a different] result in [year] | [Empirical](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-empirical-template.html) | Is it verified? on a claim page, the Evidence Ledger on a belief page<br>[`evidence.replication`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#evidence.replication) |
| 5 | Is the figure what the source says?<br>Numbers drift as they are retold. | [Source] gives [figure], not [figure claimed] | [Empirical](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-empirical-template.html) | Reasons to disagree, on this page<br>[`challenge.misquoted`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#challenge.misquoted) |
| 6 | Is it still so?<br>A true figure from before the rules changed can be false of today. | [Finding] predates [the change that matters] | [Empirical](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-empirical-template.html) | Reasons to disagree, on this page<br>[`challenge.outdated`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#challenge.outdated) |
| 7 | Does the source gain from the answer?<br>A stake does not make a finding false. It is a reason to want a second source. | [Producer] [is paid by / gains from] [interested party] | [Empirical](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-empirical-template.html) | Reasons to disagree, on this page<br>[`challenge.funding`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#challenge.funding) |
| 8 | What does each word that matters mean here?<br>Two sides can agree on every number and still disagree, because they are counting different things under one word. | [Term] means [what would be counted] here | [Definitional](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-definitional-template.html) | Definitions, on this page<br>[`meaning.definition`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#meaning.definition) |

## 2. Once It Is Used as a Reason

Every claim can be a row on other pages, and there it is asked three more things. The answers belong to the use, not to the claim, so they live on the row's own pages and the same claim can weigh a great deal under one belief and nothing under another.

| # | Question, and why it is asked | The claim that answers it (fill the brackets) | Its kind | Where it goes, and the post that files it |
|---|---|---|---|---|
| 9 | Does it bear on the claim it is filed under?<br>A true claim that does not bear on the conclusion moves nothing, and a claim filed under the wrong question moves the wrong number. | If [this claim] were true, it would [strengthen / weaken] [the claim above] | [Linkage](https://github.com/myklob/ideastockexchange/blob/master/templates/linkage-evaluation-template.html) | the row's linkage page<br>[`link.relevant`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#link.relevant) |
| 10 | How much does it matter there, and for what?<br>Importance is the most valid interest the row bears on. This is where "important for trust in government" or "important for progress" is said, each as an interest someone has. | [This claim] bears on [what a group of people wants] | [Importance](https://github.com/myklob/ideastockexchange/blob/master/templates/importance-evaluation-template.html) | the row's importance page<br>[`imp.interest`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#imp.interest) |
| 11 | Is it a new point there?<br>A point made three ways should count about once. | [This claim] says something [the other row] does not | [Uniqueness](https://github.com/myklob/ideastockexchange/blob/master/templates/uniqueness-evaluation-template.html) | the row's uniqueness page<br>[`uniq.duplicate`](https://myklob.github.io/ideastockexchange/beliefs/vocab.html#uniq.duplicate) |

## Where the Chain Ends

The questions above are answered by claims of these kinds: [Definitional](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-definitional-template.html), [Empirical](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-empirical-template.html), [Importance](https://github.com/myklob/ideastockexchange/blob/master/templates/importance-evaluation-template.html), [Linkage](https://github.com/myklob/ideastockexchange/blob/master/templates/linkage-evaluation-template.html), [Uniqueness](https://github.com/myklob/ideastockexchange/blob/master/templates/uniqueness-evaluation-template.html). Each follows its own template, whose questions are answered by claims of further kinds, and every chain arrives at an empirical claim, which touches the world through what it cites, or at an interest, which touches people through the mirror test. A chain that reaches neither leaves the truth score at 0.50 forever: argument about argument never touches the world.

## Related Pages

| [What each kind of claim has to show](https://myklob.github.io/ideastockexchange/beliefs/types.html) | Every kind on one page, with the questions each has to answer and how a page's kind is read |
|---|---|
| [What a post can be](https://myklob.github.io/ideastockexchange/beliefs/vocab.html) | Every kind of post, where it is filed and what it can move; the last column above names one for each question |
| [Belief Analysis template](https://github.com/myklob/ideastockexchange/blob/master/templates/belief-analysis-template.html) | The sections every belief and claim page has, in order; this template says which of them a claim of this kind has to fill |
| [The one formula](https://myklob.github.io/ideastockexchange/beliefs/method.html#formula) | What a scored row contributes, and why a row nobody has argued contributes exactly 0 |

---

### Contribute

Answer an open question with a row on either side, using the post the last column names. If a row on a page answers a question this kind does not ask, argue on that row's linkage page that it does not bear on the claim, and file it again where the template says it belongs; nothing is deleted. If a question is missing from this template, propose it in the [repository](https://github.com/myklob/ideastockexchange/issues/new) with a page where it would have caught a mistake.

ISE Empirical Claim template (2026-12-25), generated from claim_types.py · ~Myclob
