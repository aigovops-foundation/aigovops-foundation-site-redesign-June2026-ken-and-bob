# Data map and privacy approval matrix (T02)

**Status: preparation for founder and legal review. Not legal advice, not approval, not a privacy policy.**
The live `privacy.html` keeps its “Draft for founder & legal review” warning and is not changed by this work.

Columns: **Verified** = source evidence, not deployed behavior. The original baseline was Site `d00e4fb` /
Omni `3205e11`; shared-engine and mobile-API evidence below is from the review branches, not production.
**Unknown** = not verifiable from source; needs the named owner. A row's gate is **open** until
its unknowns are answered *and* founder/legal sign it off. Nothing here is marked passed.

## Mobile v1 (organization policy packs; no account, no payments, no voice, Wren off)

The Rotary example is not a policy for other organizations. A locally selected/imported pack must
contain the organization's own reviewed sources, rules and escalation contacts; learning content is optional;
invalid or absent packs issue no verdict. Pack import must not execute code or contact a server.

| # | Flow | Data | Where it goes | Verified (evidence) | Unknown / pending | Owner | Decision needed | Gate |
|---|---|---|---|---|---|---|---|---|
| M1 | Bundled checker, local imported packs and lessons | Answers stay in memory; imported packs can contain organization-supplied text and contacts | Device only, subject to OS backups | Rotary content is bundled; its `manifest.json` has `offlineRequired: true`, `remoteFetch: false`. The mobile PR pins engine v0.4.2 at `cafa414011ceb3e563a2ce68d8acf342e9decdcb`; source tests cover bounded declarative import, separate organization results/citations, no automatic Rotary fallback, a default-off build with `connect-src 'none'`, and no fetches in the offline flow. This is not device network evidence. | Physical-device traffic capture and OS backup/restore behavior; rights review of imported content remains the supplying organization's responsibility. | Mobile lead | None beyond device evidence and organization review | Open |
| M2 | Optional local records | Selected answers, labels, reasons, policy/content identity and check code; no typed case narrative. Imported labels and contacts may still contain identifying or confidential text | Device storage, opt-in | Mobile source stores three categories in Capacitor Preferences (`records.v2`, `guide.selected`, `packs.imported.v1`), confirms delete-all and tests record/rerun/delete; Android source disables backup and device transfer. iOS saved data may appear in user-enabled backups. No account or remote record sync is present. | Physical-device delete/backup/restore and at-rest protection; verify Apple/Google backup settings on the actual build. | Mobile lead | Confirm and disclose backup exceptions; review imported content | Open |
| M3 | Native sharing | The text the person chooses to share | OS share sheet → app the person picks | Mobile source shows a preview before invoking `@capacitor/share`; automated tests compare exported check text with the engine's record and exercise cancel paths. | Real iOS/Android share-sheet destinations and exact shared text have not been exercised on a device. | Mobile lead | Approve the share text | Open |
| M4 | Club kit recap | Recap text with date and rule-set version only | Share sheet, person-initiated | `club-kit.json` recap names no one; validator checks placeholders. | — | Content reviewer | Content review | Open |
| M5 | Analytics | None | — | The mobile runtime dependency inventory is Capacitor App/Core/Preferences/Share and `@noble/hashes`; no analytics/crash SDK appears in the lockfile, and the default build forbids `connect-src`. | Verify the exact packaged binary and Apple/Google crash-report console settings; store forms depend on this. | Mobile lead | Keep “no analytics” or redo the forms | Open |
| M6 | App/crash logs | Unknown | OS / store consoles | — | Whether crash reports from Apple/Google consoles are enabled and what they contain. | Mobile lead | Disclose or disable | Open |
| M7 | Accounts and erasure | None in v1 | — | v1 omits accounts (DECISIONS.md). Play account-deletion rules apply only if accounts are added. | — | Founders | Re-open this matrix before adding accounts | Held |
| M8 | Payments/donations | None in v1 | — | See `FUNDING-GATES.md`. Website Stripe pages unchanged. | D-U-N-S **missing**. | Founders | Held per Bob | **Held** |

## Optional Wren (off until configured and separately gated)

| # | Flow | Data | Where it goes | Verified (evidence) | Unknown / pending | Owner | Decision needed | Gate |
|---|---|---|---|---|---|---|---|---|
| W1 | Wren chat | Message, up to 12 client-held history items, exact registered pack identity; checker level/rule ids only if attached | App → staged Omni `/api/mobile/v1/wren/chat` → Anthropic | Review-branch `core/mobile_wren.py` and `docs/API-MOBILE-WREN-V1.md`: default off; exact consent version/digest, registered pack fingerprint and operator acknowledgement required; no chat text persisted by this module; metadata-only receipts, request/daily/concurrency caps. The mobile PR stages consent/decline, withdrawal, history preview and default-off UI behind a compile-time preview flag; tests stub providers. Legacy website `/api/wren/chat` is a different contract. | Live end-to-end and device evidence; Anthropic retention, training use and zero-data-retention status **for the Foundation's account**; binding terms, sub-processors and region. | Founders + counsel | Confirm account terms/settings before enabling any client | Open |
| W2 | Server access logs | IP, path, time | Omni host | `scripts/control_room_serve.py log_message` is a no-op (no access log in the app). Error logging separate. | Reverse proxy / host / CDN logs and their retention (not in repo). | Operator | Document host log retention | Open |
| W3 | Backups | Ledger metadata and report queue; not chat text or opted-in snippets | Droplet backups | Review-branch report snippets are stored separately and excluded by `scripts/backup.py`; synthetic backup tests verify exclusion. Pseudonymous steward references in report metadata are not anonymous data. | Production backup schedule, retention, location, encryption, restoration behavior and real-host verification. | Operator | Document and verify deployed backup/restore behavior | Open |
| W4 | AI-generated content | Wren replies | Shown in app | Wren is framed as general guidance, never approval (`DECISIONS.md`); the staged default-off mobile flow includes a Report answer action with mocked tests. | Play's policy/operational review and live report routing if Wren ships; not exercised on a real provider. | Mobile lead | Approve the in-app reporting and operator process | Open |
| W5 | Missing config | — | — | Staged API tests verify default-off gates, stale/missing/declined consent and wrong organization/ruleset/hash all produce zero mocked provider calls. Only exact iOS/Android local WebView origins receive public-route CORS grants; operator routes require steward sessions. The mobile default build omits Wren UI/chunks/routes and uses `connect-src 'none'`; optional preview requires an exact HTTPS origin and matching engine/Rotary pack identity. Custom organization Wren is unavailable without a separately reviewed server registry entry; no Rotary fallback. | Configuration, deployed behavior and independent provider-safety evaluation. | Mobile/API lead | Keep Wren out of v1 until every gate is evidenced | Open |
| W6 | Answer reports | Metadata by default; one message snippet only with separate opt-in | Staged report API → steward-only queue; snippet in a separate private file | `core/mobile_wren_reports.py`: personal-data-looking snippets refused; snippet deleted on closure or after 30 days; closed report metadata purged after 90 days. Clock-driven sweep wired into fleet tick; snippet contents absent from routine ledger/board/backups in synthetic tests. The staged mobile Report answer flow is covered with mocked requests. | Appointed operator, approved retention, actual timer/deletion behavior on host; heuristic filtering does not prove snippets contain no personal data. | Founders + safety operator | Approve retention/incident process and prove client/host behavior before enabling | Open |

## Website and Omni flows outside mobile v1 (context; not a deployment claim)

| # | Flow | Verified | Unknown / pending |
|---|---|---|---|
| S1 | Web checker analytics | Plausible aggregate event props (verdict, categories) only for settled checks; no answers or free text (checker code, `privacy.html`). | Plausible processor terms as applied to this site. |
| S2 | Voice memos (web) | `core/wren.py`: `RETENTION_DAYS = 14`; ElevenLabs transcription only when a key is configured; founder notification. Voice is **out of mobile v1**. | ElevenLabs retention/training settings for the account; notification email contents and mailbox retention. |
| S3 | Erasure (web) | `core/erasure.py`: preview/confirm, retries, documented exceptions, suppression list. | Whether suppression and backups are acceptable deletion exceptions — counsel. |
| S4 | Email | Magic-link and notification mail via Microsoft Graph (Omni). | Mailbox retention policy. |

`docs/data-flow/DATA-FLOW.md` describes an older chatbot architecture (direct/proxy Anthropic calls); treat
Omni `core/wren.py` as the legacy website source. The staged mobile contract is
`docs/API-MOBILE-WREN-V1.md`; neither an old diagram nor passing mock-provider tests proves live readiness.

## Deletion completion evidence (when accounts or Wren ship)

A deletion is complete only with: the request id, each store touched with a before/after count, the
documented exceptions that applied (suppression, legal hold, backups rolling off by date), and the date
backups age out. Destructive tests use isolated synthetic data only.

## Sign-off (all blank until signed; do not fill on anyone's behalf)

| Role | Name | Date | Scope signed |
|---|---|---|---|
| Founder | | | |
| Founder | | | |
| Counsel | | | |
