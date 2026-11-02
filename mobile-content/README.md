# mobile-content — Rotary example pack for Community AI Guide

Source-referenced, offline content for the **Rotary example** of the reusable Community AI Guide
(mobile v1 and any later web reuse). It is not a policy for other organizations: select it explicitly,
and never load its Rotary rules or citations for a different organization's pack. Everything here is
**draft pending content review, rights review
and legal approval** (`manifest.json → gates`). It is an independent guide: never Rotary approval,
certification or endorsement.

| Path | What it is | Schema |
|---|---|---|
| `manifest.json` | Bundle entry point: version, rule set, file list, pending gates. `offlineRequired: true`, `remoteFetch: false`. | `schema/manifest.schema.json` |
| `cases/*.json` | Six task-led cases: lesson with § references, safe alternative, checker entry, illustrated outcomes, open ambiguities. | `schema/case.schema.json` |
| `club-kit.json` | 30-minute offline facilitator kit and shareable recap text (placeholders `{date}`, `{rulesetId}`, `{rulesetVersion}`). | `schema/club-kit.schema.json` |
| `sources.json` | Source and rights inventory, including bundled fonts and excluded Rotary marks. | `schema/sources.schema.json` |
| `examples/pilot-feedback.synthetic.json` | Synthetic example of one pilot observation. | `schema/pilot-feedback.schema.json` |
| `test/validate.mjs` | Dependency-free validator and content tests. | — |

```bash
node mobile-content/test/validate.mjs
```

## Contract for consumers (mobile app, engine)

- **`checkerEntry` opens the checker on a task, nothing more.** It carries `task` (a checker
  `TASKS` id) and, for meeting notes only, `meetKind`. It never carries inputs, permissions, tool or
  meeting answers: the person answers every safety question themselves.
- **`outcomes[].selections` are illustrations, never state.** They use the checker's own state shape
  (`blankState()`) so the validator can prove each one produces `expectedLevel` / `expectedWord` under
  the current evaluator. Display them as “if…, the checker says…”; never load them into the checker.
- **Fail closed on rule-set drift.** Every file pins `ruleset {id, version}`. The validator fails when
  it differs from the SRI/hash-pinned browser engine's `rotary.RULESET`; a consumer must refuse to show
  case outcomes whose rule set differs from its bundled evaluator and fall back to the checker alone.
- **Offline.** No file references a remote asset. Source URLs are links for the reader to open, not
  fetched content. No Rotary mark is bundled.
- **No tracking.** The club kit has no attendance, scores, streaks or certificates; the recap names no one.
- **Ambiguities are flagged, not resolved.** `ambiguities[]` records where the checker's current
  behaviour leaves a question for a content reviewer. Content never adds a Rotary rule the checker lacks.

These files are not in the `publish-content.yml` staging allow-list and nothing links to them. The
disabled `deploy.yml.disabled` rsynced the whole repository, so a re-enabled whole-repo deploy would make
them reachable at their paths; they contain nothing private. Release, privacy and pilot preparation lives in
[`docs/mobile/`](../docs/mobile/README.md).
