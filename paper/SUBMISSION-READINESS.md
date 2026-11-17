# Submission readiness (revision 4, 2026-11-17)

## Verdict

**Closer, and not yet ready to submit as it stands.** Revision 3 could not be
submitted under its title because the code did not implement private
aggregation. That obstacle is gone: the implementation now does, and the
article's claims match its title. What stands between this revision and a Q1
submission is no longer a gap in the artefact. It is three things the authors
must do themselves, listed in the next section.

| | Revision 3 | Revision 4 |
| --- | --- | --- |
| Implementation commit | `6efa496` | `c98a5e6` |
| Claim gates | 33 | 36 |
| Passing | 23 | 29 |
| Failing | 10 | 7 |
| Aggregation claim | correctness only | sum privacy, written proof |
| Tests | 61 | 120 |
| Fuzz targets | 5 (2 defective) | 7 |

## What the authors must do before submitting

1. **Check the privacy proof yourselves, line by line.** Appendix
   `app:privacy` and `security/secagg-privacy.md` in the implementation were
   drafted with AI assistance. The one part of the argument that a tool
   checked, the counting lemmas, was wrong in the first version of the
   protocol: the model checker found an attack. Treat every other step as
   unverified until a cryptographer on the author team, or a colleague, has
   read it. An independent adversarial review was run for this revision and
   its findings are in the last section of this file.
2. **Cut the length.** The body is well over 20,000 words and the PDF runs to
   64 pages with appendices. Most journals in this area expect 8,000
   to 12,000 words. Candidates for an online supplement: the lemma tables,
   the mutant table, the negative-case table, the three design extensions,
   the lifecycle-model detail and the proof. A venue without a page limit is
   the alternative.
3. **Decide what to do about hardware.** No number in the article comes from
   a microcontroller or a radio. For a wireless-sensor-network venue a
   referee is likely to ask for at least one board measurement of the join
   and of one aggregation epoch. The article is honest about the absence;
   that does not make the absence acceptable to every venue.

## Gate ledger: what changed and why

| Gate | Revision 3 | Revision 4 | Evidence |
| --- | --- | --- | --- |
| G25 fuzz campaign | Pass, two harnesses repaired by a patch | Pass, committed code, seven targets | `data/fuzz/` |
| G29 pairwise mask roots | Fail | Pass | `backend/src/mask_keys.rs`, 9 tests |
| G30 epoch-scoped secrets | Fail | Pass | `returning_dropout_is_not_exposed_by_earlier_recovery` |
| G31 forged share detected | Fail | Pass | `shamir::reconstruct_verified`, `Aggregator::accept_release` |
| G32 privacy definition and proof | Fail | Pass (written proof) | Appendix `app:privacy` |
| G33 embedded core holds a join | Fail | Pass (host adapters) | `backend/tests/core_join.rs`, 11 tests |
| G34 release rules model-checked | new | Pass | `data/tla/secagg/`, 14 TLC runs |
| G35 aggregation rounds in the `no_std` core | new | **Fail** | host crate only |
| G36 aggregation objects in authenticated frames | new | **Fail** | only the masked input is framed |

Still failing from revision 3: G23 (one lifecycle mutant survives), G24 (no
refinement proof), G26 and G27 (hardware), G28 (independent audit, now
including review of the privacy proof).

## Things a referee will raise

- **The cost.** At the normative profile a sensor sends 7,508 bytes per epoch
  beyond a 77-byte reading and receives 8,791. One key establishment costs it
  about 18 kB sent and 161 kB received on average. The article reports this
  plainly and names sub-clusters as the remedy, but it does not implement or
  measure them.
- **No baseline.** There is no measured comparison with another secure
  aggregation implementation. The only comparison is a computed classical
  join.
- **The proof assumes static corruption and idealises Ascon** as a
  pseudorandom function and a random oracle.
- **A malicious sensor can bias the sum** and is not detected. This is stated
  as a non-goal.
- **The round has not run over a link.** Deals, echoes and releases cross
  their encodings in process (G36).
- **Model checking covers three to six sensors.**
- **AI assistance.** The declaration in `sections/10-declarations.tex` now
  says that the assistant implemented the aggregation changes and drafted the
  proof and the model. Confirm that the wording is accurate and that the
  target journal's policy permits it.

## Corrections made in this revision that are worth knowing about

- Revision 3 said pairwise seeds would fill a 64-kilobyte sensor at `n = 64`.
  That charged the whole cluster's seeds to one sensor. A sensor stores one
  32-byte root per peer: 2,016 bytes at `n = 64`.
- The first cost table written for the implementation's documentation counted
  only ciphertext deliveries as setup traffic received by a sensor and omitted
  the relayed advertisements, understating it by more than half. It was
  corrected in implementation commit `c98a5e6` before any evidence was taken.
- The implementation briefly had no roster-echo round, on the strength of a
  hand argument that it was redundant. TLC found an attack; the round was
  restored before the first commit. The article reports this as a result.

## Submission mechanics still open

- Confirm the CRediT roles and the AI-assistance declaration.
- ORCID identifiers and institutional email addresses.
- A DOI archive for the two repositories at the cited commits.
- Target journal and template; `paper/README.md` describes the conversion.
- Highlights are drafted in `submission/highlights.md`.

## Independent review of the privacy proof

An independent reviewer was given the appendix, the protocol description, the
Rust code and the TLA+ model, and was asked to attack them. It was not given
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
