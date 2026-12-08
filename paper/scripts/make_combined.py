#!/usr/bin/env python3
"""Join the article and the supplement into one PDF, keeping bookmarks and links.

Run from paper/ after `make`:  python3 scripts/make_combined.py
Needs PyMuPDF. Internal links in the two sources are named destinations, which a plain
concatenation loses, so each link is added again by page and position.
"""
import os
import sys

import fitz

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARTS = [("Article", "GarudaNet-PQ-WSN-SecAgg.pdf"), ("Supplementary Material", "GarudaNet-PQ-WSN-SecAgg-supplement.pdf")]
OUT = "GarudaNet-PQ-WSN-SecAgg-combined.pdf"

out = fitz.open()
toc = []
expected = made = 0
offset = 0
for title, name in PARTS:
    src = fitz.open(os.path.join(HERE, name))
    out.insert_pdf(src, links=False)
    names = src.resolve_names()
    toc.append([1, title, offset + 1])
    toc += [[level + 1, text, page + offset] for level, text, page in src.get_toc()]
    for number, page in enumerate(src):
        target = out[offset + number]
        for link in page.get_links():
            expected += 1
            if link["kind"] == fitz.LINK_URI:
                target.insert_link({"kind": fitz.LINK_URI, "from": link["from"], "uri": link["uri"]})
            elif link["kind"] == fitz.LINK_NAMED and link.get("nameddest") in names:
                dest = names[link["nameddest"]]
                height = src[dest["page"]].rect.height
                target.insert_link({"kind": fitz.LINK_GOTO, "from": link["from"], "page": offset + dest["page"],
                                    "to": fitz.Point(dest["to"][0], height - dest["to"][1])})
            elif link["kind"] == fitz.LINK_GOTO:
                target.insert_link({"kind": fitz.LINK_GOTO, "from": link["from"], "page": offset + link["page"],
                                    "to": link.get("to", fitz.Point(0, 0))})
            else:
                continue
            made += 1
    offset += len(src)

out.set_toc(toc)
out.set_metadata({
    "title": "GarudaNet: Post-Quantum Authenticated Secure Aggregation for Wireless Sensor Networks with "
             "Crash-Consistent Recovery and Evidence-Bounded Verification (article and supplementary material)",
    "author": "Minsha Mansoor; Shamna H R; Vishnu Vasudev; Gokul Alex",
    "subject": "Article and supplementary material in one file",
    "keywords": "post-quantum cryptography, secure aggregation, wireless sensor networks, ML-KEM, Ascon, Merkle tree certificates",
})
out.save(os.path.join(HERE, OUT), garbage=4, deflate=True)
print(f"{OUT}: {len(out)} pages, {made} of {expected} links, {len(toc)} bookmarks")
if made != expected:
    sys.exit("some links could not be carried over")
