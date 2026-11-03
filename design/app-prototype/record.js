// Records the end-to-end prototype demo for one platform:  node record.js ios|android OUT_DIR OMNI_PORT
// The page is served as https://www.aigovops-foundation.com/design/app-prototype/ (from this repo) and
// Delete my data's API calls are forwarded to a local Omni server, so that part runs the real server code.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [P, OUT, PORT] = process.argv.slice(2);
const ROOT = path.resolve(__dirname, '..', '..');
const W = 640, H = 1160, SCALE = 1.5;
const wait = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: SCALE,
    recordVideo: { dir: OUT, size: { width: W * SCALE, height: H * SCALE } } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.route('https://www.aigovops-foundation.com/**', route => {
    const u = new URL(route.request().url());
    let f = path.resolve(ROOT, '.' + decodeURIComponent(u.pathname));
    if (f !== ROOT && !f.startsWith(ROOT + path.sep)) return route.fulfill({ status: 403, body: '' });   // never outside the repo
    if (u.pathname.endsWith('/')) f = path.join(f, 'index.html');
    if (!fs.existsSync(f) || !fs.statSync(f).isFile()) return route.fulfill({ status: 404, body: '' });
    const ct = f.endsWith('.html') ? 'text/html' : f.endsWith('.css') ? 'text/css' : f.endsWith('.woff2') ? 'font/woff2' : 'application/octet-stream';
    route.fulfill({ status: 200, contentType: ct, body: fs.readFileSync(f) });
  });
  await page.route('https://community.aigovops-foundation.com/**', async route => {
    const r = route.request(), u = new URL(r.url());
    const resp = await route.fetch({ url: `http://127.0.0.1:${PORT}${u.pathname}`, headers: { ...r.headers(), origin: 'https://www.aigovops-foundation.com' } });
    route.fulfill({ response: resp });
  });
  await page.goto(`https://www.aigovops-foundation.com/design/app-prototype/index.html?p=${P}&server=1`);
  await page.evaluate(() => document.fonts.ready);
  const name = P === 'ios' ? 'iPhone' : 'Android';
  const cap = (c, s) => page.evaluate(([c, s]) => demo.caption(c, s), [c, s]);
  async function tap(sel, pause = 650) {
    const el = page.locator(sel).last();
    await el.evaluate(e => e.scrollIntoView({ block: 'center', behavior: 'smooth' }));
    await wait(550);
    const b = await el.boundingBox();
    const x = b.x + b.width / 2, y = b.y + b.height / 2;
    await page.evaluate(([x, y]) => demo.tap(x, y), [x, y]);
    await wait(260);
    await page.mouse.click(x, y);
    await wait(pause);
  }
  const scrollTo = async (id, pause = 900) => { await page.evaluate(id => demo.scrollTo(id), id); await wait(pause); };

  // intro
  await page.evaluate(n => demo.card(`${demo.icon(96, 'big')}<h1>AI Guide</h1><p>An app prototype on ${n}, built from the Foundation’s live learning pages and running the real Rotary checker rules.</p><p>Not in the App Store or Google Play yet. Demo data.</p><div class="tag">AiGovOps Foundation</div>`), name);
  await wait(4200);
  await page.evaluate(() => demo.card(null));
  await wait(600);

  await cap('First launch', 'One question sends Rotary members and other groups to the right guide.');
  await wait(2600);
  await tap('[data-act="door"][data-val="rotary"]', 900);

  await cap('Check an AI use', 'A donor thank-you post, written with a licensed AI tool.');
  await wait(1400);
  await tap('[data-act="task"][data-val="social"]');
  await tap('[data-act="input"][data-val="donors"]');
  await tap('[data-act="tool"][data-val="licensed"]');
  await cap('A clear verdict, and what to do next', 'Donor names and gift amounts stay out of AI tools, whatever the tool.');
  await scrollTo('verdict', 4200);

  await cap('Share the record', 'Send it to the club secretary with the phone’s own share sheet.');
  await tap('[data-act="share"]', 3000);
  await page.evaluate(() => document.getElementById('scrim').click());
  await wait(700);

  await cap('Check before you paste', 'Share a message from another app. The scan runs on the phone.');
  await page.evaluate(() => demo.messages(true, false)); await wait(2200);
  await page.evaluate(() => demo.messages(true, true)); await wait(700);
  await page.evaluate(() => demo.shareFromMessages()); await wait(1800);
  await tap('#toguide', 900);
  await cap('Found on this phone, sent nowhere', 'Gift amounts next to names, an email address and a phone number.');
  await wait(4000);
  await tap('[data-act="scancheck"]', 700);
  await cap('The checker, already filled in', 'Same rules, same verdict: take the donor details out first.');
  await scrollTo('verdict', 3800);

  await cap('Wren asks before anything leaves the phone', 'A one-time consent screen names Anthropic’s Claude.');
  await tap('[data-act="tab"][data-val="wren"]', 900);
  await tap('[data-act="startwren"]', 3800);
  await tap('[data-act="allow"]', 1200);
  await cap('A real conversation, one question at a time', 'This demo shows a sample reply; the app talks to the live service.');
  await page.evaluate(() => demo.type('We’re a volunteer animal-rescue group. A few of us use AI for posts. Where do we start?'));
  await wait(1600);
  await tap('[data-act="send"]', 3600);
  await cap('Every answer can be reported', 'Google Play requires it for AI apps. Bob and Ken read each report.');
  await tap('[data-act="report"]', 2000);
  await tap('[data-act="reported"]', 2600);

  await cap('Works offline', 'Airplane mode on. The checker still answers at once.');
  await page.evaluate(() => demo.airplane(true)); await wait(1500);
  await tap('[data-act="tab"][data-val="check"]', 700);
  await tap('[data-act="tool"][data-val="free"]', 700);
  await scrollTo('verdict', 2400);
  await tap('[data-act="tab"][data-val="wren"]', 3000);
  await page.evaluate(() => demo.airplane(false)); await wait(1000);

  await cap('Learn, offline too', 'The policy quiz and the printable cards.');
  await tap('[data-act="tab"][data-val="learn"]', 1200);
  await tap('[data-act="quiz"][data-val="1"]', 3000);
  await scrollTo('s-cards', 2600);

  await cap('Delete my data', 'Running the Foundation’s real server code, with a test address.');
  await tap('[data-act="tab"][data-val="settings"]', 1400);
  await tap('[data-act="delete"]', 1000);
  await page.evaluate(() => demo.typeEmail('pat@example.org')); await wait(1300);
  await tap('[data-act="sendlink"]', 2600);
  await cap('The emailed link opens the app', 'The link works once, for two hours.');
  await wait(800);
  await tap('#banner', 3200);
  await cap('See what’s held, then delete it', 'Nothing goes until the button is pressed.');
  await wait(1200);
  await tap('[data-act="confirm"]', 1800);
  await cap('A receipt', 'What went, and what the server can’t reach from here.');
  await wait(2000);
  await page.evaluate(() => demo.scrollBy(260)); await wait(2600);

  await cap('What’s next', 'Store accounts, then testing with the pilot clubs, then submission.');
  await page.evaluate(() => demo.card(`${demo.icon(96, 'big')}<h1>What’s next</h1><p>1. Store accounts for the Foundation<br>2. TestFlight and Google Play testing with the pilot clubs<br>3. Submit to the App Store and Google Play</p><p>Try the guide today: aigovops-foundation.com/learning</p><div class="tag">AiGovOps Foundation</div>`));
  await wait(4500);

  const video = page.video();
  await ctx.close();
  const src = await video.path();
  fs.renameSync(src, path.join(OUT, `${P}.webm`));
  await browser.close();
  console.log(JSON.stringify({ platform: P, errors }));
})().catch(e => { console.error('RECORD FAILED', e); process.exit(1); });
