# Submission readiness (revision 3, 2026-11-15)

**Verdict: not yet ready for a Q1 submission under the current title.** The
manuscript is now accurate about what the artefact does, and that accuracy is
what exposes the gap: the implementation does not yet provide the private
aggregation that the title promises. Ten of thirty-three claim gates fail.
Five of them were found in this revision by auditing each design claim against
the code, and four of those five concern the aggregation layer.

This file records how that verdict was reached, what this revision changed,
and what has to happen before submission.

## How the verdict was reached

1. An independent referee-style review of revision 2 against the implementation
   at commit `6efa496`. Every finding used below was then re-checked against the
   source file and line it cites.
2. A fuzz campaign over the five cargo-fuzz targets (the open gate G25).
3. A rebuild of every number from the archived evidence.

## What the review found, and where the paper now says so

| Finding | Where in the code | Gate | Paper section |
| --- | --- | --- | --- |
| Pairwise mask seeds are never established between sensors. `derive_pairwise_seed` has no caller; the harness installs constant seeds and distributes shares itself. | `backend/src/join.rs`, `backend/src/demo.rs` | G29 (fail) | 3.2, 4.4, 8 |
| Seeds live for a rekey interval, the per-epoch mask is `XOF(seed, "pm", epoch)`, and the gateway reconstructs seeds every epoch. A node that drops out once and returns is exposed for the rest of the interval. | `backend/src/crypto.rs` (`expand_mask`), `backend/src/aggregation.rs` (`unmask`) | G30 (fail) | 3.2, 4.4, 8 |
| A forged Shamir share is not detected. `wrong_share_rejected_during_reconstruction` asserts `Ok` with a wrong secret; `missing_edge_fail_closed` asserts `Ok` with a wrong aggregate. | `backend/src/aggregation.rs` tests | G31 (fail) | 4.4, 5.3, 8 |
| No privacy definition, collusion bound or proof. The roster is signed by the aggregator alone; `2t > n` is below the two-thirds regime of the literature. | `backend/src/protocol.rs`, `backend/src/config.rs` | G32 (fail) | 3.2, 8 |
| The `no_std` core cannot hold a join: 2,048-byte reassembly and certificate bounds against a 9,374-byte M2. | `crates/garudanet-core/src/lib.rs` | G33 (fail) | 3.1, 8 |
| Each unauthenticated M1 costs the gateway one ML-DSA-65 signature and three verifications. | `backend/src/pqc_join.rs` | text | 4.2, 8 |
| Signing is deterministic ML-DSA; journal and slot tags are compared with `!=`. | `backend/src/pqc.rs`, `backend/src/persistence.rs` | text | 4.1, 8 |
| The group key schedule uses a static root; approvals are counted, not authenticated; `crypto::ratchet` is dead code. | `backend/src/research.rs`, `backend/src/crypto.rs` | G11 qualified | 4.6, 8 |
| Ten of 33 lemmas are existence lemmas, each theory has one identity per role, and only 9 of 23 universal lemmas are falsified by a mutant. The "post-compromise" lemmas show session independence, not healing. | `security/model/*.spthy` | text | 6.4, 7.4, 8 |
| The replay model-checking profile has a two-value sequence space. | `security/tla/GarudaNetReplay_3.cfg` | text | 6.4 |

## The fuzz gate (G25): now passing

- Two of the five harnesses were defective at `6efa496`. `fuzz_journal_recover`
  does not compile. `fuzz_fragment_reassembly` panics in its own code on any
  input whose last chunk is one byte. Evidence is in
  [`data/fuzz/pre-repair/`](data/fuzz/pre-repair/).
- The fuzz package has no lockfile, so it links newer dependency versions than
  the gateway. The provenance command names no target and passes an option
  `cargo fuzz` does not accept.
- With a three-line harness patch
  ([`data/fuzz/harness-fix.patch`](data/fuzz/harness-fix.patch)) and the build
  pinned to the workspace lockfile, the campaign ran ten processor-hours (535 million executions on the
  four structured targets and 5.9 billion on the shallow gateway-policy target) with
  no crash, sanitizer report, timeout or out-of-memory condition.
- The pass covers panic-freedom and memory safety of five parsing surfaces. It
  is not evidence of functional correctness; see the limits listed in the
  paper's Section 7.5.

Reproduce with `scripts/run_fuzz_campaign.sh` and `scripts/fuzz_summary.py`
(see [`README.md`](README.md)). The implementation checkout is never modified.

## Work required before a Q1 submission

In the implementation repository, in priority order:

1. **Establish pairwise seeds with a post-quantum exchange** (G29), or relay
   them through the gateway under end-to-end authenticated encryption, and
   implement share transport. Measure the bytes: 496 pairs at n = 32.
2. **Make masks fresh per epoch** (G30): fresh seeds and shares every round, or
   a Flamingo-style per-round derivation from keys that are never reconstructed.
3. **Make shares verifiable** (G31): verifiable secret sharing or seed
   commitments checked at reconstruction. Rename or rewrite the two tests whose
   names contradict their assertions.
4. **State and prove the privacy of the round** (G32), with a collusion bound
   and a survivor-side consistency rule for the roster. Raise the adaptive
   policy's threshold floor accordingly.
5. **Size the `no_std` core for the join** (G33).
6. Apply the fuzz harness patch, commit a `fuzz/Cargo.lock`, and correct the
   provenance command.
7. Small hardening changes: hoist the gateway self-checks out of the per-M1
   path and add a rate limit; use hedged ML-DSA signing; compare tags in
   constant time; consider ML-KEM-768.
8. From revision 2, still open: the boot-epoch invariant in the TLA+ model
   (`data/mutation/mutants.diff`), the fail-closed versus roll-forward recovery
   rule, and the unimplemented compact rekey exchange.

Evidence that only hardware or third parties can supply (G26, G27, G28) stays
open; a referee will ask at least for Cortex-M4 cycle counts.

## Two ways to get to a submission

- **Narrow the paper to what is demonstrated now.** A paper on the
  post-quantum authenticated join, the verified key lifecycle, crash-consistent
  state, the two formal layers with mutation analysis, and the fuzz campaign is
  defensible today. The aggregation layer would be described as arithmetic
  with assumed seeds, or left for a second paper. This needs a new title and
  roughly half the current length.
- **Close G29 to G32 first** and submit under the current title.

## Submission mechanics still open

- **Length.** The body is about 22,000 words including tables (41 pages single
  column) plus four appendices. Most journals expect 8,000 to 12,000 words.
- **Template.** The source uses the plain `article` class. Port to the target
  journal's class once the journal is chosen.
- **Abstract.** 250 words, at the usual limit.
- **Declarations to confirm by the authors.** The CRediT roles and the
  declaration of AI assistance in `sections/10-declarations.tex` were drafted
  for you and must be checked and edited before submission.
- **Author details.** ORCID identifiers and institutional e-mail addresses.
- **Archive.** A DOI for the evidence snapshot (for example Zenodo) and a
  public URL for the implementation.
- **Baseline.** The classical-join comparison in Section 7.6 is computed from
  parameter sizes, not measured. A measured classical suite and literature
  Cortex-M4 cycle counts would strengthen it.
- **Highlights.** A draft is in [`submission/highlights.md`](submission/highlights.md).
