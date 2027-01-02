"""How to read a belief page: every section of a belief or claim page, what it shows and how to read it, in the
order the page prints them.

The page itself keeps one caption line per section, and only what its layout cannot say for itself (a formula, a
colour key, that a column is typed by an author), beside its totals lines and the disclosures Rule 6 requires (the
list of typed inputs and the starting values under the Scoring Engine); each section's heading links here instead.
That is the owner's direction (December 2026): the explanations under the tables had grown to a quarter of a belief
page, the same paragraphs on every one of thousands of pages, and a reader who wants the full account of one section
can follow one link to it. Every explanation that used to sit under a table was moved here rather than deleted. The
exact rules, with the numbers this version of the site uses, stay on method.html (and grouping.html for equivalence),
and each part here that has a rule there links to it."""

from score_reference import CONSTS
from sensitivity import INERT, FLIP
from evidence import FACTOR_START, REP_CAP
from publish import CORE_BAR
from similarity import MERGE as SAME_WORDS
import html, re
from itertools import zip_longest
import tally as TALLY
import wars as WARS

from build_subpages import EQUIV_BANDS, KINDS, meanings

PAGE = 'reading.html'
LINK_TEXT = 'How to read this'
ROW_RULE = 'sign x (2 x Truth - 1) x Confidence x Linkage x Importance x Uniqueness'
# whether a page that argues an importance or a uniqueness counts every reason filed on it from the day it is posted
IMP_COUNTS, UNIQ_COUNTS = (k in TALLY.FROM_THE_DAY for k in ('importance', 'uniqueness'))
COUNT_RULE = '(Truth + Argument score) x Linkage x Importance x Uniqueness'
STAKE_RULE = 'Confidence x Linkage x Importance x Uniqueness x (1 - |2 x Truth - 1|)'
MERGE = EQUIV_BANDS[0][0]


def link(anchor):
    """The heading link a belief page section carries, as (words, site-relative target) for Html.section."""
    return (LINK_TEXT, PAGE + '#' + anchor)


def n(v):
    return f'{v:g}'


# What each phrase in the What it does here column means. The belief page prints each as hover text on its cell;
# this page prints them all. sensitivity.py picks the phrase: every test but the last two reads the input held false
# and true as it stands today, and those two read it with its confidence held at 1.
VERDICTS = {
    'breaks it alone': f'Held false or held true, it takes this page across {FLIP:.2f} by itself, from for to against.',
    'carries it alone': f'Held false or held true, it takes this page across {FLIP:.2f} by itself, from against to for.',
    'moves it': f'Held false and then true, it moves this page by more than {n(INERT)}, though not across {FLIP:.2f}.',
    'moves it down': f'This page sits exactly on {FLIP:.2f}, and held false or held true, the input moves it down by more than {n(INERT)}.',
    'moves it up': f'This page sits exactly on {FLIP:.2f}, and held false or held true, the input moves it up by more than {n(INERT)}.',
    'moves it either way': (f'This page sits exactly on {FLIP:.2f}, and the input moves it down by more than {n(INERT)} held one way '
                            f'and up by more than {n(INERT)} held the other.'),
    'worth settling': f'It moves this page by {n(INERT)} or less now, and by more than that once the work behind it is finished.',
    'inert': f'Held false and then true with its confidence at 1, it moves this page by {n(INERT)} or less.',
}

# The column headings of What Would Change the Answer, as the hover text each carries on the page.
SWEEP_COLUMNS = {
    'Truth': 'The input claim’s own truth score today',
    'Confidence': 'How much of the work behind the input has been done',
    'If false': 'Where this page’s truth score lands with the input held false',
    'If true': 'Where this page’s truth score lands with the input held true',
    'Move': 'The distance between If false and If true',
    'If settled': 'Move with the input’s confidence held at 1, as if the work behind it were finished',
    'What it does here': 'What holding the input false or true does to this page; point at a phrase for its meaning',
}

# The two figures under an interest whose names do not say what they measure, as the hover text each carries.
INTEREST_COLUMNS = {
    'Validity': 'Should the interest be honored? Argued on the interest’s own page by the mirror test',
    'Drives': 'Is this interest really why the side holds its position? Settled by what the side does',
}


# Every line a Scoring Engine table can hold, with how it is worked out. A page shows the line and its value; the working
# is the same on every page, so it is printed once, in this guide's part on the table, and page.js gives a pointer the
# same words on the line's name. render_site.engine_table names the lines and test_render.py holds the two to each other.
K_ = dict(CONSTS)['K']
ENGINE_LINES = {
    'Reasons, by the truth score\'s rule': 'Reasons: weight for minus weight against',
    'Findings, by the truth score\'s rule': 'Findings: weight for minus weight against',
    'Predictions, by the truth score\'s rule': 'Predictions, by the same signed formula as every reason',
    'Belief score': 'The three lines above added together',
    'Positive total': 'Every reason, finding and prediction whose signed contribution came out positive, from either side',
    'Negative total': 'Every reason, finding and prediction whose signed contribution came out negative, as a magnitude',
    'Starting point': f'Where the page starts before anything filed on it counts. With no source named that is {n(CONSTS["UNARG"])}, or '
                      f'{n(FACTOR_START["linkage"])} on a linkage or uniqueness page. A source moves it to 0.5 + 0.5 x ESIW x (2 x ERP/100 - 1), '
                      'ESIW being the weight of its kind of source and ERP the share of replications that agree',
    'Weight of the starting point': f'K x a bounded reward for independent replication, K = {n(K_)}, capped at {n(REP_CAP)} x K',
    'Logical validity': 'Reasons for / reasons for and against. Where the page names no source, the starting point sits in this part: '
                        '(reasons for + weight x starting point) / (reasons for and against + weight). Never higher than the weakest '
                        'load-bearing component that has its own page and has been argued or sourced',
    'Weight of logical validity': 'The weight of the reasons for and against, plus the weight of the starting point where the page names no '
                                  'source. While a load-bearing component holds validity down, support is trimmed to what that component '
                                  'allows when it sits below verification, and doubt is added when it sits above, so more support never '
                                  'lowers the score',
    'Verification': 'Findings and predictions for / findings and predictions for and against. Where the page names a source, the starting '
                    'point sits in this part: (findings and predictions for + weight x starting point) / (findings and predictions for and '
                    'against + weight)',
    'Weight of verification': 'The weight of the findings and predictions, plus the weight of the starting point where the page names a source',
    'Truth score, argued': '(positive + weight x starting point) / (positive + negative + weight), which is the average of the two parts by '
                           'their weights before any component holds validity down',
    'Truth score': 'The average of logical validity and verification by those two weights, so it lies between them',
    'Independent reasons for': 'The sum of Uniqueness over the reasons to agree: two reasons a uniqueness page shows say the same thing '
                               'count as one',
    'Independent reasons against': 'The same, over the reasons to disagree',
    'Weight for, counting every reason': 'The second rule, not the truth score\'s: a reason or prediction weighs (Truth + Argument score) x '
                                         'Linkage x Importance x Uniqueness, Argument score being its own page\'s Score, with no '
                                         '(2 x Truth - 1) and no confidence gate, so it counts before it is argued; a finding weighs the '
                                         'same x (1 + ESIW x ERQ x ERP/100), with no ceiling',
    'Weight against, counting every reason': 'The same, over everything against',
    'Score': 'Weight for less weight against, signed and open ended. Where an outcome is recorded, what happened takes the settled part of '
             'everything filed first. It is what the page brings, with its truth score, to any page that lists it as a reason',
    'Share for, counting every reason': 'The weights with nothing read from beneath them, as a share: (for + weight x starting point) / '
                                        '(for + against + weight). Kept to compare with the truth score, and read by no other number',
    'Interests listed': 'Interests in the table above',
    'Importance score': ('(weight for + being listed x starting point) / (weight for + weight against + being listed), the starting point being '
                         'the largest Validity x Linkage above, or the neutral constant when no interest with a page of its own is listed. '
                         'Where the table has no Being listed line, as on a work\'s importance, it is that starting point' if IMP_COUNTS else
                         'The largest Validity x Linkage above, or the neutral constant when no interest with a page of its own is listed'),
    'Weight for': 'The Total scores of the reasons to agree, added',
    'Weight against': 'The Total scores of the reasons to disagree, added',
    'Being listed': 'What one reason nobody has argued yet weighs: listing X under Y counts as one',
    'Weakest necessary helping argument': 'The lowest hold among the necessary helping arguments listed: 1 - the helping argument\'s own Linkage x '
                                          'weight against / (weight for + weight against + being listed), over everything filed on its '
                                          'own page',
    'Linkage score': '(weight for + being listed x starting point) / (weight for + weight against + being listed), and no higher than the '
                     'weakest necessary helping argument where the page lists any. Where a table has no '
                     'Being listed line, as on a work\'s linkage to a belief: (reasons to agree + weight x starting point) / (reasons to '
                     'agree and disagree + weight)',
    'Argued reasons to agree, total': 'The agree side added up, counting a reason only once something stands behind it',
    'Argued reasons to disagree, total': 'The disagree side added up, counted the same way',
    'Truth score\'s reading': '(argued reasons to agree + weight x starting point) / (argued reasons to agree and disagree + weight): what a '
                              'truth score multiplies X by' + ('. On an importance page it is the largest Validity x Linkage above, or the neutral constant' if IMP_COUNTS else ''),
    'Reasons to agree, total': 'The agree side added up',
    'Reasons to disagree, total': 'The disagree side added up',
    **{f'{name} score': '(reasons to agree + weight x starting point) / (reasons to agree and disagree + weight)'
       for name in ('Uniqueness', 'Equivalence', 'Driver', 'Validity', 'Quality')},
    **({'Uniqueness score': '(weight for + being listed x starting point) / (weight for + weight against + being listed), and no higher than an '
                            'equal share of one reason while its wording is nearly that of other reasons beside it and nobody has filed a '
                            'reason that it is a new point'} if UNIQ_COUNTS else {}),
    'Influence score': 'The same rule applied to the Influence Arguments table',
    'Media truth score': 'How well what the work backs holds up: carried truth x linkage, added over the beliefs that cite it, divided by '
                         'the sum of linkage',
    'Beliefs citing it': 'Belief pages that list the work under Media Resources',
    'Relied on (ReasonRank)': 'How much of the site depends on the page: its share of a walk that starts at the beliefs and steps to the '
                              'pages they read, and its place among all pages by that share',
    'Work value': 'ReasonRank x (1 - confidence): how much settling the page would be worth to everything above it',
    'Complete': 'Whether the belief has all of these: ' + ', '.join(name for name, _ in CORE_BAR) + '. The line at the foot of a draft '
                'says what it still needs',
    'Reasons on both sides': 'At least one reason on each side',
    'At least one interest': 'At least one interest listed',
    'Argued both ways, both readings filled': 'At least one reason on each side, and both readings filled',
}


WORDS = ('no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten')


def sections(min_voters=3, signin=False):
    """(anchor, the heading it explains, paragraphs of HTML, (words, method-page link) or None), in page order.
    `min_voters` is render_site.MIN_VOTERS, the number of voters before a share of them is printed."""
    C = dict(CONSTS)
    starts = (f'UNARG = {n(C["UNARG"])} for truth, DEFLINK = {n(C["DEFLINK"])}, DEFIMP = {n(C["DEFIMP"])}, '
              f'DEFUNIQ = {n(C["DEFUNIQ"])}')
    verdicts = ('<table class="plain"><thead><tr><th>What it does here</th><th>What it means</th></tr></thead><tbody>'
                + ''.join(f'<tr><td class="t">{k}</td><td class="u">{v}</td></tr>' for k, v in VERDICTS.items())
                + '</tbody></table>')
    engine_table = ('<table class="plain"><thead><tr><th>Quantity</th><th>How it is worked out</th></tr></thead><tbody>'
                    + ''.join(f'<tr><td class="t">{k}</td><td class="u">{v}</td></tr>' for k, v in ENGINE_LINES.items())
                    + '</tbody></table>')
    return [
        ('ranked', 'How every table is ranked', [
            'A number places what a table holds, not a hand. Reasons, findings and predictions put the '
            'heaviest first on each side, by what each weighs, a tie keeping the order it was filed in. Interests, and books '
            'and studies, put the strongest first by their Score. Costs and benefits rank by Expected value, with any '
            'nobody has priced last (the likeliest first), and Core Values Conflict puts the widest Gap first. Similar Beliefs puts the wording argued '
            'most equivalent first, and Ways of Saying the Same Thing the shortest wording first. What Would Change the Answer puts '
            'first the claim that could move the page the most, and Beliefs This Work Carries the belief whose carried truth times '
            'Linkage is largest, whichever way it points. Every other table that shows a Truth beside each claim puts the '
            'highest first: Objective Criteria, compromises, obstacles, laws and people on the record among them.',
            'Four keep an order of their own. Logical Anatomy follows the parts of the logical form above it, Earliest Found '
            'puts the oldest first, Score History the latest day first, and a linkage page puts the weakest of its helping '
            'arguments first, because that one limits the linkage.',
            'A table of more than five shows its top five and folds the rest under a Show all box, except '
            'the Scoring Engine, which is never folded. A factor with no page of its own reads, in grey, '
            'the labelled starting value it is scored at (a finding&rsquo;s Strength has no page either, but '
            'it is worked out from the kind of source the finding names, and reads in black once it names one); one '
            'whose page exists but has nothing argued on it reads where '
            'that page starts, as a link. Nothing is said about what nobody has filed: a cell with nothing in it is blank, '
            'and a column, a figure on a line, a side or a whole table with nothing in it is not shown until something is filed for it.',
        ], None),
        ('heading', 'The heading', [
            'The claim is the page&rsquo;s heading, and its <strong>Score</strong>, on the same line, is the number the '
            'page leads with; the figure beside each thumb after it counts the votes cast that way. On a belief or claim page the Score counts every reason, finding and prediction '
            'from the moment it is posted, each by what it weighs, and a reason loses weight only when somebody argues it '
            'down. Everything for is added and everything against taken away, so it is a signed number with no ceiling or '
            'floor: above 0 when more weighs for the claim than against it, below 0 the other way, and 0 with nothing filed.',
            'A click on the Score opens how it is worked out: the kind of debate the page holds, the rule that scores that '
            'kind, the rule worked through with this page&rsquo;s own numbers, and the <strong>truth score</strong> beside '
            'it. The truth score is what this page passes up to any page that lists it as a reason, and it counts a reason '
            'only once something stands behind it, an argument on its page or a source its page names, so a reason with '
            'neither adds nothing to it.',
            'The thumbs are votes, and a vote says what a person feels: <a href="#votes">What a vote says</a>.',
            'The trail above the heading runs from Home through the topics to the page this one is used on, and stops '
            'there: the page itself is the heading. A mark at the right under the heading says when a belief is a draft.',
            'A quiet line at the foot of the page says how it is filed: the topic&rsquo;s Dewey '
            'class where one is typed, and the <a href="types.html">kind of claim</a> it makes, which sets the questions '
            'the page has to answer and the '
            'kind of debate its Score is counted for. The kind is the Type an author typed where the claim is listed as a '
            'component of another, where there is one, and otherwise read from how the claim is used and worded; the panel the Score opens says which. '
            'The kind is never scored. A position on the topic axis is typed by the author to place the claim on the topic '
            'page&rsquo;s scale of -100 to +100; it is a label that places the claim on the topic page, and no score reads '
            'it. Every page that lists this claim is under Where This Page Is Used.',
            'On a belief page, the line of links under the heading jumps to the parts of the page (Arguments, Evidence, Criteria, '
            'Assumptions, Cost-Benefit, Interests, Values, Resolution, Definitions), and only to the parts it has.',
        ], ('counting every reason', 'method.html#tally')),
        ('votes', 'What a vote says', [
            'Thumbs up when a claim feels true to you, thumbs down when it feels false. One click is the whole vote, with no account. '
            'A second click takes it back. It is a report of a feeling and never a finding: A vote says what a person feels is true, not what is true. '
            'Votes are shown next to what the analysis says and never move a score. However many people like a claim, its Score moves only with '
            'what is filed for and against it and with the source the page itself rests on.',
            'Feeling sure and being right are different things. People accept a bad argument more often when they like where it '
            'ends, repetition makes a false statement feel truer, and people feel more empathy for their own group than for a rival. '
            'The findings, and the case that votes should count for more, are argued on '
            '<a href="p/site-scores-arguments-never-let.html">the page about votes and scores</a>.',
            'The page of a belief or claim also asks how much you support it, from 1 to 10. A thumb says what feels right or wrong '
            'to you; the number says how strongly you stand behind the claim once you have read the reasons for it and against it. '
            'It moves no score. Whether a thumb or a number is the better question is argued on '
            '<a href="p/site-scores-arguments-ask-readers.html">its own page</a>.',
            # where a reader can sign in (signin.py), a vote is counted by signing in, and the reader says who sees it
            ('Your thumbs and your numbers are kept in your own browser and nobody else sees them, unless you sign in. An account takes an email '
             'address and no password, and keeps them for you in place of the browser. Each one is public or private, as you choose: a public '
             'vote is counted and listed under the name you chose, and a private vote is in no count. The figure beside a thumb is the public '
             'votes, with those sent earlier through GitHub. Once ' if signin else
             'Your thumbs and your numbers are kept in your own browser and nobody else sees them, because the site is a set of files with no server to '
             'send them to. The link that appears after a vote sends that one vote to GitHub, which takes a free account, and it is '
             'then counted for everyone. The figure beside a thumb is the votes counted that way. Once ') +
            f'{WORDS[min_voters] if min_voters < len(WORDS) else min_voters} people have voted, the heading line also gives '
            'the share saying the claim feels true beside the truth score, with the gap between them: a wide gap says where people need '
            'more time with the argument. What is popular and what is strong are tracked apart, and '
            '<a href="lists.html#votes">Votes vs the analysis</a> ranks the claims where the two are furthest from each other.',
        ], None),
        ('reasons', 'Argument Trees', [
            'Reasons to agree sit on the left and reasons to disagree on the right (one above the other on a narrow '
            'screen), each side heaviest first. Each reason is a claim, linked from its words to its own page where it '
            'has one; a reason typed without a page of its own is shown unlinked, reads the grey starting values and has '
            'no thumbs under it.',
            'The line under each reason holds the four numbers it weighs by, in the order they multiply: Truth, Linkage, '
            'Importance and Uniqueness, shortened to T, L, I and U where two tables share the screen (point at a letter, or '
            'its number, to see its word). Truth is the reason&rsquo;s own truth score. Linkage is whether the reason, if '
            'true, would bear on this claim. Importance is how much the most valid interest it speaks to matters. '
            'Uniqueness is whether it makes a point no other reason here already makes. A grey number has not been argued yet and '
            'reads its starting value (Truth '
            f'{n(C["UNARG"])}, Linkage {n(C["DEFLINK"])}, Importance {n(C["DEFIMP"])}, Uniqueness {n(C["DEFUNIQ"])}). '
            'A linked number can be a starting value too: until something is argued on its page, it reads where that page '
            'starts.',
            f'Total score = {COUNT_RULE}, so any reason can be worked out and checked, and the Score on the heading adds up '
            'the total scores on each side. Argument score, beside Truth, is the reason&rsquo;s own Score, the number its own page leads with, '
            'so a reason with much argued for it brings more and one argued below 0 counts against the side it was filed on. '
            'A reason counts from the moment it is posted, at the truth its own page gives it: argued '
            'false, it weighs next to nothing, and shown to repeat another reason, it adds only what is new. A claim listed '
            'twice on one side is counted once, where it weighs most, and the other listing says so. The truth score, which '
            'is what this page passes up, counts a reason only once something stands behind it, an argument on its page '
            'or a source its page names; a click on the Score shows both.',
            'Every one of those numbers opens the page that argues it. <strong>Truth</strong> opens the reason&rsquo;s own page at the '
            'arguments that it is or is not logically valid and is or is not verified. <strong>Linkage</strong> opens the question of '
            'this one listing: if this were true, would it necessarily strengthen (or, for a reason to disagree, weaken) the belief? '
            '<strong>Importance</strong> asks how much it would matter to the belief. <strong>Uniqueness</strong> opens the other '
            'ways of saying the same thing, with the broader and the narrower versions.',
            'Linkage is the argument-to-conclusion linkage, how far the reason bears on this belief, and Importance is how '
            'much it matters to it. Both belong to this page alone: the same reason has separate ones on every other belief that lists it, so a low linkage '
            'says only that it bears little on this question. Reasons on one side worded nearly alike share '
            'one reason&rsquo;s worth: two count half each and three a third each, until '
            + ('somebody files a reason that they are different points. ' if UNIQ_COUNTS else 'a uniqueness page argues otherwise. ') + 'Reasons that '
            'make one point in different words each count in full until somebody argues that overlap. The '
            'line under the tables gives the weight of each factor for this kind of question; each is 1 until it is tuned. '
            '<strong>Necessary helping arguments</strong>, where a reason has them, are the claims that have to be true before the reason '
            'bears on this page: that a film is built around killing counts against its being a Christmas movie only if a Christmas '
            'movie has to share the values Christmas celebrates. Each links to a page of its own, where it is argued and can need '
            'helping arguments in turn, and the Linkage reads no higher than the weakest of them holds up. The Linkage after each one is its '
            'own: how far the reason needs it, 1 until somebody shows the reason bears on this page without it. A click on that number '
            'opens where to say so, and each reason filed there loosens the hold. The Respond link adds one. '
            '<strong>Similar arguments</strong>, where a reason has them, are the reasons on its side that read nearly like it or that '
            'a uniqueness page compares with it, each with its Total score here; Uniqueness says how far two of them make one point. Those with a higher '
            'Total score than this reason come first, as <strong>Better arguments</strong>: which is better is read from the scores and never typed. '
            'Under each reason that has a page of its own, the Feels true thumbs ask whether its claim feels true to you and the Linkage thumbs whether it '
            'bears on the claim it is filed under; where the reason also has an importance page, the Importance thumbs ask whether '
            'it matters much or little to that claim. The last two pairs are named for the score each is a vote about. The Linkage thumbs say this page when the reason is filed '
            'here and name the claim when it is not: a finding can be filed under one of the reasons. Each is a vote, and '
            'no vote moves a score. The line under the tables gives what the reasons on each side weigh. A Wording overlap '
            'line names two claims filed on the same side, as reasons, findings or predictions, that read alike; it is a '
            f'flag for somebody to argue on a uniqueness page. Two reasons {SAME_WORDS:.2f} alike or more share one reason&rsquo;s worth already; '
            'nothing else named there moves a score until somebody argues it.',
            '<strong>On a claim page</strong> this section is headed Is it true?, because that is the one thing a claim '
            'page asks, and it has two halves. <strong>Is it logically valid?</strong> holds the reasons to agree and to disagree. '
            '<strong>Is it verified?</strong> holds the findings, supporting and weakening, and the predictions. The line under '
            'them gives what each half comes to and what it weighs, and the claim&rsquo;s truth is the average of the two, '
            'weighted that way. Below that it lists '
            'the questions a claim of its kind has to answer (an empirical claim: who observed it, and does what was '
            'counted match the words; a causal claim: did the cause come first, and what else could explain it), each '
            'with where its answer is filed and a link that posts one. An answer that counts against the claim is a reason to disagree. '
            'Whether the claim bears on a page that lists it, how much it matters there and whether it makes a new '
            'point there are asked about that listing, not about the claim, so they are answered from the Respond link '
            'beside each listing under Where This Page Is Used.',
            '<strong>Respond to this argument</strong>, under each reason with a page of its own, opens one page that '
            'names the argument and asks what can be asked of it: is it true, does it bear on this page, how much does '
            'it matter here, does it repeat another reason here, and is its reasoning flawed. Each answer is a post, '
            'for or against. A finding, a prediction and a work have the same link, with the questions that fit them.',
        ], ('counting every reason', 'method.html#tally')),
        ('change', 'What Would Change the Answer', [
            'Every claim beneath this page held at false and then at true, one at a time, with the whole graph recomputed '
            'each time. If false and If true are where this page&rsquo;s truth score lands. Move is the '
            'distance between the two. If '
            'settled is the same distance with the input&rsquo;s confidence held at 1, as if the work behind it were finished. The '
            'inputs are ranked by the larger of the two.',
            'The gap between Move and If settled is the value of doing the work behind an input. The last column says '
            'whether an input alone carries the page across 0.50, the line a truth score crosses when the conclusion '
            'changes sides, and is left off where every input shown only moves the page. A truth score shown as 0.50 can '
            'sit just above or below the line; such a page reads for or against, and its inputs take the phrases for a '
            'page off 0.50.',
            'This is one input at a time and finds single points of failure; it does not test several inputs moving '
            'together, which is how correlated assumptions actually fail. The Not shown line counts the inputs ranked '
            'after the last one shown, several of which can tie with it, and any that sit deeper than the sweep looks.',
            'What it does here says what holding an input false or true does to this page:',
            verdicts,
        ], ('what would change the answer', 'method.html#sensitivity')),
        ('evidence', 'Evidence Ledger', [
            'On a claim page this table is the second half of Is it true?, under Is it verified?.',
            'Findings that can fail empirically, supporting on the left and weakening on the right, each side heaviest '
            'first. Each has its own page where its accuracy is argued; its source, where one is typed, is shown under it.',
            'Bears on says which claim the finding is filed under: this belief, or one of its reasons, in which case it '
            'counts on that reason&rsquo;s page and reaches this one through that reason&rsquo;s truth. A finding filed in '
            'more than one of these places is shown once and names each of them. Rests on, shown '
            'where the kind of source or more than one replication is recorded, names them; both are typed by the '
            'author.',
            '&ldquo;Starts at&rdquo; is where a finding&rsquo;s page begins before anyone argues with it, set by what kind '
            'of source it is, how many independent replications exist and how many of them agreed; point at a Starts at '
            'figure for its own numbers. A finding nobody has classified starts at 0.50. Starts at = 0.5 + 0.5 x ESIW x '
            f'(2 x ERP/100 - 1), with weight k x 2 x ERQ / (ERQ + 1), k = {n(C["K"])}.',
            'A finding weighs what a reason does times its Strength, 1 + ESIW x ERQ x ERP/100, which grows with the kind of '
            'source, its replications and the share of them that agree, with no ceiling: Total score = '
            f'{COUNT_RULE} x Strength. Point at a Strength figure for how it is made up. The line under the tables gives '
            'what the findings filed on this page weigh for and against; one filed under a reason counts on that '
            'reason&rsquo;s page.',
            'EVS, at the end of each line and totalled under the '
            'table, is the wiki&rsquo;s Evidence Verification Score, the unbounded sum of ESIW x Linkage x ERQ x ERP/100: '
            'shown for comparison and read by no score (<a href="method.html#evs">why</a>). Like the weight line, the '
            'total counts only the findings filed on this page, and it says how many of them have no source type or '
            'replication count recorded; a finding with no replication count counts as one study.',
        ], ('where a page starts', 'method.html#starts')),
        ('criteria', 'Objective Criteria', [
            'Pick the yardstick before you look at the reading. Each criterion is itself a claim with its own page, and a '
            'good one is one where supporters and opponents predict different readings; a criterion both sides expect to '
            'come out the same way tests nothing. How it is measured, and the reading each side predicts, are given under '
            'it.',
            'Validity: does it measure what is claimed? Reliability: would two observers get the same reading? Linkage: how '
            'directly does the reading bear on this belief? Importance: how much does the conclusion move once the reading '
            'is in? These four labels are typed by the author, not computed, and no score reads them; a Validity or Linkage '
            'typed Low marks the criterion as failing, which Structural Checks and What this page needs right now report. '
            'Truth is the criterion page&rsquo;s own truth score. Latest reading is a sourced number somebody has found; the '
            'column is shown once one of the page&rsquo;s criteria has one.',
        ], ('objective criteria', 'method.html#criteria')),
        ('falsify', 'Falsifiability Test', [
            'Evidence rarely proves or disproves anything outright; it strengthens or weakens. These are the strongest '
            'realistic score-movers in each direction, stated like a bet: what result, from what kind of source, by when. '
            'Where a result has its own page, Truth is that page&rsquo;s truth score: how far it has been argued that '
            'the result will turn up. Whether it would actually move this belief if it did is a linkage question, which '
            'this table does not show.',
        ], None),
        ('predictions', 'Testable Predictions', [
            'On a claim page the predictions are under Is it verified?, after the findings.',
            'If this belief is true, what should the world show that it would not show otherwise; if false, what instead? '
            'Under each prediction is by when, and how it is checked. Truth is the prediction&rsquo;s own truth score, not '
            'the Score beside it, which is the one its page leads with: 0.50 until somebody argues whether it will happen, and moving as they do. A '
            'recorded outcome is one more finding on the prediction&rsquo;s page and moves its Truth only slightly; on a '
            'belief page, what happened is counted first in the Score.',
            f'A prediction weighs what a reason does, Total score = {COUNT_RULE}: at a Truth of 0.50 with nothing filed under it, it weighs half what it '
            'would argued up to 1, and next to nothing argued down to 0. The line under the tables gives what the predictions for and against '
            'weigh, and the share of predictions that are dated and have a linkage reading of 0.50 or more.',
            'Prediction with the most at stake, in What the numbers are made of, is the prediction with no outcome '
            'recorded whose own Truth could still move the truth score most, either way, as it is argued toward 0 or 1: '
            f'At stake = {STAKE_RULE}, largest at a Truth of 0.50.',
            'Interests at stake, under a prediction, are the ones its importance page lists, each with the side of this belief '
            'that has it among its interests. They are what people stand to gain or lose by how the prediction comes out, so two '
            'people who disagree about a forecast can still agree on what to protect.',
            'An outcome is recorded on <a href="predictions.html">the predictions page</a>: a report that a prediction came '
            'true, or that it did not.',
        ], ('counting what has happened', 'method.html#outcome')),
        ('anatomy', 'Logical Anatomy', [
            'One sentence is usually several claims. Where a logical form is typed, it splits this one into its parts, '
            'joined by AND and OR; the table types each part, says whether the sentence states it, and names what it '
            'silently assumes.',
            'The logical validity of a page cannot exceed the weakest load-bearing component that has its own page and '
            'has been argued or sourced: an argument is no sounder than something it needs. Which components are '
            'load-bearing is typed by the author, not argued (the Load bearing (typed) column); the wiki&rsquo;s Necessity '
            'Score is not computed. The line under the table gives logical validity as the reasons argue it and as counted, '
            'and the truth score that results, after the weakest of the load-bearing components that can hold it down (those '
            'with a page of their own that has been argued or sourced) where there is one. A load-bearing component nobody has '
            'argued or sourced holds nothing down.',
            'Foundational Assumptions lists, under Required to Accept This Belief and Required to Reject This Belief, the '
            'assumptions each side needs, each with its truth beside it.',
        ], ('the conclusion cannot outrun its premises', 'method.html#premises')),
        ('costs', 'Cost-Benefit Analysis', [
            'Not the cost of the belief being true, but of doing what it implies: who gains, who pays, in what units, and '
            'how likely. Every cost and benefit is a claim with its own page, so Likelihood is that page&rsquo;s truth '
            'score, and Expected value is the estimate times Likelihood. The estimate and its range are typed by the author, '
            'in its own units. One nobody has priced shows its Likelihood alone, and an estimate with no unit has no Expected '
            'value until the unit is typed. A range is shown where one is typed; a single '
            'number is not an estimate a decision can be checked against, so Structural Checks counts the priced costs and '
            'benefits that have none.',
            'Each is filed under a category by the unit it is counted in (<a href="method.html#categories">the list of '
            'units</a>). Counts always add; expected values are added only when they share a unit, so a category priced in '
            'two units gives no total. A total covers what has an estimate and is blank where nothing has. A net needs an '
            'estimate on both sides, because a side nobody has priced is not worth 0. Net by unit lists each unit that has one, and is left off where '
            'each unit belongs to one interest, because Who gains, who pays then shows the same figures. Who gains, who '
            'pays adds them by the interest each names, and says how many units they are in where an interest&rsquo;s are '
            'counted in more than one. Short vs. Long-Term lists the effects expected '
            'within two years and from five years on, each a claim with its own truth.',
        ], ('costs and benefits', 'method.html#cba')),
        ('interests', 'Interests, Not Positions', [
            'A position is what a side demands; an interest is what it wants out of the demand. Each interest has a subject (who wants '
            'what), and that one sentence is argued two ways that never borrow from each other. Validity asks whether the '
            'interest should be honored, and is settled on the interest&rsquo;s own page by the mirror test: would the side '
            'accept the same interest honored for its opponents, and what happens if everyone pursues it? Who holds the interest, '
            'how many of them there are and how much power they have never count. Drives asks whether this interest is really '
            'why the side holds its position, and is settled by the side&rsquo;s record, not its rhetoric (the scoring '
            'methodology calls it Linkage Accuracy). Interest score = Validity x Drives, and each side lists its interests '
            'strongest first by it.',
            'A motive that is real and illegitimate stays in the table with its low validity: it is scored, not deleted, '
            'and the same suspicion applies to both sides. An interest whose Validity is argued down to 0.20 or lower is named '
            'under its side&rsquo;s table as pretextual or low validity, and kept; a side with none has no such line.',
            'Core Values Conflict: both sides hold the same values and rank them differently. The two rank '
            'columns are typed by the author, and the gap between them is the only typed input to the kind of dispute named '
            'after the tables.',
            'The primary conflict pair is computed: the interest with the highest Validity x Drives on each side, and the '
            'share of the paired weight on the supporting side. It is the one disagreement actually driving the debate. The '
            'product uses validity on purpose, so a cover story cannot lead a side and neither can a worthy interest nobody is '
            'moved by. Validity is whether the interest should be honored, argued on its own page and never by the power of who '
            'holds it; Drives is whether the interest is really why this side holds its position, settled by what the side '
            'does. They are different numbers.',
            'Interests with No Side Yet are ones a reader filed as at stake without saying who holds them. They have a Validity '
            'and no Interest score until somebody files them under Supporters or Opponents.',
            'Shared and Conflicting Interests, Advertised vs. Actual Motivations and, under Resolution, Best Compromise '
            'Solutions, Best Alternative to a Negotiated Agreement, Primary Obstacles to Resolution and Biases are each listed with '
            'their truth beside them. A best alternative is what a side would do if nothing is agreed: go to court, wait for the next '
            'election, or live with things as they are. A compromise holds only if each side does better under it than that, and '
            'whether it does is argued as a reason on the compromise&rsquo;s own page. No score reads it. Dispute types says what '
            'exactly is disputed and what would move it; the kind leading here is computed from the tables (evidence '
            'on both sides, linkages argued down, the value-ranking gap) and marked in the table, or named '
            'under it when no kind in the table leads, and a definitional dispute is not computed.',
        ], ('kind of dispute', 'method.html#dispute')),
        ('media', 'Media Resources', [
            'Each work has its own page where its quality and its influence are argued separately; how strongly it bears on this '
            'belief is its Linkage, argued on a linkage page. Total score = Quality x Linkage x Influence x Importance, and '
            'each side lists its works strongest first by it.',
            'These works are shown, not counted: the belief score is arguments, evidence and predictions only, because a book '
            'is a container for reasons rather than a reason.',
        ], ('media page', 'method.html#media')),
        ('law', 'Legal Framework', [
            'Supporting Laws and Contradicting Laws: the laws and rulings that assume the belief, and those that contradict '
            'it, each with its truth beside it. They are shown, not counted. A statute or ruling filed as a finding in the '
            'Evidence Ledger counts there, as a primary official record. Institutional agreement is a datum, not proof.',
        ], None),
        ('general', 'General to Specific Belief Mapping', [
            'Upstream (More General): the broader principles this belief inherits from. Downstream (More Specific): the '
            'narrower beliefs that inherit from it. Each is split into Support and Oppose, by whether it supports or opposes '
            'this belief, and none of them moves its score. Linkage is shown where a linkage page argues how strongly one belief '
            'leads to the other; <a href="mine.html">My conclusions</a> reads it, and no score does.',
        ], None),
        ('similar', 'Similar Beliefs', [
            'More extreme and more moderate wordings of the same idea. Equivalence is the truth score of an equivalence page, the '
            'page that argues whether two wordings make the same claim. Near 1 means a merge candidate, not a new page. A '
            'wording nobody has opened an equivalence page for has a link to post whether it is the same claim, and no number.',
        ], ('equivalence pages and their four bands', 'grouping.html#wordings')),
        ('wordings', 'Ways of Saying the Same Thing', [
            'Each wording is a claim with its own page; Equivalence is the truth score of the equivalence page that says it makes the '
            'same claim as this one, and Verdict reads it on four bands once somebody has argued it. A more extreme or more '
            'moderate belief is under Similar Beliefs and not here. Shorter is better only once the equivalence holds: '
            f'the shortest wording whose equivalence scores at least {MERGE:.2f} stands in for this page in breadcrumbs and '
            'index columns. Until one does, the page&rsquo;s own wording is used wherever space is short; argue an '
            'equivalence page up to that line and the shortest wording that clears it takes over.',
        ], ('equivalence pages and their four bands', 'grouping.html#wordings')),
        ('used', 'Where This Page Is Used', [
            'Every page that reads this one, which table it sits in, and as what: a reason, the linkage of a reason, its '
            'importance, and so on. One claim, one home, every use visible. Where the page is listed as a reason, a '
            'finding, a prediction or a work, the Respond link on that line asks the three things that belong to that '
            'listing alone: does it bear on that page, how much does it matter there, and is it a new point there. Under a page '
            'that lists this one as a reason, Better arguments names up to three reasons on the same side of that page with a higher '
            'Total score there than this one has.',
        ], None),
        ('history', 'Score History', [
            'The page&rsquo;s Score at the end of each day on which it moved, in UTC, the latest first, with a drawing of the whole record '
            'above it. A page whose Score has not moved since it was first recorded has no such part.',
            'Every day is counted by the rule the Score uses now. When the rule changes, the past days are worked out again, usually within the hour and within a '
            'week at the latest, each from the tables the site held on that day, so a move here is always something filed and never a change in how '
            'Scores are counted. A past Score can therefore differ from the one the page showed at the time.',
            'What moved it names the entries that did most: first the ones that moved the Score the way it went, then the ones that pushed the '
            'other way. An entry was filed, was taken off, or came to count for more or for less, and then every figure on its line that '
            'changed is given with its two values. A reason against the claim that loses its own argument raises the claim&rsquo;s Score. Where '
            'more than four entries moved it, three are named and the rest are one sum, so the amounts always add up to the change.',
            'When what happened to a prediction is recorded, the whole page is weighed again by the result '
            '(<a href="method.html#outcome">how</a>). That is one amount, under the prediction&rsquo;s name, with how much of the question the '
            'result settles.',
            'The beliefs whose Scores went furthest over 30 days are on <a href="moved.html">Scores that moved most</a>.',
            'No score reads the record. It is published as <a href="data/history.csv">data/history.csv</a>, with every belief&rsquo;s Scores in '
            '<a href="api.html#history">a file a game reads</a>.',
        ], None),
        ('definitions', 'Definitions', [
            'Terms the debate turns on, defined operationally (how would you measure it?), not philosophically. A '
            'definition with a page of its own shows its Truth.',
        ], None),
        ('people', 'People on the Record', [
            'Who holds a belief never changes its score. These names carry history, not weight. Each listing is itself a '
            'claim, that the person holds the position, with its source.',
            'Earliest Found holds the oldest record of somebody saying it that has been found so far, with its date, for the '
            'claim and against it. It is never proof that nobody said it sooner: an older record goes above it.',
        ], None),
        ('todo', 'Add to this page', [
            'A part of the page nothing is filed in is not shown, and the page does not list it as missing. Each such part '
            'has an Add link here for its first entry, and the part appears once that entry is filed. A part that is '
            'missing says nobody has filed anything there yet: an empty table is not a finding. Of the parts a page '
            'can carry, only the Evidence Ledger and Testable Predictions feed the confidence score.',
            'On a belief or claim page the last line opens a form for saying that the same claim is argued on another site.',
        ], None),
        ('needs', 'What this page needs right now', [
            'Named gaps, read off the tables above, so a newcomer can see exactly where a contribution goes. Each one points '
            'at something the page already holds: the strongest reason nobody has answered, a reason with no source '
            'filed for it or beneath it, a criterion nobody has read. A part with nothing filed in it is not listed here; its Add link is under Add '
            'to this page. None of them requires agreeing with the page, and each one links to the form it goes in, or to '
            'Contribute when no form takes it (a criterion&rsquo;s first reading).',
        ], None),
        ('consensus', 'Consensus', [
            'A belief has reached consensus when its Score has settled and enough different people have tested it. Five tests '
            'say whether that has happened, and all five have to be passed: the Score has been steady, enough people have filed '
            'reasons, findings or predictions here or beneath, no one person filed most of them, the sources have been checked, and the reasons '
            'have something filed on their own pages.',
            'Consensus here means the question has been worked through, and never that people agree or that the belief is true. '
            'A belief can reach it with a Score below zero. Votes are not counted, and no score reads any of this.',
            'Two figures under the table make a consensus stronger without being needed for it: how many linkages have been '
            'argued, and how many independent studies are cited, with how many of those were blind (the people taking part, or '
            'the people judging the result, did not know who was in which group).',
            'The number of days the Score has been steady opens the page&rsquo;s <a href="#history">Score History</a>, which it is read from.',
        ], ('consensus', 'method.html#consensus')),
        ('numbers', 'What the numbers are made of', [
            'This block comes after the reasons on purpose: a number met before what it rests on is a verdict. Most lines '
            'are read off the tables above; What this rests on is the source the page itself cites, Relied on reads the '
            'whole site, and the shares line reads the play-money ledger.',
            '<strong>What this rests on</strong> appears where the page itself cites a source: what kind of source it is, '
            'how many independent replications it has and how many of them agreed, all typed by the author, and the '
            'starting point and weight they give the page (<a href="method.html#starts">the rule</a>).',
            '<strong>Score</strong> is the number on the heading, by the rule for this kind of debate, worked through with '
            'this page&rsquo;s own numbers: the independent reasons for and against (two worded nearly alike count as '
            'one, and so do two that a uniqueness page shows say the same thing), what everything for and against weighs, findings included, and where the page '
            'starts and with what weight. <strong>Truth score</strong> is what this page passes up to any page that lists '
            'it as a reason; it counts a reason only once something stands behind it, an argument on its page or a source '
            'its page names, so a reason with neither adds nothing to it (<a href="method.html#compared">how the two '
            'compare</a>).',
            '<strong>Agree share of the truth score&rsquo;s weight</strong> is the share of the weight the truth score '
            'counts (reasons, findings and predictions) on the agree side, before the starting point. Where a load-bearing component holds logical validity down, the line says what the '
            'reasons argue to and names the component holding it.',
            '<strong>The two parts of the truth score.</strong> Logical validity is the argument-based score: the reasons '
            'to agree weighed against the reasons to disagree. Verification is the test-based score: the source the page '
            'rests on, its findings and its predictions. The total is the truth score: the average of the two, each weighted by how much stands behind it, so it '
            'lies between them. Where a load-bearing component that has been argued or sourced is weaker, logical validity '
            'is held at it, and the line says so. A grey number is a starting point nothing stands behind yet (<a href="method.html#parts">the rule</a>).',
            '<strong>Importance</strong> is how valid the most valid interest listed on the page is, on either side '
            '(<a href="method.html#importance">the rule</a>). <strong>Confidence</strong> is how much of the work behind '
            'the score has been done, with its two weakest parts (<a href="method.html#confidence">the rule</a>). '
            '<strong>Relied on</strong> is how much of the site depends on this page, as its share of a walk from the '
            'beliefs to the pages they read (<a href="method.html#reasonrank">the rule</a>).',
            '<strong>Strongest reason for</strong> and <strong>against</strong> are the reasons each side of the Argument '
            'Trees puts first, with what each weighs. <strong>What would move this most</strong> is the top input of What '
            'Would Change the Answer: the truth score with it held false and held true or, where it moves nothing yet, how far it could. '
            '<strong>Prediction with the most at stake</strong> is the prediction with no outcome recorded whose own Truth '
            'could still move the truth score most, either way. '
            '<strong>Net expected value</strong> is the expected value of the benefits less that of the costs, within each '
            'unit, with how many costs and benefits it leaves out for want of an estimate or of a unit and how many of the priced ones '
            'have no range. It is there once some unit has an '
            'estimate on both sides. <strong>Kind of dispute</strong> is computed from the tables (<a href="method.html#dispute">the rule</a>). '
            '<strong>Coverage</strong> counts the reasons, findings and predictions that have no linkage, importance or '
            'uniqueness page yet (one whose page exists but has nothing argued on it still reads its starting value and is '
            'not counted), and names the pages beneath this one that are one-sided or empty.',
            '<strong>Shares</strong>: one share for costs the truth score in play dollars, and one against costs the rest '
            'of the dollar. Play money, shown beside the analysis and never read by it: no amount invested or bet moves a '
            'score (<a href="method.html#market">the rules</a>). <strong>Bets on this Score</strong>: two links that bet play money '
            'that the page&rsquo;s Score will end the month higher, or lower, than it began it, with the money already in the pool. '
            'Bets are taken from the 1st to the 15th and paid on the Score written down for the last day, in which a reason counts a seventh for each day it has stood. '
            'Whoever bets can also argue, and win by it (<a href="method.html#score-bets">the rules</a>). '
            '<strong>Truth score, counting what has happened first</strong> appears on a '
            'belief page once a prediction has an outcome recorded: the truth score with what was predicted and then observed counted '
            'first, ahead of the evidence that only forecast it, as the Score counts it (<a href="method.html#outcome">the rule</a>). '
            '<strong>War of ideas</strong>: a link that starts a war over the page&rsquo;s Score, and any war already started over it '
            'with both sides&rsquo; Player strength (<a href="#war-page">a war&rsquo;s page</a>, <a href="method.html#wars">the rules</a>). '
            '<strong>On Kalshi</strong> and <strong>On Polymarket</strong> appear once somebody has linked a market there that asks '
            'this page&rsquo;s question: the market under its own title, as the exchange words it, and the day it was checked. '
            '<strong>Show its price</strong>, beside a single market on Polymarket, opens a card that comes from Polymarket. The price '
            'is the exchange&rsquo;s and no score reads it (<a href="method.html#exchanges">the rules</a>). '
            '<strong>Brought in from</strong> and <strong>Also argued on</strong> name another argument site where the same claim '
            'stands, with a link to it there: brought in from, where the person who wrote the claim there carried the words over, and '
            'also argued on, where the page there makes the same claim. A link at the end of Add to this page opens the form that says so. Nothing on '
            'the other site is fetched or scored '
            '(<a href="builders.html#elsewhere">what the link is</a>).',
            'How the tables above are ranked is <a href="#ranked">at the top of this page</a>.',
        ], None),
        ('share', 'Share this argument', [
            'On a belief page. An argument settles nothing on a page nobody reads. The box holds the claim, its Score and the two strongest '
            'reasons on each side as plain text: paste it into a reply wherever the question is being fought over, or share '
            'the page itself. Both sides go with it, so nobody is handed half the case.',
        ], None),
        ('market-question', 'Market Question', [
            'On the page of a dated prediction that has not come due. Kalshi and Polymarket both take suggestions for new markets '
            'and decide for themselves what to list; neither lets a site open one. Kalshi asks for a title, the case for it, a '
            'settlement source and a close date, and Polymarket for a title, a resolution source and evidence of demand. The box '
            'holds the prediction in that shape, from cells the prediction already has: its sentence, the belief it tests, how it '
            'is to be checked, and the day it falls due. Nothing in the box is written for the page. A belief that argues what '
            'should happen on an issue those exchanges take many bets on has the same part, asking whether its Score will be above zero '
            'on the last day of next month, once the page is steady enough for a bet in real money (<a href="method.html#score-bets">the bar</a>).',
            '<strong>How Kalshi takes a suggestion</strong> opens Kalshi&rsquo;s own instructions, and the box is what to paste. '
            '<strong>Post it to @Polymarket on X</strong> opens a post that tags Polymarket with the title, the close date and the '
            'page&rsquo;s address. <strong>Link a market that asks this</strong> is for a market already listed on either exchange: '
            'once linked it is shown under the exchange&rsquo;s name, among this page&rsquo;s numbers and under the prediction wherever it '
            'is listed, and the exchange is no longer offered a suggestion here. A market&rsquo;s price is the exchange&rsquo;s and no '
            'score reads it (<a href="method.html#exchanges">the rules</a>).',
        ], None),
        ('checks', 'Structural Checks', [
            'What the shape of the argument shows, each finding marked by how serious it is. Serious: circular support, '
            'where the reasons beneath a claim lead back to it, and a claim that assumes its own conclusion, where a '
            'load-bearing premise rests on the claim or is argued to be the same claim. Worth checking: the same page '
            'listed more than once, two reasons that may make the same point, a page resting only on authority or '
            'experience, findings filed above the premise they bear on, an objection that holds up as well as the claim does '
            '(all of them are on <a href="clash.html">Claims and objections that clash</a>), and costs and benefits given as single figures. '
            'A note: a belief with no testable prediction, criteria none of which fails, and nobody arguing the other '
            'side. Below them, reasons whose wording suggests a named fallacy, and claims that read the same as this one '
            'with an accusation filed against them. The section appears only when one of these fires.',
            f'None of these changes a score. (Reasons {SAME_WORDS:.2f} alike or more share one reason&rsquo;s worth in the Score whether or '
            'not they are named here.) A flag is a question, not a verdict: the same words that mark a personal attack '
            'also open an honest argument about a conflict of interest, so each flag says which words set it off and opens '
            'a form on the flagged claim&rsquo;s own page to argue that it is, or is not, the fallacy.',
        ], ('structural checks', 'method.html#checks')),
        ('engine', 'Scoring Engine and Cite this page', [
            'Every value in the Scoring Engine table is computed at build time: the scores, totals, weights and parts from the '
            'tables above it, and how much of the site relies on the page, with what settling it would be worth, from the whole '
            'site. A page shows the lines its kind has, and leaves out the totals of what is filed while nothing is. What an '
            'author typed on the page is named under the table, where there is any.',
            engine_table,
            'Cite this page names the revision the numbers came from. The revision is what makes them quotable: the numbers '
            'move as the argument is worked on, and rebuilding that revision reproduces them exactly. The page&rsquo;s own '
            'totals (its Score, truth score, confidence, starting point, what everything for and against weighs by each '
            'rule, how much of the site relies on it, and the top eight inputs of What Would Change the Answer) are also '
            'published as data, in a file beside it, with the figures under each reason, finding and prediction and the claims '
            'that say much the same thing; the figures under a cost or an interest are not.',
            f'A factor with no page of its own reads its starting value ({starts}), and a page&rsquo;s starting point '
            f'counts with weight K = {n(C["K"])} times a bounded reward for the independent replications it records, so '
            f'at most {n(REP_CAP)} x K.',
        ], ('the labelled constants', 'method.html#constants')),
        ('take-part', 'Taking part', [
            'Every table that takes entries has an Add link under it, or under the pair of tables it sits in, that opens '
            'a short form; a few take none, among them What Would Change the Answer and the Scoring Engine, which the site '
            'works out for itself. Submitting a form opens a prefilled GitHub issue; you '
            'need a free account (<a href="https://github.com/signup" rel="nofollow">sign up</a>). As you type, claims '
            'already on the site that say the same thing are shown, and a duplicate becomes a vote for the one already here. '
            'Anything new typed with it, such as a newer reading or another source, waits for the maintainer to add.',
            'To answer a reason, finding, prediction or work that has a page of its own (whether it is true, its linkage '
            'to this claim, its importance, whether it repeats another, or a mistake in its reasoning), use the '
            '<em>Respond to this argument</em> link under it (finding, prediction or work, for those): it opens a page that '
            'asks those questions about that one entry, with a form for and a form against each. <a href="vocab.html">Every kind '
            'of post</a> is listed, grouped by the question it answers, with what it can move.',
            'What happens next: a check runs for a claim already saying the same thing, then your submission either counts '
            'as your vote for that claim or opens a pull request with your post for the maintainer to merge.',
            'On a phone, GitHub&rsquo;s app may open with an empty box in place of the form. The title then says where your '
            'post goes, so leave its last words as they are and send it. Your whole post is also copied, so you can paste it '
            'into the box, which keeps a source or anything else you typed.',
            'If you would rather use git, everything here is stored in the '
            '<a href="https://github.com/myklob/ideastockexchange">repository</a>. Without an account, the Copy as text '
            'button in any form puts your submission on the clipboard so you can send it another way. With scripts turned '
            'off, each Add link opens the form on GitHub with the page and its table filled in, and a thumb opens a filled-in vote there; the check for a claim already on the '
            'site, the Copy as text button, the question from 1 to 10 and the words a number or a factor shows when pointed at need scripts; this guide says what each one means.',
            'Every page can also be copied as a Reason Outline, plain text that holds everything listed on it: copy it, add your own lines '
            'under the ones they are about, and post it back with the outline form '
            '(<a href="outline.html">how to write one</a>).',
        ], None),
        ('related', 'Contribute and Related Beliefs', [
            'Contribute opens with the one note on taking part, which <a href="#take-part">Taking part</a> gives in full, '
            'then names the maintainer to contact, with a link to open an issue for anything an Add link does not take. The '
            'full code and its documentation are on GitHub, for anyone who wants to check how a number is worked out, help '
            'build the site, or adapt it for their own use. Related Beliefs, on a belief page, lists the beliefs filed under '
            'the same topic, the highest Score first and drafts after complete beliefs, with this page in its own place, '
            'unlinked. The line after it says how the page '
            'is filed (<a href="#heading">The heading</a> explains each part), what a draft still needs, and who proposed the belief.',
        ], None),
    ] + other_pages()


# The other kinds of page, after the belief page's parts. Each special page's argument section keeps one line under its
# table (render_site.SPECIAL_CAP) and links its part here, which gives the full account the caption used to.
OTHER_TITLES = {'linkage': 'A linkage page', 'importance': 'An importance page', 'interest': 'An interest page',
                'uniqueness': 'A uniqueness page', 'equivalence': 'An equivalence page', 'driver': 'A driver page'}
EXACT_FOR = {'importance': ('Importance page', 'method.html#importance-page'),
             'equivalence': ('Computed equivalency', 'method.html#equivalency'), 'media': ('Media page', 'method.html#media')}
FORMULA = ('The one formula', 'method.html#formula')
OTHER_MORE = {
    'linkage': ['<h3 class="sub" id="linkage-counted">How a Linkage Is Counted</h3>',
                'Three questions decide whether a reason bears on the claim it is filed under: is it about the same subject, does it '
                'answer the claim as stated and not a changed version of it, and would the claim have to move if the reason were '
                'true. Being listed under the claim counts as one reason, not yet argued, that it does. Every reason filed on the '
                'linkage page counts beside that from the moment it is posted, so a link nobody has questioned reads 100%, one '
                'objection nobody has answered halves it, and a reason filed for the link raises it again. Each reason&rsquo;s '
                'line ends in what it weighs, and the line under the two tables adds them up. The Score on the heading opens '
                'the working, with the linkage a truth score reads beside it: that one counts a reason only once something stands '
                'behind it. A work&rsquo;s linkage to a belief and a reason&rsquo;s linkage to an interest are multiplied into no '
                'Score, so those two kinds of linkage page count a reason once it is argued.',
                'What is asked depends on what is listed. A reason or a finding is asked whether the claim would have to move if it were '
                'true. A prediction is asked whether the claim would have to move if it came true, and a result both sides expect should '
                'score low. A reason listed for an interest is asked whether it really speaks to that interest, and a work whether it '
                'supports the claim at all.',
                'A relevance fallacy (a different subject, a changed version of the claim, whataboutism, an attack on the person) is a '
                'reason to disagree on the linkage page. It is weighed as every other reason there is, and argued up or down on its own page.',
                'A click on Linkage under a reason opens its linkage page. Where nobody has argued one yet, it opens the same '
                'question with both claims filled in, and each kind of answer there is a link that posts it.',
                'One sentence saying why the reason would or would not move the claim can be typed, and then stands in the Check '
                'table after the wording of the two claims. A Reason Outline sets it with <code>Bridge:</code> (<a href="outline.html">how to write one</a>).',
                '<h3 class="sub" id="helping">Necessary Helping Arguments</h3>',
                'Many reasons bear on a claim only if something else is true that nobody has said. Each such claim is listed here with a '
                'page of its own and is shown under the reason wherever the reason is listed on that page. If it is false, the reason can be true '
                'and the conclusion does not move, so the linkage reads no higher than the weakest of them. How far one holds up is '
                'counted from everything filed on its own page, from the moment it is posted: in full until somebody questions '
                'it, half with one objection nobody has answered. A helping argument belongs here only if the reason fails without it; '
                'one that merely adds support is a reason to agree. The Linkage under each one says how far the reason needs it: 1 until somebody '
                'files a reason that it does not, a half with one such reason nobody has answered. The Respond link under it takes that reason, which loosens its hold. A helping argument can rest on reasons that need helping '
                'arguments of their own, each on the linkage page where that step is argued.'],
    'importance': ['A click on Importance under a reason opens its importance page. Where nobody has argued one yet, it opens '
                   'a page that asks how much it would matter to the belief, with both claims filled in, and each kind of answer there is a link that posts it.',
                   f'Interests at stake {"sets where the number starts" if IMP_COUNTS else "sets the number"}: each interest it lists has a Validity, argued on the interest&rsquo;s own page, and a Linkage, '
                   'how far the reason speaks to it. Reasons It Matters More or Less holds what readers say of its size: how many people it '
                   'touches, how long it lasts, whether it can be undone, whether it goes to the heart of the question. '
                   + ('Each of those counts from the moment it is posted, in a Score: from a start of 50%, one reason nobody has answered that it is central '
                      'brings the importance to 75%, and one that it is a side issue to 25%. A truth score reads the interests alone, and the '
                      'Score on the heading opens both.' if IMP_COUNTS else 'No score reads those yet.'),
                   'One interest page serves every reason that speaks to it, so nobody argues importance twice. To dispute an importance, argue '
                   'on the interest&rsquo;s own page that it is less valid, or on the listing&rsquo;s linkage page that the reason does not '
                   f'speak to it{", or file here that it matters less than it looks" if IMP_COUNTS else ""}.'],
    'interest': ['Validity is the page&rsquo;s truth score: how legitimate the interest is in general, on its own, whoever holds it and '
                 'however much power they have. How much it drives a position is a different number, argued on a driver page.',
                 'Five things about an interest are typed, and no score reads them: the value it serves and how it would be measured, which '
                 'stand at the top of the page, and what each side expects the measure to show if the belief is true and if it is false, and '
                 'the latest reading, which stand in the Check table. One nobody has typed is '
                 'left out, and a page with no reading typed has no Check table. A Reason Outline sets them with '
                 '<code>Appeals to:</code>, <code>Measured by:</code>, <code>If true:</code>, <code>If false:</code> and <code>Latest reading:</code> '
                 '(<a href="outline.html">how to write one</a>).'],
    'uniqueness': ['The page that lists X multiplies what X adds by this score, and Z keeps all of its own, so the discount falls on the later '
                   'of the two. If X and Z are about 90 percent the same, X adds about 10 percent of what it would add alone. The reasons on '
                   'this page decide that percentage.',
                   *(['Being listed counts as one reason, not yet argued, that X is a new point, and every reason filed here counts beside that '
                      'from the moment it is posted. So a uniqueness nobody has questioned reads 100%, one reason nobody has answered that X repeats Z '
                      'halves it, and a reason that X is a new point raises it again. While the wording of X is nearly that of other reasons '
                      'beside it, it reads no more than an equal share of one reason, until somebody files a reason here that it is a new point. '
                      'A truth score counts a reason filed here only once something stands behind it, and the Score on the heading opens both.'] if UNIQ_COUNTS else []),
                   '<h3 class="sub" id="uniqueness-sayings">Other Ways of Saying It</h3>',
                   'A click on Uniqueness under a reason opens the claims that say much the same thing, sorted by how much they '
                   'cover. <strong>Upstream</strong> claims are more general: they say less, so they are true in more cases. '
                   '<strong>Downstream</strong> claims are more specific: they say the same and then something narrower. Between '
                   'them are the claims that say the same thing, and those with much of the wording in common that are neither. '
                   'A group with nothing in it is not shown.',
                   'A claim somebody has filed as broader, narrower or the same comes first, and the line under it says so and opens the page '
                   'that argues the pair where there is one. <strong>More extreme</strong> and <strong>more moderate</strong> versions, as '
                   'filed under Similar Beliefs, have groups of their own. The rest are placed by their wording alone, and the line under each says so. Alike is how much the '
                   'words of the two overlap, from 0 to 1. It compares words and not meaning, so it is a list to check: it can miss '
                   'the same point in other words, and it moves no truth score. The other arguments on the same side of the page '
                   'follow, because those are the ones it could be repeating.'],
    'equivalence': ['The Similar Beliefs table on X&rsquo;s page shows this score as Equivalence. Near 1, the two belong on one page.',
                    '<h3 class="sub" id="equivalence-overlap">Where the Two Sit Among the Other Pages</h3>',
                    'Counted from the tables: two claims that are read by the same pages, read the same pages and cite the same '
                    'findings behave as one claim. Shown, not counted: none of it moves a score.'],
    'driver': ['Y&rsquo;s page shows this score as Drives on the interest, and multiplies it by the interest&rsquo;s Validity to rank the '
               'interests on each side. Validity is decided on the interest&rsquo;s own page, by argument and never by power. Whether the '
               'position could bend is a separate question, which this page does not answer.'],
}
# A work page keeps one line under each section and links that section's account here.
WORK_PARTS = [
    ('work-carries', 'Beliefs This Work Carries',
     'Each is a belief page that cites this work, and which way the work bears on it. Linkage is how much of the work '
     'rides on that belief: the truth score of the linkage page that argues it, or the grey constant until '
     'somebody argues one. Carried truth is the belief&rsquo;s truth on its own page, from -1 to +1, turned around when '
     'the work argues against the belief. They rank by carried truth times linkage, largest either way first. The Media truth score '
     'is their average, with linkage as the weight: how well what the work backs holds up, which is not its Quality.'),
    ('work-quality', 'Quality Arguments',
     'Craft only: is the work accurate in its checkable facts, well reasoned, well made, built on primary sources? Reasons '
     'here are about the work itself, never about whether the beliefs it backs are true; that is argued on their pages. '
     'A reason that names a persuasion pattern goes on the disagree side.'),
    ('work-influence', 'Influence Arguments',
     'Did the work change what people think, say or do: is it cited, did people say it changed their minds, does a law or '
     'ruling trace to it? Reasons here are about effect, never about quality; a bad book can be influential. How many '
     'people it reached is a separate question: a large audience that already agreed is not influence.'),
    ('work-strongest', 'The Strongest Case Against What It Carries',
     'For each belief this work backs, the reason on the other side with the highest Total score, taken from that belief&rsquo;s own page, '
     'not written here. Whether the work answers it is for a reader to check; if it leaves it out, that is a One-sided '
     'reason to disagree under Quality Arguments.'),
    ('work-patterns', 'Persuasion Patterns',
     'How a work can carry a claim past a reader&rsquo;s guard. Naming a pattern is a reason like any other: it goes in a '
     'table on the page, draws replies, and changes nothing until it outscores them. There is no automatic penalty for an '
     'accusation.'),
    ('work-gains', 'Who Gains if the Audience Believes It',
     'Each belief a work backs serves somebody. Listing them is not an accusation; it is how a reader checks whether a '
     'claim is carried because it is true or because it pays. The interests are read from each belief&rsquo;s own page, '
     'for the side the work takes, and validity is argued on each interest&rsquo;s page.'),
    ('work-criteria', 'Is It a Great Work? Evidence and Objective Criteria',
     'The findings and agreed measurements the Quality Arguments can cite instead of restating. Shown, not counted: the '
     'quality score is the Quality Arguments alone, and a finding here moves it only through a reason that cites it.'),
    ('work-predictions', 'Predictions the Work Made',
     'What the work said would happen, and how it turned out. Shown, not counted: a prediction that failed is a reason to '
     'disagree under Quality Arguments, where it is scored.'),
    ('work-assumptions', 'Hidden Assumptions and Bias Risks',
     'What has to be true for the quality and influence to hold, and the habits of thought that could be inflating or '
     'deflating them. Each is a claim with its own page, scored like any other.'),
]
# A group page (g/<key>.html) keeps one line under each section and links that section's account here.
GROUP_PARTS = [
    ('group-interests', 'Interests and Motivations',
     'Each interest is a page of its own, written as who wants what. Three numbers sit under it. '
     '<strong>Validity</strong> is the interest page&rsquo;s truth score: whether the interest should be honored, held to the '
     'mirror test (would the group accept the same interest honored for its opponents, and what happens if everyone pursues it?). '
     'Who holds the interest, how many of them there are and how much power they have never count. <strong>Drives</strong> is the '
     'truth score of the claim, linked under the interest, that it motivates this group more than it motivates the group it is '
     'compared with. The findings that show it are filed beneath that claim, each typed by the kind of source it rests on, '
     'and the strongest objection a second reader could find is filed against it; argue either there. <strong>Interest '
     'score</strong> is Validity x Drives, and the interests are ranked by it, the more basic core interest first '
     'where two tie. The core interest is the one underneath, which nearly every group shares: physical survival, safety, '
     'belonging, esteem, or growth and purpose (the rungs of Maslow&rsquo;s ladder), left off where the value the interest '
     'serves already says it. A button above the table re-ranks it by Drives or by Validity, and is offered only where it '
     'would change the order. An interest nobody has argued reads 0.50 '
     'for Validity, and a tie nothing stands behind reads 0.50 for Drives. A claim can be true and still not show that the '
     'interest motivates the group: it may be about how other people see the group, about something other than the interest, or a '
     'comparison of the group with itself, or true by the way its people were picked (voters who backed a repeal favor it). Three readers judge every tie for that, and where two of them find it does not '
     'bear on the interest, the claim is shown as the tie offered, with a reader&rsquo;s reason, and Drives and the Interest '
     'score read <em>not shown</em>, so the interest is listed last. A share of the group and a measured gap are typed '
     'from a source and shown only with it, with the question the source asked in quotation marks, or, where only a '
     'name for what it measured was recorded, that name as the measure. Where both figures count the same answer, the answer '
     'is said once, before them.'),
    ('group-likely', 'Likely Interests, If Things Change',
     'Interests the group does not press today but would under a named scenario, each with the scenario, the reasoning from '
     'what it wants now (typed by the researcher and marked so), and the observation that would show it. Scored the same '
     'way as the interests above.'),
    ('group-shared', 'Shared Interests',
     'Interests the group holds at about the rate the comparison group does, so they are not what sets it apart. They are where '
     'a compromise with other groups can start. Here Drives is the truth score of the claim that the group and the '
     'comparison group hold the interest about equally.'),
    ('group-conflicts', 'Interests by Conflict',
     'Groups mostly share the same core interests. A conflict is where groups distrust or dislike each other enough that the '
     'question becomes whose interests get met at whose cost. Each interest names the one conflict it is most at stake in, and '
     'the line under a conflict names the other groups with interests filed in it. The Conflicts list gathers every '
     'group&rsquo;s interests in each conflict, so they can be read beside each other. No interest is marked as opposed to '
     'another: the tables record which conflict an interest is in, not which interests cannot both be met. An interest is marked where '
     'it follows a scenario, where it is shared, and where its tie does not show it.'),
    ('group-stories', 'Stories They Tell',
     'Accounts of what went wrong or how the world works that the group widely tells, attributed to it, with what shows that '
     'it holds them and, where a source shows it, who mostly does not. A story is not endorsed by being listed.'),
    ('group-premises', 'Arguments That Carry Weight With Them',
     'Kinds of argument that carry weight with the group: an appeal to scripture, to founders&rsquo; intent, to lived '
     'experience, to market outcomes, to peer-reviewed data. Where a source shows who weighs one less, the page names them. '
     'Knowing them says which reasons can reach the group.'),
    ('group-conclusions', 'Conclusions Others Do Not Share',
     'Conclusions where the group leans one way and the comparison group the other, with the readings that show the gap. What '
     'more of the group accepts than rejects is on the left, and what more of it rejects than accepts is on the right.'),
    ('group-record', 'What They Did',
     'Votes, spending, ballot measures, lawsuits and decisions, each beside the interests it fits and the interests it cuts against. '
     'A record that cuts against an interest is a reason to doubt the interest motivates the group, and belongs on the page of its tie.'),
    ('group-splits', 'Divisions Inside the Group',
     'Documented divisions a reader should know before treating the group as one bloc. Under this heading and the four '
     'before it, an entry that readers of the page found filed in the wrong place (a story the group is not shown to '
     'tell, a division that is about people outside the group) is kept, listed last, and followed by the reason.'),
]
# a war of ideas (wars.py): one template for every war, so its account is one part
WAR_PAGE = [
    'A war of ideas is over one belief or claim. Its title is that belief and opens its page; the line under it gives the '
    'war&rsquo;s number, the day it started and, when it has one, its last day.',
    '<strong>Score at the start</strong> is the Score the page had on the day the war started, and it never changes. '
    '<strong>Score</strong> is the page&rsquo;s Score now; on a war that has ended it reads <strong>Score at the end</strong>, the '
    'Score the page had on the war&rsquo;s last day, written down once that day was over. <strong>Change</strong> is the second '
    'less the first, both at the two decimals a page shows, and less any <strong>Rule change</strong>: how far a change in the way Scores '
    'are counted moved the page&rsquo;s Score while the war ran, with nobody having filed anything '
    '(<a href="method.html#recounts">how that is found</a>). The line is there only on a war that has met one.',
    'A war outlives the page it began on. When that page is folded into another that says the same, the war&rsquo;s title is the other '
    'one, and when it is gone the title is the last part of its address. A war still running then has no Score to compare, and one that '
    'was over keeps its numbers.',
    f'<strong>Player strength</strong> is what a game gives a player who has taken a side. Both sides start with {WARS.BASE:,}. The side '
    'for the belief gains one point for every hundredth of a point that Change is above 0 and loses one for every '
    f'hundredth it is below; the side against it gets the opposite; neither goes below {WARS.FLOOR}. So a belief that was already well '
    'argued gives no head start: only what has changed since the war began counts.',
    '<strong>Added Since the War Began</strong> lists what was filed on the belief&rsquo;s page, or on a page beneath it, while the war '
    'ran, with who filed it and what it counts for on the page it was filed on. Each stands on the side of the war it was filed for: a '
    'reason to disagree with a reason to agree is against the belief, and an entry on a page that reasons on both sides rest on, such as an '
    'interest they all serve, is on both. What was filed on the belief itself comes first, because that is what its Score adds up, then '
    'what was filed a step beneath it and so on, the heaviest first at each step.',
    'The side an entry was filed for is not always the way it moved the Score. Once a result is recorded, the part of the question it '
    'settles counts everything filed, on either side, for the side it came out on (<a href="method.html#outcome">how</a>), and an objection '
    'to a reason that has already lost its own argument helps the side that reason is on. The belief&rsquo;s own Score History says what '
    'moved its Score, day by day. It counts every day by the rule in use now. A war does not: where that rule changed while it ran, what had '
    'been filed before the change stays as it was counted then, so the two can differ.',
    'A war is fought on the belief&rsquo;s own page. A strength moves only with what is filed there or on a page beneath it, such as a '
    'reason, a finding or a prediction added, a source named for one already there, or one taken off. What is added can be answered and argued down like anything else on the page. <strong>This war as '
    'data</strong> is the file a game reads, and <a href="api.html">API</a> explains it. No score reads a war.',
]
# the two parts every page in OTHER_TITLES can carry after its arguments, said once here rather than on each page
CHECK_TABLE = ('<strong>Check table.</strong> The page&rsquo;s questions in order, each answered from the pages above it; '
               'the line under it says which answers an author typed, and a question nothing answers yet is not listed. <strong>Hidden assumptions and bias risks</strong>, '
               'where a page has them: what has to be true for the answer to hold, and the habits of thought that could '
               'push it either way. Each is a claim with its own page, scored like any other.')


def label_table(patterns, note):
    """The words a kind of page sets over its reasons and what each says, for on the left and against on the right."""
    says = meanings(note); cell = lambda w: f'<strong>{html.escape(w, quote=False)}</strong>: {html.escape(says[w], quote=False)}' if w else ''
    return ['The words in small capitals over a reason say what kind of reason it is. A Reason Outline sets them with <code>Pattern:</code>, in '
            'these words or others, and no score reads them.',
            '<table class="plain"><thead><tr><th>Reasons to agree</th><th>Reasons to disagree</th></tr></thead><tbody>'
            + ''.join('<tr>' + ''.join(f'<td class="t" data-l="Reasons to {w}">{cell(x)}</td>' for w, x in zip(('agree', 'disagree'), pair)) + '</tr>'
                      for pair in zip_longest(*patterns)) + '</tbody></table>']


def exact_for(kind):
    "The method page's account of the rule a kind of page is scored by, as (words, site-relative target)."
    if kind == 'uniqueness' and UNIQ_COUNTS: return ('How a uniqueness is counted', 'method.html#uniqueness-counted')
    return EXACT_FOR.get(kind, FORMULA)


def other_pages():
    out = []
    for k, title in OTHER_TITLES.items():
        K = KINDS[k]
        paras = [f'<strong>{html.escape(K["section"], quote=False)}.</strong> {html.escape(K["blurb"], quote=False)}', *(label_table(K['patterns'], K['pattern_note']) if K.get('patterns') else ()), CHECK_TABLE] + OTHER_MORE.get(k, [])
        out.append((f'{k}-page', title, paras, exact_for(k)))
    work = ['Three questions are kept apart. Is it well made? That is its Quality, argued on the page with reasons about the work itself. Is what '
            'it backs true? That is argued on the belief pages that cite it, and the page only reads their scores. Did it change anything? '
            'That is its Influence, argued on the page with reasons about its effect. What each yardstick for a best work means, and how it is '
            'worked out: <a href="lists.html#works">Best books, studies and reports</a>.']
    for a, t, text in WORK_PARTS:
        work += [f'<h3 class="sub" id="{a}">{t}</h3>', text]
        if a in ('work-quality', 'work-influence'):
            n_ = '' if a == 'work-quality' else '2'; work += label_table(KINDS['media']['patterns' + n_], KINDS['media']['pattern_note' + n_])
    out.append(('work-page', 'A page for a book, study or other work', work, exact_for('media')))
    group = []
    for a, t, text in GROUP_PARTS:
        group += [f'<h3 class="sub" id="{a}">{t}</h3>', text]
    out.append(('group-page', 'A page for a group of people', group, FORMULA))
    out.append(('war-page', 'A page for a war of ideas', WAR_PAGE, ('How a war of ideas is counted', 'method.html#wars')))
    return out


ANCHORS = {a for a, *_ in sections()}


def render(c, root_head, foot, min_voters=3, signin=False):
    """The whole page. `root_head` and `foot` are render_site's, so the page wears the site's head and footer."""
    S = sections(min_voters, signin)
    o = [root_head('How to read a belief page', [('Home', 'index.html'), ('How to read a belief page', '')], main_class='index')]
    o.append('<p class="kind">Idea Stock Exchange</p><h1>How to read a belief page</h1>')
    o.append('<p class="lede">Every belief and claim page follows the same order; a section with nothing in it is left out, '
             'and a few appear on belief pages only. The page keeps one caption line under each section, besides its '
             'totals and the inputs it lists as typed; each section&rsquo;s heading links here, to the full account of '
             'what it shows and how to read it. Wherever a section is split for and against, what is for the claim sits '
             'on the left and what is against it on the right, one above the other where the screen is too narrow for '
             'both. The last parts are for the other kinds of page. The exact formulas, with the numbers this version of '
             'the site uses, are on <a href="method.html">Method</a>.</p>')
    o.append('<p class="views">' + ' · '.join(f'<a href="#{a}">{t}</a>' for a, t, _, _ in S) + '</p>')
    # the beliefs the vote part links; a build of other tables may not hold them
    gone = [k for k in ('site-scores-arguments-never-let', 'site-scores-arguments-ask-readers') if k not in c.key.values()]
    for a, t, paras, exact in S:
        for case in gone: paras = [re.sub(rf'<a href="p/{case}\.html">(.*?)</a>', r'\1', p) for p in paras]
        body = ''.join(p if p.startswith(('<table', '<h3')) else f'<p class="blurb say">{p}</p>' for p in paras)
        tail = (f'<p class="blurb say">The exact rule, with the numbers this version uses: <a href="{exact[1]}">{exact[0]}</a>.</p>'
                if exact else '')
        o.append(f'<section id="{a}"><h2><span>{t}</span></h2>{body}{tail}</section>')
    o.append(foot(c))
    return ''.join(o)
