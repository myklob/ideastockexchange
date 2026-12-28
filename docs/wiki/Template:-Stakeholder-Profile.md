# Template: Stakeholder Profile

> Generated from [`templates/stakeholder-profile.html`](https://github.com/myklob/ideastockexchange/blob/master/templates/stakeholder-profile.html) by `tools/wiki_templates.py`. The HTML file is the template; edit it, not this page. CI regenerates this page and refuses a copy that has drifted.

**Kind:** Page template  
**Purpose:** One group of people with a stake: the interests that motivate it now, under named scenarios and shared with others, its interests conflict by conflict, the stories, arguments and conclusions that set the group apart, what it did and how it divides. Each interest carries Validity, Drives and Interest score. One form for every group, with nothing written for one. Groups are named the way a neutral survey names them.  
**Rendered by:** tools/static-site/render_site.py (render_group, a page per group in g/, from content/groups.csv); the Interests sections of a belief page  

**Currency rules.** `tools/check_templates.py` refuses a template that uses the retired column names Argument Score or Evidence Score (the current names are Truth, Importance and Linkage), an em dash, an empty anchor, or an address that looks like an email; a topic template must carry the four magnitude bands Modest, Moderate, Strong and Total and treat engagement as a section, not a continuum. It also refuses a verdict to be typed by an author (a bottom line) and an interest written as what a group needs instead of wants. CI runs it on every change under `templates/`, and `tools/wiki_templates.py --check` refuses a wiki copy that differs from the HTML.

Square-bracketed text is a placeholder for the author to fill; a token with underscores, such as [Truth_Score], is a slot the software fills. A score cell is blank until a real page stands behind it. Each table on the built site carries a form that files a row in it; a form cannot be submitted from a wiki page, so the forms are left out here.

---
> **Builder notes**
>
> ===== ISE GROUP PROFILE TEMPLATE (2026-12-28, GitHub form) =====
> One page per group of people with a stake: Forward Party members, Latter-day
> Saints, adults under 30, Denver residents without cars. The file keeps its
> old name so links do not break; the word "stakeholder" does not appear on the
> page a reader sees. The published site builds this page for every row of
> content/groups.csv (tools/static-site/render_site.py, render_group, one file
> per group in g/), from the group's rows in edges.csv, and every group page has
> this one form: nothing is written for one group, and what rises to the top of
> a page is what its scores put there.
>
> Brought to the built page on 2026-12-28:
>   - What a group wants is an interest, never a need (the owner, December 2026:
>     "Just because a group is motivated by specific interests doesn't mean they
>     are 'needs'"). An interest reads "[who] want [what]".
>   - Gone, and not to come back: Who They Are, Looked For and Not Found, and
>     the pages of explanation at the foot (the three scores, the alibi and
>     mirror tests, the Maslow rungs, bad motives, where the scores go). The
>     owner: "I don't want essays written for each page." Each heading keeps one
>     line under it and links its part of the guide (reading.html#group-page),
>     which holds the full account once for every group. The two tests and the
>     rungs, with the worked examples, are in the Interest Validity Debate
>     template.
>   - A part with nothing filed is left off the page, and so is a line with
>     nothing after its label.
>
> The authoring rules readers never see are in the hidden paragraph at the
> top of the markup. Links point at the published site; a page that has no
> address yet is named in plain text.
>
> SECTION ORDER (GROUP_PARTS in render_site.py):
>   Breadcrumb
>   Title, other names, the group it is compared with, a line of links to the parts
>   Interests and Motivations (ranked by Interest score; re-ranked by Drives or Validity)
>   Likely Interests, If Things Change
>   Shared Interests
>   Interests by Conflict
>   Stories They Tell
>   Arguments That Carry Weight With Them
>   Conclusions Others Do Not Share (accepts left, rejects right)
>   What They Did
>   Divisions Inside the Group
>   Contribute
>   Version line

AUTHORING RULES (hidden text; leave in place, readers never see this). This page is one group of people and every interest filed for it. 1. Name the group the way a neutral survey would, with the names people also use (including a nickname) on the line under the title. 2. The group is the subject of its interests. Write every interest as a complete sentence, who wants what: "Latter-day Saints want the freedom to run their congregations, schools and charities by the teachings of their faith", never "religious liberty". Being motivated by an interest does not make it a need, so never write need for one. A position ("ban X", "pass Y") is not an interest; write the interest behind it. 3. Each interest carries three numbers and they never borrow from each other. Validity asks whether the interest should be honored and is argued on the interest's own page. Drives asks whether the interest motivates this group more than the group it is compared with, and is the truth score of a claim page that says so ("A larger share of Latter-day Saints than of U.S. adults say ..."), with the findings that show it filed beneath it and the strongest objection filed against it. Interest score = Validity x Drives is computed and typed nowhere. 4. Validity is never set by who holds the interest, how many of them there are, how much power they have, or how loudly they assert it. 5. A share of the group and a measured gap are readings from a source, shown with the source; they are not scores and multiply into nothing. 6. Scores stay [bracketed] until the engine reads them from the tables. Never fill a score cell for an empty row, never freeze a live score into prose, and no step on this page asks anyone to type a score. 7. An interest that is real and fails the mirror test stays in the table with its low validity. It is scored, not deleted, and the same move is made against the groups you favour or the page is propaganda. 8. A story, an argument, a conclusion, a record and a division are each typed with the source that shows the group holds or did it; one nobody could source is not filed. 9. A part of the page with nothing filed is left off it, heading and all, and so is a line with nothing after its label. No sentence is written for one group: no introduction, no summary of who they are, no account of what was looked for. 10. Every table of interests ranks by its score, never by editorial placement. No interest is marked as opposed to another: the page says which conflict an interest is in, not which interests cannot both be met. 11. No em dashes. No empty anchors and no links to pages that do not exist. Contact routes to /contact or the GitHub repository, never an email address. 12. Inline styles only, no scripts, so the markup survives any renderer it is pasted into. Table header rows are #f0f3f6.

*[Home](https://myklob.github.io/ideastockexchange/beliefs/index.html) › [Groups](https://myklob.github.io/ideastockexchange/beliefs/groups.html)*

Group

# [Group name, as a neutral survey would name it]

Also called [other names people use]. Compared with [the group its interests are measured against, e.g. U.S. adults].

Interests and Motivations · Likely Interests, If Things Change · Shared Interests · Interests by Conflict · Stories They Tell · Arguments That Carry Weight With Them · Conclusions Others Do Not Share · What They Did · Divisions Inside the Group

---

## Interests and Motivations

| Interest | Validity | Drives | Interest score |
|---|---|---|---|
| [Group] want [what], as a complete sentence<br>Conflict: [the one conflict it is most at stake in]<br>Value it serves: [e.g. security]<br>Core interest: [physical survival, safety, belonging, esteem, or growth and purpose; left off where the value already says it]<br>Share of the group (typed): [e.g. 62%] ([source])<br>Measured (typed): [e.g. 72% of [group] against 51% of U.S. adults, or "Favor a ban: 43% of [group] against 77% of U.S. adults" where both count the same answer] ([source])<br>Tied to this group by: [the claim, e.g. "A larger share of [group] than of U.S. adults say ..."]<br>Listed on: [the beliefs that list this interest] | [Score] | [Score] | [Score] |
| [interest]<br>Conflict: [conflict]<br>Tied to this group by: [claim] | [Score] | [Score] | [Score] |
| [an interest that is real and fails the mirror test, written as plainly as the others]<br>Core interest: None; it asks others to lose<br>Tied to this group by: [claim] | [Score] | [Score] | [Score] |

Validity is whether an interest should be honored; Drives, how sure the site is that it motivates this group more than the people it is compared with; Interest score, the two multiplied. [How to read this](https://myklob.github.io/ideastockexchange/beliefs/reading.html#group-interests)

---

## Likely Interests, If Things Change

| Interest | Validity | Drives | Interest score |
|---|---|---|---|
| [Group] want [what]<br>Conflict: [conflict]<br>Scenario: [If ..., one sentence]<br>Tied to this group by: [claim]<br>Why the interest would follow: [one or two sentences from documented facts]<br>What would show it: [the observation] | [Score] | [Score] | [Score] |

What this group would likely want under a named scenario, read from the interests it holds now. [How to read this](https://myklob.github.io/ideastockexchange/beliefs/reading.html#group-likely)

---

## Shared Interests

| Interest | Validity | Drives | Interest score |
|---|---|---|---|
| [Group] want [what most people also want]<br>Conflict: [conflict]<br>Tied to this group by: [e.g. "About the same share of [group] as of U.S. adults say ..."] | [Score] | [Score] | [Score] |

Interests this group holds about as much as the people it is compared with: where a compromise can start. Here Drives is how sure the site is of that. [How to read this](https://myklob.github.io/ideastockexchange/beliefs/reading.html#group-shared)

---

## Interests by Conflict

| Conflict | Interests of this group |
|---|---|
| [e.g. Election rules and democracy reform] | [interest]<br>[interest] (if things change)<br>[interest] (shared interest)<br>Other groups with interests in this conflict: [group]; [group] |

The interests of this group in each conflict, and the other groups with interests in it. The [Conflicts](https://myklob.github.io/ideastockexchange/beliefs/conflicts.html) list shows all of them, side by side. [How to read this](https://myklob.github.io/ideastockexchange/beliefs/reading.html#group-conflicts)

---

## Stories They Tell

| Story |
|---|
| [Many [group] hold that ..., attributed and written the way the group would say it]<br>What shows it: [the finding]<br>[source, with a link]; checked [date]<br>Who rejects it: [the group a source names, with its figure] |

Accounts of what went wrong, or how the world works, that this group widely tells. [How to read this](https://myklob.github.io/ideastockexchange/beliefs/reading.html#group-stories)

---

## Arguments That Carry Weight With Them

| Argument |
|---|
| [e.g. an appeal to scripture, to founders' intent, to lived experience, to market outcomes, to peer-reviewed data]<br>What shows it: [the finding]<br>[source, with a link]; checked [date]<br>Who weighs it less: [the group a source names, with its figure] |

Kinds of argument that carry weight with this group, each with who weighs it less where a source shows that. [How to read this](https://myklob.github.io/ideastockexchange/beliefs/reading.html#group-premises)

---

## Conclusions Others Do Not Share

| More of the group accepts than rejects | More of the group rejects than accepts |
|---|---|
| [a conclusion that could headline a page as a claim]<br>What shows it: [the finding, e.g. 70% of [group] against 35% of U.S. adults]<br>[source, with a link]; checked [date] | [a conclusion]<br>What shows it: [the finding]<br>[source, with a link]; checked [date] |

Conclusions more of this group accepts than rejects, or the reverse, where the comparison group leans the other way. [How to read this](https://myklob.github.io/ideastockexchange/beliefs/reading.html#group-conclusions)

---

## What They Did

| What they did |
|---|
| [a vote share, a ballot measure result, a donation pattern, a turnout figure, a lawsuit, a decision, with its year]<br>What shows it: [the finding]<br>[source, with a link]; checked [date]<br>Fits: [interest]<br>Cuts against: [interest] |

What the group did, beside the interests it fits, and any it cuts against. [How to read this](https://myklob.github.io/ideastockexchange/beliefs/reading.html#group-record)

---

## Divisions Inside the Group

| Division |
|---|
| [e.g. weekly churchgoers and the rest; the young and the old; the organisation and its members]<br>What shows it: [the finding]<br>[source, with a link]; checked [date] |

Documented divisions to know before treating the group as one bloc. [How to read this](https://myklob.github.io/ideastockexchange/beliefs/reading.html#group-splits)

---

### Contribute

Each interest is a page of its own: argue there whether it should be honored, and on the page of the claim that ties it to this group whether it really motivates them. Every one of those pages takes reasons and findings. Anything this page is missing (an interest, story, argument, conclusion, action or division) goes in a [GitHub issue](https://github.com/myklob/ideastockexchange/issues). No step asks you to type a score.

ISE Group Profile template (2026-12-28), GitHub form · [Groups](https://myklob.github.io/ideastockexchange/beliefs/groups.html) · ~Myclob
