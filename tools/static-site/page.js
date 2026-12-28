/* What every page of the site shares, read once and kept by the browser: the column headings a phone shows beside
   each cell, and the hover texts that are word for word the same wherever they appear. A page names a text by a short
   code (data-t) and the text is here once, because thousands of copies of the same sentences were a tenth of the
   site's size. render_site.page_js fills in TIPS from the same constants the guide page is written from. With scripts
   off the numbers and their names are all on the page and only the hover texts are missing; reading.html has them. */
(function () {
  'use strict';
  var TIPS = {/*TIPS*/};
  function each(sel, fn) { Array.prototype.forEach.call(document.querySelectorAll(sel), fn); }

  /* a phone lays a table out one cell to a line, each with its column's heading in front (ise.css reads data-l): the
     heading's first line, because a second one only explains it */
  function first(th) { for (var t = '', x = th.firstChild; x && x.nodeName !== 'BR'; x = x.nextSibling) t += x.textContent; return t.trim(); }
  function label(table) {
    var heads = Array.prototype.map.call(table.querySelectorAll('thead th'), first);
    if (!heads.length) return;
    Array.prototype.forEach.call(table.querySelectorAll('tbody tr'), function (row) {
      Array.prototype.forEach.call(row.children, function (cell, i) {
        if (heads[i] && !cell.hasAttribute('data-l') && !/(^| )(t|rk|empty)( |$)/.test(cell.className)) cell.setAttribute('data-l', heads[i]);
      });
    });
  }

  /* the text behind a code. A number with a code is a starting value nobody has argued, and a screen reader is told so
     after the number, as a pointer is told on hover. */
  function tip(node) {
    var text = TIPS[node.getAttribute('data-t')];
    if (!text) return;
    node.title = text;
    if (/(^| )n( |$)/.test(node.className)) node.setAttribute('aria-label', node.textContent + '. ' + text);
  }

  /* a number that opens the page arguing it, read out with what it measures in front: the word before it on its line or
     in its cell, or its column's heading */
  function named(a) {
    var line = a.closest('.f'), before = a.previousElementSibling, cell = a.closest('td');
    var word = line ? line.querySelector('.w') : before && before.className === 'lab' ? before : null;
    word = word ? word.textContent : (cell && cell.getAttribute('data-l')) || '';
    if (word) a.setAttribute('aria-label', word + ' ' + (a.getAttribute('aria-label') || a.textContent));
  }

  /* how a line of the Scoring Engine is worked out, on the name of the line */
  function how(cell) {
    var text = (TIPS.engine || {})[cell.textContent];
    if (text) cell.title = text;
  }

  /* the drawing over a Score History: under the pointer, the day and the Score held then, read from the table beneath it,
     whose latest line comes first. Before its first line a claim had stood at +0.00. */
  function trace(plot) {
    var box = plot.parentNode, ends = box.querySelectorAll('p span'), day = function (t) { return Date.parse(t) / 864e5; };
    var from = day(ends[0].textContent), to = day(ends[1].textContent), mark = null;
    var lines = Array.prototype.map.call(box.parentNode.querySelectorAll('.hist tbody tr'), function (row) {
      return Array.prototype.map.call(row.children, function (cell) { return cell.textContent; });
    });
    function show(e) {
      var r = plot.getBoundingClientRect(), at = Math.max(0, Math.min(1, (e.clientX - r.left) / r.width));
      var on = Math.round(from + at * (to - from)), i = 0;
      while (i < lines.length && day(lines[i][0]) > on) i++;
      if (!mark) { mark = document.createElement('u'); mark.appendChild(document.createElement('b')); plot.appendChild(mark); }
      mark.style.left = 100 * (on - from) / (to - from) + '%';
      mark.className = at > 0.5 ? 'end' : '';
      mark.firstChild.textContent = (i < lines.length ? lines[i][1] || 'not on the site' : '+0.00') + ' on ' + new Date(on * 864e5).toISOString().slice(0, 10);
    }
    plot.addEventListener('pointermove', show);
    plot.addEventListener('pointerdown', show);
    // a finger leaves the drawing as soon as it is lifted, so what a tap showed stays until the next one
    plot.addEventListener('pointerleave', function (e) { if (mark && e.pointerType !== 'touch') { plot.removeChild(mark); mark = null; } });
  }

  /* what a linked market on Polymarket is trading at, in the card Polymarket makes for other websites. A page holds no
     price and asks Polymarket for nothing until a reader presses the button, and the card is not told which page it is on. */
  function price(span) {
    var button = document.createElement('button'), card = null;
    function says(open) {
      button.textContent = open ? 'Hide its price' : 'Show its price';
      button.setAttribute('aria-expanded', open ? 'true' : 'false');
    }
    button.type = 'button';
    button.className = 'px';
    says(false);
    button.addEventListener('click', function () {
      if (card) { card.remove(); card = null; says(false); return; }
      card = document.createElement('iframe');
      card.className = 'pxc';
      card.title = 'What this market is trading at, from Polymarket';
      card.referrerPolicy = 'no-referrer';
      card.setAttribute('sandbox', 'allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox');
      card.src = '/*CARD*/' + encodeURIComponent(span.getAttribute('data-card')) + '&theme=' +
        (window.matchMedia('(prefers-color-scheme:dark)').matches ? 'dark' : 'light');
      span.parentNode.appendChild(card);
      says(true);
    });
    span.appendChild(button);
  }

  each('table', label);
  each('.hp', trace);
  each('[data-t]', tip);
  each('a.n', named);
  each('[data-card]', price);
  each('table.engine td.t', how);
  each('a.vote', function (a) {
    a.title += (/(^| )down( |$)/.test(a.className) && a.parentNode.className.indexOf('rel') >= 0 ? ' ' + TIPS.weak : '') + ' ' + TIPS.vote;
  });
})();
