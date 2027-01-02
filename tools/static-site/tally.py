"""The owner's starting rule for belief strength, computed beside the argued truth score rather than instead of it.

The owner's direction (October 2026): for pure belief strength, start from the quantity of truly independent reasons
to agree and disagree, rank how valid they are against each other, and let the weight of pro against con decide.
Contributions count from the moment they are posted and are argued down (or up) from there, because a rule under
which a reason counts for nothing until someone does the work of proving it tells contributors their work is wasted.
Evidence can weigh more than any argument, without a ceiling: a body of replicated work should be able to outweigh a
pile of opinion by 15 or 200 times. The owner also said to change the inputs and see whether volume counts, so this
is published next to the argued truth score, and the two can be compared on real pages before either one leads.

    a reason or a prediction weighs   (Truth + Argument score) x Linkage x Importance x Uniqueness, Argument score
                                      being the listed claim's own Score, its net, below
    a finding weighs                  the same, x (1 + ESIW x ERQ x ERP/100), its uncapped evidence strength
    independent reasons on a side     the sum of Uniqueness over its reasons: two reasons worded nearly alike count
                                      as one, and so do two a uniqueness page shows say the same thing
    net                               weight for - weight against: the Score of a belief or claim. Signed and open
                                      ended, the owner's rule (December 2026): "Truth (logical validity * verification)
                                      * importance * unique * linkage * weight for each. Pro-con." Truth is the
                                      reason's truth score, which is built from those two parts; each factor has
                                      a weight of its own by kind of question (FACTORS, below), all 1 today, and a
                                      finding weighs 1 + evidence strength times what a reason does. Nothing is filed
                                      at 0, more for than against is above it, more against than for below it, and
                                      there is no ceiling or floor.
    share for                         (weight for + w x p0) / (weight for + weight against + w), where p0 and w are the
                                      page's own starting point and its weight (evidence.prior). The same weights as a
                                      share of the whole: it led the page until December 2026, when the owner asked
                                      for a score that is "free to range" like a price, "not a percentage". Kept
                                      for the method page's comparison with the truth score, and read by no page's Score.

What it deliberately keeps from the argued rule: every factor is read from a page or a labelled constant, so a reason
argued false (Truth near 0) weighs nearly nothing and a duplicate argued redundant (Uniqueness near 0) adds nearly
nothing. What it drops: the (2 x Truth - 1) that makes an unargued reason worth exactly zero, and the confidence gate
that zeroes a row whose own page has no work behind it. Those two are why every argued truth score in the corpus
reads 0.50. A vote never enters either rule. Choices for action are a different question, answered by cost and
benefit across the interests at stake, and are scored in the cost-benefit section, not here."""

import evidence as EV

# Each factor of a reason has a weight of its own, and the weights can differ by the kind of question the reasons are
# filed under (the owner, December 2026: logical validity, verification, importance, uniqueness and linkage "will all
# need their own weights, and these weights might be different for different arguments based on the performance that
# they are more or less important for those types of questions"). The kind of question is the page's kind of claim
# (empirical, causal, predictive, comparative, definitional, value, policy or legal), which the caller passes in.
#
# How a weight acts. Linkage, importance and uniqueness multiply, and a weight that only multiplied one of them would
# rescale every reason on the page alike and change no comparison, so each is raised to its weight: 1 leaves the factor
# as it is, above 1 makes a low reading cost more, below 1 makes it cost less, 0 takes the factor out. Logical validity
# and verification are the two parts Truth is the weighted average of, so their weights multiply what stands behind
# each part before the average is taken: 1 and 1 give the truth score exactly.
#
# Every weight is 1 today, so no number rests on tuning nobody has done. To tune one, add the kind of question to
# BY_KIND with the factors that differ; nothing else has to change.
FACTORS = ('validity', 'verification', 'linkage', 'importance', 'uniqueness')
NEUTRAL = {f: 1.0 for f in FACTORS}
BY_KIND = {}

# The pages that argue a factor of a reason and count every reason filed on them from the day it is posted (linkage,
# below): the kinds of page, 'linkage', 'importance' and 'uniqueness'. On a kind left out, a reason moves the factor only
# once something stands behind it, which for a question of logic or of size is rarely: of the nine uniqueness pages with a
# reason filed by December 2026, seven still read 1.00. Adding a kind changes how Scores are counted, so it is done on
# the 1st of a month (next_rule.py).
FROM_THE_DAY = ('linkage',)


def factor_weights(kind=None):
    """The five weights for a kind of question: the neutral ones, with whatever BY_KIND sets for that kind."""
    return dict(NEUTRAL, **BY_KIND.get(kind, {}))


def weighted_truth(row, fw):
    """Truth with the weights of its two parts applied: the average of logical validity and verification, each
    counted by what stands behind it times its weight. With both weights 1, or for a claim with no page whose parts
    could be read, it is the truth score as it stands."""
    parts = row.get('parts')
    if not parts or (fw['validity'] == 1.0 and fw['verification'] == 1.0): return row['truth']
    v, wv, t, wt = parts
    wv, wt = wv * fw['validity'], wt * fw['verification']
    return (wv * v + wt * t) / (wv + wt) if wv + wt > 0 else row['truth']


def finding_strength(spec):
    """ESIW x ERQ x ERP/100 for a finding's own page, unbounded. Zero when no source type is named, so an
    unclassified finding weighs exactly what a reason does."""
    c = EV.classify(spec or {})
    return c['esiw'] * c['erq'] * (c['erp'] / 100.0)


def weight(row, strength=0.0, fw=None):
    """What one row contributes to the page it is listed on: (Truth + Score) x Linkage x Importance x Uniqueness x
    Weight. Score is the listed claim's own Score, the net of everything filed on its own page (row['below'], 0 when
    nothing is), so an argument carries a number of its own, free to range, and its linkage here turns that into what
    it adds to this page (the owner, December 2026: "an argument can have a score of 17 and another argument can have
    a score of 5, but then you would need to multiply them by their linkage to result in the contribution amount for
    that specific argument"). Truth is added so that a claim nobody has argued under still counts from the moment it
    is posted: without it every claim at the foot of a tree would score 0, and so would everything above it. A claim
    argued far enough below 0 counts against the side it was filed on. fw is the factor weights for the kind of
    question the row is filed under (factor_weights); left out, every weight is 1. row['stood'] is the share of all that
    the row counts for where a Score is taken for a set day (market.stood): it is on no row of a page's own Score."""
    if fw is None or fw == NEUTRAL:
        return (row['truth'] + row.get('below', 0.0)) * row['link'] * row['imp'] * row['uniq'] * (1.0 + strength) * row.get('stood', 1.0)
    return ((weighted_truth(row, fw) + row.get('below', 0.0)) * row['link'] ** fw['linkage'] * row['imp'] ** fw['importance']
            * row['uniq'] ** fw['uniqueness'] * (1.0 + strength) * row.get('stood', 1.0))


def flat(row, strength=0.0):
    """The row's weight with nothing read from beneath it, never negative: what the share for is taken over."""
    return row['truth'] * row['link'] * row['imp'] * row['uniq'] * (1.0 + strength) * row.get('stood', 1.0)


SIDES = ((('agree', 'pt'), 'for'), (('disagree', 'pf'), 'against'))


def row_weights(rows, specs, ids, fw=None):
    """What each listed reason, prediction and finding weighs under this rule, section by section, as (weight,
    counted). A claim page listed more than once on a side counts once, at its heaviest (the first of equals), as the
    truth score's rule does; the others are listed with counted False and add nothing to the share."""
    out = {k: [] for k in rows}
    for reason_keys, finding_key in SIDES:
        heaviest = {}
        for k in reason_keys + (finding_key,):
            for i, (r, d) in enumerate(zip(rows.get(k, []), ids.get(k, []))):
                wt = weight(r, finding_strength(specs.get(d.get('id'))), fw) if k == finding_key else weight(r, 0.0, fw)
                out.setdefault(k, []).append([wt, True])
                cid = d.get('id')
                if not (isinstance(cid, int) and cid >= 1): continue
                if cid not in heaviest: heaviest[cid] = (k, i)
                elif wt > out[heaviest[cid][0]][heaviest[cid][1]][0]:
                    out[heaviest[cid][0]][heaviest[cid][1]][1] = False; heaviest[cid] = (k, i)
                else: out[k][i][1] = False
    return {k: [tuple(x) for x in v] for k, v in out.items()}


def linkage(rows, specs, ids, start=1.0, listing=0.25, fw=None):
    """A reason's linkage as a Score reads it: every reason filed on the linkage page counts from the day it is posted.

    The owner's direction (December 2026), of a reason to disagree that answered a softer claim than the one it was
    filed under: the two "are talking past each other and have different subjects", so "the linkage score would be
    low (not 100%)". Under the rule that counts a reason only once it is argued, that objection moved nothing: whether
    one claim bears on another is a question of logic, with no finding to cite, so no linkage could ever fall for the
    reason the owner gave.

    Here the listing itself counts as one reason nobody has argued yet, for (`listing`, the weight of such a reason,
    at `start`, where an empty linkage page starts), and each reason filed on the linkage page weighs what a reason
    weighs anywhere in a Score:

        Linkage = (weight for + listing x start) / (weight for + weight against + listing)

    So a linkage nobody has questioned reads where it starts, one unargued objection halves it, and a reason filed
    for the link raises it again. A reason argued below 0 counts for the other side, as it does in a Score. The truth
    score does not read this: it keeps the linkage page's own truth.

    The same count, over a claim page's reasons, findings and predictions with a start of 1, is how far a necessary
    helping argument has held up (Corpus.stats, 'standing'): 1 until somebody questions it, halved by one unanswered
    objection. The linkage that needs it can read no higher (held).

    It is also the count of a uniqueness page, from a start of 1, and of an importance page, from what its most valid
    interest gives or 0.50 with none, once FROM_THE_DAY names them: one unanswered reason that a point repeats another
    halves it, one that it is a side issue takes an importance of 0.50 to 0.25, and one that it is central to 0.75."""
    rw = row_weights(rows, specs, ids, fw)
    w_for = w_against = 0.0
    for (reason_keys, finding_key), filed_for in zip(SIDES, (True, False)):
        for key in reason_keys + (finding_key,):
            for wt, counted in rw.get(key, []):
                if not counted: continue
                if (wt >= 0) == filed_for: w_for += abs(wt)
                else: w_against += abs(wt)
    return dict(weight_for=w_for, weight_against=w_against, start=start, listing=listing,
                value=(w_for + listing * start) / (w_for + w_against + listing))


def limit(standing, needed=1.0):
    """The highest a linkage can read because of one helping argument: how far the helping argument has held up, loosened
    by how far people have shown the step does not need it. `needed` is the linkage of the helping argument to the step
    (its listing's own linkage page), 1 until somebody files a reason there that it is not necessary."""
    return 1.0 - needed * (1.0 - standing)


def held(counted, helping):
    """A linkage held to the weakest of its necessary helping arguments. `helping` is (row, limit) pairs, the claims
    the step from the reason to its conclusion cannot do without (the owner, December 2026, of "Die Hard is an R-rated
    film built around killing" filed against its being a Christmas movie: it "needs helper arguments to have a strong
    linkage score"). A step is no sounder than a premise it needs, so the linkage is the lower of what its own reasons
    come to and what the weakest of those claims does. One nobody has questioned stands at 1 and holds nothing down,
    so listing it moves no number; arguing it down does."""
    weakest = min(helping, key=lambda h: h[1], default=None)
    holds = weakest is not None and weakest[1] < counted['value']
    return dict(counted, unheld=counted['value'], helping=helping, held_by=weakest if holds else None,
                value=weakest[1] if holds else counted['value'])


def tally(rows, specs, ids, basis=None, fw=None):
    """rows: the Corpus.stats rows dict ('agree', 'disagree', 'for', 'against', 'pt', 'pf'); ids: the same keys
    mapping to the row specs, so a finding's own page can be read for its source; basis: the page's evidence.prior,
    defaulting to the neutral start (0.5 with weight 1). Returns the counts, the weights, their net (the Score)
    and the share for, or a share of None when nothing is listed on either side."""
    basis = basis or {'p0': 0.5, 'weight': 1.0}
    rw = row_weights(rows, specs, ids, fw)
    def side(reason_keys, finding_key):
        # the order rows are summed in moves the last bit of a total, so it is kept fixed: rows with no page first,
        # then each claim page, at its heaviest, where it first appears
        best, loose = {}, []
        for k in reason_keys + (finding_key,):
            for (wt, counted), r, d in zip(rw.get(k, []), rows.get(k, []), ids.get(k, [])):
                fl = flat(r, finding_strength(specs.get(d.get('id')))) if k == finding_key else flat(r)
                item = (wt, r['uniq'] if k in ('agree', 'disagree') else 0.0, k == finding_key, fl)
                cid = d.get('id')
                if not (isinstance(cid, int) and cid >= 1): loose.append(item)
                elif cid not in best: best[cid] = item if counted else None
                elif counted: best[cid] = item
        kept = loose + [v for v in best.values() if v is not None]
        return (sum(n for _, n, _, _ in kept), sum(w for w, _, f, _ in kept if not f), sum(w for w, _, f, _ in kept if f),
                sum(fl for _, _, _, fl in kept), sum(abs(w) for w, _, _, _ in kept))
    n_for, w_for, f_for, flat_for, gross_for = side(('agree', 'pt'), 'for')
    n_against, w_against, f_against, flat_against, gross_against = side(('disagree', 'pf'), 'against')
    total_for, total_against = w_for + f_for, w_against + f_against
    share = ((flat_for + basis['weight'] * basis['p0']) / (flat_for + flat_against + basis['weight'])
             if flat_for + flat_against > 0 else None)
    return dict(reasons_for=n_for, reasons_against=n_against, weight_for=total_for, weight_against=total_against,
                findings_for=f_for, findings_against=f_against, share=share, net=total_for - total_against,
                gross=gross_for + gross_against)
