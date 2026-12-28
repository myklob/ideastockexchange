"""A Score with a limit on what unexamined reasons can add, to be read beside the Score (compare.html).

The owner (December 2026) wants a belief's Score to work like a price: signed, open ended, free to rise and fall, and
built from the scores beneath it the way PageRank is. A Score is that already. Its weak point is that a reason counts
from the day it is posted, so a handful of bare sentences can carry a belief from below zero to above it.

    unexamined   a reason or prediction with no source named and nothing filed on its own page. A finding is never one:
                 it is listed as evidence, and its source sets what it weighs.
    a side       the weight of its examined entries, in full, plus B / (1 + B), where B is the weight of its unexamined ones.
                 The first counts nearly in full and all of them together never come to 1.
    the Score    one side less the other, and each entry's own Score is worked out the same way, down the whole tree.

So a reason still counts from the day it is posted, piling up more bare ones adds less and less, and filing something
under a reason is what frees it from the limit. A recorded outcome is left out here, so the comparison on the method page
is made with Scores worked out without one.

It is a readout and nothing else. No page's own number reads it, no scorer imports it (test_unexamined.py), and it
imports nothing of the site's."""


def limited(bare):
    """What a side's unexamined entries come to together. A weight below zero, which an entry nobody has examined
    cannot have, is passed through as it stands."""
    return bare / (1.0 + bare) if bare > 0 else bare


def scores(entries, limit=True):
    """score(page), worked out once for each page. entries(page): what is filed on it, each (what makes it one entry, side
    +1 or -1, its page or None, its truth, its other factors multiplied together, whether it is unexamined). An entry
    filed twice on a side counts once, at its heaviest, as in a Score."""
    done, open_ = {}, set()

    def score(page):
        if page is None or page in open_: return 0.0
        if page not in done:
            open_.add(page)
            best = {}
            for name, side, below, truth, rest, bare in entries(page):
                weight = (truth + score(below)) * rest
                if (name, side) not in best or weight > best[name, side][0]: best[name, side] = (weight, bare)
            total = 0.0
            for side in (1, -1):
                mine = [v for (_, s), v in best.items() if s == side]
                loose = sum(w for w, bare in mine if bare)
                total += side * (sum(w for w, bare in mine if not bare) + (limited(loose) if limit else loose))
            done[page] = total
            open_.discard(page)
        return done[page]
    return score
