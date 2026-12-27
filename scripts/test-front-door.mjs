// Front-door tests (Oct 2026): the simple home page, the Academy, Members and Write.
// Runs against BASE_URL (a local http.server on pull requests, the live site nightly).
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const BASE = new URL(process.env.BASE_URL || 'http://localhost:8080');
const OUT = path.join(ROOT, 'test-results', 'front-door');
const failures = [];
const notes = [];
const record = (ok, msg) => { (ok ? notes : failures).push(msg); };
const statusCache = new Map();
// Substack answers GitHub's datacenter IPs with 403 (bot wall) while serving browsers 200;
// a 403 from these hosts means "exists, blocked the robot", not "broken link".
const BOT_WALLED_HOSTS = ['aigovops.substack.com'];

async function status(url, api) {
  if (!statusCache.has(url)) {
    statusCache.set(url, (async () => {
      const walled = BOT_WALLED_HOSTS.includes(new URL(url).hostname);
      const fetchOnce = async () => { const r = await api.get(url, { maxRedirects: 10 }); return r.status() === 403 && walled ? 200 : r.status(); };
      try { return await fetchOnce(); } catch { try { return await fetchOnce(); } catch { return null; } }
    })());
  }
  return statusCache.get(url);
}

async function withLang(browser, lang, viewport) {
  const ctx = await browser.newContext({ viewport, ignoreHTTPSErrors: true });
  const page = await ctx.newPage();
  await page.addInitScript(`localStorage.setItem('aigovops-lang', '${lang}')`);
  return { ctx, page };
}

async function run() {
  const { chromium, request } = await import('playwright');
  await fs.mkdir(OUT, { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const api = await request.newContext({ timeout: 15_000, ignoreHTTPSErrors: true, extraHTTPHeaders: { 'user-agent': 'Mozilla/5.0 aigovops-front-door-test' } });
  try {
    // 1. Home: the Gate Check, the next meeting, four tasks and the Academy bar fit. English only since 2026-10-19 (no language toggle).
    for (const lang of ['en']) {
      for (const [w, h] of [[1280, 800], [390, 844]]) {
        const { ctx, page } = await withLang(browser, lang, { width: w, height: h });
        const errors = [];
        page.on('pageerror', (e) => errors.push(e.message));
        await page.goto(BASE.href, { waitUntil: 'networkidle', timeout: 20_000 });
        await page.waitForFunction((l) => document.documentElement.lang === l, lang, { timeout: 10_000 });
        await page.evaluate(() => document.fonts.ready);
        const cards = await page.locator('.task-card').count();
        record(cards === 5, `${lang} ${w}: home has the next meeting plus four task cards (${cards})`);
        // The way in for a newcomer (Dec 2026): the hero links the intro page.
        record(await page.locator('.home-hero a[href="what-we-do.html"]').count() === 1, `${lang} ${w}: home links the What we do page`);
        const menu = (await page.locator('.main-nav a').allTextContents()).map((t) => t.trim());
        record(menu.length === 8 && menu[0] === 'What we do' && menu.includes('Courses') && menu.includes('Blog'), `${lang} ${w}: the front menu keeps its eight items, Courses and Blog among them (${menu.join(' | ')})`);
        // Writing with us moved from its own card into the Substack card when the course took the slot.
        record(await page.locator('.home-hero a[href="write.html"]').count() === 1, `${lang} ${w}: home still links the Write page`);
        // The Gate Check leads the door (22 Oct estate review): the first link in the hero, src-tagged.
        const gateHref = await page.locator('.home-hero a').first().getAttribute('href');
        record(/^https:\/\/community\.aigovops-foundation\.com\/gate-check\.html\?src=home/.test(gateHref || ''), `${lang} ${w}: first home action runs the Gate Check (${gateHref})`);
        const h1 = (await page.locator('h1').innerText()).trim();
        record(h1.length > 0 && !h1.includes('[object'), `${lang} ${w}: h1 renders (${h1})`);
        if (w === 1280) {
          const bar = await page.locator('a.academy-bar').evaluate((b) => b.getBoundingClientRect().bottom);
          record(bar <= 800, `${lang} 1280×800: the next meeting, four tasks and the Academy bar fit above the fold (${Math.round(bar)}px)`);
        } else {
          const first = await page.locator('.task-card').first().evaluate((c) => c.getBoundingClientRect().bottom);
          record(first <= 844, `${lang} 390×844: first task card fits (${Math.round(first)}px)`);
        }
        const texts = await page.locator('.task-card h2, .task-card p:not(.task-msg), .academy-bar').allTextContents();
        record(texts.every((t) => !t.includes('[object') && t.trim().length > 0), `${lang} ${w}: no empty or [object] copy on the home cards`);
        const luma = await page.locator('#nextMeetingLink').getAttribute('href');
        record(/^https:\/\/(luma\.com|lu\.ma)\//.test(luma || ''), `${lang} ${w}: meeting button points at Luma (${luma})`);
        const whenText = (await page.locator('#nextMeeting').innerText()).trim();
        record(whenText.length > 0, `${lang} ${w}: next-meeting line has text (${whenText})`);
        record(!/teams/i.test(await page.content()), `${lang} ${w}: the private Teams call is not mentioned on the home page`);
        record(errors.length === 0, `${lang} ${w}: no page errors on home${errors.length ? ` (${errors.join('; ')})` : ''}`);
        await page.screenshot({ path: path.join(OUT, `home-${w}-${lang}.png`), fullPage: w === 390 });
        if (w === 1280) {
          await Promise.all([
            page.waitForURL((u) => u.pathname.endsWith('/academy.html'), { timeout: 10_000 }),
            page.locator('a.academy-bar').click(),
          ]);
          record(true, `${lang}: Academy bar lands on academy.html`);
        }
        await ctx.close();
      }
    }

    // 2. Academy: four doors, extras, and every link answers.
    {
      const { ctx, page } = await withLang(browser, 'en', { width: 1280, height: 800 });
      await page.goto(new URL('academy.html', BASE).href, { waitUntil: 'networkidle', timeout: 20_000 });
      for (const id of ['research', 'learn', 'practice', 'audit-ready', 'badges', 'peers', 'new', 'start', 'problem', 'ten']) {
        record(await page.locator(`#${id}`).count() === 1, `academy: #${id} exists once`);
      }
      const chips = await page.locator('.persona-chips a.persona-chip').count();
      record(chips === 6, `academy: six persona chips (${chips})`);
      const links = await page.locator('.doors a, .academy-extras a').evaluateAll((as) => as.map((a) => a.href));
      record(links.length >= 25, `academy: doors carry ${links.length} links`);
      for (const href of [...new Set(links)]) {
        const s = await status(href, api);
        record(s !== null && s < 400, `academy link ${href} → ${s ?? 'no response'}`);
      }
      const badges = await page.locator('#badges').innerText();
      record(!/members[- ]only|free/i.test(badges), 'academy: badges copy stays neutral on free vs members-only');
      await page.screenshot({ path: path.join(OUT, 'academy-1280-en.png'), fullPage: true });
      await ctx.close();
    }

    // 3. Old home anchors redirect to the Academy.
    for (const anchor of ['start', 'problem', 'ten']) {
      const { ctx, page } = await withLang(browser, 'en', { width: 1280, height: 800 });
      await page.goto(new URL(`index.html#${anchor}`, BASE).href, { waitUntil: 'domcontentloaded', timeout: 20_000 });
      await page.waitForURL((u) => u.pathname.endsWith('/academy.html'), { timeout: 10_000 }).catch(() => {});
      record(page.url().endsWith(`/academy.html#${anchor}`), `index.html#${anchor} redirects to academy.html#${anchor} (${page.url()})`);
      await ctx.close();
    }

    // 4. Members: free (Bob, 2026-12-26), with optional one-time gifts on the working Stripe links.
    {
      const { ctx, page } = await withLang(browser, 'en', { width: 1280, height: 800 });
      await page.goto(new URL('members.html', BASE).href, { waitUntil: 'networkidle', timeout: 20_000 });
      const prices = await page.locator('.tier-price').allInnerTexts();
      record(prices.length === 4 && /\$25\b/.test(prices[0]) && /\$50\b/.test(prices[1]) && /\$500\b/.test(prices[2]) && /any amount/i.test(prices[3]), `members: four optional gifts $25 / $50 / $500 / any amount (${prices.map((p) => p.replace(/\s+/g, ' ')).join(' | ')})`);
      const body = await page.locator('main').innerText();
      record(/membership is free/i.test(body), 'members: says membership is free');
      record(/optional/i.test(body) && /does not change what you get/i.test(body), 'members: gifts are optional and buy no extra access');
      // The Payment Links charge once, so the page must say one-time and never promise a yearly charge.
      record(prices.slice(0, 4).every((p) => /one time/i.test(p)) && /charged once/i.test(body) && !/yearly|every year|a year|\/ ?year/i.test(body), 'members: says one-time, never yearly');
      const hrefs = await page.locator('.tier-card a.btn').evaluateAll((as) => as.map((a) => [a.getAttribute('href'), a.dataset.stripePending || '']));
      const free = await page.locator('a.btn[data-free]').evaluateAll((as) => as.map((a) => a.getAttribute('href')));
      record(free[0] === 'https://community.aigovops-foundation.com/signin.html', `members: Join free opens the free sign-in (${free[0]})`);
      record(free.length === 1 && !/buy\.stripe\.com|checkout\.stripe\.com/.test(free[0]) && (/^mailto:bob\.rapp@aigovops\.community\?/.test(free[0]) || /^https:\/\//.test(free[0])), `members: the free button is a request, never a payment link (${free[0]})`);
      record(/membership in the aigovops foundation is free/i.test(await page.locator('meta[name="description"]').getAttribute('content') || ''), 'members: the search/social description says membership is free');
      record(hrefs.length === 4 && hrefs.every(([h]) => /^https:\/\/buy\.stripe\.com\//.test(h)), 'members: each gift button is a Stripe Payment Link');
      for (const [h, pending] of hrefs) if (h.startsWith('https://')) { const s = await status(h, api); record(s !== null && s < 400, `members: Stripe link ${h} → ${s}`); if (pending) record(false, `members: ${h} still carries data-stripe-pending`); }
      record(!/teams/i.test(body), 'members: no mention of the private Teams call');
      await page.screenshot({ path: path.join(OUT, 'members-1280-en.png'), fullPage: true });
      await ctx.close();
    }

    // 5. Write: four steps, six topics, a working send-a-draft target.
    {
      const { ctx, page } = await withLang(browser, 'en', { width: 1280, height: 800 });
      await page.goto(new URL('write.html', BASE).href, { waitUntil: 'networkidle', timeout: 20_000 });
      record(await page.locator('.steps li').count() === 4, 'write: four steps');
      record(await page.locator('.topics ul li').count() >= 6, 'write: at least six open topics');
      const href = await page.locator('.topics a.btn').getAttribute('href');
      record(/^https:\/\/(forms\.gle|docs\.google\.com)\//.test(href || '') || /^mailto:bob\.rapp@aigovops\.community\?/.test(href || ''), `write: Send a draft goes to the form or the interim mailto (${href})`);
      if ((href || '').startsWith('https://')) { const s = await status(href, api); record(s !== null && s < 400, `write: form link → ${s}`); }
      await page.screenshot({ path: path.join(OUT, 'write-1280-en.png'), fullPage: true });
      await ctx.close();
    }

    // 5b. What we do: the intro page fits both widths and ends on the Gate Check.
    for (const w of [1280, 390]) {
      const { ctx, page } = await withLang(browser, 'en', { width: w, height: 844 });
      const errors = [];
      page.on('pageerror', (e) => errors.push(e.message));
      await page.goto(new URL('what-we-do.html', BASE).href, { waitUntil: 'networkidle', timeout: 20_000 });
      record(await page.locator('h1').count() === 1, `what-we-do ${w}: one h1`);
      const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      record(over <= 0, `what-we-do ${w}: no sideways scroll (${over}px)`);
      const last = await page.locator('main a.btn').last().getAttribute('href');
      record(/gate-check\.html\?src=what-we-do/.test(last || ''), `what-we-do ${w}: ends on the Gate Check (${last})`);
      record(errors.length === 0, `what-we-do ${w}: no page errors${errors.length ? ` (${errors.join('; ')})` : ''}`);
      await page.screenshot({ path: path.join(OUT, `what-we-do-${w}.png`), fullPage: true });
      await ctx.close();
    }

    // 5c. The long lists can be searched: typing narrows them, clearing brings everything back.
    for (const [file, input, item, word] of [['cases.html', '#caseSearch', 'li[data-topic]', 'air canada'], ['blog.html', '#blogSearch', '.blog-card', 'air canada']]) {
      const { ctx, page } = await withLang(browser, 'en', { width: 390, height: 844 });
      await page.goto(new URL(file, BASE).href, { waitUntil: 'networkidle', timeout: 20_000 });
      const all = await page.locator(`${item}:visible`).count();
      await page.fill(input, word);
      const some = await page.locator(`${item}:visible`).count();
      record(some > 0 && some < all, `${file}: searching "${word}" shows ${some} of ${all}`);
      await page.fill(input, 'zzzzqq');
      record(/nothing matches/i.test(await page.locator('.page-filter [role="status"]').innerText()), `${file}: says so when nothing matches`);
      await page.fill(input, '');
      record(await page.locator(`${item}:visible`).count() === all, `${file}: clearing the search shows all ${all} again`);
      await ctx.close();
    }

    // 6. The Luma data file is well-formed and fresh enough.
    {
      const r = await api.get(new URL('data/next-meeting.json', BASE).href);
      record(r.status() === 200, `next-meeting.json → ${r.status()}`);
      let d = null; try { d = await r.json(); } catch {}
      record(d !== null && 'title' in d && 'start' in d && 'url' in d && 'updated' in d, 'next-meeting.json has title/start/url/updated');
      if (d) {
        record(/^https:\/\/(luma\.com|lu\.ma)\//.test(d.url), `next-meeting.json url is on Luma (${d.url})`);
        record(d.start === null || !Number.isNaN(Date.parse(d.start)), `next-meeting.json start parses (${d.start})`);
        const ageDays = (Date.now() - Date.parse(d.updated)) / 86_400_000;
        if (BASE.hostname !== 'localhost' && BASE.hostname !== '127.0.0.1') record(ageDays < 3, `next-meeting.json updated within 3 days (${ageDays.toFixed(1)} days)`);
        record(!/teams/i.test(JSON.stringify(d)), 'next-meeting.json never names Teams');
      }
    }

    // 7. Every page on the new path is in the sitemap.
    {
      const r = await api.get(new URL('sitemap.xml', BASE).href);
      const xml = r.status() === 200 ? await r.text() : '';
      for (const p of ['what-we-do.html', 'academy.html', 'members.html', 'write.html']) record(xml.includes(`/${p}</loc>`), `sitemap lists ${p}`);
    }
  } finally {
    await api.dispose();
    await browser.close();
  }
  const scorecard = { baseUrl: BASE.href, generatedAt: new Date().toISOString(), passed: notes.length, failed: failures.length, failures };
  await fs.writeFile(path.join(OUT, 'scorecard.json'), `${JSON.stringify(scorecard, null, 2)}\n`);
  console.log(`Front door (${BASE.href}): ${notes.length} passed, ${failures.length} failed`);
  for (const f of failures) console.error(`FAIL: ${f}`);
  if (failures.length) process.exitCode = 1;
}

run().catch((e) => { console.error(e); process.exitCode = 1; });
