# Community AI Guide engine pin

The Rotary checker uses the Apache-2.0 `community-ai-guide-engine` v0.4.2 browser artifact. Its
vendored bundle, golden fixtures, licence notices, and deterministic pin metadata are in
`js/vendor/community-ai-guide-engine/`; `engine.lock.json` records the full source commit, file
hashes, SRI, and Rotary ruleset version.

The page's `rules:start` / `rules:end` block is an adapter only. It aliases the engine API and does
not contain rule logic. The classic same-origin script is loaded with SRI before the checker
initializes. If it is unavailable, the checker fails closed: it shows no verdict, disables record
creation, refuses codes, stores no decodable remembered state, and does not count a check. The quiz,
rules, sharing, and routing remain available.

The page explicitly uses `CommunityAIGuideEngine.rotary`; the engine's declarative model is available
for other organizations to define packs for their own needs. The engine result contract is
`community-ai-guide.result/1`.

Untrusted organization-policy imports must use `createPackChecker(pack)`, which accepts only the
bounded `declarative/1` model. `createChecker()` retains a trusted legacy Rotary adapter for
compatibility; it is not an import boundary. The Site selects the bundled Rotary checker rather
than loading policies from visitors. Generic codes bind the exact policy ID, SHA-256 fingerprint
and ruleset. A fingerprint identifies content; it does not authenticate its author or approve it.

## Updating and checking the pin

From the Site repository, with the engine checkout beside it:

```sh
node scripts/sync-engine.js --engine ../community-ai-guide-engine --ref <commit>
node scripts/sync-engine.js --check
node scripts/sync-engine.js --check --engine ../community-ai-guide-engine
node scripts/test-learning.js
```

Only `scripts/sync-engine.js` writes the vendored files. Do not hand-edit them. The in-repository
check validates the lock hashes, SRI, and hash-prefixed page cache key. The cross-repository check additionally compares
the files with the pinned Git objects in the engine checkout.

## Provenance and pending external gates

The rules were extracted from the Rotary page's `rules:start` / `rules:end` block at Site commit
`d00e4fb` and pinned to engine commit
`cafa414011ceb3e563a2ce68d8acf342e9decdcb` (engine v0.4.2). The vendored golden fixtures preserve the original
outcomes for parity checks.

### Pending external gates

- Rotary content-reviewer sign-off on expected outcomes.
- Legal, licence, and trademark review.
- The engine repository is private, so Site CI verifies only in-repository consistency. A local
  `--check --engine ../community-ai-guide-engine` compared against the pinned commit successfully;
  a maintainer must still confirm source provenance before approving the release.
