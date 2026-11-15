# GarudaNet research publication

This repository holds the research article written from an end-to-end study of
the GarudaNet reference implementation of EPIC-PQ-WSN-2026-DD01: a
post-quantum protected wireless sensor network with certificate-authenticated
ML-KEM-512/ML-DSA joins, Ascon-AEAD128 frames, pairwise-masked secure
aggregation with Shamir recovery, a chained Merkle accumulator,
crash-consistent hardware-rooted persistence, a two-layer formal analysis
(Tamarin and TLA+), and a fuzz campaign. The article is at revision 3, written
against implementation commit `6efa496`.

Revision 3 audits every design claim against the code. The aggregation layer
is correct but not private as implemented, and 10 of 33 claim gates fail. The
article is therefore not yet ready for submission under its current title;
[`paper/SUBMISSION-READINESS.md`](paper/SUBMISSION-READINESS.md) gives the
verdict, the findings and the work required.

| Item | Location |
| --- | --- |
| Compiled article (PDF) | [`paper/GarudaNet-PQ-WSN-SecAgg.pdf`](paper/GarudaNet-PQ-WSN-SecAgg.pdf) |
| LaTeX source | [`paper/main.tex`](paper/main.tex) and [`paper/sections/`](paper/sections/) |
| Figures (TikZ/pgfplots) | [`paper/figures/`](paper/figures/) |
| Bibliography | [`paper/references.bib`](paper/references.bib) |
| Evidence files behind every number | [`paper/data/`](paper/data/) |
| Scripts that regenerate the numbers and run the mutation analysis and fuzz campaign | [`paper/scripts/`](paper/scripts/) |
| Submission readiness assessment | [`paper/SUBMISSION-READINESS.md`](paper/SUBMISSION-READINESS.md) |
| Build instructions | [`paper/README.md`](paper/README.md) |

Build the PDF with `make -C paper`.
