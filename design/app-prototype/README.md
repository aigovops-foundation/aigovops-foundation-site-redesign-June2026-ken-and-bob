# AI Guide app prototype

A clickable prototype of the AI Guide app, in iPhone and Android styles, and the script that records
its end-to-end demo. It is not an installable native app. The separate Capacitor iOS/Android
builds live in [the mobile repository](https://github.com/aigovops-foundation/rotary-ai-guide-mobile);
production signing and store submission remain separately gated.

- `template.html` is the source. `build.py` embeds the pinned engine from
  `js/vendor/community-ai-guide-engine/`, its LICENSE/NOTICE, and the checker's adapter from
  `learning/ai-for-rotarians/index.html` (between the `rules:start` and `rules:end` markers).
  Run `python3 design/app-prototype/build.py` after changing any input. `--check` fails if
  the generated page has drifted, and `scripts/test-learning.js` runs it in CI.
  `--artifact OUT.html` includes the same engine and adapter without an engine network fetch.
- `index.html?p=ios` or `?p=android` opens it. It isn't linked from the site, and it's marked noindex.
- `record.js` records the demo. It serves the page as www.aigovops-foundation.com and forwards
  Delete my data to a local Omni server, so that part runs the real server code with a test address:

```bash
# from the Omni repo, with a seeded test address (see the recording session notes)
OMNI_HOME=$(mktemp -d) OMNI_CR_PORT=8765 OMNI_ERASE_DEV_LINK=1 OMNI_AUTH_DEV=1 OMNI_EMAIL_DRYRUN=1 \
  python3 scripts/control_room_serve.py &
node design/app-prototype/record.js ios OUT_DIR 8765      # then: android
```

What's real: the checker's rules and verdicts. Delete my data is demo-only unless the recorder
explicitly enables its local test server; the default page sends no deletion request.
Wren's reply and the other apps on the phone are samples. Live Wren requires separate provider,
privacy and operational approvals as well as user consent; this prototype does not enable it.
