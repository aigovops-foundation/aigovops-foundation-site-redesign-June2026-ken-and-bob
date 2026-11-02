# AI Guide app prototype

A clickable prototype of the AI Guide app, in iPhone and Android styles, and the script that records
its end-to-end demo. It is not the app: the native shells (Capacitor and Tauri) come after the store
accounts. See the "AI Guide Apps: Store-Ready Plan" doc.

- `template.html` is the source. `build.py` copies in the checker's real rules from
  `learning/ai-for-rotarians/index.html` (between the `rules:start` and `rules:end` markers)
  and writes `index.html`. Run `python3 design/app-prototype/build.py` after changing either.
  `--check` fails if the copy has drifted, and `scripts/test-learning.js` runs it in CI.
- `index.html?p=ios` or `?p=android` opens it. It isn't linked from the site, and it's marked noindex.
- `record.js` records the demo. It serves the page as www.aigovops-foundation.com and forwards
  Delete my data to a local Omni server, so that part runs the real server code with a test address:

```bash
# from the Omni repo, with a seeded test address (see the recording session notes)
OMNI_HOME=$(mktemp -d) OMNI_CR_PORT=8765 OMNI_ERASE_DEV_LINK=1 OMNI_AUTH_DEV=1 OMNI_EMAIL_DRYRUN=1 \
  python3 scripts/control_room_serve.py &
node design/app-prototype/record.js ios OUT_DIR 8765      # then: android
```

What's real: the checker's rules and verdicts, and the Delete my data flow. What's demo: Wren's
reply (a sample; the app will use the live service after consent) and the other apps on the phone.
