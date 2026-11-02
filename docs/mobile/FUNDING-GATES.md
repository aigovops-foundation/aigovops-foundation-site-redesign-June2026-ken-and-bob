# Funding and account decision gates (T15)

**Bob, 2026-11-02:** “hold off on the payment portion as dont have duns number. but do other stuff”.

| Gate | Status | Notes |
|---|---|---|
| F0 Existing website donation/Stripe pages | **Unchanged** | Not touched by mobile work. |
| F1 Mobile v1 is free with no payment, donation, purchase, tip or paid feature | Authorized scope | Store pricing: free; no IAP products created. |
| F2 Any in-app donation or donation link | ⏸ **HELD** | Apple: only approved nonprofits may collect in-app, otherwise donations go outside the app via Safari or SMS per the App Review Guidelines' fundraising rules. Play: tax-exempt/nonprofit treatment and the payments policy must be evaluated first. Requires counsel. |
| F3 Paid features presented as donations | Not allowed | A paid digital feature is a purchase, never a donation. |
| F4 Paid developer enrolment, organization verification steps needing D-U-N-S | ⏸ **HELD** | D-U-N-S is **missing** (not merely unverified). No enrolment, payment or credential request started. |
| F5 Paid agreements, banking and tax forms in App Store Connect / Play payments profile | ⏸ **HELD** | Not needed for a free v1. |
| F6 Accounts, calls or voice in the app | Out of v1 | Re-open `DATA-MAP.md` first. |

**To lift F2/F4:** Bob obtains a D-U-N-S number for the Foundation's legal entity; founders confirm the
legal entity and nonprofit status; counsel reviews Apple's nonprofit programme and Play's
tax-exempt treatment; then a separate scoped plan.
