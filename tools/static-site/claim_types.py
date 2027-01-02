"""What each kind of claim has to show.

Every claim on this site answers one of a few questions, and each kind of claim fails in its own fixed set of ways.
A causal claim fails when nothing links the cause to the effect, when the effect would have happened anyway, when a
third thing caused both, or when the effect moved somewhere the measure does not look. A value claim fails
differently: it names an interest nobody has, or an interest that should not be honoured. This file lists the kinds and, for
each, the questions a page of that kind has to answer. Each question is answered by a claim of a known kind, filed
in a known place, so the list is the page's template, and the template recurses: a causal claim's route from cause
to effect is a chain of smaller causal claims, whether its effect is good is a value claim, and every value claim
rests on what people want, argued on the pages of those interests.

Two kinds end the recursion. An empirical claim touches the world through what it cites: evidence.py sets where its
page starts. An interest touches people through the mirror test on its own page. A chain of claims that reaches
neither reads 0.50 forever, which score_reference.py already enforces; this file makes the chain visible.

Three questions are kept apart on purpose, because one sentence can pass one and fail another. Is it true? That is
the claim's own page. Is what it describes good, and for whom? That is a value claim, argued once and inherited by
every claim that produces the same outcome. How much does it matter here, and for what? That is the importance page
of the row it sits on, the most valid interest it bears on, Validity x Linkage. A claim can be true, bad and trivial at
once, and a page that mixes the three counts a cost as evidence that a cause does not work.

Nothing here scores. A claim's kind says which questions its page is held to; no scorer reads it, and
test_claim_types.py fails if one imports this file. A page's kind is known, in this order: the Type typed on a
component row that uses it (Normative is narrowed by wording to policy, definitional or value); how it is used (a
prediction row is predictive, an evidence row empirical, a law row legal); otherwise its wording, by the short
published phrase list in RULES, which says which words it read so a reader can see why, the way fallacy.py does. A
wording that reads as two kinds at once is usually two claims, which Rule 3 already forbids.

    python3 claim_types.py content/      count each kind in the tables and print a few of each
    python3 claim_types.py --write       write the templates under templates/ from this file
    python3 claim_types.py --check       exit non-zero if a template differs from what this file writes
"""
import html, io, os, re, sys
from collections import namedtuple
import address as ADDRESS
import tally as TALLY

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'templates')
SITE = ADDRESS.SITE
SOURCE = 'https://github.com/myklob/ideastockexchange/blob/master/templates/'
# The date the templates' wording was last revised. Change it with the wording, never on a routine regeneration, so a
# --check stays quiet until the text itself changes.
DATE = '2026-12-25'

# One question a page of a kind has to answer.
#   ask    the question, in plain words
#   slot   the claim that answers it, with [brackets] for what the author fills in
#   kind   the kind of that claim, which is the template its own page follows ('' for a cell, not a claim)
#   files  where the answer goes (a key of WHERE)
#   post   the kind of post in vocab.py that files it ('' where none exists yet)
#   why    what goes wrong when nobody asks it
Q = namedtuple('Q', 'id ask slot kind files post why')

WHERE = {
    'component': 'Logical Anatomy, as a load-bearing component',
    'agree': 'Reasons to agree, on this page',
    'disagree': 'Reasons to disagree, on this page',
    'evidence': 'Is it verified? on a claim page, the Evidence Ledger on a belief page',
    'prediction': 'Testable Predictions, on this page',
    'criterion': 'Objective Criteria, on this page',
    'definition': 'Definitions, on this page',
    'deadline': 'the deadline cell of the prediction row, stated once',
    'outcome': 'a finding on the prediction&apos;s own page',
    'interests': 'Interests, Not Positions, on this page',
    'values': 'Core Values Conflict, on this page',
    'upstream': 'General to Specific: a broader belief, upstream',
    'downstream': 'General to Specific: a narrower belief, downstream',
    'cba': 'Cost-Benefit Analysis',
    'timing': 'Short vs. Long-Term',
    'obstacle': 'Obstacles to resolution',
    'law': 'Legal Framework',
    'linkage': 'the row&apos;s linkage page',
    'importance': 'the row&apos;s importance page',
    'uniqueness': 'the row&apos;s uniqueness page',
    'equivalence': 'an equivalence page for the two wordings',
    'interest': 'the interest&apos;s own page',
    'bearing': 'the page that argues how far the row bears on the interest',
    'finding': 'the cited finding&apos;s own page',
    'helping': 'Necessary Helping Arguments, on this page',
    'own': 'its own page',
}

# What a page of each kind moves when it is argued: a claim moves the truth score of every page that reads it; a
# factor page moves one factor of one row.
MOVES = {'truth': 'the truth score of every page that reads it', 'link': 'the Linkage of one row',
         'imp': 'the Importance of one row', 'uniq': 'the Uniqueness of one row',
         'interest': 'the Importance of every row that bears on the interest'}

# Asked of every claim once it is a row on another page. The answers live on the row's own factor pages, which is why
# the same claim can matter a great deal under one belief and not at all under another.
AS_A_ROW = [
    Q('bears', 'Does it bear on the claim it is filed under?', 'If [this claim] were true, it would [strengthen / weaken] [the claim above]',
      'linkage', 'linkage', 'link.relevant',
      'A true claim that does not bear on the conclusion moves nothing, and a claim filed under the wrong question moves the wrong number.'),
    Q('matters', 'How much does it matter there, and for what?', '[This claim] bears on [what a group of people wants]',
      'importance', 'importance', 'imp.interest',
      'Importance is the most valid interest the row bears on. This is where "important for trust in government" or "important for '
      'progress" is said, each as an interest someone has.'),
    Q('new', 'Is it a new point there?', '[This claim] says something [the other row] does not',
      'uniqueness', 'uniqueness', 'uniq.duplicate',
      'A point made three ways should count about once.'),
]

KIND_FIELDS = ('id', 'name', 'asks', 'says', 'forms', 'settles', 'ends', 'schemes', 'example', 'template', 'moves', 'truth', 'beyond', 'beyond_title')

KINDS = [
    # -------------------------------------------------------------------------------------------- empirical
    dict(id='empirical', name='Empirical', asks='Is it so?',
         says='Something is, or was, the case: an event happened, a quantity has a size, a trend ran one way, a person said certain words.',
         forms=['[Something that can be observed] is (or was) [so]', '[Quantity] was [amount] in [place, period]',
                '[Person] said [words] on [date]'],
         settles='An observation or a record from a named source that someone else can check. The kind of source sets where the '
                 'page starts; replications move it from there.',
         ends=['evidence'], schemes=['position-to-know', 'expert-opinion', 'sign', 'example'],
         example='78-members-117th-congress', template='claim-empirical-template.html', moves='truth',
         truth=[
             Q('source', 'Who observed or recorded it, and where?', '[Producer] reported [finding] in [work, year]', 'empirical',
               'evidence', 'evidence.statistics',
               'A claim no source stands behind starts at 0.50 and stays there, however often it is repeated.'),
             Q('measure', 'Does what was counted match the words of the claim?', '[The measure] counts [something other than the claim names]',
               'empirical', 'disagree', 'challenge.proxy',
               'The commonest way a true number ends up supporting a false sentence.'),
             Q('sample', 'Do the cases counted stand for all the cases the claim covers?', '[The study] counted only [subset]',
               'empirical', 'disagree', 'challenge.unrepresentative',
               'A claim about everyone needs more than the cases that were easy to count.'),
             Q('again', 'Has anyone else found the same?', '[Second producer] found [the same / a different] result in [year]',
               'empirical', 'evidence', 'evidence.replication',
               'Replication is what lifts a finding above the start its kind of source gives it, and a failure to replicate is what lowers it.'),
             Q('quoted', 'Is the figure what the source says?', '[Source] gives [figure], not [figure claimed]', 'empirical',
               'disagree', 'challenge.misquoted', 'Numbers drift as they are retold.'),
             Q('current', 'Is it still so?', '[Finding] predates [the change that matters]', 'empirical', 'disagree',
               'challenge.outdated', 'A true figure from before the rules changed can be false of today.'),
             Q('stake', 'Does the source gain from the answer?', '[Producer] [is paid by / gains from] [interested party]', 'empirical',
               'disagree', 'challenge.funding',
               'A stake does not make a finding false. It is a reason to want a second source.'),
             Q('terms', 'What does each word that matters mean here?', '[Term] means [what would be counted] here', 'definitional',
               'definition', 'meaning.definition',
               'Two sides can agree on every number and still disagree, because they are counting different things under one word.'),
         ], beyond=[], beyond_title=''),

    # ---------------------------------------------------------------------------------------------- causal
    dict(id='causal', name='Causal', asks='What does it lead to?',
         says='One thing brings about another: in general, in one past case, or under a change someone could make.',
         forms=['[Doing X] would [raise / lower / produce] [Y]', '[X] causes [Y]', '[Event X] caused [outcome Y]'],
         settles='A route from cause to effect, plus a comparison with what happens without the cause: a control group, a natural '
                 'experiment, or a comparable place or time that did not get it.',
         ends=['evidence'], schemes=['cause-to-effect', 'correlation-to-cause'],
         example='barring-members-congress-president', template='claim-causal-template.html', moves='truth',
         truth=[
             Q('baseline', 'Is Y happening now, and how much of it?', '[Y] happens now at [level]', 'empirical', 'component',
               'meaning.component',
               'A remedy for something that is not happening reduces nothing. For a change someone could make, this comes first.'),
             Q('measure', 'What would show that Y changed, and measured how?', '[Y] is measured by [yardstick]', 'definitional',
               'criterion', 'test.criterion',
               'Without a yardstick agreed before the result is in, each side reads the outcome its own way. The measure is also '
               'what the displacement question below tests: a rule can look like a success on a measure that stopped watching.'),
             Q('route', 'By what steps would X change Y?', '[X] changes [Y] by [step]', 'causal', 'component', 'meaning.component',
               'A cause with no route to its effect is a correlation waiting to be explained. Each step is a smaller causal claim '
               'with its own page, which is the first place the template recurses.'),
             Q('together', 'Where X is present, is Y different, across enough cases?', 'Where [X], [Y] is [higher / lower] than where not',
               'empirical', 'evidence', 'evidence.observational', 'With no difference there is nothing for a cause to explain.'),
             Q('compared', 'Would Y have changed anyway without X?', '[A comparable case without X] changed [Y] [as much / less]',
               'comparative', 'evidence', 'evidence.rct',
               'The heart of every causal claim is "compared with what?" A trial, a natural experiment, or a comparable place that '
               'did not get X answers it; a before-and-after alone does not.'),
             Q('third', 'Could something else cause both X and the change in Y?', '[Z] explains the change in [Y]', 'causal',
               'disagree', 'truth.reason-against',
               'The places that adopt a rule are often already different from the places that do not.'),
             Q('direction', 'Could Y be causing X instead?', '[Y] brings about [X]', 'causal', 'disagree', 'truth.reason-against',
               'Two things that move together say nothing about which one pushes.'),
             Q('moves', 'Does X remove Y, or move it somewhere the measure does not look?',
               'Under [X], [Y] moves to [a channel the measure does not cover]', 'causal', 'disagree', 'truth.reason-against',
               'People adapt. A rule that pushes the behaviour out of sight scores as a success on the old measure, so this '
               'question also needs a criterion that watches the new channel and a prediction that says what it will show.'),
             Q('carried', 'Would X be carried out as described?', '[X] would be [enforced / followed] as written', 'predictive',
               'component', 'meaning.component',
               'An unenforced rule is a different cause from the one the claim names. Whether X will be adopted at all is another '
               'question, and it belongs to the policy, not here.'),
             Q('scope', 'Where, and for whom, does it hold?', '[X] changes [Y] only where [condition]', 'causal', 'disagree',
               'truth.exception', 'A cause that works for one group can be stated as if it worked for everyone.'),
         ],
         beyond_title='Is the effect good, how much does it matter, and what else follows?',
         beyond=[
             Q('good', 'Is the change in Y good, and for whom?', '[The change in Y] is good for [group]', 'value', 'upstream',
               'truth.upstream',
               'A causal claim can be true and its effect bad. Whether the effect is good is a value claim, argued once on its own '
               'page and inherited by every claim that produces the same effect.'),
             Q('serves', 'Whose interests does the change serve or harm, and how much does each matter?',
               '[Group] wants [what the change protects or raises]', 'interest', 'interests', 'interest.served',
               'This is "important for specific things": trust in government, transparency, freedom from corruption, progress. '
               'Each enters as an interest someone has, whose validity is argued on the interest&apos;s own page, and how far the change '
               'bears on it is argued on another. Where the claim is used as a reason under another belief, its importance there '
               'is set the same way, on that row&apos;s importance page (question 18 below).'),
             Q('size', 'How big is the change?', '[X] changes [Y] by [amount], between [low] and [high]', 'empirical', 'cba',
               'cba.estimate',
               'A real effect too small to matter is true and unimportant. Size is where the truth question hands over to the '
               'importance question.'),
             Q('when', 'How soon does it start, and how long does it last?', 'Within [period] of [X], [Y] [changes]', 'predictive',
               'timing', 'cba.long-term', 'An effect that fades, or reverses as people adapt, can be true in year one and false in year five.'),
             Q('else', 'What else would X cause?', '[X] would also [change] [Z]', 'causal', 'cba', 'cba.side-effect',
               'Every side effect is a causal claim of its own, with its own truth, its own goodness and its own importance. '
               'This is the second place the template recurses.'),
             Q('decide', 'Should X be done?', '[Who] should [do X]', 'policy', 'downstream', 'truth.downstream',
               'Whether to do X is a policy claim with its own page, and a causal claim about a change is that policy&apos;s remedy '
               'question. Costs and rights argued here count against whether X works, which they do not bear on.'),
         ]),

    # ------------------------------------------------------------------------------------------ predictive
    dict(id='predictive', name='Predictive', asks='What will happen?',
         says='Something observable will happen by a stated date, as a stated source will report it.',
         forms=['[Observable event] will happen by [date], as [source] reports it'],
         settles='Waiting for the deadline, against a test fixed in advance. Until then reasons forecast it; afterwards the outcome '
                 'settles it.',
         ends=['evidence'], schemes=['evidence-to-hypothesis'],
         example='public-trust-congress-five', template='claim-predictive-template.html', moves='truth',
         truth=[
             Q('test', 'What exactly counts as it happening, and who measures it?', '[Event] counts as happening when [source] reports [reading]',
               'definitional', 'criterion', 'test.criterion',
               'A prediction that cannot fail cannot be scored, and one that two sides can read either way will be read both ways.'),
             Q('date', 'By when?', 'By [date]', '', 'deadline', '',
               'Without a date it never comes due. The date goes beside the prediction, not in its sentence.'),
             Q('usual', 'How often does this happen anyway?', '[Event] happens in [share] of comparable periods', 'empirical',
               'disagree', 'challenge.base-rate', 'A prediction of the usual tells nobody anything.'),
             Q('likely', 'What cause or trend makes it likely?', '[Cause or trend] makes [event] likely by [date]', 'causal', 'agree',
               'truth.reason-for', 'A forecast with no reason behind it is a guess, however confident.'),
             Q('apart', 'Would it happen whether or not the belief it tests is true?', '[Event] happens only if [belief] is true',
               'linkage', 'linkage', 'link.diagnostic',
               'Only a prediction the two sides expect differently can move the belief it tests. One that comes true either way tests nothing.'),
             Q('outcome', 'Did it happen?', '[Source] reported [reading] on [date]', 'empirical', 'outcome', 'test.came-true',
               'The one kind of claim the world settles rather than argument.'),
         ], beyond=[], beyond_title=''),

    # ----------------------------------------------------------------------------------------- comparative
    dict(id='comparative', name='Comparative', asks='How does it compare?',
         says='Two cases set side by side: one is like the other in the way that matters, or one ranks above the other on a named measure.',
         forms=['[A] is like [B] in [the respect that matters]', '[A] ranks above [B] on [measure]'],
         settles='Naming the respect, establishing the facts of each case, and measuring both the same way.',
         ends=['evidence'], schemes=['analogy', 'precedent'],
         example='federal-reserve-barred-its', template='claim-comparative-template.html', moves='truth',
         truth=[
             Q('respect', 'In what respect are they compared?', '[A] and [B] are compared on [respect]', 'definitional', 'definition',
               'meaning.definition', 'Two things are alike in some ways and unlike in others; a comparison with no named respect cannot be checked.'),
             Q('other', 'Is the claim true of the other case?', '[B] [did / has] [the property]', 'empirical', 'evidence',
               'evidence.record', 'An analogy borrows its force from what happened in the other case, so that comes first.'),
             Q('alike', 'Are the two alike in the way that matters?', '[A] differs from [B] in [a respect that bears on the outcome]',
               'comparative', 'disagree', 'truth.reason-against',
               'Every two cases differ somewhere. The question is whether they differ where it counts for this conclusion.'),
             Q('third', 'Is there a case just as similar that went the other way?', '[C], as like [A] as [B] is, turned out [the other way]',
               'empirical', 'disagree', 'truth.counterexample', 'One good counterexample outweighs a stack of agreeable ones.'),
             Q('measure', 'Were both cases measured the same way?', '[A] was measured by [method], [B] by [another]', 'empirical',
               'finding', 'challenge.proxy', 'A gap between two numbers can be a gap between two methods.'),
         ], beyond=[], beyond_title=''),

    # ---------------------------------------------------------------------------------------- definitional
    dict(id='definitional', name='Definitional', asks='What counts as what?',
         says='A word means something, or a case belongs to a category.',
         forms=['[Term] means [meaning]', '[Case] counts as [category]'],
         settles='Criteria both sides accept before the case is judged, then a check of the case against each one.',
         ends=['evidence', 'interest'], schemes=['classification', 'definition'],
         example='coda-best-picture-winner', template='claim-definitional-template.html', moves='truth',
         truth=[
             Q('criteria', 'What must something have to count?', '[Category] requires [criterion]', 'definitional', 'definition',
               'meaning.definition', 'Agree the test before looking at the case, or the test gets drawn around the answer.'),
             Q('fits', 'Does the case meet each criterion?', '[Case] [meets / fails] [criterion]', 'empirical', 'agree',
               'truth.reason-for', 'One empirical claim per criterion. The case counts only if it meets every one that is required.'),
             Q('sense', 'Do both sides use the word in the same sense?', '[Term] means [one thing] to one side and [another] to the other',
               'empirical', 'definition', 'meaning.ambiguous',
               'Two sides using one word in two senses can argue forever and both be right.'),
             Q('purpose', 'Does this definition serve the question being argued?', 'Defining [term] as [meaning] serves [the question at hand]',
               'value', 'agree', 'truth.reason-for',
               'A definition is chosen, not found, so choosing one is a value claim: it is good or bad for the question at hand.'),
             Q('edges', 'What falls just inside and just outside?', '[Borderline case] [counts / does not count] as [category]',
               'definitional', 'disagree', 'truth.counterexample', 'Borderline cases show whether the criteria say what their authors meant.'),
         ], beyond=[], beyond_title=''),

    # ----------------------------------------------------------------------------------------------- value
    dict(id='value', name='Value', asks='Is it good, and how much does it matter?',
         says='Something is good or bad, matters more than something else, or is worth what it costs.',
         forms=['[State of affairs] is good for [whom]', '[A] matters more than [B]', '[A] is worth [what it costs]'],
         settles='The interests it serves and the interests it harms, and whether each interest passes the mirror test: would the side accept '
                 'the same interest honoured for its opponents, and what happens if everyone pursues it?',
         ends=['interest'], schemes=['values', 'fairness', 'consequences'],
         example='reducing-conflicts-worth-narrower', template='claim-value-template.html', moves='truth',
         truth=[
             Q('serves', 'Whose interests does it serve?', '[Group] wants [what]', 'interest', 'interests', 'interest.served',
               'Good is always good for someone. Name the people and the interest.'),
             Q('harms', 'Whose interests does it harm?', '[Group] wants [what]', 'interest', 'interests', 'interest.harmed',
               'A value claim that lists only the people it helps has argued half of itself.'),
             Q('delivers', 'Does it actually meet each interest?', '[State of affairs] meets [the interest]', 'causal', 'agree',
               'truth.reason-for',
               'A value claim leans on a causal claim: it is good because it does something for someone, and that is checked like '
               'any other cause.'),
             Q('honoured', 'Should each interest be honoured?', '[The interest] passes [a mirror-test criterion]', 'interest', 'interest',
               'interest.valid',
               'The chain of value claims ends here, in interests whose validity is argued, never in how many hold them or how much '
               'power they have.'),
             Q('ranked', 'Does it give up something ranked higher, and do the two sides rank them differently?',
               '[Value A] ranks above [value B] for [side]', 'value', 'values', 'interest.value',
               'Two sides often agree something is good and disagree about what it is worth giving up for it.'),
             Q('means', 'Is it good in itself, or only for what it leads to?', '[A] is good because it leads to [B]', 'causal',
               'upstream', 'truth.upstream',
               'If only as a means, it is two claims: that it leads to something, which is causal, and that the something is good, '
               'which is a value claim of its own.'),
         ], beyond=[], beyond_title=''),

    # ---------------------------------------------------------------------------------------------- policy
    dict(id='policy', name='Policy', asks='What should be done?',
         says='Someone should do something, or a rule should be adopted.',
         forms=['[Who] should [do what]', '[Rule] should apply to [whom]'],
         settles='What policy debaters call the stock issues: a real problem, a cause the rules already in place will not fix, a '
                 'remedy that works, side effects worth paying for, and no better way to the same end.',
         ends=['evidence', 'interest'], schemes=['practical', 'consequences', 'alternatives'],
         example='senior-executive-branch-officials', template='claim-policy-template.html', moves='truth',
         truth=[
             Q('problem', 'Is there a problem, and how big is it?', '[Harm] happens to [whom] at [level]', 'empirical', 'component',
               'meaning.component', 'No harm, no case for acting.'),
             Q('already', 'Will the problem continue under the rules already in place?', '[Current rule] does not stop [the harm]',
               'causal', 'agree', 'truth.reason-for', 'If what exists already fixes it, a new rule adds cost and nothing else.'),
             Q('remedy', 'Would doing it fix the problem?', '[Doing it] would [reduce] [the harm]', 'causal', 'component',
               'meaning.component',
               'This is a causal claim with its own page. The policy links to it rather than arguing it again; a policy whose '
               'remedy page reads 0.50 is one nobody has shown works.'),
             Q('doable', 'Can it be adopted and carried out?', '[Who] can [adopt and enforce] [it]', 'predictive', 'obstacle',
               'cba.obstacle', 'A good rule that cannot pass, or cannot be enforced once passed, changes nothing.'),
             Q('costs', 'What else would it cause, and is that worth paying?', '[Doing it] would also [cause] [a cost]', 'causal', 'cba',
               'cba.cost', 'Each cost is a causal claim with its own truth and its own importance, weighed exactly as the benefit is.'),
             Q('better', 'Is there a better way to the same end?', '[Alternative] reaches [the goal] at [lower cost]', 'comparative',
               'disagree', 'truth.reason-against', 'A remedy that works can still lose to one that works better.'),
             Q('limits', 'Does it cross a right, a law, or a value ranked higher?', '[Doing it] [restricts] [a right or value]', 'value',
               'disagree', 'truth.reason-against',
               'Rights and rankings belong here, where should is the question. Filed under the causal claim, they count against '
               'whether the remedy works, which they do not bear on.'),
             Q('power', 'Does whoever is named have the power to do it?', '[Who] has the power to [do it] under [law]', 'legal',
               'component', 'source.law', 'A rule nobody has the authority to impose is a wish.'),
         ], beyond=[], beyond_title=''),

    # ----------------------------------------------------------------------------------------------- legal
    dict(id='legal', name='Legal', asks='What does the law say?',
         says='An act is lawful, required or forbidden under a named law in a named place.',
         forms=['[Act] is [lawful / required / forbidden] under [law, jurisdiction]'],
         settles='The text, how courts and agencies have read it, and which jurisdiction governs.',
         ends=['evidence'], schemes=['rule', 'precedent'],
         example='criminal-conflict-interest-statute', template='claim-legal-template.html', moves='truth',
         truth=[
             Q('which', 'Which law governs, where, and as of when?', '[Law] governs [act] in [jurisdiction] as of [date]', 'empirical',
               'law', 'source.law', 'The same act can be lawful in one state and a felony in the next.'),
             Q('text', 'What does the text say?', '[Section] of [law] says [words]', 'empirical', 'evidence', 'evidence.record',
               'A summary of a law is a claim about the law; the text is the record.'),
             Q('read', 'How have courts or agencies read it?', '[Court or agency] read [section] to mean [reading] in [case, year]',
               'empirical', 'evidence', 'evidence.record', 'Binding readings can narrow or widen a text well past its plain words.'),
             Q('fits', 'Does this act fall under its terms?', '[Act] is [a covered act] under [section]', 'definitional', 'agree',
               'truth.reason-for', 'Most legal disputes are about whether a case fits the words, not about what the words are.'),
             Q('exception', 'Is there an exception, or a law that conflicts with it?', '[Exception or other law] [exempts / overrides] [act]',
               'legal', 'disagree', 'truth.exception', 'A rule read without its exceptions says more than the law does.'),
             Q('valid', 'Is the law itself within the power of whoever made it?', "[Law] is within [lawmaker]'s power under [higher law]",
               'legal', 'agree', 'truth.reason-for', 'A statute beyond the power of the body that passed it binds nobody once a court says so.'),
         ],
         beyond_title='What it does not settle',
         beyond=[
             Q('should', 'Should the law say this?', '[Law] should [say / be changed to say] [what]', 'policy', 'downstream',
               'truth.downstream', 'What the law says and what it should say are different claims, and they belong on different pages.'),
         ]),

    # ------------------------------------------------------------------------------- the pages behind a row
    dict(id='linkage', name='Linkage', asks='Does it bear on the claim above it?',
         says='If the row were true, it would move the claim it is filed under.',
         forms=['If [row] were true, it would [strengthen / weaken] [the claim above]'],
         settles='Whether the step from the row to the claim holds: the same subject, the claim as stated, a route, the right scope, no missing step, the right side.',
         ends=['evidence'], schemes=[], example='', template='linkage-evaluation-template.html', moves='link',
         truth=[
             Q('route', 'If the row were true, by what step would it move the claim?', 'If [row], then [claim], by [step]', 'causal',
               'agree', 'link.relevant', 'A relevance nobody can state is a relevance nobody has checked.'),
             Q('subject', 'Is the row about the same subject as the claim?', '[Row] is about [its subject], and [the claim] is about [another]',
               'definitional', 'disagree', 'link.different-subject',
               'Two sentences can sit under one topic and still be about different things, and a reason about one says nothing about the other.'),
             Q('version', 'Does it answer the claim as stated, or a changed version of it?', '[Row] answers [a changed claim], not [the claim as stated]',
               'definitional', 'disagree', 'link.straw-man',
               'A reply to "jokes that poke at a stereotype" does not reach a claim about jokes that mock people.'),
             Q('follows', 'Does the claim follow, or is a step missing?', '[Row] does not show [claim] without [missing step]',
               'causal', 'disagree', 'link.does-not-follow', 'The gap between a true reason and its conclusion is where most bad arguments live.'),
             Q('needs', 'What else has to be true for the row to move the claim?', '[Row] moves [the claim] only if [helping argument]',
               'causal', 'helping', 'link.needs',
               'A step that rests on a claim nobody has said out loud is a step nobody can check. Listed, the claim gets a page of its '
               'own, and the linkage can be no higher than it holds up.'),
             Q('scope', 'Does the row cover the cases the claim is about?', '[Row] holds only for [cases]', 'definitional', 'disagree',
               'link.only-in-some-cases', 'A finding about large hospitals does not settle a claim about all hospitals.'),
             Q('strength', 'Does it support the claim as stated, or only a weaker one?', '[Row] shows [weaker claim], not [claim]',
               'definitional', 'disagree', 'link.weaker-only', 'Evidence for "some" filed under "all" overstates what it shows.'),
             Q('side', 'Does it support the side it is filed on?', '[Row] counts for [the other side] because [reason]', 'value',
               'disagree', 'link.wrong-side', 'An effect one side calls a benefit can be a cost to the claim it is filed under.'),
             Q('other', 'Does something else explain what the row points to?', '[Z] explains [what the row reports]', 'causal',
               'disagree', 'link.other-explanation', 'The drop that also happened where the program never ran was not the program.'),
         ], beyond=[], beyond_title=''),

    dict(id='importance', name='Importance', asks='How much does it matter here?',
         says='A row carries a lot of weight in the claim it is filed under, or little, because of the interests it bears on.',
         forms=['[Row] matters to [the claim above] because it bears on [what a group wants]'],
         settles='The most valid interest the row bears on, Validity x Linkage, where Validity is argued on the interest&apos;s own page and '
                 'Linkage on a linkage page of its own.',
         ends=['interest', 'evidence'], schemes=[], example='', template='importance-evaluation-template.html', moves='imp',
         truth=[
             Q('needs', 'Which interests does the row bear on?', '[Group] wants [what]', 'interest', 'importance', 'imp.interest',
               'Importance on this site is the most valid interest a row bears on, so naming the interests comes first. Trust in '
               'government, transparency, freedom from corruption and progress each enter here as an interest someone has.'),
             Q('honoured', 'Should each interest be honoured?', '[The interest] passes [a mirror-test criterion]', 'interest', 'interest',
               'interest.valid', 'Validity is argued once, on the interest&apos;s own page, and read by every row that bears on the interest.'),
             Q('bears', 'How far does the row bear on each interest?', '[Row] [protects / threatens] [the interest]', 'causal', 'bearing',
               'link.interest-bears', 'The causal half of the pair. The row counts at its largest Validity x Linkage.'),
             Q('size', 'How big is the effect?', '[Row] changes [the interest] by [amount]', 'empirical', 'importance', 'imp.more',
               'An interest that is real and valid can be touched only slightly.'),
             Q('reach', 'How many people does it touch?', '[Row] affects [number] people', 'empirical', 'importance', 'imp.many-people',
               'One person&apos;s interest and a nation&apos;s are both interests, and they are not the same weight.'),
             Q('lasting', 'How long does it last, and can it be undone?', '[Effect] lasts [period] and [can / cannot] be reversed',
               'predictive', 'importance', 'imp.lasting', 'An effect the next legislature can undo weighs less than one nobody can.'),
             Q('central', 'Does it go to the heart of the question, or is it a side issue?', '[Row] decides [the question] if [condition]',
               'value', 'importance', 'imp.central', 'Some rows settle a question; others decorate it.'),
         ], beyond=[], beyond_title=''),

    dict(id='uniqueness', name='Uniqueness', asks='Is it a new point?',
         says='A row adds something the other rows on the page do not already say.',
         forms=['[Row] says something [other row] does not'],
         settles='Whether two rows rest on the same evidence, the same cause or the same route to the conclusion.',
         ends=['evidence'], schemes=[], example='', template='uniqueness-evaluation-template.html', moves='uniq',
         truth=[
             Q('same', 'Does another row make the same point?', '[Row] and [other row] rest on [the same evidence or cause]',
               'comparative', 'disagree', 'uniq.duplicate', 'Counting one point twice is how a long list beats a strong one.'),
             Q('part', 'Does it overlap another row in part?', '[Row] adds [detail] to [other row] but no new reason', 'comparative',
               'disagree', 'uniq.overlap', 'Overlap in part should cost part of the weight, not all of it.'),
             Q('cause', 'Are two rows one cause counted twice?', '[Row] and [other row] are both [one underlying cause]', 'causal',
               'disagree', 'uniq.same-cause', 'Higher rents and longer commutes can be one housing shortage listed twice.'),
             Q('adds', 'What does it add that the other does not?', '[Row] is about [one thing]; [other row] is about [another]',
               'comparative', 'agree', 'uniq.distinct', 'Two rows that sound alike can make different points, and should both count.'),
             Q('wording', 'Are two pages the same claim in other words?', '[Wording A] and [wording B] say the same thing', 'definitional',
               'equivalence', 'uniq.same-claim', 'Two pages for one claim split its reasons in half.'),
         ], beyond=[], beyond_title=''),

    dict(id='interest', name='Interest', asks='Who wants what, and should it be honoured?',
         says='A group of people wants something.',
         forms=['[Group] wants [what]'],
         settles='Two questions that never borrow from each other: whether the interest is really why a side holds its position, '
                 'settled by its record, and whether it should be honoured, settled by the mirror test.',
         ends=['interest'], schemes=[], example='citizens-need-government-decisions', template='interest-validity-debate-template.html',
         moves='interest',
         truth=[
             Q('honoured', 'Should it be honoured?', '[The interest] passes [a mirror-test criterion]', 'value', 'agree', 'interest.valid',
               'Never settled by how many hold it or how much power they have.'),
             Q('real', 'Is it really why the side holds its position?', "[Side]'s record [fits / does not fit] [the interest]",
               'empirical', 'own', '', 'A stated motive is a claim like any other, checked against what the side does.'),
             Q('shared', 'Do both sides share it?', 'Both sides want [what]', 'interest', 'interests', 'interest.shared',
               'An interest both sides hold is where a compromise starts.'),
         ], beyond=[], beyond_title=''),
]

BY_ID = {k['id']: k for k in KINDS}
CLAIMS = ('empirical', 'causal', 'predictive', 'comparative', 'definitional', 'value', 'policy', 'legal')
FACTORS = ('linkage', 'importance', 'uniqueness', 'interest')
# The templates this file writes. The linkage and interest pages already have templates written by hand.
GENERATED = CLAIMS + ('importance', 'uniqueness')


def questions(kid):
    """Every question a page of the kind answers: its own, then those it raises for other pages, then, for a claim,
    the three it answers once it is a row somewhere."""
    k = BY_ID[kid]
    return k['truth'] + k['beyond'] + (AS_A_ROW if kid in CLAIMS else [])


def sub_kinds(kid):
    """The kinds of claim this kind's questions are answered by: the edges of the recursion."""
    return sorted({q.kind for q in questions(kid) if q.kind})


def own_kinds(kid):
    """The same, leaving out the three pages behind a row, which every claim has once it is used as a reason."""
    k = BY_ID[kid]
    return sorted({q.kind for q in k['truth'] + k['beyond'] if q.kind})


def reaches(kid, target):
    """Whether a chain of sub-claims starting at kid can arrive at target."""
    seen, todo = set(), [kid]
    while todo:
        k = todo.pop()
        if k == target: return True
        if k in seen: continue
        seen.add(k); todo.extend(sub_kinds(k))
    return False


# ------------------------------------------------------------------------------------------- reading a page's kind
# kind, what the words mean, the phrases (word-bounded, case-insensitive). Order is the argument: the first rule a
# wording matches decides. A dated forecast is predictive even when it names a cause; a report of what someone said is
# empirical whatever they said; a "should" is a policy or a value before it is anything else; and a law, a definition
# or a value outranks a verb of causing, because "violates the right to" and "counts as" are what such a claim is
# about, while nearly every claim uses some verb.
_PP = (r'(?:\w+ed|made|held|given|taken|kept|paid|set|put|cut|run|built|sold|told|brought|bought|chosen|written|driven|shown|'
       r'done|seen|split|shut|met|led|bound|sent|spent|won|lost|left|found|taught|granted|forbidden|struck|withheld|broken|spoken|'
       r'frozen|stolen|hidden|known|grown|thrown|drawn|sworn|ridden|bitten)')
_MONTH = r'(?:january|february|march|april|may|june|july|august|september|october|november|december)'
RULES = (
    ('empirical', 'reports what someone said, found or believes', '"said ... that", "found that", "told reporters", "believes that"',
     # "states", "claims", "reports", "projects" and "estimates" are left out: as nouns they open a subject ("The seven states that
     # share the river should...", "Claims that apes understand language reflect...")
     (r"\b(?:said|says|saying|wrote|writes|writing|argued|argues|arguing|testified|told|stated|stating|announced|claimed|"
      r"claiming|declared|declares|declaring|warned|warns|warning|reported|found|finds|showed|shows|showing|"
      r"concluded|concludes|predicted|predicts|projected|estimated|believe|believes|believed|expect|expects|"
      r"think|thinks|agree|agrees)(?:\s*,[^,.;]{1,90},\s*|\s+(?:[\w'’,-]+\s+){0,14})that\b",
      # a report whose main verb comes first and drops the "that": "Elon Musk said Starship Flight 15 would be the last"
      r"^[^,;:.]{0,80}?\b(?:said|says|wrote|writes|told\s+(?!to\b)\w+|testified)\b(?!\s+(?:to|nothing|little|much|more|less)\b)")),
    ('predictive', 'says something will happen by a date', '"will ... by 2027", "can win ... in 2026", "before the end of 2030, ... will"',
     (r"\bwill\b[^.;:]{0,140}?\bby\s+the\s+end\s+of\s+(?:her|his|their|its)\s+(?:career|term|tenure|life)\b",
      r"\b(?:will|can|could|might|may)\b[^.;:]{0,140}?\b(?:by|before|in|at|during|through|until|for)\s+(?:the\s+(?:end|start|close|summer|fall|spring|winter)\s+of\s+|the\s+|all\s+of\s+)?(?:" + _MONTH + r"\s+)?(?:19|20)\d\d\b",
      r"\b(?:by|before)\s+(?:the\s+end\s+of\s+)?(?:" + _MONTH + r"\s+)?(?:19|20)\d\d,?\s[^.]*\bwill\b")),
    ('causal', 'says what is expected to follow', '", so ... should restore", "which should widen"',
     (r"(?:,\s*so\b|\bwhich\b)[^.;:]{0,100}?(?P<w>\bshould\s+(?:by\s+now\s+|already\s+|soon\s+)?(?:have\s+(?:arisen|happened|"
      r"appeared|emerged|occurred)|start|begin|restore|widen|narrow|hold\s+down|rise|fall|grow|shrink|increase|decrease|reduce|"
      r"lower|improve|worsen|ease|drop|recover|rebound|continue|remain|stay|return|follow|happen|arrive|lead|boost|slow)\b)",)),
    ('policy', 'says someone should do something', '"should be barred", "should repeal", "should be able to", "need not", "ought to"',
     (r"\b(?:should|ought\s+to)(?:\s*,[^,.;]{1,40},)?\s+(?:not\s+|generally\s+|also\s+|still\s+|now\s+|instead\s+)*(?:be\s+" + _PP + r"\b|(?!be\b|have\b|count\b|not\b)[a-z]+\b)",
      r"\bneeds?\s+not\b|\bneeds?\s+no\s+(?:\w+\s+){0,2}(?:rules?|laws?|regulation|ban|limits?)\b",
      r"\bshould\s+(?:not\s+)?be\s+(?:able\s+to|free\s+to|allowed|required|against\s+the\s+law|illegal|legal|lower|higher|more|less|"
      r"cheaper|smaller|larger|optional|mandatory|universal)\b",
      r"^we\s+(?:must|cannot|can.t|need\s+to|have\s+to)\b")),
    ('legal', 'says what a law allows, requires or forbids', '"unconstitutional", "is lawful", "the statute does not apply", '
     '"violates the act", "Act of 1978", "the court held"',
     (r"\b(?:un)?constitutional\b", r"\b(?:is|are|was|were|be|been)\s+(?:not\s+)?(?:un)?lawful\b",
      r"\b(?:is|are|was|were|be|been)\s+(?:not\s+)?(?:il)?legal\b",
      r"\bstatute\s+(?:does\s+not\s+|doesn.t\s+)?(?:say|says|require|requires|forbid|forbids|appl(?:y|ies)|cover|covers|bar|bars|prohibit|prohibits|allow|allows)\b",
      r"\b(?:violates|violate|would\s+violate|does\s+not\s+violate|breaks)\s+(?:the\s+)?(?:\w+\s+){0,4}(?:law|act|constitution|amendment|statute|treaty|clause)\b",
      r"\b(?:act|code)\s+of\s+(?:19|20)\d\d\b", r"\bunder\s+(?:federal|state|international|current|existing)\s+law\b",
      r"\blegal\s+authority\b", r"\b(?:court|courts)\s+(?:has\s+|have\s+|had\s+)?(?:held|ruled)\b")),
    ('definitional', 'says what a word means or what counts as what', '"counts as", "qualifies as", "is a form of", "classed as", '
     '"is a fair measure of", "is judged by"',
     (r"\bcounts?\s+as\b", r"\bshould\s+count\s+as\b", r"\bqualif(?:y|ies)\s+as\b", r"\b(?:is|are)\s+defined\s+as\b",
      r"\bis\s+a\s+(?:form|kind|type)\s+of\b", r"\bconstitutes?\b",
      r"\b(?:classed|classified|labell?ed|regarded|treated|counted|recogni[sz]ed)\s+as\b",
      r"\b(?:is|are)\s+(?:a|the)\s+(?:fair|right|better|best|good|valid|accurate|reasonable|reliable|proper|poor|bad|useful|weak|"
      r"strong)\s+(?:measure|test|yardstick|definition|standard|guide|proxy|indicator|predictor|gauge|sign|signal)\s+(?:of|to|for)\b",
      r"\bthe\s+right\s+measure\s+of\b", r"\b(?:is|are|be)\s+judged\s+(?:mainly\s+|chiefly\s+|only\s+)?(?:by|on)\b",
      r"\bis\s+measured\s+the\s+same\s+way\b", r"^(?:true|real|genuine)\s+[\w-]+\s+(?:requires|means|is)\b")),
    ('value', 'says something is good, bad, fair, right or worth its cost', '"is worth", "fair", "deserves", "does more harm than good", '
     '"the right call", "the greatest player", "overrated", "property rights", "should not be", "is good for"',
     (r"\bis\s+worth\b", r"\bworth\s+(?:the|its|a|an)\s+(?:cost|price|risk)\b",
      # lower case only past the first word, so a title or a name ("Moral Combat", "Fair Labor Standards Act") does not count
      r"(?-i:\b(?:un)?fair(?:ness|er|est)?\b|\bunjust\b|\b(?:im)?moral(?:ly)?\b|\b(?:un)?ethical(?:ly)?\b|\b(?:il)?legitimate\b)",
      r"^(?:un)?fair\b|^(?:im)?moral(?:ly)?\b|^(?:un)?ethical(?:ly)?\b", r"\bwrong\s+to\b", r"\bmorally\s+wrong\b",
      r"\bdeserv(?:e|es|ed|ing)\b", r"\b(?:a|the|no|any|equal|same)\s+right\s+to\b",
      r"\b(?:human|civil|property|constitutional|individual|equal|voting|natural|basic|fundamental|religious|parental|privacy|"
      r"ordinary)\s+rights\b", r"\brights\s+of\s+(?:other\s+|ordinary\s+)?(?:citizens|people|others|everyone)\b",
      r"\bmatters?\s+(?:more|less)\s+than\b", r"\bmore\s+important\s+than\b", r"\bcounts?\s+for\s+(?:more|less)\b",
      r"\b(?:a|the)\s+mistake\b", r"\b(?:over|under)rated\b", r"\bmore\s+(?:harm|good)\s+than\s+(?:good|harm)\b",
      r"\bthe\s+right\s+(?:policy|call|choice|thing|decision|answer|way|approach|move)\b", r"\b(?:is|are|was|were)\s+right\s+to\b",
      r"\b(?:good|bad|better|worse)\s+(?:for|off|served)\b",
      r"\bthe\s+(?:best|greatest|worst|most\s+(?:important|valuable|influential|overrated|underrated))\s+(?:\w+\s+){0,3}?"
      r"(?:of|in|ever|since|choice|player|musician|band|artist|film|movie|drama|show|book|album|president|team|athlete|candidate)\b",
      r"\bserves?\s+(?:[\w'’-]+\s+){0,7}?(?:interests?|best|well|better|badly|poorly)\b",
      r"\bwastes\s+(?:the|a|an|its|their|his|her|our|money|time|effort)\b|\b(?:is|are|was|were)\s+(?:a\s+)?waste\s+of\b",
      r"\w'?s\s+worth\b", r"\bjustif(?:y|ies|ied)\b", r"\bbelongs?\s+(?:on|in)\b",
      r"\bshould\s+(?:not\s+|generally\s+|also\s+)*be\b", r"\bexists?\s+to\b", r"\bis\s+(?:good|bad|better|worse)\s+for\b")),
    ('causal', 'says one thing changes or brings about another', '"would ...", "If ..., ...", "Under a ban, ...", "reduces", "causes", '
     '"because", "the main reason", "reflects", "makes it harder"',
     (r"\bwould\s+(?!like\b|rather\b)(?:not\s+|still\s+|also\s+|only\s+|likely\s+|probably\s+){0,2}\w+",
      r"^(?:[^,;:.]{1,50},\s+)?(?P<w>if\b)[^,;:.]{3,160},\s*\w", r"^(?P<w>under\s+(?:a|an|the)\b)[^,;:.]{3,120},\s*\w",
      r"(?<!\ba\s)(?<!\ban\s)(?<!\bthe\s)\b(?:cause[sd]?|causing|leads?\s+to|led\s+to|result(?:s|ed)?\s+in|produc(?:e|es|ed)|brings?\s+about|brought\s+about|"
      r"contribut(?:e|es|ed)\s+to|prevent(?:s|ed)?|reduc(?:e|es|ed)|rais(?:e|es|ed)|lower(?:s|ed)|increas(?:e|es|ed)|decreas(?:e|es|ed)|"
      r"boost(?:s|ed)|improv(?:e|es|ed)|worsen(?:s|ed)|undermin(?:e|es|ed)|erod(?:e|es|ed)|remov(?:e|es|ed)|eliminat(?:e|es|ed)|"
      r"deter(?:s|red)?|discourag(?:e|es|ed)|encourag(?:e|es|ed)|impos(?:e|es|ed)|narrow(?:s|ed)|drives|drove|push(?:es|ed)|"
      r"reflects?|reflected|explained\s+by|shaped\s+by|driven\s+by|chang(?:e|es|ed|ing)|prolong(?:s|ed)?|ends?\s+up|hand(?:s|ed)?\s+(?:\w+\s+){0,3}to|"
      r"brings?\s+back|brought\s+back|because|the\s+(?:main\s+|chief\s+|only\s+|real\s+)?reasons?\s+(?:why\s+)?\w+|owes?\s+(?:\w+\s+){0,2}to|"
      r"hold(?:s|ing)?\s+back|held\s+back|weaken(?:s|ed)|do(?:es)?\s+more\s+(?:to|for)|costs?\s+(?:[\w'’-]+\s+){1,4}?more\s+than|"
      r"forc(?:e|es|ed)|stops|stopped|hurts|harm(?:s|ed)|damag(?:e|es|ed)|protect(?:s|ed)|kill(?:s|ed)|destroy(?:s|ed)|"
      r"because\s+of|due\s+to|as\s+a\s+result\s+of|in\s+response\s+to|responsible\s+for)\b",
      r"\bleav(?:e|es)\b[^.;]{0,60}\bin\s+place\b",
      r"\bleav(?:e|es)\s+(?:\w+\s+){0,6}?(?:unsettled|less|more|open|exposed|intact|unchanged|untouched|worse|better)\b",
      r"\b(?:makes?|making|made)\s+(?:(?!is\b|are\b|was\b|were\b|and\b)\w+\s+){1,5}?(?:harder|easier|more|less|worse|better|possible|impossible|"
      r"likely|unlikely|cheaper|costlier|safer|riskier|poorer|richer|healthier|sicker|stronger|weaker|smarter|faster|slower)\b",
      r"\bkeeps?\s+(?:\w+\s+){0,4}?(?:from|out|away|down|low|high)\b")),
    ('predictive', 'says something will happen', '"will" in the opening clause, "is likely to", "is forecast to"',
     (r"^(?:[^,;:.]{1,50},\s+)?(?:(?!\b(?:that|who|whom|which|if|when|whether|what|unless|once|think|thinks|thought|believe|believes|"
      r"expect|expects|hope|hopes|say|says|said|fear|fears|where|how|why)\b)[^,;:.!?]){0,140}?(?P<w>\bwill\s+(?:not\s+)?\w+)",
      r"\b(?:is|are)\s+(?:going|likely|unlikely|forecast|projected|expected|scheduled|due)\s+to\b")),
    ('comparative', 'sets two cases side by side', '"is like", "comparable to", "unlike", "precedent", "just as", "as it did", '
     '"better ... than"',
     (r"\b(?:is|are|was|were)\s+(?:not\s+)?(?:just\s+)?like\b", r"\bcomparable\s+(?:to|with)\b", r"\ba\s+comparable\b", r"\bsimilar\s+to\b", r"\bthe\s+same\s+as\b",
      r"\banalog(?:ous|y)\b", r"\bunlike\b", r"\bprecedent\b", r"\bjust\s+as\b", r"\bas\s+\w+\s+did\b",
      r"\b(?:better|worse)\s+(?:\w+\s+){0,6}?than\b")),
    ('definitional', 'says what a case is', '"A hot dog is a sandwich", "Video games are an art form"',
     (r"^(?=(?:\S+\s+){0,13}\S+$)(?!.*\b(?:than|because|when|if|that|which|who|will|would|should)\b)[^,;:]*?\b(?:is|are)\s+(?:not\s+)?"
      r"(?P<w>(?:an?\s+[\w'’-]+|art\b)(?:\s+[\w'’-]+){0,2})",)),
)
COMPILED = [(kind, what, [re.compile(p, re.I) for p in pats]) for kind, what, _, pats in RULES]
# What a claim only reports does not decide its kind: a quotation is blanked out, and so is the modal of a principle it
# names ("rests on the principle that office should not be usable for private gain" is a claim about statutes). Both
# keep the text's length, so a match still points at the words it was read from.
_QUOTED = re.compile(r'“[^”]*”|"[^"]*"')
_REPORTED = re.compile(r'\b(?:principle|idea|view|belief|notion|claim|argument|premise|maxim|slogan|expectation|rule|assumption)\s+'
                       r'that\b[^.;:]{0,120}?\b(should|ought\s+to|must)\b', re.I)


_ABBREV = re.compile(r'\b([A-Z]|Mr|Mrs|Ms|Dr|St|Jr|Sr|vs|No|Inc|Co|etc|Ltd)\.')


def masked(text):
    t = _ABBREV.sub(lambda m: m.group(1) + ' ', _QUOTED.sub(lambda m: ' ' * len(m.group(0)), text or ''))
    t = re.sub(r'(?<=\d)\.(?=\d)', '_', t)    # a decimal point does not end a clause either
    return _REPORTED.sub(lambda m: m.group(0)[:m.start(1) - m.start(0)] + '~' * len(m.group(1)) + m.group(0)[m.end(1) - m.start(0):], t)
DEFAULT = 'empirical'
DEFAULT_WHY = 'the kind a claim is taken to be when nothing in its wording says otherwise'

# How a row's section says what kind of claim its page is, in the order a page used several ways is read.
USED_AS = (('prediction', 'predictive', 'a prediction'), ('falsify', 'predictive', 'a result that would strengthen or weaken a belief'),
           ('evidence', 'empirical', 'a finding'), ('law', 'legal', 'a law or ruling'), ('definition', 'definitional', 'a definition'),
           ('criterion', 'definitional', 'a yardstick'), ('compromise', 'policy', 'a compromise'),
           ('alternative', 'predictive', 'what a side would do if nothing is agreed'),
           ('cba', 'causal', 'a cost or benefit of acting'), ('short_term', 'causal', 'a short-term effect'),
           ('long_term', 'causal', 'a long-term effect'))
TYPED = {'empirical': 'empirical', 'causal': 'causal', 'definitional': 'definitional', 'legal': 'legal', 'normative': None}
NORMATIVE = ('policy', 'definitional', 'value')


def by_wording(text, among=None):
    """(kind, the words that decided it) by the first rule the wording matches, or (DEFAULT, '') when none does.
    `among` limits the kinds a rule may give (a component typed Normative is a policy, a definition or a value)."""
    text = text or ''
    seen = masked(text)
    for kind, _, pats in COMPILED:
        if among and kind not in among: continue
        for p in pats:
            m = p.search(seen)
            if m:
                g = 'w' if 'w' in p.groupindex else 0
                return kind, re.sub(r'\s+', ' ', text[m.start(g):m.end(g)]).strip()
    return ((among[-1] if among else DEFAULT), '')


def read(text, uses=()):
    """The kind of a claim and how it was read: (kind, how, words), how being 'typed' (words is the Type typed on the
    component row), 'used' (words says what the row is), 'wording' (words are the words that decided it) or
    'default'. `uses` is [(section, typed type or '')] for every row anywhere that reads the page."""
    for sec, typ in uses:
        if sec == 'component' and (typ or '').strip().lower() in TYPED:
            t = typ.strip()
            kind = TYPED[t.lower()]
            if kind: return kind, 'typed', t
            k, w = by_wording(text, NORMATIVE)
            return k, 'typed', t + (f', read as {BY_ID[k]["name"].lower()} from “{w}”' if w else '')
    secs = {s for s, _ in uses}
    for sec, kind, what in USED_AS:
        if sec in secs: return kind, 'used', what
    k, w = by_wording(text)
    return k, ('wording' if w else 'default'), w


def describe(kind, how, words):
    """The reason a page's kind is what it is, in words a reader can check."""
    if how == 'typed': return f'typed where a belief lists it as a premise ({words})'
    if how == 'used': return f'it is used as {words}'
    if how == 'wording': return f'read from its wording (“{words}”)'
    return 'nothing in its wording reads as another kind'


# --------------------------------------------------------------------------------- the worked example (causal)
# The page the owner pointed at, its rows sorted under the questions a causal claim has to answer. Typed by hand, as
# an illustration of the template: it moves nothing, and test_claim_types.py fails if a key here stops being a row
# of that page, so the example cannot quietly describe rows that are gone.
EXAMPLE = dict(
    page='barring-members-congress-president', kind='causal',
    answers={
        'baseline': ['officials-financial-holdings-currently', 'members-regularly-trade-industries', 'disclosure-has-failed-check',
                     'senators-stock-purchases-beat', 'trades-placed-before-legislative', '78-members-117th-congress',
                     '131-federal-judges-heard', 'best-identified-studies-actual', 'congressional-portfolios-underperformed-market',
                     'no-evidence-members-congress', 'study-matching-members-stock', 'study-finds-members-stock',
                     'post-reform-studies-continue', 'study-finds-members-congress'],
        'measure': ['share-recorded-votes-cast', 'how-well-members-congress'],
        'route': ['removing-holding-removes-influence', 'holdings-ban-removes-conflict', 'officials-respond-financial-incentives'],
        'together': [],
        'compared': ['federal-reserve-barred-its', 'federal-reserve-officials-have', 'jurisdiction-adopts-holdings-ban',
                     'qualified-blind-trust-already-removes', 'disclosure-alone-sufficient-when', 'stock-act-2012-made',
                     'courthouse-ethics-transparency-act', 'criminal-conflict-interest-statute'],
        'third': [],
        'direction': [],
        'moves': ['ban-official-leaves-conflict', 'reported-conflicts-migrate-spouse', 'trading-spouse-dependent-child'],
        'carried': ['holdings-ban-can-enacted', 'congress-will-enforce-ban', 'trading-closed-briefing-almost', 'five-years-after-ban'],
        'scope': [],
        'good': ['public-office-usable-private', 'citizens-keep-ordinary-rights', 'reducing-conflicts-worth-narrower'],
        'serves': ['citizens-need-government-decisions', 'investors-need-markets-where', 'voters-need-enough-information',
                   'officials-need-rules-can', 'public-trust-congress-five', 'both-sides-want-officials',
                   'officials-families-need-same', 'country-needs-capable-people', 'some-officeholders-want-keep'],
        'size': ['members-stop-voting-industries', 'officials-stop-placing-trades', 'voters-can-tell-compromised'],
        'when': ['members-divest-move-holdings', 'filing-volume-falls-because', 'conflict-complaints-shift-trading',
                 'rule-becomes-unremarkable-judicial'],
        'else': ['officials-sell-holdings-schedule', 'mid-career-professionals-savings', 'officeholders-lose-income-currently',
                 'officials-get-one-rule', 'share-incoming-members-whose'],
        'decide': ['members-congress-president-barred', 'bar-individual-stocks-sector', 'members-congress-barred-owning',
                   'members-congress-required-place'],
    },
    # What a causal page should not hold, and where each belongs: (row, kind it belongs to, that kind's question, what it
    # is, (how it is filed there, the page)). Each stays on the causal page, as every row does; its linkage page there
    # argues it down, and it is filed again on the page that asks its question.
    elsewhere=[
        ('forced-divestiture-imposes-real', 'policy', 'costs',
         'A cost of the ban, filed as a reason a ban would not reduce the use of office for private gain.',
         ('a cost', 'members-congress-president-barred')),
        ('members-keep-property-rights', 'policy', 'limits',
         'A right the ban restricts, filed as a reason a ban would not reduce the use of office for private gain.',
         ('a reason to disagree', 'members-congress-president-barred')),
    ],
    # Questions asked of one listed row, on that row's linkage page, and answered by no row of the page yet: (the row, its
    # linkage page, what is asked).
    on_linkage={
        'third': ('jurisdiction-adopts-holdings-ban', 'pred-jurisdiction-adopts-holdings-barring-members',
                  'whether a scandal that brings a ban brings other reforms with it, so that the comparison would credit the ban '
                  'for the reform.'),
        'direction': ('jurisdiction-adopts-holdings-ban', 'pred-jurisdiction-adopts-holdings-barring-members',
                      'whether the legislatures that pass bans are the ones where conflicted trading was already falling, so that '
                      'the comparison would credit the ban with a decline that began before it.'),
    },
    # The page's other sections: who argues it and why, where its findings come from, what else is claimed beside it.
    # None of them answers whether the claim is true, and the scorer reads none of them.
    beside=[
        ('Why each side argues it', ['advertised-reason-what-actually', 'advertised-reason-what-actually-2']),
        ('Obstacles to resolution', ['people-who-bound-people', 'opponents-cannot-point-benefit']),
        ('Biases', ['scandal-salience-handful-vivid', 'self-interest-status-quo']),
        ('Works the findings come from', ['ziobrowski-cheng-boyd-ziobrowski', 'insider-conflicted-congress-2021',
                                          'eggers-hainmueller-capitol-losses']),
        ('People on each side', ['senators-jeff-merkley-josh', 'representatives-chip-roy-seth', 'speaker-nancy-pelosi-said']),
        ('Narrower beliefs that would follow', ['senior-executive-branch-officials', 'congressional-staff-access-nonpublic']),
    ],
    # Open on that page: a question with no row, and a sentence that says what a first row would have to claim.
    open={
        'together': 'No study yet compares conflicted votes or trading profits where a holdings ban applies with where it does not. '
                    'The Federal Reserve&apos;s 2022 ban is one place a ban applies, filed under the next question as a sign that a '
                    'ban can work in practice, but no row reports conflicts there before and after it.',
        'scope': 'Nothing yet separates the president, who like members of Congress is not bound by the criminal conflict statute, '
                 'from members of Congress. A row needs a president&apos;s own holdings and trades, as disclosed on the Office of '
                 'Government Ethics forms 278e and 278-T, not the record of members of Congress.',
    },
    split=('holdings-ban-can-enacted',
           'One component joins two claims: that a ban can be enacted, which is the policy&apos;s question, and that it can be '
           'enforced, which is this page&apos;s. As one load-bearing premise, an argument that Congress will never pass a ban would cap '
           'the claim that a ban, once passed, would work.'),
)


def as_json(version=None):
    """The kinds as data, for a program, another site, or an AI assistant building a page of any kind."""
    def q(x): return {'id': x.id, 'ask': x.ask, 'slot': x.slot, 'kind': x.kind, 'files': x.files, 'post': x.post,
                      'why': html.unescape(x.why)}
    out = {'version': version, 'about': html.unescape(__doc__.split('\n\n')[1].replace('\n', ' ')),
           'as_a_row': [q(x) for x in AS_A_ROW],
           'kinds': [{**{f: k[f] for f in KIND_FIELDS if f not in ('truth', 'beyond')}, 'settles': html.unescape(k['settles']), 'says': html.unescape(k['says']),
                      'truth': [q(x) for x in k['truth']], 'beyond': [q(x) for x in k['beyond']], 'claim': k['id'] in CLAIMS,
                      'answered_by': sub_kinds(k['id'])} for k in KINDS],
           'reading': {'order': ['typed', 'used', 'wording', 'default'],
                       'typed': {t: (k or 'narrowed by wording to ' + ', '.join(NORMATIVE)) for t, k in TYPED.items()},
                       'used': [{'section': s, 'kind': k, 'as': w} for s, k, w in USED_AS],
                       'rules': [{'kind': k, 'means': w, 'for_example': html.unescape(e), 'phrases': list(p)} for k, w, e, p in RULES],
                       'default': DEFAULT},
           'example': {k: v for k, v in EXAMPLE.items() if k not in ('elsewhere', 'split', 'open', 'beside', 'on_linkage')}}
    out['example']['beside'] = [{'section': label, 'rows': rows} for label, rows in EXAMPLE['beside']]
    out['example']['elsewhere'] = [{'row': r, 'belongs_to': k, 'question': qid, 'why': html.unescape(w), 'also_filed_as': fa, 'also_on': pg}
                                   for r, k, qid, w, (fa, pg) in EXAMPLE['elsewhere']]
    out['example']['on_linkage'] = {qid: {'row': r, 'linkage_page': lp, 'asks': html.unescape(w)} for qid, (r, lp, w) in EXAMPLE['on_linkage'].items()}
    out['example']['open'] = {k: html.unescape(v) for k, v in EXAMPLE['open'].items()}
    out['example']['split'] = {'row': EXAMPLE['split'][0], 'why': html.unescape(EXAMPLE['split'][1])}
    return out


ENDS = {'evidence': 'what was observed (a finding, whose kind of source sets where its page starts)',
        'interest': 'what people want (an interest, whose validity is argued by the mirror test)'}
BESIDE_LEAD = ('The page&apos;s other sections say who argues the claim and why, where its findings come from, and what else is '
               'claimed beside it. None of them answers whether the claim is true, and no score reads them:')
BEYOND_LEAD = ('None of these moves this page&apos;s truth score. Each is answered on another page, which this one links to, so that a '
               'cost is never counted as evidence that a cause does not work, and a doubt about a cause is never counted as a cost.')


def ends_text(k):
    return ' and '.join(ENDS[e] for e in k['ends'])


def lead_text(kid):
    """What the first table of a kind's questions settles, and for the importance page, which of them the engine reads."""
    k = BY_ID[kid]
    lead = ('A claim page asks this in two halves: Is it logically valid? holds the reasons, and Is it verified? the findings and '
            'predictions. A belief page has Argument Trees and an Evidence Ledger for the same. '
            'These questions move this page&apos;s truth score. An answer that counts against the claim is a reason to disagree, filed '
            'where the last column says; one that counts for it is a row on the agree side or a load-bearing component.' if kid in CLAIMS else
            f'These questions are argued on this page, and what they settle moves one factor of one row: {MOVES[k["moves"]]}.')
    if kid == 'importance':
        lead += (' In the published engine the number starts at the strongest Validity x Linkage among the interests listed (questions 1 to 3), '
                 'and in a Score every reason filed under questions 4 to 7 moves it from the day it is posted. A truth score reads the '
                 'interests alone.' if 'importance' in TALLY.FROM_THE_DAY else
                 ' In the published engine the number is the strongest Validity x Linkage among the interests listed (questions 1 to 3). '
                 'Questions 4 to 7 are argued here and read by nothing yet, so a reason filed under them moves no score until the '
                 'engine reads them.')
    return lead


def example_data(link):
    """The worked example's parts, each row written by link(key), or link(key, words) for a page with no sentence of its
    own to show, so the template (linking to the live site) and the published page (linking beside itself) say the same
    thing: [(question, cell)], [misfiled row], joined row, [beside]."""
    k = BY_ID[EXAMPLE['kind']]
    qs = []
    for x in k['truth'] + k['beyond']:
        rows = EXAMPLE['answers'].get(x.id, [])
        cell = '<br />'.join(link(r) for r in rows)
        if x.id in EXAMPLE['on_linkage']:
            row, page, what = EXAMPLE['on_linkage'][x.id]
            cell += ('<br />' if rows else '') + f'Asked of one row alone so far, on {link(page, "the linkage page")} of {link(row)}: {what}'
        elif x.id in EXAMPLE['open'] or not rows:
            cell += ('<br />' if rows else '') + f'<em>{"Still open" if rows else "Open"}.</em> {EXAMPLE["open"].get(x.id, "No row answers it yet.")}'
        qs.append((x.ask, cell))
    mis = []
    for r, belongs, qid, why, (filed_as, page) in EXAMPLE['elsewhere']:
        ask = next(q.ask for q in BY_ID[belongs]['truth'] if q.id == qid)
        mis.append(f'{link(r)}. {why} It answers the {BY_ID[belongs]["name"].lower()} question &ldquo;{_e(ask)}&rdquo; It stays on this '
                   'page, as every row does, and its linkage page argues that it bears on whether to ban, not on whether a ban works. '
                   f'It is also filed where that question is asked, as {filed_as} on {link(page)}.')
    r, why = EXAMPLE['split']
    beside = [f'{_e(label)}: ' + '; '.join(link(x) for x in rows) for label, rows in EXAMPLE['beside']]
    return qs, mis, f'{link(r)}. {why}', beside


# Said once under the misfiled rows, in the template and on the published page alike.
LINKAGE_NOTE = ('A Linkage counts every reason on its page from the day it is posted, so those linkage arguments, and the two asked on the '
                'jurisdiction prediction above, each lower the Linkage of the row they are about.')

# The opening of the index template and of the published page: one claim, three questions, three pages.
THREE = ('Take &ldquo;Barring members of Congress and the president from owning or trading individual stocks would reduce the use of '
         'public office for private gain.&rdquo; It is a causal claim, and three different things can be asked of it. Is it true? '
         'That is its own page, and only causal questions move it: is the private gain happening, would a ban remove it or move it '
         'into a spouse&apos;s account, would it be enforced. Is less private gain good, and for whom? That is a value claim, argued '
         'once on its own page (&ldquo;Public office should not be usable for private gain&rdquo;) and inherited by every claim '
         'that produces the same effect. How much does it matter, and for what? Trust in government, transparency, freedom from '
         'corruption and progress each enter as an interest someone has, its validity argued on that interest&apos;s own page and how far '
         'the change bears on it argued on another; where the claim is used as a reason under another belief, the same question '
         'is that row&apos;s importance page. A claim can be true, bad and trivial at once. Kept on three pages, none of the three '
         'can stand in for another.')


# ------------------------------------------------------------------------------------------------- the templates
# Written from the lists above, so a template, the published page and the data can never say different things.
# The style follows the hand-written templates beside them: a builder comment, a hidden paragraph of authoring rules,
# inline styles, and links only to pages that exist.
def _e(s):
    """Plain text (a question, a slot, a form) made safe for HTML. The why, settles and says fields are HTML already."""
    return html.escape(s, quote=False)


def _a(word):
    """The word with its article: an empirical, an importance, a uniqueness."""
    return ('an ' if word[:1].lower() in 'aeio' else 'a ') + word


def _bare(t):
    """A claim's words without their closing period, the way the published page links them (render_site.strip_period,
    which imports this module, so the rule is repeated here), so the sentence around a link supplies its own."""
    t = (t or '').strip()
    return t[:-1] if t.endswith('.') and not (len(t) > 1 and t[-2].isupper()) else t


TABLE = '<table border="1" cellpadding="8" cellspacing="0" style="width: 100%; border-collapse: collapse;">'
HEAD_ROW = '<tr style="background-color: #f0f3f6;">'
FONT = '<div style="font-family: \'Segoe UI\', Arial, sans-serif; line-height: 1.6; color: #333;">'


def _kind_link(kid):
    if not kid: return 'a cell, not a claim'
    k = BY_ID[kid]
    return f'<a href="{SOURCE}{k["template"]}">{k["name"]}</a>'


def _q_rows(qs, n0=1):
    out = []
    for i, x in enumerate(qs, n0):
        post = f'<a href="{SITE}vocab.html#{x.post}"><code>{x.post}</code></a>' if x.post else '(a cell of the row)'
        out.append(f'<tr><td style="text-align: center;">{i}</td><td><strong>{_e(x.ask)}</strong><br /><span style="font-size: .85em; color: #666;">{x.why}</span></td>'
                   f'<td>{_e(x.slot)}</td><td>{_kind_link(x.kind)}</td><td>{WHERE[x.files]}<br /><span style="font-size: .85em; color: #666;">{post}</span></td></tr>')
    return out


def _q_table(qs, n0=1):
    return ([TABLE, '<thead>', HEAD_ROW + '<th style="width: 4%;">#</th><th style="width: 34%;">Question, and why it is asked</th>'
             '<th style="width: 24%;">The claim that answers it (fill the brackets)</th><th style="width: 12%;">Its kind</th>'
             '<th style="width: 26%;">Where it goes, and the post that files it</th></tr>', '</thead>', '<tbody>']
            + _q_rows(qs, n0) + ['</tbody>', '</table>'])


def template_html(kid, pages=None):
    """One kind's template. `pages` maps page key to its text, for the worked example; without it the example is left out."""
    k = BY_ID[kid]
    title = f'{k["name"]} Claim Template' if kid in CLAIMS else f'{k["name"]} Evaluation Template'
    q_truth, q_beyond = k['truth'], k['beyond']
    parts = ['Is it true?' if kid in CLAIMS else k['asks']] + ([k['beyond_title']] if q_beyond else []) + (['Once it is used as a reason'] if kid in CLAIMS else [])
    order = ['Breadcrumb', f'Heading: the claim, in the form "{k["forms"][0]}"', 'The kind, what settles it, where its chain ends']
    order += [f'{i}. {p}' for i, p in enumerate(parts, 1)]
    if kid == EXAMPLE['kind']: order.append(f'{len(parts) + 1}. Worked example: the questions answered from a published page')
    order += ['Where the chain ends', 'Related pages', 'Contribute', 'Version line']
    o = [f'<!-- page={title} -->', '<!-- content-type=text/html -->', '<!--',
         f'  ===== ISE {k["name"].upper()} {"CLAIM" if kid in CLAIMS else "EVALUATION"} TEMPLATE ({DATE}, generated) =====',
         f'  The template for {_a(k["name"].lower())} {"claim" if kid in CLAIMS else "page"}. What it says: {html.unescape(k["says"])}',
         '  The questions below are the ways a claim of this kind can fail. Each is answered by a claim of a',
         '  known kind, filed in a known place, and that claim follows its own kind\'s template, so the chain',
         '  of templates ends where every chain of argument on this site has to end: in what was observed,',
         '  or in what people want.',
         '',
         '  GENERATED from tools/static-site/claim_types.py. Edit the lists there and run',
         '  python3 tools/static-site/claim_types.py --write; test_claim_types.py refuses a template that',
         '  differs from what the module writes, and the published site renders the same lists at',
         f'  {SITE}types.html.',
         '',
         '  HARD RULES:',
         '    1. One claim, one kind. A sentence that reads as two kinds is two claims (Belief Page Rule 3):',
         '       split it, and give each its own page.',
         '    2. Every question is answered by a row, never by prose on this page. A question nobody has',
         '       answered is listed as open, not filled with a guess.',
         '    3. Is it true, is it good, and how much does it matter are three questions on three pages. Only',
         '       the first moves this page\'s truth score; the second is a value claim; the third is argued',
         '       through the interests it serves or harms, here and on the importance page of any row it sits on.',
         '    4. A kind moves no score. It says which questions the page is held to.',
         '    5. Square-bracketed text is the author\'s to fill. Score cells stay blank until a page stands behind them.',
         '',
         '  SECTION ORDER:']
    o += [f'    {x}' for x in order] + ['-->', FONT]
    o.append('<p style="display: none;">AUTHORING RULES (hidden text; leave in place, readers never see this). '
             f'This page is {_a(k["name"].lower())} {"claim" if kid in CLAIMS else "page about one row"}. 1. Write the heading as one '
             f'complete proposition in the form shown, naming what it is about, so it can stand alone as a row on any page. 2. Answer each '
             'question with a row whose own page argues it; the row&apos;s kind is in the Its kind column and its page follows that '
             'kind&apos;s template. 3. File a cost, a right or a ranking where the template says, never as a reason the claim is false: '
             'a true cost is not evidence that a cause does not work. 4. Leave a question with no row in the open list, with one sentence '
             'saying what a first row would have to claim. 5. No em dashes, no empty links, no score typed by hand.</p>')
    # the trail stops at the page above: the heading right under it is this page
    o.append(f'<p style="text-align: right; font-size: .9em; color: #666;"><em><a href="{SITE}index.html">Home</a> &rsaquo; '
             f'<a href="{SITE}types.html">What each kind of claim has to show</a></em></p>')
    o.append(f'<h1>{_e(k["forms"][0])}</h1>')
    o.append(f'<p><strong>Kind:</strong> {_e(k["name"])}. <strong>The question it answers:</strong> {_e(k["asks"])} '
             f'<strong>What it says:</strong> {k["says"]}</p>')
    if len(k['forms']) > 1:
        o.append('<p><strong>Other forms of the same kind:</strong> ' + '; '.join(_e(f) for f in k['forms'][1:]) + '.</p>')
    o.append(f'<p><strong>What settles it:</strong> {k["settles"]} <strong>Where its chain ends:</strong> {ends_text(k)}. '
             f'<strong>What it moves, once argued:</strong> {MOVES[k["moves"]]}.</p>')
    if k['schemes']:
        o.append('<p style="font-size: .9em; color: #666;">The questions include the critical questions of the argumentation schemes '
                 + ', '.join(f'<a href="{SITE}vocab.html#scheme.{s}">{s.replace("-", " ")}</a>' for s in k['schemes'])
                 + ' (Walton, Reed and Macagno, 2008), so a post made against this page means the same thing to a program that reads those names.</p>')
    o.append('<hr />')
    n = 1
    o.append(f'<h2 style="font-size: 20px;">1. {_e(parts[0])}</h2>')
    o.append(f'<p>{lead_text(kid)}</p>')
    o += _q_table(q_truth, n); n += len(q_truth)
    if q_beyond:
        o.append(f'<h2 style="font-size: 20px;">2. {_e(k["beyond_title"])}</h2>')
        o.append(f'<p>{BEYOND_LEAD}</p>')
        o += _q_table(q_beyond, n); n += len(q_beyond)
    if kid in CLAIMS:
        o.append(f'<h2 style="font-size: 20px;">{len(parts)}. Once It Is Used as a Reason</h2>')
        o.append('<p>Every claim can be a row on other pages, and there it is asked three more things. The answers belong to the use, '
                 'not to the claim, so they live on the row&apos;s own pages and the same claim can weigh a great deal under one belief '
                 'and nothing under another.</p>')
        o += _q_table(AS_A_ROW, n)
    if kid == EXAMPLE['kind'] and pages is not None:
        o += example_html(pages, len(parts) + 1)
    o.append('<h2 style="font-size: 20px;">Where the Chain Ends</h2>')
    subs = sub_kinds(kid)
    o.append('<p>The questions above are answered by claims of these kinds: ' + ', '.join(_kind_link(s) for s in subs)
             + '. Each follows its own template, whose questions are answered by claims of further kinds, and every chain arrives at '
             'an empirical claim, which touches the world through what it cites, or at an interest, which touches people through '
             'the mirror test. A chain that reaches neither leaves the truth score at 0.50 forever: argument about argument never '
             'touches the world.</p>')
    o.append('<h2 style="font-size: 20px;">Related Pages</h2>')
    o.append(TABLE + '<tbody>')
    o.append(f'<tr><td style="width: 34%;"><a href="{SITE}types.html">What each kind of claim has to show</a></td><td>Every kind on one page, '
             'with the questions each has to answer and how a page&apos;s kind is read</td></tr>')
    o.append(f'<tr><td><a href="{SITE}vocab.html">What a post can be</a></td><td>Every kind of post, where it is filed and what it can move; '
             'the last column above names one for each question</td></tr>')
    o.append(f'<tr><td><a href="{SOURCE}belief-analysis-template.html">Belief Analysis template</a></td><td>The sections every belief and '
             'claim page has, in order; this template says which of them a claim of this kind has to fill</td></tr>')
    o.append(f'<tr><td><a href="{SITE}method.html#formula">The one formula</a></td><td>What a scored row contributes, and why a row nobody has '
             'argued contributes exactly 0</td></tr>')
    o.append('</tbody></table>')
    o.append('<hr />')
    o.append('<div style="border: 1px solid #ccc; padding: 10px 14px; background-color: #f9f9f9;">')
    o.append('<h3 style="margin-top: 0;">Contribute</h3>')
    o.append('<p>Answer an open question with a row on either side, using the post the last column names. If a row on a page answers a '
             'question this kind does not ask, argue on that row&apos;s linkage page that it does not bear on the claim, and file it again '
             'where the template says it belongs; nothing is deleted. If a question is missing from this template, propose it in the '
             f'<a href="https://github.com/myklob/ideastockexchange/issues/new">repository</a> with a page where it would have caught a mistake.</p>')
    o.append('</div>')
    o.append(f'<p style="font-size: .85em; color: #666; text-align: right;">ISE {k["name"]} {"Claim" if kid in CLAIMS else "Evaluation"} '
             f'template ({DATE}), generated from claim_types.py &middot; ~Myclob</p>')
    o.append('</div>')
    return '\n'.join(o) + '\n'


def example_html(pages, n):
    """The worked example: the causal page the owner pointed at, its rows sorted under the questions."""
    key = EXAMPLE['page']
    def link(r, words=None): return f'<a href="{SITE}p/{r}.html">{_e(words or _bare(pages.get(r) or r))}</a>'
    qs, mis, joined, beside = example_data(link)
    o = [f'<h2 style="font-size: 20px;">{n}. Worked Example: {_e(pages.get(key, key))}</h2>',
         f'<p>A published page of this kind, {link(key)}, with each of its rows sorted under the question it answers. The sorting '
         f'was typed by hand on {DATE} to show how the template reads a real page; it moves nothing.</p>',
         TABLE, '<thead>', HEAD_ROW + '<th style="width: 30%;">Question</th><th>Rows on the page that answer it</th></tr>', '</thead>', '<tbody>']
    o += [f'<tr><td style="vertical-align: top;"><strong>{_e(ask)}</strong></td><td style="vertical-align: top;">{cell}</td></tr>' for ask, cell in qs]
    o += ['</tbody>', '</table>']
    o.append('<p><strong>Rows that answer a question this kind does not ask.</strong> Each is a question for the row&apos;s linkage page, '
             'not a verdict:</p><ul>' + ''.join(f'<li>{m}</li>' for m in mis) + '</ul>')
    o.append(f'<p>{LINKAGE_NOTE}</p>')
    o.append(f'<p><strong>A row that joins two questions.</strong> {joined}</p>')
    o.append('<p><strong>Rows beside the questions.</strong> ' + BESIDE_LEAD + '</p><ul>' + ''.join(f'<li>{b}</li>' for b in beside) + '</ul>')
    return o


def index_html():
    """The index template: every kind, the question it answers, and the kinds its questions are answered by."""
    o = ['<!-- page=Claim Types Index -->', '<!-- content-type=text/html -->', '<!--',
         f'  ===== ISE CLAIM TYPES INDEX ({DATE}, generated) =====',
         '  Every kind of claim, the question it answers, what settles it, and the kinds of claim its own',
         '  questions are answered by. Read it as a map of the recursion: a causal claim\'s questions are',
         '  answered by empirical, causal, comparative and predictive claims; whether its effect is good by a',
         '  value claim; and how much the effect matters by an importance page, which rests on interests.',
         '',
         '  GENERATED from tools/static-site/claim_types.py, like the template for each kind.',
         '',
         '  SECTION ORDER:',
         '    Breadcrumb', '    Heading', '    Three questions, three pages', '    The kinds of claim',
         '    The pages behind a row', '    How a page\'s kind is read', '    Version line',
         '-->', FONT]
    o.append('<p style="display: none;">AUTHORING RULES (hidden text; leave in place, readers never see this). Pick the kind before '
             'writing the page, from what the claim asks, not from the topic. A claim that seems to be two kinds is two claims. Then copy '
             'that kind&apos;s template and answer its questions with rows.</p>')
    o.append(f'<p style="text-align: right; font-size: .9em; color: #666;"><em><a href="{SITE}index.html">Home</a></em></p>')
    o.append('<h1>Claim Types: What Each Kind of Claim Has to Show</h1>')
    o.append('<p>Every claim answers one of a few questions, and each kind of claim fails in its own fixed ways. The template for a kind is '
             'that list of ways, each answered by a claim of a known kind, so building a page from its template builds the pages beneath '
             'it too.</p>')
    o.append('<h2 style="font-size: 20px;">Three Questions, Three Pages</h2>')
    o.append(f'<p>{THREE}</p>')
    for title, group in (('The Kinds of Claim', CLAIMS), ('The Pages Behind a Row', FACTORS)):
        o.append(f'<h2 style="font-size: 20px;">{title}</h2>')
        o += [TABLE, '<thead>', HEAD_ROW + '<th style="width: 14%;">Kind</th><th style="width: 18%;">The question it answers</th>'
              '<th style="width: 34%;">What settles it</th><th style="width: 22%;">Its questions are answered by</th>'
              '<th style="width: 12%;">Template</th></tr>', '</thead>', '<tbody>']
        for kid in group:
            k = BY_ID[kid]
            o.append(f'<tr><td><strong>{k["name"]}</strong><br /><span style="font-size: .85em; color: #666;">{_e(k["forms"][0])}</span></td>'
                     f'<td>{_e(k["asks"])}</td><td>{k["settles"]}</td><td>{", ".join(BY_ID[s]["name"] for s in own_kinds(kid))}</td>'
                     f'<td><a href="{SOURCE}{k["template"]}">{k["template"]}</a></td></tr>')
        o += ['</tbody>', '</table>']
    o.append('<h2 style="font-size: 20px;">How a Page&apos;s Kind Is Read</h2>')
    o.append('<p>In this order: the Type typed on a component row that uses the page (Empirical, Causal, Definitional, Legal; Normative is '
             'narrowed by wording to policy, definitional or value); then how it is used (a prediction row is predictive, an evidence '
             'row empirical, a law row legal, a cost or benefit causal); otherwise its wording, by a short list of phrases, listed under '
             f'<a href="{SITE}types.html#reading">How a page&apos;s kind is read</a> on the published page with the words each one read. '
             'The kind moves no score.</p>')
    o.append(f'<p style="font-size: .85em; color: #666; text-align: right;">ISE Claim Types index ({DATE}), generated from claim_types.py '
             f'and published as <a href="{SITE}types.html">What each kind of claim has to show</a> &middot; ~Myclob</p>')
    o.append('</div>')
    return '\n'.join(o) + '\n'


def template_files(pages=None):
    """{file name: text} for every template this file writes."""
    out = {'claim-types-index.html': index_html()}
    for kid in GENERATED: out[BY_ID[kid]['template']] = template_html(kid, pages)
    return out


def table_texts(content=os.path.join(HERE, 'content')):
    """Page key to its standalone wording (else its text), read straight from the pages table."""
    import csv
    out = {}
    with io.open(os.path.join(content, 'pages.csv'), encoding='utf-8') as fh:
        for r in csv.DictReader(fh): out[r['key']] = (r.get('standalone') or '').strip() or r.get('text') or ''
    return out


def write(where=TEMPLATES, check=False):
    files = template_files(table_texts())
    stale = []
    for name, text in files.items():
        p = os.path.join(where, name)
        old = None
        if os.path.exists(p):
            with io.open(p, encoding='utf-8') as fh: old = fh.read()
        if old != text:
            stale.append(name)
            if not check:
                with io.open(p, 'w', encoding='utf-8') as fh: fh.write(text)
    return stale


if __name__ == '__main__':
    if '--write' in sys.argv or '--check' in sys.argv:
        stale = write(check='--check' in sys.argv)
        if '--check' in sys.argv and stale:
            print('templates differ from claim_types.py: ' + ', '.join(stale) + '\nrun: python3 tools/static-site/claim_types.py --write'); sys.exit(1)
        print(('wrote ' + ', '.join(stale)) if stale and '--write' in sys.argv else f'{len(template_files())} templates in step with claim_types.py')
        sys.exit(0)
    sys.path.insert(0, HERE)
    import render_site as RS
    c = RS.Corpus(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'content'), 'kinds')
    seen = {}
    for pid in c.specs:
        if c.kind(pid) not in ('belief', 'claim'): continue
        kind, how, words = RS.claim_kind(c, pid)
        seen.setdefault((kind, how), []).append((c.key[pid], words, c.standalone(pid)))
    for (kind, how), rows in sorted(seen.items(), key=lambda kv: -len(kv[1])):
        print(f'{len(rows):5d}  {kind:12} {how}')
        for key, words, text in rows[:4]: print(f'          {words[:30]:30} | {text[:110]}')
