# GarudaNet research publication

This repository holds the research article written from an end-to-end study of
the GarudaNet reference implementation of EPIC-PQ-WSN-2026-DD01: a
post-quantum protected wireless sensor network with certificate-authenticated
ML-KEM-512/ML-DSA joins, Ascon-AEAD128 frames, pairwise-masked secure
aggregation with Shamir recovery, a chained Merkle accumulator,
crash-consistent hardware-rooted persistence, and a two-layer formal analysis
(Tamarin and TLA+). The article is at revision 2, written against
implementation commit `6efa496`.

| Item | Location |
| --- | --- |
| Compiled article (PDF) | [`paper/GarudaNet-PQ-WSN-SecAgg.pdf`](paper/GarudaNet-PQ-WSN-SecAgg.pdf) |
| LaTeX source | [`paper/main.tex`](paper/main.tex) and [`paper/sections/`](paper/sections/) |
| Figures (TikZ/pgfplots) | [`paper/figures/`](paper/figures/) |
| Bibliography | [`paper/references.bib`](paper/references.bib) |
| Evidence files behind every number | [`paper/data/`](paper/data/) |
| Scripts that regenerate the numbers and run the model mutation analysis | [`paper/scripts/`](paper/scripts/) |
| Build instructions | [`paper/README.md`](paper/README.md) |

Build the PDF with `make -C paper`.
