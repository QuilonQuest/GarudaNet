# GarudaNet research article

LaTeX source of the manuscript

> **GarudaNet: Post-Quantum Authenticated Secure Aggregation for Wireless Sensor
> Networks with Crash-Consistent Recovery and Evidence-Bounded Verification**

by Minsha Mansoor, Shamna H R, Vishnu Vasudev and Gokul Alex, written from an end-to-end study of the
GarudaNet reference implementation (EPIC-PQ-WSN-2026-DD01). One compiled
document is tracked in this directory, and it is the only PDF in the
repository:

- `GarudaNet-PQ-WSN-SecAgg.pdf`, the article with its supplementary sections
  in one document (35 pages: the article and declarations on pages 1 to 25,
  supplementary sections S1 to S7 on pages 25 to 33, references on pages 33
  to 35).

`supplement.tex` is the extended technical report from which the
supplementary sections are condensed (82 pages when built with
`make report`: the full design, the methodology, every result table, the
lemma tables, the mutants, the negative cases and three design
extensions). Its PDF is not tracked; `.gitignore` keeps a rebuilt copy out.

Revision 14 (2026-12-13) brings the supplement into the article as seven
condensed sections, in 35 pages, and changes no result; see "What changed
in revision 14" below.
Revision 13 (2026-12-08) condenses the article from 34 pages to 28 and
changes no result. Revision 12 is written against implementation commit `1e5830c`
of <https://github.com/Epiisteme/GarudaNet>, the commit of every measurement,
and reports a later commit, `1787b41`, that closes what a second review
found and at which only the tests were run. Revision 9 added two optional
mechanisms, certificates certified in a Merkle batch over Ascon-Hash256 and
generation keys committed in the certificate; revision 10 lays the batch out
by cluster. Tests, benchmark, probe, the classical baseline and the Tamarin
theory of the join under an anchor were run at that commit. The fuzz
campaign, the other model-checking logs and the mutation analysis are those
of commit `a2a192f` and have not been repeated on the two changes made since.
The whole sensor side, join, pairwise key establishment and aggregation
rounds, runs in an allocation-free core; every aggregation object travels in
authenticated fragments; the lifecycle model rejects every seeded fault; the
primitives reproduce published known-answer vectors; and a faulty dealer is
named. The article claims sum privacy for the aggregation layer, with a
written proof. Five of 43 claim gates fail: hardware (two), an independent
audit, a refinement proof, and the fuzz gate, whose campaign found no defect
and stalled before its budget. Read
[`SUBMISSION-READINESS.md`](SUBMISSION-READINESS.md) before submitting; see
also "What changed in revision 13" and the sections after it below.

## Layout

| Path | Content |
| --- | --- |
| `main.tex`, `article/00-…` to `09-…` | The article: abstract, introduction, related work, model, protocol, security analysis, implementation and method, results, discussion, conclusion |
| `supplement.tex`, `sections/03-…` to `08-…`, `A-appendix.tex` | The supplementary material, numbered with the prefix S, and its five appendices |
| `sections/10-declarations.tex` | Declarations, printed at the end of the article |
| `preamble.tex`, `titleblock.tex` | Packages and macros shared by both documents; title, authors and affiliations |
| `SUBMISSION-READINESS.md` | Readiness verdict, the review findings with code locations, and the work required before submission |
| `submission/highlights.md` | Draft highlights |
| `figures/*.tex` | TikZ and pgfplots sources: architecture, join sequence, epoch state machine, lifecycle model, scaling, aggregation epoch, wire costs |
| `references.bib` | 71 references; every DOI was checked against Crossref before inclusion |
| `scripts/make_evidence.py` | Regenerates every evidence-derived number, table body and plot table from `data/`, and asserts the exact quantities quoted in the text |
| `article/S1-model.tex` to `article/S7-proof.tex` | The supplementary sections S1 to S7, input by `main.tex` after the declarations |
| `data/hardening/test-summary.txt` | Test log of implementation commit `1787b41`, which closes what the second review found; no measurement was taken at it |
| `scripts/mutation_analysis.py` | Builds 21 single-guard mutants of the TLA+ and Tamarin models in a scratch directory and runs them; reads the list of invariants from the specification |
| `scripts/run_fuzz_campaign.sh`, `scripts/fuzz_summary.py` | Run the fuzz campaign on a scratch clone and reduce its output to the archived summary |
| `data/environment.txt` | Toolchain, dependency versions, tools, machine, commands |
| `data/host-benchmark.json`, `data/bench/` | `garudanet-bench` report (run 1) and all ten process runs |
| `data/probe/` | Probe source and manifest (links both crates), and raw timing samples of three process runs |
| `data/test-summary.txt` | `cargo test --workspace --all-features` (286 tests passing), the run without the `pqc` feature (121), and the linter and formatter exit codes |
| `data/baseline/` | The classical baseline: raw samples and sizes of three process runs of `garudanet-baseline`, its test log (31 tests), the timeline of the timing runs and its line count |
| `data/previous/` | Medians of the aggregator's work before commit `9941544`, taken from revision 7's evidence summary, for the before-and-after statement |
| `data/kat-summary.txt`, `data/loc.txt` | Tallies of the known-answer tests per algorithm and mode; source line counts per path |
| `data/formal/` | Tamarin proof logs, summaries, version and model SHA-256 digests |
| `data/tla/` | TLC logs for three lifecycle profiles, Apalache logs to lengths 7, 8 and 10, digests of the specification and configurations |
| `data/tla/secagg/` | The fourteen TLC runs of the aggregation release-rule specification: six safe profiles, two reachability profiles and six mutants, with their configurations and digests |
| `data/mutation/` | Mutation results and the diff of every mutant |
| `data/fuzz/` | Campaign summary, tool versions, per-process log extracts, corpus digests and the seed generator |
| `data/gen/` | Generated: `evidence.tex` macros, plot tables, `evidence-summary.json` |
| `Makefile` | `make` regenerates `data/gen/`, builds the supplement and then the article, which cites the supplement's sections and tables through `xr` |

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
benign (all references resolve in citation order). `main.tex` is one
self-contained document and compiles on its own in any LaTeX engine
(pdflatex, bibtex, pdflatex twice); it reads nothing from the build of
`supplement.tex`. `make report` builds the extended report.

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
scripts/run_fuzz_campaign.sh <GarudaNet checkout> <work dir> 3600 2 5
python3 scripts/fuzz_summary.py <work dir>/out data/fuzz <work dir>/src/fuzz/target/<triple>/release
```

The first command clones the checkout into the work directory, fuzzes it as
committed with the lockfile the fuzz package ships, generates seeds, runs the
ten targets (two processes each, one hour per process) and exports source
coverage. The last argument is the number of targets run at a time; without
it all ten run at once, which is how the archived campaign ran and stalled.
The second command writes `data/fuzz/fuzz-summary.json` and re-executes
every reported slow or timed-out input against the fuzz binaries.
`make` fails if a crash, sanitizer, out-of-memory or leak artefact exists or
if a reported slow input does not re-execute quickly. It computes whether
the gate passes (every process to its budget, no timeout) and requires the
ledger row of G25 to say the same.

## What changed in revision 14

The article and the supplement are now one document of 35 pages. Nothing
was measured and no result changed.

- **Seven supplementary sections** follow the declarations, in smaller
  type: S1 system model, threat model and evidence classes; S2 protocol
  design in detail; S3 implementation and measurement methodology; S4
  formal models; S5 results in detail, with the complete ledger of 43
  gates; S6 limitations; S7 the definition and proof of sum privacy, with
  its three lemmas and the sequence of games. They are about 6,800 words,
  condensed from the 82-page report.
- **Every pointer resolves inside the document.** "Supplementary Section",
  "Supplementary Table" and "Supplementary Fig." are now ordinary
  cross-references, so `main.tex` needs neither `xr` nor
  `supplement-labels.aux`, and both are gone.
- **What the condensed sections carry in full:** the claim ledger, the
  evidence classes, the table of an epoch's objects, the figure of the
  committed keys, the host timings, the two memory tables and the proof.
- **What stays only in the extended report:** the lemma tables of the four
  theories, the list of 21 seeded faults, the list of negative cases, the
  tables of model-checking and fuzz runs, the baseline tables beyond those
  of the article, and the three extensions. The supplementary sections say
  so in their first paragraph.
- **References** are set in two columns and list at most four authors;
  there are 63, five of them cited only from the supplementary sections.
- `scripts/make_combined.py` is removed; there is nothing left to join.

## What changed in revision 13

The article is condensed: 28 pages where it was 34, about 13,000 words
where it was about 15,300. No result, caveat or reference was removed from
the work; what left the article is in the supplement and the article points
to it.

- **Moved to the supplement by reference.** The figure of committed
  generation keys, the table of an epoch's objects and frames, the table of
  host timings and the table of the core's memory. The article keeps their
  key figures in the text.
- **Merged.** The claims table has 12 grouped rows in place of 20. The
  subsection "What the analyses found" is one paragraph of the discussion,
  and the supplement's synthesis now names every finding it lists.
- **Tightened.** Every section, most of all the protocol, the results and
  the discussion, where the same limits were stated more than once.
- **Unchanged.** The abstract, the four remaining figures, the parameter
  table, the positioning table, the theorem and proof sketch, all 58
  references and every number.
- `SUBMISSION-READINESS.md` says what would go next for a journal with a
  tighter limit, and what that would cost.

## What changed in revision 12

No measurement was taken. Two separate AI-assisted sessions, neither given
the authors' conclusions, read the work: one read the article as a journal
referee would, the other read the newest code a second time.

- **Statements that were wrong or stale are corrected.** The article said
  the fuzzed and model-checked code was identical to the measured code,
  which has not held since revision 9. The abstract, introduction and
  security section said three Tamarin theories and 33 lemmas where the
  results had four and 44. The lemmas of the fourth theory are now
  tabulated in the supplement.
- **Claims are worded as what they are.** The privacy proof is "a written
  proof, not machine-checked", in the classical random-oracle model, of the
  signed form. Reviews by separate sessions of an AI assistant are no
  longer called independent. Sizes of the join and of key establishment are
  labelled as object bytes, not bytes on the air.
- **Missing definitions and assumptions are added.** What the hash-based
  forms assume and what security level they give; what the platform must
  provide (key store, monotonic counter, health-tested randomness, hardware
  key); how a generation relates to a rekey; the key derivation function;
  the anchor before its first use.
- **Symbols no longer collide.** Subtree height is l and the chain exponent
  m, in text, figures and tables.
- **The abstract** is about 250 words, down from about 385.
- **A second review of the hash-based mechanisms** found no forged
  acceptance and no disagreement between the two implementations, and five
  weaknesses that implementation commit `1787b41` closes without changing
  an encoded object. Its test log (290 tests) is in `data/hardening/`. The
  benchmark, probe and baseline were not repeated at it, so every figure is
  still that of `1e5830c`. The corrections of this second review are not
  themselves reviewed.
- **Not done.** No clean timing run (the host was busy), no fuzz campaign
  on any code since `a2a192f`, no hardware. `SUBMISSION-READINESS.md` lists
  what is left to the authors.

## What changed in revision 11

No change to the implementation or to the evidence; the article is written
against the same commit, `1e5830c`. This revision is about how the single
article reads.

- **Diagrams.** The system overview (Fig. 1) was out of date and is
  corrected: it said seven fuzz targets, 36 gates and three Tamarin
  theories. Three figures are new: the life of a sensor in four phases with
  what each yields and costs (Fig. 2), a batch of certificates laid out by
  cluster with its anchors and proofs (Fig. 3), and committed generation
  keys from seed chain to advertisement (Fig. 4). The last two are also in
  the supplement's design section.
- **A parameter table** (Table 2) collects the normative profile and the
  sizes the text refers to. Its rows are generated by
  `scripts/make_evidence.py` from sizes the script asserts.
- **References.** Seven added, each checked against its publisher's or
  archive's record: Certificate Transparency (RFC 9162) for the separation
  of leaves and nodes, Lamport's hash chain, Bellare and Yee on forward
  security, SP 800-208 on stateful hash-based signatures, and two
  post-quantum secure aggregation proposals of 2026 for federated
  learning, which the related work says are known from their abstracts
  only and are not compared against.

## What changed in revision 10

- **A batch laid out by cluster (G43, new).** The authority places each
  cluster, its sensors and their gateway, in one aligned subtree of the
  batch's tree. A device derives the anchor of its cluster from its own
  certificate and proof.
- **What it saves.** Under the cluster's anchor a proof is 194 bytes
  against 322, so the join is 11,158 bytes against 11,414: two percent,
  and no faster. The certificates of a 32-sensor cluster are 43,680 bytes
  when a sensor is given the cluster whole and needs no proofs, against
  53,952 with whole proofs and 149,536 with signatures. How a sensor
  obtains them is outside the protocol, so that saving is in what a
  deployment delivers and not in a measured exchange.
- **What it adds that is not a saving.** A certificate of another cluster
  of the same batch does not verify under a cluster's anchor. Certificates
  have no cluster field, so the signature form and the batch's root accept
  any device of the batch with the right role.
- **A transcript change.** The digest of a certificate in the
  key-establishment transcript now covers what the authority certified and
  not the evidence, so that sensors holding a certificate in different
  forms agree. No byte on the wire changed.
- **Reviewed before measuring.** An independent AI-assisted review of the
  first version found no way to get an uncertified device accepted. It
  found that device identifiers had to be unique in the whole batch, which
  made a batch of several clusters unusable for key establishment, and
  smaller gaps in tests, in the core and in the measurement. All are
  corrected. A second review, in revision 12, covered the corrections.
- **Not done.** No symbolic model of cluster anchors and no fuzz campaign.
- **Evidence.** Everything was re-run at `1e5830c` from a fresh clone, on
  mains power with the host heavily loaded (`data/environment.txt`), so
  timings differ from revision 9's by up to a seventh (key establishment
  with signatures reads 167 ms where revision 9 read 194). One probe set
  disagreed with the baseline program beyond the script's limit and was
  repeated. The ledger has 43 gates,
  38 passing and 5 failing.

## What changed in revision 9

- **Hash-based certificates (G41, new).** The provisioning authority hashes
  the certificates of a batch into one Merkle tree over Ascon-Hash256; a
  device holds the 33-byte root in place of the authority's 1,952-byte
  ML-DSA-65 key, and a certificate carries a 322-byte proof (batch of 1,024)
  where it carried a 3,309-byte signature. The join is 11,414 bytes against
  17,351, 34 percent less.
- **Committed generation keys (G42, new).** A sensor's certificate can commit
  to its ML-KEM keys for 256 generations, drawn from a one-way chain of
  seeds. An advertisement is then 1,081 bytes against 3,229. At 32 sensors
  a sensor receives 94,814 bytes in key establishment against 161,402, 41
  percent less, sends 12 percent less, and the roster's establishment takes
  104 ms against 194 ms on the host.
- **The saving is in bytes more than in time.** The join's time falls by 6
  percent. A proof is checked about four times faster than the ML-DSA
  verification it replaces on the host, not orders of magnitude.
- **What is given up, stated in the article.** A batch is fixed when issued.
  A sensor with committed keys does not recover from an unnoticed copy of
  its seed, and an active relay can use up its committed generations.
- **A defect found by review before any figure was taken.** A committed
  sensor accepted a bundle replayed from an abandoned attempt and could be
  made to finish a generation alone. A value drawn per attempt, covered by
  every bundle signature, closes it. The same review found no forged
  acceptance and no difference between the two implementations in about
  25,000 randomised cases, and six smaller defects, all corrected.
- **A fourth Tamarin theory.** The join under a Merkle anchor: 11 lemmas,
  against an attacker that owns a certificate of the same batch. Key
  establishment is in none of the symbolic theories.
- **Not done.** No fuzz campaign on the new code; no hardware; the
  corrections after the review were reviewed a second time only in
  revision 12.
- **Evidence.** Tests (277), benchmark, probe and baseline were re-run at
  `d795ee0` from a fresh clone, on battery power with the host busy
  (`data/environment.txt`). Timings of quantities that did not change are a
  few percent to a tenth higher than in revision 8 for that reason; sizes
  and counts are unaffected. The ledger has 42 gates, 37 passing and 5
  failing.

## What changed in revision 8

- **The gateway is no longer eleven times slower than the classical one.**
  Revision 7's baseline showed GarudaNet's gateway at 11.7 ms per
  fault-free epoch at 32 sensors against 1.0 ms. The cause was an
  inefficiency of the implementation: it ran 352 Lagrange interpolations
  per epoch, each recomputing coefficients that depend on the holders'
  identifiers alone, and it hashed every released share against its
  commitment twice. The aggregator now computes the coefficients once per
  finalization and checks each share once, on arrival.
- **Figures at 32 sensors.** Finalization fell from 10.1 ms to 0.16 ms and
  share verification from 0.82 ms to 0.46 ms. The gateway's whole epoch is
  1.5 ms against the classical 1.0 ms with every sensor present, and 1.5 ms
  against 5.4 ms with ten dropouts. More than a third of the 1.5 ms is two
  ML-DSA-65 signatures.
- **No message and no check changed.** A forged share is refused and
  attributed on arrival, every surplus share is checked against the
  interpolated polynomial, and each reconstructed secret is checked against
  the dealer's commitment, as before.
- **Reviewed before measuring.** An independent AI-assisted review ran the
  old and the new aggregator side by side on 66,000 share-level cases and
  4,048 aggregator scenarios and found no difference through the
  aggregator. It found an overclaiming comment, a public function that had
  become more lenient on unvalidated input, and two untested checks. All
  are corrected.
- **Evidence.** Tests (232), benchmark, probe and baseline were re-run at
  `9941544`. The timing runs were taken on battery power with two of the
  user's own processes running; every quantity the change does not touch
  agrees with its earlier value within three percent (the join apart,
  whose time depends on the keys drawn), and
  `data/environment.txt` records the conditions and one discarded probe
  set. The fuzz campaign was not repeated.

## What changed in revision 7

- **A measured baseline (G40, new).** Earlier revisions had one comparison,
  a classical join computed from parameter sizes. The implementation now
  carries a separate crate, `baseline/`, with the classical counterparts:
  the join and pairwise key establishment with X25519 and Ed25519 on
  GarudaNet's own encoders, and the secure aggregation protocol of Bonawitz
  et al. as published. One program measures both sides alternately in one
  process. GarudaNet has no classical suite and gains none.
- **What it shows, at 32 sensors.** The measured classical join is 556
  bytes, the figure previously computed. The suite multiplies the join by
  31 and key establishment by 24 (sent) and 41 (received), once per
  generation. Per epoch a GarudaNet sensor sends 1.9 times the bytes of the
  classical protocol (11,517 against 5,987), receives the same within two
  percent, and computes about a quarter as much on the host (0.51 ms
  against 2.15 ms), because one signature verification is the only
  public-key operation left in its epoch.
- **Reviewed for fairness before measuring.** An independent AI-assisted
  review found the baseline faithful and correct and found four ways in
  which a first measurement flattered GarudaNet's computation. All were
  corrected: the classical libraries are built without overflow checks and
  with batch verification, every join repetition uses fresh identities, and
  the link's cost is measured apart. The sensor-computation ratio fell from
  about 7 to 4.3.
- **Nothing of revision 6 was re-run in revision 7.** `git diff a2a192f
  f2f9025` is empty for the implementation, its models and its fuzz targets.
- The ledger has 40 gates, 35 passing and 5 failing. The fuzz gate (G25) is
  unchanged and still fails.

## What changed in revision 6

- **The article was restructured for submission.** One 70-page document
  became an article of about 10,700 words and a supplement. The article
  leads with the contributions: post-quantum secure aggregation with
  epoch-scoped recovery, a privacy definition and proof with a
  model-checked core, the whole sensor side in an allocation-free core,
  machine-checked analysis of the join and of crash recovery, and measured
  costs under the evidence discipline. The supplement keeps every table and
  the full ledger. Related work gained a positioning table.
- **Key establishment in the sensor core (G37 closed).** The sensor side of
  pairwise mask-key establishment now runs without allocation, behind a
  key-store and a directory interface. Peer keys are not stored. At 32
  members the sensor with the lowest identifier needs 37,031 bytes of static
  memory for it, most of it the 26,300-byte bundle.
- **The lifecycle model rejects every seeded fault (G23 closed).** The
  specification records the booted epoch and the counter it was checked
  against, with a new invariant, and all 21 mutants are rejected.
- **Known-answer tests (G38, new).** 481 NIST ACVP cases for ML-KEM-512 and
  ML-DSA-44/65 and 3,139 byte-oriented Ascon reference vectors pass against
  the locked crates. This is not a validation.
- **A faulty dealer is named (G39, new).** Holders report unusable share
  pairs with their masked input; the aggregator names a dealer reported by
  more holders than may be faulty and leaves a lone complaint unresolved.
- **Recovery rolls forward.** The mutation analysis had shown that failing
  closed after the counter advance strands a node. The recovery function is
  now decided by the hardware counter, as the model is.
- **Defects found by review.** An independent review of the new code found,
  among other things, that the core's roots were usable before key
  establishment had finished. They are now staged until it has. The
  article and `SUBMISSION-READINESS.md` list every finding.
- **The fuzz campaign.** The gate (G25) fails again. The campaign at
  `a2a192f` over ten targets ran 2.13 billion executions in 19.2
  processor-hours with no crash and no failed assertion. Forty minutes in,
  the host stalled for five minutes; libFuzzer wrote three timeout and six
  slow-unit reports and three of twenty processes stopped. All nine inputs
  re-execute in at most 5 ms. The host was on mains power throughout, so
  the explanation revision 5 gave for the same failure, the switch to
  battery, is withdrawn. The gate was not relaxed. The campaign script can
  now run the targets in batches; a retry on that schedule was lost when
  the host slept. The ledger has 39 gates, 34 passing and 5 failing.
- **Evidence regenerated at the new commit** from a fresh clone: tests
  (220), benchmark (17 security cases, core memory for rounds and key
  establishment), probe, known-answer tallies, TLC, Apalache, mutation and
  the fuzz campaign. The Tamarin proofs and the aggregation-model runs were
  kept; their model digests were compared with the files at `a2a192f`.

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

The article body is about 14,300 words as of revision 11 (10,700 in revision 6), near the upper end of the range most journals in
this area accept, and the supplement carries the rest. Both are written in
the single-column Springer Nature style (numbered references in citation
order with DOIs, `Fig.`/`Table` captions, a Declarations section). To port
the article to `sn-jnl.cls`, replace `titleblock.tex` with the class's
`\author`/`\affil` macros and keep the files under `article/` unchanged; for
an Elsevier journal use `elsarticle` with `\input` of the same files. The
supplement is submitted as a separate PDF. The article refers to it as
"Supplementary Section", "Supplementary Table" and "Supplementary Fig." with
the numbers the supplement prints; if a journal renumbers supplementary
material, change the three macros `\supp`, `\supptab` and `\suppfig` in
`main.tex`.
