"""Engagement: how much people have put into a page (the owner's direction, December 2026: "Develop an 'engagement'
score counting the # of sub-content (arguments, evidence, etc.)", and "any page on the front page needs to have a high
engagement score").

A page's Engagement score is the number of entries filed on it and on every page beneath it, each entry counted once
(reasons, evidence, predictions, criteria, costs and benefits, interests and the rest, and the arguments about each of
those), plus the votes cast on the page. It measures attention and never worth: a page with a hundred weak reasons
beneath it has a high Engagement score and can have a low truth score. It decides which pages the home page may show
and is shown on each page; no scorer reads it (test_engagement.py). Visits are not part of it, because the site has
no visitor counter: it is a set of static files, and a count of visits would have to come from a service that records
them.

The home page's bar is the top quarter of pages of the same kind, and never fewer than HOME_FLOOR entries, so the
bar rises as the site fills in and a claim with nothing beneath it cannot be shown however many beliefs rest on it."""
from collections import Counter

NAME = 'Engagement'
HOME_SHARE = 0.25
HOME_FLOOR = 3


def beneath(pid, own, reads):
    """The entries on `pid` and on every page it reads, at every level, each page counted once."""
    seen, todo, n = {pid}, [pid], 0
    while todo:
        q = todo.pop(); n += own.get(q, 0)
        for r in reads.get(q, ()):
            if r not in seen: seen.add(r); todo.append(r)
    return n


def bar(scores, share=HOME_SHARE, floor=HOME_FLOOR):
    """The score a page needs: what the page at the top `share` of `scores` has, and never less than `floor`."""
    v = sorted(scores, reverse=True)
    if not v: return floor
    return max(floor, v[min(len(v) - 1, max(0, int(len(v) * share) - 1))])


class Engagement:
    def __init__(self, corpus):
        self.c = corpus
        self.own = Counter(e['page_id'] for e in corpus.norm_edges)
        self._n, self._bar = {}, {}

    def entries(self, pid):
        if pid not in self._n: self._n[pid] = beneath(pid, self.own, self.c.reads)
        return self._n[pid]

    def votes(self, pid):
        v = self.c.votes.get(self.c.key.get(pid)) or {}
        return int(v.get('agree', 0) or 0) + int(v.get('disagree', 0) or 0)

    def of(self, pid):
        return self.entries(pid) + self.votes(pid)

    def bar(self, kind):
        if kind not in self._bar:
            self._bar[kind] = bar([self.of(p) for p in self.c.specs if self.c.kind(p) == kind])
        return self._bar[kind]

    def home(self, pid):
        """Whether the home page may show this page."""
        return self.of(pid) >= self.bar(self.c.kind(pid))
