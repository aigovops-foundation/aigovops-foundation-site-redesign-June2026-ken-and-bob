# Release preparation checklist: accounts, rights, SDK, store forms (T12)

**Status: preparation only. Source checks are not store approval.** No credential was requested,
no account enrolment or paid enrolment started, no store form submitted, no platform attestation made.
Every store answer must describe **the actual binary submitted**, verified on that build.

Legend: ☐ open · ⏸ held (Bob's instruction) · ✖ missing (known not to exist)

## A. Developer accounts (existing Foundation organization accounts)

Bob reports both organization developer accounts **exist**; this is not independent console verification.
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
| A8 | Bundle ID / application ID | Selected for development: `org.aigovops.communityaiguide` | Selected for development: `org.aigovops.communityaiguide` | Bob chose to keep it; ☐ verify registration/ownership under the correct accounts, not another naming vote |
| A9 | Signing: Apple distribution certificate/profile; Play App Signing + upload key custody | Unverified | Unverified | ☐ keys in 1Password, never in a repo |
| A10 | Merchant agreements / banking / tax forms | No in-app payments in v1; developer fees/waivers are separate | No merchant setup for v1; the linked Google identity payments profile is distinct and may still require verification | ⏸ no profile, enrollment or banking changes authorized |
| A11 | Play personal-account testing rule (12 testers, 14 days) | n/a | Applies to **new personal** accounts; confirm it does not apply to this organization account | ☐ verify account type (A2/A3) |

## B. Name, icon and rights

| # | Item | Status |
|---|---|---|
| R1 | Trademark/name review of “Get To Yes” / “Can I Use AI at Work?”; separately review Rotary example wording | Working branding approved by Bob for development, not legal clearance or publication; ☐ counsel. No employer-approval or job-protection promise |
| R2 | Icon is original Foundation artwork, unlike the Rotary wheel or any Rotary mark | Book/next-step artwork is present in the iOS and Android asset sets; ☐ rights review and review of the final packaged assets |
| R3 | No Rotary logo, wheel, Masterbrand or club logo in the binary, screenshots or listing (`mobile-content/sources.json` → excluded) | ☐ verify on build |
| R4 | Fonts: OFL 1.1; add each family's copyright/RFN notice to the in-app licences screen | Source: the app's About screen names the OFL and shows each font's copyright/RFN notice; the full licence is bundled separately. ☐ confirm on the submitted build |
| R5 | Rotary AI guideline source and § numbering confirmed by a content reviewer | Official announcement/document route located (below); the bundle still cites a district mirror. ☐ edition/interpretation/rights review and any later source migration |
| R6 | Content licence for Foundation text (engine direction is Apache-2.0; content licence undecided) | ☐ founders |
| R7 | Rotary example views and listing references disclose independence, no Rotary International endorsement, and no approval. Custom-organization views use their own identity and disclaimers, never Rotary wording by fallback | ☐ verify on build |
| R8 | Friday FailFest adaptations | Bob reports Ken approved adapting Ken's own writing with credit/source links. Do not repeat that request. ☐ Ken's review of each adaptation and separate third-party rights; drafts are not bundled or approved for publication |

## C. SDK, API and build

| # | Item | Status |
|---|---|---|
| S1 | iOS: built with the Xcode/SDK minimum Apple requires on the submission date ([Upcoming Requirements](https://developer.apple.com/news/upcoming-requirements/)) | Since April 28, 2026: Xcode 26+ with iOS 26+ SDK. A local **unsigned** Release archive built with Xcode 26.6/iOS 26.5 SDK; ☐ confirm the signed submission binary and re-check the requirement on submission day |
| S2 | Android: target API level meets Play's requirement on the submission date ([Target API level](https://support.google.com/googleplay/android-developer/answer/11926878)) | Since August 31, 2026: new apps target API 36+. Source targets 36; ☐ check the actual release bundle and re-check the requirement on submission day |
| S3 | Third-party SDK inventory from the lockfile; any SDK that collects data changes the forms below | Source: only Capacitor App/Core/Preferences/Share and `@noble/hashes` are runtime dependencies; audit reports no runtime advisories. ☐ inspect the exact packaged SDK inventory and re-evaluate store forms |
| S4 | Apple privacy manifest (`PrivacyInfo.xcprivacy`) consistent with S3 and required-reason APIs | Source manifest declares `UserDefaults` reason `CA92.1`, no tracking or collected data; the unsigned archive contains the byte-identical app manifest and the Capacitor/Cordova framework manifests. ☐ audit all packaged SDK usage and final signed build |
| S5 | No network call in the offline path (M1) — automated test in the mobile repo | Automated source tests stub network and assert no calls; default build uses `connect-src 'none'`. ☐ independently capture device traffic and check source-link navigation |
| S6 | Wren absent or hidden unless configured; fails closed (W5) | Automated tests assert no Wren UI/chunk/route in the default build; preview remains disabled unless explicitly configured. ☐ verify on actual device; provider/governance approvals remain open |
| S7 | Build number and commit SHA recorded with every submitted binary | Most recently delivered Get To Yes packages are native `1.0 (1)` from `b2d417fd3bb9cd0a3eeed72c0eebbe666385a42e` (below), not the earlier Community AI Guide archive. New CI artifacts/report use their own exact run revision. ☐ final signed-candidate version/build, binary hashes, native identity and signer; nothing submitted |

### Source and artifact evidence — not a signed candidate

The [official Rotary announcement](https://my-cms.rotary.org/en/new-ai-guidelines-members?embed=true)
links to the [stable guideline document](https://my-cms.rotary.org/en/document/ai-guidelines-for-members-rotary-international).
A public retrieval on 2026-11-02 identified the five-page February 2026 edition,
sections 1–11; 236,880 bytes; SHA-256
`7492e3c7f4f8175f85dfa3a78d8711c06968bbda9a314995fc9c93fbbaaa538b`.
The district mirror returned 403, so byte identity with the bundled source has
not been established. No pack bytes, policy hash or engine interpretation changed
as part of this lookup. Source discovery is not endorsement or rights approval.

Delivered development artifact hashes at mobile revision `b2d417f`:

| Artifact | Status | SHA-256 |
| --- | --- | --- |
| Android debug APK | Test/debug signing only | `34a53fdaa5080a66c7182f5981d16164720fc358a39b6d0b2d39e9e487e2917f` |
| Android release AAB | Unsigned; not directly installable | `c0b3cf4e6bc82ee6f04df5cf29acb1bb2004e75985155078e84b3efd3dcc9aad` |
| iOS archive ZIP | Unsigned arm64 iPhoneOS; not an installable IPA | `6ad71a51d80f33e260b7f1af67c7f811bcd7077ab026c26d29884568714e9433` |

The app [review branch](https://github.com/aigovops-foundation/rotary-ai-guide-mobile/pull/1)
adds a fresh-build preflight, packaged config/web-asset parity and downloadable,
14-day CI test artifacts. A hash-only artifact entry does not establish signing
or source binding. Source reports do not inspect physical devices or grant release
authorization. Read-only checks found **0 valid Apple signing identities** on
both available machines; developer-team membership/roles remain unverified.

## D. Store forms (draft answers for the v1 scope; re-verify on the actual binary)

| Form | Draft answer if the binary matches v1 scope | Depends on |
|---|---|---|
| Apple App Privacy | “Data Not Collected” — only if S3 shows no collecting SDK, no analytics, no crash reporting to the developer, Wren off | M1–M6, S3 |
| Play Data safety | No data collected or shared; same conditions | M1–M6, S3 |
| Play account deletion | Not applicable: no accounts | M7 |
| Apple age rating / Play content rating (IARC) | Answer from the actual binary, including untrusted local imported content; do not guess the rating. Use Apple's updated age-rating questions | Build + founders |
| Play AI-generated content | Not applicable while Wren is off; required in-app reporting if Wren ships | W4 |
| Privacy policy URL | Required by both stores. The live page is a draft for founder/legal review and must not be published as final without sign-off | Founders + counsel |
| Support URL / contact | Foundation-owned contact | Founders |
| Apple export compliance | Review actual cryptography/platform APIs and any applicable exemption; no declaration made | Build + authorized reviewer |
| Pricing | Free, no in-app purchases | ⏸ funding gates |

## E. Listing and reviewer notes

Draft text: [`STORE-LISTING-DRAFT.md`](STORE-LISTING-DRAFT.md). Pilot: [`PILOT.md`](PILOT.md).
Funding: [`FUNDING-GATES.md`](FUNDING-GATES.md). Data: [`DATA-MAP.md`](DATA-MAP.md).
