#!/usr/bin/env node
// Offline tests for js/next-meeting.js: the "Next meeting" lines show the viewer's own
// day and hour next to Pacific time (Omni-Rapp-June-2026#491, persona Priya in Singapore).
const fs = require('fs');
const path = require('path');
const { when } = require('../js/next-meeting.js');

let passed = 0, failed = 0;
function check(cond, label) {
  if (cond) { passed++; console.log(`  ok   ${label}`); }
  else { failed++; console.log(`  FAIL ${label}`); }
}

const t = new Date('2026-12-03T22:00:00Z');
const sg = when(t, 'Asia/Singapore');
check(sg === 'Thu, Dec 3, 2:00 PM PST · Fri, Dec 4, 6:00 AM GMT+8 your time', `Singapore sees Pacific and her own Friday morning (${sg})`);
const la = when(t, 'America/Los_Angeles');
check(la === 'Thu, Dec 3, 2:00 PM PST', `Los Angeles sees Pacific once, with the zone (${la})`);
const ldn = when(t, 'Europe/London');
check(ldn === 'Thu, Dec 3, 2:00 PM PST · Thu, Dec 3, 10:00 PM GMT your time', `London sees its own evening (${ldn})`);
check(when(t, '') === 'Thu, Dec 3, 2:00 PM PST · Thu, Dec 3, 10:00 PM UTC', 'an unknown viewer zone gives a UTC line');
check(when(t, 'Not/AZone') === 'Thu, Dec 3, 2:00 PM PST · Thu, Dec 3, 10:00 PM UTC', 'an invalid viewer zone gives a UTC line');
const summer = when(new Date('2026-07-09T21:00:00Z'), 'Asia/Singapore');
check(summer === 'Thu, Jul 9, 2:00 PM PDT · Fri, Jul 10, 5:00 AM GMT+8 your time', `daylight time is labelled PDT (${summer})`);

const root = path.join(__dirname, '..');
for (const page of ['index.html', 'academy.html', 'community.html', 'open-source.html', 'learning/resources/index.html']) {
  const html = fs.readFileSync(path.join(root, page), 'utf8');
  check(/<script src="\/?js\/next-meeting\.js(\?v=[\w.]+)?"><\/script>/.test(html), `${page} loads js/next-meeting.js`);
  check(html.includes('AiGovOpsNextMeeting.when(t)'), `${page} formats its next-meeting line with it`);
}

console.log(`test-next-meeting-time.js: ${passed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
