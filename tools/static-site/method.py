"""The methodology appendix: every rule on one page, with the numbers it is running on and what it cannot do.

A reader who is going to act on a score asks for this before anything else, and a tool that answers by pointing
at a source tree has not answered. Everything here is generated from the same modules the pages use, so it
cannot describe a rule the site is not running.

The last section is the one that makes the rest credible. A methodology page without a limitations section is
marketing.
"""
import os, sys, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evidence as EV
import confidence as CF
import consensus as CONS
from sensitivity import FLIP, STEPS, INERT, DEPTH
from reasonrank import DAMPING
from similarity import FLAG, KEPT, MERGE, NGRAM, kept
import integrity as IG
import fallacy as FALLACY
import standalone as SA
import views as VW
from reason_tracker import RULE as TRACKER_RULE
import market as MARKET
import history as HISTORY
import predictions as PRED
import score_rules as SR
import tally as TALLY

NUMBER_WORDS = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve']


# which numbers are shares of a whole and which are open ended, and why (the owner, December 2026)
SHARE, OPEN = 'A share, 0 to 1', 'No ceiling, no floor'
KINDS_OF_NUMBER = [
    ('Score, of a belief or claim', OPEN, 'It is the price of the belief: everything for it less everything against it. A new reason moves it by what that reason is worth, however much is filed already.'),
    ('Argument score', OPEN, 'It is the listed claim&rsquo;s own Score, read from its own page. This is how worth passes up from page to page, as it does in PageRank.'),
    ('Total score, of a reason or finding', OPEN, 'What one entry adds to the page: Truth and Argument score added together, times linkage, importance and uniqueness, and more for a finding with a strong source.'),
    ('Truth', SHARE, 'How far a claim has been shown to be true. Nothing can be more than wholly true. It is one part of what a reason weighs, and never the price of a belief.'),
    ('Logical validity and verification', SHARE, 'The two parts Truth is the average of: the reasons, and the tests.'),
    ('Linkage', SHARE, 'How much of a reason&rsquo;s worth reaches the page it is listed on. A reason cannot pass on more than all of it.'),
    ('Importance', SHARE, 'How much the point matters. It multiplies, so a reason that is both true and important counts for more than one that is only true.'),
    ('Uniqueness', SHARE, 'How much of the point is not already made by another reason. A point made twice counts about once.'),
    ('Evidence strength', 'From 0 up, no ceiling', 'It grows with each independent study that agrees, so work repeated many times can outweigh any number of opinions.'),
    ('Studies that agreed', 'A percent', 'Of the studies that tried to repeat a finding, how many got the same result.'),
    ('Likelihood of a cost or benefit', SHARE, 'It is the Truth of the claim that the cost or benefit will happen.'),
    ('Size of a cost or benefit', 'Its own unit', 'Dollars, lives or hours. Different units are never added together.'),
    ('Confidence', 'A percent', 'How much of the work on a page has been done. It is not a range around a result, and no page shows such a range yet.'),
    ('Relied on', 'A percent of the site', 'How much of everything on the site rests on a claim. It is worked out by the walk PageRank uses, and all the shares add up to 100 percent.'),
    ('Engagement, and counts of votes', 'A count', 'How much people have put into a page or felt about it. No Score reads either.'),
    ('Price of a share, in play money', SHARE, 'It is the truth score today. Whether it should follow the Score is the first of the <a href="questions.html">Open questions</a>.'),
]


def count_words(n):
    return NUMBER_WORDS[n] if 0 <= n < len(NUMBER_WORDS) else f'{n:,}'


def factor_counts(c, f2, CONST):
    """How a uniqueness and an importance are counted in a Score, each told once its kind of page counts every reason from the
    day it is posted (tally.FROM_THE_DAY), with what that does to the pages that have a reason filed on them."""
    out, rule = [], '<span class="form">{} = (weight for + listing × start) ÷ (weight for + weight against + listing)</span>'
    def today(kind):
        pages = [c.stats(p) for p in c.specs if c.kind(p) == kind and c.from_the_day(p) and c.stats(p)['nagree'] + c.stats(p)['ndis'] > 0]
        if not pages: return ''
        moved = sum(1 for s in pages if abs(s['score'] - s['truth']) > 0.005)
        return (f'Of the {count_words(len(pages))} {kind} page{"" if len(pages) == 1 else "s"} with a reason filed on {"it" if len(pages) == 1 else "them"}, {count_words(moved)} '
                f'read{"s" if moved == 1 else ""} differently from the truth score&rsquo;s reading, from {f2(min(s["score"] for s in pages))} to {f2(max(s["score"] for s in pages))}. ')
    if 'uniqueness' in TALLY.FROM_THE_DAY:
        out.append('<p class="blurb" id="uniqueness-counted"><b>So is a uniqueness.</b> Whether two reasons make one point is also a question no '
                   'finding settles, so an objection that one repeats another used to move nothing. In a Score, being listed counts as one reason '
                   'nobody has argued yet that the reason is a new point, and each reason filed on its uniqueness page weighs what a reason weighs in any Score: '
                   + rule.format('Uniqueness') + f', with the start at {f2(CONST["DEFUNIQ"])}. One reason nobody has answered that it repeats another halves it, and a reason that it is a '
                   'new point raises it again. Where the wording is nearly that of other reasons on the same side, the uniqueness is no more than an equal '
                   'share of one reason, and opening a uniqueness page does not change that: the first reason filed there that it is a new point does. '
                   + today('uniqueness') + '</p>')
    if 'importance' in TALLY.FROM_THE_DAY:
        out.append('<p class="blurb" id="importance-counted"><b>And an importance.</b> It starts where the <a href="#importance-page">most valid interest at stake</a> puts it, '
                   f'or at {f2(CONST["DEFIMP"])} with none listed, and being listed counts as one reason nobody has argued yet that this is right. Each reason filed on the importance page '
                   'that it matters more or less weighs what a reason weighs in any Score: ' + rule.format('Importance') + f'. From a start of {f2(0.5)}, one reason nobody '
                   f'has answered that it goes to the heart of the question brings it to {f2(0.75)}, and one that it is a side issue to {f2(0.25)}. '
                   + today('importance') + 'A work&rsquo;s importance is multiplied into no Score, so it reads its interests alone.</p>')
    return ''.join(out)


def render(c, H, esc, f2, pct, CONST, CONST_MEANING, WIKI, script, foot=''):
    """Return the whole page. `H` is a render_site.Html bound to this corpus; `script` is what every page loads
    beside its styles, and `foot` the line every page ends with."""
    o = [f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Method</title><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;1,400&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&display=swap"><link rel="stylesheet" href="ise.css">{script}</head><body><a class="skip" href="#method">Skip to the method</a><main id="method">''']
    o.append('<p class="crumb"><em><a href="index.html">Home</a></em></p>')
    o.append('<p class="kind">Idea Stock Exchange</p><h1>Method</h1>')
    o.append('<p class="meta">How every number on this site is computed. The page is generated from the same modules the pages run, so it '
             'cannot describe a rule the site is not using.</p>')

    sec = lambda t, b=None, w=None, a=None: H.section(t, b, w, anchor=a)

    # ---------------------------------------------------------------- the Score on every heading
    o.append(sec('The Score, and the rule behind it',
                 'Every page leads with one number, its Score, and clicking it opens the rule that scores the kind of debate the page '
                 'holds, worked through with that page\'s own numbers. Different kinds of debate are scored by different rules; '
                 'this table is the whole list, read from the same table the pages use.', a='score'))
    o.append('<table class="plain"><thead><tr><th>Kind of debate</th><th>The question</th><th>Its Score is worked out by</th></tr></thead><tbody>')
    for kid in SR.kinds():
        d, r = SR.debate(kid), SR.rule_for(kid, TALLY.FROM_THE_DAY)
        name = f'<a href="{d["href"]}">{esc(d["name"])}</a>' if d['href'] else esc(d['name'])
        o.append(f'<tr><td class="t">{name}</td><td class="u">{esc(d["asks"])}</td><td class="u"><a href="{r["href"]}">{esc(r["name"])}</a></td></tr>')
    o.append('</tbody></table><table class="plain" id="score-rules"><thead><tr><th>Rule</th><th>What it counts</th></tr></thead><tbody>')
    for r in SR.rules(TALLY.FROM_THE_DAY):
        o.append(f'<tr><td class="t"><a href="{r["href"]}">{esc(r["name"])}</a></td><td class="u">{esc(r["says"])}<br>{esc(r["formula"])}.</td></tr>')
    o.append('</tbody></table>')
    o.append('<p class="blurb">A rule chooses only which number a page leads with. What a page passes up to the pages that list it as a '
             'reason is its truth score, whatever its Score, so a claim with nothing argued or sourced on its page still adds '
             'nothing to the truth score of the page above it, though that page&rsquo;s Score counts it from the moment '
             'it is listed. '
             'A page about a book, study or film leads with no score: what it is worth is argued in its quality and influence '
             'tables, and whether what it backs is true is read from the pages of the beliefs it backs.</p></section>')

    # ---------------------------------------------------------------- which numbers are shares
    o.append(sec('Which numbers are shares and which have no ceiling', 'A belief’s Score works like a price: it can go as high or as low as the argument '
                 'takes it. The numbers it is worked out from are mostly shares, from 0.00 to 1.00, which is 0 to 100 percent.', a='kinds-of-number'))
    o.append('<table class="plain"><thead><tr><th>Number</th><th>Counted as</th><th>Why</th></tr></thead><tbody>')
    for name, how, why in KINDS_OF_NUMBER:
        o.append(f'<tr><td class="t"><strong>{name}</strong></td><td class="u">{how}</td><td class="u">{why}</td></tr>')
    o.append('</tbody></table></section>')

    # ---------------------------------------------------------------- the row
    o.append(sec('The one formula', 'Every scored row on every page, whether it is an argument, a cited finding or a prediction, contributes this and nothing else.', a='formula'))
    o.append('<p class="form"><span class="lab">Row contribution</span> sign × (2 × Truth − 1) × Confidence × Linkage × Importance × Uniqueness</p>')
    o.append('<table class="plain"><thead><tr><th>Factor</th><th>Range</th><th>What it is</th><th>When nobody has argued it</th></tr></thead><tbody>')
    for name, rng, what, absent in [
        ('sign', '+1 or −1', 'Which side of the table the row was filed on.', 'Not applicable: every row sits on a side.'),
        ('Truth', '0 to 1', "The row's own claim page score, put on a −1 to +1 scale so a claim argued false subtracts from the side it was filed on.", f'A row with no page reads {CONST["UNARG"]}, and (2 × {CONST["UNARG"]} − 1) is 0, so it contributes exactly nothing.'),
        ('Confidence', '0 to 1', 'How much of the work behind that claim page has been done. It gates what the page passes upward; it never changes the page’s own truth score.', 'A claim with no page contributes 0 regardless.'),
        ('Linkage', '0 to 1', 'The linkage page: if the claim were true, would the conclusion have to move?', f'Reads {CONST["DEFLINK"]}. A reason placed under a conclusion is presumed relevant and the burden is on the challenger.'),
        ('Importance', '0 to 1', 'The importance page: the most valid interest this row really speaks to.', f'Reads {CONST["DEFIMP"]}, the neutral start. Not a penalty; the absence of a claim either way.'),
        ('Uniqueness', '0 to 1', 'The uniqueness page: does this row make a point some other row has not already made?', f'Reads {CONST["DEFUNIQ"]}. Presumed distinct until someone argues the overlap, which is why the duplicate list below matters.'),
    ]:
        o.append(f'<tr><td class="t"><strong>{esc(name)}</strong></td><td class="u">{esc(rng)}</td><td class="u">{esc(what)}</td><td class="u">{esc(absent)}</td></tr>')
    o.append('</tbody></table>')
    o.append('<p class="tot">Positive contributions are added into POS and negative ones into NEG as magnitudes, so a row lands on the side its sign puts it on and not the side it was filed on: a refuted objection counts as support. A claim page listed more than once on the same page and side, as a reason, a finding or a prediction, counts once, at its strongest reading, so listing a claim five times weighs what listing it once does. The belief score is POS − NEG, open ended. It is a quantity of argued weight, not a probability, and comparing it between a page with forty rows and a page with four is comparing volumes.</p></section>')

    # ---------------------------------------------------------------- where a page starts
    o.append(sec('Where a page starts, and why it has to start somewhere', a='starts'))
    o.append('<p class="blurb">A row contributes (2 × Truth − 1). A page with no rows reads 0.50, so it contributes nothing, so every page above it also reads 0.50. By induction every page of an argument graph in which nothing is cited reads exactly 0.50, forever, however many reasons are listed and however well they are argued. Reasoning about reasoning never touches the world. What touches the world is evidence, so a page may say what it rests on, and that sets where its truth starts before any of its own rows count.</p>')
    o.append('<p class="form"><span class="lab">Starting point</span> p₀ = 0.5 + 0.5 × ESIW × (2 × ERP/100 − 1) &nbsp;·&nbsp; <span class="lab">Weight</span> w = k × 2 × ERQ / (ERQ + 1)</p>')
    o.append(f'<p class="form"><span class="lab">Truth, argued</span> (POS + w × p₀) / (POS + NEG + w), k = {CONST["K"]}</p>')
    o.append('<p class="blurb">That one share is an average of two parts: logical validity, which is the same share over the reasons alone, and verification, over the findings and predictions alone. Each part counts by the weight of what stands behind it, so truth always lies between them. <a href="#parts">The two parts and their weights</a>. A linkage, importance, uniqueness, interest or media page has reasons and no tests, so it has the one share and no parts.</p>')
    o.append('<h3 class="sub" id="premises">The conclusion cannot outrun its premises</h3>')
    o.append('<p class="blurb">What a page&rsquo;s reasons argue is not the last word on its logical validity. A page may list components it needs to be true, and mark some of them load-bearing: a premise the claim does not survive without. An argument is no sounder than a premise it needs, so logical validity is the smaller of what the reasons argue and the weakest of those premises. The hold is on the argument-based part and not on the total: what was checked against the world still counts, so the truth score stays between its two parts. While a premise holds validity down, the side the hold would reward stops counting: below verification the support is trimmed to what the premise allows, and above it the doubt the premise implies is added. So more support for a reason never lowers the score, and a hold can only lower one.</p>')
    o.append('<p class="form"><span class="lab">Truth</span> (a × Logical validity, counted + v × Verification) / (a + v), with a and v the weights of the two parts</p>')
    o.append('<p class="form"><span class="lab">Logical validity, counted</span> min(Logical validity as argued, the smallest truth among load-bearing components that have a page of their own and something behind it)</p>')
    # Counted from this build, never typed: a sentence that names a number goes stale the day a row is added.
    held = [b for b in sorted(c.beliefs) if c.stats(b).get('held')]
    if held:
        cited = sum(c.stats(b)['nsupp'] + c.stats(b)['nweak'] for b in held)
        reads = {f2(c.truth(b)) for b in held}
        at = f'read {next(iter(reads))}' if len(reads) == 1 else 'read lower than their rows argue'
        why = (f'In this build that rule is why {count_words(len(held))} belief{"s" if len(held) != 1 else ""} {at} while citing '
               f'{cited} finding{"s" if cited != 1 else ""} between them. Their rows argue as high as {f2(max(c.stats(b)["raw"] for b in held))}; '
               'each is held down by a necessary premise that has been argued or sourced and reads lower than the belief&rsquo;s own rows.')
    else:
        why = 'In this build no belief is held below what its rows argue.'
    o.append('<p class="blurb">It is a minimum and not a replacement, so a premise better established than the conclusion leaves the conclusion where its rows put it, and a premise stated in words that nobody has opened a page for caps nothing rather than capping at zero. '
             'A premise with a page caps only once something stands behind it, a source named on its page or a reason argued for or against it. '
             'One nobody has argued sits at an even split because nothing is known about it, not because anyone showed it to be a coin flip, '
             'and a contribution counts from the moment it is posted and is argued down from there, so it holds nothing down. '
             'A premise argued to an even split, or whose source says the studies are split, still caps. '
             + why + ' That is the rule working, and it is also the thing to check first when a number looks wrong: each belief page says in words what is holding it and names the premise.</p>')
    o.append('<p class="blurb">Which components are load-bearing is typed by the author (the load-bearing flag on the Logical Anatomy table), not argued. The wiki&rsquo;s Necessity Score, an argued number for how much a conclusion needs each premise, is not computed, so this one typed flag decides which premise can cap a page.</p>')
    o.append('<p class="blurb">ERP is the share of independent replications that agreed and decides which way a claim is pushed; ESIW is the source type and decides how far it can be pushed; ERQ is how many replications there are and decides how much arguing it takes to shift. A page that names none of them reads p₀ = 0.50 and w = k, which is the neutral vote the rule always had, so citing nothing is not a penalty and is worth nothing. The weight is capped at twice k, so no pile of citations puts a claim beyond argument: at k = 1 a handful of argued objections pulls the best-sourced claim back under the line.</p>')
    o.append('<h3 class="sub">Two kinds of page score themselves differently</h3>')
    o.append('<p class="blurb">A linkage, uniqueness, equivalence or driver page is argued like any other claim and scores by the rules above. Two are not.</p>')
    o.append('<p class="form" id="importance-page"><span class="lab">Importance page</span> max over the interests it lists of Truth(the interest) × Linkage(how much the row speaks to it)</p>')
    o.append('<p class="blurb">A maximum and not a sum, because a reason that speaks to one interest that matters is important; listing five interests it barely touches is not five times as important. That linkage is itself an argued page where one exists, and the labelled constant for linkage where none does. An importance page with nothing listed under it reads its own starting point, which is 0.50 unless it cites something. Reasons filed there that the row matters more or less are shown on the page '
             + ('and <a href="#importance-counted">counted in a Score</a>; a truth score does not read them.</p>' if 'importance' in TALLY.FROM_THE_DAY else 'and read by no score yet.</p>'))
    o.append('<p class="form" id="media"><span class="lab">Media page</span> quality from its own argument rows, influence from its Influence Arguments rows, each by the argued-truth rule above</p>')
    o.append('<p class="blurb">Quality is craft: is the work accurate in its checkable facts, well reasoned, well made, built on primary sources. Influence is effect: is it cited, did it change minds on record, does a decision trace to it. Both start at 0.50 and stay there until somebody argues them. Neither says whether what the work backs is true; that is read from the belief pages that cite it, as each belief&rsquo;s truth on a scale from &minus;1 to +1 (turned around where the work argues against the belief), averaged with the work&rsquo;s linkage to each belief as the weight; that average is the work&rsquo;s Media truth score. A work&rsquo;s row on a belief page ends in Quality &times; Linkage &times; Influence &times; Importance and is shown, not counted: the belief&rsquo;s score is its reasons, findings and predictions, because a book is a container for reasons rather than a reason. The yardsticks the list of best works ranks by, and what each one means, are on <a href="lists.html#works">the lists page</a>.</p>')
    o.append('<h3 class="sub">The evidence tiers</h3>')

    o.append('<table class="plain"><thead><tr><th>Source type</th><th>ESIW</th><th>Wiki rank</th><th>Confirmed it starts at</th><th>Contradicted it starts at</th><th>What it covers</th></tr></thead><tbody>')
    tag = lambda t: '<span class="lab">' + t + '</span>'
    for key, (w, rank, meaning) in EV.tiers():
        up = EV.prior({'etype': key, 'erp': 100})['p0']; dn = EV.prior({'etype': key, 'erp': 0})['p0']
        used = sum(1 for p in c.specs if (c.specs[p].get('etype') or '').strip().lower() == key)
        marks = ('' if rank else ' ' + tag('added')) + (' ' + tag(f'{used} here') if used else '')
        place = str(rank) if rank else 'beyond the sixteen'
        o.append(f'<tr><td class="t"><code>{esc(key)}</code>{marks}</td><td>{w:.2f}</td><td class="u">{place}</td>'
                 f'<td>{f2(up)}</td><td>{f2(dn)}</td><td class="u">{esc(meaning)}</td></tr>')
    o.append('</tbody></table>')
    o.append('<p class="tot">The sixteen ranked rows are the wiki’s own table with its weights and its order. Two readings an auditor should have: the wiki gives one band, 0.85 to 0.80, for randomised trials and meta-analyses together, split here in the order it lists them; and the wiki has no row for a primary official record, so one was added and marked, because calling a Supreme Court holding a historical trend would be wrong. Classify what the sentence on the page asserts, not the instrument that produced it: “58 percent told a pollster X” is a published statistic, while “Americans believe X” inferred from the same poll is survey evidence and much weaker.</p>')
    o.append('<p class="form" id="evs"><span class="lab">EVS, shown and read by no score</span> the sum over a page&rsquo;s findings of ESIW × Linkage × ERQ × ERP/100</p>')
    o.append('<p class="blurb">Every Evidence Ledger also shows the wiki&rsquo;s Evidence Verification Score, at the end of each finding&rsquo;s line and as a total under the table. It is the wiki&rsquo;s own unbounded sum, with the row&rsquo;s linkage reading standing in for the wiki&rsquo;s relevance factor. It is shown for comparison and nothing reads it: no truth score, confidence or ranking on this site uses it. Unbounded is the point of showing it, because it tells apart a page resting on a body of replicated work (an EVS of 30) from one resting on a single uncorroborated claim (0.4), which a score capped between 0 and 1 cannot show. It is also why it is not used: an unbounded sum grows with every finding listed, and a score that grows with listing is the padding this site exists to stop.</p></section>')

    # ---------------------------------------------------------------- the owner's starting rule, the Score of a belief or claim
    shares = [c.stats(b)['tally']['share'] for b in c.beliefs if c.stats(b)['tally']['share'] is not None]
    moved = sum(1 for v in shares if abs(v - 0.5) > 0.005)
    o.append(sec('Counting every reason until it is argued down',
                 'The rule for belief strength, and the Score of every belief and claim page; the truth score is shown beside it, '
                 'in the panel the Score opens and in the readout, so the two can be compared. '
                 'The truth score above counts a reason only once something stands behind it, an argument on its page or a source '
                 'its page names: a reason with neither is worth exactly 0, which is why most pages read 0.50. This rule starts where the project\'s owner says belief strength should '
                 'start: count the truly independent reasons to agree and disagree, weigh how valid they are against each other, and '
                 'let the weight of one side against the other decide. A reason counts from the moment it is posted and is argued '
                 'down or up from there, and evidence can outweigh any argument with no ceiling. No vote enters it.',
                 a='tally'))
    o.append('<p class="form"><span class="lab">A reason or prediction weighs</span> (Truth + Argument score) × Linkage × Importance × Uniqueness, Argument score being its own page&rsquo;s Score</p>')
    o.append('<p class="form"><span class="lab">A finding weighs</span> the same × (1 + ESIW × ERQ × ERP/100), its evidence strength, unbounded</p>')
    o.append('<p class="form"><span class="lab">Independent reasons on a side</span> the sum of Uniqueness over its reasons</p>')
    o.append('<p class="form"><span class="lab">Score</span> weight for − weight against, signed, with no ceiling or floor</p>')
    o.append('<p class="form"><span class="lab">Share for, kept for comparison</span> the same weights with nothing read from beneath them, as (for + w × p0) / (for + against + w)</p>')
    o.append('<p class="blurb">The Score is the rule the project&rsquo;s owner gave (December 2026): every argument&rsquo;s truth, '
             'times its importance, its uniqueness and its linkage, each with a weight of its own, the reasons for added and the reasons against taken '
             'away, as a number free to range like a price and not as a percentage. An argument has a Score of its own, the same sum '
             'on its own page, and its linkage on the page that lists it turns that into what it adds there, so one argument can add '
             'much to one belief and little to another. Truth is added to that Score in each row so that a claim with nothing yet argued '
             'under it still counts from the day it is posted; without it every claim at the foot of a tree would score 0, and so '
             'would everything above it. A finding weighs 1 + evidence strength times what a reason does. Each of the five factors '
             '(logical validity, verification, linkage, importance, uniqueness) has a weight of its own for each kind of question, so '
             'that a factor which turns out to matter more for, say, predictions than for questions of value can count for more there. '
             'Linkage, importance and uniqueness are raised to their weights, and the weights of logical validity and verification set '
             'how much each counts inside Truth. Every weight is 1 today, which leaves every factor as it stands, and each belief page shows the weights for its kind of question under its reasons. '
             'Uniqueness is automatic until somebody argues it: reasons on one side whose wording is nearly identical share the worth of one, '
             f'so two of them count half each and three a third each (the bar is a <a href="#equivalency">wording similarity</a> of {MERGE:.2f}, '
             'the one that marks two pages as probably one), and '
             + ('the first reason filed on a uniqueness page that one of them is a new point ends that for it. ' if 'uniqueness' in TALLY.FROM_THE_DAY else
                'a uniqueness page, once argued, replaces that. ') + 'The same point in '
             'different words counts in full each time until somebody argues the overlap. '
             'On the page a row reads Truth, Argument score, Linkage, Importance and Uniqueness, ending in its Total score; linkage and '
             'importance belong to that one use of the argument, so the same argument has separate ones on every belief that lists it. A claim '
             'argued far enough below 0 counts against the side it was filed on. With nothing filed a page reads 0.</p>')
    o.append('<p class="blurb">On a belief or claim page each reason, finding and prediction has these factors on the line under it, '
             'ending with what it weighs (a finding&rsquo;s evidence strength is its Strength, 1 + ESIW × ERQ × ERP/100), and the '
             'weights on each side add up to what the Score&rsquo;s working says that side weighs. A claim listed more than once on '
             'one side counts once, where it weighs most, and its other listings weigh 0, as the truth score counts it once at its '
             'strongest reading. '
             'Every factor is read from a page or a labelled starting value, as everywhere else on this site, so a reason argued '
             'false weighs almost nothing and a reason a uniqueness page shows repeats another adds almost nothing. What it leaves out '
             'of the truth score&rsquo;s rule is the (2 × Truth − 1) that makes an unargued reason worth 0 and the confidence that '
             'zeroes a reason with no work behind it. A truth score never reads this number: what a page passes up to the truth score of '
             f'a page that lists it is its own truth score. As a share, it moves {moved} of the {len(shares)} beliefs with anything listed '
             'away from an even split. Which choices to act on is a different question, answered by costs and benefits across the '
             'interests at stake, in each page&rsquo;s cost-benefit section. <a href="compare.html">Where counting every reason and the truth score disagree</a>.</p>')
    pairs = [(c.stats(b)['truth'], c.stats(b)['tally']['share']) for b in c.beliefs if c.stats(b)['tally']['share'] is not None]
    off = lambda v: abs(v - 0.5) > 0.005
    flat = sum(1 for t, _ in pairs if not off(t))
    both = [(t, v) for t, v in pairs if off(t) and off(v)]
    same = sum(1 for t, v in both if (t > 0.5) == (v > 0.5))
    only = sum(1 for t, v in pairs if not off(t) and off(v))
    held = sum(1 for b in c.beliefs if c.stats(b).get('raw') is not None and c.stats(b)['raw'] - c.stats(b)['truth'] > 0.005)
    o.append('<p class="blurb" id="compared"><b>How the two compare, and why this one leads.</b> '
             f'Of the {len(pairs)} beliefs with anything listed, the truth score reads an even split on {flat}. '
             f'Where both rules move away from an even split ({len(both)} beliefs), they point the same way on {same}. '
             f'On {only} more, counting every reason gives a reading where the truth score has none yet. '
             'Because the two agree where both can speak, and counting every reason can also speak where the truth score cannot, it '
             'is the Score each belief and claim page leads with, and the truth score is shown beside it once the Score is opened. '
             'It feeds no truth score: what a page passes up to the truth score of '
             'the pages above it is its own truth score, so a claim with nothing argued or sourced on its page still adds nothing to '
             'its parent&rsquo;s truth score, though its parent&rsquo;s Score counts it from the moment it is listed.</p>')
    n, alike, apart = c.tracker_agrees()
    if n:
        o.append('<p class="blurb" id="reason-tracker"><b>Another site&rsquo;s rule, run over the same entries.</b> '
                 f'<a href="{TRACKER_RULE}">Reason Tracker</a> averages the reasons where a Score adds them up, so six unquestioned reasons with '
                 'none against come to what one does there, and a claim with nothing filed on it scores 1. What is run here is the simplified form '
                 'that site publishes, in which a reason argued below 0 counts for the other side; in its full rule such a reason counts for '
                 'nothing, unless it is marked as one that can flip. '
                 f'Over the {n} beliefs with anything listed it comes out on the same side as the Score on {alike} and on the opposite side on '
                 f'{apart}; on the rest, one or both read zero. Its number for each belief is beside the truth score and the share for, in '
                 '<a href="compare.html">Where counting every reason and the truth score disagree</a>. '
                 'No number here reads it.</p>')
    n, crossed = c.limit_moves()
    o.append('<p class="blurb" id="unexamined"><b>A limit on unexamined reasons.</b> A reason counts from the day it is posted, so a handful of bare '
             'sentences can carry a belief a long way. The column headed Score, limited, on the same list holds them down: the reasons on a side with no '
             'source and nothing filed on their own page come to B / (1 + B) together, where B is what they weigh now, which is always less than one full '
             'reason. Everything else counts as it does in a Score. '
             + (f'Over the {n} beliefs with anything listed, that puts {crossed} on the other side of zero. ' if n else '') + 'No number here reads it.</p>')
    # the linkage a Score multiplies by: counted, beside the linkage page's own truth
    counted = [p for p in c.specs if c.link_counts(p) and c.stats(p)['nagree'] + c.stats(p)['ndis'] > 0]
    fell = sum(1 for p in counted if c.stats(p)['truth'] - c.stats(p)['score'] > 0.005)
    listing = CONST['UNARG'] * CONST['DEFLINK'] * CONST['DEFIMP'] * CONST['DEFUNIQ']
    still = sum(1 for p in counted if abs(c.stats(p)['truth'] - EV.prior(c.specs[p], CONST['K'])['p0']) <= 0.005)
    low = min((c.stats(p)['score'] for p in counted), default=1.0); high = max((c.stats(p)['score'] for p in counted), default=1.0)
    o.append('<p class="blurb" id="linkage-counted"><b>A linkage is counted the same way.</b> Whether a reason bears on the claim it is filed '
             'under is a question of logic: is it about the same subject, does it answer the claim as stated or a changed version of it, '
             'and would the claim have to move if the reason were true. No finding settles that, so under the rule that counts a reason only '
             'once something stands behind it, an objection to a link could be filed and move nothing. In a Score, then, a linkage counts '
             'every reason filed on its linkage page from the moment it is posted. Being listed under the claim counts as one reason nobody '
             'has argued yet that the reason bears on it, and each reason filed for or against that weighs what a reason weighs in any Score: '
             '<span class="form">Linkage = (weight for + listing × start) ÷ (weight for + weight against + listing)</span>, with the listing at '
             f'{f2(listing)}, what one reason nobody has argued weighs, and the start at {f2(CONST["DEFLINK"])}. '
             'A linkage nobody has questioned reads where it starts; one objection nobody has answered halves it; a reason filed for the link '
             'raises it again. '
             '<span id="helping-arguments">A linkage page can also list the necessary helping arguments of its reason, the claims that have to be '
             'true before the reason bears on the conclusion. Each is counted the same way over everything filed on its own page, '
             'with a start of 1, and the linkage is the lower of its own count and the weakest of those: '
             '<span class="form">Linkage = min(count above, weakest helping argument)</span>. One nobody has questioned holds nothing down. '
             'Whether the reason needs a helping argument at all is argued on that listing&rsquo;s own linkage page, and the hold loosens as people show it does not: '
             '<span class="form">hold = 1 - its Linkage x (1 - its own count)</span>.</span> '
             + (f'Of the {len(counted)} linkage pages with a reason filed on them, the rule that waits for an argument leaves {still} exactly where '
                f'they started; counted this way, {fell} read lower, from {f2(low)} to {f2(high)}. ' if counted else '')
             + 'A truth score keeps the linkage page&rsquo;s own truth, which the linkage page shows beside its Score. A work&rsquo;s linkage to a '
             'belief and a reason&rsquo;s linkage to an interest are not multiplied into any Score, so those pages keep the rule that counts '
             'a reason once it is argued.</p>')
    o.append(factor_counts(c, f2, CONST))
    o.append('</section>')

    # ---------------------------------------------------------------- the two parts of a truth score
    K = CONST['K']
    parts = {p: VW.truth_parts(c, p, K) for p in c.specs}
    argued = sum(1 for t in parts.values() if t['argued']); verified = sum(1 for t in parts.values() if t['verified'])
    both = sum(1 for t in parts.values() if t['argued'] and t['verified'])
    o.append(sec('The two parts of a truth score',
                 'A truth score rests on two kinds of support, and the Scores list gives each a column of its own under the heading '
                 'Truth, with the Total after them. Logical validity is the argument-based score and verification is the test-based '
                 'score. The Total is the truth score: their weighted average.', a='parts'))
    o.append('<table class="plain"><thead><tr><th>The page</th><th>Logical validity</th><th>Its weight, a</th><th>Verification</th><th>Its weight, v</th></tr></thead><tbody>'
             '<tr><td class="t">names no source</td><td class="u">(PRO + 0.5 × k) / (PRO + CON + k)</td><td class="u">PRO + CON + k</td><td class="u">FOR / (FOR + AGAINST)</td><td class="u">FOR + AGAINST</td></tr>'
             '<tr><td class="t">names a source</td><td class="u">PRO / (PRO + CON)</td><td class="u">PRO + CON</td><td class="u">(FOR + w × p₀) / (FOR + AGAINST + w)</td><td class="u">FOR + AGAINST + w</td></tr>'
             '</tbody></table>')
    o.append('<p class="form"><span class="lab">Total, the truth score</span> (a × Logical validity + v × Verification) / (a + v)</p>')
    o.append('<p class="blurb">PRO and CON are the weight of the reasons for and against; FOR and AGAINST are the weight of the findings and '
             'predictions. Logical validity weighs the reasons and verification weighs what has been tested. A page has one starting point, '
             'and it sits in one part so that nothing is counted twice: in verification when the page names a source, because a source is '
             'evidence and not argument, and otherwise in logical validity, where it is the even split with weight k. The Total is the '
             'average of the two parts by their weights, so it is never above both or below both, and worked out it is the one share '
             '(POS + w × p₀) / (POS + NEG + w). A part with nothing behind it reads 0.50 in grey with weight 0, so the Total equals the '
             'other part. A part with little behind it can read far from 0.50 and still move the Total little, which is why the Scores '
             'list gives each part&rsquo;s weight under it. Logical validity reads no higher than the weakest premise the claim depends '
             'on. The weights are set in one place (truth_parts in score_reference.py), where a plain midpoint is the other setting; on '
             'these pages the midpoint would move every score halfway to 0.50 at every level, because a part nobody has filled in would '
             'still count as 0.50. '
             f'In this build, {argued:,} of {len(parts):,} pages have a reason that carries weight, {verified:,} cite a source or have a scored '
             f'finding or prediction, and {both:,} have both. <a href="all.html">The Scores list, with both parts and the Total for every page</a>.</p></section>')

    # ---------------------------------------------------------------- how much a belief matters
    imps = {b: VW.importance(c, b) for b in c.beliefs}
    listed = sum(1 for v in imps.values() if v); worked = sum(1 for v in imps.values() if v and v['argued'])
    o.append(sec('How much a belief matters', 'The importance a belief is given, by the rule an importance page already uses.', a='importance'))
    o.append('<p class="form"><span class="lab">Importance of a belief</span> the highest validity among the interests listed on its page, on either side</p>')
    o.append('<p class="blurb">A row&rsquo;s importance page scores the most valid interest the row speaks to. A belief is given the same '
             'reading from the interests listed on its own page, for supporters and for opponents alike, because an interest is at stake whichever '
             'side holds it. It is left blank when no interest with a page of its own is listed, and shown in grey while the leading interest&rsquo;s own page has '
             'nothing argued on it. It says whether what is at stake deserves weight, not how much is at stake: size is what the costs and '
             f'benefits carry. In this build, {listed} of the {len(imps)} beliefs list an interest with a page of its own, and on {worked} of them the leading '
             'interest has been argued. A claim used as a reason has no importance of its own: its importance and its linkage belong to each '
             'page it is used on, and the Scores list shows them use by use. A topic&rsquo;s importance, on its page&rsquo;s metrics line, is the '
             'highest of these among the beliefs filed directly under the topic, grey while the interest behind it has nothing argued and '
             'left off the line when none of those beliefs lists an interest; no other number reads it.</p></section>')

    # ---------------------------------------------------------------- a recorded outcome, shown beside the truth score
    readings = [c.stats(b).get('outcome') for b in c.beliefs]
    weighing = sum(1 for r in readings if r and r['up'] + r['down'] > 0)
    news_w, record_w = (2 * EV.prior({'etype': e}, CONST['K'])['p0'] - 1 for e in ('news', 'record'))
    o.append(sec('Counting what has happened',
                 'Once a report of what happened is recorded for one of a belief’s predictions, its Score counts it first, and the '
                 'readout shows the truth score counted the same way beside the truth score. In the truth score a recorded outcome is one '
                 'more row: a single report passes a small fraction of its weight to the prediction, and the prediction passes less to the '
                 'belief, where every poll and forecast filed before the event still counts in full. So an election that has been held '
                 'would leave the page that forecast it where the polls left it. This uses the rule probability gives: once what a belief '
                 'predicted has been observed, the observation is counted first, and evidence that only predicted the answer adds nothing '
                 'to the part it settles.',
                 a='outcome'))
    o.append('<p class="form"><span class="lab">A record of what happened weighs</span> max(0, 2 × Truth − 1) × Linkage, from the finding&rsquo;s own page and its line on the prediction&rsquo;s page</p>')
    o.append('<p class="form"><span class="lab">Toward the belief</span> the strongest of Linkage × happened (a prediction that follows if it is true) and Linkage × did not (one that follows if it is false)</p>')
    o.append('<p class="form"><span class="lab">Against the belief</span> the same with the two cases swapped</p>')
    o.append('<p class="form"><span class="lab">Settled</span> toward − against, over all the page&rsquo;s predictions</p>')
    o.append('<p class="form"><span class="lab">The Score</span> rest × (weight for − weight against) + (up − down) × everything filed, where rest = 1 − up − down: what happened takes the settled part of all the weight on the page to the side it came out on</p>')
    o.append('<p class="form"><span class="lab">The truth score, counting it first</span> the same, with the truth score in place of the count</p>')
    o.append('<p class="blurb">Only a finding posted as a report that a prediction came true, or that it did not, is read; the two forms on '
             '<a href="predictions.html">the predictions page</a> post exactly that. Any other finding on a prediction&rsquo;s page is '
             'evidence about whether it will happen, and stays with the truth score. A record is a claim with a page like any other, so its '
             f'kind of source sets where it starts (a news report {f2(news_w)}, an official record {f2(record_w)}, when every report agrees), '
             'a record argued down settles less, one corroborated settles more, and one argued false settles nothing: a report that was wrong '
             'does not show the opposite happened. A record that names no kind of source weighs nothing until it does. The strongest record '
             'and not the sum, because one event recorded under two predictions is still one event; records that disagree cancel as far as '
             'the weaker one goes, wherever on the page they were posted.</p>')
    o.append('<p class="blurb">What this leaves out of the truth score&rsquo;s rule, for a record and for the prediction it settles, is '
             'confidence, importance and uniqueness. Two limits follow, and they are the reason it leads the Score '
             'and not the truth score a page passes up. A prediction&rsquo;s Linkage is the only guard against a familiar mistake: a prediction that follows from the '
             'belief and came true is counted as if nothing else could have produced it, until somebody files a reason against the link on '
             'its linkage page. The Linkage is the one the belief&rsquo;s page shows on the prediction&rsquo;s line '
             '(<a href="#linkage-counted">counted</a> with every reason filed on the linkage page), so one objection nobody has answered '
             'halves what the result settles, and a link nobody has questioned is counted in full. Each page says when that is the case. And one Linkage discounts both what '
             'a prediction&rsquo;s coming true shows and what its failing shows, because the linkage page is the only place either is argued. '
             f'No other number on the site reads it. Today {count_words(weighing)} belief{"" if weighing == 1 else "s"} '
             f'{"has" if weighing == 1 else "have"} a recorded outcome that weighs anything, and {"its" if weighing == 1 else "their"} '
             'Score counts it first.</p>')

    # ---------------------------------------------------------------- confidence
    ks = sorted((c.conf.of(p) for p in c.specs))
    o.append(sec('Confidence: how much a score has earned the right to count',
                 'A score means nothing until the work behind it has been done, and then means more and more as it is done. Confidence multiplies what a page passes to any page above it: at 0 a claim moves its parent not at all, however true it looks. It is deliberately not a cap on the page’s own truth score. Truth is what the arguments say; confidence is how much to bet on it.', a='confidence'))
    o.append('<table class="plain"><thead><tr><th>Component</th><th>Weight</th><th>What it measures</th></tr></thead><tbody>')
    for name, why in [
        ('grounding', 'Whether this claim is actually established, taking the better of its own cited source and the average confidence of the claims argued beneath it. Recursive, and the reason a tree of bare assertions scores near zero however many rows it lists.'),
        ('two_sided', 'Whether anyone has argued the other side at all. Not applicable to an importance page, which has no sides by design.'),
        ('scrutiny', 'Of the multipliers on each row, how many have been argued on a page of their own rather than resting on a starting constant. A page with nothing on it still reads its constant, so it counts only once a reason or an interest is on it.'),
        ('breadth', 'How much has been brought to bear. Saturating, so volume never overtakes reasoning quality.'),
        ('depth', 'How far down the tree goes.'),
        ('sourcing', 'Of the findings cited on this page, how many cite a source and say what kind of source it is. An uncategorised citation is a reference, not a verification.'),
        ('testability', 'Of the predictions listed, how many are dated and have a linkage page arguing how diagnostic they are. This counts whether anything has been put on the linkage page, because confidence never reads a score. The line under a belief page’s Testable Predictions table counts something close but different: predictions that are dated and whose linkage reads 0.50 or more, the labelled constant included. Both say which they count.'),
    ]:
        w = CF.STRUCTURAL[name]
        o.append(f'<tr><td class="t"><strong>{esc(name.replace("_", " "))}</strong></td><td>{w:.2f}</td><td class="u">{esc(why)}</td></tr>')
    o.append('</tbody></table>')
    o.append(f'<p class="tot">Components that do not apply to a page are dropped and the rest renormalised, so a page is never punished for a signal its shape cannot carry. Across these {len(c.specs)} pages confidence runs from {f2(ks[0])} to {f2(ks[-1])}, mean {f2(sum(ks) / len(ks))}. The wiki also lists behavioural signals: up and down votes, weekly visitors, dwell time, edit frequency, duplicate submission attempts, per-argument evaluation responses, and the standard deviation of a score over time. None of them is read here: votes are shown and never scored, visits are not counted, and how a Score has moved is shown on its page as Score History and read by the test of <a href="#consensus">consensus</a> below. All seven carry weight zero and are reported as having no data rather than scored as zero. Wire them up and they take weight from the structural components.</p></section>')

    # ---------------------------------------------------------------- consensus
    o.append(sec('Consensus: a settled Score that enough people have tested', 'A belief has reached consensus when it passes all five tests. It is not a measure of agreement, no score reads it, and a belief can reach it with a Score below zero.', a='consensus'))
    T = CONS.TESTS
    o.append('<table class="plain"><thead><tr><th>Test</th><th>Passed at</th><th>How it is counted</th></tr></thead><tbody>'
             + ''.join(f'<tr><td class="t"><strong>{esc(T[k][0])}</strong></td><td>{need}</td><td class="u">{how}</td></tr>' for k, need, how in (
                 ('settled', f'{CONS.DAYS} days', f'Counting back from the day this copy of the site was made from, the days over which the Score moved by no more than {pct(CONS.SWING)} of everything filed on the page, for and against together. A Score of 4 with 40 points filed has settled if it stayed within 4 points. A new reason on a page with little filed starts the count again.'),
                 ('people', f'{CONS.PEOPLE} people', 'Accounts that filed a reason, a finding or a prediction on the page, on one beneath it, or on the linkage, importance or uniqueness page of any of those. A definition, a value or a work tests nothing and is not counted, and neither is what is filed on a more general or a similar belief. An entry that names nobody is the maintainer&rsquo;s. One added anonymously counts for no one. Text drafted with AI tools counts for the person who filed it.'),
                 ('diversity', f'{pct(CONS.SHARE)} or less', 'The entries the busiest of those accounts added, over all of those entries. It cannot see whether two accounts are one person, or whether five people think alike.'),
                 ('sources', pct(CONS.SOURCES), 'Of the findings on the page and beneath it, those whose listing carries the day the source was checked. Sometimes that was a record or an abstract of the source and not its full text.'),
                 ('reasons', pct(CONS.REASONS), 'Of the reasons listed on the page, those with at least one reason or finding on their own page, for or against.'),
             )) + '</tbody></table>')
    o.append('<p class="blurb"><b>What makes it stronger.</b> Two figures are shown with no bar, because consensus is improved by them and not made '
             'of them: the linkages argued on their own pages, and the independent studies cited beneath the belief (randomized trials, meta-analyses '
             'and observational studies, each study once however many findings cite it; a working paper and the article it became count as two unless a citation ties them), with how many were blind. A study is called blind only where '
             'the study itself says that the people taking part, or the people judging the result, did not know who was in which group.</p>')
    o.append('<p class="blurb"><b>The five bars are this site&rsquo;s judgment.</b> Nothing outside it sets them. A steady Score alone is not '
             'enough, because the Score of a page nobody visits is the steadiest of all. Past Scores come from the <a href="reading.html#history">Score History</a>, which counts every day by the rule the site uses now, '
             'so a change to the rule does not read as people changing their minds.</p></section>')

    # ---------------------------------------------------------------- every check on one argument
    o.append(sec('Every check an argument goes through', 'Each one looks at a different way an argument can fail. Those marked Yes change a Score, on the page the argument is listed on or on a page above it.', a='every-check'))
    o.append('<table class="plain"><thead><tr><th>Check</th><th>What it asks</th><th>Changes the Score</th></tr></thead><tbody>'
             + ''.join(f'<tr><td class="t"><a href="#{at}">{name}</a></td><td class="u">{ask}</td><td>{moves}</td></tr>' for name, at, ask, moves in (
                 ('Logical validity', 'parts', 'Do the reasons for it outweigh the reasons against it?', 'Yes'),
                 ('Verification', 'parts', 'Do its findings and its predictions bear it out?', 'Yes'),
                 ('Strength of evidence', 'starts', 'What kind of source is it, how many times has the result been repeated, and how often did it hold?', 'Yes'),
                 ('Linkage', 'linkage-counted', 'If it were true, would it strengthen or weaken this claim? Is it about the same subject, and does it answer the claim as stated?', 'Yes'),
                 ('Importance', 'importance-page', 'How much does what it says matter here?', 'Yes'),
                 ('Uniqueness', 'uniqueness-counted' if 'uniqueness' in TALLY.FROM_THE_DAY else 'compared', 'Does it repeat another reason on the page?', 'Yes'),
                 ('A fallacy somebody has named', 'checks', 'Does it commit a named fallacy? Anyone can file that as a reason, on the argument&rsquo;s own page or on its linkage page, and anyone can answer it there.', 'Yes'),
                 ('A fallacy the wording suggests', 'checks', 'Does it use a phrase that often marks a fallacy? The page asks, and people argue the answer.', 'No'),
                 ('Structural checks', 'checks', 'Does it lead back to itself, rest only on authority, or stand unanswered?', 'No'),
                 ('Confidence', 'confidence', 'How much work stands behind it? That sets how far it moves the truth of the claim it is listed under.', 'Yes'),
                 ('What would change the answer', 'sensitivity', 'If this one claim were settled, how far would the belief move?', 'No'),
                 ('Consensus', 'consensus', 'Has the Score settled, with enough different people testing it?', 'No'),
             )) + '</tbody></table><p class="goes"><a href="algorithms.html">Algorithms that promote good ideas and demote bad ones &rarr;</a></p></section>')

    # ---------------------------------------------------------------- sensitivity and rank
    o.append(sec('What would change the answer', 'On every belief and claim page, each claim beneath it is held at false and then at true, one at a time, and the whole graph is recomputed.', a='sensitivity'))
    o.append(f'<p class="blurb">The sweep reaches {DEPTH} levels below a page, and every page says so along with how many pages sit deeper than that. The flip point, where a page crosses {f2(FLIP)} and the conclusion changes sides, is found by bisection to {STEPS} places rather than by algebra, because a closed form would be a second implementation of the rule and would drift from the first. An input that moves a page by less than {INERT:g} is reported as inert: nothing anyone could learn about it changes the answer. A second sweep holds the input’s confidence at 1, which is what it would be worth once the work behind it is finished, and the gap between the two sweeps is the value of doing that work.</p>')
    o.append('<p class="blurb"><strong>What it does not do.</strong> This is one input at a time. It finds single points of failure and it cannot see three assumptions each moving a little in the same direction, which is how correlated assumptions actually fail. The three widest inputs are also pushed against the belief together, which is a gesture at the problem rather than a solution to it. Reading a robust column here as “the conclusion is safe” is the mistake this paragraph exists to prevent.</p></section>')

    rr = c.rank
    o.append(sec('ReasonRank: how much depends on a claim', 'The network half of the algorithm the project is named for, which is a different question from whether a claim is true.', a='reasonrank'))
    o.append(f'<p class="blurb">A walk starts evenly at the {len(rr.seeds)} beliefs and steps from each page to the pages it reads, choosing among rows in proportion to Linkage × Importance × Uniqueness, with a {rr.d} chance of stepping on rather than restarting at a belief. ReasonRank is the share of that walk arriving at a page; it sums to 1 across the corpus and converged here to a residual of {rr.residual:.1e}. The truth of the claim being ranked is deliberately absent, so a page does not drop out of the queue at the moment it is proved false, and confidence is absent, because a page nobody has started is exactly what the ranking exists to find. Work value is ReasonRank × (1 − confidence): high rank with the work done is a settled foundation, high rank with the work undone is the next week an analyst should spend.</p></section>')

    # ---------------------------------------------------------------- duplicates
    sim = c.sim; rep = sim.report(); pairs = rep['shown']
    o.append(sec('Computed equivalency, and what it gets wrong', 'The wiki splits the equivalency score into a computed half and an argued half. The argued half is the equivalence page. This is the computed one.', a='equivalency'))
    o.append('<p class="tot"><a href="grouping.html">How claims are grouped and placed</a> puts this beside the rest of the grouping and placement, with live examples.</p>')
    day, counted, _, _ = kept()
    o.append(f'<p class="blurb">Two lexical signals over the claim text, each weighted by how rare it is (inverse document frequency) and averaged: overlap of content words, and cosine over character {NGRAM}-grams. How rare each word and each run of letters is was counted once, over the {counted:,} claims the site had on {day}, and is kept in <a href="data/{KEPT}">data/{KEPT}</a>. So a claim filed on one page never changes how alike two reasons on another page read, and counting it again is a <a href="#recounts">change in how Scores are counted</a>. Pairs above {f2(FLAG)} are flagged for a human to read; above {f2(MERGE)} they are probably one page. It measures wording, not meaning. It will flag two claims that share a long subject phrase and say different things, and it will miss two claims that share no words and say the same thing.</p>')
    o.append(f'<p class="blurb"><strong>It changes no score and cannot.</strong> The wiki blends the computed and argued halves with weights set by a validity comparison argument. No such argument exists, so the computed weight is 0 and the argued page decides, which is the same rule as everywhere else here: an input nobody has argued counts nothing. The same goes for the uniqueness multiplier. The wiki defines it as one minus the highest similarity to any other row, computed; in a truth score this site leaves it presumed distinct and flags the overlap instead, because a number that silently discounts an argument and has no page behind it cannot be audited, and every other number on this site is a link to the page that argues it. A page&rsquo;s Score is the one place wording counts before anyone argues it: <a href="#tally">reasons on one side whose wording is nearly identical share the worth of one there</a>, and each such reason shows its Uniqueness on its line.</p>')
    if pairs:
        NONE_ARGUED = '<span class="c">nobody has argued the overlap</span>'
        o.append('<table class="plain"><thead><tr><th>One claim</th><th>The other</th><th>Alike</th><th>Same page</th><th>Argued</th></tr></thead><tbody>')
        for r in pairs[:12]:
            same = ', '.join(H.a(p, c.short(p, 40)) for p in r['shared_parent']) or '<span class="c">no</span>'
            argued = (H.a(r['equiv'], 'equivalence page') if r['equiv'] else '') + (' ' + H.a(r['uniq'], 'uniqueness page') if r['uniq'] else '')
            o.append(f'<tr><td class="t">{H.a(r["a"], c.brief(r["a"])[0])}</td><td class="t">{H.a(r["b"], c.brief(r["b"])[0])}</td>'
                     f'<td>{f2(r["ces"])}</td><td class="u">{same}</td><td class="u">{argued or NONE_ARGUED}</td></tr>')
        o.append('</tbody></table>')
        o.append(f'<p class="tot">{rep["total"]} pairs flagged out of {rep["claims"]} claims'
                 + (f', of which the {len(pairs)} most alike are shown and {rep["hidden"]} are not' if rep['hidden'] else '')
                 + f'. {rep["unguarded"]} sit on the same page with no uniqueness page between them, which is the '
                   'live padding risk: each is scored as if it made a point the other did not. A word carried '
                   'by almost every claim is skipped when looking for pairs, because the score is weighted by '
                   'how rare a word is and such a word carries no weight in it; a word that is merely common '
                   f'is not skipped. {rep["candidates"]:,} pairs share at least one such word and '
                   f'{rep["compared"]:,} of them were scored in full'
                 + (f'; {len(rep["unreached"])} claims were left unexamined at the working limit of '
                    f'{rep["paircap"]:,} candidate pairs' if rep['unreached'] else ', which covered every claim')
                 + '.'
                 + (f' {rep["one_group"]:,} more pairs above the flag are two parts of one group&rsquo;s page (two of its interests, '
                    'the claims tying them to the group, or findings under two different ties) and are not listed: they read alike '
                    'because each names the group and the people it is compared with, and no page weighs them side by side.'
                    if rep.get('one_group') else '')
                 + (f' {rep["reasons"]:,} more are a reason and the claim it argues, which share their subject and are never weighed '
                    f'side by side; such a pair is listed only at {MERGE:.2f} or more, where the reason says the claim again.'
                    if rep.get('reasons') else '')
                 + (f' {rep["helping"]:,} more are an argument or its conclusion and a helping argument listed for that step, which '
                    f'names the subject of both and is never weighed beside either; such a pair is listed only at {MERGE:.2f} or more.'
                    if rep.get('helping') else '')
                 + '</p>')
    else:
        o.append('<p class="tot">Nothing in this corpus is above the flag.</p>')
    o.append('</section>')

    # ---------------------------------------------------------------- costs and benefits
    o.append(sec('Costs and benefits', 'What the cost-benefit table on a belief page computes from what is typed into it.', a='cba'))
    o.append('<p class="form"><span class="lab">Expected value of a row</span> the typed estimate × Likelihood, where Likelihood is the truth score of the cost or benefit&rsquo;s own page</p>')
    o.append('<p class="form"><span class="lab">Net</span> the expected values of the benefits minus those of the costs, added up within each unit of measure</p>')
    o.append('<p class="blurb">The estimate is typed in the row&rsquo;s own units (dollars, lives, hours) with, where the author gives one, a low and a high end; each end is multiplied by the same Likelihood. An estimate with no unit has no expected value and enters no net. Net by unit adds the rows within each unit and never across units, so a page priced in more than one unit has no single net; benefit to cost is given only beside a single net. Who gains, who pays adds the same expected values by the interest each row names as the one that collects or pays it.</p>')
    o.append('<p class="blurb"><strong>What a net leaves out.</strong> A net needs an estimate on both sides in the same unit, because a side nobody has priced is not worth 0, and a total with no estimate behind it is blank. Where only some of a side has an estimate, the total covers those, and the net says how many rows it leaves out, those with no estimate apart from those whose estimate has no unit. The band under a net takes every benefit at its low end and every cost at its high end for the bottom, and the reverse for the top, and a row with no range adds its single figure at both ends, which is why the page counts how many rows state one.</p>')
    o.append('<p class="blurb"><strong>Not computed.</strong> The wiki&rsquo;s likelihood (<code>docs/wiki/Likelihood_Of_Cost_And_Benefits.md</code>, <code>docs/ALGORITHMS.md</code> section 11) is a winning estimate among several competing ones, each argued, with a status and a confidence interval. Here there is one estimate per row, and its likelihood is simply its page&rsquo;s truth score: a cost nobody has argued is taken at 0.50.</p></section>')

    # ---------------------------------------------------------------- objective criteria
    o.append(sec('Objective criteria', 'The yardsticks on a belief page: measurements both sides agree to in advance, named before anyone reads them.', a='criteria'))
    o.append('<p class="form"><span class="lab">Score of a criterion</span> the truth score of the criterion&rsquo;s own page, argued like any other claim</p>')
    o.append('<p class="blurb">Validity (does it measure what is claimed), Reliability (would two observers get the same reading), Linkage (how directly the reading bears on the belief) and Importance (how much the conclusion moves once the reading is in) are labels typed by the author. Nothing reads them, and no criterion row is counted in the belief&rsquo;s truth score. Latest reading is a sourced number somebody has found, and its column is shown once a criterion on the page has one. A good criterion is one where the reading that would strengthen the belief and the reading that would weaken it differ: one both sides expect to come out the same way tests nothing.</p>')
    o.append('<p class="form"><span class="lab">A criterion that fails</span> its Validity or Linkage typed Low, or its own page argued below 0.50; a Low Reliability does not count</p>')
    o.append('<p class="blurb">Every page should name at least one, because a list of yardsticks the belief passes, with no example it fails, does not show a reader where the line is. A page with criteria and none that fails is asked for one under What this page needs right now and noted in its structural checks. Neither moves a score.</p></section>')

    # ---------------------------------------------------------------- categories of cost and benefit
    crow = [r for b in c.beliefs for r in VW.cba_rows(c, b) if r['unit']]
    per = {n: sum(1 for r in crow if r['category'] == n) for n in VW.CATEGORY_NAMES}
    o.append(sec('Categories of cost and benefit', 'Every cost and benefit is filed under a category by the unit it is counted in, and by nothing else.', a='categories'))
    o.append('<table class="plain"><thead><tr><th class="rk">#</th><th>Category</th><th>Filed here when</th><th>Words looked for in the unit</th></tr></thead><tbody>')
    for i, (name, when, words, where) in enumerate(VW.RULES, 1):
        shown = ' · '.join('<code>' + esc(w) + '</code>' for w in VW.rule_words(words))
        o.append(f'<tr><td class="rk">{i}</td><td class="t"><strong>{esc(name)}</strong></td><td class="u">{esc(when)}'
                 + (', and only there' if where == 'start' else '') + f'</td><td class="u">{shown}</td></tr>')
    o.append(f'<tr><td class="rk">{len(VW.RULES) + 1}</td><td class="t"><strong>{esc(VW.OTHER)}</strong></td><td class="u">none of the rules above matches</td><td class="u"></td></tr>')
    o.append('</tbody></table>')
    o.append('<p class="blurb">The rules run in the order shown and the first that matches wins. What the number counts comes first (a currency, '
             'lives, a stretch of time), because a dollar figure about schools still adds only to other dollar figures; what the row is about '
             'comes after. A word ending in a hyphen matches anything that starts with it. A unit no rule recognises is filed under Other rather '
             'than guessed at, and the fix for a row filed wrongly is a clearer unit or a word added to this list, both of which anyone can '
             'propose. In this build: ' + ', '.join(f'{esc(n)} {per[n]}' for n in VW.CATEGORY_NAMES if per[n]) + f', of {len(crow)} rows with a unit. A row with none is in no category.</p>')
    o.append('<p class="form"><span class="lab">Totals for a category</span> the number of benefits and of costs; expected values added only among rows that share a unit</p>')
    o.append('<p class="blurb">Counts always add. Expected values do not add across units, so a category whose rows are priced in more than one '
             'unit has no total, and the page says how many units it holds. The most likely benefit and the most likely cost of a belief are the rows '
             'with the highest likelihood on each side; rows in different units cannot be ranked by size, so size never breaks a tie. '
             '<a href="costs.html">Every belief by cost and benefit</a>.</p></section>')

    # ---------------------------------------------------------------- play money
    o.append(sec('Play money: shares and bets', 'What the investing and betting views compute. None of it is read by any score: the scorer '
                 'publishes scores and the ledger reads them, never the other way round.', a='market'))
    o.append('<p class="form"><span class="lab">A share for</span> costs the page&rsquo;s truth score, in play dollars</p>')
    o.append('<p class="form"><span class="lab">A share against</span> costs 1 − the truth score</p>')
    o.append('<p class="form"><span class="lab">A holding is worth</span> the amount put in ÷ the price paid × today&rsquo;s price</p>')
    o.append('<p class="form"><span class="lab">A sale pays</span> the shares sold × that day&rsquo;s price; its gain is that minus the same share of what the holding cost</p>')
    o.append('<p class="form"><span class="lab">A bet pays</span> the stake × the whole pool ÷ the money on the side that was right</p>')
    o.append('<p class="form"><span class="lab">A bet on a Score pays</span> the stake + the stake × the money on the side that was wrong ÷ the money on the side that was right</p>')
    def ruled(a, name, *points):
        """A rule taken apart: a heading, and what each point of it says beside its name."""
        return (f'<h3 class="sub" id="{a}">{name}</h3><dl class="readout">'
                + ''.join(f'<dt>{point}</dt><dd>{says}</dd>' for point, says in points) + '</dl>')
    o.append(ruled('shares', 'A share, and a bet on a prediction',
        ('An account', f'Every account starts with {MARKET.START:,.0f} play dollars, and the smallest stake is {MARKET.MIN_STAKE:,.0f}.'),
        ('A share', 'An investment buys shares in a claim at that day&rsquo;s price, which is written in the ledger beside the amount. Money never moves the price: a share for and a share '
                    'against always cost one play dollar together and are always worth one together, so the only gain is in the truth score moving. What is filed on the page or beneath it '
                    'moves it, and so can a change in how truth scores are counted, which is left out of a bet on a Score and not of a share.'),
        ('A sale', 'Any part of a holding can be sold back at the day&rsquo;s price, and what it brings in can be staked again.'),
        ('A bet', 'It is on a dated prediction. All the money on it is one pool, and when an outcome is recorded the pool goes to the side that was right, in proportion to what each person put '
                  'in; if nobody backed that side, every stake is returned. The figure headed The pool says is the share of the money on it happening, shown only once the pool holds something.'),
        ('When a bet is settled', 'Exactly as the predictions page reads the prediction: a report of what happened is filed, and came true means what is recorded weighs '
                                  f'{PRED.SETTLED_AT:.2f} or more toward it happened, did not means {PRED.SETTLED_AT:.2f} or more toward it did not (<a href="#outcome">how a record is weighed</a>).'),
        ('A correction', 'Editing the issue a stake was made with corrects the stake, until the day it was made is over (UTC). After that the stake stands, so nobody prices '
                         'shares again at a later day&rsquo;s price or takes a bet back out of a pool.'),
        ('The ledger', f'It is <code>content/stakes.csv</code>, one row per stake, published as <a href="data/stakes.csv">data/stakes.csv</a>, and holds {len(getattr(c, "stakes", []))} today.')))
    import next_rule as NEXT
    R = MARKET.READY
    proposed = NEXT.shown(PRED.today_of(c))
    o.append(ruled('score-bets', 'A bet on a Score',
        ('The question', 'Will the Score of a belief or claim page end the month higher or lower than it began it? The number to beat is the Score as the month began: '
                         'everything filed before the 1st, to the two decimals a page shows. It is the same for everyone in the pool, and the ledger carries it beside every bet.'),
        ('The month', f'Every day is a UTC day. <strong>The 1st</strong>: the rule for the month is in force, each page&rsquo;s Score is its line, and bets open. '
                      f'<strong>The 1st to the {MARKET.LAST_BET}th</strong>: bets are taken. <strong>The {NEXT.BETA}th</strong>: bets close, and the change proposed for next month '
                      f'is shown beside every Score. <strong>The {NEXT.LOCK}th</strong>: that proposal can no longer be changed. <strong>The last day</strong>: every pool is paid on the Score '
                      'written down for that day. <strong>The 1st</strong>: the proposal becomes the rule and the next bets open.'),
        ('Why bets close on the 15th', 'A bet on the last day would be placed with the answer nearly known and would take a share from everyone who bet before it was. '
                                       'After the 15th the arguing goes on and the money waits.'),
        ('The Score it ends at', f'Everything filed by the end of the last day, with each reason, finding or prediction counted by how long it has stood: a seventh for each day, '
                                 f'the day it was posted included, and in full from the {MARKET.FULL}th. In symbols, an entry posted <em>d</em> days before the month ends counts '
                                 f'min(1, (<em>d</em> + 1) / {MARKET.FULL}) of what it weighs. An entry posted on the last day counts a seventh, so whatever decides a pool has been '
                                 'on the page long enough to be answered. A job that runs every night writes that Score to <code>content/marks.csv</code> once the day is over and never rewrites it.'),
        ('Who is paid', 'The whole pool goes to the side that was right, in proportion to what each account put in. With <em>H</em> play dollars on higher and <em>W</em> on lower, '
                        'a dollar on higher pays (<em>H</em> + <em>W</em>) / <em>H</em> when the Score ends higher, and a dollar on lower pays (<em>H</em> + <em>W</em>) / <em>W</em> when it ends lower. '
                        'Every stake is returned if the Score ends exactly where it began, if the page is gone, or if nobody backed the side that was right.'),
        ('What the pool says', '<em>p</em> = <em>H</em> / (<em>H</em> + <em>W</em>) is the pool&rsquo;s own forecast that the Score will rise. Somebody who thinks the chance is <em>q</em> '
                               'expects to make <em>q</em> / <em>p</em> &minus; 1 on each dollar bet on higher, which is more than nothing only when <em>q</em> is above <em>p</em>. '
                               'So a bet pays for being more right than the pool, and the earlier a bet is placed the less it knows of where the pool will end.'),
        ('Whoever argues can win', 'An account that bets and then files the reason or the finding that moves the Score is paid like any other. That is what the bet is for: '
                                   'it gives people on both sides a reason to do the work, to find the hole in a bad argument and to say so on the page. The owner, December 2026: '
                                   '&ldquo;Posters can win. That is the whole point.&rdquo; A bad argument posted to win a bet is answered by the people with money on the other side, '
                                   'and one posted in the last week counts for part of its weight.'),
        ('What a bet is on', 'The Score is counted by a published rule, and for one month the rule stands. A bettor is betting on which side has the better case as that rule '
                             'counts it. Where a weak argument can move a Score, that is a fault in the rule, and the pools are where it shows; the fix goes into next month&rsquo;s.'),
        ('Next month&rsquo;s rule', f'How a Score is counted changes on the 1st of a month and at no other time. From the {NEXT.BETA}th a page shows what its Score would be under the change '
                                    'proposed for next month, beside the Score it has, so the change can be tried before any bet is placed under it. '
                                    + (' '.join(f'Proposed for {datetime.date.fromisoformat(p["month"] + "-01"):%B %Y}: {esc(p["says"])}' for p in proposed) if proposed else '')),
        ('A change inside a month', 'Should the count change inside a month all the same, to mend a fault, the number to beat moves as far as the change moved the page&rsquo;s Score '
                                    '(<a href="#recounts">how that is found</a>), so the pool is still decided by what was filed.'),
        ('Play money, for now', f'These pools are play money. A Score is worded as a question for an exchange that takes real money only once its page has {R["people"]} accounts filing on it or beneath it, '
                                f'none of them with more than {R["share"]:.0%} of what is filed, {R["entries"]} reasons, findings and predictions, and {R["pools"]} monthly pools paid. '
                                'With that many people watching, one new reason moves a Score by little and is answered quickly. The four numbers are this site&rsquo;s judgment.'
                                + ('' if getattr(c, 'steady', False) else ' No page meets all four yet.')),
        ('One way only', 'No score reads the ledger or the record of Scores.')))
    import exchanges as EXCH
    K, P = EXCH.EXCHANGES['kalshi'], EXCH.EXCHANGES['polymarket']
    out_link = lambda href, words: f'<a href="{esc(href)}" target="_blank" rel="nofollow noopener">{esc(words)}</a>'
    issue = ('https://github.com/myklob/ideastockexchange/issues/new?template=market.yml&amp;labels=market&amp;title=Link%20a%20market')
    o.append(ruled('exchanges', 'Kalshi and Polymarket',
        ('Who decides', 'Neither exchange lets a site open a market. Both take suggestions from anyone and decide for themselves what to list. Kalshi asks for '
                        f'{K["asks"]}, sent {K["sent"]} ({out_link(K["how"], "Kalshi on suggesting a market")}). Polymarket asks for {P["asks"]}, sent {P["sent"]} '
                        f'({out_link(P["how"], "Polymarket on how markets are made")}). Both pages were read on {EXCH.CHECKED}.'),
        ('Market Question', 'A dated prediction already holds what they ask for: its sentence is the title, the belief it tests is the case for asking, and the row that makes '
                            'it says how it is checked and when it falls due. So the page of every dated prediction that has not come due, has no outcome recorded and names a way '
                            'of checking has a part of that name, holding those cells as text to paste, with the way each exchange takes a suggestion, until a market on both exchanges is linked to it. Nothing in it is written for '
                            f'the page. All {len(EXCH.questions(c))} of these questions, the ones already linked included, are in one file, <a href="data/{EXCH.Q_FILE}">data/{EXCH.Q_FILE}</a>.'),
        ('A market that already asks it', f'It can be linked to the page (<a href="{issue}" target="_blank" rel="nofollow noopener">the form</a> takes the key of any belief, claim or '
                                          'prediction page) when its outcome, by its own rules, would settle the page&rsquo;s question one way or the other. A market on the same '
                                          'subject with another deadline or another threshold is not. The link is kept in <code>content/markets.csv</code> with the market&rsquo;s own '
                                          'title and the day somebody checked it, and is shown under the name of its exchange: among the page&rsquo;s numbers, and under the prediction '
                                          'wherever it is listed. An address that is not on the exchange&rsquo;s own site is refused, and would stop the build if it reached the table. '
                                          f'{len(getattr(c, "markets", []))} are linked.'),
        ('Its price', f'Beside a link to a single market on Polymarket, Show its price opens {out_link(EXCH.CARD_HOW, "the card Polymarket makes for other websites")}, with the price as '
                      'it stands. No such card of Kalshi&rsquo;s was found on December 27, 2026, and its developer agreement, read that day, keeps its prices for a member&rsquo;s own '
                      f'trading unless it agrees in writing ({out_link(EXCH.TERMS, "section 3")}), so a Kalshi link opens Kalshi.'),
        ('A question about a Score', 'One is worded for an exchange only on the pages that argue what should happen on the issues with the most money bet on them: will the Score be above '
                                     'zero on the last day of next month, which is which side is ahead when the month ends, and settles on the Score written down for that day. '
                                     'The Score of every such page is written down at the end of every month. The question is shown only once the page is steady enough for real money '
                                     '(<a href="#score-bets">the bar</a>), and until then the bets on it are play money here.'),
        ('One way only', 'The site&rsquo;s questions go out. No price, volume or outcome on an exchange is read by any score, and a market&rsquo;s price is not copied onto a page.')))
    import wars as WARS
    o.append(ruled('wars', 'A war of ideas',
        ('The start', 'A war is over one belief or claim, and anyone can start one from the link among that page&rsquo;s numbers. The Score the page has that day is written down as the '
                      f'starting line, with the day. Both sides start with a Player strength of {WARS.BASE:,}. A belief that was already well argued gives no head start: only what has '
                      'changed since the war began counts.'),
        ('Player strength', 'Change is how far the Score has risen or fallen since the start, less what any <a href="#recounts">change in how Scores are counted</a> did to it. The side for '
                            f'the belief gains {WARS.PER_POINT} for every point of a rise and loses {WARS.PER_POINT} for every point of a fall; the side against it gets the opposite; '
                            f'neither goes below {WARS.FLOOR}. Both Scores are taken at the two decimals a page shows, so a strength is a whole number and moves one point for every '
                            'hundredth of a point of Change.'),
        (f'Why {WARS.BASE:,} and {WARS.PER_POINT}', 'The two numbers are a judgment about what makes a game: one reason added to a belief moves its Score by about 0.25 to 0.33 on these tables and one finding '
                         f'by about 0.8, so a reason is worth about 30 of a side&rsquo;s {WARS.BASE:,} and a finding about 80.'),
        ('Posting is how it is fought', 'As with a bet on a Score, whoever argues can win. A strength moves only with what is filed on the page or on a page '
                                        'beneath it, such as a reason, a finding or a prediction added, a source named for one already there, or one taken off. What is added counts from the '
                                        'day it is posted and is argued down like anything else on the page, so a side raises its strength by making its case where the other side can answer '
                                        'it. The war&rsquo;s page lists what has been added for each side since it began, and who added it.'),
        ('A recorded result', 'The part of the question it settles counts everything filed, on either side, for the side it came out on (<a href="#outcome">how</a>). So once more than half is '
                              'settled, a reason filed for the other side lowers that side&rsquo;s strength.'),
        ('A last day', 'A war may be given one. Once that day is over, the daily job that records Scores for bets writes down the Score for it, and the war reads that number '
                       'from then on. As for a bet, what was filed in the last week counts a seventh for each day it has stood, so a war is not won by what is posted in its last hour.'),
        ('Limits', f'An account can start {WARS.A_DAY} wars a day, and a second war over the same page with the same last day on the same day is the first one.'),
        ('For a game', 'Every war is a file a game or any other program can read, and once a day is enough: <a href="api.html">API</a> lists the addresses and fields.'),
        ('One way only', 'Scores go out; nothing a game does comes back, and no score reads a war.')))
    import recount as RECOUNT
    o.append(ruled('recounts', 'A change in how Scores are counted',
        ('What is left out', 'The rule for a Score is improved now and then, and one change can move every Score with nobody having filed anything. That must not decide a war of ideas or a bet '
                             'on a Score, so the same entries are counted twice, by the old rule and by the new one, and the difference is left out.'),
        ('An example', 'A war starts at +1.00, and reasons filed since have brought the page to +2.00. Then the rule is changed, and the same page reads +3.50. Rule change is +1.50, Change stays '
                       f'+1.00, and the side for the belief stands at {WARS.BASE + WARS.PER_POINT:,}, as it did the moment before.'),
        ('Where the difference goes', 'It is taken off a war&rsquo;s Change, shown on its page as Rule change, and added to the number a pool has to beat. So what was filed before the change stays as '
                                      'it was counted then, and what is filed after it counts by the new rule. A stock market index such as the S&amp;P 500 is kept the same way: it is worked out '
                                      'so that it reads the same just before and just after one company in it is replaced by another.'),
        ('Which entries are counted', 'Every version of the tables, and of the code that counts them, is kept. When the code changes, the job that keeps the <a href="reading.html#history">Score '
                                      'History</a> takes the tables the site last showed before the change and counts them by the code before it and by the code after it, for every war still '
                                      'running and every pool still open. The tables are the same, so where the page&rsquo;s Score comes out different, the change did it. Where the new code cannot '
                                      'read those tables, the first the site showed after the change are counted, or else the nearest that both can read.'),
        ('Once the last day is over', 'A war or a pool meets no change made after its last day, and nothing filed after that day has a part in this, because the Score it ends at is counted from the '
                                      'tables and by the rule of that day.'),
        ('For a game', 'A game that keeps a belief&rsquo;s number of its own reads one with every such difference left out: <code>steady_score</code> in <a href="api.html#history">the file of every '
                       'belief&rsquo;s Scores</a>. A belief&rsquo;s difference is found on the last day the Score History had recorded when the change came. Two rare cases are missed: a belief that '
                       'stood as a plain claim when the change came, and one filed on that last day when the new code cannot read that day&rsquo;s tables.'),
        ('Where each one is listed', f'Each difference is a line of <a href="data/{RECOUNT.FILE}">data/{RECOUNT.FILE}</a>, with both Scores, the version that made the change and the version of the tables they '
                                     'were counted from, so anybody can count them again. For a belief, the changes made between two runs of the job are one line, under the newest of them.'),
        ('What it is not left out of', 'A share is priced at the truth score, and a bet on a dated prediction is paid by how its recorded result reads. Both are worked out by the rule in force, so a '
                                       'change in how truth scores are counted can move either. A question about a Score worded for <a href="#exchanges">Kalshi and Polymarket</a> settles on the '
                                       'Score as it was counted on its day, any change included, and says so.')))
    o.append('</section>')

    # ---------------------------------------------------------------- a reader's own conclusions
    import personal as PER
    o.append(sec('My conclusions', a='personal'))
    o.append('<p class="blurb">What the numbers on <a href="mine.html">My conclusions</a> are. They are worked out in the reader&rsquo;s own browser, and no score on the site reads one.</p>')
    o.append('<table class="plain"><thead><tr><th>Number on the page</th><th>How it is worked out</th></tr></thead><tbody>')
    for name, how in [
        ('My answer', 'How far the reader agrees with a claim, from 0% (reject) to 100% (accept). Unsure counts at 50%. A claim with no answer keeps '
                      'the site&rsquo;s own reading, or counts for nothing when the reader asks for that.'),
        ('What an answer is worth', 'The site gives a claim Truth + Argument score. An answer moves along a line through three points: 0% is worth nothing; an answer '
                                    'equal to the site&rsquo;s Truth is worth what the site gives the claim, never less than 0; 100% is worth 1 plus the '
                                    'claim&rsquo;s Argument score where that is above 0. The Argument score is worked out again from the answers beneath the claim.'),
        ('My total score', 'What an answer is worth &times; Linkage &times; Importance &times; Uniqueness, and &times; (1 + Strength) for a finding. Those four are always the '
                           'site&rsquo;s. Rejecting a reason takes it away; it does not become a reason against.'),
        ('My priority', 'By weight, a value&rsquo;s weight (0 to 10, 5 until it is changed) over the average weight. By order, 2 &times; (n &minus; place) / (n + 1), with '
                        'the first place counted as 0. The average is always 1.'),
        ('A cost or benefit', 'How likely the reader thinks it is (or its Truth) &times; the Validity of the interest it serves &times; My priority for the value it counts '
                              'toward. The value is read off the interest&rsquo;s own label by the list below, and a cost or benefit that names no value has a priority of 1. '
                              'Its size is shown and not counted, because sizes in different units do not add.'),
        ('A belief that leads here', 'What the reader&rsquo;s answer to it is worth &times; its Linkage to this conclusion &times; Importance (' + f'{CONST["DEFIMP"]:g}' + '). It comes from the General to '
                                     'Specific Belief Mapping, counts only once the reader has answered it, and is part of no Score.'),
        ('My score', 'Reasons and evidence, plus beliefs that lead here, plus costs and benefits, each everything for less everything against. With no answers given the first part '
                     'is the belief&rsquo;s Score exactly, what a recorded outcome settled included.'),
        ('How strongly it follows', 'My score over the weight of everything that counts, for and against. At 50% or more to one side the verdict is accept or reject; from 10% it is a '
                                    'lean; under 10% it is too close to call.'),
        ('What to look into next', 'How far My score moves between rejecting a claim and accepting it, &times; how open the claim is: 4 &times; p &times; (1 &minus; p), where p is the answer, '
                                   'or the Truth where there is none, and 1 for a claim marked unsure. A value not yet weighed counts as open. What could change the verdict comes first.'),
        ('Where answers pull apart', 'A claim accepted (75% or more) or rejected (25% or less) while the reader&rsquo;s own answers beneath it lean the other way by a third or more; a view of the '
                                     'conclusion opposite to the verdict; and a belief accepted, with a Linkage of 0.50 or more, whose conclusion the reader&rsquo;s own view goes against.'),
        ('Where two people differ', 'For each answer, priority or value they do not share: how far My score would move if the reader took the other&rsquo;s answer to that one thing alone.'),
    ]:
        o.append(f'<tr><td class="t"><strong>{name}</strong></td><td class="u">{how}</td></tr>')
    o.append('</tbody></table>')
    o.append(f'<p class="blurb">These rules are version <code>{PER.RULE}</code>, and a file of saved answers says which version it was saved under. <b>Which value a label is filed under.</b> '
             'The first rule that matches an interest&rsquo;s own label decides, and a label none of them knows goes under Anything else. '
             + ' '.join(f'<b>{esc(name)}:</b> {esc(", ".join(PER.rule_words(words)))}.' for _, name, words, _ in PER.VALUES) + '</p></section>')

    # ---------------------------------------------------------------- kind of dispute
    o.append(sec('Kind of dispute', 'Each belief page names what kind of disagreement it is, from four numbers read off its own tables. None of them changes a score.', a='dispute'))
    o.append('<table class="plain"><thead><tr><th>Number on the page</th><th>How it is worked out</th></tr></thead><tbody>')
    for name, how in [
        ('Evidence on both sides', 'The smaller of the evidence weight for and the evidence weight against, divided by the larger; 0 when no finding carries weight. Near 1 means both sides have real evidence, which marks a factual dispute.'),
        ('Linkages argued down', 'The share of the reasons, on both sides, whose linkage reads below 0.50: reasons argued to be beside the point.'),
        ('Value-ranking gap', 'The average, over the values both sides rank, of the difference between the supporters&rsquo; rank and the opponents&rsquo; rank. For the comparison below it is divided by 3 and capped at 1. The two rank columns are typed by the author; they are the only typed input to this classification.'),
        ('Ease of resolution', 'The truth of the best-argued compromise × (1 − the average truth of the obstacles listed, or 0.50 when none is). Shown beside the kind of dispute, not used to decide it.'),
    ]:
        o.append(f'<tr><td class="t"><strong>{name}</strong></td><td class="u">{how}</td></tr>')
    o.append('</tbody></table>')
    o.append('<p class="form"><span class="lab">The kind</span> whichever of evidence on both sides, linkages argued down and the scaled value gap leads both others by at least 0.1: Factual dispute, Linkage dispute or Values conflict; otherwise Mixed dispute</p>')
    o.append('<p class="blurb">A page where no row carries any weight is not classified. The names are the ones the <a href="lists.html#hardest">Hardest to resolve</a> list uses; the order of that list (values, mixed, linkage, factual) is a judgement about which kind is hardest to settle, not a computed number. A belief page&rsquo;s Dispute types table, where an author has written what exactly is disputed, marks the row that matches the computed kind.</p></section>')

    # ---------------------------------------------------------------- structural checks
    counts = {}
    for f in c.integ.corpus(): counts[f['title']] = counts.get(f['title'], 0) + 1
    o.append(sec('Structural checks', 'Faults the shape of an argument can show without reading a word of it. Every belief and claim page runs them and lists what it finds. None of them changes a score.', a='checks'))
    o.append('<table class="plain"><thead><tr><th>Check</th><th>How serious</th><th>What sets it off</th><th>Pages here</th></tr></thead><tbody>')
    for sev in IG.SEVERITY:
        for sev_, title, fires in IG.CHECKS:
            if sev_ != sev: continue
            o.append(f'<tr><td class="t"><strong>{esc(title)}</strong></td><td class="u">{esc(sev)}</td><td class="u">{esc(fires)}</td><td>{counts.get(title, 0)}</td></tr>')
    o.append('</tbody></table>')
    o.append('<p class="blurb"><strong>Possible fallacies.</strong> A reason or objection whose wording matches one of the phrases below is flagged on its belief page as a question, with the words that set it off and two prefilled forms on the flagged claim&rsquo;s own page: a reason to disagree saying it is the fallacy, and a reason to agree saying it is not. Nothing is final: the same words that mark a personal attack also open an honest argument about a conflict of interest, so the flag decides nothing and moves no score, and whatever the argument on that page concludes reaches the score through the ordinary rules. The phrases are listed in full so a flag can always be answered.</p>')
    o.append('<table class="plain"><thead><tr><th>Possible fallacy</th><th>What it is</th><th>Phrases that raise the flag</th><th>Flagged here</th></tr></thead><tbody>')
    fcount = {}
    for pid in c.specs:
        if c.kind(pid) in ('belief', 'claim'):
            for _, _, fl in FALLACY.page_flags(c, pid):
                for n, _, _ in fl: fcount[n] = fcount.get(n, 0) + 1
    for name, what, pats in FALLACY.PATTERNS:
        shown = ' · '.join('<code>' + esc(p) + '</code>' for p in pats)
        o.append(f'<tr><td class="t"><strong>{esc(name)}</strong></td><td class="u">{esc(what)}</td><td class="u">{shown}</td><td>{fcount.get(name, 0)}</td></tr>')
    o.append('</tbody></table>')
    o.append('<p class="blurb">The two serious ones are also refused outright: before anything is published, a check over the two tables looks for a claim that supports itself, because a loop can hold any value at all and stay consistent, so there is no number to publish. <strong>A phrase match never lowers a score.</strong> The wiki specifies pattern-matching the prose for ten named fallacies, each deducting from a score. Here the match asks the question and people settle it. On a site whose subject is often officials acting on their own interests, a matcher looking for &ldquo;attacking the person rather than the argument&rdquo; would fire on the central legitimate argument on page after page, and a score moved by a pattern match has no page anyone can argue with. A fallacy is argued instead, and anyone can keep adding to that argument: a reason to disagree saying which fallacy it is, on the claim&rsquo;s own page or on its linkage page, counts from the day it is posted, and a reason against that one takes it back down.</p></section>')

    sa_claims = sum(1 for p in c.rows[0] if p.get('kind') in SA.KINDS)
    sa_rows = SA.row_pointers(c.rows[0], c.rows[1])[1]
    def said(words): return ', '.join(f'&ldquo;{esc(w)}&rdquo;' for w in words)
    o.append('<p class="blurb" id="standalone"><strong>Every claim stands on its own.</strong> A claim has a page of its own and can be a row on several '
             'pages, so it is read without the page it was first written under: as a heading, in search, in a list, under a second belief. Before '
             'anything is published, a check reads every claim and every row that carries its own words, and the build stops on one that points at '
             f'something it does not name. What stops it: a claim that opens with {said(w.capitalize() for w in SA.OPENERS)} (an opening &ldquo;It&rdquo; '
             'that stands for nothing, as in &ldquo;It is not fair that&rdquo;, is let through, and so are &ldquo;Those&rdquo; and &ldquo;Such&rdquo; when the next '
             f'word says which); {said(SA.NEAR)} before a noun the same claim has not already named; &ldquo;the belief&rdquo; with nothing after it to say '
             f'which; and {said(SA.PHRASES)}. Words inside quotation marks are somebody else&rsquo;s and are not read. So &ldquo;Two thirds of households '
             'hold the kind of assets these rules restrict&rdquo; is refused, and &ldquo;Two thirds of households hold the kind of assets that a ban on '
             'officials owning individual stocks restricts&rdquo; is published. A word list cannot see a claim that uses none of these words and still '
             'leans on its parent (a cost with no &ldquo;if&rdquo;, or &ldquo;the league&rdquo; for the WNBA); those are found by reading, and the rule for '
             f'the reader is the same. Read on this build: {sa_claims:,} claims and {sa_rows:,} rows with their own words, none refused. The same '
             'check runs in the contribution forms as a claim is typed, and a post that fails it is still filed, with a note saying which words to '
             'replace. One thing a claim is allowed to leave to its row: a prediction&rsquo;s deadline is typed in the row&rsquo;s own column, so that '
             'it is stated once, and the prediction&rsquo;s own page shows that line under its heading.</p>')

    # ---------------------------------------------------------------- the wiki rules not run
    o.append(sec('Rules in the wiki this site does not run', 'The project’s wiki, the earlier wiki pages archived in the repository, and docs/ALGORITHMS.md describe more scoring rules than this site runs. Each one below is named with a link to where it is written down and what runs in its place, so nobody reads a number here as the output of a rule that was never applied.', a='notrun'))
    o.append('<table class="plain"><thead><tr><th>Rule in the wiki</th><th>Where it is written</th><th>What runs here instead</th></tr></thead><tbody>')
    repo = 'https://github.com/myklob/ideastockexchange'
    alg = lambda n: f'<a href="{repo}/blob/master/docs/ALGORITHMS.md">ALGORITHMS.md</a> {n}'
    wiki = lambda title: f'wiki: <a href="{repo}/wiki/{title.replace(" ", "-").replace(chr(39), "%27")}">{title}</a>'
    archived = lambda path, lines, title, lead='archived wiki: ': (f'{lead}<a href="{repo}/blob/master/_archive/wiki-2026-10/{path.replace(chr(39), "%27")}#L{lines[0]}-L{lines[1]}">'
                                                                  f'{title}</a>, lines {lines[0]} to {lines[1]}')
    for rule, where, instead in [
        ('Conclusion score divided by depth and by the number of arguments', alg(1), 'No division by depth or by count. A row passes its page&rsquo;s truth, gated by that page&rsquo;s confidence, and a page&rsquo;s truth is a share of argued weight around its starting point.'),
        ('Evidence quality from four ratings (internal validity, statistical soundness, replicability, bias resistance)', alg(2), 'Source type, number of replications and the share that agreed set where a finding&rsquo;s page starts; nothing else.'),
        ('Evidence start values by kind (meta-analysis 1.0, peer-reviewed 0.8, anecdote 0.1)', wiki("ReasonRank: Google's PageRank for Arguments") + ', which quotes the '
         + archived("repo-drafts/ReasonRank-Google's-PageRank-for-Arguments.md", (65, 71), 'owner&rsquo;s archived draft', lead=''), 'The eighteen evidence tiers above, which keep every starting point between 0.05 and 0.95.'),
        ('Truth score on a scale from &minus;1 to +1, built from logical validity, evidence quality and verification', alg(5) + '; ' + archived('dev-docs/Scoring-System.md', (460, 469), 'Scoring System'), 'Truth runs from 0 to 1 by the argued-truth rule. The &minus;1 to +1 scale appears only inside a row, as 2 × Truth &minus; 1.'),
        ('Logical validity from weighted fallacy deductions', alg(8) + '; ' + wiki('Truth Score'), 'Not computed. The structural checks above name faults, and possible fallacies are flagged by wording and argued on the flagged claim&rsquo;s page; neither moves a score.'),
        ('Topic overlap and TopicRank', alg(6), 'Each belief is filed under one topic by an author; topic lists are ordered by counts of reasons.'),
        ('ReasonRank restarting evenly across every argument', alg(7), 'The walk restarts at the beliefs only and steps in proportion to Linkage × Importance × Uniqueness.'),
        ('Importance from scope, magnitude, reversibility and urgency', alg(9), 'An importance page: the largest validity × bears among the interests it lists.'),
        ('Uniqueness computed as one minus the highest similarity', alg(10) + '; ' + wiki("ReasonRank: Google's PageRank for Arguments") + ' (its sample code)', 'In a truth score, presumed distinct until a uniqueness page is argued; the similarity is flagged and never scored. In a Score, reasons on one side whose wording is nearly identical share the worth of one'
         + (', and every reason filed on a uniqueness page counts from the day it is posted.' if 'uniqueness' in TALLY.FROM_THE_DAY else '.')),
        ('Equivalency as a blend of a computed and an argued half', wiki('Equivalency Score:'), 'The argued equivalence page alone; the computed half carries weight zero.'),
        ('Lifecycle multipliers (active 1.0, weakened 0.7, conditional 0.8, outdated 0.3, refuted 0.1)', archived('dev-docs/Scoring-System.md', (81, 87), 'Scoring System'), 'None. A row argued false scores below zero through 2 × Truth &minus; 1.'),
        ('Only the first of several rows making one point counts, plus a corroboration boost', wiki('The Redundancy Problem') + '; '
         + archived('pbworks-originals/Redundancy-Problem.md', (138, 146), 'Redundancy Problem'), 'Neither. Each row has a uniqueness factor, and replications of a finding are rewarded up to twice k and no more.'),
        ('Linkage as the agree share of all argued strength', wiki('Evidence to Conclusion Relevance Score'), 'The agree share of the scored weight on the linkage page, shrunk toward its starting point: (POS + w × p₀) / (POS + NEG + w), the argued-truth rule, which on a linkage page that cites nothing has p₀ = DEFLINK (1.00) and w = k: an empty linkage page reads what no linkage page reads, so opening one to question a row moves nothing until somebody argues there.'),
        ('Likelihood as the winning estimate among competing ones, with a status and an interval', alg(11) + '; ' + wiki('Likelihood of Costs and Benefits'), 'The truth score of the cost or benefit&rsquo;s own page.'),
        ('A necessity score argued for each assumption', wiki('Assumptions'), 'A typed load-bearing flag.'),
        ('Behavioural confidence signals (votes, visitors, dwell time and four more)', wiki('Confidence Stability Scores'), 'Weight zero, as the confidence section says; votes are shown and never scored.'),
    ]:
        o.append(f'<tr><td class="t">{rule}</td><td class="u">{where}</td><td class="u">{instead}</td></tr>')
    o.append('</tbody></table><p class="goes"><a href="algorithms.html">Algorithms that promote good ideas and demote bad ones &rarr;</a></p></section>')

    # ---------------------------------------------------------------- constants
    o.append(sec('The labelled constants', 'What the engine reads when nobody has argued a factor. Each is a presumption, and each is visible in grey on the page so a reader can see which factors are still resting on one.', a='constants'))
    o.append('<table class="plain"><thead><tr><th>Constant</th><th>Value</th><th>What it presumes</th></tr></thead><tbody>')
    for k, v in CONST.items():
        o.append(f'<tr><td class="t"><strong>{esc(k)}</strong></td><td>{v}</td><td class="u">{esc(CONST_MEANING.get(k, ""))}</td></tr>')
    o.append('</tbody></table></section>')

    # ---------------------------------------------------------------- limits
    filed = {c.topic_of(b) for b in c.beliefs if c.topic_of(b)}
    swept = [p for p in sorted(c.specs) if c.kind(p) in ('belief', 'claim')]
    deep = [p for p in swept if c.sens.of(p)['n'] and c.sens.of(p)['deeper'] > 0]
    deep_note = (f'In this build {len(deep)} of the {len(swept)} belief and claim pages have inputs below the sweep.' if deep
                 else f'In this build none of the {len(swept)} belief and claim pages has an input below the sweep.')
    priced = [d for b in c.specs for d in c.specs[b].get('benefits', []) + c.specs[b].get('costs', []) if VW.priced(d)]
    banded = [d for d in priced if isinstance(d.get('mag_low'), (int, float)) and isinstance(d.get('mag_high'), (int, float))]
    ranged_note = (f'Of the {len(priced)} priced costs and benefits, {len(banded)} state a range; the others are single figures.'
                   if banded else f'None of the {len(priced)} priced costs and benefits states a range; each is a single figure.')
    o.append(sec('What this cannot do', a='limits'))
    lim = [
        ('Votes are counted and shown, and never scored.', 'A vote says a claim feels true or feels false to the person voting. A thumb is kept in the reader’s own browser; one sent to GitHub is counted for everyone, and only an account’s latest vote counts. The counts sit on the claim’s heading line next to its Score, and a home card ranks the gap between the votes and the truth score once three or more people have voted on a claim. A reason, finding, prediction or work can also be voted on as an argument: strong or weak on its linkage to the page it is filed on, counted apart from the votes on whether it is true. No vote enters any number here: every score comes from the structure of the argument and from what pages cite, so the wiki’s behavioural half of confidence carries zero weight, and a score is not a measure of what anyone believes.'),
        ('The evidence classifications are a judgement call.', 'Somebody decided that a newspaper’s tally of public filings is a published statistic rather than a news report, and that decision moves the claim from 0.65 to 0.95. The wiki says the category should itself be argued in pro and con form. Here it is typed, and a wrong call is not visible as a disagreement.'),
        ('One-at-a-time sensitivity misses correlated failure.', 'Named above, repeated here because it is the failure mode most likely to matter in a real decision.'),
        ('The duplicate detector reads words, not meaning.', 'It has no language model. It will miss a paraphrase that shares no vocabulary, which is the case that pads a score most effectively.'),
        ('Some inputs are typed, not computed.', 'Magnitudes in the cost and benefit tables, the evidence classifications (source type, replications, share that agreed), the supporters’ and opponents’ value rankings, the four labels on each objective criterion, the load-bearing flag on a premise and a claim’s position on its topic’s axis are typed by an author. Every other number is derived from the tables; these are not, so treat them as an author’s judgement with an author’s error. ' + ranged_note),
        ('The sensitivity sweep stops a fixed number of levels down.', 'Each page says how deep it looked and how many pages sit below that. ' + deep_note + ' On a deeper graph a claim below the line can still be the thing the conclusion rests on, and the sweep will not have touched it.'),
        ('The duplicate detector has a work limit.', 'A word is skipped only when it carries no weight in the score, which is when almost every claim has it, so how common a word is cannot on its own hide a duplicate. What remains is a limit on how many candidate pairs are held at once and a bar on how little two claims may share before the expensive half of the score is computed for them. Both are stated, and whatever the limit stopped it from examining is named rather than left out.'),
        ('The price of a share is the truth score, not a market price.', 'Shares and bets are play money. A share is bought and sold at what the argument on the page is worth that day, so its price says nothing about what people expect and no amount of buying moves it. What people expect is the pool on a prediction, which is empty until somebody bets. No score reads either.'),
        ('Cost and benefit categories are read off the words of a unit.', f'A row is filed under Money, Lives or Time by what its unit says it counts, and under the other categories by a short list of words. A unit the list does not recognise is filed under Other, which today holds {per[VW.OTHER]} of the {len(crow)} rows that have a unit, and a unit can be filed under a category a reader would not have chosen. Nothing is added across units, so a wrong category moves a row between lines of a table and changes no total that mixes units.'),
        ('A truth score is not a probability.', 'It is a share of argued weight around a starting point. It has the shape of a probability and does not have the calibration of one. Nothing here has been checked against outcomes.'),
        ('The corpus is small.', f'{len(c.specs)} pages, {len(c.beliefs)} of them beliefs, filed under {len(filed)} topics and written by very few people. A rule that behaves well here has not been shown to behave well at scale or on a topic where the evidence is worse.'),
    ]
    o.append('<table class="plain"><tbody>' + ''.join(f'<tr><td class="t"><strong>{esc(a)}</strong></td><td class="u">{esc(b)}</td></tr>' for a, b in lim) + '</tbody></table></section>')

    o.append(sec('The tables behind every page', 'Everything the site is built from, free to download and check. Every number on every page can be recomputed from these.', a='data'))
    o.append('<ul class="links"><li>The two tables, the topics, the groups and the votes, in every shape: <a href="data/ise.json">JSON</a>, <a href="data/ise.xml">XML</a>, <a href="data/schema.sql">SQL schema</a>, <a href="data/ise_data.sql">SQL data</a> or a <a href="data/ise.sqlite">SQLite database</a>.</li>'
             '<li><a href="data/pages_index.json">Every page\'s computed numbers</a>, indexed, and <a href="data/claims_index.json">every claim in the tables</a>, drafts included.</li>'
             '<li><a href="data/drafts.json">Every draft and what it still needs</a>.</li>'
             '<li>Every belief&rsquo;s Score and every war of ideas, as files a game or program reads: <a href="api.html">API</a>.</li>'
             f'<li><a href="data/{HISTORY.FILE}">Every belief and claim page&rsquo;s Score on each day it changed</a>, with what moved it, worked out from '
             f'<a href="data/{HISTORY.DAYS}">the version of the tables each day ended on</a> (<a href="reading.html#history">Score History</a>); no score reads it.</li>'
             '<li><a href="data/stakes.csv">The play-money ledger</a>, one row per stake; no score reads it. <a href="data/accounts.json">What it adds up to</a>: every account by what it is worth today, and what each holds.</li>'
             '<li><a href="data/recounts.csv">What each change in how Scores are counted did</a> to a belief, a war of ideas or an open bet on a Score (<a href="#recounts">how it is found</a>); no score reads it.</li>'
             '<li>Every page and topic as a <a href="outline.html">Reason Outline</a>, the plain text a post is written in, beside it at '
             '<code>p/&lt;key&gt;.txt</code> and <code>t/&lt;key&gt;.txt</code>; a printout read back matches every row it was printed from, so '
             'sending one back adds nothing. The names the outline reads are in <a href="data/outline-spec.json">outline-spec.json</a>.</li></ul></section>')
    o.append('<section><h2><span>Where the code is</span></h2><p class="blurb">Every rule above is one short module, and a small conformance corpus built to exercise every rule, with its expected numbers, the five constants and the evidence tiers, published as <a href="data/conformance_corpus.json">conformance_corpus.json</a> and <a href="data/conformance_expected.json">conformance_expected.json</a> so an implementation in any other language can be held to the same contract without cloning anything. The data behind every page is in the section above as JSON, XML, SQL and a loaded SQLite database. <a href="https://github.com/myklob/ideastockexchange">The repository</a> holds all of it.</p></section>')
    o.append(foot)
    prov = getattr(c, 'prov', {})
    if prov.get('rev'):
        o.append(f'<p class="consts">Built from revision <code>{esc(prov["rev"])}</code>'
                 + (f', committed {esc(prov["date"])}' if prov.get('date') else '')
                 + (' with uncommitted edits' if prov.get('dirty') else '') + '.</p>')
    else:
        # Saying nothing here reads as an ordinary build. A page of rules that cannot say which state of the
        # content it describes has to say that, because everything above it is only checkable against one.
        o.append('<p class="consts">Built from an unidentified revision: this copy is not a git checkout, so '
                 'nothing here can be tied to a state of the content or reproduced from one.</p>')
    o.append('</main></body></html>')
    return ''.join(o)
