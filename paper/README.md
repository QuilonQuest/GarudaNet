# GarudaNet research article

LaTeX source of the manuscript

> **GarudaNet: Post-Quantum Authenticated Secure Aggregation for Wireless Sensor
> Networks with Crash-Consistent Recovery and Evidence-Bounded Verification**

by Gokul Alex and Vishnu Vasudev, written from an end-to-end study of the
GarudaNet reference implementation (EPIC-PQ-WSN-2026-DD01). The compiled
article is `GarudaNet-PQ-WSN-SecAgg.pdf` in this directory (53 pages
including four appendices).

Revision 3 (2026-11-15) is written against implementation commit `6efa496`.
It adds a fuzz campaign and an audit of every design claim against the code.
The audit found that the aggregation layer is correct but not private as
implemented, and the article now says so: 10 of 33 claim gates fail. Read
[`SUBMISSION-READINESS.md`](SUBMISSION-READINESS.md) before submitting; see
also "What changed in revision 3" below.

## Layout

| Path | Content |
| --- | --- |
| `main.tex` | Preamble, title block, abstract, section inputs, bibliography |
| `sections/01-…` to `10-…`, `A-appendix.tex` | Manuscript body in reading order, then four appendices (lemma tables, mutants, negative cases, design extensions) |
| `SUBMISSION-READINESS.md` | Readiness verdict, the review findings with code locations, and the work required before submission |
| `submission/highlights.md` | Draft highlights |
| `figures/*.tex` | TikZ and pgfplots sources: architecture, join sequence, epoch state machine, lifecycle model, scaling, dropout recovery, wire costs |
| `references.bib` | 71 references; every DOI was checked against Crossref before inclusion |
| `scripts/make_evidence.py` | Regenerates every evidence-derived number, table body and plot table from `data/`, and asserts the exact quantities quoted in the text |
| `scripts/mutation_analysis.py` | Builds 21 single-guard mutants of the TLA+ and Tamarin models in a scratch directory and runs them |
| `scripts/run_fuzz_campaign.sh`, `scripts/fuzz_summary.py` | Run the fuzz campaign on a scratch clone and reduce its output to the archived summary |
| `data/environment.txt` | Toolchain, dependency versions, tools, machine, commands |
| `data/host-benchmark.json`, `data/bench/` | `garudanet-bench` report (run 1) and all ten process runs |
| `data/probe/` | Probe source and manifest, and raw timing samples of three process runs |
| `data/test-summary.txt` | `cargo test --workspace --all-features` (61 tests passing) |
| `data/formal/` | Tamarin proof logs, summaries, version and model SHA-256 digests |
| `data/tla/` | TLC logs for three profiles, Apalache logs to lengths 7, 8 and 10, digests; one archived earlier log |
| `data/mutation/` | Mutation results and the diff of every mutant, including the proposed strengthening of the specification |
| `data/fuzz/` | Campaign summary, tool versions, per-process log extracts, corpus digests, the harness patch, the seed generator, and `pre-repair/` evidence of the two harness defects |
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
scripts/fetch-apalache.sh && GARUDANET_APALACHE_LENGTH=10 scripts/run-tla-analysis.sh --with-apalache
```

The probe is a small crate that links the `garudanet` backend by path. Use
`data/probe/probe-Cargo.toml` as its `Cargo.toml` and `data/probe/probe-main.rs`
as `src/main.rs`, point the path dependency at the checkout, copy the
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

The first command clones the checkout into the work directory, applies
`data/fuzz/harness-fix.patch`, pins the fuzz build to the workspace lockfile,
generates seeds, runs all five targets concurrently (two processes each, one
hour per process) and exports source coverage. The second writes
`data/fuzz/fuzz-summary.json`. `make` then fails unless every process ran to
its budget, exited cleanly and left no crash artefact.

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

The body is about 22,000 words, which is long for most journals; see
`SUBMISSION-READINESS.md` for options. The manuscript is written in the single-column Springer Nature style
(numbered references in citation order with DOIs, `Fig.`/`Table` captions,
Declarations section). To port it to `sn-jnl.cls`, replace the title block in
`main.tex` with the class's `\author`/`\affil` macros and keep the section
files unchanged; for an Elsevier journal use `elsarticle` with `\input` of the
same section files.
