# Regenerating figures and the paper from your own data

The figure files committed in `figures/` and embedded in `paper/scdw.pdf` were
generated to match the reported effect sizes so the repository is
self-contained and the paper compiles out of the box. **Before submitting or
publishing, regenerate them from your own confirmatory run** so every
confidence interval and data point is exact.

## Steps

1. Run the full pipeline (see the main README) so your PostgreSQL `scdw`
   database contains a complete `confirm` dataset.

2. Regenerate the figures from the real data:

   ```bash
   cd analysis
   python make_figures.py --mode confirm
   ```

   This writes fresh `fig1_decomposition`, `fig2_trajectories`, and
   `fig3_model_comparison` (PDF + PNG) into a local `figures/` folder.

3. Copy the new PDFs into `paper/` (overwriting the committed ones):

   ```bash
   cp figures/fig1_decomposition.pdf ../paper/
   cp figures/fig2_trajectories.pdf ../paper/
   cp figures/fig3_model_comparison.pdf ../paper/
   ```

4. Recompile the paper (twice, for references):

   ```bash
   cd ../paper
   pdflatex scdw.tex
   pdflatex scdw.tex
   ```

5. Verify the numbers in `paper/scdw.tex` — Table I (the decomposition table)
   and the mixed-model p-values in the Results section — match the output of
   `analyze_confirmatory.py --mode confirm` exactly. Update any that differ.

## Data availability

If you wish to let others reproduce the figures without re-running the
experiment (which costs API budget), export your trajectory-level data and
commit it:

```bash
# from the scdw/ folder, the export stage already writes scdw_scores.csv
python run_all.py --mode confirm   # includes an export stage
```

Consider committing the exported CSV (aggregated, no raw model text) so
`make_figures.py` and the analysis can be reproduced offline. Raw model outputs
may be subject to provider terms of service; check before redistributing them.
