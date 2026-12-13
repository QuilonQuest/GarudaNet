# Build the GarudaNet article. Requires TeX Live 2023+ or MiKTeX (bibtex backend for
# biblatex) and python3 with numpy for the evidence generator.
#
# main.tex is one document: the article followed by the supplementary sections S1 to S7
# (article/S*.tex). It compiles on its own: pdflatex, bibtex, pdflatex, pdflatex.
#
# supplement.tex is the extended technical report from which the supplementary sections
# are condensed. It is not needed for the article; `make report` builds it. Its PDF is
# not tracked, because the repository keeps one PDF only, the article.
MAIN = main
SUPP = supplement
PDF  = GarudaNet-PQ-WSN-SecAgg.pdf
SPDF = GarudaNet-PQ-WSN-SecAgg-supplement.pdf
SHARED = preamble.tex references.bib figures/*.tex data/gen/evidence.tex

.PHONY: all report evidence clean distclean

all: $(PDF)

# Regenerates data/gen/ (macros, table bodies, plot tables) from the raw evidence in data/
# and asserts every exact quantity quoted in the text.
evidence data/gen/evidence.tex: scripts/make_evidence.py
	python3 scripts/make_evidence.py

$(PDF): $(MAIN).tex titleblock.tex $(SHARED) article/*.tex sections/10-declarations.tex
	latexmk -pdf -interaction=nonstopmode -halt-on-error $(MAIN).tex
	cp $(MAIN).pdf $(PDF)

report: $(SPDF)

$(SPDF): $(SUPP).tex $(SHARED) sections/*.tex
	latexmk -pdf -interaction=nonstopmode -halt-on-error $(SUPP).tex
	cp $(SUPP).pdf $(SPDF)

clean:
	latexmk -c $(MAIN).tex
	latexmk -c $(SUPP).tex
	rm -f $(MAIN).bbl $(MAIN).run.xml $(MAIN)-blx.bib $(SUPP).bbl $(SUPP).run.xml $(SUPP)-blx.bib

distclean: clean
	rm -f $(MAIN).pdf $(SUPP).pdf $(SPDF)
