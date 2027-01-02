/* Participation on the static site. As a reader types a claim, the page scores it against every claim already
   in the tables (published or draft) with the measure similarity.py uses and shows the ones that read alike.
   Words the site has already are a claim it has: when this page lists it the button opens its page to vote
   there, and when it is elsewhere on the site, submitting lists it here too. Words that only read alike are
   sent as typed, because one word put for another turns a claim round as often as not ("misses", "reaches"),
   and the intake Action, which can tell, counts a duplicate as a vote for the claim already there.
   Submitting opens a prefilled GitHub issue; the Action re-checks with the Python engine. Copy as text
   puts the same submission on the clipboard for a reader without an account. A page carries a link under each
   table and the forms are in data/forms.html, built into the page when a link is used. Plain ES5, no
   dependencies; loads under node for the tests. */
(function (root) {
  'use strict';
  var FLAG = 0.45, NGRAM = 4, QUERY_MAX = 6000, DEBOUNCE = 150;
  var STOP = ('the a an of to in on and or that is are be been being would should could for from it its they ' +
    'their them not no by with as at this these those was were has have had but than then so if when what ' +
    'which who whom whose there here about into over under more most less least any all each other such can ' +
    'may might must will shall do does did one two up down').split(' ');
  /* The issue title's prefix per section, when the form did not hand one over in its hidden title field.
     render_site.TITLES is the full list; a form built by it always carries its own. */
  var TITLES = {argument: {agree: 'Reason to agree', disagree: 'Reason to disagree'}, evidence: 'Evidence',
    prediction: 'Prediction', criterion: 'Criterion', cba: 'Cost or benefit', interest: 'Interest',
    belief: 'Belief'};
  /* The kinds of claim a section's duplicate check looks at: an interest form matches interests, every other
     form matches beliefs and claims, so an interest is never offered as a duplicate of a reason. */
  var INTEREST_SECTIONS = ['interest', 'interest_listing'];
  /* parts whose entries are not a claim's page, so words there that read like a claim are still an entry: a variant of the
     claim, a work, and what is only words (intake.CELLS_ONLY) */
  var NOT_A_CLAIM = ['similar', 'media', 'value', 'dispute', 'definition', 'topic_values', 'stack'];
  /* Field ids -> the labels GitHub renders them under, for Copy as text: the copied text is the issue as the
     intake Action reads it, so it can be pasted into an issue, an email or a message and still parse. */
  var LABELS = {page: 'Page', section: 'Section', side: 'Side', text: 'The claim', source: 'Source', url: 'URL',
    date: 'Date checked', magnitude: 'Estimate', mag_low: 'Low end', mag_high: 'High end', units: 'Units',
    who: 'Who gains or pays', reading: 'Latest reading', category: 'Category', why: 'Why it bears on the page', tag: 'Kind of post', row: 'Argument listed on the page'};
  var BELIEF_LABELS = {text: 'The belief', topic: 'Topic', agree: 'A reason to agree', disagree: 'A reason to disagree', source: 'Source'};

  function words(text) {
    var out = [], parts = String(text || '').toLowerCase().replace(/[^a-z0-9 ]+/g, ' ').split(' ');
    for (var i = 0; i < parts.length; i++) if (parts[i] && STOP.indexOf(parts[i]) < 0) out.push(parts[i]);
    return out;
  }

  /* Word and gram maps have no prototype, so a claim about a "constructor" gets its weight and not Object's. */
  function map() { return Object.create(null); }

  function grams(text, n) {
    n = n || NGRAM;
    var t = String(text || '').toLowerCase().replace(/[^a-z0-9 ]+/g, '').replace(/ +/g, ' ').trim(), out = map();
    if (t.length < n) { if (t) out[t] = 1; return out; }
    for (var i = 0; i + n <= t.length; i++) { var g = t.slice(i, i + n); out[g] = (out[g] || 0) + 1; }
    return out;
  }

  function idf(docs) {
    var df = map(), out = map(), t;
    for (var i = 0; i < docs.length; i++) {
      var seen = map();
      for (var j = 0; j < docs[i].length; j++) seen[docs[i][j]] = true;
      for (t in seen) df[t] = (df[t] || 0) + 1;
    }
    for (t in df) out[t] = Math.max(0, Math.log((docs.length + 1) / (df[t] + 1)));
    return out;
  }

  function wjaccard(a, b, w) {
    if (!a.length || !b.length) return 0;
    var sa = map(), sb = map(), inter = 0, union = 0, t;
    for (var i = 0; i < a.length; i++) sa[a[i]] = true;
    for (var j = 0; j < b.length; j++) sb[b[j]] = true;
    for (t in sa) { union += w[t] || 0; if (sb[t]) inter += w[t] || 0; }
    for (t in sb) if (!sa[t]) union += w[t] || 0;
    return union > 0 ? inter / union : 0;
  }

  /* One claim's word list and unit-length weighted gram vector, computed once, as Similarity does per page. */
  function vec(text, model) {
    var g = grams(text), v = map(), norm = 0, k, x;
    for (k in g) { x = g[k] * (model.gidf[k] || 0); v[k] = x; norm += x * x; }
    norm = Math.sqrt(norm);
    var gv = map();
    if (norm) for (k in v) if (v[k]) gv[k] = v[k] / norm;
    return {w: words(text), gv: gv, size: Object.keys(gv).length};
  }

  function score(a, b, model) {
    if (typeof a === 'string') a = vec(a, model);
    if (typeof b === 'string') b = vec(b, model);
    var x = a.gv, y = b.gv, dot = 0;
    if (a.size > b.size) { x = b.gv; y = a.gv; }
    for (var k in x) dot += x[k] * (y[k] || 0);
    return 0.5 * wjaccard(a.w, b.w, model.widf) + 0.5 * dot;
  }

  function build(claims) {
    var ws = [], gs = [], i;
    for (i = 0; i < claims.length; i++) { ws.push(words(claims[i].text)); gs.push(Object.keys(grams(claims[i].text))); }
    var model = {claims: claims, widf: idf(ws), gidf: idf(gs), vecs: []};
    for (i = 0; i < claims.length; i++) model.vecs.push(vec(claims[i].text, model));
    return model;
  }

  /* intake._fold: words as they are compared, in small letters, with straight quotes, one space between them and no full stop at the end */
  function fold(t) {
    return String(t || '').toLowerCase().replace(/[\u2018\u2019]/g, "'").replace(/[\u201c\u201d]/g, '"').replace(/\s+/g, ' ').replace(/^[ .]+|[ .]+$/g, '');
  }

  function nearest(text, model, k, kinds) {
    var q = vec(text, model), out = [];
    if (!q.w.length && !q.size) return out;
    for (var i = 0; i < model.claims.length; i++) {
      if (kinds && kinds.indexOf(model.claims[i].kind) < 0) continue;
      var s = score(q, model.vecs[i], model);
      if (s >= FLAG) out.push({claim: model.claims[i], score: s, same: fold(text) === fold(model.claims[i].text)});
    }
    out.sort(function (p, r) { return r.score - p.score || (p.claim.key < r.claim.key ? -1 : 1); });
    return out.slice(0, k || 5);
  }

  /* ---------------------------------------------------------------- GitHub issue URLs (section C) */
  function query(params) {
    var parts = [];
    for (var i = 0; i < params.length; i++) if (params[i][1]) parts.push(params[i][0] + '=' + encodeURIComponent(params[i][1]));
    return parts.join('&');
  }

  /* at most n characters, cut at a word, as render_site.clip does */
  function clip(text, n) {
    text = String(text || '').replace(/\s+/g, ' ').replace(/^ | $/g, '');
    if (text.length <= n) return text;
    var cut = text.slice(0, n), sp = cut.lastIndexOf(' ');
    return (sp > 0 ? cut.slice(0, sp) : cut).replace(/[,;:]+$/, '') + '\u2026';
  }

  /* the title render_site.vote_title writes: the thumb clicked and the claim in words */
  function voteTitle(key, vote, on, text, onText) {
    var up = vote === 'agree';
    if (on) return (up ? '\uD83D\uDC4D Strong linkage' : '\uD83D\uDC4E Weak linkage') + ': "' + clip(text || key, 70) + '" ' +
      (up ? 'bears' : 'bears little') + ' on "' + clip(onText || on, 70) + '"';
    return (up ? '\uD83D\uDC4D Feels true' : '\uD83D\uDC4E Feels false') + ': ' + clip(text || key, 120);
  }

  /* on: the page the claim is a row on, for a vote on whether it bears there rather than on whether it is true;
     text and onText are the two claims in words, for the title */
  function voteUrl(repo, key, vote, on, text, onText) {
    return repo + '/issues/new?' + query([['template', 'vote.yml'], ['labels', 'vote'],
      ['title', voteTitle(key, vote, on, text, onText)], ['page', key], ['vote', vote], ['on', on]]);
  }

  /* ---------------------------------------------------------------- the title of a link to GitHub */
  /* A thumb, a share, a bet, a war, a market or a question's link on a page holds the form it opens and the fields
     intake reads, and nothing else. The issue's title, which says in words what is being posted before anything else
     on GitHub's page does, is added from the page's own words as the link is used, so the claim is not written out
     again inside every address. With scripts off the title is the form's own and every field is still filled in. */
  function field(href, name) {
    var m = new RegExp('[?&]' + name + '=([^&#]*)').exec(href);
    return m ? decodeURIComponent(m[1].replace(/\+/g, ' ')) : '';
  }
  /* the words of a heading or a cell itself, without the buttons and thumbs that stand in it */
  function ownWords(node) {
    var out = '';
    for (var i = 0; node && i < node.childNodes.length; i++) if (node.childNodes[i].nodeType === 3) out += node.childNodes[i].nodeValue;
    return out.replace(/\s+/g, ' ').replace(/^ | $/g, '');
  }
  function fileOf(address) { return String(address || '').replace(/[?#].*$/, '').replace(/^.*\//, ''); }
  /* a claim in words: the heading for the page being read, else the words that link to its page beside the link used */
  function wordsFor(key, link) {
    var file = key + '.html', row, links, i;
    if (fileOf(document.location && document.location.pathname) === file) return ownWords(document.querySelector('h1'));
    row = link.closest('tr') || link.closest('dd, p');
    links = row ? row.querySelectorAll('a[href]') : [];
    for (i = 0; i < links.length; i++) if (fileOf(links[i].getAttribute('href')) === file && links[i].className !== 'n') return links[i].textContent;
    return '';
  }
  var STAKES = {invest: {'for': 'Invest for', against: 'Invest against'}, sell: {'for': 'Sell shares for', against: 'Sell shares against'},
    bet: {'for': 'Bet for', against: 'Bet against'}, score: {higher: 'Bet the Score ends higher', lower: 'Bet the Score ends lower'}};
  function titleFor(link) {
    var href = link.getAttribute('href') || '', form = field(href, 'template'), key = field(href, 'page'), on = field(href, 'on');
    var words = key ? wordsFor(key, link) || key : '', what;
    if (form === 'vote.yml') return voteTitle(key, field(href, 'vote'), on, words, on && wordsFor(on, link));
    if (form === 'stake.yml') what = (STAKES[field(href, 'kind')] || {})[field(href, 'side')];
    if (form === 'war.yml') what = 'Start a war of ideas';
    if (form === 'market.yml') what = 'Link a market';
    if (form === 'elsewhere.yml') what = 'Also argued elsewhere';
    if (what) return what + ': ' + clip(words, 110);
    if (form === 'outline.yml') return 'Reason Outline: ' + fileOf(document.location && document.location.pathname).replace(/\.html$/, '');
    if (form === 'contribute.yml') return link.textContent.replace(/\s+/g, ' ') + ': ';
    return '';
  }
  /* what a post is, before the one colon that ends it: intake takes what follows the first colon as the claim */
  function lead(words) { return words.replace(/[:\s]*$/, '').replace(/\s*:\s*/g, ', ') + ': '; }
  /* gives a link to one of GitHub's forms its title, and a new tab, so the page being read is kept */
  function finish(link) {
    var href = link.getAttribute('href'), title;
    if (!link.getAttribute('target')) { link.setAttribute('target', '_blank'); link.setAttribute('rel', 'nofollow noopener'); }
    if (onPhone(root.navigator) && field(href, 'template') === 'contribute.yml' && field(href, 'page')) {
      /* the claim is typed on GitHub, in the app's one box, so the title says only where it goes and as what */
      var place = ['page', 'section', 'side', 'tag', 'row'].map(function (k) { return field(href, k) || (k === 'side' ? 'agree' : ''); }).join(' ').trim();
      title = (field(href, 'title') || titleFor(link)).replace(/\s*\[[^\[\]]*\]\s*$/, '');
      link.setAttribute('href', href.replace(/&title=[^&]*/, '') + (/[?&]labels=/.test(href) ? '' : '&labels=contribution') +
        '&title=' + encodeURIComponent(lead(title) + '[' + place + ']'));
      return;
    }
    if (/[?&]title=/.test(href)) return;
    title = titleFor(link);
    if (title) link.setAttribute('href', href + '&title=' + encodeURIComponent(title));
  }

  /* GitHub's phone app takes over a link to one of its forms and keeps the title, but none of the fields. So on a phone
     the title holds the whole claim and ends in where it goes, [page section side =category] or [belief topic], which
     intake.from_title reads back when the fields are missing. A + says more was typed than a title carries. A claim too
     long for GitHub's title gets no ending, so a cut claim is never filed as if it were whole. */
  var TITLE_MAX = 250;
  function onPhone(nav) {
    return !!nav && (/Android|iPhone|iPad|iPod/.test(nav.userAgent || '') || (/Macintosh/.test(nav.userAgent || '') && nav.maxTouchPoints > 1));
  }
  function phoneTitle(prefix, text, section, side, page, fields) {
    var belief = section === 'belief', more = false, k, whole, topic, category,
      known = ['title', 'template', 'labels', 'text', 'page', 'section', 'side', belief ? 'topic' : 'category'],
      tag = belief ? '' : fields.tag || '';
    if (!belief) known.push('tag', tag ? 'row' : 'tag');
    topic = (fields.topic || '').replace(/[\[\]]+/g, ' ').replace(/\s+/g, ' ').trim();
    category = fields.category || '';
    if (/[\s\[\]]/.test(category)) { more = true; category = ''; }
    for (k in fields) if (fields[k] && known.indexOf(k) < 0) more = true;
    whole = prefix + ': ' + text.replace(/\s+/g, ' ') + ' [' + (belief ? ['belief', topic] : [page, section, side, category && '=' + category, tag, tag && fields.row]).join(' ').replace(/\s+/g, ' ').trim() + (more ? ' +' : '') + ']';
    return text && whole.length <= TITLE_MAX ? whole : prefix + ': ' + text.slice(0, 60);
  }

  /* fields: {text, source, why, topic, agree, disagree}. The free text is cut until the query fits GitHub's
     limit; the form has the rest typed by the person anyway. The one-line inputs are capped up front so the
     fixed part can never be over the limit on its own. */
  function issueUrl(repo, section, side, page, fields, phone) {
    var belief = section === 'belief', title = (fields.title || '').replace(/:\s*$/, '') || (belief ? TITLES.belief : TITLES[section]);
    if (typeof title === 'object') title = title[side] || title.agree;
    if (!title) title = section.charAt(0).toUpperCase() + section.slice(1).replace(/_/g, ' ');
    var text = fields.text || '', source = (fields.source || '').slice(0, 500), topic = (fields.topic || '').slice(0, 200);
    var heading = phone ? phoneTitle(title, text, section, side, page, fields) : title + ': ' + text.slice(0, 60);
    var fixed = query(belief ?
      [['template', 'belief.yml'], ['labels', 'belief'], ['title', heading],
       ['topic', topic], ['source', source]] :
      [['template', 'contribute.yml'], ['labels', 'contribution'], ['title', heading],
       ['page', page], ['section', section], ['side', side], ['category', (fields.category || '').slice(0, 60)],
       ['source', source], ['url', (fields.url || '').slice(0, 500)], ['date', (fields.date || '').slice(0, 10)],
       ['magnitude', (fields.magnitude || '').slice(0, 30)], ['mag_low', (fields.mag_low || '').slice(0, 30)],
       ['mag_high', (fields.mag_high || '').slice(0, 30)], ['units', (fields.units || '').slice(0, 200)],
       ['who', (fields.who || '').slice(0, 300)], ['reading', (fields.reading || '').slice(0, 500)],
       ['tag', (fields.tag || '').slice(0, 60)], ['row', (fields.row || '').slice(0, 200)]]);
    var free = [['text', text], ['why', fields.why], ['agree', fields.agree], ['disagree', fields.disagree]], q, before;
    while (true) {
      q = fixed + '&' + query(free);
      if (q.length <= QUERY_MAX) break;
      before = q.length;
      for (var i = 0; i < free.length; i++) free[i][1] = (free[i][1] || '').slice(0, Math.floor((free[i][1] || '').length * 0.8));
      if ((fixed + '&' + query(free)).length === before) break;
    }
    return repo + '/issues/new?' + q;
  }

  /* ---------------------------------------------------------------- the page (section E) */
  var index = {model: null, waiting: [], started: false};

  function loadIndex(path, done) {
    if (index.model) return done(index.model);
    index.waiting.push(done);
    if (index.started) return;
    index.started = true;
    var xhr = new XMLHttpRequest();
    xhr.open('GET', path, true);
    xhr.onload = function () {
      if (xhr.status < 200 || xhr.status >= 300) return;
      index.model = build(JSON.parse(xhr.responseText).claims);
      var w = index.waiting; index.waiting = [];
      for (var i = 0; i < w.length; i++) w[i](index.model);
    };
    xhr.send();
  }

  function el(tag, text, attrs) {
    var node = document.createElement(tag);
    if (text) node.appendChild(document.createTextNode(text));
    for (var k in attrs || {}) node.setAttribute(k, attrs[k]);
    return node;
  }

  /* Does the page being read list the claim? An entry is the link its line opens with, in a part that takes entries,
     so the page itself is the record. A claim the page only names (a related belief, what a reason rests on, a page
     it is used on) can still be added to it. A topic's tables show what the beliefs beneath it hold in the same
     cells as what is filed there, so there the answer is always no, and intake says what the topic has already. */
  function listedHere(key) {
    var links = document.querySelectorAll('a[href="' + key + '.html"]'), i, cell, part;
    for (i = 0; i < links.length; i++) {
      cell = links[i].parentNode;
      part = cell.matches('td.t') && cell.closest('section');
      if (part && part.querySelector(ADD)) return true;
    }
    return false;
  }

  /* The text a reader typed is the issue as GitHub renders a filled-in form: one "### Label" heading per
     field. The intake Action reads exactly this, so pasted text parses the same as a submitted form. */
  function issueText(form) {
    var belief = form.getAttribute('data-section') === 'belief', labels = belief ? BELIEF_LABELS : LABELS;
    var inputs = form.querySelectorAll('[name]'), out = [], seen = {}, k;
    for (var i = 0; i < inputs.length; i++) {
      var n = inputs[i].name;
      if (!labels[n] || seen[n]) continue;
      seen[n] = true;
      out.push('### ' + labels[n] + '\n\n' + (inputs[i].value.trim() || '_No response_'));
    }
    for (k in labels) if (!seen[k]) out.push('### ' + labels[k] + '\n\n_No response_');
    return out.join('\n\n') + '\n';
  }

  function copyText(form, status, told) {
    while (status.firstChild) status.removeChild(status.firstChild);
    var text = issueText(form), done = function () { status.textContent = told || 'Copied. Paste it into an email or message to the maintainer, or into a new issue on GitHub.'; };
    if (root.navigator && root.navigator.clipboard && root.navigator.clipboard.writeText) root.navigator.clipboard.writeText(text).then(done, fallback);
    else fallback();
    function fallback() {
      var ta = el('textarea', text, {'aria-label': 'Your submission as text', readonly: 'readonly', rows: '6'});
      status.textContent = 'Copy this text and send it to the maintainer:';
      status.appendChild(ta); ta.select();
    }
  }

  /* standalone.py, word for word: the words in a claim that point at something the claim does not name. A claim is
     read on its own page, away from the page it was typed under, so the hint is there while it is being typed. */
  var OPENERS = ['it', 'its', 'they', 'their', 'them', 'this', 'that', 'these', 'those', 'he', 'she', 'his', 'her', 'such'];
  var EMPTY_IT = ['is', 'was', 'takes', 'took', 'remains', 'seems'], MODALS = ['will', 'would', 'may', 'might', 'could', 'should', 'must'];
  var SAYS_WHICH = ['who', 'whom', 'whose', 'that', 'which', 'with', 'without', 'in', 'of', 'at', 'on', 'from', 'under'];
  var LINKS = ['is', 'are', 'was', 'were', 'be', 'been', 'has', 'have', 'had', 'would', 'will', 'could', 'can', 'may', 'might', 'should', 'must', 'does', 'do',
    'did', 'and', 'or', 'but', 'as', 'than', 'to', 'by', 'so', 'because', 'while', 'when', 'if', 'of', 'in', 'on', 'at', 'for', 'from', 'with', 'that', 'which', 'who'];
  var STOPS = ['the', 'a', 'an', 'not', 'no', 'very', 'more', 'most', 'less', 'same', 'other', 'two', 'three', 'new', 'old', 'first', 'last', 'many', 'few', 'all', 'some'];
  var REACH = 3, IT_REACH = 4, PAIRS = {'"': '"', '“': '”', "'": "'’", '‘': "'’"};
  function has(list, w) { return list.indexOf(w) >= 0; }
  function alpha(c) { return c.toLowerCase() !== c.toUpperCase(); }
  function unquoted(text) {
    text = String(text || '');
    var out = '', i = 0, n = text.length;
    while (i < n) {
      var ch = text.charAt(i), single = ch === "'" || ch === '‘';
      var before = i === 0 || !(alpha(text.charAt(i - 1)) || /[0-9]/.test(text.charAt(i - 1)));
      if (PAIRS.hasOwnProperty(ch) && (!single || (before && i + 1 < n && !/\s/.test(text.charAt(i + 1))))) {
        var j = i + 1;
        while (j < n && !(PAIRS[ch].indexOf(text.charAt(j)) >= 0 && (!single || j + 1 >= n || !alpha(text.charAt(j + 1))))) j++;
        if (j < n) { out += ' Quoted '; i = j + 1; continue; }
      }
      out += ch; i++;
    }
    return out;
  }
  function stemOf(word) {
    var w = word.toLowerCase().replace(/’/g, "'"), ends = [['ies', 'y'], ['es', ''], ['s', '']];
    if (w.slice(-2) === "'s") w = w.slice(0, -2);
    w = w.replace(/^'+|'+$/g, '');
    for (var i = 0; i < ends.length; i++) {
      var cut = w.length - ends[i][0].length;
      if (cut >= 3 && w.slice(cut) === ends[i][0]) return w.slice(0, cut) + ends[i][1];
    }
    return w;
  }
  function pointers(text) {
    var plain = unquoted(text), found = plain.match(/[A-Za-z][A-Za-z'’-]*/g) || [], low = [], stems = [], out = [], i, m;
    for (i = 0; i < found.length; i++) { low.push(found[i].toLowerCase().replace(/’/g, "'")); stems.push(stemOf(found[i])); }
    function at(k) { return k >= 0 && k < low.length ? low[k] : ''; }
    function named(k) {
      for (var j = k + 1; j < Math.min(k + 1 + REACH, low.length); j++) {
        if (has(LINKS, low[j])) return false;
        if (!has(STOPS, low[j]) && stems[j].length > 2 && has(stems.slice(0, k), stems[j])) return true;
      }
      return false;
    }
    function emptyIt() {
      var verb = has(MODALS, at(1)) && at(2) === 'be' ? 2 : has(EMPTY_IT, at(1)) ? 1 : 0;
      for (var j = verb + 1; verb && j < verb + 1 + IT_REACH; j++) if (at(j) === 'that' || at(j) === 'to') return true;
      return false;
    }
    for (i = 0; i < low.length; i++) {
      var w = low[i], next = stemOf(at(i + 1)), two = found.slice(i, i + 2).join(' ');
      if (i === 0 && has(OPENERS, w)) {
        if (!(w === 'it' && emptyIt()) && !((w === 'those' || w === 'such') && has(SAYS_WHICH, at(1))) && !(w === 'this' && next === 'century')) out.push(two);
      } else if (w === 'this' || w === 'these') {
        if (next !== 'century' && !named(i)) out.push(two);
      } else if (w === 'the' && next === 'belief') {
        if (at(i + 2) !== 'that' && at(i + 2) !== 'in' && !has(stems.slice(0, i), 'belief')) out.push(two);
      }
    }
    if ((m = plain.match(/\bat issue\b/i))) out.push(m[0]);
    if ((m = plain.match(/\bin question\b/i))) out.push(m[0]);
    return out;
  }
  function showWording(note, text) {
    var said = pointers(text);
    note.textContent = said.length ? '"' + said.join('", "') + '" ' + (said.length === 1 ? 'points' : 'point') + ' at something this sentence does not name. ' +
      'A claim is read on its own page, so say what it is: "a ban on officials owning individual stocks", not "these rules".' : '';
  }

  /* A thumb says what a reader feels, in one click and with no account: it is kept in this browser and sent nowhere,
     because the site has no server to send it to. A second click takes it back and the other thumb changes it. The
     figure beside a thumb stays the count everyone sees, so the note says where this vote is and links the filled-in
     GitHub form, the thumb's own address, for a reader who wants it counted there. With scripts off, or with a key
     held, the thumb is that link. */
  var VOTES = 'ise-votes', RATINGS = 'ise-ratings';         /* RATINGS: page key -> 1 to 10, how much this reader supports it */
  var held = {};                       /* what this visit chose, for a browser that will not store it */
  function parseVote(href) {
    var q = {}, parts = String(href || '').replace(/^[^?]*\??/, '').split('&');
    for (var i = 0; i < parts.length; i++) { var at = parts[i].indexOf('='); if (at > 0) q[parts[i].slice(0, at)] = decodeURIComponent(parts[i].slice(at + 1)); }
    if (!q.page || (q.vote !== 'agree' && q.vote !== 'disagree')) return null;
    return {id: q.page + (q.on ? ' ' + q.on : ''), vote: q.vote};
  }
  function castVote(votes, v) {
    var out = {}, k;
    for (k in votes) if (Object.prototype.hasOwnProperty.call(votes, k)) out[k] = votes[k];
    if (out[v.id] === v.vote) delete out[v.id]; else out[v.id] = v.vote;
    return out;
  }
  function readKept(name) {
    try { var got = JSON.parse(root.localStorage.getItem(name) || '{}'); return got && typeof got === 'object' && !held[name] ? got : held[name] || {}; }
    catch (e) { return held[name] || {}; }
  }
  function keep(name, all) {
    try { root.localStorage.setItem(name, JSON.stringify(all)); delete held[name]; return true; } catch (e) { held[name] = all; return false; }
  }
  /* every thumb in a part of the page drawn as this reader left it; kept is false when the browser would not store the vote */
  function showVotes(scope, kept) {
    if (signed()) return;
    var votes = readKept(VOTES), thumbs = scope.querySelectorAll('a.vote');
    for (var i = 0; i < thumbs.length; i++) {
      var a = thumbs[i], v = parseVote(a.getAttribute('href')), on = !!v && votes[v.id] === v.vote, box = a.parentNode;
      if (!v) continue;
      a.setAttribute('role', 'button');
      a.setAttribute('aria-pressed', on ? 'true' : 'false');
      var old = box.querySelector('.mine[data-vote="' + v.vote + '"]');
      if (old) box.removeChild(old);
      if (!on) continue;
      var sr = a.querySelector('.sr'), word = (sr || a).textContent.replace(/^feels /i, '');
      var note = el('span', 'Feels ' + word + ' to you. ' + (kept === false ? 'This browser will not save it. ' : 'Saved in this browser only. '),
        {'class': 'vn mine', 'data-vote': v.vote, role: 'status'});
      note.appendChild(ACCT ? el('a', 'Sign in to count it', {'class': 'signin', href: UP + 'account.html'}) :
        el('a', 'Count it for everyone (GitHub account)', {href: a.getAttribute('href'), target: '_blank', rel: 'nofollow noopener'}));
      box.appendChild(note);
    }
  }
  /* On a claim's own page: how much the reader supports it, 1 to 10. The same number again takes it back. */
  function showRating(box, kept) {
    if (signed()) return;
    var got = readKept(RATINGS)[box.getAttribute('data-rate')], buttons = box.querySelectorAll('button');
    for (var i = 0; i < buttons.length; i++) buttons[i].setAttribute('aria-pressed', String(got === i + 1));
    box.querySelector('.said').textContent = !got ? '1 is not at all, 10 is completely.' :
      'You said ' + got + '. ' + (kept === false ? 'This browser will not save it.' : 'Saved in this browser only.');
  }
  function wireRating(box) {
    var ask = 'How much do you support this ' + box.getAttribute('data-noun') + '?';
    box.setAttribute('role', 'group');
    box.setAttribute('aria-label', ask);
    box.appendChild(el('span', ask, {'class': 'q'}));
    for (var n = 1; n <= 10; n++) box.appendChild(el('button', String(n), {type: 'button'}));
    box.appendChild(el('span', '', {'class': 'said', role: 'status'}));
    box.addEventListener('click', function (ev) {
      if (!ev.target || ev.target.tagName !== 'BUTTON') return;
      showRating(box, keep(RATINGS, castVote(readKept(RATINGS), {id: box.getAttribute('data-rate'), vote: Number(ev.target.textContent)})));
    });
    showRating(box);
  }
  function wireVotes() {
    var scales = document.querySelectorAll('.rate[data-rate]');
    for (var i = 0; i < scales.length; i++) wireRating(scales[i]);
    var use = function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest('a.vote') : null, v = a && parseVote(a.getAttribute('href'));
      if (!v || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
      if (ev.type === 'keydown' && ev.key !== ' ') return;
      ev.preventDefault();
      showVotes(document, keep(VOTES, castVote(readKept(VOTES), v)));
    };
    document.addEventListener('click', use);
    document.addEventListener('keydown', use);     /* a button answers to the space bar; a link does not */
    root.addEventListener('storage', function (ev) { if (ev.key === VOTES) showVotes(document); });
    showVotes(document);
  }

  /* Whether anything is typed beside the claim itself: a source, a reading, an estimate. The topic a belief is proposed
     for is nothing new about a belief the site has. */
  function typedBeside(form) {
    var inputs = form.querySelectorAll('input[name]');
    for (var i = 0; i < inputs.length; i++) if (inputs[i].getAttribute('type') !== 'hidden' && inputs[i].name !== 'topic' && inputs[i].value.trim()) return true;
    return false;
  }
  /* The claim is listed on this page already: the button opens its own page, where the thumbs are, unless there is
     something new about it to send. */
  function sayHere(form) {
    if (form.openPage) form.querySelector('button[type=submit]').textContent = typedBeside(form) ? 'Already here: send what is new about it' : 'This is already here: open it and vote';
  }

  function showMatches(form, matches) {
    var dup = form.querySelector('.dup'), button = form.querySelector('button[type=submit]');
    var repo = form.getAttribute('data-repo'), site = (form.getAttribute('data-index') || '').replace(/data\/[^\/]*$/, '');
    while (dup.firstChild) dup.removeChild(dup.firstChild);
    form.openPage = null;
    button.textContent = button.getAttribute('data-label') || button.textContent;
    if (!matches.length) return;
    /* a proposed belief has one place on the site; any other claim can be listed on one page more */
    var section = form.getAttribute('data-section'), merged = matches[0].same && NOT_A_CLAIM.indexOf(section) < 0;
    var top = matches[0].claim, here = merged && (section === 'belief' || listedHere(top.key));
    if (here) { form.openPage = top.page ? site + top.page : null; sayHere(form); }
    /* on the site, but not on this page: submitting places the claim already here as a row on this page */
    else if (merged) button.textContent = 'Already on the site; add it here as well';
    dup.appendChild(el('span', merged ? 'Already on the site: ' : 'Is it one of these? '));
    var list = el('ul');
    for (var i = 0; i < matches.length; i++) {
      var c = matches[i].claim, li = el('li');
      li.appendChild(c.page ? el('a', c.text, {href: site + c.page}) : el('span', c.text + (c.draft ? ' (a draft)' : '')));
      li.appendChild(document.createTextNode(' It is this one: '));
      li.appendChild(el('a', 'feels true', {'class': 'vote', href: voteUrl(repo, c.key, 'agree', null, c.text), rel: 'nofollow'}));
      li.appendChild(document.createTextNode(' / '));
      li.appendChild(el('a', 'feels false', {'class': 'vote', href: voteUrl(repo, c.key, 'disagree', null, c.text), rel: 'nofollow'}));
      list.appendChild(li);
    }
    dup.appendChild(list);
    showVotes(dup);
  }

  function wireForm(form) {
    var text = form.querySelector('textarea[name=text], input[name=text]'), timer = null;
    var button = form.querySelector('button[type=submit]'), section = form.getAttribute('data-section');
    if (!text || !button) return;
    var kinds = INTEREST_SECTIONS.indexOf(section) >= 0 ? ['interest'] : ['belief', 'claim'];
    button.setAttribute('data-label', button.textContent);
    /* the form is a pop-up its link opens: the cursor goes where the typing does */
    form.setAttribute('data-wired', '');
    form.addEventListener('toggle', function (ev) { if (ev.newState === 'open') text.focus(); });
    if (form.hasAttribute('popover')) form.insertBefore(el('button', '\u00d7', {type: 'button', 'class': 'x', 'aria-label': 'Close',
      popovertarget: form.id, popovertargetaction: 'hide'}), form.firstChild);
    /* no account needed: the whole submission as text, on the clipboard */
    var status = el('span', '', {'class': 'copied', role: 'status'});
    var copy = el('button', 'Copy as text', {type: 'button', 'class': 'copy', title: 'Put this submission on the clipboard as text, to send without a GitHub account'});
    copy.addEventListener('click', function () { copyText(form, status); });
    button.parentNode.insertBefore(copy, button.nextSibling);
    copy.parentNode.insertBefore(status, copy.nextSibling);
    var wording = el('p', '', {'class': 'lean', role: 'status'});
    text.parentNode.insertBefore(wording, text.nextSibling);
    text.addEventListener('input', function () {
      showWording(wording, text.value);
      if (timer) clearTimeout(timer);
      timer = setTimeout(function () {
        loadIndex(form.getAttribute('data-index'), function (model) {
          showMatches(form, text.value.trim() ? nearest(text.value, model, 5, kinds) : []);
        });
      }, DEBOUNCE);
    });
    form.addEventListener('input', function () { sayHere(form); });
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      if (form.openPage && !typedBeside(form)) { window.location.href = form.openPage; return; }
      var fields = {}, inputs = form.querySelectorAll('[name]');
      for (var i = 0; i < inputs.length; i++) fields[inputs[i].name] = inputs[i].value.trim();
      var url = issueUrl(form.getAttribute('data-repo'), section, form.getAttribute('data-side'), form.getAttribute('data-page'), fields, onPhone(root.navigator));
      if (onPhone(root.navigator)) copyText(form, status, 'If GitHub opens with an empty box, paste into it: your whole post is copied.');
      window.open(url, '_blank', 'noopener');
    });
  }

  /* ---------------------------------------------------------------- forms built when asked for */
  /* A page carries one link for each table and no form. data/forms.html holds every form once, and a link's form
     is built from it the first time the link is used. Until the forms have arrived, and if they never do, the
     link is what its address says, GitHub's own form for that table, so a click always does something. */
  var SCRIPT = typeof document !== 'undefined' && document.currentScript;
  /* how this page reaches the site root, read from the address the page loaded this script by */
  var UP = ((SCRIPT && SCRIPT.getAttribute('src')) || '').replace(/[^\/]*$/, '');
  var lazy = {forms: null, started: false, pending: null};
  /* Reader accounts (account.js) load only where the build switched them on (data-acct on this script's tag) and the reader
     is signed in, has come back from signing in, or asks to. Signed in, that script keeps and draws the thumbs. */
  var ACCT = !!SCRIPT && SCRIPT.getAttribute('data-acct') != null, acct = null;
  function signed() { return !!(root && root.ISEAccount && root.ISEAccount.on()); }
  function account(again) {
    if (!acct) { acct = el('script', '', {src: UP + 'account.js'}); document.head.appendChild(acct); }
    if (again) acct.addEventListener('load', function () { again.click(); });
  }
  function showKept() {
    var scales = document.querySelectorAll('.rate[data-rate]');
    for (var i = 0; i < scales.length; i++) showRating(scales[i]);
    showVotes(document);
  }

  function useForms(markup) {
    var box = document.createElement('div'), found, i;
    box.innerHTML = markup;
    found = box.querySelectorAll('form.add');
    lazy.forms = map();
    for (i = 0; i < found.length; i++) lazy.forms[found[i].getAttribute('data-section') + ' ' + found[i].getAttribute('data-side')] = found[i];
    if (lazy.pending) openForm(lazy.pending);
  }

  function loadForms() {
    if (lazy.started) return;
    lazy.started = true;
    var xhr = new XMLHttpRequest();
    xhr.open('GET', UP + 'data/forms.html', true);
    xhr.onload = function () { if (xhr.status >= 200 && xhr.status < 300) useForms(xhr.responseText); };
    xhr.send();
  }

  /* An Add link is a button of the small form at the page's foot that goes to GitHub (render_site.github_forms):
     the button is the table, and the form it names holds the page and the side. */
  var ADD = 'button.addlink[name="section"]';
  function said(link, name) {
    var form = document.getElementById(link.getAttribute('form')), input = form && form.querySelector('input[name=' + name + ']');
    return input ? input.getAttribute('value') : '';
  }

  /* On a phone, a press the forms have not arrived for goes to GitHub with its title saying where the post goes. */
  function placed(link) {
    var foot = document.getElementById(link.getAttribute('form')), title = foot && foot.querySelector('input[name=title]');
    if (!foot || !onPhone(root.navigator)) return;
    if (!title) { title = el('input', '', {type: 'hidden', name: 'title'}); foot.appendChild(title); }
    title.setAttribute('value', lead(link.textContent.replace(/\s+/g, ' ')) + '[' + [said(link, 'page'), link.getAttribute('value'), said(link, 'side') || 'agree'].join(' ') + ']');
  }

  /* The form a link opens, built on first use and kept, so what was typed is still there the next time. The link
     says everything the form does not: the table and the side, the page, the heading (its own words) and any wording
     that differs on this page (data-o). Null until the forms are in. */
  function formFor(link) {
    var form = link.nextElementSibling, section = link.getAttribute('value'), side = said(link, 'side') || 'agree';
    if (form && form.id === link.id + '-form') return form;
    var src = lazy.forms && (lazy.forms[section + ' ' + side] || lazy.forms[section + ' agree']);
    if (!src) return null;
    var page = said(link, 'page');
    var o = JSON.parse(link.getAttribute('data-o') || '{}');
    function set(sel, fn) { var node = form.querySelector(sel); if (node) fn(node); }
    form = src.cloneNode(true);
    form.id = link.id + '-form';
    form.setAttribute('data-index', UP + 'data/claims_index.json');
    form.setAttribute('data-page', page);
    form.setAttribute('data-side', side);
    set('input[name=page]', function (n) { n.value = page; });
    set('[name=side]', function (n) { n.value = side; });
    set('label', function (n) { n.textContent = link.textContent; });
    if (o.hint) set('[name=text]', function (n) { n.setAttribute('placeholder', o.hint); });
    if (o.source) set('[name=source]', function (n) { n.setAttribute('placeholder', o.source); n.setAttribute('aria-label', o.source); });
    if (o.sides) set('select[name=side]', function (n) {
      for (var i = 0, options = n.querySelectorAll('option'); i < options.length; i++) options[i].textContent = o.sides[i];
    });
    link.parentNode.insertBefore(form, link.nextSibling);
    wireForm(form);
    return form;
  }

  /* A link that posts one kind of answer about a named page or one argument listed on it (the respond page's "post one",
     the questions at the foot of a claim page) opens the table's own form here, filled in from the link's address. Sent
     straight to GitHub, a reader with no account met a sign-in page before anywhere to type, and nothing compared the
     words with the claims the site has. Null until the forms are in, and for a link that names no page. */
  var POST = 'a[href*="/issues/new?template=contribute.yml"]';
  function postFor(link) {
    var href = link.getAttribute('href') || '', section = field(href, 'section'), side = field(href, 'side') || 'agree';
    var page = field(href, 'page'), tag = field(href, 'tag'), row = field(href, 'row'), form = link.nextElementSibling;
    if (!page || !section || !tag) return null;
    if (form && form.getAttribute('data-post') === href) return form;
    var src = lazy.forms && (lazy.forms[section + ' ' + side] || lazy.forms[section + ' agree']);
    if (!src) return null;
    function set(sel, fn) { var node = form.querySelector(sel); if (node) fn(node); }
    var heading = (field(href, 'title') || link.textContent).replace(/\s+/g, ' ').replace(/[:\s]*(\[[^\[\]]*\])?[:\s]*$/, ''), about = document.getElementById('row');
    form = src.cloneNode(true);
    form.id = 'post-' + tag.replace(/[^a-z0-9]+/g, '-') + (row ? '' : '-' + section);
    form.setAttribute('data-post', href);
    form.setAttribute('data-index', UP + 'data/claims_index.json');
    form.setAttribute('data-page', page);
    form.setAttribute('data-side', side);
    set('input[name=page]', function (n) { n.value = page; });
    set('[name=side]', function (n) { n.value = side; });
    set('input[name=title]', function (n) { n.value = heading + ': '; });
    /* the kind of answer, then what is being answered, in the words the page names it by */
    set('label', function (n) {
      n.textContent = heading;
      if (row && about && about.textContent) n.parentNode.insertBefore(el('p', about.textContent, {'class': 'fine about'}), n.nextSibling);
    });
    form.insertBefore(el('input', '', {type: 'hidden', name: 'tag', value: tag}), form.firstChild);
    if (row) form.insertBefore(el('input', '', {type: 'hidden', name: 'row', value: row}), form.firstChild);
    link.parentNode.insertBefore(form, link.nextSibling);
    wireForm(form);
    return form;
  }

  /* over the page where the browser can do that, and otherwise in place under its link, where it already is */
  function show(form) {
    if (form.showPopover && form.hasAttribute('popover')) { try { form.showPopover(); } catch (e) { /* open already */ } return; }
    var text = form.querySelector('[name=text]');
    if (text) text.focus();
  }

  /* asked only of a browser that opens popovers, which is one that can read the selector */
  function isOpen(form) { return !!(form && form.showPopover && form.hasAttribute('popover') && form.matches(':popover-open')); }

  /* A link to a form's id opens the form, whether it is followed on the page or arrived at from elsewhere:
     the page moves to the table the row would join, and the form opens over it. The id is the link's when the
     form is built on demand; if the forms are still on their way, the form opens when they arrive. */
  function openForm(id) {
    var node = id && document.getElementById(id), form;
    lazy.pending = null;
    if (!node) return false;
    if (node.getAttribute('name') === 'section') {
      if (node.scrollIntoView) node.scrollIntoView({block: 'center'});
      form = formFor(node);
      if (!form) { if (!lazy.forms) { lazy.pending = id; loadForms(); } return false; }
      show(form);
      return true;
    }
    if (!node.showPopover || !node.hasAttribute('popover') || !node.hasAttribute('data-wired')) return false;
    var link = document.querySelector('[popovertarget="' + id + '"]:not(.x)');
    if (link && link.scrollIntoView) link.scrollIntoView({block: 'center'});
    try { node.showPopover(); } catch (e) { /* open already */ }
    return true;
  }

  function wire(scope) {
    var forms = (scope || document).querySelectorAll('form.add');
    for (var i = 0; i < forms.length; i++) wireForm(forms[i]);
    if (scope) return;
    if (document.querySelector(ADD) || document.querySelector(POST)) {
      /* the forms are for later: they are fetched once the page has loaded and the browser has nothing else to do */
      var later = function () { if (root.requestIdleCallback) root.requestIdleCallback(loadForms, {timeout: 3000}); else root.setTimeout(loadForms, 200); };
      if (document.readyState === 'complete') later(); else root.addEventListener('load', later);
    }
    openForm(root.location.hash.slice(1));
    root.addEventListener('hashchange', function () { openForm(root.location.hash.slice(1)); });
    /* A link to one of GitHub's forms gets its title and its new tab as it is used (finish), by a press, by the keyboard
       or by the menu that copies its address, and not in the page's markup, which can hold hundreds of them. */
    var used = function (ev) {
      var link = ev.target && ev.target.closest ? ev.target.closest('a[href*="/issues/new?template="]') : null;
      if (link) finish(link);
    };
    document.addEventListener('pointerdown', used, true);
    document.addEventListener('click', used, true);
    wireVotes();
    if (ACCT) {
      if (readKept('ise-session').access_token || /[#&?](code|access_token|error|error_description)=/.test(root.location.hash + root.location.search)) account();
      document.addEventListener('click', function (ev) {
        var a = ev.target && ev.target.closest ? ev.target.closest('a.signin') : null;
        if (a && !root.ISEAccount) { ev.preventDefault(); account(a); }
      });
    }
    /* A link whose form is open closes it, as a button that opens a popover does. The browser has already closed
       the form by the time the click arrives, because the press landed outside it, so the press is what is asked. */
    var closing = null;
    document.addEventListener('pointerdown', function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest(ADD) || ev.target.closest(POST) : null;
      closing = a && isOpen(a.nextElementSibling) ? a : null;
    });
    document.addEventListener('click', function (ev) {
      var at = ev.target && ev.target.closest ? ev.target : null, a = at && at.closest(ADD), form;
      if (a) {
        /* with a key held the reader asked for a new tab or window, and GitHub's form opens in it */
        form = ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey ? null : formFor(a);
        if (!form) { placed(a); return; }
        ev.preventDefault();
        if (closing === a || isOpen(form)) { if (isOpen(form)) form.hidePopover(); } else show(form);
        closing = null;
        return;
      }
      a = at && at.closest(POST);
      form = a && !(ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) ? postFor(a) : null;
      if (form) {
        ev.preventDefault();
        if (closing === a || isOpen(form)) { if (isOpen(form)) form.hidePopover(); } else show(form);
        closing = null;
        return;
      }
      a = at && at.closest('a[href^="#add-"]');
      if (a && openForm(a.getAttribute('href').slice(1))) ev.preventDefault();
    });
    /* A middle press, and Enter with Ctrl or Cmd held, open a link in a new tab and do nothing to a button. An Add link
       reads as a link, so both open GitHub's form for its table, as they do on every other link of the page. */
    var elsewhere = function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest(ADD) : null, form = a && document.getElementById(a.getAttribute('form'));
      if (!form || !form.requestSubmit || !(ev.type === 'auxclick' ? ev.button === 1 : ev.key === 'Enter' && (ev.ctrlKey || ev.metaKey))) return;
      ev.preventDefault();
      form.requestSubmit(a);
    };
    document.addEventListener('auxclick', elsewhere);
    document.addEventListener('keydown', elsewhere);
  }

  var api = {FLAG: FLAG, words: words, grams: grams, idf: idf, score: score, build: build, fold: fold,
    nearest: nearest, voteUrl: voteUrl, voteTitle: voteTitle, parseVote: parseVote, castVote: castVote, titleFor: titleFor, issueUrl: issueUrl, onPhone: onPhone, wire: wire, openForm: openForm, useForms: useForms, formFor: formFor, postFor: postFor,
    listedHere: listedHere, pointers: pointers, INTEREST_SECTIONS: INTEREST_SECTIONS, NOT_A_CLAIM: NOT_A_CLAIM, showKept: showKept};
  if (typeof module !== 'undefined') module.exports = api;
  if (root) {
    root.ISEContribute = api;
    if (root.document && root.document.readyState !== 'loading') wire();
    else if (root.document) root.document.addEventListener('DOMContentLoaded', function () { wire(); });
  }
})(typeof window !== 'undefined' ? window : null);
