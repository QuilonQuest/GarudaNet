# Build the GarudaNet article and its supplementary material. Requires TeX Live 2023+
# (bibtex backend for biblatex) and python3 with numpy for the evidence generator.
#
# The article cites sections, tables and figures of the supplement through the xr
# package, which reads supplement-labels.aux: the labels of supplement.aux, copied
# out after the supplement is built. That file is tracked, so main.tex also
# compiles on its own, without building the supplement first.
MAIN = main
SUPP = supplement
PDF  = GarudaNet-PQ-WSN-SecAgg.pdf
SPDF = GarudaNet-PQ-WSN-SecAgg-supplement.pdf
LABELS = supplement-labels.aux
SHARED = preamble.tex references.bib figures/*.tex data/gen/evidence.tex

.PHONY: all evidence clean distclean

all: $(PDF) $(SPDF)

# Regenerates data/gen/ (macros, table bodies, plot tables) from the raw evidence in data/
# and asserts every exact quantity quoted in the text.
evidence data/gen/evidence.tex: scripts/make_evidence.py
	python3 scripts/make_evidence.py

$(SPDF): $(SUPP).tex $(SHARED) sections/*.tex
	latexmk -pdf -interaction=nonstopmode -halt-on-error $(SUPP).tex
	cp $(SUPP).pdf $(SPDF)
	grep '^\\newlabel' $(SUPP).aux > $(LABELS).tmp
	cmp -s $(LABELS).tmp $(LABELS) || cp $(LABELS).tmp $(LABELS)
	rm -f $(LABELS).tmp

$(PDF): $(SPDF) $(MAIN).tex titleblock.tex $(SHARED) article/*.tex sections/10-declarations.tex
	latexmk -pdf -interaction=nonstopmode -halt-on-error $(MAIN).tex
	cp $(MAIN).pdf $(PDF)

clean:
	latexmk -c $(MAIN).tex
	latexmk -c $(SUPP).tex
	rm -f $(MAIN).bbl $(MAIN).run.xml $(MAIN)-blx.bib $(SUPP).bbl $(SUPP).run.xml $(SUPP)-blx.bib

distclean: clean
	rm -f $(MAIN).pdf $(SUPP).pdf $(PDF) $(SPDF)
