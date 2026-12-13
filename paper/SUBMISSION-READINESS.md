# Submission readiness (revision 14, 2026-12-13)

## Verdict

**Not ready to submit as it stands.** The text and the code are in the best
state they have been in, and a referee-style read in revision 12 removed
the statements a reviewer would have caught first. What still stands
between this article and a journal is listed under "Left to the authors" in
the revision 12 section below: seven items that only the authors can decide
or supply, and two machine runs (clean timings and the fuzz campaign) that
need a quiet host. The paragraphs that follow are the verdict as it stood
at revision 6 and are kept for the record. Everything that could be closed
without hardware and without a second party was closed then:

- the article is a single-column paper with a separate supplement, about
  13,000 words and 28 pages as of revision 13 (15,300 words and 34 pages
  in revision 12; 10,700 words in revision 6);
- the last gap in the artefact (key establishment outside the sensor core)
  is closed, so the whole sensor side runs without allocation;
- the lifecycle model rejects every seeded fault;
- the primitives reproduce published known-answer vectors;
- a faulty dealer is reported by its holders and, when enough report it,
  named;
- revision 7 adds a measured comparison with the classical constructions
  (see the next section).

**The fuzz gate (G25) still fails, and not for want of trying.** The
campaign at the final commit ran 2.13 billion executions in 19.2
processor-hours and found no crash and no failed assertion. Forty minutes
in, the host stalled for five minutes and three of twenty processes stopped
at the 25-second timeout. This is the same failure as in revision 5, and
this time the host was on mains power throughout, so the explanation
revision 5 gave (the switch to battery) is withdrawn in the article. The
gate was not relaxed. A retry on a schedule that does not oversubscribe the
cores was started and was lost when the lid was closed and the host slept.

Five of forty-three gates fail. Four are outside what the authors can do alone on a host:
hardware (G26, G27), an independent audit (G28) and a refinement proof
(G24). The fifth, G25, needs the run described under item 4 below.

| | Revision 5 | Revision 6 |
| --- | --- | --- |
| Implementation commit | `95f61c1` | `a2a192f` |
| Format | one document, 70 pages, about 24,000 words | article of 24 pages, about 10,700 words of body; supplement of 69 pages |
| Claim gates | 37 | 39 |
| Passing | 30 | 34 |
| Failing | 7 | 5 |
| Tests | 176 | 220 (232 in revision 8) |
| Benchmark security cases | 16 | 17 |
| Fuzz targets | 9 | 10 |
| Fuzz gate | fails: interrupted campaign | **fails** again: host stalled, no crash; not a power event |
| Seeded model faults rejected | 20 of 21 | 21 of 21 |
| Key establishment in the sensor core | no | yes, host evidence |
| Known-answer vectors | none | 481 NIST ACVP cases, 3,139 Ascon reference vectors |
| Faulty dealer | anonymous | reported; named above a stated bound |

## Revision 7: the measured baseline

The objection "no measured baseline" is answered, within stated limits.
The implementation carries a new crate, `baseline/` (commit `f2f9025`,
4,050 lines, 31 tests), that changes no file of the implementation. It
implements the join and pairwise key establishment with X25519 and Ed25519
on GarudaNet's own encoders, and the secure aggregation protocol of
Bonawitz et al. (CCS 2017, active adversary) as published. One program
measures both sides alternately in one process. The article reports it in
Section 7.4 and Table 5, the supplement in Section S5.16 and Tables S22 to
S26, and the ledger as gate G40.

At 32 sensors, threshold 22:

| | Classical | GarudaNet | GarudaNet / classical |
| --- | --- | --- | --- |
| Join (bytes) | 556 | 17,351 | 31 |
| Join, both parties (ms) | 0.24 | 1.74 | 7.2 |
| Key establishment, sent per sensor (bytes) | 742 | 18,154 | 24 |
| Key establishment, received per sensor (bytes) | 3,952 | 161,402 | 41 |
| Epoch, sent by a sensor on air (bytes) | 5,987 | 11,517 | 1.92 |
| Epoch, received by a sensor on air (bytes) | 13,203 | 13,431 | 1.02 |
| Epoch, sensor computation (ms) | 2.14 | 0.50 | 0.24 |
| Epoch, sensor computation with the link (ms) | 2.21 | 0.58 | 0.26 |
| Epoch, gateway, all present (ms) | 1.0 | 1.5 | 1.5 |
| Epoch, gateway, ten dropouts (ms) | 5.4 | 1.5 | 0.27 |

These are the figures of revision 8. In revision 7 the two gateway rows
read 11.7 ms and 2.9 ms; see the next section.

The reading the article gives: the post-quantum suite costs bytes, once per
generation; the recovery design costs about twice the transmitted bytes in
every epoch and removes all public-key work from the sensor's epoch but one
signature verification, where the classical sensor computes 62 shared
secrets and verifies 62 signatures.

**The comparison was reviewed for fairness before any figure was taken.**
A separate AI-assisted session, given the code and no conclusions, found
the baseline faithful to the published protocol and correct under
randomised dropouts. It also found that the first measurement flattered
GarudaNet:

| Finding | Effect on the first measurement | What was changed |
| --- | --- | --- |
| Overflow checks slowed the classical curve code by a third and GarudaNet's epoch by a few percent | Classical sensor epoch about 25% too slow | The classical libraries are built without the checks, as they ship; GarudaNet keeps them |
| Signatures were verified one by one | About 23% of the classical sensor epoch | Batch verification in both rounds and in key establishment |
| One set of identities for all 300 join repetitions; ML-DSA signing time depends on the key | Join ratio anywhere from 4 to 7 by luck | Fresh identities in every repetition, on both sides |
| The link was left out with no figure | Flattered GarudaNet by 11% at 32 sensors and 21% at 8 | The link's cost is measured apart and reported beside the protocol's |
| The gateway derived an unused public key per dropout | About 1% of the classical gateway | Removed |

The sensor-computation ratio at 32 sensors was about 7 before the review
and is 4.3 after it (3.8 with the link). Only the corrected figures are
archived.

What a referee can still say about it:

- **It is the authors' own baseline.** No third-party implementation was
  measured. The article says so in the table's gate status, the discussion
  and the limitations.
- **The two per-epoch protocols differ in guarantees.** The classical one
  does not verify shares and names no dealer. The article says a cost ratio
  between them is not a ratio at equal function.
- **Host timings.** On a microcontroller the ratio of a curve operation to
  an Ascon permutation is different. The article reports operation counts
  as what carries over.
- **A virtual machine was using one core during the runs.** Both sides are
  measured alternately in one single-threaded process and the three runs
  agree within two percent. Recorded in `data/environment.txt`.
- **GarudaNet receives more than the classical protocol in small
  clusters** (2.3 times at eight sensors), because its signed roster is
  3,337 bytes at any size. The article states this.

## Revision 8: the gateway's reconstruction

Revision 7's comparison showed GarudaNet's gateway eleven times slower than
the classical one in a fault-free epoch. That was an implementation
inefficiency, and implementation commit `9941544` removes it: Lagrange
coefficients are computed once per finalization, and each released share is
checked against its commitment once, on arrival. Finalization at 32 sensors
fell from 10.1 ms to 0.16 ms. No message and no check changed.

| Review finding | Severity | What was changed |
| --- | --- | --- |
| The new function's documentation said it refuses any share its caller had not checked. It guarantees that the value returned is the one the dealer's commitment binds; shares altered together can pass | Documentation; not reachable through the aggregator, which checks every share on arrival | Documentation corrected, and a test records the limit |
| `ShareDeal::verify_released` had stopped refusing a deal that names a member outside 1..=64 | Low; the aggregator validates deals before it stores them | The check is restored, with a test |
| Two checks had no test (share order against the plan; a share at an identifier with no commitment) | Test gap | Tests added |
| A threshold check in the aggregator is duplicated by the plan | None (equivalent mutant) | Left as it is |

The review ran the old and the new reconstruction side by side on 66,000
share-level cases and 4,048 aggregator scenarios and found no difference in
any outcome reachable through the aggregator. Of 24 mutants of the new
checks the tests rejected 21.

Two things about the evidence of this revision to know before submitting:

- **The fuzz campaign was not repeated at `9941544`.** It ran at `a2a192f`.
  The fuzz targets themselves are unchanged, but two of them reach the
  reconstruction code that changed. The article says so in the results and
  in the ledger row of G25. The rerun that item 4 below asks for should now
  be made at `9941544`, which closes both points at once.
- **The timing runs were taken on battery power** with two of your own
  processes using about two cores, where earlier revisions used mains
  power. Every quantity the change does not touch agrees with its earlier
  value within three percent (the join apart, whose time depends on the
  keys drawn), one disturbed probe set was discarded and
  repeated, and `data/environment.txt` records all of it. If you would
  rather have timings under the earlier conditions, re-running benchmark,
  probe and baseline takes about two minutes on a quiet, plugged-in machine.

## Revision 9: hash-based certificates and committed generation keys

Implementation commit `d795ee0` adds two optional mechanisms, and the
article gains a contribution, a protocol subsection, a results subsection
with a table, and gates G41 and G42. What a referee will read:

| At 32 sensors | Signed | Hash-based | Saved |
| --- | ---: | ---: | ---: |
| Join, bytes | 17,351 | 11,414 | 34% |
| Join, both sides, ms | 1.95 | 1.85 | 5% |
| Key establishment, sent per sensor, bytes | 18,154 | 16,006 | 12% |
| Key establishment, received per sensor, bytes | 161,402 | 94,814 | 41% |
| Key establishment, whole roster, ms | 167 | 103 | 38% |
| 32 sensor certificates, bytes | 148,352 | 53,952 | 64% |

The timings in this table are those of revision 10's evidence run, which
replaced revision 9's; in revision 9 they read 1.91 and 1.80 ms for the
join and 194 and 104 ms for establishment. The difference is the loaded
host, and it is the reason the rerun on a quiet machine is still owed.

Things to know before submitting:

- **The idea is not new and the article says so.** Merkle-authenticated
  public keys in sensor networks go back to Du, Wang and Ning (MobiHoc
  2005), and Merkle tree certificates are an active IETF draft. The claim is
  a post-quantum instantiation with the standardised lightweight hash,
  integrated with the aggregation protocol, in two implementations, measured
  against the signature form and the classical baseline. A literature review
  beyond the three searches I made is an author task.
- **Committed keys cost something real.** A sensor does not recover from an
  unnoticed copy of its seed. An active relay can use up the committed
  window by letting some sensors finish a generation and stopping the rest,
  where with fresh keys it only denies service while it acts. The article
  states both in the protocol section, the discussion and the limitations.
  You should decide whether you want this mechanism in the paper or only
  the certificates; the two are independent.
- **The review found a real defect in my first version,** corrected before
  measurement: a relay could replay an abandoned attempt to a committed
  sensor and make it finish a generation alone. The fix adds a 16-byte value
  per advertisement. The corrections were reviewed a second time in
  revision 12 (see that section); what that review led to has not been
  reviewed, and one of the author tasks below covers this code too.
- **Less evidence stands behind this code than behind the rest.** No fuzz
  campaign; key establishment is in no symbolic theory; no hardware. The
  limitations section says so, and pitching the paper as lightweight
  cryptography makes the missing microcontroller measurements weigh more.
- **The join transcript hash changed for every join,** because the
  authority's evidence is now framed by its length. No byte on the wire
  changed. A device at the earlier commit does not interoperate with one at
  this commit.
- **The timings of this revision were taken on battery with the host busy**
  (load averages 8 to 11). Unchanged quantities read a few percent to a
  tenth higher than in revision 8: the signed join 1.91 ms against 1.74, key
  establishment 194 ms against 173. Sizes are exact. Re-running benchmark,
  probe and baseline takes about three minutes on a quiet, plugged-in
  machine and I recommend it before submission.
- **The article is longer.** It grew from 26 to 29 pages and to about
  13,300 words of body. If the venue caps length, the new results
  subsection and its table are the natural material to move to the
  supplement.
- **The fuzz rerun owed for G25** should now be made at `d795ee0`, and
  would ideally gain a target that feeds structured proofs and paths.

## Revision 14: one document of 35 pages

The article and its supplement are now one PDF of 35 pages, as asked.

| Part | Pages | Words |
| --- | --- | --- |
| Article with declarations | 1 to 25 | about 13,800 as extracted from the PDF |
| Supplementary sections S1 to S7 | 25 to 33 | about 6,800 |
| References (63, two columns) | 33 to 35 | |

The article's own text is that of revision 13, except for three sentences
that pointed to a separate supplement. The supplementary sections condense
the 82-page report by a factor of about five. They keep in full what the
article points to: the ledger of 43 gates, the evidence classes, the table
of an epoch's objects, the figure of the committed keys, the timings, the
memory tables and the proof with its lemmas and games.

Three things a reader should know:

- **Not everything fits.** The lemma tables, the 21 seeded faults, the
  negative cases, the model-checking and fuzz run tables and the three
  extensions are only in the extended report (`supplement.tex`, built with
  `make report`). The first paragraph of the supplementary sections says
  so. If the journal takes a separate supplementary file, that report can
  still be submitted as one.
- **The supplementary sections are set in 9-point type** and the ledger in
  8-point. A journal template will change this, and the page count with it.
- **The page count is tight.** The last page has about a quarter of a page
  free. An engine with other fonts or hyphenation may break pages
  differently; check that a recompile still gives 35.

## Revision 13: the article condensed

You asked whether the article can be condensed to stay inside journal
limits without losing technical quality. It can, to a point, because the
supplement already carries the full detail. No result, caveat or reference
was removed from the work as a whole; what left the article is in the
supplement, and the article points to it.

| | Revision 12 | Revision 13 |
| --- | --- | --- |
| Pages, whole article | 34 | 28 |
| Pages, introduction to conclusion | 27 | 23 |
| Words, with abstract, captions, tables and declarations | about 15,300 | about 13,000 |
| Words of source text, introduction to conclusion | about 13,800 | about 11,600 |
| Figures and tables | 5 and 9 | 4 and 6 |
| References | 58 | 58 |

What moved, and where it is now:

| Left the article | Where it is |
| --- | --- |
| Fig. 4, committed generation keys | Supplementary Fig. S5 |
| Table of the objects of an epoch and their frames | Supplementary Table S4 |
| Table of host timings | Supplementary Table S13; the article keeps the figures in a sentence |
| Table of the core's static memory | Supplementary Tables S18 and S19; the article keeps the figures in a paragraph |
| Subsection "What the analyses found" | One paragraph in the discussion; in full in the supplement's synthesis, which gained the findings it did not yet name |
| Claims table of 20 rows | 12 grouped rows; the full ledger is Supplementary Table S7 |
| Enumeration of known-answer cases, details of the cluster directory, firmware manifest, complaint rule | Supplementary results and design sections |

Also in this revision: the reference list is set in a smaller face, the
data and code availability statements are shorter, the implementation
section said "three Tamarin theories" (now gone with that sentence), and
the AI declaration no longer calls the reviews "independent".

**I set out for 25 pages and stopped at 28.** The remaining pages are four
figures, six tables, the proof sketch, the limitations and the reference
list. Cutting further means choosing what a reader loses, and that depends
on the journal:

| If the journal needs | What would go next | Saves about |
| --- | --- | --- |
| 25 pages or 12,000 words | Table 2 (parameters) and the epoch figure, both in the supplement or derivable from the text | 1 page |
| the same | The cluster layout reduced to two sentences (it saves two percent of the join) | half a page |
| the same | Author lists in references cut to three names, which the journal's style usually decides | half a page |
| 10,000 words or 14 two-column pages | The symbolic and lifecycle analysis reduced to a paragraph with the rest in the supplement, or the hash-based mechanisms as a separate short paper | 2 to 3 pages |

The last row is where technical quality starts to be traded. Name the
journal and I will fit its template and limit exactly.

## Revision 12: a referee-style read, and what it leaves to the authors

A separate AI-assisted session read the article as a journal referee would,
without my conclusions, and returned 18 items it called must-fix and 9 it
called should-fix. Revision 12 corrects those that are a matter of text.

Corrected in the text:

| What was wrong | Where |
| --- | --- |
| The article said the fuzzed and model-checked code was identical to the measured code. It has not been since revision 9 | Implementation section, supplement, declarations |
| "Three Tamarin theories, 33 lemmas" in four places while the results and Fig. 1 had four theories and 44 | Abstract, introduction, security section |
| The fourth theory first appeared in the results; its lemmas were not tabulated | Security section; supplement appendix |
| "Prove" for a proof that is written, not machine-checked, in the classical random-oracle model, and covers the signed form only | Abstract, introduction, theorem, claims table, conclusion |
| Reviews by separate sessions of the same AI assistant were called "independent", the word the paper uses for the audit it lacks | Results, security section, supplement |
| No assumptions were stated for the hash-based mechanisms; "in place of the PA key" contradicted later batches needing that key; KDF undefined; no security level | New paragraph in the protocol section |
| The symbol c meant both colluding sensors and a subtree height; k both a chain exponent and a seed | Subtree height is now l, chain exponent m, in text, figures and tables |
| "Generation" and "rekey" were never related; "anchor" was used before it was defined | Model and protocol sections |
| Join and key-establishment sizes are object bytes, not bytes on the air, and were not labelled | Link subsection, Fig. 2, Table 2 |
| "Fits a sensor", "computation is negligible", and only the smallest memory figure quoted | Conclusion, introduction |
| "Six rule-removal mutants" for four rule removals and two threshold violations | Introduction, security section |
| The fail-closed goal contradicted a stated limitation | Model section |
| No platform assumptions (key store, monotonic counter, randomness, hardware key) | New paragraph in the model section |
| "No number is typed by hand" was false | Implementation section |
| The declarations did not mention the AI-assisted work on the newest mechanisms | Declarations |
| The abstract was about 385 words | Now about 250 |

### A second review of the newest code, and implementation commit `1787b41`

A second AI-assisted session, again without my conclusions, read the
hash-based certificates, the committed generation keys and the cluster
layout at commit `1e5830c`, the commit the evidence is from. It found no
forged acceptance and no disagreement between the two implementations. It
found the following, corrected in commit `1787b41`.

| Finding | Severity | What was changed |
| --- | --- | --- |
| In the reference an establishment kept its own copy of the generation key: one begun earlier could still decapsulate after a later one had retired the generation, and a chain restored from the same state passed for the original | Medium (caller misuse, not reachable from the network) | An establishment works only while it is the last begun on its chain, and finishes only with the chain instance it was begun on |
| The core read from the peer directory alone whether its own keys were committed; a store with committed keys under a directory that reported none signed its committed key and never retired it | Medium (integration fault) | The store says whether it holds committed keys; the core refuses a store and certificate that disagree |
| A chain restored from storage was not checked against its tree | Low | Checked on restore |
| Replay protection is as good as the freshness of the 16-byte value, which nothing tested | Low, and inherent | A value of zeros is refused; the dependence on the random source is stated in the article |
| Three corrections had no test that could tell them from their absence | Test gaps | Tests added |
| Revocation by identifier where clusters number sensors alike; a device that judges by the batch's anchor does not refuse a sensor revoked in another cluster | Limitation | Stated in the article and the design note; not changed |

`1787b41` changes no encoded object. Its tests pass (290, and 122 without
the post-quantum feature; log in `data/hardening/test-summary.txt`). **No
measurement was repeated at it**, so every figure in the article is still
that of `1e5830c`, and the article says so. The corrections of this second
review have not themselves been reviewed.

`1787b41` was pushed to the implementation repository on 2026-12-09, so the
commit the article cites can be fetched.

### Left to the authors

These are left to you, because only you can decide or supply them:

1. **The target journal's policy on AI use.** The declaration says an AI
   assistant designed and implemented mechanisms, drafted the proof and
   carried out reviews. That goes well beyond language help, and some
   journals do not accept it. Check before choosing the venue.
2. **Author contributions.** The paragraph is absent. With the AI
   declaration as it is, an editor will ask what each of the four authors
   did.
3. **The two competing proposals** (SecAgg++ and Azimi et al.) are known to
   me from their abstracts only. The novelty statement now says so and makes
   no claim against them. Read both, describe how their dropout recovery
   differs, and add them to the positioning table.
4. **The proof.** It covers the signed form in the classical random-oracle
   model. Extending it to the hash-based form, and saying something about
   the quantum random-oracle model, is new analysis.
5. **Hardware.** The title says wireless sensor networks and nothing has
   run on a microcontroller or a radio. A Q1 referee in this area will ask.
6. **Byline details.** "Dr." in two author names; "Founder of EPIC Knowledge
   Society" is a role and not an affiliation; confirm that the founder of
   the society that releases the software has no competing interest;
   confirm both repositories are public, and note that their addresses
   break anonymity under double-blind review.
7. **Length.** The article was 34 pages in revision 12. Revision 13 brings
   it to 28 by the referee's suggested cuts and others (see the revision 13
   section above); what remains depends on the journal's limit.

Not corrected, and why: different programs report slightly different
timings for the same quantity (the join is 2.07 ms in one table and 1.95 ms
in another). The text now says which program each table comes from; one
clean run on a quiet machine is what removes the difference. All timings
since revision 8 were taken on a busy host, and the fuzz campaign has not
been run on any code written since commit `a2a192f`; neither could be done
in this revision (the host was busy, and the nightly toolchain the fuzzer
needs is no longer installed).

## Revision 11: one article, with diagrams, a parameter table and more references

You asked to keep one article. Revision 11 makes it easier to read as one:
a corrected system overview, a figure of the sensor's life that maps the
sections, figures of the certificate tree and of the committed keys, a
parameter table, and seven verified references. Nothing in the
implementation or the evidence changed.

Things to know:

- **Length is now the main risk of the single-article choice.** The article
  is 28 pages and about 13,000 words as of revision 13. Many journals in this area cap at
  10,000 to 12,000 words or 20 to 25 pages; check the venue before
  formatting. If it must shrink, the claims summary table, the timing and
  memory tables and the second half of the results on hash-based
  mechanisms can move to the supplement without losing an argument.
- **Two competing proposals are cited and not compared against.** SecAgg++
  (AISec 2026) and the scheme of Azimi et al. (ePrint 2026/2394) address
  post-quantum secure aggregation for federated learning. I read their
  abstracts only. A referee may ask for a comparison; reading both papers
  and adding two rows to the positioning table is an author task or one I
  can do if you obtain the full texts.
- **I did not verify FIPS 205 against a source in this session and did not
  cite it.** If you want stateless hash-based signatures mentioned, add it
  from NIST's page.

## Revision 10: a batch laid out by cluster

Implementation commit `1e5830c` lays the Merkle batch out by cluster. It is
a small addition and should be presented as one:

- **The measured gain is modest.** The join is 256 bytes smaller (two
  percent) and no faster. The certificates of a 32-sensor cluster are
  43,680 bytes when given whole, 19 percent less than with whole proofs,
  but how a sensor obtains them is outside the protocol and unmeasured.
- **The property is the stronger argument.** A device of another cluster of
  the same batch is refused under a cluster's anchor, which the signature
  form does not give. If you lead with this mechanism in a paper, lead with
  the binding and not with the bytes.
- **Less evidence than the rest.** Tests of two implementations against
  each other and host measurements. No symbolic model and no fuzz campaign.
  An independent review of the first version found no way to get an
  uncertified device accepted; what it did find is corrected. A second
  review in revision 12 covered these corrections.
- **Identifiers repeat across clusters.** Each cluster numbers its sensors
  from 1 to 64. Under a cluster's anchor that is safe. Under the batch's
  anchor, as under the authority's signature today, two clusters' sensors
  with one identifier cannot be told apart. The article says so.
- **Timings of this revision were taken with the host heavily loaded**
  (a virtual machine of yours on about five cores). The rerun on a quiet machine recommended under revision 9 is
  still owed and now matters more.

## What the authors must do before submitting

1. **Check the privacy proof yourselves, line by line, or have a
   cryptographer do it.** Supplementary Appendix D and
   `security/secagg-privacy.md` were drafted with AI assistance. The one
   part of the argument that a tool checked, the counting lemmas, was wrong
   in the first version of the protocol: the model checker found an attack.
   The reviews reported below were AI-assisted and are not a substitute.
   The article says all of this; a referee will still expect that an author
   can defend every step.
2. **Read the new code before you put your names to it.** Commit `a2a192f`
   and its parent `45debc7` add about 6,100 lines: the core's key establishment, the dealer
   complaints, the known-answer tests and a new fuzz target. They are
   on `main` of the public implementation repository, which is one
   documentation-only commit (`9367a93`) ahead of the commit the article
   cites. Revision 7 added the baseline crate (`f2f9025`, about 4,050 lines
   with its tests and measurement program) and revision 8 the aggregator's
   reconstruction plan (`9941544`, about 590 lines with its tests).
3. **Decide the venue with the hardware question in mind.** No number in the
   article comes from a microcontroller or a radio, and the article says so
   in the abstract, the ledger and the limitations. For a wireless sensor
   network venue a referee is likely to ask for at least one board
   measurement of the join and of one epoch. A security or
   applied-cryptography venue is less likely to. Hardware was out of scope
   for this revision by the authors' decision.

4. **Repeat the fuzz campaign, undisturbed.** It needs about 2 h 15 min on
   mains power with the lid open, and it helps to close other applications
   first:
   `caffeinate -ims scripts/run_fuzz_campaign.sh <checkout> <work> 3600 2 5`
   (the last argument runs five targets at a time, ten processes on twelve
   cores), then
   `scripts/fuzz_summary.py <work>/out data/fuzz <work>/src/fuzz/target/<triple>/release`
   and `make`. The generator computes the outcome and will refuse to build
   until the G25 row of the ledger, the three gate totals in
   `preamble.tex` and the fuzz passages say the same; its assertions on the
   archived campaign (search for "What the text says about this campaign"
   in `scripts/make_evidence.py`) must be updated with the new figures.
   Closing the lid puts the machine to sleep even under `caffeinate` once
   it is on battery, which is what invalidated the retry.

## Submission mechanics still open

- **Author data.** The title block keeps the personal e-mail addresses and
  has no ORCID identifiers, by the authors' choice. Most journals ask for an
  ORCID for the corresponding author at submission.
- **Template.** The article is in a plain single-column layout with
  numbered references. `paper/README.md` describes the conversion to a
  publisher class; `sn-jnl.cls` is not installed on this machine.
- **Archive.** A DOI archive (Zenodo or similar) of both repositories at
  the cited commits. The data availability statement promises one on
  acceptance.
- **Declarations.** Confirm the CRediT roles and the wording of the
  AI-assistance declaration against the target journal's policy. The
  declaration says that the assistant implemented code, drafted the proof
  and the model, and carried out the reviews the article reports.
- **Highlights** are drafted in `submission/highlights.md`.

## Gate ledger: what changed and why

| Gate | Revision 5 | Revision 6 | Evidence |
| --- | --- | --- | --- |
| G23 every seeded model fault rejected | **Fail**: one lifecycle mutant survived | Pass: 21 of 21 | `data/mutation/`; specification records the booted epoch, new invariant `NoBootBelowEpochCounter` |
| G25 fuzz campaign | **Fail**: interrupted | **Fail**: no crash or failed assertion in 2.13 billion executions; three of twenty processes stopped at timeouts when the host stalled | `data/fuzz/`, `data/environment.txt` |
| G37 mask-key establishment in the `no_std` core | **Fail** | Pass (host adapters) | `crates/garudanet-core/src/mask_keys.rs`; `backend/tests/core_mask_keys.rs`; `fuzz_core_mask_keys` |
| G38 known-answer vectors | new | Pass (vectors, not a validation) | `backend/tests/acvp_kat.rs`, `ascon_reference_kat.rs`; `data/kat-summary.txt` |
| G39 dealer that corrupts more pairs than may be faulty is named | new | Pass, with a stated gap below that bound | `backend/src/protocol.rs`, `rounds.rs`; benchmark case `faulty_dealer` |

Still failing: G24 (no refinement proof), G25 (fuzz campaign), G26 and G27
(hardware), G28 (independent audit, including review of the privacy proof
and of the code).

## What the article now leads with

The restructuring was made to put the strengths of the work first:

1. Post-quantum secure aggregation on standardised primitives only, with
   recovery that reveals one epoch and no long-lived key.
2. A privacy definition and proof, with the release rules model-checked and
   an attack found by the model checker against the authors' own
   simplification.
3. The whole sensor side in an allocation-free core that interoperates with
   the reference implementation.
4. Machine-checked analysis of the join and of crash recovery, tested by
   mutation.
5. Measured costs under an evidence discipline in which no number is typed
   by hand.

The findings subsection of the results lists what each method found that
passing tests had not. That list is the article's strongest methodological
claim and it is all documented in the supplement.

## Things a referee will raise

- **Host evidence for an embedded claim.** G33, G35, G36 and G37 pass with
  host stand-ins for the key stores, the signature service, the entropy
  source and the monotonic counter. The article marks them so everywhere.
- **The cost.** At the normative profile a sensor sends 120 frames and
  11,517 bytes per epoch and receives 140 frames and 13,431 bytes. The
  cluster uses 8.5% of a 300-second epoch at 250 kbit/s. One key
  establishment costs about 18 kB sent and 161 kB received, and the sensor
  with the lowest identifier needs 37 kB of static memory for it at 32
  members. Sub-clusters are named as the remedy and are not implemented.
- **No retransmission policy and no radio.** Loss behaviour is untested
  outside unit tests. The objects of key establishment are not yet carried
  on the framed link.
- **The baseline is the authors' own.** Revision 7 measures GarudaNet
  against its classical counterparts in one process (see above). No
  third-party implementation is measured.
- **The proof** assumes static corruption, idealises two Ascon functions as
  independent random oracles, has no tight bound, and assumes roster and
  threshold are configured authentically.
- **A malicious sensor can bias the sum** and is not detected. A dealer is
  named only when more holders report it than may be faulty. At the
  normative profile a dealer that corrupts exactly 11 pairs fails the epoch
  (21 usable shares against a threshold of 22) and is not named (11 reports
  against a bound of 11). The article states this gap with these numbers.
- **Known-answer coverage of Ascon** from NIST's ACVP samples is 16 cases,
  because those samples are bit-oriented. The 3,139 reference vectors come
  from the crate authors' packaging, which is weaker provenance.
- **Model checking covers three to six sensors,** and nothing but tests
  connects either sensor implementation to the models. The recovery
  function that was aligned with the model is exercised by one benchmark
  case and is not wired to the storage layer. Two rounds of review each
  found a defect in it.
- **The fuzz gate fails**, twice in two revisions, for a reason the authors
  can only hypothesise (memory pressure with twenty sanitizer processes).
  The article says so and withdraws its earlier explanation.
- **AI assistance** is extensive and declared.

## Independent reviews of the code of this revision

The new code was reviewed adversarially twice, each time in a separate
AI-assisted session that was given the code and not the authors'
conclusions: once before commit `45debc7`, and once on that commit, which
led to commit `a2a192f`. The evidence was taken at `a2a192f`.

### First review

**No sequence of relay-chosen bytes was found** that makes the core install
a root, sign a bundle, confirm or finish where the reference sensor would
refuse. Byte formats and derivations were confirmed by inspection and by the
interoperability tests.

| Finding | Severity | What was changed |
| --- | --- | --- |
| The core installed each root as soon as it was derived, so an aggregation round could start on a partial or unconfirmed set; the rule against it was documentation only | Major (roster integrity and liveness; no loss of secrecy found) | Roots are staged behind the store, usable for key confirmation only, and committed by `finish` after the generation key is destroyed |
| A store or signer fault in mid-establishment left the state machine stuck with roots installed; `abort` did not check whose store it was given | Major to minor | Such a fault is fatal for the generation; `abort` clears staged roots and the key and refuses another sensor's store; a failed delivery can be retried |
| The gateway recorded a masked input whose attached complaint it refused | Minor | The two are accepted together or not at all |
| With a collusion bound of zero one sensor could have every other dealer named | Minor | The rule assumes at least one faulty sensor, sets aside a holder that reports more dealers than that, and leaves a lone complaint unresolved |
| The recovery function trusted the phase its caller reported and accepted a candidate at the same epoch | Minor | The hardware counter decides; the candidate must be the next generation at a later epoch with a fresh replay window; the result names the step still owed |
| The new fuzz target asserted less than its header said, and no seed reached its accepting branch | Minor | Rewritten: ciphertext and confirmation steps against host peers, equivocating keys, twelve seeds |
| Quarantine could leave fewer dealers than the threshold and was lifted silently by a restart | Note | Refused below the threshold; the restart behaviour is documented |
| The new lifecycle invariant covered two of three boot paths; the mutation script's invariant list was stale | Note | All three boot paths record the booted epoch; the script reads the list from the specification |
| Several tests asserted less than their names claimed | Test gaps | Corrected, and tests added for identifiers 63 and 64, for injected store and signer faults and for a host that receives a tampered core bundle |

### Second review, of the corrections

The second session reverted each correction in a scratch copy and confirmed
that a test fails (thirty mutations, one survivor, now covered). It
confirmed nine of the ten corrections as closed, found no assertion of the
new fuzz target that can fail, and reported the following.

| Finding | Severity | What was changed |
| --- | --- | --- |
| The project README said a dealer that fails an epoch "is no longer anonymous". A dealer that corrupts no more pairs than the fault bound is not named, and at the default profile that is enough to fail the epoch | Medium, documentation and claim | README, article, supplement and gate G39 now state the gap with its numbers |
| The corrected recovery function refused, and so stranded, a node whose crash fell between the counter write and the journal write | Medium for the claim; the function is exercised by one benchmark case | The counter alone chooses the state; the journal phase says what a roll-forward owes |
| A state machine left from an earlier attempt on the same store could commit or destroy a later attempt's staged roots (caller misuse, not reachable from the network) | Low | The store counts its generation keys and a state machine acts only on its own attempt; `finish` checks that the committed set is the roster |
| The fuzz seed named `truncated-advert` did not truncate | Low | Fixed, and a seed that extends was added |
| A relay that corrupts enough pairs addressed to one honest holder gets that holder set aside | Note | Documented in the code |

The corrections of the second review were not reviewed a third time. They
are covered by regression tests and by the fuzz campaign, which ran at
`a2a192f` and found no crash or failed assertion.

One AI-assisted review is not an audit. Gate G28 stays open.

## Earlier reviews

The review of the framed transport (revision 5) and of the privacy proof
(revision 4) are in the history of this file and summarised in the
supplement, sections S5 and Appendix D. Their findings are all corrected.
The major ones were a restarted gateway that reused downlink nonces, and
game hops in the first privacy reduction that were conditioned on events
the adversary decides later.
