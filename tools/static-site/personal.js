/* My conclusions: what follows from a reader's own answers and priorities (mine.html).

   The first half is arithmetic with no page in it, so the tests run it under node. It reads one belief's file
   (personal.py writes them) and one document of answers, and changes neither. The second half draws the page. The
   document lives in the reader's own browser and is sent nowhere. Every number is defined in
   docs/PERSONAL_CONCLUSIONS.md and on the method page. Plain ES5, no dependencies. */
(function (root) {
  'use strict';
  var VERSION = 1, RULE = 'personal-1', STORE = 'ise.my-conclusions';
  var LEVEL = 5, TOP = 10;                       /* a value nobody has weighed, and the most one can be given */
  var STRONG = 0.5, LEANS = 0.1;                 /* how far to one side the weight sits before a verdict is given */
  var ACCEPTS = 0.75, REJECTS = 0.25, PULLS = 1 / 3;   /* when an answer and the answers beneath it pull apart */
  var KEY_OK = /^[\w.~-]+(#[0-9a-f]{10})?$/;

  function map() { return Object.create(null); }
  function has(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }
  function clamp(v, lo, hi) { return v < lo ? lo : v > hi ? hi : v; }
  function num(v) { return typeof v === 'number' && isFinite(v); }
  function sum(rows, f) { var t = 0; for (var i = 0; i < rows.length; i++) t += f(rows[i]); return t; }

  /* ---------------------------------------------------------------- the reader's document */
  function fresh() {
    return {version: VERSION, rule: RULE, unanswered: 'site', answers: map(), values: {mode: 'weights', weights: map(), order: []}, serves: map()};
  }

  /* A saved document, or one somebody else sent, read into a clean one: only the fields this version knows, each
     checked. A document from a later version is refused rather than read wrong. */
  function read(raw) {
    if (!raw || typeof raw !== 'object' || !num(raw.version)) throw new Error('This is not a file of answers saved from this page.');
    if (raw.version > VERSION) throw new Error('This file was saved by a later version of this page. Reload the page and open it again.');
    var d = fresh(), a = raw.answers || {}, v = raw.values || {}, k;
    d.unanswered = raw.unanswered === 'leave' ? 'leave' : 'site';
    for (k in a) if (has(a, k) && KEY_OK.test(k) && a[k]) {
      var one = a[k].unsure === true ? {unsure: true} : num(a[k].p) ? {p: clamp(a[k].p, 0, 1)} : null;
      if (!one) continue;
      if (typeof a[k].text === 'string') one.text = a[k].text.slice(0, 600);
      if (typeof a[k].at === 'string') one.at = a[k].at.slice(0, 10);
      one.on = (Array.isArray(a[k].on) ? a[k].on : []).filter(function (x) { return typeof x === 'string' && KEY_OK.test(x); }).slice(0, 60);
      d.answers[k] = one;
    }
    d.values.mode = v.mode === 'order' ? 'order' : 'weights';
    for (k in (v.weights || {})) if (has(v.weights, k) && KEY_OK.test(k) && num(v.weights[k])) d.values.weights[k] = clamp(v.weights[k], 0, TOP);
    (Array.isArray(v.order) ? v.order : []).forEach(function (x) {
      if (typeof x === 'string' && KEY_OK.test(x) && d.values.order.indexOf(x) < 0) d.values.order.push(x);
    });
    for (k in (raw.serves || {})) if (has(raw.serves, k) && KEY_OK.test(k) && typeof raw.serves[k] === 'string' && KEY_OK.test(raw.serves[k])) d.serves[k] = raw.serves[k];
    return d;
  }

  function copy(doc) { return read(JSON.parse(JSON.stringify(doc))); }
  function withAnswer(doc, key, answer) {
    var d = {version: doc.version, rule: doc.rule, unanswered: doc.unanswered, values: doc.values, serves: doc.serves, answers: map()}, k;
    for (k in doc.answers) d.answers[k] = doc.answers[k];
    if (answer) d.answers[key] = answer; else delete d.answers[key];
    return d;
  }

  /* ---------------------------------------------------------------- what the reader values */
  /* The full order: what the reader has placed, then the rest as the list has them. */
  function ordered(doc, values) {
    var known = values.filter(function (v) { return doc.values.order.indexOf(v) < 0; });
    return doc.values.order.filter(function (v) { return values.indexOf(v) >= 0; }).concat(known);
  }

  /* My priority for each value: 1 is an even split and the average is always 1, so caring more about one value takes
     from the others and never makes every outcome weigh more. By weight: its weight over the average weight. By
     order: 2 x (n - place) / (n + 1), place counted from 0. */
  function priorities(doc, values) {
    var out = map(), n = values.length, mean;
    if (doc.values.mode === 'order') {
      ordered(doc, values).forEach(function (v, i) { out[v] = 2 * (n - i) / (n + 1); });
      return out;
    }
    function w(v) { return v in doc.values.weights ? doc.values.weights[v] : LEVEL; }
    mean = n ? sum(values, w) / n : 0;
    values.forEach(function (v) { out[v] = mean > 0 ? w(v) / mean : 0; });
    return out;
  }

  /* ---------------------------------------------------------------- what one argument is worth to this reader */
  /* The site gives a claim Truth + Argument score. A reader's answer moves along a line through three points: 0%
     is worth nothing, the site's own Truth is worth what the site gives it (never less than nothing), and 100% is
     worth 1 plus whatever the claim's own arguments add. So answering what the site already says changes nothing,
     agreeing more never lowers it, and rejecting a reason takes it away without turning it into a reason against. */
  function worth(truth, below, p) {
    var mid = Math.max(0, truth + below), top = 1 + Math.max(0, below);
    if (p <= 0) return 0;
    if (p >= 1) return top;
    if (truth <= 0) return mid + (top - mid) * p;
    if (truth >= 1) return mid * p;
    return p <= truth ? mid * p / truth : mid + (top - mid) * (p - truth) / (1 - truth);
  }

  function given(doc, key) {
    var a = doc.answers[key];
    if (!a) return {state: 'none', p: null};
    return a.unsure ? {state: 'unsure', p: 0.5} : {state: 'answered', p: a.p};
  }

  function reading(ctx, key, truth, below) {
    var g = given(ctx.doc, key);
    if (g.state !== 'none') return {state: g.state, p: g.p, value: worth(truth, below, g.p)};
    /* left out: a claim with no answer brings only what the answers beneath it bring */
    return {state: 'none', p: null, value: ctx.doc.unanswered === 'leave' ? below : truth + below};
  }

  /* Every row of a claim, with what it is worth to this reader and what it adds to the claim. */
  function rowsOf(ctx, key) {
    var n = ctx.data.nodes[key];
    if (!n) return [];
    return n.rows.map(function (r) {
      var below = scoreOf(ctx, r.claim), got = reading(ctx, r.claim, r.truth, below);
      return {claim: r.claim, side: r.side, what: r.what, text: textOf(ctx.data, r), row: r, below: below, state: got.state, p: got.p,
        value: got.value, weight: r.side * got.value * r.force};
    });
  }

  function textOf(data, r) { return r.text || (data.nodes[r.claim] || {}).text || ''; }

  /* The rule a Score is counted by, on the reader's readings: everything for less everything against, and where a
     recorded outcome settled part of a question, that part of everything filed goes to the side it came out on. */
  function settle(n, net, gross) { return n && n.rest !== undefined ? n.rest * net + n.settled * gross : net; }

  function scoreOf(ctx, key) {
    if (key in ctx.memo) return ctx.memo[key];
    if (!ctx.data.nodes[key]) return 0;
    ctx.memo[key] = 0;                           /* a claim that leads back to itself adds nothing the second time */
    var rows = rowsOf(ctx, key);
    ctx.memo[key] = settle(ctx.data.nodes[key], sum(rows, function (r) { return r.weight; }), sum(rows, function (r) { return Math.abs(r.weight); }));
    return ctx.memo[key];
  }

  /* ---------------------------------------------------------------- the conclusion */
  function part(rows, net) {
    var f = sum(rows, function (r) { return r.weight > 0 ? r.weight : 0; }), a = -sum(rows, function (r) { return r.weight < 0 ? r.weight : 0; });
    return {rows: rows, 'for': f, against: a, net: net === undefined ? f - a : net, gross: f + a};
  }

  function verdictOf(lean) {
    if (lean === null) return 'none';
    return lean >= STRONG ? 'accept' : lean >= LEANS ? 'lean-accept' : lean <= -STRONG ? 'reject' : lean <= -LEANS ? 'lean-reject' : 'close';
  }
  function sideOf(lean) { return lean === null ? 0 : lean >= LEANS ? 1 : lean <= -LEANS ? -1 : 0; }

  /* My score for a conclusion, in three parts kept apart: the reasons and evidence on its page, the beliefs the
     reader holds that lead to it, and its costs and benefits weighed by what the reader values. Only the third
     reads a priority, so what somebody wants never changes what they are taken to believe. */
  function conclude(data, doc, values, prio) {
    var ctx = {data: data, doc: doc, memo: map()}, key = data.conclusion;
    prio = prio || priorities(doc, values);
    var rows = rowsOf(ctx, key), reasons = part(rows, scoreOf(ctx, key));
    var held = part((data.from || []).map(function (c) {
      var n = data.nodes[c.claim] || {truth: 0.5}, below = scoreOf(ctx, c.claim), g = given(doc, c.claim);
      var value = g.state === 'none' ? 0 : worth(n.truth, below, g.p);
      return {claim: c.claim, side: c.side, what: 'belief', text: c.text, row: c, below: below, state: g.state, p: g.p, value: value, weight: c.side * value * c.force};
    }));
    var outcomes = part((data.outcomes || []).map(function (o) {
      var g = given(doc, o.claim), v = o.claim in doc.serves ? doc.serves[o.claim] : o.value;
      var likely = g.state === 'none' ? (doc.unanswered === 'leave' ? 0 : o.truth) : g.p;
      var pr = v === 'none' ? 0 : v && v in prio ? prio[v] : 1;
      return {claim: o.claim, side: o.side, what: o.side > 0 ? 'benefit' : 'cost', text: o.text, row: o, state: g.state, p: g.p, value: likely, serves: v || null,
        priority: pr, even: o.side * likely * o.validity * (v === 'none' ? 0 : 1), weight: o.side * likely * o.validity * pr};
    }));
    var total = reasons.net + held.net + outcomes.net, gross = reasons.gross + held.gross + outcomes.gross, lean = gross > 0 ? total / gross : null;
    return {reasons: reasons, held: held, outcomes: outcomes, total: total, gross: gross, lean: lean, verdict: verdictOf(lean), side: sideOf(lean),
      own: given(doc, key), priorities: prio, ctx: ctx};
  }

  /* Every claim an answer to would count here, once each: the claims beneath the conclusion, the beliefs that lead to
     it (and what is beneath one, once the reader holds it), and its costs and benefits. */
  function claims(data, doc) {
    var out = [], seen = map(); seen[data.conclusion] = true;
    function add(claim, text, what, truth) { if (claim in seen) return false; seen[claim] = true; out.push({claim: claim, text: text, what: what, truth: truth}); return true; }
    function walk(key) { ((data.nodes[key] || {}).rows || []).forEach(function (r) { if (add(r.claim, textOf(data, r), r.what, r.truth)) walk(r.claim); }); }
    walk(data.conclusion);
    (data.from || []).forEach(function (c) { if (add(c.claim, c.text, 'belief', (data.nodes[c.claim] || {truth: 0.5}).truth) && doc.answers[c.claim]) walk(c.claim); });
    (data.outcomes || []).forEach(function (o) { add(o.claim, o.text, o.side > 0 ? 'benefit' : 'cost', o.truth); });
    return out;
  }

  /* ---------------------------------------------------------------- what could change it, and what to look into */
  /* Swing: how far My score moves between rejecting a claim outright and accepting it outright, every other answer
     as it stands. Openness: 4 x p x (1 - p), 1 for an even split and 0 for a settled answer, where p is the reader's
     answer, or the site's Truth where there is none; 1 for a claim marked unsure. Worth looking into: the two
     multiplied, with the claims that could change the verdict first. */
  function questions(data, doc, values) {
    var now = conclude(data, doc, values), out = [];
    function judge(q, low, high) {
      q.low = low.total; q.high = high.total; q.swing = Math.abs(high.total - low.total);
      q.flips = low.verdict !== now.verdict || high.verdict !== now.verdict;
      q.lowVerdict = low.verdict; q.highVerdict = high.verdict;
      q.worth = q.swing * q.open;
      if (q.swing > 1e-9) out.push(q);
    }
    claims(data, doc).forEach(function (q) {
      var g = given(doc, q.claim), p = g.state === 'answered' ? g.p : q.truth;
      q.state = g.state; q.p = g.p; q.open = g.state === 'unsure' ? 1 : 4 * p * (1 - p);
      judge(q, conclude(data, withAnswer(doc, q.claim, {p: 0}), values), conclude(data, withAnswer(doc, q.claim, {p: 1}), values));
    });
    var used = map();
    now.outcomes.rows.forEach(function (r) { if (r.serves && r.serves !== 'none') used[r.serves] = true; });
    values.forEach(function (v) {
      if (!used[v]) return;
      var set = doc.values.mode === 'order' || v in doc.values.weights;
      judge({value: v, what: 'value', state: set ? 'answered' : 'none', open: set ? 0 : 1}, conclude(data, valued(doc, v, 0, values), values), conclude(data, valued(doc, v, TOP, values), values));
    });
    return out.sort(function (a, b) { return (b.flips && b.open > 0) - (a.flips && a.open > 0) || b.worth - a.worth || b.swing - a.swing; });
  }

  /* The document with one value at the bottom or the top of the reader's scale. */
  function valued(doc, v, w, values) {
    var d = copy(doc);
    if (d.values.mode === 'order') {
      var o = ordered(d, values).filter(function (x) { return x !== v; });
      if (w > 0) o.unshift(v); else o.push(v);
      d.values.order = o;
    } else d.values.weights[v] = w;
    return d;
  }

  /* The lowest and highest My score could be once every claim marked unsure is settled one way or the other. */
  function range(data, doc, values) {
    var low = doc, high = doc, n = 0;
    claims(data, doc).forEach(function (q) {
      if (given(doc, q.claim).state !== 'unsure') return;
      n++;
      var up = conclude(data, withAnswer(doc, q.claim, {p: 1}), values).total >= conclude(data, withAnswer(doc, q.claim, {p: 0}), values).total;
      low = withAnswer(low, q.claim, {p: up ? 0 : 1}); high = withAnswer(high, q.claim, {p: up ? 1 : 0});
    });
    if (!n) return null;
    var a = conclude(data, low, values), b = conclude(data, high, values);
    return {unsure: n, low: Math.min(a.total, b.total), high: Math.max(a.total, b.total), same: a.verdict === b.verdict};
  }

  /* ---------------------------------------------------------------- why */
  function influences(result) {
    var rows = result.reasons.rows.concat(result.held.rows, result.outcomes.rows).filter(function (r) { return Math.abs(r.weight) > 1e-9; });
    rows.sort(function (a, b) { return Math.abs(b.weight) - Math.abs(a.weight); });
    return rows.map(function (r) { return {row: r, weight: r.weight, share: result.gross > 0 ? Math.abs(r.weight) / result.gross : 0}; });
  }

  /* What each value adds here, beside what the same outcomes would add with every value weighed alike. */
  function byValue(result) {
    var at = map(), out = [];
    result.outcomes.rows.forEach(function (r) {
      if (!r.serves || r.serves === 'none') return;
      if (!at[r.serves]) { at[r.serves] = {value: r.serves, priority: r.priority, weight: 0, even: 0}; out.push(at[r.serves]); }
      at[r.serves].weight += r.weight; at[r.serves].even += r.even;
    });
    return out.sort(function (a, b) { return Math.abs(b.weight) - Math.abs(a.weight); });
  }

  /* Where answers pull apart. Three checks, each on answers the reader gave and never on the site's own readings:
     an answer to a claim against the answers given to what is filed beneath it; the reader's own view of the
     conclusion against the verdict; and a belief held against a conclusion it leads to. A flag is a question. */
  function inconsistencies(data, doc, values) {
    var now = conclude(data, doc, values), out = [], key = data.conclusion;
    for (var k in data.nodes) {
      if (k === key) continue;
      var g = given(doc, k); if (g.state !== 'answered') continue;
      var mine = rowsOf(now.ctx, k).filter(function (r) { return r.state === 'answered' && Math.abs(r.weight) > 1e-9; });
      var all = sum(mine, function (r) { return Math.abs(r.weight); }), pull = all > 0 ? sum(mine, function (r) { return r.weight; }) / all : 0;
      if (g.p >= ACCEPTS && pull <= -PULLS) out.push({kind: 'beneath', claim: k, text: data.nodes[k].text, p: g.p, pull: pull});
      if (g.p <= REJECTS && pull >= PULLS) out.push({kind: 'beneath', claim: k, text: data.nodes[k].text, p: g.p, pull: pull});
    }
    if (now.own.state === 'answered' && answered(data, doc) > 0) {
      if (now.own.p >= ACCEPTS && now.side < 0 || now.own.p <= REJECTS && now.side > 0)
        out.push({kind: 'conclusion', claim: key, text: data.nodes[key].text, p: now.own.p, lean: now.lean});
      now.held.rows.forEach(function (r) {
        if (r.state !== 'answered' || r.p < ACCEPTS || r.row.linkage < 0.5) return;
        if (r.side > 0 && now.own.p <= REJECTS || r.side < 0 && now.own.p >= ACCEPTS)
          out.push({kind: 'leads', claim: r.claim, text: r.text, side: r.side, linkage: r.row.linkage, p: r.p, own: now.own.p});
      });
    }
    return out;
  }

  function answered(data, doc) { return claims(data, doc).filter(function (q) { return doc.answers[q.claim]; }).length; }

  /* ---------------------------------------------------------------- where two readers part */
  var KIND = {finding: 'fact', prediction: 'fact', reason: 'argument', belief: 'argument', benefit: 'consequence', cost: 'consequence', value: 'value'};
  function same(a, b) { return a.state === b.state && (a.state !== 'answered' || Math.abs(a.p - b.p) < 1e-9); }

  /* Each thing two documents answer differently, with what taking the other's answer to that one thing alone would do
     to My score. The largest is what the disagreement mostly rests on, and its kind says whether it is a matter of
     fact, of argument, of what would happen, or of what the two people value. */
  function compare(data, mine, theirs, values) {
    var a = conclude(data, mine, values), b = conclude(data, theirs, values), out = [], all = claims(data, mine), seen = map();
    all.forEach(function (q) { seen[q.claim] = true; });
    claims(data, theirs).forEach(function (q) { if (!seen[q.claim]) all.push(q); });
    function put(d, r) { d.change = r.total - a.total; d.closes = a.side !== b.side && r.side === b.side; if (Math.abs(d.change) > 1e-9) out.push(d); }
    all.forEach(function (q) {
      var x = given(mine, q.claim), y = given(theirs, q.claim);
      if (same(x, y)) return;
      put({kind: KIND[q.what], what: q.what, claim: q.claim, text: q.text, truth: q.truth, mine: x, theirs: y}, conclude(data, withAnswer(mine, q.claim, theirs.answers[q.claim]), values));
    });
    values.forEach(function (v) {
      if (Math.abs(a.priorities[v] - b.priorities[v]) < 1e-9) return;
      var p = map(); values.forEach(function (x) { p[x] = a.priorities[x]; }); p[v] = b.priorities[v];
      put({kind: 'value', what: 'value', value: v, mine: a.priorities[v], theirs: b.priorities[v]}, conclude(data, mine, values, p));
    });
    (data.outcomes || []).forEach(function (o) {
      var x = mine.serves[o.claim] || o.value, y = theirs.serves[o.claim] || o.value;
      if (x === y) return;
      var d = copy(mine); if (theirs.serves[o.claim]) d.serves[o.claim] = theirs.serves[o.claim]; else delete d.serves[o.claim];
      put({kind: 'value', what: 'serves', claim: o.claim, text: o.text, mine: x, theirs: y}, conclude(data, d, values));
    });
    if (mine.unanswered !== theirs.unanswered) {
      var u = copy(mine); u.unanswered = theirs.unanswered;
      put({kind: 'argument', what: 'unanswered', mine: mine.unanswered, theirs: theirs.unanswered}, conclude(data, u, values));
    }
    out.sort(function (x, y) { return Math.abs(y.change) - Math.abs(x.change); });
    return {mine: a, theirs: b, differences: out};
  }

  /* What holding this belief adds to each conclusion it leads to, in proportion to its linkage there. */
  function leads(data, doc) {
    var ctx = {data: data, doc: doc, memo: map()}, key = data.conclusion, g = given(doc, key), below = scoreOf(ctx, key);
    var value = g.state === 'none' ? 0 : worth(data.nodes[key].truth, below, g.p);
    return (data.leads || []).map(function (c) { return {claim: c.claim, text: c.text, side: c.side, linkage: c.linkage, page: c.linkage_page, state: g.state, adds: c.side * value * c.force}; });
  }

  var api = {VERSION: VERSION, RULE: RULE, STORE: STORE, LEVEL: LEVEL, TOP: TOP, STRONG: STRONG, LEANS: LEANS, ACCEPTS: ACCEPTS, REJECTS: REJECTS, PULLS: PULLS,
    fresh: fresh, read: read, copy: copy, withAnswer: withAnswer, ordered: ordered, priorities: priorities, worth: worth, conclude: conclude, claims: claims,
    questions: questions, range: range, influences: influences, byValue: byValue, inconsistencies: inconsistencies, answered: answered, compare: compare, leads: leads};
  if (typeof module !== 'undefined') module.exports = api;
  if (!root) return;
  root.ISEPersonal = api;

  /* ================================================================ the page */
  var doc, data = null, values = [], names = map(), list = [], other = null, live = [], kept = true, files = map();
  var VERDICT = {accept: 'Accept it', 'lean-accept': 'Lean toward accepting it', close: 'Too close to call', 'lean-reject': 'Lean toward rejecting it',
    reject: 'Reject it', none: 'Nothing to go on yet'};
  var WHAT = {reason: 'Reason', finding: 'Finding', prediction: 'Prediction', belief: 'Belief', benefit: 'Benefit', cost: 'Cost', value: 'Value'};
  var KIND_WORD = {fact: 'A fact', argument: 'An argument', consequence: 'What would happen', value: 'What each of you values'};

  function $(id) { return document.getElementById(id); }
  /* Everything that came from a file is set as text, never as markup. */
  function el(tag, attrs, kids) {
    var e = document.createElement(tag), k;
    for (k in attrs || {}) {
      if (k === 'text') e.textContent = attrs[k]; else if (k === 'on') { for (var ev in attrs.on) e.addEventListener(ev, attrs.on[ev]); }
      else if (attrs[k] === true) e.setAttribute(k, ''); else if (attrs[k] !== false && attrs[k] !== null && attrs[k] !== undefined) e.setAttribute(k, attrs[k]);
    }
    (kids || []).forEach(function (c) { if (c !== null && c !== undefined && c !== '') e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }
  function fill(node, kids) { node.textContent = ''; kids.forEach(function (c) { if (c) node.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); }); }
  function signed(v) { var s = Math.abs(v) < 0.005 ? '0.00' : Math.abs(v).toFixed(2); return (v < 0 && s !== '0.00' ? '-' : '+') + s; }
  function two(v) { return v.toFixed(2); }
  function pct(v) { return Math.round(v * 100) + '%'; }
  function pageOf(key) { return key.indexOf('#') < 0 ? 'p/' + encodeURIComponent(key) + '.html' : 'p/' + encodeURIComponent(key.split('#')[0]) + '.html'; }
  function mineOf(key) { return 'mine.html?page=' + encodeURIComponent(key); }
  function link(key, text) { return el('a', {href: pageOf(key), text: text}); }
  function valueName(v) { return v === 'none' ? 'None of these' : v ? names[v] || v : 'No value named'; }
  function say(g, truth) { return g.state === 'none' ? 'not answered' + (truth === undefined ? '' : ' (Truth ' + two(truth) + ')') : g.state === 'unsure' ? 'unsure' : pct(g.p); }

  function load() {
    try { var raw = root.localStorage.getItem(STORE); doc = raw ? read(JSON.parse(raw)) : fresh(); }
    catch (e) { doc = fresh(); note(e && e.message && /version/.test(e.message) ? e.message : ''); }
  }
  function save() {
    try { root.localStorage.setItem(STORE, JSON.stringify(doc)); kept = true; }
    catch (e) { kept = false; }
    note(kept ? '' : 'This browser is not keeping your answers. Save them to a file before you close the page.');
  }
  function note(t) { var n = $('kept'); if (n) { n.textContent = t; n.hidden = !t; } }
  function today() { return new Date().toISOString().slice(0, 10); }

  function answer(key, text, a) {
    if (a) {
      a.text = text; a.at = today();
      a.on = [data.conclusion].concat(data.on[key] || []).filter(function (x, i, all) { return all.indexOf(x) === i; });
      doc.answers[key] = a;
    } else delete doc.answers[key];
    save(); refresh();
  }

  /* ---------------------------------------------------------------- one claim's controls */
  function controls(key, text, truth, label) {
    var slide = el('input', {type: 'range', min: 0, max: 100, step: 5, 'aria-label': 'How far I agree, from 0 to 100 percent: ' + text}), out = el('output', {'class': 'n'});
    var yes = el('button', {type: 'button', text: 'Accept', on: {click: function () { answer(key, text, {p: 1}); }}});
    var no = el('button', {type: 'button', text: 'Reject', on: {click: function () { answer(key, text, {p: 0}); }}});
    var un = el('button', {type: 'button', text: 'Unsure', on: {click: function () { answer(key, text, {unsure: true}); }}});
    var clear = el('button', {type: 'button', 'class': 'clear', text: 'Clear', on: {click: function () { answer(key, text, null); yes.focus(); }}});
    slide.addEventListener('input', function () { answer(key, text, {p: Number(slide.value) / 100}); });
    var said = el('div', {'class': 'src'});
    live.push(function () {
      var g = given(doc, key), a = doc.answers[key];
      slide.value = Math.round((g.state === 'answered' ? g.p : g.state === 'unsure' ? 0.5 : truth) * 100);
      slide.className = g.state === 'answered' ? '' : 'idle';
      out.textContent = g.state === 'answered' ? pct(g.p) : g.state === 'unsure' ? 'Unsure' : 'Not answered';
      yes.setAttribute('aria-pressed', g.state === 'answered' && g.p === 1); no.setAttribute('aria-pressed', g.state === 'answered' && g.p === 0);
      un.setAttribute('aria-pressed', g.state === 'unsure'); clear.hidden = g.state === 'none';
      var gap = g.state === 'answered' ? Math.round((g.p - truth) * 100) : 0, t = '';
      if (g.state === 'answered') t = 'My answer is ' + (gap ? Math.abs(gap) + ' points ' + (gap > 0 ? 'above' : 'below') : 'level with') + ' the site\u2019s Truth of ' + two(truth) + '.';
      if (a && a.text && a.text !== text) t += ' The words have changed since I answered. I answered: \u201c' + a.text + '\u201d';
      said.textContent = t; said.hidden = !t;
    });
    return el('div', {'class': 'ans', role: 'group', 'aria-label': (label || 'My answer') + ': ' + text}, [el('span', {'class': 'btns'}, [yes, no, un]), slide, out, clear, said]);
  }

  function fact(word, v) { return el('span', {'class': 'f'}, [el('span', {'class': 'w', text: word + ' '}), el('span', {'class': 'n', text: v})]); }

  /* One reason, finding or prediction: its words, the figures the site gives it, the reader's answer, what it adds, and
     what is argued beneath it, opened on demand so a reader can work back from the conclusion as far as they like. */
  function argument(parent, r, depth) {
    var n = data.nodes[r.claim], text = textOf(data, r), adds = el('span', {'class': 'n sc'}), below = el('span', {'class': 'n'});
    var line = [fact('Truth', two(r.truth))];
    if (n && n.validity !== undefined) line.push(fact('Logical validity', two(n.validity)), fact('Verification', two(n.verification)));
    line.push(el('span', {'class': 'f'}, [el('span', {'class': 'w', text: 'Argument score '}), below]), fact('Linkage', two(r.linkage)), fact('Importance', two(r.importance)), fact('Uniqueness', two(r.uniqueness)));
    if (r.strength) line.push(fact('Strength', two(r.strength)));
    line.push(el('span', {'class': 'r'}, [el('span', {'class': 'f'}, [el('span', {'class': 'w', text: 'My total score '}), adds])]));
    var kids = [el('div', {'class': 'cl'}, [el('span', {'class': 'tk', text: WHAT[r.what]}), ' ', link(r.claim, text)]), el('div', {'class': 'fx'}, line)];
    if (n && n.votes && n.votes[0] + n.votes[1]) kids.push(el('div', {'class': 'src', text: 'Other readers\u2019 votes: ' + 'feels true ' + n.votes[0] + ', feels false ' + n.votes[1] + '. A vote says what feels true and is counted nowhere here.'}));
    kids.push(controls(r.claim, text, r.truth));
    if (n && n.rows.length && depth < 12) {
      var inner = el('div', {'class': 'nest'}), d = el('details', {}, [el('summary', {text: 'What is argued beneath it'}), inner]), built = false;
      d.addEventListener('toggle', function () { if (d.open && !built) { built = true; sides(inner, r.claim, depth + 1); refresh(); } });
      kids.push(d);
    }
    live.push(function (now) {
      var got = null; rowsOf(now.ctx, parent).forEach(function (x) { if (x.claim === r.claim && x.side === r.side) got = x; });
      adds.textContent = got ? signed(got.weight) : ''; below.textContent = got ? signed(got.below) : '';
    });
    return el('div', {'class': 'item'}, kids);
  }

  function pair(left, right, l, r) {
    var out = [];
    if (left.length) out.push(el('div', {'class': 'side agree'}, [el('h3', {text: l})].concat(left)));
    if (right.length) out.push(el('div', {'class': 'side disagree'}, [el('h3', {text: r})].concat(right)));
    return el('div', {'class': 'sides'}, out);
  }
  function sides(into, key, depth) {
    var rows = data.nodes[key].rows.slice().sort(function (a, b) { return b.truth * b.force - a.truth * a.force; });
    function on(s) { return rows.filter(function (r) { return r.side === s; }).map(function (r) { return argument(key, r, depth); }); }
    fill(into, [pair(on(1), on(-1), 'Reasons to agree', 'Reasons to disagree')]);
  }

  function heldBox(c) {
    var n = data.nodes[c.claim], adds = el('span', {'class': 'n sc'});
    live.push(function (now) { now.held.rows.forEach(function (x) { if (x.claim === c.claim) adds.textContent = x.state === 'none' ? 'not counted until I answer' : signed(x.weight); }); });
    var linkage = c.linkage_page ? el('span', {'class': 'f'}, [el('span', {'class': 'w', text: 'Linkage '}), el('a', {'class': 'n', href: pageOf(c.linkage_page), text: two(c.linkage)})]) : fact('Linkage', two(c.linkage) + ', not argued yet');
    return el('div', {'class': 'item'}, [el('div', {'class': 'cl'}, [link(c.claim, c.text)]),
      el('div', {'class': 'fx'}, [fact('Truth', two(n.truth)), linkage, fact('Importance', two(c.importance)), el('span', {'class': 'r'}, [el('span', {'class': 'f'}, [el('span', {'class': 'w', text: 'My total score '}), adds])])]),
      controls(c.claim, c.text, n.truth), el('div', {'class': 'src'}, [el('a', {href: mineOf(c.claim), text: 'Work out this belief from its own reasons'})])]);
  }

  function outcomeBox(o) {
    var adds = el('span', {'class': 'n sc'}), pr = el('span', {'class': 'n'}), pick = el('select', {'aria-label': 'The value this counts toward: ' + o.text});
    if (!o.value) pick.appendChild(el('option', {value: '', text: 'No value named'}));
    values.concat(['none']).forEach(function (v) { pick.appendChild(el('option', {value: v, text: valueName(v)})); });
    pick.addEventListener('change', function () { if (pick.value === (o.value || '')) delete doc.serves[o.claim]; else doc.serves[o.claim] = pick.value; save(); refresh(); });
    live.push(function (now) { now.outcomes.rows.forEach(function (x) { if (x.claim === o.claim && x.side === o.side) { adds.textContent = signed(x.weight); pr.textContent = two(x.priority); pick.value = x.serves || ''; } }); });
    var kids = [el('div', {'class': 'cl'}, [link(o.claim, o.text)])];
    if (o.interest) kids.push(el('div', {'class': 'src'}, ['Who gains or pays: ', link(o.interest.page, o.interest.text), o.label ? ' The interest names its value as ' + o.label + '.' : '']));
    if (o.size) kids.push(el('div', {'class': 'src', text: 'Estimate: ' + o.size}));
    kids.push(el('div', {'class': 'fx'}, [fact('Truth', two(o.truth)), fact('Validity', two(o.validity)), el('span', {'class': 'f'}, [el('span', {'class': 'w', text: 'My priority '}), pr]),
      el('span', {'class': 'r'}, [el('span', {'class': 'f'}, [el('span', {'class': 'w', text: 'My total score '}), adds])])]));
    kids.push(el('div', {'class': 'ans'}, [el('label', {}, ['Counts toward ', pick])]), controls(o.claim, o.text, o.truth, 'How likely I think it is'));
    return el('div', {'class': 'item'}, kids);
  }

  /* ---------------------------------------------------------------- the reader's values */
  function drawValues(focus) {
    var box = $('value-list'), n = values.length, rank = doc.values.mode === 'order', order = rank ? ordered(doc, values) : values, meanings = root.ISE_MEANINGS || {};
    [].forEach.call(document.querySelectorAll('input[name=how]'), function (i) { i.checked = i.value === doc.values.mode; });
    var out = order.map(function (v, i) {
      var pr = el('output', {'class': 'n'}), ctl;
      if (rank) {
        var move = function (by) { return function () { var o = order.slice(), j = i + by; if (j < 0 || j >= n) return; o.splice(i, 1); o.splice(j, 0, v); doc.values.order = o; save(); drawValues(v + (by < 0 ? ':up' : ':down')); refresh(); }; };
        ctl = [el('button', {type: 'button', id: v + ':up', disabled: i === 0, 'aria-label': 'Move ' + names[v] + ' up', text: '\u2191', on: {click: move(-1)}}), el('button', {type: 'button', id: v + ':down', disabled: i === n - 1, 'aria-label': 'Move ' + names[v] + ' down', text: '\u2193', on: {click: move(1)}})];
      } else {
        var s = el('input', {type: 'range', min: 0, max: TOP, step: 1, 'aria-label': 'How much ' + names[v] + ' matters to me, from 0 to ' + TOP});
        s.value = v in doc.values.weights ? doc.values.weights[v] : LEVEL;
        var w = el('span', {'class': 'n', text: s.value});
        s.addEventListener('input', function () { doc.values.weights[v] = Number(s.value); w.textContent = s.value; save(); refresh(); });
        ctl = [s, w];
      }
      valueLive.push(function (now) { pr.textContent = 'My priority ' + two(now.priorities[v]); });
      return el('div', {'class': 'val'}, [el('strong', {text: (rank ? (i + 1) + '. ' : '') + names[v]}), el('span', {'class': 'ans'}, ctl), pr, meanings[v] ? meanings[v].cloneNode(true) : null]);
    });
    valueLive = valueLive.slice(-order.length);
    fill(box, out);
    if (focus) { var f = document.getElementById(focus); if (f && f.disabled) f = document.getElementById(focus.replace(/:(up|down)$/, function (m) { return m === ':up' ? ':down' : ':up'; })); if (f) f.focus(); }
  }
  var valueLive = [];

  /* ---------------------------------------------------------------- what changes with every answer */
  function row(kids) { return el('li', {}, kids); }
  function listOf(items, none) { return items.length ? el('ul', {'class': 'gaps'}, items) : el('p', {'class': 'src', text: none}); }
  function phrase(v) { return VERDICT[v].charAt(0).toLowerCase() + VERDICT[v].slice(1); }
  function qName(q) { return q.value ? 'How much ' + names[q.value] + ' matters to me' : q.text; }
  function qLink(q) { return q.value ? el('a', {href: '#values', text: qName(q)}) : link(q.claim, q.text); }

  function refresh() {
    if (!values.length) return;
    var now = data ? conclude(data, doc, values) : {priorities: priorities(doc, values)};
    valueLive.forEach(function (f) { f(now); });
    if (!data) return;
    live.forEach(function (f) { f(now); });
    var n = answered(data, doc), qs = questions(data, doc, values), r = range(data, doc, values), leave = doc.unanswered === 'leave';
    $('verdict').textContent = VERDICT[now.verdict];
    $('basis').textContent = n ? 'Worked out from ' + n + ' of my answers' + (leave ? ' and nothing else.' : '; the site\u2019s own scores stand in for what I have not answered.')
      : leave ? 'I have not answered anything here yet.' : 'I have not answered anything here yet, so this is the site\u2019s own reading with every value weighed alike.';
    var bar = $('bar'), share = now.gross > 0 ? (now.gross + now.total) / (2 * now.gross) : 0.5;
    bar.style.setProperty('--for', (share * 100).toFixed(1) + '%');
    bar.setAttribute('aria-label', now.gross > 0 ? pct(share) + ' of the weight is for it and ' + pct(1 - share) + ' against it' : 'nothing counts yet');
    var parts = [['My score', signed(now.total)], ['How strongly it follows', now.lean === null ? '' : pct(Math.abs(now.lean)) + (now.lean < 0 ? ' toward rejecting it' : ' toward accepting it')],
      ['Reasons and evidence', signed(now.reasons.net) + '. The site\u2019s Score, which counts these alone, is ' + signed(data.score) + '.']];
    if (data.from.length) parts.push(['Beliefs that lead here', signed(now.held.net)]);
    if (data.outcomes.length) parts.push(['Costs and benefits', signed(now.outcomes.net) + ', weighed by what I value']);
    if (r) parts.push(['Once I settle what I am unsure of', 'My score lands between ' + signed(r.low) + ' and ' + signed(r.high) + (r.same ? ', and the verdict stays the same.' : ', so the verdict could change.')]);
    var dl = []; parts.forEach(function (p) { if (p[1]) dl.push(el('dt', {text: p[0]}), el('dd', {text: p[1]})); }); fill($('parts'), dl);

    fill($('influences'), [listOf(influences(now).slice(0, 6).map(function (x) { return row([el('b', {'class': 'n', text: signed(x.weight)}), ' ' + WHAT[x.row.what] + ': ', link(x.row.claim, x.row.text), ' (' + pct(x.share) + ' of the weight)']); }), 'Nothing counts yet.')]);
    var bv = byValue(now);
    fill($('by-value'), [listOf(bv.map(function (x) { return row([el('b', {'class': 'n', text: signed(x.weight)}), ' ' + valueName(x.value) + ', My priority ' + two(x.priority) + '. With every value weighed alike it would be ' + signed(x.even) + '.']); }),
      data.outcomes.length ? 'No cost or benefit here counts toward a value.' : 'No costs or benefits are filed for this belief, so what I value does not move it.')]);
    var unsure = qs.filter(function (q) { return q.state === 'unsure'; }), open = qs.filter(function (q) { return q.state === 'none' && !q.value && q.open >= 0.96; }).slice(0, 5);
    fill($('unsure'), [listOf(unsure.map(function (q) { return row([link(q.claim, q.text), ' My score is ' + signed(q.low) + ' if it is false and ' + signed(q.high) + ' if it is true.']); }), 'I have not marked anything unsure.'),
      open.length ? el('p', {'class': 'src', text: 'Not answered, and close to even on the site:'}) : null, open.length ? listOf(open.map(function (q) { return row([link(q.claim, q.text), ' (Truth ' + two(q.truth) + ')']); }), '') : null]);
    var flips = qs.filter(function (q) { return q.flips; }).slice(0, 6);
    fill($('flips'), [listOf(flips.map(function (q) {
      var low = q.lowVerdict !== now.verdict, t = q.value ? '.' + (low ? ' At nothing: ' + phrase(q.lowVerdict) + '.' : '') + (q.highVerdict !== now.verdict ? ' At the most: ' + phrase(q.highVerdict) + '.' : '')
        : (low ? ' If it is false: ' + phrase(q.lowVerdict) + '.' : '') + (q.highVerdict !== now.verdict ? ' If it is true: ' + phrase(q.highVerdict) + '.' : '');
      return row([qLink(q), t]);
    }), 'No single answer would change the verdict.')]);
    fill($('apart'), [listOf(inconsistencies(data, doc, values).map(function (x) {
      if (x.kind === 'conclusion') return row(['My own view of the conclusion is ' + pct(x.p) + ', and my answers add up to: ' + phrase(now.verdict) + '.']);
      if (x.kind === 'leads') return row(['I accept ', link(x.claim, x.text), ' It ' + (x.side > 0 ? 'supports' : 'weakens') + ' this conclusion with a Linkage of ' + two(x.linkage) + ', and my own view of the conclusion is ' + pct(x.own) + '.']);
      return row(['I ' + (x.p >= ACCEPTS ? 'accept' : 'reject') + ' ', link(x.claim, x.text), ' My answers to the arguments beneath it point the other way.']);
    }), 'None of my answers pull against each other here.')]);

    var ask = qs.filter(function (q) { return q.open > 0 && q.worth > 1e-9; }).slice(0, 8);
    fill($('ask'), [ask.length ? el('ol', {'class': 'sibs'}, ask.map(function (q) {
      return row([qLink(q), el('div', {'class': 'src', text: (q.value ? 'A value' : WHAT[q.what]) + '. It moves My score by up to ' + two(q.swing) + (q.flips ? ' and could change the verdict.' : '.')})]);
    })) : el('p', {'class': 'src', text: 'Every answer here is settled at 0% or 100%.'})]);
    drawLeads(); drawCompare(); drawReach();
  }

  function drawLeads() {
    var rows = leads(data, doc).sort(function (a, b) { return b.linkage - a.linkage; }), box = $('leads');
    $('leads-part').hidden = !rows.length;
    if (!rows.length) return;
    fill(box, rows.map(function (c) {
      var v = el('span', {'class': 'src'});
      get(c.claim).then(function (d) { v.textContent = 'On my answers: ' + phrase(conclude(d, doc, values).verdict) + '.'; }).catch(function () {});
      return el('div', {'class': 'item'}, [el('div', {'class': 'cl'}, [el('a', {href: mineOf(c.claim), text: c.text})]),
        el('div', {'class': 'fx'}, [el('span', {'class': 'f', text: c.side > 0 ? 'Supports it' : 'Weakens it'}),
          c.page ? el('span', {'class': 'f'}, [el('span', {'class': 'w', text: 'Linkage '}), el('a', {'class': 'n', href: pageOf(c.page), text: two(c.linkage)})]) : fact('Linkage', two(c.linkage) + ', not argued yet'),
          el('span', {'class': 'r'}, [el('span', {'class': 'f'}, [el('span', {'class': 'w', text: 'What my view adds there '}), el('span', {'class': 'n sc', text: c.state === 'none' ? 'nothing until I give it' : signed(c.adds)})])])]), v]);
    }));
  }

  function drawCompare() {
    var them = other || fresh(), got = compare(data, doc, them, values), who = other ? 'the other person' : 'the site';
    $('with').textContent = 'I am compared with ' + (other ? 'the answers in the file I opened.' : 'the site: its own Truth for every argument, and every value weighed alike.');
    $('site-again').hidden = !other;
    fill($('differ'), [el('p', {}, ['On my answers: ' + phrase(got.mine.verdict) + ' (' + signed(got.mine.total) + '). For ' + who + ': ' + phrase(got.theirs.verdict) + ' (' + signed(got.theirs.total) + ').']),
      got.differences.length ? el('ol', {'class': 'sibs'}, got.differences.slice(0, 10).map(function (d) {
        var head, said;
        if (d.what === 'value') { head = el('a', {href: '#values', text: names[d.value]}); said = 'My priority ' + two(d.mine) + ', theirs ' + two(d.theirs); }
        else if (d.what === 'unanswered') { head = el('a', {href: '#result', text: 'Whether arguments with no answer count'}); said = 'We count them differently'; }
        else if (d.what === 'serves') { head = link(d.claim, d.text); said = 'I count it toward ' + valueName(d.mine) + ', they count it toward ' + valueName(d.theirs); }
        else { head = link(d.claim, d.text); said = 'My answer: ' + say(d.mine, d.truth) + '. ' + (other ? 'Theirs: ' + say(d.theirs, d.truth) : 'Truth on the site: ' + two(d.truth)); }
        return row([head, el('div', {'class': 'src', text: KIND_WORD[d.kind] + '. ' + said + '. Taking their answer to this alone would move My score by ' + signed(d.change) + (d.closes ? ' and end the disagreement.' : '.')})]);
      })) : el('p', {'class': 'src', text: 'Nothing I have said here differs from ' + who + '.'})]);
  }

  /* Every conclusion an answer reaches, each worked out by the same rule. */
  function drawReach() {
    var keys = [], k;
    for (k in doc.answers) (doc.answers[k].on || []).forEach(function (b) { if (keys.indexOf(b) < 0) keys.push(b); });
    keys = keys.filter(function (b) { return list.some(function (x) { return x.key === b; }); }).slice(0, 40);
    $('reach-part').hidden = !keys.length;
    Promise.all(keys.map(function (b) { return get(b).then(function (d) { return {key: b, d: d}; }).catch(function () { return null; }); })).then(function (all) {
      var rows = all.filter(Boolean).map(function (x) { return {key: x.key, text: x.d.nodes[x.key].text, r: conclude(x.d, doc, values), n: answered(x.d, doc)}; });
      rows.sort(function (a, b) { return Math.abs(b.r.lean || 0) - Math.abs(a.r.lean || 0); });
      fill($('reach'), rows.map(function (x) {
        return el('div', {'class': 'item'}, [el('div', {'class': 'cl'}, [el('a', {href: mineOf(x.key), text: x.text})]),
          el('div', {'class': 'src', text: VERDICT[x.r.verdict] + '. My score ' + signed(x.r.total) + '. Answers of mine that count here: ' + x.n + '.'})]);
      }));
    });
  }

  function get(key) {
    if (!files[key]) files[key] = root.fetch('mine/' + encodeURIComponent(key) + '.json').then(function (r) { if (!r.ok) throw new Error('missing'); return r.json(); })
      .then(function (d) { if (d.version > VERSION) throw new Error('later'); return d; });
    return files[key];
  }

  function open(key) {
    return get(key).then(function (d) {
      data = d; live = []; other = null;
      var n = d.nodes[d.conclusion];
      fill($('conclusion'), [link(d.conclusion, n.text)]);
      document.title = 'My conclusions: ' + n.text;
      fill($('own'), [controls(d.conclusion, n.text, n.truth, 'My own view of the conclusion')]);
      if (n.rows.length) sides($('tree'), d.conclusion, 0); else fill($('tree'), []);
      $('arguments').hidden = !n.rows.length;
      fill($('held'), d.from.map(heldBox)); $('held-part').hidden = !d.from.length;
      function out(s) { return d.outcomes.filter(function (o) { return o.side === s; }).map(outcomeBox); }
      fill($('outcomes'), [pair(out(1), out(-1), 'Potential benefits', 'Potential costs')]); $('outcomes-part').hidden = !d.outcomes.length;
      [].forEach.call(document.querySelectorAll('[data-needs=conclusion]'), function (e) { e.hidden = false; });
      $('start').hidden = true; refresh();
    }).catch(function () { $('found').textContent = 'There is no belief at that address. Find one by its words above.'; });
  }

  function find() {
    var q = $('find').value.toLowerCase().split(/\s+/).filter(Boolean), box = $('found');
    if (!q.length) { fill(box, []); return; }
    var hits = list.filter(function (b) { var t = b.text.toLowerCase(); return q.every(function (w) { return t.indexOf(w) >= 0; }); }).slice(0, 12);
    fill(box, [hits.length ? el('ul', {'class': 'links'}, hits.map(function (b) { return row([el('a', {href: mineOf(b.key), text: b.text})]); })) : el('span', {text: 'No belief has all of those words.'})]);
  }

  function fromFile(input, then) {
    var f = input.files && input.files[0]; if (!f) return;
    if (f.size > 4e6) { note('That file is too large to be a file of answers.'); return; }
    f.text().then(function (t) { var d; try { d = read(JSON.parse(t)); } catch (e) { note(e instanceof SyntaxError ? 'This is not a file of answers saved from this page.' : e.message); return; } note(''); then(d); });
    input.value = '';
  }

  function wire() {
    if (!$('mine-app')) return;
    $('mine-app').hidden = false; load();
    root.ISE_MEANINGS = {}; [].forEach.call(document.querySelectorAll('#meanings [data-value]'), function (e) { root.ISE_MEANINGS[e.getAttribute('data-value')] = e; });
    $('find').addEventListener('input', find);
    [].forEach.call(document.querySelectorAll('input[name=how]'), function (i) { i.addEventListener('change', function () {
      if (i.value === 'order' && !doc.values.order.length) { var p = priorities(doc, values); doc.values.order = values.slice().sort(function (a, b) { return p[b] - p[a] || values.indexOf(a) - values.indexOf(b); }); }
      doc.values.mode = i.value; save(); drawValues(); refresh(); }); });
    $('unanswered').checked = doc.unanswered === 'leave';
    $('unanswered').addEventListener('change', function () { doc.unanswered = $('unanswered').checked ? 'leave' : 'site'; save(); refresh(); });
    $('save').addEventListener('click', function () {
      var a = el('a', {href: URL.createObjectURL(new Blob([JSON.stringify(doc, null, 1)], {type: 'application/json'})), download: 'my-conclusions.json'});
      document.body.appendChild(a); a.click(); a.remove();
    });
    $('open').addEventListener('change', function () { fromFile($('open'), function (d) { doc = d; save(); $('unanswered').checked = doc.unanswered === 'leave'; drawValues(); refresh(); }); });
    $('compare-file').addEventListener('change', function () { fromFile($('compare-file'), function (d) { other = d; if (data) drawCompare(); }); });
    $('site-again').addEventListener('click', function () { other = null; drawCompare(); });
    $('forget').addEventListener('click', function () {
      if (!root.confirm('Remove every answer and priority kept in this browser?')) return;
      doc = fresh(); try { root.localStorage.removeItem(STORE); } catch (e) { /* nothing was kept */ }
      $('unanswered').checked = false; drawValues(); refresh();
    });
    root.addEventListener('storage', function (e) { if (e.key === STORE) { load(); drawValues(); refresh(); } });
    root.fetch('mine/index.json').then(function (r) { return r.json(); }).then(function (d) {
      list = d.beliefs; values = d.values.map(function (v) { names[v.key] = v.name; return v.key; });
      drawValues(); refresh();
      var key = new URLSearchParams(root.location.search).get('page');
      if (key) return open(key);
    }).catch(function () { note('The list of beliefs did not load. Reload the page to try again.'); });
  }
  if (document.readyState !== 'loading') wire(); else document.addEventListener('DOMContentLoaded', wire);
})(typeof window !== 'undefined' ? window : null);
