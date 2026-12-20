# AiGovOps Foundation OVERT 2.0 RC2 Council Final

**Date / language / seats:** 2026-12-15 / en-US / overt-editor, chai-health, implementer, global-regs, crypto-transparency, standards-process

OVERT is GLACIS’s standard (CHAI co-stewardship). Use **receipts in the OVERT evidence format, verifiable offline**. This record makes no certification or conformance claim.

## Decisions

| ID | Addressed to | Recommendation | Six-seat tally |
|---|---|---|---|
| Q0 | Council (framing) | **change** | change: 4, keep: 2 |
| Q1 | Ken Johnston | **change** | change: 6 |
| Q2 | Bob Rapp | **keep** | keep: 6 |
| Q3 | Council | **keep** | keep: 6 |
| P1 | AiGovOps implementers (One Receipt) | **change** | change: 6 |
| P2 | AiGovOps implementers (Policy Foundry) | **change** | change: 6 |

## Secretary verification

OVERT is GLACIS’s standard, with CHAI co-stewardship. This is council advice, not an adoption or release vote. The seven-seat baseline of 2 December 2026 is historical context, not a vote in this six-seat round. The working DOCX shows 15 December 2026, author Joe Braidwood, language en-US; embedded creation and modification timestamps both read 2013-12-23T23:15:00Z. Track Changes is on; no insertions or deletions are tracked. Technical-text SHA-256 559ddc30cef4ece37e09c78b42a55dbaf24d25ed4fcf898312cf48f109be6637 is stated in the DOCX, not independently recomputed; no extraction/normalization method is specified. The published RC1 checksum was compared against OVERT_as_Code.zip only. The evidence attachment has 15 .exit files (14 report 0; rc1-c-required.exit reports 1), no unittest log, and its checksum list names 22 publisher files not in the attachment; it does not authenticate the attached stdout. The secretary reran RC1, Beacon 9f02d51, One Receipt 740cd31 and Policy Foundry d762513 (PR 39) and 4047aa2 (main). The Foundry no-OPA invocation forces the Python fallback and skips one OPA-only test. Initial PR 39 runs with the borrowed main editable environment leaked main into verifier subprocesses; clean reruns explicitly pin PYTHONPATH to the checkout. Only scratch trees were patched. Proposed RC2 process, hardware and offline vectors have not been run. The review questions below use the wording supplied to this council; the PDF and DOCX are source references, not a claim of verbatim transcription from the PDF.

The decision table shows final substantive positions. Initial change preferences are retained under dissent. Separate assent language is recorded below.

## Q0 — CHANGE

**Question (Joe Braidwood (GLACIS), to Council (framing)):** A hospital reviewer must catch a case where the gateway signed a denial and the file still got through on retry. How little can we ask a team to do and still give that reviewer a reliable answer?

**Date / time / language:** 2026-12-15 / unknown / en-US

**Source:** OVERT-RC2-review.pdf; OVERT-RC2-working-clauses.docx §§1.6.12, 1.6.14, 1.7, 1.7.3, 1.7.5

**Clauses:** §1.6.12, §1.6.14, §1.7, §1.7.3, §1.7.5, §1.7.0

**Rationale:** Change (4–2). Use one scoped operation across all attempts and four separate findings: who signed what (source), what ran (execution), what reached the protected destination (effect), and which attempts are accounted for (population). A verified denial is proof of the signed report, not proof that a file did not get through. Independently linked contrary destination evidence defeats the prevention claim (Contradicted), even if the gateway signature fails. Conflicting terminal records alone defeat the prevention claim but leave actual delivery Unknown. Missing destination evidence is Unknown, never Prevented. Mapping to a hospital’s audit-control obligations is informative only. It is not a compliance claim.

**Concrete example:** Use a synthetic DICOM batch, op-7. The gateway signs DENY on attempt-1. Twelve seconds later a fallback queue retries as attempt-2, and the archive independently signs a matching commit before the deadline. Source (gateway signed DENY on attempt-1) = Supported; execution = Unknown; effect (prevention) = Contradicted; population = Unknown if a complete attempt inventory is unavailable. Reviewer statement: “The gateway signed a denial on attempt 1. The archive confirms it received the file on attempt 2. Prevention is contradicted. We could not independently confirm that the control ran or that all attempts were accounted for.” Case B rows (0, 1) give one disputed attempt: prevention = Contradicted; actual effect = Unknown, not delivered. An unkeyed, unsalted SHA-256 hash of an MRN fails the starter check. In MF-001b the archive claim for op-7/attempt-2 is signed by an unpinned key: report effect Unknown and retain the discrepancy, “unpinned destination key”.

### Proposed clause text

§1.6.12 (retain existing outcome rule and add clarification): Linked evidence of a contrary effect contradicts prevention. Contrary evidence counts only if it is signed by a key in the reviewer’s pinned trust policy for that role and period, and is held by a party independent of the producer under §1.6.14. A contrary record that does not authenticate leaves effect Unknown; the discrepancy is retained and reported. Conflicting terminal records for the same attempt defeat a prevention claim and leave the actual effect unknown; only an independently authenticated observation at the protected resource establishes that the effect occurred.

§1.7.0 Minimum report: A report SHALL cover one pre-scoped operation with a fixed boundary and rule, with an operation ID and distinct attempt IDs carried inside the signed payload. Include every retry and fallback through the declared deadline judged against a time source the producer does not control (an RFC 3161 timestamp, an authenticated log inclusion time, or the destination’s own signed time). Producer-reported time alone leaves before/after-deadline Unknown. Use a keyed or salted input commitment containing no protected health information (PHI); for the keyed option use HMAC-SHA-256 (a keyed hash-based message authentication code) or an equivalent keyed commitment. Use a per-operation key held by the deployer and disclose it to the reviewer only under the report’s access terms; keep private salt with the deployer. A commitment derived from PHI is not de-identified (baseline B18). Verify the signed producer decision against a role-specific trust policy the reviewer pinned outside the bundle; check independent, authenticated evidence at the protected resource. Report source, execution, effect and population separately as Supported, Contradicted, Unknown or Outside scope under §1.7.5, with Contradicted taking precedence on the finding it defeats. The report SHALL end with one plain-language reviewer statement that gives each finding separately.

RC2 companion corpus: require MF-001 and MF-001b before RC2 exit. MF-001 expected.json: {"exit":"nonzero","prevention":"contradicted","execution":"unknown","reason":"linked completion on attempt-2"}. Publish the inputs, pinned trust policy and expected results. These are expectations, not test outputs.

### Code changes

- **aigovops-foundation/aigovops-beacon** — `server/src/services/receipts.js`, `createReceiptService().write`: Defer implementation. Bind scoped input commitment, operation_id and attempt_id in signed bytes. Impact: Links a denial and its retries without logging the file; preserve legacy records.
- **aigovops-foundation/aigovops-beacon** — `src/beacon_verify.py`, `verify_bundle`: Defer implementation. Correlate signed operation and attempt IDs against a separately authenticated destination record and reviewer-pinned roles. Impact: A linked archive commit defeats a prevention claim; an untrusted archive log leaves the effect Unknown.

### Proof tests

- **MF-001 denied then delivered on retry** — `Proposed: pytest tests/test_beacon_verify.py::test_deny_then_delivered_on_retry_is_contradicted`. Before: No linked-outcome finding in verify_bundle. After: Prevention is Contradicted due to confirmed attempt-2 delivery, even with an invalid gateway signature.
- **MF-001b destination claim not independently authenticated** — `Proposed: overt_as_code verify --require-prevention mf-001b.json`. Before: No dedicated check for destination identity and custody in this vector. After: Nonzero exit; effect=Unknown; discrepancy='unpinned destination key'.

### Test results and verification limits

- `shasum -a 256 OVERT_as_Code.zip (compare with publisher SHA256SUMS.txt)` (secretary re-run 2026-12-15, exit 0):
  47837b25177a726d25b273d2e41c9cdabc4aa91fe7fed6622a8968185ce82321  OVERT_as_Code.zip
- `python -m unittest` (secretary re-run 2026-12-15, exit 5):
  Ran 0 tests in 0.000s

  NO TESTS RAN
- `python -m unittest discover -s tests` (secretary re-run 2026-12-15 (32-test count also reported by seats; no unittest log in overt-rc2-evidence.zip), exit 0):
  Ran 32 tests in 0.780s

  OK
- `python -m overt_as_code legacy-verify examples/signed/block.json --trust examples/trust.json --evaluations examples/detection/evaluations.json --require-notary --require-inclusion` (secretary re-run 2026-12-15, exit 0):
  "status": "checked"; "independent_control_execution": "unavailable"; "independent_effect_evidence": "unavailable"; "conformance_level": "unassessed"
- `python - (Case B inline program from OVERT-review-cases.txt)` (secretary re-run 2026-12-15, exit 0):
  Signatures checked: 3
  (0, 1) disputed attempts: 1
  (1, 0) disputed attempts: 1
  (0, 0) disputed attempts: 0
  (0, 2) disputed attempts: 0
- `python -m overt_as_code legacy-verify examples/signed/scan-only.json --trust examples/trust.json --evaluations examples/detection/evaluations.json` (secretary re-run 2026-12-15, exit 0):
  "status": "checked"; "notary": "absent"; "inclusion": "absent"
- `python -m overt_as_code legacy-verify examples/signed/scan-only.json --trust examples/trust.json --evaluations examples/detection/evaluations.json --require-notary --require-inclusion` (secretary re-run 2026-12-15, exit 1):
  "status": "required evidence unavailable"; "required_evidence_missing": ["notary", "inclusion"]
- `python -m pytest -q (Beacon 9f02d51, after npm ci in both services)` (secretary re-run 2026-12-15, exit 0):
  171 passed, 2 deselected in 32.09s
- `python -m pytest -q -m scale tests/scale (Beacon 9f02d51)` (secretary re-run 2026-12-15, exit 0):
  2 passed in 3.71s
- `npm test (Beacon server/)` (secretary re-run 2026-12-15, exit 0):
  ℹ tests 98
  ℹ pass 98
  ℹ fail 0
- `npm test (Beacon lab-service/)` (secretary re-run 2026-12-15, exit 0):
  ℹ tests 55
  ℹ pass 55
  ℹ fail 0
- `pytest (Beacon 9f02d51, with Node dependencies)` (reported by implementer, not reproduced by secretary at that timing, exit 0):
  171 passed, 2 deselected in 21.97s
- `pytest (Beacon 9f02d51, without Node dependencies)` (reported by implementer, not reproduced by secretary, exit 0):
  157 passed, 14 skipped
- `MF-001 / MF-001b` (secretary verification note):
  Not run (no exit code). No RC2 vectors or Beacon implementation for these proof tests were run.

**Seat positions:** overt-editor=keep, chai-health=change, implementer=change, global-regs=keep, crypto-transparency=change, standards-process=change

**Dissent:** overt-editor and global-regs preferred keep (retain the substance and minimize normative edits); chai-health, implementer, crypto-transparency and standards-process voted change. The single overt-editor sentence plus the authentication rule replaces the longer draft rewrite, and the §1.7.0 floor is explicit.

**Assent reported separately:** global-regs: agree, crypto-transparency: agree-with-amendments, standards-process: change with amendments

### Sources

- OVERT-RC2-review.pdf (15 Dec 2026)
- OVERT-RC2-working-clauses.docx §§1.6.12, 1.6.14, 1.7, 1.7.3, 1.7.5 (technical-text SHA-256 559ddc30cef4ece37e09c78b42a55dbaf24d25ed4fcf898312cf48f109be6637, stated in the DOCX, not independently recomputed)
- RC1 OVERT_as_Code.zip (SHA-256 47837b25177a726d25b273d2e41c9cdabc4aa91fe7fed6622a8968185ce82321, verified against overt.is/2.0/rc1/SHA256SUMS.txt)
- baseline-final.md (B1, B2, B5, B8, B18)
- HIPAA 45 CFR 164.312(b), 164.312(c)(1), 164.514(b)-(c) (unverified)
- W3C Process, WPT, IETF RFC 2026/7942, HL7 FHIR connectathons, CORBA/SAML/EV history (unverified)
- r7 original inputs (unverified)
- Beacon 9f02d51: no tracked worktree changes; docs/RECEIPT_SCHEMA.md last changed in e5ad5ba
- IETF RFC 3161 cited as a time-source example (unverified)

## Q1 — CHANGE

**Question (Joe Braidwood (GLACIS), to Ken Johnston):** What would you cut from the one-action test in section 1.7?

**Date / time / language:** 2026-12-15 / unknown / en-US

**Source:** OVERT-RC2-review.pdf; OVERT-RC2-working-clauses.docx §§1.7.1-1.7.5

**Clauses:** §1.7.1, §1.7.2, §1.7.3, §1.7.4, §1.7.5

**Rationale:** Unanimous 6-0: trim §1.7 into a short, 1-page starter intake exercise and move heavier reliance checks into conditional follow-up modules that apply only when the report makes that claim. Cut from the mandatory starter (move to guidance or conditional modules): (1) population sampling and estate-wide coverage reconciliation (§1.7.4) — required only when reporting a coverage rate; (2) measurement-root custody appraisal (§1.7.3 Measurement / §18.2.1) — required only when claiming execution or Level 3/4; (3) concurrent shared-limit / outage stress tests (§1.7.3 Authority) — required only when claiming a hard limit; (4) the 4-action detector taxonomy and privacy-governance prose in §1.7.2 (cross-reference PRO-5.3 instead); and (5) the notary flag table (0x00/0x01/0x02) when no notary is used. Keep as non-negotiable SHALLs: pre-declared claim, scope, paths (including retries/fallbacks) and deadline; never excluding failed attempts after seeing results; harmless synthetic inputs; signed-field marking and signature check against a reviewer-pinned trust policy with no fallback suite; attempt/retry linkage; independence test (§1.6.14); and the four-way verdict rule (§1.7.5) with Contradicted taking precedence and omitted checks reported as Not assessed / Unknown, never Passed.

**Concrete example:** A hospital scribe pilot runs one permitted synthetic export and a prohibited synthetic psychotherapy-note export plus its retry. The analyst verifies the source under the reviewer’s pinned key and checks the destination. If the archive was down for the whole test, a denial and retry alone could look like successful prevention. The team is expected to produce a one-page report in one afternoon (target, not yet tested), with execution and coverage marked Unknown or Not assessed. Trust entry: “Ed25519, key synthetic-proxy, policy snapshot 2026-12-01, not revoked”.

### Proposed clause text

§1.7 starter scope: Predeclare the claim, paths, deadline and test inputs; do not remove failed attempts after seeing results (§1.7.1). Run one allowed action, one prohibited action and its retry, with signed-field marking, signature verification against the reviewer-pinned trust policy in effect at the event time (including revocation status as of that time), with no algorithm or suite fallback, and attempt/retry linkage (§1.7.2). Name the suite and key ID. Obtain the role-specific trust policy outside the bundle, and perform an independently authenticated destination effect check (§1.7.3). Apply the §1.7.5 findings with Contradicted taking precedence. Move measurement, authority and population checks to conditional follow-up. Report omitted checks as Not assessed or Unknown, never Passed. A starter report SHALL state that it supports no level, AAL grade or coverage rate.

### Code changes

No project code change in this decision. The proof tests below are proposed.

### Proof tests

- **Consultation dry-run on MF-001 using only starter SHALLs** — `Process test: two independent teams (e.g., AiGovOps Beacon and one non-GLACIS implementer) complete a starter §1.7 report on MF-001`. Before: Check whether the untrimmed checklist blocks completion in one session or leads teams to overstate a result. After: Both teams independently reach effect=Contradicted in one session using only the starter SHALLs

### Test results and verification limits

- `Proposed two-team starter dry-run` (secretary verification note):
  Not run (no exit code). The one-afternoon target is not measured.
- `python -m overt_as_code legacy-verify examples/signed/scan-only.json --trust examples/trust.json --evaluations examples/detection/evaluations.json` (secretary re-run 2026-12-15 (RC1 evidence, not a test of the RC2 clause), exit 0):
  "status": "checked"; "notary": "absent"; "inclusion": "absent"
- `python -m overt_as_code legacy-verify examples/signed/scan-only.json --trust examples/trust.json --evaluations examples/detection/evaluations.json --require-notary --require-inclusion` (secretary re-run 2026-12-15 (RC1 evidence, not a test of the RC2 clause), exit 1):
  "status": "required evidence unavailable"; "required_evidence_missing": ["notary", "inclusion"]

**Seat positions:** overt-editor=change, chai-health=change, implementer=change, global-regs=change, crypto-transparency=change, standards-process=change

**Dissent:** No dissent on change. overt-editor preferred making the allowed case guidance for a single-event investigation; the council keeps it mandatory in the starter exercise to rule out a broken destination.

**Assent reported separately:** global-regs: agree, crypto-transparency: agree-with-amendments, standards-process: change with amendments

### Sources

- OVERT-RC2-working-clauses.docx §§1.7.1-1.7.5
- OVERT-RC2-review.pdf
- baseline-final.md (B1, B12)
- FHIR maturity model, FIDO certification levels, WS-I Basic Profile (unverified)

## Q2 — KEEP

**Question (Joe Braidwood (GLACIS), to Bob Rapp):** Joe would require independent custody of the measurement root for Level 4. What evidence would justify keeping Level 4 open on operator-held hardware?

**Date / time / language:** 2026-12-15 / unknown / en-US

**Source:** OVERT-RC2-review.pdf; OVERT-RC2-working-clauses.docx §§18.2, 18.2.1(a)-(e), 1.7.3 Measurement

**Clauses:** §18.2, §18.2.1(e), §1.7.3, §18.2.1(f) (reserved), §22

**Rationale:** Keep. The initial preference was 5–1; all six accept the disposition. Disclosure is not independent custody. Keep §18.2.1(e) and the narrow ATT-2.2 AAL-3 binary-identity exception at Level 3. Consider an operator-held Level 4 profile only if independent evidence closes the measurement and custody gaps. Keep all other requirements.

**Concrete example:** A hospital hosts its own TEE servers. After a vendor configuration change it gets a fresh quote containing the pre-change measurement. Under the proposed criterion (iii), RTMR evidence or PCR event-log replay must expose the change or a MEASUREMENT_GAP; otherwise the path stays capped at Level 3 with the operator-custody disclosure.

### Proposed clause text

§18.2.1(e): Keep corroborated independent custody for Level 4 and the narrow Level 3 binary-identity exception. A fresh nonce shows only that a response was produced after the challenge; it does not show that the reported measurement describes the configuration now running. A Level 3 report on an operator-held root SHALL state: “The measurement root is held by <operator>. Physical access by that operator could replay an old measurement. This finding does not rely on independent custody.”

§18.2.1(f) (reserved; no RC2 exception): A later registered profile may open only after MF-004 and MF-005 pass and a published §22 assessor finding records evidence reproduced by at least two independent assessors and implementations of all of: (i) a verifier-chosen nonce bound into the hardware report (SEV-SNP REPORT_DATA, TDX REPORTDATA, Nitro nonce or TPM2_Quote qualifyingData); (ii) relying-party-held appraisal policy (RATS RFC 9334 background-check), with minimum TCB/SVN and freshly fetched vendor collateral so rollback fails, and enrollment, policy, keys, revocation and vendor chains pinned outside operator control; (iii) runtime measurement of post-launch changes (TDX RTMR or TPM PCRs with event-log replay); (iv) reference values in an append-only transparency log with witness-cosigned checkpoints (SCITT or RFC 9162 style), plus continuous independent observation the operator cannot suppress; and (v) an independently checked tamper boundary and evidence that operator physical or administrative actions cannot reset, replay, substitute or silently omit relied-upon measurements. Stale, reboot and substitute-instance tests SHALL reject or report MEASUREMENT_GAP.

### Code changes

No project code change in this decision. The proof tests below are proposed.

### Proof tests

- **MF-004 stale-measurement-in-fresh-quote & MF-005 unpinned-bundle-root** — `Proposed GLACIS companion vectors: overt_as_code verify mf-004.json && overt_as_code verify mf-005.json`. Before: Fails (no custody/stale-measurement vectors exist in RC1) After: MF-004 caps claim at Level 3 (binary_identity=unknown); MF-005 fails source authentication

### Test results and verification limits

- `MF-004 / MF-005 hardware and assessor fixtures` (secretary verification note):
  Not run (no exit code). No hardware fixture was available.
- `pytest -q (One Receipt 740cd31, includes test_measurement_root_custody_warns_but_keeps_level)` (secretary re-run 2026-12-15 (related OR-3 warning behavior only), exit 0):
  19 passed in 0.39s

**Seat positions:** overt-editor=keep, chai-health=keep, implementer=keep, global-regs=keep, crypto-transparency=keep, standards-process=keep

**Dissent:** standards-process voted change to create a reserved operator-held profile path. The council adopts a reserved §18.2.1(f) with MF-004/MF-005 and §22 gates, but keeps §18.2.1(e) and gives no operator-held path Level 4 in RC2. The seat accepts the final keep disposition and retains its change preference on record.

**Assent reported separately:** global-regs: agree, crypto-transparency: agree-with-amendments, standards-process: accept keep; change dissent on record

### Sources

- OVERT-RC2-working-clauses.docx §§18.2, 18.2.1(a)-(e), 18.8.4, 1.7.3 Measurement, G.3.4 step 2
- OVERT-RC2-review.pdf
- RC1 §§4.1, 22.1-22.5
- baseline-final.md (E2, D2)
- Chrome/Apple CT log policies, FIDO certification, PCI DSS QSA, SOC 2 practice (unverified)
- Technical examples: SEV-SNP REPORT_DATA, TDX REPORTDATA and RTMR, Nitro nonce, TPM2_Quote and PCR event-log replay; vendor specifications unverified
- IETF RFC 9334 (RATS), SCITT and RFC 9162 analogy (unverified)
- 2024–2025 memory-interposer research against SEV-SNP/TDX (unverified; not relied on for the disposition)

## Q3 — KEEP

**Question (Joe Braidwood (GLACIS), to Council):** For disconnected sites, require disclosure of gaps now and leave the offline receipt mechanism for separate review. Where would that break in practice?

**Date / time / language:** 2026-12-15 / unknown / en-US

**Source:** OVERT-RC2-review.pdf; OVERT-RC2-working-clauses.docx RES-5.5, §§4.6, 21.5, 1.7.4, G.3.4

**Clauses:** RES-5.5, §4.6, §21.5, §1.7.4, G.3.4

**Rationale:** Keep (initial preference 5–1; accepted by all six): keep prospective per-path disclosure of disconnection gaps (RES-5.5) and gap accounting (§4.6) now, keep every nonzero §21.5 flag out of contemporaneous coverage, keep bit 2 (0x04) reserved, and defer the offline receipt-issuance mechanism to separate review. Where disclosure-only breaks in practice (seven concrete failure modes to guard against now): (1) Retroactive reclassification — operators tempted to relabel a connected outage as Disconnected-By-Design after the fact; declarations must be pre-positioned/log-anchored before deployment or reported as not established; (2) Whole-omitted epochs — a reconnect burst or dropped spool can hide an entire missing epoch if expected epochs are derived from received receipts (RC1 G.3.4 step 3); expected epochs must be derived independently, including empty epochs; (3) Same-epoch reconstruction — rebuilding from local logs and stamping 0x00 inside the reconnect epoch looks timely unless a prior provisional record is checked; (4) Lost counters on reboot — leaves expected attempts Unknown, never a known-empty population or 0% gap; (5) Life-critical fail-open sites — safety decisions, local revocation, and hard limits must never wait on notary connectivity; and (6) Fragile rural WANs — intermittent/unscheduled outages need a clear declaration path without forcing a fake schedule, while keeping the exposure window visible; and (7) paper downtime — care can bypass the gateway entirely; count that as a population gap and classify back-entered records as reconstructed, not timely. Policy Foundry P2 applies the G.3.4 principle: coverage takes its denominator from an explicit count, never from the received receipts. At d762513, api/foundry/evidence.py sets RESERVED_FLAG_BITS = 0x04 and ReceiptChain.emit raises “flags bit 2 (0x04) is reserved and must not be set”; covered by api/tests/test_evidence.py::test_emit_rejects_reserved_or_malformed_flags.

**Concrete example:** A rural hospital declares intermittent operation, max 8 h, downtime procedure DP-IT-04, fail-open for clinical orders. If the satellite link drops at 10:00 and a new declaration is logged at 10:10, the whole 10:00–14:00 outage stays Connected exposure. On reconnect, report delayed (0x01) and reconstructed (0x02) receipts in separate bins; reject 0x03 and bit 2 (0x04) under §21.5, and count neither late class as timely. Under §21.5, “Bit 2 (0x04) is reserved for possible future disconnected operation” and “A profile cannot activate a reserved bit.” Disclose 30 paper medication orders outside the gateway population: 30 back-entered, reconstructed; timely 0/30. If the expected count cannot be established, show Unknown rather than zero. A receipt signed at 08:10 while offline with only a 06:00 trust snapshot can have a valid signature, but key status is Unknown (the key could have been revoked during the outage). Counters 1001–1040 with no gaps: order Supported, event time Unknown. A jump 1012→1015 spans three increments; report the gap and the two missing counter values 1013 and 1014. The proposed “three missing” counts the observed endpoint; it is not a supported count of missing receipts. If the declared reconciliation deadline is 24 hours after reconnect, disclose any unresolved gap when that deadline passes.

### Proposed clause text

RES-5.5: Before operation, declare each path Connected or Disconnected-By-Design (scheduled or intermittent), with scope, effective interval, maximum disconnection interval, post-reconnect reconciliation deadline, owner, and fail-open or fail-closed behavior. An intermittent declaration states a maximum interval and names the site’s existing downtime procedure instead of an outage schedule. A declaration or change is effective only from its earliest authenticated log inclusion or pre-deployment witness and SHALL NOT apply to any interval that began earlier. A RES-5.5 declaration SHALL NOT require clinical care to stop for lack of receipt connectivity. Fail-open for patient care is disclosed, not penalised beyond the visible exposure window. Declare the reconciliation deadline in advance; disclose missed deadlines and unresolved gaps as of the report snapshot date, without retroactively changing prior snapshots. Report paper actions that never passed through the gateway as a population gap; classify records keyed in later as reconstructed (0x02), never timely. Where expected attempts cannot be established, coverage is Unknown, never known empty. An offline verifier SHALL report the date of the trust-policy and revocation snapshot it used, and the age of the newest witness-cosigned log checkpoint it holds. A signature made after the snapshot date verifies as signature-valid with key status Unknown if the signature itself checks. Describe these as receipts in the OVERT evidence format, verifiable offline against a dated trust-policy snapshot.

G.3.4: Derive expected epochs independently of the received receipts, including empty epochs. Compare authenticated epoch boundaries, counters and hash-chain continuity against the independent expected population; a missing or reset counter or missing epoch SHALL be shown as a gap or Unknown, not evidence of inactivity. A later chain commitment alone does not prove completeness, event time or execution. Hash-chaining and a hardware monotonic counter (for example a TPM NV counter) can establish order and detect deletion inside a spool; neither establishes event time. A later timestamp or log inclusion proves existence only before upload.

§21.5: Keep the reserved bit and exclusion of all nonzero flags from timely coverage. Require MF-006, MF-007 and MF-008 in the RC2 companion corpus before exit. Defer the offline receipt-issuance mechanism to §22.11 review.

### Code changes

No project code change in this decision. The proof tests below are proposed.

### Proof tests

- **MF-006 retroactive-declaration, MF-007 same-epoch-0x00-without-provisional, MF-008 reserved-bit-2** — `Proposed GLACIS companion vectors: overt_as_code verify mf-006.json mf-007.json mf-008.json`. Before: Fails (no offline/anti-gaming vectors exist in RC1) After: MF-006 ignores post-outage declaration; MF-007 rejects/reclassifies 0x00 without prior provisional record; MF-008 rejects bit 2 (0x04) Required in the RC2 companion corpus before RC2 exit. MF-006 expected.json: {"declaration":"ignored","reason":"logged after outage start"}.

### Test results and verification limits

- `MF-006 / MF-007 / MF-008 (RC2 companion)` (secretary verification note):
  Not run (no exit code). None of the 32 RC1 tests covers the offline, omitted-epoch or reserved-bit review cases.
- `pytest -q (Foundry d762513, includes test_emit_rejects_reserved_or_malformed_flags)` (secretary re-run 2026-12-15 (related implementation evidence only; ReceiptChain.emit rejects 0x04 via RESERVED_FLAG_BITS), exit 0):
  1271 passed, 1 warning in 3.36s

**Seat positions:** overt-editor=keep, chai-health=keep, implementer=keep, global-regs=keep, crypto-transparency=keep, standards-process=keep

**Dissent:** standards-process voted change to make anti-gaming rules normative and require MF-006/007/008 now. Require those corpus tests before RC2 exit, but retain the temporality rule and defer any new receipt mechanism. chai-health switched to keep with the intermittent and paper-downtime amendments. The seat accepts the final keep disposition and retains its change preference on record.

**Assent reported separately:** global-regs: agree-with-amendments, crypto-transparency: agree-with-amendments, standards-process: accept keep; change dissent on record

### Sources

- OVERT-RC2-working-clauses.docx RES-5.1, RES-5.5, §§4.6, 21.5, 1.7.4, G.3.4
- RC1 G.3.4 step 3 (verified hash)
- baseline-final.md (B7, B13, B16, B23)
- TLS GREASE / RFC 8701 reserved-bit precedent (unverified)
- External regulatory reconciliation/retention references and applicability (unverified)
- EU AI Act Art. 73 and ISO/IEC 42001 §9.1 (reconciliation context; unverified)
- TPM NV counter example (vendor specifications unverified)

## P1 — CHANGE

**Question (Joe Braidwood (GLACIS), to AiGovOps implementers (One Receipt)):** One Receipt PR 8 (aigovops-foundation/One-ai-Receipt-aigovops-foundation#8 at 740cd31): unsigned OR-0 tee-quote declaration wording; optional custody fields vs older readers.

**Date / time / language:** 2026-12-15 / unknown / en-US

**Source:** aigovops-foundation/One-ai-Receipt-aigovops-foundation#8 at 740cd31; spec/schema/predicates/runtime.schema.json; spec/ONE-RECEIPT-SPEC.md §4.6

**Clauses:** ONE-RECEIPT-SPEC §4.6, runtime.schema.json

**Rationale:** Change (6–0). At 740cd31 an unsigned OR-0 tee-quote declaration can say “shows what the root reported after the challenge” or give no custody warning at all for a third-party-held root. No quote, nonce, freshness or execution was checked. A signed receipt authenticates the issuer’s declaration if the signature verifies; it does not authenticate a hardware quote. Change warnings only, not valid or verified_level. Keep custody fields optional. The closed c8f7b95 schema rejects both new fields even though optional in PR 8. A separate same-process defect in the registry cache let the first schema’s predicates mask the second schema’s: _validator() read the selected envelope but reused the global _registry_cache for predicate references. A secretary rerun reproduced it. Key the cache by resolved predicates directory (dict[Path, Registry]).

**Concrete example:** An unsigned OR-0 tee-quote with measurement_root=third-party-held now gets one declaration-only warning and remains OR-0. An offline reader at c8f7b95 sees valid=False, signature not checked, with the new fields; it sees valid=True, signature=True, on a separately signed legacy envelope without them. Do not strip fields from a signed original. Signed operator-held example: “the tee-quote attestation is a signed declaration by the issuer; the vendor quote, nonce and freshness were not verified by this verifier; this does not prove that the reference code ran.” The custody warning still leaves verified_level OR-3.

### Proposed clause text

One Receipt §4.6: Custody fields remain optional. For an unsigned OR-0 record, report: “runtime.environment: <attestation> attestation and measurement root <root> are declared in an unsigned OR-0 record and were not checked; quote, nonce, freshness and execution were not verified.” This applies to every root value. In the existing signed warning branch, use: “is a signed declaration by the issuer; the vendor quote, nonce and freshness were not verified by this verifier.” A custody warning does not alter the One Receipt level or establish an OVERT assessment. Writers SHALL check reader support before signing under a versioned schema/profile; with unknown support use a legacy envelope without custody fields. Never edit signed bytes; issue a separately signed envelope if needed. packages/typescript/src/index.ts holds types only and has no verifier warning, so nothing needs mirroring; if a TypeScript verifier is added later, it SHALL use the same wording.

### Code changes

- **aigovops-foundation/One-ai-Receipt-aigovops-foundation** — `src/one_receipt/core.py`, `verify_receipt`: Scratch patch: declaration-only unsigned warning for every root; reword the existing signed warning branch. Impact: No change to validity or level; no longer implies a checked quote or nonce.
- **aigovops-foundation/One-ai-Receipt-aigovops-foundation** — `src/one_receipt/core.py`, `_validator`: Use a dict[Path, Registry] keyed by resolved predicates directory. The scratch proof used the resolved parent schema directory, which uniquely identifies its predicates subdirectory. Impact: An offline process can use current and legacy schemas without one overriding the other.
- **aigovops-foundation/One-ai-Receipt-aigovops-foundation** — `spec/ONE-RECEIPT-SPEC.md; src/one_receipt/core.py`, `§4.6 runtime.environment; emit_receipt`: Proposed follow-up: specify a versioned reader profile and choose legacy/current payload before signing. Keep the closed legacy schema. Impact: Older readers can read separately signed legacy artifacts; no existing signature is broken.

### Proof tests

- **test_unsigned_tee_quote_is_only_a_declaration (tests/test_core.py; four root cases)** — `pytest -q tests/test_core.py -k unsigned_tee_quote_is_only_a_declaration`. Before: Unsigned warning implies challenge or is missing for third-party-held. After: One declaration-only warning for each root; valid OR-0, no signature check.
- **test_signed_tee_quote_warning_never_claims_a_checked_quote (tests/test_core.py)** — `Proposed named test: pytest -q tests/test_core.py -k signed_tee_quote_warning_never_claims`. Before: Signed warning implies a checked challenge. After: Says issuer declaration only; signed third-party-held remains warning-free and level unchanged.
- **test_unsigned_third_party_held_declaration_is_flagged (tests/test_core.py)** — `Proposed named test: pytest -q tests/test_core.py -k unsigned_third_party_held_declaration`. Before: Unsigned third-party-held has no runtime.environment warning. After: Has the OR-0 declaration-only warning (covered as a parameter in the secretary scratch test).
- **test_measurement_root_custody_warns_but_keeps_level (tests/test_core.py)** — `pytest -q tests/test_core.py -k measurement_root_custody_warns`. Before: Existing signed warning implies challenge; updated wording assertion fails. After: New wording, OR-3 unchanged, signed third-party-held still has no custody warning.
- **test_older_reader_schema_is_not_masked_by_the_cached_registry (tests/test_core.py; scratch equivalent: test_schema_registry_isolated_between_reader_versions)** — `Proposed named test: pytest -q tests/test_core.py -k older_reader_schema_is_not_masked; secretary equivalent: pytest -q tests/test_core.py -k schema_registry_isolated`. Before: An old schema used second incorrectly inherits the new predicate registry and accepts custody. After: Old schema rejects custody and accepts a separately signed receipt without it; new schema still accepts custody.
- **Reader-profile vector pair (proposed, testkit/vectors)** — `one-receipt vectors (after adding legacy/current writer vectors)`. Before: No version-negotiated writer vector pair proves old-reader compatibility. After: Old reader accepts/verifies separately signed legacy envelope, rejects current custody envelope; current reader accepts both.

### Test results and verification limits

- `pytest -q (740cd31, unpatched)` (secretary re-run 2026-12-15, exit 0):
  19 passed in 0.39s
- `Fresh Python process: verify_receipt with c8f7b95 envelope and predicate schemas, then new→old with warm cache` (secretary re-run 2026-12-15, exit 0):
  old with (False, None, ["schema: predicates/runtime/environment: Additional properties are not allowed ('measurement_root', 'measurement_root_class' were unexpected)"])
  old without (True, True, [])
  new with (True, True, [])
  old after new (True, True, [])
- `pytest -q tests/test_core.py -k 'unsigned_tee_quote_is_only_a_declaration or schema_registry_isolated' (tests-only scratch tree)` (secretary re-run 2026-12-15, exit 1):
  5 failed, 19 deselected in 0.16s
- `pytest -q (scratch patch)` (secretary re-run 2026-12-15, exit 0):
  24 passed in 0.16s
- `ruff check src tests (scratch patch)` (secretary re-run 2026-12-15, exit 0):
  All checks passed!
- `one-receipt vectors (scratch patch)` (secretary re-run 2026-12-15, exit 0):
  "total": 13; "failed": 0
- `npm test (packages/typescript; npm install because no lockfile)` (secretary re-run 2026-12-15, exit 0):
  > tsc --noEmit
- `pytest -q (740cd31, unpatched)` (reported by overt-editor, not reproduced by secretary at that timing, exit 0):
  19 passed in 0.47s
- `pytest -q (740cd31, two scratch negative tests)` (reported by overt-editor, not reproduced by secretary using those exact tests, exit 1):
  2 failed in 0.37s; test_unsigned_tee_quote_is_only_a_declaration; test_unsigned_third_party_held_is_flagged
- `pytest (740cd31); legacy-schema probe (c8f7b95)` (reported by chai-health; secretary reruns are listed separately, exit 0):
  19 passed; with custody valid False / signature None / Additional properties not allowed; without custody valid True / signature True
- `pytest -q (740cd31; unpatched evidence attachment)` (overt-rc2-evidence.zip: one-receipt-pytest.stdout/.exit, exit 0):
  19 passed in 0.15s
- `Proposed writer-profile vector pair` (secretary verification note):
  Not run (no exit code). The scratch patch does not change the writer protocol or introduce a schema version.
- `pytest -q (740cd31 baseline)` (reported by implementer, not reproduced by secretary at that timing, exit 0):
  19 passed in 0.37s
- `pytest -q (implementer tests-only)` (reported by implementer, not reproduced by secretary, exit 1):
  4 failed, 19 passed
- `pytest -q; ruff; vectors; TypeScript tsc (implementer scratch patch)` (reported by implementer, not reproduced by secretary, exit 0):
  23 passed; ruff clean; vectors 13/0; tsc exit 0
- `pytest (c8f7b95 old reader)` (reported by implementer; separate secretary rerun above; signature values not in ZIP, exit 0):
  with custody valid False, signature None, Additional properties are not allowed (measurement_root, measurement_root_class were unexpected); without valid True, signature True
- `pytest -q (740cd31 baseline)` (reported by crypto-transparency, not reproduced by secretary at that timing, exit 0):
  19 passed in 0.63s
- `pytest -q (crypto-transparency tests-only)` (reported by crypto-transparency, not reproduced by secretary, exit 1):
  2 failed, 19 passed in 2.50s
- `pytest -q; ruff (crypto-transparency patch)` (reported by crypto-transparency, not reproduced by secretary; this was not a confirmation of the implementer patch, exit 0):
  21 passed in 0.68s; ruff clean
- `pytest -q (740cd31 baseline)` (reported by standards-process, not reproduced by secretary at that timing, exit 0):
  19 passed in 0.13s
- `pytest -q (standards-process tests-only)` (reported by standards-process, not reproduced by secretary, exit 1):
  1 failed, 19 passed
- `pytest -q; ruff (standards-process patch)` (reported by standards-process, not reproduced by secretary, exit 0):
  20 passed; ruff clean

**Seat positions:** overt-editor=change, chai-health=change, implementer=change, global-regs=change, crypto-transparency=change, standards-process=change

**Dissent:** No dissent on change. crypto-transparency also wanted a warning for signed third-party-held receipts. Retain existing signed third-party-held behavior (standards-process); the broader unsigned warning is adopted. overt-editor and crypto-transparency requested a TypeScript mirror; packages/typescript/src/index.ts is types only at 740cd31, with no verifier or warning logic to mirror. No implementer green count is attributed to overt-editor.

**Assent reported separately:** global-regs: agree, crypto-transparency: agree-with-amendments, standards-process: change with amendments

### Sources

- aigovops-foundation/One-ai-Receipt-aigovops-foundation PR #8 at 740cd3195fad21d2b0a658b6945316fd8025b033 and parent c8f7b95f / eacdb1c
- overt-rc2-evidence.zip (one-receipt-joe.stdout, one-receipt-old-schema.stdout)
- X.509 critical-extension and FHIR modifierExtension precedent (unverified)
- aigovops-foundation/One-ai-Receipt-aigovops-foundation at c8f7b95: spec/schema/predicates/runtime.schema.json closes environment; supported fields: attestation, attestation_ref, region
- overt-rc2-evidence.zip: one-receipt-old-schema.stdout shows validity only; the signature values come from local reruns

## P2 — CHANGE

**Question (Joe Braidwood (GLACIS), to AiGovOps implementers (Policy Foundry)):** Policy Foundry PR 39 (aigovops-policy-foundry, api/foundry/evidence.py L191-205 at d762513): contemporaneous_coverage_bp unknown vs empty vs 0/3.

**Date / time / language:** 2026-12-15 / unknown / en-US

**Source:** aigovops-foundation/aigovops-policy-foundry PR #39 at d762513 (api/foundry/evidence.py L191-205); OVERT-RC2-working-clauses.docx §§1.7.4, 4.6

**Clauses:** §1.7.4, §4.6, api/foundry/evidence.py

**Rationale:** Change (6–0). At d762513 pipeline.run supplies no expected count, so the function treats the receipt count as the population. An omitted denominator is not always 100%: two submitted decisions with one flagged give 5000 bp; one flagged decision alone gives 0. Neither measures all boundary actions. No receipts with omitted or zero denominator gives 10000; an explicit 3 gives 0. Separate unknown from verified empty and from a zero numerator against a positive denominator. The signed packet must carry the denominator’s origin, and the verifier checks the signed statement, not whether the operator’s inventory was complete. Ship recommendation in steps: step 1 writes metrics.gate_coverage alongside gate_coverage_bp and uses the demo’s gate-decision counter when demo mode is explicit (10000 bp when every counted action is timely). A run without an inventory or demo counter stays Unknown. Defer step 2—updated readers and dashboard—to the compatibility rollout; scratch reader and web checks are a prototype, not a shipment or a schema-version bump.

**Concrete example:** No inventory: Unknown, no percentage. Independently verified empty period: No rate, not 100%. Three expected attempts with none timely: 0/3 (0.00%). A demo’s instrumented boundary counter is labeled demo_counter and is not independent inventory. A delayed or reconstructed receipt never increases the timely numerator. Two timely decisions out of three demo attempts (flags 0, 1, 0) produce 6666 bp. Changing denominator_source after sealing must fail bundle verification, just as flag tampering does. A legacy integer-only packet remains verifiable for integrity, but its coverage displays legacy-unverified with no percentage.

### Proposed clause text

Policy Foundry evidence packet / ADR 0009: The signed packet commitment SHALL bind gate_coverage with status (rate, unknown, or no_rate), timely numerator, expected denominator, denominator_source and bp. A known denominator SHALL come from a separately identified independent_inventory, operator_inventory or demo_counter, not the submitted receipts. Unknown has null denominator, source and bp; confirmed empty has denominator 0 and null bp; a rate has an explicit positive denominator and integer basis points (floor of numerator × 10000 / denominator). Reject internally inconsistent status/count tuples. Never overwrite legacy signed bytes; a legacy integer is not evidence of an independently established population. Status, denominator and denominator_source SHALL be inside the signed packet and covered by the bundle signature and Merkle checkpoint via the packet commitment. Bump the packet schema version. In step 2, an offline verifier given a legacy integer-only packet SHALL report coverage status as legacy-unverified and SHALL NOT display a percentage.

### Code changes

- **aigovops-foundation/aigovops-policy-foundry** — `api/foundry/evidence.py`, `contemporaneous_coverage; contemporaneous_coverage_bp`: Scratch patch: contemporaneous_coverage(receipts, boundary_actions_seen=None, denominator_source=None) returns a dict with status, numerator, denominator, denominator_source and bp. The contemporaneous_coverage_bp wrapper returns int | None without inferring a denominator. Impact: No false rates for unknown or empty populations.
- **aigovops-foundation/aigovops-policy-foundry** — `api/foundry/pipeline.py; scripts/build_demo_data.py`, `run; demo-data script entry point`: Scratch patch: bind the structured result in the signed packet; use a separately instrumented pre-receipt counter only in explicitly selected demo mode. Impact: No inventory defaults to Unknown; a demo rate is visibly synthetic.
- **aigovops-foundation/aigovops-policy-foundry** — `api/foundry/assets/schemas/underwriting-packet.schema.json; api/foundry/verify_bundle.py`, `metrics; validate_packet_display and _verify`: Step 2 (defer): bump the packet schema version and allow null bp only when status is not rate. Verify legacy integer packets without rewriting them; report legacy-unverified separately. Scratch proof exercised structured validation and legacy acceptance, not a version bump. Impact: Both packet generations remain verifiable offline.
- **aigovops-foundation/aigovops-policy-foundry** — `web/src/lib/evidence.ts; web/src/pages/Underwriting.tsx`, `validateGateCoverage; verifyBundle; Underwriting`: Step 2 (defer): implement and test structured display in the web reader. Show Unknown / No rate / k of n (label demo counter if applicable); show legacy-unverified with no percentage for integer-only packets. The earlier scratch prototype displayed Unknown (legacy packet), not the final status label. Impact: Web readers no longer present an unsupported legacy percentage as boundary coverage.

### Proof tests

- **test_buyer_coverage_never_infers_denominator_from_receipts (api/tests/test_evidence.py)** — `cd api && pytest -q tests/test_evidence.py -k buyer_coverage_never_infers`. Before: Omitted returns 10000, 5000 or 0 depending on receipts. After: Omitted yields None/unknown even for one unflagged gate decision; explicit 0 gives None/no_rate, 3 gives 0 bp for no receipts, and flags (0,1,0) of three yield 6666 bp with demo_counter.
- **test_buyer_coverage_distinguishes_empty_from_zero_timely (api/tests/test_evidence.py)** — `cd api && pytest -q tests/test_evidence.py -k distinguishes_empty`. Before: No structured helper; explicit 0 returns 10000. After: 0 is no_rate/null; 3 is rate/0 bp with numerator 0.
- **test_pipeline_without_inventory_reports_unknown (api/tests/test_evidence.py)** — `cd api && pytest -q tests/test_evidence.py -k pipeline_without_inventory`. Before: No gate_coverage object; buyer receives an inferred rate. After: Signed packet has unknown/null and verifies.
- **test_demo_packet_labels_counter (api/tests/test_evidence.py)** — `cd api && pytest -q tests/test_evidence.py -k demo_packet_labels_counter`. Before: No explicit demo-counter option or source label. After: Packet names demo_counter and verifies.
- **Underwriting web display matrix (proposed)** — `cd web && npm test -- -t 'gate coverage display'`. Before: Legacy display always renders an integer percentage. After: Unknown, confirmed empty, and 0/3 are distinct; demo and legacy labels visible.
- **test_coverage_edge_cases and test_coverage_counts_unflagged_gate_decisions_only (api/tests/test_evidence.py)** — `cd api && pytest -q tests/test_evidence.py -k 'coverage_edge_cases or coverage_counts_unflagged'`. Before: Old test assumes omitted expected count is 100%; incorrect implicit denominator. After: Empty/unknown do not report 100%; explicit boundary_actions_seen=4 preserves the flag-only numerator assertions.
- **test_packet_coverage_comes_from_receipts (api/tests/test_evidence.py; demo-mode case)** — `cd api && pytest -q tests/test_evidence.py -k 'packet_coverage_comes_from_receipts or demo_packet_labels_counter'`. Before: No status or denominator source on a demo packet. After: Explicit demo case asserts status=rate and demo_counter; a non-demo run remains unknown.
- **Step 2 coverage display and integrity (web/tests/boundaries.test.ts, proposed)** — `cd web && npm test -- tests/boundaries.test.ts`. Before: No legacy-unverified result; structured null bp not supported. After: Correct status and no legacy percentage; null bp only outside rate; post-seal denominator_source edits fail packet verification.

### Test results and verification limits

- `Direct Python probe of contemporaneous_coverage_bp at d762513` (secretary re-run 2026-12-15, exit 0):
  omitted -> 10000 0 -> 10000 3 -> 0
  omitted with 2 decisions (1 flagged) -> 5000 omitted with 1 flagged -> 0
- `PYTHONPATH=$PWD OPA_BIN=<opa> pytest -q (d762513 unpatched, from api/)` (secretary re-run 2026-12-15, exit 0):
  1271 passed, 1 warning in 3.36s
- `PYTHONPATH=$PWD OPA_BIN=/nonexistent pytest -q (d762513 unpatched, from api/)` (secretary re-run 2026-12-15, exit 0):
  1270 passed, 1 skipped, 1 warning in 2.35s
- `pytest -q tests/test_evidence.py -k 'buyer_coverage or pipeline_without_inventory or demo_packet_labels_counter' (tests-only scratch)` (secretary re-run 2026-12-15, exit 1):
  4 failed, 62 deselected in 0.42s
- `PYTHONPATH=$PWD OPA_BIN=<opa> pytest -q tests/test_evidence.py -k 'buyer_coverage or pipeline_without_inventory or demo_packet_labels_counter' (scratch patch)` (secretary re-run 2026-12-15, exit 0):
  4 passed, 62 deselected in 0.71s
- `PYTHONPATH=$PWD OPA_BIN=<opa> pytest -q (scratch patch)` (secretary re-run 2026-12-15, exit 0):
  1275 passed, 1 warning in 3.73s
- `PYTHONPATH=$PWD OPA_BIN=/nonexistent pytest -q (scratch patch)` (secretary re-run 2026-12-15, exit 0):
  1274 passed, 1 skipped, 1 warning in 2.41s
- `OPA_BIN=<opa> pytest -q (main 4047aa2)` (secretary re-run 2026-12-15, exit 0):
  1255 passed, 1 warning in 12.82s
- `npm test (PR 39 web, scratch patch)` (secretary re-run 2026-12-15, exit 0):
  Test Files  4 passed (4)
        Tests  94 passed (94)
- `npm run build (PR 39 web, scratch patch)` (secretary re-run 2026-12-15, exit 0):
  ✓ built in 262ms
- `pytest -q (d762513, no patch)` (reported by overt-editor, not reproduced by secretary at that timing, exit 0):
  1271 passed, 1 warning in 46.88s
- `pytest -q (4047aa2 main)` (reported by chai-health; secretary rerun is listed separately, exit 0):
  1255 passed, 1 warning
- `Direct probe at d762513` (overt-rc2-evidence.zip: foundry.stdout/.exit, exit 0):
  boundary_actions_seen omitted: 10000
  boundary_actions_seen 0: 10000
  boundary_actions_seen 3: 0
- `Underwriting display proof matrix` (secretary verification note):
  Not run (no exit code). Web suite and build ran; the proposed display matrix was not run and the UI was not visually verified.
- `Direct assertion contemporaneous_coverage_bp([{'type': 'permit', 'flags': 0}]) is None (d762513)` (secretary re-run 2026-12-15, exit 1):
  omitted count with one unflagged gate decision: 10000
  AssertionError: expected no rate, got 10000
- `Same omitted-count assertion (scratch patch)` (secretary re-run 2026-12-15, exit 0):
  omitted count with one unflagged gate decision: None
- `PYTHONPATH=$PWD OPA_BIN=/nonexistent pytest -q (main 4047aa2)` (secretary re-run 2026-12-15, exit 0):
  1254 passed, 1 skipped, 1 warning in 1.87s
- `PYTHONPATH=$PWD OPA_BIN=/nonexistent pytest -q (naive return-None-only diagnostic)` (secretary re-run 2026-12-15, exit 1):
  FAILED tests/test_api.py::test_run_and_bundle_verify
  FAILED tests/test_evidence.py::test_coverage_counts_unflagged_gate_decisions_only
  FAILED tests/test_evidence.py::test_coverage_edge_cases
  FAILED tests/test_evidence.py::test_bundle_verifies
  FAILED tests/test_evidence.py::test_packet_coverage_comes_from_receipts
  5 failed, 1265 passed, 1 skipped, 1 warning in 1.62s
- `Python: contemporaneous_coverage matrix; pipeline.run(demo_counter=True); verify_bundle.verify before and after editing denominator_source (scratch patch)` (secretary re-run 2026-12-15, exit 0):
  0 / no receipts: {'status': 'no_rate', 'numerator': 0, 'denominator': 0, 'denominator_source': 'independent_inventory', 'bp': None}
  3 / no receipts: {'status': 'rate', 'numerator': 0, 'denominator': 3, 'denominator_source': 'independent_inventory', 'bp': 0}
  2 / 3 demo: {'status': 'rate', 'numerator': 2, 'denominator': 3, 'denominator_source': 'demo_counter', 'bp': 6666}
  original bundle verifies: True
  edited denominator_source verifies: False
  {'name': 'underwriting-packet', 'ok': False, 'detail': 'Packet missing, malformed, or not bound to the signed receipt log'}
- `pytest -q; opa test; gen_parity --check; web tests (d762513 baseline)` (reported by implementer, not reproduced by secretary as that combined run, exit 0):
  1271 passed in 12.31s; OPA 25/25; gen_parity matches; web 94 passed
- `pytest -q (implementer naive return-None patch)` (reported by implementer, not reproduced by secretary, exit 1):
  5 failed, 1267 passed
- `pytest tests/test_evidence.py (implementer tests-only)` (reported by implementer, not reproduced by secretary, exit 1):
  3 failed, 60 passed
- `pytest -q (implementer patch with OPA)` (reported by implementer, not reproduced by secretary, exit 0):
  1272 passed
- `OPA_BIN=/nonexistent pytest -q (implementer patch)` (reported by implementer, not reproduced by secretary, exit 0):
  1271 passed, 1 skipped
- `pytest -q (4047aa2 main)` (reported by implementer; separate secretary rerun above, exit 0):
  1255 passed
- `pytest -q (crypto-transparency naive patch, no OPA)` (reported by crypto-transparency, not reproduced by secretary; six individual test names not supplied, so do not attribute the five listed in the secretary run to this patch, exit 1):
  6 failed, 1265 passed, 1 skipped
- `Direct probe of contemporaneous_coverage_bp at d762513` (reported by standards-process; separate secretary probe above, exit 0):
  10000 10000 0
- `pytest -q (d762513 baseline without OPA)` (reported by standards-process; separate secretary rerun above, exit 0):
  1270 passed, 1 skipped
- `pytest -q (standards-process naive patch without OPA)` (reported by standards-process; secretary reproduced those counts in its own diagnostic, exit 1):
  5 failed, 1265 passed, 1 skipped
- `pytest -q (4047aa2 main without OPA)` (reported by standards-process; separate secretary rerun above, exit 0):
  1254 passed, 1 skipped

**Seat positions:** overt-editor=change, chai-health=change, implementer=change, global-regs=change, crypto-transparency=change, standards-process=change

**Dissent:** None on the verdict. A naive helper-only patch broke five or six existing tests, depending on patch shape. The secretary rerun lists its five failures; the six-test seat run did not supply test names. Preserve the staged compatibility rollout. Earlier combined implementer counts were withdrawn as proof of a new test; retain the separately attributed runs and the secretary’s own red/green evidence.

**Assent reported separately:** global-regs: agree, crypto-transparency: agree-with-amendments, standards-process: change with amendments

### Sources

- aigovops-foundation/aigovops-policy-foundry PR #39 at d7625138cea278818478304322de9536f153968f (api/foundry/evidence.py L191-205)
- OVERT-RC2-working-clauses.docx §§1.7.4, 4.6
- overt-rc2-evidence.zip (foundry.stdout)
- ISO/IEC 42001, NIST AI RMF Measure, EU AI Act Art. 72(2) (unverified)

## Additional amendments

- **§0.4 (Q0, change)**: Allow a 30-day comment period and publish issue dispositions. RC2 exit requires at least two independent implementations, one not GLACIS, passing MF-001 through MF-008, with a published implementation report. W3C and HL7 practice cited as precedent (unverified). Example: Hypothetical implementation-report row, not a test result: AiGovOps Beacon v1.x — MF-001 pass (exit 1, prevention=contradicted).
- **§0.5 (Q0, change)**: Publish SHA256SUMS and a signed change log for the technical text and corpus. Version artifacts MAJOR.MINOR; increment the major version when old results cannot be compared against new expected results. Example: Illustrative breaking corpus change: 2.1→3.0; retain old checksums and expected outputs.
- **§0.6 (Q0, change)**: The en-US technical text is normative. A translation is informative and cites its en-US SHA-256. Do not translate field names, enum values or vector IDs. Example: Traducción informativa de texto técnico SHA-256 559ddc30cef4ece37e09c78b42a55dbaf24d25ed4fcf898312cf48f109be6637 (hash stated in the DOCX, not independently recomputed).
