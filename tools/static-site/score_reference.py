"""Reference scorer and normalizer for the ISE belief workbook.

Two jobs, one code path:

1. normalize(specs) turns the workbook's page specs (the Python dicts in example_zoning.py) into two flat tables,
   `pages` and `edges`, the same shape as the SQL schema (schema.sql), the JSON export (ise_zoning.json) and the
   XML export (ise_zoning.xml). Every row on every page is an edge from the page it sits on to the page it reads;
   every multiplier is a page id (link_id, imp_id, uniq_id, drives_id, equiv_id, bearing_id, who_id) or nothing.

2. Model computes every score from those two tables alone, with the same rules the workbook's formulas implement:
     row contribution     = sign x (2 x Truth - 1) x Confidence x Link x Imp x Uniq   (arguments, evidence, predictions)
                            signed: a claim argued false counts against the side it was filed on, and a claim
                            nobody has argued contributes 0. POS and NEG are the positive and negative
                            contributions as magnitudes, so a row lands on the side its sign puts it on.
     page truth (argued)  = (POS + w x p0) / (POS + NEG + w)
                            p0 and w come from what the page says it rests on (evidence.py): a page that cites
                            nothing starts at p0 = 0.5 with w = k, exactly the neutral vote it always had. This
                            is the only thing in the engine that can put a score anywhere but 0.5: with a purely
                            neutral start, (2 x Truth - 1) is 0 at every leaf and stays 0 all the way up.
     its two parts        = logical validity, the same share over the reasons alone, and verification, over the
                            findings and predictions alone. The starting point sits in one of them (truth_parts),
                            so the argued truth is their average weighted by what stands behind each, and always
                            lies between them.
     page truth           = that average, with logical validity held at the weakest load-bearing component that
                            has its own page and something behind it. Belief and claim pages only; a specialized
                            page has reasons and nothing else.
     belief score         = POS - NEG (open-ended)
     importance page      = max over listed interests of Validity x Bears   (Bears = bearing page truth, else DEFLINK)
     media page           = quality (its argument table) and impact (its second table), each by the page-truth rule
   A multiplier with no page reads the labelled constant: UNARG for truth, DEFLINK, DEFIMP, DEFUNIQ.
   build_example.py checks every engine cell of the recalculated workbook against this model, so the workbook,
   the exports and this file agree by construction.

Run as a script: python3 score_reference.py ise_zoning.json  -> prints every page's truth and belief score.
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from evidence import prior as evidence_prior

CONSTS = {'K': 1, 'UNARG': 0.5, 'DEFLINK': 1, 'DEFIMP': 0.5, 'DEFUNIQ': 1}
SPECIAL = ('linkage', 'importance', 'interest', 'uniqueness', 'equivalence', 'driver', 'media')

def is_page(v): return isinstance(v, int) and not isinstance(v, bool) and v >= 1

# ---------------------------------------------------------------------------------------------------------------- truth, from its two parts
# How a truth score weighs logical validity against verification. Change the rule here and nowhere else.
#   'standing'  each part counts by the weight of what stands behind it. The total is then the one share
#               (POS + w x p0) / (POS + NEG + w), split into the two parts it is the weighted average of.
#   'equal'     the plain midpoint of the two parts, whatever stands behind either. It moves every score
#               halfway to 0.5 at every level, because a part nobody has filled in still counts as 0.5.
PART_WEIGHTING = 'standing'

def _part(for_, against, p0, w):
    """One part of a truth score and its weight: a share that starts at p0 with weight w. With no starting
    weight and nothing filed, there is no share to take, and the part reads the neutral 0.5 with weight 0."""
    weight = for_ + against + w
    return ((for_ + w * p0) / weight if weight > 0 else 0.5), weight

def truth_parts(pro, con, seen_for, seen_against, basis, k, rule=None):
    """(logical validity, its weight, verification, its weight) for a belief or claim page.

    Logical validity weighs the reasons, verification the findings and predictions. A page has one starting
    point and it sits in one part: in verification when the page names a source, because a source is evidence,
    and otherwise in logical validity, where it is the neutral 0.5 with weight k. So the weights of the two
    parts add up to POS + NEG + w and nothing is counted twice."""
    if (rule or PART_WEIGHTING) == 'equal':
        return _part(pro, con, 0.5, k)[0], 1.0, _part(seen_for, seen_against, basis['p0'], basis['weight'])[0], 1.0
    if basis.get('grounded'):
        return _part(pro, con, 0.5, 0.0) + _part(seen_for, seen_against, basis['p0'], basis['weight'])
    return _part(pro, con, basis['p0'], basis['weight']) + _part(seen_for, seen_against, 0.5, 0.0)

def held_weight(weakest, verification, pro, con, p0, w):
    """The weight logical validity counts with while a load-bearing component holds it at `weakest`.

    The hold brings the argument down to its weakest premise by changing only the side that cannot then be
    rewarded for it. Below verification it trims the support to what the premise allows and keeps the doubt:
    the weight is what pro' + CON + w comes to when (pro' + w x p0) / (pro' + CON + w) = weakest, which does not
    depend on PRO at all, so more support for a held argument can never drag the score toward the cap. Above
    verification it keeps the support and adds the doubt the premise implies: (PRO + w x p0) / weakest, which
    does not depend on CON, so more opposition can never pull the score up toward the cap. At the edge of the
    hold (argued = weakest) both equal POS + NEG + w, so the score is continuous, and with either weight the
    truth is the share with one side adjusted toward the premise, so a hold never raises a score.
    p0 and w are the argued part's own starting point (truth_parts): the page's when it names no source, and
    nothing (0.5, 0) when its start sits in verification."""
    if weakest <= verification: return (con + w * (1.0 - p0)) / (1.0 - weakest)
    return (pro + w * p0) / weakest

def combine(validity, w_validity, verification, w_verification):
    """The truth score: the weighted average of its two parts, so it can never sit above or below both."""
    if w_validity + w_verification <= 0: return (validity + verification) / 2
    return (w_validity * validity + w_verification * verification) / (w_validity + w_verification)

# ---------------------------------------------------------------------------------------------------------------- normalize
# (spec key, section, side) for every two-sided list on a belief page; single lists get side None
TWO_SIDED = [
    ('args.agree', 'argument', 'agree'), ('args.disagree', 'argument', 'disagree'),
    ('evid.for', 'evidence', 'agree'), ('evid.against', 'evidence', 'disagree'),
    ('pred_true', 'prediction', 'agree'), ('pred_false', 'prediction', 'disagree'),
    ('benefits', 'cba', 'agree'), ('costs', 'cba', 'disagree'),
    ('short', 'short_term', None), ('long', 'long_term', None),
    ('components', 'component', None),
    ('assume_accept', 'assumption', 'agree'), ('assume_reject', 'assumption', 'disagree'),
    ('int_sup', 'interest', 'agree'), ('int_opp', 'interest', 'disagree'),
    ('shared', 'shared_interest', None), ('compromise', 'compromise', None),
    ('motives_sup', 'motive', 'agree'), ('motives_opp', 'motive', 'disagree'),
    ('obst_sup', 'obstacle', 'agree'), ('obst_opp', 'obstacle', 'disagree'),
    ('alt_sup', 'alternative', 'agree'), ('alt_opp', 'alternative', 'disagree'),
    ('bias_sup', 'bias', 'agree'), ('bias_opp', 'bias', 'disagree'),
    ('media_for', 'media', 'agree'), ('media_against', 'media', 'disagree'),
    ('law_for', 'law', 'agree'), ('law_against', 'law', 'disagree'),
    ('up_for', 'upstream', 'agree'), ('up_against', 'upstream', 'disagree'),
    ('down_for', 'downstream', 'agree'), ('down_against', 'downstream', 'disagree'),
    ('similar_extreme', 'similar', 'extreme'), ('similar_moderate', 'similar', 'moderate'),
    ('criteria', 'criterion', None), ('falsify_for', 'falsify', 'agree'), ('falsify_against', 'falsify', 'disagree'),
    ('people_for', 'person', 'agree'), ('people_against', 'person', 'disagree'),
    ('values', 'value', None), ('definitions', 'definition', None),   # used_in is derived (every edge whose claim_id is the page), so it is not exported
    # specialized pages
    ('iargs.agree', 'impact', 'agree'), ('iargs.disagree', 'impact', 'disagree'),
    ('interests', 'interest_listing', None),
    ('other_x', 'related', 'x'), ('other_y', 'related', 'y'),
    ('assume_hold', 'assumption', 'agree'), ('assume_fail', 'assumption', 'disagree'),
    ('bias_up', 'bias', 'agree'), ('bias_down', 'bias', 'disagree'),
]
CORE = ('id', 'text', 'link', 'imp', 'uniq', 'drives', 'equiv', 'who', 'addresses', 'pattern', 'category', 'magnitude', 'mag_low', 'mag_high', 'deadline', 'tab', 'advertised')
PAGE_FIELDS = {'etype': 'etype', 'erq': 'erq', 'erp': 'erp', 'topic': 'topic', 'supports': 'parent_id', 'x': 'x_id', 'y': 'y_id', 'z': 'y_id', 'typ': 'type', 'direction': 'direction', 'rowkind': 'rowkind',
               'value': 'value', 'measured': 'measured_by', 'where': 'where_found', 'if_true': 'if_true', 'if_false': 'if_false', 'latest': 'latest',
               'bridge': 'bridge', 'bottom_line': 'bottom_line', 'standalone': 'standalone', 'hook': 'hook', 'question': 'question', 'ask': 'ask', 'positivity': 'positivity', 'form': 'logical_form'}

def _get(spec, dotted):
    cur = spec
    for k in dotted.split('.'):
        cur = cur.get(k, {}) if isinstance(cur, dict) else {}
    return cur if isinstance(cur, list) else []

def normalize(specs, beliefs=None):
    """Workbook page specs -> (pages, edges). Ids are the tab numbers; edge ids are assigned in page, section, position order.
    `beliefs` is the set of tabs that are beliefs in their own right rather than claims on another page; the rest
    of the untyped pages are claims. Both kinds score identically, so this only affects how a page is labelled."""
    beliefs = beliefs or {1}
    pages, edges = [], []
    for pid in sorted(specs):
        sp = specs[pid]; kind = sp.get('kind') or ('belief' if pid in beliefs else 'claim')
        page = {'id': pid, 'kind': kind, 'text': sp.get('claim') if kind in ('interest', 'media') else (None if kind in SPECIAL else sp.get('belief'))}
        page['standalone'] = sp.get('standalone') or None
        for k, col in PAGE_FIELDS.items():
            v = sp.get(k)
            if v not in (None, '', []): page[col] = v
        pages.append(page)
        for key, section, side in TWO_SIDED:
            for i, d in enumerate(_get(sp, key)):
                if not isinstance(d, dict): continue
                e = {'id': len(edges) + 1, 'page_id': pid, 'section': section, 'side': side, 'position': i + 1}
                cid = d.get('id') if d.get('id') is not None else d.get('tab')
                if is_page(cid): e['claim_id'] = cid
                txt = d.get('text') or d.get('advertised')
                if txt and not is_page(cid): e['text'] = txt
                for k, col in (('link', 'link_id'), ('imp', 'imp_id'), ('uniq', 'uniq_id'), ('drives', 'drives_id'), ('equiv', 'equiv_id'), ('who', 'who_id'), ('addresses', 'bearing_id')):
                    if is_page(d.get(k)): e[col] = d[k]
                for k in ('pattern', 'category', 'magnitude', 'mag_low', 'mag_high', 'deadline'):
                    if d.get(k) not in (None, ''): e[k] = d[k]
                attrs = {k: v for k, v in d.items() if k not in CORE and v not in (None, '', []) and not k.startswith('_')}
                if attrs: e.setdefault('attrs', {}).update(attrs)
                edges.append(e)
        for key, label in (('disputes', 'dispute'), ('catnet', 'category')):
            v = sp.get(key)
            if isinstance(v, dict):
                for i, (t, d) in enumerate(v.items()):
                    edges.append({'id': len(edges) + 1, 'page_id': pid, 'section': label, 'side': None, 'position': i + 1, 'text': t, 'attrs': {k: x for k, x in d.items() if x}})
            elif isinstance(v, list):
                for i, t in enumerate(v):
                    if t: edges.append({'id': len(edges) + 1, 'page_id': pid, 'section': label, 'side': None, 'position': i + 1, 'text': t})
    return pages, edges

# ---------------------------------------------------------------------------------------------------------------- model
class CircularSupport(ValueError):
    """A page supports itself. A loop can hold any value at all and stay consistent, so the scorer refuses it
    by name rather than running out of stack and leaving the caller to guess why."""


class Model:
    def __init__(self, source, consts=None, edges=None):
        c = dict(CONSTS); c.update(consts or {}); self.C = c
        if isinstance(source, dict) and 'pages' in source and 'edges' in source: pages, edges = source['pages'], source['edges']
        elif isinstance(source, dict): pages, edges = normalize(source)
        else: pages = source
        self.pages = {p['id']: p for p in pages}
        self.edges = {}
        for e in edges: self.edges.setdefault(e['page_id'], []).append(e)
        self.memo = {}
        # How much this page's score has earned the right to count, in [0,1]; see confidence.py.
        # Default 1.0 leaves the scorer exactly as it was, so the zoning reference still reproduces.
        self.conf = lambda pid: 1.0
        # What-if machinery (sensitivity.py): hold a page's truth, or its confidence, at a chosen value and read
        # the whole graph again. Empty in normal operation, so this costs nothing until something asks.
        self.pinned_truth = {}
        self.pinned_conf = {}

    def rows(self, pid, section, side=None):
        return [e for e in self.edges.get(pid, []) if e['section'] == section and (side is None or e.get('side') == side)]
    def truth(self, pid, _seen=()):
        if pid in self.pinned_truth: return self.pinned_truth[pid]
        return self.evaluate(pid, _seen)['truth']
    def confidence(self, pid):
        if pid in self.pinned_conf: return self.pinned_conf[pid]
        return self.conf(pid)
    def pg(self, v, default, _seen=()): return self.truth(v, _seen) if is_page(v) else default
    def _share(self, pro, con, pid=None):
        """Truth from the weight for and against, starting from what the page rests on rather than from nothing."""
        b = self.basis(pid)
        return (pro + b['weight'] * b['p0']) / (pro + con + b['weight'])
    def basis(self, pid):
        """The page's observational prior: where its truth starts and how heavily, before its own rows count."""
        p = self.pages.get(pid) if pid is not None else None
        return evidence_prior(p or {}, self.C['K'])
    def _contrib(self, e, sign, _seen=()):
        """What a row contributes, signed: sign x (2 x Truth - 1) x Conf x Link x Imp x Uniq.

        Truth enters on the -1..+1 scale the wiki uses, so a claim argued false counts AGAINST the side it was
        filed on: ten refuted reasons to agree weaken the belief instead of padding it. A claim nobody has
        argued sits at 0.5 and contributes exactly 0, so listing a claim is worth nothing until it is argued.
        One formula for arguments, evidence and predictions alike; predictions always used this form.

        Source quality is deliberately not a factor here. It belongs to the claim, not to the place the claim
        is cited, so it sets where the claim's own page starts (evidence.py) rather than multiplying the row."""
        C = self.C
        cid = e.get('claim_id')
        return (sign * (2 * self.pg(cid, C['UNARG'], _seen) - 1) * (self.confidence(cid) if is_page(cid) else 0.0)
                * self.pg(e.get('link_id'), C['DEFLINK'], _seen) * self.pg(e.get('imp_id'), C['DEFIMP'], _seen)
                * self.pg(e.get('uniq_id'), C['DEFUNIQ'], _seen))
    @staticmethod
    def _once(rows):
        """rows: (edge, contribution) pairs; returns them with every repeat dropped. A claim page read by more than
        one row on the same page and the same side counts once, at its strongest reading, in whichever section
        that reading sits, so listing one claim five times (or as a reason and again as evidence) weighs exactly
        what listing it once does. The strongest reading rather than the first keeps the result independent of
        row order. A row with no claim page contributes 0 anyway and is left alone."""
        best, out = {}, []
        for e, v in rows:
            cid = e.get('claim_id')
            if not is_page(cid): out.append((e, v)); continue
            k = (cid, e.get('side'))
            if k not in best or abs(v) > abs(best[k][1]): best[k] = (e, v)
        return out + list(best.values())

    @staticmethod
    def _split(vals):
        """Weight for and weight against, both as magnitudes. A row lands on the side its sign puts it on, not the
        side it was filed on, so a refuted objection counts as support and a refuted reason counts against."""
        # fsum is exactly rounded, so the totals do not depend on the order the rows are added in
        pos, neg = [v for v in vals if v > 0], [v for v in vals if v < 0]
        return (math.fsum(pos) if pos else 0), (-math.fsum(neg) if neg else 0)

    def caps(self, pid, _seen=()):
        """Whether a load-bearing premise holds its conclusion down. Only once something stands behind it: a
        premise nobody has argued, that cites nothing, sits at the coin flip because nothing is known about it,
        not because it was argued to be a coin flip, and the owner's direction is that contributions count from
        the moment they are posted and are argued down from there. A premise argued to exactly 0.50, or one whose
        source says the literature is split, still caps."""
        r = self.evaluate(pid, _seen)
        if r['truth'] != 0.5: return True
        if self.basis(pid).get('classified'): return True
        return (r.get('pos', r['pro']) or 0) + (r.get('neg', r['con']) or 0) > 0

    def _reads(self, pid):
        """Every page whose truth _evaluate(pid) reads, as it reads them. A pinned page is read without being
        evaluated, so it is left out."""
        p = self.pages.get(pid)
        if p is None: return []
        kind, out = p['kind'], []
        def row(e): out.extend(e.get(k) for k in ('claim_id', 'link_id', 'imp_id', 'uniq_id'))
        if kind == 'importance':
            for e in self.rows(pid, 'interest_listing'):
                if is_page(e.get('claim_id')): out.extend((e['claim_id'], e.get('bearing_id')))
        else:
            sections = ('argument', 'impact') if kind == 'media' else ('argument',) if kind in SPECIAL else ('argument', 'evidence', 'prediction')
            for s in sections:
                for side in ('agree', 'disagree'):
                    for e in self.rows(pid, s, side): row(e)
            if kind not in SPECIAL:
                out.extend(e['claim_id'] for e in self.rows(pid, 'component')
                           if is_page(e.get('claim_id')) and str(e.get('attrs', {}).get('lb', '')).upper() == 'Y')
        return [v for v in out if is_page(v) and v not in self.pinned_truth]

    def _warm(self, pid):
        """Score everything pid rests on before pid, deepest first, with an explicit stack. Each page then finds
        what it reads already scored and goes one call deep, so a chain of pages of any length is scored without
        a Python call per page in it. Nothing here decides a number: a page on a loop is left for _evaluate to
        refuse by name, exactly as if this had not run."""
        stack, opened = [(pid, iter(self._reads(pid)))], {pid}
        while stack:
            q, todo = stack[-1]
            for r in todo:
                if r not in self.memo and r not in opened:
                    opened.add(r); stack.append((r, iter(self._reads(r)))); break
            else:
                stack.pop()
                if q != pid and q not in self.memo: self._evaluate(q)

    def evaluate(self, pid, _seen=()):
        if not _seen and pid not in self.memo: self._warm(pid)
        return self._evaluate(pid, _seen)

    def _evaluate(self, pid, _seen=()):
        # A pin is honoured here as well as in truth(), so the two entry points cannot disagree about a page's
        # score. Only the truth is held; everything else about the page is still what its own rows say.
        if pid in self.memo: return self.memo[pid]
        if pid in _seen:
            raise CircularSupport('page %s supports itself through %s' % (pid, ' -> '.join(str(p) for p in _seen + (pid,))))
        _seen = _seen + (pid,)
        C = self.C; kind = self.pages[pid]['kind']
        out = dict(pro=0.0, con=0.0, supp=0.0, weak=0.0, pred=0.0, impact=None, raw=None)
        if kind == 'importance':
            effs = [self.truth(e['claim_id'], _seen) * self.pg(e.get('bearing_id'), C['DEFLINK'], _seen) for e in self.rows(pid, 'interest_listing') if is_page(e.get('claim_id'))]
            t = max(effs) if effs else self._share(0.0, 0.0, pid)
            out.update(belief=t, truth=self.pinned_truth.get(pid, t)); self.memo[pid] = out; return out
        arg_rows = [(e, self._contrib(e, 1, _seen)) for e in self.rows(pid, 'argument', 'agree')] + [(e, self._contrib(e, -1, _seen)) for e in self.rows(pid, 'argument', 'disagree')]
        if kind in SPECIAL:
            pro, con = self._split([v for _, v in self._once(arg_rows)])
            out.update(pro=pro, con=con)
            out.update(belief=pro - con, truth=self.pinned_truth.get(pid, self._share(pro, con, pid)))
            if kind == 'media':
                imp_rows = [(e, self._contrib(e, 1, _seen)) for e in self.rows(pid, 'impact', 'agree')] + [(e, self._contrib(e, -1, _seen)) for e in self.rows(pid, 'impact', 'disagree')]
                out['impact'] = self._share(*self._split([v for _, v in self._once(imp_rows)]), pid=pid)
            self.memo[pid] = out; return out
        evid_rows = [(e, self._contrib(e, 1, _seen)) for e in self.rows(pid, 'evidence', 'agree')] + [(e, self._contrib(e, -1, _seen)) for e in self.rows(pid, 'evidence', 'disagree')]
        pred_rows = [(e, self._contrib(e, 1, _seen)) for e in self.rows(pid, 'prediction', 'agree')] + [(e, self._contrib(e, -1, _seen)) for e in self.rows(pid, 'prediction', 'disagree')]
        kept = self._once(arg_rows + evid_rows + pred_rows)
        args = [v for e, v in kept if e['section'] == 'argument']
        evid = [v for e, v in kept if e['section'] == 'evidence']
        preds = [v for e, v in kept if e['section'] == 'prediction']
        pro, con = self._split(args)
        supp, weak = self._split(evid)
        pos, neg = self._split(args + evid + preds)
        seen_for, seen_against = self._split(evid + preds)
        b = self.basis(pid)
        argued, wa, verification, wv = truth_parts(pro, con, seen_for, seen_against, b, C['K'])
        # with each part weighed by its standing the average is the one share, taken directly so that it is exact
        raw = self._share(pos, neg, pid) if PART_WEIGHTING == 'standing' else combine(argued, wa, verification, wv)
        lb = [self.truth(e['claim_id'], _seen) for e in self.rows(pid, 'component') if is_page(e.get('claim_id')) and str(e.get('attrs', {}).get('lb', '')).upper() == 'Y'
              and self.caps(e['claim_id'], _seen)]
        # A load-bearing premise holds the argument down, not the tests: an argument is no sounder than a premise
        # it needs. Its weight then comes from held_weight, which never grows with the side it would reward, so
        # more support for a reason can never lower the page and more opposition can never raise it.
        held = bool(lb) and min(lb) < argued
        validity = min(lb) if held else argued
        if held and PART_WEIGHTING == 'standing':
            p0a, wa0 = (0.5, 0.0) if b.get('grounded') else (b['p0'], b['weight'])
            wa = held_weight(validity, verification, pro, con, p0a, wa0)
        truth = combine(validity, wa, verification, wv) if held else raw
        out.update(pro=pro, con=con, supp=supp, weak=weak, pred=math.fsum(preds) if preds else 0, belief=pos - neg, truth=truth, raw=raw, pos=pos, neg=neg,
                   validity=validity, validity_argued=argued, verification=verification, w_validity=wa, w_verification=wv)
        if pid in self.pinned_truth: out['truth'] = self.pinned_truth[pid]
        self.memo[pid] = out; return out

if __name__ == '__main__':
    data = json.load(open(sys.argv[1] if len(sys.argv) > 1 else 'ise_zoning.json'))
    m = Model(data, {c['name']: c['value'] for c in data.get('constants', [])})
    for pid in sorted(m.pages):
        r = m.evaluate(pid); p = m.pages[pid]
        print(f"{pid:>4} {p['kind']:<12} truth {r['truth']:.4f}  belief {r['belief']:+.2f}" + (f"  impact {r['impact']:.4f}" if r['impact'] is not None else ''))
