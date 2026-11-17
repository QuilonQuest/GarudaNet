# Submission readiness (revision 5, 2026-11-17)

## Verdict

**Closer again, and still not ready to submit as it stands.** Revision 4 left
two gaps in the artefact: the sensor side of the aggregation rounds was not
in the embedded core, and only the masked input crossed the link in an
authenticated frame. Both are closed in the implementation and the article
reports them against the new code. What stands between this revision and a
Q1 submission is the same three things as before, which only the authors can
do, one new gap that is smaller than the two it replaces, and one item that
costs an hour: the fuzz campaign of this revision was interrupted and fails
its gate.

| | Revision 4 | Revision 5 |
| --- | --- | --- |
| Implementation commit | `c98a5e6` | `95f61c1` |
| Claim gates | 36 | 37 |
| Passing | 29 | 30 |
| Failing | 7 | 7 |
| Tests | 120 | 176 |
| Benchmark security cases | 13 | 16 |
| Fuzz targets | 7 | 9 |
| Fuzz gate | passes | **fails**: interrupted campaign, no crash |
| Sensor rounds in the embedded core | no | yes, host evidence |
| Aggregation objects in frames | masked input only | all, host evidence |

## What the authors must do before submitting

1. **Check the privacy proof yourselves, line by line.** Appendix
   `app:privacy` and `security/secagg-privacy.md` in the implementation were
   drafted with AI assistance. The one part of the argument that a tool
   checked, the counting lemmas, was wrong in the first version of the
   protocol: the model checker found an attack. Treat every other step as
   unverified until a cryptographer on the author team, or a colleague, has
   read it. The reviews reported in this file were themselves AI-assisted;
   they are not a substitute.
2. **Cut the length.** The body is about 24,000 words and the PDF runs to
   70 pages with appendices. Most journals in this area expect 8,000
   to 12,000 words. Candidates for an online supplement: the lemma tables,
   the mutant table, the negative-case table, the three design extensions,
   the lifecycle-model detail and the proof. A venue without a page limit is
   the alternative.
3. **Decide what to do about hardware.** No number in the article comes from
   a microcontroller or a radio. That now includes the two newly passing
   gates: the core's memory is `size_of` on a host, and the frames are passed
   in process. The step from here to a board is smaller than it was, because
   the sensor's whole round is allocation-free code that builds without a
   standard library. For a wireless-sensor-network venue a referee is likely
   to ask for at least one board measurement of the join and of one
   aggregation epoch.

4. **Repeat the fuzz campaign before submitting.** It needs one undisturbed
   hour on mains power with the lid open:
   `caffeinate -ims scripts/run_fuzz_campaign.sh <checkout> <work> 3600 2`,
   then `scripts/fuzz_summary.py <work>/out data/fuzz <fuzz binaries>` and
   `make`. If it runs clean, set the G25 row of the ledger to Pass and update
   the totals; the generator checks both. The campaign archived here found no
   crash and no violated property. It fails only because the host changed
   power source 46 minutes in, three targets stalled together, and three
   processes stopped at timeouts. All nine reported inputs re-execute in at
   most 5 ms.

## Gate ledger: what changed and why

| Gate | Revision 4 | Revision 5 | Evidence |
| --- | --- | --- | --- |
| G25 fuzz campaign | Pass, seven targets | **Fail**, nine targets: no crash, but three of eighteen processes stopped at timeouts after the host changed to battery power | `data/fuzz/`, `data/environment.txt` |
| G35 aggregation rounds in the `no_std` core | **Fail** | Pass (host adapters) | `backend/tests/core_secagg.rs`, 13 tests; `fuzz_core_secagg` |
| G36 aggregation objects in authenticated frames | **Fail** | Pass (host, no radio) | `backend/src/transport.rs`, `rounds.rs`; `garudanet_core::link`; `fuzz_link` |
| G37 mask-key establishment in the `no_std` core | new | **Fail** | host crate only; the core is handed its roots |

Still failing from earlier revisions: G23 (one lifecycle mutant survives),
G24 (no refinement proof), G26 and G27 (hardware), G28 (independent audit,
including review of the privacy proof and of the new code).

## Things a referee will raise

- **The cost, which is now higher and more honest.** At the normative
  profile a sensor sends 120 frames and 11,517 bytes per epoch and receives
  140 frames and 13,431 bytes. Framing adds 52% to what it sends. The
  cluster uses 8.5% of a 300-second epoch at 250 kbit/s, up from the 4.5%
  revision 4 reported for unframed objects with the roster as one broadcast.
  One key establishment still costs about 18 kB sent and 161 kB received.
  Sub-clusters are named as the remedy and are not implemented.
- **Host evidence for an embedded claim.** G35 and G36 pass with host
  stand-ins for the key store, the signature service, the entropy source and
  the monotonic counter. The article says so in the ledger, the results and
  the limitations. Some referees will not accept a pass on those terms.
- **No retransmission policy and no radio.** The link can retransmit a
  fragment under a fresh sequence number; nothing decides when. Loss
  behaviour is untested outside unit tests.
- **Key establishment is not in the core (G37)** and its objects are not
  framed.
- **No baseline.** There is no measured comparison with another secure
  aggregation implementation. The only comparison is a computed classical
  join.
- **The proof assumes static corruption and idealises Ascon** as a
  pseudorandom function and a random oracle.
- **A malicious sensor can bias the sum** and is not detected. A dealer that
  seals garbage shares can also make an epoch fail without being identified.
- **Model checking covers three to six sensors,** and nothing but tests
  connects either sensor implementation to the model.
- **AI assistance.** The declaration in `sections/10-declarations.tex` now
  says that the assistant implemented the aggregation changes, the port to
  the core and the framed transport, drafted the proof and the model, and
  carried out the reviews the article reports. Confirm that the wording is
  accurate and that the target journal's policy permits it.

## Corrections made in this revision that are worth knowing about

- **The cluster airtime figure roughly doubled.** Revision 4 reported 421 kB
  per epoch, counting object lengths and one broadcast of the signed roster.
  With every object framed, and the roster sent to each survivor under its
  own link key, it is 798 kB.
- **A reading frame is 82 bytes, not 77.** The masked input now carries the
  5-byte fragment header that every object on the link carries.
- **The share-delivery object is 8 bytes longer** (4,844 at `n = 32`): it
  starts with the participant bitmap, which revision 4's accounting left
  out because the set was passed in process.
- **The first version of the framed transport had a nonce-reuse defect** on
  the gateway. It was found by review before the commit and never reached
  `main`. See the last section.

## Submission mechanics still open

- Confirm the CRediT roles and the AI-assistance declaration.
- ORCID identifiers and institutional email addresses.
- A DOI archive for the two repositories at the cited commits.
- Target journal and template; `paper/README.md` describes the conversion.
- Highlights are drafted in `submission/highlights.md`.

## Independent review of the new code

Before the port and the transport were committed, the code was reviewed
adversarially in a separate AI-assisted session. It was given the code and
the instruction to break it, and not the authors' conclusions.

**No weakness was found in the core's state machine** relative to the
reference sensor: epoch reuse, a second mask, a second roster, release
without an echo, release below quorum, a second release and both share kinds
for one dealer are all refused, with the same checks in the same order.

| Finding | Severity | What was changed |
| --- | --- | --- |
| A gateway restarted with the same link keys could advertise an epoch again and seal different downlink frames under nonces already used | Major | Sensor and gateway commit each epoch to a counter that survives a restart before sealing; a restarted aggregator resumes from the stored epoch; regression tests on both ends |
| One survivor could flood the echo relay and block the other survivors' releases | Minor | The aggregator takes one echo set per survivor and one echo per recipient |
| The two link receivers classified one malformed frame differently, which would have crashed the differential fuzz target on its first run | Minor | Both read the unauthenticated header the same way; the reviewer's inputs are regression tests and fuzz seeds |
| A dealer that seals garbage shares makes the epoch fail and is not identified | Minor, liveness | Not fixed; stated as a limitation |
| A gateway can exhaust a sensor's epoch counter | Minor, liveness | Not fixed; stated as a limitation |
| The link sender could be copied, forking its sequence counter; key-store return lengths were trusted; stale round secrets lingered after a missed advertisement; root provisioning was not atomic | Notes | All four changed |
| Several tests asserted less than their names claimed; no test at identifiers 63 and 64, after a rekey, or with a roster signed by a foreign key | Test gaps | Tests added; the rounds fuzz target now covers out-of-order steps and compares refusal reasons |

One AI-assisted review is not an audit. Gate G28 stays open.

## Independent review of the privacy proof

For revision 4 an independent reviewer, a separate AI-assisted session, was
given the appendix, the protocol description, the Rust code and the TLA+
model, and was asked to attack them. It was not given
the authors' conclusions.

**No attack was found on the three lemmas** within `2t > n + c` and
`n - c >= 2`. The reviewer tried corrupt dealers, echoers and share holders,
honest sensors that masked without echoing, sensors outside the participant
set, mixed thresholds and cross-epoch replay.

**The first draft of the reduction had real errors.** All are corrected in
this revision and in `security/secagg-privacy.md`.

| Finding | Severity | What was changed |
| --- | --- | --- |
| Game hops were conditioned on events the adversary decides later (which seeds get opened), so the pseudorandom-function reductions could not be carried out and the stated bound was unsupported | Major | The proof is now in the random-oracle model with an information-theoretic hop; the bound is stated as asymptotic and not tight |
| The order of hops was circular: masks were replaced while their seeds were still in the view | Major | Hops reordered: signatures, encapsulation, derivations, forgeries, sealed shares, hidden seeds, masks |
| The game was not well defined: the roster and the admissibility condition depended on the run | Major | Two-roster runs count as a win for the adversary; admissibility is checked by the challenger, who discards the guess if the sums differ |
| The definition allows a different survivor set in every epoch, so sums can be differenced | Major | Stated in the definition, the consequences and the limitations; not fixable by any masking scheme |
| The article said the counting lemmas were model-checked; the model checks less than the third lemma | Major | Reworded everywhere: two lemmas and a weaker consequence of the third are checked; the connectivity step is checked by no tool |
| The corollary was false for survivors that never masked and for one-sided masks | Minor | The set is restricted to sensors that masked; a case split handles one-sided masks |
| A corrupt sensor can resubmit an honest ciphertext; the confirmation tag was not accounted for | Minor | Both are in the encapsulation and derivation hops |
| The derivations were described as length-framed; only some are | Minor | Described as implemented |
| Collision resistance of digests and the configuration of roster and threshold were unstated assumptions | Minor | Stated; the artefact does not bind roster or threshold into the key-establishment transcript |

One review is not peer review. Item 1 of "What the authors must do" stands.
