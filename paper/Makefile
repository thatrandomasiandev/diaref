main.pdf: main.tex refs.bib sections/*.tex
	latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex

clean:
	latexmk -C

.PHONY: clean
