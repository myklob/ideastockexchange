# Template: Product Comparison

> Generated from [`templates/product-comparison-template.html`](https://github.com/myklob/ideastockexchange/blob/master/templates/product-comparison-template.html) by `tools/wiki_templates.py`. The HTML file is the template; edit it, not this page. CI regenerates this page and refuses a copy that has drifted.

**Kind:** Page template  
**Purpose:** "[Product A] is a better choice than [Product B] for [Use]": agreeing is choosing A and disagreeing is choosing B, so one page holds the case for both, side by side on the category page's criteria.  
**Rendered by:** not built yet; tools/static-site/tasks.csv has the plan  

**Currency rules.** `tools/check_templates.py` refuses a template that uses the retired column names Argument Score or Evidence Score (the current names are Truth, Importance and Linkage), an em dash, an empty anchor, or an address that looks like an email; a topic template must carry the four magnitude bands Modest, Moderate, Strong and Total and treat engagement as a section, not a continuum. It also refuses a verdict to be typed by an author (a bottom line) and an interest written as what a group needs instead of wants. CI runs it on every change under `templates/`, and `tools/wiki_templates.py --check` refuses a wiki copy that differs from the HTML.

Square-bracketed text is a placeholder for the author to fill; a token with underscores, such as [Truth_Score], is a slot the software fills. A score cell is blank until a real page stands behind it. Each table on the built site carries a form that files a row in it; a form cannot be submitted from a wiki page, so the forms are left out here.

---
> **Builder notes**
>
> ===== ISE PRODUCT COMPARISON TEMPLATE (December 2026) =====
> "[Product A] is a better choice than [Product B] for [Use]": two products, one use. Agreeing is choosing A and
> disagreeing is choosing B, so one page holds the case for both.
>
> The belief page is the parent of this template: the claim in the title is a belief, its reasons are claims with pages
> of their own, and its Score is counted by the rule every belief's Score is counted by (docs/BELIEF_PAGE_RULES.md). Product pages add no scoring rule. Square-bracketed text is a placeholder.
>
> RULES EVERY PRODUCT PAGE FOLLOWS (the category, comparison and product templates carry the same list)
>
> What the page may say
>   1. The title names a use. "Best" on its own cannot be argued: best at what, for whom, at what price.
>   2. Criteria come before products. Say what the use demands, how each demand is measured and what reading is good
>      enough before any product is entered. The criteria are the same for every product compared for that use.
>   3. No sentence is written for one page: no verdict, bottom line, summary or commentary. What rises to the top does so
>      on its score. A cell marked (from the tables), and every table whose caption says the software
>      fills it, is never filled by hand.
>   4. Everything for the claim is on the left and everything against it on the right.
>   5. A score, a cell or a [ ] on the line under an entry, is blank until the entries behind it exist. A part with nothing filed is left off the built page.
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
>      (ftc.gov, Endorsement Guides: What People Are Asking; 16 CFR 255.5, Example 11, is
>      the guide on commission links, and it interprets section 5 of the FTC Act). Leave the line off a page with no
>      paid link.
>  10. The site never calls itself independent of the sellers while it earns from them (compare 16 CFR 465.6).
>  11. Amazon's program, read 2026-12-25: the site states "As an Amazon Associate I earn from qualifying purchases."; its
>      customer reviews and star ratings may not be shown without its own data service; its prices may be shown only when
>      Amazon serves them, and beside other sellers' prices must include its lowest new price and, if Amazon gives it, its
>      lowest used price; and an account cannot offer price tracking. So a price typed here comes from the maker or a
>      seller that allows it, with the day it was read, and never from Amazon. Read each program's terms again before
>      joining it.
>  12. No paid link is added until the owner has joined the program it belongs to. A link that pays nothing needs none.
>
> SECTION ORDER
>   Title and paid-link line, Argument Trees, Evidence Ledger, Side by Side, Who Should Buy Each, What the Price Difference Buys,
>   Cost Over the Years You Own It, Warranty, What Would Change the Answer, Recalls and Safety, Who Tested It, Where to Buy,
>   Other Comparisons, What This Page Needs, Contribute
>
> One pair has one page. "B is better than A" is this page's Reasons to Disagree and never a second page. Which product is
> named first decides nothing: it is the one first in the alphabet, so the order cannot be sold or argued about.

Home (`/`) › [Product Category] › The best [Product Type] for [Use]

# [Product A] is a better choice than [Product B] for [Use] Score [Score]

[Product A, linked to its page]: [Maker, model number and year] · [Product B, linked to its page]: [Maker, model number and year] · A Score above zero favors [Product A] and below zero favors [Product B] · Readings last checked [Date]

We earn a commission when you buy through a link marked (paid link). No score reads which links pay. [The exact sentence each program requires]

## Argument Trees

### Reasons to Agree

| Reason |
|---|
| [[Product A] does [criterion] better than [Product B], with both readings]<br>Truth [ ] · Argument score [ ] · Linkage [ ] · Importance [ ] · Uniqueness [ ] · Total score [ ] |
| [[Product A] costs less over [N] years than [Product B], with both figures]<br>Truth [ ] · Argument score [ ] · Linkage [ ] · Importance [ ] · Uniqueness [ ] · Total score [ ] |

### Reasons to Disagree

| Reason |
|---|
| [[Product B] does [criterion] better than [Product A], with both readings]<br>Truth [ ] · Argument score [ ] · Linkage [ ] · Importance [ ] · Uniqueness [ ] · Total score [ ] |
| [[Product B] fails less often than [Product A], with both rates]<br>Truth [ ] · Argument score [ ] · Linkage [ ] · Importance [ ] · Uniqueness [ ] · Total score [ ] |

Each reason is a claim with its own page. Total score = (Truth + Argument score) × Linkage × Importance × Uniqueness.

## Evidence Ledger

### Supporting

| Finding |
|---|
| [What was measured, by whom, with the figure and the day]<br>Truth [ ] · Argument score [ ] · Linkage [ ] · Importance [ ] · Uniqueness [ ] · Strength [ ] · Total score [ ] |

### Weakening

| Finding |
|---|
| [What was measured, by whom, with the figure and the day]<br>Truth [ ] · Argument score [ ] · Linkage [ ] · Importance [ ] · Uniqueness [ ] · Strength [ ] · Total score [ ] |

A finding is counted as a reason is, then multiplied by 1 + Strength. The page's Score is everything on the left less everything on the right, findings and predictions included.

## Side by Side

| Criterion | Required or preferred | Good enough at | [Product A] | [Product B] | Better on this | Importance |
|---|---|---|---|---|---|---|
| [Criterion from the category page] | Required | [Reading] | [Reading, unit] [source, day read] | [Reading, unit] (not good enough) [source, day read] | [A / B / same] (from the tables) |   |
| [Criterion] | Preferred | [Reading] | [Reading, unit] [source, day read] |   |   |   |

Required criteria first, then by importance. The criteria are the ones on the page for this use, so neither product gets a yardstick of its own.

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

Price difference: [$X] on [Date] (from the tables).

## Cost Over the Years You Own It

| Cost | [Product A] | [Product B] | Source |
|---|---|---|---|
| Price | [$X, Date] | [$X, Date] | [Source] |
| Supplies and energy | [$X per year] | [$X per year] | [Source] |
| Subscriptions and required extras | [$X per year] | [$X per year] | [Source] |
| Repairs | [$X] | [$X] | [Source] |
| Resale value (subtracted) | [$X] | [$X] | [Source] |
| Total over [N] years | [$X] (from the tables) | [$X] (from the tables) |   |

Total = price + [N] × yearly costs + repairs − resale value. Years of ownership ([N]) and use ([hours, miles or loads per year]) are the ones on the page for this use. Blank until every cell above it is filled.

## Warranty

| Product | Covers | For how long | Does not cover |
|---|---|---|---|
| [Product] | [Parts, labor, battery, linked to the maker's terms] | [Years] | [What it leaves out] |

## What Would Change the Answer

| Input | Truth | Confidence | If false | If true | Move | If settled | What it does here |
|---|---|---|---|---|---|---|---|
| [A claim beneath this page, linked] |   |   |   |   |   |   |   |

Largest move first. Filled by the software from the claims beneath this page.

## Recalls and Safety

| Product | Recall, warning or certification | Issued by | Date | What it requires |
|---|---|---|---|---|
| [Product] | [Recall number, warning or certification mark, linked] | [Agency or certifier] | [Date] | [Stop use, repair, refund; or the standard met] |

## Who Tested It

| Tester | What was tested | How | Who paid for the product and the test | Media truth score |
|---|---|---|---|---|
| [Laboratory, publication or owner survey, its report linked] | [Both products, or which one] | [Method, sample size, length of use] | [Bought at retail / supplied by the maker / not stated] |   |
| [Maker] | [Both products, or which one] | [Method, or not stated] | [The maker] |   |

## Where to Buy

| Product | Seller | Price, new, with shipping | Day read | Returns | Does the link pay this site? |
|---|---|---|---|---|---|
| [Product] | [Seller, linked] (paid link) | [$X] | [Date] | [Days, and who pays to send it back] | Yes |
| [Product] | [Seller, linked] | [$X] | [Date] | [Days, and who pays to send it back] | No |

Grouped by product, lowest price first; a seller whose price is not shown comes last, by name. A used or refurbished one says so. Sellers that pay nothing are listed too.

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

Add a reading, a reason or a cost, or argue with one that is here. A product is added on the page for this use. [GitHub](https://github.com/myklob/ideastockexchange)
