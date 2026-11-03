# docs/mobile — release, privacy and pilot preparation

For **Get To Yes** / **Can I Use AI at Work?** (approved development branding, not name clearance), an independent, offline-first guide for any organization
to use with its own versioned, locally installed policy and content pack. The Rotary pack is the
fully populated example (six lessons and club kit); its rules must never apply to a different
organization by default. Without a selected, valid pack, there can be no policy verdict. Mobile
v1 uses no account, payments or voice; Wren is off until separately configured and gated. Rotary
example content lives in [`mobile-content/`](../../mobile-content/README.md).

An organization must provide and review its own rules, source references, task questions and
escalation contacts; its own reviewed learning content is optional. V1 pack import is on-device
and offline; an online multi-tenant
admin service is not part of this release. The shared engine and mobile app must prove that an
independently configured organization receives only its own results and citations.

| Doc | Plan task | Covers |
|---|---|---|
| [`DATA-MAP.md`](DATA-MAP.md) | T02 | Data map and approval matrix: verified source behaviour vs processor unknowns, deletion evidence, blank sign-off |
| [`RELEASE-CHECKLIST.md`](RELEASE-CHECKLIST.md) | T12 | Existing org accounts (unverified readiness), D-U-N-S missing, rights, SDK/API, store forms |
| [`STORE-LISTING-DRAFT.md`](STORE-LISTING-DRAFT.md) | T12/T13 | Draft English listing, screenshot plan, reviewer notes for the eventual actual binary |
| [`PILOT.md`](PILOT.md) | T13 | Proposed 10-person usability pilot, script, measures, feedback template |
| [`FUNDING-GATES.md`](FUNDING-GATES.md) | T15 | Payments/donations/D-U-N-S on hold; website donations unchanged |
| `../../mobile-content/` | T07 | Six cases, club kit and recap, sources/rights inventory, schemas, validator |

Nothing in this folder is legal approval, a privacy policy, a platform attestation or a store submission.
The live `privacy.html` keeps its draft warning.

## Pending external facts (cannot be produced by engineering)

1. Founder and counsel sign-off on `DATA-MAP.md` and on a final privacy policy.
2. Anthropic retention, training use and zero-data-retention status for the Foundation's account, and
   which terms bind it (only if Wren ships).
3. ElevenLabs settings (web voice only; out of mobile v1). Plausible terms as applied (web only).
4. Host, proxy and backup log retention for the Omni server.
5. Apple and Google organization accounts: verification status, exact legal entity, Team/Developer IDs,
   roles, app records, bundle/application ID, signing key custody. Both accounts exist (Bob); nothing
   else verified.
6. **D-U-N-S number: missing.** Payments, donations, paid enrolment and D-U-N-S-dependent onboarding
   are on hold.
7. Whether the Play personal-account 12-tester/14-day rule applies (expected not, for an organization
   account; verify the account type).
8. Trademark review of Get To Yes and separately of Rotary example wording; original
   icon; content licence decision.
9. Content-review confirmation of Rotary's February 2026 edition/sections and
   interpretations. Official announcement/document links are now located in
   `RELEASE-CHECKLIST.md`; bundled district-mirror parity and any source migration
   remain unverified. Do not change the pack hash as a documentation shortcut.
10. Content reviewer for the six cases and four open ambiguities; district youth-protection input.
11. Volunteer availability, coordinator and consent form for the pilot.
12. Store review outcome for the actual binary.
13. Physical-device verification of offline import, Rotary parity and non-Rotary isolation;
    versioned pack schemas and source-level tests are present on the review branches, but are
    not a substitute for real iOS/Android and independent organization-content review.
