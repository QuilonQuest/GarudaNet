# GarudaNet research publication

This repository holds the research article written from an end-to-end study of
the GarudaNet reference implementation of EPIC-PQ-WSN-2026-DD01: a
post-quantum protected wireless sensor network with certificate-authenticated
ML-KEM-512/ML-DSA joins, Ascon-AEAD128 frames, double-masked secure
aggregation with sensor-to-sensor ML-KEM key establishment and verifiable
Shamir recovery, a chained Merkle accumulator, crash-consistent hardware-rooted
persistence, a formal analysis in Tamarin and TLA+, and a fuzz campaign. The
article is at revision 14, written against implementation commit `1e5830c` of
<https://github.com/Epiisteme/GarudaNet>. The fuzz campaign and most of the
model-checking runs are those of commit `a2a192f`.

Revision 14 brings the supplement into the article: one document of 35
pages, with seven condensed supplementary sections after the declarations.
The 82-page extended report they are condensed from stays in the sources.

Revision 13 condenses the article from 34 pages to 28 without removing a
result, a caveat or a reference: tables and a figure that the supplement
already holds are cited there, and repeated statements are merged.

Revision 12 takes no measurement. It corrects what a referee-style read
found in the text (stale counts, claims worded more strongly than their
evidence, missing assumptions, colliding symbols, an over-long abstract)
and reports a second review of the hash-based mechanisms, whose findings
implementation commit `1787b41` closes. `paper/SUBMISSION-READINESS.md`
lists what is left to the authors before submission.

Revision 11 changes no result. It corrects the system overview figure, adds
figures of a sensor's life, of the certificate tree and of the committed
keys, a parameter table, and seven verified references.

Revision 10 lays a batch of hash-based certificates out by cluster: a device
derives the anchor of its own cluster, a peer's certificate then needs a
shorter proof or none, and a device of another cluster is refused. The join
gains two percent; the certificates of a 32-sensor cluster shrink to 43,680
bytes from 53,952.

Revision 9 adds two optional mechanisms that replace ML-DSA signatures by
Merkle inclusion proofs over Ascon-Hash256 where the signature certifies
something fixed before deployment: certificates certified in a batch, and
generation keys committed in the certificate. The join is 34 percent smaller
and a sensor receives 41 percent fewer bytes in key establishment at 32
sensors. A committed sensor gives up recovery after an unnoticed exposure of
its seed, and no fuzz campaign has run on the new code.

Revision 8 follows a change to the gateway that the comparison below
prompted: its reconstruction of secrets is about sixty times faster, with no
message and no check changed, so that the gateway's epoch at 32 sensors is
1.5 ms where it was 11.7 ms.

Revision 7 added a measured comparison with the classical constructions: the
join and key establishment with X25519 and Ed25519, and the secure
aggregation protocol of Bonawitz et al., measured in one process with
GarudaNet. The post-quantum suite costs bytes once per generation; per epoch
a GarudaNet sensor sends 1.9 times the bytes of the classical protocol and
computes about a quarter as much.

Revision 6 restructured the work for submission as an article of about
11,400 words (as of revision 7) with a separate supplement, and followed a third change to the
implementation: the whole sensor side, including pairwise key establishment,
now runs in the allocation-free core, the lifecycle model rejects every
seeded fault, the primitives reproduce published known-answer vectors, and a
faulty dealer is named. The article defines sum privacy, proves it on paper,
and model-checks the proof's counting lemmas. Five of 43 claim gates fail: hardware (two), an independent audit, a
refinement proof, and the fuzz gate, whose campaign found no defect and
stalled before its budget. The proof is
unreviewed outside the project and nothing has run on hardware, so read
[`paper/SUBMISSION-READINESS.md`](paper/SUBMISSION-READINESS.md) before
submitting.

| Item | Location |
| --- | --- |
| Compiled article (PDF) | [`paper/GarudaNet-PQ-WSN-SecAgg.pdf`](paper/GarudaNet-PQ-WSN-SecAgg.pdf) |
| Supplementary sections S1 to S7 | Inside the article PDF, pages 25 to 33; sources in [`paper/article/`](paper/article/) |
| Extended technical report (82 pages) | [`paper/supplement.tex`](paper/supplement.tex); PDF not tracked, build it with `make report` in [`paper/`](paper/) |
| LaTeX source | [`paper/main.tex`](paper/main.tex) with [`paper/article/`](paper/article/); [`paper/supplement.tex`](paper/supplement.tex) with [`paper/sections/`](paper/sections/) |
| Figures (TikZ/pgfplots) | [`paper/figures/`](paper/figures/) |
| Bibliography | [`paper/references.bib`](paper/references.bib) |
| Evidence files behind every number | [`paper/data/`](paper/data/) |
| Scripts that regenerate the numbers and run the mutation analysis and fuzz campaign | [`paper/scripts/`](paper/scripts/) |
| Submission readiness assessment | [`paper/SUBMISSION-READINESS.md`](paper/SUBMISSION-READINESS.md) |
| Build instructions | [`paper/README.md`](paper/README.md) |

Build both PDFs with `make -C paper`.
