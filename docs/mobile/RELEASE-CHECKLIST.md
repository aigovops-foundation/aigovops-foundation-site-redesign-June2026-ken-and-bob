# Release preparation checklist: accounts, rights, SDK, store forms (T12)

**Status: preparation only. Source checks are not store approval.** No credential was requested,
no account enrolment or paid enrolment started, no store form submitted, no platform attestation made.
Every store answer must describe **the actual binary submitted**, verified on that build.

Legend: ☐ open · ⏸ held (Bob's instruction) · ✖ missing (known not to exist)

## A. Developer accounts (existing Foundation organization accounts)

Bob confirmed both organization developer accounts **exist**. Existence is the only verified fact.
Read-only browser checks by the parent opened Apple at `/login` and Google at `/console/signup`
in the current profile; that proves neither presence nor absence.

| # | Item | Apple | Google Play | Status |
|---|---|---|---|---|
| A1 | Account exists | Yes (Bob) | Yes (Bob) | Stated, not inspected |
| A2 | Organization verification complete | Unverified | Unverified | ☐ |
| A3 | Exact legal entity name on the account | Unverified | Unverified | ☐ must match the listing's seller/developer name |
| A4 | Team ID / Developer account ID | Unverified | Unverified | ☐ |
| A5 | D-U-N-S number | **Missing** | **Missing** (if Play requires it for the organization) | ✖ ⏸ — Bob: no D-U-N-S; anything that depends on it is on hold |
| A6 | Who holds Admin / Account Holder; least-privilege roles for others | Unverified | Unverified | ☐ |
| A7 | App record registered | Unverified | Unverified | ☐ |
| A8 | Bundle ID / application ID | Proposed only: `org.aigovops.communityaiguide` | Proposed only: `org.aigovops.communityaiguide` | ☐ decide; irreversible once published |
| A9 | Signing: Apple distribution certificate/profile; Play App Signing + upload key custody | Unverified | Unverified | ☐ keys in 1Password, never in a repo |
| A10 | Paid agreements / banking / tax forms | Not needed for a free, no-payment v1 | Not needed for a free, no-payment v1 | ⏸ |
| A11 | Play personal-account testing rule (12 testers, 14 days) | n/a | Applies to **new personal** accounts; confirm it does not apply to this organization account | ☐ verify account type (A2/A3) |

## B. Name, icon and rights

| # | Item | Status |
|---|---|---|
| R1 | Trademark review of the generic working name “Community AI Guide”; separately review Rotary example wording, without implying it owns or endorses the app | ☐ counsel |
| R2 | Icon is original Foundation artwork, unlike the Rotary wheel or any Rotary mark | Book/next-step artwork is present in the iOS and Android asset sets; ☐ rights review and review of the final packaged assets |
| R3 | No Rotary logo, wheel, Masterbrand or club logo in the binary, screenshots or listing (`mobile-content/sources.json` → excluded) | ☐ verify on build |
| R4 | Fonts: OFL 1.1; add each family's copyright/RFN notice to the in-app licences screen | Source: the app's About screen names the OFL and shows each font's copyright/RFN notice; the full licence is bundled separately. ☐ confirm on the submitted build |
| R5 | Rotary AI guideline source: canonical URL and § numbering confirmed by a reviewer | ☐ unresolved (see `sources.json`) |
| R6 | Content licence for Foundation text (engine direction is Apache-2.0; content licence undecided) | ☐ founders |
| R7 | Rotary example views and listing references disclose independence, no Rotary International endorsement, and no approval. Custom-organization views use their own identity and disclaimers, never Rotary wording by fallback | ☐ verify on build |

## C. SDK, API and build

| # | Item | Status |
|---|---|---|
| S1 | iOS: built with the Xcode/SDK minimum Apple requires on the submission date ([Upcoming Requirements](https://developer.apple.com/news/upcoming-requirements/)) | Since April 28, 2026: Xcode 26+ with iOS 26+ SDK. A local **unsigned** Release archive built with Xcode 26.6/iOS 26.5 SDK; ☐ confirm the signed submission binary and re-check the requirement on submission day |
| S2 | Android: target API level meets Play's requirement on the submission date ([Target API level](https://support.google.com/googleplay/android-developer/answer/11926878)) | Since August 31, 2026: new apps target API 36+. Source targets 36; ☐ check the actual release bundle and re-check the requirement on submission day |
| S3 | Third-party SDK inventory from the lockfile; any SDK that collects data changes the forms below | Source: only Capacitor App/Core/Preferences/Share and `@noble/hashes` are runtime dependencies; audit reports no runtime advisories. ☐ inspect the exact packaged SDK inventory and re-evaluate store forms |
| S4 | Apple privacy manifest (`PrivacyInfo.xcprivacy`) consistent with S3 and required-reason APIs | Source manifest declares `UserDefaults` reason `CA92.1`, no tracking or collected data; the unsigned archive contains the byte-identical app manifest and the Capacitor/Cordova framework manifests. ☐ audit all packaged SDK usage and final signed build |
| S5 | No network call in the offline path (M1) — automated test in the mobile repo | Automated source tests stub network and assert no calls; default build uses `connect-src 'none'`. ☐ independently capture device traffic and check source-link navigation |
| S6 | Wren absent or hidden unless configured; fails closed (W5) | Automated tests assert no Wren UI/chunk/route in the default build; preview remains disabled unless explicitly configured. ☐ verify on actual device; provider/governance approvals remain open |
| S7 | Build number and commit SHA recorded with every submitted binary | The unsigned iOS archive is version `1.0 (1)` from mobile source commit `263ee7a81081186bd1d38a3cbfc8e35a151814e6`; its app privacy manifest and engine bundle match source exactly. It is **not** a signed or submitted build. ☐ record the final Android/iOS artifact hashes, version/build and exact commit before any submission |

## D. Store forms (draft answers for the v1 scope; re-verify on the actual binary)

| Form | Draft answer if the binary matches v1 scope | Depends on |
|---|---|---|
| Apple App Privacy | “Data Not Collected” — only if S3 shows no collecting SDK, no analytics, no crash reporting to the developer, Wren off | M1–M6, S3 |
| Play Data safety | No data collected or shared; same conditions | M1–M6, S3 |
| Play account deletion | Not applicable: no accounts | M7 |
| Apple age rating / Play content rating (IARC) | Questionnaire answered from the build; expected low rating, no user-generated content | Build |
| Play AI-generated content | Not applicable while Wren is off; required in-app reporting if Wren ships | W4 |
| Privacy policy URL | Required by both stores. The live page is a draft for founder/legal review and must not be published as final without sign-off | Founders + counsel |
| Support URL / contact | Foundation-owned contact | Founders |
| Apple export compliance | Expected: standard HTTPS only, or none in v1 | Build |
| Pricing | Free, no in-app purchases | ⏸ funding gates |

## E. Listing and reviewer notes

Draft text: [`STORE-LISTING-DRAFT.md`](STORE-LISTING-DRAFT.md). Pilot: [`PILOT.md`](PILOT.md).
Funding: [`FUNDING-GATES.md`](FUNDING-GATES.md). Data: [`DATA-MAP.md`](DATA-MAP.md).
