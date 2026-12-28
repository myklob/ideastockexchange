# Template: Claim Types Index

> Generated from [`templates/claim-types-index.html`](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-types-index.html) by `tools/wiki_templates.py`. The HTML file is the template; edit it, not this page. CI regenerates this page and refuses a copy that has drifted.

**Kind:** Index template  
**Purpose:** Every kind of claim on one page: the question each answers, what settles it, the kinds of claim its own questions are answered by, and the template for each. Opens with the three questions any claim can be asked (is it true, is its effect good, how much does it matter and for what), each argued on its own page so none can stand in for another, and says how a page's kind is read.  
**Rendered by:** tools/static-site/claim_types.py (writes it, and the published page types.html through render_site.py)  
**Live example:** https://myklob.github.io/ideastockexchange/beliefs/types.html  

**Currency rules.** `tools/check_templates.py` refuses a template that uses the retired column names Argument Score or Evidence Score (the current names are Truth, Importance and Linkage), an em dash, an empty anchor, or an address that looks like an email; a topic template must carry the four magnitude bands Modest, Moderate, Strong and Total and treat engagement as a section, not a continuum. It also refuses a verdict to be typed by an author (a bottom line) and an interest written as what a group needs instead of wants. CI runs it on every change under `templates/`, and `tools/wiki_templates.py --check` refuses a wiki copy that differs from the HTML.

Square-bracketed text is a placeholder for the author to fill; a token with underscores, such as [Truth_Score], is a slot the software fills. A score cell is blank until a real page stands behind it. Each table on the built site carries a form that files a row in it; a form cannot be submitted from a wiki page, so the forms are left out here.

---
> **Builder notes**
>
> ===== ISE CLAIM TYPES INDEX (2026-12-25, generated) =====
> Every kind of claim, the question it answers, what settles it, and the kinds of claim its own
> questions are answered by. Read it as a map of the recursion: a causal claim's questions are
> answered by empirical, causal, comparative and predictive claims; whether its effect is good by a
> value claim; and how much the effect matters by an importance page, which rests on interests.
>
> GENERATED from tools/static-site/claim_types.py, like the template for each kind.
>
> SECTION ORDER:
>   Breadcrumb
>   Heading
>   Three questions, three pages
>   The kinds of claim
>   The pages behind a row
>   How a page's kind is read
>   Version line

AUTHORING RULES (hidden text; leave in place, readers never see this). Pick the kind before writing the page, from what the claim asks, not from the topic. A claim that seems to be two kinds is two claims. Then copy that kind's template and answer its questions with rows.

*[Home](https://myklob.github.io/ideastockexchange/beliefs/index.html)*

# Claim Types: What Each Kind of Claim Has to Show

Every claim answers one of a few questions, and each kind of claim fails in its own fixed ways. The template for a kind is that list of ways, each answered by a claim of a known kind, so building a page from its template builds the pages beneath it too.

## Three Questions, Three Pages

Take “Barring members of Congress and the president from owning or trading individual stocks would reduce the use of public office for private gain.” It is a causal claim, and three different things can be asked of it. Is it true? That is its own page, and only causal questions move it: is the private gain happening, would a ban remove it or move it into a spouse's account, would it be enforced. Is less private gain good, and for whom? That is a value claim, argued once on its own page (“Public office should not be usable for private gain”) and inherited by every claim that produces the same effect. How much does it matter, and for what? Trust in government, transparency, freedom from corruption and progress each enter as an interest someone has, its validity argued on that interest's own page and how far the change bears on it argued on another; where the claim is used as a reason under another belief, the same question is that row's importance page. A claim can be true, bad and trivial at once. Kept on three pages, none of the three can stand in for another.

## The Kinds of Claim

| Kind | The question it answers | What settles it | Its questions are answered by | Template |
|---|---|---|---|---|
| Empirical<br>[Something that can be observed] is (or was) [so] | Is it so? | An observation or a record from a named source that someone else can check. The kind of source sets where the page starts; replications move it from there. | Definitional, Empirical | [claim-empirical-template.html](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-empirical-template.html) |
| Causal<br>[Doing X] would [raise / lower / produce] [Y] | What does it lead to? | A route from cause to effect, plus a comparison with what happens without the cause: a control group, a natural experiment, or a comparable place or time that did not get it. | Causal, Comparative, Definitional, Empirical, Interest, Policy, Predictive, Value | [claim-causal-template.html](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-causal-template.html) |
| Predictive<br>[Observable event] will happen by [date], as [source] reports it | What will happen? | Waiting for the deadline, against a test fixed in advance. Until then reasons forecast it; afterwards the outcome settles it. | Causal, Definitional, Empirical, Linkage | [claim-predictive-template.html](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-predictive-template.html) |
| Comparative<br>[A] is like [B] in [the respect that matters] | How does it compare? | Naming the respect, establishing the facts of each case, and measuring both the same way. | Comparative, Definitional, Empirical | [claim-comparative-template.html](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-comparative-template.html) |
| Definitional<br>[Term] means [meaning] | What counts as what? | Criteria both sides accept before the case is judged, then a check of the case against each one. | Definitional, Empirical, Value | [claim-definitional-template.html](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-definitional-template.html) |
| Value<br>[State of affairs] is good for [whom] | Is it good, and how much does it matter? | The interests it serves and the interests it harms, and whether each interest passes the mirror test: would the side accept the same interest honoured for its opponents, and what happens if everyone pursues it? | Causal, Interest, Value | [claim-value-template.html](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-value-template.html) |
| Policy<br>[Who] should [do what] | What should be done? | What policy debaters call the stock issues: a real problem, a cause the rules already in place will not fix, a remedy that works, side effects worth paying for, and no better way to the same end. | Causal, Comparative, Empirical, Legal, Predictive, Value | [claim-policy-template.html](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-policy-template.html) |
| Legal<br>[Act] is [lawful / required / forbidden] under [law, jurisdiction] | What does the law say? | The text, how courts and agencies have read it, and which jurisdiction governs. | Definitional, Empirical, Legal, Policy | [claim-legal-template.html](https://github.com/myklob/ideastockexchange/blob/master/templates/claim-legal-template.html) |

## The Pages Behind a Row

| Kind | The question it answers | What settles it | Its questions are answered by | Template |
|---|---|---|---|---|
| Linkage<br>If [row] were true, it would [strengthen / weaken] [the claim above] | Does it bear on the claim above it? | Whether the step from the row to the claim holds: the same subject, the claim as stated, a route, the right scope, no missing step, the right side. | Causal, Definitional, Value | [linkage-evaluation-template.html](https://github.com/myklob/ideastockexchange/blob/master/templates/linkage-evaluation-template.html) |
| Importance<br>[Row] matters to [the claim above] because it bears on [what a group wants] | How much does it matter here? | The most valid interest the row bears on, Validity x Linkage, where Validity is argued on the interest's own page and Linkage on a linkage page of its own. | Causal, Empirical, Interest, Predictive, Value | [importance-evaluation-template.html](https://github.com/myklob/ideastockexchange/blob/master/templates/importance-evaluation-template.html) |
| Uniqueness<br>[Row] says something [other row] does not | Is it a new point? | Whether two rows rest on the same evidence, the same cause or the same route to the conclusion. | Causal, Comparative, Definitional | [uniqueness-evaluation-template.html](https://github.com/myklob/ideastockexchange/blob/master/templates/uniqueness-evaluation-template.html) |
| Interest<br>[Group] wants [what] | Who wants what, and should it be honoured? | Two questions that never borrow from each other: whether the interest is really why a side holds its position, settled by its record, and whether it should be honoured, settled by the mirror test. | Empirical, Interest, Value | [interest-validity-debate-template.html](https://github.com/myklob/ideastockexchange/blob/master/templates/interest-validity-debate-template.html) |

## How a Page's Kind Is Read

In this order: the Type typed on a component row that uses the page (Empirical, Causal, Definitional, Legal; Normative is narrowed by wording to policy, definitional or value); then how it is used (a prediction row is predictive, an evidence row empirical, a law row legal, a cost or benefit causal); otherwise its wording, by a short list of phrases, listed under [How a page's kind is read](https://myklob.github.io/ideastockexchange/beliefs/types.html#reading) on the published page with the words each one read. The kind moves no score.

ISE Claim Types index (2026-12-25), generated from claim_types.py and published as [What each kind of claim has to show](https://myklob.github.io/ideastockexchange/beliefs/types.html) · ~Myclob
