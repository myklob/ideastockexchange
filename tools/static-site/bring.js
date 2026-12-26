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
   survive, so ameliorate.py writes into them: a box's hold its sentence and, after FROM, its page's address; a line's say
   what it was listed as (HERE, then LISTED). A row a line says is listed is never written again. Plain ES5, no
   dependencies; loads under node for the tests. */
(function (root) {
  'use strict';
  var HERE = 'Listed on the Idea Stock Exchange ', FROM = 'On the Idea Stock Exchange: ';
  var LISTED = {benefit: 'as a benefit', detriment: 'as a cost', obstacle: 'as an obstacle for supporters',
    'obstacle against': 'as an obstacle for opponents', mitigation: 'as a compromise', support: 'for the claim it points to', critique: 'against the claim it points to'};
  var PAGE = new RegExp('^' + FROM + 'https:\\/\\/(?:myklob\\.github\\.io\\/ideastockexchange|(?:www\\.)?ideastockexchange\\.org)\\/beliefs\\/p\\/([a-z0-9][a-z0-9-]*)\\.html(?=\\s|$)', 'i');
  var LABEL = {benefit: '+ Benefit', detriment: '- Cost', obstacle: '+ Obstacle', 'obstacle against': '- Obstacle', mitigation: 'Compromise'};
  var LINES = {support: 'supports', critique: 'critiques'};
  var REACH = ['causes', 'has', 'accomplishes'];      /* lines that lead from an action to what follows from it */
  var KINDS = {cause: 'Cause', problem: 'Problem', criterion: 'Criterion', solutionComponent: 'Part of a solution', benefit: 'Benefit', effect: 'Effect',
    detriment: 'Detriment', solution: 'Solution', obstacle: 'Obstacle', mitigationComponent: 'Part of a mitigation', mitigation: 'Mitigation', question: 'Question',
    answer: 'Answer', fact: 'Fact', source: 'Source', support: 'Support', critique: 'Critique', custom: 'Custom'};
  var BLANK = 'new node';                             /* what Ameliorate writes in a box until somebody types in it */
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
    return /\/\/(?:myklob\.github\.io|(?:www\.)?ideastockexchange\.org)\//i.test(a) ? '' : a;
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

  /* Ameliorate holds clauses of 200 characters, so a longer sentence of this site's is cut short in the box. */
  function cutFrom(w, whole) { return /\.\.\.$/.test(w) && whole.length > w.length && whole.indexOf(w.slice(0, -3)) === 0; }

  /* What a box's notes say about where it came from: its page's key, the sentence it had here, and what a person added. */
  function origin(node) {
    var paras = String(node.data.notes || '').split(/\n\s*\n/).map(clean).filter(Boolean), at = -1, m = null;
    for (var i = 0; i < paras.length && !m; i++) { m = PAGE.exec(paras[i]); if (m) at = i; }
    if (!m) return {key: null, was: paras[0] || '', more: clean(paras.slice(1).join(' ')), all: clean(paras.join(' '))};
    var rest = paras.slice(0, Math.max(0, at - 1)).concat(paras[at].slice(m[0].length), paras.slice(at + 1));
    return {key: m[1].toLowerCase(), was: at ? paras[at - 1] : '', more: clean(rest.join(' ')), all: clean(paras.join(' '))};
  }

  function keyOf(node) { return origin(node).key; }

  /* A box's words as a sentence, whole again where they were cut. */
  function sentence(node) {
    var w = words(node), was = origin(node).was;
    if (!w) return '';
    if (cutFrom(w, was)) w = was;
    if (!/^[a-z][A-Z]/.test(w)) w = w.charAt(0).toUpperCase() + w.slice(1);
    return /[.!?\u2026\u3002\uff01\uff1f\u061f\u0964]["'\u201d\u2019)]*$/.test(w) ? w : w + '.';
  }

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

    /* what a person wrote beside a new box: one address in its notes is where it can be read, and the rest is for the reader */
    function details(node, edge, d) {
      var notes = origin(node).all, at = address(notes);
      if (at) put(d, 'Address: ' + at);
      if (notes && notes !== at) put(d, '// Its notes there: ' + notes);
      noted(edge, d);
    }
    function noted(edge, d) { if (edge && lineNotes(edge)) put(d, '// Notes on the line to it there: ' + lineNotes(edge)); }

    /* what a person changed on a claim this site has: its words and its notes, said on the claim's own page */
    function changed(node, d) {
      var o = origin(node), w = words(node);
      if (w && o.was && w !== o.was && !cutFrom(w, o.was)) {
        if (o.key) { put(d, 'Correction: ' + safe(sentence(node), true)); added++; } else hold(d, 'Its words here are "' + o.was + '" and it was reworded there: ' + sentence(node));
      }
      if (o.more) hold(d, 'Notes added there: ' + o.more);
    }
    /* and what a person changed on the line that lists it, said on the page that lists it */
    function moved(node, edge, now, d) {
      var was = listedAs(edge), kind = was.split(' ')[0], says = clean(edge.data.customLabel) || (LINES[kind] && now === kind && edge.type !== LINES[kind] ? edge.type : '');
      if (says) hold(d, 'Listed here ' + LISTED[was] + ', and the line to it there says "' + says + '": ' + sentence(node));
      if (now !== kind) hold(d, 'Listed here ' + LISTED[was] + ' and made a ' + (KINDS[now] || now).toLowerCase() + ' there: ' + sentence(node));
      if (lineNotes(edge)) hold(d, 'Notes added there on the line to "' + sentence(node) + '": ' + lineNotes(edge));
    }

    /* facts tied to a box: Ameliorate does not say which side a fact is on, so each waits for the reader to say */
    function facts(id, d) {
      (into[id] || []).forEach(function (e) {
        var f = by[e.sourceId];
        if (e.type !== 'relevantFor' || !f || (f.type !== 'fact' && f.type !== 'source')) return;
        placed[f.id] = true;
        if (!words(f)) return;
        if (f.type === 'source') { hold(d, 'Source there: ' + whole(f)); return; }
        hold(d, '+ Evidence: ' + safe(sentence(f), true));
        var from = (into[f.id] || []).filter(function (s) { return s.type === 'sourceOf' && by[s.sourceId]; }).map(function (s) { return by[s.sourceId]; }), src = from[0];
        var at = (src && address(src.data.notes)) || address(f.data.notes);
        if (src && words(src)) put(d, '//   Source: ' + safe(words(src), true));
        if (at) put(d, '//   Address: ' + at);
        if (clean(f.data.notes)) put(d + 2, '// Its notes there: ' + clean(f.data.notes));
        from.forEach(function (s, i) {
          placed[s.id] = true;
          if (i) put(d + 2, '// Another source there: ' + whole(s));
          else if (clean(s.data.notes) && clean(s.data.notes) !== at) put(d + 2, '// Notes on its source there: ' + clean(s.data.notes));
        });
        if (lineNotes(e)) put(d + 2, '// Notes on the line to it there: ' + lineNotes(e));
      });
    }

    /* a box in full, for a line that only says it was there */
    function whole(n) { return clean(n.data.text) + (clean(n.data.notes) ? ' (its notes there: ' + clean(n.data.notes) + ')' : ''); }

    /* the supports and critiques drawn to a box, as [box, line, sign]. The box says the side: a support changed into a
       critique there keeps the line it was made with. */
    function argued(id) {
      return (into[id] || []).filter(function (e) { return (e.type === LINES.support || e.type === LINES.critique) && by[e.sourceId]; })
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
    function twice(node, as, d, have) {
      var was = have[name(node)];
      if (was && was !== as) { hold(d, 'Listed on this page already: ' + sentence(node)); return true; }
      have[name(node)] = as;
      return false;
    }

    /* A claim's page here, by its key or its words, and what is listed under what: a claim beneath itself is a circular
       argument, which the filer stops on. */
    var under = Object.create(null), known = Object.create(null);
    st.nodes.forEach(function (n) { var o = origin(n); if (o.key) known[(o.was || sentence(n)).toLowerCase()] = o.key; });
    function name(node) { var w = sentence(node).toLowerCase(); return keyOf(node) || known[w] || '"' + w; }
    function lists(above, below) { (under[above] = under[above] || Object.create(null))[below] = true; }
    function leads(from, to, seen) {
      if (from === to) return true;
      if (seen[from]) return false;
      seen[from] = true;
      return Object.keys(under[from] || {}).some(function (x) { return leads(x, to, seen); });
    }
    st.nodes.forEach(function (n) {
      reasons(n.id).forEach(function (r) { if (ours(r[1])) lists(name(n), name(r[0])); });
    });

    /* Reasons under the line at depth d - 2. A reason this site already lists there is not written again: what was
       added beneath it starts a block of its own (later), on the reason's own page. */
    var later = [], begun = Object.create(null);
    function begin(node, key, why) { if (!begun[node.id]) { begun[node.id] = true; later.push([node, key, why]); } }
    function pageless(node, why, d) {
      changed(node, d);
      why.forEach(function (k) { if (!ours(k[1])) { placed[k[0].id] = true; hold(d, 'Under a line with no page of its own, "' + sentence(node) + '": ' + k[2] + ' ' + sentence(k[0])); } });
    }
    function write(list, d, above, have) {
      list.forEach(function (r) {
        var node = r[0], edge = r[1], key = keyOf(node), said = sentence(node), kids;
        if (!said) { placed[node.id] = !reasons(node.id).length; return; }
        placed[node.id] = true;
        kids = reasons(node.id);
        if (key) begin(node, key, kids);
        if (ours(edge)) {
          moved(node, edge, r[2] === '-' ? 'critique' : 'support', d);
          if (!key) pageless(node, kids, d);
          return;
        }
        if (above && leads(name(node), above, Object.create(null))) { hold(d, 'Left out, because an argument for a claim cannot rest on that claim: ' + r[2] + ' ' + said); return; }
        if (twice(node, r[2], d, have)) return;
        if (above) lists(above, name(node));
        put(d, r[2] + ' ' + (key ? '[' + key + ']' : safe(said, address(node.data.notes)))); added++;
        if (key) { noted(edge, d + 2); return; }
        details(node, edge, d + 2); facts(node.id, d + 2);
        write(kids, d + 2, name(node), listed(kids));
      });
    }

    /* everything a belief leads to that has a place on its page, each as [box, the line that ties it, every line that does] */
    function parts(rootId) {
      var seen = Object.create(null), found = [], queue = [rootId];
      seen[rootId] = true;
      function take(n) { seen[n.id] = true; found.push(n); if (n.type !== 'mitigation') queue.push(n.id); }
      while (queue.length) {
        var id = queue.shift();
        (out[id] || []).forEach(function (e) {
          var n = by[e.targetId];
          if (!n || seen[n.id]) return;
          if (REACH.indexOf(e.type) >= 0) {
            if (LABEL[n.type]) take(n);
            else if (n.type === 'effect' || n.type === 'solutionComponent') { seen[n.id] = true; queue.push(n.id); }
          } else if (e.type === 'relatesTo' && id === rootId && LABEL[n.type]) take(n);
        });
        (into[id] || []).forEach(function (e) {
          var n = by[e.sourceId];
          if (!n || seen[n.id]) return;
          if ((e.type === 'impedes' && n.type === 'obstacle') || (e.type === 'mitigates' && n.type === 'mitigation') || (e.type === 'relatesTo' && id === rootId && LABEL[n.type])) take(n);
        });
      }
      return found.map(function (n) {
        var ties = (into[n.id] || []).filter(function (e) { return seen[e.sourceId] && (REACH.indexOf(e.type) >= 0 || (e.type === 'relatesTo' && e.sourceId === rootId)); })
          .concat((out[n.id] || []).filter(function (e) { return seen[e.targetId] && (e.type === 'impedes' || e.type === 'mitigates' || (e.type === 'relatesTo' && e.targetId === rootId)); }));
        return [n, ties.filter(ours)[0] || ties.filter(function (e) { return !clean(e.data.customLabel); })[0] || ties[0], ties];
      });
    }

    function part(p, d, have) {
      var node = p[0], edge = p[1], key = keyOf(node), said = sentence(node), why = reasons(node.id), known = ours(edge), label = clean(edge.data.customLabel);
      if (!said) { placed[node.id] = !why.length; return; }
      placed[node.id] = true;
      if (key) begin(node, key, why);
      if (!known && label) { hold(d, 'The line to it there says "' + label + '", so it was not filed as a ' + LABEL[node.type].replace(/^. /, '').toLowerCase() + ': ' + said); return; }
      var bears = p[2].reduce(function (all, e) { return all.concat(reasons(e.id)); }, []).filter(function (b) { return !ours(b[1]); });
      if (known) {
        moved(node, edge, node.type, d);
        if (!key) pageless(node, why, d);
        if (!bears.length || (!key && node.type === 'mitigation')) return;
      } else if (twice(node, LABEL[node.type], d, have)) return;
      put(d, LABEL[known ? listedAs(edge) : node.type] + ': ' + (key ? '[' + key + ']' : safe(said, address(node.data.notes))));
      if (!known) {
        added++;
        if (key) noted(edge, d + 2);
        else { details(node, edge, d + 2); facts(node.id, d + 2); write(why, d + 2, name(node), listed(why)); }
      }
      if (bears.length) { put(d + 2, 'Linkage:'); write(bears, d + 4, null, listed([])); }
    }

    /* One block: its header, then what fills it. A page this site has is taken back when nothing fills it; a new belief stays. */
    function block(header, isNew, fill) {
      var from = lines.length;
      put(0, header); fill();
      if (!isNew && lines.length === from + 1) lines.length = from; else lines.push('');
    }

    var isBelief = function (n) { return n.type === 'solution' || (n.type === 'custom' && /^belief$/i.test(clean(n.data.customType))); };
    var roots = st.nodes.filter(function (n) { return isBelief(n) && words(n); });
    if (!roots.length) roots = st.nodes.filter(function (n) { return n.type === 'problem' && words(n); });
    roots.forEach(function (r) { begun[r.id] = true; });
    roots.forEach(function (r) {
      var key = keyOf(r), said = sentence(r);
      placed[r.id] = true;
      block(key ? 'Page: [' + key + ']' : 'Belief: ' + safe(said), !key, function () {
        if (key) changed(r, 2); else { added++; if (clean(r.data.notes)) put(2, '// Its notes there: ' + clean(r.data.notes)); }
        (out[r.id] || []).forEach(function (e) { var n = by[e.targetId]; if (e.type === 'addresses' && n && words(n)) { placed[n.id] = true; put(2, '// What it is meant to solve there: ' + whole(n)); } });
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
      return x && by[x.sourceId] && by[x.targetId] ? ' of the line from "' + clean(by[x.sourceId].data.text) + '" to "' + clean(by[x.targetId].data.text) + '"' : '';
    }
    var rest = st.nodes.filter(function (n) { return !placed[n.id] && n.type !== 'rootClaim' && words(n); });
    if (rest.length) {
      put(0, '// Left out, because a belief page has no place for it or nothing ties it to a belief:');
      rest.forEach(function (n) { hold(0, (clean(n.data.customType) || KINDS[n.type] || clean(n.type)) + (n.type === 'support' || n.type === 'critique' ? about(n) : '') + ': ' + whole(n)); });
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

  var api = {HERE: HERE, FROM: FROM, LISTED: LISTED, outline: outline, said: said, safe: safe};
  if (typeof module !== 'undefined') module.exports = api;
  if (root) {
    root.ISEBring = api;
    if (root.document.readyState !== 'loading') wire(); else root.document.addEventListener('DOMContentLoaded', wire);
  }
})(typeof window !== 'undefined' ? window : null);
