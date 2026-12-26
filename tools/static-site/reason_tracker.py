"""Reason Tracker's published rule run over this site's tables, to be read beside this site's own (compare.html).

The owner's direction (October 2026): "prefer publishing a rule beside the current one and comparing them on real pages
over replacing a rule unseen." Reason Tracker, Bentley Davis's site for mapping the reasons for and against a decision,
averages reasons where this site adds them up, so six unquestioned reasons with none against read what one does there. The rule is
written here from the description on reasontracker.com/a-formula-you-can-inspect/ (read 2026-12-25); no code was copied,
because no license is stated where that site's source is kept.

    score        a claim with nothing filed on it scores 1. Any other scores the average of its reasons, a reason
                 against counted as a minus: sum(side x score x weight) / sum(weight). From -1 to +1.
    weight       relevance x the size of the reason's own score, its sign aside
    relevance    1 to start with. Each reason that the listing matters multiplies it by 1 + the size of that reason's
                 score, and each reason that it does not divides it by the same, so one bare objection halves it. A reason
                 that has itself been argued below 0 counts for the other side.

That page calls this the simplified form, for claims that can all come out against as well as for and never support
themselves, and says the full rules handle the rest. Those are described at reasontracker.com/technical/software/engine/src/scoring/ (read
2026-12-26) and are not what is run here: a claim argued below 0 is held at 0 there unless it is marked reversible, and a loop is
averaged over the ways of breaking it. Two cases the simplified form leaves open are settled here: a claim whose reasons all weigh nothing scores 0, and a claim met again beneath itself scores 1, as if nothing were filed.

What this site hands it: the reasons, findings and predictions listed on a page, and as reasons about relevance the ones
filed on a listing's linkage page. A finding counts as a reason does, whatever its source, because that rule has no
measure of a source. An importance page is part of relevance there, but it lists interests and no reasons, so there is nothing
on one to hand over; a uniqueness page has no counterpart in it, and nor has
a necessary helping argument, which caps a linkage here and is not handed over.

It is a readout and nothing else. No page's own number reads it, no scorer imports it (test_reason_tracker.py), and it
imports nothing of the site's."""

RULE = 'https://reasontracker.com/a-formula-you-can-inspect/'


def scores(listed, on_link):
    """score(page), worked out once for each page. listed(page): what is filed on a page, each (page or None, side,
    linkage page or None), side +1 for and -1 against. on_link(linkage page): the reasons filed there, each (page or
    None, side)."""
    done, open_ = {}, set()

    def score(page):
        if page is None or page in open_: return 1.0
        if page not in done:
            open_.add(page)
            done[page] = average([(side, score(q), relevance([(s, score(r)) for r, s in on_link(link)]) if link is not None else 1.0)
                                  for q, side, link in listed(page)])
            open_.discard(page)
        return done[page]
    return score


def relevance(reasons):
    """reasons: each (side, score), side +1 that the listing matters and -1 that it does not."""
    out = 1.0
    for side, s in reasons:
        if side * s > 0: out *= 1 + abs(s)
        elif side * s < 0: out /= 1 + abs(s)
    return out


def average(reasons):
    """reasons: each (side, score, relevance)."""
    if not reasons: return 1.0
    total = sum(rel * abs(s) for _, s, rel in reasons)
    return sum(side * s * rel * abs(s) for side, s, rel in reasons) / total if total else 0.0
