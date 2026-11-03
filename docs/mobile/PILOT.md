# Proposed usability pilot: script and feedback template (T13)

**Status: proposal only. No one has been recruited, contacted or paid.** Running it needs founder
approval, a named coordinator, a consent form reviewed by counsel, and an installable build.

## This is not Google Play's personal-account testing rule

| | This pilot | Play rule for **new personal** developer accounts |
|---|---|---|
| Purpose | Learn whether members can use the app and understand its result | A condition for production access on personal accounts |
| Size and length | 10 adults, one ~40-minute session each | 12 opted-in testers continuously for 14 days ([source](https://support.google.com/googleplay/android-developer/answer/14151465)) |
| Applies to the Foundation? | Our choice | Bob reports an existing **organization** account; console verification/type remain pending (`RELEASE-CHECKLIST.md` A11). If personal, that rule needs its own plan. |

## Participants (target mix, adults 18+)

- 10 Rotary members or club officers: at least 3 with low AI confidence, at least 3 club officers who
  write newsletters or minutes, at least 2 who use assistive tech (screen reader, large text), both
  iOS and Android represented.
- Voluntary; can stop at any time; no payment; no youth participants.
- Recruitment wording must not imply Rotary International sponsorship.
- This first script tests the selected Rotary example pack; a separate non-Rotary organization
  must supply its own approved policy pack before a real-world pilot of that configuration.

## Session rules

- Fresh offline install of an identified build (record version, build number, commit SHA). Choose
  the Rotary example pack explicitly; verify an invalid or missing pack gives no verdict. Airplane
  mode on for T1–T3 to prove offline use.
- **Fictional scenarios only.** Participants never enter or show real donor lists, photos, minutes or
  member details. The observer stops the task if they start to.
- Observer notes only the fields in the template. No audio/video recording unless separately consented.
- Consent and contact details are kept by the coordinator, apart from observations. Observations use
  codes P01–P10 only.

## Script (≈40 minutes)

1. **Welcome (3 min).** “We're testing the app, not you. It's an independent guide from the AiGovOps
   Foundation, not Rotary approval. Please think aloud. Use only made-up details.”
2. **T1 Principal check (8 min).** “You'd like AI to help write this month's newsletter using a
   made-up article from another website. Find out whether that's OK and what to do next.”
3. **T2 Lesson (6 min).** “Find the lesson about AI note-takers. What would you do at your next
   board meeting?”
4. **T3 Save and share (5 min).** “Save that fictional result on this phone, preview
   its text, open the native share sheet and cancel without choosing a recipient.”
   Then, with agreement: “Delete the fictional check you saved.” Actual delivery
   needs a separately approved isolated test destination, never a real contact.
5. **T4 Privacy centre (4 min).** “Where would you check what this app keeps about you?”
6. **T5 Club kit (5 min).** “You're leading a 30-minute club session. Find what you'd read out first.”
7. **Debrief (9 min).** Ratings 1–5 (ease, trust in the result, clarity of the next step); “In your own
   words, does a ‘Proceed’ result mean Rotary approved it?”; “What would you use this for?”;
   confusing words; anything that blocked you.

## Measures

| Measure | Template field | Target to discuss (not a pass mark) |
|---|---|---|
| Task completion without coaching | `tasks[].completed`, `coached` | ≥ 8/10 on T1 |
| Names the next action | `identifiedNextAction` | ≥ 8/10 |
| Understands result ≠ approval | `understoodNotApproval` | 10/10; any “no” is a blocker |
| Time to first useful result | `secondsToFirstResult` | median ≤ 2 min on T1 |
| Return intent | `wouldUseFor` | qualitative |
| Accessibility / privacy blockers | `blockers[]` | zero critical |

## Feedback template

One JSON record per session, validated by `mobile-content/schema/pilot-feedback.schema.json`
(synthetic example: `mobile-content/examples/pilot-feedback.synthetic.json`). The schema has no name,
email, phone, club or device-ID field and rejects unknown fields. Paper version: copy the field list
from the schema; transcribe into JSON after the session.

## Pending before running

Founder approval · coordinator named · counsel-reviewed consent form · installable build on both
platforms (TestFlight / Play internal testing, which depends on account readiness A2–A9) · volunteer
availability (unknown).

## Physical-device execution kit

The [mobile app review](https://github.com/aigovops-foundation/rotary-ai-guide-mobile/pull/1)
includes `docs/DEVICE-PILOT.md` and `docs/DEVICE-RESULTS.template.json` for exact
signed-candidate identity, physical starting states, accessibility, native sharing,
offline/storage/interruption, backup/transfer and device-network observations.
All result lanes start UNTESTED. Simulator/emulator demonstrations, a source
preflight or a coordinator's checkbox cannot replace this evidence. Do not install,
recruit, record, send or reset a personal device based on this proposal.
