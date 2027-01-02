"""The Score: which rule each kind of debate is scored by.

Every page's heading prints one number, its Score, and a click on it opens the rule that scores the kind of debate the
page holds, worked through with the page's own numbers (the owner's direction, December 2026: "Score, and if you click
on it it can show the appropriate algorithm for this type of debate (different debates will have different
algorithms)"). This file is that choice and nothing else. The rules themselves live where they always did: counting
every reason in tally.py, counting a reason once it is argued in score_reference.py, the most valid interest at stake in
score_reference.py's importance branch.

A kind of debate is a kind of claim from claim_types.py for a belief or a claim, and the page's own kind for a page that
argues a factor of a reason (linkage, importance, uniqueness, equivalence, driver) or an interest. Giving a kind of debate
a rule of its own is a line in DEBATE_RULE (or COUNTED, for a page that argues a factor and counts every reason filed on
it), and, if the rule is new, an entry in SCORE_RULES with a branch in render_site.score_value and render_site.score_here; the heading, the panel, the readout, the method page's table and the
page's JSON all read these tables.

A rule here chooses only which number a page leads with. What a page passes up to the truth score of the pages that use
it as a reason is its truth score, whatever its Score, and a belief or claim's Score also reads the Score of each claim
listed on it (tally.weight), so nothing in this file moves any other number, and no scorer imports it.
"""
import claim_types as CT

# `short` is the one line a page's own Score panel says; `says` is the whole account, once, on the method page.
SCORE_RULES = {
    'count': dict(name='Counting every reason', href='method.html#tally',
                  says='Every reason, finding and prediction filed for or against it counts from the moment it is posted. Each '
                       'weighs how true it has been shown to be plus its own Score, the same sum on its own page, times how far it bears on '
                       'this claim, how much it matters here, and how much of it is a new point. A finding weighs more again, by the strength of its evidence, with no '
                       'ceiling. A reason loses weight only when somebody argues it down. Everything for is added and everything '
                       'against is taken away, so the Score is a signed number with no ceiling or floor: 0 with nothing filed, above 0 '
                       'when more weighs for than against, below 0 when more weighs against. Once something a belief predicted has '
                       'been observed and recorded, what happened takes the settled part of everything filed, and the reasons count '
                       'for the part of the question it leaves open.',
                  short='Every reason, finding and prediction filed for or against it counts from the moment it is posted, and is argued down '
                        'from there. Reasons worded nearly alike share the worth of one.',
                  formula='Score = weight for − weight against, each the sum of (Truth + Argument score) × Linkage × Importance × Uniqueness'),
    'argued': dict(name='Counting a reason once it is argued', href='method.html#formula',
                   says='Each reason adds two times its truth minus one, times how much work is behind it and how far it bears, '
                        'matters and is new, so a reason nobody has argued adds nothing. The score sits where it starts until '
                        'somebody argues it up or down.',
                   short='A reason nobody has argued adds nothing, so the Score sits where it starts until somebody argues it up or down.',
                   formula='Score = (reasons to agree + w × start) ÷ (reasons to agree + reasons to disagree + w)'),
    'linkage': dict(name='Counting every reason on a linkage', href='method.html#linkage-counted',
                    says='Listing a reason under a claim counts as one reason, not yet argued, that it bears on the claim. Every reason '
                         'filed on the linkage page for or against that counts beside it from the moment it is posted, and weighs what a '
                         'reason weighs in any Score. So a linkage nobody has questioned reads 100%, one objection nobody has answered '
                         'halves it, and a reason filed for the link raises it again. A reason loses weight only when somebody argues it down. '
                         'Where the reason needs a helping argument to bear on the claim, the linkage reads no higher than the weakest one holds up.',
                    short='Being listed counts as one reason for the link, every reason filed here counts beside it from the moment it is posted, and the linkage is no more than its weakest necessary helping argument allows.',
                    formula='Score = (weight for + listing × start) ÷ (weight for + weight against + listing), and no more than the weakest '
                            'necessary helping argument'),
    'importance': dict(name='The most valid interest at stake', href='method.html#importance-page',
                       says='Each interest the reason speaks to scores how valid the interest is, argued on its own page, times how far the '
                            'reason bears on it. The Score is the largest of those, not their sum: one interest that matters makes a reason '
                            'important, and five it barely touches do not.',
                       short='The Score is the Validity × Linkage of the one interest that comes out highest, not the sum over all of them.',
                       formula='Score = the largest Validity × Linkage among the interests listed'),
    'weighed': dict(name='Counting every reason on an importance', href='method.html#importance-counted',
                    says='It starts at what the most valid interest at stake gives: how valid that interest is, argued on its own page, times '
                         'how far the reason bears on it, or 50% with no interest listed. Being listed counts as one reason, not yet argued, that '
                         'this start is right. Every reason filed on the importance page that it matters more or less counts beside that from the '
                         'moment it is posted, and weighs what a reason weighs in any Score. So from a start of 50%, one reason that it goes to the heart of the '
                         'question brings it to 75%, and one that it is a side issue to 25%. A reason loses weight only when somebody argues it down.',
                    short='It starts at what the most valid interest at stake gives, or 50% with none, and every reason filed here that it matters more or less counts from the moment it is posted.',
                    formula='Score = (weight for + listing × start) ÷ (weight for + weight against + listing), where start is the largest '
                            'Validity × Linkage among the interests listed'),
    'uniqueness': dict(name='Counting every reason on a uniqueness', href='method.html#uniqueness-counted',
                       says='Listing a reason counts as one reason, not yet argued, that it is a new point. Every reason filed on the uniqueness '
                            'page that it is or is not counts beside that from the moment it is posted, and weighs what a reason weighs in any Score. So a '
                            'uniqueness nobody has questioned reads 100%, and one reason, not yet answered, that it repeats another halves it. A '
                            'reason loses weight only when somebody argues it down. Where its wording is nearly that of other reasons beside it, it reads '
                            'no more than an equal share of one reason until somebody files a reason that it is a new point.',
                       short='Being listed counts as one reason that it is a new point, and every reason filed here counts beside it from the moment it is posted.',
                       formula='Score = (weight for + listing × start) ÷ (weight for + weight against + listing)'),
}

# Every kind of claim (claim_types.KINDS) and every kind of page that argues a factor of a reason, with the rule that
# scores it. A page that argues a factor is scored by its line in COUNTED where every reason filed on it counts from the day
# it is posted: which kinds do is tally.FROM_THE_DAY, and which pages of those kinds is Corpus.from_the_day.
DEBATE_RULE = {'empirical': 'count', 'causal': 'count', 'predictive': 'count', 'comparative': 'count',
               'definitional': 'count', 'value': 'count', 'policy': 'count', 'legal': 'count',
               'linkage': 'argued', 'uniqueness': 'argued', 'equivalence': 'argued', 'driver': 'argued',
               'interest': 'argued', 'importance': 'importance'}
COUNTED = {'linkage': 'linkage', 'importance': 'weighed', 'uniqueness': 'uniqueness'}
# The question each factor page asks, in a reader's words. claim_types words them for whoever fills in a template, so
# they speak of rows there; a reader on the page meets a reason.
FACTOR_DEBATES = {
    'linkage': dict(name='Linkage', asks='Does the reason bear on the claim it is filed under?',
                    settles='Whether the step from the reason to the claim holds: a route from one to the other, the right scope, no '
                            'missing step, the right side. Never whether either one is true; each has its own page for that.'),
    'importance': dict(name='Importance', asks='How much does the reason matter here?',
                       settles='The interests it bears on: how valid each interest is, argued on the interest&apos;s own page, and how far the '
                               'reason bears on it. The reasons filed here that it matters more or less are argued beside them.'),
    'uniqueness': dict(name='Uniqueness', asks='Is the reason a new point?',
                       settles='Whether it rests on the same evidence, the same cause or the same route to the conclusion as another '
                               'reason on the same page.'),
    'equivalence': dict(name='Equivalence', asks='Do the two wordings say the same thing?',
                        settles='Whether the two claims are true in exactly the same cases, argued without asking whether either one is true.'),
    'driver': dict(name='Driver', asks='Is this interest really why the side holds its position?',
                   settles='What the side does, and what predicts that it holds the position, never whether the interest deserves to be honored.'),
}


def debate(kid):
    """A kind of debate in a reader's words: its name, its question, what settles it, and the address of the page that
    lists what that kind has to show ('' where there is none)."""
    d = FACTOR_DEBATES.get(kid) or CT.BY_ID[kid]
    return dict(id=kid, name=d['name'], asks=d['asks'], settles=d['settles'], href=f'types.html#{kid}' if kid in CT.BY_ID else '')


def rule_for(kid, from_the_day=()):
    """The rule a kind of debate is scored by, as its SCORE_RULES entry with its id. `from_the_day` is the kinds of page that
    count every reason filed on them from the day it is posted."""
    rid = COUNTED[kid] if kid in from_the_day else DEBATE_RULE[kid]
    return dict(SCORE_RULES[rid], id=rid)


def rules(from_the_day):
    """Every rule in use, in order."""
    used = {rule_for(kid, from_the_day)['id'] for kid in kinds()}
    return [r for rid, r in SCORE_RULES.items() if rid in used]


def kinds():
    """Every kind of debate: the kinds of claim in claim_types' order, then the pages that argue a factor or an interest."""
    return list(CT.CLAIMS) + [k for k in DEBATE_RULE if k not in CT.CLAIMS]
