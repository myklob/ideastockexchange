/* Reader accounts. A page loads this only for a reader who has signed in or asks to (contribute.js decides), so a
   visit without an account asks the account service for nothing.

   The service is a Supabase project, named in data/signin.json: its sign-in service gives a reader a session
   (a code or a link sent by email, or Google), and its data API runs the functions of signin.sql with that
   session. This file speaks to both directly, with fetch, and holds no secret: the project's key in the page is
   the public one, and what a reader may read or change is decided in the database.

   A session is never taken from an address. A sign-in that leaves the page (the link in an email, Google) comes
   back with a code that is good once and only together with a secret this browser made when it asked (PKCE), so
   a link somebody else made signs nobody in, and nothing left in the browser's history opens an account.

   Signed in, a thumb or a rating is kept in the account in place of the browser. Each one is public or private,
   the reader's choice: a public vote is counted beside its thumb and listed under the reader's name, a private one
   is in no count. No score reads any of it. Plain ES5 with promises; the first half loads under node for the tests. */
(function (root) {
  'use strict';
  var SESSION = 'ise-session', VOTES = 'ise-votes', RATINGS = 'ise-ratings', WANTED = 'ise-wanted', ASKED = 'ise-asked';
  var EARLY = 60;                      /* seconds before a session runs out at which it is renewed */
  var KEY = /^[a-z0-9][a-z0-9-]{0,99}$/, ITEM = /^[a-z0-9][a-z0-9-]{0,99}( [a-z0-9][a-z0-9-]{0,99})?$/;
  var WHO = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i, CODE = /^[A-Za-z0-9._~-]{8,200}$/;
  var LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
  /* browsers built into other apps, where Google refuses its sign-in (its error is disallowed_useragent) */
  var EMBEDDED = /FBAN|FBAV|FB_IAB|Instagram|Line\/|MicroMessenger|TikTok|musical_ly|LinkedInApp|Snapchat|Pinterest|; wv\)/;

  function embedded(agent) { return EMBEDDED.test(String(agent || '')); }

  function query(text) {
    var out = {}, parts = String(text || '').replace(/^[#?]/, '').split('&');
    for (var i = 0; i < parts.length; i++) {
      var at = parts[i].indexOf('=');
      if (at > 0) { try { out[parts[i].slice(0, at)] = decodeURIComponent(parts[i].slice(at + 1).replace(/\+/g, ' ')); } catch (e) { /* not ours */ } }
    }
    return out;
  }

  /* What the sign-in service put in the address when it sent the reader back: a code to finish with, a refusal, or
     nothing of its. A session written into an address is never taken: this page asks for none, so one that arrives
     was put there by somebody else, and is only cleaned away. */
  function returned(hash, search) {
    var h = query(hash), q = query(search);
    if (q.code && CODE.test(q.code)) return {code: q.code};
    if (h.error_description || h.error || q.error_description || q.error) {
      return {error: h.error_description || q.error_description || h.error || q.error, why: h.error_code || q.error_code || ''};
    }
    if (h.access_token || h.refresh_token) return {refused: true};
    return null;
  }
  /* the address without what the sign-in service, or anyone posing as it, put there */
  function cleaned(path, search, hash) {
    var keep = [], parts = String(search || '').replace(/^\?/, '').split('&'), h = query(hash);
    for (var i = 0; i < parts.length; i++) if (parts[i] && !/^(code|error|error_code|error_description)=/.test(parts[i])) keep.push(parts[i]);
    var ours = h.access_token || h.refresh_token || h.error || h.error_description;
    return path + (keep.length ? '?' + keep.join('&') : '') + (ours || !hash || hash === '#' ? '' : hash);
  }
  function base64url(bytes) {
    var text = '', i;
    for (i = 0; i < bytes.length; i++) text += String.fromCharCode(bytes[i]);
    var b = root && root.btoa ? root.btoa(text) : Buffer.from(text, 'binary').toString('base64');
    return b.replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }

  /* the claims in a token, read and not checked: the database checks it, the page only shows the address in it */
  function claims(token) {
    try {
      var body = String(token).split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
      while (body.length % 4) body += '=';
      var text = root && root.atob ? root.atob(body) : Buffer.from(body, 'base64').toString('binary');
      return JSON.parse(decodeURIComponent(escape(text)));
    } catch (e) { return null; }
  }

  function fault(status, body) {
    var b = body || {}, e = new Error(b.msg || b.error_description || b.message || 'That did not work.');
    e.status = status;
    e.code = String(b.error_code || b.code || b.error || '');
    return e;
  }

  /* What to tell the reader. The database words its own refusals for a reader (signin.sql raises them as P0001);
     anything else is the service's own wording, which is not shown. */
  function said(e) {
    if (!e) return '';
    if (e.code === 'P0001') return e.message;
    if (e.code === 'otp_expired' || e.code === 'invalid_credentials') return 'That code is wrong or has run out. Ask for a new one.';
    if (e.code === 'not_asked_here') return 'That link works only in the browser that asked for it, and only once. Ask for a new email here, then type the code from it or open its link in this same browser.';
    if (e.code === 'flow_state_not_found' || e.code === 'flow_state_expired' || e.code === 'bad_code_verifier') return 'That link has run out or was used already. Ask for a new one.';
    if (e.code === 'no_secret') return 'This browser cannot make the secret a sign-in needs. Try another browser.';
    if (e.status === 429 || /rate_limit/.test(e.code)) return 'That was asked for too many times. Wait a minute and try again.';
    if (e.code === 'email_address_invalid' || e.code === 'validation_failed' || e.status === 422) return 'That does not look like an email address.';
    if (e.code === 'signup_disabled' || e.code === 'email_provider_disabled') return 'Signing in by email is switched off for now.';
    if (e.status === 401) return 'Your sign-in has run out. Sign in again.';
    return 'That did not work. Try again in a moment.';
  }

  /* A name that is taken is answered and not raised, so that the try stays counted (signin.sql). Read as a refusal. */
  function took(answer) {
    if (answer && answer.refused) { var e = new Error(String(answer.refused)); e.code = 'P0001'; e.status = 400; throw e; }
    return answer;
  }

  /* The item a thumb is about, as the database and the browser both name it: the page, or "page on" for a vote on
     whether the page bears on the page it is listed under. */
  function parseVote(href) {
    var q = query(String(href || '').replace(/^[^?]*\??/, ''));
    if (!q.page || (q.vote !== 'agree' && q.vote !== 'disagree')) return null;
    return {id: q.page + (q.on ? ' ' + q.on : ''), vote: q.vote};
  }

  /* what a browser kept that an account could take: only what the database would accept */
  function bringable(votes, ratings) {
    var v = {}, r = {}, k, nv = 0, nr = 0;
    for (k in votes || {}) {
      if (Object.prototype.hasOwnProperty.call(votes, k) && (votes[k] === 'agree' || votes[k] === 'disagree') &&
          k.split(' ').length <= 2 && k.split(' ').every(function (p) { return KEY.test(p); })) { v[k] = votes[k]; nv++; }
    }
    for (k in ratings || {}) {
      var n = Number(ratings[k]);
      if (Object.prototype.hasOwnProperty.call(ratings, k) && KEY.test(k) && n >= 1 && n <= 10 && n === Math.floor(n)) { r[k] = n; nr++; }
    }
    return {votes: v, ratings: r, nv: nv, nr: nr};
  }

  /* how a count moves when this reader's vote on an item changes: only a public vote is in it */
  function moved(count, was, now) {
    var out = [count ? count[0] : 0, count ? count[1] : 0];
    if (was && was[1] === 'public') out[was[0] === 'agree' ? 0 : 1] -= 1;
    if (now && now[1] === 'public') out[now[0] === 'agree' ? 0 : 1] += 1;
    return [Math.max(0, out[0]), Math.max(0, out[1])];
  }

  /* The account service for one reader. env is what a browser gives a page: fetch, a store that outlives the visit,
     a clock and, where there is one, the lock that keeps two tabs from renewing one session at once. */
  function client(cfg, env) {
    var store = env.storage, clock = env.now || function () { return Date.now() / 1000; }, mem = null, flight = null, asked = null;
    var rand = env.crypto;

    function read() {
      var raw = null;
      try { raw = store.getItem(SESSION); } catch (e) { return mem; }
      if (!raw) return mem;
      try { var s = JSON.parse(raw); return s && s.access_token && s.refresh_token ? s : null; } catch (e) { return null; }
    }
    function write(s) {
      mem = null;
      try { if (s) store.setItem(SESSION, JSON.stringify(s)); else store.removeItem(SESSION); } catch (e) { mem = s; }
    }
    function ask(method, path, body, bearer) {
      return env.fetch(cfg.project + path, {method: method, body: body == null ? undefined : JSON.stringify(body),
        headers: {apikey: cfg.key, Authorization: 'Bearer ' + (bearer || cfg.key), 'Content-Type': 'application/json'}})
        .then(function (r) {
          return r.text().then(function (t) {
            var j = null;
            try { j = t ? JSON.parse(t) : null; } catch (e) { /* not JSON: an error page */ }
            if (!r.ok) throw fault(r.status, j);
            return j;
          });
        });
    }
    function adopt(t) {
      var c = claims(t.access_token) || {};
      var s = {access_token: t.access_token, refresh_token: t.refresh_token,
        expires_at: Number(t.expires_at) || Math.floor(clock()) + (Number(t.expires_in) || 3600),
        user: {id: (t.user && t.user.id) || c.sub || '', email: (t.user && t.user.email) || c.email || ''}};
      write(s);
      return s;
    }
    /* One renewal at a time, in this tab and across tabs: a refresh token is good once, so a second tab that waited
       its turn finds the session already renewed and uses that. A refusal ends the sign-in; a dropped connection does not. */
    function renew() {
      if (flight) return flight;
      var go = function () {
        var s = read();
        if (!s) return Promise.reject(fault(401, {message: 'signed out'}));
        if (s.expires_at - clock() > EARLY) return Promise.resolve(s);
        return ask('POST', '/auth/v1/token?grant_type=refresh_token', {refresh_token: s.refresh_token}).then(adopt, function (e) {
          if (e.status === 400 || e.status === 401 || e.status === 403) write(null);
          throw e;
        });
      };
      var p = env.locks && env.locks.request ? env.locks.request('ise-session', go) : go();
      flight = p.then(function (s) { flight = null; return s; }, function (e) { flight = null; throw e; });
      return flight;
    }
    function token() {
      var s = read();
      if (!s) return Promise.resolve(null);
      return s.expires_at - clock() > EARLY ? Promise.resolve(s.access_token) : renew().then(function (n) { return n.access_token; });
    }
    /* A function of signin.sql. An open one is one anyone may call, sent with no sign-in. A session the service turns
       down before its time is renewed once and the call made again. */
    function rpc(name, args, open) {
      var send = function (t) { return ask('POST', '/rest/v1/rpc/' + name, args || {}, t); };
      if (open) return send(null);
      return token().then(function (t) {
        if (!t) throw fault(401, {message: 'Sign in first.', code: 'P0001'});
        return send(t).then(null, function (e) {
          var s = read();
          if (e.status !== 401 || !s) throw e;
          s.expires_at = 0;
          write(s);
          return renew().then(function (n) { return send(n.access_token); });
        });
      });
    }
    /* The secret a sign-in that leaves the page is finished with. The service is told only its hash, so the code it
       sends back is of use to nobody but the browser that holds the secret. One sign-in is under way at a time. */
    function secret() {
      try { var kept = JSON.parse(store.getItem(ASKED) || 'null'); if (kept && kept.v) return kept.v; } catch (e) { /* this visit only */ }
      return asked;
    }
    function keep(v) {
      asked = v;
      try { if (v) store.setItem(ASKED, JSON.stringify({v: v, at: Math.floor(clock())})); else store.removeItem(ASKED); } catch (e) { /* this visit only */ }
    }
    function begin() {
      if (!rand || !rand.getRandomValues || !rand.subtle) return Promise.reject(fault(0, {message: 'no secret', code: 'no_secret'}));
      var bytes = rand.getRandomValues(new Uint8Array(64)), v = '', i;
      for (i = 0; i < bytes.length; i++) v += LETTERS.charAt(bytes[i] % 64);
      var raw = new Uint8Array(v.length);
      for (i = 0; i < v.length; i++) raw[i] = v.charCodeAt(i);
      return rand.subtle.digest('SHA-256', raw).then(function (d) { keep(v); return {code_challenge: base64url(new Uint8Array(d)), code_challenge_method: 's256'}; });
    }
    return {
      session: read,
      adopt: adopt,
      rpc: rpc,
      token: token,
      renew: renew,
      /* an email with a link and, where the project's email carries one, a code; the link brings the reader back to the page they were on */
      sendCode: function (email, back) {
        return begin().then(function (c) {
          return ask('POST', '/auth/v1/otp' + (back ? '?redirect_to=' + encodeURIComponent(back) : ''),
            {email: email, create_user: true, code_challenge: c.code_challenge, code_challenge_method: c.code_challenge_method});
        });
      },
      /* the code typed from the email: the service answers with the session itself, to the page that asked */
      useCode: function (email, code) {
        return ask('POST', '/auth/v1/verify', {type: 'email', email: email, token: String(code).replace(/\s+/g, '')}).then(function (t) { keep(null); return adopt(t); });
      },
      /* where to send the reader to sign in with another service */
      provider: function (provider, back) {
        return begin().then(function (c) {
          return cfg.project + '/auth/v1/authorize?provider=' + encodeURIComponent(provider) + '&redirect_to=' + encodeURIComponent(back) +
            '&code_challenge=' + c.code_challenge + '&code_challenge_method=' + c.code_challenge_method;
        });
      },
      /* The code the service sent the reader back with. Without the secret this browser made there is nothing to send,
         and a code that fails leaves the secret, and any sign-in already here, as they were. */
      finish: function (code) {
        var v = secret();
        if (!v) return Promise.reject(fault(0, {message: 'not asked here', code: 'not_asked_here'}));
        return ask('POST', '/auth/v1/token?grant_type=pkce', {auth_code: code, code_verifier: v}).then(function (t) { keep(null); return adopt(t); });
      },
      /* an account that is gone has no sign-in left to end */
      forget: function () { write(null); },
      signOut: function () {
        var s = read();
        write(null);
        if (!s) return Promise.resolve();
        return ask('POST', '/auth/v1/logout?scope=local', null, s.access_token).then(null, function () { /* signed out here either way */ });
      }
    };
  }

  var api = {client: client, returned: returned, cleaned: cleaned, claims: claims, said: said, took: took, embedded: embedded, parseVote: parseVote,
    bringable: bringable, moved: moved, SESSION: SESSION, ASKED: ASKED, ITEM: ITEM, WHO: WHO};
  if (typeof module !== 'undefined') module.exports = api;
  if (!root || !root.document) return;

  /* ------------------------------------------------------------------------------------------------ the page */
  var doc = root.document, SCRIPT = doc.currentScript;
  var UP = ((SCRIPT && SCRIPT.getAttribute('src')) || '').replace(/[^\/]*$/, '');
  var cfg = null, C = null, me = null, mine = {votes: {}, ratings: {}}, live = {}, loading = null, box = null, wanted = null;
  var PROVIDERS = {google: 'Google', facebook: 'Facebook', github: 'GitHub'};

  function el(tag, text, attrs) {
    var node = doc.createElement(tag), k;
    if (text) node.appendChild(doc.createTextNode(text));
    for (k in attrs || {}) node.setAttribute(k, attrs[k]);
    return node;
  }
  function add(parent) { for (var i = 1; i < arguments.length; i++) if (arguments[i]) parent.appendChild(arguments[i]); return parent; }
  function button(text, act, cls) { return el('button', text, {type: 'button', 'data-acct': act, 'class': cls || 'lk'}); }
  function kept(name) { try { return JSON.parse(root.localStorage.getItem(name) || '{}') || {}; } catch (e) { return {}; } }
  function here() { return root.location.href.replace(/#.*$/, ''); }
  function signedIn() { return !!(C && C.session()); }

  function config() {
    return loading || (loading = root.fetch(UP + 'data/signin.json').then(function (r) {
      if (!r.ok) throw new Error('accounts are off');
      return r.json();
    }).then(function (c) {
      cfg = c;
      C = client(c, {fetch: root.fetch.bind(root), storage: root.localStorage, locks: root.navigator && root.navigator.locks, crypto: root.crypto});
      return c;
    }));
  }

  /* -------------------------------------------------------------------------------- thumbs and ratings on a page */
  function thumbs() {
    var out = [], all = doc.querySelectorAll('a.vote');
    for (var i = 0; i < all.length; i++) { var v = parseVote(all[i].getAttribute('href')); if (v) out.push({a: all[i], v: v}); }
    return out;
  }
  function scales() { return doc.querySelectorAll('.rate[data-rate]'); }
  function pageIds() {
    var seen = {}, out = [], t = thumbs(), s = scales(), i;
    for (i = 0; i < t.length; i++) if (!seen[t[i].v.id]) { seen[t[i].v.id] = 1; out.push(t[i].v.id); }
    for (i = 0; i < s.length; i++) if (!seen[s[i].getAttribute('data-rate')]) { seen[s[i].getAttribute('data-rate')] = 1; out.push(s[i].getAttribute('data-rate')); }
    return out;
  }
  function seenBy(shows) { return shows === 'public' ? 'Counted for everyone, under the name ' + (me ? me.name : '') + '.' : 'Private: only you see it, and it is in no count.'; }
  function flip(shows) { return shows === 'public' ? 'Keep it private' : 'Count it for everyone'; }

  /* every thumb and rating on the page as the account has it, and every count with the reader's own public votes in it */
  function draw(note) {
    var t = thumbs(), s = scales(), i;
    for (i = 0; i < t.length; i++) {
      var a = t[i].a, v = t[i].v, has = mine.votes[v.id], on = !!has && has[0] === v.vote, holder = a.parentNode;
      a.setAttribute('role', 'button');
      a.setAttribute('aria-pressed', on ? 'true' : 'false');
      var count = a.querySelector('.vc'), n = (Number(a.getAttribute('data-g')) || 0) + (live[v.id] ? live[v.id][v.vote === 'agree' ? 0 : 1] : 0);
      if (count && live[v.id] !== undefined) {
        count.textContent = String(n);
        if (a.title) a.title = a.title.replace(/\(\d+ counted so far\)/, '(' + n + ' counted so far)');
      }
      var old = holder.querySelector('.mine[data-vote="' + v.vote + '"]');
      if (old) holder.removeChild(old);
      if (!on && !(note && note.id === v.id && note.vote === v.vote)) continue;
      var sr = a.querySelector('.sr'), word = (sr || a).textContent.replace(/^feels /i, '');
      var line = el('span', '', {'class': 'vn mine', 'data-vote': v.vote, role: 'status'});
      if (note && note.id === v.id && note.vote === v.vote) add(line, doc.createTextNode(note.text + ' '));
      if (on) {
        add(line, doc.createTextNode('Feels ' + word + ' to you. ' + seenBy(has[1]) + ' '));
        var b = button(flip(has[1]), 'shows');
        b.setAttribute('data-id', v.id);
        add(line, b, doc.createTextNode(' '), el('a', 'My account', {href: UP + 'account.html'}));
      }
      holder.appendChild(line);
    }
    for (i = 0; i < s.length; i++) {
      var page = s[i].getAttribute('data-rate'), got = mine.ratings[page], buttons = s[i].querySelectorAll('button:not([data-acct])'), saidAt = s[i].querySelector('.said');
      for (var j = 0; j < buttons.length; j++) buttons[j].setAttribute('aria-pressed', String(!!got && got[0] === j + 1));
      if (!saidAt) continue;
      saidAt.textContent = '';
      if (note && note.id === page && note.vote === 'rate') add(saidAt, doc.createTextNode(note.text + ' '));
      if (!got) { add(saidAt, doc.createTextNode('1 is not at all, 10 is completely.')); continue; }
      add(saidAt, doc.createTextNode('You said ' + got[0] + '. ' + (got[1] === 'public' ? 'Listed under the name ' + (me ? me.name : '') + '.' : 'Private: only you see it.') + ' '));
      var rb = button(got[1] === 'public' ? 'Keep it private' : 'List it for everyone', 'rshows');
      rb.setAttribute('data-id', page);
      add(saidAt, rb);
    }
  }

  function refresh() {
    var ids = pageIds();
    if (!ids.length || !me) { draw(); return Promise.resolve(); }
    return Promise.all([C.rpc('mine', {ids: ids}), C.rpc('counts', {ids: ids}, true)]).then(function (r) {
      mine = r[0] || {votes: {}, ratings: {}};
      live = {};
      for (var i = 0; i < ids.length; i++) live[ids[i]] = (r[1] && r[1][ids[i]]) || [0, 0];
      draw();
    });
  }

  /* a sign-in that ran out while the page was open: the page as a visitor sees it, and a word on why */
  function lapsed() { return leave().then(function () { askToSignIn('Your sign-in has run out. Sign in again.'); }); }
  function failed(id, vote) { return function (e) { if (!C.session()) return lapsed(); draw({id: id, vote: vote, text: said(e)}); }; }

  function cast(v, shows) {
    var was = mine.votes[v.id], vote = was && was[0] === v.vote && !shows ? null : v.vote;
    return C.rpc('cast_vote', {id: v.id, vote: vote, shows: shows || null}).then(function (r) {
      var now = r && r.vote ? [r.vote, r.shows] : null;
      live[v.id] = moved(live[v.id], was, now);
      if (now) mine.votes[v.id] = now; else delete mine.votes[v.id];
      draw();
    }, failed(v.id, v.vote));
  }
  function rate(page, value, shows) {
    var was = mine.ratings[page], n = was && was[0] === value && !shows ? null : value;
    return C.rpc('rate', {page: page, value: n, shows: shows || null}).then(function (r) {
      if (r && r.value) mine.ratings[page] = [r.value, r.shows]; else delete mine.ratings[page];
      draw();
    }, failed(page, 'rate'));
  }

  /* -------------------------------------------------------------------------------------------- signing in */
  function dialog() {
    if (box) return box;
    box = el('dialog', '', {'class': 'acct', 'aria-labelledby': 'acct-title'});
    doc.body.appendChild(box);
    box.addEventListener('close', function () { wanted = null; want(null); });      /* a box the reader shut asks for nothing later */
    return box;
  }
  function open(node) {
    var d = dialog();
    d.textContent = '';
    d.appendChild(node);
    if (!d.open) { if (d.showModal) d.showModal(); else d.setAttribute('open', ''); }
    var first = d.querySelector('input, button.go');
    if (first) first.focus();
  }
  function shut() { if (box && box.open) { if (box.close) box.close(); else box.removeAttribute('open'); } }
  function panel(title, intro) {
    var f = el('form', '', {'class': 'acct-form', novalidate: ''});
    add(f, button('Close', 'close', 'x'), el('h2', title, {id: 'acct-title'}), intro ? el('p', intro) : null);
    return f;
  }
  function status(form) { return form.querySelector('.dup') || form.appendChild(el('p', '', {'class': 'dup', role: 'status', 'aria-live': 'polite'})); }
  function busy(form, on) { var b = form.querySelectorAll('button.go'); for (var i = 0; i < b.length; i++) b[i].disabled = !!on; }
  function field(form, label, attrs, hint) {
    var input = el('input', '', attrs);
    add(form, el('label', label, {'for': attrs.id}), input, hint ? el('p', hint, {'class': 'fine'}) : null);
    return input;
  }
  function about() {
    var p = el('p', '', {'class': 'fine'});
    return add(p, el('a', 'What an account keeps, and who can see it', {href: UP + 'privacy.html#accounts'}));
  }

  function askToSignIn(message) {
    var f = panel('Sign in', 'An account keeps your votes under a name you choose and lets them be counted. It takes an email address' +
      (cfg.signin.length > 1 ? ' or an account you already have elsewhere' : '') + ', and no password.');
    var note = status(f), i;
    for (i = 0; i < cfg.signin.length; i++) {
      var name = PROVIDERS[cfg.signin[i]];
      if (!name) continue;
      if (cfg.signin[i] === 'google' && embedded(root.navigator.userAgent)) {
        add(f, el('p', 'Google refuses a sign-in from a browser built into another app. Use the email code here, or open this page in the browser of your phone.', {'class': 'fine'}));
        continue;
      }
      add(f, el('button', 'Continue with ' + name, {type: 'button', 'class': 'go provider', 'data-acct': 'provider', 'data-value': cfg.signin[i]}));
    }
    if (cfg.signin.indexOf('email') >= 0) {
      var email = field(f, 'Email address', {id: 'acct-email', type: 'email', autocomplete: 'email', required: ''});
      add(f, el('button', 'Email me a code', {type: 'submit', 'class': 'go'}));
      f.addEventListener('submit', function (ev) {
        ev.preventDefault();
        var to = email.value.replace(/^\s+|\s+$/g, '');
        if (!to) { note.textContent = 'Type your email address first.'; return; }
        busy(f, true);
        note.textContent = 'Sending.';
        C.sendCode(to, here()).then(function () { askForCode(to); }, function (e) { busy(f, false); note.textContent = said(e); });
      });
    }
    add(f, about());
    f.appendChild(note);
    if (message) note.textContent = message;
    open(f);
  }

  function askForCode(email) {
    var f = panel('Check your email', 'An email is on its way to ' + email + '. Type the code from it here. Its link works too, in this same browser, if it is opened within a few minutes.');
    var code = field(f, 'Code', {id: 'acct-code', inputmode: 'numeric', autocomplete: 'one-time-code', required: ''});
    add(f, el('button', 'Sign in', {type: 'submit', 'class': 'go'}), button('Use another address', 'signin'));
    var note = status(f);
    f.addEventListener('submit', function (ev) {
      ev.preventDefault();
      if (!code.value.replace(/\s+/g, '')) { note.textContent = 'Type the code from the email.'; return; }
      busy(f, true);
      note.textContent = 'Checking.';
      C.useCode(email, code.value).then(arrived, function (e) { busy(f, false); note.textContent = said(e); });
    });
    open(f);
  }

  /* A new account: its name, who sees its votes (nothing chosen for the reader), and whether to take what this browser kept. */
  function askToSetUp() {
    var f = panel('Set up your account', ''), local = bringable(kept(VOTES), kept(RATINGS));
    var name = field(f, 'Name', {id: 'acct-name', maxlength: '40', autocomplete: 'nickname', required: ''}, 'Shown beside the votes you make public. 2 to 40 letters and digits.');
    var set = add(el('fieldset'), el('legend', 'Who sees your votes?'));
    var choices = [['public', 'Everyone. Each vote is counted beside its thumb and listed under my name.'], ['private', 'Only me. My votes are kept for me and are in no count.']];
    for (var i = 0; i < choices.length; i++) {
      add(set, add(el('label', '', {'class': 'pick'}), el('input', '', {type: 'radio', name: 'shows', value: choices[i][0]}), doc.createTextNode(' ' + choices[i][1])));
    }
    add(f, set, el('p', 'Either way, any one vote can be changed later.', {'class': 'fine'}));
    var age = el('input', '', {type: 'checkbox', id: 'acct-age'});
    add(f, add(el('label', '', {'class': 'pick'}), age, doc.createTextNode(' I am ' + (cfg.age || 18) + ' or older.')));
    var bring = null;
    if (local.nv + local.nr) {
      bring = el('input', '', {type: 'checkbox', id: 'acct-bring'});
      add(f, add(el('label', '', {'class': 'pick'}), bring, doc.createTextNode(' Bring in what this browser has kept: ' + counted(local) + '.')));
    }
    add(f, el('button', 'Create my account', {type: 'submit', 'class': 'go'}), button('Sign out', 'signout'), about());
    var note = status(f);
    f.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var picked = f.querySelector('input[name=shows]:checked');
      if (name.value.replace(/^\s+|\s+$/g, '').length < 2) { note.textContent = 'Choose a name of 2 to 40 characters.'; return; }
      if (!picked) { note.textContent = 'Choose who sees your votes.'; return; }
      if (!age.checked) { note.textContent = 'An account is for people ' + (cfg.age || 18) + ' or older.'; return; }
      busy(f, true);
      note.textContent = 'Saving.';
      C.rpc('open_account', {name: name.value, shows: picked.value, of_age: true}).then(took).then(function (m) {
        me = m;
        return bring && bring.checked ? C.rpc('bring', {votes: local.votes, ratings: local.ratings, shows: picked.value}) : null;
      }).then(function () { shut(); return settled(); }, function (e) { busy(f, false); note.textContent = said(e); });
    });
    open(f);
  }
  function counted(local) {
    var parts = [];
    if (local.nv) parts.push(local.nv + (local.nv === 1 ? ' thumb' : ' thumbs'));
    if (local.nr) parts.push(local.nr + (local.nr === 1 ? ' rating' : ' ratings'));
    return parts.join(' and ');
  }

  /* signed in a moment ago, or found signed in as the page opened: the account, or the questions that make one */
  function arrived() {
    return C.rpc('me').then(function (m) {
      me = m;
      if (!m) { askToSetUp(); return null; }
      shut();
      return settled();
    }, function (e) {
      if (!C.session()) return leave();
      /* the service could not be reached: what needs no sign-in (who voted, an account's public votes) is still shown */
      return page().then(function () { throw e; });
    });
  }
  /* an account is there: the page as that reader left it, and whatever they were in the middle of */
  function settled() {
    var then = wanted;
    wanted = null;
    doc.documentElement.setAttribute('data-signed', '');
    return Promise.all([refresh(), page()]).then(function () { if (then) return then(); });
  }
  /* signed out, here or in another tab: the page as a visitor sees it, with the thumbs this browser kept */
  function leave() {
    me = null; mine = {votes: {}, ratings: {}}; live = {};
    doc.documentElement.removeAttribute('data-signed');
    var notes = doc.querySelectorAll('.vn.mine');
    for (var i = 0; i < notes.length; i++) notes[i].parentNode.removeChild(notes[i]);
    if (root.ISEContribute && root.ISEContribute.showKept) root.ISEContribute.showKept();
    return page();
  }
  /* The thumb a reader signed in from, to count once they are in. It is kept for this tab as well, because signing in
     with another service leaves the page and comes back. */
  function want(v) {
    try { if (v) root.sessionStorage.setItem(WANTED, JSON.stringify(v)); else root.sessionStorage.removeItem(WANTED); } catch (e) { /* this tab only */ }
    return v ? function () { want(null); if (!mine.votes[v.id]) return cast(v); } : null;
  }
  function wantedBefore() {
    try { var v = JSON.parse(root.sessionStorage.getItem(WANTED) || 'null'); return v && parseVote('?page=' + String(v.id).replace(' ', '&on=') + '&vote=' + v.vote) ? want(v) : null; }
    catch (e) { return null; }
  }
  function from(link) {
    var note = link.closest('.mine'), a = note && note.parentNode.querySelector('a.vote.' + (note.getAttribute('data-vote') === 'agree' ? 'up' : 'down'));
    return want(a ? parseVote(a.getAttribute('href')) : null);
  }
  /* An account does nothing on a page shown inside another site's page, where a click can be aimed by whoever drew
     the page around it (Make every vote public is one click). */
  function framed() { try { return root.top !== root.self; } catch (e) { return true; } }

  function signIn(then, message) {
    if (framed()) return Promise.resolve();
    return config().then(function () {
      wanted = then || null;
      if (C.session()) return arrived();
      askToSignIn(message);
    });
  }

  doc.addEventListener('click', function (ev) {
    var t = ev.target && ev.target.closest ? ev.target : null;
    if (!t) return;
    var act = t.closest('[data-acct]'), what = act && act.getAttribute('data-acct');
    if (what === 'close') { shut(); return; }
    if (what === 'signin' || t.closest('a.signin')) { ev.preventDefault(); signIn(t.closest('a.signin') ? from(t.closest('a.signin')) : wanted); return; }
    if (what === 'signout') { shut(); C.signOut().then(leave); return; }
    if (what === 'provider') {
      var form = act.closest('form');
      busy(form, true);
      C.provider(act.getAttribute('data-value'), here()).then(function (to) { root.location.assign(to); },
        function (e) { busy(form, false); status(form).textContent = said(e); });
      return;
    }
    if (what === 'shows') {
      var id = act.getAttribute('data-id'), has = mine.votes[id];
      if (has) cast({id: id, vote: has[0]}, has[1] === 'public' ? 'private' : 'public');
      return;
    }
    if (what === 'rshows') {
      var pg = act.getAttribute('data-id'), got = mine.ratings[pg];
      if (got) rate(pg, got[0], got[1] === 'public' ? 'private' : 'public');
      return;
    }
    if (what) { acted(what, act); return; }
    if (!signedIn() || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    var a = t.closest('a.vote'), v = a && parseVote(a.getAttribute('href'));
    var scale = t.tagName === 'BUTTON' ? t.closest('.rate[data-rate]') : null;
    if (!v && !scale) return;
    ev.preventDefault();
    ev.stopImmediatePropagation();
    var go = v ? function () { return cast(v); } : function () { return rate(scale.getAttribute('data-rate'), Number(t.textContent)); };
    if (me) go(); else signIn(go);
  }, true);
  doc.addEventListener('keydown', function (ev) {
    var a = ev.key === ' ' && signedIn() && ev.target && ev.target.closest ? ev.target.closest('a.vote') : null, v = a && parseVote(a.getAttribute('href'));
    if (!v) return;
    ev.preventDefault();
    ev.stopImmediatePropagation();
    if (me) cast(v); else signIn(function () { return cast(v); });
  }, true);
  root.addEventListener('storage', function (ev) {
    if (ev.key !== SESSION || !C) return;
    if (C.session()) { if (!me) arrived(); } else leave();
  });

  /* ------------------------------------------------------------------------------------------ the account page */
  var titles = Object.create(null);
  /* a page's own words, from the small file the site keeps for it; until it arrives the page's address stands in */
  function title(key, into) {
    into.textContent = key;
    if (!KEY.test(key)) return into;
    (titles[key] || (titles[key] = root.fetch(UP + 'p/' + key + '.json').then(function (r) { return r.ok ? r.json() : null; }).then(null, function () { return null; })))
      .then(function (d) { if (d && (d.standalone || d.text)) into.textContent = d.standalone || d.text; into.setAttribute('data-kind', (d && d.kind) || ''); });
    return into;
  }
  /* whether the site has every page an item names: a vote can be cast on any address shaped like a page's, and a
     public list shows none of those, or an account's votes could be made to read as a message from the site */
  function has(id) {
    var parts = ITEM.test(id) ? id.split(' ') : [], all = [], i;
    if (!parts.length) return Promise.resolve(false);
    for (i = 0; i < parts.length; i++) { title(parts[i], doc.createElement('span')); all.push(titles[parts[i]]); }
    return Promise.all(all).then(function (found) { for (var j = 0; j < found.length; j++) if (!found[j]) return false; return true; });
  }
  function shownIfReal(tr, id) {
    tr.hidden = true;
    has(id).then(function (yes) {
      if (yes) { tr.hidden = false; return; }
      var body = tr.parentNode, t = body && body.parentNode;
      if (body) body.removeChild(tr);
      if (t && t.parentNode && !body.firstChild) { if (t.previousSibling && t.previousSibling.className === 'sub') t.parentNode.removeChild(t.previousSibling); t.parentNode.removeChild(t); }
    });
    return tr;
  }
  function claim(id) {
    var parts = ITEM.test(id) ? id.split(' ') : ['no-such-page'], cell = el('td', '', {'class': 't'}), a = title(parts[0], el('a', '', {href: UP + 'p/' + parts[0] + '.html'}));
    add(cell, a);
    if (parts[1]) add(cell, add(el('div', 'as an argument on ', {'class': 'src'}), title(parts[1], el('a', '', {href: UP + 'p/' + parts[1] + '.html'}))));
    return cell;
  }
  function cell(text, more) { return el('td', text, {'class': 'u' + (more ? ' ' + more : '')}); }
  function voteWords(id, vote) {
    return id.indexOf(' ') > 0 ? 'Linkage: ' + (vote === 'agree' ? 'strong' : 'weak') : (vote === 'agree' ? 'Thumb up' : 'Thumb down');
  }
  function table(heads, rows) {
    var t = el('table', '', {'class': 'acct-list'}), hr = el('tr'), body = el('tbody'), i;
    for (i = 0; i < heads.length; i++) hr.appendChild(el('th', heads[i], {scope: 'col'}));
    add(t, add(el('thead'), hr), body);
    for (i = 0; i < rows.length; i++) body.appendChild(rows[i]);
    return t;
  }
  function section(id, heading) {
    var s = el('section', '', {id: id});
    add(s, add(el('h2'), el('span', heading)));
    return s;
  }
  function day(at) { return String(at || '').slice(0, 10); }

  function page() {
    var app = doc.getElementById('account-app');
    if (!app) return Promise.resolve();
    var q = query(root.location.search);
    app.hidden = false;
    /* an address anyone can write: only an account's id or a page's own address is used from it, and nothing else of it is shown */
    if (q.who && WHO.test(q.who)) return C.rpc('voter', {who: q.who}, true).then(function (v) { showVoter(app, v); }, function () { showVoter(app, null); });
    if (q.on && ITEM.test(q.on)) {
      return has(q.on).then(function (yes) {
        if (!yes) { showDoor(app); return null; }
        return C.rpc('voters', {id: q.on}, true).then(function (v) { showVoters(app, q.on, v || []); }, function () { showVoters(app, q.on, []); });
      });
    }
    if (!C.session() || !me) { showDoor(app); return Promise.resolve(); }
    return C.rpc('mine', {}).then(function (all) { showMine(app, all || {votes: {}, ratings: {}}); });
  }

  function showDoor(app) {
    app.textContent = '';
    var s = section('signin', 'Sign in');
    add(s, el('p', 'An account keeps your votes under a name you choose and lets them be counted. Without one, a thumb is kept in this browser only.'),
      button('Sign in', 'signin', 'go'), about());
    app.appendChild(s);
  }

  function showVoter(app, v) {
    app.textContent = '';
    var s = section('voter', v ? v.name : 'Nothing public'), i, rows = [];
    if (!v) { add(s, el('p', 'This account has no public votes.')); app.appendChild(s); return; }
    for (i = 0; i < v.votes.length; i++) rows.push(shownIfReal(add(el('tr'), claim(v.votes[i].id), cell(voteWords(v.votes[i].id, v.votes[i].vote)), cell(v.votes[i].day, 'day')), v.votes[i].id));
    if (rows.length) add(s, table(['Claim', 'Vote', 'Day'], rows));
    rows = [];
    for (i = 0; i < v.ratings.length; i++) rows.push(shownIfReal(add(el('tr'), claim(v.ratings[i].page), cell(String(v.ratings[i].value)), cell(v.ratings[i].day, 'day')), v.ratings[i].page));
    if (rows.length) add(s, add(el('h3', 'Support, from 1 to 10', {'class': 'sub'})), table(['Claim', 'Support', 'Day'], rows));
    add(s, el('p', (v.votes.length >= 500 || v.ratings.length >= 500 ? 'The latest 500 are listed. ' : '') + 'A vote says what a person feels, and moves no score.', {'class': 'blurb'}));
    app.appendChild(s);
  }

  function showVoters(app, id, list) {
    app.textContent = '';
    var s = section('voters', 'Who voted in public'), rows = [], i;
    add(s, add(el('p', 'On ', {'class': 'bl'}), claim(id).firstChild));
    for (i = 0; i < list.length; i++) {
      rows.push(add(el('tr'), add(el('td', '', {'class': 't'}), el('a', list[i].name, {href: 'account.html?who=' + encodeURIComponent(list[i].who)})), cell(voteWords(id, list[i].vote)), cell(list[i].day, 'day')));
    }
    if (rows.length) add(s, table(['Name', 'Vote', 'Day'], rows)); else add(s, el('p', 'Nobody has voted on this in public from an account.'));
    var more = el('p', 'Private votes are not listed and are in no count. ', {'class': 'blurb'});
    if (cfg.github) add(more, el('a', 'Votes sent through a GitHub form', {href: cfg.github + encodeURIComponent('label:vote "' + id.split(' ')[0] + '"'), rel: 'nofollow'}));
    add(s, more);
    app.appendChild(s);
  }

  function showMine(app, all) {
    app.textContent = '';
    var s = section('me', me.name), sess = C.session(), i, k, rows = [], b;
    add(s, el('p', 'Signed in' + (sess && sess.user.email ? ' as ' + sess.user.email : '') + '. The address is shown to nobody else.'));
    var f = el('form', '', {'class': 'acct-form inline', id: 'acct-me'});
    var name = field(f, 'Name', {id: 'acct-name', maxlength: '40', value: me.name});
    add(f, el('button', 'Save the name', {type: 'submit', 'class': 'go'}));
    var set = add(el('fieldset'), el('legend', 'A new vote is seen by'));
    var choices = [['public', 'Everyone'], ['private', 'Only me']];
    for (i = 0; i < choices.length; i++) {
      var r = el('input', '', {type: 'radio', name: 'shows', value: choices[i][0]});
      r.checked = me.shows === choices[i][0];
      add(set, add(el('label', '', {'class': 'pick'}), r, doc.createTextNode(' ' + choices[i][1])));
    }
    add(f, set);
    var note = status(f);
    f.addEventListener('submit', function (ev) {
      ev.preventDefault();
      C.rpc('set_account', {name: name.value}).then(took).then(function (m) { me = m; note.textContent = 'Saved.'; app.querySelector('#me h2 span').textContent = m.name; }, function (e) { note.textContent = said(e); });
    });
    set.addEventListener('change', function (ev) {
      C.rpc('set_account', {shows: ev.target.value}).then(took).then(function (m) { me = m; note.textContent = 'Saved. It applies to votes from now on.'; }, function (e) { note.textContent = said(e); });
    });
    add(s, f, add(el('p', '', {'class': 'acts'}), button('Sign out', 'signout')));
    app.appendChild(s);

    var ids = [];
    for (k in all.votes) if (Object.prototype.hasOwnProperty.call(all.votes, k)) ids.push(k);
    ids.sort(function (x, y) { return all.votes[x][2] < all.votes[y][2] ? 1 : -1; });
    s = section('votes', 'My votes');
    for (i = 0; i < ids.length; i++) rows.push(mineRow(ids[i], voteWords(ids[i], all.votes[ids[i]][0]), all.votes[ids[i]], 'vote'));
    if (rows.length) {
      add(s, table(['Claim', 'Vote', 'Seen by', 'Day', 'Change'], rows),
        add(el('p', '', {'class': 'acts'}), button('Make every vote and rating public', 'all-public'), doc.createTextNode(' '), button('Make every one private', 'all-private')));
    } else add(s, el('p', 'No votes yet. A thumb under any claim is one click.'));
    app.appendChild(s);

    ids = []; rows = [];
    for (k in all.ratings) if (Object.prototype.hasOwnProperty.call(all.ratings, k)) ids.push(k);
    ids.sort(function (x, y) { return all.ratings[x][2] < all.ratings[y][2] ? 1 : -1; });
    for (i = 0; i < ids.length; i++) rows.push(mineRow(ids[i], String(all.ratings[ids[i]][0]), all.ratings[ids[i]], 'rating'));
    if (rows.length) { s = section('ratings', 'My support, from 1 to 10'); add(s, table(['Claim', 'Support', 'Seen by', 'Day', 'Change'], rows)); app.appendChild(s); }

    var local = bringable(kept(VOTES), kept(RATINGS)), fresh = {votes: {}, ratings: {}, nv: 0, nr: 0};
    for (k in local.votes) if (!all.votes[k]) { fresh.votes[k] = local.votes[k]; fresh.nv++; }
    for (k in local.ratings) if (!all.ratings[k]) { fresh.ratings[k] = local.ratings[k]; fresh.nr++; }
    if (fresh.nv + fresh.nr) {
      s = section('kept', 'Kept in this browser');
      b = button('Bring them into my account', 'bring', 'go');
      add(s, el('p', 'This browser has ' + counted(fresh) + ' from before you signed in that your account does not hold.'), b, el('p', '', {'class': 'dup', role: 'status'}));
      app.appendChild(s);
    }

    s = section('everything', 'Everything kept for me');
    add(s, add(el('p', '', {'class': 'acts'}), button('Download a copy', 'download'), doc.createTextNode(' '), button('Delete my account', 'delete', 'lk danger')),
      el('p', '', {'class': 'dup', role: 'status'}),
      add(el('p', 'Deleting removes the sign-in, the name and every vote and rating, public or private. ', {'class': 'blurb'}), el('a', 'What an account keeps', {href: 'privacy.html#accounts'})));
    app.appendChild(s);
  }
  function mineRow(id, words, has, kind) {
    var seen = cell(has[1] === 'public' ? 'Everyone' : 'Only me'), acts = cell('', 'acts');
    var a = button(has[1] === 'public' ? 'Make private' : 'Make public', kind + '-shows'), b = button('Remove', kind + '-remove');
    a.setAttribute('data-id', id); a.setAttribute('data-now', has[1]); a.setAttribute('data-value', String(has[0]));
    b.setAttribute('data-id', id);
    add(acts, a, doc.createTextNode(' '), b);
    return add(el('tr'), claim(id), cell(words), seen, cell(day(has[2]), 'day'), acts);
  }

  /* a button on the account page */
  function acted(what, at) {
    var id = at.getAttribute('data-id'), other = at.getAttribute('data-now') === 'public' ? 'private' : 'public';
    var holder = at.closest('section'), note = holder && holder.querySelector('.dup');
    var say = function (e) { if (!C.session()) return lapsed(); if (note) note.textContent = said(e); else root.alert(said(e)); };
    if (what === 'vote-shows') return C.rpc('cast_vote', {id: id, vote: at.getAttribute('data-value'), shows: other}).then(page, say);
    if (what === 'vote-remove') return C.rpc('cast_vote', {id: id, vote: null}).then(page, say);
    if (what === 'rating-shows') return C.rpc('rate', {page: id, value: Number(at.getAttribute('data-value')), shows: other}).then(page, say);
    if (what === 'rating-remove') return C.rpc('rate', {page: id, value: null}).then(page, say);
    if (what === 'all-public' || what === 'all-private') return C.rpc('show_all', {shows: what.slice(4)}).then(page, say);
    if (what === 'bring') {
      var local = bringable(kept(VOTES), kept(RATINGS));
      return C.rpc('bring', {votes: local.votes, ratings: local.ratings, shows: me.shows}).then(page, say);
    }
    if (what === 'download') {
      return C.rpc('everything').then(function (all) {
        var link = el('a', '', {href: root.URL.createObjectURL(new root.Blob([JSON.stringify(all, null, 1)], {type: 'application/json'})), download: 'idea-stock-exchange-account.json'});
        doc.body.appendChild(link);
        link.click();
        doc.body.removeChild(link);
      }, say);
    }
    if (what === 'delete') {
      if (!root.confirm('Delete your account, with its name and every vote and rating in it? This cannot be undone.')) return null;
      return C.rpc('close_account').then(function () { C.forget(); return leave(); }, say);
    }
    return null;
  }

  /* As the page opens: finish a sign-in the service sent back, or pick up the one this browser holds. Whatever the
     service, or anyone posing as it, wrote into the address is taken out of it first, before anything is fetched. */
  function start() {
    if (framed()) return Promise.resolve();
    var back = returned(root.location.hash, root.location.search);
    if (back && root.history && root.history.replaceState) {
      /* with the site's own origin in front: a path that begins with two slashes would be read as another site's */
      try { root.history.replaceState(null, '', root.location.origin + cleaned(root.location.pathname, root.location.search, root.location.hash)); }
      catch (e) { /* an address that cannot be rewritten is left; nothing in it is ever taken for a session */ }
    }
    return config().then(function () {
      if (back && back.code) {
        return C.finish(back.code).then(function () { wanted = wantedBefore(); return arrived(); }, function (e) {
          want(null);
          if (C.session()) return arrived();                 /* a reader already signed in stays signed in, as themselves */
          return page().then(function () { askToSignIn(e.code === 'not_asked_here' ? said(e) : 'That link has run out or was used already. Ask for a new one.'); });
        });
      }
      if (back && back.error && !C.session()) {
        return page().then(function () { askToSignIn(/expired|invalid/i.test(back.error) ? 'That link has run out or was used already. Ask for a new one.' : 'The sign-in did not finish. Try again.'); });
      }
      if (C.session()) return arrived();
      return page();
    }).then(null, function () { /* accounts are off, or the service cannot be reached: the page is as it was */ });
  }

  root.ISEAccount = {signIn: signIn, start: start, on: signedIn};
  start();
})(typeof window !== 'undefined' ? window : null);
