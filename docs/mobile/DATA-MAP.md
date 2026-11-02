# Data map and privacy approval matrix (T02)

**Status: preparation for founder and legal review. Not legal advice, not approval, not a privacy policy.**
The live `privacy.html` keeps its “Draft for founder & legal review” warning and is not changed by this work.

Columns: **Verified** = read in source at Site `d00e4fb` / Omni `3205e11` or in `mobile-content/` at this
branch. **Unknown** = not verifiable from source; needs the named owner. A row's gate is **open** until
its unknowns are answered *and* founder/legal sign it off. Nothing here is marked passed.

## Mobile v1 (organization policy packs; no account, no payments, no voice, Wren off)

The Rotary example is not a policy for other organizations. A locally selected/imported pack must
contain the organization's own reviewed sources, rules and escalation contacts; learning content is optional;
invalid or absent packs issue no verdict. Pack import must not execute code or contact a server.

| # | Flow | Data | Where it goes | Verified (evidence) | Unknown / pending | Owner | Decision needed | Gate |
|---|---|---|---|---|---|---|---|---|
| M1 | Bundled checker, local imported packs and lessons | Answers stay in memory; imported packs can contain organization-supplied text and contacts | Device only, subject to OS backups | Rotary content is bundled; its `manifest.json` has `offlineRequired: true`, `remoteFetch: false`; schema forbids remote fetch. Legacy Rotary checker evaluator is pure (`rules:start..end`). | Mobile implementation must prove no network in this path, safe local pack import, no cross-organization rules or citations, and backup behavior. | Mobile lead | None beyond test evidence | Open |
| M2 | Optional local records | Fixed labels, selections, reasons, rule-set version, check code; no free text | Device storage, opt-in | Web checker record shape (`learning/ai-for-rotarians/index.html`, record builder) has no free text; web stores only after “Remember on this device”. | Mobile storage location, OS backup inclusion (iCloud/Google backup), at-rest protection, delete-all behaviour. | Mobile lead | Exclude records from OS backup or disclose it | Open |
| M3 | Native sharing | The text the person chooses to share | OS share sheet → app the person picks | Share is person-initiated (plan T05/T06). | Exact shared text; must exclude anything not on screen. | Mobile lead | Approve the share text | Open |
| M4 | Club kit recap | Recap text with date and rule-set version only | Share sheet, person-initiated | `club-kit.json` recap names no one; validator checks placeholders. | — | Content reviewer | Content review | Open |
| M5 | Analytics | None | — | No analytics SDK is part of mobile v1 scope. | Mobile build must show no analytics/crash SDK in its dependency list. Store forms depend on this. | Mobile lead | Keep “no analytics” or redo the forms | Open |
| M6 | App/crash logs | Unknown | OS / store consoles | — | Whether crash reports from Apple/Google consoles are enabled and what they contain. | Mobile lead | Disclose or disable | Open |
| M7 | Accounts and erasure | None in v1 | — | v1 omits accounts (DECISIONS.md). Play account-deletion rules apply only if accounts are added. | — | Founders | Re-open this matrix before adding accounts | Held |
| M8 | Payments/donations | None in v1 | — | See `FUNDING-GATES.md`. Website Stripe pages unchanged. | D-U-N-S **missing**. | Founders | Held per Bob | **Held** |

## Optional Wren (off until configured and separately gated)

| # | Flow | Data | Where it goes | Verified (evidence) | Unknown / pending | Owner | Decision needed | Gate |
|---|---|---|---|---|---|---|---|---|
| W1 | Wren chat | Message + client-held history | App → Omni `/api/wren/chat` → Anthropic | `core/wren.py chat()` sends history and message via `llm.complete_claude`; server keeps no conversation; ledger gets `{kind:"wren", event:"turn", turn, suggested}` only. Daily caps and request-size limits in `core/public_routes.py`. | Anthropic retention period, training use and zero-data-retention status **for the Foundation's account**; which terms (commercial vs other) bind it; sub-processors; region. | Founders + counsel | Confirm terms/settings in the Anthropic console and contract | Open |
| W2 | Server access logs | IP, path, time | Omni host | `scripts/control_room_serve.py log_message` is a no-op (no access log in the app). Error logging separate. | Reverse proxy / host / CDN logs and their retention (not in repo). | Operator | Document host log retention | Open |
| W3 | Backups | Ledger metadata and stores | Droplet backups | Wren writes metadata only to the ledger. | Backup schedule, retention, location, encryption. | Operator | Document | Open |
| W4 | AI-generated content | Wren replies | Shown in app | Wren framed as general guidance, never approval (DECISIONS.md). | Play AI-generated-content reporting mechanism if Wren ships. | Mobile lead | In-app report path | Open |
| W5 | Missing config | — | — | Must fail closed: if Wren endpoint, key or consent copy is missing, Wren is hidden and the offline checker still works. Existing Omni Wren is Rotary-contextual and must not silently answer for an unrelated imported organization pack. | Mobile/API implementation evidence. | Mobile/API lead | Test evidence | Open |

## Website and Omni flows outside mobile v1 (context only; unchanged)

| # | Flow | Verified | Unknown / pending |
|---|---|---|---|
| S1 | Web checker analytics | Plausible aggregate event props (verdict, categories) only for settled checks; no answers or free text (checker code, `privacy.html`). | Plausible processor terms as applied to this site. |
| S2 | Voice memos (web) | `core/wren.py`: `RETENTION_DAYS = 14`; ElevenLabs transcription only when a key is configured; founder notification. Voice is **out of mobile v1**. | ElevenLabs retention/training settings for the account; notification email contents and mailbox retention. |
| S3 | Erasure (web) | `core/erasure.py`: preview/confirm, retries, documented exceptions, suppression list. | Whether suppression and backups are acceptable deletion exceptions — counsel. |
| S4 | Email | Magic-link and notification mail via Microsoft Graph (Omni). | Mailbox retention policy. |

`docs/data-flow/DATA-FLOW.md` describes an older chatbot architecture (direct/proxy Anthropic calls); treat
Omni `core/wren.py` as current for W1 and reconcile that doc separately.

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
