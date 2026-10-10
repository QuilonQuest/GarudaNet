# Build the GarudaNet manuscript. Requires TeX Live 2023+ (bibtex backend for biblatex).
MAIN = main
PDF  = GarudaNet-PQ-WSN-SecAgg.pdf

.PHONY: all clean distclean

all: $(PDF)

$(PDF): $(MAIN).tex references.bib sections/*.tex figures/*.tex
	latexmk -pdf -interaction=nonstopmode -halt-on-error $(MAIN).tex
	cp $(MAIN).pdf $(PDF)

clean:
	latexmk -c $(MAIN).tex
	rm -f $(MAIN).bbl $(MAIN).run.xml

distclean: clean
	rm -f $(MAIN).pdf $(PDF)
