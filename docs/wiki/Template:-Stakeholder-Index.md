# Template: Stakeholder Index

> Generated from [`templates/stakeholder-index.html`](https://github.com/myklob/ideastockexchange/blob/master/templates/stakeholder-index.html) by `tools/wiki_templates.py`. The HTML file is the template; edit it, not this page. CI regenerates this page and refuses a copy that has drifted.

**Kind:** Index template  
**Purpose:** Who has a stake, across the site: the three scores every need carries, the groups, shared needs, the primary conflict pair on each belief, and the rule that power never counts.  
**Rendered by:** tools/static-site/render_site.py (the interests page)  

**Currency rules.** `tools/check_templates.py` refuses a template that uses the retired column names Argument Score or Evidence Score (the current names are Truth, Importance and Linkage), an em dash, an empty anchor, or an address that looks like an email; a topic template must carry the four magnitude bands Modest, Moderate, Strong and Total and treat engagement as a section, not a continuum. It also refuses a verdict to be typed by an author (a bottom line) and an interest written as what a group needs instead of wants. CI runs it on every change under `templates/`, and `tools/wiki_templates.py --check` refuses a wiki copy that differs from the HTML.

Square-bracketed text is a placeholder for the author to fill; a token with underscores, such as [Truth_Score], is a slot the software fills. A score cell is blank until a real page stands behind it. Each table on the built site carries a form that files a row in it; a form cannot be submitted from a wiki page, so the forms are left out here.

---
> **Builder notes**
>
> ===== ISE WHO HAS A STAKE INDEX TEMPLATE (2026-12-28, GitHub form) =====
> One page per site: every group of people with a stake in the beliefs here,
> each with its interests, and the shared interests and conflict pairs they
> produce across the site. The file keeps its old name so links do not break;
> the word "stakeholder" does not appear on the page a reader sees. The
> published site builds this page as interests.html and ranks it the way
> lists.html#stake describes: groups by how many beliefs list one of their
> interests, then by how many interests they have; under each group, interests
> by how valid each is argued to be on its own page.
>
> What a group wants is an interest and never a need, since 2026-12-28 (the
> owner: "Just because a group is motivated by specific interests doesn't mean
> they are 'needs'").
>
> Brought to the site's names on 2026-12-19, when groups got pages of their
> own: Linkage Accuracy is Drives, Interest Validity is Validity, and the
> product (Drive) is Interest score, all 0 to 1, as on belief pages. The tables
> show what the built list shows (interest, value, Validity, where it is
> listed); a group with a page of its own links it from its heading.
>
> Brought to the Interest Scoring Methodology (owner's page, 2026-10-03).
> Retired by that methodology, and gone from this template: the Power column
> and the Primary Power Lever column (power never sets a score and never
> ranks a group); the Representation Confidence score (how well the record
> speaks for a group is a note on its profile, not a number); the grouping
> of the directory by kind of entity (Government, Populations, NGO,
> International) with a count chip for each (a group is read off its interests
> and ranked by its stake, and its kind is a label); and the clickable rows
> pointing at /stk/[id], a route that never existed.
>
> The authoring rules readers never see are in the hidden paragraph at the
> top of the markup. Links point at this site's own routes; a page that has
> no route yet is named in plain text.
>
> SECTION ORDER:
>   Breadcrumb
>   What this page is
>   The three scores every interest carries
>   The groups (ranked by beliefs with a stake, then by interests)
>   Shared interests across the site (at or above the Resolution Floor)
>   The Primary Conflict Pair on each belief
>   Power never counts, and bad motives are scored, not deleted
>   Where the scores go
>   Related pages
>   Contribute
>   Version line

AUTHORING RULES (hidden text; leave in place, readers never see this). This page is the way into every group with a stake. 1. A group is the subject of its interests. Every interest is written as who wants what, never as a need, and the group is read off the sentence; a page is never added to this list by hand without an interest to put under it. 2. Groups rank by how many beliefs list one of their interests, then by how many interests they have, then alphabetically. A group that is only a belief's supporters or opponents is a side rather than a party, so it is kept but listed last under "Supporters and opponents, as such". 3. Under each group, interests rank by Validity, highest first, so the interest that holds up best leads; a group's own page shows Drives and Interest score beside it. 4. Power, size and volume never rank anything on this page. There is no power column; a group of five with a valid interest outranks nobody and is outranked by nobody on that account. 5. Scores stay [bracketed] until the engine reads them from the tables. Never fill a score cell for an empty row, never freeze a live score into prose, and no step on this page asks anyone to type a score. 6. An interest that is real and fails the mirror test stays listed with its low validity. It is scored, not deleted. 7. No em dashes. No empty anchors and no links to pages that do not exist: link this site's own routes and use plain text until a target exists. Contact routes to /contact or the GitHub repository, never an email address. 8. Inline styles only, no scripts, so the markup survives any renderer it is pasted into. Table header rows are #f0f3f6.

*Home (`/`)*

# Who Has a Stake

The people with something at stake in the beliefs here, group by group, and what each group wants. Positions are what people demand; interests are why. A compromise is built out of interests, so knowing who has a stake, what they are really after, and which of those interests hold up is where a way through starts. Every interest has its own page where its validity is argued once, and every belief page that lists it reads the same number. How much power the people behind an interest hold never enters into it.

At a glance  
Groups: [N] \| Interests with a page: [N] \| Beliefs with interests listed: [N] \| Shared interests at or above the floor: [N] \| Beliefs with a Primary Conflict Pair: [N]

Every bracketed number on this page is read from the interests' own pages or computed from them. Nothing here is typed. [How this list is worked out](https://myklob.github.io/ideastockexchange/beliefs/lists.html#stake).

---

## The Three Scores Every Interest Carries

People often assume the worst about the other side's motives, then treat the assumption as settled. Here each guess is a scored claim. An interest is one sentence that says who wants what, and that sentence is argued two ways with different evidence, never allowed to borrow from each other; a third number is computed from the two.

| Score | The question | What settles it |
|---|---|---|
| Drives (0 to 1)<br>Linkage Accuracy, in the Interest Scoring Methodology | Is this really what moves the group, or a cover story? | Behavior: the alibi test. The candidate motive that best predicts what the group actually does wins. On a group's own page it is the truth score of the claim that the interest motivates the group more than other people, with the findings beneath it. |
| Validity (0 to 1) | Even if it is real, should it be honored, and how far? | The mirror test: reciprocity, the universal test, asks no loss from others, alternative satisfaction, scope and reversibility, unmet and shared. Argued pro and con on the interest's own page. Never the holder's power. |
| Interest score (0 to 1) | What is actually powering this side? | Validity x Drives. Computed, never typed. It names the one conflict that matters on each belief page and ranks a group's interests on its own page. |

---

## The Groups

Ranked by how many beliefs list one of the group's interests, then by how many interests the group has. Under each group its interests rank by Validity, so the interest that holds up best leads. A group with a page of its own (the [Groups](https://myklob.github.io/ideastockexchange/beliefs/groups.html) list) links it from its heading; that page ranks the group's interests by Interest score and shows Drives beside Validity. Copy the group block once per group.

| # | Group | Kind | Beliefs | Interests | Best argued interest (highest Validity) |
|---|---|---|---|---|---|
| 1 | [Group name](#g-group-one)<br>[one line: who they are] | [e.g. residents, officials, a trade, an agency] | [N] | [N] | [interest, as who wants what] ([Score]) |
| 2 | [Group name](#g-group-two)<br>[one line] | [kind] | [N] | [N] | [interest] ([Score]) |
| 3 | [Group name]<br>[one line] | [kind] | [N] | [N] | [interest] ([Score]) |

Kind is a label for finding a group, never a ranking. A government and a household with the same stake sit where their stake puts them.

### [Group name] [N] interests · [N] beliefs · Group page → [a link, for a group with a page of its own]

| Interest | Value it serves | Validity | Listed on |
|---|---|---|---|
| [interest, as a complete sentence]<br>Measured by: [the reading that would show it met or unmet] | [e.g. security] | [Score] | [belief] (`/beliefs/[slug]`) (supporters); [belief] (`/beliefs/[slug]`) (opponents) |
| [interest]<br>Measured by: [reading] | [value] | [Score] | [beliefs and sides] |
| [an interest that is real and fails the mirror test, written as plainly as the others]<br>Measured by: [reading] | [value] | [Score] | [beliefs and sides] |

### [Group name] [N] interests · [N] beliefs

| Interest | Value it serves | Validity | Listed on |
|---|---|---|---|
| [interest]<br>Measured by: [reading] | [value] | [Score] | [beliefs and sides] |

### Supporters and opponents, as such

Interests written for a belief's own supporters or opponents rather than for a named group of people. They count like any other, and each is a page waiting for a better name: who, exactly, wants this?

| Interest | Value it serves | Validity | Listed on |
|---|---|---|---|
| [e.g. "supporters of the ordinance want the vote held before the election"] | [value] | [Score] | [belief and side] |

---

## Shared Interests Across the Site

Interests listed on opposite sides of a belief whose statements say the same thing. They are paired by similarity, then confirmed or disputed by people, and a pair counts as shared only when validity is at or above the Resolution Floor of 70 on both sides; the pair's combined validity is the harmonic mean. Compromise is built here first. Ranked by combined validity.

| Belief | Supporters' interest | Opponents' interest | Combined validity | Pairing |
|---|---|---|---|---|
| [belief] (`/beliefs/[slug]`) | [interest] ([Score]) | [interest] ([Score]) | [Score] | [confirmed by [N] / disputed, with the dispute's page] |

---

## The Primary Conflict Pair on Each Belief

On every belief page, the interest with the highest Interest score on each side that is not shared, staged head to head: the one disagreement actually driving the debate. The Interest score uses validity on purpose, so a pretext cannot be the primary conflict, and neither can a saintly interest nobody is moved by. Ranked by the smaller of the two Interest scores, so the beliefs where both sides are strongly driven lead.

| Belief | Supporters' interest (Interest score) | Opponents' interest (Interest score) | Share of the paired weight on the supporting side |
|---|---|---|---|
| [belief] (`/beliefs/[slug]`) | [interest] ([Score]) | [interest] ([Score]) | [percent] |

---

## Power Never Counts, and Bad Motives Are Scored, Not Deleted

Power never counts. Validity is never set by who holds an interest, how many of them there are, or how much power they have, and it never absorbs feasibility: how hard an interest is to satisfy, and what each side can do without a deal, are read on their own track. There is no power column on this page because a power column would rebuild "might makes right" inside the machine built to replace it. The groups with the least ability to force an outcome often hold the interests that hold up best; this page lets that show rather than averaging it away.

Bad motives are scored, not deleted. The most useful row in any interest table is the one that is real and illegitimate. In the government-ethics beliefs the opponents' list includes "some officeholders want to keep using their position and their families to make money." Its Drives ties for highest on that side; its validity is the lowest on the page. It ranks first as an explanation of behavior and last as something a resolution should honor. That is the information. The same move must be made against your own side, or it is propaganda: "our side wants to win the next election" belongs on both lists of any partisan belief, with the same low validity on both.

---

## Where the Scores Go

| Output | How the scores set it |
|---|---|
| Shared interests | The table above: opposite-side interests that say the same thing, both at or above the Resolution Floor of 70, combined by the harmonic mean. Compromise is built here first. |
| Primary Conflict Pair | The table above: the interest with the highest Interest score on each side that is not shared. |
| Solution scores | A candidate solution earns, for each interest it satisfies, the fraction of the interest it meets (0 to 1) times the interest's validity, summed per side; the overall score is 2 x S x O / (S + O). Two sisters want the same orange: half each scores 0.40; peel to the baker and juice to the drinker scores 0.80; the whole orange to one sister scores zero, because a solution that satisfies only one side has resolved nothing. Interests below the floor earn a solution nothing even when it satisfies them. No interest counts extra because its holders are powerful. |
| Argument importance | Every reason on a belief page speaks to one or more interests, and its importance (`/algorithms/importance-score`) is set by the most valid interest it genuinely bears on: validity x how directly the reason bears on it, taking the largest. A true fact that matters to nobody weighs nothing. |
| Who gains, who pays | Every cost and benefit on a belief page names the interest that collects it or pays it. A cost always has an address, and the groups on this page are where the addresses resolve. |

---

## Related Pages

| [What this list means](https://myklob.github.io/ideastockexchange/beliefs/lists.html#stake) | What the ranking shows, how it is worked out and why it is tracked, on the published site |
|---|---|
| Each group's profile page | Every interest filed for them with its three scores, now and under named scenarios, their interests in each conflict, what they did, and the beliefs that list each interest |
| Each interest's own page | Both scores side by side, the alibi test argued, Prevalence with its source, and every belief page that lists it |
| Interests, Not Positions (on each belief page, and at /beliefs/[slug]/interests) | Where interests are listed per side, with Validity x Drives, the shared interests and the Primary Conflict Pair |
| Importance score (`/algorithms/importance-score`) | How an interest's validity sets the weight of every reason that bears on it |
| Linkage scores (`/algorithms/linkage-scores`) | How "bears on" is argued, both for reasons and for the Drives column |
| [The one formula](https://myklob.github.io/ideastockexchange/beliefs/method.html#formula) | What a scored row contributes, on the published site |

---

### Contribute

Propose an interest for either side of any belief, written as who wants what, with the same suspicion for your own side as for the other; a new group appears here the moment its first interest has a page. Add a reading or a measure, or a Prevalence figure with its source. Argue the alibi with behavioral evidence or a rival interest that predicts better. Argue an interest's validity against one of the six criteria. Confirm or dispute a cross-side pairing, and propose a solution that satisfies valid interests on both sides. No step asks you to type a score. New pages and corrections: Contact (`/contact`), or open an issue or pull request on [the GitHub repository](https://github.com/myklob/ideastockexchange).

ISE Who Has a Stake index template (2026-12-28), GitHub form · [What this list means](https://myklob.github.io/ideastockexchange/beliefs/lists.html#stake) · ~Myclob
