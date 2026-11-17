# GarudaNet research publication

This repository holds the research article written from an end-to-end study of
the GarudaNet reference implementation of EPIC-PQ-WSN-2026-DD01: a
post-quantum protected wireless sensor network with certificate-authenticated
ML-KEM-512/ML-DSA joins, Ascon-AEAD128 frames, double-masked secure
aggregation with sensor-to-sensor ML-KEM key establishment and verifiable
Shamir recovery, a chained Merkle accumulator, crash-consistent hardware-rooted
persistence, a formal analysis in Tamarin and TLA+, and a fuzz campaign. The
article is at revision 4, written against implementation commit `c98a5e6` of
<https://github.com/Epiisteme/GarudaNet>.

Revision 4 follows a change to the implementation that makes the aggregation
layer private. The article now defines sum privacy, proves it on paper, and
model-checks the proof's counting lemmas; 7 of 36 claim gates fail. The proof
is unreviewed and the article is long, so read
[`paper/SUBMISSION-READINESS.md`](paper/SUBMISSION-READINESS.md) before
submitting.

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
