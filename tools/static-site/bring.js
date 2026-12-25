/* A topic file downloaded from Ameliorate, turned into a Reason Outline (outline.html#ameliorate). ameliorate.py writes
   a belief as a topic file; this reads one back, so a belief can be worked on there and what was added comes home.

   The file is read in the reader's browser and sent nowhere: this puts text in a box, and the reader words it and posts
   it through the outline form, so the duplicate check, the standing-on-its-own check and a person's review all still
   apply. It decides nothing and moves no score.

   What a box there becomes here:

     a solution, or a custom box named Belief       a belief (a problem, when the topic has neither)
     a benefit, a detriment it causes               a benefit, a cost
     an obstacle, a mitigation                      an obstacle, a compromise
     a support, a critique of a box                 a reason to agree, to disagree with that box's claim
     a support, a critique of the line to a box     the same, under Linkage: on that row
     a fact, with its source                        a line held back with two slashes, because a fact there has no side
     anything else                                  named at the foot, held back the same way

   Ameliorate gives every box and line a new id when it opens a file, so an id cannot say what came from here. Notes
   survive: ameliorate.py puts a page's address in its box's notes and HERE in the notes of each line it draws. A line
   that carries HERE is a row this site has, and is never written again. Plain ES5, no dependencies; loads under node
   for the tests. */
(function (root) {
  'use strict';
  var HERE = 'Listed on the Idea Stock Exchange.';
  var PAGE = /https:\/\/(?:myklob\.github\.io\/ideastockexchange|(?:www\.)?ideastockexchange\.org)\/beliefs\/p\/([a-z0-9][a-z0-9-]*)\.html/i;
  var LINK = /https?:\/\/[^\s<>"')\]]+/i;
  var LABEL = {benefit: '+ Benefit', detriment: '- Cost', obstacle: '+ Obstacle', mitigation: 'Compromise'};
  var REACH = ['causes', 'has', 'accomplishes'];      /* lines that lead from an action to what follows from it */
  var KINDS = {cause: 'Cause', problem: 'Problem', criterion: 'Criterion', solutionComponent: 'Part of a solution', benefit: 'Benefit', effect: 'Effect',
    detriment: 'Detriment', solution: 'Solution', obstacle: 'Obstacle', mitigationComponent: 'Part of a mitigation', mitigation: 'Mitigation', question: 'Question',
    answer: 'Answer', fact: 'Fact', source: 'Source', support: 'Support', critique: 'Critique', custom: 'Custom'};
  var OLD = 'This file was saved by a version of Ameliorate whose files are laid out differently. Open it in Ameliorate, download it again and choose the new file.';

  function clean(s) { return String(s === null || s === undefined ? '' : s).replace(/\s+/g, ' ').trim(); }

  /* Words the outline's reader could take for a mark or a label get a backslash, which it drops (outline_print.escape). */
  function safe(w) {
    var at = w.indexOf(': ');
    if (at < 0 && w.charAt(w.length - 1) === ':') at = w.length - 1;
    return /^[\\[\]@+\-_<>*\u2022\u00b7\/.=#\u2010-\u2015\u2212\u2795\u2796\uff0b|`]/.test(w) || /^\d+[.)] /.test(w) || /^(https?:\/\/|www\.|myklob\.github\.io)/i.test(w) || at >= 0 ? '\\' + w : w;
  }

  /* A box's words as a sentence: Ameliorate holds clauses of 200 characters, so a longer sentence of this site's stands
     whole at the top of the notes and cut short in the box. */
  function sentence(node) {
    var w = clean(node.data.text), whole = clean(String(node.data.notes || '').split(/\n\s*\n/)[0]);
    if (/\.\.\.$/.test(w) && whole.length > w.length && whole.indexOf(w.slice(0, -3)) === 0) w = whole;
    if (!w) return '';
    w = w.charAt(0).toUpperCase() + w.slice(1);
    return /[.!?]["'\u201d\u2019)]*$/.test(w) ? w : w + '.';
  }

  function keyOf(node) { var m = PAGE.exec(String(node.data.notes || '')); return m ? m[1].toLowerCase() : null; }

  function sound(p) { return p && typeof p === 'object' && p.id && p.data && typeof p.data === 'object'; }

  /* The topic as {text, added, held, fault}: the outline, how many lines it adds, how many it holds back, or why the
     file cannot be read. */
  function outline(file) {
    var none = {text: '', added: 0, held: 0, fault: ''}, st = file && file.diagram && file.diagram.state;
    if (!st || !Array.isArray(st.nodes) || !Array.isArray(st.edges)) {
      none.fault = file && (file.state || (file.topic && file.topic.state && file.topic.state.nodes)) ? OLD : 'This is not a topic file from Ameliorate.';
      return none;
    }
    var by = Object.create(null), out = Object.create(null), into = Object.create(null), claims = Object.create(null), lines = [], placed = Object.create(null);
    var added = 0, held = 0, i;
    for (i = 0; i < st.nodes.length; i++) {
      if (!sound(st.nodes[i]) || typeof st.nodes[i].data.text !== 'string') { none.fault = OLD; return none; }
      by[st.nodes[i].id] = st.nodes[i];
    }
    for (i = 0; i < st.edges.length; i++) {
      var e = st.edges[i];
      if (!sound(e) || !e.sourceId || !e.targetId) { none.fault = OLD; return none; }
      (out[e.sourceId] = out[e.sourceId] || []).push(e); (into[e.targetId] = into[e.targetId] || []).push(e);
    }
    st.nodes.forEach(function (n) { if (n.type === 'rootClaim' && n.data.arguedDiagramPartId) (claims[n.data.arguedDiagramPartId] = claims[n.data.arguedDiagramPartId] || []).push(n); });
    if (!st.nodes.length) { none.fault = 'The topic in this file is empty.'; return none; }

    function ours(edge) { return String(edge.data.notes || '').indexOf(HERE) >= 0; }
    function pad(d) { return new Array(d + 1).join(' '); }
    function put(d, words) { lines.push(pad(d) + words); }
    function hold(d, words) { lines.push(pad(d) + '// ' + words); held++; }

    /* what a box says beside its words: one address in its notes is where it can be read, and the rest is for the reader */
    function details(node, d) {
      var notes = clean(node.data.notes), m = LINK.exec(notes);
      if (!notes || keyOf(node)) return;
      if (m) put(d, 'Address: ' + m[0].replace(/[.,;:]+$/, ''));
      if (!m || clean(notes.replace(m[0], ''))) put(d, '// Its notes there: ' + notes);
    }

    /* facts tied to a box: Ameliorate does not say which side a fact is on, so each waits for the reader to say */
    function facts(id, d) {
      (into[id] || []).forEach(function (e) {
        var f = by[e.sourceId];
        if (e.type !== 'relevantFor' || !f || (f.type !== 'fact' && f.type !== 'source')) return;
        placed[f.id] = true;
        if (f.type === 'source') { hold(d, 'Source there: ' + clean(f.data.text) + ' ' + clean(f.data.notes)); return; }
        hold(d, '+ Evidence: ' + safe(sentence(f)));
        (into[f.id] || []).forEach(function (s) {
          var src = by[s.sourceId];
          if (s.type !== 'sourceOf' || !src) return;
          placed[src.id] = true;
          var m = LINK.exec(clean(src.data.notes));
          put(d, '//   Source: ' + clean(src.data.text));
          if (m) put(d, '//   Address: ' + m[0].replace(/[.,;:]+$/, ''));
        });
      });
    }

    /* the supports and critiques drawn to a box, as [box, line, sign] */
    function argued(id) {
      return (into[id] || []).filter(function (e) { return (e.type === 'supports' || e.type === 'critiques') && by[e.sourceId]; })
        .map(function (e) { return [by[e.sourceId], e, e.type === 'supports' ? '+' : '-']; });
    }
    function reasons(id) {
      return (claims[id] || []).reduce(function (all, c) { placed[c.id] = true; return all.concat(argued(c.id)); }, []);
    }

    /* Reasons under the line at depth d - 2. A reason this site already lists there is not written again: what was
       added beneath it starts a block of its own (later), on the reason's own page. */
    /* A page here lists a claim once, so a claim of this site's that the page has already is held back with the reason. */
    function listed(list) {
      var have = Object.create(null);
      list.forEach(function (r) { var k = keyOf(r[0]); if (k && ours(r[1])) have[k] = true; });
      return have;
    }
    function twice(key, words, d, have) {
      if (!key) return false;
      if (have[key]) { hold(d, 'Listed on this page already: ' + words); return true; }
      have[key] = true;
      return false;
    }

    var later = [], begun = Object.create(null);
    function begin(node, key, why, path) { if (!begun[node.id]) { begun[node.id] = true; later.push([node, key, why, path]); } }
    function write(list, d, path, have) {
      list.forEach(function (r) {
        var node = r[0], key = keyOf(node), words = sentence(node), kids;
        placed[node.id] = true;
        if (!words || path.indexOf(node.id) >= 0) return;
        kids = argued(node.id);
        if (key) begin(node, key, kids, path.concat(node.id));
        if (ours(r[1])) {
          if (!key) kids.forEach(function (k) { if (!ours(k[1])) { placed[k[0].id] = true; hold(d, 'Under a line with no page of its own, "' + words + '": ' + k[2] + ' ' + sentence(k[0])); } });
          return;
        }
        if (twice(key, words, d, have)) return;
        put(d, r[2] + ' ' + (key ? '[' + key + ']' : safe(words))); added++;
        if (key) return;
        details(node, d + 2); facts(node.id, d + 2);
        write(kids, d + 2, path.concat(node.id), listed(kids));
      });
    }

    /* everything a belief leads to that has a place on its page, each as [box, the line that ties it] */
    function parts(rootId) {
      var seen = Object.create(null), found = [], queue = [rootId];
      seen[rootId] = true;
      function take(n, e) { if (!seen[n.id]) { seen[n.id] = true; found.push([n, e]); return true; } return false; }
      while (queue.length) {
        var id = queue.shift(), here = id;
        (out[id] || []).forEach(function (e) {
          var n = by[e.targetId];
          if (!n || seen[n.id]) return;
          if (REACH.indexOf(e.type) >= 0) {
            if (LABEL[n.type]) { take(n, e); queue.push(n.id); }
            else if (n.type === 'effect' || n.type === 'solutionComponent') { seen[n.id] = true; if (n.type === 'solutionComponent') queue.push(n.id); }
          } else if (e.type === 'relatesTo' && here === rootId && LABEL[n.type]) take(n, e);
        });
        (into[id] || []).forEach(function (e) {
          var n = by[e.sourceId];
          if (!n || seen[n.id]) return;
          if ((e.type === 'impedes' && n.type === 'obstacle') || (e.type === 'mitigates' && n.type === 'mitigation') || (e.type === 'relatesTo' && here === rootId && LABEL[n.type])) take(n, e);
        });
      }
      return found;
    }

    function part(p, d, have) {
      var node = p[0], key = keyOf(node), words = sentence(node), why = reasons(node.id), bears = reasons(p[1].id), known = ours(p[1]);
      placed[node.id] = true;
      if (!words) return;
      if (key) begin(node, key, why, [node.id]);
      bears = bears.filter(function (b) { return !ours(b[1]); });
      if (known && !bears.length) {
        if (!key) why.forEach(function (k) { if (!ours(k[1])) { placed[k[0].id] = true; hold(d, 'Under a line with no page of its own, "' + words + '": ' + k[2] + ' ' + sentence(k[0])); } });
        return;
      }
      if (!known && twice(key, words, d, have)) return;
      put(d, LABEL[node.type] + ': ' + (key ? '[' + key + ']' : safe(words)));
      if (!known) added++;
      if (!key) { details(node, d + 2); facts(node.id, d + 2); write(why, d + 2, [node.id], listed(why)); }
      if (bears.length) { put(d + 2, 'Linkage:'); write(bears, d + 4, [node.id], listed([])); }
    }

    /* one block: its header, then what fills it, taken back when nothing does */
    function block(header, fill) {
      var from = lines.length;
      put(0, header); fill();
      if (lines.length === from + 1) lines.length = from; else lines.push('');
    }

    var isBelief = function (n) { return n.type === 'solution' || (n.type === 'custom' && /^belief$/i.test(clean(n.data.customType))); };
    var roots = st.nodes.filter(isBelief);
    if (!roots.length) roots = st.nodes.filter(function (n) { return n.type === 'problem'; });
    roots.forEach(function (r) {
      var key = keyOf(r), words = sentence(r);
      placed[r.id] = true;
      if (!words) return;
      block(key ? 'Page: [' + key + ']' : 'Belief: ' + safe(words), function () {
        if (!key) { added++; if (clean(r.data.notes)) put(2, '// Its notes there: ' + clean(r.data.notes)); }
        (out[r.id] || []).forEach(function (e) { var n = by[e.targetId]; if (e.type === 'addresses' && n) { placed[n.id] = true; put(2, '// What it is meant to solve there: ' + clean(n.data.text)); } });
        facts(r.id, 2);
        var ps = parts(r.id), why = reasons(r.id), have = listed(ps.concat(why));
        ps.forEach(function (p) { part(p, 2, have); });
        write(why, 2, [r.id], have);
      });
      while (later.length) later.splice(0).forEach(function (x) {
        block('Page: [' + x[1] + ']', function () { facts(x[0].id, 2); write(x[2], 2, x[3], listed(x[2])); });
      });
    });

    var rest = st.nodes.filter(function (n) { return !placed[n.id] && n.type !== 'rootClaim' && clean(n.data.text); });
    if (rest.length) {
      lines.push('// Left out, because a belief page has no place for it or nothing ties it to a belief:');
      rest.forEach(function (n) { hold(0, (n.data.customType ? clean(n.data.customType) : KINDS[n.type] || clean(n.type)) + ': ' + clean(n.data.text)); });
    }
    return {text: lines.join('\n').replace(/\n+$/, '') + (lines.length ? '\n' : ''), added: added, held: held, fault: ''};
  }

  function said(got) {
    if (got.fault) return got.fault;
    if (!got.text) return 'Nothing new: everything in this file is already on the site.';
    return (got.added ? 'Reword any line that does not make sense read on its own, since each one gets a page. Then copy it and paste it into the outline form.'
      : 'No line here would be filed as it stands.') +
      (got.held ? ' A line that starts with two slashes is not filed: a fact waits for you to say which side it is on, with + or -, and take the slashes out.' : '');
  }

  function wire() {
    var doc = root.document, box = doc.getElementById('bring');
    if (!box) return;
    var pick = box.querySelector('input[type=file]'), text = box.querySelector('textarea'), copy = box.querySelector('button'), note = box.querySelector('[role=status]'), after = box.querySelector('.after');
    box.hidden = false;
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

  var api = {HERE: HERE, outline: outline, said: said, safe: safe};
  if (typeof module !== 'undefined') module.exports = api;
  if (root) {
    root.ISEBring = api;
    if (root.document.readyState !== 'loading') wire(); else root.document.addEventListener('DOMContentLoaded', wire);
  }
})(typeof window !== 'undefined' ? window : null);
