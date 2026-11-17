# GarudaNet research article

LaTeX source of the manuscript

> **GarudaNet: Post-Quantum Authenticated Secure Aggregation for Wireless Sensor
> Networks with Crash-Consistent Recovery and Evidence-Bounded Verification**

by Gokul Alex and Vishnu Vasudev, written from an end-to-end study of the
GarudaNet reference implementation (EPIC-PQ-WSN-2026-DD01). The compiled
article is `GarudaNet-PQ-WSN-SecAgg.pdf` in this directory (70 pages
including five appendices).

Revision 5 (2026-11-17) is written against implementation commit `95f61c1`
of <https://github.com/Epiisteme/GarudaNet>. That commit implements private
aggregation (sensor-to-sensor ML-KEM key establishment, epoch-scoped secrets,
verifiable shares, a pairwise roster echo), a sensor core that completes the
join and runs the aggregation rounds without allocation, and a framed
transport that carries every aggregation object in authenticated fragments.
The article claims sum privacy for the aggregation layer, with a written
proof, and 7 of 37 claim gates fail. Read
[`SUBMISSION-READINESS.md`](SUBMISSION-READINESS.md) before submitting; see
also "What changed in revision 5" below.

## Layout

| Path | Content |
| --- | --- |
| `main.tex` | Preamble, title block, abstract, section inputs, bibliography |
| `sections/01-…` to `10-…`, `A-appendix.tex` | Manuscript body in reading order, then five appendices (lemma tables, mutants, negative cases, the privacy definition and proof, design extensions) |
| `SUBMISSION-READINESS.md` | Readiness verdict, the review findings with code locations, and the work required before submission |
| `submission/highlights.md` | Draft highlights |
| `figures/*.tex` | TikZ and pgfplots sources: architecture, join sequence, epoch state machine, lifecycle model, scaling, aggregation epoch, wire costs |
| `references.bib` | 71 references; every DOI was checked against Crossref before inclusion |
| `scripts/make_evidence.py` | Regenerates every evidence-derived number, table body and plot table from `data/`, and asserts the exact quantities quoted in the text |
| `scripts/mutation_analysis.py` | Builds 21 single-guard mutants of the TLA+ and Tamarin models in a scratch directory and runs them |
| `scripts/run_fuzz_campaign.sh`, `scripts/fuzz_summary.py` | Run the fuzz campaign on a scratch clone and reduce its output to the archived summary |
| `data/environment.txt` | Toolchain, dependency versions, tools, machine, commands |
| `data/host-benchmark.json`, `data/bench/` | `garudanet-bench` report (run 1) and all ten process runs |
| `data/probe/` | Probe source and manifest (links both crates), and raw timing samples of three process runs |
| `data/test-summary.txt` | `cargo test --workspace --all-features` (176 tests passing), the run without the `pqc` feature (82), and the linter and formatter exit codes |
| `data/formal/` | Tamarin proof logs, summaries, version and model SHA-256 digests |
| `data/tla/` | TLC logs for three lifecycle profiles, Apalache logs to lengths 7, 8 and 10, digests; one archived earlier log |
| `data/tla/secagg/` | The fourteen TLC runs of the aggregation release-rule specification: six safe profiles, two reachability profiles and six mutants, with their configurations and digests |
| `data/mutation/` | Mutation results and the diff of every mutant, including the proposed strengthening of the specification |
| `data/fuzz/` | Campaign summary, tool versions, per-process log extracts, corpus digests and the seed generator |
| `data/gen/` | Generated: `evidence.tex` macros, plot tables, `evidence-summary.json` |
| `Makefile` | `make` regenerates `data/gen/` and builds the PDF |

No host or model result is relabelled as microcontroller, radio, energy or
side-channel evidence; those fields are `null` in the benchmark report and the
corresponding claim gates are reported as failing in the article.

## Building

```sh
make
```

Requirements: TeX Live 2023 or later with `biblatex`, `pgfplots`, `siunitx`,
`booktabs`, `tabularx`, `authblk`, `cleveref` and `microtype`, and `python3`
with `numpy` for the evidence generator. The bibliography uses the `bibtex`
backend of `biblatex`; a residual "rerun BibTeX" notice from that backend is
benign (all 71 references resolve in citation order).

## Reproducing the evidence

From a checkout of the GarudaNet implementation at the stated commit:

```sh
cargo test --workspace --all-features
cargo run --release -p garudanet --bin garudanet-bench -- --output host-benchmark.json
scripts/run-formal-analysis.sh
scripts/fetch-tla-tools.sh && scripts/run-tla-analysis.sh
scripts/run-secagg-model.sh
scripts/fetch-apalache.sh && GARUDANET_APALACHE_LENGTH=10 scripts/run-tla-analysis.sh --with-apalache
```

The probe is a small crate that links the `garudanet` backend and the
`garudanet-core` crate by path. Use
`data/probe/probe-Cargo.toml` as its `Cargo.toml` and `data/probe/probe-main.rs`
as `src/main.rs`, point the two path dependencies at the checkout, copy the
checkout's `Cargo.lock` next to the manifest, and run
`cargo run --release > run-N.json`. The mutation analysis is

```sh
python3 scripts/mutation_analysis.py <GarudaNet checkout> <scratch dir> data/mutation/mutation-results.json
```

It writes mutants only to the scratch directory and does not modify the checkout.

The fuzz campaign needs a nightly Rust toolchain and `cargo-fuzz` on `PATH`:

```sh
scripts/run_fuzz_campaign.sh <GarudaNet checkout> <work dir> 3600 2
python3 scripts/fuzz_summary.py <work dir>/out data/fuzz
```

The first command clones the checkout into the work directory, fuzzes it as
committed with the lockfile the fuzz package ships, generates seeds, runs all
nine targets concurrently (two processes each, one hour per process) and
exports source coverage. The second writes `data/fuzz/fuzz-summary.json`.
`make` fails if a crash, sanitizer, out-of-memory or leak artefact exists or
if a reported slow input does not re-execute quickly. It computes whether
the gate passes (every process to its budget, no timeout) and requires the
ledger row of G25 to say the same.

## What changed in revision 5

- **The implementation was changed again, and the article follows it.**
  Revision 4 left two gates failing: the sensor side of the aggregation
  rounds was not in the allocation-free core (G35), and only the masked
  input travelled in an authenticated frame (G36). Commit `95f61c1` of the
  implementation closes both. Both passes carry a qualifier: the evidence is
  from a host, with frames passed in process.
- **The rounds in the sensor core (G35).** The core now holds the sensor
  state machine, a link layer and a driver. A core sensor and the reference
  sensor produce the same deal, masked input, echoes and release byte for
  byte. At `n = 32` the rounds need 15,315 bytes of static memory, measured
  with `size_of` on a host.
- **Framed objects (G36).** Every object of an epoch travels in fragments of
  at most 97 bytes, each authenticated on its own. At `n = 32` a sensor sends
  120 frames and 11,517 bytes per epoch and receives 140 frames and 13,431
  bytes. The cluster figure rises to 798 kB per epoch, 8.5% of a 300-second
  epoch at 250 kbit/s, because the signed roster now goes to every survivor
  under its own link key.
- **A defect found by review.** An independent review of the new code found
  that a restarted gateway reused downlink nonces. Sensor and gateway now
  commit each epoch to a counter that survives a restart before they seal a
  frame for it. The article reports the finding as a result.
- **One new failing gate (G37).** The sensor side of mask-key establishment
  is still in the host crate only.
- **The fuzz gate fails at this commit (G25).** The campaign over nine
  targets found no crash and no violated harness property in 17.5
  processor-hours and 2.6 billion executions. Forty-six minutes in, the host
  changed from mains power to battery. Within four minutes libFuzzer wrote
  three timeout and six slow-unit reports for three targets, and three of
  eighteen processes stopped. All nine inputs re-execute in at most 5 ms.
  The gate admits no timeout, so it is reported as failing. The campaign was
  not repeated. The ledger has 37 gates, 30 passing and 7 failing.
- **Evidence regenerated at the new commit.** Tests (176), benchmark (16
  security cases, framed traffic, core memory), probe, and the full fuzz
  campaign over nine targets (see the previous item). The Tamarin, TLC and Apalache logs
  are kept: their inputs are byte-identical at the new commit.
- **Small changes to earlier numbers.** The share-delivery object now
  carries an 8-byte participant bitmap (4,844 bytes at `n = 32`, was 4,836).
  The masked-input frame is 82 bytes (was 77) because it carries a fragment
  header like every other object.

## What changed in revision 4

- **The implementation was changed, and the article follows it.** Revision 3
  reported that the aggregation layer was correct but not private. Commit
  `c98a5e6` of the implementation closes the five gates that said so (G29 to
  G33). The article's design, threat-model, implementation, results,
  limitations and conclusion sections are rewritten for the new protocol.
- **Privacy definition and proof (G32).** A new appendix defines sum privacy
  as a game and proves that a gateway colluding with `c` sensors learns only
  the honest survivors' sum when `2t > n + c`. The proof is written, not
  machine-checked. A seventh evidence class, `written-proof`, keeps it apart
  from tool-checked results.
- **A model of the release rules, and an attack (G34).** A second TLA+
  specification checks the proof's counting lemmas on six profiles and
  rejects six mutants. It refuted a simplification of the protocol that had
  been argued by hand: without the pairwise roster echo, three inconsistent
  rosters unmask a sensor that is asked for nothing.
- **Re-audit.** Two narrower gates were opened and fail: the sensor side of
  the aggregation rounds is not in the `no_std` core (G35) and the
  aggregation objects are not carried in authenticated frames (G36). The
  ledger has 36 gates, 29 passing and 7 failing.
- **Evidence regenerated at the new commit.** Tests (120), benchmark (13
  security cases), probe (rewritten for the new protocol: key establishment,
  per-sensor round costs, an epoch with dropouts, object sizes, the core's
  buffers), the full fuzz campaign over seven targets, and all proof and
  model-checking runs.
- **New cost results.** At `n = 32` a sensor sends 7,508 bytes per epoch
  beyond its 77-byte reading and receives 8,791; one key establishment costs
  it about 18 kB sent and 161 kB received on average.
- **Correction.** Revision 3 said the pairwise seeds would fill a 64-kilobyte
  sensor at `n = 64`. That charged the cluster's seeds to one sensor; a sensor
  stores 2,016 bytes of roots at that size.

## What changed in revision 3

- **Fuzz gate closed (G25).** Ten processor-hours over the five targets (535 million
  executions on the four structured targets, 5.9 billion on the shallow
  gateway-policy target) with
  no crash in library code. Two of the five harnesses were defective at the
  pinned commit (one does not compile, one panics in its own code) and were
  repaired by an archived three-line patch.
- **Design claims audited against the code.** Five failing gates were added.
  Pairwise mask seeds are assumed, not established (G29). Seeds are reused
  across the epochs of a rekey interval, which exposes a node that drops out
  and returns (G30). A forged recovery share is not detected (G31). No privacy
  definition is stated or proved (G32). The `no_std` core cannot hold a join
  object (G33). The article now claims correctness of aggregation and not
  input privacy.
- **Overclaims corrected** in the abstract, introduction, threat model, design,
  results and conclusion: the cost of a forged M1, the 2t > n argument, the
  roster rule, the "commitment", the group ratchet, post-compromise security,
  the positioning table, and the scope of the symbolic lemmas (23 universal,
  10 existence; 9 of the universal lemmas are falsified by a mutant).
- **New quantitative baseline.** The join is 31 times a classical join of the
  same structure (computed from parameter sizes, not measured).
- **Structure.** Seven reference tables and the three design extensions moved
  to appendices; the claim ledger has 33 gates; nine references added;
  CRediT and AI-assistance declarations added for the authors to confirm.

## What changed in revision 2

- **New material:** the single-use ephemeral ML-KEM key and protected KEM store;
  a formal-models section (three Tamarin theories, the TLA+ specification,
  model-to-code correspondence and two documented divergences); results for the
  33 lemmas, three exhaustive TLC profiles and a bounded Apalache check; a
  mutation analysis of the models; dropout-recovery measurements; six evidence
  classes and a 28-gate claim ledger (22 pass, 6 fail).
- **Findings added by this revision's analysis:** one of 21 seeded model faults
  (an epoch rollback at boot) is undetected by the committed TLA+ invariants
  because the booted epoch is not a model variable; a strengthened
  specification that records it is archived in `data/mutation/mutants.diff`.
  The implementation's fail-closed recovery after the counter advance keeps
  every safety invariant but loses three liveness properties, while the
  modelled roll-forward keeps both. The rekey theory proves a three-message
  exchange that the implementation does not use.
- **Corrected measurement protocol:** in revision 1 the probe resolved newer
  dependency versions than the repository lockfile and used the default
  release profile, and it signed one fixed message repeatedly. It is now
  pinned to the lockfile and the workspace profile, signs a different message
  per iteration, records raw samples, and runs as three processes; the
  benchmark runs as ten. All timings were re-measured and several differ from
  revision 1 (for example the join is 1.64 ms, and ML-DSA-65 signing 283 µs).
  Wire sizes are unchanged.

## Adapting to a journal template

The body is about 24,000 words, which is long for most journals; see
`SUBMISSION-READINESS.md` for options. The manuscript is written in the single-column Springer Nature style
(numbered references in citation order with DOIs, `Fig.`/`Table` captions,
Declarations section). To port it to `sn-jnl.cls`, replace the title block in
`main.tex` with the class's `\author`/`\affil` macros and keep the section
files unchanged; for an Elsevier journal use `elsarticle` with `\input` of the
same section files.
