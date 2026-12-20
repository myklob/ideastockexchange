# Template: Stakeholder Profile

> Generated from [`templates/stakeholder-profile.html`](https://github.com/myklob/ideastockexchange/blob/master/templates/stakeholder-profile.html) by `tools/wiki_templates.py`. The HTML file is the template; edit it, not this page. CI regenerates this page and refuses a copy that has drifted.

**Kind:** Page template  
**Purpose:** One group of people with a stake: who they are, what the group needs now and under named scenarios, common ground, where each need is at stake, the stories, arguments and conclusions that set the group apart, what it did, how it divides, what could not be found, and how the needs are scored (Validity, Drives, Interest score; the alibi and mirror tests). Groups are named the way a neutral survey names them.  
**Rendered by:** tools/static-site/render_site.py (render_group, a page per group in g/, from content/groups.csv); the Interests sections of a belief page  

**Currency rules.** `tools/check_templates.py` refuses a template that uses the retired column names Argument Score or Evidence Score (the current names are Truth, Importance and Linkage), an em dash, an empty anchor, or an address that looks like an email; a topic template must carry the four magnitude bands Modest, Moderate, Strong and Total and treat engagement as a section, not a continuum. CI runs it on every change under `templates/`, and `tools/wiki_templates.py --check` refuses a wiki copy that differs from the HTML.

Square-bracketed text is a placeholder for the author to fill; a token with underscores, such as [Truth_Score], is a slot the software fills. A score cell is blank until a real page stands behind it. Each table on the built site carries a form that files a row in it; a form cannot be submitted from a wiki page, so the forms are left out here.

---
> **Builder notes**
>
> ===== ISE GROUP PROFILE TEMPLATE (2026-12-19, GitHub form) =====
> One page per group of people with a stake: Forward Party members, Latter-day
> Saints, adults under 30, Denver residents without cars. The file keeps its
> old name so links do not break; the word "stakeholder" does not appear on the
> page a reader sees. The published site builds this page for every row of
> content/groups.csv (tools/static-site/render_site.py, render_group, one file
> per group in g/), from the group's rows in edges.csv.
>
> Brought to the built page on 2026-12-19, at the owner's request for "a
> better page for interest groups, with an analysis of their current and
> likely interests across different scenarios and conflicts", sortable "by
> the confidence that the interest is particularly associated with that
> group, and by how important or valid that interest is". What changed:
>   - The numbers take the names the rest of the site uses. Linkage Accuracy
>     in the Interest Scoring Methodology is Drives, the truth score of a
>     claim page that says the need moves this group more than the group it
>     is compared with, with the sourced findings filed beneath it. Interest
>     Validity is Validity, the need's own page. The product, called Drive
>     here before, is Interest score = Validity x Drives, as on a belief page.
>     All three run 0 to 1.
>   - New parts: Likely Needs, If Things Change (a need under a named
>     scenario); Common Ground (needs held at about the rate most people hold
>     them); Where Each Need Is at Stake (one conflict per need, joined to the
>     Conflicts list of every group's needs); Stories They Tell; Arguments That
>     Carry Weight With Them; Conclusions Others Do Not Share; Divisions Inside
>     the Group; Looked For and Not Found.
>   - The alibi test's record table is What They Did. Beliefs This Group Has a
>     Stake In is a line under each need naming the beliefs that list it.
>   - The explanations (the three scores, the alibi and mirror tests, the
>     Maslow rungs, bad motives, where the scores go) come after the parts
>     that show the group. The built page carries them once, in the guide
>     (reading.html#group-page), and links each heading to its part.
>
> The authoring rules readers never see are in the hidden paragraph at the
> top of the markup. Links point at this site's own routes; a page that has
> no route yet is named in plain text.
>
> SECTION ORDER:
>   Breadcrumb
>   Title, other names, the group it is compared with, a line of links to the parts
>   Who they are (size with source, how organised, who speaks for them, how well the record speaks for all of them)
>   What this group needs (ranked by Interest score; re-ranked by Drives or Validity)
>   Likely needs, if things change
>   Common ground
>   Where each need is at stake
>   Stories they tell
>   Arguments that carry weight with them
>   Conclusions others do not share (accepts left, rejects right)
>   What they did
>   Divisions inside the group
>   Looked for and not found
>   How the needs are scored (the three scores, the alibi test, the mirror test, the Maslow rungs, bad motives, where the scores go)
>   Contribute
>   Version line

AUTHORING RULES (hidden text; leave in place, readers never see this). This page is one group of people and every need filed for it. 1. Name the group the way a neutral survey would, with the names people also use (including a nickname) on the line under the title. 2. The group is the subject of its needs. Write every need as a complete sentence, who needs what: "Latter-day Saints need the freedom to run their congregations, schools and charities by the teachings of their faith", never "religious liberty". A position ("ban X", "pass Y") is not a need; write the need behind it. A need written at a different rung is a different need with its own page. 3. Each need carries three numbers and they never borrow from each other. Validity asks whether the need should be honored and is argued on the need's own page. Drives asks whether the need moves this group more than the group it is compared with, and is the truth score of a claim page that says so ("A larger share of Latter-day Saints than of U.S. adults say ..."), with the findings that show it filed beneath it and the strongest objection filed against it. Interest score = Validity x Drives is computed and typed nowhere. 4. Validity is never set by who holds the need, how many of them there are, how much power they have, or how loudly they assert it. 5. A share of the group and a measured gap are readings from a source, shown with the source; they are not scores and multiply into nothing. 6. Scores stay [bracketed] until the engine reads them from the tables. Never fill a score cell for an empty row, never freeze a live score into prose, and no step on this page asks anyone to type a score. 7. A need that is real and fails the mirror test stays in the table with its low validity. It is scored, not deleted, and the same move is made against the groups you favour or the page is propaganda. 8. A story, an argument, a conclusion, a record and a division are each typed with the source that shows the group holds or did it; one nobody could source goes under Looked For and Not Found, never in its own table. 9. Every table ranks by its score column, never by editorial placement. 10. No em dashes. No empty anchors and no links to pages that do not exist: link this site's own routes and use plain text until a target exists. Contact routes to /contact or the GitHub repository, never an email address. 11. Inline styles only, no scripts, so the markup survives any renderer it is pasted into. Table header rows are #f0f3f6.

*[Home](https://myklob.github.io/ideastockexchange/beliefs/index.html) › [Groups](https://myklob.github.io/ideastockexchange/beliefs/groups.html)*

Group

# [Group name, as a neutral survey would name it]

Also called [other names people use]. Compared with [the group its needs are measured against, e.g. U.S. adults].

Who They Are · What This Group Needs · Likely Needs, If Things Change · Common Ground · Where Each Need Is at Stake · Stories They Tell · Arguments That Carry Weight With Them · Conclusions Others Do Not Share · What They Did · Divisions Inside the Group · Looked For and Not Found

---

## Who They Are

[Two to four sentences: who this group is, how it is organised, and what distinguishes it from groups it is easily confused with. "Forward Party members" and "political independents" are different groups and can need different things.]

| How many | [e.g. about 6 million U.S. adults in 2024 (the survey or agency, with a link to the source)] |
|---|---|
| How they are organised | [e.g. a church with a single hierarchy; a party with state affiliates; no organisation at all] |
| Who speaks for them | [the organisations, officials and surveys whose words stand for the group on the record] |
| How well the record speaks for all of them | [a note, not a number: e.g. "the only probability survey of the group is from 2017; the newer evidence is the party's platform and its candidates' records." Where the people who speak are not the people with the stake, say so.] |

---

## What This Group Needs

Drives is how sure the site is that a need moves this group more than other people; Validity, whether the need should be honored.

| Need | Validity | Drives | Interest score |
|---|---|---|---|
| [Group] need [what], as a complete sentence<br>At stake in: [one conflict] · Value it serves: [e.g. security] · Kind of need: [Maslow rung]<br>Share of the group (typed): [e.g. 62%] ([source]) · Measured (typed): [e.g. 72% of [group] against 51% of U.S. adults, or "Favor a ban: 43% of [group] against 77% of U.S. adults" where both count the same answer] ([source])<br>Tied to this group by: [the claim, e.g. "A larger share of [group] than of U.S. adults say ..."]<br>Listed on: [the beliefs that list this need, if any] | [Score] | [Score] | [Score] |
| [need]<br>At stake in: [conflict] · Tied to this group by: [claim] | [Score] | [Score] | [Score] |
| [a need that is real and fails the mirror test, written as plainly as the others]<br>Kind of need: Asks others to lose · Tied to this group by: [claim] | [Score] | [Score] | [Score] |

Ranked by Interest score, the lower rung first where two tie. The built page can re-rank the table by Drives or by Validity. A need nobody has argued reads 0.50 for Validity, and a tie nothing stands behind reads 0.50 for Drives.

---

## Likely Needs, If Things Change

What this group would need under a named scenario, read from what it needs now.

| Need | Validity | Drives | Interest score |
|---|---|---|---|
| [Group] need [what]<br>Scenario: [If ..., one sentence] · Why the need would follow (typed): [one or two sentences from documented facts] · What would show it: [the observation]<br>Tied to this group by: [claim] | [Score] | [Score] | [Score] |

---

## Common Ground

Needs this group holds at about the rate most people do: ground a compromise can be built on. Here Drives is the truth score of the claim that the group and the comparison group hold the need about equally.

| Need | Validity | Drives | Interest score |
|---|---|---|---|
| [Group] need [what most people also need]<br>Tied to this group by: [e.g. "[Group] and U.S. adults rank X about equally"] | [Score] | [Score] | [Score] |

---

## Where Each Need Is at Stake

Each conflict links to the needs every group has at stake in it, on the [Conflicts](https://myklob.github.io/ideastockexchange/beliefs/conflicts.html) list.

| Conflict | Needs of this group |
|---|---|
| [e.g. Election rules and democracy reform] | [need]; [need] |

---

## Stories They Tell

Accounts of what went wrong, or how the world works, that this group widely tells. A story is not endorsed by being listed.

| Story |
|---|
| [Many [group] hold that ..., attributed and written the way the group would say it]<br>What shows it: [the finding] · Mostly rejected by: [group] · [source, with a link] |

---

## Arguments That Carry Weight With Them

Kinds of argument this group weighs more heavily than others do.

| Argument |
|---|
| [e.g. an appeal to scripture, to founders' intent, to lived experience, to market outcomes, to peer-reviewed data]<br>What shows it: [the finding] · Weighed less by: [group] · [source] |

---

## Conclusions Others Do Not Share

Conclusions more of this group accepts than rejects, or the reverse, where the comparison group leans the other way.

| More of the group accepts than rejects | More of the group rejects than accepts |
|---|---|
| [a conclusion that could headline a page as a claim]<br>Measured: [e.g. 70% of [group] against 35% of U.S. adults] · [source] | [a conclusion]<br>Measured: [reading] · [source] |

---

## What They Did

What the group did, beside the needs it fits and the needs it cuts against. A record that cuts against a need is a reason to doubt that the need moves the group, and belongs on the page of its tie.

| What they did |
|---|
| [a vote share, a ballot measure result, a donation pattern, a turnout figure, a lawsuit, a decision, with its year]<br>Fits: [need] · Cuts against: [need] · [source] |

---

## Divisions Inside the Group

Documented divisions to know before treating the group as one bloc.

| Division |
|---|
| [e.g. weekly churchgoers and the rest; the young and the old; the organisation and its members]<br>What shows it: [finding] · [source] |

---

## Looked For and Not Found

What was looked for and could not be sourced. A gap is reported, never filled in.

- [e.g. No probability survey of the group's members was found.]

---

## How the Needs Are Scored

### The Three Scores Every Need Carries

One sentence, two questions with different evidence, and a third number computed from the two. The questions are never allowed to borrow from each other: a need can be the real reason a group acts and still not deserve to be honored, or deserve to be honored and move nobody.

| Score | The question | What settles it |
|---|---|---|
| Drives (0 to 1)<br>Linkage Accuracy, in the Interest Scoring Methodology | Is this really what moves the group, more than it moves other people, or a cover story? | The truth score of the claim that says so, argued pro and con on its own page: surveys of the group beside the group it is compared with, and its record (votes, spending, donations, turnout, lawsuits). |
| Validity (0 to 1) | Even if it is real, should it be honored, and how far? | Objective criteria (reciprocity, the universal test, and the rest of the mirror test below), argued pro and con on the need's own page. Never the holder's power. |
| Interest score (0 to 1) | How much does this need weigh for this group? | Validity x Drives. Computed, never typed. The needs are ranked by it. |

### The Alibi Test: Does the Record Bear Out Each Need?

A neighbourhood association opposes a 60-unit apartment building. Its letter says traffic. Check the record. Last year it supported a supermarket that generates more car trips than the apartments would. Two years ago it opposed a townhouse project that came with a parking garage. "Traffic" predicts one of those three positions. "Current homeowners need to protect the value of their homes" predicts all three, and wins, not because anyone read the members' minds but because it explains the behavior with fewer exceptions. Run the same test on the group's opponents. Neither finding is an insult; a prediction that fails is a motive misread. The debate under each need's tie is about this group's behavior:

| Raises Drives | Lowers Drives |
|---|---|
| Votes, spending, donations and effort go where this need says they should | The group acts against what this need would predict |
| Members name it themselves, in surveys and on the record, more often than the comparison group does | A rival need predicts the same record with fewer exceptions |
| The same group takes the same side in other debates where only this need is at stake | The gap disappears once party, age or income is held constant |
| Analysts with no stake in the outcome find the same pattern | The attribution rests on an organisation's platform or on rhetoric alone, with no record of the members either way |

### The Mirror Test: Six Criteria

"I need the street in front of my house kept free of other people's cars." Real? Certainly. Valid? Hold it up to a mirror. Would you accept the same rule enforced on you by your neighbor? And if everyone claimed the street in front of their house, where would anyone park? The need is real and fails anyway. "I need to get to work in under an hour" passes both tests. Only one of these is a need a resolution should be built around, and it is not the louder one. Each need's own page argues it against these six, and never against the size or power of the group.

| Criterion | The question | A need fails it when |
|---|---|---|
| Reciprocity | Would the group accept this need honored for its opponents? | It wants a rule for others it would reject for itself |
| Universal test | What happens if everyone pursues it? | Universal pursuit makes it impossible for anyone, or guarantees perpetual conflict |
| Asks no loss from others | Can it be met without someone else losing? | It is satisfied only at another party's expense, or it is a claim on other people's property or choices |
| Alternative satisfaction | Can the underlying need be met another way? | Substitutes exist and the group rejects them, which usually means the stated need is not the real one |
| Scope and reversibility | How many people, how badly, and can it be undone? | Ignoring it costs little, spreads thin, or is easily reversed |
| Unmet and shared | Is the need actually unmet, and does anyone outside the asking group recognize it? | The status quo already satisfies it, or it is held by few and recognized nowhere else |

Validity never absorbs feasibility either: how hard a need is to satisfy, and what the group can do without a deal, are read on their own track. Cross either line and the engine rebuilds "might makes right" inside the machine built to replace it.

### Where a Need Starts: the Maslow Rungs

Maslow names the kind of need; the arguments set its validity. The rung is a label on each need that breaks a tie in the ranking and moves no number. The same need can appear on several rungs depending on how it is written: "my family needs to eat" is physiological; "my family needs to eat at the restaurant our neighbors cannot afford" is esteem, and the mirror test treats them very differently.

| Rung | Needs written as needs |
|---|---|
| Physical survival | People need food, water, shelter, sleep and medical care. Workers need wages that cover them. Patients need treatment they can reach. |
| Safety | Protection from violence, crime and war; an income they can count on, savings that hold their value, a legal order that applies tomorrow the way it did today. Financial needs sit here: "homeowners need to protect the value of their homes", "renters need a lease that cannot be cancelled on a whim". |
| Belonging | A family, a community, a congregation, a country and a team to belong to. Every form of group solidarity. The need to belong is valid; what the group does to outsiders is a separate need, scored separately, and often below the floor. |
| Esteem | To be respected, heard and credited. Officials need to be seen as honest; voters need to be answered; workers need their effort recognized. Status needs fail the mirror test: status is scarce by definition. |
| Growth and purpose (Maslow's self-actualization) | To grow, create, learn, worship and choose for themselves. These lose to survival when the two collide and win on their own arguments when they do not. |
| Asks others to lose | Not a rung. Needs that fail the criteria outright: domination (our group needs the other group kept down), tribal winning (we need them to lose), pretext (a belonging need worn as a disguise), and manufactured needs that exist only if a false claim is true. Listed only where the record documents them. |

### Bad Motives Are Scored, Not Deleted

The most useful row in any table of needs is the one that is real and illegitimate. In the government-ethics beliefs the opponents' list includes "some officeholders want to keep using their position and their families to make money." It ranks high as an explanation of behavior and last as something a resolution should honor. That is the information, and it is why this page keeps every need filed for the group, including the ones the group would rather not see written down. The same move must be made against the groups you favour, or the page is propaganda: "our side needs to win the next election" belongs on the page of every partisan group, with the same low validity on each.

### Where the Scores Go

Two sisters want the same orange; the parent cuts it in half; one needed juice, the other peel. Positions collided; needs never did. The scores on this page are what that arithmetic reads, on every belief page that lists one of this group's needs.

| Output | How the scores set it |
|---|---|
| Common ground | Needs two groups both hold, at about the same rate, with validity high on both sides. Compromise is built here first. |
| Primary Conflict Pair | On a belief page, the highest-scoring need on each side that is not shared, staged head to head: the one disagreement actually driving the debate. The score uses validity on purpose: a pretext cannot be the primary conflict, and neither can a saintly need nobody is moved by. |
| Argument importance | Every reason on a belief page speaks to one or more needs, and its [importance](https://myklob.github.io/ideastockexchange/beliefs/method.html) is set by the most valid need it genuinely bears on. A true fact that matters to nobody weighs nothing. |
| Who gains, who pays | Every cost and benefit on a belief page names the need that collects it or pays it. A cost always has an address, and this page is where the address resolves to people. |

---

### Contribute

Each need is a page of its own: argue there whether it should be honored, and on the page of the claim that ties it to this group whether it really moves them. Every one of those pages takes reasons and findings. Propose a need for this group, written as who needs what, with the same suspicion for the groups you favour as for the others, or a story, argument, conclusion, record or division with the source that shows it. No step asks you to type a score. New pages and corrections: Contact (`/contact`), or open an issue or pull request on [the GitHub repository](https://github.com/myklob/ideastockexchange).

ISE Group Profile template (2026-12-19), GitHub form · [Groups](https://myklob.github.io/ideastockexchange/beliefs/groups.html) · ~Myclob
