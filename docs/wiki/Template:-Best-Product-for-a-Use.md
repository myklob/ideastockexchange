# Template: Best Product for a Use

> Generated from [`templates/product-category-template.html`](https://github.com/myklob/ideastockexchange/blob/master/templates/product-category-template.html) by `tools/wiki_templates.py`. The HTML file is the template; edit it, not this page. CI regenerates this page and refuses a copy that has drifted.

**Kind:** Page template  
**Purpose:** "The best [Product Type] for [Use]": every product compared for one use on one set of criteria fixed before any product is entered, with readings, cost over the years, which one for which need, and ways to do without one. Holds the rules on paid links all product pages follow.  
**Rendered by:** not built yet; tools/static-site/tasks.csv has the plan  

**Currency rules.** `tools/check_templates.py` refuses a template that uses the retired column names Argument Score or Evidence Score (the current names are Truth, Importance and Linkage), an em dash, an empty anchor, or an address that looks like an email; a topic template must carry the four magnitude bands Modest, Moderate, Strong and Total and treat engagement as a section, not a continuum. CI runs it on every change under `templates/`, and `tools/wiki_templates.py --check` refuses a wiki copy that differs from the HTML.

Square-bracketed text is a placeholder for the author to fill; a token with underscores, such as [Truth_Score], is a slot the software fills. A score cell is blank until a real page stands behind it. Each table on the built site carries a form that files a row in it; a form cannot be submitted from a wiki page, so the forms are left out here.

---
> **Builder notes**
>
> ===== ISE BEST PRODUCT FOR A USE TEMPLATE (December 2026) =====
> "The best [Product Type] for [Use]": every product compared for one use, on one set of criteria. The page a shopper
> looks for first; it links to a product page for each entry and a comparison page for each close pair.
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
>   Title and paid-link line, Products Compared, What [Use] Requires, Readings, Which One for Which Need,
>   Cost Over the Years You Own It, Ways to Do Without One, Reasons People Buy the Wrong One, Recalls and Safety,
>   Who Tested It, Where to Buy, What This Page Needs, Contribute
>
> Products Compared is ordered by the Score of the claim "[Product] is the best [Product Type] for [Use]", highest first.
> Readings Filed stands beside it because a Score counts every reason filed: a product few people have looked into can sit
> low for want of entries and not for want of merit, and a reader has to be able to see which.

Home (`/`) › [Product Category]

# The best [Product Type] for [Use]

Readings last checked [Date] · Products left out, with the reason for each: [Product: discontinued / not sold in the country / fails a required criterion]

We earn a commission when you buy through a link marked (paid link). No score reads which links pay. [The exact sentence each program requires]

## Products Compared

| Product | Score | Price and day read | Readings filed | Required criteria met |
|---|---|---|---|---|
| [Product, linked to its page] |   | [$X, Date] | [n of N] | [All / names the one it fails] |
| [Product, linked to its page] |   | [$X, Date] | [n of N] | [All / names the one it fails] |

Highest Score first. A product that fails a required criterion is listed last whatever its Score.

## What [Use] Requires

| Criterion | How it is measured | Good enough at | Required or preferred | Importance |
|---|---|---|---|---|
| [What the use demands, in plain words] | [Test method, rating or unit] | [Reading, with the reason for that line] | Required |   |
| [What makes one better than another once the required ones are met] | [Test method, rating or unit] | [Reading] | Preferred |   |

Each criterion is a claim that can be argued, and so is where its line is drawn.

## Readings

| Criterion | [Product A] | [Product B] | [Product C] |
|---|---|---|---|
| [Criterion] | [Reading, unit] [source] | [Reading, unit] [source] | [Reading, unit] (maker's own figure) [source] |
| [Criterion] | [Reading, unit] [source] |   | [Reading, unit] [source] |

A blank cell is a reading nobody has filed. Readings in one row come from the same test method, or the cell says which method was used.

## Which One for Which Need

| If you need | Buy | Because | Truth |
|---|---|---|---|
| [The need: a budget, a place, a frequency of use] | [Product, linked] | [The reading that decides it] |   |
| [A different need] | [A different product, linked] | [The reading that decides it] |   |

Each line is a claim with its own page.

## Cost Over the Years You Own It

| Product | Price | Supplies and energy | Repairs | Resale value | Total over [N] years |
|---|---|---|---|---|---|
| [Product] | [$X] | [$X per year] [source] | [$X] [source] | [$X] [source] | [from the row] |
| [Product] | [$X] | [$X per year] [source] |   | [$X] [source] | [blank until every cell is filled] |

Lowest total first. Years of ownership: [N], from [source]. Use assumed: [hours, miles or loads per year].

## Ways to Do Without One

### Reasons to buy one

| Reason | Truth |
|---|---|
| [What it does that repairing, renting, borrowing or buying used does not] |   |

### Reasons not to buy one

| Reason | Truth |
|---|---|
| [What repairing, renting, borrowing or buying used does as well, and its cost] |   |

## Reasons People Buy the Wrong One

### Paying for more than the use needs

| Reason | Truth |
|---|---|
| [A complete claim, such as "Buyers of [Product Type] pay for a [feature] that [share] of them never use"] |   |

### Paying for less than the use needs

| Reason | Truth |
|---|---|
| [A complete claim, such as "Buyers of [Product Type] compare sticker prices and leave out the cost of [consumable]"] |   |

## Recalls and Safety

| Product | Recall, warning or certification | Issued by | Date | What it requires |
|---|---|---|---|---|
| [Product] | [Recall number, warning or certification mark, linked] | [Agency or certifier] | [Date] | [Stop use, repair, refund; or the standard met] |

## Who Tested It

| Tester | What was tested | How | Who paid for the product and the test | Truth |
|---|---|---|---|---|
| [Laboratory, publication or owner survey, linked] | [Products and criteria covered] | [Method, sample size, length of use] | [Bought at retail / supplied by the maker / not stated] |   |
| [Maker] | [Products and criteria covered] | [Method, or not stated] | [The maker] |   |

## Where to Buy

| Product | Seller | Price | Day read | Does the link pay this site? |
|---|---|---|---|---|
| [Product] | [Seller, linked] (paid link) | [$X] | [Date] | Yes |
| [Product] | [Seller, linked] | [$X] | [Date] | No |

Lowest price first. Sellers that pay nothing are listed too.

## What This Page Needs

| Missing | Where it goes |
|---|---|
| [The most important criterion with a blank reading] | [Section, linked to its form] |
| [A reason nobody has argued the other side of] | [Section, linked to its form] |

Filled by the software from the tables above.

## Contribute

Add a product, a reading, a reason or a cost, or argue with one that is here. [GitHub](https://github.com/myklob/ideastockexchange)
