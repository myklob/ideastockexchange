/* Forecasting: a reader's own forecasts of the site's dated predictions, scored once each is settled (forecast.html).

   The first half is arithmetic with no page in it, so the tests run it under node. It reads data/forecasts.json
   (forecasting.py writes it) and one document of forecasts, and changes neither. The second half draws the page. The
   document lives in the reader's own browser and is sent nowhere, and no score on the site reads it. Plain ES5, no
   dependencies. */
(function (root) {
  'use strict';
  var VERSION = 1, STORE = 'ise.my-forecasts', PER = 20;
  var KEY_OK = /^[\w.~-]+$/, DAY_OK = /^\d{4}-\d\d-\d\d$/;

  function map() { return Object.create(null); }
  function whole(v) { return typeof v === 'number' && isFinite(v) && Math.floor(v) === v; }

  /* ---------------------------------------------------------------- the reader's document */
  function fresh() { return {version: VERSION, forecasts: map()}; }

  /* A saved document read into a clean one: only what this version knows, each part checked. */
  function read(raw) {
    if (!raw || typeof raw !== 'object' || !whole(raw.version) || !raw.forecasts || typeof raw.forecasts !== 'object')
      throw new Error('This is not a file of forecasts saved from this page.');
    if (raw.version > VERSION) throw new Error('This file was saved by a later version of this page. Reload the page and open it again.');
    var doc = fresh();
    Object.keys(raw.forecasts).forEach(function (k) {
      var list = raw.forecasts[k], kept = [];
      if (!KEY_OK.test(k) || !Array.isArray(list)) return;
      list.forEach(function (f) { if (f && whole(f.p) && f.p >= 1 && f.p <= 99 && typeof f.day === 'string' && DAY_OK.test(f.day)) kept.push({p: f.p, day: f.day}); });
      kept.sort(function (a, b) { return a.day < b.day ? -1 : a.day > b.day ? 1 : 0; });
      if (kept.length) doc.forecasts[k] = kept;
    });
    return doc;
  }

  /* Can a forecast of this prediction still be made on this day? Only while it is open and its day has not passed. */
  function takes(pred, day) { return pred.state === 'open' && day <= pred.due; }

  /* A forecast made on a day: a second one on the same day replaces the first, so a day holds one. */
  function put(doc, pred, percent, day) {
    if (!whole(percent) || percent < 1 || percent > 99) throw new Error('A forecast is a whole number from 1 to 99.');
    if (!takes(pred, day)) throw new Error('This prediction no longer takes a forecast.');
    var list = doc.forecasts[pred.key] || (doc.forecasts[pred.key] = []);
    if (list.length && list[list.length - 1].day === day) list[list.length - 1].p = percent; else list.push({p: percent, day: day});
    return doc;
  }

  function latest(doc, key) { var l = doc.forecasts[key]; return l && l.length ? l[l.length - 1] : null; }

  /* The forecast that is scored: the last one made on or before the day the prediction fell due and before the day its
     result was recorded here. One made once the answer was on the site counts for nothing. */
  function counted(doc, pred) {
    var list = doc.forecasts[pred.key] || [], got = null;
    for (var i = 0; i < list.length; i++) {
      if (list[i].day > pred.due) continue;
      if (pred.recorded && list[i].day >= pred.recorded) continue;
      got = list[i];
    }
    return got;
  }

  /* The Brier score as the book gives it: the squared distance between the forecast and what happened, added over both
     answers. 0 is perfect, 0.5 is what 50 percent scores whatever happens, 2 is the worst. */
  function brier(percent, happened) { var d = percent / 100 - (happened ? 1 : 0); return 2 * d * d; }

  /* Every settled prediction the reader forecast in time, with its score; their average; and the forecasts grouped by
     how sure they were, with how many in each group came true. */
  function record(doc, data) {
    var rows = [], total = 0, bands = data.bands.map(function (b) { return {name: b.name, low: b.low, high: b.high, forecasts: 0, came_true: 0}; });
    data.predictions.forEach(function (pred) {
      if (pred.state !== 'settled') return;
      var f = counted(doc, pred);
      if (!f) return;
      var s = brier(f.p, pred.happened);
      rows.push({key: pred.key, text: pred.text, p: f.p, day: f.day, happened: pred.happened, score: s});
      total += s;
      bands.forEach(function (b) { if (f.p >= b.low && f.p < b.high) { b.forecasts++; if (pred.happened) b.came_true++; } });
    });
    return {rows: rows, mean: rows.length ? total / rows.length : null, bands: bands.filter(function (b) { return b.forecasts; })};
  }

  var api = {VERSION: VERSION, fresh: fresh, read: read, takes: takes, put: put, latest: latest, counted: counted, brier: brier, record: record};
  if (typeof module !== 'undefined' && module.exports) { module.exports = api; return; }
  if (!root || !root.document) return;

  /* ---------------------------------------------------------------- the page */
  var document = root.document, doc = fresh(), data = null, page = 0, kept = true;
  function $(id) { return document.getElementById(id); }
  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    for (var k in attrs || {}) e.setAttribute(k, attrs[k]);
    if (text != null) e.textContent = text;
    return e;
  }
  function today() { return new Date().toISOString().slice(0, 10); }
  function load() {
    try { var raw = root.localStorage.getItem(STORE); doc = raw ? read(JSON.parse(raw)) : fresh(); }
    catch (e) { doc = fresh(); }
  }
  function save() {
    try { root.localStorage.setItem(STORE, JSON.stringify(doc)); kept = true; } catch (e) { kept = false; }
    note(kept ? '' : 'This browser would not keep the forecast. Save to a file to keep it.');
  }
  function note(text) { var n = $('fc-note'); n.textContent = text; n.hidden = !text; }
  function link(pred) { return el('a', {href: 'p/' + pred.key + '.html'}, pred.text); }
  function under(pred) {
    var d = el('div', {'class': 'src'});
    d.appendChild(document.createTextNode('On '));
    d.appendChild(el('a', {href: 'p/' + pred.belief + '.html'}, pred.belief_text));
    d.appendChild(document.createTextNode('; follows if the belief is ' + (pred.side === 'true' ? 'true' : 'false') + '. ' + pred.how));
    return d;
  }
  function table(heads) {
    var t = el('table', {'class': 'scored'}), tr = el('tr');
    heads.forEach(function (h) { tr.appendChild(el('th', {scope: 'col'}, h)); });
    t.appendChild(el('thead')).appendChild(tr);
    t.appendChild(el('tbody'));
    return t;
  }
  function shown() {
    var words = $('fc-find').value.toLowerCase().split(/\s+/).filter(Boolean), mine = $('fc-mine').checked;
    return data.predictions.filter(function (p) {
      if (p.state !== 'open' || p.due < today()) return false;
      if (mine && !latest(doc, p.key)) return false;
      var t = (p.text + ' ' + p.belief_text).toLowerCase();
      return words.every(function (w) { return t.indexOf(w) >= 0; });
    });
  }
  function drawOpen() {
    var box = $('fc-open'), rows = shown(), pages = Math.max(1, Math.ceil(rows.length / PER));
    page = Math.min(page, pages - 1);
    box.textContent = '';
    if (!rows.length) { box.appendChild(el('p', {'class': 'src'}, 'No open prediction matches.')); return; }
    var t = table(['Prediction', 'Due', 'My forecast']), body = t.lastChild;
    rows.slice(page * PER, page * PER + PER).forEach(function (p) {
      var tr = el('tr'), td = el('td', {'class': 't'}), last = latest(doc, p.key), id = 'fc-' + p.key;
      td.appendChild(link(p)); td.appendChild(under(p)); tr.appendChild(td);
      tr.appendChild(el('td', {}, p.due));
      var cell = el('td', {'class': 'u'}), inp = el('input', {type: 'number', min: '1', max: '99', step: '1', id: id, inputmode: 'numeric', 'aria-label': 'Chance in percent that it happens'});
      if (last) inp.value = last.p;
      var go = el('button', {type: 'button'}, last ? 'Change' : 'Save');
      var was = el('div', {'class': 'src'}, last ? last.p + '% on ' + last.day + (doc.forecasts[p.key].length > 1 ? ', changed ' + (doc.forecasts[p.key].length - 1) + ' times' : '') : '');
      go.addEventListener('click', function () {
        try { put(doc, p, Number(inp.value), today()); save(); draw(); }
        catch (e) { was.textContent = e.message; }
      });
      cell.appendChild(inp); cell.appendChild(document.createTextNode(' % ')); cell.appendChild(go); cell.appendChild(was);
      tr.appendChild(cell); body.appendChild(tr);
    });
    box.appendChild(t);
    if (pages > 1) {
      var nav = el('p', {'class': 'acts'}), prev = el('button', {type: 'button'}, 'Previous'), next = el('button', {type: 'button'}, 'Next');
      prev.disabled = page === 0; next.disabled = page === pages - 1;
      prev.addEventListener('click', function () { page--; drawOpen(); });
      next.addEventListener('click', function () { page++; drawOpen(); });
      nav.appendChild(prev); nav.appendChild(el('span', {}, 'Predictions ' + (page * PER + 1) + ' to ' + Math.min(rows.length, page * PER + PER) + ' of ' + rows.length)); nav.appendChild(next);
      box.appendChild(nav);
    }
  }
  function drawWaiting() {
    var box = $('fc-waiting'), rows = data.predictions.filter(function (p) { return (p.state === 'waiting' || (p.state === 'open' && p.due < today())) && latest(doc, p.key); });
    box.textContent = ''; $('waiting').hidden = !rows.length;
    if (!rows.length) return;
    var t = table(['Prediction', 'Due', 'My forecast']);
    rows.forEach(function (p) {
      var tr = el('tr'), td = el('td', {'class': 't'}), f = counted(doc, p) || latest(doc, p.key);
      td.appendChild(link(p)); td.appendChild(under(p)); tr.appendChild(td);
      tr.appendChild(el('td', {}, p.due)); tr.appendChild(el('td', {}, f.p + '%'));
      t.lastChild.appendChild(tr);
    });
    box.appendChild(t);
  }
  function drawRecord() {
    var box = $('fc-record'), r = record(doc, data);
    box.textContent = ''; $('record').hidden = !r.rows.length;
    if (!r.rows.length) return;
    box.appendChild(el('p', {'class': 'verdict'}, 'Average Brier score ' + r.mean.toFixed(2)));
    var t = table(['Prediction', 'My forecast', 'What happened', 'Brier score']);
    r.rows.sort(function (a, b) { return b.score - a.score; }).forEach(function (x) {
      var tr = el('tr'), td = el('td', {'class': 't'});
      td.appendChild(link(x)); td.appendChild(el('div', {'class': 'src'}, 'Forecast made ' + x.day)); tr.appendChild(td);
      tr.appendChild(el('td', {}, x.p + '%')); tr.appendChild(el('td', {}, x.happened ? 'came true' : 'did not')); tr.appendChild(el('td', {}, x.score.toFixed(2)));
      t.lastChild.appendChild(tr);
    });
    box.appendChild(t);
    var c = table(['How sure I was', 'Forecasts', 'Came true']);
    r.bands.forEach(function (b) {
      var tr = el('tr');
      tr.appendChild(el('td', {}, b.name)); tr.appendChild(el('td', {}, String(b.forecasts)));
      tr.appendChild(el('td', {}, b.came_true + ' (' + Math.round(100 * b.came_true / b.forecasts) + '%)'));
      c.lastChild.appendChild(tr);
    });
    box.appendChild(el('h3', {'class': 'sub'}, 'How sure I was, and how often I was right'));
    box.appendChild(c);
  }
  function draw() { drawOpen(); drawWaiting(); drawRecord(); }
  function wire() {
    if (!$('forecast-app')) return;
    load();
    $('forecast-app').hidden = false;
    $('fc-find').addEventListener('input', function () { page = 0; drawOpen(); });
    $('fc-mine').addEventListener('change', function () { page = 0; drawOpen(); });
    $('fc-save').addEventListener('click', function () {
      var a = el('a', {href: URL.createObjectURL(new Blob([JSON.stringify(doc, null, 1)], {type: 'application/json'})), download: 'my-forecasts.json'});
      document.body.appendChild(a); a.click(); a.remove();
    });
    $('fc-file').addEventListener('change', function () {
      var f = $('fc-file').files[0], r = new FileReader();
      if (!f) return;
      r.onload = function () { try { doc = read(JSON.parse(r.result)); save(); draw(); } catch (e) { note(e.message || 'That file could not be read.'); } };
      r.readAsText(f); $('fc-file').value = '';
    });
    $('fc-forget').addEventListener('click', function () {
      if (!root.confirm('Remove every forecast kept in this browser?')) return;
      doc = fresh(); try { root.localStorage.removeItem(STORE); } catch (e) { /* nothing was kept */ }
      draw();
    });
    root.addEventListener('storage', function (e) { if (e.key === STORE) { load(); if (data) draw(); } });
    root.fetch('data/forecasts.json').then(function (r) { return r.json(); }).then(function (d) {
      data = d;
      if (d.settled.count) $('fc-base').textContent = 'Of the predictions settled on this site so far, ' + d.settled.came_true + ' of ' + d.settled.count + ' came true.';
      draw();
    }).catch(function () { note('The list of predictions did not load. Reload the page to try again.'); });
  }
  if (document.readyState !== 'loading') wire(); else document.addEventListener('DOMContentLoaded', wire);
})(typeof window !== 'undefined' ? window : null);
