# Template: Product Review

> Generated from [`templates/product-review-template.html`](https://github.com/myklob/ideastockexchange/blob/master/templates/product-review-template.html) by `tools/wiki_templates.py`. The HTML file is the template; edit it, not this page. CI regenerates this page and refuses a copy that has drifted.

**Kind:** Page template  
**Purpose:** "[Product] is the best [Product Type] for [Use]": one product judged on the criteria its category page sets, with its reasons, readings, costs, alternatives and what it ties a buyer to.  
**Rendered by:** not built yet on the published site; the unpublished app's src/app/product-reviews/[slug] renders the July 2026 form  

**Currency rules.** `tools/check_templates.py` refuses a template that uses the retired column names Argument Score or Evidence Score (the current names are Truth, Importance and Linkage), an em dash, an empty anchor, or an address that looks like an email; a topic template must carry the four magnitude bands Modest, Moderate, Strong and Total and treat engagement as a section, not a continuum. CI runs it on every change under `templates/`, and `tools/wiki_templates.py --check` refuses a wiki copy that differs from the HTML.

Square-bracketed text is a placeholder for the author to fill; a token with underscores, such as [Truth_Score], is a slot the software fills. A score cell is blank until a real page stands behind it. Each table on the built site carries a form that files a row in it; a form cannot be submitted from a wiki page, so the forms are left out here.

---
> **Builder notes**
>
> ===== ISE PRODUCT TEMPLATE (December 2026) =====
> "[Product] is the best [Product Type] for [Use]": one product judged on the criteria its category page sets.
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
>   Title and paid-link line, Reasons, Readings Against the Criteria, Who Should Buy It, Alternatives, Cost Over the
>   Years You Own It, What It Gives Up, What It Ties You To, What Would Change the Answer, Interests Behind the
>   Recommendations, Assumptions, Recalls and Safety, Who Tested It, Media Resources, Where to Buy, What This Page Needs,
>   Contribute
>
> A product recommended for two uses has two pages, because it is judged on two sets of criteria.
> The unpublished app's page (src/app/product-reviews/[slug]/page.tsx) still renders the July 2026 form of this template,
> with a typed bottom line and a scorecard this form has dropped. Bring it to this form before it is ever published.

Home (`/`) › [Product Category] › The best [Product Type] for [Use]

# [Product] is the best [Product Type] for [Use] Score [Score]

Maker: [Maker] · Model: [Model number and year] · Sold since [Date] · Readings last checked [Date]

We earn a commission when you buy through a link marked (paid link). No score reads which links pay. [The exact sentence each program requires]

## Reasons

### Reasons to Agree

| Reason | Truth | Argument score | Linkage | Importance | Uniqueness | Total score |
|---|---|---|---|---|---|---|
| [Product] reads [figure] on [criterion], where the use needs [figure] |   |   |   |   |   |   |
| [[Product] costs less over [N] years than [named rival], with both figures] |   |   |   |   |   |   |

### Reasons to Disagree

| Reason | Truth | Argument score | Linkage | Importance | Uniqueness | Total score |
|---|---|---|---|---|---|---|
| [Product] reads [figure] on [criterion], where [named rival] reads [figure] |   |   |   |   |   |   |
| [[Product] needs repair within [N] years in [share] of cases] |   |   |   |   |   |   |

Each reason is a claim with its own page. Total score = (Truth + Argument score) × Linkage × Importance × Uniqueness; the page's Score is the left total less the right.

## Readings Against the Criteria

| Criterion | Good enough at | [Product] | Best rival | Meets it | Importance |
|---|---|---|---|---|---|
| [Criterion from the category page] | [Reading] | [Reading, unit] [source] | [Rival: reading, unit] [source] | [Yes / No] |   |
| [Criterion] | [Reading] |   | [Rival: reading, unit] [source] | [blank until filed] |   |

Most important first. The criteria are set on the page for this use and are the same for every product on it.

## Who Should Buy It

### Good for

| Need, and the reading that decides it | Truth |
|---|---|
| [A need it meets] |   |

### Not good for

| Need, and the reading that decides it | Truth |
|---|---|
| [A need it does not meet, and what to buy instead] |   |

## Alternatives

| Alternative | Price against this one | What it does better | What it does worse | Score |
|---|---|---|---|---|
| [Product, linked to the page comparing the two] | [$X more or less] | [Criterion, both readings] | [Criterion, both readings] |   |
| [Repairing, renting, borrowing or buying used] | [$X less] | [What it saves] | [What it lacks] |   |

## Cost Over the Years You Own It

| Cost | Amount | When | Source |
|---|---|---|---|
| Price | [$X, Date] | At the start | [Source] |
| Supplies and energy | [$X per year] | Every year | [Source] |
| Repairs | [$X] | [Year] | [Source] |
| Resale value | [$X] | At the end | [Source] |
| Total over [N] years | [from the rows] |   |   |

The total is blank until every cell above it is filled.

## What It Gives Up

|   | Built to do | Gives up | Truth |
|---|---|---|---|
| What the maker says | [The strength it advertises] | [The drawback it admits] |   |
| What the readings show | [The criterion it leads on] | [The criterion it trails on] |   |

## What It Ties You To

| Item | Needed | Cost to buy | Cost to leave |
|---|---|---|---|
| [Subscription, battery system, cartridge, app or account] | [Before / after / to keep it working] | [$X] | [$X or what stops working] |

## What Would Change the Answer

| Input | Now | The Score would change sides at |
|---|---|---|
| [Criterion] | [Reading] | [Reading] |
| [Price] | [$X] | [$Y] |

Filled by the software from the tables above.

## Interests Behind the Recommendations

### Those who recommend it

| Who, and what they gain | Truth |
|---|---|
| [Reviewer, seller or owner group, and what they earn or optimize for, with a source] |   |

### Those who recommend something else

| Who, and what they gain | Truth |
|---|---|
| [Reviewer, seller or owner group, and what they earn or optimize for, with a source] |   |

This site is listed here whenever the page carries a paid link.

## Assumptions

### Required to Accept This Belief

| Assumption | Truth |
|---|---|
| [What a buyer has to care about most] |   |

### Required to Reject This Belief

| Assumption | Truth |
|---|---|
| [What a buyer has to care about most] |   |

## Recalls and Safety

| Recall, warning or certification | Issued by | Date | What it requires |
|---|---|---|---|
| [Recall number, warning or certification mark, linked] | [Agency or certifier] | [Date] | [Stop use, repair, refund; or the standard met] |

## Who Tested It

| Tester | What was tested | How | Who paid for the product and the test | Truth |
|---|---|---|---|---|
| [Laboratory, publication or owner survey, linked] | [Criteria covered] | [Method, sample size, length of use] | [Bought at retail / supplied by the maker / not stated] |   |
| [Maker] | [Criteria covered] | [Method, or not stated] | [The maker] |   |

## Media Resources

### Supporting

| Review (author, year), and what kind | Media truth score |
|---|---|
| [Video, article or long-term report, linked] |   |

### Weakening

| Review (author, year), and what kind | Media truth score |
|---|---|
| [Video, article or long-term report, linked] |   |

## Where to Buy

| Seller | Price | Day read | Does the link pay this site? |
|---|---|---|---|
| [Seller, linked] (paid link) | [$X] | [Date] | Yes |
| [Seller, linked] | [$X] | [Date] | No |

Lowest price first. Sellers that pay nothing are listed too.

## What This Page Needs

| Missing | Where it goes |
|---|---|
| [The most important criterion with a blank reading] | [Section, linked to its form] |
| [A reason nobody has argued the other side of] | [Section, linked to its form] |

Filled by the software from the tables above.

## Contribute

Add a product, a reading, a reason or a cost, or argue with one that is here. [GitHub](https://github.com/myklob/ideastockexchange)
