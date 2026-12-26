/* A topic file downloaded from Ameliorate, turned into a Reason Outline (outline.html#ameliorate). ameliorate.py writes
   a belief as a topic file; this reads one back, so a belief can be worked on there and what was added comes home.

   The file is read in the reader's browser and sent nowhere: this puts text in a box, and the reader words it and posts
   it through the outline form, so the duplicate check, the standing-on-its-own check and a person's review all still
   apply. It decides nothing and moves no score.

   What a box there becomes here:

     a solution, or a custom box named Belief       a belief (a problem, when the topic has neither)
     a benefit, a detriment it leads to             a benefit, a cost
     an obstacle, a mitigation                      an obstacle, a compromise
     a support, a critique of a box                 a reason to agree, to disagree with that box's claim
     a support, a critique of a line to a box       the same, under Linkage: on that row
     new words on a claim of this site's            a Correction: request on that claim's page
     a fact, with its source                        a line held back with two slashes, because a fact there has no side
     anything else, and every note                  said the same way, so nothing typed there is dropped without a word

   Ameliorate gives every box and line a new id when it opens a file, so an id cannot say what came from here. Notes
   survive, so ameliorate.py writes into them. A box's hold its sentence and then one line that starts with FROM: its
   page's address and a mark, the sentence's length and a sum of its letters. The mark says whether the box still has its
   words, and finds the sentence among whatever a person typed around it. A line's notes say what it was listed as (HERE,
   then LISTED). A box or line is known by these and never by its type, its color or its place, all of which a person can
   change, and a row a line says is listed is never written again.

   Whatever is not filed is said: whole() and notes() record what has been written, and the sweep at the end lists the
   rest. Plain ES5, no dependencies; loads under node for the tests. */
(function (root) {
  'use strict';
  var HERE = 'Listed on the Idea Stock Exchange ', FROM = 'On the Idea Stock Exchange';
  var LISTED = {benefit: 'as a benefit', detriment: 'as a cost', obstacle: 'as an obstacle for supporters',
    'obstacle against': 'as an obstacle for opponents', mitigation: 'as a compromise', support: 'for the claim it points to', critique: 'against the claim it points to'};
  var SIGNED = FROM + '(?:: https:\\/\\/(?:myklob\\.github\\.io\\/ideastockexchange|(?:www\\.)?ideastockexchange\\.org)\\/beliefs\\/p\\/([a-z0-9][a-z0-9-]*)\\.html(?=\\s|$))?' +
    '(?: \\(keep this line: (belief )?(\\d+\\.[0-9a-f]+)\\))?';
  var LABEL = {benefit: '+ Benefit', detriment: '- Cost', obstacle: '+ Obstacle', 'obstacle against': '- Obstacle', mitigation: 'Compromise'};
  var AS = {benefit: 'a benefit', detriment: 'a cost', obstacle: 'an obstacle', mitigation: 'a compromise', '+': 'a reason to agree', '-': 'a reason to disagree'};
  var LINES = {support: 'supports', critique: 'critiques'};
  /* the lines ameliorate.py draws for each listing, so a line given another type there can be told */
  var DRAWN = {benefit: ['causes', 'relatesTo'], detriment: ['causes', 'relatesTo'], obstacle: ['impedes', 'relatesTo'], mitigation: ['relatesTo'],
    support: ['supports'], critique: ['critiques']};
  var REACH = ['causes', 'has', 'accomplishes'];      /* lines that lead from an action to what follows from it */
  var KINDS = {cause: 'Cause', problem: 'Problem', criterion: 'Criterion', solutionComponent: 'Part of a solution', benefit: 'Benefit', effect: 'Effect',
    detriment: 'Detriment', solution: 'Solution', obstacle: 'Obstacle', mitigationComponent: 'Part of a mitigation', mitigation: 'Mitigation', question: 'Question',
    answer: 'Answer', fact: 'Fact', source: 'Source', support: 'Support', critique: 'Critique', custom: 'Custom'};
  var BLANK = 'new node';                             /* what Ameliorate writes in a box until somebody types in it */
  var CUT = 200;                                      /* the most letters it holds in a box (ameliorate.TEXT) */
  var CLAIM = /^".*" is an important .* in this topic$|^[^"]+ ".*" [a-z ]+ [^"]+ ".*"$|^".*\.\.\.$/;     /* the words it writes itself for the claim that a box or a line matters, or that ameliorate.py cut short */
  var ABOUT = /From the Idea Stock Exchange: \S+ Left out: [^.]*\./;                          /* the topic's description, as this site writes it */
  /* small words two sentences can differ by and still say one thing. A word that denies is never one of them */
  var SMALL = /^(?:the|a|an|of|to|in|on|and|or|that|is|are|be|been|being|would|should|could|for|from|it|its|they|their|them|by|with|as|at|this|these|those|was|were|has|have|had|but|than|then|so|if|when|there|here|about|will|shall|do|does|did)$/;
  var OLD = 'This file was saved by a version of Ameliorate whose files are laid out differently. Open it in Ameliorate, download it again and choose the new file.';

  /* The characters nobody can see go first, as the outline's reader takes them out: one in front of a dash would hide it. */
  function clean(s) {
    return String(s === null || s === undefined ? '' : s).replace(/[\x00-\x08\x0e-\x1f\x7f\u180e\u200b\u2060\ufeff\ufffe\uffff]/g, '').replace(/\s+/g, ' ').trim();
  }

  /* The first web address in some words, without the full stop or the bracket that follows it in a sentence. A page of
     this site is not where a claim was read, so its address stays among the notes. */
  function address(w) {
    var m = /https?:\/\/[^\s<>"']+/i.exec(clean(w)), a = m ? m[0] : '', last;
    while (a) {
      last = a.charAt(a.length - 1);
      if ('.,;:!?'.indexOf(last) < 0 && !(last === ')' && a.split(')').length > a.split('(').length) && !(last === ']' && a.split(']').length > a.split('[').length)) break;
      a = a.slice(0, -1);
    }
    return /\/\/(?:myklob\.github\.io|(?:www\.)?ideastockexchange\.org)\//i.test(a) ? '' : a.replace(/\|/g, '%7C');     /* a row's details are stored with | between them */
  }

  /* Words the outline's reader could take for a mark, a label or an address get a backslash, which it drops
     (outline_print.escape). It moves one address out of a line's words into Address:, so words with an address keep it
     when the line has an Address: of its own (more) or when there are two. */
  function safe(w, more) {
    var at = w.indexOf(': '), sites = w.match(/(?:https?:\/\/|www\.)\S/gi) || [];
    if (at < 0 && w.charAt(w.length - 1) === ':') at = w.length - 1;
    if (sites.length > (more ? 0 : 1) || /myklob\.github\.io/i.test(w) || w.indexOf('\uff1a') >= 0) return '\\' + w;
    return /^[\\[\]@+\-_<>*\u2022\u00b7\/.=#\u2010-\u2015\u2212\u2795\u2796\uff0b|`]/.test(w) || /^\d+[.)] /.test(w) || /^(https?:\/\/|www\.|myklob\.github\.io)/i.test(w) || at >= 0 ? '\\' + w : w;
  }

  function words(node) { var w = clean(node.data.text); return w === BLANK ? '' : w; }

  /* The words as a sentence, and the words two sentences are compared by. */
  function tidy(w) {
    if (!w) return '';
    if (!/^[a-z][A-Z]/.test(w)) w = w.charAt(0).toUpperCase() + w.slice(1);
    return /[.!?\u2026\u3002\uff01\uff1f\u061f\u0964]["'\u201d\u2019)]*$/.test(w) ? w : w + '.';
  }
  function norm(w) {
    w = clean(w).toLowerCase();
    return w.replace(/[^a-z0-9\u0080-\uffff]+/g, ' ').split(' ').filter(function (x) { return x && !SMALL.test(x); }).join(' ') || w;
  }

  /* A sentence's mark, as ameliorate.mark writes it: its length and a sum of its letters. */
  function mark(w) {
    for (var h = 0, i = 0; i < w.length; i++) h = (h * 31 + w.charCodeAt(i)) % 4294967296;
    return w.length + '.' + h.toString(16);
  }

  /* What a box's notes say of where it came from: whether it did, its page's key, whether it is the belief the file is
     about, its mark, the sentence it had here where the notes still hold it, and whatever else they hold (more). */
  function origin(node) {
    var all = clean(node.data.notes), o = {here: false, key: null, belief: false, mark: '', was: '', more: all}, re = new RegExp(SIGNED, 'g'), m, n, i;
    do m = re.exec(all); while (m && !m[1] && !m[3]);
    if (!m) return o;
    o.here = true; o.key = m[1] ? m[1].toLowerCase() : null; o.belief = !!m[2]; o.mark = (m[3] || '').toLowerCase();
    o.more = clean(all.slice(0, m.index) + ' ' + all.slice(m.index + m[0].length));
    n = parseInt(o.mark, 10) || 0;
    for (i = 0; n && i + n <= o.more.length; i++) {
      if (mark(o.more.substr(i, n)) !== o.mark) continue;
      o.was = o.more.substr(i, n); o.more = clean(o.more.slice(0, i) + ' ' + o.more.slice(i + n));
      break;
    }
    return o;
  }

  /* A sentence longer than a box holds is cut there and ends in three dots. What follows the point it was cut at, for a
     box a person changed nearer its start; null when its last two words are not the ones the cut came after. */
  function isCut(w) { return /\.\.\.$/.test(w); }
  function ending(w, was) {
    var last = w.slice(0, -3).split(' ').slice(-2).join(' '), at = isCut(w) && was.length > CUT && last ? was.lastIndexOf(last, CUT) : -1;
    return at > CUT / 2 ? was.slice(at + last.length) : null;
  }

  /* The name a person gave a box in place of its type, and what a box is called there. */
  function called(node) { var c = clean(node.data.customType); return node.type === 'custom' || c.toLowerCase() === (KINDS[node.type] || '').toLowerCase() ? '' : c; }
  function kindOf(node) { return clean(node.data.customType) || KINDS[node.type] || clean(node.type); }
  function an(w) { return (/^[aeiou]/i.test(w) ? 'an ' : 'a ') + w; }

  /* What a line was listed as here, or null for a line a person drew; and what a person wrote in its notes. */
  function listedAs(edge) {
    var notes = clean(edge.data.notes);
    for (var k in LISTED) if (notes.indexOf(HERE + LISTED[k] + '.') >= 0) return k;
    return null;
  }
  function ours(edge) { return listedAs(edge) !== null; }
  function lineNotes(edge) { var k = listedAs(edge), notes = clean(edge.data.notes); return k ? clean(notes.replace(HERE + LISTED[k] + '.', '')) : notes; }

  function sound(p) { return p && typeof p === 'object' && p.id && p.data && typeof p.data === 'object'; }

  /* The topic as {text, added, held, fault}: the outline, how many lines it adds, how many it holds back, or why the
     file cannot be read. */
  function outline(file) {
    var none = {text: '', added: 0, held: 0, fault: ''}, st = file && file.diagram && file.diagram.state;
    if (!st || !Array.isArray(st.nodes) || !Array.isArray(st.edges)) {
      none.fault = file && (file.state || (file.topic && file.topic.state && file.topic.state.nodes)) ? OLD : 'This is not a topic file from Ameliorate.';
      return none;
    }
    var by = Object.create(null), lineBy = Object.create(null), out = Object.create(null), into = Object.create(null), claims = Object.create(null);
    var lines = [], placed = Object.create(null), added = 0, held = 0, i;
    for (i = 0; i < st.nodes.length; i++) {
      if (!sound(st.nodes[i]) || typeof st.nodes[i].data.text !== 'string') { none.fault = OLD; return none; }
      by[st.nodes[i].id] = st.nodes[i];
    }
    for (i = 0; i < st.edges.length; i++) {
      var e = st.edges[i];
      if (!sound(e) || !e.sourceId || !e.targetId) { none.fault = OLD; return none; }
      lineBy[e.id] = e; (out[e.sourceId] = out[e.sourceId] || []).push(e); (into[e.targetId] = into[e.targetId] || []).push(e);
    }
    st.nodes.forEach(function (n) { if (n.type === 'rootClaim' && n.data.arguedDiagramPartId) (claims[n.data.arguedDiagramPartId] = claims[n.data.arguedDiagramPartId] || []).push(n); });
    if (!st.nodes.length) { none.fault = 'The topic in this file is empty.'; return none; }

    function pad(d) { return new Array(d + 1).join(' '); }
    function put(d, line) { lines.push(pad(d) + line); }
    function hold(d, line) { put(d, '// ' + line); held++; }

    /* Where each box came from, read once; whether it still has the words it had here; and its words as a sentence, with
       the end that was cut off put back. */
    var origins = Object.create(null), told = Object.create(null), toldLine = Object.create(null), toldName = Object.create(null);
    function from(node) { return origins[node.id] || (origins[node.id] = origin(node)); }
    function same(node) {
      var o = from(node), w = words(node);
      if (o.mark ? mark(w) === o.mark || mark(tidy(w)) === o.mark : o.more.indexOf(w) >= 0) return true;
      return isCut(w) && o.was.length > w.length && o.was.indexOf(w.slice(0, -3)) === 0;
    }
    function sentence(node) {
      var w = words(node), o = from(node), end;
      if (o.here && (!w || same(node))) w = o.was || w;
      else if (o.here && (end = ending(w, o.was)) !== null) w = w.slice(0, -3) + end;
      return tidy(w);
    }

    /* what a person typed in a box's notes, and a new box with them, for a line that only says it was there */
    function notes(node) { told[node.id] = true; return from(node).more; }
    function noting(node) { var x = notes(node); return x ? ' (its notes there: ' + x + ')' : ''; }
    function whole(node) { return (words(node) || 'a box with no words') + noting(node); }
    function full(node) { return sentence(node) + noting(node); }

    /* what a person wrote beside a new box: one address in its notes is where it can be read, and the rest is for the reader */
    function details(node, edge, d) {
      var more = notes(node), at = address(more);
      if (at) put(d, 'Address: ' + at);
      if (more && more !== at) put(d, '// Its notes there: ' + more);
      noted(edge, d);
    }
    function noted(edge, d) {
      var label = clean(edge.data.customLabel);
      if (label && !toldLine[edge.id]) put(d, '// The line to it there says "' + label + '"');
      if (lineNotes(edge)) put(d, '// Notes on the line to it there: ' + lineNotes(edge));
      toldLine[edge.id] = true;
    }

    /* what a person changed on a claim this site has: its words and its notes, said on the claim's own page */
    function changed(node, d) {
      var o = from(node), w = words(node), had = told[node.id], more = notes(node);
      if (w && !same(node)) {
        if (isCut(w) && o.was.length !== w.length && ending(w, o.was) === null) hold(d, 'Reworded there and cut short in its box, so write out its end before you send it as a correction: ' + w);
        else if (o.key && o.mark) { put(d, 'Correction: ' + safe(sentence(node), true)); added++; }
        else hold(d, (o.was ? 'Its words here are "' + o.was + '" and it was reworded there: ' : 'Its words there, which may be new: ') + sentence(node));
      }
      if (more && !had) hold(d, (o.was ? 'Notes added there: ' : 'Its notes there now read: ') + more);
    }
    /* and what a person changed on the line that lists it, said on the page that lists it */
    function moved(node, edge, d) {
      var was = listedAs(edge), kind = was.split(' ')[0], here = 'Listed here ' + LISTED[was], s = sentence(node);
      var says = clean(edge.data.customLabel) || (node.type === kind && DRAWN[kind].indexOf(edge.type) < 0 ? edge.type.replace(/[A-Z]/g, ' $&').toLowerCase() : '');
      if (says) hold(d, here + ', and the line to it there says "' + says + '": ' + s);
      if (node.type !== kind) hold(d, here + ' and made ' + an(kindOf(node).toLowerCase()) + ' there: ' + s);
      else if (called(node)) hold(d, here + ' and called "' + called(node) + '" there: ' + s);
      if (lineNotes(edge)) hold(d, 'Notes added there on the line to "' + s + '": ' + lineNotes(edge));
      toldLine[edge.id] = toldName[node.id] = true;
    }

    /* The box a marked line lists. Every box sent out has one, and a line drawn again there loses its notes, so a box from
       here with no marked line has a place nobody can tell from the file: only the reader can say whether it is a new one. */
    function boxOf(e) {
      var a = by[e.sourceId], b = by[e.targetId], kind = listedAs(e).split(' ')[0];
      if (!a || !b || LINES[kind] || from(b).belief) return a;
      return from(a).belief || e.type === 'causes' ? b : a;
    }
    var listedHere = Object.create(null);
    st.edges.forEach(function (e) { var n = ours(e) && boxOf(e); if (n) listedHere[n.id] = true; });
    function lost(node) { var o = from(node); return o.here && !o.belief && !listedHere[node.id]; }

    /* why a new row is not filed as what its box says it is, or '' when it can be */
    function odd(node, edge, as) {
      var label = clean(edge.data.customLabel), name = called(node);
      toldLine[edge.id] = toldName[node.id] = true;
      name = name && 'it is called "' + name + '"';
      if (lost(node)) return 'The line to it was drawn again there, now as ' + as + (label ? ' and saying "' + label + '"' : '') + (name && ', and ' + name);
      if (label) return 'The line to it there says "' + label + '"' + (name && ' and ' + name) + ', so it was not filed as ' + as;
      return name && 'I' + name.slice(1) + ' there, so it was not filed as ' + as;
    }
    function refuse(d, why, node, edge, as) {
      hold(d, why + ': ' + full(node));
      if (as && lost(node) && from(node).key) put(d, '// To list it here, take the slashes off the next line.\n' + pad(d) + '// ' + as + ' [' + from(node).key + ']');
      noted(edge, d + 2);
    }

    /* facts tied to a box: Ameliorate does not say which side a fact is on, so each waits for the reader to say */
    function facts(id, d) {
      (into[id] || []).forEach(function (e) {
        var f = by[e.sourceId];
        if (e.type !== 'relevantFor' || !f || (f.type !== 'fact' && f.type !== 'source') || !words(f)) return;
        placed[f.id] = true;
        if (f.type === 'source') { hold(d, 'Source there: ' + whole(f)); return; }
        hold(d, '+ Evidence: ' + safe(sentence(f), true));
        var sources = (into[f.id] || []).filter(function (s) { return s.type === 'sourceOf' && by[s.sourceId] && words(by[s.sourceId]); }), src = sources[0] && by[sources[0].sourceId];
        var more = notes(f), own = src ? notes(src) : '', at = address(own) || address(more);
        if (src) put(d, '//   Source: ' + safe(words(src), true));
        if (at) put(d, '//   Address: ' + at);
        if (more) put(d + 2, '// Its notes there: ' + more);
        if (own && own !== at) put(d + 2, '// Notes on its source there: ' + own);
        sources.forEach(function (s, i) {
          placed[s.sourceId] = true;
          if (i) put(d + 2, '// Another source there: ' + whole(by[s.sourceId]));
        });
        noted(e, d + 2);
      });
    }

    /* the supports and critiques drawn to a box, as [box, line, sign]. The box says the side: a support changed into a
       critique there keeps the line it was made with. */
    function argued(id) {
      return (into[id] || []).filter(function (e) { return by[e.sourceId] && by[e.sourceId].type !== 'rootClaim' && (e.type === LINES.support || e.type === LINES.critique || (ours(e) && LINES[listedAs(e)])); })
        .map(function (e) { var n = by[e.sourceId]; return [n, e, n.type === 'critique' || (n.type !== 'support' && e.type === LINES.critique) ? '-' : '+']; });
    }
    /* and those drawn under the claim that the box matters, which is where Ameliorate puts the first one */
    function reasons(id) {
      return (claims[id] || []).reduce(function (all, c) { return all.concat(argued(c.id)); }, argued(id));
    }

    /* A page here lists a claim once, so one that the page has already is held back with the reason. The same new words
       twice in one section are one row to the filer, and twice in two sections are a stop. */
    function listed(list) {
      var have = Object.create(null);
      list.forEach(function (r) { if (ours(r[1])) have[name(r[0])] = 'here'; });
      return have;
    }
    function twice(node, edge, as, d, have) {
      var was = have[name(node)];
      if (was && was !== as) { refuse(d, 'Listed on this page already', node, edge); return true; }
      have[name(node)] = as;
      return false;
    }

    /* A claim's page here, by its key or its words, and what is listed under what: a claim beneath itself is a circular
       argument, which the filer stops on. */
    var under = Object.create(null), known = Object.create(null);
    st.nodes.forEach(function (n) { var o = from(n); if (o.key && (o.was || same(n))) known[norm(o.was || words(n))] = o.key; });
    function name(node) { var w = norm(sentence(node)); return from(node).key || known[w] || '"' + w; }
    function lists(above, below) { (under[above] = under[above] || Object.create(null))[below] = true; }
    function leads(a, b, seen) {
      if (a === b) return true;
      if (seen[a]) return false;
      seen[a] = true;
      return Object.keys(under[a] || {}).some(function (x) { return leads(x, b, seen); });
    }
    st.nodes.forEach(function (n) {
      reasons(n.id).forEach(function (r) { if (ours(r[1]) || lost(r[0])) lists(name(n), name(r[0])); });
    });

    /* Reasons under the line at depth d - 2. A reason this site already lists there is not written again: what was
       added beneath it starts a block of its own (later), on the reason's own page. */
    var later = [], begun = Object.create(null);
    function begin(node, key, why) { if (!begun[node.id]) { begun[node.id] = true; later.push([node, key, why]); } }
    function pageless(node, why, d) {
      changed(node, d);
      why.forEach(function (k) {
        placed[k[0].id] = true;
        if (ours(k[1])) moved(k[0], k[1], d); else if (sentence(k[0])) refuse(d, 'Under a line with no page of its own, "' + sentence(node) + '", as ' + AS[k[2]], k[0], k[1]);
      });
    }
    /* a row whose box is from here: what changed on it, and what was added under it. True when that is all there is to it */
    function settled(node, edge, why, d) {
      var key = from(node).key;
      placed[node.id] = true;
      if (key) begin(node, key, why);
      if (!ours(edge)) return false;
      moved(node, edge, d);
      if (!key) pageless(node, why, d);
      return true;
    }
    function write(list, d, above, have) {
      list.forEach(function (r) {
        var node = r[0], edge = r[1], key = from(node).key, s = sentence(node), kids = reasons(node.id), why;
        if (!s) return;
        if (settled(node, edge, kids, d)) return;
        if ((why = odd(node, edge, AS[r[2]]))) { refuse(d, why, node, edge, r[2]); return; }
        if (above && leads(name(node), above, Object.create(null))) { refuse(d, 'Left out, because an argument for a claim cannot rest on that claim, as ' + AS[r[2]], node, edge); return; }
        if (twice(node, edge, r[2], d, have)) return;
        if (above) lists(above, name(node));
        put(d, r[2] + ' ' + (key ? '[' + key + ']' : safe(s, address(from(node).more)))); added++;
        if (!LINES[node.type]) put(d + 2, '// It is ' + an(kindOf(node).toLowerCase()) + ' there');
        if (key) { noted(edge, d + 2); return; }
        details(node, edge, d + 2); facts(node.id, d + 2);
        write(kids, d + 2, name(node), listed(kids));
      });
    }

    /* Everything a belief leads to that has a place on its page, each as [box, the line that ties it, every line that
       does]. What this site lists comes first, whatever its box is now called there. Nothing is followed past a line a
       person gave words of its own: what comes of a harm a solution "prevents" is no cost of it. */
    function parts(rootId) {
      var seen = Object.create(null), found = [], queue = [rootId], named = [], id;
      seen[rootId] = true;
      function take(n, on) { if (!seen[n.id]) { seen[n.id] = true; found.push(n); if (on && n.type !== 'mitigation') queue.push(n.id); } }
      (out[rootId] || []).concat(into[rootId] || []).forEach(function (e) {
        var n = ours(e) && !LINES[listedAs(e)] && by[e.sourceId === rootId ? e.targetId : e.sourceId];
        if (n) take(n, !clean(e.data.customLabel));
      });
      function meet(e, n, ties) {
        if (!n || seen[n.id] || ours(e) || !ties || (from(n).belief && n.id !== rootId)) return;
        if (clean(e.data.customLabel)) { if (LABEL[n.type]) named.push(n); return; }
        if (LABEL[n.type]) take(n, true);
        else if (REACH.indexOf(e.type) >= 0 && (n.type === 'effect' || n.type === 'solutionComponent')) { seen[n.id] = true; queue.push(n.id); }
      }
      while (queue.length) {
        id = queue.shift();
        (out[id] || []).forEach(function (e) { meet(e, by[e.targetId], REACH.indexOf(e.type) >= 0 || (e.type === 'relatesTo' && id === rootId)); });
        (into[id] || []).forEach(function (e) {
          var n = by[e.sourceId];
          meet(e, n, n && ((e.type === 'impedes' && n.type === 'obstacle') || (e.type === 'mitigates' && n.type === 'mitigation') || (e.type === 'relatesTo' && id === rootId && LABEL[n.type])));
        });
      }
      named.forEach(function (n) { take(n, false); });
      return found.map(function (n) {
        var ties = (into[n.id] || []).filter(function (e) { return seen[e.sourceId] && (ours(e) || REACH.indexOf(e.type) >= 0 || (e.type === 'relatesTo' && e.sourceId === rootId)); })
          .concat((out[n.id] || []).filter(function (e) { return seen[e.targetId] && (ours(e) || e.type === 'impedes' || e.type === 'mitigates' || (e.type === 'relatesTo' && e.targetId === rootId)); }))
          .filter(function (e) { return !ours(e) || boxOf(e) === n; });
        return [n, ties.filter(ours)[0] || ties.filter(function (e) { return !clean(e.data.customLabel); })[0] || ties[0], ties];
      });
    }

    function part(p, d, have) {
      var node = p[0], edge = p[1], o = from(node), s = sentence(node), why = reasons(node.id), listing = ours(edge), odds;
      if (!s) return;
      settled(node, edge, why, d);
      if (!listing && (odds = odd(node, edge, AS[node.type]))) { refuse(d, odds, node, edge, LABEL[node.type] + ':'); return; }
      var bears = p[2].reduce(function (all, e) { return all.concat(reasons(e.id)); }, []).filter(function (b) { return !ours(b[1]); });
      if (listing) {
        /* an argument about the line needs the row it is about: by its page's key, or by the very words it has here */
        if (!bears.length || (!o.key && (listedAs(edge) === 'mitigation' || !(o.was || same(node))))) return;
        put(d, LABEL[listedAs(edge)] + ': ' + (o.key ? '[' + o.key + ']' : safe(o.was || words(node))));
      } else {
        if (twice(node, edge, LABEL[node.type], d, have)) return;
        put(d, LABEL[node.type] + ': ' + (o.key ? '[' + o.key + ']' : safe(s, address(o.more)))); added++;
        if (o.key) noted(edge, d + 2);
        else { details(node, edge, d + 2); facts(node.id, d + 2); write(why, d + 2, name(node), listed(why)); }
      }
      if (bears.length) { put(d + 2, 'Linkage:'); write(bears, d + 4, null, listed([])); }
    }

    /* One block: its header, then what fills it. A page this site has is taken back when nothing fills it; a new belief stays. */
    function block(header, isNew, fill) {
      var at = lines.length;
      put(0, header); fill();
      if (!isNew && lines.length === at + 1) lines.length = at; else lines.push('');
    }

    var isBelief = function (n) { return from(n).belief || (!listedHere[n.id] && (n.type === 'solution' || (n.type === 'custom' && /^belief$/i.test(clean(n.data.customType))))); };
    var roots = st.nodes.filter(function (n) { return isBelief(n) && sentence(n); });
    if (!roots.length) roots = st.nodes.filter(function (n) { return n.type === 'problem' && words(n); });
    roots.forEach(function (r) { begun[r.id] = true; });
    roots.forEach(function (r) {
      var o = from(r), s = sentence(r);
      placed[r.id] = true;
      block(o.key ? 'Page: [' + o.key + ']' : 'Belief: ' + safe(s), !o.key, function () {
        if (o.key) changed(r, 2); else { added++; if (notes(r)) put(2, '// Its notes there: ' + notes(r)); }
        (out[r.id] || []).forEach(function (e) {
          var n = by[e.targetId];
          if (e.type === 'addresses' && n && n.type !== 'rootClaim' && words(n) && !from(n).here) { placed[n.id] = true; put(2, '// What it is meant to solve there: ' + whole(n)); }
        });
        if (o.belief && !/^(?:solution|belief)$/i.test(kindOf(r))) { toldName[r.id] = true; hold(2, 'A belief here and made ' + an(kindOf(r).toLowerCase()) + ' there: ' + s); }
        facts(r.id, 2);
        var ps = parts(r.id), why = reasons(r.id), have = listed(ps.concat(why));
        ps.forEach(function (p) { part(p, 2, have); });
        write(why, 2, name(r), have);
      });
      while (later.length) later.splice(0).forEach(function (x) {
        block('Page: [' + x[1] + ']', false, function () { changed(x[0], 2); facts(x[0].id, 2); write(x[2], 2, x[1], listed(x[2])); });
      });
    });

    /* what an argument is about, for one with no place on a page */
    function about(n) {
      var e = (out[n.id] || []).filter(function (x) { return x.type === LINES.support || x.type === LINES.critique; })[0], t = e && by[e.targetId];
      if (t && t.type !== 'rootClaim') return ' of "' + clean(t.data.text) + '"';
      var id = t ? t.data.arguedDiagramPartId : n.data.arguedDiagramPartId, x = lineBy[id];
      if (by[id]) return ' of "' + clean(by[id].data.text) + '"';
      return x && by[x.sourceId] && by[x.targetId] ? ' of the ' + between(x) : '';
    }
    function between(e) { return 'line from "' + clean(by[e.sourceId].data.text) + '" to "' + clean(by[e.targetId].data.text) + '"'; }

    /* The sweep: every box, name, note and line that nothing above has written. */
    var rest = [];
    st.nodes.forEach(function (n) {
      var w = words(n);
      if (n.type === 'rootClaim') { if ((w && !CLAIM.test(w)) || notes(n) || called(n)) rest.push((called(n) || 'The claim that matters') + ' there' + about(n) + ': ' + whole(n)); return; }
      if (!placed[n.id]) { if (w || from(n).more || called(n)) rest.push(kindOf(n) + (n.type === 'support' || n.type === 'critique' ? about(n) : '') + ': ' + whole(n)); return; }
      if (called(n) && !toldName[n.id]) rest.push('Called "' + called(n) + '" there: ' + w);
      if (!told[n.id] && notes(n)) rest.push('Notes there on "' + w + '": ' + notes(n));
    });
    st.edges.forEach(function (e) {
      var a = by[e.sourceId], b = by[e.targetId], says = clean(e.data.customLabel);
      if (toldLine[e.id] || !a || !b) return;
      if (says || lineNotes(e) || (!ours(e) && from(a).here && from(b).here)) {
        rest.push('The ' + between(e) + ' there says "' + (says || e.type.replace(/[A-Z]/g, ' $&').toLowerCase()) + '"' + (lineNotes(e) ? ' and its notes read: ' + lineNotes(e) : '.'));
      }
    });
    var topic = file.topic && file.topic.state && file.topic.state.topic, says = clean(topic && topic.description).replace(ABOUT, '').trim(), scores = st.userScores || {};
    if (says) rest.push('What the topic is about there: ' + says);
    if (Object.keys(scores).some(function (u) { return Object.keys(scores[u] || {}).length; })) rest.push('Scores given there are not brought in: a Score here is worked out from what is filed.');
    if (rest.length) {
      put(0, '// Left out, because a belief page has no place for it or nothing ties it to a belief:');
      rest.forEach(function (x) { hold(0, x); });
    }
    return {text: lines.join('\n').replace(/\n+$/, '') + (lines.length ? '\n' : ''), added: added, held: held, fault: ''};
  }

  function said(got) {
    if (got.fault) return got.fault;
    if (!got.text) return 'Nothing new: every box and line in this file is on the site already.';
    return (got.added ? 'Reword any line that does not make sense read on its own, since each one gets a page. Then copy it and paste it into the outline form.'
      : 'No line here would be filed as it stands.') +
      (got.held ? ' A line that starts with two slashes is not filed.' : '') +
      (/^\s*\/\/ \+ Evidence:/m.test(got.text) ? ' A fact there has no side, so keep its + or change it to -, then take the slashes off it and off the source and address under it.' : '');
  }

  function wire() {
    var doc = root.document, box = doc.getElementById('bring');
    if (!box) return;
    var pick = box.querySelector('input[type=file]'), text = box.querySelector('textarea'), copy = box.querySelector('button'), note = box.querySelector('[role=status]'), after = box.querySelector('.after');
    box.hidden = false;
    pick.addEventListener('click', function () { pick.value = ''; });   /* or the same file, saved again, says nothing */
    pick.addEventListener('change', function () {
      var f = pick.files && pick.files[0], reader = new root.FileReader();
      if (!f) return;
      reader.onload = function () {
        var got;
        try { got = outline(JSON.parse(String(reader.result))); } catch (err) { got = {text: '', added: 0, held: 0, fault: 'This is not a topic file from Ameliorate.'}; }
        text.value = got.text; after.hidden = !got.text; note.textContent = said(got);
        text.rows = Math.min(24, Math.max(6, got.text.split('\n').length));
      };
      reader.onerror = function () { after.hidden = true; note.textContent = 'The file could not be read.'; };
      reader.readAsText(f);
    });
    copy.addEventListener('click', function () {
      var done = function () { note.textContent = 'Copied. Paste it into the outline form.'; };
      var hand = function () { text.focus(); text.select(); note.textContent = 'Press Ctrl+C, or Command+C on a Mac, to copy it.'; };
      if (root.navigator.clipboard && root.navigator.clipboard.writeText) root.navigator.clipboard.writeText(text.value).then(done, hand); else hand();
    });
  }

  var api = {HERE: HERE, FROM: FROM, LISTED: LISTED, mark: mark, outline: outline, said: said, safe: safe};
  if (typeof module !== 'undefined') module.exports = api;
  if (root) {
    root.ISEBring = api;
    if (root.document.readyState !== 'loading') wire(); else root.document.addEventListener('DOMContentLoaded', wire);
  }
})(typeof window !== 'undefined' ? window : null);
