/* One reader's whole trip through accounts, in a real browser. signin_trip.py starts the practice copy and runs this
   with the folder it wrote practice.json into; see that file for what it needs. Each step is one line, PASS or FAIL. */
const { chromium } = require('playwright');
const fs = require('fs');
const P = JSON.parse(fs.readFileSync(process.argv[2] + '/practice.json'));
const shots = process.argv[3] || null;      // a folder for pictures of each screen, when one is asked for
if (shots) fs.mkdirSync(shots, { recursive: true });
const shot = (page, name, full) => (shots ? page.screenshot({ path: shots + '/' + name + '.png', fullPage: !!full }) : null);
const WHO = 'ann@practice.test', NAME = 'Ann of the Trees';
const log = [];
const ok = (what, pass, more) => { log.push((pass ? 'PASS ' : 'FAIL ') + what + (more ? '  [' + more + ']' : '')); if (!pass) process.exitCode = 1; };
async function mail(to) {
  for (let i = 0; i < 100; i++) {
    const all = await (await fetch(P.api + '/_mail')).json();
    const m = all.filter(x => x.to.includes(to)).pop();
    if (m) return { code: (m.body.match(/id="code">(\w+)</) || [])[1], link: ((m.body.match(/id="link" href="([^"]+)"/) || [])[1] || '').replace(/&amp;/g, '&') };
    await new Promise(r => setTimeout(r, 100));
  }
  throw new Error('no mail for ' + to);
}
(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await ctx.newPage();
  const asked = [];
  page.on('request', r => { if (r.url().startsWith(P.api)) asked.push(r.method() + ' ' + r.url().slice(P.api.length)); });
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error' && !/Failed to load resource.*40[34]/.test(m.text())) errors.push(m.text()); });
  const missing = [];        // every file the site was asked for and did not have
  page.on('response', r => { if (r.status() === 404 && r.url().startsWith(P.site)) missing.push(r.url().slice(P.site.length)); });
  const refused = [];
  page.on('response', r => { if (r.url().startsWith(P.api) && r.status() >= 400) refused.push(r.status() + ' ' + r.url().slice(P.api.length).split('?')[0]); });

  // 1. a visitor: nothing is asked of the account service, a thumb is kept in the browser
  await page.goto(P.site + 'p/street-trees.html');
  await page.waitForLoadState('networkidle');
  ok('a visit without an account asks the account service for nothing', asked.length === 0, asked.join(', '));
  const up = page.locator('h1 a.vote.up');
  ok('the heading thumb shows the nightly count', (await up.locator('.vc').textContent()) === '2');
  await up.click();
  const note = page.locator('h1 .vn.mine');
  ok('a thumb without an account is kept in the browser', /Saved in this browser only/.test(await note.textContent()), await note.textContent());
  ok('the note offers the account, not the GitHub form', (await note.locator('a').textContent()) === 'Sign in to count it');
  ok('still nothing asked of the account service', asked.length === 0, asked.join(', '));

  // 2. sign in from that note, with the code from the email
  await note.locator('a.signin').click();
  await page.waitForSelector('dialog.acct[open]');
  await shot(page, '1-sign-in');
  ok('the sign-in box offers Google and an email code', (await page.locator('dialog.acct button.provider').count()) === 1 && (await page.locator('#acct-email').count()) === 1);
  await page.fill('#acct-email', WHO);
  await page.click('dialog.acct button[type=submit]');
  await page.waitForSelector('#acct-code');
  const m = await mail(WHO);
  ok('the email carries a six-digit code and a link', /^\d{6}$/.test(m.code || '') && /\/auth\/v1\/verify\?/.test(m.link), m.code + ' ' + m.link.slice(0, 60));
  await page.fill('#acct-code', '000000');
  await page.click('dialog.acct button[type=submit]');
  await page.waitForFunction(() => /wrong or has run out/.test(document.querySelector('dialog.acct .dup').textContent));
  ok('a wrong code is refused in plain words', true);
  await page.fill('#acct-code', m.code);
  await page.click('dialog.acct button[type=submit]');
  await page.waitForSelector('#acct-name');
  await shot(page, '2-set-up');
  ok('a new account is asked who sees its votes, with neither picked', (await page.locator('dialog.acct input[name=shows]:checked').count()) === 0);
  ok('it offers to bring in the thumb this browser kept', /Bring in what this browser has kept: 1 thumb/.test(await page.locator('dialog.acct').textContent()));
  await page.fill('#acct-name', NAME);
  await page.click('dialog.acct button[type=submit]');
  ok('it will not go on until the reader chooses', /Choose who sees your votes/.test(await page.locator('dialog.acct .dup').textContent()));
  await page.check('dialog.acct input[name=shows][value=public]');
  await page.click('dialog.acct button[type=submit]');
  ok('nor until they say they are of age', /18 or older/.test(await page.locator('dialog.acct .dup').textContent()));
  await page.check('#acct-age');
  await page.check('#acct-bring');
  await page.click('dialog.acct button[type=submit]');
  await page.waitForFunction(() => /Counted for everyone/.test((document.querySelector('h1 .vn.mine') || {}).textContent || ''));
  ok('the thumb is now in the account and public', new RegExp('Counted for everyone, under the name ' + NAME).test(await note.textContent()), await note.textContent());
  ok('and counted: the figure is the live public count', (await up.locator('.vc').textContent()) === '1', await up.locator('.vc').textContent());
  await shot(page, '3-signed-in');

  // 3. make it private, change it, take it back
  await note.locator('button[data-acct=shows]').click();
  await page.waitForFunction(() => /Private: only you see it/.test(document.querySelector('h1 .vn.mine').textContent));
  ok('made private, it leaves the count', (await up.locator('.vc').textContent()) === '0');
  await page.locator('h1 a.vote.down').click();
  await page.waitForFunction(() => document.querySelector('h1 a.vote.down').getAttribute('aria-pressed') === 'true');
  ok('the other thumb changes the vote and keeps it private', /Feels false to you. Private/.test(await page.locator('h1 .vn.mine').textContent()), await page.locator('h1 .vn.mine').textContent());
  await page.locator('h1 a.vote.down').click();
  await page.waitForFunction(() => !document.querySelector('h1 .vn.mine'));
  ok('the same thumb again takes the vote back', true);
  await page.locator('h1 a.vote.up').click();
  await page.waitForFunction(() => /Counted for everyone/.test((document.querySelector('h1 .vn.mine') || {}).textContent || ''));
  ok('a new vote takes the account setting (public)', (await up.locator('.vc').textContent()) === '1');

  // 4. a rating, a linkage vote
  await page.locator('.rate button', { hasText: /^7$/ }).click();
  await page.waitForFunction(() => /You said 7/.test(document.querySelector('.rate .said').textContent));
  ok('a rating from 1 to 10 is kept in the account', new RegExp('You said 7. Listed under the name ' + NAME).test(await page.locator('.rate .said').textContent()), await page.locator('.rate .said').textContent());
  const link = page.locator('.votes.rel a.vote.up').first();
  await link.click();
  await page.waitForFunction(() => document.querySelector('.votes.rel a.vote.up').getAttribute('aria-pressed') === 'true');
  ok('a linkage thumb is counted apart', (await link.locator('.vc').textContent()) === '1');

  // 5. the account page
  await page.goto(P.site + 'account.html');
  await page.waitForSelector('#votes table');
  await page.waitForFunction(() => /Cities should plant/.test(document.querySelector('#votes').textContent));
  await shot(page, '4-account', true);
  const votes = await page.locator('#votes tbody tr').allTextContents();
  ok('My account lists both votes with the claims in words', votes.length === 2 && votes.some(t => /Cities should plant more street trees/.test(t)) && votes.some(t => /Linkage: strong/.test(t)), votes.join(' | '));
  ok('and the rating', /7/.test(await page.locator('#ratings tbody tr').first().textContent()));
  ok('the signed-in address is shown to its owner', new RegExp('Signed in as ' + WHO).test(await page.locator('#me').textContent()));
  const [dl] = await Promise.all([page.waitForEvent('download'), page.click('button[data-acct=download]')]);
  const copy = JSON.parse(fs.readFileSync(await dl.path()));
  ok('Download a copy gives everything kept', copy.account && copy.account.name === NAME && copy.votes.length === 2 && copy.ratings.length === 1, JSON.stringify(copy).slice(0, 200));

  // 6. what anyone sees. Ann has also voted in public, straight through the service, on addresses the site has no
  // page at: an account's public votes must not be able to read as a message under the site's own heading.
  const token = await page.evaluate(() => JSON.parse(localStorage.getItem('ise-session')).access_token);
  const made = [];
  for (const id of ['your-account-has-been-suspended', 'to-restore-it-visit-another-site', 'street-trees no-such-claim']) {
    const r = await fetch(P.api + '/rest/v1/rpc/cast_vote', { method: 'POST', headers: { apikey: P.key, Authorization: 'Bearer ' + token, 'Content-Type': 'application/json' }, body: JSON.stringify({ id, vote: 'agree', shows: 'public' }) });
    made.push(r.status);
  }
  const other = await (await browser.newContext()).newPage();
  await other.goto(P.site + 'account.html?on=street-trees');
  await other.waitForSelector('#voters');
  ok('anyone can see who voted in public', new RegExp(NAME).test(await other.locator('#voters').textContent()), (await other.locator('#voters').textContent()).slice(0, 160));
  await other.locator('#voters td a').first().click();
  await other.waitForSelector('#voter');
  await other.waitForFunction(() => document.querySelectorAll('#voter tbody tr').length === 3 && document.querySelectorAll('#voter tbody tr[hidden]').length === 0).catch(() => null);
  const listed = await other.locator('#voter tbody tr').allTextContents();
  ok('and what that account made public', new RegExp(NAME).test(await other.locator('#voter h2').textContent()) && listed.length === 3, String(listed.length));
  ok('but not a vote on an address the site has no page at', made.join(',') === '200,200,200' && !/suspended|restore|no-such-claim/.test(await other.locator('#voter').textContent()), made.join(',') + ' ' + listed.join(' | ').slice(0, 200));
  await shot(other, '5-voter', true);
  const madeUp = await (await browser.newContext()).newPage();
  await madeUp.goto(P.site + 'account.html?on=your-account-has-been-suspended');
  await madeUp.waitForSelector('#signin');
  ok('and no list of voters is headed by an address the site has no page at', (await madeUp.locator('#voters').count()) === 0 && !/suspended/.test(await madeUp.locator('main').textContent()));

  // 7. private everywhere, then nothing public is left
  await page.click('button[data-acct=all-private]');
  await page.waitForFunction(() => !/Everyone/.test(document.querySelector('#votes tbody').textContent));
  await other.reload();
  await other.waitForSelector('#voter');
  ok('made private, the account shows nothing to anyone else', /no public votes/.test(await other.locator('#voter').textContent()));

  // 8. sign out: the page is a visitor's again; sign in again by the link in a new email
  await page.click('button[data-acct=signout]');
  await page.waitForSelector('#signin');
  ok('signed out, the account page offers Sign in', true);
  await page.goto(P.site + 'p/street-trees.html');
  await page.waitForLoadState('networkidle');
  ok('signed out, the thumbs are the browser\'s own again', (await page.locator('h1 .vn.mine').count()) === 1 && /Saved in this browser only/.test(await page.locator('h1 .vn.mine').textContent()));
  await page.goto(P.site + 'account.html');
  await page.click('button[data-acct=signin]');
  await page.fill('#acct-email', WHO);
  await new Promise(r => setTimeout(r, 1200));
  await page.click('dialog.acct button[type=submit]');
  await page.waitForSelector('#acct-code');
  const before = m.code;
  let m2 = await mail(WHO);
  for (let i = 0; i < 50 && m2.code === before; i++) { await new Promise(r => setTimeout(r, 100)); m2 = await mail(WHO); }
  await page.goto(m2.link);
  await page.waitForSelector('#votes');
  ok('the link in the email signs in too, and lands on the page it was asked from', page.url() === P.site + 'account.html', page.url());
  ok('by a code that is finished with this browser\'s own secret', asked.some(a => a.startsWith('POST /auth/v1/token?grant_type=pkce')) && asked.every(a => !/[?&#]access_token=/.test(a)));
  ok('and the secret is used up', (await page.evaluate(() => localStorage.getItem('ise-asked'))) === null);
  ok('with the account as it was left', new RegExp(NAME).test(await page.locator('#me h2').textContent()));

  // 8b. A session written into an address signs nobody in. This is Ann's own, live session, in a browser that is not hers:
  //     the page that took it would have signed its reader in as Ann, which is what a link made by a stranger did before.
  const hers = await page.evaluate(() => JSON.parse(localStorage.getItem('ise-session')));
  const stranger = await (await browser.newContext({ viewport: { width: 1280, height: 900 } })).newPage();
  const strangerAsked = [];
  stranger.on('request', r => { if (r.url().startsWith(P.api)) strangerAsked.push(r.method() + ' ' + r.url().slice(P.api.length)); });
  stranger.on('pageerror', e => errors.push(String(e)));
  await stranger.goto(P.site + 'p/street-trees.html#access_token=' + hers.access_token + '&refresh_token=' + hers.refresh_token + '&expires_in=3600&token_type=bearer');
  await stranger.waitForLoadState('networkidle');
  const took = await stranger.evaluate(() => ({ session: localStorage.getItem('ise-session'), signed: document.documentElement.hasAttribute('data-signed'), url: location.href }));
  ok('a link with a session written into it signs nobody in', took.session === null && !took.signed, JSON.stringify(took).slice(0, 120));
  ok('and the session is taken out of the address', took.url === P.site + 'p/street-trees.html', took.url.slice(0, 120));
  ok('and nothing is asked of the account service', strangerAsked.length === 0, strangerAsked.join(', '));

  // 8c. the link in an email, opened in a browser that did not ask for it, signs nobody in and says why
  await other.goto(P.site + 'account.html');
  await other.click('button[data-acct=signin]');
  await other.fill('#acct-email', WHO);
  await new Promise(r => setTimeout(r, 1200));
  await other.click('dialog.acct button[type=submit]');
  await other.waitForSelector('#acct-code');
  let m3 = await mail(WHO);
  for (let i = 0; i < 50 && m3.code === m2.code; i++) { await new Promise(r => setTimeout(r, 100)); m3 = await mail(WHO); }
  await stranger.goto(m3.link);
  await stranger.waitForSelector('dialog.acct[open]');
  const told = await stranger.locator('dialog.acct .dup').textContent();
  ok('a link opened in a browser that did not ask signs nobody in, and says why', /only in the browser that asked for it/.test(told) && (await stranger.evaluate(() => localStorage.getItem('ise-session'))) === null, told);
  ok('its code is sent nowhere and leaves the address', strangerAsked.every(a => !/grant_type=pkce/.test(a)) && stranger.url() === P.site + 'account.html', stranger.url() + ' ' + strangerAsked.join(', '));
  await shot(stranger, '6-not-asked-here');

  // 8d. a reader who is signed in and follows a link with a code in it stays signed in, as themselves
  const callsBefore = asked.length;
  await page.goto(P.site + 'p/street-trees.html?code=11111111-2222-3333-4444-555555555555');
  await page.waitForFunction(() => document.documentElement.hasAttribute('data-signed'));
  const still = await page.evaluate(() => ({ id: JSON.parse(localStorage.getItem('ise-session')).user.id, url: location.href }));
  ok('a code this browser did not ask for changes nothing for a signed-in reader', still.id === hers.user.id && still.url === P.site + 'p/street-trees.html' && asked.slice(callsBefore).every(a => !/grant_type=pkce/.test(a)), JSON.stringify(still));

  // 8g. an address with a doubled slash is cleaned like any other, and the reader on it is still signed in
  await page.goto(P.site + '/p/street-trees.html?code=11111111-2222-3333-4444-555555555555');
  await page.waitForFunction(() => document.documentElement.hasAttribute('data-signed')).catch(() => null);
  const doubled = await page.evaluate(() => ({ signed: document.documentElement.hasAttribute('data-signed'), url: location.href }));
  ok('an address with a doubled slash is cleaned too', doubled.signed && doubled.url === P.site + '/p/street-trees.html', JSON.stringify(doubled));

  // 8h. inside another page's frame an account does nothing: a click there can be aimed by whoever drew the page around it
  await page.route(P.site + 'framed-by-somebody.html', r => r.fulfill({ contentType: 'text/html', body: '<!doctype html><title>x</title><iframe src="account.html" style="width:900px;height:700px"></iframe>' }));
  const beforeFrame = asked.length;
  await page.goto(P.site + 'framed-by-somebody.html');
  await page.waitForTimeout(1500);
  const inFrame = page.frames().find(f => /account\.html$/.test(f.url()));
  const drawn = inFrame ? await inFrame.evaluate(() => ({ me: !!document.querySelector('#me'), buttons: document.querySelectorAll('button[data-acct]').length, held: !!localStorage.getItem('ise-session') })) : null;
  ok('in a frame the account page draws nothing of the account and asks the service nothing', !!drawn && drawn.held && !drawn.me && drawn.buttons === 0 && asked.length === beforeFrame, JSON.stringify(drawn) + ' ' + asked.slice(beforeFrame).join(','));
  await page.unroute(P.site + 'framed-by-somebody.html');

  // 8e. signing in with Google leaves the page with the hash of a new secret, and never the secret
  await stranger.goto(P.site + 'account.html');
  await stranger.click('button[data-acct=signin]');
  const [toGoogle] = await Promise.all([stranger.waitForRequest(r => /\/auth\/v1\/authorize\?provider=google/.test(r.url())), stranger.click('dialog.acct button.provider')]);
  const sent = new URL(toGoogle.url()).searchParams;
  const kept = await stranger.evaluate(() => JSON.parse(localStorage.getItem('ise-asked') || 'null')).catch(() => null);
  ok('Continue with Google sends the reader off with a challenge', /^[A-Za-z0-9_-]{43}$/.test(sent.get('code_challenge') || '') && sent.get('code_challenge_method') === 's256' && sent.get('redirect_to') === P.site + 'account.html', toGoogle.url().slice(0, 200));
  ok('and the secret stays in the browser', !kept || toGoogle.url().indexOf(kept.v) < 0);
  await page.goto(P.site + 'account.html');
  await page.waitForSelector('#votes');

  // 8f. a reader nobody has seen before signs in by the link alone, which is all the service's own email carries
  const fresh = await (await browser.newContext({ viewport: { width: 1280, height: 900 } })).newPage();
  const freshAsked = [];
  fresh.on('request', r => { if (r.url().startsWith(P.api)) freshAsked.push(r.method() + ' ' + r.url().slice(P.api.length)); });
  fresh.on('pageerror', e => errors.push(String(e)));
  await fresh.goto(P.site + 'p/street-trees.html');
  await fresh.locator('h1 a.vote.up').click();
  await fresh.locator('h1 .vn.mine a.signin').click();
  await fresh.fill('#acct-email', 'bea@practice.test');
  await fresh.click('dialog.acct button[type=submit]');
  await fresh.waitForSelector('#acct-code');
  const m4 = await mail('bea@practice.test');
  await fresh.goto(m4.link);
  await fresh.waitForSelector('#acct-name');
  const came = await fresh.evaluate(() => ({ url: location.href, session: !!localStorage.getItem('ise-session'), secret: localStorage.getItem('ise-asked') }));
  ok('a new reader is signed in by the link alone, in the browser that asked', came.session && came.secret === null && came.url === P.site + 'p/street-trees.html' && freshAsked.some(a => a.startsWith('POST /auth/v1/token?grant_type=pkce')), JSON.stringify(came));
  ok('and is asked to set the account up, with the thumb they came from offered', /Bring in what this browser has kept: 1 thumb/.test(await fresh.locator('dialog.acct').textContent()));

  // 9. delete the account
  page.once('dialog', d => d.accept());
  await page.click('button[data-acct=delete]');
  await page.waitForSelector('#signin');
  const ask = (fn, body) => fetch(P.api + '/rest/v1/rpc/' + fn, { method: 'POST', headers: { apikey: P.key, 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).then(r => r.json());
  const left = await ask('tally', { ids: ['street-trees', 'trees-cool-streets', 'trees-cost-money', 'trees-cool-streets street-trees', 'trees-cost-money street-trees', 'your-account-has-been-suspended'] });
  const gone = await ask('voter', { who: hers.user.id });
  ok('deleting the account removes it and every vote', Array.isArray(left) && left.length === 0 && gone === null, JSON.stringify(left) + ' ' + JSON.stringify(gone));

  ok('no script error on any page', errors.length === 0, errors.join(' | '));
  const madeUpPages = /^\/?p\/(your-account-has-been-suspended|to-restore-it-visit-another-site|no-such-claim)\.json$/;
  ok('the only files the site did not have were the pages of the made-up addresses she voted on', missing.length > 0 && missing.every(u => madeUpPages.test(u)), missing.filter(u => !madeUpPages.test(u)).join(' | '));
  ok('the only call the service refused was the wrong code', refused.join(',') === '403 /auth/v1/verify', refused.join(','));
  console.log(log.join('\n'));
  await browser.close();
})().catch(e => { console.log(log.join('\n')); console.error('STOPPED', e.message.split('\n').slice(0, 6).join('\n')); process.exit(1); });
