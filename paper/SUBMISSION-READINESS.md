# Submission readiness (revision 6, 2026-11-25)

## Verdict

**One two-hour machine run and three author tasks away from submission to a
venue that accepts host evidence.** Everything else that could be closed
without hardware and without a second party is closed in this revision:

- the article is a single-column paper of about 10,700 words with a
  separate supplement;
- the last gap in the artefact (key establishment outside the sensor core)
  is closed, so the whole sensor side runs without allocation;
- the lifecycle model rejects every seeded fault;
- the primitives reproduce published known-answer vectors;
- a faulty dealer is reported by its holders and, when enough report it,
  named.

**The fuzz gate (G25) still fails, and not for want of trying.** The
campaign at the final commit ran 2.13 billion executions in 19.2
processor-hours and found no crash and no failed assertion. Forty minutes
in, the host stalled for five minutes and three of twenty processes stopped
at the 25-second timeout. This is the same failure as in revision 5, and
this time the host was on mains power throughout, so the explanation
revision 5 gave (the switch to battery) is withdrawn in the article. The
gate was not relaxed. A retry on a schedule that does not oversubscribe the
cores was started and was lost when the lid was closed and the host slept.

Five gates fail. Four are outside what the authors can do alone on a host:
hardware (G26, G27), an independent audit (G28) and a refinement proof
(G24). The fifth, G25, needs the run described under item 4 below.

| | Revision 5 | Revision 6 |
| --- | --- | --- |
| Implementation commit | `95f61c1` | `a2a192f` |
| Format | one document, 70 pages, about 24,000 words | article of 24 pages, about 10,700 words of body; supplement of 69 pages |
| Claim gates | 37 | 39 |
| Passing | 30 | 34 |
| Failing | 7 | 5 |
| Tests | 176 | 220 |
| Benchmark security cases | 16 | 17 |
| Fuzz targets | 9 | 10 |
| Fuzz gate | fails: interrupted campaign | **fails** again: host stalled, no crash; not a power event |
| Seeded model faults rejected | 20 of 21 | 21 of 21 |
| Key establishment in the sensor core | no | yes, host evidence |
| Known-answer vectors | none | 481 NIST ACVP cases, 3,139 Ascon reference vectors |
| Faulty dealer | anonymous | reported; named above a stated bound |

## What the authors must do before submitting

1. **Check the privacy proof yourselves, line by line, or have a
   cryptographer do it.** Supplementary Appendix D and
   `security/secagg-privacy.md` were drafted with AI assistance. The one
   part of the argument that a tool checked, the counting lemmas, was wrong
   in the first version of the protocol: the model checker found an attack.
   The reviews reported below were AI-assisted and are not a substitute.
   The article says all of this; a referee will still expect that an author
   can defend every step.
2. **Read the new code before you put your names to it.** Commit `a2a192f`
   and its parent `45debc7` add about 6,100 lines: the core's key establishment, the dealer
   complaints, the known-answer tests and a new fuzz target. They are
   on `main` of the public implementation repository, which is one
   documentation-only commit (`9367a93`) ahead of the commit the article
   cites.
3. **Decide the venue with the hardware question in mind.** No number in the
   article comes from a microcontroller or a radio, and the article says so
   in the abstract, the ledger and the limitations. For a wireless sensor
   network venue a referee is likely to ask for at least one board
   measurement of the join and of one epoch. A security or
   applied-cryptography venue is less likely to. Hardware was out of scope
   for this revision by the authors' decision.

4. **Repeat the fuzz campaign, undisturbed.** It needs about 2 h 15 min on
   mains power with the lid open, and it helps to close other applications
   first:
   `caffeinate -ims scripts/run_fuzz_campaign.sh <checkout> <work> 3600 2 5`
   (the last argument runs five targets at a time, ten processes on twelve
   cores), then
   `scripts/fuzz_summary.py <work>/out data/fuzz <work>/src/fuzz/target/<triple>/release`
   and `make`. The generator computes the outcome and will refuse to build
   until the G25 row of the ledger, the three gate totals in
   `preamble.tex` and the fuzz passages say the same; its assertions on the
   archived campaign (search for "What the text says about this campaign"
   in `scripts/make_evidence.py`) must be updated with the new figures.
   Closing the lid puts the machine to sleep even under `caffeinate` once
   it is on battery, which is what invalidated the retry.

## Submission mechanics still open

- **Author data.** The title block keeps the personal e-mail addresses and
  has no ORCID identifiers, by the authors' choice. Most journals ask for an
  ORCID for the corresponding author at submission.
- **Template.** The article is in a plain single-column layout with
  numbered references. `paper/README.md` describes the conversion to a
  publisher class; `sn-jnl.cls` is not installed on this machine.
- **Archive.** A DOI archive (Zenodo or similar) of both repositories at
  the cited commits. The data availability statement promises one on
  acceptance.
- **Declarations.** Confirm the CRediT roles and the wording of the
  AI-assistance declaration against the target journal's policy. The
  declaration says that the assistant implemented code, drafted the proof
  and the model, and carried out the reviews the article reports.
- **Highlights** are drafted in `submission/highlights.md`.

## Gate ledger: what changed and why

| Gate | Revision 5 | Revision 6 | Evidence |
| --- | --- | --- | --- |
| G23 every seeded model fault rejected | **Fail**: one lifecycle mutant survived | Pass: 21 of 21 | `data/mutation/`; specification records the booted epoch, new invariant `NoBootBelowEpochCounter` |
| G25 fuzz campaign | **Fail**: interrupted | **Fail**: no crash or failed assertion in 2.13 billion executions; three of twenty processes stopped at timeouts when the host stalled | `data/fuzz/`, `data/environment.txt` |
| G37 mask-key establishment in the `no_std` core | **Fail** | Pass (host adapters) | `crates/garudanet-core/src/mask_keys.rs`; `backend/tests/core_mask_keys.rs`; `fuzz_core_mask_keys` |
| G38 known-answer vectors | new | Pass (vectors, not a validation) | `backend/tests/acvp_kat.rs`, `ascon_reference_kat.rs`; `data/kat-summary.txt` |
| G39 dealer that corrupts more pairs than may be faulty is named | new | Pass, with a stated gap below that bound | `backend/src/protocol.rs`, `rounds.rs`; benchmark case `faulty_dealer` |

Still failing: G24 (no refinement proof), G25 (fuzz campaign), G26 and G27
(hardware), G28 (independent audit, including review of the privacy proof
and of the code).

## What the article now leads with

The restructuring was made to put the strengths of the work first:

1. Post-quantum secure aggregation on standardised primitives only, with
   recovery that reveals one epoch and no long-lived key.
2. A privacy definition and proof, with the release rules model-checked and
   an attack found by the model checker against the authors' own
   simplification.
3. The whole sensor side in an allocation-free core that interoperates with
   the reference implementation.
4. Machine-checked analysis of the join and of crash recovery, tested by
   mutation.
5. Measured costs under an evidence discipline in which no number is typed
   by hand.

The findings subsection of the results lists what each method found that
passing tests had not. That list is the article's strongest methodological
claim and it is all documented in the supplement.

## Things a referee will raise

- **Host evidence for an embedded claim.** G33, G35, G36 and G37 pass with
  host stand-ins for the key stores, the signature service, the entropy
  source and the monotonic counter. The article marks them so everywhere.
- **The cost.** At the normative profile a sensor sends 120 frames and
  11,517 bytes per epoch and receives 140 frames and 13,431 bytes. The
  cluster uses 8.5% of a 300-second epoch at 250 kbit/s. One key
  establishment costs about 18 kB sent and 161 kB received, and the sensor
  with the lowest identifier needs 37 kB of static memory for it at 32
  members. Sub-clusters are named as the remedy and are not implemented.
- **No retransmission policy and no radio.** Loss behaviour is untested
  outside unit tests. The objects of key establishment are not yet carried
  on the framed link.
- **No measured baseline.** The only comparison is a computed classical
  join. The related-work table positions the design; it does not measure
  another implementation.
- **The proof** assumes static corruption, idealises two Ascon functions as
  independent random oracles, has no tight bound, and assumes roster and
  threshold are configured authentically.
- **A malicious sensor can bias the sum** and is not detected. A dealer is
  named only when more holders report it than may be faulty. At the
  normative profile a dealer that corrupts exactly 11 pairs fails the epoch
  (21 usable shares against a threshold of 22) and is not named (11 reports
  against a bound of 11). The article states this gap with these numbers.
- **Known-answer coverage of Ascon** from NIST's ACVP samples is 16 cases,
  because those samples are bit-oriented. The 3,139 reference vectors come
  from the crate authors' packaging, which is weaker provenance.
- **Model checking covers three to six sensors,** and nothing but tests
  connects either sensor implementation to the models. The recovery
  function that was aligned with the model is exercised by one benchmark
  case and is not wired to the storage layer. Two rounds of review each
  found a defect in it.
- **The fuzz gate fails**, twice in two revisions, for a reason the authors
  can only hypothesise (memory pressure with twenty sanitizer processes).
  The article says so and withdraws its earlier explanation.
- **AI assistance** is extensive and declared.

## Independent reviews of the code of this revision

The new code was reviewed adversarially twice, each time in a separate
AI-assisted session that was given the code and not the authors'
conclusions: once before commit `45debc7`, and once on that commit, which
led to commit `a2a192f`. The evidence was taken at `a2a192f`.

### First review

**No sequence of relay-chosen bytes was found** that makes the core install
a root, sign a bundle, confirm or finish where the reference sensor would
refuse. Byte formats and derivations were confirmed by inspection and by the
interoperability tests.

| Finding | Severity | What was changed |
| --- | --- | --- |
| The core installed each root as soon as it was derived, so an aggregation round could start on a partial or unconfirmed set; the rule against it was documentation only | Major (roster integrity and liveness; no loss of secrecy found) | Roots are staged behind the store, usable for key confirmation only, and committed by `finish` after the generation key is destroyed |
| A store or signer fault in mid-establishment left the state machine stuck with roots installed; `abort` did not check whose store it was given | Major to minor | Such a fault is fatal for the generation; `abort` clears staged roots and the key and refuses another sensor's store; a failed delivery can be retried |
| The gateway recorded a masked input whose attached complaint it refused | Minor | The two are accepted together or not at all |
| With a collusion bound of zero one sensor could have every other dealer named | Minor | The rule assumes at least one faulty sensor, sets aside a holder that reports more dealers than that, and leaves a lone complaint unresolved |
| The recovery function trusted the phase its caller reported and accepted a candidate at the same epoch | Minor | The hardware counter decides; the candidate must be the next generation at a later epoch with a fresh replay window; the result names the step still owed |
| The new fuzz target asserted less than its header said, and no seed reached its accepting branch | Minor | Rewritten: ciphertext and confirmation steps against host peers, equivocating keys, twelve seeds |
| Quarantine could leave fewer dealers than the threshold and was lifted silently by a restart | Note | Refused below the threshold; the restart behaviour is documented |
| The new lifecycle invariant covered two of three boot paths; the mutation script's invariant list was stale | Note | All three boot paths record the booted epoch; the script reads the list from the specification |
| Several tests asserted less than their names claimed | Test gaps | Corrected, and tests added for identifiers 63 and 64, for injected store and signer faults and for a host that receives a tampered core bundle |

### Second review, of the corrections

The second session reverted each correction in a scratch copy and confirmed
that a test fails (thirty mutations, one survivor, now covered). It
confirmed nine of the ten corrections as closed, found no assertion of the
new fuzz target that can fail, and reported the following.

| Finding | Severity | What was changed |
| --- | --- | --- |
| The project README said a dealer that fails an epoch "is no longer anonymous". A dealer that corrupts no more pairs than the fault bound is not named, and at the default profile that is enough to fail the epoch | Medium, documentation and claim | README, article, supplement and gate G39 now state the gap with its numbers |
| The corrected recovery function refused, and so stranded, a node whose crash fell between the counter write and the journal write | Medium for the claim; the function is exercised by one benchmark case | The counter alone chooses the state; the journal phase says what a roll-forward owes |
| A state machine left from an earlier attempt on the same store could commit or destroy a later attempt's staged roots (caller misuse, not reachable from the network) | Low | The store counts its generation keys and a state machine acts only on its own attempt; `finish` checks that the committed set is the roster |
| The fuzz seed named `truncated-advert` did not truncate | Low | Fixed, and a seed that extends was added |
| A relay that corrupts enough pairs addressed to one honest holder gets that holder set aside | Note | Documented in the code |

The corrections of the second review were not reviewed a third time. They
are covered by regression tests and by the fuzz campaign, which ran at
`a2a192f` and found no crash or failed assertion.

One AI-assisted review is not an audit. Gate G28 stays open.

## Earlier reviews

The review of the framed transport (revision 5) and of the privacy proof
(revision 4) are in the history of this file and summarised in the
supplement, sections S5 and Appendix D. Their findings are all corrected.
The major ones were a restarted gateway that reused downlink nonces, and
game hops in the first privacy reduction that were conditioned on events
the adversary decides later.
