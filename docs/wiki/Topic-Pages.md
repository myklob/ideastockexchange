# Topic Pages

A belief page argues one claim. A topic page gathers every belief about one subject, such as Taxes, Immigration or Public office and private gain, and gives each one a fixed address: which way it runs, how absolute it is, and where it sits between a sweeping worldview and one line-item policy. The point is that the thousand ways of saying the same thing collapse into one entry, so the reasons for and against can be counted and weighed by evidence instead of by how often they get repeated.

The list of every topic is [topics.html](https://myklob.github.io/ideastockexchange/beliefs/topics.html). A full example is [Public office and private gain](https://myklob.github.io/ideastockexchange/beliefs/t/public-office-private-gain.html).

**Which engine.** This page describes the **published site**, built by [`tools/static-site/`](https://github.com/myklob/ideastockexchange/blob/master/tools/static-site/README.md). One function, `render_topic` (`render_site.py:2373`), prints every topic page, section for section in the layout of [`templates/topic-template.html`](https://github.com/myklob/ideastockexchange/blob/master/templates/topic-template.html) ([[Template: Topic]]). The older idea behind it is [[One Page per Debate Topic]]. The Next.js app has its own topic routes (`src/app/topics/[slug]`, `src/app/debate-topics/[slug]`), which are not published.

## Where a topic comes from

Topics are the third table, `content/topics.csv`, one row per topic: `key, name, parent, definition, scope, axis, dewey` (`ise_tables.py`). A belief names its topic in the `topic` column of `pages.csv`, and every page beneath the belief inherits it. On today's master there are 104 topics, 23 of them with an axis.

A topic's own cells are rows in `edges.csv` with `page` set to the topic key and a section from `TOPIC_SECTIONS` (`ise_tables.py:65-76`): `direction`, `strength`, `rung`, `stack`, `topic_values`, `engagement`, `common`, `criteria`, `topic_media` and `related`.

**Every score on a topic page is read from a page, never typed.** A cell that is a page carries that page's score; a cell that is only words carries none. A cell the topic has no row for is filled from the belief pages beneath it where they can supply it, or left off the page with its Add link under Add to this page, never invented (`render_site.py:2374-2377`).

## Two kinds of topic page

**A topic people take a side on as a whole** (Taxes, Immigration, a person such as Caitlin Clark) has its `axis` column typed: one sentence saying what a positive position means, printed as **Positive means:** under the Direction heading. For Public office and private gain it is "favors stricter rules against officials profiting from their office; negative favors leaving officials free to own and trade as any other citizen does". These pages print the full layout below (`topic_has_sides`, `render_site.py:140`).

**A subject nobody is for or against** (History, Music) leaves `axis` empty. Its page is a directory: a **Sub-topics** table (each child with how many beliefs sit beneath it), **Beliefs filed beneath this topic** (each with its truth score and its Score, ranked by Score), **Related Topics** and **Contribute** (`render_site.py:2455-2485`). There is no oppose-to-support scale, and no position is printed on the beliefs beneath it, because a position on a subject means nothing. A topic with nothing filed yet is a directory too, so it never prints a dozen empty tables. [Government ethics](https://myklob.github.io/ideastockexchange/beliefs/t/government-ethics.html) is one.

## The sections of a topic page with sides

In the order `render_topic` prints them:

1. **Definition** and **Scope** (the **Dewey** class, when typed, is a quiet line at the foot of the page), then **Topic Metrics** (`render_topic` in `render_site.py`): **Evidence Depth** (findings listed on the beliefs here, and how many name a source type) **Controversy** (the share of beliefs with scored weight on both sides) and **Importance** (the highest importance among the beliefs here, each read as the validity of the most valid interest it lists; computed and never typed, and left off when no belief here lists an interest). They link their explanation on [lists.html#topics](https://myklob.github.io/ideastockexchange/beliefs/lists.html#topics).
2. **Continuum 1: Direction (Oppose to Support)** (`render_site.py:2514`): five bands, -100% Strongly Oppose, -50% Skeptical, 0% Neutral/Nuanced, +50% Supportive, +100% Strongly Support (`DIRECTION_BANDS`, `render_site.py:2342`), one row for each belief, with its strongest underlying argument (the one with the largest Total score), the most influential **Media** cited on it, and its **Score**, the number its own page leads with. Within a position the highest Score comes first. A belief lands in a band by its typed `positivity` (-100 to +100). A position with nothing filed at it is left out, and the ones shown keep this order. A belief nobody has placed sits on its own **Not labelled yet** row rather than borrowing the 0% row. Direction says which way a belief points, not how well it holds up: a claim can sit at +100% and still score badly.
3. **Continuum 2: Claim Strength** (`render_site.py:2562`): Modest (20%, hedged), Moderate (50%), Strong (80%) and Total (100%, "always", "never"; one counterexample sinks it), each with its pro and anti beliefs (`STRENGTH_ROWS`, `render_site.py:2343`). A belief's band is its typed `strength`.
4. **Continuum 3: General to Specific** (`render_site.py:2576`): Most General (worldview), then **Political/Ethical Philosophy** and **This Topic** rungs where rows fill them (`RUNG_STEPS`, `render_site.py:2358`), then subcategories (A, B) and their specific leaves (A.1). With no typed rungs it is built from the beliefs themselves: the ones that support nothing else here are the most general, and the beliefs beneath them branch below.
5. **Assumption Stack Behind Each Position** (`render_site.py:2619`): five bands, Strongly Oppose, Skeptical, Nuanced/Mixed, Supportive and Strongly Support (`STACK_BANDS`, `render_site.py:2347`), each listing what a person must accept to hold that position, from worldview down to the topic-specific; the two outer bands carry a fifth, most specific level. A band with nothing filed in it is left out. Each band also lists the load-bearing components of the beliefs on that side, with their truth. A typed **Core split** line names the one assumption the sides differ on.
6. **Core Values Conflict** (`render_site.py:2650`): the values each side advertises and, where typed, what critics say the real motivation is. With no typed row, it takes each side's top-ranked value from the beliefs beneath.
7. **The Engagement Landscape (Passive to Active)** (`render_site.py:2670`): Preference, Active Advocacy, Principled Non-Compliance and Civil Disobedience, what each looks like on each side, each level shown once something is filed at it. It is a map of who will act, a fact about people rather than beliefs, so it never feeds the address above.
8. **Common Ground and Compromise** (`render_site.py:2685`): shared interests, real value conflicts and proposed compromises, from the topic's rows and the beliefs beneath.
9. **The Evidence Ledger** (`render_site.py:2704`): the findings anywhere under the topic, supporting beside weakening, each side sorted by score, with each finding's truth and kind of source.
10. **Best Objective Criteria for This Topic** (`render_site.py:2722`): each criterion is a belief with its own page; its Criteria Score is that page's truth, and rows are sorted by it with unscored rows last (`render_site.py:2728`). Validity, Reliability, Linkage and Importance are typed labels that nothing reads.
11. **Best Media and Resources** (`media_section`, `render_site.py:2413`): every work cited on a belief here, sorted by its influence, argued on the work's own page, a tie going to its Quality: Title, Medium, Bias/Tone, Positivity, Claim Strength, Quality and Key Insight.
12. **What this page does**, a short box explaining the three-part address. The address places a claim and merges nothing; two claims worded alike are flagged as a [possible duplicate](https://myklob.github.io/ideastockexchange/beliefs/grouping.html) for someone to argue.
13. **Related Topics** (`related_section`, `render_site.py:2435`): Broader (Parents), Sub-Issues (Children), Related (Siblings) and Opposing. A topic can have more than one parent. A related topic with no page of its own is plain text, never a dead link.
14. **Contribute** (`render_site.py:2748`).

Four tables carry a one-line **See:** pointer to where their framework is explained: Direction and General to Specific to [grouping.html](https://myklob.github.io/ideastockexchange/beliefs/grouping.html#direction), the Evidence Ledger to the [starting-point rule](https://myklob.github.io/ideastockexchange/beliefs/method.html#starts) and Media to the [media method](https://myklob.github.io/ideastockexchange/beliefs/method.html#media) (`SEE`, `render_site.py:2360`).

The ranked tables (the Evidence Ledger, Best Media, Objective Criteria and a directory's beliefs) show their top five rows and fold the rest; the fixed-band and tree tables have no rank to fold by (`collapse_tables`, `render_site.py:406-415`).

## Taking part on a topic page

Every topic table that takes a row has an Add link under it that files a row with the topic as its page; a cell with fixed categories takes only those, for example a band from -100 to +100 or a strength from Modest to Total (`CATEGORIES`, `intake.py:108-110`). The Evidence Ledger and Best Media are read from the belief pages beneath, so a finding or a work is added on the belief page it bears on. Every topic page also carries the propose-a-belief form. See [[Taking Part]].

Every topic is also printed as a Reason Outline at `t/<key>.txt`, for example [t/public-office-private-gain.txt](https://myklob.github.io/ideastockexchange/beliefs/t/public-office-private-gain.txt), with its parent, definition, scope, axis and cells ([[The Reason Outline]]).

## What changed in December 2026, and what is still open

The Topic Template compliance report (`docs/audit-2026-11/templates/tpl-topic_template.md`) listed the gaps between the site and the PBWorks Topic Template, and its work items were merged in December 2026 (pull request 303): the Skeptical and Supportive assumption bands, the See: lines, the Core split line, the Media column in Direction, the extra rungs, folding of ranked tables, criteria sorted by score, more than one parent, Related Topics on directory pages, Sub-topics only on directory pages, and a Dewey line. None of it moved a score. The report leaves five questions for the owner: what Importance should show in Topic Metrics, whether media sort by positivity or by score, whether the evidence column is labelled Truth or Quality, where the "What this page does" box belongs under Rule 1, and whether the general-to-specific ladder comes before or after the assumptions.

## Where this lives

`render_site.py:2373` (`render_topic`), `ise_tables.py:65` (`TOPIC_SECTIONS`), `content/topics.csv`, `templates/topic-template.html`, and `tools/check_templates.py`, which holds the template to the four magnitude bands and to engagement as a section rather than a continuum.
