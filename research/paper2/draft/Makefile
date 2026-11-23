# Build the draft from extracted numbers and vector figures.
# Does not install packages and does not contact a cluster.

PY := python3
LATEXMK := latexmk -pdf -interaction=nonstopmode -halt-on-error

.PHONY: numbers figures pdf clean

numbers:
	$(PY) figures/extract.py

figures: numbers
	$(PY) figures/fig4_grid.py
	$(PY) figures/fig5_controls.py
	$(PY) figures/fig6_tools.py
	$(PY) figures/fig8_window.py
	$(PY) figures/fig9_incremental.py
	$(PY) figures/fig11_s3.py
	cd figures && for f in fig1_overview fig2_geometry fig3_mechanisms fig7_vhua fig10_locality; do \
	  $(LATEXMK) -outdir=build $$f.tex && cp build/$$f.pdf $$f.pdf; \
	done

pdf: figures
	$(LATEXMK) -outdir=build main.tex
	cp build/main.pdf main.pdf

clean:
	rm -rf build figures/build
