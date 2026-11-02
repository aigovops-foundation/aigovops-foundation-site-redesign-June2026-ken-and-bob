# Draft store listing and reviewer notes (English)

> **DRAFT for the eventual actual binary. Not submitted. Not approved.** Every sentence must be
> re-checked against the exact build submitted (record its version, build number and commit SHA).
> If the build differs — Wren on, analytics added, any account or payment — rewrite this first.
> The generic name, pack-import feature, privacy and exact wording are pending verification on the
> actual build. Do not publish this draft or claim an organization pack has been approved by us.

## Listing

**Name (≤30):** Community AI Guide
**Subtitle (Apple, ≤30):** Check tasks, choose next steps
**Short description (Play, ≤80):** An offline guide for checking AI tasks against your organization's policies.
**Developer / seller:** must be the exact legal entity on the account (A3, unverified).

**Description:**

Use your organization's own reviewed policy pack to check an AI task. Answer a few plain questions
and get one clear next step: proceed with checks, change something first, ask someone, or don't use
that workflow. Without a selected, valid pack, the app does not issue a policy verdict.

- Works offline. No account, no sign-in.
- Import a versioned policy pack on this device; organizations may also supply their own learning
  content (only after the build proves each supported import works).
- Explore the Rotary example pack: six task-led lessons and a 30-minute club session kit.
- Optionally save a check on this device. Review OS backup settings before saying whether
  locally saved data might leave it in an iCloud or Google backup.

The AiGovOps Foundation makes the app, not the policies of an organization that supplies a pack.
The Rotary example paraphrases its published AI guidelines but is not operated or endorsed by Rotary
International; an example result is not Rotary approval. Escalate to the contact named by the
selected organization when the result calls for it.

**Keywords (Apple, draft):** AI guidelines, organization, policy, privacy, education
**Category:** Education (primary) · Productivity (secondary) — founders to confirm.
**Price:** Free. No in-app purchases, no ads, no donations in the app (`FUNDING-GATES.md`).

## Screenshot plan (capture from the actual build; fictional details only)

1. Pack selection: Rotary example and a clearly separate organization-pack import.
2. Task door: “What are you using AI for?”
3. A question screen with nothing preselected.
4. A “Change this, then proceed” result with its one next step.
5. A lesson (public newsletter) with its safe alternative.
6. Club session kit recap.
No Rotary marks, real names, real photos or real club data in any screenshot.

## Reviewer notes (App Review / Play review)

- No login is needed; every feature is available offline without an account.
- Data collection and OS backup behavior must be verified on the built app; selected local records
  can be deleted in its privacy center. Do not claim no data collection until SDK/API review passes.
- No payments, purchases or donations in this version.
- [Only if Wren ships] Wren is an optional AI helper sending typed messages to our server and
  Anthropic; it is off by default, requires explicit AI-sharing consent for every provider-sharing
  request, makes no provider call without it, and has a report button.
- The app is an independent educational guide for organization-supplied rules. Rotary is only an
  example; it does not claim Rotary International approval and includes no Rotary logos.
- Contact for review: Foundation review contact (to be named by founders).
