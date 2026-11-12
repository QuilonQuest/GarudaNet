# Build the GarudaNet manuscript. Requires TeX Live 2023+ (bibtex backend for biblatex)
# and python3 with numpy for the evidence generator.
MAIN = main
PDF  = GarudaNet-PQ-WSN-SecAgg.pdf

.PHONY: all evidence clean distclean

all: $(PDF)

# Regenerates data/gen/ (macros, table bodies, plot tables) from the raw evidence in data/
# and asserts every exact quantity quoted in the text.
evidence:
	python3 scripts/make_evidence.py

$(PDF): evidence $(MAIN).tex references.bib sections/*.tex figures/*.tex
	latexmk -pdf -interaction=nonstopmode -halt-on-error $(MAIN).tex
	cp $(MAIN).pdf $(PDF)

clean:
	latexmk -c $(MAIN).tex
	rm -f $(MAIN).bbl $(MAIN).run.xml $(MAIN)-blx.bib

distclean: clean
	rm -f $(MAIN).pdf $(PDF)
