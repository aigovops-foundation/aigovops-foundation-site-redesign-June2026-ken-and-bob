# Contributing

This is the AiGovOps Foundation's public website: static HTML, CSS and vanilla JS, a small
Python content pipeline, and GitHub Pages serving `main`. The repository is private.
Changes come from the co-founders, Bob Rapp and Ken Johnston, and from collaborators they invite.
By taking part you agree to the [code of conduct](CODE_OF_CONDUCT.md). Report security
problems privately, as [SECURITY.md](SECURITY.md) describes.

## Where the rules live

| Document | What it governs |
|---|---|
| [CLAUDE.md](CLAUDE.md) | The house rules, for people and AI agents alike |
| [docs/version-control/VERSION-CONTROL.md](docs/version-control/VERSION-CONTROL.md) | Branching, commit types, the PR process, CI, deploys |
| [content/stories/README.md](content/stories/README.md) | The publish pipeline: one Markdown file in, three things out |
| [design/wren-cafe/DESIGN-SYSTEM.md](design/wren-cafe/DESIGN-SYSTEM.md) | Colour, type and voice. Every page ends on one next step |
| [docs/version-control/CLOUD-MARY.md](docs/version-control/CLOUD-MARY.md) | The test tiers |
| [docs/community-ai-guide/DECISIONS.md](docs/community-ai-guide/DECISIONS.md) | Decisions agreed for the learning pages. Add a dated entry; never rewrite an agreed one |

`README.md`, `HIBT.md` and `COPY.md` are left over from June 2026 and are not current policy.

## Making a change

1. Branch from `main`: `feature/<what>-<month>-<year>`, `fix/<what>`, `docs/<what>` or `hotfix/<what>`.
   Never commit to `main` directly.
2. Make the change and run the checks below. All of them must pass.
3. Commit as `<type>: <summary>`, where the type is feat, fix, a11y, perf, docs, test, ci, refactor,
   content or chore. Paste the real test output into the commit or the PR rather than a promise
   that it passed.
4. Open a pull request. CI (`.github/workflows/automation-v3.yml`) runs these checks plus the docs,
   chaos and answer-page tiers, and an automated review may comment.
5. Squash-merge. GitHub Pages deploys `main` within a minute or two.

```bash
node scripts/test-unit.js && node scripts/test-unit-v3.js && node scripts/test-learning.js
node scripts/test-wren-consent.js
node scripts/test-xss.js && python3 scripts/test-fetch-sanitise.py
python3 scripts/test-publish-contract.py && python3 scripts/test-personas.py
python3 scripts/test-message.py && bash scripts/test-a11y.sh
python3 scripts/test-answer-pages.py && bash scripts/test-docs.sh
```

## Two rules that are easy to break

- **The publish job is bounded.** `publish-content.yml` commits to `main` unattended, and it fails
  on anything outside its `OUTPUTS` list. If a build step needs a new output, add one word to
  `OUTPUTS`. Never go back to a bare `git add -A`.
- **Third-party text is hostile until escaped.** Strip markup in Python and escape in JS, in that
  order. Use `safeHref()` on anything that reaches an `href`.

## Content

Stories go in `content/stories/*.md`, and the generator renders them. **Never rename a story's
slug once it is published.** The feed's `<guid>` is built from it, so a rename notifies every
subscriber as if the post were new. `content/drafts/` is regenerated and pruned, so keep
nothing there.

## Learning pages

- The Rotary rules live in
  [aigovops-foundation/community-ai-guide-engine](https://github.com/aigovops-foundation/community-ai-guide-engine).
  The page holds only an adapter between `/* rules:start` and `/* rules:end */`. Update the pin with
  `node scripts/sync-engine.js --engine ../community-ai-guide-engine --ref <commit>`; never hand-edit
  `js/vendor/community-ai-guide-engine/`. `node scripts/test-learning.js` runs the acceptance tests.
  Keep engine rules pure data/functions with no DOM; presentation belongs in the page adapter.
- Rebuild the printable cards with `python3 scripts/build_qr_card.py`. It fails if any card's text
  stops fitting.
- When AI did real work on a page, the page says "Created using AI tools".

## AI-assisted work

AI agents work in this repository under the same rules and through the same pull requests.
Their commits carry a `Co-Authored-By` line naming the model.

## Licence

This repository has no licence file yet. It is private, and all rights are reserved.
The Foundation agreed that the checker's rules engine will be released under Apache-2.0 when it
moves to its own repository (decision 2 in `docs/community-ai-guide/DECISIONS.md`). A licence for
this site is still for Ken and Bob to decide before it goes public.
