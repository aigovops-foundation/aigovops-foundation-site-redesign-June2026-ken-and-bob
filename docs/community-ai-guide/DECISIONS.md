# Community AI Guide — decisions of record

Agreed by Ken Johnston and Bob Rapp on 1 November 2026, from the review of *Community AI Guide PRD v0.1*
(the plan doc "Community AI Guide: plan for review"). Each line says what was decided and where it lands.
A change to any of these is a new dated entry below, not an edit.

| # | Decision | Agreed | Where it lands |
|---|---|---|---|
| 1 | Name | Program and product keep their working names. The Rotary instance is **"AI guide for Rotary members, by the AiGovOps Foundation"**. One trademark review, reused for every instance. | `learning/ai-for-rotarians/` title, heading and copy (URL kept so shared links still work). Trademark review: Bob to book. Sponsoring club: to be named once a club agrees. |
| 2 | Engine licence | **Apache-2.0** | When the engine is extracted in Phase 1 (its own repo). |
| 3 | Canonical domain | **aigovops-foundation.com** for the web; **aigovops.community** for email; redirect aigovopsfoundation.org. | Pages already canonical. The .org redirect is a DNS change for Bob. |
| 4 | Rotary channel | **District governor first**, asking for acknowledgment and a listing, never endorsement of verdicts. | Bob, November plan. |
| 5 | Phase 1 cohort | Name the ten by 1 December. Schedule the tribal session only once its payment is funded. | Ken. |
| 6 | Cohort sponsor price | A new **Community Cohort** tier, priced in February from measured effort; quote "from $15,000" until then. | Ken. |
| 7 | REPLAY depth in Phase 3 | **Receipts only**; revisit after a broker conversation has used one. | Phase 3. |
| 8 | Instance maintenance | The Foundation maintains the Rotary reference; every other org names its own maintainer; drift alerts go to both. | Rotary page shows rule set v0.2, review date and maintainer. |
| 9 | Wren's role | Keep the live AI guide as **"Help with something today"**: general guidance, never a rule set; review at the Phase 1 exit. | `learning/ai-guide/` carries "General guidance, not your organization's approval." |
| 10 | Phone calls | **Park** the "Wren Calls You" spec until the Phase 2 gate. Nothing bought. | Spec doc marked parked. |
| 11 | Donations | **One platform on every page: the Foundation's Stripe links**, asked for after the value is delivered. | All three learning pages; `scripts/test-learning.js` asserts it. |
| 12 | One Tier 0 flow | Merge Wren's quick questions and *10 Questions About Your AI Policy* into a single Tier 0 that produces a starter rule set and a checker link. | Phase 1 engine work. |

## Dated entries

- **2 November 2026, legacy web Wren:** Chat and Talk require versioned, in-memory agreement; this is web-only and does not satisfy mobile, backend-attestation, legal, rollout or upstream-retention gates.
- **1 November 2026, decision 3:** no DNS change needed. aigovopsfoundation.org and www.aigovopsfoundation.org
  already answer 301 to aigovops-foundation.com with the path kept (checked over HTTPS).
- **1 November 2026, mobile product scope:** Bob requested: “make rotary just the example - fully
  filled out. But allow any org or company to use based upon their needs”. The mobile core is
  organization-neutral, with Rotary the complete, explicitly selected reference pack, not a rule
  set silently applied to other organizations. Each organization supplies and reviews its own
  sources, rules, content, identity and escalation contacts. Engineering is implementing local,
  versioned, validated packs for offline v1; hosted organization administration is a separate
  future decision. The existing Rotary website checker remains a Rotary instance. This does not
  approve any content, trademark, legal, store or payment gate.

## Rotary checker changes (PRD Appendix A), shipped with these decisions

- Verdicts use the PRD's four phrases: *Proceed with these checks · Change this, then proceed · Ask this person ·
  Don't use this workflow*. Never "Good to go". "Based on your selections; not Rotary approval." sits beside every verdict.
- The checker starts with nothing picked, and shows no verdict but "Don't" while a required answer is missing.
- "Public" means public details the club wrote. Other websites' material asks who owns it; Rotary International's
  own content needs its permission.
- Permission is asked per kind of personal detail. Children's details need each guardian's approval in writing; a
  general mention of youth programs is separate.
- Logos split three ways: make or change a logo with AI (no), upload a logo (no), add the official logo by hand
  afterward (yes, with the Brand Center rules).
- Meeting notes branch on existing notes versus live AI, a sensitive topic, agreement and objections. Agreement
  never lifts the sensitive-meeting rule; an objection is respected.
- "Something else" and "Not sure what's in it" pause with "Ask this person" and say who.
- Every verdict has one next step that resolves the task. The Thursday session sits under "Want help?", in the
  viewer's own time.
- A copyable self-check record (selections, verdict, rule-set version; never free text) and a privacy-safe
  "Rotary check" count (verdict and categories only).

The ten acceptance tests in PRD Appendix A.2 run on every change: `node scripts/test-learning.js`.
Before the pilot, someone who knows Rotary's guidance reviews the expected outcomes, and ambiguities go to the
Rotary Support Center before they are encoded.
