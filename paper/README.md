# GarudaNet research article

LaTeX source of the manuscript

> **GarudaNet: Post-Quantum Authenticated Secure Aggregation for Wireless Sensor
> Networks with Crash-Consistent Recovery and Evidence-Bounded Verification**

by Gokul Alex and Vishnu Vasudev, written from an end-to-end study of the
GarudaNet reference implementation (EPIC-PQ-WSN-2026-DD01, repository commit
`1ca507f`). The compiled article is
`GarudaNet-PQ-WSN-SecAgg.pdf` in this directory.

## Layout

| Path | Content |
| --- | --- |
| `main.tex` | Preamble, title block, abstract, section inputs, bibliography |
| `sections/01-introduction.tex` … `09-declarations.tex` | Manuscript body in reading order |
| `figures/*.tex` | TikZ and pgfplots sources: architecture, join sequence, epoch state machine, crash recovery, scaling plots, wire-cost plots |
| `references.bib` | 45 references; every DOI was checked against Crossref before inclusion |
| `data/host-benchmark.json` | Output of `garudanet-bench` on the host reference (security cases, scale matrix, loss model, wire sizes, adaptive policy) |
| `data/probe-measurements.txt`, `data/probe-main.rs` | Exact join message sizes, primitive timings and full-transaction scaling from the probe crate, and the probe source |
| `data/test-summary.txt` | `cargo test --workspace --all-features` summary (57 tests passing) |
| `data/environment.txt` | Toolchain, dependency versions, machine and date of the evidence capture |
| `Makefile` | `make` builds the PDF with `latexmk` |

Every number in the Results section can be traced to one of the files under
`data/`. No host number is relabelled as microcontroller, radio, energy or
side-channel evidence; those fields are `null` in the benchmark report and the
corresponding claim gates are reported as failing in the article.

## Building

```sh
make
```

Requirements: TeX Live 2023 or later with `biblatex`, `pgfplots`, `siunitx`,
`booktabs`, `tabularx`, `authblk`, `cleveref` and `microtype`. The
bibliography uses the `bibtex` backend of `biblatex` (set in `main.tex`), so
`biber` is not required; switch `backend=bibtex` to `backend=biber` if a
journal's submission system prefers it.

## Adapting to a journal template

The manuscript is written in the single-column Springer Nature style
(numbered references in citation order with DOIs, `Fig.`/`Table` captions,
Declarations section). To port it to `sn-jnl.cls`, replace the title block in
`main.tex` with the class's `\author`/`\affil` macros and keep the section
files unchanged; for an Elsevier journal use `elsarticle` with
`\input` of the same section files.

## Reproducing the evidence

From a checkout of the GarudaNet implementation:

```sh
cargo test --workspace --all-features
cargo run --release -p garudanet --bin garudanet-bench -- --output host-benchmark.json
cargo run --release -p garudanet --example two_node_gateway
```

The probe measurements come from a small crate that links the `garudanet`
backend by path and exercises `pqc_join`, `pqc`, `demo` and `research` directly.
Its source is `data/probe-main.rs`; build it as a binary crate with
`garudanet = { path = "<checkout>/backend" }` and `serde_json = "1"` as
dependencies and run it with `cargo run --release`.
