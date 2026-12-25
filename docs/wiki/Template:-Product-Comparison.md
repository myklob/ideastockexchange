# Template: Product Comparison

> Generated from [`templates/product-comparison-template.html`](https://github.com/myklob/ideastockexchange/blob/master/templates/product-comparison-template.html) by `tools/wiki_templates.py`. The HTML file is the template; edit it, not this page. CI regenerates this page and refuses a copy that has drifted.

**Kind:** Page template  
**Purpose:** "[Product A] is a better choice than [Product B] for [Use]": agreeing is choosing A and disagreeing is choosing B, so one page holds the case for both, side by side on the category page's criteria.  
**Rendered by:** not built yet; tools/static-site/tasks.csv has the plan  

**Currency rules.** `tools/check_templates.py` refuses a template that uses the retired column names Argument Score or Evidence Score (the current names are Truth, Importance and Linkage), an em dash, an empty anchor, or an address that looks like an email; a topic template must carry the four magnitude bands Modest, Moderate, Strong and Total and treat engagement as a section, not a continuum. CI runs it on every change under `templates/`, and `tools/wiki_templates.py --check` refuses a wiki copy that differs from the HTML.

Square-bracketed text is a placeholder for the author to fill; a token with underscores, such as [Truth_Score], is a slot the software fills. A score cell is blank until a real page stands behind it. Each table on the built site carries a form that files a row in it; a form cannot be submitted from a wiki page, so the forms are left out here.

---
> **Builder notes**
>
> ===== ISE PRODUCT COMPARISON TEMPLATE (December 2026) =====
> "[Product A] is a better choice than [Product B] for [Use]": two products, one use. Agreeing is choosing A and
> disagreeing is choosing B, so one page holds the case for both.
>
> The belief page is the parent of all three product templates: the claim in the title is a belief, its reasons are
> claims with pages of their own, and its Score is counted by the rule every belief's Score is counted by
> (docs/BELIEF_PAGE_RULES.md). Product pages add no scoring rule. Square-bracketed text is a placeholder.
>
> RULES EVERY PRODUCT PAGE FOLLOWS (the category, comparison and product templates carry the same list)
>
> What the page may say
>   1. The title names a use. "Best" on its own cannot be argued: best at what, for whom, at what price.
>   2. Criteria come before products. Say what the use demands, how each demand is measured and what reading is good
>      enough before any product is entered. The criteria are the same for every product compared for that use.
>   3. No sentence is written for one page: no verdict, bottom line, summary or commentary. What rises to the top does so
>      on its score. A cell marked (from the tables) is filled by the software and never by hand.
>   4. Everything for the claim is on the left and everything against it on the right.
>   5. A score cell is blank until the entries behind it exist. A part with nothing filed is left off the built page.
>   6. A reading names its unit, its source and the day it was read. A maker's own figure is marked as the maker's. A
>      missing reading is left blank and counted as missing, never estimated.
>   7. Say who tested it. This site tests nothing, so no sentence may read as if it had, and no review is invented or
>      signed by someone who did not use the product (16 CFR 465.2 bars a review that misrepresents the reviewer's
>      experience with the product).
>
> Money
>   8. No score, ranking, card or order reads whether a product pays. A product that pays nothing is listed, ranked and
>      linked on the same terms, and each seller row says whether its link pays.
>   9. The paid-link line sits above the first link that pays, in plain sight, and the words (paid link) stand right
>      beside every link that pays. The Federal Trade Commission's staff guidance says "Paid link" right next to a link
>      should be adequate, that "affiliate link" may not be understood, and that a "buy now" button would not be adequate
>      (ftc.gov, Endorsement Guides: What People Are Asking; 16 CFR 255.5 is the rule). Leave the line off a page with no
>      paid link.
>  10. The site never calls itself independent of the sellers while it earns from them (compare 16 CFR 465.6).
>  11. Amazon's program, read 2026-12-25: the site states "As an Amazon Associate I earn from qualifying purchases."; its
>      customer reviews and star ratings may not be shown without its own data service; its prices may be shown only when
>      Amazon serves them; and an account cannot offer price tracking. So a price typed here comes from the maker or a
>      seller that allows it, with the day it was read, and never from Amazon. Read each program's terms again before
>      joining it.
>  12. No link is added until the owner has joined the program it belongs to.
>
> SECTION ORDER
>   Title and paid-link line, Reasons, Side by Side, Who Should Buy Each, What the Price Difference Buys,
>   Cost Over the Years You Own It, What Would Change the Answer, Recalls and Safety, Who Tested It, Where to Buy,
>   Other Comparisons, What This Page Needs, Contribute
>
> One pair has one page. "B is better than A" is this page's Reasons to Disagree and never a second page. Which product is
> named first decides nothing: it is the one first in the alphabet, so the order cannot be sold or argued about.

Home (`/`) › [Product Category] › The best [Product Type] for [Use]

# [Product A] is a better choice than [Product B] for [Use] Score [Score]

A Score above zero favors [Product A] and below zero favors [Product B] · Readings last checked [Date]

We earn a commission when you buy through a link marked (paid link). No score reads which links pay. [The exact sentence each program requires]

## Reasons

### Reasons to Agree

| Reason | Truth | Argument score | Linkage | Importance | Uniqueness | Total score |
|---|---|---|---|---|---|---|
| [[Product A] does [criterion] better than [Product B], with both readings] |   |   |   |   |   |   |
| [[Product A] costs less over [N] years than [Product B], with both figures] |   |   |   |   |   |   |

### Reasons to Disagree

| Reason | Truth | Argument score | Linkage | Importance | Uniqueness | Total score |
|---|---|---|---|---|---|---|
| [[Product B] does [criterion] better than [Product A], with both readings] |   |   |   |   |   |   |
| [[Product B] fails less often than [Product A], with both rates] |   |   |   |   |   |   |

Each reason is a claim with its own page. Total score = (Truth + Argument score) × Linkage × Importance × Uniqueness; the page's Score is the left total less the right.

## Side by Side

| Criterion | Good enough at | [Product A] | [Product B] | Better on this | Importance |
|---|---|---|---|---|---|
| [Criterion from the category page] | [Reading] | [Reading, unit] [source] | [Reading, unit] [source] | [A / B / same] |   |
| [Criterion] | [Reading] | [Reading, unit] [source] |   | [blank until both are filed] |   |

Most important first. The criteria are the ones on the page for this use, so neither product gets a yardstick of its own.

## Who Should Buy Each

### Buy [Product A] if

| Need, and the reading that decides it | Truth |
|---|---|
| [A need this product meets and the other does not] |   |

### Buy [Product B] if

| Need, and the reading that decides it | Truth |
|---|---|
| [A need this product meets and the other does not] |   |

## What the Price Difference Buys

| The dearer one adds | Reading on each | Who needs it | Truth |
|---|---|---|---|
| [Feature or performance] | [A: reading; B: reading] | [The use that needs it] |   |

Price difference: [$X] on [Date].

## Cost Over the Years You Own It

| Cost | [Product A] | [Product B] | Source |
|---|---|---|---|
| Price | [$X, Date] | [$X, Date] | [Source] |
| Supplies and energy | [$X per year] | [$X per year] | [Source] |
| Repairs | [$X] | [$X] | [Source] |
| Resale value | [$X] | [$X] | [Source] |
| Total over [N] years | [from the column] | [from the column] |   |

A total is blank until every cell above it is filled.

## What Would Change the Answer

| Input | Now | The Score would change sides at |
|---|---|---|
| [Criterion] | [Reading] | [Reading] |
| [Price] | [$X] | [$Y] |

Filled by the software from the tables above.

## Recalls and Safety

| Product | Recall, warning or certification | Issued by | Date | What it requires |
|---|---|---|---|---|
| [Product] | [Recall number, warning or certification mark, linked] | [Agency or certifier] | [Date] | [Stop use, repair, refund; or the standard met] |

## Who Tested It

| Tester | What was tested | How | Who paid for the product and the test | Truth |
|---|---|---|---|---|
| [Laboratory, publication or owner survey, linked] | [Both products, or which one] | [Method, sample size, length of use] | [Bought at retail / supplied by the maker / not stated] |   |
| [Maker] | [Both products, or which one] | [Method, or not stated] | [The maker] |   |

## Where to Buy

| Product | Seller | Price | Day read | Does the link pay this site? |
|---|---|---|---|---|
| [Product] | [Seller, linked] (paid link) | [$X] | [Date] | Yes |
| [Product] | [Seller, linked] | [$X] | [Date] | No |

Lowest price first. Sellers that pay nothing are listed too.

## Other Comparisons

| Comparison | Score |
|---|---|
| [[Product A] is a better choice than [Product C] for [Use], linked] |   |
| [[Product B] is a better choice than [Product C] for [Use], linked] |   |

## What This Page Needs

| Missing | Where it goes |
|---|---|
| [The most important criterion with a blank reading] | [Section, linked to its form] |
| [A reason nobody has argued the other side of] | [Section, linked to its form] |

Filled by the software from the tables above.

## Contribute

Add a product, a reading, a reason or a cost, or argue with one that is here. [GitHub](https://github.com/myklob/ideastockexchange)
